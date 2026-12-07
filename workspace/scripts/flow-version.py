"""Versions and changelogs of the git flow, computed and never written: the version format a repository already uses,
its last final and candidate versions, the next candidate of a promotion, the transformations of its CHANGELOG.md, and
whether a dependency is unchanged since its version in use. Read only: no model, no git that writes; a transformation
reads a changelog and prints the new text, and the caller writes it.

Usage: python3 -I scripts/flow-version.py parse [--json] <changelog|->
       python3 -I scripts/flow-version.py tags [--json] [--prefix <p>] (--repo <path> | --tags-file <file|->)
       python3 -I scripts/flow-version.py next [--json] [--version X.Y.Z] [--major] [--prefix <p>]
                                               (--repo <path> | --tags-file <file|->) --changelog <file|->
       python3 -I scripts/flow-version.py to-rc --label <X.Y.Z-rc.N> --date <YYYY-MM-DD> [--major] <changelog|->
       python3 -I scripts/flow-version.py to-final --version <X.Y.Z> --date <YYYY-MM-DD> <changelog|->
       python3 -I scripts/flow-version.py entry --category <name> --text <entry> [--section <label>] <changelog|->
       python3 -I scripts/flow-version.py unchanged --repo <path> [--tag <tag>] [--source <branch>] [--remote <name>]
                                                    [-- <path>...]
       python3 -I scripts/flow-version.py --help

Tags. A version tag is <prefix>X.Y.Z (final) or <prefix>X.Y.Z<marker>N (candidate), the marker one of -rc. -rc .rc.
rc. rc (any case). A repository keeps its own format, the one of its newest version tag (a switch of convention, 1.2.0
then v1.3.0, is followed): the prefix of the highest version tag (a tie: the prefix most tags use) and the marker of
the highest candidate; with none, the defaults of scripts/git-flow.json "versions" (vX.Y.Z and vX.Y.Z-rc.N). What is
already published and the cycle in QA read every version tag whatever its prefix (1.3.0 and v1.3.0 are one version):
a number published under another prefix is never proposed again. --prefix <p> reads one series instead: a repository
that keeps independent tag series (vX.Y.Z of a product and vmX.Y.Z of its maintenance) counts only the tags of that
prefix, and the format is <p>X.Y.Z (its marker, else the default one). The checkpoint tags the file lists as not
versions never count. Only the tags of the local repository are read, never fetched, so a tag only on the remote is
unknown: the caller fetches tags first: git fetch --tags.

Changelog. Keep a Changelog sections "## [<label>] - <date>": Unreleased is "## [Unreleased]", and the old numbered
"## [X.Y.Z] - Unreleased" is read as Unreleased too; a transformation writes only "## [Unreleased]". Entries are the
list items ("- " or "* " at the start of a line) of the categories ("### Added", "### Fixed"...). A leading UTF-8 BOM
and the line ends (LF or CRLF) are kept, read from a file or stdin and printed.

parse       The sections, each with its kind (unreleased, candidate, final, other), version, date and the entries of
            each category.
tags        The format and the last final and candidate tags of a repository (or of a list of tags, one per line).
next        The next candidate. X.Y.Z is --version when given (above the last final, never a final tag that exists),
            else proposed, with its reason, from the last final version (its tag, else the newest final section of
            the changelog, else 0.0.0) bumped by the categories of what is released (the Unreleased entries and, in a
            candidate cycle still open, its candidate section): any other category than Fixed, Security, Deprecated
            -> minor; only those -> patch. Removed or an entry with "BREAKING" -> minor too, with a note that a
            breaking change was found: a breaking change never makes a major by itself. A cycle in QA (a candidate
            above the last final) keeps its X.Y.Z unless the bump goes higher: the version never goes back. N is one
            more than the highest candidate tag of X.Y.Z (rc.10 after rc.9); a tag that exists is never reused.
--major     Given only when the human asked for a major increment explicitly: next proposes X+1.0.0 of the last
            final (or takes the --version given, whose major must be above it); to-rc takes a higher major. Without
            it, a --version or a label whose major is above the current one (the last final and the cycle in QA; for
            to-rc the final and candidate sections) is refused, a repository with no release yet (0.x) included.
to-rc       Unreleased becomes "## [<label>] - <date>" with an empty "## [Unreleased]" on top; when the section right
            below Unreleased is the candidate of the open cycle (the same X.Y.Z as the label, above the newest final
            section, with no final section of its own), it is renamed in place and the Unreleased entries join it,
            first in each category; a candidate already released is left as it is. Already done (the label exists
            and Unreleased is empty): the text, normalized.
Commit subjects. The transition commits of the index of requests and plans (scripts/index.py: a request started,
put back, dropped, merged or promoted, the archive) are never a change of a release: is_transition() names them,
"chore(requests): start|put back|drop|merged|promote ..." and "chore(archive): ...", and the entries a promotion
writes from commit subjects into an empty Unreleased leave them out (scripts/flow-promote.py), in the product and in
the maintenance, which shares this engine.

to-final    The candidate section of X.Y.Z becomes "## [X.Y.Z] - <date>", Unreleased kept on top. Already done (the
            final section exists): the text, normalized.
entry       Adds the list item "- <entry>" as the last one of the category (### <name>) of a section: Unreleased (added
            on top when missing), or the section of --section <label>; the category is added first in the section
            when it has none. The same item already in that section: the text unchanged (already done).
unchanged   A dependency is unchanged when no commit of the source branch (origin/<source>, else the local branch;
            default developer) after the tag touches the repository's paths (or the paths given). The tag defaults
            to the highest version tag that the source holds.

Exit codes: 0 done (unchanged: the dependency is unchanged); 1 nothing to release, a version or label already used,
a version that goes back, a major increment without --major, a changed dependency (unchanged), no section of that
label (entry), a git that fails; 2 usage error (--major with a version that is not a major increment among them; an
entry or category that is not one line).
Examples:
  python3 -I scripts/flow-version.py next --repo projects/acme/billing-api --changelog CHANGELOG.md
  python3 -I scripts/flow-version.py to-rc --label 1.3.0-rc.1 --date 2026-12-05 CHANGELOG.md > /tmp/CHANGELOG.md
  python3 -I scripts/flow-version.py unchanged --repo projects/acme/billing-sdk --tag v1.2.0
  python3 -I scripts/flow-version.py next --prefix vm --repo . --changelog CHANGELOG.md
  python3 -I scripts/flow-version.py entry --category Product --text "Product v1.3.0 released." CHANGELOG.md
"""

