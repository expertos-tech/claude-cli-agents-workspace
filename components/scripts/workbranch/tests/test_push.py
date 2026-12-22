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
        """A detached HEAD and another branch push nothing; the refusal says where HEAD is."""
        there = 'what is committed there stays only in this path'
        for words, where in ((('--detach',), 'HEAD is detached'), (('-c', 'fix/other'), 'HEAD is on fix/other')):
            git(self.path, 'switch', '-q', *words)
            with self.assertRaises(common.Refused) as caught:
                self.push()
            self.assertEqual(str(caught.exception), f'HEAD is not on {BRANCH}: nothing pushed; {where}: {there}')

    def test_every_refusal_names_the_command_that_sends_it(self):
        """With again, the last line of a refusal ends with it: an env file, a rewrite, commits the path lacks, a push
        the remote rejects, a remote away."""
        again = 'flow.sh push invoice-total/billing-api'

        def last():
            """The last line of the refusal of a push given again."""
            with self.assertRaises(common.Refused) as caught:
                push.push(self.path, 'origin', helpers.GIT_FLOW, again=again)
            return str(caught.exception).splitlines()[-1]

        kept = f'NOT pushed: {BRANCH} stays only in this path'
        base = git(self.path, 'rev-parse', 'HEAD')
        self.commit(self.path, 'config/.env', 'KEY=example\n')
        self.assertEqual(last(), f'{kept}; run: {again}')
        git(self.path, 'reset', '-q', '--hard', base)
        self.commit(self.path, 'invoice.txt', 'total\n')
        self.push()
        git(self.path, 'commit', '-q', '--amend', '-m', 'feat: invoice total, amended')
        self.assertEqual(last(), f'{kept}; run: {again}')
        other, _ = self.open_work(name='other', resume=True)
        git(other, 'config', '--local', 'core.hooksPath', os.devnull)
        self.commit(other, 'other.txt', 'other\n')
        push.push(other, 'origin', helpers.GIT_FLOW)
        said = last()
        self.assertTrue(said.endswith(f'; NOT pushed: {BRANCH}; run: {again}'), said)
        git(self.path, 'fetch', '-q', 'origin')
        git(self.path, 'reset', '-q', '--hard', f'origin/{BRANCH}')
        self.commit(self.path, 'rate.txt', 'rate\n')
        hook = os.path.join(self.origin, 'hooks', 'pre-receive')
        os.makedirs(os.path.dirname(hook), exist_ok=True)
        with open(hook, 'w', encoding='utf-8') as handle:
            handle.write('#!/usr/bin/env bash\nexit 1\n')
        os.chmod(hook, 0o755)
        said = last()
        self.assertTrue(said.startswith(kept) and said.endswith(f'then commit again or push; run: {again}'), said)
        os.rename(self.origin, f'{self.origin}.away')
        said = last()
        self.assertTrue(said.startswith(kept) and said.endswith(f'; run: {again}'), said)

    def test_an_env_file_is_refused_and_stays_local(self):
        """config/.env in a commit: refused, the remote and the record unchanged."""
        before = self.on_remote()
        self.commit(self.path, 'config/.env', 'KEY=example\n')
        with self.assertRaises(common.Refused) as caught:
            self.push()
        self.assertIn('config/.env', str(caught.exception))
        self.assertIn(f'\nNOT pushed: {BRANCH} stays only in this path', str(caught.exception))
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
        self.assertTrue(said.endswith(f'\nNOT pushed: {BRANCH} stays only in this path'), said)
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
        self.assertTrue(str(caught.exception).endswith(f'then push; NOT pushed: {BRANCH}'), str(caught.exception))

    def test_a_push_the_remote_rejects_names_the_branch(self):
        """A pre-receive hook of the origin exits 1: refused, the line naming the branch and what to do."""
        self.commit(self.path, 'invoice.txt', 'total\n')
        hook = os.path.join(self.origin, 'hooks', 'pre-receive')
        os.makedirs(os.path.dirname(hook), exist_ok=True)
        with open(hook, 'w', encoding='utf-8') as handle:
            handle.write('#!/usr/bin/env bash\nexit 1\n')
        os.chmod(hook, 0o755)
        with self.assertRaises(common.Refused) as caught:
            self.push()
        self.assertIn(f'\nNOT pushed: {BRANCH} stays only in this path; fix what the lines above say',
                      str(caught.exception))  # fmt: skip

    def test_a_branch_of_no_work_type_never_leaves(self):
        """The one local branch renamed to a permanent name: refused."""
        git(self.path, 'branch', '-m', 'developer')
        with self.assertRaises(common.Refused) as caught:
            self.push()
        self.assertIn('not a work branch', str(caught.exception))


