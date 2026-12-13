"""Tests of scripts/step-range.py: what the review of a step covers (multi-step-requests BR-11, AC-4, AC-5, AC-13): on a
throwaway repository with a developer branch and a work branch where git is installed, and on a fake git (NoGit), so
its logic is measured where git is not (the coverage container)."""

import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock

HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = importlib.util.spec_from_file_location('step_range', os.path.join(HERE, '..', 'step-range.py'))
sr = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(sr)

ENV = {
    'GIT_CONFIG_GLOBAL': os.devnull,
    'GIT_CONFIG_NOSYSTEM': '1',
    'GIT_AUTHOR_NAME': 't',
    'GIT_AUTHOR_EMAIL': 't@example.com',
    'GIT_COMMITTER_NAME': 't',
    'GIT_COMMITTER_EMAIL': 't@example.com',
}


@unittest.skipUnless(shutil.which('git'), 'needs git')
class RangeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = os.path.realpath(tmp.name)
        env = unittest.mock.patch.dict(os.environ, ENV)
        env.start()
        self.addCleanup(env.stop)
        for name in ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE'):
            os.environ.pop(name, None)
        self.git('init', '-q', '-b', 'developer')
        self.commit('app.txt', 'v1\n', 'base')
        self.git('switch', '-q', '-c', 'feat/export')

    def git(self, *args):
        """Runs git in the repository and returns its stdout."""
        return subprocess.run(['git', '-C', self.repo, *args], capture_output=True, text=True, check=True).stdout

    def commit(self, path, text, title):
        """Writes a file, commits it and returns the commit."""
        full = os.path.join(self.repo, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, 'w', encoding='utf-8') as handle:
            handle.write(text)
        self.git('add', '--', path)
        self.git('commit', '-q', '-m', title, '--', path)
        return self.head()

    def head(self):
        """Returns the commit HEAD points at."""
        return self.git('rev-parse', 'HEAD').strip()

    def on_developer(self, path, text, title):
        """Commits on developer and comes back to the work branch."""
        self.git('switch', '-q', 'developer')
        sha = self.commit(path, text, title)
        self.git('switch', '-q', 'feat/export')
        return sha

    def merge_developer(self, resolve=None):
        """Merges developer into the work branch; with a conflict, writes resolve into each file and commits."""
        done = subprocess.run(
            ['git', '-C', self.repo, 'merge', '--no-ff', '-q', '-m', 'Merge developer', 'developer'],
            capture_output=True,
            text=True,
            check=False,
        )
        if done.returncode != 0:
            for path, text in (resolve or {}).items():
                with open(os.path.join(self.repo, path), 'w', encoding='utf-8') as handle:
                    handle.write(text)
                self.git('add', '--', path)
            self.git('commit', '-q', '--no-edit')
        return self.head()

    def kinds(self, result):
        """Returns [(kind, title)] of a range."""
        return [(c['kind'], c['title']) for c in result['commits']]

    def test_no_reviewed_point_is_the_whole_work_branch_with_the_clean_merges_skipped(self):
        self.commit('a.txt', 'a\n', 'step one')
        self.on_developer('other.txt', 'x\n', 'feat: elsewhere')
        self.merge_developer()
        self.commit('b.txt', 'b\n', 'step two')
        result = sr.step_range(self.repo, 'developer')
        # developer...HEAD starts at their merge base: after the merge, the tip of developer.
        self.assertEqual(result['from'], self.git('rev-parse', 'developer').strip())
        self.assertEqual(result['why'], 'developer...HEAD')
        self.assertEqual(
            self.kinds(result),
            [('review', 'step one'), ('skip', 'Merge developer'), ('review', 'step two')],
        )
        self.assertNotIn('feat: elsewhere', [c['title'] for c in result['commits']])

    def test_a_reviewed_sha_bounds_the_range_and_a_resolved_conflict_is_reviewed(self):
        self.commit('app.txt', 'work\n', 'step one')
        reviewed = self.head()
        self.on_developer('app.txt', 'developer\n', 'fix: on developer')
        merge = self.merge_developer({'app.txt': 'both\n'})
        self.commit('c.txt', 'c\n', 'step two')
        result = sr.step_range(self.repo, 'developer', reviewed=reviewed, reviewed_by='the sha of step1')
        self.assertEqual(result['from'], reviewed)
        self.assertEqual(result['why'], 'the sha of step1')
        self.assertEqual(self.kinds(result), [('resolution', 'Merge developer'), ('review', 'step two')])
        self.assertEqual(result['commits'][0]['sha'], merge)

    def test_a_reviewed_sha_not_in_the_branch_falls_back_to_developer(self):
        self.commit('a.txt', 'a\n', 'step one')
        lost = self.on_developer('z.txt', 'z\n', 'elsewhere')
        result = sr.step_range(self.repo, 'developer', reviewed=lost, reviewed_by='the sha of step1')
        self.assertEqual(
            result['why'], 'developer...HEAD (the sha of step1 is not in the work branch: the whole work branch)'
        )
        self.assertEqual(self.kinds(result), [('review', 'step one')])

    def test_step_records_are_skipped_and_a_mixed_commit_is_reviewed(self):
        reviewed = self.commit('a.txt', 'a\n', 'step one')
        self.commit('maintainers/requests/index.json', '{}\n', 'docs(requests): step1 done')
        self.commit('src/x.py', 'x\n', 'fix: from the warnings board')
        exclude = ['maintainers/requests/index.json', 'maintainers/requests/doing/export.md']
        result = sr.step_range(self.repo, 'developer', reviewed=reviewed, exclude=exclude)
        self.assertEqual(
            self.kinds(result),
            [('skip', 'docs(requests): step1 done'), ('review', 'fix: from the warnings board')],
        )
        self.assertEqual(result['commits'][0]['why'], 'a step record')

    def entry(self, steps, history=()):
        """Returns a request's entry with these steps."""
        return {'kind': 'request', 'name': 'export', 'steps': steps, 'history': list(history)}

    def test_the_entry_gives_the_sha_of_the_step_done_last(self):
        first = self.commit('a.txt', 'a\n', 'step one')
        second = self.commit('b.txt', 'b\n', 'step two')
        self.commit('c.txt', 'c\n', 'step three')
        base = [{'name': 'billing-api', 'sha': second}]
        steps = [
            {'id': 'step1', 'status': 'done', 'sha': [{'name': 'billing-api', 'sha': first}]},
            {'id': 'step2', 'status': 'done', 'sha': [{'name': 'billing-api', 'sha': second}]},
            {'id': 'step3', 'status': 'doing', 'base': base},
        ]
        history = [
            {'event': 'step', 'step': 'step2', 'to': 'done', 'at': '2026-12-10T10:00:00Z'},
            {'event': 'step', 'step': 'step1', 'to': 'done', 'at': '2026-12-11T10:00:00Z'},
        ]
        result = sr.step_range(self.repo, 'developer', entry=self.entry(steps, history), repo='billing-api')
        self.assertEqual((result['from'], result['why']), (first, 'the sha of step1'))
        result = sr.step_range(self.repo, 'developer', entry=self.entry(steps), repo='billing-api')
        self.assertEqual((result['from'], result['why']), (second, 'the sha of step2'))
        self.assertEqual(self.kinds(result), [('review', 'step three')])

    def test_steps_done_before_this_flow_and_a_closing_step_with_no_base_review_the_whole_branch(self):
        self.commit('a.txt', 'a\n', 'step one')
        self.commit('b.txt', 'b\n', 'step two')
        steps = [
            {'id': 'step1', 'status': 'done'},
            {'id': 'step2', 'status': 'done'},
            {'id': 'step3', 'status': 'doing', 'base': [{'name': 'app', 'sha': self.head()}]},
        ]
        result = sr.step_range(self.repo, 'developer', entry=self.entry(steps), repo='app')
        self.assertEqual(result['why'], 'developer...HEAD (no step done holds a sha: the whole work branch)')
        self.assertEqual(len(result['commits']), 2)
        steps = [
            {'id': 'step1', 'status': 'done', 'sha': [{'name': 'app', 'sha': self.head()}]},
            {'id': 'step2', 'status': 'doing'},
        ]
        result = sr.step_range(self.repo, 'developer', entry=self.entry(steps), repo='app')
        self.assertEqual(result['why'], 'developer...HEAD (step2 has no base: the whole work branch)')
        result = sr.step_range(self.repo, 'developer', entry=self.entry([{'id': 'step1', 'status': 'doing'}]))
        self.assertEqual(result['why'], 'developer...HEAD (one step or none: the whole work branch)')

    def run_main(self, *args, stdin=''):
        """Runs main with stdin; returns (exit code, stdout, stderr)."""
        out, err = io.StringIO(), io.StringIO()
        with (
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(err),
            unittest.mock.patch('sys.stdin', io.StringIO(stdin)),
        ):
            try:
                code = sr.main(list(args))
            except SystemExit as stop:
                code = stop.code
        return code, out.getvalue(), err.getvalue()

    def test_main_prints_the_lines_the_json_and_nothing_to_review(self):
        reviewed = self.commit('a.txt', 'a\n', 'step one')
        code, out, err = self.run_main('--clone', self.repo, '--base', 'developer', '--reviewed', reviewed)
        self.assertEqual(code, 0, err)
        self.assertIn(f'from: {reviewed[:12]} (the reviewed commit)', out)
        self.assertIn('nothing to review', out)
        self.assertIn('summary: 0 to review, 0 resolutions, 0 skipped', out)
        self.commit('b.txt', 'b\n', 'step two')
        entry = self.entry(
            [
                {'id': 'step1', 'status': 'done', 'sha': [{'name': 'app', 'sha': reviewed}]},
                {'id': 'step2', 'status': 'doing', 'base': [{'name': 'app', 'sha': reviewed}]},
            ]
        )
        code, out, err = self.run_main(
            '--clone',
            self.repo,
            '--base',
            'developer',
            '--request-json',
            '-',
            '--json',
            stdin=json.dumps({'item': entry}),
        )
        self.assertEqual(code, 0, err)
        data = json.loads(out)
        self.assertEqual((data['from'], data['why']), (reviewed, 'the sha of step1'))
        self.assertEqual([c['kind'] for c in data['commits']], ['review'])
        code, out, err = self.run_main('--clone', self.repo, '--base', 'developer')
        self.assertIn('review: ', out)
        self.assertIn('summary: 2 to review, 0 resolutions, 0 skipped', out)

    def test_main_refuses_a_bad_ref_a_bad_json_and_bad_usage(self):
        code, _, err = self.run_main('--clone', self.repo, '--base', 'nope')
        self.assertEqual(code, 1)
        self.assertIn('error: git rev-parse', err)
        code, _, err = self.run_main('--clone', self.repo, '--base', 'developer', '--request-json', '-', stdin='[1]')
        self.assertEqual(code, 1)
        self.assertIn('not the entry of a request', err)
        code, _, err = self.run_main('--clone', self.repo, '--base', 'developer', '--request-json', '-', stdin='{')
        self.assertEqual(code, 1)
        code, _, _ = self.run_main('--clone', self.repo)
        self.assertEqual(code, 2)
        code, _, err = self.run_main(
            '--clone', self.repo, '--base', 'developer', '--reviewed', 'x', '--request-json', '-'
        )
        self.assertEqual(code, 2)
        code, _, _ = self.run_main('--clone', self.repo, '--base', 'developer', '--reviewed-by', 'x')
        self.assertEqual(code, 2)
        code, out, _ = self.run_main('--help')
        self.assertEqual(code, 0)
        self.assertIn('What the review of a step covers', out)


