"""The Unreleased backlog of a changelog numbered into dated versions, in the normal flow: no promotion, no tag. The
engine of /changelog-update: it numbers the groups of "## [Unreleased]" and checks the file it numbered, and decides
nothing else: the size of each group is the one /merge wrote, and nothing is promoted, tagged or published.

Usage: python3 -I scripts/changelog-update.py number --repo <path> [--ref <rev> | --at <rev>] [--today <YYYY-MM-DD>]
                                                     [--write] [--json] <changelog>
       python3 -I scripts/changelog-update.py check --repo <path> [--ref <rev>] [--json] <changelog>
       python3 -I scripts/changelog-update.py --help

The repository (--repo) and the changelog are inputs, never inferred from where this script lives: <changelog> is a
path relative to --repo (or an absolute path inside it), read as it is in the working tree (number --at <rev>: as it
is at that revision, for instance origin/developer before a clone opens, dated by its history; read only, never with
--write).

The form. The Unreleased is in the group form of scripts/flow-version.py: "### <title> (minor)" or "### <title>
(patch)" groups, newest first, each with its summary entries and its "#### <category>" categories. A group titled
"Changelog update" is the mark an earlier run left: it is replaced, never numbered.

number      Numbers the groups from the oldest (the bottom one) up. The base is the newest final section of the file
            ("## [X.Y.Z] - <date>"; none: 0.0.0); each group bumps from the version below it, a minor X.(Y+1).0 and a
            patch X.Y.(Z+1), the numbering of scripts/flow-version.py (a group with Removed or a BREAKING entry counts
            as a minor, as at a promotion); the major never changes. Each group becomes "## [X.Y.Z] - <date>", its
            title in bold right below ("**<title>**."), its summary, then its categories as "###", the text of every
            entry unchanged; the date is the day its first entry entered the history of --ref (default HEAD; git log
            --first-parent, the commit that added the line), today (--today, default the date of the machine) for an
            entry not committed yet, never earlier than the date of the version below it. "## [Unreleased]" stays on
            top, holding only "### Changelog update (patch)" with "#### Changed" and the entry "- Changelog last
            version updated to: X.Y.Z.", the newest version written. Read only by default: it prints the versions,
            newest first, one line each ("X.Y.Z  <date>  <size>  <title>  (<n> entries)"); --write writes the file
            too; --json prints {"changelog", "base", "top", "versions": [{"version", "date", "size", "title",
            "entries"}]}, newest first, each entry with its "category" ("" for a summary entry) and "text".
check       Checks the numbered file against the file at --ref (default HEAD), the one before the numbering: the new
            sections are in sequence from the base, with no gap or repeat, each bumped by the size of its group; the
            major equal to the base's; the dates never going back; each section with its group's title in bold and
            only known categories as "###" (Added, Changed, Deprecated, Removed, Fixed, Security, After updating,
            Product); each group's entries, no entry lost or duplicated; the older sections unchanged; the
            Unreleased holding only the group of the mark, naming the newest version. Each problem is printed as
            "<changelog>:<line>: <reason>" (exit 1), else "<changelog>: ok (<n> versions, <first> to <top>)". The
            Markdown lint is the caller's (scripts/validate.sh --only markdown).

Refused (exit 1), naming the reason: an Unreleased that cannot be read (scripts/flow-version.py check) or in the
category form (one version that /promote qa sizes from its entries), a candidate section above the newest final (a
cycle in QA still open: its promotion numbers it), a file the git of --repo does not hold at --ref (check).

Exit codes: 0 done; 1 refused, or a problem (check); 2 usage error; 3 nothing to number (the Unreleased holds no group
but the mark): nothing written.
Examples:
  python3 -I scripts/changelog-update.py number --repo projects/acme/billing-api --at origin/developer CHANGELOG.md
  python3 -I scripts/changelog-update.py number --repo .work/clones/<work>/billing-api --write CHANGELOG.md
  python3 -I scripts/changelog-update.py check --repo .work/clones/<work>/billing-api CHANGELOG.md
"""

import collections
import datetime
import importlib.util
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def load_sibling(file_name):
    """Loads a script of this folder as a module (its name has a hyphen, so it cannot be imported)."""
    spec = importlib.util.spec_from_file_location(file_name[:-3].replace('-', '_'), os.path.join(HERE, file_name))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


