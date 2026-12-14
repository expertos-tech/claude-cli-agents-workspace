#!/usr/bin/env python3
"""Hook: every AskUserQuestion follows one of five question models, recognized by its titles.

Usage (hook JSON on stdin):
  python3 -I -B ask-question-format.py context   SessionStart: puts the five models, their templates and rules in the
                                                 context, so the first question of a session already comes in a model.
  python3 -I -B ask-question-format.py remind    UserPromptSubmit: a one-line reminder naming the five models on each
                                                 prompt of the person.
  python3 -I -B ask-question-format.py check     PreToolUse (matcher AskUserQuestion): refuses a question out of its
                                                 model, naming what is wrong, with the template of the model it
                                                 recognized, so Claude rewrites it.
  python3 -I -B ask-question-format.py --help    This text.

The five models of the `question` field, each one its titles in order, the last holding the question:
  decision       a problem with alternatives: Problem identified / Example / Alternatives / Recommendation / Decision
  confirmation   one action to confirm: Action / Effect / Confirmation
  choice         one option in a list: Context / Options / Recommendation / Choice
  selection      several items, the only model of a multiSelect: Context / Items / Selection
  information    a value only the person knows: Information needed / Reason / Question
The titles are recognized in English, Portuguese and Spanish, case and accents ignored. The hook recognizes the model by
the titles present (the most of its titles; a tie goes to the model whose last title is present, then to the first in
the list above). Each title alone on its line (no number; markdown markers and a trailing colon allowed), a blank line
before each title from the second, text right below each title, at most one non-blank line before the first title, and
the text of the last title ends in "?". The decision's Alternatives holds at least two alternatives, each a line
"<name>: <what it is>" followed by a line "Result: <what happens>".

The options: in a decision, a choice, a confirmation and an information question the first option is the recommended
one, its label holds "(Recommended)" (any case); in a decision and a choice the Recommendation starts with that label
without "(Recommended)" (case and accents ignored); in an information question the options are suggested values and the
person types any other in "Other". In a selection any number of items may carry "(Recommended)", none required.

Refused: a question that fits no model (shown the decision template), a multiSelect outside the selection model (shown
the selection template), and a question that breaks its model (shown only that model's template, its titles by
language and its rules). No header is exempt. Not checked: only a selection that shows an ASSISTED box in its options'
preview (rules/assisted.md).

Once per session across scopes: installed both in the user settings and in a workspace (or this repository's root),
each moment acts once. The copy that speaks first claims the event in a marker under the system temp folder
(<tmp>/aiwp-ask-question-format-<uid>/, mode 700); the other stays quiet. A claim stands 30 seconds for a session start,
a prompt, or a refusal whose input has no tool_use_id (keyed by the questions, so the same question asked again later
is checked again), and until pruned (24 h) for a refusal keyed by its tool_use_id. A marker folder it cannot trust
is ignored: then both speak, never neither.

It gates the form of Claude's own questions, never what the person asked: any internal error, or a hook input it cannot
read, lets the question pass (exit 0, no output).

Exit codes: 0 always (a refusal is the JSON decision on stdout); 2 an unknown argument.
"""

import hashlib
import json
import os
import re
import sys
import tempfile
import time
import unicodedata

RESULT = r'(?:result|resultado)'
QUESTION_MARKS = ('?', '？', '؟')  # ASCII, full-width, Arabic
MARKERS = r'[\s#*_`<>/b]*'  # markdown or <b> around a title
ASSISTED_BOX = '╭─ ASSISTED'  # the first line of a box of rules/assisted.md
RECOMMENDED = re.compile(r'\s*\(recommended\)\s*', re.IGNORECASE)
LEADING_MARKERS = re.compile(r'^[\s#*_`>]+')
RESULT_LINE = re.compile(rf'^[\s*_]*{RESULT}[\s*_]*:')
LANGUAGES = ('English', 'Portuguese', 'Spanish')
BECAUSE = (' (", because")', ' (", porque")', ' (", porque")')  # the note after Recommendation, by language
MISSING = 'missing titles (each alone on its line, no number, text on the line below)'