class OneScanTest(WorkCase):
    """The secret scan of a push: once, by the pre-push hook when git runs it as it was written, else by push."""

    def setUp(self):
        """A work branch path with its hooks, pushed once."""
        super().setUp()
        self.path, _ = self.open_work()
        self.hook = os.path.join(self.path, '.git', 'hooks', 'pre-push')

    def unpushed(self, name):
        """A commit no hook pushed; returns its sha."""
        with open(os.path.join(self.path, name), 'w', encoding='utf-8') as handle:
            handle.write('total\n')
        git(self.path, 'add', '--', name)
        git(self.path, '-c', f'core.hooksPath={os.devnull}', 'commit', '-q', '-m', f'feat: {name}')
        return git(self.path, 'rev-parse', 'HEAD')

    def scanned_by(self, command):
        """How many scans a push given the hook command runs."""
        before = len(self.scans())
        push.push(self.path, 'origin', helpers.GIT_FLOW, command)
        return len(self.scans()) - before

    def write_hook(self, text, mode=0o755):
        """Writes the pre-push hook of the path."""
        with open(self.hook, 'w', encoding='utf-8') as handle:
            handle.write(text)
        os.chmod(self.hook, mode)

    def test_the_hook_alone_scans(self):
        """The hook as it was written: one scan, of the commit pushed."""
        sha = self.unpushed('invoice.txt')
        self.assertEqual(self.scanned_by(self.hook_command(True)), 1)
        self.assertTrue(self.scans()[-1].startswith(f'scanned {sha} '), self.scans())
        self.assertEqual(self.on_remote(), sha)

    def test_push_scans_when_the_hook_is_not_the_one_written(self):
        """No hook command given, that of another entry, a hook with a line more: push scans, and the hook too. A hook
        that lets everything through, one not executable, none, a hooks path elsewhere: push alone scans."""
        command = self.hook_command(True)
        with open(self.hook, encoding='utf-8') as handle:
            text = handle.read()
        self.unpushed('a.txt')
        self.assertEqual(self.scanned_by(None), 2)
        self.unpushed('b.txt')
        self.assertEqual(self.scanned_by([*command, 'other']), 2)
        self.write_hook(f'{text}# mine\n')
        self.unpushed('c.txt')
        self.assertEqual(self.scanned_by(command), 2)
        self.write_hook('#!/usr/bin/env bash\nexit 0\n')
        self.unpushed('d.txt')
        self.assertEqual(self.scanned_by(command), 1)
        self.write_hook(text, 0o644)
        self.unpushed('e.txt')
        self.assertEqual(self.scanned_by(command), 1)
        os.remove(self.hook)
        self.unpushed('f.txt')
        self.assertEqual(self.scanned_by(command), 1)
        self.write_hook(text)
        empty = os.path.join(self.base, 'no-hooks')
        os.makedirs(empty)
        git(self.path, 'config', '--local', 'core.hooksPath', empty)
        self.unpushed('g.txt')
        self.assertEqual(self.scanned_by(command), 1)

    def test_a_secret_never_leaves_and_reads_the_same(self):
        """A scanner that finds a secret: refused with the hook in force and without a hook, in the same words, the
        scanner's lines then NOT pushed; the remote unchanged."""
        before = self.on_remote()
        script = os.path.join(self.base, 'finds.sh')
        with open(script, 'w', encoding='utf-8') as handle:
            handle.write('#!/usr/bin/env bash\necho "finding: a key"\nexit 1\n')
        os.chmod(script, 0o755)
        record.write(self.path, scanner=[script])
        self.unpushed('invoice.txt')
        again = 'flow.sh push invoice-total/billing-api'
        for command in (self.hook_command(True), None):
            with self.assertRaises(common.Refused) as caught:
                push.push(self.path, 'origin', helpers.GIT_FLOW, command, again)
            self.assertEqual(
                str(caught.exception),
                'refused: a secret in the commits that would leave; rewrite the commits not pushed yet without it:\n'
                f'finding: a key\nNOT pushed: {BRANCH} stays only in this path; run: {again}',
            )
            self.assertEqual(self.on_remote(), before)
        os.remove(self.hook)
        with self.assertRaises(common.Refused):
            push.push(self.path, 'origin', helpers.GIT_FLOW, self.hook_command(True))
        self.assertEqual(self.on_remote(), before)

    def test_the_other_checks_of_push_stay(self):
        """With the hook in force, an env file is refused by push, before any scan."""
        before = len(self.scans())
        with open(os.path.join(self.path, '.env'), 'w', encoding='utf-8') as handle:
            handle.write('KEY=example\n')
        git(self.path, 'add', '-f', '--', '.env')
        git(self.path, '-c', f'core.hooksPath={os.devnull}', 'commit', '-q', '-m', 'chore: env')
        with self.assertRaises(common.Refused) as caught:
            push.push(self.path, 'origin', helpers.GIT_FLOW, self.hook_command(True))
        self.assertIn('these commits carry a local env file: .env', str(caught.exception))
        self.assertEqual(len(self.scans()), before)
