"""Tests of the command line, workbranch/workbranch.py, run by its path as a caller runs it, on throwaway repositories
with a bare origin and a profile written for each test (entry_support.py). The merged command: merged on a data root
inside the work repository and on one in a repository of its own. Invented data only (billing-api)."""

import json
import os

import helpers
from entry_support import EntryCase, assert_left_alone, stays_line
from helpers import git


class MergedTest(EntryCase):
    """merged with a data root inside the work repository: --request, --sha, the refusals (a branch type the profile's
    merge_refused names, a step not done, a work with no path) and the index program of the path's own copy."""

    def merged(self, *args, profile=None):
        """Runs merged and asserts exit 1 with nothing committed in the work's path; returns stderr."""
        path = self.path_of(args[0])
        head = git(path, 'rev-parse', 'HEAD')
        code, out, err = self.wb('merged', *args, profile=profile)
        self.assertEqual(code, 1, out + err)
        self.assertIn('nothing was changed', err)
        self.assertEqual(git(path, 'rev-parse', 'HEAD'), head)
        return err

    def item_in(self, path, name):
        """The index entry of request:name in the work's path, as its HEAD holds it."""
        text = git(path, 'show', 'HEAD:data/requests/index.json')
        return next(item for item in json.loads(text)['items'] if item['name'] == name)

    def test_request_and_sha_given(self):
        """A work linking no request records --request (in to-do) at --sha, not at HEAD."""
        self.ok('open', 'feat/sample')
        path = self.path_of('sample')
        judged = self.commit(path, 'invoice.txt', 'total\n')
        self.commit(path, 'tax.txt', 'tax\n')
        code, _, err = self.wb('merged', 'sample')
        self.assertEqual((code, err.strip()), (2, 'error: the work sample records no request: give it with --request '
                                                  '<name>'))  # fmt: skip
        self.assertIn('merged: request:other recorded in feat/sample', self.ok('merged', 'sample', '--request', 'other',
                                                                              '--sha', judged))  # fmt: skip
        item = self.item_in(path, 'other')
        self.assertEqual((item['status'], item['repos']), ('dev', [{'name': 'billing-api', 'sha': judged}]))
        body = git(path, 'log', '-1', '--format=%b')
        self.assertIn(f'- billing-api at {judged[:12]}, the commit the merge judges', body)
        self.assertNotIn('with this one on top', body)

    def test_a_branch_type_the_profile_refuses(self):
        """merge_refused names a fix of a permanent branch, a way down and a release path: each refused; with no
        merge_refused the same branch is recorded as before; a wrong field is a usage error."""
        profile = self.write_profile('refuse.json', merge_refused={'fix': 'fix', 'docs': 'down', 'chore': 'release'})
        for branch, said in (('fix/tax', 'fix/tax is a fix of a permanent branch (the flow\'s type fix)'),
                             ('docs/tax', 'docs/tax is a way down (the flow\'s type docs)'),
                             ('chore/tax', 'chore/tax is a release path (a checkout where a version commit is made) '
                                           "(the flow's type chore)")):  # fmt: skip
            with self.subTest(branch=branch):
                work = branch.replace('/', '-')
                self.ok('open', branch, '--work', work)
                self.assertIn(said, self.merged(work, '--request', 'sample', profile=profile))
                self.assertIn(said, self.merged(work, profile=profile))
        self.ok('merged', 'fix-tax', '--request', 'sample')
        bad = self.write_profile('bad.json', merge_refused={'fix': 'hotfix'})
        self.assertEqual(self.wb('merged', 'fix-tax', profile=bad)[0], 2)

    def test_a_step_not_done_and_a_work_with_no_path(self):
        """A request with a step not done: refused naming the next step; a work folder with no path: refused."""
        done = helpers.index(
            self.data,
            'set',
            'request:sample',
            'steps=[{"id": "step1", "status": "done"}, {"id": "step2", "status": "to-do"}]',
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        git(self.root, 'commit', '-q', '-am', 'chore: the steps of sample')
        git(self.root, 'push', '-q', 'origin', 'developer')
        self.started('sample')
        self.ok('open', 'feat/sample', '--request', 'sample')
        self.assertIn('request:sample has a step not done: its next step is step2 (to-do)', self.merged('sample'))
        self.assertEqual(self.item_in(self.path_of('sample'), 'sample')['status'], 'doing')
        os.makedirs(os.path.join(self.works, 'empty'))
        code, out, err = self.wb('merged', 'empty', '--request', 'sample')
        self.assertEqual(code, 1, out + err)
        self.assertIn('holds 0 work branch paths', err)

    def test_a_request_of_one_step_is_merged(self):
        """A request of one step, its step to do (step start refuses it): merged records it, as before the steps."""
        done = helpers.index(self.data, 'set', 'request:sample', 'steps=[{"id": "step1", "status": "to-do"}]')
        self.assertEqual(done.returncode, 0, done.stderr)
        git(self.root, 'commit', '-q', '-am', 'chore: the step of sample')
        git(self.root, 'push', '-q', 'origin', 'developer')
        self.started('sample')
        self.ok('open', 'feat/sample', '--request', 'sample')
        self.assertIn('merged: request:sample recorded in feat/sample', self.ok('merged', 'sample'))
        self.assertEqual(self.item_in(self.path_of('sample'), 'sample')['status'], 'dev')

    def test_the_index_program_of_the_path(self):
        """index_py in the root: merged runs the path's own copy, not the root's."""
        os.makedirs(os.path.join(self.root, 'bin'))
        wrapper = os.path.join(self.root, 'bin', 'index.py')
        with open(wrapper, 'w', encoding='utf-8') as handle:
            handle.write(
                f'import os, sys\nos.execv(sys.executable, [sys.executable, "-I", "-B", {helpers.INDEX_PY!r}, '
                '*sys.argv[1:]])\n'
            )
        git(self.root, 'add', 'bin/index.py')
        git(self.root, 'commit', '-q', '-m', 'chore: the index program')
        git(self.root, 'push', '-q', 'origin', 'developer')
        programs = {'git_flow': helpers.GIT_FLOW, 'guard_bash': helpers.GUARD_BASH, 'run_record': helpers.RUN_RECORD,
                    'index_py': 'bin/index.py', 'index_driver_lib': helpers.INDEX_DRIVER_LIB}  # fmt: skip
        profile = self.write_profile('copy.json', programs=programs)
        self.started('sample', profile=profile)
        self.ok('open', 'feat/sample', '--request', 'sample', profile=profile)
        with open(wrapper, 'w', encoding='utf-8') as handle:
            handle.write('import sys\nsys.exit(9)\n')
        self.ok('merged', 'sample', profile=profile)
        self.assertEqual(self.item_in(self.path_of('sample'), 'sample')['status'], 'dev')


class MergedOwnTest(EntryCase):
    """merged with a data root in a repository of its own with a bare remote: --sha must be in the base, the judged
    sha recorded with its body line, and a merge left unpushed never pushed by the next transition."""

    def setUp(self):
        """The data repository acme-data on developer with its bare origin; sample started; the work sample open."""
        super().setUp()
        self.own, self.own_origin = self.repo('acme-data', permanents=('developer',))
        self.add_requests(self.own)
        git(self.own, 'add', '-A')
        git(self.own, 'commit', '-q', '-m', 'chore: the requests')
        git(self.own, 'push', '-q', 'origin', 'developer')
        self.own_profile = self.write_profile('own.json', data_root={'in': 'own', 'repository': '../acme-data',
                                                                     'path': '.', 'branch': 'developer',
                                                                     'remote': 'origin'})  # fmt: skip
        self.started('sample', profile=self.own_profile)
        self.ok('open', 'feat/sample', '--request', 'sample', profile=self.own_profile)
        self.path = self.path_of('sample')

    def test_a_sha_the_base_does_not_hold_and_the_judged_sha(self):
        """--sha not in the base: refused, nothing committed; once in origin/developer, recorded with its body line
        though HEAD moved on."""
        judged = self.commit(self.path, 'invoice.txt', 'total\n')
        before = git(self.own_origin, 'rev-parse', 'developer')
        code, out, err = self.wb('merged', 'sample', '--sha', judged, profile=self.own_profile)
        self.assertEqual(code, 1, out + err)
        self.assertIn(f'developer does not hold {judged[:12]} yet: ', err)
        self.assertIn('nothing was changed', err)
        self.assertEqual(git(self.own_origin, 'rev-parse', 'developer'), before)
        git(self.origin, 'update-ref', 'refs/heads/developer', judged)
        git(self.path, 'fetch', '-q', 'origin')
        head = self.commit(self.path, 'tax.txt', 'tax\n')
        self.ok('merged', 'sample', '--sha', judged, profile=self.own_profile)
        index = json.loads(git(self.own_origin, 'show', 'developer:requests/index.json'))
        item = next(i for i in index['items'] if i['name'] == 'sample')
        self.assertEqual((item['status'], item['repos']), ('dev', [{'name': 'billing-api', 'sha': judged}]))
        self.assertNotEqual(head, judged)
        self.assertIn(
            f'- billing-api at {judged[:12]}, the commit the merge judges',
            git(self.own_origin, 'log', '-1', '--format=%b', 'developer'),
        )

    def test_a_file_not_committed_in_the_own_repository_stays(self):
        """A data root in a repository of its own: a file of another kind not committed there does not refuse the
        merge, nor enter it; it stays, uncommitted, and so does the checkout, one attention line naming it; the shape
        line is printed. Once the checkout holds what was pushed, an index.json not committed there never stops a
        start either: pushed without it, the checkout as it was."""
        notes = os.path.join(self.own, 'notes.txt')
        with open(notes, 'w', encoding='utf-8') as handle:
            handle.write('x\n')
        judged = git(self.path, 'rev-parse', 'HEAD')
        head = git(self.own, 'rev-parse', 'HEAD')
        code, out, err = self.wb('merged', 'sample', profile=self.own_profile)
        self.assertEqual(code, 0, out + err)
        sha = git(self.own_origin, 'rev-parse', 'developer')
        self.assertIn(f'shape: ok {sha[:12]} (request:sample)', out)
        self.assertIn(f'request: acme-data/requests/dev/sample.md (dev; billing-api at {judged[:12]})', out)
        self.assertIn(stays_line(self.own, left='notes.txt'), err)
        self.assertEqual(git(self.own_origin, 'log', '-1', '--format=%s', 'developer'),
                         'chore(requests): merged sample into developer')  # fmt: skip
        self.assertEqual((git(self.own, 'rev-parse', 'HEAD'), git(self.own, 'status', '--porcelain')),
                         (head, '?? notes.txt'))  # fmt: skip
        self.assertNotIn('notes.txt', git(self.own_origin, 'ls-tree', '-r', '--name-only', 'developer'))
        os.remove(notes)
        git(self.own, 'merge', '-q', '--ff-only', 'origin/developer')
        with open(os.path.join(self.own, 'requests', 'index.json'), 'a', encoding='utf-8') as handle:
            handle.write('\n')
        code, out, err = self.wb('start', 'other', '--start-anyway', profile=self.own_profile)
        self.assertEqual(code, 0, out + err)
        self.assertEqual(git(self.own_origin, 'rev-parse', 'developer^'), sha)
        self.assertEqual(git(self.own_origin, 'show', '--name-only', '--format=', 'developer').count('index.json'), 1)
        self.assertIn(stays_line(self.own, left='requests/index.json'), err)
        self.assertEqual((git(self.own, 'rev-parse', 'HEAD'), git(self.own, 'status', '--porcelain')),
                         (sha, 'M requests/index.json'))  # fmt: skip

    def merged_elsewhere(self, *lines):
        """Another work's merged commit of sample on origin's developer of the data repository, made in a clone of its
        own: sample in dev with payments recorded, its body the lines given after the judged line; returns its sha."""
        clone = os.path.join(self.base, 'elsewhere')
        git(self.base, 'clone', '-q', '-b', 'developer', self.own_origin, clone)
        repos = 'repos=[{"name":"payments","sha":"0123456789ab0123456789ab"}]'
        for args in (('move', 'request:sample', 'dev'), ('set', 'request:sample', repos)):
            done = helpers.index(clone, *args)
            self.assertEqual(done.returncode, 0, done.stderr)
        git(clone, 'add', '-A')
        body = '\n'.join(['- payments at 0123456789ab, the commit the merge judges', *lines])
        git(clone, 'commit', '-q', '-m', 'chore(requests): merged sample into developer', '-m', body)
        git(clone, 'push', '-q', 'origin', 'developer')
        return git(clone, 'rev-parse', 'HEAD')

    def repos_on_origin(self):
        """The names of the repos request:sample records in origin's developer of the data repository."""
        index = json.loads(git(self.own_origin, 'show', 'developer:requests/index.json'))
        return [r['name'] for r in next(i for i in index['items'] if i['name'] == 'sample')['repos']]

    def test_delivered_by_the_other_work_commits_nothing(self):
        """Another work's merged commit delivered sample: merged says so, exit 0, nothing committed or pushed."""
        sha = self.merged_elsewhere('- work: ../works/elsewhere')
        code, out, err = self.wb('merged', 'sample', profile=self.own_profile)
        self.assertEqual(code, 0, out + err)
        self.assertIn('request:sample was delivered by the other work (dev on developer of acme-data/): nothing '
                      'committed; its file and entry stay as developer has them', out)  # fmt: skip
        self.assertEqual(git(self.own_origin, 'rev-parse', 'developer'), sha)
        self.assertEqual(self.repos_on_origin(), ['payments'])

    def test_a_second_clone_of_the_same_work_adds_its_repo(self):
        """This work's merged commit for another repository: merged adds this one, its body naming the work."""
        sha = self.merged_elsewhere('- work: ../works/sample')
        self.ok('merged', 'sample', profile=self.own_profile)
        self.assertEqual(git(self.own_origin, 'rev-parse', 'developer^'), sha)
        self.assertEqual(self.repos_on_origin(), ['billing-api', 'payments'])
        self.assertIn('- work: ../works/sample', git(self.own_origin, 'log', '-1', '--format=%b', 'developer'))

    def test_old_merged_commit_with_no_work_line_counts_as_this_work(self):
        """A merged commit written before the "- work:" line: this work's, so merged adds its repository."""
        sha = self.merged_elsewhere()
        self.ok('merged', 'sample', profile=self.own_profile)
        self.assertEqual(git(self.own_origin, 'rev-parse', 'developer^'), sha)
        self.assertEqual(self.repos_on_origin(), ['billing-api', 'payments'])

    def test_a_merge_left_unpushed_is_never_pushed(self):
        """A merged commit with its body line, committed and never pushed: the next transition never pushes it."""
        before = git(self.own_origin, 'rev-parse', 'developer')
        sha = git(self.path, 'rev-parse', 'HEAD')
        for args in (('move', 'request:sample', 'dev'),
                     ('set', 'request:sample', f'repos=[{{"name":"billing-api","sha":"{sha}"}}]')):  # fmt: skip
            done = helpers.index(self.own, *args)
            self.assertEqual(done.returncode, 0, done.stderr)
        git(self.own, 'add', '-A')
        git(
            self.own,
            'commit',
            '-q',
            '-m',
            'chore(requests): merged sample into developer',
            '-m',
            f'- billing-api at {sha[:12]}, the commit the merge judges',
        )
        left = git(self.own, 'rev-parse', 'HEAD')
        code, out, err = self.wb('start', 'other', '--start-anyway', profile=self.own_profile)
        self.assertEqual(code, 0, out + err)
        assert_left_alone(self, self.own, self.own_origin, left, before, 'chore(requests): start other', err)
