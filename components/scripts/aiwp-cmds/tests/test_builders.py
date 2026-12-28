"""Tests of the worlds of the parity harness that need no git: the closure of a builder, the dump of the shell and its
replay, what may be kept, the suite's BASE and EXIT trap, and the area's moves with repo-marks stood in for.

Run: python3 -I -B components/scripts/aiwp-cmds/tests/test_builders.py [<TestCase>[.<test>]...]
"""

import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)

import scratch  # noqa: E402, F401  (TMPDIR, required: scratch.py)
from parity import builders, closure, compare, lab, normal, suite, world  # noqa: E402

TEXT = """HERE=/h
helper() { echo helper; }
other() {
  echo other
}
builder() {
  R="$BASE/ws.$CURRENT"
  helper
  deeper
}
deeper() {
  mkdir -p "$R/$NAME"
}
"""


class ClosureTest(unittest.TestCase):
    """What a builder reaches by name, and its digest."""

    def test_the_functions_reached(self):
        """The builder, what it names and what those name; never a function it does not reach."""
        self.assertEqual(closure.reachable(closure.functions(TEXT), ['builder']), ['builder', 'deeper', 'helper'])

    def test_a_definition_on_one_line_ends_there(self):
        """A one-line function does not swallow the next one; the code outside every function is kept."""
        defined = closure.functions(TEXT)
        self.assertEqual(defined['helper'], 'helper() { echo helper; }\n')
        self.assertEqual(defined['other'], 'other() {\n  echo other\n}\n')
        self.assertEqual(closure.top_level(TEXT), 'HERE=/h\n')

    def test_the_digest_moves_only_with_what_is_reached(self):
        """An unrelated helper changed keeps the digest; a reached one or the code outside the functions moves it."""
        digest, words = closure.of(TEXT, 'builder')
        self.assertEqual(closure.of(TEXT.replace('echo other', 'echo another'), 'builder')[0], digest)
        self.assertNotEqual(closure.of(TEXT.replace('echo helper', 'echo changed'), 'builder')[0], digest)
        self.assertNotEqual(closure.of(TEXT.replace('HERE=/h', 'HERE=/x'), 'builder')[0], digest)
        self.assertIn('NAME', words)
        self.assertNotIn('other', words)

    def test_a_function_defined_twice_is_both(self):
        """A wrapper of the harness over the suite's own function: both texts are in the closure."""
        text = TEXT + 'helper() {\n  parity_helper "$@"\n}\n'
        self.assertIn('parity_helper', closure.functions(text)['helper'])
        self.assertIn('echo helper', closure.functions(text)['helper'])


DUMPED = (
    suite.DUMP
    + r"""
set -uo pipefail
trap 'echo bye >/dev/null' EXIT
A=1
B=(x "y z")
export E=e
L=global
f() { echo f; }
caller() {
  local L=mine
  parity_world_dump >"$1/before.$2"
  if [ "$2" = replay ]; then
    . "$1/replay"
  else
    R="new"; B=(p); unset A; export -n E; X=$'line\nnext'; L=changed; export Y=y
    g() { echo g; }
    unset -f f
    cd "$1" || return 1
  fi
  parity_world_dump >"$1/after.$2"
}
caller "$1" "$2"
"""
)


