"""A disposable copy of a work clone for a qa agent (mutation testing, SonarQube), the scope of its difference, and a
proof that the clone itself did not change.

Usage: python3 -I -B scripts/qa-copy.py copy <clone>
       python3 -I -B scripts/qa-copy.py scope <copy> --base <ref> --tool <tool>
       python3 -I -B scripts/qa-copy.py snapshot <clone>
       python3 -I -B scripts/qa-copy.py verify <clone> <digest>
       python3 -I -B scripts/qa-copy.py remove <copy>
       python3 -I -B scripts/qa-copy.py --help

copy <clone>
        <clone> is the top folder of a git work tree whose .git is a folder. Copies it whole (.git and ignored files
        such as node_modules included, symlinks kept as links) to <workspace root>/tmp/qa/<yyyymmdd-hhmmss>-<name>
        (-2, -3... when it exists), and prints "copy: <path relative to the workspace root>", the form
        scripts/sonar.sh scan --path takes. Nothing is written inside <clone>. In the copy only: every remote is
        removed (its remote-tracking branches are kept, so origin/<branch> still works as a base), core.hooksPath
        points at an empty folder and every transport protocol is set to never, so nothing done there pushes,
        fetches or runs the clone's hooks; the same for each git folder under .git/modules. A link with an absolute
        target inside the clone, a submodule's absolute gitdir or core.worktree, and a relative alternates entry are
        pointed at the copy (or, for alternates, at the clone's objects, read only). So no tool run in the copy
        writes back into the clone, every occurrence of the clone's absolute path (its real path and the path given,
        and their file:// URL form) is rewritten to the copy's path in each text file (no NUL byte in its first 8 KiB)
        of a Python virtualenv (any folder holding pyvenv.cfg: script shebangs, bin/activate*, pyvenv.cfg, the editable
        installs' finders) and in every *.pth, *.egg-link and direct_url.json file; a whole path only, so
        /x/billing-api-2 is left alone when the clone is /x/billing-api. Sockets and pipes are skipped.
        Refused: a folder that is no work tree top, a .git file (a linked worktree or a submodule), a clone that
        holds tmp/qa/ itself.
scope <copy> --base <ref> --tool <tool>
        <copy> is a folder made by copy (a direct child of tmp/qa/; anything else is refused, exit 2). From
        git diff --unified=0 --no-renames <merge-base of <ref> and HEAD> in the copy (the work tree, so uncommitted
        changes count), only the added or changed lines of source files: deleted files are left out, and so are
        test files (*.test.*, *.spec.*, *_test.go, test_*.py, *_test.py, and anything under a __tests__/, test/ or
        tests/ folder, src/test/ included). Sorted by path, then line. Prints the argument for <tool>:
          stryker        --mutate <path:start-end,...>          (.js .jsx .ts .tsx .mjs .cjs)
          pit            -DtargetClasses=<fqcn,...>             (src/main/java/**.java, src/main/kotlin/**.kt)
          mutmut         the changed .py paths, one per line
          stryker-net    --since:<merge-base sha>               (when a .cs file changed)
          gremlins       --diff <merge-base sha>                (when a .go file changed)
          cargo-mutants  --in-diff .qa-in-diff.patch            (writes the diff of the changed .rs files there)
          files          the changed source files, one per line
        Nothing in scope: prints nothing, exit 4.
snapshot <clone>
        Prints one line, a digest of the clone's state: HEAD and its branch, every ref, .git/config, the index
        (git ls-files --stage), git status with the untracked files and the content of each modified or untracked
        file, each ignored entry (an ignored folder walked whole, links never followed: the name, type, mode, size and
        modification time of everything under it, contents not read, so a package added to an ignored .venv/ or
        node_modules/ counts) and the names at the top of the work tree (a new empty folder such as .stryker-tmp/
        counts).
        The details go to tmp/qa/.snapshots/<digest>.json (not when tmp/qa/ is inside the clone), so verify can name
        what changed. Only reads the clone: no optional lock, fsmonitor off, its filters emptied.
verify <clone> <digest>
        Exit 0 when the clone's state has that digest; 1 when it changed, with a "changed: <path>" line for each
        entry it can name (a file, HEAD, a ref, .git/config).
remove <copy>
        Deletes a copy: only a direct child of tmp/qa/ (not a link, not a dot entry); anything else is refused with
        exit 2 and nothing is deleted. Prints "removed: <path>".

Never uses the network, never installs anything, never changes a clone.
Environment: AIWP_QA_COPY_NOW  the <yyyymmdd-hhmmss> of the copy's name instead of the clock, for tests (any other
             form is refused, exit 2).
Exit codes: 0 done; 1 failed (git failed, the clone changed for verify); 2 usage error or a path refused;
4 empty scope.
Example: python3 -I -B scripts/qa-copy.py copy tmp/work/2026-12-02-billing/billing-api
         python3 -I -B scripts/qa-copy.py scope tmp/qa/20261202-101500-billing-api --base origin/developer --tool pit
"""

