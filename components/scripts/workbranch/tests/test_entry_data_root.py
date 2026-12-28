"""Tests of the command line, workbranch/workbranch.py, run by its path as a caller runs it, on throwaway repositories
with a bare origin and a profile written for each test (entry_support.py). A data root in a repository of its own:
its transition commits unpushed when it has no remote, and a request written by hand, scanned and committed alone
before it moves. Invented data only (billing-api)."""

import datetime
import json
import os

import helpers
from entry_support import EntryCase
from helpers import git


class OwnDataRootTest(EntryCase):
    """A data root in a repository of its own with no remote: its transition commits sit on its branch, unpushed."""

    def test_start_and_merged_in_the_own_repository(self):
        """start and merged commit in the data repository; the work branch holds no move."""
        own = os.path.join(self.base, 'acme-data')
        git(self.base, 'init', '-q', '-b', 'main', own)
        self.add_requests(own)
        git(own, 'add', '-A')
        git(own, 'commit', '-q', '-m', 'chore: the requests')
        profile = self.write_profile('own.json', data_root={'in': 'own', 'repository': '../acme-data', 'path': '.',
                                                            'branch': 'main', 'remote': None})  # fmt: skip
        out = self.ok('start', 'sample', profile=profile)
        self.assertIn('committed, not pushed (no remote)', out)
        self.ok('open', 'feat/sample', '--request', 'sample', profile=profile)
        self.assertIn('request=acme-data/requests/doing/sample.md', self.ok('status', 'sample', profile=profile))
        self.ok('merged', 'sample', profile=profile)
        self.assertEqual(git(own, 'log', '-1', '--format=%s'), 'chore(requests): merged sample into developer')
        index = json.loads(git(own, 'show', 'main:requests/index.json'))
        item = next(i for i in index['items'] if i['name'] == 'sample')
        self.assertEqual((item['status'], item['repos'][0]['name']), ('dev', 'billing-api'))

    def test_start_over_writes_the_line_in_the_request(self):
        """A data root of its own: start-over writes "Discarded on <date>: started over." after the last Stopped
        section, in one transition commit; the request stays in doing."""
        own = os.path.join(self.base, 'acme-data')
        git(self.base, 'init', '-q', '-b', 'main', own)
        self.add_requests(own)
        file = os.path.join(own, 'requests', 'to-do', 'sample.md')
        with open(file, 'a', encoding='utf-8') as handle:
            handle.write(
                '\n## Stopped — 1 — 2026-01-02\n\nAt the tax.\n\n## Stopped — 2 — 2026-01-03\n\nAt the total.\n'
                '\n## Execution\n\nNone.\n'
            )
        git(own, 'add', '-A')
        git(own, 'commit', '-q', '-m', 'chore: the requests')
        profile = self.write_profile('own.json', data_root={'in': 'own', 'repository': '../acme-data', 'path': '.',
                                                            'branch': 'main', 'remote': None})  # fmt: skip
        self.started('sample', profile=profile)
        self.ok('open', 'feat/sample', '--request', 'sample', profile=profile)
        remote = self.on_remote('feat/sample')
        for changed in ('requests/index.json', 'requests/doing/sample.md'):
            with open(os.path.join(own, changed), 'a', encoding='utf-8') as handle:
                handle.write('\n')
            for dry_run in (True, False):
                code, out, err = self.wb('start-over', 'sample', profile=profile, dry_run=dry_run)
                self.assertEqual(code, 1, out + err)
                self.assertIn(f'{changed} has changes not committed', err)
                self.assertIn('nothing was deleted on any remote; the work stays', err)
                self.assertEqual(self.on_remote('feat/sample'), remote)
                self.assertTrue(os.path.isdir(self.path_of('sample')))
            git(own, 'checkout', '-q', '--', changed)
        out = self.ok('start-over', 'sample', profile=profile)
        self.assertIn('chore(requests): start over sample', out)
        self.assertIn('next: open feat/sample --request sample', out)
        self.assertEqual(git(own, 'log', '-1', '--format=%s'), 'chore(requests): start over sample')
        today = datetime.date.today().isoformat()
        with open(os.path.join(own, 'requests', 'doing', 'sample.md'), encoding='utf-8') as handle:
            text = handle.read()
        self.assertIn(f'At the total.\n\nDiscarded on {today}: started over.\n\n## Execution', text)
        self.assertEqual(text.count('Discarded on'), 1)
        marked = git(own, 'rev-parse', 'HEAD')
        self.ok('open', 'feat/sample', '--request', 'sample', profile=profile)
        self.assertNotIn('would commit', self.ok('start-over', 'sample', profile=profile, dry_run=True))
        self.assertNotIn('chore(requests)', self.ok('start-over', 'sample', profile=profile))
        self.assertEqual(git(own, 'rev-parse', 'HEAD'), marked, 'a section already marked: no second line')
        index = json.loads(git(own, 'show', 'main:requests/index.json'))
        self.assertEqual(next(i for i in index['items'] if i['name'] == 'sample')['status'], 'doing')
        self.assertEqual(self.on_remote('feat/sample'), '')


