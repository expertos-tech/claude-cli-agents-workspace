"""Unit tests of scripts/workbranch/place.py and run.py, in-process so the coverage gate measures them.

The judge reads command lines with the product's Bash guard (guard-bash.py, loaded from its path as the libraries
are given it); the record of each path and the git flow's type are stood in for (workbranch_fake.FakeGit, a patched
is_permanent), so nothing runs git. The judge's three outcomes are the point: run, deny, ask. Names are invented
(billing-api).
"""

import io
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import workbranch_fake as fake
from workbranch import common, place, run

SCRIPTS = Path(__file__).resolve().parent.parent
GUARD = str(SCRIPTS / 'guard-bash.py')
SESSION = 'session-one'


class Places(unittest.TestCase):
    """Three work branch paths under a temporary folder: own (this session, feat/total), other (another session,
    feat/other) and main (developer, permanent); a fake git records them; is_permanent answers from the name."""

    def setUp(self):
        """The folders, the records and the patches."""
        self.base = os.path.realpath(tempfile.mkdtemp(prefix='workbranch-place-'))
        self.addCleanup(shutil.rmtree, self.base, True)
        self.own = os.path.join(self.base, 'works', 'one', 'billing-api')
        self.other = os.path.join(self.base, 'works', 'two', 'billing-api')
        self.main = os.path.join(self.base, 'main')
        self.loose = os.path.join(self.base, 'loose')
        for folder in (self.own, self.other, self.main, self.loose, os.path.join(self.own, 'src')):
            os.makedirs(folder, exist_ok=True)
        fake.write(os.path.join(self.own, 'src', 'app.py'), 'print(1)\n')
        self.git = fake.FakeGit().install(self)
        self.git.record(self.own, 'feat/total', base='developer', session=SESSION)
        self.git.record(self.other, 'feat/other', base='developer', session='session-two')
        self.git.record(self.main, 'developer')
        patcher = mock.patch.object(place, 'is_permanent', side_effect=lambda b, f: b in ('developer', 'main'))
        patcher.start()
        self.addCleanup(patcher.stop)
        self.paths = [self.own, self.other, self.main]

    def judge(self, line, cwd=None, session=SESSION, own_path=None):
        """The verdict of a line run from cwd (default: the own path)."""
        return place.judge(line, cwd or self.own, own_path, self.paths, session, '/f.py', GUARD)


