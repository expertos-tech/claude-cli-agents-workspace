#!/usr/bin/env python3
"""Hook: every AskUserQuestion follows the decision format.

Usage (hook JSON on stdin):
  python3 -I -B ask-question-format.py context   SessionStart: puts the format and its template in the context, so the
                                                 first question of a session already comes in the format.
  python3 -I -B ask-question-format.py remind    UserPromptSubmit: a one-line reminder on each prompt of the person.
  python3 -I -B ask-question-format.py check     PreToolUse (matcher AskUserQuestion): refuses a question out of the
                                                 format, naming what is wrong, with the template, so Claude rewrites it.
  python3 -I -B ask-question-format.py --help    This text.

The format of the `question` field, each title alone on its line (no number; markdown markers and a trailing colon
allowed), a blank line before each title from the second, text right below each title:
  [an optional one-line context]
  Problem identified / Example / Alternatives / Recommendation / Decision
Alternatives holds at least two alternatives, each a line "<name>: <what it is>" followed by a line
"Result: <what happens>"; the Decision ends in "?". The titles are recognized in English, Portuguese and Spanish, case
and accents ignored.

Not checked: the checkbox selections of /run-tools and of the rounds of /import-workspace (multiSelect, with the
header `Tools` or `Round` their skills give) and a selection that shows an ASSISTED box in its options' preview
(rules/assisted.md): their form is defined by their own procedure. Any other multiSelect question is checked.

Once per session across scopes: installed both in the user settings and in a workspace (or this repository's root),
each moment acts once. The copy that speaks first claims the event in a marker under the system temp folder
(<tmp>/aiwp-ask-question-format-<uid>/, mode 700); the other stays quiet. A marker folder it cannot trust is ignored:
then both speak, never neither.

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

# The titles in order: the label shown in messages, and every spelling recognized (normalized: no accents, lowercase).
SECTIONS = [
    ('Problem identified', ['problem identified', 'identified problem', 'problema identificado', 'problem']),
    ('Example', ['example', 'concrete example', 'exemplo', 'exemplo concreto', 'ejemplo', 'ejemplo concreto']),
    ('Alternatives', ['alternatives', 'alternativas']),
    ('Recommendation', ['recommendation', 'recomendacao', 'recomendacion']),
    ('Decision', ['decision', 'decision requested', 'decisao', 'decisao solicitada', 'decision solicitada']),
]
RESULT = r'(?:result|resultado)'
QUESTION_MARKS = ('?', '？', '؟')  # ASCII, full-width, Arabic
MARKERS = r'[\s#*_`<>/b]*'  # markdown or <b> around a title
ASSISTED_BOX = '╭─ ASSISTED'  # the first line of a box of rules/assisted.md
# The headers of the checkbox selections a product procedure defines: /run-tools and the rounds of /import-workspace.
SELECTION_HEADERS = ('Tools', 'Round')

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
<the recommended alternative>, because <a reason tied to the example>.

Decision:
<the question, ending in ?>"""

TITLES_BY_LANGUAGE = """Titles by language (write them in the person's preferred language: the Claude Code setting
`language`, else the language of the conversation; any other language uses the English titles):
- English: Problem identified / Example / Alternatives / Result / Recommendation (", because") / Decision
- Portuguese: Problema identificado / Exemplo / Alternativas / Resultado / Recomendação (", porque") / Decisão
- Spanish: Problema identificado / Ejemplo / Alternativas / Resultado / Recomendación (", porque") / Decisión"""

RULES = """Rules:
- Each title alone on its line, with no number, and its text on the line below.
- A blank line before each title and between the alternatives.
- In Alternatives, each one takes two lines: "<Name>: <what it is>" and "Result: <...>". The name is the option's label.
- The example is about the real case (data, file, command, value), never about the question itself.
- The recommended option comes first, with "(Recommended)" in its label, and matches the Recommendation.
- Write the question and the options in the person's preferred language.
- Not checked: the checkbox selections of /run-tools and /import-workspace and the ASSISTED boxes."""

