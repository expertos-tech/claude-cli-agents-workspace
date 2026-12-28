"""Tests of the command line on what may lose, publish or hide the work of somebody, run by its path on throwaway
repositories with a bare origin (entry_support.py). The paths and the answers: the base of an open (one repository or
several, a record that lost it), run on lines the place judge took for a way out, a work folder that holds no path,
the agent's line of a commit, and the exit codes and what each answer names. Invented data only (billing-api)."""

import json
import os

import helpers
from entry_support import BRANCH, SafeCase
from helpers import git
from workbranch import transition

MARKER = '[#automatic-agent-commit]'


class BaseTest(SafeCase):
    """The base of an open: never a stale local copy of a branch with versions, never one the remote lacks."""

    def test_a_type_of_another_base_waits_for_the_remote(self):
        """The remote away, local start on, no version tag anywhere: a fix, which starts from main, is refused and
        nothing is left; a feature opens with the attention line."""
        profile = self.flow_profile(fix_base='main', local_start=True)
        os.rename(self.origin, f'{self.origin}.away')
        code, out, err = self.wb('open', 'fix/rate', profile=profile)
        self.assertEqual((code, out), (1, ''), err)
        self.assertIn('could not fetch main from origin: a fix/ branch starts from the last version of main of the '
                      'remote; nothing was created', err)  # fmt: skip
        self.assertFalse(os.path.exists(os.path.join(self.works, 'rate')))
        out = self.ok('open', BRANCH, profile=profile)
        self.assertIn('attention: could not fetch developer from origin; the branch starts from the local developer',
                      out)  # fmt: skip

    def test_a_base_the_remote_lacks(self):
        """The remote answers and has no developer: refused, no path and no branch; developer back there: it opens."""
        sha = git(self.origin, 'rev-parse', 'developer')
        git(self.origin, 'update-ref', '-d', 'refs/heads/developer')
        # The real flow (./flow/) may name another base there, as the test below does.
        for profile in (self.flow_profile(), *([] if helpers.REAL else [self.profile])):
            code, out, err = self.wb('open', BRANCH, profile=profile)
            self.assertEqual((code, out), (1, ''), err)
            self.assertIn(f'origin has no developer, the base of {BRANCH}: create developer there first, or choose a '
                          'branch of another type; nothing was created', err)  # fmt: skip
            self.assertFalse(os.path.exists(os.path.join(self.works, 'invoice-total')))
            self.assertEqual(self.on_remote(), '')
        git(self.origin, 'update-ref', 'refs/heads/developer', sha)
        self.assertIn('base: developer (', self.ok('open', BRANCH))

    def test_a_base_the_flow_names_instead(self):
        """The remote has no developer and the flow, asked again on what the remote has, names main: it opens from it,
        with an attention line."""
        git(self.origin, 'update-ref', '-d', 'refs/heads/developer')
        out = self.ok('open', BRANCH, profile=self.flow_profile(fallback=True))
        self.assertIn('base: main (', out)
        self.assertIn(f'attention: origin has no developer: {BRANCH} starts from main', out)
        self.assertIn('attention: the flow is not adopted here yet', out)


