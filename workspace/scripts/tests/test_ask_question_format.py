"""Unit tests of scripts/ask-question-format.py (the hook that keeps every AskUserQuestion in one of five models, and
the builder of the question skill)."""

import contextlib
import importlib.util
import io
import json
import os
import re
import shutil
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


# One sample of each of the four other models, by language: (text, options, multiSelect).
SAMPLES = {
    'confirmation': {
        'en': (
            'Action:\nDelete the work clone 2026-12-14-billing-api.\n\n'
            'Effect:\nIts folder goes away; the branch stays on the remote.\n\n'
            'Confirmation:\nDelete the clone now?',
            [{'label': 'Delete (Recommended)'}, {'label': 'Keep'}],
        ),
        'pt': (
            '**Ação:**\nApagar o clone de trabalho 2026-12-14-billing-api.\n\n'
            '**Efeito:**\nA pasta some; o ramo fica no remoto.\n\n'
            '**Confirmação:**\nApagar o clone agora?',
            [{'label': 'Apagar (Recommended)'}, {'label': 'Manter'}],
        ),
        'es': (
            '## Acción\nBorrar el clon de trabajo 2026-12-14-billing-api.\n\n'
            '## Efecto\nLa carpeta desaparece; la rama queda en el remoto.\n\n'
            '## Confirmación\n¿Borrar el clon ahora?',
            [{'label': 'Borrar (recommended)'}, {'label': 'Mantener'}],
        ),
    },
    'choice': {
        'en': (
            'Context:\nbilling-api needs a database for its tests.\n\n'
            'Options:\nPostgres: the database of production.\nSQLite: a file, no container.\n\n'
            'Recommendation:\nPostgres, because the tests then match production.\n\n'
            'Choice:\nWhich database do the tests use?',
            [{'label': 'Postgres (Recommended)'}, {'label': 'SQLite'}],
        ),
        'pt': (
            'Contexto:\nbilling-api precisa de um banco para os testes.\n\n'
            'Opções:\nPostgres: o banco de produção.\nSQLite: um arquivo, sem container.\n\n'
            'Recomendação:\nPostgres, porque os testes então batem com a produção.\n\n'
            'Escolha:\nQual banco os testes usam?',
            [{'label': 'Postgres (Recommended)'}, {'label': 'SQLite'}],
        ),
        'es': (
            'Contexto:\nbilling-api necesita una base de datos para sus pruebas.\n\n'
            'Opciones:\nPostgres: la base de producción.\nSQLite: un archivo, sin contenedor.\n\n'
            'Recomendación:\nPostgres, porque las pruebas coinciden con producción.\n\n'
            'Elección:\n¿Qué base usan las pruebas?',
            [{'label': 'Postgres (Recommended)'}, {'label': 'SQLite'}],
        ),
    },
    'selection': {
        'en': (
            'Context:\nTwo repositories of acme changed since the last release.\n\n'
            'Items:\nEach repository with changes; pick those whose changelog to update.\n\n'
            'Selection:\nWhich changelogs to update?',
            [{'label': 'billing-api (Recommended)'}, {'label': 'web-app (Recommended)'}],
        ),
        'pt': (
            'Contexto:\nDois repositórios de acme mudaram desde a última versão.\n\n'
            'Itens:\nCada repositório com mudanças; marque os que terão o changelog atualizado.\n\n'
            'Seleção:\nQuais changelogs atualizar?',
            [{'label': 'billing-api'}, {'label': 'web-app'}],
        ),
        'es': (
            'Contexto:\nDos repositorios de acme cambiaron desde la última versión.\n\n'
            'Elementos:\nCada repositorio con cambios; marque los que actualizan su changelog.\n\n'
            'Selección:\n¿Qué changelogs actualizar?',
            [{'label': 'billing-api'}, {'label': 'web-app (Recommended)'}],
        ),
    },
    'information': {
        'en': (
            'Information needed:\nThe port the billing-api console listens on.\n\n'
            'Reason:\nThe stack file does not say it, and 8080 is busy.\n\n'
            'Question:\nWhich port does the console use?',
            [{'label': '8081 (Recommended)'}, {'label': '9090'}],
        ),
        'pt': (
            'Informação necessária:\nA porta em que o console de billing-api escuta.\n\n'
            'Motivo:\nO arquivo da stack não diz, e a 8080 está ocupada.\n\n'
            'Pergunta:\nQual porta o console usa?',
            [{'label': '8081 (Recommended)'}, {'label': '9090'}],
        ),
        'es': (
            'Información necesaria:\nEl puerto en que escucha la consola de billing-api.\n\n'
            'Motivo:\nEl archivo de la stack no lo dice, y el 8080 está ocupado.\n\n'
            'Pregunta:\n¿Qué puerto usa la consola?',
            [{'label': '8081 (Recommended)'}, {'label': '9090'}],
        ),
    },
}
SAMPLES['decision'] = {
    lang: (text, OPTIONS[lang]) for lang, text in (('en', ENGLISH), ('pt', PORTUGUESE), ('es', SPANISH))
}

# The run-tools selection: one question per kind, the header Tools.
RUN_TOOLS = (
    'Context:\nThe tools of this workspace, stopped or running.\n\n'
    'Items:\nEach observability tool and console; a checked one starts, an unchecked running one stops.\n\n'
    'Selection:\nWhich tools run?'
)


def asked(model, lang, **extra):
    """The AskUserQuestion question of one sample, a multiSelect for the selection model."""
    text, options = SAMPLES[model][lang]
    return {'question': text, 'header': 'Pick', 'options': options, 'multiSelect': model == 'selection', **extra}


def reason_of(out):
    """The refusal reason of a check's parsed output."""
    return out['hookSpecificOutput']['permissionDecisionReason']


