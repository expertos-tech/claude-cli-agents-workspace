"""Tests of workbranch.requests: the statuses given as input, the checks of a start, a put back and a drop, and the
operations that move a request, against the index program helpers gives (the stand-in, standins/index_store.py, or
./index/ with --real) and its configuration. Invented data only (billing-api)."""

import json
import os
import subprocess
import sys
import unittest

import helpers
from workbranch import common, requests, transition

INDEX = helpers.INDEX_PY
ARGS = helpers.INDEX_ARGS
STATUSES = requests.Statuses.of({'requests': 'requests', 'to_do': 'to-do', 'doing': 'doing', 'delivered': 'dev',
                                 'released': ['qa', 'main'], 'dropped': 'dropped'})  # fmt: skip


class RequestsCase(helpers.RepoCase):
    """A data root <base>/data with the requests sample and other (other after sample) in to-do."""

    def setUp(self):
        """Builds the data root."""
        super().setUp()
        self.data = os.path.join(self.base, 'data')
        for name, fields in (('sample', []), ('other', ['after={"sample": "required"}'])):
            path = os.path.join(self.data, 'requests', 'to-do', f'{name}.md')
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w', encoding='utf-8') as handle:
                handle.write(f'# {name} of billing-api\n')
            self.ix('add', 'request', name, 'ready=true', *fields)

    def ix(self, *args):
        """Runs the index stand-in on the data root; asserts exit 0 and returns its stdout."""
        done = subprocess.run([sys.executable, '-I', '-B', INDEX, '--root', self.data, *ARGS, *args],
                              capture_output=True, text=True, check=False)  # fmt: skip
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout

    def status(self, name):
        """The status of request:name in the index."""
        return json.loads(self.ix('show', f'request:{name}', '--json'))['item']['status']

    def start(self, name, **kwargs):
        """start_problems of request:name on the data root."""
        return requests.start_problems(INDEX, self.data, name, repo=self.base, data_rel='data',
                                       where='origin/developer', run_command='the caller', statuses=STATUSES,
                                       hint=f'start {name}', index_args=ARGS, **kwargs)  # fmt: skip


class StatusesTest(helpers.RepoCase):
    """Statuses.of: every status comes from the input."""

    def test_the_statuses_given(self):
        """The fields given, the merged and mergeable statuses derived; a missing, unknown or wrong field is a usage
        error."""
        self.assertEqual(STATUSES.merged, ('dev', 'qa', 'main'))
        self.assertEqual(STATUSES.mergeable, ('to-do', 'doing', 'dev'))
        own = requests.Statuses.of({'requests': 'asks', 'to_do': 'new', 'doing': 'open', 'delivered': 'done'})
        self.assertEqual((own.merged, own.dropped, own.planning), (('done',), None, None))
        for data in ({'requests': 'r'}, {**own.__dict__, 'colour': 'blue'}, {'requests': 'r', 'to_do': 'a/b',
                     'doing': 'd', 'delivered': 'e'}, [], {'requests': 'r', 'to_do': 't', 'doing': 'd',
                     'delivered': 'e', 'released': ['']}):  # fmt: skip
            with self.assertRaises(common.Usage, msg=data):
                requests.Statuses.of(data)


