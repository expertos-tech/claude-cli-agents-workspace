"""Unit tests of scripts/work-branch.py, in-process so the coverage gate measures it: the entry's arguments, its
dispatch and exit codes, the layout of a profile and the helpers of the places and of the data root.

git, the git flow and every subprocess are stood in for (workbranch_fake.EntryCase), so they run where git, bash and
docker are not installed; the folders are real, under a temporary root. The commands themselves are
test_work_branch_commands.py. Names are invented (billing-api, example.com).
"""

import json
import os
import subprocess
import unittest
from unittest import mock

import workbranch_fake as fake
from workbranch import common, link


class TestMain(fake.EntryCase):
    """main: the help, --root and --profile, the commands, the exit codes 0, 1 and 2."""

    def test_help(self):
        """--help prints the usage, exit 0; no argument, the usage on stderr, exit 2."""
        code, out, _ = self.call(self.wb.main, ['--help'])
        self.assertEqual(code, 0)
        self.assertIn('Usage: python3 -I -B scripts/work-branch.py', out)
        code, _, err = self.call(self.wb.main, [])
        self.assertEqual(code, 2)
        self.assertIn('Usage:', err)
        self.assertEqual(self.main('help')[0], 0)
        with mock.patch.object(self.wb.sys, 'argv', ['work-branch.py', '-h']):
            self.assertEqual(self.call(self.wb.main)[0], 0)

    def test_root_and_profile_are_required(self):
        """Missing, or without a value: exit 2."""
        code, _, err = self.call(self.wb.main, ['--root'])
        self.assertEqual(code, 2)
        self.assertIn('--root needs a value', err)
        code, _, err = self.call(self.wb.main, ['--root', self.root, 'status'])
        self.assertEqual(code, 2)
        self.assertIn('are required', err)
        self.assertEqual(self.main()[0], 2)

    def test_unknown_and_out_of_scope_commands(self):
        """A command of aiwp-cmds.sh, or none: exit 2."""
        code, _, err = self.main('promote', 'qa')
        self.assertEqual(code, 2)
        self.assertIn('bash scripts/aiwp-cmds.sh promote', err)
        code, _, err = self.main('frobnicate')
        self.assertEqual(code, 2)
        self.assertIn('unknown command: frobnicate', err)

    def test_dispatch_and_exit_codes(self):
        """Each command reaches its function; Stop, Usage and Refused give 1 or 2."""
        for command in self.wb.COMMANDS:
            with mock.patch.dict(self.wb.COMMANDS, {command: mock.Mock(return_value=0)}):
                self.assertEqual(self.main(command, 'x')[0], 0)
                self.wb.COMMANDS[command].assert_called_once()
        with mock.patch.object(self.wb, 'cmd_stop_check', return_value=0) as stop:
            self.assertEqual(self.main('_stop-check')[0], 0)
        stop.assert_called_once()
        with mock.patch.dict(self.wb.COMMANDS, {'push': mock.Mock(side_effect=common.Usage('bad'))}):
            code, _, err = self.main('push')
        self.assertEqual((code, err.strip()), (2, 'error: bad'))
        with mock.patch.dict(self.wb.COMMANDS, {'push': mock.Mock(side_effect=common.Refused('refused: no'))}):
            code, _, err = self.main('push')
        self.assertEqual((code, err.strip()), (1, 'refused: no'))
        with mock.patch.dict(self.wb.COMMANDS, {'push': mock.Mock(side_effect=self.wb.Stop(1))}):
            self.assertEqual(self.main('push')[0], 1)

    def test_a_bad_profile_is_a_usage_error(self):
        """A root or profile that cannot be read: exit 2."""
        code, _, err = self.call(self.wb.main, ['--root', os.path.join(self.root, 'gone'), '--profile',
                                                self.profile_path, 'status'])  # fmt: skip
        self.assertEqual(code, 2)
        self.assertIn('--root is no folder', err)


