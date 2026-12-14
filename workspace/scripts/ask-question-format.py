#!/usr/bin/env python3
"""Hook and builder: every AskUserQuestion follows one of five question models, recognized by its titles.

Usage:
  python3 -I -B ask-question-format.py build [--one-per-call]
                                                 Builds the questions of a JSON spec on stdin in their models (below)
                                                 and prints on stdout the JSON to pass to AskUserQuestion. Run by the
                                                 question skill (/question), the only way questions are asked, so
                                                 the format never depends on the model's writing. Not a hook: it
                                                 never fails open. --one-per-call: each question in a call of its
                                                 own, for questions asked one at a time.
  python3 -I -B ask-question-format.py check     Hook, PreToolUse (matcher AskUserQuestion; hook JSON on stdin):
                                                 refuses a question out of its model, naming what is wrong, with the
                                                 template of the model it recognized, and names the question skill of
                                                 the installation to ask again through.
  python3 -I -B ask-question-format.py context   Silent: reads stdin, prints nothing. Kept only so an older
  python3 -I -B ask-question-format.py remind    registration (SessionStart, UserPromptSubmit: a workspace not yet
                                                 updated, an older copy in the user settings) stays quiet.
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

check: refused, a question that fits no model (shown the decision template), a multiSelect outside the selection model
(shown the selection template), and a question that breaks its model (shown only that model's template, its titles by
language and its rules). No header is exempt. Not checked: only a selection that shows an ASSISTED box in its options'
preview (rules/assisted.md). The refusal names the question skill the session loads: a caller that loads this module
names its own (main(argv, skill=...)); otherwise the project of the session ($CLAUDE_PROJECT_DIR, else the hook
input's cwd) decides: /question when <project>/.claude/skills/question/SKILL.md is a file, else /caw-question when
<project>/.claude/skills/caw-question/SKILL.md is, else none (the refusal then says to rewrite and call AskUserQuestion
again). So any copy, the one of a workspace or the one of the user settings, names the same skill, and a skill a
workspace turned off is never named. It gates the form of Claude's own questions, never what the person asked: any
internal error, or a hook input it cannot read, lets the question pass (exit 0, no output).

Once per call across scopes: installed both in the user settings and in a workspace (or this repository's root), a
refusal is given once. The copy that speaks first claims it in a marker under the system temp folder
(<tmp>/aiwp-ask-question-format-<uid>/, mode 700); the other stays quiet. A claim keyed by the tool_use_id stands until
pruned (24 h); one whose input has no tool_use_id is keyed by the questions and stands 30 seconds, so the same question
asked again later is checked again. A marker folder it cannot trust is ignored: then both speak, never neither.

build: the spec on stdin, a JSON object:
  {"language": "<the person's preferred language: the Claude Code setting `language`, else the conversation's>",
   "questions": [<one object per question, in order>]}
Each question has "type", "header" (1 to 12 characters), an optional "lead" (one line before the first title) and the
parts of its model; the text of each part is the session's, the titles, their order and layout the builder's:
  decision       "problem", "example", "alternatives" (2 to 4 of {"name", "what", "result"[, "preview"]}, the first the
                 recommended one), "because" (the reason of the recommendation), "question"
  confirmation   "action", "effect", "question", "options" (2 to 4, the first the recommended one)
  choice         "context", "options" (2 to 4, the first the recommended one), "because", "question"
  selection      "context", "items" (what the items are and how to pick), "options" (2 to 4, each may carry
                 "recommended": true), "question"
  information    "needed", "reason", "question", "options" (2 to 4 suggested values, the first the recommended one)
An option is {"label", "description"[, "preview"]}; labels unique within a question, never holding "(Recommended)":
the builder adds " (Recommended)" to the recommended ones. The decision's options are its alternatives (label the
name, description the "result", its first letter in uppercase); its Alternatives lists "<name>: <what>" and
"Result: <result>" for each, a blank line between them; the Recommendation of a decision and a choice is
"<first name>, because <because>.". The titles are those of the language: Portuguese for a value whose word starts
with "portug" or is "pt" (pt-BR), Spanish for one starting with "span" or "espa" or the word "es" (es-419), English
for any other (case and accents ignored). Each title alone on its line followed by ":", its text on the next line, a
blank line before each title from the second; blank lines inside a part are dropped; "name", "what", "result",
"because", a label and a description are made one line. The question ends in "?". Each built question passes the
check's own recognition and option rule before anything is printed. Output: {"calls": [{"questions": [...]}, ...]},
at most 4 questions per call (the limit of AskUserQuestion), or 1 with --one-per-call, in order; each question
{"question", "header", "multiSelect" (true only for a selection), "options": [{"label", "description"[, "preview"]}]}.

Exit codes: check, context, remind: 0 always (a refusal is the JSON decision on stdout). build: 0 built; 1 a question
is invalid (one line per problem on stderr, "error: question <n> (<header>): <what>", nothing on stdout); 2 unreadable
JSON, a spec of the wrong shape or an argument after build other than --one-per-call. Any mode: 2 an unknown
argument.

Example:
  echo '{"language": "english", "questions": [{"type": "confirmation", "header": "Clone",
         "action": "Delete the clone of billing-api.", "effect": "Its folder goes away.", "question": "Delete it now?",
         "options": [{"label": "Delete", "description": "Remove the folder."},
                     {"label": "Keep", "description": "Leave it."}]}]}' |
    python3 -I -B scripts/ask-question-format.py build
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
RESULT_WORDS = ('Result', 'Resultado', 'Resultado')  # the second line of an alternative, by language
BECAUSE_WORDS = ('because', 'porque', 'porque')  # after the recommended name, by language
BECAUSE = tuple(f' (", {word}")' for word in BECAUSE_WORDS)  # the note after Recommendation, by language
RECOMMENDED_SUFFIX = ' (Recommended)'  # the label suffix of a recommended option, in English in every language
MAX_PER_CALL = 4  # the questions of one AskUserQuestion call
# The question skills a refusal may name, in order: the folder of each under <project>/.claude/skills/, and its command.
SKILLS = (('question', '/question'), ('caw-question', '/caw-question'))
MAX_HEADER = 12  # the characters of a header
OPTIONS_RANGE = (2, 4)  # the options of one question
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

CLAIM_WINDOW = 30  # seconds the claim of a check refusal with no tool_use_id stands against another scope's copy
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
        section('Alternatives', 'Alternativas', 'Alternativas', note=tuple(' / ' + w for w in RESULT_WORDS)),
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
    name = LEADING_MARKERS.sub('', normalize(RECOMMENDED.sub(' ', label))).strip()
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


def drain():
    """Reads and drops stdin, so the writer never meets a closed pipe."""
    try:
        if sys.stdin is not None and not sys.stdin.isatty():
            sys.stdin.read()
    except (OSError, ValueError):
        pass


def session_skill(data):
    """The question skill the session loads: the first of SKILLS whose SKILL.md is a file under .claude/skills/ of the
    project ($CLAUDE_PROJECT_DIR, else the cwd of the hook input <data>); None when there is none or on any error."""
    try:
        project = os.environ.get('CLAUDE_PROJECT_DIR') or data.get('cwd')
        if not isinstance(project, str) or not project:
            return None
        for folder, command in SKILLS:
            if os.path.isfile(os.path.join(project, '.claude', 'skills', folder, 'SKILL.md')):
                return command
    except (OSError, ValueError, TypeError, AttributeError):
        return None
    return None


def check(data, skill=None):
    """PreToolUse: refuses the call when a question breaks its model, once per tool call across scopes, naming the
    question skill <skill> to ask again through when one is given."""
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
    if skill:
        again = f"Ask again through {skill}, which builds each question in its model, in the person's language"
    else:
        again = "Rewrite each question in its model, in the person's preferred language, and call AskUserQuestion again"
    emit(
        'PreToolUse',
        permissionDecision='deny',
        permissionDecisionReason=(
            'AskUserQuestion out of its question model. ' + '; '.join(errors) + '. ' + again + ':\n\n' + guides
        ),
    )


class SpecError(Exception):
    """Unreadable JSON or a spec of the wrong shape: a usage error of build (exit 2)."""


# build: the parts of each type in the order of its titles; ALTERNATIVES and OPTIONS_LIST are built from the options.
ALTERNATIVES = object()
OPTIONS_LIST = object()
RECOMMENDATION = object()
TYPES = {
    'decision': (DECISION, ('problem', 'example', ALTERNATIVES, RECOMMENDATION, 'question')),
    'confirmation': (CONFIRMATION, ('action', 'effect', 'question')),
    'choice': (CHOICE, ('context', OPTIONS_LIST, RECOMMENDATION, 'question')),
    'selection': (SELECTION, ('context', 'items', 'question')),
    'information': (INFORMATION, ('needed', 'reason', 'question')),
}
ONE_LINE = ('question', 'because')  # parts made one line; the others keep their lines


def language_index(value):
    """The index in LANGUAGES of the titles for a language setting: Portuguese for a word starting with "portug" or
    the word "pt", Spanish for a word starting with "span" or "espa" or the word "es", English otherwise."""
    for word in re.split(r'[^a-z]+', normalize(value)):
        if word == 'pt' or word.startswith('portug'):
            return 1
        if word == 'es' or word.startswith(('span', 'espa')):
            return 2
    return 0


def lines_of(text):
    """The lines of <text> with their trailing spaces removed and the blank ones dropped."""
    return [line.rstrip() for line in text.strip().splitlines() if line.strip()]


def one_line(text):
    """<text> in one line: its lines stripped and joined by a space."""
    return ' '.join(line.strip() for line in lines_of(text))


def text_part(spec, key, problems, single=False):
    """The text of part <key> of a question spec, cleaned (one line when <single>); None, with the problem added to
    <problems>, when it is missing, not a string or empty."""
    value = spec.get(key)
    if not isinstance(value, str) or not value.strip():
        problems.append(f'"{key}" is missing or empty (a non-empty string)')
        return None
    return one_line(value) if single else '\n'.join(lines_of(value))


def read_options(spec, kind, problems):
    """The options of a question spec as [{label, description[, preview]}, recommended] pairs: a decision's from its
    alternatives (also their results), the others' from "options"; None, with the problems added, when they are
    invalid."""
    key = 'alternatives' if kind == 'decision' else 'options'
    items = spec.get(key)
    if not isinstance(items, list):
        problems.append(f'"{key}" is missing or not a list')
        return None
    low, high = OPTIONS_RANGE
    if not low <= len(items) <= high:
        problems.append(f'"{key}" holds {len(items)}: write {low} to {high}, the recommended one first')
    found, seen, bad = [], set(), len(problems)
    fields = ('name', 'what', 'result') if kind == 'decision' else ('label', 'description')
    for n, item in enumerate(items, 1):
        if not isinstance(item, dict):
            problems.append(f'{key} {n} is not an object')
            continue
        values = {}
        for field in fields:
            value = item.get(field)
            if not isinstance(value, str) or not one_line(value):
                problems.append(f'{key} {n}: "{field}" is missing or empty (a non-empty string)')
            else:
                values[field] = one_line(value)
        if 'preview' in item and not isinstance(item['preview'], str):
            problems.append(f'{key} {n}: "preview" is not a string')
        recommended = item.get('recommended', False)
        if not isinstance(recommended, bool):
            problems.append(f'{key} {n}: "recommended" is not true or false')
        elif recommended and kind != 'selection':
            problems.append(f'{key} {n}: "recommended" belongs to a selection; elsewhere the first one is it')
        label = values.get('name' if kind == 'decision' else 'label')
        if label is None or len(values) < len(fields):
            continue
        if RECOMMENDED.search(label):
            problems.append(f'{key} {n}: "{label}" holds "(Recommended)", which the builder adds')
        if normalize(label) in seen:
            problems.append(f'{key} {n}: the label "{label}" repeats an earlier one')
        seen.add(normalize(label))
        description = capitalized(values['result']) if kind == 'decision' else values['description']
        option = {'label': label, 'description': description}
        if isinstance(item.get('preview'), str):
            option['preview'] = item['preview']
        found.append((option, values, recommended is True))
    return None if len(problems) > bad else found


def capitalized(text):
    """<text> with its first character in uppercase when it is a lowercase letter with a one-letter uppercase."""
    first = text[:1]
    upper = first.upper()
    return upper + text[1:] if first.islower() and len(upper) == 1 else text


def recommendation(name, reason, n):
    """The Recommendation of a decision or a choice in the language LANGUAGES[n]: "<name>, because <reason>."."""
    return f'{name}, {BECAUSE_WORDS[n]} {reason}' + ('' if reason.endswith(('.', '!', '?', '…')) else '.')


def build_question(spec, n):
    """(the AskUserQuestion question, []) for one question spec in the language LANGUAGES[n], or (None, its
    problems)."""
    problems = []
    kind = spec.get('type')
    if not isinstance(kind, str) or kind not in TYPES:
        return None, [f'"type" {kind!r} is unknown: one of ' + ', '.join(TYPES)]
    model, parts = TYPES[kind]
    header = spec.get('header')
    if not isinstance(header, str) or not 1 <= len(header.strip()) <= MAX_HEADER:
        problems.append(f'"header" must be a string of 1 to {MAX_HEADER} characters')
    lead = spec.get('lead')
    if lead is not None and not isinstance(lead, str):
        problems.append('"lead" is not a string')
    texts = {}
    for key in [p for p in parts if isinstance(p, str)] + (['because'] if RECOMMENDATION in parts else []):
        texts[key] = text_part(spec, key, problems, single=key in ONE_LINE)
    question = texts.get('question')
    if question and not question.endswith(QUESTION_MARKS):
        problems.append('"question" does not end in "?"')
    options = read_options(spec, kind, problems)
    if problems:
        return None, problems
    first = options[0][0]['label']
    bodies = []
    for part in parts:
        if part is ALTERNATIVES:
            body = '\n\n'.join(
                f'{v["name"]}: {v["what"]}\n{RESULT_WORDS[n]}: {v["result"]}' for _option, v, _rec in options
            )
        elif part is OPTIONS_LIST:
            body = '\n'.join(f'{o["label"]}: {o["description"]}' for o, _values, _rec in options)
        elif part is RECOMMENDATION:
            body = recommendation(first, texts['because'], n)
        else:
            body = texts[part]
        bodies.append(body)
    text = '\n\n'.join(f'{s["names"][n]}:\n{body}' for s, body in zip(model['sections'], bodies))
    lead = one_line(lead or '')
    if lead:
        text = lead + '\n\n' + text
    built = []
    for index, (option, _values, recommended) in enumerate(options):
        if recommended or (kind != 'selection' and index == 0):
            option = {**option, 'label': option['label'] + RECOMMENDED_SUFFIX}
        built.append(option)
    multi = kind == 'selection'
    found, problem = fit(text, multi)
    if found is not model:
        problem = f'the check reads it as the {found["name"]} model'
    problem = problem or option_problems(text, built, model)
    if problem:
        return None, [f'the built text fails the check: {problem}']
    return {'question': text, 'header': header.strip(), 'multiSelect': multi, 'options': built}, []


def read_spec(stream):
    """The spec of build from <stream>: (the index of its language in LANGUAGES, its questions). SpecError when it is
    not JSON or not of the spec's shape."""
    try:
        spec = json.loads(stream.read())
    except ValueError as error:
        raise SpecError(f'the spec on stdin is not JSON ({error})') from None
    if not isinstance(spec, dict):
        raise SpecError('the spec is not a JSON object')
    if not isinstance(spec.get('language'), str):
        raise SpecError('"language" is missing or not a string (the preferred language; empty for English)')
    questions = spec.get('questions')
    if not isinstance(questions, list) or not questions:
        raise SpecError('"questions" is missing, empty or not a list')
    return language_index(spec['language']), questions


