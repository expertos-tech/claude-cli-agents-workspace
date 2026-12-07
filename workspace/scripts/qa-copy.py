"""A disposable copy of a work clone for a qa agent (mutation testing, SonarQube), the scope of its difference, and a
proof that the clone itself did not change.

Usage: python3 -I -B scripts/qa-copy.py copy <clone>
       python3 -I -B scripts/qa-copy.py scope <copy> --base <ref> --tool <tool> [--path <folder>]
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
        installs' finders) or of a conda env (any folder holding conda-meta/), and in every *.pth, *.egg-link and
        direct_url.json file; a whole path only, so /x/billing-api-2 is left alone when the clone is /x/billing-api.
        In those files any other absolute path that lands in the clone through a link (a venv made through a
        symlinked alias of the clone) is rewritten too: the shortest leading part of it whose real path lies in the
        clone is replaced by its place in the copy. A conda env's binary files that hold the clone's path are not
        rewritten: one "note:" line per conda env names it, and verify catches any write back into the clone.
        Every __pycache__ folder outside a virtualenv or a conda env is left out of the copy, so no bytecode
        (hash-based or not) stands in for a changed source. Sockets and pipes are skipped.
        Refused: a folder that is no work tree top, a .git file (a linked worktree or a submodule), a clone that
        holds tmp/qa/ itself.
scope <copy> --base <ref> --tool <tool> [--path <folder>]
        <copy> is a folder made by copy (a direct child of tmp/qa/; anything else is refused, exit 2). From
        git diff --unified=0 --no-renames <merge-base of <ref> and HEAD> in the copy (the work tree, so uncommitted
        changes count), only the added or changed lines of source files: deleted files are left out, and so are
        test files (*.test.*, *.spec.*, *_test.go, test_*.py, *_test.py, and anything under a __tests__/, test/ or
        tests/ folder, src/test/ included). Sorted by path, then line. Prints the argument for <tool>:
          stryker        --mutate <path:start-end,...>          (.js .jsx .ts .tsx .mjs .cjs)
          pit            -DtargetClasses=<fqcn,...> -DexcludedMethods=<name,...>
                                                                (src/main/java/**.java, src/main/kotlin/**.kt)
          mutmut         '<glob>' '<glob>' ...                  (.py; mutmut run takes them as mutant names)
          mutmut-modules the changed .py paths, one per line
          stryker-net    --since:<merge-base sha>               (when a .cs file changed)
          gremlins       --diff <merge-base sha>                (when a .go file changed)
          cargo-mutants  --in-diff .qa-in-diff.patch            (writes the diff of the changed .rs files there)
          files          the changed source files, one per line
        mutmut: one glob per changed function or method, sorted, each quoted for a shell, on one line:
        '*<module>.x_<function>__mutmut_*' or '*<module>.xǁ<Class>ǁ<method>__mutmut_*', <module> the dotted path
        of the file without .py and without a leading src. (as mutmut names it; .__init__. drops out), the leading
        * for a source-root prefix. A changed line is given to the top-level function or the method of a top-level
        class that holds it (a nested function counts as the function around it, as mutmut mangles it); a changed
        line outside any function (module level, a class body) adds nothing. A file that does not parse gives
        '*<module>.*' and a "note:" on stderr.
        pit: method level, never line level (that needs a paid plugin, not used). -DtargetClasses names the
        changed classes; -DexcludedMethods (left out when empty, quoted for a shell when needed) names each method
        declared in those files whose lines hold no changed line, minus every name changed in any of them, as PIT
        matches it by name across classes. Java and Kotlin are read by a small parser (comments and string literals
        blanked, braces counted): a constructor is <init>; a changed field, initializer block or type header
        counts as a changed <init>. A file that cannot be read: no method is excluded, with a "note:" on stderr.
        --path <folder>: for a tool run from a folder of the copy (a monorepo's backend/ or frontend/), <folder>
        relative to the copy's top (. is the top). Only the changed files under it are in scope, and every path the
        tool gets is relative to it: stryker's paths, mutmut's module names, the mutmut-modules and files lists;
        cargo-mutants' patch is written to <folder>/.qa-in-diff.patch with its paths relative to <folder>. pit's
        class names and the shas of stryker-net and gremlins are the same as without it. Refused (exit 2): an
        absolute path, or one that is no folder inside the copy (through a link or .. too). Without --path,
        everything is relative to the copy's top.
        Nothing in scope (under <folder> with --path): prints nothing, exit 4.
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
Example: python3 -I -B scripts/qa-copy.py copy .work/clones/2026-12-02-billing/billing-api
         python3 -I -B scripts/qa-copy.py scope tmp/qa/20261202-101500-billing-api --base origin/developer --tool pit
"""

