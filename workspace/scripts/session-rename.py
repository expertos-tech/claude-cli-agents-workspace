"""The rename of the session: records the name the current session should take, and the hook scripts/session-title.py
(UserPromptSubmit and SessionStart) applies it at its next firing, with the same effect as /rename. The model cannot
run /rename; a hook can, so the skills and /rename-workspace run this and, at exit 0, launch a background subagent,
the rename trigger: its end fires the hook, which applies the name in a few seconds (a trigger that fails leaves it
to the next firing of the hook).

The names a session takes (decided by the owner, maintainers/plans/session-names.md of the product repository), in a
workspace with no tag; the tag of .claude/workspace-tag (scripts/workspace-tag.py), when there is one, says which
workspace of the machine a session belongs to: ai-<tag>-NN, <tag>-rq-<words> (<tag>- before every kind below),
ai-<tag>-release-<project>, ai-<tag>-closed-release-<project>. The words and the **Session:** lines of the
requests never hold it; one written with a tag (acmep-rq-login-sso) is read without it:
ai-workspace-NN for a session that runs no request, rq-<words> for /request, rq-done-<words> with its closing board,
rq-closed-<words> at the end of /merge, ai-workspace-release-<project> and ai-workspace-closed-release-<project> for
a release, fix-<words>, fix-done-<words> and fix-closed-<words> for a fix of qa or main (/bugfix; the commands that
start them register in LIFE_COMMANDS of session-title.py), plan-<words> and plan-closed-<words> for a session that
writes a plan (/draft-prompt, at its first save, then /merge of its clone), new-rq-<words> and new-rq-closed-<words>
for one that writes a request (/new-request; from a plan of the same session, plan- becomes new-rq-). A name the
workspace gives is never the name of another running session of the machine.
These are the names and places of an installed workspace, the defaults of Profile (PROFILE). The maintenance of the
product's repository runs this same code with a profile of its own (the fixed tag caw: caw-rq-<words>, caw-NN,
caw-release-<environment>, its /caw-request, /caw-promote and /caw-bugfix, its maintainers/requests/, one store at its
main root), set by its scripts/caw-session-name.py before the first call.

Commands (the session is the one of CLAUDE_CODE_SESSION_ID, which Claude Code sets for the commands it runs; each
name with the tag in front, as above):
  done                      <kind>-done-<words> of the request this session runs (rq- or fix-; a release session:
                            ai-workspace-closed-release-<project>; a plan or new-rq session has no done name: exit 1)
  closed [--request <file>] <kind>-closed-<words>: the words the request's /request used (its file as a path
                            from the root, or a bare name, with or without .md, found through the index of
                            custom/: scripts/index.py show, in to-do, doing, dev, qa or main), else the first
                            suggestion of its **Session:** line, else its file name; with no --request, the request
                            this session runs (a release session: ai-workspace-closed-release-<project>)
  text [--kind rq|fix|plan|new-rq] <text>  <kind>-<text normalized> (lowercase ASCII, no accents, words joined by
                            hyphens; default rq), with -02, -03... when a running session holds it: /rename-workspace,
                            the new name the person gives when both suggestions of a request are held (only then the
                            session keeps that request, so done and closed --request take these words; any other
                            text leaves the request the session ran before, which is no longer its topic), and the
                            first save of /draft-prompt (--kind plan) and /new-request (--kind new-rq), their text
                            the kebab slug of the file saved, a date in front left out; a session that runs a
                            request, a fix or a release keeps its name (exit 1: a side plan does not rename it)
  summary <words>           <kind>-<words> of the rq or fix life this session runs, its kind and request kept: the
                            functional summary the model writes of a name the hook took from free text (a loose
                            /request <text>, /bugfix <env> <description>), two to four words of at most 30 characters
                            (exit 2 otherwise), with -02, -03... when a running session holds it (no question: it
                            replaces a provisional name nobody chose); once per life: a second call, or a session with
                            no rq or fix life, exits 1 and records nothing (the person renames through
                            /rename-workspace)
  works <json>              read only, no session id needed: the open works of index.py status --works (a JSON
                            list of {"work", "request", "clones"}) printed back as JSON, each work given the session
                            of its request: "session", the name of the session of the store whose request it is (a
                            running one first, else the one written last; the name the registry shows for a running
                            one), and "running", whether that session is in the registry (left out when the registry
                            cannot be read); a work whose request no session of the store names gets neither. The
                            wrappers of index status run it (scripts/aiwp-cmds.sh, the maintenance's scripts/caw-work.sh
                            through scripts/caw-session-name.py)
done and closed with --suffix take -02, -03... when a running session holds the name; without it, a held name records
nothing and exits 3, so the skill asks the person first (close that session, or the suffix). A suffix a name takes, by
any path (text, --suffix, the hook), becomes part of the session's words, so every next name keeps it:
rq-ajuste-02, then rq-done-ajuste-02, then rq-closed-ajuste-02.
The workspace is always the folder above this script's scripts/: there is no option to name another one, so the allow
rule of setup-claude.sh lets it write only .history/session-names/ of its own workspace.

The store, shared with the hook: one file per session id in the git-ignored .history/session-names/<id>.json
({"applied": the name the hook gave, "wanted": the name to apply at the next firing, "kind": rq, fix, release, plan
or new-rq,
"words": the words of that life, with the suffix its name took (none yet while every suggestion of its request is
held and the person has not given a name), "request": the file name of its request, "summary": true once the life took
its summary, "time": the last write}), written
under the lock .history/session-names/.lock. The running sessions are Claude Code's registry of running sessions
(one file per session in ~/.claude/sessions/, or $CLAUDE_CONFIG_DIR/sessions/: every one with a live process, opened
in any folder), plus the names of this store for the sessions the registry does not show yet (written in the
last two minutes; with no registry at all, in the last 12 hours). The number of a new numbered name counts only the
names the registry shows for the running sessions, plus the names of this store it does not show yet (written in the
last two minutes, or of a session the registry shows with no name): a name a session no longer has never keeps the
count going, and none open gives 01. The hook makes the store follow a title changed outside it (/rename, Claude
Code), so it keeps no older name for that session.
The request of a bare name (here and in the hook): the entry of the index of custom/ (scripts/index.py next to this
script, run as python3 -I -B with a deadline), never a folder tried; no index, an unknown name, a failed or late run of
the script: no request, and the name comes from the bare name alone.

Exit codes: 0 the name recorded, 1 it could not (no session id, no request in this session, a summary already taken,
the store not writable), 2 a usage error (a summary out of two to four words or over 30 characters), 3 the name is held
by another running session (nothing recorded).
Usage: python3 -I -B scripts/session-rename.py done|closed [--request <file>] [--suffix]
       | text [--kind rq|fix|plan|new-rq] <text> | summary <words>
       python3 -I -B scripts/session-rename.py works <json>
"""

