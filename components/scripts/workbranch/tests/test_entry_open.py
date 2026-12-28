"""Tests of the command line, workbranch/workbranch.py, run by its path as a caller runs it, on throwaway repositories
with a bare origin and a profile written for each test (entry_support.py). The opens: open on a work branch path that
exists (reopened on its own branch, refused on another), the open of a way down by the git flow (open --by flow), the
name of a path under the profile's bases, and the profile's work_name. Invented data only (billing-api)."""

import json
import os
import time

import helpers
from entry_support import BRANCH, EntryCase
from helpers import git


class ReopenTest(EntryCase):
    """open on a work branch path that exists: reopened on its own branch, refused on another."""

    def refs_of_origin(self):
        """Every ref of the bare origin and its sha."""
        return git(self.origin, 'for-each-ref', '--format=%(refname) %(objectname)')

    def test_open_again_restores_the_hooks_and_pushes_nothing(self):
        """The hooks deleted and core.hooksPath unset: open again installs them, records the new session, prints the
        path relative to the root, exit 0, and the origin is as it was."""
        self.ok('open', BRANCH, session='s-1')
        path = self.path_of()
        hooks_dir = os.path.join(path, '.git', 'hooks')
        for name in ('pre-commit', 'post-commit', 'pre-push'):
            os.remove(os.path.join(hooks_dir, name))
        git(path, 'config', '--local', '--unset-all', 'core.hooksPath')
        before = self.refs_of_origin()
        out = self.ok('open', BRANCH, session='s-2')
        self.assertIn('path: ../works/invoice-total/billing-api (already open)', out)
        self.assertNotIn('opened:', out)
        self.assertNotIn('pushed:', out)
        self.assertEqual(self.refs_of_origin(), before)
        for name in ('pre-commit', 'post-commit', 'pre-push'):
            self.assertTrue(os.access(os.path.join(hooks_dir, name), os.X_OK), name)
        self.assertEqual(git(path, 'config', '--local', 'core.hooksPath'), hooks_dir)
        self.assertEqual(git(path, 'config', '--local', f'branch.{BRANCH}.session'), 's-2')
        self.assertNotEqual(
            git(path, 'config', '--local', f'merge.{helpers.INDEX_DRIVER_NAME}.driver', check=False), ''
        )
        sha = self.commit(path, 'invoice.txt', 'total\n')
        self.assertEqual(self.on_remote(), sha)

    def test_the_same_branch_with_no_work_reuses_its_path(self):
        """Opened under --work billing, the same branch with no --work finds that path: no second work."""
        self.ok('open', BRANCH, '--work', 'billing')
        out = self.ok('open', BRANCH)
        self.assertIn('path: ../works/billing/billing-api (already open)', out)
        self.assertEqual(sorted(os.listdir(self.works)), ['billing'])

    def test_another_branch_in_that_path_is_refused(self):
        """A path open on feat/invoice-total: docs/invoice-total in the same work is refused, nothing changed."""
        self.ok('open', BRANCH)
        before = self.refs_of_origin()
        code, _, err = self.wb('open', 'docs/invoice-total', '--work', 'invoice-total')
        self.assertEqual(code, 1)
        self.assertEqual(err.strip(), f'refused: {self.path_of()} is open already on {BRANCH}, not '
                                      f'docs/invoice-total: use another <work>')  # fmt: skip
        self.assertEqual(self.refs_of_origin(), before)
        self.assertEqual(git(self.path_of(), 'branch', '--show-current'), BRANCH)

    def test_a_folder_that_is_no_work_branch_path_is_refused(self):
        """A folder at the path with no repository: refused as before."""
        os.makedirs(self.path_of())
        code, _, err = self.wb('open', BRANCH)
        self.assertEqual(code, 1)
        self.assertIn('exists already: a work branch is opened in a new path', err)

    def test_several_works_on_the_branch_is_a_usage_error(self):
        """The branch open in two works and no --work: exit 2 naming both."""
        self.ok('open', BRANCH, '--work', 'billing')
        self.ok('open', BRANCH, '--work', 'invoices', '--resume')
        code, _, err = self.wb('open', BRANCH)
        self.assertEqual(code, 2)
        self.assertIn('is open in several works (billing, invoices)', err)

    def test_the_request_and_the_language_are_recorded_again(self):
        """open --request on the path that exists links the request again; the language is carried again."""
        settings = os.path.join(self.root, '.claude', 'settings.local.json')
        os.makedirs(os.path.dirname(settings))
        with open(settings, 'w', encoding='utf-8') as handle:
            json.dump({'language': 'pt-BR'}, handle)
        language = {'from': '.claude/settings.local.json', 'to': '.claude/settings.local.json'}
        profile = self.write_profile('language.json', language=language)
        self.started('sample', profile=profile)
        self.ok('open', 'feat/sample', '--request', 'sample', profile=profile)
        record_file = os.path.join(self.works, 'sample', '.request')
        os.remove(record_file)
        os.remove(os.path.join(self.path_of('sample'), '.claude', 'settings.local.json'))
        out = self.ok('open', 'feat/sample', '--request', 'sample', profile=profile)
        self.assertIn('request: data/requests/doing/sample.md', out)
        self.assertIn('language: pt-BR', out)
        with open(record_file, encoding='utf-8') as handle:
            self.assertEqual(handle.read(), 'data/requests/doing/sample.md\n')

    def test_a_legacy_path_is_adopted_then_reopened(self):
        """A path recorded only under acme.*: open adopts it into branch.<name>.*, then reopens it, and a commit made
        there is scanned by the profile's scanner and pushed by the hook."""
        legacy = {'section': 'acme', 'keys': {'branch': 'branch', 'base': 'base', 'session': 'session'}}
        profile = self.write_profile('legacy.json', legacy_record=legacy)
        self.ok('open', BRANCH)
        path = self.path_of()
        for key in ('base', 'session', 'leave', 'scanner', 'kind', 'source'):
            git(path, 'config', '--local', '--unset-all', f'branch.{BRANCH}.{key}', check=False)
        git(path, 'config', '--local', 'acme.base', 'developer')
        git(path, 'config', '--local', 'acme.branch', BRANCH)
        code, out, err = self.wb('open', BRANCH, profile=profile, session='s-3')
        self.assertEqual(code, 0, err)
        self.assertIn(f'adopted: {path}: acme.* -> branch.{BRANCH}.*', err)
        self.assertIn('(already open)', out)
        self.assertEqual(git(path, 'config', '--local', f'branch.{BRANCH}.base'), 'developer')
        self.assertEqual(git(path, 'config', '--local', f'branch.{BRANCH}.session'), 's-3')
        sha = self.commit(path, 'invoice.txt', 'total\n')
        self.assertEqual(self.on_remote(), sha)

    def test_a_reopen_records_the_scanner_of_the_profile_again(self):
        """The hooks and the scanner follow the profile the path is reopened with; one that names none removes none."""
        self.ok('open', BRANCH)
        path, name = self.path_of(), f'branch.{BRANCH}.scanner'
        other = self.script('scan-other.sh', 'exit 0')
        self.ok('open', BRANCH, profile=self.write_profile('other.json', scanner=[other]))
        self.assertEqual(json.loads(git(path, 'config', '--local', name)), [other])
        self.ok('open', BRANCH, profile=self.write_profile('none.json', scanner=None))
        self.assertEqual(json.loads(git(path, 'config', '--local', name)), [other])

    def test_dry_run_of_a_reopen_changes_nothing(self):
        """--dry-run on the path that exists says it would reopen and installs nothing."""
        self.ok('open', BRANCH)
        hook = os.path.join(self.path_of(), '.git', 'hooks', 'pre-commit')
        os.remove(hook)
        out = self.ok('open', BRANCH, dry_run=True)
        self.assertIn(f'dry-run: would reopen {self.path_of()}', out)
        self.assertFalse(os.path.exists(hook))


