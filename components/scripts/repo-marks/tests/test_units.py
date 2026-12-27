"""The parts of repo-marks that need no git repository: blob ids, mark names, what a folder holds and how it is made
equal again (marks_files), the differences of two fingerprints (marks_check), and the refusals of the command line
that come before any git command. Runs anywhere: python3 -I -B tests/test_units.py [<Class>]."""

import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
# The library: the copy test-repo-marks.sh made, or the folder above; then these tests' own folder.
for folder in (os.environ.get('REPO_MARKS_LIB') or os.path.dirname(HERE), HERE):
    if folder not in sys.path:
        sys.path.insert(0, folder)

import marks_check  # noqa: E402
import marks_files  # noqa: E402
import marks_store  # noqa: E402
import support  # noqa: E402
from support import read, write  # noqa: E402


class NamesTest(unittest.TestCase):
    """Blob ids and mark names."""

    def test_blob_ids_are_gits(self):
        """The ids git gives the same bytes, in both object formats."""
        self.assertEqual(marks_files.blob_id(b'hello\n'), 'ce013625030ba8dba906f756967f9e9ca394464a')
        self.assertEqual(marks_files.blob_id(b''), 'e69de29bb2d1d6434b8b29ae775ad8c2e48c5391')
        self.assertEqual(
            marks_files.blob_id(b'', 'sha256'), '473a0f4c3be8a93681a267e3b1e9a7dcda1185436fe141f7749120a303721813'
        )

    def test_mark_names(self):
        """Parts of letters, digits, '.', '_' and '-' joined by '/', each starting with a letter or a digit."""
        for good in ('base', 'area-1/key.2', 'S_001/old/0123abcd'):
            marks_store.check_name(good)
        for bad in ('', 'a//b', '.x', 'a..b', 'x.lock', 'x.', '_state', 'a/_r1', 'a b', 'a/', '/a', 'a~1'):
            with self.assertRaises(ValueError, msg=bad):
                marks_store.check_name(bad)
        self.assertFalse(marks_store.is_name('a/_r1/heads'))