class TestLayout(fake.EntryCase):
    """Layout: the profile's places as absolute paths."""

    def write_profile(self, data):
        """Writes the profile file; returns its path."""
        path = os.path.join(self.root, 'other.json')
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(data if isinstance(data, str) else json.dumps(data))
        return path

    def test_the_places(self):
        """Paths, labels, the entry's argv, the prefixes."""
        layout = self.layout
        self.assertEqual(layout.works, self.works)
        self.assertEqual(layout.data_repo, self.data)
        self.assertEqual(layout.label(), 'custom/')
        self.assertEqual(layout.doing_prefix(), 'custom/requests/doing')
        self.assertEqual(layout.data_prefix(), '')
        self.assertEqual(layout.rel(self.source), 'projects/billing-api')
        self.assertEqual(layout.entry('hook')[-5:], ['--root', self.root, '--profile', self.profile_path, 'hook'])
        self.assertIsNotNone(layout.scripts['agent_copy'])
        data = fake.profile()
        data['data'] = dict(data['data'], own_repository=False)
        data['scripts'] = dict(data['scripts'], agent_copy=None)
        data['playgrounds'] = None
        layout = self.wb.Layout(self.root, self.write_profile(data))
        self.assertEqual(layout.data_repo, self.root)
        self.assertEqual(layout.data_prefix(), 'custom/')
        self.assertIsNone(layout.scripts['agent_copy'])
        self.assertIsNone(layout.playgrounds)

    def test_a_profile_that_is_not_one(self):
        """Unreadable, a key missing, a place outside the root, a clean mode unknown."""
        with self.assertRaisesRegex(common.Usage, 'cannot be read as JSON'):
            self.wb.Layout(self.root, self.write_profile('{'))
        with self.assertRaisesRegex(common.Usage, 'is not a profile'):
            self.wb.Layout(self.root, self.write_profile({'name': 'x'}))
        with self.assertRaisesRegex(common.Usage, 'relative to the root'):
            self.wb.Layout(self.root, self.write_profile(fake.profile(works='/etc')))
        with self.assertRaisesRegex(common.Usage, 'relative to the root'):
            self.wb.Layout(self.root, self.write_profile(fake.profile(works='a/../..')))
        data = fake.profile()
        data['data'] = dict(data['data'], clean='all')
        with self.assertRaisesRegex(common.Usage, 'data.clean'):
            self.wb.Layout(self.root, self.write_profile(data))


class TestEnvironment(fake.EntryCase):
    """session_id, locks and agent from the environment and the git flow."""

    def test_session_and_agent(self):
        """A safe session id only; agent when CLAUDECODE is set."""
        self.assertIsNone(self.wb.session_id())
        os.environ['CLAUDE_CODE_SESSION_ID'] = 'abc-123'
        self.assertEqual(self.wb.session_id(), 'abc-123')
        os.environ['CLAUDE_CODE_SESSION_ID'] = '../etc'
        self.assertIsNone(self.wb.session_id())
        self.assertFalse(self.wb.agent())
        os.environ['CLAUDECODE'] = '1'
        self.assertTrue(self.wb.agent())

    def test_locks(self):
        """The environment, or the git flow's session: only its "no session" (exit 1) releases them."""
        self.flow.on('session', code=1)
        self.assertFalse(self.wb.locks(self.layout))
        self.flow.on('session', code=0)
        self.assertTrue(self.wb.locks(self.layout))
        self.flow.on('session', code=1)
        os.environ['CLAUDECODE'] = '1'
        self.assertTrue(self.wb.locks(self.layout))


class TestScripts(fake.EntryCase):
    """flow_out, index, driver, push_data: the product scripts the entry calls."""

    def test_index_and_driver(self):
        """index.py on the data root; the shell function through bash, captured or not."""
        self.answer('show', out='{}')
        self.assertEqual(self.wb.index(self.layout, 'show', 'x').stdout, '{}')
        self.assertEqual(self.ran('show')[0][-4:], ['--root', self.data, 'show', 'x'])
        self.answer('index_push', code=0, out='said')
        self.assertEqual(self.wb.driver(self.layout, 'index_push', 'a'), (0, 'said'))
        self.assertEqual(self.wb.driver(self.layout, 'index_push', 'a', capture=False), (0, ''))
        self.assertEqual(self.wb.flow_out(self.layout, 'type', 'x'), (0, '', ''))

    def test_push_data(self):
        """The data root's repository pushed with the commits of the run; none when it is no repository."""
        self.call(self.wb.push_data, self.layout, ['sha1'])
        self.assertEqual(self.ran('index_push')[0][-2:], ['custom/', 'sha1'])
        data = fake.profile()
        data['data'] = dict(data['data'], own_repository=False)
        path = os.path.join(self.root, 'p2.json')
        with open(path, 'w', encoding='utf-8') as handle:
            json.dump(data, handle)
        layout = self.wb.Layout(self.root, path)
        self.runs.clear()
        self.call(self.wb.push_data, layout)
        self.assertEqual(self.ran('index_push'), [])
        os.makedirs(os.path.join(self.root, '.git'))
        self.call(self.wb.push_data, layout)
        self.assertEqual(len(self.ran('index_push')), 1)


