"""The document proof of a promotion (/promote main, git-flow BR-5), computed and never written: each document a range
promotes (a Markdown file added, changed or renamed between two commits of a repository) is in its place, no
reference from it, or to it from another Markdown file, is broken, and it follows its standard. Read only: git reads
the two commits, never the checkout; the standard itself (markdownlint, with the repository's own config when it has
one) is scripts/validate.sh --only markdown on the files list prints, run by the caller (the unified command's
aiwp-documents.sh, from the profile), which gives its output to standard; what the document says against the other
documents is the final review's question (rules/review.md).

A finding blocks only when the range introduced it: in a document it adds or renames in (every line is the range's),
on a line it adds or changes (a line next to one it deletes included), or a reference to a path it took away; the
place of a document only when the range adds or renames it in. The rest is pre-existing debt, printed as
"pre-existing:" and never judged (git-flow part 2, BR-5).

Usage: python3 -I scripts/flow-docs.py list --repo <path> [--from <rev>] --to <rev>
       python3 -I scripts/flow-docs.py check --repo <path> [--from <rev>] --to <rev>
       python3 -I scripts/flow-docs.py standard --repo <path> [--from <rev>] --to <rev> --at <folder> --output <file>
       python3 -I scripts/flow-docs.py --help

list      The promoted documents, one path per line, relative to the repo: the *.md files of <to> that differ from
          <from> (added, changed or renamed in); with no --from, every *.md file of <to>.
check     One line "document: <path>" per promoted document, one line per finding, one "pre-existing: <finding>" per
          finding the range did not introduce, then "documents: N, M finding(s)":
  place:  only by the conventions the repository itself follows (rules/docs.md), read in <from> (no --from: in <to>),
          never the workspace's layout imposed on a project that keeps another one:
          a decision record of a docs/decisions/ folder is named NNNN-<kebab-title>.md, its number used by no other
          record of that folder, when the repository has that folder and names every record of it so;
          a page below a docs/ folder (not a README.md) is linked from the README.md of its folder or of a folder
          above it up to that docs/ folder, when the repository keeps docs/README.md as the index of its pages (it
          links every page there; a link of an index to a folder below it that holds the page, decisions/, counts).
          The workspace and its maintenance follow both, so both apply to them.
  broken: a reference of the document to a path <to> does not hold (a Markdown link or image, a reference
          definition, an HTML href or src; relative to the document, or to the repo root when it starts with /), and
          a reference of any other *.md file of <to> to a document the range deleted or renamed away.
          Not judged: a URL (a scheme, or //), the anchor of a reference (#...: only the file is judged), what is in
          code (fenced blocks, inline code), a path outside the repo, and a path inside another repository (a
          nested repo of the checkout, a submodule).
standard  The findings of a failed markdownlint run (its output in <file>, run on the promoted documents of a worktree
          of <to> at <folder>, relative to the workspace root): one "standard: <path>:<line>: <finding>" per finding
          the range introduced, one "pre-existing: ..." per other one. An output that names no finding of those
          documents (the tool itself failed) is printed and is a finding.

Exit codes: 0 no finding (list: printed); 1 a finding, or git could not read a commit; 2 usage error.
Examples:
  python3 -I scripts/flow-docs.py check --repo projects/acme/billing-api --from v1.0.0 --to v1.1.0-rc.2
  python3 -I scripts/flow-docs.py list --repo projects/acme/billing-api --from v1.0.0 --to v1.1.0-rc.2
  python3 -I scripts/flow-docs.py standard --repo projects/acme/billing-api --from v1.0.0 --to v1.1.0-rc.2 \\
      --at .work/release-tests/billing-api --output .work/release-tests/markdown.out
"""

import importlib.util
import os
import posixpath
import re
import subprocess
import sys
import urllib.parse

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

README = 'README.md'
RECORDS = 'Decision records'
GITLINK = '160000'
FENCE = re.compile(r'^\s{0,3}(`{3,}|~{3,})')
CODE_SPAN = re.compile(r'(`+)(.+?)\1')
INLINE = re.compile(
    r'!?\[(?:[^\[\]]|\[[^\[\]]*\])*\]\(\s*(<[^>]*>|[^\s)]+)(?:\s+(?:"[^"]*"|\'[^\']*\'|\([^)]*\)))?\s*\)'
)
DEFINITION = re.compile(r'^\s{0,3}\[[^\]]+\]:\s*(<[^>]*>|\S+)')
HTML = re.compile(r'<(?:a|img)\b[^>]*?\b(?:href|src)\s*=\s*["\']([^"\']+)["\']', re.IGNORECASE)
SCHEME = re.compile(r'[A-Za-z][A-Za-z0-9+.-]*:')
RECORD = re.compile(r'(\d{4})-[a-z0-9]+(?:-[a-z0-9]+)*\.md')
HUNK = re.compile(r'^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@')
LINT = re.compile(r'^(?:/work/)?(\S+?\.md):(\d+)(?::\d+)?\s+(.*)$', re.IGNORECASE)


