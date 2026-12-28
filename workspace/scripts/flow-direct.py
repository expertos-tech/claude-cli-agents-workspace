"""The promotion of a repository of the kind custom of the git flow (scripts/git-flow.json "kinds": custom/ itself, the
type repositories custom/pocs and custom/tools, one folder per item, and a POC or tool an older core made a repository
of its own), straight from developer to main by /promote main <target>: no qa, no candidate, final tags. Computed and
never written: the targets, the plan of each, read from the state of its remote the caller fetched, and the
CHANGELOG.md of its version commit. Read only: no fetch, no git that writes; the unified command (scripts/aiwp-cmds.sh
promote main <target>, its direct promotion) writes and pushes.

Usage: python3 -I scripts/flow-direct.py targets [--root <workspace>] [<target>...]
       python3 -I scripts/flow-direct.py plan [--root <workspace>] [--remote <name>] [--date <YYYY-MM-DD>]
                                              [--major <target>]... [--all] [--tsv] [<target>...]
       python3 -I scripts/flow-direct.py changelog --repo <path> --rev <commit> --version <X.Y.Z> --date <YYYY-MM-DD>
                                                   [--item <name>] [--remote <name>]
       python3 -I scripts/flow-direct.py --help

<target>: custom, custom/pocs, custom/tools, or custom/pocs/<name> or custom/tools/<name> (a trailing / is fine). An
item of a type repository names its type, with the line "custom/<type>/<name>: an item of custom/<type>; the promotion
is of that repository: every item changed since its last tag" on stderr: the target is the type, never one item.
custom/<type>/<name> is a target of its own only as a legacy item repository (custom/<type> no repository yet).

targets     The targets given, one per line, in the order given, each once; with none, every repository of the kind
            present: custom/ (when it is a repository), each type repository, and each legacy item repository of a
            type that is not one repository, sorted. A target of another kind (a project of projects/) is a usage
            error (exit 2); one that is not found, a type that is no repository yet (scripts/init-repo.sh makes it,
            aiwp update brings an older workspace's POCs and tools into it), or an item that is no repository of its
            own in such a type, is refused (exit 1).
plan        Per target, read from <remote>/developer and <remote>/main (else the local branches) and its tags, one
            action:
  promote   custom/ or a legacy item repository: developer holds commits main lacks: a version commit
            "chore(release): <tag>" on the tip of developer, its CHANGELOG.md with Unreleased released as the final
            [X.Y.Z] - <date> (an empty Unreleased gets one "### Changed" entry per commit that enters, its subject,
            merges and the transition commits of the index left out, and the version is a patch; no CHANGELOG.md: one
            is made with those entries). X.Y.Z comes from the last final version (its tag, else the newest final
            section, else 0.0.0) bumped by the categories of Unreleased (scripts/flow-version.py next; a major only
            with --major <target>, the person's explicit request), and the tag keeps the repository's own format
            (default vX.Y.Z). Then main, developer and the annotated tag on that one commit, in one atomic push (one
            ref at a time on a remote with no atomic push).
            A type repository: every item at the tip of developer (scripts/type-repo.py items) is read on its own.
            Its base is its newest final tag <item>/<tag> developer holds, else the tip of main; it is changed when a
            commit of <base>..developer touches <item>/, or, with no tag yet, when <item>/CHANGELOG.md has entries
            under Unreleased (work brought in with no release). Each changed item gets its version as above from
            <item>/CHANGELOG.md (the subjects of the commits of <base>..developer that touch <item>/ for an empty
            Unreleased; a major only with --major custom/<type>/<item>), and its tag <item>/<tag>, its format the one
            its own tags use (default <item>/vX.Y.Z). One version commit "chore(release): <tag> <tag>..." (sorted by
            item), its only changes the <item>/CHANGELOG.md of each released item; then main, developer and one
            annotated tag per released item (its message "<item> <X.Y.Z>") in one atomic push. An item with no change
            gets no tag; the plan names each item it releases and each one it leaves out, with why.
  push      developer is at the version commit of <tag>(s), which main does not hold yet: main and the tags go on it.
  tag       developer and main are at the version commit, with a tag of it missing: the missing tags go on it.
  done      main is at the version commit, tagged whole: the remote holds the promotion whole; only the local refs
            follow.
  skip      nothing to promote (main already holds developer; a type repository: no item changed since its last tag,
            even when only its root files changed, which go with the next release); with --all, a repository with no
            developer too.
  stop      a target with no developer (it has not adopted the flow yet: aiwp update adopts it, creating developer
            from main, then /promote main <target>), with no main, with pending work (a change not committed in
            its checkout on developer, a commit of developer not pushed), main not in developer (no fast-forward),
            a tag on another commit, a candidate version commit, or a changelog it cannot release (of a type
            repository: the item named): the whole promotion stops before anything changes, naming it.
            --all lists every repository of the kind with skip in place of the stop of no developer (the listing of
            promote main --plan with no target). --tsv prints one line per target for scripts: path, action, tag
            (a type repository: its tags, comma separated), label (X.Y.Z; a type repository: <item>=<X.Y.Z>, comma
            separated), commit (promote: the tip of developer; push, tag, done: the version commit), main (the commit
            of main, or -) and why, tab separated.
--major     A target of this call (custom, a legacy item repository), or an item of a type target
            (custom/<type>/<item>): a bare type is a usage error naming its items, each released with its own version.
changelog   Prints the CHANGELOG.md of the version commit: the file as committed on <commit> (none: a new one), an
            Unreleased with no entries filled from the subjects of the commits of <commit> that main (<remote>/main,
            else the local main) lacks, released as [<X.Y.Z>] - <date> with an empty Unreleased on top. With --item
            <name>, the file <name>/CHANGELOG.md of a type repository, its entries from the subjects of the commits of
            <item base>..<commit> that touch <name>/ (the base as in plan). A leading BOM and the line ends are kept.

The version commit is recognized by its subject, "chore(release): <tag>", one parent and CHANGELOG.md as its only
change (scripts/flow-promote.py), and in a type repository by "chore(release): <item>/<tag>...", one parent and the
<item>/CHANGELOG.md of each tag as its only changes: a promotion that stopped goes on from it and never makes a second
one.

Exit codes: 0 printed; 1 the promotion stops (every reason printed), a target not found; 2 usage error.
Examples:
  python3 -I scripts/flow-direct.py plan custom/tools/log-viewer
  python3 -I scripts/flow-direct.py plan custom/pocs
  python3 -I scripts/flow-direct.py changelog --repo custom --rev 1a2b3c4 --version 1.3.0 --date 2026-12-08
  python3 -I scripts/flow-direct.py changelog --repo custom/pocs --rev 1a2b3c4 --item cache-test --version 1.1.0 \\
      --date 2026-12-08
"""

