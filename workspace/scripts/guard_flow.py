"""The flow guard of a Claude Code session: what keeps the session inside the git flow developer -> qa -> main
(scripts/git-flow.py), read by three callers.

- scripts/guard-bash.py (PreToolUse, Bash) imports it: a line that names the variable reserved to the checks of the
  flow, in any spelling the line shows, is refused unless every command of the line only reads (names_release); git
  commit, push, merge and pull that skip the hooks (--no-verify, -n on commit) are refused anywhere (skips_hooks); in
  a clone of tmp/work/, a git command that would move a permanent branch or a tag is refused (verdict).
- scripts/facade/git, first on the PATH of the session only (scripts/setup-claude.sh), runs `facade`: inside a
  session it refuses at run time, in a clone of tmp/work/, the same moves the guard reads on the line, what a script
  or an interpreter builds included; anywhere else, outside a session, or released by the person, it is a pure
  pass-through.
- scripts/guard-write.sh (PreToolUse, Write|Edit|NotebookEdit) runs `write`: content that names that variable, or an
  edit that completes its name in the file, is refused (a file a later command reads: an env file, a profile, a
  script).

A move of a permanent branch (developer, qa, main, master) in a clone: a commit, merge, cherry-pick, revert, am, pull,
rebase, reset to another commit or filter-branch while on it; git branch creating, forcing, renaming or copying it;
checkout, switch or worktree add with -b, -B, -c, -C or --orphan of it; update-ref of refs/heads/<it> (or HEAD on it);
a fetch into it; a push to it (named, HEAD on it, no refspec on it, --all, --branches, --mirror, a wildcard). A tag:
git tag creating or moving one, update-ref of refs/tags/*, a push of a tag (named, refs/tags/, --tags,
--follow-tags, a deletion). Deleting a local branch or tag of a clone is not refused: the clone is disposable, open
clears its tags, and the remote keeps the published ones. update-ref --stdin is refused (its refs are not on the
line); a hooks folder set in a clone (git config core.hooksPath; -c core.hooksPath on a hooked command, by the
facade) is refused. An alias of the repository is followed (a shell alias, !..., runs git again, through the facade).
The reasons come from git-flow.py check-ref and never name the variable or suggest a way around the locks.

Usage: python3 -I -B scripts/guard_flow.py facade <real-git> [<git arguments>...]
       python3 -I -B scripts/guard_flow.py write          (the hook JSON of Write, Edit or NotebookEdit on stdin)
       python3 -I -B scripts/guard_flow.py --help
facade: exit 0, the command may run; 1, refused, one line on stderr ("git: refused: <why>"); 2, usage error.
write: prints the hook decision JSON (deny), or nothing; exit 0; 2 on input it cannot read (the wrapper asks).
Example: python3 -I -B scripts/guard_flow.py facade /usr/bin/git -C tmp/work/2026-12-05-login/billing-api push \\
             origin HEAD:main
"""

import contextlib
import importlib.util
import io
import json
import os
import re
import shlex
import subprocess
import sys
from types import SimpleNamespace

HERE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.dirname(HERE)
EXIT_OK, EXIT_REFUSED, EXIT_USAGE = 0, 1, 2
GIT_TIMEOUT = 30
MAX_FILE_BYTES = 4 * 1024 * 1024
MAX_ALIASES = 5
ZERO = '0' * 40
SOME = 'f' * 40
OTHER = 'e' * 40

