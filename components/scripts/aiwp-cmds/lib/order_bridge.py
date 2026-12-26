#!/usr/bin/env python3
"""order_bridge: the person's orders of a session, as the hooks of a side write them, given to the publication
component as the order file it reads (--order), and spent back in the session's own file once the publication says so.

Usage:
  order_bridge.py --profile <file> check <kind> <target> [--work <name>]
  order_bridge.py --profile <file> run <kind> <target> [--work <name>] [--what <text>] -- <publication argv...>

<kind>: promote or bugfix. <target>: qa, main, merge (the order that publishes a fix, takes it down and closes its
works; --work: the work an order may name), or any (one of qa, main or merge).

The session's file is <orders root>/<caller.publication.orders.folder>/<kind>/<session id>: one line per order,
"order<TAB><UTC time><TAB><target>[<TAB><work>]", and one per order spent, "<spent word><TAB><UTC time><TAB><what>"
(promoted, fixed), which spends the order before it. The orders root is the profile's root, or what the argv of
orders.root prints. The session id is the variable the profile's caller.session_env names, read by the query of the
component session-env (<caller.scripts>/session-env/session-env.py query --id-env).

It turns that file into a temporary one of JSON lines, line for line (an order its object, a spent line the spent
entry of the order before it, any other line a note no order reads), so a line number is the same in both, and gives it
to publication.py: check runs its order-check, run appends --order <file>, --order-target and --order-work (the newest
order of the kind is the one judged, as the hooks' readers judge it) and --order-hint to the argv, which is the command
run. The temporary file's path is said as the session's file in every line the command prints. When the command prints
"order spent: line <n> of ...", "<spent word><TAB><UTC time><TAB><what>" (--what, default the target) is appended to the
session's file. Outside a session (the profile's locks, asked to session-env's query: its env variable empty and its
program exiting 1), nothing is asked: check passes saying nothing and run runs the argv as it is.
Exit: check: 0 an order, 1 none (the refusal on stderr); run: the command's own; 2 a usage error.
"""

import datetime
import os
import re
import subprocess
import sys
import tempfile
import threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import caller  # noqa: E402

KINDS = {'promote': 'promoted', 'bugfix': 'fixed'}
TARGETS = ('qa', 'main', 'merge', 'any')
SPENT = re.compile(r'^order spent: line (\d+) of ')


def session_env(profile, *words):
    """The query of the component session-env, by its path in the profile's components folder, with words, run from
    the profile's root: (its exit, its stdout, its stderr). A components folder without it is a usage error of the
    profile."""
    program = os.path.join(profile.scripts, 'session-env', 'session-env.py')
    if not os.path.isfile(program):
        raise caller.Usage(f'the components are not in the folder the profile names: {profile.scripts}')
    done = subprocess.run([sys.executable, '-I', '-B', program, 'query', *words], cwd=profile.root,
                          stdin=subprocess.DEVNULL, capture_output=True, text=True, check=False)  # fmt: skip
    return done.returncode, done.stdout, done.stderr


def in_session(profile):
    """Whether this process runs in a session, as the profile's locks tell it: true (or absent) always, false never;
    else session-env's query with the locks' env variable and program (exit 1 alone means no session; one that did not
    answer holds). Locks with neither: no session."""
    locks = profile.data.get('locks', True)
    if isinstance(locks, bool):
        return locks
    words = [*(['--env', locks['env']] if locks.get('env') else []),
             *(['--program', *profile.argv(locks['program'])] if locks.get('program') else [])]  # fmt: skip
    if not words:
        return False
    code, _out, err = session_env(profile, *words)
    if code == 2:
        raise caller.Usage(f"the profile's locks are no question session-env answers: {err.strip()}")
    return code != 1


def orders(profile):
    """The orders section of the profile's caller.publication."""
    given = profile.section('publication').get('orders')
    if not given:
        raise caller.Usage('the profile has no caller.publication.orders')
    return given


def orders_root(profile):
    """The folder the orders folder is in: the profile's root, or what orders.root prints."""
    words = orders(profile).get('root')
    if not words:
        return profile.root
    done = subprocess.run(profile.argv(words), capture_output=True, text=True, stdin=subprocess.DEVNULL, check=False)
    if done.returncode != 0 or not done.stdout.strip():
        raise caller.Refused(f'the root of the orders cannot be told ({" ".join(words)}: '
                             f'{(done.stderr or done.stdout).strip() or done.returncode}); nothing moved')  # fmt: skip
    return done.stdout.strip()


