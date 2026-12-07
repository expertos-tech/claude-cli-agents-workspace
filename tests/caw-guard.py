"""The root guard of the maintenance: the git flow developer -> qa -> main held for a Claude Code session of this
repository, at its root and in its work clones (.work/clones/<work>/claude-cli-agents-workspace), with the product's own
logic: the line reader of workspace/scripts/guard-bash.py and the flow guard workspace/scripts/guard_flow.py, read with
this repository's paths. No hook is installed in the root's .git (git-flow A-12): the root is held by this guard, the
facade tests/facade/git and the hooks tests/caw-work.sh writes into each clone.

- bash (PreToolUse, Bash): denies, on the line, what the product's guard denies for the git flow: git commit, push,
  merge or pull that skip the hooks, and a git config of the global hooks, anywhere; in a work clone, a git command
  that would move a permanent branch (developer, qa, main) or a tag, a subcommand the flow guard does not judge, and a
  git config of the clone's own settings (caw.*, aiwp.*); at the root, a git command that would move qa or main or
  make, move or push a tag: they move only by the scripts of /caw-promote and /caw-bugfix (bash tests/caw-work.sh
  promote, bugfix, down). developer moves at the root by /caw-merge (its push asks the owner) and by the transition
  commits of bash tests/caw-work.sh (start, put back, drop, archive). Also anywhere: git's own program run by its
  file, a write of the hooks or configuration of a clone, a change of CLAUDECODE or CLAUDE_CODE_SESSION_ID, a write
  under .history/merge-orders/ of the root and a line that may run tests/caw-order.py (the owner's orders of
  /caw-promote and /caw-bugfix), and a write under .work/cache/ of the main root, of this checkout or any folder of
  that name (the bytecode the hooks run, the product's run-cached.py). Asks when it cannot read a line that names
  git, and for a git -c that can hide a command. Anything else: silent, the permission mode decides.
- write (PreToolUse, Write|Edit|NotebookEdit): denies a path inside a .git folder or a .work/cache/ folder, and one
  under .history/merge-orders/ of the root.
- facade <real-git> [<git arguments>...]: the check of tests/facade/git, for a command from a session (CLAUDECODE set,
  or Claude Code among the processes above it, or that cannot be told): in a work clone, the moves the bash guard
  reads on the line, what a script builds included, but a push to a scratch destination inside the clone's own tmp/
  (the throwaway repository of tests/test-install.sh, which its pre-push still guards); at the root, a move of qa,
  main or a tag (developer is free there, as on the line), but a git run by the flow's own script, tests/caw-work.sh
  of the main root (promote, bugfix, down, start, close), told by the process tree (the product's flow_owned);
  anywhere, what takes the hooks of the clones away. Anything else passes.
- session-env (SessionStart): puts tests/facade first on the PATH of the session, once per CLAUDE_ENV_FILE.

A speed bump with the owner behind it, not a sandbox (the product's guard-bash.py says the same): text a shell builds at
run time is not seen on the line; the facade and the hooks of the clones hold the same locks at run time.

The hooks of .claude/settings.json run bash and write through bash tests/caw-guard.sh, which asks when this script
fails.

Usage: python3 -I -B tests/caw-guard.py bash|write          (the hook JSON on stdin)
       python3 -I -B tests/caw-guard.py facade <real-git> [<git arguments>...]
       python3 -I -B tests/caw-guard.py session-env      (the SessionStart hook JSON on stdin, read and ignored)
       python3 -I -B tests/caw-guard.py --help
bash, write: prints the hook decision JSON (deny or ask), or nothing; exit 0; 2 on input it cannot read (its hook
command then asks). facade: exit 0, the command may run; 1, refused, one line on stderr ("git: refused: <why>").
session-env: exit 0, a warning on stderr when it cannot write. Exit 2: a usage error.
Example: echo '{"tool_input": {"command": "git push origin v0.2.0"}, "cwd": "."}' \\
           | python3 -I -B tests/caw-guard.py bash
"""