def sha(n):
    """Returns a fake commit id of 40 hex digits."""
    return f'{n:040x}'


class FakeGit:
    """Stands in for step-range.run: answers the git commands of step-range.py from a small history the test builds."""

    def __init__(self):
        self.commits = {}
        self.order = []
        self.refs = {}

    def add(self, n, parents=(), title='', paths=('a.txt',), remerge=''):
        """Adds a commit (remerge None: git show --remerge-diff fails on it); returns its id."""
        self.commits[sha(n)] = {
            'parents': [sha(p) for p in parents],
            'title': title,
            'paths': paths,
            'remerge': remerge,
        }
        self.order.append(sha(n))
        return sha(n)

    def resolve(self, name):
        """Returns the commit a ref or an id names, or None."""
        name = name.removesuffix('^{commit}').lstrip('^')
        if name in self.refs:
            return self.refs[name]
        return name if name in self.commits else None

    def ancestors(self, start):
        """Returns the commit and every commit it reaches."""
        seen, todo = set(), [start]
        while todo:
            item = todo.pop()
            if item and item not in seen:
                seen.add(item)
                todo.extend(self.commits[item]['parents'])
        return seen

    def __call__(self, args):
        cmd = args[3:]
        if cmd[0] == 'rev-parse':
            found = self.resolve(cmd[-1])
            return (0, f'{found}\n', '') if found else (1, '', '' if '-q' in cmd else 'fatal: bad revision')
        if cmd[:2] == ['merge-base', '--is-ancestor']:
            return (0 if self.resolve(cmd[2]) in self.ancestors(self.resolve(cmd[3])) else 1), '', ''
        if cmd[0] == 'merge-base':
            common = self.ancestors(self.resolve(cmd[1])) & self.ancestors(self.resolve(cmd[2]))
            return 0, max(common, key=self.order.index) + '\n', ''
        if cmd[0] == 'rev-list':
            out = set().union(*(self.ancestors(self.resolve(x)) for x in cmd[5:]))
            keep = [c for c in self.order if c in self.ancestors(self.resolve(cmd[4])) and c not in out]
            return 0, ''.join(' '.join([c, *self.commits[c]['parents']]) + '\n' for c in keep), ''
        commit = self.commits[cmd[-1]]
        if cmd[0] == 'log':
            return 0, commit['title'] + '\n', ''
        if cmd[0] == 'show':
            return (1, '', 'error') if commit['remerge'] is None else (0, commit['remerge'], '')
        return 0, ''.join(f'{p}\n' for p in commit['paths']), ''


