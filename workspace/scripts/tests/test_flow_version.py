"""Unit tests of scripts/flow-version.py, in-process so the coverage gate measures them.

The rules run on texts and tag lists, and the reads of a repository on an in-memory reader (FakeReader), so they are
measured where git is not installed; the class that reads a real repository is proven on throwaway repositories with
a bare remote when git is on the machine. Names are invented (acme, billing-api, billing-sdk).
"""

import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location('flow_version', SCRIPTS / 'flow-version.py')
fv = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(fv)
VERSIONS = {'candidate': 'vX.Y.Z-rc.N', 'final': 'vX.Y.Z', 'not_versions': ['ai-workspace-migration/*']}

CHANGELOG = """# Changelog

All notable changes are documented here.

## [Unreleased]

### Fixed

- The total of an invoice.

### Added

- Export of invoices
  as CSV.

## [1.2.0] - 2026-01-10

### Added

- Invoices.
"""


def fmt(*names):
    """The Format of a list of tag names, with the defaults of the flow."""
    return fv.tag_format(names, VERSIONS)


def run(*argv, stdin=None):
    """Runs main in-process; returns (exit code, stdout, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    patch = mock.patch.object(fv.sys, 'stdin', io.StringIO(stdin)) if stdin is not None else contextlib.nullcontext()
    with patch, contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = fv.main(list(argv))
    return code, out.getvalue(), err.getvalue()


class TestTags(unittest.TestCase):
    """Version tags and the format of a repository (BR-13)."""

    def test_tags_parse_in_any_prefix_and_marker(self):
        """A final, a candidate in each marker, and what is not a version."""
        tag = fv.parse_tag('v1.2.3-rc.4')
        self.assertEqual(
            (tag.prefix, tag.version, tag.marker, tag.number, tag.candidate), ('v', (1, 2, 3), '-rc.', 4, True)
        )
        self.assertEqual(fv.parse_tag('billing-api-2.0.0').prefix, 'billing-api-')
        self.assertEqual(fv.parse_tag('1.0.0rc2').marker, 'rc')
        self.assertFalse(fv.parse_tag('v1.0.0').candidate)
        for name in ('latest', 'v1.2', 'v1.2.3-beta.1', 'v01.2.3', 'app2-1.0'):
            self.assertIsNone(fv.parse_tag(name), name)

    def test_with_no_tags_the_defaults_of_the_flow(self):
        """No version tag: vX.Y.Z and vX.Y.Z-rc.N from git-flow.json."""
        found = fmt('ai-workspace-migration/0.1.0', 'latest')
        self.assertEqual(found.source, 'defaults')
        self.assertEqual(found.candidate_tag((1, 0, 0), 1), 'v1.0.0-rc.1')
        self.assertEqual(found.describe()['last_final'], None)

    def test_the_format_already_in_use_is_kept(self):
        """BR-13: the prefix and marker of the newest tags; no new convention."""
        found = fmt('release-1.0.0', 'release-1.1.0', 'release-1.1.0-RC1', 'v0.1.0')
        self.assertEqual((found.prefix, found.marker, found.source), ('release-', '-RC', 'tags'))
        self.assertEqual(found.candidate_tag((1, 2, 0), 3), 'release-1.2.0-RC3')
        self.assertEqual(found.candidate_label((1, 2, 0), 3), '1.2.0-RC3')
        self.assertEqual(fmt('2.0.0', '1.0.0').final_tag((2, 1, 0)), '2.1.0')
        self.assertEqual(fmt('api-1.0.0').candidate_tag((1, 1, 0), 1), 'api-1.1.0-rc.1')

    def test_a_tie_of_prefixes_takes_the_highest_version(self):
        """One tag of each prefix: the prefix of the highest version."""
        self.assertEqual(fmt('a-1.0.0', 'b-2.0.0').prefix, 'b-')

    def test_last_tags_and_the_open_cycle(self):
        """The highest final, the highest candidate (rc.10 above rc.9) and the cycle above the final."""
        found = fmt('v1.0.0', 'v1.1.0-rc.9', 'v1.1.0-rc.10', 'v1.0.0-rc.1')
        self.assertEqual(
            found.describe(),
            {
                'format': {'final': 'vX.Y.Z', 'candidate': 'vX.Y.Z-rc.N'},
                'format_from': 'tags',
                'last_final': 'v1.0.0',
                'last_candidate': 'v1.1.0-rc.10',
                'open_cycle': '1.1.0',
            },
        )
        self.assertIsNone(fmt('v1.1.0', 'v1.1.0-rc.2').describe()['open_cycle'])

    def test_a_switch_of_prefix_is_followed_and_never_reuses_a_number(self):
        """W-1: 1.x.0 then v1.3.0: the format of the newest tag, the last final and the cycle read every prefix."""
        found = fmt('1.0.0', '1.1.0', '1.2.0', 'v1.3.0', 'v1.4.0-rc.1')
        self.assertEqual(
            found.describe(),
            {
                'format': {'final': 'vX.Y.Z', 'candidate': 'vX.Y.Z-rc.N'},
                'format_from': 'tags',
                'last_final': 'v1.3.0',
                'last_candidate': 'v1.4.0-rc.1',
                'open_cycle': '1.4.0',
            },
        )
        data = fv.propose(CHANGELOG, found)
        self.assertEqual((data['version'], data['candidate_tag'], data['cycle']), ('1.4.0', 'v1.4.0-rc.2', 'same'))
        for version in ('1.3.0', '1.2.1'):
            with self.assertRaises(fv.Refused):
                fv.propose(CHANGELOG, found, version)
        mixed = fmt('v1.2.0', 'v1.2.0-rc.1', 'v1.3.0-rc.1', '1.3.0-rc.2')
        self.assertEqual((mixed.prefix, mixed.last(True).name), ('v', '1.3.0-rc.2'))
        self.assertEqual(fv.propose(CHANGELOG, mixed)['candidate_tag'], 'v1.3.0-rc.3')
        self.assertEqual(fmt('1.3.0', 'v1.3.0', 'v1.2.0').last(False).name, 'v1.3.0')
        self.assertEqual(fmt('v1.0.0-rc.1', '1.1.0rc1', '1.1.0').marker, 'rc')

    def test_a_malformed_template_refuses(self):
        """A template of git-flow.json with no X.Y.Z or no N."""
        with self.assertRaises(fv.Refused):
            fv.tag_format([], dict(VERSIONS, final='v1'))
        with self.assertRaises(fv.Refused):
            fv.tag_format([], dict(VERSIONS, candidate='vX.Y.Z-rc'))


class TestBump(unittest.TestCase):
    """The bump by categories (BR-13, BR-14)."""

    def test_each_category(self):
        """Removed or BREAKING: minor, never major; Added, Changed or another: minor; only Fixed, Security,
        Deprecated: patch."""
        self.assertEqual(fv.bump_of([('Removed', ['- x'])])[0], 'minor')
        self.assertEqual(fv.bump_of([('Fixed', ['- BREAKING: the API'])])[0], 'minor')
        self.assertTrue(fv.is_breaking([('Fixed', ['- BREAKING: the API'])]))
        self.assertFalse(fv.is_breaking([('Added', ['- x'])]))
        self.assertEqual(fv.bump_of([('Added', ['- x']), ('Fixed', ['- y'])])[0], 'minor')
        self.assertEqual(fv.bump_of([('Changed', ['- x'])])[0], 'minor')
        self.assertEqual(fv.bump_of([('', ['- x'])]), ('minor', '(no category)'))
        self.assertEqual(fv.bump_of([('Fixed', ['- x']), ('Security', ['- y']), ('Deprecated', ['- z'])])[0], 'patch')
        self.assertEqual(fv.bump((1, 2, 3), 'major'), (2, 0, 0))
        self.assertEqual(fv.bump((1, 2, 3), 'minor'), (1, 3, 0))
        self.assertEqual(fv.bump((1, 2, 3), 'patch'), (1, 2, 4))


class TestParse(unittest.TestCase):
    """Reading a changelog (A-5)."""

    def test_sections_and_their_kinds(self):
        """Unreleased, numbered Unreleased, candidate, final and other; entries per category, continuations kept."""
        text = (
            '# C\n\n## [2.0.0] - Unreleased\n\n- Loose.\n\n### Added\n\n- A\n  more.\n\n'
            '## [1.1.0-rc.2] - 2026-02-01\n\n### Fixed\n\n- F.\n\n## [1.0.0] - 2026-01-01\n\n## [Notes]\n\ntext\n'
        )
        sections = fv.parse_changelog(text)
        self.assertEqual([s['kind'] for s in sections], ['unreleased', 'candidate', 'final', 'other'])
        self.assertEqual(sections[0]['entries'], {'(no category)': 1, 'Added': 1})
        self.assertEqual(sections[0]['version'], '2.0.0')
        self.assertEqual(sections[1]['date'], '2026-02-01')
        self.assertEqual(sections[2]['entries'], {})
        self.assertEqual(fv.categories(['### Added\n', '- A\n', '  more\n'])[0][1], ['- A\n  more'])
        self.assertEqual(fv.parse_changelog('## Unreleased\n\n- x\n')[0]['kind'], 'unreleased')


class TestPropose(unittest.TestCase):
    """The next candidate (BR-13 to BR-15)."""

    def test_proposed_from_the_last_final_tag(self):
        """Added on v1.2.0: 1.3.0-rc.1, with its reason."""
        data = fv.propose(CHANGELOG, fmt('v1.2.0', 'v1.2.0-rc.1'))
        self.assertEqual((data['version'], data['rc'], data['candidate_tag']), ('1.3.0', 1, 'v1.3.0-rc.1'))
        self.assertEqual((data['candidate_label'], data['final_tag'], data['cycle']), ('1.3.0-rc.1', 'v1.3.0', 'new'))
        self.assertIn('minor of last final tag v1.2.0', data['reason'])

    def test_a_new_rc_of_the_same_cycle_never_reuses_a_tag(self):
        """BR-15: rc.10 after rc.9 of the cycle in QA; a gap in the numbers is never filled."""
        text = CHANGELOG.replace(
            '## [1.2.0] - 2026-01-10', '## [1.3.0-rc.9] - 2026-02-01\n\n### Added\n\n- A.\n\n## [1.2.0] - 2026-01-10'
        )
        tags = ['v1.2.0'] + [f'v1.3.0-rc.{n}' for n in (1, 2, 9)]
        data = fv.propose(text.replace('### Added\n\n- Export', '### Fixed\n\n- Export', 1), fmt(*tags))
        self.assertEqual((data['version'], data['rc'], data['cycle']), ('1.3.0', 10, 'same'))
        self.assertIn('the cycle in QA keeps 1.3.0', data['reason'])

    def test_a_bump_above_the_cycle_starts_a_new_version(self):
        """A Removed entry in a minor cycle keeps the cycle; the major the human asked for: 2.0.0-rc.1."""
        text = CHANGELOG.replace('### Fixed', '### Removed', 1)
        data = fv.propose(text, fmt('v1.2.0', 'v1.3.0-rc.2'))
        self.assertEqual((data['version'], data['rc'], data['bump']), ('1.3.0', 3, 'minor'))
        data = fv.propose(text, fmt('v1.2.0', 'v1.3.0-rc.2'), major=True)
        self.assertEqual((data['version'], data['rc'], data['bump']), ('2.0.0', 1, 'major'))

    def test_the_version_given(self):
        """--version wins with the bump of the changes in the reason; never back, never a released version."""
        data = fv.propose(CHANGELOG, fmt('v1.2.0'), '1.2.1')
        self.assertEqual(data['version'], '1.2.1')
        self.assertIn('given (--version)', data['reason'])
        with self.assertRaises(fv.Refused) as caught:
            fv.propose(CHANGELOG, fmt('v1.2.0'), '1.2.0')
        self.assertIn('never goes back', str(caught.exception))
        with self.assertRaises(fv.Refused) as caught:
            fv.propose(CHANGELOG, fmt('v1.2.0', 'v1.4.0-rc.1'), '1.3.0')
        self.assertIn('the cycle in QA (1.4.0)', str(caught.exception))
        with self.assertRaises(fv.Usage):
            fv.propose(CHANGELOG, fmt('v1.2.0'), '1.3')

    def test_a_released_version_is_never_proposed(self):
        """BR-15: the final tag of a version exists: that version and any below it are refused."""
        for version in ('1.3.0', '1.2.5'):
            with self.assertRaises(fv.Refused):
                fv.propose(CHANGELOG, fmt('v1.2.0', 'v1.3.0'), version)
        self.assertEqual(fv.propose(CHANGELOG, fmt('v1.2.0', 'v1.3.0'))['version'], '1.4.0')

    def test_without_tags_the_changelog_or_zero(self):
        """No final tag: the newest final section; none: 0.0.0."""
        self.assertEqual(fv.propose(CHANGELOG, fmt())['version'], '1.3.0')
        self.assertIn('newest final section [1.2.0]', fv.propose(CHANGELOG, fmt())['reason'])
        alone = '# C\n\n## [Unreleased]\n\n### Fixed\n\n- x\n'
        self.assertEqual(fv.propose(alone, fmt())['version'], '0.0.1')

    def test_a_changelog_numbered_above_its_last_tag(self):
        """A changelog update numbers versions with no tag: next starts above them, as to-rc does."""
        grouped = CHANGELOG.replace('### Fixed', '### Export (minor)\n\n#### Fixed', 1)
        for log in (CHANGELOG, grouped.replace('### Added', '#### Added', 1)):
            found = fv.propose(log, fmt('v0.1.0'))
            self.assertEqual(found['candidate_tag'], 'v1.3.0-rc.1')
            self.assertIn('newest final section [1.2.0] (above the last final tag v0.1.0)', found['reason'])
            self.assertIn('## [1.3.0-rc.1]', fv.to_rc(log, found['candidate_label'], '2026-01-02')[0])

    def test_the_numbered_unreleased_is_read(self):
        """A-5: ## [X.Y.Z] - Unreleased counts as Unreleased."""
        text = CHANGELOG.replace('## [Unreleased]', '## [1.3.0] - Unreleased')
        self.assertEqual(fv.propose(text, fmt('v1.2.0'))['version'], '1.3.0')

    def test_nothing_to_release(self):
        """An empty or missing Unreleased: refused."""
        for text in ('# C\n\n## [Unreleased]\n\n## [1.0.0] - 2026-01-01\n\n- x\n', '# C\n'):
            with self.assertRaises(fv.Refused) as caught:
                fv.propose(text, fmt('v1.0.0'))
            self.assertIn('nothing to release', str(caught.exception))


