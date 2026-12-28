"""Tests of the command line on what may lose, publish or hide the work of somebody, run by its path on throwaway
repositories with a bare origin (entry_support.py). What is pushed: every transition commit scanned first, commits a
person made in the data repository and did not push, and a remote that cannot be read or declines the push. Invented
data only (billing-api)."""

import os

import helpers
from entry_support import OwnCase, assert_left_alone, stays_line
from helpers import git


class PushScanTest(OwnCase):
    """Every transition commit pushed is scanned for secrets first with the profile's scanner, merged and the steps
    included: a scan that refuses undoes it, nothing pushed, the checkout as it was."""

    def test_each_pushed_commit_is_scanned_first(self):
        """A scanner that refuses every range: start, drop, archive, merged, repair, set steps= and a step each refused
        naming the scan, nothing pushed or changed."""
        profile = self.with_work()
        refusing = self.profile_of('refusing.json', scanner=[self.script('refuse.sh', 'echo "scan: refused"; exit 1')],
                                   steps={'statuses': ['to-do', 'doing', 'done'], 'unit': 'stage', 'merge': '/merge',
                                          'stepless': []})  # fmt: skip
        steps = 'steps=[{"id": "s1", "status": "to-do"}]'
        for words in (('start', 'other', '--start-anyway'), ('drop', 'other'), ('archive',), ('merged', 'sample'),
                      ('repair', 'late', '--reason', 'r'), ('index', 'set', 'sample', steps), None,
                      ('index', 'set', 'sample', '--step', 's1', 'status=doing')):  # fmt: skip
            if words is None:
                self.ok('index', 'set', 'sample', steps, profile=profile)
                continue
            with self.subTest(words=words):
                before = self.state()
                code, out, err = self.wb(*words, profile=refusing)
                self.assertEqual(code, 1, out + err)
                self.assertIn('a secret in the commits that would leave', err)
                self.assertIn('scan: refused', err)
                self.assertIn('nothing was committed or pushed', err)
                self.assertEqual(self.state(), before)


