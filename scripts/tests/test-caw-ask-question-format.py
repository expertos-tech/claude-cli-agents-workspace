"""Scenarios of scripts/caw-ask-question-format.py: the once-per-clone choice of root or global for the question format
check, and a refusal that names /caw-question.

Each scenario builds a throwaway tree (a repository root with CLAUDE.md and scripts/caw-work.sh, the product hook, its
settings and the guard-bash.py and guard_flow.py that scripts/lib/caw_common.py reads, copied from this tree, and for
some a work clone under .work/clones/) and a throwaway user config folder; the real user settings and the real
.claude/ of this repository are never written. It also checks, read only, that .claude/settings.json of this
repository registers the context and the check, and no reminder.

Usage: python3 -I -B scripts/tests/test-caw-ask-question-format.py [-v] [<TestClass.test_name>]
Exit codes: 0 every scenario passed; 1 one failed.
"""

import contextlib
import importlib.util
import io
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
SCRIPT = HERE.parent / 'caw-ask-question-format.py'
PRODUCT = REPO / 'workspace' / 'scripts' / 'ask-question-format.py'
# What the script reads besides the product hook: the shared helper, the product guard it loads, the product settings.
SUPPORT = (
    'scripts/lib/caw_common.py',
    'workspace/scripts/guard-bash.py',
    'workspace/scripts/guard_flow.py',
    'workspace/rules/agents/settings.json',
)
SPEC = importlib.util.spec_from_file_location('caw_ask_question_format', SCRIPT)
caw = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(caw)

BAD_QUESTION = {'questions': [{'question': 'Go on?', 'header': 'X', 'options': [{'label': 'A'}, {'label': 'B'}]}]}


