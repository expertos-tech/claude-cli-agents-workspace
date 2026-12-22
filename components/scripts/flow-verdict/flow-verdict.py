#!/usr/bin/env python3
"""flow-verdict: the flow's verdict on a git command line: whether it moves a permanent branch or a tag, and whether
the flow allows that for the kinds of repository given.

Usage:
  flow-verdict.py <repo> --table <file> [--rules <file>] --line <command line> [--kind <kind>]... [--json]
                  [--dry-run]

Inputs:
  <repo>          the folder of a repository the line starts in; every git command of the line is judged there
  --table <file>  the flow's table, JSON, the one the flow program reads: its "permanent" list holds the permanent
                  branches (globs); its other keys are ignored
  --rules <file>  the verdict's rules, JSON, optional: {"tags": ["<tag glob>"...], "allow": [{"kinds": [...],
                  "branches": [...], "tags": [...], "actions": [...]}...]}; any other key is refused.
                  tags: the tags judged (default: every tag). allow: the moves the flow allows; a rule matches a move
                  when one of the kinds given matches one of its kinds (no kinds: any), the ref matches its branches
                  or tags, and the action one of its actions (required). Every entry is a glob (fnmatch).
                  No rules: every tag judged, no move allowed.
  --line <text>   the command line, as a shell would get it (- reads it from the standard input)
  --kind <kind>   a kind the repository is judged as (root, clone...: the caller's names); repeatable
  --json          the same report as JSON, keys sorted
  --dry-run       accepted: the script is read-only and runs as usual

What it reads of the line: the commands separated by ; && || | & ( ) and new lines, here-documents skipped, cd and
pushd, git -C and -c, aliases (a shell alias is read as a line), sh -c and bash -c, and the wrappers env, command,
exec, nohup, nice, time, timeout, sudo and xargs. A git command that may move a ref and that it cannot read (a word
with a variable or a substitution, a folder it cannot tell, xargs, --git-dir, update-ref --stdin) is refused: a guard
against mistakes, not against a hostile line. Nothing is run but git reading the repository: no ref moves, no write.

The moves, by action (a move of a branch outside "permanent" or of a tag outside "tags" is not one):
  push, push-force, push-delete            git push (refspecs, --all, --tags, --follow-tags, --mirror, --delete,
                                           --prune, the configured refspecs and push.default); push-force: + or
                                           --force, --force-with-lease, --mirror
  fetch, fetch-force                       git fetch and git pull into a local branch or tag (src:dst, tag <name>)
  commit, commit-amend, cherry-pick, revert, am, rebase, reset, merge, merge-ff-only, pull, pull-ff-only,
  pull-rebase                              on the current branch (rebase: also the branch it names)
  branch-create, branch-force, branch-delete, branch-rename, branch-copy
                                           git branch, checkout -b/-B, switch -c/-C, worktree add -b/-B, --orphan
  tag-create, tag-force, tag-delete        git tag
  update-ref                               git update-ref of refs/heads/, refs/tags/ or HEAD (-d: branch-delete,
                                           tag-delete)
  rewrite                                  git filter-branch, git filter-repo

What it prints, in the order of the line:
  REPOSITORY  the repository judged; KINDS  the kinds given
  MOVES       each move: the ref, the action, where (local or the remote), allowed or refused, the git command
  VERDICT     allowed, or refused with one reason per refused move or unreadable command

Exit: 0 allowed; 1 refused; 2 a usage error (a missing or wrong input, a table or rules not valid, no repository).

Examples:
  flow-verdict.py . --table flow.json --line 'git push origin main'
  flow-verdict.py . --table flow.json --rules verdict.json --kind root --line 'git merge --ff-only feat/x'
  flow-verdict.py . --table flow.json --kind clone --json --line 'git commit -m x && git push'
"""

import argparse
import fnmatch
import json
import os
import re
import shlex
import subprocess
import sys

