"""The rename of the session: records the name the current session should take, and the hook scripts/session-title.py
(UserPromptSubmit and SessionStart) applies it at its next firing, with the same effect as /rename. The model cannot
run /rename; a hook can, so the skills and /rename-workspace run this and, at exit 0, launch a background subagent,
the rename trigger: its end fires the hook, which applies the name in a few seconds (a trigger that fails leaves it
to the next firing of the hook).

The names a session takes (decided by the owner, maintainers/plans/session-names.md of the product repository):
ai-workspace-NN for a session that runs no request, rq-<words> for /request, rq-done-<words> with its closing board,
rq-closed-<words> at the end of /merge, ai-workspace-release-<project> and ai-workspace-closed-release-<project> for
a release, fix-<words>, fix-done-<words> and fix-closed-<words> for a fix of qa or main (/bugfix; the commands that
start them register in LIFE_COMMANDS of session-title.py). A name the workspace gives is never the name of another
running session of the machine.
These are the names and places of an installed workspace, the defaults of Profile (PROFILE). The maintenance of the
product's repository runs this same code with a profile of its own (caw-NN, caw-release-<environment>, its
/caw-request, /caw-promote and /caw-bugfix, its maintainers/requests/, one store at its main root), set by its
tests/caw-session-name.py before the first call.

Commands (the session is the one of CLAUDE_CODE_SESSION_ID, which Claude Code sets for the commands it runs):
  done                      <kind>-done-<words> of the request this session runs (rq- or fix-; a release session:
                            ai-workspace-closed-release-<project>)
  closed [--request <file>] <kind>-closed-<words>: the words the request's /request used (its file as a path
                            from the root, or a bare name looked up in custom/requests/, doing/ and qa/*/), else
                            the first suggestion of its **Session:** line, else its file name; with no --request,
                            the request this session runs (a release session: ai-workspace-closed-release-<project>)
  text [--kind rq|fix] <text>  rq-<text normalized> (lowercase ASCII, no accents, words joined by hyphens), with
                            -02, -03... when a running session holds it: /rename-workspace, and the new name the
                            person gives when both suggestions of a request are held (only then the session keeps
                            that request, so done and closed --request take these words; any other text leaves the
                            request the session ran before, which is no longer its topic)
done and closed with --suffix take -02, -03... when a running session holds the name; without it, a held name records
nothing and exits 3, so the skill asks the person first (close that session, or the suffix). A suffix a name takes, by
any path (text, --suffix, the hook), becomes part of the session's words, so every next name keeps it:
rq-ajuste-02, then rq-done-ajuste-02, then rq-closed-ajuste-02.
The workspace is always the folder above this script's scripts/: there is no option to name another one, so the allow
rule of setup-claude.sh lets it write only .history/session-names/ of its own workspace.

The store, shared with the hook: one file per session id in the git-ignored .history/session-names/<id>.json
({"applied": the name the hook gave, "wanted": the name to apply at the next firing, "kind": rq, fix or release,
"words": the words of that life, with the suffix its name took (none yet while every suggestion of its request is
held and the person has not given a name), "request": the file name of its request, "time": the last write}), written
under the lock .history/session-names/.lock. The running sessions are Claude Code's registry of running sessions
(one file per session in ~/.claude/sessions/, or $CLAUDE_CONFIG_DIR/sessions/: every one with a live process, opened
in any folder), plus the names of this store for the sessions the registry does not show yet (written in the
last two minutes; with no registry at all, in the last 12 hours).

Exit codes: 0 the name recorded, 1 it could not (no session id, no request in this session, the store not writable),
2 a usage error, 3 the name is held by another running session (nothing recorded).
Usage: python3 -I -B scripts/session-rename.py done|closed [--request <file>] [--suffix] | text [--kind rq|fix] <text>
"""

import argparse
import contextlib
import dataclasses
import fcntl
import glob
import json
import os
import re
import sys
import time
import typing
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
# The workspace: always the folder above scripts/ (the tests give main another root, never the command line).
ROOT = os.path.dirname(HERE)


