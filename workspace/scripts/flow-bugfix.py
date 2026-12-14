"""The fixes of qa and main of the git flow (/bugfix), computed and never written: the order of the repos of a fix,
the version a fix publishes, the CHANGELOG.md of its version commit, and the CHANGELOG.md of each step of its way
down. Read only: no fetch, no git that writes; scripts/aiwp-flow.sh bugfix (lib/flow-bugfix.sh, lib/flow-down.sh)
runs it, then writes, tests, pushes and tags.

Usage: python3 -I scripts/flow-bugfix.py order [--root <workspace>] <repo path>...
       python3 -I scripts/flow-bugfix.py version --repo <path> --rev <commit> --target qa|main [--remote <name>]
       python3 -I scripts/flow-bugfix.py changelog --repo <path> --rev <commit> --target qa|main --label <label>
                                                   --date <YYYY-MM-DD>
       python3 -I scripts/flow-bugfix.py down-changelog <changelog of the destination> <changelog of the fix>
       python3 -I scripts/flow-bugfix.py --help

order           The repos of one fix (projects/<path>, the repos of its clones), in the order they are published:
                dependencies first, by the graph of scripts/flow-deps.py (an edge through a repo outside the fix
                counts too), ties by path (BR-25 of git-flow: an application, a library, an SDK fixed as one unit).
version         The version the fix of a repo publishes, from the CHANGELOG.md of the commit the gate judged (its
                Unreleased must hold the fix's entries) and the version tags of the repository (read locally: the
                caller fetches them first). qa: the next candidate (scripts/flow-version.py next: rc.N+1 of the cycle
                in QA, renamed in place; with none, a new X.Y.Z-rc.1 by the categories of the entries); the previous
                homologation of that version no longer holds (BR-23). main: the patch X.Y.(Z+1) of the newest final
                version main holds, which must be the newest final version of the repository; a version already used
                by a tag (a candidate of that patch in qa) stops: the human decides. Never a major (W-4). Prints
                "<tag><TAB><label><TAB><candidate|final><TAB><why>".
changelog       Prints the CHANGELOG.md of the version commit: qa, Unreleased released as the candidate (the open cycle
                renamed in place); main, Unreleased released as "## [<label>] - <date>". Already done (the section
                exists and Unreleased is empty): the text, normalized. A leading BOM and the line ends are kept. The
                version commit changes CHANGELOG.md only: a reference of one repo of the fix to another one's new
                version is written by the fix itself, in its clone (the versions are those of "version").
down-changelog  Prints the CHANGELOG.md of a step of the way down (BR-24): the destination's file, with every version
                section of the fix's file it lacks (the published fix) put in version order, below the newer ones
                (the fix's entries before the newer ones), and a candidate section of the same X.Y.Z with a lower
                number (the cycle in QA a qa fix renamed in place) replaced by the fix's. Its Unreleased and its own
                sections stay as they are: the development version never goes back.

Exit codes: 0 printed; 1 refused (nothing to release, a version already used, a version that goes back, a repo
outside projects/, a git that fails); 2 usage error.
Examples:
  python3 -I scripts/flow-bugfix.py order projects/acme/billing-api projects/billing-sdk
  python3 -I scripts/flow-bugfix.py version --repo projects/billing-sdk --rev 1a2b3c4 --target main
"""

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


fpm = load_sibling('flow-promote.py')
fd, fv, gf = fpm.fd, fpm.fv, fpm.gf
Refused, Usage, Parser = gf.Refused, gf.Usage, gf.Parser
EXIT_OK, EXIT_REFUSED, EXIT_USAGE = gf.EXIT_OK, gf.EXIT_REFUSED, gf.EXIT_USAGE

CHANGELOG = 'CHANGELOG.md'
NO_ENTRY = (
    'the fix has no entry in the Unreleased section of CHANGELOG.md: write it (### Fixed) in the clone, commit, and '
    'run the gate again'
)


# ----- the order -----


