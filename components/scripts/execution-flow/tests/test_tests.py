"""The scenarios of the test list: what runs, what does not and why, on one repository brought back by git.

Run by ../test-execution-flow.sh, or by name: python3 -m unittest test_tests.List (from this folder).
"""

import itertools
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..'), os.path.join(HERE, '..', '..', 'repo-marks'), HERE]

import marks  # noqa: E402
from cases import cases  # noqa: E402
from execution_flow import (  # noqa: E402
    ledger,
    merge_actions,
    mutation,
    projects,
    proof,
    request_actions,
    selection,
    several,
    test_runners,
    tests_config,
    tests_of,
)
from execution_flow.machine import Machine, Refused  # noqa: E402
from execution_flow.side import Side  # noqa: E402
from execution_flow.store import Store  # noqa: E402

PROGRAM = os.path.join(HERE, '..', 'flow-tests.py')
PROOF = os.path.join(HERE, '..', 'diff-proof.py')
CONTROL = os.path.join(HERE, '..', '..', 'change-control', 'change-control.py')
ERRORS = os.path.join(HERE, 'fake-mutation.py')
FLOWS = {'request': request_actions, 'merge': merge_actions}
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
    """Two parts, freight and tax, with a price.py and its test each, on a work branch: a session commits there."""
    for folder, value in (('freight', 10), ('tax', 20)):
        write(root, f'{folder}/price.py', f'def price(n):\n    return {value} * n\n')
        write(root, f'{folder}/tests/test_price.py', TEST.format(folder=folder, value=value))
    write(root, '.gitignore', '__pycache__/\n')
    repo = os.path.join(root, 'acme')
    marks.run_git(root, 'init', '-q', '-b', 'feat/price', repo)
    marks.run_git(repo, 'add', '-A')
    marks.run_git(repo, 'commit', '-q', '-m', 'feat: billing-api')


class Here(Machine):
    """The machine with the real actions of a flow, called here and not as a program. side, actions: of its flow."""

    side = actions = None

    def _call(self, run, *arguments):
        """What the actions program answers."""
        what, name = arguments
        if what == 'act':
            return self.actions.ACTS[name](self.side, run)
        why = self.actions.PROOFS[name](self.side, run)
        return {'ok': not why, 'why': why}

    def at_fix(self, name, data):
        """The token of a run of this flow, at the correction."""
        run = {'id': 'abc123', 'flow': os.path.join(HERE, '..', 'flows', f'{name}.json'), 'skill': name, 'text': ''}
        run |= {'session': '', 'token': 'abc123-0', 'state': 'fix', 'step': 1, 'back': None, 'started': '1'}
        self.store.write({**run, 'visits': {'fix': 1}, 'refused': {}, 'outside': [], 'history': [], 'data': data})
        return run['token']


