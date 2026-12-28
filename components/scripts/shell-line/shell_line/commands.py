"""The simple commands of a token list, in order, with the subshells around them.

split(tokens) returns [('command', _Command) | ('open', None) | ('close', None)]: each _Command holds its words,
redirections, here-documents, here-strings and case patterns, the separators before and after it, and subs(), the
token lists of every substitution it holds. A function definition, name ( ), keeps only its body.

Alone, with the folder ./shell-line/ on sys.path:

    from shell_line.commands import split
    from shell_line.lexer import tokens
    for kind, command in split(tokens('(cd /etc && ls) | wc -l')):
        print(kind, [word.value for word in command.words] if command else '')
"""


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
