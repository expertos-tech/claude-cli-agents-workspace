"""The flow guard of a Claude Code session: what keeps the session inside the git flow developer -> qa -> main
(scripts/git-flow.py), read by three callers.

- scripts/guard-bash.py (PreToolUse, Bash) imports it: git commit, push, merge and pull that skip the hooks
  (--no-verify, -n on commit), a command that could run a hooked one whose hooks folder comes from its own line
  (takes_hooks), and a git config that sets what runs as the hooks in the configuration of every repository (--global,
  --system, or --file of those files), are refused anywhere (skips_hooks); in a clone of .work/clones/, a git command
  that would move a permanent branch or a tag, or that this module does not judge, is refused (verdict), and so is a git
  config write of the clone's record (line=True): branch.<branch>.<key> for each key of the record of a work branch
  (RECORD_KEYS; never the upstream, branch.<branch>.remote and .merge), release.<key> of a release path, the older
  aiwp.*, and the removal or renaming of a section that holds them.
- scripts/facade/git, first on the PATH of the session only (scripts/setup-claude.sh), runs `facade`: for a command
  from a session (CLAUDECODE set, or Claude Code among the processes above it, or that test cannot tell: git-flow.py
  session) it refuses at run time, in a clone of .work/clones/ and in a repository of projects/, the same moves the
  guard reads on the line, what a script or an interpreter builds included. In projects/ the flow's own scripts pass,
  told by the process tree (flow_owned): a git run by scripts/aiwp-gate.sh of this workspace (the bash process that
  runs the script file itself, with no code put into it by its environment, or a subshell of it, is the parent of the
  git, or of the timeout that runs it); and a git run for the command scripts/aiwp-cmds.sh of this workspace running a
  step of the flow (command_owned: promote, prove, bugfix, qa; every process between it and the git runs a file of
  the core, scripts/ or its components, scripts/components/). A command the flow runs for the session (a --test, a
  lockfile command) runs below a shell or a plan file of its own and is not theirs. Anywhere else, or outside a
  session, the facade is a pure pass-through. Nothing releases it inside a session, a ! command the person types
  included: an exceptional operation runs from a terminal outside Claude Code.
- scripts/guard-write.sh (PreToolUse, Write|Edit|NotebookEdit) runs `write`: a path inside a .git folder (the hooks,
  the configuration, the refs of a repository) is refused, and so is one inside .work/cache/ (the bytecode the hooks
  run, scripts/run-cached.py).

A move of a permanent branch (developer, qa, main, master) in a clone: a commit, merge, cherry-pick, revert, am, pull,
rebase, reset to another commit or filter-branch while on it; git branch creating, forcing, renaming or copying it;
checkout, switch or worktree add with -b, -B, -c, -C or --orphan of it; update-ref of refs/heads/<it> (or HEAD on it); a
fetch into it; a push to it (named, HEAD on it, no refspec on it, --all, --branches, --mirror, a wildcard). A tag: git
tag creating or moving one, update-ref of refs/tags/*, a push of a tag (named, refs/tags/, --tags, --follow-tags, a
deletion). Deleting a local branch or tag of a clone is not refused: the clone is disposable, open clears its tags, and
the remote keeps the published ones. update-ref --stdin is refused (its refs are not on the line); a hooks folder set in
a clone (git config core.hooksPath, hook.*, include.* or includeIf.*, git config --edit; -c core.hooksPath on a hooked
command, by the facade) is refused. Anywhere, in a session, the facade also refuses what would take the hooks away from
the clones from outside them: a git config of core.hooksPath, hook.*, include.* or includeIf.* (or --edit) in the global
or system configuration, and a hooked command (commit, push, merge, pull, rebase, cherry-pick, revert, am), or an
alias that leads to one, a shell alias, an alias it cannot read or a subcommand it does not know, whose
core.hooksPath comes from -c, --config-env, GIT_CONFIG_KEY_<n>, GIT_CONFIG_PARAMETERS, a file the line includes (or an
include it cannot read), or the file GIT_CONFIG_GLOBAL or GIT_CONFIG_SYSTEM names. Default deny: a subcommand this
module does not know to leave every branch and tag alone is refused in a clone (send-pack, http-push, receive-pack,
fast-import, for-each-repo, subtree, the remote-* helpers, and any other), as is a shell alias (!...), whose commands it
cannot read, and an alias whose value cannot be read. An alias is followed, the one the command line defines (-c
alias.<name>, --config-env, GIT_CONFIG_KEY_<n>, GIT_CONFIG_PARAMETERS, or a file it includes) winning over the
repository's of that name, as in git, on the line and in the facade. The reasons come from git-flow.py check-ref and
never suggest a way around the locks.

Usage: python3 -I -B scripts/guard_flow.py facade <real-git> [<git arguments>...]
       python3 -I -B scripts/guard_flow.py write          (the hook JSON of Write, Edit or NotebookEdit on stdin)
       python3 -I -B scripts/guard_flow.py --help
facade: exit 0, the command may run; 1, refused, one line on stderr ("git: refused: <why>"); 2, usage error.
write: prints the hook decision JSON (deny), or nothing; exit 0; 2 on input it cannot read (the wrapper asks).
Example: python3 -I -B scripts/guard_flow.py facade /usr/bin/git -C .work/clones/2026-12-05-login/billing-api push \\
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
MAX_ALIASES = 5
ZERO = '0' * 40
SOME = 'f' * 40
OTHER = 'e' * 40

GLOBAL_HOOKS_REASON = (
    'this git config sets what runs as the hooks of every repository (the global or system configuration), which '
    'would take the hooks of the clones away, and with them the commit lock of the git flow and the scans before each '
    'push; leave the global and system configuration as they are'
)
HOOKS_REASON = (
    'this git runs without the hooks of its repository (a hooks folder set on the command line, in the environment '
    'or in a configuration file the environment names), which in a clone hold the commit lock of the git flow and the '
    'scans before each push; run it without that setting'
)
CONFIG_HOOKS_REASON = (
    'core.hooksPath would take the hooks of the clone away, which hold the commit lock of the git flow and the scans '
    'before each push; leave core.hooksPath unset, so the hooks that open wrote keep running'
)
CONFIG_HOOKS_OTHER_REASON = (
    'this git config sets what runs as the hooks of the clone, or brings in configuration this check cannot read, '
    'which could take away the commit lock of the git flow and the scans before each push; keep the configuration '
    'that open wrote'
)
CONFIG_CLONE_REASON = (
    'the record of a clone (branch.<branch>.base, session, pushed and the other keys of its work branch, or the older '
    "aiwp.*) is written only by bash scripts/aiwp-cmds.sh open, and its hooks read the clone's own branch and base "
    'there; work on the branch the clone was opened with'
)
BRANCH_RECORD_REASON = (
    'the record of a clone (branch.<branch>.base and the other keys of its work branch) moves with a branch git branch '
    "renames or copies, and the clone's hooks read its branch and base there; work on the branch the clone was opened "
    'with'
)
SHELL_ALIAS_REASON = (
    'the alias {sub} runs shell commands (!...) that this check cannot read in a clone; run the commands it stands for '
    'directly'
)
ALIAS_DEPTH_REASON = 'the alias {sub} leads to more aliases than this check follows; run the git command it stands for'
ALIAS_UNREADABLE_REASON = 'the alias {sub} cannot be read; run the git command it stands for'
UNJUDGED_REASON = (
    'git {sub} is no command the git flow check reads in a clone, so it could write a remote, a permanent branch or a '
    'tag with no hook to see it; commit on the branch of the clone (its hooks push it) or push it with git push '
    'origin HEAD'
)
GIT_FOLDER_REASON = (
    'Refused: this path is inside a .git folder (the hooks, the configuration and the refs of a repository), which '
    'only git and the scripts of the git flow write; the hooks of a clone hold the commit lock of the flow and the '
    'scans before each push. Change the files of the working tree and commit them.'
)
CACHE_FOLDER_REASON = (
    'Refused: this path is inside .work/cache/, where the hooks keep the bytecode they run (run-cached.py): a file '
    'put there would run inside the guards. Only the hooks write it; reading it is free.'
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
    'mergetool', 'difftool', 'rerere', 'pack-refs', 'commit-graph', 'multi-pack-index', 'check-mailmap', 'patch-id',
    'stripspace', 'mailsplit', 'fmt-merge-msg', 'request-pull', 'bugreport', 'diagnose', 'show-index', 'verify-pack',
    'index-pack', 'pack-objects', 'unpack-objects', 'prune-packed', 'unpack-file', 'get-tar-commit-id', 'mktag',
    'fast-export', 'hook', 'lfs',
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
CONFIG_VALUES = {'--file', '-f', '--blob', '--type', '--default', '--comment', '--value'}
# git config subcommands (git 2.46 and later) whose next word is a key, or two (rename-section).
CONFIG_SUBCOMMANDS = {'set': 1, 'unset': 1, 'rename-section': 2, 'remove-section': 1}
# The options of the old form that write with one word (git config --unset <key>); with none, one word reads.
CONFIG_ONE_WORD_WRITES = {'--unset', '--unset-all', '--remove-section', '--rename-section', '--edit', '-e'}
# The configuration files every repository reads, and the variables that name the global and system ones instead.
GLOBAL_FILES = ('~/.gitconfig', '/etc/gitconfig')
GLOBAL_FILE_VARIABLES = ('GIT_CONFIG_GLOBAL', 'GIT_CONFIG_SYSTEM')
# Keys a session never writes in a clone: what runs as its hooks or brings other configuration in; and, on the line,
# the clone's record, which its hooks read (the flow's command writes it through the facade): the keys of the record
# of a work branch (the component workbranch, record.py KEYS, and the product profile's record_keys), under the
# branch's own section, the same keys and flow under release. of a release path, and the older aiwp.* it adopts. The
# upstream of a branch (branch.<branch>.remote, .merge) is no key of the record. Lower case: judge_config lowers the
# key, as git reads the section and the key names (the branch name too, here: a stricter match).
RECORD_KEYS = ('base', 'pushed', 'session', 'leave', 'scanner', 'kind', 'source', 'start', 'held', 'held-tip', 'fix')
RELEASE_RECORD_KEYS = RECORD_KEYS + ('flow',)
HOOK_KEYS = re.compile(r'^(core\.hookspath|hook(\..*)?|include(\..*)?|includeif(\..*)?)$')
RECORD_NAMES = '|'.join(map(re.escape, RECORD_KEYS))
RELEASE_NAMES = '|'.join(map(re.escape, RELEASE_RECORD_KEYS))
CLONE_KEYS = re.compile(rf'^(aiwp(\..*)?|branch\..+\.({RECORD_NAMES})|release\.({RELEASE_NAMES}))$')
# The sections that hold the record, whole: a removal or a renaming of one (either name) takes it away or writes it.
CLONE_SECTIONS = re.compile(r'^(aiwp|branch\..+|release)$')
CONFIG_SECTION_OPTIONS = {'--remove-section', '--rename-section'}
# The keys of the command line that bring in a configuration file, read in their place (GitReader.line_value).
INCLUDE_KEY = re.compile(r'^(include\.path|includeif\..+\.path)$')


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


def skips_hooks(sub, args, env=None):
    """Returns why a git commit, push, merge or pull that skips the hooks is refused, or None: --no-verify (and any
    prefix git accepts for it on commit and push), -n on commit; and a git config that sets the hooks of every
    repository (global_hooks; env: the environment, default this process's)."""
    if sub == 'config':
        return global_hooks(args, os.environ if env is None else env)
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


def global_files(env):
    """The real paths of the configuration files every repository reads: ~/.gitconfig, the XDG one, /etc/gitconfig
    and the files GIT_CONFIG_GLOBAL and GIT_CONFIG_SYSTEM name."""
    home = env.get('HOME') or os.path.expanduser('~')
    xdg = env.get('XDG_CONFIG_HOME') or os.path.join(home, '.config')
    paths = [os.path.join(home, p[2:]) if p.startswith('~/') else p for p in GLOBAL_FILES]
    paths += [os.path.join(xdg, 'git', 'config')] + [env[name] for name in GLOBAL_FILE_VARIABLES if env.get(name)]
    return {os.path.realpath(p) for p in paths}


def global_hooks(args, env):
    """Why a git config that writes what runs as the hooks (core.hooksPath, hook.*, include.*, includeIf.*), or opens
    the configuration in an editor, in the global or system configuration is refused (--global, --system, or --file of
    one of global_files), or None."""
    flags, words, kept = options(args, CONFIG_VALUES, {'--file', '-f'})
    scoped = flags & {'--global', '--system'} or any(
        os.path.realpath(os.path.expanduser(value)) in global_files(env) for value in kept.values() if value
    )
    if not scoped or flags & CONFIG_READS or words[:1] in (['get'], ['list']):
        return None
    if flags & {'-e', '--edit'} or words[:1] == ['edit']:
        return GLOBAL_HOOKS_REASON
    if len(words) == 1 and words[0] not in CONFIG_SUBCOMMANDS and not flags & CONFIG_ONE_WORD_WRITES:
        return None  # git config --global <key>: a read
    return GLOBAL_HOOKS_REASON if any(HOOK_KEYS.match(key.lower()) for key in config_keys(flags, words)) else None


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
    or the real git with the global location options of the command; None when the repository cannot be told: its
    reads find nothing, the files the line includes are still read); folder, where its relative paths start."""

    def __init__(self, base, folder, run=subprocess.run, head=None, settings=None, line=False):
        """Keeps the command line, the folder, the runner, a branch the line already switched to (or None), the
        configuration the command line sets for itself (line_settings, or None) and whether the command is read on
        the Bash tool's line (line: a file it includes may not exist yet, the line may write it first)."""
        self.base, self.folder, self.run, self.assumed = None if base is None else list(base), folder, run, head
        self.settings, self.line, self.files = list(settings or ()), line, {}

    def read(self, *args):
        """Runs a read of the repository; returns its stripped stdout, '' when it fails or there is no base."""
        if self.base is None:
            return ''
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

    def records(self, name):
        """True when a branch holds the record of the clone: branch.<name>.base is set, or the older aiwp.branch names
        it."""
        if self.read('config', '--get', f'branch.{name}.base'):
            return True
        return self.read('config', '--get', 'aiwp.branch') == name

    def alias(self, name):
        """The expansion of an alias: the one the command line defines, a file it includes too, wins over the
        repository's of that name, as in git; '' when there is none, None when the line may define one whose value
        cannot be read (line_value)."""
        found, value = self.line_value('alias.' + name.lower())
        return value if found else self.read('config', '--get', 'alias.' + name)

    def line_value(self, key):
        """Returns (found, value) of a configuration key (in lower case) the command line sets, each include read in
        its place, the last one winning, as git reads them: found False when the line does not set it; value None
        when it may set it with a value this check cannot read (an unreadable setting or include, or an includeIf,
        whose condition it does not judge, that sets it)."""
        found, value = False, ''
        for name, setting in self.settings:
            if INCLUDE_KEY.match(name):
                included = self.included(setting)
                if included is None:
                    found, value = True, None
                elif key in included:
                    found, value = True, (included[key] if name == 'include.path' else None)
            elif name == key:
                found, value = True, setting
        return found, value

    def included(self, path):
        """The configuration a file the command line includes sets ({key in lower case: value}, its own includes
        followed), {} when git reads nothing from it (a missing file, at run time), or None when this check cannot
        read it: an unreadable value or path, a path that is not absolute (git refuses a relative include on the
        command line), a file that cannot be read, or one missing on the line, which may write it first."""
        path = os.path.expanduser(path) if path else path
        if not path or not os.path.isabs(path):
            return None
        if path not in self.files:
            self.files[path] = self.read_file(path)
        return self.files[path]

    def read_file(self, path):
        """Reads a configuration file with git (config --file --includes --null --list); see included."""
        try:
            done = self.run(
                [self.base[0] if self.base else 'git', 'config', '--file', path, '--includes', '--null', '--list'],
                capture_output=True, text=True, check=False, timeout=GIT_TIMEOUT, stdin=subprocess.DEVNULL,
            )  # fmt: skip
        except (OSError, subprocess.SubprocessError):
            return None
        if done.returncode != 0:
            return None if self.line or os.path.exists(path) else {}
        found = {}
        for entry in done.stdout.split('\0'):
            key, _, value = entry.partition('\n')
            if key:
                found[key.lower()] = value
        return found

    def line_hooks(self):
        """True when the command line may set core.hooksPath through a file it includes (an include it cannot read
        counts: hooks it cannot rule out); a -c or --config-env of it is hooks_from_line's."""
        return any(INCLUDE_KEY.match(name) for name, _ in self.settings) and self.line_value('core.hookspath')[0]

    def is_path(self, word):
        """True when a word names a path that exists, read from the folder of the command."""
        return self.folder is not None and os.path.exists(os.path.join(self.folder, word))

    def common_dir(self):
        """The real path of the repository's common git folder, '' when there is no repository."""
        found = self.read('rev-parse', '--path-format=absolute', '--git-common-dir')
        return os.path.realpath(found) if found else ''