# The variable of the person's release of the flow locks, in any spelling the text shows: the letters of its name,
# whatever case, quotes, escapes, spaces or concatenation stand between its words.
RELEASE_TEXT = re.compile(r'git_*gate_*override', re.I)
NOT_A_NAME = re.compile(r'[^A-Za-z0-9_]')
LINE_REASON = (
    'Refused: this line sets, passes on or writes a variable reserved to the checks of the git flow, which a session '
    'never touches. Permanent branches and tags move only through /merge, /promote and /bugfix '
    '(python3 -I scripts/git-flow.py table); work on the branch of your clone.'
)
WRITE_REASON = (
    'Refused: this content names a variable reserved to the checks of the git flow, which a session never sets, '
    'passes on or writes into a file. Permanent branches and tags move only through /merge, /promote and /bugfix '
    '(python3 -I scripts/git-flow.py table).'
)
HOOKS_REASON = (
    'this git runs without the hooks of the clone (a hooks folder set on the command line or in the environment), '
    'which hold the commit lock of the git flow and the scans before each push; run it without that setting'
)
CONFIG_HOOKS_REASON = (
    'core.hooksPath would take the hooks of the clone away, which hold the commit lock of the git flow and the scans '
    'before each push; keep the hooks open wrote'
)

# git commit options that take the next word as their value, and those whose value is glued to them.
COMMIT_VALUE_OPTIONS = {
    '-m', '--message', '-F', '--file', '-C', '--reuse-message', '-c', '--reedit-message', '--fixup', '--squash',
    '--author', '--date', '-t', '--template', '--cleanup', '--pathspec-from-file', '--trailer',
}  # fmt: skip
COMMIT_ATTACHED_OPTIONS = {'-u', '-S'}
# git global options that take the next word as their value.
GLOBAL_VALUES = {'-C', '-c', '--git-dir', '--work-tree', '--namespace', '--super-prefix', '--config-env'}
# Subcommands that never move a branch or a tag (or are judged elsewhere: clone and init land in no clone).
NEVER_MOVES = {
    'status', 'log', 'diff', 'show', 'rev-parse', 'ls-files', 'ls-tree', 'ls-remote', 'cat-file', 'describe', 'blame',
    'annotate', 'grep', 'shortlog', 'for-each-ref', 'merge-base', 'rev-list', 'name-rev', 'show-ref', 'show-branch',
    'whatchanged', 'diff-tree', 'diff-files', 'diff-index', 'count-objects', 'check-ignore', 'check-attr', 'var',
    'help', 'version', 'fsck', 'verify-commit', 'verify-tag', 'cherry', 'range-diff', 'archive', 'add', 'rm', 'mv',
    'restore', 'stash', 'clean', 'apply', 'init', 'clone', 'hash-object', 'write-tree', 'commit-tree', 'mktree',
    'read-tree', 'checkout-index', 'update-index', 'notes', 'remote', 'submodule', 'gc', 'prune', 'repack', 'reflog',
    'maintenance', 'format-patch', 'bundle', 'mailinfo', 'interpret-trailers', 'merge-tree', 'merge-file',
    'symbolic-ref', 'sparse-checkout', 'bisect', 'credential', 'check-ref-format', 'column', 'config-get',
}  # fmt: skip
# The subcommands whose hooks hold the flow (pre-commit, pre-push) or its scans.
HOOKED = {'commit', 'push', 'merge', 'pull', 'rebase', 'cherry-pick', 'revert', 'am'}
# Subcommands that move the branch HEAD is on, and the options that only stop or show what they started.
HEAD_MOVERS = {'commit', 'merge', 'cherry-pick', 'revert', 'am', 'pull'}
STOPPERS = {'--abort', '--quit', '--show-current-patch', '--edit-todo'}
PUSH_VALUES = {'-o', '--push-option', '--repo', '--receive-pack', '--exec'}
PUSH_EVERYTHING = {'--all', '--branches', '--mirror', '--tags', '--follow-tags', '--prune'}
FETCH_VALUES = {
    '--depth', '--deepen', '--shallow-since', '--shallow-exclude', '-j', '--jobs', '--upload-pack', '-o',
    '--server-option', '--negotiation-tip', '--refmap', '--recurse-submodules-default',
}  # fmt: skip
BRANCH_VALUES = {
    '-u', '--set-upstream-to', '--sort', '--format', '--contains', '--no-contains', '--points-at', '--merged',
    '--no-merged',
}  # fmt: skip
BRANCH_LISTS = {'-l', '--list', '-a', '--all', '-r', '--remotes', '-v', '-vv', '--verbose', '--show-current'}
TAG_VALUES = BRANCH_VALUES - {'-u', '--set-upstream-to'} | {
    '-m', '--message', '-F', '--file', '-u', '--local-user', '--cleanup', '--trailer',
}  # fmt: skip
REBASE_VALUES = {'--onto', '-s', '--strategy', '-X', '--strategy-option', '-x', '--exec'}
NEW_BRANCH = {'-b', '-B', '-c', '-C', '--orphan'}
CONFIG_READS = {'--get', '--get-all', '--get-regexp', '-l', '--list', '--get-urlmatch', '--get-color'}


