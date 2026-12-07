"""Unit tests of scripts/flow-docs.py, in-process so the coverage gate measures them.

The rules run on texts and on a tree read from a fake git (FakeGit), so they are measured where git is not installed;
one class runs the command line on a real throwaway repository when git is there. The production end to end is proven
by the group "production" of scripts/tests/git-flow/. Names are invented (acme, billing-api).
"""

import contextlib
import importlib.util
import io
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location('flow_docs', SCRIPTS / 'flow-docs.py')
fdoc = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(fdoc)


def run(*argv):
    """Runs main in-process; returns (exit code, stdout, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = fdoc.main(list(argv))
    return code, out.getvalue(), err.getvalue()


class FakeGit:
    """A repository read from the files given ({path: text}, a None text: a submodule) and a diff given."""

    def __init__(self, files, diff='', repo='/nowhere', fail=(), base=None, patch=''):
        """files: the tree of the commit read (base: the one of the commit F, else files); diff: the -z output of git
        diff --name-status; patch: the output of git diff -U0."""
        self.files, self.diff, self.repo, self.fail = files, diff, repo, set(fail)
        self.base, self.patch = base, patch

    def run(self, *args):
        """ls-tree and diff, as git prints them; a command of fail exits 1 (diff-U0: only the diff -U0)."""
        command = next(a for a in args if a in ('ls-tree', 'diff'))
        if command == 'diff' and '-U0' in args:
            return (1, '') if 'diff-U0' in self.fail else (0, self.patch)
        if command in self.fail:
            return 1, ''
        if command == 'diff':
            return 0, self.diff
        files = self.base if self.base is not None and args[-1] == 'F' else self.files
        entries = []
        for path, text in sorted(files.items()):
            mode, kind = ('160000', 'commit') if text is None else ('100644', 'blob')
            entries.append(f'{mode} {kind} {"0" * 40}\t{path}')
        return 0, '\0'.join(entries) + '\0'


def tree_of(files, **git):
    """A Tree of the files given, its texts known (no git call to read them)."""
    found = fdoc.Tree(FakeGit(files, **git), 'T')
    found.texts = {p: t for p, t in files.items() if t is not None}
    return found


def range_of(files, diff, base=None, patch=''):
    """A Range from F to T of a FakeGit, the texts of both trees known."""
    with mock.patch.object(fdoc.Tree, 'read', lambda self, paths: None):
        found = fdoc.Range(FakeGit(files, diff=diff, base=base, patch=patch), 'F', 'T')
    found.tree.texts = {p: t for p, t in files.items() if t is not None}
    if found.base is not None:
        found.base.texts = {p: t for p, t in (base if base is not None else files).items() if t is not None}
    return found


class TestReferences(unittest.TestCase):
    """What counts as a reference, and where it points."""

    def test_code_is_left_out(self):
        """Fenced blocks (``` and ~~~, a longer fence closing) and inline code are blank; the lines are kept."""
        text = 'a [x](one.md)\n```\n[y](two.md)\n```\n~~~~\n[z](three.md)\n~~~\n~~~~\n`[w](four.md)` [v](five.md)\n'
        self.assertEqual(fdoc.references(text), [(1, 'one.md'), (9, 'five.md')])

    def test_every_kind_of_reference(self):
        """Inline links and images (with a title, in angle brackets), definitions, HTML href and src."""
        text = (
            '![logo](img/logo.png "Logo") [a [b] c](<docs/with space.md>)\n'
            '[ref]: ../README.md\n'
            '<a href="guide.md">g</a> <img src=\'pic.svg\'>\n'
        )
        self.assertEqual(
            fdoc.references(text),
            [(1, 'img/logo.png'), (1, 'docs/with space.md'), (2, '../README.md'), (3, 'guide.md'), (3, 'pic.svg')],
        )

    def test_resolve(self):
        """Relative to the document, from the root with /; URLs, anchors alone and paths outside are not judged."""
        self.assertEqual(fdoc.resolve('docs/a.md', 'b.md#part'), 'docs/b.md')
        self.assertEqual(fdoc.resolve('docs/a.md', '../README.md?x=1'), 'README.md')
        self.assertEqual(fdoc.resolve('docs/a.md', '/docs/with%20space.md'), 'docs/with space.md')
        self.assertEqual(fdoc.resolve('docs/a.md', '/'), '')
        self.assertEqual(fdoc.resolve('docs/a.md', '..'), '')
        for target in ('', '#part', 'https://example.com/a.md', 'mailto:a@example.com', '//cdn.example.com/x', '?q'):
            self.assertIsNone(fdoc.resolve('docs/a.md', target), target)
        self.assertIsNone(fdoc.resolve('docs/a.md', '../../billing-web/README.md'))

    def test_is_document(self):
        """A Markdown file, any case of its extension."""
        self.assertTrue(fdoc.is_document('docs/A.MD'))
        self.assertFalse(fdoc.is_document('docs/a.txt'))


class TestTree(unittest.TestCase):
    """The tree of a commit: files, folders, other repositories, texts."""

    def test_files_folders_and_submodules(self):
        """Folders come from the files; a submodule is another repository, and so is a nested repo on disk."""
        with tempfile.TemporaryDirectory() as repo:
            os.makedirs(os.path.join(repo, 'billing-api', '.git'))
            tree = fdoc.Tree(FakeGit({'docs/a/b.md': 'x', 'sdk': None}, repo=repo), 'T')
            self.assertEqual(tree.files, {'docs/a/b.md'})
            self.assertTrue(tree.holds('docs') and tree.holds('docs/a') and tree.holds('') and tree.holds('.'))
            self.assertFalse(tree.holds('docs/b'))
            self.assertTrue(tree.elsewhere('sdk/README.md'))
            self.assertTrue(tree.elsewhere('billing-api/CHANGELOG.md'))
            self.assertFalse(tree.elsewhere('docs/a/c.md'))

    def test_a_tree_git_cannot_read(self):
        """ls-tree failing is a refusal."""
        with self.assertRaises(fdoc.Refused):
            fdoc.Tree(FakeGit({}, fail=['ls-tree']), 'T')

    def test_texts_in_one_call(self):
        """cat-file --batch read once for the files asked, kept; a file not in the tree is no text."""
        tree = fdoc.Tree(FakeGit({'a.md': 'x', 'b.md': 'x'}), 'T')
        out = b'0 blob 5\nhello\n0 blob 7\nw\xc3\xb6rld\n\n'
        with mock.patch.object(fdoc.subprocess, 'run', return_value=mock.Mock(returncode=0, stdout=out)) as git:
            tree.read(['a.md', 'b.md', 'nope.md'])
            self.assertEqual(tree.text('a.md'), 'hello')
            self.assertEqual(tree.text('b.md'), 'wörld\n')
            self.assertEqual(git.call_count, 1)
        with mock.patch.object(fdoc.subprocess, 'run', return_value=mock.Mock(returncode=1, stdout=b'')):
            fresh = fdoc.Tree(FakeGit({'a.md': 'x'}), 'T')
            with self.assertRaises(fdoc.Refused):
                fresh.read(['a.md'])
        with mock.patch.object(fdoc.subprocess, 'run', side_effect=OSError('no git')):
            fresh = fdoc.Tree(FakeGit({'a.md': 'x'}), 'T')
            with self.assertRaises(fdoc.Refused):
                fresh.read(['a.md'])

    def test_changes_of_a_range(self):
        """Added, changed and renamed-in documents are promoted; deleted and renamed-away ones are gone."""
        diff = '\0'.join(['A', 'docs/new.md', 'M', 'README.md', 'M', 'app.py', 'R095', 'docs/old.md', 'docs/howto.md',
                          'D', 'docs/gone.md', 'D', 'img.png', 'C100', 'a.md', 'b.md', '']) + '\0'  # fmt: skip
        promoted, gone, whole = fdoc.changes(FakeGit({}, diff=diff), 'F', 'T')
        self.assertEqual(promoted, ['README.md', 'b.md', 'docs/howto.md', 'docs/new.md'])
        self.assertEqual(gone, {'docs/old.md': 'docs/howto.md', 'docs/gone.md': None})
        self.assertEqual(whole, {'b.md', 'docs/howto.md', 'docs/new.md'})
        with self.assertRaises(fdoc.Refused):
            fdoc.changes(FakeGit({}, fail=['diff']), 'F', 'T')

    def test_documents_with_and_without_a_start(self):
        """No start: every document of the tree, whole; else the promoted ones still in the tree, with the lines the
        range wrote in the ones it changed (a deletion marks the lines around it)."""
        patch = (
            'diff --git a/README.md b/README.md\n--- a/README.md\n+++ b/README.md\n@@ -3 +3 @@\n-a\n+b\n'
            '@@ -7,2 +8,0 @@\n-c\n-d\n@@ -9,0 +10,2 @@\n+e\n+f\n'
        )
        git = FakeGit({'README.md': 'x', 'a.py': 'x'}, diff='M\0README.md\0A\0x.md\0', patch=patch)
        everything = fdoc.documents(git, None, 'T')
        self.assertEqual((everything.promoted, everything.gone, everything.whole), (['README.md'], {}, {'README.md'}))
        self.assertTrue(everything.introduced('README.md', 1))
        self.assertIs(everything.conventions(), everything.tree)
        changed = fdoc.documents(git, 'F', 'T')
        self.assertEqual((changed.promoted, changed.gone, changed.whole), (['README.md'], {}, set()))
        self.assertEqual(changed.lines, {'README.md': {3, 8, 9, 10, 11}})
        self.assertTrue(changed.introduced('README.md', 3) and not changed.introduced('README.md', 4))
        self.assertTrue(changed.removed('README.md') and not changed.removed('gone.md'))
        self.assertIs(changed.conventions(), changed.base)
        with self.assertRaises(fdoc.Refused):
            fdoc.changed_lines(FakeGit({}, fail=['diff-U0']), 'F', 'T', ['README.md'])
        self.assertEqual(fdoc.changed_lines(git, 'F', 'T', []), {})


class TestCheck(unittest.TestCase):
    """The place and the references of the promoted documents."""

    def test_broken_from_a_document(self):
        """A path the version lacks; a folder, the root, a URL and another repository are fine."""
        tree = tree_of({
            'README.md': '[a](docs/) [b](/) [c](https://example.com) [d](sdk/x.md) [e](docs/missing.md)\n',
            'docs/a.md': '# A\n', 'sdk': None,
        })  # fmt: skip
        found = fdoc.broken_from(tree, 'README.md')
        self.assertEqual(
            found, [(1, 'docs/missing.md', 'broken: README.md:1: docs/missing.md (no docs/missing.md in this version)')]
        )

    def test_broken_to_a_document_gone(self):
        """Another document still pointing at a document deleted or renamed away; none gone: nothing read."""
        tree = tree_of({'README.md': '[g](docs/guide.md) [o](docs/old.md)\n', 'docs/howto.md': '# H\n'})
        found = fdoc.broken_to(tree, ['docs/howto.md'], {'docs/guide.md': 'docs/howto.md', 'docs/old.md': None})
        self.assertEqual(
            found,
            [
                'broken: README.md:1: docs/guide.md (docs/guide.md was renamed to docs/howto.md by this promotion)',
                'broken: README.md:1: docs/old.md (docs/old.md was deleted by this promotion)',
            ],
        )
        self.assertEqual(fdoc.broken_to(tree, [], {}), [])

    def test_decision_records(self):
        """Named NNNN-<kebab-title>.md, the number used once, where the repository numbers its records (its
        conventions tree: the folder held, every record numbered); its README and other folders are not records."""
        files = {
            'docs/decisions/README.md': '', 'docs/decisions/0001-one.md': '', 'docs/decisions/0001-two.md': '',
            'docs/decisions/adr.md': '', 'notes/decisions/adr.md': '', 'docs/decisions/0002-Two.md': '',
        }  # fmt: skip
        tree = tree_of(files)
        numbered = tree_of({'docs/decisions/README.md': '', 'docs/decisions/0001-one.md': ''})
        self.assertEqual(
            fdoc.record_place(tree, 'docs/decisions/0001-two.md', numbered),
            ['place: docs/decisions/0001-two.md: its number 0001 is used by docs/decisions/0001-one.md too'],
        )
        for bad in ('docs/decisions/adr.md', 'docs/decisions/0002-Two.md'):
            self.assertIn('a decision record is named NNNN-<kebab-title>.md', fdoc.record_place(tree, bad, numbered)[0])
        for fine in ('docs/decisions/README.md', 'notes/decisions/adr.md'):
            self.assertEqual(fdoc.record_place(tree, fine, numbered), [])
        self.assertTrue(fdoc.numbers_records(tree_of({'docs/decisions/README.md': ''}), 'docs/decisions'))

    def test_a_project_keeps_its_own_records(self):
        """W-5: a project that names its records another way, or has no docs/decisions/ folder, is never held to the
        workspace's naming; nor is a tree that is itself out of it."""
        own = tree_of({'docs/decisions/adr-001.md': '', 'docs/decisions/README.md': ''})
        none = tree_of({'README.md': ''})
        new = tree_of({'docs/decisions/adr-retry.md': ''})
        for conventions in (own, none, None):
            self.assertEqual(fdoc.record_place(new, 'docs/decisions/adr-retry.md', conventions), [])

    def test_the_index_of_the_pages(self):
        """Linked from the README.md of its folder or above, up to docs/; a link to a folder holding it counts; no
        index: nothing judged; a README.md and a file out of docs/ are no pages."""
        tree = tree_of({
            'docs/README.md': '[a](a.md) [d](decisions/)\n', 'docs/a.md': '', 'docs/b.md': '',
            'docs/decisions/0001-x.md': '', 'docs/guides/README.md': '[c](c.md)\n', 'docs/guides/c.md': '',
            'docs/guides/e.md': '', 'tools/x/docs/api.md': '', 'notes/n.md': '',
        })  # fmt: skip
        kept = tree_of({'docs/README.md': '[a](a.md) [g](guides/)\n', 'docs/a.md': '', 'docs/guides/c.md': ''})
        for fine in ('docs/a.md', 'docs/decisions/0001-x.md', 'docs/guides/c.md', 'tools/x/docs/api.md',
                     'notes/n.md', 'docs/README.md'):  # fmt: skip
            self.assertEqual(fdoc.index_place(tree, fine, kept), [], fine)
        self.assertIn(
            'no index of its docs/ folder links it (docs/README.md;', fdoc.index_place(tree, 'docs/b.md', kept)[0]
        )
        self.assertIn('(docs/guides/README.md, docs/README.md;', fdoc.index_place(tree, 'docs/guides/e.md', kept)[0])
        self.assertEqual(fdoc.docs_root('a/docs/b/c.md'), 'a/docs')
        self.assertIsNone(fdoc.docs_root('docs'))

    def test_the_index_a_project_does_not_keep(self):
        """W-5: no docs/README.md, or one that leaves pages out, is the project's own convention: a new page there
        is never held to the workspace's index."""
        new = tree_of({'docs/README.md': '# Docs\n', 'docs/a.md': '', 'docs/new.md': ''})
        for conventions in (tree_of({'docs/a.md': ''}), tree_of({'docs/README.md': '# Docs\n', 'docs/a.md': ''})):
            self.assertEqual(fdoc.index_place(new, 'docs/new.md', conventions), [])
        self.assertTrue(fdoc.keeps_index(tree_of({'docs/README.md': '[a](a.md)\n', 'docs/a.md': ''}), 'docs'))

    def test_check_puts_them_together(self):
        """Place, references from the documents and to the documents gone, in one list."""
        files = {'README.md': '[g](docs/guide.md)\n', 'docs/howto.md': '[x](nope.md)\n'}
        promotion = range_of(files, 'R090\0docs/guide.md\0docs/howto.md\0', base={'README.md': '', 'docs/guide.md': ''})
        found, left = fdoc.check(promotion)
        self.assertEqual(len(found), 2)
        self.assertEqual(left, [])
        self.assertTrue(found[0].startswith('broken: docs/howto.md:1: nope.md'))
        self.assertTrue(found[1].startswith('broken: README.md:1: docs/guide.md'))

    def test_pre_existing_debt_is_left(self):
        """W-6: in a document the range changes, a broken reference on a line it did not write is pre-existing, and
        so is the place of a document it did not add; a reference it wrote, or to a path it took away, counts."""
        base = {
            'docs/README.md': '[a](a.md) [d](decisions/)\n', 'docs/a.md': '', 'img.png': '',
            'docs/decisions/0001-x.md': '',
            'docs/guide.md': 'old [x](missing.md)\nline\n![i](../img.png)\n',
        }  # fmt: skip
        files = {
            'docs/README.md': '[a](a.md) [d](decisions/)\n', 'docs/a.md': '', 'docs/decisions/0001-x.md': '',
            'docs/guide.md': 'old [x](missing.md)\nnew [y](nope.md)\n![i](../img.png)\n',
        }  # fmt: skip
        patch = '+++ b/docs/guide.md\n@@ -2 +2 @@\n-line\n+new [y](nope.md)\n'
        promotion = range_of(files, 'M\0docs/guide.md\0D\0img.png\0', base=base, patch=patch)
        found, left = fdoc.check(promotion)
        self.assertEqual(
            found,
            ['broken: docs/guide.md:2: nope.md (no docs/nope.md in this version)',
             'broken: docs/guide.md:3: ../img.png (no img.png in this version)'],
        )  # fmt: skip
        self.assertEqual(left, ['broken: docs/guide.md:1: missing.md (no docs/missing.md in this version)'])

    def test_the_standard_judges_what_the_range_wrote(self):
        """W-6: a markdownlint finding on a line the range wrote, or in a document it added, counts; one on a line it
        left is pre-existing; lines of other paths and the tool's own lines are not read."""
        files = {'docs/a.md': '', 'docs/new.md': ''}
        patch = '+++ b/docs/a.md\n@@ -4 +4 @@\n-x\n+y\n'
        promotion = range_of(files, 'M\0docs/a.md\0A\0docs/new.md\0', base={'docs/a.md': ''}, patch=patch)
        output = (
            'Finding: /work/.work/release-tests/sdk/docs/a.md\n'
            '.work/release-tests/sdk/docs/a.md:2 error MD022/blanks-around-headings Headings\n'
            '.work/release-tests/sdk/docs/a.md:4:3 error MD009/no-trailing-spaces Trailing spaces\n'
            '/work/.work/release-tests/sdk/docs/new.md:1 error MD041/first-line-heading First line\n'
            '.work/release-tests/other/docs/a.md:4 error MD009/no-trailing-spaces Trailing spaces\n'
        )
        found, left, read = fdoc.standard(promotion, '.work/release-tests/sdk', output)
        self.assertEqual(read, 3)
        self.assertEqual(
            found,
            ['standard: docs/a.md:4: error MD009/no-trailing-spaces Trailing spaces',
             'standard: docs/new.md:1: error MD041/first-line-heading First line'],
        )  # fmt: skip
        self.assertEqual(left, ['standard: docs/a.md:2: error MD022/blanks-around-headings Headings'])


class TestCommandLine(unittest.TestCase):
    """Help, usage errors and refusals."""

    def test_help_and_usage(self):
        """--help prints the reference; no argument, an unknown command or a missing --to is a usage error."""
        self.assertEqual(run('--help')[0], 0)
        self.assertEqual(run()[0], 2)
        self.assertEqual(run('lint', '--repo', '.', '--to', 'HEAD')[0], 2)
        self.assertEqual(run('check', '--repo', '.')[0], 2)

    def test_revisions_and_refusals(self):
        """A --to or --from that names no commit is a usage error; a refusal of git exits 1."""
        git = mock.Mock(commit=lambda rev: {'HEAD': 'T', 'v1.0.0': 'F'}.get(rev))
        with mock.patch.object(fdoc.gf, 'Git', return_value=git):
            self.assertEqual(run('list', '--repo', 'r', '--to', 'nope')[0], 2)
            self.assertEqual(run('list', '--repo', 'r', '--from', 'nope', '--to', 'HEAD')[0], 2)
            with mock.patch.object(fdoc, 'documents', side_effect=fdoc.Refused('no tree')):
                self.assertEqual(run('check', '--repo', 'r', '--to', 'HEAD'), (1, '', 'refused: no tree\n'))
            promotion = range_of(
                {'README.md': '[x](y.md)\n[z](w.md)\n'}, 'M\0README.md\0', patch='+++ b/README.md\n@@ -1 +1 @@\n'
            )
            with mock.patch.object(fdoc, 'documents', return_value=promotion):
                code, out, _ = run('check', '--repo', 'r', '--from', 'v1.0.0', '--to', 'HEAD')
                self.assertEqual(code, 1)
                self.assertEqual(
                    out, 'document: README.md\nbroken: README.md:1: y.md (no y.md in this version)\n'
                    'pre-existing: broken: README.md:2: w.md (no w.md in this version)\ndocuments: 1, 1 finding(s)\n',
                )  # fmt: skip
                self.assertEqual(run('list', '--repo', 'r', '--to', 'HEAD'), (0, 'README.md\n', ''))
                with tempfile.TemporaryDirectory() as folder:
                    lint = os.path.join(folder, 'lint.out')
                    with open(lint, 'w', encoding='utf-8') as handle:
                        handle.write('.work/release-tests/r/README.md:2 error MD009/no-trailing-spaces x\n')
                    standard = (
                        'standard',
                        '--repo',
                        'r',
                        '--to',
                        'HEAD',
                        '--at',
                        '.work/release-tests/r',
                        '--output',
                        lint,
                    )
                    code, out, _ = run(*standard)
                    self.assertEqual(code, 0)
                    self.assertIn('pre-existing: standard: README.md:2: error MD009/no-trailing-spaces x\n', out)
                    self.assertIn('standard: 0 finding(s) of this promotion, 1 pre-existing (not judged)', out)
                    with open(lint, 'w', encoding='utf-8') as handle:
                        handle.write('.work/release-tests/r/README.md:1 error MD009/no-trailing-spaces x\n')
                    self.assertEqual(run(*standard)[0], 1)
                    with open(lint, 'w', encoding='utf-8') as handle:
                        handle.write('docker: command not found\n')
                    code, out, _ = run(*standard)
                    self.assertEqual(code, 1)
                    self.assertIn(
                        'names no finding of these documents (its output below)\n  docker: command not found', out
                    )
                    self.assertEqual(run(*standard[:-1], os.path.join(folder, 'none'))[0], 2)


@unittest.skipUnless(shutil.which('git'), 'needs git')
class TestRealRepository(unittest.TestCase):
    """The command line on a throwaway repository: a renamed guide, a misnamed record, a broken link."""

    def git(self, *args):
        """Runs git in the repository, with no user configuration."""
        env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1')
        for who in ('AUTHOR', 'COMMITTER'):
            env.update({f'GIT_{who}_NAME': 't', f'GIT_{who}_EMAIL': 't@example.com'})
        subprocess.run(['git', '-C', self.repo, *args], check=True, capture_output=True, env=env)

    def write(self, path, text):
        """Writes a file of the repository."""
        target = os.path.join(self.repo, path)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, 'w', encoding='utf-8') as handle:
            handle.write(text)

    def test_a_promotion_with_findings(self):
        """The findings of the range, then a range with none."""
        with tempfile.TemporaryDirectory() as self.repo:
            self.git('init', '-q', '-b', 'main')
            self.write('README.md', '# Billing\n\nSee [the guide](docs/guide.md).\n')
            self.write('docs/README.md', '# Docs\n\n- [Guide](guide.md)\n- [Decisions](decisions/)\n')
            self.write('docs/guide.md', '# Guide\n\nThe totals keep their cents, always, in every invoice.\n')
            self.write('docs/decisions/README.md', '# Decisions\n')
            self.git('add', '-A')
            self.git('commit', '-q', '-m', 'docs: guide')
            self.git('tag', 'v1.0.0')
            self.git('mv', 'docs/guide.md', 'docs/howto.md')
            self.write('docs/decisions/adr-retry.md', '# Retry\n\nSee [the spec](spec.md).\n')
            self.git('add', '-A')
            self.git('commit', '-q', '-m', 'docs: how-to')
            code, out, _ = run('check', '--repo', self.repo, '--from', 'v1.0.0', '--to', 'HEAD')
            self.assertEqual(code, 1)
            self.assertIn('document: docs/howto.md\n', out)
            self.assertIn('place: docs/decisions/adr-retry.md: a decision record is named', out)
            self.assertIn('broken: docs/decisions/adr-retry.md:3: spec.md (no docs/decisions/spec.md', out)
            self.assertIn('broken: README.md:3: docs/guide.md (docs/guide.md was renamed to docs/howto.md', out)
            self.assertIn('broken: docs/README.md:3: guide.md', out)
            self.assertIn('place: docs/howto.md: no index of its docs/ folder links it', out)
            self.assertIn('documents: 2, 5 finding(s)', out)
            code, out, _ = run('list', '--repo', self.repo, '--from', 'v1.0.0', '--to', 'HEAD')
            self.assertEqual(out, 'docs/decisions/adr-retry.md\ndocs/howto.md\n')
            self.assertEqual(run('check', '--repo', self.repo, '--to', 'v1.0.0')[0], 0)

    def test_a_project_of_its_own_layout_and_its_debt(self):
        """W-5 and W-6: a project with no docs/ index and no docs/decisions/ adds a record named its own way and a
        page no index links: no place finding; a broken link it already had, on a line the range did not change, is
        pre-existing and blocks nothing; the one it adds blocks."""
        with tempfile.TemporaryDirectory() as self.repo:
            self.git('init', '-q', '-b', 'main')
            self.write('README.md', '# Billing\n\nSee [the old spec](spec.md).\n\nIntro.\n')
            self.write('docs/overview.md', '# Overview\n')
            self.git('add', '-A')
            self.git('commit', '-q', '-m', 'docs: start')
            self.git('tag', 'v1.0.0')
            self.write('README.md', '# Billing\n\nSee [the old spec](spec.md).\n\nIntro, longer.\n')
            self.write('docs/decisions/adr-retry.md', '# Retry\n')
            self.write('docs/runbook.md', '# Runbook\n')
            self.git('add', '-A')
            self.git('commit', '-q', '-m', 'docs: records')
            code, out, _ = run('check', '--repo', self.repo, '--from', 'v1.0.0', '--to', 'HEAD')
            self.assertEqual(code, 0, out)
            self.assertNotIn('place:', out)
            self.assertIn('pre-existing: broken: README.md:3: spec.md (no spec.md in this version)', out)
            self.assertIn('documents: 3, 0 finding(s)', out)
            self.write('README.md', '# Billing\n\nSee [the old spec](spec.md).\n\nIntro, see [x](x.md).\n')
            self.git('commit', '-q', '-am', 'docs: a new link')
            code, out, _ = run('check', '--repo', self.repo, '--from', 'v1.0.0', '--to', 'HEAD')
            self.assertEqual(code, 1)
            self.assertIn('broken: README.md:5: x.md (no x.md in this version)', out)


if __name__ == '__main__':
    unittest.main()