def is_document(path):
    """True for a Markdown file."""
    return path.lower().endswith('.md')


# ----- reading the repository -----


class Tree:
    """The files of one commit of a repo: their paths, folders, other repositories inside and Markdown texts."""

    def __init__(self, git, rev):
        """Reads the commit's tree; raises Refused when git cannot."""
        self.git, self.rev = git, rev
        code, out = git.run('ls-tree', '-r', '-z', '--full-tree', rev)
        if code != 0:
            raise Refused(f'git could not read the tree of {rev} in {git.repo}')
        self.files, self.blobs, self.gitlinks = set(), {}, set()
        for entry in filter(None, out.split('\0')):
            meta, _, path = entry.partition('\t')
            mode, kind, sha = meta.split()
            if mode == GITLINK:
                self.gitlinks.add(path)
                continue
            if kind == 'blob':
                self.files.add(path)
                self.blobs[path] = sha
        self.folders = {posixpath.dirname(p) for p in self.files}
        for folder in list(self.folders):
            while folder:
                folder = posixpath.dirname(folder)
                self.folders.add(folder)
        self.texts = {}

    def holds(self, path):
        """True when the path is a file or a folder of the tree (the root included)."""
        return path in ('', '.') or path in self.files or path in self.folders

    def elsewhere(self, path):
        """True when the path lies inside another repository: a submodule, or a nested repo of the checkout."""
        parts = path.split('/')
        for i in range(1, len(parts) + 1):
            prefix = '/'.join(parts[:i])
            if prefix in self.gitlinks or os.path.exists(os.path.join(self.git.repo, prefix, '.git')):
                return True
        return False

    def read(self, paths):
        """The texts of the Markdown files given, read in one git call and kept."""
        wanted = [p for p in paths if p not in self.texts and p in self.blobs]
        if not wanted:
            return
        data = ''.join(f'{self.blobs[p]}\n' for p in wanted).encode()
        try:
            done = subprocess.run(
                ['git', '-C', self.git.repo, 'cat-file', '--batch'], input=data, capture_output=True, check=False,
                timeout=gf.GIT_TIMEOUT,
            )  # fmt: skip
        except (OSError, subprocess.TimeoutExpired) as error:
            raise Refused(f'git could not run in {self.git.repo}: {error}') from error
        if done.returncode != 0:
            raise Refused(f'git could not read the documents of {self.rev} in {self.git.repo}')
        out, at = done.stdout, 0
        for path in wanted:
            end = out.index(b'\n', at)
            size = int(out[at:end].split()[2])
            self.texts[path] = out[end + 1 : end + 1 + size].decode('utf-8', 'replace')
            at = end + 1 + size + 1

    def text(self, path):
        """The text of a Markdown file of the tree."""
        self.read([path])
        return self.texts.get(path, '')


def changes(git, start, end):
    """(promoted, gone, whole) of a range: the documents of end that differ from start (added, changed or renamed
    in), {path: new path or None} of the documents it deleted or renamed away, and the documents it added, copied or
    renamed in (every line of them is the range's)."""
    code, out = git.run('-c', 'core.quotepath=off', 'diff', '--name-status', '-z', '-M', '--no-ext-diff', start, end)
    if code != 0:
        raise Refused(f'git could not compare {start} with {end} in {git.repo}')
    promoted, gone, whole, items, i = [], {}, set(), out.split('\0'), 0
    while i < len(items):
        status = items[i]
        if not status:
            i += 1
            continue
        if status[0] in 'RC':
            old, new = items[i + 1], items[i + 2]
            i += 3
            if status[0] == 'R' and is_document(old):
                gone[old] = new
        else:
            old = new = items[i + 1]
            i += 2
            if status[0] == 'D':
                if is_document(old):
                    gone[old] = None
                continue
        if is_document(new):
            promoted.append(new)
            if status[0] in 'ARC':
                whole.add(new)
    return sorted(set(promoted)), gone, whole


