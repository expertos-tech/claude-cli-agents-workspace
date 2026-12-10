"""Unit tests of the commands of scripts/work-branch.py (open, run, status, push, close, merged, index, drop, archive,
hook, _scan-secrets, _stop-check), in-process so the coverage gate measures them.

The libraries the commands hand their work to (life.open, run.run, push.push, transition.commit...) are patched
where a test is about the command's own decisions; git, the git flow and every subprocess are stood in for
(workbranch_fake.EntryCase), so nothing runs git, bash or docker. Names are invented (billing-api, example.com).
"""

import json
import os
import runpy
import subprocess
import sys
import unittest
from unittest import mock

import workbranch_fake as fake
from workbranch import common, hooks, life, link, push, run, transition

WORK = '2026-12-10-total'


def item(status, kind='request', name='total', **extra):
    """The JSON of index.py show for an item."""
    found = {'kind': kind, 'name': name, 'status': status, 'path': f'custom/{kind}s/{status}/{name}.md'}
    found.update(extra)
    return json.dumps({'item': found})


def runs_operation(result=None):
    """A stand-in of transition.commit that runs the operation on a Move, as the real one does; returns its result,
    or None when the operation found nothing to move."""

    def commit(repo, data_root, branch, remote, title, operation, index_py, **options):
        """Runs the operation; the result of the commit."""
        move = transition.Move(title, options.get('body', ''))
        try:
            operation(move)
        except common.Refused as exc:
            raise common.Refused(f'{title} was refused by the operation: rolled back:\n  {exc}') from exc
        commit.moves.append(move)
        if move.nothing:
            return None
        return result or {'sha': fake.SHA_B, 'title': move.title}

    commit.moves = []
    return commit


class Data(fake.EntryCase):
    """A workspace whose data root is the top of its repository, on developer."""

    def setUp(self):
        """The data root a repository; its branch the profile's."""
        super().setUp()
        self.git.on('rev-parse', '--show-toplevel', out=self.data + '\n')
        self.git.on('symbolic-ref', out='developer\n', path=self.data)


