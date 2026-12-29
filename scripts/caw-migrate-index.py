"""The one move of maintainers/ to the index (index-json part 4, "Decided at the warnings board"): run once by the
owner, on developer, right after the /caw-merge of index-json part 5. Agents never run it: a Claude Code session may
run --dry-run and read its log; the run itself is refused inside a session (python3 -I workspace/scripts/git-flow.py
session) and runs from a terminal outside Claude Code.

Usage: python3 -I -B scripts/caw-migrate-index.py --dry-run [--answers <file>]
       python3 -I -B scripts/caw-migrate-index.py [--answers <file>]
       python3 -I -B scripts/caw-migrate-index.py --help

It reads the old layout of maintainers/ (requests/*.md, requests/doing/, qa/, done/, plans/*.md, the tables and Round
lines of requests/README.md and plans/README.md, the header lines of each file) and git, with the owner's answers
(scripts/caw-migrate-index/answers.json, committed with this script), and computes the whole migration: every file
moved to the folder of its status as a rename, one index.json per collection (requests/, plans/, archive/), the
header lines removed, and the four READMEs of maintainers/ written from scripts/caw-migrate-index/readmes/ (the text of
the index layout; the old tables are read first). The indexes are written and checked through the product's script,
workspace/scripts/index.py, imported: its writes (write_index, move_file) and its check (check_state).

--dry-run   Writes nothing, fetches nothing: prints the log below, with the migration applied to a scratch copy of
            maintainers/ outside the repository and the index check run there, then removed. Exit 0 when the run
            would go through, else 1, saying why.
(no option) The run: refused, writing nothing, unless the checkout is on developer, nothing is uncommitted (untracked
            included) and HEAD is origin/developer after a git fetch origin; refused while a question is open or a
            problem is found, or when the scratch copy fails the check. Then it writes maintainers/, runs the check
            there, makes one commit by path of maintainers/, "chore(requests): migrate maintainers to the index", and
            pushes developer to origin, a plain fast-forward (never forced). Any failure after the first write (the
            check, the commit, the push refused because origin/developer moved) rolls back: git reset --hard to the
            commit it started from and git clean of maintainers/ (the tree was clean), nothing pushed, exit 1.
--answers <file>  The answers file (default scripts/caw-migrate-index/answers.json), outside maintainers/.

What it decides, from the old layout:
  requests/*.md -> to-do/ (ready: its README table, Ready true, Ideas false; else its **State:** ready or idea),
  doing/ stays (branch: its start commit "start <x> in <branch>", else the one remote branch origin/<type>/<name>;
  type: the branch's prefix), qa/ -> dev/, or qa/ or main/ when a candidate (X.Y.Z-rc.N) or a final (X.Y.Z) version
  tag holds its sha, done/ -> main/, or archive/dropped/ when its README row says incorporated into, absorbed into,
  folded into or replaced by (by: the last request the row names; reason: the row); plans/*.md -> planning/ (a row of
  the README's pending table, or a status line saying draft or ready) or promoted/ (request: the first request its
  README row or status line names).
  Each entry: summary (the file's first heading, without "Functional request:", "Feature:", "Adjustment:" or "Fix:"),
  created (the first commit of a file of its name in a folder of its collection), since and history (its creation
  at that commit, then the allowed transitions to its status at the commit of developer's first-parent line that
  brought the file where it is), round (README), criticality of a plan (README or its status line), plan of a request
  ("design" before a plans/<x>.md in its header or README row, else the plan whose request it is), repos of a
  delivered request ([{"name": "claude-cli-agents-workspace", "sha": ...}]: on the first-parent line of
  origin/developer, the first commit that brought its file to requests/qa/ or done/, the merged side of a merge),
  after and notWith (below).
  Removed: a request's **Project:** and **State:** sentences, a plan's Status: and Criticality: sentences (each from
  its label to the first period followed by a space or the paragraph's end, in the paragraphs before the first
  level-2 heading; a paragraph left empty goes), and anywhere outside a fence a line "Published in qa <tags>",
  "Released in <tag>..." or "Merge into developer pending.".
  Dependencies, of a request not dropped, from its header and its README note: "after", "runs after", "needs" and
  "depends on" followed by backticked names (after), "before" (the named request comes after this one), "never at
  the same time as" (notWith). A part <x>-part-N comes after <x>-part-(N-1), required.
  Never invented: what it cannot determine is an open question, answered in the answers file, {"<id>": "<answer>"}:
    after:<request>:<name>      required | suggested | none | <request> required|suggested (a name that is no
                                request needs the last form)
    notWith:<request>:<name>    <request> | none (a name that is no request)
    created:<kind>:<name>       YYYY-MM-DD (a file with no commit)
    plan:<name>                 planning | promoted <request> | dropped [<reason>] (a plan naming no request, not
                                pending)
    sha:<name>                  <commit> | none (a delivered request with no merge on origin/developer)
    branch:<name>               <branch> | none (a request in doing)
    done:<name>                 main | dropped [<by>] (a request of done/ whose row says neither)
    ready:<name>                true | false (a request in to-do with no row and no **State:**)
  and the owner's decisions it cannot read anywhere, never asked:
    drop:<name>                 <reason>: a request of requests/*.md goes to archive/dropped/ (to-do -> dropped),
                                with that reason
    field:<kind>:<name>:<field> a value as index.py set takes it (JSON or text; null removes it), for any field set
                                changes: the whole after or notWith of a request is given this way, and replaces what
                                its text says
  An answer of the wrong form is a problem; an answer no question used is named.

The log, the same for both: "checkout:" (branch, uncommitted files, HEAD against origin/developer, as of the last
fetch in a dry run), "problem:" and "open <id>: <question> -- suggested: <answer>" lines, then one "move: <from> ->
<to>" per file, one "entry: <kind>:<name> <collection> <its fields as JSON>" per entry, one "removed: <path>: <text>"
per header sentence or status line, per README "readme: <path> from <template>" with the headings of the sections
it no longer has and the unified diff, "unset:" (the optional fields left unset), "note: answers not used:", the
check of the scratch copy ("check (scratch copy): OK" or its FAIL lines), and "summary: ...". The run adds
"committed: <sha> <subject>" and "pushed: developer <sha>", or "rolled back: ...". Already on the index (an
index.json under maintainers/): "already: maintainers/ is on the index; nothing to change", exit 0.

Exit codes: 0 done (or the dry run would go through, or already); 1 refused (a session, the checkout, a question, a
problem, the check, the commit or the push); 2 usage.

Examples:
  python3 -I -B scripts/caw-migrate-index.py --dry-run > tmp/migrate-dry-run.log
  python3 -I -B scripts/caw-migrate-index.py
"""

import datetime
import difflib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location('index_script', ROOT / 'workspace' / 'scripts' / 'index.py')
ix = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ix)

COMMON_SPEC = importlib.util.spec_from_file_location('caw_common', ROOT / 'scripts' / 'lib' / 'caw_common.py')
caw_common = importlib.util.module_from_spec(COMMON_SPEC)
COMMON_SPEC.loader.exec_module(caw_common)

EXIT_OK, EXIT_FAILED, EXIT_USAGE = 0, 1, 2
DATA = 'maintainers'
# The name the requests of this repository record in repos: the name of its clone (scripts/lib/caw_common.py
# CLONE_NAME).
REPO_NAME = caw_common.CLONE_NAME
ANSWERS = 'scripts/caw-migrate-index/answers.json'
READMES = 'scripts/caw-migrate-index/readmes'
TEMPLATE_SUFFIX = '.in'
BASE = 'origin/developer'
BRANCH = 'developer'
SUBJECT = 'chore(requests): migrate maintainers to the index'

