"""Tests of workbranch.points: the argv of a point and its run from a folder. Invented data only (billing-api)."""

import os

import helpers
from workbranch import points


class PointsTest(helpers.RepoCase):
    """argv and run, on a folder of the base and scripts written for each test."""

    def script(self, body):
        """An executable bash script in the base folder; returns its path."""
        path = os.path.join(self.base, 'point.sh')
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(f'#!/usr/bin/env bash\n{body}\n')
        os.chmod(path, 0o755)
        return path

    def test_argv_holds_the_options_the_work_and_the_pairs(self):
        """The command, the options, the work, then each path and its branch."""
        pairs = [('/w/a', 'feat/x'), ('/w/b', 'feat/x')]
        self.assertEqual(points.argv(['p', '-q'], 'invoice-total', pairs, ['--resume']),
                         ['p', '-q', '--resume', 'invoice-total', '/w/a', 'feat/x', '/w/b', 'feat/x'])  # fmt: skip
        self.assertEqual(points.argv(['p'], 'w', []), ['p', 'w'])

    def test_run_from_the_folder_with_stdin_closed(self):
        """The program runs in the folder given, reads nothing from stdin, and its stdout and exit come back."""
        folder = os.path.join(self.base, 'billing-api')
        os.makedirs(folder)
        program = self.script('pwd -P; read -r line || echo "stdin closed"; echo "$*"; exit 3')
        code, said = points.run([program, 'invoice-total'], folder)
        self.assertEqual(code, 3)
        self.assertEqual(said.splitlines(), [os.path.realpath(folder), 'stdin closed', 'invoice-total'])

    def test_a_program_that_cannot_start(self):
        """A missing program: no exit code, the reason."""
        code, said = points.run([os.path.join(self.base, 'missing.sh')], self.base)
        self.assertIsNone(code)
        self.assertIn('missing.sh', said)

    def test_run_line_from_the_folder_its_output_and_exit_ignored(self):
        """A test point's line runs by sh -c from the folder given, stdin closed; its output, its exit code and a
        line that cannot run change nothing."""
        folder = os.path.join(self.base, 'billing-api')
        os.makedirs(folder)
        log = os.path.join(self.base, 'line.log')
        self.assertIsNone(points.run_line(f'pwd -P >"{log}"; read -r x || echo closed >>"{log}"; echo out; exit 9',
                                          folder))  # fmt: skip
        with open(log, encoding='utf-8') as handle:
            self.assertEqual(handle.read().splitlines(), [os.path.realpath(folder), 'closed'])
        self.assertIsNone(points.run_line('true', os.path.join(self.base, 'missing')))
