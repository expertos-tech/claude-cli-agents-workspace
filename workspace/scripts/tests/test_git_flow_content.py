"""Unit tests of scripts/git-flow.py that need no git binary: the content half of the merge lock (a cherry-pick by
patch-id or by its change blocks, a squash), the parser of change blocks, the reads of the Git class on a scripted git,
and the session walk on a fake /proc (Linux) and a fake ps (macOS). The coverage image has no git, so these are what
it measures; test_git_flow.py's TestContent proves the same rules on real repositories. Names are invented
(billing-api, acme).
"""

import contextlib
import hashlib
import io
import os
import runpy
import subprocess
import sys
import unittest
from unittest import mock

from test_git_flow import Base, Completed, FakeGit, FakeRepo, gf

SHA_A = 'a' * 40
SHA_B = 'b' * 40
SHA_256 = 'c' * 64
DIFF_ID = 'd' * 40


def edit(at, word, context='line'):
    """A hunk rewriting three lines after line at with word, between two context lines."""
    return (
        [f' {context} {at}']
        + [f'-line {at + n + 1}' for n in range(3)]
        + [f'+{word} {n}' for n in range(3)]
        + [f' {context} {at + 4}']
    )


class ContentRepo(FakeRepo):
    """A FakeRepo whose commits carry a diff: {file: [hunk, ...]} with each hunk its lines (' ', '+', '-'), or
    {file: 'data'} for a binary file."""

    def __init__(self):
        """An empty repository, no diff read yet."""
        super().__init__()
        self.diffs = {}
        self.reads = []

    def change(self, parent, diff):
        """Adds a commit on parent with the diff; returns its sha."""
        sha = self.commit(parent)
        self.diffs[sha] = diff
        return sha


def render(sha, diff):
    """The lines of git log -p (PATCH_LOG) for one commit."""
    lines = [f'commit {sha}', '']
    for name in sorted(diff):
        body = diff[name]
        lines += [f'diff --git a/{name} b/{name}', 'index 1111111..2222222 100644']
        if isinstance(body, str):
            lines += ['GIT binary patch', f'literal {len(body)}', body, '', 'literal 0', 'HcmV?d00001', '']
            continue
        lines += [f'--- a/{name}', f'+++ b/{name}']
        for hunk in body:
            lines += ['@@ -1,5 +1,5 @@ def billing():'] + hunk
    return lines


def patch_id(diff):
    """A stand-in of git patch-id --stable: the files and every diff line, context included, whitespace left out;
    None for a commit that changes nothing."""
    if not diff:
        return None
    digest = hashlib.sha1()
    for name in sorted(diff):
        body = diff[name]
        digest.update(name.encode())
        for line in [body] if isinstance(body, str) else [line for hunk in body for line in hunk]:
            digest.update(''.join(line.split()).encode())
    return digest.hexdigest()


class ContentGit(FakeGit):
    """FakeGit with the content reads: the files each commit changes and the text of its patch."""

    def changed_files(self, *revs):
        """{sha: frozenset of its files} of the commits reachable from revs[0] and from none of the ^revs, newest
        first, merges left out (as git log --no-merges)."""
        tip, stops = revs[0], [rev[1:] for rev in revs[1:]]
        keep = self.repo.ancestors(tip)
        for stop in stops:
            keep -= self.repo.ancestors(stop)
        return {
            sha: frozenset(self.repo.diffs.get(sha, {}))
            for sha in reversed(self.repo.order)
            if sha in keep and len(self.repo.parents[sha]) < 2
        }

    def patches(self, shas):
        """The log text of exactly those commits, and their patch ids; records what was read in full."""
        self.repo.reads.append(list(shas))
        lines = [line for sha in shas for line in render(sha, self.repo.diffs.get(sha, {}))]
        ids = {sha: patch_id(self.repo.diffs.get(sha, {})) for sha in shas}
        return '\n'.join(lines) + '\n', {sha: pid for sha, pid in ids.items() if pid}