class FormsTest(helpers.RepoCase):
    """item_form, file_templates and request_at: the forms a command line gives a request in."""

    def test_the_forms_of_a_name(self):
        """<name>, <name>.md, request:<name> and request:<name>.md give the same request; plan:<name> where plans are
        taken; anything else a usage error, the unknown kind's message the caller's."""
        for form in ('billing-export', 'billing-export.md', 'request:billing-export', 'request:billing-export.md'):
            self.assertEqual(requests.item_form(form), ('request', 'billing-export'), form)
        self.assertEqual(requests.item_form('v1.2'), ('request', 'v1.2'))
        self.assertEqual(requests.item_form('plan:idea.md', ('request', 'plan')), ('plan', 'idea'))
        for form in ('request:x.md.txt', 'x.md.txt', 'x.md.md', 'plan:x', 'request:', '', '.md', '-x', 'a/b', 'x:y'):
            with self.assertRaises(common.Usage, msg=form):
                requests.item_form(form)
        with self.assertRaises(common.Usage) as caught:
            requests.item_form('task:x', ('request', 'plan'), unknown='a request or a plan')
        self.assertEqual(str(caught.exception), 'a request or a plan')
        self.assertTrue(requests.is_path('./x.md'))
        self.assertFalse(requests.is_path('request:x.md'))

    def test_the_folders_of_a_request(self):
        """The to do and doing folders from the index configuration (files over file), else <requests>/<status>/;
        a path in one gives its name, status and folder, any other None."""
        self.assertEqual(requests.file_templates(STATUSES),
                         {'to-do': 'requests/to-do/{name}.md', 'doing': 'requests/doing/{name}.md'})  # fmt: skip
        config = os.path.join(self.base, 'config.json')
        with open(config, 'w', encoding='utf-8') as handle:
            json.dump({'kinds': {'request': {'file': 'asks/{status}/{name}.md', 'files': {'doing': 'wip/{name}.md'}}}},
                      handle)  # fmt: skip
        templates = requests.file_templates(STATUSES, config)
        self.assertEqual(templates, {'to-do': 'asks/to-do/{name}.md', 'doing': 'wip/{name}.md'})
        data = os.path.join(self.base, 'data')
        self.assertEqual(requests.request_at(os.path.join(data, 'wip', 'invoice.md'), data, templates),
                         ('invoice', 'doing', 'data/wip'))  # fmt: skip
        self.assertEqual(requests.request_at(os.path.join(data, 'asks', 'to-do', 'invoice.md'), data, templates),
                         ('invoice', 'to-do', 'data/asks/to-do'))  # fmt: skip
        for path in ('asks/dev/invoice.md', 'wip/invoice.txt', 'wip/x.md.md', 'wip/sub/invoice.md', '../wip/a.md'):
            self.assertIsNone(requests.request_at(os.path.join(data, path), data, templates), path)
        with open(config, 'w', encoding='utf-8') as handle:
            handle.write('{}')
        with self.assertRaises(common.Usage):
            requests.file_templates(STATUSES, config)


class ChecksTest(RequestsCase):
    """start_problems, put_back_problems and drop_problems."""

    def test_start(self):
        """sample is eligible; other is held only by the person's decision, unless anyway; one in doing or merged is
        refused with the statuses given."""
        self.assertEqual(self.start('sample'), [])
        held = self.start('other')
        self.assertEqual(held, ["request:other starts only with the person's decision: after request:sample (in "
                                'to-do); the caller asks it (start other --start-anyway)'])  # fmt: skip
        self.assertEqual(self.start('other', anyway=True), [])
        self.ix('move', 'request:sample', 'doing')
        self.assertIn('is in doing on origin/developer already', self.start('sample')[0])
        self.ix('move', 'request:sample', 'qa')
        self.assertIn('is in qa on origin/developer: it was merged', self.start('sample')[0])

    def test_put_back_and_drop(self):
        """A put back needs doing; a drop needs to-do, never doing or merged."""
        drop = {'where': 'origin/developer', 'close_hint': 'discard <work>', 'archive_command': 'an archive',
                'statuses': STATUSES, 'index_args': ARGS}  # fmt: skip
        back = {'where': 'o/d', 'statuses': STATUSES, 'index_args': ARGS}
        self.assertEqual(requests.drop_problems(INDEX, self.data, 'request:sample', **drop), [])
        self.assertIn('not doing', requests.put_back_problems(INDEX, self.data, 'sample', **back)[0])
        self.ix('move', 'request:sample', 'doing')
        self.assertEqual(requests.put_back_problems(INDEX, self.data, 'sample', **back), [])
        self.assertIn('close its work first (discard <work>)',
                      requests.drop_problems(INDEX, self.data, 'request:sample', **drop)[0])  # fmt: skip
        self.ix('move', 'request:sample', 'dev')
        self.assertIn('its code already entered dev', requests.drop_problems(INDEX, self.data, 'request:sample',
                                                                             **drop)[0])  # fmt: skip


