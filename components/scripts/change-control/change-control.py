#!/usr/bin/env python3
"""change-control: what a change in a git repository needs, decided from its diff alone, the same way every time.

Usage:
  change-control.py <repo> [--base <ref> | --commit <rev>] [--config <file>] [--exclude <glob>]... [--wide] [--json]
                    [--dry-run]

What it reads:
  (default)       the working tree (staged, unstaged and untracked files git does not ignore) against HEAD
  --base <ref>    the working tree against the merge base of HEAD and <ref>: all the work of a branch
  --commit <rev>  one commit against its first parent, read from git objects: no checkout, nothing written

What it prints, always in the same order, sorted, with no clock and no environment in it:
  CHANGES       each changed path, its status (A added, M modified, D deleted, R renamed, T type) and its kind
  CHECKS        the checks it ran itself on the changed lines (JSON, TOML, Python and shell syntax, Markdown links
                and @ pointers, conflict markers), then the lint and format command of each kind, changed files only
  TESTS         each test to run, with why; a changed source no test covers: WRITE A TEST. A Python test runs through
                its package's own runner when it has one (a shell test script in its folder or above that runs the
                Python tests), with --only <module>. when the runner takes --only; else by itself when it has a
                __main__, else with python3 -m unittest, or python3 -m pytest when it imports pytest
  DEPENDENTS    where what changed is used: who cites a changed Markdown section or step, who imports the whole file;
                the code that runs a changed script or module, the documents that use a changed option of it; the
                readers of a changed configuration and its changed keys. Then the conflicts to read: for a new or
                changed rule (an instructions file), the lines of the other rules on the same subject (a code span,
                an option or a file name of its changed lines), marked when one of the two lines negates and the
                other does not; for a new or changed script, the other scripts of the same file name and those that
                define a function it adds
  BROKEN        a reference to a deleted or renamed path, section or option that no longer resolves
  NOTHING ELSE  what not to run, and when to run this again

When to run it:
  - before any test of a change: it says which tests that change needs;
  - before the commit, when something changed since the last test (a change no test ran on);
  - once its tests and the build pass, commit that change at once: the next work starts from a committed green state;
  - with --base, once before a merge, for all the work of the branch; again after a merge conflict is resolved.
  Each test it names runs on its own, in any order: a partial run for the files it returns. Nothing it says makes a
  whole suite the only valid proof.

Config, optional JSON (--config): {"checks": {"<kind>": "<command with {files}>"},
  "tests": [{"paths": ["<glob>"], "run": "<command>"}], "exclude": ["<glob>"], "history": ["<glob>"],
  "instructions": ["<glob>"]}
  exclude: paths never listed as dependents; history: paths whose mentions record the past, never listed and never
  broken; instructions: files agents follow as rules, besides AGENTS.md, CLAUDE.md, SKILL.md and .claude/.

--dry-run: accepted, and it runs as usual: it changes nothing anyway (no file of <repo>, no ref, no commit; its
  temporary index lives in a temporary folder of its own, removed before it ends).

Exit: 0 nothing blocks; 1 a check it ran failed or a reference is BROKEN; 2 a usage or git error.

Examples:
  change-control.py .                          # before any test, and before a commit of what no test ran on
  change-control.py . --base origin/main       # before merging a branch: all its work once
  change-control.py . --commit 9d7e8e1 --json  # what one commit needed, for a machine
  change-control.py . --dry-run                # the same report as without it
"""

import argparse
import collections
import difflib
import fnmatch
import functools
import json
import os
import posixpath
import re
import subprocess
import sys
import tempfile

try:
    import tomllib
except ImportError:  # Python older than 3.11: TOML is not parsed
    tomllib = None

EMPTY_TREE = '4b825dc642cb6eb9a060e54bf8d69288fbee4904'
CODE_KINDS = {'shell', 'python', 'go', 'typescript', 'javascript', 'java', 'kotlin', 'csharp', 'rust', 'ruby', 'php'}
CONFIG_KINDS = {'json', 'yaml', 'toml', 'ini', 'xml', 'env-example'}
EXT_KIND = {
    '.md': 'markdown',
    '.markdown': 'markdown',
    '.sh': 'shell',
    '.bash': 'shell',
    '.py': 'python',
    '.go': 'go',
    '.ts': 'typescript',
    '.tsx': 'typescript',
    '.js': 'javascript',
    '.jsx': 'javascript',
    '.mjs': 'javascript',
    '.cjs': 'javascript',
    '.java': 'java',
    '.kt': 'kotlin',
    '.cs': 'csharp',
    '.rs': 'rust',
    '.rb': 'ruby',
    '.php': 'php',
    '.json': 'json',
    '.yaml': 'yaml',
    '.yml': 'yaml',
    '.toml': 'toml',
    '.ini': 'ini',
    '.cfg': 'ini',
    '.xml': 'xml',
    '.css': 'css',
    '.scss': 'css',
    '.html': 'html',
    '.tf': 'terraform',
    '.sql': 'sql',
    '.png': 'binary',
    '.jpg': 'binary',
    '.jpeg': 'binary',
    '.gif': 'binary',
    '.ico': 'binary',
    '.woff': 'binary',
    '.woff2': 'binary',
    '.ttf': 'binary',
    '.pdf': 'binary',
    '.zip': 'binary',
}
MANIFESTS = {
    'package.json',
    'package-lock.json',
    'yarn.lock',
    'pnpm-lock.yaml',
    'go.mod',
    'go.sum',
    'requirements.txt',
    'pyproject.toml',
    'poetry.lock',
    'uv.lock',
    'Pipfile',
    'Pipfile.lock',
    'Cargo.toml',
    'Cargo.lock',
    'pom.xml',
    'build.gradle',
    'build.gradle.kts',
    'Gemfile',
    'Gemfile.lock',
    'composer.json',
    'composer.lock',
}
INSTRUCTION_NAMES = {'AGENTS.md', 'CLAUDE.md', 'GEMINI.md', 'SKILL.md', '.cursorrules', 'copilot-instructions.md'}
HISTORY_NAME = re.compile(r'^(CHANGELOG|CHANGES|HISTORY|NEWS|RELEASE[-_]?NOTES)([-_.].*)?$', re.I)
FIXTURE_DIRS = {'fixtures', 'fixture', 'testdata', '__fixtures__', '__snapshots__'}
TEST_NAME = re.compile(r'^(test[-_].+|.+[-_.]test|.+\.spec|[A-Z]\w*Tests?)\.[A-Za-z0-9]+$')
LINT = {
    'shell': 'shellcheck {files}',
    'python': 'ruff check {files} && ruff format --check {files}',
    'markdown': 'markdownlint {files}',
    'yaml': 'yamllint {files}',
    'dockerfile': 'hadolint {files}',
    'go': 'gofmt -l {files} && go vet {packages}',
    'typescript': 'eslint {files} && prettier --check {files}',
    'javascript': 'eslint {files} && prettier --check {files}',
    'css': 'stylelint {files}',
    'html': 'prettier --check {files}',
    'terraform': 'terraform fmt -check {files} && tflint',
    'manifest': 'the dependency scan of the manifest (osv-scanner, npm audit, pip-audit...): {files}',
    'ci': 'actionlint {files}',
}
OPTION = re.compile(r'(?<![\w-])--[a-z][a-z0-9]*(?:-[a-z0-9]+)*')
FILE_TOKEN = re.compile(r'[\w./-]+\.(?:md|sh|py|json|ya?ml|toml|go|ts|js)(?![\w-])')
QUOTED = re.compile(r'"([^"\n]{1,80})"')
CODE_SPAN = re.compile(r'`([^`\n]{3,80})`')
NEGATION = re.compile(
    r"\b(never|not|no|nothing|none|cannot|can't|don't|doesn't|without|refuse[sd]?|forbid(?:s|den)?)\b", re.IGNORECASE
)
GENERIC_NAMES = {'__init__.py', '__main__.py', 'conftest.py', 'main.go', 'index.ts', 'index.js', 'mod.rs', 'lib.rs'}
CONFLICT_ROWS = 30
STEPS = re.compile(r'\bsteps? (\d+(?:(?:, | and | or |-)\d+)*)')
SNIPPET = 110
PUNCT = ',.;:()[]{}"\'`'


def die(message, code=2):
    """Print message to stderr and exit with code."""
    print(f'change-control: {message}', file=sys.stderr)
    sys.exit(code)


def git(repo, *args, env=None, data=None, ok=(0,)):
    """Run git in repo and return its stdout as bytes; any exit code outside ok stops with exit 2."""
    proc = subprocess.run(
        ['git', '-C', repo, '-c', 'core.quotePath=false', *args], input=data, env=env, capture_output=True, check=False
    )
    if proc.returncode not in ok:
        die(f'git {" ".join(args[:3])} failed: {proc.stderr.decode(errors="replace").strip()}')
    return proc.stdout


def snippet(text):
    """The line text, stripped and cut to SNIPPET characters."""
    text = text.strip()
    return text if len(text) <= SNIPPET else text[: SNIPPET - 3] + '...'


