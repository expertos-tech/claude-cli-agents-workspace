"""SessionStart hook: the rules index of the session and the convention of the `@` pointers.

At the start of a session and after a compaction it gives the session, as hookSpecificOutput.additionalContext:
a header; the convention of the pointers, the text of the section "## Pointers" of AGENTS.md (its one source: a line
holding only `@<path>` points at a file to read in full when the file holding it applies); and one line per file of
the index. The index is the section "## Reference" of AGENTS.md, its tables "| File | Read before |" ("before <task>")
and "| File | Loads with |" ("when touching <files>"), with the workspace's rules configuration applied by
scripts/rules-config.py (a rule turned off is left out, a replaced one names the own file of custom/my-rules/), then
the own rules of custom/my-rules/ ("when touching the files its paths: names", or "in every session"). Rows naming the
same files merge their triggers. Source "compact" opens the text with a line saying the rules read before it are gone.

One implementation serves an installed workspace (the defaults, PROFILE) and the maintenance of the product's
repository, whose scripts/caw-session-index.py loads this module and calls main() with its own Profile: the index file
and the prefix of its paths, a layer file over the index (files left out, trigger words replaced, rows added, its own
pointers text after the product's), and the layer each product rule has; only these values differ.

A hook never breaks a session start: any failure (a missing file or section, a malformed line, an index too long) still
exits 0 with a context that says why and points at the files to read. Only a usage error of the flags exits 2.
Usage: python3 -I -B scripts/session-index.py [--root <dir>]   (hook JSON on stdin)
"""

import argparse
import dataclasses
import importlib.util
import json
import os
import re
import sys
import typing

HERE = os.path.dirname(os.path.abspath(__file__))
REFERENCE = '## Reference'
POINTERS = '## Pointers'
# The two table forms of an index, and the words that open a trigger of each; "in" opens an own rule with no paths:.
TABLE_KINDS = {'read before': 'before', 'loads with': 'when touching'}
KIND_ORDER = ('before', 'when touching', 'in')
# Claude Code caps the context of a hook at 10,000 characters; the index stays well under it.
MAX_CONTEXT = 9000
MAX_READ = 1_000_000
SOURCES = ('startup', 'resume', 'clear', 'compact')
FILE_CELL = re.compile(r'^`[^`]+`(?:\s*,\s*`[^`]+`)*$')
BACKTICKED = re.compile(r'`([^`]+)`')
IGNORE_BULLET = re.compile(r'^-\s+((?:`[^`]+`\s*,\s*)*`[^`]+`)\s*:')
MAPPING_BULLET = re.compile(r'^-\s+`([^`]+)`\s+→\s+(?:`([^`]*)`|nothing)\s*$')
SEPARATOR_CELL = re.compile(r'^:?-+:?$')
FENCE = re.compile(r'^\s*(```|~~~)')
OWN_PATHS = 'the files its `paths:` names'
OWN_ALWAYS = 'every session (it loads by itself)'

COMPACTED = (
    'The context was compacted: the rules read before it are gone. Read again the files below that the next task '
    'needs before acting.'
)


@dataclasses.dataclass(frozen=True)
class Profile:
    """The places of the side whose session index this is. script: the name the header and --help give; index: the
    file, relative to the root, holding the sections "Reference" and "Pointers"; prefix: put before each path of a row
    of the index, so it reads from the root; configured: the rules configuration of custom/ applies (rules-config.py:
    the effective index, the own rules of custom/my-rules/); layer: a file, relative to the root, applied over the index
    (None: none), with the sections named by layer_ignore (bullets "- `<path>`[, `<path>`...]: <why>": files left out),
    layer_mapping (bullets "- `A` → `B`" or "- `A` → nothing": words of a trigger replaced), layer_added (tables of the
    two forms, paths relative to the root: rows added) and, optional, layer_pointers (its text follows the product's
    convention and wins where they differ); rule_layer: the layer file of a product rule <prefix>rules/<name>.md, a
    format with {name} (None: none), named after the rule when it exists."""

    script: str = 'scripts/session-index.py'
    index: str = 'AGENTS.md'
    prefix: str = ''
    configured: bool = True
    layer: typing.Optional[str] = None
    layer_ignore: str = '## Ignore from the product index'
    layer_mapping: str = '## Mapping'
    layer_added: str = '## Added to the index'
    layer_pointers: str = '## Pointers'
    rule_layer: typing.Optional[str] = None

    def header(self):
        """Returns the first line of the index: where it comes from and when to read each file."""
        sources = f'from the section "Reference" of `{self.index}`'
        if self.layer:
            sources += f' with `{self.layer}` applied'
        if self.configured:
            sources += ', with `custom/rules-config.json` applied, and the own rules of `custom/my-rules/`'
        line = (
            f'Rules index of this session ({self.script}, {sources}). Read each file below before the task it names, '
            'once per session and again after a compaction.'
        )
        if self.rule_layer:
            line += (
                f' A product rule `{self.prefix}rules/<name>.md` is followed with its layer '
                f'`{self.rule_layer.format(name="<name>")}` over it: the layer wins where they differ.'
            )
        return line

    def fallback(self, reason):
        """Returns the context given when the index cannot be built: the reason and the files to read instead."""
        files = f'`{self.index}`' + (f' and `{self.layer}`' if self.layer else '')
        them = 'them' if self.layer else 'it'
        they = 'they name' if self.layer else 'it names'
        with_layer = ''
        if self.rule_layer:
            with_layer = (
                f', a product rule `{self.prefix}rules/<name>.md` with its layer '
                f'`{self.rule_layer.format(name="<name>")}` over it'
            )
        return (
            f'The rules index of this session could not be built: {reason}. Read the section "Reference" of {files} '
            f'and follow {them}: read each file {they} before the task it names{with_layer}, once per session and '
            f'again after a compaction. The `@` pointers: the section "Pointers" of {files}.'
        )