REMINDER = (
    "Reminder: AskUserQuestion needs the decision format in its question field, in the person's preferred language. "
    'Titles alone on their line, no number, text below, a blank line between them: Problem identified / Example (a '
    'real case) / Alternatives (each: "<Name>: <what it is>" + "Result: <...>") / Recommendation / Decision (ending '
    'in ?).'
)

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


TITLES = [title_regex(keys) for _, keys in SECTIONS]
RESULT_LINE = re.compile(rf'^[\s*_]*{RESULT}[\s*_]*:')


def problems(question):
    """What breaks the format in one question text, as a short sentence, or None when it is in the format."""
    lines = normalize(question).split('\n')
    idx = [next((i for i, line in enumerate(lines) if rx.match(line)), None) for rx in TITLES]
    missing = [SECTIONS[n][0] for n, i in enumerate(idx) if i is None]
    if missing:
        return 'missing titles (each alone on its line, no number, text on the line below): ' + ', '.join(missing)
    if idx != sorted(idx):
        return 'the titles are out of order'
    glued = [SECTIONS[n][0] for n in range(1, len(SECTIONS)) if lines[idx[n] - 1].strip()]
    if glued:
        return 'no blank line before: ' + ', '.join(glued)
    empty = [SECTIONS[n][0] for n, i in enumerate(idx) if i + 1 >= len(lines) or not lines[i + 1].strip()]
    if empty:
        return 'no text right below the title: ' + ', '.join(empty)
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
    decision = [line.strip() for line in lines[idx[4] + 1 :] if line.strip()]
    if not decision[-1].endswith(QUESTION_MARKS):
        return 'the Decision does not end in "?"'
    return None


def exempt(question):
    """True for a question whose form a product procedure defines: the multiSelect selection of /run-tools or of a
    round of /import-workspace (header Tools or Round), or an ASSISTED box."""
    if question.get('multiSelect') is True and question.get('header') in SELECTION_HEADERS:
        return True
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
    """SessionStart: the format, its template and its rules, once per session start across scopes."""
    if not claim(data, 'SessionStart', str(data.get('source') or ''), CLAIM_WINDOW):
        return
    emit(
        'SessionStart',
        additionalContext=(
            'Every AskUserQuestion call goes through a hook that refuses a question out of the decision format, in '
            'its question field. Write each question in this format from the first call:\n\n'
            + TEMPLATE
            + '\n\n'
            + TITLES_BY_LANGUAGE
            + '\n\n'
            + RULES
        ),
    )


def remind(data):
    """UserPromptSubmit: the one-line reminder, once per prompt across scopes."""
    prompt = str(data.get('prompt') or '')
    if not claim(data, 'UserPromptSubmit', hashlib.sha256(prompt.encode('utf-8')).hexdigest(), CLAIM_WINDOW):
        return
    emit('UserPromptSubmit', additionalContext=REMINDER)


def check(data):
    """PreToolUse: refuses the call when a question breaks the format, once per tool call across scopes."""
    tool_input = data.get('tool_input') or {}
    questions = tool_input.get('questions') or []
    errors = []
    for n, question in enumerate(questions, 1):
        if not isinstance(question, dict) or exempt(question):
            continue
        problem = problems(str(question.get('question') or ''))
        if problem:
            errors.append(f'question {n} ({question.get("header", "?")}): {problem}')
    if not errors:
        return
    key = str(data.get('tool_use_id') or json.dumps(tool_input, sort_keys=True))
    if not claim(data, 'PreToolUse', key, None):
        return
    emit(
        'PreToolUse',
        permissionDecision='deny',
        permissionDecisionReason=(
            'AskUserQuestion out of the decision format. '
            + '; '.join(errors)
            + ". Rewrite each question in this format, in the person's preferred language, and call AskUserQuestion "
            'again:\n\n' + TEMPLATE + '\n\n' + TITLES_BY_LANGUAGE + '\n\n' + RULES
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