def in_clone(path, root=ROOT):
    """True when a path lies in a clone of the work trail: <root>/.work/clones/<work>/<clone>."""
    work = os.path.join(os.path.realpath(root), '.work', 'clones')
    return bool(path) and path.startswith(work + os.sep)


def in_projects(path, root=ROOT):
    """True when a path lies in a repository of projects/: <root>/projects/<...>, at any depth."""
    projects = os.path.join(os.path.realpath(root), 'projects')
    return bool(path) and path.startswith(projects + os.sep)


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
    """git branch: creating, forcing, renaming or copying a permanent branch; renaming or copying the branch that holds
    the record of the clone (the one named first, else HEAD's), or onto it (repo.records), which would move or write the
    record its hooks read; deleting a local one, the upstream and the description pass, and so do the branches with no
    record."""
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
    if moving:
        names = words[:2] if len(words) >= 2 else [repo.head(), words[0]]
        for name in names:
            if name and repo.records(name):
                return f'git branch of {name}: {BRANCH_RECORD_REASON}'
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


def config_keys(flags, words):
    """The keys (or section names) a git config command line writes, in the old form (git config <key> <value>,
    --unset, --rename-section) and the new one (git config set <key> <value>, unset, rename-section)."""
    if words[:1] and words[0] in CONFIG_SUBCOMMANDS:
        return words[1 : 1 + CONFIG_SUBCOMMANDS[words[0]]]
    return words[:2] if '--rename-section' in flags else words[:1]


