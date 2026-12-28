"""The wrappers removed before a command, and how the leading options of a word list are read.

WRAPPERS maps each wrapper (env, sudo, timeout, xargs...) and RUNNERS each runner (uv run, poetry run...) to three
things: the options that take a value, those that move the folder, and those naming a file it reads (<) or writes (>).
_options(rest, with_value) pops the leading options of a list and returns [(option, value or None)]: an option of
with_value takes the next word or what follows its letter, --name=value splits, -- ends them.

Alone, with the folder ./shell-line/ on sys.path:

    from shell_line.wrappers import WRAPPERS, _options
    rest = ['-n', '5', 'make', 'all']
    print(_options(rest, WRAPPERS['nice'][0]), rest)   # [('-n', '5')] ['make', 'all']
"""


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
