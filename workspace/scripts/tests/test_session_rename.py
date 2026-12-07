"""Unit tests of scripts/session-rename.py (the rename the skills and /rename-workspace run: it records the name the
session takes at the next firing of scripts/session-title.py)."""

import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

MODULE_PATH = Path(__file__).resolve().parent.parent / 'session-rename.py'
SPEC = importlib.util.spec_from_file_location('session_rename', MODULE_PATH)
rename = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(rename)
REQUEST = '# Login\n\n**Project:** billing-api\n\n**Session:** rq-login-sso | rq-sso-login\n'


class SessionRenameTests(unittest.TestCase):
    """The commands done, closed and text, their exit codes, and the names they record."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        self.config = os.path.join(self.root, 'claude-config')
        os.makedirs(os.path.join(self.config, 'sessions'))
        self.env = mock.patch.dict(os.environ, {'CLAUDE_CONFIG_DIR': self.config, 'CLAUDE_CODE_SESSION_ID': 'me'})
        self.env.start()
        self.pids = {}

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def session(self, session_id, name):
        """Registers a running session of the workspace in the fake Claude Code registry as Claude Code keeps it: one
        file per process, <pid>.json; a session id already registered keeps its process, a new one gets its own."""
        if session_id not in self.pids:
            process = subprocess.Popen(['sleep', '300'])
            self.addCleanup(process.wait)
            self.addCleanup(process.kill)
            self.pids[session_id] = process.pid
        pid = self.pids[session_id]
        info = {'pid': pid, 'sessionId': session_id, 'cwd': self.root, 'name': name}
        with open(os.path.join(self.config, 'sessions', f'{pid}.json'), 'w', encoding='utf-8') as handle:
            json.dump(info, handle)

    def write(self, relative, text):
        """Writes a file under the workspace root."""
        path = os.path.join(self.root, relative)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(text)

    def known(self, session_id, **state):
        """Gives a session a state, as if the hook had named it."""
        with rename.locked(self.root):
            rename.write_state(self.root, session_id, state)

    def run_main(self, *argv):
        """Runs main; returns (exit code, stdout, stderr)."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = rename.main(list(argv), root=self.root)
            except SystemExit as stop:
                code = stop.code
        return code, out.getvalue(), err.getvalue()

    def wanted(self, session_id='me'):
        """Returns the wanted name the store keeps for a session."""
        return (rename.read_state(self.root, session_id) or {}).get('wanted')

    def test_done_names_the_end_of_the_request_this_session_runs(self):
        """BR-3, BR-4b: rq-done-<words> and fix-done-<words> from the life the hook recorded."""
        self.known('me', applied='rq-login-sso', kind='rq', words='login-sso', request='a.md')
        code, out, _ = self.run_main('done')
        self.assertEqual(
            (code, out),
            (0, 'wanted: rq-done-login-sso (the hook applies it when the rename trigger ends, in a few seconds)\n'),
        )
        self.assertNotIn('next', out)
        state = rename.read_state(self.root, 'me')
        self.assertEqual(state['wanted'], 'rq-done-login-sso')
        self.assertEqual((state['applied'], state['request']), ('rq-login-sso', 'a.md'))
        self.known('me', applied='fix-login-fails', kind='fix', words='login-fails')
        self.assertEqual(self.run_main('done')[0], 0)
        self.assertEqual(self.wanted(), 'fix-done-login-fails')
        self.assertEqual(self.run_main('closed')[0], 0)
        self.assertEqual(self.wanted(), 'fix-closed-login-fails')

    def test_closed_of_a_release_and_its_held_name(self):
        """AC-6, BR-4, BR-4a: ai-workspace-closed-release-<project>; held by an open session: exit 3 and nothing
        recorded, so the skill asks first; with --suffix, -02, which the session keeps (W-2): held again, -02-02."""
        self.known('me', applied='ai-workspace-release-billing-api', kind='release', words='billing-api')
        self.session('other', 'ai-workspace-closed-release-billing-api')
        code, out, _ = self.run_main('closed')
        self.assertEqual(code, rename.EXIT_HELD)
        self.assertIn('held: ai-workspace-closed-release-billing-api', out)
        self.assertIsNone(self.wanted())
        self.assertEqual(self.run_main('closed', '--suffix')[0], 0)
        self.assertEqual(self.wanted(), 'ai-workspace-closed-release-billing-api-02')
        self.session('third', 'ai-workspace-closed-release-billing-api-02')
        self.assertEqual(self.run_main('done', '--suffix')[0], 0)
        self.assertEqual(self.wanted(), 'ai-workspace-closed-release-billing-api-02-02')

    def test_closed_takes_the_words_the_request_used(self):
        """AC-5, BR-3: a merge in a session that did not run the request takes the words its /request used, else the
        first suggestion of its session line, else its file name."""
        self.write('custom/requests/qa/billing/a.md', REQUEST)
        self.known('runner', applied='rq-sso-login', kind='rq', words='sso-login', request='a.md')
        self.assertEqual(self.run_main('closed', '--request', 'custom/requests/qa/billing/a.md')[0], 0)
        self.assertEqual(self.wanted(), 'rq-closed-sso-login')
        for session_id in ('runner', 'me'):
            os.remove(os.path.join(rename.store_folder(self.root), f'{session_id}.json'))
        self.assertEqual(self.run_main('closed', '--request', 'a.md')[0], 0)
        self.assertEqual(self.wanted(), 'rq-closed-login-sso')
        self.write('custom/requests/doing/2026-11-20-add-export.md', '# Export\n')
        self.assertEqual(self.run_main('closed', '--request', '2026-11-20-add-export.md')[0], 0)
        self.assertEqual(self.wanted(), 'rq-closed-add-export')
        self.assertEqual(self.run_main('closed', '--request', 'gone-away.md')[0], 0)
        self.assertEqual(self.wanted(), 'rq-closed-gone-away')
        self.assertEqual(rename.request_path(self.root, '../outside.md'), None)
        self.assertEqual(rename.request_path(self.root, 'custom/requests/qa/billing/a.md'),
                         os.path.realpath(os.path.join(self.root, 'custom/requests/qa/billing/a.md')))  # fmt: skip

    def test_a_bare_request_name_is_looked_up_pending_then_doing_then_qa(self):
        """BR-3: closed --request <name> finds the file in custom/requests/, else doing/, else qa/<project>/, in that
        order (the merged_places of the default profile)."""
        places = ('custom/requests/r.md', 'custom/requests/doing/r.md', 'custom/requests/qa/billing/r.md')
        for place in places:
            self.write(place, '# r\n')
        for place in places:
            self.assertEqual(rename.request_path(self.root, 'r.md'), os.path.realpath(os.path.join(self.root, place)))
            os.remove(os.path.join(self.root, place))
        self.assertIsNone(rename.request_path(self.root, 'r.md'))

    def test_a_session_with_no_request_has_nothing_to_end(self):
        self.assertEqual(self.run_main('done')[:2], (1, ''))
        self.known('me', applied='ai-workspace-03')
        code, _, err = self.run_main('closed')
        self.assertEqual(code, 1)
        self.assertIn('runs no request', err)
        self.assertEqual(self.run_main('closed', '--request=---.md')[0], 1)

    def test_text_is_normalized_and_takes_a_suffix_when_held(self):
        """AC-7, BR-7: lowercase ASCII, no accents, words joined by hyphens; -02, -03 when a running session holds
        it; the session's life becomes that name, its suffix included."""
        self.session('other', 'rq-ajuste-do-login-sso')
        code, out, _ = self.run_main('text', 'Ajuste do Login SSO')
        self.assertEqual(code, 0)
        self.assertIn('rq-ajuste-do-login-sso-02', out)
        state = rename.read_state(self.root, 'me')
        self.assertEqual((state['kind'], state['words']), ('rq', 'ajuste-do-login-sso-02'))
        self.session('me', 'rq-ajuste-do-login-sso-02')
        self.assertEqual(self.run_main('text', 'Ação', 'Rápida!', 'já')[0], 0)
        self.assertEqual(self.wanted(), 'rq-acao-rapida-ja')
        self.assertEqual(self.run_main('text', 'rq-already-prefixed')[0], 0)
        self.assertEqual(self.wanted(), 'rq-already-prefixed')
        self.assertEqual(self.run_main('text', '--kind', 'fix', 'Login on Safari')[0], 0)
        self.assertEqual(self.wanted(), 'fix-login-on-safari')
        self.assertEqual(self.run_main('done')[0], 0)
        self.assertEqual(self.wanted(), 'fix-done-login-on-safari')
        self.assertEqual(self.run_main('text', 'word ' * 40)[0], 0)
        self.assertLessEqual(len(self.wanted()), len('rq-') + rename.MAX_WORDS)
        self.assertEqual(self.run_main('text', '!!! ???')[0], 2)

    def test_text_keeps_the_request_whose_suggestions_were_held(self):
        """BR-2, BR-3, AC-5: the hook recorded the request with no words (both suggestions held); the name the person
        gives keeps it, so a closed --request from another session takes those words."""
        self.write('custom/requests/a.md', REQUEST)
        self.known('me', applied='ai-workspace-01', kind='rq', request='a.md')
        self.assertEqual(self.run_main('text', 'login v2')[0], 0)
        state = rename.read_state(self.root, 'me')
        self.assertEqual((state['words'], state['request'], state['applied']), ('login-v2', 'a.md', 'ai-workspace-01'))
        with mock.patch.dict(os.environ, {'CLAUDE_CODE_SESSION_ID': 'merger'}):
            self.assertEqual(self.run_main('closed', '--request', 'a.md')[0], 0)
        self.assertEqual(self.wanted('merger'), 'rq-closed-login-v2')

    def test_a_suffix_stays_in_every_next_name_of_the_session(self):
        """W-2: the suffix a name takes is part of the session's words, so done and closed keep it: from text, from
        done --suffix and from a release's closed --suffix."""
        self.session('other', 'rq-ajuste-do-login-sso')
        self.assertEqual(self.run_main('text', 'Ajuste do Login SSO')[0], 0)
        self.assertEqual(self.wanted(), 'rq-ajuste-do-login-sso-02')
        self.assertEqual(rename.read_state(self.root, 'me')['words'], 'ajuste-do-login-sso-02')
        self.assertEqual(self.run_main('done')[0], 0)
        self.assertEqual(self.wanted(), 'rq-done-ajuste-do-login-sso-02')
        self.assertEqual(self.run_main('closed')[0], 0)
        self.assertEqual(self.wanted(), 'rq-closed-ajuste-do-login-sso-02')
        self.known('me', applied='fix-login-fails', kind='fix', words='login-fails')
        self.session('third', 'fix-done-login-fails')
        self.assertEqual(self.run_main('done', '--suffix')[0], 0)
        self.assertEqual(self.wanted(), 'fix-done-login-fails-02')
        self.assertEqual(self.run_main('closed')[0], 0)
        self.assertEqual(self.wanted(), 'fix-closed-login-fails-02')
        self.known('me', applied='ai-workspace-release-shop', kind='release', words='shop')
        self.session('fourth', 'ai-workspace-closed-release-shop')
        self.assertEqual(self.run_main('closed', '--suffix')[0], 0)
        self.assertEqual(rename.read_state(self.root, 'me')['words'], 'shop-02')

    def test_text_drops_the_request_the_session_ran_before(self):
        """W-3: a session that ran /request a.md and is then renamed to another topic no longer answers for a.md: a
        closed --request a.md from another session takes a.md's own words, never the other topic."""
        self.write('custom/requests/qa/billing/a.md', REQUEST)
        self.known('me', applied='rq-login-sso', kind='rq', words='login-sso', request='a.md')
        self.assertEqual(self.run_main('text', 'other topic')[0], 0)
        state = rename.read_state(self.root, 'me')
        self.assertEqual((state['words'], state.get('request')), ('other-topic', None))
        with mock.patch.dict(os.environ, {'CLAUDE_CODE_SESSION_ID': 'merger'}):
            self.assertEqual(self.run_main('closed', '--request', 'a.md')[0], 0)
        self.assertEqual(self.wanted('merger'), 'rq-closed-login-sso')

    def test_root_is_no_option(self):
        """W-1: the root is always the folder above the script's scripts/; --root, before or after the command, is a
        usage error (exit 2) and writes nothing, there or in the workspace."""
        workspace = os.path.join(self.root, 'ws')
        other = os.path.join(self.root, 'elsewhere')
        os.makedirs(os.path.join(workspace, 'scripts'))
        os.makedirs(other)
        script = os.path.join(workspace, 'scripts', 'session-rename.py')
        shutil.copy(MODULE_PATH, script)
        env = {**os.environ, 'CLAUDE_CODE_SESSION_ID': 'abc-123'}
        for argv in (['--root', other, 'text', 'x'], ['text', '--root', other, 'x'], [f'--root={other}', 'done']):
            done = subprocess.run(['python3', '-I', '-B', script, *argv], capture_output=True, text=True, env=env,
                                  check=False)  # fmt: skip
            self.assertEqual(done.returncode, 2, argv)
            self.assertEqual(os.listdir(other), [], argv)
            self.assertFalse(os.path.exists(os.path.join(workspace, '.history')), argv)
        done = subprocess.run(['python3', '-I', '-B', script, 'text', 'x'], capture_output=True, text=True, env=env,
                              check=False)  # fmt: skip
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(rename.read_state(workspace, 'abc-123')['wanted'], 'rq-x')

    def test_usage_errors_and_missing_session(self):
        self.assertEqual(self.run_main()[0], 2)
        self.assertEqual(self.run_main('rename-it')[0], 2)
        self.assertEqual(self.run_main('text')[0], 2)
        self.assertEqual(self.run_main('text', '--kind', 'release', 'x')[0], 2)
        for session_id in ('', '../evil', 'a/b'):
            with mock.patch.dict(os.environ, {'CLAUDE_CODE_SESSION_ID': session_id}):
                code, _, err = self.run_main('text', 'x')
                self.assertEqual(code, 1)
                self.assertIn('no session id', err)
        self.assertFalse(os.path.exists(rename.store_folder(self.root)))

    def test_a_store_that_cannot_be_written_exits_1(self):
        self.write('.history/session-names', 'a file where the folder should be')
        code, _, err = self.run_main('text', 'x')
        self.assertEqual(code, 1)
        self.assertIn('could not be written', err)

    def test_an_invalid_name_is_never_recorded(self):
        self.known('me', kind='rq', words='a' * 78)
        self.assertEqual(self.run_main('closed')[0], 1)
        self.assertIsNone(self.wanted())

    def test_the_session_line_and_the_file_name(self):
        self.assertEqual(rename.line_suggestions('**Session:** `rq-a-b` | rq-c-d | rq-e-f\n'), ['a-b', 'c-d'])
        self.assertEqual(rename.line_suggestions('**Session:** rq-a-b | rq-a-b\n'), ['a-b'])
        self.assertEqual(
            rename.line_suggestions('**Session:** Login SSO | fix-sso-login\n'), ['login-sso', 'sso-login']
        )
        self.assertEqual(rename.line_suggestions('no line'), [])
        self.assertEqual(rename.file_suggestions('x/2026-11-20-add-login-sso.md'), ['add-login', 'add-login-sso'])
        self.assertEqual(rename.file_suggestions('notes'), ['notes'])
        self.assertEqual(rename.file_suggestions('---.md'), [])
        self.assertEqual(
            rename.description_suggestions('the login of a user fails'), ['login-user', 'login-user-fails']
        )
        self.assertEqual(rename.description_suggestions('a o de'), [])

    def test_the_store_skips_what_it_cannot_trust(self):
        self.assertIsNone(rename.clean_state([1]))
        self.assertEqual(
            rename.clean_state(
                {'applied': 'Bad Name', 'wanted': '#numbered', 'kind': 'x', 'words': 'a', 'request': 'a/b'}
            ),
            {'wanted': '#numbered'},
        )
        self.assertEqual(rename.clean_state({'kind': 'rq', 'request': 'a.md'}), {'kind': 'rq', 'request': 'a.md'})
        self.assertEqual(rename.numbered_name({'ai-workspace-01'}, ['', 'Own Title', 'ai-workspace-03']),
                         'ai-workspace-04')  # fmt: skip
        self.assertIsNone(rename.read_state(self.root, '../x'))
        rename.write_state(self.root, '../x', {'applied': 'x'})
        self.assertEqual(rename.all_states(self.root), {})
        self.assertEqual(rename.numbered_name({'ai-workspace-07', 'rq-a'}, 'ai-workspace-09'), 'ai-workspace-10')
        self.assertEqual(rename.with_suffix('a', {'a', 'a-02'}), 'a-03')
        self.assertFalse(rename.pid_alive('not a pid'))
        rename.forget_ended(self.root, None)

    def test_without_the_registry_a_recent_name_holds(self):
        os.rmdir(os.path.join(self.config, 'sessions'))
        self.known('other', applied='rq-a-b')
        self.assertEqual(rename.record(self.root, 'me', 'rq-a-b', {}), ('held', 'rq-a-b'))
        path = os.path.join(rename.store_folder(self.root), 'other.json')
        with open(path, 'w', encoding='utf-8') as handle:
            json.dump({'applied': 'rq-a-b', 'time': time.time() - rename.CLAIM_TTL_SECONDS - 1}, handle)
        self.assertEqual(rename.record(self.root, 'me', 'rq-a-b', {}), ('ok', 'rq-a-b'))

    def test_it_runs_as_a_script_with_python_isolated(self):
        """The command the skills run, from a Claude Code session (CLAUDE_CODE_SESSION_ID set), in the workspace above
        the script's scripts/."""
        os.makedirs(os.path.join(self.root, 'scripts'))
        script = os.path.join(self.root, 'scripts', 'session-rename.py')
        shutil.copy(MODULE_PATH, script)
        done = subprocess.run(
            ['python3', '-I', '-B', script, 'text', 'Ajuste do Login SSO'],
            capture_output=True,
            text=True,
            env={**os.environ, 'CLAUDE_CODE_SESSION_ID': 'abc-123'},
            check=False,
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn('wanted: rq-ajuste-do-login-sso', done.stdout)
        self.assertEqual(rename.read_state(self.root, 'abc-123')['wanted'], 'rq-ajuste-do-login-sso')
        done = subprocess.run(
            ['python3', '-I', '-B', str(MODULE_PATH), '--help'], capture_output=True, text=True, check=False
        )
        self.assertEqual(done.returncode, 0)
        self.assertIn('Exit codes', done.stdout)


if __name__ == '__main__':
    unittest.main()
