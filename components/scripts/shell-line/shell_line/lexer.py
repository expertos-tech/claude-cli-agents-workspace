"""The tokens of a shell text, read as a shell splits it: no expansion, nothing run.

tokens(text) returns its tokens: ('word', Word), ('sep', operator), ('redir', operator, Word), ('heredoc', info),
('herestring', operator, Word) and ('pattern', Word) for the patterns of a case. A Word keeps its value (quotes
removed, substitutions kept whole), its raw text, whether it was quoted and the token lists of the commands its
substitutions run. A text it cannot read (an open quote, an open $( or backtick, a redirection with no target, an
unbalanced parenthesis) raises ValueError.

Alone, with the folder ./shell-line/ on sys.path:

    from shell_line.lexer import tokens
    for token in tokens('cd src && cat "a b" > /tmp/out'):
        print(token[0], token[-1].value if token[0] in ('word', 'redir') else token[1])
"""

import re

from .grammar import ANSI_C, EXTGLOB, NAME_EQUALS, OPENERS, REDIRECT, SEPARATORS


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