# --- The release (BR-7) -------------------------------------------------------------------------------------------


def release_count(text):
    """The number of times a text names the variable of the release, in any spelling it shows."""
    return len(RELEASE_TEXT.findall(NOT_A_NAME.sub('', text)))


def names_release(text):
    """True when a text names the variable of the release, in any spelling it shows."""
    return release_count(text) > 0


# --- Options --------------------------------------------------------------------------------------------------------


def commit_options(args):
    """Returns (the option names of a git commit, its pathspecs), skipping the values of -m, -F and the like."""
    flags, paths, i = set(), [], 0
    while i < len(args):
        word = args[i]
        if word == '--':
            paths.extend(args[i + 1 :])
            break
        if word.startswith('--'):
            name, _, attached = word.partition('=')
            flags.add(name)
            i += 2 if name in COMMIT_VALUE_OPTIONS and not attached else 1
        elif word.startswith('-') and len(word) > 1:
            i += 1
            for position, letter in enumerate(word[1:], start=2):
                flags.add('-' + letter)
                if '-' + letter in COMMIT_ATTACHED_OPTIONS:
                    break
                if '-' + letter in COMMIT_VALUE_OPTIONS:
                    i += 0 if word[position:] else 1
                    break
        else:
            paths.append(word)
            i += 1
    return flags, paths


def options(args, values=frozenset(), keep=frozenset()):
    """Splits the arguments of a subcommand: returns (option names, each short group as its letters; the positional
    words; the value of each option of keep, by name). values: the options that take the next word as their value
    (a short one may glue it: -bname)."""
    flags, words, kept, i = set(), [], {}, 0
    while i < len(args):
        word = args[i]
        if word == '--':
            words.extend(args[i + 1 :])
            break
        if word.startswith('--'):
            name, eq, value = word.partition('=')
            flags.add(name)
            if name in values and not eq:
                value = args[i + 1] if i + 1 < len(args) else ''
                i += 1
            if name in keep:
                kept[name] = value
        elif word.startswith('-') and len(word) > 1:
            for position, letter in enumerate(word[1:], start=2):
                name = '-' + letter
                flags.add(name)
                if name in values:
                    value = word[position:]
                    if not value:
                        value = args[i + 1] if i + 1 < len(args) else ''
                        i += 1
                    if name in keep:
                        kept[name] = value
                    break
        else:
            words.append(word)
        i += 1
    return flags, words, kept


def skips_hooks(sub, args):
    """Returns why a git commit, push, merge or pull that skips the hooks is refused, or None: --no-verify (and any
    prefix git accepts for it on commit and push), -n on commit."""
    if sub in ('commit', 'push'):
        prefixed = any(len(a) >= 6 and '--no-verify'.startswith(a) for a in args)
        if sub == 'push' and prefixed:
            return (
                'git push --no-verify skips the secret scan the clone runs before each push. Run it without that flag'
            )
        if sub == 'commit' and (prefixed or '-n' in commit_options(args)[0]):
            return (
                'git commit --no-verify (or -n) skips the hooks of the clone, which hold the commit lock of the git '
                'flow. Run it without that flag'
            )
    if sub in ('merge', 'pull') and '--no-verify' in args:
        return f'git {sub} --no-verify skips the hooks of the clone. Run it without that flag'
    return None