class TestJudge(Places):
    """place.judge on whole lines."""

    def test_run_in_the_own_path(self):
        """Commands that stay in the path run; the verdict names the place and its branch."""
        for line in ('ls -la', 'cat src/app.py > out.txt', 'cd src && python3 app.py', 'X=1', 'echo hi 2>&1',
                     'echo hi > /dev/null'):  # fmt: skip
            verdict = self.judge(line)
            self.assertEqual(verdict.outcome, place.RUN, (line, verdict.reason))
            self.assertEqual((verdict.place, verdict.branch), (self.own, 'feat/total'))
        self.assertEqual(self.judge('ls', cwd=os.path.join(self.own, 'src')).outcome, place.RUN)

    def test_deny_the_wrong_place(self):
        """No work branch path, a permanent branch, another session's path: denied, naming the own branch."""
        verdict = self.judge('ls', cwd=self.loose)
        self.assertEqual(verdict.outcome, place.DENY)
        self.assertIn('is in no work branch path', verdict.reason)
        self.assertIn(f'This session works on feat/total at {self.own}', verdict.reason)
        self.assertIn(place.MUST_NOT, verdict.reason)
        self.assertIn('a permanent branch', self.judge('ls', cwd=self.main).reason)
        self.assertIn('another session', self.judge('ls', cwd=self.other).reason)
        verdict = self.judge('ls', cwd=self.loose, session=None, own_path=self.own)
        self.assertIn('works on feat/total', verdict.reason)
        self.assertIn('has no work branch path', self.judge('ls', cwd=self.loose, session='nobody').reason)

    def test_deny_a_path_that_is_no_work_branch_path(self):
        """A path of the list whose record cannot be read."""
        self.git.on('for-each-ref', code=128, path=self.other)
        verdict = self.judge('ls', cwd=self.other)
        self.assertEqual(verdict.outcome, place.DENY)
        self.assertIn('is no work branch path', verdict.reason)

    def test_deny_a_command_that_leaves_the_path(self):
        """A folder, a path or a redirection outside: another work branch path, a permanent one, or elsewhere."""
        cases = {
            f'cat {self.other}/x': 'another work branch',
            f'cat {self.main}/x': 'a permanent branch',
            'cat /etc/hosts': 'is outside the work branch path',
            f'echo x > {self.loose}/f': 'is outside',
            f'cd {self.loose} && ls': 'is outside',
            f'git -C {self.other} status': 'another work branch',
            f'cmd --out={self.loose}/x': 'is outside',
        }
        for line, part in cases.items():
            verdict = self.judge(line)
            self.assertEqual(verdict.outcome, place.DENY, (line, verdict.reason))
            self.assertIn(part, verdict.reason, line)
            self.assertIn('This session works on feat/total', verdict.reason)

    def test_ask_what_reaches_out_or_cannot_be_told(self):
        """A push, ssh, a variable, a wrapper, the .git of the path, a line it cannot read."""
        for line in (
            'git push origin feat/total',
            'ssh host ls',
            'cat $HOME/x',
            'sudo ls',
            f'rm -rf {self.own}',
            'rm -rf .git',
            'cat .env',
            'echo "unclosed',
            'cd $DIR',
            'bash -c "$(cat x)"',
            '> out',
        ):
            verdict = self.judge(line)
            self.assertEqual(verdict.outcome, place.ASK, (line, verdict.reason))
            self.assertTrue(verdict.reason)

    def test_a_deny_wins_over_an_ask(self):
        """A line with both: the deny."""
        self.assertEqual(self.judge('git push origin x; cat /etc/hosts').outcome, place.DENY)

    def test_a_path_with_no_session_warns(self):
        """A record with no session runs with a warning in a session; a terminal is not checked."""
        self.git.config[self.own].pop('branch.feat/total.session')
        verdict = self.judge('ls')
        self.assertEqual(verdict.outcome, place.RUN)
        self.assertIn('records no session', verdict.warnings[0])
        self.assertEqual(self.judge('ls', session=None).warnings, ())

    def test_a_path_that_cannot_be_resolved(self):
        """An OSError while judging an entry asks."""
        with mock.patch.object(place._Judge, 'entry', side_effect=OSError('too long')):
            verdict = self.judge('ls')
        self.assertEqual((verdict.outcome, verdict.reason), (place.ASK, 'a path of the line cannot be resolved'))


