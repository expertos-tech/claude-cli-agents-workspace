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
REQUEST = '# Login\n\n**Session:** rq-login-sso | rq-sso-login\n'
INDEX_PATH = Path(__file__).resolve().parent.parent / 'index.py'
# The statuses of a request in the order the flow moves it.
FLOW = ('to-do', 'doing', 'dev', 'qa', 'main')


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

    def index(self, *argv):
        """Runs scripts/index.py on custom/ of the throwaway workspace, failing the test on an error."""
        command = ['python3', '-I', '-B', str(INDEX_PATH), '--root', os.path.join(self.root, 'custom'), *argv]
        done = subprocess.run(command, capture_output=True, text=True, check=False)
        self.assertEqual(done.returncode, 0, done.stderr)

    def indexed(self, name, text, status='to-do'):
        """Writes a request in custom/requests/to-do/, adds it to the index with the script and moves it along the
        flow to its status; returns its path from the root."""
        self.write(f'custom/requests/to-do/{name}.md', text)
        self.index('add', 'request', name, f'summary={name}', 'ready=true')
        for step in FLOW[1 : FLOW.index(status) + 1]:
            self.index('move', name, step)
        return f'custom/requests/{status}/{name}.md'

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

    def test_a_loose_request_ends_with_the_words_of_its_text(self):
        """AC-7, BR-5, BR-6 of the loose request: a life with no request file gives rq-done- and rq-closed- from the
        store; the file it became, its session line starting with the session's name, gives the same words to a merge
        in another session."""
        self.known('me', applied='rq-fix-quando', kind='rq', words='fix-quando')
        self.assertEqual(self.run_main('done')[0], 0)
        self.assertEqual(self.wanted(), 'rq-done-fix-quando')
        self.assertEqual(self.run_main('closed')[0], 0)
        self.assertEqual(self.wanted(), 'rq-closed-fix-quando')
        os.remove(os.path.join(rename.store_folder(self.root), 'me.json'))
        path = self.indexed('loose', '# Loose\n\n**Session:** rq-fix-quando | rq-fix-quando-request\n', status='dev')
        self.assertEqual(self.run_main('closed', '--request', path)[0], 0)
        self.assertEqual(self.wanted(), 'rq-closed-fix-quando')

    def test_summary_replaces_the_words_of_the_life_once(self):
        """AC-1, BR-1, BR-2 of session-name-summary-and-tag: summary gives <kind>-<words> of the rq or fix life, its
        kind and request kept, -02 when a running session holds it, once per life; its words checked first."""
        self.known('me', applied='rq-faca-agora', kind='rq', words='faca-agora', request='x.md')
        code, out, _ = self.run_main('summary', 'atualizar indice reqs')
        self.assertEqual(code, 0)
        self.assertEqual(out.split(' (')[0], 'wanted: rq-atualizar-indice-reqs')
        state = rename.read_state(self.root, 'me')
        self.assertEqual(
            (state['wanted'], state['words'], state['request'], state['kind'], state['applied'], state['summary']),
            ('rq-atualizar-indice-reqs', 'atualizar-indice-reqs', 'x.md', 'rq', 'rq-faca-agora', True),
        )
        code, _, err = self.run_main('summary', 'outro resumo')
        self.assertEqual(code, 1)
        self.assertIn('already took its summary (rq-atualizar-indice-reqs)', err, 'the summary, not the name before')
        self.assertEqual(self.wanted(), 'rq-atualizar-indice-reqs')
        self.assertEqual(self.run_main('done')[0], 0)
        self.assertEqual(self.wanted(), 'rq-done-atualizar-indice-reqs')
        self.assertEqual(self.run_main('summary', 'mais um resumo')[0], 1, 'the mark stays through done')
        self.session('other', 'rq-atualizar-indice-reqs')
        self.known('me', applied='rq-faca-agora', kind='rq', words='faca-agora', request='x.md')
        self.assertEqual(self.run_main('summary', 'atualizar', 'indice', 'reqs')[0], 0)
        state = rename.read_state(self.root, 'me')
        self.assertEqual((state['wanted'], state['words']), ('rq-atualizar-indice-reqs-02', 'atualizar-indice-reqs-02'))
        self.known('me', applied='fix-corrija-login', kind='fix', words='corrija-login')
        self.assertEqual(self.run_main('summary', 'Corrigir Login Safári')[0], 0)
        self.assertEqual(self.wanted(), 'fix-corrigir-login-safari')
        self.assertNotIn('request', rename.read_state(self.root, 'me'))
        self.known('me', applied='ai-workspace-03', kind='rq', request='y.md')
        self.assertEqual(self.run_main('summary', 'rq-login-sso')[0], 0, 'a held life; a kind in front left out')
        self.assertEqual((self.wanted(), rename.read_state(self.root, 'me')['request']), ('rq-login-sso', 'y.md'))
        self.known('me', applied='rq-faca-agora', kind='rq', words='faca-agora')
        for words in (['atualizar'], ['um dois tres quatro cinco'], ['abcdefghij klmnopqrst uvwxyzabc']):
            code, _, err = self.run_main('summary', *words)
            self.assertEqual(code, 2, words)
            self.assertIn('2 to 4 words of at most 30 characters', err)
        self.assertNotIn('wanted', rename.read_state(self.root, 'me'))
        for state in ({}, {'applied': 'ai-workspace-02'}, {'applied': 'plan-login', 'kind': 'plan', 'words': 'login'}):
            self.known('me', **state)
            code, _, err = self.run_main('summary', 'atualizar indice')
            self.assertEqual(code, 1, state)
            self.assertIn('runs no request or fix', err)
        os.remove(os.path.join(rename.store_folder(self.root), 'me.json'))
        self.assertEqual(self.run_main('summary', 'atualizar indice')[0], 1, 'a session with no state')

    def test_summary_keeps_the_verb_fix(self):
        """BR-1, BR-2 of session-name-summary-and-tag: fix is a word of the summary, in an rq and in a fix life; only
        the prefix of the life's own kind, written as one, is left out."""
        cases = (
            ('rq', 'fix login', 'rq-fix-login'),
            ('rq', 'fix login safari', 'rq-fix-login-safari'),
            ('rq', 'fix-login-safari', 'rq-fix-login-safari'),
            ('fix', 'fix login', 'fix-fix-login'),
            ('fix', 'fix-login-safari', 'fix-login-safari'),
        )
        for kind, words, name in cases:
            self.known('me', applied=f'{kind}-login-breaks', kind=kind, words='login-breaks')
            self.assertEqual(self.run_main('summary', words)[0], 0, (kind, words))
            self.assertEqual(self.wanted(), name, (kind, words))

    def test_the_tag_of_the_workspace_is_in_every_name_and_never_in_the_words(self):
        """AC-4, BR-11 of session-name-summary-and-tag: with .claude/workspace-tag, done, closed, text, summary and a
        release give the names with the tag; the store keeps the words without it."""
        self.write('.claude/workspace-tag', 'acmep\n')
        life = {'applied': 'acmep-rq-login-sso', 'kind': 'rq', 'words': 'login-sso', 'request': 'a.md'}
        self.known('me', **life)
        self.assertEqual(self.run_main('done')[0], 0)
        self.assertEqual(self.wanted(), 'acmep-rq-done-login-sso')
        self.assertEqual(rename.read_state(self.root, 'me')['words'], 'login-sso')
        self.indexed('add-login', '**Session:** rq-login-sso | rq-sso-session\n', status='dev')
        self.assertEqual(self.run_main('closed', '--request', 'add-login')[0], 0)
        self.assertEqual(self.wanted(), 'acmep-rq-closed-login-sso')
        self.known('me', applied='ai-acmep-release-billing', kind='release', words='billing')
        self.assertEqual(self.run_main('closed')[0], 0)
        self.assertEqual(self.wanted(), 'ai-acmep-closed-release-billing')
        self.known('me', applied='acmep-rq-login', kind='rq', words='login')
        self.assertEqual(self.run_main('summary', 'acmep-rq-fix-login')[0], 0)
        self.assertEqual(self.wanted(), 'acmep-rq-fix-login')
        cases = (
            ('rq', 'Ajuste do Login', 'acmep-rq-ajuste-do-login'),
            ('rq', 'acmep-rq-login-sso', 'acmep-rq-login-sso'),
            ('rq', 'acmep login', 'acmep-rq-acmep-login'),
            ('rq', 'acmep rq login', 'acmep-rq-acmep-rq-login'),
            ('rq', 'acmep fix login', 'acmep-rq-acmep-fix-login'),
            ('rq', 'nova rq login', 'acmep-rq-nova-rq-login'),
            ('rq', 'acmep-plan-editor', 'acmep-rq-acmep-plan-editor'),
            ('plan', 'acmep-fix-login', 'acmep-plan-acmep-fix-login'),
            ('plan', '2026-12-22-index-rq-login', 'acmep-plan-index-rq-login'),
            ('plan', '2026-12-22-login-sso', 'acmep-plan-login-sso'),
            ('new-rq', 'acmep-new-rq-login-sso', 'acmep-new-rq-login-sso'),
        )
        for kind, text, name in cases:
            self.known('me', applied='ai-acmep-01')
            self.assertEqual(self.run_main('text', '--kind', kind, text)[0], 0, text)
            self.assertEqual(self.wanted(), name, text)
        self.assertEqual(rename.PROFILE, rename.Profile(), 'the profile is the default again after a run')

    def test_a_word_like_a_tag_stays_in_a_text(self):
        """BR-12: with no tag, a text loses no word because it looks like the tag of another workspace; a suggestion
        of a **Session:** line, which begins with rq-, is read without one."""
        cases = (
            ('rq', 'nova rq login', 'rq-nova-rq-login'),
            ('rq', 'criar-rq-login-sso', 'rq-criar-rq-login-sso'),
            ('plan', '2026-12-22-index-rq-login', 'plan-index-rq-login'),
            ('new-rq', '2026-12-22-nova-rq-login', 'new-rq-nova-rq-login'),
        )
        for kind, text, name in cases:
            self.known('me', applied='ai-workspace-01')
            self.assertEqual(self.run_main('text', '--kind', kind, text)[0], 0, text)
            self.assertEqual(self.wanted(), name, text)
        line = '**Session:** `games-rq-login-sso` | rq-nova-rq-login\n'
        self.assertEqual(rename.line_suggestions(line), ['login-sso', 'nova-rq-login'])

    def test_the_longest_name_with_a_tag_is_recorded(self):
        """BR-11: the tag never makes a long name one the workspace cannot give."""
        self.write('.claude/workspace-tag', 'acmep\n')
        words = '-'.join(['abcdefghi'] * 6)
        self.known('me', applied=f'acmep-new-rq-{words}', kind='new-rq', words=words)
        self.session('other', f'acmep-new-rq-closed-{words}')
        self.assertEqual(self.run_main('closed', '--suffix')[0], 0)
        with rename.tagged(self.root):
            self.assertEqual(self.wanted(), f'acmep-new-rq-closed-{words}-02')

    def test_no_tag_or_an_invalid_one_gives_the_names_with_none(self):
        """AC-5, BR-12: an empty file, a tag out of BR-7 or a reserved one: the names of a workspace with no tag."""
        for text in ('', 'ab', 'toolong', '1abc', 'ACMEP', 'plan', 'ac-me'):
            self.write('.claude/workspace-tag', text + '\n')
            self.known('me', applied='rq-login-sso', kind='rq', words='login-sso')
            self.assertEqual(self.run_main('done')[0], 0, text)
            self.assertEqual(self.wanted(), 'rq-done-login-sso', text)

    def test_a_life_that_ended_before_the_tag_runs_no_more(self):
        """BR-8, BR-11: a closed name given before the workspace had its tag still ends the life, so a plan names the
        session; a running one keeps its name."""
        self.write('.claude/workspace-tag', 'acmep\n')
        self.known('me', applied='rq-closed-login-sso', kind='rq', words='login-sso')
        self.assertEqual(self.run_main('text', '--kind', 'plan', 'novo-plano')[0], 0)
        self.assertEqual(self.wanted(), 'acmep-plan-novo-plano')
        self.known('me', applied='ai-workspace-closed-release-billing', kind='release', words='billing')
        self.assertEqual(self.run_main('text', '--kind', 'plan', 'novo-plano')[0], 0)
        self.known('me', applied='acmep-rq-login-sso', kind='rq', words='login-sso')
        self.assertEqual(self.run_main('text', '--kind', 'plan', 'novo-plano')[0], 1)

    def test_the_filler_words_of_a_prompt_are_left_out(self):
        """BR-4 of session-name-summary-and-tag: the requests, the time and the verbs that only ask leave the words."""
        text = 'faça agora a atualização o indice das requests'
        self.assertEqual(rename.description_suggestions(text), ['atualizacao-indice', 'atualizacao-indice-requests'])
        self.assertEqual(rename.description_suggestions('por favor corrija o login no safari')[0], 'corrija-login')
        self.assertEqual(rename.description_suggestions('please fix the login now'), ['fix-login'])
        self.assertEqual(rename.description_suggestions('quiero hacer ahora el informe')[0], 'informe')
        self.assertEqual(rename.description_suggestions("let's fix the login"), ['fix-login'])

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
        path = self.indexed('a', REQUEST, status='dev')
        self.known('runner', applied='rq-sso-login', kind='rq', words='sso-login', request='a.md')
        self.assertEqual(self.run_main('closed', '--request', path)[0], 0)
        self.assertEqual(self.wanted(), 'rq-closed-sso-login')
        for session_id in ('runner', 'me'):
            os.remove(os.path.join(rename.store_folder(self.root), f'{session_id}.json'))
        self.assertEqual(self.run_main('closed', '--request', 'a.md')[0], 0)
        self.assertEqual(self.wanted(), 'rq-closed-login-sso')
        self.index('move', 'a', 'qa')
        self.assertEqual(self.run_main('closed', '--request', 'a')[0], 0)
        self.assertEqual(self.wanted(), 'rq-closed-login-sso')
        self.indexed('2026-11-20-add-export', '# Export\n', status='doing')
        self.assertEqual(self.run_main('closed', '--request', '2026-11-20-add-export.md')[0], 0)
        self.assertEqual(self.wanted(), 'rq-closed-add-export')
        self.assertEqual(self.run_main('closed', '--request', 'gone-away.md')[0], 0)
        self.assertEqual(self.wanted(), 'rq-closed-gone-away')
        self.assertEqual(rename.request_path(self.root, '../outside.md'), None)
        self.assertEqual(rename.request_path(self.root, 'custom/requests/qa/a.md'),
                         os.path.realpath(os.path.join(self.root, 'custom/requests/qa/a.md')))  # fmt: skip
        self.assertEqual(rename.request_path(self.root, 'a'),
                         os.path.realpath(os.path.join(self.root, 'custom/requests/qa/a.md')))  # fmt: skip

    def test_a_bare_name_is_found_only_through_the_index(self):
        """BR-9 of index-json-part-2: a bare name is the request the index gives, in to-do, doing, dev, qa or main, with
        or without .md, and the words its /request used match either form; a file the index does not hold, a broken
        index or a failed run of the script: no file, and the words come from the name alone."""
        self.write('custom/requests/doing/loose.md', REQUEST)
        self.assertIsNone(rename.request_path(self.root, 'loose.md'))
        for status in FLOW:
            path = self.indexed(f'in-{status}', REQUEST, status=status)
            for name in (f'in-{status}', f'in-{status}.md'):
                self.assertEqual(rename.request_path(self.root, name), os.path.realpath(os.path.join(self.root, path)))
        self.assertIsNone(rename.request_path(self.root, 'loose.md'))
        self.assertEqual(self.run_main('closed', '--request', 'in-doing')[0], 0)
        self.assertEqual(self.wanted(), 'rq-closed-login-sso')
        self.known('runner', applied='rq-sso-login', kind='rq', words='sso-login', request='in-qa.md')
        self.assertEqual(self.run_main('closed', '--request', 'in-qa')[0], 0)
        self.assertEqual(self.wanted(), 'rq-closed-sso-login')
        with mock.patch.object(rename.subprocess, 'run', side_effect=subprocess.TimeoutExpired('python3', 3)):
            self.assertIsNone(rename.request_path(self.root, 'in-doing'))
        self.write('custom/requests/index.json', '[]')
        self.assertIsNone(rename.request_path(self.root, 'in-doing'))
        self.assertEqual(self.run_main('closed', '--request', 'in-main')[0], 0)
        self.assertEqual(self.wanted(), 'rq-closed-in-main')

    def test_a_bare_request_name_is_looked_up_in_the_merged_places_of_a_profile(self):
        """BR-3: with a profile that has merged_places (the maintenance's, until its maintainers/ is indexed), closed
        --request <name> the index does not give finds the file in those places, in order (glob patterns allowed);
        the default profile has none: the index alone."""
        self.assertEqual(rename.PROFILE.merged_places, ())
        places = ('m/requests/r.md', 'm/requests/doing/r.md', 'm/requests/qa/billing/r.md')
        profile = rename.Profile(index_root='m', merged_places=('m/requests', 'm/requests/doing', 'm/requests/qa/*'))
        with mock.patch.object(rename, 'PROFILE', profile):
            for place in places:
                self.write(place, '# r\n')
            for place in places:
                found = rename.request_path(self.root, 'r.md')
                self.assertEqual(found, os.path.realpath(os.path.join(self.root, place)))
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
        self.indexed('a', REQUEST)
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
        self.indexed('a', REQUEST, status='qa')
        self.known('me', applied='rq-login-sso', kind='rq', words='login-sso', request='a.md')
        self.assertEqual(self.run_main('text', 'other topic')[0], 0)
        state = rename.read_state(self.root, 'me')
        self.assertEqual((state['words'], state.get('request')), ('other-topic', None))
        with mock.patch.dict(os.environ, {'CLAUDE_CODE_SESSION_ID': 'merger'}):
            self.assertEqual(self.run_main('closed', '--request', 'a.md')[0], 0)
        self.assertEqual(self.wanted('merger'), 'rq-closed-login-sso')

    def test_works_get_the_session_of_their_request(self):
        """status-panel BR-18: works gives each open work the session of its request from the store, the running one
        first (its registry name), else the one written last, and whether it runs; a request no session names gets
        neither; no registry: no running; read only, with no session id; a bad JSON is a usage error."""
        self.known('old', applied='rq-acme-sso', kind='rq', words='acme-sso', request='acme-sso.md')
        self.known('live', applied='rq-acme-sso-02', kind='rq', words='acme-sso-02', request='acme-sso.md')
        self.known('gone', applied='rq-done-billing', kind='rq', words='billing', request='billing-api.md')
        self.session('live', 'rq-acme-sso-renamed')
        works = [{'work': 'w1', 'request': 'custom/requests/doing/acme-sso.md', 'clones': ['app']},
                 {'work': 'w2', 'request': 'billing-api', 'clones': []},
                 {'work': 'w3', 'request': 'invoice-export', 'clones': []}]  # fmt: skip
        store = sorted(os.listdir(os.path.join(self.root, '.history', 'session-names')))
        with mock.patch.dict(os.environ, {'CLAUDE_CODE_SESSION_ID': ''}):
            code, out, err = self.run_main('works', json.dumps(works))
        self.assertEqual((code, err), (0, ''))
        self.assertEqual(json.loads(out), [
            {**works[0], 'session': 'rq-acme-sso-renamed', 'running': True},
            {**works[1], 'session': 'rq-done-billing', 'running': False},
            works[2],
        ])  # fmt: skip
        self.assertEqual(sorted(os.listdir(os.path.join(self.root, '.history', 'session-names'))), store)
        shutil.rmtree(os.path.join(self.config, 'sessions'))
        code, out, _err = self.run_main('works', json.dumps(works[1:2]))
        self.assertEqual(json.loads(out), [{**works[1], 'session': 'rq-done-billing'}])
        self.assertEqual(self.run_main('works', 'nope')[0], 2)
        self.assertEqual(self.run_main('works', '{}')[0], 2)

    def test_a_plan_or_a_request_written_names_the_session(self):
        """AC-1, BR-1, BR-2 of session-names-plans: text --kind plan and --kind new-rq record plan-<words> and
        new-rq-<words> from the slug of the file saved, a date in front left out; from a plan of the same session the
        name moves to new-rq-; a session that writes has no done name (exit 1, nothing recorded)."""
        code, out, _ = self.run_main('text', '--kind', 'plan', 'login-sso')
        self.assertEqual((code, self.wanted()), (0, 'plan-login-sso'))
        self.assertIn('wanted: plan-login-sso', out)
        state = rename.read_state(self.root, 'me')
        self.assertEqual((state['kind'], state['words'], state.get('request')), ('plan', 'login-sso', None))
        code, _, err = self.run_main('done')
        self.assertEqual((code, self.wanted()), (1, 'plan-login-sso'))
        self.assertIn('no done name', err)
        self.assertEqual(self.run_main('text', '--kind', 'new-rq', '2026-12-09-login-sso')[0], 0)
        self.assertEqual(self.wanted(), 'new-rq-login-sso')
        self.assertEqual(rename.read_state(self.root, 'me')['kind'], 'new-rq')
        code, _, err = self.run_main('done')
        self.assertEqual((code, self.wanted()), (1, 'new-rq-login-sso'))
        self.assertIn('no done name', err)
        self.assertEqual(self.run_main('text', '--kind', 'plan', 'plan-export-csv')[0], 0)
        self.assertEqual(self.wanted(), 'plan-export-csv')
        self.assertEqual(self.run_main('text', '--kind', 'new-rq', 'new-rq-export-csv')[0], 0)
        self.assertEqual(self.wanted(), 'new-rq-export-csv')
        self.assertEqual(self.run_main('text', '--kind', 'plan', '2026-12-09')[0], 2)
        self.assertEqual(self.run_main('text', '--kind', 'rq', '2026-12-09-x')[0], 0)
        self.assertEqual(self.wanted(), 'rq-2026-12-09-x')

    def test_a_session_that_runs_a_request_keeps_its_name_at_a_side_plan(self):
        """BR-1, BR-2 of session-names-plans: a session that runs a request, a fix or a release (rq-, fix-, the release
        name) and writes a side plan or request keeps its name, so its done and closed still follow its life: text
        --kind plan|new-rq exits 1 and records nothing; a held rq life with no words yet is no running request."""
        lives = (('rq', 'rq-login-sso'), ('fix', 'fix-login-fails'), ('release', 'ai-workspace-release-a'))
        for kind, applied in lives:
            self.known('me', applied=applied, kind=kind, words='login-sso', request='a.md')
            for writing in ('plan', 'new-rq'):
                code, _, err = self.run_main('text', '--kind', writing, 'export-csv')
                self.assertEqual((code, self.wanted()), (1, None), (kind, writing))
                self.assertIn('keeps its name', err)
        self.assertEqual(self.run_main('done')[0], 0)
        self.assertEqual(self.wanted(), 'ai-workspace-closed-release-login-sso')
        self.known('me', applied='ai-workspace-01', kind='rq', request='a.md')
        self.assertEqual(self.run_main('text', '--kind', 'plan', 'export-csv')[0], 0)
        self.assertEqual(self.wanted(), 'plan-export-csv')
        # A life that ended (its closed name applied or wanted) runs no more: a plan written after it names the session.
        for kind, closed in (('rq', 'rq-closed-login-sso'), ('release', 'ai-workspace-closed-release-login-sso')):
            for field in ('applied', 'wanted'):
                self.known('me', **{field: closed}, kind=kind, words='login-sso', request='a.md')
                self.assertEqual(self.run_main('text', '--kind', 'new-rq', 'export-csv')[0], 0, (kind, field))
                self.assertEqual(self.wanted(), 'new-rq-export-csv')

    def test_the_merge_of_a_plan_or_a_request_closes_its_name(self):
        """AC-2, BR-4 of session-names-plans: closed of a plan- or new-rq- session records plan-closed-<words> or
        new-rq-closed-<words>; held by another running session: exit 3 and nothing recorded; --suffix: -02."""
        for kind in ('plan', 'new-rq'):
            self.known('me', applied=f'{kind}-login-sso', kind=kind, words='login-sso')
            self.assertEqual(self.run_main('closed')[0], 0)
            self.assertEqual(self.wanted(), f'{kind}-closed-login-sso')
            self.known('me', applied=f'{kind}-login-sso', kind=kind, words='login-sso')
            self.session(f'other-{kind}', f'{kind}-closed-login-sso')
            code, out, _ = self.run_main('closed')
            self.assertEqual((code, self.wanted()), (rename.EXIT_HELD, None))
            self.assertIn(f'held: {kind}-closed-login-sso', out)
            self.assertEqual(self.run_main('closed', '--suffix')[0], 0)
            self.assertEqual(self.wanted(), f'{kind}-closed-login-sso-02')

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
        self.assertEqual(rename.numbered_name({'ai-workspace-08'}, (), set()), 'ai-workspace-01')
        self.assertEqual(rename.numbered_name({'ai-workspace-02', 'ai-workspace-03'}, (), {'ai-workspace-01'}),
                         'ai-workspace-04')  # fmt: skip
        self.assertFalse(rename.pid_alive('not a pid'))
        rename.forget_ended(self.root, None)

    def test_a_plan_or_new_rq_store_file_is_read_back(self):
        """AC-3 of session-names-plans: a store file with the kind plan or new-rq keeps its kind and its words."""
        for kind in ('plan', 'new-rq'):
            kept = {'applied': f'{kind}-a-b', 'kind': kind, 'words': 'a-b'}
            self.assertEqual(rename.clean_state(kept), kept)
            self.known('me', **kept)
            self.assertEqual({k: v for k, v in rename.read_state(self.root, 'me').items() if k != 'time'}, kept)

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
