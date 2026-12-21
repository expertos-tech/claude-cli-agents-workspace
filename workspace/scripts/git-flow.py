"""The git flow developer -> qa -> main, read from its one source of truth, scripts/git-flow.json: the type of a branch
by its name, the permanent branch it starts from and enters, the commit it starts from, and the three locks of the
flow (creation, commit, merge), plus the check of a direct move of a ref and the one test of whether a command comes
from a Claude Code session. Rules and skills cite `table`; scripts and hooks ask the other commands; nothing copies the
table.

Usage: python3 -I scripts/git-flow.py type <branch>
       python3 -I scripts/git-flow.py kind <repo>
       python3 -I scripts/git-flow.py base [--repo <path> [--remote <name>]] [--kind <kind>] <branch>
       python3 -I scripts/git-flow.py destination <branch>
       python3 -I scripts/git-flow.py start --repo <path> [--remote <name>] [--kind <kind>] <branch>
       python3 -I scripts/git-flow.py check-create [--repo <path> [--remote <name>]] [--by open|flow] [--kind <kind>]
                                                   <branch> [<start-sha>]
       python3 -I scripts/git-flow.py check-commit --repo <path> [--remote <name>] <branch> <recorded-base>
       python3 -I scripts/git-flow.py check-merge --repo <path> [--remote <name>] <branch> <destination>
       python3 -I scripts/git-flow.py check-ref <ref> <old-sha> <new-sha>
       python3 -I scripts/git-flow.py descent [--parse] <tag>
       python3 -I scripts/git-flow.py way-down --repo <path> --remote <name> <upper> <lower>
       python3 -I scripts/git-flow.py table
       python3 -I scripts/git-flow.py session
       python3 -I scripts/git-flow.py --help

The permanent branches are developer, qa and main (master is protected like one). The type of any other branch comes
from its name: <type>/<kebab-slug> (feat/, fix/, docs/..., any lower-case type but a permanent name) starts from the
tip of developer and enters developer; fix-qa/<slug> starts from the last version of qa and enters qa; fix-main/<slug>
from the last version of main into main; fix-qa-<sha>/<slug> (the way down of a qa fix merged on qa at <sha>, 7 to 40
lower-case hex) from the tip of developer into developer; fix-main-<sha>/<slug> (the way down of a production fix
merged on main at <sha>) from the tip of qa into qa. A slug equal to a permanent name is refused.

The last version of a permanent branch is the newest tag git describe reaches from it (git describe --tags --abbrev=0),
leaving out the checkpoint tags of a normalization (ai-workspace-migration/*), peeled to its commit; no tag reachable:
its tip. A permanent branch is read from the remote-tracking ref refs/remotes/<remote>/<name> when it exists (--remote,
default origin; --remote '' reads only local branches), else from the local branch. Before a repository adopts the
flow (it has no developer), an ordinary branch has the base main.

The kind of a repository says which permanent branches and branch types it has: project (every repository of
projects/ and the maintenance repository: developer, qa and main, every type) and custom (custom/ itself, and each POC
custom/pocs/<name> and tool custom/tools/<name> that is a repository of its own: developer and main, ordinary branches
only, promoted from developer straight to main by /promote main <target>, a final tag, no candidate). The kinds and
the paths of each are the table's ("kinds"). --kind (default project) on base, start and check-create refuses a branch
type the kind lacks (a fix-qa/ or fix-main/ branch of custom/: it has no qa, and a fix goes into developer, then
/promote main).

type <branch>        Prints the type: ordinary, fix-qa, fix-main, fix-qa-down, fix-main-down, or permanent.
kind <repo>          Prints the kind of a repository given as open takes it, relative to the workspace root or to
                     projects/ (custom, custom/pocs/<name>, custom/tools/<name>, billing/billing-api): the first kind
                     whose pattern matches it, else the one with none (project). It reads no repository.
base <branch>        Prints the permanent branch the branch starts from and is judged against; with --repo, the
                     pre-adoption base main when the repository has no developer.
destination <branch> Prints the permanent branch the type of the branch enters (the table's "destination": qa for
                     fix-qa/, main for fix-main/, developer for an ordinary branch), with no repository read.
start <branch>       Prints "<base> <sha> <from>": the commit the branch must start from, computed here, never chosen
                     by the caller. <from> is tip, tag=<tag> (the last version) or pre-adoption (the tip of main in a
                     repository with no developer). A permanent branch the type needs and the repository lacks
                     (no qa for fix-qa/): refused, naming it.
check-create <branch> [<start-sha>]
                     The type may be created by the caller (--by, default open: the way-down types are created only
                     by the flow scripts) and, with --repo and <start-sha>, the start is what start computes; for a
                     way down, <sha> is on the upper permanent branch.
check-commit <branch> <recorded-base>
                     A commit on the branch: its base equals the base the clone recorded (aiwp.base; the pre-adoption
                     base main counts only while the repository has no developer). A commit on a permanent branch is
                     refused.
check-merge <branch> <destination>
                     The destination is the type's own, and the branch brings only its own commits: no commit of
                     git rev-list <destination>..<branch> may be reachable from another permanent branch (a fix-qa/
                     carrying a commit of developer is refused), nor carry by its content a commit such a branch has
                     and the destination lacks: a cherry-pick (the same git patch-id --stable, or the same change
                     blocks), or a squash (git merge --squash): a commit of the branch that holds every change block
                     of a commit of at least 3 changed lines of that branch, in the same file and in order (a change
                     block: the added and removed lines between two context lines, whitespace left out, as patch-id
                     does). A squash that rewrites the content (a later commit changing the lines of an earlier one,
                     changes on adjacent lines, an edited result) and the resolution of a merge commit are not
                     detected. A way down must hold <sha>, a commit of its upper permanent branch (qa for
                     fix-qa-<sha>/, main for fix-main-<sha>/); the commits reachable from <sha> are its fix and pass,
                     by sha and by content. A permanent branch the repository lacks is left out.
check-ref <ref> <old-sha> <new-sha>
                     A direct move of a ref (all zeros: none): creating, moving or deleting a permanent branch is
                     refused; creating a tag is refused (only the flow tags); moving or deleting a tag is always
                     refused (a published tag never moves). Any other branch or ref is allowed.
descent <tag>        Prints the descent tag of a version tag, by the format of the table ("versions" "descent",
                     down/<tag>): the one annotated tag a fix leaves on the lowest permanent branch at the end of its
                     way down, <tag> the version tag the way down carries (descent v1.4.8-rc.1 prints
                     down/v1.4.8-rc.1; the maintenance's series, down/vm1.4.8-rc.1). A descent tag is never a version:
                     the last version and the version formats leave it out, like the checkpoint tags. --parse <name>:
                     the version tag a descent tag carries (down/v1.4.8-rc.1 prints v1.4.8-rc.1); a name that is no
                     descent tag is refused.
way-down <upper> <lower>
                     Whether the way down from the permanent branch <upper> to <lower> is done (BR-8 of bugfix-flow):
                     <upper> is an ancestor of <lower>, or the descent tag of the last version of <upper> (the newest
                     tag git describe reaches from it, as for start) exists in the repository; when that commit
                     carries version tags of several series (v0.2.1-rc.1 and vm0.2.1-rc.1), the descent tag of any
                     of them; never by comparing content. Prints "done: <why>" and exits 0, or "pending: <why>" and
                     exits 1. A branch the repository lacks: "done: no <branch>" (nothing to take down). Reads local
                     refs and tags only: the caller fetches first.
table                Prints the table of the flow in Markdown, for rules and skills to cite.
session              Whether the caller comes from a Claude Code session, the one test the git facade and the hooks
                     of the clones share: CLAUDECODE is set, or a process above the caller (its parent, the parent of
                     that one, and on) is Claude Code: named claude (its command name or the program it runs), its
                     native build (.../claude/versions/<version>), or a program running @anthropic-ai/claude-code.
                     So a process the session starts with CLAUDECODE removed still comes from it, a ! command the
                     person types in the session included; a terminal outside Claude Code has no such process above
                     it. Read from /proc on Linux, from ps elsewhere. Prints "session: <why>" and exits 0, or "no
                     session" and exits 1, only when the walk reaches pid 1 (or 0) with no Claude Code on the way.
                     When it cannot tell (a loop in the parent chain; a process it cannot read: its stat or command
                     line, or either ps; a parent that is no number; more than 64 processes above; an internal
                     failure) it prints "session: cannot tell (<why>), the locks hold" and exits 0: an inconclusive
                     answer never turns the locks off. An executable the kernel does not show (systemd --user above
                     a desktop terminal, a process of another user) only leaves out the check of the native build
                     by its path. There is no release of the locks inside a session, ! commands included: an
                     exceptional operation runs from a terminal outside Claude Code. It never reads the table.

Exit codes: 0 allowed, or the answer printed; 1 refused, one line on stderr saying why and what to do instead (also
a source of truth that cannot be read, or a git that fails); 2 usage error (a --repo that is not a git repository
included). session: 0 a session (or it cannot tell), 1 none. way-down: 0 done, 1 pending.
Example: python3 -I scripts/git-flow.py start --repo .work/clones/2026-12-05-login/billing-api fix-qa/login-null
         python3 -I scripts/git-flow.py descent v1.4.8-rc.1
         python3 -I scripts/git-flow.py way-down --repo projects/acme/billing-api --remote origin qa developer
         python3 -I scripts/git-flow.py check-ref refs/tags/v1.2.0 0000000000000000000000000000000000000000 \\
             4b825dc642cb6eb9a060e54bf8d69288fbee4904
"""