@dataclasses.dataclass(frozen=True)
class Profile:
    """The names and the places of the side that names its sessions. One implementation serves an installed workspace
    (the defaults, PROFILE) and the maintenance of the product's repository, which loads these modules and sets its own
    profile (its tests/caw-session-name.py); only these values differ between them.
    numbered: <numbered>-NN for a session that runs no request; release, closed_release: <release>-<words> while a
    release runs, <closed_release>-<words> at its end; commands: (role, slash command) of the commands that name a
    session (request, promote, bugfix); request_places: the folders, relative to the root, where /request looks up a
    bare file name, in order; merged_places: the same for closed --request (glob patterns allowed); rename: the command
    the hook tells the model to run for a new name; store: the folder of the store, an absolute path (None: the
    .history/session-names/ of the root)."""

    numbered: str = 'ai-workspace'
    release: str = 'ai-workspace-release'
    closed_release: str = 'ai-workspace-closed-release'
    commands: tuple = (('request', 'request'), ('promote', 'promote'), ('bugfix', 'bugfix'))
    request_places: tuple = ('custom/requests', 'custom/requests/doing')
    merged_places: tuple = ('custom/requests', 'custom/requests/doing', 'custom/requests/qa/*')
    rename: str = 'python3 -I -B scripts/session-rename.py'
    store: typing.Optional[str] = None

    def command(self, role):
        """Returns the slash command (without its /) of a role: request, promote or bugfix."""
        return dict(self.commands).get(role, role)

    def numbered_pattern(self):
        """Returns the pattern of a numbered name, <numbered>-NN, its number the first group."""
        return re.compile(re.escape(self.numbered) + r'-([0-9]+)')


# The profile in use: an installed workspace's, unless the maintenance sets its own before the first call.
PROFILE = Profile()
# A name the workspace gives: lowercase kebab, never longer than this.
NAME = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*')
MAX_NAME = 80
# The words of a name: at most this long, cut at a word.
MAX_WORDS = 60
# The wanted name of a session after /clear: the next ai-workspace-NN, computed when the hook applies it.
NUMBERED_WANTED = '#numbered'
KINDS = ('rq', 'fix', 'release')
# A session id names its file: a plain name only (the same pattern as the merge orders).
SESSION_ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]{0,127}')
SESSION_LINE = re.compile(r'^[ \t]*\*\*Session:\*\*[ \t]*(.*?)[ \t]*$', re.M)
DATE_PREFIX = re.compile(r'^[0-9]{4}-[0-9]{2}-[0-9]{2}-')
MAX_READ = 200_000
# A name of the store counts as running while its session is in the registry, or for this long after its last write
# (a session the registry does not show yet); with no registry at all, for the longest a session is expected to run.
GRACE_SECONDS = 120
CLAIM_TTL_SECONDS = 12 * 3600
# The file of a session that runs no more is removed this long after its last write (the hook does it at a startup).
KEEP_SECONDS = 30 * 86400
# Words left out of a /bugfix description when it gives the two words of fix-<words> (English, Portuguese, Spanish).
STOP_WORDS = frozenset(
    'a an and are as at be by de del do da das dos e el em en es for from in is it its la las los na no nao not o of '
    'on or os para por que se the this that to um uma un una with y'.split()
)
EXIT_HELD = 3


def registry_folder():
    """Returns the folder where Claude Code keeps one file per running session (not a documented interface)."""
    base = os.environ.get('CLAUDE_CONFIG_DIR') or os.path.join(os.path.expanduser('~'), '.claude')
    return os.path.join(base, 'sessions')


def pid_alive(pid):
    """True when a process with that pid runs."""
    try:
        os.kill(int(pid), 0)
    except (OSError, ValueError, TypeError):
        return False
    return True


def active_sessions():
    """Returns {session id: name} of the running Claude Code sessions of the machine, whatever folder each one was
    opened in (another installed workspace, the maintenance's root or a work clone, any other folder), so a name given
    is never the name of another running session; None when the registry cannot be read."""
    folder = registry_folder()
    if not os.path.isdir(folder):
        return None
    sessions = {}
    for entry in os.listdir(folder):
        if not entry.endswith('.json'):
            continue
        try:
            with open(os.path.join(folder, entry), encoding='utf-8') as handle:
                info = json.load(handle)
        except (OSError, ValueError):
            continue
        if not isinstance(info, dict) or not pid_alive(info.get('pid')):
            continue
        sessions[str(info.get('sessionId') or '')] = str(info.get('name') or '')
    return sessions


def valid_id(session_id):
    """True when a session id is a plain name that may name a file."""
    return isinstance(session_id, str) and bool(SESSION_ID.fullmatch(session_id))


def valid_name(name):
    """True when a name is one the workspace may give: lowercase kebab, at most MAX_NAME long."""
    return isinstance(name, str) and len(name) <= MAX_NAME and bool(NAME.fullmatch(name))


def store_folder(root):
    """Returns the folder of the store: the one of the profile in use (PROFILE.store), else .history/session-names/
    of the workspace."""
    return PROFILE.store or os.path.join(root, '.history', 'session-names')


