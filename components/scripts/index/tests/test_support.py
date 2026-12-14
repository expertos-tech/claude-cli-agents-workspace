"""Tests of the fixtures of the index tests, fixtures/support.py: git stopped at the folder holding the throwaway
folders, so a git command of a test in a folder that is no repository never reaches the repository holding TMPDIR.
Invented data only (billing-api)."""

import json
import os
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures'))
import support

# Run in a child process with TMPDIR inside a repository: imports support, then runs git commands a test could run in a
# plain folder of its temporary folder; prints the ceiling it set and [exit code, stderr] of each command.
CHILD = """
import json, os, subprocess, sys, tempfile
sys.path.insert(0, sys.argv[1])
import support
plain = tempfile.mkdtemp(prefix='plain-')
with open(os.path.join(plain, 'requests.md'), 'w', encoding='utf-8') as handle:
    handle.write('# the requests of billing-api\\n')
said = []
for args in json.loads(sys.argv[2]):
    done = subprocess.run(['git', '-C', plain, *args], capture_output=True, text=True, check=False)
    said.append([done.returncode, done.stderr.strip()])
print(json.dumps({'ceiling': support.CEILING, 'said': said}))
"""
STRAY = (('add', '-A'), ('commit', '-q', '-m', 'chore: the requests'), ('config', 'user.name', 'Test'),
         ('update-ref', 'refs/heads/stray', 'HEAD'))  # fmt: skip


class CeilingTest(support.Case):
    """support.py stops git at the folder holding the throwaway folders."""

    def snapshot(self, repo):
        """The log of every ref, the refs, the status and the configuration file of a repository."""
        with open(os.path.join(repo, '.git', 'config'), encoding='utf-8') as handle:
            config = handle.read()
        return (
            support.git(repo, 'log', '--all', '--format=%H %an %s'),
            support.git(repo, 'for-each-ref', '--format=%(refname) %(objectname)'),
            support.git(repo, 'status', '--porcelain', '--untracked-files=all'),
            config,
        )

    def test_a_plain_folder_of_the_tests_is_no_repository(self):
        """With TMPDIR inside a repository (self.repo, its tmp/ ignored), every git command in a plain folder of the
        tests fails as outside a repository; the repository keeps its log, refs, status and configuration."""
        self.write('.gitignore', '/tmp/\n')
        self.commit('chore: ignore tmp')
        tmp = os.path.join(self.repo, 'tmp', 'run')
        os.makedirs(tmp)
        env = {k: v for k, v in os.environ.items() if k != 'GIT_CEILING_DIRECTORIES'}
        # Without the ceiling, git in that folder finds the repository: the case is a real one.
        found = subprocess.run(['git', '-C', tmp, 'rev-parse', '--show-toplevel'], capture_output=True, text=True,
                               env=env, check=False)  # fmt: skip
        self.assertEqual(found.stdout.strip(), self.repo)
        before = self.snapshot(self.repo)
        argv = [sys.executable, '-I', '-B', '-c', CHILD, support.FIXTURES, json.dumps(STRAY)]
        done = subprocess.run(argv, capture_output=True, text=True, env=dict(env, TMPDIR=tmp), check=False)
        self.assertEqual(done.returncode, 0, done.stderr)
        report = json.loads(done.stdout)
        self.assertEqual(report['ceiling'], os.path.realpath(tmp))
        self.assertEqual(len(report['said']), len(STRAY))
        for args, (code, err) in zip(STRAY, report['said']):
            self.assertNotEqual(code, 0, args)
            self.assertRegex(err, 'not a git repository|not in a git directory', args)
        self.assertEqual(self.snapshot(self.repo), before)


if __name__ == '__main__':
    unittest.main()