import argparse
import collections
import json
import os
import re
import subprocess
import sys
from fnmatch import fnmatch

HERE = os.path.dirname(os.path.abspath(__file__))
FLOW_FILE = os.path.join(HERE, 'git-flow.json')
EXIT_OK, EXIT_REFUSED, EXIT_USAGE = 0, 1, 2
PERMANENT = 'permanent'
CREATORS = ('open', 'flow')
SHA_RE = re.compile(r'[0-9a-f]{4,64}')
GIT_TIMEOUT = 120
TYPE_KEYS = ('name', 'pattern', 'base', 'start', 'destination', 'created_by', 'creator')
KIND_KEYS = ('repositories', 'pattern', 'permanents', 'types', 'promotion')
DEFAULT_KIND = 'project'
# The types of a fix of a permanent branch above developer (/bugfix qa|main); what each enters is the table's.
FIX_TYPES = ('fix-qa', 'fix-main')
DESCENT_SLOT = '<tag>'
VERSION_KINDS = ('candidate', 'final')
STARTS = ('tip', 'last-version')
# The session test: how far up the process tree it looks, and how Claude Code shows in it.
MAX_ANCESTORS = 64
CLAUDE_NAME = 'claude'
CLAUDE_PACKAGE = '/@anthropic-ai/claude-code/'
JS_RUNTIMES = ('node', 'nodejs', 'bun', 'deno')
SCRIPT_FILE = re.compile(r'[^\s\'"()`;=-][^\s\'"()`;]*\.[cm]?js')
CLAUDE_BUILD = '/claude/versions/'
PS_TIMEOUT = 5
# The content half of the merge lock: a squash must hold a commit of at least this many changed lines; the log of
# patches it reads, with every setting that would change its shape fixed.
SQUASH_MIN_LINES = 3
COMMIT_LINE = re.compile(r'commit ([0-9a-f]{40}|[0-9a-f]{64})')
PATCH_LOG = (
    'log', '--format=commit %H', '-p', '--binary', '--no-renames', '--no-color', '--no-ext-diff', '--no-textconv',
    '--no-notes', '--no-show-signature', '--src-prefix=a/', '--dst-prefix=b/',
)  # fmt: skip


class Refused(Exception):
    """A refusal of the flow, or a failure that stops the answer: exit 1."""


class Usage(Exception):
    """A usage error: exit 2."""


class Parser(argparse.ArgumentParser):
    """An argument parser whose errors are Usage, so main prints them in the script's form."""

    def error(self, message):
        """Raises Usage with the message."""
        raise Usage(message)


class Kind:
    """The type of one branch name: its key, its entry of the table, its slug and the sha of a way down."""

    def __init__(self, key, spec=None, slug=None, sha=None):
        """Keeps the parts."""
        self.key, self.spec, self.slug, self.sha = key, spec or {}, slug, sha


