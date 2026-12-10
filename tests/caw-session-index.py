"""SessionStart hook of the maintenance session of this repository: the rules index of the session.

A thin wrapper: every rule of the index and of the `@` pointers is the product's hook,
workspace/scripts/session-index.py (the sections "Pointers" and "Reference" of workspace/AGENTS.md, the layer, the
merge of the rows, the fallback, the compaction line); this file only gives it this repository's profile and adds the
one line the product has no counterpart for. The profile: the index workspace/AGENTS.md, its paths read from the root
(workspace/ before each), no rules configuration of custom/, the layer .claude/session-index.md (its "Ignore from the
product index", "Mapping", "CAW index" and "Pointers") and the layer .claude/rules/<name>.md of each product rule
workspace/rules/<name>.md.

The line of its own: in a work clone (<root>/.work/clones/<yyyy-mm-dd>-<slug>/claude-cli-agents-workspace) the context
ends with the pilot mode line, read from the main root's .claude/pilot-mode.local.md (missing, a link or another value:
assisted): Claude Code skips the import of CLAUDE.md "Pilot mode" in a session started there. main_root_of_clone()
also serves tests/caw-session-name.py.

A hook must never break a session start: any failure still exits 0 with a context that says why and points at both
files. Only a usage error of the flags exits 2.
Usage: python3 -I -B tests/caw-session-index.py [--root <dir>]   (hook JSON on stdin)
"""

import importlib.util
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRODUCT_HOOK = os.path.join('workspace', 'scripts', 'session-index.py')
# The pilot mode of a session started in a work clone (CLAUDE.md "Pilot mode"): the main root's file, which
# /caw-pilot writes, holding the line Pilot mode: `<mode>`.
CLONE_NAME = 'claude-cli-agents-workspace'
WORK_NAME = re.compile(r'^\d{4}-\d{2}-\d{2}-[a-z0-9]+(?:-[a-z0-9]+)*$')
PILOT_FILE = '.claude/pilot-mode.local.md'
PILOT_VALUE = re.compile(r'^Pilot mode: `(auto|assisted)`\.?\s*$', re.MULTILINE)
MAX_PILOT_READ = 4096
PILOT_LINE = (
    'Pilot mode: {mode} (this session started in a work clone, where Claude Code skips the import of `CLAUDE.md` '
    '"Pilot mode"; read from `{path}` of the main root, which /caw-pilot writes). This line wins over that section.'
)
PILOT_ASSISTED = ' Read `.claude/assisted.md` in full before your first reply and follow it.'
UNLOADED = (
    'The rules index of this session could not be built: the product hook `{path}` cannot be loaded ({reason}). '
    'Read the sections "Pointers" and "Reference" of `workspace/AGENTS.md` and `.claude/session-index.md` and follow '
    'them.'
)


def product_hook():
    """Loads the product's session index hook of this repository (workspace/scripts/session-index.py)."""
    spec = importlib.util.spec_from_file_location('caw_product_session_index', os.path.join(ROOT, PRODUCT_HOOK))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def profile(hook):
    """Returns this repository's Profile of the product hook <hook>."""
    return hook.Profile(
        script='tests/caw-session-index.py',
        index='workspace/AGENTS.md',
        prefix='workspace/',
        configured=False,
        layer='.claude/session-index.md',
        layer_added='## CAW index',
        rule_layer='.claude/rules/{name}.md',
    )


def main_root_of_clone(root):
    """Returns the repository root that holds <root> when <root> is a work clone,
    <main>/.work/clones/<yyyy-mm-dd>-<slug>/claude-cli-agents-workspace (tests/caw-work.sh), else None."""
    work = os.path.dirname(root)
    work_dir = os.path.dirname(work)
    dot_work = os.path.dirname(work_dir)
    shaped = (
        os.path.basename(root) == CLONE_NAME
        and WORK_NAME.match(os.path.basename(work))
        and os.path.basename(work_dir) == 'clones'
        and os.path.basename(dot_work) == '.work'
    )
    main = os.path.dirname(dot_work)
    return main if shaped and os.path.isfile(os.path.join(main, 'CLAUDE.md')) else None


def pilot_line(root):
    """Returns the pilot mode line of a session started in a work clone, read from the main root's
    .claude/pilot-mode.local.md (missing, a link, unreadable or another value: assisted), or None outside a clone.
    At the root the mode comes from the import of CLAUDE.md "Pilot mode", which Claude Code skips in a clone."""
    main = main_root_of_clone(root)
    if main is None:
        return None
    path = os.path.join(main, PILOT_FILE)
    mode = 'assisted'
    try:
        if os.path.isfile(path) and not os.path.islink(path):
            with open(path, encoding='utf-8') as handle:
                found = PILOT_VALUE.search(handle.read(MAX_PILOT_READ))
            if found:
                mode = found.group(1)
    except (OSError, UnicodeDecodeError):
        mode = 'assisted'
    line = PILOT_LINE.format(mode=mode, path=PILOT_FILE)
    return line + (PILOT_ASSISTED if mode == 'assisted' else '')


def main(argv):
    """Runs the product hook with this repository's profile and the pilot mode line; returns its exit code. When the
    product hook cannot be loaded, prints a context that says so and returns 0: a hook never breaks a session start."""
    try:
        hook = product_hook()
    except Exception as error:  # A hook never breaks a session start.
        text = UNLOADED.format(path=PRODUCT_HOOK, reason=type(error).__name__)
        payload = {'hookSpecificOutput': {'hookEventName': 'SessionStart', 'additionalContext': text}}
        sys.stdout.write(json.dumps(payload) + '\n')
        return 0
    return hook.main(argv, profile(hook), root_default=ROOT, extra=pilot_line)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
