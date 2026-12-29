"""The commit of a step, checked before it runs: only git add and git commit pass (and the push of git -C <dir> after
them, in a bash -c), and the message follows the format of the side file ("commit": its types, the length of the title,
the last paragraph, what it never holds): once pushed, it stays in the history.

Example:
    not_a_commit(["rm", "-r", "x"])                                               # why, or ""
    wrong(["git", "-C", "clone", "commit", "-m", "wip"], side.config["commit"])   # what to change, or ""
"""

import os
import re
import shlex

from .config import any_of, section

LISTS = section('commit')


def in_shell(line):
    """Whether a command line gives a text to a shell."""
    return len(line) > 2 and os.path.basename(line[0]) in LISTS['shells'] and re.fullmatch(r'-\w*c', line[1])


def commands_of(text):
    """The commands of a text of the shell: [[word]]; what joins them is left out."""
    lexer = shlex.shlex(text, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    found = [[]]
    for word in lexer:
        if re.fullmatch(r'[;&|]+', word):
            found.append([])
        else:
            found[-1].append(word)
    return [line for line in found if line]


def words_of(line):
    """The words of the git commit itself, out of a `bash -c "<commit> && <push>"` too."""
    if in_shell(line):
        return next((words for words in commands_of(line[2]) if 'commit' in words), [])
    return line


def _git(line, commands):
    """Whether a command is git, on a folder or not, with one of these commands and its hooks kept."""
    words = line[3:] if line[:2] == ['git', '-C'] else line[1:]
    if line[:1] != ['git'] or words[:1] == [] or words[0] not in commands:
        return False
    options = words[1 : words.index('--')] if '--' in words else words[1:]
    return words[0] != 'commit' or not any(any_of(LISTS['skipHooks']).fullmatch(one) for one in options)


def not_a_commit(line):
    """Why a command is not the commit of a step; '' when it is."""
    may = '|'.join(LISTS['commands'])
    why = f'only git {may} runs here, with the hooks of the repository: git [-C <dir>] {may} ...'
    if not in_shell(line):
        return '' if _git(line, LISTS['commands']) else why
    outside = re.sub(r"'[^']*'", '', line[2])
    if len(line) > 3 or any_of(LISTS['notInShell']).search(outside) or '\n' in re.sub(r'"[^"]*"', '', outside):
        return f'{why}; in a bash -c, no $, `, redirection, parenthesis or new line out of single quotes'
    try:
        commands = commands_of(line[2])
    except ValueError as error:
        return f'{why}; {error}'
    pushes = [
        words[-1] in LISTS['afterThem'] and words[:-1] in (['git'], ['git', '-C', *words[2:3]]) for words in commands
    ]
    good = [_git(words, LISTS['commands']) or push for words, push in zip(commands, pushes, strict=True)]
    return '' if commands and all(good) else why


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


def commands(entry, rule):
    """How a step gives its commit: the new files first."""
    run = f'{entry} run {{token}} commit -- git -C <clone>'
    return f'{run} commit {sample(rule)} -- <path>..., and for new files, before it: {run} add <path>...'
