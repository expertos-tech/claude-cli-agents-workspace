"""The promotion of a repository of the kind custom of the git flow (scripts/git-flow.json "kinds": custom/ itself, and
each POC custom/pocs/<name> and tool custom/tools/<name> that is a repository of its own), straight from developer to
main by /promote main <target>: no qa, no candidate, a final tag. Computed and never written: the targets, the plan of
each, read from the state of its remote the caller fetched, and the CHANGELOG.md of its version commit. Read only: no
fetch, no git that writes; scripts/lib/flow-direct.sh (through scripts/aiwp-flow.sh promote main) writes and pushes.

Usage: python3 -I scripts/flow-direct.py targets [--root <workspace>] [<target>...]
       python3 -I scripts/flow-direct.py plan [--root <workspace>] [--remote <name>] [--date <YYYY-MM-DD>]
                                              [--major <target>]... [--all] [--tsv] [<target>...]
       python3 -I scripts/flow-direct.py changelog --repo <path> --rev <commit> --version <X.Y.Z> --date <YYYY-MM-DD>
                                                   [--remote <name>]
       python3 -I scripts/flow-direct.py --help

<target>: custom, custom/pocs/<name> or custom/tools/<name> (a trailing / is fine), a repository of its own.

targets     The targets given, one per line, in the order given, each once; with none, every repository of the kind
            present: custom/ (when it is a repository) and each POC and tool that is a repository of its own, sorted.
            A target of another kind (a project of projects/) is a usage error (exit 2); one that is not found, or not
            a repository of its own yet (bash scripts/custom-repos.sh apply), is refused (exit 1).
plan        Per target, read from <remote>/developer and <remote>/main (else the local branches) and its tags, one
            action:
  promote   developer holds commits main lacks: a version commit "chore(release): <tag>" on the tip of developer, its
            CHANGELOG.md with Unreleased released as the final [X.Y.Z] - <date> (an empty Unreleased gets one
            "### Changed" entry per commit that enters, its subject, merges and the transition commits of the index
            left out, and the version is a patch; no CHANGELOG.md: one is made with those entries). X.Y.Z comes from
            the last final version (its tag, else the newest final section, else 0.0.0) bumped by the categories of
            Unreleased (scripts/flow-version.py next; a major only with --major <target>, the person's explicit
            request), and the tag keeps the repository's own format (default vX.Y.Z). Then main, developer and the
            annotated tag on that one commit, in one atomic push (one ref at a time on a remote with no atomic push).
  push      developer is at the version commit of <tag>, which main does not hold yet: main and the tag go on it.
  tag       developer and main are at the version commit of <tag>, with no such tag yet: the tag goes on it.
  done      main is at the version commit of <tag>, tagged: the remote holds the promotion whole; only the local
            refs follow.
  skip      nothing to promote (main already holds developer); with --all, a repository with no developer too.
  stop      a target with no developer (it has not adopted the flow yet: aiwp update adopts it, creating developer
            from main, then /promote main <target>), with no main, with pending work (a change not committed in
            its checkout on developer, a commit of developer not pushed), main not in developer (no fast-forward),
            a tag on another commit, a candidate version commit, or a changelog it cannot release: the whole
            promotion stops before anything changes, naming it.
            --all lists every repository of the kind with skip in place of the stop of no developer (the listing of
            promote main --plan with no target). --tsv prints one line per target for scripts: path, action, tag,
            label (X.Y.Z), commit (promote: the tip of developer; push, tag, done: the version commit), main (the
            commit of main, or -) and why, tab separated.
changelog   Prints the CHANGELOG.md of the version commit: the file as committed on <commit> (none: a new one), an
            Unreleased with no entries filled from the subjects of the commits of <commit> that main (<remote>/main,
            else the local main) lacks, released as [<X.Y.Z>] - <date> with an empty Unreleased on top. A leading BOM
            and the line ends are kept.

The version commit is recognized by its subject, "chore(release): <tag>", one parent and CHANGELOG.md as its only
change (scripts/flow-promote.py): a promotion that stopped goes on from it and never makes a second one.

Exit codes: 0 printed; 1 the promotion stops (every reason printed), a target not found; 2 usage error.
Examples:
  python3 -I scripts/flow-direct.py plan custom/tools/log-viewer
  python3 -I scripts/flow-direct.py changelog --repo custom --rev 1a2b3c4 --version 1.3.0 --date 2026-12-08
"""

import datetime
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def load_sibling(file_name):
    """Loads a script of this folder as a module (its name has a hyphen, so it cannot be imported)."""
    spec = importlib.util.spec_from_file_location(file_name[:-3].replace('-', '_'), os.path.join(HERE, file_name))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


fpr = load_sibling('flow-promote.py')
fp, fv, gf = fpr.fp, fpr.fv, fpr.gf
Refused, Usage, Parser = gf.Refused, gf.Usage, gf.Parser
EXIT_OK, EXIT_REFUSED, EXIT_USAGE = gf.EXIT_OK, gf.EXIT_REFUSED, gf.EXIT_USAGE

KIND = 'custom'
SOURCE, DESTINATION = 'developer', 'main'
CHANGELOG = fpr.CHANGELOG
NEW_CHANGELOG = '# Changelog\n\n## [Unreleased]\n'
FOLDERS = ('pocs', 'tools')