class TestPlaces(fake.EntryCase):
    """source_of, clone_path and the work folders."""

    def top(self, path):
        """The fake git answers path as its own top."""
        self.git.on('rev-parse', '--show-toplevel', out=path + '\n', path=path)

    def test_source_of_a_project(self):
        """A folder of projects at any depth; its clone name joins the parts with --."""
        nested = os.path.join(self.projects, 'acme', 'billing-api')
        os.makedirs(nested)
        self.top(self.source)
        self.top(nested)
        self.assertEqual(self.wb.source_of(self.layout, 'billing-api/'), (self.source, 'billing-api', 'billing-api'))
        self.assertEqual(self.wb.source_of(self.layout, 'acme/billing-api')[1], 'acme--billing-api')

    def test_source_of_refusals(self):
        """Absolute, .., empty, missing, the projects folder itself, not the top of a repository."""
        self.assertIn('is a folder relative to projects/', self.stops(2, self.wb.source_of, self.layout, '/etc'))
        self.stops(2, self.wb.source_of, self.layout, '../x')
        self.stops(2, self.wb.source_of, self.layout, '')
        self.assertIn('repo not found', self.stops(1, self.wb.source_of, self.layout, 'missing'))
        self.stops(2, self.wb.source_of, self.layout, '.')
        self.assertIn('not the root of a git repo', self.stops(1, self.wb.source_of, self.layout, 'billing-api'))

    def test_source_of_the_data_root_and_own_folders(self):
        """The data root's repository by its name; a POC of its own; '.' for a single repository."""
        self.top(self.data)
        self.assertEqual(self.wb.source_of(self.layout, 'custom'), (self.data, 'custom', 'custom'))
        poc = os.path.join(self.data, 'pocs', 'scanner')
        self.assertIn('not found', self.stops(1, self.wb.source_of, self.layout, 'custom/pocs/scanner'))
        os.makedirs(poc)
        self.assertIn('not a repository of its own', self.stops(1, self.wb.source_of, self.layout,
                                                                 'custom/pocs/scanner'))  # fmt: skip
        os.makedirs(os.path.join(poc, '.git'))
        self.top(poc)
        self.assertEqual(self.wb.source_of(self.layout, 'custom/pocs/scanner')[1], 'custom--pocs--scanner')
        self.layout.single = '.'
        self.top(self.root)
        self.assertEqual(self.wb.source_of(self.layout, '.')[1], os.path.basename(self.root))

    def test_source_of_a_link_out_of_projects(self):
        """A project folder that is a link elsewhere: its name from the argument's parts."""
        elsewhere = os.path.join(self.root, 'elsewhere')
        os.makedirs(elsewhere)
        os.symlink(elsewhere, os.path.join(self.projects, 'linked'))
        self.top(elsewhere)
        self.assertEqual(self.wb.source_of(self.layout, './linked')[1], 'linked')

    def test_clone_path(self):
        """Absolute, relative to the root, or <work>/<clone>; refused elsewhere or when it is no clone."""
        clone = self.clone()
        self.assertEqual(self.wb.clone_path(self.layout, '2026-12-10-total/billing-api'), clone)
        self.assertEqual(self.wb.clone_path(self.layout, '.work/clones/2026-12-10-total/billing-api'), clone)
        self.assertEqual(self.wb.clone_path(self.layout, clone), clone)
        self.assertIn('not found', self.stops(1, self.wb.clone_path, self.layout, 'gone/x'))
        self.assertIn('is not a clone under', self.stops(1, self.wb.clone_path, self.layout, '2026-12-10-total'))
        os.makedirs(os.path.join(self.works, '2026-12-10-total', 'plain'))
        self.assertIn('not a clone', self.stops(1, self.wb.clone_path, self.layout, '2026-12-10-total/plain'))

    def test_work_folders_and_clones(self):
        """The works and their clones; none without the works folder."""
        clone = self.clone()
        os.makedirs(os.path.join(self.works, '2026-12-10-total', 'notes'))
        fake.write(os.path.join(self.works, 'a-file'))
        self.assertEqual(self.wb.work_folders(self.layout), [os.path.dirname(clone)])
        self.assertEqual(self.wb.branch_paths(self.layout), [clone])
        self.layout.works = os.path.join(self.root, 'none')
        self.assertEqual(self.wb.work_folders(self.layout), [])

    def test_records(self):
        """read_record None for no work branch; old_key reads aiwp.<key>."""
        clone = self.clone(base='developer')
        self.assertEqual(self.wb.read_record(clone)['base'], 'developer')
        self.git.on('for-each-ref', code=128, path='/none')
        self.assertIsNone(self.wb.read_record('/none'))
        self.assertIsNone(self.wb.old_key(clone, 'source'))
        self.git.config[clone]['aiwp.source'] = self.source
        self.assertEqual(self.wb.old_key(clone, 'source'), self.source)
        link.record(os.path.dirname(clone), 'custom/requests/doing/total.md')
        self.assertEqual(
            self.wb.recorded_request(self.layout, os.path.dirname(clone)), 'custom/requests/doing/total.md'
        )