class TestOpen(Data):
    """cmd_open: the arguments, the git flow's checks, each repo opened, the request started."""

    def setUp(self):
        """The git flow gives feat a base; billing-api is a repository with a remote."""
        super().setUp()
        self.flow.on('type', out='feat')
        self.flow.on('base', out='developer')
        self.flow.on('kind', out='project')
        self.git.on('rev-parse', '--show-toplevel', out=self.source + '\n', path=self.source)
        self.git.on('remote', 'get-url', out='https://example.com/billing-api.git')
        self.git.on('ls-remote', out='')
        patcher = mock.patch.object(life, 'open', side_effect=self.opened)
        self.open = patcher.start()
        self.addCleanup(patcher.stop)

    def opened(self, src, url, branch, clone, **options):
        """life.open stand-in: records the clone in the fake git."""
        os.makedirs(os.path.join(clone, '.git'))
        self.git.record(clone, branch, base='developer')
        return {'branch': branch, 'base': 'developer', 'start': fake.SHA_A, 'from': 'tag=v1.0.0', 'resumed': False,
                'pushed': True, 'lines': ['pushed: ' + branch]}  # fmt: skip

    def test_usage(self):
        """Options without values, unknown ones, a bad work, no repo."""
        for args, part in (
            (['--branch'], '--branch needs a value'),
            (['--request', ''], '--request needs a file'),
            (['--frob'], 'unknown option'),
            (['total'], '<work> must be'),
            ([], '<work> must be'),
            ([WORK], 'needs at least one <repo>'),
        ):
            code, _, err = self.main('open', *args)
            self.assertEqual(code, 2, args)
            self.assertIn(part, err)

    def test_the_flow_refuses(self):
        """No type or check-create of the branch: 2; no base: 1; a repo's kind refused: 1."""
        self.flow.on('type', code=1, why='not a branch name')
        self.assertEqual(self.main('open', WORK, 'billing-api')[0], 2)
        self.flow.on('type', out='feat')
        self.flow.on('check-create', code=1, why='locked')
        self.assertEqual(self.main('open', WORK, 'billing-api')[0], 2)
        self.flow.on('check-create', code=0)
        self.flow.on('check-create', '--by', 'open', '--kind', code=1, why='a custom branch')
        code, _, err = self.main('open', WORK, 'billing-api')
        self.assertEqual(code, 1)
        self.assertIn('billing-api: a custom branch; nothing was created', err)
        self.flow.on('check-create', '--by', 'open', '--kind', code=0)
        self.flow.on('base', code=1)
        self.assertEqual(self.main('open', WORK, 'billing-api')[0], 1)

    def test_open_a_new_branch(self):
        """life.open with the remote URL, the entry's hook and scanner; the source recorded; the lines said."""
        code, out, _ = self.main('open', WORK, 'billing-api', '--branch', 'feat/total')
        self.assertEqual(code, 0)
        clone = os.path.join(self.works, WORK, 'billing-api')
        args, options = self.open.call_args
        self.assertEqual(args, (self.source, 'https://example.com/billing-api.git', 'feat/total', clone))
        self.assertEqual(options['hook_command'][-1], 'hook')
        self.assertEqual(options['scanner'][-1], '_scan-secrets')
        self.assertTrue(options['local_start'])
        self.assertEqual(self.git.config[clone]['branch.feat/total.source'], self.source)
        self.assertIn('start: feat/total starts from the last version of developer', out)
        self.assertIn(f'path: .work/clones/{WORK}/billing-api', out)

    def test_open_with_no_remote_or_on_the_remote(self):
        """No remote: pushed to the source itself; the branch there already: refused without --resume."""
        self.git.on('remote', 'get-url', out='')
        code, out, _ = self.main('open', WORK, 'billing-api')
        self.assertEqual(code, 0)
        self.assertIn('has no remote', out)
        self.assertEqual(self.open.call_args.args[1], self.source)
        self.git.on('ls-remote', out=f'{fake.SHA_A}\trefs/heads/feat/other\n')
        code, _, err = self.main('open', '2026-12-10-other', 'billing-api')
        self.assertEqual(code, 1)
        self.assertIn('already exists on the remote', err)
        self.assertEqual(self.main('open', '2026-12-10-other', 'billing-api', '--resume')[0], 0)
        self.assertTrue(self.open.call_args.kwargs['resume'])
        self.git.on('ls-remote', out='')
        code, out, _ = self.main('open', '2026-12-10-third', 'billing-api', '--resume')
        self.assertIn('is not on the remote of billing-api', out)

    def test_open_refused_by_life(self):
        """A refusal of life.open stops 1 naming the repo."""
        self.open.side_effect = common.Refused('could not fetch origin')
        code, _, err = self.main('open', WORK, 'billing-api')
        self.assertEqual(code, 1)
        self.assertIn('billing-api: could not fetch origin', err)

    def test_reopen_and_the_old_name(self):
        """A clone that exists is reopened; one under the source's base name of the same source is reused."""
        with mock.patch.object(self.wb, 'reopen') as reopen:
            self.clone(WORK, 'billing-api')
            self.assertEqual(self.main('open', WORK, 'billing-api')[0], 0)
            reopen.assert_called_once()
            nested = os.path.join(self.projects, 'acme', 'billing-api')
            os.makedirs(nested)
            self.git.on('rev-parse', '--show-toplevel', out=nested + '\n', path=nested)
            self.clone(WORK, 'billing-api', source=nested)
            self.assertEqual(self.main('open', WORK, 'acme/billing-api')[0], 0)
            self.assertEqual(reopen.call_args.args[1], os.path.join(self.works, WORK, 'billing-api'))

    def test_a_versioned_branch_and_one_repo(self):
        """fix-qa/: the base checked on every remote first; a profile with one repository needs no <repo>."""
        self.flow.on('type', out='fix-qa')
        self.flow.on('base', out='qa')
        self.layout.single = 'billing-api'
        with mock.patch.object(self.wb, 'Layout', return_value=self.layout), \
                mock.patch.object(self.wb, 'require_start_source') as start:  # fmt: skip
            code, _, _ = self.main('open', WORK, '--branch', 'fix-qa/total')
        self.assertEqual(code, 0)
        self.assertEqual(start.call_args.args[1:], ('billing-api', self.source, 'qa', 'fix-qa/'))
        self.assertFalse(self.open.call_args.kwargs['local_start'])

    def test_open_with_a_request(self):
        """In to-do: committed if pending, moved to doing, the data root pushed, the work recording it; in doing:
        pushed and recorded."""
        with mock.patch.object(self.wb, 'resolve_request', return_value=('pending', 'total', 'blobs')), \
                mock.patch.object(self.wb, 'commit_pending') as pending, \
                mock.patch.object(self.wb, 'move_request') as move, \
                mock.patch.object(self.wb, 'push_data') as pushed:  # fmt: skip
            code, out, _ = self.main('open', WORK, 'billing-api', '--request', 'total')
        self.assertEqual(code, 0)
        pending.assert_called_once()
        self.assertEqual(move.call_args.args[3:6], ('to-do', 'doing', 'chore(requests): start total'))
        pushed.assert_called_once()
        self.assertEqual(link.recorded(os.path.join(self.works, WORK)), 'custom/requests/doing/total.md')
        self.assertIn('request: custom/requests/doing/total.md', out)
        with mock.patch.object(self.wb, 'resolve_request', return_value=('doing', 'total', '-')), \
                mock.patch.object(self.wb, 'push_data') as pushed, \
                mock.patch.object(self.wb, 'reopen'):  # fmt: skip
            self.assertEqual(self.main('open', WORK, 'billing-api', '--request', 'total')[0], 0)
        pushed.assert_called_once_with(self.layout if False else mock.ANY)
        with mock.patch.object(self.wb, 'resolve_request', return_value=('pending', 'total', '-')), \
                mock.patch.object(self.wb, 'commit_pending') as pending, \
                mock.patch.object(self.wb, 'move_request'), mock.patch.object(self.wb, 'push_data'), \
                mock.patch.object(self.wb, 'reopen'):  # fmt: skip
            self.main('open', WORK, 'billing-api', '--request', 'total')
        pending.assert_not_called()


class TestRunAndPush(fake.EntryCase):
    """cmd_run and cmd_push."""

    def setUp(self):
        """One clone."""
        super().setUp()
        self.path = self.clone(base='developer')

    def test_run_usage(self):
        """A target and -- <command> are needed; --level and --class take a value."""
        for args in ([], ['x'], [f'{WORK}/billing-api', '--'], [f'{WORK}/billing-api', '--level'],
                     [f'{WORK}/billing-api', 'ls']):  # fmt: skip
            self.assertEqual(self.main('run', *args)[0], 2, args)

    def test_run(self):
        """run.run with the paths of the profile; Asked and Denied: exit 1 with the message."""
        with mock.patch.object(run, 'run', return_value=4) as ran:
            code = self.main('run', f'{WORK}/billing-api', '--level', '1', '--class', 'unit', '--', 'npm', 'test')[0]
        self.assertEqual(code, 4)
        self.assertEqual(ran.call_args.args[:2], (self.path, ['npm', 'test']))
        self.assertEqual((ran.call_args.kwargs['level'], ran.call_args.kwargs['klass']), ('1', 'unit'))
        with mock.patch.object(run, 'run', side_effect=run.Asked('refused: a push', ['git', 'push'])):
            code, _, err = self.main('run', f'{WORK}/billing-api', '--', 'git', 'push')
        self.assertEqual((code, err.strip()), (1, 'refused: a push'))
        with mock.patch.object(run, 'run', side_effect=run.Denied('denied: elsewhere')):
            self.assertEqual(self.main('run', f'{WORK}/billing-api', '--', 'ls')[0], 1)

    def test_push(self):
        """Pushed with its short sha; refused: exit 1; usage: exit 2."""
        self.git.on('rev-parse', '--short', out='abc1234')
        with mock.patch.object(push, 'push', return_value=fake.SHA_B):
            code, out, _ = self.main('push', f'{WORK}/billing-api')
        self.assertEqual((code, out.strip()), (0, 'aiwp: pushed feat/total abc1234'))
        with mock.patch.object(push, 'push', side_effect=common.Refused('refused: a force push')):
            code, _, err = self.main('push', f'{WORK}/billing-api')
        self.assertEqual(code, 1)
        self.assertIn('aiwp: refused: a force push', err)
        self.assertEqual(self.main('push')[0], 2)


