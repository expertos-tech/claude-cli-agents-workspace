"""Unit tests of scripts/session-title.py (the UserPromptSubmit and SessionStart hook that names a session, records
the /merge orders and warns about projects) and of the names it shares with scripts/session-rename.py."""

import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

MODULE_PATH = Path(__file__).resolve().parent.parent / 'session-title.py'
SPEC = importlib.util.spec_from_file_location('session_title', MODULE_PATH)
title = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(title)


RENAME_PATH = Path(__file__).resolve().parent.parent / 'session-rename.py'
RENAME_SPEC = importlib.util.spec_from_file_location('session_rename_for_title', RENAME_PATH)
rename = importlib.util.module_from_spec(RENAME_SPEC)
RENAME_SPEC.loader.exec_module(rename)
REQUEST = '# Login\n\n**Session:** rq-login-sso | rq-sso-login\n\ntext\n'
INDEX_PATH = Path(__file__).resolve().parent.parent / 'index.py'
# The real subprocess.run, for the index of a test that fakes it (ProjectWarningTests).
REAL_RUN = subprocess.run
# The statuses of a request in the order the flow moves it.
FLOW = ('to-do', 'doing', 'dev', 'qa', 'main')


def index(root, *argv):
    """Runs scripts/index.py on custom/ of a throwaway workspace; returns its output, failing the test on an error."""
    command = ['python3', '-I', '-B', str(INDEX_PATH), '--root', os.path.join(root, 'custom'), *argv]
    done = REAL_RUN(command, capture_output=True, text=True, check=False)
    if done.returncode != 0:
        raise AssertionError(f'index.py {" ".join(argv)}: {done.stderr}')
    return done.stdout


def indexed(root, name, text, status='to-do', **fields):
    """Writes a request in custom/requests/to-do/, adds it to the index with the script (ready, with its fields) and
    moves it along the flow to its status; returns its path from the root."""
    path = os.path.join(root, 'custom', 'requests', 'to-do', f'{name}.md')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as handle:
        handle.write(text)
    pairs = [f'{key}={value}' for key, value in fields.items()]
    index(root, 'add', 'request', name, f'summary={name}', 'ready=true', *pairs)
    for step in FLOW[1 : FLOW.index(status) + 1]:
        index(root, 'move', name, step)
    return f'custom/requests/{status}/{name}.md'