EXIT_ALLOWED, EXIT_REFUSED, EXIT_USAGE = 0, 1, 2
USAGE = (
    'usage: flow-verdict.py <repo> --table <file> [--rules <file>] --line <command line> [--kind <kind>]... '
    '[--json] (--help)'
)
RULES_KEYS = {'tags', 'allow'}
RULE_KEYS = {'kinds', 'branches', 'tags', 'actions'}
SEPARATOR_CHARS = set(';&|\n')
KEYWORDS = {'if', 'then', 'else', 'elif', 'do', 'while', 'until', '!', '{', '}', 'time'}
SHELLS = {'sh', 'bash', 'zsh', 'dash', 'ksh'}
ASSIGNMENT = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*=')
HEREDOC = re.compile(r'<<(-?)\s*([\'"]?)([A-Za-z_][\w.-]*)\2')
UNREADABLE = ('$', '`')
MAX_DEPTH = 10
UNKNOWN, LOST = object(), object()  # the current branch not read yet; switched to a branch that cannot be told
# The git commands that may move a ref; every other one moves none.
MOVERS = {
    'push',
    'fetch',
    'pull',
    'merge',
    'commit',
    'cherry-pick',
    'revert',
    'am',
    'rebase',
    'reset',
    'branch',
    'tag',
    'checkout',
    'switch',
    'worktree',
    'update-ref',
    'filter-branch',
    'filter-repo',
}
# The options of each command that take a value in the next word: (short letters, long names).
VALUED = {
    'push': ('o', {'repo', 'push-option', 'receive-pack', 'exec'}),
    'fetch': (
        'jo',
        {
            'depth',
            'deepen',
            'shallow-since',
            'shallow-exclude',
            'jobs',
            'upload-pack',
            'refmap',
            'server-option',
            'negotiation-tip',
        },
    ),
    'pull': (
        'jomFsX',
        {
            'depth',
            'deepen',
            'shallow-since',
            'shallow-exclude',
            'jobs',
            'upload-pack',
            'refmap',
            'server-option',
            'negotiation-tip',
            'strategy',
            'strategy-option',
        },
    ),
    'merge': ('mFsX', {'message', 'file', 'strategy', 'strategy-option', 'into-name'}),
    'commit': (
        'mFCct',
        {
            'message',
            'file',
            'reuse-message',
            'reedit-message',
            'fixup',
            'squash',
            'author',
            'date',
            'template',
            'trailer',
            'pathspec-from-file',
        },
    ),
    'cherry-pick': ('mX', {'mainline', 'strategy', 'strategy-option'}),
    'revert': ('mX', {'mainline', 'strategy', 'strategy-option'}),
    'am': ('', {'directory', 'exclude', 'include', 'patch-format', 'resolvemsg'}),
    'rebase': ('sXx', {'onto', 'strategy', 'strategy-option', 'exec'}),
    'reset': ('', {'pathspec-from-file'}),
    'branch': (
        'u',
        {'set-upstream-to', 'contains', 'no-contains', 'merged', 'no-merged', 'points-at', 'format', 'sort'},
    ),
    'tag': (
        'mFu',
        {
            'message',
            'file',
            'local-user',
            'contains',
            'no-contains',
            'merged',
            'no-merged',
            'points-at',
            'sort',
            'format',
            'trailer',
        },
    ),
    'checkout': ('bB', {'orphan'}),
    'switch': ('cC', {'create', 'force-create', 'orphan'}),
    'worktree': ('bB', {'reason'}),
    'update-ref': ('m', set()),
    'filter-branch': (
        'd',
        {
            'env-filter',
            'tree-filter',
            'index-filter',
            'parent-filter',
            'msg-filter',
            'commit-filter',
            'tag-name-filter',
            'subdirectory-filter',
            'original',
            'state-branch',
        },
    ),
    'filter-repo': ('', set()),
}
BRANCH_LIST = {
    'l',
    'list',
    'a',
    'all',
    'r',
    'remotes',
    'v',
    'vv',
    'show-current',
    'contains',
    'no-contains',
    'merged',
    'no-merged',
    'points-at',
    'format',
    'sort',
    'u',
    'set-upstream-to',
    'unset-upstream',
    'edit-description',
    'column',
    'no-column',
    'color',
}
TAG_LIST = {
    'l',
    'list',
    'n',
    'v',
    'verify',
    'contains',
    'no-contains',
    'merged',
    'no-merged',
    'points-at',
    'sort',
    'format',
    'column',
    'no-column',
    'color',
}


class Usage(Exception):
    """A usage or environment error: exit 2 with the message."""


class Unclear(Exception):
    """A git command that may move a ref and cannot be read: refused with the reason."""


# ---------- The table ----------


def read_json(path, option):
    """The JSON object of a file; raises Usage when it cannot be read or is no object."""
    try:
        with open(path, encoding='utf-8') as handle:
            data = json.load(handle)
    except (OSError, ValueError) as err:
        raise Usage(f'{option} {path}: {err}') from err
    if not isinstance(data, dict):
        raise Usage(f'{option} {path}: a JSON object is needed')
    return data


def globs(value, where):
    """A list of non-empty strings, or a Usage error naming where it is."""
    if not isinstance(value, list) or not all(isinstance(item, str) and item for item in value):
        raise Usage(f'{where} must be a list of non-empty strings')
    return value


def load_table(table_path, rules_path=None):
    """What the verdict judges with: {'permanent': [...], 'tags': [...], 'allow': [...]}. permanent comes from the
    flow's table (its other keys are the flow program's, ignored here); tags and allow from the rules file, whose
    unknown keys are refused (none: every tag judged, nothing allowed). Raises Usage when an input is not valid."""
    table = read_json(table_path, '--table')
    if 'permanent' not in table:
        raise Usage(f'--table {table_path}: "permanent" is needed')
    found = {'permanent': globs(table['permanent'], f'--table {table_path}: permanent'), 'tags': ['*'], 'allow': []}
    if rules_path is None:
        return found
    rules = read_json(rules_path, '--rules')
    where = f'--rules {rules_path}:'
    if set(rules) - RULES_KEYS:
        raise Usage(
            f'{where} unknown keys {", ".join(sorted(set(rules) - RULES_KEYS))}; only ' + ', '.join(sorted(RULES_KEYS))
        )
    found['tags'] = globs(rules.get('tags', ['*']), f'{where} tags')
    allow = rules.get('allow', [])
    if not isinstance(allow, list):
        raise Usage(f'{where} allow must be a list of rules')
    for number, rule in enumerate(allow, 1):
        if not isinstance(rule, dict) or set(rule) - RULE_KEYS or 'actions' not in rule:
            raise Usage(
                f'{where} allow rule {number} must be an object with "actions" and only ' + ', '.join(sorted(RULE_KEYS))
            )
        found['allow'].append({key: globs(value, f'{where} allow rule {number} {key}') for key, value in rule.items()})
    return found