class TestDataRoot(fake.EntryCase):
    """The data root's repository: its branch, the checks of its files, the request entry."""

    def setUp(self):
        """The data root is the top of its repository."""
        super().setUp()
        self.git.on('rev-parse', '--show-toplevel', out=self.data + '\n')

    def test_data_branch(self):
        """The profile's, else the one checked out; none: stop 1."""
        self.git.on('symbolic-ref', out='developer\n')
        self.assertEqual(self.wb.data_branch(self.layout), 'developer')
        self.layout.data_branch = 'main'
        self.assertEqual(self.wb.data_branch(self.layout), 'main')
        self.layout.data_branch = None
        self.git.on('symbolic-ref', code=1)
        self.assertIn('is not on a branch', self.stops(1, self.wb.data_branch, self.layout))

    def test_require_index(self):
        """A repository and the index scripts."""
        self.wb.require_index(self.layout)
        os.remove(self.layout.scripts['index_driver'])
        self.assertIn('index-driver.sh not found', self.stops(1, self.wb.require_index, self.layout))
        os.remove(self.layout.scripts['index'])
        self.assertIn('index.py not found', self.stops(1, self.wb.require_index, self.layout))
        self.git.on('rev-parse', '--show-toplevel', code=128)
        self.assertIn('is not a git repo', self.stops(1, self.wb.require_index, self.layout))

    def test_files_of_the_data_root(self):
        """porcelain, tracked, clean_file, require_clean and require_committed."""
        self.git.on('status', out=' M requests/index.json\n')
        self.assertIn('another session', self.stops(1, self.wb.require_clean, self.layout, 'requests/index.json'))
        self.assertEqual(self.git.called('status')[-1][-1], 'requests/index.json')
        self.assertIn('has changes not committed', self.stops(1, self.wb.require_committed, self.layout, 'a.md'))
        self.git.on('status', out='')
        self.wb.require_clean(self.layout, 'x')
        self.wb.require_committed(self.layout, 'a.md')
        self.assertTrue(self.wb.clean_file(self.layout, 'a.md'))
        self.git.on('ls-files', code=1)
        self.assertIn('is not committed', self.stops(1, self.wb.require_committed, self.layout, 'a.md'))
        self.git.on('rev-parse', '--show-toplevel', code=128)
        self.stops(1, self.wb.require_clean, self.layout, 'x')
        self.stops(1, self.wb.require_committed, self.layout, 'x')

    def test_request_entry(self):
        """The status and path; a name the index lacks, an index it cannot read, an entry with no fields."""
        self.answer('show', out=json.dumps({'item': {'status': 'to-do', 'path': 'custom/requests/to-do/a.md'}}))
        self.assertEqual(self.wb.request_entry(self.layout, 'a', 'after'), ('to-do', 'custom/requests/to-do/a.md'))
        self.answer('show', code=2, err='error: no request:a')
        self.assertIn('request not found in the index of custom/: a (no request:a); after',
                      self.stops(1, self.wb.request_entry, self.layout, 'a', 'after'))  # fmt: skip
        self.answer('show', code=1, err='refused: broken')
        self.assertIn('cannot be read: broken', self.stops(1, self.wb.request_entry, self.layout, 'a', 'after'))
        self.answer('show', out='{}')
        self.assertIn('gave no entry', self.stops(1, self.wb.request_entry, self.layout, 'a', 'after'))