import collections
import datetime
import importlib.util
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def load_sibling(file_name):
    """Loads a script of this folder as a module (its name has a hyphen, so it cannot be imported)."""
    spec = importlib.util.spec_from_file_location(file_name[:-3].replace('-', '_'), os.path.join(HERE, file_name))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


fpr = load_sibling('flow-promote.py')
tr = load_sibling('type-repo.py')
fp, fv, gf = fpr.fp, fpr.fv, fpr.gf
Refused, Usage, Parser = gf.Refused, gf.Usage, gf.Parser
EXIT_OK, EXIT_REFUSED, EXIT_USAGE = gf.EXIT_OK, gf.EXIT_REFUSED, gf.EXIT_USAGE

KIND = 'custom'
SOURCE, DESTINATION = 'developer', 'main'
CHANGELOG = fpr.CHANGELOG
NEW_CHANGELOG = '# Changelog\n\n## [Unreleased]\n'
FOLDERS = ('pocs', 'tools')
TYPES = tuple(f'custom/{folder}' for folder in FOLDERS)
ITEM_NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]*')
RELEASE_TAGS = re.compile(r'chore\(release\): (\S+(?: \S+)*)')
# One item of a type repository in the plan: its name, base commit, whether it is released, its version and tag (or
# '-') and why.
ItemPlan = collections.namedtuple('ItemPlan', 'item base changed version tag reason')


# ----- the targets -----


