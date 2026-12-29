"""UserPromptSubmit and SessionStart hook: names the session after the life of the request it runs, records the human's
/merge, /promote and /bugfix (the orders the gate, the promotion and the fix need), and warns when a message names a
project that is not a workspace project, is out of date, or has a way down pending (a fix merged on main or qa not yet
in the branch below it).

The model cannot run /rename, so the title comes from here, with the same effect (hookSpecificOutput.sessionTitle,
which Claude Code applies for UserPromptSubmit and for SessionStart startup, resume and fork, never clear or compact).
Each rename also tells the model the name, in one context line. The names (scripts/session-rename.py keeps the store,
one state per session id under the git-ignored .history/session-names/, and the running sessions: Claude Code's
registry, every running session of the machine, plus that store; a name the workspace gives is never the name of
another running session). These are the names, commands and folders of an installed workspace, the defaults of the
Profile of session-rename.py; the maintenance of the product's repository runs title_for alone (the names, never the
orders nor the warning) with a profile of its own (caw-NN, /caw-request, caw-rq-<words>...), through its
scripts/caw-session-name.py. The names below are those of a workspace with no tag; with the tag of .claude/workspace-tag
(scripts/workspace-tag.py) they are ai-<tag>-NN, <tag>-rq-<words>, <tag>-fix-<words>, ai-<tag>-release-<project>, and
the number NN counts only the sessions of that tag:
- SessionStart startup or fork: ai-workspace-NN at once, NN one more than the highest among the numbered sessions
  open, by the name the registry shows for each (a name of the store only while the registry does not show it yet),
  01 with none, and never the name of another running session (two digits, three after 99). clear: the next
  ai-workspace-NN is recorded as wanted for the session id it receives, with the name the session had (its title,
  else the name the registry shows for it, else the state's), and the first prompt of that id applies it, a number
  higher than that name's: Claude Code rewrites the registry file of the process to the new id, so the name before is
  held by no one any more. resume: a wanted name is applied, a name another running session holds (a fork) is
  numbered, any other name is kept. compact: nothing changes.
- A prompt of a session id with no state at all (a new id after /clear, a session older than this hook) is numbered,
  higher than the name it has.
- A title changed outside the hook (/rename, Claude Code) becomes the name the store keeps for the session, at any
  firing with no wanted name waiting; the title is left as it is.
- /request <file>, typed or in the expanded form (as /merge below): rq-<words>, with the first of the two suggestions
  of the request's "**Session:** rq-<a>-<b> | rq-<c>-<d>" line that no running session holds (the one the session
  already has first), else the second; a file without that line gives its words from its file name (the first two
  words, then the first three, the date left out). Every suggestion held: no rename, the request recorded for the
  session with no words, and the context asks the model to tell the person and ask for a new name (session-rename.py
  text, which keeps that request).
  The request file is the one /request reads: .work/request.md with no argument, the file the index of custom/ gives
  for a bare name, with or without .md (scripts/index.py show, through session-rename.py indexed_request: a request in
  to-do, doing, dev, qa or main; no index, an unknown name or a failed run of the script: no request), else a path
  relative to the root.
  /request <text>, a loose request typed with no request file (two words or more, the first neither an option such as
  --drop nor a request it reads, else the request names it, nor a file it names, a / or .md, which /request reports
  missing): rq-<words> from the text as /bugfix names a fix from a
  description (session-rename.py description_suggestions: the short common words and the filler words of a prompt left
  out), the same choice among the suggestions, the life recorded with no request; a text that gives no words names
  nothing. A name taken from free text (this one, and fix-<words> from a /bugfix description) is provisional: its
  context line asks the model to write a functional summary of the work, two to four words, and run
  session-rename.py summary, which replaces the words and keeps the life (every suggestion held: the same request,
  with no rename). A request file, a release and a numbered name give no such line: those names are already chosen.
- A release or a fix of qa or main: ai-workspace-release-<project>, and fix-<words> as a request (from the request file
  its description names, a word ending in .md, else from the description), given by the commands registered in
  LIFE_COMMANDS (release_life, fix_life): /promote <qa|main> [<project>...] names a release after the first project
  typed, else the environment (ai-workspace-release-qa); /bugfix <qa|main> [<description>] names a fix, fix-<words>,
  from the words after the environment (a request file among them first). /merge takes no parameter and names
  nothing, nor does /bugfix --merge [<work>] (the order to end the fix the session works): both keep the name the
  session has. A suffix a name takes (-02, -03...) stays
  in the session's words, so every next name keeps it.
- Otherwise, the name the rename recorded (scripts/session-rename.py: rq-done-, rq-closed-, fix-done-, fix-closed-,
  ai-workspace-closed-release-, /rename-workspace; plan- and new-rq- at the first save of /draft-prompt and
  /new-request, plan-closed- and new-rq-closed- at the /merge of their clone: the typed /draft-prompt and /new-request
  name nothing) is applied at the next firing; a /rename title is never touched until then.
The warning: a message (and, on /request, its request file) that names a repo of projects/ or a POC of custom/pocs/, by
its folder name, by a path (projects/<path>, which names its nearest repo only; custom/pocs/<poc>;
.work/clones/<work>/<clone>), by the "**Project:**" line or by the focus of the request's entry in the index, gets the
state of each (scripts/aiwp-project-state.sh) added to the context when it has no marker or is out of date, with the
order to warn the person and ask for authorization to run /normalize-projects, and when a way down is pending (the
porcelain field down: main not in qa, or qa not in developer), with the order to tell the person. It never blocks:
the request goes on either way. A message that runs /normalize-projects gets no warning.
The merge order: a message that runs /merge, typed as is or in the expanded form Claude Code may pass
(<command-name>/merge</command-name> first), appends the line "order<TAB><UTC time>" to the git-ignored
.history/merge-orders/<session id>, followed by one "cover<TAB><work>/<clone><TAB><HEAD sha>" line per clone the session
has ready at that moment (scripts/session-clones.py: owned by the session, branch.<branch>.session of its record or
aiwp.session of an older core's, and a commit ahead of origin/<its base>, read with no fetch), all in one write under
the lock of that file. The listing runs only for a plain /merge, with a deadline; one that fails or finds nothing leaves
the order line alone. /merge takes no parameter: one typed with any argument is recorded as
"order<TAB><UTC time><TAB>text<TAB>-", with no cover line, which the gate refuses. Phase 2 of the gate
(scripts/aiwp-gate.sh gate --merge) runs inside Claude Code only after a plain order newer than the session's last
merge, younger than its time limit and not ended, for a clone among its cover lines (an order with none: the clones of
the first work it merges); it appends its own "merged" line there. Only the person's prompt reaches this hook, so the
model cannot give the order; text that only mentions /merge, or /mergex, is no order.
The promotion order: a message that runs /promote appends "order<TAB><UTC time><TAB><environment>" to
.history/merge-orders/promote/<session id> the same way, the environment its first argument (qa or main; anything
else, or none, is recorded as "text"). scripts/aiwp-cmds.sh promote runs inside Claude Code only after such an order
for its environment, younger than its time limit and not spent by a promotion that ended (its "promoted" line).
The fix order: a message that runs /bugfix appends "order<TAB><UTC time><TAB><environment>" to
.history/merge-orders/bugfix/<session id> the same way; /bugfix --merge, the order to end the fix (no other word, or
one work name, <yyyy-mm-dd>-<slug>), appends "order<TAB><UTC time><TAB>merge", followed by "<TAB><work>" when it
names one (with anything else after --merge: "text"). A /bugfix qa or /bugfix main only opens and works the fix:
scripts/aiwp-cmds.sh bugfix (the publication and the way down, and the list of the works to close at its end), the
way-down merges of the gate and the way-down clones run inside Claude Code only after a /bugfix --merge (of that work,
when it names one), not spent by a fix that ended (its "fixed" line). The files never mix: a /merge is no order to
promote or to fix, a /promote no order to merge or to fix, and a /bugfix no order to merge or to promote.
Any failure stays silent and the time is bounded (a capped walk, a state script with a deadline): the prompt always
goes on.
Usage: python3 -I session-title.py <workspace-root>   (hook JSON on stdin)
"""

