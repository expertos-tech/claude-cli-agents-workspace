"""Tests of workbranch.push: the push of the recorded branch only, never forced, after the checks of what leaves.
The hooks of the path are turned off here (test_hooks.py runs them). Invented data only (billing-api)."""

import os

import helpers
from helpers import git
from test_life import BRANCH, WorkCase
from workbranch import common, push, record


class PushTest(WorkCase):
    """push on a path opened by life.open, its hooks off."""

    def setUp(self):
        """A work branch path, pushed once, with its hooks pointed at nothing."""
        super().setUp()
        self.path, _ = self.open_work()
        git(self.path, 'config', '--local', 'core.hooksPath', os.devnull)

    def push(self):
        """push.push of the path to origin."""
        return push.push(self.path, 'origin', helpers.GIT_FLOW)

    def test_a_commit_is_pushed_and_recorded(self):
        """The remote and the record's pushed get the sha."""
        sha = self.commit(self.path, 'invoice.txt', 'total\n')
        self.assertEqual(self.push(), sha)
        self.assertEqual(self.on_remote(), sha)
        self.assertEqual(record.read(self.path)['pushed'], sha)

    def test_head_not_on_the_branch(self):
        """A detached HEAD pushes nothing."""
        git(self.path, 'switch', '-q', '--detach')
        with self.assertRaises(common.Refused) as caught:
            self.push()
        self.assertIn(f'HEAD is not on {BRANCH}', str(caught.exception))

    def test_an_env_file_is_refused_and_stays_local(self):
        """AC-4: config/.env in a commit: refused, the remote and the record unchanged."""
        before = self.on_remote()
        self.commit(self.path, 'config/.env', 'KEY=example\n')
        with self.assertRaises(common.Refused) as caught:
            self.push()
        self.assertIn('config/.env', str(caught.exception))
        self.assertIn('NOT pushed', str(caught.exception))
        self.assertEqual(self.on_remote(), before)
        self.assertEqual(record.read(self.path)['pushed'], before)

    def test_a_secret_or_a_scan_that_did_not_run_is_refused(self):
        """The recorded scanner exiting 1 or 3."""
        self.commit(self.path, 'invoice.txt', 'total\n')
        for code, said in ((1, 'a secret'), (3, 'did not run')):
            record.write(self.path, scanner=self.scanner(code))
            with self.assertRaises(common.Refused) as caught:
                self.push()
            self.assertIn(said, str(caught.exception))

    def test_a_rewrite_of_a_pushed_commit_is_never_forced(self):
        """An amend of a pushed commit: refused with how to keep it and the terminal commands; nothing moves."""
        sha = self.commit(self.path, 'invoice.txt', 'total\n')
        self.push()
        git(self.path, 'commit', '-q', '--amend', '-m', 'feat: invoice total, amended')
        with self.assertRaises(common.Refused) as caught:
            self.push()
        said = str(caught.exception)
        self.assertIn('force push', said)
        self.assertIn(f'reset --soft {sha}', said)
        self.assertIn(f'--force-with-lease=refs/heads/{BRANCH}:{sha}', said)
        self.assertIn('outside Claude Code', said)
        self.assertEqual(self.on_remote(), sha)

    def test_commits_the_path_lacks_are_fetched_first(self):
        """The remote moved from elsewhere: refused, with fetch and merge."""
        other, _ = self.open_work(name='other', resume=True)
        git(other, 'config', '--local', 'core.hooksPath', os.devnull)
        self.commit(other, 'other.txt', 'other\n')
        push.push(other, 'origin', helpers.GIT_FLOW)
        self.commit(self.path, 'invoice.txt', 'total\n')
        with self.assertRaises(common.Refused) as caught:
            self.push()
        self.assertIn('fetch', str(caught.exception))

    def test_a_branch_of_no_work_type_never_leaves(self):
        """The one local branch renamed to a permanent name: refused."""
        git(self.path, 'branch', '-m', 'developer')
        with self.assertRaises(common.Refused) as caught:
            self.push()
        self.assertIn('not a work branch', str(caught.exception))
