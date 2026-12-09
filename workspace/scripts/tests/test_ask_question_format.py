"""Unit tests of scripts/ask-question-format.py (the hook that keeps every AskUserQuestion in the decision format)."""

import contextlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

MODULE_PATH = Path(__file__).resolve().parent.parent / 'ask-question-format.py'
SETTINGS_PATH = Path(__file__).resolve().parent.parent.parent / 'rules' / 'agents' / 'settings.json'
SPEC = importlib.util.spec_from_file_location('ask_question_format', MODULE_PATH)
hook = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(hook)

ENGLISH = """The checkout of billing-api is behind its remote.

Problem identified:
The work branch misses two commits of developer.

Example:
git log shows developer at 3cab740 and the branch at d819749.

Alternatives:
Merge developer: merge developer into the branch now.
Result: the tests run on the current base; one merge commit more.

Go on: keep the branch as it is.
Result: no merge now; the gate merges later and may fail there.

Recommendation:
Merge developer, because the tests then see 3cab740.

Decision:
Merge developer into the branch now?"""

PORTUGUESE = """**Problema identificado:**
O ramo de trabalho não tem dois commits de developer.

**Exemplo:**
git log mostra developer em 3cab740 e o ramo em d819749.

**Alternativas:**
Mesclar developer: mesclar developer no ramo agora.
Resultado: os testes rodam na base atual; um commit de merge a mais.

Seguir: manter o ramo como está.
Resultado: nada agora; o gate mescla depois e pode falhar.

**Recomendação:**
Mesclar developer, porque os testes então veem 3cab740.

**Decisão:**
Mesclar developer no ramo agora?"""

SPANISH = """## Problema identificado
La rama de trabajo no tiene dos commits de developer.

## Ejemplo
git log muestra developer en 3cab740 y la rama en d819749.

## Alternativas
Fusionar developer: fusionar developer en la rama ahora.
Resultado: las pruebas corren sobre la base actual.

Seguir: dejar la rama como está.
Resultado: nada ahora; el gate fusiona después.

## Recomendación
Fusionar developer, porque las pruebas ven 3cab740.

## Decisión
¿Fusionar developer en la rama ahora?"""


# The options of each sample: the recommended one first, its label the name the Recommendation starts with.
OPTIONS = {
    'en': [{'label': 'Merge developer (Recommended)'}, {'label': 'Go on'}],
    'pt': [{'label': 'Mesclar developer (Recommended)'}, {'label': 'Seguir'}],
    'es': [{'label': 'Fusionar Developer (recommended)'}, {'label': 'Seguir'}],
}


def question(text, options=None, **extra):
    """One question of AskUserQuestion with the options of the English sample unless others are given."""
    return {'question': text, 'header': 'Branch', 'options': options or OPTIONS['en'], **extra}


def run(mode, data):
    """Runs main() with data as stdin; returns (exit code, parsed stdout or None)."""
    stdin = data if isinstance(data, str) else json.dumps(data)
    out = io.StringIO()
    with mock.patch.object(sys, 'stdin', io.StringIO(stdin)), contextlib.redirect_stdout(out):
        code = hook.main(['ask-question-format.py', mode])
    text = out.getvalue().strip()
    return code, (json.loads(text) if text else None)