import argparse
import contextlib
import dataclasses
import fcntl
import functools
import glob
import importlib.util
import json
import os
import re
import subprocess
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
    profile (its scripts/caw-session-name.py); only these values differ between them.
    tag: what every name of a life begins with, <tag>-rq-<words> ('': no tag, rq-<words>); an installed workspace's is
    the one of its .claude/workspace-tag, which also gives its numbered and release names (tagged), the maintenance's
    is fixed;
    numbered: <numbered>-NN for a session that runs no request; release, closed_release: <release>-<words> while a
    release runs, <closed_release>-<words> at its end; commands: (role, slash command) of the commands that name a
    session (request, promote, bugfix); index_root: the data root, relative to the root, whose requests/index.json
    gives the file of a bare name first (indexed_request); request_places: the folders, relative to the root, where
    /request then looks up a bare file name the index does not give, in order (none in an installed workspace: the
    index alone, BR-9 of index-json-part-2); merged_places: the same for closed --request (glob patterns allowed);
    rename: the command
    the hook tells the model to run for a new name; store: the folder of the store, an absolute path (None: the
    .history/session-names/ of the root)."""

    tag: str = ''
    numbered: str = 'ai-workspace'
    release: str = 'ai-workspace-release'
    closed_release: str = 'ai-workspace-closed-release'
    commands: tuple = (('request', 'request'), ('promote', 'promote'), ('bugfix', 'bugfix'))
    index_root: str = 'custom'
    request_places: tuple = ()
    merged_places: tuple = ()
    rename: str = 'python3 -I -B scripts/session-rename.py'
    store: typing.Optional[str] = None

    def command(self, role):
        """Returns the slash command (without its /) of a role: request, promote or bugfix."""
        return dict(self.commands).get(role, role)

    def life_name(self, kind, words, stage=''):
        """Returns the name of a life of kind rq, fix, plan or new-rq: [<tag>-]<kind>[-<stage>]-<words>, stage done or
        closed at its end."""
        return '-'.join(part for part in (self.tag, kind, stage, words) if part)

    def numbered_pattern(self):
        """Returns the pattern of a numbered name, <numbered>-NN, its number the first group."""
        return re.compile(re.escape(self.numbered) + r'-([0-9]+)')


# The profile in use: an installed workspace's, unless the maintenance sets its own before the first call.
PROFILE = Profile()
# A name the workspace gives: lowercase kebab, never longer than this and its tag.
NAME = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*')
MAX_NAME = 80
# The words of a name: at most this long, cut at a word.
MAX_WORDS = 60
# The wanted name of a session after /clear: the next ai-workspace-NN, computed when the hook applies it.
NUMBERED_WANTED = '#numbered'
KINDS = ('rq', 'fix', 'release', 'plan', 'new-rq')
# The kinds text gives; the kinds of a session that writes a plan or a request, which end only with closed (no done).
TEXT_KINDS = ('rq', 'fix', 'plan', 'new-rq')
WRITING_KINDS = ('plan', 'new-rq')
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
# The filler words of a prompt, left out with STOP_WORDS (English, Portuguese, Spanish, without accents): requests and
# courtesy, time, and the verbs that only ask, so "faca agora a atualizacao..." never names faca-agora.
FILLER_WORDS = frozenset(
    'please favor now agora ahora faca faz fazer pode poderia preciso quero gostaria vamos can could need want let '
    'lets haz hacer quiero necesito'.split()
)
# The functional summary of a name taken from free text (summary): the kinds whose words it replaces, how many words
# and how many characters of words it may hold.
SUMMARY_KINDS = ('rq', 'fix')
SUMMARY_WORDS = (2, 4)
MAX_SUMMARY = 30
EXIT_HELD = 3
# The index of the requests (scripts/index.py, beside this script) and the statuses where a request has its file in
# custom/requests/; a name it may take (never an option); how long its run may take.
INDEX_SCRIPT = os.path.join(HERE, 'index.py')
INDEX_STATUSES = ('to-do', 'doing', 'dev', 'qa', 'main')
INDEX_NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]{0,199}')
INDEX_TIMEOUT_SECONDS = 3


@functools.lru_cache(maxsize=1)
def tags():
    """Returns scripts/workspace-tag.py loaded as a module: what a tag is and where an installed workspace keeps it."""
    path = os.path.join(HERE, 'workspace-tag.py')
    spec = importlib.util.spec_from_file_location('aiwp_workspace_tag', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@contextlib.contextmanager
def tagged(root):
    """Gives the profile in use the tag of the workspace at root (.claude/workspace-tag, read once) while a command or
    the hook runs: ai-<tag> for its numbered and release names. A profile with a tag of its own (the maintenance's) and
    a workspace with no tag keep their names as they are."""
    global PROFILE
    before = PROFILE
    try:
        tag = '' if before.tag else tags().read_tag(root)
    except Exception:  # noqa: BLE001 - a tag that cannot be read leaves the names with none, never a failed prompt
        tag = ''
    if tag:
        PROFILE = dataclasses.replace(
            before,
            tag=tag,
            numbered=f'ai-{tag}',
            release=f'ai-{tag}-release',
            closed_release=f'ai-{tag}-closed-release',
        )
    try:
        yield
    finally:
        PROFILE = before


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
    """True when a name is one the workspace may give: lowercase kebab, at most MAX_NAME long and the
    tag of the profile in front."""
    most = MAX_NAME + (len(PROFILE.tag) + 1 if PROFILE.tag else 0)
    return isinstance(name, str) and len(name) <= most and bool(NAME.fullmatch(name))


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
    if data.get('summary') is True:
        state['summary'] = True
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


def store_names(root, session_id, keep):
    """Returns the names (applied or wanted) the store keeps for the other sessions whose state keep(session id, age
    in seconds) accepts."""
    now = time.time()
    names = set()
    for key, state in all_states(root).items():
        if key != session_id and keep(key, now - state.get('time', 0.0)):
            names |= {state.get('applied'), state.get('wanted')} - {None, NUMBERED_WANTED}
    return names


def running_names(root, session_id, active=None):
    """Returns the names held by the other running sessions of the machine: their names in the registry, plus the
    names (applied or wanted) of the store for the sessions in the registry or written in the last GRACE_SECONDS
    (with no registry: CLAIM_TTL_SECONDS). active: the registry already read, else it is read here."""
    active = active_sessions() if active is None else active
    if active is None:
        return store_names(root, session_id, lambda _key, age: age < CLAIM_TTL_SECONDS)
    names = {name for key, name in active.items() if key != session_id and name}
    return names | store_names(root, session_id, lambda key, age: key in active or age < GRACE_SECONDS)


def numbered_names(root, session_id, active):
    """Returns the names that count for the number of a new <numbered>-NN: for each other running session the
    registry shows with a name, that name, never an older one the store keeps for it; the names of the store only
    while the registry does not show them yet (written in the last GRACE_SECONDS, or of a running session the registry
    shows with no name). With no registry (active None): the names running_names gives."""
    if active is None:
        return running_names(root, session_id, None)
    names = {name for key, name in active.items() if key != session_id and name}
    return names | store_names(root, session_id, lambda key, age: age < GRACE_SECONDS or active.get(key) == '')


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


def numbered_name(taken, previous=(), counted=None):
    """Returns <numbered>-NN of the profile (ai-<tag>-NN in an installed workspace, ai-workspace-NN with no
    tag): NN one more than the highest
    among the names counted (numbered_names; None: the names taken) and the names this session had before (previous:
    one name or several), so a /clear never gives back the same one, 01 with none; then the next number while a name
    taken (running_names) holds it, so it is never the name of another running session. Two digits, three after 99."""
    previous = [previous] if isinstance(previous, str) else [name for name in previous or () if name]
    numbered = PROFILE.numbered_pattern()
    counted = taken if counted is None else counted
    numbers = {int(found.group(1)) for found in map(numbered.fullmatch, [*counted, *previous]) if found}
    number = max(numbers, default=0) + 1
    while f'{PROFILE.numbered}-{number:02d}' in taken:
        number += 1
    return f'{PROFILE.numbered}-{number:02d}'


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


def strip_tag(text, kinds):
    """Returns a text already written as a name of one of the kinds (acmep-rq-login-sso) without the tag of the profile
    in front. Read before words_of joins the words: in 'acmep rq login', as in any other text, the first word is a word
    of the name."""
    first, _, rest = text.partition('-')
    return rest if PROFILE.tag and first == PROFILE.tag and rest.startswith(tuple(f'{k}-' for k in kinds)) else text


def strip_line_tag(text):
    """Returns a suggestion of a **Session:** line, which always begins with rq-, without the tag of any workspace in
    front of it (games-rq-login-sso): a request file is the same in every workspace."""
    first, _, rest = text.partition('-')
    tag = first == PROFILE.tag or not tags().shape_problem(first)
    return rest if tag and rest.startswith('rq-') else text


def strip_kind(words, kind=None):
    """Returns the words without a leading rq- or fix- (a suggestion written with its prefix), nor the prefix of the
    kind given (plan-, new-rq-: a text already written as the name)."""
    for prefix in ('rq-', 'fix-', *([f'{kind}-'] if kind in WRITING_KINDS else [])):
        if words.startswith(prefix):
            return words[len(prefix) :]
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
        words = strip_kind(words_of(strip_line_tag(item.replace('`', '').strip().lower())))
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
    words (STOP_WORDS) and the filler words of a prompt (FILLER_WORDS) left out; [] when nothing is left. An apostrophe
    joins its word (let's is lets), so no lone letter is left."""
    left_out = STOP_WORDS | FILLER_WORDS
    text = str(text).replace("'", '')
    return first_words([word for word in words_of(text, MAX_READ).split('-') if word and word not in left_out])


def end_name(stage, kind, words):
    """Returns the name of the end of a life: [<tag>-]<kind>-<stage>-<words> (done or closed), or
    <closed_release>-<words> of the profile for a release (ai-<tag>-closed-release-<project> in an installed workspace,
    ai-workspace-closed-release-<project> with no tag)."""
    if kind == 'release':
        return f'{PROFILE.closed_release}-{words}'
    return PROFILE.life_name(kind, words, stage)


def ended(state):
    """True when the life of a state ended: its closed name applied or wanted, with the tag of then, whatever the
    workspace's tag is now."""
    kind, words = state.get('kind'), state.get('words')
    end = f'closed-release-{words}' if kind == 'release' else f'{kind}-closed-{words}'
    names = (state.get('applied') or '', state.get('wanted') or '')
    return any(name == end or name.endswith(f'-{end}') for name in names)


def record(root, session_id, name, life, suffix=False):
    """Records the wanted name of a session, with its life (kind, words with the suffix the name took, request), over
    the applied name and the life the session already has. The request the session had stays only in the held case
    (a kind and no words: the hook held every suggestion of that request, so the name given now is its name) or for a
    life with no words; a life with words carries its own request (done and closed) or none (text). The mark of a
    summary taken stays, so a life takes one summary only. Returns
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
        kept += ('summary',)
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


def request_key(name):
    """Returns a request's name without .md, so a.md and a name the same request."""
    return name[: -len('.md')] if isinstance(name, str) and name.endswith('.md') else name


def indexed_request(root, name):
    """Returns (absolute path, entry) of the request a bare name names (with or without .md) in the index of the
    profile's data root (custom/ in an installed workspace): scripts/index.py show request:<name> --json, run as
    python3 -I -B with a deadline, its entry in a status of INDEX_STATUSES and its file a regular file inside
    <data root>/requests/. None when there is none: no index of the
    requests, a name the index cannot take, an unknown name, a failed or late run, an answer that is not an entry."""
    custom = os.path.join(root, PROFILE.index_root)
    if not INDEX_NAME.fullmatch(name or '') or not os.path.isfile(os.path.join(custom, 'requests', 'index.json')):
        return None
    command = [sys.executable or 'python3', '-I', '-B', INDEX_SCRIPT, '--root', custom, 'show', f'request:{name}']
    try:
        done = subprocess.run(
            [*command, '--json'],
            capture_output=True,
            text=True,
            timeout=INDEX_TIMEOUT_SECONDS,
            stdin=subprocess.DEVNULL,
            check=False,
        )
        entry = json.loads(done.stdout).get('item') if done.returncode == 0 else None
    except (OSError, subprocess.SubprocessError, ValueError, AttributeError):
        return None
    if not isinstance(entry, dict) or entry.get('status') not in INDEX_STATUSES:
        return None
    if not isinstance(entry.get('path'), str):
        return None
    path = os.path.realpath(os.path.join(os.path.dirname(custom), *entry['path'].split('/')))
    inside = path.startswith(os.path.realpath(os.path.join(custom, 'requests')) + os.sep)
    return (path, entry) if inside and os.path.isfile(path) else None


def request_path(root, argument):
    """Returns the file of a request named by --request: a path from the root (inside it), or a bare name found
    through the index of the profile's data root (indexed_request), else in the merged_places of the profile, in order
    (none in an installed workspace: the index alone; the maintenance's folders until its maintainers/ is indexed);
    None when there is none."""
    base = os.path.realpath(root)
    if '/' in argument:
        path = os.path.realpath(os.path.join(root, argument))
        return path if path.startswith(base + os.sep) and os.path.isfile(path) else None
    found = indexed_request(root, argument)
    if found:
        return found[0]
    places = []
    for place in PROFILE.merged_places:
        places += sorted(glob.glob(os.path.join(glob.escape(root), place, glob.escape(argument))))
    return next((place for place in places if os.path.isfile(place)), None)


def request_life(root, argument):
    """Returns (kind, words) of a request: the ones its /request used (the newest file of the store that names it),
    else the first suggestion of its **Session:** line, else its file name; (None, None) when no words are found."""
    name = os.path.basename(argument.rstrip('/'))
    key = request_key(name)
    states = all_states(root).values()
    used = [state for state in states if request_key(state.get('request')) == key and state.get('words')]
    if used:
        newest = max(used, key=lambda state: state.get('time', 0.0))
        return newest['kind'], newest['words']
    path = request_path(root, argument)
    suggestions = request_suggestions(name, read_text(path) if path else '')
    return ('rq', suggestions[0]) if suggestions else (None, None)


def request_sessions(root):
    """Returns {request name: (session name, running)} of the store: per request a session of the store ran, the
    session in the registry first, else the one written last; its name the registry's for a running one, else the
    store's (applied, else wanted); running None when the registry cannot be read."""
    active = active_sessions()
    best = {}
    for session_id, state in all_states(root).items():
        key = request_key(state.get('request'))
        running = None if active is None else session_id in active
        name = (active or {}).get(session_id) or state.get('applied') or state.get('wanted')
        if not key or not valid_name(name):
            continue
        rank = (running is True, state.get('time', 0.0), session_id)
        if key not in best or rank > best[key][0]:
            best[key] = (rank, name, running)
    return {key: (name, running) for key, (_rank, name, running) in best.items()}


def works_sessions(root, works):
    """Returns the open works given (index.py status --works), each with the session of its request and whether it
    runs (request_sessions), never changing anything else of a work."""
    found = request_sessions(root)
    out = []
    for work in works:
        request = work.get('request') if isinstance(work, dict) else None
        key = request_key(os.path.basename(request)) if isinstance(request, str) else None
        if key in found:
            name, running = found[key]
            work = {**work, 'session': name, **({} if running is None else {'running': running})}
        out.append(work)
    return out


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
            'Exit codes: 0 recorded, 1 could not (no session id, no request in this session, a summary already '
            'taken, the store not writable), 2 usage (a summary out of two to four words or over 30 characters), 3 '
            'held by another running session (nothing recorded).\n'
            'Examples:\n'
            '  python3 -I -B scripts/session-rename.py done\n'
            '  python3 -I -B scripts/session-rename.py closed --request custom/requests/dev/add-login.md\n'
            '  python3 -I -B scripts/session-rename.py done --suffix\n'
            "  python3 -I -B scripts/session-rename.py text 'Ajuste do Login SSO'\n"
            "  python3 -I -B scripts/session-rename.py summary 'atualizar indice reqs'\n"
            '  python3 -I -B scripts/session-rename.py text --kind plan login-sso'
        ),
    )
    commands = parser.add_subparsers(dest='command', required=True)
    done = commands.add_parser('done', help='<kind>-done-<words> of the request this session runs')
    done.add_argument('--suffix', action='store_true', help='take -02, -03... when the name is held')
    closed = commands.add_parser('closed', help='<kind>-closed-<words>, of this session or of --request')
    closed.add_argument('--request', help='the request merged: a path from the root, or a bare file name')
    closed.add_argument('--suffix', action='store_true', help='take -02, -03... when the name is held')
    text = commands.add_parser('text', help='<kind>-<text normalized>, with -02, -03... when held')
    text.add_argument('--kind', choices=TEXT_KINDS, default='rq', help='the prefix (default: rq)')
    text.add_argument('text', nargs='+', help='the words of the name')
    summary = commands.add_parser('summary', help='<kind>-<words>: the functional summary of a name from free text')
    summary.add_argument('words', nargs='+', help='two to four words, at most 30 characters')
    works = commands.add_parser('works', help='the open works of index status, each with the session of its request')
    works.add_argument('works', help='a JSON list of {"work", "request", "clones"}')
    return parser.parse_args(argv)


