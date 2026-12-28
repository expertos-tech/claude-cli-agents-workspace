"""Tests of the command line, workbranch/workbranch.py, run by its path as a caller runs it, on throwaway repositories
with a bare origin and a profile written for each test (entry_support.py). The moves of the requests: open --request,
merged, discard, drop and index on a data root inside the work repository; start, repair, drop and archive on a data
root of its own. Invented data only (billing-api)."""

import json
import os
import subprocess
import sys

import helpers
from entry_support import ENTRY, STATUSES, EntryCase, OwnRoot, assert_left_alone, stays_line
from helpers import git


class RequestsTest(EntryCase):
    """open --request, merged, discard, drop and index, on a data root inside the work repository."""

    def test_start_open_and_merged(self):
        """open --request starts the request in the work branch and links the work; merged records the move to dev
        in the work branch, pushed by its hook."""
        self.assertIn('chore(requests): start sample', self.ok('open', 'feat/sample', '--request', 'sample',
                                                                session='s-1'))  # fmt: skip
        self.assertEqual(self.status_on_origin('sample'), 'to-do')
        message = git(self.origin, 'log', '-1', '--format=%B', 'feat/sample')
        self.assertTrue(message.endswith('[#automatic-agent-commit]'), message)
        self.assertIn('request=data/requests/doing/sample.md', self.ok('status', 'sample'))
        code, _, err = self.wb('open', 'feat/sample-again', '--request', 'sample')
        self.assertEqual(code, 1)
        self.assertIn('is in progress in', err)
        out = self.ok('merged', 'sample')
        self.assertIn('merged: request:sample recorded in feat/sample', out)
        path = self.path_of('sample')
        self.assertEqual(git(path, 'log', '-1', '--format=%s'), 'chore(requests): merged sample into developer')
        self.assertEqual(self.on_remote('feat/sample'), git(path, 'rev-parse', 'HEAD'))
        self.assertIn('recorded merged already', self.ok('merged', 'sample'))

    def test_a_path_in_the_folder_of_another_status(self):
        """open --request with the path of the to-do folder of a request in doing: exit 1 naming where it is, nothing
        created; the path of its doing folder opens the work linked to it."""
        self.started('request:sample')
        to_do = os.path.join(self.data, 'requests', 'to-do', 'sample.md')
        want = ('refused: request:sample is doing (data/requests/doing/sample.md), not in data/requests/to-do/; '
                'nothing was created')  # fmt: skip
        for argv in (('open', 'feat/sample', '--request', to_do),):
            code, _, err = self.wb(*argv)
            self.assertEqual((code, err.strip()), (1, want), argv)
        self.assertFalse(os.path.exists(os.path.join(self.works, 'sample')))
        doing = os.path.join(self.data, 'requests', 'doing', 'sample.md')
        self.ok('open', 'feat/sample', '--request', os.path.relpath(doing))
        self.assertIn('request=data/requests/doing/sample.md', self.ok('status', 'sample'))
        self.assertIn('recorded in feat/sample', self.ok('merged', 'sample', '--request', 'request:sample.md'))

    def test_discard_puts_the_request_back(self):
        """discard removes the work whatever it holds and puts its request back to to-do in its branch, pushed; the
        branch stays."""
        self.ok('open', 'feat/sample', '--request', 'sample')
        self.commit(self.path_of('sample'), 'invoice.txt', 'total\n')
        out = self.ok('discard', 'sample')
        self.assertIn('chore(requests): put back sample', out)
        self.assertIn('request: data/requests/to-do/sample.md (to-do again, in feat/sample', out)
        text = git(self.origin, 'show', 'feat/sample:data/requests/index.json')
        self.assertEqual(next(i['status'] for i in json.loads(text)['items'] if i['name'] == 'sample'), 'to-do')
        self.assertFalse(os.path.exists(os.path.join(self.works, 'sample')))
        self.assertNotEqual(self.on_remote('feat/sample'), '')

    def test_close_says_a_request_still_in_progress(self):
        """A work whose request is still in doing closes with an attention line after "closed:"; once its request
        left doing, none."""
        self.started('sample')
        self.ok('open', 'feat/sample', '--request', 'sample')
        sha = self.commit(self.path_of('sample'), 'invoice.txt', 'total\n')
        git(self.origin, 'update-ref', 'refs/heads/developer', sha)
        code, out, err = self.wb('close', 'sample')
        self.assertEqual(code, 0, out + err)
        self.assertIn('closed: sample', out)
        self.assertIn('attention: request:sample is still in progress (doing)', err)
        git(self.root, 'pull', '-q', '--ff-only', 'origin', 'developer')
        self.started('other', '--start-anyway')
        self.ok('open', 'feat/other', '--request', 'other')
        self.ok('merged', 'other')
        path = self.path_of('other')
        git(self.origin, 'update-ref', 'refs/heads/developer', git(path, 'rev-parse', 'HEAD'))
        git(self.root, 'pull', '-q', '--ff-only', 'origin', 'developer')
        self.assertEqual(self.status_on_origin('other'), 'dev')
        code, out, err = self.wb('close', 'other')
        self.assertEqual(code, 0, out + err)
        self.assertIn('closed: other', out)
        self.assertNotIn('still in progress', err)

    def test_a_merged_branch_stays_on_the_remote_while_the_folder_does(self):
        """The folder goes first, then the remote branch: a folder that cannot be removed leaves the branch there."""
        self.ok('open', 'feat/sample')
        sha = self.commit(self.path_of('sample'), 'invoice.txt', 'total\n')
        git(self.origin, 'update-ref', 'refs/heads/developer', sha)
        code = ('import runpy, sys\nsys.path.insert(0, sys.argv.pop(1))\nfrom workbranch import life\n'
                'life.remove_folder = lambda folder: False\nsys.argv = sys.argv[1:]\n'
                'runpy.run_path(sys.argv[0], run_name="__main__")\n')  # fmt: skip
        folder = os.path.dirname(os.path.dirname(ENTRY))
        words = [sys.executable, '-I', '-B', '-c', code, folder, ENTRY, '--profile', self.profile, 'close', 'sample']
        done = subprocess.run(words, capture_output=True, text=True, stdin=subprocess.DEVNULL, check=False)
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn('could not be removed in full: run close again', done.stderr)
        self.assertNotEqual(self.on_remote('feat/sample'), '')

    def test_start_over_keeps_the_request_in_doing(self):
        """start-over deletes the branch, removes the work, leaves the request in doing and prints the next open."""
        self.started('sample')
        self.ok('open', 'feat/sample', '--request', 'sample')
        self.commit(self.path_of('sample'), 'invoice.txt', 'total\n')
        out = self.ok('start-over', 'sample')
        self.assertNotIn('put back', out)
        self.assertIn('started over: sample; request:sample stays in progress', out)
        self.assertIn('next: open feat/sample --request sample', out)
        self.assertEqual(self.status_on_origin('sample'), 'doing')
        self.assertEqual(self.on_remote('feat/sample'), '')
        self.assertFalse(os.path.exists(os.path.join(self.works, 'sample')))
        self.ok('open', 'feat/sample', '--request', 'sample')

    def test_drop_and_index(self):
        """drop moves a request in to-do to dropped with its reason, in a work branch of its own; one in doing is
        refused; index passes through."""
        self.started('sample')
        code, _, err = self.wb('drop', 'sample', '--reason', 'replaced')
        self.assertEqual(code, 1)
        self.assertIn('only a request in to-do drops', err)
        self.ok('drop', 'other', '--reason', 'replaced by  sample', '--substitute', 'sample')
        self.assertEqual(self.status_on_origin('other'), 'to-do')
        body = git(self.origin, 'log', '-1', '--format=%B', 'docs/drop-other')
        self.assertIn('- reason: replaced by sample\n- substitute: sample', body)
        out = self.ok('index', '--work', 'drop-other', 'show', 'request:other', '--json')
        self.assertEqual(json.loads(out)['item']['status'], 'dropped')
        code, _, _ = self.wb('index', 'show', 'request:none', '--json')
        self.assertEqual(code, 2)

    def test_drop_needs_a_drop_rule_in_the_index_configuration(self):
        """An index configuration with no drop rule for requests: the drop is refused by the index program's drop,
        exit 1, naming the missing rule, nothing committed or pushed, the request still in to-do."""
        with open(helpers.INDEX_CONFIG, encoding='utf-8') as handle:
            config = json.load(handle)
        del config['kinds']['request']['drop']
        file = os.path.join(self.base, 'no-drop.json')
        with open(file, 'w', encoding='utf-8') as handle:
            json.dump(config, handle)
        profile = self.write_profile('no-drop-profile.json', index_config=file)
        before = git(self.origin, 'rev-parse', 'developer')
        code, out, err = self.wb('drop', 'other', '--reason', 'replaced', profile=profile)
        self.assertEqual(code, 1, out + err)
        self.assertIn('index drop request:other refused: the configuration has no drop for request', err)
        self.assertEqual(git(self.origin, 'rev-parse', 'developer'), before)
        self.assertEqual(self.status_on_origin('other'), 'to-do')