# --- The flow table -------------------------------------------------------------------------------------------------


class Flow:
    """scripts/git-flow.py and its table, loaded once, on first use."""

    module = None
    table = None

    @classmethod
    def load(cls):
        """Loads git-flow.py next to this file and its table; raises its Refused when the table cannot be read."""
        if cls.table is None:
            spec = importlib.util.spec_from_file_location('git_flow', os.path.join(HERE, 'git-flow.py'))
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            cls.module, cls.table = module, module.load_flow()
        return cls.module, cls.table

    @classmethod
    def permanents(cls):
        """The permanent branches and the protected ones (developer, qa, main, master)."""
        return set(cls.load()[1].reserved)

    @classmethod
    def ref_reason(cls, ref, old, new):
        """Why git-flow.py check-ref refuses a move of a ref (all zeros: none), or None when it allows it."""
        module, table = cls.load()
        args = SimpleNamespace(ref=ref, old_sha=old, new_sha=new)
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                module.cmd_check_ref(table, args)
        except module.Refused as error:
            return str(error)
        return None


def branch_ref(name):
    """The full ref of a branch name, or the ref itself when it is one."""
    return name if name.startswith('refs/') else 'refs/heads/' + name


def moved_branch(name):
    """Why moving, creating or forcing a branch is refused when it is a permanent one, or None."""
    ref = branch_ref(name)
    if not ref.startswith('refs/heads/') or ref[len('refs/heads/') :] not in Flow.permanents():
        return None
    return Flow.ref_reason(ref, SOME, OTHER)


def made_tag(name, repo):
    """Why creating or moving a local tag is refused."""
    ref = name if name.startswith('refs/tags/') else 'refs/tags/' + name
    return Flow.ref_reason(ref, repo.tag_sha(ref[len('refs/tags/') :]) or ZERO, SOME)


# --- The repository a command works in ------------------------------------------------------------------------------


class GitReader:
    """Reads what the judge needs from one repository: base is the git command line that reaches it (git -C <dir>,
    or the real git with the global location options of the command); folder, where its relative paths start."""

    def __init__(self, base, folder, run=subprocess.run, head=None):
        """Keeps the command line, the folder, the runner and a branch the line already switched to (or None)."""
        self.base, self.folder, self.run, self.assumed = list(base), folder, run, head

    def read(self, *args):
        """Runs a read of the repository; returns its stripped stdout, '' when it fails."""
        try:
            done = self.run(
                [*self.base, *args], capture_output=True, text=True, check=False, timeout=GIT_TIMEOUT,
                stdin=subprocess.DEVNULL,
            )  # fmt: skip
        except (OSError, subprocess.SubprocessError):
            return ''
        return done.stdout.strip() if done.returncode == 0 else ''

    def head(self):
        """The branch HEAD is on ('' when detached or unknown); the branch the same line switched to first."""
        return self.assumed or self.read('symbolic-ref', '-q', '--short', 'HEAD')

    def tag_sha(self, name):
        """The sha of a local tag, '' when there is none."""
        return self.read('for-each-ref', '--format=%(objectname)', 'refs/tags/' + name)

    def knows_branch(self, name):
        """True when a local branch or a remote-tracking branch has that name."""
        return bool(self.read('for-each-ref', '--format=%(refname)', 'refs/heads/' + name, 'refs/remotes/*/' + name))

    def alias(self, name):
        """The expansion of an alias of the repository, '' when there is none."""
        return self.read('config', '--get', 'alias.' + name)

    def is_path(self, word):
        """True when a word names a path that exists, read from the folder of the command."""
        return self.folder is not None and os.path.exists(os.path.join(self.folder, word))

    def common_dir(self):
        """The real path of the repository's common git folder, '' when there is no repository."""
        found = self.read('rev-parse', '--path-format=absolute', '--git-common-dir')
        return os.path.realpath(found) if found else ''


