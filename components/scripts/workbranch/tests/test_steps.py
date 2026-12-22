"""Tests of workbranch.steps: the words of the profile, the steps of an item, the record of a step in a branch and the
commits of a range, on a throwaway repository, against the index program helpers gives (the stand-in, or ./index/
with --real). Invented data only (billing-api)."""

import json
import os

import helpers
from helpers import git
from workbranch import common, steps

WORDS = steps.Words.of({'statuses': ['to-do', 'doing', 'done'], 'unit': 'stage', 'merge': '/merge'})


class WordsTest(helpers.RepoCase):
    """The profile's steps: the statuses, the words and the stepless types."""

    def test_the_words(self):
        """A full object is read; a field missing, unknown or of the wrong kind is a usage error."""
        words = steps.Words.of({'statuses': ['a', 'b', 'c'], 'unit': 'wave', 'merge': '/merge', 'stepless': ['fix']})
        self.assertEqual((words.to_do, words.doing, words.done, words.unit, words.stepless),
                         ('a', 'b', 'c', 'wave', ('fix',)))  # fmt: skip
        for bad in ({}, {'statuses': ['a', 'b', 'c'], 'unit': 'wave'},
                    {'statuses': ['a', 'b'], 'unit': 'w', 'merge': 'm'},
                    {'statuses': ['a', 'a', 'c'], 'unit': 'w', 'merge': 'm'},
                    {'statuses': ['a', 'b', 'c'], 'unit': '', 'merge': 'm'},
                    {'statuses': ['a', 'b', 'c'], 'unit': 'w', 'merge': 'm', 'colour': 1},
                    {'statuses': ['a', 'b', 'c'], 'unit': 'w', 'merge': 'm', 'stepless': 'fix'}):  # fmt: skip
            with self.subTest(bad=bad), self.assertRaises(common.Usage):
                steps.Words.of(bad)

    def test_the_steps_of_an_item(self):
        """multi, doing, next_step and last_done read the steps in order."""
        item = {'name': 'sample', 'steps': [
            {'id': 's1', 'status': 'done', 'sha': [{'name': 'billing-api', 'sha': 'aaa'}]},
            {'id': 's2', 'status': 'done', 'sha': [{'name': 'other', 'sha': 'bbb'}]},
            {'id': 's3', 'status': 'doing'}]}  # fmt: skip
        self.assertTrue(steps.multi(item))
        self.assertFalse(steps.multi({'steps': [{'id': 's1'}]}))
        self.assertEqual(steps.doing(item, WORDS)['id'], 's3')
        self.assertEqual(steps.next_step(item, WORDS)['id'], 's3')
        step, sha = steps.last_done(item, WORDS, 'billing-api')
        self.assertEqual((step['id'], sha), ('s1', 'aaa'))
        self.assertEqual(steps.last_done(item, WORDS, 'acme'), (None, None))
        with self.assertRaises(common.Refused):
            steps.steps_of({'steps': ['s1']})
        self.assertEqual(steps.pairs([('b', '2'), ('a', '1')]), '[{"name":"a","sha":"1"},{"name":"b","sha":"2"}]')
        self.assertEqual(steps.body([('status', 'doing'), ('base', '[]')]), '- status=doing\n- base=[]')

    def test_the_change_of_an_index_command(self):
        """The title and body of the three commands that change the steps of a request, and the command with the item
        written request:<name>, a bare name included; any other command: None."""
        cases = (
            (['set', 'request:sample', '--step', 's1', 'status=done', 'sha=[{"a":"b=c"}]'],
             ('chore(requests): step s1 of sample', '- status=done\n- sha=[{"a":"b=c"}]')),
            (['set', 'request:sample', 'steps=[]'], ('chore(requests): steps of sample', '')),
            (['steps-reset', 'request:sample', '--keep', 's1'], ('chore(requests): reset steps of sample', '')),
        )  # fmt: skip
        for words, want in cases:
            change = steps.change_of(words)
            self.assertEqual((change.spec, change.title, change.body), ('request:sample', *want), words)
            self.assertEqual(change.words, tuple(words))
            self.assertEqual(change.whole, words[2] == 'steps=[]', words)
            self.assertEqual(steps.change_of([words[0], 'sample', *words[2:]]), change, words)
        for words in (['show', 'request:sample'], ['set', 'request:sample', 'ready=true'], ['status'], ['set'],
                      ['set', 'request:sample', 'steps=[]', 'ready=true'], ['set', 'request:sample', '--step', 's1'],
                      ['set', 'plan:idea', 'steps=[]'], ['steps-reset', '--keep', 's1'],
                      ['steps-left', 'request:sample']):  # fmt: skip
            self.assertIsNone(steps.change_of(words), words)