class TestMajor(unittest.TestCase):
    """A major increment only when the human asked for it (BR-13, BR-14, the owner's decision of 2026-12-05)."""

    BREAKING = CHANGELOG.replace('- The total of an invoice.', '- BREAKING: the total of an invoice is in cents.')
    REMOVED = CHANGELOG.replace('### Fixed', '### Removed', 1)

    def test_a_breaking_entry_proposes_a_minor_with_the_note(self):
        """BREAKING: 1.3.0, bump minor, the note that a major needs the human's request, never a way to take it."""
        data = fv.propose(self.BREAKING, fmt('v1.2.0'))
        self.assertEqual((data['version'], data['bump'], data['note']), ('1.3.0', 'minor', fv.BREAKING_NOTE))
        self.assertIn("a major increment needs the human's explicit request", data['note'])
        self.assertNotIn('--major', data['note'])
        only_fixed = '# C\n\n## [Unreleased]\n\n### Fixed\n\n- BREAKING: the API.\n\n## [1.2.0] - 2026-01-10\n'
        self.assertEqual(fv.propose(only_fixed, fmt('v1.2.0'))['version'], '1.3.0')
        self.assertIsNone(fv.propose(CHANGELOG, fmt('v1.2.0'))['note'])

    def test_a_removed_entry_proposes_a_minor_with_the_note(self):
        """Removed: 1.3.0 with the note."""
        data = fv.propose(self.REMOVED, fmt('v1.2.0'))
        self.assertEqual((data['version'], data['bump'], data['note']), ('1.3.0', 'minor', fv.BREAKING_NOTE))

    def test_a_version_of_a_higher_major_needs_the_flag(self):
        """--version 2.0.0: refused naming the rule without --major, taken with it."""
        for version in ('2.0.0', '3.1.0'):
            with self.assertRaises(fv.Refused) as caught:
                fv.propose(self.BREAKING, fmt('v1.2.0'), version)
            self.assertIn(fv.MAJOR_RULE, str(caught.exception))
        data = fv.propose(self.BREAKING, fmt('v1.2.0'), '2.0.0', major=True)
        self.assertEqual((data['version'], data['bump'], data['note']), ('2.0.0', 'major', None))
        self.assertIn('given (--version, --major)', data['reason'])

    def test_the_flag_alone_takes_the_next_major(self):
        """--major alone: X+1.0.0 of the last final, whatever the categories."""
        data = fv.propose(CHANGELOG, fmt('v1.2.0', 'v1.2.0-rc.1'), major=True)
        self.assertEqual((data['version'], data['rc'], data['candidate_tag']), ('2.0.0', 1, 'v2.0.0-rc.1'))
        self.assertIn('major of last final tag v1.2.0: asked (--major)', data['reason'])

    def test_the_flag_with_a_version_of_the_same_major_is_a_usage_error(self):
        """--major --version 1.3.0: not a major increment."""
        with self.assertRaises(fv.Usage):
            fv.propose(CHANGELOG, fmt('v1.2.0'), '1.3.0', major=True)

    def test_no_release_yet_follows_the_same_rule(self):
        """0.x and no version at all: 1.0.0 only with --major."""
        for tags, minor in (('v0.4.0',), '0.5.0'), ((), '0.1.0'):
            self.assertEqual(fv.propose(self.REMOVED.replace('## [1.2.0]', '## [Notes]'), fmt(*tags))['version'], minor)
            with self.assertRaises(fv.Refused):
                fv.propose(CHANGELOG.replace('## [1.2.0]', '## [Notes]'), fmt(*tags), '1.0.0')
            young = CHANGELOG.replace('## [1.2.0]', '## [0.4.0]')
            self.assertEqual(fv.propose(young, fmt(*tags), major=True)['version'], '1.0.0')
        self.assertEqual(fv.propose(CHANGELOG, fmt(), major=True)['version'], '2.0.0')
        self.assertEqual(fv.propose('## [Unreleased]\n\n- x\n', fmt(), major=True)['version'], '1.0.0')

    def test_an_open_major_cycle_is_kept(self):
        """A 2.0.0 cycle in QA (already asked for): the next rc keeps it, with no flag and no note."""
        data = fv.propose(self.BREAKING, fmt('v1.2.0', 'v2.0.0-rc.1'))
        self.assertEqual((data['version'], data['rc'], data['note']), ('2.0.0', 2, None))
        self.assertEqual(fv.propose(CHANGELOG, fmt('v1.2.0', 'v2.0.0-rc.1'), '2.0.0')['rc'], 2)

    def test_to_rc_of_a_higher_major_needs_the_flag(self):
        """to-rc 2.0.0-rc.1 above [1.2.0]: refused without --major, done with it; an open 2.0.0 cycle goes on."""
        with self.assertRaises(fv.Refused) as caught:
            fv.to_rc(self.BREAKING, '2.0.0-rc.1', '2026-12-05')
        self.assertIn(fv.MAJOR_RULE, str(caught.exception))
        first, note = fv.to_rc(self.BREAKING, '2.0.0-rc.1', '2026-12-05', major=True)
        self.assertIn('released as [2.0.0-rc.1]', note)
        later = first.replace('## [Unreleased]\n', '## [Unreleased]\n\n### Fixed\n\n- x\n', 1)
        for major in (False, True):
            self.assertIn('renamed in place', fv.to_rc(later, '2.0.0-rc.2', '2026-12-06', major)[1])
        with self.assertRaises(fv.Usage):
            fv.to_rc(CHANGELOG, '1.3.0-rc.1', '2026-12-05', major=True)