PROFILE = Profile()


class IndexBuildError(Exception):
    """A reason the index cannot be built, said to the session in the fallback context."""


def default_root():
    """Returns the workspace root that holds this script: the parent of its scripts/ folder."""
    return os.path.dirname(HERE)


def parse_args(argv, profile=PROFILE):
    """Parses the flags; argparse exits 2 on a usage error and 0 after --help."""
    layer = f' with {profile.layer} applied' if profile.layer else ''
    parser = argparse.ArgumentParser(
        prog=profile.script,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description=(
            'SessionStart hook: prints the convention of the @ pointers (the section "Pointers" of\n'
            f'{profile.index}) and the rules index of the session, built from its section "Reference"{layer}, as the\n'
            'JSON {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "<index>"}}.\n'
            'Reads the hook JSON on stdin (empty or invalid stdin is fine); source "compact" adds a first line\n'
            'saying the rules read before the compaction are gone. Any failure still prints a context that says\n'
            'why and names the files to read.'
        ),
        epilog=(
            'Exit codes: 0 always when run as the hook (an index or the fallback context); 2 a usage error of\n'
            'the flags.\n\n'
            'Examples:\n'
            f'  python3 -I -B {profile.script} < /dev/null\n'
            f'  echo \'{{"source": "compact"}}\' | python3 -I -B {profile.script} --root /path/to/root'
        ),
    )
    parser.add_argument('--root', default=None, help='root to read (default: the root holding this script)')
    args = parser.parse_args(argv)
    if args.root is not None and not os.path.isdir(args.root):
        parser.error(f'--root is not a folder: {args.root}')
    return args


def read_source(stream):
    """Returns the "source" of the hook JSON on <stream>, or "" when stdin is a terminal, empty or invalid."""
    try:
        if stream is None or stream.isatty():
            return ''
        data = json.loads(stream.read(MAX_READ) or 'null')
    except (OSError, ValueError, UnicodeDecodeError):
        return ''
    source = data.get('source') if isinstance(data, dict) else None
    return source if source in SOURCES else ''


def read_text(root, rel):
    """Returns the text of the file <rel> under <root>; raises IndexBuildError when it is missing or unreadable."""
    try:
        with open(os.path.join(root, rel), encoding='utf-8') as handle:
            return handle.read(MAX_READ)
    except FileNotFoundError:
        raise IndexBuildError(f'`{rel}` is missing') from None
    except (OSError, UnicodeDecodeError) as error:
        raise IndexBuildError(f'`{rel}` cannot be read ({type(error).__name__})') from None


def find_section(text, heading):
    """Returns the numbered lines of the section <heading> of <text>, up to the next "## " heading outside a code
    block, as a list of (line number, line), or None when the heading is not there."""
    lines = text.splitlines()
    for start, line in enumerate(lines):
        if line.rstrip() == heading:
            body, fenced = [], False
            for number in range(start + 1, len(lines)):
                if FENCE.match(lines[number]):
                    fenced = not fenced
                elif lines[number].startswith('## ') and not fenced:
                    break
                body.append((number + 1, lines[number]))
            return body
    return None


def section(text, heading, rel):
    """Returns find_section(<text>, <heading>); raises IndexBuildError naming <rel> when the heading is not there."""
    body = find_section(text, heading)
    if body is None:
        raise IndexBuildError(f'`{rel}` has no section "{heading}"')
    return body