import argparse
import ast
import datetime
import glob
import hashlib
import json
import os
import re
import shlex
import shutil
import stat
import subprocess
import sys
import urllib.parse
import warnings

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
    'mutmut-modules': ('.py',),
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
CONDA_MARK = 'conda-meta'
PYCACHE = '__pycache__'
POINTER_NAMES = ('direct_url.json',)
POINTER_SUFFIXES = ('.pth', '.egg-link')
SNIFF = 8192
PATH_CHARS = rb'[A-Za-z0-9._~+@%-]'
LINKED_CHARS = rb'[A-Za-z0-9._~+@%\x80-\xff-]'
ABSOLUTE = re.compile(rb'(?<!' + LINKED_CHARS + rb')/' + LINKED_CHARS + rb'+(?:[/ ]' + LINKED_CHARS + rb'+)*')
FILE_URL = b'file://'
MUTMUT_SEPARATOR = 'ǁ'
FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
CONSTRUCTOR = '<init>'
OPENERS, CLOSERS = frozenset('([{'), frozenset(')]}')
JAVA_TYPES = frozenset(('class', 'interface', 'enum', 'record'))
KOTLIN_TYPES = frozenset(('class', 'interface', 'object'))
KOTLIN_DECLARATIONS = frozenset(('fun', 'val', 'var', 'class', 'interface', 'typealias'))
KOTLIN_MODIFIERS = frozenset((
    'public', 'private', 'protected', 'internal', 'abstract', 'final', 'open', 'override', 'sealed', 'data', 'enum',
    'annotation', 'inner', 'value', 'companion', 'inline', 'suspend', 'operator', 'infix', 'tailrec', 'external',
    'lateinit', 'const', 'expect', 'actual',
))  # fmt: skip
JVM_TOKEN = re.compile(r'`[^`\n]*`|(?:[^\W\d]|\$)[\w$]*|\d[\w.]*|\S')
JVM_NAME = re.compile(r'(?:`[^`\n]+`|(?:[^\W\d]|\$)[\w$]*)\Z')
JVM_LITERAL = re.compile(r'[/"\'`]')
EXCLUDABLE = re.compile(r'[^\W\d]\w*\Z')


class Refused(Exception):
    """A usage error or a path refused: exit 2."""


class Failed(Exception):
    """A failure (git failed, a copy could not be made): exit 1."""


