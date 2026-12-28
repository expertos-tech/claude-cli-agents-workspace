"""Tests of parity.py and parity/ that need no repository with commits: what a scenario inherits and how the runner
starts it, one scenario run whole from its suite to its verdict against stand-ins of both commands, and a run started
again, in temporary folders (parity_support.py).

Run: python3 -I components/scripts/aiwp-cmds/tests/test_parity_runs.py [<TestCase>[.<test>]...]
"""

import contextlib
import importlib.util
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from parity import compare, lab, matrix, record, report, runs, slots, suite, trees, world  # noqa: E402
from parity_support import COMMAND, HERE, SCRIPT, A, B, Temporary, read_json, write  # noqa: E402


class EnvironmentTest(unittest.TestCase):
    """What a scenario inherits, and how the runner starts it."""

    def test_the_session_and_the_git_of_the_path_survive(self):
        """CLAUDECODE, the session's id and the whole PATH stay; a variable of either command does not."""
        given = {'CLAUDECODE': '1', 'CLAUDE_CODE_SESSION_ID': 's', 'PATH': '/facade:/usr/bin', 'AIWP_DOCKER': 'x',
                 'CAW_TEST_INSTALL': 'x', 'GIT_DIR': 'x', 'AIWP_GIT_FACADE_DEPTH': '1', 'LANG': 'C'}  # fmt: skip
        with mock.patch.dict(os.environ, given, clear=True):
            made = runs.environment({'fixtures': '/lab/t', 'lab': '/lab'}, '/lab/run', False)
            real = runs.environment({'fixtures': '/lab/t', 'lab': '/lab'}, '/lab/run', True)
        for name in ('CLAUDECODE', 'CLAUDE_CODE_SESSION_ID', 'AIWP_GIT_FACADE_DEPTH', 'LANG'):
            self.assertEqual(made[name], given[name])
        self.assertEqual((made['PATH'], real['PATH']),
                         ('/lab/quiet:/lab/bin:/facade:/usr/bin', '/lab/quiet:/facade:/usr/bin'))  # fmt: skip
        for name in ('AIWP_DOCKER', 'CAW_TEST_INSTALL', 'GIT_DIR'):
            self.assertNotIn(name, made)

    def test_no_process_is_left_behind(self):
        """No program of the runner starts a process nobody waits for: a scenario is a child of it, and what the
        terminal session of its own holds ends with it. The matrix is data: the lines a run of the suites is given."""
        parts = ('set' + 'sid', 'no' + 'hup', 'dis' + 'own', r'os\.fork')
        words = re.compile('|'.join(parts))
        folder = os.path.join(HERE, 'parity')
        tests = [
            os.path.join(HERE, name)
            for name in sorted(os.listdir(HERE))
            if name == 'parity_support.py' or (name.startswith('test_parity_') and name.endswith('.py'))
        ]
        for path in (SCRIPT, *tests, *(os.path.join(folder, name) for name in os.listdir(folder))):
            if os.path.isfile(path) and not path.endswith('.json'):
                with open(path, encoding='utf-8') as handle:
                    self.assertIsNone(words.search(handle.read()), path)

    def test_a_limit_ends_the_group(self):
        """A command past its limit goes with what it started."""
        groups = runs.Groups()
        process = groups.start(['bash', '-c', 'sleep 60 & echo $!; wait'], stdout=subprocess.PIPE, text=True)
        self.addCleanup(process.stdout.close)
        child = int(process.stdout.readline())
        self.assertEqual((os.getpgid(child), os.getsid(child)), (process.pid, process.pid))
        groups.end(process)
        self.assertFalse(runs.Groups.send(process.pid, 0))

    def test_nobody_is_waited_for(self):
        """A scenario has no terminal, and what it opens for a person returns at once: git's editors, its pager, and
        those named on a line."""
        with tempfile.TemporaryDirectory() as folder:
            os.makedirs(os.path.join(folder, trees.QUIET))
            for name in trees.PROGRAMS:
                trees.write_program(os.path.join(folder, trees.QUIET, name), trees.RETURNS)
            env = runs.environment({'fixtures': folder, 'lab': folder}, folder, False)
            line = (': </dev/tty && echo terminal; vi x && less y && "$GIT_EDITOR" z && "$GIT_SEQUENCE_EDITOR" z '
                    '&& echo page | "$GIT_PAGER"')  # fmt: skip
            groups = runs.Groups()
            process = groups.start(['bash', '-c', line], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                   stderr=subprocess.DEVNULL, text=True, env=env)  # fmt: skip
            said, _ = process.communicate(timeout=20)
            groups.end(process)
        self.assertEqual((said, process.returncode), ('page\n', 0))

    def test_the_hooks_git_runs_are_not_recorded(self):
        """A call below git, by whatever name of its programs."""
        self.assertTrue(record.by_git(['bash', 'git']))
        self.assertTrue(record.by_git(['git-remote-https']))
        self.assertFalse(record.by_git(['bash', 'python3']))


