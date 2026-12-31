"""Versions and changelogs of the git flow, computed and never written: the version format a repository already uses,
its last final and candidate versions, the next candidate of a promotion, the transformations of its CHANGELOG.md, and
whether a dependency is unchanged since its version in use. Read only: no model, no git that writes; a transformation
reads a changelog and prints the new text, and the caller writes it.

Usage: python3 -I scripts/flow-version.py parse [--json] <changelog|->
       python3 -I scripts/flow-version.py tags [--json] [--prefix <p>] (--repo <path> | --tags-file <file|->)
       python3 -I scripts/flow-version.py next [--json] [--version X.Y.Z] [--major] [--prefix <p>]
                                               (--repo <path> | --tags-file <file|->) --changelog <file|->
       python3 -I scripts/flow-version.py to-rc --label <X.Y.Z-rc.N> --date <YYYY-MM-DD> [--major] [--prefix <p>]
                                                <changelog|->
       python3 -I scripts/flow-version.py to-final --version <X.Y.Z> --date <YYYY-MM-DD> [--prefix <p>]
                                                   [--replaces <label>[,<label>...]] [--since <A.B.C>] <changelog|->
       python3 -I scripts/flow-version.py replaced --repo <path> --rev <commit> --version <X.Y.Z> [--prefix <p>]
       python3 -I scripts/flow-version.py previous --repo <path> --rev <commit> --version <X.Y.Z> [--prefix <p>]
       python3 -I scripts/flow-version.py entry --category <name> --text <entry> [--section <label>] <changelog|->
       python3 -I scripts/flow-version.py entry --group <title> --size minor|patch [--category <name>] --text <entry>
                                                <changelog|->
       python3 -I scripts/flow-version.py check [--groups] <changelog|->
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
versions and the descent tags of its format (down/<tag>, scripts/git-flow.py descent) never count. Only the local
tags are read, never fetched, so a tag only on the remote is unknown: the caller fetches tags first: git fetch --tags.

Changelog. Keep a Changelog sections "## [<label>] - <date>": Unreleased is "## [Unreleased]", and the old numbered
"## [X.Y.Z] - Unreleased" is read as Unreleased too; a transformation writes only "## [Unreleased]". Entries are the
list items ("- " or "* " at the start of a line) of the categories ("### Added", "### Fixed"...). A leading UTF-8 BOM
and the line ends (LF or CRLF) are kept, read from a file or stdin and printed.

Groups. An Unreleased is in category form (today's "### <category>" headings) or in group form: "### <title> (minor)" or
"### <title> (patch)" headings, newest first, each one subject (never a request, date or version) and its own version;
under a group a bare list (its summary entries) and "#### <category>" headings, the category one of Added, Changed,
Deprecated, Removed, Fixed, Security, After updating, Product. Every entry belongs to one group. The commands refuse,
naming the line and the reason, an Unreleased that mixes the forms (a "###" with no size among groups), a "####" outside
a group of a grouped Unreleased (the category form keeps its "####"), a "####" category not in that list, an entry
outside a group, a group with no entries or a title used twice. Numbering, from the bottom (oldest) group up: the base
is the newest version of the series (the cycle in QA, else the last final; next reads them from the tags and the
changelog, to-rc from the changelog's final and candidate sections), and each group bumps from the version below it:
minor X.(Y+1).0, patch X.Y.(Z+1) (from 0.1.0: minor 0.2.0, patch 0.2.1, minor 0.3.0). A group with Removed or a BREAKING
entry is a minor at least, with the note of a breaking change; with --major the bottom group is X+1.0.0. The top group
is the candidate. Released, each group is a standard section "## [<version><marker>N] - <date>", newest first, with the
rc number N of the top label: its title in bold, as a sentence ("**<title>**.", so a Markdown lint never takes it for a
heading; "**<title>**", as first written, is read too), for every section but the top one "Published within <prefix><top
label>.", its summary, then its categories as "### <category>" again; no size marker. --prefix (to-rc, to-final; default
the prefix of the final template of scripts/git-flow.json "versions", v) is the one of those lines.

parse       The sections, each with its kind (unreleased, candidate, final, other), version, date and the entries of
            each category.
tags        The format and the last final and candidate tags of a repository (or of a list of tags, one per line).
next        The next candidate. X.Y.Z is --version when given (above the last final, never a final tag that exists),
            else proposed, with its reason, from the last final version (the higher of its tag and the newest final
            section of the changelog, else 0.0.0) bumped by the categories of what is released (the Unreleased
            entries and, in a candidate cycle still open, its candidate section): any other category than Fixed,
            Security, Deprecated -> minor; only those -> patch. Removed or an entry with "BREAKING" -> minor too,
            with a note that a breaking change was found: a breaking change never makes a major by itself. A cycle in
            QA (a candidate above the last final) keeps its X.Y.Z unless the bump goes higher: the version never goes
            back. N is one more than the highest candidate tag of X.Y.Z (rc.10 after rc.9); a tag that exists is
            never reused.
            Group form: X.Y.Z is the top group's (Groups), --version must be that one, and the readable output adds
            one line per group, newest first, "group: <version> <size> <title>" (the size it was numbered with:
            minor, patch, major); --json adds "groups": [{"title", "size", "version"}], newest first.
--major     Given only when the human asked for a major increment explicitly: next proposes X+1.0.0 of the last
            final (or takes the --version given, whose major must be above it); to-rc takes a higher major. Without
            it, a --version or a label whose major is above the current one (the last final and the cycle in QA; for
            to-rc the final and candidate sections) is refused, a repository with no release yet (0.x) included.
to-rc       Unreleased becomes "## [<label>] - <date>" with an empty "## [Unreleased]" on top; when the section right
            below Unreleased is the candidate of the open cycle (the same X.Y.Z as the label, above the newest final
            section, with no final section of its own), it is renamed in place and the Unreleased entries join it,
            first in each category, an entry it already holds not repeated (the text of a fix that came down into
            both); a candidate already released is left as it is. Already done (the label exists and Unreleased is
            empty): the text, normalized. Group form: one section per group (Groups), the sections
            of the open cycle kept as they are with their "Published within" lines; refused when the top group's
            version is not the label's X.Y.Z, naming both and each group. A category Unreleased that renames a
            grouped top in place keeps its title and summary first, and the "Published within" lines of the
            cycle's lower candidate sections then name <prefix><label>.

Commit subjects. The transition commits of the index of requests and plans (scripts/index.py: a request started,
put back, dropped, merged, promoted or repaired, the archive) and the step records of a request with several steps
(a step started or done, its steps changed) are never a change of a release: is_transition() names them,
"chore(requests): start|put back|drop|merged|promote|repair|step|steps of ..." and "chore(archive): ...", and the
entries a promotion writes from commit subjects into an empty Unreleased leave them out (scripts/flow-promote.py), in
the product and in the maintenance, which shares this engine.

to-final    The candidate section of X.Y.Z becomes "## [X.Y.Z] - <date>", Unreleased kept on top. Already done (the
            final section exists): the text, normalized. A grouped candidate (its title in bold), or one with other
            candidate sections of the open cycle below it (a fix of qa's own section, in either form): every
            candidate section of the open cycle (above the newest final section, up to X.Y.Z) becomes
            "## [A.B.C] - <date>", each but the top one saying "Published within <prefix>X.Y.Z.". --replaces
            <labels> (comma separated, the labels of the candidates the release replaces, as replaced prints them):
            the final section says, right under its heading (under its bold title in a grouped one), "Released as
            <prefix>X.Y.Z: the candidates <first> to <last>." ("the candidate <label>." for one), a candidate made a
            final section of its own in this release left out: a cycle whose versions a fix took is released at its
            highest version, and the fix's own section stays as it is. --since <A.B.C> (the previous final version
            of the series, as previous prints it): every final section between A.B.C and X.Y.Z that says no
            "Published within" (a version a changelog update numbered, with no tag of its own) says "Published within
            <prefix>X.Y.Z." too, since this release publishes it.
replaced    Prints, comma separated, the labels of the candidates a release of X.Y.Z on <commit> replaces: the
            candidate tags of the series (--prefix, else the repository's format) below X.Y.Z that <commit> holds and
            no final tag holds (never released themselves: their version was taken by a fix of main, or the cycle
            moved above it), oldest first; none: an empty line.
previous    Prints the previous final version of a release of X.Y.Z on <commit>: the highest final tag of the series
            (--prefix, else the repository's format) below X.Y.Z that <commit> holds, as A.B.C; none: an empty line.
entry       Adds the list item "- <entry>" as the last one of the category (### <name>) of a section: Unreleased (added
            on top when missing), or the section of --section <label>; the category is added first in the section
            when it has none (last in a released group, whose bold title stays first). The same item already in that
            section: the text unchanged (already done). Refused on an
            Unreleased in group form. --group <title> --size minor|patch: into that group of an Unreleased in group
            form (or empty), created on top when missing; a patch group given minor grows, never shrinks; without
            --category a summary entry (after the other summaries, before the categories), with it the last one of
            "#### <name>" (added in the order of the list). The same item already in the group: unchanged. Refused
            on an Unreleased in category form with entries.
check       Reads the Unreleased of a changelog and prints each problem as "<file>:<line>: <reason>" (exit 1), else
            "<file>: ok". --groups: a category form with entries is a problem too (an empty Unreleased passes).
unchanged   A dependency is unchanged when no commit of the source branch (origin/<source>, else the local branch;
            default developer) after the tag touches the repository's paths (or the paths given). The tag defaults
            to the highest version tag that the source holds.

Exit codes: 0 done (unchanged: the dependency is unchanged); 1 nothing to release, a version or label already used,
a version that goes back, a major increment without --major, a changed dependency (unchanged), no section of that
label (entry), an Unreleased that cannot be read or is in the other form, a problem (check), a git that fails; 2
usage error (--major with a version that is not a major increment among them; an entry, category, group or size that
is not valid).
Examples:
  python3 -I scripts/flow-version.py next --repo projects/acme/billing-api --changelog CHANGELOG.md
  python3 -I scripts/flow-version.py to-rc --label 1.3.0-rc.1 --date 2026-12-05 CHANGELOG.md > /tmp/CHANGELOG.md
  python3 -I scripts/flow-version.py unchanged --repo projects/acme/billing-sdk --tag v1.2.0
  python3 -I scripts/flow-version.py next --prefix vm --repo . --changelog CHANGELOG.md
  python3 -I scripts/flow-version.py entry --category Product --text "Product v1.3.0 released." CHANGELOG.md
  python3 -I scripts/flow-version.py entry --group "Git flow" --size minor --category Added --text "A step." \\
      CHANGELOG.md
  python3 -I scripts/flow-version.py check --groups CHANGELOG.md
  python3 -I scripts/flow-version.py replaced --repo projects/acme/billing-api --rev v1.4.8-rc.1 --version 1.4.8
  python3 -I scripts/flow-version.py to-final --version 1.4.8 --date 2026-12-14 \\
      --replaces 1.4.7-rc.1,1.4.7-rc.2,1.4.7-rc.3 --since 1.4.6 CHANGELOG.md
  python3 -I scripts/flow-version.py previous --repo projects/acme/billing-api --rev v1.4.8-rc.1 --version 1.4.8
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
TRANSITION_RE = re.compile(
    r'chore\((?:requests\): (?:start|put back|drop|merged|promote|repair|step|steps of) |archive\): )'
)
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
# The group form of an Unreleased: "### <title> (minor|patch)" groups, each with its "#### <category>" categories.
GROUP_RE = re.compile(r'### +(?P<title>.+?) +\((?P<size>minor|patch)\) *')
MAJOR_GROUP_RE = re.compile(r'### +.+? +\(major\) *')
SUBCATEGORY_RE = re.compile(r'#### +(?P<name>.+?) *')
TITLE_RE = re.compile(r'\*\*(?P<title>.+?)\*\*\.? *')
PUBLISHED_RE = re.compile(r'Published within (?P<tag>\S+?)\. *')
GROUP_CATEGORIES = KEEP_ORDER + ('After updating', 'Product')
SIZES = ('minor', 'patch')
UNPUBLISHED_TITLE = 'Not published'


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
    excluded = gf.excluded_tags(versions)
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


# ----- the group form of an Unreleased -----


class Group:
    """One group of an Unreleased in group form: its title, size and heading line, its summary lines (the list right
    under the heading) and its categories ([name, heading line, lines])."""

    def __init__(self, title, size, line=None):
        """Keeps the parts; the lines are added while reading."""
        self.title, self.size, self.line = title, size, line
        self.summary, self.cats = [], []

    def entries(self):
        """The (name, entry texts) of the group: '' for the summary, then each category with entries."""
        found = []
        for name, lines in [('', self.summary)] + [(n, lines) for n, _, lines in self.cats]:
            texts = [entry for _, entries in categories(lines) for entry in entries]
            if texts:
                found.append((name, texts))
        return found

    def has(self, item):
        """True when the list item is a line of the group."""
        lines = self.summary + [line for _, _, part in self.cats for line in part]
        return any(line.rstrip('\r\n') == item for line in lines)

    def add(self, name, entries, newline):
        """Adds entry texts (continuation lines included) last in the summary ('' or a name that is not a category of
        a group) or in the category name, created in the order of GROUP_CATEGORIES when missing."""
        if name in GROUP_CATEGORIES:
            part = next((p for p in self.cats if p[0] == name), None)
            if part is None:
                part = [name, None, []]
                rank = GROUP_CATEGORIES.index(name)
                at = next(
                    (
                        i
                        for i, p in enumerate(self.cats)
                        if p[0] in GROUP_CATEGORIES and GROUP_CATEGORIES.index(p[0]) > rank
                    ),
                    len(self.cats),
                )
                self.cats.insert(at, part)
            target = part[2]
        else:
            target = self.summary
        while target and not target[-1].strip():
            target.pop()
        target.extend(line + newline for entry in entries for line in entry.split('\n'))


class Draft:
    """The Unreleased section of a changelog read for its form: empty, category (today's "### <category>") or group
    ("### <title> (minor|patch)" groups); the lines before any heading, the groups, the category headings with entries
    and the entries outside any heading (line indexes), and the problems ([line index, reason])."""

    def __init__(self, log):
        """Reads the Unreleased of a Changelog (none: an empty draft)."""
        self.log, self.section = log, log.unreleased()
        self.preamble, self.groups, self.problems = [], [], []
        self.headed, self.loose, self.orphans = [], [], []
        if self.section:
            self.read(range(self.section.start + 1, self.section.end))
        self.form = 'group' if self.groups else ('category' if self.headed or self.loose else 'empty')
        if self.groups:
            # A #### outside a group is a problem of the group form only: today's category form keeps its sub-headings.
            self.problems = sorted(self.problems + self.orphans)

    def read(self, indexes):
        """Reads the lines of the section into groups and categories, noting each problem with its line."""
        lines, group, part, category, titles = self.log.lines, None, None, None, {}
        for index in indexes:
            text = lines[index].rstrip('\r\n')
            sub = SUBCATEGORY_RE.fullmatch(text)
            found = GROUP_RE.fullmatch(text)
            if sub:
                if group is None:
                    self.orphans.append([index, f'#### {sub["name"]}: a #### heading outside a group'])
                elif sub['name'] not in GROUP_CATEGORIES:
                    names = ', '.join(GROUP_CATEGORIES)
                    self.problems.append([index, f'#### {sub["name"]} is not a category of a group ({names})'])
                    part = None
                else:
                    part = [sub['name'], index, []]
                    group.cats.append(part)
            elif found:
                if found['title'] in titles:
                    self.problems.append(
                        [index, f'the group {found["title"]} is already at line {titles[found["title"]] + 1}']
                    )
                titles.setdefault(found['title'], index)
                group, part, category = Group(found['title'], found['size'], index), None, None
                self.groups.append(group)
            elif CATEGORY_RE.fullmatch(text):
                if MAJOR_GROUP_RE.fullmatch(text):
                    self.problems.append([index, 'a group is (minor) or (patch): a major only with --major'])
                group, part, category = None, None, [index, CATEGORY_RE.fullmatch(text)['name'], False]
                self.headed.append(category)
            elif group is not None:
                (part[2] if part else group.summary).append(lines[index])
            elif category is not None:
                category[2] = category[2] or bool(ENTRY_RE.match(text))
            elif ENTRY_RE.match(text):
                self.loose.append(index)
            else:
                self.preamble.append(lines[index])
        self.headed = [h for h in self.headed if h[2]]
        if self.groups:
            for index, name, _ in self.headed:
                self.problems.append([index, f'### {name} has no size: the Unreleased mixes groups ("### <title> '
                                             '(minor)" or "(patch)") and categories'])  # fmt: skip
            for index in self.loose:
                self.problems.append([index, 'an entry outside a group'])
            for group in self.groups:
                if not group.entries():
                    self.problems.append([group.line, f'the group {group.title} has no entries'])
        self.problems.sort()

    def require(self):
        """Raises Refused naming each problem with its line number (1-based)."""
        if self.problems:
            found = '; '.join(f'line {index + 1}: {reason}' for index, reason in self.problems)
            raise Refused(f'the Unreleased section of the changelog cannot be read: {found}')

    def text(self):
        """The changelog with its Unreleased written from the groups (in group form), the lines before any heading
        kept."""
        log, nl = self.log, self.log.newline
        body = [nl]
        preamble = trimmed(self.preamble, nl)
        if preamble:
            body += preamble + [nl]
        for group in self.groups:
            body += [f'### {group.title} ({group.size}){nl}', nl]
            summary = trimmed(group.summary, nl)
            if summary:
                body += summary + [nl]
            for name, _, lines in group.cats:
                part = trimmed(lines, nl)
                if part:
                    body += [f'#### {name}{nl}', nl] + part + [nl]
        if self.section.end >= len(log.lines) and len(body) > 1:
            body.pop()
        lines = log.lines[: self.section.start + 1] + body + log.lines[self.section.end :]
        return log.bom + ''.join(lines)


def trimmed(lines, newline):
    """The lines in the line ends given, the blank lines at both ends dropped."""
    out = [line.rstrip('\r\n') + newline for line in lines]
    while out and not out[0].strip():
        out.pop(0)
    while out and not out[-1].strip():
        out.pop()
    return out


def grouped_title(lines):
    """The title of a released group section (its first line "**<title>**.", or "**<title>**" as first written), or
    None."""
    first = next((line.rstrip('\r\n') for line in lines if line.strip()), '')
    match = TITLE_RE.fullmatch(first)
    return match['title'] if match else None


def number_groups(groups, base, major=False):
    """[(group, level, version, breaking)] newest first: from the bottom group (the oldest) up, each one bumped from
    the version below it, the bottom one from base; a group with a breaking change is a minor at least; with major the
    bottom one is the next major."""
    out, version = [], base
    for index, group in enumerate(reversed(groups)):
        breaking = is_breaking(group.entries())
        level = 'minor' if breaking else group.size
        if major and index == 0:
            level = 'major'
        version = bump(version, level)
        out.append((group, level, version, breaking))
    return out[::-1]


def listing(numbered):
    """The groups numbered, bottom up, readable."""
    return ', '.join(
        f'{group.title} {level} {show_version(version)}' for group, level, version, _ in reversed(numbered)
    )


def group_section(group, label, date, within, newline):
    """The lines of the released section of a group: the heading, the title in bold, "Published within <tag>." when
    within is given (every section of a publication but its top one), the summary, then each category as "###"."""
    nl = newline
    out = [heading(label, date, nl), nl, f'**{group.title}**.{nl}', nl]
    if within:
        out += [f'Published within {within}.{nl}', nl]
    summary = trimmed(group.summary, nl)
    if summary:
        out += summary + [nl]
    for name, _, lines in group.cats:
        part = trimmed(lines, nl)
        if part:
            out += [f'### {name}{nl}', nl] + part + [nl]
    return out


def check_text(text, groups=False):
    """The problems ([line index, reason]) of a changelog's Unreleased; with groups, a category form with entries is
    one too (the changelog keeps its Unreleased in group form)."""
    draft = Draft(Changelog(text))
    problems = list(draft.problems)
    if groups and draft.form == 'category':
        problems += [[i, f'### {name}: a category with entries; the Unreleased is kept in group form, "### <title> '
                         '(minor)" or "(patch)"'] for i, name, _ in draft.headed]  # fmt: skip
        problems += [[i, 'an entry outside a group'] for i in draft.loose]
    return sorted(problems)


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


def merged_body(newer, older, newline, title=None):
    """The body of a section holding the categories of newer and older, newer first in each category, in the Keep a
    Changelog order and then the others in the order they appear; with title (a released group), the title in bold
    first and the entries with no category (its summary) right below it."""
    merged = {}
    for name, entries in list(newer) + list(older):
        merged.setdefault(name, []).extend(entries)
    order = [n for n in KEEP_ORDER if n in merged] + [n for n in merged if n not in KEEP_ORDER]
    lines = [newline]
    if title is not None:
        lines += [f'**{title}**.{newline}', newline]
        order = [n for n in order if not n] + [n for n in order if n]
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


def to_rc(text, label, date, major=False, prefix='v'):
    """The changelog with Unreleased released as the candidate label; returns (text, note). A label of a higher
    major than the final and candidate sections needs major (the human asked for it). In group form, one section per
    group (groups_to_rc); prefix is the one of the "Published within <prefix><label>." lines."""
    check_date(date)
    tag = parse_tag(label)
    if not tag or not tag.candidate or tag.prefix:
        raise Usage(f'--label must be X.Y.Z<marker>N (1.3.0-rc.1), not {label}')
    log = Changelog(text)
    draft = Draft(log)
    draft.require()
    unreleased = log.unreleased()
    entries = categories(log.body(unreleased)) if unreleased else []
    if log.find('candidate', label=label) or log.find('final', label=label):
        if entries:
            raise Refused(f'[{label}] is already a section of the changelog: a new publication gets a new rc number')
        return rewrite(log), f'already done: [{label}] exists and Unreleased is empty'
    if not entries:
        raise Refused('nothing to release: the Unreleased section has no entries')
    current = max((s.version for s in log.sections if s.kind in ('final', 'candidate')), default=(0, 0, 0))
    if draft.form == 'group':
        return groups_to_rc(log, draft, tag, label, date, major, prefix, current)
    check_major(tag.version, log.newest_final(), current, major, label)
    cycle = log.open_cycle(log.newest_final())
    nl = log.newline
    indexes = {log.sections.index(unreleased)}
    if cycle and cycle.version == tag.version:
        indexes.add(log.sections.index(cycle))
        older = log.body(cycle)
        # An entry the cycle already holds (the text of a fix that came down into both) is not repeated.
        there = {item for _, items in categories(older) for item in items}
        fresh = [(name, [e for e in items if e not in there]) for name, items in entries]
        new = [heading(label, date, nl)] + merged_body(
            [(n, items) for n, items in fresh if items], categories(older), nl, grouped_title(older)
        )
        moved = rename_within(log, cycle, f'{prefix}{label}')
        note = f'[{cycle.label}] renamed in place to [{label}], Unreleased joined it'
        if moved:
            note += f'; {moved} "Published within" line(s) now name {prefix}{label}'
        return rewrite(log, indexes, new), note
    new = [heading(label, date, nl)] + log.body(unreleased)
    if new[-1].strip():
        new.append(nl)
    return rewrite(log, indexes, new), f'Unreleased released as [{label}]'


def groups_to_rc(log, draft, tag, label, date, major, prefix, base):
    """to-rc of an Unreleased in group form: each group a candidate section of its version, numbered from base (the
    newest version of the final and candidate sections), the top one the label, the others with its rc number and
    "Published within <prefix><label>."; refused when the top differs from the label's X.Y.Z."""
    numbered = number_groups(draft.groups, base, major)
    top = numbered[0][2]
    if top != tag.version:
        raise Refused(
            f'[{label}] is not the version the groups make: {show_version(tag.version)} given, '
            f'{show_version(top)} computed from {show_version(base)} ({listing(numbered)})'
        )
    check_major(tag.version, log.newest_final(), base, major, label)
    new = []
    for index, (group, _, version, _) in enumerate(numbered):
        name = f'{show_version(version)}{tag.marker}{tag.number}'
        new += group_section(group, name, date, f'{prefix}{label}' if index else None, log.newline)
    note = f'Unreleased released as [{label}] and {len(numbered) - 1} lower section(s): {listing(numbered)}'
    return rewrite(log, {log.sections.index(draft.section)}, new), note


def cycle_candidates(log, top):
    """The candidate sections of the open cycle below top: after it, above the first final section."""
    out = []
    for section in log.sections[log.sections.index(top) + 1 :]:
        if section.kind == 'final':
            break
        if section.kind == 'candidate':
            out.append(section)
    return out


def rename_within(log, top, tag):
    """Rewrites, in the lines of log, the "Published within <tag of top>." lines of the cycle's lower candidate
    sections to name tag (the top renamed in place); returns how many."""
    count = 0
    for section in cycle_candidates(log, top):
        for index in range(section.start + 1, section.end):
            text = log.lines[index].rstrip('\r\n')
            match = PUBLISHED_RE.fullmatch(text)
            found = parse_tag(match['tag']) if match else None
            if found and found.version == top.version and match['tag'].endswith(top.label):
                log.lines[index] = f'Published within {tag}.{log.newline}'
                count += 1
    return count


def groups_to_final(log, candidate, parsed, date, prefix):
    """to-final of a grouped cycle: every candidate section above the newest final section, up to the version of
    candidate (the top), made final; the others say "Published within <prefix>X.Y.Z.", the top none."""
    nl, lines = log.newline, list(log.lines)
    within = f'Published within {prefix}{show_version(parsed)}.{nl}'
    seen, targets = set(), []
    for section in log.sections:
        if section.kind == 'final':
            break
        if (
            section.kind == 'candidate' and section.version <= parsed and section.version not in seen
            and not log.find('final', version=section.version)
        ):  # fmt: skip
            seen.add(section.version)
            targets.append(section)
    for section in reversed(targets):
        body, said, skip = [], False, False
        for line in lines[section.start + 1 : section.end]:
            if skip and not line.strip():
                skip = False
                continue
            skip = False
            if PUBLISHED_RE.fullmatch(line.rstrip('\r\n')):
                if section is candidate:
                    skip = True
                    continue
                if said:
                    continue
                line, said = within, True
            body.append(line)
        if section is not candidate and not said:
            at = next((i for i, line in enumerate(body) if line.strip()), len(body))
            at = at + 1 if grouped_title(body) is not None else 0
            body[at:at] = [nl, within] if at < len(body) and not body[at].strip() else [nl, within, nl]
        lines[section.start : section.end] = [heading(show_version(section.version), date, nl)] + body
    out = rewrite(Changelog(log.bom + ''.join(lines)), keep_unreleased=True)
    names = ', '.join(f'[{s.label}]' for s in targets)
    return out, f'{names} made final, up to [{show_version(parsed)}]'


def released_as(prefix, version, labels):
    """The line of a final section that names the candidates it replaces, or None for none."""
    if not labels:
        return None
    if len(labels) == 1:
        return f'Released as {prefix}{version}: the candidate {labels[0]}.'
    return f'Released as {prefix}{version}: the candidates {labels[0]} to {labels[-1]}.'


def with_released_as(text, version, line):
    """The changelog with line right under the heading of the final section of version (under its bold title in a
    grouped section), once."""
    log = Changelog(text)
    section = log.find('final', version=parse_version(version))
    if section is None or line is None:
        return text
    nl, body = log.newline, range(section.start + 1, section.end)
    if any(log.lines[i].rstrip('\r\n') == line for i in body):
        return text
    at = section.start + 1
    if grouped_title(log.body(section)) is not None:
        at = next(i for i in body if log.lines[i].strip()) + 1
    lines = log.lines[:at] + [nl, line + nl] + log.lines[at:]
    if at + 2 < len(lines) and lines[at + 2].strip():
        lines.insert(at + 2, nl)
    return log.bom + ''.join(lines)


def with_within(text, lines_of):
    """The changelog with the "Published within" line of lines_of ({version: line}) in each final section of those
    versions that says none: under its bold title in a grouped section, else under its heading."""
    log = Changelog(text)
    nl, lines = log.newline, list(log.lines)
    for section in reversed(log.sections):
        if section.kind != 'final' or section.version not in lines_of:
            continue
        body = lines[section.start + 1 : section.end]
        if any(PUBLISHED_RE.fullmatch(line.rstrip('\r\n')) for line in body):
            continue
        within = lines_of[section.version] + nl
        at = next((i for i, line in enumerate(body) if line.strip()), len(body))
        at = at + 1 if grouped_title(body) is not None else 0
        body[at:at] = [nl, within] if at < len(body) and not body[at].strip() else [nl, within, nl]
        lines[section.start + 1 : section.end] = body
    return log.bom + ''.join(lines)


def within_since(text, version, since, prefix):
    """The changelog with "Published within <prefix><version>." in each final section between since and version (both
    left out) that says no "Published within": a version a changelog update numbered, with no tag of its own, that
    this release publishes; since None, the text as it is."""
    if since is None:
        return text
    within = f'Published within {prefix}{show_version(version)}.'
    between = [s.version for s in Changelog(text).sections if s.kind == 'final' and since < s.version < version]
    return with_within(text, dict.fromkeys(between, within))


def within_lines(text):
    """{version: its "Published within" line} of the final sections of a changelog that say one."""
    log, out = Changelog(text), {}
    for section in (s for s in log.sections if s.kind == 'final'):
        for line in (line.rstrip('\r\n') for line in log.body(section)):
            if PUBLISHED_RE.fullmatch(line):
                out[section.version] = line
    return out


def to_final(text, version, date, prefix='v', replaces=(), since=None):
    """The changelog with the candidate section of version made final; returns (text, note). A grouped candidate
    (its title in bold first), or a candidate with other candidate sections of the open cycle below it (a fix of
    qa's own section, bugfix-flow BR-5, in either form), makes final the whole cycle up to it (groups_to_final).
    replaces: the labels of the candidates the release replaces, named in the final section ("Released as ...").
    since: the previous final version, a tuple; each final section above it with no "Published within" line says it
    was published within this release (within_since)."""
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
    line = released_as(prefix, version, list(replaces))
    note = f'; it names the candidates it replaces ({", ".join(replaces)})' if line else ''
    if grouped_title(log.body(candidate)) is not None or cycle_candidates(log, candidate):
        before = {s.version for s in log.sections if s.kind == 'final'}
        out, said = groups_to_final(log, candidate, parsed, date, prefix)
        made = {s.version for s in Changelog(out).sections if s.kind == 'final'} - before
        # A lower group's candidate released as a final section of its own in this publication is not replaced.
        kept = [label for label in replaces if parse_tag(label).version not in made]
        note = f'; it names the candidates it replaces ({", ".join(kept)})' if kept else ''
        out = within_since(out, parsed, since, prefix)
        return with_released_as(out, version, released_as(prefix, version, kept)), said + note
    index = log.sections.index(candidate)
    new = [heading(version, date, log.newline)] + log.body(candidate)
    out = within_since(rewrite(log, {index}, new, keep_unreleased=True), parsed, since, prefix)
    return with_released_as(out, version, line), f'[{candidate.label}] made final as [{version}]{note}'


def replaced_candidates(reader, fmt, rev, version):
    """The labels of the candidates a release of version on rev replaces, oldest first: the candidate tags of the
    format's series below version that rev holds and no final tag holds (never released themselves)."""
    held = set(reader.merged(rev))
    below = [t for t in fmt.tags if t.candidate and t.prefix == fmt.prefix and t.version < version and t.name in held]
    if not below:
        return []
    released = set()
    for final in (t for t in fmt.tags if not t.candidate and t.name in held):
        released |= set(reader.merged(f'refs/tags/{final.name}'))
    found = sorted((t for t in below if t.name not in released), key=Tag.key)
    return [t.name[len(t.prefix) :] for t in found]


def previous_final(reader, fmt, rev, version):
    """The previous final version of a release of version on rev: the highest final tag of the format's series below
    version that rev holds, as a tuple; None when there is none."""
    held = set(reader.merged(rev))
    finals = [t for t in fmt.tags if not t.candidate and t.prefix == fmt.prefix and t.version < version]
    return max((t.version for t in finals if t.name in held), default=None)


def add_entry(text, category, entry, label=None):
    """The changelog with the list item "- <entry>" last in the category of a section (Unreleased, added on top when
    missing; or the section of label), the category added first in the section when it has none (last in a released
    group, whose bold title stays first); returns (text, note). The same item already in that section: the text
    unchanged."""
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
    if label is None and Draft(log).form == 'group':
        raise Refused('the Unreleased section is in group form: an entry goes into a group (--group, --size)')
    nl, item = log.newline, f'- {entry.strip()}'
    where = f'[{section.label or UNRELEASED}]'
    body = range(section.start + 1, section.end)
    if any(log.lines[i].rstrip('\r\n') == item for i in body):
        return log.bom + ''.join(log.lines), f'already done: the entry is in {where}'
    found = ((i, CATEGORY_RE.fullmatch(log.lines[i].rstrip('\r\n'))) for i in body)
    heading = next((i for i, match in found if match and match['name'] == category), None)
    if heading is None and label is not None and grouped_title(log.body(section)) is not None:
        # A released group (its title in bold first): the new category goes last, so the title stays first.
        last = max((i for i in body if log.lines[i].strip()), default=section.start)
        at, new = last + 1, [nl, f'### {category}{nl}', nl, item + nl]
        if not log.lines[last].endswith(('\n', '\r')):
            new.insert(0, nl)
    elif heading is None:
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


def add_group_entry(text, title, size, entry, category=None):
    """The changelog with the list item "- <entry>" in the group title of an Unreleased in group form (the group
    created on top when missing; a patch group given minor grows, never shrinks): last of its summary, or of its
    category (#### <name>) when given. Returns (text, note); the same item already in the group: the text unchanged.
    Refused on an Unreleased in category form with entries, or one that cannot be read."""
    for option, value in (('--group', title), ('--text', entry)):
        if not value.strip() or '\n' in value or '\r' in value:
            raise Usage(f'{option} must be one line, not empty')
    if size not in SIZES:
        raise Usage(f'--size must be minor or patch, not {size}')
    if category is not None and category not in GROUP_CATEGORIES:
        raise Usage(f'--category of a group must be one of {", ".join(GROUP_CATEGORIES)}, not {category}')
    title, item = title.strip(), f'- {entry.strip()}'
    log = Changelog(text)
    if not log.unreleased():
        log = Changelog(rewrite(log, keep_unreleased=True))
    draft = Draft(log)
    draft.require()
    if draft.form == 'category':
        raise Refused('the Unreleased section is in category form, with entries: a group goes only into an '
                      'Unreleased in group form, or an empty one')  # fmt: skip
    group = next((g for g in draft.groups if g.title == title), None)
    if group and group.has(item):
        return log.bom + ''.join(log.lines), f'already done: the entry is in the group {title}'
    if group is None:
        group = Group(title, size)
        draft.groups.insert(0, group)
    elif size == 'minor':
        group.size = 'minor'
    group.add(category or '', [item], log.newline)
    where = f'#### {category} of ' if category else 'the summary of '
    return draft.text(), f'entry added under {where}the group {title} ({group.size})'


def is_transition(subject):
    """True for the subject of a transition commit of the index (a move of a request or plan, its archive): never an
    entry of a changelog."""
    return bool(TRANSITION_RE.match(subject.strip()))


def last_final_version(fmt, log):
    """The (version, where) of the last final version: the higher of its tag and the newest final section, which a
    changelog update numbers with no tag; else 0.0.0."""
    tag, section = fmt.last(False), log.find('final')
    if tag and not (section and section.version > tag.version):
        return tag.version, f'last final tag {tag.name}'
    if section:
        above = f'above the last final tag {tag.name}' if tag else 'no final tag'
        return section.version, f'newest final section [{section.label}] ({above})'
    return (0, 0, 0), 'no final version yet (0.0.0)'


def propose(text, fmt, explicit=None, major=False):
    """The next candidate as a dict: version, reason, rc number, tags, label and the note of a breaking change;
    raises Refused when nothing is to release, the version goes back or raises the major without major (the human
    asked for it)."""
    log = Changelog(text)
    draft = Draft(log)
    draft.require()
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
    if draft.form == 'group':
        return propose_groups(draft, fmt, (base, where), cycle, explicit, major)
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


def propose_groups(draft, fmt, last, cycle, explicit, major):
    """propose for an Unreleased in group form: each group numbered from the newest version of the series (the cycle
    in QA, else the last final, a (version, where)), the top one the candidate; --version must be that top."""
    base, where = last
    start = cycle if cycle and cycle > base else base
    numbered = number_groups(draft.groups, start, major)
    version = numbered[0][2]
    if explicit:
        given = parse_version(explicit)
        if not given:
            raise Usage(f'--version must be X.Y.Z, not {explicit}')
        if given != version:
            raise Refused(f'--version {explicit} is not the version the groups make: {show_version(version)} '
                          f'({listing(numbered)})')  # fmt: skip
    check_major(version, base, start, major, show_version(version))
    origin = f'the cycle in QA ({show_version(start)})' if start != base else where
    levels = [level for _, level, _, _ in numbered]
    number = max((t.number for t in fmt.tags if t.candidate and t.version == version), default=0) + 1
    breaking = any(b for _, _, _, b in numbered)
    return {
        'version': show_version(version),
        'reason': f'{len(numbered)} group(s) from {origin}, bottom up: {listing(numbered)}',
        'bump': 'major' if major else ('minor' if 'minor' in levels else 'patch'),
        'note': BREAKING_NOTE if breaking and not major else None,
        'cycle': 'same' if cycle == version else 'new',
        'rc': number,
        'candidate_tag': fmt.candidate_tag(version, number),
        'candidate_label': fmt.candidate_label(version, number),
        'final_tag': fmt.final_tag(version),
        'groups': [{'title': g.title, 'size': level, 'version': show_version(v)} for g, level, v, _ in numbered],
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

    def merged(self, rev):
        """The tag names whose commits rev holds."""
        code, out = self.run('--no-optional-locks', 'tag', '--list', '--merged', rev)
        if code != 0:
            raise Refused(f'git tag --merged {rev} failed in {self.repo}')
        return out.split()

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
    lines += [f'group: {g["version"]} {g["size"]} {g["title"]}' for g in data.get('groups', [])]
    emit(data, args.json, lines)
    return EXIT_OK


def default_prefix(args):
    """The --prefix given, else the prefix of the final template of scripts/git-flow.json "versions" (v)."""
    if args.prefix is not None:
        return args.prefix
    return split_template(gf.load_flow(args.flow_file).versions['final'])[0]


def cmd_to_rc(args):
    """Prints the changelog with Unreleased released as a candidate."""
    text, note = to_rc(read_lines(args.changelog), args.label, args.date, args.major, default_prefix(args))
    write_text(text)
    print(note, file=sys.stderr)
    return EXIT_OK


def cmd_to_final(args):
    """Prints the changelog with the candidate made final."""
    replaces = [label.strip() for label in (args.replaces or '').split(',') if label.strip()]
    for label in replaces:
        tag = parse_tag(label)
        if not tag or not tag.candidate or tag.prefix:
            raise Usage(f'--replaces takes candidate labels X.Y.Z<marker>N, comma separated, not {label}')
    since = None
    if args.since:
        since = parse_version(args.since)
        if not since:
            raise Usage(f'--since must be X.Y.Z, not {args.since}')
    text, note = to_final(read_lines(args.changelog), args.version, args.date, default_prefix(args), replaces, since)
    write_text(text)
    print(note, file=sys.stderr)
    return EXIT_OK


def cmd_entry(args):
    """Prints the changelog with the entry added: into a group (--group, --size), or under a category."""
    if args.group is not None:
        if args.size is None or args.section is not None:
            raise Usage('entry --group needs --size minor|patch, and takes no --section')
        text, note = add_group_entry(read_lines(args.changelog), args.group, args.size, args.text, args.category)
    else:
        if args.category is None or args.size is not None:
            raise Usage('entry needs --category <name>, or --group <title> --size minor|patch')
        text, note = add_entry(read_lines(args.changelog), args.category, args.text, args.section)
    write_text(text)
    print(note, file=sys.stderr)
    return EXIT_OK


def cmd_check(args):
    """Prints each problem of the Unreleased of a changelog as <file>:<line>: <reason>; exit 1 when there is one."""
    problems = check_text(read_lines(args.changelog), args.groups)
    for index, reason in problems:
        print(f'{args.changelog}:{index + 1}: {reason}')
    if problems:
        return EXIT_REFUSED
    print(f'{args.changelog}: ok')
    return EXIT_OK


def cmd_replaced(args):
    """Prints the labels of the candidates a release replaces, comma separated."""
    version = parse_version(args.version)
    if not version:
        raise Usage(f'--version must be X.Y.Z, not {args.version}')
    reader = Reader(args.repo)
    fmt = tag_format(reader.tags(), gf.load_flow(args.flow_file).versions, args.prefix)
    if not reader.commit(args.rev):
        raise Refused(f'no commit {args.rev} in {args.repo}')
    print(','.join(replaced_candidates(reader, fmt, args.rev, version)))
    return EXIT_OK


def cmd_previous(args):
    """Prints the previous final version of a release, or an empty line."""
    version = parse_version(args.version)
    if not version:
        raise Usage(f'--version must be X.Y.Z, not {args.version}')
    reader = Reader(args.repo)
    fmt = tag_format(reader.tags(), gf.load_flow(args.flow_file).versions, args.prefix)
    if not reader.commit(args.rev):
        raise Refused(f'no commit {args.rev} in {args.repo}')
    found = previous_final(reader, fmt, args.rev, version)
    print(show_version(found) if found else '')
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
        else:
            sub.add_argument('--replaces')
            sub.add_argument('--since')
        sub.add_argument('--prefix')
        sub.add_argument('changelog')
    for name in ('replaced', 'previous'):
        sub = commands.add_parser(name, add_help=False)
        sub.add_argument('--repo', required=True)
        sub.add_argument('--rev', required=True)
        sub.add_argument('--version', required=True)
        sub.add_argument('--prefix')
    sub = commands.add_parser('entry', add_help=False)
    sub.add_argument('--category')
    sub.add_argument('--group')
    sub.add_argument('--size')
    sub.add_argument('--text', required=True)
    sub.add_argument('--section')
    sub.add_argument('changelog')
    sub = commands.add_parser('check', add_help=False)
    sub.add_argument('--groups', action='store_true')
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
    'check': cmd_check,
    'replaced': cmd_replaced,
    'previous': cmd_previous,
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
