"""What the scripts of the maintenance share, read from the product, never copied: the main root of a work clone, the
name of a clone, the owner's orders folder and the product's command names said as the maintenance's.

- The main root of a work clone: the shape bash scripts/caw-work.sh open makes,
  <main>/.work/clones/<work>/claude-cli-agents-workspace, <work> of the product's work-name pattern
  (workspace/scripts/guard-bash.py WORK_NAME), the main root holding scripts/caw-work.sh (or tests/caw-work.sh, before
  the move, ENTRIES). scripts/caw-guard.py, scripts/caw-session-index.py (and through it scripts/caw-session-name.py),
  scripts/caw-ask-question-format.py, scripts/caw-telemetry.py and scripts/proofs.py import it; scripts/flow-lab.sh
  runs the command main-root, and the command work-name for the <work> it is given.
- The name of a clone: CLONE_NAME, the folder of a clone of this repository and its name in the index of
  maintainers/ (the "repos" of a delivered request, scripts/caw-migrate-index.py; the --self-repo of the maintenance
  profile, components/scripts/aiwp-cmds/profiles/maintenance.json); and the name the unified command gives the clone
  of a given root (clone_name: the profile clones the root itself, "repository": "root", into a folder named as the
  root's own folder, workbranch's path_name), printed by the command clone-name.
- The orders folder of the owner's /caw-promote and /caw-bugfix: the product's MERGE_ORDERS (guard-bash.py), under
  the main root.
- The product's commands /merge, /promote and /bugfix said as /caw-merge, /caw-promote and /caw-bugfix, a whole word
  only (/merged and a/merge stay): scripts/caw-guard.py in its reasons; the command product-commands renames a text
  so.

The product's guard-bash.py is the one of this file's tree (workspace/scripts/ two folders up), loaded once and only
when a folder has the rest of the shape. Imported by path (importlib), since python3 -I never adds scripts/lib/ to the
import path.

Usage: python3 -I -B scripts/lib/caw_common.py main-root <dir>    prints the main root of <dir>, else <dir> itself
       python3 -I -B scripts/lib/caw_common.py merge-orders <dir> prints <main root of dir>/<the product's MERGE_ORDERS>
       python3 -I -B scripts/lib/caw_common.py product-commands   copies stdin to stdout, the product's commands renamed
       python3 -I -B scripts/lib/caw_common.py work-name <name>   exit 0 when <name> is a work name (WORK_NAME), else 1
       python3 -I -B scripts/lib/caw_common.py clone-name <root>  prints the folder name of a clone of <root>
       python3 -I -B scripts/lib/caw_common.py --help
Exit codes: 0 done; 1 the product's guard-bash.py cannot be loaded, or work-name: no work name; 2 a usage error.
Examples: python3 -I -B scripts/lib/caw_common.py main-root "$PWD"
          python3 -I -B scripts/lib/caw_common.py clone-name .work/clones/2026-12-28-sample/agent-flow-lab/root
"""

import importlib.util
import os
import re
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
TREE = os.path.dirname(os.path.dirname(HERE))
PRODUCT_GUARD = os.path.join('workspace', 'scripts', 'guard-bash.py')
CLONE_NAME = 'claude-cli-agents-workspace'
# The maintenance's entry, the file that marks a main root: scripts/caw-work.sh, and tests/caw-work.sh of a main root
# that predates the move of the maintenance's scripts to scripts/ (until the request remove-tests-stubs).
ENTRIES = (os.path.join('scripts', 'caw-work.sh'), os.path.join('tests', 'caw-work.sh'))
PRODUCT_COMMAND = re.compile(r'(?<![\w/-])/(merge|promote|bugfix)(?![\w-])')
EXIT_OK, EXIT_FAILED, EXIT_USAGE = 0, 1, 2
_LOADED = {}


