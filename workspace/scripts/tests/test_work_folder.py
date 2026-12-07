"""Tests of scripts/work-folder.py, in-process so the coverage gate measures them, on throwaway workspace roots.

The scenarios with a real git (skipped where git is missing, as in the coverage image) prove the move end to end: a
clone with an absolute core.hooksPath and a commit never pushed, a worktree of a repository of projects/ with an
uncommitted change, a worktree of a moved clone, a locked worktree, request.md, a target that exists, a rerun,
--dry-run, tmp/ deleted after the move with nothing lost (AC-4 of the request work-folder), tmp/work/merges/ into
.work/merges/ and never .work/clones/merges/, and the root's own map with its notes; a deploy checkout kept
by a running stack, a running playground and a promotion's worktree, moved with their attention: lines. The tests with
a fake git cover what a real one rarely does: a refusal, a failure, a missing hooks folder. The names are invented
(billing-api).
"""

import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location('work_folder', SCRIPTS / 'work-folder.py')
wf = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(wf)

HAS_GIT = shutil.which('git') is not None
WORK = '2026-12-06-totals'
IDENTITY = ['-c', 'user.name=Test', '-c', 'user.email=test@example.com', '-c', 'commit.gpgsign=false']


def git(*args, cwd=None):
    """Runs git for the scene, asserting success; returns its stdout."""
    done = subprocess.run(['git', *IDENTITY, *args], cwd=cwd or '/', capture_output=True, text=True, check=False)
    if done.returncode != 0:
        raise AssertionError(f'git {" ".join(args)}: {done.stderr}')
    return done.stdout


