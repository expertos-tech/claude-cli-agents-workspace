"""Tests of workbranch.run: a command run in a work branch path through the execution record. Invented data only."""

import os
import sys
import tempfile
import unittest

import helpers
from helpers import git
from workbranch import common, record, run

SESSION = 'session-a'


class RunCase(helpers.RepoCase):
    """A main root, the session's own work branch path (feat/invoice-total) and one on developer."""

    def setUp(self):
        """Builds the source, the main root and the paths."""
        super().setUp()
        self.source, _ = self.repo()
        self.main = os.path.join(self.base, 'main-root')
        os.makedirs(self.main)
        self.own = self.work_path('own', 'feat/invoice-total', SESSION)
        self.permanent = self.work_path('permanent', 'developer', SESSION)

    def work_path(self, name, branch, session):
        """A clone of the source holding only the branch given, its record naming the session and base developer."""
        path = os.path.join(self.base, 'clones', name, 'billing-api')
        git(self.base, 'clone', '-q', self.source, path)
        if branch != 'developer':
            git(path, 'switch', '-q', '-c', branch)
        for other in git(path, 'for-each-ref', '--format=%(refname:short)', 'refs/heads').splitlines():
            if other != branch:
                git(path, 'branch', '-q', '-D', other)
        record.write(path, base='developer', session=session)
        return path

    def output(self):
        """A temporary file to take the run's output, read back by read()."""
        handle = tempfile.TemporaryFile(mode='w+', dir=self.base)
        self.addCleanup(handle.close)
        return handle

    @staticmethod
    def read(handle):
        """The text written to a temporary file."""
        handle.flush()
        handle.seek(0)
        return handle.read()

    def run_in(self, path, argv, **kwargs):
        """Runs argv in the path through run.run with the stand-ins; returns (exit code, stdout, stderr)."""
        out, err = self.output(), self.output()
        kwargs.setdefault('session', SESSION)
        kwargs.setdefault('index_py', helpers.INDEX_PY)
        code = run.run(
            path, argv, branch_paths=[self.own, self.permanent], main_root=self.main, run_record=helpers.RUN_RECORD,
            git_flow=helpers.GIT_FLOW, guard_bash=helpers.GUARD_BASH,
            index_driver_lib=helpers.INDEX_DRIVER_LIB, stdout=out, stderr=err, **kwargs,
        )  # fmt: skip
        return code, self.read(out), self.read(err)

    def steps(self):
        """The steps of the execution records written under the main root."""
        return helpers.steps(self.main)


