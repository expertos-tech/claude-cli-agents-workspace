#!/usr/bin/env python3
"""shell-line: read a shell line and say each path it touches and whether it reaches anything remote.

Usage:
  shell-line.py --cwd <folder> [--home <folder>] [--json] [--dry-run] (<line> | --file <file>)

Inputs:
  <line>             the shell line, one argument (it may hold line breaks: here-documents, several commands)
  --file <file>      the line read from a file instead, - for stdin
  --cwd <folder>     the folder the line runs from; an absolute path
  --home <folder>    the home folder ~ stands for; an absolute path. Without it, ~ is unknown
  --json             the same report as JSON, keys sorted
  --dry-run          accepted: it is read-only and runs as usual

What it reads, from the line alone: it never runs it, never reads a file it names, never looks at the disk.
  quotes         single, double, $'...' and backslashes: a word is its text with the quotes removed
  substitutions  $(...), backticks, <(...) and >(...): their commands are read as commands of their own, run from the
                 folder of the command holding them; $((...)) and ${...} stay whole in their word
  separators     && || ; & | |& and line breaks; ( ) subshells, whose cd stays inside; { }, if, while, until, for,
                 case and function definitions
  redirections   [n]> [n]>> [n]< [n]<> [n]>| [n]>& [n]<& &> &>> {name}>; here-documents << and <<- (a delimiter
                 not quoted runs the substitutions of the body) and here-strings <<<, whose text is no path
  assignments    NAME=value before a command (its environment) or alone (the line's variables)
  wrappers       env (-C, -S), sudo and doas (-D), su, runuser, chroot, nohup, setsid, nice, ionice, time, timeout,
                 command, builtin, exec, stdbuf, xargs, flock, watch, uv run, poetry run, pipenv run, pdm run,
                 bundle exec: removed, so the command they run is the one read
  read again     bash, sh, zsh, dash, ksh -c <text>; eval; su -c, flock -c, watch; a shell fed a here-document, a
                 here-string or a file written on the line; a file written on the line by a here-document, then run
                 or sourced. A text that cannot be read, or one read from a pipe, is NOT READ
  cd             cd, pushd and popd move the folder of the commands after them on the line
  remote         a command that runs on another machine or container (ssh, mosh, docker exec...) or reaches a remote
                 system or acts outside the folder by what it is (git push, curl, npm publish, a global install)

What it prints, in the order the commands run:
  LINE: read in full | NOT READ: <why>
  COMMAND <n>: <the command, wrappers removed>
    from: the line | $(...) | bash -c | eval | ...     where the command was read
    folder: <the folder it runs in> | unknown
    wrappers, assignments: <what was removed before the command> | none
    remote: no | yes, <why>
    paths: one line per word that may name a path: <how> <word> -> <absolute path> | unknown (<why>)
  NOT READ: <the text read again that could not be read>

Loaded as a module (importlib, from its path), it is the command-line parser of the judge of place of workbranch:
walk(line, cwd, shared) and the helpers word_stays, reaches_out, removes_git, plain_words, first_operand,
resolve_folder, with the constants TOKEN_SEPARATORS, URL, UNCLEAR_WRAPPERS, WHOLE_CLONE, SAFE_TARGETS and MAX_TEXTS.

Exit: 0 the line was read in full; 1 the line, or a text in it read again as a command, could not be read; 2 a usage
error (a missing or relative folder, no line, a file that cannot be read).

Examples:
  shell-line.py --cwd /srv/billing-api 'cd src && pytest ../tests > /tmp/out.txt'
  shell-line.py --cwd /srv/billing-api --home /home/acme --json 'git push origin HEAD; cat ~/.netrc'
  shell-line.py --cwd /srv/billing-api --file - < line.txt
"""

import argparse
import json
import os
import re
import shlex
import sys

USAGE = 'usage: shell-line.py --cwd <folder> [--home <folder>] [--json] [--dry-run] (<line> | --file <file>) (--help)'

# ---------- The contract of the judge of place (workbranch/place.py) ----------

# What splits a word into pieces of text: a word holding one is a text, not one path.
TOKEN_SEPARATORS = re.compile(r'[\s;&|<>()]')
URL = re.compile(r'^[A-Za-z][A-Za-z0-9+.-]*://')
WILDCARDS = '*?['
# The budget of texts read again as commands (bash -c, eval...) in one line, nested ones included.
MAX_TEXTS = 8
SAFE_TARGETS = frozenset({'/dev/null', '/dev/stdout', '/dev/stderr', '/dev/tty', '-'})
# Wrappers that run the command as another user, under another root, under a lock, repeatedly, or on arguments the
# line does not show.
UNCLEAR_WRAPPERS = frozenset({'sudo', 'doas', 'su', 'runuser', 'chroot', 'xargs', 'flock', 'parallel', 'watch'})
# Commands that delete or move a whole folder.
WHOLE_CLONE = frozenset({'rm', 'mv', 'rmdir'})
REMOTE_RUNNERS = frozenset({'ssh', 'mosh'})
SECRET = re.compile(r'^(\.env(\..*)?|.*\.pem|id_[a-z0-9]+|\.netrc|local\.settings\.json)$')
# Commands that reach a remote system by what they are, and the subcommands or flags that do for the others.
REMOTE_COMMANDS = frozenset({
    'scp', 'sftp', 'rsync', 'curl', 'wget', 'nc', 'ncat', 'socat', 'telnet', 'ftp', 'lftp', 'twine', 'gh', 'glab',
    'aws', 'az', 'gcloud', 'gsutil', 'kubectl', 'helm', 'docker', 'podman', 'psql', 'mysql', 'mongosh', 'redis-cli',
    'sqlcmd', 'terraform', 'rclone',
})  # fmt: skip
REMOTE_SUBCOMMANDS = {
    'git': {'push', 'fetch', 'pull', 'clone', 'remote', 'config', 'submodule', 'ls-remote', 'send-email', 'send-pack',
            'receive-pack', 'fetch-pack', 'upload-pack', 'upload-archive', 'http-push', 'http-fetch', 'imap-send',
            'daemon', 'svn', 'p4', 'request-pull', 'for-each-repo'},
    'npm': {'publish', 'config', 'login', 'adduser', 'unpublish', 'deprecate', 'owner', 'access', 'token'},
    'yarn': {'publish', 'npm', 'config', 'global'},
    'pnpm': {'publish', 'config'},
    'cargo': {'publish', 'login', 'install', 'yank', 'owner'},
    'mvn': {'deploy'},
    'gradle': {'publish'},
    'poetry': {'publish'},
    'go': {'install'},
    'dotnet': {'nuget'},
}  # fmt: skip
GLOBAL_FLAGS = {
    'npm': ('-g', '--global', '--location=global'),
    'pip': ('--user', '--target', '--prefix', '--root'),
    'pip3': ('--user', '--target', '--prefix', '--root'),
}
# The git subcommands that reach a remote only in some forms, and the word that says so. An option is matched from its
# shortest form git takes (--r for the --remote of archive).
GIT_REMOTE_FORMS = {
    'archive': re.compile(r'--r'),
    'subtree': re.compile(r'(push|pull|add)$'),
    'lfs': re.compile(r'(push|pull|fetch|clone|install|uninstall|update|locks?|unlock|prune)$'),
    'maintenance': re.compile(r'(start|stop|register|unregister)$|(--task=)?prefetch$'),
}
GIT_OPTIONS_WITH_VALUE = ('-C', '-c', '--git-dir', '--work-tree')