def changed_lines(git, start, end, paths):
    """{path: line numbers of end} of the lines a range adds or changes in the documents given (changed in place);
    a deletion marks the lines around it, which it may break."""
    if not paths:
        return {}
    code, out = git.run(
        '-c', 'core.quotepath=off', 'diff', '-U0', '--no-ext-diff', '--no-color', start, end, '--', *paths
    )  # fmt: skip
    if code != 0:
        raise Refused(f'git could not compare {start} with {end} in {git.repo}')
    found, current = {p: set() for p in paths}, None
    for line in out.splitlines():
        if line.startswith('+++ '):
            name = line[4:].strip('"')
            current = name[2:] if name.startswith('b/') else None
            continue
        hunk = HUNK.match(line)
        if current is None or not hunk:
            continue
        first = int(hunk.group(1))
        count = int(hunk.group(2)) if hunk.group(2) is not None else 1
        found.setdefault(current, set()).update(range(first, first + count) if count else (first, first + 1))
    return found


class Range:
    """What a range promotes: the tree of its end, the tree of its start (None with no start: every document of the
    end is new), the documents promoted and gone, the ones whole (added, copied or renamed in) and the lines it adds
    or changes in the others."""

    def __init__(self, git, start, end):
        """Reads the range; raises Refused when git cannot."""
        self.tree = Tree(git, end)
        self.base = Tree(git, start) if start else None
        if not start:
            self.promoted = sorted(p for p in self.tree.files if is_document(p))
            self.gone, self.whole, self.lines = {}, set(self.promoted), {}
            return
        promoted, self.gone, whole = changes(git, start, end)
        self.promoted = [p for p in promoted if p in self.tree.files]
        self.whole = whole & set(self.promoted)
        self.lines = changed_lines(git, start, end, [p for p in self.promoted if p not in self.whole])

    def introduced(self, document, line):
        """True when the range wrote that line of the document: a document whole, or a line it adds or changes."""
        return document in self.whole or line in self.lines.get(document, ())

    def removed(self, path):
        """True when the start holds the path: a reference to it that breaks, the range broke."""
        return self.base is not None and self.base.holds(path)

    def conventions(self):
        """The tree whose conventions judge a place: the start, what the repository already follows; else the end."""
        return self.base or self.tree


def documents(git, start, end):
    """The Range of a range; no start: every document of end."""
    return Range(git, start, end)


# ----- references -----


def code_free(text):
    """The lines of a Markdown text with fenced blocks and inline code blanked, the line numbers kept."""
    lines, fence = [], None
    for line in text.splitlines():
        opened = FENCE.match(line)
        if fence:
            if opened and opened.group(1)[0] == fence[0] and len(opened.group(1)) >= len(fence):
                fence = None
            lines.append('')
            continue
        if opened:
            fence = opened.group(1)
            lines.append('')
            continue
        lines.append(CODE_SPAN.sub(lambda m: ' ' * len(m.group(0)), line))
    return lines


def references(text):
    """[(line number, target)] of the references of a Markdown text, outside code."""
    found = []
    for number, line in enumerate(code_free(text), 1):
        for pattern in (INLINE, DEFINITION, HTML):
            for match in pattern.finditer(line):
                found.append((number, match.group(1).strip('<>').strip()))
    return found


def resolve(document, target):
    """The repo path a reference of a document names, or None when it is not judged (a URL, an anchor alone, a path
    outside the repo)."""
    if not target or target.startswith(('#', '//')) or SCHEME.match(target):
        return None
    path = urllib.parse.unquote(target.split('#', 1)[0].split('?', 1)[0])
    if not path:
        return None
    if path.startswith('/'):
        joined = posixpath.normpath(path.lstrip('/') or '.')
    else:
        joined = posixpath.normpath(posixpath.join(posixpath.dirname(document), path))
    if joined == '..' or joined.startswith('../'):
        return None
    return '' if joined == '.' else joined


def broken_from(tree, document):
    """[(line number, path, finding)] of the references of a document to a path its tree does not hold."""
    found = []
    for number, target in references(tree.text(document)):
        path = resolve(document, target)
        if path is None or tree.holds(path) or tree.elsewhere(path):
            continue
        found.append((number, path, f'broken: {document}:{number}: {target} (no {path} in this version)'))
    return found


