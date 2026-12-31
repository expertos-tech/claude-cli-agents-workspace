"""The scenarios of the release and of the facade: the person frees a flow, and a script runs only when authorized.

The release is given here by its library: free-flow.py itself refuses to run in a session, which is one of the
scenarios. Run by ../test-execution-flow.sh, or by name: python3 -m unittest test_release.Facade (from this folder).
"""

import importlib.util
import json
import os
import subprocess
import sys

from test_machine import DRAFT, FREE_TEXT, HERE, Case

sys.path[:0] = [os.path.join(HERE, '..'), HERE]

from cases import cases  # noqa: E402
from execution_flow import release  # noqa: E402

FACADE = os.path.join(HERE, '..', 'flow-facade.py')
FREE = os.path.join(HERE, '..', 'free-flow.py')
END = {'who': 'program', 'do': 'x'}
ASK = os.path.join(HERE, '..', 'ask-free.py')


class Shared(Case):
    """What both kinds of scenario use."""

    def facade(self, token, action, target='', code=0, command=('echo', 'it ran')):
        """Runs a command through the facade; its output."""
        line = [sys.executable, '-I', FACADE, '--data', self.data, '--token', token, '--action', action]
        line += ['--target', target] if target else []
        done = subprocess.run([*line, '--', *command], capture_output=True, text=True, check=False)
        self.assertEqual(done.returncode, code, done.stdout + done.stderr)
        self.assertEqual('it ran' in done.stdout, code == 0)
        return done.stderr

    def free(self, why='no step for a migration'):
        """The person releases the run; its token."""
        return release.grant(self.data, self.now['run'], why)['token']


class Facade(Shared):
    """A script that knows nothing of the flow, behind the facade."""

    def test_the_command_runs_only_when_the_step_authorizes_it(self):
        """The step, the target and the token decide."""
        self.to_test()
        token = self.now['token']
        self.facade(token, 'run-test', 'test_order')
        self.assertIn('not in the tests', self.facade(token, 'run-test', 'test_all', code=3))
        self.assertIn('ask-free.py', self.facade(token, 'commit', code=3))
        self.facade('a1b2c3-0123456789ab', 'run-test', 'test_order', code=3)

    def test_the_exit_code_is_the_one_of_the_command(self):
        """The caller sees the script, not the facade."""
        self.to_test()
        self.facade(self.now['token'], 'run-test', 'test_order', code=7, command=('sh', '-c', 'exit 7'))
        self.facade(self.now['token'], 'run-test', 'test_order', code=127, command=('no-such-program',))


class Merge(Shared):
    """A flow that takes no release, and the actions no release reaches."""

    def test_a_merge_never_uses_a_release(self):
        """Neither its own, which nobody can ask for, nor the one of everything."""
        with open(os.path.join(self.folder, 'merge.json'), 'w', encoding='utf-8') as file:
            work = {'who': 'ai', 'do': 'x', 'results': {'done': 'end'}, 'allows': {'commit': None}}
            json.dump({'skill': 'merge', 'release': False, 'first': 'a', 'states': {'a': work, 'end': END}}, file)
        flow = os.path.join(self.folder, 'merge.json')
        done = self.call('start', '--flow', flow, '--actions', self.actions, '--json', '--', 'x')
        self.now = json.loads(done.stdout)
        with self.assertRaises(ValueError):
            release.ask(self.data, self.now['run'], 'it fails')
        self.free()
        everything = release.grant(self.data, release.WORKSPACE, 'it fails')['token']
        self.assertIn('takes no release', self.facade(self.now['token'], 'run-test', code=3))
        self.facade(self.now['token'], 'commit')
        self.facade(everything, 'commit')
        for action in release.LISTS['neverReleased']:
            self.facade(everything, action, code=3)


