"""Unit tests of scripts/changelog-update.py, in-process so the coverage gate measures them.

The numbering and the check run on texts with the dates given; the reads of a repository (the dates of the history,
the file at a ref, the command line) are proven on one throwaway repository built once for the class, when git is on
the machine. Names are invented (acme, billing-api).
"""

import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location('changelog_update', SCRIPTS / 'changelog-update.py')
cu = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(cu)

HEAD = """# Changelog

All notable changes are documented here.

## [Unreleased]

"""

# AC-1: the newest section 0.29.1, and in the Unreleased, oldest first, a minor, a patch and a patch group.
BACKLOG = (
    HEAD
    + """### Invoice totals (patch)

#### Fixed

- The total of an invoice rounds half up.

### Export layout (patch)

#### Changed

- The export names its columns.

### Invoice export (minor)

- Product: invoices export as CSV.

#### Added

- Export of invoices
  as CSV.
- Export of credit notes.

## [0.29.1] - 2026-12-01

**Billing fixes**.

### Fixed

- The tax of a credit note.

## [0.29.0] - 2026-11-20

**Billing**.

### Added

- Invoices.
"""
)

DATES = {
    '- Export of invoices': '2026-12-02',
    '- Export of credit notes.': '2026-12-03',
    '- The export names its columns.': '2026-12-05',
    '- The total of an invoice rounds half up.': '2026-11-30',
}


