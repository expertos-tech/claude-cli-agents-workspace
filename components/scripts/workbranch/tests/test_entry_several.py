"""Tests of the command line, workbranch/workbranch.py, run by its path as a caller runs it, on throwaway repositories
with a bare origin and a profile written for each test (entry_support.py). A work of several repositories (open
--repos): every repository checked before anything is created, one path each, and the commands acting on each path.
Invented data only (billing-api)."""

import json
import os
import shutil

from entry_support import BRANCH, EntryCase
from helpers import git


class SeveralTest(EntryCase):
    """A work of several repositories (open --repos): every repository checked before anything is created, one path
    each, and the commands acting on each path."""

    def setUp(self):
        """Three repositories of projects/ and a data root of its own with no remote."""
        super().setUp()
        self.sources = {}
        for owner in ('acme', 'globex', 'initech'):
            self.sources[owner], _ = self.repo(f'projects/{owner}/billing-api')
        own = os.path.join(self.base, 'acme-data')
        git(self.base, 'init', '-q', '-b', 'main', own)
        self.add_requests(own)
        git(own, 'add', '-A')
        git(own, 'commit', '-q', '-m', 'chore: the requests')
        self.several = self.write_profile(
            'several.json', repository='given', bases=['../projects'],
            data_root={'in': 'own', 'repository': '../acme-data', 'path': '.', 'branch': 'main', 'remote': None},
        )  # fmt: skip

    def repos_file(self, *owners, name='repos.json'):
        """A --repos file listing the repositories of the owners given, relative to the profile's root."""
        path = os.path.join(self.base, name)
        with open(path, 'w', encoding='utf-8') as handle:
            json.dump([f'../projects/{owner}/billing-api' for owner in owners], handle)
        return path

    def path_in(self, owner, work='invoice-total'):
        """The path of an owner's repository in a work."""
        return os.path.join(self.works, work, f'{owner}--billing-api')

    def commit_unpushed(self, path, name):
        """A commit in a path that stays off the remote: the scanner finds a secret meanwhile, so its hook does not
        push it; returns its sha."""
        self.script('scan.sh', 'exit 1')
        try:
            return self.commit(path, name, 'total\n')
        finally:
            self.script('scan.sh', 'exit 0')

    def test_a_remote_that_cannot_be_read_creates_nothing(self):
        """The second of three has no readable remote: exit 1 naming it, nothing created."""
        missing = os.path.join(self.base, 'missing.git')
        git(self.sources['globex'], 'remote', 'set-url', 'origin', missing)
        code, out, err = self.wb('open', BRANCH, '--repos', self.repos_file('acme', 'globex', 'initech'),
                                 profile=self.several)  # fmt: skip
        self.assertEqual(code, 1)
        self.assertEqual(err.strip().splitlines(), [
            f'refused: {self.sources["globex"]}: the remote origin ({missing}) cannot be read',
            'nothing was created',
        ])  # fmt: skip
        self.assertEqual(out, '')
        self.assertFalse(os.path.exists(self.works))

    def test_a_repository_with_no_remote_among_several(self):
        """One repository of two has no remote: the check accepts it with the attention line (the dry run too); its
        branch is pushed to itself, the other's to its origin."""
        acme = self.sources['acme']
        git(acme, 'remote', 'remove', 'origin')
        repos = self.repos_file('acme', 'globex')
        line = f'attention: {acme} has no remote; the branch is pushed to {acme} itself, not off the machine'
        out = self.ok('open', BRANCH, '--repos', repos, profile=self.several, dry_run=True)
        self.assertIn(line, out)
        self.assertFalse(os.path.exists(self.works))
        out = self.ok('open', BRANCH, '--repos', repos, profile=self.several)
        self.assertEqual(out.count(line), 1)
        start = git(acme, 'rev-parse', 'developer')
        self.assertEqual(git(acme, 'rev-parse', BRANCH), start)
        self.assertEqual(git(f'{acme}.git', 'rev-parse', '-q', '--verify', f'refs/heads/{BRANCH}', check=False), '')
        self.assertNotEqual(git(f'{self.sources["globex"]}.git', 'rev-parse', '-q', '--verify', BRANCH, check=False),
                            '')  # fmt: skip

    def test_open_push_status_and_close(self):
        """Two repositories: two paths, each recording its source, one request link; push pushes both branches;
        status names both paths; close refuses, removing nothing, while one path holds a commit not pushed."""
        self.started('sample', profile=self.several)
        out = self.ok('open', BRANCH, '--work', 'invoice-total', '--repos', self.repos_file('acme', 'globex'),
                      '--request', 'sample', profile=self.several)  # fmt: skip
        for owner in ('acme', 'globex'):
            path = self.path_in(owner)
            self.assertIn(f'opened: {BRANCH} at {path}', out)
            self.assertEqual(git(path, 'config', '--local', f'branch.{BRANCH}.source'), self.sources[owner])
            self.assertNotEqual(git(f'{self.sources[owner]}.git', 'rev-parse', '-q', '--verify', BRANCH, check=False),
                                '')  # fmt: skip
        self.assertLess(out.index(f'at {self.path_in("globex")}'), out.index(f'{self.path_in("acme")}: pushed:'))
        with open(os.path.join(self.works, 'invoice-total', '.request'), encoding='utf-8') as handle:
            self.assertEqual(handle.read(), 'acme-data/requests/doing/sample.md\n')
        shas = {owner: self.commit_unpushed(self.path_in(owner), 'invoice.txt') for owner in ('acme', 'globex')}
        code, _, err = self.wb('close', 'invoice-total', profile=self.several)
        self.assertEqual(code, 1)
        self.assertIn(f'  {self.path_in("acme")}:\n    - commits not on the remote', err)
        self.assertTrue(os.path.isdir(self.path_in('acme')) and os.path.isdir(self.path_in('globex')))
        out = self.ok('push', 'invoice-total', profile=self.several)
        for owner, sha in shas.items():
            self.assertIn(f'pushed: {BRANCH} {sha[:12]} at {self.path_in(owner)}', out)
            self.assertEqual(git(f'{self.sources[owner]}.git', 'rev-parse', BRANCH), sha)
        out = self.ok('status', 'invoice-total', profile=self.several)
        self.assertIn(f'invoice-total: {BRANCH} at {self.path_in("acme")}', out)
        self.assertIn(f'invoice-total: {BRANCH} at {self.path_in("globex")}', out)
        self.assertIn('  globex--billing-api: base developer, ahead 1', out)
        self.assertEqual(out.count('request=acme-data/requests/doing/sample.md'), 1)

    def test_start_over_deletes_on_no_remote_unless_every_path_passes(self):
        """One path's branch got a commit from elsewhere: refused naming it, nothing deleted on either remote, the
        work kept; once that branch is back at what the path pushed, both are deleted and the work removed."""
        self.started('sample', profile=self.several)
        self.ok('open', BRANCH, '--work', 'invoice-total', '--repos', self.repos_file('acme', 'globex'),
                '--request', 'sample', profile=self.several)  # fmt: skip
        origins = {owner: f'{self.sources[owner]}.git' for owner in ('acme', 'globex')}
        pushed = {owner: git(origins[owner], 'rev-parse', BRANCH) for owner in origins}
        other = os.path.join(self.base, 'elsewhere')
        git(self.base, 'clone', '-q', '-b', BRANCH, origins['globex'], other)
        moved = self.commit(other, 'elsewhere.txt', 'from elsewhere\n')
        git(other, 'push', '-q', origins['globex'], BRANCH)
        code, _, err = self.wb('start-over', 'invoice-total', profile=self.several)
        self.assertEqual(code, 1, err)
        self.assertIn(f'refused: {self.path_in("globex")}: ', err)
        self.assertIn('nothing was deleted on any remote; the work stays', err)
        self.assertEqual(git(origins['acme'], 'rev-parse', BRANCH), pushed['acme'])
        self.assertEqual(git(origins['globex'], 'rev-parse', BRANCH), moved)
        self.assertTrue(os.path.isdir(self.path_in('acme')))
        git(origins['globex'], 'update-ref', f'refs/heads/{BRANCH}', pushed['globex'])
        out = self.ok('start-over', 'invoice-total', profile=self.several)
        for owner in origins:
            self.assertIn(f'{self.path_in(owner)}: deleted on the remote: {BRANCH}', out)
            self.assertEqual(git(origins[owner], 'rev-parse', '-q', '--verify', f'refs/heads/{BRANCH}', check=False),
                             '')  # fmt: skip
        self.assertIn(f'next: open {BRANCH} --repos <file> --request sample', out)
        self.assertFalse(os.path.exists(os.path.join(self.works, 'invoice-total')))

    def test_the_points_of_a_work_of_two_paths(self):
        """after_open and status get both paths with their branch, in the order of the file; the status line is
        printed once, under the work."""
        program = self.script('status.sh', 'echo "status: $*"')
        profile = self.write_profile(
            'points.json', repository='given', bases=['../projects'], data_root=None, requests=None,
            points={'after_open': [program], 'status': [program]},
        )  # fmt: skip
        out = self.ok('open', BRANCH, '--repos', self.repos_file('globex', 'acme'), profile=profile)
        pairs = f'{self.path_in("globex")} {BRANCH} {self.path_in("acme")} {BRANCH}'
        self.assertIn(f'status: invoice-total {pairs}', out)
        out = self.ok('status', 'invoice-total', profile=profile)
        pairs = f'{self.path_in("acme")} {BRANCH} {self.path_in("globex")} {BRANCH}'
        self.assertEqual(out.count('status: '), 1)
        self.assertEqual(out.strip().splitlines()[-1], f'status: invoice-total {pairs}')
        out = self.ok('open', BRANCH, '--repos', self.repos_file('globex', 'initech', 'acme'), profile=profile)
        self.assertIn(f'opened: {BRANCH} at {self.path_in("initech")}', out)
        pairs = ' '.join(f'{self.path_in(owner)} {BRANCH}' for owner in ('globex', 'initech', 'acme'))
        self.assertEqual(out.count('status: '), 1)
        self.assertIn(f'status: invoice-total {pairs}', out)

    def test_a_work_of_several_repositories_is_reopened(self):
        """open --repos again: each path that exists reopened, its hooks restored, nothing pushed; a repository added
        to the file gets a new path; another branch in the work is refused, nothing created."""
        self.ok('open', BRANCH, '--repos', self.repos_file('acme', 'globex'), profile=self.several)
        hook = os.path.join(self.path_in('acme'), '.git', 'hooks', 'post-commit')
        os.remove(hook)
        out = self.ok('open', BRANCH, '--repos', self.repos_file('acme', 'globex', 'initech'), profile=self.several)
        for owner in ('acme', 'globex'):
            self.assertIn(f'path: ../works/invoice-total/{owner}--billing-api (already open)', out)
        self.assertIn(f'opened: {BRANCH} at {self.path_in("initech")}', out)
        self.assertNotIn(f'{self.path_in("acme")}: pushed:', out)
        self.assertIn(f'{self.path_in("initech")}: pushed: {BRANCH}', out)
        self.assertTrue(os.path.isfile(hook))
        code, _, err = self.wb('open', 'docs/invoice-total', '--work', 'invoice-total', '--repos',
                               self.repos_file('acme'), profile=self.several)  # fmt: skip
        self.assertEqual(code, 1)
        self.assertIn(f'is open already on {BRANCH}, not docs/invoice-total: use another <work>', err)
        self.assertIn('nothing was created', err)

    def test_run_names_a_path(self):
        """run <work>/<path name> runs only in that path; run <work> on a work of several paths is a usage error
        naming them."""
        self.ok('open', BRANCH, '--repos', self.repos_file('acme', 'globex'), profile=self.several)
        out = self.ok('run', 'invoice-total/globex--billing-api', '--', 'python3', '-c',
                      'import os; print(os.getcwd())', profile=self.several)  # fmt: skip
        self.assertEqual(out.strip(), self.path_in('globex'))
        code, _, err = self.wb('run', 'invoice-total', '--', 'ls', profile=self.several)
        self.assertEqual(code, 2)
        self.assertIn('holds several paths (acme--billing-api, globex--billing-api)', err)
        code, _, err = self.wb('run', 'invoice-total/initech--billing-api', '--', 'ls', profile=self.several)
        self.assertEqual((code, err.strip()), (1, 'refused: no path initech--billing-api in the work invoice-total'))

    def heads(self):
        """The sha each origin of acme and globex holds for BRANCH."""
        return {owner: git(f'{self.sources[owner]}.git', 'rev-parse', BRANCH) for owner in ('acme', 'globex')}

    def test_push_names_a_path(self):
        """A commit in each of two paths: push <work>/<path name> moves only that branch on its remote; its dry run
        moves none."""
        self.ok('open', BRANCH, '--repos', self.repos_file('acme', 'globex'), profile=self.several)
        sha = self.commit_unpushed(self.path_in('acme'), 'invoice.txt')
        self.commit_unpushed(self.path_in('globex'), 'invoice.txt')
        before = self.heads()
        self.assertNotEqual(before['acme'], sha)
        out = self.ok('push', 'invoice-total/acme--billing-api', profile=self.several, dry_run=True)
        self.assertEqual(out, f'dry-run: would push {BRANCH} from {self.path_in("acme")} to origin\n')
        self.assertEqual(self.heads(), before)
        out = self.ok('push', 'invoice-total/acme--billing-api', profile=self.several)
        self.assertEqual(out, f'pushed: {BRANCH} {sha[:12]}\n')
        self.assertEqual(self.heads(), {'acme': sha, 'globex': before['globex']})

    def test_push_of_a_path_judges_that_path_alone(self):
        """An env file committed in globex does not hold the push of acme; the push of globex is refused, the line
        naming the branch."""
        self.ok('open', BRANCH, '--repos', self.repos_file('acme', 'globex'), profile=self.several)
        sha = self.commit_unpushed(self.path_in('acme'), 'invoice.txt')
        self.commit(self.path_in('globex'), 'config/.env', 'KEY=example\n')
        before = self.heads()
        self.ok('push', 'invoice-total/acme--billing-api', profile=self.several)
        self.assertEqual(self.heads(), {'acme': sha, 'globex': before['globex']})
        code, out, err = self.wb('push', 'invoice-total/globex--billing-api', profile=self.several)
        self.assertEqual((code, out), (1, ''), err)
        self.assertIn('these commits carry a local env file: config/.env', err)
        self.assertIn(f'\nNOT pushed: {BRANCH} stays only in this path; run: workbranch.py push '
                      'invoice-total/globex--billing-api\n', err)  # fmt: skip
        self.assertEqual(self.heads(), {'acme': sha, 'globex': before['globex']})

    def test_push_of_an_unknown_path_pushes_nothing(self):
        """A path name the work does not hold: exit 1 naming the paths of the work, no branch moved."""
        self.ok('open', BRANCH, '--repos', self.repos_file('acme', 'globex'), profile=self.several)
        for owner in ('acme', 'globex'):
            self.commit_unpushed(self.path_in(owner), 'invoice.txt')
        before = self.heads()
        code, out, err = self.wb('push', 'invoice-total/initech--billing-api', profile=self.several)
        self.assertEqual((code, out), (1, ''))
        self.assertEqual(err, 'refused: no path initech--billing-api in the work invoice-total (acme--billing-api, '
                              'globex--billing-api): nothing pushed\n')  # fmt: skip
        self.assertEqual(self.heads(), before)

    def test_a_failure_after_the_checks_removes_what_was_created(self):
        """A tag of the branch's name in the second repository (no check before creating sees it): the first path
        is removed, nothing pushed, exit 1."""
        git(self.sources['globex'], 'tag', BRANCH)
        code, out, err = self.wb('open', BRANCH, '--repos', self.repos_file('acme', 'globex'), profile=self.several)
        self.assertEqual(code, 1, err)
        self.assertIn(f'removed: {self.path_in("acme")}', out)
        self.assertIn(f'refused: {self.sources["globex"]}: {BRANCH} is the name of a tag', err)
        self.assertFalse(os.path.exists(os.path.join(self.works, 'invoice-total')))
        self.assertEqual(git(f'{self.sources["acme"]}.git', 'rev-parse', '-q', '--verify', BRANCH, check=False), '')

    def test_a_request_refused_is_named_once(self):
        """open --repos --request on a data root of its own whose index cannot be read: refused, request:<name> written
        once, nothing created; on one that is no git repository: refused naming it, before any path opens."""
        own = os.path.join(self.base, 'acme-data')
        with open(os.path.join(own, 'requests', 'index.json'), 'w', encoding='utf-8') as handle:
            handle.write('{broken')
        git(own, 'commit', '-q', '-am', 'chore: an index that cannot be read')
        for dry_run in (True, False):
            code, out, err = self.wb('open', BRANCH, '--repos', self.repos_file('acme'), '--request', 'sample',
                                     profile=self.several, dry_run=dry_run)  # fmt: skip
            self.assertEqual(code, 1, out + err)
            self.assertEqual(err.count('request:sample:'), 1, err)
            self.assertTrue(err.startswith('refused: request:sample: '), err)
            self.assertTrue(err.endswith('\nnothing was created\n'), err)
            self.assertFalse(os.path.exists(self.works))
        shutil.rmtree(os.path.join(own, '.git'))
        code, out, err = self.wb('open', BRANCH, '--repos', self.repos_file('acme'), '--request', 'sample',
                                 profile=self.several)  # fmt: skip
        self.assertEqual(code, 1, out + err)
        self.assertTrue(err.startswith(f'refused: {own} is not a git repo: the request cannot move ('), err)
        self.assertIn('; nothing was changed\nnothing was created', err)
        self.assertFalse(os.path.exists(self.works))
        self.assertEqual(git(f'{self.sources["acme"]}.git', 'rev-parse', '-q', '--verify', BRANCH, check=False), '')

    def test_an_index_changed_here_that_cannot_be_read(self):
        """open --repos --request on a data root of its own whose index holds a change not committed that cannot be
        read: refused naming the index, before any path opens, nothing committed; the same index committed is left to
        the checks of the start (above)."""
        own = os.path.join(self.base, 'acme-data')
        head = git(own, 'rev-parse', 'HEAD')
        with open(os.path.join(own, 'requests', 'index.json'), 'w', encoding='utf-8') as handle:
            handle.write('{broken')
        code, out, err = self.wb('open', BRANCH, '--repos', self.repos_file('acme'), '--request', 'sample',
                                 profile=self.several)  # fmt: skip
        self.assertEqual(code, 1, out + err)
        # --repos names the request on the line of its refusal, and says once that nothing was created.
        self.assertTrue(err.startswith('refused: request:sample: acme-data/requests/index.json cannot be read ('), err)
        self.assertTrue(err.rstrip('\n').endswith(' index check)\nnothing was created'), err)
        self.assertFalse(os.path.exists(self.works))
        self.assertEqual(git(own, 'rev-parse', 'HEAD'), head)
        self.assertEqual(git(f'{self.sources["acme"]}.git', 'rev-parse', '-q', '--verify', BRANCH, check=False), '')

    def test_usage_errors_and_the_kinds(self):
        """--repos with --repo, a repository twice, an empty list: exit 2; the kinds of the profile give each
        repository its own kind; a path name twice is refused."""
        for argv in (['--repos', self.repos_file('acme'), '--repo', '../projects/acme/billing-api'],
                     ['--repos', self.repos_file('acme', 'acme')], ['--repos', self.repos_file()]):  # fmt: skip
            self.assertEqual(self.wb('open', BRANCH, *argv, profile=self.several)[0], 2, argv)
        self.repo('infra/acme/billing-api')
        kinds = self.write_profile('kinds.json', repository='given', bases=['../projects', '../infra'],
                                   kinds={'../infra': 'infrastructure'}, data_root=None, requests=None)  # fmt: skip
        both = os.path.join(self.base, 'both.json')
        with open(both, 'w', encoding='utf-8') as handle:
            json.dump(['../projects/acme/billing-api', '../infra/acme/billing-api'], handle)
        code, _, err = self.wb('open', BRANCH, '--repos', both, profile=kinds)
        self.assertEqual(code, 1)
        self.assertIn('its path name acme--billing-api is the path name of another repository given', err)
        self.assertFalse(os.path.exists(self.works))
        with open(both, 'w', encoding='utf-8') as handle:
            json.dump(['../projects/globex/billing-api', '../infra/acme/billing-api'], handle)
        self.ok('open', BRANCH, '--repos', both, profile=kinds)
        self.assertEqual(git(self.path_in('globex'), 'config', '--local', f'branch.{BRANCH}.kind'), 'project')
        self.assertEqual(git(self.path_in('acme'), 'config', '--local', f'branch.{BRANCH}.kind'), 'infrastructure')
        code, _, err = self.wb('status', profile=self.write_profile('bad.json', kinds={'../infra': 'x'}))
        self.assertEqual((code, err.strip()),
                         (2, 'error: the profile kinds is an object from a base folder of the profile bases to a '
                             'kind'))  # fmt: skip
