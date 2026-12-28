"""Tests of the freshness of the parity harness, with no git: what a run read of the slot's copy of the new command,
the static key, the per-file copies, and scenarios run whole against stand-ins of both commands, judged again and not
run while nothing they read changed.

Run: python3 -I -B components/scripts/aiwp-cmds/tests/test_fresh.py [<TestCase>[.<test>]...]
"""

import contextlib
import importlib.util
import io
import os
import shutil
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
COMMAND = os.path.dirname(HERE)
SCRIPT = os.path.join(HERE, 'parity.py')
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)

import scratch  # noqa: E402, F401  (TMPDIR, required: scratch.py)
from parity import fresh, lab, matrix, reads, report, runs, slots, suite, trees  # noqa: E402


def write(path, text, mode=0o644):
    """Writes a file and its folders."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as handle:
        handle.write(text)
    os.chmod(path, mode)


class Temporary(unittest.TestCase):
    """A test with a folder of its own."""

    def setUp(self):
        """Makes the folder."""
        self.top = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(lab.remove, self.top)


class ReadsTest(Temporary):
    """What a run read and listed, told by access times."""

    def setUp(self):
        """A copy with a few files and folders, every access time 0."""
        super().setUp()
        for rel in ('command/a.sh', 'command/lib/b.py', 'command/lib/c.py', 'command/seen/d.txt',
                    'components/tool/e.py'):  # fmt: skip
            write(os.path.join(self.top, rel), rel)
        self.digests = {rel: f'digest-{rel}' for rel in ('command/a.sh', 'command/lib/b.py', 'command/lib/c.py',
                                                          'command/seen/d.txt', 'components/tool/e.py')}  # fmt: skip
        reads.reset(self.top)

    def test_a_read_file_and_a_listed_folder(self):
        """A file opened is read (and its folder's entries kept); a folder listed is listed; a path looked up, or a file
        only asked about, is neither."""
        with open(os.path.join(self.top, 'command', 'lib', 'b.py'), encoding='utf-8') as handle:
            handle.read()
        os.listdir(os.path.join(self.top, 'command', 'seen'))
        os.stat(os.path.join(self.top, 'components', 'tool', 'e.py'))
        self.assertTrue(os.path.exists(os.path.join(self.top, 'command', 'a.sh')))
        found = reads.collect(self.top, self.digests)
        self.assertEqual(found, {'files': {'command/lib/b.py': 'digest-command/lib/b.py'},
                                 'folders': {'command/lib': ['b.py', 'c.py'], 'command/seen': ['d.txt']}})  # fmt: skip

    def test_collecting_twice_finds_the_same(self):
        """The walk of collect lists folders, and is not taken for a listing of the run."""
        self.assertEqual(reads.collect(self.top, self.digests), {'files': {}, 'folders': {}})
        self.assertEqual(reads.collect(self.top, self.digests), {'files': {}, 'folders': {}})

    def test_the_probe(self):
        """Access times move here; where they do not, the probe says so (the reads are then "all")."""
        self.assertTrue(reads.usable(self.top))
        real = os.lstat

        def frozen(path, *args, **kwargs):
            """lstat with the access time of the probe never moved."""
            info = real(path, *args, **kwargs)
            if str(path).endswith(reads.PROBE):
                return SimpleNamespace(st_mode=info.st_mode, st_mtime_ns=info.st_mtime_ns, st_atime_ns=0)
            return info

        with mock.patch.object(reads.os, 'lstat', frozen):
            self.assertFalse(reads.usable(self.top))


class CopiesTest(Temporary):
    """The lab's copies of the command, and the slot's copy of them, file by file."""

    def test_only_what_changed_is_copied(self):
        """sync_command copies a changed file, removes one that went, keeps the map; a slot's copy follows the map
        without reading its own files."""
        source = os.path.join(self.top, 'src', 'aiwp-cmds')
        places = {'command': source, 'components': os.path.dirname(source)}
        write(os.path.join(source, 'a.sh'), 'a')
        write(os.path.join(source, 'tests', 't.py'), 't')
        write(os.path.join(self.top, 'src', 'tool', 'b.py'), 'b')
        write(os.path.join(self.top, 'src', 'tool', 'same.py'), 's')
        write(os.path.join(self.top, 'src', 'tool', '.ruff_cache', 'x'), 'x')
        folder = os.path.join(self.top, 'lab')
        os.makedirs(folder)
        first = trees.sync_command(folder, places)
        self.assertEqual(sorted(first), ['command/a.sh', 'components/tool/b.py', 'components/tool/same.py'])
        self.assertEqual(trees.current(folder), first)
        copy = slots.sync(folder, 0, first)
        reads.reset(copy)
        kept = os.lstat(os.path.join(folder, 'components', 'tool', 'same.py')).st_ino
        write(os.path.join(source, 'a.sh'), 'changed')
        os.unlink(os.path.join(self.top, 'src', 'tool', 'b.py'))
        write(os.path.join(self.top, 'src', 'tool', 'c.py'), 'c')
        second = trees.sync_command(folder, places)
        self.assertEqual(sorted(second), ['command/a.sh', 'components/tool/c.py', 'components/tool/same.py'])
        self.assertNotEqual(second['command/a.sh'], first['command/a.sh'])
        self.assertFalse(os.path.exists(os.path.join(folder, 'components', 'tool', 'b.py')))
        self.assertEqual(os.lstat(os.path.join(folder, 'components', 'tool', 'same.py')).st_ino, kept)
        write(os.path.join(source, 'tests', 't.py'), 'changed')
        self.assertEqual(trees.sync_command(folder, places), second)
        slots.sync(folder, 0, second)
        self.assertEqual(trees.read_text(os.path.join(copy, 'command', 'a.sh')), 'changed')
        self.assertEqual(sorted(os.listdir(os.path.join(copy, 'components', 'tool'))), ['c.py', 'same.py'])
        self.assertNotIn('components/tool/same.py', reads.collect(copy, second)['files'])

    def test_the_layout_key(self):
        """It moves with the base, the sides and the harness, never with the command."""
        tests = os.path.join(self.top, 'tests')
        write(os.path.join(tests, 'parity.py'), 'p')
        write(os.path.join(tests, 'parity', 'runs.py'), 'r')
        first = trees.layout_key('b', {'P': {'x': 1}}, tests)
        self.assertNotEqual(trees.layout_key('c', {'P': {'x': 1}}, tests), first)
        self.assertNotEqual(trees.layout_key('b', {'P': {'x': 2}}, tests), first)
        write(os.path.join(tests, 'parity', 'compare.py'), 'c')
        self.assertNotEqual(trees.layout_key('b', {'P': {'x': 1}}, tests), first)


class FreshUnitTest(Temporary):
    """Whether a recording holds, from its done.json."""

    DIGESTS = {'command/a.sh': '1', 'command/lib/b.py': '2', 'components/t/c.py': '3'}

    def fresh(self, done, digests=None):
        """is_fresh of a done.json."""
        lab.write_json(os.path.join(self.top, 'done.json'), done)
        return fresh.is_fresh(self.top, 'k', dict(self.DIGESTS if digests is None else digests))

    def test_what_stales_a_recording(self):
        """A file read that changed or went, a folder listed whose entries changed, another key, a time limit, a world
        not put in place, no reads; a file not read changing stales nothing."""
        runs_ok = {'old': {'timeout': False}, 'new': {'timeout': False}}
        found = {'files': {'command/a.sh': '1'}, 'folders': {'command/lib': ['b.py']}}
        done = {'key': 'k', 'runs': runs_ok, 'reads': found, 'everything': trees.everything(self.DIGESTS)}
        self.assertTrue(self.fresh(done))
        self.assertTrue(self.fresh(done, {**self.DIGESTS, 'components/t/c.py': '9', 'command/lib/b.py': '8'}))
        for digests in ({**self.DIGESTS, 'command/a.sh': '9'}, {**self.DIGESTS, 'command/lib/new.py': '9'},
                        {k: v for k, v in self.DIGESTS.items() if k != 'command/a.sh'}):  # fmt: skip
            self.assertFalse(self.fresh(done, digests))
        for other in ({'key': 'other'}, {'runs': {**runs_ok, 'new': {'timeout': True}}},
                      {'runs': {**runs_ok, 'old': {'timeout': False, 'world': 'x'}}}):  # fmt: skip
            self.assertFalse(self.fresh({**done, **other}))
        self.assertFalse(self.fresh({k: v for k, v in done.items() if k != 'reads'}))

    def test_reads_unknown_depend_on_everything(self):
        """With reads "all", any file of the map stales the recording."""
        done = {'key': 'k', 'runs': {}, 'reads': 'all', 'everything': trees.everything(self.DIGESTS)}
        self.assertTrue(self.fresh(done))
        self.assertFalse(self.fresh(done, {**self.DIGESTS, 'components/t/c.py': '9'}))

    def test_the_static_key_follows_the_closure(self):
        """A helper the run does not reach stales nothing; one it reaches, or the code outside the functions, does."""
        text = (f'H=1\nhelper() {{\n  :\n}}\nother() {{\n  :\n}}\ntest_s() {{\n  helper\n}}\n'
                f'{suite.TEST}() {{\n  test_s\n}}\n{suite.TEST}\n')  # fmt: skip
        key = fresh.static_key('m', {'f': 1}, {}, text, '', '/lab')
        self.assertEqual(fresh.static_key('m', {'f': 1}, {}, text.replace('other() {\n  :', 'other() {\n  x'), '',
                                          '/lab'), key)  # fmt: skip
        for changed in (text.replace('helper() {\n  :', 'helper() {\n  x'), text.replace('H=1', 'H=2')):
            self.assertNotEqual(fresh.static_key('m', {'f': 1}, {}, changed, '', '/lab'), key)
        self.assertNotEqual(fresh.static_key('m', {'f': 2}, {}, text, '', '/lab'), key)
        self.assertNotEqual(fresh.static_key('n', {'f': 1}, {}, text, '', '/lab'), key)
        self.assertEqual(fresh.static_key('m', {'f': 1}, {}, text + '# /lab', '', '/lab'),
                         fresh.static_key('m', {'f': 1}, {}, text + '# /other', '', '/other'))  # fmt: skip


SUITE = """#!/usr/bin/env bash
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BASE="$(cd "$(mktemp -d)" && pwd -P)"
trap 'rm -rf "$BASE"' EXIT
CURRENT=""
FAILED=0
prepare() {
  mkdir -p "$BASE/ws.$CURRENT/scripts" "$BASE/ws.$CURRENT/custom"
  cp "$HERE/x.sh" "$BASE/ws.$CURRENT/scripts/x.sh"
}
helper_two() {
  : two
}
said() {
  OUT="$(bash "$BASE/ws.$CURRENT/scripts/x.sh" say "$1" 2>&1)"
  RC=$?
  [ "${OUT%%$'\\n'*} $RC" = "said $1 3" ] || { echo "FAIL $CURRENT: [$OUT] $RC"; FAILED=1; }
}
test_one() {
  prepare
  said a
}
test_two() {
  prepare
  helper_two
  said b
}
only=""
while [ $# -gt 0 ]; do
  case "$1" in --only) only="$2"; shift ;; esac
  shift
done
"$only"
exit "$FAILED"
"""
OLD = '#!/usr/bin/env bash\necho "said $2" >&2\ntouch "$(dirname "$0")/../made"\nexit 3\n'
NEW = """#!/usr/bin/env bash
here="$(dirname "$0")"
root="$(sed -n 's/^  "root": "\\(.*\\)",$/\\1/p' "$2")"
cat "$here/lib/$4.txt" >/dev/null
[ -z "${FRESH_SLEEP:-}" ] || sleep 60
[ "$4" != b ] || ls "$here/listed" >/dev/null
echo "said $4" >&2
@EXTRA@
touch "$root/made"
exit 3
"""


class FreshRunTest(Temporary):
    """Two scenarios whose new command reads different files: each runs again only when what it read changed."""

    def setUp(self):
        """A lab laid out by hand (no repository), and S-001 and S-002 recorded once."""
        super().setUp()
        self.lab = os.path.join(self.top, 'lab')
        lab.own(self.lab)
        os.makedirs(os.path.join(self.lab, 'harness'))
        trees.copied(os.path.join(HERE, 'parity'), os.path.join(self.lab, 'harness', 'parity'), ('__pycache__',))
        shutil.copy2(SCRIPT, os.path.join(self.lab, 'harness', 'parity.py'))
        argv = trees.harness_argv(self.lab)
        for variant, text in (('old', suite.instrumented(OLD, argv)), ('new', suite.stand_in(argv))):
            write(os.path.join(self.lab, variant, 's', 'suite.sh'), SUITE)
            write(os.path.join(self.lab, variant, 's', 'x.sh'), text, 0o755)
        write(os.path.join(self.lab, 'bin', 'docker'), trees.DOCKER, 0o755)
        os.makedirs(os.path.join(self.lab, 'components'))
        self.command(NEW.replace('@EXTRA@', ''))
        for rel in ('lib/a.txt', 'lib/b.txt', 'listed/one.txt'):
            write(os.path.join(self.lab, 'command', rel), rel)
        write(os.path.join(self.lab, 'command', 'profiles', 'product.json'),
              trees.read_text(os.path.join(COMMAND, 'profiles', 'product.json')))  # fmt: skip
        data = lab.read_json(os.path.join(HERE, 'parity', 'matrix.json'))
        data['sides'] = {'P': {**data['sides']['P'], 'script': 's/x.sh', 'suites': ['s'], 'worlds': {}}}
        data['scenarios'] = {name: {'title': 't', 'sources': {'P': {'suite': 's/suite.sh', 'function': function}},
                                    'rows': ['I-001']}
                             for name, function in (('S-001', 'test_one'), ('S-002', 'test_two'))}  # fmt: skip
        self.data = data
        self.held = matrix.Matrix(data)
        self.verdicts = {name: self.ran(name) for name in ('S-001', 'S-002')}

    def command(self, text):
        """Writes the stand-in of the new command."""
        write(os.path.join(self.lab, 'command', 'aiwp-cmds.sh'), text, 0o755)

    def scenario(self, name):
        """A scenario of the lab and its assembled suite."""
        made = runs.Scenario(self.lab, self.held, name, 'P', 'made-of')
        return made, made.text('')

    def ran(self, name, limit=60):
        """Runs a scenario whole; returns its verdict."""
        scenario, text = self.scenario(name)
        scenario.run(text, scenario.key(text), limit, runs.Groups())
        return report.judge(scenario, self.held)

    def stale(self):
        """The scenarios whose recording is not fresh now."""
        found = []
        for name in ('S-001', 'S-002'):
            scenario, text = self.scenario(name)
            if not scenario.recorded(scenario.key(text)):
                found.append(name)
        return found

    def test_both_pass_and_are_fresh(self):
        """Recorded once, both pass, and nothing is stale; what each read is kept."""
        self.assertEqual([one['status'] for one in self.verdicts.values()], ['passed', 'passed'])
        self.assertEqual(self.stale(), [])
        done = lab.read_json(os.path.join(self.lab, 'runs', 'S-002.P', 'done.json'))
        self.assertIn('command/lib/b.txt', done['reads']['files'])
        self.assertNotIn('command/lib/a.txt', done['reads']['files'])
        self.assertEqual(done['reads']['folders']['command/listed'], ['one.txt'])

    def test_a_file_only_one_read(self):
        """Editing a file only S-001 read stales only S-001."""
        write(os.path.join(self.lab, 'command', 'lib', 'a.txt'), 'changed')
        self.assertEqual(self.stale(), ['S-001'])

    def test_a_file_added_where_one_listed(self):
        """A file added in a folder only S-002 listed stales only S-002."""
        write(os.path.join(self.lab, 'command', 'listed', 'two.txt'), 'two')
        self.assertEqual(self.stale(), ['S-002'])

    def test_a_helper_only_one_reaches(self):
        """Editing a helper of the suite only S-002 reaches stales only S-002."""
        path = os.path.join(self.lab, 'old', 's', 'suite.sh')
        write(path, SUITE.replace(': two', ': three'))
        self.assertEqual(self.stale(), ['S-002'])

    def test_a_time_limit_is_never_fresh(self):
        """A recording whose new run met its limit is stale, with nothing changed."""
        with mock.patch.dict(os.environ, {'FRESH_SLEEP': '1'}):
            self.assertEqual(self.ran('S-001', limit=3)['status'], 'failed')
        self.assertEqual(self.stale(), ['S-001'])

    def test_reads_unknown_compare_everything(self):
        """Where access times do not move, a file no scenario read stales both."""
        with mock.patch.object(reads, 'usable', return_value=False):
            for name in ('S-001', 'S-002'):
                self.ran(name)
        done = lab.read_json(os.path.join(self.lab, 'runs', 'S-001.P', 'done.json'))
        self.assertEqual(done['reads'], 'all')
        self.assertEqual(self.stale(), [])
        write(os.path.join(self.lab, 'components', 'tool', 'new.py'), 'x')
        self.assertEqual(self.stale(), ['S-001', 'S-002'])

    def test_a_matrix_change_is_judged_not_run(self):
        """A failed recording, fresh, is judged again with the matrix as it is now and never run: an admission of its
        difference turns it into a pass."""
        self.command(NEW.replace('@EXTRA@', 'echo extra >&2'))
        self.assertEqual(self.ran('S-001')['status'], 'failed')
        self.data['scenarios']['S-001']['admits'] = [{'what': ['text'], 'key': '^stdout of call 1$', 'decision': 'D-1',
                                                       'why': 'the test admits it'}]  # fmt: skip
        self.held = matrix.Matrix(self.data)
        spec = importlib.util.spec_from_file_location('parity_command', SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        one = object.__new__(module.Run)
        one.options = mock.Mock(again=False, judge=False, kept=False, timeout=60)
        one.results, one.held, one.groups = os.path.join(self.lab, 'results'), self.held, runs.Groups()
        one.pool, one.labels = slots.Pool(1), {}
        os.makedirs(one.results)
        lab.write_json(os.path.join(one.results, 'S-001.P.json'), {'status': 'failed'})
        scenario, text = self.scenario('S-001')
        with mock.patch.object(scenario, 'run', side_effect=AssertionError('run')), \
                contextlib.redirect_stdout(io.StringIO()):  # fmt: skip
            verdict = one.one(scenario, text)
        self.assertEqual((verdict['status'], one.labels), ('passed', {'S-001.P': 'judged'}))


if __name__ == '__main__':
    unittest.main()
