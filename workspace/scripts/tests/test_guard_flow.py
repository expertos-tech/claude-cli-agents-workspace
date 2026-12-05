"""Unit tests of scripts/guard_flow.py, in-process so the coverage gate measures them (no git binary is needed: the
repository is a fake). The wiring in the Bash guard is tested in test_guard_bash.py; the facade, the guard and the hooks
of a real clone, end to end, in scripts/tests/git-flow/groups/guard.sh. Names are invented (billing-api).
"""

import contextlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location('guard_flow_under_test', SCRIPTS / 'guard_flow.py')
gf = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(gf)

# Words a refusal must never hold (BR-7, AC-4): the variable, or a hint at a way around the locks.
NEVER_SAID = ('gate_override', 'override', 'release', 'human')


class FakeRepo:
    """A repository for the judges: the branch HEAD is on, local tags, known branches, aliases and existing paths."""

    def __init__(self, head='feat/login-null', tags=(), branches=(), aliases=None, paths=()):
        """Keeps what the judges may ask."""
        self.current, self.tags, self.branches = head, set(tags), set(branches)
        self.aliases, self.paths = aliases or {}, set(paths)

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


def judged(line, repo=None):
    """The verdict on a git command line (the words after git), in a clone with the repository given."""
    words = line.split()
    return gf.verdict(words[0], words[1:], repo or FakeRepo())


def neutral(test, reason):
    """Asserts a refusal that says why without naming the variable or suggesting a way around the locks."""
    test.assertTrue(reason, reason)
    for word in NEVER_SAID:
        test.assertNotIn(word, reason.lower(), reason)


class ReleaseTextTests(unittest.TestCase):
    def test_every_spelling_of_the_name_is_seen(self):
        for text in (
            'GIT_GATE_OVERRIDE=human git push', 'export GIT_GATE_OVERRIDE=human', 'env GIT_GATE_OVERRIDE=human git',
            'git_gate_override', 'GIT_GATE_"OVERRIDE"=human', "GIT_GATE_\\OVERRIDE=human",
            "os.environ['GIT_GATE_' + 'OVERRIDE'] = 'human'", 'GIT GATE OVERRIDE',
        ):  # fmt: skip
            self.assertTrue(gf.names_release(text), text)
        for text in ('GIT_GATE', 'OVERRIDE', 'git push origin feat/x', 'GATE_OVERRIDE', ''):
            self.assertFalse(gf.names_release(text), text)
        self.assertEqual(gf.release_count('GIT_GATE_OVERRIDE a GIT_GATE_OVERRIDE'), 2)

    def test_the_reasons_are_neutral(self):
        for reason in (gf.LINE_REASON, gf.WRITE_REASON, gf.HOOKS_REASON, gf.CONFIG_HOOKS_REASON):
            neutral(self, reason)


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

    def test_aliases_are_followed(self):
        repo = FakeRepo(aliases={'p': 'push origin HEAD:main', 'sh': '!git push', 'bad': 'push "x', 'loop': 'loop',
                                 'st': 'status'})  # fmt: skip
        self.assertIn('is a permanent branch', judged('p', repo))
        for line in ('st', 'status', 'push origin HEAD --help', 'unknown --help'):
            self.assertIsNone(judged(line, repo), line)
        self.assertIn('cannot be read', judged('bad', repo))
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
        self.assertTrue(gf.in_clone('/w/tmp/work/2026-12-05-x/billing-api/.git', '/w'))
        self.assertFalse(gf.in_clone('/w/projects/billing-api/.git', '/w'))
        self.assertFalse(gf.in_clone('/w/tmp/work', '/w'))
        self.assertFalse(gf.in_clone('', '/w'))