class ContentBase(Base):
    """main at the root, qa one candidate ahead, developer two commits ahead of qa (app.txt and lib.txt, three changed
    lines each), Git answered by ContentGit."""

    def setUp(self):
        """The repository and the patched Git."""
        self.repo = ContentRepo()
        self.root = self.repo.commit()
        self.rc = self.repo.change(self.root, {'rc.txt': [['+rc']]})
        self.d1 = self.repo.change(self.rc, {'app.txt': [edit(3, 'app')]})
        self.d2 = self.repo.change(self.d1, {'lib.txt': [edit(12, 'lib')]})
        self.set('main', self.root)
        self.set('qa', self.rc)
        self.set('developer', self.d2)
        patcher = mock.patch.object(gf, 'Git', lambda path: ContentGit(self.repo))
        patcher.start()
        self.addCleanup(patcher.stop)

    def on(self, branch, start, *diffs):
        """Commits each diff in a line on start and points the branch at the last; returns the shas."""
        shas = []
        for diff in diffs:
            start = self.repo.change(start, diff)
            shas.append(start)
        self.set(branch, start)
        return shas

    @staticmethod
    def merge(branch, destination):
        """The arguments of check-merge of the branch into the destination."""
        return ['check-merge', '--repo', '.', branch, destination]

    def passes(self, branch, destination):
        """The branch enters its destination."""
        self.assertIn(f'ok: {branch} into {destination}', self.answer(*self.merge(branch, destination)))

    def carries(self, branch, destination, *parts):
        """The branch is refused, each part in the one-line reason."""
        self.assert_refused(self.merge(branch, destination), *parts)


class TestCherryPick(ContentBase):
    """A commit of another permanent branch copied into the branch under another sha."""

    def test_the_same_patch_is_refused_naming_both_commits_and_the_way_out(self):
        """A cherry-pick of developer into a qa fix: the one-line refusal names the copy, the original and what to
        do."""
        own, copy = self.on('fix-qa/login-null', self.rc, {'notes.txt': [edit(0, 'fix')]}, self.repo.diffs[self.d1])
        self.carries(
            'fix-qa/login-null', 'qa',
            'fix-qa/login-null carries 1 commit(s) of developer that qa does not have, by their content '
            '(a cherry-pick or a squash)',
            f'its commit {copy[:12]} is the same change as {self.d1[:12]} of developer',
            'a fix-qa/<slug> branch brings only its own commits',
            'start it again from git-flow.py start and bring only its own changes (git cherry-pick of its own commits)',
        )  # fmt: skip
        self.assertNotIn(own[:12], self.run_main(*self.merge('fix-qa/login-null', 'qa'))[2])

    def test_other_whitespace_and_context_do_not_hide_it(self):
        """Another patch id (the context lines differ), the same change blocks: still the same change."""
        hunk = edit(3, 'app', context='other')
        hunk[4] = '+  app   0'
        diff = {'app.txt': [hunk]}
        self.assertNotEqual(patch_id(diff), patch_id(self.repo.diffs[self.d1]))
        (copy,) = self.on('fix-qa/x', self.rc, diff)
        self.carries('fix-qa/x', 'qa', f'its commit {copy[:12]} is the same change as {self.d1[:12]} of developer')

    def test_a_binary_file_copied_is_the_same_change(self):
        """A binary patch matches by its patch id and by its data."""
        logo = self.repo.change(self.d2, {'logo.png': 'zcmV?d00001logo'})
        self.set('developer', logo)
        self.on('fix-qa/x', self.rc, {'logo.png': 'zcmV?d00001logo'})
        self.carries('fix-qa/x', 'qa', f'is the same change as {logo[:12]} of developer')
        self.on('fix-qa/y', self.rc, {'logo.png': 'zcmV?d00001other'})
        self.passes('fix-qa/y', 'qa')

    def test_a_production_fix_copied_into_an_ordinary_branch(self):
        """A fix of main that has not gone down, cherry-picked into feat/: a commit of main."""
        fix = self.repo.change(self.root, {'notes.txt': [edit(15, 'prod')]})
        self.set('main', fix)
        self.on('feat/x', self.d2, {'notes.txt': [edit(15, 'prod')]})
        self.carries('feat/x', 'developer', 'carries 1 commit(s) of main that developer does not have',
                     f'is the same change as {fix[:12]} of main')  # fmt: skip