class Release(Shared):
    """The person frees the flow."""

    def test_one_token_is_good_to_the_end_and_dies_there(self):
        """Every script, any result, any step; then the next flow starts locked."""
        self.to_test()
        free = self.free()
        self.facade(free, 'commit')
        self.facade(free, 'run-test', 'test_order')
        self.now = json.loads(self.call('done', free, '--goto', 'commit', '--json').stdout)
        self.assertEqual((self.now['state'], self.now['token']), ('commit', free))
        self.assertTrue(self.now['mayEndTurn'])
        self.answers(FREE_TEXT, **{'proof clone-clean-and-pushed': {'ok': False, 'why': '1 file not committed'}})
        for result in cases('a_released_run_goes_on'):
            self.done(result)
        self.at('end')
        outside = '\n'.join(self.now['outside'])
        for part in cases('what_a_release_leaves_said'):
            self.assertIn(part, outside)
        self.assertNotIn('run-test', outside.replace('authorizes: prove, run-test', ''))
        self.facade(free, 'commit', code=3)

    def test_the_session_finds_the_token_by_itself(self):
        """where gives it, with the reason."""
        self.to_test()
        free = self.free()
        text = self.call('where').stdout
        self.assertIn(f'good for every script: {free}', text)
        self.assertIn('no step for a migration', text)

    def test_only_a_released_flow_goes_to_any_step(self):
        """The token of a step does not."""
        self.to_test()
        self.call('done', self.now['token'], '--goto', 'commit', code=3)
        self.call('check', self.now['run'] + '-all-0123456789ab', 'commit', code=3)

    def test_a_step_of_the_program_that_is_broken_is_passed_by_hand(self):
        """The result the program could not give."""
        self.answers(FREE_TEXT, **{'act open-clone': 'crash'})
        self.start()
        self.done('work')
        self.done('named', 'words=x')
        once = self.call(
            'done', self.now['token'], 'written', *(part for pair in DRAFT for part in ('--set', pair)), code=4
        ).stderr
        self.assertIn('THEN ', once)
        token = json.loads(self.call('where', '--json').stdout)['token']
        twice = self.call('again', token, code=4).stderr
        self.assertIn('It failed twice', twice)
        self.assertNotIn('THEN ', twice)
        self.assertNotIn('MAY ', twice)
        self.free()
        self.now = json.loads(self.call('where', '--json').stdout)
        self.at('open-clone')
        self.assertIn('--set clones=<clones>', self.now['results']['opened'])
        self.done('opened', 'clone=/w/by-hand')
        self.at('implement')
        self.assertEqual([one for one in self.now['doneByProgram'] if one.startswith('open-clone')], [])

    def test_it_holds_with_the_run_unreadable(self):
        """The bug is in the flow itself: the scripts run all the same."""
        self.to_test()
        with open(os.path.join(self.data, 'runs', self.now['run'] + '.json'), 'w', encoding='utf-8') as file:
            file.write('{broken')
        self.assertIn('THE FLOW IS BROKEN', self.facade(self.now['token'], 'run-test', 'test_order', code=4))
        self.assertIn('ask-free.py', self.call('where', self.now['token'], code=4).stderr)
        self.facade(self.free(), 'commit')

    def test_everything_for_some_hours(self):
        """With no flow open, and never past its time."""
        given = release.grant(self.data, release.WORKSPACE, 'the flow does not start')
        self.facade(given['token'], 'commit')
        self.assertIn(given['token'], self.call('where').stdout)
        path = os.path.join(self.data, 'free', 'workspace.json')
        with open(path, 'w', encoding='utf-8') as file:
            json.dump({**given, 'until': '2020-01-01T00:00:00Z'}, file)
        self.facade(given['token'], 'commit', code=3)

    def test_a_session_cannot_release(self):
        """By the variables of a session, and with no terminal."""
        self.to_test()
        clean = {name: value for name, value in os.environ.items() if not name.startswith('CLAUDE')}
        for environment, why in (({**clean, 'CLAUDECODE': '1'}, 'session'), (clean, 'no terminal')):
            line = [sys.executable, '-I', FREE, '--data', self.data]
            done = subprocess.run(
                line,
                capture_output=True,
                text=True,
                check=False,
                env=environment,
                input='1\nx\n',
                start_new_session=True,
            )
            self.assertEqual(done.returncode, 3, done.stdout + done.stderr)
            self.assertIn(why, done.stderr)
        self.assertFalse(os.path.exists(os.path.join(self.data, 'free')))

    def ask(self, *arguments, code=0):
        """A session asks for a release."""
        line = [sys.executable, '-I', ASK, '--data', self.data, *arguments]
        done = subprocess.run(line, capture_output=True, text=True, check=False)
        self.assertEqual(done.returncode, code, done.stdout + done.stderr)

    def test_the_person_sees_only_what_was_asked(self):
        """A flow with no request, one that ended and one answered are not shown."""
        self.start('one')
        self.start('two')
        self.ask('--token', self.now['token'], 'list-tests fails')
        self.ask('--token', 'zzz', 'x', code=2)
        self.ask('--token', self.now['token'], ' ', code=2)
        (request,) = release.asked(self.data)
        self.assertEqual((request['name'], request['why']), (self.now['run'], 'list-tests fails'))
        self.assertIn('classify: two', request['about'])
        self.free()
        self.assertEqual(release.asked(self.data), [])
        self.ask('no flow opens')
        self.assertEqual([request['name'] for request in release.asked(self.data)], [release.WORKSPACE])

    def test_the_person_chooses_then_says_yes_or_no(self):
        """The questions of free-flow.py, answered here in place of the terminal."""
        spec = importlib.util.spec_from_file_location('free_flow', FREE)
        program = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(program)
        for typed, released in cases('the_person_chooses_then_says_yes_or_no'):
            self.start()
            self.ask('--token', self.now['token'], 'list-tests fails')
            answers, shown = iter(typed), []
            program.requests(self.data, lambda question, typed=answers: next(typed), shown.append)
            self.assertIn('list-tests fails', shown[0])
            self.assertEqual(release.of(self.data, self.now['run']) is not None, released)
            release.drop_ask(self.data, self.now['run'])
        program.requests(self.data, None, shown.append)
        self.assertEqual(shown[-1], 'No request.')