class Base(unittest.TestCase):
    """A private temp folder for the claims of each test."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.patch = mock.patch.object(hook.tempfile, 'gettempdir', return_value=self.tmp.name)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.tmp.cleanup()

    def ask(self, *questions, session='s1', tool_use_id='t1'):
        """The PreToolUse input of one AskUserQuestion call."""
        return {
            'session_id': session,
            'tool_use_id': tool_use_id,
            'tool_name': 'AskUserQuestion',
            'tool_input': {'questions': list(questions)},
        }


class FormatTests(Base):
    """AC-2: what is refused, and that the format passes in three languages."""

    def test_format_passes_in_english_portuguese_spanish(self):
        for text, lang in ((ENGLISH, 'en'), (PORTUGUESE, 'pt'), (SPANISH, 'es')):
            self.assertIsNone(hook.problems(text), text[:40])
            self.assertIsNone(hook.option_problems(text, OPTIONS[lang]), lang)
            self.assertEqual(run('check', self.ask(question(text, OPTIONS[lang]), tool_use_id=lang)), (0, None))

    def test_first_option_must_be_recommended(self):
        for options in ([{'label': 'Merge developer'}, {'label': 'Go on (Recommended)'}], [], None):
            asked = {'question': ENGLISH, 'header': 'Branch', 'options': options}
            out = run('check', self.ask(asked, tool_use_id=str(options)))[1]
            reason = out['hookSpecificOutput']['permissionDecisionReason']
            self.assertIn('question 1 (Branch): the first option is not the recommended one', reason)

    def test_recommendation_must_start_with_the_first_option(self):
        options = [{'label': 'Go on (Recommended)'}, {'label': 'Merge developer'}]
        self.assertIn('does not start with the first option\'s name "Go on"', hook.option_problems(ENGLISH, options))
        out = run('check', self.ask(question(ENGLISH, options)))[1]
        self.assertIn('the Recommendation does not start', out['hookSpecificOutput']['permissionDecisionReason'])
        bold = ENGLISH.replace('Merge developer, because', '**Merge developer**, because')
        self.assertIsNone(hook.option_problems(bold, OPTIONS['en']))
        self.assertIsNotNone(hook.option_problems(ENGLISH, [{'label': '(Recommended)'}, {'label': 'B'}]))

    def test_format_and_option_problems_are_both_named(self):
        out = run('check', self.ask(question('Go on?', [{'label': 'A'}, {'label': 'B'}])))[1]
        reason = out['hookSpecificOutput']['permissionDecisionReason']
        self.assertIn('question 1 (Branch): missing titles', reason)
        self.assertIn('; the first option is not the recommended one', reason)

    def test_one_context_line_at_most(self):
        two = 'First line of context.\n' + ENGLISH
        self.assertEqual(
            hook.problems(two), 'more than one line before Problem identified (one optional line of context allowed)'
        )
        self.assertIsNone(hook.problems('\n\n' + ENGLISH))

    def test_without_context_line_passes(self):
        self.assertIsNone(hook.problems(ENGLISH.split('\n', 2)[2]))

    def test_missing_title_is_named(self):
        text = ENGLISH.replace('Example:\n', 'Sample:\n')
        self.assertIn('missing titles', hook.problems(text))
        self.assertIn('Example', hook.problems(text))

    def test_numbered_title_is_missing(self):
        self.assertIn(
            'Problem identified', hook.problems(ENGLISH.replace('Problem identified:', '1. Problem identified:'))
        )

    def test_out_of_order(self):
        text = (
            ENGLISH.replace('Recommendation:', 'XX').replace('Decision:', 'Recommendation:').replace('XX', 'Decision:')
        )
        self.assertEqual(hook.problems(text), 'the titles are out of order')

    def test_title_glued_to_previous_text(self):
        text = ENGLISH.replace('\n\nExample:', '\nExample:')
        self.assertEqual(hook.problems(text), 'no blank line before: Example')

    def test_title_with_text_on_same_line(self):
        text = ENGLISH.replace('Example:\ngit log', 'Example: git log')
        self.assertIn('missing titles', hook.problems(text))

    def test_no_text_below_title(self):
        text = ENGLISH.replace('Decision:\nMerge developer into the branch now?', 'Decision:')
        self.assertEqual(hook.problems(text), 'no text right below the title: Decision')
        text = ENGLISH.replace('Example:\ngit log', 'Example:\n\ngit log')
        self.assertEqual(hook.problems(text), 'no text right below the title: Example')

    def test_fewer_than_two_alternatives(self):
        text = ENGLISH.replace('Result: no merge now; the gate merges later and may fail there.', 'Then nothing.')
        self.assertIn('Alternatives has 1 alternative(s)', hook.problems(text))

    def test_result_without_name_line_is_not_an_alternative(self):
        text = ENGLISH.replace('Go on: keep the branch as it is.\n', 'Result: twice\n')
        self.assertIn('Alternatives has 1', hook.problems(text))

    def test_decision_must_end_in_question_mark(self):
        text = ENGLISH.replace('branch now?', 'branch now.')
        self.assertEqual(hook.problems(text), 'the Decision does not end in "?"')
        self.assertIsNone(hook.problems(ENGLISH.replace('branch now?', 'branch now？')))

    def test_refusal_names_the_question_and_carries_the_template(self):
        code, out = run('check', self.ask(question(ENGLISH), question('Merge now?', header='Other')))
        self.assertEqual(code, 0)
        spec = out['hookSpecificOutput']
        self.assertEqual(spec['hookEventName'], 'PreToolUse')
        self.assertEqual(spec['permissionDecision'], 'deny')
        reason = spec['permissionDecisionReason']
        self.assertIn('question 2 (Other): missing titles', reason)
        self.assertNotIn('question 1', reason)
        self.assertIn(hook.TEMPLATE, reason)
        self.assertIn('Problema identificado / Ejemplo', reason)


class ExemptionTests(Base):
    """AC-3: the forms a product procedure defines are not refused."""

    def test_procedure_selections_pass(self):
        for header in ('Tools', 'Stacks', 'Round'):
            asked = question('Which ones?', multiSelect=True, header=header)
            self.assertEqual(run('check', self.ask(asked, tool_use_id=header)), (0, None), header)
        skill = MODULE_PATH.parent.parent / 'rules' / 'skills' / 'my-docker' / 'SKILL.md'
        self.assertIn('the header `Stacks`', skill.read_text(encoding='utf-8'))

    def test_link_question_of_import_workspace_passes_as_single_choice(self):
        options = [{'label': 'Bring (Recommended)'}, {'label': 'Keep'}, {'label': 'Remove'}]
        for extra in ({}, {'multiSelect': False}):
            asked = {'question': 'L-1: ../shared is not in this workspace.', 'header': 'Link', 'options': options}
            self.assertEqual(run('check', self.ask({**asked, **extra}, tool_use_id=str(extra))), (0, None), extra)
        skill = MODULE_PATH.parent.parent / 'rules' / 'skills' / 'import-workspace' / 'SKILL.md'
        self.assertIn('the header `Link`', skill.read_text(encoding='utf-8'))

    def test_other_multiselect_is_checked(self):
        for extra in ({'header': 'Pick'}, {'header': 'Tools', 'multiSelect': False}):
            asked = {**question('Which ones?'), 'multiSelect': True, **extra}
            out = run('check', self.ask(asked, tool_use_id=str(extra)))[1]
            self.assertEqual(out['hookSpecificOutput']['permissionDecision'], 'deny', extra)

    def test_assisted_box_passes(self):
        box = '╭─ ASSISTED · Start · The workspace ───\n│ What:  x\n╰─ /pilot auto turns these boxes off ──'
        options = [{'label': 'Continue', 'preview': box}, {'label': "Don't show this again", 'preview': box}]
        self.assertEqual(run('check', self.ask({'question': 'Start: the workspace', 'options': options})), (0, None))

    def test_single_select_without_box_is_checked(self):
        options = [{'label': 'Continue', 'preview': 'plain'}, {'label': 'Stop'}]
        code, out = run('check', self.ask({'question': 'Go on?', 'options': options}))
        self.assertEqual(out['hookSpecificOutput']['permissionDecision'], 'deny')


class MomentTests(Base):
    """AC-1: the template at session start and the reminder on each prompt."""

    def test_context_holds_template_and_rules(self):
        code, out = run('context', {'session_id': 's1', 'source': 'startup'})
        self.assertEqual(code, 0)
        spec = out['hookSpecificOutput']
        self.assertEqual(spec['hookEventName'], 'SessionStart')
        self.assertIn(hook.TEMPLATE, spec['additionalContext'])
        self.assertIn(hook.RULES, spec['additionalContext'])

    def test_remind_on_each_prompt(self):
        first = run('remind', {'session_id': 's1', 'prompt': 'one'})[1]
        second = run('remind', {'session_id': 's1', 'prompt': 'two'})[1]
        for out in (first, second):
            self.assertEqual(out['hookSpecificOutput']['hookEventName'], 'UserPromptSubmit')
            self.assertEqual(out['hookSpecificOutput']['additionalContext'], hook.REMINDER)


class OnceTests(Base):
    """AC-6: installed at two scopes, each moment acts once."""

    def test_second_copy_is_quiet_for_the_same_event(self):
        start = {'session_id': 's1', 'source': 'startup'}
        self.assertIsNotNone(run('context', start)[1])
        self.assertIsNone(run('context', start)[1])
        prompt = {'session_id': 's1', 'prompt': 'hi'}
        self.assertIsNotNone(run('remind', prompt)[1])
        self.assertIsNone(run('remind', prompt)[1])
        bad = self.ask(question('Go on?'))
        self.assertIsNotNone(run('check', bad)[1])
        self.assertIsNone(run('check', bad)[1])

    def test_without_tool_use_id_the_claim_stands_the_short_window(self):
        bad = self.ask(question('Go on?'))
        del bad['tool_use_id']
        self.assertIsNotNone(run('check', bad)[1])
        self.assertIsNone(run('check', bad)[1])
        folder = hook.marker_dir()
        old = time.time() - hook.CLAIM_WINDOW - 5
        for name in os.listdir(folder):
            os.utime(os.path.join(folder, name), (old, old))
        self.assertIsNotNone(run('check', bad)[1])

    def test_with_tool_use_id_the_claim_outlasts_the_window(self):
        bad = self.ask(question('Go on?'))
        self.assertIsNotNone(run('check', bad)[1])
        folder = hook.marker_dir()
        old = time.time() - hook.CLAIM_WINDOW - 5
        for name in os.listdir(folder):
            os.utime(os.path.join(folder, name), (old, old))
        self.assertIsNone(run('check', bad)[1])

    def test_new_call_and_other_session_speak(self):
        self.assertIsNotNone(run('check', self.ask(question('Go?'), tool_use_id='t1'))[1])
        self.assertIsNotNone(run('check', self.ask(question('Go?'), tool_use_id='t2'))[1])
        self.assertIsNotNone(run('check', self.ask(question('Go?'), session='s2'))[1])
        self.assertIsNotNone(run('context', {'session_id': 's1', 'source': 'startup'})[1])
        self.assertIsNotNone(run('context', {'session_id': 's1', 'source': 'compact'})[1])

    def test_passing_copy_does_not_claim(self):
        good = self.ask(question(ENGLISH))
        self.assertIsNone(run('check', good)[1])
        self.assertFalse(os.listdir(hook.marker_dir()))

    def test_stale_claim_is_taken_again(self):
        start = {'session_id': 's1', 'source': 'compact'}
        self.assertIsNotNone(run('context', start)[1])
        folder = hook.marker_dir()
        old = time.time() - hook.CLAIM_WINDOW - 5
        for name in os.listdir(folder):
            os.utime(os.path.join(folder, name), (old, old))
        self.assertIsNotNone(run('context', start)[1])
        self.assertIsNone(run('context', start)[1])

    def test_old_claims_are_pruned(self):
        folder = hook.marker_dir()
        stale = os.path.join(folder, 'old')
        Path(stale).touch()
        old = time.time() - hook.CLAIM_MAX_AGE - 5
        os.utime(stale, (old, old))
        run('context', {'session_id': 's1', 'source': 'startup'})
        self.assertFalse(os.path.exists(stale))

    def test_untrusted_folder_speaks_every_time(self):
        folder = os.path.join(self.tmp.name, f'aiwp-ask-question-format-{os.getuid()}')
        os.mkdir(folder, 0o777)
        os.chmod(folder, 0o777)
        start = {'session_id': 's1', 'source': 'startup'}
        self.assertIsNotNone(run('context', start)[1])
        self.assertIsNotNone(run('context', start)[1])

    def test_symlinked_folder_is_not_trusted(self):
        real = os.path.join(self.tmp.name, 'real')
        os.mkdir(real, 0o700)
        os.symlink(real, os.path.join(self.tmp.name, f'aiwp-ask-question-format-{os.getuid()}'))
        self.assertIsNone(hook.marker_dir())

    def test_no_session_speaks(self):
        self.assertIsNotNone(run('remind', {'prompt': 'hi'})[1])
        self.assertIsNotNone(run('remind', {'prompt': 'hi'})[1])

    def test_folder_error_speaks(self):
        with mock.patch.object(hook, 'marker_dir', side_effect=OSError('read-only')):
            self.assertTrue(hook.claim({'session_id': 's1'}, 'SessionStart', 'startup', 30))

    def test_race_lost_after_stale_rename(self):
        start = {'session_id': 's1', 'source': 'resume'}
        run('context', start)
        folder = hook.marker_dir()
        old = time.time() - hook.CLAIM_WINDOW - 5
        for name in os.listdir(folder):
            os.utime(os.path.join(folder, name), (old, old))
        real_rename = os.rename

        def other_copy_wins(src, dst):
            """The other scope renames first and claims: this one finds nothing to rename and loses the create."""
            real_rename(src, dst)
            os.unlink(dst)
            os.close(os.open(src, os.O_WRONLY | os.O_CREAT, 0o600))
            raise FileNotFoundError(src)

        with mock.patch.object(hook.os, 'rename', side_effect=other_copy_wins):
            self.assertFalse(hook.claim(start, 'SessionStart', 'resume', hook.CLAIM_WINDOW))


class FailOpenTests(Base):
    """AC-7: an input it cannot read lets the question pass."""

    def test_unreadable_input_passes(self):
        for stdin in ('', 'not json', '[1, 2]', '{"tool_input": "x"}', '{"tool_input": {"questions": "x"}}'):
            self.assertEqual(run('check', stdin), (0, None), stdin)

    def test_internal_error_passes(self):
        with mock.patch.object(hook, 'problems', side_effect=RuntimeError('boom')):
            self.assertEqual(run('check', self.ask(question('Go?'))), (0, None))

    def test_non_dict_question_is_skipped(self):
        self.assertEqual(run('check', self.ask('text')), (0, None))

    def test_help_and_usage(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(hook.main(['x', '--help']), 0)
        self.assertIn('Usage', out.getvalue())
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(hook.main(['x', 'nope']), 2)
        self.assertIn('unknown argument', err.getvalue())

    def test_default_mode_is_check(self):
        out = io.StringIO()
        with mock.patch.object(sys, 'stdin', io.StringIO(json.dumps(self.ask(question('Go?'))))):
            with contextlib.redirect_stdout(out):
                hook.main(['x'])
        self.assertIn('"deny"', out.getvalue())


class InstallTests(unittest.TestCase):
    """BR-6, AC-1: registered in the workspace's own settings, the three moments, run as a process."""

    def test_settings_register_the_three_moments(self):
        hooks = json.loads(SETTINGS_PATH.read_text(encoding='utf-8'))['hooks']

        def commands(event, matcher=None):
            """The commands of an event, with the given matcher when one is given."""
            return [
                h['command']
                for entry in hooks.get(event, [])
                if matcher is None or entry.get('matcher') == matcher
                for h in entry['hooks']
            ]

        script = (
            '"$CLAUDE_PROJECT_DIR/scripts/run-cached.py" "$CLAUDE_PROJECT_DIR" '
            '"$CLAUDE_PROJECT_DIR/scripts/ask-question-format.py"'
        )
        self.assertIn(f'python3 -I -B {script} check', commands('PreToolUse', 'AskUserQuestion'))
        self.assertIn(f'python3 -I -B {script} context', commands('SessionStart', 'startup|resume|clear|compact|fork'))
        self.assertIn(f'python3 -I -B {script} remind', commands('UserPromptSubmit'))

    def test_runs_as_a_process(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = {**os.environ, 'TMPDIR': tmp}
            data = json.dumps({'session_id': 'p1', 'tool_use_id': 'x', 'tool_input': {'questions': [question('Go?')]}})
            done = subprocess.run(
                [sys.executable, '-I', '-B', str(MODULE_PATH), 'check'],
                input=data,
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
        self.assertEqual(done.returncode, 0)
        self.assertEqual(json.loads(done.stdout)['hookSpecificOutput']['permissionDecision'], 'deny')


if __name__ == '__main__':
    unittest.main()