# ---------- The grammar read ----------

SEPARATORS = (';;&', '&&', '||', ';;', ';&', '|&', ';', '|', '&', '(', ')')
PIPES = ('|', '|&')
REDIRECT = re.compile(r'(\d+|\{[A-Za-z_][A-Za-z0-9_]*\})?(&>>|&>|>>|>&|<&|<<<|<<-|<<|<>|>\||>|<)')
ASSIGNMENT = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*(\[[^\]]*\])?\+?=')
NAME_EQUALS = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*(\[[^\]]*\])?\+?=$')
# Reserved words that may open a command, before the command itself; the closers that end a compound.
OPENERS = frozenset({'!', 'if', 'then', 'else', 'elif', 'do', 'while', 'until', '{', 'time'})
CLOSERS = frozenset({'done', 'fi', 'esac', '}'})
SHELLS = frozenset({'bash', 'sh', 'zsh', 'dash', 'ksh', 'mksh', 'ash'})
WRITES = ('>', '>>', '>|', '&>', '&>>', '<>')
ANSI_C = {'a': '\a', 'b': '\b', 'e': '\x1b', 'E': '\x1b', 'f': '\f', 'n': '\n', 'r': '\r', 't': '\t', 'v': '\v',
          '\\': '\\', "'": "'", '"': '"', '?': '?'}  # fmt: skip
EXTGLOB = '@!+*?'
UNKNOWN_HOME = object()


class Word:
    """A word of the line: value (quotes removed, substitutions kept whole), raw (as written), quoted (a quote or a
    backslash in it) and subs (the token lists of the commands its substitutions run)."""

    __slots__ = ('quoted', 'raw', 'subs', 'value')

    def __init__(self, value, raw, quoted, subs):
        """Keeps the parts of the word."""
        self.value, self.raw, self.quoted, self.subs = value, raw, quoted, subs

    def keyword(self):
        """The word as a reserved word: its value when it is written with no quote, else None."""
        return None if self.quoted else self.value


