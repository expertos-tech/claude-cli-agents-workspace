"""The root guard of the maintenance: the git flow developer -> qa -> main held for a Claude Code session of this
repository, at its root and in its work clones (.work/clones/<work>/claude-cli-agents-workspace), with the product's own
logic: the line reader of workspace/scripts/guard-bash.py and the flow guard workspace/scripts/guard_flow.py, read with
this repository's paths. No hook is installed in the root's .git (git-flow A-12): the root is held by this guard, the
facade scripts/facade/git and the hooks scripts/caw-work.sh writes into each clone.

- bash (PreToolUse, Bash): denies, on the line, what the product's guard denies for the git flow: git commit, push,
  merge or pull that skip the hooks, a command that could run a hooked one (an alias, an unknown subcommand) and
  takes its hooks folder from the line or a file it includes (the product's hooks_verdict), and a git config of the
  global hooks, anywhere; in a work clone, a git command
  that would move a permanent branch (developer, qa, main) or a tag, a subcommand the flow guard does not judge, and a
  git config of the clone's record (the product's: branch.<name>.<record key>, release.<key>, the older aiwp.*; the
  maintenance's: its record keys tag and heldfrom, the older caw.*); at the root, a git command that would move qa
  or main or make, move or push a tag, by the product's flow guard with developer free and by the component
  flow-verdict (components/scripts/flow-verdict, the rules scripts/lib/root-verdict.json: developer only), either one
  refusing: they move only by the publications of /caw-promote and /caw-bugfix (bash scripts/caw-work.sh promote,
  prove, bugfix). developer moves at the root only by /caw-merge (its fast-forward and its push, which asks the
  owner) and by those publications; every move of the index of maintainers/ is a commit of a work branch (bash
  scripts/caw-work.sh), never at the root. Anywhere: bash scripts/caw-work.sh record <work> with a key=value word (the
  product's record_write_verdict); asks, as the product does (components_verdict), for a line that sets
  AIWP_COMPONENTS, AIWP_SECRETS_CMD or FLOW_SCRIPTS. Also anywhere: git's own program run by
  its file, a write of the hooks or configuration of a clone, a change of CLAUDECODE or CLAUDE_CODE_SESSION_ID, a write
  under .history/merge-orders/ of the root and a line that may run scripts/caw-order.py (the owner's orders of
  /caw-promote and /caw-bugfix), and a write under .work/cache/ of the main root, of this checkout or any folder of
  that name (the bytecode the hooks run, the product's run-cached.py). Asks when it cannot read a line that names
  git, and, with the product's rule (guard-bash.py hidden_verdict), for a hidden git, a line whose configuration can
  run a command it does not show, that no verdict of its plain form refused, at the root (the core), in a repository
  it cannot tell and on another machine; in a work clone, under tmp/ or in any other repository it is silent. An
  alias the line defines wins over the repository's, as in git. Anything else: silent, the permission mode decides.
- write (PreToolUse, Write|Edit|NotebookEdit): denies a path inside a .git folder or a .work/cache/ folder, and one
  under .history/merge-orders/ of the root.
- facade <real-git> [<git arguments>...]: the check of scripts/facade/git, for a command from a session (CLAUDECODE set,
  or Claude Code among the processes above it, or that cannot be told): in a work clone, the moves the bash guard
  reads on the line, what a script builds included, but a push to a scratch destination inside the clone's own tmp/
  (the throwaway repository of tests/test-install.sh, which its pre-push still guards); at the root, a move of qa,
  main or a tag (developer is free there, as on the line), but a git run by a publication of the flow's command,
  scripts/caw-work.sh of the main root (promote, prove, bugfix, qa) through its components, components/scripts of the
  main root, told by the process tree (the product's command_owned, given that command and that folder); anywhere,
  what takes the hooks of the clones away. Anything else passes.
- session-env (SessionStart): puts scripts/facade first on the PATH of the session through the component session-env
  (components/scripts/session-env of the main root), and writes AIWP_COMPONENTS=<main root>/components/scripts, the
  components bash scripts/caw-work.sh runs, each once per CLAUDE_ENV_FILE.

A speed bump with the owner behind it, not a sandbox (the product's guard-bash.py says the same): text a shell builds at
run time is not seen on the line; the facade and the hooks of the clones hold the same locks at run time.

The hooks of .claude/settings.json run bash and write through bash scripts/caw-guard.sh, which asks when this script
fails.

Usage: python3 -I -B scripts/caw-guard.py bash|write          (the hook JSON on stdin)
       python3 -I -B scripts/caw-guard.py facade <real-git> [<git arguments>...]
       python3 -I -B scripts/caw-guard.py session-env      (the SessionStart hook JSON on stdin, read and ignored)
       python3 -I -B scripts/caw-guard.py --help
bash, write: prints the hook decision JSON (deny or ask), or nothing; exit 0; 1 when it cannot judge (input it cannot
read, an internal error, out of time; its hook command scripts/caw-guard.sh then asks). facade: exit 0, the command may
run; 1, refused, one line on stderr ("git: refused: <why>"). session-env: exit 0, a warning on stderr when it cannot
write a line. Exit 2: a usage error.
Example: echo '{"tool_input": {"command": "git push origin v0.2.0"}, "cwd": "."}' \\
           | python3 -I -B scripts/caw-guard.py bash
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
COMMON_FILE = os.path.join(HERE, 'lib', 'caw_common.py')
ORDER_SCRIPT = 'caw-order.py'
FACADE = os.path.join(ROOT, 'scripts', 'facade')
COMPONENTS = os.path.join('components', 'scripts')
SESSION_ENV = os.path.join('session-env', 'session-env.py')
FLOW_VERDICT = os.path.join('flow-verdict', 'flow-verdict.py')
ROOT_RULES = os.path.join(HERE, 'lib', 'root-verdict.json')
ENTRY = 'caw-work.sh'
COMPONENTS_MARKER = '# caw: the components of the maintenance (scripts/caw-guard.py session-env)'
# The record of a work clone beyond the product's (guard_flow CLONE_KEYS, CLONE_SECTIONS): the maintenance profile's
# own record keys (record_keys of components/scripts/aiwp-cmds/profiles/maintenance.json beyond the product's
# RECORD_KEYS: tag, heldfrom), under the branch and under release, and the older caw.* it adopts. Never the upstream
# (branch.<name>.remote, .merge).
MAINTENANCE_KEYS = r'^(caw(\..*)?|branch\..+\.(tag|heldfrom)|release\.(tag|heldfrom))$'
MAINTENANCE_SECTIONS = r'^caw$'
GIT_WORD = re.compile(r'(?<![\w.-])git(?![\w-])')
EXIT_OK, EXIT_REFUSED, EXIT_USAGE = 0, 1, 2

ORDERS_REASON = (
    'Refused: this line writes, moves, deletes or links .history/merge-orders/ of the root, where the '
    'UserPromptSubmit hook records the /caw-promote and /caw-bugfix the owner typed, or runs scripts/caw-order.py, '
    "which writes it. A promotion or a fix of qa or main is the owner's order: offer /caw-promote, or /caw-bugfix "
    '--merge for the publication of a fix.'
)
SESSION_REASON = (
    'Refused: this line sets, unsets or clears CLAUDECODE or CLAUDE_CODE_SESSION_ID, which tell the scripts of the '
    'flow whose session runs them and the facade that a session runs git. Run the command without it.'
)
CLONE_GIT_REASON = (
    'Refused: this line writes, moves or deletes the hooks or the configuration of a work clone (.git/hooks/, '
    '.git/config), which hold the locks of the git flow and the secret scan of what leaves before each push; only '
    'bash scripts/caw-work.sh open writes them. Change the files of the clone and commit them.'
)
CONFIG_CLONE_REASON = (
    'the record of a work clone (branch.<name>.*, the older caw.*) is written only by bash scripts/caw-work.sh, and '
    "the clone's hooks read its branch, base and kind there; read it with bash scripts/caw-work.sh record <work>, and "
    'work on the branch the clone was opened with'
)
RECORD_WRITE_REASON = (
    'Refused: caw-work.sh record with key=value writes the record of a work branch (its base, its scan of what '
    'leaves), which only the commands that own it write; read it with bash scripts/caw-work.sh record <work> '
    '[<key>...].'
)
COMPONENTS_REASON = (
    'this line sets AIWP_COMPONENTS, which picks the code bash scripts/caw-work.sh and the hooks it wrote run; the '
    'session start writes it (scripts/caw-guard.py session-env), a terminal exports it'
)
ROOT_HINT = (
    ' At the root, qa, main and the tags move only by the scripts of /caw-promote and /caw-bugfix --merge (bash '
    "scripts/caw-work.sh promote, bugfix, down), on the owner's order."
)


def load(name, path):
    """Loads a Python file of this repository as a module of this process."""
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# The shared helpers of the maintenance (scripts/lib/caw_common.py): the main root of a work clone, and the product's
# guard-bash.py it loads, the one this guard reads.
COMMON = load('caw_common', COMMON_FILE)
GUARD = COMMON.product_guard()
FLOW = GUARD.FLOW


def main_root(root):
    """Returns the main repository root of <root>: the root that holds it when <root> is a work clone
    (<main>/.work/clones/<work>/claude-cli-agents-workspace, a session started there), else <root>; the one rule of
    scripts/lib/caw_common.py, which scripts/caw-order.py reads through this name."""
    return COMMON.main_root(root)


def either(product, maintenance):
    """Returns one pattern matching what the product's compiled pattern or the maintenance's text matches, both
    anchored: the product's protection kept whole, the maintenance's added, never one in place of the other."""
    return re.compile(f'(?:{product.pattern})|(?:{maintenance})')


def adapt_to_the_maintenance():
    """Reads the product's guard with this repository's names: the order script is scripts/caw-order.py, and the record
    of a clone is the product's (branch.<name>.*, release.*, aiwp.*) and the maintenance's (MAINTENANCE_KEYS,
    MAINTENANCE_SECTIONS); each reason names what the maintenance does. Only this process's copy of the modules
    changes."""
    GUARD.ORDER_SCRIPT = ORDER_SCRIPT
    FLOW.CLONE_KEYS = either(FLOW.CLONE_KEYS, MAINTENANCE_KEYS)
    FLOW.CLONE_SECTIONS = either(FLOW.CLONE_SECTIONS, MAINTENANCE_SECTIONS)
    FLOW.CONFIG_CLONE_REASON = CONFIG_CLONE_REASON


adapt_to_the_maintenance()


@contextlib.contextmanager
def developer_free():
    """While judging the root repository: developer is no permanent branch, since it moves there by /caw-merge (its
    fast-forward and its push, which asks the owner) and by the scripts of the git flow; qa, main, master and the tags
    stay locked."""
    original = FLOW.Flow.__dict__['permanents']
    locked = FLOW.Flow.permanents() - {'developer'}
    FLOW.Flow.permanents = classmethod(lambda cls: set(locked))
    try:
        yield
    finally:
        FLOW.Flow.permanents = original


def emit(decision, reason):
    """Prints the PreToolUse decision, the product's commands named as the maintenance's (/merge is /caw-merge)."""
    reason = COMMON.product_commands(reason)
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


def record_verdict(argv):
    """Returns ('deny', RECORD_WRITE_REASON) for bash scripts/caw-work.sh record <work> with a key=value word, called
    directly, by a shell or by source (the product's aiwp_script given this entry's name, its aiwp_words and
    record_write_verdict); else None."""
    found = GUARD.aiwp_script(argv, script=ENTRY)
    if found is None or not GUARD.record_write_verdict(GUARD.aiwp_words(found[1])[0]):
        return None
    return 'deny', RECORD_WRITE_REASON


def components_verdict(entry):
    """Returns ('ask', reason) for one command that sets AIWP_COMPONENTS, AIWP_SECRETS_CMD or FLOW_SCRIPTS, as the
    product asks (guard-bash.py components_verdict), AIWP_COMPONENTS in the maintenance's words; else None."""
    found = GUARD.components_verdict(entry)
    if found and found[1] == GUARD.COMPONENTS_REASON:
        return 'ask', COMPONENTS_REASON
    return found


