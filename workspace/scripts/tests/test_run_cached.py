"""Unit tests of scripts/run-cached.py: in-process where the coverage gate measures them, and end to end by python3 -I
-B where the import system itself is what is proven (the cache written, read, and a corrupt one set aside). The guards'
decisions under a missing, read-only, corrupt or stale cache are proven by scripts/tests/guard-bash/test-guard-bash.sh
(D39). Names are invented (billing-api).
"""

import contextlib
import importlib.util
import io
import marshal
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent.parent
RUNNER = SCRIPTS / 'run-cached.py'
SPEC = importlib.util.spec_from_file_location('run_cached_under_test', RUNNER)
rc = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(rc)

SCRIPT = '''"""A script of billing-api: prints its name, its file and its arguments, then exits with the first one."""
import sys
import helper_billing
print(__name__, __file__.endswith('tool.py'), sys.argv[1:], helper_billing.VALUE, __doc__.split(':')[0])
if __name__ == '__main__':
    sys.exit(int(sys.argv[1]))
'''


class Folder(unittest.TestCase):
    """A workspace with .work/, a script tool.py and the module it imports, on a path given to it."""

    def setUp(self):
        """Builds the folder."""
        self.folder = tempfile.TemporaryDirectory()
        self.root = os.path.realpath(self.folder.name)
        os.makedirs(os.path.join(self.root, '.work'))
        self.lib = os.path.join(self.root, 'lib')
        os.makedirs(self.lib)
        self.script = os.path.join(self.root, 'tool.py')
        Path(self.script).write_text(
            SCRIPT.replace('import helper_billing', f'sys.path.insert(0, {self.lib!r})\nimport helper_billing'),
            encoding='utf-8',
        )
        Path(self.lib, 'helper_billing.py').write_text('VALUE = 42\n', encoding='utf-8')
        self.cache = os.path.join(self.root, '.work', 'cache', 'python')

    def tearDown(self):
        """Removes the folder."""
        self.folder.cleanup()

    def cached(self, name):
        """The bytecode files of the cache whose name starts with <name>."""
        found = []
        for folder, _dirs, files in os.walk(self.cache):
            found += [os.path.join(folder, file) for file in files if file.startswith(name + '.')]
        return found

    def run_runner(self, root=None, *arguments):
        """Runs the runner as a hook does: python3 -I -B run-cached.py <root> tool.py <arguments>."""
        command = [sys.executable, '-I', '-B', str(RUNNER), root or self.root, self.script, *arguments]
        return subprocess.run(command, capture_output=True, text=True, check=False)


class EndToEndTests(Folder):
    def test_the_first_call_writes_and_the_second_reads(self):
        first = self.run_runner(None, '3')
        self.assertEqual(first.returncode, 3, first.stderr)
        self.assertEqual(first.stdout.strip(), "__main__ True ['3'] 42 A script of billing-api")
        tool, helper = self.cached('tool'), self.cached('helper_billing')
        self.assertEqual((len(tool), len(helper)), (1, 1))
        self.assertTrue(tool[0].startswith(self.cache + os.sep + self.root.lstrip(os.sep)))
        stamp = os.stat(tool[0]).st_mtime_ns
        second = self.run_runner(None, '0')
        self.assertEqual((second.returncode, second.stdout), (0, first.stdout.replace("['3']", "['0']")))
        self.assertEqual(os.stat(tool[0]).st_mtime_ns, stamp, 'the second call compiled nothing')

    def test_a_corrupt_file_is_set_aside_and_the_source_decides(self):
        self.run_runner(None, '0')
        for path in self.cached('tool') + self.cached('helper_billing'):
            data = Path(path).read_bytes()
            Path(path).write_bytes(data[:16] + b'\xff\x00garbage')
        result = self.run_runner(None, '5')
        self.assertEqual(result.returncode, 5, result.stderr)
        self.assertIn('42 A script', result.stdout)
        # Set aside, then written again by the next call.
        self.run_runner(None, '0')
        for path in self.cached('tool') + self.cached('helper_billing'):
            marshal.loads(Path(path).read_bytes()[16:])

    def test_a_changed_source_is_compiled_again(self):
        self.run_runner(None, '0')
        Path(self.lib, 'helper_billing.py').write_text('VALUE = 7\n', encoding='utf-8')
        os.utime(os.path.join(self.lib, 'helper_billing.py'), (2_000_000_000, 2_000_000_000))
        self.assertIn(' 7 A script', self.run_runner(None, '0').stdout)

    def test_a_read_only_cache_is_read_and_never_fails(self):
        self.run_runner(None, '0')
        os.remove(self.cached('helper_billing')[0])
        for folder, _dirs, _files in os.walk(self.cache):
            os.chmod(folder, 0o555)
        try:
            result = self.run_runner(None, '0')
        finally:
            for folder, _dirs, _files in os.walk(self.cache):
                os.chmod(folder, 0o755)
        self.assertEqual((result.returncode, result.stderr), (0, ''))
        self.assertIn('42', result.stdout)

    def test_no_work_folder_no_cache(self):
        os.rmdir(os.path.join(self.root, '.work'))
        result = self.run_runner(None, '0')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(os.path.exists(os.path.join(self.root, '.work')))
        self.assertEqual(self.run_runner(os.path.join(self.root, 'missing'), '0').returncode, 0)

    def test_an_uncaught_exception_exits_1_as_python3_does(self):
        Path(self.script).write_text('raise ValueError("billing-api")\n', encoding='utf-8')
        result = self.run_runner(None)
        self.assertEqual(result.returncode, 1)
        self.assertIn('ValueError: billing-api', result.stderr)