class TestSquash(ContentBase):
    """A commit of the branch holding every change block of a commit of another permanent branch."""

    def test_a_squash_of_two_commits_is_refused_counting_both(self):
        """git merge --squash developer: one commit with the blocks of d1 and d2, more files too."""
        squash = {'app.txt': [edit(3, 'app')], 'lib.txt': [edit(12, 'lib')], 'notes.txt': [edit(6, 'more')]}
        (commit,) = self.on('fix-qa/x', self.rc, squash)
        self.carries('fix-qa/x', 'qa', 'carries 2 commit(s) of developer', f'its commit {commit[:12]} holds the '
                     'whole change of')  # fmt: skip

    def test_a_block_inside_a_larger_block_of_the_same_file(self):
        """The squashed block grew on its edges (an adjacent change of the branch): the run of d1 is still there."""
        hunk = edit(3, 'app')
        hunk[1:1] = ['-line 3b']
        hunk[-1:-1] = ['+app extra']
        self.on('fix-qa/x', self.rc, {'app.txt': [hunk]})
        self.carries('fix-qa/x', 'qa', 'carries 1 commit(s) of developer', f'holds the whole change of {self.d1[:12]}')

    def test_the_same_lines_elsewhere_or_in_another_order_pass(self):
        """Another file, or the lines of the block in another order or split by a context line: not the change."""
        self.on('fix-qa/x', self.rc, {'notes.txt': [edit(3, 'app')], 'app.txt': [edit(9, 'own')]})
        self.passes('fix-qa/x', 'qa')
        reordered = edit(3, 'app')
        reordered[1:7] = reversed(reordered[1:7])
        self.on('fix-qa/y', self.rc, {'app.txt': [reordered]})
        self.passes('fix-qa/y', 'qa')
        split = edit(3, 'app')
        split.insert(4, ' line 6b')
        self.on('fix-qa/z', self.rc, {'app.txt': [split]})
        self.passes('fix-qa/z', 'qa')

    def test_three_lines_is_the_least_a_squash_counts(self):
        """A commit of three changed lines inside a larger block counts; one of two lines does not, unless the very
        same change."""
        three = self.repo.change(self.d2, {'notes.txt': [[' line 20', '+a = 1', '+b = 2', '+c = 3']]})
        self.set('developer', three)
        self.on('fix-qa/x', self.rc, {'notes.txt': [[' line 19', '+own', '+a = 1', '+b = 2', '+c = 3', '+end']]})
        self.carries('fix-qa/x', 'qa', f'holds the whole change of {three[:12]}')
        two = self.repo.change(self.d2, {'notes.txt': [[' line 20', '+import os', '+import re']]})
        self.set('developer', two)
        self.on('fix-qa/y', self.rc, {'notes.txt': [[' line 19', '+own', '+import os', '+import re', '+end']]})
        self.passes('fix-qa/y', 'qa')
        self.on('fix-qa/z', self.rc, {'notes.txt': [[' moved 1', '+import os', '+import re']]})
        self.carries('fix-qa/z', 'qa', f'is the same change as {two[:12]}')


class TestOwnCommits(ContentBase):
    """What the content half lets through, and what it reads."""

    def test_the_branchs_own_commits_pass(self):
        """Changes of its own, in the files developer changed too: no copy, nothing refused."""
        self.on('fix-qa/x', self.rc, {'notes.txt': [edit(0, 'fix')]}, {'app.txt': [edit(15, 'fix')]})
        self.passes('fix-qa/x', 'qa')
        self.assertIn('2 commit(s) of its own', self.answer(*self.merge('fix-qa/x', 'qa')))
        self.on('feat/x', self.d2, {'app.txt': [edit(3, 'better')]})
        self.passes('feat/x', 'developer')

    def test_a_branch_with_no_commit_of_its_own(self):
        """At the tip of its destination: nothing to read."""
        self.set('feat/x', self.d2)
        self.assertIn('0 commit(s) of its own', self.answer(*self.merge('feat/x', 'developer')))
        self.assertEqual(self.repo.reads, [])

    def test_only_the_commits_that_could_be_held_are_read_in_full(self):
        """A commit of another branch is read only when every file it changes is changed by one commit of the branch;
        none: no patch is read at all."""
        self.on('fix-qa/x', self.rc, {'notes.txt': [edit(0, 'fix')]})
        self.passes('fix-qa/x', 'qa')
        self.assertEqual(self.repo.reads, [])
        (own,) = self.on('fix-qa/y', self.rc, {'app.txt': [edit(15, 'fix')], 'notes.txt': [edit(0, 'fix')]})
        self.passes('fix-qa/y', 'qa')
        self.assertEqual(self.repo.reads, [[own, self.d1]])

    def test_a_merge_commit_of_the_branch_is_not_judged_by_content(self):
        """The resolution of a merge is not read: merges are left out of both sides."""
        merge = self.repo.commit(self.rc, self.root)
        self.repo.diffs[merge] = {'app.txt': [edit(3, 'app')]}
        self.set('fix-qa/x', merge)
        self.passes('fix-qa/x', 'qa')