class RepairTest(RequestsCase):
    """repair_problems and repair_operation: a request in dev with a step not done, back to doing."""

    def test_repair_problems_and_operation(self):
        """In to-do, unknown, every step done: problems; in dev with step2 not done: none, and the
        operation moves it back to doing with the shape of a repair."""
        check = {'where': 'origin/developer', 'statuses': STATUSES, 'index_args': ARGS}
        self.assertIn('request:sample is in to-do on origin/developer, not dev: only a request in dev',
                      requests.repair_problems(INDEX, self.data, 'sample', **check)[0])  # fmt: skip
        self.assertIn('request:none cannot be repaired', requests.repair_problems(INDEX, self.data, 'none', **check)[0])
        self.ix('set', 'request:sample', 'steps=[{"id": "step1", "status": "done"}]')
        self.ix('move', 'request:sample', 'dev')
        self.assertEqual(requests.repair_problems(INDEX, self.data, 'sample', **check),
                         ['every step of request:sample is done on origin/developer: nothing to repair'])  # fmt: skip
        self.ix('set', 'request:sample', 'steps=[{"id": "step1", "status": "done"}, '
                '{"id": "step2", "status": "to-do"}]')  # fmt: skip
        self.assertEqual(requests.repair_problems(INDEX, self.data, 'sample', **check), [])
        self.assertEqual(requests.steps_left(INDEX, self.data, 'request:sample', ARGS)[:2], (1, ['step2 to-do']))
        move = transition.Move('chore(requests): repair sample')
        requests.repair_operation(INDEX, self.data, 'request:sample', 'doing', 'step2 left', ARGS)(move)
        self.assertEqual((self.status('sample'), move.items, move.shape),
                         ('doing', ['request:sample'], ['request:sample', '--to', 'doing', '--repair']))  # fmt: skip
        with self.assertRaises(common.Refused):
            requests.repair_operation(INDEX, self.data, 'request:sample', 'doing', 'again', ARGS)(move)


class OperationsTest(RequestsCase):
    """move_operation and merged_operation, as a transition commit runs them."""

    def test_move_and_merged_operations(self):
        """A move with --start-anyway adds its accepted line to the body; the merge record moves to dev and sets the
        repos, then finds nothing to move the second time."""
        move = transition.Move('chore(requests): start other')
        requests.move_operation(INDEX, self.data, 'request:other', 'doing', ARGS, anyway=True)(move)
        self.assertEqual((self.status('other'), move.shape), ('doing', ['request:other', '--to', 'doing']))
        self.assertEqual(move.body, "- started by the person's decision, out of: after request:sample (in to-do)")
        merge = transition.Move('chore(requests): merged other into developer')
        requests.merged_operation(INDEX, self.data, 'other', 'billing-api', 'abc123', STATUSES, ARGS)(merge)
        item = json.loads(self.ix('show', 'request:other', '--json'))['item']
        self.assertEqual((item['status'], item['repos']), ('dev', [{'name': 'billing-api', 'sha': 'abc123'}]))
        self.assertEqual(merge.shape, ['request:other', '--to', 'dev', '--set', 'repos'])
        again = transition.Move('chore(requests): merged other into developer')
        requests.merged_operation(INDEX, self.data, 'other', 'billing-api', 'abc123', STATUSES, ARGS)(again)
        self.assertTrue(again.nothing)
        self.ix('move', 'request:other', 'main')
        with self.assertRaises(common.Refused):
            requests.merged_operation(INDEX, self.data, 'other', 'billing-api', 'abc123', STATUSES, ARGS)(
                transition.Move('x')
            )