fv = load_sibling('flow-version.py')
gf = fv.gf
Refused, Usage = fv.Refused, fv.Usage
EXIT_OK, EXIT_REFUSED, EXIT_USAGE, EXIT_NOTHING = 0, 1, 2, 3

MARK_TITLE = 'Changelog update'
MARK_ENTRY = '- Changelog last version updated to: {}.'
# The share of a new entry's words (4 letters or more) found in a removed entry of the same commit for it to be a
# rewrite of that entry, which keeps its date.
REWRITE_SHARE = 0.6
WORD_RE = re.compile(r'[a-z0-9]+')


class Nothing(Exception):
    """The Unreleased holds no group to number."""


# ----- reading -----


class Backlog:
    """A changelog read for its numbering: the parsed text, its Unreleased in group form, the groups to number
    (newest first, the mark left out), the base version and its date."""

    def __init__(self, text):
        """Reads the text; raises Refused for an Unreleased that cannot be read or is in the category form, and for
        a cycle in QA still open."""
        self.log = fv.Changelog(text)
        self.draft = fv.Draft(self.log)
        self.draft.require()
        if self.draft.form == 'category':
            raise Refused(
                'the Unreleased is in the category form: it is one version, sized by /promote qa from its entries; '
                'only the group form ("### <title> (minor)" or "(patch)") is numbered here'
            )
        self.groups = [g for g in self.draft.groups if g.title != MARK_TITLE]
        finals = [s for s in self.log.sections if s.kind == 'final']
        self.base = max((s.version for s in finals), default=(0, 0, 0))
        base_section = next((s for s in finals if s.version == self.base), None)
        self.base_date = base_section.date if base_section else None
        if any(s.kind == 'candidate' and s.version > self.base for s in self.log.sections):
            raise Refused('a candidate section is above the newest final: a cycle in QA is open, and its promotion '
                          'numbers it')  # fmt: skip


def first_lines(group):
    """The first line of each entry of a group, in its order."""
    return [entry.split('\n', 1)[0] for _, entries in group.entries() for entry in entries]


def added_dates(repo, ref, rel):
    """{line text: the date (YYYY-MM-DD) its entry first entered the first-parent history of ref} of the file rel of the
    repository: the commit that added the line, or, for an entry that rewrote another one in the same commit (its most
    similar removed entry by words, wherever it moved: settle), the date of the entry it rewrote;
    raises Refused when git fails."""
    code, out = gf.Git(repo).run(
        '--no-optional-locks', 'log', '--first-parent', '-m', '--reverse', '-p', '--unified=0', '--no-color',
        '--no-ext-diff', '--format=%x00%cs', ref, '--', rel,
    )  # fmt: skip
    if code != 0:
        raise Refused(f'git log of {rel} at {ref} failed in {repo}')
    dates, date, removed, added = {}, None, [], []
    for line in out.splitlines() + ['@@']:  # '@@': the end of the last commit
        if line.startswith('\x00') or line == '@@':
            settle(dates, date, removed, added)
            removed, added = [], []
            if line.startswith('\x00'):
                date = line[1:].strip()
        elif line.startswith('-') and not line.startswith('---'):
            removed.append(line[1:].rstrip('\r'))
        elif line.startswith('+') and not line.startswith('+++'):
            added.append(line[1:].rstrip('\r'))
    return dates


def words(text):
    """The words of a line with at least 4 letters or digits, lowercase."""
    return {w for w in WORD_RE.findall(text.lower()) if len(w) >= 4}


def joined(lines):
    """[(line, the whole text of its entry)] of diff lines: an entry joined with the indented lines that continue it;
    any other line alone."""
    out = []
    for line in lines:
        if out and fv.ENTRY_RE.match(out[-1][0]) and line[:1] in (' ', '\t') and line.strip():
            out[-1][1] += ' ' + line.strip()
        else:
            out.append([line, line])
    return out