class DumpTest(unittest.TestCase):
    """The dump of the shell and the replay that sets again what a run set."""

    def setUp(self):
        """A folder of its own."""
        self.top = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.top)

    def dumped(self, mode):
        """Runs the shell of DUMPED in a mode (run, replay); returns the dumps before and after, parsed."""
        done = subprocess.run(['bash', '-c', DUMPED, 'dump', self.top, mode], capture_output=True, text=True,
                              check=False)  # fmt: skip
        self.assertEqual((done.returncode, done.stderr), (0, ''))
        return [builders.parse(lab.read(os.path.join(self.top, f'{part}.{mode}'))) for part in ('before', 'after')]

    def test_the_replay_gives_what_the_run_gave(self):
        """Scalars, arrays, an export and its removal, an unset, a caller's local, the folder and the functions."""
        before, after = self.dumped('run')
        text = builders.replay(before, after, 3)
        with open(os.path.join(self.top, 'replay'), 'w', encoding='utf-8') as handle:
            handle.write(text)
        again_before, again = self.dumped('replay')
        self.assertEqual(again_before['vars'].keys(), before['vars'].keys())
        for name in set(after['vars']) | set(again['vars']):
            if not builders.volatile(name):
                self.assertEqual(again['vars'].get(name), after['vars'].get(name), name)
        self.assertEqual((again['pwd'], again['functions']), (after['pwd'], after['functions']))
        self.assertEqual(after['vars']['L'], ('-', '"changed"'))
        for line in ('unset -v A', 'export -n E', 'export Y', 'unset -f f', 'parity_rc=3'):
            self.assertIn(line, text.splitlines())

    def test_the_dump_holds_what_is_compared(self):
        """The trap, the options and the umask are read; the harness's own variables are not."""
        before, _after = self.dumped('run')
        self.assertIn("'echo bye >/dev/null' EXIT", before['traps'])
        self.assertIn('pipefail', before['set'])
        self.assertTrue(before['umask'].strip().isdigit())
        self.assertFalse([name for name in before['vars'] if name.lower().startswith('parity_')])


def state_of(lines):
    """Parsed dumps before and after a builder body, run by bash."""
    script = suite.DUMP + f'parity_world_dump >"$1/before"\n{lines}\nparity_world_dump >"$1/after"\n'
    with tempfile.TemporaryDirectory() as top:
        subprocess.run(['bash', '-c', script, 'k', top], check=True, capture_output=True)
        return [builders.parse(lab.read(os.path.join(top, part))) for part in ('before', 'after')]


class KeepableTest(unittest.TestCase):
    """What a run of a builder may be kept for."""

    def test_plain_assignments_and_exports_are_kept(self):
        """A run that sets, exports, unsets and defines is kept."""
        self.assertIsNone(builders.keepable(*state_of('R=x; export Y=y; A=(1 2); unset HOME; f() { :; }'), False))

    def test_what_cannot_be_set_again_is_refused(self):
        """readonly, integer and associative variables, a trap, an option, the umask, a call recorded."""
        for lines, why in (('readonly Z=1', 'declare -r'), ('declare -gi N=3', 'declare -i'),
                           ('declare -gA M=([k]=v)', 'declare -A'), ("trap 'echo x' INT", 'trap'),
                           ('shopt -s nullglob', 'shopt'), ('set -f', 'set'), ('umask 077', 'umask')):  # fmt: skip
            self.assertIn(why, builders.keepable(*state_of(lines), False) or '', lines)
        self.assertIn('call', builders.keepable(*state_of('R=x'), True))

    def test_the_key_reads_the_words_and_leaves_what_moves(self):
        """vars: only the words of the closure, never bash's volatile ones; env: never what differs per case."""
        before, _after = state_of(':')
        before['vars']['R'] = ('-', '"x"')
        self.assertEqual(builders.keyed_vars(before, {'R', 'RANDOM', 'BASH_LINENO'}), {'R': ['-', '"x"']})
        self.assertEqual(builders.keyed_env({'PARITY_RUN': '/r', 'PWD': '/p', 'HOME': '/h'}), {'HOME': '/h'})
        facts = {'builder': 'fixture', 'args': []}
        self.assertEqual(builders.key(facts), builders.key(dict(facts)))
        self.assertNotEqual(builders.key(facts), builders.key({**facts, 'args': ['x']}))