class ModelTests(Base):
    """BR-1, BR-2, AC-1: the five models are recognized and pass in three languages; a text of no model is refused."""

    def test_five_models_pass_in_three_languages(self):
        for model in hook.MODELS:
            for lang in ('en', 'pt', 'es'):
                one = asked(model['name'], lang)
                text = one['question']
                where = f'{model["name"]}/{lang}'
                self.assertIs(hook.recognize(hook.normalize(text).split('\n')), model, where)
                self.assertIsNone(hook.problems(text, one['multiSelect']), where)
                self.assertIsNone(hook.option_problems(text, one['options']), where)
                self.assertEqual(run('check', self.ask(one, tool_use_id=where)), (0, None), where)

    def test_text_of_no_model_is_refused_with_the_decision_template(self):
        out = run('check', self.ask(question('Merge developer into the branch now?')))[1]
        reason = reason_of(out)
        self.assertIn('question 1 (Branch): missing titles', reason)
        self.assertIn(
            'the text fits no question model (decision, confirmation, choice, selection, information)', reason
        )
        self.assertIn(hook.TEMPLATE, reason)
        for other in (hook.CONFIRMATION_TEMPLATE, hook.CHOICE_TEMPLATE, hook.SELECTION_TEMPLATE):
            self.assertNotIn(other, reason)
        self.assertNotIn(hook.INFORMATION_TEMPLATE, reason)

    def test_titles_of_every_model_are_unique_at_the_end(self):
        last = [model['sections'][-1]['regex'] for model in hook.MODELS]
        for model in hook.MODELS:
            mine = model['sections'][-1]['regex']
            for language_name in model['sections'][-1]['names']:
                line = hook.normalize(language_name + ':')
                self.assertEqual([rx is mine for rx in last if rx.match(line)], [True], language_name)

    def test_title_with_text_on_its_line_is_not_a_title(self):
        text = 'Question: which port does the console use?\nReason: 8080 is busy.'
        self.assertIsNone(hook.recognize(hook.normalize(text).split('\n')))
        self.assertIn('fits no question model', hook.problems(text))
        prose = SAMPLES['information']['en'][0].replace('Reason:\n', 'Reason:\nThe question is open. ')
        self.assertIsNone(hook.problems(prose))

    def test_a_tie_goes_to_the_model_with_its_last_title_then_the_first(self):
        lines = hook.normalize('Context:\nx\n\nSelection:\ny?').split('\n')
        self.assertIs(hook.recognize(lines), hook.SELECTION)
        self.assertIs(hook.recognize(['recommendation:', 'x']), hook.DECISION)
        self.assertIs(hook.recognize(['context:', 'x']), hook.CHOICE)

    def test_missing_title_of_a_model_is_named(self):
        text = SAMPLES['choice']['en'][0].replace('Options:\n', 'Alternatives:\n')
        self.assertEqual(
            hook.problems(text),
            'missing titles (each alone on its line, no number, text on the line below) of the choice model: Options',
        )

    def test_last_title_must_end_in_question_mark(self):
        text = SAMPLES['information']['en'][0].replace('use?', 'use.')
        self.assertEqual(hook.problems(text), 'the Question does not end in "?"')
        text = SAMPLES['confirmation']['pt'][0].replace('agora?', 'agora.')
        self.assertEqual(hook.problems(text), 'the Confirmation does not end in "?"')

    def test_generic_structure_checks_hold_for_every_model(self):
        text = 'One.\nTwo.\n' + SAMPLES['confirmation']['en'][0]
        self.assertEqual(hook.problems(text), 'more than one line before Action (one optional line of context allowed)')
        text = SAMPLES['selection']['en'][0].replace('\n\nItems:', '\nItems:')
        self.assertEqual(hook.problems(text, True), 'no blank line before: Items')
        text = SAMPLES['choice']['es'][0].replace('Opciones:\nPostgres', 'Opciones:\n\nPostgres')
        self.assertEqual(hook.problems(text), 'no text right below the title: Options')
        text = SAMPLES['information']['en'][0]
        swapped = (
            text.replace('Reason:', 'XX').replace('Information needed:', 'Reason:').replace('XX', 'Information needed:')
        )
        self.assertEqual(hook.problems(swapped), 'the titles are out of order')


class MultiSelectTests(Base):
    """BR-2, AC-2: a multiSelect takes only the selection model."""

    def test_multiselect_with_decision_titles_is_refused_with_the_selection_template(self):
        out = run('check', self.ask(question(ENGLISH, multiSelect=True)))[1]
        reason = reason_of(out)
        self.assertIn(
            'question 1 (Branch): a multiSelect question takes the selection model, and this one follows the decision '
            'model',
            reason,
        )
        self.assertIn(hook.SELECTION_TEMPLATE, reason)
        for other in (hook.TEMPLATE, hook.CONFIRMATION_TEMPLATE, hook.CHOICE_TEMPLATE, hook.INFORMATION_TEMPLATE):
            self.assertNotIn(other, reason)
        self.assertIn('Contexto / Elementos / Selección', reason)
        self.assertNotIn('Problema identificado', reason)

    def test_multiselect_of_another_model_is_refused(self):
        for name in ('confirmation', 'choice', 'information'):
            one = asked(name, 'en', multiSelect=True)
            self.assertIn(f'follows the {name} model', hook.problems(one['question'], True), name)
            reason = reason_of(run('check', self.ask(one, tool_use_id=name))[1])
            self.assertIn(hook.SELECTION_TEMPLATE, reason, name)
            self.assertNotIn(next(m for m in hook.MODELS if m['name'] == name)['template'], reason, name)

    def test_multiselect_with_only_a_shared_title_names_the_missing_selection_titles(self):
        """Regression: Context alone (a title of the choice and the selection models) is not the choice model."""
        asked = question('Context:\nThe repositories with entries.\n\nWhich ones?', multiSelect=True)
        reason = reason_of(run('check', self.ask(asked))[1])
        self.assertIn('of the selection model: Items, Selection', reason)
        self.assertNotIn('follows the choice model', reason)
        self.assertIn(hook.SELECTION_TEMPLATE, reason)

    def test_multiselect_without_titles_shows_the_selection_template(self):
        reason = reason_of(run('check', self.ask(question('Which ones?', multiSelect=True)))[1])
        self.assertIn(
            'missing titles (each alone on its line, no number, text on the line below) of the selection', reason
        )
        self.assertIn(hook.SELECTION_TEMPLATE, reason)
        self.assertNotIn(hook.TEMPLATE, reason)