class TestWayDownContent(ContentBase):
    """The fix a way down takes down passes by sha and by content; nothing else of the upper branch does."""

    def setUp(self):
        """qa with a fix and a later fix after the candidate."""
        super().setUp()
        self.fix = self.repo.change(self.rc, {'notes.txt': [edit(8, 'qafix')]})
        self.later = self.repo.change(self.fix, {'rc.txt': [[' rc', '+later', '+qa', '+fix']]})
        self.set('qa', self.later)
        self.branch = f'fix-qa-{self.fix[:7]}/login-null'
        self.merged = self.repo.commit(self.d2, self.fix)

    def test_a_copy_of_its_own_fix_passes(self):
        """The fix merged, then its change again by hand: the fix's range is left out, so the copy is no copy of qa."""
        self.on(self.branch, self.merged, {'notes.txt': [edit(8, 'qafix', context='moved')]})
        self.passes(self.branch, 'developer')
        self.on('feat/x', self.d2, {'notes.txt': [edit(8, 'qafix', context='moved')]})
        self.carries('feat/x', 'developer', f'is the same change as {self.fix[:12]} of qa')

    def test_a_later_fix_of_the_upper_branch_is_refused(self):
        """A cherry-pick of a qa commit after the fix: refused as a commit of qa."""
        self.on(self.branch, self.merged, {'notes.txt': [edit(8, 'adjusted')]}, self.repo.diffs[self.later])
        self.carries(self.branch, 'developer', 'carries 1 commit(s) of qa', f'{self.later[:12]} of qa')


class TestChangeBlocks(unittest.TestCase):
    """The parser of a PATCH_LOG text."""

    def blocks(self, *lines):
        """The change blocks of the lines joined as a log text."""
        return gf.change_blocks('\n'.join(lines) + '\n')

    def test_an_empty_text_or_an_empty_commit(self):
        """No commit: nothing; a commit with no diff (an empty commit, a mode change only): no block."""
        self.assertEqual(gf.change_blocks(''), {})
        self.assertEqual(
            self.blocks(f'commit {SHA_A}', '', f'commit {SHA_B}', '', 'diff --git a/run.sh b/run.sh',
                        'old mode 100644', 'new mode 100755'),
            {SHA_A: [], SHA_B: []},
        )  # fmt: skip

    def test_blocks_split_by_context_and_whitespace_left_out(self):
        """A context line ends a block; spaces inside a line are left out; a line left empty is skipped; each block
        keeps its file."""
        self.assertEqual(
            self.blocks(f'commit {SHA_A}', '', 'diff --git a/x b/x', 'index 1..2 100644', '--- a/x', '+++ b/x',
                        '@@ -1,4 +1,4 @@', ' a', '-b', '+B  b', '+\t ', ' c', '-d', '@@ -9 +9 @@', '+e',
                        'diff --git a/y b/y', '--- a/y', '+++ b/y', '@@ -1 +1 @@', '-f'),
            {SHA_A: [('diff --git a/x b/x', ('-b', '+Bb')), ('diff --git a/x b/x', ('-d',)),
                     ('diff --git a/x b/x', ('+e',)), ('diff --git a/y b/y', ('-f',))]},
        )  # fmt: skip

    def test_the_headers_are_no_change(self):
        """--- and +++ before the first hunk, the lines of a new, deleted or renamed file are headers; a removed line
        that reads like a header inside a hunk is a change."""
        self.assertEqual(
            self.blocks(f'commit {SHA_A}', '', 'diff --git a/old.sql b/new.sql', 'similarity index 90%',
                        'rename from old.sql', 'rename to new.sql', 'new file mode 100644', 'deleted file mode 100644',
                        '--- a/old.sql', '+++ b/new.sql', '@@ -1,2 +1,2 @@', '--- sql comment', '+++ plus', ' end'),
            {SHA_A: [('diff --git a/old.sql b/new.sql', ('---sqlcomment', '+++plus'))]},
        )  # fmt: skip

    def test_no_newline_at_end_of_file(self):
        """The marker inside a block does not end it."""
        self.assertEqual(
            self.blocks(f'commit {SHA_A}', '', 'diff --git a/x b/x', '@@ -1 +1 @@', '-last',
                        '\\ No newline at end of file', '+last line', '\\ No newline at end of file'),
            {SHA_A: [('diff --git a/x b/x', ('-last', '+lastline'))]},
        )  # fmt: skip

    def test_binary_patches_and_two_commits(self):
        """Each part of a binary patch is a block of its lines kept as they are; the next commit starts its own list;
        a sha256 commit line counts."""
        self.assertEqual(
            self.blocks(f'commit {SHA_A}', '', 'diff --git a/logo.png b/logo.png', 'index 1..2', 'GIT binary patch',
                        'literal 5', 'zcmV  d', '', 'literal 0', 'HcmV?d00001', '', f'commit {SHA_256}', '',
                        'diff --git a/x b/x', '@@ -1 +1 @@', '+y'),
            {SHA_A: [('diff --git a/logo.png b/logo.png', ('~literal 5', '~zcmV  d')),
                     ('diff --git a/logo.png b/logo.png', ('~literal 0', '~HcmV?d00001'))],
             SHA_256: [('diff --git a/x b/x', ('+y',))]},
        )  # fmt: skip

    def test_a_binary_patch_at_the_end_of_the_text(self):
        """No blank line after the data: the last block is closed all the same."""
        self.assertEqual(
            gf.change_blocks(f'commit {SHA_A}\ndiff --git a/b b/b\nGIT binary patch\nliteral 1\nx'),
            {SHA_A: [('diff --git a/b b/b', ('~literal 1', '~x'))]},
        )