def judge_config(args, repo=None, line=False):
    """git config that writes what runs as the hooks of the clone (core.hooksPath, hook.*), brings other configuration
    in (include.*, includeIf.*) or opens the configuration in an editor; with line (the Bash guard), also one that
    writes the clone's record (CLONE_KEYS), or removes or renames a section that holds it (CLONE_SECTIONS), which only
    the flow's command writes, through the facade."""
    flags, words, _ = options(args, CONFIG_VALUES)
    sections = bool(flags & CONFIG_SECTION_OPTIONS) or words[:1] in (['remove-section'], ['rename-section'])
    if flags & CONFIG_READS or words[:1] in (['get'], ['list']):
        return None
    if len(words) == 1 and words[0] not in {*CONFIG_SUBCOMMANDS, 'edit'} and not flags & CONFIG_ONE_WORD_WRITES:
        return None  # git config <key>: a read
    if flags & {'-e', '--edit'} or words[:1] == ['edit']:
        return CONFIG_HOOKS_OTHER_REASON
    for key in (word.lower() for word in config_keys(flags, words)):
        if key == 'core.hookspath':
            return CONFIG_HOOKS_REASON
        if HOOK_KEYS.match(key):
            return CONFIG_HOOKS_OTHER_REASON
        if line and (CLONE_KEYS.match(key) or (sections and CLONE_SECTIONS.match(key))):
            return CONFIG_CLONE_REASON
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
}