import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EXIT_OK, EXIT_FAILED, EXIT_USAGE, EXIT_EMPTY = 0, 1, 2, 4
TIMEOUT = 600
HOOKS_FOLDER = 'qa-no-hooks'
PATCH_NAME = '.qa-in-diff.patch'
SNAPSHOTS = '.snapshots'
PROTOCOLS = ('file', 'git', 'ssh', 'http', 'https', 'ext')
GIT_SAFE = ('--no-optional-locks', '-c', 'core.fsmonitor=false', '-c', 'log.showSignature=false')
GIT_ENV_DROP = (
    'GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_OBJECT_DIRECTORY', 'GIT_ALTERNATE_OBJECT_DIRECTORIES',
    'GIT_COMMON_DIR', 'GIT_NAMESPACE', 'GIT_CONFIG_PARAMETERS', 'GIT_CONFIG_COUNT', 'GIT_EXTERNAL_DIFF',
)  # fmt: skip
DIFF_OPTIONS = (
    '--no-renames', '--no-color', '--no-ext-diff', '--no-textconv', '--no-relative', '--src-prefix=a/',
    '--dst-prefix=b/',
)  # fmt: skip
TOOL_EXTENSIONS = {
    'stryker': ('.js', '.jsx', '.ts', '.tsx', '.mjs', '.cjs'),
    'pit': ('.java', '.kt'),
    'mutmut': ('.py',),
    'stryker-net': ('.cs',),
    'gremlins': ('.go',),
    'cargo-mutants': ('.rs',),
}
SOURCE_EXTENSIONS = tuple(
    sorted(
        {e for extensions in TOOL_EXTENSIONS.values() for e in extensions}
        | {'.mts', '.cts', '.vue', '.svelte', '.rb', '.php', '.c', '.h', '.cc', '.cpp', '.hpp', '.swift', '.scala'}
    )
)
TOOLS = (*TOOL_EXTENSIONS, 'files')
TEST_FOLDERS = ('__tests__', 'test', 'tests')
PIT_ROOTS = ('src/main/java/', 'src/main/kotlin/')
HUNK = re.compile(r'@@ -\d+(?:,(\d+))? \+(\d+)(?:,(\d+))? @@')
STATUS = ('status', '--porcelain=v1', '-z', '--no-renames')
DIGEST = re.compile(r'[0-9a-f]{64}\Z')
QUOTED_ESCAPES = {'a': 7, 'b': 8, 't': 9, 'n': 10, 'v': 11, 'f': 12, 'r': 13, '"': 34, '\\': 92}
FILTERS = {}
NOW_VARIABLE = 'AIWP_QA_COPY_NOW'
NOW = re.compile(r'\d{8}-\d{6}\Z')
VENV_MARK = 'pyvenv.cfg'
POINTER_NAMES = ('direct_url.json',)
POINTER_SUFFIXES = ('.pth', '.egg-link')
SNIFF = 8192
PATH_CHARS = rb'[A-Za-z0-9._~+@%-]'


class Refused(Exception):
    """A usage error or a path refused: exit 2."""


class Failed(Exception):
    """A failure (git failed, a copy could not be made): exit 1."""


def run(argv, cwd=None):
    """Runs a command with its output captured as text; one that cannot start or passes TIMEOUT is code 127."""
    env = {k: v for k, v in os.environ.items() if k not in GIT_ENV_DROP}
    env.update(GIT_TERMINAL_PROMPT='0', LC_ALL='C', GIT_OPTIONAL_LOCKS='0')
    try:
        return subprocess.run(
            argv, cwd=cwd, env=env, capture_output=True, text=True, encoding='utf-8', errors='replace',
            timeout=TIMEOUT, check=False,
        )  # fmt: skip
    except (OSError, subprocess.TimeoutExpired) as error:
        return subprocess.CompletedProcess(argv, 127, '', str(error))


def filter_options(path):
    """The -c options that empty every clean, smudge and process filter a repository's configuration names, so no
    git call here runs one of its programs."""
    if path not in FILTERS:
        found = run(['git', *GIT_SAFE, '-C', path, 'config', '--name-only', '--get-regexp', r'^filter\..*\.']).stdout
        drivers = sorted({key[len('filter.') :].rsplit('.', 1)[0] for key in found.split()})
        FILTERS[path] = [o for d in drivers for k in ('clean', 'smudge', 'process') for o in ('-c', f'filter.{d}.{k}=')]
    return FILTERS[path]