def is_repo_root(path):
    """True when the folder is the root of a git repository of its own."""
    if not os.path.lexists(os.path.join(path, '.git')):
        return False
    code, out = gf.Git(path).run('rev-parse', '--show-toplevel')
    return code == 0 and os.path.realpath(out.strip()) == os.path.realpath(path)


def type_of(name):
    """The type repository a target names (custom/pocs or custom/tools: the type itself or an item of it), or None."""
    parts = name.split('/')
    kind = '/'.join(parts[:2])
    if kind in TYPES and (len(parts) == 2 or (len(parts) == 3 and ITEM_NAME.fullmatch(parts[2]))):
        return kind
    return None


def type_refusal(kind):
    """The refusal of a type that is no repository yet."""
    folder = kind.split('/')[1]
    return Refused(
        f'{kind} is not a repository yet: bash scripts/init-repo.sh --type {folder[:-1]} --name <name> makes it with '
        f"its first item, and aiwp update brings an older workspace's POCs and tools into it"
    )


def targets(root, names, flow=None):
    """The targets, as paths relative to the workspace root: the names given (each once, a trailing / left out; an item
    of a type repository named as its type, with a note on stderr), else every repository of the kind present. Raises
    Usage for a name of another kind, Refused for one not found or no repository."""
    flow = flow or gf.load_flow()
    if not names:
        found = ['custom'] if is_repo_root(os.path.join(root, 'custom')) else []
        for folder in FOLDERS:
            base = os.path.join(root, 'custom', folder)
            if is_repo_root(base):
                found.append(f'custom/{folder}')
                continue
            entries = sorted(os.listdir(base)) if os.path.isdir(base) else []
            for name in entries:
                path = f'custom/{folder}/{name}'
                if flow.kind_of(path) == KIND and not os.path.islink(os.path.join(root, path)):
                    if is_repo_root(os.path.join(root, path)):
                        found.append(path)
        return found
    out = []
    for given in names:
        name = given.strip().rstrip('/')
        if name.startswith('./'):
            name = name[2:]
        if flow.kind_of(name) != KIND:
            raise Usage(
                f'{given} is not a repository of custom/ (custom, custom/pocs, custom/tools, or an item '
                'custom/pocs/<name>, custom/tools/<name>)'
            )  # fmt: skip
        path = os.path.join(root, name)
        kind = type_of(name)
        if kind and is_repo_root(os.path.join(root, kind)):
            if name != kind:
                if not os.path.isdir(path):
                    raise Refused(f'not found: {name}')
                print(f'{name}: an item of {kind}; the promotion is of that repository: every item changed since its '
                      'last tag', file=sys.stderr)  # fmt: skip
                name = kind
        elif kind == name:
            raise type_refusal(kind)
        else:
            if not os.path.isdir(path):
                raise Refused(f'not found: {name}')
            if not is_repo_root(path):
                raise Refused(f'{name} is not a repository of its own yet: bash scripts/custom-repos.sh apply {name}')
        if name not in out:
            out.append(name)
    return out


# ----- the changelog -----


def to_release(text, version, date):
    """The changelog with Unreleased released as the final [version] - date and an empty Unreleased on top; returns
    (text, note). Already done (the final section exists and Unreleased is empty): the text, normalized."""
    fv.check_date(date)
    parsed = fv.parse_version(version)
    if not parsed:
        raise Usage(f'--version must be X.Y.Z, not {version}')
    log = fv.Changelog(text)
    unreleased = log.unreleased()
    entries = fv.categories(log.body(unreleased)) if unreleased else []
    if log.find('final', version=parsed):
        if entries:
            raise Refused(f'[{version}] is already a section of the changelog: a new publication gets a new version')
        return fv.rewrite(log), f'already done: [{version}] exists and Unreleased is empty'
    if not entries:
        raise Refused('nothing to release: the Unreleased section has no entries')
    nl = log.newline
    new = [fv.heading(version, date, nl)] + log.body(unreleased)
    if new[-1].strip():
        new.append(nl)
    return fv.rewrite(log, {log.sections.index(unreleased)}, new), f'Unreleased released as [{version}]'


