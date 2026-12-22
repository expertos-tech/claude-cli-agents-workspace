"""Tests of index/common.py: item specs, field values, and the form of an index file."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures'))
import support

common = support.lib('common')


class SpecTest(unittest.TestCase):
    """parse_spec and spec_of."""

    def test_spec(self):
        """<kind>:<name> splits in two."""
        self.assertEqual(common.parse_spec('request:billing-export'), ('request', 'billing-export'))

    def test_not_a_spec(self):
        """No colon, an empty part or a name with a slash: a usage error, exit 2."""
        for spec in ('request', 'request:', ':x', 'request:a/b', 'request:.hidden'):
            with self.assertRaises(common.Failed) as caught:
                common.parse_spec(spec)
            self.assertEqual(caught.exception.code, 2, spec)

    def test_unknown_kind(self):
        """A kind the configuration does not have: a usage error naming the known ones."""
        with self.assertRaises(common.Failed) as caught:
            common.parse_spec('task:x', {'request': {}, 'plan': {}})
        self.assertIn('plan, request', str(caught.exception))


class FieldTest(unittest.TestCase):
    """value_of and parse_fields."""

    def test_values(self):
        """JSON when it parses, else the text."""
        fields = common.parse_fields(['ready=true', 'round=2', 'summary=The export', 'after={"a": "required"}'])
        self.assertEqual(fields, {'ready': True, 'round': 2, 'summary': 'The export', 'after': {'a': 'required'}})

    def test_own_fields_refused(self):
        """kind, name, status, path and history are written by the index: never given."""
        for field in common.OWN_FIELDS:
            with self.assertRaises(common.Failed) as caught:
                common.parse_fields([f'{field}=x'])
            self.assertEqual(caught.exception.code, 2)

    def test_no_equal(self):
        """A word with no '=': a usage error."""
        with self.assertRaises(common.Failed):
            common.parse_fields(['ready'])


class FormTest(unittest.TestCase):
    """render and parse."""

    def test_render_sorted_and_ordered(self):
        """Items sorted by name then kind, their keys kind, name, status, path, history, then sorted."""
        data = {'items': [{'z': 1, 'path': 'd/p/b.md', 'name': 'b', 'status': 's', 'kind': 'plan'},
                          {'kind': 'request', 'name': 'a', 'status': 's', 'path': 'd/r/a.md'}]}  # fmt: skip
        text = common.render(data)
        parsed = common.parse(text, 'x')
        self.assertEqual([i['name'] for i in parsed['items']], ['a', 'b'])
        self.assertEqual(list(parsed['items'][1]), ['kind', 'name', 'status', 'path', 'z'])
        self.assertTrue(text.endswith('}\n'))
        self.assertEqual(common.render(parsed), text)

    def test_parse_problems(self):
        """Not JSON, no list of items, an item missing a key, an item recorded twice: refused, exit 1."""
        item = '{"kind": "request", "name": "a", "status": "to-do", "path": "d/a.md"}'
        for text in ('nope', '[]', '{"items": {}}', '{"items": [{"kind": "request"}]}',
                     '{"items": [' + item + ', ' + item + ']}'):  # fmt: skip
            with self.assertRaises(common.Failed) as caught:
                common.parse(text, 'requests/index.json')
            self.assertEqual(caught.exception.code, 1, text)
            self.assertIn('requests/index.json', str(caught.exception))


if __name__ == '__main__':
    unittest.main()
