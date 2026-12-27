"""The text a scenario runs: the functions of its suite as they are, the functions of the harness, the new scenarios of
the side and one test that runs the scenario and records what it leaves, called right there. The last lines of the
suite, which read its options and run its tests (one by one, or in parallel, each in a folder of its own), are left
out: how a suite runs its tests never changes what a scenario records."""

import os
import re
import shlex

from . import closure

TEST = 'test_parity_run'
# The test name every case of a world runs as (ws.$CURRENT is then one path for every case of an area); written back as
# the scenario's own in every result (compare.py, report.py).
CURRENT = 'test_parityworld'
BASE_LINE = re.compile(
    r'^BASE="\$\(cd "\$\(mktemp -d(?: "\$\{TMPDIR:-/tmp\}/([A-Za-z0-9_-]+)\.XXXXXX")?\)" && pwd -P\)"$', re.M
)
EXIT_TRAP = re.compile(r"^trap (?:'([^'\n]*)'|([A-Za-z_][A-Za-z0-9_]*)) EXIT$", re.M)
REMOVE_BASE = 'rm -rf "$BASE"'
TAIL = re.compile(r'^only=""$', re.M)
EMPTY = re.compile(r'^[a-z_]+=""$')
COUNTED = re.compile(r'^FAILED=0$', re.M)
FUNCTION = r'^{name}\(\) *[{{(]'

GIT = """
# The harness of the parity runner: a git line of a scenario on a path of a work goes through its recorder, because the
# hooks of the path act on it (commit, merge, push, rebase), or because it names a key of the old record (config).
git() {
  local parity_word parity_skip=0 parity_verb=""
  for parity_word in "$@"; do
    if [ "$parity_skip" = 1 ]; then
      parity_skip=0
      continue
    fi
    case "$parity_word" in
      -C | -c | --git-dir | --work-tree) parity_skip=1 ;;
      -*) ;;
      *)
        parity_verb="$parity_word"
        break
        ;;
    esac
  done
  case "$parity_verb:$PWD $*" in
    commit:*/.work/clones/* | merge:*/.work/clones/* | push:*/.work/clones/* | rebase:*/.work/clones/*) ;;
    config:*" @SECTION@."*) ;;
    *)
      command git "$@"
      return
      ;;
  esac
  @HARNESS@ _git "$@"
}
"""
NOTED = """
# @NAME@ runs git through another program, so its result is noted after it.
eval "$(declare -f @NAME@ | sed '1s/@NAME@/parity_@NAME@/')"
@NAME@() {
  parity_@NAME@ "$@"
  shift 2
  @HARNESS@ _note "$RC" "$OUT" git "$@"
}
"""
OWNER = """
# The facade of the workspace, as in_flow puts it, with the place of the flow's own scripts given to the new command
# (owner.py): a change of a scenario calls it where the new command publishes through the facade.
parity_flow_owner() {
  in_flow true
  @HARNESS@ _flow-owner "$R"
}
"""
ROOT_OWNER = """
# The root's facade, as flow_fixture puts it, with the place of caw-work.sh given to the new command (owner.py): a
# change of a scenario calls it where the new command publishes through the facade.
parity_flow_owner() {
  @HARNESS@ _flow-owner "$R"
}
# A helper that builds a root of its own again (production_ready's flow_fixture) gets the owner there too.
eval "parity_flow_fixture() $(declare -f flow_fixture | tail -n +2)"
flow_fixture() {
  parity_flow_fixture "$@" && parity_flow_owner
}
"""
WORLD = """
# @NAME@ builds repositories: the first time its key is met in this slot it runs as the suite wrote it and its result
# is marked; later its repositories come back by git and what it set in the shell is replayed (parity, world.py).
eval "$(declare -f @NAME@ | sed '1s/^@NAME@ /parity_world_@NAME@ /')"
@NAME@() {
  local parity_said parity_rc=0
  parity_world_dump >"$PARITY_RUN/world.dump"
  parity_said="$(@HARNESS@ _world use @NAME@ @STATIC@ "$@" <"$PARITY_RUN/world.dump")" || parity_world_failed
  case "$parity_said" in
    "hit "*)
      . "${parity_said#hit }"
      return "$parity_rc"
      ;;
    "miss "*) ;;
    *) parity_world_failed ;;
  esac
  parity_world_@NAME@ "$@" || parity_rc=$?
  parity_world_dump >"$PARITY_RUN/world/${parity_said#miss }.after"
  @HARNESS@ _world mark "${parity_said#miss }" "$parity_rc" </dev/null || parity_world_failed
  return "$parity_rc"
}
"""
DUMP = """
# What the shell holds, for the worlds of the parity runner (world.py, builders.py): every variable but the harness's
# own with what declare -p says of it, the folder, the functions, the traps, the options and the umask, NUL-separated.
parity_world_dump() {
  local parity_name parity_names
  mapfile -t parity_names < <(compgen -v)
  for parity_name in "${parity_names[@]}"; do
    case "$parity_name" in parity_* | PARITY_*) continue ;; esac
    printf 'v\\0%s\\0' "$parity_name"
    declare -p "$parity_name" 2>/dev/null
    printf '\\0'
  done
  printf 'pwd\\0%s\\0functions\\0' "$PWD"
  declare -f
  printf '\\0traps\\0'
  trap -p
  printf '\\0shopt\\0'
  shopt -p
  printf '\\0set\\0'
  set +o
  printf '\\0umask\\0'
  umask
  printf '\\0'
}
# A world that cannot be put in place ends the case: what the harness said, on a line of its own, and exit 97.
parity_world_failed() {
  [ -s "$PARITY_RUN/world.failed" ] || echo "the harness failed" >"$PARITY_RUN/world.failed"
  echo "parity: world: $(cat "$PARITY_RUN/world.failed")" >&2
  exit 97
}
"""
RUN = """
@TEST@() {
  CURRENT=@CURRENT@
  @FUNCTION@
  @HARNESS@ _end
}
@TEST@
if [ "$FAILED" -eq 0 ]; then echo "ok: 1 tests"; else echo "failed: $FAILED checks"; exit 1; fi
"""


