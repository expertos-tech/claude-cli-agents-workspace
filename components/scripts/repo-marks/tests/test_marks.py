"""TP-1 of repo-marks: one pair of repositories per test class, built once and marked (support.PairCase); each test
changes it as a case would, brings it back by git and checks it equal to the mark. No test builds a repository of
its own: the nested clone, the worktree and the remote made again are the case's changes under test."""

import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
# The library: the copy test-repo-marks.sh made, or the folder above; then these tests' own folder.
for folder in (os.environ.get('REPO_MARKS_LIB') or os.path.dirname(HERE), HERE):
    if folder not in sys.path:
        sys.path.insert(0, folder)

import marks  # noqa: E402
import support  # noqa: E402
from support import git, read, write  # noqa: E402


class PairTest(support.PairCase):
    """Every kind of change a case makes to the pair, brought back."""

    def test_mark_is_the_same_at_once(self):
        """A check right after the mark finds nothing."""
        self.same()

    def test_commit_and_push(self):
        """A commit pushed to the remote: main back to its saved sha on both sides."""
        main = git(self.acme, 'rev-parse', 'main')
        write(os.path.join(self.acme, 'feature.txt'), 'feature\n')
        git(self.acme, 'add', 'feature.txt')
        git(self.acme, 'commit', '-q', '-m', 'feat: feature')
        git(self.acme, 'push', '-q', 'origin', 'main')
        self.assertNotEqual(git(self.remote, 'rev-parse', 'main'), main)
        self.back()
        self.assertEqual(git(self.acme, 'rev-parse', 'main'), main)
        self.assertEqual(git(self.remote, 'rev-parse', 'main'), main)
        self.assertFalse(os.path.exists(os.path.join(self.acme, 'feature.txt')))
        self.same()

    def test_new_branch_local_and_remote(self):
        """The case's branch, pushed with its upstream: deleted on both sides, HEAD back on main."""
        git(self.acme, 'switch', '-q', '-c', 'case-1')
        write(os.path.join(self.acme, 'case.txt'), 'case\n')
        git(self.acme, 'add', 'case.txt')
        git(self.acme, 'commit', '-q', '-m', 'feat: case')
        git(self.acme, 'push', '-q', '-u', 'origin', 'case-1')
        self.back()
        self.assertEqual(git(self.acme, 'branch', '--list', 'case-1'), '')
        self.assertEqual(git(self.remote, 'branch', '--list', 'case-1'), '')
        self.assertEqual(git(self.acme, 'symbolic-ref', 'HEAD'), 'refs/heads/main')
        self.assertEqual(git(self.acme, 'config', '--get', 'branch.case-1.remote', check=False), '')
        self.same()

    def test_tags(self):
        """A lightweight and an annotated tag, pushed: gone on both sides, the marked tag kept."""
        git(self.acme, 'tag', 't1')
        git(self.acme, 'tag', '-a', 't2', '-m', 't2')
        git(self.acme, 'push', '-q', 'origin', '--tags')
        self.back()
        self.assertEqual(git(self.acme, 'tag', '--list'), 'v1.0.0')
        self.assertEqual(git(self.remote, 'tag', '--list'), 'v1.0.0')
        self.same()

    def test_moved_and_deleted_refs(self):
        """main moved to developer, developer deleted on both sides: both back."""
        main, developer = git(self.acme, 'rev-parse', 'main'), git(self.acme, 'rev-parse', 'developer')
        git(self.acme, 'update-ref', 'refs/heads/main', developer)
        git(self.acme, 'update-ref', '-d', 'refs/heads/developer')
        git(self.remote, 'update-ref', '-d', 'refs/heads/developer')
        self.back()
        self.assertEqual(git(self.acme, 'rev-parse', 'main'), main)
        self.assertEqual(git(self.acme, 'rev-parse', 'developer'), developer)
        self.assertEqual(git(self.remote, 'rev-parse', 'developer'), developer)
        self.same()

    def test_a_ref_locked_by_the_case(self):
        """A moved ref left locked, as another git would leave it: the lock goes and the ref is back."""
        main, developer = git(self.acme, 'rev-parse', 'main'), git(self.acme, 'rev-parse', 'developer')
        git(self.acme, 'update-ref', 'refs/heads/developer', main)
        lock = os.path.join(self.acme, '.git', 'refs', 'heads', 'developer.lock')
        write(lock, '')
        self.back()
        self.assertFalse(os.path.exists(lock))
        self.assertEqual(git(self.acme, 'rev-parse', 'developer'), developer)
        self.same()

    def test_pack_refs(self):
        """Every ref packed on both sides: the same refs after back."""
        git(self.acme, 'pack-refs', '--all')
        git(self.remote, 'pack-refs', '--all')
        self.back()
        self.same()

    def test_symbolic_refs(self):
        """origin/HEAD pointed elsewhere, a new symbolic ref: the first back on main, the second gone."""
        git(self.acme, 'symbolic-ref', 'refs/remotes/origin/HEAD', 'refs/remotes/origin/developer')
        git(self.acme, 'symbolic-ref', 'refs/custom/pointer', 'refs/heads/main')
        self.back()
        self.assertEqual(git(self.acme, 'symbolic-ref', 'refs/remotes/origin/HEAD'), 'refs/remotes/origin/main')
        self.assertEqual(git(self.acme, 'symbolic-ref', '-q', 'refs/custom/pointer', check=False), '')
        self.same()

    def test_detached_head(self):
        """A commit on a detached HEAD: HEAD back on main, the commit's files gone."""
        git(self.acme, 'switch', '-q', '--detach', 'developer')
        write(os.path.join(self.acme, 'loose.txt'), 'loose\n')
        git(self.acme, 'add', 'loose.txt')
        git(self.acme, 'commit', '-q', '-m', 'feat: loose')
        self.back()
        self.assertEqual(git(self.acme, 'symbolic-ref', 'HEAD'), 'refs/heads/main')
        self.assertFalse(os.path.exists(os.path.join(self.acme, 'loose.txt')))
        self.same()

    def test_mark_of_a_detached_head(self):
        """A mark taken on a detached HEAD, of one child: back to it detaches HEAD at the same commit."""
        developer = git(self.acme, 'rev-parse', 'developer')
        git(self.acme, 'switch', '-q', '--detach', 'developer')
        done = self.marks('mark', '--only', 'acme', name='detached')
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        git(self.acme, 'switch', '-q', 'main')
        self.back(name='detached')
        self.assertEqual(git(self.acme, 'symbolic-ref', '-q', 'HEAD', check=False), '')
        self.assertEqual(git(self.acme, 'rev-parse', 'HEAD'), developer)
        self.same(name='detached')
        self.assertEqual(support.cli('drop', '--store', self.store, '--name', 'detached').returncode, 0)
        self.back()
        self.same()

    def test_config_and_hooks(self):
        """A config key and hooks on both sides: gone after back."""
        git(self.acme, 'config', 'acme.case', 'yes')
        write(os.path.join(self.acme, '.git', 'hooks', 'pre-commit'), '#!/bin/sh\nexit 1\n', 0o755)
        write(os.path.join(self.remote, 'hooks', 'pre-receive'), '#!/bin/sh\nexit 1\n', 0o755)
        self.back()
        self.assertEqual(git(self.acme, 'config', '--get', 'acme.case', check=False), '')
        self.assertFalse(os.path.exists(os.path.join(self.acme, '.git', 'hooks', 'pre-commit')))
        self.assertFalse(os.path.exists(os.path.join(self.remote, 'hooks', 'pre-receive')))
        self.same()

    def test_info_exclude(self):
        """A line added to info/exclude: the file as marked."""
        exclude = os.path.join(self.acme, '.git', 'info', 'exclude')
        before = read(exclude)
        write(exclude, before + '*.tmp\n')
        self.back()
        self.assertEqual(read(exclude), before)
        self.same()

    def test_untracked_and_ignored_files(self):
        """Untracked and ignored files changed, removed and added: as marked."""
        write(os.path.join(self.acme, 'notes.txt'), 'changed\n')
        os.unlink(os.path.join(self.acme, 'app.log'))
        write(os.path.join(self.acme, 'new.txt'), 'new\n')
        write(os.path.join(self.acme, 'other.log'), 'other\n')
        write(os.path.join(self.acme, 'build', 'more.txt'), 'more\n')
        self.back()
        self.assertEqual(read(os.path.join(self.acme, 'notes.txt')), 'notes\n')
        self.assertEqual(read(os.path.join(self.acme, 'app.log')), 'log\n')
        for gone in ('new.txt', 'other.log', os.path.join('build', 'more.txt')):
            self.assertFalse(os.path.exists(os.path.join(self.acme, gone)), gone)
        self.same()

    def test_tracked_file_deleted_read_only_and_a_link(self):
        """A tracked file deleted, one made 444, one made a link: each as marked, its mode too."""
        readme = support.mode_of(os.path.join(self.acme, 'README.md'))
        os.unlink(os.path.join(self.acme, 'docs', 'guide.md'))
        os.chmod(os.path.join(self.acme, 'README.md'), 0o444)
        os.unlink(os.path.join(self.acme, 'src', 'app.sh'))
        os.symlink('../README.md', os.path.join(self.acme, 'src', 'app.sh'))
        os.unlink(os.path.join(self.acme, 'latest'))
        write(os.path.join(self.acme, 'latest'), 'not a link\n')
        self.back()
        self.assertEqual(read(os.path.join(self.acme, 'docs', 'guide.md')), '# guide\n')
        self.assertEqual(support.mode_of(os.path.join(self.acme, 'README.md')), readme)
        self.assertFalse(os.path.islink(os.path.join(self.acme, 'src', 'app.sh')))
        self.assertEqual(support.mode_of(os.path.join(self.acme, 'src', 'app.sh')), 0o755)
        self.assertEqual(os.readlink(os.path.join(self.acme, 'latest')), 'README.md')
        self.assertEqual(support.mode_of(os.path.join(self.acme, 'locked.txt')), 0o444)
        self.same()

    def test_a_skip_worktree_file_changed(self):
        """A tracked file marked skip-worktree and changed, as a runner patches a file of a case: the flag goes and the
        file is as marked."""
        guide = os.path.join(self.acme, 'docs', 'guide.md')
        git(self.acme, 'update-index', '--skip-worktree', '--', 'docs/guide.md')
        write(guide, '# guide, patched\n')
        self.back()
        self.assertEqual(read(guide), '# guide\n')
        self.assertEqual(git(self.acme, 'ls-files', '-v', '--', 'docs/guide.md'), 'H docs/guide.md')
        self.same()

    def test_empty_folders(self):
        """Empty folders removed and added, in a repository and in a plain folder: as marked."""
        os.rmdir(os.path.join(self.acme, 'tmp', 'empty'))
        os.makedirs(os.path.join(self.acme, 'new', 'empty'))
        os.rmdir(os.path.join(self.root, 'shared', 'inner'))
        self.back()
        self.assertTrue(os.path.isdir(os.path.join(self.acme, 'tmp', 'empty')))
        self.assertFalse(os.path.exists(os.path.join(self.acme, 'new')))
        self.assertTrue(os.path.isdir(os.path.join(self.root, 'shared', 'inner')))
        self.same()

    def test_nested_clone_and_a_new_child(self):
        """A clone made inside the local repository and one beside it: both removed."""
        git(self.root, 'clone', '-q', self.remote, os.path.join(self.acme, 'nested'))
        git(self.root, 'clone', '-q', self.remote, os.path.join(self.root, 'other'))
        self.back()
        self.assertFalse(os.path.exists(os.path.join(self.acme, 'nested')))
        self.assertFalse(os.path.exists(os.path.join(self.root, 'other')))
        self.same()

    def test_worktree(self):
        """A worktree on a new branch: its folder, its git folder entry and its branch gone."""
        git(self.acme, 'worktree', 'add', '-q', '-b', 'wt', os.path.join(self.root, 'acme-wt'))
        self.back()
        self.assertFalse(os.path.exists(os.path.join(self.root, 'acme-wt')))
        self.assertFalse(os.path.exists(os.path.join(self.acme, '.git', 'worktrees')))
        self.assertEqual(git(self.acme, 'branch', '--list', 'wt'), '')
        self.same()

    def test_stash(self):
        """A stash: the stash ref and its log gone, the file as marked."""
        write(os.path.join(self.acme, 'README.md'), '# acme, changed\n')
        git(self.acme, 'stash', '-q')
        self.back()
        self.assertEqual(git(self.acme, 'rev-parse', '-q', '--verify', 'refs/stash', check=False), '')
        self.assertFalse(os.path.exists(os.path.join(self.acme, '.git', 'logs', 'refs', 'stash')))
        self.same()

    def test_half_done_merge(self):
        """A merge stopped on a conflict: no merge state, the index and the files as marked."""
        git(self.acme, 'switch', '-q', '-c', 'topic')
        write(os.path.join(self.acme, 'README.md'), '# acme, topic\n')
        git(self.acme, 'commit', '-q', '-a', '-m', 'docs: topic')
        git(self.acme, 'switch', '-q', 'main')
        write(os.path.join(self.acme, 'README.md'), '# acme, main\n')
        git(self.acme, 'commit', '-q', '-a', '-m', 'docs: main')
        merged = subprocess.run(['git', '-C', self.acme, 'merge', '-q', 'topic'], capture_output=True, check=False)
        self.assertNotEqual(merged.returncode, 0)
        self.assertTrue(os.path.exists(os.path.join(self.acme, '.git', 'MERGE_HEAD')))
        self.back()
        self.assertFalse(os.path.exists(os.path.join(self.acme, '.git', 'MERGE_HEAD')))
        self.assertEqual(read(os.path.join(self.acme, 'README.md')), '# acme\n')
        self.same()

    def test_gc_after_a_branch_delete(self):
        """developer deleted everywhere in the local repository, then gc --prune=now: its commit and the commit no ref
        names are gone from the repository; back fetches them from the store."""
        developer = git(self.acme, 'rev-parse', 'developer')
        orphan = read(os.path.join(self.acme, 'orphan.txt')).strip()
        git(self.acme, 'update-ref', '-d', 'refs/heads/developer')
        git(self.acme, 'update-ref', '-d', 'refs/remotes/origin/developer')
        git(self.acme, 'reflog', 'expire', '--expire=now', '--all')
        git(self.acme, 'gc', '-q', '--prune=now')
        gone = subprocess.run(['git', '-C', self.acme, 'cat-file', '-e', developer], capture_output=True, check=False)
        self.assertNotEqual(gone.returncode, 0)
        self.back()
        git(self.acme, 'cat-file', '-e', developer)
        git(self.acme, 'cat-file', '-e', orphan)
        self.assertEqual(git(self.acme, 'rev-parse', 'developer'), developer)
        self.same()

    def test_remote_deleted_is_made_again(self):
        """The bare remote removed: made again from the store, said, with its refs."""
        support.remove(self.remote)
        out = self.back()
        self.assertIn('re-made: acme.git', out)
        self.assertEqual(git(self.remote, 'rev-parse', 'main'), git(self.acme, 'rev-parse', 'main'))
        self.assertEqual(git(self.remote, 'rev-parse', 'v1.0.0^{commit}'), git(self.acme, 'rev-parse', 'main'))
        self.same()

    def test_change_after_back_is_reported(self):
        """A change made after back: check names it and exits 1."""
        self.back()
        write(os.path.join(self.acme, 'notes.txt'), 'later\n')
        git(self.acme, 'update-ref', 'refs/heads/developer', 'main')
        done = self.marks('check')
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn('acme/notes.txt: content changed', done.stdout)
        self.assertIn('acme: ref refs/heads/developer:', done.stdout)

    def test_back_of_one_target(self):
        """back --only acme brings only acme back; the remote's change stays, and check says so."""
        write(os.path.join(self.acme, 'notes.txt'), 'changed\n')
        git(self.remote, 'update-ref', 'refs/heads/extra', 'main')
        self.back('--only', 'acme')
        self.same('--only', 'acme')
        done = self.marks('check', '--only', 'acme.git')
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn('acme.git: ref refs/heads/extra: not in the mark', done.stdout)
        self.assertEqual(self.marks('check').returncode, 1)

    def test_dry_run_changes_nothing(self):
        """back --dry-run says what differs and changes nothing."""
        write(os.path.join(self.acme, 'notes.txt'), 'changed\n')
        done = self.marks('back', '--dry-run')
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('would bring back: base', done.stdout)
        self.assertIn('acme/notes.txt: content changed', done.stdout)
        self.assertEqual(read(os.path.join(self.acme, 'notes.txt')), 'changed\n')

    def test_list_and_drop(self):
        """A second mark listed, dropped, then refused."""
        self.assertEqual(self.marks('mark', '--only', 'acme', name='second').returncode, 0)
        listed = support.cli('list', '--store', self.store).stdout.split()
        self.assertTrue({'base', 'second'} <= set(listed), listed)
        self.assertEqual(support.cli('list', '--store', self.store, '--prefix', 'sec').stdout.split(), ['second'])
        done = support.cli('drop', '--store', self.store, '--name', 'second')
        self.assertEqual((done.returncode, done.stdout.strip()), (0, 'dropped: second'))
        self.assertNotIn('second', support.cli('list', '--store', self.store).stdout.split())
        self.assertEqual(self.marks('check', name='second').returncode, 1)
        self.assertEqual(support.cli('drop', '--store', self.store, '--name', 'second').returncode, 1)