TEMPLATE = """<optional context, one line>

Problem identified:
<what is wrong or undefined, in one or two sentences>

Example:
<a real case, with data, a file, a command or a value: what happens today>

Alternatives:
<Alternative A>: <what it is, in one sentence>
Result: <what happens if it is chosen: gain and cost>

<Alternative B>: <what it is, in one sentence>
Result: <what happens if it is chosen: gain and cost>

Recommendation:
<Alternative A>, because <a reason tied to the example>.

Decision:
<the question, ending in ?>"""

CONFIRMATION_TEMPLATE = """Action:
<the one action, and its target>

Effect:
<what changes if confirmed>

Confirmation:
<the question, ending in ?>"""

CHOICE_TEMPLATE = """Context:
<what the choice is about, in one or two sentences>

Options:
<each option in one line: what it is>

Recommendation:
<Option A>, because <a reason tied to the context>.

Choice:
<the question, ending in ?>"""

SELECTION_TEMPLATE = """Context:
<what the selection is about, in one or two sentences>

Items:
<what the items are and how to pick>

Selection:
<the question, ending in ?>"""

INFORMATION_TEMPLATE = """Information needed:
<the value needed, and its form>

Reason:
<why it is needed>

Question:
<the question, ending in ?>"""

LANGUAGE_NOTE = """Titles by language (write them in the person's preferred language: the Claude Code setting
`language`, else the language of the conversation; any other language uses the English titles):"""

COMMON_RULES = [
    'Pick the model by what is asked: decision (a problem with alternatives), confirmation (one action), choice (one '
    'option in a list), selection (several items: the only model of a multiSelect, and a multiSelect takes no other), '
    'information (a value only the person knows).',
    'At most one line of context before the first title.',
    'Each title alone on its line, with no number, and its text on the line below.',
    'A blank line before each title from the second.',
    'The last title holds the question, ending in "?".',
    "Write the question and the options in the person's preferred language.",
    "Not checked: only a selection that shows an ASSISTED box in its options' preview; no header is exempt.",
]

CLAIM_WINDOW = 30  # seconds a SessionStart or UserPromptSubmit claim stands against another scope's copy
CLAIM_MAX_AGE = 86400  # markers older than this are pruned


def normalize(text):
    """Lowercase text without accents, so titles match in any case and with or without accents."""
    text = unicodedata.normalize('NFKD', text)
    return ''.join(c for c in text if not unicodedata.combining(c)).lower()


def title_regex(keys):
    """A regex matching a line that holds only one of the spellings, with markdown markers and a colon allowed."""
    alts = '|'.join(sorted((re.escape(k) for k in keys), key=len, reverse=True))
    return re.compile(rf'^{MARKERS}(?:{alts}){MARKERS}:?{MARKERS}$')


def section(english, portuguese, spanish, *more, note=('', '', '')):
    """A title of a model: its name in each language of LANGUAGES (the English one labels the messages), the other
    spellings it recognizes, and a note shown after it in each language."""
    names = (english, portuguese, spanish)
    keys = {normalize(name) for name in names + more}
    return {'label': english, 'names': names, 'note': note, 'regex': title_regex(keys)}


def alternatives_problem(lines, idx):
    """The decision's extra check, or None: Alternatives holds at least 2 alternatives, each a line "<name>: <what>"
    followed by a line "Result: <...>"."""
    alt = lines[idx[2] + 1 : idx[3]]
    paired = [
        j
        for j, line in enumerate(alt)
        if RESULT_LINE.match(line) and j > 0 and ':' in alt[j - 1] and not RESULT_LINE.match(alt[j - 1])
    ]
    if len(paired) < 2:
        return (
            f'Alternatives has {len(paired)} alternative(s) in the format: write at least 2, each a line '
            '"<Name>: <what it is>" followed by a line "Result: <...>"'
        )
    return None