class Flow:
    """The table of git-flow.json, checked once when loaded."""

    def __init__(self, data):
        """Checks the shape of the data and compiles the patterns; raises Refused when it is not the table."""
        try:
            self.permanents = list(data['permanents'])
            self.protected = list(data['protected'])
            self.types = dict(data['types'])
            self.versions = dict(data['versions'])
            self.scope = data['scope']
            self.descent = self.versions.get('descent')
            if self.descent is not None and (
                not isinstance(self.descent, str)
                or self.descent.count(DESCENT_SLOT) != 1
                or self.descent == DESCENT_SLOT
            ):
                raise ValueError(f'versions: descent must hold {DESCENT_SLOT} once, with a prefix or a suffix')
            self.not_versions = excluded_tags(self.versions)
            for name, spec in data['permanents'].items():
                if spec.get('version', VERSION_KINDS[0]) not in VERSION_KINDS:
                    raise ValueError(f'permanent {name}: version is {" or ".join(VERSION_KINDS)}')
            self.permanent_specs = dict(data['permanents'])
            self.patterns = {}
            for key, spec in self.types.items():
                missing = [k for k in TYPE_KEYS if k not in spec]
                if missing or spec['start'] not in STARTS:
                    raise ValueError(f'type {key}: {", ".join(missing) or "start"} missing or wrong')
                self.patterns[key] = re.compile(spec['pattern'])
            self.kinds = dict(data['kinds'])
            self.kind_patterns = {}
            for key, spec in self.kinds.items():
                missing = [k for k in KIND_KEYS if k not in spec]
                unknown = [t for t in spec.get('types', []) if t not in self.types]
                unknown += [p for p in spec.get('permanents', []) if p not in self.permanents]
                if missing or unknown:
                    raise ValueError(f'kind {key}: {", ".join(missing + unknown)} missing or wrong')
                if spec['pattern'] is not None:
                    self.kind_patterns[key] = re.compile(spec['pattern'])
            if [key for key in FIX_TYPES if key not in self.types]:
                raise ValueError(f'types: {", ".join(FIX_TYPES)} must be types of the table')
            defaults = [key for key, spec in self.kinds.items() if spec['pattern'] is None]
            if defaults != [DEFAULT_KIND]:
                raise ValueError(f'kinds: {DEFAULT_KIND} must be the one kind with no pattern')
        except (KeyError, TypeError, ValueError, re.error) as error:
            raise Refused(f'scripts/git-flow.json is not the table of the flow: {error}') from error
        self.reserved = self.permanents + self.protected

    def destination(self, key):
        """The permanent branch a type of the table enters (its "destination")."""
        return self.types[key]['destination']

    def fix_destinations(self):
        """What the fix types enter, in the order of FIX_TYPES (qa, main): the targets of /bugfix."""
        return tuple(self.destination(key) for key in FIX_TYPES)

    def chain(self, kind=DEFAULT_KIND):
        """The permanent branches of a kind, lowest first: the order of its promotions (developer, qa, main)."""
        return list(self.kinds[kind]['permanents'])

    def kind_of(self, repo):
        """The kind of a repository given relative to the workspace root (or to projects/): the first kind whose
        pattern matches it, else the default one."""
        name = repo.strip().rstrip('/')
        for key, pattern in self.kind_patterns.items():
            if pattern.fullmatch(name):
                return key
        return DEFAULT_KIND

    def require_kind(self, kind_name, kind, branch):
        """Raises Usage for a kind the table lacks, and Refused for a branch type the kind has not."""
        spec = self.kinds.get(kind_name)
        if spec is None:
            raise Usage(f'--kind is one of {", ".join(self.kinds)}, not {kind_name}')
        if kind.key == PERMANENT or kind.key in spec['types']:
            return
        names = ', '.join(spec['permanents'])
        raise Refused(f'{branch}: a {kind.spec["name"]} branch is not of the flow of {spec["repositories"]} (its '
                      f'permanent branches: {names}): {spec["promotion"]}')  # fmt: skip

    def version_kind(self, name):
        """The kind of the version tags a permanent branch is published with (candidate, final), or None for one with
        no version (developer)."""
        return (self.permanent_specs.get(name) or {}).get('version')

    def versioned(self):
        """The permanent branches published with version tags, in the order of the table."""
        return [name for name in self.permanents if self.version_kind(name)]

    def way_down_pairs(self):
        """The (upper, lower) pairs of the way down (the types with way_down_of: the branch a fix goes down from and
        its destination), in the order of the chain, from the top."""
        pairs = {spec['way_down_of']: spec['destination'] for spec in self.types.values() if spec.get('way_down_of')}
        tops = [upper for upper in pairs if upper not in pairs.values()]
        found, upper = [], tops[0] if tops else None
        while upper in pairs and len(found) < len(pairs):
            found.append((upper, pairs[upper]))
            upper = pairs[upper]
        return found

    def descent_tag(self, tag):
        """The descent tag of a version tag, by the table's format; raises Refused when the table has none."""
        if not self.descent:
            raise Refused('scripts/git-flow.json has no descent tag format ("versions" "descent")')
        if not tag or tag != tag.strip():
            raise Usage(f'not a version tag: {tag!r}')
        return self.descent.replace(DESCENT_SLOT, tag)

    def descent_source(self, name):
        """The version tag a descent tag carries, or None when the name is no descent tag of the table's format."""
        if not self.descent:
            return None
        prefix, _, suffix = self.descent.partition(DESCENT_SLOT)
        if len(name) <= len(prefix) + len(suffix) or not name.startswith(prefix) or not name.endswith(suffix):
            return None
        return name[len(prefix) : len(name) - len(suffix)]

    def classify(self, branch):
        """Returns the Kind of a branch name; raises Refused when the name matches no type."""
        if branch in self.reserved:
            return Kind(PERMANENT)
        for key, pattern in self.patterns.items():
            match = pattern.fullmatch(branch)
            if not match:
                continue
            groups = match.groupdict()
            if groups.get('type') in self.reserved:
                raise Refused(f'{branch}: a branch type cannot be a permanent branch ({groups["type"]}/); '
                              'name it <type>/<kebab-slug> with feat, fix, docs...')  # fmt: skip
            if groups['slug'] in self.reserved:
                raise Refused(f'{branch}: the slug cannot be a base ({groups["slug"]}); choose another slug')
            return Kind(key, self.types[key], groups['slug'], groups.get('sha'))
        raise Refused(f'{branch} matches no branch type of the flow: name it <type>/<kebab-slug> (feat/, fix/, '
                      'docs/...), fix-qa/<slug> or fix-main/<slug> (python3 -I scripts/git-flow.py table)')  # fmt: skip