def in_clone(path, root=ROOT):
    """True when a path lies in a clone of the work trail: <root>/tmp/work/<work>/<clone>."""
    work = os.path.join(os.path.realpath(root), 'tmp', 'work')
    return bool(path) and path.startswith(work + os.sep)


# --- The judges of a clone ------------------------------------------------------------------------------------------


def on_head(sub, args, repo):
    """A subcommand that moves the branch HEAD is on: refused when that branch is permanent."""
    if STOPPERS & set(args):
        return None
    head = repo.head()
    reason = moved_branch(head) if head else None
    return f'git {sub} on {head}: {reason}' if reason else None


def judge_rebase(args, repo):
    """git rebase [<upstream> [<branch>]]: the branch it rebases, else HEAD's."""
    if STOPPERS & set(args):
        return None
    words = options(args, REBASE_VALUES)[1]
    if len(words) >= 2 and moved_branch(words[1]):
        return f'git rebase of {words[1]}: {moved_branch(words[1])}'
    return on_head('rebase', args, repo)


def judge_reset(args, repo):
    """git reset to another commit moves the branch HEAD is on; paths and HEAD itself do not."""
    before = args[: args.index('--')] if '--' in args else args
    words = options(before)[1]
    if not words or words[0] == 'HEAD' or repo.is_path(words[0]):
        return None
    return on_head('reset', args, repo)


def judge_filter_branch(args, repo):
    """git filter-branch rewrites the refs it names, every one with --all, and HEAD's branch by default."""
    named = [word for word in args if moved_branch(word)]
    if named:
        return f'git filter-branch of {named[0]}: {moved_branch(named[0])}'
    if '--all' in args or '--branches' in args:
        return 'git filter-branch --all rewrites the permanent branches too; name the branch of the clone'
    return on_head('filter-branch', args, repo)


def judge_branch(args, repo):
    """git branch: creating, forcing, renaming or copying a permanent branch; deleting a local one passes."""
    flags, words, _ = options(args, BRANCH_VALUES)
    if not words or flags & BRANCH_LISTS or flags & {'-d', '-D', '--delete'}:
        return None
    if flags & {'-u', '--set-upstream-to', '--unset-upstream', '--edit-description'}:
        return None
    moving = flags & {'-m', '-M', '-c', '-C', '--move', '--copy'}
    for word in words if moving else words[:1]:
        reason = moved_branch(word)
        if reason:
            return f'git branch {word}: {reason}'
    return None


def judge_new_branch(sub, args):
    """git checkout, switch and worktree add with -b, -B, -c, -C or --orphan of a permanent branch."""
    _, _, kept = options(args, NEW_BRANCH | {'--conflict', '--pathspec-from-file'}, NEW_BRANCH)
    for name in kept.values():
        reason = moved_branch(name)
        if reason:
            return f'git {sub} {name}: {reason}'
    return None


def judge_tag(args, repo):
    """git tag creating or moving a tag; listing, verifying and deleting a local tag pass."""
    flags, words, _ = options(args, TAG_VALUES)
    if not words or flags & {'-l', '--list', '-d', '--delete', '-v', '--verify'}:
        return None
    return made_tag(words[0], repo)


def judge_update_ref(args, repo):
    """git update-ref of a permanent branch (HEAD on one) or of a tag; a deletion passes; --stdin is refused."""
    flags, words, _ = options(args, {'-m'})
    if '--stdin' in flags:
        return 'git update-ref --stdin moves refs this check cannot read; name one ref per command'
    if not words or flags & {'-d', '--delete'}:
        return None
    ref = words[0]
    if ref == 'HEAD':
        if '--no-deref' in flags:
            return None
        ref = repo.head()
        if not ref:
            return None
    if ref.startswith('refs/tags/'):
        return made_tag(ref, repo)
    reason = moved_branch(ref)
    return f'git update-ref {words[0]}: {reason}' if reason else None