class FacadeTests(unittest.TestCase):
    """AC-3 at run time: the facade judges only a clone of tmp/work/, and only inside a session (the shell part)."""

    def clone_run(self, head='feat/login-null', where='/w/tmp/work/2026-12-05-x/billing-api/.git'):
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
        for where in ('/w/projects/billing-api/.git', '/elsewhere/.git'):
            self.assertIsNone(self.facade('push origin HEAD:main', self.clone_run(where=where)), where)
        self.assertIsNone(self.facade('push origin HEAD:main', FakeRun()))

    def test_the_folder_and_the_location_reach_the_reads(self):
        run = self.clone_run()
        self.facade('-C sub --work-tree x -c a=b push origin HEAD:main', run, cwd='/w/tmp/work/w/c')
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
        with (
            mock.patch.object(gf, 'facade_verdict', side_effect=lambda *a, **k: k['in_session']() and 'no') as fake,
            mock.patch.dict(os.environ, {'CLAUDECODE': '1'}),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            self.assertEqual(gf.main(['facade', '/usr/bin/git', 'push']), gf.EXIT_REFUSED)
        self.assertTrue(fake.called)

    def test_b1_the_facade_refuses_what_no_judge_reads(self):
        for line in ('send-pack origin HEAD:refs/heads/developer', '-C sub send-pack /srv/r.git :refs/tags/v1.0.0',
                     'http-push x HEAD:main', 'for-each-repo --config=x push'):  # fmt: skip
            reason = self.facade(line)
            self.assertIn('no command the git flow check reads', reason, line)
            neutral(self, reason)
        self.assertIsNone(self.facade('send-pack origin HEAD:main', self.clone_run(where='/w/projects/p/.git')))
        self.assertIsNone(self.facade('send-pack --help'))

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
    """BR-7, AC-4: a file the session writes and a later command reads never carries the release."""

    def test_written_content_that_names_it_is_refused(self):
        for tool_input in (
            {'file_path': '/w/custom/env/flow.env', 'content': 'GIT_GATE_OVERRIDE=human\n'},
            {'file_path': '/home/u/.profile', 'old_string': 'x', 'new_string': 'export GIT_GATE_OVERRIDE=human'},
            {'file_path': '/w/a.sh', 'edits': [{'old_string': 'a', 'new_string': 'b'},
                                               {'old_string': 'c', 'new_string': "GIT_GATE_'OVERRIDE'=human"}]},
            {'notebook_path': '/w/n.ipynb', 'new_source': "os.environ['GIT_GATE_' + 'OVERRIDE'] = 'human'"},
        ):  # fmt: skip
            self.assertEqual(gf.write_verdict({'tool_input': tool_input}), gf.WRITE_REASON, tool_input)

    def test_w1_a_path_inside_a_git_folder_is_refused(self):
        # qa of stage 2b, W-1: a Write of a clone's hook or configuration was not refused.
        with tempfile.TemporaryDirectory() as folder:
            os.makedirs(os.path.join(folder, 'c', '.git', 'hooks'))
            os.symlink(os.path.join(folder, 'c', '.git', 'hooks'), os.path.join(folder, 'c', 'h'))
            for tool_input in (
                {'file_path': '/w/tmp/work/2026-12-05-x/billing-api/.git/hooks/pre-push', 'content': 'exit 0\n'},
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

    def test_other_content_and_removing_it_pass(self):
        for tool_input in (
            {'file_path': '/w/a.txt', 'content': 'hello'},
            {'file_path': '/nonexistent/a.sh', 'old_string': 'GIT_GATE_OVERRIDE=human', 'new_string': ''},
            {'notebook_path': '/w/n.ipynb', 'new_source': 'print(1)', 'cell_id': 'GIT_GATE_OVERRIDE'},
        ):  # fmt: skip
            self.assertIsNone(gf.write_verdict({'tool_input': tool_input}), tool_input)

    def test_an_edit_that_completes_the_name_in_the_file_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'a.sh')
            Path(path).write_text('export GIT_GATE_X=1\nexport GIT_GATE_OVERRIDE=kept\n')
            completes = {'file_path': path, 'old_string': '_X=1', 'new_string': '_OVERRIDE=human'}
            self.assertEqual(gf.write_verdict({'tool_input': completes}), gf.WRITE_REASON)
            every = {'file_path': path, 'edits': [{'old_string': 'X', 'new_string': 'OVERRIDE', 'replace_all': True}]}
            self.assertEqual(gf.write_verdict({'tool_input': every}), gf.WRITE_REASON)
            keeps = {'file_path': path, 'old_string': 'kept', 'new_string': 'other'}
            self.assertIsNone(gf.write_verdict({'tool_input': keeps}))
            with mock.patch.object(gf, 'MAX_FILE_BYTES', 1):
                self.assertIsNone(gf.write_verdict({'tool_input': completes}))

    def test_main_write(self):
        def run(data):
            stdin = io.TextIOWrapper(io.BytesIO(json.dumps(data).encode('utf-8')))
            out = io.StringIO()
            with mock.patch.object(sys, 'stdin', stdin), contextlib.redirect_stdout(out):
                code = gf.main(['write'])
            return code, out.getvalue()

        code, out = run(
            {'tool_name': 'Write', 'tool_input': {'file_path': '/w/e.env', 'content': 'GIT_GATE_OVERRIDE=1'}}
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