class SessionTitleTests(unittest.TestCase):
    """The names of a session: numbered at the start, after the life of a request, the rename applied at the next
    firing (BR-1 to BR-9 of the request session-names, as far as a script proves them)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        os.makedirs(os.path.join(self.root, 'custom', 'requests'))
        os.makedirs(os.path.join(self.root, 'tmp'))
        self.config = os.path.join(self.root, 'claude-config')
        os.makedirs(os.path.join(self.config, 'sessions'))
        self.env = mock.patch.dict(os.environ, {'CLAUDE_CONFIG_DIR': self.config})
        self.env.start()
        finished = subprocess.Popen(['true'])
        finished.wait()
        self.dead_pid = finished.pid
        self.pids = {}

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def session(self, session_id, name, pid=None, cwd=None):
        """Registers a running session in the fake Claude Code registry as Claude Code keeps it: one file per process,
        <pid>.json; a session id already registered keeps its process, a new one gets a live process of its own."""
        pid = pid or self.pids.get(session_id) or self.live_pid()
        self.pids[session_id] = pid
        info = {'pid': pid, 'sessionId': session_id, 'cwd': cwd or self.root, 'name': name}
        with open(os.path.join(self.config, 'sessions', f'{pid}.json'), 'w', encoding='utf-8') as handle:
            json.dump(info, handle)

    def live_pid(self):
        """Starts a process that lives until the test ends and returns its pid: the Claude Code of one session."""
        process = subprocess.Popen(['sleep', '300'])
        self.addCleanup(process.wait)
        self.addCleanup(process.kill)
        return process.pid

    def clear(self, old_id, new_id):
        """/clear as Claude Code does it: the process keeps its registry file, whose sessionId is rewritten in place to
        the new id; the name stays until a hook renames the session."""
        pid = self.pids.pop(old_id)
        path = os.path.join(self.config, 'sessions', f'{pid}.json')
        with open(path, encoding='utf-8') as handle:
            info = json.load(handle)
        info['sessionId'] = new_id
        with open(path, 'w', encoding='utf-8') as handle:
            json.dump(info, handle)
        self.pids[new_id] = pid

    def age(self, session_id, seconds):
        """Makes the state of a session in the store that many seconds older."""
        path = os.path.join(rename.store_folder(self.root), f'{session_id}.json')
        with open(path, encoding='utf-8') as handle:
            data = json.load(handle)
        data['time'] -= seconds
        with open(path, 'w', encoding='utf-8') as handle:
            json.dump(data, handle)

    def write(self, relative, text):
        """Writes a file under the workspace root."""
        path = os.path.join(self.root, relative)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(text)

    def fire(self, session_id=None, prompt=None, source=None, session_title=None):
        """Runs the naming of the hook for one input: a SessionStart when source is given, else a UserPromptSubmit."""
        data = {'hook_event_name': 'SessionStart', 'source': source} if source else {'prompt': prompt or ''}
        if session_id is not None:
            data['session_id'] = session_id
        if session_title is not None:
            data['session_title'] = session_title
        return title.title_for(data, self.root)

    def name(self, *args, **kwargs):
        """Returns the title a firing sets, or None."""
        output = self.fire(*args, **kwargs)
        return output['hookSpecificOutput'].get('sessionTitle') if output else None

    def state(self, session_id):
        """Returns the state the store keeps for a session."""
        return rename.read_state(self.root, session_id)

    def known(self, session_id, applied):
        """Gives a session a state, as if the hook had named it."""
        with rename.locked(self.root):
            rename.write_state(self.root, session_id, {'applied': applied})

    def want(self, session_id, name, life=None, suffix=False):
        """Records a wanted name as scripts/session-rename.py does."""
        return rename.record(self.root, session_id, name, life or {}, suffix)

    def test_a_new_session_is_numbered_at_once_with_a_number_no_running_session_holds(self):
        """AC-1, BR-1, BR-5: startup and fork give ai-workspace-NN, one more than the highest numbered one running."""
        output = self.fire('s1', source='startup')['hookSpecificOutput']
        self.assertEqual(output['hookEventName'], 'SessionStart')
        self.assertEqual(output['sessionTitle'], 'ai-workspace-01')
        self.assertIn('this session is now named ai-workspace-01', output['additionalContext'])
        self.session('s1', 'ai-workspace-01')
        self.session('s2', 'ai-workspace-07')
        self.session('dead', 'ai-workspace-20', pid=self.dead_pid)
        self.session('s4', 'ai-workspace-release-acme')
        self.assertEqual(self.name('s3', source='startup'), 'ai-workspace-08')
        self.session('s3', 'ai-workspace-08')
        self.assertEqual(self.name('s5', source='fork', session_title='ai-workspace-08'), 'ai-workspace-09')

    def test_a_session_opened_in_another_folder_holds_its_name_too(self):
        """BR-6 of session-names-maintenance: a name given is never the name of another running session of the
        machine, whatever folder it was opened in (another installed workspace, the maintenance's root or a clone)."""
        self.session('s1', 'ai-workspace-01')
        self.session('elsewhere', 'ai-workspace-30', cwd='/other/folder')
        self.session('clone', 'rq-login-sso', cwd='/other/.work/clones/2026-12-06-x/claude-cli-agents-workspace')
        self.assertEqual(self.name('s2', source='startup'), 'ai-workspace-31')
        indexed(self.root, 'a', REQUEST)
        self.assertEqual(self.name('s2', '/request a.md'), 'rq-sso-login')

    def test_another_profile_gives_its_own_names_commands_folders_and_store(self):
        """BR-1 of session-names-maintenance: one implementation; a profile changes only the names, the commands, the
        request folders and the store (the defaults stay those of an installed workspace)."""
        store = os.path.join(self.root, 'main', '.history', 'session-names')
        profile = rename.Profile(
            numbered='caw',
            release='caw-release',
            closed_release='caw-closed-release',
            commands=(('request', 'caw-request'), ('promote', 'caw-promote'), ('bugfix', 'caw-bugfix')),
            index_root='maintainers',
            request_places=('maintainers/requests', 'maintainers/requests/doing', '.work/requests', '.work/notes'),
            merged_places=('maintainers/requests', 'maintainers/requests/doing', 'maintainers/requests/qa'),
            rename='python3 -I -B tests/caw-session-name.py',
            store=store,
        )
        self.assertEqual(rename.Profile().numbered, 'ai-workspace')
        with mock.patch.object(title.names(), 'PROFILE', profile), mock.patch.object(rename, 'PROFILE', profile):
            self.session('w1', 'ai-workspace-05')
            self.assertEqual(self.name('s1', source='startup'), 'caw-01')
            self.assertTrue(os.path.isfile(os.path.join(store, 's1.json')))
            self.assertFalse(os.path.exists(os.path.join(self.root, '.history', 'session-names', 's1.json')))
            self.write('maintainers/requests/doing/a.md', REQUEST)
            self.assertIsNone(self.name('s1', '/request a.md'))
            self.assertEqual(self.name('s1', '/caw-request a.md'), 'rq-login-sso')
            self.write('.work/requests/b.md', '**Session:** rq-loose-one | rq-loose-two\n')
            self.assertEqual(self.name('s2', '/caw-request b.md'), 'rq-loose-one')
            self.assertEqual(self.name('s3', '/caw-promote qa'), 'caw-release-qa')
            self.assertEqual(self.rename_as('s3', 'closed'), 0)
            self.assertEqual(self.state('s3')['wanted'], 'caw-closed-release-qa')
            self.assertEqual(self.name('s4', '/caw-bugfix main The login fails on Safari'), 'fix-login-fails')
            self.assertIsNone(self.name('s4', '/promote qa', session_title='fix-login-fails'))
            self.session('x1', 'rq-loose-one')
            self.session('x2', 'rq-loose-two')
            output = self.fire('s6', '/caw-request b.md')['hookSpecificOutput']
            self.assertIn("`python3 -I -B tests/caw-session-name.py text --kind rq '<the answer>'`",
                          output['additionalContext'])  # fmt: skip
            self.write('maintainers/requests/qa/c.md', '**Session:** rq-merged-one | rq-merged-two\n')
            self.assertEqual(self.rename_as('s6', 'closed', '--request', 'c.md'), 0)
            self.assertEqual(self.state('s6')['wanted'], 'rq-closed-merged-one')

    def test_the_number_has_three_digits_after_99(self):
        self.session('s1', 'ai-workspace-99')
        self.assertEqual(self.name('s2', source='startup'), 'ai-workspace-100')

    def test_a_startup_that_already_has_its_number_keeps_it(self):
        self.known('s1', 'ai-workspace-04')
        self.assertEqual(self.name('s1', source='startup'), 'ai-workspace-04')
        self.session('s2', 'ai-workspace-04')
        self.assertEqual(self.name('s1', source='startup'), 'ai-workspace-05')

    def test_after_clear_the_first_prompt_gives_a_new_number(self):
        """AC-2, BR-1: clear cannot set a title, so it records the number as wanted; the first prompt applies it, and
        the name of the session before is never kept, a new session id or the same."""
        self.known('s1', 'rq-done-login-sso')
        self.session('s1', 'rq-done-login-sso')
        self.clear('s1', 's1-new')
        self.assertIsNone(self.fire('s1-new', source='clear', session_title='rq-done-login-sso'))
        self.assertEqual(self.state('s1-new')['wanted'], rename.NUMBERED_WANTED)
        self.assertEqual(self.name('s1-new', 'go on', session_title='rq-done-login-sso'), 'ai-workspace-01')
        self.assertIsNone(self.name('s1-new', 'and more', session_title='ai-workspace-01'))
        self.known('s2', 'ai-workspace-03')
        self.assertIsNone(self.fire('s2', source='clear', session_title='ai-workspace-03'))
        self.assertEqual(self.state('s2')['applied'], 'ai-workspace-03')
        self.assertEqual(self.name('s2', 'next task', session_title='ai-workspace-03'), 'ai-workspace-04')

    def test_after_clear_alone_the_first_prompt_never_gives_back_the_number_before(self):
        """AC-2, BR-1: the registry file of the process now names the new id and the state of the old id is older than
        the grace window, so only the name before (the title at the clear) keeps the number from coming back."""
        self.assertEqual(self.name('s1', source='startup'), 'ai-workspace-01')
        self.session('s1', 'ai-workspace-01')
        self.clear('s1', 's1-new')
        self.assertIsNone(self.fire('s1-new', source='clear', session_title='ai-workspace-01'))
        self.age('s1', 600)
        self.assertEqual(self.name('s1-new', 'go on', session_title='ai-workspace-01'), 'ai-workspace-02')

    def cleared_third_of_three(self, title_at_clear):
        """Others hold 01 and 02, this session 03; it runs /clear (the title at the clear given or not) and its old
        state ages 10 minutes. Returns the name its first prompt gives."""
        self.session('a', 'ai-workspace-01')
        self.session('b', 'ai-workspace-02')
        self.assertEqual(self.name('c', source='startup'), 'ai-workspace-03')
        self.session('c', 'ai-workspace-03')
        self.clear('c', 'c-new')
        self.assertIsNone(self.fire('c-new', source='clear', session_title=title_at_clear))
        self.age('c', 600)
        return self.name('c-new', 'next task', session_title=title_at_clear)

    def test_after_clear_the_highest_number_is_not_given_back(self):
        """AC-2, BR-1: the name before comes as the title at the clear: the number after it."""
        self.assertEqual(self.cleared_third_of_three('ai-workspace-03'), 'ai-workspace-04')

    def test_after_clear_the_registry_name_is_not_given_back(self):
        """AC-2, BR-1: no title at the clear: the name the registry still shows for the process is the name before."""
        self.assertEqual(self.cleared_third_of_three(None), 'ai-workspace-04')

    def test_a_session_id_with_no_state_is_numbered_at_its_first_prompt(self):
        self.assertEqual(self.name('s1', 'hello'), 'ai-workspace-01')
        self.assertIsNone(self.name('s1', 'hello again'))
        self.assertIsNone(self.name(None, 'no session id'))

    def test_resume_and_compact_keep_the_name(self):
        """BR-1: resume and compact keep the name; a resumed session the hook never saw keeps its own too."""
        self.known('s1', 'rq-login-sso')
        self.assertIsNone(self.fire('s1', source='resume', session_title='rq-login-sso'))
        self.assertIsNone(self.fire('s1', source='compact', session_title='rq-login-sso'))
        self.assertIsNone(self.name('s1', 'go on', session_title='rq-login-sso'))
        self.assertIsNone(self.fire('old', source='resume', session_title='my own title'))
        self.assertIsNone(self.name('old', 'go on', session_title='my own title'))
        self.assertIsNone(self.fire('old2', source='resume', session_title='old-name'))
        self.assertEqual(self.state('old2')['applied'], 'old-name')
        self.assertIsNone(self.fire(None, source='resume'))
        self.assertIsNone(self.fire('s9', source='other'))

    def test_a_resumed_session_whose_name_another_running_session_holds_is_numbered(self):
        """BR-5: a fork resumed under a new id keeps the title of its parent, which still runs."""
        self.session('parent', 'rq-login-sso')
        self.assertEqual(self.name('child', source='resume', session_title='rq-login-sso'), 'ai-workspace-01')

    def test_a_compact_keeps_a_wanted_name_for_the_next_prompt_and_a_resume_applies_it(self):
        self.known('s1', 'rq-login-sso')
        self.want('s1', 'rq-done-login-sso')
        self.assertIsNone(self.fire('s1', source='compact'))
        self.assertEqual(self.name('s1', source='resume', session_title='rq-login-sso'), 'rq-done-login-sso')
        self.assertIsNone(self.state('s1').get('wanted'))

    def test_request_names_the_session_with_the_first_free_suggestion(self):
        """AC-3, BR-2: the first suggestion of the session line, the second when a running session holds the first;
        both held: no rename, and the model is told to ask for a new name."""
        indexed(self.root, 'a', REQUEST)
        output = self.fire('s1', '/request a.md')['hookSpecificOutput']
        self.assertEqual(output['sessionTitle'], 'rq-login-sso')
        self.assertIn('this session is now named rq-login-sso', output['additionalContext'])
        self.assertEqual(self.state('s1'), {**self.state('s1'), 'kind': 'rq', 'words': 'login-sso', 'request': 'a.md'})
        self.session('s1', 'rq-login-sso')
        self.assertEqual(self.name('s2', '/request a.md'), 'rq-sso-login')
        self.session('s2', 'rq-sso-login')
        self.known('s3', 'ai-workspace-05')
        output = self.fire('s3', '/request a.md', session_title='ai-workspace-05')['hookSpecificOutput']
        self.assertNotIn('sessionTitle', output)
        self.assertIn('other running sessions already hold rq-login-sso and rq-sso-login', output['additionalContext'])
        self.assertIn('keeps its name ai-workspace-05', output['additionalContext'])
        self.assertIn('session-rename.py text --kind rq', output['additionalContext'])
        self.assertIn(
            'launch the rename trigger, a background subagent (model haiku, effort low, the prompt',
            output['additionalContext'],
        )
        self.assertIn('`Rename trigger, just say Ok`', output['additionalContext'])
        self.assertIn('when it ends, in a few seconds', output['additionalContext'])
        self.assertNotIn('next prompt', output['additionalContext'])
        self.assertNotIn('next message', output['additionalContext'])
        self.assertEqual(self.state('s3')['applied'], 'ai-workspace-05')

    def rename_as(self, session_id, *argv):
        """Runs scripts/session-rename.py as the session that id names does; returns its exit code."""
        with (
            mock.patch.dict(os.environ, {'CLAUDE_CODE_SESSION_ID': session_id}),
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            return rename.main(list(argv), root=self.root)

    def test_a_name_given_when_both_suggestions_are_held_follows_the_request_to_its_merge(self):
        """AC-3, AC-5, BR-2, BR-3: both suggestions held, the person names the session (text); its done and a closed
        --request from any session take the words of that name, never the request's session line."""
        indexed(self.root, 'a', REQUEST)
        self.session('x', 'rq-login-sso')
        self.session('y', 'rq-sso-login')
        self.assertEqual(self.name('s3', source='startup'), 'ai-workspace-01')
        self.session('s3', 'ai-workspace-01')
        output = self.fire('s3', '/request a.md', session_title='ai-workspace-01')['hookSpecificOutput']
        self.assertNotIn('sessionTitle', output)
        self.assertEqual(self.state('s3')['applied'], 'ai-workspace-01')
        self.assertEqual(self.rename_as('s3', 'text', 'login v2'), 0)
        self.assertEqual(self.name('s3', 'login v2', session_title='ai-workspace-01'), 'rq-login-v2')
        self.session('s3', 'rq-login-v2')
        self.assertEqual(self.rename_as('s3', 'done'), 0)
        self.assertEqual(self.name('s3', 'thanks', session_title='rq-login-v2'), 'rq-done-login-v2')
        self.session('s3', 'rq-done-login-v2')
        self.assertEqual(rename.request_life(self.root, 'custom/requests/to-do/a.md'), ('rq', 'login-v2'))
        self.assertEqual(self.rename_as('merger', 'closed', '--request', 'a.md'), 0)
        self.assertEqual(self.state('merger')['wanted'], 'rq-closed-login-v2')

    def test_request_in_the_expanded_form_names_the_session(self):
        """W-4: /request as Claude Code may pass it (<command-name>/request</command-name> first, the file in
        <command-args>) names the session as the typed form does."""
        indexed(self.root, 'a', REQUEST)
        self.write('.work/request.md', '# Scratch\n')
        expanded = '<command-message>request</command-message>\n<command-name>/request</command-name>\n'
        self.assertEqual(self.name('s1', expanded + '<command-args>a.md</command-args>'), 'rq-login-sso')
        self.assertEqual(self.state('s1')['request'], 'a.md')
        self.session('s1', 'rq-login-sso')
        self.assertEqual(self.name('s2', '/request a.md'), 'rq-sso-login')
        self.assertEqual(self.name('s3', expanded + '<command-args></command-args>'), 'rq-request')
        self.known('me', 'ai-workspace-02')
        for prompt in (
            expanded + '<command-args>a.md and more</command-args>',
            'see <command-name>/request</command-name><command-args>a.md</command-args>',
            '<command-name>/requestx</command-name><command-args>a.md</command-args>',
        ):
            self.assertIsNone(self.name('me', prompt), prompt)

    def test_slash_command_reads_the_typed_and_the_expanded_form(self):
        """W-4: one parser for every slash command the hook recognises."""
        self.assertEqual(title.slash_command('/request a.md', 'request'), ' a.md')
        self.assertEqual(title.slash_command('  /merge', 'merge'), '')
        self.assertEqual(title.slash_command('<command-name>/merge</command-name>', 'merge'), '')
        self.assertEqual(
            title.slash_command('<command-name>/request</command-name><command-args> b.md </command-args>', 'request'),
            ' b.md ',
        )
        for prompt in ('/requestx a.md', '/merge-x', 'run /merge', None, '<command-name>/merge</command-name>'):
            self.assertIsNone(title.slash_command(prompt, 'request'), prompt)
        self.assertIsNone(title.slash_command('/mergex', 'merge'))

    def test_a_session_that_already_has_a_suggestion_keeps_it(self):
        indexed(self.root, 'a', REQUEST)
        self.known('s1', 'rq-sso-login')
        self.assertIsNone(self.name('s1', '/request a.md', session_title='rq-sso-login'))
        self.assertIsNone(self.name('s1', '/request a.md'))
        self.assertEqual(self.state('s1')['words'], 'sso-login')
        self.session('s2', 'rq-sso-login')
        self.assertEqual(self.name('s1', '/request a.md', session_title='rq-sso-login'), 'rq-login-sso')

    def test_a_request_without_the_session_line_takes_its_words_from_its_file_name(self):
        """BR-8: the first two words of the file name, then the first three, the date left out."""
        indexed(self.root, '2026-11-20-add-login-sso', '# Add login\n')
        indexed(self.root, 'fix', '# Fix\n', status='doing')
        self.write('.work/request.md', '# Scratch\n')
        self.assertEqual(self.name('s1', '/request 2026-11-20-add-login-sso.md'), 'rq-add-login')
        self.session('s1', 'rq-add-login')
        self.assertEqual(self.name('s2', '/request 2026-11-20-add-login-sso.md'), 'rq-add-login-sso')
        self.assertEqual(self.name('s3', '/request fix.md'), 'rq-fix')
        self.assertEqual(self.name('s4', '/request'), 'rq-request')

    def test_where_the_request_file_is_read_from(self):
        """BR-9 of index-json-part-2: a bare name, with or without .md, is the file the index gives, in any status of
        the flow; a path from the root and .work/request.md as before; a file the index does not hold is never found by
        trying folders."""
        self.write('custom/requests/r.md', '**Session:** rq-loose-one | rq-loose-two\n')
        self.write('custom/requests/loose.md', '**Session:** rq-loose-one | rq-loose-two\n')
        self.write('custom/requests/doing/loose.md', '**Session:** rq-loose-one | rq-loose-two\n')
        self.known('me', 'ai-workspace-02')
        self.assertIsNone(self.name('me', '/request r.md'), 'no index: no request')
        self.assertIsNone(self.name('me', '/request loose.md'), 'no index: no request')
        indexed(self.root, 'r', '**Session:** rq-pending-one | rq-pending-two\n')
        self.assertEqual(self.name(None, '/request r.md'), 'rq-pending-one')
        self.assertEqual(self.name(None, '/request r'), 'rq-pending-one')
        index(self.root, 'move', 'r', 'doing')
        self.assertEqual(self.name(None, '/request r.md'), 'rq-pending-one')
        for status in ('dev', 'qa', 'main'):
            indexed(self.root, f'in-{status}', f'**Session:** rq-in-{status} | rq-two\n', status=status)
            self.assertEqual(self.name(None, f'/request in-{status}'), f'rq-in-{status}')
        self.write('docs/req.md', '**Session:** `rq-by-path` | `rq-path-two`\n')
        self.assertEqual(self.name(None, '/request docs/req.md'), 'rq-by-path')
        self.assertEqual(self.name(None, '/request custom/requests/qa/in-qa.md'), 'rq-in-qa')
        self.write('.work/request.md', '**Session:** rq-scratch | rq-scratch-two\n')
        self.assertEqual(self.name(None, '/request'), 'rq-scratch')
        for prompt in ('/request missing.md', '/request ../outside.md', '/request /etc/passwd', '/request --status',
                       '/request loose.md'):  # fmt: skip
            self.assertIsNone(self.name('me', prompt), prompt)

    def test_a_request_the_index_does_not_give_names_nothing_and_never_fails(self):
        """BR-9 of index-json-part-2: a plan of that name, a dropped request, a broken index, a script that fails or
        passes its deadline: no request, no error, the prompt goes on; a name that is no index name never runs it."""
        self.known('me', 'ai-workspace-02')
        os.makedirs(os.path.join(self.root, 'custom', 'plans', 'planning'))
        self.write('custom/plans/planning/p.md', '**Session:** rq-plan-one | rq-plan-two\n')
        index(self.root, 'add', 'plan', 'p', 'summary=p')
        indexed(self.root, 'gone', '**Session:** rq-gone-one | rq-gone-two\n')
        index(self.root, 'drop', 'gone')
        indexed(self.root, 'a', REQUEST)
        for prompt in ('/request p.md', '/request gone.md'):
            self.assertIsNone(self.name('me', prompt), prompt)
        with mock.patch.object(rename.subprocess, 'run', side_effect=subprocess.TimeoutExpired('python3', 3)):
            self.assertIsNone(self.name('me', '/request a.md'))
        with mock.patch.object(rename.subprocess, 'run', side_effect=OSError('no python')):
            self.assertIsNone(self.name('me', '/request a.md'))
        with mock.patch.object(rename.subprocess, 'run') as run:
            run.return_value = subprocess.CompletedProcess([], 0, '{"item": {"status": "to-do", "path": "../x"}}', '')
            self.assertIsNone(self.name('me', '/request a.md'))
            run.return_value = subprocess.CompletedProcess([], 0, 'not json', '')
            self.assertIsNone(self.name('me', '/request a.md'))
            run.reset_mock()
            for prompt in ('/request -x', '/request .hidden', '/request --root=/etc'):
                self.assertIsNone(self.name('me', prompt), prompt)
            run.assert_not_called()
        self.write('custom/requests/index.json', '{broken')
        self.assertIsNone(self.name('me', '/request a.md'))
        output = title.hook_output({'prompt': '/request a.md', 'session_id': 'me'}, self.root)
        self.assertIsNone(output)

    def test_a_running_request_is_found_through_the_index_script(self):
        """AC-7 of index-json-part-2: given a request in doing, the hook, run as Claude Code runs it, names the session
        after it through scripts/index.py (show request:<name>), and the rename of its merge finds it the same way."""
        indexed(self.root, '2026-12-01-billing-export', '# Export\n\n**Session:** rq-billing-export | rq-export\n',
                status='doing', focus='billing-api')  # fmt: skip
        calls = []

        def spy(argv, **kwargs):
            """Records each command and runs it."""
            calls.append(argv)
            return REAL_RUN(argv, **kwargs)

        with mock.patch.object(rename.subprocess, 'run', side_effect=spy):
            self.assertEqual(self.name('s1', '/request 2026-12-01-billing-export'), 'rq-billing-export')
        shows = [argv for argv in calls if str(INDEX_PATH) in argv]
        self.assertEqual(shows[0][-3:], ['show', 'request:2026-12-01-billing-export', '--json'])
        self.assertEqual(shows[0][1:3], ['-I', '-B'])
        self.assertEqual(self.state('s1')['request'], '2026-12-01-billing-export.md')
        prompt = json.dumps({'prompt': '/request 2026-12-01-billing-export.md', 'session_id': 's2'})
        done = subprocess.run(
            ['python3', '-I', '-B', str(MODULE_PATH), self.root],
            input=prompt,
            capture_output=True,
            text=True,
            env={**os.environ, 'CLAUDE_CONFIG_DIR': self.config},
            check=False,
        )
        # s1 holds the first suggestion: the hook, as a process of its own, gives the second.
        self.assertEqual(json.loads(done.stdout)['hookSpecificOutput']['sessionTitle'], 'rq-export')
        self.assertEqual(self.rename_as('merger', 'closed', '--request', '2026-12-01-billing-export'), 0)
        # The words the newest /request of it used (s2's).
        self.assertEqual(self.state('merger')['wanted'], 'rq-closed-export')

    def test_other_prompts_are_left_alone(self):
        indexed(self.root, 'a', REQUEST)
        self.known('me', 'ai-workspace-02')
        for prompt in (
            '',
            'fix the readme',
            '/requestx a.md',
            '/new-request ideas',
            '/draft-prompt ideas',
            '/draft-prompt screen ideas',
            '/prompt a.md',
            '/merge',
            '/merge 2026-11-18-fix/app',
            '/merge --main',
            '/merge --main ../x',
            '/merge --main billing-api',
            '/merge --hotfix acme The login fails on Safari',
            'please run /merge --main acme',
        ):
            self.assertIsNone(self.name('me', prompt), prompt)
            self.assertIsNone(self.name(None, prompt), prompt)
        self.assertIsNone(title.title_for({}, self.root))
        self.assertIsNone(title.title_for({'hook_event_name': 'Stop', 'session_id': 'x'}, self.root))
        self.assertIsNone(title.title_for({'prompt': ['/request a.md'], 'session_title': 7}, self.root))

    def promote_of_a_project(self):
        """Registers a /promote <project> that names a release after the project typed first (LIFE_COMMANDS)."""

        def promote(args, _root, store):
            """The release life of the project typed."""
            words = args.split()
            return title.release_life(store, words[0] if words else '')

        return mock.patch.dict(title.LIFE_COMMANDS, {'promote': promote})

    def test_merge_names_nothing_and_promote_names_a_release(self):
        """BR-10 of git-flow: /merge takes no parameter and keeps the name; /promote <qa|main> [<project>...] names a
        release session after the first project typed, else the environment; /promote alone names nothing."""
        self.assertEqual(set(title.LIFE_COMMANDS), {'promote', 'bugfix'})
        self.known('me', 'ai-workspace-02')
        for prompt in ('/merge --main billing-api', '/merge --hotfix acme the login fails', '/promote'):
            self.assertIsNone(self.name('me', prompt), prompt)
        self.assertEqual(self.state('me')['applied'], 'ai-workspace-02')
        expanded = '<command-name>/promote</command-name>\n<command-args>qa acme/Shop-Web/ globex</command-args>'
        self.assertEqual(self.name('s1', expanded), 'ai-workspace-release-shop-web')
        self.assertEqual(self.name('s2', '/promote qa'), 'ai-workspace-release-qa')
        self.assertEqual(self.state('s2')['kind'], 'release')

    def test_the_release_names_the_session_after_its_project(self):
        """AC-6, BR-4 of session-names, through a registered command, typed or expanded; its end through the rename."""
        expanded = '<command-name>/promote</command-name>\n<command-args>acme/Shop-Web/</command-args>'
        with self.promote_of_a_project():
            self.assertEqual(self.name('s1', '/promote billing-api'), 'ai-workspace-release-billing-api')
            self.assertEqual(self.name('s2', expanded), 'ai-workspace-release-shop-web')
            self.assertEqual(self.state('s1')['kind'], 'release')
            self.session('s1', 'ai-workspace-release-billing-api')
            self.assertEqual(self.name('s3', '/promote billing-api'), 'ai-workspace-release-billing-api-02')
            self.assertEqual(self.state('s3')['words'], 'billing-api-02')
            self.known('s4', 'ai-workspace-09')
            self.assertIsNone(self.name('s4', '/promote'))
        self.assertEqual(self.rename_as('s3', 'closed'), 0)
        self.assertEqual(self.state('s3')['wanted'], 'ai-workspace-closed-release-billing-api-02')
        self.assertEqual(self.want('s1', rename.end_name('closed', 'release', 'billing-api'))[0], 'ok')
        self.assertEqual(self.name('s1', 'yes', session_title='ai-workspace-release-billing-api'),
                         'ai-workspace-closed-release-billing-api')  # fmt: skip

    def test_a_request_typed_as_text_names_the_session_from_its_words(self):
        """AC-1, AC-2, BR-1, BR-2, BR-4 of the loose request: /request <text> gives rq-<words> as /bugfix names a fix,
        typed or expanded, with no request recorded; the second suggestion when the first is held; both held: no
        title, the held note, the state kind rq with no words."""
        text = '[fix] quando um request recebe um texto direto ele não muda o nome do request quando inicia a execução'
        output = self.fire('s1', f'/request {text}')['hookSpecificOutput']
        self.assertEqual(output['sessionTitle'], 'rq-fix-quando')
        state = self.state('s1')
        self.assertEqual((state['kind'], state['words'], state.get('request')), ('rq', 'fix-quando', None))
        os.remove(os.path.join(rename.store_folder(self.root), 's1.json'))
        expanded = f'<command-name>/request</command-name>\n<command-args>{text}</command-args>'
        self.assertEqual(self.name('s2', expanded), 'rq-fix-quando')
        state = self.state('s2')
        self.assertEqual((state['kind'], state['words'], state.get('request')), ('rq', 'fix-quando', None))
        self.session('s1', 'rq-fix-quando')
        self.assertEqual(self.name('s3', f'/request {text}'), 'rq-fix-quando-request')
        self.session('s3', 'rq-fix-quando-request')
        self.known('s4', 'ai-workspace-07')
        output = self.fire('s4', f'/request {text}', session_title='ai-workspace-07')['hookSpecificOutput']
        self.assertNotIn('sessionTitle', output)
        self.assertIn('already hold rq-fix-quando and rq-fix-quando-request', output['additionalContext'])
        state = self.state('s4')
        self.assertEqual((state['kind'], state.get('words'), state.get('request')), ('rq', None, None))

    def test_a_request_argument_of_one_word_an_option_or_no_words_is_no_text(self):
        """AC-3 to AC-6, BR-1, BR-3 of the loose request: one word that is no request, an option (--drop, --status)
        and a text with no word left name nothing; a request followed by text takes the request's name."""
        indexed(self.root, 'a', REQUEST)
        self.known('me', 'ai-workspace-02')
        for prompt in (
            '/request missing',
            '/request --status',
            '/request --drop a no longer needed',
            '/request -x a b',
            '/request the de um',
            '/request missing.md and more',
            '/request custom/requests/x.md more',
        ):
            self.assertIsNone(self.name('me', prompt), prompt)
        self.assertEqual(self.state('me'), {**self.state('me'), 'applied': 'ai-workspace-02'})
        self.assertNotIn('kind', self.state('me'))
        self.assertEqual(self.name('s1', '/request a please resume'), 'rq-login-sso')
        self.assertEqual(self.state('s1')['request'], 'a.md')
        life = ('rq', ['login-sso', 'sso-login'], 'a.md')
        self.assertEqual(title.request_life('/request a.md and more', self.root, title.names()), life)

    def test_a_name_from_free_text_is_provisional_and_asks_for_the_summary(self):
        """AC-2, AC-3, BR-2 to BR-4 of session-name-summary-and-tag: /request <text> and /bugfix <env> <description>
        give a provisional name with the filler words left out, and a context line that asks for summary; a request
        file and a release give none; the summary the rename records is applied with its mark, which stays."""
        output = self.fire('s1', '/request faça agora a atualização o indice das requests')['hookSpecificOutput']
        self.assertEqual(output['sessionTitle'], 'rq-atualizacao-indice')
        context = output['additionalContext']
        self.assertIn('this session is now named rq-atualizacao-indice', context)
        self.assertIn('a provisional name', context)
        self.assertIn("scripts/session-rename.py summary '<the words>'", context)
        self.assertIn('two to four words', context)
        self.assertIn('`Rename trigger, just say Ok`', context)
        output = self.fire('s2', '/bugfix qa por favor corrija o login no safari')['hookSpecificOutput']
        self.assertEqual(output['sessionTitle'], 'fix-corrija-login')
        self.assertIn('session-rename.py summary', output['additionalContext'])
        indexed(self.root, 'a', REQUEST)
        for prompt in ('/request a', '/promote qa', '/bugfix main a.md'):
            context = self.fire('s3', prompt)['hookSpecificOutput']['additionalContext']
            self.assertNotIn('summary', context, prompt)
            self.assertNotIn('provisional', context, prompt)
        self.session('s1', 'rq-atualizacao-indice')
        self.assertEqual(self.rename_as('s1', 'summary', 'atualizar indice reqs'), 0)
        self.assertEqual(self.name('s1', 'ok', session_title='rq-atualizacao-indice'), 'rq-atualizar-indice-reqs')
        state = self.state('s1')
        self.assertEqual((state['kind'], state['words'], state['summary']), ('rq', 'atualizar-indice-reqs', True))
        self.assertEqual(self.rename_as('s1', 'summary', 'outra coisa'), 1)
        self.session('x1', 'rq-atualizacao-indice')
        self.session('x2', 'rq-atualizacao-indice-requests')
        self.known('s4', 'ai-workspace-07')
        text = '/request faça agora a atualização o indice das requests'
        output = self.fire('s4', text, session_title='ai-workspace-07')['hookSpecificOutput']
        self.assertNotIn('sessionTitle', output)
        self.assertIn('the provisional session names of this text', output['additionalContext'])
        self.assertIn('session-rename.py summary', output['additionalContext'])
        self.assertNotIn('text --kind', output['additionalContext'])
        self.assertEqual(self.rename_as('s4', 'summary', 'atualizar indice'), 0)
        self.assertEqual(self.name('s4', 'ok', session_title='ai-workspace-07'), 'rq-atualizar-indice')

    def test_the_tag_of_the_workspace_is_in_every_name_the_hook_gives(self):
        """AC-4, BR-11, BR-13 of session-name-summary-and-tag: with .claude/workspace-tag the numbered name counts only
        the sessions of the same tag, and a request, a fix and a release carry it, a suggestion written with a tag read
        without it; the held note asks for the same kind."""
        self.write('.claude/workspace-tag', 'acmep\n')
        self.session('g', 'ai-games-01')
        self.session('w', 'ai-workspace-01')
        self.assertEqual(self.name('s1', source='startup'), 'ai-acmep-01')
        self.session('s1', 'ai-acmep-01')
        self.assertEqual(self.name('s2', source='startup'), 'ai-acmep-02')
        self.assertEqual(self.name('s1', source='startup', session_title='ai-acmep-01'), 'ai-acmep-01')
        indexed(self.root, 'add-login', '**Session:** rq-login-sso | rq-sso-session\n')
        indexed(self.root, 'tagged', '**Session:** acmep-rq-login-sso | games-rq-sso-session\n')
        self.assertEqual(self.name('s1', '/request add-login', session_title='ai-acmep-01'), 'acmep-rq-login-sso')
        self.assertEqual(self.state('s1')['words'], 'login-sso')
        self.assertEqual(self.name('s1', '/request tagged', session_title='ai-acmep-01'), 'acmep-rq-login-sso')
        self.session('s1', 'acmep-rq-login-sso')
        self.assertEqual(self.name('s2', '/request tagged'), 'acmep-rq-sso-session')
        self.session('s2', 'acmep-rq-sso-session')
        note = self.fire('s3', '/request add-login')['hookSpecificOutput']['additionalContext']
        self.assertIn("text --kind rq '<the answer>'` (it becomes acmep-rq-<the answer>)", note)
        self.assertEqual(self.name('s4', '/promote qa billing'), 'ai-acmep-release-billing')
        self.assertEqual(self.name('s5', '/bugfix main The login fails on Safari'), 'acmep-fix-login-fails')
        self.assertEqual(title.names().PROFILE.tag, '', 'the profile is the default again after a firing')

    def test_another_workspace_holding_the_same_words_holds_no_name_here(self):
        """BR-11, BR-13: rq-login-sso and games-rq-login-sso, held by sessions of other workspaces, are other names."""
        self.write('.claude/workspace-tag', 'acmep\n')
        self.session('g', 'games-rq-login-sso')
        self.session('w', 'rq-login-sso')
        indexed(self.root, 'a', REQUEST)
        self.assertEqual(self.name('s1', '/request a'), 'acmep-rq-login-sso')

    def test_bugfix_names_the_session_as_a_request_with_fix(self):
        """BR-4b of session-names, stage 5 of git-flow: /bugfix <qa|main> [<description>] names fix-<words> from the
        request the person names, else from the description after the environment; with no words, nothing."""
        expanded = '<command-name>/bugfix</command-name>\n<command-args>qa The total loses cents</command-args>'
        self.known('s0', 'ai-workspace-03')
        self.assertIsNone(self.name('s0', '/bugfix main'))
        self.assertEqual(self.name('s1', '/bugfix main The login fails on Safari'), 'fix-login-fails')
        self.assertEqual(self.state('s1'), {**self.state('s1'), 'kind': 'fix', 'words': 'login-fails'})
        self.session('s1', 'fix-login-fails')
        self.assertEqual(self.name('s2', '/bugfix qa the login fails on Safari'), 'fix-login-fails-safari')
        indexed(self.root, '2026-11-20-login', REQUEST)
        self.assertEqual(self.name('s3', '/bugfix main see 2026-11-20-login.md please'), 'fix-login-sso')
        self.assertEqual(self.state('s3')['request'], '2026-11-20-login.md')
        self.assertEqual(self.name('s4', expanded), 'fix-total-loses')
        self.assertEqual(self.name('s5', '/bugfix qa missing.md'), 'fix-missing-md')
        self.session('s6', 'fix-login-sso')
        self.session('s7', 'fix-sso-login')
        output = self.fire('s8', '/bugfix main 2026-11-20-login.md')['hookSpecificOutput']
        self.assertIn('already hold fix-login-sso and fix-sso-login', output['additionalContext'])
        self.assertIn('--kind fix', output['additionalContext'])

    def test_bugfix_merge_keeps_the_name_of_the_session(self):
        """BR-14 of bugfix-flow: /bugfix --merge [<work>] is the order to end the fix the session works: it names no
        new fix, typed or expanded, with or without a work."""
        self.assertEqual(self.name('s1', '/bugfix qa The login fails on Safari'), 'fix-login-fails')
        self.session('s1', 'fix-login-fails')
        expanded = '<command-name>/bugfix</command-name>\n<command-args>--merge 2026-12-05-login</command-args>'
        for args in ('--merge', '--merge 2026-12-05-login', '--merge the login fails'):
            self.assertIsNone(title.bugfix_life(args, self.root, title.names()), args)
        for prompt in ('/bugfix --merge', '/bugfix --merge 2026-12-05-login', expanded):
            self.assertIsNone(self.name('s1', prompt), prompt)

    def test_the_rename_is_applied_at_the_next_firing_and_told_to_the_model(self):
        """AC-4, BR-3, BR-9: the rename records the wanted name; the next prompt applies it, once."""
        indexed(self.root, 'a', REQUEST)
        self.assertEqual(self.name('s1', '/request a.md'), 'rq-login-sso')
        state = self.state('s1')
        self.assertEqual(self.want('s1', rename.end_name('done', state['kind'], state['words']))[0], 'ok')
        output = self.fire('s1', 'thanks', session_title='rq-login-sso')['hookSpecificOutput']
        self.assertEqual(output['sessionTitle'], 'rq-done-login-sso')
        self.assertIn('now named rq-done-login-sso', output['additionalContext'])
        self.assertIsNone(self.name('s1', 'and then', session_title='rq-done-login-sso'))

    def test_a_plan_and_a_request_written_name_the_session_to_their_merge(self):
        """AC-1, AC-2, AC-4 of session-names-plans: the typed /draft-prompt names nothing; its first save records
        plan-<words>, which the next firing applies; /new-request moves it to new-rq-<words>, and the merge of its
        clone to new-rq-closed-<words>."""
        self.assertEqual(self.name('s1', source='startup'), 'ai-workspace-01')
        self.session('s1', 'ai-workspace-01')
        self.assertIsNone(self.name('s1', '/draft-prompt ideas for the login', session_title='ai-workspace-01'))
        self.assertEqual(self.rename_as('s1', 'text', '--kind', 'plan', 'login-sso'), 0)
        output = self.fire('s1', 'ok', session_title='ai-workspace-01')['hookSpecificOutput']
        self.assertEqual(output['sessionTitle'], 'plan-login-sso')
        self.assertIn('now named plan-login-sso', output['additionalContext'])
        self.session('s1', 'plan-login-sso')
        self.assertIsNone(self.name('s1', '/new-request ideas', session_title='plan-login-sso'))
        self.assertEqual(self.rename_as('s1', 'text', '--kind', 'new-rq', 'login-sso'), 0)
        self.assertEqual(self.name('s1', 'go on', session_title='plan-login-sso'), 'new-rq-login-sso')
        self.session('s1', 'new-rq-login-sso')
        self.assertEqual(self.rename_as('s1', 'closed'), 0)
        self.assertEqual(self.name('s1', 'merged', session_title='new-rq-login-sso'), 'new-rq-closed-login-sso')

    def test_a_rename_title_is_overwritten_by_the_rename_at_the_board(self):
        """AC-8, BR-6: a /rename title during a request is left alone until the next rename of the workspace."""
        indexed(self.root, 'a', REQUEST)
        self.assertEqual(self.name('s1', '/request a.md'), 'rq-login-sso')
        self.assertIsNone(self.name('s1', 'go on', session_title='my own title'))
        self.want('s1', 'rq-done-login-sso', {'kind': 'rq', 'words': 'login-sso'})
        self.assertEqual(self.name('s1', 'ok', session_title='my own title'), 'rq-done-login-sso')

    def test_a_wanted_name_taken_meanwhile_gets_a_suffix(self):
        """BR-5: between the rename and the next prompt another session took the name."""
        self.known('s1', 'rq-login-sso')
        self.want('s1', 'rq-done-login-sso', {'kind': 'rq', 'words': 'login-sso'})
        self.session('s2', 'rq-done-login-sso')
        self.assertEqual(self.name('s1', 'ok'), 'rq-done-login-sso-02')
        self.assertEqual(self.state('s1')['words'], 'login-sso-02')
        self.session('s1', 'rq-done-login-sso-02')
        self.assertEqual(self.rename_as('s1', 'closed'), 0)
        self.assertEqual(self.name('s1', 'merged', session_title='rq-done-login-sso-02'), 'rq-closed-login-sso-02')

    def test_the_suffix_of_a_given_name_stays_to_the_end_of_the_session(self):
        """W-2: a name given with text takes -02 when held; done and closed keep it, through the hook."""
        self.session('other', 'rq-ajuste-do-login-sso')
        self.assertEqual(self.name('s1', source='startup'), 'ai-workspace-01')
        self.session('s1', 'ai-workspace-01')
        self.assertEqual(self.rename_as('s1', 'text', 'Ajuste do Login SSO'), 0)
        self.assertEqual(self.name('s1', 'go', session_title='ai-workspace-01'), 'rq-ajuste-do-login-sso-02')
        self.session('s1', 'rq-ajuste-do-login-sso-02')
        self.assertEqual(self.rename_as('s1', 'done'), 0)
        self.assertEqual(self.name('s1', 'ok', session_title='rq-ajuste-do-login-sso-02'),
                         'rq-done-ajuste-do-login-sso-02')  # fmt: skip
        self.session('s1', 'rq-done-ajuste-do-login-sso-02')
        self.assertEqual(self.rename_as('s1', 'closed'), 0)
        self.assertEqual(self.name('s1', 'ok', session_title='rq-done-ajuste-do-login-sso-02'),
                         'rq-closed-ajuste-do-login-sso-02')  # fmt: skip

    def test_a_session_renamed_to_another_topic_leaves_its_request(self):
        """W-3: /request a.md, then a name of another topic: a /merge of a.md from another session gives a.md's
        words, never the other topic."""
        indexed(self.root, 'a', REQUEST)
        self.assertEqual(self.name('s1', '/request a.md'), 'rq-login-sso')
        self.session('s1', 'rq-login-sso')
        self.assertEqual(self.rename_as('s1', 'text', 'other topic'), 0)
        self.assertEqual(self.name('s1', 'go', session_title='rq-login-sso'), 'rq-other-topic')
        self.assertNotIn('request', self.state('s1'))
        self.assertEqual(self.rename_as('merger', 'closed', '--request', 'a.md'), 0)
        self.assertEqual(self.state('merger')['wanted'], 'rq-closed-login-sso')

    def test_a_wanted_name_of_another_session_counts_as_held(self):
        self.session('s2', 'ai-workspace-01')
        self.want('s2', 'rq-done-login-sso')
        self.assertEqual(self.want('s1', 'rq-done-login-sso'), ('held', 'rq-done-login-sso'))

    def test_sessions_starting_together_get_different_numbers(self):
        ids = [f's{n}' for n in range(8)]
        for session_id in ids:
            self.session(session_id, '')
        names = []
        threads = [threading.Thread(target=lambda i=i: names.append(self.name(i, source='startup'))) for i in ids]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(sorted(names), [f'ai-workspace-{n:02d}' for n in range(1, 9)])

    def test_a_name_the_registry_does_not_show_yet_counts_for_a_while(self):
        """BR-2 of session-numbering: a name of the store counts within the grace; for a session the registry shows
        with a name, an older name the store keeps for it no longer counts (s2's 09)."""
        self.assertEqual(self.name('s1', source='startup'), 'ai-workspace-01')
        self.assertEqual(self.name('s2', source='startup'), 'ai-workspace-02')
        path = os.path.join(rename.store_folder(self.root), 's1.json')
        with open(path, encoding='utf-8') as handle:
            data = json.load(handle)
        data['time'] -= rename.GRACE_SECONDS + 1
        with open(path, 'w', encoding='utf-8') as handle:
            json.dump(data, handle)
        self.assertEqual(self.name('s3', source='startup'), 'ai-workspace-03')
        self.session('s2', 'ai-workspace-02')
        with open(os.path.join(rename.store_folder(self.root), 's2.json'), 'w', encoding='utf-8') as handle:
            json.dump({'applied': 'ai-workspace-09', 'time': 1}, handle)
        self.assertEqual(self.name('s4', source='startup'), 'ai-workspace-04')

    def stale(self, session_id, applied, registry_name):
        """A running session the registry shows as registry_name while the store keeps applied for it, written long
        before the grace."""
        self.session(session_id, registry_name)
        self.known(session_id, applied)
        self.age(session_id, 600)

    def test_only_the_numbered_sessions_open_count_and_none_gives_01(self):
        """AC-1, BR-1, BR-2 of session-numbering: no running session has a numbered name in the registry, one of them
        has an old numbered name in the store: the new session is 01, never the number after the old name."""
        self.session('a', 'rq-a-b')
        self.session('c', 'fix-c-d')
        self.stale('x', 'ai-workspace-08', 'claude-cli-agents-workspace-4f')
        self.assertEqual(self.name('s1', source='startup'), 'ai-workspace-01')
        self.session('s1', 'ai-workspace-01')
        self.assertEqual(self.name('s2', source='fork'), 'ai-workspace-02')

    def test_the_highest_numbered_session_open_gives_the_next(self):
        """AC-2, BR-1 of session-numbering: open caw-03 and caw-05 (here ai-workspace-), the new one is 06."""
        self.session('a', 'ai-workspace-03')
        self.session('b', 'ai-workspace-05')
        self.assertEqual(self.name('s1', source='startup'), 'ai-workspace-06')

    def test_a_store_name_within_the_grace_counts_until_the_registry_shows_it(self):
        """AC-3, BR-2 of session-numbering: a session not in the registry yet, its store name 02 written within the
        grace: the new one is 03; one the registry shows with no name keeps its store name counted too."""
        self.known('new', 'ai-workspace-02')
        self.assertEqual(self.name('s1', source='startup'), 'ai-workspace-03')
        self.session('quiet', '')
        self.known('quiet', 'ai-workspace-07')
        self.age('quiet', 600)
        self.assertEqual(self.name('s2', source='startup'), 'ai-workspace-08')

    def test_the_new_number_is_never_the_name_of_another_running_session(self):
        """BR-1 of session-numbering: the count gives 02, but a running session still holds 02 in the store (its title
        changed, and it has not fired the hook since): the next free number."""
        self.session('a', 'ai-workspace-01')
        self.stale('x', 'ai-workspace-02', 'my-own-name')
        self.assertEqual(self.name('s1', source='startup'), 'ai-workspace-03')

    def test_after_clear_the_number_stays_higher_than_the_name_before(self):
        """BR-1 of session-numbering: after /clear, the new number is still higher than the name the session had,
        even with no other numbered session open."""
        self.session('x', 'claude-cli-agents-workspace-4f')
        self.known('s1', 'ai-workspace-05')
        self.session('s1', 'ai-workspace-05')
        self.clear('s1', 's1-new')
        self.assertIsNone(self.fire('s1-new', source='clear', session_title='ai-workspace-05'))
        self.age('s1', 600)
        self.assertEqual(self.name('s1-new', 'go on', session_title='ai-workspace-05'), 'ai-workspace-06')

    def test_the_store_follows_a_title_changed_outside_the_hook(self):
        """AC-4, BR-3 of session-numbering: the store applied 08 and the prompt carries another title: the store keeps
        that title and no longer 08, and no title is set; a title the workspace could not give keeps no name, the life
        stays, and a wanted name waiting is applied as before."""
        self.known('x', 'ai-workspace-08')
        self.assertIsNone(self.fire('x', 'go on', session_title='claude-cli-agents-workspace-4f'))
        self.assertEqual(self.state('x')['applied'], 'claude-cli-agents-workspace-4f')
        self.age('x', 600)
        self.session('x', 'claude-cli-agents-workspace-4f')
        self.assertNotIn('ai-workspace-08', rename.running_names(self.root, 'other'))
        self.assertIsNone(self.fire('x', source='compact', session_title='claude-cli-agents-workspace-4f'))
        indexed(self.root, 'a', REQUEST)
        self.assertEqual(self.name('y', '/request a.md'), 'rq-login-sso')
        self.assertIsNone(self.fire('y', 'go on', session_title='My Own Title'))
        self.assertEqual(self.state('y'), {**self.state('y'), 'kind': 'rq', 'words': 'login-sso', 'request': 'a.md'})
        self.assertNotIn('applied', self.state('y'))
        self.want('y', 'rq-done-login-sso', {'kind': 'rq', 'words': 'login-sso'})
        self.assertEqual(self.name('y', 'ok', session_title='My Own Title'), 'rq-done-login-sso')
        self.assertEqual(self.state('y')['applied'], 'rq-done-login-sso')

    def test_without_the_registry_recent_names_count(self):
        os.rmdir(os.path.join(self.config, 'sessions'))
        self.assertEqual(self.name('s1', source='startup'), 'ai-workspace-01')
        self.assertEqual(self.name('s2', source='startup'), 'ai-workspace-02')
        path = os.path.join(rename.store_folder(self.root), 's2.json')
        with open(path, 'w', encoding='utf-8') as handle:
            json.dump({'applied': 'ai-workspace-02', 'time': time.time() - rename.CLAIM_TTL_SECONDS - 1}, handle)
        self.assertEqual(self.name('s3', source='startup'), 'ai-workspace-02')

    def test_the_files_of_ended_sessions_are_forgotten_at_a_startup(self):
        folder = rename.store_folder(self.root)
        os.makedirs(folder)
        old = time.time() - rename.KEEP_SECONDS - 1
        for session_id in ('ended', 'running'):
            with open(os.path.join(folder, f'{session_id}.json'), 'w', encoding='utf-8') as handle:
                json.dump({'applied': f'rq-{session_id}', 'time': old}, handle)
        self.session('running', 'rq-running')
        self.fire('s1', source='startup')
        self.assertFalse(os.path.exists(os.path.join(folder, 'ended.json')))
        self.assertTrue(os.path.exists(os.path.join(folder, 'running.json')))

    def test_a_damaged_registry_entry_or_store_file_is_skipped(self):
        for name, text in (('bad.json', '{not json'), ('list.json', '[1, 2]'), ('notes.txt', 'x')):
            with open(os.path.join(self.config, 'sessions', name), 'w', encoding='utf-8') as handle:
                handle.write(text)
        self.write('.history/session-names/s1.json', 'garbage')
        self.write('.history/session-names/s2.json', '[1]')
        self.write(
            '.history/session-names/s3.json', json.dumps({'applied': 'Not Kebab', 'wanted': '../x', 'time': 'x'})
        )
        self.write('.history/session-names/..json', '{}')
        os.symlink(os.path.join(self.root, 'elsewhere.json'), os.path.join(rename.store_folder(self.root), 's4.json'))
        self.assertEqual(self.name('s5', source='startup'), 'ai-workspace-01')
        self.assertEqual(self.name('s1', 'hello'), 'ai-workspace-02')
        self.assertFalse(os.path.exists(os.path.join(self.root, 'elsewhere.json')))

    def run_main(self, stdin, argv):
        """Runs the hook's main with that stdin and argv; returns what it printed."""
        out = io.StringIO()
        with (
            mock.patch('sys.stdin', io.StringIO(stdin)),
            mock.patch('sys.argv', argv),
            contextlib.redirect_stdout(out),
        ):
            title.main()
        return out.getvalue()

    def test_main_prints_the_output_and_never_fails(self):
        indexed(self.root, 'a', REQUEST)
        printed = self.run_main(json.dumps({'prompt': '/request a.md'}), ['x', self.root])
        self.assertEqual(json.loads(printed)['hookSpecificOutput']['sessionTitle'], 'rq-login-sso')
        start = json.dumps({'hook_event_name': 'SessionStart', 'source': 'startup', 'session_id': 's1'})
        printed = json.loads(self.run_main(start, ['x', self.root]))['hookSpecificOutput']
        self.assertEqual((printed['hookEventName'], printed['sessionTitle']), ('SessionStart', 'ai-workspace-01'))
        self.assertEqual(self.run_main(json.dumps({'prompt': 'hello'}), ['x', self.root]), '')
        self.assertEqual(self.run_main('not json', ['x', self.root]), '')
        self.assertEqual(self.run_main('', ['x']), '')

    def test_a_failure_prints_nothing_and_never_blocks(self):
        """BR-9: a naming failure leaves the name as it is: nothing printed, exit 0, the prompt goes on."""
        start = {'hook_event_name': 'SessionStart', 'source': 'startup', 'session_id': 's1'}
        with mock.patch.object(title, 'names', side_effect=RuntimeError('boom')):
            self.assertIsNone(title.hook_output(start, self.root))
            self.assertIsNone(title.hook_output({'prompt': 'hello', 'session_id': 's1'}, self.root))
        self.write('.history/session-names', 'a file where the folder should be')
        self.assertIsNone(title.hook_output(start, self.root))
        self.assertIsNone(title.hook_output({'prompt': '/merge --main acme', 'session_id': 's1'}, self.root))
        done = subprocess.run(
            ['python3', '-I', '-B', str(MODULE_PATH), self.root],
            input=json.dumps(start),
            capture_output=True,
            text=True,
            env={**os.environ, 'CLAUDE_CONFIG_DIR': self.config},
            check=False,
        )
        self.assertEqual((done.returncode, done.stdout, done.stderr), (0, '', ''))

    def test_the_hook_finds_the_rename_next_to_it(self):
        folder = os.path.join(self.root, 'installed', 'scripts')
        os.makedirs(folder)
        shutil.copy(MODULE_PATH, os.path.join(folder, 'session-title.py'))
        command = ['python3', '-I', '-B', os.path.join(folder, 'session-title.py'), self.root]
        start = json.dumps({'hook_event_name': 'SessionStart', 'source': 'startup', 'session_id': 's1'})
        done = subprocess.run(command, input=start, capture_output=True, text=True, check=False)
        self.assertEqual((done.returncode, done.stdout), (0, ''))
        shutil.copy(RENAME_PATH, os.path.join(folder, 'session-rename.py'))
        done = subprocess.run(command, input=start, capture_output=True, text=True, check=False)
        self.assertEqual(json.loads(done.stdout)['hookSpecificOutput']['sessionTitle'], 'ai-workspace-01')


class MergeOrderTests(unittest.TestCase):
    """The record of the person's /merge, the order phase 2 of the gate needs inside Claude Code."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        self.env = mock.patch.dict(os.environ, {'CLAUDE_CONFIG_DIR': os.path.join(self.root, 'cfg')})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def orders(self, session_id='s-1'):
        """Returns the lines recorded for a session, or None when it has no file."""
        path = os.path.join(self.root, '.history', 'merge-orders', session_id)
        if not os.path.exists(path):
            return None
        with open(path, encoding='utf-8') as handle:
            return handle.read().splitlines()

    def test_merge_is_recorded_typed_or_expanded(self):
        expanded = (
            '<command-message>merge</command-message>\n<command-name>/merge</command-name>\n'
            '<command-args>2026-11-18-fix/app</command-args>'
        )
        prompts = ('/merge', '  /merge 2026-11-18-fix/app', '/merge --main acme', '/merge\n--hotfix acme x', expanded)
        for prompt in prompts:
            self.assertTrue(title.record_merge_order({'prompt': prompt, 'session_id': 's-1'}, self.root), prompt)
        lines = self.orders()
        self.assertEqual(len(lines), len(prompts))
        for line in lines:
            self.assertRegex(line, r'^order\t\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ(\t[a-z]+\t\S+)?$')
        self.assertEqual(
            [line.split('\t')[2:] for line in lines],
            [[], ['text', '-'], ['text', '-'], ['text', '-'], ['text', '-']],
        )
        mode = os.stat(os.path.join(self.root, '.history', 'merge-orders', 's-1')).st_mode & 0o777
        self.assertEqual(mode, 0o600)

    def test_merge_takes_no_parameter(self):
        """BR-10 of git-flow: /merge alone is the order; any argument makes it one the gate refuses."""
        cases = {
            '/merge': ('', ''),
            '/merge   ': ('', ''),
            '<command-name>/merge</command-name>\n<command-args></command-args>': ('', ''),
            '<command-name>/merge</command-name>': ('', ''),
            '/merge 2026-11-18-a/api': ('text', '-'),
            '/merge --main acme/billing-api/': ('text', '-'),
            '/merge --hotfix acme the login fails': ('text', '-'),
            '/merge --sweep': ('text', '-'),
            '/merge please': ('text', '-'),
            '<command-name>/merge</command-name>\n<command-args>2026-11-18-fix/app</command-args>': ('text', '-'),
            '<command-name>/merge</command-name><command-args>--main acme</command-args>': ('text', '-'),
        }
        for prompt, expected in cases.items():
            self.assertEqual(title.merge_target(prompt), expected, prompt)

    def test_other_prompts_are_no_order(self):
        for prompt in (
            '',
            '/mergex',
            '/merge-all',
            'please run /merge now',
            'merge it',
            '/request a.md',
            '<command-name>/request</command-name><command-args>/merge</command-args>',
            'see <command-name>/merge</command-name>',
            ['/merge'],
            None,
        ):
            self.assertFalse(title.record_merge_order({'prompt': prompt, 'session_id': 's-1'}, self.root), prompt)
        self.assertIsNone(self.orders())

    def test_a_session_id_that_is_not_a_plain_name_records_nothing(self):
        for session_id in ('', '../evil', '.hidden', 'a/b', 'x' * 200, None):
            self.assertFalse(title.record_merge_order({'prompt': '/merge', 'session_id': session_id}, self.root))
        self.assertFalse(os.path.exists(os.path.join(self.root, '.history', 'merge-orders')))

    def test_the_hook_records_and_stays_silent(self):
        """The order prints nothing; the name of the session is SessionTitleTests' (here the session is named)."""
        printed = io.StringIO()
        with (
            mock.patch.object(title, 'title_for', return_value=None),
            mock.patch('sys.stdin', io.StringIO(json.dumps({'prompt': '/merge', 'session_id': 's-1'}))),
            mock.patch('sys.argv', ['x', self.root]),
            contextlib.redirect_stdout(printed),
        ):
            title.main()
        self.assertEqual(printed.getvalue(), '')
        self.assertEqual(len(self.orders()), 1)

    @mock.patch.object(title, 'title_for', return_value=None)
    def test_a_failure_or_a_link_stays_silent_and_writes_nothing(self, _):
        os.makedirs(os.path.join(self.root, '.history'))
        with open(os.path.join(self.root, '.history', 'merge-orders'), 'w', encoding='utf-8') as handle:
            handle.write('a file where the folder should be')
        self.assertIsNone(title.hook_output({'prompt': '/merge', 'session_id': 's-1'}, self.root))
        with mock.patch.object(title, 'record_merge_order', side_effect=RuntimeError('boom')):
            self.assertIsNone(title.hook_output({'prompt': '/merge', 'session_id': 's-1'}, self.root))
        folder = os.path.join(self.root, 'other', '.history', 'merge-orders')
        os.makedirs(folder)
        os.symlink(os.path.join(self.root, 'target'), os.path.join(folder, 's-1'))
        self.assertIsNone(
            title.hook_output({'prompt': '/merge', 'session_id': 's-1'}, os.path.join(self.root, 'other'))
        )
        self.assertFalse(os.path.exists(os.path.join(self.root, 'target')))

    def promote_orders(self, session_id='s-1', kind='promote'):
        """Returns the /promote (or /bugfix) lines recorded for a session, or None when it has no file."""
        path = os.path.join(self.root, '.history', 'merge-orders', kind, session_id)
        if not os.path.exists(path):
            return None
        with open(path, encoding='utf-8') as handle:
            return handle.read().splitlines()

    def test_bugfix_is_recorded_apart_from_merge_and_promote(self):
        """Stage 5 of git-flow: /bugfix records its environment in a file of its own; a /merge or a /promote is no
        order to fix, and a /bugfix no order to merge or to promote."""
        expanded = '<command-name>/bugfix</command-name>\n<command-args>main the total</command-args>'
        for prompt in ('/bugfix qa the total', '/bugfix main', '/bugfix', expanded):
            self.assertTrue(title.record_merge_order({'prompt': prompt, 'session_id': 's-1'}, self.root), prompt)
        lines = self.promote_orders('s-1', 'bugfix')
        self.assertEqual([line.split('\t')[2] for line in lines], ['qa', 'main', 'text', 'main'])
        self.assertIsNone(self.orders())
        self.assertIsNone(self.promote_orders())
        for prompt in ('/merge', '/promote qa'):
            title.record_merge_order({'prompt': prompt, 'session_id': 's-2'}, self.root)
        self.assertIsNone(self.promote_orders('s-2', 'bugfix'))
        for prompt in ('/bugfixx qa', 'please /bugfix qa'):
            self.assertFalse(title.record_merge_order({'prompt': prompt, 'session_id': 's-3'}, self.root))

    def test_bugfix_merge_is_an_order_of_its_own(self):
        """BR-14 of bugfix-flow: /bugfix --merge, alone or with one work name, typed or expanded, records the target
        merge (and the work it names) in the file of /bugfix; anything else after --merge is text, and a /bugfix qa or
        main stays an order of its environment only."""
        expanded = '<command-name>/bugfix</command-name>\n<command-args>--merge 2026-12-05-total-cents</command-args>'
        prompts = (
            '/bugfix --merge',
            '/bugfix --merge 2026-12-05-total-cents',
            expanded,
            '/bugfix --merge total-cents',
            '/bugfix --merge 2026-12-05-a 2026-12-05-b',
            '/bugfix qa --merge',
        )
        for prompt in prompts:
            self.assertTrue(title.record_merge_order({'prompt': prompt, 'session_id': 's-1'}, self.root), prompt)
        lines = self.promote_orders('s-1', 'bugfix')
        self.assertEqual(
            [line.split('\t')[2:] for line in lines],
            [
                ['merge'],
                ['merge', '2026-12-05-total-cents'],
                ['merge', '2026-12-05-total-cents'],
                ['text'],
                ['text'],
                ['qa'],
            ],
        )
        for line in lines:
            self.assertRegex(line, r'^order\t\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ\t(merge|text|qa)(\t[0-9a-z-]+)?$')
        self.assertIsNone(self.orders())
        self.assertIsNone(self.promote_orders())
        self.assertEqual(title.order_work('/bugfix --merge', 'bugfix'), '')
        self.assertIsNone(title.order_work('/bugfix qa', 'bugfix'))
        self.assertIsNone(title.order_work('/merge --merge', 'bugfix'))
        self.assertIsNone(title.order_work('/promote --merge', 'promote'))
        self.assertEqual(title.order_target('/promote --merge', 'promote'), 'text')

    def test_promote_is_recorded_apart_from_merge(self):
        """A-3 of git-flow: /promote records its environment in a file of its own; a /merge is no order to promote and
        a /promote no order to merge."""
        expanded = '<command-name>/promote</command-name>\n<command-args>qa acme</command-args>'
        prompts = ('/promote qa', '/promote main acme', '/promote', '/promote please', expanded)
        for prompt in prompts:
            self.assertTrue(title.record_merge_order({'prompt': prompt, 'session_id': 's-1'}, self.root), prompt)
        lines = self.promote_orders()
        for line in lines:
            self.assertRegex(line, r'^order\t\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ\t(qa|main|text)$')
        self.assertEqual([line.split('\t')[2] for line in lines], ['qa', 'main', 'text', 'text', 'qa'])
        self.assertIsNone(self.orders())
        self.assertTrue(title.record_merge_order({'prompt': '/merge', 'session_id': 's-1'}, self.root))
        self.assertEqual(len(self.orders()), 1)
        self.assertEqual(len(self.promote_orders()), len(prompts))
        for prompt in ('/promotex qa', 'please /promote qa', '/merge qa'):
            title.record_merge_order({'prompt': prompt, 'session_id': 's-2'}, self.root)
        self.assertIsNone(self.promote_orders('s-2'))

    def test_orders_from_parallel_prompts_are_whole_lines(self):
        threads = [
            threading.Thread(
                target=title.record_merge_order, args=({'prompt': '/merge', 'session_id': 's-1'}, self.root)
            )
            for _ in range(8)
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        lines = self.orders()
        self.assertEqual(len(lines), 8)
        self.assertTrue(all(line.startswith('order\t') for line in lines))

    def ready_clone(self, work, name, session='s-1', section='aiwp'):
        """Makes <root>/.work/clones/<work>/<name>, owned by the session (<section>.session) and one commit ahead of
        origin/developer (<section>.base): section aiwp, the record an older core's open left; branch.feat/x, the
        record of today's aiwp-cmds.sh open. Returns its HEAD sha. With no git on this machine (the product's
        container), the test that needs it is skipped."""
        if not shutil.which('git'):
            self.skipTest('needs git')
        path = os.path.join(self.root, '.work', 'clones', work, name)
        os.makedirs(path)
        with mock.patch.dict(os.environ, GIT_ENV):
            for args in (
                ('init', '-q', '-b', 'feat/x'),
                ('commit', '-q', '--allow-empty', '-m', 'base'),
                ('update-ref', 'refs/remotes/origin/developer', 'HEAD'),
                ('commit', '-q', '--allow-empty', '-m', 'change'),
                ('config', f'{section}.session', session),
                ('config', f'{section}.base', 'developer'),
            ):
                subprocess.run(['git', '-C', path, *args], check=True, capture_output=True)
            return subprocess.run(
                ['git', '-C', path, 'rev-parse', 'HEAD'], check=True, capture_output=True, text=True
            ).stdout.strip()

    def test_a_plain_merge_records_the_ready_clones_in_the_same_write(self):
        """AC-1: one order line, then one cover line per ready clone of the session, in one write."""
        heads = {
            '2026-12-13-billing-one/app': self.ready_clone('2026-12-13-billing-one', 'app'),
            '2026-12-13-billing-three/api': self.ready_clone('2026-12-13-billing-three', 'api'),
            '2026-12-13-billing-two/web': self.ready_clone('2026-12-13-billing-two', 'web'),
        }
        self.ready_clone('2026-12-13-billing-other', 'app', session='s-2')
        writes = []
        real_write = os.write

        def counted(descriptor, data):
            """os.write, counting the calls."""
            writes.append(data)
            return real_write(descriptor, data)

        with mock.patch.object(title.os, 'write', side_effect=counted):
            self.assertTrue(title.record_merge_order({'prompt': '/merge', 'session_id': 's-1'}, self.root))
        self.assertEqual(len(writes), 1)
        lines = self.orders()
        self.assertRegex(lines[0], r'^order\t\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$')
        self.assertEqual(lines[1:], [f'cover\t{clone}\t{head}' for clone, head in heads.items()])
        self.assertTrue(title.record_merge_order({'prompt': '/merge', 'session_id': 's-2'}, self.root))
        self.assertEqual([line.split('\t')[1] for line in self.orders('s-2')[1:]], ['2026-12-13-billing-other/app'])

    def test_a_plain_merge_covers_the_branch_record(self):
        """BR-8, BR-3: a clone of today's record (branch.<branch>.session and .base) and one an older core opened
        (aiwp.*) are both cover lines of the session's plain /merge; another session's branch record is not."""
        heads = {
            '2026-12-28-sample-new/app': self.ready_clone('2026-12-28-sample-new', 'app', section='branch.feat/x'),
            '2026-12-28-sample-old/app': self.ready_clone('2026-12-28-sample-old', 'app'),
        }
        self.ready_clone('2026-12-28-sample-other', 'app', session='s-2', section='branch.feat/x')
        self.assertTrue(title.record_merge_order({'prompt': '/merge', 'session_id': 's-1'}, self.root))
        self.assertEqual(self.orders()[1:], [f'cover\t{clone}\t{head}' for clone, head in heads.items()])

    def test_only_a_plain_merge_lists_the_clones(self):
        """AC-6: a /merge with an argument, /promote, /bugfix and any other prompt never run the listing."""
        self.ready_clone('2026-12-13-billing-one', 'app')
        with mock.patch.object(title, 'cover_lines', return_value='') as listing:
            for prompt in ('/merge 2026-12-13-billing-one/app', '/promote qa', '/bugfix main', 'hello', '/mergex'):
                title.record_merge_order({'prompt': prompt, 'session_id': 's-1'}, self.root)
            listing.assert_not_called()
            title.record_merge_order({'prompt': '/merge', 'session_id': 's-1'}, self.root)
            listing.assert_called_once_with(self.root, 's-1')
        self.assertEqual(self.orders()[0].split('\t')[2:], ['text', '-'])
        self.assertFalse(any(line.startswith('cover') for line in self.orders()))

    def test_a_listing_that_fails_leaves_the_order_alone(self):
        """AC-6, BR-3: a listing that raises, times out, fails or prints what is no clone line records the plain
        order line alone, and the prompt goes on."""
        self.ready_clone('2026-12-13-billing-one', 'app')
        failed = subprocess.CompletedProcess([], 1, stdout='2026-12-13-billing-one/app\t' + 'a' * 40 + '\n')
        garbage = subprocess.CompletedProcess([], 0, stdout='no clone\nx/y\tnot-a-sha\n../a\t' + 'a' * 40 + '\n')
        for fake in (
            mock.patch.object(title, 'cover_lines', side_effect=RuntimeError('boom')),
            mock.patch.object(title.subprocess, 'run', side_effect=subprocess.TimeoutExpired('x', 3)),
            mock.patch.object(title.subprocess, 'run', side_effect=OSError('no python')),
            mock.patch.object(title.subprocess, 'run', return_value=failed),
            mock.patch.object(title.subprocess, 'run', return_value=garbage),
        ):
            with fake:
                self.assertTrue(title.record_merge_order({'prompt': '/merge', 'session_id': 's-1'}, self.root))
        lines = self.orders()
        self.assertEqual(len(lines), 5)
        self.assertTrue(all(line.startswith('order\t') and line.count('\t') == 1 for line in lines))
        with mock.patch.object(title, 'title_for', return_value=None):
            self.assertIsNone(title.hook_output({'prompt': '/merge', 'session_id': 's-1'}, self.root))
        self.assertEqual(self.orders()[-1].split('\t')[0], 'cover')


SCRIPTS = Path(__file__).resolve().parent.parent
MARK = '<!-- AI-WORKSPACE-PROJECT {} -->'
GIT_ENV = {
    'GIT_CONFIG_GLOBAL': '/dev/null',
    'GIT_CONFIG_NOSYSTEM': '1',
    'GIT_AUTHOR_NAME': 't',
    'GIT_AUTHOR_EMAIL': 't@example.com',
    'GIT_COMMITTER_NAME': 't',
    'GIT_COMMITTER_EMAIL': 't@example.com',
}


def porcelain(kind, path, state, marker='-', version='0.2.0', pending='-', hotfix=None, down=None):
    """One line of scripts/aiwp-project-state.sh --porcelain; hotfix None leaves out the eleventh field and down None
    the twelfth (an older script)."""
    developer, checkout = ('yes', 'developer') if kind == 'project' else ('-', '-')
    source = 'developer' if kind == 'project' else 'file'
    name = path.rsplit('/', 1)[-1]
    fields = [kind, name, path, state, marker, version, pending, source, developer, checkout]
    if hotfix is not None or down is not None:
        fields.append(hotfix or '-')
    return '\t'.join(fields + ([] if down is None else [down]))


class ProjectWarningTests(unittest.TestCase):
    """The warning about the projects a prompt names, with the state script replaced by its porcelain output."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        for folder in ('scripts', 'projects', 'custom/pocs', 'custom/requests'):
            os.makedirs(os.path.join(self.root, folder))
        self.write('scripts/aiwp-project-state.sh', '# replaced by the stub of subprocess.run\n')
        self.rows = {}
        self.calls = []
        self.run = mock.patch.object(title.subprocess, 'run', side_effect=self.fake_run)
        self.run.start()

    def tearDown(self):
        self.run.stop()
        self.tmp.cleanup()

    def fake_run(self, argv, **kwargs):
        """Answers like the state script: one porcelain line per known target; the index script runs for real."""
        if str(INDEX_PATH) in argv:
            return REAL_RUN(argv, **kwargs)
        self.calls.append((argv, kwargs))
        targets = argv[argv.index('--') + 1 :]
        out = ''.join(self.rows[t] + '\n' for t in targets if t in self.rows)
        return subprocess.CompletedProcess(argv, 0, out, '')

    def write(self, relative, text):
        path = os.path.join(self.root, relative)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(text)

    def repo(self, relative, state, **fields):
        """A folder of projects/ that holds a .git, and the state the script reports for it."""
        os.makedirs(os.path.join(self.root, 'projects', relative, '.git'))
        self.rows[f'projects/{relative}'] = porcelain('project', f'projects/{relative}', state, **fields)

    def warning(self, prompt):
        return title.project_warning({'prompt': prompt}, self.root)

    def test_a_project_without_marker_named_by_folder_name_gets_the_warning(self):
        self.repo('billing-api', 'none')
        text = self.warning('fix the login of billing-api please')
        self.assertIn('`billing-api` (projects/billing-api) has no AI-WORKSPACE-PROJECT marker', text)
        self.assertIn('If the request is about this project', text)
        self.assertIn('ask for authorization to run `/normalize-projects billing-api`', text)
        self.assertIn('No: go on with the request as asked', text)
        argv, kwargs = self.calls[-1]
        self.assertEqual(argv[:3], ['bash', os.path.join(self.root, 'scripts', 'aiwp-project-state.sh'), '--porcelain'])
        self.assertEqual(kwargs['timeout'], title.STATE_TIMEOUT_SECONDS)
        self.assertIsNone(self.warning('fix the login of billing-apis'))
        self.assertIsNone(self.warning('fix the login of Billing-API'))
        self.assertIsNone(self.warning('nothing named here'))

    def test_a_short_plain_name_is_named_only_by_a_path_or_the_project_line(self):
        self.repo('acme/api', 'none')
        self.repo('ledger2', 'none')
        self.assertIsNone(self.warning('the api returns 500'))
        self.assertIn('`/normalize-projects acme/api`', self.warning('see projects/acme/api/src'))
        self.assertIn('`/normalize-projects acme/api`', self.warning('**Project:** api'))
        self.assertIn('`/normalize-projects ledger2`', self.warning('fix ledger2'))

    def test_an_out_of_date_project_named_by_path_or_clone(self):
        self.repo('acme/shop-web', 'outdated', marker='0.1.0', pending='0.2.0,0.3.0')
        self.repo('acme/current', 'current', marker='0.2.0')
        text = self.warning('look at projects/acme/shop-web/src/app and .work/clones/2026-11-16-x/current')
        self.assertIn('`shop-web` (projects/acme/shop-web) is on workspace version 0.1.0', text)
        self.assertIn('the workspace is on 0.2.0, with the migrations 0.2.0, 0.3.0 pending', text)
        self.assertIn('`/normalize-projects acme/shop-web`', text)
        self.assertNotIn('acme/current', text)
        self.assertEqual(self.calls[-1][0][4:], ['projects/acme/shop-web', 'projects/acme/current'])
        self.assertIsNone(self.warning('the current state of things'))

    def test_a_nested_clone_name_maps_to_its_repo(self):
        """A clone of a nested repo is named after its path with '--' (billing--billing-api), never its first part."""
        self.repo('billing', 'current', marker='0.2.0')
        self.repo('billing/billing-api', 'outdated', marker='0.1.0', pending='0.2.0')
        text = self.warning('see .work/clones/2026-11-17-x/billing--billing-api/src')
        self.assertIn('(projects/billing/billing-api)', text)
        self.assertEqual(self.calls[-1][0][4:], ['projects/billing/billing-api'])

    def test_poc_project_line_and_the_request_file_of_request(self):
        os.makedirs(os.path.join(self.root, 'custom/pocs/cache-test'))
        self.rows['custom/pocs/cache-test'] = porcelain('poc', 'custom/pocs/cache-test', 'none')
        self.repo('ledger-app', 'none')
        self.assertIn('/normalize-projects custom/pocs/cache-test', self.warning('see custom/pocs/cache-test'))
        indexed(self.root, 'a', '# A\n', focus='ledger-app')
        self.assertIn('`/normalize-projects ledger-app`', self.warning('/request a.md'))
        indexed(self.root, 'b', '# B\n\n**Project:** ledger-app\n')
        self.assertIn('`/normalize-projects ledger-app`', self.warning('/request b'))
        expanded = '<command-name>/request</command-name>\n<command-args>a.md</command-args>'
        self.assertIn('`/normalize-projects ledger-app`', self.warning(expanded))
        self.assertIn('`/normalize-projects ledger-app`', self.warning('**Project:** `ledger-app`'))

    def test_normalize_command_own_repository_and_up_to_date_stay_silent(self):
        self.repo('billing-api', 'none')
        self.repo('claude-cli-agents-workspace', 'workspace')
        self.repo('done', 'current', marker='0.2.0')
        self.repo('ahead', 'newer', marker='0.9.0')
        self.assertIsNone(self.warning('/normalize-projects billing-api'))
        self.assertIsNone(self.warning('change claude-cli-agents-workspace, done and ahead'))

    def test_a_way_down_pending_gets_the_warning(self):
        """The twelfth field, down: a fix merged on main or qa not yet in the branch below it; the eleventh, hotfix,
        no longer warns."""
        self.repo('billing-api', 'current', marker='0.2.0', hotfix='-', down='yes')
        self.repo('ledger-app', 'current', marker='0.2.0', hotfix='-', down='no')
        self.repo('shop-web', 'none', hotfix='-', down='yes')
        self.repo('old-api', 'current', marker='0.2.0', hotfix='yes')
        text = self.warning('fix the login of billing-api')
        self.assertIn('Way down pending', text)
        self.assertIn('`billing-api` (projects/billing-api) has a way down pending: a fix merged on main or qa', text)
        self.assertIn('/bugfix takes it down', text)
        self.assertNotIn('normalize', text)
        self.assertNotIn('hotfix', text.lower())
        self.assertIsNone(self.warning('see ledger-app'))
        self.assertIsNone(self.warning('see old-api'))
        text = self.warning('see shop-web')
        self.assertIn('/normalize-projects shop-web', text)
        self.assertLess(text.index('normalize-projects'), text.index('Way down pending'))
        self.rows['custom/pocs/cache-test'] = porcelain('poc', 'custom/pocs/cache-test', 'current', down='yes')
        os.makedirs(os.path.join(self.root, 'custom/pocs/cache-test'))
        self.assertIsNone(self.warning('see custom/pocs/cache-test'))

    def test_rows_with_more_fields_are_read(self):
        self.repo('billing-api', 'none', hotfix='-', down='no')
        self.rows['projects/billing-api'] += '\tlater-field'
        self.assertIn('/normalize-projects billing-api', self.warning('billing-api'))

    def test_the_hook_output_joins_the_title_and_the_warning(self):
        self.repo('ledger-app', 'none')
        text = '**Session:** rq-ledger-login | rq-login\n'
        indexed(self.root, 'a', text, status='doing', focus='projects/ledger-app')
        with mock.patch.dict(os.environ, {'CLAUDE_CONFIG_DIR': os.path.join(self.root, 'cfg')}):
            os.makedirs(os.path.join(self.root, 'cfg', 'sessions'))
            output = title.hook_output({'prompt': '/request a.md', 'session_id': 's1'}, self.root)
        spec = output['hookSpecificOutput']
        self.assertEqual(spec['sessionTitle'], 'rq-ledger-login')
        self.assertIn('session-title: this session is now named rq-ledger-login', spec['additionalContext'])
        self.assertIn('/normalize-projects ledger-app', spec['additionalContext'])
        spec = title.hook_output({'prompt': 'ledger-app'}, self.root)['hookSpecificOutput']
        self.assertEqual(spec['hookEventName'], 'UserPromptSubmit')
        self.assertNotIn('sessionTitle', spec)

    def test_failures_stay_silent_and_time_is_bounded(self):
        self.repo('ledger-app', 'none')
        with mock.patch.object(title, 'title_for', side_effect=RuntimeError('boom')):
            spec = title.hook_output({'prompt': 'ledger-app'}, self.root)['hookSpecificOutput']
            self.assertIn('ledger-app', spec['additionalContext'])
        with mock.patch.object(title, 'project_warning', side_effect=RuntimeError('boom')):
            self.assertIsNone(title.hook_output({'prompt': 'ledger-app'}, self.root))
        timeout = subprocess.TimeoutExpired('bash', title.STATE_TIMEOUT_SECONDS)
        with mock.patch.object(title.subprocess, 'run', side_effect=timeout):
            self.assertIsNone(self.warning('ledger-app'))
        self.rows['projects/ledger-app'] = 'garbage without tabs'
        self.assertIsNone(self.warning('ledger-app'))
        os.remove(os.path.join(self.root, 'scripts', 'aiwp-project-state.sh'))
        self.assertIsNone(self.warning('ledger-app'))
        self.assertEqual(title.project_states(self.root, []), [])
        self.assertIsNone(title.project_warning({'prompt': ['not', 'text']}, self.root))
        printed = io.StringIO()
        with (
            mock.patch('sys.stdin', io.StringIO('[1, 2]')),
            mock.patch('sys.argv', ['x', self.root]),
            contextlib.redirect_stdout(printed),
        ):
            title.main()
        self.assertEqual(printed.getvalue(), '')

    def test_a_repo_inside_another_repo_is_named_by_its_nearest_path(self):
        self.repo('platform', 'none')
        self.repo('platform/services/billing-api', 'outdated', marker='0.1.0', pending='0.2.0')
        os.makedirs(os.path.join(self.root, 'projects', 'platform', 'node_modules', 'dep', '.git'))
        self.assertEqual(
            title.workspace_projects(self.root),
            {'platform': ['projects/platform'], 'billing-api': ['projects/platform/services/billing-api']},
        )
        text = self.warning('see projects/platform/services/billing-api/src/app.ts')
        self.assertIn('`billing-api` (projects/platform/services/billing-api) is on workspace version 0.1.0', text)
        self.assertIn('`/normalize-projects platform/services/billing-api`', text)
        self.assertEqual(self.calls[-1][0][4:], ['projects/platform/services/billing-api'])
        text = self.warning('see projects/platform/docs/setup.md')
        self.assertIn('`platform` (projects/platform) has no AI-WORKSPACE-PROJECT marker', text)
        self.assertEqual(self.calls[-1][0][4:], ['projects/platform'])
        self.warning('billing-api and platform')
        self.assertEqual(self.calls[-1][0][4:], ['projects/platform', 'projects/platform/services/billing-api'])

    @unittest.skipIf(os.geteuid() == 0, 'root reads every folder')
    def test_a_folder_the_walk_cannot_read_is_skipped(self):
        self.repo('zeta', 'none')
        closed = os.path.join(self.root, 'projects', 'closed')
        os.makedirs(os.path.join(closed, 'inner', '.git'))
        os.chmod(closed, 0)
        try:
            self.assertEqual(title.workspace_projects(self.root), {'zeta': ['projects/zeta']})
        finally:
            os.chmod(closed, 0o755)

    def test_the_walk_is_capped(self):
        for n in range(4):
            os.makedirs(
                os.path.join(
                    self.root, 'projects', f'group-{n}', 'deeper', 'deepest', 'deeper-still', 'x', 'y', 'z', '.git'
                )
            )
        self.repo('zeta', 'none')
        self.repo('group-0/deeper/kept', 'none')
        os.makedirs(os.path.join(self.root, 'projects', '.hidden', '.git'))
        with open(os.path.join(self.root, 'projects', 'file.txt'), 'w', encoding='utf-8') as handle:
            handle.write('x')
        os.symlink(os.path.join(self.root, 'projects', 'zeta'), os.path.join(self.root, 'projects', 'link'))
        os.makedirs(os.path.join(self.root, 'custom', 'pocs', '.hidden'))
        self.assertEqual(
            title.workspace_projects(self.root), {'zeta': ['projects/zeta'], 'kept': ['projects/group-0/deeper/kept']}
        )
        with mock.patch.object(title, 'WALK_BUDGET', 2):
            self.assertEqual(title.workspace_projects(self.root), {})
        self.assertEqual(
            title.named_targets('a-1 b-1 c-1 d-1 e-1 f-1', {f'{n}-1': [f'projects/{n}-1'] for n in 'abcdef'}),
            [f'projects/{n}-1' for n in 'abcde'],
        )
        self.assertEqual(title.workspace_projects(os.path.join(self.root, 'nothing')), {})


@unittest.skipUnless(shutil.which('git') and shutil.which('bash'), 'needs git and bash')
class ProjectWarningWithTheStateScriptTests(unittest.TestCase):
    """The warning end to end, with the real scripts/aiwp-project-state.sh on real repositories."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        for folder in ('scripts/lib', 'projects', 'migrations', 'custom/pocs'):
            os.makedirs(os.path.join(self.root, folder))
        for name in ('aiwp-project-state.sh', 'lib/projects.sh'):
            shutil.copy(SCRIPTS / name, os.path.join(self.root, 'scripts', name))
        for name, text in (
            ('VERSION', '0.2.0\n'),
            ('migrations/0.1.0.md', '# 0.1.0\n'),
            ('migrations/0.2.0.md', '# 0.2.0\n'),
        ):
            with open(os.path.join(self.root, name), 'w', encoding='utf-8') as handle:
                handle.write(text)
        self.env = mock.patch.dict(os.environ, GIT_ENV)
        self.env.start()
        subprocess.run(['git', 'init', '-q', 'custom'], cwd=self.root, check=True)

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def project(self, relative, readme):
        """A repo at projects/<relative> with that README.md committed on main and developer."""
        folder = os.path.join(self.root, 'projects', relative)
        os.makedirs(folder)
        with open(os.path.join(folder, 'README.md'), 'w', encoding='utf-8') as handle:
            handle.write(readme)
        for argv in (
            ['init', '-q', '-b', 'main'],
            ['add', '-A'],
            ['commit', '-q', '-m', 'base'],
            ['switch', '-q', '-c', 'developer'],
        ):
            subprocess.run(['git', *argv], cwd=folder, check=True, capture_output=True)

    def test_states_from_the_real_script(self):
        self.project('billing-api', '# billing\n')
        self.project('acme/shop-web', MARK.format('0.1.0') + '\n# shop\n')
        self.project('done', MARK.format('0.2.0') + '\n')
        self.project('claude-cli-agents-workspace', '# product\n')
        text = title.project_warning(
            {'prompt': 'billing-api, shop-web, done and claude-cli-agents-workspace'}, self.root
        )
        self.assertIn('`billing-api` (projects/billing-api) has no AI-WORKSPACE-PROJECT marker', text)
        self.assertIn('`shop-web` (projects/acme/shop-web) is on workspace version 0.1.0', text)
        self.assertIn('with the migrations 0.2.0 pending', text)
        self.assertNotIn('`done`', text)
        self.assertNotIn('claude-cli-agents-workspace', text)
        self.assertNotIn('Hotfix pending', text)
        self.assertNotIn('Way down pending', text)

    def test_a_way_down_from_the_real_script(self):
        """A fix on qa not in developer: the way-down note when the real script gives the twelfth field (down), and
        never the old hotfix note."""
        self.project('done', MARK.format('0.2.0') + '\n')
        folder = os.path.join(self.root, 'projects', 'done')
        for argv in (
            ['switch', '-q', '-c', 'qa', 'main'],
            ['commit', '-q', '--allow-empty', '-m', 'a fix on qa'],
            ['switch', '-q', 'developer'],
        ):
            subprocess.run(['git', *argv], cwd=folder, check=True, capture_output=True)
        row = subprocess.run(
            ['bash', os.path.join(self.root, 'scripts', 'aiwp-project-state.sh'), '--porcelain', 'done'],
            cwd=self.root, capture_output=True, text=True, check=False,
        ).stdout.rstrip('\n').split('\t')  # fmt: skip
        text = title.project_warning({'prompt': 'change projects/done/app.py'}, self.root)
        self.assertNotIn('Hotfix pending', text or '')
        if row[11:12] == ['yes']:
            self.assertIn('`done` (projects/done) has a way down pending', text)
        else:
            self.assertIsNone(text)
        subprocess.run(['git', 'merge', '-q', '--no-edit', 'qa'], cwd=folder, check=True, capture_output=True)
        self.assertIsNone(title.project_warning({'prompt': 'change projects/done/app.py'}, self.root))

    def test_a_descent_tag_ends_the_way_down_note(self):
        """AC-8 (BR-8 of bugfix-flow) through the real scripts: a fix on qa (v0.2.1-rc.1) not in developer and no
        descent tag: the way-down note, naming bugfix regularize; down/v0.2.1-rc.1 on developer: no note, though qa is
        still not in developer (never by content)."""
        for name in ('git-flow.py', 'git-flow.json'):
            shutil.copy(SCRIPTS / name, os.path.join(self.root, 'scripts', name))
        self.project('done', MARK.format('0.2.0') + '\n')
        folder = os.path.join(self.root, 'projects', 'done')
        for argv in (
            ['switch', '-q', '-c', 'qa', 'main'],
            ['commit', '-q', '--allow-empty', '-m', 'a fix on qa'],
            ['tag', '-a', '-m', 'v0.2.1-rc.1: a patch of v0.2.0-rc.1', 'v0.2.1-rc.1'],
            ['switch', '-q', 'developer'],
        ):
            subprocess.run(['git', *argv], cwd=folder, check=True, capture_output=True)
        text = title.project_warning({'prompt': 'change projects/done/app.py'}, self.root)
        self.assertIn('`done` (projects/done) has a way down pending', text)
        self.assertIn('bash scripts/aiwp-cmds.sh bugfix regularize', text)
        subprocess.run(['git', 'tag', '-a', '-m', 'down/v0.2.1-rc.1: regularized', 'down/v0.2.1-rc.1', 'developer'],
                       cwd=folder, check=True, capture_output=True)  # fmt: skip
        self.assertIsNone(title.project_warning({'prompt': 'change projects/done/app.py'}, self.root))


if __name__ == '__main__':
    unittest.main()
