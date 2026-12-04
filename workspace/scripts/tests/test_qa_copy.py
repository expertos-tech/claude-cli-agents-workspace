"""Unit tests of scripts/qa-copy.py, in-process so the coverage gate measures them, with git faked.

Every command the module runs goes through subprocess.run, replaced here by FakeRun: it answers the git commands from
the facts a test gives per folder, and keeps each configuration file a test writes as key=value lines. The copies are
real folders. The end-to-end scenarios with real git are scripts/tests/qa-copy/test-qa-copy.sh. The data is invented
(billing-api, acme).
"""

import contextlib
import fnmatch
import hashlib
import importlib.util
import io
import json
import os
import re
import shlex
import stat
import subprocess
import tempfile
import unittest
import urllib.parse
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location('qa_copy', SCRIPTS / 'qa-copy.py')
qc = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(qc)

SHA = 'a' * 40
BASE_SHA = 'b' * 40
DIFF = """diff --git a/web/cart.ts b/web/cart.ts
--- a/web/cart.ts
+++ b/web/cart.ts
@@ -2 +2 @@
-export const b = 2;
+export const b = 20;
@@ -3,0 +4,2 @@
+export const d = 4;
+++ e = 5;
@@ -9,2 +10,0 @@
-gone
-gone
diff --git a/web/old.ts b/web/old.ts
deleted file mode 100644
--- a/web/old.ts
+++ /dev/null
@@ -1 +0,0 @@
-export const gone = 1;
diff --git a/web/cart.test.ts b/web/cart.test.ts
--- a/web/cart.test.ts
+++ b/web/cart.test.ts
@@ -1,0 +2 @@
+test("b", () => {});
diff --git a/src/main/java/com/acme/Invoice.java b/src/main/java/com/acme/Invoice.java
--- a/src/main/java/com/acme/Invoice.java
+++ b/src/main/java/com/acme/Invoice.java
@@ -1,0 +2 @@
+  int total;
diff --git a/crate/src/lib.rs b/crate/src/lib.rs
--- a/crate/src/lib.rs
+++ b/crate/src/lib.rs
@@ -1,0 +2 @@
+pub fn g() {}
diff --git a/app/price.py b/app/price.py
--- a/app/price.py
+++ b/app/price.py
@@ bad header
@@ -2 +2 @@
-    return 1
+    return 2
"""

MONO_DIFF = """diff --git a/backend/src/acme_api/views.py b/backend/src/acme_api/views.py
--- a/backend/src/acme_api/views.py
+++ b/backend/src/acme_api/views.py
@@ -2 +2 @@
-    return 1
+    return 2
diff --git a/backend/src/main/java/com/acme/Api.java b/backend/src/main/java/com/acme/Api.java
--- a/backend/src/main/java/com/acme/Api.java
+++ b/backend/src/main/java/com/acme/Api.java
@@ -2 +2 @@
-  int a() { return 1; }
+  int a() { return 10; }
diff --git a/backend/crate/src/lib.rs b/backend/crate/src/lib.rs
--- a/backend/crate/src/lib.rs
+++ b/backend/crate/src/lib.rs
@@ -1,0 +2 @@
+pub fn g() {}
diff --git a/frontend/src/a.ts b/frontend/src/a.ts
--- a/frontend/src/a.ts
+++ b/frontend/src/a.ts
@@ -2 +2 @@
-export const b = 2;
+export const b = 20;
diff --git a/backend2/z.ts b/backend2/z.ts
--- a/backend2/z.ts
+++ b/backend2/z.ts
@@ -1 +1 @@
-export const z = 1;
+export const z = 2;
"""

PY_SOURCE = '''"""Prices."""
RATE = 1


def price(amount):
    def inner(x):
        return x * RATE
    return inner(amount)


class Cart:
    TAX = 2

    def total(self):
        return 1

    @property
    async def refresh(self):
        return 2

    class Inner:
        def deep(self):
            return 3


def untouched():
    return 4
'''
JAVA_SOURCE = """package com.acme.billing;

import java.util.List;

/** A ledger { with a brace in a comment. */
public class Ledger {
    private int total = 0;
    private String s = "}{";
    private char c = '{';

    public Ledger() {
        this.total = 0;
    }

    public Ledger(int total) {
        this.total = total;
    }

    @Override
    public String toString() {
        return "Ledger{" + total + "}";
    }

    @SuppressWarnings("unchecked") public <T> List<T> add(int amount) {
        total += amount;
        return null;
    }

    int unchanged() { return 1; }

    static { System.out.println("x"); }

    Runnable r = new Runnable() { public void run() {} };

    enum Kind { A, B("b") { void m() {} }; Kind() {} Kind(String s) {} void k() {} }

    record Point(int x) { Point { } int twice() { return 2 * x; } }

    static class Line {
        int add(int x) { return x; } void a$b() {}
    }
}
"""
KOTLIN_SOURCE = """package com.acme.billing

class Rate(val base: Int) {
    constructor() : this(1)

    fun apply(x: Int): Int {
        val s = "}${ if (x > 0) "{" else "}" }"
        return x * base
    }

    fun twice(x: Int) =
        x * 2 * base

    override fun toString() = "Rate($base)"

    val value: Int
        get() = base

    fun anon(): Runnable =
        object : Runnable {
            override fun run() {}
        }

    @JvmStatic
    fun <T> List<T>.ext(): Int = size

    init {
        println("i")
    }

    companion object {
        fun zero() = Rate(0)
    }
}

fun top() = 1
fun interface Op { fun op(): Int }
fun `odd name`() = 2
"""
JAVA_METHODS = [
    ('<init>', 11, 13), ('<init>', 15, 17), ('toString', 19, 22), ('add', 24, 27), ('unchanged', 29, 29),
    ('<init>', 35, 35), ('<init>', 35, 35), ('k', 35, 35), ('twice', 37, 37), ('add', 40, 40), ('a$b', 40, 40),
]  # fmt: skip
KOTLIN_METHODS = [
    ('<init>', 4, 4), ('apply', 6, 9), ('twice', 11, 12), ('toString', 14, 14), ('anon', 19, 22), ('ext', 24, 25),
    ('zero', 32, 32), ('top', 36, 36), ('op', 37, 37), ('`odd name`', 38, 38),
]  # fmt: skip
LEDGER = 'src/main/java/com/acme/billing/Ledger.java'
RATE = 'src/main/kotlin/com/acme/billing/Rate.kt'


class FakeRun:
    """Stands for subprocess.run: answers git from per-folder facts and key=value configuration files."""

    def __init__(self):
        """No facts: every git command fails."""
        self.answers = {}
        self.filters = ''
        self.calls = []
        self.fail_config = set()
        self.raise_for = None
        self.overrides = {}

    def answer(self, folder, args, out, code=0):
        """Sets what git answers for args run with -C folder."""
        self.answers[(folder, tuple(args))] = (code, out)

    @staticmethod
    def read(path):
        """The key=value lines of a fake configuration file, as a dict."""
        try:
            with open(path, encoding='utf-8') as handle:
                return dict(line.split('=', 1) for line in handle.read().splitlines() if '=' in line)
        except OSError:
            return {}

    @staticmethod
    def write(path, values):
        """Writes a fake configuration file."""
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(''.join(f'{k}={v}\n' for k, v in values.items()))

    def config(self, path, ops):
        """Runs git config --file on a fake configuration file."""
        values = self.read(path)
        if ops[0] in self.fail_config:
            return 1, ''
        if ops[:2] == ['--name-only', '--get-regexp']:
            found = [k for k in values if re.search(ops[2], k)]
            return (0, ''.join(k + '\n' for k in found)) if found else (1, '')
        if ops[0] == '--remove-section':
            self.write(path, {k: v for k, v in values.items() if k.rsplit('.', 1)[0] != ops[1]})
            return 0, ''
        if ops[0] == '--replace-all':
            values[ops[1]] = ops[2]
            self.write(path, values)
            return 0, ''
        if ops[0] == '--get':
            return (0, values[ops[1]] + '\n') if ops[1] in values else (1, '')
        return 1, ''

    def __call__(self, argv, **_kwargs):
        """Answers one command."""
        self.calls.append(argv)
        if self.raise_for and self.raise_for in argv:
            raise OSError('cannot start')
        folder, gitdir, i = None, None, 1
        while i < len(argv):
            if argv[i] in ('-c', '-C'):
                folder = argv[i + 1] if argv[i] == '-C' else folder
                i += 2
            elif argv[i] == '--no-optional-locks':
                i += 1
            elif argv[i].startswith('--git-dir='):
                gitdir = argv[i][len('--git-dir=') :]
                i += 1
            else:
                break
        rest = list(argv[i:])
        code, out = 1, ''
        if gitdir and tuple(rest) in self.overrides:
            code, out = self.overrides[tuple(rest)]
        elif rest[:2] == ['config', '--file']:
            code, out = self.config(rest[2], rest[3:])
        elif gitdir and rest == ['remote']:
            values = self.read(os.path.join(gitdir, 'config'))
            names = sorted({k.split('.')[1] for k in values if k.startswith('remote.') and k.count('.') >= 2})
            code, out = 0, ''.join(n + '\n' for n in names)
        elif gitdir and rest[:2] == ['config', '--get']:
            code, out = self.config(os.path.join(gitdir, 'config'), rest[1:])
        elif rest[:3] == ['config', '--name-only', '--get-regexp']:
            code, out = (0, self.filters) if self.filters else (1, '')
        elif (folder, tuple(rest)) in self.answers:
            code, out = self.answers[(folder, tuple(rest))]
            if callable(out):
                code, out = out()
        return subprocess.CompletedProcess(argv, code, out, '')