class List(unittest.TestCase):
    """The list, a run and the next list."""

    @classmethod
    def setUpClass(cls):
        """The one repository of these scenarios."""
        for role in cases('git_roles'):
            os.environ.update({f'GIT_{role}_NAME': 'acme', f'GIT_{role}_EMAIL': 'dev@example.com'})
        cls.world = tempfile.mkdtemp()
        cls.repo = os.path.join(cls.world, 'root', 'acme')
        build(os.path.dirname(cls.repo))
        cls.built = marks.run_git(cls.repo, 'rev-parse', 'HEAD').strip()

    def setUp(self):
        """The repository as built, brought back by the git commands a session may run, and an empty data folder."""
        marks.run_git(self.repo, 'reset', '-q', '--hard', self.built)
        marks.run_git(self.repo, 'clean', '-qfdx')
        self.data = tempfile.mkdtemp()

    def call(self, command, *arguments, code=0):
        """A call of the program."""
        line = [sys.executable, '-I', PROGRAM, command, '--repo', self.repo, '--data', self.data, *arguments]
        done = subprocess.run(line, capture_output=True, text=True, check=False)
        self.assertEqual(done.returncode, code, done.stdout + done.stderr)
        return done.stdout

    def config(self, part):
        """The options with what the project says of its tests."""
        path = os.path.join(self.data, 'tests-config.json')
        with open(path, 'w', encoding='utf-8') as file:
            json.dump({'billing-api': part}, file)
        return '--tests-config', path, '--project', 'billing-api'

    def prove(self, *arguments, code=0):
        """The proof of the change."""
        line = [sys.executable, '-I', PROOF, '--repo', self.repo, '--data', self.data, '--json', *arguments]
        done = subprocess.run(line, capture_output=True, text=True, check=False)
        self.assertEqual(done.returncode, code, done.stdout + done.stderr)
        return json.loads(done.stdout)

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
        runner = self.config({'runners': {'web': 'grep test web/{inside}'}})
        plan = json.loads(self.call('list', *control, *runner, '--json'))
        self.assertEqual([item['test'] for item in plan['run']], ['grep test web/a.spec.ts'])
        self.assertEqual(self.call('run', '--', *plan['run'][0]['test'].split()), 'test 1\n')
        self.call('left', *control, *runner)
        self.call('list', *control, *self.config({'runners': {'web': 'npm test'}}), code=2)
        self.call('list', *control, *self.config({'runner': {}}), code=2)

    def test_every_changed_test_file_is_in_the_list(self):
        """A changed test file of a kind the flows do not know asks for its runner and never leaves in silence; with a
        line, it runs by it. A fixture, a data file and a file of a folder of tests with no name of a test are none."""
        self.write('game/tests/test_player.gd', 'extends Node\n')
        none = (
            'fixtures/test_level.gd',
            'helper.gd',
            'setupTests.js',
            'runTests.ts',
            'test_seed.sql',
            'app-test.properties',
        )
        of_a_tool = ('test_player.gd.uid', 'test_player.gd.acme', 'acme.test.tfvars', '.env.test.example')
        others = {
            'test_in': '1\n',
            'test_input.json': '{}\n',
            'conftest.py': 'import os\n',
            'Acme.Tests.csproj': '<Project/>\n',
        }
        for name, text in {**dict.fromkeys((*none, *of_a_tool), ''), **others}.items():
            self.write(f'game/tests/{name}', text)
        for name in ('settings/test.py', 'config/test.exs', 'config/test.env'):  # how the tests are set up
            self.write(name, '')
        control = ('--change-control', CONTROL)
        plan = json.loads(self.call('list', *control, '--json'))
        self.assertEqual(
            (plan['verdict'], plan['run'], plan['no_runner']), ('no-runner', [], ['game/tests/test_player.gd'])
        )
        self.call('left', *control, code=1)
        runner = self.config({'runners': {'game': 'grep -c extends {path}'}})
        plan = json.loads(self.call('list', *control, *runner, '--json'))
        self.assertEqual([item['test'] for item in plan['run']], ['grep -c extends game/tests/test_player.gd'])
        self.assertEqual((plan['no_runner'], plan['run'][0]['path']), ([], 'game/tests/test_player.gd'))
        self.assertEqual(self.call('run', '--', *plan['run'][0]['test'].split()), '1\n')
        self.call('left', *control, *runner)

    def test_a_test_file_is_asked_for_its_runner_only_when_nothing_runs_it(self):
        """In a folder data of the tests it is a test. Deleted, run by a command of the project (from its folder too) or
        none by its word, it is not asked for; asked for by the command its line makes, it runs once."""
        test = 'data/game/tests/data/test_player.gd'
        self.write(test, 'extends Node\n')
        self.write('data/game/player.gd', 'extends Node\n')
        marks.run_git(self.repo, 'add', '-A')
        marks.run_git(self.repo, 'commit', '-q', '-m', 'test: the player')
        line = f'grep -c extends {test}'
        self.write(test, 'extends Node\n# 2\n')
        self.write('data/game/player.gd', 'extends Node\n# 2\n')
        inside = 'env -C data/game grep -c extends tests/data/test_player.gd'
        given, unasked = {'paths': {'data/game/player.gd': [line]}}, {'none': {'data/game/': 'made by a tool'}}
        from_it = {'paths': {'data/game/player.gd': [inside]}}
        for config, run, asked in (
            ({}, [], [test]),
            (given, [line], []),
            (from_it, [inside], []),
            (unasked, [], []),
        ):
            with self.subTest(config=config):
                plan = json.loads(self.call('list', '--change-control', CONTROL, *self.config(config), '--json'))
                self.assertEqual(([item['test'] for item in plan['run']], plan['no_runner']), (run, asked))
        by_line = self.config({'runners': {'data/game': 'env -C data/game grep -c extends {inside}'}})
        plan = json.loads(self.call('list', '--change-control', CONTROL, *by_line, '--asked', inside, '--json'))
        self.assertEqual([item['test'] for item in plan['run']], [inside])
        os.remove(os.path.join(self.repo, test))
        # the first with no extension: its shebang says it is code
        asked = ['game/tests/playerTest.gd', 'game/tests/test-install', 'game/tests/test.gd']
        for name in asked:
            self.write(name, '#!/usr/bin/env bash\n')
        plan = json.loads(self.call('list', '--change-control', CONTROL, '--json'))
        self.assertEqual(plan['no_runner'], asked)
        for name in asked:
            os.remove(os.path.join(self.repo, name))
        self.assertEqual(json.loads(self.call('list', '--change-control', CONTROL, '--json'))['no_runner'], [])

    def test_the_line_of_the_project_wins_over_the_guess(self):
        """A Python test of a folder with a runner line runs by that line, never by python3; with none, as before."""
        self.price(10)
        control = ('--change-control', CONTROL)
        runner = self.config({'runners': {'freight': 'grep -c price {path}'}})
        plan = json.loads(self.call('list', *control, *runner, '--json'))
        self.assertEqual([item['test'] for item in plan['run']], ['grep -c price freight/tests/test_price.py'])
        self.assertEqual(plan['run'][0]['path'], 'freight/tests/test_price.py')
        self.assertEqual(self.call('run', '--', *plan['run'][0]['test'].split()), '3\n')
        self.call('left', *control, *runner)
        other = self.config({'runners': {'tax': 'grep -c price {path}'}})
        self.assertEqual(
            [item['test'] for item in json.loads(self.call('list', *control, *other, '--json'))['run']], [FREIGHT]
        )

    def test_each_file_of_a_guess_runs_by_its_line(self):
        """One guess runs every test of a folder, or of a package: with a line, each file it was named for runs, the
        runner of the package too when it is one of them, and none is left out."""
        for case in cases('each_file_of_a_guess_runs_by_its_line'):
            self.setUp()
            for name, text in case['there'].items():
                self.write(name, text)
            marks.run_git(self.repo, 'add', '-A')
            marks.run_git(self.repo, 'commit', '-q', '--allow-empty', '-m', 'test: acme')
            for name, text in case['changed'].items():
                self.write(name, text)
            for config, tests in (({}, case['guessed']), ({'runners': case['runners']}, case['by_line'])):
                with self.subTest(changed=[*case['changed']], config=config):
                    line = ('list', '--change-control', CONTROL, *self.config(config), '--json')
                    plan = json.loads(self.call(*line))
                    self.assertEqual(sorted(item['test'] for item in plan['run']), tests)

    def test_a_test_with_any_name_runs_by_its_line(self):
        """One the project names for a file, and one the person asks for."""
        self.write('img/check_export.py', 'import unittest\n')
        marks.run_git(self.repo, 'add', '-A')
        marks.run_git(self.repo, 'commit', '-q', '-m', 'test: the export')
        self.write('img/export.py', 'WIDTH = 3\n')
        by_line = {'runners': {'img': 'box {path}'}}
        named = {'paths': {'img/export.py': ['img/check_export.py']}}
        for config, asked in (({**by_line, **named}, ()), (by_line, ('--asked', 'img/check_export.py'))):
            with self.subTest(config=config):
                line = ('list', '--change-control', CONTROL, *self.config(config), *asked, '--json')
                plan = json.loads(self.call(*line))
                self.assertEqual([item['test'] for item in plan['run']], ['box img/check_export.py'])
        line = ('list', '--change-control', CONTROL, *self.config({**by_line, **named}))
        plan = json.loads(self.call(*line, '--asked', 'box img/check_export.py', '--json'))
        (one,) = plan['run']
        self.assertEqual((one['test'], one['path']), ('box img/check_export.py', 'img/check_export.py'))
        self.assertEqual(one['paths'], ['.', 'img/check_export.py', 'img/export.py'])

    def test_a_test_that_runs_only_in_its_image(self):
        """From a module the machine does not have to a pass by the line of the project: by runner-wrong, and by the
        answer of the person. The failure counts, its message points there, and the guess is never taken again."""
        line, same = (f'img => {before}python3 -m unittest {{path}}' for before in ('bash img/in-image.sh ', ''))
        self.write('img/in-image.sh', 'PYTHONPATH=img/inside exec "$@"\n')
        self.write('img/inside/only_in_image.py', 'WIDTH = 3\n')
        marks.run_git(self.repo, 'add', '-A')
        marks.run_git(self.repo, 'commit', '-q', '-m', 'build: the image')
        test = 'import unittest\n\nimport only_in_image\n\n\nclass Size(unittest.TestCase):\n'
        test += '    def test_width(self):\n        self.assertEqual(only_in_image.WIDTH, 3)\n'
        self.write('img/tests/test_size.py', test)
        ways = (('runner-wrong', 'find-runner', 'found'), ('need-person', 'ask-person', 'runner'))
        for (name, actions), (ends, state, gives) in itertools.product(FLOWS.items(), ways):
            self.data = tempfile.mkdtemp()
            os.makedirs(os.path.join(self.data, 'runs'))
            side = Side(self.data, os.path.join(HERE, '..', 'sides', 'product.json'))
            side.data, side.config['changeControl'] = self.data, CONTROL
            based = mock.patch.object(actions, 'bases', lambda *_: {self.repo: 'HEAD'})
            with self.subTest(flow=name, ends=ends), based:
                _verdict, listed = tests_of.list_all(side, [self.repo], {self.repo: 'HEAD'}, name)
                self.assertEqual(listed['tests'], ['python3 -m unittest img/tests/test_size.py'])
                done = tests_of.call(side, 'run', self.repo, '--', *listed['tests'][0].split())
                verdict, said = proof.judge(self.repo, self.data, listed['tests'][0], done)
                self.assertEqual(verdict, 'failed')
                for word in ("No module named 'only_in_image'", 'may be the environment', 'runner-wrong'):
                    self.assertIn(word, said['message'])
                machine = Here(Store(self.data))
                machine.side, machine.actions = side, actions
                data = {'work': 'w', 'clones': [self.repo], 'failures': listed['tests'], 'message': said['message']}
                token = machine.at_fix(name, data)
                run = machine.done(token, ends, {})
                self.assertEqual(run['state'], state)
                with self.assertRaisesRegex(Refused, 'is how it ran when it failed'):
                    machine.done(run['token'], gives, {'runner': same})
                run = machine.done(run['token'], gives, {'runner': line})
                by_line = 'bash img/in-image.sh python3 -m unittest img/tests/test_size.py'
                self.assertEqual((run['state'], run['data']['tests']), ('test', [by_line]))
                self.assertEqual(tests_of.call(side, 'run', self.repo, '--', *by_line.split()).returncode, 0)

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

    def test_errors_that_could_not_be_prepared(self):
        """The tool broke: it holds no work and is said, never a test that failed."""
        options = self.errors()
        self.price(10)
        self.write('freight/made/bin', 'a file where a folder goes\n')
        found = self.prove(*options, '--by', 'merge')
        self.assertEqual((found['failed'], found['survived']), ([], []))
        self.assertTrue(any('the tool broke' in line for line in found['not-mutated']))

    def test_who_calls_what_changed_is_tested(self):
        """One level only: the caller of a caller stays out; a caller with no test is said."""
        self.write('order/total.py', 'from price import price\n\n\ndef total(n):\n    return price(n)\n')
        self.write('order/tests/test_total.py', '"""Imports total."""\nimport unittest\n')
        self.write('order/show.py', 'from price import price\n\nprint(price(1))\n')
        self.write('order/invoice.py', 'from total import total\n\n\ndef invoice(n):\n    return total(n)\n')
        self.write('order/tests/test_invoice.py', '"""Imports invoice."""\nimport unittest\n')
        marks.run_git(self.repo, 'add', '-A')
        marks.run_git(self.repo, 'commit', '-qm', 'feat: the total')
        self.price(10)
        plan = json.loads(self.call('list', '--change-control', CONTROL, '--json'))
        tests = [item['test'] for item in plan['run']]
        self.assertEqual(sorted(tests), sorted([FREIGHT, 'python3 -m unittest order/tests/test_total.py']))
        self.assertEqual(plan['callers'], ['order/show.py'])

    def test_one_call_proves_the_change(self):
        """Every test of it runs once; a failure says why, with no need to read its log."""
        control = ('--change-control', CONTROL)
        self.price(10)
        found = self.prove(*control)
        self.assertEqual([item['test'] for item in found['passed']], [FREIGHT])
        found = self.prove(*control)
        self.assertEqual((found['passed'], found['already']), ([], 1))
        self.price(12)
        failed = self.prove(*control, code=1)['failed'][0]
        self.assertEqual((failed['test'], '12 != 10' in failed['message']), (FREIGHT, True))
        self.assertTrue(os.path.isfile(failed['log']))
        self.price(10)
        self.assertEqual(self.prove('--only', FREIGHT)['already'], 1)

    def shop(self, tools=True):
        """The options of a project of an invented tool, which says what it does; its dependencies are not there."""
        self.write('freight/shop.json', '{"lint": "tidy"}\n')
        self.write('freight/shop.lock', '1\n')
        self.write('.gitignore', '__pycache__/\nmade/\n')
        part = {'kinds': [cases('a_kind_of_project')], **({'tools': {'shop': 'env -C {root}'}} if tools else {})}
        return '--change-control', CONTROL, *self.config(part)

    def steps(self, found, kind='passed'):
        """The program of what passed, or of another part of an answer."""
        return [(item['test'].split() + [''] * 3)[3] for item in found[kind]]

    def errors(self, tool=ERRORS, each=False, own=None):
        """The options of a merge of that project, with a tool that puts errors in its code; each: an error runs every
        test file of its run, one after the other; own: the runner of tests of the tool itself."""
        self.shop()
        more = cases('errors_put_in_a_kind_of_project')
        more['mutation']['run'] = more['mutation']['run'].replace('{tool}', f'python3 {tool}')
        if each:
            more['test'][0]['mutation'] = {'stops': cases('every_test_of_a_run')}
        if own:
            more['test'][0]['mutation']['options'] = {'testRunner': own}
        kind = {**cases('a_kind_of_project'), 'lint': [], **more}
        return '--change-control', CONTROL, *self.config({'kinds': [kind], 'tools': {'shop': 'env -C {root}'}})

    def test_an_error_no_test_sees_needs_an_answer(self):
        """Only by a merge, only on the lines that changed; the gate asks for it too, and an answer holds."""
        options = self.errors()
        self.price(10)
        self.assertEqual(self.prove(*options)['survived'], [])
        merge = (*options, '--by', 'merge')
        self.call('left', *merge, code=1)
        found = self.prove(*merge, code=1)['survived'][0]
        named = [one['say'] for one in found['survivors']]
        self.assertEqual((found['put'], named), (2, ['freight/price.py:2: + 0 became - 0']))
        self.assertFalse(os.path.exists(os.path.join(self.repo, 'freight', 'made', 'work')))
        self.call('left', *merge, code=1)
        self.call('passed', found['test'], code=1)
        ledger.Ledger(self.data).answer({found['survivors'][0]['id']: {'what': named[0], 'why': 'the same price'}})
        self.call('passed', found['test'])
        self.call('left', *merge)
        self.assertEqual(self.prove(*merge)['already'], 2)

    def test_a_better_test_sees_the_error(self):
        """The errors are put again when a test changes, and wait for a test that fails."""
        merge = (*self.errors(), '--by', 'merge')
        self.write('freight/price.py', 'def price(n):\n    return 10 * n\n\n\ndef double(n):\n    return 2 * n\n')
        found = self.prove(*merge, code=1)['survived'][0]
        self.assertEqual(found['survivors'][0]['say'], 'freight/price.py:6: * n became + n')
        test = TEST.format(folder='freight', value=10)
        seen = '        self.assertEqual(price.double({n}), {value})\n\n\nif'
        self.write('freight/tests/test_price.py', test.replace('\n\nif', seen.format(n=3, value=7), 1))
        self.assertEqual(self.prove(*merge, code=1)['waiting'], [found['test']])
        self.write('freight/tests/test_price.py', test.replace('\n\nif', seen.format(n=3, value=6), 1))
        self.assertIn(found['test'], [item['test'] for item in self.prove(*merge)['passed']])

    def test_a_step_of_a_request_puts_errors_in_its_own_lines_out_of_its_time(self):
        """A step of a request puts errors in the lines it changed since its base, and a survivor waits for its answer;
        their time stays out of the 15 minutes after which the person is asked, which a merge counts."""
        options = self.errors()
        request, merge = (*options, '--by', 'request'), (*options, '--by', 'merge')
        self.write('freight/price.py', 'def price(n):\n    return 5 * n * 2\n\n\ndef double(n):\n    return 2 * n\n')
        test = TEST.format(folder='freight', value=10)
        seen = '        self.assertEqual(price.double(3), 6)\n\n\nif'
        self.write('freight/tests/test_price.py', test.replace('\n\nif', seen, 1))
        marks.run_git(self.repo, 'commit', '-qam', 'feat: the double of a price')
        base = marks.run_git(self.repo, 'rev-parse', 'HEAD').strip()
        self.write('freight/price.py', 'def price(n):\n    return 10 * n + 0\n\n\ndef double(n):\n    return 2 * n\n')
        self.assertEqual([given for _paths, given in self.errors_in(*request, '--base', base)], [['price.py:2-2']])
        found = self.prove(*request, '--base', base, code=1)['survived'][0]
        self.assertEqual([one['say'] for one in found['survivors']], ['freight/price.py:2: + 0 became - 0'])
        plan = json.loads(self.call('list', *request, '--base', base, '--json'))
        self.assertEqual((plan['apart']['seconds'], plan['apart']['unknown'] > 0, plan['unknown']), (0, True, []))
        errors = [item['test'] for item in plan['run'] if item['why'].startswith(('errors put', 'the tool that puts'))]
        for item in plan['run']:
            took = 1000.0 if item['test'] in errors else 10.0
            ledger.Ledger(self.data).add({'test': item['test'], 'passed': True, 'seconds': took, 'content': {}})
        plan = json.loads(self.call('list', *request, '--base', base, '--json'))
        apart = plan['apart']
        self.assertEqual((plan['verdict'], apart['tests']), ('some', len(errors)))
        self.assertEqual(apart['seconds'], 1000.0 * len(errors))
        self.assertLess(plan['seconds'], 15 * 60)
        self.assertIn('APART: ', self.call('list', *request, '--base', base))
        plan = json.loads(self.call('list', *merge, '--base', base, '--json'))
        self.assertEqual((plan['verdict'], plan['apart']['tests']), ('too-long', 0))

    def test_an_answer_of_before_goes_with_the_result_that_holds(self):
        """The why of a survivor answered in a step comes back in the list of the merge, whose file gets no error."""
        options = self.errors()
        self.price(10)
        found = self.prove(*options, '--by', 'request', code=1)['survived'][0]
        said = found['survivors'][0]
        ledger.Ledger(self.data).answer({said['id']: {'what': said['say'], 'why': 'the same price'}})
        merge = (*options, '--by', 'merge')
        plan = json.loads(self.call('list', *merge, '--json'))
        self.assertEqual(plan['explained'], [f'{said["say"]}: the same price'])
        self.assertEqual([item for item in plan['run'] if item.get('step') == 'mutation'], [])
        self.write('freight/price.py', 'def price(n):\n    return 10 * n + 0\n\n\n# the price of a freight\n')
        self.assertEqual(json.loads(self.call('list', *merge, '--json'))['explained'], [])
        self.assertEqual(self.prove(*merge)['survived'], [])
        self.assertEqual(json.loads(self.call('list', *merge, '--json'))['explained'], plan['explained'])

    def test_the_errors_leave_out_a_test_the_person_went_on_without(self):
        """They neither wait for a test a protection barred nor run it; a file with no other test gets none, said."""
        request = (*self.errors(each=True), '--by', 'request')
        self.price(10)
        plan = json.loads(self.call('list', *request, '--json'))
        barred = next(item['test'] for item in plan['run'] if 'step' not in item)
        plan = json.loads(self.call('list', *request, '--without', barred, '--json'))
        self.assertEqual([item for item in plan['run'] if item.get('step') == 'mutation'], [])
        only = 'a protection barred its only test, and the person went on with no proof of it'
        self.assertEqual(plan['not_mutated'], [f'freight/price.py: {only}'])
        test = TEST.format(folder='freight', value=10)
        self.write('freight/tests/price_test.py', test)
        plan = json.loads(self.call('list', *request, '--json'))
        errors = next(item for item in plan['run'] if item.get('step') == 'mutation')
        self.assertIn(barred, errors['after'])
        both = ['freight/tests/price_test.py', 'freight/tests/test_price.py']
        self.assertEqual(errors['tests'], {'freight/price.py': both})
        plan = json.loads(self.call('list', *request, '--without', barred, '--json'))
        self.assertIn(barred, [item['test'] for item in plan['skip']])
        self.assertEqual(plan['not_mutated'], [])
        errors = next(item for item in plan['run'] if item.get('step') == 'mutation')
        self.assertEqual(errors['tests'], {'freight/price.py': both[:1]})
        self.assertNotIn(barred, errors['after'])
        found = self.prove('--only', *(item['test'] for item in plan['run']), code=1)
        self.assertEqual([item['test'] for item in found['survived']], [errors['test']])
        self.assertNotIn(barred, [item['test'] for item in found['passed']])

    def errors_in(self, *options):
        """What each run of errors of the list of now puts them in: (its files, the lines given to the tool)."""
        plan = json.loads(self.call('list', *options, '--json'))
        return [(item['paths'], item['options']['mutate']) for item in plan['run'] if item.get('step') == 'mutation']

    def test_only_the_file_that_changed_gets_its_errors_again(self):
        """Two files of one run pass; once one of them and its test change, only it gets errors again, with its own
        tests; each then holds the result of another run, no error is put again, and the gate takes it."""
        merge = (*self.errors(each=True), '--by', 'merge')
        self.write('freight/price.py', 'def price(n):\n    return 5 * n * 2\n')
        self.write('freight/fee.py', 'def fee(n):\n    return 2 * n\n')
        test = TEST.format(folder='freight', value=2).replace('price', 'fee').replace('Price', 'Fee')
        self.write('freight/tests/test_fee.py', test)
        files = ['freight/fee.py', 'freight/price.py', 'freight/tests/test_fee.py', 'freight/tests/test_price.py']
        self.assertEqual(self.errors_in(*merge), [(files, ['fee.py:1-2', 'price.py:2-2'])])
        self.assertEqual(self.prove(*merge)['survived'], [])
        self.assertEqual(self.errors_in(*merge), [])
        self.call('left', *merge)
        self.write('freight/fee.py', 'def fee(n):\n    return 1 * n * 2\n')
        self.write('freight/tests/test_fee.py', test + '\n')
        self.assertEqual(self.errors_in(*merge), [(files[::2], ['fee.py:1-2'])])
        self.call('left', *merge, code=1)
        self.assertEqual(self.prove(*merge)['survived'], [])
        self.assertEqual(self.errors_in(*merge), [])
        self.call('left', *merge)

    def test_a_file_over_the_limit_holds_no_work(self):
        """The errors of one file fill the limit: the other is said, and the gate takes the run that passed."""
        merge = (*self.errors(each=True), '--by', 'merge')
        self.write('freight/price.py', 'def price(n):\n    return 5 * n * 2\n')
        self.write('freight/fee.py', 'def fee(n):\n    n = n\n    return 2 * n\n')
        test = TEST.format(folder='freight', value=2).replace('price', 'fee').replace('Price', 'Fee')
        self.write('freight/tests/test_fee.py', test)
        self.assertIn('freight/price.py: 1 changed lines, over the 3', self.prove(*merge)['not-mutated'][0])
        self.assertEqual(self.errors_in(*merge), [])
        self.assertIn('NO ERRORS PUT IN: freight/price.py: 1 changed lines', self.call('left', *merge))

    def test_a_file_changed_in_two_steps_gets_errors_on_all_its_lines(self):
        """Each step passed on the lines it changed; from the base of the work, the lines of both get errors."""
        merge = (*self.errors(), '--by', 'merge')
        base = marks.run_git(self.repo, 'rev-parse', 'HEAD').strip()
        self.write('freight/price.py', 'def price(n):\n    return 5 * n * 2\n')
        marks.run_git(self.repo, 'commit', '-qam', 'feat: the price in two parts')
        first = marks.run_git(self.repo, 'rev-parse', 'HEAD').strip()
        self.assertEqual(self.prove(*merge, '--base', base)['survived'], [])
        self.write('freight/price.py', 'def price(n):\n    return 5 * n * 2\n\n\ndef double(n):\n    return 2 * n\n')
        test = TEST.format(folder='freight', value=10)
        seen = '        self.assertEqual(price.double(3), 6)\n\n\nif'
        self.write('freight/tests/test_price.py', test.replace('\n\nif', seen, 1))
        marks.run_git(self.repo, 'commit', '-qam', 'feat: the double of a price')
        self.assertEqual(self.prove(*merge, '--base', first)['survived'], [])
        self.assertEqual(self.errors_in(*merge, '--base', first), [])
        files = ['freight/price.py', 'freight/tests/test_price.py']
        self.assertEqual(self.errors_in(*merge, '--base', base), [(files, ['price.py:2-2', 'price.py:5-6'])])

    def test_a_runner_of_the_tool_that_breaks_gives_way_to_the_command(self):
        """The invented tool has no runner of its own: the errors are put again, and the one no test sees is said."""
        merge = (*self.errors(each=True, own='jest'), '--by', 'merge')
        self.write('freight/price.py', 'def price(n):\n    n = n + 0\n    return 5 * n * 2\n')
        found = self.prove(*merge, code=1)
        self.assertEqual([one['say'][:18] for one in found['survived'][0]['survivors']], ['freight/price.py:2'])
        self.assertEqual(found['not-mutated'], [])

    def test_a_tool_that_breaks_holds_no_work(self):
        """It says nothing of the tests: the files that got no error are said, as the ones over the limit are."""
        merge = (*self.errors(tool='/nowhere/tool.py'), '--by', 'merge')
        self.write('freight/price.py', 'def price(n):\n' + '    n = n + 0\n' * 4 + '    return 10 * n\n')
        over, broke = self.prove(*merge)['not-mutated']
        self.assertIn('freight/price.py: 1 changed lines, over the 3', over)
        self.assertIn('the tool broke', broke)

    def test_a_tool_that_broke_in_a_step_is_said_at_the_merge(self):
        """The merge puts no error again on the same content, and still says which files got none."""
        options = self.errors(tool='/nowhere/tool.py')
        self.price(10)
        said = self.prove(*options, '--by', 'request')['not-mutated']
        self.assertIn('the tool broke', said[0])
        plan = json.loads(self.call('list', *options, '--by', 'merge', '--json'))
        self.assertEqual((plan['run'], plan['not_mutated']), ([], said))

    def test_the_build_comes_before_the_tests(self):
        """The dependencies, the lint, the build, then the tests; what passed stays out, but the build a test needs."""
        options = self.shop()
        self.price(10)
        found = self.prove(*options)
        self.assertEqual(self.steps(found), ['sh', 'awk', 'grep', ''])
        of_tool = {
            item.get('step', 'test'): bool(item['tool']) for item in proof.last_list(self.repo, self.data)['run']
        }
        self.assertEqual(of_tool, {'install': True, 'lint': True, 'build': True, 'test': False})
        found = self.prove(*options)
        self.assertEqual((found['passed'], found['already']), ([], 1))
        self.call('left', *options)
        self.write('freight/CHANGELOG.md', '# Freight\n')
        self.assertEqual(self.prove(*options)['passed'], [])
        self.write('freight/tests/test_price.py', TEST.format(folder='freight', value=10) + '\n')
        self.assertEqual(self.steps(self.prove(*options)), ['awk', 'grep', ''])

    def test_with_no_build_no_test_starts(self):
        """The build that failed comes back with what it said; once it is right, only what is left runs."""
        options = self.shop()
        self.write('freight/price.py', 'def cost(n):\n    return 10 * n\n')
        found = self.prove(*options, code=1)
        self.assertEqual((self.steps(found, 'failed'), found['waiting']), (['grep'], [FREIGHT]))
        named = [item['test'] for item in found['failed']]
        self.price(10)
        self.assertEqual(self.steps(self.prove('--only', *named)), ['grep'])
        self.assertEqual(self.steps(self.prove(*options)), ['awk', 'grep', ''])

    def test_a_build_that_writes_a_file_of_the_repository(self):
        """It builds again on what it wrote; one that never ends the same proves nothing."""
        self.write('freight/shop.json', '{}\n')
        self.price(10)
        for line, code in cases('a_build_that_writes'):
            kind = {'tool': 'shop', 'manifest': 'shop.json', 'files': ['*.py'], 'build': [{'run': line}]}
            options = self.config({'kinds': [kind], 'tools': {'shop': 'env -C {root}'}})
            with self.subTest(line):
                found = self.prove('--change-control', CONTROL, *options, code=code)
                self.assertEqual(len(found['failed']), code)
                self.assertIn('it broke' if 'broke' in line else '', found['failed'][0]['message'] if code else '')

    def test_the_lint_comes_back_with_the_tests(self):
        """Both in one answer: a lint that fails holds no test."""
        options = self.shop()
        self.write('freight/price.py', 'def price(n):\n    return 10 * n  # TODO\n')
        found = self.prove(*options, code=1)
        self.assertEqual((self.steps(found, 'failed'), found['waiting']), (['awk'], []))
        self.assertIn(FREIGHT, [item['test'] for item in found['passed']])

    def test_a_tool_nobody_said_how_to_run(self):
        """It is asked, once, and nothing runs before."""
        options = self.shop(tools=False)
        self.price(10)
        found = self.prove(*options, code=3)
        self.assertEqual((found['no-runner'], found['passed']), (['tool:shop'], []))

    def test_a_run_of_no_test_proves_nothing(self):
        """A filter that finds no test passes for the runner, never here."""
        control = ('--change-control', CONTROL)
        self.write('order/show.py', 'print(1)\n')
        line = "echo 'No test matches the given testcase filter' {files}"
        found = self.prove(*control, *self.config({'paths': {'order/show.py': [line]}}), code=1)
        self.assertIn('No test matches', found['failed'][0]['message'])

    def test_why_a_test_failed(self):
        """The lines that say it, else the last ones; a clone with nothing installed is said first."""
        for lines, why in cases('why_a_test_failed'):
            with self.subTest(lines=lines):
                self.assertEqual(proof.why_failed(lines), why)

    def test_a_protection_is_no_failure(self):
        """The line of its refusal comes with it."""
        self.write('freight/price.py', "raise SystemExit('git: refused: a commit on developer')\n")
        found = self.prove('--change-control', CONTROL, code=1)
        self.assertEqual((found['failed'], found['barred'][0]['line']), ([], 'git: refused: a commit on developer'))

    def test_an_allowed_test_runs_by_its_own_way_and_counts(self):
        """The one a protection barred, by what runs it with no judge; another one stays barred."""
        self.price(10)
        judge = ('--through', "sh -c 'echo refused: it leaves the clone; exit 1'")
        self.assertEqual(len(self.prove('--change-control', CONTROL, *judge, code=1)['barred']), 1)
        allowed = ('--through-allowed', f'env -C {self.repo}', '--allowed')
        self.assertEqual(len(self.prove(*judge, *allowed, 'another', '--only', FREIGHT, code=1)['barred']), 1)
        found = self.prove(*judge, *allowed, FREIGHT, '--only', FREIGHT)
        self.assertEqual([item['test'] for item in found['passed']], [FREIGHT])
        self.assertEqual(self.prove('--only', FREIGHT)['already'], 1)

    def test_what_no_test_reaches_is_said_and_stops_the_proof(self):
        """Until the project says how it is proven; never the tests themselves, nor what its language needs none of."""
        control = ('--change-control', CONTROL)
        self.price(10)
        self.write('order/show.py', 'print(1)\n')
        self.write('order/tests/helper.py', 'ONE = 1\n')
        self.write('README.md', '# Billing\n')
        found = self.prove(*control, code=3)
        self.assertEqual((found['not-tested'], found['passed']), (['order/show.py'], []))
        self.assertEqual(self.prove(*control, *self.config({'none': {'order/show.py': 'a demo'}}))['not-tested'], [])
        line = self.config({'paths': {'order/show.py': ['tax/tests/test_price.py']}})
        found = self.prove(*control, *line)
        self.assertEqual([item['test'] for item in found['passed']], ['python3 tax/tests/test_price.py'])

    def test_the_test_of_a_folder(self):
        """It runs when anything in it changes, a command too; it proves a file only when it is given it."""
        control = ('--change-control', CONTROL)
        self.write('order/show.py', 'print(1)\n')
        rules = {'order/': ['tax/tests/test_price.py', 'grep -c print', 'order/tests/gone.py']}
        plan = json.loads(self.call('list', *control, '--json', *self.config({'paths': rules})))
        self.assertEqual([item['test'] for item in plan['run']], ['grep -c print', 'python3 tax/tests/test_price.py'])
        self.assertEqual((plan['not_tested'], plan['gone']), (['order/show.py'], ['order/: order/tests/gone.py']))
        found = self.prove(*control, *self.config({'paths': {'order/': ['grep -c print {files}']}}))
        self.assertEqual([item['test'] for item in found['passed']], ['grep -c print order/show.py'])

    def test_a_check_of_a_file_that_fails(self):
        """What change-control finds wrong in it stops the proof."""
        self.write('README.md', '# Billing\n\n[a route of the site](/orders)\n')
        self.write('web/tsconfig.app.json', '// the options of the app\n{}\n')
        self.assertEqual(self.prove('--change-control', CONTROL)['checks'], [])
        self.write('README.md', '# Billing\n\n[the api](api.md)\n')
        self.assertIn('link to missing api.md', self.prove('--change-control', CONTROL, code=1)['checks'][0])

    def test_the_tests_asked_for(self):
        """With only a document changed they are of the list, whole; again after any change, never on the same content;
        one that is not there stops the list."""
        control = ('--change-control', CONTROL)
        self.write('README.md', '# Billing\n')
        self.assertEqual(self.list()[0], [])
        asked = ('--asked', 'freight/tests/test_price.py', '--asked', 'grep -c price tax/price.py')
        plan = json.loads(self.call('list', *control, '--json', *asked))
        self.assertEqual([item['test'] for item in plan['run']], ['grep -c price tax/price.py', FREIGHT])
        self.assertEqual([(item['why'], 'suite' in item) for item in plan['run']], [('asked for', False)] * 2)
        self.call('run', '--', *FREIGHT.split())
        plan = json.loads(self.call('list', *control, '--json', *asked))
        self.assertEqual([item['test'] for item in plan['run']], ['grep -c price tax/price.py'])
        self.call('left', *control)
        self.assertIn('grep -c price', self.call('left', *control, *asked, code=1))  # what the gate of a merge runs
        self.write('README.md', '# The billing\n')
        plan = json.loads(self.call('list', *control, '--json', *asked))
        self.assertEqual(len(plan['run']), 2)
        self.call('list', *control, '--asked', 'freight/tests/gone.py', code=2)

    def test_a_file_a_test_names_by_parts(self):
        """The test that puts its name together runs; one no test names is said, though its language needs none."""
        control = ('--change-control', CONTROL)
        self.write('web/contrast.test.ts', 'read(`styles/identity-${id}.css`)\n')
        marks.run_git(self.repo, 'add', '-A')
        marks.run_git(self.repo, 'commit', '-q', '-m', 'test: the contrast')
        self.write('web/styles/identity-blue.css', 'a { color: blue }\n')
        self.write('web/styles/print.css', 'a { color: black }\n')
        plan = json.loads(
            self.call('list', *control, '--base', 'HEAD', '--json', *self.config({'runners': {'web': 'grep x {path}'}}))
        )
        self.assertEqual([item['test'] for item in plan['run']], ['grep x web/contrast.test.ts'])
        self.assertEqual([line.partition(':')[0] for line in plan['only_judged']], ['web/styles/print.css'])
        self.assertEqual(plan['not_tested'], [])

    def test_nothing_changed(self):
        """No test."""
        self.assertEqual(self.list(), ([], {}))