class TestHolds(unittest.TestCase):
    """How the blocks of a branch commit carry those of another commit."""

    BIG = [('f', ('-a', '-b', '+c', '+d', '+e')), ('g', ('+z',))]

    def test_the_same_change(self):
        """The same blocks in any order, whatever their size."""
        self.assertEqual(gf.holds(self.BIG, list(reversed(self.BIG))), 'is the same change as')
        self.assertEqual(gf.holds([('g', ('+z',))], [('g', ('+z',))]), 'is the same change as')

    def test_the_whole_change_inside(self):
        """Each block a run of a block of the same file, three lines in all, across blocks too."""
        self.assertEqual(gf.holds(self.BIG, [('f', ('-b', '+c', '+d'))]), 'holds the whole change of')
        self.assertEqual(gf.holds(self.BIG, [('f', ('+d', '+e')), ('g', ('+z',))]), 'holds the whole change of')

    def test_what_is_not_held(self):
        """Nothing to hold, too small, another file, not a run, a block missing, no block of the branch."""
        self.assertEqual(gf.holds(self.BIG, []), '')
        self.assertEqual(gf.holds(self.BIG, [('f', ('+c', '+d'))]), '')
        self.assertEqual(gf.holds(self.BIG, [('g', ('-b', '+c', '+d'))]), '')
        self.assertEqual(gf.holds(self.BIG, [('f', ('-a', '+c', '+d'))]), '')
        self.assertEqual(gf.holds(self.BIG, [('f', ('-b', '+c', '+d')), ('h', ('+y',))]), '')
        self.assertEqual(gf.holds([], [('f', ('-b', '+c', '+d'))]), '')


class ScriptedGit:
    """A stand-in of subprocess.run for the Git class: answers each git command by its first argument after -C
    <repo>, and records the calls."""

    def __init__(self, **answers):
        """answers: {command with _ for -: (exit code, stdout) or an exception to raise}."""
        self.answers = {'rev_parse': (0, '.git\n'), **answers}
        self.calls = []

    def __call__(self, argv, **kwargs):
        """The fake run."""
        self.calls.append((argv, kwargs))
        answer = self.answers[argv[3].replace('-', '_')]
        if isinstance(answer, Exception):
            raise answer
        if callable(answer):
            answer = answer(argv, kwargs)
        return Completed(*answer)

    def last(self):
        """The arguments after git -C <repo> of the last call."""
        return self.calls[-1][0][3:]