SUITE_HEAD = 'set -uo pipefail\nBASE="$(cd "$(mktemp -d)" && pwd -P)"\n@TRAP@\nFAILED=0\nCURRENT=""\n'
TRAPS = (
    """trap 'real_cleanup; rm -rf "$BASE"' EXIT""",
    """trap 'chmod -R u+w "$BASE" 2>/dev/null; rm -rf "$BASE"' EXIT""",
    """trap 'rm -rf "$BASE"' EXIT""",
    """trap 'real_cleanup; chmod -R u+rwX "$BASE" 2>/dev/null; rm -rf "$BASE"' EXIT""",
)
PLAYGROUND = """BASE="$(cd "$(mktemp -d "${TMPDIR:-/tmp}/playground-tests.XXXXXX")" && pwd -P)"
cleanup() {
  local folder
  for folder in "$BASE"/ws.*/; do :; done
  rm -rf "$BASE"
}
trap cleanup EXIT
"""


class SuiteWorldTest(unittest.TestCase):
    """What the suite of a case changes when its repositories live in a world."""

    def test_the_two_forms_of_base(self):
        """BASE made in the area, its name what the normalization reads as today's random one; another form refused."""
        text = SUITE_HEAD.replace('@TRAP@', TRAPS[2])
        self.assertEqual(suite.world_prefix(text), 'tmp')
        self.assertIn('BASE="$(mkdir -p "$PARITY_T/tmp.parityworld" && cd "$PARITY_T/tmp.parityworld" && pwd -P)"',
                      suite.world_base(text))  # fmt: skip
        self.assertEqual(suite.world_prefix(PLAYGROUND), 'playground-tests')
        self.assertIn('"$PARITY_T/playground-tests.parityworld"', suite.world_base(PLAYGROUND))
        for wrong in (text.replace('pwd -P', 'pwd'), text + text):
            with self.assertRaises(suite.Wrong):
                suite.world_base(wrong)

    def test_the_trap_leaves_base(self):
        """Each trap of the suites keeps the rest of its handler; a trap naming a function is changed in it; a trap
        that does not remove BASE, or none, is refused."""
        for trap in TRAPS:
            made = suite.exit_trap(SUITE_HEAD.replace('@TRAP@', trap))
            self.assertNotIn('rm -rf "$BASE"', made)
            self.assertIn(trap.replace('rm -rf "$BASE"', ':'), made)
        made = suite.exit_trap(PLAYGROUND)
        self.assertNotIn('rm -rf "$BASE"', made)
        self.assertIn('for folder in', made)
        for wrong in ("trap 'echo' EXIT", '', f'{TRAPS[0]}\n{TRAPS[1]}'):
            with self.assertRaises(suite.Wrong):
                suite.exit_trap(SUITE_HEAD.replace('@TRAP@', wrong))

    def test_the_builders_are_wrapped(self):
        """With worlds: CURRENT one name, each builder wrapped once after the suite with its closure, a shell program;
        a builder the suite lacks is refused; without worlds the suite is as it was."""
        text = SUITE_HEAD.replace('@TRAP@', TRAPS[2]) + 'fixture() {\n  R="$BASE/ws.$CURRENT"\n}\n'
        text += 'test_a() {\n  fixture\n}\nonly=""\n'
        kept = {}
        made = suite.assemble(text, 'test_a', ['h'], 'aiwp', worlds=['fixture'], kept=kept.__setitem__)
        self.assertIn('CURRENT=test_parityworld\n  test_a\n', made)
        self.assertEqual(made.count('_world use fixture '), 1)
        self.assertIn('R', next(iter(kept.values())))
        done = subprocess.run(['bash', '-n'], input=made, text=True, capture_output=True, check=False)
        self.assertEqual((done.returncode, done.stderr), (0, ''))
        with self.assertRaises(suite.Wrong):
            suite.assemble(text, 'test_a', ['h'], 'aiwp', worlds=['missing'])
        self.assertIn('CURRENT=test_a\n', suite.assemble(text, 'test_a', ['h'], 'aiwp'))


