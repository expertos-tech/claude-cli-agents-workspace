"""The scenarios of the flows on a workspace, with no workspace: the contradictions of a request, the next request of a
group, and what the hooks answer at each step.

Run by ../test-execution-flow.sh, or by name: python3 -m unittest test_workspace.Hooks (from this folder).
"""

import importlib.util
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))

from execution_flow import commit_message, contradictions, hooks, next_request, release, request_actions  # noqa: E402
from execution_flow.side import Side, SideError  # noqa: E402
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
        for text, how_many in (
            ('At the end, run all the tests.', 1),
            ('No final, roda a suíte completa.', 1),
            ('Faz push direto na developer.', 1),
            ('Merge it into developer without review.', 2),
            ('/merge', 1),
            ('Commit it, then push to main.', 1),
            ('Depois promove para produção.', 1),
            ('The merge into developer runs the review; a push of `main` is refused.', 0),
            ('Given a merge into developer, then its review runs.', 0),
            ('Never run the whole suite.', 0),
            ('Then the whole matrix on the\nfinal code, and the next request read.', 1),
            ('It starts by merging the branch and running the suites of both\ncomponents.', 1),
            ('The existing suites pass.', 1),
            ('Só fecha com a matriz\ninteira verde.', 1),
            ('A row with no scenario fails the matrix.', 0),
            ('The tests of the part that changed pass.', 0),
            ('At the end:\n/merge', 1),
            ('## Stopped — step1 — 2026-12-14\n\n- `promote main` closes the cycle; the whole suite ran.', 0),
            ('Não rode todos os testes.', 0),
            ('An order of 100 reais pays no freight.', 0),
            ('The report shows every order of the month.', 0),
        ):
            with self.subTest(text=text):
                self.assertEqual(len(contradictions.find(text, rules)), how_many)

    def test_what_the_person_kept_is_none(self):
        """In the short form and in the long one; another sentence still counts."""
        for line in ('**Authorized:** "Run all the tests."', '- Authorized by the person: "Run all the tests."'):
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
        for bad, how_many in (
            (['-m', 'wip'], 3),
            (['-am', 'fix: x.'], 3),
            ([*good, '-m', 'Co-Authored-By: someone'], 2),
            (['-m', 'fix: ' + 'x' * 70, *good[2:]], 1),
        ):
            with self.subTest(bad=bad):
                self.assertEqual(len(commit_message.wrong([*git, *bad], rule).splitlines()), how_many)
        self.assertTrue(commit_message.wrong(['bash', '-c', publish.replace('- y', 'y')], rule))

    def test_only_a_commit_runs_as_one(self):
        """The step of a commit is no way to run anything else."""
        for line, good in (
            (['git', '-C', 'x', 'add', 'a b.md'], True),
            (['git', '-C', 'x', 'commit', '-m', 'fix: no -n here', '--', 'n.md'], True),
            (['git', 'commit', '--no-edit'], True),
            (['git', 'commit', '-am', 'x'], True),
            (['bash', '-c', "git -C custom commit -m 'a (b) $c' -- a.md && git -C custom push"], True),
            (['bash', '-c', 'git add a; git commit -m "x\ny" && git push'], True),
            (['rm', '-r', 'x'], False),
            (['git', '-c', 'core.hooksPath=/x', 'commit'], False),
            (['git', '-C', 'x', 'commit', '--no-verify', '-m', 'x'], False),
            (['git', 'commit', '-nm', 'x'], False),
            (['git', 'push'], False),
            (['git', 'reset', '--hard'], False),
            (['bash', '-c', 'git commit -m "x" && rm -r x'], False),
            (['bash', '-c', 'git commit -m "$(rm x)"'], False),
            (['bash', '-c', "git commit -m 'x'\nrm x"], False),
            (['bash', '-c', 'git push --force'], False),
            (['bash', '-c', 'git -c core.hooksPath=/x push'], False),
            (['bash', '-c', 'git commit -m x > a.py'], False),
            (['bash', '-c', ''], False),
        ):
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
        self.assertTrue(self.denied('write', session='s2', file_path=f'{self.side.data}/free/x.json'))

    def test_a_command_only_as_the_step_says(self):
        """The step is the one of the tests: they run by the short command only."""
        self.at('test')
        for line, denied in (
            ('git status', False),
            ('git -C x commit -m y', True),
            ('python3 -m unittest test_a.py', True),
            ('bash tests/test-all.sh', True),
            ('wc -l scripts/a.sh scripts/tests/test-a.sh', False),
            ('grep -n x tests/test_a.py | head; ls tests', False),
            ('ls tests && timeout 60 bash tests/test-all.sh', True),
            ('cat a.sh; pytest', True),
            ('bash scripts/node.sh npx ng test ui --no-watch', True),
            ('bash scripts/aiwp-cmds.sh run w/c -- node --test scripts/a.test.mjs', True),
            ('bash scripts/node.sh npm run lint', False),
            ('sleep 590', True),
            ('sleep 20; ls; sleep 20', True),
            ("bash -c 'sleep 1m'", True),
            ('sleep 5 && ls', False),
            ('grep "sleep 590" a.sh', False),
            ('bash scripts/flow.sh test abc123-0 "python3 -m unittest test_a.py"', False),
            ('bash scripts/aiwp-cmds.sh merged w/c', True),
            ('bash scripts/aiwp-cmds.sh index show x', False),
            ('bash scripts/aiwp-cmds.sh gate --merge w/c 0', True),
            ('bash scripts/flow.sh free --all', True),
            ('python3 a/free-flow.py --data x', True),
            ('cat .work/flow/runs/abc123.json', True),
            ("bash scripts/flow.sh done abc123-0 some --set warnings='the git commit has no body, pytest too'", False),
            ('git -C "a b" commit -m "the \\"tests\\" of x"', True),
            ('bash -c "git -C x commit -m y"', True),
            ('bash "scripts/aiwp-cmds.sh" merged w/c', True),
        ):
            with self.subTest(line=line):
                self.assertEqual(self.denied('bash', command=line), denied)
        self.at('commit')
        self.assertTrue(self.denied('bash', command='git -C x commit -m y'))
        line = 'bash scripts/flow.sh run abc123-0 commit -- git -C x commit -m y'
        self.assertFalse(self.denied('bash', command=line))

    def test_a_release_opens_the_development_and_never_the_merge(self):
        """The gate stays closed, and the release stays the person's."""
        self.at('test')
        release.grant(self.side.data, 'abc123', 'wrong flow')
        self.assertFalse(self.denied('bash', command='python3 -m unittest test_a.py'))
        self.assertFalse(self.denied('write', file_path=f'{self.clone}/a.py'))
        self.assertTrue(self.denied('bash', command='bash scripts/aiwp-cmds.sh gate --merge w/c 0'))
        self.assertTrue(self.denied('bash', command='bash scripts/flow.sh free'))
        self.at('test', locked=True)
        self.assertTrue(self.denied('bash', command='python3 -m unittest test_a.py'))

    def test_the_turn_ends_at_the_person_or_at_the_end(self):
        """At a step of the session it is held, not for ever."""
        for state, held in (('implement', True), ('ask-person', False), ('end', False)):
            self.at(state, token=f'abc123-{state}')
            self.assertEqual(self.denied('stop'), held, state)
        self.at('implement', token='abc123-7')
        for status, held in (('running', False), ('completed', True)):
            self.assertEqual(self.stopped([{'type': 'subagent', 'status': status}]), held, status)
        self.at('implement', token='abc123-8')
        release.ask(self.side.data, 'abc123', 'it breaks')
        self.assertFalse(self.denied('stop'), 'it waits for the person')
        release.grant(self.side.data, 'abc123', 'it breaks')
        release.end(self.side.data, 'abc123')
        self.at('implement', token='abc123-9')
        self.assertEqual([self.denied('stop') for _ in range(4)], [True] * hooks.STOPS + [False] * (4 - hooks.STOPS))