@contextlib.contextmanager
def locked(root):
    """Holds the lock of the store, so two sessions never take the same name."""
    folder = store_folder(root)
    os.makedirs(folder, exist_ok=True)
    descriptor = os.open(os.path.join(folder, '.lock'), os.O_RDWR | os.O_CREAT | getattr(os, 'O_NOFOLLOW', 0), 0o600)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX)
        yield
    finally:
        os.close(descriptor)


def clean_state(data):
    """Returns the known fields of a state read from disk, each with a valid value; anything else dropped."""
    if not isinstance(data, dict):
        return None
    state = {}
    for key in ('applied', 'wanted'):
        value = data.get(key)
        if valid_name(value) or (key == 'wanted' and value == NUMBERED_WANTED):
            state[key] = value
    if data.get('kind') in KINDS:
        state['kind'] = data['kind']
        if valid_name(data.get('words')):
            state['words'] = data['words']
    request = data.get('request')
    if isinstance(request, str) and request and '/' not in request and len(request) <= 200:
        state['request'] = request
    if isinstance(data.get('time'), (int, float)):
        state['time'] = float(data['time'])
    return state


def read_state(root, session_id):
    """Returns the state of a session, or None when it has none (or it cannot be read, or the id is not plain)."""
    if not valid_id(session_id):
        return None
    path = os.path.join(store_folder(root), session_id + '.json')
    if os.path.islink(path):
        return None
    try:
        with open(path, encoding='utf-8') as handle:
            return clean_state(json.load(handle))
    except (OSError, ValueError):
        return None


def write_state(root, session_id, state):
    """Writes the state of a session (with the time of now), whole, never through a link; call it under the lock."""
    if not valid_id(session_id):
        return
    path = os.path.join(store_folder(root), session_id + '.json')
    temporary = path + '.tmp'
    flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, 'O_NOFOLLOW', 0)
    descriptor = os.open(temporary, flags, 0o600)
    with os.fdopen(descriptor, 'w', encoding='utf-8') as handle:
        json.dump({**state, 'time': time.time()}, handle)
    os.replace(temporary, path)


def all_states(root):
    """Returns {session id: state} of every file of the store that can be read."""
    try:
        entries = os.listdir(store_folder(root))
    except OSError:
        return {}
    states = {}
    for entry in entries:
        if entry.endswith('.json') and valid_id(entry[: -len('.json')]):
            state = read_state(root, entry[: -len('.json')])
            if state is not None:
                states[entry[: -len('.json')]] = state
    return states


def running_names(root, session_id, active=None):
    """Returns the names held by the other running sessions of the machine: their names in the registry, plus the
    names (applied or wanted) of the store for the sessions in the registry or written in the last GRACE_SECONDS
    (with no registry: CLAIM_TTL_SECONDS). active: the registry already read, else it is read here."""
    active = active_sessions() if active is None else active
    now = time.time()
    names = {name for key, name in (active or {}).items() if key != session_id and name}
    for key, state in all_states(root).items():
        if key == session_id:
            continue
        age = now - state.get('time', 0.0)
        if (key in active or age < GRACE_SECONDS) if active is not None else age < CLAIM_TTL_SECONDS:
            names |= {state.get('applied'), state.get('wanted')} - {None, NUMBERED_WANTED}
    return names


def forget_ended(root, active):
    """Removes the files of the store whose session is not in the registry and was last written more than
    KEEP_SECONDS ago; nothing without a registry. Call it under the lock."""
    if active is None:
        return
    now = time.time()
    for key, state in all_states(root).items():
        if key not in active and now - state.get('time', 0.0) > KEEP_SECONDS:
            with contextlib.suppress(OSError):
                os.remove(os.path.join(store_folder(root), key + '.json'))


def numbered_name(taken, previous=()):
    """Returns <numbered>-NN of the profile (ai-workspace-NN in an installed workspace): NN one more than the highest
    among the names taken and the names this session had before (previous: one name or several), so a /clear never
    gives back the same one; two digits, three after 99."""
    previous = [previous] if isinstance(previous, str) else [name for name in previous or () if name]
    numbered = PROFILE.numbered_pattern()
    numbers = {int(found.group(1)) for found in map(numbered.fullmatch, [*taken, *previous]) if found}
    return f'{PROFILE.numbered}-{max(numbers, default=0) + 1:02d}'


def with_suffix(name, taken):
    """Returns the name, or the name with -02, -03... when a running session holds it."""
    if name not in taken:
        return name
    number = 2
    while f'{name}-{number:02d}' in taken:
        number += 1
    return f'{name}-{number:02d}'