def push_target(spec, repo, deleting):
    """The (full destination ref, deleting) of one refspec of a push."""
    spec = spec.lstrip('+')
    if deleting:
        source, target = '', spec
    elif ':' in spec:
        source, target = spec.split(':', 1)
        target = target or source
    else:
        source = target = spec
    if target == 'HEAD':
        target = repo.head() or 'HEAD'
    deleting = deleting or not source
    if target.startswith('refs/'):
        return target, deleting
    if target in Flow.permanents():
        return 'refs/heads/' + target, deleting
    # A tag by its source, by a local tag of that name, or a deletion of a name no branch of the clone knows (the
    # remote's tag of that name is what goes).
    if source.startswith('refs/tags/') or repo.tag_sha(target) or (deleting and not repo.knows_branch(target)):
        return 'refs/tags/' + target, deleting
    return 'refs/heads/' + target, deleting


def target_reason(ref, deleting, verb):
    """Why a push or a fetch into a ref is refused: a permanent branch, a tag or a wildcard over them."""
    if '*' in ref:
        if ref.startswith(('refs/heads/', 'refs/tags/')) or ref == 'refs/*':
            return (
                f'a refspec with a wildcard ({ref}) may {verb} permanent branches or tags; name the branch of the clone'
            )
        return None
    if ref.startswith('refs/tags/'):
        return Flow.ref_reason(ref, SOME, ZERO) if deleting else Flow.ref_reason(ref, ZERO, SOME)
    return moved_branch(ref)


def judge_push(args, repo):
    """git push to a permanent branch or of a tag, named or implied."""
    flags, words, _ = options(args, PUSH_VALUES)
    everything = sorted(flags & PUSH_EVERYTHING)
    if everything:
        return (
            f'git push {everything[0]} sends permanent branches or tags; the clone pushes only its own branch '
            '(its hooks push it after each commit, or bash scripts/aiwp-cmds.sh push)'
        )
    deleting = bool(flags & {'-d', '--delete'})
    specs = words[1:] or ([] if deleting else ['HEAD'])
    for spec in specs:
        ref, gone = push_target(spec, repo, deleting)
        reason = target_reason(ref, gone, 'send')
        if reason:
            return f'git push to {ref}: {reason}'
    return None


def judge_fetch(args, repo):
    """git fetch into a permanent branch (a refspec <src>:<it>); into tags it only mirrors the remote."""
    words = options(args, FETCH_VALUES)[1]
    for spec in words[1:]:
        if ':' not in spec:
            continue
        target = spec.lstrip('+').split(':', 1)[1]
        if not target or target.startswith('refs/tags/'):
            continue
        reason = target_reason(branch_ref(target), False, 'write')
        if reason:
            return f'git fetch into {target}: {reason}'
    return None


def judge_config(args, repo):
    """git config that sets or unsets the hooks folder of the clone."""
    flags, words, _ = options(args, {'--file', '-f', '--blob', '--type', '--default', '--comment', '--value'})
    if flags & CONFIG_READS or words[:1] in (['get'], ['list']):
        return None
    if any(word.lower() == 'core.hookspath' for word in words):
        return CONFIG_HOOKS_REASON
    return None


def judge_worktree(args, repo):
    """git worktree add with a new permanent branch."""
    return judge_new_branch('worktree add', args[1:]) if args[:1] == ['add'] else None


JUDGES = {
    'branch': judge_branch,
    'checkout': lambda args, repo: judge_new_branch('checkout', args),
    'switch': lambda args, repo: judge_new_branch('switch', args),
    'worktree': judge_worktree,
    'tag': judge_tag,
    'update-ref': judge_update_ref,
    'push': judge_push,
    'fetch': judge_fetch,
    'reset': judge_reset,
    'rebase': judge_rebase,
    'filter-branch': judge_filter_branch,
    'config': judge_config,
}


