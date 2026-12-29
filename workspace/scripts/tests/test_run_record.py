"""Unit tests of scripts/run-record.py, in-process so the coverage gate measures them, on a throwaway root and a
throwaway clone.

The script only asks git a few read-only questions, so most tests answer them with a stand-in for git, first on PATH
(FAKE_GIT: it answers from the files of <folder>/.fake/), and run where there is no git; RealGit asks the same of a
real repository and is skipped without git. What only a process of its own shows (stdout and stderr in one pipe, the
standard input, several writers at once, a signal sent to the script) runs the script as python3 -I -B. The names are
invented (billing-api).
"""

import contextlib
import hashlib
import importlib.util
import io
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent.parent
SCRIPT = SCRIPTS / 'run-record.py'
SPEC = importlib.util.spec_from_file_location('run_record', SCRIPT)
rr = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(rr)

BRANCH = 'feat/sample'
BASE = 'trunk'
BASE_SHA = 'a' * 40
HEAD_SHA = 'b' * 40
NEXT_SHA = 'c' * 40
STAMP = r'^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[+-]\d\d:\d\d$'
# The questions run-record.py asks git, answered from <folder>/.fake/: head (the commit of HEAD), branch (none:
# detached), base.<ref with _ for /> (the merge base of HEAD and that ref), changes (the lines of status --porcelain,
# also given NUL-separated to status --porcelain -z --untracked-files=all), diff (the files of diff --name-only -z,
# one a line), ignored (present: git ignores every path asked). A folder with no .fake/ is no git work tree (128).
FAKE_GIT = """#!/bin/sh
[ "$1" = "-C" ] || exit 2
state="$2/.fake"
shift 2
[ -d "$state" ] || exit 128
case "$*" in
  'rev-parse --verify --quiet HEAD') cat "$state/head" 2>/dev/null || exit 1 ;;
  'symbolic-ref --quiet --short HEAD') cat "$state/branch" 2>/dev/null || exit 1 ;;
  'merge-base HEAD '*) cat "$state/base.$(echo "$3" | tr / _)" 2>/dev/null || exit 1 ;;
  'status --porcelain') cat "$state/changes" 2>/dev/null; exit 0 ;;
  'status --porcelain -z --untracked-files=all') tr '\\n' '\\000' <"$state/changes" 2>/dev/null; exit 0 ;;
  'diff --name-only -z '*) tr '\\n' '\\000' <"$state/diff" 2>/dev/null; exit 0 ;;
  'check-ignore --quiet -- '*) [ ! -f "$state/ignored" ] || exit 0; exit 1 ;;
  'rev-parse --git-path info/exclude') echo .git/info/exclude ;;
  *) echo "fake git: not answered: $*" >&2; exit 2 ;;
esac
"""
GIT_ENV = {
    'GIT_CONFIG_GLOBAL': os.devnull,
    'GIT_CONFIG_NOSYSTEM': '1',
    'GIT_AUTHOR_NAME': 't',
    'GIT_AUTHOR_EMAIL': 't@example.com',
    'GIT_COMMITTER_NAME': 't',
    'GIT_COMMITTER_EMAIL': 't@example.com',
}


def digest(branch, start):
    """The id of a branch that started from a commit."""
    return hashlib.sha256(f'{branch}\n{start}'.encode()).hexdigest()[:12]


def real_git(*args):
    """Runs the real git; returns its stdout, stripped."""
    return subprocess.run(['git', *args], check=True, capture_output=True, text=True).stdout.strip()