def excluded_tags(versions):
    """The tag patterns that are never a version: the table's not_versions, and the descent tags of its format."""
    found = list(versions.get('not_versions', []))
    descent = versions.get('descent')
    if isinstance(descent, str) and DESCENT_SLOT in descent:
        found.append(descent.replace(DESCENT_SLOT, '*'))
    return found


def load_flow(path=FLOW_FILE):
    """Reads and checks git-flow.json; raises Refused when it cannot be read."""
    try:
        with open(path, encoding='utf-8') as handle:
            data = json.load(handle)
    except (OSError, ValueError) as error:
        raise Refused(f'scripts/git-flow.json cannot be read: {error}') from error
    return Flow(data)


class Git:
    """Reads one repository through git, never the caller's current folder."""

    def __init__(self, repo):
        """Keeps the folder; raises Usage when it is not a git repository."""
        self.repo = repo
        if self.run('rev-parse', '--git-dir')[0] != 0:
            raise Usage(f'--repo is not a git repository: {repo}')

    def run(self, *args, data=None):
        """Runs git in the repository, data on its stdin (none: nothing); returns (exit code, stdout)."""
        feed = {'stdin': subprocess.DEVNULL} if data is None else {'input': data}
        try:
            done = subprocess.run(
                ['git', '-C', self.repo, *args], capture_output=True, text=True, check=False, timeout=GIT_TIMEOUT,
                errors='replace', **feed,
            )  # fmt: skip
        except (OSError, subprocess.TimeoutExpired) as error:
            raise Refused(f'git could not run in {self.repo}: {error}') from error
        return done.returncode, done.stdout

    def commit(self, rev):
        """The full sha of the commit a revision names, or None."""
        code, out = self.run('rev-parse', '-q', '--verify', '--end-of-options', f'{rev}^{{commit}}')
        return out.strip() if code == 0 and out.strip() else None

    def last_tag(self, rev, excludes):
        """The newest tag git describe reaches from the revision, the excluded patterns left out, or None."""
        args = ['describe', '--tags', '--abbrev=0']
        for pattern in excludes:
            args += ['--exclude', pattern]
        code, out = self.run(*args, rev)
        return out.strip() if code == 0 and out.strip() else None

    def tags_at(self, rev, excludes):
        """The tags that point at the commit of a revision (an annotated one through its object), sorted, the
        excluded patterns left out."""
        code, out = self.run('tag', '--points-at', rev)
        names = out.split() if code == 0 else []
        return sorted(n for n in names if not any(fnmatch(n, p) for p in excludes))

    def rev_list(self, tip, exclude=None):
        """The commits reachable from tip and not from exclude; raises Refused when git fails."""
        args = ['rev-list', tip] + ([f'^{exclude}'] if exclude else [])
        code, out = self.run(*args)
        if code != 0:
            raise Refused(f'git rev-list failed in {self.repo}')
        return out.split()

    def is_ancestor(self, older, newer):
        """True when older is an ancestor of newer (or the same commit)."""
        return self.run('merge-base', '--is-ancestor', older, newer)[0] == 0

    def read(self, *args, data=None):
        """The stdout of a git read; raises Refused when git fails."""
        code, out = self.run(*args, data=data)
        if code != 0:
            raise Refused(f'git {args[0]} failed in {self.repo}')
        return out

    def changed_files(self, *revs):
        """{sha: frozenset of the paths it changes} of the commits the revisions select, merges left out."""
        out = self.read('log', '--no-merges', '--no-renames', '--format=commit %H', '--name-only', *revs, '--')
        files, sha = {}, None
        for line in out.splitlines():
            match = COMMIT_LINE.fullmatch(line)
            if match:
                sha = match.group(1)
                files[sha] = set()
            elif line and sha:
                files[sha].add(line)
        return {sha: frozenset(paths) for sha, paths in files.items()}

    def patches(self, shas):
        """The text of git log -p of exactly those commits (PATCH_LOG), and {sha: its git patch-id --stable}."""
        text = self.read(*PATCH_LOG, '--no-walk=unsorted', '--stdin', data=''.join(f'{s}\n' for s in shas))
        ids = {}
        for line in self.read('patch-id', '--stable', data=text).splitlines():
            parts = line.split()
            if len(parts) == 2:
                ids[parts[1]] = parts[0]
        return text, ids


def short(sha):
    """The short form of a sha, for messages."""
    return sha[:12]


def permanent_tip(git, remote, name):
    """The (ref, sha) of a permanent branch: the remote-tracking ref when present, else the local branch; or None."""
    refs = ([f'refs/remotes/{remote}/{name}'] if remote else []) + [f'refs/heads/{name}']
    for ref in refs:
        sha = git.commit(ref)
        if sha:
            return ref, sha
    return None


def missing(branch, base):
    """The refusal of a branch whose base the repository lacks."""
    return Refused(f'the repository has no {base}, the base of {branch}: adopt the flow there first (it creates '
                   f'{base}), or choose another branch type')  # fmt: skip


def effective_base(git, remote, branch, kind):
    """The (base, sha of its tip, pre-adoption) of a branch in a repository: the type's base, or for an ordinary
    branch in a repository with no developer, main; raises Refused when neither exists."""
    base = kind.spec['base']
    found = permanent_tip(git, remote, base)
    if found:
        return base, found[1], False
    fallback = kind.spec.get('fallback_base')
    found = permanent_tip(git, remote, fallback) if fallback else None
    if found:
        return fallback, found[1], True
    raise missing(branch, base)