# The models as data, in the order of recognition ties: their titles, template, option rule ('named': the first option
# recommended and the Recommendation starting with its name; 'first': the first option recommended; None: no rule),
# extra check and rules of their own.
DECISION = {
    'name': 'decision',
    'use': 'a problem with alternatives to decide',
    'sections': [
        section(
            'Problem identified', 'Problema identificado', 'Problema identificado', 'identified problem', 'problem'
        ),
        section('Example', 'Exemplo', 'Ejemplo', 'concrete example', 'exemplo concreto', 'ejemplo concreto'),
        section('Alternatives', 'Alternativas', 'Alternativas', note=(' / Result', ' / Resultado', ' / Resultado')),
        section('Recommendation', 'Recomendação', 'Recomendación', note=BECAUSE),
        section('Decision', 'Decisão', 'Decisión', 'decision requested', 'decisao solicitada', 'decision solicitada'),
    ],
    'template': TEMPLATE,
    'options': 'named',
    'extra': alternatives_problem,
    'rules': [
        'In Alternatives, at least two, a blank line between them, each in two lines: "<Name>: <what it is>" and '
        '"Result: <...>". The name is the option\'s label.',
        'The example is about the real case (data, file, command, value), never about the question itself.',
        'The recommended option comes first, its label "<Name> (Recommended)", and the Recommendation starts with that '
        'name.',
    ],
}
CONFIRMATION = {
    'name': 'confirmation',
    'use': 'one action to confirm',
    'sections': [
        section('Action', 'Ação', 'Acción'),
        section('Effect', 'Efeito', 'Efecto'),
        section('Confirmation', 'Confirmação', 'Confirmación'),
    ],
    'template': CONFIRMATION_TEMPLATE,
    'options': 'first',
    'extra': None,
    'rules': ['One action. The recommended option comes first, its label "<Label> (Recommended)".'],
}
CHOICE = {
    'name': 'choice',
    'use': 'one option in a list',
    'sections': [
        section('Context', 'Contexto', 'Contexto'),
        section('Options', 'Opções', 'Opciones'),
        section('Recommendation', 'Recomendação', 'Recomendación', note=BECAUSE),
        section('Choice', 'Escolha', 'Elección'),
    ],
    'template': CHOICE_TEMPLATE,
    'options': 'named',
    'extra': None,
    'rules': [
        "Options names each option in one line: what it is. The name is the option's label.",
        'The recommended option comes first, its label "<Name> (Recommended)", and the Recommendation starts with that '
        'name.',
    ],
}
SELECTION = {
    'name': 'selection',
    'use': 'several items, the only model of a multiSelect',
    'sections': [
        section('Context', 'Contexto', 'Contexto'),
        section('Items', 'Itens', 'Elementos'),
        section('Selection', 'Seleção', 'Selección'),
    ],
    'template': SELECTION_TEMPLATE,
    'options': None,
    'extra': None,
    'rules': [
        'A multiSelect question; the options are the items. Any number of them may carry "(Recommended)", none '
        'required.',
    ],
}
INFORMATION = {
    'name': 'information',
    'use': 'a value only the person knows',
    'sections': [
        section('Information needed', 'Informação necessária', 'Información necesaria'),
        section('Reason', 'Motivo', 'Motivo'),
        section('Question', 'Pergunta', 'Pregunta'),
    ],
    'template': INFORMATION_TEMPLATE,
    'options': 'first',
    'extra': None,
    'rules': [
        'The options are suggested values, the recommended one first, its label "<Value> (Recommended)"; the person '
        'types any other value in "Other".',
    ],
}
MODELS = [DECISION, CONFIRMATION, CHOICE, SELECTION, INFORMATION]


def titles_line(model, n):
    """The titles of the model in the language LANGUAGES[n], with their notes, separated by " / "."""
    return ' / '.join(s['names'][n] + s['note'][n] for s in model['sections'])