def broken_to(tree, promoted, gone):
    """The findings of the references of the other documents to a document the range deleted or renamed away."""
    if not gone:
        return []
    others = sorted(p for p in tree.files if is_document(p) and p not in set(promoted))
    tree.read(others)
    found = []
    for document in others:
        for number, target in references(tree.text(document)):
            path = resolve(document, target)
            if path not in gone or tree.holds(path):
                continue
            moved = gone[path]
            what = f'renamed to {moved}' if moved else 'deleted'
            found.append(f'broken: {document}:{number}: {target} ({path} was {what} by this promotion)')
    return found


# ----- the place of a document -----


def docs_root(path):
    """The nearest folder named docs that holds the path, or None."""
    parts = path.split('/')[:-1]
    for i in range(len(parts), 0, -1):
        if parts[i - 1] == 'docs':
            return '/'.join(parts[:i])
    return None


def numbers_records(tree, folder):
    """True when the repository names the records of a decision folder the workspace's way: the tree holds the folder
    and names every record of it (a document, its README.md aside) NNNN-<kebab-title>.md. Another format is the
    repository's own and never imposed (rules/docs.md "Decision records")."""
    if folder not in tree.folders:
        return False
    names = [posixpath.basename(p) for p in tree.files if posixpath.dirname(p) == folder and is_document(p)]
    return all(name == README or RECORD.fullmatch(name) for name in names)


def record_place(tree, document, conventions=None):
    """The findings of a decision record of a docs/decisions/ folder: its name, and its number used once; only when
    the conventions tree (default: tree) numbers the records of that folder."""
    folder, name = posixpath.split(document)
    if posixpath.basename(folder) != 'decisions' or posixpath.basename(posixpath.dirname(folder)) != 'docs':
        return []
    if name == README or not numbers_records(conventions or tree, folder):
        return []
    named = RECORD.fullmatch(name)
    if not named:
        return [f'place: {document}: a decision record is named NNNN-<kebab-title>.md (rules/docs.md "{RECORDS}")']
    same = sorted(
        p
        for p in tree.files
        if posixpath.dirname(p) == folder and p != document and posixpath.basename(p).startswith(f'{named.group(1)}-')
    )
    return [f'place: {document}: its number {named.group(1)} is used by {other} too' for other in same]


def keeps_index(tree, root):
    """True when the repository keeps the README.md of a docs/ folder as the index of its pages: the tree holds it
    and every page below that folder is linked (unlinked finds none). A docs/ folder with no index, or one that leaves
    pages out, follows another convention, never imposed (rules/docs.md "docs/ of a project")."""
    if posixpath.join(root, README) not in tree.files:
        return False
    pages = [p for p in tree.files if is_document(p) and posixpath.basename(p) != README and docs_root(p) == root]
    tree.read([p for p in tree.files if posixpath.basename(p) == README and p.startswith(f'{root}/')])
    return not any(unlinked(tree, page) for page in pages)


def index_place(tree, document, conventions=None):
    """The finding of a page below a docs/ folder that no index links, only when the conventions tree (default: tree)
    keeps an index of that folder (keeps_index)."""
    root = docs_root(document)
    if root is None or posixpath.basename(document) == README or not keeps_index(conventions or tree, root):
        return []
    return unlinked(tree, document)


def unlinked(tree, document):
    """The finding of a page below a docs/ folder that no index links: the README.md of its folder or of one above it,
    up to that docs/ folder, when one exists."""
    root = docs_root(document)
    if root is None or posixpath.basename(document) == README:
        return []
    indexes, folder = [], posixpath.dirname(document)
    while True:
        index = posixpath.join(folder, README)
        if index in tree.files:
            indexes.append(index)
        if folder == root:
            break
        folder = posixpath.dirname(folder)
    if not indexes:
        return []
    for index in indexes:
        own = posixpath.dirname(index)
        # The page itself, or a folder that holds it below the index's own folder (decisions/ for its records).
        covers = {document} | {f for f in tree.folders if f.startswith(f'{own}/') and document.startswith(f'{f}/')}
        if any(resolve(index, target) in covers for _, target in references(tree.text(index))):
            return []
    return [
        f'place: {document}: no index of its docs/ folder links it ({", ".join(indexes)}; rules/docs.md "docs/ of a '
        'project": the README.md is the index of the pages)'
    ]