class RecordAndRangeTest(helpers.RepoCase):
    """A repository whose data root data/ holds sample with the steps s1 and s2."""

    def setUp(self):
        """Builds the repository and its data root, committed."""
        super().setUp()
        self.path, _ = self.repo()
        data = os.path.join(self.path, 'data')
        file = os.path.join(data, 'requests', 'to-do', 'sample.md')
        os.makedirs(os.path.dirname(file))
        with open(file, 'w', encoding='utf-8') as handle:
            handle.write('# sample of billing-api\n')
        for args in (('add', 'request', 'sample', 'ready=true'),
                     ('set', 'request:sample', 'steps=[{"id": "s1", "status": "to-do"}, {"id": "s2", '
                                               '"status": "to-do"}]')):  # fmt: skip
            done = helpers.index(data, *args)
            self.assertEqual(done.returncode, 0, done.stderr)
        git(self.path, 'add', '-A')
        git(self.path, 'commit', '-q', '-m', 'chore: the request')
        self.data = data

    def test_record_in_branch_then_range(self):
        """The record is one commit of the index alone, with its body; a range reviews a commit, skips the record and
        a merge with nothing of its own, and calls a merge with a change of its own a resolution."""
        start = git(self.path, 'rev-parse', 'HEAD')
        fields = [('status', 'doing'), ('base', steps.pairs([('billing-api', start)]))]
        made = steps.record_in_branch(self.path, 'data', helpers.INDEX_PY, 'request:sample', 's1', fields,
                                      'chore(requests): step s1 of sample', index_args=helpers.INDEX_ARGS)  # fmt: skip
        self.assertEqual(git(self.path, 'diff-tree', '-r', '--no-commit-id', '--name-only', made),
                         'data/requests/index.json')  # fmt: skip
        self.assertIn('- status=doing\n- base=[{"name":"billing-api"', git(self.path, 'log', '-1', '--format=%B'))
        item = json.loads(helpers.index(self.data, 'show', 'request:sample', '--json').stdout)['item']
        self.assertEqual(item['steps'][0]['status'], 'doing')
        work = self.commit(self.path, 'invoice.txt', 'total\n')
        git(self.path, 'switch', '-q', '-c', 'side', start)
        self.commit(self.path, 'tax.txt', 'tax\n')
        git(self.path, 'switch', '-q', 'developer')
        git(self.path, 'merge', '-q', '--no-ff', '-m', 'Merge side', 'side')
        git(self.path, 'switch', '-q', '-c', 'other', start)
        self.commit(self.path, 'invoice.txt', 'other\n')
        git(self.path, 'switch', '-q', 'developer')
        git(self.path, 'merge', '-q', '--no-ff', '-m', 'Merge other', 'other', check=False)
        with open(os.path.join(self.path, 'invoice.txt'), 'w', encoding='utf-8') as handle:
            handle.write('both\n')
        git(self.path, 'add', 'invoice.txt')
        git(self.path, 'commit', '-q', '--no-edit')
        found = steps.commit_range(self.path, start, record_of=lambda sha: steps.is_request_record(
            self.path, sha, 'data', 'requests', 'sample'))  # fmt: skip
        by_title = {c['title']: c['as'] for c in found}
        self.assertEqual(by_title['chore(requests): step s1 of sample'], 'skip')
        self.assertEqual(by_title['feat: invoice.txt'], 'review')
        self.assertEqual(by_title['Merge side'], 'skip')
        self.assertEqual(by_title['Merge other'], 'resolution')
        self.assertIn(work, [c['sha'] for c in found])
        self.assertEqual(steps.summary(found), 'summary: 3 to review, 1 resolutions, 2 skipped')
        self.assertFalse(steps.is_request_record(self.path, work, 'data', 'requests', 'sample'))

    def test_an_unknown_step_records_nothing(self):
        """An unknown step id: refused, nothing written or committed."""
        head = git(self.path, 'rev-parse', 'HEAD')
        with self.assertRaises(common.Refused):
            steps.record_in_branch(self.path, 'data', helpers.INDEX_PY, 'request:sample', 's9', [('status', 'doing')],
                                   'chore(requests): step s9 of sample', index_args=helpers.INDEX_ARGS)  # fmt: skip
        self.assertEqual(git(self.path, 'rev-parse', 'HEAD'), head)
        self.assertEqual(git(self.path, 'status', '--porcelain'), '')