class DropOperationTest(RequestsCase):
    """drop_operation, as a transition commit runs it: the index's drop, its shape."""

    def test_drop_operation(self):
        """With no reason and no substitute: the move alone; with both: the move, the same shape; an item dropped
        already: refused naming the index's drop."""
        move = transition.Move('chore(requests): drop sample')
        requests.drop_operation(INDEX, self.data, 'request:sample', 'dropped', index_args=ARGS)(move)
        self.assertEqual((self.status('sample'), move.items, move.body),
                         ('dropped', ['request:sample'], ''))  # fmt: skip
        self.assertEqual(move.shape, ['request:sample', '--to', 'dropped', '--set', 'reason', '--set', 'by'])
        other = transition.Move('chore(requests): drop other')
        requests.drop_operation(INDEX, self.data, 'request:other', 'dropped', 'replaced', 'sample', ARGS)(other)
        self.assertEqual((self.status('other'), other.shape[1:3]), ('dropped', ['--to', 'dropped']))
        with self.assertRaises(common.Refused) as caught:
            requests.drop_operation(INDEX, self.data, 'request:other', 'dropped', index_args=ARGS)(transition.Move('x'))
        self.assertIn('index drop request:other refused', str(caught.exception))

    def test_drop_operation_moves_the_references(self):
        """With a substitute: the references of the item in the others move to it, one body line each, the shape with
        --references; the substitute itself only loses its own."""
        path = os.path.join(self.data, 'requests', 'to-do', 'third.md')
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write('# third of billing-api\n')
        self.ix('add', 'request', 'third', 'ready=true', 'notWith={"sample": "suggested"}')
        move = transition.Move('chore(requests): drop sample', '- substitute: other')
        dry, problems = requests.drop_dry_run(INDEX, self.data, 'request:sample', '', 'other', ARGS)
        self.assertEqual((self.status('sample'), problems), ('to-do', []))
        told = ['a line of an earlier run']
        requests.drop_operation(INDEX, self.data, 'request:sample', 'dropped', '', 'other', ARGS, told=told)(move)
        self.assertEqual(dry, [f'would be {line}' for line in told])
        self.assertTrue(told[0].startswith('moved: request:sample to-do -> dropped ('), told)
        self.assertEqual(told[1:], ['moved: request:other after sample -> none (the substitute itself)',
                                    'moved: request:third notWith sample -> other'])  # fmt: skip
        self.assertEqual(move.body, '- substitute: other\n'
                                    '- moved: request:other after sample -> none (the substitute itself)\n'
                                    '- moved: request:third notWith sample -> other')  # fmt: skip
        self.assertEqual(move.shape, ['request:sample', '--to', 'dropped', '--set', 'reason', '--set', 'by',
                                      '--references', 'other'])  # fmt: skip
        third = json.loads(self.ix('show', 'request:third', '--json'))['item']
        self.assertEqual(third['notWith'], {'other': 'suggested'})
        self.assertEqual(json.loads(self.ix('show', 'request:other', '--json'))['item']['after'], {})