class _Lexer:
    """The tokens of a text: ('word', Word), ('sep', operator), ('redir', operator, Word), ('heredoc', info),
    ('herestring', operator, Word) and ('pattern', Word) for the patterns of a case. With sub, it reads the inside of
    a $( or <( up to its closing parenthesis, left at self.i. Raises ValueError for what cannot be read."""

    def __init__(self, text, start=0, sub=False):
        """Starts at start of text."""
        self.text, self.i, self.n, self.sub = text, start, len(text), sub
        self.tokens, self.pending, self.cases = [], [], []
        self.depth, self.start, self.after_for, self.dbracket = 0, True, False, False

    def emit(self, token, start):
        """Adds a token; start says whether a command starts after it."""
        self.tokens.append(token)
        self.start = start

    def lex(self):
        """The tokens of the text (class docstring)."""
        text, n = self.text, self.n
        while self.i < n:
            char = text[self.i]
            if char == '\\' and text[self.i + 1 : self.i + 2] == '\n':
                self.i += 2
            elif char in ' \t\r':
                self.i += 1
            elif char == '#':
                end = text.find('\n', self.i)
                self.i = n if end < 0 else end
            elif char == '\n':
                self.i += 1
                self.newline()
            elif self.dbracket:
                self.dbracket_word()
            elif self.cases and self.cases[-1] == 'pattern':
                self.pattern()
            elif (self.start or self.after_for) and text.startswith('((', self.i):
                start = self.i
                subs, self.i = self.balanced(self.i + 2, '))')
                raw = text[start : self.i]
                self.after_for = False
                self.emit(('word', Word(raw, raw, True, subs)), False)
            else:
                done = self.operator()
                if done == 'end':
                    return self.tokens
                if done is None:
                    self.word()
        if self.sub:
            raise ValueError('an open $( or <(')
        if self.depth:
            raise ValueError('an open (')
        if self.cases:
            raise ValueError('a case with no esac')
        if self.dbracket:
            raise ValueError('a [[ with no ]]')
        return self.tokens

    def operator(self):
        """Reads a redirection or a separator at self.i: 'read', 'end' at the parenthesis that closes a substitution,
        None when neither starts there."""
        text = self.text
        self.after_for = False
        redirect = REDIRECT.match(text, self.i)
        if redirect and not (redirect.group(2) in '<>' and text[redirect.end() : redirect.end() + 1] == '('):
            self.redirect(redirect)
            return 'read'
        sep = next((op for op in SEPARATORS if text.startswith(op, self.i)), None)
        if sep is None:
            return None
        if sep == ')':
            if self.depth == 0:
                if self.sub and not self.cases:
                    return 'end'
                raise ValueError('a ) that closes nothing')
            self.depth -= 1
            self.i += 1
            self.emit(('sep', ')'), False)
            return 'read'
        self.i += len(sep)
        if sep == '(':
            self.depth += 1
        elif sep.startswith(';;') or sep == ';&':
            if self.cases and self.cases[-1] == 'body':
                self.cases[-1] = 'pattern'
            sep = ';'
        self.emit(('sep', sep), True)
        return 'read'

    def word(self):
        """Reads a word at self.i, following the reserved words that change how the next tokens read."""
        found, self.i = self.read_word(self.i)
        if found is None:
            raise ValueError(f'cannot read {self.text[self.i]!r}')
        keyword = found.keyword()
        if self.start and keyword == 'case':
            self.cases.append('head')
            self.emit(('word', found), False)
        elif self.cases and self.cases[-1] == 'head' and keyword == 'in':
            self.cases[-1] = 'pattern'
            self.emit(('word', found), False)
            self.emit(('sep', ';'), True)
        elif self.start and keyword == 'esac' and self.cases:
            self.cases.pop()
            self.emit(('word', found), False)
        elif self.start and keyword == '[[':
            self.dbracket = True
            self.emit(('word', found), False)
        elif self.start and keyword in OPENERS:
            self.emit(('word', found), True)
        elif self.start and keyword == 'for':
            self.emit(('word', found), False)
            self.after_for = True
        else:
            self.emit(('word', found), False)

    def redirect(self, match):
        """Reads a redirection and its target; a here-document waits for its body after the next line break."""
        operator = (match.group(1) or '') + match.group(2)
        self.i = match.end()
        while self.i < self.n and self.text[self.i] in ' \t':
            self.i += 1
        target, self.i = self.read_word(self.i)
        if target is None:
            raise ValueError(f'the redirection {operator} has no target')
        kind = match.group(2)
        if kind in ('<<', '<<-'):
            info = {'op': operator, 'delimiter': target.value, 'expand': not target.quoted, 'strip': kind == '<<-',
                    'body': '', 'subs': []}  # fmt: skip
            self.pending.append(info)
            self.emit(('heredoc', info), False)
        elif kind == '<<<':
            self.emit(('herestring', operator, target), False)
        else:
            self.emit(('redir', operator, target), False)

    def newline(self):
        """A line break: a separator (none after an operator that asks for more), then the bodies of the
        here-documents opened on the line just ended."""
        last = self.tokens[-1] if self.tokens else None
        in_pattern = self.cases and self.cases[-1] == 'pattern'
        if not in_pattern and not (last and last[0] == 'sep' and last[1] in ('|', '|&', '&&', '||', '(')):
            self.emit(('sep', '\n'), True)
        text, n = self.text, self.n
        for info in self.pending:
            lines = []
            while self.i < n:
                end = text.find('\n', self.i)
                end = n if end < 0 else end
                line = text[self.i : end]
                self.i = min(end + 1, n)
                if (line.lstrip('\t') if info['strip'] else line) == info['delimiter']:
                    break
                lines.append(line.lstrip('\t') if info['strip'] else line)
            info['body'] = ''.join(line + '\n' for line in lines)
            if info['expand']:
                info['subs'] = _Lexer(info['body']).scan()
        self.pending = []

    def pattern(self):
        """Reads the patterns of a case up to the ) that opens their commands, or its esac."""
        char = self.text[self.i]
        if char in '(|':
            self.i += 1
        elif char == ')':
            self.i += 1
            self.cases[-1] = 'body'
            self.emit(('sep', ';'), True)
        elif char in ';&<>':
            raise ValueError(f'a case pattern cannot hold {char!r}')
        else:
            found, self.i = self.read_word(self.i)
            if found is None:
                raise ValueError(f'cannot read {char!r}')
            if found.keyword() == 'esac':
                self.cases.pop()
                self.emit(('word', found), False)
            else:
                self.emit(('pattern', found), False)

    def dbracket_word(self):
        """Reads a word inside [[ ]], where < > ( ) && || are words; ]] ends it."""
        found, i = self.read_word(self.i)
        if found is None:
            i = self.i
            while i < self.n and self.text[i] in '<>()&|!=':
                i += 1
            raw = self.text[self.i : i]
            found = Word(raw, raw, False, [])
        self.i = i
        if found.keyword() == ']]':
            self.dbracket = False
        self.emit(('word', found), False)

    def read_word(self, i):
        """(the Word starting at i, the index after it), or (None, i) when no word starts there."""
        text, n, start = self.text, self.n, i
        value, subs, quoted = [], [], False
        while i < n:
            char, ahead = text[i], text[i + 1 : i + 2]
            if char in ' \t\r\n':
                break
            if char in '<>' and ahead == '(' and i == start:
                tokens, i = self.substitution(i + 1)
                subs.append(tokens)
                value.append(text[start:i])
            elif char in EXTGLOB and ahead == '(':
                inner, end = self.balanced(i + 2, ')')
                subs += inner
                value.append(text[i:end])
                i = end
            elif char == '(' and NAME_EQUALS.match(''.join(value)) and not quoted:
                inner, end = self.balanced(i + 1, ')')
                subs += inner
                value.append(text[i:end])
                i = end
            elif char in ';&|()<>':
                break
            elif char == "'":
                end = text.find("'", i + 1)
                if end < 0:
                    raise ValueError('an open single quote')
                value.append(text[i + 1 : end])
                quoted, i = True, end + 1
            elif char == '"':
                part, inner, i = self.double_quoted(i + 1)
                value.append(part)
                subs += inner
                quoted = True
            elif char == '\\':
                if ahead == '\n':
                    i += 2
                    continue
                value.append(ahead or '\\')
                quoted, i = True, i + 2
            elif char == '$' and ahead == "'":
                part, i = self.ansi_c(i + 2)
                value.append(part)
                quoted = True
            elif char == '$' and ahead == '"':
                part, inner, i = self.double_quoted(i + 2)
                value.append(part)
                subs += inner
                quoted = True
            elif char == '$' and ahead in '({':
                part, inner, i = self.dollar(i)
                value.append(part)
                subs += inner
            elif char == '`':
                part, inner, i = self.backtick(i)
                value.append(part)
                subs += inner
            else:
                value.append(char)
                i += 1
        if i == start:
            return None, i
        return Word(''.join(value), text[start:i], quoted, subs), i

    def double_quoted(self, i):
        """(the text inside double quotes starting at i, its substitutions, the index after the closing quote)."""
        text, n, out, subs = self.text, self.n, [], []
        while True:
            if i >= n:
                raise ValueError('an open double quote')
            char, ahead = text[i], text[i + 1 : i + 2]
            if char == '"':
                return ''.join(out), subs, i + 1
            if char == '\\' and ahead and ahead in '"\\$`\n':
                if ahead != '\n':
                    out.append(ahead)
                i += 2
            elif char == '$' and ahead in ('(', '{'):
                part, inner, i = self.dollar(i)
                out.append(part)
                subs += inner
            elif char == '`':
                part, inner, i = self.backtick(i)
                out.append(part)
                subs += inner
            else:
                out.append(char)
                i += 1

    def dollar(self, i):
        """$((...)), $(...) or ${...} at i: (its raw text, the token lists of the commands it runs, the index after
        it)."""
        text = self.text
        if text.startswith('$((', i):
            subs, end = self.balanced(i + 3, '))')
        elif text.startswith('$(', i):
            tokens, end = self.substitution(i + 1)
            subs = [tokens]
        else:
            subs, end = self.balanced(i + 2, '}')
        return text[i:end], subs, end

    def substitution(self, i):
        """The commands inside the parenthesis at i: (their tokens, the index after the closing parenthesis)."""
        inner = _Lexer(self.text, i + 1, sub=True)
        tokens = inner.lex()
        if inner.pending:
            raise ValueError('a here-document inside a substitution')
        return tokens, inner.i + 1

    def backtick(self, i):
        """The backtick substitution at i: (its raw text, [its tokens], the index after it)."""
        text, n, j = self.text, self.n, i + 1
        while j < n and text[j] != '`':
            j += 2 if text[j] == '\\' else 1
        if j >= n:
            raise ValueError('an open backtick')
        inner = re.sub(r'\\([\\`$])', r'\1', text[i + 1 : j])
        return text[i : j + 1], [_Lexer(inner).lex()], j + 1

    def balanced(self, i, close):
        """Reads from i to the close of a $((, ((, ${, @( or =( (quotes and substitutions followed): (the token lists
        of the commands it runs, the index after close)."""
        text, n, depth, subs = self.text, self.n, 0, []
        opener = '{' if close == '}' else '('
        while i < n:
            char = text[i]
            if char == '\\':
                i += 2
            elif char == "'":
                end = text.find("'", i + 1)
                if end < 0:
                    raise ValueError('an open single quote')
                i = end + 1
            elif char == '"':
                _, inner, i = self.double_quoted(i + 1)
                subs += inner
            elif char == '`':
                _, inner, i = self.backtick(i)
                subs += inner
            elif char == '$' and text[i + 1 : i + 2] in ('(', '{'):
                _, inner, i = self.dollar(i)
                subs += inner
            elif depth == 0 and text.startswith(close, i):
                return subs, i + len(close)
            else:
                if char == opener:
                    depth += 1
                elif char == close[0]:
                    depth -= 1
                    if depth < 0:
                        raise ValueError(f'an unbalanced {close}')
                i += 1
        raise ValueError(f'an open {opener}')

    def ansi_c(self, i):
        """The text of $'...' from i: (its escapes decoded, the index after the closing quote)."""
        text, n, out = self.text, self.n, []
        while i < n:
            char = text[i]
            if char == "'":
                return ''.join(out), i + 1
            if char != '\\' or i + 1 >= n:
                out.append(char)
                i += 1
                continue
            code = text[i + 1]
            if code in ANSI_C:
                out.append(ANSI_C[code])
                i += 2
                continue
            number = re.match(r'x[0-9A-Fa-f]{1,2}|u[0-9A-Fa-f]{1,4}|U[0-9A-Fa-f]{1,8}|[0-7]{1,3}', text[i + 1 : i + 10])
            if number:
                digits = number.group(0)
                value = int(digits, 8) if digits[0] in '01234567' else int(digits[1:], 16)
                out.append(chr(min(value, 0x10FFFF)))
                i += 1 + len(digits)
            else:
                out.append('\\' + code)
                i += 2
        raise ValueError("an open $'")

    def scan(self):
        """The token lists of the substitutions of a here-document body read with expansion."""
        text, n, i, subs = self.text, self.n, 0, []
        while i < n:
            char = text[i]
            if char == '\\':
                i += 2
            elif char == '$' and text[i + 1 : i + 2] in ('(', '{'):
                _, inner, i = self.dollar(i)
                subs += inner
            elif char == '`':
                _, inner, i = self.backtick(i)
                subs += inner
            else:
                i += 1
        return subs