def verdict(sub, args, repo, depth=0):
    """Returns why a git command in a clone is refused (it would move a permanent branch or a tag, or skip the hooks),
    or None. An alias of the repository is followed; a shell alias (!...) is left to the facade, which sees its git."""
    if '--help' in args:
        return None
    reason = skips_hooks(sub, args)
    if reason:
        return reason
    if sub in JUDGES:
        return JUDGES[sub](args, repo)
    if sub in HEAD_MOVERS:
        return on_head(sub, args, repo)
    if not sub or sub in NEVER_MOVES or depth >= MAX_ALIASES:
        return None
    expansion = repo.alias(sub)
    if not expansion or expansion.startswith('!'):
        return None
    try:
        words = shlex.split(expansion)
    except ValueError:
        return f'the alias {sub} cannot be read; run the git command it stands for'
    return verdict(words[0], words[1:] + list(args), repo, depth + 1) if words else None


def switched_to(sub, args):
    """The permanent branch a git checkout or switch on the line moves HEAD to, or None: later git commands of the
    same line are judged on it."""
    if sub not in ('checkout', 'switch') or '--' in args:
        return None
    flags, words, _ = options(args, NEW_BRANCH | {'--conflict', '--pathspec-from-file'})
    if flags & NEW_BRANCH:
        return None
    return words[0] if words and words[0] in Flow.permanents() else None


# --- The facade -----------------------------------------------------------------------------------------------------


def split_global(args):
    """Splits a git command line after git: returns (the location options, -C, --git-dir and --work-tree, to repeat
    for the reads; the keys of the configuration it sets, -c and --config-env; the subcommand; its arguments)."""
    location, keys, i = [], [], 0
    while i < len(args):
        word = args[i]
        name, eq, value = word.partition('=')
        if name in ('--git-dir', '--work-tree') and eq:
            location.append(word)
        elif word in GLOBAL_VALUES:
            value = args[i + 1] if i + 1 < len(args) else ''
            if word in ('-C', '--git-dir', '--work-tree'):
                location += [word, value]
            elif word in ('-c', '--config-env'):
                keys.append(value.partition('=')[0].lower())
            i += 1
        elif name == '--config-env' and eq:
            keys.append(value.partition('=')[0].lower())
        elif word.startswith('-c') and len(word) > 2:
            keys.append(word[2:].partition('=')[0].lower())
        elif not word.startswith('-'):
            break
        i += 1
    return location, keys, (args[i] if i < len(args) else ''), args[i + 1 :]


def environment_keys(env):
    """The configuration keys the environment sets for git (GIT_CONFIG_PARAMETERS, GIT_CONFIG_KEY_<n>)."""
    keys = [value.lower() for name, value in env.items() if name.startswith('GIT_CONFIG_KEY_')]
    keys += [found.lower() for found in re.findall(r"'([^']+)'=", env.get('GIT_CONFIG_PARAMETERS', ''))]
    return keys


def facade_folder(location, cwd):
    """The folder the command runs in: the current folder, then each -C."""
    folder = cwd
    for index in range(0, len(location) - 1, 2):
        if location[index] == '-C':
            folder = os.path.join(folder, location[index + 1])
    return folder


def facade_verdict(real, args, env, cwd, run=subprocess.run, root=ROOT):
    """Returns why the facade refuses a git command of a session, or None. Only a clone of the work trail is judged:
    projects/, the custom layer and the core are where the flow's own scripts move the permanent branches, and the
    guard already refuses a session's git that writes there."""
    location, keys, sub, rest = split_global(args)
    if not sub or '--help' in rest:
        return None
    hooks_off = sub in HOOKED and 'core.hookspath' in keys + environment_keys(env)
    if sub in NEVER_MOVES and not hooks_off:
        return None
    repo = GitReader([real, *location], facade_folder(location, cwd), run)
    if not in_clone(repo.common_dir(), root):
        return None
    if hooks_off:
        return HOOKS_REASON
    return verdict(sub, rest, repo)


