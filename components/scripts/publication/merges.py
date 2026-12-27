"""The merges of a publication, made from git objects: no worktree, no ref moved.

merge_config() and merge_attributes() read the merge drivers a caller declares (--merge-config, --merge-attributes),
kept for the run in DRIVERS and ATTRIBUTES, which merge_tree() applies; merge() makes the merge commit of one commit
into another, or says the conflicting paths; took() tells whether a commit holds another, as an ancestor or by a squash
merge; Quarantine keeps the objects of a dry run in a temporary folder, so nothing is written in the repository.

Alone:

    from publication.merges import Quarantine, merge, took
    with Quarantine('/srv/acme', True) as env:
        made, conflicts = merge('/srv/acme', qa_sha, main_sha, "Merge branch 'main' into qa", env)
        print(made or conflicts, took('/srv/acme', main_sha, qa_sha, env))
"""

import atexit
import os
import re
import shutil
import tempfile

from .common import Usage, ancestor, git, tree_of

DRIVERS = []  # the -c options of --merge-config, set once by main; empty: git's own merges, as before
MERGE_KEY = re.compile(r'merge\.([^=\n]+)\.(name|driver)')


def merge_config(repo, path):
    """--merge-config: a git config file holding only merge.<name>.name and merge.<name>.driver lines (each name with
    its driver), read with no includes; the -c options that declare those drivers to the merges. Needs a git that
    takes --attr-source (2.40 or newer)."""
    if not os.path.isfile(path):
        raise Usage(f'--merge-config is not a file: {path}')
    done = git(repo, 'config', '--file', path, '--no-includes', '--list', '-z', ok=(0, 1, 128))
    if done.returncode:
        raise Usage(f'--merge-config {path}: not a git config file')
    options, names, drivers = [], set(), set()
    for entry in [e for e in done.stdout.split('\0') if e]:
        key, _, value = entry.partition('\n')
        found = MERGE_KEY.fullmatch(key)
        if not found or not value or '\n' in value:
            raise Usage(
                f'--merge-config {path}: only merge.<name>.name and merge.<name>.driver lines, '
                f'each with a value: {key!r}'
            )
        (drivers if found.group(2) == 'driver' else names).add(found.group(1))
        options += ['-c', f'{key}={value}']
    if not drivers:
        raise Usage(f'--merge-config {path}: no merge.<name>.driver in it')
    if names - drivers:
        raise Usage(f'--merge-config {path}: merge.{sorted(names - drivers)[0]}.name with no driver')
    if git(
        repo, '--attr-source=4b825dc642cb6eb9a060e54bf8d69288fbee4904', 'rev-parse', '--git-dir', ok=(0, 128, 129)
    ).returncode:
        raise Usage('--merge-config needs a git that takes --attr-source (2.40 or newer)')
    return options


ATTRIBUTES = {}  # --merge-attributes, set once by main: 'lines', its text; 'folder', the objects of its trees
ATTRIBUTE_LINE = re.compile(r'(?!\[attr\])([^\s"#!]\S*)[ \t]+merge=([^\s=]+)')


def merge_attributes(path):
    """--merge-attributes: a gitattributes file of '<pattern> merge=<name>' lines, each name a driver of
    --merge-config (DRIVERS); its text, each line ended by a newline."""
    if not os.path.isfile(path):
        raise Usage(f'--merge-attributes is not a file: {path}')
    try:
        with open(path, encoding='utf-8') as handle:
            text = handle.read()
    except (OSError, UnicodeDecodeError) as err:
        raise Usage(f'--merge-attributes {path}: cannot be read: {err}') from err
    drivers = set()
    for option in DRIVERS[1::2]:
        key = option.partition('=')[0]
        if key.endswith('.driver'):
            drivers.add(MERGE_KEY.fullmatch(key).group(1))
    lines = text.split('\n')
    if lines[-1] == '':
        lines.pop()
    if not lines:
        raise Usage(f'--merge-attributes {path}: no line in it')
    for number, line in enumerate(lines, 1):
        found = ATTRIBUTE_LINE.fullmatch(line)
        if not found:
            raise Usage(f'--merge-attributes {path}: line {number} is not "<pattern> merge=<name>": {line!r}')
        if found.group(2) not in drivers:
            raise Usage(f'--merge-attributes {path}: line {number}: no driver {found.group(2)} in --merge-config')
    return ''.join(f'{line}\n' for line in lines)