class Base(unittest.TestCase):
    """A throwaway workspace root with tmp/, and a git that reads no configuration of this machine."""

    def setUp(self):
        """Makes the root; isolates git from the global and system configuration."""
        self.tmp = tempfile.TemporaryDirectory()
        self.root = os.path.realpath(self.tmp.name)
        os.makedirs(os.path.join(self.root, 'tmp'))
        env = {'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_CONFIG_NOSYSTEM': '1', 'GIT_TERMINAL_PROMPT': '0'}
        patcher = mock.patch.dict(os.environ, env)
        patcher.start()
        self.addCleanup(patcher.stop)

    def tearDown(self):
        """Removes the root."""
        self.tmp.cleanup()

    def path(self, rel):
        """An absolute path under the root."""
        return os.path.join(self.root, rel)

    def write(self, rel, text='x\n'):
        """Writes a file under the root, making its folders."""
        os.makedirs(os.path.dirname(self.path(rel)), exist_ok=True)
        Path(self.path(rel)).write_text(text, encoding='utf-8')

    def move(self, *args, runner=None):
        """Runs move in-process on the root; returns (exit code, output)."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stderr(err):
            code = wf.main(['move', '--root', self.root, *args], runner=runner or wf.run_git, out=out)
        return code, out.getvalue() + err.getvalue()


@unittest.skipUnless(HAS_GIT, 'git is not on this machine')
class RealGitTest(Base):
    """The move with a real git."""

    def setUp(self):
        """projects/billing-api with a bare remote, a work clone with its hooks, and a worktree of the project."""
        super().setUp()
        remote = self.path('remotes/billing-api.git')
        git('init', '-q', '--bare', '-b', 'main', remote)
        self.project = self.path('projects/billing-api')
        git('init', '-q', '-b', 'main', self.project)
        self.write('projects/billing-api/total.txt', '1\n')
        git('-C', self.project, 'add', '.')
        git('-C', self.project, 'commit', '-q', '-m', 'first')
        git('-C', self.project, 'remote', 'add', 'origin', remote)
        git('-C', self.project, 'push', '-q', 'origin', 'main')
        # The work clone, as aiwp-cmds.sh open makes it: its hooks in its own .git/hooks, core.hooksPath absolute.
        self.clone = self.path(f'tmp/work/{WORK}/billing-api')
        git('clone', '-q', '--local', self.project, self.clone)
        git('-C', self.clone, 'switch', '-q', '-c', 'feat/totals')
        hooks = os.path.join(self.clone, '.git', 'hooks')
        git('config', '--file', os.path.join(self.clone, '.git', 'config'), 'core.hooksPath', hooks)
        hook = os.path.join(hooks, 'post-commit')
        Path(hook).write_text('#!/bin/sh\ngit rev-parse HEAD > "$(git rev-parse --git-dir)/hook-ran"\n')
        os.chmod(hook, 0o755)
        self.write(f'tmp/work/{WORK}/billing-api/total.txt', '2\n')
        git('-C', self.clone, 'commit', '-q', '-am', 'never pushed')
        self.unpushed = git('-C', self.clone, 'rev-parse', 'HEAD').strip()
        self.write(f'tmp/work/{WORK}/.request', 'custom/requests/doing/totals.md\n')
        # A worktree of the project, with an uncommitted change and an untracked file.
        self.worktree = self.path('tmp/worktrees/billing-api/feat-x')
        git('-C', self.project, 'worktree', 'add', '-q', '-b', 'feat/x', self.worktree)
        self.write('tmp/worktrees/billing-api/feat-x/total.txt', 'draft\n')
        self.write('tmp/worktrees/billing-api/feat-x/notes.txt', 'untracked\n')
        self.write('tmp/request.md', '# Totals\n')

    def listed(self, repo):
        """The real paths git worktree list of a repository gives."""
        lines = git('-C', repo, 'worktree', 'list', '--porcelain').splitlines()
        return {os.path.realpath(line[len('worktree ') :]) for line in lines if line.startswith('worktree ')}

    def assert_intact(self):
        """The clone, its hooks, its commit and the worktree with its change, at their new place."""
        clone = self.path(f'.work/clones/{WORK}/billing-api')
        self.assertEqual(git('-C', clone, 'rev-parse', 'HEAD').strip(), self.unpushed)
        hooks = git('config', '--file', os.path.join(clone, '.git', 'config'), 'core.hooksPath').strip()
        self.assertEqual(hooks, os.path.join(clone, '.git', 'hooks'))
        worktree = self.path('.work/worktrees/billing-api/feat-x')
        self.assertIn(worktree, self.listed(self.project))
        self.assertEqual(Path(worktree, 'total.txt').read_text(), 'draft\n')
        status = git('-C', worktree, 'status', '--porcelain')
        self.assertIn(' M total.txt', status)
        self.assertIn('?? notes.txt', status)
        self.assertEqual(Path(self.path('.work/request.md')).read_text(), '# Totals\n')
        self.assertTrue(Path(self.path(f'.work/clones/{WORK}/.request')).is_file())

    def test_move_keeps_everything(self):
        """The clone, the worktree and request.md move; the hooks path follows; the worktree is moved by git."""
        code, out = self.move()
        self.assertEqual(code, 0, out)
        self.assertIn(f'moved: tmp/work/{WORK} -> .work/clones/{WORK}', out)
        self.assertIn('moved: tmp/worktrees/billing-api/feat-x -> .work/worktrees/billing-api/feat-x', out)
        self.assertIn('moved: tmp/request.md -> .work/request.md', out)
        self.assertIn(f'fixed: .work/clones/{WORK}/billing-api: core.hookspath -> .work/clones/{WORK}/billing-api', out)
        self.assertIn(f'check: .work/clones/{WORK}/billing-api: ok (clone, branch feat/totals, hooks', out)
        self.assertIn('check: .work/worktrees/billing-api/feat-x: ok (worktree, branch feat/x)', out)
        self.assertNotIn('attention', out)
        self.assert_intact()
        # A commit in the moved clone runs its hooks from the new place.
        clone = self.path(f'.work/clones/{WORK}/billing-api')
        self.write(f'.work/clones/{WORK}/billing-api/total.txt', '3\n')
        git('-C', clone, 'commit', '-q', '-am', 'after the move')
        ran = Path(clone, '.git', 'hook-ran').read_text().strip()
        self.assertEqual(ran, git('-C', clone, 'rev-parse', 'HEAD').strip())

    def test_tmp_deleted_after_the_move_loses_nothing(self):
        """AC-4: once moved, deleting tmp/ loses nothing."""
        code, out = self.move()
        self.assertEqual(code, 0, out)
        shutil.rmtree(self.path('tmp'))
        self.assert_intact()
        git('-C', self.project, 'worktree', 'prune')
        self.assertIn(self.path('.work/worktrees/billing-api/feat-x'), self.listed(self.project))

    def test_rerun_is_quiet(self):
        """A second run finds nothing left to move: no line, exit 0."""
        self.assertEqual(self.move()[0], 0)
        self.assertEqual(self.move(), (0, ''))
        self.assert_intact()

    def test_dry_run_changes_nothing(self):
        """--dry-run prints the plan and the repositories, moves nothing."""
        code, out = self.move('--dry-run')
        self.assertEqual(code, 0, out)
        self.assertIn(f'would move: tmp/work/{WORK} -> .work/clones/{WORK}', out)
        self.assertIn('(git worktree move)', out)
        self.assertIn(f'found: clone tmp/work/{WORK}/billing-api', out)
        self.assertIn('found: worktree tmp/worktrees/billing-api/feat-x of projects/billing-api', out)
        self.assertFalse(os.path.exists(self.path('.work')))
        self.assertTrue(os.path.isdir(self.clone))

    def test_target_that_exists_is_refused(self):
        """A target in .work/ is never overwritten: refused, both kept, the rest moves, exit 1."""
        self.write('.work/request.md', '# Newer\n')
        code, out = self.move()
        self.assertEqual(code, 1, out)
        self.assertIn('refused: tmp/request.md: .work/request.md exists; left in place, nothing lost', out)
        self.assertEqual(Path(self.path('tmp/request.md')).read_text(), '# Totals\n')
        self.assertEqual(Path(self.path('.work/request.md')).read_text(), '# Newer\n')
        self.assertTrue(os.path.isdir(self.path(f'.work/clones/{WORK}/billing-api')))
        # The rerun refuses it again, and moves nothing else.
        code, out = self.move()
        self.assertEqual((code, out.count('refused:')), (1, 1), out)

    def test_worktree_of_a_moved_clone(self):
        """A worktree of a work clone, both moved: renamed, then repaired from the clone at its new place."""
        linked = self.path('tmp/worktrees/billing-api-spike')
        git('-C', self.clone, 'worktree', 'add', '-q', '-b', 'spike', linked)
        self.write('tmp/worktrees/billing-api-spike/spike.txt', 'spike\n')
        code, out = self.move('--path', 'work=clones', '--path', 'worktrees')
        self.assertEqual(code, 0, out)
        clone, new = self.path(f'.work/clones/{WORK}/billing-api'), self.path('.work/worktrees/billing-api-spike')
        self.assertIn(
            f'repaired: the worktrees of .work/clones/{WORK}/billing-api: .work/worktrees/billing-api-spike', out
        )
        self.assertIn(new, self.listed(clone))
        self.assertIn('?? spike.txt', git('-C', new, 'status', '--porcelain'))
        self.assertIn('check: .work/worktrees/billing-api-spike: ok (worktree, branch spike)', out)

    def test_worktree_inside_a_clone_and_outside_the_moved_paths(self):
        """A clone's worktree inside its own tree moves with it; one outside tmp/ stays and is repaired."""
        inner = os.path.join(self.clone, '.claude', 'worktrees', 'agent')
        outer = self.path('elsewhere/agent')
        git('-C', self.clone, 'worktree', 'add', '-q', '--detach', inner)
        git('-C', self.clone, 'worktree', 'add', '-q', '-b', 'outer', outer)
        code, out = self.move('--path', 'work=clones')
        self.assertEqual(code, 0, out)
        clone = self.path(f'.work/clones/{WORK}/billing-api')
        self.assertTrue({os.path.join(clone, '.claude', 'worktrees', 'agent'), outer} <= self.listed(clone))
        self.assertEqual(git('-C', outer, 'branch', '--show-current').strip(), 'outer')
        self.assertIn('check: elsewhere/agent: ok (worktree, branch outer)', out)
        self.assertIn(f'check: .work/clones/{WORK}/billing-api/.claude/worktrees/agent: ok (worktree, detached)', out)

    def test_locked_worktree_is_renamed_and_repaired(self):
        """git worktree move refuses a locked worktree: it is renamed and repaired, still listed, still locked."""
        git('-C', self.project, 'worktree', 'lock', self.worktree)
        code, out = self.move('--path', 'worktrees')
        self.assertEqual(code, 0, out)
        self.assertIn('note: git worktree move tmp/worktrees/billing-api/feat-x refused', out)
        self.assertIn('repaired: the worktrees of projects/billing-api: .work/worktrees/billing-api/feat-x', out)
        self.assertIn(self.path('.work/worktrees/billing-api/feat-x'), self.listed(self.project))

    def test_clone_whose_objects_live_in_a_moved_clone(self):
        """A clone made with --shared from another moved clone: its alternates follow, its history stays readable."""
        shared = self.path(f'tmp/work/{WORK}/billing-api-copy')
        git('clone', '-q', '--shared', self.clone, shared)
        code, out = self.move('--path', 'work=clones')
        self.assertEqual(code, 0, out)
        self.assertIn(f'fixed: .work/clones/{WORK}/billing-api-copy: objects/info/alternates', out)
        copy = self.path(f'.work/clones/{WORK}/billing-api-copy')
        self.assertEqual(git('-C', copy, 'rev-parse', 'HEAD').strip(), self.unpushed)
        shutil.rmtree(self.path('tmp'))
        git('-C', copy, 'fsck', '--connectivity-only', '--no-progress')

    def test_wildcard_and_folders_of_the_root_list(self):
        """The root's own list: loose *.md files and folders such as analyses; a folder or a nested file is not
        taken by a wildcard."""
        self.write('tmp/notes.md', '# Notes\n')
        self.write('tmp/analyses/a.md', '# A\n')
        os.makedirs(self.path('tmp/dir.md'))
        code, out = self.move('--path', '*.md', '--path', 'analyses')
        self.assertEqual(code, 0, out)
        for rel in ('notes.md', 'request.md', 'analyses/a.md'):
            self.assertTrue(os.path.isfile(self.path(f'.work/{rel}')), rel)
        self.assertTrue(os.path.isdir(self.path('tmp/dir.md')))
        self.assertTrue(os.path.isdir(self.clone))

    def merges(self):
        """The lock and log of a merge and the record of a fix, under tmp/work/merges/ as the flow keeps them."""
        self.write('tmp/work/merges/billing-api/.lock', 'pid 1\n')
        self.write('tmp/work/merges/billing-api/feat_totals.log', 'phase1\tdone\n')
        self.write(f'tmp/work/merges/.fixes/{WORK}', 'projects/billing-api\tfix-main/totals\tmain\n')

    def assert_merges_moved(self):
        """The locks and logs are in .work/merges/, never in .work/clones/merges/."""
        self.assertEqual(Path(self.path('.work/merges/billing-api/feat_totals.log')).read_text(), 'phase1\tdone\n')
        self.assertTrue(os.path.isfile(self.path('.work/merges/billing-api/.lock')))
        self.assertTrue(os.path.isfile(self.path(f'.work/merges/.fixes/{WORK}')))
        self.assertFalse(os.path.lexists(self.path('.work/clones/merges')))

    def test_default_map_puts_merges_out_of_the_clones(self):
        """The product's map: tmp/work/merges/ goes to .work/merges/, the other entries of tmp/work/ to
        .work/clones/."""
        self.merges()
        code, out = self.move('--dry-run')
        self.assertEqual(code, 0, out)
        self.assertIn('would move: tmp/work/merges/billing-api -> .work/merges/billing-api', out)
        self.assertNotIn('.work/clones/merges', out)
        code, out = self.move()
        self.assertEqual(code, 0, out)
        self.assertIn('moved: tmp/work/merges/.fixes -> .work/merges/.fixes', out)
        self.assertNotIn('.work/clones/merges', out)
        self.assert_merges_moved()
        self.assert_intact()
        self.assertEqual(self.move(), (0, ''))

    ROOT_MAP = ('--path', 'work/merges=merges', '--path', 'work=clones', '--path', 'request.md', '--path', 'requests',
                '--path', 'analyses', '--path', 'pending-requests', '--path', '*.md=notes')  # fmt: skip

    def assert_root_map(self, *args):
        """The root's temporary wrapper: the merges, the clones, request.md, the loose requests, the analyses, the
        pending requests and the loose notes into .work/notes/; request.md, named, is never taken by '*.md'; a rerun
        is quiet; tmp/ can go after."""
        self.merges()
        self.write('tmp/handoff.md', '# Handoff\n')
        self.write('tmp/requests/2026-12-06-loose.md', '# Loose\n')
        self.write('tmp/analyses/usage.md', '# Usage\n')
        self.write('tmp/pending-requests/next.md', '# Next\n')
        code, out = self.move(*args)
        self.assertEqual(code, 0, out)
        self.assertNotIn('attention', out)
        self.assert_merges_moved()
        self.assertEqual(Path(self.path('.work/request.md')).read_text(), '# Totals\n')
        self.assertFalse(os.path.lexists(self.path('.work/notes/request.md')))
        self.assertEqual(Path(self.path('.work/notes/handoff.md')).read_text(), '# Handoff\n')
        for rel in ('requests/2026-12-06-loose.md', 'analyses/usage.md', 'pending-requests/next.md'):
            self.assertTrue(os.path.isfile(self.path(f'.work/{rel}')), rel)
        self.assertEqual(self.move(*args), (0, ''))
        shutil.rmtree(self.path('tmp'))
        clone = self.path(f'.work/clones/{WORK}/billing-api')
        self.assertEqual(git('-C', clone, 'rev-parse', 'HEAD').strip(), self.unpushed)

    def test_the_root_map(self):
        """The root's list as the wrapper gives it."""
        self.assert_root_map(*self.ROOT_MAP)

    def test_the_root_map_with_work_before_its_merges(self):
        """work given before work/merges: the merges still go to .work/merges/, never into .work/clones/."""
        self.assert_root_map(*self.ROOT_MAP[2:4], *self.ROOT_MAP[:2], *self.ROOT_MAP[4:])

    def test_bare_repository_kept_by_custom_repos(self):
        """custom-repos/undone/<item>.git, a bare-like git folder, moves whole and is checked."""
        kept = self.path('tmp/custom-repos/undone/20261206-101500-pocs-acme.git')
        git('clone', '-q', '--bare', self.project, kept)
        code, out = self.move('--path', 'custom-repos/undone=undone-repos')
        self.assertEqual(code, 0, out)
        self.assertIn('check: .work/undone-repos/20261206-101500-pocs-acme.git: ok (bare, branch main)', out)

    def running_group(self):
        """A process group that runs until the test ends; returns its pid (the group's leader)."""
        process = subprocess.Popen(['sleep', '300'], start_new_session=True)
        self.addCleanup(process.wait)
        self.addCleanup(process.kill)
        return process.pid

    def stack_playground_and_flow(self):
        """A deploy checkout kept with its override, a running playground, a stopped one, a deploy checkout with no
        override, and a promotion's worktree of the project, all under tmp/."""
        checkout = self.path('tmp/deploy/billing-api-main')
        git('clone', '-q', '--local', '--no-checkout', self.project, checkout)
        self.write('tmp/deploy/billing-api-main.binds.compose.yaml', 'services: {}\n')
        git('clone', '-q', '--local', '--no-checkout', self.project, self.path('tmp/deploy/old-main'))
        state = {'target': f'{WORK}/shop', 'services': [{'name': 'web', 'pid': self.running_group(), 'token': 'x'}]}
        self.write(f'tmp/playground/{WORK}/shop/playground.json', json.dumps(state))
        self.write(f'tmp/playground/{WORK}/shop/data/db.txt', 'rows\n')
        self.write('tmp/playground/final/site/playground.json', json.dumps({'services': [{'name': 'web', 'pid': 0}]}))
        git('-C', self.project, 'worktree', 'add', '-q', '--detach', self.path('tmp/flow/billing-api'), 'main')

    def test_deploy_playground_and_flow_move_with_their_attention_lines(self):
        """The default list takes deploy/, playground/ and flow/: the checkout kept by a stack and the running
        playground are named in attention: lines that do not fail the run; the promotion's worktree is moved by git;
        tmp/ can go after."""
        self.stack_playground_and_flow()
        code, out = self.move()
        self.assertEqual(code, 0, out)
        self.assertIn('moved: tmp/deploy/billing-api-main -> .work/deploy/billing-api-main', out)
        self.assertIn(
            'moved: tmp/deploy/billing-api-main.binds.compose.yaml -> .work/deploy/billing-api-main.binds.compose.yaml',
            out,
        )
        self.assertIn(f'moved: tmp/playground/{WORK} -> .work/playgrounds/{WORK}', out)
        self.assertIn('moved: tmp/flow/billing-api -> .work/release-tests/billing-api', out)
        self.assertIn('check: .work/release-tests/billing-api: ok (worktree, detached)', out)
        self.assertIn(
            'attention: .work/deploy/billing-api-main: the checkout of main a running final stack may bind, moved from '
            'tmp/deploy/billing-api-main while in use, what runs still names the old path: redeploy it with '
            '/docker-deploy (bash scripts/aiwp-cmds.sh deploy billing-api main)',
            out,
        )
        self.assertIn(
            f'attention: .work/playgrounds/{WORK}/shop: a playground that runs, moved from tmp/playground/{WORK}/shop '
            'while in use, what runs still names the old path: close it and start it again (bash '
            f'scripts/aiwp-cmds.sh playground --stop {WORK}/shop, then bash scripts/aiwp-cmds.sh playground '
            f'{WORK}/shop)',
            out,
        )
        self.assertEqual(out.count('attention:'), 2, out)
        shutil.rmtree(self.path('tmp'))
        git('-C', self.project, 'worktree', 'prune')
        self.assertIn(self.path('.work/release-tests/billing-api'), self.listed(self.project))
        self.assertEqual(Path(self.path(f'.work/playgrounds/{WORK}/shop/data/db.txt')).read_text(), 'rows\n')
        self.assertTrue(os.path.isfile(self.path('.work/playgrounds/final/site/playground.json')))
        self.assertTrue(os.path.isdir(self.path('.work/deploy/old-main/.git')))

    def test_dry_run_names_what_is_in_use(self):
        """--dry-run names the stack and the playground in use as it would move them, and moves nothing."""
        self.stack_playground_and_flow()
        code, out = self.move('--dry-run', '--path', 'deploy', '--path', 'playground=playgrounds')
        self.assertEqual(code, 0, out)
        self.assertIn('attention: .work/deploy/billing-api-main: the checkout of main a running final stack may '
                      'bind, would move from tmp/deploy/billing-api-main while in use', out)  # fmt: skip
        self.assertIn(f'attention: .work/playgrounds/{WORK}/shop: a playground that runs, would move', out)
        self.assertFalse(os.path.exists(self.path('.work')))
        # A target that exists is refused, not announced as a move.
        self.write(f'.work/playgrounds/{WORK}/shop/playground.json', '{}')
        code, out = self.move('--dry-run', '--path', 'playground=playgrounds')
        self.assertEqual(code, 1, out)
        self.assertNotIn('attention: .work/playgrounds', out)