def run(*argv):
    """Runs main in-process; returns (exit code, stdout, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cu.main(list(argv))
    return code, out.getvalue(), err.getvalue()


class Numbering(unittest.TestCase):
    """number: the versions, the dates, the sections and the mark."""

    def setUp(self):
        """Numbers the backlog of AC-1."""
        self.text, self.report = cu.number(BACKLOG, DATES, '2026-12-10')

    def test_versions_from_the_oldest_up(self):
        """AC-1: the minor 0.30.0, then the patches 0.30.1 and 0.30.2, newest on top."""
        found = [(v['version'], v['size'], v['title']) for v in self.report['versions']]
        self.assertEqual(
            found,
            [
                ('0.30.2', 'patch', 'Invoice totals'),
                ('0.30.1', 'patch', 'Export layout'),
                ('0.30.0', 'minor', 'Invoice export'),
            ],
        )
        self.assertEqual((self.report['base'], self.report['top']), ('0.29.1', '0.30.2'))
        headings = [line for line in self.text.splitlines() if line.startswith('## [')]
        self.assertEqual(
            headings,
            [
                '## [Unreleased]',
                '## [0.30.2] - 2026-12-05',
                '## [0.30.1] - 2026-12-05',
                '## [0.30.0] - 2026-12-02',
                '## [0.29.1] - 2026-12-01',
                '## [0.29.0] - 2026-11-20',
            ],
        )

    def test_dates_never_go_back(self):
        """BR-5: a group whose first entry is older than the version below it takes that version's date."""
        self.assertEqual(self.report['versions'][0]['date'], '2026-12-05')

    def test_section_form(self):
        """AC-1: the title in bold, the summary, the categories as ###, the entries unchanged."""
        section = self.text.split('## [0.30.0] - 2026-12-02\n', 1)[1].split('## [0.29.1]', 1)[0]
        self.assertEqual(
            section,
            '\n**Invoice export**.\n\n- Product: invoices export as CSV.\n\n### Added\n\n- Export of invoices\n'
            '  as CSV.\n- Export of credit notes.\n\n',
        )

    def test_the_mark(self):
        """AC-1, BR-6: the Unreleased holds only the mark, naming the newest version."""
        unreleased = self.text.split('## [Unreleased]\n', 1)[1].split('## [0.30.2]', 1)[0]
        self.assertEqual(
            unreleased,
            '\n### Changelog update (patch)\n\n#### Changed\n\n- Changelog last version updated to: 0.30.2.\n\n',
        )

    def test_the_older_sections_unchanged(self):
        """The sections released before stay as they were."""
        self.assertTrue(self.text.endswith(BACKLOG[BACKLOG.index('## [0.29.1]') :]))

    def test_an_entry_not_committed_is_dated_today(self):
        """An entry with no date in the history is dated today."""
        _, report = cu.number(BACKLOG, {}, '2026-12-10')
        self.assertEqual({v['date'] for v in report['versions']}, {'2026-12-10'})

    def test_the_mark_is_replaced_never_numbered(self):
        """AC-3: the mark of an earlier run and two new groups: only the two are numbered, and the mark names the new
        top."""
        first, _ = cu.number(BACKLOG, DATES, '2026-12-10')
        new = '### Credit notes (minor)\n\n#### Added\n\n- Credit notes.\n\n### Exports (patch)\n\n#### Fixed\n\n' \
              '- The export date.\n\n'  # fmt: skip
        again = first.replace('## [Unreleased]\n\n', '## [Unreleased]\n\n' + new, 1)
        text, report = cu.number(again, {}, '2026-12-11')
        self.assertEqual([v['version'] for v in report['versions']], ['0.31.0', '0.30.3'])
        self.assertIn('- Changelog last version updated to: 0.31.0.', text)
        self.assertEqual(text.count('### Changelog update (patch)'), 1)
        self.assertEqual(cu.check_texts(again, text)[0], [])

    def test_nothing_to_number(self):
        """AC-4 (the engine): an Unreleased with only the mark, or empty, numbers nothing."""
        with self.assertRaises(cu.Nothing):
            cu.number(self.text, {}, '2026-12-10')
        with self.assertRaises(cu.Nothing):
            cu.number(HEAD + '## [0.1.0] - 2026-01-01\n', {}, '2026-12-10')

    def test_category_form_refused(self):
        """An Unreleased in the category form is one version /promote qa sizes: refused."""
        with self.assertRaises(cu.Refused):
            cu.number(HEAD + '### Fixed\n\n- A fix.\n', {}, '2026-12-10')

    def test_open_cycle_refused(self):
        """A candidate above the newest final is a cycle in QA: refused."""
        text = BACKLOG.replace('## [0.29.1] - 2026-12-01', '## [0.30.0-rc.1] - 2026-12-01', 1)
        with self.assertRaises(cu.Refused):
            cu.number(text, {}, '2026-12-10')

    def test_no_final_section_starts_from_zero(self):
        """No numbered section: the base is 0.0.0."""
        _, report = cu.number(HEAD + '### Invoices (minor)\n\n#### Added\n\n- Invoices.\n', {}, '2026-12-10')
        self.assertEqual(report['top'], '0.1.0')

    def test_crlf_kept(self):
        """The line ends of the file are kept."""
        text, _ = cu.number(BACKLOG.replace('\n', '\r\n'), DATES, '2026-12-10')
        self.assertNotIn('\n', text.replace('\r\n', ''))