# ----- the targets -----


def is_repo_root(path):
    """True when the folder is the root of a git repository of its own."""
    if not os.path.lexists(os.path.join(path, '.git')):
        return False
    code, out = gf.Git(path).run('rev-parse', '--show-toplevel')
    return code == 0 and os.path.realpath(out.strip()) == os.path.realpath(path)


def targets(root, names, flow=None):
    """The targets, as paths relative to the workspace root: the names given (each once, a trailing / left out), else
    every repository of the kind present. Raises Usage for a name of another kind, Refused for one not found."""
    flow = flow or gf.load_flow()
    if not names:
        found = ['custom'] if is_repo_root(os.path.join(root, 'custom')) else []
        for folder in FOLDERS:
            base = os.path.join(root, 'custom', folder)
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
            raise Usage(f'{given} is not a repository of custom/ (custom, custom/pocs/<name>, custom/tools/<name>)')
        path = os.path.join(root, name)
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


def release_text(reader, repo, rev, main, version, date):
    """The CHANGELOG.md of the version commit on rev: the committed file (none: a new one), an empty Unreleased
    filled from the subjects of the commits main lacks, released as the final version."""
    text = fpr.read_blob(repo, rev, CHANGELOG)
    if text is None:
        text = NEW_CHANGELOG
    if not fpr.has_entries(text):
        text = fpr.with_entries(text, fpr.commit_subjects(reader, rev, main))
    return to_release(text, version, date)[0]


# ----- the plan -----


def row(path, action, why, tag='-', label='-', sha='-', main='-'):
    """One target of the plan as a dict."""
    return {'path': path, 'action': action, 'tag': tag, 'label': label, 'sha': sha, 'main': main, 'why': why}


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
        tag = fpr.release_tag(self.reader, self.dev)
        if tag:
            return self.published(tag)
        if self.main == self.dev:
            return self.make('skip', f'nothing to promote: {DESTINATION} already holds {SOURCE}')
        return self.promote(date, major)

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
        explicit, generated = None, 0
        try:
            if not fpr.has_entries(text):
                subjects = fpr.commit_subjects(self.reader, self.dev, self.main)
                text, generated = fpr.with_entries(text, subjects), len(subjects)
                if not major:
                    base, _ = fv.last_final_version(self.fmt, fv.Changelog(text))
                    explicit = fv.show_version(fv.bump(base, 'patch'))
            proposal = fv.propose(text, self.fmt, explicit, major)
            to_release(text, proposal['version'], date)
        except Refused as error:
            return self.make('stop', f'{error} (on {SOURCE}, {count} commit(s) to promote)')
        reason = proposal['reason']
        if generated:
            reason = (
                f'Unreleased had no entries: {generated} entry(ies) from the commit subjects under ### '
                f'{fpr.GENERATED}' + ('; major (--major)' if major else f', a patch: {proposal["version"]}')
            )  # fmt: skip
        why = f'{count} commit(s); {reason}' + (f'; {proposal["note"]}' if proposal['note'] else '')
        if made:
            why += f'; no {CHANGELOG} on {SOURCE}: the version commit adds one'
        return self.make('promote', why, tag=proposal['final_tag'], label=proposal['version'], sha=self.dev)


def plan(root, names, remote='origin', date=None, majors=(), listing=False):
    """The plan as a dict: the rows of the targets, in order, and the reasons it stops."""
    date = date or datetime.date.today().isoformat()
    flow = gf.load_flow()
    chosen = targets(root, names, flow)
    wanted = {name.strip().rstrip('/') for name in majors}
    unknown = sorted(wanted - set(chosen))
    if unknown:
        raise Usage(f'--major names a target of this promotion, not {", ".join(unknown)}')
    rows = [DirectPlan(root, path, remote, flow.versions).plan(date, path in wanted, listing) for path in chosen]
    stop = [f'{r["path"]}: {r["why"]}' for r in rows if r['action'] == 'stop']
    return {'rows': rows, 'stop': stop}


def readable(result):
    """The plan as lines for the person."""
    lines = [f'route: {SOURCE} -> {DESTINATION} (the kind {KIND}: no qa, no candidate, a final tag)']
    for r in result['rows']:
        if r['action'] == 'promote':
            lines.append(f'{r["path"]}: promote {r["tag"]} from {SOURCE} at {r["sha"][:12]}: {r["why"]}')
            lines.append(f'  difference to {DESTINATION}: {r["main"][:12]}..{r["sha"][:12]}')
        elif r['action'] in ('push', 'tag', 'done'):
            lines.append(f'{r["path"]}: {r["action"]} {r["tag"]}: {r["why"]}')
        elif r['action'] == 'skip':
            lines.append(f'{r["path"]}: left out ({r["why"]})')
        else:
            lines.append(f'{r["path"]}: STOP: {r["why"]}')
    if not result['rows']:
        lines.append('no repository of custom/ (custom, custom/pocs/<name>, custom/tools/<name>)')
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
    fv.write_text(release_text(reader, args.repo, args.rev, found[1] if found else None, args.version, args.date))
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