def matches(name, patterns):
    """Whether name matches one of the glob patterns."""
    return any(fnmatch.fnmatchcase(name, pattern) for pattern in patterns)


def is_glob(pattern):
    """Whether a pattern of the table holds a wildcard."""
    return any(char in pattern for char in '*?[')


def allowed(move, kinds, rules):
    """Whether a rule of the table allows the move for one of the kinds given."""
    for rule in rules:
        if 'kinds' in rule and not any(matches(kind, rule['kinds']) for kind in kinds):
            continue
        if not matches(move['ref'], rule.get('branches' if move['type'] == 'branch' else 'tags', [])):
            continue
        if matches(move['action'], rule['actions']):
            return True
    return False


# ---------- The repository ----------


class Repo:
    """The repository judged, read with git; every answer cached."""

    def __init__(self, path):
        """Finds the repository holding path; raises Usage when there is none."""
        if not os.path.isdir(path):
            raise Usage(f'{path}: not a folder')
        self.gitdir = git_dir(path)
        if self.gitdir is None:
            raise Usage(f'{path}: not in a git repository')
        code, top = self.run(path, 'rev-parse', '--show-toplevel')
        self.top = os.path.realpath(top) if code == 0 and top else self.gitdir
        self.start = os.path.realpath(path)
        self.cache = {}

    @staticmethod
    def run(where, *args):
        """git -C where args: (exit code, stdout stripped)."""
        try:
            done = subprocess.run(['git', '-C', where, *args], capture_output=True, text=True, check=False)
        except OSError as err:
            raise Usage(f'git cannot run: {err}') from err
        return done.returncode, done.stdout.strip()

    def git(self, *args):
        """git args in the repository, cached: (exit code, stdout stripped)."""
        if args not in self.cache:
            self.cache[args] = self.run(self.top, *args)
        return self.cache[args]

    def config(self, key, inline):
        """The value of a git configuration key, -c of the command first; None when unset."""
        if key.lower() in inline:
            return inline[key.lower()]
        code, out = self.git('config', '--get', key)
        return out if code == 0 else None

    def config_all(self, key, inline):
        """Every value of a multi-valued git configuration key, -c of the command first."""
        if key.lower() in inline:
            return [inline[key.lower()]]
        code, out = self.git('config', '--get-all', key)
        return out.splitlines() if code == 0 and out else []

    def current(self):
        """The current branch; None when HEAD is detached."""
        code, out = self.git('symbolic-ref', '-q', 'HEAD')
        return out[len('refs/heads/') :] if code == 0 and out.startswith('refs/heads/') else None

    def refs(self, prefix):
        """The refs under prefix: [(short name, object type)], sorted."""
        code, out = self.git('for-each-ref', '--format=%(refname) %(objecttype)', prefix)
        found = []
        for line in out.splitlines() if code == 0 else []:
            name, _, kind = line.rpartition(' ')
            found.append((name[len(prefix) :], kind))
        return sorted(found)

    def branches(self):
        """The local branches."""
        return [name for name, _ in self.refs('refs/heads/')]

    def tags(self, annotated=False):
        """The local tags; with annotated, only the annotated ones."""
        return [name for name, kind in self.refs('refs/tags/') if not annotated or kind == 'tag']

    def has(self, ref):
        """Whether a full ref exists."""
        return self.git('show-ref', '--verify', '-q', ref)[0] == 0

    def commit_of(self, rev):
        """The commit a revision names; None when it names none."""
        code, out = self.git('rev-parse', '-q', '--verify', f'{rev}^{{commit}}')
        return out if code == 0 and out else None


def git_dir(folder):
    """The absolute git folder of the repository holding folder, links resolved; None when there is none."""
    if not os.path.isdir(folder):
        return None
    code, out = Repo.run(folder, 'rev-parse', '--absolute-git-dir')
    return os.path.realpath(out) if code == 0 and out else None


# ---------- The line ----------


def drop_heredocs(line):
    """The line without the bodies of its here-documents."""
    kept, waiting = [], []
    for text in line.split('\n'):
        if waiting:
            strip, delimiter = waiting[0]
            if (text.lstrip('\t') if strip else text) == delimiter:
                waiting.pop(0)
            continue
        kept.append(text)
        for match in HEREDOC.finditer(text):
            if text[match.start() : match.start() + 3] != '<<<':
                waiting.append((match.group(1) == '-', match.group(3)))
    return '\n'.join(kept)


def tokens(line):
    """The words and operators of a shell line; raises Unclear when it cannot be read (an open quote)."""
    lexer = shlex.shlex(drop_heredocs(line), posix=True, punctuation_chars=';&|()<>\n')
    lexer.whitespace = ' \t\r'
    lexer.whitespace_split = True
    lexer.commenters = ''
    try:
        return list(lexer)
    except ValueError as err:
        raise Unclear(f'the line cannot be read: {err}') from err


