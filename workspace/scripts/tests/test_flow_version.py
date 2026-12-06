"""Unit tests of scripts/flow-version.py, in-process so the coverage gate measures them.

The rules run on texts and tag lists, and the reads of a repository on an in-memory reader (FakeReader), so they are
measured where git is not installed; the class that reads a real repository is proven on throwaway repositories with
a bare remote when git is on the machine. Names are invented (acme, billing-api, billing-sdk).
"""

import contextlib
import importlib.util
import io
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
            self.assertEqual(fv.propose(CHANGELOG, fmt(*tags), major=True)['version'], '2.0.0' if not tags else '1.0.0')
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
        self.assertEqual(fv.propose(CHANGELOG, product)['candidate_tag'], 'v0.2.0-rc.2')
        self.assertEqual(fv.propose(CHANGELOG, maintenance)['candidate_tag'], 'vm0.6.0-rc.4')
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

    def test_crlf_kept_and_bad_input(self):
        """CRLF and a BOM kept; an entry or category of more than one line, or empty: usage."""
        raw = ('﻿' + CHANGELOG).replace('\n', '\r\n')
        text, _ = fv.add_entry(raw, 'Fixed', 'Z.')
        self.assertTrue(text.startswith('﻿'))
        self.assertIn('- The total of an invoice.\r\n- Z.\r\n', text)
        for category, entry in (('Fixed', 'a\nb'), ('Fixed', ' '), ('', 'a'), ('A\nB', 'a')):
            with self.assertRaises(fv.Usage):
                fv.add_entry(CHANGELOG, category, entry)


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

    def test_tags_and_next_from_the_repository(self):
        """The tags of the repository feed tags and next."""
        changelog = os.path.join(self.folder, 'CHANGELOG.md')
        Path(changelog).write_text(CHANGELOG, encoding='utf-8')
        self.git('tag', 'v1.3.0-rc.1')
        self.assertIn('open_cycle: 1.3.0', run('tags', '--repo', self.repo)[1])
        self.assertIn('candidate v1.3.0-rc.2', run('next', '--repo', self.repo, '--changelog', changelog)[1])
        self.assertEqual(run('tags', '--repo', self.folder)[0], 2)


if __name__ == '__main__':
    unittest.main()
