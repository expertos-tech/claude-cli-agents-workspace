"""Tests of the command line, workbranch/workbranch.py, run by its path as a caller runs it, on throwaway repositories
with a bare origin and a profile written for each test (entry_support.py). What the entry runs: record and the
profile's record_keys, run and run --level through the execution record, and the profile's test_points, locks and
points. Invented data only (billing-api)."""

import json
import os
import re

import helpers
from entry_support import BRANCH, EntryCase, OwnRoot
from helpers import git


class RecordCommandTest(EntryCase):
    """record: the keys of the record and the profile's record_keys; a legacy record adopted by status, push and
    close."""

    LEGACY = {'section': 'acme', 'keys': {'branch': 'branch', 'base': 'base', 'session': 'session',
                                          'pushed': 'pushed'}}  # fmt: skip

    def test_record_prints_and_sets(self):
        """open records start; record sets a key of the record and one of record_keys, prints them, removes one with
        key=; an unknown key is a usage error and nothing is written."""
        profile = self.write_profile('keys.json', record_keys=['fix', 'rc'])
        self.ok('open', BRANCH, profile=profile)
        path = self.path_of()
        start = git(self.origin, 'rev-parse', 'developer')
        self.assertEqual(git(path, 'config', '--local', f'branch.{BRANCH}.start'), start)
        self.assertIn('recorded: start=abc123', self.ok('record', 'invoice-total', 'start=abc123', profile=profile))
        self.assertEqual(git(path, 'config', '--local', f'branch.{BRANCH}.start'), 'abc123')
        self.ok('record', 'invoice-total', 'fix=2026-01-02-invoice', profile=profile)
        out = self.ok('record', 'invoice-total', 'fix', 'rc', 'start', profile=profile)
        self.assertEqual(out.splitlines(), ['fix=2026-01-02-invoice', 'rc=', 'start=abc123'])
        out = self.ok('record', 'invoice-total', profile=profile)
        self.assertIn(f'branch={BRANCH}', out)
        self.assertIn('base=developer', out)
        self.assertIn('fix=2026-01-02-invoice', out)
        self.assertIn('removed: fix', self.ok('record', 'invoice-total', 'fix=', profile=profile))
        self.assertEqual(git(path, 'config', '--local', f'branch.{BRANCH}.fix', check=False), '')
        code, _, err = self.wb('record', 'invoice-total', 'rc=1', 'unknown=1', profile=profile)
        self.assertEqual(code, 2, err)
        self.assertIn('not a key of the record: unknown', err)
        self.assertEqual(git(path, 'config', '--local', f'branch.{BRANCH}.rc', check=False), '')
        code, _, err = self.wb('record', 'invoice-total', 'fix=1')
        self.assertEqual(code, 2, err)

    def test_a_legacy_path_is_resumed_by_status_push_and_close(self):
        """A path whose record is only acme.* (an old command's, which names no scanner) is adopted by the first command
        that reads it: status shows its base, push and close work on its session and pushed sha, and what it pushes is
        scanned by the profile's scanner."""
        profile = self.write_profile('legacy.json', legacy_record=self.LEGACY)
        self.ok('open', BRANCH, session='s-1')
        path = self.path_of()
        for key in ('base', 'session', 'pushed', 'leave', 'scanner', 'kind', 'source', 'start'):
            value = git(path, 'config', '--local', f'branch.{BRANCH}.{key}', check=False)
            git(path, 'config', '--local', '--unset-all', f'branch.{BRANCH}.{key}', check=False)
            if key in ('base', 'session', 'pushed'):
                git(path, 'config', '--local', f'acme.{key}', value)
        git(path, 'config', '--local', 'acme.branch', BRANCH)
        pushed = git(path, 'config', '--local', 'acme.pushed')
        code, out, err = self.wb('status', 'invoice-total', profile=profile)
        self.assertEqual(code, 0, err)
        self.assertIn('base developer, ahead 0', out)
        self.assertEqual(err.splitlines(), [f'adopted: {path}: acme.* -> branch.{BRANCH}.*'])
        self.assertEqual(git(path, 'config', '--local', f'branch.{BRANCH}.session'), 's-1')
        self.assertEqual(git(path, 'config', '--local', f'branch.{BRANCH}.pushed'), pushed)
        self.assertEqual(git(path, 'config', '--local', 'acme.base'), 'developer')
        self.assertEqual(json.loads(git(path, 'config', '--local', f'branch.{BRANCH}.scanner')), [self.scan])
        self.script('scan.sh', 'exit 1')
        self.commit(path, 'rate.txt', 'rate\n')
        code, _, err = self.wb('push', 'invoice-total', profile=profile)
        self.assertEqual((code, self.on_remote()), (1, pushed), err)
        self.assertIn('a secret', err)
        self.script('scan.sh', 'exit 0')
        sha = self.commit(path, 'invoice.txt', 'total\n')
        self.assertEqual(self.on_remote(), sha)
        self.assertIn(f'pushed: {BRANCH} {sha[:12]}', self.ok('push', 'invoice-total', profile=profile))
        git(self.origin, 'update-ref', 'refs/heads/developer', sha)
        self.assertIn('closed: invoice-total', self.ok('close', 'invoice-total', profile=profile))

    def test_a_legacy_path_is_adopted_by_push_and_close_too(self):
        """With no status first, push adopts it and leaves; a dry-run close before writes nothing."""
        profile = self.write_profile('legacy.json', legacy_record={**self.LEGACY, 'default_base': 'developer'})
        self.ok('open', BRANCH)
        path = self.path_of()
        for key in ('base', 'session', 'pushed', 'scanner'):
            value = git(path, 'config', '--local', f'branch.{BRANCH}.{key}', check=False)
            git(path, 'config', '--local', '--unset-all', f'branch.{BRANCH}.{key}', check=False)
            if key in ('session', 'pushed') and value:
                git(path, 'config', '--local', f'acme.{key}', value)
        code, out, err = self.wb('close', 'invoice-total', profile=profile, dry_run=True)
        self.assertEqual(code, 0, out + err)
        self.assertIn('dry-run: would remove', out)
        self.assertIn(f'dry-run: would adopt: {path}: acme.* -> branch.{BRANCH}.*', err)
        self.assertEqual(git(path, 'config', '--local', f'branch.{BRANCH}.base', check=False), '')
        code, out, err = self.wb('push', 'invoice-total', profile=profile)
        self.assertEqual(code, 0, err)
        self.assertIn(f'adopted: {path}: acme.* -> branch.{BRANCH}.*', err)
        self.assertEqual(git(path, 'config', '--local', f'branch.{BRANCH}.base'), 'developer')


