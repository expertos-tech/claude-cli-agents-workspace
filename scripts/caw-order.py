"""UserPromptSubmit hook of the maintenance: records the owner's /caw-promote and /caw-bugfix, the orders the scripts
of the git flow read before they move qa, main or a tag (bash scripts/caw-work.sh promote, bugfix, down; the product's
workspace/scripts/lib/flow-order.sh). The product's workspace/scripts/session-title.py does the work: each prompt that
runs /caw-promote or /caw-bugfix (typed, or expanded by Claude Code) appends "order<TAB><UTC time><TAB><target>" to
.history/merge-orders/promote/<session id> or .history/merge-orders/bugfix/<session id> of the main root (the root
that holds a work clone, for a session started in one), <target> qa or main as typed first; for /caw-bugfix
--merge [<work>], the order to publish a fix, take it down and close its works, "merge", followed by "<TAB><work>"
when it names one work (<yyyy-mm-dd>-<slug>); else "text". A /caw-bugfix qa or main only opens and works the fix.
The words after the command are read by the product's own order_target and order_work, as for its /promote and
/bugfix: only the command's name differs. Only the owner's prompt reaches this hook, so the model cannot give an
order; the root guard (scripts/caw-guard.py) refuses a line that writes those files or runs this script. It prints
nothing and never fails the prompt.

Usage: python3 -I -B scripts/caw-order.py   (the hook JSON on stdin)
       python3 -I -B scripts/caw-order.py --help
Exit: 0 always (a record that fails is silent: the scripts then refuse, naming the missing order); 2 usage error.
"""

import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.dirname(HERE)
COMMANDS = {'caw-promote': 'promote', 'caw-bugfix': 'bugfix'}


def load(name, path):
    """Loads a Python file of this repository as a module of this process."""
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def order_line(title, prompt, command, kind, stamp):
    """Returns the order line of a prompt that runs /<command> (caw-promote, caw-bugfix), or None for any other prompt.
    The words after it go, as typed, to the product's order_target and order_work under its own command <kind>
    (promote, bugfix), so the maintenance reads them exactly as the product does."""
    args = title.slash_command(prompt, command)
    if args is None:
        return None
    typed = f'/{kind} {args}'
    target = title.order_target(typed, kind)
    work = title.order_work(typed, kind) if target == title.MERGE_TARGET else ''
    named = f'\t{work}' if work else ''
    return f'order\t{stamp}\t{target}{named}\n'


def record(data, root=ROOT):
    """Appends the order of a prompt that runs /caw-promote or /caw-bugfix; returns True when it recorded one."""
    title = load('session_title', os.path.join(root, 'workspace', 'scripts', 'session-title.py'))
    guard = load('caw_guard_roots', os.path.join(root, 'scripts', 'caw-guard.py'))
    session_id = str(data.get('session_id') or '')
    if not title.SESSION_ID.fullmatch(session_id):
        return False
    stamp = title.time.strftime('%Y-%m-%dT%H:%M:%SZ', title.time.gmtime())
    for command, kind in COMMANDS.items():
        line = order_line(title, data.get('prompt'), command, kind, stamp)
        if line is not None:
            title.append_order(guard.main_root(root), title.TARGET_ORDERS[kind], session_id, line)
            return True
    return False


def main(argv=None):
    """Entry point: records the order, if any; never fails the prompt."""
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] in (['--help'], ['-h']):
        print(__doc__)
        return 0
    if argv:
        print(f'error: unknown argument: {argv[0]}', file=sys.stderr)
        return 2
    try:
        data = json.loads(sys.stdin.read() or '{}')
        if isinstance(data, dict):
            record(data)
    except Exception:  # noqa: BLE001, S110 - a record failure must never stop the owner's prompt
        pass
    return 0


if __name__ == '__main__':
    sys.exit(main())