def settle(dates, date, removed, added):
    """Dates the lines one commit added: a line already known keeps its date; an entry that rewrote a removed entry of
    the commit (most of its words in it: at least REWRITE_SHARE) takes that entry's date; any other the commit's
    date."""
    if date is None:
        return
    old = [(words(whole), dates[line]) for line, whole in joined(removed) if fv.ENTRY_RE.match(line) and line in dates]
    for line, whole in joined(added):
        found, mine = date, words(whole)
        if line not in dates and old and mine and fv.ENTRY_RE.match(line):
            share, best = max(((len(mine & theirs) / len(mine), when) for theirs, when in old), key=lambda p: p[0])
            if share >= REWRITE_SHARE:
                found = min(best, date)
        dates.setdefault(line, found)
    for line in added:
        dates.setdefault(line, date)


# ----- numbering -----


def numbered(backlog, dates, today):
    """[(group, level, version, date)] newest first: the numbering of flow-version.py from the base, each group dated
    by its first entry in the history (today when none is committed), never before the version below it."""
    out, below = [], backlog.base_date
    for group, level, version, _ in reversed(fv.number_groups(backlog.groups, backlog.base)):
        found = [dates[line] for line in first_lines(group) if line in dates]
        date = min(found) if found else today
        if below and fv.DATE_RE.fullmatch(below) and date < below:
            date = below
        out.append((group, level, version, date))
        below = date
    return out[::-1]


def mark_lines(top, newline):
    """The lines of the Unreleased's one group after a numbering."""
    nl = newline
    return [f'### {MARK_TITLE} (patch){nl}', nl, f'#### Changed{nl}', nl, MARK_ENTRY.format(top) + nl]


def number_text(backlog, versions):
    """The changelog numbered: the Unreleased with its preamble and the mark, then one released section per group,
    newest first, then the sections that were there."""
    log, nl, section = backlog.log, backlog.log.newline, backlog.draft.section
    body = [nl]
    preamble = fv.trimmed(backlog.draft.preamble, nl)
    if preamble:
        body += preamble + [nl]
    body += mark_lines(fv.show_version(versions[0][2]), nl) + [nl]
    for group, _, version, date in versions:
        body += fv.group_section(group, fv.show_version(version), date, None, nl)
    rest = log.lines[section.end :]
    if not rest:
        while body and not body[-1].strip():
            body.pop()
    return log.bom + ''.join(log.lines[: section.start + 1] + body + rest)


def entries_of(group):
    """[{"category", "text"}] of a group, in its order."""
    return [{'category': name, 'text': entry} for name, entries in group.entries() for entry in entries]


def number(text, dates, today):
    """(the numbered text, the report as a dict); raises Nothing when there is no group to number."""
    backlog = Backlog(text)
    if not backlog.groups:
        raise Nothing('nothing to number: the Unreleased holds no group')
    versions = numbered(backlog, dates, today)
    report = {
        'base': fv.show_version(backlog.base),
        'top': fv.show_version(versions[0][2]),
        'versions': [
            {
                'version': fv.show_version(version),
                'date': date,
                'size': level,
                'title': group.title,
                'entries': entries_of(group),
            }
            for group, level, version, date in versions
        ],
    }  # fmt: skip
    return number_text(backlog, versions), report


# ----- check -----


def body_problems(log, section, title):
    """The problems ([line index, reason]) of a released section's form: its bold title and its headings."""
    problems, lines = [], log.body(section)
    found = fv.grouped_title(lines)
    if found != title:
        problems.append([section.start, f'the title of {section.label} is {found!r}, expected **{title}**.'])
    for offset, line in enumerate(lines, section.start + 1):
        text = line.rstrip('\r\n')
        if not text.startswith('#'):
            continue
        heading = fv.CATEGORY_RE.fullmatch(text)
        if not heading or heading['name'] not in fv.GROUP_CATEGORIES:
            names = ', '.join(fv.GROUP_CATEGORIES)
            problems.append([offset, f'{text}: a released section holds only "### <category>" ({names})'])
    return problems


def section_entries(log, section):
    """{(category, first line): [line index]} of a released section: its summary entries under '' and each
    category's entries."""
    found, name = collections.defaultdict(list), ''
    for index in range(section.start + 1, section.end):
        text = log.lines[index].rstrip('\r\n')
        heading = fv.CATEGORY_RE.fullmatch(text)
        if heading:
            name = heading['name']
        elif fv.ENTRY_RE.match(text):
            found[(name, text)].append(index)
    return found


