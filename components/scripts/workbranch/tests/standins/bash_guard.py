"""Stand-in of the command-line parser the judge of place is given (guard_bash), loaded as a module from its path.
Tests only: a small reader of shell lines, enough for the lines of the tests, with the names workbranch.place uses.

What it reads: words with single quotes, double quotes, backslashes, $(...) and backticks kept whole; the separators
&& || ; | & |& newline ( ); redirections [n]> [n]>> [n]< [n]>& [n]<& &> &>> <<< and here-documents (<< and <<-,
their body skipped); leading NAME=value assignments; the wrappers env (-C), sudo, doas, nohup, nice, time, timeout,
command, exec, xargs, flock, stdbuf, and "uv run", "poetry run", "pipenv run"; bash/sh -c <text>, read again as a line
of its own; cd and pushd moving the folder of the commands after them on the line (cd alone: the home folder).
The home folder ~ stands for is an input (shared 'home', the home argument of the helpers): None or not given, a path
under ~ cannot be told; never the HOME of the environment.

walk(line, cwd, shared) yields one entry per command:
  argv      the command and its words, wrappers removed (a redirection alone: [':'], the null command)
  folder    the folder it runs in (None when it cannot be told)
  redirects [(operator, target)], a here-document left out
  env       {NAME: value} of its leading assignments and of env
  vars      {NAME: value} of the assignments alone seen before it on the line
  bare      True for assignments with no command
  wrappers  the names of the wrappers removed
  remote    True when it runs on another machine (ssh)
shared: 'texts' is the budget of nested texts (bash -c); 'home' the folder ~ stands for (None or missing: unknown);
a nested text that cannot be read sets 'unread'. A line
that cannot be read (an open quote, a redirection with no target) raises ValueError.
"""

import os
import re

TOKEN_SEPARATORS = re.compile(r'[\s;&|<>()]')
URL = re.compile(r'^[A-Za-z][A-Za-z0-9+.-]*://')
WILDCARDS = '*?['
MAX_TEXTS = 8
SAFE_TARGETS = frozenset({'/dev/null', '/dev/stdout', '/dev/stderr', '/dev/tty', '-'})
UNCLEAR_WRAPPERS = frozenset({'sudo', 'doas', 'su', 'xargs', 'flock', 'parallel', 'watch'})
WHOLE_CLONE = frozenset({'rm', 'mv', 'rmdir'})
REMOTE_RUNNERS = frozenset({'ssh', 'mosh'})
RESERVED = frozenset({'!', 'if', 'then', 'else', 'elif', 'do', 'while', 'until', '{', 'time'})
CLOSERS = frozenset({'done', 'fi', 'esac', '}'})
SEPARATORS = ('&&', '||', ';;', '|&', ';', '|', '&', '\n', '(', ')')
REDIRECT = re.compile(r'(\d*)(&>>|&>|>>|>&|<&|<<<|<<-|<<|<>|>\||>|<)')
ASSIGNMENT = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*=')
SECRET = re.compile(r'^(\.env(\..*)?|.*\.pem|id_[a-z0-9]+|\.netrc|local\.settings\.json)$')
# Commands that reach a remote system by what they are, and the subcommands or flags that do for the others.
REMOTE_COMMANDS = frozenset({
    'scp', 'sftp', 'rsync', 'curl', 'wget', 'nc', 'ncat', 'telnet', 'ftp', 'twine', 'gh', 'glab', 'aws', 'az',
    'gcloud', 'gsutil', 'kubectl', 'helm', 'docker', 'podman', 'psql', 'mysql', 'mongosh', 'redis-cli', 'sqlcmd',
    'terraform',
})  # fmt: skip
REMOTE_SUBCOMMANDS = {
    'git': {'push', 'fetch', 'pull', 'clone', 'remote', 'config', 'submodule', 'ls-remote', 'send-email'},
    'npm': {'publish', 'config', 'login', 'adduser', 'unpublish', 'deprecate', 'owner', 'access', 'token'},
    'yarn': {'publish', 'npm', 'config', 'global'},
    'pnpm': {'publish', 'config'},
    'cargo': {'publish', 'login', 'install', 'yank', 'owner'},
    'mvn': {'deploy'},
    'gradle': {'publish'},
    'poetry': {'publish'},
    'go': {'install'},
    'dotnet': {'nuget'},
}
GLOBAL_FLAGS = {
    'npm': ('-g', '--global', '--location=global'),
    'pip': ('--user', '--target', '--prefix', '--root'),
    'pip3': ('--user', '--target', '--prefix', '--root'),
}
GIT_OPTIONS_WITH_VALUE = ('-C', '-c', '--git-dir', '--work-tree')


