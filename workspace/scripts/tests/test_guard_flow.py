"""Unit tests of scripts/guard_flow.py, in-process so the coverage gate measures them (no git binary is needed: the
repository is a fake). The wiring in the Bash guard is tested in test_guard_bash.py; the facade, the guard and the hooks
of a real clone, end to end, in scripts/tests/git-flow/groups/guard.sh. Names are invented (billing-api).
"""

import contextlib
import importlib.util
import io
import json
import os
import shlex
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location('guard_flow_under_test', SCRIPTS / 'guard_flow.py')
gf = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(gf)

# Words a refusal must never hold: a hint at a way around the locks.
NEVER_SAID = ('override', 'release', 'human')


class FakeRepo:
    """A repository for the judges: the branch HEAD is on, local tags, known branches, aliases and existing paths."""

    def __init__(self, head='feat/login-null', tags=(), branches=(), aliases=None, paths=(), recorded=()):
        """Keeps what the judges may ask."""
        self.current, self.tags, self.branches = head, set(tags), set(branches)
        self.aliases, self.paths, self.recorded = aliases or {}, set(paths), set(recorded)

    def head(self):
        """The branch HEAD is on."""
        return self.current

    def tag_sha(self, name):
        """A sha for a known local tag."""
        return 'a' * 40 if name in self.tags else ''

    def knows_branch(self, name):
        """True for a known branch."""
        return name in self.branches

    def alias(self, name):
        """The alias of that name, or ''."""
        return self.aliases.get(name, '')

    def is_path(self, word):
        """True for a known path."""
        return word in self.paths

    def records(self, name):
        """True for a branch that holds the record of the clone."""
        return name in self.recorded


def judged(line, repo=None):
    """The verdict on a git command line (the words after git), in a clone with the repository given."""
    words = line.split()
    return gf.verdict(words[0], words[1:], repo or FakeRepo())


def neutral(test, reason):
    """Asserts a refusal that says why without naming the variable or suggesting a way around the locks."""
    test.assertTrue(reason, reason)
    for word in NEVER_SAID:
        test.assertNotIn(word, reason.lower(), reason)


class ReasonTests(unittest.TestCase):
    def test_the_reasons_are_neutral(self):
        for reason in (gf.HOOKS_REASON, gf.CONFIG_HOOKS_REASON, gf.CONFIG_HOOKS_OTHER_REASON, gf.GLOBAL_HOOKS_REASON,
                       gf.CONFIG_CLONE_REASON, gf.GIT_FOLDER_REASON):  # fmt: skip
            neutral(self, reason)
        self.assertFalse(hasattr(gf, 'names_release'), 'no text is read for a release: there is none')

    def test_the_reasons_end_in_a_sentence(self):
        # e2e of git-flow: the refusal of core.hooksPath ended "keep the hooks open wrote".
        for reason in (gf.CONFIG_HOOKS_REASON, gf.CONFIG_HOOKS_OTHER_REASON):
            self.assertNotRegex(reason, r'(hooks|configuration) open wrote', reason)
            self.assertIn('that open wrote', reason)
        self.assertTrue(gf.PROJECTS_HINT.startswith(' ') and gf.PROJECTS_HINT.endswith('.'))
        neutral(self, gf.PROJECTS_HINT)


class OptionTests(unittest.TestCase):
    def test_commit_options(self):
        self.assertEqual(gf.commit_options(['-m', 'x', '-n']), ({'-m', '-n'}, []))
        self.assertEqual(gf.commit_options(['-nm', 'x', 'a.txt']), ({'-n', '-m'}, ['a.txt']))
        self.assertEqual(gf.commit_options(['-mx', '--', 'b']), ({'-m'}, ['b']))
        self.assertEqual(gf.commit_options(['-uno', '--message=x']), ({'-u', '--message'}, []))
        self.assertEqual(gf.commit_options(['--author', 'a b', '-']), ({'--author'}, ['-']))

    def test_options_split_values_groups_and_the_end_of_options(self):
        flags, words, kept = gf.options(['-qb', 'feat/x', 'main', '--', 'f'], {'-b'}, {'-b'})
        self.assertEqual((flags, words, kept), ({'-q', '-b'}, ['main', 'f'], {'-b': 'feat/x'}))
        self.assertEqual(gf.options(['-bqa'], {'-b'}, {'-b'})[2], {'-b': 'qa'})
        self.assertEqual(gf.options(['--orphan=main'], {'--orphan'}, {'--orphan'})[2], {'--orphan': 'main'})
        self.assertEqual(gf.options(['--orphan', 'qa'], {'--orphan'}, {'--orphan'})[2], {'--orphan': 'qa'})
        self.assertEqual(gf.options(['-b'], {'-b'}, {'-b'})[2], {'-b': ''})
        self.assertEqual(gf.options(['--onto'], {'--onto'})[1], [])

    def test_hooks_skipped(self):
        for line in (
            'push --no-verify', 'push --no-ve origin x', 'commit --no-verify -m x', 'commit -n -m x',
            'commit -anm x', 'merge --no-verify feat/x', 'pull --no-verify',
        ):  # fmt: skip
            words = line.split()
            reason = gf.skips_hooks(words[0], words[1:])
            self.assertIn('--no-verify', reason, line)
            neutral(self, reason)
        for line in ('push --no-thin', 'commit -m -n', 'merge --no-verif x', 'commit -m x', 'status --no-verify'):
            words = line.split()
            self.assertIsNone(gf.skips_hooks(words[0], words[1:]), line)