import contextlib
import importlib.util
import json
import os
import re
import shlex
import signal
import subprocess
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPTS = os.path.join(ROOT, 'workspace', 'scripts')
CLONE_NAME = 'claude-cli-agents-workspace'
WORK_NAME = re.compile(r'^[0-9]{4}-[0-9]{2}-[0-9]{2}-[a-z0-9]+(-[a-z0-9]+)*$')
ORDER_SCRIPT = 'caw-order.py'
ORDERS = os.path.join('.history', 'merge-orders')
FACADE = os.path.join(ROOT, 'tests', 'facade')
ENV_MARKER = '# caw: the git facade of the maintenance (tests/caw-guard.py session-env)'
GIT_WORD = re.compile(r'(?<![\w.-])git(?![\w-])')
EXIT_OK, EXIT_REFUSED, EXIT_USAGE = 0, 1, 2

ORDERS_REASON = (
    'Refused: this line writes, moves, deletes or links .history/merge-orders/ of the root, where the '
    'UserPromptSubmit hook records the /caw-promote and /caw-bugfix the owner typed, or runs tests/caw-order.py, which '
    "writes it. A promotion or a fix of qa or main is the owner's order: offer /caw-promote or /caw-bugfix."
)
SESSION_REASON = (
    'Refused: this line sets, unsets or clears CLAUDECODE or CLAUDE_CODE_SESSION_ID, which tell the scripts of the '
    'flow whose session runs them and the facade that a session runs git. Run the command without it.'
)
CLONE_GIT_REASON = (
    'Refused: this line writes, moves or deletes the hooks or the configuration of a work clone (.git/hooks/, '
    '.git/config), which hold the locks of the git flow and the terms scan before each push; only bash '
    'tests/caw-work.sh open writes them. Change the files of the clone and commit them.'
)
CONFIG_CLONE_REASON = (
    "the caw.* settings of a work clone are written only by bash tests/caw-work.sh, and its hooks read the clone's "
    'own branch, base and kind there; work on the branch the clone was opened with'
)
HIDDEN_REASON = 'git -c defines an alias or changes the hooks folder on the line itself, which can hide another command'
ROOT_HINT = (
    ' At the root, qa, main and the tags move only by the scripts of /caw-promote and /caw-bugfix (bash '
    "tests/caw-work.sh promote, bugfix, down), on the owner's order."
)


def load(name, path):
    """Loads a Python file of the product as a module of this process."""
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main_root(root):
    """Returns the main repository root of <root>: the root that holds it when <root> is a work clone
    (<main>/.work/clones/<yyyy-mm-dd>-<slug>/claude-cli-agents-workspace, a session started there), else <root>."""
    work = os.path.dirname(root)
    dot_work = os.path.dirname(os.path.dirname(work))
    shaped = (
        os.path.basename(root) == CLONE_NAME
        and WORK_NAME.match(os.path.basename(work))
        and os.path.basename(os.path.dirname(work)) == 'clones'
        and os.path.basename(dot_work) == '.work'
    )
    main = os.path.dirname(dot_work)
    return main if shaped and os.path.isfile(os.path.join(main, 'tests', 'caw-work.sh')) else root


GUARD = load('guard_bash', os.path.join(SCRIPTS, 'guard-bash.py'))
FLOW = GUARD.FLOW


def adapt_to_the_maintenance():
    """Reads the product's guard with this repository's names: the order script is tests/caw-order.py, and the own
    settings of a clone are caw.* (tests/caw-work.sh) besides aiwp.*; each reason names what the maintenance does.
    Only this process's copy of the modules changes."""
    GUARD.ORDER_SCRIPT = ORDER_SCRIPT
    FLOW.CLONE_KEYS = re.compile(r'^(aiwp|caw)(\..*)?$')
    FLOW.CONFIG_CLONE_REASON = CONFIG_CLONE_REASON


adapt_to_the_maintenance()


