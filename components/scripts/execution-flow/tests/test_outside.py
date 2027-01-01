"""The scenarios of what goes on outside the flow, and of the facade: the flow is tried first, and it never stops the
work.

Run by ../test-execution-flow.sh, or by name: python3 -m unittest test_outside.Facade (from this folder).
"""

import json
import os
import subprocess
import sys

from test_machine import DRAFT, FREE_TEXT, HERE, Case

sys.path[:0] = [os.path.join(HERE, '..'), HERE]

from cases import cases  # noqa: E402
from execution_flow import outside  # noqa: E402

FACADE = os.path.join(HERE, '..', 'flow-facade.py')
NOT_CLEAN = {'proof clone-clean-and-pushed': {'ok': False, 'why': '1 file not committed'}}


class Shared(Case):
    """What the scenarios use."""

    def facade(self, token, action, target='', code=0, command=('echo', 'it ran')):
        """Runs a command through the facade; what it says on the error output."""
        line = [sys.executable, '-I', FACADE, '--data', self.data, '--token', token, '--action', action]
        line += ['--target', target] if target else []
        environment = {**os.environ, 'CLAUDE_CODE_SESSION_ID': ''}
        done = subprocess.run([*line, '--', *command], capture_output=True, text=True, check=False, env=environment)
        self.assertEqual(done.returncode, code, done.stdout + done.stderr)
        self.assertEqual('it ran' in done.stdout, code == 0)
        return done.stderr

    def notes(self):
        """What the run keeps as done outside."""
        return json.loads(self.call('where', self.now['token'], '--json').stdout)['outside']


class Facade(Shared):
    """A script that knows nothing of the flow, behind the facade."""

    def test_what_the_step_does_not_authorize_runs_the_second_time(self):
        """Each action and each target by itself, with a note."""
        self.to_test()
        token = self.now['token']
        self.facade(token, 'run-test', 'test_order')
        self.assertEqual(self.notes(), [])
        said = self.facade(token, 'run-test', 'test_all', code=3)
        self.assertIn('not in the tests', said)
        self.assertIn('The same again', said)
        self.facade(token, 'run-test', 'test_other', code=3)
        self.facade(token, 'run-test', 'test_all')
        self.assertIn('it authorizes: prove, run-test', self.facade(token, 'commit', code=3))
        self.facade(token, 'commit')
        self.facade(token, 'commit')
        self.assertEqual([line.split(': ')[1] for line in self.notes()], ['run-test test_all', 'commit'])

    def test_what_is_of_a_merge_never_runs(self):
        """In a flow of the development too, however many times it is asked."""
        self.to_test()
        for action in outside.LISTS['never']:
            for _ in range(5):
                self.assertIn('never goes outside', self.facade(self.now['token'], action, code=3))
        self.assertEqual(self.notes(), [])

    def test_with_no_flow_nothing_runs(self):
        """It says how to open one."""
        self.to_test()
        said = self.facade('a1b2c3-0123456789ab', 'run-test', 'test_order', code=3)
        self.assertIn('start opens one, where shows them', said)

    def test_the_exit_code_is_the_one_of_the_command(self):
        """The caller sees the script, not the facade."""
        self.to_test()
        self.facade(self.now['token'], 'run-test', 'test_order', code=7, command=('sh', '-c', 'exit 7'))
        self.facade(self.now['token'], 'run-test', 'test_order', code=127, command=('no-such-program',))

    def test_a_broken_flow_holds_nothing_but_a_merge(self):
        """The bug is in the flow itself: the commands run all the same, and say so."""
        self.to_test()
        with open(os.path.join(self.data, 'runs', self.now['run'] + '.json'), 'w', encoding='utf-8') as file:
            file.write('{broken')
        self.assertIn('THE FLOW IS BROKEN', self.facade(self.now['token'], 'commit'))
        self.assertIn('start opens another one', self.call('where', self.now['token'], code=4).stderr)
        for action in outside.LISTS['never']:
            self.facade(self.now['token'], action, code=3)

    def test_a_step_an_update_took_away(self):
        """The flow says it is broken, and how to go on."""
        self.to_test()
        path = os.path.join(self.data, 'runs', self.now['run'] + '.json')
        with open(path, encoding='utf-8') as file:
            run = json.load(file)
        with open(path, 'w', encoding='utf-8') as file:
            json.dump({**run, 'state': 'gone'}, file)
        for words in (('where',), ('done', self.now['token'], 'passed')):
            self.assertIn('start opens another one', self.call(*words, code=4).stderr)
        self.facade(self.now['token'], 'commit')