def offer(profile, kind, target, work):
    """What the person types for this order: <command> <target>, <command> --merge [<work>], or the three."""
    command = orders(profile)['commands'][kind]
    if target == 'any':
        return f'{command} qa, {command} main or {command} --merge'
    if target == 'merge':
        return f'{command} --merge' + (f' {work}' if work else '')
    return f'{command} {target}'


def session_file(profile, kind, target, work):
    """(the session's order file, its path as said); raises caller.Refused when the session has no id."""
    variable = str(profile.caller.get('session_env') or '')
    asked = offer(profile, kind, target, work)
    code, out, err = session_env(profile, '--id-env', variable) if variable else (1, '', '')
    if code == 2:
        raise caller.Usage(f"the profile's session_env is no variable name: {variable}")
    if code == 1 and ' is not a session id' in err:
        raise caller.Refused(f'no order: {variable} is not a session id; offer {asked}')
    ident = out.strip() if code == 0 else ''
    if not ident:
        raise caller.Refused(f'no order: there is no {variable or "session id"} in this environment; never ask the '
                             f'person to let you run it: offer {asked}')  # fmt: skip
    root = orders_root(profile)
    folder = orders(profile)['folder']
    path = os.path.join(root, folder, kind, ident)
    shown = os.path.relpath(path, profile.root) if path.startswith(profile.root + os.sep) else path
    return path, shown


def converted(path, kind):
    """The JSON lines of the session's order file, one per line of it (an absent file: None)."""
    import json

    try:
        with open(path, encoding='utf-8') as handle:
            lines = handle.read().splitlines()
    except FileNotFoundError:
        return None
    except (OSError, UnicodeDecodeError) as error:
        raise caller.Refused(f'the orders of this session cannot be read: {error}; nothing moved') from error
    out, last = [], None
    for number, line in enumerate(lines, 1):
        fields = line.split('\t')
        if fields[0] == 'order' and len(fields) >= 3:
            entry = {'at': fields[1], 'kind': kind, 'target': fields[2]}
            if len(fields) >= 4 and fields[3] not in ('', '-'):
                entry['work'] = fields[3]
            last = number
        elif fields[0] == KINDS[kind] and last is not None:
            entry = {'by': fields[2] if len(fields) > 2 else '', 'spent': last}
        else:
            entry = {'note': line}
        out.append(json.dumps(entry, sort_keys=True))
    return ''.join(f'{line}\n' for line in out)


def order_words(target, work, hint):
    """The order options of publication.py for this order."""
    words = []
    for word in ('qa', 'main', 'merge') if target == 'any' else (target,):
        words += ['--order-target', word]
    if target == 'merge' and work:
        words += ['--order-work', work]
    return words + ['--order-hint', hint]


def hint_of(profile, kind, target, work):
    """The hint a refusal of publication.py shows."""
    return f'the person types {offer(profile, kind, target, work)} in this session; never ask to run it otherwise'


class Bridge:
    """The temporary order file of one call: made from the session's file, removed at the end."""

    def __init__(self, profile, kind, target, work):
        """Reads the session's file and writes the temporary one."""
        self.path, self.shown = session_file(profile, kind, target, work)
        self.kind, self.target = kind, target
        self.folder = tempfile.mkdtemp(prefix='aiwp-order-')
        self.file = os.path.join(self.folder, 'orders.jsonl')
        text = converted(self.path, kind)
        if text is not None:
            with open(self.file, 'w', encoding='utf-8') as handle:
                handle.write(text)
        self.hint = hint_of(profile, kind, target, work)
        self.work = work

    def close(self):
        """Removes the temporary file."""
        for name in os.listdir(self.folder):
            os.unlink(os.path.join(self.folder, name))
        os.rmdir(self.folder)

    def said(self, text):
        """A line of the command with the temporary file said as the session's."""
        return text.replace(self.file, self.shown)

    def spend(self, what):
        """Appends the spent line to the session's file; a failure is said, the publication stands."""
        moment = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        try:
            with open(self.path, 'a', encoding='utf-8') as handle:
                handle.write(f'{KINDS[self.kind]}\t{moment}\t{what}\n')
        except OSError as error:
            print(f'attention: could not record "{KINDS[self.kind]}" in {self.shown} ({error}), so the order stays '
                  'open: tell the person', file=sys.stderr)  # fmt: skip


def spent(profile, kind, target, what):
    """Spends the session's order where nothing was published to spend it (every repository reused): its line as a
    publication writes it; nothing outside a session."""
    if not in_session(profile):
        return
    bridge = Bridge(profile, kind, target, None)
    try:
        bridge.spend(what)
    finally:
        bridge.close()


