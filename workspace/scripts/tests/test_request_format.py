"""Unit tests of scripts/request-format.py, in-process, on a throwaway data root with invented requests
(billing-api)."""

import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location('request_format', SCRIPTS / 'request-format.py')
rf = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(rf)

HEAD = '**Session:** rq-billing-totals | rq-invoice-totals\n\n' + rf.SECURITY_LINE + '\n\n'
FEATURE = (
    '# Invoice totals\n\n' + HEAD + '## 1. Objective\n\nTotals.\n\n## 7. Out of scope\n\nNone.\n\n'
    '## Depends on\n\n- billing-api-auth: its tokens\n\n## 11. Steps and effort\n\n'
    '### step1: the totals\n\nWhy: x. Covers: BR-1.\n\n### step2: the proof\n\nWhy: y. Covers: AC-1.\n'
)
ADJUSTMENT = '# Rename a label\n\n' + HEAD + '**What:** the label.\n**Done when:** it reads Total.\n**Effort:** low\n'
STEP = {'profile': ['developer'], 'model': 'claude-opus-5-5', 'effort': 'medium', 'status': 'pending'}
FIELDS = {'summary': 's', 'keywords': ['totals'], 'type': 'feat', 'focus': 'billing'}


class Base(unittest.TestCase):
    """A data root with requests/index.json and the files of its entries."""

    def setUp(self):
        """Creates the data root custom/ under a temporary folder."""
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'custom'
        self.items = []

    def add(self, name, text, status='to-do', **fields):
        """Writes a request file and its entry."""
        path = f'custom/requests/{status}/{name}.md'
        (self.root.parent / path).parent.mkdir(parents=True, exist_ok=True)
        (self.root.parent / path).write_text(text, encoding='utf-8')
        self.items.append({'kind': 'request', 'name': name, 'path': path, 'status': status, **FIELDS, **fields})
        (self.root / 'requests' / 'index.json').write_text(json.dumps({'version': 1, 'items': self.items}))

    def run_main(self, *args):
        """Runs main; returns (exit code, stdout)."""
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = rf.main(['--root', str(self.root), *args])
        return code, out.getvalue()