def has_remote(reader, remote):
    """True when the repository has the remote."""
    return bool(remote) and reader.run('remote', 'get-url', remote)[0] == 0


def release_text(reader, repo, rev, base, version, date, item=None):
    """The CHANGELOG.md of the version commit on rev (of an item of a type repository: <item>/CHANGELOG.md): the
    committed file (none: a new one), an empty Unreleased filled from the subjects of the commits of base..rev (of an
    item: those touching <item>/), released as the final version."""
    text = fpr.read_blob(repo, rev, f'{item}/{CHANGELOG}' if item else CHANGELOG)
    if text is None:
        text = NEW_CHANGELOG
    if not fpr.has_entries(text):
        text = fpr.with_entries(text, fpr.commit_subjects(reader, rev, base, (f'{item}/',) if item else ()))
    return to_release(text, version, date)[0]


def next_version(reader, fmt, text, span, date, major, paths=()):
    """The proposal (flow-version.py propose) of the next final version of a changelog text, and the number of entries
    an empty Unreleased took from the subjects of the commits of span, a (tip, base) (touching paths when given): a
    patch then, unless major. Raises Refused when the changelog cannot release."""
    explicit, generated = None, 0
    if not fpr.has_entries(text):
        subjects = fpr.commit_subjects(reader, span[0], span[1], paths)
        text, generated = fpr.with_entries(text, subjects), len(subjects)
        if not major:
            last, _ = fv.last_final_version(fmt, fv.Changelog(text))
            explicit = fv.show_version(fv.bump(last, 'patch'))
    proposal = fv.propose(text, fmt, explicit, major)
    to_release(text, proposal['version'], date)
    return proposal, generated


def version_reason(proposal, generated, major):
    """Why the version is what it is: the bump of its entries, or the entries taken from the commit subjects."""
    if not generated:
        return proposal['reason'] + (f'; {proposal["note"]}' if proposal['note'] else '')
    return (
        f'Unreleased had no entries: {generated} entry(ies) from the commit subjects under ### '
        f'{fpr.GENERATED}' + ('; major (--major)' if major else f', a patch: {proposal["version"]}')
    ) + (f'; {proposal["note"]}' if proposal['note'] else '')  # fmt: skip


# ----- the items of a type repository -----


def item_format(names, item, versions):
    """The version Format of an item of a type repository: its tags <item>/<tag>, read without "<item>/"."""
    lead = f'{item}/'
    return fv.tag_format([n[len(lead) :] for n in names if n.startswith(lead)], versions)


def item_base(reader, fmt, item, tip, main):
    """The (commit, tag) the changes of an item are counted from: its newest final tag <item>/<tag> tip holds, else
    (main, None)."""
    held = [t for t in fmt.tags if not t.candidate and reader.is_ancestor(f'refs/tags/{item}/{t.name}', tip)]
    if not held:
        return main, None
    name = f'{item}/{max(held, key=fv.Tag.key).name}'
    return reader.commit(f'refs/tags/{name}'), name


def type_release_tags(reader, sha):
    """The tags a version commit of a type repository names ("chore(release): <item>/<tag> ...", one tag per item, one
    parent, its only changes the <item>/CHANGELOG.md of each tag's item), or None for any other commit."""
    match = RELEASE_TAGS.fullmatch(reader.read('log', '-1', '--format=%s', sha).strip())
    if not match:
        return None
    tags = match[1].split(' ')
    parts = [tag.partition('/') for tag in tags]
    items = [item for item, _, _ in parts]
    if len(set(items)) != len(items):
        return None
    if not all(slash and ITEM_NAME.fullmatch(item) and fv.parse_tag(rest) for item, slash, rest in parts):
        return None
    if len(reader.read('rev-list', '--parents', '-n', '1', sha).split()) != 2:
        return None
    files = sorted(reader.read('diff-tree', '--no-commit-id', '--name-only', '-r', sha).split())
    return tags if files == sorted(f'{item}/{CHANGELOG}' for item in items) else None


# ----- the plan -----


def row(path, action, why, tag='-', label='-', sha='-', main='-', **extra):
    """One target of the plan as a dict; extra: of a type repository, its items (ItemPlan) and its commits count."""
    return {'path': path, 'action': action, 'tag': tag, 'label': label, 'sha': sha, 'main': main, 'why': why, **extra}