def suffixed_life(life, given, name):
    """Returns the life (kind, words, request) of a name given that became name (with_suffix): the suffix it took
    added to the words, so every next name of the session (done, closed) keeps it; the life as it is otherwise."""
    if name == given or not life.get('words') or not name.startswith(given):
        return life
    return {**life, 'words': life['words'] + name[len(given) :]}


def words_of(text, limit=MAX_WORDS):
    """Returns the text normalized: lowercase ASCII with no accents, its words joined by hyphens, cut at a word to at
    most limit characters ('' when nothing is left)."""
    plain = unicodedata.normalize('NFKD', str(text)).encode('ascii', 'ignore').decode('ascii').lower()
    words = re.findall(r'[a-z0-9]+', plain)
    while words and len('-'.join(words)) > limit:
        words.pop()
    return '-'.join(words)


def strip_kind(words):
    """Returns the words without a leading rq- or fix- (a suggestion written with its prefix)."""
    for kind in ('rq-', 'fix-'):
        if words.startswith(kind):
            return words[len(kind) :]
    return words


def first_words(words, counts=(2, 3)):
    """Returns the suggestions made of the first two and the first three of the words, without repeats."""
    suggestions = []
    for count in counts:
        if len(words) >= count or not suggestions:
            found = '-'.join(words[:count])
            if found and found not in suggestions:
                suggestions.append(found)
    return suggestions


def line_suggestions(text):
    """Returns the words of the suggestions of a request's **Session:** line (rq-<a>-<b> | rq-<c>-<d>), at most two,
    or [] when it has no such line."""
    found = SESSION_LINE.search(text)
    if not found:
        return []
    suggestions = []
    for item in found.group(1).split('|'):
        words = strip_kind(words_of(item.replace('`', '')))
        if words and words not in suggestions:
            suggestions.append(words)
    return suggestions[:2]


def file_suggestions(path):
    """Returns the suggestions taken from a request's file name: its first two words, then its first three, the date
    in front left out."""
    stem = os.path.basename(path)
    stem = stem[: -len('.md')] if stem.endswith('.md') else stem
    return first_words([word for word in words_of(DATE_PREFIX.sub('', stem)).split('-') if word])


def request_suggestions(path, text):
    """Returns the suggestions of a request: its **Session:** line, else its file name."""
    return line_suggestions(text) or file_suggestions(path)


def description_suggestions(text):
    """Returns the suggestions taken from a description: its first two words, then its first three, the short common
    words (STOP_WORDS) left out; [] when nothing is left."""
    return first_words([word for word in words_of(text, MAX_READ).split('-') if word and word not in STOP_WORDS])


def end_name(stage, kind, words):
    """Returns the name of the end of a life: <kind>-<stage>-<words> (done or closed), or <closed_release>-<words> of
    the profile for a release (ai-workspace-closed-release-<project> in an installed workspace)."""
    if kind == 'release':
        return f'{PROFILE.closed_release}-{words}'
    return f'{kind}-{stage}-{words}'


def record(root, session_id, name, life, suffix=False):
    """Records the wanted name of a session, with its life (kind, words with the suffix the name took, request), over
    the applied name and the life the session already has. The request the session had stays only in the held case
    (a kind and no words: the hook held every suggestion of that request, so the name given now is its name) or for a
    life with no words; a life with words carries its own request (done and closed) or none (text). Returns
    ('ok', name), or ('held', name) when another running session holds it and suffix is False (nothing recorded)."""
    with locked(root):
        taken = running_names(root, session_id)
        given = name
        if name in taken:
            if not suffix:
                return 'held', name
            name = with_suffix(name, taken)
        life = suffixed_life(life, given, name)
        before = read_state(root, session_id) or {}
        held = bool(before.get('kind')) and not before.get('words')
        kept = ('applied', 'kind', 'words', 'request') if held or not life.get('words') else ('applied', 'kind')
        state = {key: value for key, value in before.items() if key in kept}
        state.update({key: value for key, value in life.items() if value})
        state['wanted'] = name
        write_state(root, session_id, state)
    return 'ok', name


def read_text(path):
    """Returns the start of a file, or '' when it cannot be read."""
    try:
        with open(path, encoding='utf-8', errors='replace') as handle:
            return handle.read(MAX_READ)
    except OSError:
        return ''


def request_path(root, argument):
    """Returns the file of a request named by --request: a path from the root (inside it), or a bare name found in the
    merged_places of the profile, in order (in an installed workspace custom/requests/, custom/requests/doing/, then
    custom/requests/qa/<project>/); None when there is none."""
    base = os.path.realpath(root)
    if '/' in argument:
        path = os.path.realpath(os.path.join(root, argument))
        return path if path.startswith(base + os.sep) and os.path.isfile(path) else None
    places = []
    for place in PROFILE.merged_places:
        places += sorted(glob.glob(os.path.join(glob.escape(root), place, glob.escape(argument))))
    return next((place for place in places if os.path.isfile(place)), None)