def verdict_line(parts):
    """Returns one git command as the component flow-verdict reads a line: git, the configuration the line sets for
    itself (-c key=value, its aliases among it; a value it cannot read left out), the subcommand and its arguments;
    the folder is given apart, so no -C, --git-dir or --work-tree."""
    words = ['git']
    for key, value in parts['settings']:
        if value is not None:
            words += ['-c', f'{key}={value}']
    return shlex.join(words + [parts['sub'], *parts['args']])


def components_root_verdict(parts, folder, run, root=ROOT):
    """Returns the reasons the component flow-verdict (components/scripts/flow-verdict of <root>, the checkout this
    guard runs from, as its guard-bash.py) refuses one git command of the root for, or None: the permanent branches
    are the product's (git-flow.json, guard_flow Flow.permanents, handed on the standard input), the rules
    scripts/lib/root-verdict.json (the ordinary moves of developer allowed; its forced, deleting, renaming or rewriting
    moves and every other permanent branch and tag refused), the kind root. A verdict it cannot give (exit 2: no
    repository there, an input it refuses) is left to the product's flow guard, which judged the command first."""
    table = json.dumps({'permanent': sorted(FLOW.Flow.permanents())})
    command = [
        sys.executable, '-I', '-B', os.path.join(root, COMPONENTS, FLOW_VERDICT), folder, '--table', '/dev/stdin',
        '--rules', ROOT_RULES, '--kind', 'root', '--json', '--line', verdict_line(parts),
    ]  # fmt: skip
    done = run(command, input=table, capture_output=True, text=True, check=False)
    if done.returncode != EXIT_REFUSED:
        return None
    reasons = json.loads(done.stdout).get('reasons') or ['the component flow-verdict refused it']
    return '; '.join(reason.rstrip('.') for reason in reasons[:3])