class WayDownTest(EntryCase):
    """open --by flow: the path of a way down, a branch only the git flow creates (the stand-in's fix-<upper>-<sha12>/
    <slug>, into the branch below), its record, the merge it carries, status, --resume and the refusals."""

    def setUp(self):
        """A fix on qa and a change on developer that conflict on README.md, both on origin; self.fix: the fix's sha,
        self.down: the way down of it into developer."""
        super().setUp()
        if helpers.REAL:
            self.skipTest('the flow of the product reads a table of <type>/<slug> branches: it has no way down')
        git(self.root, 'switch', '-q', 'qa')
        self.fix = self.commit(self.root, 'README.md', '# billing-api, fixed on qa\n', 'fix: rate on qa')
        git(self.root, 'push', '-q', 'origin', 'qa')
        git(self.root, 'switch', '-q', 'developer')
        self.commit(self.root, 'README.md', '# billing-api, changed on developer\n', 'feat: readme')
        git(self.root, 'push', '-q', 'origin', 'developer')
        self.down = f'fix-qa-{self.fix[:12]}/rate'
        self.path = os.path.join(self.works, 'fix-rate-to-developer', 'billing-api')

    def test_open_without_by_flow_is_refused(self):
        """The way down with no --by flow: open asks check-create --by open, which refuses it; nothing created."""
        code, out, err = self.wb('open', self.down)
        self.assertEqual(code, 1, out + err)
        self.assertIn('only the flow creates it', err)
        self.assertFalse(os.path.exists(self.works))
        self.assertEqual(self.on_remote(self.down), '')

    def test_the_work_name_pattern_takes_the_way_down(self):
        """With the profile's work_name: a fix work that fits the pattern, and its <fix>-to-<lower> that fits too,
        opens; a pattern that takes the fix and not <fix>-to-<lower>, or a fix of another shape: exit 2 naming the
        pattern, nothing created."""
        narrow = self.write_profile('narrow.json', work_name={'pattern': '^fix-[a-z]+$', 'default': 'slug'})
        code, _, err = self.wb('open', self.down, '--by', 'flow', '--fix', 'fix-rate', profile=narrow)
        self.assertEqual((code, err.strip()), (2, 'error: <work> must match ^fix-[a-z]+$: fix-rate-to-developer'))
        code, _, err = self.wb('open', self.down, '--by', 'flow', '--fix', 'rate', profile=narrow)
        self.assertEqual((code, err.strip()), (2, 'error: <work> must match ^fix-[a-z]+$: rate'))
        self.assertFalse(os.path.exists(self.works))
        self.assertEqual(self.on_remote(self.down), '')
        wide = self.write_profile('wide.json', work_name={'pattern': '^fix-[a-z]+(-to-[a-z]+)?$'})
        out = self.ok('open', self.down, '--by', 'flow', '--fix', 'fix-rate', profile=wide)
        self.assertIn(f'opened: {self.down} at {self.path}', out)
        self.assertIn('fix-rate-to-developer: ', self.ok('status', 'fix-rate-to-developer', profile=wide))

    def test_open_carries_the_fix_and_leaves_the_merge(self):
        """--by flow --fix --carry: the path <fix>-to-<lower>, from developer, pushed, its record fix= and session;
        the merge of the fix started and not committed, its conflict printed; status names the unfinished merge."""
        out = self.ok('open', self.down, '--by', 'flow', '--fix', 'fix-rate', '--carry', self.fix, session='s-1')
        self.assertIn(f'opened: {self.down} at {self.path}', out)
        self.assertIn('base: developer (', out)
        self.assertIn('fix: fix-rate', out)
        self.assertIn(f'pushed: {self.down}', out)
        self.assertIn(f'carry: {self.fix[:12]} merged, not committed', out)
        self.assertIn('conflict: README.md\n', out)
        self.assertEqual(git(self.path, 'config', '--local', f'branch.{self.down}.fix'), 'fix-rate')
        self.assertEqual(git(self.path, 'config', '--local', f'branch.{self.down}.session'), 's-1')
        self.assertEqual(git(self.path, 'config', '--local', f'branch.{self.down}.base'), 'developer')
        self.assertEqual(self.on_remote(self.down), git(self.origin, 'rev-parse', 'developer'))
        self.assertEqual(git(self.path, 'rev-parse', 'MERGE_HEAD'), self.fix)
        keys = self.write_profile('keys.json', record_keys=['fix'])
        self.assertEqual(self.ok('record', 'fix-rate-to-developer', 'fix', profile=keys), 'fix=fix-rate\n')
        out = self.ok('status', 'fix-rate-to-developer')
        self.assertIn(f'  a merge not committed: {self.fix[:12]} (finish it: commit, or git merge --abort)', out)
        listed = json.loads(self.ok('status', '--json'))
        self.assertEqual(listed[0]['merging'], self.fix)
        with open(os.path.join(self.path, 'README.md'), 'w', encoding='utf-8') as handle:
            handle.write('# billing-api, fixed on qa and changed on developer\n')
        git(self.path, 'add', 'README.md')
        git(self.path, 'commit', '-q', '--no-edit')
        self.assertEqual(self.on_remote(self.down), git(self.path, 'rev-parse', 'HEAD'))
        self.assertNotIn('a merge not committed', self.ok('status', 'fix-rate-to-developer'))
        self.assertNotIn('merging', json.loads(self.ok('status', '--json'))[0])

    def test_a_clean_carry_prints_no_conflict(self):
        """A fix that merges cleanly: the merge is left uncommitted, no conflict line."""
        git(self.root, 'switch', '-q', '-c', 'side', f'{self.fix}^')
        clean = self.commit(self.root, 'rate.txt', 'rate\n', 'fix: rate file')
        git(self.root, 'switch', '-q', 'developer')
        down = f'fix-qa-{clean[:12]}/rate-file'
        out = self.ok('open', down, '--by', 'flow', '--fix', 'fix-file', '--carry', clean)
        self.assertIn(f'carry: {clean[:12]} merged, not committed', out)
        self.assertNotIn('conflict:', out)
        path = os.path.join(self.works, 'fix-file-to-developer', 'billing-api')
        self.assertEqual(git(path, 'rev-parse', 'MERGE_HEAD'), clean)

    def test_resume_from_the_remote_branch(self):
        """The way down already on the remote: refused with no --resume; --resume goes on from the remote's branch."""
        held = git(self.origin, 'rev-parse', 'developer')
        git(self.root, 'push', '-q', 'origin', f'{held}:refs/heads/{self.down}')
        code, out, err = self.wb('open', self.down, '--by', 'flow', '--fix', 'fix-rate')
        self.assertEqual(code, 1, out + err)
        self.assertIn('is on origin already', err)
        self.assertFalse(os.path.exists(self.path))
        out = self.ok('open', self.down, '--by', 'flow', '--fix', 'fix-rate', '--resume')
        self.assertIn(f'resumed: {self.down} from origin ({held[:12]})', out)
        self.assertEqual(git(self.path, 'config', '--local', f'branch.{self.down}.pushed'), held)
        self.assertEqual(git(self.path, 'config', '--local', f'branch.{self.down}.fix'), 'fix-rate')

    def test_reopen_records_again_and_starts_no_merge(self):
        """The same way down again: reopened, fix recorded, --carry not started (an attention line), nothing pushed."""
        self.ok('open', self.down, '--by', 'flow', '--fix', 'fix-rate')
        code, out, err = self.wb('open', self.down, '--by', 'flow', '--fix', 'fix-rate', '--carry', self.fix)
        self.assertEqual(code, 0, out + err)
        self.assertIn('path: ../works/fix-rate-to-developer/billing-api (already open)', out)
        self.assertIn(f'attention: --carry {self.fix[:12]} is not started', err)
        self.assertEqual(git(self.path, 'rev-parse', '-q', '--verify', 'MERGE_HEAD', check=False), '')
        self.assertEqual(git(self.path, 'config', '--local', f'branch.{self.down}.fix'), 'fix-rate')

    def test_refusals_and_usage(self):
        """Another type with --by flow, --fix or --carry with no --by flow, another --by, no --fix, --work, --repos or
        --request with --by flow: exit 2; a --carry that names no commit: exit 1; nothing created."""
        for args, code, said in (
            ((BRANCH, '--by', 'flow', '--fix', 'fix-rate'), 2, 'only the way down of a fix opens with --by flow'),
            ((self.down, '--fix', 'fix-rate'), 2, '--fix and --carry open the way down of a fix'),
            ((self.down, '--carry', self.fix), 2, '--fix and --carry open the way down of a fix'),
            ((self.down, '--by', 'open', '--fix', 'fix-rate'), 2, 'open --by takes flow'),
            ((self.down, '--by', 'flow'), 2, 'open --by flow needs --fix'),
            ((self.down, '--by', 'flow', '--fix', 'a b'), 2, 'not a work name'),
            ((self.down, '--by', 'flow', '--fix', 'fix-rate', '--work', 'w'), 2, 'takes no --work'),
            ((self.down, '--by', 'flow', '--fix', 'fix-rate', '--request', 'sample'), 2, 'takes no --request'),
            ((self.down, '--by', 'flow', '--fix', 'fix-rate', '--carry', 'nothing'), 1, 'is no commit of'),
        ):
            with self.subTest(args=args):
                got, out, err = self.wb('open', *args)
                self.assertEqual(got, code, out + err)
                self.assertIn(said, err)
                self.assertFalse(os.path.exists(self.works))
        refused = self.write_profile('refused.json', merge_refused={'down': 'fix'})
        code, _, err = self.wb('open', self.down, '--by', 'flow', '--fix', 'fix-rate', profile=refused)
        self.assertEqual(code, 2, err)
        self.assertIn("it is a fix of a permanent branch (the flow's type down)", err)

    def test_dry_run(self):
        """--dry-run: what it would open, record and merge; nothing created or pushed."""
        out = self.ok('open', self.down, '--by', 'flow', '--fix', 'fix-rate', '--carry', self.fix, dry_run=True)
        self.assertIn(f'dry-run: would open {self.down} at {self.path}', out)
        self.assertIn('the way down of fix-rate into developer', out)
        self.assertIn('dry-run: would record fix=fix-rate', out)
        self.assertIn(f'dry-run: would start the merge of {self.fix[:12]}', out)
        self.assertFalse(os.path.exists(self.works))
        self.assertEqual(self.on_remote(self.down), '')


