"""The scenarios of the state machine, on the real flow of /request, with actions answered from a table.

Run by ../test-execution-flow.sh, or by name: python3 -m unittest test_machine.FreeText (from this folder).
Every folder is made inside TMPDIR.
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from cases import cases  # noqa: E402

ENTRY = os.path.join(HERE, '..', 'execution-flow.py')
FLOW = os.path.join(HERE, '..', 'flows', 'request.json')

# The actions of the tests: the answer of each call comes from answers.json beside it; a list gives one per call.
ACTIONS = """#!/usr/bin/env python3
import json, os, sys
path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "answers.json")
answers = json.load(open(path))
key = " ".join(sys.argv[1:])
answer = answers.get(key, {"ok": True})
if isinstance(answer, list):
    answer = answer.pop(0) if len(answer) > 1 else answer[0]
    json.dump(answers, open(path, "w"))
if answer == "crash":
    sys.exit("no network")
print(json.dumps(answer))
"""

FREE_TEXT = cases('the_actions_of_a_free_text')

# what the step of the draft has to give
DRAFT = ('draft=d.md', 'repos=billing-api', 'type=fix')


class Case(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        self.data = os.path.join(self.folder, 'data')
        self.actions = os.path.join(self.folder, 'actions')
        with open(self.actions, 'w', encoding='utf-8') as file:
            file.write(ACTIONS)
        os.chmod(self.actions, 0o755)
        self.answers(FREE_TEXT)

    def answers(self, table, **more):
        with open(os.path.join(self.folder, 'answers.json'), 'w', encoding='utf-8') as file:
            json.dump({**table, **more}, file)

    def call(self, command, *arguments, code=0, session=''):
        done = subprocess.run(
            [sys.executable, '-I', ENTRY, command, '--data', self.data, *arguments],
            capture_output=True,
            text=True,
            check=False,
            cwd=self.folder,
            env={**os.environ, 'CLAUDE_CODE_SESSION_ID': session},
        )
        self.assertEqual(done.returncode, code, done.stdout + done.stderr)
        return done

    def start(self, text='fix the freight of the order', session='s1'):
        done = self.call('start', '--flow', FLOW, '--actions', self.actions, '--session', session, '--json', '--', text)
        self.now = json.loads(done.stdout)

    def done(self, result, *pairs):
        extra = [part for pair in pairs for part in ('--set', pair)]
        self.now = json.loads(self.call('done', self.now['token'], result, *extra, '--json').stdout)

    def at(self, state):
        self.assertEqual(self.now['state'], state)

    def to_test(self, waits=False):
        self.start()
        self.done('work')
        self.done('named', 'words=fix-freight')
        self.done('written', *DRAFT)
        self.at('implement')
        for result in ('need-person', 'wait', 'resumed') if waits else ():
            self.done(result)
        self.done('done')
        self.at('test')


class FreeText(Case):
    def test_the_whole_way_keeps_what_each_step_gave(self):
        self.to_test()
        self.assertEqual(self.now['data']['clone'], '/w/billing-api')
        self.assertFalse(self.now['mayEndTurn'])
        for result in ('passed', 'committed', 'none', 'written', 'ready'):
            self.done(result)
        self.at('end')
        self.assertTrue(self.now['mayEndTurn'])
        self.call('done', self.now['token'], 'ready', code=3)

    def test_a_publication_waits_for_its_tests_and_its_proof(self):
        """A failure of the test asked for goes to the correction, where nothing is published; the end waits for what
        shows it was delivered."""
        self.answers(
            {**FREE_TEXT, **cases('the_actions_of_a_publication')},
            **{'proof read-back': [{'ok': False, 'why': 'nothing shows it'}, {'ok': True}]},
        )
        self.start('publish the candidate')
        self.done('work')
        self.done('named', 'words=publish-candidate')
        self.done('written', *DRAFT)
        self.at('name-asks')
        self.done('named', 'asked=1 => test: npm test', 'asked=2 => deliver: the candidate')
        self.done('done')
        self.at('test')
        self.assertEqual(self.now['data']['tests'], ['npm test'])
        self.done('failed', 'failures=npm test', 'message=x')
        self.at('fix')
        self.call('check', self.now['token'], 'deliver', code=3)
        self.done('fixed')
        self.done('passed')
        for result in ('passed', 'committed', 'none'):
            self.call('check', self.now['token'], 'deliver', code=3)
            self.done(result)
        self.at('deliver')
        self.call('check', self.now['token'], 'deliver')
        self.assertFalse(self.now['mayEndTurn'])
        refused = self.call('done', self.now['token'], 'delivered', '--set', 'delivered=the candidate => 1.4.0', code=3)
        self.assertIn('nothing shows it', refused.stderr)
        self.done('delivered', 'delivered=the candidate => 1.4.0')
        self.at('update-draft')

    def test_an_analysis_needs_a_sentence_of_the_person(self):
        self.start('only explain how the freight works')
        self.call('done', self.now['token'], 'analysis', code=3)
        refused = self.call('done', self.now['token'], 'analysis', '--set', 'quote=do not change it', code=3)
        self.assertIn('not in the text of the person', refused.stderr)
        self.done('analysis', 'quote=only explain')
        self.at('answer')

    def test_a_result_with_no_proof_does_not_advance(self):
        self.answers(FREE_TEXT, **{'proof clone-clean-and-pushed': {'ok': False, 'why': '1 file not committed'}})
        self.to_test()
        self.done('passed')
        refused = self.call('done', self.now['token'], 'committed', code=3)
        self.assertIn('1 file not committed', refused.stderr)
        now = json.loads(self.call('where', self.now['token'], '--json').stdout)
        self.assertEqual((now['state'], now['token'], now['outside']), ('commit', self.now['token'], []))

    def test_what_a_program_answers_is_shown(self):
        """The session did not write it: with --given it is in the answer; without, only what is new is."""
        for option, shown in cases('what_a_program_answers_is_shown'):
            self.to_test()
            said = self.call(
                'done',
                *option,
                self.now['token'],
                'failed',
                '--set',
                'failures=test_order',
                '--set',
                'message=86 != 100',
            ).stdout
            with self.subTest(option):
                self.assertEqual('message = 86 != 100' in said, shown)

    def test_a_fix_runs_only_what_failed_and_after_two_the_session_decides(self):
        """Nobody is asked: another cause goes back to the correction, and go-on leaves it with no proof."""
        self.to_test()
        self.done('failed', 'failures=test_order', 'message=86 != 100')
        self.at('fix')
        self.done('fixed')
        self.assertEqual(
            self.now['allows'],
            {'prove': {'command': '', 'only': None}, 'run-test': {'command': '', 'only': ['test_order']}},
        )
        self.done('failed', 'failures=test_order', 'message=86 != 100')
        self.at('fix')
        self.done('fixed')
        self.done('failed', 'failures=test_order', 'message=86 != 100')
        self.at('stuck')
        self.assertFalse(self.now['mayEndTurn'])
        self.done('another', 'cause=the discount')
        self.at('fix')
        self.done('fixed')
        past = 'PAST   test: failed (failures=test_order, message=86 != 100)'
        self.assertIn(past, self.call('where').stdout)
        self.done('passed')
        self.assertNotIn('message', self.now['data'])
        self.at('test')

    def test_the_person_answers_and_the_flow_goes_back(self):
        self.to_test()
        self.done('passed')
        self.done('committed-more-to-do')
        self.done('need-person')
        self.at('ask-person')
        self.done('answered')
        self.at('implement')

    def test_the_person_asks_to_wait_as_often_as_they_want(self):
        """The turn ends there, and their next message goes to the step that asked, never to the question."""
        self.start()
        self.done('work')
        self.done('named', 'words=fix-freight')
        self.done('written', *DRAFT)
        for _ in range(3):
            self.at('implement')
            self.done('need-person')
            self.done('wait')
            self.at('wait-person')
            self.assertTrue(self.now['mayEndTurn'])
            self.done('resumed')
        self.at('implement')
        self.done('need-person')
        self.done('answered')
        self.at('implement')

    def test_a_question_after_a_wait_goes_back_to_its_own_step(self):
        """The way back a wait kept is of that question only: one from another step takes its own. What the person says
        is no new try of a step with a limit; a failure is."""
        self.to_test(waits=True)
        self.done('failed', 'failures=test_order', 'message=86 != 100')
        self.at('fix')
        for result in (('answered',), ('wait', 'resumed')):
            self.done('need-person')
            for one in result:
                self.done(one)
            self.at('fix')
        for to in ('fix', 'stuck'):
            self.done('fixed')
            self.done('failed', 'failures=test_order', 'message=86 != 100')
            self.at(to)


class Token(Case):
    def test_any_token_of_a_run_names_it(self):
        """One of a step before, and one with any other end; one of no run is the open flow of the session, if any."""
        self.start()
        old = self.now['token']
        self.done('work')
        for token, action in ((old, 'commit'), (self.now['run'] + '-000000000000', 'prove')):
            self.call('check', token, action, code=3)  # by the step it is at
            self.assertIn('work is no result of name-session', self.call('done', token, 'work', code=3).stderr)
        for token in ('abc', 'a1b2c3-0123456789ab', '../../x-1'):
            self.assertIn('names no flow', self.call('done', token, 'named', '--set', 'words=x', code=3).stderr)
        self.now = json.loads(self.call('done', 'abc', 'named', '--set', 'words=x', '--json', session='s1').stdout)
        self.at('write-draft')
        self.call('check', old, 'write-draft')
        mine = self.now
        self.start('another work', session='s2')
        other = json.loads(self.call('where', mine['token'], '--json', session='s2').stdout)
        self.assertEqual(other['run'], mine['run'], 'the token wins over the open flow of the session')

    def test_check_authorizes_only_what_the_step_does(self):
        self.to_test()
        token = self.now['token']
        self.call('check', token, 'run-test', 'test_order')
        self.assertIn('not in the tests', self.call('check', token, 'run-test', 'test_all', code=3).stderr)
        self.call('check', token, 'run-test', code=3)
        self.assertIn('it authorizes: prove, run-test', self.call('check', token, 'commit', code=3).stderr)
        self.done('passed')
        self.call('check', self.now['token'], 'commit')
        self.assertEqual(self.now['allows']['commit']['command'], f'commit.py {self.now["token"]}')
        self.call('check', token, 'run-test', 'test_order', code=3)

    def test_two_runs_do_not_mix(self):
        self.start('one', session='s1')
        one = self.now
        self.start('two', session='s2')
        self.done('work')
        self.assertEqual(json.loads(self.call('where', '--session', 's1', '--json').stdout), one)
        self.assertIn('2 flows not ended', self.call('where').stdout)

    def test_the_same_result_twice_at_the_same_time_counts_once(self):
        self.start()
        line = [sys.executable, '-I', ENTRY, 'done', '--data', self.data, self.now['token'], 'work']
        both = [subprocess.Popen(line, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) for _ in range(2)]
        self.assertEqual(sorted(process.wait() for process in both), [0, 3])


class Program(Case):
    def test_a_step_of_the_program_that_fails_is_run_again(self):
        opened = FREE_TEXT['act open-clone']
        self.answers(FREE_TEXT, **{'act open-clone': ['crash', opened]})
        self.start()
        self.done('work')
        self.done('named', 'words=x')
        failed = self.call(
            'done', self.now['token'], 'written', *(part for pair in DRAFT for part in ('--set', pair)), code=4
        )
        self.assertIn('no network', failed.stderr)
        token = json.loads(self.call('where', '--json').stdout)['token']
        self.call('done', token, 'opened', code=3)
        self.now = json.loads(self.call('again', token, '--json').stdout)
        self.at('implement')

    def test_a_held_request_waits_for_the_person(self):
        self.answers(
            {'commands': {}, 'act identify': {'result': 'name-to-do'}, 'act check-eligible': {'result': 'held'}}
        )
        self.start('billing-export')
        self.at('ask-start')
        self.done('wait')
        self.at('end')

    def test_a_flow_that_cannot_be_used_is_named(self):
        path = os.path.join(self.folder, 'bad.json')
        with open(path, 'w', encoding='utf-8') as file:
            json.dump(
                {
                    'first': 'a',
                    'states': {'a': {'who': 'ai', 'do': '', 'results': {'x': 'b'}}, 'end': {'who': 'program'}},
                },
                file,
            )
        bad = subprocess.run(
            [sys.executable, '-I', ENTRY, 'verify', '--flow', path], capture_output=True, text=True, check=False
        )
        self.assertEqual(bad.returncode, 2)
        self.assertIn('leads to b, which does not exist', bad.stderr)


if __name__ == '__main__':
    unittest.main()