def tokens(text):
    """The tokens of a line (_Lexer). Raises ValueError for a line it cannot read: an open quote, an open $( or
    backtick, a redirection with no target, an unbalanced parenthesis."""
    return _Lexer(text).lex()


class _Command:
    """A simple command of the token list: its words, redirections, here-documents, here-strings and case patterns,
    and the separators before and after it."""

    def __init__(self):
        """An empty command."""
        self.words, self.redirects, self.heredocs, self.herestrings, self.patterns = [], [], [], [], []
        self.before = self.after = ';'

    def empty(self):
        """Whether nothing was read into it."""
        return not (self.words or self.redirects or self.heredocs or self.herestrings or self.patterns)

    def subs(self):
        """The token lists of every substitution it holds, in the order written."""
        found = []
        for word in self.words + [target for _, target in self.redirects + self.herestrings] + self.patterns:
            found += word.subs
        for info in self.heredocs:
            found += info['subs']
        return found


def split(found):
    """The commands of a token list, in order, with ('open', None) and ('close', None) around subshells. A function
    definition, name ( ), keeps only its body."""
    items, command, before, index = [], _Command(), ';', 0
    while index < len(found):
        token = found[index]
        index += 1
        if token[0] != 'sep':
            if token[0] == 'word':
                command.words.append(token[1])
            elif token[0] == 'redir':
                command.redirects.append((token[1], token[2]))
            elif token[0] == 'heredoc':
                command.heredocs.append(token[1])
            elif token[0] == 'herestring':
                command.herestrings.append((token[1], token[2]))
            else:
                command.patterns.append(token[1])
            continue
        operator = token[1]
        if operator == '(' and command.words and found[index : index + 1] == [('sep', ')')]:
            command, before, index = _Command(), ';', index + 1
            continue
        if not command.empty():
            command.before, command.after = before, operator
            items.append(('command', command))
        command = _Command()
        if operator in ('(', ')'):
            items.append(('open' if operator == '(' else 'close', None))
            before = ';'
        else:
            before = operator
    if not command.empty():
        command.before = before
        items.append(('command', command))
    return items


def _options(rest, with_value):
    """Pops the leading options of rest (a list): [(option, value or None)]. Options in with_value take a value, the
    next word or what follows the letter (-n5, -oL); --name=value splits; -- ends them."""
    found = []
    while rest:
        word = rest[0]
        if word == '--':
            rest.pop(0)
            break
        if not word.startswith('-') or word == '-':
            break
        rest.pop(0)
        if word.startswith('--'):
            name, equal, value = word.partition('=')
            if equal:
                found.append((name, value))
            elif word in with_value:
                found.append((word, rest.pop(0) if rest else ''))
            else:
                found.append((word, None))
            continue
        letters = word[1:]
        for index, letter in enumerate(letters):
            option = '-' + letter
            if option in with_value:
                found.append((option, letters[index + 1 :] or (rest.pop(0) if rest else '')))
                break
            found.append((option, None))
    return found


# Each wrapper: the options that take a value, those that move the folder, and those naming a file it reads (<) or
# writes (>).
WRAPPERS = {
    'env': ({'-u', '--unset', '-C', '--chdir', '-S', '--split-string'}, {'-C', '--chdir'}, {}),
    'sudo': ({'-u', '--user', '-g', '--group', '-C', '--close-from', '-D', '--chdir', '-h', '--host', '-p', '--prompt',
              '-r', '--role', '-t', '--type', '-U', '--other-user', '-T', '--command-timeout'}, {'-D', '--chdir'}, {}),
    'doas': ({'-u', '-C'}, set(), {}),
    'nohup': (set(), set(), {}),
    'setsid': (set(), set(), {}),
    'builtin': (set(), set(), {}),
    'command': (set(), set(), {}),
    'exec': ({'-a'}, set(), {}),
    'nice': ({'-n', '--adjustment'}, set(), {}),
    'ionice': ({'-c', '--class', '-n', '--classdata', '-p', '--pid', '-P', '--pgid', '-u', '--uid'}, set(), {}),
    'stdbuf': ({'-i', '--input', '-o', '--output', '-e', '--error'}, set(), {}),
    'time': ({'-f', '--format', '-o', '--output'}, set(), {'-o': '>', '--output': '>'}),
    'timeout': ({'-s', '--signal', '-k', '--kill-after'}, set(), {}),
    'xargs': ({'-a', '--arg-file', '-d', '--delimiter', '-E', '-I', '-L', '--max-lines', '-n', '--max-args', '-P',
               '--max-procs', '-s', '--max-chars', '--process-slot-var'}, set(), {'-a': '<', '--arg-file': '<'}),
    'flock': ({'-w', '--timeout', '--wait', '-E', '--conflict-exit-code', '-c', '--command'}, set(), {}),
    'watch': ({'-n', '--interval', '-q', '--equexit'}, set(), {}),
    'chroot': ({'--userspec', '--groups'}, set(), {}),
    'su': ({'-c', '--command', '-s', '--shell', '-g', '--group', '-G', '--supp-group', '-w',
            '--whitelist-environment'}, set(), {}),
    'runuser': ({'-c', '--command', '-s', '--shell', '-g', '--group', '-G', '--supp-group', '-u', '--user', '-w',
                 '--whitelist-environment'}, set(), {}),
}  # fmt: skip
RUNNERS = {
    ('uv', 'run'): ({'--with', '--with-editable', '--with-requirements', '--python', '-p', '--directory', '--project',
                     '--env-file', '--extra', '--group', '--package', '--index', '--index-url', '--default-index',
                     '--extra-index-url', '--find-links', '-f'}, {'--directory'},
                    {'--env-file': '<', '--with-requirements': '<'}),
    ('poetry', 'run'): ({'-C', '--directory', '-P', '--project'}, {'-C', '--directory'}, {}),
    ('pipenv', 'run'): (set(), set(), {}),
    ('pdm', 'run'): ({'-p', '--project'}, set(), {}),
    ('bundle', 'exec'): (set(), set(), {}),
}  # fmt: skip