def summary_of(words, root, session_id):
    """Returns (name, life, suffix) of summary: the words given (normalized, the prefix of the life's own kind left out
    when written as one, rq-login-sso, never the word fix of 'fix login') in place
    of the words of the rq or fix life the session runs, its kind and request kept and the mark of the summary taken,
    with a suffix when held; (None, message, 2) for words out of SUMMARY_WORDS or over MAX_SUMMARY characters, (None,
    message, 1) for a session with no rq or fix life or one whose life already took its summary."""
    state = read_state(root, session_id) or {}
    kind = state.get('kind')
    text = ' '.join(words).strip().lower()
    if kind in SUMMARY_KINDS:
        text = strip_tag(text, (kind,)).removeprefix(f'{kind}-')
    words = words_of(text, MAX_READ)
    count = len(words.split('-')) if words else 0
    least, most = SUMMARY_WORDS
    if not least <= count <= most or len(words) > MAX_SUMMARY:
        return (
            None,
            f'session-rename: a summary is {least} to {most} words of at most {MAX_SUMMARY} characters: '
            f'{words or "(none)"}',
            2,
        )
    if kind not in SUMMARY_KINDS:
        return None, 'session-rename: this session runs no request or fix: no summary to give', 1
    if state.get('summary'):
        kept = state.get('wanted') or state.get('applied') or kind
        return None, f'session-rename: this life already took its summary ({kept}): /rename-workspace renames it', 1
    life = {'kind': kind, 'words': words, 'request': state.get('request'), 'summary': True}
    return PROFILE.life_name(kind, words), life, True