import collections
import fcntl
import functools
import importlib.util
import json
import os
import re
import subprocess
import sys
import time

PROJECT_LINE = re.compile(r'^\s*\*\*Project:\*\*\s*`?([^`\s]+)`?\s*$', re.M)
PROJECT_PATH = re.compile(r'(?<![\w./-])projects/((?:[a-z0-9]+(?:-[a-z0-9]+)*/)*[a-z0-9]+(?:-[a-z0-9]+)*)')
MAX_READ = 200_000
NORMALIZE_COMMAND = re.compile(r'^\s*/normalize-projects\b')
POC_PATH = re.compile(r'(?<![\w./-])custom/pocs/([a-z0-9]+(?:-[a-z0-9]+)*)')
# A clone's folder is its repo path relative to projects/ with each '/' written as '--' (scripts/aiwp-cmds.sh open).
CLONE_PATH = re.compile(r'(?<![\w./-])\.work/clones/[^/\s]+/([a-z0-9]+(?:--?[a-z0-9]+)*)')
# The walk of projects/ for the warning, breadth first so the shallow repos come first: how deep a repo may sit (a repo
# inside another one included), how many folders it reads at most, and the folder names it never enters (dependencies
# and build outputs, never a project's own repo).
WALK_DEPTH = 6
WALK_BUDGET = 2000
WALK_SKIP = frozenset({'node_modules', 'vendor', 'target', 'dist', 'build', '__pycache__'})
MAX_NAMED = 5
# A folder name counts as named by itself only when it is distinctive: with a hyphen or a digit, or this long. A short
# plain name (api, web, docs) is named only by a path or the **Project:** line, never by an ordinary word.
MIN_PLAIN_NAME = 7
STATE_TIMEOUT_SECONDS = 4
# A slash command the person runs (/merge, /request): typed as is, or the expanded form Claude Code may pass (it starts
# with a <command-...> tag, the command is its first <command-name>, the arguments its <command-args>).
TYPED_COMMAND = re.compile(r'^\s*/([a-z][a-z0-9-]*)(?:\s|$)')
COMMAND_NAME = re.compile(r'<command-name>\s*(\S*?)\s*</command-name>')
COMMAND_ARGS = re.compile(r'<command-args>(.*?)</command-args>', re.S)
# A session id names the file of its orders: a plain name only (the same pattern as scripts/aiwp-gate.sh).
SESSION_ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]{0,127}')
# Where the orders are recorded, relative to the root: /merge's (scripts/aiwp-gate.sh reads them), /promote's and
# /bugfix's (scripts/lib/flow-order.sh reads them), each in a folder of its own so none is ever read as another.
MERGE_ORDERS = os.path.join('.history', 'merge-orders')
PROMOTE_ORDERS = os.path.join(MERGE_ORDERS, 'promote')
BUGFIX_ORDERS = os.path.join(MERGE_ORDERS, 'bugfix')
PROMOTE_TARGETS = ('qa', 'main')
# The order to end a fix (/bugfix --merge [<work>], scripts/lib/flow-order.sh): the flag, the target it records, and
# the shape of the work it may name (the work names of scripts/aiwp-cmds.sh open).
MERGE_FLAG = '--merge'
MERGE_TARGET = 'merge'
WORK_NAME = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}-[a-z0-9]+(?:-[a-z0-9]+)*')
# The commands whose order names an environment: {command: the folder of its orders}.
TARGET_ORDERS = {'promote': PROMOTE_ORDERS, 'bugfix': BUGFIX_ORDERS}
# The cover lines of a /merge: the configuration section of the record an older core left in an installed
# workspace's clones (aiwp.session, aiwp.base; the record of today is branch.<branch>.*), the deadline of their
# listing (scripts/session-clones.py) and the shape of one of its lines: two names of no '/', neither starting with a
# dot, then a sha.
CLONE_NAMESPACE = 'aiwp'
LIST_TIMEOUT_SECONDS = 3
COVER_LINE = re.compile(r'[^\t\n/.][^\t\n/]*/[^\t\n/.][^\t\n/]*\t(?:[0-9a-f]{40}|[0-9a-f]{64})')