class CloneJudgeTests(unittest.TestCase):
    """BR-5, AC-3: in a clone, a git command moving a permanent branch or a tag is refused with check-ref's reason."""

    def test_pushes_to_a_permanent_branch_or_of_a_tag_are_refused(self):
        repo = FakeRepo(tags={'v1.0.0', 'v1.2.0'}, branches={'feat/login-null'})
        for line in (
            'push origin HEAD:main', 'push origin HEAD:refs/heads/qa', 'push origin developer:main',
            'push origin main', 'push origin +HEAD:master', 'push origin :main', 'push origin --delete qa',
            'push origin v1.2.0', 'push origin refs/tags/v1.2.0', 'push origin --delete v1.0.0', 'push -d origin v9',
            'push origin refs/tags/v1:v2', 'push origin :refs/tags/v1.0.0', 'push --tags', 'push --follow-tags origin',
            'push --all origin', 'push --mirror', 'push origin refs/heads/*:refs/heads/*', 'push -o x origin main',
        ):  # fmt: skip
            reason = judged(line, repo)
            self.assertTrue(reason, line)
            neutral(self, reason)
        self.assertIn('only /merge, /promote and /bugfix move it', judged('push origin HEAD:main', repo))
        self.assertIn('created only by the flow', judged('push origin v1.2.0', repo))
        self.assertIn('never moves nor goes', judged('push origin --delete v1.0.0', repo))
        self.assertIn('wildcard', judged('push origin refs/heads/*:refs/heads/*', repo))

    def test_pushes_of_the_own_branch_pass(self):
        repo = FakeRepo(branches={'feat/login-null'})
        for line in (
            'push', 'push origin', 'push origin HEAD', 'push origin HEAD:feat/login-null', 'push -u origin feat/x',
            'push origin --delete feat/login-null', 'push origin HEAD:refs/notes/x', 'push origin refs/remotes/*:x',
            'push --force-with-lease=feat/x:abc origin feat/x',
        ):  # fmt: skip
            self.assertIsNone(judged(line, repo), line)

    def test_no_refspec_or_head_on_a_permanent_branch(self):
        repo = FakeRepo(head='main')
        for line in ('push', 'push origin', 'push origin HEAD', 'push origin HEAD:HEAD'):
            self.assertTrue(judged(line, repo), line)
        self.assertIsNone(judged('push origin HEAD', FakeRepo(head='')))

    def test_moves_of_the_branch_head_is_on(self):
        main = FakeRepo(head='main', paths={'a.txt'})
        for line in (
            'commit -m x', 'merge developer', 'merge --ff-only developer', 'cherry-pick abc', 'revert abc',
            'am p.mbox', 'pull', 'pull --ff-only origin main', 'rebase developer', 'reset --hard HEAD~1',
            'reset abc', 'filter-branch --tree-filter x',
        ):  # fmt: skip
            reason = judged(line, main)
            self.assertTrue(reason and reason.startswith('git '), line)
            self.assertIn('main is a permanent branch', reason, line)
        for line in (
            'merge --abort', 'rebase --abort', 'cherry-pick --quit', 'reset --hard', 'reset HEAD', 'reset a.txt',
            'reset -- abc', 'commit --help', 'am --show-current-patch',
        ):  # fmt: skip
            self.assertIsNone(judged(line, main), line)
        for line in ('commit -m x', 'merge developer', 'reset --hard HEAD~1', 'rebase developer'):
            self.assertIsNone(judged(line), line)
            self.assertIsNone(judged(line, FakeRepo(head='')), line)

    def test_rebase_and_filter_branch_of_a_named_branch(self):
        self.assertIn('git rebase of qa', judged('rebase --onto x developer qa'))
        self.assertIsNone(judged('rebase -x make developer feat/login-null'))
        self.assertIn('git filter-branch of main', judged('filter-branch --msg-filter x main'))
        self.assertIn('--all', judged('filter-branch --msg-filter x -- --all'))
        self.assertIsNone(judged('filter-branch --msg-filter x'))

    def test_branch_creation_force_rename_and_copy(self):
        for line in (
            'branch main', 'branch qa origin/qa', 'branch -f main HEAD', 'branch --force developer x', 'branch -m main',
            'branch -m qa old', 'branch -M x master', 'branch -c main copy', 'branch --copy x qa',
            'branch -t main origin/main',
        ):  # fmt: skip
            self.assertIn('is a permanent branch', judged(line), line)
        for line in (
            'branch', 'branch -a', 'branch --list main', 'branch -D developer', 'branch -d qa main', 'branch feat/x',
            'branch -f feat/x HEAD', 'branch -u origin/main', 'branch --set-upstream-to=origin/qa',
            'branch --unset-upstream', 'branch -m feat/a feat/b', 'branch --edit-description',
        ):  # fmt: skip
            self.assertIsNone(judged(line), line)

    def test_rename_of_the_recorded_branch_refused(self):
        # aiwp-cmds-switch BR-8: the record lives in branch.<name>.*, which git branch -m and -c move or copy with the
        # branch (aiwp.branch stayed put); renaming or copying the recorded branch, or onto it, would move its record.
        repo = FakeRepo(head='feat/login-null', recorded={'feat/login-null'})
        for line in ('branch -m other', 'branch -M other', 'branch -m feat/login-null other', 'branch --move other',
                     'branch -fm feat/login-null other', 'branch -M feat/x feat/login-null'):  # fmt: skip
            reason = judged(line, repo)
            self.assertIn(gf.BRANCH_RECORD_REASON, reason or '', line)
            neutral(self, reason)
        # The record read from the configuration: branch.<name>.base, or the older aiwp.branch.
        for answers in ({'branch.feat/login-null.base': (0, 'developer\n')}, {'aiwp.branch': (0, 'feat/login-null\n')}):
            run = KeyRun(answers)
            reader = gf.GitReader(['git', '-C', '/c'], '/c', run, head='feat/login-null')
            self.assertEqual(gf.verdict('branch', ['-m', 'other'], reader), 'git branch of feat/login-null: '
                             + gf.BRANCH_RECORD_REASON, answers)  # fmt: skip

    def test_copy_of_the_recorded_branch_refused(self):
        repo = FakeRepo(head='feat/login-null', recorded={'feat/login-null'})
        for line in ('branch -c other', 'branch -C other', 'branch --copy feat/login-null other',
                     'branch -C feat/x feat/login-null'):  # fmt: skip
            self.assertIn(gf.BRANCH_RECORD_REASON, judged(line, repo) or '', line)

    def test_rename_of_a_branch_with_no_record_free(self):
        repo = FakeRepo(head='feat/login-null', recorded={'feat/login-null'})
        for line in ('branch -m feat/a feat/b', 'branch -c feat/a feat/b', 'branch --unset-upstream',
                     'branch -u origin/feat/login-null', 'branch --edit-description', 'branch -D feat/a',
                     'branch feat/c', 'branch -f feat/c HEAD'):  # fmt: skip
            self.assertIsNone(judged(line, repo), line)
        self.assertIsNone(judged('branch -m other', FakeRepo(head='feat/a', recorded={'feat/login-null'})))
        reader = gf.GitReader(['git', '-C', '/c'], '/c', KeyRun({}), head='feat/login-null')
        self.assertIsNone(gf.verdict('branch', ['-m', 'other'], reader))
        self.assertIsNone(gf.verdict('branch', ['-m', 'other'], gf.GitReader(None, None)), 'no repository: no read')

    def test_checkout_switch_and_worktree_create_no_permanent_branch(self):
        for line in (
            'checkout -b main', 'checkout -B qa origin/qa', 'checkout --orphan developer', 'switch -c main',
            'switch -C qa', 'checkout -qbmaster', 'worktree add ../w -b main', 'worktree add -B qa ../w',
        ):  # fmt: skip
            self.assertIn('is a permanent branch', judged(line), line)
        for line in (
            'checkout main', 'switch qa', 'checkout -b feat/x main', 'checkout -- a.txt', 'worktree add ../w main',
            'worktree list', 'switch --detach main',
        ):  # fmt: skip
            self.assertIsNone(judged(line), line)

    def test_tags_are_neither_created_nor_moved(self):
        repo = FakeRepo(tags={'v1.0.0'})
        self.assertIn('created only by the flow', judged('tag v1.2.0', repo))
        self.assertIn('created only by the flow', judged('tag -a v1.2.0 -m x HEAD', repo))
        self.assertIn('never moves nor goes', judged('tag -f v1.0.0', repo))
        self.assertIn('never moves nor goes', judged('tag -f -m moved v1.0.0 HEAD', repo))
        for line in ('tag', 'tag -l', 'tag --list v*', 'tag -d v1.0.0', 'tag -v v1.0.0', 'tag --contains abc'):
            self.assertIsNone(judged(line, repo), line)

    def test_descent_tags_are_the_flows_like_version_tags(self):
        # BR-7 of bugfix-flow: the descent tag down/<tag> of a fix is made and pushed only by the flow's scripts; a
        # session's own command that makes, moves or pushes one is refused as for a version tag.
        repo = FakeRepo(tags={'down/v1.4.7'}, branches={'feat/login-null'})
        lines = (
            'tag down/v1.4.8-rc.1',
            'tag -a down/v1.4.8-rc.1 -m x HEAD',
            'push origin down/v1.4.7',
            'push origin HEAD:refs/tags/down/v1.4.8-rc.1',
            'update-ref refs/tags/down/v1.4.8-rc.1 abc',
        )
        for line in lines:
            reason = judged(line, repo)
            self.assertTrue(reason, line)
            neutral(self, reason)
        self.assertIn('created only by the flow', judged('tag down/v1.4.8-rc.1', repo))
        self.assertIn('never moves nor goes', judged('tag -f down/v1.4.7', repo))

    def test_update_ref(self):
        repo = FakeRepo(head='qa', tags={'v1.0.0'})
        for line, text in (
            ('update-ref refs/heads/main abc', 'is a permanent branch'), ('update-ref main abc', 'is a permanent'),
            ('update-ref HEAD abc', 'is a permanent branch'), ('update-ref refs/tags/v1.2.0 abc', 'only by the flow'),
            ('update-ref refs/tags/v1.0.0 abc', 'never moves'), ('update-ref --stdin', 'cannot read'),
            ('update-ref -m x refs/heads/qa abc', 'is a permanent'),
        ):  # fmt: skip
            self.assertIn(text, judged(line, repo), line)
        for line in (
            'update-ref -d refs/tags/v1.0.0', 'update-ref -d refs/heads/main', 'update-ref refs/remotes/origin/x abc',
            'update-ref --no-deref HEAD abc', 'update-ref refs/heads/feat/x abc', 'update-ref',
        ):  # fmt: skip
            self.assertIsNone(judged(line, repo), line)
        self.assertIsNone(judged('update-ref HEAD abc', FakeRepo(head='')))

    def test_fetch_into_a_permanent_branch(self):
        for line in (
            'fetch . HEAD:main',
            'fetch origin +qa:qa',
            'fetch . x:refs/heads/developer',
            'fetch . a:refs/heads/*',
        ):
            self.assertTrue(judged(line), line)
        for line in (
            'fetch', 'fetch origin main', 'fetch origin +refs/heads/main:refs/remotes/origin/main', 'fetch --depth 1 o',
            'fetch origin +refs/tags/*:refs/tags/*', 'fetch . x:', 'fetch origin refs/heads/*:refs/remotes/o/*',
        ):  # fmt: skip
            self.assertIsNone(judged(line), line)

    def test_config_of_the_hooks_folder(self):
        for line in (
            'config core.hooksPath /dev/null',
            'config --local core.hookspath x',
            'config set core.hooksPath x',
            'config --unset core.hooksPath',
        ):
            self.assertEqual(judged(line), gf.CONFIG_HOOKS_REASON, line)
        for line in (
            'config hook.pre-push.command true', 'config include.path x', 'config includeIf.onbranch:x.path y',
            'config --remove-section hook', 'config --edit', 'config -e', 'config edit', 'config unset include.path',
        ):  # fmt: skip
            self.assertEqual(judged(line), gf.CONFIG_HOOKS_OTHER_REASON, line)
        for line in ('config --get core.hooksPath', 'config get core.hooksPath', 'config user.name x', 'config -l',
                     'config user.name hook.x', 'config aiwp.branch main', 'config core.hooksPath'):  # fmt: skip
            self.assertIsNone(judged(line), line)

    def test_b4_the_line_never_writes_the_clone_settings(self):
        # qa of stage 2b, B-4: git config aiwp.branch main made main the clone's own branch for its pre-push hook. The
        # flow's scripts write aiwp.* through the facade (open), so only the line of the Bash guard refuses it.
        for line in (
            'config aiwp.branch main', 'config --unset aiwp.base', 'config set aiwp.branch main',
            'config --remove-section aiwp', 'config --rename-section aiwp x', 'config AIWP.branch x',
        ):  # fmt: skip
            words = line.split()
            self.assertEqual(gf.verdict(words[0], words[1:], FakeRepo(), line=True), gf.CONFIG_CLONE_REASON, line)
            self.assertIsNone(gf.verdict(words[0], words[1:], FakeRepo()), line)
        for args in (['--get', 'aiwp.branch'], ['aiwp.branch'], ['--local', 'aiwp.base']):
            self.assertIsNone(gf.verdict('config', args, FakeRepo(), line=True), args)
        alias = FakeRepo(aliases={'c': 'config aiwp.branch'})
        self.assertEqual(gf.verdict('c', ['main'], alias, line=True), gf.CONFIG_CLONE_REASON)

    def test_clone_keys_refuse_branch_record_write(self):
        # aiwp-cmds-switch BR-8: the record of a work branch lives in branch.<name>.<key> (workbranch record.py KEYS
        # and the product profile's record_keys), release.<key> for a release path; only the command writes it.
        lines = [f'config branch.feat/login-null.{key} x' for key in gf.RECORD_KEYS]
        lines += [f'config release.{key} x' for key in gf.RELEASE_RECORD_KEYS]
        lines += [
            'config --unset branch.feat/x.base', 'config --unset-all branch.feat/x.pushed',
            'config set branch.a.held x',
            'config unset branch.a.held-tip', 'config --local branch.a.Session s', 'config Branch.A.BASE developer',
            'config --add branch.a.scanner x', 'config --file .git/config branch.a.leave []',
            'config --remove-section branch.feat/x', 'config --rename-section branch.feat/x branch.other',
            'config --rename-section other branch.feat/x', 'config remove-section release',
            'config rename-section branch.a branch.b',
        ]  # fmt: skip
        for line in lines:
            words = line.split()
            self.assertEqual(gf.verdict(words[0], words[1:], FakeRepo(), line=True), gf.CONFIG_CLONE_REASON, line)
            self.assertIsNone(gf.verdict(words[0], words[1:], FakeRepo()), line)
        self.assertIn('fix', gf.RECORD_KEYS, 'the key of the product profile (record_keys) is in the record')

    def test_clone_keys_allow_branch_upstream(self):
        for line in (
            'config branch.feat/x.remote origin', 'config branch.feat/x.merge refs/heads/feat/x',
            'config --unset branch.feat/x.merge', 'config branch.a.description x', 'config branch.a.rebase true',
            'config branch.a.pushremote origin', 'config branch.a.basex 1', 'config branch.a.xbase 1',
            'config --get branch.a.base', 'config branch.a.base', 'config get branch.a.session', 'config release.x y',
            'config --get-regexp ^branch\\.', 'config --remove-section remote.origin',
        ):  # fmt: skip
            words = line.split()
            self.assertIsNone(gf.verdict(words[0], words[1:], FakeRepo(), line=True), line)

    def test_aliases_are_followed(self):
        repo = FakeRepo(aliases={'p': 'push origin HEAD:main', 'sh': '!git push', 'bad': 'push "x', 'loop': 'loop',
                                 'st': 'status'})  # fmt: skip
        self.assertIn('is a permanent branch', judged('p', repo))
        for line in ('st', 'status', 'push origin HEAD --help', 'unknown --help'):
            self.assertIsNone(judged(line, repo), line)
        self.assertIn('cannot be read', judged('bad', repo))
        line = gf.GitReader(
            ['git'], None, FakeRun({'config': (0, 'status\n')}), settings=[('alias.st', None), ('alias.p', 'push')]
        )
        self.assertEqual(gf.verdict('st', [], line), gf.ALIAS_UNREADABLE_REASON.format(sub='st'))
        self.assertEqual((line.alias('P'), line.alias('other')), ('push', 'status'))
        self.assertEqual(judged('sh', repo), gf.SHELL_ALIAS_REASON.format(sub='sh'))
        self.assertEqual(judged('loop', repo), gf.ALIAS_DEPTH_REASON.format(sub='loop'))
        self.assertIsNone(gf.verdict('', [], repo))
        self.assertIsNone(judged('empty', FakeRepo(aliases={'empty': ' '})))

    def test_b1_default_deny_of_what_no_judge_reads(self):
        # qa of stage 2b, B-1: git send-pack moved developer and deleted a published tag (no pre-push hook runs for it).
        for line in (
            'send-pack origin HEAD:refs/heads/developer', 'send-pack /srv/r.git :refs/tags/v1.0.0',
            'http-push https://example.com/r.git HEAD:main', 'receive-pack .', 'fast-import', 'remote-ext a b',
            'for-each-repo --config=x push', 'subtree push --prefix=a origin main', 'unknown',
            'send-pack origin HEAD:developer --help', 'send-pack origin -- --help',
        ):  # fmt: skip
            reason = judged(line)
            self.assertEqual(reason, gf.UNJUDGED_REASON.format(sub=line.split()[0]), line)
            neutral(self, reason)
        for line in ('send-pack --help', 'lfs pull', 'mergetool', 'pack-refs --all', 'hook run pre-push'):
            self.assertIsNone(judged(line), line)
        self.assertFalse(gf.asks_help('push', ['origin', '--', '--help']))
        self.assertTrue(gf.asks_help('push', ['origin', '--help']))

    def test_w4_a_push_with_an_empty_source_deletes(self):
        # qa of stage 2b, W-4: the mutant deleting = deleting (not source dropped) survived. A deletion of a name no
        # branch of the clone knows goes to the remote's tag of that name, which never goes.
        repo = FakeRepo(branches={'feat/login-null'})
        for line in ('push origin :v1.0.0', 'push origin +:v1.0.0', 'push origin :refs/tags/v1.0.0'):
            self.assertIn('never moves nor goes', judged(line, repo), line)
        self.assertEqual(gf.push_target(':v1.0.0', repo, False), ('refs/tags/v1.0.0', True))
        self.assertEqual(gf.push_target(':feat/login-null', repo, False), ('refs/heads/feat/login-null', True))

    def test_switched_to(self):
        self.assertEqual(gf.switched_to('checkout', ['main']), 'main')
        self.assertEqual(gf.switched_to('switch', ['-q', 'qa']), 'qa')
        for sub, args in (
            ('checkout', ['feat/x']), ('checkout', ['-b', 'feat/x', 'main']), ('checkout', ['main', '--', 'a']),
            ('merge', ['main']), ('switch', []),
        ):  # fmt: skip
            self.assertIsNone(gf.switched_to(sub, args), (sub, args))

    def test_an_unreadable_table_refuses(self):
        with mock.patch.object(gf.Flow, 'table', None), mock.patch.object(gf.Flow, 'module', None):
            with mock.patch.object(gf, 'HERE', '/nonexistent'):
                with self.assertRaises(FileNotFoundError):
                    gf.Flow.permanents()
        self.assertIsNone(gf.Flow.ref_reason('refs/heads/feat/x', gf.SOME, gf.OTHER))
        self.assertIn('main', gf.Flow.permanents())