class RunTest(EntryCase):
    """run: the judge of place decides, the execution record keeps what ran."""

    def test_run_deny_and_ask(self):
        """A line that stays runs, its exit code passed through, recorded; a path outside is denied; a remote is
        refused with the recorded command; another session's work is denied."""
        self.ok('open', BRANCH, session='s-1')
        code, out, _ = self.wb('run', 'invoice-total', '--level', '1', '--', 'python3', '-c',
                               'print("billing-api ok"); raise SystemExit(3)', session='s-1')  # fmt: skip
        self.assertEqual((code, out), (3, 'billing-api ok\n'))
        steps = helpers.steps(self.root)
        self.assertEqual([(s['exit_code'], s['level']) for s in steps], [(3, 1)])
        code, _, err = self.wb('run', 'invoice-total', '--', 'touch', self.root + '/x', session='s-1')
        self.assertEqual(code, 1)
        self.assertTrue(err.startswith('denied: '), err)
        self.assertIn(f'This session works on {BRANCH}', err)
        self.assertFalse(os.path.exists(os.path.join(self.root, 'x')))
        code, _, err = self.wb('run', 'invoice-total', '--', 'git', 'push', session='s-1')
        self.assertEqual(code, 1)
        self.assertTrue(err.startswith('refused: '), err)
        self.assertIn(f'{helpers.RUN_RECORD} run --root {self.root}', err)
        code, _, err = self.wb('run', 'invoice-total', '--', 'ls', session='s-2')
        self.assertEqual(code, 1)
        self.assertIn('the work branch of another session', err)
        self.assertEqual(self.wb('run', 'invoice-total', '--', 'ls', session='s-1', dry_run=True)[0], 0)