class TestToRc(unittest.TestCase):
    """Unreleased to a candidate section (BR-14, A-5)."""

    def test_unreleased_becomes_the_candidate_with_an_empty_unreleased_on_top(self):
        """Only the heading changes; the preamble and the other sections stay byte for byte."""
        text, note = fv.to_rc(CHANGELOG, '1.3.0-rc.1', '2026-12-05')
        expected = CHANGELOG.replace('## [Unreleased]\n', '## [Unreleased]\n\n## [1.3.0-rc.1] - 2026-12-05\n')
        self.assertEqual(text, expected)
        self.assertIn('released as [1.3.0-rc.1]', note)

    def test_the_numbered_unreleased_is_written_as_unreleased(self):
        """A-5: the old numbered heading leaves; only ## [Unreleased] is written."""
        old = CHANGELOG.replace('## [Unreleased]', '## [1.3.0] - Unreleased')
        text, _ = fv.to_rc(old, '1.3.0-rc.1', '2026-12-05')
        self.assertNotIn('- Unreleased', text)
        self.assertTrue(
            text.startswith(
                '# Changelog\n\nAll notable changes are documented here.\n\n## [Unreleased]\n\n## [1.3.0-rc.1]'
            )
        )

    def test_a_new_rc_of_the_same_cycle_renames_the_section_in_place(self):
        """BR-14: the candidate section takes the new label and the new entries, first in each category."""
        first, _ = fv.to_rc(CHANGELOG, '1.3.0-rc.1', '2026-12-05')
        later = first.replace(
            '## [Unreleased]\n', '## [Unreleased]\n\n### Fixed\n\n- The rounding.\n\n### Security\n\n- A header.\n', 1
        )
        text, note = fv.to_rc(later, '1.3.0-rc.2', '2026-12-09')
        self.assertIn('renamed in place', note)
        self.assertNotIn('1.3.0-rc.1', text)
        self.assertEqual(text.count('## [Unreleased]'), 1)
        rc2 = text.split('## [1.3.0-rc.2] - 2026-12-09\n')[1].split('## [1.2.0]')[0]
        self.assertEqual(
            rc2,
            '\n### Added\n\n- Export of invoices\n  as CSV.\n\n'
            '### Fixed\n\n- The rounding.\n- The total of an invoice.\n\n'
            '### Security\n\n- A header.\n\n',
        )
        self.assertTrue(text.endswith('## [1.2.0] - 2026-01-10\n\n### Added\n\n- Invoices.\n'))

    def test_again_after_it_ran_changes_nothing(self):
        """BR-28: the label is there and Unreleased is empty: the same text, a note."""
        first, _ = fv.to_rc(CHANGELOG, '1.3.0-rc.1', '2026-12-05')
        text, note = fv.to_rc(first, '1.3.0-rc.1', '2026-12-05')
        self.assertEqual(text, first)
        self.assertIn('already done', note)

    def test_a_label_already_used_with_new_entries_is_refused(self):
        """BR-15: a new publication gets a new number."""
        first, _ = fv.to_rc(CHANGELOG, '1.3.0-rc.1', '2026-12-05')
        later = first.replace('## [Unreleased]\n', '## [Unreleased]\n\n### Fixed\n\n- x\n', 1)
        with self.assertRaises(fv.Refused) as caught:
            fv.to_rc(later, '1.3.0-rc.1', '2026-12-06')
        self.assertIn('new rc number', str(caught.exception))

    def test_nothing_to_release_and_bad_input(self):
        """An empty Unreleased, a file with no section; a bad date or label is a usage error."""
        for text in ('# C\n\n## [Unreleased]\n\n## [1.0.0] - 2026-01-01\n', '# C\n', ''):
            with self.assertRaises(fv.Refused):
                fv.to_rc(text, '1.1.0-rc.1', '2026-12-05')
        for label, date in (
            ('1.1.0', '2026-12-05'),
            ('v1.1.0-rc.1', '2026-12-05'),
            ('1.1.0-rc.1', '2026-13-01'),
            ('1.1.0-rc.1', 'today'),
        ):
            with self.assertRaises(fv.Usage):
                fv.to_rc(CHANGELOG, label, date)

    def test_windows_line_ends_are_kept(self):
        """A CRLF changelog stays CRLF."""
        text, _ = fv.to_rc(CHANGELOG.replace('\n', '\r\n'), '1.3.0-rc.1', '2026-12-05')
        self.assertNotIn('\n', text.replace('\r\n', ''))
        self.assertIn('## [Unreleased]\r\n\r\n## [1.3.0-rc.1] - 2026-12-05\r\n', text)

    def test_a_released_candidate_section_is_left_alone(self):
        """W-3: tags v1.1.0 v1.2.0-rc.2 v1.2.0 and [1.2.0-rc.2] still in the changelog: next says a new 2.0.0
        cycle, and to-rc 2.0.0-rc.1 adds its section, [1.2.0-rc.2] kept; an open cycle of another X.Y.Z too."""
        text = (
            '# C\n\n## [Unreleased]\n\n### Removed\n\n- The old API.\n\n'
            '## [1.2.0-rc.2] - 2026-03-01\n\n### Added\n\n- Invoices.\n\n## [1.1.0] - 2026-01-01\n\n- First.\n'
        )
        data = fv.propose(text, fmt('v1.1.0', 'v1.2.0-rc.2', 'v1.2.0'), major=True)
        self.assertEqual((data['version'], data['cycle']), ('2.0.0', 'new'))
        out, note = fv.to_rc(text, '2.0.0-rc.1', '2026-12-05', major=True)
        self.assertIn('released as [2.0.0-rc.1]', note)
        self.assertEqual(
            out,
            text.replace('## [Unreleased]\n', '## [Unreleased]\n\n## [2.0.0-rc.1] - 2026-12-05\n'),
        )
        final = text.replace('## [1.1.0]', '## [1.2.0] - 2026-03-05\n\n## [1.1.0]')
        self.assertIsNone(fv.Changelog(final).open_cycle((1, 1, 0)))
        self.assertIn('## [1.2.0-rc.2] - 2026-03-01', fv.to_rc(final, '1.2.0-rc.3', '2026-12-05')[0])
        other = text.replace('[1.2.0-rc.2] - 2026-03-01', '[1.3.0-rc.1] - 2026-03-01')
        out, _ = fv.to_rc(other, '2.0.0-rc.1', '2026-12-05', major=True)
        self.assertIn('## [2.0.0-rc.1] - 2026-12-05\n\n### Removed\n\n- The old API.\n\n## [1.3.0-rc.1]', out)
        self.assertEqual(fv.propose(other, fmt('v1.1.0', 'v1.3.0-rc.1'), major=True)['cycle'], 'new')

    def test_a_bom_on_the_first_heading(self):
        """W-6: a BOM right before ## [Unreleased]: read, released and kept on top."""
        text = '\ufeff## [Unreleased]\n\n### Fixed\n\n- x\n'
        self.assertEqual(fv.parse_changelog(text)[0]['kind'], 'unreleased')
        self.assertEqual(fv.propose(text, fmt())['version'], '0.0.1')
        out, _ = fv.to_rc(text, '0.0.1-rc.1', '2026-12-05')
        self.assertTrue(out.startswith('\ufeff## [Unreleased]\n\n## [0.0.1-rc.1] - 2026-12-05\n\n### Fixed\n\n- x\n'))
        final, _ = fv.to_final(out, '0.0.1', '2026-12-06')
        self.assertTrue(final.startswith('\ufeff## [Unreleased]\n\n## [0.0.1] - 2026-12-06\n'))
        self.assertEqual(fv.to_rc(CHANGELOG, '1.3.0-rc.1', '2026-12-05')[0][:1], '#')

    def test_no_preamble_and_an_unreleased_with_no_trailing_blank(self):
        """The heading first in the file, entries up to the end."""
        text, _ = fv.to_rc('## [Unreleased]\n### Fixed\n- x', '0.0.1-rc.1', '2026-12-05')
        self.assertEqual(text, '## [Unreleased]\n\n## [0.0.1-rc.1] - 2026-12-05\n### Fixed\n- x\n')


class TestToFinal(unittest.TestCase):
    """The candidate to a final section (BR-14)."""

    def test_the_candidate_becomes_final_and_later_entries_stay_unreleased(self):
        """rc -> [X.Y.Z] - date; Unreleased kept, on top."""
        rc, _ = fv.to_rc(CHANGELOG, '1.3.0-rc.2', '2026-12-05')
        later = rc.replace('## [Unreleased]\n', '## [Unreleased]\n\n### Fixed\n\n- Later.\n', 1)
        text, note = fv.to_final(later, '1.3.0', '2026-12-20')
        self.assertIn('made final as [1.3.0]', note)
        self.assertIn(
            '## [Unreleased]\n\n### Fixed\n\n- Later.\n\n## [1.3.0] - 2026-12-20\n\n### Fixed\n\n- The total', text
        )
        again, note = fv.to_final(text, '1.3.0', '2026-12-21')
        self.assertEqual(again, text)
        self.assertIn('already done', note)

    def test_an_unreleased_is_added_on_top_when_missing(self):
        """A changelog with only the candidate gets its empty Unreleased."""
        text, _ = fv.to_final('# C\n\n## [1.0.0-rc.1] - 2026-01-01\n\n- x\n', '1.0.0', '2026-01-05')
        self.assertEqual(text, '# C\n\n## [Unreleased]\n\n## [1.0.0] - 2026-01-05\n\n- x\n')

    def test_nothing_to_release_and_bad_input(self):
        """No candidate of the version: refused; a bad version or date: usage."""
        with self.assertRaises(fv.Refused):
            fv.to_final(CHANGELOG, '1.3.0', '2026-12-20')
        with self.assertRaises(fv.Usage):
            fv.to_final(CHANGELOG, 'v1.3.0', '2026-12-20')
        with self.assertRaises(fv.Usage):
            fv.to_final(CHANGELOG, '1.3.0', '20-12-2026')


class MergedReader:
    """The tag reads of replaced_candidates: {rev: the tag names it holds}."""

    def __init__(self, merged):
        """Keeps the answers."""
        self.answers = merged

    def merged(self, rev):
        """The tag names rev holds."""
        return self.answers[rev]


FIX_TOOK = """# Changelog

## [Unreleased]

## [1.4.8-rc.1] - 2026-12-14

### Added

- Retries once.

### Fixed

- The total keeps its cents.

## [1.4.7] - 2026-12-14

### Fixed

- The total keeps its cents.

## [1.4.6] - 2026-11-01

### Added

- Invoices.
"""