class TestStatus(fake.EntryCase):
    """cmd_status with the Docker copies and the playgrounds."""

    def setUp(self):
        """Two works: one recording a request, one plain; docker found."""
        super().setUp()
        self.path = self.clone(base='developer', session='s-1')
        self.bare = self.clone('2026-12-10-bare', 'billing-api')
        self.git.on('for-each-ref', code=128, path=self.bare)
        link.record(os.path.dirname(self.path), 'custom/requests/doing/total.md')
        patcher = mock.patch.object(self.wb, 'docker_found', return_value=True)
        self.docker = patcher.start()
        self.addCleanup(patcher.stop)
        patcher = mock.patch.object(life, 'status', return_value={'branch': 'feat/total', 'base': 'developer',
                                    'ahead': 2, 'not_pushed': 1, 'uncommitted': 0, 'in_base': False,
                                    'fetched': True})  # fmt: skip
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_everything(self):
        """Requests, clones, copies, playgrounds of the work and of final/, the stale requests."""
        fake.write(os.path.join(os.path.dirname(self.path), 'agent-billing-api.compose.yaml'),
                   'services: {}\nname: "agent_total_billing-api"\n')  # fmt: skip
        self.answer(self.layout.scripts['agent_copy'], out='agent_total_billing-api\trunning\t8080\n\n')
        playground = os.path.join(self.root, '.work', 'playgrounds', WORK, 'billing-api')
        fake.write(os.path.join(playground, 'playground.json'), '{}')
        fake.write(os.path.join(self.root, '.work', 'playgrounds', 'final', 'billing-api', 'playground.json'), '{}')
        fake.write(os.path.join(self.root, '.work', 'playgrounds', 'final', 'loose'), '')
        self.answer(self.layout.scripts['playground'], out='playground: up\n')
        fake.write(os.path.join(self.data, 'requests', 'doing', 'stale.md'))
        code, out, _ = self.main('status')
        self.assertEqual(code, 0)
        self.assertIn(f'.work/clones/{WORK}  request=custom/requests/doing/total.md (missing)', out)
        self.assertIn('branch=feat/total base=developer ahead=2 not-pushed=1 uncommitted=0 owner=s-1', out)
        self.assertIn('branch=? base=?', out)
        self.assertIn('  copy: agent_total_billing-api running ports=8080', out)
        self.assertTrue(any('--group' in argv for argv in self.ran(self.layout.scripts['agent_copy'])))
        self.assertIn('  playground: up', out)
        self.assertIn('\nplayground: up', out)
        self.assertIn('stale: custom/requests/doing/stale.md', out)

    def test_one_work_and_docker_down(self):
        """status <work>: only that work; Docker down said once; a copy list that fails; no clone."""
        self.docker.return_value = False
        code, out, _ = self.main('status', WORK)
        self.assertEqual(out.count('Docker: not reachable'), 1)
        self.docker.return_value = True
        self.answer(self.layout.scripts['agent_copy'], code=1)
        self.answer(self.layout.scripts['playground'], code=1)
        fake.write(os.path.join(self.root, '.work', 'playgrounds', WORK, 'billing-api', 'playground.json'), '{}')
        code, out, _ = self.main('status', WORK)
        self.assertIn('copy: the groups could not be listed', out)
        self.assertIn('its state cannot be read', out)
        self.assertIn('no clone under .work/clones/2026-12-10-none', self.main('status', '2026-12-10-none')[1])
        self.assertEqual(self.main('status', 'a', 'b')[0], 2)

    def test_no_docker_scripts(self):
        """A profile with no agent_copy or playgrounds: none of those lines."""
        self.layout.scripts['agent_copy'] = None
        self.layout.playgrounds = None
        with mock.patch.object(self.wb, 'Layout', return_value=self.layout):
            code, out, _ = self.main('status')
        self.assertNotIn('copy:', out)
        self.assertEqual(self.wb.copies_status(self.layout, self.path, {}), [])
        self.assertEqual(self.wb.override_group(os.path.join(self.root, 'none.yaml')), None)
        fake.write(os.path.join(self.root, 'plain.yaml'), 'name: other\n')
        self.assertIsNone(self.wb.override_group(os.path.join(self.root, 'plain.yaml')))

    def test_script_run(self):
        """Captured, or its output passed through."""
        self.answer(self.layout.scripts['playground'], out='said')
        self.assertEqual(self.wb.script_run(self.layout, 'playground', ['status']), (0, 'said'))
        self.assertEqual(self.wb.script_run(self.layout, 'playground', ['status'], capture=False), (0, ''))