class Wrong(Exception):
    """A suite the scenario cannot be put into."""


def cut(text):
    """The text of a suite up to its last lines: those from its last only="" on, with the empty variables right before
    it. Its failed checks are counted in FAILED, which it sets."""
    found = list(TAIL.finditer(text))
    if not found:
        raise Wrong('the suite has no line only="": its last lines cannot be told')
    if not COUNTED.search(text[: found[-1].start()]):
        raise Wrong('the suite does not count its failed checks in FAILED')
    head = text[: found[-1].start()].splitlines(keepends=True)
    while head and EMPTY.match(head[-1].rstrip('\n')):
        head.pop()
    return ''.join(head)


def defines(text, function):
    """Whether a shell text defines a function."""
    return re.search(FUNCTION.format(name=re.escape(function)), text, re.M) is not None


def filled(template, values):
    """A template with its @NAMES@ replaced."""
    for name, value in values.items():
        template = template.replace(f'@{name}@', value)
    return template


def function_text(text, function):
    """The definition of a function in a shell text, up to its closing brace at the start of a line; None when the text
    does not define it."""
    start = re.search(FUNCTION.format(name=re.escape(function)), text, re.M)
    stop = re.search(r'^\}$', text[start.start() :], re.M) if start else None
    return text[start.start() : start.start() + stop.end()] + '\n' if stop else None


def groups_text(path):
    """The text of the shell files of the folder groups/ beside a suite, which it sources at its run ('' with none)."""
    folder = os.path.join(os.path.dirname(path), 'groups')
    names = sorted(name for name in os.listdir(folder) if name.endswith('.sh')) if os.path.isdir(folder) else []
    texts = []
    for name in names:
        with open(os.path.join(folder, name), encoding='utf-8') as handle:
            texts.append(handle.read())
    return '\n'.join(texts)


def changed(text, function, changes):
    """A suite with the lines of one scenario changed: (old, new) pairs, each found exactly once in its function."""
    if not changes:
        return text
    start = re.search(FUNCTION.format(name=re.escape(function)), text, re.M)
    stop = re.search(r'^\}$', text[start.start() :], re.M) if start else None
    if not stop:
        raise Wrong(f'the suite does not hold {function}, whose lines the scenario changes')
    first, last = start.start(), start.start() + stop.end()
    body = text[first:last]
    for old, new in changes:
        if body.count(old) != 1:
            raise Wrong(f'{function} holds {body.count(old)} times, not once: {old}')
        body = body.replace(old, new)
    return text[:first] + body + text[last:]


def world_prefix(text):
    """The start of the name of the suite's temporary folder (BASE): what its mktemp template has, "tmp" by default;
    raises Wrong unless the suite makes BASE in one of the two forms the worlds know, once."""
    found = BASE_LINE.findall(text)
    if len(found) != 1:
        raise Wrong(f'the suite makes BASE {len(found)} times in a form the worlds know, not once')
    return found[0] or 'tmp'


def world_base(text):
    """The suite with BASE made in the area of its case (the folder PARITY_T), at a name of its own that the
    normalization reads as the random one of today (<tmp>/<prefix>.<x>)."""
    folder = f'"$PARITY_T/{world_prefix(text)}.parityworld"'
    return BASE_LINE.sub(lambda _found: f'BASE="$(mkdir -p {folder} && cd {folder} && pwd -P)"', text, count=1)