class _Walker:
    """One reading of a line: the shared state of the caller (the budget of texts read again, unread, the files
    written on the line) and the home folder ~ stands for (None: unknown)."""

    def __init__(self, shared, home):
        """Keeps what the reading shares."""
        self.shared, self.home = shared, home
        self.written = shared.setdefault('written', {})

    def walk(self, found, folder, variables, origin):
        """The entries of the commands of a token list run from folder, with the variables known before it."""
        state = {'folder': folder, 'vars': dict(variables)}
        stack = []
        for kind, command in split(found):
            if kind == 'open':
                stack.append((state['folder'], dict(state['vars'])))
            elif kind == 'close':
                if stack:
                    state['folder'], state['vars'] = stack.pop()
            else:
                yield from self.command(command, state, origin)

    def again(self, text, folder, variables, origin):
        """The entries of a text read again as a command, within the budget of texts; a text out of the budget or
        that cannot be read marks the reading unread."""
        budget = self.shared.get('texts', MAX_TEXTS)
        if budget <= 0:
            self.shared['unread'] = True
            return []
        self.shared['texts'] = budget - 1
        try:
            return list(self.walk(tokens(text), folder, variables, origin))
        except ValueError:
            self.shared['unread'] = True
            return []

    def resolve(self, word, folder):
        """The absolute path a word names from folder (normalized, links not followed), or None when it cannot be
        told: a variable, a substitution, a pattern, another user's home, an unknown folder or home."""
        if not word or any(mark in word for mark in ('$', '`', '\x00')) or any(c in word for c in WILDCARDS + '{'):
            return None
        if word.startswith('~'):
            head, slash, tail = word.partition('/')
            if head != '~' or self.home is None:
                return None
            return os.path.normpath(os.path.join(self.home, tail) if slash else self.home)
        if os.path.isabs(word):
            return os.path.normpath(word)
        return None if folder is None else os.path.normpath(os.path.join(folder, word))

    def command(self, command, state, origin):
        """The entries of one simple command and of the commands it holds; updates the folder and the variables
        of the line."""
        folder, variables = state['folder'], state['vars']
        isolated = command.before in PIPES or command.after in PIPES + ('&',)
        for found in command.subs():
            yield from self.walk(found, folder, variables, '$(...)')
        words = list(command.words)
        while words and words[0].keyword() in OPENERS | {'function'}:
            first = words.pop(0).keyword()
            if words and ((first == 'time' and words[0].value == '-p') or first == 'function'):
                words.pop(0)  # the -p of time, the name of a function
        if (words and words[0].keyword() == 'case') or not (words or command.redirects or command.heredocs):
            return  # the head of a case, or its patterns: no command
        if len(words) == 1 and words[0].keyword() in CLOSERS:
            words = []
            if not command.redirects:
                return
        env = {}
        while words and not words[0].raw.startswith(('"', "'")) and ASSIGNMENT.match(words[0].value):
            key, _, value = words.pop(0).value.partition('=')
            env[key.rstrip('+')] = value
        redirections = [(operator, target.value) for operator, target in command.redirects]
        if not words:
            if not isolated:
                variables.update(env)
            yield self.entry([':'], folder, redirections, env, variables, True, set(), origin)
            self.track(command, [':'], folder)
            return
        wrappers, opened, texts = set(), [], []
        argv, here = self.unwrap([word.value for word in words], folder, env, wrappers, opened, texts)
        argv = argv or [':']
        name = os.path.basename(argv[0])
        nested = [(origin_of, text, {}) for origin_of, text in texts]
        argv = self.read_again(command, argv, name, here, variables, nested)
        yield self.entry(argv, here, redirections, env, variables, False, wrappers, origin, opened)
        for origin_of, text, scope in nested:
            if text is None:
                self.shared['unread'] = True
            else:
                yield from self.again(text, here, scope, origin_of)
        if not isolated:
            self.effects(name, argv, here, state)
        self.track(command, argv, here)

    def read_again(self, command, argv, name, here, variables, nested):
        """Adds to nested the texts the command runs as commands: (where from, the text or None when it cannot be
        read, the variables they start with). Returns the argv with a -c text taken out."""
        if name == 'busybox' and len(argv) > 1 and argv[1] in SHELLS:
            argv, name = argv[1:], argv[1]
        if name in SHELLS:
            text, kept, script, stdin = shell_call(argv)
            if text is not None:
                nested.append((f'{name} -c', text, {}))
                return kept
            if script is not None:
                self.run_file(script, here, f'{name} {script}', {}, nested)
            elif stdin:
                self.stdin_text(command, name, here, nested)
        elif name == 'eval' and len(argv) > 1:
            nested.append(('eval', ' '.join(argv[1:]), variables))
        elif name in ('source', '.') and len(argv) > 1:
            self.run_file(argv[1], here, f'{name} {argv[1]}', variables, nested)
        elif '/' in argv[0]:
            self.run_file(argv[0], here, argv[0], {}, nested)
        return argv

    def run_file(self, word, folder, origin, variables, nested):
        """A file run or sourced: its text read again when a here-document wrote it on the line; not read when the
        line wrote it some other way; not followed when the line did not write it."""
        path = self.resolve(word, folder)
        if path in self.written:
            nested.append((origin, self.written[path], variables))

    def stdin_text(self, command, name, folder, nested):
        """A shell with no script reads its commands from its input: a here-document, a here-string, a file
        written on the line, or a pipe (not read)."""
        for info in command.heredocs:
            if info['op'] in ('<<', '<<-', '0<<', '0<<-'):
                nested.append((f'{name} <<{info["delimiter"]}', info['body'], {}))
                return
        for operator, target in command.herestrings:
            if operator in ('<<<', '0<<<'):
                nested.append((f'{name} <<<', target.value, {}))
                return
        for operator, target in command.redirects:
            if operator in ('<', '0<'):
                self.run_file(target.value, folder, f'{name} < {target.value}', {}, nested)
                return
        if command.before in PIPES:
            nested.append((f'| {name}', None, {}))

    def unwrap(self, argv, folder, env, wrappers, opened, texts):
        """The argv with its wrappers removed and the folder it runs in. Adds to wrappers their names, to opened the
        files their options read or write (operator, file, how), to texts the texts they run as commands."""
        while argv:
            name = os.path.basename(argv[0])
            key = (name, argv[1] if len(argv) > 1 else None)
            if key in RUNNERS:
                spec, label, rest = RUNNERS[key], f'{name} {argv[1]}', argv[2:]
            elif name in WRAPPERS and not (name == 'exec' and len(argv) == 1):
                spec, label, rest = WRAPPERS[name], name, argv[1:]
            else:
                break
            with_value, moves, files = spec
            options = _options(rest, with_value)
            wrappers.add(label)
            for option, value in options:
                if option in moves and value is not None:
                    folder = self.moved_folder(folder, value)
                elif option in files and value:
                    opened.append((files[option], value, f'{label} {option}'))
                elif name == 'env' and option in ('-S', '--split-string') and value:
                    try:
                        rest = shlex.split(value) + rest
                    except ValueError:
                        texts.append(('env -S', None))
                        return [], folder
                elif name in ('su', 'runuser', 'flock') and option in ('-c', '--command'):
                    texts.append((f'{name} -c', value))
            if name == 'env':
                while rest and ASSIGNMENT.match(rest[0]):
                    variable, _, value = rest.pop(0).partition('=')
                    env[variable] = value
            elif name == 'timeout' and rest:
                rest.pop(0)
            elif name == 'flock':
                if rest and not rest[0].isdigit():
                    opened.append(('>', rest[0], 'flock'))
                rest = rest[1:]
                more = _options(rest, {'-c', '--command'})
                texts += [('flock -c', value) for option, value in more if option in ('-c', '--command')]
                if any(option in ('-c', '--command') for option, _ in options + more):
                    return [name], folder
            elif name == 'chroot':
                if rest:
                    opened.append(('<', rest.pop(0), 'chroot'))
                folder = None
            elif name in ('su', 'runuser'):
                for index, word in enumerate(rest):
                    if word in ('-c', '--command') and index + 1 < len(rest):
                        texts.append((f'{name} -c', rest[index + 1]))
                    elif word.startswith('--command='):
                        texts.append((f'{name} -c', word.partition('=')[2]))
                return [name, *rest], folder
            elif name == 'watch' and not any(option in ('-x', '--exec') for option, _ in options):
                if rest:
                    texts.append(('watch', ' '.join(rest)))
                return [name], folder
            argv = rest
        return argv, folder

    def moved_folder(self, folder, target):
        """The folder a cd-like move to target leads to from folder, or None when it cannot be told."""
        if not target or target == '-':
            return None
        if folder is None and not (os.path.isabs(target) or target.startswith('~')):
            return None
        return self.resolve(target, folder)

    def effects(self, name, argv, folder, state):
        """What a command that is not in a pipeline or the background changes for the commands after it: the folder
        (cd, pushd, popd) and the variables (export, declare, unset...)."""
        args = argv[1:]
        if name in ('cd', 'pushd'):
            target = first_operand(args)
            if target is None:
                state['folder'] = None if name == 'pushd' else self.home
            elif name == 'pushd' and re.match(r'^[+-]\d+$', target):
                state['folder'] = None
            else:
                state['folder'] = self.moved_folder(folder, target)
        elif name == 'popd':
            state['folder'] = None
        elif name in ('export', 'declare', 'typeset', 'local', 'readonly'):
            for word in plain_words(args):
                if ASSIGNMENT.match(word):
                    key, _, value = word.partition('=')
                    state['vars'][key.rstrip('+')] = value
        elif name == 'unset':
            for word in plain_words(args):
                state['vars'].pop(word, None)

    def track(self, command, argv, folder):
        """Records the files the command writes on the line: the text of a here-document or here-string that cat
        or tee writes, None for any other content; a file named again by a later command loses its text."""
        name = os.path.basename(argv[0])
        stdin = None
        if name in ('cat', 'tee') and not [word for word in plain_words(argv[1:]) if name == 'cat']:
            for info in command.heredocs:
                if info['op'] in ('<<', '<<-', '0<<', '0<<-'):
                    stdin = None if info['expand'] and ('$' in info['body'] or '`' in info['body']) else info['body']
            for operator, target in command.herestrings:
                if operator in ('<<<', '0<<<') and '$' not in target.value and '`' not in target.value:
                    stdin = target.value + '\n'
        targets = []
        for operator, target in command.redirects:
            kind = operator.lstrip('0123456789')
            if kind in WRITES and (operator[:1] in '>&' or operator.startswith('1')):
                targets.append((kind, target.value))
        if name == 'tee':
            append = any(word in ('-a', '--append') for word in argv[1:])
            targets += [('>>' if append else '>', word) for word in plain_words(argv[1:])]
        written = set()
        for kind, word in targets:
            path = self.resolve(word, folder)
            if path is None:
                continue
            text = stdin
            if kind in ('>>', '&>>'):
                before = self.written.get(path)
                text = before + stdin if isinstance(before, str) and stdin is not None else None
            self.written[path] = text
            written.add(path)
        for word in argv[1:] + [target.value for _, target in command.redirects]:
            path = self.resolve(word, folder)
            if path in self.written and path not in written and name not in SHELLS | {'source', '.'}:
                self.written[path] = None

    def entry(self, argv, folder, redirections, env, variables, bare, wrappers, origin, opened=()):
        """One entry of walk (the docstring of walk)."""
        return {
            'argv': list(argv), 'folder': folder, 'redirects': redirections + [(op, word) for op, word, _ in opened],
            'redirections': list(redirections), 'opened': list(opened), 'env': dict(env), 'vars': dict(variables),
            'bare': bare, 'wrappers': set(wrappers), 'remote': runs_elsewhere(argv), 'from': origin,
        }  # fmt: skip