class FilesTest(unittest.TestCase):
    """A folder read into entries and made equal to them again, with no git."""

    def setUp(self):
        """A folder of the test, removed after it."""
        self.top = os.path.realpath(tempfile.mkdtemp(prefix='repo-marks-units-'))
        self.addCleanup(support.remove, self.top)

    def test_scan_tells_repositories_by_their_layout(self):
        """A .git folder makes a work tree (its files are paths, its .git is not), a bare layout a bare repository
        (nothing of it is a path), a .git file nothing special."""
        os.makedirs(os.path.join(self.top, 'work', '.git', 'objects'))
        write(os.path.join(self.top, 'work', 'a.txt'), 'a\n')
        for name in ('objects', 'refs'):
            os.makedirs(os.path.join(self.top, 'remote.git', name))
        write(os.path.join(self.top, 'remote.git', 'HEAD'), 'ref: refs/heads/main\n')
        write(os.path.join(self.top, 'linked', '.git'), 'gitdir: elsewhere\n')
        repos, paths = marks_files.scan(self.top, ['work', 'remote.git', 'linked', 'absent'])
        self.assertEqual(sorted(repos), [['remote.git', True], ['work', False]])
        self.assertEqual(paths, {'linked': 'dir', 'linked/.git': 'file', 'work': 'dir', 'work/a.txt': 'file'})

    def test_listing_leaves_out_what_git_keeps(self):
        """The git folder's files, but its objects, refs, packed-refs and index."""
        for name in ('objects/ab', 'refs/heads', 'hooks', 'info'):
            os.makedirs(os.path.join(self.top, name))
        for name in ('HEAD', 'config', 'index', 'packed-refs', 'hooks/pre-commit', 'objects/ab/cd'):
            write(os.path.join(self.top, name), 'x\n')
        self.assertEqual(
            marks_files.listing(self.top, marks_files.BY_GIT),
            {'HEAD': 'file', 'config': 'file', 'hooks': 'dir', 'hooks/pre-commit': 'file', 'info': 'dir'},
        )

    def build(self):
        """A folder with a file, an executable, a link, an empty folder and a read-only folder holding a file."""
        write(os.path.join(self.top, 'a.txt'), 'a\n')
        write(os.path.join(self.top, 'bin', 'run.sh'), '#!/bin/sh\n', 0o755)
        os.symlink('a.txt', os.path.join(self.top, 'link'))
        os.makedirs(os.path.join(self.top, 'empty'))
        write(os.path.join(self.top, 'locked', 'kept.txt'), 'kept\n', 0o444)
        os.chmod(os.path.join(self.top, 'locked'), 0o555)

    def snapshot(self):
        """(entries, {blob id: bytes}) of the folder."""
        kinds = marks_files.listing(self.top)
        entries = marks_files.describe(self.top, kinds)
        data = {e[2]: marks_files.content(os.path.join(self.top, r), e[0]) for r, e in entries.items() if e[2]}
        return entries, data

    def test_apply_makes_the_folder_equal_again(self):
        """Every kind of change undone: content, a removal, an addition, a mode, a link made a file, a folder made a
        file, an empty folder gone, a read-only folder changed inside."""
        self.build()
        entries, data = self.snapshot()
        write(os.path.join(self.top, 'a.txt'), 'changed\n')
        os.unlink(os.path.join(self.top, 'bin', 'run.sh'))
        write(os.path.join(self.top, 'new', 'deep', 'file.txt'), 'new\n')
        os.unlink(os.path.join(self.top, 'link'))
        write(os.path.join(self.top, 'link'), 'not a link\n')
        os.rmdir(os.path.join(self.top, 'empty'))
        write(os.path.join(self.top, 'empty'), 'a file now\n')
        os.chmod(os.path.join(self.top, 'locked'), 0o755)
        os.chmod(os.path.join(self.top, 'locked', 'kept.txt'), 0o644)
        write(os.path.join(self.top, 'locked', 'kept.txt'), 'changed\n')
        write(os.path.join(self.top, 'locked', 'extra.txt'), 'extra\n')
        os.chmod(os.path.join(self.top, 'locked'), 0o500)
        have = marks_files.describe(self.top, marks_files.listing(self.top))
        changed = marks_files.apply(self.top, entries, have, lambda shas: {s: data[s] for s in shas})
        self.assertGreater(changed, 0)
        self.assertEqual(marks_files.describe(self.top, marks_files.listing(self.top)), entries)
        self.assertEqual(read(os.path.join(self.top, 'locked', 'kept.txt')), 'kept\n')
        self.assertEqual(support.mode_of(os.path.join(self.top, 'locked')), 0o555)
        self.assertEqual(os.readlink(os.path.join(self.top, 'link')), 'a.txt')

    def test_apply_of_an_equal_folder_changes_nothing(self):
        """Nothing to write, nothing read from the blobs."""
        self.build()
        entries, _data = self.snapshot()
        self.assertEqual(marks_files.apply(self.top, entries, dict(entries), lambda shas: self.fail(shas)), 0)

    def test_touch_and_remove_tree(self):
        """touch sets the times, links not followed; remove_tree removes read-only folders whole."""
        self.build()
        marks_files.touch(self.top, ['a.txt', 'link', 'locked'], 1000000000)
        self.assertEqual(os.stat(os.path.join(self.top, 'a.txt')).st_mtime, 1000000000)
        self.assertEqual(os.lstat(os.path.join(self.top, 'link')).st_mtime, 1000000000)
        marks_files.remove_tree(os.path.join(self.top, 'locked'))
        self.assertFalse(os.path.exists(os.path.join(self.top, 'locked')))