class ArchiveOperationTest(RequestsCase):
    """archive_operation, as a transition commit runs it: the index's archive, the README, the title, body and
    shape."""

    def test_archive_operation(self):
        """Nothing in a final status: nothing to move. Two requests in main and one dropped: moved, the README written
        once, the title counting them, the body listing them, the shape with each kind's status."""
        own = requests.Statuses.of({'requests': 'requests', 'to_do': 'to-do', 'doing': 'doing', 'delivered': 'dev',
                                    'released': ['qa', 'main'], 'dropped': 'dropped', 'planning': 'planning',
                                    'promoted': 'promoted'})  # fmt: skip
        empty = transition.Move('chore(archive): archive')
        requests.archive_operation(INDEX, self.data, own, index_args=ARGS)(empty)
        self.assertTrue(empty.nothing)
        self.ix('move', 'request:sample', 'main')
        self.ix('move', 'request:other', 'dropped')
        move = transition.Move('chore(archive): archive')
        requests.archive_operation(INDEX, self.data, own, index_args=ARGS)(move)
        self.assertEqual(move.title, 'chore(archive): archive 2 requests and 0 plans')
        self.assertEqual(move.body, '- request:other dropped -> archived\n- request:sample main -> archived\n'
                                    '- archive/README.md written')  # fmt: skip
        self.assertEqual(move.shape, ['request:other', 'request:sample', '--to', 'request=archived', '--new-file',
                                      'archive/README.md'])  # fmt: skip
        self.assertEqual((self.status('sample'), self.status('other')), ('archived', 'archived'))
        self.assertTrue(os.path.isfile(os.path.join(self.data, 'archive', 'README.md')))

    def test_a_status_the_profile_names_no_final(self):
        """The index archives an item from a status that is no final status of the profile: refused naming it."""
        self.ix('move', 'request:sample', 'main')
        only_qa = requests.Statuses.of({'requests': 'requests', 'to_do': 'to-do', 'doing': 'doing',
                                        'delivered': 'dev', 'released': ['qa']})  # fmt: skip
        with self.assertRaises(common.Refused) as caught:
            requests.archive_operation(INDEX, self.data, only_qa, index_args=ARGS)(transition.Move('x'))
        self.assertIn('the index archives request:sample from main, not a final status of the profile (qa)',
                      str(caught.exception))  # fmt: skip
        self.assertEqual(self.status('sample'), 'main')


class InProgressRefusalTest(helpers.RepoCase):
    """in_progress_refusal: a problem of a start saying the request is in doing gives way to the refusal of the move
    on the copy; anything else stays. Stand-in index programs, a folder for the copy, no repository."""

    SAID = 'not eligible: request:sample: status is doing, not to-do'

    def program(self, name, move):
        """A stand-in index program: its move runs the Python statement given; any other command prints nothing."""
        path = os.path.join(self.base, name)
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(f'import sys\nif "move" in sys.argv:\n    {move}\n')
        return path

    def refusal(self, program, problems):
        """in_progress_refusal of request:sample with the program and the problems given."""
        return requests.in_progress_refusal(program, self.base, 'sample', problems, statuses=STATUSES)

    def test_the_refusal_of_the_move_stands_for_the_eligible_line(self):
        """The move refused: its lines, "refused: " and its warnings left out."""
        program = self.program('refuses.py', 'print("warning: a word"); sys.exit("refused: request:sample is doing '
                               'on the work branch feat/one: in progress there")')  # fmt: skip
        self.assertEqual(self.refusal(program, [self.SAID]),
                         ['request:sample is doing on the work branch feat/one: in progress there'])  # fmt: skip

    def test_the_move_passing_keeps_the_problems(self):
        """The move made on the copy: the problems as they were."""
        program = self.program('passes.py', 'sys.exit(0)')
        self.assertEqual(self.refusal(program, [self.SAID]), [self.SAID])

    def test_another_problem_runs_no_move(self):
        """No problem saying the request is in doing: the problems as they were, the move never run."""
        program = self.program('never.py', 'open(sys.argv[0] + ".ran", "w").close()')
        problems = ['request:sample is not ready: give it ready=true first']
        self.assertEqual(self.refusal(program, problems), problems)
        self.assertEqual(self.refusal(program, []), [])
        self.assertFalse(os.path.exists(program + '.ran'))