class Result(Shared):
    """What a step refuses of its own results."""

    def refused(self, *arguments):
        """What the flow says as it refuses an answer."""
        return self.call('done', self.now['token'], *arguments, code=3).stderr

    def test_the_same_refusal_again_is_taken_and_noted(self):
        """The first one teaches; another result at the same step is refused by itself."""
        self.answers(FREE_TEXT, **NOT_CLEAN)
        self.to_test()
        self.done('passed')
        said = self.refused('committed')
        self.assertIn('1 file not committed', said)
        self.assertIn('The same again', said)
        self.assertIn('1 file not committed', self.refused('committed-more-to-do'))
        self.assertEqual(self.notes(), [])
        self.done('committed')
        self.at('warnings')
        self.assertEqual(
            self.now['outside'],
            ['commit: committed: committed is not proven (clone-clean-and-pushed): 1 file not committed'],
        )
        self.assertIn('OUTSIDE THE FLOW: commit: committed', self.call('where').stdout)

    def test_a_reason_that_changes_is_progress_up_to_a_limit(self):
        """Each one teaches something else, but not for ever."""
        whys = [{'ok': False, 'why': f'{left} files not committed'} for left in (5, 4, 3, 2)]
        self.answers(FREE_TEXT, **{'proof clone-clean-and-pushed': whys})
        self.to_test()
        self.done('passed')
        for left in (5, 4, 3):
            self.assertIn(f'{left} files', self.refused('committed'))
        self.done('committed')
        self.at('warnings')

    def test_a_proof_that_breaks_holds_nothing(self):
        """It fails once, then the result is taken."""
        self.answers(FREE_TEXT, **{'proof clone-clean-and-pushed': 'crash'})
        self.to_test()
        self.done('passed')
        self.call('done', self.now['token'], 'committed', code=4)
        self.done('committed')
        self.at('warnings')
        self.assertIn('no network', self.now['outside'][0])

    def test_entering_a_step_makes_it_strict_again(self):
        """What went outside before is refused once again."""
        self.to_test()
        for _ in range(2):
            self.facade(self.now['token'], 'commit', code=3)
            self.facade(self.now['token'], 'commit')
            self.done('failed', 'failures=test_order', 'message=x')
            self.facade(self.now['token'], 'commit', code=3)
            self.done('fixed')

    def test_a_result_of_another_step_is_never_taken(self):
        """The refusal says how to get there."""
        self.to_test()
        for _ in range(5):
            self.assertIn('It is of commit: --goto <step> leads there', self.refused('committed'))

    def test_to_another_step_by_the_same_rule(self):
        """No result leads there: once refused, then taken."""
        self.to_test()
        self.assertIn('does not lead there by itself', self.refused('--goto', 'commit'))
        self.now = json.loads(self.call('done', self.now['token'], '--goto', 'commit', '--json').stdout)
        self.at('commit')
        self.assertIn('--goto commit', self.now['outside'][0])
        for _ in range(3):
            self.assertIn('is no step', self.refused('--goto', 'nowhere'))

    def test_what_its_proof_never_takes_is_refused_every_time(self):
        """It says so, whatever the result; another one goes on."""
        never = {'ok': False, 'why': 'there is no such file', 'never': True}
        self.answers(FREE_TEXT, **{'proof clone-clean-and-pushed': never})
        self.to_test()
        self.done('passed')
        for _ in range(5):
            said = self.refused('committed')
            self.assertIn('there is no such file', said)
            self.assertIn('never goes outside', said)
        self.assertEqual(self.notes(), [])

    def test_what_only_the_person_asks_for_is_never_jumped_to(self):
        """A work started over, a request dropped: the refusal says which step asks, every time, and nothing is done."""
        self.to_test()
        for step in cases('only_what_the_person_asks_for'):
            for _ in range(5):
                self.assertIn(f'{step} is only for what the person asks', self.refused('--goto', step))
        self.assertIn('ask-resume leads there', self.refused('--goto', 'start-over'))
        self.assertEqual(self.notes(), [])
        self.now = json.loads(self.call('where', self.now['token'], '--json').stdout)
        self.at('test')

    def test_a_strict_result_is_never_taken_without_its_proof(self):
        """A delivery nobody read back has an honest result of its own: failed."""
        self.answers(
            {**FREE_TEXT, **cases('the_actions_of_a_publication')},
            **{'proof read-back': {'ok': False, 'why': 'nothing shows it'}},
        )
        self.start('publish the candidate')
        for result, *pairs in cases('the_way_to_a_delivery'):
            self.done(result, *pairs)
        self.at('deliver')
        for _ in range(5):
            self.assertIn('nothing shows it', self.refused('delivered', '--set', 'delivered=the candidate => 1.4.0'))
            self.assertIn('delivered needs --set delivered=', self.refused('delivered'))


