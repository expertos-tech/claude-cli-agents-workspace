"""The question format check of AskUserQuestion at the maintenance root: where it is installed, chosen once per clone.

The hook is the product's, workspace/scripts/ask-question-format.py of the tree holding this script; this script only
maps and delegates, never builds or checks a question itself. Questions are asked through /caw-question, which runs
the product's `build` (python3 -I -B workspace/scripts/ask-question-format.py build), so the same spec gives the same
text as /question. The maintainer chooses once where the check runs, and the choice lives in
.claude/ask-question-format.local of the repository root (git ignores it; a session started in a work clone,
<root>/.work/clones/<work>/claude-cli-agents-workspace as scripts/lib/caw_common.py tells it, reads and writes the main
root's):
  root     sessions started in this repository and its work clones: this script runs the product's check, its
           refusal naming /caw-question;
  global   the user settings of the machine ($CLAUDE_CONFIG_DIR, else ~/.claude): a copy of the hook in hooks/ (a
           different file already there is kept once as hooks/ask-question-format.py.bak) and its registrations in
           settings.json, read from the product's workspace/rules/agents/settings.json (today only the check: each
           event, matcher, mode and timeout as the product registers it, only the command's path the copy's), every
           other key kept (a backup settings.json.bak.ask-question-format is written once, and only when a
           registration is added); a registration of an older version already there (context, remind) is kept, and
           the updated copy is quiet for it; the copy's refusal names the skill of the session's project
           (/caw-question here), none outside a workspace or this repository. This script then stays quiet at the
           root, so each call is checked once.

Usage:
  python3 -I -B scripts/caw-ask-question-format.py context|remind|check   the hook (JSON on stdin), registered in
        .claude/settings.json (context and check; remind stays quiet for an older registration): with no choice
        recorded, `context` tells the session to ask the maintainer first (right after the preferred-language
        question of scripts/caw-language.py when that one is asked), through /caw-question as a decision; with `root`,
        each mode runs the product hook (context and remind print nothing); with `global`, nothing (the user
        settings' copy acts), but `context` says so when that copy is missing or differs from
        workspace/scripts/ask-question-format.py of the main root (outdated).
  python3 -I -B scripts/caw-ask-question-format.py set root|global   records the choice; `global` installs first and
        records only when the install worked.
  python3 -I -B scripts/caw-ask-question-format.py show   prints the choice and where it is recorded.

A hook mode never breaks a session: any failure prints nothing and exits 0. `set` and `show`: 0 done, 1 failed, 2 a
usage error.

Examples:
  python3 -I -B scripts/caw-ask-question-format.py show
  python3 -I -B scripts/caw-ask-question-format.py set global
"""

import importlib.util
import json
import os
import shlex
import sys
import tempfile

CHOICE_FILE = os.path.join('.claude', 'ask-question-format.local')
CHOICES = ('root', 'global')
PRODUCT_HOOK = os.path.join('workspace', 'scripts', 'ask-question-format.py')
HOOK_NAME = 'ask-question-format.py'
BACKUP_SUFFIX = '.bak.ask-question-format'
COMMON = os.path.join('scripts', 'lib', 'caw_common.py')
# The product's registrations of the hook (an installed workspace's settings), read for the user settings.
PRODUCT_SETTINGS = os.path.join('workspace', 'rules', 'agents', 'settings.json')
GLOBAL_COMMAND = 'python3 -I -B "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/hooks/ask-question-format.py" '
MODES = ('context', 'remind', 'check')
SKILL = '/caw-question'  # the question skill of the maintenance root, named by the check's refusal
MAX_READ = 1_000_000

ASK = """Question format of AskUserQuestion (scripts/caw-ask-question-format.py): this clone has not chosen where the \
check of the question format is installed. In your first reply, ask it right after the preferred-language question of \
scripts/caw-language.py when that one is asked, otherwise first, before anything else, even before the task the \
maintainer asked for: ask it through /caw-question, as a decision in the maintainer's preferred language, with two \
alternatives:
- Root: only at this repository root; sessions started here and in its work clones get the check, and nothing \
outside the repository changes.
- Global: in the user settings of this machine (a copy of workspace/scripts/ask-question-format.py in \
~/.claude/hooks/ and its check registered in ~/.claude/settings.json, every other setting kept): every Claude Code \
session of the machine gets the check.
Recommend Root, which changes nothing outside the repository, unless the maintainer wants the check everywhere. Then \
run `python3 -I -B scripts/caw-ask-question-format.py set root` or `... set global`, alone in its call, and say what \
it printed. It is recorded in {choice_file} and never asked again."""

GLOBAL_MISSING = (
    'Question format of AskUserQuestion (scripts/caw-ask-question-format.py): this clone chose `global`, but {hook} is '
    'missing, so no session gets the format. Tell the maintainer in one line; '
    '`python3 -I -B scripts/caw-ask-question-format.py set global` installs it again.'
)

GLOBAL_OUTDATED = (
    'Question format of AskUserQuestion (scripts/caw-ask-question-format.py): this clone chose `global`, but {hook} '
    'differs from {product}, so the global copy is outdated. Tell the maintainer in one line; '
    '`python3 -I -B scripts/caw-ask-question-format.py set global` updates it.'
)


