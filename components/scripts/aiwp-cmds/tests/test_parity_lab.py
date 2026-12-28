"""Tests of parity.py and parity/ that need no repository with commits: the owner the parity gives the new command in a
workspace's facade (owner.py), the profile of a fixture (profiles.py), the lab folder, the key of a recording and the
command line, and the stand-in of the scan of a data root (newside.py), in temporary folders (parity_support.py).

Run: python3 -I components/scripts/aiwp-cmds/tests/test_parity_lab.py [<TestCase>[.<test>]...]
"""

import contextlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from parity import fresh, lab, matrix, newside, owner, profiles  # noqa: E402
from parity_support import COMMAND, HERE, REPOSITORY, Temporary, call_parity, read_json, write  # noqa: E402


class OwnerTest(Temporary):
    """The owner the parity gives the new command in a workspace's facade (owner.py)."""

    def guard(self):
        """The product's guard_flow.py patched with the owner of a lab at self.top, loaded as a module."""
        with open(os.path.join(REPOSITORY, 'workspace', 'scripts', 'guard_flow.py'), encoding='utf-8') as handle:
            text = owner.patched(handle.read(), os.path.join(self.top, 'command'), os.path.join(self.top, 'components'))
        path = os.path.join(self.top, 'guard_flow.py')
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(text)
        spec = importlib.util.spec_from_file_location('parity_guard_flow', path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_patched_once(self):
        """The decision asks the owner after flow_owned; a text without its lines is refused."""
        module = self.guard()
        self.assertIn(
            'flow_owned(flow_scripts(root)) or parity_owned()', open(module.__file__, encoding='utf-8').read()
        )
        with self.assertRaises(owner.Wrong):
            owner.patched('nothing', 'c', 'p')

    def test_put_in_both_facades(self):
        """A workspace's guard_flow.py; at the maintenance's root, its tests/caw-guard.py asking the owner too, and the
        product's guard_flow.py it reads defining it. A guard without the line: refused, exit 1."""
        for root, files in (('ws', ['scripts/guard_flow.py']),
                            ('root', ['tests/caw-guard.py', 'workspace/scripts/guard_flow.py'])):  # fmt: skip
            for rel in files:
                target = os.path.join(self.top, root, rel)
                os.makedirs(os.path.dirname(target), exist_ok=True)
                source = 'tests/caw-guard.py' if rel.startswith('tests/') else 'workspace/scripts/guard_flow.py'
                shutil.copy(os.path.join(REPOSITORY, source), target)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(owner.put(os.path.join(self.top, root), '/lab/command', '/lab/components'), 0)
            for rel in files:
                with open(os.path.join(self.top, root, rel), encoding='utf-8') as handle:
                    self.assertIn('parity_owned()', handle.read())
        with open(os.path.join(self.top, 'ws', 'scripts', 'guard_flow.py'), 'w', encoding='utf-8') as handle:
            handle.write('nothing\n')
        with contextlib.redirect_stdout(io.StringIO()) as said:
            self.assertEqual(owner.put(os.path.join(self.top, 'ws'), '/lab/command', '/lab/components'), 1)
        self.assertIn('cannot be put', said.getvalue())

    def test_root_left_clean(self):
        """At a root that is a git repository, the patched files are skip-worktree: nothing uncommitted is seen."""
        root = os.path.join(self.top, 'root')
        for rel, source in (('tests/caw-guard.py', 'tests/caw-guard.py'),
                            ('workspace/scripts/guard_flow.py', 'workspace/scripts/guard_flow.py')):  # fmt: skip
            os.makedirs(os.path.dirname(os.path.join(root, rel)), exist_ok=True)
            shutil.copy(os.path.join(REPOSITORY, source), os.path.join(root, rel))
        who = ['-c', 'user.name=acme', '-c', 'user.email=acme@example.com']
        for words in (['init', '-q'], ['add', '-A'], [*who, 'commit', '-qm', 'base']):
            subprocess.run(['git', '-C', root, *words], check=True, capture_output=True)
        self.assertEqual(owner.put(root, '/lab/command', '/lab/components'), 0)
        said = subprocess.run(['git', '-C', root, 'status', '--porcelain'], capture_output=True, text=True, check=True)
        self.assertEqual(said.stdout, '')

    def test_owned_only_below_the_command(self):
        """A git of publication.py (directly or by timeout) below bash running the lab's aiwp-cmds.sh is the owner's;
        a program of no lab in the chain, or no command at its top, is not."""
        module = self.guard()
        command = os.path.join(self.top, 'command', 'aiwp-cmds.sh')
        publication = os.path.join(self.top, 'components', 'publication', 'publication.py')

        def tree(*chain):
            """A read of a process tree: pid 10 is the facade, 9 its caller, then up the chain given."""
            table = {10: SimpleNamespace(ppid=9, exe='/bin/bash', args=['bash', 'git'], cwd='/', env=None)}
            for number, (exe, args) in enumerate(chain):
                table[9 - number] = SimpleNamespace(ppid=8 - number, exe=exe, args=args, cwd='/', env=None)
            return lambda pid: table.get(pid)

        lib = os.path.join(self.top, 'command', 'lib', 'release.py')
        with mock.patch.object(module.os, 'getppid', return_value=10):
            self.assertTrue(
                module.parity_owned(
                    tree(
                        ('/usr/bin/python3', ['python3', '-I', publication]),
                        ('/usr/bin/python3', ['python3', '-I', '-B', lib]),
                        ('/bin/bash', ['bash', command, '--profile', 'p']),
                    )
                )
            )
            self.assertTrue(
                module.parity_owned(
                    tree(
                        ('/usr/bin/timeout', ['timeout', '60', 'git', 'push']),
                        ('/usr/bin/python3', ['python3', publication]),
                        ('/bin/bash', ['bash', command]),
                    )
                )
            )
            self.assertFalse(
                module.parity_owned(
                    tree(
                        ('/usr/bin/python3', ['python3', publication]),
                        ('/bin/bash', ['bash', '-c', 'x']),
                        ('/bin/bash', ['bash', command]),
                    )
                )
            )
            self.assertTrue(
                module.parity_owned(
                    tree(
                        ('/usr/bin/python3', ['python3', publication]),
                        ('/usr/bin/python3', ['python3', '-I', '-B', lib]),
                        ('/usr/bin/python3', ['python3', '/lab/harness/parity.py']),
                    )
                )
            )
            self.assertFalse(
                module.parity_owned(
                    tree(('/usr/bin/python3', ['python3', publication]), ('/bin/bash', ['bash', '-c', 'x']))
                )
            )
            self.assertFalse(module.parity_owned(tree(('/bin/bash', ['bash', '/elsewhere/aiwp-cmds.sh']))))


class ProfileTest(Temporary):
    """The profile of a fixture, from the two profiles of the command."""

    def made(self, side, environment=None, files=()):
        """(the source, the generated profile) for a fixture with the given files."""
        for name in files:
            write(os.path.join(self.top, 'root', name), '')
        os.makedirs(os.path.join(self.top, 'root'), exist_ok=True)
        os.makedirs(os.path.join(self.top, 'p'), exist_ok=True)
        file = profiles.build(os.path.join(self.top, 'p'), {'command': COMMAND, 'components': '/lab/components'}, side,
                              os.path.join(self.top, 'root'), ['/lab/scan', '-'], environment or {})  # fmt: skip
        return read_json(os.path.join(COMMAND, 'profiles', f'{side}.json')), read_json(file)

    def test_no_path_of_the_repository_is_left(self):
        """Every path of the components or of the command is absolute; the root and the scan are the fixture's."""
        for side in ('product', 'maintenance'):
            source, made = self.made(side)
            scripts = source['caller']['scripts']
            for prefix in (scripts, f'{{root}}/{scripts}'):
                self.assertNotIn(f'"{prefix}', json.dumps(made))
            self.assertEqual(made['root'], os.path.join(self.top, 'root'))
            self.assertEqual(made['caller']['secret_scan'], {'command': ['/lab/scan', '-']})
            for words in (made['programs']['git_flow'], made['programs']['index_py'], made['scanner'],
                          made['points']['status']):  # fmt: skip
                self.assertTrue(any(word.startswith(f'{COMMAND}/lib/') and os.path.isfile(word) for word in words))
                self.assertIn('{profile}', words)
            self.assertEqual(made['programs']['guard_bash'], '/lab/components/shell-line/shell-line.py')

    def test_the_other_fields_stay(self):
        """The words, the lines said once, the points and the commands of a side are its profile's."""
        source, made = self.made('product')
        for field in ('words', 'once', 'points', 'commands'):
            self.assertEqual(made['caller'].get(field), source['caller'].get(field))
        moved = profiles.moved({'x': ['parts/a.py', '{root}/parts/b', '{root}/b', 'partsother']}, {'parts': '/lab'})
        self.assertEqual(moved, {'x': ['/lab/a.py', '/lab/b', '{root}/b', 'partsother']})

    def test_the_facts_of_the_fixture(self):
        """An absent program and the test points; the data root stays the profile's, a fixture with no remote too."""
        source, made = self.made('product', {'CAW_TEST_HOOK_BEFORE_PUSH': 'true'})
        self.assertEqual(made['data_root'], source['data_root'])
        self.assertEqual(made['test_points'], {'before_push': 'true'})
        self.assertNotIn('session_names', made['programs'])
        source, made = self.made('product', files=['scripts/session-rename.py'])
        self.assertIn('session_names', made['programs'])
        self.assertEqual(made['caller']['programs'], source['caller']['programs'])

    def test_the_stand_in_of_gh(self):
        """The gh a suite of today gives in AIWP_GH is the pull-request program; with none, the profile's own."""
        for side in ('product', 'maintenance'):
            source, made = self.made(side, {'AIWP_GH': '/lab/gh.sh'})
            self.assertEqual(made['caller']['publication']['pull_request'], ['/lab/gh.sh'])
            source, made = self.made(side)
            self.assertEqual(
                made['caller']['publication']['pull_request'], source['caller']['publication']['pull_request']
            )


class LabTest(Temporary):
    """The lab folder, the key of a recording and the command line."""

    def test_the_folders_it_takes(self):
        """New, empty or its own, in a temporary place; anything else is refused."""
        folder = os.path.join(self.top, 'lab')
        self.assertEqual(lab.check(folder), folder)
        lab.own(folder)
        write(os.path.join(folder, 'more'), '')
        self.assertEqual(lab.check(folder), folder)
        write(os.path.join(self.top, 'other', 'file'), '')
        other = os.path.join(self.top, 'other')
        home = os.path.join(os.path.expanduser('~'), 'no-parity-lab')
        for given in (other, os.path.join(other, 'file'), '/', tempfile.gettempdir(), HERE, home):
            with self.assertRaises(lab.Refused, msg=given):
                lab.check(given)

    def test_an_ignored_folder(self):
        """A folder git ignores is taken; one beside it is not."""
        self.assertTrue(lab.ignored(os.path.join(REPOSITORY, 'workspace', 'tmp', 'lab')))
        self.assertFalse(lab.ignored(os.path.join(REPOSITORY, 'components', 'lab')))

    def test_usage_errors(self):
        """What stops before anything is written, exit 2 and one line."""
        folder = os.path.join(self.top, 'lab')
        for words, said in ((['--lab', folder], '--lab and --base are required'),
                            (['--lab', folder, '--base', 'HEAD', '--jobs', '0'], 'not a number of 1 or more'),
                            (['--lab', folder, '--base', 'HEAD', '--again', '--judge'], 'give one'),
                            (['--list', '--only', 'S-999'], 'no scenario S-999'),
                            (['--list', '--only', 'S-237'], 'left out of the run list: step7'),
                            (['--lab', folder, '--base', 'no-such-base'], 'the base cannot be read'),
                            (['--lab', folder, '--base', 'HEAD', '--repository', self.top], 'not in a git repository'),
                            (['--lab', HERE, '--base', 'HEAD'], 'the lab must lie in')):  # fmt: skip
            done = call_parity(*words, cwd=REPOSITORY)
            self.assertEqual((done.returncode, done.stdout), (2, ''), words)
            self.assertIn(said, done.stderr)
        self.assertFalse(os.path.exists(folder))
        self.assertEqual(call_parity().returncode, 2)

    def test_a_refused_commit_ends_the_run(self):
        """What a git that refuses the commit of the probe says, and nothing left of the probe."""
        write(os.path.join(self.top, 'bin', 'git'), '#!/usr/bin/env bash\ncase " $* " in *" commit "*) '
              'echo "refused: by the test" >&2; exit 1 ;; esac\n', 0o755)  # fmt: skip
        environment = {**os.environ, 'PATH': os.path.join(self.top, 'bin') + os.pathsep + os.environ['PATH']}
        folder = os.path.join(self.top, 'lab')
        os.makedirs(folder)
        self.assertEqual(lab.probe(folder, environment), 'refused: by the test')
        self.assertEqual(os.listdir(folder), [])

    def test_a_session_runs_nothing(self):
        """With CLAUDECODE set: one line, exit 2, nothing laid out and no commit tried; --judge may go on."""
        folder = os.path.join(self.top, 'lab')
        words = ['--lab', folder, '--base', 'HEAD', '--only', 'S-001']
        done = call_parity(*words, cwd=REPOSITORY, env={**os.environ, 'CLAUDECODE': '1'})
        self.assertEqual((done.returncode, len(done.stderr.splitlines())), (2, 1), done.stderr)
        self.assertIn('run this in a terminal (a Claude Code session: CLAUDECODE is set)', done.stderr)
        self.assertEqual(os.listdir(folder), [lab.MARKER])
        done = call_parity(*words, '--judge', cwd=REPOSITORY, env={**os.environ, 'CLAUDECODE': '1'})
        self.assertEqual(done.returncode, 1, done.stderr)
        self.assertIn('S-001.P not run: no recording of these programs', done.stdout)

    def test_the_list(self):
        """Every scenario and side, the counts, and what is left out with its reason."""
        done = call_parity('--list')
        held = matrix.load(os.path.join(HERE, 'parity', 'matrix.json'))
        lines = done.stdout.splitlines()
        self.assertEqual(sum(bool(re.match(r'S-\d+ [PM]  ', line)) for line in lines),
                         sum(len(entry['sources']) for entry in held.entries.values()))  # fmt: skip
        self.assertEqual(sum(line.startswith('left out: ') for line in lines), len(held.left_out))
        self.assertTrue(lines[-1].startswith(f'{len(held.left_out)} left out: '), lines[-1])
        self.assertIn('1 runs: 0 P, 1 M', call_parity('--list', '--side', 'M', '--only', 'S-286').stdout)

    def test_what_a_recording_is_made_of(self):
        """What every recording depends on: the base, the modules that record and repo-marks; never the judges, the
        tests, or the command and its components (what a run read of them decides, fresh.py)."""
        command = os.path.join(self.top, 'scripts', 'aiwp-cmds')
        harness = os.path.join(command, 'tests', 'parity')
        marks = os.path.join(self.top, 'scripts', 'repo-marks')
        for name in (*lab.RECORDING, 'compare'):
            write(os.path.join(harness, f'{name}.py'), 'x')
        write(os.path.join(command, 'aiwp-cmds.sh'), 'x')
        write(os.path.join(marks, 'marks.py'), 'x')

        def key(base='b'):
            """The key now."""
            return fresh.recording_key(base, harness, marks)

        first = key()
        for path in (os.path.join(harness, 'compare.py'), os.path.join(marks, 'tests', 't.py'),
                     os.path.join(command, 'aiwp-cmds.sh')):  # fmt: skip
            write(path, 'y')
        self.assertEqual(key(), first)
        self.assertNotEqual(key('c'), first)
        for path in (os.path.join(harness, 'record.py'), os.path.join(harness, 'world.py'),
                     os.path.join(marks, 'marks.py')):  # fmt: skip
            before = key()
            write(path, 'y')
            self.assertNotEqual(key(), before)


class ScanTest(Temporary):
    """The stand-in of the scan of the files a commit of the data root carries."""

    def test_a_scan_with_no_finding_did_not_run(self):
        """Exit 1 with a finding in the output is a finding; with none, the scan did not run, exit 2, and its output is
        kept."""
        validate = os.path.join(self.top, 'validate.sh')

        def held(repository, revs, folder, label):
            """The file a commit carries, written where the scan reads it."""
            write(os.path.join(folder, label, 'a.md'), 'x')
            return ['a.md']

        for said, code, wanted in (
            ('RuleID:      github-pat', 1, 1), ('leaks found: 1', 1, 1), ('no space left', 1, 2), ('ok', 0, 0),
            ('usage', 2, 2),
        ):  # fmt: skip
            write(validate, f"test -f custom/a.md || exit 9\necho '{said}'\nexit {code}\n")
            given = {'AIWP_VALIDATE': validate, 'AIWP_DOCKER': ''}
            custom, heard = os.path.join(self.top, 'custom'), io.StringIO()
            with (mock.patch.dict(os.environ, given), mock.patch.object(newside, 'commit_files', side_effect=held),
                  contextlib.redirect_stderr(heard)):  # fmt: skip
                self.assertEqual(newside.file_scan(custom, custom, 'HEAD'), wanted, said)
            self.assertIn(said, heard.getvalue())

    def test_the_files_scanned_are_those_the_commits_hold(self):
        """Each file the commits carry, as the tip holds it, under the data root's name; one the tip lacks is left
        out."""
        blobs = {'abc:requests/doing/r.md': b'# r\n'}

        def git(words, **options):
            """git cat-file blob <tip>:<name>, answered from blobs."""
            found = blobs.get(words[-1])
            return mock.Mock(returncode=0 if found is not None else 128, stdout=found or b'')

        listed = 'requests/doing/r.md\nrequests/to-do/r.md\n'
        with (mock.patch.object(profiles, 'git_out', return_value=listed) as log,
              mock.patch.object(newside.subprocess, 'run', side_effect=git)):  # fmt: skip
            names = newside.commit_files('/repo', 'abc --not def', self.top, 'custom')
        self.assertEqual(names, ['requests/doing/r.md'])
        self.assertEqual(log.call_args.args, ('/repo', 'log', '--format=', '--name-only', 'abc', '--not', 'def'))
        with open(os.path.join(self.top, 'custom', 'requests', 'doing', 'r.md'), 'rb') as handle:
            self.assertEqual(handle.read(), b'# r\n')
        self.assertFalse(os.path.exists(os.path.join(self.top, 'custom', 'requests', 'to-do', 'r.md')))

    def test_the_clone_of_a_transition_is_the_data_root(self):
        """The files of a commit made in the clone workbranch makes inside the data root are scanned as its own; those
        of another repository are not."""
        custom = os.path.join(self.top, 'custom')
        clone = os.path.join(custom, '.git', 'workbranch-moves.x', 'custom')
        os.makedirs(clone)
        self.assertTrue(newside.of_data(custom, custom))
        self.assertTrue(newside.of_data(custom, clone))
        self.assertFalse(newside.of_data(custom, os.path.join(self.top, 'custom-other')))
        with mock.patch.object(newside, 'file_scan', return_value=1) as scanned, mock.patch.dict(os.environ, {}):
            os.environ.pop('AIWP_SECRETS_CMD', None)
            self.assertEqual(newside.scan(custom, clone, 'a --not b'), 1)
            self.assertEqual(newside.scan(custom, self.top, 'a --not b'), 0)
        self.assertEqual(scanned.call_count, 1)


if __name__ == '__main__':
    unittest.main()