def shell_call(argv):
    """How a shell is called: (the text of -c or None, the argv without that text, the script it runs or None,
    whether it reads its commands from its input)."""
    index, has_c, has_s, kept = 1, False, False, [argv[0]]
    while index < len(argv):
        word = argv[index]
        if word == '--':
            kept.append(word)
            index += 1
            break
        if word in ('--rcfile', '--init-file'):
            kept += argv[index : index + 2]
            index += 2
            continue
        if word.startswith('--') or (word[:1] in '-+' and len(word) > 1):
            kept.append(word)
            index += 1
            letters = '' if word.startswith('--') else word[1:]
            has_c = has_c or (word[0] == '-' and 'c' in letters)
            has_s = has_s or (word[0] == '-' and 's' in letters)
            if ('o' in letters or 'O' in letters) and index < len(argv):
                kept.append(argv[index])
                index += 1
            continue
        break
    operands = argv[index:]
    if has_c:
        return (operands[0] if operands else ''), kept + operands[1:], None, False
    if operands and not has_s:
        return None, argv, operands[0], False
    return None, argv, None, True


def runs_elsewhere(argv):
    """Whether a command runs on another machine or in a container (ssh, mosh, docker exec, kubectl exec...)."""
    name = os.path.basename(argv[0]) if argv else ''
    sub = first_operand(argv[1:]) if len(argv) > 1 else None
    if name in REMOTE_RUNNERS:
        return True
    return (name in ('docker', 'podman', 'nerdctl') and sub in ('exec', 'run')) or (name == 'kubectl' and sub == 'exec')