class ExemptionTests(Base):
    """BR-2, AC-3: no header is exempt; the procedure selections pass in the selection model with any header, and only
    an ASSISTED box goes unchecked."""

    def test_procedure_selections_pass_with_any_header(self):
        changelog = asked('selection', 'en')
        tools = {**asked('selection', 'en'), 'question': RUN_TOOLS}
        for header in ('Tools', 'Stacks', 'Round', 'Repos', 'Pick'):
            for name, one in (('changelog-update', changelog), ('run-tools', tools)):
                where = f'{name}/{header}'
                self.assertEqual(run('check', self.ask({**one, 'header': header}, tool_use_id=where)), (0, None), where)

    def test_headers_are_no_longer_exempt(self):
        self.assertFalse(hasattr(hook, 'SELECTION_HEADERS'))
        self.assertFalse(hasattr(hook, 'CHOICE_HEADERS'))
        for header in ('Tools', 'Stacks', 'Round'):
            plain = question('Which ones?', multiSelect=True, header=header)
            out = run('check', self.ask(plain, tool_use_id=header))[1]
            self.assertEqual(out['hookSpecificOutput']['permissionDecision'], 'deny', header)

    def test_link_question_of_import_workspace_follows_the_choice_model(self):
        options = [{'label': 'Bring (Recommended)'}, {'label': 'Keep'}, {'label': 'Remove'}]
        plain = {'question': 'L-1: ../shared is not in this workspace.', 'header': 'Link', 'options': options}
        out = run('check', self.ask(plain, tool_use_id='plain'))[1]
        self.assertEqual(out['hookSpecificOutput']['permissionDecision'], 'deny')
        self.assertIn(hook.TEMPLATE, reason_of(out))
        text = (
            'L-1: ../shared is a link of billing-api.\n\n'
            'Context:\n../shared is not in this workspace.\n\n'
            'Options:\nBring: copy it in.\nKeep: keep the link.\nRemove: drop the link.\n\n'
            'Recommendation:\nBring, because billing-api builds from it.\n\n'
            'Choice:\nWhat happens to ../shared?'
        )
        for extra in ({}, {'multiSelect': False}):
            one = {**plain, 'question': text, **extra}
            self.assertEqual(run('check', self.ask(one, tool_use_id=str(extra))), (0, None), extra)

    def test_assisted_box_passes(self):
        box = '╭─ ASSISTED · Start · The workspace ───\n│ What:  x\n╰─ /pilot auto turns these boxes off ──'
        options = [{'label': 'Continue', 'preview': box}, {'label': "Don't show this again", 'preview': box}]
        self.assertEqual(run('check', self.ask({'question': 'Start: the workspace', 'options': options})), (0, None))
        multi = {'question': 'Start: the workspace', 'options': options, 'multiSelect': True, 'header': 'Tools'}
        self.assertEqual(run('check', self.ask(multi, tool_use_id='multi')), (0, None))

    def test_single_select_without_box_is_checked(self):
        options = [{'label': 'Continue', 'preview': 'plain'}, {'label': 'Stop'}]
        code, out = run('check', self.ask({'question': 'Go on?', 'options': options}))
        self.assertEqual(out['hookSpecificOutput']['permissionDecision'], 'deny')


class OptionRuleTests(Base):
    """The option rule of each model."""

    def test_confirmation_first_option_recommended(self):
        text = SAMPLES['confirmation']['en'][0]
        self.assertIn('the first option is not the recommended one', hook.option_problems(text, [{'label': 'Delete'}]))
        late = [{'label': 'Keep'}, {'label': 'Delete (Recommended)'}]
        self.assertIn('the first option is not the recommended one', hook.option_problems(text, late))
        self.assertIsNone(hook.option_problems(text, [{'label': 'Yes, delete (RECOMMENDED)'}, {'label': 'No'}]))

    def test_choice_first_option_recommended_and_named_in_the_recommendation(self):
        text = SAMPLES['choice']['en'][0]
        self.assertIn(
            'not the recommended one', hook.option_problems(text, [{'label': 'Postgres'}, {'label': 'SQLite'}])
        )
        swapped = [{'label': 'SQLite (Recommended)'}, {'label': 'Postgres'}]
        self.assertEqual(
            hook.option_problems(text, swapped),
            'the Recommendation does not start with the first option\'s name "SQLite"',
        )
        out = run('check', self.ask(asked('choice', 'en', options=swapped)))[1]
        self.assertIn('the Recommendation does not start', reason_of(out))
        self.assertIn(hook.CHOICE_TEMPLATE, reason_of(out))

    def test_selection_any_number_of_recommended_items(self):
        text = SAMPLES['selection']['en'][0]
        for options in (
            [{'label': 'billing-api'}, {'label': 'web-app'}],
            [{'label': 'billing-api (Recommended)'}, {'label': 'web-app (Recommended)'}],
            [{'label': 'billing-api'}, {'label': 'web-app (Recommended)'}],
        ):
            self.assertIsNone(hook.option_problems(text, options), options)
            one = asked('selection', 'en', options=options)
            self.assertEqual(run('check', self.ask(one, tool_use_id=str(options))), (0, None), options)

    def test_information_first_suggested_value_recommended(self):
        text = SAMPLES['information']['en'][0]
        options = [{'label': '8081'}, {'label': '9090'}]
        self.assertIn('not the recommended one', hook.option_problems(text, options))
        out = run('check', self.ask(asked('information', 'en', options=options)))[1]
        self.assertIn('question 1 (Pick): the first option is not the recommended one', reason_of(out))


class RefusalTests(Base):
    """BR-2: a refusal shows only the template of the model it recognized, its titles by language and its rules."""

    def test_refusal_shows_only_the_recognized_model(self):
        one = asked('confirmation', 'pt')
        one['question'] = one['question'].replace('**Efeito:**\n', '**Resultado:**\n')
        reason = reason_of(run('check', self.ask(one))[1])
        self.assertIn(
            'missing titles (each alone on its line, no number, text on the line below) of the confirmation', reason
        )
        self.assertIn(hook.CONFIRMATION_TEMPLATE, reason)
        self.assertIn('- Portuguese: Ação / Efeito / Confirmação', reason)
        self.assertIn(hook.model_rules(hook.CONFIRMATION), reason)
        for other in (hook.TEMPLATE, hook.CHOICE_TEMPLATE, hook.SELECTION_TEMPLATE, hook.INFORMATION_TEMPLATE):
            self.assertNotIn(other, reason)
        self.assertNotIn('Problema identificado', reason)
        self.assertNotIn(hook.model_rules(hook.DECISION), reason)

    def test_two_refused_questions_show_their_two_models(self):
        bad_choice = asked('choice', 'en', options=[{'label': 'SQLite'}])
        reason = reason_of(run('check', self.ask(question('Go on?'), bad_choice))[1])
        self.assertIn('question 1 (Branch)', reason)
        self.assertIn('question 2 (Pick)', reason)
        self.assertIn(hook.TEMPLATE, reason)
        self.assertIn(hook.CHOICE_TEMPLATE, reason)
        self.assertNotIn(hook.SELECTION_TEMPLATE, reason)

    def test_texts_describe_the_five_models_and_no_header_exemption(self):
        for model in hook.MODELS:
            self.assertIn(model['name'], hook.__doc__)
            self.assertIn(hook.model_rules(model), hook.guide(model))
        for header in ('`Tools`', '`Stacks`', '`Round`', 'header Link', '`Link`'):
            self.assertNotIn(header, hook.__doc__)
        self.assertIn('No header is exempt', hook.__doc__)
        for gone in ('REMINDER', 'TITLES_BY_LANGUAGE', 'RULES'):
            self.assertFalse(hasattr(hook, gone), gone)


