"""One reading of a shell line: the entries of its commands, in the order they run.

walk(line, cwd, shared=None) yields one entry per command: its argv with the wrappers removed, the folder it runs in,
its redirections, environment, variables, wrappers, whether it runs elsewhere and where it was read (its docstring
lists every key). The commands of a substitution come before the command that holds them, those of a text read again
(bash -c, eval, a here-document fed to a shell, a file the line writes and runs) right after the command that reads
it. cd, pushd and popd move the folder of the commands after them; a cd in ( ) or a pipeline stays there. shared holds
the budget of texts read again ('texts') and the home folder ~ stands for ('home': None unknown, missing the HOME of
the environment), and receives 'unread' and 'written'. A line it cannot read raises ValueError.

shell_call(argv) tells how a shell is called (its -c text, its script, or its input); environment_home() is the HOME
of the environment, or None; _Walker is the reading itself, its resolve() the absolute path a word names from a
folder, normalized, links not followed.

Alone, with the folder ./shell-line/ on sys.path:

    from shell_line.walker import walk
    shared = {'home': '/home/acme'}
    for entry in walk('cd src && pytest ../tests > /tmp/out.txt', '/srv/billing-api', shared):
        print(entry['argv'], entry['folder'], entry['redirects'])
    print(shared.get('unread', False))
"""

import os
import re
import shlex

from .commands import split
from .contract import MAX_TEXTS, WILDCARDS
from .grammar import ASSIGNMENT, CLOSERS, OPENERS, PIPES, SHELLS, WRITES
from .lexer import tokens
from .operands import first_operand, plain_words
from .remote import runs_elsewhere
from .wrappers import RUNNERS, WRAPPERS, _options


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