class MergedByWorkTest(helpers.RepoCase):
    """merged_by_work: whether this work delivered a request, read from the "- work:" lines of its merged commits on a
    revision; work_line and work_place name a work as those lines do. A repository on trunk, no remote."""

    WORK = '- work: .work/clones/one'

    def setUp(self):
        """A repository on trunk with one commit."""
        super().setUp()
        self.path = os.path.join(self.base, 'billing-api')
        subprocess.run(['git', 'init', '-q', '-b', 'trunk', self.path], check=True)
        self.commit(self.path, 'README.md', '# billing-api\n', 'chore: first commit')

    def merged(self, name, *lines):
        """An empty commit "chore(requests): merged <name> into developer", its body the lines given."""
        body = '\n'.join(['- billing-api at 0123456789ab, the commit the merge judges', *lines])
        subprocess.run(['git', '-C', self.path, 'commit', '-q', '--allow-empty', '-m',
                        f'chore(requests): merged {name} into developer', '-m', body], check=True)  # fmt: skip

    def by(self, line, name='sample'):
        """merged_by_work of request:name on HEAD for the work line given."""
        return requests.merged_by_work(self.path, 'HEAD', name, line)

    def test_no_merged_commit_counts_as_this_work(self):
        """No merged commit of the request: as merged was before the line, this work's."""
        self.assertTrue(self.by(self.WORK))

    def test_a_merged_commit_with_no_work_line_counts_as_this_work(self):
        """Merged commits written before the line existed: this work's."""
        self.merged('sample')
        self.assertTrue(self.by(self.WORK))
        self.assertTrue(self.by('- work: .work/clones/two'))

    def test_the_line_of_this_work_or_of_another(self):
        """The exact line of this work: True; only another work's: False, another work delivered it."""
        self.merged('sample', '- work: .work/clones/two')
        self.assertFalse(self.by(self.WORK))
        self.assertFalse(self.by('- work: .work/clones/tw'))
        self.merged('sample', self.WORK)
        self.assertTrue(self.by(self.WORK))

    def test_the_title_is_matched_as_text(self):
        """The title is grepped as fixed text: merged sample-two or a name another regex would match are other
        requests."""
        self.merged('sample-two', '- work: .work/clones/two')
        self.merged('a.b', '- work: .work/clones/two')
        self.assertTrue(self.by(self.WORK))
        self.assertTrue(self.by(self.WORK, name='axb'))
        self.assertFalse(self.by(self.WORK, name='a.b'))

    def test_work_line_and_place(self):
        """The works folder relative to the root, then the work."""
        root = os.path.join(self.base, 'root')
        works = os.path.join(root, '.work', 'clones')
        self.assertEqual(requests.work_place(works, root, 'one'), '.work/clones/one')
        self.assertEqual(requests.work_line(works, root, 'one'), self.WORK)
        self.assertEqual(requests.work_place(os.path.join(self.base, 'works'), root, 'one'), '../works/one')