class StartTest(OwnRoot, EntryCase):
    """start, on a data root of its own with a bare origin: the commit made in a temporary clone of that origin and
    pushed from it, the checkout following; held by its order, its branch, the forms of a request, and a start a
    stopped run left unpushed in the checkout, never sent by the next transition."""

    def test_start_held_by_its_order(self):
        """other waits for sample: refused naming the decision; --start-anyway starts it, the reason in the body."""
        code, _, err = self.wb('start', 'other')
        self.assertEqual(code, 1)
        self.assertIn("request:other starts only with the person's decision: after request:sample (in to-do)", err)
        self.assertEqual(self.status_on_origin('other'), 'to-do')
        self.started('other', '--start-anyway')
        self.assertEqual(self.status_on_origin('other'), 'doing')
        self.assertIn("started by the person's decision", git(self.origin, 'log', '-1', '--format=%B', 'developer'))

    def test_start_names_its_branch(self):
        """start --branch: the body line, then the next open with the program's name (or the profile's command)."""
        out = self.ok('start', 'sample', '--branch', 'feat/sample')
        self.assertEqual(out.splitlines()[-1], 'request: data/requests/doing/sample.md (in progress); next: '
                                               'workbranch.py open feat/sample --request sample')  # fmt: skip
        self.assertEqual(
            git(self.origin, 'log', '-1', '--format=%b', 'developer').strip(), '- in progress on the branch feat/sample'
        )
        named = self.write_profile('named.json', command='bash tools/work.sh')
        out = self.ok('start', 'other', '--branch', 'fix/other', '--start-anyway', profile=named)
        self.assertTrue(out.endswith('; next: bash tools/work.sh open fix/other --request other\n'), out)
        body = git(self.origin, 'log', '-1', '--format=%b', 'developer')
        self.assertTrue(
            body.startswith("- in progress on the branch fix/other\n- started by the person's decision"), body
        )

    def test_start_with_no_branch(self):
        """With no --branch: no body, and the next open leaves the branch to be written."""
        lines = self.ok('start', 'sample').splitlines()
        self.assertTrue(lines[-1].endswith(' open <type>/<slug> --request sample'), lines)
        self.assertEqual(git(self.origin, 'log', '-1', '--format=%b', 'developer').strip(), '')

    def test_start_refuses_a_branch_the_profile_does_not_take(self):
        """A type outside the profile's branch_types, or a branch the flow refuses: exit 1, nothing moved; the dry
        run checks it too and names the next open."""
        before = git(self.origin, 'rev-parse', 'developer')
        narrow = self.write_profile('narrow.json', branch_types=['feat', 'fix'])
        for argv in (('--branch', 'docs/sample'), ('--branch', 'developer')):
            code, out, err = self.wb('start', 'sample', *argv, profile=narrow)
            self.assertEqual(code, 1, out + err)
            self.assertEqual(out, '')
        self.assertIn(
            'not one of the types accepted here: feat, fix',
            self.wb('start', 'sample', '--branch', 'docs/sample', profile=narrow)[2],
        )
        self.assertEqual(self.wb('start', 'sample', '--branch', 'docs/sample', profile=narrow, dry_run=True)[0], 1)
        self.assertEqual(git(self.origin, 'rev-parse', 'developer'), before)
        self.assertEqual(self.status_on_origin('sample'), 'to-do')
        out = self.ok('start', 'sample', '--branch', 'feat/sample', profile=narrow, dry_run=True)
        self.assertEqual(out.splitlines()[-1], 'dry-run: next: workbranch.py open feat/sample --request sample')

    def test_the_forms_of_a_request_give_the_same_commit(self):
        """start with <name>, <name>.md, request:<name> and the file's path (absolute, relative) makes the same commit
        (title, body, change); request:<name>.md.txt, another kind and a path out of to-do and doing exit 2."""
        before = git(self.origin, 'rev-parse', 'developer')
        file = os.path.join(self.data, 'requests', 'to-do', 'sample.md')
        made = []
        for form in ('sample', 'sample.md', 'request:sample', 'request:sample.md', file, os.path.relpath(file)):
            self.assertIn('chore(requests): start sample', self.ok('start', form), form)
            made.append((git(self.origin, 'log', '-1', '--format=%B', 'developer'),
                         git(self.origin, 'diff', before, 'developer')))  # fmt: skip
            git(self.origin, 'update-ref', 'refs/heads/developer', before)
            git(self.root, 'reset', '-q', '--hard', before)
        self.assertEqual(len(set(made)), 1, made)
        self.assertIn('data/requests/doing/sample.md', made[0][1])
        other = os.path.join(self.data, 'requests', 'dev', 'sample.md')
        for form in ('request:sample.md.txt', 'sample.md.txt', 'plan:sample', 'sample!', other, 'requests/x.md'):
            code, _, err = self.wb('start', form)
            self.assertEqual(code, 2, (form, err))
            self.assertTrue(err.startswith('error: '), err)
        self.assertEqual(git(self.origin, 'rev-parse', 'developer'), before)

    def stopped_start(self, name='sample'):
        """The start of a request committed on the root's developer and never pushed (its push failed); its sha."""
        done = helpers.index(self.data, 'move', f'request:{name}', 'doing')
        self.assertEqual(done.returncode, 0, done.stderr)
        git(self.root, 'add', '-A', 'data')
        git(self.root, 'commit', '-q', '-m', f'chore(requests): start {name}')
        return git(self.root, 'rev-parse', 'HEAD')

    def test_a_start_left_unpushed_is_never_pushed(self):
        """A start a stopped run left on the checkout's branch: the next transition never pushes it; the drop is made
        on origin's developer alone and pushed, the checkout stays on its own commit, one attention line."""
        before = git(self.origin, 'rev-parse', 'developer')
        left = self.stopped_start()
        code, out, err = self.wb('drop', 'other', '--reason', 'replaced')
        self.assertEqual(code, 0, out + err)
        self.assertNotIn('pushed: chore(requests): start sample', out)
        assert_left_alone(self, self.root, self.origin, left, before, 'chore(requests): drop other', err)
        self.assertEqual((self.status_on_origin('sample'), self.status_on_origin('other')), ('to-do', 'dropped'))

    def test_a_start_left_unpushed_with_no_scanner(self):
        """The same with no scanner in the profile: the commit left is never read, the drop goes alone."""
        self.profile = self.write_profile(scanner=None)
        before = git(self.origin, 'rev-parse', 'developer')
        left = self.stopped_start()
        code, out, err = self.wb('drop', 'other', '--reason', 'replaced')
        self.assertEqual(code, 0, out + err)
        self.assertNotIn('only with a scanner', err)
        assert_left_alone(self, self.root, self.origin, left, before, 'chore(requests): drop other', err)

    def stopped_start_anyway(self, accepted):
        """The start of other by the person's decision, accepted written by hand as the accepted of the history entry
        of its move, committed and never pushed; its sha."""
        done = helpers.index(self.data, 'move', 'request:other', 'doing', '--start-anyway')
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn('accepted: ', done.stdout)
        file = os.path.join(self.data, 'requests', 'index.json')
        with open(file, encoding='utf-8') as handle:
            data = json.load(handle)
        item = next(item for item in data['items'] if item['name'] == 'other')
        if item.get('history'):
            item['history'][-1]['accepted'] = accepted
        else:
            item['history'] = [{'from': 'to-do', 'to': 'doing', 'accepted': accepted}]
        with open(file, 'w', encoding='utf-8') as handle:
            json.dump(data, handle, indent=2)
            handle.write('\n')
        git(self.root, 'add', '-A', 'data')
        git(self.root, 'commit', '-q', '-m', 'chore(requests): start other')
        return git(self.root, 'rev-parse', 'HEAD')

    def test_a_start_anyway_left_unpushed_never_leaves(self):
        """A start left unpushed whose history entry holds a key in accepted: never pushed, so its key never leaves;
        the start of sample made on origin's developer alone, scanned and pushed."""
        self.profile = self.write_profile(
            scanner=[self.script('scan.sh', 'if git -C "$1" log -p $2 | grep -q "^+.*AKIA"; then '
                                            'echo "scan: a key"; exit 1; fi; exit 0')])  # fmt: skip
        before = git(self.origin, 'rev-parse', 'developer')
        left = self.stopped_start_anyway('order; key AKIA0000')
        code, out, err = self.wb('start', 'sample')
        self.assertEqual(code, 0, out + err)
        assert_left_alone(self, self.root, self.origin, left, before, 'chore(requests): start sample', err)
        self.assertEqual((self.status_on_origin('sample'), self.status_on_origin('other')), ('doing', 'to-do'))
        self.assertNotIn('AKIA', git(self.origin, 'log', '-p', 'developer'))