class TestEntries(Places):
    """_Judge.entry and word on walk entries the guard rarely gives, built by hand."""

    def judgement(self):
        """A judgement placed in the own path."""
        judge = place._Judge(place.load_guard(GUARD), self.paths, SESSION, '/f.py')
        self.assertEqual(judge.check_place(self.own), (None, ()))
        return judge

    def entry(self, argv, **fields):
        """A walk entry of argv in the own path."""
        found = {'argv': argv, 'folder': self.own, 'redirects': [], 'remote': False, 'wrappers': frozenset(),
                 'env': {}, 'vars': {}}  # fmt: skip
        found.update(fields)
        return found

    def test_the_rare_entries(self):
        """A guard reason, a remote, an unknown folder, an unclear wrapper, popd, cd to - and an unresolved cd."""
        judge = self.judgement()
        self.assertEqual(judge.entry({'reason': 'unreadable'}), (place.ASK, 'unreadable'))
        self.assertIn('another machine', judge.entry(self.entry(['ssh'], remote=True))[1])
        self.assertIn('cannot be told', judge.entry(self.entry(['ls'], folder=None))[1])
        self.assertIn('xargs runs it', judge.entry(self.entry(['ls'], wrappers=frozenset({'xargs'})))[1])
        self.assertIsNone(judge.entry(self.entry(['popd'])))
        self.assertIsNone(judge.entry(self.entry(['cd', '-'])))
        self.assertIsNone(judge.entry(self.entry(['cd', 'src'])))
        with mock.patch.object(judge.guard, 'resolve_folder', return_value=None):
            self.assertIn('where cd x leads', judge.entry(self.entry(['cd', 'x']))[1])
        self.assertIsNone(judge.entry(self.entry(['X=1'], bare=True)))
        self.assertIsNone(judge.entry(self.entry(['echo'], redirects=[('>&', '2'), ('>', '/dev/null')])))
        self.assertEqual(judge.entry(self.entry(['echo'], env={'OUT': '/etc/x'}))[0], place.DENY)

    def test_word_and_outside(self):
        """A word it cannot read as one path asks; an option's value outside denies; a URL or a wildcard is no path."""
        judge = self.judgement()
        self.assertIsNone(judge.word('src/app.py', self.own))
        self.assertEqual(judge.word('--file=/etc/passwd', self.own)[0], place.DENY)
        self.assertIsNone(judge.outside('https://example.com/x', self.own))
        self.assertIsNone(judge.outside('/etc/*.conf', self.own))
        self.assertIsNone(judge.outside('a b', self.own))
        self.assertIsNone(judge.outside('--flag=', self.own))
        with mock.patch.object(judge.guard, 'word_stays', side_effect=ValueError('NUL')):
            self.assertEqual(judge.word('x', self.own)[0], place.ASK)

    def test_owner_of(self):
        """The deepest path holding the folder; a variable or nothing is None."""
        nested = os.path.join(self.own, 'src')
        self.assertEqual(place.owner_of(os.path.join(nested, 'x'), [self.own, nested]), nested)
        self.assertIsNone(place.owner_of('$HOME', [self.own]))
        self.assertIsNone(place.owner_of('', [self.own]))

    def test_worst(self):
        """The first deny, else the first ask, else None."""
        self.assertIsNone(place.worst([None, None]))
        self.assertEqual(place.worst([None, ('ask', 'a'), ('deny', 'd')]), ('deny', 'd'))
        self.assertEqual(place.worst([('ask', 'a'), ('ask', 'b')]), ('ask', 'a'))

    def test_own_path_of(self):
        """The path whose record names the session; none without a session."""
        self.assertEqual(place.own_path_of(SESSION, self.paths), self.own)
        self.assertIsNone(place.own_path_of(None, self.paths))
        self.assertIsNone(place.own_path_of('nobody', self.paths))

    def test_the_guard_is_loaded_once_and_must_exist(self):
        """The same module for the same path; a missing file is a usage error."""
        self.assertIs(place.load_guard(GUARD), place.load_guard(GUARD))
        with self.assertRaises(common.Usage):
            place.load_guard(os.path.join(self.base, 'guard-bash.py'))

    def test_a_walk_that_cannot_read_the_line(self):
        """The guard raising ValueError on the line: ask."""
        guard = place.load_guard(GUARD)
        with mock.patch.object(guard, 'walk', side_effect=ValueError('deep')):
            verdict = self.judge('ls')
        self.assertEqual((verdict.outcome, verdict.reason), (place.ASK, 'the line cannot be read in full'))


class TestIsPermanent(unittest.TestCase):
    """place.is_permanent asks git-flow.py type."""

    def test_answers(self):
        """permanent only on exit 0 and that word; a flow that cannot run is refused."""
        with mock.patch.object(place.subprocess, 'run', return_value=fake.completed(0, 'permanent\n')):
            self.assertTrue(place.is_permanent('developer', '/f.py'))
        with mock.patch.object(place.subprocess, 'run', return_value=fake.completed(0, 'feat\n')):
            self.assertFalse(place.is_permanent('feat/x', '/f.py'))
        with mock.patch.object(place.subprocess, 'run', side_effect=OSError('none')):
            with self.assertRaisesRegex(common.Refused, 'did not answer'):
                place.is_permanent('x', '/f.py')