class TestReplaced(unittest.TestCase):
    """bugfix-flow BR-10, AC-9: a cycle whose versions a fix took is released at its highest version, naming the
    candidates it replaces; the fix's own section stays as it is."""

    def test_the_candidates_a_release_replaces(self):
        """The candidates of 1.4.7 the fix v1.4.7 does not hold, oldest first; those a final holds, another series
        and the version released left out."""
        names = ['v1.4.6-rc.1', 'v1.4.6', 'v1.4.7-rc.1', 'v1.4.7-rc.2', 'v1.4.7-rc.3', 'v1.4.7', 'v1.4.8-rc.1',
                 'vm0.1.0-rc.1']  # fmt: skip
        reads = MergedReader({
            'R': names,
            'refs/tags/v1.4.6': ['v1.4.6-rc.1', 'v1.4.6'],
            'refs/tags/v1.4.7': ['v1.4.6-rc.1', 'v1.4.6', 'v1.4.7'],
        })  # fmt: skip
        found = fv.replaced_candidates(reads, fmt(*names), 'R', (1, 4, 8))
        self.assertEqual(found, ['1.4.7-rc.1', '1.4.7-rc.2', '1.4.7-rc.3'])
        self.assertEqual(fv.replaced_candidates(MergedReader({'R': ['v1.4.6']}), fmt(*names), 'R', (1, 4, 8)), [])

    def test_the_final_section_names_them(self):
        """Released as v1.4.8: the candidates 1.4.7-rc.1 to 1.4.7-rc.3.; [1.4.7] unchanged; one candidate in the
        singular; done again, the same text."""
        text, note = fv.to_final(FIX_TOOK, '1.4.8', '2026-12-20', 'v', ['1.4.7-rc.1', '1.4.7-rc.2', '1.4.7-rc.3'])
        self.assertIn(
            '## [1.4.8] - 2026-12-20\n\nReleased as v1.4.8: the candidates 1.4.7-rc.1 to 1.4.7-rc.3.\n\n### Added', text
        )
        self.assertIn('## [1.4.7] - 2026-12-14\n\n### Fixed\n\n- The total keeps its cents.\n\n## [1.4.6]', text)
        self.assertIn('it names the candidates it replaces', note)
        self.assertEqual(fv.to_final(text, '1.4.8', '2026-12-21', 'v', ['1.4.7-rc.1'])[0], text)
        one = fv.to_final(FIX_TOOK, '1.4.8', '2026-12-20', 'vm', ['1.4.7-rc.1'])[0]
        self.assertIn('Released as vm1.4.8: the candidate 1.4.7-rc.1.\n', one)
        self.assertEqual(fv.with_released_as(one, '1.4.8', 'Released as vm1.4.8: the candidate 1.4.7-rc.1.'), one)
        self.assertEqual(fv.with_released_as(one, '9.9.9', 'x'), one)

    def test_a_grouped_cycle_names_them_under_its_title(self):
        """A grouped top: the line under the bold title; a lower group made final now is not a replaced one."""
        grouped = FIX_TOOK.replace(
            '## [1.4.8-rc.1] - 2026-12-14\n\n', '## [1.4.8-rc.1] - 2026-12-14\n\n**Retries**.\n\n'
        )
        text, _ = fv.to_final(grouped, '1.4.8', '2026-12-20', 'v', ['1.4.7-rc.1', '1.4.7-rc.3'])
        self.assertIn('**Retries**.\n\nReleased as v1.4.8: the candidates 1.4.7-rc.1 to 1.4.7-rc.3.\n\n### Added', text)
        cycle = (
            '# C\n\n## [Unreleased]\n\n## [1.5.0-rc.1] - 2026-12-01\n\n**Exports**.\n\n- CSV.\n\n'
            '## [1.4.9-rc.1] - 2026-12-01\n\n**Retries**.\n\nPublished within v1.5.0-rc.1.\n\n- Once.\n\n'
            '## [1.4.6] - 2026-11-01\n\n- Invoices.\n'
        )
        text, note = fv.to_final(cycle, '1.5.0', '2026-12-20', 'v', ['1.4.9-rc.1'])
        self.assertNotIn('Released as', text)
        self.assertNotIn('replaces', note)
        text, _ = fv.to_final(cycle, '1.5.0', '2026-12-20', 'v', ['1.4.8-rc.2', '1.4.9-rc.1'])
        self.assertIn('**Exports**.\n\nReleased as v1.5.0: the candidate 1.4.8-rc.2.\n\n- CSV.', text)

    FIX_OF_QA = (
        '# C\n\n## [Unreleased]\n\n## [0.3.1-rc.1] - 2026-12-21\n\n### Fixed\n\n- The cycle fix.\n\n'
        '## [0.3.0-rc.1] - 2026-12-20\n\n**More**.\n\n### Added\n\n- More.\n\n'
        '## [0.2.2-rc.1] - 2026-12-20\n\n**Second**.\n\nPublished within v0.3.0-rc.1.\n\n### Added\n\n- Second.\n\n'
        '## [0.2.0] - 2026-11-01\n\n- Base.\n'
    )

    def test_a_fix_of_qa_above_a_grouped_cycle_releases_the_whole_cycle(self):
        """BR-5, BR-10: a fix of qa's own patch section (the category form) above grouped candidates: the fix's
        section final as [0.3.1], every lower group final in its place, "Published within" the final tag of its
        series; "Released as" names none of them, only a candidate with no final section of its own; done again, the
        same text."""
        text, note = fv.to_final(self.FIX_OF_QA, '0.3.1', '2026-12-22', 'v', ['0.3.0-rc.1'])
        self.assertNotRegex(text, r'## \[[0-9.]*-rc\.')
        self.assertIn('## [0.3.1] - 2026-12-22\n\n### Fixed\n\n- The cycle fix.\n\n## [0.3.0] - 2026-12-22\n', text)
        self.assertIn('## [0.3.0] - 2026-12-22\n\n**More**.\n\nPublished within v0.3.1.\n\n### Added\n\n- More.', text)
        self.assertIn('## [0.2.2] - 2026-12-22\n\n**Second**.\n\nPublished within v0.3.1.\n\n### Added', text)
        self.assertNotIn('v0.3.0-rc.1', text)
        self.assertIn('## [0.2.0] - 2026-11-01\n\n- Base.\n', text)
        self.assertNotIn('Released as', text)
        self.assertNotIn('replaces', note)
        self.assertEqual(fv.to_final(text, '0.3.1', '2026-12-23', 'v', ['0.3.0-rc.1'])[0], text)
        root, _ = fv.to_final(self.FIX_OF_QA, '0.3.1', '2026-12-22', 'vm', ['0.1.9-rc.1', '0.3.0-rc.1'])
        self.assertIn('## [0.2.2] - 2026-12-22\n\n**Second**.\n\nPublished within vm0.3.1.\n', root)
        self.assertIn('## [0.3.1] - 2026-12-22\n\nReleased as vm0.3.1: the candidate 0.1.9-rc.1.\n\n### Fixed', root)

    def test_two_fixes_of_qa_above_a_grouped_cycle(self):
        """Two fixes of qa, each its own section, above grouped candidates: the release of the top one makes the
        whole cycle final, each section but the top one "Published within" its tag; the release of the lower fix
        leaves the newer candidate above it as it is; done again, the same text."""
        two = self.FIX_OF_QA.replace(
            '## [0.3.1-rc.1]', '## [0.3.2-rc.1] - 2026-12-22\n\n### Fixed\n\n- The second fix.\n\n## [0.3.1-rc.1]'
        )
        text, _ = fv.to_final(two, '0.3.2', '2026-12-23', 'v', [])
        self.assertNotRegex(text, r'## \[[0-9.]*-rc\.')
        self.assertIn('## [0.3.2] - 2026-12-23\n\n### Fixed\n\n- The second fix.\n\n## [0.3.1] - 2026-12-23\n', text)
        for version in ('0.3.1', '0.3.0', '0.2.2'):
            section = text.split(f'## [{version}] - 2026-12-23')[1].split('\n## [')[0]
            self.assertIn('Published within v0.3.2.', section, version)
        self.assertEqual(fv.to_final(text, '0.3.2', '2026-12-24', 'v', [])[0], text)
        lower, _ = fv.to_final(two, '0.3.1', '2026-12-23', 'v', [])
        self.assertIn(
            '## [0.3.2-rc.1] - 2026-12-22\n\n### Fixed\n\n- The second fix.\n\n## [0.3.1] - 2026-12-23', lower
        )
        self.assertIn('## [0.3.0] - 2026-12-23\n\n**More**.\n\nPublished within v0.3.1.\n', lower)
        self.assertIn('## [0.2.2] - 2026-12-23\n\n**Second**.\n\nPublished within v0.3.1.\n', lower)

    def test_a_category_cycle_releases_the_whole_cycle_too(self):
        """A changelog in the category form only, a fix of qa's own section above the cycle's candidate: main never
        keeps a candidate heading, so the whole cycle is made final, the lower section "Published within" the tag;
        done again, the same text."""
        source = self.FIX_OF_QA.replace('**More**.\n\n', '').replace('**Second**.\n\n', '')
        text, note = fv.to_final(source, '0.3.1', '2026-12-22', 'v', ['0.3.0-rc.1'])
        self.assertNotRegex(text, r'## \[[0-9.]*-rc\.')
        self.assertIn('## [0.3.1] - 2026-12-22\n\n### Fixed\n\n- The cycle fix.\n\n## [0.3.0] - 2026-12-22\n', text)
        self.assertIn('## [0.3.0] - 2026-12-22\n\nPublished within v0.3.1.\n\n### Added\n\n- More.', text)
        self.assertIn('## [0.2.2] - 2026-12-22\n\nPublished within v0.3.1.\n\n### Added\n\n- Second.', text)
        self.assertNotIn('Released as', text)
        self.assertNotIn('replaces', note)
        self.assertEqual(fv.to_final(text, '0.3.1', '2026-12-23', 'v', ['0.3.0-rc.1'])[0], text)
        alone = source.split('## [0.3.0-rc.1]')[0] + '## [0.2.0] - 2026-11-01\n\n- Base.\n'
        text, _ = fv.to_final(alone, '0.3.1', '2026-12-22', 'v', ['0.3.0-rc.1'])
        expected = alone.replace('## [0.3.1-rc.1] - 2026-12-21\n\n', '## [0.3.1] - 2026-12-22\n\n'
                                 'Released as v0.3.1: the candidate 0.3.0-rc.1.\n\n')  # fmt: skip
        self.assertEqual(text, expected)

    def test_to_rc_does_not_repeat_an_entry_the_cycle_holds(self):
        """The fix's text came down into the cycle and into Unreleased: renamed in place, it is there once."""
        cycle = FIX_TOOK.replace('## [Unreleased]\n', '## [Unreleased]\n\n### Fixed\n\n- The total keeps its cents.\n'
                                 '- Rounds.\n')  # fmt: skip
        text, _ = fv.to_rc(cycle, '1.4.8-rc.2', '2026-12-15')
        section = text.split('## [1.4.8-rc.2]')[1].split('## [1.4.7]')[0]
        self.assertEqual(section.count('- The total keeps its cents.'), 1)
        self.assertIn('- Rounds.', section)

    def test_the_descent_tags_are_never_versions(self):
        """down/<tag> of the table is left out of the format and of the last versions."""
        found = fv.tag_format(['v1.2.0', 'down/v1.3.0-rc.1'], dict(VERSIONS, descent='down/<tag>'))
        self.assertEqual([t.name for t in found.tags], ['v1.2.0'])
        self.assertIsNone(found.last(True))

    def test_the_command_line(self):
        """to-final --replaces takes candidate labels only."""
        code, out, err = run('to-final', '--version', '1.4.8', '--date', '2026-12-20', '--replaces',
                             '1.4.7-rc.1, 1.4.7-rc.3', '-', stdin=FIX_TOOK)  # fmt: skip
        self.assertEqual(code, 0, err)
        self.assertIn('Released as v1.4.8: the candidates 1.4.7-rc.1 to 1.4.7-rc.3.', out)
        for bad in ('1.4.7', 'v1.4.7-rc.1'):
            code, _, err = run('to-final', '--version', '1.4.8', '--date', '2026-12-20', '--replaces', bad, '-',
                               stdin=FIX_TOOK)  # fmt: skip
            self.assertEqual(code, 2, bad)
            self.assertIn('--replaces takes candidate labels', err)


class TestSeries(unittest.TestCase):
    """Independent tag series in one repository (git-flow part 2, BR-10): vX.Y.Z and vmX.Y.Z."""

    TAGS = ('v0.1.0', 'v0.2.0-rc.1', 'vm0.5.0', 'vm0.6.0-rc.3')

    def test_a_series_reads_only_its_prefix(self):
        """--prefix v ignores the vm tags, and vm the v tags, though a vm version is the highest."""
        product, maintenance = fv.tag_format(self.TAGS, VERSIONS, 'v'), fv.tag_format(self.TAGS, VERSIONS, 'vm')
        self.assertEqual(
            (product.prefix, product.last(False).name, product.last(True).name), ('v', 'v0.1.0', 'v0.2.0-rc.1')
        )
        self.assertEqual((maintenance.prefix, maintenance.last(False).name), ('vm', 'vm0.5.0'))
        young = CHANGELOG.replace('## [1.2.0]', '## [0.1.0]')
        self.assertEqual(fv.propose(young, product)['candidate_tag'], 'v0.2.0-rc.2')
        self.assertEqual(fv.propose(young, maintenance)['candidate_tag'], 'vm0.6.0-rc.4')
        self.assertEqual(fmt(*self.TAGS).prefix, 'vm')

    def test_a_series_with_no_tag_yet_continues_the_changelog(self):
        """A-1 of git-flow part 2: no vm tag, the newest final section of the changelog is the base, never a v tag."""
        found = fv.tag_format(('v1.2.0', 'v1.3.0-rc.1'), VERSIONS, 'vm')
        self.assertEqual((found.source, found.prefix, found.marker), ('defaults', 'vm', '-rc.'))
        data = fv.propose(CHANGELOG, found)
        self.assertEqual((data['candidate_tag'], data['candidate_label']), ('vm1.3.0-rc.1', '1.3.0-rc.1'))


