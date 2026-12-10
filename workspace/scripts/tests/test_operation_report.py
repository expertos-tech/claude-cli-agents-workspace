"""Unit tests of scripts/operation-report.py (product-urgent-fixes BR-11, AC-11), in-process so the coverage gate
measures them, on a throwaway workspace root with invented events and transcript records (billing-api, acme)."""

import contextlib
import datetime
import importlib.util
import io
import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location('operation_report', SCRIPTS / 'operation-report.py')
op = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(op)

SESSION = 'session-acme-1'
OTHER = 'session-acme-2'


def iso(moment):
    """The UTC ISO time, milliseconds, of epoch seconds."""
    return op.log.stamp(moment)


class Workspace(unittest.TestCase):
    """A workspace root with the usage log on, a folder of transcripts, and the session SESSION."""

    def setUp(self):
        """Creates the root and the transcripts; the operation started 120 seconds ago (T0)."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = os.path.realpath(tmp.name)
        self.root = os.path.join(self.base, 'workspace')
        self.transcripts = os.path.join(self.base, 'transcripts')
        os.makedirs(os.path.join(self.root, '.work', 'usage-log'))
        os.makedirs(self.transcripts)
        Path(self.root, '.work', 'usage-log', 'on').write_text('', encoding='utf-8')
        patcher = mock.patch.dict(os.environ, {'CLAUDE_CODE_SESSION_ID': SESSION})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.t0 = float(int(time.time()) - 120)

    def events(self, *items):
        """Appends events to the daily file of the log: each (offset from T0, fields)."""
        for offset, fields in items:
            op.log.append(self.root, [{'session': SESSION, **fields}], now=self.t0 + offset)

    def records(self, *items):
        """Writes transcript records of SESSION in the root: each (offset from T0, fields)."""
        lines = []
        for offset, fields in items:
            record = {'timestamp': iso(self.t0 + offset), 'cwd': self.root, 'sessionId': SESSION, **fields}
            lines.append(json.dumps(record) + '\n')
        with open(os.path.join(self.transcripts, SESSION + '.jsonl'), 'a', encoding='utf-8') as handle:
            handle.writelines(lines)

    def main(self, *argv):
        """Runs main in-process with the root; returns (exit code, stdout, stderr)."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = op.main([*argv, '--root', self.root])
        return code, out.getvalue(), err.getvalue()

    def a_merge(self):
        """The events and records of one /merge: three phases, tools, an Agent, refusals, a wait, a question, a
        repeated call, and an event of another session that never counts."""
        self.events(
            (0, {'event': 'phase', 'operation': 'merge', 'name': 'start'}),
            (10, {'event': 'phase', 'operation': 'merge', 'name': '2'}),
            (11, {'event': 'tool-start', 'tool': 'Bash', 'id': 't1'}),
            (14, {'event': 'tool-end', 'tool': 'Bash', 'id': 't1'}),
            (15, {'event': 'tool-start', 'tool': 'Read', 'id': 't2'}),
            (15.5, {'event': 'tool-end', 'tool': 'Read', 'id': 't2'}),
            (20, {'event': 'tool-start', 'tool': 'Agent', 'id': 't3', 'agent': 'reviewer', 'model': 'opus',
                  'effort': 'medium'}),
            (35, {'event': 'tool-end', 'tool': 'Agent', 'id': 't3', 'agent_id': 'a1'}),
            (40, {'event': 'phase', 'operation': 'merge', 'name': '3-review'}),
            (50, {'event': 'tool-start', 'tool': 'Bash', 'id': 't4'}),
            (51, {'event': 'refusal', 'guard': 'guard-bash', 'decision': 'deny'}),
            (52, {'event': 'refusal', 'guard': 'guard-bash', 'decision': 'deny'}),
            (53, {'event': 'refusal', 'guard': 'guard-write', 'decision': 'ask'}),
        )  # fmt: skip
        op.log.append(self.root, [{'session': OTHER, 'event': 'refusal', 'guard': 'x', 'decision': 'deny'}],
                      now=self.t0 + 54)  # fmt: skip
        bash = {'type': 'tool_use', 'name': 'Bash', 'id': 'b1', 'input': {'command': 'make test'}}
        self.records(
            (5, {'type': 'assistant', 'message': {'content': [{'type': 'text', 'text': 'Which branch?'}]}}),
            (8, {'type': 'user', 'origin': {'kind': 'human'}, 'message': {'content': 'developer'}}),
            (12, {'type': 'assistant', 'message': {'content': [bash]}}),
            (13, {'type': 'attachment', 'attachment': {'type': 'queued_command', 'origin': {'kind': 'human'},
                                                       'prompt': 'stop after the review'}}),
            (16, {'type': 'assistant', 'message': {'content': [{**bash, 'id': 'b2'}]}}),
            (21, {'type': 'assistant', 'isSidechain': True, 'agentId': 'a1', 'effort': 'medium',
                  'message': {'id': 'm1', 'model': 'claude-opus-5-5', 'usage': {'input_tokens': 100,
                                                                                 'output_tokens': 7}}}),
            (34, {'type': 'assistant', 'isSidechain': True, 'agentId': 'a1',
                  'message': {'id': 'm2', 'model': 'claude-opus-5-5', 'usage': {'input_tokens': 50,
                                                                                 'output_tokens': 3}}}),
            (41, {'type': 'assistant', 'message': {'content': [{'type': 'tool_use', 'name': 'AskUserQuestion',
                                                                'id': 'q1', 'input': {}}]}}),
            (46, {'type': 'user', 'message': {'content': [{'type': 'tool_result', 'tool_use_id': 'q1'}]}}),
        )  # fmt: skip