def model_titles(model):
    """The titles by language of one model, as shown in its refusal."""
    lines = [f'- {language}: {titles_line(model, n)}' for n, language in enumerate(LANGUAGES)]
    return LANGUAGE_NOTE + '\n' + '\n'.join(lines)


def model_rules(model):
    """The rules that apply to one model: the common ones, then its own."""
    return 'Rules:\n' + '\n'.join('- ' + rule for rule in COMMON_RULES + model['rules'])


def guide(model):
    """What a refusal shows of one model: its name and use, template, titles by language and rules."""
    head = f'The {model["name"]} model ({model["use"]}):'
    return head + '\n\n' + model['template'] + '\n\n' + model_titles(model) + '\n\n' + model_rules(model)


TITLES_BY_LANGUAGE = (
    LANGUAGE_NOTE
    + '\n'
    + '\n'.join(
        f'- {model["name"]}:\n'
        + '\n'.join(f'  - {language}: {titles_line(model, n)}' for n, language in enumerate(LANGUAGES))
        for model in MODELS
    )
)

RULES = (
    'Rules:\n'
    + '\n'.join('- ' + rule for rule in COMMON_RULES)
    + ''.join(f'\n- {model["name"].capitalize()}: ' + ' '.join(model['rules']) for model in MODELS)
)

REMINDER = (
    "Reminder: every AskUserQuestion follows one of five question models in its question field, in the person's "
    'preferred language; titles alone on their line, no number, text below, a blank line between them, the last one '
    'ending in ?: '
    + '; '.join(f'{m["name"]} (' + ' / '.join(s['label'] for s in m['sections']) + ')' for m in MODELS)
    + '. A multiSelect takes only the selection model; elsewhere the recommended option comes first, labeled '
    '"<Name> (Recommended)".'
)


def positions(model, lines):
    """The index of the first line holding each title of the model alone, None for a title not found."""
    return [next((i for i, line in enumerate(lines) if s['regex'].match(line)), None) for s in model['sections']]


def present(model, lines):
    """How many titles of the model the normalized lines hold."""
    return sum(i is not None for i in positions(model, lines))


def recognize(lines):
    """The model the normalized lines follow: the most of its titles present, a tie to the model whose last title is
    present, then to the first in MODELS; None when no title of any model is present."""
    best, rank = None, (0, False)
    for model in MODELS:
        idx = positions(model, lines)
        found = (sum(i is not None for i in idx), idx[-1] is not None)
        if found[0] and found > rank:
            best, rank = model, found
    return best


def structure_problem(model, lines):
    """What breaks the structure of the model in the normalized lines, as a short sentence, or None."""
    sections = model['sections']
    labels = [s['label'] for s in sections]
    idx = positions(model, lines)
    missing = [labels[n] for n, i in enumerate(idx) if i is None]
    if missing:
        return f'{MISSING} of the {model["name"]} model: ' + ', '.join(missing)
    if idx != sorted(idx):
        return 'the titles are out of order'
    if sum(1 for line in lines[: idx[0]] if line.strip()) > 1:
        return f'more than one line before {labels[0]} (one optional line of context allowed)'
    glued = [labels[n] for n in range(1, len(sections)) if lines[idx[n] - 1].strip()]
    if glued:
        return 'no blank line before: ' + ', '.join(glued)
    empty = [labels[n] for n, i in enumerate(idx) if i + 1 >= len(lines) or not lines[i + 1].strip()]
    if empty:
        return 'no text right below the title: ' + ', '.join(empty)
    if model['extra']:
        extra = model['extra'](lines, idx)
        if extra:
            return extra
    last = [line.strip() for line in lines[idx[-1] + 1 :] if line.strip()]
    if not last[-1].endswith(QUESTION_MARKS):
        return f'the {labels[-1]} does not end in "?"'
    return None