class Runners(unittest.TestCase):
    """How one test file of a project runs."""

    def test_the_nearest_folder_wins(self):
        """And a file with a space stays one word."""
        runners = [test_runners.parse(line) for line in ('. => all {path}', 'web/ => web {inside} {name}')]
        for path, command in cases('the_nearest_folder_wins'):
            self.assertEqual(test_runners.command_of(test_runners.UNKNOWN + path, runners), command)
        self.assertIsNone(test_runners.command_of(test_runners.UNKNOWN + 'a/b.ts', runners[1:]))
        self.assertEqual(test_runners.command_of('bash a.sh', []), 'bash a.sh')

    def test_never_the_whole_suite(self):
        """A line that names no file is refused."""
        for line in cases('a_runner_of_the_whole_suite'):
            self.assertRaises(ValueError, test_runners.parse, line)
        with self.assertRaisesRegex(ValueError, several.HOW):
            test_runners.parse('npm test')

    def test_a_line_that_needs_a_shell(self):
        """It says the part and how to write it; what is quoted, or of a shell of its own, is accepted."""
        for command, why in cases('a_runner_that_needs_a_shell'):
            with self.subTest(command=command):
                said = test_runners.needs_shell(command)
                self.assertEqual(bool(said), bool(why))
                self.assertIn(why, said)
                if why and why != 'do not close':
                    self.assertIn(test_runners.SHELL['instead'], said)
        said = tests_of.runner_wrong(['/w/a'], ['tool:node => N -v "$PWD/{root}:/w"'], ['tool:node'])
        self.assertIn('runs with no shell', said)

    def test_several_lines_in_one_value(self):
        """One for each line, or with "; " between them; any other "; " or break is text."""
        for value, found in cases('several_lines_in_one_value'):
            with self.subTest(value=value):
                self.assertEqual(several.many(value), found)
        for starts, table in (
            (several.ASK, 'several_asks_in_one_value'),
            (several.PRINTED, 'what_was_printed_stays_whole'),
        ):
            for value, found in cases(table):
                with self.subTest(value=value):
                    self.assertEqual(several.many(value, starts), found)

    def test_a_line_holds_every_test_with_none(self):
        """In the clone it names, when there is more than one."""
        for clones, lines, files, why in cases('a_line_holds_every_test_with_none'):
            with self.subTest(lines=lines, files=files):
                said = tests_of.runner_wrong(clones, lines, files)
                self.assertEqual(bool(said), bool(why))
                self.assertIn(why, said)