def way_down_source(git, remote, branch, kind):
    """For a way down, the full sha of its fix, which must be a commit of the upper permanent branch; else None."""
    upper = kind.spec.get('way_down_of')
    if not upper:
        return None
    tip = permanent_tip(git, remote, upper)
    if not tip:
        raise missing(branch, upper)
    sha = git.commit(kind.sha)
    if not sha or not git.is_ancestor(sha, tip[1]):
        raise Refused(f'{branch}: {kind.sha} is not a commit of {upper}; a way down carries a fix merged on {upper}, '
                      f'named by its sha there')  # fmt: skip
    return sha


def compute_start(flow, git, remote, branch, kind):
    """The (base, sha, from) a branch must start from."""
    way_down_source(git, remote, branch, kind)
    base, tip, pre = effective_base(git, remote, branch, kind)
    if pre:
        return base, tip, 'pre-adoption'
    if kind.spec['start'] == 'last-version':
        tag = git.last_tag(tip, flow.not_versions)
        sha = git.commit(f'refs/tags/{tag}') if tag else None
        if sha:
            return base, sha, f'tag={tag}'
    return base, tip, 'tip'


def work_branch(flow, branch, what):
    """The Kind of a branch that is not permanent; raises Refused for a permanent branch."""
    kind = flow.classify(branch)
    if kind.key == PERMANENT:
        raise Refused(f'{branch} is a permanent branch: {what}')
    return kind


def cmd_type(flow, args):
    """Prints the type of the branch."""
    print(flow.classify(args.branch).key)
    return EXIT_OK


def cmd_kind(flow, args):
    """Prints the kind of the repository."""
    print(flow.kind_of(args.repo))
    return EXIT_OK


def cmd_base(flow, args):
    """Prints the base of the branch, the pre-adoption base with --repo."""
    kind = work_branch(flow, args.branch, 'it has no base; only /promote and /bugfix move it')
    flow.require_kind(args.kind, kind, args.branch)
    if args.repo is None:
        print(kind.spec['base'])
    else:
        print(effective_base(Git(args.repo), args.remote, args.branch, kind)[0])
    return EXIT_OK


def cmd_destination(flow, args):
    """Prints the permanent branch the type of the branch enters."""
    kind = work_branch(flow, args.branch, 'it enters nothing; only /promote and /bugfix move it')
    print(flow.destination(kind.key))
    return EXIT_OK


def cmd_start(flow, args):
    """Prints the base, the sha and where the start comes from."""
    kind = work_branch(flow, args.branch, 'only the adoption of the flow creates it')
    flow.require_kind(args.kind, kind, args.branch)
    print(' '.join(compute_start(flow, Git(args.repo), args.remote, args.branch, kind)))
    return EXIT_OK


def cmd_check_create(flow, args):
    """Checks that the caller may create the branch and, with a repository, that it starts where it must."""
    if args.by not in CREATORS:
        raise Usage(f'--by is open or flow, not {args.by}')
    if (args.repo is None) != (args.start_sha is None):
        raise Usage('check-create takes --repo and <start-sha> together, or neither')
    kind = work_branch(flow, args.branch, 'only the adoption of the flow creates it')
    flow.require_kind(args.kind, kind, args.branch)
    if args.by not in kind.spec['created_by']:
        raise Refused(f'{args.branch}: a {kind.spec["name"]} branch is created only by {kind.spec["creator"]}, '
                      f'never by {args.by}')  # fmt: skip
    if args.repo is None:
        print(f'ok: {args.branch} may be created by {args.by}')
        return EXIT_OK
    git = Git(args.repo)
    base, sha, origin = compute_start(flow, git, args.remote, args.branch, kind)
    given = git.commit(args.start_sha)
    if given != sha:
        raise Refused(f'{args.branch} must start from {base} at {short(sha)} ({origin}), as git-flow.py start '
                      f'computes it, not from {args.start_sha}')  # fmt: skip
    print(f'ok: {args.branch} starts from {base} at {short(sha)} ({origin})')
    return EXIT_OK


def cmd_check_commit(flow, args):
    """Checks that the branch's base is the base the clone recorded."""
    kind = work_branch(flow, args.branch, 'nothing is committed on it; work on a branch of its own (aiwp-cmds.sh open)')
    git = Git(args.repo)
    base = kind.spec['base']
    recorded = args.recorded_base
    allowed = recorded == base
    if not allowed and recorded == kind.spec.get('fallback_base'):
        allowed = permanent_tip(git, args.remote, base) is None
    if not allowed:
        raise Refused(f'{args.branch} is a {kind.spec["name"]} branch, based on {base}, but this clone was opened '
                      f'from {recorded}: commit on the branch the clone was opened with, or open a clone for '
                      f'{args.branch} (aiwp-cmds.sh open --branch)')  # fmt: skip
    print(f'ok: {args.branch} on {recorded}')
    return EXIT_OK


def destination_of(git, remote, branch, kind):
    """The destination of a branch: the type's own, main for an ordinary branch before the adoption."""
    if kind.spec.get('fallback_base') and not permanent_tip(git, remote, kind.spec['destination']):
        return kind.spec['fallback_base']
    return kind.spec['destination']


def branch_tip(git, remote, branch):
    """The sha of the branch: its local branch, else its remote-tracking ref; raises Refused when neither exists."""
    for ref in [f'refs/heads/{branch}'] + ([f'refs/remotes/{remote}/{branch}'] if remote else []):
        sha = git.commit(ref)
        if sha:
            return sha
    raise Refused(f'{branch} is not a branch of this repository: nothing to judge')


def change_blocks(text):
    """{sha: [(file, block), ...]} of a PATCH_LOG text: a block is the tuple of the added and removed lines between two
    context lines of one file, each its sign and its text with the whitespace left out (as git patch-id does; a line
    left empty is skipped); each part of the data of a binary patch is a block, kept as it is."""
    commits, blocks, block, file, mode = {}, [], [], '', ''

    def close():
        """Ends the current block."""
        if block:
            blocks.append((file, tuple(block)))
            block.clear()

    for line in text.splitlines():
        match = COMMIT_LINE.fullmatch(line)
        if match or line.startswith('diff --git '):
            close()
            mode = ''
            if match:
                blocks = commits.setdefault(match.group(1), [])
            else:
                file = line
        elif mode == 'binary' and line:
            block.append('~' + line)
        elif mode == 'binary':
            close()
        elif mode == 'hunk' and line[:1] in ('+', '-'):
            kept = ''.join(line[1:].split())
            if kept:
                block.append(line[0] + kept)
        elif mode == 'hunk' and line[:1] != '\\':
            close()
        elif line.startswith('@@'):
            mode = 'hunk'
        elif line == 'GIT binary patch':
            mode = 'binary'
    close()
    return commits