def known(sub):
    """True when this module judges a subcommand, or knows it leaves every branch and tag alone."""
    return sub == 'config' or sub in JUDGES or sub in HEAD_MOVERS or sub in NEVER_MOVES


def asks_help(sub, args):
    """True when a git command only shows its help: --help before any --, for a subcommand this module knows (its
    options parser stops there); for any other, only as its first word (git turns that into git help <sub>)."""
    if args[:1] == ['--help']:
        return True
    return known(sub) and '--help' in (args[: args.index('--')] if '--' in args else args)


def verdict(sub, args, repo, depth=0, line=False):
    """Returns why a git command in a clone is refused, or None: it would move a permanent branch or a tag, skip or
    replace the hooks, or it is a subcommand this module does not judge (default deny: send-pack, http-push, a remote
    helper, anything unknown). An alias is followed, the one the command line defines first (repo.alias); a shell alias
    (!...) is refused, its commands unread, and so is one whose value cannot be read. line: the command is read on the
    Bash tool's line (the guard), where a write of the clone's own settings is refused too."""
    if asks_help(sub, args):
        return None
    reason = skips_hooks(sub, args)
    if reason:
        return reason
    if sub == 'config':
        return judge_config(args, repo, line)
    if sub in JUDGES:
        return JUDGES[sub](args, repo)
    if sub in HEAD_MOVERS:
        return on_head(sub, args, repo)
    if not sub or sub in NEVER_MOVES:
        return None
    if depth >= MAX_ALIASES:
        return ALIAS_DEPTH_REASON.format(sub=sub)
    expansion = repo.alias(sub)
    if expansion is None:
        return ALIAS_UNREADABLE_REASON.format(sub=sub)
    if not expansion:
        return UNJUDGED_REASON.format(sub=sub)
    if expansion.startswith('!'):
        return SHELL_ALIAS_REASON.format(sub=sub)
    try:
        words = shlex.split(expansion)
    except ValueError:
        return ALIAS_UNREADABLE_REASON.format(sub=sub)
    return verdict(words[0], words[1:] + list(args), repo, depth + 1, line) if words else None