def product_guard():
    """Returns the product's guard-bash.py of this tree as a module, loaded once per process."""
    if 'guard' not in _LOADED:
        spec = importlib.util.spec_from_file_location('guard_bash', os.path.join(TREE, PRODUCT_GUARD))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _LOADED['guard'] = module
    return _LOADED['guard']


def entry(main):
    """Returns the path of the maintenance's entry of the root <main> (the first of ENTRIES that is a file there), or
    None when it has none."""
    for name in ENTRIES:
        path = os.path.join(main, name)
        if os.path.isfile(path):
            return path
    return None


def main_root_of_clone(root):
    """Returns the main root that holds <root> when <root> is a work clone
    (<main>/.work/clones/<work>/claude-cli-agents-workspace, <work> of the product's WORK_NAME, <main> holding
    the maintenance's entry, entry), else None. The product is loaded only for a folder of the rest of that shape."""
    work = os.path.dirname(root)
    clones = os.path.dirname(work)
    dot_work = os.path.dirname(clones)
    main = os.path.dirname(dot_work)
    shaped = (
        os.path.basename(root) == CLONE_NAME
        and os.path.basename(clones) == 'clones'
        and os.path.basename(dot_work) == '.work'
        and entry(main) is not None
    )
    return main if shaped and product_guard().WORK_NAME.match(os.path.basename(work)) else None


def main_root(root):
    """Returns the main root of <root>: the root that holds it when <root> is a work clone, else <root> itself."""
    return main_root_of_clone(root) or root


def clone_name(root):
    """Returns the folder name the unified command gives a clone of <root>: the name of <root>'s real path (the
    maintenance profile clones the root itself, so its clone is named as the root's folder). For this repository's
    root it is CLONE_NAME; for the lab root of scripts/flow-lab.sh, root."""
    return os.path.basename(os.path.realpath(root))


def merge_orders(root):
    """Returns the orders folder of the main root of <root> (the product's MERGE_ORDERS under it)."""
    return os.path.join(main_root(root), product_guard().MERGE_ORDERS)


def product_commands(text):
    """Returns <text> with the product's /merge, /promote and /bugfix said as /caw-merge, /caw-promote, /caw-bugfix."""
    return PRODUCT_COMMAND.sub(r'/caw-\1', text)


def main(argv=None):
    """Runs one command; returns the exit code."""
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] in (['--help'], ['-h']):
        print(__doc__.strip())
        return EXIT_OK
    command = argv[0] if argv else ''
    if command in ('main-root', 'merge-orders') and len(argv) == 2 and argv[1]:
        folder = os.path.abspath(argv[1])
        try:
            print(main_root(folder) if command == 'main-root' else merge_orders(folder))
        except Exception as error:  # noqa: BLE001 - a product that cannot be loaded is named, never guessed
            print(f'error: {PRODUCT_GUARD} cannot be loaded ({type(error).__name__})', file=sys.stderr)
            return EXIT_FAILED
        return EXIT_OK
    if command == 'work-name' and len(argv) == 2:
        try:
            return EXIT_OK if product_guard().WORK_NAME.match(argv[1]) else EXIT_FAILED
        except Exception as error:  # noqa: BLE001 - a product that cannot be loaded is named, never guessed
            print(f'error: {PRODUCT_GUARD} cannot be loaded ({type(error).__name__})', file=sys.stderr)
            return EXIT_FAILED
    if command == 'clone-name' and len(argv) == 2 and argv[1]:
        print(clone_name(os.path.abspath(argv[1])))
        return EXIT_OK
    if command == 'product-commands' and len(argv) == 1:
        sys.stdout.write(product_commands(sys.stdin.read()))
        return EXIT_OK
    usage = 'main-root <dir> | merge-orders <dir> | product-commands | work-name <name> | clone-name <root>'
    print(f'error: usage: {usage} (see --help)', file=sys.stderr)
    return EXIT_USAGE


if __name__ == '__main__':
    sys.exit(main())