def fit(question, multi=False):
    """(the model whose template a refusal shows, what breaks it or None) for one question text; multi is True for a
    multiSelect, which takes only the selection model."""
    lines = normalize(question).split('\n')
    found = recognize(lines)
    if multi:
        # Another model is named only when it holds more of its titles than the selection model does: a title the two
        # share (Context) is no sign of another model.
        if found is not None and found is not SELECTION and present(found, lines) > present(SELECTION, lines):
            follows = f'this one follows the {found["name"]} model'
            return SELECTION, f'a multiSelect question takes the selection model, and {follows}'
        return SELECTION, structure_problem(SELECTION, lines)
    if found is None:
        names = ', '.join(m['name'] for m in MODELS)
        titles = ', '.join(s['label'] for s in DECISION['sections'])
        return DECISION, f'{MISSING}: the text fits no question model ({names}); the decision model takes: {titles}'
    return found, structure_problem(found, lines)


def problems(question, multi=False):
    """What breaks the model of one question text, as a short sentence, or None when it follows its model."""
    return fit(question, multi)[1]


def option_problems(question, options, model=None):
    """What breaks the option rule of the model (the one recognized when none is given, else the decision's), or
    None: for 'first' and 'named' the first label holds "(Recommended)"; for 'named' the Recommendation also starts
    with that label without it (case and accents ignored)."""
    lines = normalize(question).split('\n')
    model = model or recognize(lines) or DECISION
    if model['options'] is None:
        return None
    first = options[0] if isinstance(options, list) and options else None
    label = str(first.get('label') or '') if isinstance(first, dict) else ''
    if not RECOMMENDED.search(label):
        return 'the first option is not the recommended one: its label must hold "(Recommended)"'
    if model['options'] != 'named':
        return None
    name = normalize(RECOMMENDED.sub(' ', label)).strip()
    rule = next(s['regex'] for s in model['sections'] if s['label'] == 'Recommendation')
    start = next((i for i, line in enumerate(lines) if rule.match(line)), None)
    if start is None:
        return None  # the missing title is named by problems()
    text = next((line for line in lines[start + 1 :] if line.strip()), '')
    if not name or not LEADING_MARKERS.sub('', text).startswith(name):
        shown = RECOMMENDED.sub(' ', label).strip()
        return f'the Recommendation does not start with the first option\'s name "{shown}"'
    return None


def exempt(question):
    """True only for a question that shows an ASSISTED box in its options' preview (rules/assisted.md): no header is
    exempt."""
    options = question.get('options') or []
    return any(isinstance(o, dict) and ASSISTED_BOX in str(o.get('preview') or '') for o in options)


def marker_dir():
    """The private folder of the claims of this user, or None when it cannot be made or trusted."""
    uid = os.getuid()
    path = os.path.join(tempfile.gettempdir(), f'aiwp-ask-question-format-{uid}')
    try:
        os.mkdir(path, 0o700)
    except FileExistsError:
        pass
    info = os.lstat(path)
    if not os.path.isdir(path) or os.path.islink(path) or info.st_uid != uid or info.st_mode & 0o077:
        return None
    return path


def prune(folder, now):
    """Deletes the claims older than CLAIM_MAX_AGE."""
    for name in os.listdir(folder):
        target = os.path.join(folder, name)
        try:
            if now - os.lstat(target).st_mtime > CLAIM_MAX_AGE:
                os.unlink(target)
        except OSError:
            pass


def claim(data, event, key, window):
    """True when this copy speaks for the event: it made the claim, or nothing could be claimed (then it speaks)."""
    session = str(data.get('session_id') or '')
    if not session:
        return True
    try:
        folder = marker_dir()
        if folder is None:
            return True
        now = time.time()
        prune(folder, now)
        name = hashlib.sha256('\0'.join([session, event, key]).encode('utf-8')).hexdigest()
        target = os.path.join(folder, name)
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_NOFOLLOW', 0)
        try:
            os.close(os.open(target, flags, 0o600))
            return True
        except FileExistsError:
            if window is None or now - os.lstat(target).st_mtime < window:
                return False
        stale = f'{target}.{os.getpid()}'
        try:
            os.rename(target, stale)
            os.unlink(stale)
        except FileNotFoundError:
            pass
        try:
            os.close(os.open(target, flags, 0o600))
            return True
        except FileExistsError:
            return False
    except OSError:
        return True


