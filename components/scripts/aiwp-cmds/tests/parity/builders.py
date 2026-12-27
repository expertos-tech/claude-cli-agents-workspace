"""What a builder of a suite (a function that makes the repositories of a case) depends on and leaves in the shell: the
key of a call, the text that sets again what a run of it set, and whether a run may be kept at all. A dump is what
parity_world_dump of suite.py printed: NUL-separated records, "v", a variable name and what declare -p says of it, then
"pwd", "functions" (declare -f), "traps" (trap -p), "shopt" (shopt -p), "set" (set +o) and "umask", each with its
text."""

import hashlib
import json
import re

# Bash's own variables that change by themselves, read by nothing a builder makes.
VOLATILE = {'RANDOM', 'SECONDS', 'LINENO', 'BASHPID', 'SRANDOM', 'FUNCNAME', 'PIPESTATUS', '_', 'PWD', 'OLDPWD',
            'DIRSTACK'}  # fmt: skip
VOLATILE_PREFIXES = ('BASH_', 'EPOCH', 'PARITY_', 'parity_')
# The environment of a call that differs from case to case and decides nothing a builder makes.
UNKEYED = {'PWD', 'OLDPWD', 'SHLVL', '_', 'PARITY_RUN', 'PARITY_INSIDE'}
SECTIONS = ('pwd', 'functions', 'traps', 'shopt', 'set', 'umask')
DECLARED = re.compile(r'declare -(\S+) ([A-Za-z_][A-Za-z0-9_]*)(?:=(.*))?\Z', re.S)
FUNCTION_START = re.compile(r'^(\S+) \(\) $', re.M)
KEPT_FLAGS = set('-xa')


def volatile(name):
    """Whether a variable is one bash changes by itself (or the harness's own)."""
    return name in VOLATILE or name.startswith(VOLATILE_PREFIXES)


def parse(data):
    """{"vars": {name: (flags, value or None)}, <section>: text} of a dump (bytes)."""
    parts = data.decode('utf-8', 'surrogateescape').split('\0')
    found = {'vars': {}, **{name: '' for name in SECTIONS}}
    at = 0
    while at < len(parts) - 1:
        kind = parts[at]
        if kind == 'v' and at + 2 < len(parts):
            declared = DECLARED.match(parts[at + 2].rstrip('\n'))
            if declared:
                found['vars'][parts[at + 1]] = (declared.group(1), declared.group(3))
            at += 3
            continue
        if kind in SECTIONS:
            found[kind] = parts[at + 1]
        at += 2
    return found


def function_texts(text):
    """{name: definition} of the output of declare -f."""
    starts = list(FUNCTION_START.finditer(text))
    return {
        one.group(1): text[one.start() : starts[n + 1].start() if n + 1 < len(starts) else len(text)].rstrip('\n')
        for n, one in enumerate(starts)
    }


def key(facts):
    """The key of a call: a digest of the JSON of its facts (format, area, builder, arguments, static, tree, vars, env,
    cwd, day)."""
    return hashlib.sha256(json.dumps(facts, sort_keys=True).encode()).hexdigest()[:16]


def keyed_vars(dump, names):
    """{name: declare -p text} of the set variables of a dump named in names, but the volatile ones."""
    return {
        name: [flags, value]
        for name, (flags, value) in sorted(dump['vars'].items())
        if name in names and not volatile(name)
    }


def keyed_env(environ):
    """The exported environment of a call, but what differs from case to case."""
    return {name: value for name, value in sorted(environ.items()) if name not in UNKEYED}


def changed_vars(before, after):
    """[(name, before or None, after or None)] of the variables a run set, exported, changed or unset."""
    names = sorted(set(before['vars']) | set(after['vars']))
    return [
        (name, before['vars'].get(name), after['vars'].get(name))
        for name in names
        if not volatile(name) and before['vars'].get(name) != after['vars'].get(name)
    ]


def keepable(before, after, recorded):
    """None when a run of a builder may be kept and replayed, else why not: it recorded a call (it ran the command
    under test, or a helper the harness notes), changed a trap, a shell option or the umask, or set a variable with an
    attribute a plain assignment cannot give again (readonly, integer, associative, a name reference...)."""
    if recorded:
        return 'it ran a call the harness records'
    if before['traps'] != after['traps']:
        return 'it changed a trap'
    for section in ('shopt', 'set', 'umask'):
        if before[section] != after[section]:
            return f'it changed the shell ({section})'
    for name, _old, new in changed_vars(before, after):
        if new is not None and not set(new[0]) <= KEPT_FLAGS:
            return f'it set {name} with declare -{new[0]}'
    return None


def replay(before, after, rc):
    """The shell text that sets again what a run set: its folder, its variables (plain assignments, so a caller's local
    is set as the run set it), exports, unsets, its functions, and its exit code in parity_rc."""
    lines = []
    if after['pwd'] and after['pwd'] != before['pwd']:
        lines.append(f'cd -- {quoted(after["pwd"])} || parity_world_failed')
    for name, old, new in changed_vars(before, after):
        lines += variable_lines(name, old, new)
    old_functions, new_functions = function_texts(before['functions']), function_texts(after['functions'])
    for name, text in sorted(new_functions.items()):
        if old_functions.get(name) != text:
            lines.append(text)
    lines += [f'unset -f {name}' for name in sorted(set(old_functions) - set(new_functions))]
    lines.append(f'parity_rc={int(rc)}')
    return '\n'.join(lines) + '\n'


def variable_lines(name, old, new):
    """The lines that turn a variable from old to new ((flags, value or None), or None when not set)."""
    if new is None or new[1] is None:
        return [f'unset -v {name}'] if old is not None and old[1] is not None else []
    lines = []
    if old is not None and ('a' in old[0]) != ('a' in new[0]):
        lines.append(f'unset -v {name}')
    lines.append(f'{name}={new[1]}')
    was_exported = old is not None and 'x' in old[0]
    if 'x' in new[0] and not was_exported:
        lines.append(f'export {name}')
    elif 'x' not in new[0] and was_exported:
        lines.append(f'export -n {name}')
    return lines


def quoted(text):
    """A text in single quotes for the shell."""
    return "'" + text.replace("'", "'\\''") + "'"