class BasesTest(EntryCase):
    """The name of a work branch path with the profile's bases: the repository's path under the first base folder
    holding it, each "/" written "--"."""

    def given(self, name='given.json', bases=('../projects', '.')):
        """A profile cloning the repository given (--repo), with the bases given, no data root and no requests."""
        return self.write_profile(name, repository='given', bases=list(bases), data_root=None, requests=None)

    def test_two_repositories_of_one_folder_name(self):
        """acme/billing-api and globex/billing-api of projects/ get the paths acme--billing-api and
        globex--billing-api (each in its own work here)."""
        profile = self.given()
        for owner in ('acme', 'globex'):
            self.repo(f'projects/{owner}/billing-api')
            out = self.ok('open', f'feat/{owner}-total', '--repo', f'../projects/{owner}/billing-api',
                          profile=profile)  # fmt: skip
            path = os.path.join(self.works, f'{owner}-total', f'{owner}--billing-api')
            self.assertIn(f'opened: feat/{owner}-total at {path}', out)
            self.assertTrue(os.path.isdir(os.path.join(path, '.git')))

    def test_the_root_is_named_by_its_folder(self):
        """The root, by the profile repository "root" or by --repo naming it, is named by the root's folder name,
        though the base folder "." holds it."""
        out = self.ok('open', BRANCH, profile=self.write_profile('root.json', bases=['.']))
        self.assertIn(f'at {self.path_of()}', out)
        out = self.ok('open', 'feat/root-given', '--repo', '.', profile=self.given())
        self.assertIn(f'at {os.path.join(self.works, "root-given", "billing-api")}', out)

    def test_a_repository_under_no_base_folder(self):
        """A repository outside every base folder: exit 1 with the bases, nothing created."""
        self.repo('elsewhere/billing-api')
        code, _, err = self.wb('open', BRANCH, '--repo', '../elsewhere/billing-api',
                               profile=self.given(bases=['../projects']))  # fmt: skip
        self.assertEqual(code, 1)
        self.assertEqual(err.strip(), f'refused: {os.path.join(self.base, "elsewhere", "billing-api")} is under no '
                                      'base folder of the profile (../projects)')  # fmt: skip
        self.assertFalse(os.path.exists(self.works))

    def test_a_path_recording_another_source(self):
        """A path of the work that records another repository than the one its name gives: exit 1, nothing
        changed."""
        profile = self.given()
        first, _ = self.repo('projects/acme--billing-api')
        self.repo('projects/acme/billing-api')
        self.ok('open', 'feat/acme-total', '--repo', '../projects/acme--billing-api', profile=profile)
        path = os.path.join(self.works, 'acme-total', 'acme--billing-api')
        head = git(path, 'rev-parse', 'HEAD')
        code, _, err = self.wb('open', 'feat/acme-other', '--work', 'acme-total', '--repo',
                               '../projects/acme/billing-api', profile=profile)  # fmt: skip
        self.assertEqual(code, 1)
        self.assertEqual(err.strip(), f'refused: acme--billing-api is the path of {first}, not of '
                                      f'{os.path.join(self.base, "projects", "acme", "billing-api")}')  # fmt: skip
        self.assertEqual(os.listdir(os.path.join(self.works, 'acme-total')), ['acme--billing-api'])
        self.assertEqual(git(path, 'rev-parse', 'HEAD'), head)
        self.assertEqual(git(path, 'branch', '--show-current'), 'feat/acme-total')

    def older_path(self):
        """The work invoice-total holding acme/billing-api under the folder name billing-api, as a profile with no
        bases names it; returns (its path, the repository, the arguments of --repo)."""
        source, _ = self.repo('projects/acme/billing-api')
        given = ('--repo', '../projects/acme/billing-api')
        plain = self.write_profile('plain.json', repository='given', data_root=None, requests=None)
        self.ok('open', BRANCH, *given, profile=plain)
        return self.path_of(), source, given

    def test_a_path_under_an_older_name_is_reopened(self):
        """A path billing-api whose source is acme/billing-api: open of its branch reopens it under that name (the dry
        run too, --repos too), with no second path."""
        path, _, given = self.older_path()
        hook = os.path.join(path, '.git', 'hooks', 'pre-commit')
        os.remove(hook)
        out = self.ok('open', BRANCH, *given, profile=self.given(), dry_run=True)
        self.assertIn(f'dry-run: would reopen {path}', out)
        self.assertFalse(os.path.exists(hook))
        out = self.ok('open', BRANCH, *given, profile=self.given(), session='s-2')
        self.assertEqual(out, 'path: ../works/invoice-total/billing-api (already open)\n')
        self.assertTrue(os.path.isfile(hook))
        self.assertEqual(git(path, 'config', '--local', f'branch.{BRANCH}.session'), 's-2')
        repos = os.path.join(self.base, 'repos.json')
        with open(repos, 'w', encoding='utf-8') as handle:
            json.dump([given[1]], handle)
        out = self.ok('open', BRANCH, '--repos', repos, profile=self.given())
        self.assertEqual(out, 'path: ../works/invoice-total/billing-api (already open)\n')
        self.assertEqual(os.listdir(os.path.join(self.works, 'invoice-total')), ['billing-api'])

    def test_a_legacy_path_under_an_older_name_is_adopted_then_reopened(self):
        """The same path recorded only under acme.*, its source among them: adopted, then reopened."""
        path, source, given = self.older_path()
        for key in ('base', 'source'):
            git(path, 'config', '--local', '--unset-all', f'branch.{BRANCH}.{key}')
        for key, value in (('branch', BRANCH), ('base', 'developer'), ('source', source)):
            git(path, 'config', '--local', f'acme.{key}', value)
        legacy = {'section': 'acme', 'keys': {'branch': 'branch', 'base': 'base', 'source': 'source'}}
        profile = self.write_profile('legacy.json', repository='given', bases=['../projects'], data_root=None,
                                     requests=None, legacy_record=legacy)  # fmt: skip
        code, out, err = self.wb('open', BRANCH, *given, '--work', 'invoice-total', profile=profile)
        self.assertEqual(code, 0, err)
        self.assertIn(f'adopted: {path}: acme.* -> branch.{BRANCH}.*', err)
        self.assertEqual(out, 'path: ../works/invoice-total/billing-api (already open)\n')
        self.assertEqual(os.listdir(os.path.join(self.works, 'invoice-total')), ['billing-api'])

    def test_a_path_under_an_older_name_on_another_branch(self):
        """The same path asked for another branch in its work: exit 1 naming the folder, nothing made."""
        path, source, given = self.older_path()
        code, out, err = self.wb('open', 'fix/invoice-total', *given, '--work', 'invoice-total', profile=self.given())
        self.assertEqual((code, out), (1, ''))
        self.assertEqual(err.strip(), f'refused: {path} is open already on {BRANCH}, not fix/invoice-total: use '
                                      'another <work>')  # fmt: skip
        self.assertEqual(os.listdir(os.path.join(self.works, 'invoice-total')), ['billing-api'])
        self.assertEqual(git(f'{source}.git', 'for-each-ref', 'refs/heads/fix'), '')

    def linked(self):
        """projects/billing-api, a link to the repository elsewhere/ledger; returns the repository."""
        source, _ = self.repo('elsewhere/ledger')
        os.makedirs(os.path.join(self.base, 'projects'))
        os.symlink(source, os.path.join(self.base, 'projects', 'billing-api'))
        return source

    def test_a_repository_given_by_a_link_of_a_base_folder(self):
        """A link of projects/ to a repository outside it: its path is named by the link's place, its source is the
        repository as given; opened again, it is reopened."""
        self.linked()
        profile, given = self.given(bases=['../projects']), ('--repo', '../projects/billing-api')
        out = self.ok('open', BRANCH, *given, profile=profile)
        self.assertIn(f'opened: {BRANCH} at {self.path_of()}', out)
        self.assertEqual(git(self.path_of(), 'config', '--local', f'branch.{BRANCH}.source'),
                         os.path.join(self.base, 'projects', 'billing-api'))  # fmt: skip
        out = self.ok('open', BRANCH, *given, profile=profile)
        self.assertEqual(out, 'path: ../works/invoice-total/billing-api (already open)\n')

    def test_a_link_and_its_real_place_in_one_call(self):
        """The same repository by its link and by its real place in one --repos: refused as a repository given twice,
        nothing made."""
        source = self.linked()
        repos = os.path.join(self.base, 'repos.json')
        with open(repos, 'w', encoding='utf-8') as handle:
            json.dump(['../projects/billing-api', '../elsewhere/ledger'], handle)
        code, out, err = self.wb('open', BRANCH, '--repos', repos, profile=self.given(bases=['../projects']))
        self.assertEqual((code, out, err.strip()), (2, '', f'error: a repository is given twice: {source}'))
        self.assertFalse(os.path.exists(self.works))

    def test_no_bases_keeps_the_folder_name(self):
        """With no bases, the path is named by the repository's folder name, as before."""
        self.repo('projects/acme/billing-api')
        plain = self.write_profile('plain.json', repository='given', data_root=None, requests=None)
        out = self.ok('open', BRANCH, '--repo', '../projects/acme/billing-api', profile=plain)
        self.assertIn(f'at {self.path_of()}', out)

    def test_bases_is_a_list_of_folders(self):
        """A bases that is no list of folders: exit 2."""
        code, _, err = self.wb('status', profile=self.write_profile('bad.json', bases='projects'))
        self.assertEqual((code, err.strip()), (2, 'error: the profile bases is a list of folders'))