def script_root():
    """The repository root that holds this script: the parent of its scripts/ folder."""
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main_root(root):
    """The main root of a work clone, else <root> itself: the one rule of scripts/lib/caw_common.py of the tree
    <root>."""
    spec = importlib.util.spec_from_file_location('caw_common', os.path.join(root, COMMON))
    common = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(common)
    return common.main_root(root)


def choice_path(root):
    """The file of the choice: .claude/ask-question-format.local of the main root."""
    return os.path.join(main_root(root), CHOICE_FILE)


def read_choice(root):
    """The recorded choice, `root` or `global`; None when missing, a link, unreadable or another value."""
    path = choice_path(root)
    try:
        if os.path.islink(path):
            return None
        with open(path, encoding='utf-8') as handle:
            value = handle.read(100).strip()
    except (OSError, UnicodeDecodeError):
        return None
    return value if value in CHOICES else None


def config_dir(environ):
    """The user config folder: $CLAUDE_CONFIG_DIR, else $HOME/.claude; None when neither is set."""
    config = environ.get('CLAUDE_CONFIG_DIR', '')
    if config:
        return config
    home = environ.get('HOME', '')
    return os.path.join(home, '.claude') if home else None


def load_product(root):
    """The product hook module of the tree <root>."""
    spec = importlib.util.spec_from_file_location('ask_question_format', os.path.join(root, PRODUCT_HOOK))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def drain(stream):
    """Reads and drops the hook JSON, so the writer never meets a closed pipe."""
    try:
        if stream is not None and not stream.isatty():
            stream.read(MAX_READ)
    except (OSError, ValueError, UnicodeDecodeError):
        pass


def emit_context(text):
    """Prints the SessionStart JSON with <text> as additional context."""
    payload = {'hookSpecificOutput': {'hookEventName': 'SessionStart', 'additionalContext': text}}
    sys.stdout.write(json.dumps(payload, ensure_ascii=False) + '\n')


def run_hook(mode, root, environ):
    """Runs a hook mode for the session: ask, delegate to the product hook, or stay quiet."""
    choice = read_choice(root)
    if choice == 'root':
        load_product(root).main([HOOK_NAME, mode], skill=SKILL)
        return
    drain(sys.stdin)
    if mode != 'context':
        return
    if choice is None:
        if not os.path.isfile(os.path.join(root, PRODUCT_HOOK)):
            return  # no product hook in this tree: nothing to choose for
        emit_context(ASK.format(choice_file=os.path.relpath(choice_path(root), root)))
        return
    config = config_dir(environ)
    hook = os.path.join(config, 'hooks', HOOK_NAME) if config else '~/.claude/hooks/' + HOOK_NAME
    if not config or not os.path.isfile(hook):
        emit_context(GLOBAL_MISSING.format(hook=hook))
        return
    product = os.path.join(main_root(root), PRODUCT_HOOK)
    if read_bytes(hook) != read_bytes(product):
        emit_context(GLOBAL_OUTDATED.format(hook=hook, product=product))


def read_bytes(path):
    """The content of <path> as bytes, at most MAX_READ * 10 of them."""
    with open(path, 'rb') as handle:
        return handle.read(MAX_READ * 10)


def write_atomic(path, data, mode):
    """Writes <data> (bytes) to <path> through a temporary file of its folder, so a reader never sees half of it."""
    folder = os.path.dirname(path)
    handle, temp = tempfile.mkstemp(prefix='.ask-question-format.', dir=folder)
    try:
        with os.fdopen(handle, 'wb') as out:
            out.write(data)
        os.chmod(temp, mode)
        os.replace(temp, path)
    except BaseException:
        if os.path.exists(temp):
            os.unlink(temp)
        raise


def registered(entries, name):
    """True when any hook command of the event's <entries> runs a file named <name>."""
    for entry in entries:
        for hook in (entry.get('hooks') or []) if isinstance(entry, dict) else []:
            command = hook.get('command') if isinstance(hook, dict) else None
            if isinstance(command, str) and f'hooks/{name}' in command:
                return True
    return False


def registrations(root):
    """The product's registrations of the hook, from workspace/rules/agents/settings.json of the tree <root>: one
    (event, matcher or None, the entry's hook with its command for the user settings' copy) per command that runs
    ask-question-format.py, its mode the command's last word; only the command's path changes. ValueError when the
    settings hold none, or a mode off context, remind, check."""
    path = os.path.join(root, PRODUCT_SETTINGS)
    with open(path, encoding='utf-8') as handle:
        data = json.loads(handle.read(MAX_READ))
    found = []
    for event, entries in ((data.get('hooks') or {}) if isinstance(data, dict) else {}).items():
        for entry in entries if isinstance(entries, list) else []:
            for hook in (entry.get('hooks') or []) if isinstance(entry, dict) else []:
                command = hook.get('command') if isinstance(hook, dict) else None
                if not isinstance(command, str) or f'/{HOOK_NAME}' not in command:
                    continue
                words = shlex.split(command)
                if not words or words[-1] not in MODES:
                    raise ValueError(f'{PRODUCT_SETTINGS}: a registration of {HOOK_NAME} with no mode: {command}')
                found.append((event, entry.get('matcher'), {**hook, 'command': GLOBAL_COMMAND + words[-1]}))
    if not found:
        raise ValueError(f'{PRODUCT_SETTINGS} registers no {HOOK_NAME}')
    return found