class Check(unittest.TestCase):
    """check: the numbered file against the file before."""

    def setUp(self):
        """The numbered text of AC-1."""
        self.text, _ = cu.number(BACKLOG, DATES, '2026-12-10')

    def problems(self, text):
        """The reasons of the problems of text against the backlog."""
        return [reason for _, reason in cu.check_texts(BACKLOG, text)[0]]

    def test_ok(self):
        """AC-2: the numbered file passes."""
        self.assertEqual(cu.check_texts(BACKLOG, self.text), ([], ['0.30.0', '0.30.1', '0.30.2']))

    def test_a_gap(self):
        """AC-2: a gap."""
        found = self.problems(self.text.replace('## [0.30.2]', '## [0.30.3]', 1))
        self.assertIn('0.30.3 is not 0.30.2, the patch after 0.30.1', found)

    def test_a_repeat(self):
        """AC-2: a repeated version."""
        found = self.problems(self.text.replace('## [0.30.2]', '## [0.30.1]', 1))
        self.assertIn('0.30.1 repeats the version below it', found)

    def test_a_changed_major(self):
        """AC-2: a changed major."""
        found = self.problems(self.text.replace('## [0.30.0]', '## [1.0.0]', 1))
        self.assertIn('1.0.0 changes the major of 0.29.1', found)

    def test_a_date_going_back(self):
        """AC-2: a date going back."""
        found = self.problems(self.text.replace('## [0.30.2] - 2026-12-05', '## [0.30.2] - 2026-12-04', 1))
        self.assertIn('0.30.2: the date 2026-12-04 goes back from 2026-12-05', found)

    def test_a_lost_entry(self):
        """AC-2: a lost entry, with its line."""
        result = cu.check_texts(BACKLOG, self.text.replace('- Export of credit notes.\n', '', 1))[0]
        self.assertEqual(result[0][1], 'an entry of Invoice export was lost: - Export of credit notes.')
        self.assertTrue(self.text.splitlines()[result[0][0]].startswith('## [0.30.0]'))

    def test_a_duplicated_entry(self):
        """A duplicated entry, at its line."""
        found = self.problems(self.text.replace('- Export of credit notes.\n', '- Export of credit notes.\n' * 2, 1))
        self.assertIn('duplicated: - Export of credit notes.', found)

    def test_a_moved_entry(self):
        """An entry moved to another version."""
        moved = self.text.replace('- The export names its columns.\n', '', 1).replace(
            '- The total of an invoice rounds half up.\n',
            '- The total of an invoice rounds half up.\n- The export names its columns.\n',
            1,
        )
        found = self.problems(moved)
        self.assertIn('not an entry of the group Invoice totals: - The export names its columns.', found)

    def test_title_and_headings(self):
        """A missing bold title and an unknown heading."""
        found = self.problems(self.text.replace('**Invoice totals**.', 'Invoice totals', 1).replace(
            '### Added', '### Notes', 1))  # fmt: skip
        self.assertTrue(any(r.startswith('the title of 0.30.2') for r in found))
        self.assertTrue(any(r.startswith('### Notes: a released section') for r in found))

    def test_the_mark_and_the_older_sections(self):
        """A wrong mark and a changed older section."""
        found = self.problems(self.text.replace('updated to: 0.30.2.', 'updated to: 0.30.1.', 1).replace(
            '- The tax of a credit note.', '- The tax.', 1))  # fmt: skip
        self.assertIn('the sections released before the numbering changed', found)
        self.assertTrue(any('Changelog update' in r for r in found))

    def test_nothing_numbered(self):
        """A file compared with itself after a numbering: nothing was numbered."""
        self.assertTrue(cu.check_texts(self.text, self.text)[0])


LOG = (
    '\x002026-12-02\n'
    'diff --git a/CHANGELOG.md b/CHANGELOG.md\n'
    '+++ b/CHANGELOG.md\n'
    '@@ -5,0 +6,3 @@\n'
    '+### Invoice export (minor)\n'
    '+- Export of invoices as CSV files with their headers and totals.\n'
    '+- Credit notes\n'
    '+  in the export.\n'
    '\x002026-12-06\n'
    '--- a/CHANGELOG.md\n'
    '@@ -6,1 +6,1 @@\n'
    '-- Export of invoices as CSV files with their headers and totals.\n'
    '+- Export of invoices as CSV files with headers and totals.\n'
    '-- Credit notes\n'
    '-  in the export.\n'
    '+- Credit notes in the export, with tax.\n'
    '+- Something new and unrelated.\n'
)


class FakeGit:
    """A gf.Git with canned answers: (code, output) per first argument after the options."""

    answers = {}

    def __init__(self, repo):
        """Refuses a repository the answers do not know, as gf.Git does."""
        self.repo = repo
        if repo == 'not-a-repo':
            raise cu.Usage(f'--repo is not a git repository: {repo}')

    def run(self, *args, data=None):
        """The canned answer of the git command."""
        name = next(a for a in args if not a.startswith('--'))
        return self.answers.get(name, (1, ''))