class PlacesTest(unittest.TestCase):
    """The texts of a case in a world read as those of a case of today."""

    def test_the_folders_of_a_case_read_as_before(self):
        """The area's t/ is <tmp>, its HOME and folder <run>, the recordings <run>, the tree <tree>, the one test name
        the scenario's own; a recording made before the worlds keeps its places."""
        area, folder = '/lab/worlds/0/old/a', '/lab/runs/S-001.P/old'
        run = {'fixtures': f'{area}/t', 'area': area, 'cwd': f'{area}/cwd', 'run': folder, 'lab': '/lab',
               'current': suite.CURRENT, 'function': 'test_s_001'}  # fmt: skip
        made = normal.Normal(compare.places_of(run, folder))
        text = f'{area}/t/tmp.parityworld/ws.test_parityworld {area}/home/x {area}/cwd {folder}/calls /lab/old/s /lab/p'
        self.assertEqual(made.text(text), '<tmp>/tmp.<x>/ws.test_s_001 <run>/home/x <run> <run>/calls <tree>/s <lab>/p')
        before = normal.Normal(compare.places_of({'fixtures': f'{folder}/t', 'lab': '/lab'}, folder))
        self.assertEqual(before.text(f'{folder}/t/tmp.Ab3dEf9x/x {folder}/home'), '<tmp>/tmp.<x>/x <run>/home')


class Fake:
    """repo-marks stood in for: each call kept, its exit code taken from a list (0 when it is empty)."""

    def __init__(self, codes=()):
        """codes: the exit codes of the next calls, in order."""
        self.calls, self.codes = [], list(codes)

    def __call__(self, command, *words):
        """One call of repo-marks."""
        only = list(words[words.index('--only') + 1 :]) if '--only' in words else []
        self.calls.append((command, only))
        return (self.codes.pop(0) if self.codes else 0), ''


