"""The judge of place: which work branch path a folder belongs to, and whether a command line stays in it.

The shell is not parsed here: a command-line parser the caller gives (guard_bash, the path of a Python file, or an
argv naming one, whose words after the file are its sys.argv while it loads) is loaded as a module and its names
reused: walk(line, cwd, shared=...) yielding one entry per command (argv, folder,
redirects, env, vars, wrappers, bare, remote, or a reason), word_stays(word, folder, place, home), reaches_out,
removes_git, plain_words, first_operand, resolve_folder(folder, target, variables, home), and the constants
TOKEN_SEPARATORS, URL, UNCLEAR_WRAPPERS, WHOLE_CLONE, SAFE_TARGETS and MAX_TEXTS. What this module adds is the
place itself, as parameters: a folder belongs to the work branch path of the list given that holds it (owner_of),
whatever the layout.

A line gets one of three verdicts (judge):

- run: the line starts in a work branch path that is the session's, on a branch that is not permanent, and every
  command of it stays in that path (every folder, path, redirection), out of its .git, and reaches no remote system.
- deny: the wrong place, with no way around: the folder is in no work branch path, its branch is permanent, its
  record names another session, or a command of the line runs in or names a path outside it (another work branch
  path, the main checkout, /etc, ~). The reason names the path and its branch and says where the session's own
  branch is.
- ask: the right place, but a command reaches a remote system or acts outside the path by what it is (a push, a
  publish, ssh, a global install, a docker command that leaves the path or what the work made: containers.py), or the
  judge cannot tell (an unreadable line, a variable, a wrapper it cannot
  follow, a local secret file). The permission mode judges it instead.

The home folder a word starting with ~ names is a parameter (home), given to the parser too (shared 'home' of walk,
the home argument of word_stays and resolve_folder), so neither takes the HOME of the environment: with none given,
such a word cannot be told and asks. The git flow runs as common.flow runs it (common.program_argv).

Three things are judged here, whatever the parser says: /dev/null is no place; a git config that only reads the
repository's own configuration reaches nothing (reads_config); what takes the .git of the path along is judged as
rm -rf of the path is (takes_git): a recursive chmod, chown or chgrp of the path (git runs no hook that lost its
executable bit), and a find whose action may delete, move or change a file the .git holds now, or a folder above it.

A path whose record names no session runs with a warning. A guard against mistakes, not against a hostile program:
text a shell builds at run time is not seen.
"""

import dataclasses
import fnmatch
import importlib.util
import os
import re
import shlex
import subprocess
import sys

from . import common, containers, record

RUN, DENY, ASK = 'run', 'deny', 'ask'
MUST_NOT = 'You MUST NOT run this command there.'
# What a word holds that the judge cannot read as one path: a variable, a substitution, code or a message.
NOT_A_PATH = ('$', '`')
WILDCARDS = '*?[{'
_GUARDS = {}
# Never a place, as an operand or as a redirection: what is read there is nothing, what is written there is lost.
NULL_DEVICE = '/dev/null'
# The options of git before its command that take a value, and what makes a git config line only read: its forms, and
# the options that may go with them (none that names another scope than the repository's, or another file).
GIT_VALUED = ('-C', '-c', '--git-dir', '--work-tree', '--namespace')
CONFIG_READS = frozenset({'--get', '--get-all', '--get-regexp', '--get-urlmatch', '--list', '-l'})
CONFIG_READ_WORDS = frozenset({'get', 'list'})
CONFIG_BESIDE = re.compile(r'--local|--worktree|-z|--null|--name-only|--show-origin|--show-scope|--all|--regexp'
                           r'|--url=.*|--type=.*|--bool|--int|--bool-or-int|--path|--expiry-date|--(no-)?includes'
                           r'|--(default|value)=.*|--fixed-value|--show-names')  # fmt: skip
