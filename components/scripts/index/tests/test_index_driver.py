"""Tests of index/index-driver.sh, the bash library of the merge driver: configure, require and check_changed, and a
real git merge of two moves through the configured driver."""

import os
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures'))
import support

git = support.git
NAME = 'json-index'
FIX = 'configure the driver first'


class DriverLibTest(support.Case):
    """The functions of the library, sourced by bash as its callers do."""

    def setUp(self):
        """Two requests in to-do, their index merged by the driver (.gitattributes), committed."""
        super().setUp()
        self.write('.gitattributes', f'data/requests/index.json merge={NAME}\n')
        self.seed('a', 'b', ready='true')

    def lib(self, function, *args):
        """(exit code, stderr) of a function of the library."""
        script = 'source "$1" && shift && "$@"'
        done = subprocess.run(['bash', '-c', script, 'index-driver', support.DRIVER_LIB, function, *args],
                              capture_output=True, text=True, check=False)  # fmt: skip
        return done.returncode, done.stderr.strip()

    def branch_moving(self, branch, name, status):
        """A branch from developer that moves request:<name> to status; back on developer after."""
        git(self.repo, 'switch', '-q', '-c', branch, 'developer')
        self.ok('move', f'request:{name}', status)
        self.commit(f'chore(requests): {name} to {status}')
        git(self.repo, 'switch', '-q', 'developer')

    def test_configure(self):
        """configure writes the name and the driver, the program's path quoted, in the path's own configuration."""
        self.assertEqual(self.lib('index_driver_configure', self.repo, support.ENTRY), (0, ''))
        driver = git(self.repo, 'config', '--local', f'merge.{NAME}.driver')
        self.assertEqual(driver, f"python3 -I -B '{support.ENTRY}' merge-driver %O %A %B")
        code, said = self.lib('index_driver_configure', self.repo, os.path.join(self.base, 'none.py'))
        self.assertEqual(code, 1)
        self.assertIn('the index program is no file', said)

    def test_configure_quotes(self):
        """A program path holding a single quote stays one word for the shell git runs the driver with."""
        odd = os.path.join(self.base, "it's", 'index.py')
        os.makedirs(os.path.dirname(odd))
        with open(odd, 'w', encoding='utf-8') as handle:
            handle.write('import sys\nprint(sys.argv[1:])\n')
        self.assertEqual(self.lib('index_driver_configure', self.repo, odd)[0], 0)
        driver = git(self.repo, 'config', '--local', f'merge.{NAME}.driver')
        done = subprocess.run(['sh', '-c', driver.replace('%O %A %B', 'x y z')], capture_output=True, text=True,
                              check=False)  # fmt: skip
        self.assertEqual(done.stdout.strip(), "['merge-driver', 'x', 'y', 'z']")

    def test_real_merge(self):
        """A move of a request on one branch and a field of it set on another: git's text merge conflicts on those
        neighbouring lines; through the driver they merge cleanly, item by item and field by field."""
        self.branch_moving('start-a', 'a', 'doing')
        git(self.repo, 'switch', '-q', '-c', 'hold-a', 'developer')
        self.ok('set', 'request:a', 'ready=false')
        self.commit('chore(requests): hold a')
        git(self.repo, 'switch', '-q', 'developer')
        git(self.repo, 'merge', '-q', '--no-edit', 'start-a')
        plain = subprocess.run(['git', '-C', self.repo, 'merge', '--no-edit', 'hold-a'], capture_output=True,
                               text=True, check=False)  # fmt: skip
        self.assertNotEqual(plain.returncode, 0)
        git(self.repo, 'merge', '--abort')
        self.lib('index_driver_configure', self.repo, support.ENTRY)
        git(self.repo, 'merge', '-q', '--no-edit', 'hold-a')
        item = self.item('request:a')
        self.assertEqual((item['status'], item['ready']), ('doing', False))
        self.assertEqual(self.ok('check'), 'check: ok data\n')

    def test_require(self):
        """No driver: refused when a merged file changed on a side of the merge; passes when none did, or with the
        driver."""
        self.branch_moving('start-a', 'a', 'doing')
        code, said = self.lib('index_driver_require', self.repo, FIX, 'start-a')
        self.assertEqual((code, said), (1, f'refused: merge.{NAME}.driver is not configured: {FIX}'))
        git(self.repo, 'switch', '-q', '-c', 'docs', 'developer')
        self.write('docs.md', '# docs\n')
        self.commit('docs')
        git(self.repo, 'switch', '-q', 'developer')
        self.assertEqual(self.lib('index_driver_require', self.repo, FIX, 'docs')[0], 0)
        self.lib('index_driver_configure', self.repo, support.ENTRY)
        self.assertEqual(self.lib('index_driver_require', self.repo, FIX, 'start-a')[0], 0)

    def test_check_changed(self):
        """A changed index that checks: exit 0; a broken one: exit 1 naming it."""
        before = git(self.repo, 'rev-parse', 'HEAD')
        self.ok('move', 'request:a', 'doing')
        good = self.commit('start a')
        self.assertEqual(self.lib('index_check_changed', self.repo, support.ENTRY, before, good), (0, ''))
        self.write('data/requests/index.json', '{"items": 1}\n')
        bad = self.commit('broken')
        code, said = self.lib('index_check_changed', self.repo, support.ENTRY, good, bad)
        self.assertEqual(code, 1)
        self.assertIn('the index check of data/requests/index.json failed', said)