import datetime
import fnmatch
import importlib.util
import json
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


gf = load_sibling('git-flow.py')
Refused, Usage, Parser = gf.Refused, gf.Usage, gf.Parser
EXIT_OK, EXIT_REFUSED, EXIT_USAGE = gf.EXIT_OK, gf.EXIT_REFUSED, gf.EXIT_USAGE

TAG_RE = re.compile(
    r'(?P<prefix>.*?)(?P<x>0|[1-9][0-9]*)\.(?P<y>0|[1-9][0-9]*)\.(?P<z>0|[1-9][0-9]*)'
    r'(?:(?P<marker>[-.]?[rR][cC][-.]?)(?P<n>[0-9]+))?'
)
SEMVER_RE = re.compile(r'(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)')
DATE_RE = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}')
HEADING_RE = re.compile(r'## +\[(?P<label>[^\]]+)\](?: *- *(?P<date>.*?))? *')
BARE_UNRELEASED_RE = re.compile(r'## +unreleased *', re.IGNORECASE)
CATEGORY_RE = re.compile(r'### +(?P<name>.+?) *')
ENTRY_RE = re.compile(r'[-*] +\S')
UNRELEASED = 'Unreleased'
# The subjects of the transition commits of the index (scripts/index.py, the operations of scripts/aiwp-cmds.sh and of
# the promotions): never an entry of a changelog.
TRANSITION_RE = re.compile(r'chore\((?:requests\): (?:start|put back|drop|merged|promote) |archive\): )')
KEEP_ORDER = ('Added', 'Changed', 'Deprecated', 'Removed', 'Fixed', 'Security')
PATCH_ONLY = {'Fixed', 'Security', 'Deprecated'}
BUMPS = ('patch', 'minor', 'major')
MAJOR_RULE = (
    'a major increment only when the human asked for it explicitly (--major); a breaking change alone never '
    'authorizes it'
)
BREAKING_NOTE = (
    "a breaking change was found (Removed or a BREAKING entry): a major increment needs the human's explicit request"
)


# ----- versions and tags -----


class Tag:
    """One version tag: its name, prefix, X.Y.Z, and for a candidate its marker and number."""

    def __init__(self, name, prefix, version, marker=None, number=None):
        """Keeps the parts."""
        self.name, self.prefix, self.version, self.marker, self.number = name, prefix, version, marker, number

    @property
    def candidate(self):
        """True for a candidate (rc) tag."""
        return self.number is not None

    def key(self):
        """The sort key: version, then a final above its candidates, then the candidate number."""
        return self.version, self.number is None, self.number or 0