class PendingShapeTest(unittest.TestCase):
    """pending_shape: the shape of the transition a title names, for a commit a stopped run left unpushed."""

    def test_each_title_and_its_shape(self):
        """start, put back, drop, start over, add (new or edited) and merged; any other title: None."""
        items = {('p', 'request:sample'): {'status': 'to-do', 'summary': 'a', 'path': 'x'},
                 ('s', 'request:sample'): {'status': 'to-do', 'summary': 'b', 'ready': True, 'path': 'x'},
                 ('p', 'request:done'): {'status': 'dev'}}  # fmt: skip

        def shape(title):
            """The shape pending_shape gives the title for the commit s on its parent p."""
            return requests.pending_shape(title, STATUSES, lambda commit, spec: items.get((commit, spec)), 'p', 's')

        cases = {
            'chore(requests): start sample': ['request:sample', '--to', 'doing'],
            'chore(requests): put back sample': ['request:sample', '--to', 'to-do'],
            'chore(requests): drop sample': ['request:sample', '--to', 'dropped', '--set', 'reason', '--set', 'by'],
            'chore(plans): drop idea': ['plan:idea', '--to', 'dropped', '--set', 'reason', '--set', 'by'],
            'chore(requests): start over sample': ['request:sample', '--edited'],
            'chore(requests): start over': ['request:over', '--to', 'doing'],
            'chore(requests): add new-one': ['request:new-one', '--add'],
            'chore(requests): add sample': ['request:sample', '--edited', '--set', 'ready', '--set', 'summary'],
            'chore(requests): merged sample into developer': ['request:sample', '--to', 'dev', '--set', 'repos'],
            'chore(requests): merged done into developer': ['request:done', '--set', 'repos'],
            'chore(requests): repair sample': ['request:sample', '--to', 'doing', '--repair'],
            'chore(requests): step s1 of sample': ['request:sample', '--set', 'steps'],
            'chore(requests): steps of sample': ['request:sample', '--set', 'steps', '--edited'],
            'chore(requests): reset steps of sample': ['request:sample', '--set', 'steps'],
        }
        for title, want in cases.items():
            self.assertEqual(shape(title), want, title)
        for title in ('feat: invoice total', 'chore(requests): start sample now', 'chore(requests): steps of',
                      'chore(requests): repair', 'chore(plans): repair idea', 'chore(requests): step s1 of',
                      'chore(requests): reset steps of',
                      'chore(requests): merged sample', 'chore(plans): start idea', 'chore(plans): drop'):  # fmt: skip
            self.assertIsNone(shape(title), title)
        self.assertEqual(requests.pending_shape('chore(requests): merged sample into developer', STATUSES,
                                                lambda commit, spec: items.get((commit, spec)), 'p', 's',
                                                body='- billing-api at 0123456789ab, the commit the merge judges'),
                         ['request:sample', '--to', 'dev', '--set', 'repos'])  # fmt: skip
        body = '- plan:p promoted -> archived\n- request:a main -> archived\n- request:b main -> archived\n'
        readme = '- archive/README.md written'
        self.assertEqual(requests.pending_shape('chore(archive): archive 2 requests and 1 plans', STATUSES,
                                                lambda c, s: None, 'p', 's', body=f'{body}{readme}'),
                         ['plan:p', 'request:a', 'request:b', '--to', 'plan=archived', '--to', 'request=archived',
                          '--new-file', 'archive/README.md'])  # fmt: skip
        self.assertEqual(
            requests.pending_shape(
                'chore(archive): archive 2 requests and 1 plans', STATUSES, lambda c, s: None, 'p', 's', body=body
            )[-1],
            'request=archived',
        )
        for title, text in (('chore(archive): archive 1 requests and 1 plans', body),
                            ('chore(archive): archive 0 requests and 0 plans', ''),
                            ('chore(archive): archive 2 requests and 1 plans', '')):  # fmt: skip
            self.assertIsNone(requests.pending_shape(title, STATUSES, lambda c, s: None, 'p', 's', body=text), title)
        drops = (('chore(requests): drop sample', 'request:sample'), ('chore(plans): drop idea', 'plan:idea'))
        for title, spec in drops:
            self.assertEqual(
                requests.pending_shape(
                    title, STATUSES, lambda c, s: None, 'p', 's', body='- reason: gone\n- substitute: other\n- moved: x'
                ),
                [spec, '--to', 'dropped', '--set', 'reason', '--set', 'by', '--references', 'other'],
            )
        for body in (
            '- in progress on the branch feat/sample',
            "- in progress on the branch feat/sample\n- started by the person's decision, out of: x",
        ):
            self.assertEqual(requests.pending_shape('chore(requests): start sample', STATUSES, lambda c, s: None, 'p',
                                                    's', body=body), ['request:sample', '--to', 'doing'])  # fmt: skip
        no_drop = requests.Statuses.of({'requests': 'requests', 'to_do': 'to-do', 'doing': 'doing',
                                        'delivered': 'dev'})  # fmt: skip
        self.assertIsNone(requests.pending_shape('chore(requests): drop sample', no_drop, lambda c, s: None, 'p', 's'))
        self.assertIsNone(requests.pending_shape('chore(plans): drop idea', no_drop, lambda c, s: None, 'p', 's'))

    def test_a_release_and_its_shape(self):
        """ "promote <n> requests to <status>": the requests its body lists, as many as the title counts, all to that
        status; a body that lists fewer, another status or a plan: None."""
        body = '- request:a dev -> qa\n- request:b dev -> qa'
        self.assertEqual(requests.pending_shape('chore(requests): promote 2 requests to qa', STATUSES,
                                                lambda c, s: None, 'p', 's', body=body),
                         ['request:a', 'request:b', '--to', 'qa'])  # fmt: skip
        for title, text in (('chore(requests): promote 3 requests to qa', body),
                            ('chore(requests): promote 2 requests to main', body),
                            ('chore(requests): promote 1 requests to qa', '- plan:a dev -> qa'),
                            ('chore(requests): promote 0 requests to qa', '')):  # fmt: skip
            self.assertIsNone(requests.pending_shape(title, STATUSES, lambda c, s: None, 'p', 's', body=text), title)