# The header labels that leave the files: of a request, of a plan (its status line). Longest first.
HEADER_LABELS = {
    'request': ('**Project:**', '**State:**'),
    'plan': ('**Status:**', 'Status:', '**Criticality:**', 'Criticality:'),
}
SENTENCE_END_RE = re.compile(r'\.(?=\s|$)')
STATUS_LINE_RE = re.compile(
    r'^(?:Published in qa \S.*|Released in \S*[0-9]+\.[0-9]+\.[0-9]+.*|Merge into developer pending\.)\s*$'
)
FENCE_RE = re.compile(r'^\s*(```|~~~)')
H1_RE = re.compile(r'^#\s+(.+?)\s*#*\s*$')
H2_RE = re.compile(r'^##\s')
TITLE_PREFIX_RE = re.compile(r'^(?:functional request|feature|adjustment|fix)\s*:\s*', re.IGNORECASE)
TABLE_ROW_RE = re.compile(r'^\s*\|(.*)\|\s*$')
TABLE_RULE_RE = re.compile(r'^[\s|:-]*-{3,}[\s|:-]*$')
ROUND_LINE_RE = re.compile(r'^Round\s+([0-9]+)\s*:(.*)$')
TICKED_RE = re.compile(r'`([^`\n]+)`')
_NAMES = r'((?:`[^`\n]+`(?:\s*,\s*(?:and\s+|or\s+)?|\s+and\s+|\s+or\s+)?)+)'
AFTER_RE = re.compile(r'\b(?:depends on:?|runs after|after|needs)\s+' + _NAMES, re.IGNORECASE)
BEFORE_RE = re.compile(r'\bbefore\s+' + _NAMES, re.IGNORECASE)
NOT_WITH_RE = re.compile(r'\bnever (?:at the same time as|together with|in parallel with)\s+' + _NAMES, re.IGNORECASE)
REQUIRED_HINT_RE = re.compile(r'^[^.;]{0,160}?\(required\b', re.IGNORECASE)
ABSORBED_RE = re.compile(r'\b(?:incorporated into|absorbed into|folded into|replaced by)\b', re.IGNORECASE)
VERSION_WORD_RE = re.compile(r'\b[A-Za-z]*[0-9]+\.[0-9]+\.[0-9]+\b')
DESIGN_RE = re.compile(
    r'\bdesign\b[*:]*\s*`?(?:[A-Za-z0-9._-]+/)?plans/([A-Za-z0-9][A-Za-z0-9._-]*)\.md', re.IGNORECASE
)
REQUEST_PATH_RE = re.compile(r'(?:^|[\s`(])(?:[A-Za-z0-9._-]+/)?requests/(?:[a-z-]+/)?([A-Za-z0-9][A-Za-z0-9._-]*)\.md')
START_SUBJECT_RE = re.compile(r'^chore\(requests\): start \S+ in (\S+)$')
PART_RE = re.compile(r'^(.+)-part-([0-9]+)$')
DATE_RE = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}')
ORDERS = ('required', 'suggested')
# The statuses of a delivered request: those of the product's index that satisfy a required after (ix.SATISFIED), but
# archived, which is no folder of a request.
DELIVERED = tuple(status for status in ix.SATISFIED if status in ix.STATUSES['request'])


class Refused(Exception):
    """A refused run: exit 1."""


class Usage(Exception):
    """A usage error: exit 2."""


# ---------------------------------------------------------------------------------------------------------------------
# Text


