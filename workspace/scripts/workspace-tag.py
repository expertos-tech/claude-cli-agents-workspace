"""The tag of an installed workspace: 3 to 5 characters that say, in the name of every session, which workspace of the
machine it belongs to (ai-<tag>-NN, <tag>-rq-<words>; scripts/session-rename.py builds the names).

It lives in .claude/workspace-tag of the installation, one line, git-ignored: it belongs to this installation, never to
custom/, and scripts/setup-claude.sh, aiwp update, rollback and repair never change a valid one. aiwp new asks it, and
aiwp update asks it of a workspace with none. To change it, edit that line: the names given after it carry the new
one. A missing or invalid file is a workspace with no tag, whose names have none (ai-workspace-NN, rq-<words>).

A tag is a lowercase letter, then two to four lowercase letters or digits (acmep, games, aiw2), none of the words that
begin a name (RESERVED), and none that another workspace of the machine's registry (the workspaces.json of aiwp) has.

Usage: python3 -I -B scripts/workspace-tag.py show [--root <workspace>]
       python3 -I -B scripts/workspace-tag.py suggest [--root <workspace>] [--registry <file>]
       python3 -I -B scripts/workspace-tag.py set [--root <workspace>] [--registry <file>] <tag>
show: prints the tag. suggest: prints the one the folder's name gives, a leading ai-workspace-, ai-workspace or aiwp-
left out, normalized to lowercase ASCII letters and digits and cut to 5 (ai-workspace-games gives games). set: writes
it. --root: the workspace (default: the folder above scripts/). --registry: the registry of the machine's workspaces,
a JSON file {"workspaces": [{"path": ...}]}; without it no other workspace is read.
Exit codes: 0 done; 1 no tag (show), no valid suggestion (suggest: nothing printed), a tag refused (set: the reason
on stderr, nothing written); 2 usage error; 3 the file could not be written (set).
Examples:
  python3 -I -B scripts/workspace-tag.py show
  python3 -I -B scripts/workspace-tag.py set games
"""

import argparse
import contextlib
import json
import os
import re
import sys
import tempfile
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAG_FILE = os.path.join('.claude', 'workspace-tag')
SHAPE = re.compile(r'[a-z][a-z0-9]{2,4}')
MAX_TAG = 5
# The words a name of a session begins with: the numbered names, the kinds of a life, their stages and the releases,
# and the maintenance's own tag (caw). A tag among them would read as another name.
RESERVED = frozenset('ai rq fix plan new caw release done closed'.split())
PREFIXES = ('ai-workspace-', 'ai-workspace', 'aiwp-')
MAX_READ = 200


def shape_problem(tag):
    """Returns why the text is not a tag, whatever the other workspaces have; '' when it is one."""
    if not SHAPE.fullmatch(tag):
        return '3 to 5 characters, a lowercase letter first, then lowercase letters or digits'
    if tag in RESERVED:
        return f'{tag} is reserved: a session name begins with it'
    return ''


def read_tag(root):
    """Returns the tag of the workspace at root, or '' when it has none (no file, one that cannot be read, or a text
    that is not a tag)."""
    try:
        with open(os.path.join(root, TAG_FILE), encoding='utf-8', errors='replace') as handle:
            tag = handle.read(MAX_READ).strip()
    except OSError:
        return ''
    return '' if shape_problem(tag) else tag


def other_tags(root, registry):
    """Returns {tag: folder} of the other workspaces of the registry file (none without one, or with one that cannot
    be read)."""
    try:
        with open(registry, encoding='utf-8') as handle:
            entries = json.load(handle)['workspaces']
        folders = [entry['path'] for entry in entries]
    except (OSError, ValueError, TypeError, KeyError):
        return {}
    own = os.path.realpath(root)
    tags = {read_tag(folder): folder for folder in folders if os.path.realpath(folder) != own}
    tags.pop('', None)
    return tags


def problem(tag, root, registry=None):
    """Returns why the workspace at root cannot take the tag; '' when it can."""
    reason = shape_problem(tag)
    if reason or not registry:
        return reason
    holder = other_tags(root, registry).get(tag)
    return f'{tag} is the tag of another workspace: {holder}' if holder else ''


def suggestion(root, registry=None):
    """Returns the tag the name of the workspace's folder gives, or '' when it gives none the workspace can take."""
    name = unicodedata.normalize('NFKD', os.path.basename(os.path.realpath(root)))
    name = name.encode('ascii', 'ignore').decode('ascii').lower()
    for prefix in PREFIXES:
        if name.startswith(prefix):
            name = name[len(prefix) :]
            break
    tag = re.sub(r'[^a-z0-9]', '', name)[:MAX_TAG]
    return '' if problem(tag, root, registry) else tag


def write_tag(root, tag):
    """Writes the tag of the workspace at root: a temporary file of .claude/ renamed over the old one, so a reader never
    sees half a file and a link there is replaced, never followed."""
    folder = os.path.join(root, os.path.dirname(TAG_FILE))
    os.makedirs(folder, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix='.workspace-tag.', dir=folder)
    try:
        with os.fdopen(descriptor, 'w', encoding='utf-8') as handle:
            handle.write(tag + '\n')
        os.chmod(temporary, 0o644)
        os.replace(temporary, os.path.join(root, TAG_FILE))
    except OSError:
        with contextlib.suppress(OSError):
            os.remove(temporary)
        raise


def parse(argv):
    """Returns the parsed command line; a usage error exits 2."""
    parser = argparse.ArgumentParser(
        prog='workspace-tag.py', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    commands = parser.add_subparsers(dest='command', required=True)
    for name, summary in (
        ('show', 'print the tag of the workspace'),
        ('suggest', "print the tag the folder's name gives"),
        ('set', 'write the tag of the workspace'),
    ):
        command = commands.add_parser(name, help=summary)
        command.add_argument('--root', default=ROOT, help='the workspace (default: the folder above scripts/)')
        if name != 'show':
            command.add_argument('--registry', help="the registry of the machine's workspaces (workspaces.json)")
        if name == 'set':
            command.add_argument('tag', help='3 to 5 lowercase letters or digits, a letter first')
    return parser.parse_args(argv)


def main(argv=None):
    """Entry point; returns the exit code."""
    args = parse(argv)
    if args.command == 'set':
        reason = problem(args.tag, args.root, args.registry)
        if reason:
            print(reason, file=sys.stderr)
            return 1
        try:
            write_tag(args.root, args.tag)
        except OSError as error:
            print(f'workspace-tag: {TAG_FILE} could not be written: {error}', file=sys.stderr)
            return 3
        return 0
    tag = read_tag(args.root) if args.command == 'show' else suggestion(args.root, args.registry)
    if not tag:
        return 1
    print(tag)
    return 0


if __name__ == '__main__':
    sys.exit(main())