class Typed(Workspace):
    """What the person typed after the command."""

    def test_an_option_arrives_whole(self):
        """The first -- is of the command line; the ones of the person stay."""
        command = program()
        for words, text in (
            (['request', '--', '--status'], '--status'),
            (['request', '--', '--drop x why'], '--drop x why'),
            (['request', 'add-export'], 'add-export'),
            (['merge', '--', ''], ''),
        ):
            with self.subTest(words=words), mock.patch.object(command, 'go') as go:
                command.start(self.side, words)
                self.assertEqual(go.call_args.args[-1], text)


class Run(Workspace):
    """What run takes."""

    def test_nothing_but_a_commit(self):
        """Another action of a step, or another command as a commit, never reaches the facade."""
        command, commit = program(), ['git', '-C', 'x', 'add', 'a']
        for action, line, runs in (
            ('commit', commit, True),
            ('write-clone', commit, False),
            ('run-test', ['pytest'], False),
            ('commit', ['rm', 'x'], False),
        ):
            with self.subTest(action=action, line=line), mock.patch.object(command, 'go') as go:
                if runs:
                    command.run_script(self.side, ['abc123-0', action, '--', *line])
                    self.assertEqual(list(go.call_args.args[-4:]), line[-4:])
                else:
                    with self.assertRaises(SideError):
                        command.run_script(self.side, ['abc123-0', action, '--', *line])
                    go.assert_not_called()


