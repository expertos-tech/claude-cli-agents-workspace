"""Tests of the dates of the publications: release_basics.today by each clock at a moment where UTC and local time give
different days, the clock read from the profile's caller.publication.date, and what the publications date by it (the
name of a release path, the close program, the down program of a fix, the --date of the version program by session),
with the clock of the process and its time zone fixed, stand-ins and no repository made (command_support.py).
Everything runs in temporary folders.

Run: python3 -I components/scripts/aiwp-cmds/tests/test_command_dates.py [<TestCase>[.<test>]...]
"""

import datetime
import io
import os
import subprocess
import sys
import time
import types
import unittest
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from unittest import mock

TESTS = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path[:0] = [TESTS, os.path.join(os.path.dirname(TESTS), 'lib')]

import caller  # noqa: E402
import fix_publish  # noqa: E402
import promote_session  # noqa: E402
import release  # noqa: E402
import release_basics  # noqa: E402
import release_programs  # noqa: E402

# isort: split
from command_support import PublicationLab  # noqa: E402

UTC = datetime.timezone.utc
# 01:30 UTC on 2026-12-28, the hour of the parity that crossed midnight UTC: 2026-12-27 still, three hours behind UTC.
MOMENT = datetime.datetime(2026, 12, 28, 1, 30, tzinfo=UTC)
BEHIND = 'XYZ3'  # a POSIX time zone three hours behind UTC
AHEAD = 'XYZ-14'  # and one fourteen hours ahead of it


class Frozen(datetime.datetime):
    """A datetime whose now is MOMENT."""

    @classmethod
    def now(cls, tz=None):
        """MOMENT, in tz."""
        return MOMENT.astimezone(tz)