class RunLevelTest(EntryCase):
    """run --level: what the execution record is given."""

    def setUp(self):
        """A work, and a profile whose execution record only writes the arguments it gets, one JSON list a line."""
        super().setUp()
        self.ok('open', BRANCH)
        self.log = os.path.join(self.base, 'recorder.log')
        recorder = os.path.join(self.base, 'recorder.py')
        with open(recorder, 'w', encoding='utf-8') as handle:
            handle.write(f'import json\nimport sys\n\nwith open({self.log!r}, "a", encoding="utf-8") as log:\n'
                         f'    log.write(json.dumps(sys.argv[1:]) + "\\n")\n')  # fmt: skip
        programs = {'git_flow': helpers.GIT_FLOW, 'guard_bash': helpers.GUARD_BASH, 'run_record': recorder,
                    'index_py': helpers.INDEX_PY, 'index_driver_lib': helpers.INDEX_DRIVER_LIB}  # fmt: skip
        self.recording = self.write_profile('recording.json', programs=programs)

    def given(self):
        """The arguments of each call of the execution record's run."""
        if not os.path.exists(self.log):
            return []
        with open(self.log, encoding='utf-8') as handle:
            return [argv for argv in map(json.loads, handle) if argv[0] == 'run']

    def test_a_number_or_production_is_given_as_it_is(self):
        """--level production and --level 2 reach the execution record as given."""
        for level in ('production', '2'):
            self.ok('run', 'invoice-total', '--level', level, '--', 'ls', profile=self.recording)
            self.assertEqual(self.given()[-1], ['run', '--root', self.root, '--clone', self.path_of(), '--script', 'ls',
                                                '--level', level, '--', 'ls'])  # fmt: skip

    def test_any_other_level_is_a_usage_error(self):
        """prod, 0, a negative number and a fraction: exit 2, nothing run."""
        for level in ('prod', '0', '-1', '1.5'):
            code, out, err = self.wb('run', 'invoice-total', '--level', level, '--', 'ls', profile=self.recording)
            self.assertEqual((code, out), (2, ''), (level, err))
            self.assertTrue(err.startswith('error: argument --level: '), err)
        self.assertEqual(self.given(), [])


class TestPointsTest(OwnRoot, EntryCase):
    """The profile's test_points: a shell command line run at each moment of a transition commit, from the repository
    it is made in (a data root of its own: the temporary clone of its remote), its output and exit code ignored."""

    MOMENTS = ('after_checks', 'after_operation', 'before_commit', 'before_push', 'at_push')

    def mover(self, once):
        """A shell command line that pushes another commit to origin's developer from a clone of its own: every time,
        or only the first time (once)."""
        other = os.path.join(self.base, 'other')
        git(self.base, 'clone', '-q', self.origin, other)
        flag = os.path.join(self.base, 'moved.flag')
        script = self.script('move.sh', (f'[ -e "{flag}" ] && exit 0\n' if once else '') + (
            f'touch "{flag}"\n'
            f'git -C "{other}" fetch -q origin\n'
            f'git -C "{other}" reset -q --hard origin/developer\n'
            f'git -C "{other}" commit -q --allow-empty -m "moved elsewhere"\n'
            f'git -C "{other}" push -q origin HEAD:refs/heads/developer'))  # fmt: skip
        return f'"{script}"'

    def test_each_moment_runs_once_in_order_from_the_repository(self):
        """Every moment set: each line runs once, in the order of the transition, from the temporary clone of the
        remote of the repository holding the data root; their output and a failing exit change nothing: the start is
        pushed as without them."""
        log = os.path.join(self.base, 'moments.log')
        lines = {m: f'printf "%s %s\\n" {m} "$(pwd -P)" >>"{log}"; echo noise; echo noise >&2; exit 7'
                 for m in self.MOMENTS}  # fmt: skip
        profile = self.write_profile('points.json', test_points=lines)
        code, out, err = self.wb('start', 'sample', profile=profile)
        self.assertEqual(code, 0, out + err)
        self.assertNotIn('noise', out + err)
        clone = re.escape(os.path.join(os.path.realpath(self.root), '.git', 'workbranch-moves.'))
        with open(log, encoding='utf-8') as handle:
            found = handle.read().splitlines()
        self.assertEqual([line.split(' ')[0] for line in found], list(self.MOMENTS))
        for line in found:
            self.assertRegex(line, rf' {clone}[^/]+/acme-data$')
        self.assertEqual(self.status_on_origin('sample'), 'doing')
        self.assertEqual(git(self.root, 'rev-parse', 'developer'), git(self.origin, 'rev-parse', 'developer'))

    def test_before_push_moving_the_remote_every_time_is_refused(self):
        """before_push moves origin's developer: the push is refused, the commit undone, made again once on the moved
        remote; moved again there: refused, rolled back, nothing of the start anywhere, as when the remote moves for
        real."""
        profile = self.write_profile('points.json', test_points={'before_push': self.mover(once=False)})
        code, out, err = self.wb('start', 'sample', profile=profile)
        self.assertEqual(code, 1, out + err)
        self.assertIn('origin/developer moved during the push: developer fast-forwarded to it', err)
        self.assertIn('origin/developer moved again during the push: rolled back; nothing was pushed', err)
        self.assertEqual(git(self.origin, 'log', '-1', '--format=%s', 'developer'), 'moved elsewhere')
        self.assertEqual(self.status_on_origin('sample'), 'to-do')
        self.assertNotIn('chore(requests): start sample', git(self.root, 'log', '--format=%s', 'developer'))
        self.assertTrue(os.path.isfile(os.path.join(self.data, 'requests', 'to-do', 'sample.md')))
        self.assertEqual(git(self.root, 'status', '--porcelain'), '')

    def test_before_push_moving_the_remote_once_is_made_again(self):
        """before_push moves origin's developer once: the first push refused and its commit undone, then made again
        on the moved remote and pushed."""
        profile = self.write_profile('points.json', test_points={'before_push': self.mover(once=True)})
        code, out, err = self.wb('start', 'sample', profile=profile)
        self.assertEqual(code, 0, out + err)
        self.assertIn('origin/developer moved during the push: developer fast-forwarded to it', err)
        self.assertEqual(git(self.origin, 'log', '-2', '--format=%s', 'developer').splitlines(),
                         ['chore(requests): start sample', 'moved elsewhere'])  # fmt: skip
        self.assertEqual(self.status_on_origin('sample'), 'doing')

    def test_a_profile_with_no_test_points_and_the_usage_errors(self):
        """No test_points: the start as before, nothing more printed; an unknown moment, a value that is not a
        non-empty string, or not an object: exit 2."""
        code, out, err = self.wb('start', 'sample')
        self.assertEqual(code, 0, out + err)
        self.assertEqual(err, '')
        for value in ({'at_merge': 'true'}, {'before_push': ['true']}, {'before_push': ' '}, ['before_push']):
            code, _, err = self.wb('status', profile=self.write_profile('bad.json', test_points=value))
            self.assertEqual(code, 2, (value, err))
            self.assertIn('the profile test_points is an object of: after_checks, after_operation, before_commit, '
                          'before_push, at_push', err)  # fmt: skip


