"""The session names of the maintenance: the product's naming (workspace/scripts/session-title.py and
session-rename.py) run with this repository's profile, for a session at the root or in a work clone
(.work/clones/<work>/claude-cli-agents-workspace). A thin wrapper: every rule of a name is the product's; this file only
gives the profile and calls it.

The profile: caw-NN for a session that runs no request; /caw-request <name> gives caw-rq-<words> (a bare name found
through the index of maintainers/, else looked up in maintainers/requests/, maintainers/requests/doing/,
.work/requests/, then .work/notes/; a request typed as text, its words as the product's /request <text> takes
them, a provisional name whose context line asks for the functional summary, summary <words>); /caw-promote qa|main
gives caw-release-<environment>, its end caw-closed-release-<environment>;
/caw-bugfix qa|main [<description> | <request file>] gives caw-fix-<words>, and
/caw-bugfix --merge [<work>], the order that ends the fix, keeps the name the session has; the first
save of /caw-draft-prompt and /caw-new-request records caw-plan-<words> and caw-new-rq-<words>
(text --kind plan|new-rq), and /caw-merge of their clone the closed form; done,
closed [--request <file>] (a bare name found through the index of maintainers/, else looked up in
maintainers/requests/, doing/ and qa/; the folders serve until maintainers/ is indexed), text and summary as the
product's session-rename.py. One store for the root and every clone: .history/session-names/ of
the main root (git-ignored), so a clone never gives a name the root or another clone holds; and the running sessions
are every session of the machine (the product's rule).

Only the names run here: the product hook's other jobs (the orders of /merge, /promote and /bugfix, the project
warnings) never do; scripts/caw-order.py records the owner's /caw-promote and /caw-bugfix.

Usage: python3 -I -B scripts/caw-session-name.py hook    (SessionStart and UserPromptSubmit: the hook JSON on stdin)
       python3 -I -B scripts/caw-session-name.py done [--suffix]
       python3 -I -B scripts/caw-session-name.py closed [--request <file>] [--suffix]
       python3 -I -B scripts/caw-session-name.py text [--kind rq|fix|plan|new-rq] <text>
       python3 -I -B scripts/caw-session-name.py summary <words>
       python3 -I -B scripts/caw-session-name.py works <json>
       python3 -I -B scripts/caw-session-name.py --help
hook: prints the hook JSON (the title, and one context line with the name), or nothing; exit 0 always: a failure
leaves the name as it is and never blocks the prompt. done, closed, text, summary: the exit codes of the product's
session-rename.py (0 recorded, 1 could not, 2 usage, 3 held by another running session: nothing recorded). works:
read only, the open works of index status --works back, each with the session of its request in the one store and
whether it runs (the product's session-rename.py works); scripts/caw-work.sh index status runs it.
Examples: python3 -I -B scripts/caw-session-name.py done
          python3 -I -B scripts/caw-session-name.py closed --request session-names-maintenance.md
"""

import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
# The repository this file belongs to: the root, or the work clone a session started in.
ROOT = os.path.dirname(HERE)
SCRIPTS = os.path.join(ROOT, 'workspace', 'scripts')
RENAME_COMMANDS = ('done', 'closed', 'text', 'summary', 'works')


def load(name, path):
    """Loads a Python file of this repository as a module of this process."""
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def store_root(root):
    """Returns the root whose .history/ keeps the store: the main root that holds <root> when it is a work clone
    (scripts/caw-session-index.py tells it), else <root>."""
    index = load('caw_session_index_roots', os.path.join(root, 'scripts', 'caw-session-index.py'))
    return index.main_root_of_clone(root) or root


def profile(store, root):
    """Returns the maintenance's profile of the product's Profile (store: the loaded session-rename.py)."""
    return store.Profile(
        tag='caw',
        numbered='caw',
        release='caw-release',
        closed_release='caw-closed-release',
        commands=(('request', 'caw-request'), ('promote', 'caw-promote'), ('bugfix', 'caw-bugfix')),
        index_root='maintainers',
        request_places=('maintainers/requests', 'maintainers/requests/doing', '.work/requests', '.work/notes'),
        merged_places=('maintainers/requests', 'maintainers/requests/doing', 'maintainers/requests/qa'),
        rename='python3 -I -B scripts/caw-session-name.py',
        store=os.path.join(store_root(root), '.history', 'session-names'),
    )


def hook(stream, root=ROOT):
    """Returns the hook output for the session name (the product's title_for alone, with this profile), or None."""
    data = json.loads(stream.read() or '{}')
    if not isinstance(data, dict):
        return None
    title = load('caw_session_title', os.path.join(root, 'workspace', 'scripts', 'session-title.py'))
    store = title.names()
    store.PROFILE = profile(store, root)
    return title.title_for(data, root)


def rename(argv, root=ROOT):
    """Runs the product's session-rename.py with this profile; returns its exit code."""
    store = load('caw_session_rename', os.path.join(root, 'workspace', 'scripts', 'session-rename.py'))
    store.PROFILE = profile(store, root)
    return store.main(argv, root=root)


def main(argv=None):
    """Entry point: the hook (never fails the prompt) or a rename command."""
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] in (['--help'], ['-h']):
        print(__doc__)
        return 0
    if argv == ['hook']:
        try:
            output = hook(sys.stdin)
        except Exception:  # noqa: BLE001 - a naming failure must never stop the owner's prompt
            return 0
        if output:
            print(json.dumps(output))
        return 0
    if argv[:1] and argv[0] in RENAME_COMMANDS:
        return rename(argv)
    print(f'error: unknown command: {" ".join(argv) or "(none)"}; see --help', file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main())