def paragraphs(lines):
    """Returns the prose of <lines> as one string: the lines of a paragraph joined by a space, the paragraphs by a
    new line; the lines of a code block are kept as they are."""
    out, current, fenced = [], [], False
    for _, line in lines or []:
        if FENCE.match(line):
            fenced = not fenced
        if fenced or FENCE.match(line):
            if current:
                out.append(' '.join(current))
                current = []
            out.append(line)
        elif line.strip():
            current.append(line.strip())
        elif current:
            out.append(' '.join(current))
            current = []
    if current:
        out.append(' '.join(current))
    return '\n'.join(out)


def split_row(line):
    """Returns the cells of the markdown table row <line>, stripped, without the outer pipes."""
    inner = line.strip()
    inner = inner[1:] if inner.startswith('|') else inner
    inner = inner[:-1] if inner.endswith('|') else inner
    return [cell.strip() for cell in inner.split('|')]


def table_rows(lines, rel):
    """Returns the rows of the index tables in <lines> as (files, kind, trigger): a table with the header
    "| File | Read before |" gives kind "before", "| File | Loads with |" gives "when touching"; separator rows are
    skipped. Raises IndexBuildError naming <rel> and the line for a row outside such a table or a malformed row."""
    rows = []
    kind = None
    for number, line in lines:
        if not line.lstrip().startswith('|'):
            kind = None
            continue
        cells = split_row(line)
        if len(cells) == 2 and cells[0] == 'File' and cells[1].lower() in TABLE_KINDS:
            kind = TABLE_KINDS[cells[1].lower()]
            continue
        if all(SEPARATOR_CELL.match(cell) for cell in cells):
            continue
        if kind is None:
            raise IndexBuildError(
                f'`{rel}` line {number}: a table row outside a "File | Read before" or "File | Loads with" table'
            )
        if len(cells) != 2 or not FILE_CELL.match(cells[0]) or not cells[1]:
            raise IndexBuildError(f'`{rel}` line {number}: a row must be "| `<path>`[, `<path>`...] | <trigger> |"')
        rows.append((BACKTICKED.findall(cells[0]), kind, cells[1]))
    return rows


def ignored_files(lines, rel):
    """Returns the set of product paths listed by the bullets of the ignore section; raises IndexBuildError for a bullet
    that does not start with backticked paths before a colon."""
    ignored = set()
    for number, line in lines:
        if not line.startswith('- '):
            continue
        match = IGNORE_BULLET.match(line)
        if not match:
            raise IndexBuildError(f'`{rel}` line {number}: an ignore bullet must start with "`<path>`[, `<path>`...]:"')
        ignored.update(BACKTICKED.findall(match.group(1)))
    return ignored


def substitutions(lines, rel):
    """Returns the (old, new) text substitutions of the mapping section, in file order: the bullets
    "- `A` → `B`" and "- `A` → nothing". Raises IndexBuildError for an arrow bullet of another form; prose bullets with
    no arrow are skipped."""
    pairs = []
    for number, line in lines:
        if not line.startswith('- ') or '→' not in line:
            continue
        match = MAPPING_BULLET.match(line)
        if not match:
            raise IndexBuildError(f'`{rel}` line {number}: a mapping bullet must be "- `A` → `B`" or "- `A` → nothing"')
        pairs.append((match.group(1), match.group(2) or ''))
    return pairs