def note(text):
    """Prints a "note:" line on stderr."""
    print(f'note: {text}', file=sys.stderr)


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
    the clone (made again pointing at the copy) and every __pycache__ outside an environment, notes the .git files of
    submodules, the environments (a virtualenv: a folder with pyvenv.cfg; a conda env: a folder with conda-meta/) and
    the files of the copy that may name a path of the clone (*.pth, *.egg-link, direct_url.json)."""

    def __init__(self, clone, dest):
        """A collector for a copy of clone made at dest."""
        self.clone, self.dest = clone, dest
        self.links, self.gitfiles, self.skipped, self.envs, self.pointers = [], [], [], [], []
        self.conda, self.roots = [], []

    def moved(self, path):
        """The place in the copy of a path of the clone."""
        return self.dest + path[len(self.clone) :]

    def __call__(self, folder, names):
        """Returns the names of folder that copytree must not copy."""
        self.mark_env(folder, names)
        in_env = any(within(folder, root) for root in self.roots)
        held = []
        for name in names:
            full = os.path.join(folder, name)
            try:
                mode = os.lstat(full).st_mode
            except OSError:
                continue
            if name == PYCACHE and not in_env and (stat.S_ISDIR(mode) or stat.S_ISLNK(mode)):
                held.append(name)
            elif stat.S_ISLNK(mode):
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

    def mark_env(self, folder, names):
        """Notes folder as an environment when it holds pyvenv.cfg (a file) or conda-meta/ (a folder), links never
        followed; called before its entries, so its __pycache__ folders are kept."""
        found = {}
        for name in (VENV_MARK, CONDA_MARK):
            if name in names:
                try:
                    found[name] = os.lstat(os.path.join(folder, name)).st_mode
                except OSError:
                    continue
        conda = stat.S_ISDIR(found.get(CONDA_MARK, 0))
        if conda or stat.S_ISREG(found.get(VENV_MARK, 0)):
            self.roots.append(folder)
            self.envs.append(self.moved(folder))
            if conda:
                self.conda.append(self.moved(folder))

    def note(self, folder, name, full):
        """Notes a regular file of the clone that the copy must fix afterwards."""
        if name == '.git' and folder != self.clone:
            self.gitfiles.append(self.moved(full))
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


def link_resolver(clone, dest):
    """A function that rewrites, in bytes, each absolute path that lands in the clone (its real path, given by any
    name: a symlinked alias of the clone, a link into it) to its place in the copy, its file:// URL form too. The
    shortest leading part of the path whose real path lies in the clone is replaced, so a last link that leaves the
    clone (a venv's bin/python3) still names the copy; a leading part that does not exist ends the search. A path
    runs across single spaces (a folder name may hold one); the part after the replaced one is kept as it is."""
    real = {}

    def resolved(path):
        """The place in the copy of an absolute path (text), or None when no leading part of it lands in the clone."""
        parts = path.split('/')
        for k in range(2, len(parts) + 1):
            prefix = '/'.join(parts[:k])
            if prefix not in real:
                real[prefix] = os.path.realpath(prefix) if os.path.lexists(prefix) else None
            target = real[prefix]
            if target is None:
                return None
            if within(target, clone):
                return dest + target[len(clone) :] + path[len(prefix) :]
        return None

    def replace(match):
        """The rewritten form of one absolute path found in the data."""
        raw = match.group()
        url = match.string[max(0, match.start() - len(FILE_URL)) : match.start()] == FILE_URL
        new = resolved(os.fsdecode(urllib.parse.unquote_to_bytes(raw) if url else raw))
        if new is None:
            return raw
        return urllib.parse.quote(os.fsencode(new)).encode('ascii') if url else os.fsencode(new)

    return lambda data: ABSOLUTE.sub(replace, data)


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
    """Points the environments and the path files of the copy at the copy: every text file under a folder holding
    pyvenv.cfg or conda-meta/ (links not followed) and every *.pth, *.egg-link or direct_url.json, with each alias of
    the clone, and any other path that lands in the clone through a link, rewritten to the copy."""
    files = set(collector.pointers)
    for env in collector.envs:
        for folder, _dirs, names in os.walk(env):
            files.update(os.path.join(folder, name) for name in names)
    exact = path_rewriter([(alias, collector.dest) for alias in aliases])
    linked = link_resolver(collector.clone, collector.dest)
    for path in sorted(files):
        rewrite(path, lambda data: linked(exact(data)))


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
    for env in collector.conda:
        note(
            f"{shown(root, env)} is a conda env: its binary files that hold the clone's path are not rewritten; "
            f'verify <clone> <digest> catches any write back into the clone'
        )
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


def in_scope(changes, tool, folder=''):
    """The files of a parsed diff in scope for a tool, sorted, each with its merged ranges; with a folder (relative to
    the top, '' for the top), only the files under it, still by their path from the top."""
    extensions = SOURCE_EXTENSIONS if tool == 'files' else TOOL_EXTENSIONS[tool]
    scope = {}
    for path in sorted(changes):
        if not changes[path] or is_test(path) or not path.endswith(extensions):
            continue
        if folder and not path.startswith(folder + '/'):
            continue
        if tool == 'pit' and pit_class(path) is None:
            continue
        scope[path] = merged(changes[path])
    return scope


def touches(ranges, first, last):
    """True when one of the line ranges meets the lines first..last."""
    return any(start <= last and end >= first for start, end in ranges)


def source_bytes(copy, path):
    """The content of a file of the copy given by its path in the diff, or None when there is no copy, or the file is
    no regular file (a link is never read) or cannot be read."""
    if copy is None:
        return None
    full = os.path.join(copy, path)
    try:
        if not stat.S_ISREG(os.lstat(full).st_mode):
            return None
        with open(full, 'rb') as handle:
            return handle.read()
    except OSError:
        return None


def mutmut_module(path):
    """The dotted module of a .py path as mutmut names it: no suffix, no leading src."""
    module = os.path.splitext(path)[0].replace('/', '.')
    return module[len('src.') :] if module.startswith('src.') else module


def mutmut_glob(module, mangled=None):
    """The glob of the mutant names of one function (its mangled name), or of a whole module when mangled is None;
    .__init__. drops out as in mutmut's names, and the leading * stands for a source-root prefix."""
    name = (f'{module}.{mangled}' if mangled else f'{module}.').replace('.__init__.', '.')
    return '*' + glob.escape(name) + ('__mutmut_*' if mangled else '*')


def first_line(node):
    """The first line of a function, its decorators included."""
    return min([node.lineno, *(decorator.lineno for decorator in node.decorator_list)])


def python_functions(tree):
    """The (first line, last line, mangled name) of each function mutmut mutates: every top-level function (x_<name>)
    and every method of a top-level class (xǁ<Class>ǁ<name>); a nested function is part of the one around it."""
    found = []
    for node in tree.body:
        if isinstance(node, FUNCTIONS):
            found.append((first_line(node), node.end_lineno, f'x_{node.name}'))
        elif isinstance(node, ast.ClassDef):
            prefix = f'x{MUTMUT_SEPARATOR}{node.name}{MUTMUT_SEPARATOR}'
            found.extend(
                (first_line(item), item.end_lineno, prefix + item.name) for item in node.body
                if isinstance(item, FUNCTIONS)
            )  # fmt: skip
    return found


def parse_python(data, path):
    """The syntax tree of a Python source, its warnings silenced; ValueError when it is missing."""
    if data is None:
        raise ValueError('not a readable regular file')
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        return ast.parse(data, filename=path)


def mutmut_globs(copy, scope):
    """The sorted globs of the mutant names of the changed functions and methods of the .py files in scope."""
    globs = set()
    for path, ranges in scope.items():
        module = mutmut_module(path)
        try:
            tree = parse_python(source_bytes(copy, path), path)
        except (SyntaxError, ValueError, RecursionError, MemoryError) as error:
            note(f'{path} does not parse ({error}): its whole module is in scope')
            globs.add(mutmut_glob(module))
            continue
        globs.update(mutmut_glob(module, name) for first, last, name in python_functions(tree)
                     if touches(ranges, first, last))  # fmt: skip
    return sorted(globs)


def literal_end(text, i, kotlin):
    """The index after the comment, string or char literal that starts at i, or None when none starts there."""
    two = text[i : i + 2]
    if two == '//':
        end = text.find('\n', i)
        return len(text) if end < 0 else end
    if two == '/*':
        return block_comment_end(text, i, kotlin)
    if text[i] == '"':
        return string_end(text, i, kotlin)
    if text[i] == "'":
        return char_end(text, i)
    return None


def block_comment_end(text, i, kotlin):
    """The index after a block comment starting at i; Kotlin's nest."""
    depth, j = 0, i
    while j < len(text):
        two = text[j : j + 2]
        if two == '/*' and (kotlin or depth == 0):
            depth, j = depth + 1, j + 2
        elif two == '*/':
            depth, j = depth - 1, j + 2
            if depth == 0:
                return j
        else:
            j += 1
    return len(text)


def string_end(text, i, kotlin):
    """The index after a string literal starting at i: "..." with escapes, or a text block or raw string \"\"\"...\"\"\"
    (escapes in Java's only); Kotlin's ${...} templates may hold strings and braces. An unclosed "..." ends at the end
    of its line."""
    triple = text.startswith('"""', i)
    j = i + 3 if triple else i + 1
    while j < len(text):
        if triple and text.startswith('"""', j):
            j += 3
            while j < len(text) and text[j] == '"':
                j += 1
            return j
        char = text[j]
        if not triple and char in '"\n':
            return j + 1 if char == '"' else j
        if char == '\\' and not (triple and kotlin):
            j += 2
        elif kotlin and text.startswith('${', j):
            j = template_end(text, j + 2)
        else:
            j += 1
    return len(text)


def template_end(text, i):
    """The index after the closing brace of a Kotlin ${...} template whose code starts at i."""
    depth = 1
    while i < len(text):
        end = literal_end(text, i, True)
        if end is not None:
            i = end
            continue
        if text[i] == '{':
            depth += 1
        elif text[i] == '}':
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    return len(text)


def char_end(text, i):
    """The index after a char literal starting at i ('x', '\\'', '\\u0041'); a lone quote is one character."""
    j = i + 1
    while j < len(text) and text[j] != '\n':
        if text[j] == '\\':
            j += 2
            continue
        if text[j] == "'":
            return j + 1
        j += 1
    return i + 1


def blank_jvm(text, kotlin):
    """A Java or Kotlin source with every comment, string and char literal turned to spaces (line breaks kept), so a
    brace or a parenthesis in them never counts; a Kotlin `name` is kept as it is."""
    out, i = [], 0
    while True:
        found = JVM_LITERAL.search(text, i)
        if found is None:
            out.append(text[i:])
            return ''.join(out)
        start = found.start()
        out.append(text[i:start])
        if text[start] == '`':
            end = text.find('`', start + 1)
            end = start + 1 if end < 0 or '\n' in text[start:end] else end + 1
            out.append(text[start:end])
        else:
            end = literal_end(text, start, kotlin)
            if end is None:
                end = start + 1
                out.append(text[start])
            else:
                out.append(re.sub(r'[^\n]', ' ', text[start:end]))
        i = end


def jvm_tokens(text):
    """The tokens of a blanked source: (text, line, first on its line)."""
    found, line, position, last = [], 1, 0, 0
    for match in JVM_TOKEN.finditer(text):
        line += text.count('\n', position, match.start())
        position = match.start()
        found.append((match.group(), line, line != last))
        last = line
    return found


class JvmMembers:
    """The method declarations of a Java or Kotlin source with the lines each spans (from its annotations to its
    closing brace, or for Kotlin to the start of the next declaration), and the lines of the types' code outside any
    method (a field, an initializer block, an enum's constants, a type header), which is constructor code."""

    def __init__(self, text, kotlin):
        """Reads the source."""
        self.kotlin = kotlin
        self.tokens = jvm_tokens(blank_jvm(text, kotlin))
        self.methods, self.inits = [], []
        self.body(0, 0, '', False)

    def text(self, i):
        """The text of token i, or '' outside the tokens."""
        return self.tokens[i][0] if 0 <= i < len(self.tokens) else ''

    def line(self, i):
        """The line of token i."""
        return self.tokens[i][1]

    def skip(self, i):
        """The index after the bracket group that opens at i, its nested groups included."""
        depth = 0
        for j in range(i, len(self.tokens)):
            if self.tokens[j][0] in OPENERS:
                depth += 1
            elif self.tokens[j][0] in CLOSERS:
                depth -= 1
                if depth == 0:
                    return j + 1
        return len(self.tokens)

    def qualified(self, i):
        """The index after a dotted name starting at i (none: i)."""
        if not JVM_NAME.match(self.text(i)):
            return i
        i += 1
        while self.text(i) == '.' and JVM_NAME.match(self.text(i + 1)):
            i += 2
        return i

    def annotation(self, i):
        """The index after the annotation at i: @Name, @a.b.Name, @get:Name, with its arguments, or Kotlin's @[A B];
        Java's @interface stops before interface."""
        i += 1
        if self.text(i) == 'interface':
            return i
        if self.text(i) == '[':
            return self.skip(i)
        i = self.qualified(i)
        if self.text(i) == ':' and JVM_NAME.match(self.text(i + 1)):
            i = self.qualified(i + 1)
        return self.skip(i) if self.text(i) == '(' else i

    def body(self, i, level, type_name, enum):
        """Reads the members of a type body (level 0: the file) from i; returns the index after its closing brace."""
        if enum:
            i = self.enum_constants(i)
        while i < len(self.tokens):
            if self.text(i) == '}':
                if level:
                    return i + 1
                i += 1
                continue
            i = self.member(i, level, type_name)
        return i

    def enum_constants(self, i):
        """Reads an enum's constants up to the ; that ends them (consumed) or the closing brace (not consumed)."""
        start = i
        while i < len(self.tokens) and self.text(i) not in (';', '}'):
            i = self.skip(i) if self.text(i) in OPENERS else i + 1
        if i > start:
            self.inits.append((self.line(start), self.line(i - 1)))
        return i + 1 if self.text(i) == ';' else i

    def modifiers_end(self, i):
        """The index after the Kotlin modifiers and annotations that start at i, and whether companion is among
        them."""
        companion = False
        while self.text(i) == '@' or self.text(i) in KOTLIN_MODIFIERS:
            companion = companion or self.text(i) == 'companion'
            i = self.annotation(i) if self.text(i) == '@' else i + 1
        return i, companion

    def starts_member(self, i):
        """True when the Kotlin tokens from i open a declaration: modifiers and annotations, then fun, val, var,
        class, interface, typealias, a named object (any object after companion), init { or constructor (."""
        i, companion = self.modifiers_end(i)
        word, after = self.text(i), self.text(i + 1)
        if word == 'object':
            return companion or bool(JVM_NAME.match(after))
        return word in KOTLIN_DECLARATIONS or (word, after) in (('init', '{'), ('constructor', '('))

    def is_type(self, i, fun_at):
        """True when token i opens a type declaration (class, interface, enum and record in Java; class, interface
        and object in Kotlin, fun interface included), never a Foo.class or a T::class."""
        word, before, after = self.text(i), self.text(i - 1), self.text(i + 1)
        if word not in (KOTLIN_TYPES if self.kotlin else JAVA_TYPES) or before in ('.', ':'):
            return False
        if fun_at is not None and fun_at != i - 1:
            return False
        if word == 'object':
            return bool(JVM_NAME.match(after)) or after in ('{', ':')
        if word == 'record':
            return bool(JVM_NAME.match(after)) and self.text(i + 2) in ('(', '<')
        return bool(JVM_NAME.match(after))

    def member(self, i, level, type_name):
        """Reads one member starting at i; returns the index after it. Java's ends at ; or after a body; Kotlin's at
        ; or where the next declaration starts; either at the brace that closes the type."""
        start, marks, equals = i, {'paren': None, 'fun': None, 'fun paren': None, 'type': None}, False
        head = self.modifiers_end(i)[0] if self.kotlin else i
        while i < len(self.tokens):
            text = self.text(i)
            if text == '}' or (i > head and self.kotlin and self.tokens[i][2] and self.starts_member(i)):
                break
            if text == ';':
                i += 1
                break
            if text == '@':
                i = self.annotation(i)
                continue
            if text == '(' and not equals:
                marks['paren'] = i if marks['paren'] is None else marks['paren']
                if marks['fun'] is not None and marks['fun paren'] is None:
                    marks['fun paren'] = i
            if text == '{' and marks['type'] is not None:
                return self.type_member(start, i, level, marks['type'])
            if text in OPENERS:
                i = self.skip(i)
                if text == '{' and not self.kotlin and not equals:
                    break
                continue
            if text == '=':
                equals = True
            elif not equals and marks['type'] is None and self.is_type(i, marks['fun']):
                marks['type'] = i
            elif self.kotlin and text == 'fun' and marks['fun'] is None and not equals:
                marks['fun'] = i
            i += 1
        self.record(start, i, level, type_name, marks)
        return i

    def type_member(self, start, brace, level, type_at):
        """Reads a type declaration whose body opens at brace; its header's lines count as constructor code."""
        self.inits.append((self.line(start), self.line(brace)))
        after = self.text(type_at + 1)
        name = after if JVM_NAME.match(after) else 'Companion'
        enum = any(self.text(k) == 'enum' for k in range(start, type_at + 1))
        return self.body(brace + 1, level + 1, name, enum)

    def method_name(self, type_name, marks):
        """The name of the method a member declares (<init> for a constructor), or None."""
        if marks['type'] is not None:
            return None
        if self.kotlin:
            paren = marks['fun paren']
            if paren is not None and paren - 1 > marks['fun'] and JVM_NAME.match(self.text(paren - 1)):
                return self.text(paren - 1)
            paren = marks['paren']
            return CONSTRUCTOR if paren is not None and self.text(paren - 1) == 'constructor' else None
        paren = marks['paren']
        if paren is None or not JVM_NAME.match(self.text(paren - 1)):
            return None
        return CONSTRUCTOR if self.text(paren - 1) == type_name else self.text(paren - 1)

    def record(self, start, end, level, type_name, marks):
        """Notes a member with no type body: a method, else the type's code (inside a type, or a body-less type)."""
        lines = (self.line(start), self.line(end - 1))
        name = self.method_name(type_name, marks)
        if name:
            self.methods.append((name, *lines))
        elif level or marks['type'] is not None:
            self.inits.append(lines)


def jvm_names(data, kotlin, ranges):
    """The (declared, changed) method names of a Java or Kotlin source for the changed line ranges; a changed line in
    a type's code outside any method changes <init>."""
    members = JvmMembers(data.decode('utf-8', errors='replace'), kotlin)
    declared = {name for name, _first, _last in members.methods}
    changed = {name for name, first, last in members.methods if touches(ranges, first, last)}
    if any(touches(ranges, first, last) for first, last in members.inits):
        changed.add(CONSTRUCTOR)
    return declared, changed


def pit_argument(copy, scope):
    """The PIT arguments: the changed classes, and the methods declared there with no changed line, by name, minus
    every name changed in any of them (excludedMethods matches names across classes); no exclusion when a file
    cannot be read."""
    classes = shlex.quote('-DtargetClasses=' + ','.join(sorted({pit_class(p) for p in scope})))
    declared, changed = set(), set()
    for path, ranges in scope.items():
        data = source_bytes(copy, path)
        if data is None:
            note(f'{path} cannot be read: no method is excluded')
            return classes
        try:
            found, touched = jvm_names(data, path.endswith('.kt'), ranges)
        except RecursionError:
            note(f'{path} nests too deep to read: no method is excluded')
            return classes
        declared |= found
        changed |= touched
    excluded = sorted(n for n in declared - changed if n == CONSTRUCTOR or EXCLUDABLE.match(n))
    if not excluded:
        return classes
    return f'{classes} ' + shlex.quote('-DexcludedMethods=' + ','.join(excluded))


def tool_argument(tool, scope, base, copy=None):
    """The text scope prints for a tool, from the files in scope, the merge-base sha and the copy (mutmut and pit
    read the changed sources there); empty when nothing of the scope is mutated."""
    if tool == 'stryker':
        return '--mutate ' + ','.join(f'{p}:{s}-{e}' for p, ranges in scope.items() for s, e in ranges)
    if tool == 'pit':
        return pit_argument(copy, scope)
    if tool == 'mutmut':
        return ' '.join(shlex.quote(found) for found in mutmut_globs(copy, scope))
    if tool == 'stryker-net':
        return f'--since:{base}'
    if tool == 'gremlins':
        return f'--diff {base}'
    if tool == 'cargo-mutants':
        return f'--in-diff {PATCH_NAME}'
    return '\n'.join(scope)


def scope_folder(copy, given):
    """The folder of --path relative to the copy's top, as diff paths are written ('' for the top or no --path), or
    Refused when it is absolute or no folder inside the copy."""
    if given is None:
        return ''
    if not given or os.path.isabs(given):
        raise Refused(f'--path is not a folder relative to the copy: {given!r}')
    real = os.path.realpath(os.path.join(copy, given))
    if not within(real, copy) or not os.path.isdir(real):
        raise Refused(f'--path is not a folder inside the copy: {given}')
    folder = os.path.relpath(real, copy)
    return '' if folder == '.' else folder.replace(os.sep, '/')


def write_patch(copy, folder, base, scope):
    """Writes the diff of the files in scope for cargo-mutants to <folder>/.qa-in-diff.patch, its paths relative to
    the folder (the copy's top when folder is '')."""
    options = DIFF_OPTIONS
    if folder:
        options = tuple(f'--relative={folder}/' if o == '--no-relative' else o for o in DIFF_OPTIONS)
    patch = git(copy, 'diff', *options, base, '--', *(f':(literal){p}' for p in scope))
    if patch is None:
        raise Failed('git diff failed in the copy')
    with open(os.path.join(copy, folder, PATCH_NAME), 'w', encoding='utf-8') as handle:
        handle.write(patch)


def cmd_scope(root, copy_arg, ref, tool, path=None):
    """scope: prints the argument of the tool for the difference of a copy, its paths relative to the folder of
    --path when given; returns the exit code."""
    copy = copy_folder(root, copy_arg)
    if not ref or ref.startswith('-'):
        raise Refused(f'not a ref: {ref!r}')
    folder = scope_folder(copy, path)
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
    scope = in_scope(parse_diff(diff), tool, folder)
    if not scope:
        return EXIT_EMPTY
    if tool == 'cargo-mutants':
        write_patch(copy, folder, base, scope)
    if folder and tool != 'pit':
        scope = {p[len(folder) + 1 :]: ranges for p, ranges in scope.items()}
        copy = os.path.join(copy, folder)
    argument = tool_argument(tool, scope, base, copy)
    if not argument:
        return EXIT_EMPTY
    print(argument)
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
    scope.add_argument('--path')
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
            return cmd_scope(root, args.copy, args.base, args.tool, args.path)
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