class KindsOfProject(unittest.TestCase):
    """What the configuration of the program says of each kind of project."""

    def test_the_commands_of_each_kind(self):
        """Of a change in a repository: its lint, its build and how one test of it runs."""
        for name, (texts, changed, test, lint, built, run) in cases('commands_of_a_project').items():
            config = tests_config.join(
                tests_config.of_project([], ''), {'tools': {'node': 'N {root}', 'dotnet': 'D {root}'}}
            )
            known = projects.Projects(config, '/w', sorted(texts), texts.get)
            with self.subTest(name):
                self.assertEqual([item['test'] for item in known.lint(changed)[0]], lint)
                self.assertEqual([item['test'] for item in known.build(changed)[0]], built)
                self.assertEqual([item['test'] for item in known.test(test)[0]], run)

    def test_the_errors_put_in_each_kind(self):
        """The tool apart from the project, the lines that changed and the tests of the file; each error stops at the
        first test that fails with it: by a runner that knows the tests of each line or, with none or with the code in
        another process, by a command that stops; an option given as null is not there."""
        for name, (texts, tests, lines, commands, options, left) in cases('errors_put_in_a_project').items():
            config = tests_config.join(
                tests_config.of_project([], ''), {'tools': {'node': 'N {root}', 'dotnet': 'D {root}'}}
            )
            known = projects.Projects(config, '/w', sorted(texts), texts.get)
            items, _missing, said, _held = mutation.items_of(known, tests, lines, texts.get)
            with self.subTest(name):
                self.assertEqual(
                    [item['test'][: len(one)] for item, one in zip(items, commands, strict=True)], commands
                )
                given = items[-1].get('options', {}) if items else {}
                own = given.get('testRunner', 'command') != 'command'
                again = items[-1].get('again', {}) if items else {}
                self.assertEqual(again.get('testRunner'), 'command' if own else None)
                self.assertEqual([again.get('mutate'), 'testFiles' in again], [given['mutate'] if own else None, False])
                self.assertEqual({key: given.get(key) for key in options}, options)
                self.assertEqual(said, left)

    def started(self, *files):
        """What Stryker prints, started by run.mjs, with these files of its own, {path: text}, invented."""
        with tempfile.TemporaryDirectory() as folder:
            for name in ('run.mjs', 'jest.mjs'):
                shutil.copy(os.path.join(HERE, '..', f'mutation-{name}'), os.path.join(folder, name))
            for name, text in (('core/package.json', '{ "type": "module" }'), *files):
                path = os.path.join(folder, 'node_modules/@stryker-mutator', name)
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, 'w', encoding='utf-8') as file:
                    file.write(text)
            line = ['node', os.path.join(folder, 'run.mjs')]
            done = subprocess.run(line, capture_output=True, text=True, check=False)
        self.assertEqual((done.returncode, done.stderr), (0, ''))
        return json.loads(done.stdout)

    PLANNER = (
        'core/dist/src/mutants/mutant-test-planner.js',
        'export class MutantTestPlanner {\n'
        '  constructor(files) { this.globalTestFilter = files; }\n'
        '  planMutant({ tests, status }) {\n'
        "    const runOptions = { testFilter: tests ?? this.globalTestFilter, mutantActivation: 'runtime' };\n"
        '    return status ? {} : { runOptions };\n'
        '  }\n'
        '}\n',
    )

    @unittest.skipUnless(shutil.which('node'), 'no node on this machine')
    def test_an_error_in_code_that_runs_as_its_file_loads(self):
        """It needs every test of the files given, and is on before they load; an error that some tests reach, one that
        gets no run and a run with no test files given stay as they are."""
        starts = (
            "import { MutantTestPlanner } from '../dist/src/mutants/mutant-test-planner.js';\n"
            "const given = [{}, { tests: ['a fee'] }, { status: 'Ignored' }];\n"
            "const plans = [['a.test.ts'], undefined].map((files) => new MutantTestPlanner(files)).map((planner) =>\n"
            '  given.map((mutant) => planner.planMutant(mutant).runOptions ?? null));\n'
            'console.log(JSON.stringify(plans));\n'
        )
        files = ['a.test.ts']
        every = {'testFilter': files, 'mutantActivation': 'static', 'testFiles': files}
        some = {'testFilter': ['a fee'], 'mutantActivation': 'runtime'}
        plans = [[every, {**some, 'testFiles': files}, None], [{'mutantActivation': 'runtime'}, some, None]]
        self.assertEqual(self.started(self.PLANNER, ('core/bin/stryker.js', starts)), plans)

    @unittest.skipUnless(shutil.which('node'), 'no node on this machine')
    def test_a_jest_with_projects_is_left_to_the_command_of_the_tests(self):
        """Stryker would run them all in one environment: its runner stops as it starts, with no report."""
        starts = (
            "import { JestTestRunner } from '../../jest-runner/dist/src/jest-test-runner.js';\n"
            'const said = [];\n'
            "for (const projects of [undefined, [], ['client', 'server']]) {\n"
            '  const runner = new JestTestRunner({ projects });\n'
            "  said.push(await runner.init().then(() => 'starts', () => 'stops'), runner.ready);\n"
            '}\n'
            'console.log(JSON.stringify(said));\n'
        )
        self.assertEqual(self.started(*self.jest(starts)), ['starts', True, 'starts', True, 'stops', True])

    def jest(self, starts):
        """The files of an invented Stryker with its runner of jest, started by this text."""
        runner = (
            "import { JestWrapper } from './utils/jest-wrapper.js';\n"
            'export class JestTestRunner {\n'
            '  constructor(jestConfig) { this.jestConfig = jestConfig; }\n'
            '  async init() { this.ready = true; }\n'
            '  run(settings) {\n'
            '    const { testFiles, fileNamesUnderTest: near } = settings;\n'
            '    const given = { _: testFiles ?? near, findRelatedTests: !testFiles };\n'
            '    const { runTestsByPath } = new JestWrapper().runCLI(given);\n'
            '    return { ...settings, runTestsByPath };\n'
            '  }\n'
            "  mutantRun({ testFilter }) { return this.run({ fileNamesUnderTest: ['a.js'], names: testFilter }); }\n"
            '}\n'
        )
        wrapper = 'export class JestWrapper { runCLI(argv) { return argv; } }'
        return (
            self.PLANNER,
            ('core/bin/stryker.js', starts),
            ('jest-runner/package.json', '{ "type": "module" }'),
            ('jest-runner/dist/src/jest-test-runner.js', runner),
            ('jest-runner/dist/src/utils/jest-wrapper.js', wrapper),
        )

    @unittest.skipUnless(shutil.which('node'), 'no node on this machine')
    def test_an_error_in_jest_runs_only_the_test_files_given(self):
        """By their paths, and with no name when it is on before they load: it may change the names of the tests."""
        starts = (
            "import { JestTestRunner } from '../../jest-runner/dist/src/jest-test-runner.js';\n"
            "const files = ['a.test.js'];\n"
            "const given = [{ mutantActivation: 'static', testFilter: files, testFiles: files },\n"
            "  { mutantActivation: 'runtime', testFilter: ['a fee'], testFiles: files }];\n"
            'const runs = given.map((options) => new JestTestRunner().mutantRun(options));\n'
            "const others = [{ testFiles: ['first run'] }, { fileNamesUnderTest: ['none given'] }];\n"
            'console.log(JSON.stringify([...runs, ...others.map((one) => new JestTestRunner().run(one))]));\n'
        )
        each = {'fileNamesUnderTest': ['a.js'], 'testFiles': ['a.test.js'], 'runTestsByPath': True}
        others = [{'testFiles': ['first run'], 'runTestsByPath': True}, {'fileNamesUnderTest': ['none given']}]
        self.assertEqual(self.started(*self.jest(starts)), [each, {**each, 'names': ['a fee']}, *others])

    def test_two_tools_in_one_folder_are_installed_in_turn(self):
        """The tests of a project by the runner of Node and by vitest: each install adds to the same folder."""
        texts = {'package.json': '{ "vitest": "5" }', 'a.test.js': "import test from 'node:test';", 'b.test.js': ''}
        config = tests_config.join(tests_config.of_project([], ''), {'tools': {'node': 'N {root}'}})
        known = projects.Projects(config, '/w', sorted(texts), texts.get)
        tests, lines = {'a.js': ['a.test.js'], 'b.js': ['b.test.js']}, {'a.js': [1], 'b.js': [1]}
        first, second = (item for item in mutation.items_of(known, tests, lines, texts.get)[0] if 'makes' in item)
        self.assertEqual((first['after'], second['after']), ([], [first['test']]))

    @unittest.skipUnless(shutil.which('node'), 'no node on this machine')
    def test_the_runner_of_node_stops_at_the_first_failure(self):
        """The tests that did not end are cut; with none that fails, or only one still to do, they all run."""
        slow = "await new Promise((end) => setTimeout(end, 1500)); writeFileSync('ran', '');"
        slow = f"test('slow', async () => {{ {slow} }});"
        head = "import test from 'node:test';\nimport { writeFileSync } from 'node:fs';\n"
        for place, text, code, ran in cases('a_test_of_node_beside_a_slow_one'):
            both = (text, slow) if place == 'first' else (slow, text)
            with self.subTest(text, place=place), tempfile.TemporaryDirectory() as folder:
                for name, body in zip(('a.test.mjs', 'b.test.mjs'), both, strict=True):
                    with open(os.path.join(folder, name), 'w', encoding='utf-8') as file:
                        file.write(f'{head}{body}\n')
                line = ['node', os.path.join(HERE, '..', 'mutation-node.mjs'), 'a.test.mjs', 'b.test.mjs']
                done = subprocess.run(line, cwd=folder, capture_output=True, text=True, check=False, timeout=60)
                found = (done.returncode, os.path.exists(os.path.join(folder, 'ran')))
                self.assertEqual(found, (code, ran), done.stderr)

    @unittest.skipUnless(shutil.which('node'), 'no node on this machine')
    def test_the_reporter_stops_vitest_at_the_first_failure(self):
        """It ends the process when a test fails, never when one passes."""
        text = (
            f'import Stop from {json.dumps(os.path.abspath(os.path.join(HERE, "..", "mutation-stop.mjs")))};'
            "for (const state of ['passed', 'skipped', 'failed', 'passed']) { console.log(state);"
            ' new Stop().onTestCaseResult({ result: () => ({ state }) }); }'
        )
        line = ['node', '--input-type=module', '-e', text]
        done = subprocess.run(line, capture_output=True, text=True, check=False, timeout=60)
        self.assertEqual((done.returncode, done.stdout.split()), (1, ['passed', 'skipped', 'failed']), done.stderr)

    def test_every_survivor_has_its_answer(self):
        """A better test, or why it does not matter."""
        for lines, why in cases('answers_of_the_survivors'):
            with self.subTest(lines=lines):
                said = tests_of.answers_wrong(lines, ['1a a.ts:3: x became y', '2b a.ts:4: z became w'])
                self.assertEqual(bool(said), bool(why), said)
                self.assertIn(why, said)