def entry_problems(log, section, group):
    """The problems of a released section's entries against its group's: lost, duplicated or foreign ones."""
    expected = collections.Counter((name, line) for name, entries in group.entries() for line in
                                   (e.split('\n', 1)[0] for e in entries))  # fmt: skip
    found, problems = section_entries(log, section), []
    for key, count in expected.items():
        if len(found.get(key, [])) < count:
            problems.append([section.start, f'an entry of {group.title} was lost: {key[1]}'])
    for key, indexes in found.items():
        for index in indexes[expected.get(key, 0) :]:
            reason = 'duplicated' if key in expected else f'not an entry of the group {group.title}'
            problems.append([index, f'{reason}: {key[1]}'])
    return problems


def version_problem(version, below, level, base):
    """The reason a new section's version is wrong, or None."""
    want = fv.bump(below, level)
    if version == want:
        return None
    if version[0] != base[0]:
        return f'{fv.show_version(version)} changes the major of {fv.show_version(base)}'
    if version == below:
        return f'{fv.show_version(version)} repeats the version below it'
    return f'{fv.show_version(version)} is not {fv.show_version(want)}, the {level} after {fv.show_version(below)}'


def check_texts(before, after):
    """(problems [line index, reason] of the numbered text after, against before; the versions written)."""
    old = Backlog(before)
    log = fv.Changelog(after)
    unreleased = log.unreleased()
    if unreleased is None:
        return [[0, 'no ## [Unreleased] section']], []
    old_rest = ''.join(old.log.lines[old.draft.section.end :]) if old.draft.section else ''
    first_old = next((s for s in old.log.sections if s.kind != 'unreleased'), None)
    new, rest_at = [], len(log.lines)
    for section in log.sections:
        if section is unreleased:
            continue
        if first_old and log.lines[section.start] == old.log.lines[first_old.start]:
            rest_at = section.start
            break
        new.append(section)
    problems = [] if old.groups else [[unreleased.start, 'nothing was numbered: the Unreleased before held no group']]
    if ''.join(log.lines[rest_at:]) != old_rest:
        problems.append([rest_at, 'the sections released before the numbering changed'])
    if len(new) != len(old.groups):
        problems.append([unreleased.start, f'{len(new)} new sections for {len(old.groups)} groups of the Unreleased'])
    expected = fv.number_groups(old.groups, old.base)
    below, below_date, written = old.base, old.base_date, []
    for section, (group, level, _, _) in zip(reversed(new), reversed(expected)):
        version = section.version if section.kind == 'final' else None
        if version is None:
            problems.append([section.start, f'{section.label} is not a final version X.Y.Z'])
            continue
        reason = version_problem(version, below, level, old.base)
        if reason:
            problems.append([section.start, reason])
        date = section.date or ''
        if not fv.DATE_RE.fullmatch(date):
            problems.append([section.start, f'{section.label}: the date {date!r} is not YYYY-MM-DD'])
        elif below_date and fv.DATE_RE.fullmatch(below_date) and date < below_date:
            problems.append([section.start, f'{section.label}: the date {date} goes back from {below_date}'])
        else:
            below_date = date
        problems += body_problems(log, section, group.title)
        problems += entry_problems(log, section, group)
        below = version
        written.append(fv.show_version(version))
    problems += mark_problems(log, unreleased, written[-1] if written else None)
    return sorted(problems), written


def mark_problems(log, unreleased, top):
    """The problems of the Unreleased after a numbering: only the mark's group, naming the newest version."""
    draft = fv.Draft(log)
    problems = [list(p) for p in draft.problems]
    others = [g for g in draft.groups if g.title != MARK_TITLE]
    for group in others:
        problems.append([group.line, f'the group {group.title} is still in the Unreleased'])
    if draft.headed or draft.loose:
        problems.append([unreleased.start, 'the Unreleased holds entries outside the mark'])
    mark = next((g for g in draft.groups if g.title == MARK_TITLE), None)
    want = MARK_ENTRY.format(top) if top else None
    if mark is None or mark.size != 'patch' or mark.entries() != [('Changed', [want])]:
        problems.append([unreleased.start, f'the Unreleased holds only "### {MARK_TITLE} (patch)" with "#### Changed" '
                                           f'and {want!r}'])  # fmt: skip
    return problems


# ----- command line -----


