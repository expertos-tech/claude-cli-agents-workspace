"""Tests of index/store.py: add, find, move, set and check on a data root."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures'))
import support

common = support.lib('common')
config = support.lib('config')
store = support.lib('store')


class StoreTest(support.Case):
    """The operations of store.py, called as the entry calls them."""

    def setUp(self):
        """The data root and the configuration of the tests."""
        super().setUp()
        self.cfg = config.load(support.CONFIG)

    def add(self, name, *fields, kind='request'):
        """Adds an item and writes its file in the first status."""
        store.add(self.data, self.cfg, kind, name, list(fields))
        self.write(f'data/{self.cfg.file(kind, self.cfg.first(kind), name)}', f'# {name}\n')

    def test_add(self):
        """add records the item in the first status, its path under the data root's name, its fields."""
        lines = store.add(self.data, self.cfg, 'request', 'billing-export', ['ready=true', 'round=1'])
        self.assertEqual(lines, ['added: request:billing-export in to-do (data/requests/to-do/billing-export.md)'])
        item = self.read_index()['items'][0]
        self.assertEqual(item, {'kind': 'request', 'name': 'billing-export', 'status': 'to-do',
                                'path': 'data/requests/to-do/billing-export.md',
                                'ready': True, 'round': 1})  # fmt: skip

    def test_add_twice_refused(self):
        """An item already in the index, in any collection: refused, exit 1."""
        self.add('a')
        with self.assertRaises(common.Failed) as caught:
            store.add(self.data, self.cfg, 'request', 'a', [])
        self.assertEqual(caught.exception.code, 1)

    def test_add_dry_run(self):
        """--dry-run writes nothing and says what it would do."""
        lines = store.add(self.data, self.cfg, 'plan', 'p', [], dry_run=True)
        self.assertEqual(lines, ['would be added: plan:p in planning (data/plans/planning/p.md)'])
        self.assertFalse(os.path.exists(os.path.join(self.data, 'plans')))

    def test_find_unknown(self):
        """An item not in the index: exit 2."""
        with self.assertRaises(common.Failed) as caught:
            store.find(self.data, 'request:none')
        self.assertEqual(caught.exception.code, 2)
        self.assertIn('no request:none in the index', str(caught.exception))

    def test_move(self):
        """move renames the file, changes the status and path, appends to the history, removes the empty folder."""
        self.add('a')
        lines = store.move(self.data, self.cfg, 'request:a', 'doing')
        self.assertEqual(lines, ['moved: request:a to-do -> doing (data/requests/doing/a.md)'])
        self.assertTrue(os.path.isfile(os.path.join(self.data, 'requests/doing/a.md')))
        self.assertFalse(os.path.exists(os.path.join(self.data, 'requests/to-do')))
        item = self.read_index()['items'][0]
        self.assertEqual((item['status'], item['path']), ('doing', 'data/requests/doing/a.md'))
        self.assertEqual(item['history'], [{'from': 'to-do', 'to': 'doing'}])
        store.move(self.data, self.cfg, 'request:a', 'dev')
        self.assertEqual(len(self.read_index()['items'][0]['history']), 2)

    def test_move_to_another_collection(self):
        """A status whose file lives in another collection: the item leaves one index for the other."""
        self.add('a')
        self.add('b')
        store.move(self.data, self.cfg, 'request:a', 'dropped')
        self.assertEqual([i['name'] for i in self.read_index()['items']], ['b'])
        self.assertEqual(self.read_index('archive')['items'][0]['path'], 'data/archive/requests/a.md')
        self.assertTrue(os.path.isfile(os.path.join(self.data, 'archive/requests/a.md')))

    def test_move_dry_run(self):
        """--dry-run moves nothing."""
        self.add('a')
        lines = store.move(self.data, self.cfg, 'request:a', 'doing', dry_run=True)
        self.assertEqual(lines, ['would be moved: request:a to-do -> doing (data/requests/doing/a.md)'])
        self.assertEqual(self.read_index()['items'][0]['status'], 'to-do')
        self.assertTrue(os.path.isfile(os.path.join(self.data, 'requests/to-do/a.md')))

    def test_move_refusals(self):
        """Same status, no file, a file already at the target: refused (1); a status of no kind: usage (2)."""
        self.add('a')
        cases = [('to-do', 1, 'is in to-do already'), ('gone', 2, 'gone is not a status of request')]
        self.write('data/requests/doing/a.md', 'taken\n')
        cases.append(('doing', 1, 'exists already'))
        for target, code, words in cases:
            with self.assertRaises(common.Failed) as caught:
                store.move(self.data, self.cfg, 'request:a', target)
            self.assertEqual(caught.exception.code, code, target)
            self.assertIn(words, str(caught.exception))
        os.remove(os.path.join(self.data, 'requests/to-do/a.md'))
        with self.assertRaises(common.Failed) as caught:
            store.move(self.data, self.cfg, 'request:a', 'dev')
        self.assertIn('has no file at data/requests/to-do/a.md', str(caught.exception))

    def test_set(self):
        """set changes fields; an own field is a usage error; --dry-run writes nothing."""
        self.add('a', 'ready=false')
        self.assertEqual(store.set_fields(self.data, 'request:a', ['ready=true', 'repos=[]']),
                         ['set: request:a ready, repos'])  # fmt: skip
        item = self.read_index()['items'][0]
        self.assertEqual((item['ready'], item['repos']), (True, []))
        store.set_fields(self.data, 'request:a', ['ready=false'], dry_run=True)
        self.assertTrue(self.read_index()['items'][0]['ready'])
        with self.assertRaises(common.Failed) as caught:
            store.set_fields(self.data, 'request:a', ['status=dev'])
        self.assertEqual(caught.exception.code, 2)

    def test_check(self):
        """check: clean data root; then each problem of the structure and of the layout."""
        self.add('a')
        self.add('p', kind='plan')
        self.assertEqual(store.check(self.data, self.cfg), [])
        self.write('data/broken/index.json', '{"items": 3}\n')
        self.write('data/other/index.json', '{"items": [{"kind": "request", "name": "a", "status": "to-do", '
                   '"path": "elsewhere/requests/to-do/a.md"}]}\n')  # fmt: skip
        index = self.read_index('plans')
        index['items'][0]['status'] = 'promoted'
        common.write(os.path.join(self.data, 'plans/index.json'), index)
        problems = store.check(self.data, self.cfg)
        joined = '\n'.join(problems)
        self.assertIn('FAIL check: ', joined)
        self.assertIn('FAIL check: broken/index.json: not an object with a list of items', joined)
        self.assertIn('requests/index.json: request:a is recorded in other too', joined)
        self.assertIn('is not under data/', joined)
        self.assertIn('plans/index.json: plan:p: its path is data/plans/planning/p.md, the layout says', joined)
        self.assertIn('no file at data/plans/promoted/p.md', joined)
        structural = store.check(self.data)
        self.assertFalse(any('layout' in p for p in structural))

    def test_not_a_folder(self):
        """A data root that is no folder: a usage error."""
        with self.assertRaises(common.Failed) as caught:
            store.collections(os.path.join(self.base, 'none'))
        self.assertEqual(caught.exception.code, 2)


if __name__ == '__main__':
    unittest.main()