class TestEntry(unittest.TestCase):
    """An entry added to a section of a changelog (the publication of the product in the root changelog)."""

    def test_last_in_its_category_of_unreleased(self):
        """After the items of the category, the continuation line of the last one included; again: unchanged."""
        text, note = fv.add_entry(CHANGELOG, 'Added', 'Product v1.3.0 published.')
        self.assertIn('### Added\n\n- Export of invoices\n  as CSV.\n- Product v1.3.0 published.\n\n## [1.2.0]', text)
        self.assertIn('under ### Added of [Unreleased]', note)
        again, note = fv.add_entry(text, 'Added', 'Product v1.3.0 published.')
        self.assertEqual(again, text)
        self.assertIn('already done', note)

    def test_a_new_category_first_in_the_section(self):
        """No such category: added first, with its blank lines; an Unreleased with no body too."""
        text, _ = fv.add_entry(CHANGELOG, 'Product', 'P.')
        self.assertIn('## [Unreleased]\n\n### Product\n\n- P.\n\n### Fixed\n', text)
        bare = '# C\n\n## [Unreleased]\n## [1.0.0] - 2026-01-01\n\n- x\n'
        self.assertEqual(
            fv.add_entry(bare, 'Product', 'P.')[0],
            '# C\n\n## [Unreleased]\n\n### Product\n\n- P.\n\n## [1.0.0] - 2026-01-01\n\n- x\n',
        )
        empty = '# C\n\n## [Unreleased]\n\n### Product\n\n## [1.0.0] - 2026-01-01\n'
        self.assertIn('### Product\n\n- P.\n\n## [1.0.0]', fv.add_entry(empty, 'Product', 'P.')[0])

    def test_a_released_section_and_a_missing_unreleased(self):
        """--section: the section of that label; none: refused; no Unreleased: added on top first."""
        text, _ = fv.add_entry(CHANGELOG, 'Added', 'Released.', '1.2.0')
        self.assertTrue(text.endswith('- Invoices.\n- Released.\n'))
        with self.assertRaises(fv.Refused):
            fv.add_entry(CHANGELOG, 'Added', 'x', '9.9.9')
        text, _ = fv.add_entry('# C\n\n## [1.0.0] - 2026-01-01\n\n- x\n', 'Fixed', 'y')
        self.assertEqual(text, '# C\n\n## [Unreleased]\n\n### Fixed\n\n- y\n\n## [1.0.0] - 2026-01-01\n\n- x\n')

    def test_a_new_category_last_in_a_released_group(self):
        """--section of a released group (its title in bold first): a new category goes last, so the title stays
        first and to-final still makes the whole cycle final."""
        rc, _ = fv.to_rc(GROUPS, '0.3.0-rc.1', '2026-02-01', prefix='vm')
        text, _ = fv.add_entry(rc, 'Product', 'Product v0.3.0-rc.1 published in qa.', '0.3.0-rc.1')
        body = released(text, '0.3.0-rc.1')
        self.assertTrue(body.split('\n', 2)[2].startswith('**Git flow**.\n'), body)
        self.assertTrue(body.rstrip().endswith('### Product\n\n- Product v0.3.0-rc.1 published in qa.'), body)
        self.assertIn('\n\n## [0.2.1-rc.1] - ', text)
        final, note = fv.to_final(text, '0.3.0', '2026-03-01', prefix='vm')
        self.assertIn('[0.3.0-rc.1], [0.2.1-rc.1], [0.2.0-rc.1] made final', note)
        self.assertNotIn('-rc.1]', final)
        self.assertEqual(final.count('Published within vm0.3.0.'), 2)
        again, note = fv.add_entry(text, 'Product', 'Product v0.3.0-rc.1 published in qa.', '0.3.0-rc.1')
        self.assertEqual(again, text)

    def test_a_released_title_is_a_sentence_and_the_first_form_is_read(self):
        """The title of a released group is written "**<title>**." (markdownlint MD036 takes a paragraph of
        emphasis alone for a heading); a section written "**<title>**" is read as grouped too."""
        self.assertEqual(fv.grouped_title(['\n', '**Git flow**.\n']), 'Git flow')
        self.assertEqual(fv.grouped_title(['**Git flow**\n']), 'Git flow')
        self.assertIsNone(fv.grouped_title(['- **Git flow**\n']))
        old = (
            '# C\n\n## [Unreleased]\n\n## [0.2.1-rc.1] - 2026-02-01\n\n**Two**\n\n- b\n\n'
            '## [0.2.0-rc.1] - 2026-02-01\n\n**One**\n\nPublished within v0.2.1-rc.1.\n\n- a\n\n'
            '## [0.1.0] - 2026-01-01\n\n- x\n'
        )
        final, note = fv.to_final(old, '0.2.1', '2026-03-01')
        self.assertIn('[0.2.1-rc.1], [0.2.0-rc.1] made final', note)
        self.assertIn('## [0.2.0] - 2026-03-01\n\n**One**\n\nPublished within v0.2.1.\n', final)

    def test_crlf_kept_and_bad_input(self):
        """CRLF and a BOM kept; an entry or category of more than one line, or empty: usage."""
        raw = ('﻿' + CHANGELOG).replace('\n', '\r\n')
        text, _ = fv.add_entry(raw, 'Fixed', 'Z.')
        self.assertTrue(text.startswith('﻿'))
        self.assertIn('- The total of an invoice.\r\n- Z.\r\n', text)
        for category, entry in (('Fixed', 'a\nb'), ('Fixed', ' '), ('', 'a'), ('A\nB', 'a')):
            with self.assertRaises(fv.Usage):
                fv.add_entry(CHANGELOG, category, entry)


GROUPS = """# Changelog

## [Unreleased]

### Git flow (minor)

- Product: the git flow numbers groups.

#### Added

- Groups of versions.

### Requests index (patch)

#### Fixed

- The index sorts by date.

### Installer (minor)

#### Changed

- The installer asks once.

## [0.1.0] - 2026-01-10

### Added

- First.
"""


def released(text, label):
    """The body of the section of label, up to the next section."""
    return text.split(f'## [{label}] - ')[1].split('\n## ')[0]


