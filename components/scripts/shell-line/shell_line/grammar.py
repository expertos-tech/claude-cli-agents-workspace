"""The grammar the reading follows: the separators, the redirections, the assignments, the reserved words, the shells.

SEPARATORS and PIPES are the operators between commands; REDIRECT matches a redirection ([n]> [n]>> <<< {name}>...);
ASSIGNMENT and NAME_EQUALS match NAME=value; OPENERS are the reserved words that may open a command, CLOSERS those
that end a compound; SHELLS the shells whose -c text is read again; WRITES the redirections that write; ANSI_C the
escapes of $'...'; EXTGLOB the characters that open an extended pattern.

Alone, with the folder ./shell-line/ on sys.path:

    from shell_line.grammar import ASSIGNMENT, REDIRECT
    print(REDIRECT.match('2>>log').groups(), bool(ASSIGNMENT.match('PATH=/bin')))   # ('2', '>>') True
"""

import re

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
