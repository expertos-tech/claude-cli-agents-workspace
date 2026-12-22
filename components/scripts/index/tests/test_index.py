"""Tests of index/index.py, the entry: its command line, its exit codes and streams, the contract its callers read
(show --json, eligible's exit 3 and ask line, move's accepted line, shape's lines), --dry-run, and that it runs copied
anywhere."""

import json
import os
import shutil
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures'))
import support


class EntryTest(support.Case):
    """The entry run by its path, as a caller runs it."""

    def test_help(self):
        """--help: the usage, the commands, the exit codes and examples, exit 0; no argument: the usage, exit 2."""
        done = self.run_index('--help', root='', config=None)
        self.assertEqual(done.returncode, 0)
        for words in ('Usage:', 'merge-driver <base> <ours> <theirs>', 'Exit codes:', 'Examples:', '--dry-run'):
            self.assertIn(words, done.stdout)
        self.assertEqual(self.run_index(root='', config=None).returncode, 2)

    def test_help_names_every_command(self):
        """--help names each command and global option of the callers' contract."""
        done = self.run_index('--help', root='', config=None)
        for words in ('status [--works <json>] [--language <l>]', 'list [--status <s>] [--kind <k>]', '  next ',
                      'history <kind>:<name>', 'steps-left <kind>:<name>', 'steps-reset <kind>:<name>',
                      'set <kind>:<name> --step <id>', '--repair --reason <text>', '  repairs ', 'archive [--<kind>s]',
                      'drop <kind>:<name> [--reason <text>] [--by <substitute>]', '[--references <substitute>]',
                      'reached <status> --at', '--hint <key>',
                      '--group <alias>', '--repo-name <name>'):  # fmt: skip
            self.assertIn(words, done.stdout)

    def test_global_option_errors(self):
        """A global option with no value, a hint with an unknown key: exit 2."""
        for args, words in ((('--group',), '--group needs a value'), (('--repo-name',), '--repo-name needs a value'),
                            (('--hint', 'later=x', 'list'), '--hint: <key>=<command>')):  # fmt: skip
            done = self.run_index(*args)
            self.assertEqual(done.returncode, 2, args)
            self.assertIn(words, done.stderr)

    def test_usage_errors(self):
        """Unknown command or option, a command with no --root or with no --config it needs: exit 2."""
        cases = [
            (('bogus',), {}, 'unknown command: bogus'),
            (('--bogus', 'check'), {}, 'unknown option: --bogus'),
            (('check',), {'root': ''}, 'check needs --root'),
            (('add', 'request', 'a'), {'config': None}, 'add needs --config'),
            (('eligible', 'request:a'), {'config': None}, 'eligible needs --config'),
            (('show',), {}, 'wrong arguments for show'),
            (('show', 'request:a', '--yaml'), {}, 'unknown option of show'),
            (('add', 'task', 'a'), {}, 'unknown kind task'),
            (('check',), {'root': '/nonexistent-data-root'}, 'the data root is no folder'),
        ]
        for args, kwargs, words in cases:
            done = self.run_index(*args, **kwargs)
            self.assertEqual(done.returncode, 2, args)
            self.assertIn(words, done.stderr, args)
            self.assertEqual(done.stdout, '', args)

    def test_contract_of_the_callers(self):
        """add, show --json ({"item": ...}), eligible exit 3 with its ask line, move --start-anyway with its accepted
        line, set, and an unknown item exit 2 with "error: "."""
        self.seed('a', ready='true')
        self.ok('add', 'request', 'b', 'ready=true', 'after={"a": "required"}')
        self.write('data/requests/to-do/b.md', '# b\n')
        shown = json.loads(self.ok('show', 'request:b', '--json'))
        self.assertEqual(list(shown), ['item'])
        self.assertEqual(shown['item']['path'], 'data/requests/to-do/b.md')
        done = self.run_index('eligible', 'request:b')
        self.assertEqual((done.returncode, done.stdout), (3, 'ask: request:b: after request:a (in to-do)\n'))
        self.assertEqual(self.ok('eligible', 'request:a'), 'eligible: request:a\n')
        out = self.ok('move', 'request:b', 'doing', '--start-anyway')
        self.assertTrue(out.startswith('accepted: after request:a (in to-do)\n'))
        self.ok('set', 'request:b', 'repos=[{"name": "billing-api", "sha": "abc"}]')
        self.assertEqual(self.item('request:b')['repos'], [{'name': 'billing-api', 'sha': 'abc'}])
        done = self.run_index('show', 'request:none', '--json')
        self.assertEqual((done.returncode, done.stderr), (2, 'error: no request:none in the index\n'))
        done = self.run_index('eligible', 'request:b')
        self.assertEqual(done.returncode, 1)
        self.assertTrue(done.stderr.startswith('refused: request:b is in doing'))

    def test_show_text(self):
        """show with no --json: one "<field>: <JSON value>" line per field, in the fixed order."""
        self.seed('a', ready='true')
        self.assertEqual(self.ok('show', 'request:a', config=None).splitlines(),
                         ['kind: "request"', 'name: "a"', 'status: "to-do"', 'path: "data/requests/to-do/a.md"',
                          'ready: true'])  # fmt: skip

    def test_dry_run(self):
        """--dry-run, before or after the command: add, move and set write nothing."""
        self.seed('a')
        before = self.read_index()
        self.assertIn('would be added', self.ok('--dry-run', 'add', 'request', 'b'))
        self.assertIn('would be moved', self.ok('move', 'request:a', 'doing', '--dry-run'))
        self.assertIn('would be set', self.ok('--dry-run', 'set', 'request:a', 'ready=true'))
        self.assertEqual(self.read_index(), before)
        self.assertEqual(support.git(self.repo, 'status', '--porcelain'), '')

    def test_check(self):
        """check: exit 0 with its line; a broken index: exit 1, FAIL lines on stderr."""
        self.seed('a')
        self.assertEqual(self.ok('check'), 'check: ok data\n')
        self.write('data/requests/index.json', '{"items": [}\n')
        done = self.run_index('check', config=None)
        self.assertEqual(done.returncode, 1)
        self.assertTrue(done.stderr.startswith('FAIL check: requests/index.json: not JSON'))

    def test_merge_driver_needs_no_root(self):
        """merge-driver runs with no --root and no --config, as git calls it."""
        empty = json.dumps({'items': []})
        for name in ('base', 'ours', 'theirs'):
            self.write(name, empty)
        paths = [os.path.join(self.repo, name) for name in ('base', 'ours', 'theirs')]
        done = self.run_index('merge-driver', *paths, root='', config=None)
        self.assertEqual(done.returncode, 0, done.stderr)

    def test_merge_driver_takes_the_path(self):
        """merge-driver takes the file's path (%P) as a fourth argument and ignores it; a fifth is a usage error."""
        empty = json.dumps({'items': []})
        for name in ('base', 'ours', 'theirs'):
            self.write(name, empty)
        paths = [os.path.join(self.repo, name) for name in ('base', 'ours', 'theirs')]
        done = self.run_index('merge-driver', *paths, 'data/requests/index.json', root='', config=None)
        self.assertEqual(done.returncode, 0, done.stderr)
        done = self.run_index('merge-driver', *paths, 'a', 'b', root='', config=None)
        self.assertEqual(done.returncode, 2)

    def test_runs_copied_anywhere(self):
        """The component copied to another folder runs from there, from any current folder, reading only its own
        library."""
        copy = os.path.join(self.base, 'elsewhere', 'index')
        shutil.copytree(support.COMPONENT, copy, ignore=shutil.ignore_patterns('tests', '__pycache__'))
        entry = os.path.join(copy, 'index.py')
        done = subprocess.run([sys.executable, '-I', '-B', entry, '--root', self.data, '--config', support.CONFIG,
                               'add', 'request', 'a'],
                              capture_output=True, text=True, cwd='/', check=False)  # fmt: skip
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.read_index()['items'][0]['name'], 'a')

    def test_incomplete_library(self):
        """A copy with no index/__init__.py: the entry says its library is incomplete, exit 2, nothing written."""
        copy = os.path.join(self.base, 'elsewhere', 'index')
        shutil.copytree(support.COMPONENT, copy, ignore=shutil.ignore_patterns('tests', '__pycache__'))
        os.remove(os.path.join(self.base, 'elsewhere', 'index/__init__.py'))
        done = self.run_index('add', 'request', 'a', entry=os.path.join(copy, 'index.py'))
        self.assertEqual(done.returncode, 2)
        self.assertIn('the library of index.py is incomplete', done.stderr)
        self.assertFalse(os.path.exists(os.path.join(self.data, 'requests')))


if __name__ == '__main__':
    unittest.main()