class Report(Workspace):
    """report: the numbers of BR-11, written once per operation."""

    def test_ac11_the_entry_of_a_merge_and_the_same_numbers_again(self):
        """product-urgent-fixes AC-11: with the flag on, when a /merge ends, the log holds its entry with total time,
        time per phase, time waiting for the person, slowest tools, repeats, refusals and tokens per subagent, and the
        same numbers come out when the script runs again on the same events."""
        self.a_merge()
        until = iso(self.t0 + 60)
        argv = ('report', '--operation', '/merge', '--until', until, '--transcripts', self.transcripts)
        code, out, err = self.main(*argv)
        self.assertEqual((code, err), (0, ''))
        entry = json.loads(out)
        self.assertEqual(entry['operation'], '/merge')
        self.assertEqual(entry['session'], SESSION)
        self.assertAlmostEqual(entry['total_s'], 60.001, places=3)
        self.assertEqual([p['name'] for p in entry['phases']], ['start', '2', '3-review'])
        self.assertEqual([round(p['s']) for p in entry['phases']], [10, 30, 20])
        self.assertAlmostEqual(entry['waiting_s'], 8.0, places=2)
        self.assertEqual(entry['slowest_tools'][0], {'tool': 'Agent', 'ms': 15000, 'agent': 'reviewer'})
        self.assertEqual([t['tool'] for t in entry['slowest_tools']], ['Agent', 'Bash', 'Read'])
        self.assertEqual(entry['unfinished'], 1)
        (repeat,) = entry['repeats']
        self.assertEqual((repeat['tool'], repeat['times'], len(repeat['key'])), ('Bash', 2, 8))
        self.assertEqual(entry['refusals'], [{'guard': 'guard-bash', 'decision': 'deny', 'count': 2},
                                             {'guard': 'guard-write', 'decision': 'ask', 'count': 1}])  # fmt: skip
        (agent,) = entry['subagents']
        self.assertEqual({k: agent[k] for k in ('agent_id', 'type', 'model', 'effort', 'tokens_in', 'tokens_out')},
                         {'agent_id': 'a1', 'type': 'reviewer', 'model': 'claude-opus-5-5', 'effort': 'medium',
                          'tokens_in': 150, 'tokens_out': 10})  # fmt: skip
        # AC-18: each message left with no text answer is named, never its text: the typed one at 8, followed only by
        # tool calls, and the one sent mid-work at 13, followed by a tool call with no text.
        self.assertEqual(entry['unanswered'], [{'at': iso(self.t0 + 8), 'queued': False, 'chars': 9},
                                               {'at': iso(self.t0 + 13), 'queued': True, 'chars': 21}])  # fmt: skip
        self.assertEqual(entry['diagnosis'], '')
        path = Path(self.root, 'logs', 'usage', 'operations.jsonl')
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        self.assertEqual([json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()], [entry])
        self.assertNotIn('make test', path.read_text(encoding='utf-8'))
        self.assertNotIn('stop after the review', path.read_text(encoding='utf-8'))
        # The same events again, with the since and until the entry records: the same numbers, one entry.
        code, again, _err = self.main('report', '--operation', 'merge', '--since', entry['since'], '--until', until,
                                      '--transcripts', self.transcripts)  # fmt: skip
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(again), entry)
        self.assertEqual(len(path.read_text(encoding='utf-8').splitlines()), 1)

    def test_the_diagnosis_is_kept_and_cleaned(self):
        """product-urgent-fixes BR-11: diagnose writes one line, its secrets removed; a report again keeps it."""
        self.a_merge()
        argv = ('report', '--operation', '/merge', '--until', iso(self.t0 + 60), '--transcripts', self.transcripts)
        entry = json.loads(self.main(*argv)[1])
        line = 'most time in the review;\nkey ghp_' + 'a' * 36
        self.assertEqual(
            self.main('diagnose', '--id', entry['id'], '--line', line), (0, f'diagnosis: {entry["id"]}\n', '')
        )
        stored = json.loads(Path(self.root, 'logs', 'usage', 'operations.jsonl').read_text(encoding='utf-8'))
        self.assertEqual(stored['diagnosis'], 'most time in the review; key [secret removed]')
        self.main(*argv)
        stored = json.loads(Path(self.root, 'logs', 'usage', 'operations.jsonl').read_text(encoding='utf-8'))
        self.assertEqual(stored['diagnosis'], 'most time in the review; key [secret removed]')
        code, _out, err = self.main('diagnose', '--id', 'nope', '--line', 'x')
        self.assertEqual(code, 1)
        self.assertIn('no operation entry', err)

    def test_phases_before_the_first_mark_and_with_none(self):
        """product-urgent-fixes BR-11: a window opened before the first mark has the phase before; none: all."""
        self.events((30, {'event': 'phase', 'operation': 'merge', 'name': 'start'}))
        argv = ('report', '--operation', '/merge', '--since', iso(self.t0), '--until', iso(self.t0 + 40),
                '--transcripts', self.transcripts)  # fmt: skip
        entry = json.loads(self.main(*argv)[1])
        self.assertEqual([(p['name'], round(p['s'])) for p in entry['phases']], [('before', 30), ('start', 10)])
        entry = json.loads(self.main('report', '--operation', '/commit', '--since', iso(self.t0), '--until',
                                     iso(self.t0 + 40), '--transcripts', self.transcripts)[1])  # fmt: skip
        self.assertEqual(entry['phases'], [{'name': 'all', 's': 40.0}])
        self.assertEqual((entry['waiting_s'], entry['repeats'], entry['subagents']), (0.0, [], []))

    def test_old_entries_are_dropped(self):
        """product-urgent-fixes BR-11: entries older than the log keeps go when the file is written; a broken line
        too."""
        path = Path(self.root, 'logs', 'usage', 'operations.jsonl')
        path.parent.mkdir(parents=True)
        path.write_text('{"id": "old", "until": "2020-01-01T00:00:00Z"}\nnot json\n', encoding='utf-8')
        self.main('report', '--operation', '/merge', '--since', iso(self.t0), '--until', iso(self.t0 + 1),
                  '--transcripts', self.transcripts)  # fmt: skip
        self.assertEqual([json.loads(line)['operation'] for line in path.read_text(encoding='utf-8').splitlines()],
                         ['/merge'])  # fmt: skip