class RunTest(RunCase):
    """The three outcomes of the judge, as run gives them."""

    def test_the_exit_code_and_output_pass_through_and_the_step_is_recorded(self):
        """A command that stays runs through the record: its output and exit code as they are, a step under the
        main root, the record started with the base of the work branch."""
        argv = ['python3', '-c', "print('billing-api ok'); raise SystemExit(3)"]
        code, out, _ = self.run_in(self.own, argv, level=1)
        self.assertEqual(code, 3)
        self.assertIn('billing-api ok', out)
        steps = self.steps()
        self.assertEqual(len(steps), 1)
        self.assertEqual((steps[0]['command'], steps[0]['exit_code'], steps[0]['level']), (argv, 3, 1))
        with open(os.path.join(self.own, '.work-branch-hash'), encoding='utf-8') as handle:
            self.assertIn('base: developer', handle.read())

    def test_a_permanent_branch_is_denied(self):
        """A path on developer is denied, nothing run nor recorded."""
        with self.assertRaises(run.Denied) as caught:
            self.run_in(self.permanent, ['touch', 'x'])
        self.assertIn('on developer, a permanent branch', str(caught.exception))
        self.assertIn(f'This session works on feat/invoice-total at {self.own}', str(caught.exception))
        self.assertFalse(os.path.exists(os.path.join(self.permanent, 'x')))
        self.assertEqual(self.steps(), [])

    def test_another_sessions_path_is_denied(self):
        """The own path seen from another session is denied."""
        with self.assertRaises(run.Denied):
            self.run_in(self.own, ['true'], session='session-b')

    def test_a_path_outside_is_denied(self):
        """A command naming a path outside the own path is denied."""
        with self.assertRaises(run.Denied) as caught:
            self.run_in(self.own, ['cat', '/etc/hosts'])
        self.assertIn('/etc/hosts is outside', str(caught.exception))

    def test_a_remote_is_refused_with_the_recorded_alternative(self):
        """npm publish asks: nothing run, the exact command through the execution record given."""
        with self.assertRaises(run.Asked) as caught:
            self.run_in(self.own, ['npm', 'publish'], level=2)
        main = os.path.realpath(self.main)
        want = [sys.executable, '-I', '-B', helpers.RUN_RECORD, 'run', '--root', main, '--clone', self.own]
        self.assertEqual(caught.exception.command, [*want, '--level', '2', '--', 'npm', 'publish'])
        self.assertIn('--clone', str(caught.exception))
        self.assertEqual(self.steps(), [])

    def test_no_recorded_session_runs_with_a_warning(self):
        """A path whose record names no session runs, warning about it."""
        record.write(self.own, session=None)
        code, out, err = self.run_in(self.own, ['echo', 'billing-api'])
        self.assertEqual((code, out.strip()), (0, 'billing-api'))
        self.assertIn('warning:', err)
        self.assertIn('records no session', err)

    def test_a_folder_inside_the_path_is_a_usage_error(self):
        """run takes the work branch path itself."""
        os.makedirs(os.path.join(self.own, 'src'))
        with self.assertRaises(common.Usage):
            self.run_in(os.path.join(self.own, 'src'), ['true'])

    def test_with_no_run_record_the_judge_decides_then_the_command_runs_as_it_is(self):
        """No execution record program at the path given: the judge still denies and asks first; a command that stays
        runs as it is in the path, its output and exit code passed through, nothing recorded."""
        missing = os.path.join(self.base, 'no-execution-record.py')

        def run_bare(path, argv):
            """run.run with no execution record program; returns (exit code, stdout)."""
            out = self.output()
            code = run.run(path, argv, SESSION, [self.own, self.permanent], self.main, missing, helpers.GIT_FLOW,
                           helpers.GUARD_BASH, stdout=out, stderr=self.output())  # fmt: skip
            return code, self.read(out)

        with self.assertRaises(run.Denied):
            run_bare(self.permanent, ['touch', 'x'])
        self.assertFalse(os.path.exists(os.path.join(self.permanent, 'x')))
        with self.assertRaises(run.Asked) as caught:
            run_bare(self.own, ['npm', 'publish'])
        self.assertEqual(caught.exception.command, ['npm', 'publish'])
        self.assertIn(f'run it yourself in {os.path.realpath(self.own)}', str(caught.exception))
        code, out = run_bare(self.own, ['python3', '-c', 'import os; print(os.getcwd()); raise SystemExit(4)'])
        self.assertEqual((code, out.strip()), (4, os.path.realpath(self.own)))
        with open(os.path.join(self.own, 'notes.txt'), 'w', encoding='utf-8') as handle:
            handle.write('billing-api\n')
        for word, want in (('no-such-command', 127), ('./notes.txt', 126)):
            self.assertEqual(run_bare(self.own, [word]), (want, ''), 'said on stderr, no traceback')
        self.assertEqual(self.steps(), [])
        self.assertFalse(os.path.exists(os.path.join(self.own, '.work-branch-hash')))