def exit_trap(text):
    """The suite with its EXIT trap leaving BASE in place (each rm -rf "$BASE" of the trap's line, or of the function it
    names, made ':'): the world in it is brought back and parked by the harness. Raises Wrong for a suite whose trap
    does not remove BASE that way."""
    traps = list(EXIT_TRAP.finditer(text))
    if len(traps) != 1:
        raise Wrong(f'the suite sets {len(traps)} EXIT traps, not one')
    trap = traps[0]
    if trap.group(1) is not None:
        if REMOVE_BASE not in trap.group(1):
            raise Wrong(f'the EXIT trap of the suite does not run {REMOVE_BASE}')
        line = f"trap '{trap.group(1).replace(REMOVE_BASE, ':')}' EXIT"
        return text[: trap.start()] + line + text[trap.end() :]
    body = function_text(text, trap.group(2))
    if not body or REMOVE_BASE not in body:
        raise Wrong(f'{trap.group(2)}, the EXIT trap of the suite, does not run {REMOVE_BASE}')
    return text.replace(body, body.replace(REMOVE_BASE, ':'), 1)


def worlds_text(body, groups, worlds, harness, kept=None):
    """The wrappers of the builders named in worlds and the dump they use, after body (the assembled suite without its
    run); kept(static, words) is told the closure of each. Raises Wrong for a builder the suite does not define."""
    if not worlds:
        return []
    parts = []
    for name in worlds:
        if not defines(body, name) and not defines(groups, name):
            raise Wrong(f'the suite does not define {name}, a builder of the matrix')
        static, words = closure.of(f'{body}\n{groups}', name)
        if kept:
            kept(static, words)
        parts.append(filled(WORLD, {'NAME': name, 'STATIC': static, 'HARNESS': shlex.join(harness)}))
    return [*parts, DUMP]


def assemble(text, function, harness, section, extra='', noted=(), replaced=(), changes=(), groups='', worlds=None,
             kept=None):  # fmt: skip
    """The suite that runs one scenario. function: the scenario; harness: the argv of the recorder; section: the old
    record's prefix; extra: the text of the new scenarios; noted: the helpers whose result is noted; replaced:
    (old, new) pairs of the suite's text, each found exactly once; changes: the same, of the scenario's function;
    groups: the text of the files of groups/ the suite sources at its run. A function changed there, not in the suite,
    is defined again, changed, after the suite, so it wins over the one sourced. worlds: None, the suite as it is;
    else the builders whose repositories are kept in the world of the case (world.py): BASE made in the area, left by
    the EXIT trap, CURRENT one name for every case, and each builder wrapped; kept: told each builder's closure."""
    for old, new in replaced:
        if text.count(old) != 1:
            raise Wrong(f'the suite holds {text.count(old)} times, not once: {old}')
        text = text.replace(old, new)
    again = ''
    if changes and not defines(text, function) and function_text(groups, function):
        again = changed(function_text(groups, function), function, changes)
    else:
        text = changed(text, function, changes)
    values = {'HARNESS': shlex.join(harness), 'SECTION': section, 'TEST': TEST, 'FUNCTION': function,
              'CURRENT': function if worlds is None else CURRENT}  # fmt: skip
    head = cut(text)
    if worlds is not None:
        head = exit_trap(world_base(head))
    parts = [head, again, extra, filled(GIT, values)]
    parts += [filled(NOTED, {**values, 'NAME': name}) for name in noted]
    parts += [filled(OWNER, values)] if defines(text, 'in_flow') else []
    parts += [filled(ROOT_OWNER, values)] if defines(text, 'flow_fixture') else []
    parts += worlds_text('\n'.join(parts), groups, worlds or (), harness, kept)
    return '\n'.join([*parts, filled(RUN, values)])


PROLOGUE = """if [ -n "${PARITY_RUN:-}" ] && [ -z "${PARITY_INSIDE:-}" ]; then
  exec @HARNESS@ _record "$PARITY_RUN" "$BASH" "${BASH_SOURCE[0]}" "$@"
fi
"""


def instrumented(text, harness):
    """A script under test that records itself: its text with the prologue right after its shebang."""
    first, _, rest = text.partition('\n')
    if not first.startswith('#!'):
        raise Wrong('the script under test has no shebang')
    return f'{first}\n{filled(PROLOGUE, {"HARNESS": shlex.join(harness)})}{rest}'


def stand_in(harness):
    """The script that stands in the old one's place in the new variant."""
    line = f'exec {shlex.join(harness)} _new "$PARITY_RUN" "${{BASH_SOURCE[0]}}" "$@"'
    return instrumented(f'#!/usr/bin/env bash\nset -euo pipefail\n{line}\n', harness)