class ReposBaseTest(SafeCase):
    """open --repos knows the remote as the open of one repository does."""

    def setUp(self):
        """Two repositories of projects/ and the file listing them."""
        super().setUp()
        self.sources = {owner: self.repo(f'projects/{owner}/billing-api') for owner in ('acme', 'globex')}
        self.changes = {'repository': 'given', 'bases': ['../projects'], 'data_root': None, 'requests': None}

    def repos_file(self, *owners):
        """A --repos file of the owners given."""
        path = os.path.join(self.base, 'repos.json')
        self.write(path, json.dumps([f'../projects/{owner}/billing-api' for owner in owners]))
        return path

    def test_a_remote_away(self):
        """The remote of globex away, one repository and two: with local start each path opens, globex from its local
        base with the attention line; without it refused; a fix, which starts from main, refused: nothing created."""
        source, origin = self.sources['globex']
        os.rename(origin, f'{origin}.away')
        profile = self.flow_profile('several.json', fix_base='main', **self.changes)
        for owners in (('globex',), ('acme', 'globex')):
            file = self.repos_file(*owners)
            code, out, err = self.wb('open', BRANCH, '--repos', file, profile=profile)
            self.assertEqual((code, out), (1, ''), err)
            self.assertIn('cannot be read', err)
            code, out, err = self.wb('open', 'fix/rate', '--repos', file, '--local-start', profile=profile)
            self.assertEqual((code, out), (1, ''), err)
            self.assertIn(f'refused: {source}: could not fetch main from origin: a fix/ branch starts from the last '
                          'version of main of the remote', err)  # fmt: skip
            self.assertFalse(os.path.exists(self.works) and os.listdir(self.works))
        for number, owners in enumerate((('globex',), ('acme', 'globex'))):
            out = self.ok('open', f'feat/local-{number}', '--repos', self.repos_file(*owners), '--local-start',
                          profile=profile)  # fmt: skip
            self.assertEqual(out.count('attention: could not fetch developer from origin; the branch starts from the '
                                       'local developer'), 1)  # fmt: skip
            self.assertEqual(out.count('opened: '), len(owners))

    def test_a_stale_base(self):
        """acme still has origin/developer and a local developer, its remote no longer: opened from main, the base the
        flow names there, with the flow's attention; with a flow that names none, refused, nothing created."""
        source, origin = self.sources['acme']
        git(origin, 'update-ref', '-d', 'refs/heads/developer')
        self.assertNotEqual(git(source, 'rev-parse', 'refs/remotes/origin/developer'), '')
        file = self.repos_file('acme', 'globex')
        code, out, err = self.wb('open', BRANCH, '--repos', file, profile=self.flow_profile('none.json',
                                                                                          **self.changes))  # fmt: skip
        self.assertEqual((code, out), (1, ''), err)
        self.assertIn(f'refused: {source}: the base developer is not on origin ({origin}), the base of {BRANCH}: '
                      'create developer there first, or choose a branch of another type', err)  # fmt: skip
        self.assertFalse(os.path.exists(self.works))
        out = self.ok('open', BRANCH, '--repos', file, profile=self.flow_profile('main.json', fallback=True,
                                                                               **self.changes))  # fmt: skip
        self.assertEqual((out.count('base: main ('), out.count('base: developer (')), (1, 1))
        self.assertIn('attention: the flow is not adopted here yet', out)
        self.assertEqual([name for name in os.listdir(os.path.join(source, '.git')) if name.startswith('workbranch-')],
                         [])  # fmt: skip


class LostBaseTest(SafeCase):
    """A path whose record lost its base and that has a second local branch."""

    def setUp(self):
        """A work open, with the local branch side and a commit its hook did not push (the scanner failed meanwhile),
        then its base unset."""
        super().setUp()
        self.ok('open', BRANCH, session='s-1')
        self.path = self.path_of()
        self.script('scan.sh', 'exit 1')
        self.sha = self.commit(self.path, 'invoice.txt', 'total\n')
        self.script('scan.sh', 'exit 0')
        git(self.path, 'branch', 'side')
        git(self.path, 'config', '--local', '--unset', f'branch.{BRANCH}.base')

    def test_status_and_push(self):
        """status shows the path, its base and what depends on it as ?; push sends the commit."""
        out = self.ok('status', 'invoice-total')
        self.assertIn(f'invoice-total: {BRANCH} at {self.path}', out)
        self.assertIn('  base=?, ahead ?, not pushed 1, uncommitted 0, in its base: ?', out)
        listed = json.loads(self.ok('status', '--json'))
        self.assertEqual((listed[0]['base'], listed[0]['ahead'], listed[0]['in_base']), (None, None, None))
        self.assertIn(f'pushed: {BRANCH} {self.sha[:12]}', self.ok('push', 'invoice-total/billing-api'))
        self.assertEqual(self.on_remote(), self.sha)

    def test_close_and_discard_refuse(self):
        """close, discard and start-over refuse what they cannot judge, the path and its branch kept; so does merged,
        with no base to name."""
        before = self.on_remote()
        for words in (('close',), ('discard',), ('start-over',), ('merged', '--request', 'sample')):
            code, out, err = self.wb(words[0], 'invoice-total', *words[1:])
            self.assertEqual(code, 1, (words, out, err))
            self.assertIn('base', err)
            self.assertTrue(os.path.isdir(self.path))
        self.assertEqual(self.on_remote(), before)


