"""The place of the flow's own scripts given to the new command, in the throwaway workspace of a scenario: the parity's
stand-in of the recognition the switch brings (aiwp-cmds-switch), never the product's.

The git facade of a workspace passes, in a repository of projects/, a git run by scripts/aiwp-gate.sh or
scripts/aiwp-flow.sh, told by the process tree (guard_flow.py flow_owned); everything else it judges the same for
every caller. The new command runs its git from its own programs (bash aiwp-cmds.sh, its lib/, the publication.py of
its components), a tree flow_owned does not read. _flow-owner puts into the copy of guard_flow.py in the workspace one
more owner, no wider: a git whose caller (or the timeout that runs it, then that timeout's caller) is a program of the
lab's command or components, up a chain of such programs that reaches bash running the lab's aiwp-cmds.sh. The same
verdict, the same place (projects/ only, after the hooks and the verdict of the command), only that owner more. A run
of the old command never runs the lab's programs, so the owner is never met there: the change acts in both variants
and changes only the new one."""

import os

# The line of guard_flow.py that asks whether a git in projects/ is the flow's.
DECIDES = '    if owned() if owned is not None else flow_owned(flow_scripts(root)):\n'
OWNED = '    if owned() if owned is not None else (flow_owned(flow_scripts(root)) or parity_owned()):\n'
BEFORE = '\ndef cmd_facade(argv):\n'
OWNER = '''
PARITY_COMMAND = @COMMAND@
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
    for _ in range(MAX_CHAIN):
        script = parity_script(info) if info is not None else None
        if script is None or not any(script.startswith(place + os.sep) for place in PARITY_PLACES):
            return False
        if script == PARITY_COMMAND and os.path.basename(info.exe).startswith('bash'):
            return True
        info = read(info.ppid) if info.ppid > 1 else None
    return False

'''


class Wrong(Exception):
    """A guard_flow.py the owner cannot be put into."""


def patched(text, command, components):
    """The text of guard_flow.py with the owner of the lab's command; raises Wrong when its lines are not there once."""
    for line in (DECIDES, BEFORE):
        if text.count(line) != 1:
            raise Wrong(f'guard_flow.py holds {text.count(line)} times, not once: {line.strip()}')
    places = [os.path.realpath(command), os.path.realpath(components)]
    owner = OWNER.replace('@COMMAND@', repr(os.path.join(places[0], 'aiwp-cmds.sh'))).replace('@PLACES@', repr(places))
    return text.replace(DECIDES, OWNED).replace(BEFORE, owner + BEFORE)


def put(root, command, components):
    """Puts the owner into <root>/scripts/guard_flow.py; returns the exit code."""
    path = os.path.join(root, 'scripts', 'guard_flow.py')
    try:
        with open(path, encoding='utf-8') as handle:
            text = handle.read()
        text = patched(text, command, components)
    except (OSError, Wrong) as error:
        print(f'parity: the owner of the new command cannot be put into {path}: {error}', flush=True)
        return 1
    with open(path, 'w', encoding='utf-8') as handle:
        handle.write(text)
    return 0