class MomentTests(Base):
    """question-skill BR-3, AC-3: on start and on prompt the hook adds nothing to the context; an older registration
    stays quiet."""

    def test_context_and_remind_add_nothing(self):
        for mode, data in (
            ('context', {'session_id': 's1', 'source': 'startup'}),
            ('context', {'session_id': 's1', 'source': 'compact'}),
            ('remind', {'session_id': 's1', 'prompt': 'one'}),
            ('remind', {'prompt': 'two'}),
            ('context', 'not json'),
            ('remind', ''),
        ):
            self.assertEqual(run(mode, data), (0, None), (mode, data))
        self.assertFalse(os.listdir(self.tmp.name))


class OnceTests(Base):
    """AC-6: installed at two scopes, each moment acts once."""

    def test_second_copy_is_quiet_for_the_same_event(self):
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

    def test_passing_copy_does_not_claim(self):
        good = self.ask(question(ENGLISH))
        self.assertIsNone(run('check', good)[1])
        self.assertFalse(os.listdir(hook.marker_dir()))

    def test_stale_claim_is_taken_again(self):
        data = {'session_id': 's1'}
        self.assertTrue(hook.claim(data, 'PreToolUse', 'k', hook.CLAIM_WINDOW))
        folder = hook.marker_dir()
        old = time.time() - hook.CLAIM_WINDOW - 5
        for name in os.listdir(folder):
            os.utime(os.path.join(folder, name), (old, old))
        self.assertTrue(hook.claim(data, 'PreToolUse', 'k', hook.CLAIM_WINDOW))
        self.assertFalse(hook.claim(data, 'PreToolUse', 'k', hook.CLAIM_WINDOW))

    def test_old_claims_are_pruned(self):
        folder = hook.marker_dir()
        stale = os.path.join(folder, 'old')
        Path(stale).touch()
        old = time.time() - hook.CLAIM_MAX_AGE - 5
        os.utime(stale, (old, old))
        run('check', self.ask(question('Go on?')))
        self.assertFalse(os.path.exists(stale))

    def test_untrusted_folder_speaks_every_time(self):
        folder = os.path.join(self.tmp.name, f'aiwp-ask-question-format-{os.getuid()}')
        os.mkdir(folder, 0o777)
        os.chmod(folder, 0o777)
        bad = self.ask(question('Go on?'))
        self.assertIsNotNone(run('check', bad)[1])
        self.assertIsNotNone(run('check', bad)[1])

    def test_symlinked_folder_is_not_trusted(self):
        real = os.path.join(self.tmp.name, 'real')
        os.mkdir(real, 0o700)
        os.symlink(real, os.path.join(self.tmp.name, f'aiwp-ask-question-format-{os.getuid()}'))
        self.assertIsNone(hook.marker_dir())

    def test_no_session_speaks(self):
        bad = self.ask(question('Go on?'))
        del bad['session_id']
        self.assertIsNotNone(run('check', bad)[1])
        self.assertIsNotNone(run('check', bad)[1])

    def test_folder_error_speaks(self):
        with mock.patch.object(hook, 'marker_dir', side_effect=OSError('read-only')):
            self.assertTrue(hook.claim({'session_id': 's1'}, 'SessionStart', 'startup', 30))

    def test_race_lost_after_stale_rename(self):
        start = {'session_id': 's1', 'source': 'resume'}
        hook.claim(start, 'SessionStart', 'resume', hook.CLAIM_WINDOW)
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
        with mock.patch.object(hook, 'recognize', side_effect=RuntimeError('boom')):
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
    """BR-6, AC-1: registered in the workspace's own settings, only the check (question-skill BR-3), run as a
    process."""

    def test_settings_register_only_the_check(self):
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
        every = [c for event in hooks for c in commands(event) if 'ask-question-format.py' in c]
        self.assertEqual(every, [f'python3 -I -B {script} check'])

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


