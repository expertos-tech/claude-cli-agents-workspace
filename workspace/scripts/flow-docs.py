"""The document proof of a promotion (/promote main, git-flow BR-5), computed and never written: each document a range
promotes (a Markdown file added, changed or renamed between two commits of a repository) is in its place, and no
reference from it, or to it from another Markdown file, is broken. Read only: git reads the two commits, never the
checkout; the standard of each document (markdownlint) is scripts/validate.sh --only markdown on the files list prints,
run by the caller (scripts/lib/flow-production.sh); what the document says against the other documents is the final
review's question (rules/review.md).

Usage: python3 -I scripts/flow-docs.py list --repo <path> [--from <rev>] --to <rev>
       python3 -I scripts/flow-docs.py check --repo <path> [--from <rev>] --to <rev>
       python3 -I scripts/flow-docs.py --help

list    The promoted documents, one path per line, relative to the repo: the *.md files of <to> that differ from
        <from> (added, changed or renamed in); with no --from, every *.md file of <to>.
check   One line "document: <path>" per promoted document, one line per finding, then "documents: N, M finding(s)":
  place:  where rules/docs.md puts it: a decision record of a docs/decisions/ folder is named
          NNNN-<kebab-title>.md, its number used by no other record of that folder; a page below a docs/ folder (not
          a README.md) is linked from the README.md of its folder or of a folder above it up to that docs/ folder,
          the index of the pages, when one of them exists (a link of that index to a folder below it that holds the
          page, decisions/, counts).
  broken: a reference of the document to a path <to> does not hold (a Markdown link or image, a reference
          definition, an HTML href or src; relative to the document, or to the repo root when it starts with /), and
          a reference of any other *.md file of <to> to a document the range deleted or renamed away.
          Not judged: a URL (a scheme, or //), the anchor of a reference (#...: only the file is judged), what is in
          code (fenced blocks, inline code), a path outside the repo, and a path inside another repository (a
          nested repo of the checkout, a submodule).

Exit codes: 0 no finding (list: printed); 1 a finding, or git could not read a commit; 2 usage error.
Examples:
  python3 -I scripts/flow-docs.py check --repo projects/acme/billing-api --from v1.0.0 --to v1.1.0-rc.2
  python3 -I scripts/flow-docs.py list --repo projects/acme/billing-api --from v1.0.0 --to v1.1.0-rc.2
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
    """(promoted, gone) of a range: the documents of end that differ from start (added, changed or renamed in), and
    {path: new path or None} of the documents it deleted or renamed away."""
    code, out = git.run('-c', 'core.quotepath=off', 'diff', '--name-status', '-z', '-M', '--no-ext-diff', start, end)
    if code != 0:
        raise Refused(f'git could not compare {start} with {end} in {git.repo}')
    promoted, gone, items, i = [], {}, out.split('\0'), 0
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
    return sorted(set(promoted)), gone


def documents(git, start, end):
    """(Tree of end, promoted documents, gone documents) of a range; no start: every document of end."""
    tree = Tree(git, end)
    if not start:
        return tree, sorted(p for p in tree.files if is_document(p)), {}
    promoted, gone = changes(git, start, end)
    return tree, [p for p in promoted if p in tree.files], gone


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
    """The findings of the references of a document to a path its tree does not hold."""
    found = []
    for number, target in references(tree.text(document)):
        path = resolve(document, target)
        if path is None or tree.holds(path) or tree.elsewhere(path):
            continue
        found.append(f'broken: {document}:{number}: {target} (no {path} in this version)')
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


def record_place(tree, document):
    """The findings of a decision record of a docs/decisions/ folder: its name, and its number used once."""
    folder, name = posixpath.split(document)
    if posixpath.basename(folder) != 'decisions' or posixpath.basename(posixpath.dirname(folder)) != 'docs':
        return []
    if name == README:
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


def index_place(tree, document):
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


def check(tree, promoted, gone):
    """Every finding of the promoted documents: their place, their references and the references to them."""
    tree.read(promoted)
    found = []
    for document in promoted:
        found += record_place(tree, document) + index_place(tree, document) + broken_from(tree, document)
    return found + broken_to(tree, promoted, gone)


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
    _, promoted, _ = documents(git, start, end)
    for path in promoted:
        print(path)
    return EXIT_OK


def cmd_check(args):
    """Prints the documents and their findings; returns the exit code."""
    git, start, end = revisions(args)
    tree, promoted, gone = documents(git, start, end)
    found = check(tree, promoted, gone)
    for path in promoted:
        print(f'document: {path}')
    for line in found:
        print(line)
    print(f'documents: {len(promoted)}, {len(found)} finding(s)')
    return EXIT_REFUSED if found else EXIT_OK


def parse_args(argv):
    """The parsed command line."""
    parser = Parser(prog='flow-docs.py', add_help=False)
    sub = parser.add_subparsers(dest='command', required=True, parser_class=Parser)
    for name in ('list', 'check'):
        one = sub.add_parser(name, add_help=False)
        one.add_argument('--repo', required=True)
        one.add_argument('--from', dest='start')
        one.add_argument('--to', required=True)
    return parser.parse_args(argv)


def main(argv=None):
    """Runs a command; returns the exit code."""
    argv = sys.argv[1:] if argv is None else argv
    if not argv or '--help' in argv or '-h' in argv:
        print(__doc__, file=sys.stdout if argv else sys.stderr)
        return EXIT_OK if argv else EXIT_USAGE
    try:
        args = parse_args(argv)
        return {'list': cmd_list, 'check': cmd_check}[args.command](args)
    except Usage as error:
        print(f'error: {error}', file=sys.stderr)
        return EXIT_USAGE
    except Refused as error:
        print(f'refused: {error}', file=sys.stderr)
        return EXIT_REFUSED


if __name__ == '__main__':
    sys.exit(main())
