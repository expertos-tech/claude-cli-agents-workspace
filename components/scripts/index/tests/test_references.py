"""Tests of index/references.py: the references of a dropped item in the after and notWith of the others, moved to
its substitute."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures'))
import support

common = support.lib('common')
references = support.lib('references')


def item(spec, **fields):
    """An item of spec with the fields given."""
    kind, name = spec.split(':')
    return {'kind': kind, 'name': name, 'status': 'to-do', 'path': f'data/{name}.md', **fields}


class SubstituteTest(unittest.TestCase):
    """substitute_of."""

    def test_substitute(self):
        """A bare name takes the dropped item's kind; a spec stays as given."""
        self.assertEqual(references.substitute_of('request:a', 'd'), 'request:d')
        self.assertEqual(references.substitute_of('plan:a', 'd'), 'plan:d')
        self.assertEqual(references.substitute_of('request:a', 'plan:d'), 'plan:d')

    def test_not_a_substitute(self):
        """Itself, or not a name: a usage error, exit 2."""
        for by in ('a', 'request:a', 'a b', ''):
            with self.assertRaises(common.Failed) as caught:
                references.substitute_of('request:a', by)
            self.assertEqual(caught.exception.code, 2, by)


class MovedTest(unittest.TestCase):
    """moved."""

    def test_after_and_not_with(self):
        """after [a required] -> [d required], notWith [a suggested] -> [d suggested], the order of the keys kept, one
        line each."""
        changes, lines = references.moved(
            item('request:b', after={'x': 'suggested', 'a': 'required', 'y': 'required'}, notWith={'a': 'suggested'}),
            'request:a',
            'request:d',
        )
        self.assertEqual(list(changes['after'].items()), [('x', 'suggested'), ('d', 'required'), ('y', 'required')])
        self.assertEqual(changes['notWith'], {'d': 'suggested'})
        self.assertEqual(lines, ['moved: request:b after a -> d', 'moved: request:b notWith a -> d'])

    def test_both_named_keeps_one_entry_the_stronger(self):
        """An item naming both a and d keeps one entry for d: required over suggested, either way."""
        for a, d in (('required', 'suggested'), ('suggested', 'required'), ('suggested', 'suggested')):
            changes, lines = references.moved(item('request:b', after={'a': a, 'request:d': d}), 'request:a',
                                              'request:d')  # fmt: skip
            want = 'suggested' if a == d == 'suggested' else 'required'
            self.assertEqual(changes, {'after': {'request:d': want}}, (a, d))
            self.assertEqual(lines, ['moved: request:b after a -> request:d'])

    def test_kind_kept_in_the_key(self):
        """A key with a kind, or an item of another kind: the substitute's key with its kind."""
        changes, lines = references.moved(item('plan:p', after={'request:a': 'required'}), 'request:a', 'request:d')
        self.assertEqual((changes, lines), ({'after': {'request:d': 'required'}}, ['moved: plan:p after request:a -> '
                                                                                   'request:d']))  # fmt: skip
        changes, _ = references.moved(item('request:b', after={'request:a': 'required'}), 'request:a', 'request:d')
        self.assertEqual(changes, {'after': {'request:d': 'required'}})

    def test_the_substitute_never_lists_itself(self):
        """The substitute loses its reference to the dropped item, nothing more."""
        changes, lines = references.moved(item('request:d', notWith={'a': 'required', 'x': 'suggested'}),
                                          'request:a', 'request:d')  # fmt: skip
        self.assertEqual(changes, {'notWith': {'x': 'suggested'}})
        self.assertEqual(lines, ['moved: request:d notWith a -> none (the substitute itself)'])

    def test_unchanged(self):
        """The dropped item itself, an item naming neither, a field that is no object, a same name of another kind:
        nothing changes."""
        cases = (
            item('request:a', after={'d': 'required'}),
            item('request:b', after={'x': 'required'}),
            item('request:b', after=['a']),
            item('plan:b', after={'a': 'required'}),
            item('request:b'),
        )
        for case in cases:
            self.assertEqual(references.moved(case, 'request:a', 'request:d'), ({}, []), case)


if __name__ == '__main__':
    unittest.main()
