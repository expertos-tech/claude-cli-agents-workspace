"""Tests of workbranch.driver (the merge driver of the index for an index program given as an argv) and of the argv of
a program (common.program_argv, common.program_at). Invented data only (billing-api)."""

import os
import shlex
import sys
import unittest

import helpers
from helpers import git
from workbranch import common, driver


class ProgramTest(unittest.TestCase):
    """The argv of a program given as a path or as a list, and the place of the program's file in it."""

    def test_a_path_and_a_list(self):
        """A path runs with this interpreter, as always; a list is the argv itself, the arguments after it."""
        self.assertEqual(common.program_argv('/x/flow.py', 'type', 'qa'),
                         [sys.executable, '-I', '-B', '/x/flow.py', 'type', 'qa'])  # fmt: skip
        self.assertEqual(common.program_argv(['bash', '/x/flow.sh', '-q'], 'qa'), ['bash', '/x/flow.sh', '-q', 'qa'])

    def test_the_file_of_the_program(self):
        """The first word, or, after an interpreter, its first word that is no option; none for -m and -c."""
        for words, at in ((['/x/tool', '--profile', 'p'], 0), (['python3', '-I', '-B', '/x/flow.py', '--a'], 3),
                          (['/usr/bin/python3.12', '-X', 'utf8', 'flow.py'], 3), (['bash', 'flow.sh'], 1),
                          (['python3', '-m', 'flow'], None), (['python3'], None)):  # fmt: skip
            self.assertEqual(common.program_at(words), at, words)


class DriverTest(helpers.RepoCase):
    """name, command, configure and check_changed, on a throwaway repository."""

    def setUp(self):
        """A repository and an index program given as an argv, its launcher in a folder with a blank in its name."""
        super().setUp()
        self.source, _ = self.repo()
        self.log = os.path.join(self.base, 'calls.log')
        launcher = helpers.launcher(os.path.join(self.base, 'tool kit'), 'index', helpers.INDEX_PY, self.log)
        self.program = ['python3', '-I', '-B', launcher, '--profile', 'a b.json']

    def library(self, text):
        """A bash library of that text; returns its path."""
        path = os.path.join(self.base, 'library.sh')
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(text)
        return path

    def test_name(self):
        """The library's INDEX_DRIVER, else its INDEX_DRIVER_NAME, never the environment's; none: refused."""
        self.assertEqual(driver.name(helpers.INDEX_DRIVER_LIB), helpers.INDEX_DRIVER_NAME)
        both = self.library('INDEX_DRIVER=acme-index\nINDEX_DRIVER_NAME="the index of acme"\n')
        self.assertEqual(driver.name(both), 'acme-index')
        os.environ['INDEX_DRIVER'] = 'other'
        self.addCleanup(os.environ.pop, 'INDEX_DRIVER', None)
        with self.assertRaises(common.Refused):
            driver.name(self.library('true\n'))

    def test_configure_quotes_each_word(self):
        """The driver of the path's own configuration is the argv, each word quoted, then git's four files; a % of a
        word is doubled."""
        driver.configure(self.source, helpers.INDEX_DRIVER_LIB, self.program)
        said = git(self.source, 'config', '--local', f'merge.{helpers.INDEX_DRIVER_NAME}.driver')
        self.assertEqual(said, f'{shlex.join(self.program)} merge-driver %O %A %B %P')
        self.assertEqual(shlex.split(said)[: len(self.program)], self.program)
        self.assertEqual(driver.command(['tool', '100%A']), 'tool 100%%A merge-driver %O %A %B %P')

    def test_check_changed(self):
        """Only an index.json merged by the driver is checked, by the argv on its data root; its failure is named."""
        name = helpers.INDEX_DRIVER_NAME
        self.commit(self.source, '.gitattributes', f'data/requests/index.json merge={name}\n')
        before = git(self.source, 'rev-parse', 'HEAD')
        self.commit(self.source, 'other/requests/index.json', 'not json\n')
        after = self.commit(self.source, 'notes.md', 'billing-api\n')
        lib = helpers.INDEX_DRIVER_LIB
        self.assertEqual(driver.check_changed(self.source, lib, self.program, before, after), '')
        self.assertEqual(helpers.calls(self.log), [])
        after = self.commit(self.source, 'data/requests/index.json', 'not json\n')
        said = driver.check_changed(self.source, lib, self.program, before, after)
        self.assertIn('the index check of data/requests/index.json failed', said)
        data = os.path.join(self.source, 'data')
        self.assertEqual(helpers.calls(self.log), [['index', '--profile', 'a b.json', '--root', data, 'check']])

    def test_check_changed_keeps_the_lines_of_the_check(self):
        """What the check printed, stdout then stderr, comes before the line naming its index."""
        self.commit(self.source, '.gitattributes', f'data/requests/index.json merge={helpers.INDEX_DRIVER_NAME}\n')
        before = git(self.source, 'rev-parse', 'HEAD')
        after = self.commit(self.source, 'data/requests/index.json', '{}\n')
        script = os.path.join(self.base, 'check.sh')
        with open(script, 'w', encoding='utf-8') as handle:
            handle.write('echo "FAIL file-entry: data/requests/to-do/stray.md has no entry"\n'
                         'echo "1 problem" >&2\nexit 1\n')  # fmt: skip
        self.assertEqual(
            driver.check_changed(self.source, helpers.INDEX_DRIVER_LIB, ['bash', script], before, after),
            'FAIL file-entry: data/requests/to-do/stray.md has no entry\n1 problem\n'
            'the index check of data/requests/index.json failed',
        )