class TestGitReads(unittest.TestCase):
    """The Git class on a scripted git: what it asks and how it reads the answers."""

    def git(self, **answers):
        """A Git on billing-api over a scripted git; returns (git, script)."""
        script = ScriptedGit(**answers)
        patcher = mock.patch.object(gf.subprocess, 'run', script)
        patcher.start()
        self.addCleanup(patcher.stop)
        return gf.Git('billing-api'), script

    def test_the_repository_is_checked_and_git_runs_there(self):
        """git -C <repo>, nothing on stdin, a deadline; not a repository: a usage error; git that cannot run or
        hangs: a refusal naming the repository."""
        _, script = self.git()
        argv, kwargs = script.calls[0]
        self.assertEqual(argv, ['git', '-C', 'billing-api', 'rev-parse', '--git-dir'])
        self.assertIs(kwargs['stdin'], subprocess.DEVNULL)
        self.assertEqual(kwargs['timeout'], gf.GIT_TIMEOUT)
        script.answers['rev_parse'] = (128, '')
        with self.assertRaisesRegex(gf.Usage, 'not a git repository: billing-api'):
            gf.Git('billing-api')
        for error in (OSError('no git'), subprocess.TimeoutExpired('git', 1)):
            script.answers['rev_parse'] = error
            with self.assertRaisesRegex(gf.Refused, 'git could not run in billing-api'):
                gf.Git('billing-api')

    def test_commit(self):
        """The sha of a commit, or None when git fails or answers nothing."""
        git, script = self.git(rev_parse=(0, f'{SHA_A}\n'))
        self.assertEqual(git.commit('refs/heads/qa'), SHA_A)
        self.assertEqual(script.last(), ['rev-parse', '-q', '--verify', '--end-of-options', 'refs/heads/qa^{commit}'])
        script.answers['rev_parse'] = (0, '\n')
        self.assertIsNone(git.commit('qa'))
        script.answers['rev_parse'] = (1, SHA_A)
        self.assertIsNone(git.commit('qa'))

    def test_last_tag(self):
        """Each excluded pattern asked; no tag: None."""
        git, script = self.git(describe=(0, 'v1.1.0-rc.1\n'))
        self.assertEqual(git.last_tag(SHA_A, ['ai-workspace-migration/*', 'x/*']), 'v1.1.0-rc.1')
        self.assertEqual(script.last(), ['describe', '--tags', '--abbrev=0', '--exclude', 'ai-workspace-migration/*',
                                         '--exclude', 'x/*', SHA_A])  # fmt: skip
        script.answers['describe'] = (128, '')
        self.assertIsNone(git.last_tag(SHA_A, []))

    def test_rev_list_and_is_ancestor(self):
        """rev-list with and without the excluded tip; a failure refuses; merge-base answers by its exit code."""
        git, script = self.git(rev_list=(0, f'{SHA_A}\n{SHA_B}\n'), merge_base=(0, ''))
        self.assertEqual(git.rev_list(SHA_A, SHA_B), [SHA_A, SHA_B])
        self.assertEqual(script.last(), ['rev-list', SHA_A, f'^{SHA_B}'])
        git.rev_list(SHA_A)
        self.assertEqual(script.last(), ['rev-list', SHA_A])
        self.assertTrue(git.is_ancestor(SHA_B, SHA_A))
        self.assertEqual(script.last(), ['merge-base', '--is-ancestor', SHA_B, SHA_A])
        script.answers['merge_base'] = (1, '')
        self.assertFalse(git.is_ancestor(SHA_A, SHA_B))
        script.answers['rev_list'] = (128, '')
        with self.assertRaisesRegex(gf.Refused, 'git rev-list failed in billing-api'):
            git.rev_list(SHA_A)

    def test_changed_files(self):
        """The files of each commit of git log --name-only, merges and renames left out; a commit with no file has an
        empty set; a line before the first commit is no file; a failing git refuses."""
        out = f'stray\ncommit {SHA_A}\n\napp.txt\nsrc/lib.py\ncommit {SHA_256}\n\ncommit {SHA_B}\n\napp.txt\n'
        git, script = self.git(log=(0, out))
        self.assertEqual(
            git.changed_files(SHA_A, f'^{SHA_B}'),
            {SHA_A: frozenset({'app.txt', 'src/lib.py'}), SHA_256: frozenset(), SHA_B: frozenset({'app.txt'})},
        )
        self.assertEqual(script.last(), ['log', '--no-merges', '--no-renames', '--format=commit %H', '--name-only',
                                         SHA_A, f'^{SHA_B}', '--'])  # fmt: skip
        script.answers['log'] = (128, '')
        with self.assertRaisesRegex(gf.Refused, 'git log failed in billing-api'):
            git.changed_files(SHA_A)

    def test_patches(self):
        """The log of exactly the shas given on stdin, its text fed to patch-id; the ids by commit, any other line of
        patch-id left out."""
        text = f'commit {SHA_A}\n\ndiff --git a/x b/x\n'
        git, script = self.git(log=(0, text), patch_id=(0, f'{DIFF_ID} {SHA_A}\nwarning: odd line here\n\n'))
        self.assertEqual(git.patches([SHA_A, SHA_B]), (text, {SHA_A: DIFF_ID}))
        (log_argv, log_kwargs), (id_argv, id_kwargs) = script.calls[-2:]
        self.assertEqual(log_argv[3:], [*gf.PATCH_LOG, '--no-walk=unsorted', '--stdin'])
        self.assertEqual(log_kwargs['input'], f'{SHA_A}\n{SHA_B}\n')
        self.assertNotIn('stdin', log_kwargs)
        self.assertEqual((id_argv[3:], id_kwargs['input']), (['patch-id', '--stable'], text))
        script.answers['patch_id'] = (1, '')
        with self.assertRaisesRegex(gf.Refused, 'git patch-id failed'):
            git.patches([SHA_A])