def resolve(repo, changelog):
    """(the file's path, its path relative to the repository's top folder) of a changelog given relative to --repo
    or as an absolute path inside it; raises Usage when it is outside."""
    reader = gf.Git(repo)
    code, top = reader.run('rev-parse', '--show-toplevel')
    if code != 0:
        raise Usage(f'--repo is not a git repository: {repo}')
    top = os.path.realpath(top.strip())
    path = changelog if os.path.isabs(changelog) else os.path.join(repo, changelog)
    real = os.path.realpath(path)
    if os.path.commonpath([real, top]) != top:
        raise Usage(f'{changelog} is not inside the repository {repo}')
    return path, os.path.relpath(real, top).replace(os.sep, '/')


def shown(repo, ref, rel):
    """The text of the file rel at ref, its line ends as they are; raises Refused when git does not hold it."""
    gf.Git(repo)
    try:
        done = subprocess.run(
            ['git', '-C', repo, '--no-optional-locks', 'show', f'{ref}:{rel}'], capture_output=True, check=False,
            stdin=subprocess.DEVNULL, timeout=gf.GIT_TIMEOUT,
        )  # fmt: skip
    except (OSError, subprocess.TimeoutExpired) as error:
        raise Refused(f'git could not run in {repo}: {error}') from error
    if done.returncode != 0:
        raise Refused(f'{rel} is not in {ref} of {repo}: nothing to compare')
    return done.stdout.decode('utf-8', errors='replace')


def check_today(value):
    """The date of --today (default the machine's), checked."""
    if value is None:
        return datetime.date.today().isoformat()
    try:
        fv.check_date(value)
    except Usage as error:
        raise Usage(f'--today must be YYYY-MM-DD, not {value}') from error
    return value


def cmd_number(args):
    """Numbers the backlog: prints the versions, and writes the file with --write."""
    today = check_today(args.today)
    if args.at and args.write:
        raise Usage('--at reads a revision: it never writes (--write)')
    path, rel = resolve(args.repo, args.changelog)
    text = shown(args.repo, args.at, rel) if args.at else fv.read_lines(path)
    try:
        new_text, report = number(text, added_dates(args.repo, args.at or args.ref, rel), today)
    except Nothing as error:
        print(f'{args.changelog}: {error}; nothing written')
        return EXIT_NOTHING
    if args.write:
        with open(path, 'w', encoding='utf-8', newline='') as handle:
            handle.write(new_text)
    report['changelog'] = args.changelog
    lines = [
        f'{v["version"]}  {v["date"]}  {v["size"]}  {v["title"]}  ({len(v["entries"])} entries)'
        for v in report['versions']
    ]
    lines.append(f'{args.changelog}: {"written" if args.write else "read only"}, from {report["base"]} to '
                 f'{report["top"]}')  # fmt: skip
    fv.emit(report, args.json, lines)
    return EXIT_OK


def cmd_check(args):
    """Checks the numbered file against the file at --ref."""
    path, rel = resolve(args.repo, args.changelog)
    problems, written = check_texts(shown(args.repo, args.ref, rel), fv.read_lines(path))
    if args.json:
        fv.emit({'changelog': args.changelog, 'problems': [{'line': i + 1, 'reason': r} for i, r in problems],
                 'versions': written}, True, [])  # fmt: skip
    else:
        for index, reason in problems:
            print(f'{args.changelog}:{index + 1}: {reason}')
        if not problems:
            print(f'{args.changelog}: ok ({len(written)} versions, {written[0]} to {written[-1]})')
    return EXIT_REFUSED if problems else EXIT_OK


def parse_args(argv):
    """The parsed command line."""
    parser = gf.Parser(prog='changelog-update.py', add_help=False)
    commands = parser.add_subparsers(dest='command', required=True, parser_class=gf.Parser)
    for name in ('number', 'check'):
        sub = commands.add_parser(name, add_help=False)
        sub.add_argument('--repo', required=True)
        sub.add_argument('--ref', default='HEAD')
        sub.add_argument('--json', action='store_true')
        if name == 'number':
            sub.add_argument('--today')
            sub.add_argument('--write', action='store_true')
            sub.add_argument('--at')
        sub.add_argument('changelog')
    return parser.parse_args(argv)


COMMANDS = {'number': cmd_number, 'check': cmd_check}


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