class SkillTests(Base):
    """question-skill BR-3: the refusal names the question skill the session's project loads ($CLAUDE_PROJECT_DIR,
    else the input's cwd), whichever copy speaks; none when the project has none; the one a caller gives first."""

    def project(self, *skills):
        """A throwaway project whose .claude/skills/ holds a SKILL.md for each folder of <skills>."""
        root = Path(self.tmp.name) / ('project-' + '-'.join(skills or ('none',)))
        root.mkdir(parents=True, exist_ok=True)
        for folder in skills:
            (root / '.claude' / 'skills' / folder).mkdir(parents=True, exist_ok=True)
            (root / '.claude' / 'skills' / folder / 'SKILL.md').write_text(f'# {folder}\n', encoding='utf-8')
        return root

    def env(self, project=None):
        """This process's environment without CLAUDE_PROJECT_DIR, then set to <project> when one is given."""
        env = {k: v for k, v in os.environ.items() if k != 'CLAUDE_PROJECT_DIR'}
        if project is not None:
            env['CLAUDE_PROJECT_DIR'] = str(project)
        return env

    def refusal(self, project=None, cwd=None, skill=None):
        """The refusal reason of main() check for a question out of its model, with CLAUDE_PROJECT_DIR <project>, the
        input's cwd <cwd> and the caller's <skill>."""
        data = self.ask(question('Go on?'), tool_use_id=f'{project}/{cwd}/{skill}')
        if cwd is not None:
            data['cwd'] = str(cwd)
        out = io.StringIO()
        with mock.patch.dict(os.environ, self.env(project), clear=True):
            with mock.patch.object(sys, 'stdin', io.StringIO(json.dumps(data))), contextlib.redirect_stdout(out):
                self.assertEqual(hook.main(['x', 'check'], skill=skill), 0)
        return reason_of(json.loads(out.getvalue()))

    def test_the_project_of_the_environment_names_question(self):
        reason = self.refusal(project=self.project('question'))
        self.assertIn('Ask again through /question, which builds each question in its model', reason)
        self.assertIn(hook.TEMPLATE, reason)

    def test_the_cwd_of_the_input_names_question(self):
        self.assertIn('Ask again through /question,', self.refusal(cwd=self.project('question')))

    def test_caw_question(self):
        self.assertIn('Ask again through /caw-question,', self.refusal(project=self.project('caw-question')))
        self.assertIn('Ask again through /question,', self.refusal(project=self.project('question', 'caw-question')))

    def test_the_environment_comes_before_the_cwd(self):
        reason = self.refusal(project=self.project('caw-question'), cwd=self.project('question'))
        self.assertIn('Ask again through /caw-question,', reason)
        reason = self.refusal(project=self.project(), cwd=self.project('question'))
        self.assertNotIn('Ask again through', reason)

    def test_no_skill_in_the_project_names_none(self):
        for kwargs in ({'project': self.project()}, {'cwd': self.project()}, {}):
            reason = self.refusal(**kwargs)
            self.assertNotIn('Ask again through', reason, kwargs)
            self.assertIn('Rewrite each question in its model', reason, kwargs)
            self.assertIn(hook.TEMPLATE, reason, kwargs)

    def test_the_caller_names_its_skill_first(self):
        reason = self.refusal(project=self.project('question'), skill='/caw-question')
        self.assertIn('Ask again through /caw-question,', reason)
        self.assertNotIn('/question,', reason)

    def test_any_error_names_none(self):
        with mock.patch.dict(os.environ, self.env(), clear=True):
            for data in ({}, {'cwd': ['x']}, {'cwd': 3}, {'cwd': ''}, {'cwd': 'no\0where'}):
                self.assertIsNone(hook.session_skill(data), data)
        with mock.patch.object(hook.os.path, 'isfile', side_effect=OSError('boom')):
            self.assertIsNone(hook.session_skill({'cwd': str(self.project('question'))}))

    def test_a_copy_outside_any_tree_names_the_project_skill(self):
        """The copy of the user settings (hooks/ of the config folder) speaks in a workspace: it names the workspace's
        skill, never the template wording."""
        hooks = Path(self.tmp.name) / 'config' / 'hooks'
        hooks.mkdir(parents=True)
        copy = hooks / 'ask-question-format.py'
        shutil.copy(MODULE_PATH, copy)
        project = self.project('question')
        for env_project, cwd in ((project, None), (None, project)):
            data = self.ask(question('Go on?'), tool_use_id=f'copy/{env_project}')
            if cwd is not None:
                data['cwd'] = str(cwd)
            done = subprocess.run(
                [sys.executable, '-I', '-B', str(copy), 'check'],
                input=json.dumps(data),
                capture_output=True,
                text=True,
                env={**self.env(env_project), 'TMPDIR': self.tmp.name},
                check=False,
            )
            self.assertEqual((done.returncode, done.stderr), (0, ''))
            self.assertIn('Ask again through /question,', reason_of(json.loads(done.stdout)))

    def test_the_product_ships_the_skill(self):
        """setup-claude.sh copies rules/skills/question/ to .claude/skills/question/ of the workspace."""
        self.assertTrue((MODULE_PATH.parent.parent / 'rules' / 'skills' / 'question' / 'SKILL.md').is_file())
        self.assertFalse(hasattr(hook, 'installed_skill'))


def plain(text):
    """A sample text in the builder's layout: no bold markers, a "## Title" heading as "Title:"."""
    return re.sub(r'^## (.+)$', r'\1:', text.replace('**', ''), flags=re.MULTILINE)


def option(label, description='', **extra):
    """An option of a spec."""
    return {'label': label, 'description': description or f'{label}, as it says.', **extra}


def alternative(name, what, result):
    """An alternative of a decision spec."""
    return {'name': name, 'what': what, 'result': result}