class RepairTest(OwnRoot, EntryCase):
    """repair: a request delivered with a step not done back to doing; every step done, another status, no reason,
    refused; a repair left unpushed never pushed by the next transition."""

    STEPS = '[{"id": "step1", "status": "done"}, {"id": "step2", "status": "to-do"}]'

    def setUp(self):
        """sample delivered (dev) with step2 not done, on origin's developer."""
        super().setUp()
        self.deliver('sample', self.STEPS)

    def deliver(self, name, steps):
        """Moves request:name to dev with the steps given, committed and pushed to origin's developer."""
        for args in (('set', f'request:{name}', f'steps={steps}'), ('move', f'request:{name}', 'dev')):
            done = helpers.index(self.data, *args)
            self.assertEqual(done.returncode, 0, done.stderr)
        git(self.root, 'add', '-A', 'data')
        git(self.root, 'commit', '-q', '-m', f'chore: deliver {name}')
        git(self.root, 'push', '-q', 'origin', 'developer')

    def test_a_delivered_request_with_a_step_not_done(self):
        """One commit, pushed, its title and reason; the request in doing; the next step named."""
        before = git(self.origin, 'rev-parse', 'developer')
        out = self.ok('repair', 'sample', '--reason', 'step2  was never done', session='s-1')
        self.assertIn('chore(requests): repair sample: ', out)
        self.assertIn('repaired: request:sample dev -> doing', out)
        self.assertIn('next step of request:sample: step2 (to-do)', out)
        self.assertIn('request: data/requests/doing/sample.md (in progress again); next: workbranch.py open '
                      '<type>/<slug> --request sample, a new work branch', out)  # fmt: skip
        self.assertEqual(git(self.origin, 'rev-parse', 'developer^'), before)
        self.assertEqual(git(self.origin, 'rev-parse', 'developer'), git(self.root, 'rev-parse', 'HEAD'))
        self.assertEqual(git(self.origin, 'log', '-1', '--format=%B', 'developer').strip(),
                         'chore(requests): repair sample\n\n- reason: step2 was never done\n\n'
                         '[#automatic-agent-commit]')  # fmt: skip
        self.assertEqual(self.status_on_origin('sample'), 'doing')
        if helpers.REAL:
            text = git(self.origin, 'show', 'developer:data/requests/index.json')
            item = next(i for i in json.loads(text)['items'] if i['name'] == 'sample')
            want = {'from': 'dev', 'to': 'doing', 'reason': 'step2 was never done', 'repair': True}
            self.assertEqual(item['history'][-1], want)

    def test_the_next_step_in_the_profile_word(self):
        """With the profile's steps, the line of the next step uses its word."""
        words = {'statuses': ['to-do', 'doing', 'done'], 'unit': 'stage', 'merge': '/merge'}
        out = self.ok(
            'repair', 'sample', '--reason', 'step2 left', profile=self.write_profile('words.json', steps=words)
        )
        self.assertIn('next stage of request:sample: step2 (to-do)', out)

    def test_refusals(self):
        """Every step done, another status, an unknown request: exit 1; no reason or a blank one: exit 2; nothing
        committed or pushed."""
        self.deliver('other', '[{"id": "step1", "status": "done"}]')
        before = git(self.origin, 'rev-parse', 'developer')
        for args, code, said in (
            (('other', '--reason', 'r'), 1, 'every step of request:other is done on origin/developer'),
            (('sample',), 2, 'repair needs --reason <text>'),
            (('sample', '--reason', '  '), 2, 'repair needs --reason <text>'),
            (('none', '--reason', 'r'), 1, 'request:none cannot be repaired'),
        ):
            with self.subTest(args=args):
                got, out, err = self.wb('repair', *args)
                self.assertEqual(got, code, out + err)
                self.assertIn(said, err)
        self.ok('repair', 'sample', '--reason', 'step2 left')
        before = git(self.origin, 'rev-parse', 'developer')
        code, out, err = self.wb('repair', 'sample', '--reason', 'again')
        self.assertEqual(code, 1, out + err)
        self.assertIn('request:sample is in doing on origin/developer, not dev: only a request in dev with a step not '
                      'done is repaired', err)  # fmt: skip
        self.assertEqual(git(self.origin, 'rev-parse', 'developer'), before)
        self.assertEqual(git(self.root, 'rev-parse', 'HEAD'), before)
        self.assertEqual(git(self.root, 'status', '--porcelain'), '')

    def test_dry_run(self):
        """--dry-run: the checks and what it would commit, nothing committed."""
        before = git(self.origin, 'rev-parse', 'developer')
        out = self.ok('repair', 'sample', '--reason', 'r', dry_run=True)
        self.assertIn('dry-run: would commit chore(requests): repair sample on origin/developer', out)
        self.assertEqual((git(self.origin, 'rev-parse', 'developer'), git(self.root, 'rev-parse', 'HEAD')),
                         (before, before))  # fmt: skip

    def test_a_repair_left_unpushed_is_never_pushed(self):
        """A repair a stopped run left on the checkout's branch: the next transition never pushes it, the drop alone
        on origin's developer, the checkout as it was."""
        before = git(self.origin, 'rev-parse', 'developer')
        done = helpers.index(self.data, 'move', 'request:sample', 'doing', '--repair', '--reason', 'step2 left')
        self.assertEqual(done.returncode, 0, done.stderr)
        git(self.root, 'add', '-A', 'data')
        git(self.root, 'commit', '-q', '-m', 'chore(requests): repair sample', '-m', '- reason: step2 left')
        left = git(self.root, 'rev-parse', 'HEAD')
        code, out, err = self.wb('drop', 'other', '--reason', 'replaced')
        self.assertEqual(code, 0, out + err)
        assert_left_alone(self, self.root, self.origin, left, before, 'chore(requests): drop other', err)
        self.assertEqual((self.status_on_origin('sample'), self.status_on_origin('other')), ('dev', 'dropped'))


