"""What the words of a work ask for besides the change: the tests they name, and something to publish or deploy, of any
kind, which holds the end of the work until it is read back.

Run by ../test-execution-flow.sh, or by name: python3 -m unittest test_asks.Delivery (from this folder).
"""

import contextlib
import io
import json
import os
import subprocess
import sys
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..'), HERE]

from cases import cases  # noqa: E402
from execution_flow import asks, flow, hooks, request_actions, tests_of  # noqa: E402
from execution_flow.outside import Never  # noqa: E402
from execution_flow.side import SideError  # noqa: E402
from execution_flow.store import Store  # noqa: E402
from test_workspace import FLOW, Workspace, program  # noqa: E402

HEAD = 'a' * 40
SENT = 'acme-ui 1.4.0-rc.1 in the feed'


class Words(Workspace):
    """What the words of the person ask for."""

    def setUp(self):
        """A clone with a test in it."""
        super().setUp()
        os.makedirs(os.path.join(self.clone, 'test'))
        with open(os.path.join(self.clone, 'test', 'contrast.test.ts'), 'w', encoding='utf-8') as file:
            file.write('test 1\n')

    def request(self, text):
        """The file of the request, with this text."""
        path = self.side.path(self.run_of['data']['request'])
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as file:
            file.write(text)

    def test_what_a_text_asks_for(self):
        """Tests and publications of any kind, in both languages; never what says the rule itself, nor a record."""
        for text, found in cases('what_a_text_asks_for'):
            with self.subTest(text=text):
                self.assertEqual(asks.find(text), found)

    def test_the_words_a_step_answers_to(self):
        """Its own section; the last one left, what is in no step too: it is done at the end of the request."""
        table = cases('the_words_a_step_answers_to')
        self.request('\n'.join(table['request']))
        for step, status, found in table['steps']:
            run = {'data': {**self.run_of['data'], 'name': 'x', 'step': step}}
            steps = [{'id': name, 'status': one} for name, one in status.items()]
            with self.subTest(step=step, status=status), mock.patch.object(self.side, 'steps', return_value=steps):
                self.assertEqual(asks.left(self.side, run), found)

    def test_the_text_the_instructions_and_what_was_said_later(self):
        """A typed text with no request, the words after its name, and what the person typed during the work."""
        run = {
            'text': 'Publish the package.',
            'data': {'clones': [self.clone]},
            'said': ['Rode os testes de contraste.'],
        }
        self.assertEqual(asks.left(self.side, run), ['Publish the package.', 'Rode os testes de contraste.'])
        run['data'].update(answered=['Publish the package.'], instructions='Deploy it to staging.')
        self.assertEqual(asks.left(self.side, run), ['Deploy it to staging.', 'Rode os testes de contraste.'])

    def test_what_no_second_try_takes_as_a_test(self):
        """What could not run, or brings more than tests: nobody is asked for what runs here. A command no pattern
        knows is taken then."""
        other = os.path.join(self.root, '.work/clones/w/web')
        for name, clones, way in cases('what_no_second_try_takes_as_a_test'):
            data = {'clones': [self.clone, other][:clones], 'asks': ['1. Tests.'], 'asked': f'1 => test: {name}'}
            with self.subTest(name=name, clones=clones):
                why = asks.wrong(self.side, {'text': 'Tests.', 'data': data})
                self.assertEqual('right' if not why else 'never' if isinstance(why, Never) else 'once', way, why)
                said = {'ok': not why, 'why': why, 'never': way == 'never'}
                self.assertEqual(self.proof('asks-named', {'text': 'Tests.', 'data': data}), said)

    def test_the_only_clone_is_in_front_of_no_test(self):
        """Given with it, the test is kept without it, as the list names it; what is delivered stays as it is."""
        asked = ['a => test: billing-api: npm test', 'b => deliver: billing-api: the package']
        found = asks.kept({'data': {'clones': [self.clone], 'asked': asked}})
        self.assertEqual((found['asked_tests'], found['deliveries']), (['npm test'], ['billing-api: the package']))

    def test_one_wrong_line_hides_no_other(self):
        """Every line is judged at once: what no second try takes makes the whole answer so, and all of it is said."""
        data = {'clones': [self.clone, os.path.join(self.root, '.work/clones/w/web')]}
        data['asks'] = ['1. Tests: all.', '2. Then the tests of the web.']
        for case in cases('one_wrong_line_hides_no_other'):
            run = {'text': 'Tests: all. Then the tests of the web.', 'data': {**data, 'asked': case['asked']}}
            with self.subTest(asked=case['asked']):
                why = asks.wrong(self.side, run)
                self.assertEqual(isinstance(why, Never), case['never'], why)
                self.assertEqual(bool(why), bool(case['says']), why)
                for said in case['says']:
                    self.assertIn(said, why)

    def proof(self, name, run):
        """What the machine is answered when it asks for a proof."""
        with (
            mock.patch.object(sys, 'stdin', io.StringIO(json.dumps({**self.run_of, **run}))),
            contextlib.redirect_stdout(io.StringIO()) as out,
        ):
            program().actions(self.side, ['request', 'proof', name])
        return json.loads(out.getvalue())

    def test_each_answer_is_judged(self):
        """In the words of the person, with a test that is there or a command that only runs tests."""
        data = {'clones': [self.clone], 'asks': ['1. Tests: the contrast.', '2. Publish the package.']}
        run = {'text': 'Tests: the contrast. Publish the package. Then deploy the site.', 'data': data}
        for asked, why in cases('each_answer_is_judged'):
            with self.subTest(asked=asked):
                said = asks.wrong(self.side, {**run, 'data': {**data, 'asked': asked}})
                self.assertEqual(bool(said), bool(why), said)
                self.assertIn(why, said)

    def test_the_person_answers_with_words_of_no_text(self):
        """At a step of the person; a session never invents them."""
        data = {'clones': [self.clone], 'asked': 'publish it now => deliver: the package in the feed'}
        self.assertIn('not of the request', request_actions.asks_named(self.side, {'text': 'x', 'data': data}))
        self.assertEqual(request_actions.asks_of_the_person(self.side, {'text': 'x', 'data': data}), '')

    def test_where_the_work_goes_on(self):
        """Before the change is tested, never to a delivery."""
        for came, asked, to in cases('where_the_work_goes_on'):
            history = [{'state': state, 'result': 'x'} for state in came]
            run = {'text': '', 'history': history, 'data': {'clones': [self.clone], 'asked': asked}}
            with self.subTest(came=came, asked=asked):
                self.assertEqual(request_actions.save_asks(self.side, run)['result'], to)

    def test_what_is_asked_needs_no_change_of_a_file(self):
        """A step may only test or deliver what is there."""
        with mock.patch.object(request_actions, 'bases', return_value={}):
            for more, closes in cases('what_is_asked_needs_no_change_of_a_file'):
                run = {'data': {'clones': [self.clone], **more}}
                self.assertEqual(request_actions.clone_changed(self.side, run) == '', closes)

    def test_the_list_takes_the_tests_asked_for(self):
        """With nothing of the code changed: they are given to the list of their clone."""
        run = {'skill': 'request', 'data': {'clones': [self.clone], 'asked_tests': ['npm test']}}
        found = ('some', {'tests': ['npm test'], 'not_run': []})
        with (
            mock.patch.object(request_actions, 'bases', return_value={}),
            mock.patch.object(request_actions, 'list_all', return_value=found) as listed,
        ):
            self.assertEqual(request_actions.list_tests(self.side, run)['result'], 'some')
        self.assertEqual(listed.call_args.args[-2:], (['npm test'], []))

    def test_what_the_person_types_is_kept(self):
        """In the open flow; never what the program of the session writes as a prompt."""
        for text, kept in cases('what_the_person_types_is_kept'):
            self.at('deliver')
            with self.subTest(text=text), mock.patch.object(hooks, 'shown', return_value=''):
                hooks.prompt(self.side, {'session_id': 's1', 'prompt': text})
                self.assertEqual(Store(self.side.data).read('abc123').get('said', []), kept)


