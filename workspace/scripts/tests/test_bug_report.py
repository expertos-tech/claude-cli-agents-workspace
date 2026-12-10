"""Unit tests of scripts/bug-report.py (product-urgent-fixes BR-12, AC-12), in-process so the coverage gate measures
them, on a throwaway workspace root with an invented terms list (acme) and an invented execution record
(billing-api)."""

import contextlib
import importlib.util
import io
import json
import os
import re
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location('bug_report', SCRIPTS / 'bug-report.py')
br = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(br)

SESSION = 'session-acme-1'
SECRET = 'ghp_' + 'Z' * 36
VERSION = '0.2.0-rc.1+12.abc1234'


class Workspace(unittest.TestCase):
    """A workspace root with a custom layer holding a terms list, the session SESSION and a fixed version."""

    def setUp(self):
        """Creates the root; the usage log is off."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = os.path.join(os.path.realpath(tmp.name), 'workspace')
        os.makedirs(os.path.join(self.root, 'custom'))
        Path(self.root, 'custom', 'core-terms.txt').write_text('﻿# invented\n  acme[- ]?corp  \n\n', encoding='utf-8')
        env = {'CLAUDE_CODE_SESSION_ID': SESSION}
        patcher = mock.patch.dict(os.environ, env)
        patcher.start()
        self.addCleanup(patcher.stop)
        os.environ.pop('AIWP_TERMS_FILE', None)
        version = mock.patch.object(br.log, 'version', return_value=VERSION)
        version.start()
        self.addCleanup(version.stop)

    def main(self, *argv):
        """Runs main in-process with the root; returns (exit code, stdout, stderr)."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = br.main([*argv, '--root', self.root])
        return code, out.getvalue(), err.getvalue()

    def failed_run(self):
        """An execution record with a pass and a failed run of the session, as run-record.py writes them."""
        folder = Path(self.root, '.work', 'logs', 'a1b2c3d4e5f6')
        folder.mkdir(parents=True)
        start = time.strftime('%Y-%m-%dT%H:%M:%S+00:00', time.gmtime())
        base = {'script': 'python3', 'step': 'unittest', 'cwd': '.', 'start': start, 'end': start, 'duration': 1.5,
                'log': 'x.log', 'commit': None, 'dirty': None, 'end_commit': None, 'end_dirty': None,
                'session': SESSION}  # fmt: skip
        steps = [
            {**base, 'n': 1, 'command': ['true'], 'exit_code': 0, 'result': 'pass'},
            {**base, 'n': 2, 'command': ['python3', '-m', 'unittest', 'tests/test_invoice.py'], 'exit_code': 1,
             'result': 'fail', 'level': 1, 'class': 'code',
             'signature': 'python3 -m unittest test_invoice.py: FAIL: test_total'},
        ]  # fmt: skip
        record = {'id': 'a1b2c3d4e5f6', 'branch': 'feat/billing-api', 'base': '', 'start': '', 'created': '',
                  'steps': steps}  # fmt: skip
        (folder / 'request-steps.json').write_text(json.dumps(record), encoding='utf-8')

    def written(self, out):
        """The text of the report a write printed."""
        return Path(self.root, out.strip()).read_text(encoding='utf-8')