def parse_version(text):
    """The (x, y, z) of an X.Y.Z text, or None."""
    match = SEMVER_RE.fullmatch(text or '')
    return tuple(int(part) for part in match.groups()) if match else None


def show_version(version):
    """The X.Y.Z text of a version tuple."""
    return '.'.join(str(part) for part in version)


def parse_tag(name):
    """The Tag of a tag name, or None when it is not a version."""
    match = TAG_RE.fullmatch(name)
    if not match or match['prefix'][-1:].isdigit():
        return None
    version = (int(match['x']), int(match['y']), int(match['z']))
    number = int(match['n']) if match['n'] is not None else None
    return Tag(name, match['prefix'], version, match['marker'], number)


def split_template(template):
    """The (prefix, marker) of a template of git-flow.json (vX.Y.Z, vX.Y.Z-rc.N); raises Refused when malformed."""
    prefix, found, rest = template.partition('X.Y.Z')
    if not found or (rest and not rest.endswith('N')):
        raise Refused(f'scripts/git-flow.json: the version template {template!r} is not <prefix>X.Y.Z[<marker>N]')
    return prefix, rest[:-1] or None


class Format:
    """The version format of a repository: its prefix and candidate marker, and its version tags (every prefix)."""

    def __init__(self, prefix, marker, tags, source):
        """Keeps the parts; source says where the format comes from (tags or defaults)."""
        self.prefix, self.marker, self.tags, self.source = prefix, marker, tags, source

    def final_tag(self, version):
        """The final tag name of a version."""
        return f'{self.prefix}{show_version(version)}'

    def candidate_tag(self, version, number):
        """The candidate tag name of a version and number."""
        return f'{self.final_tag(version)}{self.marker}{number}'

    def candidate_label(self, version, number):
        """The changelog label of a candidate: its tag without the prefix."""
        return f'{show_version(version)}{self.marker}{number}'

    def last(self, candidate):
        """The highest final (candidate False) or candidate (True) tag, or None."""
        found = [t for t in self.tags if t.candidate == candidate]
        return max(found, key=lambda t: (t.key(), t.prefix == self.prefix, t.name)) if found else None

    def describe(self):
        """The format, the last final and candidate tags and the open cycle, as a dict."""
        final, rc = self.last(False), self.last(True)
        open_cycle = rc if rc and (not final or rc.version > final.version) else None
        return {
            'format': {'final': f'{self.prefix}X.Y.Z', 'candidate': f'{self.prefix}X.Y.Z{self.marker}N'},
            'format_from': self.source,
            'last_final': final.name if final else None,
            'last_candidate': rc.name if rc else None,
            'open_cycle': show_version(open_cycle.version) if open_cycle else None,
        }


def tag_format(names, versions, series=None):
    """The Format of a repository from its tag names, with the defaults of the flow's "versions" table; with series (a
    prefix), only the tags of that prefix count and it is the format's prefix: one of the independent tag series a
    repository keeps (vX.Y.Z and vmX.Y.Z)."""
    prefix, marker = split_template(versions['final'])[0], split_template(versions['candidate'])[1] or '-rc.'
    excluded = versions.get('not_versions', [])
    tags = [
        t for t in (parse_tag(n) for n in sorted(names)) if t and not any(fnmatch.fnmatch(t.name, p) for p in excluded)
    ]
    if series is not None:
        prefix = series
        tags = [t for t in tags if t.prefix == series]
    if not tags:
        return Format(prefix, marker, [], 'defaults')
    counts = {}
    for tag in tags:
        counts[tag.prefix] = counts.get(tag.prefix, 0) + 1
    chosen = max(tags, key=lambda t: (t.version, counts[t.prefix], t.name)).prefix
    candidates = [t for t in tags if t.candidate]
    if candidates:
        marker = max(candidates, key=lambda t: (t.key(), t.prefix == chosen, t.name)).marker
    return Format(chosen, marker, tags, 'tags')


def bump(version, level):
    """The version bumped by level (patch, minor, major)."""
    x, y, z = version
    if level == 'major':
        return x + 1, 0, 0
    if level == 'minor':
        return x, y + 1, 0
    return x, y, z + 1


# ----- changelog -----