class Common(unittest.TestCase):
    """A throwaway root (a plain folder) and the path of a clone, with no session id."""

    def setUp(self):
        """Creates the root; the clone is made by the classes below."""
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = os.path.realpath(self.tmp.name)
        self.root = os.path.join(self.base, 'root')
        self.clone = os.path.join(self.base, 'billing-api')
        os.mkdir(self.root)
        self.patch_env({})
        os.environ.pop('CLAUDE_CODE_SESSION_ID', None)
        os.environ.pop('CAW_AGENT_ID', None)

    def patch_env(self, values):
        """Sets environment variables until the test ends."""
        patcher = mock.patch.dict(os.environ, values)
        patcher.start()
        self.addCleanup(patcher.stop)

    def run_main(self, *argv):
        """Runs main in-process; returns (exit code, stdout, stderr)."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = rr.main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def call(self, command, *extra):
        """One command of the script on the root and the clone; returns (exit code, stdout, stderr)."""
        return self.run_main(command, '--root', self.root, '--clone', self.clone, *extra)

    def step(self, *command, options=()):
        """run of a command; returns (exit code, stdout, stderr)."""
        return self.call('run', *options, '--', *command)

    def argv(self, command, *extra):
        """The command line of the script as a process of its own (python3 -I -B)."""
        return [sys.executable, '-I', '-B', str(SCRIPT), command, '--root', self.root, '--clone', self.clone, *extra]

    def identity(self):
        """The text of the identity file of the clone."""
        return Path(self.clone, rr.IDENTITY_FILE).read_text(encoding='utf-8')

    def ident(self):
        """The id the clone has, from line 1 of its identity file."""
        return self.identity().splitlines()[0]

    def logs(self):
        """The folder of the record of the clone."""
        return Path(self.root, '.work', 'logs', self.ident())

    def record(self):
        """The record of the clone, parsed."""
        return json.loads((self.logs() / 'request-steps.json').read_text(encoding='utf-8'))

    def exclude(self, repo):
        """The lines of .git/info/exclude of a repository."""
        return Path(repo, '.git', 'info', 'exclude').read_text(encoding='utf-8').splitlines()


class Base(Common):
    """The clone answered by the stand-in for git: on feat/sample at HEAD_SHA, started from BASE_SHA of trunk."""

    def setUp(self):
        """Puts the stand-in first on PATH and gives the clone its state."""
        super().setUp()
        folder = os.path.join(self.base, 'bin')
        os.mkdir(folder)
        fake = Path(folder, 'git')
        fake.write_text(FAKE_GIT, encoding='utf-8')
        fake.chmod(0o755)
        self.patch_env({'PATH': folder + os.pathsep + os.environ.get('PATH', '')})
        os.makedirs(os.path.join(self.clone, '.fake'))
        self.state('head', HEAD_SHA)
        self.state('branch', BRANCH)
        self.state(f'base.refs_heads_{BASE}', BASE_SHA)

    def state(self, name, text=None, folder=None):
        """Sets one answer of the stand-in for a folder (the clone), or takes it away."""
        path = Path(folder or self.clone, '.fake', name)
        if text is None:
            path.unlink()
        else:
            path.write_text(text + '\n', encoding='utf-8')


class Helpers(unittest.TestCase):
    """The pure helpers."""

    def test_safe_name(self):
        """Only letters, digits, dots, dashes and underscores stay; never empty, never a dot at an end."""
        self.assertEqual(rr.safe_name('check'), 'check')
        self.assertEqual(rr.safe_name('unit tests/fast'), 'unit-tests-fast')
        self.assertEqual(rr.safe_name('../..'), 'step')
        self.assertEqual(rr.safe_name('.hidden.'), 'hidden')
        self.assertEqual(rr.safe_name('', 'command'), 'command')
        self.assertEqual(len(rr.safe_name('a' * 200)), rr.NAME_MAX)

    def test_derived_names(self):
        """The script is the first word; the step the file an interpreter runs, the git subcommand, else the word."""
        for command, script, step in (
            (['bash', 'tests/check.sh', '--base', 'origin/developer'], 'bash', 'check'),
            (['python3', '-I', '-B', 'scripts/tests/test_attempts.py'], 'python3', 'test_attempts'),
            (['python3', '-m', 'unittest', 'tests/test_x.py'], 'python3', 'unittest'),
            (['python3', 'tool.py', '-m', 'fast'], 'python3', 'tool'),
            (['python3', '-m'], 'python3', 'python3'),
            (['sh', '-c', 'echo a; exit 3'], 'sh', 'sh'),
            (['bash'], 'bash', 'bash'),
            (['git', '-C', 'x', 'status', '--short'], 'git', 'x'),
            (['git', 'status', '--short'], 'git', 'status'),
            (['git'], 'git', 'git'),
            (['/usr/bin/shellcheck', 'a.sh'], 'shellcheck', 'shellcheck'),
            (['./tools/lint.sh', 'a'], 'lint.sh', 'lint'),
        ):
            self.assertEqual((rr.derive_script(command), rr.derive_step(command)), (script, step), command)

    def test_exit_code_of(self):
        """A signal is 128+N, as a shell gives it."""
        self.assertEqual(rr.exit_code_of(0), 0)
        self.assertEqual(rr.exit_code_of(3), 3)
        self.assertEqual(rr.exit_code_of(-signal.SIGTERM), 128 + signal.SIGTERM)

    def test_parse_identity(self):
        """Line 1 is the id; the other lines are read by key; no id fails."""
        text = '0123456789ab\nbranch: feat/x\nbase: developer\nstart: abc\ncreated: now\nother: kept out\n'
        ident = rr.parse_identity(text, 'p')
        self.assertEqual(ident, {'id': '0123456789ab', 'branch': 'feat/x', 'base': 'developer', 'start': 'abc',
                                 'created': 'now'})  # fmt: skip
        self.assertEqual(rr.parse_identity('0123456789ab\n', 'p')['branch'], '')
        for bad in ('', 'feat/x\n', '0123456789AB\n', '0123456789abc\n'):
            with self.assertRaises(rr.Failed, msg=bad):
                rr.parse_identity(bad, 'p')

    def test_same_file(self):
        """One open file is the same; two files, or a stream with no descriptor, are not."""
        with tempfile.TemporaryFile() as one, tempfile.TemporaryFile() as two:
            with os.fdopen(os.dup(one.fileno()), 'wb') as again:
                self.assertTrue(rr.same_file(one, again))
            self.assertFalse(rr.same_file(one, two))
            self.assertFalse(rr.same_file(one, io.StringIO()))

    def test_start_failure(self):
        """Not found is 127, anything else 126, each with one line naming the command."""
        message, code = rr.start_failure(['nope'], FileNotFoundError(2, 'No such file or directory'))
        self.assertEqual((message, code), (b'run-record.py: nope: not found\n', 127))
        message, code = rr.start_failure(['x.sh'], PermissionError(13, 'Permission denied'))
        self.assertEqual((message, code), (b'run-record.py: x.sh: Permission denied\n', 126))

    def test_emit(self):
        """A text stream gets the text, a closed one is given up."""
        text = io.StringIO()
        self.assertTrue(rr.emit(text, b'a\n'))
        self.assertEqual(text.getvalue(), 'a\n')
        text.close()
        self.assertFalse(rr.emit(text, b'a\n'))

    def test_table(self):
        """One row per step; a running step has no exit code and no duration; a * marks uncommitted changes."""
        record = {'id': 'i', 'branch': 'feat/x', 'base': '', 'steps': [
            {'n': 1, 'script': 'bash', 'step': 'check', 'result': 'pass', 'exit_code': 0, 'duration': 1.26,
             'commit': 'abcdef0123', 'dirty': True, 'start': 's1'},
            {'n': 12, 'script': 'python3', 'step': 'unit', 'result': 'running', 'exit_code': None, 'duration': None,
             'commit': None, 'dirty': None, 'start': 's2'},
        ]}  # fmt: skip
        lines = rr.table(record).splitlines()
        self.assertEqual(lines[0], 'id: i  branch: feat/x  base: -')
        self.assertEqual(lines[1].split(), list(rr.COLUMNS))
        self.assertEqual(lines[2].split(), ['1', 'bash', 'check', 'pass', '0', '1.3', 'abcdef0*', 's1'])
        self.assertEqual(lines[3].split(), ['12', 'python3', 'unit', 'running', '-', '-', '-', 's2'])

    def test_close_streams(self):
        """A stdout whose reader is gone is pointed at the null device, with no error."""
        reader, writer = os.pipe()
        os.close(reader)
        with os.fdopen(writer, 'w') as stream:
            stream.write('lost')
            with mock.patch.object(sys, 'stdout', stream), mock.patch.object(sys, 'stderr', io.StringIO()):
                rr.close_streams()
            stream.flush()

    def test_signals_before_and_after_the_command_starts(self):
        """A signal that came before the command started reaches it once it has; a later one goes straight."""
        sent = []
        process = mock.Mock()
        process.send_signal.side_effect = sent.append
        forwarding = rr.Forwarding()
        forwarding.forward(signal.SIGTERM, None)
        self.assertEqual(sent, [])
        forwarding.attach(process)
        forwarding.forward(signal.SIGHUP, None)
        self.assertEqual(sent, [signal.SIGTERM, signal.SIGHUP])
        process.send_signal.side_effect = ProcessLookupError()
        forwarding.forward(signal.SIGTERM, None)


class Init(Base):
    """init: the identity, kept out of git, and the folder of the logs."""

    def test_writes_the_identity_and_the_folder(self):
        """Line 1 is the id of the branch and the commit it started from; the rest names them."""
        code, out, err = self.call('init', '--base', BASE)
        self.assertEqual(code, 0, err)
        lines = self.identity().splitlines()
        expected = digest(BRANCH, BASE_SHA)
        self.assertEqual(lines[0], expected)
        self.assertEqual(out, f'id: {expected}\n')
        self.assertEqual(lines[1:4], [f'branch: {BRANCH}', f'base: {BASE}', f'start: {BASE_SHA}'])
        self.assertRegex(lines[4], '^created: ' + STAMP[1:])
        self.assertEqual(len(lines), 5)
        self.assertTrue(Path(self.root, '.work', 'logs', expected).is_dir())

    def test_the_identity_is_kept_out_of_git_with_no_gitignore(self):
        """The line is in the clone's .git/info/exclude; no .gitignore is written, in the clone or at the root."""
        self.call('init')
        self.assertEqual(self.exclude(self.clone), ['/.work-branch-hash'])
        self.assertEqual(sorted(os.listdir(self.clone)), ['.fake', '.git', '.work-branch-hash'])
        self.assertEqual(os.listdir(self.root), ['.work'])

    def test_an_exclude_file_with_lines_keeps_them(self):
        """The line is added after what the file holds, a last line with no line break included."""
        os.makedirs(os.path.join(self.clone, '.git', 'info'))
        Path(self.clone, '.git', 'info', 'exclude').write_text('# local\n*.swp', encoding='utf-8')
        self.call('init')
        self.assertEqual(self.exclude(self.clone), ['# local', '*.swp', '/.work-branch-hash'])

    def test_a_second_init_keeps_the_id(self):
        """Idempotent: the same file after a new commit, another base and a second run; one exclude line."""
        self.call('init', '--base', BASE)
        before = self.identity()
        self.state('head', NEXT_SHA)
        code, out, _ = self.call('init')
        self.assertEqual((code, out), (0, f'id: {before.splitlines()[0]}\n'))
        self.assertEqual(self.identity(), before)
        self.assertEqual(self.exclude(self.clone), ['/.work-branch-hash'])
        self.assertEqual(sorted(os.listdir(self.clone)), ['.fake', '.git', '.work-branch-hash'])

    def test_the_id_depends_on_the_branch_and_the_start(self):
        """No base, or a base the clone does not have: the start is HEAD. Another branch: another id."""
        self.call('init')
        self.assertEqual(self.ident(), digest(BRANCH, HEAD_SHA))
        os.unlink(os.path.join(self.clone, '.work-branch-hash'))
        self.state('branch', 'fix/other')
        self.call('init', '--base', 'no-such-branch')
        self.assertEqual(self.ident(), digest('fix/other', HEAD_SHA))
        self.assertIn('base: no-such-branch\n', self.identity())

    def test_the_base_on_origin_comes_first(self):
        """The start is the merge base with origin/<base> when the clone has it, else with the local <base>."""
        self.state(f'base.refs_remotes_origin_{BASE}', NEXT_SHA)
        self.call('init', '--base', BASE)
        self.assertEqual(self.ident(), digest(BRANCH, NEXT_SHA))

    def test_a_detached_head(self):
        """With no branch checked out the branch is HEAD."""
        self.state('branch')
        self.call('init')
        self.assertIn('branch: HEAD\n', self.identity())
        self.assertEqual(self.ident(), digest('HEAD', HEAD_SHA))

    def test_a_root_under_git_gets_work_excluded(self):
        """/.work/ goes to the exclude file of a root that is a git work tree, once; its .gitignore is not written."""
        os.mkdir(os.path.join(self.root, '.fake'))
        self.call('init')
        self.call('init')
        self.assertEqual(self.exclude(self.root), ['/.work/'])
        self.assertEqual(sorted(os.listdir(self.root)), ['.fake', '.git', '.work'])

    def test_nothing_is_added_when_git_ignores_it_already(self):
        """A project, or a root, that ignores the path itself gets no exclude line."""
        os.mkdir(os.path.join(self.root, '.fake'))
        self.state('ignored', '')
        self.state('ignored', '', folder=self.root)
        self.assertEqual(self.call('init')[0], 0)
        self.assertFalse(Path(self.clone, '.git').exists())
        self.assertFalse(Path(self.root, '.git').exists())

    def test_refusals_and_failures(self):
        """A missing folder or a bad base is a usage error; a clone that is no git tree, or a file that is no
        identity, fails; nothing is written."""
        code, _, err = self.run_main('init', '--root', self.root, '--clone', os.path.join(self.root, 'nope'))
        self.assertEqual(code, 2)
        self.assertIn('--clone needs an existing folder', err)
        code, _, err = self.run_main('init', '--root', os.path.join(self.root, 'nope'), '--clone', self.clone)
        self.assertEqual(code, 2)
        self.assertIn('--root needs an existing folder', err)
        code, _, err = self.call('init', '--base', 'bad base')
        self.assertEqual(code, 2)
        self.assertIn('--base must be a branch name', err)
        code, _, err = self.run_main('init', '--root', self.root, '--clone', self.root)
        self.assertEqual(code, 1)
        self.assertIn('not a git work tree', err)
        self.assertEqual(os.listdir(self.root), [])
        Path(self.clone, '.work-branch-hash').write_text('not an id\n', encoding='utf-8')
        code, _, err = self.call('init')
        self.assertEqual(code, 1)
        self.assertIn('not an identity', err)
        os.unlink(os.path.join(self.clone, '.work-branch-hash'))
        os.symlink(os.path.join(self.root, 'elsewhere'), os.path.join(self.clone, '.work-branch-hash'))
        code, _, err = self.call('init')
        self.assertEqual(code, 1)
        self.assertFalse(Path(self.root, 'elsewhere').exists())
        self.assertEqual(os.listdir(self.root), [])

    def test_no_git_on_the_machine(self):
        """With no git to ask, init fails and writes nothing."""
        empty = os.path.join(self.base, 'empty')
        os.mkdir(empty)
        with mock.patch.dict(os.environ, {'PATH': empty}):
            code, _, err = self.call('init')
        self.assertEqual(code, 1)
        self.assertIn('not a git work tree', err)
        self.assertEqual(sorted(os.listdir(self.clone)), ['.fake'])

    def test_folders_that_cannot_be_written(self):
        """A root that is a file's place, or an exclude file that is a folder: init fails with the path."""
        Path(self.root, '.work').write_text('in the way\n', encoding='utf-8')
        code, _, err = self.call('init')
        self.assertEqual(code, 1)
        self.assertIn('cannot create', err)
        os.unlink(os.path.join(self.root, '.work'))
        os.unlink(os.path.join(self.clone, '.git', 'info', 'exclude'))
        os.mkdir(os.path.join(self.clone, '.git', 'info', 'exclude'))
        code, _, err = self.call('init')
        self.assertEqual(code, 1)
        self.assertIn('cannot write', err)

    def test_another_process_wrote_first(self):
        """An identity written meanwhile wins: the file is never replaced."""
        mine = rr.new_identity(self.clone, '')
        theirs = {**mine, 'id': '0123456789ab'}
        self.assertEqual(rr.write_identity(self.clone, theirs), theirs)
        self.assertEqual(rr.write_identity(self.clone, mine)['id'], '0123456789ab')
        self.assertEqual(self.ident(), '0123456789ab')
        self.assertEqual(sorted(os.listdir(self.clone)), ['.fake', '.work-branch-hash'])