class WorkNameTest(EntryCase):
    """The profile's work_name: the pattern every command taking a <work> checks, and the default of open."""

    PATTERN = r'^\d{4}-\d{2}-\d{2}-[a-z0-9-]+$'

    def dated(self, name='dated.json', default='date-slug'):
        """A profile whose work names are <yyyy-mm-dd>-<slug>, with the default given."""
        return self.write_profile(name, work_name={'pattern': self.PATTERN, 'default': default})

    def test_open_names_the_work_by_the_date(self):
        """open feat/x with date-slug: the work is <today>-x (the local date)."""
        profile = self.dated()
        out = self.ok('open', 'feat/x', profile=profile)
        work = f'{time.strftime("%Y-%m-%d")}-x'
        self.assertIn(f'opened: feat/x at {self.path_of(work)}', out)
        self.assertIn(f'{work}: feat/x at', self.ok('status', work, profile=profile))

    def test_a_name_of_another_shape_is_refused(self):
        """A work name outside the pattern: exit 2 naming the pattern and the name, for open, status, run (with a path
        name too), push, close and step, nothing created; a default the pattern refuses too."""
        profile = self.dated()
        expected = f'error: <work> must match {self.PATTERN}: invoice-total'
        for argv in (('open', BRANCH, '--work', 'invoice-total'), ('status', 'invoice-total'),
                     ('run', 'invoice-total', '--', 'ls'), ('run', 'invoice-total/billing-api', '--', 'ls'),
                     ('push', 'invoice-total'), ('close', 'invoice-total'),
                     ('step', 'start', 'invoice-total')):  # fmt: skip
            code, _, err = self.wb(*argv, profile=profile)
            self.assertEqual((code, err.strip()), (2, expected), argv)
        code, _, err = self.wb('open', BRANCH, profile=self.dated('slug.json', default='slug'))
        self.assertEqual((code, err.strip()), (2, expected))
        self.assertFalse(os.path.exists(self.works))

    def test_an_earlier_work_keeps_working_when_it_matches(self):
        """A work opened with no work_name, named as the pattern asks, keeps working under it: status, push,
        close."""
        work = '2026-01-02-invoice-total'
        self.ok('open', BRANCH, '--work', work)
        profile = self.dated()
        self.assertIn(f'{work}: {BRANCH} at', self.ok('status', work, profile=profile))
        self.ok('push', work, profile=profile)
        self.assertIn(f'closed: {work}', self.ok('close', work, profile=profile))

    def test_status_lists_an_earlier_work_of_another_shape(self):
        """status with no work lists a work an earlier version named outside the pattern, exit 0; named, it is
        refused."""
        self.ok('open', BRANCH)
        profile = self.dated()
        self.assertIn(f'invoice-total: {BRANCH} at', self.ok('status', profile=profile))
        self.assertEqual(self.wb('status', 'invoice-total', profile=profile)[0], 2)

    def test_start_over_gives_the_work_under_a_dated_default(self):
        """start-over of a work named by the slug under date-slug: the next open names the work."""
        profile = self.write_profile('loose.json', work_name={'pattern': '^[a-z0-9-]+$', 'default': 'date-slug'})
        self.ok('open', BRANCH, '--work', 'invoice-total', profile=profile)
        out = self.ok('start-over', 'invoice-total', profile=profile)
        self.assertIn(f'next: open {BRANCH} --work invoice-total\n', out)

    def test_open_request_checks_the_name_first(self):
        """open --request with no request name: exit 2 as start, before anything is read or created."""
        code, _, err = self.wb('open', BRANCH, '--request', 'bad name')
        self.assertEqual((code, err.strip()), (2, "error: not a request name: 'bad name'"))
        self.assertFalse(os.path.exists(self.works))

    def test_absent_and_wrong_work_name(self):
        """With no work_name, any work name of today and the slug by default; a work_name of another shape, an
        unknown default or a pattern that is no regex: exit 2."""
        self.ok('open', BRANCH, '--work', 'Any.name_1')
        self.assertTrue(os.path.isdir(self.path_of('Any.name_1')))
        for value in ('x', {'pattern': self.PATTERN, 'default': 'date'}, {'pattern': '', 'default': 'slug'},
                      {'pattern': self.PATTERN, 'extra': 1}):  # fmt: skip
            code, _, err = self.wb('status', profile=self.write_profile('bad.json', work_name=value))
            self.assertEqual(code, 2, value)
            self.assertIn('the profile work_name is', err)
        code, _, err = self.wb('status', profile=self.write_profile('bad.json', work_name={'pattern': '('}))
        self.assertEqual(code, 2)
        self.assertIn('the profile work_name pattern is no regex: (', err)
