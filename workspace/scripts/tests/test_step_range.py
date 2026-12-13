"""Tests of scripts/step-range.py: what the review of a step covers (multi-step-requests BR-11, AC-4, AC-5, AC-13), on a
throwaway repository with a developer branch and a work branch."""

import contextlib
import importlib.util
import io
import json
import os
import subprocess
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
        self.assertEqual(result['why'], 'developer...HEAD (the sha of step1 is not in the work branch: the whole work branch)')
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
            '--clone', self.repo, '--base', 'developer', '--request-json', '-', '--json', stdin=json.dumps({'item': entry})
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
        code, _, err = self.run_main('--clone', self.repo, '--base', 'developer', '--reviewed', 'x', '--request-json', '-')
        self.assertEqual(code, 2)
        code, _, _ = self.run_main('--clone', self.repo, '--base', 'developer', '--reviewed-by', 'x')
        self.assertEqual(code, 2)
        code, out, _ = self.run_main('--help')
        self.assertEqual(code, 0)
        self.assertIn('What the review of a step covers', out)


if __name__ == '__main__':
    unittest.main()