class LocksTest(EntryCase):
    """The profile's locks with a program: held when the variable is set, else asked to the program (exit 1 releases
    them, any other exit or a program that cannot run holds them); seen on the pre-commit hook of a detached HEAD."""

    VARIABLE = 'BILLING_API_TEST_SESSION'

    def setUp(self):
        """A work opened, its HEAD detached, and the environment of the hooks without the variable."""
        super().setUp()
        self.ok('open', BRANCH)
        git(self.path_of(), 'switch', '-q', '--detach')
        self.env = {key: value for key, value in os.environ.items() if key != self.VARIABLE}
        self.lock = os.path.join(self.base, 'lock.sh')

    def pre_commit(self, locks, **env):
        """The pre-commit hook of the work's path run with a profile of those locks; returns (exit code, stderr)."""
        profile = self.write_profile('locks.json', locks=locks)
        code, _, err = self.wb('hook', 'pre-commit', self.path_of(), profile=profile, env={**self.env, **env})
        return code, err

    def test_the_program_decides_with_the_variable_unset(self):
        """Unset variable: the program's exit 0 holds the locks, exit 1 releases them, exit 3 holds them; a missing
        program holds them; the program runs from the profile's root, its path relative to it."""
        locks = {'env': self.VARIABLE, 'program': ['../lock.sh', 'session?']}
        for code, held in ((0, True), (1, False), (3, True)):
            self.script('lock.sh', f'pwd -P > "{self.base}/ran"; echo "$1" >> "{self.base}/ran"; exit {code}')
            done, err = self.pre_commit(locks)
            self.assertEqual(done, 1 if held else 0, (code, err))
            if held:
                self.assertIn(f'goes only on {BRANCH}', err)
            with open(os.path.join(self.base, 'ran'), encoding='utf-8') as handle:
                self.assertEqual(handle.read().split(), [os.path.realpath(self.root), 'session?'])
        os.remove(self.lock)
        done, err = self.pre_commit(locks)
        self.assertEqual(done, 1, err)
        self.assertIn(f'goes only on {BRANCH}', err)

    def test_the_variable_set_holds_them_without_the_program(self):
        """A variable set and not empty holds the locks and the program is not run; an empty one asks it."""
        self.script('lock.sh', f'touch "{self.base}/ran"; exit 1')
        locks = {'env': self.VARIABLE, 'program': [self.lock]}
        self.assertEqual(self.pre_commit(locks, **{self.VARIABLE: 'session-1'})[0], 1)
        self.assertFalse(os.path.exists(os.path.join(self.base, 'ran')))
        self.assertEqual(self.pre_commit(locks, **{self.VARIABLE: ''})[0], 0)
        self.assertTrue(os.path.exists(os.path.join(self.base, 'ran')))

    def test_the_forms_without_a_program_are_unchanged(self):
        """true and the variable set hold them; false and {"env"} with the variable unset release them; a wrong
        locks is exit 2."""
        self.assertEqual(self.pre_commit(True)[0], 1)
        self.assertEqual(self.pre_commit({'env': self.VARIABLE}, **{self.VARIABLE: '1'})[0], 1)
        self.assertEqual(self.pre_commit(False)[0], 0)
        self.assertEqual(self.pre_commit({'env': self.VARIABLE})[0], 0)
        for locks in ({'program': [self.lock]}, {'env': self.VARIABLE, 'program': []},
                      {'env': self.VARIABLE, 'program': self.lock}, {'env': self.VARIABLE, 'program': ['']},
                      {'env': self.VARIABLE, 'other': 1}, {'env': ''}, 'yes'):  # fmt: skip
            code, err = self.pre_commit(locks)
            self.assertEqual(code, 2, locks)
            self.assertIn('error: the profile locks is true, false, {"env": "<name>"} or', err)