def unwrap(words):
    """The command a list of words runs, wrappers, assignments and keywords skipped: (argv, through_xargs)."""
    words, xargs = list(words), False
    while words:
        head = os.path.basename(words[0])
        if ASSIGNMENT.match(words[0]) or words[0] in KEYWORDS:
            words.pop(0)
        elif head in ('command', 'exec', 'nohup', 'builtin', 'env', 'sudo', 'doas', 'nice', 'timeout', 'xargs'):
            xargs = xargs or head == 'xargs'
            words.pop(0)
            valued = {
                'env': {'-u', '-C', '-S'},
                'sudo': {'-u', '-g', '-h', '-p', '-C', '-D', '-U'},
                'nice': {'-n'},
                'timeout': {'-s', '-k'},
                'xargs': {'-I', '-n', '-L', '-P', '-s', '-d', '-E', '-a'},
            }.get(head, set())
            while words and (words[0].startswith('-') or (head == 'env' and ASSIGNMENT.match(words[0]))):
                if words.pop(0) in valued and words:
                    words.pop(0)
            if head == 'timeout' and words:
                words.pop(0)  # the duration
        else:
            break
    return words, xargs


def walk(line, folder, depth=0):
    """The git commands of a shell line run from folder: [(argv, folder or None, through_xargs)], in line order.
    folder follows cd and pushd (None once it cannot be told) and comes back at the end of a ( ) group."""
    if depth > MAX_DEPTH:
        raise Unclear('the line nests commands too deep to be read')
    found, stack, words, skip = [], [], [], False
    state = {'folder': folder}

    def finish():
        """Reads the words gathered as one command."""
        argv, xargs = unwrap(words)
        words.clear()
        if not argv:
            return
        name = os.path.basename(argv[0])
        if name in ('cd', 'pushd', 'popd'):
            target = next((word for word in argv[1:] if not word.startswith('-')), None)
            here = state['folder']
            if (
                name == 'popd'
                or target is None
                or target == '-'
                or target.startswith('~')
                or here is None
                or any(mark in target for mark in UNREADABLE)
            ):
                state['folder'] = None
            else:
                state['folder'] = os.path.normpath(os.path.join(here, target))
        elif name in SHELLS and '-c' in argv[1:]:
            index = argv.index('-c')
            if index + 1 < len(argv):
                found.extend(walk(argv[index + 1], state['folder'], depth + 1))
        elif name == 'git':
            found.append((argv, state['folder'], xargs))

    for token in tokens(line):
        if skip:
            skip = False
            continue
        if token == '(':
            finish()
            stack.append(state['folder'])
        elif token == ')':
            finish()
            if stack:
                state['folder'] = stack.pop()
        elif set(token) <= SEPARATOR_CHARS:
            finish()
        elif '<' in token or '>' in token:
            if words and words[-1].isdigit():
                words.pop()  # the file descriptor of the redirection
            skip = True  # its target
        else:
            words.append(token)
    finish()
    return found


# ---------- The options of a git command ----------


class Options:
    """The options of a git command: flags {name: [value or True]}, operands, and the words after --."""

    def __init__(self, args, short_valued='', long_valued=()):
        """Splits args; a short option of short_valued or a long one of long_valued takes the next word."""
        self.flags, self.operands, self.paths = {}, [], None
        index = 0
        while index < len(args):
            word = args[index]
            index += 1
            if self.paths is not None:
                self.paths.append(word)
            elif word == '--':
                self.paths = []
            elif word.startswith('--'):
                name, equal, value = word[2:].partition('=')
                if not equal and name in long_valued and index < len(args):
                    value, equal = args[index], '='
                    index += 1
                self.flags.setdefault(name, []).append(value if equal else True)
            elif word.startswith('-') and len(word) > 1:
                for position, char in enumerate(word[1:], 1):
                    if char in short_valued:
                        value = word[position + 1 :]
                        if not value and index < len(args):
                            value = args[index]
                            index += 1
                        self.flags.setdefault(char, []).append(value)
                        break
                    self.flags.setdefault(char, []).append(True)
            else:
                self.operands.append(word)

    def has(self, *names):
        """Whether one of the options was given."""
        return any(name in self.flags for name in names)

    def value(self, *names):
        """The last value given to one of the options (in the order of names); None when none was."""
        for name in names:
            values = [value for value in self.flags.get(name, []) if value is not True]
            if values:
                return values[-1]
        return None


def clear(word, what):
    """The word, or Unclear when it holds a variable or a substitution."""
    if word is not None and any(mark in word for mark in UNREADABLE):
        raise Unclear(f'{what} {word!r} holds a variable or a substitution')
    return word


# ---------- The moves of each git command ----------