class AreaTest(unittest.TestCase):
    """The moves of an area: in place, parked, brought back, made again; repo-marks stood in for."""

    def setUp(self):
        """An area of slot 0, variant old."""
        self.top = tempfile.mkdtemp()
        self.addCleanup(lab.remove, self.top)
        self.area = world.Area(self.top, 0, 'old', 's/suite.sh', 'tmp', '/usr/bin/git')
        self.area.cli = self.fake = Fake()
        self.area.begin()
        self.base = self.area.roots['base']

    def make(self, *paths):
        """Makes folders below the area."""
        for path in paths:
            os.makedirs(os.path.join(self.area.folder, path), exist_ok=True)

    def test_a_hit_puts_each_child_in_place(self):
        """Parked with the same key: renamed in and checked; with another: brought back; nowhere: made again from the
        store, counted; a child the key removed is removed."""
        state = self.area.load()
        state['keys']['K'] = {'builder': 'fixture', 'targets': ['base/remote.git', 'base/ws', 'base/x'],
                              'gone': ['base/old'], 'day': world.today()}  # fmt: skip
        state['parked'] = {'base/ws': 'K', 'base/x': 'J'}
        self.make('parked/base/ws', 'parked/base/x', 't/tmp.parityworld/old')
        self.area.put('K', state['keys']['K'], state)
        self.assertEqual(self.fake.calls, [('check', ['ws']), ('back', ['remote.git', 'x'])])
        self.assertEqual(state['counters']['remade'], 1)
        self.assertEqual(sorted(state['inuse']), ['base/remote.git', 'base/ws', 'base/x'])
        self.assertEqual((sorted(os.listdir(self.base)), state['parked']), (['ws', 'x'], {}))

    def test_a_check_that_differs_brings_back(self):
        """A parked copy something wrote into is brought back; a difference left after two backs stops the case."""
        state = self.area.load()
        state['keys']['K'] = {'builder': 'fixture', 'targets': ['base/ws'], 'day': world.today()}
        state['parked'] = {'base/ws': 'K'}
        self.make('parked/base/ws')
        self.area.cli = self.fake = Fake([1, 0])
        self.area.put('K', state['keys']['K'], state)
        self.assertEqual(self.fake.calls, [('check', ['ws']), ('back', ['ws'])])
        self.area.cli = Fake([1, 1])
        with self.assertRaises(world.WorldError):
            self.area.put('K', state['keys']['K'], state)

    def test_the_end_parks_the_world_and_removes_the_rest(self):
        """Each child in use brought back and parked; the case's own children, t/ but BASE, home/ and cwd/ removed."""
        state = self.area.load()
        state['keys']['K'] = {'builder': 'fixture', 'targets': ['base/ws'], 'day': world.today()}
        state['inuse'] = {'base/ws': 'K'}
        state['case']['calls'] = 1
        self.area.save(state)
        self.make('t/tmp.parityworld/ws/a', 't/tmp.parityworld/clone', 't/tmp.x', 'home/.cache', 'cwd/out')
        self.assertEqual(self.area.end(), [])
        self.assertEqual(self.fake.calls, [('back', ['ws'])])
        for folder, names in ((self.area.t, ['tmp.parityworld']), (self.base, []), (self.area.roots['home'], []),
                              (self.area.cwd, []), (os.path.join(self.area.parked, 'base'), ['ws'])):  # fmt: skip
            self.assertEqual(sorted(os.listdir(folder)), names, folder)
        state = self.area.load()
        self.assertEqual((state['parked'], state['inuse'], state['counters']['cases']), ({'base/ws': 'K'}, {}, 1))
        self.assertEqual(state['counters']['worldless'], 0)

    def test_a_child_not_brought_back_is_removed(self):
        """Made again at its next use; the failure counted and said."""
        state = self.area.load()
        state['keys']['K'] = {'builder': 'fixture', 'targets': ['base/ws'], 'day': world.today()}
        state['inuse'] = {'base/ws': 'K'}
        self.area.save(state)
        self.make('t/tmp.parityworld/ws')
        self.area.cli = Fake([1, 1])
        self.assertEqual(len(self.area.end()), 1)
        self.assertEqual(os.listdir(self.base), [])
        state = self.area.load()
        self.assertEqual((state['parked'], state['counters']['failures'], state['counters']['worldless']), ({}, 1, 1))

    def test_the_keys_of_another_day_go(self):
        """Their marks dropped, their replays removed."""
        state = self.area.load()
        state['keys']['K'] = {'builder': 'fixture', 'targets': ['base/ws', 'home/.x'], 'day': '2000-01-01'}
        state['keys']['N'] = {'builder': 'other', 'never': 'it changed a trap', 'day': world.today()}
        self.area.save(state)
        self.make('replays')
        open(self.area.replay_file('K'), 'w', encoding='utf-8').close()
        self.area.begin()
        self.assertEqual([call[0] for call in self.fake.calls], ['drop', 'drop'])
        self.assertEqual(list(self.area.load()['keys']), ['N'])
        self.assertFalse(os.path.exists(self.area.replay_file('K')))

    def test_what_a_builder_changed(self):
        """The children that appeared or changed, and those that went; one read leaves the rest as it was."""
        self.make('t/tmp.parityworld/same', 't/tmp.parityworld/moved', 't/tmp.parityworld/went')
        before = self.area.fingerprints()
        os.listdir(os.path.join(self.base, 'same'))
        time.sleep(0.01)
        self.make('t/tmp.parityworld/moved/new', 't/tmp.parityworld/came', 'home/.config')
        shutil.rmtree(os.path.join(self.base, 'went'))
        self.assertEqual(self.area.changed(before), (['base/came', 'base/moved', 'home/.config'], ['base/went']))