def environment_home():
    """The HOME of the environment, for a caller that loads this file as a module and gives no home."""
    home = os.path.expanduser('~')
    return None if home == '~' else home


def walk(command_line, cwd, shared=None):
    """The entries of the commands of a line run from cwd, in the order they run. Raises ValueError for a line it
    cannot read.

    Each entry:
      argv          the command and its words, wrappers removed (a redirection alone: [':'], the null command)
      folder        the folder it runs in (None when it cannot be told)
      redirects     [(operator, target)]: its redirections, here-documents and here-strings left out, then the files
                    a wrapper's option reads (<) or writes (>) (time -o, xargs -a, the lock file of flock...)
      redirections  its redirections alone; opened: [(operator, file, how)] the files of its wrappers' options
      env           {NAME: value} of its leading assignments and of env
      vars          {NAME: value} of the assignments alone (and export, declare...) seen before it on the line
      bare          True for assignments or redirections with no command
      wrappers      the names of the wrappers removed
      remote        True when it runs on another machine or in a container
      from          where it was read: 'line', '$(...)', 'bash -c', 'eval', 'su -c', 'bash <<EOF', a file run...
    shared, a dict the caller may give: 'texts' the budget of texts read again (MAX_TEXTS by default); 'home' the
    folder ~ stands for (None: unknown; missing: the HOME of the environment). It sets 'unread' when a text read
    again cannot be read and keeps in 'written' the files the line writes ({path: text or None})."""
    shared = {} if shared is None else shared
    home = shared['home'] if 'home' in shared else environment_home()
    try:
        entries = list(_Walker(shared, home).walk(tokens(command_line), cwd, {}, 'line'))
    except RecursionError as exc:
        raise ValueError('the line is nested too deeply') from exc
    yield from entries


# ---------- The helpers of the judge of place ----------


def first_operand(args):
    """The first word of args that is no option ('-' included), or None."""
    return next((word for word in args if word == '-' or not word.startswith('-')), None)


def plain_words(args):
    """The words of args that are no option."""
    return [word for word in args if not word.startswith('-')]


def resolve_folder(folder, target, variables, home=UNKNOWN_HOME):
    """The folder target names from folder (~ expanded), or None when it holds a wildcard, a brace, a variable or a
    substitution, or names another user's home. variables is kept for the contract: nothing is expanded. home: the
    folder ~ stands for (None: unknown; not given: the HOME of the environment)."""
    del variables
    home = environment_home() if home is UNKNOWN_HOME else home
    return _Walker({}, home).moved_folder(folder, target)


def git_reaches(sub, args):
    """Whether a git subcommand with its arguments reaches a remote or changes how git reaches one."""
    form = GIT_REMOTE_FORMS.get(sub)
    return (sub in REMOTE_SUBCOMMANDS['git'] or sub.startswith('remote-')
            or form is not None and any(form.match(word) for word in args))  # fmt: skip


def reach_reason(argv):
    """Why a command reaches a remote system or acts outside its folder by what it is, or None."""
    if not argv:
        return None
    name, args = os.path.basename(argv[0]), argv[1:]
    if runs_elsewhere(argv):
        return f'{name} runs on another machine or in a container'
    if name in REMOTE_COMMANDS:
        return f'{name} reaches a remote system'
    if name == 'ln' and any(word in ('-s', '--symbolic') or re.match(r'^-[a-zA-Z]*s', word) for word in args):
        return 'ln -s makes a link that may lead outside the folder'
    if name in GLOBAL_FLAGS and any(word in GLOBAL_FLAGS[name] for word in args):
        return f'{name} installs outside the folder'
    if name == 'git' or name.startswith('git-'):
        rest = [name[len('git-') :], *args] if name != 'git' else list(args)
        while rest and rest[0].startswith('-'):
            word = rest.pop(0)
            if word in GIT_OPTIONS_WITH_VALUE and rest:
                rest.pop(0)
        if rest and git_reaches(rest[0], rest[1:]):
            return f'git {rest[0]} reaches a remote system or changes how git reaches one'
        return None
    if name in REMOTE_SUBCOMMANDS:
        sub = first_operand(args)
        if sub in REMOTE_SUBCOMMANDS[name]:
            return f'{name} {sub} reaches a remote system or acts outside the folder'
    return None


def reaches_out(argv):
    """Whether a command reaches a remote system or acts outside the folder by what it is."""
    return reach_reason(argv) is not None


def removes_git(entry, place):
    """Whether the command deletes or moves the .git of the place."""
    argv = entry['argv']
    if os.path.basename(argv[0]) not in WHOLE_CLONE or entry['folder'] is None:
        return False
    return any(in_git(os.path.realpath(os.path.join(entry['folder'], word)), place) for word in plain_words(argv[1:]))


def inside(path, top):
    """Whether path is top or lies under it."""
    return path == top or path.startswith(top.rstrip(os.sep) + os.sep)


def in_git(path, place):
    """Whether path is the .git of the place or lies under it, whatever the case it is written in: .GIT is the same
    folder on a disk that ignores the case."""
    return inside(path.casefold(), os.path.join(place, '.git').casefold())


def path_stays(text, folder, place, home=UNKNOWN_HOME):
    """Whether one path read from a word stays in the place, out of its .git and of a local secret file."""
    if not text or URL.match(text):
        return True
    if '{' in text and (',' in text or '..' in text):
        return False
    parts = text.split('/')
    if any(char in text for char in WILDCARDS):
        fixed = []
        for part in parts:
            if any(char in part for char in WILDCARDS):
                if part.startswith('.'):
                    return False
                break
            fixed.append(part)
        if fixed == ['']:
            return False  # a pattern at the root of the system
        text = '/'.join(fixed) or '.'
    if text.startswith('~'):
        home = environment_home() if home is UNKNOWN_HOME else home
        head, slash, tail = text.partition('/')
        if head != '~' or home is None:
            return False
        text = os.path.join(home, tail) if slash else home
    path = os.path.realpath(os.path.join(folder, text))
    place = os.path.realpath(place)
    if not inside(path, place) or in_git(path, place):
        return False
    return not SECRET.match(os.path.basename(path))


def word_stays(word, folder, place, home=UNKNOWN_HOME):
    """Whether every path a word may name stays in the place: a text (spaces, quotes, code) word by word; an option
    by its value; NAME=value by both."""
    if '\x00' in word or '$' in word or '`' in word:
        return False
    if TOKEN_SEPARATORS.search(word) or "'" in word or '"' in word:
        pieces = [piece for piece in re.split(r'[\s\'"();,|&<>=]+', word) if piece]
        return all(word_stays(piece, folder, place, home) for piece in pieces)
    if word.startswith('-'):
        _, equal, value = word.partition('=')
        if equal:
            return path_stays(value, folder, place, home)
        return '/' not in word and '~' not in word
    if '=' in word:
        return path_stays(word, folder, place, home) and path_stays(word.partition('=')[2], folder, place, home)
    return path_stays(word, folder, place, home)


