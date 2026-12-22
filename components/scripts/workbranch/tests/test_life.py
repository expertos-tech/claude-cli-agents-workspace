"""Tests of workbranch.life: open (new and resumed), status, close, remove_folder, the remote deletions and the start
over, on throwaway repositories with a bare origin. Invented data only (billing-api)."""

import os
import shutil
import sys
from unittest import mock

import helpers
from helpers import git
from workbranch import common, life, record

BRANCH = 'feat/invoice-total'
ENTRY = '''"""The hook entry of the tests: calls the handlers of workbranch.hooks with the locks given."""
import sys

lib, git_flow, remote, locks, log = sys.argv[1:6]
hook, path, *rest = sys.argv[6:]
sys.path.insert(0, lib)
from workbranch import common, hooks  # noqa: E402

try:
    if hook == 'pre-commit':
        hooks.pre_commit(path, git_flow, locks == '1')
    elif hook == 'pre-push':
        hooks.pre_push(path, rest[0], sys.stdin.read().splitlines(), git_flow, locks == '1')
    else:
        # The argv hooks.install was given: this interpreter and what stands before the hook's name.
        command = [sys.executable, '-I', '-B', *sys.argv[:6]]
        said = hooks.post(path, remote, git_flow, rest[0] if hook == 'post-rewrite' and rest else None, command)
        with open(log, 'a', encoding='utf-8') as handle:
            handle.write(f'{hook}: {said}\\n')
except common.Refused as error:
    print(f'refused: {error}', file=sys.stderr)
    sys.exit(1)
'''


class WorkCase(helpers.RepoCase):
    """Fixtures of the work branch tests: a fake secret scanner, the hook entry, and a work branch path opened by
    life.open with the locks given. No test of its own."""

    def scanner(self, code):
        """A fake secret scan in the temp folder that prints its range and exits code; returns its argv."""
        script = os.path.join(self.base, f'scan-{code}.sh')
        with open(script, 'w', encoding='utf-8') as handle:
            handle.write(f'#!/usr/bin/env bash\necho "scanned $2" >>"$(dirname "$0")/scans.log"\nexit {code}\n')
        os.chmod(script, 0o755)
        return [script]

    def hook_command(self, locks, remote='origin'):
        """The argv the hooks exec: the test entry, given the copied package, the git flow and the locks."""
        entry = os.path.join(self.base, 'hook-entry.py')
        with open(entry, 'w', encoding='utf-8') as handle:
            handle.write(ENTRY)
        self.log = os.path.join(self.base, 'hooks.log')
        return [sys.executable, '-I', '-B', entry, helpers.LIB, helpers.GIT_FLOW, remote, '1' if locks else '0',
                self.log]  # fmt: skip

    def scans(self):
        """The lines the fake scanner wrote."""
        file = os.path.join(self.base, 'scans.log')
        if not os.path.exists(file):
            return []
        with open(file, encoding='utf-8') as handle:
            return handle.read().splitlines()

    def open_work(self, branch=BRANCH, locks=True, scan=0, name='work', **options):
        """Opens branch in <base>/<name>/billing-api from a fresh source (self.source, self.origin); returns the
        path and the result of life.open."""
        if not hasattr(self, 'source'):
            self.source, self.origin = self.repo()
        path = os.path.join(self.base, name, 'billing-api')
        options.setdefault('scanner', self.scanner(scan))
        options.setdefault('remote', 'origin')
        result = life.open(self.source, self.origin, branch, path, kind='project', git_flow=helpers.GIT_FLOW,
                           hook_command=self.hook_command(locks), **options)  # fmt: skip
        return path, result

    def on_remote(self, branch=BRANCH):
        """The sha the bare origin holds for the branch, or '' when none."""
        return git(self.origin, 'rev-parse', '-q', '--verify', f'refs/heads/{branch}', check=False)