class TestDestroy(fake.EntryCase):
    """destroy_copies and destroy_playgrounds."""

    def test_copies(self):
        """agent-copy.py destroy of the groups and --under each clone; Docker down; nothing to do."""
        clone = self.clone()
        fake.write(os.path.join(os.path.dirname(clone), 'agent-billing-api.compose.yaml'), 'name: "agent_t"\n')
        with mock.patch.object(self.wb, 'docker_found', return_value=True):
            self.assertTrue(self.call(self.wb.destroy_copies, self.layout, [clone])[0])
        self.assertEqual(self.ran('destroy')[0][-4:], ['destroy', 'agent_t', '--under', clone])
        with mock.patch.object(self.wb, 'docker_found', return_value=False):
            result, out, _ = self.call(self.wb.destroy_copies, self.layout, [clone])
        self.assertFalse(result)
        self.assertIn('no copy destroyed', out)
        self.assertTrue(self.wb.destroy_copies(self.layout, []))
        with mock.patch.object(self.wb.shutil, 'which', return_value=None):
            self.assertFalse(self.wb.docker_found())
        self.layout.scripts['agent_copy'] = None
        self.assertTrue(self.wb.destroy_copies(self.layout, [clone]))

    def test_playgrounds(self):
        """Each playground stopped and deleted, the folder after; one failing: False."""
        base = os.path.join(self.root, '.work', 'playgrounds', WORK)
        self.assertTrue(self.wb.destroy_playgrounds(self.layout, WORK))
        os.makedirs(os.path.join(base, 'billing-api'))
        fake.write(os.path.join(base, 'loose'))
        self.answer(self.layout.scripts['playground'], code=1)
        self.assertFalse(self.wb.destroy_playgrounds(self.layout, WORK))
        self.assertEqual(self.ran(self.layout.scripts['playground'])[0][-1], '--delete')
        self.layout.playgrounds = None
        self.assertTrue(self.wb.destroy_playgrounds(self.layout, WORK))


class TestClose(Data):
    """cmd_close: what would be lost, the copies and playgrounds, the request put back or started over."""

    def setUp(self):
        """One clone of billing-api in WORK, recording request total in doing (committed, in the index)."""
        super().setUp()
        self.path = self.clone(base='developer', source=self.source)
        self.folder = os.path.dirname(self.path)
        fake.write(os.path.join(self.folder, '.gate-billing-api'), 'x')
        self.request = fake.write(os.path.join(self.data, 'requests', 'doing', 'total.md'), '# total\n')
        link.record(self.folder, 'custom/requests/doing/total.md')
        self.answer('show', out=item('doing'))
        for name, value in (('close', {'lose': [], 'delete': []}), ('start_over', 'deleted on the remote: x')):
            patcher = mock.patch.object(life, name, return_value=value)
            setattr(self, name, patcher.start())
            self.addCleanup(patcher.stop)
        patcher = mock.patch.object(self.wb, 'push_data')
        self.pushed = patcher.start()
        self.addCleanup(patcher.stop)

    def test_usage(self):
        """Unknown words, a bad work, --start-over without --discard."""
        for args in ([], ['x'], [WORK, '--frob'], [WORK, 'other'], [WORK, '--start-over']):
            self.assertEqual(self.main('close', *args)[0], 2, args)
        self.assertEqual(self.main('close', '2026-12-10-none')[0], 1)

    def test_close_merged(self):
        """Nothing lost: the folder goes; the request still in doing is said."""
        code, out, _ = self.main('close', WORK)
        self.assertEqual(code, 0)
        self.assertFalse(os.path.exists(self.folder))
        self.assertIn(f'closed: .work/clones/{WORK}', out)
        self.assertIn('is still in doing/', out)
        self.assertEqual(self.close.call_args.kwargs['base_in'], (self.source, 'projects/billing-api'))

    def test_refused_when_something_would_be_lost(self):
        """Commits off the remote or a folder that is no clone: refused, the folder kept."""
        self.close.return_value = {'lose': ['commits not on the remote'], 'delete': []}
        os.makedirs(os.path.join(self.folder, 'notes'))
        code, _, err = self.main('close', WORK)
        self.assertEqual(code, 1)
        self.assertIn('billing-api: commits not on the remote', err)
        self.assertIn('notes: not a clone made by open', err)
        self.assertTrue(os.path.isdir(self.folder))

    def test_discard_puts_the_request_back(self):
        """--discard: deleted anyway, the request moved back to to-do in one transition commit."""
        self.close.return_value = {'lose': ['commits not on the remote'], 'delete': []}
        with mock.patch.object(self.wb, 'move_request') as move:
            code, out, _ = self.main('close', WORK, '--discard')
        self.assertEqual(code, 0)
        self.assertEqual(move.call_args.args[3:6], ('doing', 'to-do', 'chore(requests): put back total'))
        self.assertIn('pending again', out)
        self.pushed.assert_called_once()

    def test_discard_refusals(self):
        """A to-do file of the same name, the index not in doing: nothing deleted."""
        fake.write(os.path.join(self.data, 'requests', 'to-do', 'total.md'))
        code, _, err = self.main('close', WORK, '--discard')
        self.assertEqual(code, 1)
        self.assertIn('cannot go back there', err)
        os.remove(os.path.join(self.data, 'requests', 'to-do', 'total.md'))
        self.answer('show', out=item('dev'))
        self.assertIn('is dev in the index', self.main('close', WORK, '--discard')[2])
        self.assertTrue(os.path.isdir(self.folder))

    def test_discard_of_a_request_gone(self):
        """The request no longer in doing: an attention line, no move; an old clone's source by aiwp.source."""
        os.remove(self.request)
        del self.git.config[self.path]['branch.feat/total.source']
        self.git.config[self.path]['aiwp.source'] = self.source
        with mock.patch.object(self.wb, 'move_request') as move:
            code, out, _ = self.main('close', WORK, '--discard')
        self.assertEqual(code, 0)
        self.assertIn('is not in doing/', out)
        move.assert_not_called()

    def test_start_over(self):
        """Each remote work branch deleted with its lease; the request marked Stopped, committed, kept in doing."""
        fake.write(self.request, '# total\n\n## Stopped\n\nwhy\n')
        self.answer('date', out='2026-12-10\n')
        self.git.on('rev-parse', 'HEAD', out=fake.SHA_C)
        self.git.on('rev-parse', '--short', out='ccc')
        os.environ['CLAUDECODE'] = '1'
        code, out, err = self.main('close', WORK, '--discard', '--start-over')
        self.assertEqual(code, 0, err)
        self.start_over.assert_called_once()
        with open(self.request, encoding='utf-8') as handle:
            self.assertTrue(handle.read().endswith('Discarded on 2026-12-10: started over.\n'))
        message = self.git.called('commit')[-1][3]
        self.assertTrue(message.startswith('chore(requests): start over total'))
        self.assertTrue(message.endswith(transition.MARKER))
        self.assertIn('stays in doing/', out)
        self.git.called('commit').clear()
        os.makedirs(os.path.join(self.path, '.git'))
        code, out, _ = self.main('close', WORK, '--discard', '--start-over')
        self.assertEqual(code, 0)

    def test_start_over_refusals(self):
        """A remote branch that stays keeps the folder; a commit that fails stops 1."""
        self.start_over.side_effect = common.Refused('no sha pushed')
        code, _, err = self.main('close', WORK, '--discard', '--start-over')
        self.assertEqual(code, 1)
        self.assertIn('a remote work branch of', err)
        self.assertTrue(os.path.isdir(self.folder))
        self.start_over.side_effect = None
        fake.write(self.request, '## Stopped\n')
        self.git.on('commit', code=1)
        self.assertIn('commit it by path', self.main('close', WORK, '--discard', '--start-over')[2])

    def test_copies_playgrounds_and_a_folder_that_stays(self):
        """A copy or playground not destroyed is an attention line; a folder not deleted in full stops 1."""
        with mock.patch.object(self.wb, 'destroy_copies', return_value=False), \
                mock.patch.object(self.wb, 'destroy_playgrounds', return_value=False), \
                mock.patch.object(life, 'remove_folder', return_value=False):  # fmt: skip
            code, out, err = self.main('close', WORK)
        self.assertEqual(code, 1)
        self.assertIn('a copy group of', out)
        self.assertIn('a playground of', out)
        self.assertIn('could not be deleted in full', err)

    def test_close_a_work_with_no_request(self):
        """No request recorded: closed, nothing else."""
        os.remove(os.path.join(self.folder, '.request'))
        code, out, _ = self.main('close', WORK)
        self.assertEqual(code, 0)
        self.assertNotIn('request', out)