class PairShellTest(unittest.TestCase):
    """pair.sh in a bash suite: one pair built once for three cases, each on its own branch pushed to the local remote,
    each brought back."""

    def test_three_cases_one_build(self):
        """The builder runs once; each case starts on main with no case branch and its saved sha the remote's main."""
        base = os.path.realpath(tempfile.mkdtemp(prefix='repo-marks-sh-'))
        self.addCleanup(support.remove, base)
        script = r"""
set -euo pipefail
. "$1/pair.sh"
W="$2/world" R="$2/world/acme" O="$2/world/acme.git" LOG="$2/builds.log"
build_pair() {
  echo built >>"$LOG"
  git init -q --bare -b main "$O" && git init -q -b main "$R" && echo one >"$R/a.txt" &&
    git -C "$R" add a.txt && git -C "$R" commit -qm one && git -C "$R" remote add origin "$O" &&
    git -C "$R" push -q -u origin main
}
for CASE in 1 2 3; do
  pair_case "$W" base build_pair
  [ "$(git -C "$R" branch --show-current)" = main ] || { echo "case $CASE: not on main"; exit 1; }
  [ -z "$(git -C "$O" branch --list 'case-*')" ] || { echo "case $CASE: a case branch left"; exit 1; }
  pair_branch "$R" "case-$CASE"
  [ "$PAIR_SHA" = "$(git -C "$O" rev-parse main)" ] || { echo "case $CASE: the saved sha"; exit 1; }
  echo "$CASE" >"$R/b.txt" && git -C "$R" add b.txt && git -C "$R" commit -qm "case $CASE" && git -C "$R" push -q
  [ -n "$(git -C "$O" branch --list "case-$CASE")" ] || { echo "case $CASE: not pushed"; exit 1; }
  pair_back "$W" base
  [ -z "$(git -C "$O" branch --list "case-$CASE")" ] || { echo "case $CASE: the remote branch left"; exit 1; }
done
[ "$(wc -l <"$LOG")" -eq 1 ] || { echo "built $(wc -l <"$LOG") times"; exit 1; }
echo ok
"""
        done = subprocess.run(
            ['bash', '-c', script, 'pair', support.LIB, base], capture_output=True, text=True, check=False
        )
        self.assertEqual((done.returncode, done.stdout.strip()), (0, 'ok'), done.stdout + done.stderr)


