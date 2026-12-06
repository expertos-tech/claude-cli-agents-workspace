"""UserPromptSubmit hook of the maintenance: records the owner's /caw-promote and /caw-bugfix, the orders the scripts
of the git flow read before they move qa, main or a tag (bash tests/caw-work.sh promote, bugfix, down; the product's
workspace/scripts/lib/flow-order.sh). The product's workspace/scripts/session-title.py does the work: each prompt that
runs /caw-promote or /caw-bugfix (typed, or expanded by Claude Code) appends "order<TAB><UTC time><TAB><target>" to
.history/merge-orders/promote/<session id> or .history/merge-orders/bugfix/<session id> of the main root (the root
that holds a work clone, for a session started in one), <target> qa or main as typed first, else "text". Only the
owner's prompt reaches this hook, so the model cannot give an order; the root guard (tests/caw-guard.py) refuses a
line that writes those files or runs this script. It prints nothing and never fails the prompt.

Usage: python3 -I -B tests/caw-order.py   (the hook JSON on stdin)
       python3 -I -B tests/caw-order.py --help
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


def record(data, root=ROOT):
    """Appends the order of a prompt that runs /caw-promote or /caw-bugfix; returns True when it recorded one."""
    title = load('session_title', os.path.join(root, 'workspace', 'scripts', 'session-title.py'))
    guard = load('caw_guard_roots', os.path.join(root, 'tests', 'caw-guard.py'))
    session_id = str(data.get('session_id') or '')
    if not title.SESSION_ID.fullmatch(session_id):
        return False
    stamp = title.time.strftime('%Y-%m-%dT%H:%M:%SZ', title.time.gmtime())
    for command, kind in COMMANDS.items():
        target = title.order_target(data.get('prompt'), command)
        if target is not None:
            line = f'order\t{stamp}\t{target}\n'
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