class DirectPlan:
    """The action of one target, from its state."""

    def __init__(self, root, path, remote, versions):
        """Reads the repository: its format, developer and main."""
        self.path = path
        self.repo = os.path.join(root, path)
        self.reader = fp.ProjectReader(self.repo)
        self.remote = remote if has_remote(self.reader, remote) else ''
        self.fmt = fv.tag_format(self.reader.tags(), versions)
        found = (
            gf.permanent_tip(self.reader, self.remote, SOURCE),
            gf.permanent_tip(self.reader, self.remote, DESTINATION),
        )
        self.dev, self.main = (f[1] if f else None for f in found)

    def make(self, action, why, **fields):
        """A row of this target."""
        return row(self.path, action, why, main=self.main or '-', **fields)

    def pending(self):
        """The pending work on developer: changes not committed (its checkout on developer), commits not pushed."""
        checkout = self.reader.head_branch()
        if self.remote:
            return fp.pending_of(self.reader, self.remote, SOURCE, checkout)
        return [f'change not committed: {line}' for line in self.reader.changes()] if checkout == SOURCE else []

    def plan(self, date, major=False, listing=False):
        """The row of the target."""
        stopped = self.checks(listing)
        if stopped:
            return stopped
        tag = fpr.release_tag(self.reader, self.dev)
        if tag:
            return self.published(tag)
        if self.main == self.dev:
            return self.make('skip', f'nothing to promote: {DESTINATION} already holds {SOURCE}')
        return self.promote(date, major)

    def checks(self, listing):
        """The row that stops the target (with listing, skips one with no developer) before any version: no
        developer, no main, pending work, main not in developer; None when it goes on."""
        if not self.dev:
            why = (
                f'no {SOURCE}: {self.path} has not adopted the git flow yet; aiwp update adopts it (it creates '
                f'{SOURCE} from {DESTINATION}), then /promote main {self.path}'
            )
            return self.make('skip' if listing else 'stop', why)
        if not self.main:
            return self.make('stop', f'no {DESTINATION}: tell the human')
        pending = self.pending()
        if pending:
            return self.make('stop', 'pending work: ' + '; '.join(pending))
        if not self.reader.is_ancestor(self.main, self.dev):
            return self.make(
                'stop', f'{DESTINATION} is not in {SOURCE}: {DESTINATION} cannot fast-forward (a commit made on '
                f'{DESTINATION} outside the flow?); tell the human',
            )  # fmt: skip
        return None

    def published(self, tag):
        """The row of a developer at a version commit: push, tag, done, or stop."""
        fields = {'tag': tag, 'label': fpr.label_of(tag), 'sha': self.dev}
        parsed = fv.parse_tag(tag)
        if not parsed or parsed.candidate:
            why = f'{SOURCE} is at the version commit of {tag}, no final version'
            return self.make('stop', f'{why}: a repository of custom/ has no candidate; tell the human', **fields)
        at = self.reader.commit(f'refs/tags/{tag}')
        if at and at != self.dev:
            return self.make('stop', f'{tag} exists on another commit ({at[:12]}): a tag is never moved', **fields)
        if self.main != self.dev:
            return self.make('push', f'the version commit of {tag} is on {SOURCE}, not on {DESTINATION} yet', **fields)
        if not at:
            why = f'{SOURCE} and {DESTINATION} are at the version commit of {tag}, untagged'
            return self.make('tag', why, **fields)
        return self.make('done', f'{DESTINATION} is at the version commit of {tag}, tagged', **fields)

    def promote(self, date, major):
        """The promote row: the next final version, checked against the changelog of developer."""
        text = fpr.read_blob(self.repo, self.dev, CHANGELOG)
        made = text is None
        text = NEW_CHANGELOG if made else text
        count = self.reader.count(self.dev, self.main)
        try:
            proposal, generated = next_version(self.reader, self.fmt, text, (self.dev, self.main), date, major)
        except Refused as error:
            return self.make('stop', f'{error} (on {SOURCE}, {count} commit(s) to promote)')
        why = f'{count} commit(s); {version_reason(proposal, generated, major)}'
        if made:
            why += f'; no {CHANGELOG} on {SOURCE}: the version commit adds one'
        return self.make('promote', why, tag=proposal['final_tag'], label=proposal['version'], sha=self.dev)


