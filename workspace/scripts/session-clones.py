"""Lists the work clones a session has ready to merge: the clones of <root>/.work/clones/<work>/<clone>/ that the
session owns and that hold at least one commit beyond their recorded base. Read only: no fetch, no network, no write.

Usage: python3 -I -B scripts/session-clones.py --root <dir> --session <id> --namespace <name> [--json]
       python3 -I -B scripts/session-clones.py --help

A clone is ready when:
  - its record, in its own configuration (git config --local), has a session equal to --session: the session that
    opened it, or opened it again, owns it. The record is branch.<branch>.session and branch.<branch>.base of the one
    local branch that records a base (aiwp-cmds.sh open writes them); a clone where no branch, or more than one,
    records a base falls back to the record of an older core, <namespace>.session and <namespace>.base;
  - its HEAD has at least one commit that the local ref origin/<base> does not have, <base> being the base of the
    same record. The ref is read as git holds it, never fetched: a clone with no such base or no such ref, or with
    HEAD on its base, is not ready.
Anything else under .work/clones/ (a file, a link, a folder with no .git, a folder of another session) is skipped,
silently, as is a clone git cannot read.

--root <dir>          The folder holding .work/clones/ (an installed workspace's root, or the maintenance's).
--session <id>        The Claude Code session id: a plain name (letters, digits, '.', '_', '-'; 128 at most).
--namespace <name>    The configuration section of the record of an older core, read when a clone has no
                      branch record: aiwp in an installed workspace, caw in the maintenance (caw.session, caw.base).
--json                One JSON document, {"clones": [{"clone": "<work>/<clone>", "head": "<sha>"}, ...]}, in place of
                      the lines.

Output: one line per ready clone, "<work>/<clone><TAB><HEAD sha>", sorted by work and clone; nothing when none is
ready. The /merge hook (scripts/session-title.py) records these lines as the "cover" lines of the person's order;
the sha is the HEAD when the order was typed, for the record only: the gate checks the sha phase 1 passed.
Exit: 0, with or without clones (a root with no .work/clones/ included); 2 usage error.
"""

import argparse
import json
import os
import re
import subprocess
import sys

# A session id: the same pattern as scripts/session-title.py and scripts/aiwp-gate.sh.
SESSION_ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]{0,127}')
# A configuration section: a plain word, so <namespace>.session is a valid key.
NAMESPACE = re.compile(r'[A-Za-z][A-Za-z0-9-]{0,63}')
# The time one git call may take: a clone that hangs is skipped, never waited for.
GIT_TIMEOUT_SECONDS = 2
SHA = re.compile(r'[0-9a-f]{40}|[0-9a-f]{64}')


class UsageError(Exception):
    """An argument that is not valid: exit 2."""


class Parser(argparse.ArgumentParser):
    """argparse with exit 2 and one stderr line on a usage error, and the module docstring as --help."""

    def error(self, message):
        """Raises the usage error instead of printing argparse's own usage."""
        raise UsageError(message)

    def print_help(self, file=None):
        """Prints the module docstring."""
        (file or sys.stdout).write(__doc__)


def git(clone, *args):
    """Runs git in a clone with no hooks, filters or fsmonitor reached, and returns its stdout stripped, or None when it
    fails or passes its time."""
    command = ['git', '-C', clone, '-c', 'core.fsmonitor=false', *args]
    env = dict(os.environ, GIT_OPTIONAL_LOCKS='0', GIT_TERMINAL_PROMPT='0')
    for name in ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_CONFIG_PARAMETERS'):
        env.pop(name, None)
    try:
        done = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=GIT_TIMEOUT_SECONDS,
            stdin=subprocess.DEVNULL,
            env=env,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout.strip() if done.returncode == 0 else None


def candidates(root):
    """Yields (<work>/<clone>, path) for each folder <root>/.work/clones/<work>/<clone>/ holding a .git folder, sorted;
    links are never followed."""
    clones = os.path.join(root, '.work', 'clones')
    try:
        works = sorted(os.listdir(clones))
    except OSError:
        return
    for work in works:
        folder = os.path.join(clones, work)
        if os.path.islink(folder) or not os.path.isdir(folder):
            continue
        try:
            names = sorted(os.listdir(folder))
        except OSError:
            continue
        for name in names:
            path = os.path.join(folder, name)
            if os.path.islink(path) or not os.path.isdir(os.path.join(path, '.git')):
                continue
            yield f'{work}/{name}', path


def clone_record(path, namespace):
    """Returns (session, base) of a clone's record, each None when missing, in one git call: the branch record
    (branch.<branch>.session and .base of the one local branch whose record holds a base), else, with no such branch
    or more than one, the legacy record (<namespace>.session and <namespace>.base); (None, None) when git fails."""
    legacy = namespace.lower()
    listed = git(path, 'config', '--local', '--get-regexp', rf'^(branch\..*\.(base|session)|{legacy}\.(base|session))$')
    branches, old = {}, {}
    for line in (listed or '').splitlines():
        name, _, value = line.partition(' ')
        if name.startswith('branch.'):
            branch, _, key = name[len('branch.') :].rpartition('.')
            branches.setdefault(branch, {})[key] = value
        else:
            old[name.rpartition('.')[2]] = value
    recorded = [keys for keys in branches.values() if keys.get('base')]
    found = recorded[0] if len(recorded) == 1 else old
    return found.get('session'), found.get('base')


def ready_head(path, session, namespace):
    """Returns the HEAD sha of a clone when it is ready (owned by the session, a commit ahead of origin/<base>), else
    None."""
    owner, base = clone_record(path, namespace)
    if owner != session or not base:
        return None
    head = git(path, 'rev-parse', '--verify', '-q', 'HEAD^{commit}')
    if not head or not SHA.fullmatch(head):
        return None
    ahead = git(path, 'rev-list', '--count', f'refs/remotes/origin/{base}..{head}', '--')
    return head if ahead and ahead.isdigit() and int(ahead) > 0 else None


def ready_clones(root, session, namespace):
    """Returns [(<work>/<clone>, HEAD sha)] of the clones of the root the session has ready to merge."""
    found = []
    for clone, path in candidates(root):
        head = ready_head(path, session, namespace)
        if head:
            found.append((clone, head))
    return found


def parse(argv):
    """Returns the parsed arguments, or raises UsageError."""
    parser = Parser(add_help=True)
    parser.add_argument('--root', required=True)
    parser.add_argument('--session', required=True)
    parser.add_argument('--namespace', required=True)
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args(argv)
    if not SESSION_ID.fullmatch(args.session):
        raise UsageError(f'--session is not a session id: {args.session}')
    if not NAMESPACE.fullmatch(args.namespace):
        raise UsageError(f'--namespace is not a configuration section: {args.namespace}')
    if not os.path.isdir(args.root):
        raise UsageError(f'--root is not a folder: {args.root}')
    return args


def main(argv=None):
    """Entry point: prints the ready clones; 0, or 2 on a usage error."""
    try:
        args = parse(sys.argv[1:] if argv is None else argv)
    except UsageError as error:
        print(f'error: {error}', file=sys.stderr)
        return 2
    found = ready_clones(os.path.abspath(args.root), args.session, args.namespace)
    if args.json:
        print(json.dumps({'clones': [{'clone': clone, 'head': head} for clone, head in found]}))
    else:
        for clone, head in found:
            print(f'{clone}\t{head}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