def git(path, *args):
    """The output of a git command in a work tree, or None when git fails. Nothing of the repository runs: no optional
    lock, fsmonitor off, its filters emptied, no signature check."""
    result = run(['git', *GIT_SAFE, *filter_options(path), '-C', path, *args])
    return result.stdout if result.returncode == 0 else None


def git_file(config, *args):
    """Runs git config on one configuration file only (never its includes); returns the output, or None on failure."""
    result = run(['git', 'config', '--file', config, *args])
    return result.stdout if result.returncode == 0 else None


def within(path, parent):
    """True when a normalized absolute path is the parent itself or lies under it."""
    return path == parent or path.startswith(parent.rstrip(os.sep) + os.sep)


def qa_folder(root):
    """The real path of <root>/tmp/qa (it may not exist yet)."""
    return os.path.realpath(os.path.join(root, 'tmp', 'qa'))


def shown(root, path):
    """A path as printed: relative to the workspace root when under it, else absolute."""
    real_root = os.path.realpath(root)
    return os.path.relpath(path, real_root) if within(path, real_root) else path


def locate(root, path):
    """The absolute form of a path given on the command line: from the current folder, else from the workspace root."""
    if os.path.isabs(path) or os.path.lexists(path):
        return os.path.abspath(path)
    return os.path.abspath(os.path.join(root, path))


def work_tree(path):
    """The real path of a work tree's top folder given as path, or Refused when it is none."""
    real = os.path.realpath(path)
    if not os.path.isdir(real):
        raise Refused(f'not a folder: {path}')
    top = git(real, 'rev-parse', '--show-toplevel')
    if top is None or not top.strip():
        raise Refused(f'not a git work tree: {path}')
    top = os.path.realpath(top.strip())
    if top != real:
        raise Refused(f'not the top folder of its work tree: {path} (the top is {top})')
    return real


def stamp():
    """The <yyyymmdd-hhmmss> of a copy's name: AIWP_QA_COPY_NOW when set (for tests), else the clock."""
    value = os.environ.get(NOW_VARIABLE)
    if value is None:
        return f'{datetime.datetime.now():%Y%m%d-%H%M%S}'
    if not NOW.match(value):
        raise Refused(f'{NOW_VARIABLE} must be <yyyymmdd-hhmmss>: {value!r}')
    return value


def copy_name(qa, clone):
    """A free folder name for a copy of clone under qa: <yyyymmdd-hhmmss>-<name>, -2, -3... when taken."""
    name = re.sub(r'[^A-Za-z0-9._-]', '-', os.path.basename(clone)).lstrip('.') or 'clone'
    base = os.path.join(qa, f'{stamp()}-{name}')
    candidate, n = base, 2
    while os.path.lexists(candidate):
        candidate, n = f'{base}-{n}', n + 1
    return candidate


class Collector:
    """The ignore callback of the copy: skips sockets and pipes, holds back the links with an absolute target inside
    the clone (made again pointing at the copy), notes the .git files of submodules, the virtualenvs (a folder with
    pyvenv.cfg) and the files of the copy that may name a path of the clone (*.pth, *.egg-link, direct_url.json)."""

    def __init__(self, clone, dest):
        """A collector for a copy of clone made at dest."""
        self.clone, self.dest = clone, dest
        self.links, self.gitfiles, self.skipped, self.envs, self.pointers = [], [], [], [], []

    def moved(self, path):
        """The place in the copy of a path of the clone."""
        return self.dest + path[len(self.clone) :]

    def __call__(self, folder, names):
        """Returns the names of folder that copytree must not copy."""
        held = []
        for name in names:
            full = os.path.join(folder, name)
            try:
                mode = os.lstat(full).st_mode
            except OSError:
                continue
            if stat.S_ISLNK(mode):
                target = os.readlink(full)
                if os.path.isabs(target) and within(os.path.normpath(target), self.clone):
                    self.links.append((self.moved(os.path.normpath(target)), self.moved(full)))
                    held.append(name)
            elif stat.S_ISREG(mode):
                self.note(folder, name, full)
            elif not stat.S_ISDIR(mode):
                self.skipped.append(self.moved(full))
                held.append(name)
        return held

    def note(self, folder, name, full):
        """Notes a regular file of the clone that the copy must fix afterwards."""
        if name == '.git' and folder != self.clone:
            self.gitfiles.append(self.moved(full))
        elif name == VENV_MARK:
            self.envs.append(self.moved(folder))
        elif name in POINTER_NAMES or name.endswith(POINTER_SUFFIXES):
            self.pointers.append(self.moved(full))