def plain_verdict(parts, folder, main, run, switched):
    """Returns ('deny', reason) for one git command of the line, or None, whatever it hides: hooks skipped or taken by
    the line anywhere; in a work clone the product's flow guard (guard-bash.py flow_verdict); at the root the same
    with developer free (its kind core), then the component flow-verdict (components_root_verdict), either one
    refusing."""
    sub, args = parts['sub'], parts['args']
    if not sub or GUARD.HELP_OPTIONS & set(args) or '-h' in args:
        return None
    hooks = GUARD.hooks_verdict(parts, folder, run)
    skipped = FLOW.skips_hooks(sub, args) or (hooks and hooks[1])
    if skipped:
        return 'deny', 'Refused: ' + skipped.rstrip('.') + '.'
    if GUARD.git_reads(sub, args):
        return None
    if folder is None or '$' in parts['git_dir'] + parts['work_tree']:
        return None
    kind = GUARD.repo_kind(run, main, folder)
    if kind == 'clone':
        return GUARD.flow_verdict(parts, folder, main, run, switched)
    if kind != 'core':
        return None
    with developer_free():
        found = GUARD.flow_verdict(parts, folder, main, run, switched, kinds=('core',))
    if found:
        return found[0], found[1] + ROOT_HINT
    reasons = components_root_verdict(parts, folder, run)
    return ('deny', 'Refused: ' + reasons + '.' + ROOT_HINT) if reasons else None