@contextlib.contextmanager
def developer_free():
    """While judging the root repository: developer is no permanent branch, since it moves there by /caw-merge (its
    push asks the owner) and by the transition commits of bash tests/caw-work.sh (start, put back, drop, archive); qa,
    main, master and the tags stay locked."""
    original = FLOW.Flow.__dict__['permanents']
    locked = FLOW.Flow.permanents() - {'developer'}
    FLOW.Flow.permanents = classmethod(lambda cls: set(locked))
    try:
        yield
    finally:
        FLOW.Flow.permanents = original


PRODUCT_COMMAND = re.compile(r'(?<![\w/-])/(merge|promote|bugfix)(?![\w-])')


def emit(decision, reason):
    """Prints the PreToolUse decision, the product's commands named as the maintenance's (/merge is /caw-merge)."""
    reason = PRODUCT_COMMAND.sub(r'/caw-\1', reason)
    output = {'hookEventName': 'PreToolUse', 'permissionDecision': decision, 'permissionDecisionReason': reason}
    print(json.dumps({'hookSpecificOutput': output}))


def protection(entry, main, alone, root=ROOT):
    """Returns ('deny', reason) for a command that gets around the owner's orders or the hooks of the clones, or
    writes the bytecode cache of the hooks (the product's protection_verdict, read at the main root, and the cache of
    <root>, the checkout this guard runs from, a work clone's own), in the maintenance's words; else None."""
    found = GUARD.protection_verdict(entry, main, alone)
    if (not found or found[0] != 'deny') and os.path.realpath(root) != os.path.realpath(main):
        if GUARD.protected_hit(entry, root, GUARD.PYTHON_CACHE, GUARD.CACHE_MARK, every_word=True):
            return 'deny', GUARD.CACHE_REASON
    if not found or found[0] != 'deny':
        return None
    reason = found[1]
    if reason == GUARD.ORDERS_REASON:
        reason = ORDERS_REASON
    elif reason == GUARD.SESSION_REASON:
        reason = SESSION_REASON
    elif reason == GUARD.CLONE_GIT_REASON:
        reason = CLONE_GIT_REASON
    return 'deny', reason


def git_verdict(entry, main, run, switched):
    """Returns ('deny' | 'ask', reason) for one git command of the line, or None: hooks skipped anywhere; in a work
    clone the flow guard; at the root the flow guard with developer free."""
    parts = GUARD.git_parts(entry['argv'], entry['env'])
    sub, args = parts['sub'], parts['args']
    if not sub or GUARD.HELP_OPTIONS & set(args) or '-h' in args:
        return None
    if entry['remote'] and not parts['hidden']:
        return None
    skipped = FLOW.skips_hooks(sub, args)
    if skipped:
        return 'deny', 'Refused: ' + skipped.rstrip('.') + '.'
    if GUARD.git_reads(sub, args):
        return None
    if parts['hidden']:
        return 'ask', HIDDEN_REASON
    folder = GUARD.repo_folder(parts, entry['folder'])
    if folder is None or '$' in folder or '$' in parts['git_dir'] + parts['work_tree']:
        return None
    kind = GUARD.repo_kind(run, main, folder)
    if kind == 'clone':
        return GUARD.flow_verdict(parts, folder, main, run, switched)
    if kind != 'core':
        return None
    key = os.path.normpath(folder)
    reader = FLOW.GitReader(['git', '-C', folder], folder, run, switched.get(key))
    with developer_free():
        reason = FLOW.verdict(sub, args, reader, line=True)
        moved = FLOW.switched_to(sub, args)
    if moved:
        switched[key] = moved
    return ('deny', 'Refused: ' + reason.rstrip('.') + '.' + ROOT_HINT) if reason else None