def attributes_tree(repo, ours, env):
    """With --merge-attributes, the tree the attributes of a merge into ours are read from: the tree of ours, its
    .gitattributes (at the root) followed by the lines of --merge-attributes, so they win over its lines. Its objects
    go into an object folder of their own, removed at the end, read by the merge as an alternate: nothing is written in
    the repository. Returns the tree id and the env of the merge (env: the objects of the caller's Quarantine)."""
    base = os.environ if env is None else env
    if 'folder' not in ATTRIBUTES:
        ATTRIBUTES['folder'] = tempfile.mkdtemp(prefix='publication-attributes-')
        atexit.register(shutil.rmtree, ATTRIBUTES['folder'], True)
    folder = ATTRIBUTES['folder']
    objects = (
        base.get('GIT_OBJECT_DIRECTORY')
        or git(repo, 'rev-parse', '--path-format=absolute', '--git-path', 'objects', env=env).stdout.strip()
    )
    alternates = [a for a in base.get('GIT_ALTERNATE_OBJECT_DIRECTORIES', '').split(os.pathsep) if a]
    own = dict(
        base, GIT_OBJECT_DIRECTORY=folder, GIT_ALTERNATE_OBJECT_DIRECTORIES=os.pathsep.join([objects, *alternates])
    )
    kept, text = [], ''
    for entry in git(repo, 'ls-tree', '-z', ours, env=own).stdout.split('\0'):
        info, _, name = entry.partition('\t')
        if not entry:
            continue
        if name != '.gitattributes':
            kept.append(entry)
        elif info.split()[:2] in (['100644', 'blob'], ['100755', 'blob']):
            text = git(repo, 'cat-file', 'blob', info.split()[2], env=own).stdout
    if text and not text.endswith('\n'):
        text += '\n'
    blob = git(repo, 'hash-object', '-w', '--stdin', data=text + ATTRIBUTES['lines'], env=own).stdout.strip()
    listing = ''.join(f'{entry}\0' for entry in [*kept, f'100644 blob {blob}\t.gitattributes'])
    tree = git(repo, 'mktree', '-z', data=listing, env=own).stdout.strip()
    return tree, dict(base, GIT_ALTERNATE_OBJECT_DIRECTORIES=os.pathsep.join([*alternates, folder]))


def merge_tree(repo, ours, theirs, *options, env=None):
    """git merge-tree --write-tree of theirs into ours (exit 0 merged, 1 a conflict); with --merge-config, the drivers
    it declares applied, the attributes (.gitattributes) read from the commit ours, with --merge-attributes the lines
    of that file over them (attributes_tree), so a driver that fails is a conflict as any other."""
    drivers = []
    if DRIVERS:
        source = ours
        if ATTRIBUTES:
            source, env = attributes_tree(repo, ours, env)
        drivers = [*DRIVERS, f'--attr-source={source}']
    return git(repo, *drivers, 'merge-tree', '--write-tree', *options, ours, theirs, env=env, ok=(0, 1))


def took(repo, upper, lower, env=None):
    """True when the commit lower holds the commit upper: upper is lower or one of its ancestors, or lower took it by a
    squash merge, a commit on the first-parent line of lower that upper lacks whose tree is the merge of upper into its
    parent (a squash of upper's own tip into the branch, or of a merge of it). The merges are tried in a Quarantine of
    their own, so nothing is written in the repository; env: the objects of the caller's Quarantine."""
    if ancestor(repo, upper, lower, env):
        return True
    lines = git(repo, 'log', '--first-parent', '--format=%H %T %P', f'{upper}..{lower}', env=env).stdout.splitlines()
    rows = [line.split() for line in lines]
    want = tree_of(repo, upper, env)
    if any(row[1] == want for row in rows):
        return True
    with Quarantine(repo, env is None) as own:
        use = own if env is None else env
        for row in rows:
            if len(row) < 3:
                continue
            done = merge_tree(repo, row[2], upper, '--no-messages', env=use)
            if done.returncode == 0 and done.stdout.split('\n', 1)[0].strip() == row[1]:
                return True
    return False


class Quarantine:
    """With dry, git writes its new objects into a temporary object folder of its own, removed at the end, reading the
    repository's objects as alternates: nothing is written in the repository."""

    def __init__(self, repo, dry):
        self.env, self.folder = None, None
        if dry:
            objects = git(repo, 'rev-parse', '--path-format=absolute', '--git-path', 'objects').stdout.strip()
            self.folder = tempfile.mkdtemp(prefix='publication-objects-')
            self.env = dict(os.environ, GIT_OBJECT_DIRECTORY=self.folder, GIT_ALTERNATE_OBJECT_DIRECTORIES=objects)

    def __enter__(self):
        return self.env

    def __exit__(self, *_):
        if self.folder:
            shutil.rmtree(self.folder, ignore_errors=True)


def merge(repo, ours, theirs, message, env):
    """The merge commit of theirs into ours, made from git objects (no worktree, no ref); None and the conflicting
    paths when it conflicts."""
    done = merge_tree(repo, ours, theirs, '--name-only', '--no-messages', env=env)
    lines = done.stdout.splitlines()
    if done.returncode == 1:
        return None, sorted({line for line in lines[1:] if line})
    made = git(repo, 'commit-tree', lines[0], '-p', ours, '-p', theirs, '-m', message, env=env)
    return made.stdout.strip(), []
