"""Tests of the command line, workbranch/workbranch.py, run by its path as a caller runs it, on throwaway repositories
with a bare origin and a profile written for each test (entry_support.py). The steps: step start, done and range of a
request with several steps, and merged waiting for its last step; with the two classes whose profiles take its words
(StepsTest.WORDS) and so live beside it: the branch of a data root of its own, and the programs of the profile given
as lists. Invented data only (billing-api)."""

import json
import os

import helpers
from entry_support import BRANCH, EntryCase, assert_left_alone, stays_line
from helpers import git


class StepsTest(EntryCase):
    """step start, done and range of a request with several steps, and merged waiting for its last step."""

    WORDS = {'statuses': ['to-do', 'doing', 'done'], 'unit': 'stage', 'merge': '/merge', 'stepless': ['fix']}

    def setUp(self):
        """sample of two steps (s1, s2) and other of one, on origin's developer; a profile with the steps."""
        super().setUp()
        self.with_steps(self.data)
        git(self.root, 'add', '-A')
        git(self.root, 'commit', '-q', '-m', 'chore: the steps')
        git(self.root, 'push', '-q', 'origin', 'developer')
        self.stepped = self.write_profile('steps.json', steps=self.WORDS)

    def with_steps(self, data):
        """Gives sample the steps s1 and s2 and other the one step s1, in to-do, in the index of a data root."""
        for name, ids in (('sample', ('s1', 's2')), ('other', ('s1',))):
            value = json.dumps([{'id': i, 'status': 'to-do'} for i in ids])
            done = helpers.index(data, 'set', f'request:{name}', f'steps={value}')
            self.assertEqual(done.returncode, 0, done.stderr)

    def step(self, *args, profile=None, **kwargs):
        """Runs step <args> with the steps profile; returns (exit code, stdout, stderr)."""
        return self.wb('step', *args, profile=profile or self.stepped, **kwargs)

    def steps_in(self, path, name='sample'):
        """{id: step} of request:<name> in the index of the data root of a path."""
        done = helpers.index(os.path.join(path, 'data'), 'show', f'request:{name}', '--json')
        return {s['id']: s for s in json.loads(done.stdout)['item']['steps']}

    def open_sample(self, branch='feat/sample'):
        """Starts sample and opens its work; returns its path."""
        self.started('sample', profile=self.stepped)
        self.ok('open', branch, '--request', 'sample', profile=self.stepped)
        return self.path_of(branch.partition('/')[2])

    def move_developer(self, name, text):
        """A commit on origin's developer, made in the root; returns its sha."""
        sha = self.commit(self.root, name, text, message=f'feat: {name} on developer')
        git(self.root, 'push', '-q', 'origin', 'developer')
        return sha

    def test_two_steps_start_done_range_and_merged(self):
        """step start records s1 doing with its base in one commit, pushed; again: already. merged waits. step done
        records the sha; again: refused. step range reviews the commit and skips the records and a clean merge;
        developer moved: the next step start merges it first. After s2: merged records the request."""
        path = self.open_sample()
        out = self.ok('step', 'start', 'sample', profile=self.stepped, session='s-1')
        self.assertIn(f'up to date: {path}: developer has nothing new', out)
        self.assertIn('chore(requests): step s1 of sample: ', out)
        head = git(path, 'rev-parse', 'HEAD')
        self.assertEqual(self.on_remote('feat/sample'), head)
        message = git(path, 'log', '-1', '--format=%B')
        self.assertTrue(message.startswith('chore(requests): step s1 of sample\n\n- status=doing\n- base=[{"name":'
                                           '"billing-api","sha":"'), message)  # fmt: skip
        self.assertTrue(message.endswith('[#automatic-agent-commit]'), message)
        s1 = self.steps_in(path)['s1']
        self.assertEqual(
            (s1['status'], s1['base']), ('doing', [{'name': 'billing-api', 'sha': git(path, 'rev-parse', 'HEAD^')}])
        )
        code, out, _ = self.step('start', 'sample')
        self.assertEqual((code, out.strip()), (0, 'already: request:sample s1 started (its base is recorded)'))
        self.assertEqual(git(path, 'rev-parse', 'HEAD'), head)
        work = self.commit(path, 'invoice.txt', 'total\n')
        out = self.ok('step', 'range', 'sample', profile=self.stepped)
        self.assertIn('(the merge base with origin/developer)', out)
        self.assertIn(f'skip: {head[:12]} chore(requests): step s1 of sample (a step record', out)
        self.assertIn(f'review: {work[:12]} feat: invoice.txt', out)
        self.assertIn('summary: 1 to review, 0 resolutions, 1 skipped', out)
        code, _, err = self.wb('merged', 'sample', profile=self.stepped)
        self.assertEqual(code, 1)
        self.assertIn('request:sample has a stage not done: its next stage is s1 (doing)', err)
        out = self.ok('step', 'done', 'sample', profile=self.stepped)
        self.assertIn('next: step start sample (s2)', out)
        s1 = self.steps_in(path)['s1']
        self.assertEqual((s1['status'], s1['sha']), ('done', [{'name': 'billing-api', 'sha': work}]))
        self.assertEqual(self.on_remote('feat/sample'), git(path, 'rev-parse', 'HEAD'))
        code, _, err = self.step('done', 'sample')
        self.assertEqual(code, 1)
        self.assertIn('request:sample: no stage started: run step start sample first', err)
        moved = self.move_developer('tax.txt', 'tax\n')
        out = self.ok('step', 'start', 'sample', profile=self.stepped)
        merge = git(path, 'rev-parse', 'HEAD^')
        self.assertIn(f'merged: {path}: origin/developer into feat/sample ({merge[:12]})', out)
        self.assertTrue(helpers.git(path, 'merge-base', '--is-ancestor', moved, 'HEAD', check=False) == '')
        self.assertEqual(self.steps_in(path)['s2']['base'], [{'name': 'billing-api', 'sha': merge}])
        later = self.commit(path, 'total.txt', 'sum\n')
        done = json.loads(self.ok('step', 'range', 'sample', '--json', profile=self.stepped))
        self.assertEqual((done['from'], done['why'], done['head']), (work, 'the stage s1 done', later))
        kinds = [(c['as'], c['title']) for c in done['commits']]
        self.assertIn(('skip', 'chore(requests): step s1 of sample'), kinds)
        self.assertIn(('skip', 'Merge origin/developer into feat/sample'), kinds)
        self.assertEqual(kinds[-1], ('review', 'feat: total.txt'))
        out = self.ok('step', 'done', 'sample', profile=self.stepped)
        self.assertIn('next: /merge', out)
        code, _, err = self.step('done', 'sample')
        self.assertEqual(code, 1)
        self.assertIn('every stage is done', err)
        code, _, err = self.step('start', 'sample')
        self.assertEqual(code, 1)
        self.assertIn('every stage is done', err)
        out = self.ok('merged', 'sample', profile=self.stepped)
        self.assertIn('merged: request:sample recorded in feat/sample', out)

    def test_step_start_prints_the_resolved_lines(self):
        """other edited in to-do in the work branch, moved to doing with another text on developer, the indexes
        merged by the driver: step start completes the merge by the index paths, other kept as developer has it, one
        line saying so, then the step recorded."""
        with open(os.path.join(self.root, '.gitattributes'), 'w', encoding='utf-8') as handle:
            handle.write(f'data/*/index.json merge={helpers.INDEX_DRIVER_NAME}\n')
        git(self.root, 'add', '.gitattributes')
        git(self.root, 'commit', '-q', '-m', 'chore: the driver of the indexes')
        git(self.root, 'push', '-q', 'origin', 'developer')
        path = self.open_sample()
        self.commit(path, 'data/requests/to-do/other.md', '# other of billing-api\n\nThe branch.\n')
        done = helpers.index(self.data, 'move', 'request:other', 'doing', '--start-anyway')
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        with open(os.path.join(self.data, 'requests', 'doing', 'other.md'), 'w', encoding='utf-8') as handle:
            handle.write('# other of billing-api\n\nDeveloper.\n')
        git(self.root, 'add', '-A')
        git(self.root, 'commit', '-q', '-m', 'chore(requests): start other')
        git(self.root, 'push', '-q', 'origin', 'developer')
        out = self.ok('step', 'start', 'sample', profile=self.stepped)
        self.assertIn('resolved: request:other kept as developer has it: data/requests/doing/other.md\n', out)
        merge = git(path, 'rev-parse', 'HEAD^')
        self.assertIn(f'merged: {path}: origin/developer into feat/sample ({merge[:12]}), the files of the items where '
                      'the merged index names them', out)  # fmt: skip
        self.assertIn('chore(requests): step s1 of sample: ', out)
        self.assertEqual(git(path, 'log', '-1', '--format=%s', merge), 'Merge origin/developer into feat/sample')
        self.assertEqual(git(path, 'show', 'HEAD:data/requests/doing/other.md'), '# other of billing-api\n\nDeveloper.')
        self.assertNotIn('data/requests/to-do/other.md', git(path, 'ls-files', 'data/requests'))

    def test_a_conflict_records_nothing(self):
        """developer and the work branch change the same file: step start exits 3 naming it, nothing recorded."""
        path = self.open_sample()
        self.commit(path, 'README.md', '# billing-api of the work\n')
        self.move_developer('README.md', '# billing-api of developer\n')
        code, out, err = self.step('start', 'sample')
        self.assertEqual(code, 3, out + err)
        self.assertIn(f'conflict: {path}: README.md', err)
        self.assertIn('then run step start sample again: nothing was recorded; s1 is recorded then', err)
        self.assertEqual(self.steps_in(path)['s1']['status'], 'to-do')
        self.assertNotIn('step s1', git(path, 'log', '-1', '--format=%s'))

    def test_refusals(self):
        """One step, a path not clean, commits not pushed, a stepless branch, no steps in the profile, --at errors."""
        self.started('other', '--start-anyway', profile=self.stepped)
        self.ok('open', 'feat/other', '--request', 'other', profile=self.stepped)
        code, _, err = self.step('start', 'other')
        self.assertEqual((code, err.strip()), (1, 'refused: request:other runs as one stage, with no step start'))
        path = self.open_sample()
        with open(os.path.join(path, 'draft.txt'), 'w', encoding='utf-8') as handle:
            handle.write('draft\n')
        code, _, err = self.step('start', 'sample')
        self.assertEqual(code, 1)
        self.assertIn(f'refused: {path}: 1 file(s) not committed: commit them first', err)
        os.remove(os.path.join(path, 'draft.txt'))
        hook = os.path.join(path, '.git', 'hooks', 'post-commit')
        os.rename(hook, hook + '.off')
        git(path, 'commit', '-q', '--allow-empty', '-m', 'chore: not pushed')
        os.rename(hook + '.off', hook)
        code, _, err = self.step('start', 'sample')
        self.assertEqual(code, 1)
        self.assertIn(f'refused: {path}: 1 commit(s) not on origin: push them first', err)
        self.assertEqual(self.steps_in(path)['s1']['status'], 'to-do')
        self.assertEqual(self.wb('step', 'start', 'sample')[0], 2)
        for at in ('acme=abc', 'billing-api=', 'one,two', ''):
            self.assertEqual(self.step('done', 'sample', '--at', at)[0], 2, at)
        for action in ('start', 'done', 'range'):
            code, _, err = self.step(action, 'sample', '--request', '')
            self.assertEqual((code, err.strip()), (2, 'error: --request needs a name'))
        self.assertEqual(self.step('fly', 'sample')[0], 2)
        fix = self.write_profile('fix.json', steps=self.WORDS)
        # The put back goes in feat/sample: developer, which got the start before the moves went into the branches,
        # still holds it in doing, so the open of fix/sample starts nothing.
        self.ok('discard', 'sample', profile=fix)
        self.ok('open', 'fix/sample', '--request', 'sample', profile=fix)
        code, _, err = self.step('start', 'sample', profile=fix)
        self.assertEqual(code, 1)
        self.assertIn('fix/sample is a fix branch: it runs with no stages', err)

    def test_a_done_needs_a_settled_path(self):
        """step done with changes not committed, or HEAD on another branch: refused, nothing recorded; with a commit its
        hook left behind: pushed first. A sha alone in --at is the one path's; one that is no commit: refused."""
        path = self.open_sample()
        self.ok('step', 'start', 'sample', profile=self.stepped)
        draft = os.path.join(path, 'draft.txt')
        with open(draft, 'w', encoding='utf-8') as handle:
            handle.write('draft\n')
        code, _, err = self.step('done', 'sample')
        self.assertEqual(code, 1)
        self.assertIn(f'refused: {path}: 1 file(s) not committed: commit them first\nnothing was recorded', err)
        os.remove(draft)
        git(path, 'switch', '-q', '--detach')
        for action in ('start', 'done'):
            code, out, err = self.step(action, 'sample')
            if action == 'start':  # Started already: said before the paths are read.
                self.assertEqual(code, 0, out + err)
                continue
            self.assertEqual(code, 1)
            self.assertIn(f'refused: {path}: HEAD is not on feat/sample: git switch feat/sample first', err)
        git(path, 'switch', '-q', 'feat/sample')
        self.assertEqual(self.steps_in(path)['s1']['status'], 'doing')
        hook = os.path.join(path, '.git', 'hooks', 'post-commit')
        os.rename(hook, hook + '.off')
        git(path, 'commit', '-q', '--allow-empty', '-m', 'chore: not pushed')
        os.rename(hook + '.off', hook)
        left = git(path, 'rev-parse', 'HEAD')
        code, _, err = self.step('done', 'sample', '--at', 'none-such')
        self.assertEqual(code, 1)
        self.assertIn('none-such is not a commit of feat/sample: nothing was recorded', err)
        self.ok('step', 'done', 'sample', '--at', left[:12], profile=self.stepped)
        self.assertEqual(self.steps_in(path)['s1']['sha'], [{'name': 'billing-api', 'sha': left}])
        self.assertEqual(self.on_remote('feat/sample'), git(path, 'rev-parse', 'HEAD'))

    def test_a_start_on_another_branch_is_refused(self):
        """HEAD not on the work branch: refused before anything is merged or recorded."""
        path = self.open_sample()
        git(path, 'switch', '-q', '--detach')
        code, _, err = self.step('start', 'sample')
        self.assertEqual(code, 1)
        self.assertIn(f'refused: {path}: HEAD is not on feat/sample: git switch feat/sample first', err)
        self.assertIn('nothing was merged or recorded', err)

    def test_a_merge_a_hook_refuses_is_left_to_finish(self):
        """The base merges with no conflict and a hook refuses its commit: exit 3 as a conflict, the merge left there,
        nothing recorded; committed by hand, the step starts."""
        path = self.open_sample()
        self.move_developer('tax.txt', 'tax\n')
        hook = os.path.join(path, '.git', 'hooks', 'commit-msg')
        with open(hook, 'w', encoding='utf-8') as handle:
            handle.write('#!/bin/sh\necho "not on a holiday" >&2\nexit 1\n')
        os.chmod(hook, 0o755)
        code, out, err = self.step('start', 'sample')
        self.assertEqual(code, 3, out + err)
        self.assertIn(f'conflict: {path}: in no file; the merge is made and its commit was refused: ', err)
        self.assertIn('not on a holiday', err)
        self.assertIn('run step start sample again: nothing was recorded', err)
        self.assertEqual(self.steps_in(path)['s1']['status'], 'to-do')
        os.remove(hook)
        git(path, 'commit', '-q', '--no-edit')
        self.ok('step', 'start', 'sample', profile=self.stepped)
        self.assertEqual(self.steps_in(path)['s1']['status'], 'doing')

    def test_a_range_reads_the_remote(self):
        """step range fetches the base first: a remote that cannot be read, or a path that records no base, is refused
        with its reason."""
        path = self.open_sample()
        url = git(path, 'remote', 'get-url', 'origin')
        git(path, 'remote', 'set-url', 'origin', os.path.join(self.base, 'gone.git'))
        code, out, err = self.step('range', 'sample')
        self.assertEqual((code, out), (1, ''))
        self.assertIn(f'{path}: origin could not be fetched: fatal: ', err)
        git(path, 'remote', 'set-url', 'origin', url)
        out = self.ok('step', 'range', 'sample', profile=self.stepped)
        self.assertIn('(the merge base with origin/developer)', out)

    def test_the_request_of_a_step(self):
        """--request names the request, the one the work links or another; a work that links none, none given: a usage
        error."""
        path = self.open_sample()
        code, _, err = self.step('start', 'sample', '--request', 'other')
        self.assertEqual((code, err.strip()), (1, 'refused: request:other runs as one stage, with no step start'))
        self.ok('open', 'feat/loose', profile=self.stepped)
        code, _, err = self.step('start', 'loose')
        self.assertEqual((code, err.strip()),
                         (2, 'error: the work loose records no request: name it with --request <name>'))  # fmt: skip
        self.assertEqual(self.steps_in(path)['s1']['status'], 'to-do')

    def test_a_data_root_of_its_own(self):
        """step start and done are transition commits of the data repository; a new branch after a start over puts
        back the steps done whose sha it lacks."""
        own = os.path.join(self.base, 'acme-data')
        git(self.base, 'init', '-q', '-b', 'main', own)
        self.add_requests(own)
        self.with_steps(own)
        git(own, 'add', '-A')
        git(own, 'commit', '-q', '-m', 'chore: the requests')
        profile = self.write_profile('own.json', steps=self.WORDS, data_root={
            'in': 'own', 'repository': '../acme-data', 'path': '.', 'branch': 'main', 'remote': None})  # fmt: skip
        self.started('sample', profile=profile)
        self.ok('open', 'feat/sample', '--request', 'sample', profile=profile)
        path = self.path_of('sample')
        out = self.ok('step', 'start', 'sample', profile=profile)
        self.assertIn('chore(requests): step s1 of sample: ', out)
        self.assertIn('committed, not pushed (no remote)', out)
        self.assertEqual(git(own, 'log', '-1', '--format=%s'), 'chore(requests): step s1 of sample')
        work = self.commit(path, 'invoice.txt', 'total\n')
        self.ok('step', 'done', 'sample', profile=profile)
        self.assertIn(f'- sha=[{{"name":"billing-api","sha":"{work}"}}]', git(own, 'log', '-1', '--format=%b'))
        self.ok('start-over', 'sample', profile=profile)
        out = self.ok('open', 'feat/sample', '--request', 'sample', profile=profile)
        self.assertIn('chore(requests): reset steps of sample', out)
        index = json.loads(git(own, 'show', 'main:requests/index.json'))
        steps = next(i for i in index['items'] if i['name'] == 'sample')['steps']
        self.assertEqual(steps[0], {'id': 's1', 'status': 'to-do'})

    def test_a_step_record_left_unpushed_is_never_pushed(self):
        """A data root of its own with a remote: a step record a stopped run committed and never pushed is never
        pushed by the next transition."""
        own, own_origin = self.repo('acme-data', permanents=('developer',))
        self.add_requests(own)
        self.with_steps(own)
        git(own, 'add', '-A')
        git(own, 'commit', '-q', '-m', 'chore: the requests')
        git(own, 'push', '-q', 'origin', 'developer')
        profile = self.write_profile('own.json', steps=self.WORDS, data_root={
            'in': 'own', 'repository': '../acme-data', 'path': '.', 'branch': 'developer',
            'remote': 'origin'})  # fmt: skip
        self.started('sample', profile=profile)
        before = git(own_origin, 'rev-parse', 'developer')
        done = helpers.index(own, 'set', 'request:sample', '--step', 's1', 'status=doing')
        self.assertEqual(done.returncode, 0, done.stderr)
        git(own, 'add', '-A')
        git(own, 'commit', '-q', '-m', 'chore(requests): step s1 of sample', '-m', '- status=doing')
        left = git(own, 'rev-parse', 'HEAD')
        code, out, err = self.wb('drop', 'other', '--reason', 'replaced', profile=profile)
        self.assertEqual(code, 0, out + err)
        assert_left_alone(self, own, own_origin, left, before, 'chore(requests): drop other', err)

    def test_a_record_with_another_change_waiting(self):
        """A data root of its own where the entry of other and the file of sample have changes not committed: step
        start and step done each make one commit of the entry of sample alone, pushed from the temporary clone; the
        checkout stays as it was, the two changes on disk, one attention line naming them; run again, neither commits
        anything."""
        own, own_origin = self.repo('acme-data', permanents=('developer',))
        self.add_requests(own)
        self.with_steps(own)
        git(own, 'add', '-A')
        git(own, 'commit', '-q', '-m', 'chore: the requests')
        git(own, 'push', '-q', 'origin', 'developer')
        profile = self.write_profile('own.json', steps=self.WORDS, data_root={
            'in': 'own', 'repository': '../acme-data', 'path': '.', 'branch': 'developer',
            'remote': 'origin'})  # fmt: skip
        self.started('sample', profile=profile)
        self.ok('open', 'feat/sample', '--request', 'sample', profile=profile)
        self.assertEqual(helpers.index(own, 'set', 'request:other', 'note=mine').returncode, 0)
        with open(os.path.join(own, 'requests', 'doing', 'sample.md'), 'a', encoding='utf-8') as handle:
            handle.write('Mine.\n')
        with open(os.path.join(own, 'requests', 'index.json'), encoding='utf-8') as handle:
            here = (git(own, 'rev-parse', 'HEAD'), git(own, 'status', '--porcelain'), handle.read())
        for command, state in (('start', 'doing'), ('done', 'done')):
            before = git(own_origin, 'rev-parse', 'developer')
            code, out, err = self.step(command, 'sample', profile=profile)
            self.assertEqual(code, 0, out + err)
            sha = git(own_origin, 'rev-parse', 'developer')
            self.assertEqual(git(own_origin, 'rev-parse', 'developer^'), before)
            self.assertEqual(git(own_origin, 'show', '--name-only', '--format=', 'developer'), 'requests/index.json')
            text = git(own_origin, 'show', 'developer:requests/index.json')
            items = {i['name']: i for i in json.loads(text)['items']}
            self.assertEqual(items['sample']['steps'][0]['status'], state)
            self.assertNotIn('note', items['other'])
            self.assertIn(stays_line(own, left='requests/doing/sample.md, requests/index.json'), err)
            with open(os.path.join(own, 'requests', 'index.json'), encoding='utf-8') as handle:
                self.assertEqual((git(own, 'rev-parse', 'HEAD'), git(own, 'status', '--porcelain'), handle.read()),
                                 here)  # fmt: skip
            code, out, err = self.step(command, 'sample', profile=profile)
            self.assertEqual(code, 0 if command == 'start' else 1, out + err)
            self.assertEqual(git(own_origin, 'rev-parse', 'developer'), sha)


