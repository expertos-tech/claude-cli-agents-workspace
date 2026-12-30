"""Tests of the publication of a promotion to qa whose --open was given --major (lib/promote_program.py,
lib/release_log.py opened_version): the publication takes no --major, so it publishes the version commit --open
logged on the same base, with the tag --open chose. The log and the git reads by stand-ins; temporary files under
TMPDIR (scratch.py).

Run: python3 -I -B components/scripts/aiwp-cmds/tests/test_command_major.py [<TestCase>[.<test>]...]
"""

import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

TESTS = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path[:0] = [TESTS, os.path.join(os.path.dirname(TESTS), 'lib')]

import promote_program  # noqa: E402
import release_basics  # noqa: E402
import release_log  # noqa: E402
import scratch  # noqa: E402

BASE, MINOR, MAJOR = 'b' * 40, 'c' * 40, 'd' * 40


class OpenedVersion(unittest.TestCase):
    """opened_version: the newest version commit logged on a base, whatever its tag."""

    def setUp(self):
        """A log of two version commits on the same base, the major one newest, and one on another base."""
        self.folder = tempfile.mkdtemp(dir=scratch.scratch(TESTS))
        self.addCleanup(shutil.rmtree, self.folder, True)
        self.log = os.path.join(self.folder, 'promote-qa.log')
        with open(self.log, 'w', encoding='utf-8') as handle:
            for target, sha in (('v1.3.0-rc.1', MINOR), ('v2.0.0-rc.1', MAJOR), ('v9.0.0-rc.1', 'e' * 40)):
                handle.write(json.dumps({'step': 'version', 'target': target, 'sha': sha}) + '\n')
        self.parents = {f'{MINOR}^': BASE, f'{MAJOR}^': BASE, f'{"e" * 40}^': 'f' * 40}

    def test_the_newest_version_on_the_base(self):
        """The newest entry whose commit's parent is the base, with its tag; another base, none."""
        with (
            mock.patch.object(release_log, 'rev', side_effect=lambda _src, ref: self.parents.get(ref, '')),
            mock.patch.object(release_log, 'version_under', side_effect=lambda _src, sha: sha),
        ):
            self.assertEqual(release_log.opened_version(self.log, 'src', BASE), ('v2.0.0-rc.1', MAJOR))
            self.assertIsNone(release_log.opened_version(self.log, 'src', 'a' * 40))
            self.assertIsNone(release_log.opened_version(os.path.join(self.folder, 'none.log'), 'src', BASE))


class PublishAMajor(unittest.TestCase):
    """program_publish: a version commit --open made with --major is the one published, its tag that of --open."""

    def run_publish(self, opened, proof=None):
        """program_publish of projects/acme, the plan's tag v1.3.0-rc.1 and no version commit logged for it; returns
        (exit, stderr, taken_tag mock)."""
        ctx = mock.Mock(command='aiwp-cmds.sh')
        ctx.under_locks.return_value = None
        row = {'path': 'projects/acme', 'action': 'promote', 'tag': 'v1.3.0-rc.1', 'sha': BASE, 'why': ''}
        err = io.StringIO()
        with (
            mock.patch.object(promote_program, 'program_repos', return_value=[('projects/acme', '/src')]),
            mock.patch.object(promote_program, 'fetch'),
            mock.patch.object(promote_program, 'program_plan', return_value=[row]),
            mock.patch.object(promote_program, 'version_logged', return_value=None),
            mock.patch.object(promote_program, 'opened_version', return_value=opened),
            mock.patch.object(promote_program, 'standing', side_effect=lambda *words: words[-1]),
            mock.patch.object(promote_program, 'taken_tag') as taken,
            mock.patch.object(promote_program, 'proven', return_value=proof),
            redirect_stdout(io.StringIO()),
            redirect_stderr(err),
        ):
            try:
                code = promote_program.program_publish(ctx, ['promote', 'qa', 'acme'], ['acme'])
            except release_basics.Exit as stop:
                code = stop.code
        return code, err.getvalue(), taken

    def test_the_major_of_open_is_published(self):
        """The version --open logged with its major tag is the commit the publication goes on with (here: its proof
        asked for), the tag checked against the remote first."""
        code, said, taken = self.run_publish(('v2.0.0-rc.1', MAJOR))
        self.assertEqual(code, 1, said)
        self.assertIn(f'aiwp-cmds.sh prove projects/acme {MAJOR} --test', said)
        self.assertNotIn('no version commit', said)
        taken.assert_called_once_with(mock.ANY, mock.ANY, '/src', BASE)

    def test_no_version_commit_still_refused(self):
        """No version commit logged on the base at all: refused as before, naming the plan's tag."""
        code, said, _taken = self.run_publish(None)
        self.assertNotEqual(code, 0)
        self.assertIn('no version commit of v1.3.0-rc.1', said)


if __name__ == '__main__':
    unittest.main()