class Hand(Shared):
    """A step of the program that breaks."""

    def test_the_session_does_it_after_two(self):
        """With what the program could not give; nobody is asked."""
        self.answers(FREE_TEXT, **{'act open-clone': 'crash'})
        self.start()
        self.done('work')
        self.done('named', 'words=x')
        draft = [part for pair in DRAFT for part in ('--set', pair)]
        self.call('done', self.now['token'], 'written', *draft, code=4)
        opened = [part for pair in ('clones=/w/by-hand', 'work=w', 'branch=fix/x') for part in ('--set', pair)]
        for _ in range(3):  # failed once, it is still of the program
            once = self.call('done', self.now['token'], 'opened', *opened, code=3).stderr
            self.assertIn('is a step of the program: call again', once)
        twice = self.call('again', self.now['token'], code=4).stderr
        self.assertIn('Do it yourself', twice)
        self.assertNotIn('Only the person', twice)
        self.now = json.loads(self.call('where', '--json').stdout)
        self.at('open-clone')
        self.assertFalse(self.now['mayEndTurn'])
        self.assertIn('--set clones=<clones>', self.now['results']['opened'])
        self.done('opened', 'clones=/w/by-hand', 'work=w', 'branch=fix/x')
        self.at('implement')
        self.assertEqual(self.now['outside'], ['open-clone: done by the session, not by the program: opened'])


class Merge(Shared):
    """A flow with no way outside."""

    def setUp(self):
        """A merge at a step that authorizes a commit."""
        super().setUp()
        states = {
            'a': {'who': 'ai', 'do': 'x', 'results': {'done': 'b'}, 'allows': {'commit': None}, 'proof': {'done': 'p'}},
            'b': {'who': 'program', 'do': 'x', 'results': {'done': 'end'}},
            'end': {'who': 'program', 'do': 'x'},
        }
        self.flow = os.path.join(self.folder, 'merge.json')
        with open(self.flow, 'w', encoding='utf-8') as file:
            json.dump({'skill': 'merge', 'outside': False, 'first': 'a', 'states': states}, file)

    def test_what_it_refuses_stays_refused(self):
        """An action, a result and another step, every time, with no note."""
        self.answers({'commands': {}, 'proof p': {'ok': False, 'why': 'not yet'}})
        self.now = json.loads(
            self.call('start', '--flow', self.flow, '--actions', self.actions, '--json', '--', 'x').stdout
        )
        self.facade(self.now['token'], 'commit')
        for _ in range(5):
            self.assertIn('no way outside', self.facade(self.now['token'], 'run-test', code=3))
            self.assertIn('no way outside', self.call('done', self.now['token'], 'done', code=3).stderr)
            self.call('done', self.now['token'], '--goto', 'end', code=3)
        self.assertEqual(self.notes(), [])

    def test_a_step_of_its_program_that_breaks_is_for_the_person(self):
        """Who typed the command, and is there."""
        self.answers({'commands': {}, 'act b': 'crash'})
        self.now = json.loads(
            self.call('start', '--flow', self.flow, '--actions', self.actions, '--json', '--', 'x').stdout
        )
        self.call('done', self.now['token'], 'done', code=4)
        self.assertIn('Only the person goes on from here', self.call('again', self.now['token'], code=4).stderr)
        self.call('done', self.now['token'], 'done', code=3)


class Left(Shared):
    """What is left with no proof, with nobody asked."""

    def test_a_barred_test_and_a_failure_over_the_limit(self):
        """The actions say what they left, and the flow goes on to the commit."""
        note = {'result': 'left', 'data': {'unproven': ['test_order']}, 'outside': ['not proven, for the merge: x']}
        listed = [FREE_TEXT['act list-tests'], {'result': 'none', 'data': {}}]
        more = {'act find-waiting': {'result': 'found'}, 'act leave-barred': note, 'act leave-unproven': note}
        for way in cases('the_ways_to_leave_a_test_with_no_proof'):
            with self.subTest(way=way):
                self.answers(FREE_TEXT, **more, **{'act list-tests': listed})
                self.to_test()
                for result, *pairs in way:
                    self.done(result, *pairs)
                    self.assertFalse(self.now['mayEndTurn'], self.now['state'])
                self.at('commit')
                self.assertEqual(self.now['outside'], ['not proven, for the merge: x'])

    def test_a_failure_with_no_end_ends_by_itself(self):
        """The session tries another cause as often as its own step allows; then the flow goes on, with no person."""
        note = {'result': 'left', 'data': {'unproven': ['test_order']}, 'outside': ['not proven, for the merge: x']}
        listed = [FREE_TEXT['act list-tests'], {'result': 'none', 'data': {}}]
        self.answers(FREE_TEXT, **{'act leave-unproven': note, 'act list-tests': listed})
        self.to_test()
        failed = ('failed', 'failures=test_order', 'message=x')
        answers = {
            'test': failed,
            'test-failed': failed,
            'fix': ('fixed',),
            'stuck': ('another', 'cause=one more'),
        }
        passed = []
        while self.now['state'] in answers and len(passed) < 40:
            passed.append(self.now['state'])
            self.assertFalse(self.now['mayEndTurn'])
            self.done(*answers[self.now['state']])
        self.at('commit')
        self.assertEqual(passed.count('stuck'), 2)
        self.assertEqual(self.now['outside'], ['not proven, for the merge: x'])