def check(profile, publication, kind, target, work=None):
    """The order-check of publication.py on the session's orders; returns its exit code (0 outside a session). A check
    that passes says nothing (the publication that takes the order says which line it is); a refusal is shown."""
    if not in_session(profile):
        return 0
    bridge = Bridge(profile, kind, target, work)
    try:
        words = [sys.executable, '-I', '-B', publication, 'order-check', bridge.file, '--kind', kind,
                 *order_words(target, work, bridge.hint)]  # fmt: skip
        done = subprocess.run(words, capture_output=True, text=True, stdin=subprocess.DEVNULL, check=False)
        if done.returncode != 0:
            sys.stdout.write(bridge.said(done.stdout))
        sys.stderr.write(bridge.said(done.stderr))
        return done.returncode
    finally:
        bridge.close()


def pump(stream, out, bridge, seen, kept=None):
    """Copies the lines of a stream of the command, said as the session's file; notes a spent order, and keeps every
    line in kept when given."""
    for line in iter(stream.readline, ''):
        if bridge is not None:
            if SPENT.match(line):
                seen.append(line)
            line = bridge.said(line)
        if kept is not None:
            kept.append(line)
        out.write(line)
        out.flush()
    stream.close()


def run(profile, argv, kind, target, work=None, what=None, lines=None, order=True, held=None):
    """Runs the argv with the order options of the session (none outside one, or with order false); spends the
    session's order when the command says it spent its own, or, with held (a list), appends True to it instead, so
    the caller spends it once what follows the publication is done too (spent). lines, a list: the lines of its stdout
    are appended to it. Returns the command's exit code."""
    bridge = Bridge(profile, kind, target, work) if order and in_session(profile) else None
    try:
        words = list(argv) + (['--order', bridge.file, *order_words(target, work, bridge.hint)] if bridge else [])
        try:
            process = subprocess.Popen(words, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                       stdin=subprocess.DEVNULL)  # fmt: skip
        except OSError as error:
            raise caller.Usage(f'cannot run {words[0]}: {error}') from error
        seen = []
        threads = [threading.Thread(target=pump, args=(process.stdout, sys.stdout, bridge, seen, lines)),
                   threading.Thread(target=pump, args=(process.stderr, sys.stderr, bridge, []))]  # fmt: skip
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        code = process.wait()
        if bridge is not None and seen and held is not None:
            held.append(True)
        elif bridge is not None and seen:
            bridge.spend(what or target)
        return code
    finally:
        if bridge is not None:
            bridge.close()


def parse(argv):
    """(profile file, command, kind, target, work, what, the argv after --)."""
    if len(argv) < 2 or argv[0] != '--profile':
        raise caller.Usage('order_bridge.py --profile <file> check|run <kind> <target> ... (--help)')
    profile, rest = argv[1], argv[2:]
    command_argv = []
    if '--' in rest:
        at = rest.index('--')
        rest, command_argv = rest[:at], rest[at + 1 :]
    if len(rest) < 3 or rest[0] not in ('check', 'run'):
        raise caller.Usage('order_bridge.py --profile <file> check|run <kind> <target> ... (--help)')
    command, kind, target, options = rest[0], rest[1], rest[2], rest[3:]
    if kind not in KINDS or target not in TARGETS:
        raise caller.Usage(f'<kind> is one of {", ".join(KINDS)} and <target> one of {", ".join(TARGETS)}')
    work = what = None
    while options:
        if options[0] in ('--work', '--what') and len(options) >= 2 and options[1]:
            if options[0] == '--work':
                work = options[1]
            else:
                what = options[1]
            options = options[2:]
        else:
            raise caller.Usage(f'unknown option: {options[0]}')
    if command == 'run' and not command_argv:
        raise caller.Usage('run needs -- and the command')
    if command == 'check' and command_argv:
        raise caller.Usage('check takes no command')
    return profile, command, kind, target, work, what, command_argv


def main(argv):
    """Runs one command; returns the exit code."""
    if argv[:1] in (['--help'], ['-h']):
        print(__doc__, end='')
        return 0
    try:
        file, command, kind, target, work, what, words = parse(argv)
        profile = caller.Profile(file)
        if command == 'check':
            return check(profile, os.path.join(profile.scripts, 'publication', 'publication.py'), kind, target, work)
        return run(profile, words, kind, target, work, what)
    except caller.Usage as error:
        print(f'error: {error}', file=sys.stderr)
        return 2
    except caller.Refused as error:
        print(f'refused: {error}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