class Write(Workspace):
    """write: the report, cleaned, with what is known of the moment."""

    def test_ac12_flag_off_text_version_operation_and_errors_with_no_secret_or_term(self):
        """product-urgent-fixes AC-12: given the flag off, when the person runs /bug-report with a text, then the
        report holds the text, the version, the operation and the last errors, and holds no secret and no term of
        custom/core-terms.txt."""
        self.failed_run()
        text = f'The merge for ACME Corp stopped; it printed {SECRET} from {self.root}/custom'
        code, out, err = self.main('write', '--text', text, '--operation', '/merge')
        self.assertEqual((code, err), (0, ''))
        self.assertRegex(out.strip(), r'^custom/bug-reports/\d{4}-\d\d-\d\d-the-merge-for-company-term-removed\.md$')
        report = self.written(out)
        expected = 'The merge for [company term removed] stopped; it printed [secret removed] from <workspace>/custom'
        self.assertIn(expected, report)
        self.assertIn(f'- Version: {VERSION}', report)
        self.assertIn('- Operation: /merge', report)
        self.assertIn(f'- Session: {SESSION}', report)
        self.assertIn('- Usage log: off', report)
        self.assertIn('- Failed command: `python3 -m unittest test_invoice.py`', report)
        self.assertRegex(report, r'- \S+Z `python3 -m unittest test_invoice.py` failed \(code\): .*FAIL: test_total')
        self.assertIn('- Operating system: ', report)
        self.assertNotIn(SECRET, report)
        self.assertIsNone(re.search(r'(?i)acme[- ]?corp', report))
        self.assertNotIn(self.root, report)
        self.assertTrue(report.rstrip().endswith('## Context'))
        self.assertEqual(Path(self.root, out.strip()).stat().st_mode & 0o777, 0o600)
        self.assertFalse(Path(self.root, 'logs').exists(), 'the flag off writes nothing to the usage log')

    def test_the_usage_log_on_adds_its_events_and_the_operation(self):
        """product-urgent-fixes BR-12: with the flag on, the refusals, the calls with no end and the failed hooks of
        the session in the last 2 hours, and the operation it ran when none is given."""
        os.makedirs(os.path.join(self.root, '.work', 'usage-log'))
        Path(self.root, '.work', 'usage-log', 'on').write_text('', encoding='utf-8')
        now = time.time()
        br.log.append(self.root, [
            {'session': SESSION, 'event': 'prompt', 'chars': 6, 'command': 'request'},
            {'session': SESSION, 'event': 'tool-start', 'tool': 'Bash', 'id': 't1'},
            {'session': SESSION, 'event': 'refusal', 'guard': 'guard-bash', 'decision': 'deny'},
            {'session': SESSION, 'event': 'hook', 'hook': 'guard-bash.sh', 'step': 'x', 'ms': 3, 'exit': 2},
            {'session': 'session-acme-2', 'event': 'refusal', 'guard': 'other-guard', 'decision': 'deny'},
        ], now=now - 60)  # fmt: skip
        with mock.patch.object(br.log, 'transcripts_folder', return_value=os.path.join(self.root, 'none')):
            code, out, _err = self.main('write', '--text', 'it stopped', '--severity', 'critical')
        self.assertEqual(code, 0)
        report = self.written(out)
        self.assertIn('- Operation: /request', report)
        self.assertIn('- Usage log: on', report)
        self.assertIn('refused by guard-bash (deny)', report)
        self.assertIn('a call of Bash with no end', report)
        self.assertIn('hook guard-bash.sh exited 2', report)
        self.assertNotIn('other-guard', report)
        self.assertIn('- Severity: critical', report)
        self.assertIn('- none recorded in the execution records', report)

    def test_a_name_taken_gets_a_number(self):
        """Two reports of the same words the same day: -2."""
        first = self.main('write', '--text', 'Login fails')[1].strip()
        second = self.main('write', '--text', 'Login fails')[1].strip()
        self.assertTrue(second.endswith('-login-fails-2.md'), second)
        self.assertNotEqual(first, second)
        self.assertEqual(br.slug('???'), 'report')
        self.assertEqual(br.slug('Ação no Ícone'), 'acao-no-icone')

    def test_terms_that_cannot_be_checked_refuse(self):
        """product-urgent-fixes BR-12: AIWP_TERMS_FILE naming no file, a list that cannot be read, a term still
        there after cleaning, a grep that fails: 1 and nothing written."""
        with mock.patch.dict(os.environ, {'AIWP_TERMS_FILE': os.path.join(self.root, 'missing.txt')}):
            code, _out, err = self.main('write', '--text', 'x')
        self.assertEqual(code, 1)
        self.assertIn('AIWP_TERMS_FILE', err)
        with mock.patch.object(br, 'grep_terms', side_effect=[[], True]):
            code, _out, err = self.main('write', '--text', 'x')
        self.assertEqual(code, 1)
        self.assertIn('still in the text', err)
        with mock.patch.object(br.subprocess, 'run', return_value=mock.Mock(returncode=2, stdout=b'')):
            self.assertEqual(self.main('write', '--text', 'x')[0], 1)
        with mock.patch.object(br.subprocess, 'run', side_effect=OSError('no grep')):
            self.assertEqual(self.main('write', '--text', 'x')[0], 1)
        Path(self.root, 'custom', 'core-terms.txt').write_bytes(b'\xff\xfe\x00')
        self.assertEqual(self.main('write', '--text', 'x')[0], 1)
        self.assertFalse(Path(self.root, 'custom', 'bug-reports').exists())
        Path(self.root, 'custom', 'core-terms.txt').unlink()
        self.assertEqual(self.main('write', '--text', 'acme corp')[0], 0, 'no list: nothing to keep apart')


class Context(Workspace):
    """context: one cleaned line under Context."""

    def test_context_lines(self):
        """product-urgent-fixes BR-12: the subagent's lines go under Context, cleaned; another file is refused."""
        out = self.main('write', '--text', 'it stopped')[1].strip()
        self.assertEqual(self.main('context', out, '--line', 'the review\nof acme-corp')[0], 0)
        self.assertEqual(self.main('context', os.path.join(self.root, out), '--line', f'token {SECRET}')[0], 0)
        report = self.written(out)
        self.assertTrue(
            report.endswith('## Context\n\n- the review of [company term removed]\n- token [secret removed]\n')
        )
        for given in ('custom/core-terms.txt', 'custom/bug-reports/none.md', '../outside.md'):
            code, _out, err = self.main('context', given, '--line', 'x')
            self.assertEqual(code, 1, given)
            self.assertIn('not a report', err)