def switched_to(sub, args):
    """The permanent branch a git checkout or switch on the line moves HEAD to, or None: later git commands of the
    same line are judged on it."""
    if sub not in ('checkout', 'switch') or '--' in args:
        return None
    flags, words, _ = options(args, NEW_BRANCH | {'--conflict', '--pathspec-from-file'})
    if flags & NEW_BRANCH:
        return None
    return words[0] if words and words[0] in Flow.permanents() else None


# --- The flow's own processes ---------------------------------------------------------------------------------------

# The scripts of this workspace that move the permanent branches and the tags of projects/, with the libraries they
# source: the gate (/merge; developer, checkpoint and bring of the adoption), told by flow_owned; and the command
# (/promote, /bugfix, qa: the steps of the flow it runs on its components), told only by command_owned.
FLOW_SCRIPTS = ('aiwp-gate.sh', 'aiwp-cmds.sh')
COMMAND = 'aiwp-cmds.sh'
# The subcommands of the command that move the permanent branches and the tags of projects/: its publications (the
# unified command's promote, prove, bugfix and qa, lib/release.py). The gate's (gate, apply, developer, checkpoint,
# bring, bring-branch) run scripts/aiwp-gate.sh, which flow_owned tells; the rest never move them for the flow.
FLOW_COMMANDS = ('promote', 'prove', 'bugfix', 'qa')
# The global options of the unified command before its subcommand, those taking a value; --profile never comes from
# the product's caller (its profile is fixed), so a command line holding it is not the flow's.
COMMAND_OPTIONS = {'--session': True, '--dry-run': False}
COMMAND_PROFILE = '--profile'
# The folder of the components under the core's scripts/ (the installer puts them there).
COMPONENTS = 'components'
# Interpreter options that run no script file of their own (-c, -m, stdin) or take the next word as a value.
PYTHON_NO_SCRIPT = set('cmWX')
# The variables that put other code into a bash process before or while it runs its script file.
INJECTING = re.compile(r'^(BASH_ENV|ENV|SHELLOPTS|BASHOPTS|PS4|LD_PRELOAD|LD_AUDIT|GCONV_PATH)$|^BASH_FUNC_')
# The file descriptor bash reads its script file from.
SCRIPT_FD = 255
MAX_CHAIN = 64
PS_TIMEOUT = 5
PROJECTS_HINT = (
    ' A repository of projects/ changes only by the scripts of the flow (bash scripts/aiwp-cmds.sh gate, promote, '
    'bugfix, qa, developer, checkpoint).'
)


def flow_scripts(root=ROOT):
    """The real paths of the flow's own scripts of a workspace (FLOW_SCRIPTS in its scripts/)."""
    return [os.path.realpath(os.path.join(root, 'scripts', name)) for name in FLOW_SCRIPTS]


def proc_process(pid):
    """What flow_owned reads of a process from /proc (Linux): its parent, executable, arguments (empty ones kept),
    working folder, environment (the raw entries it started with) and the (device, inode) of the file on SCRIPT_FD
    (None when it has none); None when any of the first five cannot be read."""
    base = f'/proc/{pid}'
    try:
        with open(base + '/stat', encoding='utf-8', errors='replace') as handle:
            stat = handle.read()
        with open(base + '/cmdline', 'rb') as handle:
            raw = handle.read()
        with open(base + '/environ', 'rb') as handle:
            env = tuple(entry for entry in handle.read().split(b'\0') if entry)
        exe, cwd = os.readlink(base + '/exe'), os.readlink(base + '/cwd')
    except OSError:
        return None
    fields = stat[stat.rfind(')') + 1 :].split()
    if len(fields) < 2 or not fields[1].isdigit():
        return None
    words = raw.split(b'\0')
    args = [word.decode('utf-8', 'surrogateescape') for word in (words[:-1] if raw.endswith(b'\0') else words)]
    try:
        found = os.stat(f'{base}/fd/{SCRIPT_FD}')
        script = (found.st_dev, found.st_ino)
    except OSError:
        script = None
    return SimpleNamespace(ppid=int(fields[1]), exe=exe, args=args, cwd=cwd, env=env, script=script)


def ps_process(pid, run=subprocess.run):
    """The same read with ps, on a system with no /proc (macOS): its parent, its command as the executable, its
    arguments split on spaces; no folder, environment or script file (None). None when ps cannot tell."""
    try:
        head = run(['ps', '-o', 'ppid=', '-o', 'comm=', '-p', str(pid)], capture_output=True, text=True, check=False,
                   timeout=PS_TIMEOUT, stdin=subprocess.DEVNULL)  # fmt: skip
        line = run(['ps', '-o', 'args=', '-p', str(pid)], capture_output=True, text=True, check=False,
                   timeout=PS_TIMEOUT, stdin=subprocess.DEVNULL)  # fmt: skip
    except (OSError, subprocess.SubprocessError):
        return None
    parent, _, comm = head.stdout.strip().partition(' ')
    if head.returncode != 0 or line.returncode != 0 or not parent.isdigit():
        return None
    args = line.stdout.split()
    return SimpleNamespace(ppid=int(parent), exe=comm.strip(), args=args, cwd=None, env=None, script=None)


def read_process(pid):
    """What flow_owned reads of a process: from /proc when there is one, else from ps."""
    return proc_process(pid) if os.path.isdir('/proc/self') else ps_process(pid)


