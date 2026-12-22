"""Tests of index/config.py: the configuration of kinds, statuses, layout and start rules."""

import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures'))
import support

common = support.lib('common')
config = support.lib('config')


def kinds(**rules):
    """A configuration with the request kind of the tests, its rules overridden."""
    request = {'statuses': ['to-do', 'doing', 'dev'], 'file': 'requests/{status}/{name}.md'}
    request.update(rules)
    return {'kinds': {'request': request}}


class LoadTest(unittest.TestCase):
    """load and from_data."""

    def test_fixture(self):
        """The configuration of the tests: first statuses, files, collections, start rules."""
        cfg = config.load(support.CONFIG)
        self.assertEqual(cfg.first('request'), 'to-do')
        self.assertEqual(cfg.first('plan'), 'planning')
        self.assertEqual(cfg.file('request', 'doing', 'a'), 'requests/doing/a.md')
        self.assertEqual(cfg.file('request', 'dropped', 'a'), 'archive/requests/a.md')
        self.assertEqual(cfg.collection('request', 'dropped'), 'archive')
        self.assertEqual(cfg.start('request'), {'running': ['doing'], 'done': ['dev', 'qa', 'main']})
        self.assertIsNone(cfg.start('plan'))

    def test_one_folder_for_every_status(self):
        """A file with no {status}: every status keeps the same file."""
        cfg = config.from_data(kinds(file='requests/{name}.md'), 'x')
        self.assertEqual(cfg.file('request', 'dev', 'a'), 'requests/a.md')

    def assert_refused(self, data, words):
        """from_data refuses data with a usage error holding words."""
        with self.assertRaises(common.Failed) as caught:
            config.from_data(data, 'cfg.json')
        self.assertEqual(caught.exception.code, 2)
        self.assertIn(words, str(caught.exception))

    def test_problems(self):
        """Each problem of a configuration is named."""
        self.assert_refused({}, 'an object with "kinds"')
        self.assert_refused({'kinds': {}}, 'an object with "kinds"')
        self.assert_refused({'kinds': {'request': kinds()['kinds']['request']}, 'extra': 1}, 'extra: unknown key')
        self.assert_refused(kinds(statuses=[]), 'statuses: a list of one or more')
        self.assert_refused(kinds(statuses=['to-do', 'to-do']), 'listed twice')
        self.assert_refused(kinds(file='/abs/{name}.md'), 'a relative path')
        self.assert_refused(kinds(file='{name}.md'), 'at least one folder')
        self.assert_refused(kinds(file='requests/../{name}.md'), 'a relative path')
        self.assert_refused(kinds(file='requests/{status}/x.md'), '{name} must be in its file name')
        self.assert_refused(kinds(file='requests/{kind}/{name}.md'), 'only {name} and {status}')
        self.assert_refused(kinds(file='{status}/{name}.md'), 'its first folder is the collection')
        self.assert_refused(kinds(files={'gone': 'archive/{name}.md'}), 'gone is not a status of request')
        self.assert_refused(kinds(start={'running': ['doing']}), 'start.done: a list of statuses')
        self.assert_refused(kinds(start={'running': ['busy'], 'done': []}), 'start.running: a list of statuses')
        self.assert_refused(kinds(colour='red'), 'unknown keys: colour')

    def test_optional_rules(self):
        """The fixture with every optional rule: start order, steps, repair, archive, drop and labels; a word with
        no label is itself."""
        cfg = config.load(support.MORE)
        self.assertEqual(cfg.start('request')['order'], ['round', 'priority'])
        self.assertEqual(cfg.rule('request', 'steps'), ['to-do', 'doing', 'done'])
        self.assertEqual(cfg.rule('request', 'repair'), {'from': ['dev'], 'to': 'doing'})
        self.assertEqual(cfg.rule('plan', 'archive'), {'from': ['promoted', 'dropped'], 'status': 'archived'})
        self.assertEqual(cfg.rule('plan', 'drop'), 'dropped')
        self.assertIsNone(cfg.rule('plan', 'steps'))
        self.assertEqual(cfg.label('pt-BR', 'to-do'), 'a fazer')
        self.assertEqual(cfg.label('pt-BR', 'doing'), 'doing')
        self.assertEqual(cfg.label(None, 'to-do'), 'to-do')

    def test_optional_rule_problems(self):
        """Each problem of an optional rule is named."""
        self.assert_refused(kinds(start={'running': [], 'done': [], 'order': 'round'}), 'start.order: a list of field')
        self.assert_refused(kinds(steps=['done']), 'steps: a list of two or more step statuses')
        self.assert_refused(kinds(steps=['a', 'a']), 'steps: a list of two or more step statuses')
        self.assert_refused(kinds(repair={'from': ['dev']}), 'repair: an object with from and to')
        self.assert_refused(kinds(repair={'from': ['gone'], 'to': 'doing'}), 'repair.from: a list of statuses')
        self.assert_refused(kinds(repair={'from': ['dev'], 'to': 'gone'}), 'repair.to: a status of request')
        self.assert_refused(kinds(archive={'from': [], 'status': 'dev'}), 'archive.from: a list of statuses')
        self.assert_refused(kinds(archive={'from': ['dev'], 'status': 'gone'}), 'archive.status: a status')
        self.assert_refused(kinds(drop='gone'), 'drop: a status of request')
        self.assert_refused({**kinds(), 'labels': []}, 'labels: an object of languages')
        self.assert_refused({**kinds(), 'labels': {'pt-BR': {'to-do': 1}}}, 'labels.pt-BR: an object of words')

    def test_file_errors(self):
        """A missing file or one that is not JSON: a usage error."""
        with self.assertRaises(common.Failed) as caught:
            config.load(os.path.join(support.FIXTURES, 'missing.json'))
        self.assertIn('cannot be read', str(caught.exception))
        with self.assertRaises(common.Failed) as caught:
            config.load(os.path.join(support.FIXTURES, 'support.py'))
        self.assertIn('is not JSON', str(caught.exception))

    def test_fixture_is_json(self):
        """The fixture itself parses (a guard for the other tests)."""
        with open(support.CONFIG, encoding='utf-8') as handle:
            self.assertIn('kinds', json.load(handle))


if __name__ == '__main__':
    unittest.main()