class DifferencesTest(unittest.TestCase):
    """The lines of marks_check.differences."""

    def repo(self, **changes):
        """A repository's fingerprint, with the changes given."""
        entry = {'bare': False, 'refs': {'refs/heads/main': 'a' * 40}, 'symrefs': {}, 'meta': {},
                 'status': ['?? notes.txt'], 'index': ['H 100644 x 0\tREADME.md'], 'missing': 0}  # fmt: skip
        entry.update(changes)
        return entry

    def test_equal_fingerprints_have_no_difference(self):
        """Nothing to say."""
        mark = {'children': ['acme'], 'repositories': {'acme': self.repo()}, 'paths': {'acme': ['dir', 0o755, '']}}
        self.assertEqual(marks_check.differences(mark, mark), [])

    def test_each_kind_of_difference_is_named(self):
        """A new child, a repository missing and one the mark lacks, a ref moved, added and missing, a git folder
        file, a status line, an index line, objects missing, a path's content, mode and kind."""
        mark = {
            'children': ['acme', 'gone.git'],
            'repositories': {'acme': self.repo(), 'gone.git': self.repo(bare=True)},
            'paths': {
                'acme/a.txt': ['file', 0o644, 'b1'],
                'acme/b': ['dir', 0o755, ''],
                'acme/c': ['file', 0o644, 'c'],
            },
        }
        now = {
            'children': ['acme', 'gone.git', 'stray'],
            'repositories': {
                'acme': self.repo(
                    refs={'refs/heads/main': 'b' * 40, 'refs/heads/case': 'c' * 40},
                    meta={'hooks/pre-commit': ['file', 0o755, 'h']},
                    status=['?? new.txt'],
                    index=[],
                    missing=2,
                ),
                'acme/nested': self.repo(),
            },
            'paths': {'acme/a.txt': ['file', 0o444, 'b2'], 'acme/b': ['file', 0o644, 'x']},
        }
        lines = marks_check.differences(mark, now)
        for said in (
            'stray: not in the mark',
            'acme: ref refs/heads/case: not in the mark',
            f'acme: ref refs/heads/main: {"a" * 40} is now {"b" * 40}',
            'acme: git folder hooks/pre-commit: not in the mark',
            "acme: status lost: '?? notes.txt'",
            "acme: status new: '?? new.txt'",
            "acme: index lost: 'H 100644 x 0\\tREADME.md'",
            'acme: 2 marked objects missing',
            'acme/nested: a repository the mark lacks',
            'gone.git: the marked repository is missing',
            'acme/a.txt: mode 644 is now 444',
            'acme/a.txt: content changed',
            'acme/b: a dir is now a file',
            'acme/c: missing',
        ):
            self.assertIn(said, lines)


class CommandLineTest(unittest.TestCase):
    """The refusals of repo-marks.py that come before any git command, and its help."""

    def setUp(self):
        """A root folder and a store path beside it (never made)."""
        self.top = os.path.realpath(tempfile.mkdtemp(prefix='repo-marks-cli-'))
        self.addCleanup(support.remove, self.top)
        self.root = os.path.join(self.top, 'world')
        os.makedirs(os.path.join(self.root, 'acme'))
        self.store = os.path.join(self.top, 'world.marks.git')

    def test_help(self):
        """--help names the commands, the exit codes and examples."""
        done = support.cli('--help')
        self.assertEqual(done.returncode, 0)
        for said in ('mark', 'back', 'check', 'drop', 'list', 'exit codes', 'examples'):
            self.assertIn(said, done.stdout)

    def test_usage_errors_exit_2(self):
        """A missing option, a bad name, a store inside the root, a child that is not there, a root that is not
        there: exit 2, nothing made."""
        cases = (
            (['mark', '--root', self.root, '--name', 'base'], 'required'),
            (['mark', '--store', self.store, '--root', self.root, '--name', '_x'], 'not a mark name'),
            (['mark', '--store', os.path.join(self.root, 's.git'), '--root', self.root, '--name', 'b'], 'inside'),
            (['mark', '--store', self.store, '--root', self.root, '--name', 'b', '--only', 'other'], 'not a child'),
            (['mark', '--store', self.store, '--root', os.path.join(self.top, 'none'), '--name', 'b'], 'no folder'),
        )
        for words, said in cases:
            done = support.cli(*words)
            self.assertEqual(done.returncode, 2, words)
            self.assertIn(said, done.stderr, words)
        self.assertFalse(os.path.exists(self.store))

    def test_no_store_means_no_mark(self):
        """check and back of a store that is not there: no such mark, exit 1; list prints nothing."""
        for command in ('check', 'back'):
            done = support.cli(command, '--store', self.store, '--root', self.root, '--name', 'base')
            self.assertEqual(done.returncode, 1, done.stderr)
            self.assertIn('no mark base', done.stderr)
        done = support.cli('list', '--store', self.store)
        self.assertEqual((done.returncode, done.stdout), (0, ''))


if __name__ == '__main__':
    unittest.main()