def utc_at(stamp):
    """The history at of a unix time, in UTC."""
    return datetime.datetime.fromtimestamp(int(stamp), datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def stamps(out):
    """The unix times a git log --format=%ct printed."""
    return [int(t) for t in (out or '').split() if t.isdigit()]


def fenced_lines(lines):
    """Per line, True when it is inside (or opens or closes) a fenced code block."""
    inside, flags = False, []
    for text in lines:
        fence = FENCE_RE.match(text) is not None
        flags.append(inside or fence)
        if fence:
            inside = not inside
    return flags


def header_end(lines, fenced):
    """The index of the first level-2 heading outside a fence: the header is what comes before it."""
    return next((i for i, text in enumerate(lines) if not fenced[i] and H2_RE.match(text)), len(lines))


def md_title(text, name):
    """The summary of a file: its first-level heading without the request-kind prefix, else the name."""
    lines = text.split('\n')
    fenced = fenced_lines(lines)
    for pos, line in enumerate(lines):
        found = None if fenced[pos] else H1_RE.match(line)
        if found:
            return TITLE_PREFIX_RE.sub('', found.group(1)).strip() or name
    return name


def header_text(text):
    """The header of a file (before its first level-2 heading) as one line."""
    lines = text.split('\n')
    return ' '.join(lines[: header_end(lines, fenced_lines(lines))])


def one_line(text):
    """A text with its runs of white space made one space."""
    return ' '.join(text.split())


def strip_labels(text, labels):
    """(the rest, the sentences removed) of a paragraph whose start holds labelled sentences: each "<label> ... ." at
    its start, up to the first period followed by a space or the end, goes, again while the rest starts with one."""
    removed = []
    rest = text
    while True:
        rest = rest.lstrip()
        label = next((lab for lab in labels if rest.startswith(lab)), None)
        if label is None:
            return rest, removed
        end = SENTENCE_END_RE.search(rest, len(label))
        removed.append(one_line(rest[: end.end()] if end else rest))
        rest = rest[end.end() :] if end else ''


def strip_file(kind, text):
    """(the new text, the texts removed) of an item file: the labelled status sentences of its header paragraphs
    (a request: **Project:** and **State:**; a plan: Status: and Criticality:), and anywhere outside a fence a line
    "Published in qa <tags>", "Released in <tag> ..." or "Merge into developer pending."; a paragraph left empty goes
    with one blank line next to it. Nothing else changes."""
    lines = text.split('\n')
    fenced = fenced_lines(lines)
    end = header_end(lines, fenced)
    out, removed, pos = [], [], 0
    while pos < len(lines):
        if lines[pos].strip() == '' or fenced[pos]:
            out.append(lines[pos])
            pos += 1
            continue
        stop = pos
        while stop < len(lines) and lines[stop].strip() != '' and not fenced[stop]:
            stop += 1
        block = lines[pos:stop]
        if pos < end:
            rest, gone = strip_labels('\n'.join(block), HEADER_LABELS[kind])
            if gone:
                removed += gone
                block = rest.split('\n') if rest else []
        kept = [b for b in block if not STATUS_LINE_RE.match(b)]
        removed += [b.strip() for b in block if STATUS_LINE_RE.match(b)]
        if kept:
            out += kept
        elif stop < len(lines) and lines[stop].strip() == '':
            stop += 1  # the blank line after the paragraph goes with it
        elif out and out[-1].strip() == '':
            out.pop()
        pos = stop
    return '\n'.join(out), removed


def table_cells(row):
    """The cells of a markdown table row, an escaped | kept."""
    inner = TABLE_ROW_RE.match(row).group(1)
    return [c.replace('\\|', '|').strip() for c in re.split(r'(?<!\\)\|', inner)]


def ticked_name(token):
    """The item name a backticked token gives: x, x.md or a path to x.md; None for anything else."""
    token = token.strip()
    if not token or ' ' in token or token.startswith('/'):
        return None
    base = token.rsplit('/', 1)[-1]
    if '/' in token and not base.endswith('.md'):
        return None
    base = base[:-3] if base.endswith('.md') else base
    return base if ix.NAME_RE.fullmatch(base) else None


def readme_sections(text):
    """The tables of a README with the heading over each, and its "Round N: `x`" lines:
    ([{heading, headers (lower case), rows}], {name: round})."""
    tables, rounds, heading = [], {}, ''
    lines = text.split('\n')
    fenced = fenced_lines(lines)
    pos = 0
    while pos < len(lines):
        text_ = lines[pos]
        if fenced[pos]:
            pos += 1
            continue
        found = ix.HEADING_RE.match(text_)
        if found:
            heading = text_[len(found.group(0)) :].strip()
        round_ = ROUND_LINE_RE.match(text_.strip())
        if round_:
            for token in TICKED_RE.findall(round_.group(2)):
                name = ticked_name(token)
                if name:
                    rounds.setdefault(name, int(round_.group(1)))
        if TABLE_ROW_RE.match(text_) and pos + 1 < len(lines) and TABLE_RULE_RE.match(lines[pos + 1]):
            headers = [c.strip('`').lower() for c in table_cells(text_)]
            rows, pos = [], pos + 2
            while pos < len(lines) and TABLE_ROW_RE.match(lines[pos]):
                rows.append(table_cells(lines[pos]))
                pos += 1
            tables.append({'heading': heading, 'headers': headers, 'rows': rows})
            continue
        pos += 1
    return tables, rounds


def headings(text):
    """The headings of a markdown text, outside fences, without their marks."""
    lines = text.split('\n')
    fenced = fenced_lines(lines)
    return [t.lstrip('#').strip() for i, t in enumerate(lines) if not fenced[i] and ix.HEADING_RE.match(t)]


def dependencies_in(text):
    """The dependencies a text states, as (kind, [names], required hint, snippet): after (after, needs, depends on,
    runs after), before (the others come after it) and notWith (never at the same time as)."""
    found = []
    for kind, pattern in (('after', AFTER_RE), ('before', BEFORE_RE), ('notWith', NOT_WITH_RE)):
        for match in pattern.finditer(text):
            names = [n for n in (ticked_name(t) for t in TICKED_RE.findall(match.group(1))) if n]
            if names:
                hint = REQUIRED_HINT_RE.match(text[match.end() :]) is not None
                snippet = ' '.join(match.group(0).split())
                found.append((kind, names, hint, snippet[:120]))
    return found


def transition_path(kind, source, target):
    """The statuses from source to target through allowed transitions (the shortest), None when there is none."""
    paths, seen = [[source]], {source}
    while paths:
        trail = paths.pop(0)
        if trail[-1] == target:
            return trail
        for nxt in ix.TRANSITIONS[kind].get(trail[-1], ()):
            if nxt not in seen and nxt != 'archived':
                seen.add(nxt)
                paths.append(trail + [nxt])
    return None


def write_text(path, text):
    """Writes a file through a temporary file and a rename, keeping its mode."""
    mode = os.stat(path).st_mode & 0o7777 if os.path.exists(path) else 0o644
    temporary = os.path.join(os.path.dirname(path), f'.{os.path.basename(path)}.{os.getpid()}.tmp')
    with open(temporary, 'w', encoding='utf-8', newline='') as handle:
        handle.write(text)
    os.chmod(temporary, mode)
    os.replace(temporary, path)


def migrate_entry(ctx, kind, name, status, created_at, moved_at, fields):
    """A new entry: its fields, its creation at created_at and the allowed transitions to its status at moved_at."""
    initial = ix.INITIAL[kind]
    trail = transition_path(kind, initial, status)
    history = [{'at': created_at, 'event': 'status', 'from': None, 'to': initial}]
    history += [{'at': moved_at, 'event': 'status', 'from': a, 'to': b} for a, b in zip(trail, trail[1:])]
    since = (moved_at if status != initial else created_at)[:10]
    return {'kind': kind, 'name': name, 'path': ix.expected_path(ctx, kind, name, status), 'status': status, **fields,
            'created': created_at[:10], 'since': since, 'history': history}  # fmt: skip


def order_suggestion(dependent_status, target_status, required_hint):
    """The order suggested for a dependency: suggested when it is already broken (the dependent started or was
    delivered while the other is not delivered), else required when its text says so, else suggested."""
    if dependent_status != 'to-do' and target_status not in ix.SATISFIED:
        return 'suggested'
    return 'required' if required_hint else 'suggested'


def parse_dependency_answer(value, names):
    """(name or None, order) of an answer to after:<x>:<y>: required, suggested, none, or <request> <order>; None when
    it is none of them."""
    if value in ORDERS:
        return None, value
    if value == 'none':
        return None, 'none'
    target, _sep, order = value.partition(' ')
    if target in names and order in ORDERS:
        return target, order
    return None


# ---------------------------------------------------------------------------------------------------------------------
# The migration, computed whole


class Migration:
    """One computation: what is on disk and in git, the answers given, what it found open, and the result."""

    def __init__(self, ctx, top, answers, templates):
        """Keeps the run's context: the data root's Context, the top of its git repository, the answers and the
        folder of the README templates; reads nothing yet."""
        self.ctx, self.top, self.answers, self.templates = ctx, top, answers, templates
        prefix = os.path.relpath(os.path.realpath(ctx.parent), top).replace(os.sep, '/')
        self.prefix = '' if prefix == '.' else prefix + '/'
        self.base = next((r for r in (BASE, BRANCH) if ix.git(['rev-parse', '-q', '--verify', f'{r}^{{commit}}'],
                                                               top)), None)  # fmt: skip
        self.asks, self.problems, self.used = [], [], set()
        self.texts, self.answered = {}, set()

    # Answers and questions

    def ask(self, qid, question, suggestion):
        """The answer given to an open question, else None after recording the question."""
        if qid in self.answers:
            self.used.add(qid)
            return self.answers[qid]
        self.asks.append((qid, question, suggestion))
        return None

    def bad(self, qid, value, allowed):
        """Records an answer that is not one of the allowed forms."""
        self.problems.append(f'answer {qid}: {value!r} is not {allowed}')

    # Git

    def gpath(self, rel):
        """A path relative to the folder above the data root, as git names it from the top of the repository."""
        return self.prefix + rel

    def first_at(self, kind, name):
        """When a file of that name was first committed in any folder of its collection, the old layout's and the
        new's (so its moves between them are followed, never a rename to another name); None: not in git."""
        coll = ix.ACTIVE[kind]
        folders = ['', *ix.STATUSES[kind], *(('done',) if kind == 'request' else ()), f'../archive/{coll}',
                   '../archive/dropped']  # fmt: skip
        paths = [self.gpath(os.path.normpath(f'{self.ctx.top}/{coll}/{f}/{name}.md').replace(os.sep, '/'))
                 for f in folders]  # fmt: skip
        found = stamps(ix.git(['log', '--no-renames', '--diff-filter=A', '--format=%ct', 'HEAD', '--', *paths],
                              self.top))  # fmt: skip
        return utc_at(min(found)) if found else None

    def arrived_at(self, rel):
        """When the file last arrived at that very path on the first-parent line of HEAD (developer's own line, so a
        work branch that moved it away and back counts as the merge that brought it); None: not in git."""
        args = ['log', '--first-parent', '--diff-merges=first-parent', '--no-renames', '--diff-filter=A',
                '--format=%ct', 'HEAD', '--', self.gpath(rel)]  # fmt: skip
        found = stamps(ix.git(args, self.top))
        return utc_at(max(found)) if found else None

    def history_ref(self):
        """The commit whose first-parent line holds the merges: the base, or HEAD when the base is an ancestor of it
        (a work branch ahead of developer, before its fast-forward: the dry run then judges what developer will
        hold). The run itself is on developer equal to the base, so both are the same commit there."""
        if self.base is None:
            return None
        ahead = ix.git(['merge-base', '--is-ancestor', self.base, 'HEAD'], self.top)
        return 'HEAD' if ahead is not None else self.base

    def base_sha(self, name):
        """The sha a request's merge recorded, from git: on the first-parent line of the base (history_ref), the first
        commit that brought its file to requests/qa/ or done/; a merge gives its merged side, the commit it merged.
        None: no base, or no such commit."""
        ref = self.history_ref()
        if ref is None:
            return None
        paths = [self.gpath(f'{self.ctx.top}/requests/{f}/{name}.md') for f in ('qa', 'done')]
        args = ['log', '--first-parent', '--diff-merges=first-parent', '--no-renames', '--diff-filter=A', '--no-patch']
        out = ix.git([*args, '--format=@@ %H %P', ref, '--', *paths], self.top)
        records = [r.split()[1:] for r in (out or '').splitlines() if r.startswith('@@ ')]
        if not records:
            return None
        first = records[-1]
        return first[2] if len(first) > 2 else first[0]

    def tag_status(self, sha):
        """dev, qa or main by the version tags holding a sha: a final tag (X.Y.Z) main, a candidate (X.Y.Z-rc.N) qa."""
        out = ix.git(['tag', '--contains', sha], self.top) or ''
        tags = [t for t in out.split() if ix.VERSION_TAG_RE.fullmatch(t)]
        if any('-rc.' not in t for t in tags):
            return 'main'
        return 'qa' if tags else 'dev'

    def start_branch(self, name):
        """The branch a request in doing works on: its start commit's subject ("start <x> in <branch>"), else the
        one remote branch origin/<type>/<name>; None when neither says."""
        rel = self.gpath(f'{self.ctx.top}/requests/doing/{name}.md')
        out = ix.git(['log', '-1', '--no-renames', '--diff-filter=A', '--format=%s', 'HEAD', '--', rel], self.top)
        found = START_SUBJECT_RE.match((out or '').strip())
        if found:
            return found.group(1)
        refs = (ix.git(['for-each-ref', '--format=%(refname:short)', 'refs/remotes/origin/'], self.top) or '').split()
        types = self.ctx.schema['$defs']['type']['enum']
        hits = [r[len('origin/') :] for r in refs if r.split('/')[1:] in ([t, name] for t in types)]
        return hits[0] if len(hits) == 1 else None

    def commit_of(self, value):
        """The full sha of a commit an answer names, or None."""
        if not re.fullmatch(r'[0-9a-f]{7,40}', value):
            return None
        out = ix.git(['rev-parse', '-q', '--verify', f'{value}^{{commit}}'], self.top)
        return out.strip() if out else None

    # Files

    def text(self, rel):
        """The text of a file of the data root (read once)."""
        if rel not in self.texts:
            self.texts[rel] = ix.read_text(self.ctx.absolute(rel)) or ''
        return self.texts[rel]

    def survey(self):
        """{(kind, name): [(path, location)]} of every item file: requests/*.md (old-to-do), requests/done/
        (old-done), plans/*.md (old-plan), the status folders, the archive (a problem: no entry can explain it)."""
        top, found = self.ctx.top, {}

        def add(kind, name, rel, loc):
            """Records one file."""
            if not ix.NAME_RE.fullmatch(name):
                self.problems.append(f'{rel}: {name!r} is not an item name')
                return
            found.setdefault((kind, name), []).append((rel, loc))

        for kind, folder, loc in (('request', 'requests', 'old-to-do'), ('request', 'requests/done', 'old-done'),
                                  ('plan', 'plans', 'old-plan')):  # fmt: skip
            directory = os.path.join(self.ctx.root, *folder.split('/'))
            if os.path.isdir(directory) and not os.path.islink(directory):
                for entry in sorted(os.scandir(directory), key=lambda e: e.name):
                    if (
                        entry.name.endswith('.md')
                        and entry.name != 'README.md'
                        and entry.is_file(follow_symlinks=False)
                    ):
                        add(kind, entry.name[:-3], f'{top}/{folder}/{entry.name}', loc)
        for rel in sorted(ix.scan_files(self.ctx)):
            parts = rel.split('/')
            coll, status, name = parts[1], parts[2], parts[3][:-3]
            if coll == 'archive':
                self.problems.append(f'{rel} is in the archive with no entry: an archived file is never guessed')
            else:
                add('request' if coll == 'requests' else 'plan', name, rel, status)
        return found

    def readmes(self):
        """What the two READMEs say, while their tables are there: the rows of the requests and of the plans, the
        Round lines."""
        requests, plans = {}, {}
        text = ix.read_text(os.path.join(self.ctx.root, 'requests', 'README.md')) or ''
        tables, rounds = readme_sections(text)
        for table in tables:
            heads = table['headers']
            if 'request' not in heads:
                continue
            heading = table['heading'].lower()
            ready = False if 'idea' in heading else True if 'ready' in heading else None
            notes = [
                i for i, h in enumerate(heads) if h in ('notes', 'what it fixes', 'what is missing', 'released in')
            ]
            for row in table['rows']:
                cells = row + [''] * (len(heads) - len(row))
                names = [n for n in (ticked_name(t) for t in TICKED_RE.findall(cells[heads.index('request')])) if n]
                if not names:
                    continue
                round_ = cells[heads.index('round')].strip() if 'round' in heads else ''
                info = requests.setdefault(names[0], {})
                info.setdefault('ready', ready)
                if round_.isdigit():
                    info.setdefault('round', int(round_))
                info.setdefault('note', ' '.join(cells[i] for i in notes).strip())
                info.setdefault('done', 'done' in heading)
        for name, round_ in rounds.items():
            requests.setdefault(name, {}).setdefault('round', round_)
        tables, _rounds = readme_sections(ix.read_text(os.path.join(self.ctx.root, 'plans', 'README.md')) or '')
        for table in tables:
            heads = table['headers']
            if 'plan' not in heads:
                continue
            for row in table['rows']:
                cells = row + [''] * (len(heads) - len(row))
                names = [n for n in (ticked_name(t) for t in TICKED_RE.findall(cells[heads.index('plan')])) if n]
                if not names:
                    continue
                info = plans.setdefault(names[0], {})
                info.setdefault('pending', 'pending' in table['heading'].lower())
                crit = cells[heads.index('criticality')].strip().lower() if 'criticality' in heads else ''
                if crit in ix.PRIORITY_RANK:
                    info.setdefault('criticality', crit)
                if 'request' in heads:
                    cell = cells[heads.index('request')]
                    info.setdefault('requests', list(REQUEST_PATH_RE.findall(' ' + cell)))
        return requests, plans

    # Status of a file

    def delivered_sha(self, name):
        """(sha, answered) of a delivered request: from git, else the answer to sha:<name> (a commit, or none)."""
        sha = self.base_sha(name)
        if sha is not None:
            return sha, False
        qid = f'sha:{name}'
        question = f'request:{name} is delivered and no merge of it is on {self.base or "the base"}: the sha its merge '
        given = self.ask(qid, question + 'recorded?', 'none (it stays in dev with no repos)')
        if given is None:
            return None, None
        if given == 'none':
            return None, True
        full = self.commit_of(given)
        if full is None:
            self.bad(qid, given, 'a commit of this repository or none')
        return full, True

    def done_status(self, name, readme):
        """(status, by, reason) of a request of the old done/: its README row names a version (main) or the request
        that absorbed or replaced it (dropped, by the last request it names); else the answer to done:<name>."""
        note = readme.get('note', '') if readme.get('done') else ''
        if note and ABSORBED_RE.search(note):
            names = [n for n in (ticked_name(t) for t in TICKED_RE.findall(note)) if n and n != name]
            return 'dropped', (names[-1] if names else None), note
        if note and VERSION_WORD_RE.search(note):
            return 'main', None, None
        qid = f'done:{name}'
        given = self.ask(qid, f'request:{name} is in requests/done/ and its README row names neither a version nor '
                              'what absorbed it: main, or dropped [<by>]?', 'main')  # fmt: skip
        if given is None:
            return None, None, None
        if given == 'main':
            return 'main', None, None
        word, _sep, by = given.partition(' ')
        if word != 'dropped':
            self.bad(qid, given, 'main, dropped or dropped <by>')
            return None, None, None
        return 'dropped', (by.strip() or None), note or None

    def request_status(self, name, loc, readme):
        """{status, sha?, by?, reason?, todo?} a request's file location says (and a drop:<name> answer for one in
        to-do), or None while a question is open."""
        qid = f'drop:{name}'
        if qid in self.answers:
            self.used.add(qid)
            if loc not in ('old-to-do', 'to-do') or not self.answers[qid].strip():
                self.bad(qid, self.answers[qid], 'a reason, for a request of requests/*.md (to-do)')
                return None
            return {'status': 'dropped', 'reason': self.answers[qid].strip(), 'todo': True}
        if loc in ('old-to-do', 'to-do'):
            return {'status': 'to-do'}
        if loc in ('doing', 'dev', 'main'):
            out = {'status': loc}
        elif loc == 'qa':
            out = {'status': None}
        elif loc == 'old-done':
            status, by, reason = self.done_status(name, readme)
            if status is None:
                return None
            if status == 'dropped':
                return {'status': 'dropped', 'by': by, 'reason': reason}
            out = {'status': 'main'}
        else:
            return {'status': loc}
        if out['status'] in (None, *DELIVERED):
            sha, answered = self.delivered_sha(name)
            if sha is None and answered is None:
                return None
            out['sha'] = sha
            if out['status'] is None:
                out['status'] = self.tag_status(sha) if sha else 'dev'
        return out

    @staticmethod
    def plan_links(readme_plan, text):
        """The requests a plan's README row (its Request cell) and its status line name, in that order."""
        links = list(readme_plan.get('requests') or [])
        lines = text.split('\n')
        fenced = fenced_lines(lines)
        for pos in range(header_end(lines, fenced)):
            if lines[pos].lstrip('*').startswith('Status:'):
                stop = pos
                while stop < len(lines) and lines[stop].strip():
                    stop += 1
                links += REQUEST_PATH_RE.findall(' ' + ' '.join(lines[pos:stop]))
                break
        return links

    def plan_status(self, name, loc, readme_plan, text, requests):
        """{status, request?, reason?} of a plan, or None while a question is open: a row of the README's pending
        table is planning; a request its row or status line names is promoted; a status line saying draft or ready
        is planning; else the answer to plan:<name>."""
        links = [n for n in self.plan_links(readme_plan, text) if n in requests]
        if loc == 'planning' or (loc == 'old-plan' and readme_plan.get('pending')):
            return {'status': 'planning'}
        if links:
            return {'status': 'promoted', 'request': links[0]}
        status_word = re.search(r'^\**Status:\**\s*([A-Za-z]+)', text, re.MULTILINE)
        if loc == 'old-plan' and status_word and status_word.group(1).lower() in ('draft', 'ready'):
            return {'status': 'planning'}
        qid = f'plan:{name}'
        given = self.ask(qid, f'plan:{name} names no request and is not pending in the README: planning, '
                              'promoted <request>, or dropped [<reason>]?', 'planning')  # fmt: skip
        if given is None:
            return None
        word, _sep, rest = given.partition(' ')
        if word == 'planning' and not rest:
            return {'status': 'planning'}
        if word == 'promoted' and rest.strip() in requests:
            return {'status': 'promoted', 'request': rest.strip()}
        if word == 'dropped':
            return {'status': 'dropped', 'reason': rest.strip() or None}
        self.bad(qid, given, 'planning, promoted <an existing request> or dropped [<reason>]')
        return None

    # Fields of an item

    def created(self, kind, name, rel):
        """The at of an item's creation: its first commit, else the answer to created:<kind>:<name>."""
        at = self.first_at(kind, name)
        if at is not None:
            return at
        qid = f'created:{kind}:{name}'
        given = self.ask(qid, f'{kind}:{name} ({rel}) has no commit in git: its creation date (YYYY-MM-DD)?',
                         self.ctx.today)  # fmt: skip
        if given is None:
            return None
        if not DATE_RE.fullmatch(given):
            self.bad(qid, given, 'a date YYYY-MM-DD')
            return None
        return f'{given}T00:00:00Z'

    def ready(self, name, text, readme):
        """ready of a request in to-do: its README table (Ready true, Ideas false), else its **State:** (ready,
        idea), else the answer to ready:<name>."""
        if readme.get('ready') is not None:
            return readme['ready']
        found = re.search(r'^\*\*State:\*\*\s*([A-Za-z]+)', text, re.MULTILINE)
        word = found.group(1).lower() if found else ''
        if word in ('ready', 'idea'):
            return word == 'ready'
        qid = f'ready:{name}'
        given = self.ask(qid, f'request:{name} is in to-do with no README row and no **State:**: ready?', 'false')
        if given in ('true', 'false'):
            return given == 'true'
        if given is not None:
            self.bad(qid, given, 'true or false')
        return None

    def branch(self, name, siblings):
        """(branch, type) of a request in doing: its start commit or remote branch, else the answer to
        branch:<name> (a branch or none; suggested: the branch of another part of the same request in doing)."""
        branch = self.start_branch(name)
        if branch is None:
            family = PART_RE.match(name)
            kin = [n for n in siblings if n != name and family and PART_RE.match(n)
                   and PART_RE.match(n).group(1) == family.group(1)]  # fmt: skip
            guess = next((b for b in (self.start_branch(n) for n in sorted(kin)) if b), None)
            qid = f'branch:{name}'
            given = self.ask(qid, f'request:{name} is in doing and neither its start commit nor a remote branch names '
                                  'its branch: the branch?', guess or 'none')  # fmt: skip
            if given is None or given == 'none':
                return None, None
            if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._/-]*', given):
                self.bad(qid, given, 'a branch name or none')
                return None, None
            branch = given
        prefix = branch.split('/', 1)[0]
        return branch, (prefix if prefix in self.ctx.schema['$defs']['type']['enum'] else None)

    def field_answers(self, kind, name, fields):
        """Applies the answers field:<kind>:<name>:<field> (any field set may change) to an item's fields."""
        for qid, value in self.answers.items():
            head = f'field:{kind}:{name}:'
            if not qid.startswith(head):
                continue
            self.used.add(qid)
            field = qid[len(head) :]
            if field not in ix.SETTABLE[kind]:
                self.bad(qid, field, f'a field of a {kind}: {", ".join(ix.SETTABLE[kind])}')
                continue
            parsed = ix.parse_value(value)
            self.answered.add((kind, name, field))
            if parsed is None:
                fields.pop(field, None)
            else:
                fields[field] = parsed

    def new_entry(self, kind, name, info, rel, req_readme, plan_readme, derived, created):
        """The entry of an item, or None while a question is open."""
        text = self.text(rel)
        created_at = self.created(kind, name, rel)
        if created_at is None:
            return None
        moved_at = max(created_at, self.arrived_at(rel) or created_at)
        fields = {'summary': md_title(text, name)}
        status = info['status']
        if kind == 'request':
            readme = req_readme.get(name, {})
            if status == 'to-do' or info.get('todo'):
                ready = self.ready(name, text, readme)
                if ready is None:
                    return None
                fields['ready'] = ready
            if readme.get('round') is not None and status in ('to-do', 'doing'):
                fields['round'] = readme['round']
            if status == 'doing':
                siblings = sorted(k[1] for k, d in derived.items() if k[0] == 'request' and d['status'] == 'doing')
                branch, type_ = self.branch(name, siblings)
                if branch:
                    fields['branch'] = branch
                if type_:
                    fields['type'] = type_
            if info.get('sha'):
                fields['repos'] = [{'name': REPO_NAME, 'sha': info['sha']}]
        else:
            crit = plan_readme.get(name, {}).get('criticality')
            found = re.search(r'Criticality:\**\s*(high|medium|low)\b', '\n'.join(text.split('\n')[:12]))
            crit = crit or (found.group(1) if found else None)
            if crit:
                fields['criticality'] = crit
            if info.get('request'):
                fields['request'] = info['request']
                other = created.get(('request', info['request']))
                moved_at = max(created_at, other or created_at)
            else:
                moved_at = created_at if status == 'planning' else moved_at
        for field in ('reason', 'by'):
            if info.get(field):
                fields[field] = info[field]
        self.field_answers(kind, name, fields)
        return migrate_entry(self.ctx, kind, name, status, created_at, moved_at, fields)

    def links(self, items, sources, req_readme, status_of, names):
        """The plan of each request, then the after and notWith of each request not dropped, from its README note and
        its header: a part (<x>-part-N) comes after <x>-part-(N-1), required; every other after is asked
        (after:<request>:<name>), a notWith naming no request too (notWith:<request>:<name>). A field answer of
        after, notWith or plan gives the whole field instead."""
        new = {k[1]: items.get(k) for k in sources if k[0] == 'request'}
        texts = {
            n: (header_text(self.text(sources[('request', n)])), req_readme.get(n, {}).get('note', '')) for n in new
        }
        plans = {k[1]: e for k, e in items.items() if k[0] == 'plan'}
        active = {n for n in new if status_of.get(('request', n)) != 'dropped'}
        for name, entry in sorted(new.items()):
            if entry is None or 'plan' in entry or ('request', name, 'plan') in self.answered:
                continue
            header, note = texts[name]
            plan = next((p for p in DESIGN_RE.findall(header) + DESIGN_RE.findall(note) if p in names['plan']), None)
            plan = plan or next((p for p, e in sorted(plans.items()) if e.get('request') == name), None)
            if plan:
                entry['plan'] = plan
        pairs = {}
        for name in sorted(active):
            part = PART_RE.match(name)
            if part and int(part.group(2)) > 1 and f'{part.group(1)}-part-{int(part.group(2)) - 1}' in names['request']:
                pairs[('after', name, f'{part.group(1)}-part-{int(part.group(2)) - 1}')] = {'parts': True}
            for source, text in zip(('header', 'README'), texts[name]):
                for kind, written_names, hint, snippet in dependencies_in(text):
                    for written in written_names:
                        dep, target = (written, name) if kind == 'before' else (name, written)
                        if dep == target or (kind == 'before' and dep not in active):
                            continue
                        key = ('notWith' if kind == 'notWith' else 'after', dep, target)
                        found = pairs.setdefault(
                            key, {'hint': False, 'source': f'{source} of {name}', 'snippet': snippet}
                        )
                        found['hint'] = found.get('hint', False) or hint
        for (kind, dep, target), found in sorted(pairs.items()):
            entry = new[dep] if new[dep] is not None else {'name': dep}
            if ('request', dep, kind) in self.answered:
                continue
            if found.get('parts'):
                self.add_after(entry, target, 'required')
                continue
            resolved = target in names['request']
            where = f'{found["source"]}: "{found["snippet"]}"'
            if kind == 'notWith':
                if resolved:
                    self.add_not_with(entry, target)
                    continue
                qid = f'notWith:{dep}:{target}'
                given = self.ask(qid, f'request:{dep} never at the same time as `{target}`, no request by that name: '
                                      f'which request, or none? ({where})', 'none')  # fmt: skip
                if given is None or given == 'none':
                    continue
                if given in names['request']:
                    self.add_not_with(entry, given)
                else:
                    self.bad(qid, given, 'a request or none')
                continue
            qid = f'after:{dep}:{target}'
            if resolved:
                suggestion = order_suggestion(status_of.get(('request', dep)), status_of.get(('request', target)),
                                              found['hint'])  # fmt: skip
                question = f'request:{dep} after request:{target}: required, suggested or none? ({where})'
            else:
                family = sorted((int(PART_RE.match(n).group(2)), n) for n in names['request']
                                if PART_RE.match(n) and PART_RE.match(n).group(1) == target)  # fmt: skip
                order = 'required' if found['hint'] else 'suggested'
                suggestion = f'{family[-1][1]} {order}' if family else 'none'
                question = (f'request:{dep} after `{target}`, no request by that name: <request> required|suggested, '
                            f'or none? ({where})')  # fmt: skip
            given = self.ask(qid, question, suggestion)
            if given is None:
                continue
            parsed = parse_dependency_answer(given, names['request'])
            if parsed is None or (not resolved and parsed[1] in ORDERS and parsed[0] is None):
                self.bad(qid, given, 'required, suggested, none or <request> required|suggested')
                continue
            other, order = parsed
            if order != 'none':
                self.add_after(entry, other or target, order)

    @staticmethod
    def add_after(entry, name, order):
        """Adds an after to an entry, once per name (required wins), sorted by name."""
        if name == entry['name']:
            return
        afters = [dict(a) for a in entry.get('after') or []]
        twin = next((a for a in afters if a.get('name') == name), None)
        if twin is None:
            afters.append({'name': name, 'order': order})
        elif order == 'required':
            twin['order'] = 'required'
        entry['after'] = sorted(afters, key=lambda a: a['name'])

    @staticmethod
    def add_not_with(entry, name):
        """Adds a notWith to an entry, once, sorted."""
        if name != entry['name']:
            entry['notWith'] = sorted(set(entry.get('notWith') or []) | {name})

    def readme_writes(self):
        """[(path relative to the folder above the data root, template, old text, new text)] of every README the
        templates give whose text differs."""
        out = []
        if not os.path.isdir(self.templates):
            return out
        for base, _dirs, files in sorted(os.walk(self.templates)):
            for file in sorted(files):
                if not file.endswith(TEMPLATE_SUFFIX):
                    continue
                template = os.path.join(base, file)
                rel = os.path.relpath(template, self.templates)[: -len(TEMPLATE_SUFFIX)].replace(os.sep, '/')
                if rel.split('/')[0] != self.ctx.top:
                    self.problems.append(f'template {template}: not a file of {self.ctx.top}/')
                    continue
                new = ix.read_text(template) or ''
                old = ix.read_text(self.ctx.absolute(rel))
                if old != new:
                    out.append((rel, template, old or '', new))
        return out

    def build(self):
        """The result, {items, moves, edits, readmes, report}; self.asks and self.problems say what is open, in which
        case nothing of it is written."""
        found = self.survey()
        names = {k: {n for kk, n in found if kk == k} for k in ix.KINDS}
        req_readme, plan_readme = self.readmes()
        items, sources, derived, status_of = {}, {}, {}, {}
        for key in sorted(found, key=lambda k: (k[0] != 'request', k)):
            kind, name = key
            locs = found[key]
            if len(locs) > 1:
                self.problems.append(f'{kind}:{name} has {len(locs)} files ({", ".join(r for r, _l in locs)}): keep '
                                     'one and run again')  # fmt: skip
                continue
            rel, loc = locs[0]
            sources[key] = rel
            if kind == 'request':
                info = self.request_status(name, loc, req_readme.get(name, {}))
            else:
                info = self.plan_status(name, loc, plan_readme.get(name, {}), self.text(rel), names['request'])
            if info is not None:
                derived[key] = info
                status_of[key] = info['status']
        created = {}
        for key, info in sorted(derived.items(), key=lambda e: (e[0][0] != 'request', e[0])):
            kind, name = key
            entry = self.new_entry(kind, name, info, sources[key], req_readme, plan_readme, derived, created)
            if entry is not None:
                items[key] = entry
                created[key] = entry['history'][0]['at']
        report = []
        for key, entry in sorted(items.items()):
            if entry.get('by') and entry['by'] not in names[key[0]]:
                report.append(f'note: {key[0]}:{key[1]} by {entry.pop("by")}: no {key[0]} by that name, not recorded')
        self.links(items, {k: s for k, s in sources.items() if k in items}, req_readme, status_of, names)
        moves = sorted((sources[k], e['path']) for k, e in items.items() if sources[k] != e['path'])
        edits, removed = [], []
        for key, entry in sorted(items.items()):
            text = self.text(sources[key])
            new, gone = strip_file(key[0], text)
            if new != text:
                edits.append((entry['path'], new))
                removed += [(entry['path'], g) for g in gone]
        return {'items': items, 'moves': moves, 'edits': edits, 'removed': removed, 'readmes': self.readme_writes(),
                'report': report}  # fmt: skip