class TypePlan(DirectPlan):
    """The action of a type repository (custom/pocs, custom/tools): one version commit releasing every item changed
    since its last tag, each with its own version and its tag <item>/<tag>."""

    def __init__(self, root, path, remote, versions):
        """Reads the repository (DirectPlan) and keeps its tag names and the flow's versions table."""
        super().__init__(root, path, remote, versions)
        self.versions, self.names = versions, self.reader.tags()

    def items(self):
        """The items at the tip of developer (scripts/type-repo.py items), or none with no developer."""
        if not self.dev:
            return []
        try:
            return tr.items(self.repo, self.dev)
        except tr.Refused as error:
            raise Refused(f'{self.path}: {error}') from error

    def plan(self, date, major=(), listing=False):
        """The row of the type; major: the items given --major."""
        stopped = self.checks(listing)
        if stopped:
            return stopped
        tags = type_release_tags(self.reader, self.dev)
        if tags:
            return self.published(tags)
        try:
            found = [self.item(name, date, name in major) for name in self.items()]
        except Refused as error:
            return self.make('stop', str(error))
        for i in found:
            if i.item in major and not i.changed:
                print(f'--major {self.path}/{i.item}: {i.reason}, no version: --major not used', file=sys.stderr)
        released = [i for i in found if i.changed]
        left = [i.item for i in found if not i.changed]
        count = self.reader.count(self.dev, self.main)
        extra = {'items': found, 'commits': count}
        if not released:
            return self.make('skip', 'nothing to release: no item changed since its last tag', **extra)
        why = f'{count} commit(s); {len(released)} item(s): {", ".join(i.item for i in released)}'
        why += f'; left out: {", ".join(left)}' if left else ''
        tag = ','.join(i.tag for i in released)
        label = ','.join(f'{i.item}={i.version}' for i in released)
        return self.make('promote', why, tag=tag, label=label, sha=self.dev, **extra)

    def item(self, name, date, major):
        """The ItemPlan of one item: changed since its base (or untagged with Unreleased entries), its version and tag;
        raises Refused naming the item when its changelog cannot release."""
        fmt = item_format(self.names, name, self.versions)
        base, last = item_base(self.reader, fmt, name, self.dev, self.main)
        count = self.reader.count(self.dev, base, paths=(f'{name}/',))
        text = fpr.read_blob(self.repo, self.dev, f'{name}/{CHANGELOG}')
        made = text is None
        text = NEW_CHANGELOG if made else text
        if not count:
            if last:
                return ItemPlan(name, base, False, '-', '-', f'no change since {last}')
            if not fpr.has_entries(text):
                why = f'no tag yet, no commit after {DESTINATION} and no entry under Unreleased'
                return ItemPlan(name, base, False, '-', '-', why)
        try:
            proposal, generated = next_version(self.reader, fmt, text, (self.dev, base), date, major, (f'{name}/',))
        except Refused as error:
            raise Refused(f'{name}: {error} ({name}/{CHANGELOG} on {SOURCE})') from error
        if count:
            since = f'{count} commit(s) ' + (f'since {last}' if last else f'after {DESTINATION}, no tag yet')
        else:
            since = f'no tag yet and no commit after {DESTINATION}, but entries under Unreleased'
        why = f'{since}; {version_reason(proposal, generated, major)}'
        if made:
            why += f'; no {name}/{CHANGELOG}: the version commit adds one'
        return ItemPlan(name, base, True, proposal['version'], f'{name}/{proposal["final_tag"]}', why)

    def published(self, tags):
        """The row of a developer at a version commit of the type: push, tag, done, or stop."""
        labels = [f'{tag.partition("/")[0]}={fpr.label_of(tag.partition("/")[2])}' for tag in tags]
        fields = {'tag': ','.join(tags), 'label': ','.join(labels), 'sha': self.dev}
        shown = ' '.join(tags)
        for tag in tags:
            if fv.parse_tag(tag.partition('/')[2]).candidate:
                why = f'{SOURCE} is at the version commit of {tag}, no final version'
                return self.make('stop', f'{why}: a repository of custom/ has no candidate; tell the human', **fields)
            at = self.reader.commit(f'refs/tags/{tag}')
            if at and at != self.dev:
                return self.make('stop', f'{tag} exists on another commit ({at[:12]}): a tag is never moved', **fields)
        if self.main != self.dev:
            why = f'the version commit of {shown} is on {SOURCE}, not on {DESTINATION} yet'
            return self.make('push', why, **fields)
        missing = [tag for tag in tags if not self.reader.commit(f'refs/tags/{tag}')]
        if missing:
            why = f'{SOURCE} and {DESTINATION} are at the version commit of {shown}, {" ".join(missing)} untagged'
            return self.make('tag', why, **fields)
        return self.make('done', f'{DESTINATION} is at the version commit of {shown}, tagged', **fields)


