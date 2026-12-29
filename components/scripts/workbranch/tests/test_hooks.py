"""Tests of workbranch.hooks: install, then real git commits and pushes in a work branch path firing the hooks, whose
command is the test entry calling the handlers with the locks given. Invented data only (billing-api)."""

import os
import subprocess

import helpers
from helpers import git
from test_life import BRANCH, WorkCase
from workbranch import common, hooks, record


def run(path, *args):
    """Runs git -C path args; returns (exit code, stdout and stderr)."""
    done = subprocess.run(['git', '-C', path, *args], capture_output=True, text=True, check=False)
    return done.returncode, done.stdout + done.stderr


class HooksTest(WorkCase):
    """The hooks of a path opened with the locks (a session) or without them (a terminal)."""

    def logged(self):
        """The lines the post hooks logged."""
        if not os.path.exists(self.log):
            return []
        with open(self.log, encoding='utf-8') as handle:
            return handle.read().splitlines()

    def quiet_commit(self, path, name, text, amend=False):
        """A commit made with git's plumbing, so no hook runs (amend: in place of HEAD); returns its sha."""
        with open(os.path.join(path, name), 'w', encoding='utf-8') as handle:
            handle.write(text)
        git(path, 'add', '--', name)
        parent = git(path, 'rev-parse', 'HEAD~1' if amend else 'HEAD')
        sha = git(path, 'commit-tree', git(path, 'write-tree'), '-p', parent, '-m', f'feat: {name}')
        git(path, 'update-ref', 'HEAD', sha)
        return sha

    def test_install_writes_the_hooks_and_the_hooks_path(self):
        """Five executable hooks exec'ing the command, quoted; core.hooksPath in the path's own config."""
        self.source, self.origin = self.repo()
        path = os.path.join(self.base, 'plain')
        git(self.base, 'clone', '-q', self.origin, path)
        folder = hooks.install(path, ['/opt/a folder/entry', 'x'])
        self.assertEqual(git(path, 'config', '--local', 'core.hooksPath'), folder)
        for name in hooks.HOOKS:
            with open(os.path.join(folder, name), encoding='utf-8') as handle:
                text = handle.read()
            self.assertIn(f'exec \'/opt/a folder/entry\' x {name} "$(git rev-parse --show-toplevel)" "$@"', text)
            self.assertTrue(os.access(os.path.join(folder, name), os.X_OK))
        with self.assertRaises(common.Usage):
            hooks.install(path, [])

    def test_a_commit_is_pushed_by_its_hook(self):
        """post-commit pushes; the commit passes the commit lock on its own branch."""
        path, _ = self.open_work()
        sha = self.commit(path, 'invoice.txt', 'total\n')
        self.assertEqual(self.on_remote(), sha)
        self.assertIn(f'post-commit: pushed {BRANCH} {sha[:12]}', self.logged())

    def test_a_commit_is_scanned_once(self):
        """The push of post-commit leaves the scan to pre-push: one scan for one commit."""
        path, _ = self.open_work()
        before = len(self.scans())
        sha = self.commit(path, 'invoice.txt', 'total\n')
        self.assertEqual(self.on_remote(), sha)
        self.assertEqual(len(self.scans()) - before, 1)

    def test_a_commit_elsewhere_says_where_head_is(self):
        """A terminal commits on a detached HEAD and on another branch: nothing pushed, the hook names where."""
        path, _ = self.open_work(locks=False)
        before = self.on_remote()
        git(path, 'switch', '-q', '--detach')
        self.commit(path, 'a.txt', 'a\n')
        self.assertIn(f'post-commit: HEAD is not on {BRANCH}: nothing pushed; HEAD is detached: what is committed '
                      'there stays only in this path', self.logged())  # fmt: skip
        git(path, 'switch', '-q', '-c', 'fix/other')
        self.commit(path, 'b.txt', 'b\n')
        self.assertIn(f'post-commit: HEAD is not on {BRANCH}: nothing pushed; HEAD is on fix/other: what is committed '
                      'there stays only in this path', self.logged())  # fmt: skip
        self.assertEqual(self.on_remote(), before)

    def test_a_push_refused_after_a_commit_names_the_branch(self):
        """config/.env committed: the commit stands, the push of its hook is refused, the line naming the branch."""
        path, _ = self.open_work()
        before = self.on_remote()
        sha = self.commit(path, 'config/.env', 'KEY=example\n')
        self.assertEqual(git(path, 'rev-parse', 'HEAD'), sha)
        self.assertIn(f'NOT pushed: {BRANCH} stays only in this path', self.logged())
        self.assertEqual(self.on_remote(), before)

    def test_the_commit_lock_in_a_session(self):
        """A detached HEAD and a second branch are refused with the locks; a terminal commits anyway."""
        path, _ = self.open_work()
        git(path, 'switch', '-q', '--detach')
        code, said = run(path, 'commit', '-q', '--allow-empty', '-m', 'chore: detached')
        self.assertEqual(code, 1, said)
        self.assertIn(f'goes only on {BRANCH}', said)
        git(path, 'switch', '-q', BRANCH)
        git(path, 'switch', '-q', '-c', 'feat/other')
        code, said = run(path, 'commit', '-q', '--allow-empty', '-m', 'chore: other')
        self.assertEqual(code, 1, said)
        terminal, _ = self.open_work(name='terminal', branch='feat/terminal-work', locks=False)
        git(terminal, 'switch', '-q', '--detach')
        self.assertEqual(run(terminal, 'commit', '-q', '--allow-empty', '-m', 'chore: detached')[0], 0)

    def test_the_commit_lock_asks_the_flow_on_the_recorded_base(self):
        """A base the flow does not give the branch: refused."""
        path, _ = self.open_work()
        record.write(path, base='qa')
        code, said = run(path, 'commit', '-q', '--allow-empty', '-m', 'chore: on qa')
        self.assertEqual(code, 1, said)
        self.assertIn('based on developer', said)

    def test_an_amend_of_a_pushed_commit_stays_local(self):
        """The commit succeeds; its push is refused as a force; the amend's post-rewrite skips."""
        path, _ = self.open_work()
        sha = self.commit(path, 'invoice.txt', 'total\n')
        code, said = run(path, 'commit', '-q', '--amend', '-m', 'feat: invoice total, amended')
        self.assertEqual(code, 0, said)
        self.assertEqual(self.on_remote(), sha)
        self.assertTrue(any('force push' in line for line in self.logged()) or 'force push' in said, said)
        self.assertNotIn('post-rewrite', ' '.join(self.logged()).replace('post-rewrite: None', ''))

    def test_a_rebase_pushes_once_at_its_end(self):
        """The commits inside the rebase skip; post-rewrite pushes the result."""
        path, _ = self.open_work()
        self.quiet_commit(path, 'a.txt', 'a\n')
        self.quiet_commit(path, 'b.txt', 'b\n')
        env = dict(os.environ, GIT_SEQUENCE_EDITOR='true')
        done = subprocess.run(['git', '-C', path, 'rebase', '-q', '--force-rebase', 'HEAD~2'], capture_output=True,
                              text=True, env=env, check=False)  # fmt: skip
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.on_remote(), git(path, 'rev-parse', 'HEAD'))
        self.assertIn('pushed', [line for line in self.logged() if line.startswith('post-rewrite:')][-1])
        self.assertNotIn('HEAD is detached', '\n'.join(self.logged()))

    def test_the_push_lock_in_a_session(self):
        """Another work branch, a permanent branch, a tag: refused with the locks."""
        path, _ = self.open_work()
        self.quiet_commit(path, 'invoice.txt', 'total\n')
        for target in ('refs/heads/feat/other', 'refs/heads/developer', 'refs/tags/v9.0.0'):
            code, said = run(path, 'push', '-q', 'origin', f'HEAD:{target}')
            self.assertEqual(code, 1, said)
            self.assertIn('refused:', said)
        self.assertEqual(self.on_remote('feat/other'), '')

    def test_a_scratch_destination_takes_any_branch_but_never_a_tag(self):
        """A throwaway repository inside the path's own tmp/: main passes in a session; a tag stays refused, and a
        folder outside tmp/ is judged as any remote (the own branch only)."""
        path, _ = self.open_work()
        scratch = os.path.join(path, 'tmp', 'throwaway.git')
        git(self.base, 'init', '-q', '--bare', scratch)
        self.quiet_commit(path, 'invoice.txt', 'total\n')
        code, said = run(path, 'push', '-q', scratch, 'HEAD:refs/heads/main')
        self.assertEqual(code, 0, said)
        self.assertEqual(git(scratch, 'rev-parse', 'main'), git(path, 'rev-parse', 'HEAD'))
        code, said = run(path, 'push', '-q', scratch, 'HEAD:refs/tags/v9.0.0')
        self.assertEqual(code, 1, said)
        self.assertIn('never pushes a tag', said)
        outside = os.path.join(self.base, 'outside.git')
        git(self.base, 'init', '-q', '--bare', outside)
        code, said = run(path, 'push', '-q', outside, 'HEAD:refs/heads/main')
        self.assertEqual(code, 1, said)

    def test_a_terminal_pushes_another_branch_but_never_a_force(self):
        """Without the locks another branch passes; a force is refused by the hook anyway."""
        path, _ = self.open_work(locks=False)
        code, said = run(path, 'push', '-q', 'origin', 'HEAD:refs/heads/feat/other')
        self.assertEqual(code, 0, said)
        sha = self.commit(path, 'invoice.txt', 'total\n')
        self.quiet_commit(path, 'invoice.txt', 'amended\n', amend=True)
        code, said = run(path, 'push', '-q', '--force', 'origin', f'HEAD:refs/heads/{BRANCH}')
        self.assertEqual(code, 1, said)
        self.assertIn('force push', said)
        self.assertEqual(self.on_remote(), sha)

    def test_what_leaves_is_judged_by_the_hook(self):
        """config/.env and a secret are refused by pre-push, with the locks and without."""
        for locks, name in ((True, 'session'), (False, 'terminal')):
            path, _ = self.open_work(locks=locks, name=name, branch=f'feat/{name}-work')
            self.quiet_commit(path, '.env', 'KEY=example\n')
            code, said = run(path, 'push', '-q', 'origin', f'HEAD:refs/heads/feat/{name}-work')
            self.assertEqual(code, 1, said)
            self.assertIn('.env', said)
        path, _ = self.open_work(name='secret', branch='feat/secret-work', scan=1)
        self.quiet_commit(path, 'invoice.txt', 'total\n')
        code, said = run(path, 'push', '-q', 'origin', 'HEAD:refs/heads/feat/secret-work')
        self.assertEqual(code, 1, said)
        self.assertIn('a secret', said)

    def test_the_own_branch_deletion_passes(self):
        """A deletion of the own branch sends nothing and is no force: allowed with the locks."""
        path, _ = self.open_work()
        code, said = run(path, 'push', '-q', 'origin', f':refs/heads/{BRANCH}')
        self.assertEqual(code, 0, said)
        self.assertEqual(self.on_remote(), '')

    def test_a_record_moved_off_a_work_branch_pushes_nothing(self):
        """With the locks, a record moved onto a permanent branch or a name of no type is no work branch: its push is
        refused before any ref leaves (aiwp-cmds-switch step5, the guard's B-4); a terminal is not asked."""
        path, _ = self.open_work()
        before = git(self.origin, 'rev-parse', 'refs/heads/main')
        moved = BRANCH
        for name in ('main', 'v9.0.0'):
            git(path, 'branch', '-q', name)
            git(path, 'config', '--rename-section', f'branch.{moved}', f'branch.{name}')
            moved = name
            code, said = run(path, 'push', '-q', 'origin', f'HEAD:refs/heads/{name}')
            self.assertEqual(code, 1, said)
            self.assertIn(f'the recorded branch {name} is not a work branch of the flow', said)
        self.assertEqual(git(self.origin, 'rev-parse', 'refs/heads/main'), before)
        self.assertEqual(self.on_remote('v9.0.0'), '')

    def test_pre_push_handler_reads_every_line_first(self):
        """One bad line among good ones refuses the whole push, before any scan."""
        path, _ = self.open_work()
        head = git(path, 'rev-parse', 'HEAD')
        lines = [f'refs/heads/{BRANCH} {head} refs/heads/{BRANCH} {"0" * 40}',
                 f'refs/heads/{BRANCH} {head} refs/heads/main {"0" * 40}']  # fmt: skip
        with self.assertRaises(common.Refused):
            hooks.pre_push(path, 'origin', lines, helpers.GIT_FLOW, True)
        hooks.pre_push(path, 'origin', lines, helpers.GIT_FLOW, False)
        with self.assertRaises(common.Refused):
            hooks.pre_push(path, 'origin', ['not a ref line'], helpers.GIT_FLOW, False)