class Dates(PublicationLab):
    """The clock of the versions and of a release path's name."""

    def zone(self, name):
        """The time zone of this process set to name until the end of the test, then the one before."""
        self.addCleanup(time.tzset)
        patcher = mock.patch.dict(os.environ, {'TZ': name})
        patcher.start()
        self.addCleanup(patcher.stop)
        time.tzset()

    def frozen(self):
        """release_basics's clock stopped at MOMENT until the end of the test."""
        patcher = mock.patch.object(release_basics, 'datetime', types.SimpleNamespace(datetime=Frozen, timezone=UTC))
        patcher.start()
        self.addCleanup(patcher.stop)

    def dated(self, clock):
        """A release Context of the Lab's profile with caller.publication.date clock (None: the profile names none)."""
        self.data['caller']['publication'].pop('date', None)
        if clock is not None:
            self.data['caller']['publication']['date'] = clock
        self.save()
        return self.context()

    def test_the_day_by_each_clock(self):
        """A moment where UTC and local time give different days: utc, the default, says UTC's day; local the day of
        the time zone of the process (TZ), behind UTC and ahead of it; another clock is a ValueError."""
        self.zone(BEHIND)
        self.assertEqual(release_basics.today('utc', MOMENT), '2026-12-28')
        self.assertEqual(release_basics.today('local', MOMENT), '2026-12-27')
        self.assertEqual(release_basics.today(moment=MOMENT), '2026-12-28')
        self.zone(AHEAD)
        noon = datetime.datetime(2026, 12, 27, 12, 0, tzinfo=UTC)
        self.assertEqual(release_basics.today('utc', noon), '2026-12-27')
        self.assertEqual(release_basics.today('local', noon), '2026-12-28')
        for wrong in ('UTC', 'summer', ''):
            with self.assertRaises(ValueError):
                release_basics.today(wrong, noon)

    def test_today_dates_now(self):
        """With no moment, the day of now by the clock given: the clock of the process stopped, so never the hour the
        test runs."""
        self.zone(BEHIND)
        self.frozen()
        self.assertEqual((release_basics.today(), release_basics.today('local')), ('2026-12-28', '2026-12-27'))

    def test_the_clock_of_the_profile(self):
        """The context of a call reads the clock once from caller.publication.date: utc when the profile names none
        (or null), else the one named; a clock that is not utc or local is a wrong profile."""
        self.assertEqual(self.dated(None).clock, 'utc')
        for clock in ('utc', 'local'):
            self.assertEqual(self.dated(clock).clock, clock)
        self.data['caller']['publication']['date'] = None
        self.save()
        self.assertEqual(self.context().clock, 'utc')
        for wrong in ('UTC', 'summer', '', 3, ['local']):
            self.data['caller']['publication']['date'] = wrong
            self.save()
            with self.assertRaises(caller.Usage) as said:
                caller.Profile(self.profile)
            self.assertIn('"date": "utc"|"local"', str(said.exception))

    def test_what_the_publications_date_follows_the_clock(self):
        """At 01:30 UTC, three hours behind UTC: the close program, the down program of a fix and the name of a release
        path (promote qa --open, a dry run with stand-ins) say 2026-12-28 by utc and 2026-12-27 by local."""
        self.zone(BEHIND)
        self.frozen()
        self.data['caller']['publication']['fix'] = {'down': ['python3', 'down.py', 'down']}
        self.data['caller']['publication']['version']['by'] = 'session'
        src = os.path.join(self.root, 'projects', 'acme')
        for clock, day in (('utc', '2026-12-28'), ('local', '2026-12-27')):
            ctx = self.dated(clock)
            with open(release_programs.close_program(ctx, src, {'label': '1.0.0', 'maps': ''}, None),
                      encoding='utf-8') as handle:  # fmt: skip
                self.assertTrue(handle.read().endswith(f' 1.0.0 {day} -\n'), clock)
            with mock.patch.object(release_programs, 'git', return_value=subprocess.CompletedProcess([], 1)):
                path = release_programs.down_program(ctx, src, ['v1.0.1'])
            with open(path, encoding='utf-8') as handle:
                self.assertTrue(handle.read().endswith(f' --fix v1.0.1 --date {day} "$@"\n'), clock)
            self.assertEqual(self.release_path(clock), f'{day}-promote-qa')

    def test_the_version_program_is_given_the_date(self):
        """By session, the versions the version program writes are dated by the call's clock: --date of write, the
        day of the release path's name too (promote qa --open), and of fix (bugfix plan); at 01:30 UTC, three hours
        behind UTC, by local: 2026-12-27. Stand-ins for the remote, workbranch and the version program."""
        self.zone(BEHIND)
        self.frozen()
        self.data['caller']['publication']['version']['by'] = 'session'
        ctx, said, ran = self.dated('local'), [], []

        def answer(words):
            """The status of the remote, the release path opened, else the version program's plan."""
            said.append(words)
            if 'status' in words:
                return 0, 'way down: none\n', ''
            if 'open' in words:
                return 0, 'opened: a release path for qa at /w/release\n', ''
            return 0, 'tags=vm1.0.0-rc.1\n', ''

        def refused(words):
            """The version program's fix, failing once its words are kept."""
            said.append(words)
            return 1, '', ''

        fetched, fix = subprocess.CompletedProcess([], 0), ('fix-qa/login', 'qa', [[{'path': '/w/fix'}, '/w']])
        with ExitStack() as stack:
            stack.enter_context(mock.patch.object(promote_session, 'git', return_value=fetched))
            stack.enter_context(mock.patch.object(promote_session, 'captured', side_effect=answer))
            stack.enter_context(mock.patch.object(promote_session, 'remote_tip', side_effect=lambda _r, _o, b: b))
            stack.enter_context(mock.patch.object(promote_session, 'shows', side_effect=lambda w: ran.append(w) or 1))
            stack.enter_context(mock.patch.object(ctx, 'flow', return_value='flow.json'))
            stack.enter_context(mock.patch.object(fix_publish, 'fix_paths', return_value=fix))
            stack.enter_context(mock.patch.object(fix_publish, 'captured', side_effect=refused))
            stack.enter_context(redirect_stdout(io.StringIO()))
            stack.enter_context(redirect_stderr(io.StringIO()))
            with self.assertRaises(release_basics.Exit):
                promote_session.session_open(ctx, [], 'qa')
            opened = next(words for words in said if 'open' in words)
            self.assertEqual(opened[opened.index('--work') + 1], '2026-12-27-promote-qa')
            self.assertEqual((ran[0][ran[0].index('write') + 1], ran[0][-2:]), ('qa', ['--date', '2026-12-27']))
            with self.assertRaises(release_basics.Exit):
                fix_publish.session_fix_plan(ctx, '2026-12-27-login')
            fixed = said[-1]
            given = ['fix', 'qa', '--repo', ctx.root, '--path', '/w/fix', '--date', '2026-12-27']
            self.assertEqual(fixed[fixed.index('fix') :], given)

    def release_path(self, clock):
        """The release path promote qa --open would open, a dry run of the Lab's profile dated by clock, its fetch,
        status and version plan stood in for."""
        ctx = release.Context(caller.Profile(self.profile), '', True, True)
        self.addCleanup(ctx.close)
        self.assertEqual(ctx.clock, clock)

        def answer(words):
            """The status of the remote, then the version program's plan."""
            return (0, 'way down: none\n', '') if 'status' in words else (0, 'tags=vm1.0.0-rc.1\n', '')

        out, fetched = io.StringIO(), subprocess.CompletedProcess([], 0)
        with ExitStack() as stack:
            stack.enter_context(mock.patch.object(promote_session, 'git', return_value=fetched))
            stack.enter_context(mock.patch.object(promote_session, 'captured', side_effect=answer))
            stack.enter_context(mock.patch.object(promote_session, 'remote_tip', side_effect=lambda _r, _o, b: b))
            stack.enter_context(mock.patch.object(ctx, 'flow', return_value='flow.json'))
            stack.enter_context(redirect_stdout(out))
            self.assertEqual(promote_session.session_open(ctx, [], 'qa'), 0)
        said = out.getvalue()
        self.assertIn(' at developer developer for vm1.0.0-rc.1', said)
        return said.split('would open the release path ', 1)[1].split(' ', 1)[0]


if __name__ == '__main__':
    unittest.main()