class OpenTest(WorkCase):
    """open: the clone, its record, its hooks, the first push; the refusals and the cleanup."""

    def test_open_a_new_work_branch(self):
        """A clone of developer's tip on the branch alone, recorded, hooked and pushed."""
        path, result = self.open_work(session='s-1')
        self.assertEqual(result['branch'], BRANCH)
        self.assertEqual(result['base'], 'developer')
        self.assertEqual(result['from'], 'tip')
        self.assertFalse(result['resumed'])
        self.assertTrue(result['pushed'], result['lines'])
        self.assertIn(f'pushed: {BRANCH}', result['lines'])
        self.assertEqual(git(path, 'for-each-ref', '--format=%(refname:short)', 'refs/heads'), BRANCH)
        self.assertEqual(git(path, 'remote', 'get-url', 'origin'), self.origin)
        rec = record.read(path)
        self.assertEqual((rec['base'], rec['session'], rec['kind']), ('developer', 's-1', 'project'))
        self.assertEqual(rec['leave'], ['env-files', 'secrets'])
        self.assertEqual(rec['pushed'], git(path, 'rev-parse', 'HEAD'))
        self.assertEqual(self.on_remote(), rec['pushed'])
        self.assertEqual(rec['start'], git(self.origin, 'rev-parse', 'developer'))
        gitdir = git(path, 'rev-parse', '--absolute-git-dir')
        self.assertEqual(git(path, 'config', '--local', 'core.hooksPath'), os.path.join(gitdir, 'hooks'))
        self.assertTrue(os.access(os.path.join(gitdir, 'hooks', 'pre-push'), os.X_OK))
        self.assertEqual(git(path, 'rev-parse', '--abbrev-ref', '@{upstream}'), f'origin/{BRANCH}')

    def test_the_tracking_refs_and_tags_are_the_remote_ones(self):
        """A tag and a branch only the source has do not reach the clone."""
        self.source, self.origin = self.repo()
        git(self.source, 'tag', 'v0.0.1-local')
        git(self.source, 'update-ref', 'refs/remotes/origin/feat/stale', 'HEAD')
        path, _ = self.open_work()
        self.assertEqual(git(path, 'tag', '--list'), '')
        self.assertEqual(git(path, 'rev-parse', '-q', '--verify', 'refs/remotes/origin/feat/stale', check=False), '')

    def guarded(self, refused='--stdin'):
        """The environment of a session whose git is a guard first on the PATH: a stand-in that refuses an update-ref
        holding the word given, as the guard refuses --stdin, and runs the git after it for anything else."""
        folder = os.path.join(self.base, 'guard')
        os.makedirs(folder, exist_ok=True)
        after = shutil.which('git')
        with open(os.path.join(folder, 'git'), 'w', encoding='utf-8') as handle:
            handle.write(
                '#!/usr/bin/env bash\n'
                f'case " $* " in *" update-ref "*" {refused} "*)\n'
                '  echo "git: refused: git update-ref names a ref this check cannot read" >&2; exit 1 ;;\n'
                f'esac\nexec "{after}" "$@"\n'
            )
        os.chmod(os.path.join(folder, 'git'), 0o755)
        return mock.patch.dict(os.environ, {'PATH': f'{folder}{os.pathsep}{os.environ["PATH"]}'})

    def refs_of_the_remote(self, path):
        """Asserts that the tags and the tracking refs of path are those of origin, sha by sha, but its HEAD."""
        form = '--format=%(refname:strip=2) %(objectname)'
        self.assertEqual(git(path, 'for-each-ref', form, 'refs/tags'), git(self.origin, 'for-each-ref', form,
                                                                           'refs/tags'))  # fmt: skip
        tracking = git(path, 'for-each-ref', '--format=%(refname:strip=3) %(objectname)', 'refs/remotes/origin')
        self.assertEqual([line for line in tracking.splitlines() if not line.startswith('HEAD ')],
                         git(self.origin, 'for-each-ref', form, 'refs/heads').splitlines())  # fmt: skip

    def source_ahead(self):
        """A source whose refs are not the remote's: a tag and a tracking ref of its own, a branch, a tracking ref and
        the tag v1.0.0 on other commits than the remote's."""
        self.source, self.origin = self.repo()
        git(self.source, 'tag', 'v1.0.0')
        git(self.source, 'tag', 'v0.0.1-local')
        self.commit(self.source, 'local.txt', 'local work\n')
        git(self.source, 'push', '-q', 'origin', 'HEAD:refs/heads/feat/other', 'HEAD:refs/tags/v1.0.0')
        git(self.source, 'update-ref', 'refs/remotes/origin/feat/stale', 'HEAD')
        git(self.source, 'update-ref', 'refs/remotes/origin/qa', 'HEAD')
        git(self.source, 'branch', 'feat/mine')

    def test_open_with_a_git_that_refuses_refs_on_stdin(self):
        """A git guard that refuses update-ref --stdin: a feat, a fix and a chore branch and a release path open, the
        tags and tracking refs of each the remote's, none of the source's."""
        self.source_ahead()
        with self.guarded():
            for branch in (BRANCH, 'fix/invoice-total', 'chore/invoice-total'):
                path, result = self.open_work(branch=branch, name=branch.replace('/', '-'))
                self.assertTrue(result['pushed'], result['lines'])
                self.refs_of_the_remote(path)
            path = os.path.join(self.base, 'release', 'billing-api')
            life.open_release(self.source, self.origin, git(self.origin, 'rev-parse', 'developer'), path, target='qa',
                              hook_command=self.hook_command(True), remote='origin')  # fmt: skip
        self.refs_of_the_remote(path)
        self.assertEqual(git(path, 'for-each-ref', 'refs/heads'), '')

    def test_open_with_the_remote_away_keeps_no_ref_of_the_source(self):
        """local_start, the remote away, the same guard: no tag and no tracking ref in the path."""
        self.source_ahead()
        os.rename(self.origin, self.origin + '.away')
        with self.guarded():
            path, _ = self.open_work(local_start=True)
        self.assertEqual(git(path, 'for-each-ref', 'refs/tags', 'refs/remotes'), '')

    def test_a_later_fetch_follows_the_tags(self):
        """Nothing of the clone with no tags stays in the configuration: a plain fetch brings a new tag."""
        path, _ = self.open_work()
        kept = git(path, 'config', '--local', '--name-only', '--get-regexp', r'^remote\.').splitlines()
        self.assertEqual(sorted(kept), ['remote.origin.fetch', 'remote.origin.url'])
        self.commit(self.source, 'tax.txt', 'tax\n')
        git(self.source, 'tag', 'v1.1.0')
        git(self.source, 'push', '-q', 'origin', 'developer', 'v1.1.0')
        git(path, 'fetch', '-q', 'origin')
        self.assertEqual(git(path, 'tag', '--list'), 'v1.1.0')

    def test_a_git_that_refuses_names_the_command(self):
        """A git that refuses every deletion of a ref: open is refused with the command, nothing left behind."""
        self.source, self.origin = self.repo()
        with self.guarded('-d'), self.assertRaises(common.Refused) as caught:
            self.open_work()
        self.assertIn('git update-ref --no-deref -d refs/remotes/origin/HEAD: git: refused: ', str(caught.exception))
        self.assertIn('nothing was created', str(caught.exception))
        self.assertFalse(os.path.exists(os.path.join(self.base, 'work')))

    def test_the_tags_of_the_source_cost_no_command(self):
        """The git commands open starts are as many for a source with 300 tags as for one with none."""
        self.source, self.origin = self.repo()
        counts = []
        for name in ('none', 'many'):
            with mock.patch.object(common, 'git', wraps=common.git) as calls:
                path, _ = self.open_work(branch=f'feat/{name}', name=name)
            counts.append(calls.call_count)
            self.assertEqual(git(path, 'tag', '--list'), git(self.origin, 'tag', '--list'))
            for number in range(300 if name == 'none' else 0):
                git(self.source, 'tag', f'v0.{number}.0')
            git(self.source, 'push', '-q', 'origin', '--tags')
        self.assertEqual(counts[0], counts[1])

    def test_the_flow_refuses_a_name(self):
        """A permanent branch and a name of no type are refused before anything is created."""
        for branch in ('developer', 'Feature/x'):
            with self.assertRaises(common.Refused):
                self.open_work(branch=branch)
            self.assertFalse(os.path.exists(os.path.join(self.base, 'work')))

    def test_the_type_of_a_name_with_no_slash(self):
        """A list of types refuses a name with no "/", of no type; no list refuses nothing."""
        self.assertEqual(life.type_refused('feat', ['feat']),
                         'feat is of the type none, not one of the types accepted here: feat')  # fmt: skip
        self.assertIsNone(life.type_refused('feat', None))
        self.assertIsNone(life.type_refused(BRANCH, ['feat']))

    def test_the_types_accepted_on_top_of_the_flow(self):
        """A list of types refuses a type the flow accepts but the list does not, before anything is created; a type
        of the list opens; no list keeps the flow's answer alone."""
        with self.assertRaises(common.Refused) as caught:
            self.open_work(branch='docs/invoice-guide', types=['feat', 'fix'])
        self.assertIn('docs/invoice-guide is of the type docs, not one of the types accepted here: feat, fix',
                      str(caught.exception))  # fmt: skip
        self.assertFalse(os.path.exists(os.path.join(self.base, 'work')))
        self.assertEqual(self.open_work(types=['feat', 'fix'])[1]['branch'], BRANCH)
        self.assertEqual(self.open_work(branch='docs/invoice-guide', name='free')[1]['branch'], 'docs/invoice-guide')

    def test_a_tag_of_that_name_is_refused(self):
        """A tag named as the branch, in the source or on the remote; the path is removed."""
        self.source, self.origin = self.repo()
        git(self.source, 'tag', BRANCH)
        with self.assertRaises(common.Refused) as caught:
            self.open_work()
        self.assertIn('is the name of a tag', str(caught.exception))
        git(self.source, 'tag', '-d', BRANCH)
        git(self.source, 'push', '-q', 'origin', f'HEAD:refs/tags/{BRANCH}')
        with self.assertRaises(common.Refused) as caught:
            self.open_work()
        self.assertIn('nothing was created', str(caught.exception))
        self.assertFalse(os.path.exists(os.path.join(self.base, 'work')))

    def test_a_branch_on_the_remote_needs_resume(self):
        """Refused and cleaned without resume; with it, the path goes on from the remote's commit."""
        first, _ = self.open_work(name='first')
        sha = self.commit(first, 'invoice.txt', 'total\n')
        self.assertEqual(self.on_remote(), sha)
        with self.assertRaises(common.Refused) as caught:
            self.open_work(name='second')
        self.assertIn('is on origin already', str(caught.exception))
        self.assertFalse(os.path.exists(os.path.join(self.base, 'second')))
        path, result = self.open_work(name='second', resume=True)
        self.assertTrue(result['resumed'])
        self.assertEqual(git(path, 'rev-parse', 'HEAD'), sha)
        self.assertEqual(record.read(path)['pushed'], sha)
        self.assertEqual(record.read(path)['start'], git(self.origin, 'rev-parse', 'developer'))

    def test_resume_of_a_branch_not_on_the_remote_starts_from_the_base(self):
        """An attention line, then a new branch."""
        _, result = self.open_work(resume=True)
        self.assertFalse(result['resumed'])
        self.assertTrue(any(line.startswith('attention:') for line in result['lines']))

    def test_an_existing_path_is_refused_and_kept(self):
        """open never writes into a path that exists."""
        path = os.path.join(self.base, 'work', 'billing-api')
        os.makedirs(path)
        with self.assertRaises(common.Refused):
            self.open_work()
        self.assertTrue(os.path.isdir(path))

    def test_an_unreadable_remote_removes_what_open_made(self):
        """A URL with no repository: the fetch fails, nothing stays."""
        self.source, self.origin = self.repo()
        self.origin = os.path.join(self.base, 'nowhere.git')
        with self.assertRaises(common.Refused) as caught:
            self.open_work()
        self.assertIn('could not fetch', str(caught.exception))
        self.assertFalse(os.path.exists(os.path.join(self.base, 'work')))

    def test_local_start_starts_from_the_local_base_when_the_remote_is_away(self):
        """local_start: the remote cannot be fetched, so the branch starts from developer of the source (a local
        commit nobody pushed included) with an attention line; the remote URL stays, the first push fails as an
        attention line."""
        self.source, self.origin = self.repo()
        local = self.commit(self.source, 'local.txt', 'local work\n')
        os.rename(self.origin, self.origin + '.away')
        path, result = self.open_work(local_start=True)
        self.assertEqual(git(path, 'rev-parse', 'HEAD'), local)
        self.assertEqual((result['base'], record.read(path)['base']), ('developer', 'developer'))
        self.assertIn('attention: could not fetch developer from origin; the branch starts from the local developer',
                      result['lines'])  # fmt: skip
        self.assertFalse(result['pushed'])
        self.assertTrue(result['lines'][-1].startswith('attention: the first push'), result['lines'])
        self.assertEqual(git(path, 'remote', 'get-url', 'origin'), self.origin)

    def version_flow(self):
        """A git flow that answers as the flow given to the tests, but gives the start of a fix/ branch as a version
        ("tag" for "tip"); returns its path."""
        flow = os.path.join(self.base, 'version_flow.py')
        with open(flow, 'w', encoding='utf-8') as handle:
            handle.write(
                'import subprocess, sys\n'
                f'done = subprocess.run([sys.executable, "-I", "-B", {helpers.GIT_FLOW!r}, *sys.argv[1:]], '
                'capture_output=True, text=True, stdin=subprocess.DEVNULL, check=False)\n'
                'said = done.stdout\n'
                'if sys.argv[1:2] == ["start"] and sys.argv[-1].startswith("fix/"):\n'
                '    said = said.replace(" tip", " tag")\n'
                'sys.stdout.write(said)\nsys.stderr.write(done.stderr)\nsys.exit(done.returncode)\n'
            )
        return flow

    def open_with(self, git_flow, branch, name, **options):
        """Opens branch in <base>/<name>/billing-api from self.source with the git flow given; returns (path,
        result)."""
        path = os.path.join(self.base, name, 'billing-api')
        result = life.open(self.source, self.origin, branch, path, kind='project', git_flow=git_flow, remote='origin',
                           hook_command=self.hook_command(True), scanner=self.scanner(0), **options)  # fmt: skip
        return path, result

    def test_local_start_never_starts_a_version_from_the_local_base(self):
        """The remote cannot be fetched and local_start is given: a fix/ branch, whose start the flow gives as a
        version, is refused and nothing is created; a feat/ branch still starts from the local base. With the remote
        reachable, the fix/ branch opens from the start the flow gives."""
        self.source, self.origin = self.repo()
        flow = self.version_flow()
        os.rename(self.origin, self.origin + '.away')
        with self.assertRaises(common.Refused) as caught:
            self.open_with(flow, 'fix/invoice-total', 'fix', local_start=True)
        self.assertEqual(str(caught.exception), 'could not fetch developer from origin: a fix/ branch starts from the '
                         'last version of developer of the remote; nothing was created')  # fmt: skip
        self.assertFalse(os.path.exists(os.path.join(self.base, 'fix')))
        _, result = self.open_with(flow, BRANCH, 'feat', local_start=True)
        self.assertEqual(result['from'], 'tip')
        os.rename(self.origin + '.away', self.origin)
        path, result = self.open_with(flow, 'fix/invoice-total', 'online', local_start=True)
        self.assertEqual(result['from'], 'tag')
        self.assertTrue(result['pushed'], result['lines'])
        self.assertEqual(git(path, 'rev-parse', 'HEAD'), git(self.origin, 'rev-parse', 'developer'))

    def test_a_failed_first_push_is_an_attention_line(self):
        """The remote refuses the push: the path stays, the branch is not on the remote."""
        self.source, self.origin = self.repo()
        os.makedirs(os.path.join(self.origin, 'hooks'), exist_ok=True)
        hook = os.path.join(self.origin, 'hooks', 'pre-receive')
        with open(hook, 'w', encoding='utf-8') as handle:
            handle.write('#!/usr/bin/env bash\necho "closed for the test" >&2\nexit 1\n')
        os.chmod(hook, 0o755)
        path, result = self.open_work()
        self.assertFalse(result['pushed'])
        self.assertTrue(result['lines'][-1].startswith('attention: the first push'), result['lines'])
        self.assertTrue(os.path.isdir(path))
        self.assertEqual(self.on_remote(), '')

    def test_env_files_and_the_index_driver(self):
        """The env files of a folder are copied (not those of a nested repository); the merge driver is set."""
        env = os.path.join(self.base, 'env-source')
        os.makedirs(os.path.join(env, 'api'))
        os.makedirs(os.path.join(env, 'nested', '.git'))
        for rel in ('.env', 'api/local.settings.json', 'nested/.env', 'api/notes.txt'):
            with open(os.path.join(env, rel), 'w', encoding='utf-8') as handle:
                handle.write('KEY=example\n')
        path, result = self.open_work(env_files_from=env, index_driver=(helpers.INDEX_DRIVER_LIB, helpers.INDEX_PY))
        self.assertEqual(sorted(line for line in result['lines'] if line.startswith('copied:')),
                         ['copied: .env', 'copied: api/local.settings.json'])  # fmt: skip
        self.assertFalse(os.path.exists(os.path.join(path, 'nested', '.env')))
        self.assertIn('merge-driver', git(path, 'config', '--local', f'merge.{helpers.INDEX_DRIVER_NAME}.driver'))