class Completed:
    """What a fake run answers: a completed process with an exit code and a stdout."""

    def __init__(self, returncode=0, stdout=''):
        """Keeps the answer."""
        self.returncode, self.stdout = returncode, stdout


class FakeRun:
    """Stands in for subprocess.run for the facade: answers the reads by their subcommand and records the calls."""

    def __init__(self, answers=None, error=None):
        """answers: subcommand -> (exit code, stdout); error: an exception to raise."""
        self.answers, self.error, self.calls = answers or {}, error, []

    def __call__(self, cmd, **kwargs):
        """Answers one call."""
        self.calls.append(cmd)
        if self.error:
            raise self.error
        for word in cmd:
            if word in self.answers:
                return Completed(*self.answers[word])
        return Completed(1, '')


class KeyRun:
    """Stands in for subprocess.run for git config --get: answers by the key, the last word; nothing else is set."""

    def __init__(self, answers):
        """answers: key -> (exit code, stdout)."""
        self.answers = answers

    def __call__(self, cmd, **kwargs):
        """Answers one call."""
        return Completed(*self.answers.get(cmd[-1], (1, '')))


class GitReaderTests(unittest.TestCase):
    def test_reads_and_failures(self):
        run = FakeRun({'symbolic-ref': (0, 'main\n'), 'for-each-ref': (0, 'abc\n'), 'config': (0, 'push\n')})
        repo = gf.GitReader(['git', '-C', '/r'], '/r', run)
        self.assertEqual((repo.head(), repo.tag_sha('v1'), repo.alias('p')), ('main', 'abc', 'push'))
        self.assertTrue(repo.knows_branch('x'))
        self.assertEqual(run.calls[0][:3], ['git', '-C', '/r'])
        self.assertEqual(gf.GitReader(['git'], '/r', run, head='qa').head(), 'qa')
        self.assertEqual(gf.GitReader(['git'], None, FakeRun(error=OSError('x'))).read('status'), '')
        self.assertEqual(gf.GitReader(['git'], None, FakeRun()).common_dir(), '')
        self.assertFalse(gf.GitReader(['git'], None, run).is_path('a'))
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, 'a.txt').write_text('a')
            self.assertTrue(gf.GitReader(['git'], folder, run).is_path('a.txt'))

    def test_in_clone(self):
        self.assertTrue(gf.in_clone('/w/.work/clones/2026-12-05-x/billing-api/.git', '/w'))
        self.assertFalse(gf.in_clone('/w/projects/billing-api/.git', '/w'))
        self.assertFalse(gf.in_clone('/w/.work/clones', '/w'))
        self.assertFalse(gf.in_clone('', '/w'))

    def test_in_clone_only_under_clones(self):
        """W-2 of work-folder: the former places, tmp/work/ and .work/work/, and the merges of .work/merges/ hold no
        clone; only .work/clones/ does."""
        for path in ('/w/tmp/work/2026-12-05-x/billing-api/.git', '/w/.work/work/2026-12-05-x/billing-api/.git',
                     '/w/.work/merges/billing-api/.lock', '/w/.work/worktrees/billing-api/feat-x'):  # fmt: skip
            self.assertFalse(gf.in_clone(path, '/w'), path)
        self.assertTrue(gf.in_clone('/w/.work/clones/2026-12-05-x/billing-api', '/w'))