class NamedDriverTest(support.Case):
    """The functions given a driver name (--name): the name of the .gitattributes line of an earlier caller."""

    OTHER = 'acme-index'

    def setUp(self):
        """Two requests in to-do, their index merged by the driver named OTHER, committed."""
        super().setUp()
        self.write('.gitattributes', f'data/requests/index.json merge={self.OTHER}\n')
        self.seed('a', 'b', ready='true')

    lib = DriverLibTest.lib
    branch_moving = DriverLibTest.branch_moving

    def test_configure_named(self):
        """configure --name writes merge.<name>.* with %P after %O %A %B, and nothing under the default name."""
        self.assertEqual(self.lib('index_driver_configure', '--name', self.OTHER, self.repo, support.ENTRY), (0, ''))
        driver = git(self.repo, 'config', '--local', f'merge.{self.OTHER}.driver')
        self.assertEqual(driver, f"python3 -I -B '{support.ENTRY}' merge-driver %O %A %B %P")
        done = subprocess.run(['git', '-C', self.repo, 'config', '--local', f'merge.{NAME}.driver'],
                              capture_output=True, text=True, check=False)  # fmt: skip
        self.assertEqual(done.returncode, 1)

    def test_bad_name(self):
        """An empty name, or --name with no value: exit 2, a usage line, nothing configured."""
        code, said = self.lib('index_driver_configure', '--name', '', self.repo, support.ENTRY)
        self.assertEqual(code, 2)
        self.assertIn('usage: the driver name is empty', said)
        self.assertEqual(self.lib('index_driver_require', '--name')[0], 2)
        self.assertEqual(self.lib('index_check_changed', '--name', '', self.repo, support.ENTRY, 'HEAD', 'HEAD')[0], 2)

    def test_real_merge_named(self):
        """With .gitattributes naming OTHER: the default name does not merge it; the driver configured with that name
        does, git giving it %P."""
        self.branch_moving('start-a', 'a', 'doing')
        git(self.repo, 'switch', '-q', '-c', 'hold-a', 'developer')
        self.ok('set', 'request:a', 'ready=false')
        self.commit('chore(requests): hold a')
        git(self.repo, 'switch', '-q', 'developer')
        git(self.repo, 'merge', '-q', '--no-edit', 'start-a')
        self.lib('index_driver_configure', self.repo, support.ENTRY)
        plain = subprocess.run(['git', '-C', self.repo, 'merge', '--no-edit', 'hold-a'], capture_output=True,
                               text=True, check=False)  # fmt: skip
        self.assertNotEqual(plain.returncode, 0)
        git(self.repo, 'merge', '--abort')
        self.lib('index_driver_configure', '--name', self.OTHER, self.repo, support.ENTRY)
        git(self.repo, 'merge', '-q', '--no-edit', 'hold-a')
        item = self.item('request:a')
        self.assertEqual((item['status'], item['ready']), ('doing', False))
        self.assertEqual(self.ok('check'), 'check: ok data\n')

    def test_require_named(self):
        """require --name: refused naming the given driver while it is not configured, the default one configured
        or not; passes once it is."""
        self.branch_moving('start-a', 'a', 'doing')
        self.lib('index_driver_configure', self.repo, support.ENTRY)
        code, said = self.lib('index_driver_require', '--name', self.OTHER, self.repo, FIX, 'start-a')
        self.assertEqual((code, said), (1, f'refused: merge.{self.OTHER}.driver is not configured: {FIX}'))
        self.lib('index_driver_configure', '--name', self.OTHER, self.repo, support.ENTRY)
        self.assertEqual(self.lib('index_driver_require', '--name', self.OTHER, self.repo, FIX, 'start-a')[0], 0)

    def test_check_changed_named(self):
        """check_changed --name checks the index the given driver merges; the default name does not see it."""
        good = git(self.repo, 'rev-parse', 'HEAD')
        self.write('data/requests/index.json', '{"items": 1}\n')
        bad = self.commit('broken')
        self.assertEqual(self.lib('index_check_changed', self.repo, support.ENTRY, good, bad), (0, ''))
        code, said = self.lib('index_check_changed', '--name', self.OTHER, self.repo, support.ENTRY, good, bad)
        self.assertEqual(code, 1)
        self.assertIn('the index check of data/requests/index.json failed', said)


if __name__ == '__main__':
    unittest.main()