class Scenario(unittest.TestCase):
    """A throwaway repository root, its user config folder and a private temp folder for the hook's claims."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.root = base / 'repo'
        (self.root / 'workspace' / 'scripts').mkdir(parents=True)
        (self.root / 'scripts').mkdir()
        (self.root / '.claude').mkdir()
        (self.root / 'CLAUDE.md').write_text('# root\n', encoding='utf-8')
        shutil.copy(PRODUCT, self.root / 'workspace' / 'scripts' / 'ask-question-format.py')
        shutil.copy(SCRIPT, self.root / 'scripts' / 'caw-ask-question-format.py')
        (self.root / 'scripts' / 'caw-work.sh').write_text('# the marker of a main root\n', encoding='utf-8')
        for rel in SUPPORT:
            (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(REPO / rel, self.root / rel)
        self.config = base / 'config'
        self.claims = base / 'claims'
        self.claims.mkdir()
        self.env = {'HOME': str(base / 'home'), 'CLAUDE_CONFIG_DIR': str(self.config), 'TMPDIR': str(self.claims)}

    def tearDown(self):
        self.tmp.cleanup()

    def run_script(self, *args, stdin='', root=None):
        """Runs the script copy of <root> (default: the throwaway root) as a process; returns the completed run."""
        script = (root or self.root) / 'scripts' / 'caw-ask-question-format.py'
        return subprocess.run(
            [sys.executable, '-I', '-B', str(script), *args],
            input=stdin,
            capture_output=True,
            text=True,
            env={**self.env, 'PATH': os.environ.get('PATH', '')},
            check=False,
        )

    def hook(self, mode, data, root=None):
        """Runs a hook mode with <data> as the hook JSON; returns the parsed output or None."""
        done = self.run_script(mode, stdin=json.dumps(data), root=root)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stderr, '')
        return json.loads(done.stdout) if done.stdout.strip() else None

    def settings(self):
        """The throwaway user settings as a dict."""
        return json.loads((self.config / 'settings.json').read_text(encoding='utf-8'))


class NoChoiceTests(Scenario):
    """AC-5: with no choice recorded, the first session asks root or global before anything else."""

    def test_context_asks_first_through_the_skill(self):
        out = self.hook('context', {'session_id': 's', 'source': 'startup'})
        text = out['hookSpecificOutput']['additionalContext']
        self.assertEqual(out['hookSpecificOutput']['hookEventName'], 'SessionStart')
        self.assertIn(
            'right after the preferred-language question of scripts/caw-language.py when that one is asked, otherwise '
            'first, before anything else',
            text,
        )
        self.assertIn('- Root:', text)
        self.assertIn('- Global:', text)
        self.assertIn('set root', text)
        self.assertIn('.claude/ask-question-format.local', text)
        self.assertIn('ask it through /caw-question, as a decision', text)
        self.assertNotIn('Problem identified', text)
        self.assertNotIn('three registrations', text)
        self.assertNotIn('Rules:', text)

    def test_remind_and_check_are_quiet(self):
        self.assertIsNone(self.hook('remind', {'session_id': 's', 'prompt': 'hi'}))
        self.assertIsNone(self.hook('check', {'session_id': 's', 'tool_input': BAD_QUESTION}))

    def test_unknown_value_or_link_counts_as_no_choice(self):
        choice = self.root / '.claude' / 'ask-question-format.local'
        choice.write_text('everywhere\n', encoding='utf-8')
        self.assertIsNotNone(self.hook('context', {'source': 'startup'}))
        choice.unlink()
        target = self.root / 'elsewhere'
        target.write_text('root\n', encoding='utf-8')
        choice.symlink_to(target)
        self.assertIsNotNone(self.hook('context', {'source': 'startup'}))


class RootTests(Scenario):
    """AC-5 with root: recorded, never asked again, and the product check acts at the root, naming /caw-question;
    context and remind add nothing (question-skill BR-3, AC-3)."""

    def test_set_root_then_the_product_hook_acts(self):
        done = self.run_script('set', 'root')
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn('choice: root', done.stdout)
        self.assertEqual((self.root / '.claude' / 'ask-question-format.local').read_text(encoding='utf-8'), 'root\n')
        self.assertFalse(self.config.exists())
        self.assertIsNone(self.hook('context', {'session_id': 's', 'source': 'startup'}))
        self.assertIsNone(self.hook('remind', {'session_id': 's', 'prompt': 'hi'}))
        check = self.hook('check', {'session_id': 's', 'tool_use_id': 't', 'tool_input': BAD_QUESTION})
        self.assertEqual(check['hookSpecificOutput']['permissionDecision'], 'deny')
        reason = check['hookSpecificOutput']['permissionDecisionReason']
        self.assertIn('Ask again through /caw-question, which builds each question in its model', reason)
        self.assertNotIn('/question,', reason)

    def test_work_clone_reads_and_writes_the_main_root(self):
        clone = self.root / '.work' / 'clones' / '2026-12-04-some-work' / 'claude-cli-agents-workspace'
        shutil.copytree(self.root / 'workspace', clone / 'workspace')
        shutil.copytree(self.root / 'scripts', clone / 'scripts')
        (clone / '.claude').mkdir()
        self.assertIn('has not chosen', json.dumps(self.hook('context', {'source': 'startup'}, root=clone)))
        self.assertEqual(self.run_script('set', 'root', root=clone).returncode, 0)
        self.assertTrue((self.root / '.claude' / 'ask-question-format.local').is_file())
        self.assertFalse((clone / '.claude' / 'ask-question-format.local').exists())
        self.assertIsNone(self.hook('context', {'session_id': 'c', 'source': 'startup'}, root=clone))
        out = self.hook('check', {'session_id': 'c', 'tool_use_id': 'c', 'tool_input': BAD_QUESTION}, root=clone)
        self.assertIn('/caw-question', out['hookSpecificOutput']['permissionDecisionReason'])

    def test_a_folder_of_another_shape_keeps_its_own_choice(self):
        """T-7: a clone whose work name is off the product's pattern, or whose main root lacks scripts/caw-work.sh, is
        no work clone: its own .claude/ holds the choice."""
        for work, marker in (('some-work', True), ('2026-12-04-some-work', False)):
            clone = self.root / '.work' / 'clones' / work / 'claude-cli-agents-workspace'
            shutil.copytree(self.root / 'workspace', clone / 'workspace', dirs_exist_ok=True)
            shutil.copytree(self.root / 'scripts', clone / 'scripts', dirs_exist_ok=True)
            (clone / '.claude').mkdir(exist_ok=True)
            if not marker:
                (self.root / 'scripts' / 'caw-work.sh').unlink()
            self.assertEqual(self.run_script('set', 'root', root=clone).returncode, 0)
            self.assertTrue((clone / '.claude' / 'ask-question-format.local').is_file(), work)
            self.assertFalse((self.root / '.claude' / 'ask-question-format.local').exists(), work)

    def test_show(self):
        self.assertIn('choice: none', self.run_script('show').stdout)
        self.run_script('set', 'root')
        self.assertIn('choice: root', self.run_script('show').stdout)

    def test_root_notes_a_global_copy(self):
        (self.config / 'hooks').mkdir(parents=True)
        (self.config / 'hooks' / 'ask-question-format.py').write_text('# old\n', encoding='utf-8')
        self.assertIn('also runs from the user settings', self.run_script('set', 'root').stdout)


class GlobalTests(Scenario):
    """AC-5 with global: the copy and its registration of the check in the user settings, every other key kept; quiet
    at the root; AC-6: both scopes, each refusal once."""

    def test_set_global_installs_and_keeps_other_settings(self):
        self.config.mkdir()
        other = {
            'model': 'opus',
            'env': {'A': '1'},
            'hooks': {'Stop': [{'hooks': [{'type': 'command', 'command': 'echo stop'}]}]},
        }
        (self.config / 'settings.json').write_text(json.dumps(other), encoding='utf-8')
        os.chmod(self.config / 'settings.json', 0o640)
        done = self.run_script('set', 'global')
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn('choice: global', done.stdout)
        copy = self.config / 'hooks' / 'ask-question-format.py'
        self.assertEqual(copy.read_bytes(), PRODUCT.read_bytes())
        data = self.settings()
        self.assertEqual(data['model'], 'opus')
        self.assertEqual(data['env'], {'A': '1'})
        self.assertEqual(data['hooks']['Stop'], other['hooks']['Stop'])
        self.assertEqual(sorted(data['hooks']), ['PreToolUse', 'Stop'])
        self.assertEqual(data['hooks']['PreToolUse'][0]['hooks'][0]['command'], caw.GLOBAL_COMMAND + 'check')
        self.assertEqual(data['hooks']['PreToolUse'][0]['matcher'], 'AskUserQuestion')
        self.assertEqual(stat.S_IMODE(os.stat(self.config / 'settings.json').st_mode), 0o640)
        backup = self.config / 'settings.json.bak.ask-question-format'
        self.assertEqual(json.loads(backup.read_text(encoding='utf-8')), other)

    def test_registrations_follow_the_product_settings(self):
        """T-14 of maintainer-layer-conflicts: the events, matchers, modes and timeouts are those of the product's
        workspace/rules/agents/settings.json; only the command's path is the copy's. Settings with no registration
        refuse before anything is written."""
        settings = self.root / 'workspace' / 'rules' / 'agents' / 'settings.json'
        data = json.loads(settings.read_text(encoding='utf-8'))
        for entry in data['hooks']['PreToolUse']:
            for hook in entry['hooks']:
                if 'ask-question-format.py' in hook['command']:
                    entry['matcher'] = 'AskUserQuestion|Other'
                    hook['timeout'] = 7
        settings.write_text(json.dumps(data), encoding='utf-8')
        self.assertEqual(self.run_script('set', 'global').returncode, 0)
        check = self.settings()['hooks']['PreToolUse'][0]
        self.assertEqual(check['matcher'], 'AskUserQuestion|Other')
        self.assertEqual(check['hooks'][0]['timeout'], 7)
        self.assertEqual(check['hooks'][0]['command'], caw.GLOBAL_COMMAND + 'check')
        self.assertEqual(list(self.settings()['hooks']), ['PreToolUse'])
        self.assertNotIn('run-cached', json.dumps(self.settings()))
        settings.write_text('{"hooks": {}}', encoding='utf-8')
        shutil.rmtree(self.config)
        (self.root / '.claude' / 'ask-question-format.local').unlink()
        done = self.run_script('set', 'global')
        self.assertEqual(done.returncode, 1)
        self.assertIn('registers no ask-question-format.py', done.stderr)
        self.assertFalse(self.config.exists())
        self.assertFalse((self.root / '.claude' / 'ask-question-format.local').exists())

    def test_global_is_idempotent_and_keeps_an_existing_registration(self):
        """An older version's registrations (context, remind) are kept, and the updated copy is quiet for them."""
        self.config.mkdir()
        mine = 'python3 -I "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/hooks/ask-question-format.py"'
        existing = {
            'hooks': {
                'SessionStart': [{'hooks': [{'command': caw.GLOBAL_COMMAND + 'context'}]}],
                'UserPromptSubmit': [{'hooks': [{'command': caw.GLOBAL_COMMAND + 'remind'}]}],
                'PreToolUse': [{'matcher': 'AskUserQuestion', 'hooks': [{'command': mine}]}],
            }
        }
        (self.config / 'settings.json').write_text(json.dumps(existing), encoding='utf-8')
        first = self.run_script('set', 'global')
        self.assertIn('already registered', first.stdout)
        once = self.settings()
        self.assertEqual(once, existing)
        copy = self.config / 'hooks' / 'ask-question-format.py'
        for mode, data in (('context', {'session_id': 'o', 'source': 'startup'}), ('remind', {'prompt': 'hi'})):
            done = subprocess.run(
                [sys.executable, '-I', '-B', str(copy), mode],
                input=json.dumps(data),
                capture_output=True,
                text=True,
                env={**self.env, 'PATH': os.environ.get('PATH', '')},
                check=False,
            )
            self.assertEqual((done.returncode, done.stdout, done.stderr), (0, '', ''), mode)
        second = self.run_script('set', 'global')
        self.assertIn('already registered', second.stdout)
        self.assertIn('up to date', second.stdout)
        self.assertEqual(self.settings(), once)

    def test_a_different_hook_is_kept_once(self):
        (self.config / 'hooks').mkdir(parents=True)
        mine = self.config / 'hooks' / 'ask-question-format.py'
        mine.write_text('# the owner reference\n', encoding='utf-8')
        done = self.run_script('set', 'global')
        self.assertIn('kept the previous copy', done.stdout)
        backup = self.config / 'hooks' / 'ask-question-format.py.bak'
        self.assertEqual(backup.read_text(encoding='utf-8'), '# the owner reference\n')
        self.assertEqual(mine.read_bytes(), PRODUCT.read_bytes())
        mine.write_text('# changed again\n', encoding='utf-8')
        self.run_script('set', 'global')
        self.assertEqual(backup.read_text(encoding='utf-8'), '# the owner reference\n')

    def test_no_settings_file_is_created(self):
        self.assertEqual(self.run_script('set', 'global').returncode, 0)
        self.assertEqual(list(self.settings()['hooks']), ['PreToolUse'])
        self.assertFalse((self.config / 'settings.json.bak.ask-question-format').exists())

    def test_malformed_settings_refused_and_nothing_recorded(self):
        self.config.mkdir()
        (self.config / 'settings.json').write_text('{not json', encoding='utf-8')
        done = self.run_script('set', 'global')
        self.assertEqual(done.returncode, 1)
        self.assertIn('nothing recorded', done.stderr)
        self.assertEqual((self.config / 'settings.json').read_text(encoding='utf-8'), '{not json')
        self.assertFalse((self.root / '.claude' / 'ask-question-format.local').exists())
        for bad in ('[]', '{"hooks": []}', '{"hooks": {"PreToolUse": {}}}'):
            (self.config / 'settings.json').write_text(bad, encoding='utf-8')
            self.assertEqual(self.run_script('set', 'global').returncode, 1, bad)

    def test_global_root_is_quiet_and_warns_when_the_copy_is_gone(self):
        self.run_script('set', 'global')
        self.assertIsNone(self.hook('context', {'session_id': 's', 'source': 'startup'}))
        self.assertIsNone(self.hook('check', {'session_id': 's', 'tool_input': BAD_QUESTION}))
        (self.config / 'hooks' / 'ask-question-format.py').unlink()
        out = self.hook('context', {'session_id': 's', 'source': 'resume'})
        self.assertIn('is missing', out['hookSpecificOutput']['additionalContext'])

    def test_global_root_says_when_the_copy_is_outdated(self):
        self.run_script('set', 'global')
        copy = self.config / 'hooks' / 'ask-question-format.py'
        self.assertEqual(copy.read_bytes(), PRODUCT.read_bytes())
        self.assertIsNone(self.hook('context', {'session_id': 's', 'source': 'startup'}))
        copy.write_bytes(PRODUCT.read_bytes() + b'# an older version\n')
        out = self.hook('context', {'session_id': 's', 'source': 'resume'})
        text = out['hookSpecificOutput']['additionalContext']
        self.assertIn('the global copy is outdated', text)
        self.assertIn('set global` updates it', text)
        self.assertIsNone(self.hook('remind', {'session_id': 's', 'prompt': 'hi'}))
        self.assertEqual(self.run_script('set', 'global').returncode, 0)
        self.assertIsNone(self.hook('context', {'session_id': 's', 'source': 'clear'}))

    def test_both_scopes_each_refusal_once(self):
        self.run_script('set', 'global')
        (self.root / '.claude' / 'ask-question-format.local').write_text('root\n', encoding='utf-8')
        copy = self.config / 'hooks' / 'ask-question-format.py'
        events = [
            ('context', {'session_id': 'two', 'source': 'startup'}),
            ('remind', {'session_id': 'two', 'prompt': 'hi'}),
            ('check', {'session_id': 'two', 'tool_use_id': 'u1', 'tool_input': BAD_QUESTION}),
        ]
        for mode, data in events:
            outputs = [self.hook(mode, data)]
            done = subprocess.run(
                [sys.executable, '-I', '-B', str(copy), mode],
                input=json.dumps(data),
                capture_output=True,
                text=True,
                env={**self.env, 'PATH': os.environ.get('PATH', '')},
                check=False,
            )
            outputs.append(json.loads(done.stdout) if done.stdout.strip() else None)
            self.assertEqual(sum(o is not None for o in outputs), 1 if mode == 'check' else 0, mode)