class TestScan(fake.EntryCase):
    """scan_files: the secret scan of files of the data root, through validate.sh once docker answers."""

    def setUp(self):
        """docker found."""
        super().setUp()
        patcher = mock.patch.object(self.wb.shutil, 'which', return_value='/usr/bin/docker')
        self.which = patcher.start()
        self.addCleanup(patcher.stop)

    def test_docker_must_answer(self):
        """No docker, docker info failing or not starting: not run."""
        self.which.return_value = None
        self.assertEqual(self.wb.scan_files(self.layout, ['a.md']), (2, 'Docker did not respond'))
        self.which.return_value = '/usr/bin/docker'
        self.answer('info', code=1)
        self.assertEqual(self.wb.scan_files(self.layout, ['a.md'])[0], 2)
        self.answer('info', result=OSError('no'))
        self.assertEqual(self.wb.scan_files(self.layout, ['a.md'])[0], 2)

    def test_the_outcomes(self):
        """Clean, a secret (a finding printed), exit 1 with no finding, validate.sh not running; the list removed."""

        def check_listing(argv, **kwargs):
            """The listing holds the files under the data root."""
            with open(argv[-1], encoding='utf-8') as handle:
                self.assertEqual(handle.read(), 'custom/requests/to-do/a.md\n')
            return fake.completed(0)

        self.answer('--only', result=check_listing)
        self.assertEqual(self.wb.scan_files(self.layout, ['requests/to-do/a.md']), (0, ''))
        self.assertEqual(os.listdir(os.path.join(self.root, 'tmp')), [])
        self.answer('--only', code=1, out='\x1b[31mFinding: key\x1b[0m')
        result, _, err = self.call(self.wb.scan_files, self.layout, ['a.md'])
        self.assertEqual(result, (1, ''))
        self.assertIn('Finding: key', err)
        self.answer('--only', code=1, out='broken')
        self.assertEqual(self.call(self.wb.scan_files, self.layout, ['a.md'])[0][0], 2)
        self.answer('--only', result=subprocess.TimeoutExpired('bash', 1))
        self.assertIn('validate.sh did not run', self.wb.scan_files(self.layout, ['a.md'])[1])