class TestMerged(Data):
    """cmd_merged: the request to dev with the repo and the sha phase 1 judged."""

    def setUp(self):
        """A clone whose gate record holds a sha in developer; request total in doing."""
        super().setUp()
        self.path = self.clone(base='developer', source=self.source)
        self.folder = os.path.dirname(self.path)
        self.gate = fake.write(os.path.join(self.folder, '.gate-billing-api'), f'{fake.SHA_A} phase 1\n')
        fake.write(os.path.join(self.data, 'requests', 'doing', 'total.md'), '# total\n')
        link.record(self.folder, 'custom/requests/doing/total.md')
        self.flow.on('type', out='feat')
        self.answer('show', out=item('doing', repos=[{'name': 'other', 'sha': fake.SHA_C}, 'junk']))
        self.git.on('rev-parse', '--short', out='abc')
        self.commit = runs_operation()
        patcher = mock.patch.object(transition, 'commit', side_effect=self.commit)
        patcher.start()
        self.addCleanup(patcher.stop)
        patcher = mock.patch.object(self.wb, 'push_data')
        self.pushed = patcher.start()
        self.addCleanup(patcher.stop)

    def merged(self, *args):
        """main merged <work>/billing-api args."""
        return self.main('merged', f'{WORK}/billing-api', *args)

    def test_usage(self):
        """No target, two targets, --request without a name, a bad name, no request recorded."""
        self.assertEqual(self.main('merged')[0], 2)
        self.assertEqual(self.main('merged', 'a', 'b')[0], 2)
        self.assertEqual(self.merged('--request')[0], 2)
        self.assertEqual(self.merged('--request', '../x')[0], 2)
        os.remove(os.path.join(self.folder, '.request'))
        self.assertIn('records no request', self.merged()[2])

    def test_merged_into_dev(self):
        """index move dev and set repos= (the other repos kept, sorted), committed with the Execution block."""
        self.git.on('status', '--porcelain', '--untracked-files=all', answer=[(0, '', ''), (0, ' M x', '')])
        code, out, _ = self.merged()
        self.assertEqual(code, 0)
        move = self.commit.moves[-1]
        self.assertEqual(move.shape, ['request:total', '--to', 'dev', '--set', 'repos', '--edited'])
        repos = [argv for argv in self.ran('set')][-1][-1]
        self.assertEqual(json.loads(repos[len('repos='):]), [{'name': 'billing-api', 'sha': fake.SHA_A},
                                                             {'name': 'other', 'sha': fake.SHA_C}])  # fmt: skip
        self.assertIn('request: custom/requests/dev/total.md (dev; billing-api at aaaaaaaaaaaa)', out)
        self.pushed.assert_called_once()

    def test_already(self):
        """Nothing changed by the operation: already, exit 0."""
        self.answer('show', out=item('dev'))
        os.makedirs(os.path.join(self.data, 'requests', 'dev'))
        os.rename(os.path.join(self.data, 'requests', 'doing', 'total.md'),
                  os.path.join(self.data, 'requests', 'dev', 'total.md'))  # fmt: skip
        code, out, _ = self.merged('--request', 'request:total.md')
        self.assertEqual(code, 0)
        self.assertIn('already: request:total is in dev', out)

    def test_refusals_of_the_clone(self):
        """No record, no base, a fix branch, no gate record, no sha, a sha not in the base yet."""
        self.git.config[self.path]['branch.feat/total.base'] = ''
        self.assertIn('records no base', self.merged()[2])
        self.git.config[self.path]['branch.feat/total.base'] = 'developer'
        self.flow.on('type', out='fix-qa')
        self.assertIn('/bugfix records its request', self.merged()[2])
        self.flow.on('type', out='feat')
        fake.write(self.gate, 'nothing\n')
        self.assertIn('records no sha', self.merged()[2])
        os.rename(self.gate, self.gate + '.merged')
        self.assertIn('records no sha', self.merged()[2])
        os.remove(self.gate + '.merged')
        self.assertIn('phase 1 of the gate has not passed', self.merged()[2])
        fake.write(self.gate, fake.SHA_A + '\n')
        self.git.on('merge-base', code=1)
        self.assertIn('does not hold', self.merged()[2])
        del self.git.config[self.path]['branch.feat/total.source']
        self.assertIn('not a clone made by open', self.merged()[2])

    def test_refusals_of_the_request(self):
        """In qa, its file gone, its JSON unreadable, a secret in the edit, a scan not run, a refused commit."""
        self.answer('show', out=item('qa'))
        self.assertIn('merged records a request in to-do, doing or dev', self.merged()[2])
        self.answer('show', out=item('to-do'))
        self.git.on('cat-file', '-e', code=0)
        self.assertIn('not found', self.merged()[2])
        self.answer('show', out=item('doing'))
        self.git.on('ls-files', code=1)
        self.assertIn('is not committed', self.merged()[2])
        self.git.on('ls-files', code=0)
        self.git.on('status', '--porcelain', '--', 'requests/doing/total.md', out=' M requests/doing/total.md')
        with mock.patch.object(self.wb, 'scan_files', return_value=(1, '')):
            self.assertIn('holds a secret', self.merged()[2])
        with mock.patch.object(self.wb, 'scan_files', return_value=(2, 'Docker did not respond')):
            self.assertIn('did not run', self.merged()[2])
        with mock.patch.object(self.wb, 'scan_files', return_value=(0, '')):
            self.assertEqual(self.merged()[0], 0)
        self.assertIn('the Execution block', self.commit.moves[-1].body)
        self.git.on('status', '--porcelain', '--', 'requests/doing/total.md', out='')
        self.answer('move', code=1, err='refused: locked')
        self.assertIn('into dev was refused', self.merged()[2])
        self.answer('move', code=0)
        self.answer('set', code=1, err='refused: bad')
        self.assertIn('index set total repos= refused: bad', self.merged()[2])
        with mock.patch.object(self.wb, 'request_entry', return_value=('doing', 'p')):
            self.answer('show', out='nope')
            self.assertIn('could not be read', self.merged()[2])

    def test_a_request_of_to_do_written_by_hand(self):
        """Not in HEAD: scanned and committed first."""
        self.answer('show', out=item('to-do'))
        fake.write(os.path.join(self.data, 'requests', 'to-do', 'total.md'))
        self.git.on('cat-file', '-e', code=1)
        with mock.patch.object(self.wb, 'pending_request', return_value='b1') as pending, \
                mock.patch.object(self.wb, 'commit_pending') as commit:  # fmt: skip
            self.assertEqual(self.merged('--request', 'total')[0], 0)
        pending.assert_called_once()
        commit.assert_called_once()
        with mock.patch.object(self.wb, 'pending_request', return_value='-'), \
                mock.patch.object(self.wb, 'commit_pending') as commit:  # fmt: skip
            self.merged('--request', 'total')
        commit.assert_not_called()