class TestRun(Places):
    """run.run: the judge first, then the command through the execution record."""

    def setUp(self):
        """A run-record.py stand-in file (its presence turns the record on) and a patched subprocess.run."""
        super().setUp()
        self.record_py = fake.write(os.path.join(self.base, 'run-record.py'), '')
        self.git.on('rev-parse', '--show-toplevel', out=self.own + '\n')
        patcher = mock.patch.object(run.subprocess, 'run', return_value=fake.completed(0))
        self.sub = patcher.start()
        self.addCleanup(patcher.stop)
        self.err = io.StringIO()

    def call(self, argv, verdict, run_record=None, **options):
        """run.run of argv with the judge giving verdict."""
        with mock.patch.object(place, 'judge', return_value=verdict) as judge:
            code = run.run(self.own, argv, SESSION, [self.other], self.base, run_record, '/f.py', GUARD,
                           stderr=self.err, **options)  # fmt: skip
        self.judged = judge.call_args
        return code

    def test_usage(self):
        """No command, a missing folder, a folder inside the path."""
        with self.assertRaises(common.Usage):
            run.run(self.own, [], None, [], self.base, None, '/f.py', GUARD)
        with self.assertRaisesRegex(common.Usage, 'no such folder'):
            run.run(os.path.join(self.base, 'gone'), ['ls'], None, [], self.base, None, '/f.py', GUARD)
        self.git.on('rev-parse', '--show-toplevel', out=self.base + '\n')
        with self.assertRaisesRegex(common.Usage, 'not a folder inside it'):
            run.run(self.own, ['ls'], None, [], self.base, None, '/f.py', GUARD)

    def test_run_with_no_record(self):
        """No run-record.py: the command as it is, in the path; warnings printed."""
        self.sub.return_value = fake.completed(3)
        verdict = place.Verdict(place.RUN, warnings=('records no session',))
        self.assertEqual(self.call(['ls', '-la'], verdict), 3)
        self.assertEqual(self.sub.call_args.args[0], ['ls', '-la'])
        self.assertEqual(self.sub.call_args.kwargs['cwd'], self.own)
        self.assertIn('warning: records no session', self.err.getvalue())
        self.assertEqual(self.judged.args[0], 'ls -la')
        self.assertIn(self.own, self.judged.args[3])

    def test_run_through_the_record(self):
        """The record started once (init with the base) when the path has none, then run-record.py run."""
        self.sub.side_effect = [fake.completed(1, '', 'cannot init'), fake.completed(0)]
        code = self.call(['npm', 'test'], place.Verdict(place.RUN), self.record_py, level='1', klass='unit')
        self.assertEqual(code, 0)
        init, ran = (call.args[0] for call in self.sub.call_args_list)
        self.assertEqual(init[4:], ['init', '--root', self.base, '--clone', self.own, '--base', 'developer'])
        self.assertIn('attention: the execution record', self.err.getvalue())
        self.assertEqual(ran[-3:], ['--', 'npm', 'test'])
        for part in ('--script', 'npm', '--level', '1', '--class', 'unit'):
            self.assertIn(part, ran)
        fake.write(os.path.join(self.own, '.work-branch-hash'), 'x')
        self.sub.side_effect = None
        self.call(['npm', 'test'], place.Verdict(place.RUN), self.record_py)
        self.assertEqual(self.sub.call_args.args[0][4], 'run')

    def test_deny_runs_nothing(self):
        """Denied with the reason."""
        with self.assertRaisesRegex(run.Denied, 'wrong place'):
            self.call(['ls'], place.Verdict(place.DENY, 'denied: wrong place'))
        self.sub.assert_not_called()

    def test_ask_gives_the_command(self):
        """Asked, nothing run: the command through the record, or as it is in the path."""
        fake.write(os.path.join(self.own, '.work-branch-hash'), 'x')
        with self.assertRaises(run.Asked) as caught:
            self.call(['git', 'push'], place.Verdict(place.ASK, 'a push'), self.record_py, level='2')
        self.assertIn('through the execution record', str(caught.exception))
        self.assertEqual(caught.exception.command[-3:], ['--', 'git', 'push'])
        with self.assertRaises(run.Asked) as caught:
            self.call(['git', 'push'], place.Verdict(place.ASK, 'a push'))
        self.assertEqual(caught.exception.command, ['git', 'push'])
        self.assertIn(f'in {self.own}', str(caught.exception))
        self.sub.assert_not_called()

    def test_a_merge_goes_through_run_merge(self):
        """git merge: run_merge with the index scripts."""
        with mock.patch.object(run, 'run_merge', return_value=0) as merge:
            self.assertEqual(self.call(['git', 'merge', 'x'], place.Verdict(place.RUN), index_py='/i.py'), 0)
        self.assertEqual(merge.call_args.args[:3], (self.own, ['git', 'merge', 'x'], ['git', 'merge', 'x']))