def order(root, paths):
    """The repos of a fix in publication order: dependencies first (reachable through any repo), ties by path."""
    graph, _, repos = fd.build_graph(root)
    unknown = sorted(set(paths) - set(repos))
    if unknown:
        raise Refused(f'not a repo of projects/: {", ".join(unknown)}')
    unit = sorted(set(paths))
    edges = {path: reachable(graph, path) & set(unit) for path in unit}
    return fd.topological(unit, edges)


def reachable(graph, start):
    """Every repo start depends on, directly or not."""
    seen, todo = set(), list(graph.get(start, {}))
    while todo:
        repo = todo.pop()
        if repo not in seen:
            seen.add(repo)
            todo.extend(graph.get(repo, {}))
    seen.discard(start)
    return seen


# ----- the version -----


def changelog_of(repo, rev):
    """The CHANGELOG.md of a commit; raises Refused when it has none."""
    text = fpm.read_blob(repo, rev, CHANGELOG)
    if text is None:
        raise Refused(f'no {CHANGELOG} on {rev[:12]} of {repo}: {NO_ENTRY}')
    return text


def entries(text):
    """The categories of the Unreleased section of a changelog text."""
    log = fv.Changelog(text)
    section = log.unreleased()
    return fv.categories(log.body(section)) if section else []


def version(reader, fmt, text, target, remote='origin'):
    """The (tag, label, kind, why) of the version a fix of target publishes."""
    if not entries(text):
        raise Refused(NO_ENTRY)
    if target == 'qa':
        found = fv.propose(text, fmt)
        return found['candidate_tag'], found['candidate_label'], 'candidate', found['reason']
    tip = gf.permanent_tip(reader, remote, 'main')
    if not tip:
        raise Refused('the repository has no main: a production fix starts from the last version of main')
    held = [t for t in fmt.tags if not t.candidate and reader.is_ancestor(f'refs/tags/{t.name}', tip[1])]
    if not held:
        raise Refused('main holds no final version tag: a production fix publishes a patch of the version in '
                      'production; tell the human')  # fmt: skip
    last = max(held, key=fv.Tag.key)
    newest = fmt.last(False)
    if newest and newest.version > last.version:
        raise Refused(f'{newest.name} is newer than {last.name}, the last version main holds: a patch of main would '
                      'go back; tell the human')  # fmt: skip
    patch = fv.bump(last.version, 'patch')
    used = sorted(t.name for t in fmt.tags if t.version == patch)
    if used:
        raise Refused(f'{fv.show_version(patch)}, the patch of {last.name}, is already used by {", ".join(used)} (a '
                      'candidate of that version in qa?): a version is never reused; tell the human')  # fmt: skip
    return fmt.final_tag(patch), fv.show_version(patch), 'final', f'patch of {last.name}, the version main holds'


# ----- the texts -----


def to_patch(text, label, date):
    """The changelog with Unreleased released as the final section of a patch label; returns (text, note)."""
    fv.check_date(date)
    if not fv.parse_version(label):
        raise Usage(f'--label must be X.Y.Z, not {label}')
    log = fv.Changelog(text)
    unreleased = log.unreleased()
    found = fv.categories(log.body(unreleased)) if unreleased else []
    if log.find('final', label=label):
        if found:
            raise Refused(f'[{label}] is already a section of the changelog: a version is never reused')
        return fv.rewrite(log), f'already done: [{label}] exists and Unreleased is empty'
    if not found:
        raise Refused(NO_ENTRY)
    new = [fv.heading(label, date, log.newline)] + log.body(unreleased)
    if new[-1].strip():
        new.append(log.newline)
    return fv.rewrite(log, {log.sections.index(unreleased)}, new), f'Unreleased released as [{label}]'


def release_text(text, target, label, date):
    """The CHANGELOG.md of the version commit of a fix."""
    if target == 'qa':
        return fv.to_rc(text, label, date)[0]
    return to_patch(text, label, date)[0]


def sort_key(section):
    """The order of a version section: its X.Y.Z, then a final above its candidates, then the candidate number."""
    tag = fv.parse_tag(section.label)
    return section.version, tag.number is None, tag.number or 0


def block(log, section, newline):
    """The lines of a section (heading included), in the line ends given, ending with a blank line."""
    lines = [line.rstrip('\r\n') + newline for line in log.lines[section.start : section.end]]
    if lines and lines[-1].strip():
        lines.append(newline)
    return lines