class OwnBranchTest(EntryCase):
    """The branch of a data root in a repository of its own: the profile's, or the one checked out when it names
    none."""

    def setUp(self):
        """The data repository acme-data on trunk with its bare origin, the requests committed there and pushed."""
        super().setUp()
        self.own, self.own_origin = self.repo('acme-data', permanents=('developer',))
        git(self.own, 'switch', '-q', '-c', 'trunk')
        self.add_requests(self.own)
        git(self.own, 'add', '-A')
        git(self.own, 'commit', '-q', '-m', 'chore: the requests')
        git(self.own, 'push', '-q', 'origin', 'trunk')

    def profile_of(self, **more):
        """A profile naming the data repository, with the fields given in its data_root."""
        return self.write_profile('own.json', data_root={'in': 'own', 'repository': '../acme-data', 'path': '.',
                                                         **more})  # fmt: skip

    def heads(self):
        """HEAD of the data repository, its status, and origin's branches."""
        return (git(self.own, 'rev-parse', 'HEAD'), git(self.own, 'status', '--porcelain'),
                git(self.own_origin, 'for-each-ref', '--format=%(refname) %(objectname)'))  # fmt: skip

    def test_the_branch_checked_out(self):
        """No branch in the profile: a start commits on trunk, the branch checked out, and pushes it; with no remote,
        the commit stays there."""
        profile = self.profile_of(remote='origin')
        self.assertIn('would commit chore(requests): start sample on origin/trunk',
                      self.ok('start', 'sample', profile=profile, dry_run=True))  # fmt: skip
        developer = git(self.own_origin, 'rev-parse', 'developer')
        self.assertIn(' pushed', self.ok('start', 'sample', profile=profile))
        self.assertEqual(git(self.own_origin, 'log', '-1', '--format=%s', 'trunk'), 'chore(requests): start sample')
        self.assertEqual(git(self.own_origin, 'rev-parse', 'trunk'), git(self.own, 'rev-parse', 'trunk'))
        self.assertEqual(git(self.own_origin, 'rev-parse', 'developer'), developer)
        out = self.ok('drop', 'other', profile=self.profile_of())
        self.assertIn('committed, not pushed (no remote)', out)
        self.assertEqual(git(self.own, 'log', '-1', '--format=%s', 'trunk'), 'chore(requests): drop other')

    def test_a_repository_without_the_remote_named(self):
        """The profile names origin and the repository has no remote of that name: a dry run, a start, a step set and a
        drop as with no remote, each commit staying local, exit 0, one attention line."""
        self.index_steps_of_sample()
        origin = git(self.own_origin, 'rev-parse', 'trunk')
        git(self.own, 'remote', 'remove', 'origin')
        for more in ({}, {'branch': 'trunk'}):
            profile = self.profile_of(remote='origin', **more)
            commands = ((('drop', 'other'), 'chore(requests): drop other'),) if more else (
                (('start', 'sample'), 'chore(requests): start sample'),
                (('index', 'set', 'sample', '--step', 's1', 'status=doing'), 'chore(requests): step s1 of sample'),
            )  # fmt: skip
            for words, title in commands:
                if words[0] != 'index':
                    out = self.ok(*words, profile=profile, dry_run=True)
                    self.assertIn(f'would commit {title} on trunk', out)
                code, out, err = self.wb(*words, profile=profile)
                self.assertEqual(code, 0, out + err)
                sha = git(self.own, 'rev-parse', 'trunk')
                self.assertEqual(git(self.own, 'log', '-1', '--format=%s', 'trunk'), title)
                self.assertIn(f'{title}: {sha[:12]} committed, not pushed (no remote)', out)
                self.assertEqual([line for line in err.splitlines() if line.startswith('attention: ')],
                                 ['attention: acme-data has no remote origin: the commit stays local'])  # fmt: skip
        self.assertEqual(git(self.own_origin, 'rev-parse', 'trunk'), origin)

    def test_a_remote_that_cannot_be_reached_is_there(self):
        """The remote named is there and cannot be reached: a start is refused, nothing changed, never taken as a
        repository with no remote."""
        head = git(self.own, 'rev-parse', 'HEAD')
        os.rename(self.own_origin, f'{self.own_origin}.away')
        code, out, err = self.wb('start', 'sample', profile=self.profile_of(remote='origin'))
        self.assertEqual(code, 1, out + err)
        self.assertIn('could not fetch origin/trunk of', err)
        self.assertIn('nothing was changed', err)
        self.assertNotIn('no remote', out + err)
        self.assertEqual((git(self.own, 'rev-parse', 'HEAD'), git(self.own, 'status', '--porcelain')), (head, ''))

    def test_a_detached_head_is_refused(self):
        """No branch in the profile and a detached HEAD: a start and a step set refused, nothing changed."""
        git(self.own, 'switch', '-q', '--detach')
        before = self.heads()
        profile = self.profile_of(remote='origin')
        for words in (('start', 'sample'), ('index', 'set', 'request:sample', '--step', 's1', 'status=doing')):
            for dry_run in (False, True):
                code, _, err = self.wb(*words, profile=profile, dry_run=dry_run)
                self.assertEqual(code, 1, err)
                self.assertIn('is on a detached HEAD, and the profile names no data_root branch', err)
                self.assertEqual(self.heads(), before)

    def test_a_detached_head_stops_a_step_start_and_a_start_over_first(self):
        """The same with a work open: a step start merges nothing and a start over, of a request it would write its
        line in, deletes nothing."""
        with open(os.path.join(self.own, 'requests', 'to-do', 'sample.md'), 'a', encoding='utf-8') as handle:
            handle.write('\n## Stopped — s1 — 2026-01-02\n\nAt the tax.\n')
        self.index_steps_of_sample()
        profile = self.write_profile('own.json', steps=StepsTest.WORDS, data_root={
            'in': 'own', 'repository': '../acme-data', 'path': '.', 'remote': 'origin'})  # fmt: skip
        self.started('sample', profile=profile)
        self.ok('open', 'feat/sample', '--request', 'sample', profile=profile)
        path = self.path_of('sample')
        self.commit(self.root, 'tax.txt', 'tax\n')
        git(self.root, 'push', '-q', 'origin', 'developer')
        git(self.own, 'switch', '-q', '--detach')
        head, remote = git(path, 'rev-parse', 'HEAD'), self.on_remote('feat/sample')
        for words in (('step', 'start', 'sample'), ('start-over', 'sample')):
            code, _, err = self.wb(*words, profile=profile)
            self.assertEqual(code, 1, err)
            self.assertIn('is on a detached HEAD', err)
            self.assertEqual((git(path, 'rev-parse', 'HEAD'), self.on_remote('feat/sample')), (head, remote))

    def index_steps_of_sample(self):
        """Gives sample two steps to do, committed and pushed on trunk."""
        done = helpers.index(self.own, 'set', 'request:sample',
                             'steps=[{"id": "s1", "status": "to-do"}, {"id": "s2", "status": "to-do"}]')  # fmt: skip
        self.assertEqual(done.returncode, 0, done.stderr)
        git(self.own, 'commit', '-q', '-a', '-m', 'chore: the steps')
        git(self.own, 'push', '-q', 'origin', 'trunk')

    def test_a_branch_named_is_as_before(self):
        """The profile names developer and trunk is checked out: refused; a data root in the work repository still
        names its branch (exit 2)."""
        before = self.heads()
        code, _, err = self.wb('start', 'sample', profile=self.profile_of(branch='developer', remote='origin'))
        self.assertEqual(code, 1, err)
        self.assertIn('the repository is on trunk, not developer', err)
        self.assertEqual(self.heads(), before)
        bad = self.write_profile('bad.json', data_root={'in': 'work', 'path': 'data'})
        code, _, err = self.wb('status', profile=bad)
        self.assertEqual(code, 2, err)
        self.assertIn('the profile data_root needs path (a string) and branch', err)