class Order(unittest.TestCase):
    """The way to a delivery."""

    def reached(self, start, without):
        """The steps reached from one, with some taken out."""
        states, found, left = flow.load(FLOW)['states'], set(), [start]
        while left:
            name = left.pop()
            if name in found or name in without or name == flow.BACK:
                continue
            found.add(name)
            left += (states[name].get('results') or {}).values()
        return found

    def test_nothing_is_delivered_before_its_tests_and_its_commit(self):
        """A test that fails leads to the correction. save-asks is judged by where it came from, in Words."""
        for step in cases('nothing_is_delivered_before'):
            self.assertIn('deliver', self.reached('implement', {'save-asks'}))
            self.assertNotIn('deliver', self.reached('implement', {'save-asks', step}))
        self.assertNotIn('deliver', self.reached('fix', {'save-asks', 'list-tests'}))

    def test_no_work_is_recorded_before_its_deliveries(self):
        """Every way to the record passes by the step that finds them."""
        self.assertNotIn('find-record', self.reached('implement', {'find-delivery', 'give-up'}))
        self.assertNotIn('finish-step', self.reached('leave-open', set()))


class Delivery(Workspace):
    """What was asked to publish or deploy."""

    def run_with(self, **data):
        """A run at deliver, with something to deliver."""
        given = {**self.run_of['data'], 'deliveries': [SENT], 'step': 'step8', **data}
        history = [{'state': 'find-delivery', 'result': 'some', 'at': '2026-12-30T12:00:00Z'}]
        return {**self.run_of, 'state': 'deliver', 'history': history, 'data': given}

    def test_it_is_read_back(self):
        """By a command of the execution record, from the commit of now, after the step began, never the one that
        sends it."""
        log = os.path.join(self.root, 'x.log')
        with open(log, 'w', encoding='utf-8') as file:
            file.write('name   version\nacme-ui  1.4.0-rc.1\n')
        good = {'command': ['npm', 'view', 'acme-ui@1.4.0-rc.1'], 'commit': HEAD, 'result': 'pass', 'log': 'x.log'}
        good |= {'start': '2026-12-30T09:00:05-03:00', 'end': '2026-12-30T09:00:06-03:00'}
        for change, delivered, why in cases('it_is_read_back'):
            printed = json.dumps({'steps': [{**good, **change}]})
            done = subprocess.CompletedProcess([], 0, printed, '')
            with (
                self.subTest(change=change, delivered=delivered),
                mock.patch.object(asks, 'not_clean', return_value=''),
                mock.patch.object(asks, 'git', return_value=HEAD),
                mock.patch.object(self.side, 'run', return_value=done),
            ):
                said = request_actions.read_back(self.side, self.run_with(delivered=delivered))
                self.assertEqual(bool(said), bool(why), said)
                self.assertIn(why, said)

    def test_a_step_is_never_done_without_it(self):
        """Neither recorded as done, nor its work: only what was read back, what the person saw, or what they gave
        up lets it go."""
        run = self.run_with()
        with mock.patch.object(self.side, 'must') as must:
            self.assertRaises(SideError, request_actions.finish_step, self.side, run)
            self.assertRaises(SideError, request_actions.find_record, self.side, run)
            must.assert_not_called()
        with mock.patch.object(request_actions, 'git', return_value=HEAD[:12]):
            for data, verdict, left in cases('a_step_is_never_done_without_it'):
                found = request_actions.find_delivery(self.side, self.run_with(**data))
                with self.subTest(data=data):
                    self.assertEqual(found['result'], verdict)
                    self.assertEqual(asks.waiting({'deliveries': [SENT], **found['data']}), left)
        gone = request_actions.give_up(self.side, self.run_with(given_up='leave it for January'))['data']
        self.assertEqual((asks.waiting(gone), len(gone['not_delivered'])), ([], 1))

    def test_what_is_left_for_another_day_is_said(self):
        """The step stays open, and the board says why."""
        said = request_actions.leave_open(self.side, self.run_with())['data']['left']
        self.assertEqual(said, f'step8 stays open: not delivered: {SENT}')

    def test_the_same_commits_are_reviewed_once(self):
        """A delivery or a test asked for later changes nothing of what was approved; a blocker does."""
        for results, heads, verdict in cases('the_same_commits_are_reviewed_once'):
            run = self.run_with(reviewed=heads)
            run['history'] = [{'state': 'review', 'result': one} for one in results]
            with (
                self.subTest(results=results, heads=heads),
                mock.patch.object(request_actions, 'has_life', return_value=True),
                mock.patch.object(request_actions, 'git', return_value='b'),
                mock.patch.object(self.side, 'must', return_value='x'),
                mock.patch.object(request_actions, 'bases', return_value={self.clone: 'a1'}),
                mock.patch.object(tests_of, 'plan_of', return_value={'explained': ['a.ts:4: w: the same']}),
            ):
                found = request_actions.find_review(self.side, run)
                self.assertEqual(found['result'], verdict)
                # an answer given in another session of the same step is judged too
                self.assertEqual(found['data'].get('explained'), ['a.ts:4: w: the same'] if verdict == 'step' else None)


class Criteria(Workspace):
    """What the section of a step says of what it covers."""

    def test_a_criterion_not_proven_keeps_the_step_open(self):
        """Each one is said; the step closes by itself only with all of them proven."""
        text = '### step8: the feed\n\nWhy: it ends the work. Covers: BR-1, AC-4, AC-5.\n'
        run = {'data': {'step': 'step8'}}
        for section, closes, opens in cases('a_criterion_not_proven_keeps_the_step_open'):
            with (
                self.subTest(section=section),
                mock.patch.object(request_actions, 'section_of_stop', return_value=('', section, text)),
            ):
                self.assertEqual(request_actions.stop_written(self.side, run) == '', closes)
                self.assertEqual(request_actions.stop_names_the_open(self.side, run) == '', opens)


if __name__ == '__main__':
    unittest.main()