# The spec of each sample of SAMPLES: built, it gives the sample's text in the builder's layout (plain()).
SPECS = {
    'decision': {
        'en': {
            'lead': 'The checkout of billing-api is behind its remote.',
            'problem': 'The work branch misses two commits of developer.',
            'example': 'git log shows developer at 3cab740 and the branch at d819749.',
            'alternatives': [
                alternative(
                    'Merge developer',
                    'merge developer into the branch now.',
                    'the tests run on the current base; one merge commit more.',
                ),
                alternative(
                    'Go on', 'keep the branch as it is.', 'no merge now; the gate merges later and may fail there.'
                ),
            ],
            'because': 'the tests then see 3cab740',
            'question': 'Merge developer into the branch now?',
        },
        'pt': {
            'problem': 'O ramo de trabalho não tem dois commits de developer.',
            'example': 'git log mostra developer em 3cab740 e o ramo em d819749.',
            'alternatives': [
                alternative(
                    'Mesclar developer',
                    'mesclar developer no ramo agora.',
                    'os testes rodam na base atual; um commit de merge a mais.',
                ),
                alternative('Seguir', 'manter o ramo como está.', 'nada agora; o gate mescla depois e pode falhar.'),
            ],
            'because': 'os testes então veem 3cab740',
            'question': 'Mesclar developer no ramo agora?',
        },
        'es': {
            'problem': 'La rama de trabajo no tiene dos commits de developer.',
            'example': 'git log muestra developer en 3cab740 y la rama en d819749.',
            'alternatives': [
                alternative(
                    'Fusionar developer',
                    'fusionar developer en la rama ahora.',
                    'las pruebas corren sobre la base actual.',
                ),
                alternative('Seguir', 'dejar la rama como está.', 'nada ahora; el gate fusiona después.'),
            ],
            'because': 'las pruebas ven 3cab740',
            'question': '¿Fusionar developer en la rama ahora?',
        },
    },
    'confirmation': {
        'en': {
            'action': 'Delete the work clone 2026-12-14-billing-api.',
            'effect': 'Its folder goes away; the branch stays on the remote.',
            'question': 'Delete the clone now?',
            'options': [option('Delete'), option('Keep')],
        },
        'pt': {
            'action': 'Apagar o clone de trabalho 2026-12-14-billing-api.',
            'effect': 'A pasta some; o ramo fica no remoto.',
            'question': 'Apagar o clone agora?',
            'options': [option('Apagar'), option('Manter')],
        },
        'es': {
            'action': 'Borrar el clon de trabajo 2026-12-14-billing-api.',
            'effect': 'La carpeta desaparece; la rama queda en el remoto.',
            'question': '¿Borrar el clon ahora?',
            'options': [option('Borrar'), option('Mantener')],
        },
    },
    'choice': {
        'en': {
            'context': 'billing-api needs a database for its tests.',
            'options': [option('Postgres', 'the database of production.'), option('SQLite', 'a file, no container.')],
            'because': 'the tests then match production.',
            'question': 'Which database do the tests use?',
        },
        'pt': {
            'context': 'billing-api precisa de um banco para os testes.',
            'options': [option('Postgres', 'o banco de produção.'), option('SQLite', 'um arquivo, sem container.')],
            'because': 'os testes então batem com a produção',
            'question': 'Qual banco os testes usam?',
        },
        'es': {
            'context': 'billing-api necesita una base de datos para sus pruebas.',
            'options': [option('Postgres', 'la base de producción.'), option('SQLite', 'un archivo, sin contenedor.')],
            'because': 'las pruebas coinciden con producción',
            'question': '¿Qué base usan las pruebas?',
        },
    },
    'selection': {
        'en': {
            'context': 'Two repositories of acme changed since the last release.',
            'items': 'Each repository with changes; pick those whose changelog to update.',
            'question': 'Which changelogs to update?',
            'options': [option('billing-api', recommended=True), option('web-app', recommended=True)],
        },
        'pt': {
            'context': 'Dois repositórios de acme mudaram desde a última versão.',
            'items': 'Cada repositório com mudanças; marque os que terão o changelog atualizado.',
            'question': 'Quais changelogs atualizar?',
            'options': [option('billing-api'), option('web-app', recommended=False)],
        },
        'es': {
            'context': 'Dos repositorios de acme cambiaron desde la última versión.',
            'items': 'Cada repositorio con cambios; marque los que actualizan su changelog.',
            'question': '¿Qué changelogs actualizar?',
            'options': [option('billing-api'), option('web-app', recommended=True)],
        },
    },
    'information': {
        'en': {
            'needed': 'The port the billing-api console listens on.',
            'reason': 'The stack file does not say it, and 8080 is busy.',
            'question': 'Which port does the console use?',
            'options': [option('8081'), option('9090')],
        },
        'pt': {
            'needed': 'A porta em que o console de billing-api escuta.',
            'reason': 'O arquivo da stack não diz, e a 8080 está ocupada.',
            'question': 'Qual porta o console usa?',
            'options': [option('8081'), option('9090')],
        },
        'es': {
            'needed': 'El puerto en que escucha la consola de billing-api.',
            'reason': 'El archivo de la stack no lo dice, y el 8080 está ocupado.',
            'question': '¿Qué puerto usa la consola?',
            'options': [option('8081'), option('9090')],
        },
    },
}
LANGUAGE_OF = {'en': 'english', 'pt': 'pt-BR', 'es': 'spanish'}


def spec(kind, lang='en', header='Pick', **extra):
    """One question of a build spec: the sample's parts of <kind> in <lang>, with <extra> over them."""
    return {'type': kind, 'header': header, **json.loads(json.dumps(SPECS[kind][lang])), **extra}


def build(questions, language='english', raw=None, options=()):
    """Runs main() build <options> with the spec of <questions> (or the <raw> text) on stdin; returns (exit code,
    parsed stdout or None, stderr)."""
    stdin = raw if raw is not None else json.dumps({'language': language, 'questions': questions})
    out, err = io.StringIO(), io.StringIO()
    with mock.patch.object(sys, 'stdin', io.StringIO(stdin)), contextlib.redirect_stdout(out):
        with contextlib.redirect_stderr(err):
            code = hook.main(['ask-question-format.py', 'build', *options])
    return code, (json.loads(out.getvalue()) if out.getvalue().strip() else None), err.getvalue()