class Command:
    """One git command judged: the repository, the -c values, the table, the state of the line (the current branch
    once a command of it switched) and the moves found."""

    def __init__(self, repo, inline, table, state):
        """Keeps what the command is judged with."""
        self.repo, self.inline, self.table, self.state = repo, inline, table, state
        self.moves = []

    def current(self):
        """The current branch at this point of the line; None when HEAD is detached. Raises Unclear when an earlier
        command of the line switched to a branch that cannot be told."""
        current = self.state.get('current', UNKNOWN)
        if current is UNKNOWN:
            current = self.state['current'] = self.repo.current()
        if current is LOST:
            raise Unclear('an earlier command of the line switched to a branch that cannot be told')
        return current

    def switched(self, opts, sub):
        """Follows a switch of the current branch by git checkout or switch (-b, -c, -B, -C, --orphan, a branch,
        --detach); a checkout of paths switches nothing."""
        new = opts.value('b', 'B', 'c', 'C', 'create', 'force-create', 'orphan')
        if new:
            self.state['current'] = new
        elif opts.has('detach') or (sub == 'switch' and opts.has('d')):
            self.state['current'] = None
        elif opts.paths is None and len(opts.operands) == 1 and not opts.has('p', 'patch'):
            target = opts.operands[0]
            if any(mark in target for mark in UNREADABLE) or target == '-':
                self.state['current'] = LOST
            elif self.repo.has(f'refs/heads/{target}'):
                self.state['current'] = target
            elif self.repo.commit_of(target):
                self.state['current'] = None

    def add(self, kind, ref, action, where='local'):
        """Records a move of a branch or a tag."""
        if ref:
            self.moves.append({'type': kind, 'ref': ref, 'action': action, 'where': where})

    def branch(self, name, action, where='local'):
        """Records a move of a branch."""
        self.add('branch', name, action, where)

    def kind_of(self, name):
        """'tag' for a name that is a local tag and no local branch, else 'branch'."""
        if self.repo.has(f'refs/tags/{name}') and not self.repo.has(f'refs/heads/{name}'):
            return 'tag'
        return 'branch'

    def full(self, ref, default):
        """(type, short name) of a ref: refs/heads/ a branch, refs/tags/ a tag, any other refs/ none, a bare name
        the default type."""
        for prefix, kind in (('refs/heads/', 'branch'), ('refs/tags/', 'tag')):
            if ref.startswith(prefix):
                return kind, ref[len(prefix) :]
        if ref.startswith('refs/'):
            return None, None
        return default, ref

    def permanents_named(self):
        """The permanent branches of the table that are names, not globs."""
        return [name for name in self.table['permanent'] if not is_glob(name)]

    # -- push

    def push(self, opts):
        """git push."""
        repo, current = self.repo, self.current()
        if opts.has('n', 'dry-run'):
            return
        remote = opts.value('repo') or (opts.operands[0] if opts.operands else None)
        if remote is None:
            remote = (
                (repo.config(f'branch.{current}.pushRemote', self.inline) if current else None)
                or repo.config('remote.pushDefault', self.inline)
                or (repo.config(f'branch.{current}.remote', self.inline) if current else None)
                or 'origin'
            )
        where = f'remote {remote}'
        specs = opts.operands[1:] + (opts.paths or [])
        force = opts.has('f', 'force', 'force-with-lease', 'mirror')
        action = 'push-force' if force else 'push'
        if opts.has('mirror'):
            for name in sorted(set(repo.branches() + self.permanents_named())):
                self.branch(name, 'push-force', where)
            for name in repo.tags():
                self.add('tag', name, 'push-force', where)
            return
        if opts.has('d', 'delete'):
            for spec in specs:
                kind, name = self.full(clear(spec, 'the ref'), None)
                self.add(kind or self.kind_of(name), name, 'push-delete', where) if kind or name else None
            return
        if opts.has('prune'):
            for name in self.permanents_named():
                if name not in repo.branches():
                    self.branch(name, 'push-delete', where)
        if opts.has('all', 'branches'):
            for name in repo.branches():
                self.branch(name, action, where)
        if opts.has('tags'):
            for name in repo.tags():
                self.add('tag', name, action, where)
        if opts.has('follow-tags'):
            for name in repo.tags(annotated=True):
                self.add('tag', name, 'push', where)
        for spec in specs:
            self.refspec(clear(spec, 'the refspec'), force, where, current)
        if specs or opts.has('all', 'branches', 'tags'):
            return
        configured = repo.config_all(f'remote.{remote}.push', self.inline)
        for spec in configured:
            self.refspec(spec, force, where, current)
        mode = (repo.config('push.default', self.inline) or 'simple').lower()
        if configured or mode == 'nothing':
            return
        if mode == 'matching':
            self.refspec(':', force, where, current)
        elif current and mode in ('upstream', 'tracking'):
            merge = repo.config(f'branch.{current}.merge', self.inline) or current
            self.branch(self.full(merge, 'branch')[1], action, where)
        elif current:
            self.branch(current, action, where)

    def refspec(self, spec, force, where, current):
        """The moves of one push refspec ([+]<src>[:<dst>])."""
        repo = self.repo
        plus = spec.startswith('+')
        spec = spec[1:] if plus else spec
        action = 'push-force' if force or plus else 'push'
        if spec == ':':
            for name in repo.branches():
                self.branch(name, action, where)
            return
        source, colon, target = spec.partition(':')
        if colon and not source:
            kind, name = self.full(target, None)
            self.add(kind or self.kind_of(name), name, 'push-delete', where)
            return
        if '*' in source:
            pattern = re.compile(re.escape(source).replace(r'\*', '(.*)') + '$')
            for prefix in ('refs/heads/', 'refs/tags/'):
                for name, _ in repo.refs(prefix):
                    found = pattern.match(prefix + name) or (prefix == 'refs/heads/' and pattern.match(name))
                    if found:
                        kind, short = self.full(
                            (target or source).replace('*', found.group(1)),
                            'tag' if prefix == 'refs/tags/' else 'branch',
                        )
                        self.add(kind, short, action, where)
            return
        if source in ('HEAD', '@'):
            source_kind, source_name = 'branch', current
        elif source.startswith('refs/'):
            source_kind, source_name = self.full(source, None)
        elif repo.has(f'refs/heads/{source}') or repo.has(f'refs/tags/{source}'):
            source_kind, source_name = self.kind_of(source), source
        else:
            source_kind, source_name = 'branch', None  # a commit: only with a destination
        if colon:
            kind, name = self.full(target, source_kind or 'branch')
        else:
            kind, name = source_kind, source_name
        self.add(kind, name, action, where)

    # -- fetch and pull

    def fetched(self, specs, force):
        """The moves of fetch refspecs into a local branch or tag (src:dst, tag <name>)."""
        words = list(specs)
        while words:
            spec = clear(words.pop(0), 'the refspec')
            if spec == 'tag' and words:
                self.add('tag', clear(words.pop(0), 'the tag'), 'fetch-force' if force else 'fetch')
                continue
            plus = spec.startswith('+')
            _, colon, target = (spec[1:] if plus else spec).partition(':')
            if colon and target:
                kind, name = self.full(target, 'branch')
                self.add(kind, name, 'fetch-force' if force or plus else 'fetch')

    def fetch(self, opts):
        """git fetch."""
        if opts.has('dry-run') or opts.has('all', 'multiple'):
            return
        specs = opts.operands[1:] + (opts.paths or [])
        if not specs:
            current = self.current()
            remote = (
                opts.operands[0]
                if opts.operands
                else ((self.repo.config(f'branch.{current}.remote', self.inline) if current else None) or 'origin')
            )
            specs = self.repo.config_all(f'remote.{remote}.fetch', self.inline)
        self.fetched(specs, opts.has('f', 'force'))

    def pull(self, opts):
        """git pull: its refspecs into local refs, then a merge or a rebase of the current branch."""
        if opts.has('dry-run'):
            return
        self.fetched(opts.operands[1:], opts.has('f', 'force'))
        current = self.current()
        if not current:
            return
        rebase = opts.value('rebase')
        if opts.has('no-rebase'):
            rebase = 'false'
        elif rebase is None and opts.has('rebase', 'r'):
            rebase = 'true'
        elif rebase is None:
            rebase = (
                self.repo.config(f'branch.{current}.rebase', self.inline)
                or self.repo.config('pull.rebase', self.inline)
                or 'false'
            )
        if rebase.lower() not in ('false', 'no', 'off', '0'):
            self.branch(current, 'pull-rebase')
        elif opts.has('squash') or (opts.has('no-commit') and opts.has('no-ff')):
            return
        elif opts.has('ff-only') or (
            not opts.has('ff', 'no-ff') and (self.repo.config('pull.ff', self.inline) or '').lower() == 'only'
        ):
            self.branch(current, 'pull-ff-only')
        else:
            self.branch(current, 'pull')

    # -- on the current branch

    def merge(self, opts):
        """git merge."""
        if opts.has('abort', 'quit', 'squash') or (opts.has('no-commit') and opts.has('no-ff')):
            return
        only = opts.has('ff-only') or (
            not opts.has('ff', 'no-ff', 'continue')
            and (self.repo.config('merge.ff', self.inline) or '').lower() == 'only'
        )
        self.branch(self.current(), 'merge-ff-only' if only else 'merge')

    def commit(self, opts):
        """git commit."""
        if not opts.has('dry-run'):
            self.branch(self.current(), 'commit-amend' if opts.has('amend') else 'commit')

    def sequence(self, opts, action):
        """git cherry-pick, revert and am: a commit on the current branch, but for an abort or no commit."""
        if not opts.has('abort', 'quit', 'n', 'no-commit', 'show-current-patch'):
            self.branch(self.current(), action)

    def rebase(self, opts):
        """git rebase: the branch it names, else the current one; --continue and --skip, the branch being
        rebased."""
        if opts.has('abort', 'quit', 'show-current-patch', 'edit-todo'):
            return
        if opts.has('continue', 'skip'):
            for folder in ('rebase-merge', 'rebase-apply'):
                try:
                    with open(os.path.join(self.repo.gitdir, folder, 'head-name'), encoding='utf-8') as handle:
                        kind, name = self.full(handle.read().strip(), None)
                except OSError:
                    continue
                if kind == 'branch':
                    self.branch(name, 'rebase')
            return
        operands = opts.operands
        named = operands[0] if opts.has('root') and operands else (operands[1] if len(operands) > 1 else None)
        self.branch(clear(named, 'the branch') or self.current(), 'rebase')
        if named:
            self.state['current'] = named

    def reset(self, opts):
        """git reset: the current branch, when it names a commit other than HEAD and no path."""
        if opts.has('p', 'patch', 'pathspec-from-file') or opts.paths or len(opts.operands) != 1:
            return
        target = self.repo.commit_of(clear(opts.operands[0], 'the commit'))
        if target and target != self.repo.commit_of('HEAD'):
            self.branch(self.current(), 'reset')

    # -- branches and tags

    def create(self, name, force):
        """A branch created, or reset with force; none when it exists and there is no force."""
        exists = self.repo.has(f'refs/heads/{clear(name, "the branch")}')
        if force and exists:
            self.branch(name, 'branch-force')
        elif not exists:
            self.branch(name, 'branch-create')

    def branch_command(self, opts):
        """git branch."""
        names = [clear(name, 'the branch') for name in opts.operands]
        if opts.has('d', 'D', 'delete'):
            if not opts.has('r', 'remotes'):
                for name in names:
                    if self.repo.has(f'refs/heads/{name}'):
                        self.branch(name, 'branch-delete')
            return
        for flags, action in ((('m', 'M', 'move'), 'branch-rename'), (('c', 'C', 'copy'), 'branch-copy')):
            if opts.has(*flags):
                if not names:
                    return
                old, new = (names[0], names[1]) if len(names) > 1 else (self.current(), names[0])
                if old and self.repo.has(f'refs/heads/{old}'):
                    if action == 'branch-rename':
                        self.branch(old, action)
                    self.branch(new, action)
                return
        if names and not opts.has(*BRANCH_LIST):
            self.create(names[0], opts.has('f', 'force'))

    def tag(self, opts):
        """git tag."""
        names = [clear(name, 'the tag') for name in opts.operands]
        if opts.has('d', 'delete'):
            for name in names:
                if self.repo.has(f'refs/tags/{name}'):
                    self.add('tag', name, 'tag-delete')
            return
        if not names or opts.has(*TAG_LIST):
            return
        exists = self.repo.has(f'refs/tags/{names[0]}')
        if exists and opts.has('f', 'force'):
            self.add('tag', names[0], 'tag-force')
        elif not exists:
            self.add('tag', names[0], 'tag-create')

    def checkout(self, opts, create, force):
        """git checkout -b/-B, switch -c/-C, worktree add -b/-B, and --orphan."""
        for flag, forced in ((create, False), (force, True), ('orphan', False)):
            name = opts.value(flag)
            if name:
                self.create(name, forced)

    def update_ref(self, opts):
        """git update-ref."""
        if opts.has('stdin'):
            raise Unclear('update-ref --stdin reads the refs it moves from its input')
        if not opts.operands:
            return
        ref = clear(opts.operands[0], 'the ref')
        if ref == 'HEAD':
            kind, name = (None, None) if opts.has('no-deref') else ('branch', self.current())
        else:
            kind, name = self.full(ref, None)
        if kind and opts.has('d'):
            self.add(kind, name, f'{kind}-delete')
        elif kind and len(opts.operands) > 1:
            self.add(kind, name, 'update-ref')

    def rewrite(self, sub, args):
        """git filter-branch and filter-repo: the branches they rewrite, and the tags."""
        repo = self.repo
        if sub == 'filter-repo' or '--all' in args:
            for name in repo.branches():
                self.branch(name, 'rewrite')
            if sub == 'filter-repo' or any(word.startswith('--tag-name-filter') for word in args):
                for name in repo.tags():
                    self.add('tag', name, 'rewrite')
            return
        named = [word for word in args if repo.has(f'refs/heads/{word}')]
        for name in named or [self.current()]:
            self.branch(name, 'rewrite')

    def run(self, sub, args):
        """Finds the moves of one git command: sub and its arguments."""
        short, long = VALUED[sub]
        if sub == 'worktree':
            if not args or args[0] != 'add':
                return
            args = args[1:]
        opts = Options(args, short, long)
        if sub == 'push':
            self.push(opts)
        elif sub == 'fetch':
            self.fetch(opts)
        elif sub == 'pull':
            self.pull(opts)
        elif sub == 'merge':
            self.merge(opts)
        elif sub == 'commit':
            self.commit(opts)
        elif sub in ('cherry-pick', 'revert', 'am'):
            self.sequence(opts, sub)
        elif sub == 'rebase':
            self.rebase(opts)
        elif sub == 'reset':
            self.reset(opts)
        elif sub == 'branch':
            self.branch_command(opts)
        elif sub == 'tag':
            self.tag(opts)
        elif sub == 'worktree':
            self.checkout(opts, 'b', 'B')
        elif sub == 'checkout':
            self.checkout(opts, 'b', 'B')
            self.switched(opts, sub)
        elif sub == 'switch':
            self.checkout(opts, 'c', 'C')
            self.checkout(opts, 'create', 'force-create')
            self.switched(opts, sub)
        elif sub == 'update-ref':
            self.update_ref(opts)
        else:
            self.rewrite(sub, args)


