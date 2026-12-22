"""Tests of index/merge.py: the three-way merge of an index file by item and field."""

import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures'))
import support

merge = support.lib('merge')


def item(name, status='to-do', **fields):
    """A request item of the data root data."""
    return {'kind': 'request', 'name': name, 'status': status, 'path': f'data/requests/{status}/{name}.md', **fields}


def text(*items, **top):
    """The text of an index file holding items."""
    return json.dumps({'items': list(items), **top})


class MergeTest(unittest.TestCase):
    """merge on three texts."""

    def merged(self, base, ours, theirs):
        """The merged data, asserting a clean merge."""
        out, conflicts = merge.merge(base, ours, theirs)
        self.assertEqual(conflicts, [])
        return json.loads(out)

    def test_moves_of_different_items(self):
        """Each side moved another item: both moves kept."""
        base = text(item('a'), item('b'))
        data = self.merged(base, text(item('a', 'doing'), item('b')), text(item('a'), item('b', 'doing')))
        self.assertEqual([i['status'] for i in data['items']], ['doing', 'doing'])

    def test_fields_of_one_item(self):
        """One side moved an item, the other set a field of it: both kept."""
        base = text(item('a'))
        data = self.merged(base, text(item('a', 'dev')), text(item('a', ready=True)))
        self.assertEqual(data['items'][0], item('a', 'dev', ready=True))

    def test_additions_and_deletion(self):
        """Items added on each side, one deleted on a side and unchanged on the other."""
        base = text(item('a'), item('gone'))
        data = self.merged(base, text(item('a'), item('b')), text(item('a'), item('gone'), item('c')))
        self.assertEqual([i['name'] for i in data['items']], ['a', 'b', 'c'])

    def test_empty_base(self):
        """No common ancestor (an empty base): the same item on both sides merges, different items too."""
        data = self.merged('', text(item('a')), text(item('a'), item('b')))
        self.assertEqual(len(data['items']), 2)

    def test_conflicts(self):
        """The same field changed differently, a delete against a change, a file that is not an index."""
        base = text(item('a'))
        _, conflicts = merge.merge(base, text(item('a', 'doing')), text(item('a', 'dropped')))
        self.assertIn('conflict: request:a: status changed on both sides', conflicts)
        _, conflicts = merge.merge(base, text(), text(item('a', ready=True)))
        self.assertEqual(conflicts, ['conflict: request:a: deleted on one side, changed on the other'])
        out, conflicts = merge.merge(base, '<<<<<<<', base)
        self.assertIsNone(out)
        self.assertIn('ours: not JSON', conflicts[0])

    def test_top_level_keys(self):
        """A key beside the items merges the same way."""
        data = self.merged(text(version=1), text(version=2), text(version=1))
        self.assertEqual(data['version'], 2)
        self.assertEqual(merge.merge(text(version=1), text(version=2), text(version=3))[1],
                         ['conflict: version changed on both sides'])  # fmt: skip

    def test_form(self):
        """The merge is written in the form of every command: sorted, two spaces, a final newline."""
        out, _ = merge.merge(text(), text(item('b')), text(item('a')))
        self.assertTrue(out.endswith('\n'))
        self.assertLess(out.index('"a"'), out.index('"b"'))


class DriverTest(support.Case):
    """driver on files, as git calls it."""

    def files(self, base, ours, theirs):
        """Writes the three files; returns their paths."""
        paths = []
        for name, content in (('base', base), ('ours', ours), ('theirs', theirs)):
            self.write(name, content)
            paths.append(os.path.join(self.repo, name))
        return paths

    def test_writes_ours(self):
        """A clean merge is written to ours, exit 0, nothing printed."""
        base, ours, theirs = self.files(text(item('a')), text(item('a', 'doing')), text(item('a'), item('b')))
        self.assertEqual(merge.driver(base, ours, theirs), (0, [], []))
        with open(ours, encoding='utf-8') as handle:
            self.assertEqual(len(json.load(handle)['items']), 2)

    def test_conflict_leaves_ours(self):
        """A conflict: exit 1, ours as it was, the conflicts on stderr."""
        theirs_text = text(item('a', 'dropped'))
        base, ours, theirs = self.files(text(item('a')), text(item('a', 'doing')), theirs_text)
        code, out, err = merge.driver(base, ours, theirs)
        self.assertEqual((code, out), (1, []))
        self.assertIn('a person resolves it', err[-1])
        with open(ours, encoding='utf-8') as handle:
            self.assertEqual(json.load(handle)['items'][0]['status'], 'doing')

    def test_dry_run(self):
        """--dry-run prints the merge and writes nothing."""
        base, ours, theirs = self.files(text(item('a')), text(item('a', 'doing')), text(item('a'), item('b')))
        code, out, _ = merge.driver(base, ours, theirs, dry_run=True)
        self.assertEqual(code, 0)
        self.assertIn('"b"', out[0])
        with open(ours, encoding='utf-8') as handle:
            self.assertEqual(len(json.load(handle)['items']), 1)


if __name__ == '__main__':
    unittest.main()