class Run(Base):
    """run: the command in the clone, its log and its step in the record."""

    def test_a_pass_is_recorded(self):
        """Exit 0: the output on stdout and in the log, every field of the step."""
        self.call('init', '--base', BASE)
        code, out, err = self.step('sh', '-c', 'echo built', options=('--script', 'bash', '--step', 'unit'))
        self.assertEqual((code, out, err), (0, 'built\n', ''))
        record = self.record()
        self.assertEqual({k: record[k] for k in ('id', 'branch', 'base', 'start')},
                         {'id': self.ident(), 'branch': BRANCH, 'base': BASE, 'start': BASE_SHA})  # fmt: skip
        self.assertRegex(record['created'], STAMP)
        (entry,) = record['steps']
        self.assertEqual(entry['log'], f'.work/logs/{self.ident()}/bash/001-unit.log')
        self.assertEqual(Path(self.root, entry['log']).read_text(encoding='utf-8'), 'built\n')
        self.assertRegex(entry.pop('start'), STAMP)
        self.assertRegex(entry.pop('end'), STAMP)
        self.assertIsInstance(entry.pop('duration'), float)
        entry.pop('log')
        self.assertEqual(entry, {
            'n': 1, 'script': 'bash', 'step': 'unit', 'command': ['sh', '-c', 'echo built'], 'cwd': self.clone,
            'exit_code': 0, 'result': 'pass', 'commit': HEAD_SHA, 'dirty': False, 'end_commit': HEAD_SHA,
            'end_dirty': False,
        })  # fmt: skip

    def test_a_failure_keeps_its_exit_code(self):
        """The command's exit code is the script's; stderr goes to stderr; the log has both."""
        code, out, err = self.step('sh', '-c', 'echo to-out; echo to-err >&2; exit 3')
        self.assertEqual((code, out, err), (3, 'to-out\n', 'to-err\n'))
        (entry,) = self.record()['steps']
        self.assertEqual((entry['exit_code'], entry['result'], entry['script'], entry['step']), (3, 'fail', 'sh', 'sh'))
        self.assertEqual(sorted(Path(self.root, entry['log']).read_text(encoding='utf-8').split()),
                         ['to-err', 'to-out'])  # fmt: skip

    def test_the_steps_are_numbered_and_named(self):
        """n counts every step of the record; the names are made safe for a folder and a file."""
        self.step('true')
        self.step('true', options=('--script', '../suite', '--step', 'unit tests/fast'))
        self.step('sh', '-c', 'exit 1')
        steps = self.record()['steps']
        self.assertEqual([s['n'] for s in steps], [1, 2, 3])
        logs = self.logs()
        self.assertEqual([s['log'] for s in steps], [
            os.path.relpath(logs / 'true' / '001-true.log', self.root),
            os.path.relpath(logs / 'suite' / '002-unit-tests-fast.log', self.root),
            os.path.relpath(logs / 'sh' / '003-sh.log', self.root),
        ])  # fmt: skip
        for entry in steps:
            self.assertTrue(Path(self.root, entry['log']).is_file())

    def test_the_commit_and_the_uncommitted_changes(self):
        """The commit and the state of the tree as the command started and as it ended; None for what git cannot
        tell. A command that commits or leaves a file moves only the end ones."""
        self.step('true')
        self.state('head', NEXT_SHA)
        self.state('changes', '?? new.txt')
        self.step('true')
        self.state('head')
        self.step('true')
        self.state('head', HEAD_SHA)
        self.state('changes', '')
        self.step('sh', '-c', f'echo {NEXT_SHA} >.fake/head; echo "?? new.txt" >.fake/changes')
        steps = self.record()['steps']
        self.assertEqual([(s['commit'], s['dirty'], s['end_commit'], s['end_dirty']) for s in steps], [
            (HEAD_SHA, False, HEAD_SHA, False), (NEXT_SHA, True, NEXT_SHA, True), (None, True, None, True),
            (HEAD_SHA, False, NEXT_SHA, True),
        ])  # fmt: skip

    def test_the_session_is_recorded_only_when_set(self):
        """CLAUDE_CODE_SESSION_ID goes into the step, never into a folder name."""
        self.step('true')
        with mock.patch.dict(os.environ, {'CLAUDE_CODE_SESSION_ID': 'session-acme-1'}):
            self.step('true')
        first, second = self.record()['steps']
        self.assertNotIn('session', first)
        self.assertEqual(second['session'], 'session-acme-1')
        names = [name for _, folders, files in os.walk(self.root) for name in (*folders, *files)]
        self.assertFalse([name for name in names if 'session-acme-1' in name])

    def test_the_clone_is_the_working_folder(self):
        """The command runs in the clone, wherever the script was called from; a clone with no identity gets one."""
        self.assertFalse(Path(self.clone, '.work-branch-hash').exists())
        code, out, _ = self.step('sh', '-c', 'pwd; echo "$PWD"')
        self.assertEqual((code, out), (0, f'{self.clone}\n{self.clone}\n'))
        self.assertEqual(self.record()['id'], self.ident())
        self.assertEqual(self.ident(), digest(BRANCH, HEAD_SHA))
        self.assertEqual(self.exclude(self.clone), ['/.work-branch-hash'])

    def test_a_command_that_cannot_start(self):
        """Not found: 127, one line on stderr and in the log, recorded as a failure; not runnable: 126."""
        code, out, err = self.step('no-such-command-acme')
        self.assertEqual((code, out, err), (127, '', 'run-record.py: no-such-command-acme: not found\n'))
        (entry,) = self.record()['steps']
        self.assertEqual((entry['exit_code'], entry['result']), (127, 'fail'))
        self.assertIn('not found', Path(self.root, entry['log']).read_text(encoding='utf-8'))
        script = Path(self.clone, 'plain.sh')
        script.write_text('echo never\n', encoding='utf-8')
        code, _, err = self.step(str(script))
        self.assertEqual(code, 126)
        self.assertIn('plain.sh', err)

    def test_a_command_killed_by_a_signal(self):
        """128+N, recorded as a failure."""
        code, _, _ = self.step('sh', '-c', 'kill -TERM $$')
        self.assertEqual(code, 128 + signal.SIGTERM)
        (entry,) = self.record()['steps']
        self.assertEqual((entry['exit_code'], entry['result']), (128 + signal.SIGTERM, 'fail'))

    def test_a_broken_record_never_stops_the_command(self):
        """The command runs and keeps its exit code; the record is left as it was, with one line on stderr."""
        self.call('init')
        broken = self.logs() / 'request-steps.json'
        for text in ('{', '[]', '{"steps": [{"n": "1"}]}'):
            broken.write_text(text, encoding='utf-8')
            marker = Path(self.clone, 'ran')
            code, _, err = self.step('sh', '-c', 'touch ran; exit 4')
            self.assertEqual(code, 4, text)
            self.assertIn('run-record.py: the step is not recorded:', err)
            self.assertTrue(marker.exists())
            marker.unlink()
            self.assertEqual(broken.read_text(encoding='utf-8'), text)
        self.assertEqual(sorted(os.listdir(self.logs())), ['.request-steps.lock', 'request-steps.json'])

    def test_no_identity_never_stops_the_command(self):
        """A file that is no identity: the command still runs, unrecorded; one that cannot start says so."""
        Path(self.clone, '.work-branch-hash').write_text('garbage\n', encoding='utf-8')
        code, _, err = self.step('sh', '-c', 'exit 5')
        self.assertEqual(code, 5)
        self.assertIn('the step is not recorded', err)
        self.assertFalse(Path(self.root, '.work').exists())
        code, _, err = self.step('no-such-command-acme')
        self.assertEqual(code, 127)
        self.assertIn('run-record.py: no-such-command-acme: not found', err)

    def test_a_log_that_cannot_be_written(self):
        """The command runs with no log and its step is still recorded."""
        self.call('init')
        (self.logs() / 'sh' / '001-sh.log').mkdir(parents=True)
        code, _, err = self.step('sh', '-c', 'exit 6')
        self.assertEqual(code, 6)
        self.assertIn('run-record.py: the step has no log:', err)
        (entry,) = self.record()['steps']
        self.assertEqual((entry['exit_code'], entry['result']), (6, 'fail'))

    def test_an_end_that_cannot_be_written(self):
        """The exit code is the command's; the step stays running."""
        with mock.patch.object(rr, 'end_step', side_effect=rr.Failed('disk full')):
            code, _, err = self.step('sh', '-c', 'exit 2')
        self.assertEqual(code, 2)
        self.assertIn('the step is not recorded: disk full', err)
        (entry,) = self.record()['steps']
        self.assertEqual((entry['result'], entry['end'], entry['exit_code']), ('running', None, None))
        self.assertEqual((entry['commit'], entry['end_commit'], entry['end_dirty']), (HEAD_SHA, None, None))

    def test_a_record_folder_that_cannot_be_written(self):
        """A record whose new file cannot be made: the command runs, unrecorded."""
        self.call('init')
        (self.logs() / f'request-steps.json.{os.getpid()}.tmp').mkdir()
        code, _, err = self.step('sh', '-c', 'exit 8')
        self.assertEqual(code, 8)
        self.assertIn('the step is not recorded: cannot write', err)
        self.assertFalse((self.logs() / 'request-steps.json').exists())

    def test_usage(self):
        """No command, no --, a command where none is taken: 2, and nothing runs."""
        for argv in (
            ('run', '--root', self.root, '--clone', self.clone),
            ('run', '--root', self.root, '--clone', self.clone, '--'),
            ('run', '--root', self.root, '--'),
            ('run', '--root', self.root, '--clone', self.clone, 'true'),
            ('show', '--root', self.root, '--clone', self.clone, '--', 'true'),
            ('last', '--root', self.root, '--clone', self.clone),
            ('nope',),
        ):
            code, out, err = self.run_main(*argv)
            self.assertEqual((code, out), (2, ''), argv)
            self.assertTrue(err.startswith('error: '), argv)
        self.assertFalse(Path(self.root, '.work').exists())

    def test_one_pipe_keeps_the_order(self):
        """stdout and stderr in one pipe (2>&1): the lines in the exact order the command wrote them, in the log too."""
        text = 'echo a; echo b >&2; echo c; echo d >&2; exit 9'
        argv = self.argv('run', '--', 'sh', '-c', text)
        done = subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False)
        self.assertEqual((done.returncode, done.stdout), (9, b'a\nb\nc\nd\n'))
        (entry,) = self.record()['steps']
        self.assertEqual(Path(self.root, entry['log']).read_bytes(), b'a\nb\nc\nd\n')

    def test_two_pipes_and_the_standard_input(self):
        """stdout and stderr apart stay apart, and the command reads the standard input of the script."""
        argv = self.argv('run', '--', 'sh', '-c', 'cat; echo e >&2')
        done = subprocess.run(argv, input=b'typed\n', capture_output=True, check=False)
        self.assertEqual((done.returncode, done.stdout, done.stderr), (0, b'typed\n', b'e\n'))

    def test_a_reader_that_left(self):
        """The reader of stdout closes early: the command still ends and its exit code is recorded."""
        text = 'trap "" PIPE; i=0; while [ $i -lt 2000 ]; do echo line $i; i=$((i+1)); done; exit 0'
        argv = self.argv('run', '--', 'sh', '-c', text)
        with subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as process:
            process.stdout.readline()
            process.stdout.close()
            self.assertEqual(process.wait(timeout=60), 0)
        (entry,) = self.record()['steps']
        self.assertEqual(entry['result'], 'pass')
        self.assertEqual(len(Path(self.root, entry['log']).read_text(encoding='utf-8').splitlines()), 2000)

    def test_several_writers_at_once(self):
        """Processes that write at once each get their own number, and the record stays whole."""
        self.call('init')
        count = 8
        running = [
            subprocess.Popen(self.argv('run', '--step', f'job{i}', '--', 'sh', '-c', f'echo {i}; exit {i % 2}'),
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            for i in range(count)
        ]  # fmt: skip
        codes = [p.wait(timeout=60) for p in running]
        self.assertEqual(codes, [i % 2 for i in range(count)])
        steps = self.record()['steps']
        self.assertEqual(sorted(s['n'] for s in steps), list(range(1, count + 1)))
        self.assertEqual(sorted(s['step'] for s in steps), sorted(f'job{i}' for i in range(count)))
        for entry in steps:
            number = int(entry['step'][3:])
            self.assertEqual((entry['exit_code'], entry['result']), (number % 2, 'fail' if number % 2 else 'pass'))
            self.assertEqual(Path(self.root, entry['log']).read_text(encoding='utf-8'), f'{number}\n')
        self.assertEqual(sorted(p.name for p in self.logs().iterdir() if p.is_file()),
                         ['.request-steps.lock', 'request-steps.json'])  # fmt: skip

    def test_a_signal_goes_to_the_command(self):
        """TERM sent to the script reaches the command, and its end is recorded."""
        text = "trap 'kill $pid; exit 7' TERM; sleep 60 & pid=$!; echo ready; wait"
        argv = self.argv('run', '--', 'sh', '-c', text)
        with subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as process:
            self.assertEqual(process.stdout.readline(), b'ready\n')
            process.send_signal(signal.SIGTERM)
            self.assertEqual(process.wait(timeout=60), 7)
        (entry,) = self.record()['steps']
        self.assertEqual((entry['exit_code'], entry['result']), (7, 'fail'))


class ShowAndLast(Base):
    """show and last: the record read, never produced."""

    def test_nothing_recorded(self):
        """No identity, or an identity with no step: none, and last exits 1; nothing is created."""
        for _ in range(2):
            self.assertEqual(self.call('show'), (0, 'steps: none\n', ''))
            self.assertEqual(self.call('show', '--json'), (0, '{}\n', ''))
            code, out, err = self.call('last', '--step', 'unit')
            self.assertEqual((code, out, err), (1, '', 'no finished record of step unit\n'))
            rr.write_identity(self.clone, rr.new_identity(self.clone, ''))
        self.assertFalse(Path(self.root, '.work').exists())

    def test_show(self):
        """The table has one row per step; --json is the record."""
        self.step('true', options=('--step', 'unit'))
        self.state('changes', ' M a.txt')
        self.step('sh', '-c', 'exit 3', options=('--step', 'lint'))
        code, out, _ = self.call('show')
        lines = out.splitlines()
        self.assertEqual(code, 0)
        self.assertEqual(lines[0], f'id: {self.ident()}  branch: {BRANCH}  base: -')
        self.assertEqual(lines[2].split()[:5], ['1', 'true', 'unit', 'pass', '0'])
        self.assertEqual(lines[3].split()[:5], ['2', 'sh', 'lint', 'fail', '3'])
        self.assertEqual(lines[2].split()[6], HEAD_SHA[:7])
        self.assertEqual(lines[3].split()[6], HEAD_SHA[:7] + '*')
        code, out, _ = self.call('show', '--json')
        self.assertEqual((code, json.loads(out)), (0, self.record()))

    def test_last(self):
        """The last finished record of the step, as JSON; a running one is not a result; nothing runs again."""
        self.step('sh', '-c', 'exit 3', options=('--step', 'unit'))
        self.step('true', options=('--step', 'lint'))
        self.step('true', options=('--step', 'unit'))
        record = self.record()
        code, out, _ = self.call('last', '--step', 'unit')
        self.assertEqual((code, json.loads(out)), (0, record['steps'][2]))
        record['steps'].append({**record['steps'][2], 'n': 4, 'result': 'running', 'exit_code': None})
        (self.logs() / 'request-steps.json').write_text(json.dumps(record), encoding='utf-8')
        code, out, _ = self.call('last', '--step', 'unit')
        self.assertEqual(json.loads(out)['n'], 3)
        self.assertEqual(self.call('last', '--step', 'deploy')[0], 1)
        self.assertEqual(len(self.record()['steps']), 4)

    def test_a_broken_record(self):
        """show and last fail on a file that is no record, or that cannot be read."""
        self.call('init')
        path = self.logs() / 'request-steps.json'
        path.write_text('{"steps": 1}', encoding='utf-8')
        for argv in (('show',), ('show', '--json'), ('last', '--step', 'unit')):
            code, out, err = self.call(*argv)
            self.assertEqual((code, out), (1, ''), argv)
            self.assertIn('not a record', err)
        path.unlink()
        path.mkdir()
        code, _, err = self.call('show')
        self.assertEqual(code, 1)
        self.assertIn('cannot read', err)


class LevelsAndFooter(Base):
    """The test level, the failure signature and class, the subagents and the footer (product-urgent-fixes BR-19,
    AC-20)."""

    # A test that fails until it has run three times, its error naming a line and a path that change.
    FLAKY = (
        'n=$(cat count 2>/dev/null || echo 0); n=$((n+1)); echo $n > count; '
        'if [ $n -lt 3 ]; then echo "progress $n"; echo "FAIL: test_total at /tmp/acme/$n/invoice.py line 4$n"; '
        'exit 1; fi; echo ok'
    )

    def test_the_level_class_and_signature_are_recorded(self):
        """product-urgent-fixes BR-19: --level on every run, class and signature only on a fail; a pass keeps none."""
        self.step('true', options=('--level', '1'))
        self.step('sh', '-c', 'echo "Error: id deadbeef1234 at ./src/app.py:12"; exit 2',
                  options=('--level', '2', '--class', 'environment'))  # fmt: skip
        self.step('sh', '-c', 'exit 1', options=('--class', 'code'))
        first, second, third = self.record()['steps']
        self.assertEqual(first['level'], 1)
        self.assertNotIn('class', first)
        self.assertNotIn('signature', first)
        self.assertEqual((second['level'], second['class']), (2, 'environment'))
        self.assertEqual(second['signature'], 'sh -c echo "Error: id deadbeef1234 at ./src/app.py:12"; exit 2: '
                                              'Error: id <hex> at <path>:<n>')  # fmt: skip
        self.assertNotIn('level', third)
        self.assertEqual((third['class'], third['signature']), ('code', 'sh -c exit 1: exit 1'))

    def test_a_test_whose_clone_changed_says_so_last(self):
        """maintenance-speed-part-1-1 BR-4: a run whose clone changed while it ran, with a level or not, ends with one
        line naming the files and saying its result is no proof; the record keeps the step as it is. A run that
        changed nothing and a clone git cannot read print nothing more."""
        self.state('changes', ' M src/app.py')
        Path(self.clone, 'src').mkdir()
        Path(self.clone, 'src', 'app.py').write_text('one\n', encoding='utf-8')
        writes = 'echo two >src/app.py; echo new >new.txt; printf " M src/app.py\\n?? new.txt\\n" >.fake/changes'
        code, out, err = self.step('sh', '-c', writes + '; echo done', options=('--level', '1'))
        self.assertEqual((code, out), (0, 'done\n'))
        self.assertEqual(err.splitlines()[-1], (
            'run-record.py: the clone changed while this command ran, so its result is no proof: new.txt, '
            'src/app.py; a test or a proof runs again with the clone untouched'))  # fmt: skip
        last = self.record()['steps'][-1]
        self.assertEqual((last['result'], last['dirty'], last['end_dirty']), ('pass', True, True))
        self.assertEqual(self.step('true', options=('--level', '1'))[2], '')
        self.assertIn('so its result is no proof: src/app.py; a test',
                      self.step('sh', '-c', 'echo three >src/app.py')[2].splitlines()[-1])  # fmt: skip
        code, _, err = self.step('sh', '-c', f'echo {NEXT_SHA} >.fake/head; echo api/x.py >.fake/diff; exit 3',
                                 options=('--level', '1'))  # fmt: skip
        self.assertEqual(code, 3)
        self.assertIn('so its result is no proof: api/x.py; a commit was made; a test', err.splitlines()[-1])
        many = ''.join(f'echo "?? f{n:02d}" >>.fake/changes; ' for n in range(12))
        err = self.step('sh', '-c', many, options=('--level', '2'))[2]
        self.assertIn(': f00, f01, f02, f03, f04, f05, f06, f07, f08, f09, and 2 more; a test', err.splitlines()[-1])
        shutil.rmtree(Path(self.clone, '.fake'))
        self.assertEqual(self.step('true', options=('--level', '1'))[0], 0)

    def test_a_level_or_class_off_the_list_is_refused(self):
        """product-urgent-fixes BR-19: --level 5 or an unknown class: 2, nothing runs."""
        for options in (('--level', '5'), ('--level', 'x'), ('--class', 'bad-luck')):
            code, _out, err = self.step('true', options=options)
            self.assertEqual(code, 2, options)
            self.assertIn('error:', err)
        self.assertFalse(Path(self.root, '.work').exists())

    def test_the_same_failure_gives_the_same_signature(self):
        """product-urgent-fixes BR-19: numbers, paths and colours change, the signature does not."""
        self.step('sh', '-c', self.FLAKY)
        self.step('sh', '-c', self.FLAKY)
        first, second = (s['signature'] for s in self.record()['steps'])
        self.assertEqual(first, second)
        self.assertTrue(first.endswith(': FAIL: test_total at <path> line <n>'), first)
        self.assertEqual(rr.normalize('\x1b[31mERROR\x1b[0m 3 tests, sha 0a1b2c3d4e5f, key ' + 'k' * 30),
                         'ERROR <n> tests, sha <hex>, key <token>')  # fmt: skip
        self.assertEqual(rr.error_line('', 5), 'exit 5')
        self.assertEqual(rr.error_line('one\nlast line 7\n\n', 1), 'last line <n>')
        self.assertEqual(rr.test_name(['python3', '-m', 'unittest', 'scripts/tests/test_x.py']),
                         'python3 -m unittest test_x.py')  # fmt: skip

    def test_classify(self):
        """product-urgent-fixes BR-19: classify gives the last failed step, or step n, its class; none: 1."""
        self.step('sh', '-c', 'exit 1')
        self.step('true')
        code, out, _err = self.call('classify', '--class', 'infrastructure')
        self.assertEqual((code, out), (0, 'step 1: infrastructure\n'))
        self.assertEqual(self.record()['steps'][0]['class'], 'infrastructure')
        code, _out, err = self.call('classify', '--class', 'code', '--n', '2')
        self.assertEqual(code, 1)
        self.assertIn('no such failed step', err)
        code, _out, _err = self.call('classify', '--class', 'luck')
        self.assertEqual(code, 2)

    def footer(self, *extra):
        """footer of the clone; returns (exit code, stdout, stderr)."""
        return self.run_main('footer', '--root', self.root, '--clone', self.clone, *extra)

    def test_ac20_the_footer_of_a_step(self):
        """product-urgent-fixes AC-20: three test commands, one failing twice before it passed, with the usage log
        off: the runs per level with each duration and the total, two attempts for that test, the failures by class
        and the subagents with model and effort, built from the record."""
        self.assertFalse(Path(self.root, '.work', 'usage-log', 'on').exists())
        self.step('sh', '-c', 'echo unit ok', options=('--level', '1'))
        self.step('sh', '-c', self.FLAKY, options=('--level', '1'))
        self.call('classify', '--class', 'code')
        self.step('sh', '-c', self.FLAKY, options=('--level', '1', '--class', 'code'))
        self.step('sh', '-c', self.FLAKY, options=('--level', '1'))
        self.step('sh', '-c', 'echo e2e ok', options=('--level', '2'))
        self.step('true')
        agent = ('--type', 'developer', '--model', 'claude-opus-5-5', '--effort', 'high', '--request-step', 'step2')
        code, out, _err = self.run_main('agent', '--root', self.root, '--clone', self.clone, *agent)
        self.assertEqual((code, out), (0, 'agent: developer claude-opus-5-5 high\n'))
        code, out, err = self.footer('--json')
        self.assertEqual((code, err), (0, ''))
        data = json.loads(out)
        self.assertEqual({k: v['runs'] for k, v in data['levels'].items()}, {'1': 4, '2': 1, 'none': 1})
        self.assertEqual(data['total']['runs'], 6)
        self.assertAlmostEqual(data['total']['seconds'], sum(r['seconds'] for r in data['runs']), places=2)
        self.assertTrue(all(isinstance(r['seconds'], float) for r in data['runs']))
        (attempt,) = data['attempts']
        self.assertEqual((attempt['attempts'], attempt['outcome']), (2, 'passed'))
        self.assertTrue(attempt['signature'].endswith('FAIL: test_total at <path> line <n>'))
        self.assertEqual(data['classes'], {'code': 2})
        self.assertEqual([(a['type'], a['model'], a['effort'], a['request_step']) for a in data['subagents']],
                         [('developer', 'claude-opus-5-5', 'high', 'step2')])  # fmt: skip
        self.assertEqual([(t['name'], t['result'], t['attempts']) for t in data['tests']], [('sh', 'pass', 5)])
        self.assertEqual([(s['script'], s['times']) for s in data['scripts'] if s['script'] == 'true'], [('true', 1)])
        code, out, _err = self.footer()
        self.assertEqual(code, 0)
        self.assertRegex(out, r'\n  sh +passed +5 +\S+\n', 'the runs of one test grouped, a command no test is not one')
        self.assertRegex(out, r'\n  developer +opus +high +step2 +- +1 +-\n')
        self.assertRegex(out, r'\n  true +1 +\S+\n')

    def test_br15_the_integration_and_the_production(self):
        """product-urgent-fixes BR-15 / AC-15: a run of level 4 and one of the production are recorded with their
        level, and the footer names each by the table of rules/quality.md "Test levels"."""
        self.step('sh', '-c', 'echo integration ok', options=('--level', '4'))
        self.step('sh', '-c', 'echo suites ok', options=('--level', 'production'))
        self.assertEqual([s['level'] for s in self.record()['steps']], [4, 'production'])
        data = json.loads(self.footer('--json')[1])
        self.assertEqual({k: v['runs'] for k, v in data['levels'].items()}, {'4': 1, 'production': 1})
        code, out, _err = self.footer()
        self.assertEqual(code, 0)
        self.assertRegex(out, r'\n  sh +passed +2 +\S+\n')
        self.assertNotIn('level', out.lower())
        self.assertNotIn('production', out)

    def test_a_failure_still_failing_and_the_scopes(self):
        """product-urgent-fixes BR-19: a signature with no pass after it is still failing; --since, --this-session
        and --work choose what is read; with nothing to choose by, refused."""
        self.patch_env({'CLAUDE_CODE_SESSION_ID': 'session-acme-1'})
        self.step('sh', '-c', 'echo "Error: broken"; exit 1', options=('--level', '3'))
        self.run_main('agent', '--root', self.root, '--type', 'reviewer', '--model', 'claude-opus-5-5', '--effort',
                      'medium')  # fmt: skip
        data = json.loads(self.footer('--json')[1])
        self.assertEqual([(a['attempts'], a['outcome']) for a in data['attempts']], [(1, 'still failing')])
        self.assertEqual(data['classes'], {'unclassified': 1})
        self.assertEqual(data['subagents'], [], 'an agent of no clone is not of this clone')
        code, out, _err = self.run_main('footer', '--root', self.root, '--this-session', '--json')
        self.assertEqual(code, 0)
        mine = json.loads(out)
        self.assertEqual((mine['total']['runs'], [a['type'] for a in mine['subagents']]), (1, ['reviewer']))
        self.patch_env({'CLAUDE_CODE_SESSION_ID': 'session-acme-2'})
        other = json.loads(self.run_main('footer', '--root', self.root, '--this-session', '--json')[1])
        self.assertEqual((other['total']['runs'], other['subagents']), (0, []))
        later = json.loads(self.footer('--since', '2999-01-01', '--json')[1])
        self.assertEqual(later['total']['runs'], 0)
        work = json.loads(self.run_main('footer', '--root', self.root, '--work', self.base, '--json')[1])
        self.assertEqual(work['total']['runs'], 1)
        code, out, _err = self.run_main('footer', '--root', self.root)
        self.assertEqual(code, 2)
        for extra in (('--since', 'yesterday'), ('--work', os.path.join(self.base, 'none'))):
            self.assertEqual(self.run_main('footer', '--root', self.root, *extra)[0], 2, extra)
        os.environ.pop('CLAUDE_CODE_SESSION_ID')
        self.assertEqual(self.run_main('footer', '--root', self.root, '--this-session')[0], 2)
        code, out, _err = self.run_main('footer', '--root', self.root, '--since', '2999-01-01')
        self.assertEqual(out.count('\n\nnone\n'), 3, 'each block with nothing holds one line, none')
        self.assertIn('TESTS: no record ', out)
        self.assertIn('Work time - · in tests - · in subagents - · in correction -\n', out)

    def other_clone(self, path, branch):
        """A clone of its own at path, on branch, answered by the stand-in for git."""
        os.makedirs(os.path.join(path, '.fake'))
        for name, text in (('head', HEAD_SHA), ('branch', branch), (f'base.refs_heads_{BASE}', BASE_SHA)):
            self.state(name, text, folder=path)
        return path

    def run_in(self, clone, *command):
        """run of a command in that clone; returns (exit code, stdout, stderr)."""
        return self.run_main('run', '--root', self.root, '--clone', clone, '--level', '1', '--', *command)

    def test_br5_the_work_of_a_fix_and_its_ways_down(self):
        """operation-end-fixes BR-5 / AC-3: --work repeats, as the work of a fix and each of its ways down, and the runs
        of every work are in the footer; a --work folder that does not exist is refused with 2."""
        fix = os.path.join(self.base, 'fix-total')
        down = os.path.join(self.base, 'fix-total-to-qa')
        self.run_in(self.other_clone(os.path.join(fix, 'billing-api'), 'fix/total'), 'true')
        self.run_in(self.other_clone(os.path.join(down, 'billing-api'), 'fix/total-to-qa'), 'true')
        code, out, err = self.run_main('footer', '--root', self.root, '--work', fix, '--work', down, '--json')
        self.assertEqual((code, err), (0, ''))
        data = json.loads(out)
        self.assertEqual(data['total']['runs'], 2)
        self.assertEqual(sorted(r['branch'] for r in data['records']), ['fix/total', 'fix/total-to-qa'])
        self.assertEqual(len({r['record'] for r in data['runs']}), 2)
        missing = os.path.join(self.base, 'fix-total-to-main')
        code, out, err = self.run_main('footer', '--root', self.root, '--work', fix, '--work', missing)
        self.assertEqual((code, out), (2, ''))
        self.assertIn('error: --work needs an existing folder', err)

    def test_br6_the_header_names_the_records_in_scope(self):
        """operation-end-fixes BR-6 / AC-4: of three records, one with a run of session S, one with only a subagent of
        S and one with runs of other sessions only, --this-session in S names the first two, in the header and in
        --json; nothing in the scope: no record. The runs and subagents are unchanged."""
        first = self.other_clone(os.path.join(self.root, 'first'), 'feat/first')
        second = self.other_clone(os.path.join(self.root, 'second'), 'feat/second')
        third = self.other_clone(os.path.join(self.root, 'third'), 'feat/third')
        self.patch_env({'CLAUDE_CODE_SESSION_ID': 'session-other'})
        self.run_in(third, 'true')
        self.run_in(first, 'true')
        self.patch_env({'CLAUDE_CODE_SESSION_ID': 'session-s'})
        self.run_in(first, 'true')
        self.run_main('agent', '--root', self.root, '--clone', second, '--type', 'qa', '--model', 'm', '--effort', 'e')
        code, out, _err = self.run_main('footer', '--root', self.root, '--this-session', '--json')
        self.assertEqual(code, 0)
        data = json.loads(out)
        ids = {name: Path(clone, rr.IDENTITY_FILE).read_text(encoding='utf-8').splitlines()[0]
               for name, clone in (('first', first), ('second', second), ('third', third))}  # fmt: skip
        self.assertEqual(sorted(r['id'] for r in data['records']), sorted([ids['first'], ids['second']]))
        self.assertEqual((data['total']['runs'], [a['type'] for a in data['subagents']]), (1, ['qa']))
        code, out, _err = self.run_main('footer', '--root', self.root, '--this-session')
        header = out.splitlines()[1]
        self.assertIn('feat/first', header)
        self.assertIn(ids['second'], header, 'a record with no step yet names its id, its branch unknown')
        self.assertNotIn('feat/third', header)
        self.assertNotIn(ids['third'], header)
        listed = self.run_main('footer', '--root', self.root, '--clone', first, '--clone', second, '--this-session')
        self.assertIn('feat/first, ', listed[1].splitlines()[1])
        self.assertIn('feat/second ', listed[1].splitlines()[1])
        code, out, _err = self.run_main('footer', '--root', self.root, '--clone', third, '--this-session')
        self.assertEqual(code, 0)
        self.assertTrue(out.splitlines()[1].startswith('━━━ TESTS: no record ━'), out)
        data = json.loads(self.run_main('footer', '--root', self.root, '--since', '2999-01-01', '--json')[1])
        self.assertEqual(data['records'], [])

    def test_old_records_still_read(self):
        """product-urgent-fixes BR-19: a record written before the level, the class and the signature reads: no
        level is no test, so its fail is no attempt and no class; agents.jsonl absent or with a broken line."""
        self.step('true')
        path = self.logs() / 'request-steps.json'
        old = json.loads(path.read_text(encoding='utf-8'))
        old['steps'].append({**old['steps'][0], 'n': 2, 'result': 'fail', 'exit_code': 3, 'command': ['make', 'test']})
        old['steps'].append({**old['steps'][0], 'n': 3, 'result': 'running', 'duration': None})
        path.write_text(json.dumps(old), encoding='utf-8')
        agents = Path(self.root, '.work', 'logs', 'agents.jsonl')
        agents.write_text('not json\n[1]\n', encoding='utf-8')
        code, out, _err = self.footer('--json')
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(data['levels'], {'none': {'runs': 3, 'seconds': data['total']['seconds']}})
        self.assertEqual((data['classes'], data['attempts']), ({}, []))
        self.assertEqual([r['signature'] for r in data['runs'] if r['result'] == 'fail'], ['make test: exit 3'])
        self.assertIn('running', [r['result'] for r in data['runs']])
        out = self.footer()[1]
        self.assertRegex(out, r'\n  true +2 +\S+\n')
        self.assertRegex(out, r'\n  make +1 +\S+\n')
        self.assertIn('━ TESTS: feat/sample ━', out)
        self.assertEqual(out.count('\n\nnone\n'), 2, 'no test and no subagent')
        self.assertEqual(self.call('show')[0], 0)

    def at(self, clock):
        """A time of the fixed day of the telemetry tests, with its offset."""
        return f'2026-12-09T{clock}-03:00'

    def test_ac7_the_telemetry_in_portuguese(self):
        """operation-end-fixes BR-9 / AC-7: a test failing once before it passed, a test passing at once, two other
        commands and two subagents, one sent back once with a failing-then-passing run under its CAW_AGENT_ID: the
        rule lines and blank lines of BR-9, the tests in words with their result, attempts and times, the subagents
        with task, time, rounds and correction, the scripts, the totals; no level and no option on screen; --json
        with the same numbers."""
        self.patch_env({'CAW_AGENT_ID': 'step1'})
        self.step('sh', '-c', 'exit 1', options=('--level', '1'))
        self.step('true', options=('--level', '1'))
        self.step('true', options=('--level', '1'))
        os.environ.pop('CAW_AGENT_ID')
        self.step('true')
        self.step('true')
        self.assertEqual([s.get('agent') for s in self.record()['steps']], ['step1'] * 3 + [None] * 2)
        launch = ('agent', '--root', self.root, '--clone', self.clone, '--model', 'claude-opus-5-5', '--effort', 'high')
        calls = [
            (*launch, '--type', 'architect', '--task', 'regras e critérios do request', '--id', 'arch'),
            (*launch, '--type', 'script-engineer', '--task', 'step1: corrida da transição', '--id', 'step1'),
            ('agent-end', '--root', self.root, '--id', 'arch'),
            ('agent-end', '--root', self.root, '--clone', self.clone, '--id', 'step1'),
            ('agent', '--root', self.root, '--id', 'step1', '--round'),
            ('agent-end', '--root', self.root, '--id', 'step1'),
        ]
        outs = [self.run_main(*call)[:2] for call in calls]
        self.assertEqual(outs[2:5], [(0, 'agent end: arch\n'), (0, 'agent end: step1\n'), (0, 'agent round: step1\n')])
        # The times made fixed, so the screen is known to the character.
        path = self.logs() / 'request-steps.json'
        record = json.loads(path.read_text(encoding='utf-8'))
        markdown = ['bash', 'workspace/scripts/validate.sh', '--only', 'markdown', '--files', 'tmp/a.list']
        unit = ['python3', '-m', 'unittest', 'discover', '-s', 'workspace/scripts/tests', '-p', 'test_run_record.py']
        fixed = [
            (markdown, '10:10:00', 1.5),
            (markdown, '10:12:00', 1.2),
            (unit, '10:20:00', 5.0),
            (['git', 'status', '--short'], '10:21:00', 0.4),
            (['python3', '-I', '-B', 'workspace/scripts/index.py', 'next'], '10:22:00', 1.0),
        ]
        for step, (command, clock, seconds) in zip(record['steps'], fixed):
            step.update(command=command, start=self.at(clock), duration=seconds)
        path.write_text(json.dumps(record), encoding='utf-8')
        agents = Path(self.root, '.work', 'logs', 'agents.jsonl')
        lines = [json.loads(line) for line in agents.read_text(encoding='utf-8').splitlines()]
        clocks = ('10:00:00', '10:05:00', '10:04:07', '10:15:00', '10:30:00', '10:33:00')
        agents.write_text(''.join(json.dumps({**e, 'at': self.at(c)}) + '\n' for e, c in zip(lines, clocks)), 'utf-8')
        code, out, err = self.footer('--language', 'portuguese')
        self.assertEqual((code, err), (0, ''))
        width = 98  # the longest line: the title row of the subagents

        def rule(title=''):
            """A rule line of the screen, titled or not."""
            head = f'━━━ {title} ' if title else ''
            return head + '━' * (width - len(head))

        self.assertEqual(out, '\n'.join([
            '',
            rule('TESTES: feat/sample'),
            '',
            'Teste                              Resultado   Tentativas   Tempo',
            '  Lint do Markdown                 passou               2      3s',
            '  Testes do registro de execução   passou               1      5s',
            '',
            rule('SUBAGENTES'),
            '',
            'Agente              Modelo   Esforço   Tarefa                            Tempo   Voltas   Correção',
            '  architect         opus     high      regras e critérios do request    4m 07s        1          -',
            '  script-engineer   opus     high      step1: corrida da transição     28m 00s        2     5m 01s',
            '',
            rule('SCRIPTS'),
            '',
            'Script          Vezes   Tempo',
            '  unittest          1      5s',
            '  validate.sh       2      3s',
            '  index.py          1      1s',
            '  git               1     <1s',
            '',
            'Tempo do trabalho 33m 00s · em testes 8s · em subagentes 32m 07s · em correção 5m 01s',
            rule(),
            '',
        ]))  # fmt: skip
        lines = out.splitlines()
        rules = [i for i, line in enumerate(lines) if line.startswith('━')]
        self.assertEqual({len(lines[i]) for i in rules}, {width}, 'every rule line of one width')
        self.assertTrue(all(b - a > 1 for a, b in zip(rules, rules[1:])), 'never two rule lines in a row')
        self.assertTrue(all(lines[i - 1] == '' and lines[i + 1] == '' for i in rules[:-1]), 'a blank line around')
        self.assertNotRegex(out.lower(), r'n[ií]vel|level|(^|\s)--?[a-z]', 'no level and no command option')
        data = json.loads(self.footer('--json', '--language', 'pt-BR')[1])
        self.assertEqual(
            [(t['name'], t['result'], t['attempts'], rr.human(t['seconds'])) for t in data['tests']],
            [('Lint do Markdown', 'pass', 2, '3s'), ('Testes do registro de execução', 'pass', 1, '5s')],
        )
        self.assertEqual(
            [(a['task'], rr.human(a['seconds']), a['rounds'], rr.human(a['correction'])) for a in data['subagents']],
            [
                ('regras e critérios do request', '4m 07s', 1, '<1s'),
                ('step1: corrida da transição', '28m 00s', 2, '5m 01s'),
            ],
        )
        self.assertEqual(data['subagents'][0]['correction'], 0)
        self.assertEqual(
            [(s['script'], s['times'], rr.human(s['seconds'])) for s in data['scripts']],
            [('unittest', 1, '5s'), ('validate.sh', 2, '3s'), ('index.py', 1, '1s'), ('git', 1, '<1s')],
        )
        self.assertEqual(data['totals'], {'work': 1980.0, 'tests': 7.7, 'subagents': 1927.0, 'correction': 301.2})
        self.assertEqual(
            [(r['level'], r['start'], r['commit']) for r in data['runs']][:2],
            [(1, self.at('10:10:00'), HEAD_SHA), (1, self.at('10:12:00'), HEAD_SHA)],
        )
        self.assertEqual(data['runs'][0]['command'], markdown)
        spanish = self.footer('--language', 'español')[1]
        self.assertIn('━━━ PRUEBAS: feat/sample ━', spanish)
        self.assertIn('  Lint de Markdown ', spanish)
        self.assertIn('━ TESTS: feat/sample ━', self.footer()[1])

    def test_agent_rounds_ends_and_tasks(self):
        """operation-end-fixes BR-9: --task takes a few words of a safe set; a round or an end needs a subagent
        launched with that id; an old launch line reads with no task and no time; a round with no end counts nothing;
        a failure still failing counts to the end of its round."""
        base = ('agent', '--root', self.root, '--type', 'qa', '--model', 'm', '--effort', 'e')
        for task in ('rm -rf $HOME', 'a' * 61, '`x`', ' ', '-flag', 'a\x00b'):
            self.assertEqual(self.run_main(*base, '--task', task)[0], 2, task)
        self.assertEqual(self.run_main(*base, '--id', 'bad id')[0], 2)
        self.assertEqual(self.run_main('agent', '--root', self.root, '--round')[0], 2)
        self.assertEqual(self.run_main('agent', '--root', self.root, '--type', 'qa')[0], 2)
        code, _out, err = self.run_main('agent', '--root', self.root, '--id', 'ghost', '--round')
        self.assertEqual(code, 1)
        self.assertIn('no subagent was launched with --id ghost', err)
        self.assertEqual(self.run_main('agent-end', '--root', self.root, '--id', 'ghost')[0], 1)
        self.assertEqual(self.run_main('agent-end', '--root', os.path.join(self.base, 'none'), '--id', 'g')[0], 2)
        self.assertEqual(self.run_main(*base, '--clone', self.clone, '--task', '  Revisão  (etapa 2)  ')[0], 0)
        agents = Path(self.root, '.work', 'logs', 'agents.jsonl')
        self.assertEqual(json.loads(agents.read_text(encoding='utf-8').splitlines()[-1])['task'], 'Revisão (etapa 2)')
        record = self.ident()
        lines = [
            {'at': self.at('09:00:00'), 'type': 'qa', 'model': 'm', 'effort': 'e', 'record': record},
            {'at': self.at('09:00:00'), 'type': 'developer', 'model': 'claude-sonnet-5-5', 'effort': 'medium',
             'record': record, 'id': 'dev'},
            {'at': self.at('09:10:00'), 'event': 'end', 'id': 'dev'},
            {'at': self.at('09:20:00'), 'event': 'round', 'id': 'dev'},
            {'at': self.at('09:21:00'), 'event': 'end', 'id': 'nobody'},
        ]  # fmt: skip
        agents.write_text(''.join(json.dumps(line) + '\n' for line in lines), encoding='utf-8')
        self.patch_env({'CAW_AGENT_ID': 'dev'})
        self.step('sh', '-c', 'exit 1', options=('--level', '1'))
        path = self.logs() / 'request-steps.json'
        steps = json.loads(path.read_text(encoding='utf-8'))
        steps['steps'][0].update(start=self.at('09:04:00'), duration=2.0)
        path.write_text(json.dumps(steps), encoding='utf-8')
        data = json.loads(self.footer('--json')[1])
        old, dev = data['subagents']
        self.assertEqual((old['task'], old['seconds'], old['rounds'], old['correction']), (None, None, 1, 0))
        self.assertEqual((dev['seconds'], dev['rounds'], dev['correction']), (600.0, 2, 360.0))
        out = self.footer()[1]
        self.assertRegex(out, r'\n  qa +m +e +- +- +1 +-\n')
        self.assertRegex(out, r'\n  developer +sonnet +medium +- +10m 00s +2 +6m 00s\n')
        self.assertRegex(out, r'\n  sh +failed +1 +2s\n')

    def test_words_durations_and_languages(self):
        """operation-end-fixes BR-9: the tests in words, a wrapper's command unwrapped, an unknown command its file
        name; the durations for a person; the model's family; the setting language read as index.py reads it."""
        cases = [
            (['bash', 'tests/check.sh', '--merge', '--base', 'origin/developer'], 'Merge validations'),
            (['bash', 'tests/check.sh', '--part', 'product', '--base', 'x'], 'Product checks'),
            (['bash', 'tests/check.sh', '--validations', '--base', 'origin/qa'], 'Release validations'),
            (['bash', 'tests/test-check.sh'], 'check.sh tests'),
            (['bash', 'tests/caw-work.sh', 'run', 'w', '--', 'bash', 'tests/test-caw-guard.sh'], 'Root guard tests'),
            (['python3', '-m', 'unittest', 'discover', '-s', 'd', '-p', 'test_guard_flow.py'], 'Flow guard tests'),
            (['python3', '-m', 'unittest', 'tests/test_invoice.py'], 'invoice tests'),
            (['python3', '-m', 'unittest', 'discover', '-p', 'test_*.py'], 'Python unit tests'),
            (['python3', '-m', 'unittest'], 'Python unit tests'),
            (['python3', 'tests/test-caw-telemetry.py'], 'caw-telemetry tests'),
            (['python3', '-I', 'tests/test_ledger.py', '-v'], 'ledger tests'),
            (['bash', 'scripts/deploy.sh', '--prod'], 'deploy.sh'),
            (['sh', '-c', 'exit 1'], 'sh'),
            ([], '-'),
        ]
        for command, words in cases:
            self.assertEqual(rr.test_words(command, 'en'), words, command)
        self.assertEqual(rr.test_words(['bash', 'tests/test-caw-guard.sh'], 'pt'), 'Testes do guard da raiz')
        self.assertEqual(rr.test_words(['python3', '-m', 'unittest', 'test_x.py'], 'es'), 'Pruebas de x')
        for seconds, text in ((None, '-'), (0.4, '<1s'), (5.2, '5s'), (118, '1m 58s'), (606, '10m 06s'),
                              (4320, '1h 12m'), (59.6, '1m 00s')):  # fmt: skip
            self.assertEqual(rr.human(seconds), text, seconds)
        self.assertEqual([rr.short_model(m) for m in ('claude-opus-5-5', 'gpt-x', None)], ['opus', 'gpt-x', '-'])
        for setting, code in (('portuguese', 'pt'), ('Português', 'pt'), ('pt-BR', 'pt'), ('spanish', 'es'),
                              ('es-419', 'es'), ('castellano', 'es'), ('english', 'en'), (None, 'en'),
                              ('esperanto', 'en')):  # fmt: skip
            self.assertEqual(rr.language_code(setting), code, setting)
        self.assertEqual(rr.span_total([(0, 10), (5, 15), (20, 21), (30, 30)]), 16)

    def test_agent_values_and_files(self):
        """product-urgent-fixes BR-19: agent takes short names only; the file is 600; a broken record or agents file
        fails the footer with 1."""
        bad = ('agent', '--root', self.root, '--type', 'dev oper', '--model', 'm', '--effort', 'high')
        self.assertEqual(self.run_main(*bad)[0], 2)
        self.assertEqual(self.run_main('agent', '--root', os.path.join(self.base, 'none'), '--type', 'a', '--model',
                                       'm', '--effort', 'e')[0], 2)  # fmt: skip
        self.run_main('agent', '--root', self.root, '--type', 'qa', '--model', 'm', '--effort', 'e')
        agents = Path(self.root, '.work', 'logs', 'agents.jsonl')
        self.assertEqual(agents.stat().st_mode & 0o777, 0o600)
        self.step('true')
        (self.logs() / 'request-steps.json').write_text('{', encoding='utf-8')
        self.assertEqual(self.footer()[0], 1)
        with mock.patch.object(rr, 'append_line', side_effect=OSError('read-only')):
            code, _out, err = self.run_main(
                'agent', '--root', self.root, '--type', 'qa', '--model', 'm', '--effort', 'e'
            )
        self.assertEqual(code, 1)
        self.assertIn('cannot write', err)
        agents.unlink()
        agents.mkdir()
        self.assertEqual(self.run_main('footer', '--root', self.root, '--since', '2020-01-01')[0], 1)

    def test_moment(self):
        """The times footer reads: ISO with an offset, a date (its midnight, or its end for --until), epoch, none."""
        self.assertEqual(rr.moment('1700000000'), 1700000000.0)
        self.assertEqual(rr.moment('2026-12-08T10:00:00Z'), 1796724000.0)
        self.assertEqual(rr.moment('2026-12-08', end=True) - rr.moment('2026-12-08'), 86400)
        self.assertIsNone(rr.moment('soon'))
        self.assertIsNone(rr.moment(None))


class Help(unittest.TestCase):
    """The help and the script as a process."""

    def run_main(self, *argv):
        """Runs main in-process; returns (exit code, stdout, stderr)."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = rr.main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def test_help(self):
        """--help prints the usage on stdout; no argument prints it on stderr with 2."""
        for argv in (('--help',), ('-h',), ('run', '--help')):
            code, out, err = self.run_main(*argv)
            self.assertEqual((code, err), (0, ''), argv)
            self.assertIn('Usage: python3 -I -B scripts/run-record.py init', out)
            self.assertIn('Exit codes:', out)
            self.assertIn('Example:', out)
        code, out, err = self.run_main()
        self.assertEqual((code, out), (2, ''))
        self.assertIn('Usage:', err)

    def test_as_a_process(self):
        """python3 -I -B scripts/run-record.py --help exits 0."""
        done = subprocess.run([sys.executable, '-I', '-B', str(SCRIPT), '--help'], capture_output=True, check=False)
        self.assertEqual(done.returncode, 0)
        self.assertIn(b'Usage:', done.stdout)


@unittest.skipUnless(shutil.which('git'), 'needs git')
class RealGit(Common):
    """The same questions asked of a real repository: the clone on feat/sample, one commit ahead of trunk."""

    def setUp(self):
        """Makes the clone, with git reading no configuration of the machine."""
        super().setUp()
        self.patch_env(GIT_ENV)
        real_git('init', '-q', '-b', BASE, self.clone)
        self.commit('base')
        self.base_sha = self.head()
        real_git('-C', self.clone, 'switch', '-q', '-c', BRANCH)
        self.commit('work')

    def commit(self, message):
        """One empty commit in the clone."""
        real_git('-C', self.clone, 'commit', '-q', '--allow-empty', '-m', message)

    def head(self):
        """The commit HEAD points at in the clone."""
        return real_git('-C', self.clone, 'rev-parse', 'HEAD')

    def changes(self, repo):
        """What git status --porcelain says of a repository."""
        return real_git('-C', repo, 'status', '--porcelain')

    def test_init_in_a_repository(self):
        """The id is of the branch and its merge base with the base; the clone and a root under git stay clean, with
        no .gitignore written; a second init changes nothing."""
        real_git('init', '-q', '-b', BASE, self.root)
        for _ in range(2):
            code, out, err = self.call('init', '--base', BASE)
            self.assertEqual((code, out, err), (0, f'id: {digest(BRANCH, self.base_sha)}\n', ''))
            self.assertIn(f'start: {self.base_sha}\n', self.identity())
            self.assertEqual((self.changes(self.clone), self.changes(self.root)), ('', ''))
            self.assertEqual(self.exclude(self.clone).count('/.work-branch-hash'), 1)
            self.assertEqual(self.exclude(self.root).count('/.work/'), 1)
        self.assertFalse(Path(self.clone, '.gitignore').exists())
        self.assertFalse(Path(self.root, '.gitignore').exists())

    def test_a_project_that_ignores_the_file_itself(self):
        """A tracked .gitignore that names the file: the exclude file stays as it was."""
        Path(self.clone, '.gitignore').write_text('.work-branch-hash\n', encoding='utf-8')
        real_git('-C', self.clone, 'add', '.gitignore')
        self.commit('ignore')
        before = self.exclude(self.clone)
        self.call('init')
        self.assertEqual(self.exclude(self.clone), before)
        self.assertEqual(self.changes(self.clone), '')

    def test_a_detached_head_and_a_folder_that_is_no_repository(self):
        """Detached: the branch is HEAD and the start the commit; a plain folder fails."""
        real_git('-C', self.clone, 'switch', '-q', '--detach')
        self.call('init')
        self.assertEqual(self.ident(), digest('HEAD', self.head()))
        code, _, err = self.run_main('init', '--root', self.root, '--clone', self.base)
        self.assertEqual(code, 1)
        self.assertIn('not a git work tree', err)

    def test_run_records_the_commit_and_the_changes(self):
        """A commit made by a step moves the commit of the next one; a file not committed makes it dirty."""
        first = self.head()
        self.step('git', 'commit', '-q', '--allow-empty', '-m', 'during')
        Path(self.clone, 'new.txt').write_text('x\n', encoding='utf-8')
        self.step('true')
        one, two = self.record()['steps']
        self.assertEqual((one['step'], one['commit'], one['dirty']), ('commit', first, False))
        self.assertEqual((one['end_commit'], one['end_dirty']), (self.head(), False))
        self.assertEqual((two['commit'], two['dirty'], two['end_commit'], two['end_dirty']), (self.head(), True) * 2)
        self.assertNotEqual(first, self.head())
        self.assertEqual(self.changes(self.clone), '?? new.txt')

    def test_a_test_whose_clone_changed_names_the_files(self):
        """maintenance-speed-part-1-1 AC-5: a file written or a commit made while a test runs, with a level or not:
        its last line names the files and says its result is no proof; a run on a tree that moved nothing, and git,
        meant to change it, say nothing more."""
        Path(self.clone, 'notes.txt').write_text('start\n', encoding='utf-8')
        self.assertEqual(self.step('true', options=('--level', '1'))[2], '')
        code, _, err = self.step('sh', '-c', 'echo again >notes.txt', options=('--level', '1'))
        self.assertEqual(code, 0)
        self.assertIn('so its result is no proof: notes.txt; a test', err.splitlines()[-1])
        err = self.step('sh', '-c', 'echo once more >notes.txt')[2]
        self.assertIn('so its result is no proof: notes.txt; a test', err.splitlines()[-1])
        script = 'echo x >a.txt; git add a.txt; git -c user.name=t -c user.email=t@example.com commit -q -m a'
        err = self.step('sh', '-c', script, options=('--level', '1'))[2]
        self.assertIn('so its result is no proof: a.txt; a commit was made; a test', err.splitlines()[-1])
        last = self.record()['steps'][-1]
        self.assertNotEqual(last['commit'], last['end_commit'])
        Path(self.clone, 'b.txt').write_text('b\n', encoding='utf-8')
        real_git('-C', self.clone, 'add', 'b.txt')
        code, _, err = self.step('git', '-c', 'user.name=t', '-c', 'user.email=t@example.com', 'commit', '-qm', 'b')
        self.assertEqual((code, err), (0, ''))


if __name__ == '__main__':
    unittest.main()