class UsageAndFailureTests(Scenario):
    """Usage errors, and a hook that never breaks a session."""

    def test_usage(self):
        self.assertEqual(self.run_script().returncode, 2)
        self.assertEqual(self.run_script('set', 'nowhere').returncode, 2)
        self.assertEqual(self.run_script('nope').returncode, 2)
        done = self.run_script('--help')
        self.assertEqual(done.returncode, 0)
        self.assertIn('set root|global', done.stdout)

    def test_the_wrapper_builds_nothing(self):
        """question-skill AC-4: /caw-question runs the product's build; the wrapper has no build and no model text of
        its own, so the same spec gives the same text as /question."""
        self.assertEqual(self.run_script('build', stdin='{}').returncode, 2)
        self.assertFalse(hasattr(caw, 'build'))
        source = SCRIPT.read_text(encoding='utf-8')
        for text in ('Problem identified', 'Recommendation', 'RESULT_WORDS', 'TITLES_BY_LANGUAGE', 'def fit'):
            self.assertNotIn(text, source)

    def test_missing_product_hook_is_silent(self):
        (self.root / 'workspace' / 'scripts' / 'ask-question-format.py').unlink()
        self.assertIsNone(self.hook('context', {'source': 'startup'}))
        self.run_script('set', 'root')
        self.assertIsNone(self.hook('check', {'tool_input': BAD_QUESTION}))

    def test_no_home_nor_config(self):
        out = io.StringIO()
        with contextlib.redirect_stderr(io.StringIO()) as err:
            code = caw.main(['set', 'global'], environ={}, root=str(self.root), out=out)
        self.assertEqual(code, 1)
        self.assertIn('neither CLAUDE_CONFIG_DIR nor HOME', err.getvalue())
        self.assertIsNone(caw.config_dir({}))
        self.assertEqual(caw.config_dir({'HOME': '/h'}), os.path.join('/h', '.claude'))

    def test_global_missing_without_config(self):
        (self.root / '.claude' / 'ask-question-format.local').write_text('global\n', encoding='utf-8')
        out = io.StringIO()
        with mock.patch.object(sys, 'stdin', io.StringIO('{}')), contextlib.redirect_stdout(out):
            self.assertEqual(caw.main(['context'], environ={}, root=str(self.root)), 0)
        self.assertIn('is missing', out.getvalue())