class RunPlaceTest(SafeCase):
    """run on lines the place judge took for a way out, and on a find that wipes the path."""

    def test_null_device_and_config_reads_run(self):
        """/dev/null as an operand and a reading git config run in the path, the exit code passed through."""
        self.ok('open', BRANCH)
        self.ok('run', 'invoice-total', '--', 'cp', '/dev/null', 'empty.txt')
        self.assertTrue(os.path.isfile(os.path.join(self.path_of(), 'empty.txt')))
        self.assertIn('origin', self.ok('run', 'invoice-total', '--', 'git', 'config', '--list'))
        code, _, err = self.wb('run', 'invoice-total', '--', 'git', 'config', '--get', 'acme.none')
        self.assertEqual(code, 1, err)
        self.assertNotIn('refused', err)
        for words in (('config', 'user.name', 'x'), ('config', '--global', '--list')):
            code, _, err = self.wb('run', 'invoice-total', '--', 'git', *words)
            self.assertEqual(code, 1, words)
            self.assertIn('git reaches a remote system or acts outside the work branch path', err)

    def test_a_find_that_wipes_the_path(self):
        """find -delete of the whole path is refused as rm -rf . is, nothing run; a narrowed one runs."""
        self.ok('open', BRANCH)
        path = self.path_of()
        self.write(os.path.join(path, 'build', 'app.pyc'), 'x\n')
        for words in (('.', '-delete'), ('-delete',), ('.', '-exec', 'rm', '-rf', '{}', '+')):
            code, _, err = self.wb('run', 'invoice-total', '--', 'find', *words)
            self.assertEqual(code, 1, words)
            self.assertIn(f'find deletes or moves the .git of {path}, with its hooks', err)
            self.assertTrue(os.path.isfile(os.path.join(path, 'build', 'app.pyc')))
        self.ok('run', 'invoice-total', '--', 'find', '.', '-name', '*.pyc', '-delete')
        self.assertFalse(os.path.exists(os.path.join(path, 'build', 'app.pyc')))
        self.ok('run', 'invoice-total', '--', 'find', 'build', '-delete')
        self.assertFalse(os.path.exists(os.path.join(path, 'build')))


class EmptyWorkTest(SafeCase):
    """close and discard of a work folder that holds no work branch path."""

    def test_an_empty_work_goes(self):
        """An empty folder and one with only the component's .request: removed, exit 0, before_close not run; a dry
        run removes nothing."""
        point = self.script('before.sh', 'echo before_close ran')
        profile = self.write_profile('points.json', points={'before_close': [point]})
        for command, word in (('close', 'closed'), ('discard', 'discarded')):
            for held in ((), ('.request',)):
                folder = os.path.join(self.works, 'late')
                os.makedirs(folder)
                for name in held:
                    self.write(os.path.join(folder, name), 'data/requests/doing/gone.md\n')
                out = self.ok(command, 'late', profile=profile, dry_run=True)
                self.assertIn(f'dry-run: would remove {folder}', out)
                self.assertTrue(os.path.isdir(folder))
                out = self.ok(command, 'late', profile=profile)
                self.assertIn(f'{word}: late', out)
                self.assertNotIn('before_close ran', out)
                self.assertFalse(os.path.exists(folder))

    def test_a_file_of_the_person_is_kept(self):
        """Any other entry: refused naming it, with no work_files too; one work_files names goes; a link in the place
        of the folder is refused, what it points at untouched."""
        folder = os.path.join(self.works, 'late')
        globs = self.write_profile('globs.json', work_files=['*.log'])
        self.write(os.path.join(folder, 'notes.txt'), 'mine\n')
        for command in ('close', 'discard'):
            for profile in (self.profile, globs):
                code, _, err = self.wb(command, 'late', profile=profile)
                self.assertEqual(code, 1, err)
                self.assertIn('  - notes.txt', err)
                self.assertTrue(os.path.isfile(os.path.join(folder, 'notes.txt')))
        os.rename(os.path.join(folder, 'notes.txt'), os.path.join(folder, 'run.log'))
        self.ok('close', 'late', profile=globs)
        self.assertFalse(os.path.exists(folder))
        elsewhere = os.path.join(self.base, 'elsewhere')
        os.makedirs(elsewhere)
        os.symlink(elsewhere, folder)
        for command in ('close', 'discard'):
            code, _, err = self.wb(command, 'late')
            self.assertEqual(code, 1, err)
            self.assertIn('is a link, not a work folder', err)
        self.assertTrue(os.path.islink(folder) and os.path.isdir(elsewhere))