class FacadeTests(unittest.TestCase):
    """AC-3 at run time: the facade judges only a clone of .work/clones/, and only inside a session (the shell part)."""

    def clone_run(self, head='feat/login-null', where='/w/.work/clones/2026-12-05-x/billing-api/.git'):
        """A fake run whose repository is a clone (or where says)."""
        return FakeRun({'rev-parse': (0, where + '\n'), 'symbolic-ref': (0, head + '\n')})

    def facade(self, line, run=None, env=None, cwd='/w'):
        """The facade's verdict on a git command line (the words after git)."""
        return gf.facade_verdict('/usr/bin/git', line.split(), env or {}, cwd, run or self.clone_run(), root='/w')

    def test_a_move_in_a_clone_is_refused(self):
        for line in ('push origin HEAD:main', '-C sub push origin HEAD:qa', '--git-dir=.git tag v9', 'commit -n -m x'):
            reason = self.facade(line)
            self.assertTrue(reason, line)
            neutral(self, reason)
        self.assertTrue(self.facade('merge developer', self.clone_run(head='main')))

    def test_reads_elsewhere_and_help_pass_with_no_read(self):
        run = self.clone_run()
        for line in ('status', 'log --oneline', '-c user.name=x diff', '', 'push --help', '--version'):
            self.assertIsNone(self.facade(line, run), line)
        self.assertEqual(run.calls, [])
        for where in ('/w/custom/.git', '/elsewhere/.git'):
            self.assertIsNone(self.facade('push origin HEAD:main', self.clone_run(where=where)), where)
        self.assertIsNone(self.facade('push origin HEAD:main', FakeRun()))

    def test_blocker_projects_are_judged_but_for_the_flows_scripts(self):
        # qa of git-flow, the BLOCKER (BR-5): a session's git in a repository of projects/ (any depth) moved main and
        # made tags; now judged like a clone, and passed only when it runs for the flow's own scripts.
        asked = []

        def owned(answer):
            """A flow_owned stand-in that records the call."""
            return lambda: asked.append(answer) or answer

        for where in ('/w/projects/billing-api/.git', '/w/projects/acme/billing-web/.git'):
            run = self.clone_run(head='developer', where=where)
            for line in ('push origin developer:main', 'tag v9.9.9', 'tag down/v9.9.9', 'branch -f qa HEAD',
                         'commit -m x', 'update-ref refs/heads/main HEAD', 'send-pack /r main'):  # fmt: skip
                reason = gf.facade_verdict('/usr/bin/git', line.split(), {}, '/w', run, root='/w', owned=owned(False))
                self.assertTrue(reason, line)
                self.assertTrue(reason.endswith(gf.PROJECTS_HINT), reason)
                neutral(self, reason)
                self.assertIsNone(gf.facade_verdict('/usr/bin/git', line.split(), {}, '/w', run, root='/w',
                                                    owned=owned(True)), line)  # fmt: skip
        before = len(asked)
        run = self.clone_run(head='developer', where='/w/projects/billing-api/.git')
        for line in ('fetch origin', 'push origin HEAD:refs/heads/feat/x', 'branch feat/x', 'status'):
            self.assertIsNone(gf.facade_verdict('/usr/bin/git', line.split(), {}, '/w', run, root='/w',
                                                owned=owned(False)), line)  # fmt: skip
        self.assertEqual(len(asked), before, 'the process tree is read only for a move')
        self.assertTrue(gf.in_projects('/w/projects/a/b/.git', '/w'))
        self.assertFalse(gf.in_projects('/w/projectsx/a/.git', '/w'))
        self.assertFalse(gf.in_projects('', '/w'))

    def test_the_folder_and_the_location_reach_the_reads(self):
        run = self.clone_run()
        self.facade('-C sub --work-tree x -c a=b push origin HEAD:main', run, cwd='/w/.work/clones/w/c')
        self.assertEqual(run.calls[0][:6], ['/usr/bin/git', '-C', 'sub', '--work-tree', 'x', 'rev-parse'])
        self.assertEqual(gf.facade_folder(['-C', 'a', '--git-dir', 'g', '-C', 'b'], '/x'), '/x/a/b')

    def test_a_hooks_folder_on_a_hooked_command_is_refused(self):
        for line, env in (
            ('-c core.hooksPath=/dev/null commit -m x', {}), ('-ccore.hookspath=x push', {}),
            ('--config-env=core.hooksPath=H push', {}), ('--config-env core.hooksPath=H merge x', {}),
            ('commit -m x', {'GIT_CONFIG_COUNT': '1', 'GIT_CONFIG_KEY_0': 'core.hooksPath'}),
            ('push', {'GIT_CONFIG_PARAMETERS': "'core.hooksPath'='/dev/null'"}),
        ):  # fmt: skip
            self.assertEqual(self.facade(line, env=env), gf.HOOKS_REASON, line)
        self.assertIsNone(self.facade('-c core.hooksPath=/dev/null status'))

    def test_the_hooks_of_the_clones_taken_away_from_outside_them_are_refused(self):
        # A residual of stage 2b: from outside a clone, a session's git could set the hooks every repository reads (the
        # global or system configuration), or carry a hooks folder into a hooked command anywhere.
        elsewhere = self.clone_run(where='/w/projects/p/.git')
        for line in ('-c core.hooksPath=x commit -m x', '-C /tmp/x -c core.hooksPath=/dev/null push',
                     '--config-env=core.hooksPath=H rebase main'):  # fmt: skip
            self.assertEqual(self.facade(line, elsewhere), gf.HOOKS_REASON, line)
        for env in ({'GIT_CONFIG_COUNT': '1', 'GIT_CONFIG_KEY_0': 'core.hooksPath'},
                    {'GIT_CONFIG_PARAMETERS': "'core.hookspath'='/dev/null'"}):  # fmt: skip
            self.assertEqual(self.facade('commit -m x', elsewhere, env=env), gf.HOOKS_REASON, env)
        for line in ('config --global core.hooksPath /dev/null', 'config --system core.hookspath x',
                     'config --global hook.pre-commit.command true', 'config --global include.path /tmp/x',
                     'config --global --edit', 'config --system -e', 'config set --global core.hooksPath x',
                     'config --global --unset core.hooksPath', 'config --file /h/.gitconfig core.hooksPath x',
                     'config -f /h/.config/git/config core.hooksPath x',
                     'config --file=/etc/gitconfig hook.x.y z'):  # fmt: skip
            self.assertEqual(self.facade(line, FakeRun(), env={'HOME': '/h'}), gf.GLOBAL_HOOKS_REASON, line)
            neutral(self, gf.GLOBAL_HOOKS_REASON)
        for line in ('config --global user.name x', 'config --global --get core.hooksPath', 'config --global -l',
                     'config --global core.hooksPath', 'config --file /h/other core.hooksPath x'):  # fmt: skip
            self.assertIsNone(self.facade(line, FakeRun(), env={'HOME': '/h'}), line)
        named = {'HOME': '/h', 'XDG_CONFIG_HOME': '/x', 'GIT_CONFIG_GLOBAL': '/g/config'}
        for line in ('config --file /x/git/config core.hooksPath x', 'config --file /g/config core.hooksPath x'):
            self.assertEqual(self.facade(line, FakeRun(), env=named), gf.GLOBAL_HOOKS_REASON, line)
        # A file the environment puts in place of the global configuration: read for a hooked command only.
        run = FakeRun({'config': (0, '/dev/null\n'), 'rev-parse': (0, '/w/projects/p/.git\n')})
        self.assertEqual(self.facade('commit -m x', run, env={'GIT_CONFIG_GLOBAL': '/tmp/hooks.cfg'}), gf.HOOKS_REASON)
        self.assertIn(['/usr/bin/git', 'config', '--file', '/tmp/hooks.cfg', '--includes', '--get', 'core.hooksPath'],
                      run.calls)  # fmt: skip
        run = FakeRun({'config': (1, ''), 'rev-parse': (0, '/w/projects/p/.git\n')})
        self.assertIsNone(self.facade('commit -m x', run, env={'GIT_CONFIG_SYSTEM': '/tmp/plain.cfg'}))
        run = FakeRun({'config': (0, '/dev/null\n')})
        self.assertIsNone(self.facade('commit -m x', run, env={'GIT_CONFIG_GLOBAL': os.devnull}))
        self.assertIsNone(self.facade('status', run, env={'GIT_CONFIG_GLOBAL': '/tmp/hooks.cfg'}))
        self.assertEqual(run.calls, [['/usr/bin/git', 'rev-parse', '--path-format=absolute', '--git-common-dir']])
        # Outside a session nothing is judged.
        self.assertIsNone(gf.facade_verdict('/usr/bin/git', 'config --global core.hooksPath x'.split(), {}, '/w',
                                            FakeRun(), root='/w', in_session=lambda: False))  # fmt: skip

    def test_the_line_refuses_the_global_hooks_anywhere(self):
        # The Bash guard asks skips_hooks of every git command, wherever it runs.
        self.assertEqual(gf.skips_hooks('config', ['--global', 'core.hooksPath', 'x'], {'HOME': '/h'}),
                         gf.GLOBAL_HOOKS_REASON)  # fmt: skip
        self.assertIsNone(gf.skips_hooks('config', ['core.hooksPath', 'x'], {'HOME': '/h'}))
        with mock.patch.dict(os.environ, {'HOME': '/h'}):
            self.assertEqual(gf.skips_hooks('config', ['--file', '/h/.gitconfig', 'include.path', 'y']),
                             gf.GLOBAL_HOOKS_REASON)  # fmt: skip

    def test_b3_the_session_test_is_asked_only_for_what_needs_judging(self):
        # qa of stage 2b, B-3: a command started with CLAUDECODE removed still comes from the session; the facade
        # asks the shared test (git-flow.py session) and judges it, and passes what comes from no session.
        asked = []

        def session(answer):
            """A session test that records the call."""
            return lambda: asked.append(answer) or answer

        verdict = gf.facade_verdict('/usr/bin/git', 'push origin HEAD:main'.split(), {}, '/w', self.clone_run(),
                                    root='/w', in_session=session(True))  # fmt: skip
        self.assertIn('main is a permanent branch', verdict)
        self.assertIsNone(gf.facade_verdict('/usr/bin/git', 'push origin HEAD:main'.split(), {}, '/w',
                                            self.clone_run(), root='/w', in_session=session(False)))  # fmt: skip
        self.assertEqual(asked, [True, False])
        self.assertIsNone(gf.facade_verdict('/usr/bin/git', ['status'], {}, '/w', self.clone_run(), root='/w',
                                            in_session=session(True)))  # fmt: skip
        self.assertEqual(asked, [True, False])
        # W-8 of git-flow: the verdict comes from the arguments and the repository first; a command that would pass
        # anyway (a move of the clone's own branch, a fetch, a config read, any git outside the judged repositories)
        # never walks the process tree.
        for line, where in (
            ('push origin HEAD:refs/heads/feat/x', '/w/.work/clones/2026-12-05-x/billing-api/.git'),
            ('fetch origin', '/w/.work/clones/2026-12-05-x/billing-api/.git'),
            ('config --get aiwp.branch', '/w/.work/clones/2026-12-05-x/billing-api/.git'),
            ('push origin HEAD:refs/heads/feat/x', '/w/projects/billing-api/.git'),
            ('push origin HEAD:main', '/elsewhere/.git'),
        ):  # fmt: skip
            self.assertIsNone(gf.facade_verdict('/usr/bin/git', line.split(), {}, '/w',
                                                self.clone_run(head='feat/x', where=where), root='/w',
                                                in_session=session(True)), line)  # fmt: skip
        self.assertEqual(asked, [True, False], 'the session test is asked only for a command that would be refused')
        with (
            mock.patch.object(gf, 'facade_verdict', side_effect=lambda *a, **k: k['in_session']() and 'no') as fake,
            mock.patch.dict(os.environ, {'CLAUDECODE': '1'}),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            self.assertEqual(gf.main(['facade', '/usr/bin/git', 'push']), gf.EXIT_REFUSED)
        self.assertTrue(fake.called)

    def test_w1_w3_nothing_inside_a_session_turns_the_facade_off(self):
        # W-1 of 2026-12-05: no release inside a session, whatever the environment holds; W-3: a session test that
        # cannot tell is a session.
        answers = []

        def judged_in_session(*args, **kwargs):
            """The verdict of a move, recording whether the facade took the command for a session's."""
            answers.append(kwargs['in_session']())
            return 'main is a permanent branch' if answers[-1] else None

        cannot = SimpleNamespace(session_reason=lambda env: 'cannot tell (process 30 cannot be read), the locks hold')
        with (
            mock.patch.object(gf, 'facade_verdict', side_effect=judged_in_session),
            contextlib.redirect_stderr(io.StringIO()) as err,
        ):
            with mock.patch.dict(os.environ, {'CLAUDECODE': '1', 'GIT_GATE_OVERRIDE': 'human'}):
                self.assertEqual(gf.main(['facade', '/usr/bin/git', 'push', 'origin', 'HEAD:main']), gf.EXIT_REFUSED)
            with mock.patch.object(gf.Flow, 'load', return_value=(cannot, None)):
                self.assertEqual(gf.main(['facade', '/usr/bin/git', 'push', 'origin', 'HEAD:main']), gf.EXIT_REFUSED)
        self.assertEqual(answers, [True, True])
        neutral(self, err.getvalue())

    def test_b1_the_facade_refuses_what_no_judge_reads(self):
        for line in ('send-pack origin HEAD:refs/heads/developer', '-C sub send-pack /srv/r.git :refs/tags/v1.0.0',
                     'http-push x HEAD:main', 'for-each-repo --config=x push'):  # fmt: skip
            reason = self.facade(line)
            self.assertIn('no command the git flow check reads', reason, line)
            neutral(self, reason)
        self.assertIn(
            'no command the git flow check reads',
            self.facade('send-pack origin HEAD:main', self.clone_run(where='/w/projects/p/.git')),
        )
        self.assertIsNone(self.facade('send-pack origin HEAD:main', self.clone_run(where='/w/custom/.git')))
        self.assertIsNone(self.facade('send-pack --help'))

    def test_ac6_an_alias_of_the_line_wins_over_the_repository(self):
        # guard-hidden-git BR-6: -c alias.<name> wins over the repository's alias of that name, as in git.
        run = FakeRun({'rev-parse': (0, '/w/.work/clones/2026-12-05-x/billing-api/.git\n'), 'config': (0, 'status\n')})
        reason = gf.facade_verdict(
            '/usr/bin/git', ['-c', 'alias.st=push origin HEAD:qa', 'st'], {}, '/w', run, root='/w'
        )
        self.assertIn('qa is a permanent branch', reason)
        self.assertIsNone(gf.facade_verdict('/usr/bin/git', ['st'], {}, '/w', run, root='/w'))
        shell = gf.facade_verdict('/usr/bin/git', ['-c', 'alias.p=!git push', 'p'], {}, '/w', run, root='/w')
        self.assertEqual(shell, gf.SHELL_ALIAS_REASON.format(sub='p'))
        self.assertIsNone(gf.facade_verdict('/usr/bin/git', ['-c', 'alias.lg=log --oneline', 'lg'], {}, '/w', run,
                                            root='/w'))  # fmt: skip
        unset = gf.facade_verdict('/usr/bin/git', ['--config-env=alias.q=UNSET', 'q'], {}, '/w', run, root='/w')
        self.assertEqual(unset, gf.ALIAS_UNREADABLE_REASON.format(sub='q'))
        env = {'GIT_CONFIG_COUNT': '1', 'GIT_CONFIG_KEY_0': 'alias.q', 'GIT_CONFIG_VALUE_0': 'tag v9'}
        self.assertIn('tag', gf.facade_verdict('/usr/bin/git', ['q'], env, '/w', run, root='/w'))

    def test_r2_the_facade_reads_the_includes_of_the_line(self):
        clone = '/w/.work/clones/2026-12-05-x/billing-api/.git\n'

        def run(cmd, **kwargs):
            """A clone whose repository has alias st = status, and one file the line may include."""
            if '--file' in cmd:
                path = cmd[cmd.index('--file') + 1]
                found = {'/i/hooks': 'core.hookspath\n/dev/null\0', '/i/alias': 'alias.st\npush origin HEAD:qa\0',
                         '/i/plain': 'user.name\nx\0'}.get(path)  # fmt: skip
                return Completed(0, found) if found else Completed(1, '')
            if 'rev-parse' in cmd:
                return Completed(0, clone)
            if 'symbolic-ref' in cmd:
                return Completed(0, 'feat/x\n')
            return Completed(0, 'status\n') if 'config' in cmd else Completed(1, '')

        def facade(line):
            """The facade's verdict on a git command line."""
            return gf.facade_verdict('/usr/bin/git', shlex.split(line), {}, '/w', run, root='/w')

        for line in ('-c include.path=/i/hooks commit -m x', '-c include.path=/i/hooks push origin HEAD:refs/heads/x',
                     '-c includeIf.onbranch:feat/**.path=/i/hooks commit -m x'):  # fmt: skip
            self.assertEqual(facade(line), gf.HOOKS_REASON, line)
        self.assertIn('qa is a permanent branch', facade('-c include.path=/i/alias st'))
        for line in ('-c include.path=/i/plain commit -m x', '-c include.path=/i/hooks status', 'st'):
            self.assertIsNone(facade(line), line)

    def test_r2_the_facade_refuses_a_shell_alias_of_the_line_in_projects(self):
        # BR-6: the line's shell alias is refused in projects/ too, but for the flow's own scripts.
        run = FakeRun({'rev-parse': (0, '/w/projects/billing-api/.git\n'), 'config': (0, 'status\n')})
        reason = gf.facade_verdict('/usr/bin/git', ['-c', 'alias.p=!git push', 'p'], {}, '/w', run, root='/w',
                                   owned=lambda: False)  # fmt: skip
        self.assertEqual(reason, gf.SHELL_ALIAS_REASON.format(sub='p').rstrip('.') + '.' + gf.PROJECTS_HINT)
        self.assertIsNone(gf.facade_verdict('/usr/bin/git', ['-c', 'alias.p=!git push', 'p'], {}, '/w', run,
                                            root='/w', owned=lambda: True))  # fmt: skip

    def test_line_settings(self):
        env = {
            'GIT_CONFIG_COUNT': '2', 'GIT_CONFIG_KEY_1': 'alias.b', 'GIT_CONFIG_VALUE_1': 'one',
            'GIT_CONFIG_KEY_0': 'Alias.A', 'GIT_CONFIG_VALUE_0': 'zero', 'V': 'v',
            'GIT_CONFIG_PARAMETERS': "'alias.b'='two' 'core.pager'='less'",
        }  # fmt: skip
        args = ['-C', 'x', '-c', 'alias.c=three', '-calias.d', '--config-env=alias.e=V', '--config-env', 'alias.f=W',
                '-c', 'alias.g=$X', 'push', '-c', 'alias.h=no']  # fmt: skip
        self.assertEqual(
            gf.line_settings(args, env, line=True),
            [('alias.a', 'zero'), ('alias.b', 'one'), ('alias.b', 'two'), ('core.pager', 'less'),
             ('alias.c', 'three'), ('alias.d', ''), ('alias.e', 'v'), ('alias.f', None), ('alias.g', None)],
        )  # fmt: skip
        self.assertEqual(gf.line_settings(['-c', 'alias.g=$X', 'g'], {}), [('alias.g', '$X')])
        self.assertEqual(gf.line_settings([], {'GIT_CONFIG_PARAMETERS': "'unclosed"}), [])

    def test_r2_b1_the_numbered_keys_only_below_the_count(self):
        # Fix round 2, BLOCKER 1: git reads GIT_CONFIG_KEY_<n> only below GIT_CONFIG_COUNT, and runs nothing when one
        # is missing below it.
        pair = {'GIT_CONFIG_KEY_0': 'alias.st', 'GIT_CONFIG_VALUE_0': 'status'}
        self.assertEqual(gf.line_settings([], pair), [])
        self.assertEqual(gf.line_settings([], {**pair, 'GIT_CONFIG_COUNT': 'x'}), [])
        self.assertEqual(gf.line_settings([], {**pair, 'GIT_CONFIG_COUNT': '1'}), [('alias.st', 'status')])
        later = {'GIT_CONFIG_COUNT': '1', 'GIT_CONFIG_KEY_1': 'alias.st', 'GIT_CONFIG_VALUE_1': 'status'}
        self.assertEqual(gf.line_settings([], later), [])
        self.assertEqual(gf.line_settings([], {**pair, 'GIT_CONFIG_COUNT': '2'}), [])
        self.assertEqual(gf.counted_settings({**later, **pair}), [('alias.st', 'status')])
        # The repository's alias then runs: judged as itself on the line and in the facade.
        settings = gf.line_settings([], pair)
        repo = gf.GitReader(['git'], None, FakeRun({'config': (0, 'tag v9.9.9\n')}), settings=settings)
        self.assertIn('tag', gf.verdict('st', [], repo))
        # The hooks lock keeps every numbered key, whatever the count: a precaution.
        self.assertTrue(gf.hooks_from_line(['commit'], {'GIT_CONFIG_KEY_0': 'core.hooksPath'}))

    def test_r2_b2_the_includes_of_the_line(self):
        # Fix round 2, BLOCKER 2: a file the line includes is read in its place, for the hooks and for an alias.
        files = {'/i/hooks': 'core.hookspath\n/dev/null\0', '/i/alias': 'alias.st\npush origin HEAD:qa\0',
                 '/i/plain': 'user.name\nx\0'}  # fmt: skip

        def run(cmd, **kwargs):
            """Answers config --file of the files above, and the repository's alias st = status."""
            if '--file' in cmd:
                path = cmd[cmd.index('--file') + 1]
                return Completed(0, files[path]) if path in files else Completed(1, '')
            return Completed(0, 'status\n') if 'config' in cmd else Completed(1, '')

        def reader(args, env=None, line=False):
            """A reader of the line args."""
            return gf.GitReader(['git'], '/r', run, settings=gf.line_settings(args, env or {}, line), line=line)

        for args in (['-c', 'include.path=/i/hooks'], ['-c', 'includeIf.onbranch:x.path=/i/hooks'],
                     ['--config-env=include.path=F'], ['-c', 'include.path=rel'], ['-c', 'include.path=']):  # fmt: skip
            self.assertTrue(reader(args).line_hooks(), args)
        self.assertTrue(reader(['--config-env=include.path=F'], {'F': '/i/hooks'}).line_hooks())
        self.assertFalse(reader(['-c', 'include.path=/i/plain']).line_hooks())
        self.assertFalse(reader(['-c', 'core.pager=x']).line_hooks())
        self.assertFalse(reader(['-c', 'include.path=/nowhere/f']).line_hooks())  # missing at run time: nothing
        self.assertTrue(reader(['-c', 'include.path=/nowhere/f'], line=True).line_hooks())  # the line may write it
        self.assertTrue(reader(['-c', 'include.path=' + str(SCRIPTS)]).line_hooks())  # exists, cannot be read
        self.assertEqual(reader(['-c', 'include.path=/i/alias']).alias('st'), 'push origin HEAD:qa')
        self.assertIsNone(reader(['-c', 'includeIf.onbranch:x.path=/i/alias']).alias('st'))
        self.assertEqual(reader(['-c', 'include.path=/i/alias', '-c', 'alias.st=log']).alias('st'), 'log')
        later = reader(['-c', 'alias.st=log', '-c', 'include.path=/i/alias'])
        self.assertEqual(later.alias('st'), 'push origin HEAD:qa')
        self.assertEqual(reader(['-c', 'include.path=/i/plain']).alias('st'), 'status')

    def test_r3_runs_hooked(self):
        repo = FakeRepo(aliases={'ci': 'commit', 'a': 'b', 'b': 'push', 'lg': 'log --oneline', 'sh': '!git commit',
                                 'bad': 'commit "x', 'loop': 'loop', 'opt': '-c a=b commit', 'empty': ' '})  # fmt: skip
        for sub in ('commit', 'push', 'ci', 'a', 'sh', 'bad', 'loop', 'opt', 'empty', 'send-pack', 'unknown'):
            self.assertTrue(gf.runs_hooked(sub, repo), sub)
        for sub in ('status', 'log', 'lg', 'config', 'branch', 'tag', 'checkout', ''):
            self.assertFalse(gf.runs_hooked(sub, repo), sub)
        self.assertTrue(gf.runs_hooked('q', gf.GitReader(None, None, FakeRun(), settings=[('alias.q', None)])))

    def test_r3_the_facade_follows_what_the_command_runs(self):
        # Fix round 3, the BLOCKER, in the facade: in a clone and anywhere else.
        for where in ('/w/.work/clones/2026-12-05-x/billing-api/.git\n', '/elsewhere/r/.git\n'):

            def run(cmd, where=where, **kwargs):
                """A repository with alias ci = commit and lg = log, and a file the line may include."""
                if '--file' in cmd:
                    path = cmd[cmd.index('--file') + 1]
                    return Completed(0, 'alias.ci\ncommit\0') if path == '/i/ci' else Completed(1, '')
                if 'rev-parse' in cmd:
                    return Completed(0, where)
                if 'symbolic-ref' in cmd:
                    return Completed(0, 'feat/x\n')
                aliases = {'alias.ci': 'commit\n', 'alias.lg': 'log\n'}
                return Completed(0, aliases[cmd[-1]]) if 'config' in cmd and cmd[-1] in aliases else Completed(1, '')

            def facade(line, env=None, run=run):
                """The facade's verdict on a git command line."""
                return gf.facade_verdict('/usr/bin/git', shlex.split(line), env or {}, '/w', run, root='/w')

            for line in (
                '-c core.hooksPath=/dev/null -c alias.ci=commit ci --dry-run -m x',
                '-c core.hooksPath=/dev/null ci -m x',
                '-c core.hooksPath=x -c alias.p=push p origin HEAD:refs/heads/x',
                '--config-env=core.hooksPath=H -c alias.ci=commit ci -m x',
                '-c core.hooksPath=x -c include.path=/i/ci ci -m x', '-c core.hooksPath=x -c alias.a=b -c alias.b=ci a',
                "-c core.hooksPath=x -c alias.s='!git commit' s", '-c core.hooksPath=x --config-env=alias.q=U q',
            ):  # fmt: skip
                self.assertEqual(facade(line), gf.HOOKS_REASON, (where, line))
            parameters = {'GIT_CONFIG_PARAMETERS': "'core.hooksPath'='/dev/null' 'alias.c2'='commit'"}
            self.assertEqual(facade('c2 -m x', parameters), gf.HOOKS_REASON, where)
            for line in ('-c core.hooksPath=x status', '-c core.hooksPath=x log', '-c core.hooksPath=x lg',
                         '-c core.hooksPath=x -c alias.l2=log l2'):  # fmt: skip
                self.assertIsNone(facade(line), (where, line))

    def test_hooks_from_line(self):
        self.assertTrue(gf.hooks_from_line(['-c', 'core.hooksPath=x', 'commit'], {}))
        self.assertTrue(gf.hooks_from_line(['merge', 'x'], {'GIT_CONFIG_KEY_0': 'core.hooksPath'}))
        self.assertTrue(gf.hooks_from_line(['-c', 'core.hooksPath=x', 'status'], {}))  # the subcommand: takes_hooks
        self.assertFalse(gf.hooks_from_line(['-c', 'core.pager=x', 'commit'], {}))
        self.assertFalse(gf.hooks_from_line(['commit'], {}))

    def test_split_global(self):
        self.assertEqual(
            gf.split_global(['-C', 'a', '--git-dir=g', '-c', 'K=v', '--no-pager', 'push', '-C', 'x']),
            (['-C', 'a', '--git-dir=g'], ['k'], 'push', ['-C', 'x']),
        )
        self.assertEqual(gf.split_global(['--namespace', 'n', '-C']), (['-C', ''], [], '', []))

    def test_main_facade(self):
        err = io.StringIO()
        with (
            mock.patch.object(gf, 'facade_verdict', return_value='main is a permanent branch'),
            contextlib.redirect_stderr(err),
        ):
            self.assertEqual(gf.main(['facade', '/usr/bin/git', 'push']), gf.EXIT_REFUSED)
        self.assertEqual(err.getvalue(), 'git: refused: main is a permanent branch\n')
        with mock.patch.object(gf, 'facade_verdict', return_value=None):
            self.assertEqual(gf.main(['facade', '/usr/bin/git', 'status']), gf.EXIT_OK)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(gf.main(['facade']), gf.EXIT_USAGE)
            with mock.patch.object(gf, 'facade_verdict', side_effect=RuntimeError):
                self.assertEqual(gf.main(['facade', 'git', 'push']), gf.EXIT_USAGE)


class WriteTests(unittest.TestCase):
    """The write hook refuses a path inside a .git folder; what a file holds is not judged (W-1 of 2026-12-05: the
    locks need no secret word kept away from the session)."""

    def test_w1_a_path_inside_a_git_folder_is_refused(self):
        # qa of stage 2b, W-1: a Write of a clone's hook or configuration was not refused.
        with tempfile.TemporaryDirectory() as folder:
            os.makedirs(os.path.join(folder, 'c', '.git', 'hooks'))
            os.symlink(os.path.join(folder, 'c', '.git', 'hooks'), os.path.join(folder, 'c', 'h'))
            for tool_input in (
                {'file_path': '/w/.work/clones/2026-12-05-x/billing-api/.git/hooks/pre-push', 'content': 'exit 0\n'},
                {'file_path': 'billing-api/.git/config', 'old_string': 'a', 'new_string': 'b'},
                {'file_path': '/w/projects/p/.git', 'content': 'gitdir: /x\n'},
                {'file_path': os.path.join(folder, 'c', 'h', 'pre-commit'), 'content': 'exit 0\n'},
                {'file_path': '/w/a/../.git/HEAD', 'edits': [{'old_string': 'a', 'new_string': 'b'}]},
                {'notebook_path': '/w/.git/n.ipynb', 'new_source': 'x'},
            ):  # fmt: skip
                self.assertEqual(gf.write_verdict({'tool_input': tool_input}), gf.GIT_FOLDER_REASON, tool_input)
                neutral(self, gf.GIT_FOLDER_REASON)
        for path in ('/w/.gitignore', '/w/a.git/x', '/w/.github/workflows/ci.yml', '/w/src/git/x'):
            self.assertIsNone(gf.write_verdict({'tool_input': {'file_path': path, 'content': 'x'}}), path)

    def test_a_path_inside_the_bytecode_cache_is_refused(self):
        # maintenance-speed-part-1 AC-11: .work/cache/ holds the bytecode the hooks run (scripts/run-cached.py).
        with tempfile.TemporaryDirectory() as folder:
            os.makedirs(os.path.join(folder, '.work', 'cache', 'python'))
            os.symlink(os.path.join(folder, '.work', 'cache'), os.path.join(folder, 'c'))
            for tool_input in (
                {'file_path': '/w/.work/cache/python/w/scripts/guard-bash.cpython-312.pyc', 'content': 'x'},
                {'file_path': '/w/.work/cache', 'content': 'x'},
                {'file_path': '/w/.work/clones/2026-12-05-x/billing-api/.work/cache/x', 'content': 'x'},
                {'file_path': '/w/.work/x/../cache/a', 'content': 'x'},
                {'file_path': os.path.join(folder, 'c', 'python', 'a.pyc'), 'content': 'x'},
                {'notebook_path': '/w/.work/cache/n.ipynb', 'new_source': 'x'},
            ):  # fmt: skip
                self.assertEqual(gf.write_verdict({'tool_input': tool_input}), gf.CACHE_FOLDER_REASON, tool_input)
                neutral(self, gf.CACHE_FOLDER_REASON)
        for path in (
            '/w/.work/clones/a',
            '/w/.work/cache-old/a',
            '/w/cache/python/a',
            '/w/.work/playgrounds/p/cache/a',
        ):
            self.assertIsNone(gf.write_verdict({'tool_input': {'file_path': path, 'content': 'x'}}), path)

    def test_any_content_elsewhere_passes(self):
        for tool_input in (
            {'file_path': '/w/a.txt', 'content': 'hello'},
            {'file_path': '/nonexistent/a.sh', 'old_string': 'export A=1', 'new_string': ''},
            {'notebook_path': '/w/n.ipynb', 'new_source': 'print(1)', 'cell_id': 'c1'},
            {'file_path': '/w/a.sh', 'edits': [{'old_string': 'a', 'new_string': 'b'}]},
        ):  # fmt: skip
            self.assertIsNone(gf.write_verdict({'tool_input': tool_input}), tool_input)

    def test_main_write(self):
        def run(data):
            stdin = io.TextIOWrapper(io.BytesIO(json.dumps(data).encode('utf-8')))
            out = io.StringIO()
            with mock.patch.object(sys, 'stdin', stdin), contextlib.redirect_stdout(out):
                code = gf.main(['write'])
            return code, out.getvalue()

        code, out = run(
            {'tool_name': 'Write', 'tool_input': {'file_path': '/w/c/.git/hooks/pre-push', 'content': 'exit 0'}}
        )
        self.assertEqual(code, gf.EXIT_OK)
        decision = json.loads(out)['hookSpecificOutput']
        self.assertEqual((decision['permissionDecision'], decision['hookEventName']), ('deny', 'PreToolUse'))
        neutral(self, decision['permissionDecisionReason'])
        self.assertEqual(run({'tool_input': {'file_path': '/w/a', 'content': 'a'}}), (gf.EXIT_OK, ''))
        with contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(run([1])[0], gf.EXIT_USAGE)
            self.assertEqual(run({'tool_input': 'x'})[0], gf.EXIT_USAGE)
        self.assertIn('TypeError', err.getvalue())


class MainTests(unittest.TestCase):
    def test_help_usage_and_unknown(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(gf.main(['--help']), gf.EXIT_OK)
        self.assertIn('Usage: python3 -I -B scripts/guard_flow.py facade', out.getvalue())
        with contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(gf.main([]), gf.EXIT_USAGE)
            self.assertEqual(gf.main(['other']), gf.EXIT_USAGE)
            self.assertEqual(gf.main(['write', 'x']), gf.EXIT_USAGE)
        self.assertIn('unknown command: write x', err.getvalue())

    def test_runs_as_a_script(self):
        with mock.patch.object(sys, 'argv', ['guard_flow.py', '--help']), contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(SystemExit) as stop:
                exec(compile(SPEC.loader.get_source(SPEC.name), str(SCRIPTS / 'guard_flow.py'), 'exec'),
                     {'__name__': '__main__', '__file__': str(SCRIPTS / 'guard_flow.py')})  # fmt: skip
        self.assertEqual(stop.exception.code, 0)


@unittest.skipUnless(subprocess.run(['sh', '-c', 'command -v git'], capture_output=True).returncode == 0, 'needs git')
class RealRepositoryTests(unittest.TestCase):
    """The reader on a throwaway repository, when git is on the machine."""

    def test_reads_a_real_repository(self):
        with tempfile.TemporaryDirectory() as folder:
            env = {**os.environ, 'GIT_CONFIG_GLOBAL': '/dev/null', 'GIT_CONFIG_NOSYSTEM': '1'}
            for args in (['init', '-q', '-b', 'main'], ['config', 'alias.p', 'push origin HEAD:qa']):
                subprocess.run(['git', '-C', folder, *args], check=True, env=env)
            with mock.patch.dict(os.environ, {'GIT_CONFIG_GLOBAL': '/dev/null', 'GIT_CONFIG_NOSYSTEM': '1'}):
                repo = gf.GitReader(['git', '-C', folder], folder)
                self.assertEqual(repo.head(), 'main')
                self.assertEqual(repo.alias('p'), 'push origin HEAD:qa')
                self.assertEqual(repo.common_dir(), os.path.realpath(os.path.join(folder, '.git')))
                self.assertIn('is a permanent branch', gf.verdict('p', [], repo))


if __name__ == '__main__':
    unittest.main()


class FlowOwnedTests(unittest.TestCase):
    """The BLOCKER of git-flow: the flow's own scripts are told by the process tree, nothing the session can set."""

    def setUp(self):
        """A workspace with the real script, a copy elsewhere, and a fake process table."""
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        root = Path(self.folder.name)
        (root / 'scripts').mkdir()
        self.script = root / 'scripts' / 'aiwp-gate.sh'
        self.script.write_text('echo gate\n')
        self.copy = root / 'aiwp-gate.sh'
        self.copy.write_text('echo gate\n')
        self.owners = gf.flow_scripts(str(root))
        self.root = str(root)
        self.table = {}

    def ident(self, path):
        """The (device, inode) of a file, as SCRIPT_FD shows it."""
        found = os.stat(path)
        return found.st_dev, found.st_ino

    def proc(self, pid, ppid, args, exe='/usr/bin/bash', cwd=None, env=(b'PATH=/usr/bin',), script=None):
        """Adds one process to the table."""
        self.table[pid] = SimpleNamespace(ppid=ppid, exe=exe, args=args, cwd=cwd or self.root, env=env, script=script)

    def owned(self, pid=10):
        """flow_owned of the git caller pid on the table."""
        return gf.flow_owned(self.owners, pid=pid, read=self.table.get)

    def test_the_script_and_its_subshells_and_timeout(self):
        flow = ['bash', str(self.script), 'gate', 'w/app']
        self.proc(20, 1, flow, script=self.ident(self.script))
        self.proc(10, 20, flow)
        self.assertTrue(self.owned(10))
        self.assertTrue(self.owned(20))
        self.proc(11, 10, ['timeout', '120', 'git', 'push'], exe='/usr/bin/timeout')
        self.assertTrue(self.owned(11))
        self.proc(12, 20, ['bash', 'scripts/aiwp-gate.sh', 'gate'], cwd=self.root, script=self.ident(self.script))
        self.assertTrue(self.owned(12), 'a relative path read from its folder')
        command = str(self.script.parent.resolve() / 'aiwp-cmds.sh')
        self.assertEqual(sorted(self.owners), [command, str(self.script.resolve())])

    def test_what_is_not_the_flows(self):
        flow = ['bash', str(self.script), 'gate', 'w/app']
        self.proc(20, 1, flow, script=self.ident(self.script))
        cases = {
            'a command the flow runs below a shell of its own': (['bash', '-c', 'bash -c "$1"; exit $?', '_', 'x'], {}),
            'python of the session': (['python3', '-c', 'x'], {'exe': '/usr/bin/python3'}),
            'an option before the script': (['bash', '-c', 'git push', str(self.script)], {}),
            'a subshell whose environment differs': (flow, {'env': (b'PATH=/x',)}),
            'timeout running something else': (['timeout', '5', 'sh', 'x'], {'exe': '/usr/bin/timeout'}),
        }
        for name, (args, extra) in cases.items():
            self.table = {20: self.table[20]}
            self.proc(10, 20, args, **extra)
            self.assertFalse(self.owned(10), name)
        # The file it reads is another one (a copy named like it, or the same name with the path re-pointed).
        for script in (None, self.ident(self.copy)):
            self.table = {}
            self.proc(10, 1, flow, script=script)
            self.assertFalse(self.owned(10), script)
        self.table = {}
        self.proc(10, 1, ['bash', str(self.copy)], script=self.ident(self.copy))
        self.assertFalse(self.owned(10), 'a copy elsewhere')
        # Code put into the script by its environment.
        for env in ((b'BASH_ENV=/tmp/x',), (b'BASH_FUNC_cat%%=() { git tag v9; }',), (b'LD_PRELOAD=/tmp/x.so',),
                    (b'SHELLOPTS=xtrace', b'PS4=$(git tag v9)')):  # fmt: skip
            self.table = {}
            self.proc(10, 1, flow, env=env, script=self.ident(self.script))
            self.assertFalse(self.owned(10), env)
        self.table = {}
        self.proc(10, 1, flow, env=(b'BASH_ENV=',), script=self.ident(self.script))
        self.assertTrue(self.owned(10), 'an empty BASH_ENV puts nothing in')
        self.assertFalse(gf.flow_owned(self.owners, pid=99, read=self.table.get), 'a process it cannot read')
        loop = SimpleNamespace(ppid=10, exe='/usr/bin/bash', args=['bash', 'x'], cwd='/', env=(), script=None)
        self.table = {10: loop}
        self.assertFalse(self.owned(10), 'a loop ends')

    def test_without_proc_only_an_absolute_path(self):
        self.proc(10, 1, ['bash', str(self.script)], env=None, cwd=None)
        self.table[10].cwd = None
        self.table[10].env = None
        self.assertTrue(self.owned(10))
        self.table[10].args = ['bash', 'scripts/aiwp-gate.sh']
        self.assertFalse(self.owned(10))

    def test_the_real_process_tree(self):
        # The facade's default: this process stands for the facade, its parent for the git caller; a test runner is
        # no flow script.
        self.assertFalse(gf.flow_owned(self.owners))
        info = gf.proc_process(os.getpid()) if os.path.isdir('/proc/self') else gf.ps_process(os.getpid())
        self.assertIsNotNone(info)
        self.assertEqual(info.ppid, os.getppid())

    def test_ps_and_proc_reads(self):
        # Without /proc the process is read with ps; a ps that fails, hangs or gives no parent number tells nothing.
        answers = iter([Completed(0, ' 7 /bin/bash\n'), Completed(0, 'bash /w/scripts/aiwp-flow.sh qa\n')])
        info = gf.ps_process(9, run=lambda *a, **k: next(answers))
        self.assertEqual((info.ppid, info.exe, info.env), (7, '/bin/bash', None))
        self.assertEqual(info.args, ['bash', '/w/scripts/aiwp-flow.sh', 'qa'])
        self.assertIsNone(gf.ps_process(9, run=lambda *a, **k: Completed(0, 'x y\n')))
        self.assertIsNone(gf.ps_process(9, run=mock.Mock(side_effect=OSError('no ps'))))
        self.assertIsNone(gf.proc_process(-1))
        with mock.patch.object(gf.os.path, 'isdir', return_value=False), mock.patch.object(gf, 'ps_process') as ps:
            gf.read_process(5)
        ps.assert_called_once_with(5)
        self.assertFalse(gf.flow_owned(self.owners, read=lambda pid: None))


class CommandOwnedTests(unittest.TestCase):
    """aiwp-cmds-switch BR-1 (D-12): the command scripts/aiwp-cmds.sh, a thin entry running the unified command of
    scripts/components/, gets the place of aiwp-flow.sh in the facade, told by the process tree, never wider."""

    def setUp(self):
        """A workspace with the core command, its components, a copy of the command and components elsewhere, and a
        fake process table: the session's shell (2) runs the command (30), which runs the unified command (20), its
        lib/release.py (15), a program of the core (12) and the timeout of the git (11)."""
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        base = Path(self.folder.name).resolve()
        self.root = str(base / 'ws')
        self.scripts = base / 'ws' / 'scripts'
        self.components = self.scripts / 'components'
        (self.components / 'aiwp-cmds' / 'lib').mkdir(parents=True)
        self.wrapper = self.scripts / 'aiwp-cmds.sh'
        self.wrapper.write_text('echo command\n')
        self.unified = self.components / 'aiwp-cmds' / 'aiwp-cmds.sh'
        self.unified.write_text('echo unified\n')
        self.release = self.components / 'aiwp-cmds' / 'lib' / 'release.py'
        self.release.write_text('print()\n')
        self.program = self.scripts / 'flow-promote.py'
        self.program.write_text('print()\n')
        self.elsewhere = base / 'elsewhere'
        (self.elsewhere / 'aiwp-cmds' / 'lib').mkdir(parents=True)
        for name in ('aiwp-cmds.sh', 'aiwp-cmds/aiwp-cmds.sh', 'aiwp-cmds/lib/release.py'):
            (self.elsewhere / name).write_text('echo other\n')
        self.profile = str(base / 'ws' / '.work' / 'cache' / 'aiwp-cmds' / 'profile-0123456789ab.json')
        self.table = {}

    def ident(self, path):
        """The (device, inode) of a file, as SCRIPT_FD shows it."""
        found = os.stat(path)
        return found.st_dev, found.st_ino

    def proc(self, pid, ppid, args, exe='/usr/bin/bash', cwd=None, env=(b'PATH=/usr/bin',), script=None):
        """Adds one process to the table."""
        self.table[pid] = SimpleNamespace(ppid=ppid, exe=exe, args=args, cwd=cwd or self.root, env=env, script=script)

    def chain(self, words, wrapper=None, unified=None, release=None, env=(b'PATH=/usr/bin',)):
        """Fills the table with the chain of a command line (the words after the command) down to the git."""
        self.table = {}
        wrapper, unified = str(wrapper or self.wrapper), str(unified or self.unified)
        release = str(release or self.release)
        self.proc(2, 1, ['bash', '-c', 'bash scripts/aiwp-cmds.sh ...'])
        self.proc(30, 2, ['bash', wrapper, *words], env=env, script=self.ident(wrapper))
        self.proc(20, 30, ['bash', unified, '--profile', self.profile, *words], env=env, script=self.ident(unified))
        self.proc(15, 20, ['python3', '-I', '-B', release, '--profile', self.profile, *words],
                  exe='/usr/bin/python3.12', env=env)  # fmt: skip
        self.proc(12, 15, ['python3', '-I', str(self.program), 'plan'], exe='/usr/bin/python3.12', env=env)
        self.proc(11, 12, ['timeout', '120', 'git', 'push', 'origin', 'qa'], exe='/usr/bin/timeout', env=env)

    def owned(self, pid=11):
        """command_owned of the git caller pid on the table."""
        return gf.command_owned(self.root, pid=pid, read=self.table.get)

    def test_command_owned_promote_under_core_wrapper(self):
        flows = (
            ['promote', 'qa', 'acme'], ['--session', 's-1', 'promote', 'main', 'acme'], ['prove', 'r', 'a1'],
            ['bugfix', 'publish', 'w'], ['--dry-run', 'bugfix', 'down', 'w'], ['qa', 'r', '--create'],
        )  # fmt: skip
        for words in flows:
            self.chain(words)
            self.assertTrue(self.owned(11), words)
            self.assertTrue(self.owned(12), words)
            self.assertTrue(gf.flow_owned(gf.flow_scripts(self.root), pid=11, read=self.table.get), words)
        # A subshell of the unified command, a relative path read from its folder, and ps (no folder or environment,
        # absolute paths only).
        self.chain(['promote', 'qa'])
        self.proc(16, 20, self.table[20].args, script=self.table[20].script)
        self.table[15].ppid = 16
        self.table[30].args = ['bash', 'scripts/aiwp-cmds.sh', 'promote', 'qa']
        self.assertTrue(self.owned())
        self.chain(['promote', 'qa'])
        for info in self.table.values():
            info.cwd, info.env, info.script = None, None, None
        self.assertTrue(self.owned())
        self.table[30].args = ['bash', 'scripts/aiwp-cmds.sh', 'promote', 'qa']
        self.assertFalse(self.owned(), 'ps: a relative path')

    def test_command_owned_refuses_run(self):
        for words in (['run', 'w/app', '--', 'git', 'push', 'origin', 'main'], ['open', 'feat/x', 'app'], ['status'],
                      ['push', 'w/app'], ['close', 'w'], ['record', 'w/app'], ['gate', 'w/app'], ['leave', 'w'],
                      ['--session', 's-1', 'run', 'w/app', '--', 'git'], ['--profile', '/tmp/p.json', 'promote', 'qa'],
                      ['--session', '', 'promote', 'qa'], ['--session'], [], ['--help']):  # fmt: skip
            self.chain(words)
            self.assertFalse(self.owned(), words)
            self.assertFalse(gf.flow_owned(gf.flow_scripts(self.root), pid=11, read=self.table.get), words)
        # The value of --session is the command's, as it reads it: the word after it is no subcommand.
        self.assertEqual(gf.command_words(['--session', 'promote', 'qa', 'r']), 'qa')
        self.assertEqual(gf.command_words(['--session', 's', '--dry-run', 'status']), 'status')
        # The command running for itself with run below a step of the flow, and a command the flow runs for the
        # session: below a shell of its own (the lockfile command), or a plan file (a proof), never a file of the core.
        self.chain(['promote', 'qa'])
        self.proc(14, 15, ['bash', str(self.wrapper), 'run', 'w/app', '--', 'x'], script=self.ident(self.wrapper))
        self.table[12].ppid = 14
        self.assertFalse(self.owned(), 'run below promote')
        for args in (['bash', '-c', 'bash -c "$1"; exit $?', 'flow-command', 'bash scripts/flow-promote.py'],
                     ['/bin/bash', self.root + '/.work/merges/app/plans/0a1b.sh', '/t', 'a', 'b'],
                     ['python3', '-c', 'import subprocess']):  # fmt: skip
            self.chain(['prove', 'r', 'a1'])
            self.proc(13, 15, args, exe='/usr/bin/python3' if args[0] == 'python3' else '/usr/bin/bash')
            self.table[12].ppid = 13
            self.assertFalse(self.owned(), args)
        # No command on top: a program of the core run by the session, or the gate's script running the command.
        self.chain(['promote', 'qa'])
        self.table[20].ppid = 2
        self.assertFalse(self.owned(), 'the unified command run by the session')
        self.chain(['promote', 'qa'])
        self.proc(40, 2, ['bash', str(self.scripts / 'aiwp-gate.sh'), 'gate'])
        self.table[30].ppid = 40
        self.assertFalse(self.owned(), 'another script of the core above the command')
        self.assertFalse(gf.command_owned(self.root, pid=99, read=self.table.get), 'a process it cannot read')
        loop = SimpleNamespace(ppid=11, exe='/usr/bin/bash', args=['bash', str(self.program)], cwd='/', env=(),
                               script=None)  # fmt: skip
        self.table = {11: loop}
        self.assertFalse(self.owned(), 'a loop ends')

    def test_command_owned_refuses_components_outside_core(self):
        # AIWP_COMPONENTS set to another folder: the unified command or its programs are no file of the core.
        self.chain(['promote', 'qa'], unified=self.elsewhere / 'aiwp-cmds' / 'aiwp-cmds.sh')
        self.assertFalse(self.owned())
        self.chain(['promote', 'qa'], release=self.elsewhere / 'aiwp-cmds' / 'lib' / 'release.py')
        self.assertFalse(self.owned())
        # A copy of the command elsewhere on top, or the core's name with another file read.
        self.chain(['promote', 'qa'], wrapper=self.elsewhere / 'aiwp-cmds.sh')
        self.assertFalse(self.owned())
        self.chain(['promote', 'qa'])
        self.table[30].script = self.ident(self.elsewhere / 'aiwp-cmds.sh')
        self.assertFalse(self.owned())
        # The places are the real paths of the core's scripts/ and its components.
        self.assertEqual(gf.command_places(self.root), [str(self.scripts), str(self.components)])

    def test_command_owned_refuses_injected_env(self):
        for env in ((b'BASH_ENV=/tmp/x',), (b'BASH_FUNC_git%%=() { :; }',), (b'LD_PRELOAD=/tmp/x.so',),
                    (b'SHELLOPTS=xtrace', b'PS4=$(git tag v9)')):  # fmt: skip
            self.chain(['promote', 'qa'], env=env)
            self.assertFalse(self.owned(), env)
            self.chain(['promote', 'qa'])
            self.table[15].env = env
            self.assertFalse(self.owned(), ('a program between', env))
        self.chain(['promote', 'qa'], env=(b'BASH_ENV=',))
        self.assertTrue(self.owned(), 'an empty BASH_ENV puts nothing in')

    def given(self, pid=11):
        """command_owned of the git caller pid on the table, given a wrapper and places of another layout: the
        maintenance's entry (tests/caw-work.sh, outside every place) and its components folder."""
        return gf.command_owned(self.root, pid=pid, read=self.table.get, wrapper=str(self.entry),
                                places=[str(self.outside)])  # fmt: skip

    def layout(self):
        """A layout of another caller: its entry at <base>/m/tests/caw-work.sh and its components at
        <base>/m/components/scripts, the unified command and release.py among them."""
        base = Path(self.folder.name).resolve() / 'm'
        self.entry = base / 'tests' / 'caw-work.sh'
        self.outside = base / 'components' / 'scripts'
        (self.outside / 'aiwp-cmds' / 'lib').mkdir(parents=True)
        self.entry.parent.mkdir(parents=True)
        self.entry.write_text('echo entry\n')
        for name in ('aiwp-cmds/aiwp-cmds.sh', 'aiwp-cmds/lib/release.py'):
            (self.outside / name).write_text('echo component\n')
        self.plan = base / 'tests' / 'check.sh'
        self.plan.write_text('echo plan\n')

    def test_command_owned_given_wrapper_and_places(self):
        # aiwp-cmds-switch D10: the maintenance's root guard gives its entry and its components folder; the chain is
        # the same test, the entry counting as a file of it wherever it is, its subcommand a publication.
        self.layout()
        unified = self.outside / 'aiwp-cmds' / 'aiwp-cmds.sh'
        release = self.outside / 'aiwp-cmds' / 'lib' / 'release.py'
        for words in (['promote', 'qa', '--open'], ['prove', 'w', 'a1'], ['bugfix', 'down', 'w'],
                      ['--session', 's-1', 'promote', 'qa', 'w', 'a1']):  # fmt: skip
            self.chain(words, wrapper=self.entry, unified=unified, release=release)
            self.table[12].args = ['python3', '-I', str(release), 'plan']
            self.assertTrue(self.given(11), words)
            self.assertFalse(self.owned(11), ('the core of the root is not given', words))
        # The git run by the entry itself, for a publication: the entry is its top.
        self.table = {}
        self.proc(2, 1, ['bash', '-c', 'bash tests/caw-work.sh promote qa'])
        self.proc(30, 2, ['bash', str(self.entry), 'promote', 'qa'], script=self.ident(self.entry))
        self.proc(11, 30, ['timeout', '120', 'git', 'push', 'origin', 'qa'], exe='/usr/bin/timeout')
        self.assertTrue(self.given(11))
        # The same chain under a command that is no publication, a copy of the entry elsewhere, or the given wrapper
        # with another file read: not the flow's.
        for words in (['status'], ['run', 'w', '--', 'git', 'push'], ['record', 'w', 'base=x'], ['close', 'w'], []):
            self.chain(words, wrapper=self.entry, unified=unified, release=release)
            self.table[12].args = ['python3', '-I', str(release), 'plan']
            self.assertFalse(self.given(), words)
        self.chain(['promote', 'qa'], wrapper=self.elsewhere / 'aiwp-cmds.sh', unified=unified, release=release)
        self.table[12].args = ['python3', '-I', str(release), 'plan']
        self.assertFalse(self.given(), 'a copy of the entry elsewhere')
        self.chain(['promote', 'qa'], wrapper=self.entry, unified=unified, release=release)
        self.table[12].args = ['python3', '-I', str(release), 'plan']
        self.table[30].script = self.ident(self.elsewhere / 'aiwp-cmds.sh')
        self.assertFalse(self.given(), 'another file read')
        # The defaults stay the core's: no wrapper or places given is today's call.
        self.chain(['promote', 'qa'])
        self.assertEqual(self.owned(), gf.command_owned(self.root, pid=11, read=self.table.get, wrapper=None,
                                                        places=None))  # fmt: skip

    def test_command_owned_given_places_refuses_a_plan_outside_them(self):
        # A program outside the given places between the git and the entry (a plan file of the publication in tests/,
        # the core's scripts/ of the root, the components a variable names elsewhere) breaks the chain: not owned.
        self.layout()
        unified = self.outside / 'aiwp-cmds' / 'aiwp-cmds.sh'
        release = self.outside / 'aiwp-cmds' / 'lib' / 'release.py'
        for program in (self.plan, self.program, self.elsewhere / 'aiwp-cmds' / 'lib' / 'release.py'):
            self.chain(['prove', 'w', 'a1'], wrapper=self.entry, unified=unified, release=release)
            self.table[12].args = ['python3', '-I', str(program), 'plan']
            self.assertFalse(self.given(11), program)
            self.assertFalse(self.given(12), program)
        self.chain(['promote', 'qa'], wrapper=self.entry, unified=self.elsewhere / 'aiwp-cmds' / 'aiwp-cmds.sh',
                   release=release)  # fmt: skip
        self.table[12].args = ['python3', '-I', str(release), 'plan']
        self.assertFalse(self.given(), 'the unified command elsewhere')
        self.chain(['promote', 'qa'], wrapper=self.entry, unified=unified, release=release, env=(b'BASH_ENV=/tmp/x',))
        self.table[12].args = ['python3', '-I', str(release), 'plan']
        self.assertFalse(self.given(), 'code put into the entry')


@unittest.skipUnless(subprocess.run(['sh', '-c', 'command -v bash'], capture_output=True).returncode == 0, 'needs bash')
class FacadeFastPathTests(unittest.TestCase):
    """W-8 of git-flow: facade/git runs a subcommand of NEVER_MOVES with no Python started, read from guard_flow.py
    (the one list); every other command still takes guard_flow.py facade."""

    def setUp(self):
        """A folder with a python3 that always fails (exit 3), first on PATH, and a folder that is no repository."""
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        stubs = Path(self.tmp.name) / 'stubs'
        stubs.mkdir()
        (stubs / 'python3').write_text('#!/bin/sh\nexit 3\n', encoding='utf-8')
        (stubs / 'python3').chmod(0o755)
        self.env = {**os.environ, 'PATH': f'{stubs}:{os.environ["PATH"]}', 'GIT_CONFIG_NOSYSTEM': '1'}
        self.cwd = Path(self.tmp.name) / 'elsewhere'
        self.cwd.mkdir()

    def facade(self, *args):
        """Runs facade/git with the failing python3; returns (exit code, stderr)."""
        done = subprocess.run(
            ['bash', str(SCRIPTS / 'facade' / 'git'), *args],
            cwd=self.cwd,
            env=self.env,
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )
        return done.returncode, done.stderr

    def test_the_list_of_the_fast_path_is_never_moves(self):
        """The awk of facade/git reads exactly NEVER_MOVES out of guard_flow.py."""
        text = (SCRIPTS / 'facade' / 'git').read_text(encoding='utf-8')
        program = text.split('awk -v q="\'" \'', 1)[1].split("' \\", 1)[0]
        done = subprocess.run(
            ['awk', '-v', "q='", program, str(SCRIPTS / 'guard_flow.py')],
            capture_output=True,
            text=True,
            check=True,
            timeout=30,
        )
        self.assertEqual(set(done.stdout.split()), set(gf.NEVER_MOVES))
        self.assertFalse(gf.NEVER_MOVES & gf.HOOKED)

    def test_a_read_starts_no_python_and_a_move_does(self):
        """version, -C <folder> -c <key=value> rev-parse and log run with python3 failing; commit, push, config and
        branch reach guard_flow.py (which cannot run here: refused)."""
        rc, err = self.facade('version')
        self.assertEqual((rc, err), (0, ''))
        rc, err = self.facade('-C', str(self.cwd), '-c', 'core.pager=cat', 'rev-parse', '--git-path', 'x')
        self.assertNotIn('could not run', err)
        for args in (
            ['commit', '-m', 'x'],
            ['push'],
            ['config', 'core.hooksPath', '/x'],
            ['-C', '.', 'branch', 'y'],
            ['-c', 'status', 'push'],
        ):
            rc, err = self.facade(*args)
            self.assertEqual(rc, 1, args)
            self.assertIn('the git flow check could not run', err, args)