def writable(function, path, _info):
    """The error handler of rmtree: makes the entry and its folder writable and tries once more."""
    for entry in (os.path.dirname(path), path):
        try:
            os.chmod(entry, stat.S_IRWXU, follow_symlinks=False)
        except (OSError, NotImplementedError):
            pass
    function(path)


def delete(path):
    """Deletes a folder tree, read-only entries included; links are removed, never followed."""
    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=writable)
    else:  # pragma: no cover - the coverage image runs a newer Python
        shutil.rmtree(path, onerror=writable)


def git_folders(dest):
    """The git folders of a copy: its .git and every repository under .git/modules, in a stable order."""
    main = os.path.join(dest, '.git')
    found = [main]
    modules = os.path.join(main, 'modules')
    for folder, dirs, files in os.walk(modules):
        if 'HEAD' in files and 'config' in files:
            found.append(folder)
            dirs[:] = [d for d in dirs if d == 'modules']
        dirs.sort()
    return found


def repoint(dest, clone, gitdir):
    """Points one git folder of the copy away from the clone: remotes removed, hooks off, every protocol never, an
    absolute core.worktree under the clone and the relative alternates entries rewritten."""
    config = os.path.join(gitdir, 'config')
    keys = git_file(config, '--name-only', '--get-regexp', r'^remote\.') or ''
    for section in sorted({key.rsplit('.', 1)[0] for key in keys.split()}):
        if git_file(config, '--remove-section', section) is None:
            raise Failed(f'could not remove {section} from {config}')
    worktree = (git_file(config, '--get', 'core.worktree') or '').strip()
    if os.path.isabs(worktree) and within(os.path.normpath(worktree), clone):
        settings = [('core.worktree', dest + os.path.normpath(worktree)[len(clone) :])]
    else:
        settings = []
    settings.append(('core.hooksPath', os.path.join(dest, '.git', HOOKS_FOLDER)))
    settings.append(('protocol.allow', 'never'))
    settings.extend((f'protocol.{name}.allow', 'never') for name in PROTOCOLS)
    for key, value in settings:
        if git_file(config, '--replace-all', key, value) is None:
            raise Failed(f'could not set {key} in {config}')
    alternates = os.path.join(gitdir, 'objects', 'info', 'alternates')
    if os.path.isfile(alternates):
        source_objects = clone + os.path.join(gitdir, 'objects')[len(dest) :]
        with open(alternates, encoding='utf-8', errors='surrogateescape') as handle:
            lines = handle.read().splitlines()
        fixed = [line if not line or line.startswith('#') or os.path.isabs(line) else
                 os.path.normpath(os.path.join(source_objects, line)) for line in lines]  # fmt: skip
        with open(alternates, 'w', encoding='utf-8', errors='surrogateescape') as handle:
            handle.write(''.join(line + '\n' for line in fixed))


def repoint_gitfile(path, clone, dest):
    """Rewrites a submodule's .git file of the copy whose absolute gitdir lies in the clone."""
    with open(path, encoding='utf-8', errors='surrogateescape') as handle:
        text = handle.read()
    prefix, _, target = text.strip().partition('gitdir: ')
    target = os.path.normpath(target) if target else ''
    if not prefix and os.path.isabs(target) and within(target, clone):
        with open(path, 'w', encoding='utf-8', errors='surrogateescape') as handle:
            handle.write(f'gitdir: {dest}{target[len(clone) :]}\n')


def path_rewriter(pairs):
    """A function that rewrites, in bytes, each old path of pairs [(old, new), ...] to its new one, its file:// URL
    form too, only where it stands as a whole path (followed by no character a file name goes on with)."""
    mapping = {os.fsencode(old): os.fsencode(new) for old, new in pairs}
    for old, new in pairs:
        mapping.setdefault(urllib.parse.quote(old).encode('ascii'), urllib.parse.quote(new).encode('ascii'))
    alternatives = b'|'.join(re.escape(old) for old in sorted(mapping, key=len, reverse=True))
    pattern = re.compile(b'(' + alternatives + b')(?!' + PATH_CHARS + b')')
    return lambda data: pattern.sub(lambda match: mapping[match.group(1)], data)