class StatusCloseTest(WorkCase):
    """status, close, remove_folder, delete_remote_branch and start_over."""

    def test_status(self):
        """Ahead, not pushed, uncommitted, in the base."""
        path, _ = self.open_work()
        got = life.status(path, 'origin')
        self.assertEqual((got['branch'], got['base'], got['ahead'], got['not_pushed']), (BRANCH, 'developer', 0, 0))
        self.assertTrue(got['in_base'])
        self.assertTrue(got['fetched'])
        git(path, 'config', '--local', 'core.hooksPath', '/dev/null')
        self.commit(path, 'invoice.txt', 'total\n')
        with open(os.path.join(path, 'draft.txt'), 'w', encoding='utf-8') as handle:
            handle.write('draft\n')
        got = life.status(path, 'origin')
        self.assertEqual((got['ahead'], got['not_pushed'], got['uncommitted'], got['in_base']), (1, 1, 1, False))

    def test_close_lists_what_would_be_lost(self):
        """Uncommitted files, a stash, commits not on the remote, a branch not in its base."""
        path, _ = self.open_work()
        git(path, 'config', '--local', 'core.hooksPath', '/dev/null')
        self.commit(path, 'invoice.txt', 'total\n')
        with open(os.path.join(path, 'invoice.txt'), 'w', encoding='utf-8') as handle:
            handle.write('stashed\n')
        git(path, 'stash', '-q')
        with open(os.path.join(path, 'draft.txt'), 'w', encoding='utf-8') as handle:
            handle.write('draft\n')
        got = life.close(path, 'origin')
        self.assertEqual(got['lose'], ['files changed and not committed', 'a stash', 'commits not on the remote',
                                       f'{BRANCH} is not in origin/developer'])  # fmt: skip
        self.assertEqual(got['delete'], [])

    def test_close_of_a_merged_branch_deletes_it_on_the_remote(self):
        """In the base and on the remote: nothing lost, its branch to delete; the deletion is a plain push."""
        path, _ = self.open_work()
        sha = self.commit(path, 'invoice.txt', 'total\n')
        git(self.origin, 'update-ref', 'refs/heads/developer', sha)
        got = life.close(path, 'origin')
        self.assertEqual(got, {'lose': [], 'delete': [(self.origin, BRANCH)], 'sha': sha})
        self.assertTrue(life.remove_folder(os.path.dirname(path)))
        deleted, line = life.delete_remote_branch(self.source, self.origin, BRANCH, helpers.GIT_FLOW)
        self.assertTrue(deleted, line)
        self.assertEqual(self.on_remote(), '')

    def test_a_deletion_left_by_a_close_holds_the_lease_of_the_tip_judged_merged(self):
        """A close run again deletes the branch only while the remote still holds the tip judged merged."""
        path, _ = self.open_work()
        sha = self.commit(path, 'invoice.txt', 'total\n')
        git(self.origin, 'update-ref', 'refs/heads/developer', sha)
        folder = os.path.dirname(path)
        self.assertTrue(life.remember_deletions(folder, [(self.origin, BRANCH, sha)]))
        self.assertEqual(life.pending_deletions(folder), [(self.origin, BRANCH, sha)])
        moved = self.commit(path, 'invoice.txt', 'total and tax\n')
        deleted, line = life.delete_remote_branch(self.source, self.origin, BRANCH, helpers.GIT_FLOW, sha=sha)
        self.assertFalse(deleted, line)
        self.assertEqual(line, f'attention: {BRANCH} moved on the remote since it was judged merged: it stays')
        self.assertEqual(git(self.origin, 'rev-parse', f'refs/heads/{BRANCH}'), moved)
        deleted, line = life.delete_remote_branch(self.source, self.origin, BRANCH, helpers.GIT_FLOW, sha=moved)
        self.assertTrue(deleted, line)
        self.assertEqual(self.on_remote(), '')
        self.assertEqual(life.delete_remote_branch(self.source, self.origin, BRANCH, helpers.GIT_FLOW, sha=moved),
                         (True, f'not on the remote: {BRANCH}'))  # fmt: skip
        life.forget_deletions(folder)
        self.assertEqual(life.pending_deletions(folder), [])

    def test_a_deletion_refused_on_the_tip_judged_merged_says_git_error(self):
        """The remote still holds the tip judged merged, but refuses the deletion (a hook protecting the ref): not
        said as moved; git's error is in the line, the branch stays, and once the remote takes it the close deletes
        it."""
        path, _ = self.open_work()
        sha = self.commit(path, 'invoice.txt', 'total\n')
        os.makedirs(os.path.join(self.origin, 'hooks'), exist_ok=True)
        hook = os.path.join(self.origin, 'hooks', 'pre-receive')
        with open(hook, 'w', encoding='utf-8') as handle:
            handle.write('#!/bin/sh\necho "acme: the branch is protected" >&2\nexit 1\n')
        os.chmod(hook, 0o755)
        deleted, line = life.delete_remote_branch(self.source, self.origin, BRANCH, helpers.GIT_FLOW, sha=sha)
        self.assertFalse(deleted, line)
        self.assertNotIn('moved on the remote', line)
        self.assertTrue(line.startswith(f'attention: {BRANCH} could not be deleted on the remote: it stays; run the '
                                        'close again:\n'), line)  # fmt: skip
        self.assertIn('acme: the branch is protected', line)
        self.assertEqual(self.on_remote(), sha)
        os.remove(hook)
        self.assertEqual(life.delete_remote_branch(self.source, self.origin, BRANCH, helpers.GIT_FLOW, sha=sha),
                         (True, f'deleted on the remote: {BRANCH} (it is merged)'))  # fmt: skip
        self.assertEqual(self.on_remote(), '')

    def test_the_source_of_a_deletion_is_kept_with_it(self):
        """remember_deletions keeps the source of each URL; a later call that knows none keeps the one kept before; a
        deletion with no source known has none."""
        folder = os.path.join(self.base, 'work')
        one, two = ('acme.git', BRANCH, 'a' * 40), ('globex.git', BRANCH, 'b' * 40)
        self.assertEqual(life.pending_sources(folder), {})
        self.assertTrue(life.remember_deletions(folder, [one], {'acme.git': '/srv/acme'}))
        self.assertTrue(life.remember_deletions(folder, [two], {'globex.git': None}))
        self.assertEqual(life.pending_deletions(folder), [one, two])
        self.assertEqual(life.pending_sources(folder), {'acme.git': '/srv/acme'})

    def test_delete_tracking_ref(self):
        """The ref goes; absent, nothing to do; a source whose remote is another URL, or has none, keeps its own."""
        self.open_work()
        tracking = f'refs/remotes/origin/{BRANCH}'
        git(self.source, 'fetch', '-q', 'origin')
        sha = git(self.source, 'rev-parse', tracking)
        elsewhere = os.path.join(self.base, 'elsewhere.git')
        self.assertIsNone(life.delete_tracking_ref(self.source, elsewhere, 'origin', BRANCH))
        self.assertIsNone(life.delete_tracking_ref(self.source, self.origin, 'upstream', BRANCH))
        self.assertEqual(git(self.source, 'rev-parse', tracking), sha)
        for _ in range(2):
            self.assertIsNone(life.delete_tracking_ref(self.source, self.origin, 'origin', BRANCH))
            self.assertEqual(git(self.source, 'rev-parse', '-q', '--verify', tracking, check=False), '')

    def test_a_tracking_ref_that_cannot_be_deleted_says_git_error(self):
        """The ref locked by another git: git's message, the ref stays."""
        self.open_work()
        tracking = f'refs/remotes/origin/{BRANCH}'
        git(self.source, 'fetch', '-q', 'origin')
        with open(os.path.join(self.source, '.git', *tracking.split('/')) + '.lock', 'w', encoding='utf-8'):
            pass
        self.assertIn('lock', life.delete_tracking_ref(self.source, self.origin, 'origin', BRANCH))
        self.assertNotEqual(git(self.source, 'rev-parse', '-q', '--verify', tracking, check=False), '')

    def test_delete_remote_branch_never_a_permanent_branch(self):
        """developer and a name of no type stay."""
        self.source, self.origin = self.repo()
        for branch in ('developer', 'main', 'v1.0.0'):
            deleted, _ = life.delete_remote_branch(self.source, self.origin, branch, helpers.GIT_FLOW)
            self.assertFalse(deleted)
        self.assertNotEqual(git(self.origin, 'rev-parse', 'refs/heads/developer'), '')

    def test_close_judged_in_the_local_base_of_the_source(self):
        """base_in: the branch is judged in the source's local developer, with no fetch, the line naming the label;
        once the source holds it, nothing is lost and its branch is to delete. No source given: in no base."""
        path, _ = self.open_work()
        self.commit(path, 'invoice.txt', 'total\n')
        git(self.origin, 'update-ref', 'refs/heads/developer', git(path, 'rev-parse', 'HEAD'))
        got = life.close(path, 'origin', base_in=(self.source, 'acme/billing-api'))
        self.assertEqual(got['lose'], [f'{BRANCH} is not in developer of acme/billing-api'])
        self.assertEqual(got['delete'], [])
        git(self.source, 'fetch', '-q', 'origin', BRANCH)
        git(self.source, 'merge', '-q', '--ff-only', 'FETCH_HEAD')
        os.rename(self.origin, self.origin + '.away')
        got = life.close(path, 'origin', base_in=(self.source, 'acme/billing-api'))
        self.assertEqual(got, {'lose': [], 'delete': [(self.origin, BRANCH)], 'sha': git(path, 'rev-parse', 'HEAD')})
        got = life.close(path, 'origin', base_in=('', ''))
        self.assertEqual(got['lose'], [f'{BRANCH} is not in developer of '])

    def test_close_of_no_work_branch_path(self):
        """A folder that is no repository: one reason, nothing to delete."""
        got = life.close(self.base, 'origin')
        self.assertEqual(len(got['lose']), 1)

    def test_remove_folder_read_only_and_links(self):
        """A read-only tree goes; a link inside it is not followed; a folder that is a link is only unlinked."""
        keep = os.path.join(self.base, 'keep')
        os.makedirs(keep)
        with open(os.path.join(keep, 'file.txt'), 'w', encoding='utf-8') as handle:
            handle.write('kept\n')
        os.chmod(os.path.join(keep, 'file.txt'), 0o444)
        tree = os.path.join(self.base, 'tree')
        os.makedirs(os.path.join(tree, 'core'))
        with open(os.path.join(tree, 'core', 'a.txt'), 'w', encoding='utf-8') as handle:
            handle.write('a\n')
        os.symlink(keep, os.path.join(tree, 'link'))
        os.chmod(os.path.join(tree, 'core', 'a.txt'), 0o444)
        os.chmod(os.path.join(tree, 'core'), 0o555)
        self.assertTrue(life.remove_folder(tree))
        self.assertEqual(os.stat(os.path.join(keep, 'file.txt')).st_mode & 0o777, 0o444)
        link = os.path.join(self.base, 'link-folder')
        os.symlink(keep, link)
        self.assertTrue(life.remove_folder(link))
        self.assertTrue(os.path.isdir(keep))
        os.chmod(os.path.join(keep, 'file.txt'), 0o644)

    def test_start_over_finds_the_lease_and_the_deletion_holds_it(self):
        """The remote at the sha this path pushed: start_over gives it, nothing deleted yet; the leased deletion
        removes the branch; then start_over finds nothing on the remote."""
        path, _ = self.open_work()
        sha = self.commit(path, 'invoice.txt', 'total\n')
        self.assertEqual(life.start_over(path, 'origin', helpers.GIT_FLOW), {'branch': BRANCH, 'held': sha})
        self.assertEqual(self.on_remote(), sha)
        self.assertTrue(life.leased_deletion(path, self.origin, BRANCH, sha))
        self.assertEqual(self.on_remote(), '')
        self.assertEqual(life.start_over(path, 'origin', helpers.GIT_FLOW), {'branch': BRANCH, 'held': ''})

    def test_a_leased_deletion_keeps_a_branch_that_moved(self):
        """The lease on an older sha: git refuses, the branch stays at its new tip."""
        path, _ = self.open_work()
        old = self.commit(path, 'invoice.txt', 'total\n')
        new = self.commit(path, 'invoice.txt', 'total and tax\n')
        self.assertFalse(life.leased_deletion(path, self.origin, BRANCH, old))
        self.assertEqual(self.on_remote(), new)

    def test_start_over_with_a_remote_that_cannot_be_read(self):
        """The remote gone: refused, nothing deleted."""
        path, _ = self.open_work()
        os.rename(self.origin, self.origin + '.away')
        with self.assertRaises(common.Refused) as caught:
            life.start_over(path, 'origin', helpers.GIT_FLOW)
        self.assertIn('origin cannot be read: ', str(caught.exception))
        self.assertIn('nothing was deleted (fatal: ', str(caught.exception))

    def test_start_over_never_deletes_a_commit_pushed_from_elsewhere(self):
        """Another path pushed after this one: refused, no command that would delete it, the branch stays."""
        path, _ = self.open_work()
        other, _ = self.open_work(name='other', resume=True)
        sha = self.commit(other, 'invoice.txt', 'from elsewhere\n')
        with self.assertRaises(common.Refused) as caught:
            life.start_over(path, 'origin', helpers.GIT_FLOW)
        self.assertIn('pushed there from elsewhere', str(caught.exception))
        self.assertNotIn('--force-with-lease', str(caught.exception))
        self.assertEqual(self.on_remote(), sha)

    def test_start_over_with_no_recorded_push_is_refused(self):
        """No sha pushed recorded: a person checks the branch; the command given is a plain deletion."""
        path, _ = self.open_work()
        record.write(path, pushed=None)
        with self.assertRaises(common.Refused) as caught:
            life.start_over(path, 'origin', helpers.GIT_FLOW)
        self.assertIn('records no sha it pushed', str(caught.exception))
        self.assertNotIn('--force-with-lease', str(caught.exception))
        self.assertIn(f'push origin --delete refs/heads/{BRANCH}', str(caught.exception))
        self.assertNotEqual(self.on_remote(), '')