def request_life(root, argument):
    """Returns (kind, words) of a request: the ones its /request used (the newest file of the store that names it),
    else the first suggestion of its **Session:** line, else its file name; (None, None) when no words are found."""
    name = os.path.basename(argument.rstrip('/'))
    used = [state for state in all_states(root).values() if state.get('request') == name and state.get('words')]
    if used:
        newest = max(used, key=lambda state: state.get('time', 0.0))
        return newest['kind'], newest['words']
    path = request_path(root, argument)
    suggestions = request_suggestions(name, read_text(path) if path else '')
    return ('rq', suggestions[0]) if suggestions else (None, None)


def parse(argv):
    """Returns the parsed command line; a usage error exits 2."""
    parser = argparse.ArgumentParser(
        prog='session-rename.py',
        description=(
            'Records the name the current session takes at the next firing of scripts/session-title.py, in '
            ".history/session-names/ of the workspace above this script's scripts/ (no option names another)."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            'Exit codes: 0 recorded, 1 could not (no session id, no request in this session, the store not '
            'writable), 2 usage, 3 held by another running session (nothing recorded).\n'
            'Examples:\n'
            '  python3 -I -B scripts/session-rename.py done\n'
            '  python3 -I -B scripts/session-rename.py closed --request custom/requests/qa/billing/add-login.md\n'
            '  python3 -I -B scripts/session-rename.py done --suffix\n'
            "  python3 -I -B scripts/session-rename.py text 'Ajuste do Login SSO'"
        ),
    )
    commands = parser.add_subparsers(dest='command', required=True)
    done = commands.add_parser('done', help='<kind>-done-<words> of the request this session runs')
    done.add_argument('--suffix', action='store_true', help='take -02, -03... when the name is held')
    closed = commands.add_parser('closed', help='<kind>-closed-<words>, of this session or of --request')
    closed.add_argument('--request', help='the request merged: a path from the root, or a bare file name')
    closed.add_argument('--suffix', action='store_true', help='take -02, -03... when the name is held')
    text = commands.add_parser('text', help='rq-<text normalized>, with -02, -03... when held')
    text.add_argument('--kind', choices=('rq', 'fix'), default='rq', help='the prefix (default: rq)')
    text.add_argument('text', nargs='+', help='the words of the name')
    return parser.parse_args(argv)


def wanted_of(args, root, session_id):
    """Returns (name, life, suffix) the command asks for, or (None, message, 1) when it has no name to give."""
    if args.command == 'text':
        words = strip_kind(words_of(' '.join(args.text)))
        if not words:
            return None, 'session-rename: the text holds no letter or digit', 2
        return f'{args.kind}-{words}', {'kind': args.kind, 'words': words}, True
    if args.command == 'closed' and args.request:
        kind, words = request_life(root, args.request)
        request = os.path.basename(args.request.rstrip('/'))
    else:
        state = read_state(root, session_id) or {}
        kind, words, request = state.get('kind'), state.get('words'), state.get('request')
    if not kind or not words:
        return None, 'session-rename: this session runs no request: nothing to rename', 1
    return end_name(args.command, kind, words), {'kind': kind, 'words': words, 'request': request}, args.suffix


def main(argv=None, root=None):
    """Entry point: records the wanted name and prints it; returns the exit code. root: the workspace, ROOT unless a
    test gives another one (never from the command line)."""
    args = parse(sys.argv[1:] if argv is None else argv)
    session_id = os.environ.get('CLAUDE_CODE_SESSION_ID', '')
    if not valid_id(session_id):
        print(
            'session-rename: no session id (CLAUDE_CODE_SESSION_ID): run it from a Claude Code session', file=sys.stderr
        )
        return 1
    root = os.path.abspath(ROOT if root is None else root)
    name, life, suffix = wanted_of(args, root, session_id)
    if name is None:
        print(life, file=sys.stderr)
        return suffix
    if not valid_name(name):
        print(f'session-rename: {name} is not a valid session name', file=sys.stderr)
        return 1
    try:
        status, name = record(root, session_id, name, life, suffix)
    except OSError as error:
        print(f'session-rename: the store could not be written: {error}', file=sys.stderr)
        return 1
    if status == 'held':
        print(f'held: {name} is the name of another running session; nothing recorded')
        return EXIT_HELD
    print(f'wanted: {name} (the hook applies it when the rename trigger ends, in a few seconds)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