def rewrite(path, fix):
    """Rewrites the clone's paths in one regular text file of the copy (no NUL byte in its first block); a link or a
    binary file is left as it is. The modification time moves, so a cached .pyc of the file is compiled again."""
    info = os.lstat(path)
    if not stat.S_ISREG(info.st_mode):
        return
    with open(path, 'rb') as handle:
        data = handle.read(SNIFF)
        if b'\0' in data:
            return
        data += handle.read()
    fixed = fix(data)
    if fixed == data:
        return
    os.chmod(path, stat.S_IMODE(info.st_mode) | stat.S_IWUSR)
    with open(path, 'wb') as handle:
        handle.write(fixed)
    os.chmod(path, stat.S_IMODE(info.st_mode))


def unpoint(collector, aliases):
    """Points the virtualenvs and the path files of the copy at the copy: every text file under a folder holding
    pyvenv.cfg (links not followed) and every *.pth, *.egg-link or direct_url.json, with each alias of the clone
    rewritten to the copy."""
    files = set(collector.pointers)
    for env in collector.envs:
        for folder, _dirs, names in os.walk(env):
            files.update(os.path.join(folder, name) for name in names)
    fix = path_rewriter([(alias, collector.dest) for alias in aliases])
    for path in sorted(files):
        rewrite(path, fix)


def isolate(dest, clone):
    """Cuts the copy off from remotes and hooks, then checks it through git's effective configuration."""
    os.makedirs(os.path.join(dest, '.git', HOOKS_FOLDER), exist_ok=True)
    folders = git_folders(dest)
    for gitdir in folders:
        repoint(dest, clone, gitdir)
    hooks = os.path.join(dest, '.git', HOOKS_FOLDER)
    for gitdir in folders:
        base = ['git', *GIT_SAFE, f'--git-dir={gitdir}']
        remotes = run([*base, 'remote'])
        hooks_path = run([*base, 'config', '--get', 'core.hooksPath'])
        protocol = run([*base, 'config', '--get', 'protocol.allow'])
        if remotes.returncode != 0 or remotes.stdout.strip():
            raise Failed(f'a remote is still configured in {gitdir} (an include or the global configuration)')
        if hooks_path.stdout.strip() != hooks or protocol.stdout.strip() != 'never':
            raise Failed(f'core.hooksPath or protocol.allow is set over the copy in {gitdir} (an include)')


def cmd_copy(root, clone_arg):
    """copy: makes the isolated copy of a clone; returns its path."""
    given = os.path.normpath(locate(root, clone_arg))
    clone = work_tree(given)
    if not os.path.isdir(os.path.join(clone, '.git')):
        raise Refused(f'{clone_arg}: .git is a file (a linked worktree or a submodule), not supported')
    qa = qa_folder(root)
    if within(qa, clone):
        raise Refused(f'{clone_arg} holds tmp/qa/: the copy would land inside it')
    os.makedirs(qa, exist_ok=True)
    dest = copy_name(qa, clone)
    collector = Collector(clone, dest)
    try:
        shutil.copytree(clone, dest, symlinks=True, ignore=collector)
        for target, link in collector.links:
            os.symlink(target, link)
        for path in collector.gitfiles:
            repoint_gitfile(path, clone, dest)
        unpoint(collector, sorted({clone, given}))
        isolate(dest, clone)
    except (OSError, shutil.Error, Failed) as error:
        if os.path.lexists(dest):
            delete(dest)
        raise Failed(f'the copy failed, nothing kept: {error}') from error
    for path in collector.skipped:
        print(f'skipped: {shown(root, path)} (a socket or a pipe)', file=sys.stderr)
    print(f'copy: {shown(root, dest)}')
    return dest


def copy_folder(root, path):
    """The real path of a copy given on the command line, or Refused when it is no direct child of tmp/qa/."""
    given = locate(root, path)
    real = os.path.realpath(given)
    qa = qa_folder(root)
    name = os.path.basename(real)
    if os.path.islink(given) or os.path.dirname(real) != qa or name.startswith('.') or not os.path.isdir(real):
        raise Refused(f'not a copy in tmp/qa/: {path}')
    return real


def unquote(text):
    """A path of a diff header, C-quoted by git when it holds special characters, as text."""
    if not (len(text) >= 2 and text.startswith('"') and text.endswith('"')):
        return text
    body, out, i = text[1:-1], bytearray(), 0
    while i < len(body):
        char = body[i]
        if char == '\\' and i + 1 < len(body):
            nxt = body[i + 1]
            if re.match(r'[0-7]{3}', body[i + 1 : i + 4]):
                out.append(int(body[i + 1 : i + 4], 8))
                i += 4
                continue
            out.append(QUOTED_ESCAPES.get(nxt, ord(nxt)))
            i += 2
            continue
        out.extend(char.encode('utf-8'))
        i += 1
    return out.decode('utf-8', errors='replace')