class AgentTest(SafeCase):
    """The agent's line of a commit and the owner of a path."""

    VARIABLE = 'BILLING_API_TEST_AGENT'

    def test_agent_env(self):
        """agent_env: the variable set, no session: the line last after a blank one, in a transition, a step record
        and merged in a work branch; not set or empty, a session given: no line."""
        done = helpers.index(self.data, 'set', 'request:sample',
                             'steps=[{"id": "s1", "status": "to-do"}, {"id": "s2", "status": "to-do"}]')  # fmt: skip
        self.assertEqual(done.returncode, 0, done.stderr)
        git(self.root, 'commit', '-q', '-am', 'chore: the steps')
        git(self.root, 'push', '-q', 'origin', 'developer')
        words = {'statuses': ['to-do', 'doing', 'done'], 'unit': 'stage', 'merge': '/merge', 'stepless': []}
        profile = self.write_profile('agent.json', agent_env=self.VARIABLE, steps=words)
        agent, person = {**os.environ, self.VARIABLE: '1'}, {**os.environ, self.VARIABLE: ''}
        self.ok('open', 'feat/sample', '--request', 'sample', profile=profile, env=agent)
        path = self.path_of('sample')
        message = git(path, 'log', '-1', '--format=%B')
        self.assertTrue(message.startswith('chore(requests): start sample'), message)
        self.assertTrue(message.endswith(f'\n\n{MARKER}'), message)
        for command, step in (('start', 's1'), ('done', 's1'), ('start', 's2')):
            if command == 'done':
                self.commit(path, 'invoice.txt', 'total\n')
            out = self.ok('step', command, 'sample', profile=profile, env=agent)
            self.assertIn(f'chore(requests): step {step} of sample: ', out)
            self.assertTrue(git(path, 'log', '-1', '--format=%B').endswith(f'\n\n{MARKER}'))
        self.commit(path, 'tax.txt', 'tax\n')
        self.ok('step', 'done', 'sample', profile=profile, env=person, session='s-1')
        self.assertNotIn(MARKER, git(path, 'log', '-1', '--format=%B'))
        self.ok('merged', 'sample', profile=profile, env=agent)
        self.assertTrue(git(path, 'log', '-1', '--format=%B').endswith(f'\n\n{MARKER}'))
        self.ok('drop', 'other', profile=profile, env=person, session='s-1')
        self.assertNotIn(MARKER, git(self.origin, 'log', '-1', '--format=%B', 'docs/drop-other'))
        code, _, err = self.wb('status', profile=self.write_profile('bad.json', agent_env=7))
        self.assertEqual(code, 2, err)

    def test_a_reopen_keeps_the_owner(self):
        """Reopened with no session, s-one stays; reopened by s-two, s-two."""
        self.ok('open', BRANCH, session='s-one')
        self.ok('open', BRANCH)
        self.assertIn('owner=s-one', self.ok('status', 'invoice-total'))
        self.ok('open', BRANCH, session='s-two')
        self.assertIn('owner=s-two', self.ok('status', 'invoice-total'))