class TestIndex(Data):
    """cmd_index: status with the works and the language, the step record, the rest passed through."""

    def test_status(self):
        """--works from session-rename.py (or as built), --language from the settings."""
        clone = self.clone()
        link.record(os.path.dirname(clone), 'custom/requests/doing/total.md')
        fake.write(os.path.join(self.root, '.claude', 'settings.local.json'), '{"language": " pt-BR "}')
        self.answer(self.layout.scripts['session_rename'], out='[{"work": "renamed"}]')
        self.assertEqual(self.main('index', 'status')[0], 0)
        argv = self.ran('--works')[-1]
        self.assertEqual(argv[argv.index('--works') + 1], '[{"work": "renamed"}]')
        self.assertEqual(argv[-2:], ['--language', 'pt-BR'])
        self.answer(self.layout.scripts['session_rename'], code=1)
        self.main('index', 'status', '--language=en')
        argv = self.ran('--works')[-1]
        self.assertIn('"request": "custom/requests/doing/total.md"', argv[argv.index('--works') + 1])
        self.assertEqual(argv.count('--language=en'), 1)
        self.assertNotIn('--language', argv)

    def test_settings_language(self):
        """None, unreadable, not an object, not a string: ''."""
        self.assertEqual(self.wb.settings_language(self.layout), '')
        for text in ('{', '[1]', '{"language": 3}'):
            fake.write(self.layout.settings, text)
            self.assertEqual(self.wb.settings_language(self.layout), '')

    def test_passed_through(self):
        """Any other command: index.py with its exit code."""
        self.answer('list', code=3)
        self.assertEqual(self.main('index', 'list')[0], 3)
        self.assertEqual(self.ran('list')[-1][-3:], ['--root', self.data, 'list'])

    def test_step_record(self):
        """Committed at once from HEAD and pushed; already (3); a usage error of index.py (2); a failure (1)."""
        self.git.on('rev-parse', '-q', out=fake.SHA_A)
        self.answer('index_head_set', out='step 1: done\ncommit: sha9\n')
        with mock.patch.object(self.wb, 'push_data') as pushed:
            code, out, err = self.main('index', 'set', 'request:total', '--step', '1', 'status=done')
        self.assertEqual(code, 0, err)
        self.assertIn('step 1: done', out)
        pushed.assert_called_once_with(mock.ANY, ['sha9'])
        self.assertIn('- status=done', self.ran('index_head_set')[-1][9])
        self.answer('index_head_set', code=3)
        self.assertEqual(self.main('index', 'set', 'total', '--step=1', 'status=done')[0], 0)
        self.answer('index_head_set', code=2)
        self.assertEqual(self.main('index', 'set', 'total', '--step', '1', 'x=y')[0], 2)
        self.answer('index_head_set', code=1)
        os.environ['CLAUDECODE'] = '1'
        self.assertEqual(self.main('index', 'set', 'total', '--step', '1', 'x=y', '--force')[0], 1)
        self.assertEqual(self.main('index', 'set', 'total', '--step')[0], 2)
        self.git.on('rev-parse', '-q', code=1)
        self.answer('set', code=5)
        self.assertEqual(self.main('index', 'set', 'total', '--step', '1', 'x=y')[0], 5)