# ---------------------------------------------------------------------------------------------------------------------
# Writing and checking


def collections_of(items):
    """{collection: its entries} of the result."""
    out = {coll: [] for coll in ix.COLLECTIONS}
    for (kind, _name), entry in sorted(items.items()):
        out[ix.collection_of(kind, entry['status'])].append(entry)
    return out


def apply(ctx, result):
    """Writes the result into the data root of ctx (the repository's or a scratch copy): the indexes through the
    product's script, then the moves, the edited files and the READMEs."""
    state = ix.load_state(ctx)
    for coll, items in collections_of(result['items']).items():
        ix.write_index(ctx, state[coll], items)
    for source, target in result['moves']:
        ix.move_file(ctx, source, target)
    for rel, text in result['edits']:
        write_text(ctx.absolute(rel), text)
    for rel, _template, _old, text in result['readmes']:
        path = ctx.absolute(rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        write_text(path, text)
    old = os.path.join(ctx.root, 'requests', 'done')
    if os.path.isdir(old) and not os.path.islink(old) and not os.listdir(old):
        os.rmdir(old)


def check(ctx):
    """The failures of the product's index check on a data root."""
    return ix.check_state(ctx, ix.load_state(ctx, strict=False), ix.scan_files(ctx))


def scratch_check(ctx, result):
    """The check of the result applied to a scratch copy of the data root, outside the repository, then removed."""
    with tempfile.TemporaryDirectory(prefix='caw-migrate-index.') as scratch:
        copy = os.path.join(scratch, ctx.top)
        shutil.copytree(ctx.root, copy, symlinks=True)
        other = ix.Context(copy, {}, ctx.now, ctx.schema)
        apply(other, result)
        return check(other)


# ---------------------------------------------------------------------------------------------------------------------
# The checkout, the commit and the push


def run_git(top, *args):
    """(exit code, output) of a git command at the top of the repository."""
    done = subprocess.run(['git', '-C', top, *args], capture_output=True, text=True, check=False)
    return done.returncode, (done.stdout + done.stderr).strip()


def in_session(top):
    """What git-flow.py session says (the test the facade and the clones' hooks share) when this runs from a Claude
    Code session or it cannot tell; None outside one."""
    script = os.path.join(top, 'workspace', 'scripts', 'git-flow.py')
    done = subprocess.run([sys.executable, '-I', script, 'session'], capture_output=True, text=True, check=False)
    if done.returncode == 1:
        return None
    return (done.stdout + done.stderr).strip() or 'git-flow.py session cannot tell'


def checkout_state(top, fetch):
    """(the checkout line, the reasons the run refuses): on developer, nothing uncommitted (untracked included), HEAD
    equal to origin/developer (after a fetch with fetch, else as of the last one)."""
    reasons = []
    _rc, branch = run_git(top, 'symbolic-ref', '-q', '--short', 'HEAD')
    if branch != BRANCH:
        reasons.append(f'not on {BRANCH} (on {branch or "a detached HEAD"})')
    _rc, status = run_git(top, 'status', '--porcelain', '--untracked-files=all')
    if status:
        reasons.append(f'{len(status.splitlines())} paths not committed (git status)')
    if fetch:
        rc, out = run_git(top, 'fetch', '-q', 'origin')
        if rc != 0:
            reasons.append(f'git fetch origin failed: {out}')
    _rc, head = run_git(top, 'rev-parse', '-q', '--verify', 'HEAD^{commit}')
    _rc, base = run_git(top, 'rev-parse', '-q', '--verify', f'{BASE}^{{commit}}')
    if not base:
        reasons.append(f'no {BASE}')
    elif head != base:
        reasons.append(f'HEAD {head[:12]} is not {BASE} {base[:12]}')
    when = 'fetched now' if fetch else 'as of the last fetch'
    line = (f'checkout: {top}: branch {branch or "(detached)"}, {"nothing" if not status else "paths"} uncommitted, '
            f'HEAD {head[:12]}, {BASE} {base[:12] or "none"} ({when})')  # fmt: skip
    return line, reasons


def rollback(top, start):
    """Puts the checkout back where it started (the tree was clean): developer at start, nothing of the run left."""
    run_git(top, 'reset', '-q', '--hard', start)
    run_git(top, 'clean', '-fdq', '--', DATA)
    print(f'rolled back: {BRANCH} at {start[:12]}, {DATA}/ as it was; nothing pushed')


def commit_and_push(ctx, top, start, counts):
    """Stages maintainers/, makes the one commit and pushes developer, a plain fast-forward; refused (after a
    rollback) when anything outside maintainers/ changed or git refuses."""
    rc, out = run_git(top, 'add', '-A', '--', DATA)
    if rc != 0:
        raise Refused(f'git add: {out}')
    _rc, status = run_git(top, 'status', '--porcelain', '--untracked-files=all')
    outside = [s for s in status.splitlines() if not s[3:].startswith(f'{DATA}/')]
    if outside:
        raise Refused(f'paths outside {DATA}/ changed: {", ".join(s[3:] for s in outside)}')
    body = (f'- {counts}, by scripts/caw-migrate-index.py with the owner\'s answers ({ANSWERS})\n'
            f'- the status sentences of the headers and the tables of the READMEs removed; the READMEs of {DATA}/ '
            'keep only the behavior (index-json part 4)')  # fmt: skip
    rc, out = run_git(top, 'commit', '-q', '-m', SUBJECT, '-m', body)
    if rc != 0:
        raise Refused(f'git commit: {out}')
    _rc, sha = run_git(top, 'rev-parse', 'HEAD')
    print(f'committed: {sha[:12]} {SUBJECT}')
    rc, out = run_git(top, 'push', '-q', 'origin', f'refs/heads/{BRANCH}:refs/heads/{BRANCH}')
    if rc != 0:
        raise Refused(f'git push origin {BRANCH} (a plain fast-forward, never forced) refused: {out}')
    print(f'pushed: {BRANCH} {sha[:12]} {SUBJECT}')


# ---------------------------------------------------------------------------------------------------------------------
# The log


def read_answers(ctx, path):
    """The answers: a JSON object of id -> answer (text), in a file outside the data root."""
    real, root = os.path.realpath(path), os.path.realpath(ctx.root)
    if real == root or real.startswith(root + os.sep):
        raise Usage(f'--answers {path}: a file outside {ctx.top}/, never part of the migration')
    text = ix.read_text(path)
    if text is None:
        raise Usage(f'--answers {path}: no such file')
    try:
        data = json.loads(text)
    except ValueError as error:
        raise Usage(f'--answers {path}: not JSON: {error}') from error
    if not isinstance(data, dict) or not all(isinstance(v, str) for v in data.values()):
        raise Usage(f'--answers {path}: expected {{"<id>": "<answer>", ...}}, each answer a text')
    return data


def print_result(ctx, result):
    """The moves, the entries, the removed lines and the READMEs."""
    for source, target in result['moves']:
        print(f'move: {source} -> {target}')
    for (kind, name), entry in sorted(result['items'].items()):
        fields = {k: v for k, v in ix.ordered(entry).items() if k not in ('kind', 'name')}
        coll = ix.collection_of(kind, entry['status'])
        print(f'entry: {kind}:{name} {coll} {json.dumps(fields, ensure_ascii=False, separators=(", ", ": "))}')
    for path, text in result['removed']:
        print(f'removed: {path}: {text}')
    for rel, template, old, new in result['readmes']:
        gone = [h for h in headings(old) if h not in headings(new)]
        shown = os.path.relpath(template, ctx.parent) if template.startswith(ctx.parent) else template
        print(f'readme: {rel} from {shown}; sections it no longer has: {"; ".join(gone) or "none"}')
        for line in difflib.unified_diff(old.split('\n'), new.split('\n'), f'a/{rel}', f'b/{rel}', lineterm=''):
            print(f'  {line}')
    for line in result['report']:
        print(line)


def summary(result):
    """The counts of a result, one phrase."""
    colls = collections_of(result['items'])
    return (f'{len(colls["requests"])} requests, {len(colls["plans"])} plans, {len(colls["archive"])} archived or '
            f'dropped; {len(result["moves"])} moved, {len(result["edits"])} edited, {len(result["readmes"])} '
            'READMEs')  # fmt: skip


def unset_line(result):
    """The optional fields left unset, counted per field; None when every one is set."""
    unset = {}
    for (kind, _name), entry in result['items'].items():
        if ix.collection_of(kind, entry['status']) == 'archive':
            continue
        for field in ('focus', 'criticality', 'priority') + (('type',) if kind == 'request' else ()):
            if field not in entry:
                unset[field] = unset.get(field, 0) + 1
    if not unset:
        return None
    return 'unset (optional; index set <name> <field>=<value> in a branch): ' + ', '.join(
        f'{f} on {n}' for f, n in sorted(unset.items())
    )


def migrate(top, answers_path, dry_run):
    """One run; returns the exit code."""
    root = os.path.join(top, DATA)
    if not os.path.isdir(root):
        raise Usage(f'{root}: no such folder')
    ctx = ix.Context(root, {}, ix.clock(), ix.load_schema())
    if any(os.path.exists(ctx.index_file(c)) for c in ix.COLLECTIONS):
        print(f'already: {DATA}/ is on the index; nothing to change')
        return EXIT_OK
    session = None if dry_run else in_session(top)
    if session:
        raise Refused(f'a Claude Code session never runs the migration ({session}): the owner runs it from a terminal '
                      'outside Claude Code (--dry-run is read only, for the session to review)')  # fmt: skip
    answers = read_answers(ctx, answers_path)
    print(f'migrate {DATA}/ to the index: {"dry run, nothing is written" if dry_run else "the run"}')
    line, reasons = checkout_state(top, fetch=not dry_run)
    print(line)
    for reason in reasons:
        print(f'checkout: the run refuses: {reason}')
    if reasons and not dry_run:
        raise Refused(f'the checkout is not ready ({"; ".join(reasons)}); nothing written')
    print(f'answers: {os.path.relpath(answers_path, top)} ({len(answers)} answers)')
    run = Migration(ctx, top, answers, os.path.join(top, READMES))
    print(f'base: {run.base or "none"}')
    result = run.build()
    for problem in run.problems:
        print(f'problem: {problem}')
    for qid, question, suggestion in run.asks:
        print(f'open {qid}: {question} -- suggested: {suggestion}')
    print_result(ctx, result)
    unset = unset_line(result)
    if unset:
        print(unset)
    unused = sorted(set(answers) - run.used)
    if unused:
        print(f'note: answers not used: {", ".join(unused)}')
    blocked = run.problems or run.asks
    fails = [] if blocked else scratch_check(ctx, result)
    if blocked:
        print('check (scratch copy): not run while a question is open or a problem is found')
    else:
        print('check (scratch copy): ' + ('OK' if not fails else f'{len(fails)} failures'))
        for line in ix.fail_lines(fails):
            print(f'  {line}')
    verdict = (f'{len(run.asks)} open questions, {len(run.problems)} problems; '
               f'check {"not run" if blocked else "OK" if not fails else "FAILED"}')  # fmt: skip
    if dry_run:
        print(f'summary: {summary(result)}; {verdict}; nothing written (dry run)')
        return EXIT_FAILED if blocked or fails or reasons else EXIT_OK
    if blocked or fails:
        raise Refused(f'{verdict}: nothing written. Answer each open question in {ANSWERS}, '
                      '{"<id>": "<answer>", ...}, commit it through /caw-merge, and run again')  # fmt: skip
    start, pushed = run_git(top, 'rev-parse', 'HEAD')[1], False
    try:
        apply(ctx, result)
        fails = check(ctx)
        if fails:
            raise Refused('\n'.join([f'the check of {DATA}/ fails after the writes:', *ix.fail_lines(fails)]))
        print(f'check ({DATA}/): OK')
        commit_and_push(ctx, top, start, summary(result))
        pushed = True
    except (Refused, ix.Refused, OSError) as error:
        print(f'refused: {error}', file=sys.stderr)
        return EXIT_FAILED
    finally:
        if not pushed:
            rollback(top, start)
    print(f'summary: {summary(result)}; check OK; committed and pushed')
    return EXIT_OK


def main(argv=None, top=None):
    """Parses the options and runs; returns the exit code."""
    argv = sys.argv[1:] if argv is None else list(argv)
    top = str(ROOT if top is None else top)
    if '--help' in argv or '-h' in argv:
        print(__doc__)
        return EXIT_OK
    dry_run, answers = False, os.path.join(top, ANSWERS)
    try:
        pos = 0
        while pos < len(argv):
            option = argv[pos]
            if option == '--dry-run' and not dry_run:
                dry_run = True
            elif option == '--answers' and pos + 1 < len(argv):
                pos += 1
                answers = os.path.abspath(argv[pos])
            else:
                raise Usage(f'unknown or repeated option: {option} (python3 -I -B scripts/caw-migrate-index.py --help)')
            pos += 1
        return migrate(top, answers, dry_run)
    except Usage as error:
        print(f'error: {error}', file=sys.stderr)
        return EXIT_USAGE
    except (Refused, ix.Refused) as error:
        print(f'refused: {error}', file=sys.stderr)
        return EXIT_FAILED


if __name__ == '__main__':
    sys.exit(main())