# What changes the modes or the owner of a file, and its option for a whole folder.
MODES = frozenset({'chmod', 'chown', 'chgrp'})
RECURSIVE = re.compile(r'-[a-zA-Z]*R[a-zA-Z]*|--rec\w*')
WIPES, CHANGES, HANDS = 'deletes or moves', 'changes the modes or the owner of', 'runs a command that may change'
# find: its options before the starting points, the actions that run a command, the commands of those that delete or
# move, those that only read the files they are given (any other, a shell or a sudo included, may do anything), the
# tests of a name (of the whole path or not), and what of a pattern is not told here as find tells it (an escape, a
# class, a ^ that negates).
FIND_OPTIONS = re.compile(r'-[HLP]+|-O\d*')
FIND_RUNS = frozenset({'-exec', '-execdir', '-ok', '-okdir'})
FIND_DELETERS = frozenset({'rm', 'mv', 'unlink', 'rmdir'})
FIND_READERS = frozenset({
    '[', 'basename', 'cat', 'cksum', 'cmp', 'cut', 'diff', 'dirname', 'du', 'echo', 'egrep', 'false', 'fgrep', 'file',
    'grep', 'head', 'jq', 'ls', 'md5sum', 'od', 'printf', 'readlink', 'realpath', 'sha1sum', 'sha256sum', 'sha512sum',
    'stat', 'strings', 'tail', 'test', 'true', 'wc',
})  # fmt: skip
FIND_NAMES = re.compile(r'-(i?)(?:name|(path|wholename))')
NOT_TOLD = re.compile(r'\\|\[[\[^:=.]')
FIND_SIGNS = frozenset({'(', ')', '!', ','})


@dataclasses.dataclass(frozen=True)
class Verdict:
    """What the judge decided: outcome (RUN, DENY or ASK), its reason (empty for RUN), the warnings to show, and the
    work branch path the line starts in with its branch (None when there is none). containers: what the docker commands
    of a line that runs may do (containers.Plan; None with none)."""

    outcome: str
    reason: str = ''
    warnings: tuple = ()
    place: str = None
    branch: str = None
    containers: object = None


def load_guard(guard_bash):
    """The command-line parser's module, loaded from the path given, or from the Python file of an argv (a list:
    common.program_at) with the words after that file as its sys.argv while it loads; once per file and words. Raises
    common.Usage when the file is missing."""
    file, words = guard_bash, None
    if not isinstance(guard_bash, str):
        at = common.program_at(guard_bash)
        if at is None:
            raise common.Usage(f'no command-line parser at {shlex.join(guard_bash)}')
        file, words = guard_bash[at], guard_bash[at + 1 :]
    real = os.path.realpath(file)
    key = (real, *(words or ()))
    if key not in _GUARDS:
        if not os.path.isfile(real):
            raise common.Usage(f'no command-line parser at {file}')
        spec = importlib.util.spec_from_file_location('workbranch_guard_bash', real)
        module = importlib.util.module_from_spec(spec)
        kept = sys.argv
        try:
            if words is not None:
                sys.argv = [real, *words]
            spec.loader.exec_module(module)
        finally:
            sys.argv = kept
        _GUARDS[key] = module
    return _GUARDS[key]


def owner_of(folder, branch_paths):
    """The work branch path of the list that holds a folder (links resolved; the deepest one when paths nest), as a
    physical path; None when the folder is unknown, holds a variable or lies in none of them."""
    if not folder or '$' in folder:
        return None
    real = os.path.realpath(folder)
    best = None
    for path in branch_paths:
        top = os.path.realpath(path)
        if common.inside(real, top) and (best is None or len(top) > len(best)):
            best = top
    return best