def tokens(text):
    """The tokens of a line: ('word', text), ('sep', operator), ('redir', operator, target word). Raises ValueError
    for an open quote, an open $( or backtick, or a redirection with no target."""
    found, heredocs, i, n = [], [], 0, len(text)
    while i < n:
        char = text[i]
        if char == '\\' and text[i + 1 : i + 2] == '\n':
            i += 2
            continue
        if char in ' \t':
            i += 1
            continue
        if char == '#':
            while i < n and text[i] != '\n':
                i += 1
            continue
        if char == '\n':
            found.append(('sep', '\n'))
            i += 1
            for delimiter, strip in heredocs:
                while i < n:
                    end = text.find('\n', i)
                    end = n if end < 0 else end
                    line = text[i:end]
                    i = end + 1
                    if (line.lstrip('\t') if strip else line) == delimiter:
                        break
            heredocs = []
            continue
        sep = next((op for op in SEPARATORS if text.startswith(op, i)), None)
        redirect = REDIRECT.match(text, i)
        if redirect:
            operator = redirect.group(1) + redirect.group(2)
            i = redirect.end()
            while i < n and text[i] in ' \t':
                i += 1
            word, i = read_word(text, i)
            if word is None:
                raise ValueError(f'the redirection {operator} has no target')
            if redirect.group(2) in ('<<', '<<-'):
                heredocs.append((word, redirect.group(2) == '<<-'))
                continue
            found.append(('redir', operator, word))
            continue
        if sep:
            found.append(('sep', sep))
            i += len(sep)
            continue
        word, i = read_word(text, i)
        found.append(('word', word))
    return found


def read_word(text, i):
    """(the word starting at i, quotes removed, and the index after it), or (None, i) when no word starts there."""
    out, n, start = [], len(text), i
    while i < n:
        char = text[i]
        if char in ' \t\n' or (char in ';&|()<>' and not (char in '<>' and text[i + 1 : i + 2] == '(')):
            break
        if char == "'":
            end = text.find("'", i + 1)
            if end < 0:
                raise ValueError('an open single quote')
            out.append(text[i + 1 : end])
            i = end + 1
        elif char == '"':
            i += 1
            while True:
                if i >= n:
                    raise ValueError('an open double quote')
                if text[i] == '"':
                    i += 1
                    break
                if text[i] == '\\' and i + 1 < n and text[i + 1] in '"\\$`':
                    out.append(text[i + 1])
                    i += 2
                    continue
                out.append(text[i])
                i += 1
        elif char == '\\':
            out.append(text[i + 1 : i + 2])
            i += 2
        elif char == '$' and text[i + 1 : i + 2] == '(':
            end = closing(text, i + 1)
            out.append(text[i : end + 1])
            i = end + 1
        elif char == '`':
            end = text.find('`', i + 1)
            if end < 0:
                raise ValueError('an open backtick')
            out.append(text[i : end + 1])
            i = end + 1
        else:
            out.append(char)
            i += 1
    if i == start:
        return None, i
    return ''.join(out), i


def closing(text, i):
    """The index of the parenthesis closing the one at i; ValueError when none does."""
    depth = 0
    for j in range(i, len(text)):
        if text[j] == '(':
            depth += 1
        elif text[j] == ')':
            depth -= 1
            if depth == 0:
                return j
    raise ValueError('an open $(')


def commands(found):
    """The commands of a token list: [(words, redirects)], split at the separators."""
    result, words, redirects = [], [], []
    for token in found + [('sep', ';')]:
        if token[0] == 'sep':
            if words or redirects:
                result.append((words, redirects))
            words, redirects = [], []
        elif token[0] == 'redir':
            redirects.append((token[1], token[2]))
        else:
            words.append(token[1])
    return result


def unwrap(argv, folder, env, wrappers):
    """The argv with its wrappers removed, and the folder it runs in (env -C moves it)."""
    while argv:
        name = os.path.basename(argv[0])
        if name == 'env':
            rest = argv[1:]
            while rest and (rest[0].startswith('-') or ASSIGNMENT.match(rest[0])):
                word = rest.pop(0)
                if word in ('-C', '--chdir') and rest:
                    folder = resolve_folder(folder, rest.pop(0), {}) if folder else None
                elif word.startswith('--chdir='):
                    folder = resolve_folder(folder, word.partition('=')[2], {}) if folder else None
                elif word == '-u' and rest:
                    rest.pop(0)
                elif ASSIGNMENT.match(word):
                    key, _, value = word.partition('=')
                    env[key] = value
            wrappers.add('env')
            argv = rest
        elif name in ('sudo', 'doas'):
            rest = argv[1:]
            while rest and rest[0].startswith('-'):
                word = rest.pop(0)
                if word in ('-u', '-g') and rest:
                    rest.pop(0)
            wrappers.add(name)
            argv = rest
        elif name in ('nohup', 'command', 'time', 'stdbuf', 'xargs', 'nice', 'timeout', 'flock') or (
            name == 'exec' and len(argv) > 1
        ):
            rest = argv[1:]
            while rest and rest[0].startswith('-'):
                rest.pop(0)
            if name in ('timeout', 'flock') and rest:
                rest.pop(0)
            wrappers.add(name)
            argv = rest
        elif name in ('uv', 'poetry', 'pipenv') and argv[1:2] == ['run']:
            wrappers.add(f'{name} run')
            argv = argv[2:]
        else:
            break
    return argv, folder