class History(unittest.TestCase):
    """The dates of the history and the reads of git, with a fake git."""

    def setUp(self):
        """Replaces gf.Git with the fake one."""
        patcher = mock.patch.object(cu.gf, 'Git', FakeGit)
        patcher.start()
        self.addCleanup(patcher.stop)
        FakeGit.answers = {'log': (0, LOG), 'rev-parse': (0, os.getcwd() + '\n')}

    def test_dates_and_rewrites(self):
        """A line keeps the date it entered; a rewrite keeps the date of the entry it rewrote; another is new."""
        dates = cu.added_dates('.', 'HEAD', 'CHANGELOG.md')
        self.assertEqual(dates['### Invoice export (minor)'], '2026-12-02')
        self.assertEqual(dates['- Export of invoices as CSV files with headers and totals.'], '2026-12-02')
        self.assertEqual(dates['- Credit notes in the export, with tax.'], '2026-12-02')
        self.assertEqual(dates['- Something new and unrelated.'], '2026-12-06')

    def test_git_log_fails(self):
        """A git log that fails is a refusal."""
        FakeGit.answers['log'] = (128, '')
        with self.assertRaises(cu.Refused):
            cu.added_dates('.', 'nope', 'CHANGELOG.md')

    def test_words_and_joined(self):
        """The words of 4 letters or more; an entry joined with its continuation lines."""
        self.assertEqual(cu.words('- The CSV of an Invoice export.'), {'invoice', 'export'})
        self.assertEqual(cu.joined(['- One', '  two', '### Head', '  three']),
                         [['- One', '- One two'], ['### Head', '### Head'], ['  three', '  three']])  # fmt: skip

    def test_resolve(self):
        """A path inside the repository, relative or absolute; one outside refused; a repository git refuses."""
        top = os.getcwd()
        self.assertEqual(cu.resolve(top, 'CHANGELOG.md'), (os.path.join(top, 'CHANGELOG.md'), 'CHANGELOG.md'))
        self.assertEqual(cu.resolve(top, os.path.join(top, 'a', 'CHANGELOG.md'))[1], 'a/CHANGELOG.md')
        with self.assertRaises(cu.Usage):
            cu.resolve(top, '/etc/hosts')
        FakeGit.answers['rev-parse'] = (128, '')
        with self.assertRaises(cu.Usage):
            cu.resolve(top, 'CHANGELOG.md')

    def test_shown(self):
        """The file at a revision as bytes decoded, its line ends kept; a missing one refused; git that cannot run."""
        done = subprocess.CompletedProcess([], 0, stdout=b'a\r\nb\n', stderr=b'')
        with mock.patch.object(cu.subprocess, 'run', return_value=done):
            self.assertEqual(cu.shown('.', 'HEAD', 'CHANGELOG.md'), 'a\r\nb\n')
        done = subprocess.CompletedProcess([], 128, stdout=b'', stderr=b'')
        with mock.patch.object(cu.subprocess, 'run', return_value=done), self.assertRaises(cu.Refused):
            cu.shown('.', 'HEAD', 'CHANGELOG.md')
        with mock.patch.object(cu.subprocess, 'run', side_effect=OSError('no git')), self.assertRaises(cu.Refused):
            cu.shown('.', 'HEAD', 'CHANGELOG.md')