class Section:
    """One "## " section of a changelog: its line range, label, date, kind and version."""

    def __init__(self, start, end, label, date):
        """Keeps the range [start, end) of lines and classifies the heading."""
        self.start, self.end, self.label, self.date = start, end, label, date
        tag = parse_tag(label) if label else None
        self.version = tag.version if tag and tag.prefix in ('', 'v') else None
        if label is None or label.lower() == 'unreleased' or (date or '').lower() == 'unreleased':
            self.kind = 'unreleased'
        elif self.version and tag.candidate:
            self.kind = 'candidate'
        elif self.version:
            self.kind = 'final'
        else:
            self.kind = 'other'


class Changelog:
    """A changelog's lines and sections."""

    def __init__(self, text):
        """Splits the text into lines and finds the sections; a leading BOM is set aside and kept for the rewrite."""
        self.bom = '\ufeff' if text.startswith('\ufeff') else ''
        self.lines = text[len(self.bom) :].splitlines(keepends=True)
        self.newline = '\r\n' if self.lines and self.lines[0].endswith('\r\n') else '\n'
        self.sections = []
        for index, line in enumerate(self.lines):
            heading = line.rstrip('\r\n')
            match = HEADING_RE.fullmatch(heading)
            if match or BARE_UNRELEASED_RE.fullmatch(heading):
                if self.sections:
                    self.sections[-1].end = index
                label = match['label'] if match else None
                self.sections.append(Section(index, len(self.lines), label, match['date'] if match else None))

    def body(self, section):
        """The lines of a section below its heading."""
        return self.lines[section.start + 1 : section.end]

    def unreleased(self):
        """The first Unreleased section, or None."""
        return next((s for s in self.sections if s.kind == 'unreleased'), None)

    def below_unreleased(self):
        """The first section that is not Unreleased, or None."""
        return next((s for s in self.sections if s.kind != 'unreleased'), None)

    def open_cycle(self, base):
        """The section of the cycle in QA: the candidate right below Unreleased, above the version base (the last
        final), with no final section of its X.Y.Z; else None. Shared by next and to-rc."""
        section = self.below_unreleased()
        if section and section.kind == 'candidate' and section.version > base:
            return None if self.find('final', version=section.version) else section
        return None

    def newest_final(self):
        """The highest version of the final sections, or 0.0.0."""
        return max((s.version for s in self.sections if s.kind == 'final'), default=(0, 0, 0))

    def find(self, kind, label=None, version=None):
        """The first section of a kind, with that label or version when given, or None."""
        for section in self.sections:
            if section.kind == kind and label in (None, section.label) and version in (None, section.version):
                return section
        return None


def categories(lines):
    """The categories of a section body, in order: a list of (name, entry texts); entries before any "### " are
    under the name ''."""
    found, name = [], ''
    for line in lines:
        text = line.rstrip('\r\n')
        heading = CATEGORY_RE.fullmatch(text)
        if heading:
            name = heading['name']
            found.append([name, []])
        elif ENTRY_RE.match(text):
            if not found or found[-1][0] != name:
                found.append([name, []])
            found[-1][1].append(text)
        elif found and found[-1][1] and text.startswith((' ', '\t')) and text.strip():
            found[-1][1][-1] += '\n' + text
    return [(n, entries) for n, entries in found if entries]


def is_breaking(cats):
    """True when the categories hold a breaking change: Removed or an entry with "BREAKING"."""
    return any(n == 'Removed' or any('BREAKING' in e for e in entries) for n, entries in cats)


def bump_of(cats):
    """The (level, reason) of a release from its categories; never a major (BR-13: the human asks for one)."""
    names = sorted({n or '(no category)' for n, _ in cats})
    if is_breaking(cats):
        return 'minor', 'Removed or a BREAKING entry; at most a minor'
    if any(n not in PATCH_ONLY for n in names):
        return 'minor', ', '.join(n for n in names if n not in PATCH_ONLY)
    return 'patch', 'only ' + ', '.join(names)


def parse_changelog(text):
    """The sections of a changelog as dicts."""
    log = Changelog(text)
    out = []
    for section in log.sections:
        cats = categories(log.body(section))
        out.append({
            'heading': log.lines[section.start].rstrip('\r\n'),
            'kind': section.kind,
            'version': show_version(section.version) if section.version else None,
            'date': section.date if section.kind != 'unreleased' else None,
            'entries': {n or '(no category)': len(e) for n, e in cats},
        })  # fmt: skip
    return out


def merged_body(newer, older, newline):
    """The body of a section holding the categories of newer and older, newer first in each category, in the Keep a
    Changelog order and then the others in the order they appear."""
    merged = {}
    for name, entries in list(newer) + list(older):
        merged.setdefault(name, []).extend(entries)
    order = [n for n in KEEP_ORDER if n in merged] + [n for n in merged if n not in KEEP_ORDER]
    lines = [newline]
    for name in order:
        if name:
            lines += [f'### {name}{newline}', newline]
        lines += [entry.replace('\n', newline) + newline for entry in merged[name]] + [newline]
    return lines