# ---------- The report ----------


def describe(word, folder, home):
    """(the absolute path a word names, None) or (None, why it cannot be told)."""
    if '\x00' in word:
        return None, 'a NUL byte'
    if '$' in word or '`' in word:
        return None, 'a variable or a substitution, known only when it runs'
    if URL.match(word):
        return None, 'a URL'
    if TOKEN_SEPARATORS.search(word) or "'" in word or '"' in word:
        return None, 'a text, not one path'
    if word.startswith('~'):
        if word.partition('/')[0] != '~':
            return None, "another user's home"
        if home is None:
            return None, 'the home folder is not given (--home)'
    if folder is None and not os.path.isabs(word) and not word.startswith('~'):
        return None, 'the folder it runs in is unknown'
    if any(char in word for char in WILDCARDS + '{'):
        fixed = []
        for part in word.split('/'):
            if any(char in part for char in WILDCARDS + '{'):
                break
            fixed.append(part)
        under = _Walker({}, home).resolve('/'.join(fixed) or '.', folder) if fixed != [''] else '/'
        return None, f'a pattern, under {under}'
    return _Walker({}, home).resolve(word, folder), None


def paths_of(entry, home):
    """The words of an entry that may name a path: [(how, word, path or None, why or None)], in the order written."""
    argv, folder = entry['argv'], entry['folder']
    name = os.path.basename(argv[0])
    words = []
    if entry['bare']:
        pass
    elif name in ('cd', 'pushd'):
        target = first_operand(argv[1:])
        if target is not None:
            words.append(('folder', target))
    else:
        if '/' in argv[0]:
            words.append(('command', argv[0]))
        for word in argv[1:]:
            if word.startswith('-'):
                option, equal, value = word.partition('=')
                if equal:
                    words.append((f'option {option}', value))
                elif '/' in word or '~' in word:
                    words.append(('option', word))
            else:
                words.append(('operand', word))
    words += [(f'assignment {key}', value) for key, value in entry['env'].items() if value]
    words += [(f'redirect {operator}', target) for operator, target in entry['redirections']
              if not (operator.endswith('&') and (target.isdigit() or target == '-'))]  # fmt: skip
    words += [(how, word) for _, word, how in entry['opened']]
    found = []
    for how, word in words:
        if how == 'option' and not word.partition('=')[1]:
            found.append((how, word, None, 'an option joined to its value'))
            continue
        path, why = describe(word, folder, home)
        found.append((how, word, path, why))
    return found


def report(line, cwd, home):
    """The report of a line: {'line': 'read' or 'not read', 'why', 'commands': [...], 'unread': bool}."""
    shared = {'home': home}
    try:
        entries = list(walk(line, cwd, shared))
    except ValueError as exc:
        return {'line': 'not read', 'why': str(exc), 'commands': [], 'unread': False}
    commands = []
    for entry in entries:
        reason = reach_reason(entry['argv'])
        commands.append({
            'argv': entry['argv'], 'folder': entry['folder'], 'from': entry['from'], 'bare': entry['bare'],
            'wrappers': sorted(entry['wrappers']), 'env': entry['env'], 'vars': entry['vars'],
            'redirects': [list(pair) for pair in entry['redirects']], 'remote': entry['remote'], 'reaches': reason,
            'paths': [{'how': how, 'word': word, 'path': path, 'why': why}
                      for how, word, path, why in paths_of(entry, home)],
        })  # fmt: skip
    return {'line': 'read', 'why': None, 'commands': commands, 'unread': bool(shared.get('unread'))}


def render(found):
    """The report as text (the module docstring)."""
    if found['line'] != 'read':
        return f'LINE: NOT READ: {found["why"]}'
    out = ['LINE: read in full' if not found['unread'] else 'LINE: read, but for a text read again as a command']
    for number, command in enumerate(found['commands'], 1):
        shown = ' '.join(shlex.quote(word) for word in command['argv'])
        assignments = ' '.join(f'{key}={shlex.quote(value)}' for key, value in command['env'].items())
        out += [
            f'COMMAND {number}: {shown}',
            f'  from: {"the line" if command["from"] == "line" else command["from"]}',
            f'  folder: {command["folder"] or "unknown"}',
            f'  wrappers: {", ".join(command["wrappers"]) or "none"}',
            f'  assignments: {assignments or "none"}',
            f'  remote: {"yes, " + command["reaches"] if command["reaches"] else "no"}',
        ]
        if command['paths']:
            out.append('  paths:')
        for item in command['paths']:
            where = item['path'] if item['path'] else f'unknown ({item["why"]})'
            out.append(f'    {item["how"]} {shlex.quote(item["word"])} -> {where}')
    if found['unread']:
        out.append('NOT READ: a text read again as a command (bash -c, eval, a pipe into a shell...) cannot be read')
    return '\n'.join(out)


def absolute(name, value):
    """A folder input: given, absolute and on one line, normalized; otherwise a usage error."""
    if not value:
        raise ValueError(f'{name} is missing or empty')
    if '\n' in value or '\x00' in value:
        raise ValueError(f'{name} holds a line break or a NUL byte')
    if not os.path.isabs(value):
        raise ValueError(f'{name} is not an absolute path: {value}')
    return os.path.normpath(value)


def main(argv):
    """Parse the arguments, read the line and print its report; the exit code says whether it was read in full."""
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument('line', nargs='?')
    parser.add_argument('--file')
    parser.add_argument('--cwd')
    parser.add_argument('--home')
    parser.add_argument('--json', action='store_true')
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('-h', '--help', action='store_true')
    try:
        args = parser.parse_args(argv)
    except SystemExit:
        print(f'shell-line: {USAGE}', file=sys.stderr)
        return 2
    if args.help:
        print(__doc__.strip())
        return 0
    try:
        cwd = absolute('--cwd', args.cwd)
        home = absolute('--home', args.home) if args.home is not None else None
        if (args.line is None) == (args.file is None):
            raise ValueError('give the line or --file, one of them')
        line = args.line
        if args.file is not None:
            try:
                if args.file == '-':
                    line = sys.stdin.read()
                else:
                    with open(args.file, encoding='utf-8') as handle:
                        line = handle.read()
            except (OSError, UnicodeDecodeError) as exc:
                raise ValueError(f'{args.file}: cannot be read: {exc}') from exc
    except ValueError as exc:
        print(f'shell-line: {exc}\n{USAGE}', file=sys.stderr)
        return 2
    found = report(line, cwd, home)
    print(json.dumps(found, sort_keys=True, indent=2) if args.json else render(found))
    return 0 if found['line'] == 'read' and not found['unread'] else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