class MergeTest(RunCase):
    """A git merge keeps the protection of the index."""

    def setUp(self):
        """The source declares an index merged by the index's driver, then changes it on developer after the own
        path was cloned."""
        super().setUp()
        with open(os.path.join(self.own, '.gitattributes'), 'w', encoding='utf-8') as handle:
            name = helpers.INDEX_DRIVER_NAME
            handle.write(f'index.json merge={name}\ndata/requests/index.json merge={name}\n')
        self.commit(self.own, 'notes.md', 'billing-api\n')

    def change_developer(self, name, text):
        """Commits a file on developer of the source and fetches it into the own path."""
        git(self.source, 'switch', '-q', 'developer')
        self.commit(self.source, name, text)
        git(self.own, 'fetch', '-q', 'origin')

    def test_an_index_change_with_no_driver_is_refused(self):
        """An index.json changed on developer, no driver configured: refused before, nothing merged."""
        self.change_developer('index.json', '{}\n')
        head = git(self.own, 'rev-parse', 'HEAD')
        with self.assertRaises(common.Refused) as caught:
            self.run_in(self.own, ['git', 'merge', '--no-edit', 'origin/developer'])
        self.assertIn(f'merge.{helpers.INDEX_DRIVER_NAME}.driver is not configured', str(caught.exception))
        self.assertIn(f'open {git(self.own, "branch", "--show-current")} again', str(caught.exception))
        self.assertEqual(git(self.own, 'rev-parse', 'HEAD'), head)

    def test_a_merge_with_the_driver_runs_and_checks_the_changed_index(self):
        """With the driver configured the merge runs; an index it brought that fails the index check is refused
        after it, the merge standing."""
        git(self.own, 'config', f'merge.{helpers.INDEX_DRIVER_NAME}.driver', 'false')
        self.change_developer('data/requests/index.json', 'not json\n')
        head = git(self.own, 'rev-parse', 'HEAD')
        with self.assertRaises(common.Refused) as caught:
            self.run_in(self.own, ['git', 'merge', '--no-edit', '-m', 'merge developer', 'origin/developer'])
        self.assertIn('index check failed after the merge', str(caught.exception))
        self.assertNotEqual(git(self.own, 'rev-parse', 'HEAD'), head)

    def test_the_library_keeps_both_outputs(self):
        """A function of the index driver library that fails: what it printed on stdout, then on stderr."""
        lib = os.path.join(self.base, 'library.sh')
        with open(lib, 'w', encoding='utf-8') as handle:
            handle.write('check() { echo "FAIL file-entry: stray.md"; echo "the check failed" >&2; return 1; }\n')
        self.assertEqual(run.index_lib(lib, 'check'), (1, 'FAIL file-entry: stray.md\nthe check failed'))

    def test_the_index_check_of_a_program_given_as_an_argv(self):
        """The index program given as a list: the index the merge brought is checked by that argv on its data root, a
        failure refused after the merge, which stands."""
        log = os.path.join(self.base, 'calls.log')
        launcher = helpers.launcher(os.path.join(self.base, 'tool kit'), 'index', helpers.INDEX_PY, log)
        git(self.own, 'config', f'merge.{helpers.INDEX_DRIVER_NAME}.driver', 'false')
        self.change_developer('data/requests/index.json', 'not json\n')
        head = git(self.own, 'rev-parse', 'HEAD')
        with self.assertRaises(common.Refused) as caught:
            self.run_in(self.own, ['git', 'merge', '--no-edit', '-m', 'merge developer', 'origin/developer'],
                        index_py=['python3', '-I', '-B', launcher, '--profile', 'a b.json'])  # fmt: skip
        self.assertIn('the index check of data/requests/index.json failed', str(caught.exception))
        self.assertIn('the index check failed after the merge (above); the merge stands', str(caught.exception))
        self.assertIn(f'fixes the index in {self.own} ', str(caught.exception))
        self.assertNotEqual(git(self.own, 'rev-parse', 'HEAD'), head)
        data = os.path.join(os.path.realpath(self.own), 'data')
        self.assertEqual(helpers.calls(log), [['index', '--profile', 'a b.json', '--root', data, 'check']])

    def test_a_merge_with_no_index_change_runs(self):
        """A merge that brings no index runs through the record and returns its exit code."""
        self.change_developer('README.md', '# billing-api v2\n')
        code, _, _ = self.run_in(self.own, ['git', 'merge', '--no-edit', 'origin/developer'])
        self.assertEqual(code, 0)
        with open(os.path.join(self.own, 'README.md'), encoding='utf-8') as handle:
            self.assertEqual(handle.read(), '# billing-api v2\n')
        self.assertEqual(len(self.steps()), 1)

    def conflict(self):
        """notes.md changed on developer and in the own path, differently: a merge of origin/developer stops."""
        self.commit(self.own, 'notes.md', 'the own text\n')
        self.change_developer('notes.md', 'the text of developer\n')

    def resolver(self, done, lines):
        """A resolve callable that records its calls in self.calls and, when done, completes the merge with the
        message given (notes.md as the merge brought it); returns (done, lines)."""
        self.calls = []

        def resolve(path, message, theirs):
            """The stand-in of the caller's resolution."""
            self.calls.append((path, message, theirs))
            if done:
                git(path, 'checkout', '--theirs', '--', 'notes.md')
                git(path, 'add', 'notes.md')
                git(path, 'commit', '-q', '-m', message)
            return done, lines

        return resolve

    def test_merge_with_message_completes_the_item_files(self):
        """A merge with -m that stops: resolve called with the path, the message and what was merged in, its lines on
        stdout, exit 0, the merge committed with that message."""
        self.conflict()
        resolve = self.resolver(True, ['resolved: request:sample kept as origin/developer has it: notes.md'])
        code, out, err = self.run_in(self.own, ['git', 'merge', '-m', 'Merge developer', 'origin/developer'],
                                     resolve=resolve)  # fmt: skip
        self.assertEqual(code, 0, out + err)
        self.assertEqual(self.calls, [(self.own, 'Merge developer', 'origin/developer')])
        self.assertIn('resolved: request:sample kept as origin/developer has it: notes.md\n', out)
        self.assertEqual(git(self.own, 'log', '-1', '--format=%s'), 'Merge developer')
        self.assertIsNone(common.rev(self.own, 'MERGE_HEAD'))

    def test_merge_without_message_warns_and_stays_stopped(self):
        """A merge with no message that stops: the attention line, git's exit, resolve never called, the merge left
        stopped."""
        self.conflict()
        resolve = self.resolver(True, [])
        code, out, err = self.run_in(self.own, ['git', 'merge', '--no-edit', 'origin/developer'], resolve=resolve)
        self.assertEqual(code, 1, out + err)
        self.assertIn('attention: the merge stopped; with -m <message> the conflicts of the files of the index are '
                      'completed by the command, else resolve them by hand', err)  # fmt: skip
        self.assertEqual(self.calls, [])
        self.assertIsNotNone(common.rev(self.own, 'MERGE_HEAD'))

    def test_content_conflict_keeps_the_exit_of_git(self):
        """A resolution that cannot complete the merge: its lines on stderr, git's exit, the merge left stopped; with
        no resolve given, nothing is said."""
        self.conflict()
        lines = ['the merge in x stays stopped: paths left unmerged that are no file of an item of a merged index:',
                 '  notes.md (not the file of an item of an index)']  # fmt: skip
        resolve = self.resolver(False, lines)
        code, out, err = self.run_in(self.own, ['git', 'merge', '--message=Merge developer', 'origin/developer'],
                                     resolve=resolve)  # fmt: skip
        self.assertEqual(code, 1, out + err)
        self.assertIn('the merge in x stays stopped: paths left unmerged that are no file of an item of a merged '
                      'index:\n  notes.md (not the file of an item of an index)\n', err)  # fmt: skip
        self.assertNotIn('stays stopped', out)
        self.assertEqual(self.calls, [(self.own, 'Merge developer', 'origin/developer')])
        self.assertIsNotNone(common.rev(self.own, 'MERGE_HEAD'))
        git(self.own, 'merge', '--abort')
        code, out, err = self.run_in(self.own, ['git', 'merge', '-m', 'Merge developer', 'origin/developer'])
        self.assertEqual(code, 1, out + err)
        self.assertNotIn('attention', err)

    def test_a_clean_merge_never_calls_resolve(self):
        """A merge that runs clean: resolve never called, exit 0."""
        self.change_developer('README.md', '# billing-api v2\n')
        resolve = self.resolver(True, [])
        code, out, err = self.run_in(self.own, ['git', 'merge', '-m', 'Merge developer', 'origin/developer'],
                                     resolve=resolve)  # fmt: skip
        self.assertEqual((code, self.calls), (0, []), out + err)

    def test_merge_revs(self):
        """The revisions of a merge leave out its options and the value of -m or --message."""
        self.assertEqual(run.merge_revs(['--no-edit', '-m', 'x', 'origin/developer']), ['origin/developer'])
        self.assertEqual(run.merge_revs(['--message', 'x', '-mfoo', 'a', 'b']), ['a', 'b'])