def rewrite(log, replaced=(), new_lines=(), keep_unreleased=False):
    """The changelog text with "## [Unreleased]" first of the sections (holding the entries of the first Unreleased
    when keep_unreleased, else empty, added when missing), the sections whose indexes are in replaced dropped, and
    new_lines put where the first of them was. Every other line stays as it is."""
    nl = log.newline
    first_unreleased = log.unreleased()
    body = [nl]
    if keep_unreleased and first_unreleased and categories(log.body(first_unreleased)):
        body = log.body(first_unreleased)
        if body[-1].strip():
            body = body + [nl]
    out = log.lines[: log.sections[0].start] if log.sections else list(log.lines)
    if out and out[-1].strip():
        out.append(nl)
    out += [f'## [{UNRELEASED}]{nl}'] + body
    first = min(replaced) if replaced else None
    for index, section in enumerate(log.sections):
        if index == first:
            out += list(new_lines)
        if index not in replaced and section is not first_unreleased:
            out += log.lines[section.start : section.end]
    return log.bom + ''.join(out)


def check_major(version, base, current, major, given):
    """Raises Usage for --major with a version whose major is not above the base's (the last final), and Refused
    for a version whose major is above the current one (the base and the cycle in QA) without --major."""
    if major and version[0] <= base[0]:
        raise Usage(f'--major needs a major increment: {given} is not above {base[0]}.x')
    if not major and version[0] > current[0]:
        raise Refused(f'{given} raises the major version above {current[0]}.x: {MAJOR_RULE}')


def check_date(date):
    """Raises Usage unless date is a real YYYY-MM-DD."""
    try:
        if not DATE_RE.fullmatch(date):
            raise ValueError
        datetime.date.fromisoformat(date)
    except ValueError as error:
        raise Usage(f'--date must be YYYY-MM-DD, not {date}') from error


def heading(label, date, newline):
    """A section heading line."""
    return f'## [{label}] - {date}{newline}'


def to_rc(text, label, date, major=False):
    """The changelog with Unreleased released as the candidate label; returns (text, note). A label of a higher
    major than the final and candidate sections needs major (the human asked for it)."""
    check_date(date)
    tag = parse_tag(label)
    if not tag or not tag.candidate or tag.prefix:
        raise Usage(f'--label must be X.Y.Z<marker>N (1.3.0-rc.1), not {label}')
    log = Changelog(text)
    unreleased = log.unreleased()
    entries = categories(log.body(unreleased)) if unreleased else []
    if log.find('candidate', label=label) or log.find('final', label=label):
        if entries:
            raise Refused(f'[{label}] is already a section of the changelog: a new publication gets a new rc number')
        return rewrite(log), f'already done: [{label}] exists and Unreleased is empty'
    if not entries:
        raise Refused('nothing to release: the Unreleased section has no entries')
    current = max((s.version for s in log.sections if s.kind in ('final', 'candidate')), default=(0, 0, 0))
    check_major(tag.version, log.newest_final(), current, major, label)
    cycle = log.open_cycle(log.newest_final())
    nl = log.newline
    indexes = {log.sections.index(unreleased)}
    if cycle and cycle.version == tag.version:
        indexes.add(log.sections.index(cycle))
        new = [heading(label, date, nl)] + merged_body(entries, categories(log.body(cycle)), nl)
        return rewrite(log, indexes, new), f'[{cycle.label}] renamed in place to [{label}], Unreleased joined it'
    new = [heading(label, date, nl)] + log.body(unreleased)
    if new[-1].strip():
        new.append(nl)
    return rewrite(log, indexes, new), f'Unreleased released as [{label}]'


def to_final(text, version, date):
    """The changelog with the candidate section of version made final; returns (text, note)."""
    check_date(date)
    parsed = parse_version(version)
    if not parsed:
        raise Usage(f'--version must be X.Y.Z, not {version}')
    log = Changelog(text)
    if log.find('final', version=parsed):
        return rewrite(log, keep_unreleased=True), f'already done: [{version}] exists'
    candidate = log.find('candidate', version=parsed)
    if not candidate:
        raise Refused(f'nothing to release: no candidate section of {version} in the changelog')
    index = log.sections.index(candidate)
    new = [heading(version, date, log.newline)] + log.body(candidate)
    return rewrite(log, {index}, new, keep_unreleased=True), f'[{candidate.label}] made final as [{version}]'