def git_verdict(entry, main, run, switched):
    """Returns ('deny' | 'ask', reason) for one git command of the line, or None: the verdicts of its plain form
    first (plain_verdict), then the product's question of a hidden git (guard-bash.py hidden_verdict), with the main
    root as the core; git run on another machine, container or user gets only that question."""
    parts = GUARD.git_parts(entry['argv'], entry['env'])
    if entry['remote']:
        return GUARD.hidden_verdict(parts, None, remote=True)
    folder = GUARD.repo_folder(parts, entry['folder'])
    folder = None if folder and '$' in folder else folder
    found = plain_verdict(parts, folder, main, run, switched)
    return found or GUARD.hidden_ask(parts, folder, main, run, GUARD.git_start(parts, entry['folder']))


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
        found = protection(entry, main, len(entries) == 1, root) or record_verdict(entry['argv'])
        if not found and os.path.basename(entry['argv'][0]) == 'git':
            found = git_verdict(entry, main, run, switched)
        if found and found[0] == 'deny':
            emit(*found)
            return
        if found:
            asks.append(found[1])
        picked = components_verdict(entry)
        if picked:
            asks.append(picked[1])
    if asks:
        emit('ask', 'Confirm before running: ' + '; '.join(reason.rstrip('.') for reason in asks[:3]) + '.')


def write_verdict(data, root=ROOT):
    """Returns why a Write, Edit or NotebookEdit is refused: a path inside a .git folder or a .work/cache/ folder (the
    product's write guard), or under .history/merge-orders/ of the main root; else None."""
    reason = FLOW.write_verdict(data)
    if reason:
        return reason
    orders = os.path.join(os.path.realpath(main_root(root)), GUARD.MERGE_ORDERS)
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