def check(promotion):
    """(findings, pre-existing) of the promoted documents of a Range: their place, their references and the
    references to them. The place counts for a document the range adds or renames in, a reference it makes on a line
    it writes or to a path it took away; the rest is pre-existing."""
    tree, conventions = promotion.tree, promotion.conventions()
    tree.read(promotion.promoted)
    found, left = [], []
    for document in promotion.promoted:
        place = record_place(tree, document, conventions) + index_place(tree, document, conventions)
        (found if document in promotion.whole else left).extend(place)
        for number, path, finding in broken_from(tree, document):
            new = promotion.introduced(document, number) or promotion.removed(path)
            (found if new else left).append(finding)
    return found + broken_to(tree, promotion.promoted, promotion.gone), left


def standard(promotion, at, output):
    """(findings, pre-existing, read) of a markdownlint output on a worktree of the range's end at <at>: the findings
    on a line the range wrote, the others, and how many findings of its documents the output names."""
    prefix, found, left, read = f'{at.strip("/")}/', [], [], 0
    for line in output.splitlines():
        named = LINT.match(line.strip())
        if not named or not named.group(1).startswith(prefix):
            continue
        document, number = named.group(1)[len(prefix) :], int(named.group(2))
        read += 1
        finding = f'standard: {document}:{number}: {named.group(3)}'
        (found if promotion.introduced(document, number) else left).append(finding)
    return found, left, read


# ----- command line -----


def revisions(args):
    """(Git of --repo, from commit or None, to commit), checked."""
    git = gf.Git(args.repo)
    end = git.commit(args.to)
    if not end:
        raise Usage(f'--to names no commit of {args.repo}: {args.to}')
    start = None
    if args.start:
        start = git.commit(args.start)
        if not start:
            raise Usage(f'--from names no commit of {args.repo}: {args.start}')
    return git, start, end


def cmd_list(args):
    """Prints the promoted documents; returns the exit code."""
    git, start, end = revisions(args)
    for path in documents(git, start, end).promoted:
        print(path)
    return EXIT_OK


def cmd_check(args):
    """Prints the documents and their findings; returns the exit code."""
    git, start, end = revisions(args)
    promotion = documents(git, start, end)
    found, left = check(promotion)
    for path in promotion.promoted:
        print(f'document: {path}')
    for line in found:
        print(line)
    for line in left:
        print(f'pre-existing: {line}')
    print(f'documents: {len(promotion.promoted)}, {len(found)} finding(s)')
    return EXIT_REFUSED if found else EXIT_OK


def cmd_standard(args):
    """Prints the findings of a markdownlint output the range introduced; returns the exit code."""
    git, start, end = revisions(args)
    try:
        with open(args.output, encoding='utf-8', errors='replace') as handle:
            output = handle.read()
    except OSError as error:
        raise Usage(f'--output cannot be read: {error}') from error
    found, left, read = standard(documents(git, start, end), args.at, output)
    for line in found:
        print(line)
    for line in left:
        print(f'pre-existing: {line}')
    if not read:
        print('standard: the check failed and names no finding of these documents (its output below)')
        for line in output.splitlines():
            print(f'  {line}')
        return EXIT_REFUSED
    print(f'standard: {len(found)} finding(s) of this promotion, {len(left)} pre-existing (not judged)')
    return EXIT_REFUSED if found else EXIT_OK


def parse_args(argv):
    """The parsed command line."""
    parser = Parser(prog='flow-docs.py', add_help=False)
    sub = parser.add_subparsers(dest='command', required=True, parser_class=Parser)
    for name in ('list', 'check', 'standard'):
        one = sub.add_parser(name, add_help=False)
        one.add_argument('--repo', required=True)
        one.add_argument('--from', dest='start')
        one.add_argument('--to', required=True)
        if name == 'standard':
            one.add_argument('--at', required=True)
            one.add_argument('--output', required=True)
    return parser.parse_args(argv)


def main(argv=None):
    """Runs a command; returns the exit code."""
    argv = sys.argv[1:] if argv is None else argv
    if not argv or '--help' in argv or '-h' in argv:
        print(__doc__, file=sys.stdout if argv else sys.stderr)
        return EXIT_OK if argv else EXIT_USAGE
    try:
        args = parse_args(argv)
        return {'list': cmd_list, 'check': cmd_check, 'standard': cmd_standard}[args.command](args)
    except Usage as error:
        print(f'error: {error}', file=sys.stderr)
        return EXIT_USAGE
    except Refused as error:
        print(f'refused: {error}', file=sys.stderr)
        return EXIT_REFUSED


if __name__ == '__main__':
    sys.exit(main())
