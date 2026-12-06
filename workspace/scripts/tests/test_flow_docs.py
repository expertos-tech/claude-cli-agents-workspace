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

    def __init__(self, files, diff='', repo='/nowhere', fail=()):
        """files: the tree of the commit read; diff: the -z output of git diff --name-status."""
        self.files, self.diff, self.repo, self.fail = files, diff, repo, set(fail)

    def run(self, *args):
        """ls-tree and diff, as git prints them; a command of fail exits 1."""
        command = next(a for a in args if a in ('ls-tree', 'diff'))
        if command in self.fail:
            return 1, ''
        if command == 'diff':
            return 0, self.diff
        entries = []
        for path, text in sorted(self.files.items()):
            mode, kind = ('160000', 'commit') if text is None else ('100644', 'blob')
            entries.append(f'{mode} {kind} {"0" * 40}\t{path}')
        return 0, '\0'.join(entries) + '\0'


def tree_of(files, **git):
    """A Tree of the files given, its texts known (no git call to read them)."""
    found = fdoc.Tree(FakeGit(files, **git), 'T')
    found.texts = {p: t for p, t in files.items() if t is not None}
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
        promoted, gone = fdoc.changes(FakeGit({}, diff=diff), 'F', 'T')
        self.assertEqual(promoted, ['README.md', 'b.md', 'docs/howto.md', 'docs/new.md'])
        self.assertEqual(gone, {'docs/old.md': 'docs/howto.md', 'docs/gone.md': None})
        with self.assertRaises(fdoc.Refused):
            fdoc.changes(FakeGit({}, fail=['diff']), 'F', 'T')

    def test_documents_with_and_without_a_start(self):
        """No start: every document of the tree; else the promoted ones still in the tree."""
        git = FakeGit({'README.md': 'x', 'a.py': 'x'}, diff='M\0README.md\0A\0x.md\0')
        self.assertEqual(fdoc.documents(git, None, 'T')[1:], (['README.md'], {}))
        self.assertEqual(fdoc.documents(git, 'F', 'T')[1:], (['README.md'], {}))


class TestCheck(unittest.TestCase):
    """The place and the references of the promoted documents."""

    def test_broken_from_a_document(self):
        """A path the version lacks; a folder, the root, a URL and another repository are fine."""
        tree = tree_of({
            'README.md': '[a](docs/) [b](/) [c](https://example.com) [d](sdk/x.md) [e](docs/missing.md)\n',
            'docs/a.md': '# A\n', 'sdk': None,
        })  # fmt: skip
        found = fdoc.broken_from(tree, 'README.md')
        self.assertEqual(found, ['broken: README.md:1: docs/missing.md (no docs/missing.md in this version)'])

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
        """Named NNNN-<kebab-title>.md, the number used once; its README and other folders are not records."""
        files = {
            'docs/decisions/README.md': '', 'docs/decisions/0001-one.md': '', 'docs/decisions/0001-two.md': '',
            'docs/decisions/adr.md': '', 'notes/decisions/adr.md': '', 'docs/decisions/0002-Two.md': '',
        }  # fmt: skip
        tree = tree_of(files)
        self.assertEqual(
            fdoc.record_place(tree, 'docs/decisions/0001-two.md'),
            ['place: docs/decisions/0001-two.md: its number 0001 is used by docs/decisions/0001-one.md too'],
        )
        for bad in ('docs/decisions/adr.md', 'docs/decisions/0002-Two.md'):
            self.assertIn('a decision record is named NNNN-<kebab-title>.md', fdoc.record_place(tree, bad)[0])
        for fine in ('docs/decisions/README.md', 'notes/decisions/adr.md'):
            self.assertEqual(fdoc.record_place(tree, fine), [])

    def test_the_index_of_the_pages(self):
        """Linked from the README.md of its folder or above, up to docs/; a link to a folder holding it counts; no
        index: nothing judged; a README.md and a file out of docs/ are no pages."""
        tree = tree_of({
            'docs/README.md': '[a](a.md) [d](decisions/)\n', 'docs/a.md': '', 'docs/b.md': '',
            'docs/decisions/0001-x.md': '', 'docs/guides/README.md': '[c](c.md)\n', 'docs/guides/c.md': '',
            'docs/guides/e.md': '', 'tools/x/docs/api.md': '', 'notes/n.md': '',
        })  # fmt: skip
        for fine in ('docs/a.md', 'docs/decisions/0001-x.md', 'docs/guides/c.md', 'tools/x/docs/api.md',
                     'notes/n.md', 'docs/README.md'):  # fmt: skip
            self.assertEqual(fdoc.index_place(tree, fine), [], fine)
        self.assertIn('no index of its docs/ folder links it (docs/README.md;', fdoc.index_place(tree, 'docs/b.md')[0])
        self.assertIn('(docs/guides/README.md, docs/README.md;', fdoc.index_place(tree, 'docs/guides/e.md')[0])
        self.assertEqual(fdoc.docs_root('a/docs/b/c.md'), 'a/docs')
        self.assertIsNone(fdoc.docs_root('docs'))

    def test_check_puts_them_together(self):
        """Place, references from the documents and to the documents gone, in one list."""
        tree = tree_of({'README.md': '[g](docs/guide.md)\n', 'docs/howto.md': '[x](nope.md)\n'})
        found = fdoc.check(tree, ['docs/howto.md'], {'docs/guide.md': 'docs/howto.md'})
        self.assertEqual(len(found), 2)
        self.assertTrue(found[0].startswith('broken: docs/howto.md:1: nope.md'))
        self.assertTrue(found[1].startswith('broken: README.md:1: docs/guide.md'))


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
            tree = tree_of({'README.md': '[x](y.md)\n'})
            with mock.patch.object(fdoc, 'documents', return_value=(tree, ['README.md'], {})):
                code, out, _ = run('check', '--repo', 'r', '--from', 'v1.0.0', '--to', 'HEAD')
                self.assertEqual(code, 1)
                self.assertEqual(
                    out, 'document: README.md\nbroken: README.md:1: y.md (no y.md in this version)\n'
                    'documents: 1, 1 finding(s)\n',
                )  # fmt: skip
                self.assertEqual(run('list', '--repo', 'r', '--to', 'HEAD'), (0, 'README.md\n', ''))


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


if __name__ == '__main__':
    unittest.main()