def parse_diff(text):
    """The added or changed line ranges per file of a --unified=0 diff: {path: [(start, end), ...]}; a deleted file
    is left out, a file with only deletions gets no range."""
    changes, current, old_left, new_left = {}, None, 0, 0
    for line in text.splitlines():
        if old_left > 0 or new_left > 0:
            if line.startswith('-'):
                old_left -= 1
            elif line.startswith('+'):
                new_left -= 1
            continue
        if line.startswith('diff --git '):
            current = None
        elif line.startswith('+++ '):
            target = unquote(line[4:])
            current = target[2:] if target.startswith('b/') else None
            if current is not None:
                changes.setdefault(current, [])
        elif line.startswith('@@ '):
            match = HUNK.match(line)
            if not match:
                continue
            old_left = int(match.group(1)) if match.group(1) is not None else 1
            start = int(match.group(2))
            new_left = int(match.group(3)) if match.group(3) is not None else 1
            if current is not None and new_left > 0:
                changes[current].append((start, start + new_left - 1))
    return changes


def is_test(path):
    """True when a path is a test file by its name or its folders."""
    parts = path.split('/')
    name = parts[-1]
    if any(part in TEST_FOLDERS for part in parts[:-1]):
        return True
    if '.test.' in name or '.spec.' in name or name.endswith(('_test.go', '_test.py')):
        return True
    return name.startswith('test_') and name.endswith('.py')


def merged(ranges):
    """Line ranges sorted, with overlapping or adjacent ones merged."""
    out = []
    for start, end in sorted(ranges):
        if out and start <= out[-1][1] + 1:
            out[-1] = (out[-1][0], max(out[-1][1], end))
        else:
            out.append((start, end))
    return out


def pit_class(path):
    """The fully qualified class name of a source under src/main/java or src/main/kotlin, else None."""
    for marker in PIT_ROOTS:
        if path.startswith(marker):
            rest = path[len(marker) :]
        elif '/' + marker in path:
            rest = path.split('/' + marker, 1)[1]
        else:
            continue
        return os.path.splitext(rest)[0].replace('/', '.')
    return None


def in_scope(changes, tool):
    """The files of a parsed diff in scope for a tool, sorted, each with its merged ranges."""
    extensions = SOURCE_EXTENSIONS if tool == 'files' else TOOL_EXTENSIONS[tool]
    scope = {}
    for path in sorted(changes):
        if not changes[path] or is_test(path) or not path.endswith(extensions):
            continue
        if tool == 'pit' and pit_class(path) is None:
            continue
        scope[path] = merged(changes[path])
    return scope


def tool_argument(tool, scope, base):
    """The text scope prints for a tool, from the files in scope and the merge-base sha."""
    if tool == 'stryker':
        return '--mutate ' + ','.join(f'{p}:{s}-{e}' for p, ranges in scope.items() for s, e in ranges)
    if tool == 'pit':
        return '-DtargetClasses=' + ','.join(sorted({pit_class(p) for p in scope}))
    if tool == 'stryker-net':
        return f'--since:{base}'
    if tool == 'gremlins':
        return f'--diff {base}'
    if tool == 'cargo-mutants':
        return f'--in-diff {PATCH_NAME}'
    return '\n'.join(scope)


def cmd_scope(root, copy_arg, ref, tool):
    """scope: prints the argument of the tool for the difference of a copy; returns the exit code."""
    copy = copy_folder(root, copy_arg)
    if not ref or ref.startswith('-'):
        raise Refused(f'not a ref: {ref!r}')
    top = git(copy, 'rev-parse', '--show-toplevel')
    if top is None or os.path.realpath(top.strip()) != copy:
        raise Failed(f'{copy_arg} is not the top of a git work tree')
    sha = git(copy, 'rev-parse', '--verify', '--quiet', '--end-of-options', f'{ref}^{{commit}}')
    if not sha:
        raise Failed(f'unknown ref in the copy: {ref}')
    base = git(copy, 'merge-base', sha.strip(), 'HEAD')
    if not base:
        raise Failed(f'no merge-base of {ref} and HEAD')
    base = base.strip()
    diff = git(copy, 'diff', '--unified=0', *DIFF_OPTIONS, base, '--')
    if diff is None:
        raise Failed('git diff failed in the copy')
    scope = in_scope(parse_diff(diff), tool)
    if not scope:
        return EXIT_EMPTY
    if tool == 'cargo-mutants':
        patch = git(copy, 'diff', *DIFF_OPTIONS, base, '--', *(f':(literal){p}' for p in scope))
        if patch is None:
            raise Failed('git diff failed in the copy')
        with open(os.path.join(copy, PATCH_NAME), 'w', encoding='utf-8') as handle:
            handle.write(patch)
    print(tool_argument(tool, scope, base))
    return EXIT_OK