def request_file(root, argument, places):
    """Returns (file, focus) of what /request reads: .work/request.md, for a bare name the file the index of the
    profile's data root gives with the focus of its entry (session-rename.py indexed_request), else the first of the
    places (the request_places of the profile; none in an installed workspace) where it exists (none: the first), or a
    path relative to the root; the focus is '' when there is none, and the file None for a bare name found nowhere."""
    if not argument:
        return os.path.join(root, '.work', 'request.md'), ''
    if '/' not in argument:
        found = names().indexed_request(root, argument)
        if found:
            focus = found[1].get('focus')
            return found[0], focus if isinstance(focus, str) else ''
        candidates = [os.path.join(root, place, argument) for place in places]
        found = next((candidate for candidate in candidates if os.path.lexists(candidate)), None)
        return found or (candidates[0] if candidates else None), ''
    return os.path.join(root, argument), ''


@functools.lru_cache(maxsize=1)
def names():
    """Returns scripts/session-rename.py loaded as a module: the store of the session names, shared with the rename
    the skills run. Loaded when first needed, so a failure there never touches the merge order or the warning."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'session-rename.py')
    spec = importlib.util.spec_from_file_location('aiwp_session_rename', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_request(root, argument, places):
    """Returns (path, text, focus) of the request file /request reads for an argument (places: request_file), or None
    when there is none, it is outside the root or is no file."""
    file, focus = request_file(root, argument, places)
    path = os.path.realpath(file) if file else ''
    if not path.startswith(os.path.realpath(root) + os.sep) or not os.path.isfile(path):
        return None
    with open(path, encoding='utf-8', errors='replace') as handle:
        return path, handle.read(MAX_READ), focus


def request_argument(prompt, command='request'):
    """Returns the file argument of a prompt that runs /<command>, the request command of the profile (typed or
    expanded, slash_command): '' with no argument (.work/request.md); None for another prompt or more than one
    argument."""
    args = slash_command(prompt, command)
    words = args.split() if args is not None else []
    if args is None or len(words) > 1:
        return None
    return words[0] if words else ''


def request_life(prompt, root, store):
    """For /request <file>: returns ('rq', [the words of each suggestion], the request's file name); for /request
    <text>, a loose request of two words or more whose first word is neither an option (-...) nor a request it reads
    nor a file it names (a / or .md: /request reports it missing): ('rq', [the words of the text, as /bugfix takes a
    description], None); None for another prompt, a request file that cannot be read, an option, or a text that gives
    no words."""
    profile = store.PROFILE
    args = slash_command(prompt, profile.command('request'))
    words = args.split() if args is not None else []
    if args is None or (len(words) > 1 and words[0].startswith('-')):
        return None
    found = read_request(root, words[0] if words else '', profile.request_places)
    if found:
        return 'rq', store.request_suggestions(found[0], found[1]), os.path.basename(found[0])
    names_file = bool(words) and ('/' in words[0] or words[0].endswith('.md'))
    suggestions = store.description_suggestions(args) if len(words) > 1 and not names_file else []
    return ('rq', suggestions, None) if suggestions else None


def release_life(store, project):
    """The life of a release session of a project of projects/ (its last folder gives the words): ('release',
    [<words>], None); None when the project gives no words."""
    words = store.words_of(project.rstrip('/').split('/')[-1]) if project else ''
    return ('release', [words], None) if words else None


def fix_life(root, store, project, description):
    """The life of a fix session (/bugfix), as a request: ('fix', [the words of each suggestion], the request's file
    name or None), from the request file the description names (a word ending in .md, read as /request reads it), else
    from the description, else the project; None when none gives words."""
    words = description.split()
    for word in words:
        found = read_request(root, word, store.PROFILE.request_places) if word.endswith('.md') else None
        if found:
            return 'fix', store.request_suggestions(found[0], found[1]), os.path.basename(found[0])
    fallback = store.words_of(project.rstrip('/').split('/')[-1]) if project else ''
    suggestions = store.description_suggestions(' '.join(words)) or ([fallback] if fallback else [])
    return ('fix', suggestions, None) if suggestions else None


def promote_life(args, _root, store):
    """The life of /promote <qa|main> [<project>...]: a release session, named after the first project typed, else
    after the environment (ai-workspace-release-qa; the maintenance's /caw-promote takes no project:
    caw-release-qa); None for /promote with no environment."""
    words = args.split()
    return release_life(store, words[1] if len(words) > 1 else words[0]) if words else None


def bugfix_life(args, root, store):
    """The life of /bugfix <qa|main> [<description>]: a fix session (fix_life) named from the words after the
    environment; None for /bugfix with nothing that gives words, and for /bugfix --merge [<work>], the order to end
    the fix the session works, which names nothing."""
    words = args.split()
    if words and words[0] == MERGE_FLAG:
        return None
    if words and words[0] in PROMOTE_TARGETS:
        words = words[1:]
    return fix_life(root, store, '', ' '.join(words))


# The slash commands that name a session after a release or a fix: {role: function(arguments, root, store) -> a
# life of release_life or fix_life, or None}; the profile gives the command of each role (/promote, /bugfix in an
# installed workspace). /merge is never one: it takes no parameter and keeps the name the session has.
LIFE_COMMANDS = {'promote': promote_life, 'bugfix': bugfix_life}


def command_life(prompt, root, store):
    """The life a registered command (LIFE_COMMANDS) gives the prompt that runs it, or None."""
    for role, life in LIFE_COMMANDS.items():
        args = slash_command(prompt, store.PROFILE.command(role))
        if args is not None:
            return life(args, root, store)
    return None


def name_of(kind, words, profile):
    """Returns the start name of a life: [<tag>-]rq-<words>, [<tag>-]fix-<words> or <release>-<words> of the profile
    (ai-<tag>-release-<project> in an installed workspace, ai-workspace-release-<project> with no tag)."""
    return f'{profile.release}-{words}' if kind == 'release' else profile.life_name(kind, words)


def renamed(event, name):
    """Returns the hook output that renames the session and tells the model its name."""
    return {
        'hookSpecificOutput': {
            'hookEventName': event,
            'sessionTitle': name,
            'additionalContext': f'session-title: this session is now named {name} (set by the hook, like /rename).',
        }
    }


# The rename trigger a context line asks for once the model recorded a name.
TRIGGER_TEXT = (
    'at its exit 0, launch the rename trigger, a background subagent (model haiku, effort low, the prompt '
    '`Rename trigger, just say Ok`): the hook applies the name when it ends, in a few seconds.'
)


def summary_text(rename):
    """Returns the order to write the functional summary of a name taken from free text (session-rename.py summary);
    rename: the command of the profile that records it."""
    return (
        'Before any other step of the skill, in this first reply, write a functional summary of the work: two to four '
        'words, an action and its object (atualizar-indice-reqs, corrigir-login-safari), at most 30 characters, in '
        "the person's language, lowercase ASCII with no accents and no stop or filler words (common abbreviations "
        f"such as reqs, idx, ui are allowed); run `{rename} summary '<the words>'` (it keeps the kind and the request "
        'of the session, and takes -02, -03... when another session holds the name); ' + TRIGGER_TEXT
    )


def provisional(event, name, rename):
    """Returns the hook output that renames the session with a name taken from free text and asks the model for its
    functional summary (summary_text)."""
    output = renamed(event, name)
    output['hookSpecificOutput']['additionalContext'] = (
        f'session-title: this session is now named {name} (set by the hook, like /rename), a provisional name taken '
        'from the first words of the text. ' + summary_text(rename)
    )
    return output


def held_note(kind, names_held, current, profile, free=False):
    """Returns the hook output for a request (kind rq or fix) whose suggestions every one is held by another running
    session; profile: its command records a new name, and its tag begins it; free: the names were taken from free text,
    so the model writes the functional summary (summary_text) instead of asking the person."""
    rename = profile.rename
    kept = f'so this session keeps its name{" " + current if current else ""}.'
    if free:
        ask = summary_text(rename)
        what = 'the provisional session names of this text'
    else:
        ask = (
            'Tell the person that another session has the same name and ask for a new one; with the answer, run '
            f"`{rename} text --kind {kind} '<the answer>'` (it becomes {profile.life_name(kind, '<the answer>')}); "
            + TRIGGER_TEXT
        )
        what = 'the session names of this request'
    return {
        'hookSpecificOutput': {
            'hookEventName': 'UserPromptSubmit',
            'additionalContext': (
                f'session-title: other running sessions already hold {" and ".join(names_held)}, {what}, {kept} {ask}'
            ),
        }
    }


class Naming:
    """One firing of the hook for the name of a session: what it read under the lock of the store, and what it
    writes."""

    def __init__(self, store, root, data):
        """Reads the input of the hook; the store is read later, under its lock (run)."""
        self.store, self.root = store, root
        self.event = data.get('hook_event_name') or 'UserPromptSubmit'
        self.source = data.get('source')
        session_id = str(data.get('session_id') or '')
        self.session_id = session_id if store.valid_id(session_id) else ''
        title = data.get('session_title')
        self.current = title if isinstance(title, str) else ''
        prompt = data.get('prompt')
        self.prompt = prompt if isinstance(prompt, str) else ''
        self.state, self.taken, self.counted, self.active = None, set(), set(), None

    def run(self):
        """Returns the hook output for the name of the session, or None to leave it as it is."""
        life = None
        if self.event == 'UserPromptSubmit':
            life = request_life(self.prompt, self.root, self.store) or command_life(self.prompt, self.root, self.store)
        with self.store.locked(self.root):
            self.active = self.store.active_sessions()
            if self.event == 'SessionStart' and self.source == 'startup':
                self.store.forget_ended(self.root, self.active)
            self.state = self.store.read_state(self.root, self.session_id) if self.session_id else None
            self.follow_title()
            self.taken = self.store.running_names(self.root, self.session_id, self.active)
            self.counted = self.store.numbered_names(self.root, self.session_id, self.active)
            if self.event == 'SessionStart':
                return self.at_start()
            return self.at_prompt(life)

    def follow_title(self):
        """A title changed outside the hook (/rename, Claude Code) becomes the name the store keeps for the session, and
        no older name stays (a title the workspace could not give, such as 'My Title': no name kept); the title is
        left as it is, and the life (kind, words, request) stays. Not while a wanted name waits: this firing applies
        it."""
        state = self.state
        if not state or not self.current or self.current == state.get('applied') or state.get('wanted'):
            return
        followed = {key: value for key, value in state.items() if key not in ('applied', 'time')}
        if self.store.valid_name(self.current):
            followed['applied'] = self.current
        self.store.write_state(self.root, self.session_id, followed)
        self.state = followed

    def numbered(self, previous=()):
        """Returns the next numbered name (session-rename.py numbered_name): one more than the highest among the
        numbered sessions open, as the registry shows them, and the names this session had before (previous)."""
        return self.store.numbered_name(self.taken, previous, self.counted)

    def apply(self, name, life):
        """Records the name as applied, with its life (kind, words, request; none for a numbered name), and returns
        the output that renames the session; None at a prompt when the session already has that name."""
        state = self.state or {}
        unchanged = self.current == name or (
            not self.current and state.get('applied') == name and not state.get('wanted')
        )
        if self.session_id:
            self.store.write_state(
                self.root, self.session_id, {'applied': name, **{k: v for k, v in life.items() if v}}
            )
        if unchanged and self.event == 'UserPromptSubmit':
            return None
        return renamed(self.event, name)

    def previous_names(self):
        """Returns the names this session has had, valid or not: its title, the name the registry shows for its id
        (after /clear, the name before, until a hook renames it) and the name its state applied."""
        own = (self.active or {}).get(self.session_id) if self.session_id else None
        return [self.current, own or '', (self.state or {}).get('applied') or '']

    def apply_wanted(self):
        """Applies the wanted name of the state: the next ai-workspace-NN after a /clear (higher than the name the
        session had), else the name the rename recorded (with -02, -03... when another running session took it
        meanwhile)."""
        wanted = self.state['wanted']
        if wanted == self.store.NUMBERED_WANTED:
            return self.apply(self.numbered(self.previous_names()), {})
        life = {key: self.state.get(key) for key in ('kind', 'words', 'request', 'summary')}
        name = self.store.with_suffix(wanted, self.taken)
        return self.apply(name, self.store.suffixed_life(life, wanted, name))

    def at_start(self):
        """SessionStart: startup and fork are named ai-workspace-NN at once (a startup that already has one keeps it);
        clear records the next number as wanted, with the name the session had as applied (so the number is higher),
        applied by the first prompt (a title returned there is ignored);
        resume applies a wanted name, or numbers a session whose name another running session holds (a fork resumed),
        and otherwise keeps the name; compact keeps everything."""
        state = self.state or {}
        if self.source in ('startup', 'fork'):
            own = state.get('applied') or ''
            keep = (
                self.source == 'startup'
                and self.store.PROFILE.numbered_pattern().fullmatch(own)
                and own not in self.taken
                and not state.get('wanted')
            )
            return self.apply(own if keep else self.numbered(), {})
        if self.source == 'clear':
            if self.session_id:
                before = next(filter(self.store.valid_name, self.previous_names()), None)
                kept = {'applied': before} if before else {}
                self.store.write_state(self.root, self.session_id, {**kept, 'wanted': self.store.NUMBERED_WANTED})
            return None
        if self.source == 'resume':
            if state.get('wanted'):
                return self.apply_wanted()
            if self.current and self.current in self.taken:
                return self.apply(self.numbered(), {})
            if self.state is None and self.session_id:
                kept = {'applied': self.current} if self.store.valid_name(self.current) else {}
                self.store.write_state(self.root, self.session_id, kept)
        return None

    def at_prompt(self, life):
        """UserPromptSubmit: /request and the commands of LIFE_COMMANDS name the session after their life (the first
        suggestion no other running session holds, the one the session already has first; every one held: no
        rename, the request recorded with no words, and the model asks the person for a new name); a name taken from
        free text (an rq or fix life with no request file) is provisional, and its context line asks the model for
        the functional summary (provisional), held or not; else the wanted name of the state; else a session id with
        no state at all (a new id after /clear, a session older than this hook) is numbered, higher than the name it
        has."""
        if life:
            kind, suggestions, request = life
            free = kind in self.store.SUMMARY_KINDS and not request
            if not suggestions:
                return None
            if kind == 'release':
                given = name_of(kind, suggestions[0], self.store.PROFILE)
                name = self.store.with_suffix(given, self.taken)
                life = self.store.suffixed_life({'kind': kind, 'words': suggestions[0]}, given, name)
                return self.apply(name, life)
            options = [(name_of(kind, words, self.store.PROFILE), words) for words in suggestions]
            mine = (self.current, (self.state or {}).get('applied'))
            open_names = [option for option in options if option[0] not in self.taken]
            open_names = [option for option in open_names if option[0] in mine] + open_names
            if not open_names:
                self.hold(kind, request)
                return held_note(kind, [name for name, _ in options], self.current, self.store.PROFILE, free)
            name, words = open_names[0]
            output = self.apply(name, {'kind': kind, 'words': words, 'request': request})
            return provisional(self.event, name, self.store.PROFILE.rename) if free else output
        if not self.session_id:
            return None
        if self.state is None:
            return self.apply(self.numbered(self.previous_names()), {})
        if self.state.get('wanted'):
            return self.apply_wanted()
        return None

    def hold(self, kind, request):
        """Records the request of a life whose every suggestion another running session holds, with no words and no
        name applied: the name the person gives next (session-rename.py text) keeps it, so the done and the closed
        --request of that request find the words the session really used. The name the session has stays."""
        if not self.session_id:
            return
        state = {'applied': (self.state or {}).get('applied'), 'kind': kind, 'request': request}
        self.store.write_state(self.root, self.session_id, {key: value for key, value in state.items() if value})


def title_for(data, root):
    """Returns the hook output for the name of the session (UserPromptSubmit or SessionStart), or None to leave the
    title as it is."""
    if (data.get('hook_event_name') or 'UserPromptSubmit') not in ('UserPromptSubmit', 'SessionStart'):
        return None
    store = names()
    with store.tagged(root):
        return Naming(store, root, data).run()


def slash_command(prompt, name):
    """Returns the arguments of a prompt that runs the slash command /<name>, as the person typed them ('' with none),
    or None when it runs no such command. Typed: the prompt starts with /<name> followed by its end or a space.
    Expanded: the prompt starts with a <command-...> tag and its first <command-name> is /<name>; the arguments are
    its <command-args>."""
    if not isinstance(prompt, str):
        return None
    typed = TYPED_COMMAND.match(prompt)
    if typed:
        return prompt[typed.end(1) :] if typed.group(1) == name else None
    found = COMMAND_NAME.search(prompt[:MAX_READ])
    if not found or not prompt.lstrip().startswith('<command-') or found.group(1) != '/' + name:
        return None
    args = COMMAND_ARGS.search(prompt[:MAX_READ])
    return args.group(1) if args else ''


def runs_merge(prompt):
    """True when a prompt runs /merge, typed or in the expanded form (slash_command)."""
    return slash_command(prompt, 'merge') is not None


def merge_args(prompt):
    """Returns the text the person typed after /merge, as typed or from the <command-args> of the expanded form."""
    return slash_command(prompt, 'merge') or ''


def merge_target(prompt):
    """Returns what the person typed with /merge as (kind, value): ('', '') for /merge alone, the order the gate takes;
    ('text', '-') for /merge with any argument, which the gate refuses: /merge takes no parameter."""
    return ('text', '-') if merge_args(prompt).split() else ('', '')


def cover_lines(root, session_id):
    """Returns the 'cover<TAB><work>/<clone><TAB><HEAD sha>' lines of the clones the session has ready to merge, as
    scripts/session-clones.py lists them with the namespace of an installed workspace; '' when there is none, or the
    listing fails or passes its deadline."""
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'session-clones.py')
    command = [sys.executable or 'python3', '-I', '-B', script, '--root', root, '--session', session_id]
    try:
        done = subprocess.run(
            [*command, '--namespace', CLONE_NAMESPACE],
            capture_output=True,
            text=True,
            timeout=LIST_TIMEOUT_SECONDS,
            stdin=subprocess.DEVNULL,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return ''
    if done.returncode != 0:
        return ''
    return ''.join(f'cover\t{line}\n' for line in done.stdout.splitlines() if COVER_LINE.fullmatch(line))


def append_order(root, folder, session_id, line, more=None):
    """Appends one line to <root>/<folder>/<session id>: one write in append mode, under a lock, never through a
    link. more, when given, is called under that lock and what it returns follows the line in the same write; when it
    fails, the line goes alone."""
    path = os.path.join(root, folder)
    os.makedirs(path, exist_ok=True)
    flags = os.O_WRONLY | os.O_APPEND | os.O_CREAT | getattr(os, 'O_NOFOLLOW', 0)
    descriptor = os.open(os.path.join(path, session_id), flags, 0o600)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX)
        if more is not None:
            try:
                line += more()
            except Exception:  # noqa: BLE001 - a listing failure leaves the order line alone
                pass
        os.write(descriptor, line.encode())
    finally:
        os.close(descriptor)


def record_merge_order(data, root):
    """Appends 'order<TAB><UTC time>' to .history/merge-orders/<session id> when the prompt runs /merge, followed in
    the same write by the cover lines of the session's ready clones (cover_lines; with an argument,
    'order<TAB><UTC time><TAB>text<TAB>-' alone, merge_target), and 'order<TAB><UTC time><TAB><environment>' to
    .history/merge-orders/<promote|bugfix>/<session id> when it runs /promote or /bugfix (order_target; for
    /bugfix --merge <work>, '<TAB><work>' after it, order_work). Returns True when it recorded an order."""
    session_id = str(data.get('session_id') or '')
    if not SESSION_ID.fullmatch(session_id):
        return False
    stamp = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    if runs_merge(data.get('prompt')):
        kind, value = merge_target(data['prompt'])
        target = f'\t{kind}\t{value}' if kind else ''
        more = None if kind else (lambda: cover_lines(root, session_id))
        append_order(root, MERGE_ORDERS, session_id, f'order\t{stamp}{target}\n', more)
        return True
    for command, folder in TARGET_ORDERS.items():
        target = order_target(data.get('prompt'), command)
        if target is not None:
            work = order_work(data.get('prompt'), command) if target == MERGE_TARGET else ''
            named = f'\t{work}' if work else ''
            append_order(root, folder, session_id, f'order\t{stamp}\t{target}{named}\n')
            return True
    return False


def order_target(prompt, command='promote'):
    """The environment of a prompt that runs /<command> (promote, bugfix): qa or main as typed first; for bugfix
    only, 'merge' for --merge alone or followed by one work name (WORK_NAME), the order to end a fix; else 'text'.
    None for any other prompt."""
    args = slash_command(prompt, command)
    if args is None:
        return None
    words = args.split()
    if command == 'bugfix' and words and words[0] == MERGE_FLAG:
        return MERGE_TARGET if order_work(prompt, command) is not None else 'text'
    return words[0] if words and words[0] in PROMOTE_TARGETS else 'text'


def order_work(prompt, command='bugfix'):
    """The work an order to end a fix names (/bugfix --merge <work>): the work, '' for --merge alone, None when
    the prompt is no such order (another command than bugfix among them) or names something else (more than one
    word, or one that is no work name)."""
    if command != 'bugfix':
        return None
    args = slash_command(prompt, command)
    words = args.split() if args is not None else []
    if not words or words[0] != MERGE_FLAG or len(words) > 2:
        return None
    if len(words) == 1:
        return ''
    return words[1] if WORK_NAME.fullmatch(words[1]) else None


def workspace_projects(root):
    """Returns {folder name: [targets]}: each repo of projects/ as 'projects/<path>' and each POC folder as
    'custom/pocs/<name>'. The walk is breadth first, up to WALK_DEPTH and at most WALK_BUDGET folders; it goes on inside
    a repo (a repo inside another one is a repo too) and never enters a hidden folder, a link, a WALK_SKIP folder or a
    folder it cannot read."""
    found = {}
    budget = WALK_BUDGET
    queue = collections.deque([(os.path.join(root, 'projects'), 'projects', 1)])
    while queue and budget > 0:
        folder, rel, depth = queue.popleft()
        try:
            with os.scandir(folder) as entries:
                children = sorted(entries, key=lambda entry: entry.name)
        except OSError:
            continue
        for entry in children:
            if budget <= 0:
                break
            if entry.name.startswith('.') or not entry.is_dir(follow_symlinks=False):
                continue
            budget -= 1
            path = f'{rel}/{entry.name}'
            if os.path.lexists(os.path.join(entry.path, '.git')):
                found.setdefault(entry.name, []).append(path)
            if depth < WALK_DEPTH and entry.name not in WALK_SKIP:
                queue.append((entry.path, path, depth + 1))
    pocs = os.path.join(root, 'custom', 'pocs')
    if os.path.isdir(pocs):
        with os.scandir(pocs) as entries:
            for entry in entries:
                if not entry.name.startswith('.') and entry.is_dir(follow_symlinks=False):
                    found.setdefault(entry.name, []).append(f'custom/pocs/{entry.name}')
    return found


def named_targets(text, projects, focus=()):
    """Returns the targets of the projects a text names, in order, at most MAX_NAMED: by the focus of a request's
    entry in the index or the **Project:** line, by a path (projects/<path>, its nearest repo only; custom/pocs/<poc>;
    .work/clones/<work>/<clone>) or by a distinctive folder name as a word, in the same case."""
    every = [target for targets in projects.values() for target in targets]
    named = []

    def add(targets):
        """Adds targets not named yet."""
        named.extend(target for target in targets if target not in named)

    for project in [*focus, *(found.group(1) for found in PROJECT_LINE.finditer(text))]:
        add(projects.get(project.strip().rstrip('/').split('/')[-1].lower(), []))
    for found in PROJECT_PATH.finditer(text):
        path = f'projects/{found.group(1)}/'
        holders = [target for target in every if path.startswith(target + '/')]
        add(sorted(holders, key=len)[-1:])
    for found in POC_PATH.finditer(text):
        add([target for target in every if target == f'custom/pocs/{found.group(1)}'])
    for found in CLONE_PATH.finditer(text):
        clone = found.group(1)
        if '--' in clone:
            add([target for target in every if target == 'projects/' + clone.replace('--', '/')])
        else:
            add(projects.get(clone, []))
    for name, targets in projects.items():
        distinctive = len(name) >= MIN_PLAIN_NAME or re.search(r'[-0-9]', name)
        if distinctive and re.search(r'(?<![\w./-])' + re.escape(name) + r'(?![\w-])', text):
            add(targets)
    return named[:MAX_NAMED]


def project_states(root, targets):
    """Returns the porcelain rows of scripts/aiwp-project-state.sh for the targets, as lists of fields; [] when it
    fails or passes its deadline."""
    script = os.path.join(root, 'scripts', 'aiwp-project-state.sh')
    if not targets or not os.path.isfile(script):
        return []
    try:
        done = subprocess.run(
            ['bash', script, '--porcelain', '--', *targets],
            capture_output=True,
            text=True,
            timeout=STATE_TIMEOUT_SECONDS,
            cwd=root,
            stdin=subprocess.DEVNULL,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return []
    # Ten fields at least: the script only ever adds fields at the end (hotfix is the eleventh, always - now; down the
    # twelfth).
    return [line.split('\t') for line in done.stdout.splitlines() if line.count('\t') >= 9]


def down_text(rows):
    """Returns the context to add for the projects with a way down pending (the twelfth porcelain field, down, is yes:
    main is not in qa, or qa is not in developer, and the descent tag of its last version is not there: BR-8 of
    bugfix-flow, read by scripts/aiwp-project-state.sh through scripts/git-flow.py way-down), or None."""
    notes = []
    for kind, name, path, *rest in rows:
        if kind != 'project' or rest[8:9] != ['yes']:
            continue
        notes.append(
            f'`{name}` ({path}) has a way down pending: a fix merged on main or qa is not yet in the branch below it '
            '(main in qa, qa in developer), and no descent tag of its version (down/<tag>) says it went down; /bugfix '
            'takes it down (one taken down by hand: bash scripts/aiwp-cmds.sh bugfix regularize).'
        )
    if not notes:
        return None
    return (
        'Way down pending (scripts/aiwp-project-state.sh): '
        + ' '.join(notes)
        + ' If the request is about this project, tell the person this before working on it. Nothing is blocked '
        'here; this note comes back at the next message that names the project.'
    )


def warning_text(rows):
    """Returns the context to add for the rows that need normalizing or have a way down pending, or None."""
    parts = [normalize_text(rows), down_text(rows)]
    return '\n'.join(part for part in parts if part) or None


def normalize_text(rows):
    """Returns the context to add for the rows that need normalizing, or None."""
    notes, commands = [], []
    for kind, name, path, state, marker, version, pending, *_ in rows:
        target = path[len('projects/') :] if kind == 'project' else path
        if state == 'none':
            notes.append(
                f'`{name}` ({path}) has no AI-WORKSPACE-PROJECT marker in its README.md: it is not a Claude CLI Agents '
                'Workspace project yet and needs normalizing.'
            )
        elif state == 'outdated':
            notes.append(
                f'`{name}` ({path}) is on workspace version {marker}; the workspace is on {version}, with the '
                f'migrations {pending.replace(",", ", ")} pending.'
            )
        else:
            continue
        commands.append(f'`/normalize-projects {target}`')
    if not notes:
        return None
    return (
        'Project state (scripts/aiwp-project-state.sh): '
        + ' '.join(notes)
        + ' If the request is about this project, tell the person this before working on it and ask for '
        'authorization to run '
        + ', '.join(commands)
        + '. Yes: run it before the request. No: go on with the request as asked; nothing is blocked, and this '
        'warning comes back at the next message that names the project. If the name only matched an ordinary word, '
        'ignore this note.'
    )


def project_warning(data, root):
    """Returns the warning for the projects a prompt names (and, on /request, its request file), or None."""
    prompt = data.get('prompt') or ''
    if not isinstance(prompt, str) or NORMALIZE_COMMAND.match(prompt):
        return None
    text, focus = prompt[:MAX_READ], []
    argument = request_argument(prompt)
    if argument is not None:
        found = read_request(root, argument, names().PROFILE.request_places)
        if found:
            text += '\n' + found[1]
            focus = [found[2]] if found[2] else []
    targets = named_targets(text, workspace_projects(root), focus)
    return warning_text(project_states(root, targets)) if targets else None


def hook_output(data, root):
    """Returns the hook output: the session title and, at a prompt, the project warning, each one left out when it
    fails. At a prompt, records the person's /merge or /promote first, silently. SessionStart gives the title only."""
    if data.get('hook_event_name') == 'SessionStart':
        try:
            return title_for(data, root)
        except Exception:  # noqa: BLE001 - a naming failure must never stop the session
            return None
    try:
        record_merge_order(data, root)
    except Exception:  # noqa: BLE001 - a record failure must never stop the human's prompt
        pass
    try:
        output = title_for(data, root)
    except Exception:  # noqa: BLE001 - a naming failure must never stop the human's prompt
        output = None
    try:
        warning = project_warning(data, root)
    except Exception:  # noqa: BLE001 - a warning failure must never stop the human's prompt
        warning = None
    if warning:
        output = output or {'hookSpecificOutput': {'hookEventName': 'UserPromptSubmit'}}
        spec = output['hookSpecificOutput']
        spec['additionalContext'] = '\n'.join(filter(None, [spec.get('additionalContext'), warning]))
    return output


def main():
    """Entry point: prints the hook output, or nothing; never fails the prompt."""
    try:
        data = json.loads(sys.stdin.read() or '{}')
        output = hook_output(data if isinstance(data, dict) else {}, sys.argv[1])
    except Exception:  # noqa: BLE001 - a hook failure must never stop the human's prompt
        return
    if output:
        print(json.dumps(output))


if __name__ == '__main__':
    main()