class DropTest(OwnRoot, EntryCase):
    """drop: the reason and the substitute optional, --by, a plan, a request a work records, a drop left unpushed
    (never pushed by the next transition)."""

    def body_on_origin(self):
        """The title and body of the last commit of origin's developer."""
        return git(self.origin, 'log', '-1', '--format=%B', 'developer').strip()

    def history_of(self, spec):
        """The last history entry of spec in origin's developer (the real index keeps it; the stand-in keeps none)."""
        kind, _, name = spec.partition(':')
        text = git(self.origin, 'show', f'developer:data/{kind}s/index.json')
        item = next(i for i in json.loads(text)['items'] if (i['kind'], i['name']) == (kind, name))
        return (item.get('history') or [{}])[-1]

    def test_no_reason(self):
        """No --reason: one transition commit with no reason line, exit 0; a blank reason is none."""
        before = git(self.origin, 'rev-parse', 'developer')
        self.assertIn('chore(requests): drop other: ', self.ok('drop', 'other'))
        self.assertEqual(self.body_on_origin(), 'chore(requests): drop other')
        self.assertEqual(git(self.origin, 'rev-parse', 'developer^'), before)
        self.assertEqual(self.status_on_origin('other'), 'dropped')
        if helpers.REAL:
            self.assertEqual(self.history_of('request:other'), {'from': 'to-do', 'to': 'dropped'})
        self.ok('drop', 'request:sample', '--reason', '   ')
        self.assertEqual(self.body_on_origin(), 'chore(requests): drop sample')

    def test_reason_and_substitute_or_by(self):
        """--reason with --substitute: both lines, as before; --by is the same option; both given: a usage error."""
        code, _, err = self.wb('drop', 'other', '--substitute', 'sample', '--by', 'sample')
        self.assertEqual(code, 2, err)
        self.ok('drop', 'other', '--reason', 'replaced', '--by', 'sample')
        self.assertEqual(self.body_on_origin(),
                         'chore(requests): drop other\n\n- reason: replaced\n- substitute: sample')  # fmt: skip
        if helpers.REAL:
            self.assertEqual(self.history_of('request:other'),
                             {'from': 'to-do', 'to': 'dropped', 'reason': 'replaced', 'by': 'sample'})  # fmt: skip
        self.ok('drop', 'sample', '--substitute', 'other')
        self.assertEqual(
            self.body_on_origin(),
            'chore(requests): drop sample\n\n- substitute: other\n'
            '- moved: request:other after sample -> none (the substitute itself)',
        )

    def add_more(self, *requests):
        """Adds requests in to-do ((name, field=value...) each), committed and pushed."""
        for name, *fields in requests:
            path = os.path.join(self.data, 'requests', 'to-do', f'{name}.md')
            with open(path, 'w', encoding='utf-8') as handle:
                handle.write(f'# {name} of billing-api\n')
            done = helpers.index(self.data, 'add', 'request', name, 'ready=true', *fields)
            self.assertEqual(done.returncode, 0, done.stderr)
        git(self.root, 'add', '-A')
        git(self.root, 'commit', '-q', '-m', 'chore: more requests')
        git(self.root, 'push', '-q', 'origin', 'developer')

    def item_on_origin(self, name):
        """request:name in the index of origin's developer."""
        text = git(self.origin, 'show', 'developer:data/requests/index.json')
        return next(item for item in json.loads(text)['items'] if item['name'] == name)

    def test_by_moves_the_references(self):
        """drop a --by d: b's after [a required] becomes [d required], c's notWith [a] becomes [d], e naming both a
        and d keeps one entry for d, the stronger; one commit, shape ok, pushed, its body one line per item moved."""
        self.add_more(('a',), ('d',), ('b', 'after={"a": "required"}'), ('c', 'notWith={"a": "required"}'),
                      ('e', 'after={"a": "required", "d": "suggested"}'))  # fmt: skip
        before = git(self.origin, 'rev-parse', 'developer')
        moves = ['moved: request:b after a -> d', 'moved: request:c notWith a -> d', 'moved: request:e after a -> d']
        out = self.ok('drop', 'a', '--by', 'd', dry_run=True).splitlines()
        self.assertTrue(out[1].startswith('would be moved: request:a to-do -> dropped ('), out)
        self.assertEqual(out[2:], [f'would be {line}' for line in moves])
        self.assertEqual((git(self.origin, 'rev-parse', 'developer'), git(self.root, 'status', '--porcelain')),
                         (before, ''))  # fmt: skip
        out = self.ok('drop', 'a', '--by', 'd')
        self.assertIn('chore(requests): drop a: ', out)
        self.assertTrue(out.splitlines()[-4].startswith('moved: request:a to-do -> dropped ('), out)
        self.assertEqual(out.splitlines()[-3:], moves)
        self.assertEqual(git(self.origin, 'rev-parse', 'developer^'), before)
        self.assertEqual(git(self.root, 'rev-parse', 'developer'), git(self.origin, 'rev-parse', 'developer'))
        self.assertEqual(
            self.body_on_origin(),
            'chore(requests): drop a\n\n- substitute: d\n'
            '- moved: request:b after a -> d\n- moved: request:c notWith a -> d\n'
            '- moved: request:e after a -> d',
        )
        self.assertEqual(self.status_on_origin('a'), 'dropped')
        self.assertEqual(self.item_on_origin('b')['after'], {'d': 'required'})
        self.assertEqual(self.item_on_origin('c')['notWith'], {'d': 'required'})
        self.assertEqual(self.item_on_origin('e')['after'], {'d': 'required'})

    def test_no_by_keeps_the_references(self):
        """drop a with no --by: b and c unchanged."""
        self.add_more(('a',), ('b', 'after={"a": "required"}'), ('c', 'notWith={"a": "required"}'))
        self.ok('drop', 'a', '--reason', 'gone')
        self.assertEqual(self.body_on_origin(), 'chore(requests): drop a\n\n- reason: gone')
        self.assertEqual(self.item_on_origin('b')['after'], {'a': 'required'})
        self.assertEqual(self.item_on_origin('c')['notWith'], {'a': 'required'})

    def test_a_drop_by_left_unpushed(self):
        """A drop --by a stopped run committed and never pushed, its references moved: the next transition never
        pushes it, the start alone on origin's developer."""
        self.add_more(('a',), ('b', 'after={"a": "required"}'))
        before = git(self.origin, 'rev-parse', 'developer')
        done = helpers.index(self.data, 'drop', 'request:a', '--by', 'd')
        self.assertEqual(done.returncode, 0, done.stderr)
        git(self.root, 'add', '-A', 'data')
        git(self.root, 'commit', '-q', '-m', 'chore(requests): drop a', '-m',
            '- substitute: d\n- moved: request:b after a -> d')  # fmt: skip
        left = git(self.root, 'rev-parse', 'HEAD')
        code, out, err = self.wb('start', 'sample')
        self.assertEqual(code, 0, out + err)
        assert_left_alone(self, self.root, self.origin, left, before, 'chore(requests): start sample', err)
        self.assertEqual(self.status_on_origin('a'), 'to-do')

    def test_a_plan(self):
        """A plan in planning drops, "chore(plans): drop <name>"; dropped again it is refused; with no planning status
        in the profile, a plan is a usage error, and so is another kind."""
        code, _, err = self.wb('drop', 'plan:idea')
        self.assertEqual(code, 2, err)
        self.assertIn('plans are not dropped', err)
        self.assertEqual(self.wb('drop', 'step:idea')[0], 2)
        self.profile = self.write_profile(requests={**STATUSES, 'planning': 'planning', 'promoted': 'promoted'})
        path = os.path.join(self.data, 'plans', 'planning', 'idea.md')
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write('# idea of billing-api\n')
        self.assertEqual(helpers.index(self.data, 'add', 'plan', 'idea').returncode, 0)
        git(self.root, 'add', '-A')
        git(self.root, 'commit', '-q', '-m', 'chore: a plan')
        git(self.root, 'push', '-q', 'origin', 'developer')
        self.ok('drop', 'plan:idea', '--reason', 'out of scope')
        self.assertEqual(self.body_on_origin(), 'chore(plans): drop idea\n\n- reason: out of scope')
        code, _, err = self.wb('drop', 'plan:idea')
        self.assertEqual(code, 1, err)

    def test_a_request_a_work_records(self):
        """A request a work records is refused naming the work, nothing committed."""
        self.started('sample')
        self.ok('open', 'feat/sample', '--request', 'sample')
        before = git(self.origin, 'rev-parse', 'developer')
        code, _, err = self.wb('drop', 'sample')
        self.assertEqual(code, 1, err)
        self.assertIn('request:sample is recorded by the work sample', err)
        self.assertEqual(git(self.origin, 'rev-parse', 'developer'), before)

    def test_a_drop_with_no_reason_left_unpushed(self):
        """A drop with no reason a stopped run committed and never pushed: the next transition never pushes it."""
        before = git(self.origin, 'rev-parse', 'developer')
        done = helpers.index(self.data, 'drop', 'request:other')
        self.assertEqual(done.returncode, 0, done.stderr)
        git(self.root, 'add', '-A', 'data')
        git(self.root, 'commit', '-q', '-m', 'chore(requests): drop other')
        left = git(self.root, 'rev-parse', 'HEAD')
        code, out, err = self.wb('start', 'sample')
        self.assertEqual(code, 0, out + err)
        assert_left_alone(self, self.root, self.origin, left, before, 'chore(requests): start sample', err)
        self.assertEqual(self.status_on_origin('other'), 'to-do')