class CommandLine(unittest.TestCase):
    """main with the reads of git replaced: number, --write, --at, --json, check, the exits."""

    def setUp(self):
        """A folder with the backlog of AC-1; resolve, the dates and the file at a revision replaced."""
        self.folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.folder, True)
        self.path = os.path.join(self.folder, 'CHANGELOG.md')
        Path(self.path).write_text(BACKLOG, encoding='utf-8')
        for name, value in (('resolve', lambda repo, changelog: (self.path, 'CHANGELOG.md')),
                            ('added_dates', lambda repo, ref, rel: DATES),
                            ('shown', lambda repo, ref, rel: BACKLOG)):  # fmt: skip
            patcher = mock.patch.object(cu, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_number_read_only_then_written_then_checked(self):
        """Read only by default; --write writes; check passes; --json of check; then nothing to number."""
        code, out, _ = run('number', '--repo', self.folder, '--today', '2026-12-10', 'CHANGELOG.md')
        self.assertEqual(code, 0)
        self.assertIn('0.30.0  2026-12-02  minor  Invoice export  (3 entries)', out)
        self.assertIn('CHANGELOG.md: read only, from 0.29.1 to 0.30.2', out)
        self.assertEqual(Path(self.path).read_text(encoding='utf-8'), BACKLOG)
        code, out, _ = run('number', '--repo', self.folder, '--at', 'origin/developer', '--json', 'CHANGELOG.md')
        self.assertEqual((code, json.loads(out)['changelog']), (0, 'CHANGELOG.md'))
        self.assertEqual(run('number', '--repo', self.folder, '--write', 'CHANGELOG.md')[0], 0)
        code, out, _ = run('check', '--repo', self.folder, 'CHANGELOG.md')
        self.assertEqual((code, out.strip()), (0, 'CHANGELOG.md: ok (3 versions, 0.30.0 to 0.30.2)'))
        code, out, _ = run('check', '--repo', self.folder, '--json', 'CHANGELOG.md')
        self.assertEqual(json.loads(out)['problems'], [])
        code, out, _ = run('number', '--repo', self.folder, 'CHANGELOG.md')
        self.assertEqual(code, cu.EXIT_NOTHING)
        self.assertIn('nothing written', out)

    def test_check_finds_problems(self):
        """check prints each problem with its line and exits 1."""
        Path(self.path).write_text(BACKLOG.replace('## [Unreleased]', '## [0.30.0] - 2026-12-01'), encoding='utf-8')
        code, out, _ = run('check', '--repo', self.folder, 'CHANGELOG.md')
        self.assertEqual(code, cu.EXIT_REFUSED)
        self.assertIn('CHANGELOG.md:1: no ## [Unreleased] section', out)

    def test_refused_and_usage(self):
        """A category form refused; a bad date, a bad option and --at with --write are usage errors."""
        Path(self.path).write_text(HEAD + '### Fixed\n\n- A fix.\n', encoding='utf-8')
        code, _, err = run('number', '--repo', self.folder, 'CHANGELOG.md')
        self.assertEqual(code, cu.EXIT_REFUSED)
        self.assertIn('category form', err)
        self.assertEqual(run('number', '--repo', self.folder, '--today', '2026-13-40', 'CHANGELOG.md')[0], 2)
        self.assertEqual(run('number', '--bad', 'CHANGELOG.md')[0], cu.EXIT_USAGE)
        self.assertEqual(run('number', '--repo', self.folder, '--at', 'HEAD', '--write', 'CHANGELOG.md')[0], 2)


@unittest.skipUnless(shutil.which('git'), 'git is not installed')
class Repository(unittest.TestCase):
    """The reads of git and the command line, on one throwaway repository."""

    @classmethod
    def setUpClass(cls):
        """One repository: the changelog with two groups committed on two days, then rewritten on a third."""
        cls.folder = tempfile.mkdtemp()
        cls.repo = os.path.join(cls.folder, 'billing-api')
        os.makedirs(cls.repo)
        cls.git('init', '-q', '-b', 'developer')
        cls.git('config', 'user.email', 'dev@example.com')
        cls.git('config', 'user.name', 'Dev')
        base = HEAD + '## [0.29.1] - 2026-12-01\n\n**Billing fixes**.\n\n### Fixed\n\n- The tax of a credit note.\n'
        group_a = ('### Invoice export (minor)\n\n#### Added\n\n- Export of invoices as CSV files with their '
                   'headers and totals.\n\n')  # fmt: skip
        group_b = '### Invoice totals (patch)\n\n#### Fixed\n\n- The total of an invoice rounds half up.\n\n'
        cls.commit(base.replace('## [0.29.1]', group_a + '## [0.29.1]'), '2026-12-02T10:00:00')
        cls.commit(base.replace('## [0.29.1]', group_b + group_a + '## [0.29.1]'), '2026-12-04T10:00:00')
        rewritten = group_a.replace('CSV files with their headers and totals', 'CSV files with headers and totals')
        cls.commit(base.replace('## [0.29.1]', group_b + rewritten + '## [0.29.1]'), '2026-12-06T10:00:00')

    @classmethod
    def tearDownClass(cls):
        """Removes the repository."""
        shutil.rmtree(cls.folder, ignore_errors=True)

    @classmethod
    def git(cls, *args, date=None):
        """Runs git in the repository."""
        env = dict(os.environ, GIT_AUTHOR_DATE=date or '', GIT_COMMITTER_DATE=date or '') if date else None
        subprocess.run(['git', *args], cwd=cls.repo, check=True, capture_output=True, env=env)

    @classmethod
    def commit(cls, text, date):
        """Writes the changelog and commits it on that date."""
        Path(cls.repo, 'CHANGELOG.md').write_text(text, encoding='utf-8')
        cls.git('add', 'CHANGELOG.md')
        cls.git('commit', '-q', '-m', 'docs(changelog): unreleased entries', date=date)

    def test_dates_of_the_history(self):
        """The date a line entered, a rewritten entry keeping the date of the one it rewrote."""
        dates = cu.added_dates(self.repo, 'HEAD', 'CHANGELOG.md')
        self.assertEqual(dates['- The total of an invoice rounds half up.'], '2026-12-04')
        self.assertEqual(dates['- Export of invoices as CSV files with headers and totals.'], '2026-12-02')

    def test_number_check_and_nothing(self):
        """The command line: read only, --json, --write, check, then nothing to number."""
        before = Path(self.repo, 'CHANGELOG.md').read_text(encoding='utf-8')
        code, out, _ = run('number', '--repo', self.repo, '--today', '2026-12-10', 'CHANGELOG.md')
        self.assertEqual(code, 0)
        self.assertIn('0.30.1  2026-12-04  patch  Invoice totals  (1 entries)', out)
        self.assertEqual(Path(self.repo, 'CHANGELOG.md').read_text(encoding='utf-8'), before)
        Path(self.repo, 'CHANGELOG.md').write_text('changed in the checkout\n', encoding='utf-8')
        code, out, _ = run('number', '--repo', self.repo, '--at', 'HEAD', '--json', 'CHANGELOG.md')
        Path(self.repo, 'CHANGELOG.md').write_text(before, encoding='utf-8')
        self.assertEqual(json.loads(out)['top'], '0.30.1')
        code, out, _ = run('number', '--repo', self.repo, '--write', 'CHANGELOG.md')
        self.assertEqual(code, 0)
        self.assertIn('written, from 0.29.1 to 0.30.1', out)
        code, out, _ = run('check', '--repo', self.repo, 'CHANGELOG.md')
        self.assertEqual((code, out.strip()), (0, 'CHANGELOG.md: ok (2 versions, 0.30.0 to 0.30.1)'))
        code, out, _ = run('number', '--repo', self.repo, 'CHANGELOG.md')
        self.assertEqual(code, cu.EXIT_NOTHING)
        Path(self.repo, 'CHANGELOG.md').write_text(before, encoding='utf-8')

    def test_errors(self):
        """Usage errors, a refusal and the help."""
        self.assertEqual(run('number', '--repo', self.folder, 'CHANGELOG.md')[0], cu.EXIT_USAGE)
        self.assertEqual(run('number', '--repo', self.repo, '/etc/hosts')[0], cu.EXIT_USAGE)
        self.assertEqual(run('number', '--repo', self.repo, '--today', '10/12', 'CHANGELOG.md')[0], cu.EXIT_USAGE)
        self.assertEqual(run('check', '--repo', self.repo, '--ref', 'nope', 'CHANGELOG.md')[0], cu.EXIT_REFUSED)
        written = run('number', '--repo', self.repo, '--at', 'HEAD', '--write', 'CHANGELOG.md')
        self.assertEqual(written[0], cu.EXIT_USAGE)
        self.assertEqual(run('--help')[0], cu.EXIT_OK)
        self.assertEqual(run()[0], cu.EXIT_USAGE)


if __name__ == '__main__':
    unittest.main()