SUITE = """#!/usr/bin/env bash
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BASE="$(cd "$(mktemp -d)" && pwd -P)"
trap 'rm -rf "$BASE"' EXIT
CURRENT=""
FAILED=0
test_say() {
  mkdir -p "$BASE/ws.$CURRENT/scripts"
  cp "$HERE/x.sh" "$BASE/ws.$CURRENT/scripts/x.sh"
  mkdir "$BASE/ws.$CURRENT/custom"
  OUT="$(bash "$BASE/ws.$CURRENT/scripts/x.sh" say "two words" 2>&1)"
  RC=$?
  [ "$OUT $RC" = "said two words 3" ] || { echo "FAIL $CURRENT: [$OUT] $RC"; FAILED=1; }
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
root="$(sed -n 's/^  "root": "\\(.*\\)",$/\\1/p' "$2")"
echo "said $4" >&2
touch "$root/made"
exit 3
"""


class RunTest(Temporary):
    """One scenario from its suite to its verdict, with stand-ins of both commands and no commit."""

    def setUp(self):
        """A lab laid out by hand: the suite, the old script instrumented, a command of a few lines."""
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
        self.command(NEW)
        write(os.path.join(self.lab, 'command', 'profiles', 'product.json'),
              trees.read_text(os.path.join(COMMAND, 'profiles', 'product.json')))  # fmt: skip
        data = read_json(os.path.join(HERE, 'parity', 'matrix.json'))
        data['sides'] = {'P': {**data['sides']['P'], 'script': 's/x.sh'}}
        data['scenarios'] = {'S-001': {'title': 't', 'sources': {'P': {'suite': 's/suite.sh', 'function': 'test_say'}},
                                       'rows': ['I-001']}}  # fmt: skip
        self.held = matrix.Matrix(data)
        self.scenario = runs.Scenario(self.lab, self.held, 'S-001', 'P', 'made-of')

    def command(self, text):
        """Writes the stand-in of the new command."""
        write(os.path.join(self.lab, 'command', 'aiwp-cmds.sh'), text, 0o755)

    def verdict(self, limit=60):
        """Runs the scenario and judges it."""
        text = self.scenario.text('')
        self.scenario.run(text, self.scenario.key(text), limit, runs.Groups())
        return report.judge(self.scenario, self.held)

    def test_the_same_result_passes(self):
        """Both commands say, leave and end the same; nothing of the fixtures stays, and the recording is known."""
        verdict = self.verdict()
        self.assertEqual((verdict['status'], verdict.get('calls'), verdict['differences']), ('passed', 1, []),
                         report.scenario_text(self.scenario, verdict))  # fmt: skip
        for variant in runs.VARIANTS:
            area = world.Area(self.lab, 0, variant, 's/suite.sh', 'tmp', 'git')
            self.assertEqual((os.listdir(area.t), os.listdir(area.roots['base'])), (['tmp.parityworld'], []))
            self.assertEqual((os.listdir(area.roots['home']), os.listdir(area.cwd)), ([], []))
            self.assertFalse(os.path.exists(os.path.join(self.scenario.folder, variant, 't')))
            self.assertEqual(area.load()['counters']['worldless'], 1)
        text = self.scenario.text('')
        self.assertTrue(self.scenario.recorded(self.scenario.key(text)))
        self.assertFalse(self.scenario.recorded(self.scenario.key(text + '#')))

    def test_a_difference_fails_with_both_outputs(self):
        """Another exit, another text and a file not made are three differences, with the outputs and the logs."""
        self.command('#!/usr/bin/env bash\necho other\nexit 4\n')
        verdict = self.verdict()
        self.assertEqual(verdict['status'], 'failed')
        self.assertEqual([one['what'] for one in verdict['differences']], ['exit', 'text', 'file'])
        said = report.scenario_text(self.scenario, verdict)
        for part in ('said two words', 'other', 'The log of the new run', 'FAIL test_say: [other] 4'):
            self.assertIn(part, said)

    def test_a_world_that_failed_is_not_run(self):
        """A case whose world could not be put in place is not run, with what the harness said: never a verdict."""
        os.makedirs(self.scenario.folder)
        run = {'exit': 97, 'timeout': False, 'start': 0, 'end': 1}
        lab.write_json(os.path.join(self.scenario.folder, 'done.json'),
                       {'key': 'k', 'runs': {'old': {**run, 'world': 'WorldError: x'}, 'new': run}})  # fmt: skip
        verdict = report.judge(self.scenario, self.held)
        self.assertEqual((verdict['status'], verdict['why']), ('not run', 'the world of the case: old: WorldError: x'))

    def test_the_old_run_that_fails_is_told_apart(self):
        """A suite whose own check fails with the old command says nothing of the new one."""
        path = os.path.join(self.lab, 'old', 's', 'suite.sh')
        write(path, SUITE.replace('two words 3"', 'two words 9"'))
        self.assertEqual(self.verdict()['status'], 'old failed')

    def test_the_time_limit(self):
        """A new run that never ends is ended, and fails."""
        self.command('#!/usr/bin/env bash\nsleep 60\n')
        verdict = self.verdict(limit=3)
        self.assertEqual((verdict['status'], verdict['runs']['new']['timeout']), ('failed', True))

    def test_a_scan_that_disappeared_fails(self):
        """An open with a secret whose scan ran in the old command alone is red; the reverse passes, and is said."""
        write(os.path.join(self.lab, 'old', 's', 'suite.sh'), SUITE)
        text = self.scenario.text('')
        self.scenario.run(text, self.scenario.key(text), 60, runs.Groups())
        for variant, status in (('old', 'failed'), ('new', 'passed')):
            calls = {name: os.path.join(self.scenario.folder, name, 'calls') for name in ('old', 'new')}
            store = compare.store.Store(os.path.join(self.scenario.folder, 'objects'))
            log = f'scan {A} --not {B}\nscan {A} --not {B}\n'
            store.write('blob', 'c' * 40, log.encode())
            for name, folder in calls.items():
                for file in sorted(os.listdir(folder)):
                    call = read_json(os.path.join(folder, file))
                    call['state']['files'].pop('top/scan.test_say.log', None)
                    if name == variant:
                        call['state']['files']['top/scan.test_say.log'] = 'c' * 40
                    lab.write_json(os.path.join(folder, file), call)
            verdict = report.judge(self.scenario, self.held)
            self.assertEqual((variant, verdict['status']), (variant, status))
        kept = report.keep(os.path.join(self.lab, 'results', 'scenarios'), self.scenario, verdict)
        said = report.summary(os.path.join(self.lab, 'results'), self.held, {'S-001.P': kept},
                              {'base': A, 'started': 0, 'seconds': 1, 'sides': ['P']})  # fmt: skip
        self.assertIn('more than one secret scan for the same commits (in how many calls), no failure:\n  S-001.P (1)',
                      said)  # fmt: skip
        self.assertIn('scanned 2 times', report.scenario_text(self.scenario, verdict))

    def test_the_checks_that_fail_only_in_the_new_run(self):
        """A check of the suite on a text the decisions let change fails nothing, but is written and counted."""
        write(os.path.join(self.lab, 'old', 's', 'suite.sh'), SUITE)
        text = self.scenario.text('')
        self.scenario.run(text, self.scenario.key(text), 60, runs.Groups())
        for name, line in (('old', 'FAIL test_say: 1'),
                           ('new', 'FAIL test_say: 1\nFAIL test_say: missing [x]\nFAIL x')):  # fmt: skip
            write(os.path.join(self.scenario.folder, name, 'log.txt'), f'{line}\n')
        verdict = report.judge(self.scenario, self.held)
        self.assertEqual((verdict['status'], verdict['checks']), ('passed', ['FAIL test_say: missing [x]']))
        self.assertIn('fail only in the new run: 1\n', report.scenario_text(self.scenario, verdict))
        folder = os.path.join(self.lab, 'results')
        kept = report.keep(os.path.join(folder, 'scenarios'), self.scenario, verdict)
        facts = {'base': A, 'started': 0, 'seconds': 1, 'sides': ['P']}
        self.assertIn('1 in 1 scenarios', report.summary(folder, self.held, {'S-001.P': kept}, facts))
        write(os.path.join(self.scenario.folder, 'new', 'log.txt'), 'FAIL test_say: 1\n')
        verdict = report.judge(self.scenario, self.held)
        kept = report.keep(os.path.join(folder, 'scenarios'), self.scenario, verdict)
        self.assertEqual(verdict['checks'], [])
        self.assertNotIn('only in the new run', report.summary(folder, self.held, {'S-001.P': kept}, facts))

    def test_the_summary(self):
        """The counts, the rows and the reasons, in both files."""
        kept = report.keep(os.path.join(self.lab, 'results', 'scenarios'), self.scenario, self.verdict())
        facts = {'base': A, 'started': 0, 'seconds': 1, 'sides': ['P']}
        folder = os.path.join(self.lab, 'results')
        said = report.summary(folder, self.held, {'S-001.P': kept, 'S-002.P': {'status': 'not run', 'why': 'x'}}, facts)
        self.assertIn('1 passed, 1 not run', said)
        self.assertIn('not run:\n  S-002.P  x', said)
        self.assertEqual(read_json(os.path.join(folder, 'summary.json'))['rows']['I-001']['status'], 'passed')
        self.assertEqual(trees.read_text(os.path.join(folder, 'summary.txt')), said)