class PointsTest(EntryCase):
    """The profile's points: the programs run after an open, before a close and under a status."""

    # A point program: says its arguments and its folder, writes point.txt into each path, exits with $EXIT_CODE of
    # the file exit-code beside it (0 when absent).
    BODY = (
        'here="$(cd "$(dirname "$0")" && pwd)"; echo "$(basename "$0" .sh): $* in $(pwd -P)"\n'
        'while [ $# -gt 0 ]; do case "$1" in --resume) shift ;; --request) shift 2 ;; *) break ;; esac; done\n'
        'shift; while [ $# -gt 1 ]; do echo point > "$1/point.txt"; shift 2; done\n'
        'exit "$(cat "$here/exit-code" 2>/dev/null || echo 0)"'
    )

    def setUp(self):
        """A profile whose points run the scripts after_open.sh, before_close.sh and status.sh of the base."""
        super().setUp()
        names = ('after_open', 'before_close', 'status')
        programs = {name: [self.script(f'{name}.sh', self.BODY)] for name in names}
        self.points = self.write_profile('points.json', points=programs)

    def fail_with(self, code):
        """Makes every point program exit with code."""
        with open(os.path.join(self.base, 'exit-code'), 'w', encoding='utf-8') as handle:
            handle.write(f'{code}\n')

    def test_after_open_writes_in_the_path(self):
        """after_open runs from the work's folder with --request, the work, the path and its branch, after the path
        is opened and linked, right before open's last line: the file it writes is there; its exit 1 is an attention
        line and open exits 0."""
        self.started('sample', profile=self.points)
        out = self.ok('open', 'feat/sample', '--request', 'sample', profile=self.points)
        path, folder = self.path_of('sample'), os.path.join(self.works, 'sample')
        line = f'after_open: --request sample sample {path} feat/sample in {os.path.realpath(folder)}'
        self.assertEqual(out.strip().splitlines()[-2:], [line, 'request: data/requests/doing/sample.md'])
        with open(os.path.join(path, 'point.txt'), encoding='utf-8') as handle:
            self.assertEqual(handle.read(), 'point\n')
        self.fail_with(1)
        code, out, err = self.wb('open', BRANCH, profile=self.points)
        self.assertEqual(code, 0, err)
        self.assertIn('attention: after_open: exit 1', err)
        self.assertIn(f'after_open: invoice-total {self.path_of()} {BRANCH}', out)
        self.assertTrue(os.path.isfile(os.path.join(self.path_of(), 'point.txt')))

    def test_after_open_on_a_resume(self):
        """An open that resumes a branch of the remote gives --resume."""
        self.ok('open', BRANCH)
        self.ok('discard', 'invoice-total')
        out = self.ok('open', BRANCH, '--resume', profile=self.points)
        self.assertIn(f'after_open: --resume invoice-total {self.path_of()} {BRANCH}', out)

    def test_after_open_on_a_reopen(self):
        """A reopen runs after_open last, never with --resume (even when --resume is given), with --request when it
        links one: the file it writes is in the path again."""
        self.started('sample', profile=self.points)
        self.ok('open', 'feat/sample', '--request', 'sample')
        path, folder = self.path_of('sample'), os.path.join(self.works, 'sample')
        out = self.ok('open', 'feat/sample', '--request', 'sample', '--resume', profile=self.points)
        self.assertIn('path: ../works/sample/billing-api (already open)', out)
        line = f'after_open: --request sample sample {path} feat/sample in {os.path.realpath(folder)}'
        self.assertEqual(out.strip().splitlines()[-2:], [line, 'request: data/requests/doing/sample.md'])
        self.assertTrue(os.path.isfile(os.path.join(path, 'point.txt')))
        out = self.ok('open', 'feat/sample', profile=self.points)
        point = f'after_open: sample {path} feat/sample in {os.path.realpath(folder)}'
        self.assertEqual(out.strip().splitlines()[-2:], [point, 'path: ../works/sample/billing-api (already open)'])

    def test_before_close_exit_1_and_the_work_goes(self):
        """before_close runs after the checks of close pass, before the folder goes: its exit 1 is an attention line,
        the work is removed; a close refused for what it would lose runs nothing; discard and start-over run it too."""
        self.ok('open', BRANCH)
        with open(os.path.join(self.path_of(), 'draft.txt'), 'w', encoding='utf-8') as handle:
            handle.write('draft\n')
        code, out, _ = self.wb('close', 'invoice-total', profile=self.points)
        self.assertEqual(code, 1)
        self.assertNotIn('before_close:', out)
        os.remove(os.path.join(self.path_of(), 'draft.txt'))
        self.fail_with(1)
        code, out, err = self.wb('close', 'invoice-total', profile=self.points)
        self.assertEqual(code, 0, err)
        self.assertIn(f'before_close: invoice-total {self.path_of()} {BRANCH}', out)
        self.assertIn('attention: before_close: exit 1 (above); the folder goes anyway', err)
        self.assertIn('closed: invoice-total', out)
        self.assertFalse(os.path.exists(os.path.join(self.works, 'invoice-total')))
        for command in ('discard', 'start-over'):
            self.ok('open', f'feat/{command}')
            out = self.ok(command, command, profile=self.points)
            self.assertIn(f'before_close: {command} {self.path_of(command)} feat/{command}', out)
            self.assertFalse(os.path.exists(os.path.join(self.works, command)))

    def test_status_prints_under_its_work(self):
        """status runs once per work, after its lines; its exit 1 is said."""
        self.ok('open', BRANCH)
        self.fail_with(1)
        code, out, err = self.wb('status', profile=self.points)
        self.assertEqual(code, 0, err)
        line = f'status: invoice-total {self.path_of()} {BRANCH}'
        self.assertEqual(out.count('status: invoice-total '), 1)
        self.assertLess(out.index('request=none'), out.index(line))
        self.assertIn('attention: status: invoice-total: exit 1', err)

    def test_dry_run_and_no_points(self):
        """--dry-run says what it would run and runs nothing; with no points nothing runs; a wrong points is exit 2."""
        out = self.ok('open', BRANCH, profile=self.points, dry_run=True)
        program = os.path.join(self.base, 'after_open.sh')
        self.assertIn(f'dry-run: would run after_open {program} invoice-total {self.path_of()} {BRANCH}', out)
        self.assertFalse(os.path.exists(self.works))
        out = self.ok('open', BRANCH)
        self.assertNotIn('after_open', out)
        self.assertFalse(os.path.exists(os.path.join(self.path_of(), 'point.txt')))
        out = self.ok('close', 'invoice-total', profile=self.points, dry_run=True)
        self.assertIn('dry-run: would run before_close ', out)
        self.assertTrue(os.path.isdir(self.path_of()))
        for points in ({'after_close': ['x']}, {'status': []}, {'status': 'x'}):
            code, _, err = self.wb('status', profile=self.write_profile('bad.json', points=points))
            self.assertEqual(code, 2, points)
            self.assertIn('error: the profile points is an object of: after_open, before_close, status', err)