class TestPending(fake.EntryCase):
    """pending_request, commit_pending, transition_commit and move_request: the commits of the data root."""

    def setUp(self):
        """The data root a repository; a request file on disk."""
        super().setUp()
        self.git.on('rev-parse', '--show-toplevel', out=self.data + '\n')
        fake.write(os.path.join(self.data, 'requests', 'to-do', 'total.md'), '# total\n')
        self.git.on('hash-object', out='blob1')

    def test_pending_request(self):
        """Committed: '-'; ignored, a secret, a scan not run, a probe refused: stop 1; else the blobs."""
        self.assertEqual(self.wb.pending_request(self.layout, 'total', 'after'), '-')
        self.git.on('status', out='?? requests/to-do/total.md\n')
        self.git.on('check-ignore', code=0)
        self.assertIn('is ignored by git', self.stops(1, self.wb.pending_request, self.layout, 'total', 'after'))
        self.git.on('check-ignore', code=1)
        with mock.patch.object(self.wb, 'scan_files', return_value=(1, '')):
            self.assertIn('holds a secret', self.stops(1, self.wb.pending_request, self.layout, 'total', 'after'))
        with mock.patch.object(self.wb, 'scan_files', return_value=(2, 'Docker did not respond')):
            self.assertIn('did not run (Docker', self.stops(1, self.wb.pending_request, self.layout, 'total', 'a'))
        with mock.patch.object(self.wb, 'scan_files', return_value=(0, '')) as scan:
            self.answer('index_commit_object', code=1, err='other entries')
            self.assertIn('cannot be committed as request:total alone',
                          self.stops(1, self.wb.pending_request, self.layout, 'total', 'a'))  # fmt: skip
            self.assertEqual(scan.call_args.args[1], ['requests/to-do/total.md', 'requests/index.json'])
            self.answer('index_commit_object', code=0)
            self.git.on('cat-file', '-e', code=0)
            self.assertEqual(self.wb.pending_request(self.layout, 'total', 'a'), 'blob1,blob1')
        self.assertIn('request:total --edited', self.ran('index_commit_object')[-1])

    def test_commit_pending(self):
        """Blobs changed after the scan, a refused commit: stop 1; else committed, its sha kept."""
        own = []
        self.assertIn('changed after the secret scan', self.stops(1, self.wb.commit_pending, self.layout, own,
                                                                  'total', 'other', 'line', 'a'))  # fmt: skip
        self.answer('index_commit', code=1)
        self.assertIn('was refused', self.stops(1, self.wb.commit_pending, self.layout, own, 'total', 'blob1,blob1',
                                                'line', 'a'))  # fmt: skip
        os.environ['CLAUDECODE'] = '1'
        self.answer('index_commit', code=0, out='x\nsha1\n')
        self.git.on('rev-parse', '--short', out='sha1')
        _, out, _ = self.call(self.wb.commit_pending, self.layout, own, 'total', 'blob1,blob1', 'line', 'a')
        self.assertEqual(own, ['sha1'])
        self.assertIn('committed in custom/: sha1 chore(requests): add total', out)
        self.assertIn('[#automatic-agent-commit]', self.ran('index_commit')[-1][9])

    def test_transition_commit(self):
        """On the tip of the data branch, the profile's clean mode; None for nothing to move."""
        self.layout.data_branch = 'developer'
        with mock.patch.object(self.wb.transition, 'commit', return_value=None) as commit:
            self.assertIsNone(self.wb.transition_commit(self.layout, [], 't', 'b', lambda move: None))
        self.assertEqual(commit.call_args.kwargs['on'], 'head')
        self.assertEqual(commit.call_args.kwargs['clean'], 'own')
        own = []
        self.git.on('rev-parse', '--short', out='abc')
        with mock.patch.object(self.wb.transition, 'commit', return_value={'sha': 'abc1', 'title': 't'}):
            result, out, _ = self.call(self.wb.transition_commit, self.layout, own, 't', 'b', lambda move: None)
        self.assertEqual((result, own), ('abc1', ['abc1']))
        self.assertIn('committed in custom/: abc t', out)

    def test_move_request(self):
        """The index move inside one transition commit; refused by index.py or the commit: stop 1."""
        self.layout.data_branch = 'developer'

        def commit(*args, **kwargs):
            """Runs the operation as transition.commit would."""
            move = self.wb.transition.Move(args[4])
            args[5](move)
            self.moved = move
            return {'sha': 's', 'title': move.title}

        with mock.patch.object(self.wb.transition, 'commit', side_effect=commit):
            self.call(self.wb.move_request, self.layout, [], 'total', 'to-do', 'doing', 't', 'b', 'after')
        self.assertEqual(self.moved.shape, ['request:total', '--to', 'doing'])
        self.answer('move', code=1, err='refused: not eligible')
        with mock.patch.object(self.wb.transition, 'commit', side_effect=commit):
            err = self.stops(1, self.wb.move_request, self.layout, [], 'total', 'to-do', 'doing', 't', 'b', 'after')
        self.assertIn('index move total doing refused: not eligible', err)
        with mock.patch.object(self.wb.transition, 'commit', side_effect=common.Refused('t: rolled back')):
            err = self.stops(1, self.wb.move_request, self.layout, [], 'total', 'to-do', 'doing', 't', 'b', 'after')
        self.assertIn('the commit of the move of request:total to doing was refused (above); after', err)
        self.git.on('status', out=' M requests/index.json\n')
        self.assertIn('another session', self.stops(1, self.wb.move_request, self.layout, [], 'total', 'to-do',
                                                    'doing', 't', 'b', 'after'))  # fmt: skip


class TestResolveRequest(fake.EntryCase):
    """resolve_request: the --request of open, every refusal before anything is created."""

    def setUp(self):
        """The data root a repository; the index answers request:total in to-do and eligible."""
        super().setUp()
        self.git.on('rev-parse', '--show-toplevel', out=self.data + '\n')
        self.folder = os.path.join(self.works, '2026-12-10-total')
        self.status('to-do')

    def status(self, status):
        """The index gives request:total this status."""
        path = f'custom/requests/{status}/total.md'
        self.answer('show', out=json.dumps({'item': {'status': status, 'path': path}}))

    def resolve(self, given):
        """resolve_request of given for the work folder."""
        return self.call(self.wb.resolve_request, self.layout, given, self.folder)

    def test_pending_and_doing(self):
        """A request of to-do (its file path too), or one in doing."""
        with mock.patch.object(self.wb, 'pending_request', return_value='-'):
            self.assertEqual(self.resolve('request:total.md')[0], ('pending', 'total', '-'))
            self.assertEqual(self.resolve('./custom/requests/to-do/total.md')[0], ('pending', 'total', '-'))
            self.assertEqual(self.resolve(f'{self.root}/custom/requests/to-do/total.md')[0][0], 'pending')
        self.status('doing')
        self.assertEqual(self.resolve('total')[0], ('doing', 'total', '-'))

    def test_refusals(self):
        """A path elsewhere, no name, another status folder, a doing file, not eligible, merged, archived, linked."""
        self.assertEqual(self.resolve('docs/total.md')[0], 2)
        self.assertEqual(self.resolve('request:../x')[0], 2)
        code, _, err = self.resolve('custom/requests/doing/total.md')
        self.assertEqual(code, 1)
        self.assertIn('is to-do', err)
        fake.write(os.path.join(self.data, 'requests', 'doing', 'total.md'))
        self.assertIn('is in progress', self.resolve('total')[2])
        os.remove(os.path.join(self.data, 'requests', 'doing', 'total.md'))
        self.answer('eligible', code=1, out='blocked: after billing\n')
        self.assertIn('blocked: after billing; nothing was created', self.resolve('total')[2])
        self.answer('eligible', code=1)
        self.assertIn('not eligible', self.resolve('total')[2])
        self.status('qa')
        self.assertIn('was merged', self.resolve('total')[2])
        self.status('dropped')
        self.assertIn('in the archive', self.resolve('total')[2])
        self.status('doing')
        os.makedirs(os.path.join(self.works, '2026-12-10-other'))
        link.record(os.path.join(self.works, '2026-12-10-other'), 'custom/requests/doing/total.md')
        os.chdir(self.root)
        code, _, err = self.resolve('total')
        self.assertEqual(code, 1)
        self.assertIn('is in progress in', err)