def emit(event, **fields):
    """Prints the hook's JSON answer for the event."""
    print(json.dumps({'hookSpecificOutput': {'hookEventName': event, **fields}}, ensure_ascii=False))


def read_input():
    """The hook JSON of stdin as a dict; anything else is an empty dict."""
    data = json.load(sys.stdin)
    return data if isinstance(data, dict) else {}


def context(data):
    """SessionStart: the five models, their templates and rules, once per session start across scopes."""
    if not claim(data, 'SessionStart', str(data.get('source') or ''), CLAIM_WINDOW):
        return
    templates = '\n\n'.join(f'The {m["name"]} model ({m["use"]}):\n\n' + m['template'] for m in MODELS)
    emit(
        'SessionStart',
        additionalContext=(
            'Every AskUserQuestion call goes through a hook that refuses a question out of its question model, in its '
            'question field. Five models, each recognized by its titles; write each question in the model of what it '
            'asks, from the first call:\n\n' + templates + '\n\n' + TITLES_BY_LANGUAGE + '\n\n' + RULES
        ),
    )


def remind(data):
    """UserPromptSubmit: the one-line reminder, once per prompt across scopes."""
    prompt = str(data.get('prompt') or '')
    if not claim(data, 'UserPromptSubmit', hashlib.sha256(prompt.encode('utf-8')).hexdigest(), CLAIM_WINDOW):
        return
    emit('UserPromptSubmit', additionalContext=REMINDER)


def check(data):
    """PreToolUse: refuses the call when a question breaks its model, once per tool call across scopes."""
    tool_input = data.get('tool_input') or {}
    questions = tool_input.get('questions') or []
    errors = []
    shown = []
    for n, question in enumerate(questions, 1):
        if not isinstance(question, dict) or exempt(question):
            continue
        text = str(question.get('question') or '')
        model, problem = fit(text, question.get('multiSelect') is True)
        found = [p for p in (problem, option_problems(text, question.get('options'), model)) if p]
        if found:
            errors.append(f'question {n} ({question.get("header", "?")}): ' + '; '.join(found))
            shown.append(model)
    if not errors:
        return
    # A tool_use_id names one call: its claim stands until pruned. Without one the key is the questions themselves,
    # so the claim stands only the short window: the same question asked again later is checked again.
    use_id = str(data.get('tool_use_id') or '')
    key = use_id or json.dumps(tool_input, sort_keys=True)
    if not claim(data, 'PreToolUse', key, None if use_id else CLAIM_WINDOW):
        return
    guides = '\n\n'.join(guide(m) for m in MODELS if any(m is s for s in shown))
    emit(
        'PreToolUse',
        permissionDecision='deny',
        permissionDecisionReason=(
            'AskUserQuestion out of its question model. '
            + '; '.join(errors)
            + ". Rewrite each question in its model, in the person's preferred language, and call AskUserQuestion "
            'again:\n\n' + guides
        ),
    )


MODES = {'context': context, 'remind': remind, 'check': check}


def main(argv):
    """Runs the mode named by argv[1] (check when none); any internal error lets everything pass."""
    mode = argv[1] if len(argv) > 1 else 'check'
    if mode in ('-h', '--help'):
        print(__doc__.strip())
        return 0
    if mode not in MODES:
        print(f'error: unknown argument {mode!r}; see --help', file=sys.stderr)
        return 2
    try:
        MODES[mode](read_input())
    except Exception:  # noqa: BLE001 - fail open: a format gate never blocks on its own error (BR-5)
        return 0
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