class Results(unittest.TestCase):
    """The result of the errors put in each file, kept apart: what holds it, and what it keeps out of a merge."""

    def setUp(self):
        """A data folder of its own."""
        self.data = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.data, True)

    def test_a_result_holds_for_its_content_its_tests_and_its_lines(self):
        """While the file and its tests keep their content, for the lines it got or said over the limit, with each
        survivor answered."""
        kept = {'file': 'a.ts', 'test': 'run', 'lines': [4, 5], 'over': [9], 'said': '', 'survived': ['s1']}
        kept.update(content={'a.ts': '1', 'a.test.ts': '2', 'b.test.ts': '3'}, at='t', commit='c')
        for what, path, tests, lines, changed, answered, holds in cases('results_of_a_file'):
            with self.subTest(what), tempfile.TemporaryDirectory() as data:
                book = ledger.Ledger(data)
                book.add_all([kept], book.results)
                if answered:
                    book.answer({'s1': {'what': 'a.ts:4', 'why': 'the same price'}})
                now = {**kept['content'], **changed}
                self.assertEqual(book.seen(path, tests, lines, now.get) == kept, holds)

    def test_the_last_result_of_a_file_decides(self):
        """A survivor of a later run on the same content is not hidden by an earlier pass."""
        book, now = ledger.Ledger(self.data), {'a.ts': '1', 'a.test.ts': '2'}.get
        first = {'file': 'a.ts', 'test': 'run', 'content': {'a.ts': '1', 'a.test.ts': '2'}, 'lines': [4], 'over': []}
        book.add_all([{**first, 'survived': []}, {**first, 'survived': ['s2']}], book.results)
        self.assertIsNone(book.seen('a.ts', ['a.test.ts'], [4], now))

    def project(self):
        """Two files of an api, each with its test, by vitest."""
        texts = {'api/package.json': '{ "vitest": "5" }'}
        config = tests_config.join(tests_config.of_project([], ''), {'tools': {'node': 'N {root}'}})
        known = projects.Projects(config, '/w', sorted(texts), texts.get)
        tests = {'api/src/price.ts': ['api/src/price.test.ts'], 'api/src/tax.ts': ['api/src/tax.test.ts']}
        return known, tests, {'api/src/price.ts': [4, 5], 'api/src/tax.ts': [2]}

    def test_a_file_whose_result_holds_gets_no_error_again(self):
        """Of the two files of a run, only the one with no result runs, with its own tests; what the other said over the
        limit is said again."""
        known, tests, lines = self.project()
        item = mutation.items_of(known, tests, lines, {}.get)[0][-1]
        both = (item['options']['mutate'], item['options']['testFiles'])
        self.assertEqual(both, (['src/price.ts:4-5', 'src/tax.ts:2-2'], ['src/price.test.ts', 'src/tax.test.ts']))
        kept = {'file': 'api/src/price.ts', 'lines': [4, 5], 'said': 'api/src/price.ts: 3 changed lines, over the 100'}
        asked = []

        def seen(path, its_tests, numbers):
            """The result of price.ts holds."""
            asked.append((path, its_tests, numbers))
            return kept if path == 'api/src/price.ts' else None

        items, _missing, said, held = mutation.items_of(known, tests, lines, {}.get, seen)
        self.assertEqual(asked[0], ('api/src/price.ts', ['api/src/price.test.ts'], [4, 5]))
        only = (items[-1]['options']['mutate'], items[-1]['options']['testFiles'], items[-1]['paths'])
        self.assertEqual(only, (['src/tax.ts:2-2'], ['src/tax.test.ts'], ['api/src/tax.test.ts', 'api/src/tax.ts']))
        self.assertEqual((held, said), ([kept], [kept['said']]))
        self.assertEqual(mutation.items_of(known, tests, lines, {}.get, lambda *_: kept)[0], [])

    def test_a_run_keeps_the_result_of_each_file(self):
        """Its content and that of its own tests, its lines, those over the limit, and only its own survivors."""
        known, tests, lines = self.project()
        item = mutation.items_of(known, tests, {**lines, 'api/src/tax.ts': [*range(1, 103)]}, {}.get)[0][-1]
        content = {path: f'#{path}' for path in item['paths']}
        found = [{'id': 's1', 'path': 'api/src/tax.ts', 'say': 'api/src/tax.ts:2: a became b'}]
        price, tax = mutation.results(item, found, content, 't', 'c')
        mine = (price['file'], price['lines'], price['over'], price['survived'])
        self.assertEqual(mine, ('api/src/price.ts', [4, 5], [], []))
        self.assertEqual((tax['lines'], tax['over'], tax['survived']), ([*range(1, 99)], [99, 100, 101, 102], ['s1']))
        self.assertEqual(tax['said'], 'api/src/tax.ts: 4 changed lines, over the 100 of one run')
        self.assertEqual(sorted(tax['content']), ['api/src/tax.test.ts', 'api/src/tax.ts'])

    def test_a_file_over_the_limit_whole_waits_for_room(self):
        """It holds no work while the others fill the limit, said each time; with room for it, it gets its errors."""
        known, tests, lines = self.project()
        lines['api/src/price.ts'] = [*range(1, 101)]
        item = mutation.items_of(known, tests, lines, {}.get)[0][-1]
        self.assertEqual(item['options']['mutate'], ['src/price.ts:1-100'])
        kept = {one['file']: one for one in mutation.results(item, [], dict.fromkeys(item['paths'], '#'), 't', 'c')}
        self.assertEqual((kept['api/src/tax.ts']['lines'], kept['api/src/tax.ts']['over']), ([], [2]))
        items, _missing, said, held = mutation.items_of(known, tests, lines, {}.get, lambda path, *_: kept[path])
        self.assertEqual((items, len(held)), ([], 2))
        self.assertEqual(said, ['api/src/tax.ts: 1 changed lines, over the 100 of one run'])
        for what, results, changed, given in (
            ('another file runs', {**kept, 'api/src/price.ts': None}, {'api/src/price.ts': [4]}, ['src/price.ts:4-4']),
            ('the other file is as it was', kept, {'api/src/price.ts': []}, []),
        ):
            with self.subTest(what):
                now = {**lines, **changed}
                items = mutation.items_of(known, tests, now, {}.get, lambda path, *_, of=results: of[path])[0]
                self.assertEqual(items[-1]['options']['mutate'], [*given, 'src/tax.ts:2-2'])

    def test_a_promotion_puts_no_error_again(self):
        """Only who is named puts errors in the code: a promotion and a fix use the results of the merge."""
        for who in ('promote', 'promote main', 'bugfix'):
            self.assertNotIn(who, mutation.LISTS['by'])


