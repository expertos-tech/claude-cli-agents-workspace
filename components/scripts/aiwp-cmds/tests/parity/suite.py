"""The text a scenario runs: the functions of its suite as they are, the functions of the harness, the new scenarios of
the side and one test that runs the scenario and records what it leaves, called right there. The last lines of the
suite, which read its options and run its tests (one by one, or in parallel, each in a folder of its own), are left
out: how a suite runs its tests never changes what a scenario records."""

import os
import re
import shlex

TEST = 'test_parity_run'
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
RUN = """
@TEST@() {
  CURRENT=@FUNCTION@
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


def assemble(text, function, harness, section, extra='', noted=(), replaced=(), changes=(), groups=''):
    """The suite that runs one scenario. function: the scenario; harness: the argv of the recorder; section: the old
    record's prefix; extra: the text of the new scenarios; noted: the helpers whose result is noted; replaced:
    (old, new) pairs of the suite's text, each found exactly once; changes: the same, of the scenario's function;
    groups: the text of the files of groups/ the suite sources at its run. A function changed there, not in the suite,
    is defined again, changed, after the suite, so it wins over the one sourced."""
    for old, new in replaced:
        if text.count(old) != 1:
            raise Wrong(f'the suite holds {text.count(old)} times, not once: {old}')
        text = text.replace(old, new)
    again = ''
    if changes and not defines(text, function) and function_text(groups, function):
        again = changed(function_text(groups, function), function, changes)
    else:
        text = changed(text, function, changes)
    values = {'HARNESS': shlex.join(harness), 'SECTION': section, 'TEST': TEST, 'FUNCTION': function}
    parts = [cut(text), again, extra, filled(GIT, values)]
    parts += [filled(NOTED, {**values, 'NAME': name}) for name in noted]
    parts += [filled(OWNER, values)] if defines(text, 'in_flow') else []
    parts += [filled(ROOT_OWNER, values)] if defines(text, 'flow_fixture') else []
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