class Gather(Workspace):
    """gather: one document of a period, ordered by severity."""

    def report(self, name, severity, when):
        """Writes a report file as write does."""
        folder = Path(self.root, 'custom', 'bug-reports')
        folder.mkdir(parents=True, exist_ok=True)
        text = f'# Bug report: {name}\n\n- Severity: {severity}\n- Time: {when}\n\n## What happened\n\nx\n'
        (folder / name).write_text(text, encoding='utf-8')

    def test_gather_orders_by_severity_then_time(self):
        """product-urgent-fixes BR-12: the reports of the period, critical first; outside it, a gathered file and a
        file that is no report left out."""
        self.report('a.md', 'low', '2026-12-02T10:00:00Z')
        self.report('b.md', 'critical', '2026-12-03T10:00:00Z')
        self.report('c.md', 'high', '2026-12-04T10:00:00Z')
        self.report('d.md', 'high', '2026-12-01T09:00:00Z')
        self.report('e.md', 'critical', '2026-11-30T23:59:59Z')
        self.report('f.md', 'whatever', '2026-12-05T10:00:00Z')
        Path(self.root, 'custom', 'bug-reports', 'notes.md').write_text('# notes\n', encoding='utf-8')
        code, out, _err = self.main('gather', '--since', '2026-12-01', '--until', '2026-12-05')
        self.assertEqual((code, out), (0, 'custom/bug-reports/gathered-2026-12-01-to-2026-12-05.md\n'))
        text = Path(self.root, out.strip()).read_text(encoding='utf-8')
        rows = [line.split('|')[4].strip() for line in text.splitlines() if line.startswith('| ') and '`' in line]
        self.assertEqual(rows, ['`b.md`', '`d.md`', '`c.md`', '`f.md`', '`a.md`'])
        self.assertIn('## Bug report: b.md', text)
        self.assertIn('### What happened', text)
        self.assertEqual(Path(self.root, out.strip()).stat().st_mode & 0o777, 0o600)
        code, out, _err = self.main('gather', '--since', '2026-12-01', '--until', '2026-12-05')
        self.assertEqual(code, 0)
        self.assertNotIn('`gathered-', Path(self.root, out.strip()).read_text(encoding='utf-8'))
        self.assertEqual(self.main('gather', '--since', '2030-01-01'), (0, 'no report in that period\n', ''))


class Errors(Workspace):
    """Usage errors and the help."""

    def test_usage_errors(self):
        """Each wrong command line: 2 and a line on stderr."""
        for argv in (
            ('nope',),
            ('write',),
            ('write', '--text', '  '),
            ('write', '--text', 'x', '--severity', 'urgent'),
            ('write', '--text', 'x', '--operation', '/'),
            ('write', '--text', 'x', 'extra'),
            ('write', '--text'),
            ('write', '--bogus', 'x'),
            ('context', '--line', 'x'),
            ('gather',),
            ('gather', '--since', 'soon'),
        ):
            code, _out, err = self.main(*argv)
            self.assertEqual(code, 2, argv)
            self.assertTrue(err.startswith('error: '), argv)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(br.main(['write', '--text', 'x', '--root', '/nonexistent/acme']), 2)

    def test_a_folder_that_cannot_be_written(self):
        """custom/bug-reports/ a link: 1; a folder that cannot be written: 1."""
        os.symlink(self.root, os.path.join(self.root, 'custom', 'bug-reports'))
        code, _out, err = self.main('write', '--text', 'x')
        self.assertEqual(code, 1)
        self.assertIn('is a link', err)
        os.unlink(os.path.join(self.root, 'custom', 'bug-reports'))
        with mock.patch.object(br, 'write_private', side_effect=PermissionError(13, 'Permission denied')):
            code, _out, err = self.main('write', '--text', 'x')
        self.assertEqual(code, 1)
        self.assertIn('cannot be read or written', err)

    def test_help(self):
        """--help on stdout with 0; nothing at all: on stderr with 2."""
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(br.main(['--help']), 0)
            self.assertEqual(br.main(['write', '--help']), 0)
        self.assertIn('Usage: python3 -I -B scripts/bug-report.py write', out.getvalue())
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(br.main([]), 2)
        self.assertIn('Exit codes:', err.getvalue())


if __name__ == '__main__':
    unittest.main()