class Config(unittest.TestCase):
    """What the languages and the project say of the tests."""

    def test_the_place_of_each_language(self):
        """Beside the file, or the nearest one elsewhere; never the test of another part."""
        files = cases('files_of_the_languages')
        config = tests_config.of_project([], 'billing-api')
        for path, tests in cases('the_place_of_each_language'):
            with self.subTest(path=path):
                self.assertEqual(tests_config.by_language(path, config, files), tests)

    def test_who_uses_a_file_leads_to_its_tests(self):
        """The tests that import or name it, else those of the files that do; a file of the same name elsewhere does
        not count, nor what is two steps away."""
        texts = cases('texts_of_the_files')
        config = tests_config.of_project([], 'billing-api')

        def search(pattern):
            return [path for path, text in texts.items() if re.search(pattern, text)]

        for path, tests in cases('who_uses_a_file_leads_to_its_tests'):
            with self.subTest(path=path):
                self.assertEqual(tests_config.by_use(path, config, list(texts), search, texts.get), tests)

    def test_a_name_a_test_puts_together(self):
        """A path with a hole in it leads to the test, whatever fills the hole; the extension alone names no file."""
        texts = {
            'test/contrast.test.ts': 'read(`src/styles/identity-${id}.css`)',
            'test/tokens.test.ts': "a('src/styles/*.css'); a('**/theme.css'); a('./cjk-{size}.css'); a('*.css')",
            'src/build.ts': 'read(`src/styles/${name}.css`)',
        }

        def search(pattern):
            return [path for path, text in texts.items() if re.search(pattern, text)]

        for path, tests in cases('a_name_a_test_puts_together'):
            with self.subTest(path=path):
                self.assertEqual(tests_config.by_holes(path, search, texts.get), tests)

    def test_the_project_comes_first(self):
        """Its language over the one of the program, its lines added; another project has none of it."""
        path = os.path.join(tempfile.mkdtemp(), 'new', 'tests-config.json')
        for part in cases('what_a_project_keeps'):
            tests_config.keep(path, 'billing-api', part)
        config = tests_config.of_project([path], 'billing-api')
        self.assertEqual(config['paths'], {'src/': ['a.test.ts', 'b.test.ts']})
        self.assertEqual(config['runners'], {'web': 'c {path}'})
        self.assertEqual(tests_config.by_language('a.go', config, ['a.check.go', 'a_test.go']), ['a.check.go'])
        self.assertEqual(tests_config.needs_none('b.go', config), 'made by the build')
        self.assertEqual(tests_config.of_project([path], 'other')['paths'], {})

    def test_a_file_kept_is_itself_whatever_its_name(self):
        """A file a session said how it is proven is that file, even with the marks of a pattern in its path."""
        path = os.path.join(tempfile.mkdtemp(), 'tests-config.json')
        page, other = 'site/src/pages/[...locale]/index.astro', 'site/src/pages/l/index.astro'
        tests_config.keep(path, 'billing-web', {'paths': {page: ['site/test/build.test.ts']}})
        tests_config.keep(path, 'billing-web', {'none': {'site/src/pages/[id].astro': 'a route the build makes'}})
        tests_config.keep(path, 'billing-web', {'paths': {'src/a?.py': ['tests/test_a.py']}})
        tests_config.keep(path, 'billing-web', {'none': {'NOTES.md': 'notes of the team'}})
        config = tests_config.of_project([path], 'billing-web')
        self.assertEqual(tests_config.by_project(page, config), [(page, 'site/test/build.test.ts')])
        self.assertEqual(tests_config.by_project(other, config), [])
        self.assertEqual(tests_config.by_project('x/' + page, config), [])
        self.assertEqual(tests_config.by_project('src/ab.py', config), [('src/a?.py', 'tests/test_a.py')])
        self.assertEqual(tests_config.by_project('src/abc.py', config), [])
        self.assertEqual(tests_config.needs_none('docs/NOTES.md', config), 'notes of the team')
        self.assertEqual(tests_config.needs_none('site/src/pages/[id].astro', config), 'a route the build makes')
        self.assertEqual(tests_config.needs_none('site/src/pages/i.astro', config), '')

    def test_what_a_session_says_of_a_file(self):
        """Each file has a test that is there, or a reason; never a command, nor a file that was not asked."""
        clone = tempfile.mkdtemp()
        with open(os.path.join(clone, 'a.test.ts'), 'w', encoding='utf-8'):
            pass
        for lines, why in cases('what_a_session_says_of_a_file'):
            with self.subTest(lines=lines):
                said = tests_of.proofs_wrong([clone], lines, ['a.yml', 'b.yml'])
                self.assertEqual(bool(said), bool(why))
                self.assertIn(why, said)