def root_verdict(real, args, cwd, main, run=subprocess.run, in_session=None, owned=None, env=None):
    """Returns why the facade refuses a git command of a session in the root repository of <main>, or None: a move of
    qa, main or a tag (developer free, developer_free), an alias the line defines followed first (env: the
    environment, for its GIT_CONFIG_* and --config-env), unless the git runs for a publication of the maintenance's
    entry of <main> (scripts/caw-work.sh, or tests/caw-work.sh of a <main> that predates the move: caw_common entry)
    through its components, components/scripts of <main> (owned: None asks the product's command_owned, given
    that command and that folder). in_session: asked only for a move (None: a session's)."""
    location, _keys, sub, rest = FLOW.split_global(args)
    if not sub or FLOW.asks_help(sub, rest) or sub in FLOW.NEVER_MOVES:
        return None
    settings = FLOW.line_settings(args, env or {})
    repo = FLOW.GitReader([real, *location], FLOW.facade_folder(location, cwd), run, settings=settings)
    if repo.common_dir() != os.path.realpath(os.path.join(main, '.git')):
        return None
    with developer_free():
        reason = FLOW.verdict(sub, rest, repo)
    if not reason or (in_session is not None and not in_session()):
        return None
    script = os.path.realpath(COMMON.entry(main) or os.path.join(main, 'scripts', ENTRY))
    places = [os.path.join(main, COMPONENTS)]
    if owned() if owned is not None else FLOW.command_owned(main, wrapper=script, places=places):
        return None
    return reason.rstrip('.') + '.' + ROOT_HINT


def cmd_facade(argv, root=ROOT):
    """Judges one git command for scripts/facade/git; returns the exit code."""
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
        reason = root_verdict(argv[0], argv[1:], os.getcwd(), main, in_session=in_session, env=env)
    if reason:
        print(f'git: refused: {reason}', file=sys.stderr)
        return EXIT_REFUSED
    return EXIT_OK


def session_env_facade(target, facade, components, run=subprocess.run):
    """Puts the facade first on PATH through the component session-env of <components> (its line written once per
    file); a warning on stderr when it does not, never a failure."""
    script = os.path.join(components, SESSION_ENV)
    if not os.path.isfile(script):
        print(f"warning: the component session-env is missing ({script}): the session's git runs without the facade",
              file=sys.stderr)  # fmt: skip
        return
    command = [sys.executable, '-I', '-B', script, '--facade', facade, '--env-file', target]
    done = run(command, capture_output=True, text=True, stdin=subprocess.DEVNULL, check=False)
    if done.returncode != EXIT_OK:
        why = (done.stderr.strip().splitlines() or [f'exit {done.returncode}'])[-1]
        print(f"warning: the session's git runs without the facade: {why}", file=sys.stderr)


def session_env_components(target, components):
    """Appends export AIWP_COMPONENTS=<components> to the environment file once (its marker line before it); a
    warning on stderr when it cannot read or write the file, never a failure."""
    try:
        with open(target, encoding='utf-8') as handle:
            if COMPONENTS_MARKER in handle.read().splitlines():
                return
    except FileNotFoundError:
        pass
    except (OSError, UnicodeDecodeError):
        print('warning: could not read CLAUDE_ENV_FILE: AIWP_COMPONENTS is not set for the session', file=sys.stderr)
        return
    try:
        with open(target, 'a', encoding='utf-8') as handle:
            handle.write(f'{COMPONENTS_MARKER}\nexport AIWP_COMPONENTS={shlex.quote(components)}\n')
    except OSError:
        print('warning: could not write CLAUDE_ENV_FILE: AIWP_COMPONENTS is not set for the session', file=sys.stderr)


def cmd_session_env(facade=FACADE, root=ROOT):
    """Writes into CLAUDE_ENV_FILE, which Claude Code sources before each command of the session and recreates on
    startup, clear and resume: scripts/facade of this checkout first on PATH, through the component session-env of the
    main root (session_env_facade), and AIWP_COMPONENTS, the components folder of the main root, given from the root
    this hook knows (session_env_components); each once per file. Never fails the session start."""
    with contextlib.suppress(OSError, ValueError):
        sys.stdin.read()
    target = os.environ.get('CLAUDE_ENV_FILE', '')
    if not target:
        return EXIT_OK
    components = os.path.join(os.path.realpath(main_root(root)), COMPONENTS)
    session_env_facade(target, facade, components)
    session_env_components(target, components)
    return EXIT_OK


def out_of_time(signum, frame):
    """Signal handler: the hook passed its time budget."""
    raise TimeoutError('out of time')


def main(argv=None):
    """Runs one command; returns the exit code. A hook that cannot judge exits 1 with the exception type, which its
    hook command turns into a question; 2 stays for a usage error."""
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
        try:
            return cmd_session_env()
        except Exception as exc:  # noqa: BLE001 - the session start never fails on this hook
            print(f'warning: the session environment was not written ({type(exc).__name__})', file=sys.stderr)
            return EXIT_OK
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
        return EXIT_REFUSED
    finally:
        signal.alarm(0)
    return EXIT_OK


if __name__ == '__main__':
    sys.exit(main())