class PairHelperTest(unittest.TestCase):
    """marks.Pair and marks.case() in a unittest class: one pair for the class, built once, back before each case."""

    @classmethod
    def setUpClass(cls):
        """The pair of the class, not built yet: the first case builds it."""
        cls.base = os.path.realpath(tempfile.mkdtemp(prefix='repo-marks-py-'))
        cls.pair = marks.Pair(os.path.join(cls.base, 'world'), cls.build)

    @classmethod
    def tearDownClass(cls):
        """Removes the pair and its store."""
        support.remove(cls.base)

    @staticmethod
    def build(root):
        """A bare remote and its local repository on main, one commit pushed."""
        remote, local = os.path.join(root, 'acme.git'), os.path.join(root, 'acme')
        git(root, 'init', '-q', '--bare', '-b', 'main', remote)
        git(root, 'init', '-q', '-b', 'main', local)
        write(os.path.join(local, 'a.txt'), 'one\n')
        git(local, 'add', 'a.txt')
        git(local, 'commit', '-q', '-m', 'chore: one')
        git(local, 'remote', 'add', 'origin', remote)
        git(local, 'push', '-q', '-u', 'origin', 'main')

    def case_on_a_branch(self, branch):
        """Readies the pair, checks it at the mark, and works on a new branch pushed to the remote."""
        marks.case(self, self.pair)
        local, remote = os.path.join(self.pair.root, 'acme'), os.path.join(self.pair.root, 'acme.git')
        self.assertEqual(git(remote, 'branch', '--list', 'case-*'), '')
        self.assertEqual(self.pair.branch(local, branch), git(remote, 'rev-parse', 'main'))
        write(os.path.join(local, 'b.txt'), branch + '\n')
        git(local, 'add', 'b.txt')
        git(local, 'commit', '-q', '-m', f'feat: {branch}')
        git(local, 'push', '-q')
        self.assertEqual(self.pair.builds, 1)

    def test_first_case(self):
        """A case on its own branch."""
        self.case_on_a_branch('case-first')

    def test_second_case(self):
        """Another case, which finds no branch of the first."""
        self.case_on_a_branch('case-second')


if __name__ == '__main__':
    unittest.main()