def add_entry(text, category, entry, label=None):
    """The changelog with the list item "- <entry>" last in the category of a section (Unreleased, added on top when
    missing; or the section of label), the category added first in the section when it has none; returns (text,
    note). The same item already in that section: the text unchanged."""
    if not category.strip() or '\n' in category or '\r' in category:
        raise Usage('--category must be one line, not empty')
    if not entry.strip() or '\n' in entry or '\r' in entry:
        raise Usage('--text must be one line, not empty')
    log = Changelog(text)
    if label is None and not log.unreleased():
        log = Changelog(rewrite(log, keep_unreleased=True))
    section = log.unreleased() if label is None else next((s for s in log.sections if s.label == label), None)
    if section is None:
        raise Refused(f'no section [{label}] in the changelog')
    nl, item = log.newline, f'- {entry.strip()}'
    where = f'[{section.label or UNRELEASED}]'
    body = range(section.start + 1, section.end)
    if any(log.lines[i].rstrip('\r\n') == item for i in body):
        return log.bom + ''.join(log.lines), f'already done: the entry is in {where}'
    found = ((i, CATEGORY_RE.fullmatch(log.lines[i].rstrip('\r\n'))) for i in body)
    heading = next((i for i, match in found if match and match['name'] == category), None)
    if heading is None:
        at, new = section.start + 1, [nl, f'### {category}{nl}', nl, item + nl]
        if at >= len(log.lines) or log.lines[at].strip():
            new.append(nl)
    else:
        end = next((i for i in range(heading + 1, section.end) if log.lines[i].startswith('### ')), section.end)
        last = max((i for i in range(heading + 1, end) if log.lines[i].strip()), default=heading)
        at, new = last + 1, [item + nl] if last > heading else [nl, item + nl]
        if not log.lines[last].endswith(('\n', '\r')):
            new.insert(0, nl)
    lines = log.lines[:at] + new + log.lines[at:]
    return log.bom + ''.join(lines), f'entry added under ### {category} of {where}'


def is_transition(subject):
    """True for the subject of a transition commit of the index (a move of a request or plan, its archive): never an
    entry of a changelog."""
    return bool(TRANSITION_RE.match(subject.strip()))


def last_final_version(fmt, log):
    """The (version, where) of the last final version: its tag, else the newest final section, else 0.0.0."""
    tag = fmt.last(False)
    if tag:
        return tag.version, f'last final tag {tag.name}'
    section = log.find('final')
    if section:
        return section.version, f'newest final section [{section.label}] (no final tag)'
    return (0, 0, 0), 'no final version yet (0.0.0)'


def propose(text, fmt, explicit=None, major=False):
    """The next candidate as a dict: version, reason, rc number, tags, label and the note of a breaking change;
    raises Refused when nothing is to release, the version goes back or raises the major without major (the human
    asked for it)."""
    log = Changelog(text)
    unreleased = log.unreleased()
    entries = categories(log.body(unreleased)) if unreleased else []
    if not entries:
        raise Refused('nothing to release: the Unreleased section has no entries')
    base, where = last_final_version(fmt, log)
    cycle_section = log.open_cycle(base)
    released = list(entries)
    cycle = None
    if cycle_section:
        cycle = cycle_section.version
        released += categories(log.body(cycle_section))
    rc = fmt.last(True)
    if rc and rc.version > base:
        cycle = max(cycle or rc.version, rc.version)
    level, why = bump_of(released)
    current = max(base, cycle) if cycle else base
    if explicit:
        version = parse_version(explicit)
        if not version:
            raise Usage(f'--version must be X.Y.Z, not {explicit}')
        if version <= base or (cycle and version < cycle):
            above = (
                f'the cycle in QA ({show_version(cycle)})' if version > base else f'the last final version ({where})'
            )
            raise Refused(f'{explicit} does not reach {above}: a version never goes back')
        check_major(version, base, current, major, explicit)
        given = '--version, --major' if major else '--version'
        reason = f'given ({given}); the changes alone would make a {level} ({why}) from {where}'
    else:
        version = bump(base, 'major' if major else level)
        reason = f'{level} of {where}: {why}'
        if major:
            reason = f'major of {where}: asked (--major); the changes alone would make a {level} ({why})'
        if cycle and cycle >= version:
            version = cycle
            reason += f'; the cycle in QA keeps {show_version(cycle)}'
    # The version is above every final tag of any prefix (the last final is the highest), so its final tag never
    # exists; the number is above every candidate of the version in any prefix, so a published tag is never reused
    # (BR-15).
    final = fmt.final_tag(version)
    number = max((t.number for t in fmt.tags if t.candidate and t.version == version), default=0) + 1
    return {
        'version': show_version(version),
        'reason': reason,
        'bump': 'major' if major else level,
        'note': BREAKING_NOTE if is_breaking(released) and version[0] <= base[0] else None,
        'cycle': 'same' if cycle == version else 'new',
        'rc': number,
        'candidate_tag': fmt.candidate_tag(version, number),
        'candidate_label': fmt.candidate_label(version, number),
        'final_tag': final,
    }