class FakeProc:
    """A fake /proc: {pid: (stat, cmdline bytes or None when unreadable, exe or None when unreadable)}."""

    def __init__(self, table):
        """Keeps the table."""
        self.table = table

    def open(self, path, mode='r', **kwargs):
        """open() of /proc/<pid>/stat or cmdline."""
        _, _, pid, leaf = path.split('/')
        entry = self.table.get(int(pid))
        if entry is None:
            raise FileNotFoundError(path)
        if leaf == 'stat':
            return io.StringIO(entry[0])
        if entry[1] is None:
            raise PermissionError(path)
        return io.BytesIO(entry[1])

    def readlink(self, path):
        """os.readlink of /proc/<pid>/exe."""
        exe = self.table[int(path.split('/')[2])][2]
        if exe is None:
            raise PermissionError(path)
        return exe

    @contextlib.contextmanager
    def mounted(self):
        """The fake in place of /proc, on a Linux machine."""
        with mock.patch.object(gf, 'open', self.open, create=True), \
                mock.patch.object(gf.os, 'readlink', self.readlink), \
                mock.patch.object(gf.os.path, 'isdir', return_value=True):  # fmt: skip
            yield


def proc(pid, parent, comm, args, exe='/usr/bin/x'):
    """One entry of FakeProc: the stat line, the NUL-separated command line, the executable."""
    cmdline = None if args is None else b''.join(arg.encode() + b'\0' for arg in args)
    return pid, (f'{pid} ({comm}) S {parent} {pid} {pid} 0 -1 4194304', cmdline, exe)


CLI = '/usr/lib/node_modules/@anthropic-ai/claude-code/cli.js'


def unread(pid):
    """The answer of the session walk that cannot read a process."""
    return f'cannot tell (process {pid} cannot be read), the locks hold'