def entry_state(path):
    """What a file of the work tree holds, for the digest: its content hash, a link's target, or a folder mark."""
    try:
        info = os.lstat(path)
    except OSError:
        return 'missing'
    if stat.S_ISLNK(info.st_mode):
        return 'link:' + os.readlink(path)
    if stat.S_ISDIR(info.st_mode):
        return 'dir'
    digest = hashlib.sha256()
    try:
        with open(path, 'rb') as handle:
            for block in iter(lambda: handle.read(1 << 20), b''):
                digest.update(block)
    except OSError:
        return f'unreadable:{info.st_size}:{info.st_mtime_ns}'
    return f'{info.st_mode:o}:{digest.hexdigest()}'


def tree_state(top):
    """One hash of everything under a folder, walked without following links and without reading a file: each entry's
    path, type and mode, a link's target, a file's size and modification time (a folder's own time is left out, its
    entries count instead). A folder that cannot be listed counts as unreadable."""
    digest = hashlib.sha256()
    pending = [top]
    cut = len(os.fsencode(top)) + 1
    while pending:
        folder = pending.pop()
        try:
            with os.scandir(folder) as found:
                entries = sorted(found, key=lambda entry: entry.name)
        except OSError:
            digest.update(os.fsencode(folder)[cut:] + b'\0unreadable\n')
            continue
        for entry in entries:
            name = os.fsencode(entry.path)[cut:]
            try:
                info = entry.stat(follow_symlinks=False)
                if stat.S_ISLNK(info.st_mode):
                    line = b'link:' + os.fsencode(os.readlink(entry.path))
                elif stat.S_ISDIR(info.st_mode):
                    line = f'dir:{info.st_mode:o}'.encode()
                    pending.append(entry.path)
                else:
                    line = f'{info.st_mode:o}:{info.st_size}:{info.st_mtime_ns}'.encode()
            except OSError:
                line = b'missing'
            digest.update(name + b'\0' + line + b'\n')
    return digest.hexdigest()


def ignored_state(path):
    """What an ignored entry holds: a folder's whole tree by name, type, mode, size and time (tree_state), a link's
    target, else a file's size and time."""
    try:
        info = os.lstat(path)
        if stat.S_ISLNK(info.st_mode):
            return 'link:' + os.readlink(path)
    except OSError:
        return 'missing'
    if stat.S_ISDIR(info.st_mode):
        return 'dir:' + tree_state(path)
    return f'{info.st_size}:{info.st_mtime_ns}'


def porcelain(text):
    """The (code, path) entries of git status --porcelain=v1 -z --no-renames."""
    return [(item[:2], item[3:].rstrip('/')) for item in text.split('\0') if len(item) > 3]


def state(clone):
    """The entries of a clone's state, a flat dict of strings."""
    entries = {}
    head = git(clone, 'rev-parse', '--verify', '--quiet', 'HEAD')
    entries['HEAD'] = head.strip() if head else 'unborn'
    branch = git(clone, 'symbolic-ref', '--quiet', 'HEAD')
    entries['HEAD ref'] = branch.strip() if branch else 'detached'
    gitdir = git(clone, 'rev-parse', '--absolute-git-dir')
    if gitdir is None:
        raise Failed('git rev-parse failed in the clone')
    try:
        with open(os.path.join(gitdir.strip(), 'config'), 'rb') as handle:
            entries['config'] = hashlib.sha256(handle.read()).hexdigest()
    except OSError:
        entries['config'] = 'missing'
    calls = (
        ('ref:', ('for-each-ref', '--format=%(objectname) %(refname)')),
        ('index:', ('ls-files', '--stage', '-z')),
        ('status:', (*STATUS, '--untracked-files=all')),
        ('ignored:', (*STATUS, '--untracked-files=normal', '--ignored=matching')),
    )
    outputs = {}
    for prefix, args in calls:
        outputs[prefix] = git(clone, *args)
        if outputs[prefix] is None:
            raise Failed(f'git {args[0]} failed in the clone')
    for line in outputs['ref:'].splitlines():
        sha, _, ref = line.partition(' ')
        entries['ref:' + ref] = sha
    for item in outputs['index:'].split('\0'):
        meta, _, path = item.partition('\t')
        if path:
            entries['index:' + path] = meta
    for code, path in porcelain(outputs['status:']):
        entries['status:' + path] = f'{code}:{entry_state(os.path.join(clone, path))}'
    for code, path in porcelain(outputs['ignored:']):
        if code == '!!':
            entries['ignored:' + path] = ignored_state(os.path.join(clone, path))
    for name in os.listdir(clone):
        if name != '.git':
            entries['top:' + name] = 'present'
    return entries