class NoGit(unittest.TestCase):
    """step-range.py on a fake git: base 1 on developer; the work branch: step one (2), developer's 3 merged in (4),
    step two (5)."""

    def setUp(self):
        self.fake = FakeGit()
        self.fake.add(1, title='base')
        self.fake.add(2, [1], 'step one')
        self.fake.add(3, [1], 'feat: elsewhere')
        self.merge = self.fake.add(4, [2, 3], 'Merge developer')
        self.fake.add(5, [4], 'step two')
        self.fake.add(6, [1], 'not in the branch')
        self.fake.refs = {'HEAD': sha(5), 'developer': sha(3)}
        patcher = unittest.mock.patch.object(sr, 'run', self.fake)
        patcher.start()
        self.addCleanup(patcher.stop)

    def kinds(self, result):
        """Returns [(kind, title)] of a range."""
        return [(c['kind'], c['title']) for c in result['commits']]

    def test_the_whole_branch_skips_a_clean_merge(self):
        result = sr.step_range('/c', 'developer')
        self.assertEqual((result['from'], result['why'], result['head']), (sha(3), 'developer...HEAD', sha(5)))
        self.assertEqual(
            self.kinds(result), [('review', 'step one'), ('skip', 'Merge developer'), ('review', 'step two')]
        )

    def test_a_resolution_is_reviewed_and_a_merge_git_cannot_redo_is_read_whole(self):
        self.fake.commits[self.merge]['remerge'] = 'diff --cc app.txt\n'
        result = sr.step_range('/c', 'developer', reviewed=sha(2), reviewed_by='the sha of step1')
        self.assertEqual((result['from'], result['why']), (sha(2), 'the sha of step1'))
        self.assertEqual(self.kinds(result), [('resolution', 'Merge developer'), ('review', 'step two')])
        self.fake.commits[self.merge]['remerge'] = None
        commit = sr.step_range('/c', 'developer', reviewed=sha(2))['commits'][0]
        self.assertEqual(
            (commit['kind'], commit['why']), ('resolution', 'its merge could not be redone: read it whole')
        )

    def test_a_reviewed_point_off_the_branch_or_unknown_is_the_whole_branch(self):
        result = sr.step_range('/c', 'developer', reviewed=sha(6), reviewed_by='the sha of step1')
        self.assertEqual(
            result['why'], 'developer...HEAD (the sha of step1 is not in the work branch: the whole work branch)'
        )
        result = sr.step_range('/c', 'developer', reviewed='beef')
        self.assertEqual(result['from'], sha(3))
        self.assertIn('the reviewed commit is not in the work branch', result['why'])

    def test_a_step_record_is_skipped_only_when_every_path_is_excluded(self):
        self.fake.commits[sha(5)]['paths'] = ('maintainers/requests/index.json',)
        result = sr.step_range('/c', 'developer', reviewed=sha(4), exclude=['maintainers/requests/index.json'])
        self.assertEqual([(c['kind'], c['why']) for c in result['commits']], [('skip', 'a step record')])
        self.fake.commits[sha(5)]['paths'] = ('maintainers/requests/index.json', 'src/x.py')
        result = sr.step_range('/c', 'developer', reviewed=sha(4), exclude=['maintainers/requests/index.json'])
        self.assertEqual(self.kinds(result), [('review', 'step two')])

    def test_the_entry_gives_the_last_reviewed_point(self):
        def step(n, status, done=None, base=None):
            item = {'id': f'step{n}', 'status': status}
            if done:
                item['sha'] = [{'name': 'app', 'sha': done}, {'name': 'other', 'sha': sha(6)}]
            if base:
                item['base'] = [{'name': 'app', 'sha': base}]
            return item

        steps = [step(1, 'done', sha(2)), step(2, 'done', sha(4)), step(3, 'doing', base=sha(4))]
        history = [{'event': 'step', 'step': 'step1', 'to': 'done', 'at': '2026-12-11T00:00:00Z'}]
        history.append({'event': 'status', 'to': 'doing'})
        entry = {'steps': steps, 'history': history}
        self.assertEqual(sr.reviewed_of(entry, 'app'), (sha(2), 'the sha of step1'))
        self.assertEqual(sr.reviewed_of({'steps': steps}, 'app'), (sha(4), 'the sha of step2'))
        self.assertEqual(sr.reviewed_of({'steps': steps}, ''), ('', 'no step done holds a sha: the whole work branch'))
        steps[2] = step(3, 'pending')
        self.assertEqual(sr.reviewed_of({'steps': steps}, 'app'), ('', 'step3 has no base: the whole work branch'))
        self.assertEqual(sr.reviewed_of({'steps': steps[:1]}, 'app'), ('', 'one step or none: the whole work branch'))
        every = [step(1, 'done', sha(2)), step(2, 'done', sha(4))]
        self.assertEqual(sr.reviewed_of({'steps': every}, 'app'), (sha(4), 'the sha of step2'))
        result = sr.step_range('/c', 'developer', entry={'steps': every}, repo='app')
        self.assertEqual(self.kinds(result), [('review', 'step two')])
        self.assertEqual(sr.entry_of({'item': {'steps': []}}), {'steps': []})
        for bad in ([1], {'item': {'steps': 'x'}}):
            with self.assertRaises(sr.Refused):
                sr.entry_of(bad)

    def run_main(self, *args, stdin=''):
        """Runs main with stdin; returns (exit code, stdout, stderr)."""
        out, err = io.StringIO(), io.StringIO()
        with (
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(err),
            unittest.mock.patch('sys.stdin', io.StringIO(stdin)),
        ):
            try:
                code = sr.main(list(args))
            except SystemExit as stop:
                code = stop.code
        return code, out.getvalue(), err.getvalue()

    def test_main_prints_lines_and_json_from_stdin_or_a_file(self):
        code, out, err = self.run_main('--clone', '/c', '--base', 'developer', '--reviewed', sha(5))
        self.assertEqual(code, 0, err)
        self.assertIn(f'from: {sha(5)[:12]} (the reviewed commit)', out)
        self.assertIn('nothing to review', out)
        code, out, _ = self.run_main('--clone', '/c', '--base', 'developer')
        self.assertIn(f'skip: {sha(4)[:12]} Merge developer (a merge with nothing of its own)', out)
        self.assertIn('summary: 2 to review, 0 resolutions, 1 skipped', out)
        entry = {'item': {'steps': [{'id': 'step1', 'status': 'doing'}]}}
        code, out, err = self.run_main('--clone', '/c', '--base', 'developer', '--request-json', '-', '--json',
                                       stdin=json.dumps(entry))  # fmt: skip
        self.assertEqual(code, 0, err)
        self.assertEqual(json.loads(out)['why'], 'developer...HEAD (one step or none: the whole work branch)')
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'entry.json')
            with open(path, 'w', encoding='utf-8') as handle:
                json.dump(entry, handle)
            code, out, err = self.run_main('--clone', '/c', '--base', 'developer', '--request-json', path)
            self.assertEqual(code, 0, err)
            code, _, err = self.run_main('--clone', '/c', '--base', 'developer', '--request-json', path + '.gone')
            self.assertEqual(code, 1)
            self.assertIn('error: --request-json:', err)

    def test_main_refuses_a_bad_ref_a_bad_json_and_bad_usage(self):
        code, _, err = self.run_main('--clone', '/c', '--base', 'nope')
        self.assertEqual((code, err), (1, 'error: git rev-parse --verify nope^{commit}: fatal: bad revision\n'))
        self.fake.refs.pop('HEAD')
        with unittest.mock.patch.object(self.fake, 'resolve', return_value=None):
            code, _, err = self.run_main('--clone', '/c', '--base', 'developer', '--reviewed', 'x')
        self.assertEqual(code, 1)
        self.fake.refs['HEAD'] = sha(5)
        code, _, err = self.run_main('--clone', '/c', '--base', 'developer', '--request-json', '-', stdin='[1]')
        self.assertEqual(code, 1)
        self.assertIn('not the entry of a request', err)
        code, _, err = self.run_main('--clone', '/c', '--base', 'developer', '--request-json', '-', stdin='{')
        self.assertEqual(code, 1)
        for args in (
            ('--clone', '/c'),
            ('--clone', '/c', '--base', 'developer', '--reviewed', 'x', '--request-json', '-'),
            ('--clone', '/c', '--base', 'developer', '--reviewed-by', 'x'),
        ):
            self.assertEqual(self.run_main(*args)[0], 2)
        code, out, _ = self.run_main('--help')
        self.assertEqual(code, 0)
        self.assertIn('What the review of a step covers', out)

    def test_git_with_no_message_says_failed(self):
        with unittest.mock.patch.object(sr, 'run', return_value=(128, '', '')):
            with self.assertRaises(sr.Refused) as raised:
                sr.git('/c', 'log')
        self.assertEqual(str(raised.exception), 'git log: failed')


class RunTests(unittest.TestCase):
    def test_run_returns_the_exit_code_and_the_output_or_127(self):
        self.assertEqual(sr.run([sys.executable, '-c', 'print(1)']), (0, '1\n', ''))
        self.assertEqual(sr.run(['/nonexistent/step-range-tool'])[0], 127)


if __name__ == '__main__':
    unittest.main()