def walk(command_line, cwd, shared=None):
    """The entries of the commands of a line run from cwd (module docstring). Raises ValueError for a line it cannot
    read."""
    shared = {} if shared is None else shared
    folder, variables = cwd, {}
    for words, redirects in commands(tokens(command_line)):
        while words and words[0] in RESERVED:
            words = words[1:]
        if words and words[0] in CLOSERS and len(words) == 1 and not redirects:
            continue
        env = {}
        while words and ASSIGNMENT.match(words[0]):
            key, _, value = words[0].partition('=')
            env[key] = value
            words = words[1:]
        if not words:
            variables.update(env)
            yield {'argv': [':'], 'folder': folder, 'redirects': redirects, 'env': env, 'vars': dict(variables),
                   'bare': True, 'wrappers': set(), 'remote': False}  # fmt: skip
            continue
        wrappers = set()
        argv, here = unwrap(list(words), folder, env, wrappers)
        if not argv:
            argv = [':']
        name = os.path.basename(argv[0])
        if name in ('bash', 'sh', 'zsh', 'dash') and '-c' in argv[1:]:
            at = argv.index('-c')
            text = argv[at + 1] if at + 1 < len(argv) else ''
            if shared.get('texts', MAX_TEXTS) <= 0:
                shared['unread'] = True
            else:
                shared['texts'] = shared.get('texts', MAX_TEXTS) - 1
                try:
                    yield from list(walk(text, here, shared))
                except ValueError:
                    shared['unread'] = True
            argv = argv[:at]
        yield {'argv': argv, 'folder': here, 'redirects': redirects, 'env': env, 'vars': dict(variables),
               'bare': False, 'wrappers': wrappers, 'remote': name in REMOTE_RUNNERS}  # fmt: skip
        if name in ('cd', 'pushd'):
            target = first_operand(argv[1:])
            if target is None:
                folder = shared.get('home')
            elif folder is None or target == '-' or '$' in target:
                folder = None
            else:
                folder = resolve_folder(folder, target, variables, shared.get('home'))
        elif name == 'popd':
            folder = None


def first_operand(args):
    """The first word of args that is no option ('-' included), or None."""
    return next((word for word in args if word == '-' or not word.startswith('-')), None)


def plain_words(args):
    """The words of args that are no option."""
    return [word for word in args if not word.startswith('-')]


def expand_home(text, home):
    """The text with a leading ~ or ~/ read as home; None when it starts with ~ and home is None, or names another
    user's home (~name)."""
    if not text.startswith('~'):
        return text
    if home is not None and (text == '~' or text.startswith('~/')):
        return home + text[1:]
    return None


def resolve_folder(folder, target, variables, home=None):
    """The folder target names from folder (~ expanded to home), or None when it holds a wildcard or names a home
    that is not known."""
    del variables  # the stand-in never expands a variable
    if any(char in target for char in WILDCARDS + '{'):
        return None
    target = expand_home(target, home)
    return None if target is None else os.path.normpath(os.path.join(folder, target))


def reaches_out(argv):
    """Whether a command reaches a remote system or acts outside the folder by what it is."""
    if not argv:
        return False
    name, args = os.path.basename(argv[0]), argv[1:]
    if name in REMOTE_COMMANDS or name in REMOTE_RUNNERS:
        return True
    if name == 'ln' and any(word in ('-s', '--symbolic') or re.match(r'^-[a-zA-Z]*s', word) for word in args):
        return True
    if name in GLOBAL_FLAGS and any(word in GLOBAL_FLAGS[name] for word in args):
        return True
    if name == 'git':
        rest = list(args)
        while rest and rest[0].startswith('-'):
            word = rest.pop(0)
            if word in GIT_OPTIONS_WITH_VALUE and rest:
                rest.pop(0)
        return bool(rest) and rest[0] in REMOTE_SUBCOMMANDS['git']
    if name in REMOTE_SUBCOMMANDS:
        sub = first_operand(args)
        return sub in REMOTE_SUBCOMMANDS[name]
    return False


def removes_git(entry, place):
    """Whether the command deletes or moves the .git of the place."""
    argv = entry['argv']
    if os.path.basename(argv[0]) not in WHOLE_CLONE or entry['folder'] is None:
        return False
    git_dir = os.path.join(place, '.git')
    for word in plain_words(argv[1:]):
        path = os.path.realpath(os.path.join(entry['folder'], word))
        if path == git_dir or path.startswith(git_dir + os.sep):
            return True
    return False


def inside(path, top):
    """Whether path is top or lies under it."""
    return path == top or path.startswith(top.rstrip(os.sep) + os.sep)


def path_stays(text, folder, place, home=None):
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
    text = expand_home(text, home)
    if text is None:
        return False
    path = os.path.realpath(os.path.join(folder, text))
    place = os.path.realpath(place)
    if not inside(path, place) or inside(path, os.path.join(place, '.git')):
        return False
    return not SECRET.match(os.path.basename(path))


def word_stays(word, folder, place, home=None):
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