# ---------- The judgement ----------


def git_globals(argv, folder):
    """The global options of a git argv: (index of the subcommand, folder after -C or None, -c values, whether
    --git-dir, --work-tree or --namespace points it elsewhere, the -C path that cannot be read or None)."""
    index, inline, elsewhere, unread = 1, {}, False, None
    while index < len(argv) and argv[index].startswith('-'):
        word = argv[index]
        index += 1
        if word in ('-C', '-c', '--git-dir', '--work-tree', '--namespace', '--config-env') and index < len(argv):
            value = argv[index]
            index += 1
        else:
            word, _, value = word.partition('=')
        if word == '-C':
            if any(mark in value for mark in UNREADABLE) or value.startswith('~'):
                unread = value
            elif folder is not None:
                folder = os.path.normpath(os.path.join(folder, value))
        elif word == '-c':
            key, _, setting = value.partition('=')
            inline[key.lower()] = setting if _ else 'true'
        elif word in ('--git-dir', '--work-tree', '--namespace'):
            elsewhere = True
    return index, folder, inline, elsewhere, unread


def judge_git(argv, folder, xargs, repo, table, state, depth=0):
    """The moves of one git command run from folder: (moves, problems); each move carries the command."""
    if depth > MAX_DEPTH:
        return [], [f'cannot tell: {shlex.join(argv)}: its aliases nest too deep']
    shown = shlex.join(argv)
    index, folder, inline, elsewhere, unread = git_globals(argv, folder)
    if index >= len(argv):
        return [], []
    sub, args = argv[index], argv[index + 1 :]
    try:
        clear(sub, 'the git command')
        if sub not in MOVERS:
            alias = repo.config(f'alias.{sub}', inline)
            if not alias:
                return [], []
            if alias.startswith('!'):
                moves, problems = [], []
                for inner, where, through in walk(alias[1:] + ' ' + shlex.join(args), folder, depth + 1):
                    found, issues = judge_git(inner, where, through or xargs, repo, table, state, depth + 1)
                    moves += found
                    problems += issues
                return moves, problems
            expanded = argv[:index] + shlex.split(alias) + args
            moves, problems = judge_git(expanded, folder, xargs, repo, table, state, depth + 1)
            return [dict(move, command=shown) for move in moves], problems
        if xargs:
            raise Unclear('xargs gives it arguments the line does not show')
        if unread is not None:
            raise Unclear(f'the folder of -C {unread!r} cannot be told')
        if elsewhere:
            raise Unclear('--git-dir, --work-tree or --namespace point it at refs the verdict does not judge')
        if folder is None:
            raise Unclear('the folder it runs in cannot be told')
        if git_dir(folder) != repo.gitdir:
            if sub in ('checkout', 'switch') and not any(
                word.startswith(('-b', '-B', '-c', '-C', '--orphan', '--create', '--force-create')) for word in args
            ):
                return [], []  # a switch in another repository moves no ref
            return [], [f'refused: {shown} runs in {folder}, not in the repository judged ({repo.top}).']
        command = Command(repo, inline, table, state)
        command.run(sub, args)
    except Unclear as err:
        return [], [f'cannot tell: {shown}: {err}.']
    moves = []
    for move in command.moves:
        judged = table['permanent'] if move['type'] == 'branch' else table['tags']
        if matches(move['ref'], judged):
            moves.append(dict(move, command=shown))
    return moves, []