# ----- reading a repository -----


class Reader(gf.Git):
    """Reads one repository through git, read only (no optional locks)."""

    def tags(self):
        """The tag names of the repository, sorted."""
        code, out = self.run('--no-optional-locks', 'tag', '--list')
        if code != 0:
            raise Refused(f'git tag --list failed in {self.repo}')
        return sorted(out.split())

    def count(self, tip, exclude=None, paths=()):
        """The number of commits reachable from tip and not from exclude, touching paths when given."""
        args = ['--no-optional-locks', 'rev-list', '--count', tip] + ([f'^{exclude}'] if exclude else [])
        code, out = self.run(*args, '--', *paths)
        if code != 0:
            raise Refused(f'git rev-list failed in {self.repo}')
        return int(out.strip() or 0)


def read_lines(source):
    """The text of a file, or of stdin for '-', its line ends kept as they are; raises Usage when it cannot be
    read."""
    try:
        if source == '-':
            stdin = getattr(sys.stdin, 'buffer', None)
            return stdin.read().decode('utf-8') if stdin else sys.stdin.read()
        with open(source, encoding='utf-8', newline='') as handle:
            return handle.read()
    except (OSError, UnicodeDecodeError) as error:
        raise Usage(f'cannot read {source}: {error}') from error


def format_of(args, reader_class=Reader):
    """The Format of --repo or --tags-file."""
    if (args.repo is None) == (args.tags_file is None):
        raise Usage('give --repo <path> or --tags-file <file|->, one of them')
    versions = gf.load_flow(args.flow_file).versions
    names = reader_class(args.repo).tags() if args.repo else read_lines(args.tags_file).split()
    return tag_format(names, versions, getattr(args, 'prefix', None))


def unchanged(reader, fmt, tag, source, remote, paths):
    """The (unchanged, message) of a dependency: no commit of the source after the tag in the paths."""
    found = gf.permanent_tip(reader, remote, source)
    if not found:
        raise Refused(f'{source} is not a branch of {reader.repo}: nothing to compare')
    ref, tip = found
    if tag is None:
        held = [t for t in fmt.tags if reader.is_ancestor(f'refs/tags/{t.name}', tip)]
        if not held:
            raise Refused(f'{ref} holds no version tag: no version in use to reuse')
        tag = max(held, key=Tag.key).name
    sha = reader.commit(f'refs/tags/{tag}')
    if not sha:
        raise Refused(f'no tag {tag} in {reader.repo}')
    if not reader.is_ancestor(sha, tip):
        return False, f'changed: {tag} is not in the history of {ref}'
    count = reader.count(tip, sha, paths)
    where = f' in {", ".join(paths)}' if paths else ''
    if count:
        return False, f'changed: {count} commit(s) on {ref} after {tag}{where}'
    return True, f'unchanged: no commit on {ref} after {tag}{where}; reuse {tag}'


# ----- command line -----


def write_text(text):
    """Writes a changelog to stdout as UTF-8 bytes, so its line ends and BOM leave as they are."""
    out = getattr(sys.stdout, 'buffer', None)
    if out is None:
        sys.stdout.write(text)
        return
    sys.stdout.flush()
    out.write(text.encode('utf-8'))
    out.flush()


def emit(data, as_json, lines):
    """Prints data as JSON or the readable lines."""
    print(json.dumps(data, indent=2, sort_keys=True) if as_json else '\n'.join(lines))


def cmd_parse(args):
    """Prints the sections of a changelog."""
    sections = parse_changelog(read_lines(args.changelog))
    lines = []
    for s in sections:
        counts = ', '.join(f'{n} {c}' for n, c in s['entries'].items()) or 'no entries'
        lines.append(f'{s["heading"]}: {s["kind"]}; {counts}')
    emit(sections, args.json, lines or ['no sections'])
    return EXIT_OK