class HandCommitsTest(OwnCase):
    """Commits a person made in the data repository and did not push: no transition pushes them, nor sits on them; each
    is made on origin's branch as it is, and the checkout stays as it was, one attention line naming the commits."""

    def assert_alone(self, words, title, profile=None):
        """A note committed by hand, then the command: exit 0, the transition alone on origin's developer, the note
        never pushed, the checkout on the note, the attention line said."""
        before = git(self.own_origin, 'rev-parse', 'developer')
        note = self.note(f'before {title}\n')
        code, out, err = self.wb(*words, profile=profile or self.own_profile)
        self.assertEqual(code, 0, out + err)
        assert_left_alone(self, self.own, self.own_origin, note, before, title, err)
        self.assertNotIn('with a commit it sits on', out)
        self.assertNotIn('notes.txt', git(self.own_origin, 'ls-tree', '-r', '--name-only', 'developer'))

    def test_no_transition_pushes_them(self):
        """start, open --request, merged, repair, drop and archive, each with one commit made by hand ahead."""
        profile = self.with_work()
        self.by_hand('tax')
        self.by_hand('gone')
        self.save('chore: tax and gone')
        git(self.own, 'push', '-q', 'origin', 'developer')
        self.assert_alone(('start', 'tax'), 'chore(requests): start tax', profile)
        opened = ('open', 'feat/other', '--request', 'other', '--start-anyway')
        self.assert_alone(opened, 'chore(requests): start other', profile)
        self.assert_alone(('merged', 'sample'), 'chore(requests): merged sample into developer', profile)
        self.assert_alone(('repair', 'late', '--reason', 's2 left'), 'chore(requests): repair late', profile)
        self.assert_alone(('drop', 'gone'), 'chore(requests): drop gone', profile)
        self.assert_alone(('archive',), 'chore(archive): archive 2 requests and 0 plans', profile)

    def test_a_step_command_never_pushes_them_either(self):
        """An index command that changes the steps: the same."""
        self.index_in('set', 'request:sample', 'steps=[{"id": "s1", "status": "to-do"}]')
        self.save('chore: the steps')
        git(self.own, 'push', '-q', 'origin', 'developer')
        self.started('sample', profile=self.own_profile)
        self.assert_alone(('index', 'set', 'sample', '--step', 's1', 'status=doing'),
                          'chore(requests): step s1 of sample')  # fmt: skip
        self.assert_alone(('index', 'set', 'sample', 'steps=[{"id": "s1", "status": "doing"}, {"id": "s2", '
                           '"status": "to-do"}]'), 'chore(requests): steps of sample')  # fmt: skip

    def test_an_item_of_a_local_commit_alone_is_refused(self):
        """A request committed here and never pushed: origin's branch lacks it, so a start and a drop of it are
        refused naming that branch, nothing changed, nothing pushed; a start and an open --request name the push, the
        open before any path opens."""
        self.by_hand('invoice-total')
        self.save('docs: a request')
        for words in (('start', 'invoice-total'), ('drop', 'invoice-total')):
            with self.subTest(words=words):
                err = self.refused(*words, said=['request:invoice-total', 'origin/developer'])
                self.assertNotIn('pushed: ', err)
        said = (
            f'request:invoice-total is in the checkout of {self.own} only, not on origin/developer (a commit not '
            f'pushed): push it first (git -C {self.own} push origin developer), then run it again'
        )
        self.refused('start', 'invoice-total', said=[f'{said}; nothing was changed'])
        before = self.state()
        code, out, err = self.wb('open', 'feat/invoice-total', '--request', 'invoice-total', profile=self.own_profile)
        self.assertEqual(code, 1, out + err)
        self.assertIn(f'{said}; nothing was created', err)
        self.assertFalse(os.path.exists(os.path.join(self.works, 'invoice-total')))
        self.assertEqual(self.on_remote('feat/invoice-total'), '')
        self.assertEqual(self.state(), before)

    def test_nothing_to_move(self):
        """Nothing to archive, or a merge recorded already, with a commit made by hand ahead: exit 0, nothing pushed,
        no attention line, the checkout as it was."""
        self.started('sample', profile=self.own_profile)
        self.ok('open', 'feat/sample', '--request', 'sample', profile=self.own_profile)
        self.ok('merged', 'sample', profile=self.own_profile)
        self.note()
        before = self.state()
        for words in (('archive',), ('merged', 'sample')):
            code, out, err = self.wb(*words, profile=self.own_profile)
            self.assertEqual(code, 0, out + err)
            self.assertNotIn('attention: ', err)
            self.assertEqual(self.state(), before)

    def test_a_secret_in_one_of_them_is_never_read(self):
        """A key in the commit made by hand: it never leaves, so it refuses nothing; the start goes alone."""
        before = git(self.own_origin, 'rev-parse', 'developer')
        note = self.note('AKIA0000\n')
        code, out, err = self.wb('start', 'sample', profile=self.own_profile)
        self.assertEqual(code, 0, out + err)
        assert_left_alone(self, self.own, self.own_origin, note, before, 'chore(requests): start sample', err)
        self.assertNotIn('AKIA', git(self.own_origin, 'log', '-p', 'developer'))

    def test_the_refusal_of_the_operation_is_the_one_said(self):
        """An unknown name and a promoted plan: their own refusals, no word of the commits made by hand."""
        self.write(os.path.join(self.own, 'plans', 'planning', 'p.md'), '# p\n')
        self.index_in('add', 'plan', 'p')
        self.index_in('move', 'plan:p', 'promoted')
        self.save('docs: a plan')
        git(self.own, 'push', '-q', 'origin', 'developer')
        self.note()
        for words, said in ((('drop', 'none'), 'request:none cannot be dropped'),
                            (('drop', 'plan:p'), 'plan:p is promoted')):  # fmt: skip
            err = self.refused(*words, said=[said])
            self.assertNotIn('not a transition', err)
            self.assertNotIn('holds commits its remote lacks', err)


