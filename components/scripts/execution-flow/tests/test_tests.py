"""The scenarios of the test list: what runs, what does not and why, on one repository brought back by git.

Run by ../test-execution-flow.sh, or by name: python3 -m unittest test_tests.List (from this folder).
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..'), os.path.join(HERE, '..', '..', 'repo-marks')]

import marks  # noqa: E402
from execution_flow import selection, test_runners, tests_of  # noqa: E402

PROGRAM = os.path.join(HERE, '..', 'flow-tests.py')
CONTROL = os.path.join(HERE, '..', '..', 'change-control', 'change-control.py')
FREIGHT = 'python3 freight/tests/test_price.py'
TEST = 'import sys, unittest\nsys.path.insert(0, {folder!r})\nimport price\n\n\nclass Price(unittest.TestCase):\n'
TEST += '    def test_price(self):\n        self.assertEqual(price.price(1), {value})\n\n\n'
TEST += "if __name__ == '__main__':\n    unittest.main()\n"


def write(root, name, text):
    """A file of the repository."""
    path = os.path.join(root, 'acme', name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as file:
        file.write(text)


def build(root):
    """Two parts, freight and tax, with a price.py and its test each."""
    for folder, value in (('freight', 10), ('tax', 20)):
        write(root, f'{folder}/price.py', f'def price(n):\n    return {value} * n\n')
        write(root, f'{folder}/tests/test_price.py', TEST.format(folder=folder, value=value))
    write(root, '.gitignore', '__pycache__/\n')
    repo = os.path.join(root, 'acme')
    marks.run_git(root, 'init', '-q', '-b', 'developer', repo)
    marks.run_git(repo, 'add', '-A')
    marks.run_git(repo, 'commit', '-q', '-m', 'feat: billing-api')


class List(unittest.TestCase):
    """The list, a run and the next list."""

    @classmethod
    def setUpClass(cls):
        """The one repository of these scenarios."""
        for role in ('AUTHOR', 'COMMITTER'):
            os.environ.update({f'GIT_{role}_NAME': 'acme', f'GIT_{role}_EMAIL': 'dev@example.com'})
        cls.world = tempfile.mkdtemp()
        cls.pair = marks.Pair(os.path.join(cls.world, 'root'), build)

    def setUp(self):
        """The repository as built, and an empty data folder."""
        marks.case(self, self.pair)
        self.repo = os.path.join(self.world, 'root', 'acme')
        self.data = tempfile.mkdtemp()

    def call(self, command, *arguments, code=0):
        """A call of the program."""
        line = [sys.executable, '-I', PROGRAM, command, '--repo', self.repo, '--data', self.data, *arguments]
        done = subprocess.run(line, capture_output=True, text=True, check=False)
        self.assertEqual(done.returncode, code, done.stdout + done.stderr)
        return done.stdout

    def list(self):
        """(the tests to run, why each other one does not)."""
        plan = json.loads(self.call('list', '--change-control', CONTROL, '--json'))
        return [item['test'] for item in plan['run']], {item['test']: item['why'] for item in plan['skip']}

    def write(self, name, text):
        """A change in the repository."""
        write(os.path.dirname(self.repo), name, text)

    def price(self, value):
        """The change of these scenarios."""
        self.write('freight/price.py', f'def price(n):\n    return {value} * n + 0\n')

    def test_the_test_of_another_part_with_the_same_name_does_not_run(self):
        """Only the test beside what changed."""
        self.price(10)
        run, skip = self.list()
        self.assertEqual(run, [FREIGHT])
        self.assertIn('it tests tax/price.py, not freight/price.py', skip['python3 tax/tests/test_price.py'])

    def test_what_passed_does_not_run_again_until_it_changes(self):
        """Again with a new content; not with the old one back, nor after its commit."""
        self.price(10)
        self.list()
        self.call('run', '--', *FREIGHT.split())
        self.assertEqual(self.call('passed', FREIGHT), 'all passed\n')
        run, skip = self.list()
        self.assertEqual(run, [])
        self.assertIn('passed on this content', skip[FREIGHT])
        self.price(11)
        self.assertEqual(self.list()[0], [FREIGHT])
        self.call('passed', FREIGHT, code=1)
        self.price(10)
        self.assertEqual(self.list()[0], [])
        marks.run_git(self.repo, 'commit', '-qam', 'fix: the price')
        self.assertEqual(self.list(), ([], {}))

    def test_a_failure_never_leads_to_a_skip(self):
        """The exit code is the one of the test."""
        self.price(12)
        self.list()
        self.call('run', '--', *FREIGHT.split(), code=1)
        self.assertEqual(self.list()[0], [FREIGHT])

    def test_a_test_of_an_unknown_runner(self):
        """It is said and never run; with its runner, it runs alone."""
        self.write('web/a.spec.ts', 'test 1\n')
        self.write('test/x', '')
        control = ('--change-control', CONTROL)
        plan = json.loads(self.call('list', *control, '--json'))
        self.assertEqual((plan['verdict'], plan['run'], plan['no_runner']), ('no-runner', [], ['web/a.spec.ts']))
        self.call('left', *control, code=1)
        runner = ('--runner', 'web => grep test web/{inside}')
        plan = json.loads(self.call('list', *control, *runner, '--json'))
        self.assertEqual([item['test'] for item in plan['run']], ['grep test web/a.spec.ts'])
        self.assertEqual(self.call('run', '--', *plan['run'][0]['test'].split()), 'test 1\n')
        self.call('left', *control, *runner)
        self.call('list', *control, '--runner', 'web => npm test', code=2)

    def test_a_barred_test_shows_the_line_that_says_so(self):
        """The line of its last run, on the content of now; never a short one, nor the one of a test that passed."""
        self.price(12)
        self.list()
        self.call('barred', '--line', 'AssertionError: 12 != 10', FREIGHT, code=1)
        self.assertIn('12 != 10', self.call('run', '--', *FREIGHT.split(), code=1))
        self.assertEqual(self.call('barred', '--line', 'AssertionError:  12 != 10', FREIGHT), 'all barred\n')
        self.call('barred', '--line', 'git: refused: no hooks', FREIGHT, code=1)
        self.call('barred', '--line', '12 != 10', FREIGHT, code=2)
        self.price(13)
        self.call('barred', '--line', 'AssertionError: 12 != 10', FREIGHT, code=1)

    def test_a_merge_asks_whether_something_is_left(self):
        """And the test runs through the program of the workspace, which gets it after its own words."""
        self.price(10)
        control = ('--change-control', CONTROL)
        self.call('left', *control, code=1)
        self.list()
        self.call('run', '--through', f'env -C {self.repo}', '--', *FREIGHT.split())
        self.assertIn('RUN (0)', self.call('left', *control))

    def test_a_suite_never_runs_whole(self):
        """It takes the names of the cases of what changed; one that is all new runs whole."""
        suite = 'python3 -m unittest discover -s freight/tests -p "test_*.py" ${1:+-k "$1"}\n'
        self.write('freight/tests/test-price.sh', suite)
        whole = 'bash freight/tests/test-price.sh'
        self.price(10)
        self.assertNotIn('a suite:', self.call('list', '--change-control', CONTROL))
        marks.run_git(self.repo, 'add', '-A')
        marks.run_git(self.repo, 'commit', '-qm', 'test: the suite')
        self.write('freight/tests/test_price.py', TEST.format(folder='freight', value=11))
        self.price(11)
        self.assertIn('a suite: it runs only with the names', self.call('list', '--change-control', CONTROL))
        self.call('run', '--', *whole.split(), code=2)
        self.call('run', '--', *whole.split(), '--real', code=2)
        self.assertNotIn('error', self.call('run', '--', *whole.split(), 'test_price'))

    def test_only_a_test_of_the_list_runs(self):
        """With what follows it kept beside the result."""
        self.price(10)
        self.call('run', '--', *FREIGHT.split(), code=2)
        self.list()
        self.call('run', '--', 'python3', 'tax/tests/test_price.py', code=2)
        self.call('run', '--', *FREIGHT.split(), 'Price.test_price')
        self.assertIn('(Price.test_price)', self.list()[1][FREIGHT])

    def test_who_calls_what_changed_is_tested(self):
        """One level only; a caller with no test is said."""
        self.write('order/total.py', 'from price import price\n\n\ndef total(n):\n    return price(n)\n')
        self.write('order/tests/test_total.py', '"""Imports total."""\nimport unittest\n')
        self.write('order/show.py', 'from price import price\n\nprint(price(1))\n')
        marks.run_git(self.repo, 'add', '-A')
        marks.run_git(self.repo, 'commit', '-qm', 'feat: the total')
        self.price(10)
        plan = json.loads(self.call('list', '--change-control', CONTROL, '--json'))
        tests = [item['test'] for item in plan['run']]
        self.assertEqual(sorted(tests), sorted([FREIGHT, 'python3 -m unittest order/tests/test_total.py']))
        self.assertEqual(plan['callers'], ['order/show.py'])

    def test_nothing_changed(self):
        """No test."""
        self.assertEqual(self.list(), ([], {}))


class Runners(unittest.TestCase):
    """How one test file of a project runs."""

    def test_the_nearest_folder_wins(self):
        """And a file with a space stays one word."""
        runners = [test_runners.parse(line) for line in ('. => all {path}', 'web/ => web {inside} {name}')]
        for path, command in (
            ('a/b.spec.ts', 'all a/b.spec.ts'),
            ('web/src/b.spec.ts', 'web src/b.spec.ts b'),
            ('webs/a b.ts', "all 'webs/a b.ts'"),
        ):
            self.assertEqual(test_runners.command_of(test_runners.UNKNOWN + path, runners), command)
        self.assertIsNone(test_runners.command_of(test_runners.UNKNOWN + 'a/b.ts', runners[1:]))
        self.assertEqual(test_runners.command_of('bash a.sh', []), 'bash a.sh')

    def test_it_is_kept_by_project(self):
        """The last one of a folder, and never one of a whole suite."""
        data = tempfile.mkdtemp()
        for line in ('web => a {path}', 'api => b {name}', 'web => c {path}'):
            test_runners.keep(data, 'billing-api', line)
        self.assertEqual(test_runners.of(data, 'billing-api'), ['api => b {name}', 'web => c {path}'])
        self.assertEqual(test_runners.of(data, 'other'), [])
        for line in ('web => npm test', 'npm test {path}'):
            self.assertRaises(ValueError, test_runners.keep, data, 'billing-api', line)

    def test_a_line_holds_every_test_with_none(self):
        """In the clone it names, when there is more than one."""
        for clones, lines, files, why in (
            (['/w/a'], ['. => x {path}'], ['b.ts'], ''),
            (['/w/a'], ['web => x {path}'], ['b.ts'], 'no folder of these holds b.ts'),
            (['/w/a'], ['. => x'], ['b.ts'], 'whole suite'),
            (['/w/a', '/w/c'], ['c: . => x {path}'], ['c: b.ts'], ''),
            (['/w/a', '/w/c'], ['c: . => x {path}'], ['a: b.ts'], 'no folder of these holds a: b.ts'),
        ):
            with self.subTest(lines=lines, files=files):
                said = tests_of.runner_wrong(clones, lines, files)
                self.assertEqual(bool(said), bool(why))
                self.assertIn(why, said)


class Judge(unittest.TestCase):
    """The reasons, one by one."""

    def test_each_kind_of_reason(self):
        """Changed, by name, named, and one it does not know: when in doubt the test stays."""
        changes = {'a/flow.py': 'A', 'b/run.sh': 'M'}
        files = [*changes, 'c/flow.sh', 'c/test-flow.sh', 'c/test-all.sh', 'd/test-flow.sh', 'a/tests/test_flow.py']
        for reason, test, kept in (
            ('its test by name: a/flow.py', 'a/tests/test_flow.py', ['a/flow.py']),
            ('its test by name: a/flow.py', 'c/test-flow.sh', []),
            ('its test by name: a/flow.py, with x', 'd/test-flow.sh', ['a/flow.py']),
            ('it names flow.py (line 3 and 1 more)', 'c/test-all.sh', []),
            ('it names run.sh (line 3)', 'c/test-all.sh', ['b/run.sh']),
            ('it holds the fixture b/run.sh', 'c/test-all.sh', ['b/run.sh']),
            ('config: b/run.sh and 1 more', 'c/test-all.sh', ['a/flow.py', 'b/run.sh']),
        ):
            with self.subTest(reason=reason, test=test):
                self.assertEqual(selection.judge([reason], changes, test, files)[0], kept)


if __name__ == '__main__':
    unittest.main()
