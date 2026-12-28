"""The words of a command that are no option: all of them, or the first.

first_operand(args) is the first word of args that is no option ('-' counts as one), None when there is none;
plain_words(args) every word that does not start with '-'.

Alone, with the folder ./shell-line/ on sys.path:

    from shell_line.operands import first_operand, plain_words
    print(first_operand(['-x', '--', 'a']), plain_words(['-a', 'b', '--c', 'd']))   # a ['b', 'd']
"""


def first_operand(args):
    """The first word of args that is no option ('-' included), or None."""
    return next((word for word in args if word == '-' or not word.startswith('-')), None)


def plain_words(args):
    """The words of args that are no option."""
    return [word for word in args if not word.startswith('-')]
