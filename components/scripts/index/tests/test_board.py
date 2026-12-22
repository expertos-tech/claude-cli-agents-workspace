"""Tests of index/board.py through the entry: list, next, history, repairs and status, their output and exit codes."""

import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures'))
import support


class BoardTest(support.Case):
    """The read-only commands of the index."""

    def test_list(self):
        """list: "<kind>:<name> <status>", in the configuration's order of kinds and statuses; filtered by status and
        kind; an unknown kind or status: exit 2."""
        self.place('request:b', 'doing')
        self.place('request:a')
        self.place('plan:p')
        self.assertEqual(self.ok_more('list'), 'request:a to-do\nrequest:b doing\nplan:p planning\n')
        self.assertEqual(self.ok_more('list', '--status', 'doing'), 'request:b doing\n')
        self.assertEqual(self.ok_more('list', '--kind', 'plan'), 'plan:p planning\n')
        self.assertEqual(self.ok_more('list', '--kind', 'plan', '--status', 'dropped'), '')
        self.fails(2, 'unknown kind task', 'list', '--kind', 'task')
        self.fails(2, 'busy is not a status of any kind', 'list', '--status', 'busy')
        self.fails(2, 'doing is not a status of plan', 'list', '--kind', 'plan', '--status', 'doing')
        self.fails(2, 'unknown option of list: --bogus', 'list', '--bogus')
        self.fails(2, 'list --status needs a value', 'list', '--status')

    def test_next(self):
        """next: the first eligible item by the start order (round, then priority, a missing one last), the held ones
        named on the way; the start hint; none: exit 1."""
        self.place('request:a', ready='true', round='2', priority='1')
        self.place('request:b', ready='true', round='1', priority='2', after='{"c": "required"}')
        self.place('request:c', ready='true', round='1', priority='3')
        self.place('request:d', ready='false', round='0')
        done = self.more('next')
        held = 'held: request:b: after request:c'
        self.assertEqual((done.returncode, done.stdout), (0, f'{held} (in to-do)\nnext: request:c\n'))
        done = self.more('--hint', 'start=/request {name}', 'next')
        self.assertTrue(done.stdout.endswith('next: request:c\nhint: /request c\n'))
        for name in ('a', 'c'):
            self.ok_more('move', f'request:{name}', 'doing')
        done = self.more('next')
        self.assertEqual((done.returncode, done.stdout), (1, f'{held} (in doing)\nnext: none\n'))
        self.fails(2, 'wrong arguments for next', 'next', 'extra')

    def test_history(self):
        """history: one line per move, the other fields of an entry after it; none: nothing, exit 0."""
        self.place('request:a', 'dev', steps='[{"id": "s1", "status": "doing"}]')
        self.ok_more('move', 'request:a', 'doing', '--repair', '--reason', 'step s1 left')
        self.assertEqual(self.ok_more('history', 'request:a'),
                         'to-do -> dev\ndev -> doing; reason: step s1 left; repair: true\n')  # fmt: skip
        self.assertEqual(self.ok('history', 'request:a', config=None).count('\n'), 2)
        self.place('request:b')
        self.assertEqual(self.ok_more('history', 'request:b'), '')
        self.fails(2, 'no request:none in the index', 'history', 'request:none')

    def test_repairs(self):
        """repairs: "<spec> <from> -> <to>: <reason>" of each repair move; none: nothing, exit 0."""
        self.place('request:a', 'doing')
        self.assertEqual(self.ok_more('repairs'), '')
        self.place('request:b', 'dev', steps='[{"id": "s1", "status": "doing"}]')
        self.ok_more('move', 'request:b', 'doing', '--repair', '--reason', 'step s1 left')
        self.assertEqual(self.ok_more('repairs'), 'request:b dev -> doing: step s1 left\n')
        done = self.run_index('repairs', config=None)
        self.assertEqual(done.returncode, 2)

    def test_status(self):
        """status: the board, each kind and status with its count and items, the works linked, an unknown item's
        works, the next item and its hint."""
        self.place('request:a', ready='true')
        self.place('request:b', 'doing')
        self.place('plan:p', 'promoted')
        out = self.ok_more('--hint', 'start=/request {name}', 'status', '--works',
                           '{"w2": "request:b", "w1": "request:b", "w3": "request:gone"}')  # fmt: skip
        self.assertEqual(out.splitlines(), [
            'data', 'request', '  to-do (1)', '    a', '  doing (1)', '    b  works: w1, w2', '  dev (0)', '  qa (0)',
            '  main (0)', '  dropped (0)', '  archived (0)', 'plan', '  planning (0)', '  promoted (1)', '    p',
            '  dropped (0)', '  archived (0)', 'unknown request:gone  works: w3', 'next: request:a',
            'hint: /request a'])  # fmt: skip

    def test_status_works_list(self):
        """status --works as the list workbranch gives: two works linked to one request named as the object form
        names them; a work's sessions after it; other keys ignored."""
        self.place('request:a', ready='true')
        self.place('request:b', 'doing')
        as_object = self.ok_more('status', '--works', '{"w2": "request:b", "w1": "request:b"}')
        as_list = self.ok_more('status', '--works', json.dumps([
            {'work': 'w2', 'request': 'request:b', 'clones': ['/x/w2/billing-api'], 'extra': 1},
            {'work': 'w1', 'request': 'request:b', 'clones': []}]))  # fmt: skip
        self.assertEqual(as_list, as_object)
        self.assertIn('    b  works: w1, w2', as_list.splitlines())
        out = self.ok_more('status', '--language', 'pt-BR', '--works', json.dumps([
            {'work': 'w1', 'request': 'request:b', 'sessions': ['rq-total', 'rq-total-2']},
            {'work': 'w2', 'request': 'request:b', 'sessions': []},
            {'work': 'w3', 'request': 'request:gone', 'sessions': ['rq-gone']}]))  # fmt: skip
        self.assertIn('    b  trabalhos: w1 (rq-total, rq-total-2), w2', out.splitlines())
        self.assertIn('unknown request:gone  trabalhos: w3 (rq-gone)', out.splitlines())

    def test_status_works_list_errors(self):
        """status --works: a list entry with no request, a work that is no text, clones or sessions that are no list
        of texts, a list item that is no object: exit 2 naming both forms."""
        for works in (
            [{'work': 'w1'}],
            [{'work': 1, 'request': 'request:b'}],
            [{'work': 'w1', 'request': 'request:b', 'clones': 'x'}],
            [{'work': 'w1', 'request': 'request:b', 'sessions': [1]}],
            ['w1'],
            'w1',
        ):
            self.fails(2, '--works: an object {"<work>": "<kind>:<name>"} or a list [{"work"', 'status', '--works',
                       json.dumps(works))  # fmt: skip
        self.fails(2, 'not an item: b', 'status', '--works', '[{"work": "w1", "request": "b"}]')

    def test_status_language_and_group(self):
        """status --language: the configuration's labels; a language with none: the words as they are; --group: the
        heading; no item to start: next none."""
        self.place('request:b', 'doing')
        out = self.ok_more('--group', 'maintenance', 'status', '--language', 'pt-BR', '--works', '{"w1": "request:b"}')
        lines = out.splitlines()
        self.assertEqual(lines[0], 'maintenance')
        self.assertIn('  a fazer (0)', lines)
        self.assertIn('    b  trabalhos: w1', lines)
        self.assertEqual(lines[-1], 'próximo: nenhum')
        self.assertEqual(self.ok_more('status', '--language', 'fr').splitlines()[-1], 'next: none')

    def test_status_errors(self):
        """status: works that are no JSON object of specs, an extra word, no configuration: exit 2."""
        self.fails(2, '--works is not JSON', 'status', '--works', '{')
        self.fails(2, '--works: an object', 'status', '--works', '["w1"]')
        self.fails(2, 'not an item: b', 'status', '--works', '{"w1": "b"}')
        self.fails(2, 'wrong arguments for status', 'status', 'extra')
        done = self.run_index('status', config=None)
        self.assertEqual((done.returncode, done.stdout), (2, ''))
        self.assertIn('status needs --config', done.stderr)


if __name__ == '__main__':
    unittest.main()