class Check(Base):
    """check_request on one file and entry."""

    def test_feature_in_the_format(self):
        """A feature with its session and security lines, step headings and the same index steps: no gap."""
        steps = [{'id': 'step1', **STEP}, {'id': 'step2', **STEP}]
        after = [{'name': 'billing-api-auth', 'order': 'required'}]
        self.assertEqual(rf.check_request(FEATURE, {**FIELDS, 'steps': steps, 'after': after}, True), [])

    def test_adjustment_in_the_format(self):
        """An adjustment in the short form, no steps: no gap."""
        self.assertEqual(rf.check_request(ADJUSTMENT, dict(FIELDS), True), [])

    def test_session_line_of_two_words_or_more(self):
        """A loose request carries the name its session took, which may hold three words or a suffix; one word is no
        suggestion."""
        for line in ('**Session:** rq-fix-quando-request | rq-fix-quando', '**Session:** rq-login-sso-02 | rq-a-b'):
            text = ADJUSTMENT.replace('**Session:** rq-billing-totals | rq-invoice-totals', line)
            self.assertEqual(rf.check_request(text, dict(FIELDS), True), [], line)
        text = ADJUSTMENT.replace(
            '**Session:** rq-billing-totals | rq-invoice-totals', '**Session:** rq-login | rq-a-b'
        )
        self.assertTrue(any('**Session:**' in gap for gap in rf.check_request(text, dict(FIELDS), True)))

    def test_old_feature(self):
        """The old form: Project and State lines, a table of steps, no steps in the index, unset fields."""
        text = ('# Old\n\n**Project:** acme\n\n**State:** ready.\n\n## 3. Business rules\n\n## 11. Steps and effort\n\n'
                '| Step | Effort |\n| --- | --- |\n| 1. x | high |\n')  # fmt: skip
        gaps = '\n'.join(rf.check_request(text, {'summary': 's'}, True))
        for part in ('**Session:**', 'security line', 'a line the index holds', 'a table in', 'no "### step<n>:"',
                     'keywords, type, focus'):  # fmt: skip
            self.assertIn(part, gaps)

    def test_steps_differ_and_missing_fields(self):
        """Index steps that differ from the headings, and a step with no effort, are named."""
        gaps = rf.check_request(FEATURE, {**FIELDS, 'steps': [{'id': 'step1', 'profile': ['qa'], 'model': 'm',
                                                                'status': 'pending'}]}, True)  # fmt: skip
        self.assertTrue(any('differ from the headings' in g for g in gaps), gaps)
        self.assertTrue(any('without effort' in g for g in gaps), gaps)

    def test_old_adjustment_and_depends_on(self):
        """An adjustment with headings and no What or Effort line; a required after with no Depends on line."""
        text = '# Fix\n\n' + HEAD + 'Size: adjustment.\n\n## What\n\nx\n\n## Effort\n\nlow\n'
        gaps = '\n'.join(rf.check_request(text, {**FIELDS, 'after': [{'name': 'x-auth', 'order': 'required'}]}, True))
        for part in ('"Size: adjustment."', '"## " headings', '"**What:**"', '"**Effort:**', 'x-auth'):
            self.assertIn(part, gaps)

    def test_adjustment_depends_on_line(self):
        """An adjustment names a required after in a "**Depends on:**" line: no gap; a word inside other text is not
        a name."""
        after = [{'name': 'rules', 'order': 'required'}]
        text = ADJUSTMENT + '**Depends on:** `rules`: its custom/rules-config.json\n'
        self.assertEqual(rf.check_request(text, {**FIELDS, 'after': after}, True), [])
        text = FEATURE.replace('- billing-api-auth: its tokens', 'The business rules of billing-api-auth: tokens')
        gaps = rf.check_request(text, {**FIELDS, 'after': after, 'steps': [{'id': f'step{i}', **STEP} for i in (1, 2)]},
                                True)  # fmt: skip
        self.assertTrue(any('not named in "Depends on": rules' in g for g in gaps), gaps)

    def test_effort_line_with_more(self):
        """An Effort line with a reason after the level is named as such, not as missing."""
        gaps = rf.check_request(ADJUSTMENT.replace('**Effort:** low', '**Effort:** high: secrets'), dict(FIELDS), True)
        self.assertEqual(gaps, ['an adjustment whose "**Effort:**" line holds more than the level (low|medium|high)'])

    def test_no_focus(self):
        """--no-focus leaves focus out of the required fields."""
        entry = {k: v for k, v in FIELDS.items() if k != 'focus'}
        self.assertEqual(rf.check_request(ADJUSTMENT, entry, False), [])
        self.assertIn('index fields not set: focus', rf.check_request(ADJUSTMENT, entry, True))


class Main(Base):
    """The command: which requests, the report and the exit code."""

    def test_to_do_and_doing_only(self):
        """Without names, only to-do and doing are checked; all in the format: exit 0."""
        self.add('rename-label', ADJUSTMENT)
        self.add('old-one', '# Old\n', status='dev')
        code, out = self.run_main()
        self.assertEqual(code, 0, out)
        self.assertIn('summary: 1 requests, 1 in the format, 0 to convert', out)

    def test_gaps_exit_1_with_next(self):
        """A request with gaps: one convert line, the summary, the next line, exit 1; --json gives the gaps."""
        self.add('rename-label', ADJUSTMENT)
        self.add('old-one', '# Old\n\n**State:** ready.\n', status='doing')
        code, out = self.run_main()
        self.assertEqual(code, 1)
        self.assertIn('convert old-one: ', out)
        self.assertNotIn('convert rename-label', out)
        self.assertIn('next: convert each in a work branch', out)
        code, out = self.run_main('--json', 'old-one.md')
        self.assertEqual(code, 1)
        self.assertEqual(list(json.loads(out)), ['old-one'])

    def test_usage_errors(self):
        """An unknown name or a missing index: exit 2."""
        self.add('rename-label', ADJUSTMENT)
        self.assertEqual(self.run_main('nope')[0], 2)
        (self.root / 'requests' / 'index.json').unlink()
        self.assertEqual(self.run_main()[0], 2)


if __name__ == '__main__':
    unittest.main()