class TestGroups(unittest.TestCase):
    """The group form of an Unreleased: groups numbered bottom up, released as sections (changelog version groups)."""

    def test_groups_are_numbered_bottom_up(self):
        """AC-1: from 0.1.0, minor (bottom), patch, minor: 0.2.0, 0.2.1, 0.3.0 and the label 0.3.0-rc.1."""
        data = fv.propose(GROUPS, fmt('v0.1.0'))
        self.assertEqual((data['version'], data['candidate_label'], data['bump']), ('0.3.0', '0.3.0-rc.1', 'minor'))
        self.assertEqual(
            data['groups'],
            [
                {'title': 'Git flow', 'size': 'minor', 'version': '0.3.0'},
                {'title': 'Requests index', 'size': 'patch', 'version': '0.2.1'},
                {'title': 'Installer', 'size': 'minor', 'version': '0.2.0'},
            ],
        )
        self.assertIsNone(data['note'])
        self.assertEqual(fv.propose(GROUPS, fmt())['version'], '0.3.0')
        self.assertEqual(fv.propose(GROUPS, fmt('v0.1.0'), '0.3.0')['version'], '0.3.0')
        with self.assertRaises(fv.Refused) as caught:
            fv.propose(GROUPS, fmt('v0.1.0'), '0.4.0')
        self.assertIn('Installer minor 0.2.0, Requests index patch 0.2.1, Git flow minor 0.3.0', str(caught.exception))

    def test_a_new_group_of_an_open_cycle_goes_above_its_newest_candidate(self):
        """AC-1, BR-8: a cycle topped by 0.3.0-rc.1, a new patch group: 0.3.1; the sections already there stay."""
        rc, _ = fv.to_rc(GROUPS, '0.3.0-rc.1', '2026-12-09')
        later, _ = fv.add_group_entry(rc, 'Session names', 'patch', 'Names are shorter.', 'Fixed')
        data = fv.propose(later, fmt('v0.1.0', 'v0.3.0-rc.1'))
        self.assertEqual((data['candidate_label'], data['cycle']), ('0.3.1-rc.1', 'new'))
        self.assertEqual(fv.propose(later, fmt('v0.1.0'))['version'], '0.3.1')
        text, note = fv.to_rc(later, '0.3.1-rc.1', '2026-12-10')
        self.assertIn('released as [0.3.1-rc.1] and 0 lower', note)
        self.assertEqual(text.split('## [0.3.1-rc.1] - 2026-12-10\n')[1].split('## [')[1], rc.split('## [')[2])
        self.assertIn('Published within v0.3.0-rc.1.', released(text, '0.2.0-rc.1'))
        self.assertTrue(text.endswith(rc.split('## [Unreleased]\n\n')[1]))

    def test_to_rc_then_to_final(self):
        """AC-2: three sections newest first under an empty Unreleased, the two lower published within the top, the
        categories as ### and no size marker; to-final makes the whole cycle final."""
        text, note = fv.to_rc(GROUPS, '0.3.0-rc.1', '2026-12-09')
        self.assertIn('2 lower section(s)', note)
        self.assertIn('## [Unreleased]\n\n## [0.3.0-rc.1] - 2026-12-09\n', text)
        order = [line for line in text.splitlines() if line.startswith('## [')]
        self.assertEqual(
            order,
            [
                '## [Unreleased]',
                '## [0.3.0-rc.1] - 2026-12-09',
                '## [0.2.1-rc.1] - 2026-12-09',
                '## [0.2.0-rc.1] - 2026-12-09',
                '## [0.1.0] - 2026-01-10',
            ],
        )
        self.assertEqual(
            released(text, '0.3.0-rc.1'),
            '2026-12-09\n\n**Git flow**.\n\n- Product: the git flow numbers groups.\n\n'
            '### Added\n\n- Groups of versions.\n',
        )
        self.assertEqual(
            released(text, '0.2.1-rc.1'),
            '2026-12-09\n\n**Requests index**.\n\nPublished within v0.3.0-rc.1.\n\n'
            '### Fixed\n\n- The index sorts by date.\n',
        )
        self.assertNotIn('(minor)', text)
        self.assertNotIn('(patch)', text)
        self.assertNotIn('####', text)
        self.assertEqual(fv.to_rc(text, '0.3.0-rc.1', '2026-12-09')[0], text)
        self.assertIn('Published within vm0.3.0-rc.1.', fv.to_rc(GROUPS, '0.3.0-rc.1', '2026-12-09', prefix='vm')[0])
        final, note = fv.to_final(text, '0.3.0', '2026-12-20')
        self.assertIn('[0.3.0-rc.1], [0.2.1-rc.1], [0.2.0-rc.1] made final', note)
        self.assertEqual(
            [line for line in final.splitlines() if line.startswith('## [')],
            ['## [Unreleased]', '## [0.3.0] - 2026-12-20', '## [0.2.1] - 2026-12-20', '## [0.2.0] - 2026-12-20',
             '## [0.1.0] - 2026-01-10'],
        )  # fmt: skip
        self.assertNotIn('Published within', released(final, '0.3.0'))
        for label in ('0.2.1', '0.2.0'):
            self.assertIn('\n\nPublished within v0.3.0.\n\n###', released(final, label))
        self.assertNotIn('rc.1', final)
        self.assertEqual(fv.to_final(final, '0.3.0', '2026-12-21')[0], final)
        self.assertEqual(fv.Changelog(final).find('final').label, '0.3.0')

    def test_a_label_the_groups_do_not_make_is_refused(self):
        """to-rc names the label and the computed top with the groups."""
        with self.assertRaises(fv.Refused) as caught:
            fv.to_rc(GROUPS, '0.4.0-rc.1', '2026-12-09')
        message = str(caught.exception)
        self.assertIn('0.4.0 given, 0.3.0 computed from 0.1.0', message)
        self.assertIn('Installer minor 0.2.0', message)

    def test_a_second_publication_keeps_the_first_and_the_final_takes_all(self):
        """BR-8: groups of a second to-rc numbered above the cycle; to-final of the new top makes final every
        candidate of the cycle, each lower section published within it, the old top given the line too."""
        rc, _ = fv.to_rc(GROUPS, '0.3.0-rc.1', '2026-12-09')
        later, _ = fv.add_group_entry(rc, 'Docs', 'minor', 'A guide.', 'Added')
        text, _ = fv.to_rc(later, '0.4.0-rc.1', '2026-12-10')
        self.assertEqual(released(text, '0.3.0-rc.1'), released(rc, '0.3.0-rc.1'))
        self.assertIn('Published within v0.3.0-rc.1.', released(text, '0.2.0-rc.1'))
        final, _ = fv.to_final(text, '0.4.0', '2026-12-20')
        for label in ('0.3.0', '0.2.1', '0.2.0'):
            self.assertIn('**.\n\nPublished within v0.4.0.\n\n', released(final, label))
        self.assertNotIn('Published within', released(final, '0.4.0'))

    def test_a_breaking_change_and_the_major(self):
        """AC-4: Removed in a patch group makes it a minor with the note; --major makes the bottom one X+1.0.0."""
        text = GROUPS.replace('#### Fixed\n\n- The index sorts by date.', '#### Removed\n\n- The old index.')
        data = fv.propose(text, fmt('v0.1.0'))
        self.assertEqual([g['version'] for g in data['groups']], ['0.4.0', '0.3.0', '0.2.0'])
        self.assertEqual(data['groups'][1]['size'], 'minor')
        self.assertEqual(data['note'], fv.BREAKING_NOTE)
        breaking = GROUPS.replace('- The index sorts by date.', '- BREAKING: the index moved.')
        self.assertEqual(fv.propose(breaking, fmt('v0.1.0'))['version'], '0.4.0')
        major = fv.propose(GROUPS, fmt('v0.1.0'), major=True)
        self.assertEqual([g['version'] for g in major['groups']], ['1.1.0', '1.0.1', '1.0.0'])
        self.assertEqual((major['bump'], major['groups'][2]['size'], major['note']), ('major', 'major', None))
        out, _ = fv.to_rc(GROUPS, '1.1.0-rc.1', '2026-12-09', major=True)
        self.assertIn('## [1.0.0-rc.1] - 2026-12-09\n\n**Installer**.', out)
        with self.assertRaises(fv.Refused):
            fv.to_rc(GROUPS, '1.1.0-rc.1', '2026-12-09')
        self.assertTrue(all(g['version'][0] == '0' for g in fv.propose(text, fmt('v0.1.0'))['groups']))

    def test_a_sub_heading_of_the_category_form_releases_as_before(self):
        """AC-3, BR-20: a #### under a category of today's form is no problem and releases as before; --groups still
        refuses that Unreleased, which is in category form."""
        text = '## [Unreleased]\n\n### Fixed\n\n#### API\n\n- x\n\n## [1.0.0] - 2026-01-01\n\n### Added\n\n- y\n'
        self.assertEqual(fv.check_text(text), [])
        out, _ = fv.to_rc(text, '1.0.1-rc.1', '2026-12-09')
        self.assertIn('## [1.0.1-rc.1] - 2026-12-09\n\n### Fixed\n\n#### API\n\n- x\n', out)
        self.assertNotEqual(fv.check_text(text, groups=True), [])

    def test_what_the_parse_refuses(self):
        """AC-3: a mixed form, a group with no size among groups, a #### outside a group, an unknown category, an
        entry outside a group, a group with no entries, a twice used title, a major group: each named by its line."""
        cases = {
            'mixed': (GROUPS.replace('### Installer (minor)', '### Changed'), 19, 'has no size'),
            'outside': (GROUPS.replace('## [Unreleased]\n', '## [Unreleased]\n\n#### Added\n'), 5, 'outside a group'),
            'unknown': (GROUPS.replace('#### Fixed', '#### Bugs'), 15, 'not a category of a group'),
            'loose': (GROUPS.replace('## [Unreleased]\n', '## [Unreleased]\n\n- Loose.\n'), 5, 'entry outside a group'),
            'empty': (GROUPS.replace('### Installer', '### Docs (patch)\n\n### Installer'), 19, 'no entries'),
            'twice': (GROUPS.replace('### Installer (minor)', '### Git flow (minor)'), 19, 'already at line 5'),
            'major': (GROUPS.replace('### Installer (minor)', '### Installer (major)'), 19, 'only with --major'),
        }  # fmt: skip
        for name, (text, line, reason) in cases.items():
            problems = fv.check_text(text)
            self.assertIn(line - 1, [p[0] for p in problems], name)
            self.assertIn(reason, ' '.join(p[1] for p in problems), name)
            for call in (
                lambda t=text: fv.propose(t, fmt('v0.1.0')),
                lambda t=text: fv.to_rc(t, '0.3.0-rc.1', '2026-12-09'),
            ):
                with self.assertRaises(fv.Refused) as caught:
                    call()
                self.assertIn(f'line {line}: ', str(caught.exception), name)

    def test_the_category_form_is_as_before(self):
        """AC-3, BR-20: a category form has no problem; check --groups names its categories with entries."""
        self.assertEqual(fv.check_text(CHANGELOG), [])
        self.assertEqual(fv.check_text(GROUPS, groups=True), [])
        self.assertEqual(fv.check_text('# C\n\n## [Unreleased]\n\n### Fixed\n\n## [1.0.0] - 2026-01-01\n', True), [])
        problems = fv.check_text(CHANGELOG, groups=True)
        self.assertEqual([p[0] + 1 for p in problems], [7, 11])
        self.assertIn('### Fixed: a category with entries', problems[0][1])
        loose = fv.check_text('## [Unreleased]\n\n- x\n', groups=True)
        self.assertEqual(loose, [[2, 'an entry outside a group']])
        self.assertIn(
            'renamed in place',
            fv.to_rc(
                fv.to_rc(CHANGELOG, '1.3.0-rc.1', '2026-12-05')[0].replace(
                    '## [Unreleased]\n', '## [Unreleased]\n\n### Fixed\n\n- y\n', 1
                ),
                '1.3.0-rc.2',
                '2026-12-06',
            )[1],
        )

    def test_an_in_place_rename_of_a_grouped_top(self):
        """BR-8: a category Unreleased renames the grouped top in place, its title and summary first, and the lower
        sections' Published-within lines follow the new label."""
        rc, _ = fv.to_rc(GROUPS, '0.3.0-rc.1', '2026-12-09')
        fix = rc.replace('## [Unreleased]\n', '## [Unreleased]\n\n### Fixed\n\n- A fix in qa.\n', 1)
        text, note = fv.to_rc(fix, '0.3.0-rc.2', '2026-12-11', prefix='vm')
        self.assertIn('2 "Published within" line(s) now name vm0.3.0-rc.2', note)
        self.assertEqual(
            released(text, '0.3.0-rc.2'),
            '2026-12-11\n\n**Git flow**.\n\n- Product: the git flow numbers groups.\n\n'
            '### Added\n\n- Groups of versions.\n\n### Fixed\n\n- A fix in qa.\n',
        )
        self.assertEqual(text.count('Published within vm0.3.0-rc.2.'), 2)
        self.assertNotIn('0.3.0-rc.1', text)
        self.assertIn('## [0.2.1-rc.1]', text)


class TestGroupEntry(unittest.TestCase):
    """entry --group: an entry written into a group of an Unreleased in group form."""

    EMPTY = '# C\n\n## [Unreleased]\n\n## [0.1.0] - 2026-01-10\n\n- First.\n'

    def test_a_group_created_on_top_then_filled(self):
        """A missing group on top; a summary after the summaries, before the categories; a category in its order."""
        text, note = fv.add_group_entry(self.EMPTY, 'Git flow', 'patch', 'Fixed a merge.', 'Fixed')
        self.assertIn('the group Git flow (patch)', note)
        text, _ = fv.add_group_entry(text, 'Git flow', 'patch', 'Product: the flow.')
        text, _ = fv.add_group_entry(text, 'Git flow', 'patch', 'A second summary.')
        text, _ = fv.add_group_entry(text, 'Git flow', 'minor', 'New command.', 'Added')
        text, _ = fv.add_group_entry(text, 'Git flow', 'patch', 'Another fix.', 'Fixed')
        text, _ = fv.add_group_entry(text, 'Docs', 'patch', 'A guide.', 'After updating')
        self.assertEqual(
            text,
            '# C\n\n## [Unreleased]\n\n### Docs (patch)\n\n#### After updating\n\n- A guide.\n\n'
            '### Git flow (minor)\n\n- Product: the flow.\n- A second summary.\n\n#### Added\n\n- New command.\n\n'
            '#### Fixed\n\n- Fixed a merge.\n- Another fix.\n\n## [0.1.0] - 2026-01-10\n\n- First.\n',
        )
        again, note = fv.add_group_entry(text, 'Git flow', 'patch', 'New command.', 'Added')
        self.assertEqual((again, note[:12]), (text, 'already done'))
        self.assertEqual(fv.check_text(text, groups=True), [])

    def test_what_entry_group_refuses(self):
        """A category Unreleased with entries refuses; a missing Unreleased is added; bad input is usage; the
        category entry refuses a group form."""
        with self.assertRaises(fv.Refused):
            fv.add_group_entry(CHANGELOG, 'Git flow', 'minor', 'x')
        bare, _ = fv.add_group_entry('# C\n\n## [0.1.0] - 2026-01-10\n', 'G', 'minor', 'x')
        self.assertTrue(bare.startswith('# C\n\n## [Unreleased]\n\n### G (minor)\n\n- x\n\n## [0.1.0]'))
        heading = '## [Unreleased]\n\n### Added\n'
        self.assertEqual(fv.add_group_entry(heading, 'G', 'patch', 'x')[0], '## [Unreleased]\n\n### G (patch)\n\n- x\n')
        for args in (('', 'minor', 'x'), ('G', 'major', 'x'), ('G', 'minor', 'a\nb'), ('G', 'minor', 'x', 'Bugs')):
            with self.assertRaises(fv.Usage):
                fv.add_group_entry(GROUPS, *args)
        with self.assertRaises(fv.Refused):
            fv.add_entry(GROUPS, 'Product', 'x')
        self.assertIn('- P.', fv.add_entry(GROUPS, 'Product', 'P.', '0.1.0')[0])
        crlf, _ = fv.add_group_entry('\ufeff' + GROUPS.replace('\n', '\r\n'), 'Installer', 'minor', 'y', 'Changed')
        self.assertTrue(crlf.startswith('\ufeff'))
        self.assertIn('- The installer asks once.\r\n- y\r\n', crlf)
        self.assertNotIn('\n', crlf.replace('\r\n', ''))


class FakeReader:
    """The reads of Reader, answered from refs, ancestry and counts given."""

    def __init__(self, refs, ancestors=(), counts=None):
        """refs: {ref: sha}; ancestors: (older, newer) pairs that hold; counts: {(tip, exclude): n}."""
        self.repo, self.refs, self.ancestors, self.counts = (
            'projects/acme/billing-sdk',
            refs,
            set(ancestors),
            counts or {},
        )

    def commit(self, rev):
        """The sha of a ref, or None."""
        return self.refs.get(rev)

    def is_ancestor(self, older, newer):
        """True for a pair given (a ref is read first)."""
        return (self.refs.get(older, older), newer) in self.ancestors

    def count(self, tip, exclude=None, paths=()):
        """The count given, 0 by default."""
        return self.counts.get((tip, exclude, tuple(paths)), 0)