def injected(env):
    """True when the environment a bash process started with puts other code into it (INJECTING)."""
    for entry in env:
        name, _, value = entry.partition(b'=')
        name = name.decode('utf-8', 'replace')
        if INJECTING.match(name) and (value or name.startswith('BASH_FUNC_')):
            return True
    return False


def flow_main(info, owners):
    """True when a process is bash running one of the owners (real paths) as its script file: its first argument
    names that file (from its working folder when relative) and is no option; with /proc, the file bash reads its
    script from is that same file and its environment puts no other code into it; without /proc (ps), the path must
    be absolute."""
    if len(info.args) < 2 or not os.path.basename(info.exe).startswith('bash') or info.args[1].startswith('-'):
        return False
    path = info.args[1]
    if not os.path.isabs(path):
        if info.cwd is None:
            return False
        path = os.path.join(info.cwd, path)
    real = os.path.realpath(path)
    if real not in owners:
        return False
    if info.env is None:
        return os.path.isabs(info.args[1])
    try:
        found = os.stat(real)
    except OSError:
        return False
    return info.script == (found.st_dev, found.st_ino) and not injected(info.env)


def runs_git(info):
    """True when a process is timeout running git (timeout [options] <duration> git ...): the scripts bound their
    pushes and fetches with it."""
    if os.path.basename(info.exe) != 'timeout' and os.path.basename(info.args[0] if info.args else '') != 'timeout':
        return False
    words = [word for word in info.args[1:] if not word.startswith('-')]
    return len(words) >= 2 and os.path.basename(words[1]) == 'git'


def git_caller(pid, read):
    """The process the git this facade judges runs for: pid (None: the parent of the facade, this process's parent),
    or, when it is the timeout that runs the git, that timeout's parent; None when it cannot be read."""
    if pid is None:
        facade = read(os.getppid())
        if facade is None:
            return None
        pid = facade.ppid
    info = read(pid)
    if info is not None and runs_git(info):
        info = read(info.ppid)
    return info


def flow_owned(owners, pid=None, read=read_process):
    """True when the git this facade judges runs for one of the owners (real paths of the flow's scripts): its caller
    (git_caller) is either flow_main or a subshell of it: the same program, arguments and environment as its own
    parent, up a chain that reaches flow_main. Anything else, a process it cannot read or a chain longer than MAX_CHAIN
    is not the flow's: a command the flow runs for the session runs below a shell of its own, whose arguments differ.
    An owner named COMMAND (scripts/aiwp-cmds.sh) is never flow_main: it counts only through command_owned, on the
    workspace whose scripts/ holds it."""
    scripts = [owner for owner in owners if os.path.basename(owner) != COMMAND]
    commands = [owner for owner in owners if os.path.basename(owner) == COMMAND]
    if scripts and chain_owned(git_caller(pid, read), scripts, read):
        return True
    return any(command_owned(os.path.dirname(os.path.dirname(owner)), pid, read) for owner in commands)


def chain_owned(info, owners, read):
    """True when a process is flow_main of the owners, or a subshell of it up a chain that reaches it (flow_owned)."""
    for _ in range(MAX_CHAIN):
        if info is None:
            return False
        if flow_main(info, owners):
            return True
        parent = read(info.ppid) if info.ppid > 1 else None
        if parent is None or (parent.exe, parent.args, parent.env) != (info.exe, info.args, info.env):
            return False
        info = parent
    return False


def command_places(root):
    """The real paths of the folders whose files may run between the command and its git: the core's scripts/ and its
    components (scripts/components/, the copy the installer makes, never the folder a variable names), each without a
    trailing separator."""
    scripts = os.path.realpath(os.path.join(root, 'scripts'))
    return [scripts, os.path.realpath(os.path.join(scripts, COMPONENTS))]


def script_of(info):
    """The real path of the script file a bash or python process runs, or None: bash, its first argument (no option
    before it); python, its first word that is no option, with no option that runs no file of its own or takes a
    value (PYTHON_NO_SCRIPT, a long one, - or --). A relative path is read from the process's folder; with no folder
    (ps), only an absolute path counts."""
    name = os.path.basename(info.exe)
    if len(info.args) < 2:
        return None
    if name.startswith('bash'):
        path = info.args[1]
        if path.startswith('-'):
            return None
    elif name.startswith('python'):
        path = None
        for word in info.args[1:]:
            if not word.startswith('-'):
                path = word
                break
            if word in ('-', '--') or word.startswith('--') or PYTHON_NO_SCRIPT & set(word[1:]):
                return None
        if path is None:
            return None
    else:
        return None
    if not os.path.isabs(path):
        if info.cwd is None:
            return None
        path = os.path.join(info.cwd, path)
    return os.path.realpath(path)


def command_words(args):
    """The subcommand of the command and whether its line is the flow's: args, the words after the script; the global
    options of COMMAND_OPTIONS are skipped, a --profile among them, or one with no value, makes it not the flow's.
    Returns the subcommand, '' when it is not the flow's."""
    i = 0
    while i < len(args):
        word = args[i]
        if word == COMMAND_PROFILE:
            return ''
        if word not in COMMAND_OPTIONS:
            return word
        if COMMAND_OPTIONS[word]:
            if i + 1 >= len(args) or not args[i + 1]:
                return ''
            i += 1
        i += 1
    return ''