class Phase(Workspace):
    """phase: one event per mark, with the flag on only."""

    def test_a_phase_event(self):
        """product-urgent-fixes BR-11: phase writes operation, name and session, metadata only."""
        code, out, _err = self.main('phase', 'start', '--operation', '/request')
        self.assertEqual((code, out), (0, 'phase: /request start\n'))
        (event,) = op.log.log_events(self.root, time.time() - 60, time.time() + 1)
        self.assertEqual({k: event[k] for k in ('event', 'operation', 'name', 'session')},
                         {'event': 'phase', 'operation': 'request', 'name': 'start', 'session': SESSION})  # fmt: skip


class FlagOff(Workspace):
    """With the usage log off, nothing is written and every command exits 0."""

    def test_nothing_with_the_flag_off(self):
        """product-urgent-fixes BR-11: the flag off: one line each, no file under logs/."""
        Path(self.root, '.work', 'usage-log', 'on').unlink()
        for argv, line in (
            (('phase', 'start', '--operation', '/merge'), 'usage log: off: no phase recorded\n'),
            (('report', '--operation', '/merge'), 'usage log: off: no operation report\n'),
            (('diagnose', '--id', 'abc', '--line', 'x'), 'usage log: off: no diagnosis recorded\n'),
        ):
            self.assertEqual(self.main(*argv), (0, line, ''), argv)
        self.assertFalse(Path(self.root, 'logs').exists())