class TestDrop(Data):
    """cmd_drop: a request of to-do or a plan in planning to the archive's dropped/, two commits."""

    def setUp(self):
        """request total in to-do."""
        super().setUp()
        self.answer('show', out=item('to-do'))
        self.answer('drop', out='dropped: request:total\n')
        self.answer('set', out='set: reason\n')
        self.commit = runs_operation()
        patcher = mock.patch.object(transition, 'commit', side_effect=self.commit)
        patcher.start()
        self.addCleanup(patcher.stop)
        patcher = mock.patch.object(self.wb, 'push_data')
        self.pushed = patcher.start()
        self.addCleanup(patcher.stop)

    def test_usage(self):
        """No name, two names, --reason or --by without a value, index.py's usage error."""
        for args in ([], ['a', 'b'], ['a', '--reason'], ['a', '--by'], ['--x']):
            self.assertEqual(self.main('drop', *args)[0], 2, args)
        self.answer('show', code=2, err='error: bad spec')
        self.assertEqual(self.main('drop', 'request:total')[0], 2)

    def test_drop(self):
        """Dropped and its details recorded, with the README of the archive once."""
        code, out, _ = self.main('drop', 'request:total', '--reason', 'no longer needed', '--by', 'other')
        self.assertEqual(code, 0, out)
        first, second = self.commit.moves
        self.assertEqual(first.shape, ['request:total', '--to', 'dropped'])
        self.assertEqual(second.shape, ['request:total', '--to', 'dropped', '--set', 'reason,by', '--readme'])
        self.assertIn('- reason: no longer needed', second.body)
        self.assertTrue(os.path.isfile(os.path.join(self.data, 'archive', 'README.md')))
        self.assertIn('dropped: request:total', out)
        self.assertIsNone(self.wb.archive_readme(self.layout))
        self.answer('drop', out='already: request:total\n')
        self.answer('set', out='')
        self.answer('show', out=item('dropped', kind='plan'))
        self.assertEqual(self.main('drop', 'plan:total')[0], 0)
        self.assertTrue(self.commit.moves[2].nothing)

    def test_refusals(self):
        """In progress in a work, in doing, merged, a promoted plan, an unreadable index, a refused drop."""
        os.makedirs(os.path.join(self.works, WORK))
        link.record(os.path.join(self.works, WORK), 'custom/requests/doing/total.md')
        self.assertIn('is in progress in', self.main('drop', 'total')[2])
        os.remove(os.path.join(self.works, WORK, '.request'))
        for status, part in (('doing', 'only a request in to-do drops'), ('main', 'already entered main')):
            self.answer('show', out=item(status))
            self.assertIn(part, self.main('drop', 'total')[2])
        self.answer('show', out=item('promoted', kind='plan'))
        self.assertIn('is promoted', self.main('drop', 'plan:total')[2])
        self.answer('show', out='{}')
        self.assertIn('could not be read', self.main('drop', 'total')[2])
        self.answer('show', out=item('to-do'))
        self.answer('drop', code=4, err='refused: no')
        self.assertEqual(self.main('drop', 'total')[0], 4)
        self.answer('drop', out='ok')
        self.answer('set', code=1, err='bad')
        self.assertEqual(self.main('drop', 'total', '--by', 'x')[0], 1)
        with mock.patch.object(transition, 'commit', side_effect=common.Refused('rolled back')):
            self.assertEqual(self.main('drop', 'total')[0], 1)


class TestArchive(Data):
    """cmd_archive: what index.py archive moved, in one commit."""

    def setUp(self):
        """transition.commit runs the operation."""
        super().setUp()
        self.commit = runs_operation()
        patcher = mock.patch.object(transition, 'commit', side_effect=self.commit)
        patcher.start()
        self.addCleanup(patcher.stop)
        patcher = mock.patch.object(self.wb, 'push_data')
        self.pushed = patcher.start()
        self.addCleanup(patcher.stop)

    def test_archive(self):
        """The title counts the requests and plans; the README added once."""
        self.answer('archive', out='archived: request:a archive/requests/a.md\narchived: plan:b archive/plans/b.md\n'
                    'note\n')  # fmt: skip
        code, out, _ = self.main('archive', '--days', '3')
        self.assertEqual(code, 0)
        move = self.commit.moves[-1]
        self.assertEqual(move.title, 'chore(archive): archive 1 requests and 1 plans')
        self.assertEqual(move.shape, ['request:a', 'plan:b', '--to', 'archived', '--readme'])
        self.assertIn('- the README of the archive', move.body)
        self.main('archive')
        self.assertEqual(self.commit.moves[-1].shape[-1], 'archived')

    def test_nothing_or_refused(self):
        """Nothing to archive: nothing committed; index.py refusing: its code."""
        self.answer('archive', out='nothing to archive\n')
        code, out, _ = self.main('archive')
        self.assertEqual(code, 0)
        self.assertIn('nothing committed', out)
        self.answer('archive', code=2, err='bad days')
        self.assertEqual(self.main('archive', '--days', 'x')[0], 2)