class TestOpenHelpers(fake.EntryCase):
    """require_start_source, write_record, reopen, the notes and start_line."""

    def test_require_start_source(self):
        """A version start needs the base on the remote (or locally with no remote)."""
        self.git.on('remote', 'get-url', out='https://example.com/billing-api.git')
        self.git.on('ls-remote', out=f'{fake.SHA_A}\trefs/heads/main\n')
        self.wb.require_start_source(self.layout, 'billing-api', self.source, 'main', 'fix-qa/')
        self.git.on('ls-remote', out='')
        self.assertIn(
            'has no main on its remote',
            self.stops(1, self.wb.require_start_source, self.layout, 'billing-api', self.source, 'main', 'fix-qa/'),
        )
        self.git.on('ls-remote', code=128)
        self.assertIn('could not read the remote', self.stops(1, self.wb.require_start_source, self.layout, 'r',
                                                               self.source, 'main', 'k'))  # fmt: skip
        self.git.on('remote', 'get-url', out='')
        self.git.on('rev-parse', out=fake.SHA_A)
        self.wb.require_start_source(self.layout, 'r', self.source, 'main', 'k')
        self.git.on('rev-parse', code=1)
        self.assertIn('has no main:', self.stops(1, self.wb.require_start_source, self.layout, 'r', self.source,
                                                  'main', 'k'))  # fmt: skip

    def test_write_record(self):
        """The record, the hooks and the driver; the session only when there is one."""
        clone = self.clone()
        with mock.patch.object(self.wb.hooks, 'install') as install, \
                mock.patch.object(self.wb.life, 'configure_index_driver') as driver:  # fmt: skip
            self.wb.write_record(self.layout, clone, self.source, 'project', 'developer', None)
            self.wb.write_record(self.layout, clone, self.source, 'project', 'developer', 's-1')
        store = self.git.config[clone]
        self.assertEqual(store['branch.feat/total.base'], 'developer')
        self.assertEqual(store['branch.feat/total.session'], 's-1')
        self.assertIn('_scan-secrets', store['branch.feat/total.scanner'])
        self.assertEqual(install.call_args.args[1][-1], 'hook')
        self.assertEqual(driver.call_count, 2)

    def reopen(self, clone, branch='feat/total'):
        """reopen of the clone for billing-api: (code or None, stdout, stderr)."""
        with mock.patch.object(self.wb, 'write_record') as write:
            result = self.call(self.wb.reopen, self.layout, clone, self.source, 'billing-api', branch, 'project',
                               '2026-12-10-total', 'billing-api')  # fmt: skip
        self.written = write
        return result

    def test_reopen(self):
        """Its record written anew; another repo's or another branch refused; an old clone's branches tidied."""
        clone = self.clone(base='developer', source=self.source)
        code, out, _ = self.reopen(clone)
        self.assertIsNone(code)
        self.assertIn('(already open)', out)
        self.assertEqual(self.written.call_args.args[4], 'developer')
        self.assertIn('is open already on feat/total, not feat/other', self.reopen(clone, 'feat/other')[2])
        self.git.config[clone]['branch.feat/total.source'] = self.root
        self.assertIn('is not a clone of billing-api', self.reopen(clone)[2])
        with mock.patch.object(self.wb, 'write_record', side_effect=common.Refused('no hooks')):
            self.git.config[clone]['branch.feat/total.source'] = self.source
            self.assertEqual(self.call(self.wb.reopen, self.layout, clone, self.source, 'billing-api', 'feat/total',
                                       'project', 'w', 'n')[0], 1)  # fmt: skip

    def test_reopen_an_old_clone(self):
        """No record: the source by its URL, the branch and base of aiwp.*; other branches deleted, or refused."""
        clone = self.clone(others=['side'])
        self.git.config[clone].update({'aiwp.branch': 'feat/total'})
        self.git.on('remote', 'get-url', out='https://example.com/b.git')
        self.flow.on('base', out='developer')
        self.git.on('rev-list', out='')
        code, out, _ = self.reopen(clone)
        self.assertIsNone(code)
        self.assertEqual(self.git.called('branch', '-q', '-D'), [('branch', '-q', '-D', 'side')])
        self.assertEqual(self.written.call_args.args[4], 'developer')
        self.git.on('rev-list', out=fake.SHA_A)
        self.assertIn('with commits not on the remote', self.reopen(clone)[2])
        self.git.on('rev-list', out='')
        self.flow.on('base', code=1, why='no base')
        self.assertIn('no base', self.reopen(clone)[2])
        self.git.on('remote', 'get-url', out='')
        self.git.on('remote', 'get-url', out='https://example.com/x.git', path=clone)
        self.assertIn('is not a clone of', self.reopen(clone)[2])

    def test_notes(self):
        """note_output; the state of a project; the tags of an own repository."""
        script = self.layout.scripts['project_state']
        self.assertEqual(self.wb.note_output(None, [], self.root, 1), '')
        self.answer(script, out='said')
        self.assertEqual(self.wb.note_output(script, [], self.root, 1), 'said')
        self.answer(script, result=subprocess.TimeoutExpired('bash', 1))
        self.assertEqual(self.wb.note_output(script, [], self.root, 1), '')
        self.assertEqual(self.wb.state_note(self.layout, self.data), [])
        self.assertEqual(self.wb.state_note(self.layout, self.projects), [])
        cases = {
            'none': 'has no AI-WORKSPACE-PROJECT marker',
            'outdated': 'migrations 0002, 0003 pending',
            'current': 'is up to date',
            'newer': 'newer than the workspace',
            'workspace': "the workspace's own repository",
        }
        for state, part in cases.items():
            fields = ['project', '', '', state, '1.0.0', '1.1.0', '0002,0003', '', '', '', '', 'yes']
            self.answer(script, out='\t'.join(fields) + '\n')
            lines = self.wb.state_note(self.layout, self.source)
            self.assertIn('has a way down pending', lines[0])
            self.assertIn(part, lines[1])
        self.answer(script, out='project\t\t\tunknown\n')
        self.assertEqual(self.wb.state_note(self.layout, self.source), [])
        self.answer(script, out='tool\n')
        self.assertEqual(self.wb.state_note(self.layout, self.source), [])
        tools = self.layout.scripts['custom_repos']
        self.answer(tools, out='missing tag: v1.2.0 of scanner\nok: x\n')
        self.assertEqual(self.wb.tag_note(self.layout, self.source), [])
        self.assertEqual(
            self.wb.tag_note(self.layout, os.path.join(self.data, 'pocs', 'scanner')),
            ['attention: v1.2.0 of scanner, a published version with no tag; the work goes on'],
        )

    def test_start_line(self):
        """Pre-adoption (none for the data root), a tag, a versioned branch with no tag, nothing."""
        start = {'from': 'pre-adoption', 'base': 'main', 'start': fake.SHA_A}
        self.assertIsNone(self.wb.start_line(self.layout, 'custom', 'feat/x', start, False))
        self.assertIn('has no developer', self.wb.start_line(self.layout, 'billing-api', 'feat/x', start, False))
        start['from'] = 'tag=v1.0.0'
        self.assertIn('the last version of main, v1.0.0 (aaaaaaa)', self.wb.start_line(self.layout, 'r', 'b', start,
                                                                                        True))  # fmt: skip
        start['from'] = None
        self.assertIn('no version tag yet', self.wb.start_line(self.layout, 'r', 'b', start, True))
        self.assertIsNone(self.wb.start_line(self.layout, 'r', 'b', start, False))


if __name__ == '__main__':
    unittest.main()