class Errors(Workspace):
    """Usage errors, no start mark, a log that cannot be written, the help."""

    def test_usage_errors(self):
        """Each wrong command line: 2 and a line on stderr."""
        for argv in (
            ('nope',),
            ('phase', '--operation', '/merge'),
            ('phase', 'a b', '--operation', '/merge'),
            ('phase', 'start'),
            ('report',),
            ('report', '--operation', '/merge', '--since', 'soon'),
            ('report', '--operation', '/merge', '--since', iso(self.t0 + 9), '--until', iso(self.t0)),
            ('report', '--operation', '/merge', 'extra'),
            ('report', '--operation'),
            ('report', '--operation', '/merge', '--bogus', 'x'),
            ('diagnose', '--id', 'abc'),
        ):
            code, _out, err = self.main(*argv)
            self.assertEqual(code, 2, argv)
            self.assertTrue(err.startswith('error: '), argv)
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            self.assertEqual(op.main(['phase', 'start', '--operation', 'merge', '--root', '/nonexistent/acme']), 2)

    def test_no_start_mark_and_a_log_that_cannot_be_written(self):
        """No start phase: 1, naming --since; a folder of the log that is a link: 1."""
        code, _out, err = self.main('report', '--operation', '/merge')
        self.assertEqual(code, 1)
        self.assertIn('give --since', err)
        os.makedirs(os.path.join(self.base, 'elsewhere'))
        os.symlink(os.path.join(self.base, 'elsewhere'), os.path.join(self.root, 'logs'))
        code, _out, err = self.main('phase', 'start', '--operation', '/merge')
        self.assertEqual(code, 1)
        self.assertIn('cannot be read or written', err)

    def test_help(self):
        """--help on stdout with 0; nothing at all: on stderr with 2."""
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(op.main(['--help']), 0)
        self.assertIn('Usage: python3 -I -B scripts/operation-report.py phase', out.getvalue())
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(op.main([]), 2)
        self.assertIn('Exit codes:', err.getvalue())


class Helpers(unittest.TestCase):
    """The small functions."""

    def test_entry_id_and_labels(self):
        """The id depends on the operation, the session and since; the operation loses its leading /."""
        since = datetime.datetime(2026, 12, 8, tzinfo=datetime.timezone.utc).timestamp()
        self.assertEqual(op.entry_id('merge', 's', since), op.entry_id('merge', 's', since))
        self.assertNotEqual(op.entry_id('merge', 's', since), op.entry_id('merge', 't', since))
        self.assertEqual(op.operation_label('/merge'), 'merge')
        self.assertIsNone(op.operation_label('/'))
        self.assertEqual(op.blocks({'message': 'text'}), [])


if __name__ == '__main__':
    unittest.main()