class TestHook(fake.EntryCase):
    """cmd_hook: what a clone's hooks exec."""

    def setUp(self):
        """One clone; the locks of a session decided by the git flow."""
        super().setUp()
        self.path = self.clone(base='developer')
        self.flow.on('session', code=1)

    def test_usage(self):
        """A hook of the list and a path."""
        self.assertEqual(self.main('hook', 'pre-commit')[0], 2)
        self.assertEqual(self.main('hook', 'post-checkout', self.path)[0], 2)

    def test_each_hook(self):
        """pre-commit and pre-push with the locks; post-* with the push said on stdout or stderr."""
        with mock.patch.object(hooks, 'pre_commit') as pre:
            self.assertEqual(self.main('hook', 'pre-commit', self.path)[0], 0)
        self.assertEqual(pre.call_args.args[2], False)
        self.assertEqual(os.getcwd(), self.root)
        with mock.patch.object(hooks, 'pre_push') as pre:
            self.main('hook', 'pre-push', self.path, 'upstream', 'url', stdin='a b c d\n')
            self.main('hook', 'pre-push', self.path)
        self.assertEqual(pre.call_args_list[0].args[1:3], ('upstream', ['a b c d']))
        self.assertEqual(pre.call_args_list[1].args[1], 'origin')
        with mock.patch.object(hooks, 'post', return_value='pushed feat/total abc') as post:
            code, out, _ = self.main('hook', 'post-rewrite', self.path, 'rebase')
        self.assertEqual(post.call_args.args[3], 'rebase')
        self.assertIn('aiwp: pushed feat/total abc', out)
        with mock.patch.object(hooks, 'post', return_value='NOT pushed') as post:
            code, _, err = self.main('hook', 'post-commit', self.path)
        self.assertIsNone(post.call_args.args[3])
        self.assertIn('aiwp: NOT pushed', err)
        with mock.patch.object(hooks, 'post', return_value=None):
            self.assertEqual(self.main('hook', 'post-merge', self.path), (0, '', ''))

    def test_a_refusal(self):
        """Exit 1, the reason once prefixed."""
        with mock.patch.object(hooks, 'pre_commit', side_effect=common.Refused('refused: not on your branch')):
            code, _, err = self.main('hook', 'pre-commit', self.path)
        self.assertEqual((code, err.strip()), (1, 'aiwp: refused: not on your branch'))
        self.layout.hooks_cwd = os.path.join(self.root, 'none')
        with mock.patch.object(self.wb, 'Layout', return_value=self.layout), mock.patch.object(hooks, 'pre_commit'):
            self.assertEqual(self.main('hook', 'pre-commit', self.path)[0], 0)


class TestScanCommand(fake.EntryCase):
    """cmd_scan: the secret scan of what leaves (gitleaks through compose, or AIWP_SECRETS_CMD)."""

    def test_usage_and_the_replacement(self):
        """Two arguments; AIWP_SECRETS_CMD runs with the path and the range."""
        self.assertEqual(self.main('_scan-secrets', 'x')[0], 2)
        os.environ['AIWP_SECRETS_CMD'] = '/bin/scan'
        self.answer('/bin/scan', code=1)
        self.assertEqual(self.main('_scan-secrets', self.root, 'a --not b')[0], 1)
        self.assertEqual(self.ran('/bin/scan')[-1], ['/bin/scan', self.root, 'a --not b'])

    def test_gitleaks(self):
        """No docker or a path outside: 2 (not run); else gitleaks' exit; a timeout: 2."""
        clone = self.clone()
        with mock.patch.object(self.wb.shutil, 'which', return_value=None):
            self.assertIn('docker not found', self.main('_scan-secrets', clone, 'a')[2])
        with mock.patch.object(self.wb.shutil, 'which', return_value='/usr/bin/docker'):
            self.assertEqual(self.main('_scan-secrets', '/etc', 'a')[0], 2)
            self.answer('gitleaks', code=1)
            self.assertEqual(self.main('_scan-secrets', clone, f'{fake.SHA_A} --not {fake.SHA_B}')[0], 1)
            argv = self.ran('gitleaks')[-1]
            self.assertIn(f'/work/.work/clones/{WORK}/billing-api', argv)
            self.assertIn('/work/docker/config/gitleaks-history.toml', argv)
            self.answer('gitleaks', result=subprocess.TimeoutExpired('docker', 1))
            self.assertEqual(self.main('_scan-secrets', clone, 'a')[0], 2)


class TestStopCheck(fake.EntryCase):
    """cmd_stop_check: the Stop hook blocks once for the session's own commits off the remote."""

    def setUp(self):
        """Three clones: the session's, one with no owner, another session's; each with commits off the remote."""
        super().setUp()
        self.clone(WORK, 'billing-api', base='developer', session='s-1')
        self.clone(WORK, 'orphan', base='developer')
        self.clone(WORK, 'theirs', base='developer', session='s-2')
        self.git.on('rev-list', out=fake.SHA_A)

    def test_blocks_for_the_own_clone(self):
        """decision block, naming the session's clone only."""
        code, out, _ = self.main('_stop-check', stdin=json.dumps({'session_id': 's-1'}))
        self.assertEqual(code, 0)
        said = json.loads(out)
        self.assertEqual(said['decision'], 'block')
        self.assertIn(f'{WORK}/billing-api', said['reason'])
        self.assertNotIn('theirs', said['reason'])

    def test_warns_for_a_clone_with_no_owner(self):
        """No own clone: a system message for the orphan; nothing when the hook is active or all is pushed."""
        said = json.loads(self.main('_stop-check', stdin='not json')[1])
        self.assertIn(f'{WORK}/orphan', said['systemMessage'])
        self.assertEqual(self.main('_stop-check', stdin='[1]')[0], 0)
        self.assertEqual(self.main('_stop-check', stdin='{"stop_hook_active": true}'), (0, '', ''))
        self.git.on('rev-list', out='')
        self.assertEqual(self.main('_stop-check', stdin='{}'), (0, '', ''))


class TestAsAScript(unittest.TestCase):
    """work-branch.py run as a script, in-process (runpy): its own folder put first on sys.path, main's exit code."""

    def test_help_exits_0(self):
        """--help: SystemExit 0."""
        script = str(fake.SCRIPTS / 'work-branch.py')
        here = os.path.dirname(os.path.realpath(script))
        with mock.patch.object(sys, 'argv', [script, '--help']), \
                mock.patch.object(sys, 'path', [p for p in sys.path if p != here]), \
                mock.patch('sys.stdout'):  # fmt: skip
            with self.assertRaises(SystemExit) as caught:
                runpy.run_path(script, run_name='__main__')
        self.assertEqual(caught.exception.code, 0)


if __name__ == '__main__':
    unittest.main()