def majors_of(plans, majors):
    """{target: the items given --major (a type repository) or True (a repository)} from the --major names; raises
    Usage for a bare type (naming its items), an item its type does not hold, or a name of no target of the call."""
    wanted, unknown = {}, []
    for given in majors:
        name = given.strip().rstrip('/')
        kind = type_of(name)
        if kind in plans and isinstance(plans[kind], TypePlan):
            names = plans[kind].items()
            if name == kind:
                raise Usage(f'--major {name}: each item of a type repository has its own version: name the item, '
                            f'--major {name}/<item> ({", ".join(names) or "no item"})')  # fmt: skip
            item = name.split('/')[2]
            if item not in names:
                raise Usage(f'--major {name}: {item} is not an item of {kind} on {SOURCE} ({", ".join(names)})')
            wanted.setdefault(kind, set()).add(item)
        elif name in plans:
            wanted[name] = True
        else:
            unknown.append(name)
    if unknown:
        raise Usage(f'--major names a target of this promotion, not {", ".join(sorted(set(unknown)))}')
    return wanted


def plan(root, names, remote='origin', date=None, majors=(), listing=False):
    """The plan as a dict: the rows of the targets, in order, and the reasons it stops."""
    date = date or datetime.date.today().isoformat()
    flow = gf.load_flow()
    chosen = targets(root, names, flow)
    plans = {
        path: (TypePlan if path in TYPES else DirectPlan)(root, path, remote, flow.versions) for path in chosen
    }  # fmt: skip
    wanted = majors_of(plans, majors)
    rows = []
    for path in chosen:
        major = wanted.get(path, set()) if path in TYPES else bool(wanted.get(path))
        rows.append(plans[path].plan(date, major, listing))
    stop = [f'{r["path"]}: {r["why"]}' for r in rows if r['action'] == 'stop']
    return {'rows': rows, 'stop': stop}


def item_lines(r):
    """The lines of the items of a type repository row: each released with its tag, each left out with why."""
    lines = [f'  {i.item}: {i.tag} ({i.reason})' for i in r.get('items', ()) if i.changed]
    return lines + [f'  left out: {i.item} ({i.reason})' for i in r.get('items', ()) if not i.changed]


def readable(result):
    """The plan as lines for the person."""
    lines = [f'route: {SOURCE} -> {DESTINATION} (the kind {KIND}: no qa, no candidate, final tags)']
    for r in result['rows']:
        if r['action'] == 'promote' and 'items' in r:
            released = sum(1 for i in r['items'] if i.changed)
            head = f'{r["path"]}: promote {released} item(s) from {SOURCE} at {r["sha"][:12]}: {r["commits"]} commit(s)'
            lines += [head] + item_lines(r)
            lines.append(f'  difference to {DESTINATION}: {r["main"][:12]}..{r["sha"][:12]}')
        elif r['action'] == 'promote':
            lines.append(f'{r["path"]}: promote {r["tag"]} from {SOURCE} at {r["sha"][:12]}: {r["why"]}')
            lines.append(f'  difference to {DESTINATION}: {r["main"][:12]}..{r["sha"][:12]}')
        elif r['action'] in ('push', 'tag', 'done'):
            lines.append(f'{r["path"]}: {r["action"]} {r["tag"].replace(",", " ")}: {r["why"]}')
        elif r['action'] == 'skip':
            lines += [f'{r["path"]}: left out ({r["why"]})'] + item_lines(r)
        else:
            lines.append(f'{r["path"]}: STOP: {r["why"]}')
    if not result['rows']:
        lines.append('no repository of custom/ (custom, custom/pocs, custom/tools, a POC or tool of its own)')
    return lines