class HandRequestTest(EntryCase):
    """A data root in a repository of its own with a bare remote: a request written by hand and not
    committed is scanned, committed alone ("add"), then moved; so is the edit of one the branch has, by a start, while
    a merged takes it in its move."""

    def setUp(self):
        """The data repository acme-data on developer with its bare origin, the requests committed and pushed; a
        profile own.json naming it; a scanner that finds lines holding AKIA."""
        super().setUp()
        self.own, self.own_origin = self.repo('acme-data', permanents=('developer',))
        self.add_requests(self.own)
        git(self.own, 'add', '-A')
        git(self.own, 'commit', '-q', '-m', 'chore: the requests')
        git(self.own, 'push', '-q', 'origin', 'developer')
        self.scan = self.script('scan.sh', 'if git -C "$1" log -p $2 | grep -q "^+.*AKIA"; then echo "scan: a key"; '
                                           'exit 1; fi; exit 0')  # fmt: skip
        self.own_profile = self.write_profile('own.json', data_root={'in': 'own', 'repository': '../acme-data',
                                                                     'path': '.', 'branch': 'developer',
                                                                     'remote': 'origin'})  # fmt: skip

    def write_by_hand(self, name, text):
        """A request in to-do written by hand: its index entry and its file, not committed."""
        done = helpers.index(self.own, 'add', 'request', name, 'ready=true')
        self.assertEqual(done.returncode, 0, done.stderr)
        with open(os.path.join(self.own, 'requests', 'to-do', f'{name}.md'), 'w', encoding='utf-8') as handle:
            handle.write(text)

    def subjects(self, count):
        """The subjects of the last commits of origin's developer, newest first."""
        return git(self.own_origin, 'log', f'-{count}', '--format=%s', 'developer').splitlines()

    def test_a_request_written_by_hand_is_added_then_started(self):
        """Two commits, pushed: "add" of its two paths alone, then the start; the repository left clean."""
        self.write_by_hand('invoice-total', '# invoice total of billing-api\n')
        out = self.ok('start', 'invoice-total', profile=self.own_profile)
        self.assertIn('chore(requests): add invoice-total', out)
        self.assertIn('chore(requests): start invoice-total', out)
        self.assertEqual(self.subjects(2), ['chore(requests): start invoice-total',
                                            'chore(requests): add invoice-total'])  # fmt: skip
        added = git(self.own_origin, 'show', '--name-only', '--format=', 'developer^')
        self.assertEqual(added.splitlines(), ['requests/index.json', 'requests/to-do/invoice-total.md'])
        self.assertEqual(git(self.own, 'status', '--porcelain'), '')
        self.assertEqual(git(self.own, 'rev-parse', 'HEAD'), git(self.own_origin, 'rev-parse', 'developer'))

    def test_a_request_holding_a_secret_is_refused(self):
        """A secret in the file written by hand: refused naming it, nothing committed, the file kept."""
        self.write_by_hand('invoice-total', '# invoice total\n\nkey AKIA0000\n')
        head = git(self.own, 'rev-parse', 'HEAD')
        code, _, err = self.wb('start', 'invoice-total', profile=self.own_profile)
        self.assertEqual(code, 1, err)
        self.assertIn('requests/to-do/invoice-total.md holds a secret (the scan above); nothing changed', err)
        self.assertIn('scan: a key', err)
        self.assertEqual((git(self.own, 'rev-parse', 'HEAD'), git(self.own_origin, 'rev-parse', 'developer')),
                         (head, head))  # fmt: skip
        with open(os.path.join(self.own, 'requests', 'to-do', 'invoice-total.md'), encoding='utf-8') as handle:
            self.assertIn('AKIA0000', handle.read())

    def test_a_scanner_that_cannot_run_refuses(self):
        """No scanner at the profile's path: refused, the scan named as not run, nothing committed."""
        profile = self.write_profile('missing.json', scanner=[os.path.join(self.base, 'no-scanner.sh')],
                                     data_root={'in': 'own', 'repository': '../acme-data', 'path': '.',
                                                'branch': 'developer', 'remote': 'origin'})  # fmt: skip
        self.write_by_hand('invoice-total', '# invoice total\n')
        head = git(self.own, 'rev-parse', 'HEAD')
        code, _, err = self.wb('start', 'invoice-total', profile=profile)
        self.assertEqual(code, 1, err)
        self.assertIn('the secret scan of requests/index.json did not run (', err)
        self.assertEqual(git(self.own_origin, 'rev-parse', 'developer'), head)

    def test_a_request_file_git_ignores_is_refused(self):
        """The request's file ignored by git: refused, nothing committed."""
        with open(os.path.join(self.own, '.git', 'info', 'exclude'), 'a', encoding='utf-8') as handle:
            handle.write('/requests/to-do/invoice-total.md\n')
        self.write_by_hand('invoice-total', '# invoice total\n')
        head = git(self.own, 'rev-parse', 'HEAD')
        code, _, err = self.wb('start', 'invoice-total', profile=self.own_profile)
        self.assertEqual(code, 1, err)
        self.assertIn('requests/to-do/invoice-total.md is ignored by git', err)
        self.assertEqual(git(self.own_origin, 'rev-parse', 'developer'), head)

    def test_a_request_whose_file_is_out_of_git_is_refused(self):
        """The branch has the entry and not the file: merged and start refuse it, naming the file, nothing written."""
        self.started('sample', profile=self.own_profile)
        self.ok('open', 'feat/sample', '--request', 'sample', profile=self.own_profile)
        git(self.own, 'rm', '-q', '--cached', 'requests/doing/sample.md', 'requests/to-do/other.md')
        git(self.own, 'commit', '-q', '-m', 'chore: the files out of git')
        git(self.own, 'push', '-q', 'origin', 'developer')
        before = (git(self.own, 'rev-parse', 'HEAD'), git(self.own, 'status', '--porcelain', '-uall'))
        for words, file in ((('merged', 'sample'), 'requests/doing/sample.md'),
                            (('start', 'other', '--start-anyway'), 'requests/to-do/other.md')):  # fmt: skip
            code, out, err = self.wb(*words, profile=self.own_profile)
            self.assertEqual(code, 1, out + err)
            self.assertIn(f'{file} is not committed: commit it by path first; nothing was changed', err)
            self.assertEqual((git(self.own, 'rev-parse', 'HEAD'), git(self.own, 'status', '--porcelain', '-uall')),
                             before)  # fmt: skip

    def test_merged_of_a_request_the_index_does_not_have(self):
        """Whether it has steps left cannot be told: refused before anything is written."""
        self.ok('open', 'feat/sample', profile=self.own_profile)
        code, out, err = self.wb('merged', 'sample', '--request', 'none', profile=self.own_profile)
        self.assertEqual((code, out), (1, ''), err)
        self.assertIn('the index could not say whether request:none has steps left: ', err)

    def test_what_git_said_of_a_refused_commit_is_kept(self):
        """A hook of the data repository refuses the commit: its words in the refusal, the move put back."""
        hook = os.path.join(self.own, '.git', 'hooks', 'pre-commit')
        os.makedirs(os.path.dirname(hook), exist_ok=True)
        with open(hook, 'w', encoding='utf-8') as handle:
            handle.write('#!/bin/sh\necho "not on a holiday" >&2\nexit 1\n')
        os.chmod(hook, 0o755)
        code, out, err = self.wb('start', 'sample', profile=self.own_profile)
        self.assertEqual(code, 1, out + err)
        self.assertIn('the commit of chore(requests): start sample failed: rolled back; nothing was pushed:\n'
                      '  not on a holiday', err)  # fmt: skip
        self.assertEqual(git(self.own, 'status', '--porcelain'), '')

    def test_merged_carries_a_request_edited_by_hand(self):
        """The request file edited by hand while in doing: one commit, the merge recorded with the edit, said in its
        body; no "add"."""
        self.started('sample', profile=self.own_profile)
        self.ok('open', 'feat/sample', '--request', 'sample', profile=self.own_profile)
        with open(os.path.join(self.own, 'requests', 'doing', 'sample.md'), 'a', encoding='utf-8') as handle:
            handle.write('\n## Execution\n\n- merged\n')
        self.ok('merged', 'sample', profile=self.own_profile)
        self.assertEqual(self.subjects(2), ['chore(requests): merged sample into developer',
                                            'chore(requests): start sample'])  # fmt: skip
        self.assertIn('- the request file edited by hand, scanned for secrets first',
                      git(self.own_origin, 'log', '-1', '--format=%b', 'developer'))  # fmt: skip
        self.assertIn('- merged', git(self.own_origin, 'show', 'developer:requests/dev/sample.md'))

    def edit_waiting(self, text):
        """The work sample opened with no request, and the file of sample, in to-do, edited by hand (text added),
        not committed; returns the sha of origin's developer."""
        self.ok('open', 'feat/sample', profile=self.own_profile)
        with open(os.path.join(self.own, 'requests', 'to-do', 'sample.md'), 'a', encoding='utf-8') as handle:
            handle.write(text)
        return git(self.own_origin, 'rev-parse', 'developer')

    def test_merged_commits_a_request_edited_in_to_do_first(self):
        """merged of a request in to-do whose file was edited by hand: that file alone in its own "add" commit first,
        its body naming the work and the path, then the merge with the edit, both pushed together."""
        before = self.edit_waiting('\n## Execution\n\n- merged\n')
        out = self.ok('merged', 'sample', '--request', 'sample', profile=self.own_profile)
        self.assertIn('chore(requests): add sample', out)
        self.assertEqual(self.subjects(2), ['chore(requests): merged sample into developer',
                                            'chore(requests): add sample'])  # fmt: skip
        self.assertEqual(git(self.own_origin, 'rev-parse', 'developer~2'), before)
        self.assertEqual(git(self.own_origin, 'show', '--name-only', '--format=', 'developer^').splitlines(),
                         ['requests/to-do/sample.md'])  # fmt: skip
        self.assertIn('- written by merged for ../works/sample/billing-api',
                      git(self.own_origin, 'log', '-1', '--format=%b', 'developer^'))  # fmt: skip
        body = git(self.own_origin, 'log', '-1', '--format=%b', 'developer')
        self.assertIn('- work: ../works/sample', body)
        self.assertNotIn('edited by hand', body)
        self.assertIn('- merged', git(self.own_origin, 'show', 'developer:requests/dev/sample.md'))
        self.assertEqual(git(self.own, 'status', '--porcelain'), '')

    def test_merged_of_a_request_edited_in_to_do_with_a_secret(self):
        """The edit holds a secret: refused, nothing committed or pushed, the edit kept."""
        before = self.edit_waiting('\nkey AKIA0000\n')
        head = git(self.own, 'rev-parse', 'HEAD')
        code, out, err = self.wb('merged', 'sample', '--request', 'sample', profile=self.own_profile)
        self.assertEqual(code, 1, out + err)
        self.assertIn('requests/to-do/sample.md holds a secret (the scan above)', err)
        self.assertEqual((git(self.own, 'rev-parse', 'HEAD'), git(self.own_origin, 'rev-parse', 'developer')),
                         (head, before))  # fmt: skip
        self.assertEqual(git(self.own, 'status', '--porcelain'), 'M requests/to-do/sample.md')

    def test_merged_of_a_request_edited_in_to_do_whose_move_is_refused(self):
        """A commit-msg hook refusing the merge's commit: neither commit made nor pushed, the checkout as it was."""
        before = self.edit_waiting('\n## Execution\n\n- merged\n')
        hook = os.path.join(self.own, '.git', 'hooks', 'commit-msg')
        with open(hook, 'w', encoding='utf-8') as handle:
            handle.write('#!/bin/sh\nif grep -q "merged sample" "$1"; then echo "no merge today" >&2; exit 1; fi\n')
        os.chmod(hook, 0o755)
        head = git(self.own, 'rev-parse', 'HEAD')
        code, out, err = self.wb('merged', 'sample', '--request', 'sample', profile=self.own_profile)
        self.assertEqual(code, 1, out + err)
        self.assertIn('no merge today', err)
        self.assertEqual((git(self.own, 'rev-parse', 'HEAD'), git(self.own_origin, 'rev-parse', 'developer')),
                         (head, before))  # fmt: skip
        self.assertEqual(git(self.own, 'status', '--porcelain'), 'M requests/to-do/sample.md')

    def test_a_data_root_in_the_work_repository_is_unchanged(self):
        """A request written by hand in a data root inside the work repository: refused as before, nothing
        committed."""
        done = helpers.index(self.data, 'add', 'request', 'invoice-total', 'ready=true')
        self.assertEqual(done.returncode, 0, done.stderr)
        with open(os.path.join(self.data, 'requests', 'to-do', 'invoice-total.md'), 'w', encoding='utf-8') as handle:
            handle.write('# invoice total\n')
        head = git(self.root, 'rev-parse', 'HEAD')
        code, _, err = self.wb('open', 'feat/invoice-total', '--request', 'invoice-total')
        self.assertEqual(code, 1, err)
        self.assertNotIn('add invoice-total', err)
        self.assertIn('is not committed', err)
        self.assertEqual(git(self.origin, 'rev-parse', 'developer'), head)
        self.assertEqual(self.on_remote('feat/invoice-total'), '')