class InProcessTests(Folder):
    def test_tolerant_falls_back_to_the_source_and_removes_the_file(self):
        source = os.path.join(self.root, 'mod.py')
        Path(source).write_text('VALUE = 1\n', encoding='utf-8')
        prefix = self.cache
        os.makedirs(prefix)
        bytecode = os.path.join(prefix, 'mod.cpython.pyc')
        Path(bytecode).write_bytes(b'x')

        def broken(data, name=None, bytecode_path=None, source_path=None):
            """A reader that cannot load the data."""
            raise ValueError('bad marshal data')

        reader = rc.tolerant(broken, prefix)
        code = reader(b'', 'mod', bytecode, source)
        namespace = {}
        exec(code, namespace)  # noqa: S102 - the test's own module
        self.assertEqual(namespace['VALUE'], 1)
        self.assertFalse(os.path.exists(bytecode))
        # Outside the prefix nothing is removed; with no source the error stays.
        other = os.path.join(self.root, 'other.pyc')
        Path(other).write_bytes(b'x')
        reader(b'', 'mod', other, source)
        self.assertTrue(os.path.exists(other))
        with self.assertRaises(ValueError):
            reader(b'', 'mod', other, None)
        good = rc.tolerant(lambda *args: 'code', prefix)
        self.assertEqual(good(b'', 'mod', bytecode, source), 'code')

    def test_use_cache_sets_the_prefix_only_with_a_work_folder(self):
        external = sys.modules['_frozen_importlib_external']
        with (
            mock.patch.object(sys, 'pycache_prefix', None),
            mock.patch.object(sys, 'dont_write_bytecode', True),
            mock.patch.object(external, '_compile_bytecode', external._compile_bytecode),
        ):
            self.assertEqual(rc.use_cache(self.root), self.cache)
            self.assertEqual((sys.pycache_prefix, sys.dont_write_bytecode), (self.cache, False))
            self.assertEqual(external._compile_bytecode.__name__, 'compile_bytecode')
        with mock.patch.object(sys, 'pycache_prefix', None), mock.patch.object(sys, 'dont_write_bytecode', True):
            with mock.patch.object(external, '_compile_bytecode', external._compile_bytecode):
                self.assertIsNone(rc.use_cache(os.path.join(self.root, 'lib')))
                self.assertEqual((sys.pycache_prefix, sys.dont_write_bytecode), (None, True))

    def test_run_executes_the_script_as_main(self):
        with (
            mock.patch.dict(sys.modules),
            mock.patch.object(sys, 'argv', ['x']),
            mock.patch.object(sys, 'path', list(sys.path)),
            contextlib.redirect_stdout(io.StringIO()) as out,
        ):
            with self.assertRaises(SystemExit) as stop:
                rc.run(self.script, ['4'])
            self.assertEqual(sys.argv, [self.script, '4'])
        self.assertEqual(stop.exception.code, 4)
        self.assertIn("__main__ True ['4'] 42", out.getvalue())
        with contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(rc.run(os.path.join(self.root, 'missing.py'), []), rc.EXIT_USAGE)
        self.assertIn('cannot read', err.getvalue())

    def test_main_help_and_usage(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(rc.main(['--help']), 0)
        self.assertIn('Usage: python3 -I -B scripts/run-cached.py <root> <script>', out.getvalue())
        with contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(rc.main([]), rc.EXIT_USAGE)
            self.assertEqual(rc.main([self.root]), rc.EXIT_USAGE)
            self.assertEqual(rc.main(['', self.script]), rc.EXIT_USAGE)
        self.assertIn('needs the workspace root', err.getvalue())
        with (
            mock.patch.object(rc, 'use_cache') as use,
            mock.patch.object(rc, 'run', return_value=0) as run,
        ):
            self.assertEqual(rc.main([self.root, self.script, 'a']), 0)
        use.assert_called_once_with(self.root)
        run.assert_called_once_with(self.script, ['a'])


class UsageLogTests(Folder):
    """product-urgent-fixes BR-10: the runner times a hook for the usage log when its flag is on."""

    def flag(self):
        """Turns the usage log of the folder on."""
        os.makedirs(os.path.join(self.root, '.work', 'usage-log'))
        Path(self.root, '.work', 'usage-log', 'on').write_text('on\n', encoding='utf-8')

    def test_hook_timer_needs_the_flag_and_a_pipe(self):
        """No flag, a file or terminal on stdin, usage-log.py itself or a stdin that cannot be read: no timing."""
        self.assertIsNone(rc.hook_timer(self.root, self.script))
        self.flag()
        fifo = mock.Mock(st_mode=0o010600)
        regular = mock.Mock(st_mode=0o100600)
        with mock.patch.object(rc.os, 'fstat', return_value=fifo):
            self.assertIsNotNone(rc.hook_timer(self.root, self.script))
            self.assertIsNone(rc.hook_timer(self.root, '/x/usage-log.py'))
        with mock.patch.object(rc.os, 'fstat', return_value=regular):
            self.assertIsNone(rc.hook_timer(self.root, self.script))
        with mock.patch.object(rc.os, 'fstat', side_effect=OSError(9, 'Bad file descriptor')):
            self.assertIsNone(rc.hook_timer(self.root, self.script))

    def test_timed_records_the_exit_code(self):
        """A timed run records its exit code: returned, by SystemExit (None, a number, a text) or 1 when it raises;
        a failing log changes nothing."""
        self.assertEqual((rc.exit_code(None), rc.exit_code(4), rc.exit_code('bad')), (0, 4, 1))
        with (
            mock.patch.object(rc, 'hook_timer', return_value=1.0),
            mock.patch.object(rc, 'note_hook') as note,
        ):
            with mock.patch.object(rc, 'run', return_value=0):
                self.assertEqual(rc.timed(self.root, self.script, ['check']), 0)
            with mock.patch.object(rc, 'run', side_effect=SystemExit(3)), self.assertRaises(SystemExit):
                rc.timed(self.root, self.script, [])
            with mock.patch.object(rc, 'run', side_effect=RuntimeError('x')), self.assertRaises(RuntimeError):
                rc.timed(self.root, self.script, [])
        self.assertEqual([c.args[4] for c in note.call_args_list], [0, 3, 1])
        with mock.patch.object(rc, 'hook_timer', return_value=None), mock.patch.object(rc, 'run', return_value=5):
            self.assertEqual(rc.timed(self.root, self.script, []), 5)
        with mock.patch.object(rc.importlib.util, 'spec_from_file_location', side_effect=OSError('gone')):
            rc.note_hook(self.root, self.script, [], 1.0, 0)

    def test_note_hook_writes_the_event(self):
        """With the flag on, note_hook appends one hook event through usage-log.py next to the runner."""
        self.flag()
        rc.note_hook(self.root, self.script, ['check'], rc.time.monotonic(), 0)
        folder = os.path.join(self.root, 'logs', 'usage')
        lines = Path(folder, os.listdir(folder)[0]).read_text(encoding='ascii').splitlines()
        self.assertEqual(len(lines), 1)
        self.assertIn('"hook":"tool.py","step":"check"', lines[0])


if __name__ == '__main__':
    unittest.main()