class TestUnchanged(unittest.TestCase):
    """A dependency unchanged since its version in use (BR-17, part of AC-5)."""

    def setUp(self):
        """billing-sdk: v1.2.0 at A, developer at B on origin."""
        self.refs = {'refs/remotes/origin/developer': 'B', 'refs/tags/v1.2.0': 'A', 'refs/tags/v1.1.0': 'Z'}
        self.fmt = fmt('v1.1.0', 'v1.2.0', 'v1.3.0-rc.1')

    def test_no_commit_after_the_tag_reuses_it(self):
        """AC-5: the SDK reuses its tag."""
        reader = FakeReader(self.refs, {('A', 'B'), ('Z', 'B')})
        same, message = fv.unchanged(reader, self.fmt, 'v1.2.0', 'developer', 'origin', [])
        self.assertTrue(same)
        self.assertIn('reuse v1.2.0', message)

    def test_the_tag_defaults_to_the_highest_the_source_holds(self):
        """v1.3.0-rc.1 is not in developer: v1.2.0 is the version in use."""
        reader = FakeReader(self.refs, {('A', 'B'), ('Z', 'B')})
        self.assertIn('after v1.2.0', fv.unchanged(reader, self.fmt, None, 'developer', 'origin', [])[1])

    def test_a_commit_after_the_tag_in_the_paths_is_a_change(self):
        """A commit in the paths given: changed, with the count."""
        reader = FakeReader(self.refs, {('A', 'B')}, {('B', 'A', ('sdk',)): 2})
        same, message = fv.unchanged(reader, self.fmt, 'v1.2.0', 'developer', 'origin', ['sdk'])
        self.assertFalse(same)
        self.assertIn('2 commit(s) on refs/remotes/origin/developer after v1.2.0 in sdk', message)

    def test_a_tag_off_the_source_is_a_change(self):
        """The tag is not in the history of the source: it cannot be reused."""
        same, message = fv.unchanged(FakeReader(self.refs), self.fmt, 'v1.2.0', 'developer', 'origin', [])
        self.assertFalse(same)
        self.assertIn('not in the history', message)

    def test_what_cannot_be_compared_is_refused(self):
        """No source branch, no tag held, a tag that does not exist."""
        with self.assertRaises(fv.Refused):
            fv.unchanged(FakeReader({}), self.fmt, None, 'developer', 'origin', [])
        with self.assertRaises(fv.Refused):
            fv.unchanged(FakeReader(self.refs), self.fmt, None, 'developer', 'origin', [])
        with self.assertRaises(fv.Refused):
            fv.unchanged(FakeReader(self.refs), self.fmt, 'v9.9.9', 'developer', 'origin', [])


class TestCommandLine(unittest.TestCase):
    """The commands, in-process."""

    def setUp(self):
        """A changelog and a tags file in a temporary folder."""
        self.folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.folder)
        self.changelog = os.path.join(self.folder, 'CHANGELOG.md')
        Path(self.changelog).write_text(CHANGELOG, encoding='utf-8')
        self.tags = os.path.join(self.folder, 'tags')
        Path(self.tags).write_text('v1.2.0\nv1.2.0-rc.1\n', encoding='utf-8')

    def test_help_and_usage_errors(self):
        """--help prints the usage; no argument, an unknown command, a missing source are usage errors."""
        code, out, _ = run('--help')
        self.assertEqual(code, 0)
        self.assertIn('Usage: python3 -I scripts/flow-version.py', out)
        self.assertEqual(run()[0], 2)
        self.assertEqual(run('bogus')[0], 2)
        self.assertEqual(run('tags')[0], 2)
        self.assertEqual(run('tags', '--repo', 'x', '--tags-file', self.tags)[0], 2)
        self.assertEqual(run('parse', os.path.join(self.folder, 'missing.md'))[0], 2)

    def test_parse(self):
        """Readable and JSON."""
        code, out, _ = run('parse', self.changelog)
        self.assertEqual(code, 0)
        self.assertIn('## [Unreleased]: unreleased; Fixed 1, Added 1', out)
        self.assertIn('"kind": "final"', run('parse', '--json', self.changelog)[1])
        self.assertIn('no sections', run('parse', '-', stdin='# C\n')[1])

    def test_tags_and_next(self):
        """The format and the next candidate from a tags file, twice the same."""
        code, out, _ = run('tags', '--tags-file', self.tags)
        self.assertEqual(code, 0)
        self.assertIn('format: vX.Y.Z, vX.Y.Z-rc.N', out)
        self.assertIn('last_final: v1.2.0', out)
        first = run('next', '--json', '--tags-file', self.tags, '--changelog', self.changelog)
        self.assertEqual(first, run('next', '--json', '--tags-file', self.tags, '--changelog', self.changelog))
        self.assertIn('"candidate_tag": "v1.3.0-rc.1"', first[1])
        code, out, _ = run('next', '--tags-file', self.tags, '--changelog', self.changelog)
        self.assertIn('candidate v1.3.0-rc.1 (section [1.3.0-rc.1], new cycle)', out)

    def test_a_series_and_an_entry_on_the_command_line(self):
        """--prefix of tags and next; entry prints the text and says what it did, a missing section exits 1."""
        Path(self.tags).write_text('v1.2.0\nvm2.0.0\nvm2.1.0-rc.1\n', encoding='utf-8')
        self.assertIn('last_final: vm2.0.0', run('tags', '--prefix', 'vm', '--tags-file', self.tags)[1])
        out = run('next', '--prefix', 'v', '--tags-file', self.tags, '--changelog', self.changelog)[1]
        self.assertIn('candidate v1.3.0-rc.1', out)
        out = run('next', '--prefix', 'vm', '--tags-file', self.tags, '--changelog', self.changelog)[1]
        self.assertIn('candidate vm2.1.0-rc.2', out)
        code, out, err = run('entry', '--category', 'Product', '--text', 'P.', self.changelog)
        self.assertEqual(code, 0)
        self.assertIn('### Product\n\n- P.\n', out)
        self.assertIn('entry added', err)
        self.assertEqual(run('entry', '--category', 'P', '--text', 'x', '--section', '9.0.0', self.changelog)[0], 1)
        self.assertEqual(run('entry', '--category', 'P', self.changelog)[0], 2)

    def test_transformations_print_the_text(self):
        """to-rc and to-final print the new text and say what they did; nothing to release exits 1."""
        code, out, err = run('to-rc', '--label', '1.3.0-rc.1', '--date', '2026-12-05', self.changelog)
        self.assertEqual(code, 0)
        self.assertIn('## [1.3.0-rc.1] - 2026-12-05', out)
        self.assertIn('released as', err)
        code, final, _ = run('to-final', '--version', '1.3.0', '--date', '2026-12-20', '-', stdin=out)
        self.assertEqual(code, 0)
        self.assertIn('## [1.3.0] - 2026-12-20', final)
        code, _, err = run('to-final', '--version', '1.4.0', '--date', '2026-12-20', self.changelog)
        self.assertEqual(code, 1)
        self.assertIn('refused: nothing to release', err)
        self.assertEqual(Path(self.changelog).read_text(encoding='utf-8'), CHANGELOG)

    def test_the_major_on_the_command_line(self):
        """The note printed; a higher major refused (exit 1) without --major, taken with it; --help says when."""
        Path(self.changelog).write_text(TestMajor.BREAKING, encoding='utf-8')
        base = ('next', '--tags-file', self.tags, '--changelog', self.changelog)
        code, out, _ = run(*base)
        self.assertEqual(code, 0)
        self.assertIn(f'note: {fv.BREAKING_NOTE}', out)
        code, _, err = run(*base, '--version', '2.0.0')
        self.assertEqual(code, 1)
        self.assertIn('--major', err)
        self.assertIn('version 2.0.0', run(*base, '--version', '2.0.0', '--major')[1])
        self.assertIn('candidate v2.0.0-rc.1', run(*base, '--major')[1])
        self.assertEqual(run(*base, '--version', '1.3.0', '--major')[0], 2)
        to_rc = ('to-rc', '--label', '2.0.0-rc.1', '--date', '2026-12-05')
        self.assertEqual(run(*to_rc, self.changelog)[0], 1)
        self.assertEqual(run(*to_rc, '--major', self.changelog)[0], 0)
        self.assertIn('only when the human asked for a major increment explicitly', run('--help')[1])

    def test_groups_on_the_command_line(self):
        """next lists the groups (text and JSON); to-rc and to-final take --prefix (default v); entry --group; check."""
        Path(self.changelog).write_text(GROUPS, encoding='utf-8')
        Path(self.tags).write_text('v0.1.0\n', encoding='utf-8')
        code, out, _ = run('next', '--tags-file', self.tags, '--changelog', self.changelog)
        self.assertEqual(code, 0)
        self.assertIn('candidate v0.3.0-rc.1 (section [0.3.0-rc.1], new cycle)', out)
        self.assertTrue(out.endswith(
            'group: 0.3.0 minor Git flow\ngroup: 0.2.1 patch Requests index\ngroup: 0.2.0 minor Installer\n'
        ))  # fmt: skip
        data = json.loads(run('next', '--json', '--tags-file', self.tags, '--changelog', self.changelog)[1])
        self.assertEqual([g['version'] for g in data['groups']], ['0.3.0', '0.2.1', '0.2.0'])
        self.assertNotIn('group:', run('next', '--tags-file', self.tags, '--changelog', '-', stdin=CHANGELOG)[1])
        code, rc, err = run('to-rc', '--label', '0.3.0-rc.1', '--date', '2026-12-09', self.changelog)
        self.assertEqual(code, 0)
        self.assertIn('Published within v0.3.0-rc.1.', rc)
        code, _, err = run('to-rc', '--label', '0.2.0-rc.1', '--date', '2026-12-09', self.changelog)
        self.assertEqual(code, 1)
        self.assertIn('0.2.0 given, 0.3.0 computed', err)
        vm = run('to-rc', '--label', '0.3.0-rc.1', '--date', '2026-12-09', '--prefix', 'vm', self.changelog)[1]
        self.assertIn('Published within vm0.3.0-rc.1.', vm)
        final = run('to-final', '--version', '0.3.0', '--date', '2026-12-20', '--prefix', 'vm', '-', stdin=vm)[1]
        self.assertEqual(final.count('Published within vm0.3.0.'), 2)
        self.assertIn(
            'Published within v0.3.0.', run('to-final', '--version', '0.3.0', '--date', '2026-12-20', '-', stdin=rc)[1]
        )
        code, out, err = run(
            'entry', '--group', 'Docs', '--size', 'patch', '--category', 'Added', '--text', 'G.', self.changelog
        )
        self.assertEqual(code, 0)
        self.assertIn('## [Unreleased]\n\n### Docs (patch)\n\n#### Added\n\n- G.\n\n### Git flow (minor)', out)
        self.assertIn('entry added under #### Added of the group Docs (patch)', err)
        for bad in (
            ('--group', 'G', '--text', 'x'),
            ('--group', 'G', '--size', 'minor', '--section', '0.1.0', '--text', 'x'),
            ('--size', 'minor', '--category', 'Added', '--text', 'x'),
            ('--text', 'x'),
        ):
            self.assertEqual(run('entry', *bad, self.changelog)[0], 2, bad)
        self.assertEqual(run('entry', '--group', 'G', '--size', 'minor', '--text', 'x', '-', stdin=CHANGELOG)[0], 1)
        self.assertEqual(run('check', '--groups', self.changelog), (0, f'{self.changelog}: ok\n', ''))
        code, out, _ = run('check', '--groups', '-', stdin=CHANGELOG)
        self.assertEqual(code, 1)
        self.assertEqual(out.splitlines()[0][:5], '-:7: ')
        self.assertEqual(run('check', '-', stdin=CHANGELOG)[0], 0)
        code, out, _ = run('check', '-', stdin=GROUPS.replace('#### Fixed', '#### Bugs'))
        self.assertEqual((code, out[:6]), (1, '-:15: '))
        self.assertIn('entry --group', run('--help')[1])

    def test_the_precondition_of_the_tags_is_in_the_help(self):
        """W-2: only local tags are read; --help tells the caller to fetch them first."""
        self.assertIn('the caller fetches tags first: git fetch --tags', run('--help')[1])

    def test_crlf_and_bom_kept_through_the_command_line(self):
        """W-4, W-6: a CRLF changelog with a BOM, from a file and from stdin, leaves CRLF with its BOM."""
        raw = ('\ufeff' + CHANGELOG).replace('\n', '\r\n')
        Path(self.changelog).write_bytes(raw.encode('utf-8'))
        expected = raw.replace('## [Unreleased]\r\n', '## [Unreleased]\r\n\r\n## [1.3.0-rc.1] - 2026-12-05\r\n')
        code, out, _ = run('to-rc', '--label', '1.3.0-rc.1', '--date', '2026-12-05', self.changelog)
        self.assertEqual((code, out), (0, expected))
        stdin = io.TextIOWrapper(io.BytesIO(raw.encode('utf-8')), encoding='utf-8')
        with mock.patch.object(fv.sys, 'stdin', stdin):
            self.assertEqual(run('to-rc', '--label', '1.3.0-rc.1', '--date', '2026-12-05', '-')[1], expected)
        command = [sys.executable, '-I', str(SCRIPTS / 'flow-version.py'), 'to-final', '--version', '1.3.0']
        done = subprocess.run(
            [*command, '--date', '2026-12-20', '-'], input=expected.encode('utf-8'), capture_output=True, check=False
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stdout, expected.replace('[1.3.0-rc.1]', '[1.3.0]').replace('12-05', '12-20').encode())