class Tree:
    """One side of the change: the working tree (rev None) or the tree of a commit, read without a checkout."""

    def __init__(self, repo, rev):
        """Remember repo and rev; the file list is read on first use."""
        self.repo, self.rev = repo, rev
        self._files = None
        self._dirs = None
        self._text = {}

    def files(self):
        """The sorted paths of the tree: for the working tree, tracked and untracked files git does not ignore."""
        if self._files is None:
            if self.rev:
                out = git(self.repo, 'ls-tree', '-r', '-z', '--name-only', self.rev)
                paths = [p for p in out.decode().split('\0') if p]
            else:
                out = git(self.repo, 'ls-files', '-z', '--cached', '--others', '--exclude-standard')
                paths = [p for p in out.decode().split('\0') if p and os.path.lexists(os.path.join(self.repo, p))]
            self._files = sorted(set(paths))
            self._dirs = set()
            for p in self._files:
                d = posixpath.dirname(p)
                while d and d not in self._dirs:
                    self._dirs.add(d)
                    d = posixpath.dirname(d)
        return self._files

    def has(self, path):
        """Whether path is a file of the tree."""
        return path in self._fileset()

    def has_dir(self, path):
        """Whether path is a folder of the tree."""
        self.files()
        return path in self._dirs

    def _fileset(self):
        """The paths as a set, built once."""
        if not hasattr(self, '_set'):
            self._set = set(self.files())
        return self._set

    def read(self, path):
        """The text of path, None when it is missing or binary."""
        if path not in self._text:
            data = None
            if self.rev:
                if self.has(path):
                    data = git(self.repo, 'cat-file', 'blob', f'{self.rev}:{path}')
            else:
                full = os.path.join(self.repo, path)
                if os.path.isfile(full):
                    with open(full, 'rb') as handle:
                        data = handle.read()
            self._text[path] = None if data is None or b'\0' in data[:8000] else data.decode('utf-8', 'replace')
        return self._text[path]

    def grep(self, token):
        """The lines holding token as fixed text: a sorted list of (path, line number, text)."""
        args = ['grep', '-z', '-n', '-I', '-F', '-e', token]
        args += [self.rev, '--'] if self.rev else ['--untracked', '--']
        out = git(self.repo, *args, ok=(0, 1)).decode('utf-8', 'replace')
        hits, prefix = [], f'{self.rev}:' if self.rev else ''
        for record in out.split('\n'):
            parts = record.split('\0')
            if len(parts) >= 3:
                path = parts[0][len(prefix) :] if prefix and parts[0].startswith(prefix) else parts[0]
                hits.append((path, int(parts[1]), '\0'.join(parts[2:])))
        return sorted(hits)


class Change:
    """One changed path: its status, paths, kind, roles, both texts and the changed lines of the patch."""

    def __init__(self, status, path, old_path):
        """Start with the status from the raw diff; the rest is filled by read_changes."""
        self.status, self.path, self.old_path = status, path, old_path
        self.kind, self.roles = 'text', set()
        self.new_text = self.old_text = None
        self.new_lines, self.old_lines = [], []
        self.added, self.removed = [], []
        self.hunks = []
        self.word_new = set()
        self.word_old = set()
        self.word_tokens = []
        self.words_new = {}
        self.words_old = {}
        self.hunk_options_new = {}
        self.hunk_options_old = {}
        self.mode = None


def kind_of(path, text):
    """The kind of path, from its name, its extension, then its shebang."""
    name = posixpath.basename(path)
    if name.startswith('Dockerfile') or name.endswith('.dockerfile'):
        return 'dockerfile'
    if name == 'Makefile':
        return 'makefile'
    if name.startswith('.env') and name.endswith('.example'):
        return 'env-example'
    if name in ('.gitignore', '.dockerignore', '.gitattributes'):
        return 'ignore-list'
    kind = EXT_KIND.get(posixpath.splitext(name)[1].lower())
    if kind:
        return kind
    first = (text or '').split('\n', 1)[0]
    if first.startswith('#!'):
        if 'python' in first:
            return 'python'
        if re.search(r'\b(ba|z|da)?sh\b', first):
            return 'shell'
    return 'text'


def roles_of(path, kind, config):
    """The roles of path besides its kind: test, fixture, instructions, manifest, ci, history."""
    name, parts, roles = posixpath.basename(path), path.split('/'), set()
    if FIXTURE_DIRS & set(parts[:-1]):
        roles.add('fixture')
    elif kind in CODE_KINDS and TEST_NAME.match(name):
        roles.add('test')
    if (
        name in INSTRUCTION_NAMES
        or '.claude' in parts[:-1]
        or path.startswith('.cursor/rules/')
        or any(fnmatch.fnmatch(path, g) for g in config.get('instructions', []))
    ):
        roles.add('instructions')
    if name in MANIFESTS:
        roles.add('manifest')
    if path.startswith('.github/workflows/') or name in ('.gitlab-ci.yml', 'Jenkinsfile'):
        roles.add('ci')
    if HISTORY_NAME.match(name) or any(fnmatch.fnmatch(path, g) for g in config.get('history', [])):
        roles.add('history')
    return roles


def parse_raw(data):
    """The (status, path, old path, old mode, new mode) of each entry of `git diff --raw -z`."""
    fields, entries, i = data.decode('utf-8', 'replace').split('\0'), [], 0
    while i < len(fields) and fields[i]:
        meta = fields[i].lstrip(':').split()
        status = meta[4][0]
        if status in 'RC':
            entries.append((status, fields[i + 2], fields[i + 1], meta[0], meta[1]))
            i += 3
        else:
            entries.append((status, fields[i + 1], None, meta[0], meta[1]))
            i += 2
    return entries