def register(settings_path, found):
    """Adds the registrations <found> (registrations) to the user settings, keeping every other key; returns the
    events added."""
    path = os.path.realpath(settings_path)
    data = {}
    mode = 0o600
    if os.path.exists(path):
        with open(path, encoding='utf-8') as handle:
            data = json.loads(handle.read())
        if not isinstance(data, dict):
            raise ValueError(f'{settings_path} is not a JSON object')
        mode = os.stat(path).st_mode & 0o777
    hooks = data.setdefault('hooks', {})
    if not isinstance(hooks, dict):
        raise ValueError(f'"hooks" of {settings_path} is not a JSON object')
    added = []
    for event, matcher, hook in found:
        entries = hooks.setdefault(event, [])
        if not isinstance(entries, list):
            raise ValueError(f'"hooks.{event}" of {settings_path} is not a list')
        if registered(entries, HOOK_NAME):
            continue
        entry = {'hooks': [hook]}
        if matcher:
            entry = {'matcher': matcher, **entry}
        entries.append(entry)
        added.append(event)
    if not added:
        return added
    backup = path + BACKUP_SUFFIX
    if os.path.exists(path) and not os.path.exists(backup):
        with open(path, 'rb') as src:
            write_atomic(backup, src.read(), mode)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    write_atomic(path, (json.dumps(data, indent=2, ensure_ascii=False) + '\n').encode('utf-8'), mode)
    return added


def install_global(root, environ, out):
    """Copies the product hook to <config>/hooks/ and registers it in <config>/settings.json."""
    config = config_dir(environ)
    if not config:
        raise OSError('neither CLAUDE_CONFIG_DIR nor HOME is set')
    found = registrations(root)
    with open(os.path.join(root, PRODUCT_HOOK), 'rb') as src:
        code = src.read()
    hooks_dir = os.path.join(config, 'hooks')
    os.makedirs(hooks_dir, exist_ok=True)
    target = os.path.join(hooks_dir, HOOK_NAME)
    current = None
    if os.path.isfile(target):
        with open(target, 'rb') as handle:
            current = handle.read()
    if current != code:
        backup = target + '.bak'
        if current is not None and not os.path.exists(backup):
            write_atomic(backup, current, 0o644)
            out.write(f'kept the previous copy: {backup}\n')
        write_atomic(target, code, 0o755)
        out.write(f'written: {target}\n')
    else:
        out.write(f'up to date: {target}\n')
    settings = os.path.join(config, 'settings.json')
    added = register(settings, found)
    out.write(f'registered in {settings}: {", ".join(added)}\n' if added else f'already registered: {settings}\n')


def set_choice(value, root, environ, out):
    """Records <value> as the choice of the clone, installing first for `global`."""
    if value == 'global':
        install_global(root, environ, out)
    path = choice_path(root)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if os.path.islink(path):
        os.unlink(path)
    write_atomic(path, (value + '\n').encode('utf-8'), 0o644)
    out.write(f'choice: {value} (recorded in {path})\n')
    config = config_dir(environ)
    if value == 'root' and config and os.path.isfile(os.path.join(config, 'hooks', HOOK_NAME)):
        out.write(
            f'note: {os.path.join(config, "hooks", HOOK_NAME)} also runs from the user settings; '
            "each moment acts once per session when both copies are the product's (set global updates it)\n"
        )


def main(argv, environ=None, root=None, out=None):
    """Runs the command of <argv> (the arguments after the script name); returns the exit code."""
    environ = os.environ if environ is None else environ
    root = script_root() if root is None else root
    out = sys.stdout if out is None else out
    if not argv or argv[0] in ('-h', '--help'):
        print(__doc__.strip(), file=out)
        return 0 if argv else 2
    command = argv[0]
    if command in ('context', 'remind', 'check') and len(argv) == 1:
        try:
            run_hook(command, root, environ)
        except Exception:  # noqa: BLE001 - a hook never breaks a session
            return 0
        return 0
    if command == 'show' and len(argv) == 1:
        try:
            out.write(f'choice: {read_choice(root) or "none"} ({choice_path(root)})\n')
        except Exception as error:  # noqa: BLE001 - the helper or the product cannot be loaded: say so
            print(f'error: the main root cannot be told ({type(error).__name__})', file=sys.stderr)
            return 1
        return 0
    if command == 'set' and len(argv) == 2 and argv[1] in CHOICES:
        try:
            set_choice(argv[1], root, environ, out)
        except (OSError, ValueError, UnicodeDecodeError, ImportError, AttributeError) as error:
            print(f'error: {error}; nothing recorded', file=sys.stderr)
            return 1
        return 0
    print('error: usage: context|remind|check | set root|global | show (see --help)', file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