def decide(data, root=ROOT, run=subprocess.run):
    """Judges one Bash tool call: prints deny or ask with the reason, or nothing."""
    command = data['tool_input']['command']
    if not isinstance(command, str):
        raise TypeError('command is not a string')
    cwd = data.get('cwd') or os.getcwd()
    main = main_root(root)
    shared = {'written': {}, 'texts': GUARD.MAX_TEXTS}
    try:
        entries = list(GUARD.walk(command, cwd, shared=shared))
    except ValueError:
        if GIT_WORD.search(command):
            emit('ask', 'I could not read this command in full, and it runs git. Confirm.')
        return
    switched, asks = {}, []
    for entry in entries:
        if 'reason' in entry:
            if GIT_WORD.search(command):
                asks.append(entry['reason'])
            continue
        found = protection(entry, main, len(entries) == 1, root)
        if not found and os.path.basename(entry['argv'][0]) == 'git':
            found = git_verdict(entry, main, run, switched)
        if found and found[0] == 'deny':
            emit(*found)
            return
        if found:
            asks.append(found[1])
    if asks:
        emit('ask', 'Confirm before running: ' + '; '.join(reason.rstrip('.') for reason in asks[:3]) + '.')


def write_verdict(data, root=ROOT):
    """Returns why a Write, Edit or NotebookEdit is refused: a path inside a .git folder or a .work/cache/ folder (the
    product's write guard), or under .history/merge-orders/ of the main root; else None."""
    reason = FLOW.write_verdict(data)
    if reason:
        return reason
    orders = os.path.join(os.path.realpath(main_root(root)), ORDERS)
    for key in FLOW.PATH_FIELDS:
        path = data['tool_input'].get(key)
        if not isinstance(path, str):
            continue
        for form in {os.path.normpath(path), os.path.realpath(path)}:
            if form == orders or form.startswith(orders + os.sep):
                return ORDERS_REASON
    return None


def cmd_write(root=ROOT):
    """Reads the hook JSON on stdin and prints the deny decision, or nothing; returns the exit code."""
    data = json.loads(sys.stdin.buffer.read().decode('utf-8'))
    if not isinstance(data, dict) or not isinstance(data.get('tool_input'), dict):
        raise TypeError('the hook input is not an object with a tool_input')
    reason = write_verdict(data, root)
    if reason:
        emit('deny', reason)
    return EXIT_OK


def scratch_push(real, args, cwd, run=subprocess.run):
    """Returns the arguments to judge for a git push to a scratch destination of a work clone: an absolute path, not a
    remote's name, to a folder strictly inside the clone's own tmp/, links resolved (the throwaway repository of
    tests/test-install.sh; the clone's pre-push lets any branch through there and still refuses a tag and a force
    push). Its refspecs are dropped, so only the hooks are judged; anything else: the arguments as they are."""
    location, _keys, sub, rest = FLOW.split_global(args)
    words = [word for word in rest if not word.startswith('-')]
    if sub != 'push' or not words or not os.path.isabs(words[0]):
        return args
    folder = FLOW.facade_folder(location, cwd)
    found = run([real, '-C', folder, 'rev-parse', '--show-toplevel'], capture_output=True, text=True, check=False)
    names = run([real, '-C', folder, 'remote'], capture_output=True, text=True, check=False)
    if found.returncode != 0 or words[0] in names.stdout.split():
        return args
    scratch = os.path.join(os.path.realpath(found.stdout.strip()), 'tmp') + os.sep
    if not os.path.realpath(words[0]).startswith(scratch):
        return args
    return args[: len(args) - len(rest) - 1] + ['push', words[0]]


def root_verdict(real, args, cwd, main, run=subprocess.run, in_session=None, owned=None):
    """Returns why the facade refuses a git command of a session in the root repository of <main>, or None: a move of
    qa, main or a tag (developer free, developer_free), unless the git runs for tests/caw-work.sh of <main> (owned:
    None asks the product's flow_owned). in_session: asked only for a move (None: a session's)."""
    location, _keys, sub, rest = FLOW.split_global(args)
    if not sub or FLOW.asks_help(sub, rest) or sub in FLOW.NEVER_MOVES:
        return None
    repo = FLOW.GitReader([real, *location], FLOW.facade_folder(location, cwd), run)
    if repo.common_dir() != os.path.realpath(os.path.join(main, '.git')):
        return None
    with developer_free():
        reason = FLOW.verdict(sub, rest, repo)
    if not reason or (in_session is not None and not in_session()):
        return None
    script = os.path.realpath(os.path.join(main, 'tests', 'caw-work.sh'))
    if owned() if owned is not None else FLOW.flow_owned([script]):
        return None
    return reason.rstrip('.') + '.' + ROOT_HINT


