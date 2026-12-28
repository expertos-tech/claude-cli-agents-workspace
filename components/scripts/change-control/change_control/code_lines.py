"""What the lines of a shell or Python text are: prose or code, the conditions they run under, the options and the
functions they are about.

prose_lines() finds the lines that are not code (comments, here-document bodies, docstrings); enclosing_conditions()
the conditions each line runs under (if, elif, else, a case arm, a loop); subject_options() the options at the head of
a line's paragraph (a help entry); option_refs() the options a text names, by their name or a variable of it;
is_guard() whether a line is itself a condition or an option's assignment; accepted_options() the options a script
takes; enclosing_functions() the functions a change touched; definitions() the top-level functions a text defines.
prose_lines() and enclosing_conditions() keep their answers per text.

Alone, with the folder ./change-control/ on sys.path:

    from change_control.code_lines import accepted_options, definitions, prose_lines
    with open('/srv/acme/bin/deploy.sh', encoding='utf-8') as handle:
        text = handle.read()
    print(sorted(accepted_options('shell', text)))   # ['--dry-run', '--region']: its case arms
    print(definitions('shell', text))                # {'notify': 12}: name and line of each top-level function
    print(sorted(prose_lines('shell', text)))        # its comment and here-document lines
"""

import functools
import re

from .patterns import OPTION


@functools.cache
def prose_lines(kind, text):
    """The line numbers of a code text that are not code: comments, here-document bodies, Python docstrings."""
    prose, lines, delimiter, quote = set(), (text or '').split('\n'), None, None
    for number, line in enumerate(lines, 1):
        stripped = line.strip()
        if delimiter is not None:
            prose.add(number)
            if stripped == delimiter:
                delimiter = None
            continue
        if quote is not None:
            prose.add(number)
            if line.count(quote) % 2 == 1:
                quote = None
            continue
        if kind == 'python':
            for mark in ('"""', "'''"):
                if line.count(mark) % 2 == 1:
                    quote = mark
                    prose.add(number)
                    break
            if quote is not None:
                continue
            if stripped.startswith(('"""', "'''")) and line.count(stripped[:3]) >= 2:
                prose.add(number)
                continue
        if kind == 'shell':
            here = re.search(r'(?<!<)<<-?\s*([\'"]?)([A-Za-z_]\w*)\1', line)
            if here:
                delimiter = here.group(2)
        if (stripped.startswith('#') and not stripped.startswith('#!')) or stripped.startswith('//'):
            prose.add(number)
    return prose


def subject_options(kind, text, number):
    """The options a line is about: those at the head of its paragraph (a help entry, a case arm), none when its
    paragraph has no option at its head."""
    lines = (text or '').split('\n')
    for i in range(min(number, len(lines)), max(number - 15, 0), -1):
        line = lines[i - 1]
        if not line.strip():
            return set()
        head = re.match(r'^\s{0,6}((?:\[?--?[a-z][\w-]*\]?(?:[ =][<\[][^>\]]*[>\]])?[ ,|/]*)+)', line)
        if head:
            return set(OPTION.findall(head.group(1))[:1])
        if kind == 'shell' and i != number and line.strip().endswith(';;'):
            return set()
    return set()


@functools.cache
def enclosing_conditions(kind, text):
    """For each line number, the texts of the conditions it runs under: the if, elif or else (its if's condition), the
    case arm and the loop that hold it (shell); the if, elif, else and while above it by indentation (Python)."""
    lines, result, stack = (text or '').split('\n'), {}, []
    prose = prose_lines(kind, text)
    if kind == 'shell':
        for number, line in enumerate(lines, 1):
            result[number] = tuple(t for k, t in stack if k != 'func')
            s = line.strip()
            if number in prose or not s:
                continue
            if re.match(r'^(if|while|until|for)\b', s) and not re.search(r'\b(fi|done)\s*;?\s*$', s):
                stack.append(('if' if s.startswith('if') else 'loop', s))
            elif re.match(r'^elif\b', s) and stack:
                stack[-1] = ('if', s)
            elif re.match(r'^(fi|done)\b', s) and stack:
                stack.pop()
            elif re.match(r'^case\b.*\bin\s*$', s):
                stack.append(('case', s))
            elif re.match(r'^esac\b', s):
                while stack and stack[-1][0] == 'arm':
                    stack.pop()
                if stack and stack[-1][0] == 'case':
                    stack.pop()
            elif stack and stack[-1][0] == 'case' and re.match(r'^[^()]+\)', s) and not s.endswith(';;'):
                stack.append(('arm', s))
            elif s.endswith(';;') and stack and stack[-1][0] == 'arm':
                stack.pop()
            elif re.match(r'^(function\s+)?[\w:-]+\s*\(\)\s*\{?\s*$', s):
                stack.append(('func', ''))
            elif s == '}' and stack and stack[-1][0] == 'func':
                stack.pop()
    elif kind == 'python':
        for number, line in enumerate(lines, 1):
            s = line.strip()
            if number in prose or not s:
                result[number] = result.get(number - 1, ())
                continue
            indent = len(line) - len(line.lstrip())
            popped = None
            while stack and stack[-1][0] >= indent:
                popped = stack.pop()
            result[number] = tuple(t for _, t in stack if t)
            m = re.match(r'^(if|elif|else|while|for|with|try|except|finally|def|class|async def)\b.*:\s*(#.*)?$', s)
            if m:
                word = m.group(1)
                if word in ('if', 'while'):
                    stack.append((indent, s))
                elif word in ('elif', 'else'):
                    stack.append((indent, (popped[1] if popped else '') + ' ' + s))
                else:
                    stack.append((indent, ''))
    return result