def digest_of(entries):
    """The one-line digest of a state."""
    return hashlib.sha256(json.dumps(entries, sort_keys=True).encode('utf-8', 'replace')).hexdigest()


def snapshot_file(root, digest):
    """Where the details of a snapshot are kept."""
    return os.path.join(qa_folder(root), SNAPSHOTS, digest + '.json')


def cmd_snapshot(root, clone_arg):
    """snapshot: prints the digest of a clone's state and keeps its details outside the clone."""
    clone = work_tree(locate(root, clone_arg))
    entries = state(clone)
    digest = digest_of(entries)
    if not within(qa_folder(root), clone):
        path = snapshot_file(root, digest)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as handle:
            json.dump(entries, handle, sort_keys=True)
    print(digest)
    return EXIT_OK


def named(key):
    """The name printed for an entry of the state."""
    if key in ('HEAD', 'HEAD ref'):
        return 'HEAD'
    if key == 'config':
        return '.git/config'
    return key.partition(':')[2]


def cmd_verify(root, clone_arg, digest):
    """verify: exit 0 when the clone's state has the digest, 1 naming what changed."""
    if not DIGEST.match(digest or ''):
        raise Refused(f'not a digest of snapshot: {digest!r}')
    clone = work_tree(locate(root, clone_arg))
    entries = state(clone)
    if digest_of(entries) == digest:
        print('unchanged')
        return EXIT_OK
    try:
        with open(snapshot_file(root, digest), encoding='utf-8') as handle:
            before = json.load(handle)
    except (OSError, ValueError):
        before = None
    if not isinstance(before, dict):
        print('changed: the clone (the details of the snapshot are not kept)')
        return EXIT_FAILED
    keys = sorted(k for k in set(before) | set(entries) if before.get(k) != entries.get(k))
    for name in sorted({named(k) for k in keys}):
        print(f'changed: {name}')
    return EXIT_FAILED


def cmd_remove(root, copy_arg):
    """remove: deletes a copy of tmp/qa/."""
    copy = copy_folder(root, copy_arg)
    delete(copy)
    print(f'removed: {shown(root, copy)}')
    return EXIT_OK


class Parser(argparse.ArgumentParser):
    """An argument parser whose errors are Refused, so main prints them in the script's form."""

    def error(self, message):
        """Raises Refused with the message."""
        raise Refused(message)


def parse_args(argv):
    """The parsed command line."""
    parser = Parser(prog='qa-copy.py', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest='command', required=True, parser_class=Parser)
    commands.add_parser('copy', add_help=False).add_argument('clone')
    scope = commands.add_parser('scope', add_help=False)
    scope.add_argument('copy')
    scope.add_argument('--base', required=True)
    scope.add_argument('--tool', required=True, choices=TOOLS)
    commands.add_parser('snapshot', add_help=False).add_argument('clone')
    verify = commands.add_parser('verify', add_help=False)
    verify.add_argument('clone')
    verify.add_argument('digest')
    commands.add_parser('remove', add_help=False).add_argument('copy')
    return parser.parse_args(argv)


def main(argv=None, root=ROOT):
    """Runs one command; returns the exit code."""
    argv = sys.argv[1:] if argv is None else argv
    if not argv or any(a in ('--help', '-h') for a in argv):
        print(__doc__, file=sys.stdout if argv else sys.stderr)
        return EXIT_OK if argv else EXIT_USAGE
    try:
        args = parse_args(argv)
        if args.command == 'copy':
            cmd_copy(root, args.clone)
            return EXIT_OK
        if args.command == 'scope':
            return cmd_scope(root, args.copy, args.base, args.tool)
        if args.command == 'snapshot':
            return cmd_snapshot(root, args.clone)
        if args.command == 'verify':
            return cmd_verify(root, args.clone, args.digest)
        return cmd_remove(root, args.copy)
    except Refused as error:
        print(f'error: {error}', file=sys.stderr)
        return EXIT_USAGE
    except Failed as error:
        print(f'error: {error}', file=sys.stderr)
        return EXIT_FAILED


if __name__ == '__main__':
    sys.exit(main())