class ArchiveTest(OwnRoot, EntryCase):
    """archive: one transition commit moving the requests and plans in a final status to the archive."""

    def setUp(self):
        """The profile names the statuses of a plan too; the data root holds, besides sample and other in to-do, the
        requests a and b in main and the plan p in promoted, committed and pushed (with finals=True)."""
        super().setUp()
        self.profile = self.write_profile(requests={**STATUSES, 'planning': 'planning', 'promoted': 'promoted'})

    def finals(self):
        """Adds a and b in main and p in promoted, committed and pushed."""
        for kind, name, first, final in (('request', 'a', 'requests/to-do', 'main'),
                                         ('request', 'b', 'requests/to-do', 'main'),
                                         ('plan', 'p', 'plans/planning', 'promoted')):  # fmt: skip
            path = os.path.join(self.data, first, f'{name}.md')
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w', encoding='utf-8') as handle:
                handle.write(f'# {name} of billing-api\n')
            for args in (('add', kind, name), ('move', f'{kind}:{name}', final)):
                done = helpers.index(self.data, *args)
                self.assertEqual(done.returncode, 0, done.stderr)
        git(self.root, 'add', '-A')
        git(self.root, 'commit', '-q', '-m', 'chore: the finals')
        git(self.root, 'push', '-q', 'origin', 'developer')

    def archived_on_origin(self):
        """The kind:name of each item in the archive's index of origin's developer, sorted."""
        text = git(self.origin, 'show', 'developer:data/archive/index.json', check=False)
        return sorted(f'{i["kind"]}:{i["name"]}' for i in json.loads(text)['items']) if text else []

    def test_two_requests_and_a_plan(self):
        """Two requests in main and a promoted plan: one commit moving the three, with the README, pushed; the body
        lists each one."""
        self.finals()
        before = git(self.origin, 'rev-parse', 'developer')
        out = self.ok('archive', session='s-1')
        self.assertIn('chore(archive): archive 2 requests and 1 plans: ', out)
        self.assertIn('\nmoved: request:a main -> archived (', out)
        self.assertRegex(out, r'\narchived: .*request 2')
        self.assertEqual(git(self.origin, 'rev-parse', 'developer^'), before)
        self.assertEqual(self.archived_on_origin(), ['plan:p', 'request:a', 'request:b'])
        body = git(self.origin, 'log', '-1', '--format=%b', 'developer')
        self.assertEqual(
            body.splitlines()[:4],
            [
                '- plan:p promoted -> archived',
                '- request:a main -> archived',
                '- request:b main -> archived',
                '- archive/README.md written',
            ],
        )
        self.assertTrue(body.endswith('[#automatic-agent-commit]'), body)
        self.assertIn('# archive', git(self.origin, 'show', 'developer:data/archive/README.md'))
        self.assertEqual(git(self.root, 'status', '--porcelain'), '')
        self.assertIn('nothing to archive', self.ok('archive'))

    def test_nothing_to_archive(self):
        """Nothing in a final status: "nothing to archive", exit 0, no commit."""
        before = git(self.origin, 'rev-parse', 'developer')
        code, out, err = self.wb('archive')
        self.assertEqual((code, out.strip()), (0, 'nothing to archive'), err)
        self.assertEqual(git(self.origin, 'rev-parse', 'developer'), before)
        self.assertEqual(git(self.root, 'rev-parse', 'HEAD'), before)

    def test_a_file_not_committed_stays(self):
        """A file not committed in the data root's repository, outside the move: the archive is pushed from the
        temporary clone; the checkout stays as it was, one line naming the file."""
        self.finals()
        before = git(self.origin, 'rev-parse', 'developer')
        with open(os.path.join(self.root, 'notes.txt'), 'w', encoding='utf-8') as handle:
            handle.write('x\n')
        code, out, err = self.wb('archive')
        self.assertEqual(code, 0, out + err)
        self.assertIn(stays_line(self.root, left='notes.txt'), err)
        self.assertEqual(git(self.origin, 'rev-parse', 'developer^'), before)
        self.assertEqual(git(self.root, 'rev-parse', 'HEAD'), before)
        self.assertEqual(git(self.root, 'status', '--porcelain'), '?? notes.txt')
        self.assertTrue(os.path.isfile(os.path.join(self.data, 'requests', 'main', 'a.md')))

    def stopped_archive(self, readme):
        """The archive of the finals, its README written by hand with readme, committed as a stopped run leaves it and
        never pushed; its sha."""
        done = helpers.index(self.data, 'archive')
        self.assertEqual(done.returncode, 0, done.stderr)
        with open(os.path.join(self.data, 'archive', 'README.md'), 'w', encoding='utf-8') as handle:
            handle.write(readme)
        git(self.root, 'add', '-A', 'data')
        git(self.root, 'commit', '-q', '-m', 'chore(archive): archive 2 requests and 1 plans', '-m',
            '- plan:p promoted -> archived\n- request:a main -> archived\n- request:b main -> archived\n'
            '- archive/README.md written')  # fmt: skip
        return git(self.root, 'rev-parse', 'HEAD')

    def test_an_archive_left_unpushed_never_leaves(self):
        """An archive a stopped run committed and never pushed, its README holding a key: the next transition never
        pushes it, so the key never leaves; the drop alone on origin's developer, the checkout as it was."""
        self.finals()
        self.profile = self.write_profile(
            scanner=[self.script('scan.sh', 'if git -C "$1" log -p $2 | grep -q "^+.*AKIA"; then '
                                            'echo "scan: a key"; exit 1; fi; exit 0')],
            requests={**STATUSES, 'planning': 'planning', 'promoted': 'promoted'})  # fmt: skip
        before = git(self.origin, 'rev-parse', 'developer')
        left = self.stopped_archive('# archive\n\nkey AKIA0000\n')
        code, out, err = self.wb('drop', 'other', '--reason', 'replaced')
        self.assertEqual(code, 0, out + err)
        assert_left_alone(self, self.root, self.origin, left, before, 'chore(requests): drop other', err)
        self.assertEqual(self.archived_on_origin(), [])
        self.assertNotIn('AKIA', git(self.origin, 'log', '-p', 'developer'))

    def test_one_kind_days_dry_run_and_usage(self):
        """--dry-run says what it would commit and changes nothing; --days 1 finds nothing newer; --plans moves the
        plan alone; --plans with --requests is a usage error."""
        self.finals()
        before = git(self.origin, 'rev-parse', 'developer')
        out = self.ok('archive', dry_run=True)
        self.assertIn('dry-run: would commit chore(archive): archive 2 requests and 1 plans on origin/developer', out)
        self.assertIn('  request:a main -> archived', out)
        self.assertIn('\nwould be moved: request:a main -> archived (', out)
        self.assertRegex(out, r'\nwould be archived: .*request 2')
        self.assertEqual(git(self.root, 'status', '--porcelain'), '')
        self.assertEqual(self.ok('archive', '--days', '1').strip(), 'nothing to archive')
        self.assertEqual(git(self.origin, 'rev-parse', 'developer'), before)
        self.assertIn('chore(archive): archive 0 requests and 1 plans', self.ok('archive', '--plans'))
        self.assertEqual(self.archived_on_origin(), ['plan:p'])
        self.assertEqual(self.wb('archive', '--plans', '--requests')[0], 2)