def command_owned(root=ROOT, pid=None, read=read_process, wrapper=None, places=None):
    """True when the git this facade judges runs for the command of a workspace running a step of the flow: up from
    its caller (git_caller), every process runs a script file of the core (script_of under command_places), with no
    code put into it by its environment, up to the topmost such process, which is flow_main of the core's command
    (the real path of <root>/scripts/aiwp-cmds.sh: the file bash reads, no injected environment) with a subcommand of
    FLOW_COMMANDS (command_words; never run, open, status, push, close, record or the others), and so is every process
    of the command on the way. Anything else, a process it cannot read, a chain with no such top or longer than
    MAX_CHAIN, is not the flow's: a command the flow runs for the session runs below a shell or a plan file of its own,
    no script of the core, so the chain stops below the command; a component a variable names elsewhere is no file of
    the core. wrapper and places, given by a caller whose command and components lie elsewhere (the maintenance's
    scripts/caw-work.sh and components/scripts): the command's file and the folders of its programs instead (None:
    the core's); the wrapper itself counts as a file of the chain wherever it is."""
    places = command_places(root) if places is None else [os.path.realpath(place) for place in places]
    wrapper = os.path.realpath(wrapper or os.path.join(root, 'scripts', COMMAND))
    info, top = git_caller(pid, read), None
    for _ in range(MAX_CHAIN):
        script = script_of(info) if info is not None else None
        if script is None or not (script == wrapper or any(script.startswith(place + os.sep) for place in places)):
            break
        if info.env is not None and injected(info.env):
            return False
        if script == wrapper and command_words(info.args[2:]) not in FLOW_COMMANDS:
            return False
        top = info
        info = read(info.ppid) if info.ppid > 1 else None
    else:
        return False
    return top is not None and flow_main(top, [wrapper]) and command_words(top.args[2:]) in FLOW_COMMANDS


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
    """The configuration keys the environment sets for git (GIT_CONFIG_PARAMETERS, GIT_CONFIG_KEY_<n>). Every
    GIT_CONFIG_KEY_<n> counts, whatever GIT_CONFIG_COUNT says (git reads only those below it): a precaution of the
    hooks lock, which refuses a core.hooksPath there even when git would not read it."""
    keys = [value.lower() for name, value in env.items() if name.startswith('GIT_CONFIG_KEY_')]
    keys += [found.lower() for found in re.findall(r"'([^']+)'=", env.get('GIT_CONFIG_PARAMETERS', ''))]
    return keys


def hooks_from_line(args, env):
    """True when a git command line sets its hooks folder itself: core.hooksPath by -c or --config-env (args: the
    words after git), or by GIT_CONFIG_KEY_<n> or GIT_CONFIG_PARAMETERS of env (environment_keys)."""
    _location, keys, _sub, _rest = split_global(args)
    return 'core.hookspath' in keys + environment_keys(env)


def runs_hooked(sub, repo, depth=0):
    """True when a git subcommand could run a hooked command (HOOKED): one of them; an alias (repo.alias: the line's,
    a file it includes, the repository's) whose expansion leads to one; a shell alias (!...), an alias that cannot be
    read or that leads to more aliases than this check follows; any subcommand not known to leave the hooks alone.
    False for the reads, NEVER_MOVES and the other subcommands this module judges, and for an alias that leads to
    one of them."""
    if sub in HOOKED:
        return True
    if not sub or known(sub):
        return False
    if depth >= MAX_ALIASES:
        return True
    expansion = repo.alias(sub)
    if not expansion or expansion.startswith('!'):
        return True
    try:
        words = shlex.split(expansion)
    except ValueError:
        return True
    return not words or words[0].startswith('-') or runs_hooked(words[0], repo, depth + 1)


def takes_hooks(sub, repo, on_line, env=None):
    """True when a git command takes the hooks away from its repository: its hooks folder comes from its own line
    (on_line: hooks_from_line), from a file the line includes or an include it cannot read (repo.line_hooks) or, env
    given (the facade), from a file the environment names (file_hooks); and its subcommand could run a hooked command
    (runs_hooked). The one rule of the hooks lock, on the line (guard-bash.py hooks_verdict) and in the facade; the
    readings that cost nothing first."""
    files = env is not None and any(env.get(name) and env[name] != os.devnull for name in GLOBAL_FILE_VARIABLES)
    includes = any(INCLUDE_KEY.match(name) for name, _ in repo.settings)
    if not (on_line or includes or files) or not runs_hooked(sub, repo):
        return False
    return on_line or repo.line_hooks() or (files and file_hooks(repo, env))


def counted_settings(env):
    """The pairs GIT_CONFIG_KEY_<n>, GIT_CONFIG_VALUE_<n> of env that git reads: only the indices below
    GIT_CONFIG_COUNT, in order. No count, a count that is no integer, or a key or value missing below it (git then
    stops with an error and runs nothing): none."""
    count = env.get('GIT_CONFIG_COUNT', '')
    if not count.isdigit():
        return []
    found = []
    for index in range(int(count)):
        key, value = env.get(f'GIT_CONFIG_KEY_{index}'), env.get(f'GIT_CONFIG_VALUE_{index}')
        if key is None or value is None:
            return []
        found.append((key, value))
    return found