class UseTest(unittest.TestCase):
    """A builder's calls from the harness's side: a miss, its mark, then a hit; repo-marks stood in for."""

    def setUp(self):
        """A lab with an area and a run of slot 0."""
        self.top = tempfile.mkdtemp()
        self.addCleanup(lab.remove, self.top)
        self.run_folder = os.path.join(self.top, 'runs', 'S-001.P', 'old')
        os.makedirs(os.path.join(self.run_folder, 'calls'))
        self.area = world.Area(self.top, 0, 'old', 's/suite.sh', 'tmp', '/usr/bin/git')
        self.area.begin()
        lab.write_json(os.path.join(self.run_folder, 'run.json'), {
            'lab': self.top, 'slot': 0, 'variant': 'old', 'suite': 's/suite.sh', 'prefix': 'tmp', 'git': '/usr/bin/git',
            'tree': 't1',
        })  # fmt: skip
        os.makedirs(os.path.dirname(world.words_file(self.top, 'st')))
        lab.write_json(world.words_file(self.top, 'st'), ['R'])
        self.fake = Fake()
        patcher = mock.patch.object(world.Area, 'cli', lambda area, *words: self.fake(*words))
        patcher.start()
        self.addCleanup(patcher.stop)
        self.before, self.after = state_of('R="$PWD/ws"; export Y=y')

    def dump(self, state):
        """A dump's bytes from a parsed one (variables only, enough for a key and a replay)."""
        parts = [f'v\0{name}\0declare -{flags} {name}' + (f'={value}' if value is not None else '') + '\0'
                 for name, (flags, value) in state['vars'].items()]  # fmt: skip
        parts += [f'{name}\0{state[name]}\0' for name in builders.SECTIONS]
        return ''.join(parts).encode()

    def test_a_miss_is_marked_then_hit(self):
        """The first call misses and the builder's children are marked; the next call of the same key is a hit that
        brings them in; a call that recorded a command is never kept."""
        said = world.use(['fixture', 'st'], self.dump(self.before), self.run_folder)
        self.assertEqual(said, 'miss 1')
        os.makedirs(os.path.join(self.area.roots['base'], 'ws'))
        with open(os.path.join(self.run_folder, 'world', '1.after'), 'wb') as handle:
            handle.write(self.dump(self.after))
        world.mark(['1', '0'], self.run_folder)
        state = self.area.load()
        ((key, entry),) = state['keys'].items()
        self.assertEqual((entry['targets'], state['inuse'], self.fake.calls), (['base/ws'], {'base/ws': key},
                                                                             [('mark', ['ws'])]))  # fmt: skip
        self.assertIn('export Y', lab.read(self.area.replay_file(key)).decode())
        self.area.end()
        said = world.use(['fixture', 'st'], self.dump(self.before), self.run_folder)
        self.assertEqual(said, f'hit {self.area.replay_file(key)}')
        self.assertTrue(os.path.isdir(os.path.join(self.area.roots['base'], 'ws')))
        self.assertEqual(self.area.load()['counters']['hits'], 1)
        self.assertEqual(world.use(['fixture', 'st', 'other'], self.dump(self.before), self.run_folder), 'miss 1')
        with open(os.path.join(self.run_folder, 'calls', '0001.json'), 'w', encoding='utf-8') as handle:
            handle.write('{}')
        with open(os.path.join(self.run_folder, 'world', '1.after'), 'wb') as handle:
            handle.write(self.dump(self.after))
        world.mark(['1', '0'], self.run_folder)
        refused = [one for one in self.area.load()['keys'].values() if 'never' in one]
        self.assertEqual([one['never'] for one in refused], ['it ran a call the harness records'])

    def test_a_hit_not_brought_back_is_counted(self):
        """A hit whose world cannot be put in place counts as not brought back, and stops the case."""
        world.use(['fixture', 'st'], self.dump(self.before), self.run_folder)
        os.makedirs(os.path.join(self.area.roots['base'], 'ws'))
        with open(os.path.join(self.run_folder, 'world', '1.after'), 'wb') as handle:
            handle.write(self.dump(self.after))
        world.mark(['1', '0'], self.run_folder)
        with mock.patch.object(world.Area, 'put', side_effect=world.WorldError('refused')):
            with self.assertRaises(world.WorldError):
                world.use(['fixture', 'st'], self.dump(self.before), self.run_folder)
        counters = self.area.load()['counters']
        self.assertEqual((counters['failures'], counters['hits']), (1, 0))

    def test_a_failure_is_written_for_the_case(self):
        """world.main writes what stopped it where the wrapper reads it, and exits 1."""
        with mock.patch.dict(os.environ, {'PARITY_RUN': self.run_folder}), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(world.main(['nothing']), 1)
        self.assertIn('not a world command', lab.read(os.path.join(self.run_folder, world.FAILED)).decode())


if __name__ == '__main__':
    unittest.main()