def judge(line, repo, table, kinds):
    """The report of a line: the moves in line order, each allowed or refused, the verdict and its reasons."""
    try:
        commands = walk(line, repo.start)
    except Unclear as err:
        commands, problems = [], [f'cannot tell: {err}.']
    else:
        problems = []
    moves, state = [], {}
    for argv, folder, xargs in commands:
        found, issues = judge_git(argv, folder, xargs, repo, table, state)
        problems += issues
        for move in found:
            entry = dict(move, allowed=allowed(move, kinds, table['allow']))
            if entry not in moves:
                moves.append(entry)
    given = ', '.join(kinds) if kinds else 'no kind was given'
    for move in moves:
        if not move['allowed']:
            problems.append(
                f'refused: {describe(move)} by {move["command"]}: the flow allows it for none of the '
                f'kinds given ({given}).'
            )
    return {
        'repository': repo.top,
        'kinds': list(kinds),
        'moves': moves,
        'verdict': 'refused' if problems else 'allowed',
        'reasons': problems,
    }


def describe(move):
    """A move in words: '<type> <ref>: <action>[ to <remote>]'."""
    where = '' if move['where'] == 'local' else f' to {move["where"][len("remote ") :]}'
    return f'{move["type"]} {move["ref"]}: {move["action"]}{where}'