@unittest.skipUnless(shutil.which('git'), 'needs git')
class TestRealGit(unittest.TestCase):
    """The reads of a real repository: billing-sdk with a bare remote (part of AC-5)."""

    def setUp(self):
        """billing-sdk tagged v1.2.0 on developer, pushed to a bare remote."""
        self.folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.folder)
        env = {'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_CONFIG_NOSYSTEM': '1', 'GIT_AUTHOR_NAME': 't'}
        env.update(
            {'GIT_AUTHOR_EMAIL': 't@example.com', 'GIT_COMMITTER_NAME': 't', 'GIT_COMMITTER_EMAIL': 't@example.com'}
        )
        patcher = mock.patch.dict(os.environ, env)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.repo = os.path.join(self.folder, 'billing-sdk')
        remote = os.path.join(self.folder, 'billing-sdk.git')
        self.git('init', '-q', '--bare', remote, cwd=self.folder)
        self.git('init', '-q', '-b', 'developer', self.repo, cwd=self.folder)
        Path(self.repo, 'sdk.txt').write_text('1\n', encoding='utf-8')
        self.git('add', '-A')
        self.git('commit', '-q', '-m', 'sdk')
        self.git('tag', 'v1.2.0')
        self.git('remote', 'add', 'origin', remote)
        self.git('push', '-q', 'origin', 'developer', '--tags')

    def git(self, *args, cwd=None):
        """Runs git in the repository."""
        subprocess.run(['git', *args], cwd=cwd or self.repo, check=True, capture_output=True)

    def test_an_unchanged_sdk_reuses_its_tag(self):
        """unchanged exits 0 until a commit reaches origin/developer; a local commit does not count."""
        code, out, _ = run('unchanged', '--repo', self.repo)
        self.assertEqual(
            (code, out.strip()), (0, 'unchanged: no commit on refs/remotes/origin/developer after v1.2.0; reuse v1.2.0')
        )
        Path(self.repo, 'sdk.txt').write_text('2\n', encoding='utf-8')
        self.git('commit', '-q', '-am', 'change')
        self.assertEqual(run('unchanged', '--repo', self.repo, '--tag', 'v1.2.0')[0], 0)
        self.git('push', '-q', 'origin', 'developer')
        code, out, _ = run('unchanged', '--repo', self.repo, '--tag', 'v1.2.0')
        self.assertEqual(code, 1)
        self.assertIn('changed: 1 commit(s)', out)
        self.assertEqual(run('unchanged', '--repo', self.repo, '--tag', 'v1.2.0', 'other')[0], 0)

    def test_replaced_from_the_repository(self):
        """AC-9 on a real repository: the candidates of 1.4.7 a fix of main took, held by the next candidate."""
        self.git('tag', 'v1.4.6')
        self.git('checkout', '-q', '-b', 'qa')
        for number in (1, 2, 3):
            self.git('commit', '-q', '--allow-empty', '-m', f'rc {number}')
            self.git('tag', f'v1.4.7-rc.{number}')
        self.git('checkout', '-q', 'v1.4.6')
        self.git('commit', '-q', '--allow-empty', '-m', 'fix: cents')
        self.git('tag', 'v1.4.7')
        self.git('checkout', '-q', 'qa')
        self.git('merge', '-q', '--no-ff', '-m', 'way down', 'v1.4.7')
        self.git('tag', 'v1.4.8-rc.1')
        code, out, err = run('replaced', '--repo', self.repo, '--rev', 'v1.4.8-rc.1', '--version', '1.4.8')
        self.assertEqual((code, out), (0, '1.4.7-rc.1,1.4.7-rc.2,1.4.7-rc.3\n'), err)
        code, out, _ = run('replaced', '--repo', self.repo, '--rev', 'v1.4.6', '--version', '1.4.7', '--prefix', 'v')
        self.assertEqual((code, out), (0, '\n'))
        self.assertEqual(run('replaced', '--repo', self.repo, '--rev', 'gone', '--version', '1.4.8')[0], 1)
        self.assertEqual(run('replaced', '--repo', self.repo, '--rev', 'qa', '--version', 'v1.4.8')[0], 2)

    def test_tags_and_next_from_the_repository(self):
        """The tags of the repository feed tags and next."""
        changelog = os.path.join(self.folder, 'CHANGELOG.md')
        Path(changelog).write_text(CHANGELOG, encoding='utf-8')
        self.git('tag', 'v1.3.0-rc.1')
        self.assertIn('open_cycle: 1.3.0', run('tags', '--repo', self.repo)[1])
        self.assertIn('candidate v1.3.0-rc.2', run('next', '--repo', self.repo, '--changelog', changelog)[1])
        self.assertEqual(run('tags', '--repo', self.folder)[0], 2)


NUMBERED = """# Changelog

## [Unreleased]

## [0.49.3-rc.1] - 2026-12-31

### Fixed

- The notes hold every version.

## [0.49.2-rc.1] - 2026-12-31

**Changelog update**.

### Changed

- Last version updated to: 0.49.1.

## [0.49.1] - 2026-12-31

**A loose file holds no flow**.

### Fixed

- The flow goes on.

## [0.49.0] - 2026-12-30

### Added

- Errors in the code during development.

## [0.45.7] - 2026-12-20

### Fixed

- Deliveries.
"""


class TestSince(unittest.TestCase):
    """A production releases every version since the previous final one: the sections a changelog update numbered
    (final, with no tag of their own) say they were published within it, as the cycle's candidates do."""

    def test_the_numbered_sections_say_the_release_that_publishes_them(self):
        """[0.49.1] (grouped: under its title) and [0.49.0] say "Published within v0.49.3.", as [0.49.2] does; the
        top says none; [0.45.7], the previous final, stays as it was; without since, as before."""
        text, _ = fv.to_final(NUMBERED, '0.49.3', '2026-12-31', 'v', ['0.49.2-rc.1'], (0, 45, 7))
        self.assertIn('**A loose file holds no flow**.\n\nPublished within v0.49.3.\n\n### Fixed', text)
        self.assertIn('## [0.49.0] - 2026-12-30\n\nPublished within v0.49.3.\n\n### Added', text)
        self.assertIn('**Changelog update**.\n\nPublished within v0.49.3.\n\n### Changed', text)
        self.assertEqual(text.count('Published within v0.49.3.'), 3)
        self.assertIn('## [0.45.7] - 2026-12-20\n\n### Fixed\n\n- Deliveries.\n', text)
        self.assertNotIn('Published within', text.split('## [0.49.2]')[0])
        before, _ = fv.to_final(NUMBERED, '0.49.3', '2026-12-31', 'v', ['0.49.2-rc.1'])
        self.assertEqual(before.count('Published within v0.49.3.'), 1)
        self.assertEqual(fv.within_since(text, (0, 49, 3), (0, 45, 7), 'v'), text)

    def test_a_single_candidate_above_numbered_sections(self):
        """A candidate with no cycle below it made final: the numbered sections above the previous final say it too,
        with the prefix of the series."""
        top = '## [0.49.3-rc.1] - 2026-12-31\n\n### Fixed\n\n- The notes hold every version.\n\n'
        single = NUMBERED.replace(top, '')
        single = single.replace('## [0.49.2-rc.1]', '## [0.50.0-rc.1]').replace('**Changelog update**.\n\n', '')
        text, _ = fv.to_final(single, '0.50.0', '2026-12-31', 'vm', [], (0, 45, 7))
        self.assertIn('## [0.50.0] - 2026-12-31\n\n### Changed', text)
        self.assertEqual(text.count('Published within vm0.50.0.'), 2)
        self.assertIn('**A loose file holds no flow**.\n\nPublished within vm0.50.0.\n\n### Fixed', text)

    def test_the_previous_final_of_a_release(self):
        """The highest final tag of the series below the version that the commit holds; a candidate, another series,
        a final the commit lacks and one above the version left out; none: None."""
        names = ['v0.45.6', 'v0.45.7', 'v0.49.2-rc.1', 'v0.49.3-rc.1', 'v0.48.0', 'v0.50.0', 'vm0.51.0']
        reads = MergedReader({'R': ['v0.45.6', 'v0.45.7', 'v0.49.2-rc.1', 'v0.49.3-rc.1', 'v0.50.0', 'vm0.51.0']})
        series = fv.tag_format(names, VERSIONS, 'v')
        self.assertEqual(fv.previous_final(reads, series, 'R', (0, 49, 3)), (0, 45, 7))
        self.assertIsNone(fv.previous_final(MergedReader({'R': ['v0.49.3-rc.1']}), series, 'R', (0, 49, 3)))
        self.assertEqual(fv.previous_final(reads, fv.tag_format(names, VERSIONS, 'vm'), 'R', (0, 52, 0)), (0, 51, 0))


if __name__ == '__main__':
    unittest.main()