class TestSessionWalk(unittest.TestCase):
    """The walk up the process tree, read the way each system offers it."""

    def linux(self, *entries):
        """session_reason of pid 40 on a fake /proc of the entries."""
        fake = FakeProc(dict(entries))
        with fake.mounted():
            return gf.session_reason({}, pid=40)

    def test_linux_a_node_process_running_the_package(self):
        """git under bash under node running Claude Code's cli.js: a session, naming the process."""
        self.assertEqual(
            self.linux(proc(40, 30, 'git', ['git', 'commit']), proc(30, 20, 'bash', ['bash']),
                       proc(20, 10, 'node', ['node', CLI, '--resume'], '/usr/bin/node'),
                       proc(10, 1, 'systemd', ['/sbin/init'])),
            'process 20 (node) is Claude Code',
        )  # fmt: skip

    def test_linux_the_native_build_by_its_executable(self):
        """A command name of a version, the executable in .../claude/versions/: a session."""
        build = '/opt/acme/.local/share/claude/versions/2.1.0'
        self.assertEqual(self.linux(proc(40, 20, 'git', ['git']), proc(20, 1, '2.1.0', ['2.1.0'], build)),
                         'process 20 (2.1.0) is Claude Code')  # fmt: skip

    def test_linux_a_command_name_with_parentheses(self):
        """The command name is read up to the last ) of the stat line."""
        self.assertEqual(self.linux(proc(40, 20, 'tmux: (x) y', ['tmux']), proc(20, 1, 'claude', ['claude'])),
                         'process 20 (claude) is Claude Code')  # fmt: skip

    def test_linux_what_cannot_be_read_keeps_the_locks(self):
        """W-3 of 2026-12-05: a command line that cannot be read, a stat with no parent or a parent that is no
        number, a process gone: the walk cannot tell, and the locks hold. An executable the kernel does not show
        (systemd --user above a desktop terminal) only leaves out the check of the native build: the walk goes on."""
        self.assertEqual(self.linux(proc(40, 20, '2.1.0', ['2.1.0'], None), proc(20, 1, 'systemd', ['systemd'], None)),
                         '')  # fmt: skip
        above = proc(20, 1, 'bash', ['bash'])
        for broken in (
            proc(40, 20, 'git', None),
            (40, ('40 (git)', b'git\0', '')),
            (40, ('40 (git) S x 40', b'git\0', '')),
        ):
            self.assertEqual(self.linux(broken, above), unread(40), broken)
        self.assertEqual(self.linux(above), unread(40))
        self.assertEqual(self.linux(proc(40, 20, 'git', ['git'])), unread(20))

    def test_macos_a_node_process_running_the_package(self):
        """ps of each pid: the parent and the command name, then the arguments; node running cli.js is found, and the
        app's claude by its command name."""
        tree = {40: (30, 'git', 'git commit'), 30: (20, '-zsh', '-zsh'),
                20: (10, '/opt/homebrew/bin/node', f'node {CLI}'), 10: (1, 'launchd', '/sbin/launchd')}  # fmt: skip
        self.assertEqual(self.macos(tree), 'process 20 (node) is Claude Code')
        tree[20] = (10, '/Applications/Claude Code.app/Contents/MacOS/claude', '/Applications/Claude Code.app/x')
        self.assertEqual(self.macos(tree), 'process 20 (claude) is Claude Code')

    def test_macos_ps_failing_keeps_the_locks(self):
        """W-3 of 2026-12-05: a pid ps does not know, a ps of the arguments that fails, a ps that hangs: the walk
        cannot tell, and the locks hold; a walk that reaches launchd's parent, pid 1, is no session."""
        self.assertEqual(self.macos({40: (30, 'git', 'git')}), unread(30))
        self.assertEqual(self.macos({40: (1, 'git', 'git')}), '')
        self.assertEqual(self.macos({40: (1, 'git', None)}), unread(40))
        hangs = mock.Mock(side_effect=subprocess.TimeoutExpired('ps', gf.PS_TIMEOUT))
        self.assertIsNone(gf.ps_info(40, run=hangs))

    def macos(self, tree):
        """session_reason of pid 40 over a fake ps of the tree {pid: (parent, comm, args, None when ps of the
        arguments fails)}."""

        def ps(argv, **kwargs):
            """The fake ps: the fields asked of the pid asked."""
            entry = tree.get(int(argv[-1]))
            if entry is None:
                return Completed(1, '')
            if 'ppid=' in argv:
                return Completed(0, f'{entry[0]:>5} {entry[1]}\n')
            return Completed(1, '') if entry[2] is None else Completed(0, f'{entry[2]}\n')

        return gf.session_reason({}, pid=40, read=lambda pid: gf.ps_info(pid, run=ps))

    def test_w3_a_loop_cannot_tell_and_the_locks_hold(self):
        """W-3 of 2026-12-05: a parent that points back: each process read once, then "cannot tell" (exit 0, the
        locks hold), as for a reader that fails; only a walk that reaches pid 1 is no session (exit 1)."""
        reads = []
        table = {40: (30, 'bash', ['bash'], ''), 30: (40, 'tmux', ['tmux'], '')}

        def read(pid):
            """Records each read."""
            reads.append(pid)
            return table.get(pid)

        with mock.patch.object(gf.os, 'getppid', return_value=40), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(gf.cmd_session({}, read), gf.EXIT_OK)
            self.assertEqual(gf.cmd_session({}, mock.Mock(side_effect=OSError('gone'))), gf.EXIT_OK)
            table[30] = (1, 'tmux', ['tmux'], '')
            self.assertEqual(gf.cmd_session({}, read), gf.EXIT_REFUSED)
        self.assertEqual(reads, [40, 30, 40, 30])
        self.assertEqual(out.getvalue().splitlines(), [
            'session: cannot tell (a loop in the parent chain at process 40), the locks hold',
            'session: cannot tell (OSError), the locks hold',
            'no session',
        ])  # fmt: skip

    def test_runtimes_and_package_files(self):
        """Any JavaScript runtime running a script file of the package; a folder of the package or another runtime is
        not."""
        self.assertTrue(gf.is_claude('bun', ['bun', CLI]))
        self.assertTrue(gf.is_claude('MainThread', ['/usr/bin/nodejs', CLI.replace('cli.js', 'cli.mjs')]))
        self.assertFalse(gf.is_claude('node', ['node', '/usr/lib/node_modules/@anthropic-ai/claude-code/']))
        self.assertFalse(gf.is_claude('python3', ['python3', CLI]))
        self.assertFalse(gf.is_claude('', []))


class TestEdges(Base):
    """What the other tests leave out: a ref with no old and no new sha, and the script run as a program."""

    def test_a_tag_with_neither_old_nor_new_is_allowed(self):
        """Nothing moves."""
        self.assertEqual(self.answer('check-ref', 'refs/tags/v1.2.0', '0' * 40, '0' * 40), 'ok: refs/tags/v1.2.0')

    def test_run_as_a_program(self):
        """python3 git-flow.py type feat/x exits 0 with the type."""
        with mock.patch.object(sys, 'argv', ['git-flow.py', 'type', 'feat/x']), \
                contextlib.redirect_stdout(io.StringIO()) as out, self.assertRaises(SystemExit) as done:  # fmt: skip
            runpy.run_path(os.path.join(os.path.dirname(gf.__file__), 'git-flow.py'), run_name='__main__')
        self.assertEqual((done.exception.code, out.getvalue()), (gf.EXIT_OK, 'ordinary\n'))


if __name__ == '__main__':
    unittest.main()
