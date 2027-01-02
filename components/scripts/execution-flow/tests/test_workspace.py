"""The scenarios of the flows on a workspace, with no workspace: the contradictions of a request, the next request of a
group, and what the hooks answer at each step.

Run by ../test-execution-flow.sh, or by name: python3 -m unittest test_workspace.Hooks (from this folder).
"""

import contextlib
import datetime
import importlib.util
import io
import itertools
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..'), HERE]

from cases import cases  # noqa: E402
from execution_flow import (  # noqa: E402
    commit_message,
    contradictions,
    ending,
    flow,
    hooks,
    merge_actions,
    new_request_actions,
    next_request,
    proof,
    request_actions,
    several,
    tests_of,
)
from execution_flow.config import any_of, section  # noqa: E402
from execution_flow.ledger import Ledger, content_of  # noqa: E402
from execution_flow.machine import Machine, Refused  # noqa: E402
from execution_flow.side import Side, SideError, not_clean  # noqa: E402
from execution_flow.store import Store  # noqa: E402
from execution_flow.tests_of import label, unlabel  # noqa: E402

SIDE = os.path.join(HERE, '..', 'sides', 'product.json')
FLOW = os.path.join(HERE, '..', 'flows', 'request.json')


def program():
    """The short command, as a module."""
    spec = importlib.util.spec_from_file_location('workspace_flow', os.path.join(HERE, '..', 'workspace-flow.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Contradictions(unittest.TestCase):
    """What a request says against a rule."""

    def test_the_real_cases(self):
        """Found in both languages; a rule repeated, and an ordinary sentence, are none."""
        rules = contradictions.load()
        for text, how_many in cases('the_real_cases'):
            with self.subTest(text=text):
                self.assertEqual(len(contradictions.find(text, rules)), how_many)

    def test_what_the_person_kept_is_none(self):
        """In the short form and in the long one; another sentence still counts."""
        for line in cases('what_the_person_kept_is_none'):
            text = f'**What:** The freight. Run all the tests.\n{line}\n'
            self.assertEqual(contradictions.find(text, contradictions.load()), [])
            self.assertEqual(len(contradictions.find(text + 'Push it to main.\n', contradictions.load())), 1)


class Message(unittest.TestCase):
    """The message of a commit, before it runs."""

    def test_the_format(self):
        """Each way of giving it; a merge that keeps the message of git has none to check."""
        with open(SIDE, encoding='utf-8') as file:
            rule = json.load(file)['commit']
        good = ['-m', 'fix(freight): free over 100', '-m', '- The rule of the owner', '-m', rule['last']]
        git = ['git', '-C', 'x', 'commit']
        self.assertEqual(commit_message.wrong([*git, *good], rule), '')
        self.assertEqual(commit_message.wrong([*git, '--no-edit'], rule), '')
        publish = f"git -C custom commit -m 'docs: x' -m '- y; z' -m '{rule['last']}' -- a.md && git -C custom push"
        self.assertEqual(commit_message.wrong(['bash', '-c', publish], rule), '')
        for bad, how_many in cases('the_format'):
            with self.subTest(bad=bad):
                self.assertEqual(len(commit_message.wrong([*git, *bad], rule).splitlines()), how_many)
        self.assertTrue(commit_message.wrong(['bash', '-c', publish.replace('- y', 'y')], rule))

    def test_only_a_commit_runs_as_one(self):
        """The step of a commit is no way to run anything else."""
        for line, good in cases('only_a_commit_runs_as_one'):
            with self.subTest(line=line):
                self.assertEqual(commit_message.not_a_commit(line) == '', good)


class Workspace(unittest.TestCase):
    """A side over an empty folder."""

    def setUp(self):
        """The folder, and a session in a run at implement."""
        self.root = tempfile.mkdtemp()
        self.side = Side(self.root, SIDE)
        os.makedirs(os.path.join(self.side.data, 'runs'))
        clone = os.path.join(self.root, '.work/clones/w/billing-api')
        self.run_of = {
            'id': 'abc123',
            'flow': FLOW,
            'skill': 'request',
            'session': 's1',
            'started': '1',
            'state': 'implement',
            'token': 'abc123-0',
            'data': {'clones': [clone], 'request': 'custom/requests/doing/x.md'},
        }
        self.clone = clone

    def at(self, state, **more):
        """The run at a state."""
        Store(self.side.data).write({**self.run_of, 'state': state, **more})

    def listed(self, tests):
        """The last list of the clone: {test: the paths it is for, or what the list says of it}; the clone."""
        os.makedirs(self.clone, exist_ok=True)
        path = proof.list_path(self.clone, self.side.data)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        run = [
            {'test': name, 'paths': [], **more} if isinstance(more, dict) else {'test': name, 'paths': more}
            for name, more in tests.items()
        ]
        with open(path, 'w', encoding='utf-8') as file:
            json.dump({'run': run}, file)
        return self.clone


class Hooks(Workspace):
    """The answers of the hooks."""

    def denied(self, event, session='s1', **values):
        """Whether the hook denies a tool call."""
        with mock.patch.object(hooks, 'shown', return_value='the step'):
            given = {'session_id': session, 'cwd': self.root, 'tool_input': values}
            return hooks.EVENTS[event](self.side, given) is not None

    def stopped(self, tasks):
        """Whether the hook holds the end of the turn while these tasks are in the background."""
        with mock.patch.object(hooks, 'shown', return_value='the step'):
            return hooks.stop(self.side, {'session_id': 's1', 'background_tasks': tasks}) is not None

    def test_a_file_only_where_the_step_authorizes(self):
        """Another session, and a file outside the workspace, are never held."""
        code, draft = f'{self.clone}/a.py', f'{self.root}/.work/requests/x.md'
        request = f'{self.root}/custom/requests/doing/x.md'
        self.at('implement')
        answers = [self.denied('write', file_path=path) for path in (code, draft, request, '/other/a.py')]
        self.assertEqual(answers, [False, True, True, False])
        self.at('write-stopped')
        self.assertEqual([self.denied('write', file_path=path) for path in (code, request)], [True, False])
        self.assertFalse(self.denied('write', session='s2', file_path=code))
        for _ in range(3):
            self.assertTrue(self.denied('write', session='s2', file_path=f'{self.side.data}/runs/x.json'))

    def test_a_command_only_as_the_step_says(self):
        """The step is the one of the tests: they run by the short command only."""
        for line, denied in cases('a_command_only_as_the_step_says'):
            self.at('test')
            with self.subTest(line=line):
                self.assertEqual(self.denied('bash', command=line), denied)
        self.at('commit')
        self.assertTrue(self.denied('bash', command='git -C x commit -m y'))
        line = 'bash scripts/flow.sh run abc123-0 commit -- git -C x commit -m y'
        self.assertFalse(self.denied('bash', command=line))

    def test_a_change_is_read_by_the_flow(self):
        """At a review, by the command of the step, which asks nobody; at another step git reads as always."""
        for line, denied in cases('a_change_is_read_by_the_flow'):
            with self.subTest(line=line):
                self.at('review')
                self.assertEqual(self.denied('bash', command=line), denied)
                self.at('implement')
                self.assertFalse(self.denied('bash', command=line))

    def test_the_short_command_by_its_whole_path(self):
        """Refused with the form the permission knows; the same name in another folder is another command."""
        self.at('commit')
        whole = f'bash {self.side.root}/scripts/flow.sh run abc123-0 commit -- git add a'
        self.assertTrue(self.denied('bash', command=whole))
        self.assertFalse(self.denied('bash', command='bash scripts/flow.sh run abc123-0 commit -- git add a'))
        self.assertFalse(self.denied('bash', command='bash /other/scripts/flow.sh where'))

    def test_the_same_again_goes_on_outside(self):
        """Each kind once at each step, with a note; never the gate nor the end of a merge, and nothing in a merge."""
        cases_of = [
            ('bash', {'command': 'python3 -m unittest test_a.py'}),
            ('bash', {'command': 'git -C x commit -m y'}),
            ('bash', {'command': 'bash scripts/aiwp-cmds.sh step start w'}),
            ('write', {'file_path': f'{self.clone}/a.py'}),
        ]
        for event, values in cases_of:
            self.at('review')
            with self.subTest(values=values):
                self.assertEqual([self.denied(event, **values) for _ in range(3)], [True, False, False])
                notes = Store(self.side.data).read('abc123')['outside']
                self.assertEqual(len(notes), 1)
                self.assertTrue(event == 'write' or 'test' not in str(values) or values['command'] in notes[0], notes)
            self.at('review', locked=True)
            self.assertEqual([self.denied(event, **values) for _ in range(3)], [True] * 3)
        for words in ('gate --merge w/c 0', 'merged w/c', 'close w --discard'):
            self.at('test')
            with self.subTest(words=words):
                line = f'bash scripts/aiwp-cmds.sh {words}'
                self.assertEqual([self.denied('bash', command=line) for _ in range(5)], [True] * 5)

    def test_a_step_done_by_hand_denies_nothing(self):
        """The program failed twice there: the session has its commands, but the ones of a merge."""
        self.at('start-step', broken=2)
        self.assertFalse(self.denied('bash', command='bash scripts/aiwp-cmds.sh step start w'))
        self.assertTrue(self.denied('bash', command='bash scripts/aiwp-cmds.sh merged w/c'))
        self.assertTrue(self.denied('stop'), 'the turn goes on')
        self.at('start-step', broken=2, locked=True, token='abc123-1')
        self.assertFalse(self.denied('stop'), 'it is for the person')

    def test_the_turn_ends_at_the_person_or_at_the_end(self):
        """At a step of the session it is held, not for ever."""
        for state, held in cases('the_turn_ends_at_the_person_or_at_the_end'):
            self.at(state, token=f'abc123-{state}')
            self.assertEqual(self.denied('stop'), held, state)
        self.at('implement', token='abc123-7')
        for status, held in cases('the_turn_ends_while_a_task_works'):
            self.assertEqual(self.stopped([{'type': 'subagent', 'status': status}]), held, status)
        self.at('implement', token='abc123-9')
        self.assertEqual([self.denied('stop') for _ in range(4)], [True, True, False, False])

    def test_a_refusal_says_the_command(self):
        """The one of the step, ready to run."""
        self.at('review')
        for line, says in cases('a_refusal_says_the_command'):
            given = {'session_id': 's1', 'tool_input': {'command': line.replace('ROOT', self.root)}}
            said = hooks.bash(self.side, given)['hookSpecificOutput']['permissionDecisionReason']
            with self.subTest(line=line):
                self.assertIn(says, said)


class Flows(unittest.TestCase):
    """What the real flows never have, whatever their steps become."""

    def test_what_each_flow_never_does(self):
        """A merge never goes outside its flow, goes on past no barred test and never offers to run only some tests;
        a new request touches no code."""
        for case in cases('what_each_flow_never_does'):
            real = flow.load(os.path.join(HERE, '..', 'flows', f'{case["flow"]}.json'))
            states = real['states']
            with self.subTest(flow=case['flow']):
                self.assertEqual(real.get('outside', True), case['outside'])
                allowed = {action for state in states.values() for action in state.get('allows', {})}
                self.assertEqual(allowed & set(case['neverAllows']), set())
                self.assertEqual(set(states) & set(case['neverAt']), set())
                for state, results in case['onlyResults'].items():
                    self.assertEqual(sorted(states[state]['results']), results, state)

    def test_the_person_may_ask_to_wait(self):
        """In every flow; and only that wait is reached from a step that goes back, whose way back it keeps."""
        for name in ('request', 'merge', 'new-request'):
            states = flow.load(os.path.join(HERE, '..', 'flows', f'{name}.json'))['states']
            with self.subTest(flow=name):
                results = states['ask-person']['results']
                self.assertLessEqual({'answered': '@back', 'wait': 'wait-person'}.items(), results.items())
                self.assertLessEqual(set(results), {'answered', 'wait', 'runner'})
                self.assertEqual(states['wait-person']['who'], 'person')
                self.assertEqual(states['wait-person']['results'], {'resumed': '@back'})
                back = {state for state, step in states.items() if flow.goes_back(step)}
                pairs = {(state, to) for state in back for to in flow.targets(states[state]) if to in back}
                self.assertEqual(pairs, {('ask-person', 'wait-person')})

    def test_a_long_list_runs_whole_or_stops(self):
        """At a merge the person is told what is left and how long it takes: all of it runs, or nothing enters."""
        states = flow.load(os.path.join(HERE, '..', 'flows', 'merge.json'))['states']
        case, asked = cases('a_long_list_runs_whole_or_stops'), states['ask-tests']
        self.assertEqual(states['list-tests']['results']['too-long'], 'ask-tests')
        self.assertEqual(asked['results'], case['results'])
        self.assertNotIn('needs', asked)
        for word in case['says']:
            self.assertIn(word, asked['do'])
        self.assertEqual(states['say-stopped']['results'], {'said': 'end'})

    def test_a_step_says_how_to_give_several_lines(self):
        """In both ways, wherever it takes them."""
        for name in ('request', 'merge'):
            states = flow.load(os.path.join(HERE, '..', 'flows', f'{name}.json'))['states']
            for state, step in states.items():
                asked = {one for needs in step.get('needs', {}).values() for one in needs}
                if asked & {'proofs', 'runner', 'answers', 'delivered'} or state == 'name-asks':
                    with self.subTest(flow=name, state=state):
                        self.assertIn(several.HOW, step['do'])

    def test_a_contradiction_goes_to_the_person(self):
        """Wherever it is found, the flow leads to a question, never to a step of the session."""
        for name, state, result in cases('a_contradiction_goes_to_the_person'):
            states = flow.load(os.path.join(HERE, '..', 'flows', f'{name}.json'))['states']
            with self.subTest(flow=name, state=state):
                self.assertEqual(states[states[state]['results'][result]]['who'], 'person')

    def test_a_request_is_checked_before_its_clone(self):
        """Once read, whether it is of the index or a file: nothing opens before the check."""
        states = flow.load(FLOW)['states']
        for read, check in cases('a_request_is_checked_before_its_clone'):
            self.assertEqual(states[read]['results'], {'read': check})


class Rules(Workspace):
    """What the actions do with a request against a rule."""

    def test_each_place_that_reads_a_request(self):
        """The text of a new one, its file, and the file of one about to run, of the index or by hand."""
        path = os.path.join(self.root, 'x.md')
        run = {'text': '', 'data': {'request': path, 'clones': [self.root]}}
        fine = mock.Mock(returncode=0, stdout='{}', stderr='')
        for text, against in cases('each_place_that_reads_a_request'):
            with open(path, 'w', encoding='utf-8') as file:
                file.write(text)
            with self.subTest(text=text), mock.patch.object(self.side, 'run', return_value=fine):
                found = [
                    new_request_actions.identify(self.side, {**run, 'text': text}),
                    new_request_actions.check_request(self.side, run),
                    request_actions.check_rules(self.side, run),
                    request_actions.ACTS['check-file'](self.side, {'data': {'file': 'x.md'}}),
                ]
                want = ['against-rules', *['contradictions'] * 3] if against else ['ideas', 'ok', 'clean', 'clean']
                self.assertEqual([one['result'] for one in found], want)


class Record(Workspace):
    """A typed text, that never had a request."""

    def test_the_index_only_at_the_merge(self):
        """Its clone opens with no request; the merge adds the entry, then records it as delivered."""
        data = {'clones': [self.clone], 'words': 'free freight', 'repos': ['billing-api'], 'draft': 'd.md'}
        with (
            mock.patch.object(self.side, 'open', return_value=('opened', {})) as opened,
            mock.patch.object(ending, 'named', return_value={}),
        ):
            request_actions.open_clone(self.side, {'data': data})
        self.assertEqual(opened.call_args.args, ('feat/free-freight', ['billing-api']))
        self.at('end', data=data, text='free freight over 100')
        run = {'data': {**data, 'name': '', 'branch': 'feat/free-freight'}}
        with mock.patch.object(merge_actions, 'only_requests', return_value=False):
            found = merge_actions.find_record(self.side, run)
        self.assertEqual((found['result'], found['data']['words']), ('draft', 'free freight over 100'))
        run['data'].update(found['data'], summary='s', keywords=['k'], focus='billing-api')
        for known, calls in cases('the_index_only_at_the_merge'):
            with (
                self.subTest(known=known),
                mock.patch.object(self.side, 'item', return_value=known),
                mock.patch.object(self.side, 'must') as must,
                mock.patch.object(merge_actions, 'publish_config'),
                mock.patch.object(ending, 'moved', return_value=''),
            ):
                merge_actions.record(self.side, run)
                self.assertEqual([list(call.args[: len(calls[0])]) for call in must.call_args_list], calls)


class Typed(Workspace):
    """What the person typed after the command."""

    def test_an_option_arrives_whole(self):
        """The first -- is of the command line; the ones of the person stay."""
        command = program()
        for words, text in cases('an_option_arrives_whole'):
            with self.subTest(words=words), mock.patch.object(command, 'go') as go:
                command.start(self.side, words)
                self.assertEqual(go.call_args.args[-1], text)


class Run(Workspace):
    """What run takes."""

    def test_nothing_but_a_commit(self):
        """Another action of a step, or another command as a commit, never reaches the facade."""
        command = program()
        for action, line, runs in cases('nothing_but_a_commit'):
            with self.subTest(action=action, line=line), mock.patch.object(command, 'go') as go:
                if runs:
                    command.run_script(self.side, ['abc123-0', action, '--', *line])
                    self.assertEqual(list(go.call_args.args[-4:]), line[-4:])
                else:
                    with self.assertRaises(SideError):
                        command.run_script(self.side, ['abc123-0', action, '--', *line])
                    go.assert_not_called()


class Gone(Workspace):
    """The commands of the release."""

    def test_they_are_no_command_and_the_answer_says_where(self):
        """A usage error, which names the call that says the step."""
        for name in ('free', 'ask'):
            line = [sys.executable, '-I', os.path.join(HERE, '..', 'workspace-flow.py'), '--root', self.root]
            done = subprocess.run([*line, '--side', SIDE, name, 'x'], capture_output=True, text=True, check=False)
            with self.subTest(name=name):
                self.assertEqual(done.returncode, 2)
                self.assertIn('no such command: bash scripts/flow.sh where', done.stderr)


class Prove(Workspace):
    """What the tests did, as the answer of the step."""

    def test_each_end_answers_by_itself(self):
        """A failure comes first; a suite left holds the step."""
        self.at('test', data={**self.run_of['data'], 'tests': ['a', 'b']})
        command = program()
        for kinds, answer in cases('each_end_answers_by_itself'):
            names = ('passed', 'failed', 'barred', 'survived', 'waiting', 'suites', 'not-mutated')
            found = {**{name: [] for name in names}, **kinds}
            with (
                self.subTest(kinds=kinds),
                mock.patch.object(tests_of, 'prove', return_value=found) as prove,
                mock.patch.object(command, 'go') as go,
                contextlib.redirect_stdout(io.StringIO()),
            ):
                left = command.run_prove(self.side, ['abc123-0'])
                self.assertEqual(prove.call_args.args[2], ['a', 'b'])
                self.assertEqual(list(go.call_args.args[6:]) if go.called else left, answer)


class Diff(Workspace):
    """What the reviewer reads."""

    def test_the_change_from_its_base_with_the_new_files(self):
        """Of the clone of the run; a token of no run shows nothing."""
        self.at('review')
        answers = {'merge-base': 'abc', 'diff': 'the patch', 'ls-files': 'new.py'}
        command, shown = program(), io.StringIO()
        with (
            mock.patch.object(command, 'git', side_effect=lambda _clone, name, *_rest: answers[name]) as git,
            mock.patch.object(request_actions, 'bases', return_value={self.clone: 'origin/developer'}),
            contextlib.redirect_stdout(shown),
        ):
            command.diff(self.side, ['abc123-0', 'a.py'])
        self.assertEqual(shown.getvalue(), 'w/billing-api: abc..\nthe patch\nNew files, not added yet:\nnew.py\n')
        self.assertEqual([call.args[-1] for call in git.call_args_list], ['HEAD', 'a.py', 'a.py'])
        self.assertRaises(SideError, command.diff, self.side, ['ffffff-0'])


class Behind(Workspace):
    """The folder of the requests, when it is not at its remote."""

    def test_the_request_is_the_one_in_doing(self):
        """Where the remote has it, with why the folder could not follow."""
        run = {'data': {'name': 'x', 'work': 'w'}}
        with (
            mock.patch.object(request_actions, 'delivered_all'),
            mock.patch.object(request_actions, 'has_life', return_value=True),
            mock.patch.object(request_actions, 'catch_up', return_value='a.md would be overwritten'),
        ):
            found = request_actions.find_record(self.side, run)['data']
        self.assertEqual(found.pop('outside'), [])
        self.assertEqual(found, {'request': 'custom/requests/doing/x.md', 'behind': 'a.md would be overwritten'})

    def test_it_follows_the_remote_or_says_why(self):
        """A file someone has open in the way stays as it is; so does a history of its own, and a remote not there."""
        origin, custom = os.path.join(self.root, 'origin'), self.side.path(self.side.config['custom'])
        who = {f'GIT_{role}_{what}': 'acme' for role in ('AUTHOR', 'COMMITTER') for what in ('NAME', 'EMAIL')}

        def git(where, *words):
            """A git command."""
            subprocess.run(['git', '-C', where, *words], check=True, capture_output=True, env={**os.environ, **who})

        def written(where, text):
            """The file of these scenarios."""
            with open(os.path.join(where, 'a.md'), 'w', encoding='utf-8') as file:
                file.write(text)

        os.makedirs(origin)
        git(origin, 'init', '-q', '-b', 'docs/x')
        written(origin, '1')
        git(origin, 'add', '-A')
        git(origin, 'commit', '-qm', 'one')
        git(self.root, 'clone', '-q', origin, custom)
        written(origin, '2')
        git(origin, 'commit', '-qam', 'two')
        written(custom, 'open')
        self.assertIn('a.md', request_actions.catch_up(self.side))
        with open(os.path.join(custom, 'a.md'), encoding='utf-8') as file:
            self.assertEqual(file.read(), 'open')
        written(custom, '1')
        self.assertEqual(request_actions.catch_up(self.side), '')
        with open(os.path.join(custom, 'a.md'), encoding='utf-8') as file:
            self.assertEqual(file.read(), '2')
        written(custom, 'mine')
        git(custom, 'commit', '-qam', 'mine')
        written(origin, '3')
        git(origin, 'commit', '-qam', 'three')
        self.assertTrue(request_actions.catch_up(self.side))
        git(custom, 'config', 'remote.origin.url', os.path.join(self.root, 'gone'))
        self.assertIn('gone', request_actions.catch_up(self.side))
        git(custom, 'remote', 'remove', 'origin')
        self.assertEqual(request_actions.catch_up(self.side), '', 'with no remote it is behind nothing')

    def test_no_step_is_read_before_it_follows(self):
        """Which step comes next, what is left of the request, and whether it may enter."""
        done, asked = subprocess.CompletedProcess([], 1, 'step2', ''), []
        items = {False: ('to-do', 'step1'), True: ('doing', 'step2')}

        def item(_kind, _name):
            """The request as the folder holds it: before it follows its remote, as it was."""
            status, following = items['remote' in asked]
            steps = [{'id': 'step1', 'status': 'done'}, {'id': 'step2', 'status': 'pending'}]
            return {'item': {'status': status, 'path': 'x.md', 'steps': steps}, 'next': following}

        def ask(*words):
            """A command of the workspace, on the folder as it is."""
            asked.append(' '.join(words[:2]))
            return done if words[0] == 'index' else subprocess.CompletedProcess([], 0, '', '')

        data = {'name': 'x', 'work': 'w', 'clones': []}
        for actions, state, text, given in (
            (request_actions, 'identify', 'x', {'result': 'name-doing', 'behind': 'behind'}),
            (request_actions, 'find-step', '', {'step': 'step2', 'behind': 'behind'}),
            (request_actions, 'start-step', '', {'result': 'started', 'behind': 'behind'}),
            (request_actions, 'finish-step', '', {'left': 'step2', 'behind': 'behind'}),
            (merge_actions, 'check-steps', '', {'why': 'step2\nbehind'}),
        ):
            asked.clear()
            with (
                self.subTest(state=state),
                mock.patch.object(self.side, 'item', side_effect=item),
                mock.patch.object(self.side, 'ask', side_effect=ask),
                mock.patch.object(request_actions, 'delivered_all'),
                mock.patch.object(request_actions, 'next_of', return_value=''),
                mock.patch.object(actions, 'catch_up', side_effect=lambda _side: asked.append('remote') or 'behind'),
            ):
                answer = actions.ACTS[state](self.side, {'text': text, 'data': data})
                self.assertLessEqual(given.items(), {**answer['data'], 'result': answer['result']}.items())
                self.assertIn('remote', asked)
                self.assertNotIn('index steps-left', asked[: asked.index('remote')])


class Resume(Workspace):
    """A request in progress."""

    def test_the_person_is_asked_only_with_something_to_decide(self):
        """Another session on it now, or their own words; an old flow, one left or one that ended are nobody."""
        now = datetime.datetime.now(datetime.timezone.utc)
        for other, data, verdict in cases('the_person_is_asked_only_with_something_to_decide'):
            at = (now - datetime.timedelta(hours=other.pop('hours'))).strftime('%Y-%m-%dT%H:%M:%SZ')
            one = {'session': 's2', 'state': 'implement', 'data': {'name': 'x'}, 'history': [{'at': at}], **other}
            Store(self.side.data).write({**self.run_of, 'id': 'def456', **one})
            run = {**self.run_of, 'data': {'name': 'x', 'repos': ['billing-api'], **data}}
            with self.subTest(other=other, data=data), mock.patch.object(request_actions, 'find_work') as work:
                work.return_value = ('', [])
                found = request_actions.find_progress(self.side, run)
                self.assertEqual(found['result'], verdict)
        states = flow.load(FLOW)['states']
        self.assertEqual(states['find-progress']['results'], {'found': 'resume', 'ask': 'show-progress'})

    def test_no_step_before_the_end_of_the_work_calls_the_person_by_its_limit(self):
        """In a request, a limit leads to the session, and the limit of that one goes on."""
        states = flow.load(FLOW)['states']
        over = {name: state['over'] for name, state in states.items() if 'over' in state and state['who'] != 'person'}
        self.assertEqual(set(over.values()), {'stuck', 'leave-unproven'})
        self.assertEqual(over['stuck'], 'leave-unproven')
        self.assertEqual(states['leave-unproven']['results'], {'left': 'list-tests'})


class Correction(Workspace):
    """Where a correction goes on."""

    def test_only_a_test_that_failed_runs_alone(self):
        """A blocker of the review has none: the list comes next, and nothing breaks with no failure on record."""
        self.assertEqual(request_actions.find_failed(self.side, {'data': {}})['result'], 'none')
        with open(os.path.join(self.listed({'a': ['a.py'], 'b': ['gone.py']}), 'a.py'), 'w', encoding='utf-8'):
            pass
        for failures, verdict in ((['a'], 'some'), (['a', 'b'], 'none'), (['renamed'], 'none')):
            run = {'data': {'clones': [self.clone], 'failures': failures}}
            with self.subTest(failures=failures):
                self.assertEqual(request_actions.find_failed(self.side, run)['result'], verdict)
        run = {'state': 'test-failed', 'data': {'clones': []}}
        self.assertEqual(request_actions.tests_recorded(self.side, run), '')


class WrongLine(Workspace):
    """A saved line that says how the project runs, and is what is wrong."""

    def setUp(self):
        """Three lines of the project and one the work learned, all alike, and the list they made."""
        super().setUp()
        path = tests_of.learned(self.side, self.clone)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as file:
            json.dump({'billing-api': {'runners': {'api': 'N web npx jest {inside}'}}}, file)
        self.saved = self.side.path(self.side.config['testsConfig'])
        os.makedirs(os.path.dirname(self.saved), exist_ok=True)
        part = {'tools': {'node': 'N {root}'}, 'runners': {'web/': 'x {inside}', '.': 'z {path}'}}
        with open(self.saved, 'w', encoding='utf-8') as file:
            json.dump({'billing-api': part}, file)
        steps = {f'N web npm {name}': {'tool': 'node'} for name in ('ci', 'run lint', 'run build')}
        files = {
            'x src/a.ts': 'web/src/a.ts',
            'N web npx jest src/a.ts': 'api/src/a.ts',
            'z lib/a.ts': 'lib/a.ts',
            'python3 test_a.py': 'test_a.py',
        }
        whole = {'go test ./svc': {'path': 'svc', 'files': ['svc/a_test.go', 'svc/b_test.go']}}
        self.listed({**steps, **whole, **{test: {'path': path} for test, path in files.items()}})

    def test_it_is_found_from_the_tests_that_failed(self):
        """Of a tool and of a folder, and the file of a test whose command the flows guessed; with a test that is not
        in the list, it is the code."""
        for failures, names, lines, guessed in cases('it_is_found_from_the_tests_that_failed'):
            run = {'data': {'clones': [self.clone], 'failures': failures}}
            for actions in (request_actions, merge_actions):
                with self.subTest(failures=failures):
                    self.assertEqual(bool(actions.PROOFS['runner-failed'](self.side, run)), not names)
                    found = actions.ACTS['find-wrong-line'](self.side, run)['data']
                    self.assertEqual(
                        (found['no_runner'], found['wrong_line'], found['guessed']), (names, lines, guessed)
                    )

    def test_the_new_line_takes_its_place(self):
        """The folder written another way is the same one, and what the project says is as it was."""
        with open(self.saved, encoding='utf-8') as file:
            before = file.read()
        data = {'clones': [self.clone], 'runner': 'tool:node => M {root}\nweb/ => y {inside}'}
        request_actions.save_runner(self.side, {'data': data})
        with open(tests_of.learned(self.side, self.clone), encoding='utf-8') as file:
            part = json.load(file)['billing-api']
        self.assertEqual((part['tools'], part['runners']['web/']), ({'node': 'M {root}'}, 'y {inside}'))
        with open(self.saved, encoding='utf-8') as file:
            self.assertEqual(file.read(), before)
        self.listed({'y src/a.ts': {'path': 'web/src/a.ts'}})
        self.assertEqual(tests_of.lines_that_failed(self.side, [self.clone], ['y src/a.ts'])[1], ['web/ => y {inside}'])

    def test_it_leads_only_to_another_line(self):
        """In both flows, and after some to the session, or to the person at a merge."""
        for name in ('request', 'merge'):
            states = flow.load(os.path.join(HERE, '..', 'flows', f'{name}.json'))['states']
            self.assertEqual(states['fix']['results']['runner-wrong'], 'find-wrong-line')
            self.assertEqual(states['find-wrong-line']['results'], {'found': 'find-runner'})
            self.assertEqual(
                (states['find-wrong-line']['over'], states['find-wrong-line']['maxVisits']),
                ('stuck' if name == 'request' else 'ask-person', 2),
            )
            self.assertEqual(states['save-runner']['results'], {'saved': 'list-tests'})
            again = 'commit' if name == 'request' else 'find-work'
            self.assertLessEqual({'fix', 'find-wrong-line'}, set(states[again]['resets']))

    def test_a_line_gives_a_failed_test_another_command(self):
        """One of them at least, whoever gives the line: the others may have failed for the code."""
        for failures, lines, why in cases('a_line_gives_a_failed_test_another_command'):
            run = {'data': {'clones': [self.clone], 'failures': failures, 'runner': lines}}
            proofs = ('runner-valid', 'runner-answered')
            for actions, name in itertools.product((request_actions, merge_actions), proofs):
                with self.subTest(failures=failures, lines=lines, proof=name):
                    said = actions.PROOFS[name](self.side, run)
                    self.assertEqual(bool(said), bool(why), said)
                    self.assertIn(why, said)

    def test_the_person_may_give_the_command(self):
        """At ask-person, of a test that failed or waits for its line: it is kept, and the tests run again."""
        for name in ('request', 'merge'):
            state = flow.load(os.path.join(HERE, '..', 'flows', f'{name}.json'))['states']['ask-person']
            with self.subTest(flow=name):
                self.assertLessEqual({'answered': '@back', 'runner': 'save-runner'}.items(), state['results'].items())
                self.assertEqual(state['needs'], {'runner': ['runner']})
                self.assertEqual(state['proof'], {'runner': 'runner-answered'})
        data = {'clones': [self.clone], 'runner': '. => N run {path}', 'failures': []}
        for waiting, why in ((['test_b.gd'], ''), ([], 'no test failed')):
            said = request_actions.runner_answered(self.side, {'data': {**data, 'no_runner': waiting}})
            self.assertEqual(bool(said), bool(why), said)
            self.assertIn(why, said)

    def test_the_third_wrong_line_goes_elsewhere(self):
        """The count starts again at the commit of a request, and with each work of a merge."""
        machine = Machine(Store(self.side.data))
        for name, again, over in (('request', 'commit', 'stuck'), ('merge', 'find-work', 'ask-person')):
            path = os.path.join(HERE, '..', 'flows', f'{name}.json')
            whole, run = flow.load(path), {**self.run_of, 'flow': path, 'visits': {}, 'history': [], 'step': 0}
            seen = []
            for state in ('find-wrong-line', 'find-wrong-line', again, *['find-wrong-line'] * 3):
                machine._enter(whole, run, state)
                seen.append(run['state'])
                if state == again:
                    machine._leave(whole, run, next(iter(whole['states'][again]['results'])), {})
            with self.subTest(flow=name):
                self.assertEqual(seen, ['find-wrong-line'] * 2 + [again] + ['find-wrong-line'] * 2 + [over])
                self.assertEqual(run['limited'], 'find-wrong-line')


class Barred(Workspace):
    """A test a protection kept from running."""

    def test_what_waits_for_it_did_not_have_to_pass(self):
        """However many are between them; one that waits for none still has to. Without it, they leave the list too."""
        self.listed({'install': [], 'build': {'after': ['install']}, 'unit': {'after': ['build']}, 'lint': []})
        run = {'state': 'test', 'data': {'clones': [self.clone], 'tests': ['install', 'build', 'unit', 'lint']}}
        run['data'].update(barred='install', refusal='git: refused')
        with (
            mock.patch.object(request_actions, 'not_barred', return_value=''),
            mock.patch.object(request_actions, 'not_passed', return_value='') as asked,
        ):
            self.assertEqual(request_actions.tests_barred(self.side, run), '')
        self.assertEqual(asked.call_args.args[2], ['lint'])
        left = request_actions.leave_barred(self.side, run)['data']['unproven']
        self.assertEqual(sorted(left), ['build', 'install', 'unit'])

    def test_what_ran_and_failed_does_not_only_wait(self):
        """Until its content changes; an error that survived and has its answer is no failure."""
        self.listed({'install': {}, 'unit': {'after': ['install'], 'paths': ['a.py']}})
        path, ledger = os.path.join(self.clone, 'a.py'), Ledger(self.side.data)
        data = {'clones': [self.clone], 'tests': ['install', 'unit'], 'failures': ['unit'], 'barred': 'install'}
        data['refusal'] = 'git: refused'
        for survived, answers, changed, refused in cases('what_ran_and_failed_does_not_only_wait'):
            with open(path, 'w', encoding='utf-8') as file:
                file.write('1')
            content = {'a.py': content_of(self.clone, 'a.py')}
            ledger.add({'test': 'unit', 'passed': False, 'seconds': 1, 'content': content, 'survived': survived})
            ledger.answer(dict.fromkeys(answers, {}))
            if changed:
                with open(path, 'w', encoding='utf-8') as file:
                    file.write('2')
            for state in ('test', 'fix'):
                with (
                    self.subTest(survived=survived, changed=changed, state=state),
                    mock.patch.object(request_actions, 'not_barred', return_value=''),
                    mock.patch.object(request_actions, 'not_passed', return_value=''),
                ):
                    said = request_actions.tests_barred(self.side, {'state': state, 'data': data})
                    self.assertEqual('did not pass, so it does not only wait: unit' in said, refused)

    def test_who_waits_is_shown(self):
        """Whichever step said a test is barred, in both flows."""
        self.listed({'install': {}, 'unit': {'after': ['install']}})
        run = {'data': {'clones': [self.clone], 'barred': 'install'}}
        for name, actions in (('request', request_actions), ('merge', merge_actions)):
            self.assertEqual(actions.ACTS['find-waiting'](self.side, run)['data'], {'waiting': ['unit']})
            states = flow.load(os.path.join(HERE, '..', 'flows', f'{name}.json'))['states']
            to = {state['results']['barred'] for state in states.values() if 'barred' in state.get('results', {})}
            asked = 'leave-barred' if name == 'request' else 'ask-barred'
            self.assertEqual((to, states['find-waiting']['results']), ({'find-waiting'}, {'found': asked}))

    def test_the_others_pass_and_its_line_was_printed(self):
        """A test out of the step is none."""
        run = {**self.run_of, 'state': 'test'}
        for barred, others, why in cases('the_others_pass_and_its_line_was_printed'):
            run['data'] = {'clones': ['x'], 'tests': ['a', 'b'], 'barred': barred, 'refusal': 'git: refused'}
            with (
                self.subTest(barred=barred, others=others),
                mock.patch.object(request_actions, 'not_barred', return_value=''),
                mock.patch.object(request_actions, 'not_passed', return_value=others) as asked,
            ):
                said = request_actions.tests_barred(self.side, run)
                self.assertEqual(bool(said), bool(why))
                self.assertIn(why, said)
                if barred == 'a':
                    self.assertEqual(asked.call_args.args[2], ['b'])

    def test_the_person_runs_it_by_the_command_that_records(self):
        """Only the barred one; then the list is made again, and the pass is out of it."""
        path = os.path.join(HERE, '..', 'flows', 'merge.json')
        data = {'clones': ['x'], 'tests': ['a', 'b'], 'barred': 'a'}
        self.at('ask-barred', flow=path, data=data, token='abc123-1', locked=True)
        machine = Machine(Store(self.side.data))
        self.assertTrue(machine.check('abc123-1', 'run-test', 'a'))
        for _ in range(3):
            self.assertRaises(Refused, machine.check, 'abc123-1', 'run-test', 'b')
        self.assertEqual(flow.load(path)['states']['ask-barred']['results']['run-again'], 'list-tests')

    def test_the_person_says_yes_and_the_flow_runs_it(self):
        """Only a barred test, added to the ones allowed before; then the list is made again."""
        run = {**self.run_of, 'data': {'barred': ['a', 'c'], 'allow': 'a', 'allowed': ['z']}}
        self.assertEqual(merge_actions.PROOFS['allowed-barred'](self.side, run), '')
        self.assertEqual(merge_actions.ACTS['keep-allowed'](self.side, run)['data'], {'allowed': ['a', 'z']})
        run['data']['allow'] = ['a', 'b']
        self.assertIn('not a barred test of this step: b', merge_actions.PROOFS['allowed-barred'](self.side, run))
        states = flow.load(os.path.join(HERE, '..', 'flows', 'merge.json'))['states']
        self.assertEqual(states['ask-barred']['results']['allowed'], 'keep-allowed')
        self.assertEqual(states['keep-allowed']['results'], {'kept': 'list-tests'})
        self.assertIn('/question', states['ask-barred']['do'])

    def test_only_an_allowed_test_runs_with_no_judge(self):
        """The execution record alone runs it; every other test goes through the command that judges it."""
        command = program()
        for name, word in (('a', 'run-record.py'), ('b', 'aiwp-cmds.sh')):
            self.at('test', data={**self.run_of['data'], 'tests': ['a', 'b'], 'allowed': ['a']})
            with self.subTest(name=name), mock.patch.object(command, 'go') as go, mock.patch.object(os, 'chdir'):
                command.run_test(self.side, ['abc123', name])
                line = go.call_args.args
                self.assertIn(word, line[line.index('--through') + 1])
        kinds = ('passed', 'failed', 'barred', 'survived', 'waiting', 'suites', 'not-mutated')
        with mock.patch.object(tests_of.subprocess, 'run') as done:
            done.return_value.returncode = 0
            done.return_value.stdout = json.dumps({name: [] for name in kinds})
            tests_of.prove(self.side, ['/w/x'], ['a', 'b'], lambda _clone: 'judged', ['a'], lambda _clone: 'recorded')
            line = done.call_args.args[0]
        self.assertEqual(line[line.index('--through') :][:6],
                         ['--through', 'judged', '--allowed', 'a', '--through-allowed', 'recorded'])  # fmt: skip

    def test_the_errors_that_waited_for_it_still_run(self):
        """Going on without a barred test leaves out what waits for it, but the errors put in the code: they wait for it
        no more, and the next list makes them again without it."""
        self.listed({'unit': {}, 'errors': {'step': 'mutation', 'after': ['unit']}, 'other': {'after': ['unit']}})
        run = {**self.run_of, 'data': {'clones': [self.clone], 'barred': 'unit'}}
        self.assertEqual(request_actions.ACTS['find-waiting'](self.side, run)['data'], {'waiting': ['errors', 'other']})
        self.assertEqual(request_actions.leave_barred(self.side, run)['data']['unproven'], ['other', 'unit'])

    def test_each_kind_of_what_is_left_with_no_proof(self):
        """By the step that was over its limit, with a note for the board; the merge lists it again."""
        listed = {'build': {}, 'unit': {'after': ['build']}, 'errors': {'step': 'mutation'}}
        self.listed(listed)
        for limited, data, names in cases('each_kind_of_what_is_left_with_no_proof'):
            last = {'state': 'stuck', 'result': 'go-on'}
            run = {**self.run_of, 'limited': limited, 'history': [last], 'data': {'clones': [self.clone], **data}}
            with self.subTest(limited=limited, data=data):
                left = request_actions.leave_unproven(self.side, run)
                self.assertEqual(left['data']['unproven'], names)
                self.assertEqual(len(left['outside']), 1)
                self.assertTrue(all(name in left['outside'][0] for name in {*names} - {*data.get('unproven', [])}))
        run.update(history=[{'state': 'fix', 'result': 'leave'}], limited='survivors')
        run['data'].update(failures='build', why='the service is down')
        left = request_actions.leave_unproven(self.side, run)
        self.assertEqual(left['outside'], ['not proven, for the merge: build, unit: the service is down'])

    def test_a_line_left_with_no_proof_stops_no_list(self):
        """The line of a check, or a file with no test, as it was said."""
        plan = cases('the_time_of_the_errors_is_said_apart')[0][0]
        for name, verdict in (('checks', 'failed'), ('not_tested', 'not-tested')):
            one = {**plan, name: ['a.md: dead link']}
            self.assertEqual(self.two_listed([one, plan])[0], verdict)
            self.assertNotEqual(self.two_listed([one, plan], without=['api: a.md: dead link'])[0], verdict)

    def test_what_the_person_goes_on_without_leaves_the_list(self):
        """And it is said among what did not run."""
        run = {**self.run_of, 'data': {'clones': ['x'], 'barred': 'a', 'unproven': ['z']}}
        left = request_actions.leave_barred(self.side, run)['data']['unproven']
        self.assertEqual(left, ['a', 'z'])
        run['data']['unproven'] = left
        with (
            mock.patch.object(request_actions, 'list_all', return_value=('none', {'tests': []})) as listed,
            mock.patch.object(request_actions, 'bases', return_value={}),
        ):
            self.assertEqual(request_actions.list_tests(self.side, run)['result'], 'none')
        self.assertEqual(listed.call_args.args[-1], ['a', 'z'])

    def test_a_step_done_by_hand_gives_the_actions_what_they_read(self):
        """One clone, as one --set gives it: the real list goes over the clone, not over the letters of its path."""
        for skill, state, answer, given, to in cases('a_step_done_by_hand_keeps_its_lists'):
            path = os.path.join(HERE, '..', 'flows', f'{skill}.json')
            self.at(state, flow=path, step=1, visits={}, history=[], refused={}, broken=2, data={})
            machine = Machine(Store(self.side.data))
            with (
                self.subTest(skill=skill, state=state),
                mock.patch.object(Machine, '_advance', lambda _s, _f, run: run),
            ):
                run = machine.done('abc123-0', answer, {**given, 'clones': self.clone})
                self.assertEqual(run['data']['clones'], [self.clone])
                self.assertEqual(run['state'], to or run['state'])
            if skill != 'request':
                continue
            empty = {name: [] for name in cases('the_parts_of_a_list')}
            plan = {**empty, 'seconds': 0, 'apart': {'tests': 0, 'seconds': 0, 'unknown': 0}}
            with (
                mock.patch.object(tests_of, 'plan_of', return_value=plan) as listed,
                mock.patch.object(request_actions, 'bases', return_value={self.clone: 'a1'}),
            ):
                self.assertEqual(request_actions.list_tests(self.side, run)['result'], 'none')
            self.assertEqual([one.args[2] for one in listed.call_args_list], [self.clone])

    def two_listed(self, plans, **more):
        """(verdict, data, the calls) of the list of two clones, each with its plan."""
        empty = {name: [] for name in cases('the_parts_of_a_list')}
        done = [mock.Mock(returncode=0, stdout=json.dumps({**empty, **plan})) for plan in plans]
        with (
            mock.patch.object(tests_of, 'call', side_effect=done) as call,
            mock.patch.object(tests_of, 'with_config', return_value=()),
        ):
            base = {'w/api': 'a1', 'w/web': 'b2'}
            verdict, data = tests_of.list_all(self.side, [*base], base, 'request', **more)
        return verdict, data, [one.args for one in call.call_args_list]

    def test_the_time_of_the_errors_is_said_apart(self):
        """Only the time of the tests makes the person be asked; that of the errors is said after it."""
        for plan, verdict, said in cases('the_time_of_the_errors_is_said_apart'):
            with self.subTest(said=said):
                found, data, _calls = self.two_listed([plan, plan])
                self.assertEqual((found, data['time']), (verdict, said))

    def test_each_clone_gets_its_own_tests_to_go_without(self):
        """By their own name, with no clone in front."""
        plan = cases('the_time_of_the_errors_is_said_apart')[0][0]
        _verdict, _data, calls = self.two_listed([plan, plan], asked=['web: npm test'], without=['api: bash a.sh'])
        self.assertEqual([args[-2:] for args in calls], [('--without', 'bash a.sh'), ('--asked', 'npm test')])


class Survivors(Workspace):
    """An error put in the code that no test failed with, in a step of a request."""

    def test_each_survivor_is_answered_before_the_commit_and_the_review(self):
        """The tests passed with an error in the code: its answer comes before the commit, so before the review, and a
        better test goes back to the list, where the errors are put again."""
        states = flow.load(FLOW)['states']
        self.assertEqual(states['test']['results']['survived'], 'survivors')
        self.assertEqual(states['test']['needs']['survived'], ['survivors'])
        self.assertEqual(states['survivors']['results']['answered'], 'save-answers')
        self.assertEqual(states['survivors']['proof'], {'answered': 'answers-given'})
        self.assertEqual(states['save-answers']['results'], {'saved': 'list-tests'})
        self.assertEqual(states['test']['results']['passed'], 'commit')
        self.assertEqual(states['commit']['results']['committed'], 'find-review')
        self.assertEqual(states['test-failed']['results']['survived'], 'survivors')
        self.assertIn('survivors', states['commit']['resets'])
        self.assertIn('explained', states['review']['do'])
        self.assertIn('save-answers', request_actions.ACTS)

    def test_an_answer_is_given_for_each_one_and_its_why_is_kept(self):
        """In a request the better test waits for the list, with nothing to commit yet; each why is kept for the
        review, as at the merge, and is never asked again."""
        survivors = ['1a a.ts:3: x became y', '2b a.ts:4: z became w']
        run = {**self.run_of, 'data': {'survivors': survivors, 'answers': ['1a => test', '2b => none: the same text']}}
        self.assertEqual(request_actions.PROOFS['answers-given'](self.side, run), '')
        kept = request_actions.ACTS['save-answers'](self.side, run)['data']
        self.assertEqual(kept, {'explained': ['a.ts:4: z became w: the same text']})
        self.assertEqual(merge_actions.ACTS['save-answers'], request_actions.ACTS['save-answers'])
        run['data']['answers'] = ['1a => test']
        self.assertIn('2b', request_actions.PROOFS['answers-given'](self.side, run))

    def test_the_merge_judges_the_answers_no_step_reviewed(self):
        """With no step, no review saw the whys a request gave: the review of the merge gets them, once."""
        data = {
            'shas': {self.clone: 'a1'},
            'name': 'x',
            'explained': ['a.ts:4: w: now'],
            'clones': [self.clone],
        }
        run, before = {'data': data, 'skill': 'merge'}, ['b.ts:2: z: then', 'a.ts:4: w: now']
        for steps, want in (
            (['step1'], ['a.ts:4: w: now', 'b.ts:2: z: then']),
            (['step1', 'step2'], ['a.ts:4: w: now']),
        ):
            with (
                self.subTest(steps=steps),
                mock.patch.object(self.side, 'must', return_value='a1..b2'),
                mock.patch.object(self.side, 'steps', return_value=steps),
                mock.patch.object(merge_actions, 'target', return_value='origin/developer'),
                mock.patch.object(tests_of, 'plan_of', return_value={'explained': before}),
            ):
                found = merge_actions.find_range(self.side, run)
                self.assertEqual(found['data']['explained'], want)


class Names(Workspace):
    """The cases of a suite."""

    def test_they_may_come_inside_the_quotes(self):
        """The step authorizes the test, whatever follows it; another test stays another."""
        self.at('test', data={**self.run_of['data'], 'tests': ['bash a/test-a.sh', 'bash a/test-b.sh']})
        for given, found in cases('they_may_come_inside_the_quotes'):
            self.assertEqual(program().listed(self.side, 'abc123-0', given), found)
        with self.assertRaisesRegex(SideError, 'names no flow'):
            program().listed(self.side, 'ffffff-0', 'bash a/test-a.sh x')


class Group(Workspace):
    """The next request."""

    def test_only_of_the_group_of_the_project(self):
        """The projects of the group count as one for the index; a project in none is alone."""
        os.makedirs(os.path.join(self.root, 'custom'))
        with open(os.path.join(self.root, 'custom', 'project-groups.json'), 'w', encoding='utf-8') as file:
            json.dump({'billing': ['billing-api', 'billing-web']}, file)
        answer = mock.Mock(returncode=0, stdout='[{"group": "billing", "items": []}]')
        with mock.patch.object(self.side, 'run', return_value=answer) as run:
            self.assertEqual(
                next_request.of(self.side, 'billing-web'), 'no request ready in billing (billing-api, billing-web)'
            )
            self.assertEqual(run.call_args.args[-3:], ('billing', '--all', '--json'))
            self.assertIn('billing-api=billing', run.call_args.args)
            next_request.of(self.side, 'store')
            self.assertEqual(run.call_args.args[-3:], ('store', '--all', '--json'))
            self.assertNotIn('--group-alias', run.call_args.args)

    def test_the_next_of_the_application_first(self):
        """The same application, else the first of its group, said with its project."""
        os.makedirs(os.path.join(self.root, 'custom'))
        with open(os.path.join(self.root, 'custom', 'project-groups.json'), 'w', encoding='utf-8') as file:
            json.dump({'billing': ['billing-api', 'billing-web']}, file)
        for case in cases('the_next_of_the_application_first'):
            answer = mock.Mock(returncode=0, stdout=json.dumps([{'group': 'billing', 'items': case['items']}]))
            with self.subTest(says=case['says']), mock.patch.object(self.side, 'run', return_value=answer):
                self.assertEqual(next_request.of(self.side, 'billing-web'), case['says'])

    def test_a_test_of_one_of_several_clones(self):
        """The name of the clone goes in front only when there is more than one."""
        self.assertEqual(label(['/w/a'], '/w/a', 'pytest x'), 'pytest x')
        two = ['/w/a', '/w/b']
        self.assertEqual(unlabel(two, label(two, '/w/b', 'pytest x')), ('/w/b', 'pytest x'))
        with self.assertRaises(SideError):
            unlabel(two, 'c: pytest x')


class Ending(Workspace):
    """What a flow ends with."""

    def test_a_line_with_nothing_is_left_out(self):
        """The summary comes first, and a line the program has nothing for does not appear."""
        for case in cases('a_line_with_nothing_is_left_out'):
            with self.subTest(case=case['with']):
                board = ending.board(case.get('board', 'request'), case['values'], 'the telemetry')
                self.assertLess(board.index('SUMMARY'), board.index('Commits:'))
                self.assertTrue(all(one in board for one in case['with']), board)
                self.assertFalse(any(one in board for one in case['without']), board)
                self.assertNotRegex(board, r'\{\w+\}')

    def test_a_test_asked_for_that_no_flow_proved_is_of_the_merge(self):
        """No changed file leads to it: the list of the merge and what the gate checks have it, by the last flow."""
        steps, commands = ('abc123', 'def456'), ('npm run test:e2e', 'npm run e2e')  # a pattern knows only the first
        for asked, case in itertools.product(commands, cases('the_tests_asked_for_that_a_merge_lists')):
            data = {'work': 'w', 'clones': [self.clone], 'asked_tests': [asked, 'test/gone.test.ts']}
            for name, started, (state, notes) in zip(steps, '12', case['flows'], strict=False):
                self.at(state, id=name, started=started, data=data, outside=notes)
            self.at('end', id='aaa111', started='3', data={**data, 'work': 'z'}, outside=['of another work'])
            run = {'skill': 'merge', 'data': {'work': 'w', 'clones': [self.clone]}}
            with (
                self.subTest(why=case['why'], asked=asked),
                mock.patch.object(merge_actions, 'list_all', return_value=('none', {'tests': []})) as listed,
                mock.patch.object(merge_actions, 'bases', return_value={}),
                mock.patch.object(merge_actions, 'changed', return_value=['a.py']),
                mock.patch.object(merge_actions, 'target', return_value='origin/developer'),
                mock.patch.object(merge_actions, 'with_config', return_value=[]),
            ):
                merge_actions.list_tests(self.side, run)
                self.assertEqual(listed.call_args.args[-1], [asked] if case['open'] else [])
                gate = merge_actions.test_option(self.side, run, self.clone)[1]
                self.assertEqual(f"--asked '{asked}'" in gate, case['open'], gate)
                self.assertNotIn('gone.test.ts', gate)
            for name in steps:
                with contextlib.suppress(FileNotFoundError):
                    os.remove(os.path.join(self.side.data, 'runs', f'{name}.json'))

    def test_a_name_with_no_clone_holds_no_merge(self):
        """Kept by a step done by hand: it is of each clone where it can run, and nothing breaks."""
        clones = [self.clone, os.path.join(self.root, '.work/clones/w/web')]
        os.makedirs(clones[1])
        with open(os.path.join(clones[1], 'a.test.ts'), 'w', encoding='utf-8') as file:
            file.write('test 1\n')
        kept = ['npm test', 'a.test.ts', 'web: npm run e2e']
        self.at('end', data={'work': 'w', 'clones': clones, 'asked_tests': kept}, outside=['x'])
        found = merge_actions.asked_open(self.side, {'data': {'work': 'w', 'clones': clones}})
        self.assertEqual(found, ['billing-api: npm test', 'web: npm test', 'web: a.test.ts', 'web: npm run e2e'])

    def test_what_was_done_outside_reaches_both_boards(self):
        """The one of the work, from its own flow; the one of the merge, and its record, from every flow of the work."""
        data = {**self.run_of['data'], 'work': 'w', 'branch': 'feat/x', 'name': 'x', 'clones': []}
        self.at('end', data=data, outside=['commit: a test: pytest'])
        self.at('end', id='def456', data=data, outside=['not proven, for the merge: y', 'commit: a test: pytest'])
        self.at('end', id='aaa111', data={**data, 'work': 'z'}, outside=['of another work'])
        self.at('end', id='bbb222', data=data, skill='merge', outside=['of a merge'])
        notes = ending.outside_of(self.side, ['w'])
        self.assertEqual(sorted(notes), ['commit: a test: pytest', 'not proven, for the merge: y'])
        merged = {'entered': ['w'], 'delivered': 'x', 'commits': 'c', 'next': 'n', 'footers': []}
        with (
            mock.patch.multiple(ending, renamed=mock.DEFAULT, prompts_kept=mock.DEFAULT, of_work=mock.DEFAULT) as ends,
            mock.patch.object(Side, 'item', return_value={'item': {'path': 'x.md'}}),
            mock.patch.object(request_actions, 'next_of', return_value='n'),
            mock.patch.object(request_actions, 'made', return_value=[]),
            mock.patch.object(request_actions, 'has_life', return_value=False),
            mock.patch.object(request_actions, 'delivered_all'),
        ):
            ends['renamed'].return_value, ends['of_work'].return_value = {}, 'the telemetry'
            run = Store(self.side.data).read('abc123')
            board = request_actions.ending_of(self.side, run)['data']['board']
            self.assertIn('Outside:    commit: a test: pytest', board)
            self.assertEqual(request_actions.find_record(self.side, run)['data']['outside'], run['outside'])
            board = merge_actions.ending_of(self.side, {**run, 'data': merged})['data']['board']
            self.assertIn(f'Outside:    {"; ".join(notes)}', board)
            self.assertEqual(merge_actions.find_record(self.side, {'data': data})['data']['outside'], notes)

    def test_each_record_asks_for_what_was_done_outside(self):
        """The step that writes what was done names it, in both flows."""
        for name, state in cases('each_record_asks_for_what_was_done_outside'):
            with self.subTest(flow=name, state=state):
                states = flow.load(os.path.join(HERE, '..', 'flows', f'{name}.json'))['states']
                self.assertIn('each line of outside', states[state]['do'])

    def test_the_other_works_of_the_session(self):
        """Only the ones of this session that made something, never this one."""
        self.at('implement', data={'made': ['feat: a']})
        self.at('end', id='def456', text='the  total', data={'made': ['feat: b', 'fix: c']})
        self.at('end', id='aaa111', session='s2', text='other', data={'made': ['feat: d']})
        self.at('end', id='bbb222', text='a question', data={})
        run = {**self.run_of, 'text': ''}
        self.assertEqual(ending.earlier(self.side, run), ['/request the total: feat: b; fix: c'])

    def test_a_name_another_session_holds(self):
        """Recorded, held or none; the suffix only once the person chose it."""
        for code, printed, key in cases('a_name_another_session_holds'):
            run = {'history': [{'result': 'suffix'}]}
            answer = mock.Mock(returncode=code, stdout=printed)
            with self.subTest(code=code), mock.patch.object(self.side, 'run', return_value=answer) as call:
                self.assertEqual(list(ending.renamed(self.side, run, 'done')), [key] if key else [])
                self.assertEqual(call.call_args.args[-1], '--suffix')

    def test_a_repository_with_the_folder_in_front(self):
        """The folder of the projects in front of a name, as a session may write it, is the same repository."""
        os.makedirs(os.path.join(self.root, 'projects', 'billing-api', '.git'))
        self.assertEqual(self.side.repositories(['billing-api', 'projects/billing-api/', 'store']), ['store'])
        with mock.patch.object(self.side, 'ask', return_value=mock.Mock(returncode=1, stdout='', stderr='')) as ask:
            self.side.open('feat/x', ['projects/billing-api', 'custom'])
        self.assertEqual(ask.call_args.args, ('open', 'feat/x', 'billing-api', 'custom'))

    def test_a_plan_not_merged_yet(self):
        """Only one of a clone of the custom layer; the request enters with it."""
        for path, name in cases('a_plan_not_merged_yet'):
            with self.subTest(path=path):
                self.assertEqual(new_request_actions.plan_of(self.side, path)[1], name)

    def test_a_branch_the_merge_never_takes(self):
        """The fix of a version belongs to the person's own command."""
        for branch, never in cases('a_branch_the_merge_never_takes'):
            with self.subTest(branch=branch):
                self.assertEqual(bool(any_of(section('merge')['notItsBranches']).match(branch)), never)

    def test_what_no_mutation_reached_is_reviewed(self):
        """With nothing left to review, the code no error was put in still is."""
        data = {'shas': {self.clone: 'a1'}, 'not_mutated': ['a.cs'], 'broken': ['b.ts'], 'name': 'x'}
        with mock.patch.object(self.side, 'must', return_value='nothing to review'):
            with (
                mock.patch.object(self.side, 'steps', return_value=['step1', 'step2']),
                mock.patch.object(merge_actions, 'target', return_value='origin/developer'),
            ):
                found = merge_actions.find_range(self.side, {'data': data})
                none = merge_actions.find_range(self.side, {'data': {**data, 'not_mutated': [], 'broken': []}})
        self.assertEqual((found['result'], found['data']['unseen']), ('unseen', ['a.cs', 'b.ts']))
        self.assertEqual(none['result'], 'nothing')

    def test_a_blocker_of_the_qa_never_goes_past(self):
        """The tests are protected only with an answer that holds none."""
        for answer, good in cases('a_blocker_of_the_qa_never_goes_past'):
            with self.subTest(answer=answer):
                self.assertEqual(merge_actions.qa_found_none(self.side, {'data': {'qa': answer}}) == '', good)


class Instructions(Workspace):
    """What the person writes after the name of a request: instructions that complement it, or else a free text."""

    ITEMS = {'acme-identity': 'doing', 'acme-new': 'to-do', 'acme-old': 'dev'}

    def item(self, kind, name):
        """An entry of the index for the names of ITEMS."""
        status = self.ITEMS.get(name)
        return {'item': {'status': status, 'path': f'r/{status}/{name}.md'}} if status else None

    def test_a_name_with_instructions(self):
        """A name of the index with words after it is that request, the words its instructions; else a text."""
        for text, verdict, name, instructions in cases('a_name_with_instructions'):
            with self.subTest(text=text), mock.patch.object(self.side, 'item', side_effect=self.item):
                found = request_actions.identify(self.side, {'text': text})
                self.assertEqual(found['result'], verdict)
                if name:
                    self.assertEqual(found['data']['name'], name)
                self.assertEqual(found['data'].get('instructions'), instructions)

    def test_the_step_and_the_branch_named(self):
        """The index and the remote decide what the instructions may name."""
        remote = {'feat/lorem-ipsum', 'feat/other', 'feat/lorem-ipsum-2'}
        works = [
            {'branch': 'feat/other', 'request': 'r/doing/acme-other.md', 'path': 'x'},
            {'branch': 'feat/mine', 'request': 'r/doing/acme-identity.md', 'path': 'y'},
        ]
        for why, step, statuses, current, branch, verdict, said in cases('the_step_and_the_branch_named'):
            steps = [{'id': f'step{n}', 'status': status} for n, status in enumerate(statuses, 1)]
            entry = {'item': {'steps': steps}, 'next': current}
            data = {'name': 'acme-identity', 'status': 'doing', 'repos': ['billing-api']}
            data.update({'wanted_step': step} if step else {}, **({'wanted_branch': branch} if branch else {}))
            mine = works if branch == 'feat/lorem-ipsum-2' else works[:1]
            with (
                self.subTest(why=why),
                mock.patch.object(self.side, 'item', return_value=entry),
                mock.patch.object(self.side, 'works', return_value=mine),
                mock.patch.object(request_actions, 'git', side_effect=lambda *a, **k: a[-1] in remote and a[-1]),
            ):
                found = request_actions.check_instructions(self.side, {'data': data, 'history': []})
            self.assertEqual(found['result'], verdict, why)
            self.assertIn(said, found['data'].get('why', ''), why)

    def test_instructions_against_a_rule(self):
        """A rule the instructions break goes to the person, once."""
        data = {'name': 'acme-identity', 'status': 'doing', 'repos': []}
        data['instructions'] = 'Faz push direto na developer.'
        found = request_actions.check_instructions(self.side, {'data': data, 'history': []})
        self.assertEqual(found['result'], 'contradictions')
        answered = [{'state': 'ask-instruction-rules', 'result': 'on-purpose'}]
        found = request_actions.check_instructions(self.side, {'data': data, 'history': answered})
        self.assertEqual(found['result'], 'doing')

    def test_a_step_or_a_branch_only_with_the_words_that_name_it(self):
        """What the session read from the instructions is proven by the person's words."""
        given = {'instructions': 'vamos para o segundo passo, na branch feat/lorem-ipsum'}
        for more, ok in (
            ({}, True),
            ({'wanted_step': 'step2', 'step_quote': 'segundo passo'}, True),
            ({'wanted_step': 'step2'}, False),
            ({'wanted_branch': 'feat/x', 'branch_quote': 'branch feat/x'}, False),
            ({'wanted_branch': 'feat/lorem-ipsum', 'branch_quote': 'na branch feat/lorem-ipsum'}, True),
            ({'start_over': 'vamos para o segundo passo'}, True),
            ({'start_over': 'começa do zero'}, False),
        ):
            run = {'data': {**given, **more}}
            with (
                self.subTest(more=more),
                mock.patch('sys.stdin', io.StringIO(json.dumps(run))),
                mock.patch('sys.stdout', new_callable=io.StringIO) as out,
            ):
                program().actions(self.side, ['request', 'proof', 'instructions-quoted'])
                self.assertIs(json.loads(out.getvalue())['ok'], ok)

    def test_a_proof_answers_why_or_nothing(self):
        """Every proof answers the reason, or nothing; any other answer is an error that names it, never a refusal."""
        flow_program = program()
        for answer, ok in (('', True), ('not quoted', False)):
            with (
                mock.patch.dict(request_actions.PROOFS, {'fake': lambda _side, _run, answer=answer: answer}),
                mock.patch('sys.stdin', io.StringIO('{}')),
                mock.patch('sys.stdout', new_callable=io.StringIO) as out,
            ):
                flow_program.actions(self.side, ['request', 'proof', 'fake'])
                self.assertIs(json.loads(out.getvalue())['ok'], ok)
        with (
            mock.patch.dict(request_actions.PROOFS, {'fake': lambda _side, _run: {'ok': True}}),
            mock.patch('sys.stdin', io.StringIO('{}')),
            self.assertRaisesRegex(SideError, 'the proof fake answered'),
        ):
            flow_program.actions(self.side, ['request', 'proof', 'fake'])

    def test_a_branch_named(self):
        """A branch is on the remote of each repository, held by no other request, and where this one is open."""
        for why, repos, missing, works, verdict, said in cases('a_branch_named'):
            data = {'name': 'acme-identity', 'status': 'doing', 'repos': repos, 'wanted_branch': 'feat/lorem-ipsum'}
            open_works = [{'branch': branch, 'request': request, 'path': 'x'} for branch, request in works]

            def remote(folder, *line, check=True, missing=missing):
                """The branch, unless the repository is the one it is missing on."""
                return '' if missing and folder.endswith(missing) else line[-1]

            with (
                self.subTest(why=why),
                mock.patch.object(self.side, 'works', return_value=open_works),
                mock.patch.object(request_actions, 'git', side_effect=remote),
            ):
                found = request_actions.check_instructions(self.side, {'data': data, 'history': []})
            self.assertEqual(found['result'], verdict, why)
            self.assertIn(said, found['data'].get('why', ''), why)

    def test_the_way_of_the_status(self):
        """After the instructions, a request in to-do is checked for its start, one in doing found in progress."""
        for status, verdict in (('to-do', 'to-do'), ('doing', 'doing')):
            found = request_actions.route(self.side, {'data': {'status': status}})
            self.assertEqual(found['result'], verdict)
        states = flow.load(FLOW)['states']
        self.assertEqual(states['route']['results'], {'to-do': 'check-eligible', 'doing': 'find-progress'})
        self.assertEqual(states['ask-step']['results']['current'], 'route')

    def test_the_flow_reads_them_before_anything(self):
        """identify leads the instructions to the session, whose reading is proven by the person's words."""
        states = flow.load(FLOW)['states']
        self.assertEqual(states['identify']['results']['instructions'], 'read-instructions')
        self.assertEqual(states['read-instructions']['proof'], {'read': 'instructions-quoted'})
        self.assertEqual(states['read-instructions']['results'], {'read': 'check-instructions'})
        for state in ('check-instructions', 'route'):
            self.assertIn(state, request_actions.ACTS)

    def test_the_request_opens_on_the_branch_named(self):
        """The branch named, taken from the remote, where the request opens and where it is found in progress."""
        data = {'name': 'acme-identity', 'type': 'feat', 'repos': ['billing-api']}
        for branch, want, options in (
            ('feat/lorem-ipsum', 'feat/lorem-ipsum', ['--request', 'acme-identity', '--resume']),
            (None, 'feat/acme-identity', ['--request', 'acme-identity']),
        ):
            given = {**data, **({'wanted_branch': branch} if branch else {})}
            with self.subTest(branch=branch), mock.patch.object(self.side, 'open', return_value=('refused', {})) as op:
                request_actions.open_request(self.side, {'data': given, 'history': []})
                self.assertEqual(op.call_args.args[0], want)
                self.assertEqual(list(op.call_args.args[2:]), options)
            with mock.patch.object(self.side, 'works', return_value=[]):
                found = request_actions.find_progress(self.side, {'data': given})
            self.assertEqual(found['data']['branch'], want)


class Settle(Workspace):
    """A clone with a loose change, where a step of the program needs it committed."""

    def setUp(self):
        """The clone on its work branch, pushed, with the commit of the branch it goes into."""
        super().setUp()
        clean = {'GIT_CONFIG_GLOBAL': '/dev/null', 'GIT_CONFIG_NOSYSTEM': '1'}
        who = {f'GIT_{role}_{what}': 'acme' for role in ('AUTHOR', 'COMMITTER') for what in ('NAME', 'EMAIL')}
        self.enterContext(mock.patch.dict(os.environ, {**clean, **who}))
        os.makedirs(self.clone)
        self.git('init', '-q', '-b', 'feat/free-freight')
        self.commit('a.py', 'the freight')
        self.git('update-ref', 'refs/remotes/origin/developer', 'HEAD')
        self.data = {'work': 'w', 'clones': [self.clone], 'name': 'x', 'step': 'step2', 'repos': 'billing-api'}

    def git(self, *words):
        """A git command in the clone; what it prints."""
        line = ['git', '-C', self.clone, *words]
        return subprocess.run(line, capture_output=True, text=True, check=True).stdout.strip()

    def loose(self, name):
        """A file not committed."""
        with open(os.path.join(self.clone, name), 'w', encoding='utf-8') as file:
            file.write(name)

    def commit(self, name, title, pushed=True):
        """A file and its commit; the sha."""
        self.loose(name)
        self.git('add', '-A')
        self.git('commit', '-q', '-m', title)
        if pushed:
            self.git('update-ref', 'refs/remotes/origin/feat/free-freight', 'HEAD')
        return self.git('rev-parse', 'HEAD')

    def act(self, actions, state, code=0):
        """The answer of a step of the program whose command exits with a code; the calls of the command."""
        done = subprocess.CompletedProcess([], code, '', 'refused: the reason of the command')
        with (
            mock.patch.object(self.side, 'ask', return_value=done) as ask,
            mock.patch.object(self.side, 'base_of', return_value='developer'),
            mock.patch.object(request_actions, 'delivered_all'),
            mock.patch.object(request_actions, 'next_of', return_value=''),
            mock.patch.object(merge_actions, 'git', return_value=''),
        ):
            return actions.ACTS[state](self.side, {'data': self.data}), ask.call_args_list

    def test_what_is_loose_is_for_the_session(self):
        """Its files and the commits not pushed are named; the same refusal with nothing loose is an error, as it is."""
        for state, passed in (('start-step', 'started'), ('finish-step', 'recorded')):
            with self.subTest(state=state):
                with self.assertRaisesRegex(SideError, 'the reason of the command'):
                    self.act(request_actions, state, 1)
                self.loose('compose.yaml')
                answer = self.act(request_actions, state, 1)[0]
                self.assertEqual(answer['result'], 'unsettled')
                self.assertIn('?? compose.yaml', answer['data']['unsettled'])
                self.assertEqual(self.act(request_actions, state)[0]['result'], passed, 'the command decides')
                os.remove(os.path.join(self.clone, 'compose.yaml'))
        self.loose('compose.yaml')
        self.assertEqual(self.act(request_actions, 'start-step', 3)[0]['result'], 'conflict')
        sha = self.commit('compose.yaml', 'the network of the copy', pushed=False)
        found = self.act(request_actions, 'start-step', 1)[0]['data']['unsettled']
        self.assertEqual(found[1:], [f'not pushed: {self.git("rev-parse", "--short", sha)} the network of the copy'])
        self.git('update-ref', 'refs/remotes/origin/feat/free-freight', 'HEAD')
        self.git('switch', '-q', '--detach')
        found = self.act(request_actions, 'start-step', 1)[0]['data']['unsettled']
        self.assertEqual(found, [f'{self.clone}: HEAD is on no branch'])

    def test_the_merge_brings_nothing_over_it(self):
        """The command that merges never runs, since git would mix a file the merge does not touch."""
        self.assertEqual(self.act(merge_actions, 'bring-base')[0]['result'], 'updated')
        self.loose('compose.yaml')
        answer, calls = self.act(merge_actions, 'bring-base')
        self.assertEqual((answer['result'], calls), ('unsettled', []))
        self.assertIn('?? compose.yaml', answer['data']['unsettled'])

    def test_only_a_commit_or_a_write_settles_it(self):
        """In both flows; then the program tries again, and the person answers for what the session cannot judge."""
        for name, back in cases('only_a_commit_or_a_write_settles_it'):
            path = os.path.join(HERE, '..', 'flows', f'{name}.json')
            whole, machine = flow.load(path), Machine(Store(self.side.data))
            states = whole['states']
            with self.subTest(flow=name):
                self.assertEqual(states[back]['results']['unsettled'], 'settle-clone')
                self.assertEqual(states['settle-clone']['allows'], {'write-clone': None, 'commit': None})
                self.assertEqual(states['settle-clone']['results'], {'settled': back, 'need-person': 'ask-person'})
                self.assertEqual(states['settle-clone']['proof'], {'settled': 'clone-clean'})
                run = {**self.run_of, 'flow': path, 'visits': {}, 'history': [], 'step': 0, 'state': back}
                machine._enter(whole, run, 'settle-clone')
                for action in ('prove', 'run-test', 'step-start', 'publish'):
                    self.assertRaises(Refused, machine.check, run['token'], action)
                machine.check(run['token'], 'commit')
                machine._leave(whole, run, 'need-person', {})
                machine._leave(whole, run, 'answered', {})
                self.assertEqual(run['state'], 'settle-clone')
        self.assertEqual(flow.load(FLOW)['states']['finish-step']['results']['unsettled'], 'list-tests')
        for name, state, passed in cases('what_was_settled_is_not_told_again'):
            path = os.path.join(HERE, '..', 'flows', f'{name}.json')
            run = {**self.run_of, 'flow': path, 'visits': {}, 'history': [], 'step': 0, 'state': state}
            run['data'] = {**self.data, 'unsettled': ['?? compose.yaml']}
            Machine(Store(self.side.data))._leave(flow.load(path), run, passed, {})
            self.assertNotIn('unsettled', run['data'], state)
        self.loose('compose.yaml')
        for actions in (request_actions, merge_actions):
            self.assertIn(self.clone, actions.PROOFS['clone-clean'](self.side, {'data': self.data}))

    def test_what_settles_it_is_of_the_step(self):
        """Its tests are listed and it is told, though it comes before the base; what earlier steps did is not."""
        ended = self.commit('report.py', 'the currency')
        first = {'id': 'step1', 'sha': [{'name': 'billing-api', 'sha': ended}, {'name': 'other', 'sha': 'f' * 40}]}
        gone = {'id': 'step0', 'sha': [{'name': 'billing-api', 'sha': 'e' * 40}]}
        run = {'data': self.data}

        def of_step(base, done=''):
            """The base of the lists, and what is told of the step; done: the commit it ended at."""
            step = {'id': 'step2', 'base': [{'name': 'billing-api', 'sha': base}]}
            step['sha'] = [{'name': 'billing-api', 'sha': done}] if done else []
            with (
                mock.patch.object(self.side, 'steps', return_value=[gone, first, step]),
                mock.patch.object(self.side, 'base_of', return_value='developer'),
            ):
                return request_actions.bases(self.side, run)[self.clone], request_actions.made(self.side, run)

        self.assertEqual(of_step(ended), (ended, []))
        into = self.git('commit-tree', 'origin/developer^{tree}', '-p', 'origin/developer', '-m', 'of another work')
        self.git('update-ref', 'refs/remotes/origin/developer', into)
        self.git('merge', '-q', '--no-ff', '-m', 'Merge origin/developer', 'origin/developer')
        merged = self.git('rev-parse', 'HEAD')
        self.assertEqual(of_step(merged), (merged, []), 'the merge that starts a step is no change of it')
        base = self.commit('compose.yaml', 'the network of the copy')
        told = ['the network of the copy', 'the total']
        end = self.commit('total.py', 'the total')
        self.assertEqual(of_step(base), ('origin/developer', told))
        self.assertEqual(of_step(base, end), ('origin/developer', told), 'once the step is recorded as done')
        self.git('update-ref', 'refs/remotes/origin/developer', base)
        self.assertEqual(of_step(base), (base, told[1:]), 'of the branch it goes into')


class Pushed(unittest.TestCase):
    """A clone is pushed when origin/<its branch> holds HEAD, whether or not the branch has an upstream."""

    def setUp(self):
        """A clone on feat/x with one commit, no upstream and no origin/feat/x yet."""
        self.clone = tempfile.mkdtemp()
        self.env = {**os.environ, 'GIT_CONFIG_GLOBAL': '/dev/null', 'GIT_CONFIG_NOSYSTEM': '1'}
        self.git('init', '-q', '-b', 'feat/x')
        self.commit('a')

    def git(self, *words):
        """A git command in the clone, with the identity of the test; what it prints."""
        line = ['git', '-C', self.clone, '-c', 'user.name=acme', '-c', 'user.email=dev@example.com', *words]
        return subprocess.run(line, capture_output=True, text=True, check=True, env=self.env).stdout.strip()

    def commit(self, name):
        """A file and its commit; the sha."""
        with open(os.path.join(self.clone, name), 'w', encoding='utf-8') as file:
            file.write(name)
        self.git('add', name)
        self.git('commit', '-q', '-m', name)
        return self.git('rev-parse', 'HEAD')

    def pushed(self):
        """origin/feat/x at HEAD, as a push without -u leaves it."""
        self.git('update-ref', 'refs/remotes/origin/feat/x', 'HEAD')

    def why(self):
        """not_clean of the clone, with the environment of the test."""
        with mock.patch.dict(os.environ, self.env):
            return not_clean(self.clone)

    def test_pushed_with_no_upstream(self):
        self.pushed()
        self.assertEqual(self.why(), '')

    def test_pushed_with_an_upstream(self):
        self.pushed()
        self.git('config', 'remote.origin.url', os.path.join(self.clone, 'none.git'))
        self.git('config', 'remote.origin.fetch', '+refs/heads/*:refs/remotes/origin/*')
        self.git('config', 'branch.feat/x.remote', 'origin')
        self.git('config', 'branch.feat/x.merge', 'refs/heads/feat/x')
        self.assertEqual(self.git('rev-parse', '--abbrev-ref', '@{upstream}'), 'origin/feat/x')
        self.assertEqual(self.why(), '')

    def test_a_commit_not_pushed_is_named(self):
        self.pushed()
        sha = self.commit('b')
        self.assertEqual(self.why(), f'{self.clone}: there are commits not pushed: {sha[:12]}')

    def test_a_branch_never_pushed(self):
        self.assertEqual(self.why(), f'{self.clone}: the branch feat/x was never pushed')

    def test_the_section_of_a_step_is_read_on_the_remote_branch(self):
        os.makedirs(os.path.join(self.clone, 'requests'))
        with open(os.path.join(self.clone, 'requests', 'x.md'), 'w', encoding='utf-8') as file:
            file.write('# x\n\n## Stopped — step1 — 2026-12-30\n')
        self.git('add', 'requests/x.md')
        self.git('commit', '-q', '-m', 'x')
        self.pushed()
        side = mock.Mock(config={'custom': self.clone}, path=lambda *parts: os.path.join(self.clone, *parts))
        run = {'data': {'step': 'step1', 'request': 'requests/x.md'}}
        with mock.patch.dict(os.environ, self.env):
            self.assertEqual(request_actions.stop_written(side, run), '')
            self.assertIn('has no section', request_actions.stop_written(side, {'data': {**run['data'], 'step': 's2'}}))
            with open(os.path.join(self.clone, 'of-another-session.md'), 'w', encoding='utf-8') as file:
                file.write('open\n')
            self.assertEqual(request_actions.stop_written(side, run), '')
            self.commit('of-another-session-too')
            self.assertEqual(request_actions.stop_written(side, run), '')
            with open(os.path.join(self.clone, 'requests', 'x.md'), 'a', encoding='utf-8') as file:
                file.write('more\n')
            self.assertIn('not committed', request_actions.stop_written(side, run))
            self.git('commit', '-q', '-m', 'more', '--', 'requests/x.md')
            self.assertIn('not pushed', request_actions.stop_written(side, run))

    def test_a_file_not_committed(self):
        self.pushed()
        with open(os.path.join(self.clone, 'c'), 'w', encoding='utf-8') as file:
            file.write('c')
        self.assertEqual(self.why(), f'{self.clone}: there are files not committed')


if __name__ == '__main__':
    unittest.main()