class FailedPushTest(OwnCase):
    """A data root of its own: every transition is pushed from a temporary clone of its remote, so a remote that cannot
    be read, or that declines the push, refuses the command and nothing changes; no commit stays waiting. Inside the
    work repository the move is a commit of the work branch, refused the same way."""

    def reach(self, there):
        """Takes the data repository's origin away, or puts it back."""
        away = f'{self.own_origin}.away'
        os.rename(*((away, self.own_origin) if there else (self.own_origin, away)))

    def accept(self, yes, origin=None):
        """Has a bare origin, the data repository's by default, decline every push, or take them again."""
        hook = os.path.join(origin or self.own_origin, 'hooks', 'pre-receive')
        if yes:
            os.remove(hook)
            return
        self.write(hook, '#!/bin/sh\necho "not today" >&2\necho "ask acme" >&2\nexit 1\n')
        os.chmod(hook, 0o755)

    def other(self):
        """Another clone of the data repository, of the same folder name: the paths of an index begin with it."""
        path = os.path.join(self.base, 'elsewhere', 'acme-data')
        if not os.path.isdir(path):
            git(self.base, 'clone', '-q', '-b', 'developer', self.own_origin, path)
        return path

    def elsewhere(self, name='moved.txt', text='moved elsewhere\n'):
        """A commit pushed to origin's developer from another clone, one file in it."""
        other = self.other()
        git(other, 'pull', '-q', '--ff-only', 'origin', 'developer')
        self.write(os.path.join(other, name), text)
        git(other, 'add', '-A')
        git(other, 'commit', '-q', '-m', 'moved elsewhere')
        git(other, 'push', '-q', 'origin', 'developer')

    def local_state(self):
        """HEAD, the status and the text of every file of the data repository (its origin not read: it may be away)."""
        files = {}
        for folder, dirs, names in os.walk(self.own):
            dirs[:] = [d for d in dirs if d != '.git']
            for name in names:
                with open(os.path.join(folder, name), encoding='utf-8') as handle:
                    files[os.path.join(folder, name)] = handle.read()
        return git(self.own, 'rev-parse', 'HEAD'), git(self.own, 'status', '--porcelain'), files

    def assert_each_refuses(self, profile, said):
        """start, drop, archive, merged, discard and repair: each exit 1 with said, the data repository as it was, the
        work still there, no temporary clone left."""
        for words in (('start', 'other', '--start-anyway'), ('drop', 'other'), ('archive',), ('merged', 'sample'),
                      ('discard', 'sample'), ('repair', 'late', '--reason', 'a step left')):  # fmt: skip
            with self.subTest(words=words):
                before = self.local_state()
                code, out, err = self.wb(*words, profile=profile)
                self.assertEqual(code, 1, out + err)
                self.assertIn(said, err)
                self.assertEqual(self.local_state(), before)
                self.assertNotIn('the commit stays local', err)
                self.assertTrue(os.path.isdir(self.path_of('sample')))
                self.assertEqual([n for n in os.listdir(os.path.join(self.own, '.git'))
                                  if n.startswith('workbranch-moves.')], [])  # fmt: skip

    def test_each_command_with_the_remote_away(self):
        """The remote cannot be read: every transition refused before anything is made."""
        profile = self.with_work()
        there = git(self.own_origin, 'rev-parse', 'developer')
        self.reach(False)
        try:
            self.assert_each_refuses(profile, 'could not fetch origin/developer of')
        finally:
            self.reach(True)
        self.assertEqual(git(self.own_origin, 'rev-parse', 'developer'), there)

    def test_each_command_the_remote_declines(self):
        """The remote declines the push: refused with what it said, rolled back, nothing pushed; taken again, the
        same command goes."""
        profile = self.with_work()
        there = git(self.own_origin, 'rev-parse', 'developer')
        self.accept(False)
        self.assert_each_refuses(profile, 'was refused (not today): rolled back; nothing was pushed')
        self.assertEqual(git(self.own_origin, 'rev-parse', 'developer'), there)
        self.accept(True)
        self.ok('drop', 'other', profile=profile)
        self.assertEqual(self.own_status('other'), 'dropped')

    def test_a_refused_push_still_says_what_was_made(self):
        """The remote declining the push of a drop --by and of an archive: exit 1, nothing pushed, and what the
        operation made before it was undone still said: the item dropped and the references moved to the substitute,
        the items archived."""
        profile = self.with_work()
        self.by_hand('gone')
        self.index_in('set', 'request:other', 'after={"gone": "required"}')
        self.save('chore: gone')
        git(self.own, 'push', '-q', 'origin', 'developer')
        self.accept(False)
        code, out, err = self.wb('drop', 'gone', '--by', 'sample', profile=profile)
        self.assertEqual(code, 1, out + err)
        self.assertIn('was refused (not today): rolled back; nothing was pushed', err)
        self.assertRegex(out, r'(moved|dropped): request:gone to-do -> dropped')
        self.assertIn('moved: request:other after gone -> sample', out)
        code, out, err = self.wb('archive', profile=profile)
        self.assertEqual(code, 1, out + err)
        self.assertRegex(out, r'moved: request:shipped main -> archived')
        self.assertEqual(self.own_status('gone'), 'to-do')

    def test_behind_with_nothing_of_its_own(self):
        """origin holds a commit the branch lacks: brought in, the transition on top, pushed; a step command too."""
        before = git(self.own, 'rev-parse', 'HEAD')
        self.elsewhere()
        code, out, err = self.wb('start', 'sample', profile=self.own_profile)
        self.assertEqual((code, 'attention' in err), (0, False), out + err)
        self.assertEqual(self.subjects(before), ['moved elsewhere', 'chore(requests): start sample'])
        self.ok('index', 'set', 'sample', 'steps=[{"id": "s1", "status": "to-do"}]', profile=self.own_profile)
        before = git(self.own, 'rev-parse', 'HEAD')
        self.elsewhere(text='again\n')
        self.ok('index', 'set', 'sample', '--step', 's1', 'status=doing', profile=self.own_profile)
        self.assertEqual(self.subjects(before), ['moved elsewhere', 'chore(requests): step s1 of sample'])
        self.assertEqual(git(self.own, 'status', '--porcelain'), '')

    def test_behind_and_refused_changes_nothing(self):
        """origin has the request started meanwhile: the start is refused by what origin says, the branch left where it
        was."""
        self.assertEqual(helpers.index(self.other(), 'move', 'request:sample', 'doing').returncode, 0)
        self.elsewhere()
        self.refused('start', 'sample', said=['request:sample is in doing on origin/developer already'])

    def test_behind_with_a_file_in_the_way(self):
        """The commit of origin brings a file that is here, not committed, with other bytes: the transition pushed
        on top of origin; the checkout stays as it was, the file as it was, one attention line naming it."""
        self.elsewhere('notes.txt')
        self.write(os.path.join(self.own, 'notes.txt'), 'mine\n')
        head = git(self.own, 'rev-parse', 'HEAD')
        code, out, err = self.wb('start', 'sample', profile=self.own_profile)
        self.assertEqual(code, 0, out + err)
        self.assertEqual(self.own_status('sample'), 'doing')
        self.assertEqual(git(self.own, 'rev-parse', 'HEAD'), head)
        self.assertIn(stays_line(self.own, left='notes.txt'), err)
        with open(os.path.join(self.own, 'notes.txt'), encoding='utf-8') as handle:
            self.assertEqual(handle.read(), 'mine\n')

    def test_diverged(self):
        """A commit made by hand here and another one on origin: the transition pushed on origin's; the checkout
        stays on its own commit, one attention line naming the commits."""
        note = self.note()
        self.elsewhere()
        there = git(self.own_origin, 'rev-parse', 'developer')
        code, out, err = self.wb('drop', 'other', profile=self.own_profile)
        self.assertEqual(code, 0, out + err)
        self.assertEqual(git(self.own_origin, 'rev-parse', 'developer^'), there)
        self.assertEqual(git(self.own, 'rev-parse', 'HEAD'), note)
        self.assertIn(stays_line(self.own), err)

    def test_what_still_refuses(self):
        """The remote declining: a wrong status, an unknown name and the order refuse, with nothing changed; the change
        of another session in the index refuses nothing: the drop is refused by the remote alone, the change on disk
        as it was."""
        self.started('sample', profile=self.own_profile)
        self.accept(False)
        self.refused('start', 'sample', said=['request:sample is in doing'])
        self.refused('drop', 'none', said=['request:none cannot be dropped'])
        self.refused('start', 'other', said=['request:other'])
        self.edit_index(self.own, 'sample', note='mine')
        err = self.refused('drop', 'other', said=['was refused (not today): rolled back; nothing was pushed'])
        self.assertNotIn('has changes not committed', err)

    def test_a_dry_run_changes_nothing(self):
        """--dry-run reads the checkout as it is, no clone, exit 0, whether the remote is there or away."""
        before = self.state()
        for words in (('drop', 'other'), ('start', 'other', '--start-anyway')):
            self.assertIn('dry-run: would commit ', self.ok(*words, profile=self.own_profile, dry_run=True))
            self.reach(False)
            self.assertIn('dry-run: would commit ', self.ok(*words, profile=self.own_profile, dry_run=True))
            self.reach(True)
            self.assertEqual(self.state(), before)

    def test_in_the_work_repository_it_is_refused(self):
        """A data root inside the work repository, the remote declining, then away: the open of the request refused,
        nothing on the root or its base, no path left."""
        head, there = git(self.root, 'rev-parse', 'HEAD'), git(self.origin, 'rev-parse', 'developer')
        for away in (False, True):
            if away:
                self.accept(True, self.origin)
                os.rename(self.origin, f'{self.origin}.away')
            else:
                self.accept(False, self.origin)
            code, out, err = self.wb('open', 'feat/sample', '--request', 'sample')
            self.assertNotEqual(code, 0, out + err)
            self.assertNotIn('stays local', err)
            self.assertEqual(git(self.root, 'rev-parse', 'HEAD'), head)
            self.assertEqual(git(self.root, 'status', '--porcelain'), '')
            self.assertFalse(os.path.isdir(os.path.join(self.works, 'sample')), err)
        os.rename(f'{self.origin}.away', self.origin)
        self.assertEqual(git(self.origin, 'rev-parse', 'developer'), there)

    def test_close_still_reads_the_remote(self):
        """close of a work whose remote cannot be read: refused, the path there, on both layouts."""
        for name, profile in (('inside', self.profile), ('own', self.own_profile)):
            self.ok('open', f'feat/{name}', profile=profile)
        os.rename(self.origin, f'{self.origin}.away')
        for name, profile in (('inside', self.profile), ('own', self.own_profile)):
            code, out, err = self.wb('close', name, profile=profile)
            self.assertEqual(code, 1, out + err)
            self.assertIn('origin could not be fetched: what the remote has is unknown (fatal: ', err)
            self.assertTrue(os.path.isdir(self.path_of(name)))