def line_settings(args, env, line=False):
    """The configuration a git command line sets for itself, in the order git reads it: the GIT_CONFIG_KEY_<n> and
    GIT_CONFIG_VALUE_<n> of env git reads (counted_settings), GIT_CONFIG_PARAMETERS, then each -c and --config-env of
    args (the words after git). Returns a list of (key in lower case, value), the later winning, an include
    (include.path, includeIf.<condition>.path) read in its place by GitReader.line_value; the value is None when it
    cannot be read: a --config-env naming a variable env does not set and, read on the Bash tool's line (line), a value
    holding a $, which the shell expands only at run time."""
    found = counted_settings(env)
    try:
        parameters = shlex.split(env.get('GIT_CONFIG_PARAMETERS', ''))
    except ValueError:
        parameters = []  # git refuses to run with parameters it cannot parse
    for word in parameters:
        key, eq, value = word.partition('=')
        found.append((key, value if eq else ''))
    i = 0
    while i < len(args):
        word = args[i]
        name, eq, attached = word.partition('=')
        if word in ('-c', '--config-env'):
            setting, i = (args[i + 1] if i + 1 < len(args) else ''), i + 1
            name = word
        elif name == '--config-env' and eq:
            setting = attached
        elif word.startswith('-c') and len(word) > 2:
            name, setting = '-c', word[2:]
        elif word in GLOBAL_VALUES:
            i += 2
            continue
        elif not word.startswith('-'):
            break
        else:
            i += 1
            continue
        key, eq, value = setting.partition('=')
        if name == '--config-env':
            value = env.get(value) if eq else None
        found.append((key, value))
        i += 1
    return [(key.lower(), None if value is None or (line and '$' in value) else value) for key, value in found]


def facade_folder(location, cwd):
    """The folder the command runs in: the current folder, then each -C."""
    folder = cwd
    for index in range(0, len(location) - 1, 2):
        if location[index] == '-C':
            folder = os.path.join(folder, location[index + 1])
    return folder


def file_hooks(repo, env):
    """True when a configuration file the environment puts in place of the global or system one (GIT_CONFIG_GLOBAL,
    GIT_CONFIG_SYSTEM; not the null device) sets core.hooksPath, its includes followed."""
    files = [env[name] for name in GLOBAL_FILE_VARIABLES if env.get(name) and env[name] != os.devnull]
    return any(repo.read('config', '--file', path, '--includes', '--get', 'core.hooksPath') for path in files)


def facade_verdict(real, args, env, cwd, run=subprocess.run, root=ROOT, in_session=None, owned=None):
    """Returns why the facade refuses a git command of a session, or None. Anywhere: what takes the hooks of the
    clones away (a git config of the hooks in the global or system configuration; a command that could run a hooked
    one whose core.hooksPath comes from the line, the environment, a file it names or a file the line includes, or
    may come from an include it cannot read: takes_hooks). In a clone of the work trail and in a repository of
    projects/: a move of a permanent branch or a tag (verdict); in projects/ a git run by the flow's own
    scripts passes (owned: asked only for a move there; None: flow_owned of the scripts of root, its command through
    command_owned). The custom layer and
    anything else are not judged. in_session: asked only for a command that would be refused (None: it comes from a
    session), so a read or a move of another branch never walks the process tree."""
    location, _keys, sub, rest = split_global(args)
    if not sub or asks_help(sub, rest):
        return None
    if sub in NEVER_MOVES:
        return None
    # The verdict from the arguments and the repository first: the process tree is walked (in_session, owned) only
    # for a command that would be refused, never for a read or a move of another branch.
    repo = GitReader([real, *location], facade_folder(location, cwd), run, settings=line_settings(args, env))
    projects = False
    if takes_hooks(sub, repo, hooks_from_line(args, env), env):
        reason = HOOKS_REASON
    else:
        reason = global_hooks(rest, env) if sub == 'config' else None
    if not reason:
        common = repo.common_dir()
        projects = not in_clone(common, root) and in_projects(common, root)
        reason = verdict(sub, rest, repo) if projects or in_clone(common, root) else None
    if not reason or (in_session is not None and not in_session()):
        return None
    if not projects:
        return reason
    if owned() if owned is not None else flow_owned(flow_scripts(root)):
        return None
    return reason.rstrip('.') + '.' + PROJECTS_HINT


def cmd_facade(argv):
    """Judges one git command for scripts/facade/git; returns the exit code."""
    if not argv:
        print('error: facade needs the real git and its arguments', file=sys.stderr)
        return EXIT_USAGE
    env = dict(os.environ)
    reason = facade_verdict(
        argv[0], argv[1:], env, os.getcwd(), in_session=lambda: bool(Flow.load()[0].session_reason(env))
    )
    if reason:
        print(f'git: refused: {reason}', file=sys.stderr)
        return EXIT_REFUSED
    return EXIT_OK


# --- The write hook -------------------------------------------------------------------------------------------------

# The fields of the tools that name the file they write.
PATH_FIELDS = ('file_path', 'notebook_path')


def in_git_folder(path):
    """True when a path, as given or with its links resolved, lies inside a .git folder or is a .git file."""
    forms = {os.path.normpath(path), os.path.realpath(path)}
    return any('.git' in form.split(os.sep) for form in forms)


def in_cache_folder(path):
    """True when a path, as given or with its links resolved, is a .work/cache folder or lies inside one: the
    bytecode the hooks run (scripts/run-cached.py)."""
    for form in {os.path.normpath(path), os.path.realpath(path)}:
        parts = form.split(os.sep)
        if any(parts[index : index + 2] == ['.work', 'cache'] for index in range(len(parts) - 1)):
            return True
    return False


def write_verdict(data):
    """Returns the reason to refuse a Write, Edit, MultiEdit or NotebookEdit, or None: the path is inside a .git
    folder, or inside .work/cache/."""
    tool_input = data.get('tool_input')
    if not isinstance(tool_input, dict):
        raise TypeError('tool_input is not an object')
    paths = [tool_input[key] for key in PATH_FIELDS if isinstance(tool_input.get(key), str)]
    if any(in_git_folder(path) for path in paths):
        return GIT_FOLDER_REASON
    if any(in_cache_folder(path) for path in paths):
        return CACHE_FOLDER_REASON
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