def load_rules_config():
    """Returns scripts/rules-config.py next to this script, loaded as a module."""
    spec = importlib.util.spec_from_file_location('aiwp_rules_config', os.path.join(HERE, 'rules-config.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def configured_index(root, text):
    """Returns (effective index text, own rule rows) of the workspace at <root>: the index with custom/rules-config.json
    applied and the rows of the own rules of custom/my-rules/. When rules-config.py cannot run, (text, []): the whole
    index, as setup-claude.sh loads the whole core then."""
    try:
        config = load_rules_config()
        workspace = config.Workspace(root)
        effective = workspace.effective_agents(text)
        own_rel = os.path.relpath(workspace.own_dir, root).replace(os.sep, '/')
        rows = []
        for name in workspace.own_rules:
            by_path = config.has_paths(os.path.join(workspace.own_dir, name))
            kind, trigger = ('when touching', OWN_PATHS) if by_path else ('in', OWN_ALWAYS)
            rows.append(([f'{own_rel}/{name}'], kind, trigger))
        return effective, rows
    except Exception:  # A hook never breaks a session start; the whole index still serves.
        return text, []


def read_layer(root, profile):
    """Returns (ignored files, substitutions, added rows, pointers text) of the layer of <profile>, or empty ones with
    no layer. Raises IndexBuildError on a missing file or section or a malformed line."""
    if not profile.layer:
        return set(), [], [], ''
    layer = read_text(root, profile.layer)
    # Every section is found first, so a missing heading is named as such, never as a malformed line of the section
    # above it.
    ignore_lines, mapping_lines, added_lines = (
        section(layer, name, profile.layer)
        for name in (profile.layer_ignore, profile.layer_mapping, profile.layer_added)
    )
    pointers = paragraphs(find_section(layer, profile.layer_pointers))
    return (
        ignored_files(ignore_lines, profile.layer),
        substitutions(mapping_lines, profile.layer),
        table_rows(added_lines, profile.layer),
        pointers,
    )


def build(root, profile=PROFILE):
    """Returns (pointers text, groups): the convention of the pointers (the index's, then the layer's) and the index as
    an ordered list of (files, triggers): the index rows, less the ignored files and with the substitutions applied,
    then the own rules and the rows of the layer, merged by their set of files. Raises IndexBuildError on a failure."""
    text = read_text(root, profile.index)
    own_rows = []
    if profile.configured:
        text, own_rows = configured_index(root, text)
    index_rows = table_rows(section(text, REFERENCE, profile.index), profile.index)
    if not index_rows:
        raise IndexBuildError(f'the section "{REFERENCE}" of `{profile.index}` has no table row')
    ignored, pairs, added_rows, layer_pointers = read_layer(root, profile)
    pointers = '\n'.join(part for part in (paragraphs(find_section(text, POINTERS)), layer_pointers) if part)

    rows = []
    for files, kind, trigger in index_rows:
        kept = [profile.prefix + path for path in files if path not in ignored]
        if not kept:
            continue
        for old, new in pairs:
            trigger = trigger.replace(old, new)
        rows.append((kept, kind, trigger.strip()))
    rows.extend(own_rows)
    rows.extend(added_rows)

    groups = {}
    for files, kind, trigger in rows:
        key = tuple(sorted(set(files)))
        entry = groups.setdefault(key, (list(dict.fromkeys(files)), []))
        if (kind, trigger) not in entry[1]:
            entry[1].append((kind, trigger))
    return pointers, list(groups.values())


def name_file(root, path, profile=PROFILE):
    """Returns the backticked <path>, followed by its layer when it is a product rule <prefix>rules/<name>.md whose
    layer file (profile.rule_layer) exists under <root>."""
    if profile.rule_layer:
        match = re.match(r'^' + re.escape(profile.prefix) + r'rules/([a-z0-9]+(?:-[a-z0-9]+)*)\.md$', path)
        if match:
            layer = profile.rule_layer.format(name=match.group(1))
            if os.path.isfile(os.path.join(root, layer)):
                return f'`{path}` (then `{layer}` over it)'
    return f'`{path}`'


def render(root, groups, profile=PROFILE):
    """Returns the index lines: one per group, its files with their layers, then its triggers in the order of
    KIND_ORDER, each opened by its kind."""
    lines = []
    for files, triggers in groups:
        ordered = sorted(triggers, key=lambda item: KIND_ORDER.index(item[0]))
        named = ', '.join(name_file(root, path, profile) for path in files)
        lines.append(f'- {named}: ' + '; '.join(f'{kind} {trigger}' for kind, trigger in ordered))
    return lines


def context(root, source, profile=PROFILE):
    """Returns the additionalContext for <source>: the header, the pointers and the index, or the fallback that says
    why it could not be built."""
    first = [COMPACTED] if source == 'compact' else []
    try:
        pointers, groups = build(root, profile)
        head = [profile.header()] + ([pointers] if pointers else [])
        text = '\n'.join(first + head + [''] + render(root, groups, profile))
        if len(text) > MAX_CONTEXT:
            raise IndexBuildError(f'the index is {len(text)} characters, over the limit of {MAX_CONTEXT}')
    except IndexBuildError as error:
        text = '\n'.join(first + [profile.fallback(error)])
    except Exception as error:  # A hook never breaks a session start.
        text = '\n'.join(first + [profile.fallback(f'unexpected error ({type(error).__name__})')])
    return text


def main(argv, profile=PROFILE, root_default=None, extra=None):
    """Runs the hook: prints the SessionStart JSON with the context and returns 0. <root_default>: the root when
    --root is not given (None: default_root()); <extra>: a function of the root returning a text to add after a blank
    line, or None (the maintenance's own lines); its failure adds nothing."""
    args = parse_args(argv, profile)
    root = os.path.abspath(args.root) if args.root else (root_default or default_root())
    text = context(root, read_source(sys.stdin), profile)
    if extra is not None:
        try:
            more = extra(root)
        except Exception:  # A hook never breaks a session start.
            more = None
        if more:
            text = f'{text}\n\n{more}'
    payload = {'hookSpecificOutput': {'hookEventName': 'SessionStart', 'additionalContext': text}}
    sys.stdout.write(json.dumps(payload) + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