def tsv(result):
    """The plan as tab-separated lines for scripts."""
    keys = ('path', 'action', 'tag', 'label', 'sha', 'main', 'why')
    return ['\t'.join(str(r[k]) for k in keys) for r in result['rows']]


# ----- the commands -----


def cmd_targets(args):
    """Prints the targets; returns the exit code."""
    found = targets(os.path.abspath(args.root), args.targets)
    if found:
        print('\n'.join(found))
    return EXIT_OK


def cmd_plan(args):
    """Prints the plan; returns the exit code."""
    if args.date:
        fv.check_date(args.date)
    if not args.targets and not args.all:
        raise Usage('plan needs the targets, or --all')
    result = plan(os.path.abspath(args.root), args.targets, args.remote, args.date, args.major, args.all)
    print('\n'.join(tsv(result) if args.tsv else readable(result)))
    if args.tsv and result['stop']:
        print('\n'.join(f'stop: {item}' for item in result['stop']), file=sys.stderr)
    return EXIT_REFUSED if result['stop'] else EXIT_OK


def cmd_changelog(args):
    """Prints the CHANGELOG.md of a version commit; returns the exit code."""
    reader = fp.ProjectReader(args.repo)
    remote = args.remote if has_remote(reader, args.remote) else ''
    found = gf.permanent_tip(reader, remote, DESTINATION)
    base = found[1] if found else None
    if args.item is not None:
        if not ITEM_NAME.fullmatch(args.item):
            raise Usage(f'--item names one folder of a type repository, not {args.item}')
        fmt = item_format(reader.tags(), args.item, gf.load_flow().versions)
        base = item_base(reader, fmt, args.item, args.rev, base)[0]
    fv.write_text(release_text(reader, args.repo, args.rev, base, args.version, args.date, args.item))
    return EXIT_OK


def parse_args(argv):
    """The parsed command line."""
    parser = Parser(prog='flow-direct.py', add_help=False)
    sub = parser.add_subparsers(dest='command')
    sub.required = True
    one = sub.add_parser('targets', add_help=False)
    one.add_argument('--root', default=os.path.dirname(HERE))
    one.add_argument('targets', nargs='*')
    two = sub.add_parser('plan', add_help=False)
    two.add_argument('--root', default=os.path.dirname(HERE))
    two.add_argument('--remote', default='origin')
    two.add_argument('--date')
    two.add_argument('--major', action='append', default=[])
    two.add_argument('--all', action='store_true')
    two.add_argument('--tsv', action='store_true')
    two.add_argument('targets', nargs='*')
    three = sub.add_parser('changelog', add_help=False)
    three.add_argument('--repo', required=True)
    three.add_argument('--rev', required=True)
    three.add_argument('--version', required=True)
    three.add_argument('--date', required=True)
    three.add_argument('--item')
    three.add_argument('--remote', default='origin')
    return parser.parse_args(argv)


COMMANDS = {'targets': cmd_targets, 'plan': cmd_plan, 'changelog': cmd_changelog}


def main(argv=None):
    """Runs a command; returns the exit code."""
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] in ('--help', '-h') or '--help' in argv[1:]:
        print(__doc__, file=sys.stdout if argv else sys.stderr)
        return EXIT_OK if argv else EXIT_USAGE
    try:
        args = parse_args(argv)
        return COMMANDS[args.command](args)
    except Usage as error:
        print(f'error: {error}', file=sys.stderr)
        return EXIT_USAGE
    except Refused as error:
        print(f'refused: {error}', file=sys.stderr)
        return EXIT_REFUSED


if __name__ == '__main__':
    sys.exit(main())