class ProgramArgvTest(EntryCase):
    """The programs of the profile given as lists, the argv each is started with, and {root} and {profile} in every
    argv of the profile. The launchers are in a folder of the root, and the profile in a file, with a blank in their
    names."""

    KIT = 'tool kit'

    def setUp(self):
        """The launchers flow, index and record committed in the root's folder KIT, the index merged by its driver."""
        super().setUp()
        self.log = os.path.join(self.base, 'calls.log')
        kit = os.path.join(self.root, self.KIT)
        for name, program in (('flow', helpers.GIT_FLOW), ('index', helpers.INDEX_PY), ('record', helpers.RUN_RECORD)):
            helpers.launcher(kit, name, program, self.log)
        with open(os.path.join(self.root, '.gitattributes'), 'w', encoding='utf-8') as handle:
            handle.write(f'data/requests/index.json merge={helpers.INDEX_DRIVER_NAME}\n')
        self.publish('chore: the programs')
        self.listed = self.programs('flow profile.json', lambda name: [
            'python3', '-I', '-B', f'{{root}}/{self.KIT}/{name}.py', '--profile', '{profile}'])  # fmt: skip

    def publish(self, message):
        """Commits everything in the root and pushes developer."""
        git(self.root, 'add', '-A')
        git(self.root, 'commit', '-q', '-m', message)
        git(self.root, 'push', '-q', 'origin', 'developer')

    def programs(self, file, given, **changes):
        """A profile whose git_flow, index_py and run_record are given(<launcher's name>); returns its path."""
        programs = {'git_flow': given('flow'), 'index_py': given('index'), 'run_record': given('record'),
                    'guard_bash': helpers.GUARD_BASH, 'index_driver_lib': helpers.INDEX_DRIVER_LIB}  # fmt: skip
        return self.write_profile(file, programs=programs, steps=StepsTest.WORDS, **changes)

    def give_steps(self, name, *ids):
        """Gives request:<name> steps in to-do in the root's index and publishes them."""
        value = json.dumps([{'id': i, 'status': 'to-do'} for i in ids])
        done = helpers.index(self.data, 'set', f'request:{name}', f'steps={value}')
        self.assertEqual(done.returncode, 0, done.stderr)
        self.publish(f'chore: the steps of {name}')

    def given(self, name):
        """The arguments, after --profile <the profile>, of the calls of a launcher since the last look, each checked
        to start with that pair; the log is emptied."""
        found = helpers.calls(self.log)
        for call in found:
            self.assertEqual(call[1:3], ['--profile', self.listed], call)
        return [call[3:] for call in found if call[0] == name]

    def test_lists_in_open_a_commit_index_step_start_and_run(self):
        """Each command, and the hooks of a commit, start the programs with --profile <the profile's absolute path>
        before the component's arguments."""
        self.give_steps('sample', 's1', 's2')
        self.started('sample', profile=self.listed)
        self.given('index')
        self.ok('open', 'feat/sample', '--request', 'sample', profile=self.listed)
        path = self.path_of('sample')
        self.assertIn(['check-create', '--by', 'open', '--kind', 'project', 'feat/sample'], self.given('flow'))
        sha = self.commit(path, 'invoice.txt', 'total\n')
        self.assertEqual(self.on_remote('feat/sample'), sha)
        self.assertLessEqual({'check-commit', 'check-push'}, {call[0] for call in self.given('flow')})
        self.ok('index', 'show', 'request:sample', '--json', profile=self.listed)
        self.assertEqual(self.given('index'), [['--root', self.data, '--config', helpers.INDEX_CONFIG, 'show',
                                                'request:sample', '--json']])  # fmt: skip
        self.ok('step', 'start', 'sample', profile=self.listed)
        self.assertTrue(any('--step' in call and 's1' in call for call in self.given('index')))
        self.ok('run', 'sample', '--', 'ls', profile=self.listed)
        recorded = self.given('record')
        self.assertEqual([call[0] for call in recorded], ['init', 'run'])
        self.assertEqual(recorded[1][-2:], ['--', 'ls'])

    def test_git_runs_the_merge_driver_of_a_list(self):
        """open writes the driver of the index as the argv, each word quoted; a merge of two changed indexes runs it
        with git's four files."""
        self.give_steps('sample', 's1', 's2')
        self.started('sample', profile=self.listed)
        self.ok('open', 'feat/sample', '--request', 'sample', profile=self.listed)
        path = self.path_of('sample')
        line = git(path, 'config', '--local', f'merge.{helpers.INDEX_DRIVER_NAME}.driver')
        self.assertEqual(line, f"python3 -I -B '{self.root}/{self.KIT}/index.py' --profile '{self.listed}' "
                               'merge-driver %O %A %B %P')  # fmt: skip
        self.ok('step', 'start', 'sample', profile=self.listed)
        self.give_steps('other', 'o1')
        git(path, 'fetch', '-q', 'origin')
        self.given('index')
        self.wb('run', 'sample', '--', 'git', 'merge', '--no-edit', '-m', 'merge developer', 'origin/developer',
                profile=self.listed)  # fmt: skip
        merges = [call for call in self.given('index') if call[0] == 'merge-driver']
        self.assertEqual([(len(call), call[-1]) for call in merges], [(5, 'data/requests/index.json')])

    def test_the_same_programs_as_paths(self):
        """The same launchers given as paths: started with the component's arguments alone, the merge driver written
        by the library as before."""
        paths = self.programs('paths.json', lambda name: f'{self.KIT}/{name}.py')
        self.ok('open', BRANCH, profile=paths)
        path = self.path_of()
        line = git(path, 'config', '--local', f'merge.{helpers.INDEX_DRIVER_NAME}.driver')
        self.assertEqual(line, f"python3 -I -B '{self.root}/{self.KIT}/index.py' merge-driver %O %A %B")
        self.commit(path, 'invoice.txt', 'total\n')
        self.ok('run', 'invoice-total', '--', 'ls', profile=paths)
        self.ok('index', 'show', 'request:sample', '--json', profile=paths)
        found = helpers.calls(self.log)
        self.assertEqual({call[0] for call in found}, {'flow', 'record', 'index'})
        self.assertFalse(any('--profile' in call for call in found), found)

    def test_merged_runs_the_index_file_of_the_path(self):
        """An index program whose file lies in the root: merged runs the path's own copy of that file, with the other
        words of the list as they are."""
        self.started('sample', profile=self.listed)
        self.ok('open', 'feat/sample', '--request', 'sample', profile=self.listed)
        with open(os.path.join(self.root, self.KIT, 'index.py'), 'w', encoding='utf-8') as handle:
            handle.write('import sys\nsys.exit(9)\n')
        self.given('index')
        self.ok('merged', 'sample', profile=self.listed)
        self.assertTrue(any('move' in call for call in self.given('index')))
        done = helpers.index(os.path.join(self.path_of('sample'), 'data'), 'show', 'request:sample', '--json')
        self.assertEqual(json.loads(done.stdout)['item']['status'], 'dev')

    def test_the_names_in_every_argv(self):
        """{profile} and {root} replaced in the scanner, a point, the program of the locks and index_args, anywhere in
        a word; an unknown {name} stays."""
        said = os.path.join(self.base, 'said')
        tell = self.script('tell all.sh', f'echo "$5: $1 $2 $3" >> "{said}"; exit "$4"')
        words = ['{profile}', '--in={root}/x', '{name}']
        profile = self.write_profile(
            'names profile.json', scanner=['bash', tell, *words, '0', 'scan'],
            points={'after_open': ['../tell all.sh', *words, '0', 'point']},
            locks={'env': 'BILLING_API_TEST_SESSION', 'program': ['{root}/../tell all.sh', *words, '1', 'lock']},
            index_args=['--group', '{root}'],
        )  # fmt: skip
        line = f'{profile} --in={self.root}/x {{name}}'
        self.ok('open', BRANCH, profile=profile)
        self.commit(self.path_of(), 'invoice.txt', 'total\n')
        self.ok('leave', 'invoice-total', 'HEAD', '--not', 'origin/developer', profile=profile)
        with open(said, encoding='utf-8') as handle:
            self.assertEqual(set(handle.read().splitlines()), {f'{who}: {line}' for who in ('lock', 'point', 'scan')})
        self.assertIn(f'--group {self.root} next', self.ok('index', 'next', profile=profile, dry_run=True))

    def test_a_wrong_list_is_a_usage_error(self):
        """An empty list, a word that is no text and a program that does not exist: exit 2 naming the field, nothing
        created; the driver library takes no list."""
        programs = {'git_flow': helpers.GIT_FLOW, 'guard_bash': helpers.GUARD_BASH, 'run_record': helpers.RUN_RECORD,
                    'index_py': helpers.INDEX_PY}  # fmt: skip
        wrong = ([], ['python3', 7], [''], ['python3', '-I', '{root}/none.py', '--profile', '{profile}'], ['bin/none'])
        for name in ('git_flow', 'guard_bash', 'run_record', 'index_py', 'session_names'):
            for value in wrong:
                profile = self.write_profile('bad.json', programs={**programs, name: value})
                code, out, err = self.wb('open', BRANCH, profile=profile)
                self.assertEqual((code, out), (2, ''), (name, value))
                self.assertTrue(err.startswith(f'error: the profile programs {name} '), err)
        lib = [helpers.INDEX_DRIVER_LIB]
        code, _, err = self.wb('open', BRANCH, profile=self.write_profile(
            'bad.json', programs={**programs, 'index_driver_lib': lib}))  # fmt: skip
        self.assertEqual(code, 2)
        self.assertIn('error: the profile programs index_driver_lib is a path', err)
        self.assertFalse(os.path.exists(self.works))
        self.assertEqual(self.on_remote(), '')