class Base(unittest.TestCase):
    """A throwaway workspace root and a clone folder, with git faked."""

    def setUp(self):
        """Creates the root, the clone and the fake."""
        self.tmp = tempfile.TemporaryDirectory()
        base = os.path.realpath(self.tmp.name)
        self.root = os.path.join(base, 'ws')
        self.clone = os.path.join(base, 'billing-api')
        os.makedirs(os.path.join(self.root, 'tmp'))
        os.makedirs(os.path.join(self.clone, '.git', 'hooks'))
        self.fake = FakeRun()
        patcher = mock.patch.object(qc.subprocess, 'run', self.fake)
        patcher.start()
        self.addCleanup(patcher.stop)
        qc.FILTERS.clear()

    def tearDown(self):
        """Removes the folders, read-only ones included."""
        for folder, dirs, _files in os.walk(self.tmp.name):
            for name in dirs:
                if not os.path.islink(os.path.join(folder, name)):
                    os.chmod(os.path.join(folder, name), stat.S_IRWXU)
        self.tmp.cleanup()

    def write(self, base, rel, text):
        """Writes a file, creating its folders."""
        path = os.path.join(base, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(text)
        return path

    def main(self, *argv):
        """Runs main from the root; returns (code, stdout, stderr)."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), contextlib.chdir(self.root):
            code = qc.main(list(argv), root=self.root)
        return code, out.getvalue(), err.getvalue()

    def top(self, folder, path=None):
        """Makes git answer folder as the top of its work tree."""
        self.fake.answer(folder, ['rev-parse', '--show-toplevel'], (path or folder) + '\n')


class PureTest(unittest.TestCase):
    """The parts with no git and no folder."""

    def test_unquote(self):
        """A C-quoted path is decoded; a plain one is kept."""
        self.assertEqual(qc.unquote('b/web/cart.ts'), 'b/web/cart.ts')
        self.assertEqual(qc.unquote('"b/sp\\303\\251cial \\"x\\"\\t.ts"'), 'b/spécial "x"\t.ts')
        self.assertEqual(qc.unquote('"b/a\\qb\\"'), 'b/aqb\\')
        self.assertEqual(qc.unquote('"'), '"')

    def test_parse_diff(self):
        """Ranges of added lines; deleted files out; a deletion-only hunk and a bad header give none."""
        changes = qc.parse_diff(DIFF)
        self.assertEqual(changes['web/cart.ts'], [(2, 2), (4, 5)])
        self.assertNotIn('web/old.ts', changes)
        self.assertEqual(changes['app/price.py'], [(2, 2)])
        self.assertEqual(changes['crate/src/lib.rs'], [(2, 2)])
        self.assertEqual(qc.parse_diff('+++ c/x\n@@ -1 +1 @@\n-a\n+b\n'), {})

    def test_is_test(self):
        """Test files by name and by folder."""
        for path in ('a.test.ts', 'b/c.spec.js', 'x_test.go', 'test_a.py', 'a_test.py', 'web/__tests__/h.ts',
                     'test/a.js', 'pkg/tests/a.rs', 'src/test/java/A.java'):  # fmt: skip
            self.assertTrue(qc.is_test(path), path)
        for path in ('web/cart.ts', 'testing/a.py', 'contest.py', 'test_a.txt'):
            self.assertFalse(qc.is_test(path), path)

    def test_merged(self):
        """Overlapping and adjacent ranges merge."""
        self.assertEqual(qc.merged([(5, 6), (1, 2), (3, 3), (10, 12), (11, 11)]), [(1, 3), (5, 6), (10, 12)])

    def test_pit_class(self):
        """The class name from the folder layout."""
        self.assertEqual(qc.pit_class('src/main/java/com/acme/Invoice.java'), 'com.acme.Invoice')
        self.assertEqual(qc.pit_class('billing/src/main/kotlin/com/acme/Tax.kt'), 'com.acme.Tax')
        self.assertIsNone(qc.pit_class('lib/Invoice.java'))

    def test_in_scope_and_arguments(self):
        """Each tool's argument from the same diff."""
        changes = qc.parse_diff(DIFF)
        changes['lib/Other.java'] = [(1, 1)]
        self.assertEqual(
            qc.tool_argument('stryker', qc.in_scope(changes, 'stryker'), BASE_SHA),
            '--mutate web/cart.ts:2-2,web/cart.ts:4-5',
        )
        with contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(
                qc.tool_argument('pit', qc.in_scope(changes, 'pit'), BASE_SHA), '-DtargetClasses=com.acme.Invoice'
            )
        self.assertIn('no method is excluded', err.getvalue())
        modules = qc.in_scope(changes, 'mutmut-modules')
        self.assertEqual(qc.tool_argument('mutmut-modules', modules, BASE_SHA), 'app/price.py')
        self.assertEqual(qc.tool_argument('stryker-net', {'a.cs': []}, BASE_SHA), f'--since:{BASE_SHA}')
        self.assertEqual(qc.tool_argument('gremlins', {'a.go': []}, BASE_SHA), f'--diff {BASE_SHA}')
        self.assertEqual(qc.tool_argument('cargo-mutants', {'a.rs': []}, BASE_SHA), '--in-diff .qa-in-diff.patch')
        files = qc.in_scope(changes, 'files')
        self.assertEqual(
            list(files), ['app/price.py', 'crate/src/lib.rs', 'lib/Other.java', 'src/main/java/com/acme/Invoice.java',
                          'web/cart.ts']
        )  # fmt: skip
        self.assertEqual(qc.in_scope(changes, 'gremlins'), {})

    def test_within_and_shown(self):
        """Path containment and the printed form."""
        self.assertTrue(qc.within('/a/b', '/a'))
        self.assertTrue(qc.within('/a', '/a'))
        self.assertFalse(qc.within('/ab', '/a'))
        self.assertEqual(qc.shown('/nowhere', '/elsewhere/x'), '/elsewhere/x')

    def test_path_rewriter(self):
        """A whole path and its file:// URL form are rewritten; a longer name that only starts with it is kept."""
        fix = qc.path_rewriter([('/x/a b', '/q/c d'), ('/x/link', '/q/c d')])
        self.assertEqual(
            fix(b'file:///x/a%20b/src "/x/a b" /x/a b/bin:/x/a b\n/x/a b-2 /x/a b.old /x/link/lib /x/linked'),
            b'file:///q/c%20d/src "/q/c d" /q/c d/bin:/q/c d\n/x/a b-2 /x/a b.old /q/c d/lib /x/linked',
        )

    def test_named_and_porcelain(self):
        """Entry names and status parsing."""
        self.assertEqual(qc.named('HEAD ref'), 'HEAD')
        self.assertEqual(qc.named('config'), '.git/config')
        self.assertEqual(qc.named('status:web/a.ts'), 'web/a.ts')
        self.assertEqual(qc.porcelain(' M a.ts\0?? dir/\0'), [(' M', 'a.ts'), ('??', 'dir')])


class RunTest(Base):
    """run and the filters, through the fake subprocess.run."""

    def test_run_and_filters(self):
        """A command that cannot start is 127; the filters of a repository are emptied."""
        self.fake.raise_for = 'boom'
        self.assertEqual(qc.run(['boom']).returncode, 127)
        self.fake.filters = 'filter.lfs.clean\nfilter.lfs.smudge\n'
        options = qc.filter_options(self.clone)
        self.assertIn('filter.lfs.process=', options)
        self.assertIs(qc.filter_options(self.clone), options)
        with mock.patch.dict(os.environ, {'GIT_DIR': '/elsewhere'}):
            qc.run(['git', 'status'])
        self.assertEqual(self.fake.calls[-1], ['git', 'status'])


class CopyTest(Base):
    """copy, with the clone a real folder and git faked."""

    def clone_files(self):
        """The clone's files: a config with a remote, a source, a link into it and one out of it, a submodule."""
        self.write(self.clone, '.git/config', 'remote.origin.url=../remote.git\nremote.pushdefault=origin\n')
        self.write(self.clone, '.git/HEAD', 'ref: refs/heads/main\n')
        self.write(self.clone, '.git/objects/info/alternates', '../../shared/objects\n/abs/objects\n\n')
        module = os.path.join(self.clone, '.git', 'modules', 'ledger')
        self.write(module, 'HEAD', SHA)
        self.write(module, 'config', f'remote.origin.url=x\ncore.worktree={self.clone}/ledger\n')
        os.makedirs(os.path.join(module, 'modules', 'inner'))
        self.write(module, 'modules/inner/HEAD', SHA)
        self.write(module, 'modules/inner/config', 'core.worktree=../../../../ledger/inner\n')
        self.write(self.clone, 'ledger/.git', f'gitdir: {module}\n')
        self.write(self.clone, 'other/.git', 'gitdir: ../.git/modules/other\n')
        self.write(self.clone, 'web/cart.ts', 'export const a = 1;\n')
        self.write(self.clone, 'node_modules/left-pad/index.js', '1')
        os.symlink(os.path.join(self.clone, 'web', 'cart.ts'), os.path.join(self.clone, 'link.ts'))
        os.symlink('/usr', os.path.join(self.clone, 'usr-link'))
        os.symlink('web/cart.ts', os.path.join(self.clone, 'rel-link.ts'))
        os.mkfifo(os.path.join(self.clone, 'pipe'))
        self.top(self.clone)

    def test_copy_isolates_and_prints_the_relative_path(self):
        """The copy is whole, without remotes, hooks off, links and gitdirs pointed at it; the clone unchanged."""
        self.clone_files()
        before = sorted(os.listdir(self.clone))
        code, out, err = self.main('copy', self.clone)
        self.assertEqual(code, 0, err)
        self.assertRegex(out, r'^copy: tmp/qa/\d{8}-\d{6}-billing-api\n$')
        self.assertIn('skipped: tmp/qa/', err)
        dest = os.path.join(self.root, out.split(': ', 1)[1].strip())
        config = FakeRun.read(os.path.join(dest, '.git', 'config'))
        self.assertNotIn('remote.origin.url', config)
        self.assertNotIn('remote.pushdefault', config)
        self.assertEqual(config['core.hooksPath'], os.path.join(dest, '.git', 'qa-no-hooks'))
        self.assertEqual(config['protocol.ext.allow'], 'never')
        module = FakeRun.read(os.path.join(dest, '.git', 'modules', 'ledger', 'config'))
        self.assertEqual(module['core.worktree'], os.path.join(dest, 'ledger'))
        self.assertIn('core.hooksPath', FakeRun.read(os.path.join(dest, '.git/modules/ledger/modules/inner/config')))
        self.assertEqual(os.readlink(os.path.join(dest, 'link.ts')), os.path.join(dest, 'web', 'cart.ts'))
        self.assertEqual(os.readlink(os.path.join(dest, 'usr-link')), '/usr')
        self.assertEqual(os.readlink(os.path.join(dest, 'rel-link.ts')), 'web/cart.ts')
        self.assertFalse(os.path.lexists(os.path.join(dest, 'pipe')))
        with open(os.path.join(dest, 'ledger', '.git'), encoding='utf-8') as handle:
            self.assertEqual(handle.read(), f'gitdir: {dest}/.git/modules/ledger\n')
        with open(os.path.join(dest, 'other', '.git'), encoding='utf-8') as handle:
            self.assertEqual(handle.read(), 'gitdir: ../.git/modules/other\n')
        with open(os.path.join(dest, '.git', 'objects', 'info', 'alternates'), encoding='utf-8') as handle:
            lines = handle.read().splitlines()
        self.assertEqual(lines[0], os.path.join(self.clone, 'shared', 'objects'))
        self.assertEqual(lines[1:], ['/abs/objects', ''])
        self.assertTrue(os.path.isfile(os.path.join(dest, 'node_modules', 'left-pad', 'index.js')))
        self.assertEqual(sorted(os.listdir(self.clone)), before)
        self.assertIn('remote.origin.url', FakeRun.read(os.path.join(self.clone, '.git', 'config')))
        code, out, _ = self.main('copy', self.clone)
        self.assertEqual(code, 0)

    def venv_files(self):
        """A virtualenv in the clone naming it, and path files outside it; returns the clone's sibling path."""
        sibling = self.clone + '-2'
        venv = f'{self.clone}/.venv'
        self.write(self.clone, '.venv/pyvenv.cfg', f'home = /usr/bin\ncommand = /usr/bin/python3 -m venv {venv}\n')
        self.write(self.clone, '.venv/bin/activate', f'VIRTUAL_ENV={self.clone}/.venv\nOTHER={sibling}/.venv\n')
        self.write(self.clone, '.venv/bin/pip', f'#!{self.clone}/.venv/bin/python3\n')
        os.chmod(os.path.join(self.clone, '.venv/bin/pip'), 0o555)
        with open(os.path.join(self.clone, '.venv/bin/blob'), 'wb') as handle:
            handle.write(b'\0' + self.clone.encode())
        self.write(self.clone, '.venv/lib/plain.txt', 'nothing to fix\n')
        os.symlink('/usr/bin/python3', os.path.join(self.clone, '.venv/bin/python3'))
        self.write(self.clone, 'tools/site/legacy.pth', f'{self.clone}/app\n')
        self.write(self.clone, 'tools/site/billing.egg-link', f'{self.clone}/app\n.\n')
        self.write(self.clone, 'tools/site/x.dist-info/direct_url.json', f'{{"url": "file://{self.clone}"}}\n')
        self.write(self.clone, 'tools/notes.txt', f'{self.clone}\n')
        return sibling

    def test_copy_points_a_virtualenv_and_path_files_at_the_copy(self):
        """Text files of a venv and the path files name the copy; binaries, links, other files and siblings stay."""
        self.clone_files()
        sibling = self.venv_files()
        alias = os.path.join(os.path.dirname(self.clone), 'alias')
        os.symlink(self.clone, alias)
        self.write(self.clone, '.venv/bin/activate.fish', f'set -gx VIRTUAL_ENV {alias}/.venv\n')
        code, out, err = self.main('copy', alias)
        self.assertEqual(code, 0, err)
        dest = os.path.join(self.root, out.split(': ', 1)[1].strip())

        def read(rel):
            """A file of the copy as text."""
            with open(os.path.join(dest, rel), encoding='utf-8', errors='replace') as handle:
                return handle.read()

        self.assertIn(f'-m venv {dest}/.venv', read('.venv/pyvenv.cfg'))
        self.assertEqual(read('.venv/bin/activate'), f'VIRTUAL_ENV={dest}/.venv\nOTHER={sibling}/.venv\n')
        self.assertEqual(read('.venv/bin/activate.fish'), f'set -gx VIRTUAL_ENV {dest}/.venv\n')
        self.assertEqual(read('.venv/bin/pip'), f'#!{dest}/.venv/bin/python3\n')
        self.assertEqual(stat.S_IMODE(os.stat(os.path.join(dest, '.venv/bin/pip')).st_mode), 0o555)
        self.assertIn(self.clone, read('.venv/bin/blob'))
        self.assertEqual(read('.venv/lib/plain.txt'), 'nothing to fix\n')
        self.assertEqual(os.readlink(os.path.join(dest, '.venv/bin/python3')), '/usr/bin/python3')
        self.assertEqual(read('tools/site/legacy.pth'), f'{dest}/app\n')
        self.assertEqual(read('tools/site/billing.egg-link'), f'{dest}/app\n.\n')
        self.assertEqual(read('tools/site/x.dist-info/direct_url.json'), f'{{"url": "file://{dest}"}}\n')
        self.assertEqual(read('tools/notes.txt'), f'{self.clone}\n')
        with open(os.path.join(self.clone, '.venv/bin/activate'), encoding='utf-8') as handle:
            self.assertIn(f'VIRTUAL_ENV={self.clone}/.venv', handle.read())

    def copied(self, *argv):
        """Runs copy; returns (dest, stderr) and a reader of the copy's files as text."""
        code, out, err = self.main('copy', *argv)
        self.assertEqual(code, 0, err)
        dest = os.path.join(self.root, out.split(': ', 1)[1].strip())

        def read(rel):
            """A file of the copy as text."""
            with open(os.path.join(dest, rel), encoding='utf-8', errors='replace') as handle:
                return handle.read()

        return dest, err, read

    def test_copy_rewrites_paths_that_reach_the_clone_through_a_link(self):
        """A path naming the clone through a link not given (an alias of it, of its parent, a file:// URL) is
        rewritten, even when its last part is a link out of the clone; paths elsewhere or missing are kept."""
        self.clone_files()
        base = os.path.dirname(self.clone)
        alias, parent = os.path.join(base, 'my alias'), os.path.join(base, 'parent-alias')
        os.symlink(self.clone, alias)
        os.symlink(base, parent)
        outside = self.write(base, 'outside/python3', '')
        self.write(base, 'billing-api-2/x', '')
        self.write(self.clone, '.venv/pyvenv.cfg', f'command = /usr/bin/python3 -m venv {parent}/billing-api/.venv\n')
        self.write(self.clone, '.venv/bin/pip', f'#!{parent}/billing-api/.venv/bin/python3\n')
        os.symlink(outside, os.path.join(self.clone, '.venv', 'bin', 'python3'))
        lines = (f'A={parent}/billing-api/.venv/new', f'B={parent}/billing-api-2/x', 'C=/nowhere/at/all',
                 f'D={outside}', f'E={parent}/billing-api', f'F={parent}/billing-api-3', 'G=//', 'H=a/b',
                 'I=/usr/bin/env python3', f'J={parent}/billing-api/a b c')  # fmt: skip
        self.write(self.clone, '.venv/bin/activate', '\n'.join(lines) + '\n')
        url = urllib.parse.quote(alias)
        self.write(self.clone, 'tools/x.dist-info/direct_url.json', f'{{"url": "file://{url}/app"}}\n')
        self.write(self.clone, 'tools/alias.pth', f'{alias}/app\n')
        dest, _err, read = self.copied(self.clone)
        self.assertEqual(read('.venv/bin/pip'), f'#!{dest}/.venv/bin/python3\n')
        self.assertEqual(read('.venv/pyvenv.cfg'), f'command = /usr/bin/python3 -m venv {dest}/.venv\n')
        self.assertEqual(
            read('.venv/bin/activate').splitlines(),
            [f'A={dest}/.venv/new', lines[1], lines[2], lines[3], f'E={dest}', *lines[5:9], f'J={dest}/a b c'],
        )
        self.assertEqual(
            read('tools/x.dist-info/direct_url.json'), f'{{"url": "file://{urllib.parse.quote(dest)}/app"}}\n'
        )
        self.assertEqual(read('tools/alias.pth'), f'{dest}/app\n')
        with open(os.path.join(self.clone, '.venv/bin/pip'), encoding='utf-8') as handle:
            self.assertEqual(handle.read(), f'#!{parent}/billing-api/.venv/bin/python3\n')

    def test_link_resolver_url_and_bytes(self):
        """The file:// form is decoded and encoded again; a name with non-ASCII bytes is one path."""
        alias = os.path.join(os.path.dirname(self.clone), 'ãlias')
        os.symlink(self.clone, alias)
        fix = qc.link_resolver(self.clone, '/copy dir')
        data = f'file://{urllib.parse.quote(alias)}/x {alias}/y {alias}é'.encode()
        self.assertEqual(fix(data), f'file:///copy%20dir/x /copy dir/y {alias}é'.encode())

    def test_copy_points_a_conda_env_at_the_copy(self):
        """A conda env's text files name the copy, its binaries are kept with one note per env, its __pycache__
        stays; a conda-meta that is a file makes no env."""
        self.clone_files()
        env = 'envs/tools'
        self.write(self.clone, f'{env}/conda-meta/history', f'# cmd: conda create -p {self.clone}/{env}\n')
        self.write(self.clone, f'{env}/bin/tool', f'#!{self.clone}/{env}/bin/python\n')
        with open(os.path.join(self.clone, env, 'bin', 'libtool.so'), 'wb') as handle:
            handle.write(b'\0' + self.clone.encode())
        self.write(self.clone, f'{env}/lib/__pycache__/m.cpython-312.pyc', 'kept')
        self.write(self.clone, 'other/conda-meta', 'a file')
        self.write(self.clone, 'other/bin/x', f'{self.clone}\n')
        dest, err, read = self.copied(self.clone)
        shown = os.path.relpath(dest, self.root)
        self.assertEqual(err.count('note: '), 1)
        self.assertIn(f"note: {shown}/{env} is a conda env: its binary files that hold the clone's path", err)
        self.assertIn('verify <clone> <digest> catches any write back into the clone', err)
        self.assertEqual(read(f'{env}/conda-meta/history'), f'# cmd: conda create -p {dest}/{env}\n')
        self.assertEqual(read(f'{env}/bin/tool'), f'#!{dest}/{env}/bin/python\n')
        self.assertIn(self.clone, read(f'{env}/bin/libtool.so'))
        self.assertEqual(read(f'{env}/lib/__pycache__/m.cpython-312.pyc'), 'kept')
        self.assertEqual(read('other/bin/x'), f'{self.clone}\n')

    def test_copy_leaves_out_pycache_outside_environments(self):
        """No __pycache__ folder or link outside a venv or conda env reaches the copy; a file of that name and the
        venv's own stay; the clone keeps its own."""
        self.clone_files()
        self.write(self.clone, 'app/__pycache__/price.cpython-312.pyc', 'stale')
        self.write(self.clone, 'app/sub/__pycache__/x.pyc', 'stale')
        os.makedirs(os.path.join(self.clone, 'linked'))
        os.symlink(os.path.join(self.clone, 'app'), os.path.join(self.clone, 'linked', '__pycache__'))
        self.write(self.clone, 'notes/__pycache__', 'a file')
        self.write(self.clone, '.venv/pyvenv.cfg', 'home = /usr/bin\n')
        self.write(self.clone, '.venv/__pycache__/top.pyc', 'kept')
        self.write(self.clone, '.venv/lib/site/__pycache__/m.pyc', 'kept')
        dest, _err, read = self.copied(self.clone)
        for rel in ('app/__pycache__', 'app/sub/__pycache__', 'linked/__pycache__'):
            self.assertFalse(os.path.lexists(os.path.join(dest, rel)), rel)
        self.assertTrue(os.path.isfile(os.path.join(dest, 'app', 'sub', '..', '..', 'web', 'cart.ts')))
        self.assertEqual(read('notes/__pycache__'), 'a file')
        self.assertEqual(read('.venv/__pycache__/top.pyc'), 'kept')
        self.assertEqual(read('.venv/lib/site/__pycache__/m.pyc'), 'kept')
        self.assertTrue(os.path.isfile(os.path.join(self.clone, 'app', '__pycache__', 'price.cpython-312.pyc')))

    def test_mark_env_ignores_what_it_cannot_stat(self):
        """A pyvenv.cfg gone between the listing and its lstat makes no env."""
        collector = qc.Collector(self.clone, '/dest')
        collector.mark_env(self.clone, ['pyvenv.cfg', 'conda-meta'])
        self.assertEqual((collector.envs, collector.roots), ([], []))

    def test_copy_name_from_the_environment(self):
        """AIWP_QA_COPY_NOW names the copy; any other form than yyyymmdd-hhmmss is refused before any copy."""
        self.clone_files()
        with mock.patch.dict(os.environ, {qc.NOW_VARIABLE: '20261202-101500'}):
            self.assertEqual(self.main('copy', self.clone)[1], 'copy: tmp/qa/20261202-101500-billing-api\n')
            self.assertEqual(self.main('copy', self.clone)[1], 'copy: tmp/qa/20261202-101500-billing-api-2\n')
        for bad in ('2026-12-02', '', '20261202-101500\n'):
            with mock.patch.dict(os.environ, {qc.NOW_VARIABLE: bad}):
                code, _, err = self.main('copy', self.clone)
            self.assertEqual((code, 'AIWP_QA_COPY_NOW must be' in err), (2, True), bad)
        self.assertEqual(len(os.listdir(os.path.join(self.root, 'tmp', 'qa'))), 2)

    def test_copy_name_suffix(self):
        """A taken name gets -2, then -3; an odd folder name is made safe."""
        qa = os.path.join(self.root, 'tmp', 'qa')
        with mock.patch.object(qc.os.path, 'lexists', side_effect=[True, True, False]):
            self.assertTrue(qc.copy_name(qa, '/x/billing-api').endswith('-billing-api-3'))
        self.assertTrue(qc.copy_name(qa, '/x/.a b').endswith('-a-b'))
        self.assertTrue(qc.copy_name(qa, '/x/...').endswith('-clone'))

    def test_copy_refusals(self):
        """Not a folder, not a work tree, not its top, a .git file, a clone holding tmp/qa."""
        code, _, err = self.main('copy', os.path.join(self.clone, 'missing'))
        self.assertEqual((code, 'not a folder' in err), (2, True))
        code, _, err = self.main('copy', self.clone)
        self.assertEqual((code, 'not a git work tree' in err), (2, True))
        sub = os.path.join(self.clone, 'web')
        os.makedirs(sub)
        self.top(sub, self.clone)
        code, _, err = self.main('copy', sub)
        self.assertEqual((code, 'not the top folder' in err), (2, True))
        linked = os.path.join(os.path.dirname(self.clone), 'linked')
        self.write(linked, '.git', 'gitdir: x\n')
        self.top(linked)
        code, _, err = self.main('copy', linked)
        self.assertEqual((code, '.git is a file' in err), (2, True))
        outer = os.path.dirname(self.root)
        self.top(outer)
        os.makedirs(os.path.join(outer, '.git'), exist_ok=True)
        code, _, err = self.main('copy', outer)
        self.assertEqual((code, 'holds tmp/qa/' in err), (2, True))
        self.assertFalse(os.path.exists(os.path.join(self.root, 'tmp', 'qa')))

    def test_copy_failures_keep_nothing(self):
        """A remote that stays, a setting that does not take, a config that cannot change: nothing kept, exit 1."""
        self.clone_files()
        qa = os.path.join(self.root, 'tmp', 'qa')
        self.fake.overrides = {('remote',): (0, 'origin\n')}
        code, _, err = self.main('copy', self.clone)
        self.assertEqual((code, 'a remote is still configured' in err), (1, True))
        self.assertEqual(os.listdir(qa), [])
        self.fake.overrides = {('config', '--get', 'core.hooksPath'): (0, '/elsewhere\n')}
        code, _, err = self.main('copy', self.clone)
        self.assertEqual((code, 'core.hooksPath' in err), (1, True))
        self.fake.overrides = {}
        for op in ('--remove-section', '--replace-all'):
            self.fake.fail_config = {op}
            code, _, err = self.main('copy', self.clone)
            self.assertEqual((code, 'could not' in err), (1, True))
        self.assertEqual(os.listdir(qa), [])

    def test_collector_skips_what_it_cannot_stat(self):
        """An entry gone between the listing and its lstat is left to copytree."""
        collector = qc.Collector(self.clone, '/dest')
        with mock.patch.object(qc.os, 'lstat', side_effect=OSError('gone')):
            self.assertEqual(collector(self.clone, ['x']), [])

    def test_delete_read_only_tree(self):
        """A read-only tree is deleted; a link is removed, its target kept."""
        target = self.write(self.clone, 'keep.txt', 'k')
        tree = os.path.join(self.root, 'tmp', 'tree')
        self.write(tree, 'a/b.txt', 'x')
        os.symlink(target, os.path.join(tree, 'a', 'link'))
        os.chmod(os.path.join(tree, 'a'), 0o555)
        qc.delete(tree)
        self.assertFalse(os.path.exists(tree))
        self.assertTrue(os.path.exists(target))
        with mock.patch.object(qc.os, 'chmod', side_effect=NotImplementedError):
            removed = []
            qc.writable(removed.append, '/x/y', None)
        self.assertEqual(removed, ['/x/y'])

    def test_repoint_gitfile_keeps_others(self):
        """A .git file with a relative gitdir or another form is left as it is."""
        path = self.write(self.clone, 'odd/.git', 'something else\n')
        qc.repoint_gitfile(path, self.clone, '/dest')
        with open(path, encoding='utf-8') as handle:
            self.assertEqual(handle.read(), 'something else\n')


class ScopeTest(Base):
    """scope, on a copy folder with git faked."""

    def setUp(self):
        """A copy folder under tmp/qa with its git answers."""
        super().setUp()
        self.copy = os.path.join(self.root, 'tmp', 'qa', '20261202-101500-billing-api')
        os.makedirs(self.copy)
        self.top(self.copy)
        self.fake.answer(
            self.copy, ['rev-parse', '--verify', '--quiet', '--end-of-options', 'origin/main^{commit}'], SHA
        )
        self.fake.answer(self.copy, ['merge-base', SHA, 'HEAD'], BASE_SHA + '\n')
        self.fake.answer(self.copy, ['diff', '--unified=0', *qc.DIFF_OPTIONS, BASE_SHA, '--'], DIFF)

    def scope(self, tool, base='origin/main', copy='tmp/qa/20261202-101500-billing-api'):
        """Runs scope."""
        return self.main('scope', copy, '--base', base, '--tool', tool)

    def test_tools(self):
        """Each tool prints its argument; cargo-mutants writes the patch in the copy."""
        self.assertEqual(self.scope('stryker')[:2], (0, '--mutate web/cart.ts:2-2,web/cart.ts:4-5\n'))
        self.assertEqual(self.scope('pit')[:2], (0, '-DtargetClasses=com.acme.Invoice\n'))
        self.assertEqual(self.scope('mutmut-modules')[:2], (0, 'app/price.py\n'))
        patch_args = ['diff', *qc.DIFF_OPTIONS, BASE_SHA, '--', ':(literal)crate/src/lib.rs']
        self.fake.answer(self.copy, patch_args, '+++ b/crate/src/lib.rs\n')
        self.assertEqual(self.scope('cargo-mutants')[:2], (0, '--in-diff .qa-in-diff.patch\n'))
        with open(os.path.join(self.copy, '.qa-in-diff.patch'), encoding='utf-8') as handle:
            self.assertEqual(handle.read(), '+++ b/crate/src/lib.rs\n')
        self.fake.answer(self.copy, patch_args, '', code=1)
        self.assertEqual(self.scope('cargo-mutants')[0], 1)
        self.assertEqual(self.scope('gremlins')[:2], (4, ''))

    def test_mutmut_and_pit_read_the_copy(self):
        """mutmut names the changed function, pit excludes the unchanged method; a change at module level only is an
        empty scope."""
        self.write(self.copy, 'app/price.py', 'def price():\n    return 2\n')
        invoice = 'class Invoice {\n  int total;\n  int a() { return 1; }\n}\n'
        self.write(self.copy, 'src/main/java/com/acme/Invoice.java', invoice)
        self.assertEqual(self.scope('mutmut')[:2], (0, "'*app.price.x_price__mutmut_*'\n"))
        self.assertEqual(self.scope('pit')[:2], (0, '-DtargetClasses=com.acme.Invoice -DexcludedMethods=a\n'))
        self.write(self.copy, 'app/price.py', 'X = 1\nY = 2\n')
        self.assertEqual(self.scope('mutmut')[:2], (4, ''))

    def mono(self, tool, path):
        """Runs scope on a monorepo diff with --path."""
        return self.main('scope', 'tmp/qa/20261202-101500-billing-api', '--base', 'origin/main', '--tool', tool,
                         '--path', path)  # fmt: skip

    def test_path_subfolder(self):
        """With --path, only the files under the folder, every path and module name relative to it; pit's class names
        unchanged; cargo-mutants' patch in the folder, relative to it; . is the top."""
        self.fake.answer(self.copy, ['diff', '--unified=0', *qc.DIFF_OPTIONS, BASE_SHA, '--'], MONO_DIFF)
        for folder in ('backend/crate', 'backend2', 'frontend/src'):
            os.makedirs(os.path.join(self.copy, folder))
        self.write(self.copy, 'backend/src/acme_api/views.py', 'def view():\n    return 2\n')
        self.write(self.copy, 'backend/src/main/java/com/acme/Api.java', 'class Api {\n  int a() { return 10; }\n}\n')
        self.assertEqual(self.mono('stryker', 'frontend')[:2], (0, '--mutate src/a.ts:2-2\n'))
        self.assertEqual(self.mono('stryker', 'backend2/')[:2], (0, '--mutate z.ts:1-1\n'))
        self.assertEqual(self.mono('mutmut', 'backend')[:2], (0, "'*acme_api.views.x_view__mutmut_*'\n"))
        self.assertEqual(self.mono('mutmut-modules', './backend')[:2], (0, 'src/acme_api/views.py\n'))
        files = 'crate/src/lib.rs\nsrc/acme_api/views.py\nsrc/main/java/com/acme/Api.java\n'
        self.assertEqual(self.mono('files', 'backend')[:2], (0, files))
        self.assertEqual(self.mono('pit', 'backend')[:2], (0, '-DtargetClasses=com.acme.Api\n'))
        options = ['--relative=backend/crate/' if o == '--no-relative' else o for o in qc.DIFF_OPTIONS]
        patch_args = ['diff', *options, BASE_SHA, '--', ':(literal)backend/crate/src/lib.rs']
        self.fake.answer(self.copy, patch_args, '+++ b/src/lib.rs\n')
        self.assertEqual(self.mono('cargo-mutants', 'backend/crate')[:2], (0, '--in-diff .qa-in-diff.patch\n'))
        with open(os.path.join(self.copy, 'backend', 'crate', '.qa-in-diff.patch'), encoding='utf-8') as handle:
            self.assertEqual(handle.read(), '+++ b/src/lib.rs\n')
        self.assertFalse(os.path.exists(os.path.join(self.copy, '.qa-in-diff.patch')))
        self.assertEqual(self.mono('stryker', 'backend')[:2], (4, ''))
        self.assertEqual(self.mono('gremlins', 'frontend')[:2], (4, ''))
        top = '--mutate backend2/z.ts:1-1,frontend/src/a.ts:2-2\n'
        self.assertEqual(self.mono('stryker', '.')[:2], (0, top))
        self.assertEqual(self.scope('stryker')[:2], (0, top))

    def test_path_refusals(self):
        """--path absolute, empty, escaping the copy (by .. or a link), missing or a file: exit 2."""
        os.makedirs(os.path.join(self.copy, 'web'))
        self.write(self.copy, 'README.md', '# billing-api\n')
        os.symlink(self.clone, os.path.join(self.copy, 'out'))
        for given in (os.path.join(self.copy, 'web'), '', '..', 'web/../..', 'out', 'missing', 'README.md'):
            code, out, err = self.mono('files', given)
            self.assertEqual((code, out, err.startswith('error: --path')), (2, '', True), given)

    def test_failures(self):
        """No diff, no merge-base, an unknown ref, a folder that is no work tree top."""
        self.fake.answer(self.copy, ['diff', '--unified=0', *qc.DIFF_OPTIONS, BASE_SHA, '--'], '', code=1)
        self.assertEqual(self.scope('files')[0], 1)
        self.fake.answer(self.copy, ['merge-base', SHA, 'HEAD'], '', code=1)
        self.assertIn('no merge-base', self.scope('files')[2])
        code, _, err = self.scope('files', base='nope')
        self.assertEqual((code, 'unknown ref' in err), (1, True))
        self.top(self.copy, self.root)
        self.assertEqual(self.scope('files')[0], 1)

    def test_refusals(self):
        """A path outside tmp/qa, a link, a dot entry, a ref that looks like an option, a bad tool."""
        self.assertEqual(self.scope('files', copy=self.clone)[0], 2)
        link = os.path.join(self.root, 'tmp', 'qa', '20261202-101501-link')
        os.symlink(self.copy, link)
        self.assertEqual(self.scope('files', copy=link)[0], 2)
        os.makedirs(os.path.join(self.root, 'tmp', 'qa', '.snapshots'))
        self.assertEqual(self.scope('files', copy='tmp/qa/.snapshots')[0], 2)
        self.assertEqual(self.main('scope', self.copy, '--base=-x', '--tool', 'files')[0], 2)
        self.assertEqual(self.scope('nope')[0], 2)


class SnapshotTest(Base):
    """snapshot and verify, with a real clone folder and git faked."""

    def setUp(self):
        """A clone with a modified file, an untracked one, an ignored folder and an ignored file."""
        super().setUp()
        self.top(self.clone)
        self.write(self.clone, '.git/config', 'core.bare=false\n')
        self.write(self.clone, 'web/cart.ts', 'a')
        self.write(self.clone, 'notes.txt', 'n')
        self.write(self.clone, 'node_modules/left-pad/index.js', '1')
        self.write(self.clone, 'debug.log', 'l')
        os.symlink('web/cart.ts', os.path.join(self.clone, 'link.ts'))
        self.facts()

    def facts(self, head=SHA, status=' M web/cart.ts\0?? notes.txt\0?? link.ts\0 D gone.ts\0?? sub/\0'):
        """Sets git's answers about the clone."""
        answer = self.fake.answer
        answer(self.clone, ['rev-parse', '--verify', '--quiet', 'HEAD'], head + '\n' if head else '', 0 if head else 1)
        answer(self.clone, ['symbolic-ref', '--quiet', 'HEAD'], 'refs/heads/main\n')
        answer(self.clone, ['rev-parse', '--absolute-git-dir'], os.path.join(self.clone, '.git') + '\n')
        answer(self.clone, ['for-each-ref', '--format=%(objectname) %(refname)'], f'{SHA} refs/heads/main\n')
        answer(self.clone, ['ls-files', '--stage', '-z'], f'100644 {SHA} 0\tweb/cart.ts\0')
        answer(self.clone, [*qc.STATUS, '--untracked-files=all'], status)
        answer(
            self.clone, [*qc.STATUS, '--untracked-files=normal', '--ignored=matching'],
            '?? notes.txt\0!! node_modules/\0!! debug.log\0!! gone/\0',
        )  # fmt: skip

    def test_snapshot_then_verify(self):
        """Same state: exit 0; a change: exit 1 naming it."""
        os.makedirs(os.path.join(self.clone, 'sub'))
        code, digest, _ = self.main('snapshot', self.clone)
        digest = digest.strip()
        self.assertEqual(code, 0)
        self.assertRegex(digest, r'^[0-9a-f]{64}$')
        saved = os.path.join(self.root, 'tmp', 'qa', '.snapshots', digest + '.json')
        with open(saved, encoding='utf-8') as handle:
            entries = json.load(handle)
        self.assertTrue(entries['status:web/cart.ts'].startswith(' M:'))
        self.assertEqual(entries['status:gone.ts'], ' D:missing')
        self.assertEqual(entries['status:link.ts'], '??:link:web/cart.ts')
        self.assertEqual(entries['status:sub'], '??:dir')
        self.assertTrue(entries['ignored:node_modules'].startswith('dir:'))
        self.assertEqual(entries['ignored:gone'], 'missing')
        self.assertEqual(self.main('verify', self.clone, digest)[:2], (0, 'unchanged\n'))
        self.write(self.clone, 'web/cart.ts', 'b')
        self.write(self.clone, 'node_modules/new-pkg', 'x')
        self.write(self.clone, 'mutants/m', 'x')
        self.facts(head=BASE_SHA)
        code, out, _ = self.main('verify', self.clone, digest)
        self.assertEqual(code, 1)
        self.assertEqual(out, 'changed: HEAD\nchanged: mutants\nchanged: node_modules\nchanged: web/cart.ts\n')
        os.remove(saved)
        self.assertEqual(
            self.main('verify', self.clone, digest)[:2],
            (1, 'changed: the clone (the details of the snapshot are not kept)\n'),
        )

    def test_ignored_folders_are_walked(self):
        """A file added, grown or touched deep in an ignored folder, a link changed, a folder unreadable: all count."""
        tree = os.path.join(self.clone, 'node_modules')
        self.write(self.clone, 'node_modules/left-pad/lib/deep.js', '1')
        os.symlink('left-pad', os.path.join(tree, 'alias'))
        first = qc.ignored_state(tree)
        self.assertTrue(first.startswith('dir:'))
        self.assertEqual(qc.ignored_state(tree), first)
        states = {first}
        self.write(self.clone, 'node_modules/left-pad/lib/new.js', '')
        states.add(qc.ignored_state(tree))
        self.write(self.clone, 'node_modules/left-pad/lib/deep.js', '12')
        states.add(qc.ignored_state(tree))
        os.utime(os.path.join(tree, 'left-pad/lib/deep.js'), ns=(1, 1))
        states.add(qc.ignored_state(tree))
        os.remove(os.path.join(tree, 'alias'))
        os.symlink('elsewhere', os.path.join(tree, 'alias'))
        states.add(qc.ignored_state(tree))
        with mock.patch.object(qc.os, 'readlink', side_effect=OSError('gone')):
            states.add(qc.ignored_state(tree))
            self.assertEqual(qc.ignored_state(os.path.join(tree, 'alias')), 'missing')
        self.assertEqual(qc.ignored_state(os.path.join(tree, 'alias')), 'link:elsewhere')
        real_scandir = os.scandir

        def deny(path):
            """Denies listing the lib folder."""
            if str(path).endswith('lib'):
                raise PermissionError('denied')
            return real_scandir(path)

        with mock.patch.object(qc.os, 'scandir', side_effect=deny):
            states.add(qc.ignored_state(tree))
        self.assertEqual(len(states), 7)

    def test_unreadable_and_unborn(self):
        """An unreadable file, a missing config and an unborn HEAD still give a digest."""
        os.remove(os.path.join(self.clone, '.git', 'config'))
        self.facts(head='')
        real_open = open

        def deny(path, *args, **kwargs):
            """Denies reading web/cart.ts."""
            if str(path).endswith('cart.ts'):
                raise OSError('denied')
            return real_open(path, *args, **kwargs)

        with mock.patch('builtins.open', side_effect=deny):
            entries = qc.state(self.clone)
        self.assertEqual(entries['HEAD'], 'unborn')
        self.assertEqual(entries['config'], 'missing')
        self.assertTrue(entries['status:web/cart.ts'].startswith(' M:unreadable:'))

    def test_failures_and_usage(self):
        """git failing in the clone is exit 1; a bad digest exit 2; tmp/qa inside the clone keeps no details."""
        self.assertEqual(self.main('verify', self.clone, 'short')[0], 2)
        self.fake.answer(self.clone, ['ls-files', '--stage', '-z'], '', code=1)
        code, _, err = self.main('snapshot', self.clone)
        self.assertEqual((code, 'git ls-files failed' in err), (1, True))
        self.fake.answer(self.clone, ['rev-parse', '--absolute-git-dir'], '', code=1)
        self.assertEqual(self.main('snapshot', self.clone)[0], 1)
        self.facts()
        with mock.patch.object(qc, 'qa_folder', return_value=os.path.join(self.clone, 'tmp', 'qa')):
            code, digest, _ = self.main('snapshot', self.clone)
        self.assertEqual(code, 0)
        self.assertFalse(os.path.exists(os.path.join(self.clone, 'tmp')))
        expected = hashlib.sha256(json.dumps(qc.state(self.clone), sort_keys=True).encode()).hexdigest()
        self.assertEqual(digest.strip(), expected)


def mutmut_name(path, mangled, number):
    """A mutant name as mutmut 3 builds it: the module from the path (no suffix, no leading src.), then the mangled
    function and __mutmut_<n>, with .__init__. dropped."""
    module = path[: -len('.py')].replace('/', '.')
    module = module[len('src.') :] if module.startswith('src.') else module
    return f'{module}.{mangled}__mutmut_{number}'.replace('.__init__.', '.')


class MutmutTest(unittest.TestCase):
    """The mutmut scope: the changed functions and methods, as globs of mutant names."""

    def setUp(self):
        """A copy folder for the sources."""
        self.tmp = tempfile.TemporaryDirectory()
        self.copy = self.tmp.name
        self.addCleanup(self.tmp.cleanup)

    def write(self, rel, text):
        """Writes a source of the copy."""
        path = os.path.join(self.copy, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(text)

    def globs(self, scope):
        """The globs and the stderr of mutmut_globs."""
        with contextlib.redirect_stderr(io.StringIO()) as err:
            found = qc.mutmut_globs(self.copy, scope)
        return found, err.getvalue()

    def test_module_and_glob(self):
        """The module drops .py and a leading src.; .__init__. drops out; special characters are escaped."""
        self.assertEqual(qc.mutmut_module('src/acme/cart.py'), 'acme.cart')
        self.assertEqual(qc.mutmut_module('app/srcs/cart.py'), 'app.srcs.cart')
        self.assertEqual(qc.mutmut_glob('pkg.__init__', 'x_f'), '*pkg.x_f__mutmut_*')
        self.assertEqual(qc.mutmut_glob('app.price'), '*app.price.*')
        self.assertEqual(qc.mutmut_glob('pkg.__init__'), '*pkg.*')
        self.assertEqual(qc.mutmut_glob('a[b].c', 'x_f'), '*a[[]b].c.x_f__mutmut_*')

    def test_functions_of_the_changed_lines(self):
        """A changed line in a nested function gives the function around it, a decorator its method; module level,
        a class body and a nested class add nothing; the globs match mutmut's names of those functions only."""
        self.write('src/acme/cart.py', PY_SOURCE)
        ranges = [(2, 2), (7, 7), (12, 12), (17, 17), (23, 23)]
        found, err = self.globs({'src/acme/cart.py': ranges})
        self.assertEqual(found, ['*acme.cart.x_price__mutmut_*', '*acme.cart.xǁCartǁrefresh__mutmut_*'])
        self.assertEqual(err, '')
        names = [mutmut_name('src/acme/cart.py', m, 3) for m in ('x_price', 'xǁCartǁrefresh', 'xǁCartǁtotal',
                                                                  'x_untouched', 'x_price_old')]  # fmt: skip
        matched = [n for n in names if any(fnmatch.fnmatchcase(n, g) for g in found)]
        self.assertEqual(matched, names[:2])
        self.assertTrue(fnmatch.fnmatchcase('billing.' + names[0], found[0]))
        found, _ = self.globs({'src/acme/cart.py': [(15, 15), (26, 27)]})
        self.assertEqual(found, ['*acme.cart.x_untouched__mutmut_*', '*acme.cart.xǁCartǁtotal__mutmut_*'])
        self.assertEqual(self.globs({'src/acme/cart.py': [(1, 3), (12, 12)]})[0], [])

    def test_init_module(self):
        """A function of a package's __init__.py matches mutmut's name, which has no __init__."""
        self.write('pkg/__init__.py', 'def f():\n    return 1\n')
        found, _ = self.globs({'pkg/__init__.py': [(2, 2)]})
        self.assertEqual(found, ['*pkg.x_f__mutmut_*'])
        self.assertTrue(fnmatch.fnmatchcase(mutmut_name('pkg/__init__.py', 'x_f', 1), found[0]))

    def test_unparsed_files_take_the_whole_module(self):
        """A file that does not parse, is missing or is a link gives its whole module, with a note."""
        self.write('app/broken.py', 'def (:\n')
        self.write('app/warns.py', 'def f():\n    return "\\\\d"\n')
        os.symlink(os.path.join(self.copy, 'app', 'warns.py'), os.path.join(self.copy, 'app', 'link.py'))
        scope = {'app/broken.py': [(1, 1)], 'app/gone.py': [(1, 1)], 'app/link.py': [(2, 2)], 'app/warns.py': [(2, 2)]}
        found, err = self.globs(scope)
        self.assertEqual(found, ['*app.broken.*', '*app.gone.*', '*app.link.*', '*app.warns.x_f__mutmut_*'])
        self.assertEqual(err.count('note: '), 3)
        self.assertIn('note: app/broken.py does not parse', err)
        self.assertIn('its whole module is in scope', err)

    def test_argument_is_quoted(self):
        """The argument is one line of globs, each quoted for a shell; nothing changed in a function: empty."""
        self.write('app/cart.py', PY_SOURCE)
        argument = qc.tool_argument('mutmut', {'app/cart.py': [(7, 7), (15, 15)]}, BASE_SHA, self.copy)
        self.assertEqual(argument, "'*app.cart.x_price__mutmut_*' '*app.cart.xǁCartǁtotal__mutmut_*'")
        self.assertEqual(shlex.split(argument), ['*app.cart.x_price__mutmut_*', '*app.cart.xǁCartǁtotal__mutmut_*'])
        self.assertEqual(qc.tool_argument('mutmut', {'app/cart.py': [(2, 2)]}, BASE_SHA, self.copy), '')


class JvmTest(unittest.TestCase):
    """The Java and Kotlin reader and the PIT arguments."""

    def setUp(self):
        """A copy folder with Ledger.java and Rate.kt."""
        self.tmp = tempfile.TemporaryDirectory()
        self.copy = self.tmp.name
        self.addCleanup(self.tmp.cleanup)
        for rel, text in ((LEDGER, JAVA_SOURCE), (RATE, KOTLIN_SOURCE)):
            path = os.path.join(self.copy, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w', encoding='utf-8') as handle:
                handle.write(text)

    def pit(self, scope):
        """The PIT argument and the stderr."""
        with contextlib.redirect_stderr(io.StringIO()) as err:
            argument = qc.pit_argument(self.copy, scope)
        return argument, err.getvalue()

    def test_blank_java(self):
        """Comments, strings, text blocks and char literals turn to spaces, lines kept; a division stays."""
        java = 'a /* { /* */ b // }\nc "x{\\"}" \'{\' \'\\\'\' d / e """\n{ \\""" }\n""" f "open\ng \'\n'
        blank = qc.blank_jvm(java, False)
        self.assertEqual(blank.count('\n'), java.count('\n'))
        self.assertEqual([t[0] for t in qc.jvm_tokens(blank)], ['a', 'b', 'c', 'd', '/', 'e', 'f', 'g'])
        self.assertEqual([t[1] for t in qc.jvm_tokens(blank)], [1, 1, 2, 2, 2, 2, 4, 5])
        self.assertEqual(qc.blank_jvm('a /* open', False), 'a        ')
        self.assertEqual(qc.blank_jvm('"', False), ' ')

    def test_blank_kotlin(self):
        """Kotlin's block comments nest; templates hold strings and braces; raw strings have no escapes; a `name`
        is kept."""
        kotlin = 'a /* x /* { */ } */ b "${ "}" + c }" \'\\u0041\' """${\'$\'}{ \\""" `x y` d `open\ne'
        tokens = [t[0] for t in qc.jvm_tokens(qc.blank_jvm(kotlin, True))]
        self.assertEqual(tokens, ['a', 'b', '`x y`', 'd', '`', 'open', 'e'])
        self.assertEqual(qc.blank_jvm('"${ x', True), '     ')
        self.assertEqual(qc.blank_jvm('"""open', True), '       ')

    def test_java_members(self):
        """Methods with their lines (annotations to the closing brace), constructors as <init>; fields, initializer
        blocks, enum constants and type headers as constructor code."""
        members = qc.JvmMembers(JAVA_SOURCE, False)
        self.assertEqual(members.methods, JAVA_METHODS)
        self.assertEqual(sorted(set(members.inits)), [(6, 6), (7, 7), (8, 8), (9, 9), (31, 31), (33, 33), (35, 35),
                                                      (37, 37), (39, 39)])  # fmt: skip
        odd = qc.JvmMembers(
            '}\n@interface Tag { String value() default ""; }\nclass A { int fun() { return 1; } }', False
        )
        self.assertEqual(odd.methods, [('value', 2, 2), ('fun', 3, 3)])

    def test_kotlin_members(self):
        """fun with a block or an expression body up to the next declaration, constructor as <init>; a property,
        an init block and a type header as constructor code; an object expression is no declaration."""
        members = qc.JvmMembers(KOTLIN_SOURCE, True)
        self.assertEqual(members.methods, KOTLIN_METHODS)
        self.assertEqual(sorted(set(members.inits)), [(3, 3), (16, 17), (27, 29), (31, 31), (37, 37)])
        more = qc.JvmMembers('enum class E(val v: Int) { A(1), B(2); fun f() = 1 }\nclass T(val r: Int)\n'
                             'object Named { fun g() = 2 }\n@[A B] fun h() =\n    value + 1\n', True)  # fmt: skip
        self.assertEqual(more.methods, [('f', 1, 1), ('g', 3, 3), ('h', 4, 5)])
        self.assertEqual(more.inits, [(1, 1), (1, 1), (2, 2), (3, 3)])

    def test_pit_excludes_unchanged_methods_by_name(self):
        """Methods with no changed line are excluded, minus any name changed in any target class; <init> only when
        unchanged everywhere (then the argument is quoted); a $ or `name` is never excluded."""
        argument, err = self.pit({LEDGER: [(25, 25)], RATE: [(12, 12)]})
        self.assertEqual(
            argument,
            '-DtargetClasses=com.acme.billing.Ledger,com.acme.billing.Rate '
            "'-DexcludedMethods=<init>,anon,apply,ext,k,op,toString,top,unchanged,zero'",
        )
        self.assertEqual(err, '')
        self.assertEqual(shlex.split(argument)[1].split('=', 1)[1].split(',')[0], '<init>')
        argument, _ = self.pit({LEDGER: [(7, 7)], RATE: [(7, 7)]})
        self.assertEqual(
            argument,
            '-DtargetClasses=com.acme.billing.Ledger,com.acme.billing.Rate '
            '-DexcludedMethods=add,anon,ext,k,op,toString,top,twice,unchanged,zero',
        )
        argument, _ = self.pit({RATE: [(4, 4)]})
        self.assertNotIn('<init>', argument)
        self.assertIn('apply', argument)

    def test_pit_without_exclusion(self):
        """Nothing to exclude, a file that cannot be read, a file that nests too deep: the classes only."""
        path = os.path.join(self.copy, 'src/main/kotlin/com/acme/billing/Tax.kt')
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write('class Tax(val rate: Int)\n')
        tax = 'src/main/kotlin/com/acme/billing/Tax.kt'
        self.assertEqual(self.pit({tax: [(1, 1)]}), ('-DtargetClasses=com.acme.billing.Tax', ''))
        argument, err = self.pit({LEDGER: [(25, 25)], 'src/main/java/com/acme/Gone.java': [(1, 1)]})
        self.assertEqual(argument, '-DtargetClasses=com.acme.Gone,com.acme.billing.Ledger')
        self.assertIn('note: src/main/java/com/acme/Gone.java cannot be read: no method is excluded', err)
        with mock.patch.object(qc, 'JvmMembers', side_effect=RecursionError):
            argument, err = self.pit({LEDGER: [(25, 25)]})
        self.assertEqual(argument, '-DtargetClasses=com.acme.billing.Ledger')
        self.assertIn('nests too deep', err)


class RemoveAndMainTest(Base):
    """remove and the command line."""

    def test_remove(self):
        """A copy is deleted; anything else refused with nothing deleted."""
        copy = os.path.join(self.root, 'tmp', 'qa', '20261202-101500-billing-api')
        self.write(copy, 'web/cart.ts', 'a')
        self.assertEqual(self.main('remove', self.clone)[0], 2)
        self.assertEqual(self.main('remove', 'tmp/qa')[0], 2)
        self.assertEqual(self.main('remove', os.path.join(copy, 'web'))[0], 2)
        self.assertTrue(os.path.isdir(copy))
        code, out, _ = self.main('remove', 'tmp/qa/20261202-101500-billing-api')
        self.assertEqual((code, out), (0, 'removed: tmp/qa/20261202-101500-billing-api\n'))
        self.assertFalse(os.path.exists(copy))

    def test_help_and_usage(self):
        """--help is exit 0 with the commands; no argument or a bad one is 2."""
        code, out, _ = self.main('--help')
        self.assertEqual(code, 0)
        self.assertIn('Exit codes: 0 done', out)
        self.assertEqual(self.main()[0], 2)
        self.assertEqual(self.main('nope')[0], 2)
        self.assertEqual(self.main('verify', self.clone)[0], 2)


if __name__ == '__main__':
    unittest.main()
