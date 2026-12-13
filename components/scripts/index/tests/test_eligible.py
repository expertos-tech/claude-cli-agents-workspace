"""Tests of index/eligible.py: eligible, held only by the person's decision, refused; and the start by decision of
move --start-anyway."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures'))
import support

common = support.lib('common')
config = support.lib('config')
eligible = support.lib('eligible')
store = support.lib('store')


class EligibleTest(support.Case):
    """verdict on the requests of the configuration of the tests."""

    def setUp(self):
        """The data root and the configuration of the tests."""
        super().setUp()
        self.cfg = config.load(support.CONFIG)

    def add(self, name, *fields, status=None):
        """Adds a request with its file, then moves it to status when given."""
        store.add(self.data, self.cfg, 'request', name, list(fields))
        self.write(f'data/requests/to-do/{name}.md', f'# {name}\n')
        if status:
            store.move(self.data, self.cfg, f'request:{name}', status)

    def verdict(self, spec):
        """(exit code, lines) of eligible spec."""
        code, lines, _ = eligible.verdict(self.data, self.cfg, spec)
        return code, lines

    def test_eligible(self):
        """In to-do, ready true, nothing holding it: exit 0."""
        self.add('a', 'ready=true')
        self.assertEqual(self.verdict('request:a'), (0, ['eligible: request:a']))

    def test_refused(self):
        """Not in the first status, or not ready: refused, exit 1, each reason a line."""
        self.add('a', 'ready=false')
        self.add('b', 'ready=true', status='doing')
        code, lines = self.verdict('request:a')
        self.assertEqual((code, lines), (1, ['refused: request:a is not ready (ready false)']))
        code, lines = self.verdict('request:b')
        self.assertEqual(code, 1)
        self.assertIn('refused: request:b is in doing, not to-do: only an item in to-do starts', lines)

    def test_required_predecessor(self):
        """A required after not done: held, exit 3, the ask line; once done: eligible."""
        self.add('a', 'ready=true')
        self.add('b', 'ready=true', 'after={"a": "required"}')
        self.assertEqual(self.verdict('request:b'), (3, ['ask: request:b: after request:a (in to-do)']))
        store.move(self.data, self.cfg, 'request:a', 'doing')
        store.move(self.data, self.cfg, 'request:a', 'dev')
        self.assertEqual(self.verdict('request:b'), (0, ['eligible: request:b']))

    def test_suggested_predecessor(self):
        """A suggested after not done: a warning, still eligible."""
        self.add('a', 'ready=true')
        self.add('b', 'ready=true', 'after={"request:a": "suggested"}')
        code, lines = self.verdict('request:b')
        self.assertEqual(code, 0)
        self.assertEqual(lines[0], 'warning: request:b: its suggested predecessor request:a is in to-do, not done')

    def test_not_with_both_ways(self):
        """A required notWith running holds the start, named from either item; suggested: a warning."""
        self.add('a', 'ready=true', status='doing')
        self.add('b', 'ready=true', 'notWith={"a": "required"}')
        self.add('c', 'ready=true')
        self.add('d', 'ready=true', 'notWith={"a": "suggested"}')
        self.assertEqual(self.verdict('request:b'), (3, ['ask: request:b: not with request:a (in doing)']))
        store.set_fields(self.data, 'request:a', ['notWith={"c": "required"}'])
        self.assertEqual(self.verdict('request:c'), (3, ['ask: request:c: not with request:a (in doing)']))
        code, lines = self.verdict('request:d')
        self.assertEqual((code, lines[-1]), (0, 'eligible: request:d'))
        self.assertIn('suggested not to run with it', lines[0])

    def test_reasons_together(self):
        """Every hold is named in the one ask line, after the order, then the concurrency."""
        self.add('a', 'ready=true', status='doing')
        self.add('b', 'ready=true', 'after={"a": "required"}', 'notWith={"a": "required"}')
        self.assertEqual(self.verdict('request:b'),
                         (3, ['ask: request:b: after request:a (in doing); not with request:a (in doing)']))  # fmt: skip

    def test_malformed_relations(self):
        """after not an object, a level neither required nor suggested, an item not in the index: refused."""
        self.add('a', 'ready=true', 'after=["b"]')
        self.add('b', 'ready=true', 'after={"a": "maybe"}')
        self.add('c', 'ready=true', 'after={"ghost": "required"}')
        self.assertIn('after is not an object', self.verdict('request:a')[1][0])
        self.assertIn('is neither required nor suggested', self.verdict('request:b')[1][0])
        code, lines = self.verdict('request:c')
        self.assertEqual((code, lines), (1, ['refused: after names request:ghost, which is not in the index']))

    def test_kind_without_start(self):
        """A kind with no start rules: a usage error, exit 2."""
        store.add(self.data, self.cfg, 'plan', 'p', ['ready=true'])
        with self.assertRaises(common.Failed) as caught:
            eligible.verdict(self.data, self.cfg, 'plan:p')
        self.assertEqual(caught.exception.code, 2)

    def test_start_anyway(self):
        """move --start-anyway of a held start prints accepted and keeps it in the history; of an eligible one, no
        accepted; of a refused one, refused."""
        self.add('a', 'ready=true')
        self.add('b', 'ready=true', 'after={"a": "required"}')
        self.add('c', 'ready=false')
        self.add('d', 'ready=true')
        lines = store.move(self.data, self.cfg, 'request:b', 'doing', anyway=True)
        self.assertEqual(lines[0], 'accepted: after request:a (in to-do)')
        history = store.find(self.data, 'request:b')[2]['history']
        self.assertEqual(history, [{'from': 'to-do', 'to': 'doing', 'accepted': 'after request:a (in to-do)'}])
        lines = store.move(self.data, self.cfg, 'request:d', 'doing', anyway=True)
        self.assertFalse(any(line.startswith('accepted: ') for line in lines))
        with self.assertRaises(common.Failed) as caught:
            store.move(self.data, self.cfg, 'request:c', 'doing', anyway=True)
        self.assertEqual(caught.exception.code, 1)
        self.assertIn('not even by decision: request:c is not ready', str(caught.exception))


if __name__ == '__main__':
    unittest.main()