class MergeWordsTest(unittest.TestCase):
    """The words of a git merge run reads: its message and how a revision is named in the lines of its resolution."""

    def test_merge_message_forms(self):
        """-m <v>, -m<v>, a group ending in m (the next word), a group with m inside (the rest), --message <v>,
        --message=<v>; the last one wins; none: None."""
        for args, want in (
            (['-m', 'one', 'origin/developer'], 'one'),
            (['-mone', 'origin/developer'], 'one'),
            (['-qm', 'one', 'origin/developer'], 'one'),
            (['-qmone', 'origin/developer'], 'one'),
            (['--message', 'one', 'origin/developer'], 'one'),
            (['--message=one', 'origin/developer'], 'one'),
            (['-m', 'one', '--message=two', 'origin/developer'], 'two'),
            (['--no-edit', 'origin/developer'], None),
            (['--no-ff', '-q', 'origin/developer'], None),
        ):
            with self.subTest(args=args):
                self.assertEqual(run.merge_message(args), want)

    def test_merge_label(self):
        """refs/remotes/ and refs/heads/ taken off; anything else as it is."""
        self.assertEqual(run.merge_label('refs/remotes/origin/developer'), 'origin/developer')
        self.assertEqual(run.merge_label('refs/heads/developer'), 'developer')
        self.assertEqual(run.merge_label('origin/developer'), 'origin/developer')