def parse_patch(text):
    """For each new path of a `git diff -U0` patch: (new changed lines, old changed lines, added, removed texts,
    hunks), each hunk a dict of its new anchor line and its removed and added (line number, text)."""
    result, current, old_no, new_no, hunk = {}, None, 0, 0, None
    for line in text.split('\n'):
        if line.startswith('diff --git '):
            current = None
        elif line.startswith('+++ '):
            target = line[4:]
            current = target[2:] if target.startswith('b/') else None
            if current is not None:
                result.setdefault(current, ([], [], [], [], []))
        elif line.startswith('--- '):
            source = line[4:]
            if source.startswith('a/'):
                result.setdefault('\0old:' + source[2:], None)
        elif line.startswith('@@') and current is not None:
            m = re.match(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@', line)
            old_no, new_no = int(m.group(1)), int(m.group(3))
            hunk = {'anchor': max(new_no, 1), 'removed': [], 'added': []}
            result[current][4].append(hunk)
            if m.group(4) == '0':
                result[current][0].append(max(new_no, 1))
            if m.group(2) == '0':
                result[current][1].append(max(old_no, 1))
        elif current is not None and line.startswith('+'):
            result[current][0].append(new_no)
            result[current][2].append(line[1:])
            hunk['added'].append((new_no, line[1:]))
            new_no += 1
        elif current is not None and line.startswith('-'):
            result[current][1].append(old_no)
            result[current][3].append(line[1:])
            hunk['removed'].append((old_no, line[1:]))
            old_no += 1
    return {k: v for k, v in result.items() if v is not None}


def word_changes(change):
    """The lines whose words changed, not only their wrapping, on each side, and the changed words themselves."""
    for hunk in change.hunks:
        before = collections.Counter(o for _, t in hunk['removed'] for o in OPTION.findall(t))
        after = collections.Counter(o for _, t in hunk['added'] for o in OPTION.findall(t))
        differ = {o for o in set(before) | set(after) if before[o] != after[o]}
        for n, _ in hunk['added']:
            change.hunk_options_new[n] = differ
        for n, _ in hunk['removed']:
            change.hunk_options_old[n] = differ
        old = [(w, n) for n, t in hunk['removed'] for w in t.split()]
        new = [(w, n) for n, t in hunk['added'] for w in t.split()]
        matcher = difflib.SequenceMatcher(
            a=[w.strip(PUNCT) for w, _ in old], b=[w.strip(PUNCT) for w, _ in new], autojunk=False
        )
        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag == 'equal':
                continue
            change.word_old |= {n for _, n in old[i1:i2]}
            change.word_new |= {n for _, n in new[j1:j2]}
            change.word_tokens += [w for w, _ in old[i1:i2]] + [w for w, _ in new[j1:j2]]
            for w, n in old[i1:i2]:
                change.words_old.setdefault(n, []).append(w)
            for w, n in new[j1:j2]:
                change.words_new.setdefault(n, []).append(w)
            if j1 == j2:
                change.word_new.add(new[j1 - 1][1] if j1 > 0 else hunk['anchor'])


@functools.cache
def prose_lines(kind, text):
    """The line numbers of a code text that are not code: comments, here-document bodies, Python docstrings."""
    prose, lines, delimiter, quote = set(), (text or '').split('\n'), None, None
    for number, line in enumerate(lines, 1):
        stripped = line.strip()
        if delimiter is not None:
            prose.add(number)
            if stripped == delimiter:
                delimiter = None
            continue
        if quote is not None:
            prose.add(number)
            if line.count(quote) % 2 == 1:
                quote = None
            continue
        if kind == 'python':
            for mark in ('"""', "'''"):
                if line.count(mark) % 2 == 1:
                    quote = mark
                    prose.add(number)
                    break
            if quote is not None:
                continue
            if stripped.startswith(('"""', "'''")) and line.count(stripped[:3]) >= 2:
                prose.add(number)
                continue
        if kind == 'shell':
            here = re.search(r'(?<!<)<<-?\s*([\'"]?)([A-Za-z_]\w*)\1', line)
            if here:
                delimiter = here.group(2)
        if (stripped.startswith('#') and not stripped.startswith('#!')) or stripped.startswith('//'):
            prose.add(number)
    return prose


def subject_options(kind, text, number):
    """The options a line is about: those at the head of its paragraph (a help entry, a case arm), none when its
    paragraph has no option at its head."""
    lines = (text or '').split('\n')
    for i in range(min(number, len(lines)), max(number - 15, 0), -1):
        line = lines[i - 1]
        if not line.strip():
            return set()
        head = re.match(r'^\s{0,6}((?:\[?--?[a-z][\w-]*\]?(?:[ =][<\[][^>\]]*[>\]])?[ ,|/]*)+)', line)
        if head:
            return set(OPTION.findall(head.group(1))[:1])
        if kind == 'shell' and i != number and line.strip().endswith(';;'):
            return set()
    return set()


@functools.cache
def enclosing_conditions(kind, text):
    """For each line number, the texts of the conditions it runs under: the if, elif or else (its if's condition), the
    case arm and the loop that hold it (shell); the if, elif, else and while above it by indentation (Python)."""
    lines, result, stack = (text or '').split('\n'), {}, []
    prose = prose_lines(kind, text)
    if kind == 'shell':
        for number, line in enumerate(lines, 1):
            result[number] = tuple(t for k, t in stack if k != 'func')
            s = line.strip()
            if number in prose or not s:
                continue
            if re.match(r'^(if|while|until|for)\b', s) and not re.search(r'\b(fi|done)\s*;?\s*$', s):
                stack.append(('if' if s.startswith('if') else 'loop', s))
            elif re.match(r'^elif\b', s) and stack:
                stack[-1] = ('if', s)
            elif re.match(r'^(fi|done)\b', s) and stack:
                stack.pop()
            elif re.match(r'^case\b.*\bin\s*$', s):
                stack.append(('case', s))
            elif re.match(r'^esac\b', s):
                while stack and stack[-1][0] == 'arm':
                    stack.pop()
                if stack and stack[-1][0] == 'case':
                    stack.pop()
            elif stack and stack[-1][0] == 'case' and re.match(r'^[^()]+\)', s) and not s.endswith(';;'):
                stack.append(('arm', s))
            elif s.endswith(';;') and stack and stack[-1][0] == 'arm':
                stack.pop()
            elif re.match(r'^(function\s+)?[\w:-]+\s*\(\)\s*\{?\s*$', s):
                stack.append(('func', ''))
            elif s == '}' and stack and stack[-1][0] == 'func':
                stack.pop()
    elif kind == 'python':
        for number, line in enumerate(lines, 1):
            s = line.strip()
            if number in prose or not s:
                result[number] = result.get(number - 1, ())
                continue
            indent = len(line) - len(line.lstrip())
            popped = None
            while stack and stack[-1][0] >= indent:
                popped = stack.pop()
            result[number] = tuple(t for _, t in stack if t)
            m = re.match(r'^(if|elif|else|while|for|with|try|except|finally|def|class|async def)\b.*:\s*(#.*)?$', s)
            if m:
                word = m.group(1)
                if word in ('if', 'while'):
                    stack.append((indent, s))
                elif word in ('elif', 'else'):
                    stack.append((indent, (popped[1] if popped else '') + ' ' + s))
                else:
                    stack.append((indent, ''))
    return result


def option_refs(text, options):
    """The options a text refers to by name: the option itself, a variable or attribute of that name, a literal of
    it, a case arm of it."""
    found = {o for o in options if re.search(r'(?<![\w-])' + re.escape(o) + r'(?![\w-])', text)}
    for option in options:
        for name in {option[2:], option[2:].replace('-', '_')}:
            if len(name) < 3:
                continue
            e = re.escape(name)
            pattern = (
                r'\$\{?'
                + e
                + r'\b|\b'
                + e
                + r'=|=\s*["\']?'
                + e
                + r'\b|\b'
                + e
                + r'\)|["\']'
                + e
                + r'["\']'
                + r'|\bargs\.'
                + e
                + r'\b'
            )
            if re.search(pattern, text):
                found.add(option)
    return found


def is_guard(kind, line):
    """Whether a code line is itself a condition or an assignment of an option's state: its own text then scopes it."""
    s = line.strip()
    if re.match(r'^(if|elif|while|until)\b', s) or re.search(r'\[\[? |\btest ', s):
        return True
    if re.match(r'^(local\s+|export\s+|readonly\s+)?[A-Za-z_]\w*=', s) or re.match(r'^[^()]+\)\s', s + ' '):
        return True
    return kind == 'python' and bool(re.match(r'^[\w.]+\s*=', s))


def read_changes(repo, args, config):
    """The label of what is compared, the old and new trees, and the changes, each filled with its texts and lines."""
    if args.commit:
        rev = git(repo, 'rev-parse', '--verify', f'{args.commit}^{{commit}}').decode().strip()
        parents = git(repo, 'rev-list', '--parents', '-n', '1', rev).decode().split()[1:]
        old = parents[0] if parents else EMPTY_TREE
        label = f'commit {rev[:7]} against {"its first parent " + old[:7] if parents else "nothing (root)"}'
        old_tree, new_tree = Tree(repo, old), Tree(repo, rev)
        raw = git(repo, 'diff', '--raw', '-z', '-M', '--no-ext-diff', old, rev)
        patch = git(repo, 'diff', '-U0', '-M', '--no-color', '--no-ext-diff', old, rev)
    else:
        head = git(repo, 'rev-parse', '--verify', 'HEAD^{commit}').decode().strip()
        base = head
        label = f'working tree against HEAD {head[:7]}'
        if args.base:
            git(repo, 'rev-parse', '--verify', f'{args.base}^{{commit}}')
            base = git(repo, 'merge-base', 'HEAD', args.base).decode().strip()
            label = f'working tree against the merge base {base[:7]} of HEAD and {args.base}'
        old_tree, new_tree = Tree(repo, base), Tree(repo, None)
        with tempfile.TemporaryDirectory() as folder:
            env = dict(os.environ, GIT_INDEX_FILE=os.path.join(folder, 'index'))
            git(repo, 'read-tree', 'HEAD', env=env)
            git(repo, 'add', '-A', env=env)
            raw = git(repo, 'diff', '--cached', '--raw', '-z', '-M', '--no-ext-diff', base, env=env)
            patch = git(repo, 'diff', '--cached', '-U0', '-M', '--no-color', '--no-ext-diff', base, env=env)
    hunks = parse_patch(patch.decode('utf-8', 'replace'))
    changes = []
    for status, path, old_path, old_mode, new_mode in parse_raw(raw):
        change = Change(status, path, old_path if status in 'RC' else (path if status != 'A' else None))
        if status != 'D':
            change.new_text = new_tree.read(path)
        if change.old_path:
            change.old_text = old_tree.read(change.old_path)
        change.kind = kind_of(path, change.new_text if change.new_text is not None else change.old_text)
        change.roles = roles_of(path, change.kind, config)
        if old_mode != new_mode and status == 'M':
            change.mode = f'{old_mode} -> {new_mode}'
        lines = hunks.get(path, ([], [], [], [], []))
        change.new_lines, change.old_lines, change.added, change.removed, change.hunks = lines
        if status == 'D':
            change.removed = (change.old_text or '').split('\n')
        word_changes(change)
        changes.append(change)
    return label, old_tree, new_tree, sorted(changes, key=lambda c: c.path)


# ---------- Markdown structure ----------


def headings(text):
    """The ATX headings of a Markdown text outside code fences: a list of (line number, level, title)."""
    found, fence = [], None
    for number, line in enumerate((text or '').split('\n'), 1):
        mark = re.match(r'^\s*(```|~~~)', line)
        if mark:
            fence = None if fence == mark.group(1) else (fence or mark.group(1))
            continue
        if fence is None:
            m = re.match(r'^(#{1,6})\s+(.*?)\s*#*\s*$', line)
            if m:
                found.append((number, len(m.group(1)), m.group(2)))
    return found


def chain(heads, number):
    """The titles of the headings that enclose line number, outermost first; a level-1 heading is the title of the
    document, which a citation names by its file, so it is not a section."""
    stack = []
    for line, level, title in heads:
        if line > number:
            break
        stack = [h for h in stack if h[0] < level] + [(level, title)]
    return [title for level, title in stack if level > 1]


def section_names(title):
    """The names a citation may use for a heading: the title, and without its number when it is numbered."""
    m = re.match(r'^(\d+)\.\s+(.*)$', title)
    return {title, m.group(2)} if m else {title}


def step_of(lines, heads, number):
    """The step of line number: the number of its numbered heading, else of the top-level numbered item holding it."""
    for title in reversed(chain(heads, number)):
        m = re.match(r'^(\d+)\.\s', title)
        if m:
            return int(m.group(1))
    start = max([h[0] for h in heads if h[0] <= number], default=0)
    for i in range(number, start, -1):
        line = lines[i - 1] if i - 1 < len(lines) else ''
        m = re.match(r'^(\d+)\.\s', line)
        if m:
            return int(m.group(1))
        if line and not line[0].isspace() and i != number:
            return None
    return None


def slug(title):
    """The GitHub anchor of a heading title."""
    text = re.sub(r'[^\w\- ]', '', title.lower().replace('`', ''))
    return text.replace(' ', '-')


# ---------- Paths and references ----------


def unique_suffix(tree, path):
    """The shortest tail of path, in whole components, that names only that file in tree."""
    parts = path.split('/')
    for size in range(1, len(parts) + 1):
        tail = '/'.join(parts[-size:])
        if sum(1 for p in tree.files() if p == tail or p.endswith('/' + tail)) <= 1:
            return tail
    return path


def boundary(token):
    """A regex for token as a whole name: not inside a longer name."""
    return re.compile(r'(?<![\w.-])' + re.escape(token) + r'(?![\w-]|\.\w)')


def resolve(tree, citing, token):
    """The file token names from the file citing: relative to its folder, then to each folder above it; a bare name
    names any file of that name. None when nothing matches."""
    token = token.strip('`\'"()<>,;:')
    if not token:
        return None
    if '/' not in token.rstrip('/'):
        return next((p for p in tree.files() if posixpath.basename(p) == token), None)
    folder = posixpath.dirname(citing)
    while True:
        candidate = posixpath.normpath(posixpath.join(folder, token)) if folder else posixpath.normpath(token)
        if tree.has(candidate) or tree.has_dir(candidate.rstrip('/')):
            return candidate
        if not folder:
            return None
        folder = posixpath.dirname(folder)


def token_at(text, start, end):
    """The whole path-like token of text around [start, end)."""
    chars = re.compile(r'[\w./-]')
    while start > 0 and chars.match(text[start - 1]):
        start -= 1
    while end < len(text) and chars.match(text[end]):
        end += 1
    return text[start:end].rstrip('.')


def windows(text):
    """Each line number with the line and the next one joined: a citation may wrap."""
    lines = (text or '').split('\n')
    for i, line in enumerate(lines):
        yield i + 1, line + ' ' + (lines[i + 1].strip() if i + 1 < len(lines) else '')


def after_token(window, match):
    """The part of window after a match of a file's name, up to the next file name."""
    rest = window[match.end() : match.end() + 160]
    other = FILE_TOKEN.search(rest)
    return rest[: other.start()] if other else rest


def writes_over(text, token):
    """Whether a line writes a stub over the file token names (cat, printf or echo redirected onto it): a test that
    replaces a file does not run it."""
    return bool(re.search(r'\b(cat|printf|echo)\b[^|;&]*>\s*["\']?[^\s"\']*' + re.escape(token) + r'(?![\w-])', text))


def is_comment(path, text):
    """Whether a code line is only a comment."""
    stripped = text.strip()
    return stripped.startswith('#') and not stripped.startswith('#!') or stripped.startswith('//')


# ---------- Checks ----------


def builtin_checks(change, tree):
    """The checks run here on a changed file: a list of (PASS or FAIL, check name, message)."""
    results, text, path = [], change.new_text, change.path
    if change.status == 'D' or text is None:
        return results
    for number, line in zip(change.new_lines, change.added):
        if re.match(r'^(<<<<<<< |>>>>>>> |=======$)', line):
            results.append(('FAIL', 'conflict', f'{path}:{number}: a conflict marker'))
    if change.kind == 'json':
        try:
            json.loads(text)
            results.append(('PASS', 'json', path))
        except ValueError as err:
            results.append(('FAIL', 'json', f'{path}: {err}'))
    elif change.kind == 'toml' and tomllib:
        try:
            tomllib.loads(text)
            results.append(('PASS', 'toml', path))
        except tomllib.TOMLDecodeError as err:
            results.append(('FAIL', 'toml', f'{path}: {err}'))
    elif change.kind == 'python':
        try:
            compile(text, path, 'exec')
            results.append(('PASS', 'python syntax', path))
        except SyntaxError as err:
            results.append(('FAIL', 'python syntax', f'{path}:{err.lineno}: {err.msg}'))
    elif change.kind == 'shell' and 'zsh' not in text.split('\n', 1)[0]:
        proc = subprocess.run(['bash', '-n'], input=text.encode(), capture_output=True, check=False)
        message = proc.stderr.decode(errors='replace').strip().replace('bash: line ', f'{path}:')
        results.append(
            ('PASS', 'shell syntax', path) if proc.returncode == 0 else ('FAIL', 'shell syntax', message.split('\n')[0])
        )
    elif change.kind == 'markdown':
        fails = markdown_links(change, tree)
        results += fails or [('PASS', 'markdown links', path)]
    return results


def markdown_links(change, tree):
    """The links and @ pointers on the changed lines of a Markdown file that resolve to nothing."""
    fails, path = [], change.path
    own = {slug(t) for _, _, t in headings(change.new_text)}
    for number, line in zip(change.new_lines, change.added):
        pointer = re.match(r'^@(\S+)\s*$', line)
        if pointer and not resolve(tree, path, pointer.group(1)):
            fails.append(('FAIL', 'markdown pointer', f'{path}:{number}: @{pointer.group(1)} names no file'))
        for target in re.findall(r'\]\(([^)\s]+)\)', line):
            if re.match(r'^[a-z][a-z0-9+.-]*:', target, re.I):
                continue
            file_part, _, anchor = target.partition('#')
            target_path = (
                path if not file_part else posixpath.normpath(posixpath.join(posixpath.dirname(path), file_part))
            )
            if file_part and not (tree.has(target_path) or tree.has_dir(target_path.rstrip('/'))):
                fails.append(('FAIL', 'markdown link', f'{path}:{number}: link to missing {file_part}'))
                continue
            anchors = own if target_path == path else {slug(t) for _, _, t in headings(tree.read(target_path))}
            if anchor and target_path.endswith('.md') and anchor not in anchors:
                fails.append(('FAIL', 'markdown link', f'{path}:{number}: no heading #{anchor} in {target_path}'))
    return fails


def lint_commands(changes, config):
    """The lint and format command of each kind and role among the changed files, on those files only."""
    by_kind = {}
    for change in changes:
        if change.status == 'D':
            continue
        for key in [change.kind] + sorted(change.roles & {'manifest', 'ci'}):
            by_kind.setdefault(key, []).append(change.path)
    commands = []
    for key in sorted(by_kind):
        template = config.get('checks', {}).get(key, LINT.get(key))
        if template:
            files = by_kind[key]
            packages = ' '.join(sorted({'./' + (posixpath.dirname(f) or '.') for f in files}))
            commands.append((key, template.replace('{files}', ' '.join(files)).replace('{packages}', packages)))
    return commands


# ---------- Tests ----------


def stem_key(name):
    """The name without extension, test affixes and separators, for matching a source to its test."""
    base = posixpath.splitext(name)[0]
    base = re.sub(r'^test[-_]|[-_.]test$|\.spec$|Tests?$', '', base)
    return re.sub(r'[-_]', '', base).lower()


def runner_of(tree, path):
    """The package's own runner of the Python test file path: the first shell test script, in the folder of path or
    the nearest folder above it, that runs Python tests (it names unittest, pytest or the file name of path); None
    when there is none."""
    name, folder = posixpath.basename(path), posixpath.dirname(path)
    while True:
        for other in tree.files():
            if posixpath.dirname(other) != folder or other == path or not TEST_NAME.match(posixpath.basename(other)):
                continue
            text = tree.read(other) or ''
            if kind_of(other, text) == 'shell' and (re.search(r'\b(unittest|pytest)\b', text) or name in text):
                return other
        if not folder:
            return None
        folder = posixpath.dirname(folder)


def test_command(tree, path):
    """The command that runs the test file path. A Python test with a __main__ runs by itself; else through its
    package's own runner (runner_of), only its own tests when the runner runs unittest and takes --only (the module
    name and a dot: the start of the names of its tests); else with pytest when the test imports pytest or holds no
    unittest test case, with the standard library's unittest otherwise."""
    kind = kind_of(path, tree.read(path))
    text = tree.read(path) or ''
    if kind == 'shell':
        return f'bash {path}'
    if kind == 'python':
        if '__main__' in text:
            return f'python3 {path}'
        runner = runner_of(tree, path)
        if runner:
            body = tree.read(runner) or ''
            picks = re.search(r'\bunittest\b', body) and '--only' in accepted_options('shell', body)
            return f'bash {runner}' + (f' --only {posixpath.splitext(posixpath.basename(path))[0]}.' if picks else '')
        pytest = re.search(r'^\s*(import pytest|from pytest\b)', text, re.MULTILINE)
        unit = re.search(r'\bunittest\b|\bTestCase\b', text)
        return f'python3 -m pytest {path}' if pytest or not unit else f'python3 -m unittest {path}'
    if kind == 'go':
        return f'go test ./{posixpath.dirname(path) or "."}'
    return f'<the project test runner> {path}'


def select_tests(changes, tree, old_tree, config, entries):
    """The tests to run, each with its reasons; the changed sources no test covers; the changes that need none."""
    tests = [
        p
        for p in tree.files()
        if TEST_NAME.match(posixpath.basename(p))
        and kind_of(p, '') in CODE_KINDS
        and not FIXTURE_DIRS & set(p.split('/')[:-1])
    ]
    by_stem = {}
    for test in tests:
        by_stem.setdefault(stem_key(posixpath.basename(test)), []).append(test)
    chosen, write, none, skipped = {}, [], [], {}

    def add(test, reason):
        """Record reason for the command of test."""
        chosen.setdefault(test_command(tree, test) if test in tests else test, set()).add(reason)

    for change in changes:
        path, entry = change.path, entries.get(change.path, {})
        if 'history' in change.roles:
            continue
        if 'test' in change.roles and change.status != 'D':
            add(path, f'it changed: {path}')
            continue
        if 'fixture' in change.roles:
            folder = posixpath.dirname(path)
            while folder:
                near = [t for t in tests if t.startswith(folder + '/')]
                if near:
                    for test in near:
                        add(test, f'it holds the fixture {path}')
                    break
                folder = posixpath.dirname(folder)
            continue
        moved_only = change.status == 'R' and not change.word_new and not change.word_old
        if change.status != 'D' and change.hunks and not change.word_new and not change.word_old:
            none.append(f'{path}: only its wrapping or spacing changed')
            continue
        code = change.kind in CODE_KINDS
        face = entry.get('interface', {'scope': 'general', 'functions': [], 'changed': []})
        if moved_only:
            face = dict(face, scope='general')
        if code and change.status != 'D' and face['scope'] == 'prose':
            none.append(f'{path}: only comments or help text changed')
            continue
        covered = False
        scoped = code and change.status != 'D' and face['scope'] == 'options' and not moved_only
        wanted = sorted(set(face.get('added', []) + face.get('changed', [])) | set(face.get('functions', [])))

        def exercises(test, wanted=wanted):
            """The changed options or functions test names anywhere in it (helpers pass options too)."""
            body = tree.read(test) or ''
            return [w for w in wanted if re.search(r'(?<![\w-])' + re.escape(w) + r'(?![\w-])', body)]

        if code and change.status != 'D':
            for test in by_stem.get(stem_key(posixpath.basename(path)), []):
                if scoped:
                    used = exercises(test)
                    if not used:
                        continue
                    add(test, f'its test by name: {path}, with {", ".join(used)}')
                else:
                    add(test, f'its test by name: {path}')
                covered = True
            folder = posixpath.dirname(path)
            if change.kind == 'go' and any(posixpath.dirname(t) == folder for t in tests):
                add(f'go test ./{folder or "."}', f'its package tests: {path}')
                covered = True
        name = unique_suffix(old_tree, change.old_path) if change.status == 'D' else unique_suffix(tree, path)
        pattern, lines = boundary(name), {}
        for test, number, text in tree.grep(name):
            if test not in tests or test == path or not pattern.search(text) or writes_over(text, name):
                continue
            if number in prose_lines(kind_of(test, tree.read(test)), tree.read(test)):
                continue
            lines.setdefault(test, []).append(number)
        if moved_only:
            old_name = unique_suffix(old_tree, change.old_path)
            old_pattern = boundary(old_name)
            for test, number, text in tree.grep(old_name):
                if test in tests and old_pattern.search(text):
                    lines.setdefault(test, []).append(number)
        sections = [t for t in entry.get('sections', []) if len(t) >= 3]
        for test, numbers in sorted(lines.items()):
            if change.kind == 'markdown' and change.status not in 'AD' and not moved_only:
                body = tree.read(test) or ''
                hit = next(
                    (
                        t
                        for t in sections
                        if f'"{t}"' in body
                        or f"'{t}'" in body
                        or re.search(r'^\s*#+ ' + re.escape(t) + r'\s*$', body, re.M)
                    ),
                    None,
                )
                if not hit:
                    skipped.setdefault(test, set()).add(name)
                    continue
                add(test, f'it names {name} and its changed section "{hit}"')
                continue
            if scoped:
                used = exercises(test)
                if not used:
                    continue
                add(test, f'it runs {name} and names {", ".join(used)}')
            else:
                more = f' and {len(numbers) - 1} more' if len(numbers) > 1 else ''
                add(test, f'it names {name} (line {numbers[0]}{more})')
            covered = covered or code
        if code and change.status != 'D' and not covered and not moved_only:
            write.append(f'{path}' + (f': no test runs it with {", ".join(wanted)}' if scoped and wanted else ''))
    for rule in config.get('tests', []):
        hits = [c.path for c in changes if any(fnmatch.fnmatch(c.path, g) for g in rule.get('paths', []))]
        if hits:
            chosen.setdefault(rule['run'], set()).add(
                f'config: {hits[0]}' + (f' and {len(hits) - 1} more' if len(hits) > 1 else '')
            )
    for command in [c for c in chosen if ' --only ' in c]:
        whole = command.split(' --only ')[0]
        if whole in chosen:
            chosen[whole] |= chosen.pop(command)
    for test in list(skipped):
        if test_command(tree, test) in chosen:
            del skipped[test]
    none += [f'{t}: it names {", ".join(sorted(n))}, but no changed section' for t, n in sorted(skipped.items())]
    return {k: sorted(v) for k, v in sorted(chosen.items())}, sorted(write), sorted(none)


# ---------- Dependents ----------


def excluded(path, config, extra):
    """Whether path is never listed as a dependent: an exclude glob, or a history file (its mentions record the
    past)."""
    return any(fnmatch.fnmatch(path, g) for g in list(config.get('exclude', [])) + list(extra)) or any(
        fnmatch.fnmatch(path, g) for g in config.get('history', [])
    )


def history(path, config):
    """Whether path records the past: its mentions never break."""
    return bool(HISTORY_NAME.match(posixpath.basename(path))) or any(
        fnmatch.fnmatch(path, g) for g in config.get('history', [])
    )


def mentions(tree, path, token, config, extra):
    """The lines of other files that name token as a whole name: {file: [(line, text)]}."""
    pattern, found = boundary(token), {}
    for other, number, text in tree.grep(token):
        if (
            other != path
            and not excluded(other, config, extra)
            and pattern.search(text)
            and not writes_over(text, token)
        ):
            found.setdefault(other, []).append((number, text))
    return found


def markdown_dependents(change, new_tree, config, extra):
    """Who cites a changed section or step of a Markdown file, who imports it whole (@), and the other mentions."""
    path, text = change.path, change.new_text or ''
    lines, heads = text.split('\n'), headings(text)
    sections, steps = set(), set()
    for number in sorted(change.word_new):
        for title in chain(heads, number):
            sections |= section_names(title)
        step = step_of(lines, heads, number)
        if step:
            steps.add(step)
    removed = sorted({t for _, _, t in headings(change.old_text)} - {t for _, _, t in heads})
    tokens = [unique_suffix(new_tree, path)]
    if posixpath.basename(path) == 'SKILL.md' and '/' in path:
        tokens.append('/' + posixpath.basename(posixpath.dirname(path)))
    cites, broken, pointers, others = [], [], [], set()
    slugs = {slug(s): s for s in sections}
    for token in tokens:
        pattern = boundary(token)
        for other in sorted({p for p, _, _ in new_tree.grep(token)} - {path}):
            if excluded(other, config, extra):
                continue
            body, hit = new_tree.read(other) or '', False
            body_lines = body.split('\n')
            for number, window in windows(body):
                line = body_lines[number - 1]
                for match in pattern.finditer(window):
                    if match.start() > len(line):
                        continue
                    rest = after_token(window, match)
                    named = set(QUOTED.findall(rest[:120]))
                    for title in sorted(named & sections):
                        cites.append((other, number, f'"{title}"', window))
                        hit = True
                    for title in sorted(named & set(removed)):
                        if not history(other, config):
                            broken.append((other, number, f'cites the section "{title}" of {path}, now gone'))
                        hit = True
                    step = STEPS.search(rest[:60])
                    if step and steps & {int(n) for n in re.findall(r'\d+', step.group(1))}:
                        cites.append((other, number, f'step {step.group(1)}', window))
                        hit = True
                pointer = re.match(r'^@(\S+)\s*$', line)
                if pointer and resolve(new_tree, other, pointer.group(1)) == path:
                    pointers.append((other, number))
                    hit = True
                for target, anchor in re.findall(r'\]\(([^)\s#]*)#([^)\s]+)\)', line):
                    if anchor in slugs and posixpath.normpath(posixpath.join(posixpath.dirname(other), target)) == path:
                        cites.append((other, number, f'#{anchor}', line))
                        hit = True
            if not hit:
                others.add(other)
    inside = []
    for number, line in enumerate(lines, 1):
        for title in sorted(set(QUOTED.findall(line)) & sections):
            if title not in section_names_of_chain(heads, number) and number not in change.word_new:
                inside.append((path, number, f'"{title}"', line))
    unique = {}
    for item in cites + inside:
        unique.setdefault((item[0], item[1]), item)
    upstream = set()
    for number in sorted(change.word_new):
        if number > len(lines):
            continue
        for _, window in [(number, lines[number - 1] + ' ' + (lines[number].strip() if number < len(lines) else ''))]:
            for match in FILE_TOKEN.finditer(window):
                if match.start() > len(lines[number - 1]):
                    continue
                target = resolve(new_tree, path, match.group(0))
                if not target or target == path:
                    continue
                quoted = QUOTED.findall(after_token(window, match)[:120])
                titles = {t for _, _, t in headings(new_tree.read(target))} if target.endswith('.md') else set()
                named = sorted(q for q in quoted if q in titles)
                step = STEPS.search(after_token(window, match)[:60])
                what = ', '.join([f'"{q}"' for q in named] + ([f'step {step.group(1)}'] if step else []))
                upstream.add((number, target, what))
    return {
        'upstream': sorted(upstream),
        'sections': sorted(sections),
        'steps': sorted(steps),
        'removed_sections': removed,
        'cites': [unique[k] for k in sorted(unique)],
        'pointers': sorted(set(pointers)),
        'others': sorted(others - {c[0] for c in cites} - {p[0] for p in pointers}),
        'broken': broken,
    }


def section_names_of_chain(heads, number):
    """All the names of the headings that enclose line number."""
    names = set()
    for title in chain(heads, number):
        names |= section_names(title)
    return names


def enclosing_functions(change):
    """The functions whose code the change touched (word changes on code lines), for a shell or Python file."""
    names = set()
    lines = (change.new_text or '').split('\n')
    prose = prose_lines(change.kind, change.new_text)
    define = (
        re.compile(r'^\s*(?:function\s+)?([A-Za-z_][\w:-]*)\s*\(\)\s*\{?')
        if change.kind == 'shell'
        else re.compile(r'^\s*(?:async\s+)?def\s+([A-Za-z_]\w*)\s*\(')
    )
    for number in sorted(change.word_new - prose):
        for i in range(min(number, len(lines)), 0, -1):
            line = lines[i - 1]
            m = define.match(line)
            if m:
                names.add(m.group(1))
                break
            if change.kind == 'shell' and line.startswith('}') and i != number:
                break
            if change.kind == 'python' and line and not line[0].isspace() and i != number:
                break
    return {n for n in names if n not in ('main', 'usage', '__init__')}


def accepted_options(kind, text):
    """The options a script takes: its case arms (shell) or its add_argument and argv tests (Python); every option
    it names when it shows no such place."""
    text = text or ''
    found = set()
    if kind == 'shell':
        for arm in re.findall(r'^\s*(--?[\w-]+(?:=\*)?(?:\s*\|\s*--?[\w-]+(?:=\*)?)*)\s*\)', text, re.M):
            found |= set(OPTION.findall(arm))
    elif kind == 'python':
        found = set(re.findall(r"""add_argument\([^)]*?['"](--[a-z][\w-]*)['"]""", text))
        found |= set(re.findall(r"""['"](--[a-z][\w-]*)['"]\s*(?:in\b|==|\))""", text))
    return found or set(OPTION.findall(text))


def interface(change):
    """What a change of a code file touched, as its callers see it: the options added, removed and changed, the
    functions changed, and whether every changed code line runs only for one of those options (scoped: it is a
    condition or an assignment of the option, or it sits in a branch that tests it) or not (general: every caller
    may see it). A change of comments and help text alone changes no behavior."""
    new_opts = accepted_options(change.kind, change.new_text)
    old_opts = accepted_options(change.kind, change.old_text)
    known, moved = new_opts | old_opts, new_opts ^ old_opts
    changed, general, code_changed = set(), False, False
    for numbers, text, differ in (
        (change.word_new, change.new_text, change.hunk_options_new),
        (change.word_old, change.old_text, change.hunk_options_old),
    ):
        lines, prose = (text or '').split('\n'), prose_lines(change.kind, text)
        conditions = enclosing_conditions(change.kind, text)
        for number in sorted(numbers):
            if number > len(lines) or not lines[number - 1].strip():
                continue
            line = lines[number - 1]
            on_line = set(OPTION.findall(line)) & known
            own = subject_options(change.kind, text, number) & known
            own |= (on_line & moved) if on_line & moved else (on_line & differ.get(number, set()))
            if number not in prose:
                if is_guard(change.kind, line):
                    own |= option_refs(line, known)
                for condition in conditions.get(number, ()):
                    own |= option_refs(condition, known)
            changed |= own
            if number in prose or line.strip() in ('fi', 'done', 'esac', ';;', '}', 'else', 'then', 'do'):
                continue
            code_changed = True
            if not own:
                general = True
    return {
        'added': sorted(new_opts - old_opts),
        'removed': sorted(old_opts - new_opts),
        'changed': sorted(changed - moved),
        'functions': sorted(enclosing_functions(change)),
        'scope': 'general' if general else ('options' if code_changed else 'prose'),
    }


def code_dependents(change, new_tree, old_tree, config, extra):
    """The code that runs or imports a changed file, the documents that use one of its changed options, and the
    options removed while still used."""
    path, token = change.path, unique_suffix(new_tree, change.path)
    face = interface(change)
    changed = set(face['added'] + face['removed'] + face['changed'])
    found = mentions(new_tree, path, token, config, extra)
    module = posixpath.splitext(posixpath.basename(path))[0]
    if change.kind == 'python' and module.isidentifier():
        importer = re.compile(r'^\s*(?:from\s+[\w.]*\b' + module + r'\b|import\s+[\w.]*\b' + module + r'\b)')
        for other, number, text in new_tree.grep(module):
            if other != path and importer.match(text) and not excluded(other, config, extra):
                found.setdefault(other, []).append((number, text))
    if change.kind in ('typescript', 'javascript'):
        for other, number, text in new_tree.grep(module):
            for spec in re.findall(r"""(?:from\s+|import\s*\(|require\s*\()\s*['"](\.{1,2}/[^'"]+)['"]""", text):
                base = posixpath.normpath(posixpath.join(posixpath.dirname(other), spec))
                if path in {
                    base,
                    *(base + e for e in ('.ts', '.tsx', '.js', '.jsx', '.mjs')),
                    *(base + '/index' + e for e in ('.ts', '.tsx', '.js')),
                }:
                    found.setdefault(other, []).append((number, text))
    if change.kind == 'go':
        module_path = go_import_path(new_tree, path)
        if module_path:
            for other, number, text in new_tree.grep(f'"{module_path}"'):
                if posixpath.dirname(other) != posixpath.dirname(path):
                    found.setdefault(other, []).append((number, text))
    uses, quiet, docs, others, broken = [], {}, [], {}, []
    for other in sorted(found):
        text_of = new_tree.read(other)
        kind = kind_of(other, text_of)
        prose = prose_lines(kind, text_of) if kind in CODE_KINDS else set()
        for number, text in sorted(set(found[other])):
            used = sorted(set(OPTION.findall(text)) & changed)
            gone = [o for o in face['removed'] if o in used]
            if gone and not history(other, config):
                broken.append((other, number, f'uses {", ".join(gone)}, gone from {path}'))
            if kind in CODE_KINDS and number not in prose:
                if used:
                    uses.append((other, number, ', '.join(used), text))
                else:
                    quiet.setdefault(other, []).append(number)
            elif used:
                docs.append((other, number, ', '.join(used), text))
            else:
                others[other] = others.get(other, 0) + 1
    calls = []
    if face['functions']:
        for other in sorted(set(quiet) | {u[0] for u in uses}):
            body = new_tree.read(other) or ''
            prose = prose_lines(kind_of(other, body), body)
            for number, text in enumerate(body.split('\n'), 1):
                for name in face['functions']:
                    if number not in prose and re.search(r'(?<![\w-])' + re.escape(name) + r'(?![\w-])', text):
                        calls.append((other, number, name, text))
    return {
        'token': token,
        'interface': face,
        'uses': sorted(set(uses)),
        'quiet': quiet,
        'calls': sorted(set(calls)),
        'documents': sorted(set(docs)),
        'others': others,
        'broken': broken,
    }


def go_import_path(tree, path):
    """The Go import path of the package of path, from the nearest go.mod above it; None when there is none."""
    folder = probe = posixpath.dirname(path)
    while True:
        mod = tree.read(posixpath.join(probe, 'go.mod') if probe else 'go.mod')
        if mod:
            m = re.search(r'^module\s+(\S+)', mod, re.M)
            if not m:
                return None
            rel = posixpath.relpath(folder or '.', probe or '.')
            return m.group(1) + ('' if rel == '.' else '/' + rel)
        if not probe:
            return None
        probe = posixpath.dirname(probe)


def config_dependents(change, new_tree, config, extra):
    """The code that reads a changed configuration file; its keys added, removed or retyped (which change its shape,
    so each line of that code naming one is listed) and the values changed (which change no reader)."""
    path, token = change.path, unique_suffix(new_tree, change.path)
    keys = []
    if change.kind in ('json', 'toml'):
        keys = changed_keys(parse_config(change.kind, change.old_text), parse_config(change.kind, change.new_text))
    shape = sorted({k.split('.')[-1].split('[')[0] for k, how in keys if how != 'changed'})
    found = mentions(new_tree, path, token, config, extra)
    readers, others = {}, {}
    for other in sorted(found):
        body = new_tree.read(other)
        kind = kind_of(other, body)
        prose = prose_lines(kind, body) if kind in CODE_KINDS else set()
        for number, _ in found[other]:
            if kind in CODE_KINDS and number not in prose:
                readers.setdefault(other, []).append(number)
            else:
                others[other] = others.get(other, 0) + 1
    key_readers = []
    for other in sorted(readers):
        body = new_tree.read(other) or ''
        prose = prose_lines(kind_of(other, body), body)
        for number, text in enumerate(body.split('\n'), 1):
            for name in shape:
                if number not in prose and re.search(r"""["'.\[]""" + re.escape(name) + r"""\b["'\]]?""", text):
                    key_readers.append((other, number, name, text))
    return {'token': token, 'keys': keys, 'readers': readers, 'key_readers': sorted(set(key_readers)), 'others': others}


def parse_config(kind, text):
    """The parsed JSON or TOML text, None when missing or invalid."""
    if text is None:
        return None
    try:
        return json.loads(text) if kind == 'json' else (tomllib.loads(text) if tomllib else None)
    except ValueError:
        return None


def changed_keys(old, new, prefix=''):
    """The key paths added, removed or changed between two parsed documents: a sorted list of (path, how)."""
    if isinstance(old, dict) and isinstance(new, dict):
        out = []
        for key in sorted(set(old) | set(new)):
            here = f'{prefix}.{key}' if prefix else str(key)
            if key not in old:
                out.append((here, 'added'))
            elif key not in new:
                out.append((here, 'removed'))
            else:
                out += changed_keys(old[key], new[key], here)
        return out
    if isinstance(old, list) and isinstance(new, list) and len(old) == len(new):
        out = []
        for i, (a, b) in enumerate(zip(old, new)):
            out += changed_keys(a, b, f'{prefix}[{i}]')
        return out
    return [] if old == new else [(prefix or '(root)', 'changed')]


def gone_dependents(change, old_tree, new_tree, config, extra):
    """The references to a deleted or renamed path that no longer resolve from the file that holds them."""
    old = change.old_path
    token = unique_suffix(old_tree, old)
    pattern, broken, kept = boundary(token), [], 0
    for other, number, text in new_tree.grep(token):
        if other in (change.path, old) or excluded(other, config, extra):
            continue
        for match in pattern.finditer(text):
            whole = token_at(text, match.start(), match.end())
            if resolve(new_tree, other, whole) is None:
                if history(other, config):
                    kept += 1
                else:
                    target = f' (now {change.path})' if change.status == 'R' else ''
                    broken.append((other, number, f'names {whole}, gone{target}'))
    return sorted(set(broken)), kept


# ---------- Conflicts ----------


def rule_subjects(line):
    """What a rule line is about: its code spans, the options and the file names it names, without a leading ./."""
    found = set(CODE_SPAN.findall(line)) | set(OPTION.findall(line)) | set(FILE_TOKEN.findall(line))
    found = {re.sub(r'^\./', '', s.strip()) for s in found}
    return {s for s in found if len(s) >= 3}


def is_rule(tree, path, config):
    """Whether path is a rule of tree: an instructions file written as text (Markdown or plain text)."""
    if 'instructions' not in roles_of(path, 'text', config):
        return False
    return kind_of(path, tree.read(path)) in ('markdown', 'text')


def is_script(tree, path, config):
    """Whether path is a script of tree: a code file that is neither a test nor a fixture."""
    kind = kind_of(path, tree.read(path))
    return kind in CODE_KINDS and not roles_of(path, kind, config) & {'test', 'fixture'}


def rule_conflicts(change, tree, config, extra):
    """The lines of the other rules on the same subject as the changed lines of a new or changed rule: a sorted list
    of (file, line, subjects, note, text), the note saying when one of the two lines negates and the other does not."""
    lines = (change.new_text or '').split('\n')
    numbers = range(1, len(lines) + 1) if change.status == 'A' else sorted(change.word_new)
    asked = {}
    for number in numbers:
        if number <= len(lines):
            for subject in rule_subjects(lines[number - 1]):
                asked.setdefault(subject, []).append(number)
    patterns = {s: boundary(s) for s in asked}
    rows = {}
    for other in tree.files():
        if other == change.path or excluded(other, config, extra) or not is_rule(tree, other, config):
            continue
        for number, text in enumerate((tree.read(other) or '').split('\n'), 1):
            shared = sorted(s for s, pattern in patterns.items() if pattern.search(text))
            if not shared:
                continue
            mine = {n for s in shared for n in asked[s]}
            opposite = any(bool(NEGATION.search(lines[n - 1])) != bool(NEGATION.search(text)) for n in mine)
            note = 'one line negates, the other does not' if opposite else ''
            rows[(other, number)] = (other, number, ', '.join(f'`{s}`' for s in shared), note, text)
    return [rows[k] for k in sorted(rows)]


def definitions(kind, text):
    """The names of the top-level functions a shell or Python text defines, with their line numbers."""
    define = (
        re.compile(r'^(?:function\s+)?([A-Za-z_][\w:-]*)\s*\(\)\s*\{?')
        if kind == 'shell'
        else re.compile(r'^(?:async\s+)?def\s+([A-Za-z_]\w*)\s*\(')
        if kind == 'python'
        else None
    )
    found = {}
    if define:
        prose = prose_lines(kind, text)
        for number, line in enumerate((text or '').split('\n'), 1):
            m = define.match(line)
            if m and number not in prose and m.group(1) not in ('main', 'usage') and not m.group(1).startswith('__'):
                found.setdefault(m.group(1), number)
    return found


def script_conflicts(change, tree, config, extra):
    """The other scripts a new or changed script may duplicate: those of the same file name (for a new or renamed
    one), and those that define a top-level function it adds. A sorted list of (file, line, what, note, text), line 0
    for a whole file."""
    name, rows = posixpath.basename(change.path), set()

    def other_script(path):
        """Whether path is another script, not excluded."""
        return path != change.path and not excluded(path, config, extra) and is_script(tree, path, config)

    if change.status in 'AR' and name not in GENERIC_NAMES:
        rows |= {
            (p, 0, f'same name {name}', '', '')
            for p in tree.files()
            if posixpath.basename(p) == name and other_script(p)
        }
    added = set(definitions(change.kind, change.new_text)) - set(definitions(change.kind, change.old_text))
    for function in sorted(added):
        for other, number, text in tree.grep(function):
            if (
                definitions(change.kind, text).get(function) == 1
                and other_script(other)
                and kind_of(other, tree.read(other)) == change.kind
            ):
                rows.add((other, number, f'defines {function}()', '', text))
    return sorted(rows)


def conflicts(change, tree, config, extra):
    """The conflicts to read of a new or changed rule or script, None for any other change."""
    if 'instructions' in change.roles and change.kind in ('markdown', 'text'):
        what, rows = 'rule', rule_conflicts(change, tree, config, extra)
    elif change.kind in CODE_KINDS and not change.roles & {'test', 'fixture'}:
        what, rows = 'script', script_conflicts(change, tree, config, extra)
        if (
            not rows
            and change.status not in 'AR'
            and not (set(definitions(change.kind, change.new_text)) - set(definitions(change.kind, change.old_text)))
        ):
            return None
    else:
        return None
    return {'path': change.path, 'what': what, 'new': change.status == 'A', 'rows': rows}


# ---------- Report ----------


def analyse(repo, args, config):
    """Everything the report holds, as plain data."""
    label, old_tree, new_tree, changes = read_changes(repo, args, config)
    extra = args.exclude or []
    report = {
        'compared': label,
        'changes': [],
        'checks_ran': [],
        'checks_to_run': [],
        'tests': {},
        'write_a_test': [],
        'no_test': [],
        'dependents': [],
        'conflicts': [],
        'broken': [],
    }
    entries = {}
    for change in changes:
        report['changes'].append(
            {
                'status': change.status,
                'path': change.path,
                'old_path': change.old_path if change.status in 'RC' else None,
                'kind': change.kind,
                'roles': sorted(change.roles),
                'mode': change.mode,
            }
        )
        report['checks_ran'] += builtin_checks(change, new_tree)
        if change.status != 'D' and 'history' not in change.roles:
            conflict = conflicts(change, new_tree, config, extra)
            if conflict:
                report['conflicts'].append(conflict)
        if change.status in 'DR':
            broken, kept = gone_dependents(change, old_tree, new_tree, config, extra)
            report['broken'] += broken
            if kept:
                report['dependents'].append({'path': change.old_path, 'history_mentions': kept})
        if change.status in 'DA' or 'history' in change.roles:
            continue
        entry = None
        if change.kind == 'markdown':
            entry = markdown_dependents(change, new_tree, config, extra)
        elif change.kind in CODE_KINDS and 'test' not in change.roles:
            entry = code_dependents(change, new_tree, old_tree, config, extra)
        elif change.kind in CONFIG_KINDS:
            entry = config_dependents(change, new_tree, config, extra)
        if entry is not None:
            report['broken'] += entry.pop('broken', [])
            entry['path'] = change.path
            entry['kind'] = change.kind
            entry['instructions'] = 'instructions' in change.roles
            entries[change.path] = entry
            report['dependents'].append(entry)
    report['checks_to_run'] = lint_commands(changes, config)
    report['tests'], report['write_a_test'], report['no_test'] = select_tests(
        changes, new_tree, old_tree, config, entries
    )
    report['broken'] = sorted(set(report['broken']))
    report['blocking'] = bool(report['broken'] or any(c[0] == 'FAIL' for c in report['checks_ran']))
    return report


def render(report, wide):
    """The report as text, in a fixed order."""
    out = [f'# change-control: {report["compared"]}', '', f'## CHANGES ({len(report["changes"])})']
    for c in report['changes']:
        name = f'{c["old_path"]} -> {c["path"]}' if c['old_path'] else c['path']
        what = ', '.join([c['kind']] + c['roles'] + ([f'mode {c["mode"]}'] if c['mode'] else []))
        out.append(f'  {c["status"]}  {name}  [{what}]')
    out += ['', '## CHECKS', '  Ran here, on the changed lines:']
    out += [f'    {s} {n}: {m}' for s, n, m in report['checks_ran']] or ['    (none for these kinds)']
    out.append('  Run, on the changed files only:')
    out += [f'    {k}: {cmd}' for k, cmd in report['checks_to_run']] or ['    (none)']
    out += ['', '## TESTS']
    for command, reasons in report['tests'].items():
        out.append(f'  {command}')
        out += [f'      because {r}' for r in reasons]
    if not report['tests']:
        out.append('  (none: no test covers or names what changed)')
    out += [
        f'  WRITE A TEST: {p}' + ('' if ':' in p else ' (no test covers it by name or names it)')
        for p in report['write_a_test']
    ]
    out += [f'  NOT RUN: {why}' for why in report['no_test']]
    out += ['', '## DEPENDENTS']
    for d in report['dependents']:
        if 'history_mentions' in d:
            out.append(f'  {d["path"]}: named by {d["history_mentions"]} line(s) of history, left as they are')
            continue
        out.append(
            f'  {d["path"]}' + (' (instructions: read each dependent for a conflict)' if d.get('instructions') else '')
        )
        if d['kind'] == 'markdown':
            out.append(
                f'    sections changed: {", ".join(chr(34) + s + chr(34) for s in d["sections"]) or "none"}'
                + (f'; steps {", ".join(map(str, d["steps"]))}' if d['steps'] else '')
                + (f'; sections gone: {", ".join(d["removed_sections"])}' if d['removed_sections'] else '')
            )
            out.append(f'    cite a changed section or step ({len(d["cites"])}):')
            out += [f'      {p}:{n}  {what}  | {snippet(t)}' for p, n, what, t in d['cites']] or ['      (none)']
            if d['upstream']:
                out.append(f'    cited by the changed lines, to read for agreement ({len(d["upstream"])}):')
                out += [f'      line {n} -> {t}{"  " + w if w else ""}' for n, t, w in d['upstream']]
            if d['pointers']:
                out.append(f'    import the whole file with @ ({len(d["pointers"])}):')
                out += [f'      {p}:{n}' for p, n in d['pointers']]
            out.append(
                f'    name the file elsewhere, no changed section cited: {len(d["others"])} file(s)'
                + ('' if wide or not d['others'] else ' (--wide lists them)')
            )
            if wide:
                out += [f'      {p}' for p in d['others']]
        elif d['kind'] in CONFIG_KINDS:
            out.append(
                f'    keys changed: {", ".join(f"{k} ({h})" for k, h in d["keys"][:30]) or "none parsed"}'
                + (f' and {len(d["keys"]) - 30} more' if len(d['keys']) > 30 else '')
            )
            shape = [k for k, h in d['keys'] if h != 'changed']
            out.append(
                f'    code that reads it ({len(d["readers"])} file(s))'
                + (': its shape is the same, only values changed' if d['keys'] and not shape else ':')
            )
            out += [
                f'      {p}: lines {", ".join(map(str, n[:8]))}{" ..." if len(n) > 8 else ""}'
                for p, n in sorted(d['readers'].items())
            ] or ['      (none)']
            if d['key_readers']:
                out.append(f'    lines of that code naming a key added, removed or retyped ({len(d["key_readers"])}):')
                out += [f'      {p}:{n}  {k}  | {snippet(t)}' for p, n, k, t in d['key_readers']]
            out.append(
                f'    documents that name it: {len(d["others"])} file(s)'
                + ('' if wide or not d['others'] else ' (--wide lists them)')
            )
            if wide:
                out += [f'      {p} ({n})' for p, n in sorted(d['others'].items())]
        else:
            face = d['interface']
            parts = [
                f'new {", ".join(face["added"])}' if face['added'] else '',
                f'gone {", ".join(face["removed"])}' if face['removed'] else '',
                f'changed {", ".join(face["changed"])}' if face['changed'] else '',
                f'functions {", ".join(face["functions"])}' if face['functions'] else '',
            ]
            scope = {
                'options': 'only through these options',
                'general': 'in code no option scopes: every caller',
                'prose': 'only comments or help text: no behavior',
            }[face['scope']]
            out.append(f'    changed: {"; ".join(p for p in parts if p) or "no option or function"} ({scope})')
            out.append(
                f'    code that runs it with a changed option or calls a changed function '
                f'({len(d["uses"]) + len(d["calls"])}):'
            )
            rows = [(p, n, u, t) for p, n, u, t in d['uses']] + [(p, n, f + '()', t) for p, n, f, t in d['calls']]
            out += [f'      {p}:{n}  {u}  | {snippet(t)}' for p, n, u, t in sorted(set(rows))] or ['      (none)']
            quiet = d['quiet']
            out.append(
                f'    code that runs or imports it, no changed option: {len(quiet)} file(s)'
                + (
                    ' (affected too: the change is not scoped to options)'
                    if face['scope'] == 'general'
                    else ' (not affected: the change is scoped to its options)'
                )
            )
            out += [
                f'      {p}: lines {", ".join(map(str, n[:8]))}{" ..." if len(n) > 8 else ""}'
                for p, n in sorted(quiet.items())
            ]
            out.append(f'    documents that use a changed option ({len(d["documents"])}):')
            out += [f'      {p}:{n}  {u}  | {snippet(t)}' for p, n, u, t in d['documents']] or ['      (none)']
            total = sum(d['others'].values())
            out.append(
                f'    other mentions, no changed option: {total} line(s) in {len(d["others"])} file(s)'
                + ('' if wide or not d['others'] else ' (--wide lists them)')
            )
            if wide:
                out += [f'      {p} ({n})' for p, n in sorted(d['others'].items())]
    for c in report['conflicts']:
        state = 'a new' if c['new'] else 'a changed'
        head = (
            'other rules on the same subject, read each for a conflict'
            if c['what'] == 'rule'
            else 'other scripts that may hold the same logic, read each for a conflict'
        )
        out.append(f'  {c["path"]} ({state} {c["what"]}): {head} ({len(c["rows"])}):')
        rows = c['rows'] if wide else c['rows'][:CONFLICT_ROWS]
        out += [
            f'      {p}'
            + (f':{n}' if n else '')
            + f'  {w}'
            + (f'; {note}' if note else '')
            + (f'  | {snippet(t)}' if t else '')
            for p, n, w, note, t in rows
        ] or ['      (none)']
        if len(rows) < len(c['rows']):
            out.append(f'      and {len(c["rows"]) - len(rows)} more (--wide lists them)')
    if not report['dependents'] and not report['conflicts']:
        out.append('  (none)')
    out += ['', f'## BROKEN ({len(report["broken"])})']
    out += [f'  {p}:{n}  {why}' for p, n, why in report['broken']] or ['  (none)']
    out += [
        '',
        '## NOTHING ELSE',
        '  Run only the checks and tests above, once each, on this change; no whole suite, no lint of other files.',
        '  Read only the dependents above: each must still agree with the change. Fix BROKEN and FAIL first.',
        '  A dependent you change is a change too: run this again before testing it.',
        '  Each test above runs on its own, in any order: a partial run for the files above, no suite beyond it.',
        '  Run this before any test of a change, and before the commit if anything changed since the last test.',
        '  Once its tests and the build pass, commit it at once: the next work starts from a green commit.',
        '',
        f'exit {1 if report["blocking"] else 0}: '
        + ('blocked: a FAIL or BROKEN above' if report['blocking'] else 'nothing blocks'),
    ]
    return '\n'.join(out)


def main(argv):
    """Parse the arguments, analyse the change and print the report; the exit code says whether something blocks."""
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument('repo', nargs='?')
    parser.add_argument('--base')
    parser.add_argument('--commit')
    parser.add_argument('--config')
    parser.add_argument('--exclude', action='append')
    parser.add_argument('--wide', action='store_true')
    parser.add_argument('--json', action='store_true')
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('-h', '--help', action='store_true')
    try:
        args = parser.parse_args(argv)
    except SystemExit:
        die(
            'usage: change-control.py <repo> [--base <ref> | --commit <rev>] [--config <file>] [--json] [--dry-run] '
            '(--help)'
        )
    if args.help:
        print(__doc__.strip())
        return 0
    if not args.repo or (args.base and args.commit):
        die(
            'usage: change-control.py <repo> [--base <ref> | --commit <rev>] [--config <file>] [--json] [--dry-run] '
            '(--help)'
        )
    repo = args.repo
    if not os.path.isdir(repo):
        die(f'{repo}: not a folder')
    top = git(repo, 'rev-parse', '--show-toplevel').decode().strip()
    config = {}
    if args.config:
        try:
            with open(args.config, encoding='utf-8') as handle:
                config = json.load(handle)
        except (OSError, ValueError) as err:
            die(f'--config {args.config}: {err}')
    report = analyse(top, args, config)
    if args.json:
        print(json.dumps(report, indent=1, sort_keys=True, default=list))
    else:
        print(render(report, args.wide))
    return 1 if report['blocking'] else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