class ResumeTest(Temporary):
    """What a run started again does."""

    def run_one(self, recorded, before, **options):
        """Whether a scenario runs, given its recording, its last verdict and the options."""
        spec = importlib.util.spec_from_file_location('parity_command', SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        one = object.__new__(module.Run)
        one.options = mock.Mock(again=False, judge=False, kept=False, timeout=1)
        for name, value in options.items():
            setattr(one.options, name, value)
        one.results, one.held, one.groups = self.top, None, mock.Mock(stopped=False)
        one.pool, one.labels = slots.Pool(1), {}
        lab.write_json(os.path.join(self.top, 'S-001.P.json'), {'status': before})
        scenario = mock.Mock(id='S-001.P')
        scenario.recorded.return_value = recorded
        kept = mock.patch.object(module.report, 'keep', return_value={'status': before})
        with mock.patch.object(module.report, 'judge') as self.judged, kept:
            with contextlib.redirect_stdout(io.StringIO()):
                one.one(scenario, 'text')
        return scenario.run.called

    def test_only_what_is_missing_or_stale(self):
        """A fresh recording is judged again, never run, passed or failed; a stale one runs; --again runs everything
        and --judge nothing."""
        self.assertFalse(self.run_one(True, 'passed'))
        self.assertTrue(self.run_one(False, 'passed'))
        self.assertFalse(self.run_one(True, 'failed'))
        self.assertTrue(self.judged.called)
        self.assertFalse(self.run_one(True, 'old failed'))
        self.assertTrue(self.run_one(True, 'passed', again=True))
        self.assertFalse(self.run_one(True, 'failed', judge=True))
        self.assertFalse(self.run_one(False, 'failed', judge=True))
        self.assertFalse(self.judged.called)

    def test_the_recordings_kept(self):
        """--kept judges a recording of other programs, and runs nothing."""
        self.assertFalse(self.run_one(False, 'failed', judge=True, kept=True))
        self.assertTrue(self.judged.called)


if __name__ == '__main__':
    unittest.main()