def down_text(ours, theirs):
    """The changelog of a step of the way down (down-changelog)."""
    mine, upper = fv.Changelog(ours), fv.Changelog(theirs)
    nl = mine.newline
    blocks = [[s, mine.lines[s.start : s.end]] for s in mine.sections]
    changed = False
    for section in (s for s in upper.sections if s.kind in ('final', 'candidate')):
        same = [b for b in blocks if b[0].kind in ('final', 'candidate') and b[0].version == section.version]
        if any(b[0].label == section.label for b in same):
            continue
        rival = [b for b in same if b[0].kind == section.kind == 'candidate']
        if rival:
            if sort_key(section) > sort_key(rival[0][0]):
                rival[0][0], rival[0][1] = section, block(upper, section, nl)
                changed = True
            continue
        if same:
            continue
        lower = [i for i, b in enumerate(blocks) if b[0].version and sort_key(b[0]) < sort_key(section)]
        versioned = [i for i, b in enumerate(blocks) if b[0].version or b[0].kind == 'unreleased']
        at = lower[0] if lower else (versioned[-1] + 1 if versioned else len(blocks))
        if at > 0 and blocks[at - 1][1] and blocks[at - 1][1][-1].strip():
            blocks[at - 1][1] = blocks[at - 1][1] + [nl]
        blocks.insert(at, [section, block(upper, section, nl)])
        changed = True
    if not changed:
        return ours
    head = mine.lines[: mine.sections[0].start] if mine.sections else list(mine.lines)
    if head and head[-1].strip():
        head = head + [nl]
    return mine.bom + ''.join(head + [line for b in blocks for line in b[1]])


# ----- command line -----


def cmd_order(args):
    """Prints the repos of a fix in order."""
    if not args.paths:
        raise Usage('order needs the repos of the fix')
    paths = [p if p.startswith('projects/') else f'projects/{p}' for p in args.paths]
    print('\n'.join(order(os.path.abspath(args.root), paths)))
    return EXIT_OK


def cmd_version(args):
    """Prints the version of a fix."""
    reader = fv.Reader(args.repo)
    fmt = fv.tag_format(reader.tags(), gf.load_flow().versions)
    found = version(reader, fmt, changelog_of(args.repo, args.rev), args.target, args.remote)
    print('\t'.join(found))
    return EXIT_OK


def cmd_changelog(args):
    """Prints the CHANGELOG.md of the version commit of a fix."""
    fv.write_text(release_text(changelog_of(args.repo, args.rev), args.target, args.label, args.date))
    return EXIT_OK


def cmd_down(args):
    """Prints the CHANGELOG.md of a step of the way down."""
    fv.write_text(down_text(fv.read_lines(args.ours), fv.read_lines(args.theirs)))
    return EXIT_OK


def parse_args(argv):
    """The parsed command line."""
    parser = Parser(prog='flow-bugfix.py', add_help=False)
    sub = parser.add_subparsers(dest='command')
    sub.required = True
    one = sub.add_parser('order', add_help=False)
    one.add_argument('--root', default=os.path.dirname(HERE))
    one.add_argument('paths', nargs='*')
    targets = gf.load_flow().fix_destinations()
    two = sub.add_parser('version', add_help=False)
    two.add_argument('--repo', required=True)
    two.add_argument('--rev', required=True)
    two.add_argument('--target', required=True, choices=targets)
    two.add_argument('--remote', default='origin')
    three = sub.add_parser('changelog', add_help=False)
    three.add_argument('--repo', required=True)
    three.add_argument('--rev', required=True)
    three.add_argument('--target', required=True, choices=targets)
    three.add_argument('--label', required=True)
    three.add_argument('--date', required=True)
    four = sub.add_parser('down-changelog', add_help=False)
    four.add_argument('ours')
    four.add_argument('theirs')
    return parser.parse_args(argv)


COMMANDS = {'order': cmd_order, 'version': cmd_version, 'changelog': cmd_changelog, 'down-changelog': cmd_down}


def main(argv=None):
    """Runs one command; returns the exit code."""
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