def render(report):
    """The report as text."""
    out = [f'REPOSITORY: {report["repository"]}', f'KINDS: {", ".join(report["kinds"]) or "none"}', 'MOVES:']
    out += [
        f'  {describe(move)}, {"allowed" if move["allowed"] else "refused"}, by: {move["command"]}'
        for move in report['moves']
    ] or ['  (none)']
    out.append(f'VERDICT: {report["verdict"]}')
    out += [f'  {reason}' for reason in report['reasons']]
    return '\n'.join(out)


def main(argv):
    """Reads the inputs, judges the line and prints the report; the exit code is the verdict."""
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument('repo', nargs='?')
    parser.add_argument('--table')
    parser.add_argument('--rules')
    parser.add_argument('--line')
    parser.add_argument('--kind', action='append', default=[])
    parser.add_argument('--json', action='store_true')
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('-h', '--help', action='store_true')
    try:
        args = parser.parse_args(argv)
    except SystemExit:
        print(USAGE, file=sys.stderr)
        return EXIT_USAGE
    if args.help:
        print(__doc__.strip())
        return EXIT_ALLOWED
    try:
        if not args.repo or not args.table or args.line is None:
            raise Usage(USAGE)
        if any(not kind for kind in args.kind):
            raise Usage('--kind needs a name')
        line = sys.stdin.read() if args.line == '-' else args.line
        table = load_table(args.table, args.rules)
        repo = Repo(args.repo)
    except Usage as err:
        print(f'error: {err}', file=sys.stderr)
        return EXIT_USAGE
    report = judge(line, repo, table, sorted(set(args.kind)))
    print(json.dumps(report, indent=1, sort_keys=True) if args.json else render(report))
    return EXIT_REFUSED if report['verdict'] == 'refused' else EXIT_ALLOWED


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