def is_permanent(branch, git_flow):
    """Whether the git flow (the program given) types the branch as permanent (git_flow type <branch> prints
    permanent)."""
    try:
        done = subprocess.run(
            common.program_argv(git_flow, 'type', branch),
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise common.Refused(f'the git flow did not answer the type of {branch}: {exc}') from exc
    return done.returncode == 0 and done.stdout.strip() == 'permanent'


# How a refusal names the HEAD of a release path, which has no branch.
RELEASE_HEAD = 'a release path (HEAD detached)'


def shown_branch(found):
    """The branch of a record as the judge names it: its name, or RELEASE_HEAD for a release path."""
    return found['branch'] if found['branch'] is not None else RELEASE_HEAD


def read_or_none(path):
    """The record of the work branch at path, or None when the path is no work branch path."""
    try:
        return record.read(path)
    except common.Refused:
        return None


def own_path_of(session, branch_paths):
    """The first work branch path of the list whose record names the session, as a physical path; None with no
    session or no such path."""
    if not session:
        return None
    for path in branch_paths:
        found = read_or_none(path)
        if found and found.get('session') == session:
            return os.path.realpath(path)
    return None


def reads_config(argv):
    """Whether the command is a git config that only reads the repository's own configuration (git config --get,
    --get-all, --get-regexp, --list, get, list): it reaches nothing. One of another scope (--global, --system) or of a
    file given is not told as one."""
    if os.path.basename(argv[0]) != 'git':
        return False
    rest = list(argv[1:])
    while rest and rest[0].startswith('-'):
        word = rest.pop(0)
        if word in GIT_VALUED and rest:
            rest.pop(0)
    if rest[:1] != ['config']:
        return False
    words = rest[1:]
    options = [word for word in words if word.startswith('-')]
    if any(word not in CONFIG_READS and not CONFIG_BESIDE.fullmatch(word) for word in options):
        return False
    return any(word in CONFIG_READS for word in options) or words[:1] != [] and words[0] in CONFIG_READ_WORDS


class FindLine:
    """The expression of a find, tried on a file as find tries it: left to right, a test after the ones before it hold,
    a side of an -o when the side before it does not. A test of a name or a type is told; any other may hold or not, and
    so may an action, so what this finds reached is all that find could reach, and at times more (-prune, -maxdepth and
    -mindepth are not read)."""

    def __init__(self, words):
        """Reads the words after the starting points; acts: what each action does (WIPES, CHANGES, HANDS)."""
        self.acts, self.words = [], list(words)
        self.tree = self._read()

    def _read(self):
        """The tree of the words up to the closing parenthesis, or the end: ('all', nodes), each tried while the ones
        before it hold, ('not', node), ('list', nodes), the nodes a comma parts, and the leaves of _primary. a -o b is
        not (not a and not b), which find tries the same way. What several nodes of a list answer is not told: find
        does not always answer by the last one, as it says."""
        lists, sides, tests, negated = [], [], [], False
        while self.words:
            word = self.words.pop(0)
            if word == ')':
                break
            if word in ('!', '-not'):
                negated = not negated
            elif word in ('-o', '-or', ','):
                sides, tests = [*sides, ('not', ('all', tests))], []
                if word == ',':
                    lists, sides = [*lists, ('not', ('all', sides))], []
            elif word not in ('-a', '-and'):
                found = self._read() if word == '(' else self._primary(word)
                tests.append(('not', found) if negated else found)
                negated = False
        return 'list', [*lists, ('not', ('all', [*sides, ('not', ('all', tests))]))]

    def _primary(self, word):
        """One test or action, its own words taken."""
        named = FIND_NAMES.fullmatch(word)
        if word == '-delete':
            return self._act(WIPES, '-delete')
        if word in FIND_RUNS:
            return self._command()
        if self.words and (named or word == '-type'):
            value = self.words.pop(0)
            if not named:
                return 'type', value.split(',')
            if NOT_TOLD.search(value):
                return 'any', None
            return 'path' if named[2] else 'name', re.compile(fnmatch.translate(value), re.I if named[1] else 0)
        while self.words and self.words[0] not in FIND_SIGNS and not self.words[0].startswith('-'):
            self.words.pop(0)
        return 'any', None

    def _command(self):
        """The command of an action, up to its ; or its {} +."""
        argv = []
        while self.words:
            word = self.words.pop(0)
            if word == ';' or word == '+' and argv[-1:] == ['{}']:
                break
            argv.append(word)
        name = os.path.basename(argv[0]) if argv else ''
        if name in FIND_READERS:
            return 'any', None
        if name in MODES:
            return self._act(CHANGES, 'below' if any(RECURSIVE.fullmatch(word) for word in argv) else 'itself')
        return self._act(WIPES if name in FIND_DELETERS else HANDS, 'below')

    def _act(self, does, reach):
        """An action that takes something along. reach: '-delete' (a file, or an empty folder), 'itself', or 'below'
        (a folder with what it holds)."""
        self.acts.append(does)
        return 'act', (does, reach)

    def reached(self, shown, kind, holds):
        """What the actions reached on one file do to the .git. shown: its path as find writes it; kind: f, d or l;
        holds: 'the .git' (a folder above it), 'something' or '' (nothing)."""
        found = []

        def tried(node):
            """(whether it may hold, whether it may not)."""
            what, of = node
            if what == 'all':
                fails = False
                for each in of:
                    held, failed = tried(each)
                    fails = fails or failed
                    if not held:
                        return False, True
                return True, fails
            if what == 'not':
                return tried(of)[::-1]
            if what == 'list':
                answers = [tried(each) for each in of]
                return answers[0] if len(answers) == 1 else (True, True)
            if what == 'act' and (not holds or of[1] == 'below' or of[1] == 'itself' and holds != 'the .git'):
                found.append(of[0])
            if what in ('act', 'any'):
                return True, True
            name = os.path.basename(shown.rstrip('/')) or '/'
            says = kind in of if what == 'type' else bool(of.match(shown if what == 'path' else name))
            return says, not says

        tried(self.tree)
        return found


def git_files(path, shown, git_dir):
    """(path as find writes it, kind, what it holds: FindLine.reached) of the .git below a starting point: the folders
    from the point down to the .git, the .git, and everything in it now."""
    parts = os.path.relpath(git_dir, path).split(os.sep)
    for at in range(len(parts)):
        yield os.path.join(shown, *parts[:at]), 'd', 'the .git'
    top = os.path.join(shown, *parts)
    yield top, 'd' if os.path.isdir(git_dir) else 'f', 'something' if os.path.isdir(git_dir) else ''
    for folder, folders, files in os.walk(git_dir):
        below = os.path.join(top, os.path.relpath(folder, git_dir)) if folder != git_dir else top
        for name in [*folders, *files]:
            full = os.path.join(folder, name)
            kind = 'l' if os.path.islink(full) else 'd' if name in folders else 'f'
            yield os.path.join(below, name), kind, 'something' if kind == 'd' and os.listdir(full) else ''


def find_does(entry, place):
    """What a find does to the .git of the place: WIPES, CHANGES, HANDS, or '' when no action of it reaches the .git, a
    file in it or a folder that holds it. From a point inside the .git, every action reaches it; from the place or
    above, the expression is tried on what the .git holds now (FindLine), so a name that only looks harmless (hooks,
    config, *.*) is told. With no starting point, find starts at its folder."""
    argv, folder = entry['argv'], entry['folder']
    if os.path.basename(argv[0]) != 'find' or folder is None:
        return ''
    words = list(argv[1:])
    while words and FIND_OPTIONS.fullmatch(words[0]):
        words.pop(0)
    at = next((i for i, word in enumerate(words) if word.startswith('-') or word in FIND_SIGNS), len(words))
    git_dir, line = os.path.join(place, '.git'), FindLine(words[at:])
    if not line.acts:
        return ''
    for start in words[:at] or ['.']:
        shown = re.sub(r'^\$(PWD\b|\{PWD\})', lambda _: folder, start)
        path = os.path.realpath(os.path.join(folder, shown))
        if common.inside(path.casefold(), git_dir.casefold()):
            return line.acts[0]
        if common.inside(git_dir, path):
            for file in git_files(path, shown, git_dir):
                for does in line.reached(*file):
                    return does
    return ''


def takes_git(entry, place, guard):
    """What a command does to the .git of the place along with the whole place, or to that .git alone: WIPES, CHANGES,
    HANDS (a find), or '' when it leaves it be."""
    argv, folder = entry['argv'], entry['folder']
    name, args = os.path.basename(argv[0]), argv[1:]
    if name == 'find':
        return find_does(entry, place)
    if name in MODES:
        does = CHANGES if any(RECURSIVE.fullmatch(word) for word in args) else ''
    else:
        does = WIPES if name in guard.WHOLE_CLONE else ''
    whole = any(os.path.realpath(os.path.join(folder, word)) == place for word in guard.plain_words(args))
    return does if whole else WIPES if guard.removes_git(entry, place) else ''


class _Judge:
    """One judgement: the guard's module, the work branch paths, the session and the git flow, the place the line
    starts in once it is accepted, the home folder given, and the branches already typed by the git flow."""

    def __init__(self, guard, paths, session, git_flow, home=None):
        """Keeps what the judgement works on (home: the folder ~ names, None when unknown)."""
        self.guard, self.paths, self.session, self.git_flow, self.home = guard, paths, session, git_flow, home
        self.place = self.branch = self.containers = None
        self.permanents = {}

    def permanent(self, branch):
        """Whether the branch is permanent, asked to the git flow once per branch."""
        if branch not in self.permanents:
            self.permanents[branch] = is_permanent(branch, self.git_flow)
        return self.permanents[branch]

    def own_line(self, own):
        """The line that says where the session's own branch is (own: its path, or None)."""
        found = read_or_none(own) if own else None
        if not found:
            return 'This session has no work branch path among those given. ' + MUST_NOT
        return f'This session works on {shown_branch(found)} at {own}. ' + MUST_NOT

    def check_place(self, cwd):
        """Accepts the work branch path holding cwd as the place of the line: returns (None, warnings) and sets place
        and branch, or (the first line of a refusal, ()) for the wrong place."""
        place = owner_of(cwd, self.paths)
        if place is None:
            return f'denied: {cwd} is in no work branch path.', ()
        try:
            found = record.read(place)
        except common.Refused as exc:
            return f'denied: {place} is no work branch path ({exc}).', ()
        branch = shown_branch(found)
        if found['branch'] is not None and self.permanent(branch):
            return f'denied: {place} is on {branch}, a permanent branch.', ()
        warnings = ()
        if self.session:
            if found.get('session') is None:
                warnings = (f'{place} (on {branch}) records no session: its owner is not checked',)
            elif found['session'] != self.session:
                return f'denied: {place} is on {branch}, the work branch of another session.', ()
        self.place, self.branch = place, branch
        return None, warnings

    def leaves(self, path):
        """The refusal of a path outside the place: names the work branch path holding it and its branch, or says it
        is outside; None when the path is in the place."""
        if common.inside(path, self.place):
            return None
        owner = owner_of(path, self.paths)
        found = read_or_none(owner) if owner else None
        if found:
            if found['branch'] is None:
                kind = 'another path'
            else:
                kind = 'a permanent branch' if self.permanent(found['branch']) else 'another work branch'
            where = f'{path} is in {owner}, on {shown_branch(found)}, {kind}'
        else:
            where = f'{path} is outside the work branch path {self.place} ({self.branch})'
        return DENY, f'denied: {where}.\nThis session works on {self.branch} at {self.place}. {MUST_NOT}'

    def outside(self, word, folder):
        """The path, links resolved, that a word read as one path names outside the place (the word, or its value
        after =); None when it names none or cannot be read as a path (a variable, code, a wildcard, a URL)."""
        guard = self.guard
        if any(mark in word for mark in NOT_A_PATH) or guard.TOKEN_SEPARATORS.search(word):
            return None
        candidates = [] if word.startswith('-') else [word]
        if '=' in word:
            candidates.append(word.partition('=')[2])
        for candidate in candidates:
            if not candidate or guard.URL.match(candidate) or any(char in candidate for char in WILDCARDS):
                continue
            candidate = self.expand_home(candidate)
            if candidate is None:
                continue
            path = os.path.realpath(os.path.join(folder, candidate))
            if not common.inside(path, self.place):
                return path
        return None

    def expand_home(self, text):
        """The text with a leading ~ or ~/ read as the home folder given; None when it starts with ~ and no home was
        given, or names another user's home (~name): what it names cannot be told."""
        if not text.startswith('~'):
            return text
        if self.home and (text == '~' or text.startswith('~/')):
            return self.home + text[1:]
        return None

    def word(self, word, folder):
        """The verdict of one word or redirection target: None when every path it may name stays in the place, a
        DENY when it names one outside, an ASK when it cannot tell. The null device is no place (its value after = in
        an option or an assignment too)."""
        if NULL_DEVICE in (word, word.partition('=')[2]):
            return None
        try:
            if self.guard.word_stays(word, folder, self.place, self.home):
                return None
            path = self.outside(word, folder)
        except (OSError, ValueError):
            path = None  # a path the system cannot resolve (a NUL byte, a name too long)
        if path:
            return self.leaves(path)
        return ASK, f'where {word!r} leads cannot be told, or it is a local secret file or the .git of the path'

    def docker(self, entry):
        """The judge of containers of the line, for a docker command; None for any other."""
        judge = self.containers or containers.Judge(self.guard, self.place, self.home)
        if not judge.reads(entry):
            return None
        self.containers = judge
        return judge

    def entry(self, entry):
        """The verdict of one command of the line (a walk entry of the guard): None when it stays in the place, else
        (DENY or ASK, reason). A wrong folder or path wins over what asks."""
        guard = self.guard
        if 'reason' in entry:
            return ASK, entry['reason']
        if entry.get('bare') and not entry['redirects']:
            return None  # an assignment alone is no command
        docker = self.docker(entry)
        if entry['remote'] and not docker:
            return ASK, f'{os.path.basename(entry["argv"][0])} runs on another machine, container or user'
        argv, folder = entry['argv'], entry['folder']
        name, args = os.path.basename(argv[0]), argv[1:]
        if folder is None:
            return ASK, f'the folder {name} runs in cannot be told'
        found = self.leaves(os.path.realpath(folder))
        if found:
            return found
        unclear = entry['wrappers'] & guard.UNCLEAR_WRAPPERS
        if unclear:
            return ASK, f'{sorted(unclear)[0]} runs it as another user, under a lock or on arguments the line hides'
        values = list(entry['env'].values())
        if name in ('cd', 'pushd', 'popd'):
            target = None if name == 'popd' else guard.first_operand(args)
            if target not in (None, '-'):
                moved = None if '$' in target else guard.resolve_folder(folder, target, entry['vars'], self.home)
                if moved is None:
                    return ASK, f'where {name} {target} leads cannot be told'
                found = self.leaves(os.path.realpath(moved))
                if found:
                    return found
        elif docker:
            why = docker.entry(entry)
            if why:
                return ASK, why
        else:
            if guard.reaches_out(argv) and not reads_config(argv):
                return ASK, f'{name} reaches a remote system or acts outside the work branch path by what it is'
            does = takes_git(entry, self.place, guard)
            if does:
                return ASK, f'{name} {does} the .git of {self.place}, with its hooks'
            values += argv
        verdicts = []
        for operator, target in entry['redirects']:
            if target in guard.SAFE_TARGETS or (operator.endswith('&') and (target.isdigit() or target == '-')):
                continue
            verdicts.append(self.word(target, folder))
        verdicts += [self.word(word, folder) for word in values]
        return worst(verdicts)


def worst(verdicts):
    """The verdict that wins among (outcome, reason) pairs and Nones: the first DENY, else the first ASK, else None."""
    found = [item for item in verdicts if item]
    return next((item for item in found if item[0] == DENY), found[0] if found else None)


def judge(command_line, cwd, own_path, branch_paths, session, git_flow, guard_bash, home=None):
    """Judges a command line run from cwd: a Verdict RUN, DENY or ASK (module docstring). own_path: the session's own
    work branch path, named by a refusal of the place (None: the first path of the list whose record names the
    session). branch_paths: the work branch paths known (own_path counts among them). session: the session id
    (None or empty: a terminal, whose owner is not checked). git_flow and guard_bash: the git flow program and the
    command-line parser, each a path or an argv. home: the folder a word starting with ~ names (None: such a
    word asks)."""
    guard = load_guard(guard_bash)
    paths = [os.path.realpath(path) for path in list(branch_paths) + ([own_path] if own_path else [])]
    paths = list(dict.fromkeys(paths))
    real = os.path.realpath(cwd)
    judgement = _Judge(guard, paths, session, git_flow, home)
    refused, warnings = judgement.check_place(real)
    if refused:
        own = os.path.realpath(own_path) if own_path else own_path_of(session, paths)
        return Verdict(DENY, refused + '\n' + judgement.own_line(own))
    keep = {'warnings': warnings, 'place': judgement.place, 'branch': judgement.branch}
    # The home folder goes to the parser too, so it never takes the HOME of the environment (None: unknown).
    shared = {'written': {}, 'texts': guard.MAX_TEXTS, 'home': home}
    try:
        entries = list(guard.walk(command_line, real, shared=shared))
    except ValueError:
        return Verdict(ASK, 'the line cannot be read in full', **keep)
    verdicts = []
    for entry in entries:
        try:
            verdicts.append(judgement.entry(entry))
        except (OSError, ValueError, RecursionError):
            verdicts.append((ASK, 'a path of the line cannot be resolved'))
    if shared.get('unread'):
        verdicts.append((ASK, 'a nested command of the line cannot be read'))
    if shared.get('loose'):
        verdicts.append((ASK, 'a redirection of the line carries no command'))
    found = worst(verdicts)
    if found:
        return Verdict(found[0], found[1], **keep)
    return Verdict(RUN, containers=judgement.containers and judgement.containers.plan, **keep)