class ReleaseOperationTest(RequestsCase):
    """release_operation and stage_release: the requests the index's reached gives moved to a released status."""

    def setUp(self):
        """The data root in a git repository: sample and other in dev, sample recording a commit of billing-api that
        its developer holds, other one it does not."""
        super().setUp()
        self.code, _ = self.repo()
        held = helpers.git(self.code, 'rev-parse', 'HEAD')
        self.later = self.commit(self.code, 'invoice.txt', 'total\n')
        helpers.git(self.code, 'reset', '-q', '--hard', held)
        self.held = held
        for name, sha in (('sample', held), ('other', self.later)):
            self.ix('move', f'request:{name}', 'dev')
            self.ix('set', f'request:{name}', f'repos=[{{"name":"billing-api","sha":"{sha}"}}]')
        helpers.git(self.base, 'init', '-q', '-b', 'developer', self.data)
        helpers.git(self.data, 'add', '-A')
        helpers.git(self.data, 'commit', '-q', '-m', 'chore: the requests')

    def test_release_operation(self):
        """sample moves to qa: the title counts it, the body names it, the shape --to qa; other is told left with why;
        nothing reached: nothing to move."""
        told = {}
        move = transition.Move('chore(requests): promote requests to qa')
        requests.release_operation(INDEX, self.data, 'qa', f'{self.code}={self.held}', told, ARGS)(move)
        self.assertEqual((move.title, move.body, move.shape),
                         ('chore(requests): promote 1 requests to qa', '- request:sample dev -> qa',
                          ['request:sample', '--to', 'qa']))  # fmt: skip
        self.assertEqual(told['moved'], [('request:sample', 'dev')])
        self.assertEqual([spec for spec, _ in told['left']], ['request:other'])
        self.assertEqual((self.status('sample'), self.status('other')), ('qa', 'dev'))
        empty = transition.Move('x')
        requests.release_operation(INDEX, self.data, 'qa', f'{self.code}={self.held}', {}, ARGS)(empty)
        self.assertTrue(empty.nothing)

    def test_stage_release(self):
        """The moves written and staged, nothing else; a data root with a change not committed: refused, nothing
        staged."""
        notes = os.path.join(self.data, 'notes.txt')
        with open(notes, 'w', encoding='utf-8') as handle:
            handle.write('x\n')
        with self.assertRaises(common.Refused):
            requests.stage_release(self.data, '.', INDEX, 'qa', f'{self.code}={self.held}', ARGS)
        self.assertEqual(self.status('sample'), 'dev')
        os.remove(notes)
        moved, left = requests.stage_release(self.data, '.', INDEX, 'qa', f'{self.code}={self.held}', ARGS)
        self.assertEqual((moved, [spec for spec, _ in left]), ([('request:sample', 'dev')], ['request:other']))
        self.assertEqual(
            helpers.git(self.data, 'diff', '--cached', '--name-only', '--no-renames').splitlines(),
            ['requests/dev/sample.md', 'requests/index.json', 'requests/qa/sample.md'],
        )
        self.assertEqual(helpers.git(self.data, 'diff', '--name-only'), '')