def cmd_tags(args):
    """Prints the format and the last tags."""
    data = format_of(args).describe()
    lines = [f'{k}: {v}' for k, v in sorted(data.items()) if k != 'format']
    lines.insert(0, f'format: {data["format"]["final"]}, {data["format"]["candidate"]}')
    emit(data, args.json, lines)
    return EXIT_OK


def cmd_next(args):
    """Prints the next candidate."""
    fmt = format_of(args)
    data = propose(read_lines(args.changelog), fmt, args.version, args.major)
    data['last_final'] = fmt.describe()['last_final']
    lines = [
        f'version {data["version"]} ({data["reason"]})',
        f'candidate {data["candidate_tag"]} (section [{data["candidate_label"]}], {data["cycle"]} cycle)',
        f'final {data["final_tag"]}',
    ] + ([f'note: {data["note"]}'] if data['note'] else [])
    emit(data, args.json, lines)
    return EXIT_OK


def cmd_to_rc(args):
    """Prints the changelog with Unreleased released as a candidate."""
    text, note = to_rc(read_lines(args.changelog), args.label, args.date, args.major)
    write_text(text)
    print(note, file=sys.stderr)
    return EXIT_OK


def cmd_to_final(args):
    """Prints the changelog with the candidate made final."""
    text, note = to_final(read_lines(args.changelog), args.version, args.date)
    write_text(text)
    print(note, file=sys.stderr)
    return EXIT_OK


def cmd_entry(args):
    """Prints the changelog with the entry added."""
    text, note = add_entry(read_lines(args.changelog), args.category, args.text, args.section)
    write_text(text)
    print(note, file=sys.stderr)
    return EXIT_OK


def cmd_unchanged(args):
    """Says whether a dependency is unchanged since its tag."""
    reader = Reader(args.repo)
    fmt = tag_format(reader.tags(), gf.load_flow(args.flow_file).versions)
    same, message = unchanged(reader, fmt, args.tag, args.source, args.remote, args.paths)
    print(message)
    return EXIT_OK if same else EXIT_REFUSED


def parse_args(argv):
    """The parsed command line."""
    parser = Parser(prog='flow-version.py', add_help=False)
    commands = parser.add_subparsers(dest='command', required=True, parser_class=Parser)
    sub = commands.add_parser('parse', add_help=False)
    sub.add_argument('--json', action='store_true')
    sub.add_argument('changelog')
    for name in ('tags', 'next'):
        sub = commands.add_parser(name, add_help=False)
        sub.add_argument('--json', action='store_true')
        sub.add_argument('--repo')
        sub.add_argument('--tags-file')
        sub.add_argument('--prefix')
        if name == 'next':
            sub.add_argument('--version')
            sub.add_argument('--major', action='store_true')
            sub.add_argument('--changelog', required=True)
    for name, option in (('to-rc', '--label'), ('to-final', '--version')):
        sub = commands.add_parser(name, add_help=False)
        sub.add_argument(option, required=True)
        sub.add_argument('--date', required=True)
        if name == 'to-rc':
            sub.add_argument('--major', action='store_true')
        sub.add_argument('changelog')
    sub = commands.add_parser('entry', add_help=False)
    sub.add_argument('--category', required=True)
    sub.add_argument('--text', required=True)
    sub.add_argument('--section')
    sub.add_argument('changelog')
    sub = commands.add_parser('unchanged', add_help=False)
    sub.add_argument('--repo', required=True)
    sub.add_argument('--tag')
    sub.add_argument('--source', default='developer')
    sub.add_argument('--remote', default='origin')
    sub.add_argument('paths', nargs='*')
    return parser.parse_args(argv)


COMMANDS = {
    'parse': cmd_parse,
    'tags': cmd_tags,
    'next': cmd_next,
    'to-rc': cmd_to_rc,
    'to-final': cmd_to_final,
    'entry': cmd_entry,
    'unchanged': cmd_unchanged,
}


def main(argv=None, flow_file=gf.FLOW_FILE):
    """Runs one command; returns the exit code."""
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] in ('--help', '-h') or '--help' in argv[1:]:
        print(__doc__, file=sys.stdout if argv else sys.stderr)
        return EXIT_OK if argv else EXIT_USAGE
    try:
        args = parse_args(argv)
        args.flow_file = flow_file
        return COMMANDS[args.command](args)
    except Usage as error:
        print(f'error: {error}', file=sys.stderr)
        return EXIT_USAGE
    except Refused as error:
        print(f'refused: {error}', file=sys.stderr)
        return EXIT_REFUSED


if __name__ == '__main__':
    sys.exit(main())