class AnswersTest(SafeCase):
    """The exit codes and what each answer names."""

    def test_a_data_root_in_no_repository(self):
        """start, drop, archive and open --request on a data root that is no git repository: exit 1, naming it, the
        dry run too; open refuses before any path opens: no clone, no branch pushed."""
        plain = os.path.join(self.base, 'acme-plain')
        os.makedirs(plain)
        self.add_requests(plain)
        profile = self.write_profile('plain.json', data_root={'in': 'own', 'repository': '../acme-plain', 'path': '.',
                                                              'branch': 'developer', 'remote': 'origin'})  # fmt: skip
        for words in (('start', 'sample'), ('drop', 'other'), ('archive',), ('open', 'feat/sample', '--request',
                                                                            'sample')):  # fmt: skip
            for dry_run in (False, True):
                code, out, err = self.wb(*words, profile=profile, dry_run=dry_run)
                self.assertEqual(code, 1, (words, err))
                self.assertTrue(err.startswith(f'refused: {plain} is not a git repo: the request cannot move ('), err)
                self.assertTrue(err.strip().endswith('; nothing was changed'), err)
                self.assertEqual(out, '')
                self.assertFalse(os.path.exists(os.path.join(self.works, 'sample')))
                self.assertEqual(self.on_remote('feat/sample'), '')

    def test_a_readme_is_no_request(self):
        """start README, with or without .md: exit 2."""
        for name in ('README', 'README.md', 'request:README'):
            code, _, err = self.wb('start', name)
            self.assertEqual(code, 2, err)
            self.assertIn('a request is given by its name, never README', err)

    def test_a_remote_away_says_where_the_commit_stays(self):
        """push, and the push of the hook after a commit, with the remote away: the branch that stays and how to push
        it again."""
        self.ok('open', BRANCH)
        path = self.path_of()
        os.rename(self.origin, f'{self.origin}.away')
        self.commit(path, 'invoice.txt', 'total\n')
        code, _, err = self.wb('push', 'invoice-total')
        self.assertEqual(code, 1)
        self.assertIn('the remote origin cannot be read: nothing pushed', err)
        self.assertIn(f'NOT pushed: {BRANCH} stays only in this path', err)
        self.assertIn(f'git -C {path} push origin HEAD:refs/heads/{BRANCH}', err)

    def test_merged_names_the_path_and_the_work(self):
        """merged refused for a change not committed names the path; for a sha the base lacks, on a data root of its
        own, the work."""
        self.started('sample')
        self.ok('open', 'feat/sample', '--request', 'sample')
        path = self.path_of('sample')
        self.write(os.path.join(path, 'draft.txt'), 'x\n')
        code, _, err = self.wb('merged', 'sample')
        self.assertEqual(code, 1)
        self.assertIn(f'{path} has changes not committed', err)
        os.remove(os.path.join(path, 'draft.txt'))
        code, _, err = self.wb('merged', 'sample', '--request', 'nope')
        self.assertEqual(code, 1)
        self.assertIn(f'request:nope in {path}: ', err)
        index = os.path.join(path, 'data', 'requests', 'index.json')
        os.rename(index, os.path.join(self.base, 'index.json'))
        code, _, err = self.wb('merged', 'sample')
        self.assertEqual(code, 1)
        self.assertIn(f'{path} has no index of requests/ (requests/index.json): nothing to move', err)
        os.rename(os.path.join(self.base, 'index.json'), index)
        sha = self.commit(path, 'invoice.txt', 'total\n')
        own = os.path.join(self.base, 'acme-data')
        git(self.base, 'init', '-q', '-b', 'main', own)
        self.add_requests(own)
        git(own, 'add', '-A')
        git(own, 'commit', '-q', '-m', 'chore: the requests')
        profile = self.write_profile('own.json', data_root={'in': 'own', 'repository': '../acme-data', 'path': '.',
                                                            'branch': 'main', 'remote': None})  # fmt: skip
        code, _, err = self.wb('merged', 'sample', '--request', 'sample', '--sha', sha, profile=profile)
        self.assertEqual(code, 1)
        self.assertIn(f'the work sample ({path}): developer does not hold {sha[:12]} yet: ', err)


class MarkerTest(helpers.RepoCase):
    """The agent's line as the tests above write it is the package's own."""

    def test_the_marker(self):
        """MARKER is transition.MARKER."""
        self.assertEqual(MARKER, transition.MARKER)