def holds(mine, theirs):
    """How the change blocks of a branch commit carry those of a commit of another branch: 'is the same change as'
    (the same blocks), 'holds the whole change of' (each of its blocks, of SQUASH_MIN_LINES lines in all, is a run of a
    block of the same file), or ''."""
    if not theirs:
        return ''
    if collections.Counter(mine) == collections.Counter(theirs):
        return 'is the same change as'
    if sum(len(block) for _, block in theirs) < SQUASH_MIN_LINES:
        return ''
    for file, block in theirs:
        size = len(block)
        if not any(
            name == file and any(found[i : i + size] == block for i in range(len(found) - size + 1))
            for name, found in mine
        ):
            return ''
    return 'holds the whole change of'


def carried_content(git, tip, stop, others):
    """The (other branch, [(branch commit, its commit, how)]) of the first other permanent branch whose commits the
    branch carries by content (a cherry-pick or a squash), or None. stop: the revisions the ranges leave out (the
    destination, the fix of a way down); others: the (name, sha) of the other permanent branches present. Only the
    commits of the other ranges that change no file the branch commit leaves alone are read in full."""
    mine = git.changed_files(tip, *stop)
    ranges = [(name, git.changed_files(sha, *stop)) for name, sha in others] if mine else []
    wanted = {
        o for _, files in ranges for o, paths in files.items() if paths and any(paths <= m for m in mine.values())
    }
    if not wanted:
        return None
    text, ids = git.patches(list(mine) + sorted(wanted - set(mine)))
    blocks = change_blocks(text)
    for name, files in ranges:
        found = []
        for commit, paths in mine.items():
            for other in (o for o in files if o in wanted and files[o] <= paths):
                same = ids.get(commit) is not None and ids.get(commit) == ids.get(other)
                how = 'is the same change as' if same else holds(blocks.get(commit, []), blocks.get(other, []))
                if how:
                    found.append((commit, other, how))
        if found:
            return name, found
    return None


def cmd_check_merge(flow, args):
    """Checks the destination and that the branch brings only its own commits."""
    kind = work_branch(flow, args.branch, 'it enters another branch only by /promote')
    git = Git(args.repo)
    destination = destination_of(git, args.remote, args.branch, kind)
    if args.destination != destination:
        raise Refused(f'{args.branch} enters {destination} only, never {args.destination}: /merge takes it there, '
                      f'and a change for {args.destination} is a branch of its type (python3 -I scripts/git-flow.py '
                      f'table)')  # fmt: skip
    target = permanent_tip(git, args.remote, destination)
    if not target:
        raise missing(args.branch, destination)
    tip = branch_tip(git, args.remote, args.branch)
    fix = way_down_source(git, args.remote, args.branch, kind)
    if fix and not git.is_ancestor(fix, tip):
        raise Refused(f'{args.branch} does not hold {kind.sha}, the fix it takes down from {kind.spec["way_down_of"]}: '
                      f'merge that commit into the branch')  # fmt: skip
    own = git.rev_list(tip, target[1])
    allowed = set(git.rev_list(fix, target[1])) if fix else set()
    for other in flow.reserved:
        found = permanent_tip(git, args.remote, other) if other != destination else None
        if not found:
            continue
        theirs = set(git.rev_list(found[1], target[1]))
        foreign = [c for c in own if c not in allowed and c in theirs]
        if foreign:
            listed = ', '.join(short(c) for c in foreign[:3]) + (' ...' if len(foreign) > 3 else '')
            raise Refused(f'{args.branch} carries {len(foreign)} commit(s) of {other} that {destination} does not have '
                          f'({listed}): a {kind.spec["name"]} branch brings only its own commits; start it again from '
                          f'git-flow.py start and bring only its own changes (git cherry-pick)')  # fmt: skip
    present = [(name, permanent_tip(git, args.remote, name)) for name in flow.reserved if name != destination]
    stop = [f'^{target[1]}'] + ([f'^{fix}'] if fix else [])
    carried = carried_content(git, tip, stop, [(name, found[1]) for name, found in present if found])
    if carried:
        other, pairs = carried
        commit, theirs, how = pairs[0]
        count = len({pair[1] for pair in pairs})
        raise Refused(f'{args.branch} carries {count} commit(s) of {other} that {destination} does not have, by their '
                      f'content (a cherry-pick or a squash): its commit {short(commit)} {how} {short(theirs)} of '
                      f'{other}; a {kind.spec["name"]} branch brings only its own commits; start it again from '
                      f'git-flow.py start and bring only its own changes (git cherry-pick of its own '
                      f'commits)')  # fmt: skip
    print(f'ok: {args.branch} into {destination}, {len(own)} commit(s) of its own')
    return EXIT_OK


def cmd_check_ref(flow, args):
    """Checks a direct move of a ref."""
    ref, old, new = args.ref, args.old_sha, args.new_sha
    if not ref.startswith('refs/') or not SHA_RE.fullmatch(old) or not SHA_RE.fullmatch(new):
        raise Usage('check-ref <ref> <old-sha> <new-sha>: a full ref name (refs/...) and two hex shas (zeros: none)')
    old_none, new_none = set(old) == {'0'}, set(new) == {'0'}
    if ref.startswith('refs/heads/') and ref[len('refs/heads/') :] in flow.reserved:
        name = ref[len('refs/heads/') :]
        raise Refused(f'{name} is a permanent branch: only /merge, /promote and /bugfix move it; work on a branch of '
                      f'your own and take it there with /merge')  # fmt: skip
    if ref.startswith('refs/tags/'):
        tag = ref[len('refs/tags/') :]
        if not old_none:
            raise Refused(f'{tag} is a published tag, and a published tag never moves nor goes: a new publication '
                          f'gets a new version')  # fmt: skip
        if not new_none:
            raise Refused(f'a tag ({tag}) is created only by the flow: /promote and /bugfix tag the versions')
    print(f'ok: {ref}')
    return EXIT_OK


