"""Unit tests of scripts/attempts.py, in-process so the coverage gate measures them, on a throwaway workspace root.

The end-to-end scenarios, each call a new process, are scripts/tests/attempts/test-attempts.sh. The items and works
are invented (billing-api).
"""

import contextlib
import importlib.util
import io
import os
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location('attempts', SCRIPTS / 'attempts.py')
at = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(at)

WORK = '2026-12-02-billing'
ITEM = 'test_invoice_total'


class Base(unittest.TestCase):
    """A throwaway workspace root with one empty work folder."""

    def setUp(self):
        """Creates the root and tmp/work/<WORK>."""
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        self.folder = Path(self.root, 'tmp', 'work', WORK)
        self.folder.mkdir(parents=True)
        self.file = self.folder / 'attempts.md'

    def tearDown(self):
        """Removes the root."""
        self.tmp.cleanup()

    def run_main(self, *argv):
        """Runs main in-process; returns (exit code, stdout, stderr)."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = at.main(list(argv), root=self.root)
        return code, out.getvalue(), err.getvalue()

    def fail_at(self, effort, approach, item=ITEM, row_class='code'):
        """Records one failed attempt and asserts it was recorded."""
        code, _, err = self.run_main(
            'record', WORK, item, '--effort', effort, '--cause', 'rounding', '--approach', approach,
            '--result', 'failed', '--class', row_class,
        )  # fmt: skip
        self.assertEqual(code, 0, err)

    def next_step(self, *extra):
        """The (exit code, printed line) of next for ITEM."""
        code, out, _ = self.run_main('next', WORK, ITEM, *extra)
        return code, out.strip()


class Helpers(unittest.TestCase):
    """The pure helpers."""

    def test_clean(self):
        """Spaces collapse; empty, a pipe and line breaks are refused."""
        self.assertEqual(at.clean('  round   each\tline ', 'x'), 'round each line')
        for bad in ('', '   ', 'a|b', 'a\nb', 'a\rb'):
            with self.assertRaises(at.Refused):
                at.clean(bad, 'x')

    def test_same_text(self):
        """Case and spaces aside."""
        self.assertTrue(at.same_text('Round  Each line', 'round each LINE'))
        self.assertFalse(at.same_text('round each line', 'round the total'))

    def test_effort(self):
        """max and unknown efforts are refused."""
        self.assertEqual(at.effort('high', 'x'), 'high')
        with self.assertRaisesRegex(at.Refused, 'never through the ladder'):
            at.effort('max', 'x')
        with self.assertRaisesRegex(at.Refused, 'must be one of'):
            at.effort('huge', 'x')

    def test_parse(self):
        """Header, separator, blank and prose lines are skipped; a short or invalid row fails."""
        text = (
            '# Attempts\n\n' + at.HEADER + '| a | medium | code | c | x | failed |\n'
            '| a | xhigh | - | the human | xhigh granted | granted |\n| :-: | --- | - | - | - | - |\ntext\n'
        )
        rows = at.parse(text, 'p')
        self.assertEqual([r[5] for r in rows], ['failed', 'granted'])
        for bad in ('| a | medium | code |\n', '| a | max | code | c | x | failed |\n',
                    '| a | medium | flaky | c | x | failed |\n', '| a | medium | code | c | x | maybe |\n',
                    '|  | medium | code | c | x | failed |\n'):  # fmt: skip
            with self.assertRaises(at.Failed):
                at.parse(bad, '/r/tmp/work/w/attempts.md')

    def test_shown(self):
        """The path relative to the workspace root."""
        self.assertEqual(at.shown(os.path.join('/r', 'tmp', 'work', 'w', 'attempts.md')), 'tmp/work/w/attempts.md')

    def test_step(self):
        """Every step of the ladder from rows alone."""

        def rows(*results):
            """Rows of class code, or the grant for 'g'."""
            return [('i', *at.GRANT_ROW) if r == 'g' else ('i', 'medium', 'code', 'c', f'a{n}', r)
                    for n, r in enumerate(results)]  # fmt: skip

        self.assertEqual(at.step([], 'low'), ('continue at low', 0))
        self.assertEqual(at.step(rows('failed'), 'medium'), ('continue at medium', 0))
        self.assertEqual(at.step(rows('failed', 'failed'), 'medium'), ('subagent developer at high', 0))
        self.assertEqual(at.step(rows(*['failed'] * 4), 'medium'), ('ask the human for xhigh', 0))
        self.assertEqual(at.step(rows(*['failed'] * 9), 'medium'), ('ask the human for xhigh', 0))
        self.assertEqual(at.step(rows('failed'), 'high'), ('continue at high', 0))
        self.assertEqual(at.step(rows('failed', 'failed'), 'high'), ('ask the human for xhigh', 0))
        self.assertEqual(at.step(rows(*['failed'] * 4, 'g', 'failed'), 'medium'), ('continue at xhigh', 0))
        stop = ('stop: write ## Stopped', 3)
        self.assertEqual(at.step(rows(*['failed'] * 4, 'g', 'failed', 'failed'), 'medium'), stop)
        self.assertEqual(at.step(rows('g', 'g', 'failed'), 'medium'), ('continue at xhigh', 0))
        self.assertEqual(at.step(rows('failed', 'failed'), 'xhigh'), stop)
        self.assertEqual(at.step(rows('failed', 'fixed'), 'medium'), ('fixed', 0))


class Commands(Base):
    """The commands through main."""

    def test_climb_from_medium(self):
        """2 failed: subagent at high; 2 more: ask; granted, 2 more: stop."""
        self.assertEqual(self.next_step(), (0, 'step: continue at medium'))
        self.fail_at('medium', 'round each line')
        self.assertTrue(self.file.read_text().startswith(at.HEADER))
        self.fail_at('medium', 'round the total')
        self.assertEqual(self.next_step(), (0, 'step: subagent developer at high'))
        self.fail_at('high', 'use Decimal')
        self.fail_at('high', "banker's rounding")
        self.assertEqual(self.next_step(), (0, 'step: ask the human for xhigh'))
        self.assertEqual(self.run_main('grant', WORK, ITEM, 'xhigh')[:2], (0, f'granted: {ITEM} xhigh\n'))
        self.assertEqual(self.next_step(), (0, 'step: continue at xhigh'))
        self.fail_at('xhigh', 'tax per invoice')
        self.fail_at('xhigh', 'tax table')
        self.assertEqual(self.next_step(), (3, 'step: stop: write ## Stopped'))
        self.assertEqual(self.file.read_text().count(at.HEADER), 1)

    def test_started_high_and_human_xhigh(self):
        """Started at high: no subagent step; a human xhigh: 2 failed stop."""
        self.fail_at('high', 'a')
        self.fail_at('high', 'b')
        self.assertEqual(self.next_step('--start', 'high'), (0, 'step: ask the human for xhigh'))
        self.assertEqual(self.next_step('--start', 'xhigh'), (3, 'step: stop: write ## Stopped'))
        self.assertEqual(self.run_main('next', WORK, ITEM, '--start', 'max')[0], 2)

    def test_other_classes_never_count(self):
        """Infrastructure and the like are recorded, never counted, and may repeat an approach."""
        for row_class in ('infrastructure', 'service-down', 'resources', 'contradictory'):
            self.fail_at('medium', 'rerun', row_class=row_class)
        self.fail_at('medium', 'rerun')
        self.assertEqual(self.next_step(), (0, 'step: continue at medium'))

    def test_repeated_approach_refused(self):
        """The same approach in a code attempt of the item is refused; another item may use it."""
        self.fail_at('medium', 'Round each line')
        code, _, err = self.run_main(
            'record', WORK, ITEM, '--effort', 'high', '--cause', 'c', '--approach', ' round  EACH line', '--result',
            'fixed',
        )  # fmt: skip
        self.assertEqual(code, 2)
        self.assertIn('approach already tried', err)
        self.fail_at('medium', 'round each line', item='test_tax_rate')

    def test_fixed_item(self):
        """A fixed row ends the item: next says fixed, record and grant are refused."""
        code, out, _ = self.run_main(
            'record', WORK, ITEM, '--effort', 'low', '--cause', 'c', '--approach', 'a', '--result', 'fixed'
        )
        self.assertEqual((code, out), (0, f'recorded: {ITEM} low code fixed\n'))
        self.assertEqual(self.next_step(), (0, 'step: fixed'))
        self.assertEqual(self.run_main('grant', WORK, ITEM, 'xhigh')[0], 2)
        code, _, err = self.run_main(
            'record', WORK, ITEM, '--effort', 'low', '--cause', 'c', '--approach', 'b', '--result', 'failed'
        )
        self.assertEqual(code, 2)
        self.assertIn('already fixed', err)

    def test_grant_refusals(self):
        """Only xhigh, once per item."""
        self.assertEqual(self.run_main('grant', WORK, ITEM, 'high')[0], 2)
        self.assertEqual(self.run_main('grant', WORK, ITEM, 'max')[0], 2)
        self.assertEqual(self.run_main('grant', WORK, ITEM, 'xhigh')[0], 0)
        code, _, err = self.run_main('grant', WORK, ITEM, 'xhigh')
        self.assertEqual(code, 2)
        self.assertIn('already granted', err)

    def test_record_refusals(self):
        """max, an unknown result or class, a missing option, a pipe: exit 2 and nothing written."""
        base = ['record', WORK, ITEM, '--cause', 'c', '--approach', 'a']
        for extra in (
            ['--effort', 'max', '--result', 'failed'],
            ['--effort', 'low', '--result', 'maybe'],
            ['--effort', 'low', '--result', 'failed', '--class', 'flaky'],
            ['--effort', 'low'],
        ):
            self.assertEqual(self.run_main(*base, *extra)[0], 2, extra)
        self.assertEqual(self.run_main('record', WORK, 'a|b', '--effort', 'low', '--cause', 'c', '--approach', 'a',
                                       '--result', 'failed')[0], 2)  # fmt: skip
        self.assertFalse(self.file.exists())

    def test_work_folder_refusals(self):
        """A missing, dotted, nested or linked work folder, and a linked counter file, are refused."""
        for work in ('nope', '', '.', '..', '.hidden', 'a/b', 'a\\b'):
            self.assertEqual(self.run_main('next', work, ITEM)[0], 2, work)
        os.symlink(self.folder, Path(self.root, 'tmp', 'work', 'linked'))
        self.assertEqual(self.run_main('show', 'linked')[0], 2)
        os.symlink(Path(self.root, 'elsewhere.md'), self.file)
        code, _, err = self.run_main('show', WORK)
        self.assertEqual(code, 2)
        self.assertIn('is a link', err)

    def test_reset_by_deleting_the_folder(self):
        """A start over deletes the folder and so the counter."""
        self.fail_at('medium', 'a')
        self.fail_at('medium', 'b')
        self.file.unlink()
        self.folder.rmdir()
        self.assertEqual(self.run_main('next', WORK, ITEM)[0], 2)
        self.folder.mkdir()
        self.assertEqual(self.next_step(), (0, 'step: continue at medium'))

    def test_show(self):
        """Every row, one item's rows, or attempts: none."""
        self.assertEqual(self.run_main('show', WORK)[1], 'attempts: none\n')
        self.fail_at('medium', 'a')
        self.fail_at('low', 'b', item='test_tax_rate')
        code, out, _ = self.run_main('show', WORK, ITEM)
        self.assertEqual(code, 0)
        self.assertEqual(out, at.HEADER + f'| {ITEM} | medium | code | rounding | a | failed |\n')
        self.assertIn('test_tax_rate', self.run_main('show', WORK)[1])
        self.assertEqual(self.run_main('show', WORK, 'test_none')[1], 'attempts: none\n')

    def test_unreadable_counter_fails(self):
        """A folder in place of the file, bad bytes, a malformed row: exit 1."""
        self.file.mkdir()
        self.assertEqual(self.run_main('show', WORK)[0], 1)
        code, _, err = self.run_main('record', WORK, ITEM, '--effort', 'low', '--cause', 'c', '--approach', 'a',
                                     '--result', 'failed')  # fmt: skip
        self.assertEqual(code, 1)
        self.assertIn('cannot write tmp/work/', err)
        self.file.rmdir()
        self.file.write_bytes(b'\xff\xfe')
        self.assertEqual(self.run_main('next', WORK, ITEM)[0], 1)
        self.file.write_text('| a | medium |\n')
        code, _, err = self.run_main('next', WORK, ITEM)
        self.assertEqual(code, 1)
        self.assertIn('tmp/work/2026-12-02-billing/attempts.md:1', err)

    def test_help_and_usage(self):
        """--help prints the reference; no argument or an unknown command is a usage error."""
        code, out, _ = self.run_main('--help')
        self.assertEqual(code, 0)
        self.assertIn('next <work> <item> [--start <effort>]', out)
        self.assertEqual(self.run_main('next', '--help')[0], 0)
        self.assertEqual(self.run_main('-h')[0], 0)
        code, _, err = self.run_main()
        self.assertEqual(code, 2)
        self.assertIn('Usage:', err)
        self.assertEqual(self.run_main('nope')[0], 2)


if __name__ == '__main__':
    unittest.main()


class RootOption(Base):
    """--root takes another folder in place of the workspace root."""

    def test_root_option_uses_the_given_folder(self):
        """The counter goes under <root>/tmp/work/<work>, not under the default root."""
        other = tempfile.TemporaryDirectory()
        self.addCleanup(other.cleanup)
        Path(other.name, 'tmp', 'work', WORK).mkdir(parents=True)
        code, _, err = self.run_main(
            '--root', other.name, 'record', WORK, ITEM, '--effort', 'medium', '--cause', 'c', '--approach', 'a',
            '--result', 'failed',
        )  # fmt: skip
        self.assertEqual(code, 0, err)
        self.assertTrue(Path(other.name, 'tmp', 'work', WORK, 'attempts.md').is_file())
        self.assertFalse(self.file.exists())

    def test_root_option_refuses_a_missing_folder(self):
        """A --root that is not a folder, or no value, is a usage error."""
        code, _, err = self.run_main('--root', os.path.join(self.root, 'nope'), 'show', WORK)
        self.assertEqual(code, 2)
        self.assertIn('--root needs an existing folder', err)
        code, _, _ = self.run_main('--root')
        self.assertEqual(code, 2)
