"""The place of the flow's own scripts given to the new command, in the throwaway workspace of a scenario: the parity's
stand-in of the recognition the switch brings (aiwp-cmds-switch), never the product's.

The git facade of a workspace passes, in a repository of projects/, a git run by scripts/aiwp-gate.sh or
scripts/aiwp-flow.sh, told by the process tree (guard_flow.py flow_owned); everything else it judges the same for
every caller. The new command runs its git from its own programs (bash aiwp-cmds.sh, its lib/, the publication.py of
its components), a tree flow_owned does not read. _flow-owner puts into the copy of guard_flow.py in the workspace one
more owner, no wider: a git whose caller (or the timeout that runs it, then that timeout's caller) is a program of the
lab's command or components, up a chain of such programs whose top is a program of the command (bash running its
aiwp-cmds.sh, or the lib/ program it became by exec), as the chain of aiwp-flow.sh is topped by that script. The same
verdict, the same place (projects/ only, after the hooks and the verdict of the command), only that owner more. A run
of the old command is left as its suite has it: _flow-owner acts in the new variant only. At the maintenance's root
the patched files are marked skip-worktree, so the root holds nothing uncommitted."""

import os
import subprocess

# The line of guard_flow.py that asks whether a git in projects/ is the flow's.
DECIDES = '    if owned() if owned is not None else flow_owned(flow_scripts(root)):\n'
OWNED = '    if owned() if owned is not None else (flow_owned(flow_scripts(root)) or parity_owned()):\n'
BEFORE = '\ndef cmd_facade(argv):\n'
OWNER = '''
PARITY_COMMAND = @COMMAND@  # the folder of the lab's new command
PARITY_PLACES = @PLACES@


def parity_script(info):
    """The real path of the script a bash or python process runs (its first argument that is no option), or None."""
    name = os.path.basename(info.exe)
    if not (name.startswith('bash') or name.startswith('python')):
        return None
    words = [word for word in info.args[1:] if not word.startswith('-')]
    if not words:
        return None
    path = words[0] if os.path.isabs(words[0]) or info.cwd is None else os.path.join(info.cwd, words[0])
    return os.path.realpath(path)


def parity_owned(read=read_process):
    """True when the git this facade judges runs for the lab's new command (parity runner, owner.py)."""
    facade = read(os.getppid())
    if facade is None:
        return False
    info = read(facade.ppid)
    if info is not None and runs_git(info):
        info = read(info.ppid)
    top = None
    for _ in range(MAX_CHAIN):
        script = parity_script(info) if info is not None else None
        if script is None or not any(script.startswith(place + os.sep) for place in PARITY_PLACES):
            return top is not None and top.startswith(PARITY_COMMAND + os.sep)
        top = script
        info = read(info.ppid) if info.ppid > 1 else None
    return False

'''


class Wrong(Exception):
    """A guard_flow.py the owner cannot be put into."""


def patched(text, command, components):
    """The text of guard_flow.py with the owner of the lab's command (as it is when it holds it already); raises Wrong
    when its lines are not there once."""
    if OWNED in text:
        return text
    for line in (DECIDES, BEFORE):
        if text.count(line) != 1:
            raise Wrong(f'guard_flow.py holds {text.count(line)} times, not once: {line.strip()}')
    places = [os.path.realpath(command), os.path.realpath(components)]
    owner = OWNER.replace('@COMMAND@', repr(places[0])).replace('@PLACES@', repr(places))
    return text.replace(DECIDES, OWNED).replace(BEFORE, owner + BEFORE)


# The line of the maintenance's root guard (tests/caw-guard.py) that asks the product's flow_owned of its caw-work.sh.
ROOT_DECIDES = '    if owned() if owned is not None else FLOW.flow_owned([script]):\n'
ROOT_OWNED = '    if owned() if owned is not None else (FLOW.flow_owned([script]) or FLOW.parity_owned()):\n'


def changed_file(path, change):
    """Rewrites a file by change (its text to the new one); raises OSError or Wrong."""
    with open(path, encoding='utf-8') as handle:
        text = change(handle.read())
    with open(path, 'w', encoding='utf-8') as handle:
        handle.write(text)


def root_patched(text):
    """The text of tests/caw-guard.py asking the owner after flow_owned; raises Wrong when its line is not there
    once."""
    if ROOT_OWNED in text:
        return text
    if text.count(ROOT_DECIDES) != 1:
        raise Wrong(f'caw-guard.py holds {text.count(ROOT_DECIDES)} times, not once: {ROOT_DECIDES.strip()}')
    return text.replace(ROOT_DECIDES, ROOT_OWNED)


def put(root, command, components):
    """Puts the owner into the facade of a workspace (<root>/scripts/guard_flow.py) or of the maintenance's root (its
    tests/caw-guard.py, which asks the product's <root>/workspace/scripts/guard_flow.py); returns the exit code."""
    guard = os.path.join(root, 'tests', 'caw-guard.py')
    flow = os.path.join(root, 'workspace', 'scripts', 'guard_flow.py') if os.path.isfile(guard) else None
    flow = flow or os.path.join(root, 'scripts', 'guard_flow.py')
    try:
        changed_file(flow, lambda text: patched(text, command, components))
        if os.path.isfile(guard):
            changed_file(guard, root_patched)
            unseen(root, [guard, flow])
    except (OSError, Wrong) as error:
        print(f'parity: the owner of the new command cannot be put into the facade of {root}: {error}', flush=True)
        return 1
    return 0


def unseen(root, paths):
    """Marks the files patched in a git repository root skip-worktree, so the root holds nothing uncommitted for the
    commands that check it (the patch is the runner's, not a change of the scenario); a file git does not track is
    left as it is. Raises Wrong when git refuses."""
    for path in paths:
        rel = os.path.relpath(path, root)
        tracked = subprocess.run(['git', '-C', root, 'ls-files', '--error-unmatch', '--', rel], capture_output=True,
                                 text=True, check=False)  # fmt: skip
        if tracked.returncode != 0:
            continue
        done = subprocess.run(['git', '-C', root, 'update-index', '--skip-worktree', '--', rel], capture_output=True,
                              text=True, check=False)  # fmt: skip
        if done.returncode != 0:
            raise Wrong(f'git update-index --skip-worktree {rel}: {done.stderr.strip()}')