def way_down(flow, git, remote, upper, lower):
    """(done, why) of the way down from the permanent branch upper to lower: upper is an ancestor of lower, or the
    descent tag of upper's last version exists; never by content. The commit of that version may carry several
    version tags (one per series: v0.2.1-rc.1 and vm0.2.1-rc.1): the descent tag of any of them ends the way down.
    The pending reason names the descent tag of the newest one first (bugfix regularize makes that one)."""
    found = permanent_tip(git, remote, upper)
    if not found:
        return True, f'no {upper}'
    below = permanent_tip(git, remote, lower)
    if not below:
        return True, f'no {lower}'
    if git.is_ancestor(found[1], below[1]):
        return True, f'{upper} is in {lower}'
    tag = git.last_tag(found[1], flow.not_versions)
    if tag and flow.descent:
        names = [tag] + [n for n in git.tags_at(f'refs/tags/{tag}^{{commit}}', flow.not_versions) if n != tag]
        for name in names:
            descent = flow.descent_tag(name)
            if git.commit(f'refs/tags/{descent}'):
                return True, f'{descent} exists: the way down of {name} was made'
        missing = ' nor '.join(flow.descent_tag(n) for n in names)
        return False, f'{upper} is not in {lower} and there is no {missing}'
    return False, f'{upper} is not in {lower}' + ('' if tag else f' (no version on {upper})')


def cmd_way_down(flow, args):
    """Prints whether the way down from upper to lower is done; returns 0 done, 1 pending."""
    for name in (args.upper, args.lower):
        if name not in flow.permanents:
            raise Usage(f'way-down takes permanent branches ({", ".join(flow.permanents)}), not {name}')
    done, why = way_down(flow, Git(args.repo), args.remote, args.upper, args.lower)
    print(f'{"done" if done else "pending"}: {why}')
    return EXIT_OK if done else EXIT_REFUSED


def cmd_descent(flow, args):
    """Prints the descent tag of a version tag, or with --parse the version tag of a descent tag."""
    if args.parse:
        found = flow.descent_source(args.tag)
        if found is None:
            raise Refused(f'{args.tag} is no descent tag ({flow.descent or "no format in the table"})')
        print(found)
    else:
        print(flow.descent_tag(args.tag))
    return EXIT_OK


def start_text(spec):
    """How the start of a type reads in the table."""
    if spec['start'] == 'last-version':
        return f'the last version of `{spec["base"]}`'
    text = f'the tip of `{spec["base"]}`'
    if spec.get('fallback_base'):
        text += f' (`{spec["fallback_base"]}` before the adoption)'
    return text


def cmd_table(flow, args):
    """Prints the table of the flow in Markdown."""
    lines = ['| Branch | Type | Starts from | Enters | Created by |', '| --- | --- | --- | --- | --- |']
    names = ', '.join(f'`{p}`' for p in flow.permanents)
    lines.append(
        f'| {names} | {PERMANENT} | the adoption | moved only by /merge, /promote and /bugfix | the adoption |'
    )
    for key, spec in flow.types.items():
        lines.append(f'| `{spec["name"]}` | {key} | {start_text(spec)} | `{spec["destination"]}` | {spec["creator"]} |')
    protected = ', '.join(f'`{p}`' for p in flow.protected)
    lines += [
        '',
        f'{protected} is protected like a permanent branch. A type is any lower-case word but a permanent name; a '
        'slug is kebab-case and never a permanent name.',
        f'Versions: candidate `{flow.versions["candidate"]}`, final `{flow.versions["final"]}`. '
        f'{flow.versions["rule"]} The last version is the newest tag reachable, never '
        + ', '.join(f'`{p}`' for p in flow.not_versions)
        + '.'
        + (f' Descent tag: `{flow.descent}`.' if flow.descent else ''),
        f'Scope: {flow.scope}',
        '',
        'Kinds of repository:',
    ]
    for key, spec in flow.kinds.items():
        permanents = ', '.join(f'`{p}`' for p in spec['permanents'])
        types = ', '.join(f'`{flow.types[t]["name"]}`' for t in spec['types'])
        lines.append(f'- {key}: {spec["repositories"]}. Permanent branches {permanents}; branch types {types}. '
                     f'{spec["promotion"]}.')  # fmt: skip
    print('\n'.join(lines))
    return EXIT_OK


# --- The session test -----------------------------------------------------------------------------------------------


def is_claude(comm, args, exe=''):
    """True when a process is Claude Code: its command name or the program it runs is claude, its executable is the
    native build (.../claude/versions/<version>), or a JavaScript runtime runs a file of the package (node
    .../@anthropic-ai/claude-code/cli.js). Text a shell runs (-c) that names the package is no process of it."""
    program = os.path.basename(args[0]) if args else ''
    if CLAUDE_NAME in (os.path.basename(comm), program) or CLAUDE_BUILD in exe:
        return True
    runtime = (os.path.basename(comm), program)
    return any(name.startswith(JS_RUNTIMES) for name in runtime) and any(
        CLAUDE_PACKAGE in arg and SCRIPT_FILE.fullmatch(arg) for arg in args[1:]
    )


def proc_info(pid):
    """(parent pid, command name, arguments, executable) of a process read from /proc (Linux), or None when its stat
    or its command line cannot be read, or its parent is no number. An executable the kernel does not show (a process
    that forbids it, as systemd --user above every desktop terminal does, or one of another user) is '': only the
    check of the native build by its path is left out, the command name and the arguments still tell Claude Code."""
    try:
        with open(f'/proc/{pid}/stat', encoding='utf-8', errors='replace') as handle:
            stat = handle.read()
        with open(f'/proc/{pid}/cmdline', 'rb') as handle:
            args = [arg.decode('utf-8', 'replace') for arg in handle.read().split(b'\0') if arg]
    except OSError:
        return None
    comm, _, rest = stat[stat.find('(') + 1 :].rpartition(')')
    fields = rest.split()
    if len(fields) < 2 or not fields[1].isdigit():
        return None
    try:
        exe = os.readlink(f'/proc/{pid}/exe')
    except OSError:
        exe = ''
    return int(fields[1]), comm, args, exe


