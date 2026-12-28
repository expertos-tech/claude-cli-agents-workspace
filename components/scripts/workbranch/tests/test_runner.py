"""Tests of the runner, test-workbranch.sh, run on a copy of the component inside a throwaway repository, its --tmp a
folder of that repository's work tree, as when the folder given lies in a git work tree: a stray git command of a test
in a plain folder of the run fails, and a runner stopped by a signal ends its tests before it removes its folder. Either
way the repository holding the run keeps its log, refs, status and configuration. Invented data only (billing-api).

The runner runs the probe below (--only test_probe_), which RunnerTest drives through WORKBRANCH_PROBE (the folder of
its reports) and WORKBRANCH_PROBE_MODE; with no WORKBRANCH_PROBE the probe skips."""

import glob
import json
import os
import shutil
import signal
import subprocess
import tempfile
import time
import unittest

import helpers

PROBE = os.environ.get('WORKBRANCH_PROBE')
MODE = os.environ.get('WORKBRANCH_PROBE_MODE')
# The variables of the outer run the runner under test must not inherit: its own place and programs, and above all
# the ceiling of the outer run, which would hide a runner that sets none.
OUTER = ('GIT_CEILING_DIRECTORIES', 'TMPDIR', 'WORKBRANCH_LIB', 'WORKBRANCH_PROGRAMS', 'WORKBRANCH_GIT_FLOW')


class ProbeTest(unittest.TestCase):
    """The test the runner under test runs; it skips in any other run."""

    def test_probe_of_the_runner(self):
        """plain: the stray git commands in a plain folder of the run's folder (above TMPDIR, where only the runner's
        ceiling stops git) all fail. stopped: says it runs, waits until the run's TMPDIR is removed, then creates a
        folder there and runs the stray git commands in it, as a test the runner left running would."""
        if not PROBE:
            self.skipTest('run by RunnerTest only')
        tmp = tempfile.gettempdir()
        if MODE == 'plain':
            said = helpers.stray_git(os.path.join(os.path.dirname(tmp), 'plain'))
            with open(os.path.join(PROBE, 'plain.json'), 'w', encoding='utf-8') as handle:
                json.dump(said, handle)
            self.assertTrue(all(code != 0 for code, _ in said), said)
            return
        with open(os.path.join(PROBE, 'ready.part'), 'w', encoding='utf-8') as handle:
            handle.write(str(os.getpid()))
        os.replace(os.path.join(PROBE, 'ready.part'), os.path.join(PROBE, 'ready'))
        deadline = time.monotonic() + 60
        while os.path.isdir(tmp) and time.monotonic() < deadline:
            time.sleep(0.1)
        said = helpers.stray_git(os.path.join(tmp, 'workbranch-late', 'data'))
        with open(os.path.join(PROBE, 'after.json'), 'w', encoding='utf-8') as handle:
            json.dump(said, handle)


class RunnerTest(helpers.RepoCase):
    """The runner on a copy of the component committed in a throwaway repository (components/workbranch), its --tmp the
    repository's tmp/, ignored."""

    def setUp(self):
        """The enclosing repository with the component, the folder of the probe's reports, and the snapshot."""
        super().setUp()
        self.repo = helpers.enclosing(self.base)
        source = os.path.join(helpers.COMPONENTS, 'workbranch')
        copy = os.path.join(self.repo, 'components', 'workbranch')
        shutil.copytree(source, copy, ignore=shutil.ignore_patterns('__pycache__'))
        helpers.git(self.repo, 'add', 'components')
        helpers.git(self.repo, 'commit', '-q', '-m', 'chore: the component')
        self.reports = os.path.join(self.base, 'reports')
        os.makedirs(self.reports)
        self.before = helpers.snapshot(self.repo)

    def runner(self, mode):
        """Starts the copy's runner on the probe in the mode given; returns (process, the path of its output)."""
        env = {k: v for k, v in os.environ.items() if k not in OUTER}
        env.update(WORKBRANCH_PROBE=self.reports, WORKBRANCH_PROBE_MODE=mode)
        out = os.path.join(self.base, 'runner.out')
        script = os.path.join(self.repo, 'components', 'workbranch', 'tests', 'test-workbranch.sh')
        given = os.path.join(self.repo, 'tmp')
        os.makedirs(given, exist_ok=True)
        with open(out, 'w', encoding='utf-8') as handle:
            process = subprocess.Popen(['bash', script, '--tmp', given, '--only', 'test_probe_'], env=env,
                                       stdin=subprocess.DEVNULL, stdout=handle, stderr=subprocess.STDOUT)  # fmt: skip
        self.addCleanup(lambda: process.poll() is None and process.kill())
        return process, out

    def said(self, out):
        """The output of the runner."""
        with open(out, encoding='utf-8') as handle:
            return handle.read()

    def assert_untouched(self):
        """The enclosing repository as before, and no folder of a run left in its tmp/."""
        self.assertEqual(helpers.snapshot(self.repo), self.before)
        self.assertEqual(glob.glob(os.path.join(self.repo, 'tmp', 'test-workbranch.*')), [])

    def test_a_stray_git_of_a_run_reaches_no_repository(self):
        """A git command in a plain folder of the run fails; the run passes, the enclosing repository untouched."""
        process, out = self.runner('plain')
        self.assertEqual(process.wait(timeout=300), 0, self.said(out))
        with open(os.path.join(self.reports, 'plain.json'), encoding='utf-8') as handle:
            said = json.load(handle)
        self.assertEqual(len(said), len(helpers.STRAY))
        for args, (code, err) in zip(helpers.STRAY, said):
            self.assertNotEqual(code, 0, args)
            self.assertRegex(err, 'not a git repository|not in a git directory', args)
        self.assert_untouched()

    def test_a_stopped_runner_ends_its_tests_first(self):
        """TERM to the runner alone, while a test runs: the test ends before the folder is removed, so it never
        writes after; the runner exits 143 and the enclosing repository is untouched."""
        process, out = self.runner('stopped')
        ready = os.path.join(self.reports, 'ready')
        deadline = time.monotonic() + 120
        while not os.path.exists(ready) and process.poll() is None and time.monotonic() < deadline:
            time.sleep(0.05)
        self.assertTrue(os.path.exists(ready), self.said(out))
        with open(ready, encoding='utf-8') as handle:
            pid = int(handle.read())
        self.addCleanup(stop, pid)
        process.send_signal(signal.SIGTERM)
        self.assertEqual(process.wait(timeout=60), 143, self.said(out))
        self.assertFalse(alive(pid), 'the test still runs after its runner')
        self.assertFalse(os.path.exists(os.path.join(self.reports, 'after.json')), 'the test wrote after its runner')
        self.assert_untouched()


def alive(pid):
    """Whether a process of that pid still runs."""
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


def stop(pid):
    """Kills the process if it still runs (a probe a failed test left)."""
    if alive(pid):
        os.kill(pid, signal.SIGKILL)