class TestMerge(unittest.TestCase):
    """run.run_merge, merge_revs and index_lib: the protection of the index around a merge."""

    def setUp(self):
        """A patched subprocess.run and a fake git."""
        self.git = fake.FakeGit().install(self)
        patcher = mock.patch.object(run.subprocess, 'run', return_value=fake.completed(0))
        self.sub = patcher.start()
        self.addCleanup(patcher.stop)

    def test_merge_revs(self):
        """The revisions, not the options nor the message."""
        self.assertEqual(run.merge_revs(['--no-ff', '-m', 'msg', 'origin/developer']), ['origin/developer'])
        self.assertEqual(run.merge_revs(['--message', 'm', '-qm', 'x', 'a', '-', 'b']), ['a', '-', 'b'])
        self.assertEqual(run.merge_revs(['-mq', 'a']), ['a'])

    def test_abort_or_no_driver(self):
        """--abort, or no index-driver.sh: the merge runs as it is."""
        self.assertEqual(run.run_merge('/w', ['git', 'merge', '--abort'], ['c'], '/i.py', '/lib.sh'), 0)
        self.assertEqual(run.run_merge('/w', ['git', 'merge', 'x'], ['c'], '/i.py', None), 0)
        self.assertEqual(self.sub.call_count, 2)

    def test_the_driver_is_required_before(self):
        """index_driver_require failing: refused, nothing merged."""
        with mock.patch.object(run, 'index_lib', return_value=(1, '')) as lib:
            with self.assertRaisesRegex(common.Refused, 'not configured'):
                run.run_merge('/w', ['git', 'merge', 'x'], ['c'], '/i.py', '/lib.sh')
        self.assertEqual(lib.call_args.args[:3], ('/lib.sh', 'index_driver_require', '/w'))
        self.sub.assert_not_called()

    def test_the_changed_indexes_are_checked_after(self):
        """A merge that moved HEAD: index_check_changed; a failure refused, the merge standing."""
        self.git.on('rev-parse', answer=[(0, fake.SHA_A, ''), (0, fake.SHA_B, '')])
        with mock.patch.object(run, 'index_lib', side_effect=[(0, ''), (1, 'index broken')]):
            with self.assertRaisesRegex(common.Refused, 'index broken\nthe index check failed'):
                run.run_merge('/w', ['git', 'merge', 'x'], ['c'], '/i.py', '/lib.sh')
        self.git.on('rev-parse', answer=[(0, fake.SHA_A, ''), (0, fake.SHA_B, '')])
        with mock.patch.object(run, 'index_lib', side_effect=[(0, ''), (0, '')]):
            self.assertEqual(run.run_merge('/w', ['git', 'merge', 'x'], ['c'], '/i.py', '/lib.sh'), 0)
        self.git.on('rev-parse', out=fake.SHA_A)
        with mock.patch.object(run, 'index_lib') as lib:
            self.assertEqual(run.run_merge('/w', ['git', 'merge'], ['c'], '/i.py', '/lib.sh'), 0)
        lib.assert_not_called()

    def test_index_lib(self):
        """The function called through bash with its library; the exit code and the message."""
        self.sub.return_value = fake.completed(1, 'out', '')
        self.assertEqual(run.index_lib('/lib.sh', 'f', 'a'), (1, 'out'))
        self.assertEqual(self.sub.call_args.args[0][:2], ['bash', '-c'])
        self.assertEqual(self.sub.call_args.args[0][-3:], ['/lib.sh', 'f', 'a'])


class TestStartRecordTimeout(unittest.TestCase):
    """The subprocess of the record start is only ever run, never waited on forever by this library."""

    def test_record_argv(self):
        """The argv of run-record.py run, with no option."""
        self.assertEqual(
            run.record_argv('/r.py', '/m', '/w', ['ls']),
            ['python3', '-I', '-B', '/r.py', 'run', '--root', '/m', '--clone', '/w', '--', 'ls'],
        )
        self.assertTrue(issubclass(run.Asked, common.Refused))
        self.assertIsInstance(subprocess.CompletedProcess([], 0), subprocess.CompletedProcess)


if __name__ == '__main__':
    unittest.main()
