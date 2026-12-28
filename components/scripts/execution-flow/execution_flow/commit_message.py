"""The message of a commit, checked before the commit runs: once pushed, it stays in the history. The format is the one
of the side file ("commit": its types, the length of the title, the last paragraph, what it never holds).

Example:
    wrong(["git", "-C", "clone", "commit", "-m", "wip"], side.config["commit"])   # what to change, or ""
"""

import os
import re
import shlex


def words_of(line):
    """The words of the git commit itself, out of a `bash -c "<commit> && <push>"` too."""
    if len(line) > 2 and os.path.basename(line[0]) in ('bash', 'sh') and re.fullmatch(r'-\w*c', line[1]):
        lexer = shlex.shlex(line[2], posix=True, punctuation_chars=True)
        lexer.whitespace_split = True
        line, words = [], list(lexer)
        for word in [*words, ';']:
            if re.fullmatch(r'[;&|]+', word):
                if 'commit' in line:
                    return line
                line = []
            else:
                line.append(word)
        return []
    return line


def message(line):
    """The message a git commit line gives (-m, -F); None with none, as in a merge that keeps the one of git."""
    words, parts, folder = words_of(line), [], '.'
    if 'commit' not in words:
        return None
    for index, word in enumerate(words):
        value = words[index + 1] if index + 1 < len(words) else ''
        if word == '--':
            break
        if word == '-C':
            folder = value
        elif word == '--message' or re.fullmatch(r'-[a-zA-Z]*m', word):
            parts.append(value)
        elif word.startswith('--message='):
            parts.append(word.partition('=')[2])
        elif word in ('-F', '--file') or word.startswith('--file='):
            path = word.partition('=')[2] or value
            with open(os.path.join(folder, path), encoding='utf-8') as file:
                parts.append(file.read())
    return '\n\n'.join(parts) if parts else None


def wrong(line, rule):
    """What a message has against the format, one line each; '' with nothing."""
    text = message(line)
    if text is None:
        return ''
    title, _, body = text.strip().partition('\n')
    found = []
    if not re.fullmatch(rf'({"|".join(rule["types"])})(\([\w./-]+\))?!?: \S(.*[^.\s])?', title):
        found.append(
            f'the title is <type>(<scope>): <summary>, with no final period; types: {", ".join(rule["types"])}'
        )
    if len(title) > rule['title']:
        found.append(f'the title has {len(title)} characters, of {rule["title"]} at most')
    if not re.search(r'^- \S', body, re.MULTILINE):
        found.append('the body has no line "- <what changed and why>"')
    if not text.strip().endswith(rule['last']):
        found.append(f'the last paragraph is not {rule["last"]}')
    found += [f'it holds "{never}"' for never in rule['never'] if never.lower() in text.lower()]
    return '\n'.join(f'- {line}' for line in found)


def sample(rule, quote='"'):
    """The -m of a message in the format, to show at the step."""
    parts = ('<type>(<scope>): <summary in English>', '- <what changed and why>', rule['last'])
    return ' '.join(f'-m {quote}{part}{quote}' for part in parts)