def wanted_of(args, root, session_id):
    """Returns (name, life, suffix) the command asks for, or (None, message, 1) when it has no name to give."""
    if args.command == 'summary':
        return summary_of(args.words, root, session_id)
    if args.command == 'text':
        kinds = (args.kind,) if args.kind in WRITING_KINDS else SUMMARY_KINDS
        words = words_of(strip_tag(' '.join(args.text).strip().lower(), kinds))
        if args.kind in WRITING_KINDS:
            state = read_state(root, session_id) or {}
            # A life that ended (its closed name applied or wanted) runs no more: only a running one keeps its name.
            if state.get('kind') not in (None, *WRITING_KINDS) and state.get('words') and not ended(state):
                kept = state.get('applied') or state.get('wanted') or state['kind']
                return None, f'session-rename: this session runs a {state["kind"]} life ({kept}): it keeps its name', 1
            # The slug of a file saved: a date in front (yyyy-mm-dd-) is no word of the name.
            words = DATE_PREFIX.sub('', words + '-')[:-1]
        words = strip_kind(words, args.kind)
        if not words:
            return None, 'session-rename: the text holds no letter or digit', 2
        return PROFILE.life_name(args.kind, words), {'kind': args.kind, 'words': words}, True
    if args.command == 'closed' and args.request:
        kind, words = request_life(root, args.request)
        request = os.path.basename(args.request.rstrip('/'))
    else:
        state = read_state(root, session_id) or {}
        kind, words, request = state.get('kind'), state.get('words'), state.get('request')
    if not kind or not words:
        return None, 'session-rename: this session runs no request: nothing to rename', 1
    if args.command == 'done' and kind in WRITING_KINDS:
        return None, f'session-rename: a {kind} session has no done name (it ends with closed): nothing to rename', 1
    return end_name(args.command, kind, words), {'kind': kind, 'words': words, 'request': request}, args.suffix


def main(argv=None, root=None):
    """Entry point: records the wanted name and prints it; returns the exit code. root: the workspace, ROOT unless a
    test gives another one (never from the command line)."""
    args = parse(sys.argv[1:] if argv is None else argv)
    root = os.path.abspath(ROOT if root is None else root)
    with tagged(root):
        return run(args, root)


def run(args, root):
    """Runs the parsed command on the workspace at root, with the profile that holds its tag; returns the exit code."""
    if args.command == 'works':
        try:
            works = json.loads(args.works)
        except ValueError as error:
            print(f'session-rename: works needs a JSON list: {error}', file=sys.stderr)
            return 2
        if not isinstance(works, list):
            print('session-rename: works needs a JSON list', file=sys.stderr)
            return 2
        print(json.dumps(works_sessions(root, works)))
        return 0
    session_id = os.environ.get('CLAUDE_CODE_SESSION_ID', '')
    if not valid_id(session_id):
        print(
            'session-rename: no session id (CLAUDE_CODE_SESSION_ID): run it from a Claude Code session', file=sys.stderr
        )
        return 1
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