def option_refs(text, options):
    """The options a text refers to by name: the option itself, a variable or attribute of that name, a literal of
    it, a case arm of it."""
    found = {o for o in options if re.search(r'(?<![\w-])' + re.escape(o) + r'(?![\w-])', text)}
    for option in options:
        for name in {option[2:], option[2:].replace('-', '_')}:
            if len(name) < 3:
                continue
            e = re.escape(name)
            pattern = (
                r'\$\{?'
                + e
                + r'\b|\b'
                + e
                + r'=|=\s*["\']?'
                + e
                + r'\b|\b'
                + e
                + r'\)|["\']'
                + e
                + r'["\']'
                + r'|\bargs\.'
                + e
                + r'\b'
            )
            if re.search(pattern, text):
                found.add(option)
    return found


def is_guard(kind, line):
    """Whether a code line is itself a condition or an assignment of an option's state: its own text then scopes it."""
    s = line.strip()
    if re.match(r'^(if|elif|while|until)\b', s) or re.search(r'\[\[? |\btest ', s):
        return True
    if re.match(r'^(local\s+|export\s+|readonly\s+)?[A-Za-z_]\w*=', s) or re.match(r'^[^()]+\)\s', s + ' '):
        return True
    return kind == 'python' and bool(re.match(r'^[\w.]+\s*=', s))


def enclosing_functions(change):
    """The functions whose code the change touched (word changes on code lines), for a shell or Python file."""
    names = set()
    lines = (change.new_text or '').split('\n')
    prose = prose_lines(change.kind, change.new_text)
    define = (
        re.compile(r'^\s*(?:function\s+)?([A-Za-z_][\w:-]*)\s*\(\)\s*\{?')
        if change.kind == 'shell'
        else re.compile(r'^\s*(?:async\s+)?def\s+([A-Za-z_]\w*)\s*\(')
    )
    for number in sorted(change.word_new - prose):
        for i in range(min(number, len(lines)), 0, -1):
            line = lines[i - 1]
            m = define.match(line)
            if m:
                names.add(m.group(1))
                break
            if change.kind == 'shell' and line.startswith('}') and i != number:
                break
            if change.kind == 'python' and line and not line[0].isspace() and i != number:
                break
    return {n for n in names if n not in ('main', 'usage', '__init__')}


def accepted_options(kind, text):
    """The options a script takes: its case arms (shell) or its add_argument and argv tests (Python); every option
    it names when it shows no such place."""
    text = text or ''
    found = set()
    if kind == 'shell':
        for arm in re.findall(r'^\s*(--?[\w-]+(?:=\*)?(?:\s*\|\s*--?[\w-]+(?:=\*)?)*)\s*\)', text, re.M):
            found |= set(OPTION.findall(arm))
    elif kind == 'python':
        found = set(re.findall(r"""add_argument\([^)]*?['"](--[a-z][\w-]*)['"]""", text))
        found |= set(re.findall(r"""['"](--[a-z][\w-]*)['"]\s*(?:in\b|==|\))""", text))
    return found or set(OPTION.findall(text))


def definitions(kind, text):
    """The names of the top-level functions a shell or Python text defines, with their line numbers."""
    define = (
        re.compile(r'^(?:function\s+)?([A-Za-z_][\w:-]*)\s*\(\)\s*\{?')
        if kind == 'shell'
        else re.compile(r'^(?:async\s+)?def\s+([A-Za-z_]\w*)\s*\(')
        if kind == 'python'
        else None
    )
    found = {}
    if define:
        prose = prose_lines(kind, text)
        for number, line in enumerate((text or '').split('\n'), 1):
            m = define.match(line)
            if m and number not in prose and m.group(1) not in ('main', 'usage') and not m.group(1).startswith('__'):
                found.setdefault(m.group(1), number)
    return found