class RegistrationTests(unittest.TestCase):
    """This repository's .claude/settings.json registers the context and the check, and no reminder (read only)."""

    def test_registered(self):
        hooks = json.loads((REPO / '.claude' / 'settings.json').read_text(encoding='utf-8'))['hooks']
        script = (
            '"$CLAUDE_PROJECT_DIR/workspace/scripts/run-cached.py" "$CLAUDE_PROJECT_DIR" '
            '"$CLAUDE_PROJECT_DIR/scripts/caw-ask-question-format.py"'
        )

        def commands(event, matcher):
            """The commands registered for <event> with <matcher> (None: any)."""
            return [
                h['command']
                for e in hooks.get(event, [])
                if matcher is None or e.get('matcher') == matcher
                for h in e['hooks']
            ]

        self.assertIn(f'python3 -I -B {script} context', commands('SessionStart', 'startup|resume|clear|compact|fork'))
        self.assertFalse([c for c in commands('UserPromptSubmit', None) if 'caw-ask-question-format.py' in c])
        self.assertIn(f'python3 -I -B {script} check', commands('PreToolUse', 'AskUserQuestion'))

    def test_choice_file_is_ignored(self):
        lines = (REPO / '.gitignore').read_text(encoding='utf-8').splitlines()
        self.assertIn('/.claude/ask-question-format.local', lines)


if __name__ == '__main__':
    unittest.main()
