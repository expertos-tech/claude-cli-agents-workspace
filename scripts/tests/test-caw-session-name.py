"""Scenarios of scripts/caw-session-name.py, the session names of the maintenance (request session-names-maintenance):
the product's naming run with this repository's profile, at the root and in a work clone, on throwaway copies (a main
root holding scripts/caw-work.sh and a clone of it under .work/clones/, each with the wrappers,
scripts/lib/caw_common.py and the product scripts they load) and a fake Claude Code registry; never the real store,
registry or settings, which it only reads (.claude/settings.json).

Usage: python3 -I -B scripts/tests/test-caw-session-name.py [-v] [<TestClass.test_name>...]
Exit: 0 every test passed; 1 a test failed; 2 usage error (unittest's).
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
FILES = (
    'scripts/caw-session-name.py',
    'scripts/caw-session-index.py',
    'scripts/lib/caw_common.py',
    'workspace/scripts/guard-bash.py',
    'workspace/scripts/guard_flow.py',
    'workspace/scripts/session-title.py',
    'workspace/scripts/session-rename.py',
    'workspace/scripts/workspace-tag.py',
)
CLONE = os.path.join('.work', 'clones', '2026-12-06-some-work', 'claude-cli-agents-workspace')
REQUEST = '# A request\n\n**Project:** claude-cli-agents-workspace\n**Session:** rq-login-sso | rq-sso-login\n'


class MaintenanceNamesTests(unittest.TestCase):
    """BR-1 to BR-8 and AC-1 to AC-4, AC-6 of session-names-maintenance, as far as a script proves them."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = os.path.realpath(self.tmp.name)
        self.main = os.path.join(base, 'main')
        self.clone = os.path.join(self.main, CLONE)
        for root in (self.main, self.clone):
            for rel in FILES:
                os.makedirs(os.path.dirname(os.path.join(root, rel)), exist_ok=True)
                shutil.copy(os.path.join(REPO, rel), os.path.join(root, rel))
            self.write(root, 'CLAUDE.md', '# CLAUDE.md\n')
        self.write(self.main, 'scripts/caw-work.sh', '# the marker of a main root (scripts/lib/caw_common.py)\n')
        self.config = os.path.join(base, 'config')
        os.makedirs(os.path.join(self.config, 'sessions'))
        self.pids = {}

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, root, rel, text):
        """Writes a file under a root."""
        path = os.path.join(root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(text)

    def session(self, session_id, name, cwd):
        """Registers a running session in the fake registry, as Claude Code keeps it (one file per live process)."""
        if session_id not in self.pids:
            process = subprocess.Popen(['sleep', '300'])
            self.addCleanup(process.wait)
            self.addCleanup(process.kill)
            self.pids[session_id] = process.pid
        info = {'pid': self.pids[session_id], 'sessionId': session_id, 'cwd': cwd, 'name': name}
        with open(os.path.join(self.config, 'sessions', f'{self.pids[session_id]}.json'), 'w', encoding='utf-8') as f:
            json.dump(info, f)

    def run_wrapper(self, root, argv, stdin='', session_id=None):
        """Runs the wrapper of a root (the main root or the clone); returns the completed process."""
        env = {key: value for key, value in os.environ.items() if key != 'CLAUDE_CODE_SESSION_ID'}
        env['CLAUDE_CONFIG_DIR'] = self.config
        if session_id:
            env['CLAUDE_CODE_SESSION_ID'] = session_id
        return subprocess.run(
            [sys.executable, '-I', '-B', os.path.join(root, 'scripts', 'caw-session-name.py'), *argv],
            input=stdin,
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )

    def fire(self, root, session_id, prompt=None, source=None, title=None):
        """Runs the hook of a root for one input; returns its JSON output, or None when it printed nothing."""
        data = {'hook_event_name': 'SessionStart', 'source': source} if source else {'prompt': prompt}
        data['session_id'] = session_id
        if title:
            data['session_title'] = title
        done = self.run_wrapper(root, ['hook'], json.dumps(data))
        self.assertEqual((done.returncode, done.stderr), (0, ''))
        return json.loads(done.stdout) if done.stdout.strip() else None

    def name(self, *args, **kwargs):
        """Returns the title one firing sets, or None."""
        output = self.fire(*args, **kwargs)
        return output['hookSpecificOutput'].get('sessionTitle') if output else None

    def stored(self, root, session_id):
        """Returns the state the store of a root keeps for a session, or None."""
        path = os.path.join(root, '.history', 'session-names', f'{session_id}.json')
        if not os.path.isfile(path):
            return None
        with open(path, encoding='utf-8') as handle:
            return json.load(handle)

    def test_root_and_clone_sessions_get_different_caw_numbers_in_one_store(self):
        """AC-1, BR-2, BR-6: a new session at the root and one in a clone are caw-NN, different, one store at the main
        root; an installed workspace's numbered session does not count as a caw- number."""
        self.session('w1', 'ai-workspace-04', '/somewhere/else')
        self.assertEqual(self.name(self.main, 'r1', source='startup'), 'caw-01')
        self.session('r1', 'caw-01', self.main)
        self.assertEqual(self.name(self.clone, 'c1', source='startup'), 'caw-02')
        self.assertEqual(self.stored(self.main, 'c1')['applied'], 'caw-02')
        self.assertIsNone(self.stored(self.clone, 'c1'))
        self.session('c1', 'caw-02', self.clone)
        self.assertEqual(self.name(self.main, 'r2', source='fork', title='caw-01'), 'caw-03')
        self.assertIsNone(self.name(self.main, 'r1', source='compact'))
        self.assertIsNone(self.name(self.main, 'r1', source='resume', title='caw-01'))
        self.assertIsNone(self.fire(self.main, 'r1-new', source='clear'))
        self.assertEqual(self.name(self.main, 'r1-new', 'hello'), 'caw-04')

    def test_only_the_caw_sessions_open_count_and_the_store_follows_a_changed_title(self):
        """AC-1, AC-4 and BR-4 of session-numbering, through the wrapper: the registry shows no caw- name, one session
        keeps an old caw-08 in the store: the new one is caw-01; that session's next prompt, its title changed, makes
        the store drop caw-08 and sets no title."""
        self.session('a', 'caw-rq-a-b', self.main)
        self.session('c', 'caw-fix-c-d', self.clone)
        self.session('x', 'claude-cli-agents-workspace-4f', self.main)
        self.write(self.main, '.history/session-names/x.json', json.dumps({'applied': 'caw-08', 'time': 1}))
        self.assertEqual(self.name(self.clone, 'n1', source='startup'), 'caw-01')
        self.assertIsNone(self.fire(self.main, 'x', 'go on', title='claude-cli-agents-workspace-4f'))
        self.assertEqual(self.stored(self.main, 'x')['applied'], 'claude-cli-agents-workspace-4f')

    def test_a_request_names_the_session_to_its_merge(self):
        """AC-2, BR-3: /caw-request gives caw-rq-<words>, done caw-rq-done-<words>, and closed --request
        caw-rq-closed-<words>, also from a session that did not run it; a request found in
        doing/, .work/requests/ and qa/."""
        self.write(self.main, 'maintainers/requests/doing/login.md', REQUEST)
        self.assertEqual(self.name(self.main, 'r1', '/caw-request login.md'), 'caw-rq-login-sso')
        self.assertEqual(self.run_wrapper(self.main, ['done'], session_id='r1').returncode, 0)
        self.assertEqual(self.name(self.main, 'r1', 'thanks', title='caw-rq-login-sso'), 'caw-rq-done-login-sso')
        expanded = '<command-name>/caw-request</command-name>\n<command-args>loose.md</command-args>'
        self.write(self.main, '.work/requests/loose.md', '# Loose\n')
        self.assertEqual(self.name(self.main, 'r2', expanded), 'caw-rq-loose')
        self.write(self.main, 'maintainers/requests/qa/login.md', REQUEST)
        done = self.run_wrapper(self.clone, ['closed', '--request', 'login.md'], session_id='c9')
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.stored(self.main, 'c9')['wanted'], 'caw-rq-closed-login-sso')
        self.write(self.clone, 'maintainers/requests/qa/other.md', '**Session:** rq-other-one | rq-other-two\n')
        done = self.run_wrapper(self.clone, ['closed', '--request', 'other.md'], session_id='c8')
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.stored(self.main, 'c8')['wanted'], 'caw-rq-closed-other-one')

    def test_a_request_typed_as_text_names_the_session_to_its_end(self):
        """AC-8 of the loose request: /caw-request <text> gives caw-rq-<words> through the wrapper, as the product's
        /request <text>; its done and closed give caw-rq-done- and caw-rq-closed- of
        those words; /request names nothing."""
        self.assertEqual(self.name(self.main, 'r1', '/caw-request The login fails on Safari'), 'caw-rq-login-fails')
        self.assertIsNone(self.stored(self.main, 'r1').get('request'))
        self.assertEqual(self.run_wrapper(self.main, ['done'], session_id='r1').returncode, 0)
        self.assertEqual(self.stored(self.main, 'r1')['wanted'], 'caw-rq-done-login-fails')
        self.assertEqual(self.run_wrapper(self.main, ['closed'], session_id='r1').returncode, 0)
        self.assertEqual(self.stored(self.main, 'r1')['wanted'], 'caw-rq-closed-login-fails')
        number = self.name(self.clone, 'c1', source='startup')
        self.assertIsNone(self.name(self.clone, 'c1', '/request The login fails on Safari', title=number))
        self.assertNotIn('kind', self.stored(self.main, 'c1') or {})

    def test_a_name_written_with_the_tag_is_read_without_it(self):
        """BR-11, BR-14 of session-name-summary-and-tag: the fixed tag caw is in front of every name of a life once,
        also when the text given holds it, and the held note names the form with it."""
        self.write(self.main, 'maintainers/requests/doing/login.md', '**Session:** caw-rq-login-sso | rq-sso-login\n')
        self.write(self.main, '.claude/workspace-tag', 'acmep\n')  # the tag of a product installation: never read here
        self.assertEqual(self.name(self.main, 'r1', '/caw-request login.md'), 'caw-rq-login-sso')
        done = self.run_wrapper(self.main, ['text', '--kind', 'plan', 'caw-plan-login'], session_id='p1')
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.stored(self.main, 'p1')['wanted'], 'caw-plan-login')
        self.session('y', 'caw-rq-login-sso', self.main)
        self.session('z', 'caw-rq-sso-login', self.clone)
        note = self.fire(self.main, 'r2', '/caw-request login.md')['hookSpecificOutput']['additionalContext']
        self.assertIn('it becomes caw-rq-<the answer>', note)

    def test_a_request_typed_as_text_asks_for_its_summary_through_the_wrapper(self):
        """AC-6 (part 1) of session-name-summary-and-tag: /caw-request <text> gives a provisional name whose context
        line names the wrapper's summary; summary through the wrapper renames it at the next firing, once."""
        output = self.fire(self.main, 'r1', '/caw-request The login fails on Safari')['hookSpecificOutput']
        self.assertEqual(output['sessionTitle'], 'caw-rq-login-fails')
        self.assertIn("python3 -I -B scripts/caw-session-name.py summary '<the words>'", output['additionalContext'])
        done = self.run_wrapper(self.clone, ['summary', 'corrigir login safari'], session_id='r1')
        self.assertEqual((done.returncode, done.stderr), (0, ''))
        self.assertEqual(self.stored(self.main, 'r1')['wanted'], 'caw-rq-corrigir-login-safari')
        self.assertEqual(self.name(self.main, 'r1', 'ok', title='caw-rq-login-fails'), 'caw-rq-corrigir-login-safari')
        self.assertEqual(self.run_wrapper(self.main, ['summary', 'outra coisa'], session_id='r1').returncode, 1)
        self.assertEqual(self.run_wrapper(self.main, ['summary', 'um'], session_id='r1').returncode, 2)

    def test_works_read_the_one_store_from_a_clone(self):
        """status-panel BR-18: works, run in a clone, gives each open work the session of its request from the one
        store of the main root, and whether it runs; read only, with no session id."""
        self.write(self.main, 'maintainers/requests/doing/login.md', REQUEST)
        self.assertEqual(self.name(self.main, 'r1', '/caw-request login.md'), 'caw-rq-login-sso')
        self.session('r1', 'caw-rq-login-sso', self.main)
        works = [{'work': '2026-12-06-login', 'request': 'maintainers/requests/doing/login.md', 'clones': []},
                 {'work': '2026-12-06-other', 'request': 'other', 'clones': []}]  # fmt: skip
        done = self.run_wrapper(self.clone, ['works', json.dumps(works)])
        self.assertEqual((done.returncode, done.stderr), (0, ''))
        self.assertEqual(json.loads(done.stdout),
                         [{**works[0], 'session': 'caw-rq-login-sso', 'running': True}, works[1]])  # fmt: skip
        self.assertIsNone(self.stored(self.clone, 'r1'))

    def test_the_request_folders_are_read_in_the_order_of_caw_request(self):
        """BR-3: /caw-request <name> reads maintainers/requests/, then doing/, .work/requests/, .work/notes/ (the
        lookup of .claude/skills/caw-request); closed --request <name> reads maintainers/requests/, doing/, then qa/."""
        places = ('maintainers/requests', 'maintainers/requests/doing', '.work/requests', '.work/notes')
        for number, place in enumerate(places):
            self.write(self.main, f'{place}/x.md', f'**Session:** rq-place-{number} | rq-other-{number}\n')
        for number, place in enumerate(places):
            self.assertEqual(self.name(self.main, f's{number}', '/caw-request x.md'), f'caw-rq-place-{number}', place)
            os.remove(os.path.join(self.main, place, 'x.md'))
        merged = ('maintainers/requests', 'maintainers/requests/doing', 'maintainers/requests/qa')
        for number, place in enumerate(merged):
            self.write(self.clone, f'{place}/y.md', f'**Session:** rq-merged-{number} | rq-merged-x{number}\n')
        for number, place in enumerate(merged):
            done = self.run_wrapper(self.clone, ['closed', '--request', 'y.md'], session_id=f'm{number}')
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(self.stored(self.main, f'm{number}')['wanted'], f'caw-rq-closed-merged-{number}', place)
            os.remove(os.path.join(self.clone, place, 'y.md'))
            # The store keeps the words a session used for y.md and wins over the files: forget it for the next.
            os.remove(os.path.join(self.main, '.history', 'session-names', f'm{number}.json'))
        self.assertEqual(self.run_wrapper(self.clone, ['closed', '--request', 'y.md'], session_id='m9').returncode, 0)
        self.assertEqual(self.stored(self.main, 'm9')['wanted'], 'caw-rq-closed-y')

    def test_bugfix_names_the_session_from_a_request_of_the_maintenance(self):
        """BR-4: /caw-bugfix main <file>.md takes the words of the request's **Session:** line, found in the
        maintenance's folders, never the description's."""
        self.write(self.main, 'maintainers/requests/doing/fix-login.md', REQUEST)
        self.assertEqual(self.name(self.main, 'r1', '/caw-bugfix main fix-login.md'), 'caw-fix-login-sso')
        self.assertEqual(self.stored(self.main, 'r1')['request'], 'fix-login.md')

    def test_a_startup_keeps_its_own_caw_number(self):
        """BR-2, as the product's BR-1: a startup of a session that already holds its caw-NN keeps it, even when a
        higher number runs."""
        self.assertEqual(self.name(self.main, 'r1', source='startup'), 'caw-01')
        self.session('x', 'caw-05', self.clone)
        self.assertEqual(self.name(self.main, 'r1', source='startup'), 'caw-01')
        self.assertEqual(self.name(self.main, 'r2', source='startup'), 'caw-06')

    def test_a_held_end_name_exits_3_and_the_held_note_names_the_wrapper(self):
        """BR-4a of session-names through the wrapper, and BR-2 of it: both suggestions held, the note names the
        maintenance's command."""
        self.write(self.main, 'maintainers/requests/login.md', REQUEST)
        self.assertEqual(self.name(self.main, 'r1', '/caw-request login.md'), 'caw-rq-login-sso')
        self.session('x', 'caw-rq-done-login-sso', self.clone)
        self.assertEqual(self.run_wrapper(self.main, ['done'], session_id='r1').returncode, 3)
        self.assertEqual(self.run_wrapper(self.main, ['done', '--suffix'], session_id='r1').returncode, 0)
        self.assertEqual(self.stored(self.main, 'r1')['wanted'], 'caw-rq-done-login-sso-02')
        self.session('y', 'caw-rq-login-sso', self.main)
        self.session('z', 'caw-rq-sso-login', self.clone)
        note = self.fire(self.main, 'r2', '/caw-request login.md')['hookSpecificOutput']['additionalContext']
        self.assertIn("`python3 -I -B scripts/caw-session-name.py text --kind rq '<the answer>'`", note)

    def test_a_plan_written_in_a_clone_names_the_session_to_its_merge(self):
        """AC-6, BR-6 of session-names-plans: text --kind plan then closed, run from a work clone, record
        caw-plan-<words> and caw-plan-closed-<words> in the main root's store, which the hook of the clone applies;
        --kind new-rq the same."""
        self.session('c1', 'caw-01', self.clone)
        done = self.run_wrapper(self.clone, ['text', '--kind', 'plan', 'login-sso'], session_id='c1')
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.stored(self.main, 'c1')['wanted'], 'caw-plan-login-sso')
        self.assertIsNone(self.stored(self.clone, 'c1'))
        self.assertEqual(self.name(self.clone, 'c1', 'ok', title='caw-01'), 'caw-plan-login-sso')
        self.session('c1', 'caw-plan-login-sso', self.clone)
        done = self.run_wrapper(self.clone, ['closed'], session_id='c1')
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.stored(self.main, 'c1')['wanted'], 'caw-plan-closed-login-sso')
        done = self.run_wrapper(self.clone, ['text', '--kind', 'new-rq', 'login-sso'], session_id='c2')
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.stored(self.main, 'c2')['wanted'], 'caw-new-rq-login-sso')
        self.assertEqual(self.run_wrapper(self.clone, ['closed'], session_id='c2').returncode, 0)
        self.assertEqual(self.stored(self.main, 'c2')['wanted'], 'caw-new-rq-closed-login-sso')

    def test_promote_and_bugfix_name_the_session(self):
        """AC-3, BR-4: /caw-promote qa is caw-release-qa, its end caw-closed-release-qa; /caw-bugfix main with a
        description is caw-fix-<words>, its board caw-fix-done-, its end caw-fix-closed-."""
        self.assertEqual(self.name(self.main, 'r1', '/caw-promote qa'), 'caw-release-qa')
        self.assertEqual(self.run_wrapper(self.main, ['closed'], session_id='r1').returncode, 0)
        self.assertEqual(self.name(self.main, 'r1', 'ok', title='caw-release-qa'), 'caw-closed-release-qa')
        text = '/caw-bugfix main The login fails on Safari'
        self.assertEqual(self.name(self.main, 'r2', text), 'caw-fix-login-fails')
        # bugfix-flow BR-14: /caw-bugfix --merge [<work>], the order that ends the fix, names nothing (the product's
        # bugfix_life): the session keeps its caw-fix-<words>.
        for prompt in ('/caw-bugfix --merge', '/caw-bugfix --merge 2026-12-14-login-fails'):
            self.assertIsNone(self.name(self.main, 'r2', prompt, title='caw-fix-login-fails'), prompt)
        self.assertEqual(self.stored(self.main, 'r2').get('applied'), 'caw-fix-login-fails')
        self.assertEqual(self.run_wrapper(self.main, ['done'], session_id='r2').returncode, 0)
        self.assertEqual(self.stored(self.main, 'r2')['wanted'], 'caw-fix-done-login-fails')
        self.assertEqual(self.run_wrapper(self.main, ['closed'], session_id='r2').returncode, 0)
        self.assertEqual(self.stored(self.main, 'r2')['wanted'], 'caw-fix-closed-login-fails')

    def test_only_the_names_run_no_order_and_no_project_warning(self):
        """AC-6, BR-8: the product's commands name nothing here, no prompt records an order, none gets a warning."""
        self.assertEqual(self.name(self.main, 'r1', source='startup'), 'caw-01')
        self.write(self.main, 'custom/requests/login.md', REQUEST)
        os.makedirs(os.path.join(self.main, 'projects', 'billing-api', '.git'))
        for prompt in ('/merge', '/promote qa', '/bugfix main the login', '/request login.md', '/caw-merge',
                       '/caw-promote', 'look at projects/billing-api and billing-api'):  # fmt: skip
            self.assertIsNone(self.fire(self.main, 'r1', prompt, title='caw-01'), prompt)
        self.assertIsNotNone(self.fire(self.main, 'r2', '/caw-promote main'))
        for root in (self.main, self.clone):
            self.assertFalse(os.path.exists(os.path.join(root, '.history', 'merge-orders')))

    def test_failures_stay_silent_and_usage_is_checked(self):
        """BR-9 of session-names: any failure of the hook leaves the name as it is, exit 0, nothing printed."""
        for stdin in ('not json', '[]', ''):
            done = self.run_wrapper(self.main, ['hook'], stdin)
            self.assertEqual((done.returncode, done.stdout, done.stderr), (0, '', ''), stdin)
        os.remove(os.path.join(self.main, 'workspace', 'scripts', 'session-rename.py'))
        start = json.dumps({'hook_event_name': 'SessionStart', 'source': 'startup', 'session_id': 'r1'})
        done = self.run_wrapper(self.main, ['hook'], start)
        self.assertEqual((done.returncode, done.stdout, done.stderr), (0, '', ''))
        self.assertEqual(self.run_wrapper(self.clone, ['done']).returncode, 1)
        self.assertEqual(self.run_wrapper(self.clone, ['nope']).returncode, 2)
        self.assertEqual(self.run_wrapper(self.clone, []).returncode, 2)
        self.assertIn('caw-release-<environment>', self.run_wrapper(self.clone, ['--help']).stdout)

    def test_the_settings_register_the_hook_and_allow_the_rename(self):
        """The root's .claude/settings.json runs the hook at every SessionStart source and at each prompt, and lets
        the skills run done, closed, text and summary with no prompt."""
        with open(os.path.join(REPO, '.claude', 'settings.json'), encoding='utf-8') as handle:
            settings = json.load(handle)
        command = (
            'python3 -I -B "$CLAUDE_PROJECT_DIR/workspace/scripts/run-cached.py" "$CLAUDE_PROJECT_DIR" '
            '"$CLAUDE_PROJECT_DIR/scripts/caw-session-name.py" hook'
        )

        def matchers(event):
            """The matchers of the groups of an event that run the hook."""
            groups = settings['hooks'][event]
            return [group.get('matcher', '') for group in groups if command in [h['command'] for h in group['hooks']]]

        self.assertEqual(set(matchers('SessionStart')[0].split('|')), {'startup', 'resume', 'clear', 'compact', 'fork'})
        self.assertEqual(matchers('UserPromptSubmit'), [''])
        allow = settings['permissions']['allow']
        for verb in ('done*', 'closed*', 'text *', 'summary *'):
            self.assertIn(f'Bash(python3 -I -B scripts/caw-session-name.py {verb})', allow)


if __name__ == '__main__':
    unittest.main()