class Correction(Workspace):
    """Where a correction goes on."""

    def test_only_a_test_that_failed_runs_alone(self):
        """A blocker of the review has none: the list comes next, and nothing breaks with no failure on record."""
        self.assertEqual(request_actions.find_failed(self.side, {'data': {}})['result'], 'none')
        self.assertEqual(request_actions.find_failed(self.side, {'data': {'failures': 'test_a'}})['result'], 'some')
        run = {'state': 'test-failed', 'data': {'clones': []}}
        self.assertEqual(request_actions.tests_recorded(self.side, run), '')


class Barred(Workspace):
    """A test a protection kept from running."""

    def test_the_others_pass_and_its_line_was_printed(self):
        """A test out of the step is none."""
        run = {**self.run_of, 'state': 'test'}
        for barred, others, why in (('a', '', ''), ('a', 'b did not pass', 'b did not pass'), ('c', '', 'not a test')):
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

    def test_what_the_person_goes_on_without_leaves_the_list(self):
        """And it is said among what did not run."""
        run = {**self.run_of, 'data': {'clones': ['x'], 'barred': 'a', 'unproven': ['z']}}
        left = request_actions.leave_barred(self.side, run)['data']['unproven']
        self.assertEqual(left, ['a', 'z'])
        run['data']['unproven'] = left
        for tests, verdict in ((['a', 'b'], 'some'), (['a'], 'none')):
            listed = ('some', {'tests': tests, 'not_run': []})
            with (
                mock.patch.object(request_actions, 'list_all', return_value=listed),
                mock.patch.object(request_actions, 'bases', return_value={}),
            ):
                answer = request_actions.list_tests(self.side, run)
            self.assertEqual((answer['result'], answer['data']['tests']), (verdict, tests[1:]))
            self.assertIn('a: a protection barred it', answer['data']['not_run'][0])


class Names(Workspace):
    """The cases of a suite."""

    def test_they_may_come_inside_the_quotes(self):
        """The step authorizes the test, whatever follows it; another test stays another."""
        self.at('test', data={**self.run_of['data'], 'tests': ['bash a/test-a.sh', 'bash a/test-b.sh']})
        for given, found in (
            ('bash a/test-a.sh --only Price', ['bash a/test-a.sh', '--only', 'Price']),
            ('bash a/test-a.sh', ['bash a/test-a.sh']),
            ('bash a/test-all.sh', ['bash a/test-all.sh']),
        ):
            self.assertEqual(program().listed(self.side, 'abc123-0', given), found)
        self.assertEqual(program().listed(self.side, 'ffffff-0', 'bash a/test-a.sh x'), ['bash a/test-a.sh x'])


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
            self.assertEqual(run.call_args.args[-3:], ('next', 'billing', '--json'))
            self.assertIn('billing-api=billing', run.call_args.args)
            next_request.of(self.side, 'store')
            self.assertEqual(run.call_args.args[-3:], ('next', 'store', '--json'))
            self.assertNotIn('--group-alias', run.call_args.args)

    def test_a_test_of_one_of_several_clones(self):
        """The name of the clone goes in front only when there is more than one."""
        self.assertEqual(label(['/w/a'], '/w/a', 'pytest x'), 'pytest x')
        two = ['/w/a', '/w/b']
        self.assertEqual(unlabel(two, label(two, '/w/b', 'pytest x')), ('/w/b', 'pytest x'))
        with self.assertRaises(SideError):
            unlabel(two, 'c: pytest x')


if __name__ == '__main__':
    unittest.main()