class BuildTests(Base):
    """question-skill BR-1, AC-1: build turns the parts of each question into the text of its model, in the person's
    language, that the check accepts."""

    def built(self, *questions, language='english'):
        """The questions build prints for <questions>, all of them, asserting it succeeded."""
        code, out, err = build(list(questions), language)
        self.assertEqual((code, err), (0, ''))
        return [q for call in out['calls'] for q in call['questions']]

    def test_five_types_in_three_languages_give_the_samples(self):
        for kind in SPECS:
            model = next(m for m in hook.MODELS if m['name'] == kind)
            for lang in ('en', 'pt', 'es'):
                where = f'{kind}/{lang}'
                one = self.built(spec(kind, lang), language=LANGUAGE_OF[lang])[0]
                self.assertEqual(one['question'], plain(SAMPLES[kind][lang][0]), where)
                self.assertEqual(hook.fit(one['question'], one['multiSelect']), (model, None), where)
                self.assertIsNone(hook.option_problems(one['question'], one['options'], model), where)
                self.assertEqual(one['multiSelect'], kind == 'selection', where)
                self.assertEqual(one['header'], 'Pick', where)
                self.assertEqual(run('check', self.ask(one, tool_use_id=where)), (0, None), where)

    def test_golden_text_and_options_of_a_decision(self):
        one = self.built(spec('decision'))[0]
        self.assertEqual(one['question'], ENGLISH)
        self.assertEqual(
            one['options'],
            [
                {
                    'label': 'Merge developer (Recommended)',
                    'description': 'The tests run on the current base; one merge commit more.',
                },
                {'label': 'Go on', 'description': 'No merge now; the gate merges later and may fail there.'},
            ],
        )

    def test_golden_text_of_a_confirmation(self):
        one = self.built(spec('confirmation', lead='The work of billing-api is merged.', header='Clone'))[0]
        self.assertEqual(
            one['question'],
            'The work of billing-api is merged.\n\n'
            'Action:\nDelete the work clone 2026-12-14-billing-api.\n\n'
            'Effect:\nIts folder goes away; the branch stays on the remote.\n\n'
            'Confirmation:\nDelete the clone now?',
        )
        self.assertEqual([o['label'] for o in one['options']], ['Delete (Recommended)', 'Keep'])

    def test_selection_labels_follow_recommended(self):
        labels = {
            lang: [o['label'] for o in self.built(spec('selection', lang))[0]['options']] for lang in ('en', 'pt', 'es')
        }
        self.assertEqual(labels['en'], ['billing-api (Recommended)', 'web-app (Recommended)'])
        self.assertEqual(labels['pt'], ['billing-api', 'web-app'])
        self.assertEqual(labels['es'], ['billing-api', 'web-app (Recommended)'])

    def test_language_values(self):
        for value, index in (
            ('portuguese', 1),
            ('pt-BR', 1),
            ('Português', 1),
            ('PT', 1),
            ('Brazilian Portuguese', 1),
            ('spanish', 2),
            ('es-419', 2),
            ('Español', 2),
            ('english', 0),
            ('', 0),
            ('french', 0),
            ('japanese', 0),
        ):
            self.assertEqual(hook.language_index(value), index, value)
        french = self.built(spec('confirmation'), language='french')[0]['question']
        self.assertTrue(french.startswith('Action:\n'))

    def test_parts_are_cleaned_and_preview_passes(self):
        one = self.built(
            spec(
                'choice',
                lead='First line.\n\nSecond line.',
                context='billing-api needs a database.\n\n\nFor its tests.',
                because='the tests then match production.',
                options=[option('Postgres', 'the database\nof production.', preview='SELECT 1;'), option('SQLite')],
            )
        )[0]
        self.assertTrue(one['question'].startswith('First line. Second line.\n\nContext:\n'))
        self.assertIn('Context:\nbilling-api needs a database.\nFor its tests.\n\nOptions:\n', one['question'])
        self.assertIn('Postgres: the database of production.\n', one['question'])
        self.assertIn('Postgres, because the tests then match production.\n', one['question'])
        self.assertNotIn('production..', one['question'])
        self.assertEqual(one['options'][0]['preview'], 'SELECT 1;')
        self.assertNotIn('preview', one['options'][1])

    def test_a_label_with_a_leading_marker_passes(self):
        """A label starting with a markdown marker (`developer`, #1, *x*, _x_, >x): the Recommendation starts with it,
        compared without the markers on both sides."""
        for first in ('`developer`', '#1 fix', '*main*', '_qa_', '> next'):
            one = self.built(spec('choice', options=[option(first, 'the branch.'), option('other', 'another.')]))[0]
            self.assertEqual(one['options'][0]['label'], first + ' (Recommended)', first)
            self.assertIn(f'Recommendation:\n{first}, because', one['question'], first)
            self.assertEqual(run('check', self.ask(one, tool_use_id=first)), (0, None), first)
        text = SAMPLES['choice']['en'][0].replace('Postgres', '`Postgres`')
        self.assertIsNone(hook.option_problems(text, [{'label': '`Postgres` (Recommended)'}, {'label': 'SQLite'}]))
        self.assertIsNotNone(hook.option_problems(text, [{'label': '`SQLite` (Recommended)'}, {'label': 'x'}]))

    def test_two_types_in_one_spec_are_one_call_the_check_accepts(self):
        """AC-1: a decision and a confirmation in one spec give one call holding both, which the check accepts as
        one AskUserQuestion input."""
        code, out, err = build([spec('decision', header='Branch'), spec('confirmation', header='Clone')])
        self.assertEqual((code, err), (0, ''))
        self.assertEqual(len(out['calls']), 1)
        call = out['calls'][0]
        self.assertEqual([q['header'] for q in call['questions']], ['Branch', 'Clone'])
        data = {'session_id': 's1', 'tool_use_id': 'two', 'tool_name': 'AskUserQuestion', 'tool_input': call}
        self.assertEqual(run('check', data), (0, None))

    def test_more_than_four_questions_go_in_calls_of_four_in_order(self):
        questions = [spec('confirmation', header=f'Q{n}') for n in range(1, 6)]
        code, out, err = build(questions)
        self.assertEqual((code, err), (0, ''))
        headers = [[q['header'] for q in c['questions']] for c in out['calls']]
        self.assertEqual(headers, [['Q1', 'Q2', 'Q3', 'Q4'], ['Q5']])
        self.assertEqual(len(self.built(*questions[:4])), 4)
        _code, four, _err = build(questions[:4])
        self.assertEqual(len(four['calls']), 1)

    def test_a_decision_option_describes_its_result(self):
        """question-polish AC-1, AC-2, AC-3: a decision's option shows its result, its first letter in uppercase; the
        Alternatives keep the what and the result; a choice keeps its description."""
        merge = alternative('Merge', 'the branch takes developer now', 'the branch gets the fixes of developer today')
        wait = alternative('Wait', 'the branch stays as it is', 'the fixes arrive at the next merge')
        one = self.built(spec('decision', alternatives=[merge, wait]))[0]
        self.assertEqual(
            one['options'],
            [
                {'label': 'Merge (Recommended)', 'description': 'The branch gets the fixes of developer today'},
                {'label': 'Wait', 'description': 'The fixes arrive at the next merge'},
            ],
        )
        self.assertIn(
            'Merge: the branch takes developer now\nResult: the branch gets the fixes of developer today',
            one['question'],
        )
        kept = [
            alternative('Merge', 'merge now', '3 files change'),
            alternative('Wait', 'wait', 'Ölçü stays'),
            alternative('Pin', 'pin it', 'the API stays'),
        ]
        self.assertEqual(
            [o['description'] for o in self.built(spec('decision', alternatives=kept))[0]['options']],
            ['3 files change', 'Ölçü stays', 'The API stays'],
        )
        self.assertEqual(hook.capitalized('ßig'), 'ßig')
        postgres = {'label': 'Postgres', 'description': 'keeps the data on disk'}
        choice = self.built(spec('choice', options=[postgres, {'label': 'Redis', 'description': 'keeps it in memory'}]))
        self.assertEqual(choice[0]['options'][0]['description'], 'keeps the data on disk')

    def test_one_per_call_puts_each_question_in_its_own_call(self):
        """question-polish AC-4, AC-5: --one-per-call gives one call per question, in order, each question as built
        without it; an invalid question still exits 1 with nothing printed."""
        questions = [spec('confirmation', header=f'Q{n}') for n in range(1, 6)]
        _code, grouped, _err = build(questions)
        code, single, err = build(questions, options=['--one-per-call'])
        self.assertEqual((code, err), (0, ''))
        self.assertEqual([len(c['questions']) for c in grouped['calls']], [4, 1])
        self.assertEqual([len(c['questions']) for c in single['calls']], [1, 1, 1, 1, 1])
        flat = [q for c in grouped['calls'] for q in c['questions']]
        self.assertEqual([c['questions'][0] for c in single['calls']], flat)
        code, out, err = build([spec('confirmation', question='No mark')], options=['--one-per-call'])
        self.assertEqual((code, out), (1, None))
        self.assertTrue(err.startswith('error: question 1 (Pick): '), err)

    def test_another_build_argument_is_a_usage_error(self):
        """question-polish AC-6, AC-7: any argument after build but --one-per-call exits 2 with nothing printed; the
        help names the option and the decision's descriptions."""
        for options in (['--two-per-call'], ['--one-per-call', 'extra']):
            code, out, err = build([spec('confirmation')], options=options)
            self.assertEqual((code, out), (2, None), options)
            self.assertIn('error: usage: build takes only --one-per-call', err)
            self.assertIn(f"not '{options[-1]}'", err)
        self.assertIn('--one-per-call', hook.__doc__)
        self.assertIn('description the "result"', hook.__doc__)

    def test_each_problem_is_a_line_and_nothing_is_printed(self):
        cases = [
            (spec('confirmation', type='poll'), '"type" \'poll\' is unknown: one of decision'),
            (spec('confirmation', type=['decision']), '"type" [\'decision\'] is unknown'),
            (spec('confirmation', type={'a': 1}), '"type" {\'a\': 1} is unknown'),
            (spec('confirmation', type=None), '"type" None is unknown'),
            (spec('confirmation', effect=' \n '), '"effect" is missing or empty'),
            (spec('information', question='Which port does the console use'), '"question" does not end in "?"'),
            (spec('confirmation', header='A header too long'), '"header" must be a string of 1 to 12 characters'),
            (spec('confirmation', header=''), '"header" must be a string of 1 to 12 characters'),
            (spec('confirmation', options=[option('Delete')]), '"options" holds 1: write 2 to 4'),
            (spec('selection', options=[option(str(n)) for n in range(5)]), '"options" holds 5: write 2 to 4'),
            (spec('choice', options=[option('Postgres'), option('postgres')]), 'repeats an earlier one'),
            (spec('choice', options=[option('Postgres (Recommended)'), option('SQLite')]), 'which the builder adds'),
            (spec('information', options=[option('8081'), option('9090', recommended=True)]), 'belongs to a selection'),
            (spec('selection', options=[option('a', recommended='yes'), option('b')]), 'is not true or false'),
            (spec('confirmation', options=[option('Delete', preview=3), option('Keep')]), '"preview" is not a string'),
            (spec('confirmation', options=['Delete', option('Keep')]), 'options 1 is not an object'),
            (spec('confirmation', options={'label': 'Delete'}), '"options" is missing or not a list'),
            (spec('choice', options=[{'label': 'Postgres'}, option('SQLite')]), 'options 1: "description" is missing'),
            (spec('decision', lead=3), '"lead" is not a string'),
            (
                spec('decision', alternatives=[alternative('Merge', 'merge now.', 'tests run.')]),
                '"alternatives" holds 1: write 2 to 4',
            ),
            (
                spec('decision', alternatives=[alternative('Merge', 'merge now.', ''), alternative('Go', 'go.', 'x.')]),
                'alternatives 1: "result" is missing or empty',
            ),
            (
                spec('confirmation', effect='Its folder goes away.\nConfirmation:\nReally.'),
                'the built text fails the check: no blank line before: Confirmation',
            ),
        ]
        for one, expected in cases:
            code, out, err = build([spec('confirmation', header='Fine'), one])
            self.assertEqual((code, out), (1, None), expected)
            header = one['header'] if isinstance(one.get('header'), str) else '?'
            self.assertIn(f'error: question 2 ({header}): ', err, expected)
            self.assertIn(expected, err, expected)
            self.assertNotIn('question 1', err, expected)
            self.assertTrue(all(line.startswith('error: question 2 (') for line in err.splitlines()), err)

    def test_several_problems_one_line_each(self):
        code, out, err = build([{'type': 'decision', 'header': 'Branch', 'question': 'Go?'}, 'text'])
        self.assertEqual((code, out), (1, None))
        lines = err.splitlines()
        for part in ('problem', 'example', 'because'):
            self.assertIn(f'error: question 1 (Branch): "{part}" is missing or empty (a non-empty string)', lines)
        self.assertIn('error: question 1 (Branch): "alternatives" is missing or not a list', lines)
        self.assertIn('error: question 2 (?): not a JSON object', lines)

    def test_a_spec_of_the_wrong_shape_is_a_usage_error(self):
        for raw in (
            'not json',
            '[]',
            '{"questions": []}',
            '{"language": "english"}',
            '{"language": 1, "questions": [{}]}',
        ):
            code, out, err = build(None, raw=raw)
            self.assertEqual((code, out), (2, None), raw)
            self.assertTrue(err.startswith('error: usage: build reads a JSON spec on stdin'), raw)
            self.assertEqual(len(err.splitlines()), 1, raw)

    def test_build_runs_as_a_process(self):
        data = json.dumps({'language': 'Português', 'questions': [spec('information', 'pt')]})
        done = subprocess.run(
            [sys.executable, '-I', '-B', str(MODULE_PATH), 'build'],
            input=data,
            capture_output=True,
            text=True,
            encoding='utf-8',
            env={**os.environ, 'PYTHONIOENCODING': 'utf-8'},
            check=False,
        )
        self.assertEqual((done.returncode, done.stderr), (0, ''))
        question_text = json.loads(done.stdout)['calls'][0]['questions'][0]['question']
        self.assertEqual(question_text, plain(SAMPLES['information']['pt'][0]))


if __name__ == '__main__':
    unittest.main()