def cmd_facade(argv, root=ROOT):
    """Judges one git command for tests/facade/git; returns the exit code."""
    if not argv:
        print('error: facade needs the real git and its arguments', file=sys.stderr)
        return EXIT_USAGE
    env, asked = dict(os.environ), []

    def in_session():
        """The session test, asked once."""
        if not asked:
            asked.append(bool(FLOW.Flow.load()[0].session_reason(env)))
        return asked[0]

    main = main_root(root)
    reason = FLOW.facade_verdict(
        argv[0], scratch_push(argv[0], argv[1:], os.getcwd()), env, os.getcwd(), root=main, in_session=in_session
    )
    if not reason:
        reason = root_verdict(argv[0], argv[1:], os.getcwd(), main, in_session=in_session)
    if reason:
        print(f'git: refused: {reason}', file=sys.stderr)
        return EXIT_REFUSED
    return EXIT_OK


def cmd_session_env(facade=FACADE):
    """Appends, once per file, tests/facade first on PATH to CLAUDE_ENV_FILE, which Claude Code sources before each
    command of the session and recreates on startup, clear and resume. Never fails the session start."""
    with contextlib.suppress(OSError, ValueError):
        sys.stdin.read()
    target = os.environ.get('CLAUDE_ENV_FILE', '')
    if not target:
        return EXIT_OK
    if not os.access(os.path.join(facade, 'git'), os.X_OK):
        print(f"warning: the git facade is missing ({facade}/git): the session's git runs without it", file=sys.stderr)
        return EXIT_OK
    try:
        with open(target, encoding='utf-8') as handle:
            if ENV_MARKER in handle.read().splitlines():
                return EXIT_OK
    except FileNotFoundError:
        pass
    except OSError:
        print("warning: could not read CLAUDE_ENV_FILE: the session's git runs without the facade", file=sys.stderr)
        return EXIT_OK
    quoted = shlex.quote(facade)
    line = f'case ":$PATH:" in *:{quoted}:*) ;; *) export PATH={quoted}:"$PATH" ;; esac'
    try:
        with open(target, 'a', encoding='utf-8') as handle:
            handle.write(f'{ENV_MARKER}\n{line}\n')
    except OSError:
        print("warning: could not write CLAUDE_ENV_FILE: the session's git runs without the facade", file=sys.stderr)
    return EXIT_OK


def out_of_time(signum, frame):
    """Signal handler: the hook passed its time budget."""
    raise TimeoutError('out of time')


def main(argv=None):
    """Runs one command; returns the exit code. A hook failure exits 2 with the exception type, which its hook command
    turns into a question."""
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] in ('--help', '-h'):
        print(__doc__, file=sys.stdout if argv else sys.stderr)
        return EXIT_OK if argv else EXIT_USAGE
    command = argv[0]
    if command == 'facade':
        try:
            return cmd_facade(argv[1:])
        except Exception as exc:  # noqa: BLE001 - whatever fails, the facade refuses
            print(f'git: refused: the git flow check could not run ({type(exc).__name__})', file=sys.stderr)
            return EXIT_REFUSED
    if command == 'session-env' and len(argv) == 1:
        return cmd_session_env()
    if command not in ('bash', 'write') or len(argv) != 1:
        print(f'error: unknown command: {" ".join(argv[:2])}', file=sys.stderr)
        return EXIT_USAGE
    signal.signal(signal.SIGALRM, out_of_time)
    signal.alarm(GUARD.BUDGET_SECONDS)
    try:
        if command == 'write':
            return cmd_write()
        decide(json.loads(sys.stdin.buffer.read().decode('utf-8')))
    except Exception as exc:  # noqa: BLE001 - every failure must reach the owner as a question
        print(f'error: {type(exc).__name__}', file=sys.stderr)
        return EXIT_USAGE
    finally:
        signal.alarm(0)
    return EXIT_OK


if __name__ == '__main__':
    sys.exit(main())