def ps_info(pid, run=subprocess.run):
    """(parent pid, command name, arguments, '') of a process read with ps (macOS and other systems), or None when
    either ps fails, hangs or gives a parent that is no number."""
    try:
        head = run(['ps', '-o', 'ppid=', '-o', 'comm=', '-p', str(pid)], capture_output=True, text=True,
                   check=False, timeout=PS_TIMEOUT, stdin=subprocess.DEVNULL)  # fmt: skip
        line = run(['ps', '-o', 'args=', '-p', str(pid)], capture_output=True, text=True, check=False,
                   timeout=PS_TIMEOUT, stdin=subprocess.DEVNULL)  # fmt: skip
    except (OSError, subprocess.SubprocessError):
        return None
    parent, _, comm = head.stdout.strip().partition(' ')
    if head.returncode != 0 or line.returncode != 0 or not parent.isdigit():
        return None
    return int(parent), comm.strip(), line.stdout.split(), ''


def process_info(pid):
    """(parent pid, command name, arguments, executable) of a process, or None when it cannot be read."""
    return proc_info(pid) if os.path.isdir('/proc/self') else ps_info(pid)


def session_reason(env, pid=None, read=process_info):
    """Why the caller comes from a Claude Code session, or may ('' only when it surely does not): CLAUDECODE is set,
    or a process above pid (default: the caller of this process) is Claude Code. '' only when the walk reaches pid 1
    (or 0) with no Claude Code on the way; a loop in the parent chain, a process it cannot read, a pid that is no
    process number or more than MAX_ANCESTORS processes give "cannot tell (<why>), the locks hold": an inconclusive
    walk never turns the locks off."""
    if env.get('CLAUDECODE'):
        return 'CLAUDECODE is set'
    pid, seen = (os.getppid() if pid is None else pid), set()
    while pid not in (0, 1):
        if pid in seen:
            return f'cannot tell (a loop in the parent chain at process {pid}), the locks hold'
        if pid < 0:
            return f'cannot tell ({pid} is no process number), the locks hold'
        if len(seen) >= MAX_ANCESTORS:
            return f'cannot tell (more than {MAX_ANCESTORS} processes above), the locks hold'
        seen.add(pid)
        info = read(pid)
        if info is None:
            return f'cannot tell (process {pid} cannot be read), the locks hold'
        parent, comm, args, exe = info
        if is_claude(comm, args, exe):
            return f'process {pid} ({os.path.basename(comm) or "?"}) is Claude Code'
        pid = parent
    return ''


def cmd_session(env=None, read=process_info):
    """Prints whether the caller comes from a Claude Code session; returns 0 (a session, or it cannot tell) or 1 (the
    walk reached pid 1 with no Claude Code)."""
    try:
        reason = session_reason(os.environ if env is None else env, read=read)
    except Exception as error:  # noqa: BLE001 - whatever fails, the locks must hold
        print(f'session: cannot tell ({type(error).__name__}), the locks hold')
        return EXIT_OK
    print(f'session: {reason}' if reason else 'no session')
    return EXIT_OK if reason else EXIT_REFUSED


def parse_args(argv):
    """The parsed command line."""
    parser = Parser(prog='git-flow.py', add_help=False)
    commands = parser.add_subparsers(dest='command', required=True, parser_class=Parser)
    commands.add_parser('type', add_help=False).add_argument('branch')
    commands.add_parser('kind', add_help=False).add_argument('repo')
    commands.add_parser('destination', add_help=False).add_argument('branch')
    commands.add_parser('table', add_help=False)
    with_repo = {
        'base': (False, ['branch']),
        'start': (True, ['branch']),
        'check-create': (False, ['branch', 'start_sha']),
        'check-commit': (True, ['branch', 'recorded_base']),
        'check-merge': (True, ['branch', 'destination']),
    }
    for name, (required, positionals) in with_repo.items():
        sub = commands.add_parser(name, add_help=False)
        sub.add_argument('--repo', required=required)
        sub.add_argument('--remote', default='origin')
        for positional in positionals:
            sub.add_argument(positional, nargs='?' if positional == 'start_sha' else None)
        if name == 'check-create':
            sub.add_argument('--by', default='open')
        if name in ('base', 'start', 'check-create'):
            sub.add_argument('--kind', default=DEFAULT_KIND)
    descent = commands.add_parser('descent', add_help=False)
    descent.add_argument('--parse', action='store_true')
    descent.add_argument('tag')
    down = commands.add_parser('way-down', add_help=False)
    down.add_argument('--repo', required=True)
    down.add_argument('--remote', required=True)
    down.add_argument('upper')
    down.add_argument('lower')
    ref = commands.add_parser('check-ref', add_help=False)
    for positional in ('ref', 'old_sha', 'new_sha'):
        ref.add_argument(positional)
    return parser.parse_args(argv)


COMMANDS = {
    'type': cmd_type,
    'kind': cmd_kind,
    'base': cmd_base,
    'destination': cmd_destination,
    'start': cmd_start,
    'check-create': cmd_check_create,
    'check-commit': cmd_check_commit,
    'check-merge': cmd_check_merge,
    'check-ref': cmd_check_ref,
    'descent': cmd_descent,
    'way-down': cmd_way_down,
    'table': cmd_table,
}


def main(argv=None, flow_file=FLOW_FILE):
    """Runs one command; returns the exit code."""
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] in ('--help', '-h') or '--help' in argv[1:]:
        print(__doc__, file=sys.stdout if argv else sys.stderr)
        return EXIT_OK if argv else EXIT_USAGE
    if argv == ['session']:
        return cmd_session()
    try:
        args = parse_args(argv)
        return COMMANDS[args.command](load_flow(flow_file), args)
    except Usage as error:
        print(f'error: {error}', file=sys.stderr)
        return EXIT_USAGE
    except Refused as error:
        print(f'refused: {error}', file=sys.stderr)
        return EXIT_REFUSED


if __name__ == '__main__':
    sys.exit(main())