class Own(unittest.TestCase):
    """What is of the flow, and not of the project it proves."""

    def test_a_core_only_read(self):
        """What a run of errors copies from it, copied again over what the run before left."""
        core, clone = tempfile.mkdtemp(), tempfile.mkdtemp()
        item = {'leaves': 'out', 'report': 'a.report.json', 'config': 'b/a.json', 'options': {}}
        for name in mutation.HELPERS:
            shutil.copy(os.path.join(mutation.HERE, name), core)
            os.chmod(os.path.join(core, name), 0o444)
        with mock.patch.object(mutation, 'HERE', core):
            for _time in range(2):
                mutation.prepare(clone, item)
        self.assertTrue(os.path.isfile(os.path.join(clone, 'b', 'bin', 'ps')))

    def test_a_failure_of_the_flow_itself(self):
        """It is said so, and never as one of the project, whatever the test printed before."""
        folder = tempfile.mkdtemp()
        crash = 'Traceback (most recent call last):\n  File "x"\nsubprocess.CalledProcessError: git'
        for said, code, own in (
            ('flow-tests: x\nerror: [Errno 13] x', 2, True),
            (crash, 1, True),
            ('flow-tests: it ran no test', 1, False),
        ):
            done = mock.Mock(returncode=code, stderr=said, stdout='')
            message = proof.judge(folder, folder, FREIGHT, done)[1]['message']
            self.assertEqual('the flow itself failed' in message, own)


class Judge(unittest.TestCase):
    """The reasons, one by one."""

    def test_each_kind_of_reason(self):
        """Changed, by name, named, and one it does not know: when in doubt the test stays."""
        changes = {'a/flow.py': 'A', 'b/run.sh': 'M'}
        files = [*changes, 'c/flow.sh', 'c/test-flow.sh', 'c/test-all.sh', 'd/test-flow.sh', 'a/tests/test_flow.py']
        for reason, test, kept in cases('each_kind_of_reason'):
            with self.subTest(reason=reason, test=test):
                self.assertEqual(selection.judge([reason], changes, test, files)[0], kept)


if __name__ == '__main__':
    unittest.main()