class FakeGit:
    """A git that answers from a table: (code, stdout, stderr) per first matching words, (0, '', '') otherwise. Moves
    nothing itself; every call is kept."""

    def __init__(self, answers=None):
        """answers: [(words that must all be in the call, (code, stdout, stderr))]."""
        self.answers, self.calls = answers or [], []

    def __call__(self, args, cwd=None):
        """One call."""
        self.calls.append(args)
        for words, answer in self.answers:
            if all(word in args for word in words):
                return answer
        return 0, '', ''


class FakeGitTest(Base):
    """The paths a real git rarely takes, with a fake git and folders made by hand."""

    def clone(self, rel, config_lines=''):
        """A clone made by hand: a .git folder with a config file."""
        os.makedirs(self.path(f'{rel}/.git/hooks'))
        self.write(f'{rel}/.git/config', '[core]\n' + config_lines)
        return self.path(rel)

    def worktree(self, rel, main_gitdir, name, commondir='../..'):
        """A worktree made by hand: its .git file and the entry of its main repository."""
        admin = os.path.join(main_gitdir, 'worktrees', name)
        os.makedirs(admin)
        Path(admin, 'commondir').write_text(commondir + '\n')
        Path(admin, 'gitdir').write_text(self.path(rel) + '/.git\n')
        self.write(f'{rel}/.git', f'gitdir: {admin}\n')
        return self.path(rel)

    def test_map_with_no_repository(self):
        """The map on plain folders, no git needed: work/merges and work in either order, a nested path inside a
        nested one, request.md named and never taken by a wildcard, two wildcards on one file (the first wins), the
        dry run of the same."""
        for rel in ('work/merges/billing-api/.lock', 'work/merges/.fixes/w', 'work/w/x.txt', 'work/w/deep/y.txt',
                    'request.md', 'notes.md', 'handoff.md'):  # fmt: skip
            self.write(f'tmp/{rel}')
        args = ['--path', 'work=clones', '--path', 'work/w/deep=deep', '--path', 'work/merges=merges',
                '--path', '*.md=notes', '--path', 'request.md', '--path', 'n*.md=other']  # fmt: skip
        code, out = self.move('--dry-run', *args, runner=FakeGit())
        self.assertEqual(code, 0, out)
        self.assertIn('would move: tmp/work/merges/billing-api -> .work/merges/billing-api', out)
        self.assertIn('would move: tmp/work/w/deep/y.txt -> .work/deep/y.txt', out)
        self.assertNotIn('clones/merges', out)
        code, out = self.move(*args, runner=FakeGit())
        self.assertEqual(code, 0, out)
        for rel in ('merges/billing-api/.lock', 'merges/.fixes/w', 'clones/w/x.txt', 'deep/y.txt', 'request.md',
                    'notes/notes.md', 'notes/handoff.md'):  # fmt: skip
            self.assertTrue(os.path.isfile(self.path(f'.work/{rel}')), rel)
        for rel in ('clones/merges', 'clones/w/deep/y.txt', 'notes/request.md', 'other'):
            self.assertFalse(os.path.lexists(self.path(f'.work/{rel}')), rel)
        self.assertEqual(self.move(*args, runner=FakeGit()), (0, ''))

    def test_usage(self):
        """Usage errors exit 2; --help exits 0; no argument prints the help and exits 2."""
        for args in (['--path', '/abs'], ['--path', '../x'], ['--path', 'a//b'], ['--path', 'a/*.md'], ['--bad']):
            self.assertEqual(self.move(*args)[0], 2, args)
        for given in ('work=', '=clones', 'work=/abs', 'work=../x', 'work=a//b', '*.md=*.txt', 'work=a*', 'a/*=x'):
            self.assertEqual(self.move('--path', given)[0], 2, given)
        self.assertEqual(self.move('--path', 'work=clones', '--path', 'work=other')[0], 2)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(wf.main(['--help']), 0)
        self.assertIn('Usage:', out.getvalue())
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(wf.main([]), 2)
            self.assertEqual(wf.main(['move', '--root', self.path('missing')]), 2)
            self.assertEqual(wf.main(['other']), 2)

    def test_nothing_to_move(self):
        """No tmp/ at all, or none of the paths: nothing printed, exit 0, no .work/ made."""
        shutil.rmtree(self.path('tmp'))
        self.assertEqual(self.move(runner=FakeGit()), (0, ''))
        self.assertFalse(os.path.exists(self.path('.work')))

    def test_link_and_target_that_is_a_file(self):
        """A tmp/<path> that is a link to a folder is not followed; a .work/<path> that is a file refuses the
        folder."""
        os.makedirs(self.path('elsewhere/w'))
        os.symlink(self.path('elsewhere'), self.path('tmp/work'))
        self.write('tmp/worktrees/a/f.txt')
        self.write('.work/worktrees', 'a file\n')
        code, out = self.move(runner=FakeGit())
        self.assertEqual(code, 1)
        self.assertIn('attention: tmp/work is a link to a folder: not followed, not moved', out)
        self.assertIn('refused: tmp/worktrees: .work/worktrees exists', out)
        code, out = self.move('--dry-run', runner=FakeGit())
        self.assertIn('would refuse: tmp/worktrees: .work/worktrees exists', out)
        self.assertIn('attention: tmp/work is a link', out)

    def test_config_values_rewritten_and_failures(self):
        """Each absolute value inside a moved path is rewritten; a read or write that fails is an attention line;
        a hooks folder that is gone too."""
        clone = self.clone(f'tmp/work/{WORK}/api', f'\thooksPath = {self.path(f"tmp/work/{WORK}/api/.git/hooks")}\n')
        hooks = os.path.join(self.path(f'.work/clones/{WORK}/api'), '.git', 'hooks')
        listing = (
            f'core.hookspath\n{clone}/.git/hooks\0remote.origin.url\nhttps://example.com/x.git\0core.bare\nfalse\0'
        )
        fake = FakeGit([
            (['--list'], (0, listing, '')),
            (['--replace-all'], (1, '', 'no')),
            (['core.hooksPath'], (0, '/gone/hooks\n', '')),
            (['status'], (128, '', 'fatal')),
            (['symbolic-ref'], (1, '', '')),
        ])  # fmt: skip
        code, out = self.move('--path', 'work=clones', runner=fake)
        self.assertEqual(code, 1, out)
        self.assertIn(
            f'attention: .work/clones/{WORK}/api: core.hookspath still names tmp/work/{WORK}/api/.git/hooks', out
        )
        self.assertIn('git status fails', out)
        self.assertIn('its hooks folder /gone/hooks does not exist', out)
        self.assertNotIn('remote.origin.url', out)
        replaced = [c for c in fake.calls if '--replace-all' in c]
        self.assertEqual(replaced[0][-2:], [hooks, f'{clone}/.git/hooks'])
        fake = FakeGit([(['--list'], (1, '', ''))])
        self.write('tmp/work/other/b/.git/config', '[core]\n')
        self.assertIn(
            'attention: .work/clones/other/b: .work/clones/other/b/.git/config could not be read',
            self.move(runner=fake)[1],
        )

    def test_hooks_path_relative_and_ok(self):
        """A relative core.hooksPath is read from the clone's top folder; detached when HEAD names no branch."""
        self.clone('tmp/work/w/api')
        os.makedirs(self.path('tmp/work/w/api/hooks'))
        fake = FakeGit([(['core.hooksPath'], (0, 'hooks\n', '')), (['symbolic-ref'], (1, '', ''))])
        code, out = self.move('--path', 'work=clones', runner=fake)
        self.assertEqual(code, 0, out)
        self.assertIn('check: .work/clones/w/api: ok (clone, detached, hooks .work/clones/w/api/hooks)', out)

    def test_worktree_refused_by_git_and_repair_failure(self):
        """git worktree move refused, then the repair fails: renamed anyway, nothing lost, an attention line; a
        worktree its main repository does not list is named."""
        main = self.clone('projects/billing-api')
        self.worktree('tmp/worktrees/feat', os.path.join(main, '.git'), 'feat')
        fake = FakeGit([
            (['worktree', 'move'], (128, '', 'fatal: locked\n')),
            (['worktree', 'repair'], (1, '', '')),
            (['worktree', 'list'], (0, 'worktree /somewhere/else\n', '')),
        ])  # fmt: skip
        code, out = self.move('--path', 'worktrees', runner=fake)
        self.assertEqual(code, 1, out)
        self.assertIn('note: git worktree move tmp/worktrees/feat refused (fatal: locked)', out)
        self.assertIn('moved: tmp/worktrees/feat -> .work/worktrees/feat', out)
        self.assertIn('attention: git worktree repair in projects/billing-api failed (exit 1)', out)
        self.assertIn('git worktree list of projects/billing-api does not list it here', out)
        self.assertTrue(os.path.isfile(self.path('.work/worktrees/feat/.git')))

    def test_git_moves_a_worktree(self):
        """A worktree of a repository that stays moves by git worktree move, with its parent folder made first; a
        worktree of a bare repository is named by --git-dir."""
        main = self.clone('projects/billing-api')
        self.worktree('tmp/worktrees/feat', os.path.join(main, '.git'), 'feat')
        os.makedirs(self.path('bare.git/objects'))
        self.write('bare.git/HEAD', 'ref: refs/heads/main\n')
        self.write('bare.git/config', '[core]\n')
        self.worktree('tmp/worktrees/bare-wt', self.path('bare.git'), 'bare-wt', commondir='../..')

        def runner(args, cwd=None):
            """Moves the folder as git would."""
            if args[-4:-2] == ['worktree', 'move']:
                os.rename(args[-2], args[-1])
            return 0, '', ''

        calls = []
        code, out = self.move('--path', 'worktrees', runner=lambda a, cwd=None: calls.append(a) or runner(a))
        self.assertEqual(code, 1, out)  # the fake lists no worktree
        moves = [c for c in calls if 'move' in c]
        self.assertEqual(moves[0][:2], ['--git-dir', self.path('bare.git')])
        self.assertEqual(moves[1][:2], ['-C', main])
        self.assertTrue(os.path.isfile(self.path('.work/worktrees/feat/.git')))
        self.assertFalse(any('repair' in c for c in calls))

    def test_rename_failures(self):
        """A rename refused by the system (another file system) or a parent that cannot be made: left in place."""
        self.write('tmp/request.md')
        with mock.patch.object(wf.os, 'rename', side_effect=OSError(18, 'Invalid cross-device link')):
            code, out = self.move('--path', 'request.md', runner=FakeGit())
        self.assertEqual(code, 1)
        self.assertIn('attention: tmp/request.md not moved (Invalid cross-device link); left in place', out)
        self.write('tmp/work/w/f.txt')
        with mock.patch.object(wf.Mover, 'make_folder', return_value=False):
            code, out = self.move('--path', 'work=clones', runner=FakeGit())
        self.assertIn('attention: tmp/work: could not make .work/clones; left in place', out)
        self.assertIn('attention: tmp/work/w: could not make .work/clones', out)
        self.assertTrue(os.path.isfile(self.path('tmp/work/w/f.txt')))

    def test_git_file_and_alternates(self):
        """A .git file naming a moved git folder by an absolute path is pointed at the new place, alternates too;
        a relative one is left alone; an orphan worktree moves as files."""
        sep = self.path(f'tmp/work/{WORK}/sep.git')
        os.makedirs(sep)
        self.write(f'tmp/work/{WORK}/api/.git', f'gitdir: {sep}\n')
        self.write(f'tmp/work/{WORK}/rel/.git', 'gitdir: ../sep.git\n')
        self.write(f'tmp/work/{WORK}/orphan/.git', 'gitdir: /gone/.git/worktrees/orphan\n')
        self.clone(f'tmp/work/{WORK}/copy')
        self.write(
            f'tmp/work/{WORK}/copy/.git/objects/info/alternates',
            f'{self.path(f"tmp/work/{WORK}/sep.git")}/objects\n../x\n',
        )
        code, out = self.move('--path', 'work=clones', runner=FakeGit())
        self.assertEqual(code, 0, out)
        new = self.path(f'.work/clones/{WORK}')
        self.assertEqual(Path(new, 'api', '.git').read_text(), f'gitdir: {new}/sep.git\n')
        self.assertEqual(Path(new, 'rel', '.git').read_text(), 'gitdir: ../sep.git\n')
        self.assertEqual(Path(new, 'copy/.git/objects/info/alternates').read_text(), f'{new}/sep.git/objects\n../x\n')
        self.assertIn(f'fixed: .work/clones/{WORK}/api: .git -> .work/clones/{WORK}/sep.git', out)

    def test_write_failures_of_a_git_file_and_alternates(self):
        """A .git file or an alternates file that cannot be written is an attention line."""
        sep = self.path('tmp/work/w/sep.git')
        os.makedirs(sep)
        self.write('tmp/work/w/api/.git', f'gitdir: {sep}\n')
        self.clone('tmp/work/w/copy')
        self.write('tmp/work/w/copy/.git/objects/info/alternates', f'{sep}/objects\n')
        real_open = open

        def failing(name, mode='r', *args, **kwargs):
            """Refuses every write."""
            if 'w' in mode:
                raise OSError(13, 'denied')
            return real_open(name, mode, *args, **kwargs)

        with mock.patch('builtins.open', failing):
            code, out = self.move('--path', 'work=clones', runner=FakeGit())
        self.assertEqual(code, 1)
        self.assertIn('attention: .work/clones/w/api: its .git file still names tmp/work/w/sep.git', out)
        self.assertIn('attention: .work/clones/w/copy: objects/info/alternates still names a moved path', out)

    def test_plan_and_repairs_with_a_fake_git(self):
        """A clone with linked worktrees (one moved, one outside tmp/, one gone), a worktree of a project in a folder
        that holds a clone too, a bare repository, a loose note: the plan, then the moves, the repairs and the
        checks."""
        clone = self.clone(f'tmp/work/{WORK}/api', f'\thooksPath = {self.path(f"tmp/work/{WORK}/api/.git/hooks")}\n')
        self.worktree('tmp/worktrees/api-spike', os.path.join(clone, '.git'), 'spike')
        self.worktree('elsewhere/api-out', os.path.join(clone, '.git'), 'out')
        os.makedirs(os.path.join(clone, '.git', 'worktrees', 'gone'))
        Path(clone, '.git', 'worktrees', 'gone', 'gitdir').write_text('/gone/wt/.git\n')
        os.makedirs(os.path.join(clone, '.git', 'worktrees', 'empty'))
        project = self.clone('projects/billing-api')
        self.worktree('tmp/worktrees/group/feat', os.path.join(project, '.git'), 'feat')
        self.worktree('tmp/worktrees/group/inner/sub', os.path.join(clone, '.git'), 'sub')
        self.clone('tmp/worktrees/group/inner')
        os.makedirs(self.path('tmp/custom-repos/undone/item.git/objects'))
        self.write('tmp/custom-repos/undone/item.git/HEAD', 'ref: refs/heads/main\n')
        self.write('tmp/custom-repos/undone/item.git/config', '[core]\n\tbare = true\n')
        self.write('tmp/notes.md')
        self.write(f'tmp/work/{WORK}/api/.git/objects/info/alternates', '../relative\n')
        new = self.path(f'.work/clones/{WORK}/api')
        listing = f'core.hookspath\n{clone}/.git/hooks\0'
        fake = FakeGit([
            (['--list', f'{new}/.git/config'], (0, listing, '')),
            (['symbolic-ref'], (0, 'main\n', '')),
            (['worktree', 'list'], (0, ''.join(f'worktree {p}\n' for p in (
                self.path('.work/worktrees/api-spike'), self.path('elsewhere/api-out'),
                self.path('.work/worktrees/group/feat'), self.path('.work/worktrees/group/inner/sub'))), '')),
        ])  # fmt: skip
        args = ['--path', 'work=clones', '--path', 'worktrees', '--path', 'custom-repos/undone=undone-repos',
                '--path', '*.md']  # fmt: skip
        code, out = self.move('--dry-run', *args, runner=fake)
        self.assertEqual(code, 0, out)
        self.assertIn('would move: tmp/worktrees/group/feat -> .work/worktrees/group/feat (git worktree move)', out)
        self.assertIn('would move: tmp/worktrees/group/inner -> .work/worktrees/group/inner\n', out)
        self.assertIn('found: worktree tmp/worktrees/api-spike of tmp/work/2026-12-06-totals/api', out)
        self.assertIn('found: bare tmp/custom-repos/undone/item.git', out)
        self.assertEqual(fake.calls, [])
        code, out = self.move(*args, runner=fake)
        self.assertEqual(code, 0, out)
        self.assertIn(f'fixed: .work/clones/{WORK}/api: core.hookspath -> .work/clones/{WORK}/api/.git/hooks', out)
        repair = [c for c in fake.calls if 'repair' in c]
        expected = ['elsewhere/api-out', '.work/worktrees/api-spike', '.work/worktrees/group/inner/sub']
        self.assertEqual(repair[0], ['-C', new, 'worktree', 'repair', *map(self.path, expected)])
        self.assertNotIn('/gone/wt', out)
        self.assertEqual(len(repair), 1, repair)
        self.assertIn('check: elsewhere/api-out: ok (worktree, branch main)', out)
        self.assertIn('check: .work/undone-repos/item.git: ok (bare, branch main)', out)
        self.assertIn('moved: tmp/notes.md -> .work/notes.md', out)

    def test_edges_of_the_moves(self):
        """A target made between the plan and the move is refused; git worktree move with no parent folder; a
        repository that is the path given moves whole."""
        self.write('tmp/a')
        self.write('.work/a')
        mover = wf.Mover(self.root, [], runner=FakeGit(), out=io.StringIO())
        self.assertFalse(mover.rename(self.path('tmp/a'), self.path('.work/a')))
        mover.repos.append({'kind': 'worktree', 'path': self.path('tmp/a'), 'common': '/m/.git', 'main': '/m'})
        with mock.patch.object(wf.Mover, 'make_folder', return_value=False):
            self.assertFalse(mover.git_move(self.path('tmp/a'), self.path('.work/b/a')))
        self.clone('tmp/normalize')
        code, out = self.move('--path', 'normalize', runner=FakeGit())
        self.assertEqual(code, 0, out)
        self.assertIn('moved: tmp/normalize -> .work/normalize', out)

    def test_in_use_readers(self):
        """A playground's state that cannot be read, holds no live group or no target; a process group gone, of
        another user, or refused otherwise; a deploy checkout whose origin is not a repo of projects/."""
        self.write('tmp/playground/a/b/playground.json', 'not json')
        self.assertIsNone(wf.playground_running(self.path('tmp/playground/a/b')))
        self.write('tmp/playground/a/b/playground.json', json.dumps({'services': 'none'}))
        self.assertIsNone(wf.playground_running(self.path('tmp/playground/a/b')))
        self.write('tmp/playground/final/billing--api/playground.json', json.dumps({'services': [{'pid': 7}, 'x']}))
        self.write('tmp/playground/w/shop/playground.json', json.dumps({'target': '', 'services': [{'pid': 7}]}))
        with mock.patch.object(wf.os, 'killpg', return_value=None):
            self.assertEqual(wf.playground_running(self.path('tmp/playground/final/billing--api')), 'billing/api')
            self.assertEqual(wf.playground_running(self.path('tmp/playground/w/shop')), 'w/shop')
        for error, runs in ((ProcessLookupError(), False), (PermissionError(), True), (OSError(), False)):
            with mock.patch.object(wf.os, 'killpg', side_effect=error):
                self.assertIs(wf.group_runs(7), runs)
        self.clone('tmp/deploy/x-main')
        self.write('tmp/deploy/x-main.binds.compose.yaml', 'services: {}\n')
        self.write('tmp/deploy/stray.binds.compose.yaml', 'services: {}\n')
        fake = FakeGit([(['remote.origin.url'], (0, '/elsewhere/x\n', ''))])
        code, out = self.move('--path', 'deploy', runner=fake)
        self.assertEqual(code, 0, out)
        self.assertIn('redeploy it with /docker-deploy (bash scripts/aiwp-cmds.sh deploy <repo> main)', out)
        self.assertEqual(out.count('attention:'), 1, out)

    def test_helpers(self):
        """The small readers: a .git file with no gitdir line, an entry with no commondir, a git that cannot run."""
        self.write('x/.git', 'not a gitdir\n')
        self.assertIsNone(wf.gitdir_of_file(self.path('x/.git')))
        self.assertIsNone(wf.read_line(self.path('missing')))
        self.assertEqual(wf.worktree_main(self.path('x')), (None, None))
        with mock.patch.object(wf.subprocess, 'run', side_effect=OSError('no git')):
            self.assertEqual(wf.run_git(['status']), (127, '', 'no git'))
        mover = wf.Mover(self.root, [])
        self.assertEqual(mover.shown('/elsewhere/x'), '/elsewhere/x')
        self.assertFalse(mover.make_folder(os.path.join(self.root, 'x', '.git', 'sub')))


if __name__ == '__main__':
    unittest.main()