def build(stream, out, err, per_call=MAX_PER_CALL):
    """build: the questions of the spec on <stream> built in their models, printed on <out> as the calls of
    AskUserQuestion, at most <per_call> questions each; the problems on <err>. Returns the exit code."""
    try:
        n, questions = read_spec(stream)
    except SpecError as error:
        print(f'error: usage: build reads a JSON spec on stdin (see --help): {error}', file=err)
        return 2
    built, failed = [], []
    for number, spec in enumerate(questions, 1):
        if not isinstance(spec, dict):
            failed.append(f'error: question {number} (?): not a JSON object')
            continue
        question, problems = build_question(spec, n)
        header = spec.get('header') if isinstance(spec.get('header'), str) else '?'
        failed += [f'error: question {number} ({header}): {problem}' for problem in problems]
        built.append(question)
    if failed:
        print('\n'.join(failed), file=err)
        return 1
    calls = [{'questions': built[i : i + per_call]} for i in range(0, len(built), per_call)]
    print(json.dumps({'calls': calls}, ensure_ascii=False, indent=2), file=out)
    return 0


MODES = ('build', 'check', 'context', 'remind')


def main(argv, skill=None):
    """Runs the mode named by argv[1] (check when none). <skill>: the question skill a refusal names, when the caller
    knows it (a wrapper that loads this module); otherwise the one the session's project loads (session_skill). check,
    context and remind let everything pass on any internal error; build never does."""
    mode = argv[1] if len(argv) > 1 else 'check'
    if mode in ('-h', '--help'):
        print(__doc__.strip())
        return 0
    if mode not in MODES:
        print(f'error: unknown argument {mode!r}; see --help', file=sys.stderr)
        return 2
    if mode == 'build':
        extra = argv[2:]
        if extra not in ([], ['--one-per-call']):
            unknown = ' '.join(arg for arg in extra if arg != '--one-per-call') or ' '.join(extra)
            print(f'error: usage: build takes only --one-per-call, not {unknown!r}; see --help', file=sys.stderr)
            return 2
        return build(sys.stdin, sys.stdout, sys.stderr, 1 if extra else MAX_PER_CALL)
    if mode in ('context', 'remind'):
        drain()
        return 0
    try:
        data = read_input()
        check(data, skill or session_skill(data))
    except Exception:  # noqa: BLE001 - fail open: a format gate never blocks on its own error (BR-5)
        return 0
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