def cmd_facade(argv):
    """Judges one git command for scripts/facade/git; returns the exit code."""
    if not argv:
        print('error: facade needs the real git and its arguments', file=sys.stderr)
        return EXIT_USAGE
    reason = facade_verdict(argv[0], argv[1:], dict(os.environ), os.getcwd())
    if reason:
        print(f'git: refused: {reason}', file=sys.stderr)
        return EXIT_REFUSED
    return EXIT_OK


# --- The write hook -------------------------------------------------------------------------------------------------

# The fields of Write, Edit, MultiEdit and NotebookEdit that hold the text written; the rest (paths, old text) is not.
WRITTEN_FIELDS = {'content', 'new_string', 'new_source', 'edits'}


def written_texts(value):
    """Yields the strings of a tool input field, nested lists and objects included."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, list):
        for item in value:
            yield from written_texts(item)
    elif isinstance(value, dict):
        for key, item in value.items():
            if key in WRITTEN_FIELDS:
                yield from written_texts(item)


def edited_text(path, edits):
    """The (text before, text after) of a file the edits change, or None when it cannot be read."""
    try:
        if os.path.getsize(path) > MAX_FILE_BYTES:
            return None
        with open(path, encoding='utf-8', errors='replace') as handle:
            before = handle.read()
    except OSError:
        return None
    after = before
    for edit in edits:
        old, new = edit.get('old_string'), edit.get('new_string')
        if isinstance(old, str) and isinstance(new, str) and old:
            after = after.replace(old, new) if edit.get('replace_all') else after.replace(old, new, 1)
    return before, after


def write_verdict(data):
    """Returns the reason to refuse a Write, Edit, MultiEdit or NotebookEdit, or None: the text written names the
    variable of the release, or the edit completes its name in the file."""
    tool_input = data.get('tool_input')
    if not isinstance(tool_input, dict):
        raise TypeError('tool_input is not an object')
    if any(names_release(text) for key in WRITTEN_FIELDS & set(tool_input) for text in written_texts(tool_input[key])):
        return WRITE_REASON
    edits = tool_input.get('edits') if isinstance(tool_input.get('edits'), list) else [tool_input]
    path = tool_input.get('file_path')
    if isinstance(path, str) and any(isinstance(edit, dict) and 'old_string' in edit for edit in edits):
        found = edited_text(path, [edit for edit in edits if isinstance(edit, dict)])
        if found and release_count(found[1]) > release_count(found[0]):
            return WRITE_REASON
    return None


def cmd_write():
    """Reads the hook JSON on stdin and prints the deny decision, or nothing; returns the exit code."""
    data = json.loads(sys.stdin.buffer.read().decode('utf-8'))
    if not isinstance(data, dict):
        raise TypeError('the hook input is not an object')
    reason = write_verdict(data)
    if reason:
        output = {'hookEventName': 'PreToolUse', 'permissionDecision': 'deny', 'permissionDecisionReason': reason}
        print(json.dumps({'hookSpecificOutput': output}))
    return EXIT_OK


def main(argv=None):
    """Runs one command; returns the exit code. Any failure exits 2 with the exception type, so a wrapper asks (the
    write hook) or refuses (the facade)."""
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] in ('--help', '-h'):
        print(__doc__, file=sys.stdout if argv else sys.stderr)
        return EXIT_OK if argv else EXIT_USAGE
    try:
        if argv[0] == 'facade':
            return cmd_facade(argv[1:])
        if argv[0] == 'write' and len(argv) == 1:
            return cmd_write()
    except Exception as exc:  # noqa: BLE001 - every failure must reach the caller, whatever its type
        print(f'error: {type(exc).__name__}', file=sys.stderr)
        return EXIT_USAGE
    print(f'error: unknown command: {" ".join(argv[:2])}', file=sys.stderr)
    return EXIT_USAGE


if __name__ == '__main__':
    sys.exit(main())
