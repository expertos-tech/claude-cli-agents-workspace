"""Unit tests of scripts/flow-bugfix.py, in-process so the coverage gate measures them.

The versions run on an in-memory reader (FakeReader); the changelogs on texts; the command line, the order and the
reads of a commit on a throwaway repository when git is on the machine. Names are invented (acme, billing-api,
billing-sdk, example.com).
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
SPEC = importlib.util.spec_from_file_location('flow_bugfix', SCRIPTS / 'flow-bugfix.py')
fb = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(fb)
fv = fb.fv
VERSIONS = {'candidate': 'vX.Y.Z-rc.N', 'final': 'vX.Y.Z', 'not_versions': []}
HAS_GIT = shutil.which('git') is not None
IDENT = (('NAME', 't'), ('EMAIL', 't@example.com'))

MAIN_FIX = """# Changelog

## [Unreleased]

### Fixed

- The total keeps its cents.

## [1.0.0] - 2026-11-01

### Added

- Invoices.
"""
QA_FIX = """# Changelog

## [Unreleased]

### Fixed

- The total accepts no null line.

## [1.1.0-rc.1] - 2026-12-01

### Added

- Retries once.

## [1.0.0] - 2026-11-01

### Added

- Invoices.
"""
DEVELOPER = """# Changelog

## [Unreleased]

### Added

- Invoices by e-mail.

## [1.1.0-rc.1] - 2026-12-01

### Added

- Retries once.

## [1.0.0] - 2026-11-01

### Added

- Invoices.
"""


def run(*argv):
    """Runs main in-process; returns (exit code, stdout, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = fb.main(list(argv))
    return code, out.getvalue(), err.getvalue()


def headings(text):
    """The '## ' headings of a changelog, dates left out."""
    return [line.split(' - ')[0] for line in text.splitlines() if line.startswith('## ')]


def unreleased_entries(text):
    """The list items of the Unreleased section of a changelog, by category: [(category, item)]."""
    log = fv.Changelog(text)
    return [(name, item) for name, items in fv.categories(log.body(log.unreleased())) for item in items]


def section_text(text, label):
    """The lines of the section of a label, heading included, as one text with its blank lines trimmed."""
    log = fv.Changelog(text)
    section = next(s for s in log.sections if s.label == label)
    return ''.join(log.lines[section.start : section.end]).strip()


class FakeReader:
    """The reads of a repo: refs given, ancestry given as (older, newer) pairs."""

    def __init__(self, refs, ancestors=()):
        """refs: {ref: sha}; ancestors: (older, newer) pairs."""
        self.refs, self.ancestors = refs, set(ancestors)

    def commit(self, rev):
        """The sha of a ref, or None."""
        return self.refs.get(rev)

    def is_ancestor(self, older, newer):
        """True for the same commit or a pair given (a ref is read first)."""
        older = self.refs.get(older, older)
        return older == newer or (older, newer) in self.ancestors


def reader(tags, main='M', held=(), branches=None):
    """A FakeReader with the tags (name -> sha) and the branches of the remote origin ({name: (sha, the tags it
    holds)}; default: origin/main at main holding held)."""
    refs = {f'refs/tags/{t}': s for t, s in tags.items()}
    pairs = []
    for name, (sha, hold) in (branches or {'main': (main, held)}).items():
        refs[f'refs/remotes/origin/{name}'] = sha
        pairs += [(tags[t], sha) for t in hold]
    return FakeReader(refs, pairs)


def fmt_of(tags):
    """The format of the tag names given, with the flow's defaults."""
    return fv.tag_format(list(tags), VERSIONS)


class TestVersion(unittest.TestCase):
    """BR-5: the version a fix publishes, the next patch of the version published on its branch."""

    def test_a_production_fix_is_the_patch_of_the_version_main_holds(self):
        """main: X.Y.(Z+1) of the newest final main holds, even with a cycle in QA; the message names what it
        patches."""
        tags = {'v1.0.0': 'A', 'v1.1.0-rc.1': 'B'}
        found = fb.version(reader(tags, held=['v1.0.0']), fmt_of(tags), MAIN_FIX, 'main')
        self.assertEqual(found, ('v1.0.1', '1.0.1', 'final', 'v1.0.1: a patch of v1.0.0'))

    def test_a_candidate_of_qa_never_blocks_the_patch_of_main(self):
        """AC-5: main v1.4.6 with v1.4.7-rc.3 on qa gives v1.4.7."""
        tags = {'v1.4.6': 'A', 'v1.4.7-rc.1': 'B', 'v1.4.7-rc.2': 'C', 'v1.4.7-rc.3': 'D'}
        found = fb.version(reader(tags, held=['v1.4.6']), fmt_of(tags), MAIN_FIX, 'main')
        self.assertEqual(found, ('v1.4.7', '1.4.7', 'final', 'v1.4.7: a patch of v1.4.6'))

    def test_a_qa_fix_is_the_next_patch_as_a_candidate(self):
        """AC-6: qa v1.4.2-rc.4 gives v1.4.3-rc.1, never the next rc of the cycle."""
        tags = {'v1.4.1': 'A', 'v1.4.2-rc.3': 'B', 'v1.4.2-rc.4': 'C'}
        held = reader(tags, branches={'qa': ('C', ['v1.4.1', 'v1.4.2-rc.3', 'v1.4.2-rc.4'])})
        found = fb.version(held, fmt_of(tags), QA_FIX, 'qa')
        self.assertEqual(found, ('v1.4.3-rc.1', '1.4.3-rc.1', 'candidate', 'v1.4.3-rc.1: a patch of v1.4.2-rc.4'))

    def test_a_version_a_final_used_passes_to_the_next_and_no_tag_is_reused(self):
        """qa v1.4.2-rc.4 with v1.4.3 taken by a fix of main: v1.4.4; with v1.4.4-rc.1 there already: rc.2."""
        tags = {'v1.4.2-rc.4': 'C', 'v1.4.3': 'E'}
        held = reader(tags, branches={'qa': ('C', ['v1.4.2-rc.4'])})
        self.assertEqual(fb.version(held, fmt_of(tags), QA_FIX, 'qa')[0], 'v1.4.4-rc.1')
        tags['v1.4.4-rc.1'] = 'F'
        self.assertEqual(fb.version(held, fmt_of(tags), QA_FIX, 'qa')[0], 'v1.4.4-rc.2')

    def test_the_refusals(self):
        """No entry, no branch, no version on it, a newer final elsewhere, a branch with no version: refused."""
        tags = {'v1.0.0': 'A', 'v1.0.1-rc.1': 'C'}
        fmt = fmt_of(tags)
        with self.assertRaisesRegex(fb.Refused, 'no entry in the Unreleased'):
            fb.version(reader(tags), fmt, DEVELOPER.replace('### Added\n\n- Invoices by e-mail.\n', ''), 'qa')
        with self.assertRaisesRegex(fb.Refused, 'has no main'):
            fb.version(FakeReader({}), fmt, MAIN_FIX, 'main')
        with self.assertRaisesRegex(fb.Refused, 'main holds no final version tag'):
            fb.version(reader(tags, held=['v1.0.1-rc.1']), fmt, MAIN_FIX, 'main')
        with self.assertRaisesRegex(fb.Refused, 'qa holds no version tag'):
            fb.version(reader(tags, branches={'qa': ('Q', [])}), fmt, QA_FIX, 'qa')
        tags = {'v1.0.0': 'A', 'v2.0.0': 'D'}
        with self.assertRaisesRegex(fb.Refused, 'v2.0.0 is newer than v1.0.0'):
            fb.version(reader(tags, held=['v1.0.0']), fmt_of(tags), MAIN_FIX, 'main')
        with self.assertRaisesRegex(fb.Usage, 'with a version \\(qa, main\\), not developer'):
            fb.version(reader(tags), fmt_of(tags), MAIN_FIX, 'developer')

    def test_entries_of_a_changelog_without_unreleased(self):
        """No Unreleased: no entries."""
        self.assertEqual(fb.entries('# Changelog\n\n## [1.0.0] - 2026-11-01\n'), [])


class TestTexts(unittest.TestCase):
    """The changelog of the version commit and of a step of the way down."""

    def test_the_patch_releases_unreleased(self):
        """main: Unreleased becomes [X.Y.Z], an empty Unreleased on top; done twice, the same text."""
        text, note = fb.to_patch(MAIN_FIX, '1.0.1', '2026-12-05')
        self.assertEqual(headings(text), ['## [Unreleased]', '## [1.0.1]', '## [1.0.0]'])
        self.assertIn('released as [1.0.1]', note)
        again, note = fb.to_patch(text, '1.0.1', '2026-12-05')
        self.assertEqual(again, text)
        self.assertIn('already done', note)
        self.assertEqual(fb.release_text(MAIN_FIX, 'main', '1.0.1', '2026-12-05'), text)
        last = fb.to_patch('# Changelog\n\n## [Unreleased]\n\n### Fixed\n\n- Cents.\n', '0.1.1', '2026-12-05')[0]
        self.assertTrue(last.endswith('- Cents.\n\n'))

    def test_the_patch_refusals(self):
        """A label that is no X.Y.Z, no entries, or a section already there with new entries."""
        with self.assertRaises(fb.Usage):
            fb.to_patch(MAIN_FIX, '1.0.1-rc.1', '2026-12-05')
        with self.assertRaises(fb.Usage):
            fb.to_patch(MAIN_FIX, '1.0.1', '2026-13-05')
        with self.assertRaisesRegex(fb.Refused, 'no entry'):
            fb.to_patch('# Changelog\n\n## [1.0.0] - 2026-11-01\n', '1.0.1', '2026-12-05')
        text = fb.to_patch(MAIN_FIX, '1.0.1', '2026-12-05')[0]
        with self.assertRaisesRegex(fb.Refused, 'never reused'):
            fb.to_patch(
                text.replace('## [Unreleased]\n', '## [Unreleased]\n\n### Fixed\n\n- More.\n'), '1.0.1', '2026-12-05'
            )

    def test_a_qa_fix_releases_a_new_candidate(self):
        """BR-5: qa: Unreleased becomes its own candidate section [1.1.1-rc.1], the cycle's section left as it is."""
        text = fb.release_text(QA_FIX, 'qa', '1.1.1-rc.1', '2026-12-05')
        self.assertEqual(headings(text), ['## [Unreleased]', '## [1.1.1-rc.1]', '## [1.1.0-rc.1]', '## [1.0.0]'])
        self.assertEqual(section_text(text, '1.1.1-rc.1'),
                         '## [1.1.1-rc.1] - 2026-12-05\n\n### Fixed\n\n- The total accepts no null line.')  # fmt: skip
        self.assertEqual(section_text(text, '1.1.0-rc.1'), section_text(QA_FIX, '1.1.0-rc.1'))
        self.assertEqual(fb.release_text(text, 'qa', '1.1.1-rc.1', '2026-12-05'), text)
        with self.assertRaisesRegex(fb.Usage, 'X.Y.Z<marker>N'):
            fb.release_text(QA_FIX, 'qa', '1.1.1', '2026-12-05')
        with self.assertRaisesRegex(fb.Usage, 'X.Y.Z, not'):
            fb.release_text(MAIN_FIX, 'main', '1.0.1-rc.1', '2026-12-05')

    def test_a_fix_in_group_form_is_one_section(self):
        """An Unreleased in group form: one section, the newest group's title in bold, every entry by category."""
        grouped = MAIN_FIX.replace(
            '### Fixed\n\n- The total keeps its cents.\n',
            '### Cents (patch)\n\n#### Fixed\n\n- The total keeps its cents.\n\n'
            '### Rounding (patch)\n\n- Rounds half up.\n\n#### Fixed\n\n- Rounds the tax.\n',
        )
        text = fb.to_patch(grouped, '1.0.1', '2026-12-05')[0]
        self.assertEqual(headings(text), ['## [Unreleased]', '## [1.0.1]', '## [1.0.0]'])
        self.assertEqual(
            section_text(text, '1.0.1'),
            '## [1.0.1] - 2026-12-05\n\n**Cents**.\n\n- Rounds half up.\n\n### Fixed\n\n- The total keeps its cents.\n'
            '- Rounds the tax.',
        )

    def test_the_way_down_puts_the_patch_below_the_newer_versions(self):
        """main -> qa -> developer: [1.0.1] below the candidate; Unreleased and the newer sections stay."""
        main = fb.to_patch(MAIN_FIX, '1.0.1', '2026-12-05')[0]
        qa = fb.down_text(QA_FIX.replace('### Fixed\n\n- The total accepts no null line.\n\n', ''), main)
        self.assertEqual(headings(qa), ['## [Unreleased]', '## [1.1.0-rc.1]', '## [1.0.1]', '## [1.0.0]'])
        developer = fb.down_text(DEVELOPER, qa)
        self.assertEqual(headings(developer), ['## [Unreleased]', '## [1.1.0-rc.1]', '## [1.0.1]', '## [1.0.0]'])
        self.assertIn('Invoices by e-mail', developer)
        self.assertEqual(fb.down_text(developer, qa), developer)

    def test_the_way_down_of_a_qa_fix_renames_the_candidate(self):
        """qa -> developer: rc.1 replaced by the fix's rc.2; a lower candidate never replaces a higher one."""
        qa = fv.to_rc(QA_FIX, '1.1.0-rc.2', '2026-12-05')[0]
        developer = fb.down_text(DEVELOPER, qa)
        self.assertEqual(headings(developer), ['## [Unreleased]', '## [1.1.0-rc.2]', '## [1.0.0]'])
        self.assertIn('null line', developer)
        self.assertEqual(fb.down_text(developer, DEVELOPER), developer)

    def test_the_way_down_keeps_a_final_of_the_same_version_and_the_edges(self):
        """A final of the version there already: kept; no section at all, or none lower: appended in order."""
        final = DEVELOPER.replace('[1.1.0-rc.1]', '[1.1.0]')
        self.assertEqual(fb.down_text(final, QA_FIX.replace('[1.1.0-rc.1]', '[1.1.0-rc.2]')), final)
        bare = fb.down_text('# Changelog\n', MAIN_FIX)
        self.assertEqual(headings(bare), ['## [1.0.0]'])
        older = fb.down_text('# Changelog\n\n## [Unreleased]\n\n## [0.9.0] - 2026-10-01\n- Old.', MAIN_FIX)
        self.assertEqual(headings(older), ['## [Unreleased]', '## [1.0.0]', '## [0.9.0]'])
        tight = fb.down_text('# Changelog\n\n## [Unreleased]\n- Next.\n## [0.9.0] - 2026-10-01\n', MAIN_FIX)
        self.assertIn('- Next.\n\n## [1.0.0]', tight)
        notes = fb.down_text('# Changelog\n\n## [Notes]\n\nNone.\n', MAIN_FIX)
        self.assertEqual(headings(notes), ['## [Notes]', '## [1.0.0]'])
        crlf = DEVELOPER.replace('\n', '\r\n')
        self.assertTrue(all(line.endswith('\r\n') for line in fb.down_text(crlf, MAIN_FIX).splitlines(True)))


def git(*args, cwd):
    """Runs git quietly in a folder; returns its stdout."""
    env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1')
    env.update({f'GIT_{who}_{what}': value for who in ('AUTHOR', 'COMMITTER') for what, value in IDENT})
    return subprocess.run(['git', *args], cwd=cwd, env=env, check=True, capture_output=True, text=True).stdout


@unittest.skipUnless(HAS_GIT, 'git is not on this machine')
class TestCommandLine(unittest.TestCase):
    """The commands on a throwaway workspace: billing-sdk and acme/billing-api, which depends on it."""

    def setUp(self):
        """projects/billing-sdk (main at v1.0.0, with a fix) and projects/acme/billing-api using it."""
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        sdk = os.path.join(self.root, 'projects', 'billing-sdk')
        api = os.path.join(self.root, 'projects', 'acme', 'billing-api')
        for path, manifest in (
            (sdk, {'name': '@acme/billing-sdk', 'version': '1.0.0'}),
            (api, {'name': 'billing-api', 'dependencies': {'@acme/billing-sdk': '^1.0.0'}}),
        ):
            os.makedirs(path)
            git('init', '-q', '-b', 'main', cwd=path)
            Path(path, 'package.json').write_text(json.dumps(manifest) + '\n', encoding='utf-8')
            Path(path, 'CHANGELOG.md').write_text(MAIN_FIX.split('### Fixed')[0] + MAIN_FIX.split('cents.\n\n')[1])
            git('add', '-A', cwd=path)
            git('commit', '-q', '-m', 'release', cwd=path)
            git('tag', '-a', '-m', 'v1.0.0', 'v1.0.0', cwd=path)
        Path(sdk, 'CHANGELOG.md').write_text(MAIN_FIX, encoding='utf-8')
        git('commit', '-q', '-am', 'fix: cents', cwd=sdk)
        self.sdk, self.api = sdk, api
        self.fix = git('rev-parse', 'HEAD', cwd=sdk).strip()

    def test_order_version_changelog(self):
        """order: the dependency first; version and changelog of the fix's commit."""
        code, out, _ = run('order', '--root', self.root, 'acme/billing-api', 'projects/billing-sdk')
        self.assertEqual((code, out.split()), (0, ['projects/billing-sdk', 'projects/acme/billing-api']))
        code, out, err = run('version', '--repo', self.sdk, '--rev', self.fix, '--target', 'main', '--remote', '')
        self.assertEqual((code, out.split('\t')[:3]), (0, ['v1.0.1', '1.0.1', 'final']), err)
        code, out, _ = run('changelog', '--repo', self.sdk, '--rev', self.fix, '--target', 'main', '--label', '1.0.1',
                           '--date', '2026-12-05')  # fmt: skip
        self.assertEqual(code, 0)
        self.assertIn('## [1.0.1] - 2026-12-05', out)

    def test_down_changelog_and_the_refusals(self):
        """down-changelog on files; a repo outside projects/, a commit with no changelog, no repo: refused."""
        ours, theirs = Path(self.root, 'ours.md'), Path(self.root, 'theirs.md')
        ours.write_text(DEVELOPER, encoding='utf-8')
        theirs.write_text(fb.to_patch(MAIN_FIX, '1.0.1', '2026-12-05')[0], encoding='utf-8')
        code, out, _ = run('down-changelog', str(ours), str(theirs))
        self.assertEqual(code, 0)
        self.assertIn('## [1.0.1] - 2026-12-05', out)
        code, _, err = run('order', '--root', self.root, 'globex/shop-web')
        self.assertEqual(code, 1)
        self.assertIn('not a repo of projects/: projects/globex/shop-web', err)
        git('rm', '-q', 'CHANGELOG.md', cwd=self.api)
        git('commit', '-q', '-m', 'no changelog', cwd=self.api)
        code, _, err = run('version', '--repo', self.api, '--rev', 'HEAD', '--target', 'qa')
        self.assertEqual(code, 1)
        self.assertIn('no CHANGELOG.md', err)

    def test_usage(self):
        """--help prints the usage; no command, an unknown one or missing parts are usage errors."""
        self.assertEqual(run('--help')[0], 0)
        self.assertIn('down-changelog', run('--help')[1])
        self.assertEqual(run()[0], 2)
        self.assertEqual(run('bogus')[0], 2)
        self.assertEqual(run('order')[0], 2)
        self.assertEqual(run('version', '--repo', self.sdk, '--rev', 'HEAD', '--target', 'dev')[0], 2)


class FakeRepo(FakeReader):
    """A FakeReader that also lists its tags, as fv.Reader does."""

    def __init__(self, tags, main, held, branches=None):
        """tags: {name: sha}; main: the sha of origin/main; held: the tags main holds; or branches as reader takes
        them."""
        base = reader(tags, main, held, branches)
        super().__init__(base.refs, base.ancestors)
        self.names = sorted(tags)
        self.repo = 'projects/billing-sdk'

    def tags(self):
        """The tag names, sorted."""
        return self.names


class TestCommandLineOffline(unittest.TestCase):
    """The commands with the reads of git replaced, so they are measured where git is not installed."""

    def setUp(self):
        """A billing-sdk at v1.0.0 on main, its fix in Unreleased."""
        repo = FakeRepo({'v1.0.0': 'A'}, 'A', ['v1.0.0'])
        for patcher in (mock.patch.object(fv, 'Reader', lambda path: repo),
                        mock.patch.object(fb.fpm, 'read_blob', return_value=MAIN_FIX)):  # fmt: skip
            self.addCleanup(patcher.stop)
            self.blob = patcher.start()

    def test_version_and_changelog(self):
        """version prints the patch; changelog the released text; a commit with no changelog is refused."""
        code, out, err = run('version', '--repo', 'projects/billing-sdk', '--rev', 'F', '--target', 'main')
        self.assertEqual((code, out.split('\t')[:3]), (0, ['v1.0.1', '1.0.1', 'final']), err)
        code, out, _ = run('changelog', '--repo', 'projects/billing-sdk', '--rev', 'F', '--target', 'main',
                           '--label', '1.0.1', '--date', '2026-12-05')  # fmt: skip
        self.assertEqual(code, 0)
        self.assertIn('## [1.0.1] - 2026-12-05', out)
        self.blob.return_value = None
        code, _, err = run('version', '--repo', 'projects/billing-sdk', '--rev', 'F', '--target', 'qa')
        self.assertEqual(code, 1)
        self.assertIn('no CHANGELOG.md on F of projects/billing-sdk', err)

    def test_order_and_down_changelog(self):
        """order on a given graph, the dependency first; down-changelog on files; the usage errors."""
        graph = {'projects/acme/billing-api': {'projects/billing-sdk': []}, 'projects/billing-sdk': {}}
        with mock.patch.object(fb.fd, 'build_graph', return_value=(graph, [], sorted(graph))):
            code, out, _ = run('order', '--root', '.', 'acme/billing-api', 'projects/billing-sdk')
            self.assertEqual((code, out.split()), (0, ['projects/billing-sdk', 'projects/acme/billing-api']))
            code, _, err = run('order', 'globex/shop-web')
            self.assertEqual(code, 1)
            self.assertIn('not a repo of projects/: projects/globex/shop-web', err)
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        ours, theirs = Path(folder, 'ours.md'), Path(folder, 'theirs.md')
        ours.write_text(DEVELOPER, encoding='utf-8')
        theirs.write_text(fb.to_patch(MAIN_FIX, '1.0.1', '2026-12-05')[0], encoding='utf-8')
        code, out, _ = run('down-changelog', str(ours), str(theirs))
        self.assertEqual(code, 0)
        self.assertIn('## [1.0.1] - 2026-12-05', out)
        self.assertEqual(run('--help')[0], 0)
        self.assertEqual(run()[0], 2)
        self.assertEqual(run('order')[0], 2)
        self.assertEqual(run('changelog', '--repo', 'x', '--rev', 'F', '--target', 'main', '--label', 'v', '--date',
                             '2026-12-05')[0], 2)  # fmt: skip


def released_items(text):
    """Every list item of the released (final and candidate) sections of a changelog."""
    log = fv.Changelog(text)
    return {item for s in log.sections if s.kind in ('final', 'candidate') for item in fb.items_of(log, s)}


GROUPED_DEVELOPER = """# Changelog

## [Unreleased]

### Invoices by e-mail (minor)

- Invoices go by e-mail.

#### Added

- A mail template.

### Retries (patch)

#### Fixed

- Retries once more.

## [1.1.0-rc.1] - 2026-12-01

**Retries**.

### Added

- Retries once.

## [1.0.0] - 2026-11-01

### Added

- Invoices.
"""


class TestRealCase(unittest.TestCase):
    """BR-9's real case, reproduced first (AC-7): the fix's version published in qa (its section released from the
    fix's Unreleased), then its way down into a developer with an Unreleased of its own. Run on the down-changelog
    before this change (down_text(ours, theirs) over a qa fix renamed in place) it failed: the fix's text was never in
    Unreleased; no other entry of a released section reached Unreleased there (the defect seen in real use came from
    a way down made outside the flow)."""

    def check(self, developer, qa, fix):
        """The fix's text once in Unreleased, no other released entry there, the fix's section unchanged."""
        found = unreleased_entries(developer)
        fixed = [item for name, item in found if 'null line' in item]
        self.assertEqual(fixed, ['- The total accepts no null line.'], developer)
        others = [item for _, item in found if item in released_items(qa) and 'null line' not in item]
        self.assertEqual(others, [], developer)
        self.assertEqual(section_text(developer, fix), section_text(qa, fix))

    def test_the_way_down_into_a_developer_with_its_own_unreleased(self):
        """The fix's text once in Fixed of Unreleased, its released section unchanged in its place, and no other entry
        of a released section in Unreleased; run again, the same text."""
        qa = fb.release_text(QA_FIX, 'qa', '1.1.1-rc.1', '2026-12-05')
        developer = fb.down_text(DEVELOPER, qa, fix='1.1.1-rc.1')
        self.check(developer, qa, '1.1.1-rc.1')
        self.assertIn(('Fixed', '- The total accepts no null line.'), unreleased_entries(developer))
        self.assertIn(('Added', '- Invoices by e-mail.'), unreleased_entries(developer))
        self.assertEqual(headings(developer)[1:], ['## [1.1.1-rc.1]', '## [1.1.0-rc.1]', '## [1.0.0]'])
        self.assertEqual(fb.down_text(developer, qa, fix='1.1.1-rc.1'), developer)

    def test_the_way_down_into_a_changelog_of_groups(self):
        """Groups: the text in #### Fixed of the newest group, never a group of its own; an entry already there is
        not repeated."""
        qa = fb.release_text(QA_FIX, 'qa', '1.1.1-rc.1', '2026-12-05')
        developer = fb.down_text(GROUPED_DEVELOPER, qa, fix='1.1.1-rc.1')
        draft = fv.Draft(fv.Changelog(developer))
        self.assertEqual([g.title for g in draft.groups], ['Invoices by e-mail', 'Retries'])
        self.assertEqual(dict(draft.groups[0].entries())['Fixed'], ['- The total accepts no null line.'])
        self.assertEqual(fv.check_text(developer, groups=True), [])
        self.assertEqual(fb.down_text(developer, qa, fix='1.1.1-rc.1'), developer)
        self.check(developer.replace('#### ', '### '), qa, '1.1.1-rc.1')

    def test_an_empty_unreleased_of_a_changelog_of_groups_takes_nothing(self):
        """No group to hold it: the fix stays in its own section only, and the note says so."""
        empty = (
            GROUPED_DEVELOPER.split('### Invoices by e-mail (minor)')[0]
            + '## [1.1.0-rc.1]'
            + (GROUPED_DEVELOPER.split('## [1.1.0-rc.1]')[1])
        )
        qa = fb.release_text(QA_FIX, 'qa', '1.1.1-rc.1', '2026-12-05')
        text, notes = fb.down_changelog(empty, qa, fix='1.1.1-rc.1')
        self.assertEqual(unreleased_entries(text), [])
        self.assertIn('the fix stays in its own section only', notes[-1])


AC5_MAIN = """# Changelog

## [Unreleased]

### Fixed

- The total keeps its cents.

## [1.4.6] - 2026-11-01

### Added

- Invoices.
"""
AC5_QA = """# Changelog

## [Unreleased]

## [1.4.7-rc.3] - 2026-12-01

### Added

- Retries once.

### Fixed

- Timeouts.

## [1.4.6] - 2026-11-01

### Added

- Invoices.
"""
AC5_DEVELOPER = AC5_QA.replace('## [Unreleased]\n', '## [Unreleased]\n\n### Added\n\n- Invoices by e-mail.\n')
AC5_TAGS = ['v1.4.6', 'v1.4.7-rc.1', 'v1.4.7-rc.2', 'v1.4.7-rc.3', 'v1.4.7']


class TestDownVersion(unittest.TestCase):
    """BR-6: a lower branch changes number on the way down only when it holds the version the fix took."""

    def test_the_rows_of_a_branch_with_version_tags(self):
        """qa at v1.4.7-rc.3, fix v1.4.7: v1.4.8-rc.1; v1.5.8-rc.6: v1.5.8-rc.7; v1.4.6 (closed): a fast-forward."""
        fmt = fmt_of(AC5_TAGS + ['v1.5.8-rc.6'])
        self.assertEqual(fb.down_tagged(fmt, 'v1.4.7', fv.parse_tag('v1.4.7-rc.3'), 'qa'),
                         ('tag', 'v1.4.8-rc.1', '1.4.8-rc.1', 'v1.4.8-rc.1: includes the fix v1.4.7'))  # fmt: skip
        self.assertEqual(fb.down_tagged(fmt, 'v1.4.7', fv.parse_tag('v1.5.8-rc.6'), 'qa'),
                         ('tag', 'v1.5.8-rc.7', '1.5.8-rc.7', 'v1.5.8-rc.7: includes the fix v1.4.7'))  # fmt: skip
        found = fb.down_tagged(fmt, 'v1.4.7', fv.parse_tag('v1.4.6'), 'qa')
        self.assertEqual(found[:3], ('fast-forward', 'v1.4.7', '1.4.7'))
        self.assertIn('qa holds v1.4.6, a closed cycle', found[3])
        self.assertEqual(fb.down_tagged(fmt, 'v1.4.7', None)[0], 'fast-forward')
        busy = fmt_of(AC5_TAGS + ['v1.4.8-rc.1', 'v1.4.9'])
        self.assertEqual(fb.down_tagged(busy, 'v1.4.7', fv.parse_tag('v1.4.7-rc.3'))[1], 'v1.4.10-rc.1')
        self.assertEqual(fb.down_tagged(fmt, 'v1.4.7', fv.parse_tag('v1.4.5-rc.2'))[1], 'v1.4.8-rc.1')
        series = fv.tag_format(['vm1.4.7-rc.3', 'vm1.4.7', 'v2.0.0'], VERSIONS, 'vm')
        self.assertEqual(fb.down_tagged(series, 'vm1.4.7', fv.parse_tag('vm1.4.7-rc.3'))[1], 'vm1.4.8-rc.1')
        with self.assertRaises(fb.Usage):
            fb.down_tagged(fmt, 'latest', None)

    def test_the_rows_of_a_branch_with_no_version_tags(self):
        """developer: top title 1.4.8 (or 1.4.7, below it) with the fix v1.4.8-rc.1 moves to 1.4.9; Unreleased or
        1.6.2: unchanged."""
        fmt = fmt_of(AC5_TAGS + ['v1.4.8-rc.1'])
        self.assertEqual(fb.down_titled(fmt, 'v1.4.8-rc.1', '1.4.8')[:3], ('title', '-', '1.4.9'))
        self.assertEqual(fb.down_titled(fmt, 'v1.4.8-rc.1', 'Unreleased')[:3], ('unchanged', '-', 'Unreleased'))
        self.assertEqual(fb.down_titled(fmt, 'v1.4.8-rc.1', '1.6.2')[:3], ('unchanged', '-', '1.6.2'))
        # A top title below the fix's version: a version never goes back, it moves to the next free patch above the
        # fix's.
        self.assertEqual(fb.down_titled(fmt, 'v1.4.8-rc.1', '1.4.7')[:3], ('title', '-', '1.4.9'))
        self.assertEqual(fb.top_title('# C\n\n## [1.4.8] - Unreleased\n\n## [1.4.7] - 2026-12-01\n'), '1.4.8')
        self.assertEqual(fb.top_title(AC5_DEVELOPER), 'Unreleased')
        self.assertEqual(fb.top_title('# C\n'), 'Unreleased')
        with self.assertRaises(fb.Usage):
            fb.down_titled(fmt, 'latest', '1.4.8')

    def test_down_version_reads_the_lower_branch(self):
        """AC-5 by the branches: qa by its tags, developer by its CHANGELOG.md; a rerun after the merge: done."""
        tags = {name: name for name in AC5_TAGS}
        qa = reader(tags, branches={'qa': ('Q', ['v1.4.6', 'v1.4.7-rc.3']), 'developer': ('D', ['v1.4.6'])})
        fmt = fmt_of(AC5_TAGS)
        found = fb.down_version(qa, fmt, 'qa', 'v1.4.7', 'origin')
        self.assertEqual(found, ('tag', 'v1.4.8-rc.1', '1.4.8-rc.1', 'v1.4.8-rc.1: includes the fix v1.4.7'))
        built = AC5_DEVELOPER.replace('## [Unreleased]', '## [1.4.8] - Unreleased')
        self.assertEqual(
            fb.down_version(qa, fmt, 'developer', 'v1.4.8-rc.1', 'origin', text=built)[:3], ('title', '-', '1.4.9')
        )
        self.assertEqual(
            fb.down_version(qa, fmt, 'developer', 'v1.4.8-rc.1', 'origin', text=AC5_DEVELOPER)[0], 'unchanged'
        )
        tags['v1.4.8-rc.1'] = 'R'
        merged = reader(tags, branches={'qa': ('R', ['v1.4.7', 'v1.4.7-rc.3', 'v1.4.8-rc.1'])})
        found = fb.down_version(merged, fmt_of(tags), 'qa', 'v1.4.7', 'origin')
        self.assertEqual(found[:3], ('done', 'v1.4.8-rc.1', '1.4.8-rc.1'))
        with self.assertRaisesRegex(fb.Refused, 'has no developer'):
            fb.down_version(merged, fmt, 'developer', 'v1.4.7', 'origin', text='')
        with self.assertRaisesRegex(fb.Usage, 'not feat/x'):
            fb.down_version(merged, fmt, 'feat/x', 'v1.4.7', 'origin')


class TestDownChangelog(unittest.TestCase):
    """BR-9: the flow writes the CHANGELOG.md of each lower branch; AC-5 and the other rows of BR-6."""

    def test_a_fix_of_main_down_to_qa_and_developer(self):
        """AC-5: qa's cycle becomes [1.4.8-rc.1] with the fix in Fixed and [1.4.7] below it, unchanged; developer
        mirrors qa, the fix once in Fixed of its Unreleased, its stale [1.4.7-rc.3] dropped; reruns change nothing."""
        main = fb.to_patch(AC5_MAIN, '1.4.7', '2026-12-14')[0]
        qa, notes = fb.down_changelog(AC5_QA, main, '1.4.7', '1.4.8-rc.1', '2026-12-14')
        self.assertEqual(headings(qa), ['## [Unreleased]', '## [1.4.8-rc.1]', '## [1.4.7]', '## [1.4.6]'])
        self.assertEqual(section_text(qa, '1.4.7'), section_text(main, '1.4.7'))
        self.assertIn('### Fixed\n\n- Timeouts.\n- The total keeps its cents.', section_text(qa, '1.4.8-rc.1'))
        self.assertEqual(
            notes, ['the top version became [1.4.8-rc.1]', '1 entr(y/ies) of the fix in Fixed of [1.4.8-rc.1]']
        )
        self.assertEqual(fb.down_text(qa, main, '1.4.7', '1.4.8-rc.1', '2026-12-14'), qa)
        developer = fb.down_text(AC5_DEVELOPER, qa, '1.4.7')
        self.assertEqual(headings(developer), ['## [Unreleased]', '## [1.4.8-rc.1]', '## [1.4.7]', '## [1.4.6]'])
        self.assertEqual(unreleased_entries(developer),
                         [('Added', '- Invoices by e-mail.'), ('Fixed', '- The total keeps its cents.')])  # fmt: skip
        self.assertEqual(fb.down_text(developer, qa, '1.4.7'), developer)

    def test_another_version_takes_its_next_rc(self):
        """qa v1.5.8-rc.6, fix v1.4.7: the cycle renamed [1.5.8-rc.7]; developer's rc.6 replaced by it."""
        main = fb.to_patch(AC5_MAIN, '1.4.7', '2026-12-14')[0]
        cycle = AC5_QA.replace('1.4.7-rc.3', '1.5.8-rc.6')
        qa = fb.down_text(cycle, main, '1.4.7', '1.5.8-rc.7', '2026-12-14')
        self.assertEqual(headings(qa), ['## [Unreleased]', '## [1.5.8-rc.7]', '## [1.4.7]', '## [1.4.6]'])
        developer = fb.down_text(AC5_DEVELOPER.replace('1.4.7-rc.3', '1.5.8-rc.6'), qa, '1.4.7')
        self.assertEqual(headings(developer), headings(qa))

    def test_a_title_being_built_moves(self):
        """developer "## [1.4.8] - Unreleased", fix v1.4.8-rc.1: the title becomes 1.4.9 and takes the fix."""
        qa = fb.release_text(AC5_QA.replace('## [Unreleased]\n', '## [Unreleased]\n\n### Fixed\n\n- Cents.\n'), 'qa',
                             '1.4.8-rc.1', '2026-12-14')  # fmt: skip
        built = AC5_DEVELOPER.replace('## [Unreleased]', '## [1.4.8] - Unreleased')
        developer = fb.down_text(built, qa, '1.4.8-rc.1', '1.4.9')
        self.assertEqual(headings(developer)[:2], ['## [1.4.9]', '## [1.4.8-rc.1]'])
        self.assertIn('## [1.4.9] - Unreleased', developer)
        self.assertIn(('Fixed', '- Cents.'), unreleased_entries(developer))

    def test_a_grouped_cycle_renamed_with_its_published_lines(self):
        """A grouped top renamed: its lower group's "Published within" line follows; the fix in ### Fixed after the
        bold title, as the last category."""
        cycle = (
            '# Changelog\n\n## [Unreleased]\n\n## [1.5.0-rc.2] - 2026-12-01\n\n**Exports**.\n\n### Added\n\n- CSV.\n\n'
            '## [1.4.7-rc.2] - 2026-12-01\n\n**Retries**.\n\nPublished within v1.5.0-rc.2.\n\n### Fixed\n\n'
            '- Retries once.\n\n## [1.4.6] - 2026-11-01\n\n### Added\n\n- Invoices.\n'
        )
        main = fb.to_patch(AC5_MAIN, '1.4.7', '2026-12-14')[0]
        qa = fb.down_text(cycle, main, '1.4.7', '1.5.0-rc.3', '2026-12-14')
        self.assertIn('Published within v1.5.0-rc.3.', qa)
        self.assertNotIn('rc.2.', qa.split('## [1.4.7-rc.2]')[1].split('###')[0])
        self.assertIn('**Exports**.\n\n### Added\n\n- CSV.\n\n### Fixed\n\n- The total keeps its cents.\n',
                      section_text(qa, '1.5.0-rc.3') + '\n')  # fmt: skip
        self.assertIn('## [1.4.7-rc.2]', qa)

    def test_a_candidate_with_entries_of_its_own_stays(self):
        """A candidate of the version the fix took, with an entry the fix's file lacks: kept, below the final."""
        main = fb.to_patch(AC5_MAIN, '1.4.7', '2026-12-14')[0]
        developer = fb.down_text(AC5_DEVELOPER, main, '1.4.7')
        self.assertEqual(headings(developer), ['## [Unreleased]', '## [1.4.7]', '## [1.4.7-rc.3]', '## [1.4.6]'])

    def test_the_line_ends_and_the_refusals(self):
        """CRLF and a BOM kept; no such fix section, a candidate --top with no date or no open cycle, a title --top
        on a bare Unreleased, a --top that is no label: refused or usage."""
        main = fb.to_patch(AC5_MAIN, '1.4.7', '2026-12-14')[0]
        crlf = '﻿' + AC5_QA.replace('\n', '\r\n')
        qa = fb.down_text(crlf, main, '1.4.7', '1.4.8-rc.1', '2026-12-14')
        self.assertTrue(qa.startswith('﻿# Changelog\r\n'))
        self.assertTrue(all(line.endswith('\r\n') for line in qa[1:].splitlines(True)))
        with self.assertRaisesRegex(fb.Refused, 'no released section \\[1.4.9\\]'):
            fb.down_text(AC5_QA, main, '1.4.9')
        with self.assertRaisesRegex(fb.Usage, 'needs --date'):
            fb.down_text(AC5_QA, main, '1.4.7', '1.4.8-rc.1')
        with self.assertRaisesRegex(fb.Refused, 'no candidate of an open cycle'):
            fb.down_text(AC5_MAIN, main, '1.4.7', '1.4.8-rc.1', '2026-12-14')
        with self.assertRaisesRegex(fb.Refused, 'not a version being built'):
            fb.down_text(AC5_DEVELOPER, main, '1.4.7', '1.4.9')
        with self.assertRaisesRegex(fb.Usage, '--top must be'):
            fb.down_text(AC5_DEVELOPER, main, '1.4.7', 'v1.4.9')

    def test_put_items_edges(self):
        """A category already there takes the item last; a category before which no later one comes goes last; an
        item with a continuation line keeps it; a file with no final newline."""
        text = '# C\n\n## [Unreleased]\n\n### Security\n\n- Pinned.'
        out, count = fb.put_items(text, 0, ['- One.\n  more.'])
        self.assertEqual(count, 1)
        self.assertEqual(out, '# C\n\n## [Unreleased]\n\n### Fixed\n\n- One.\n  more.\n\n### Security\n\n- Pinned.')
        out, _ = fb.put_items('# C\n\n## [Unreleased]\n\n### Fixed\n\n- Zero.', 0, ['- One.'])
        self.assertEqual(out, '# C\n\n## [Unreleased]\n\n### Fixed\n\n- Zero.\n- One.\n')
        out, _ = fb.put_items('# C\n\n## [Unreleased]\n### Fixed\n## [1.0.0] - 2026-11-01\n', 0, ['- One.'])
        self.assertEqual(out, '# C\n\n## [Unreleased]\n### Fixed\n\n- One.\n\n## [1.0.0] - 2026-11-01\n')
        self.assertEqual(fb.put_items(out, 0, ['- One.']), (out, 0))
        main = fb.to_patch(AC5_MAIN, '1.4.7', '2026-12-14')[0]
        no_unreleased = fb.down_text('# C\n\n## [1.4.6] - 2026-11-01\n', main, '1.4.7')
        self.assertEqual(unreleased_entries(no_unreleased), [('Fixed', '- The total keeps its cents.')])


@unittest.skipUnless(HAS_GIT, 'git is not on this machine')
class TestPackage(unittest.TestCase):
    """BR-11, AC-10: the package of a way down with a conflict; nothing else changes."""

    def setUp(self):
        """billing-api: a base, main with the fix of total.txt, qa with its own change of total.txt and a new file."""
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        repo = self.repo = os.path.join(self.root, 'billing-api')
        os.makedirs(repo)
        git('init', '-q', '-b', 'main', cwd=repo)
        Path(repo, 'total.txt').write_text('total = 1\n', encoding='utf-8')
        git('add', '-A', cwd=repo)
        git('commit', '-q', '-m', 'base', cwd=repo)
        git('branch', 'qa', cwd=repo)
        Path(repo, 'total.txt').write_text('total = 1.00\n', encoding='utf-8')
        git('commit', '-q', '-am', 'fix: cents', cwd=repo)
        git('checkout', '-q', 'qa', cwd=repo)
        Path(repo, 'total.txt').write_text('total = round(1)\n', encoding='utf-8')
        Path(repo, 'retry.txt').write_text('retries = 1\n', encoding='utf-8')
        git('add', '-A', cwd=repo)
        git('commit', '-q', '-m', 'feat: retries', cwd=repo)

    def state(self):
        """The refs, HEAD, the index and the worktree of the repository."""
        index = Path(self.repo, '.git', 'index').read_bytes()
        return (
            git('for-each-ref', cwd=self.repo),
            git('rev-parse', 'HEAD', cwd=self.repo),
            index,
            git('status', '--porcelain', cwd=self.repo),
        )

    def test_the_package_holds_the_trees_the_diffs_and_the_conflicts(self):
        """The two trees, the two diffs, the conflict list and the index; no ref, index or worktree changed."""
        before = self.state()
        out = os.path.join(self.root, '.work', 'package')
        code, printed, err = run('package', '--repo', self.repo, '--upper', 'main', '--lower', 'qa', '--out', out)
        self.assertEqual(code, 0, err)
        names = ['index.txt', 'upper-tree.txt', 'base-tree.txt', 'fix.diff', 'lower.diff', 'conflicts.txt']
        self.assertEqual(printed.splitlines(), [f'file\t{os.path.join(out, n)}' for n in names])
        self.assertEqual(sorted(os.listdir(out)), sorted(names))
        read = {n: Path(out, n).read_text(encoding='utf-8') for n in names}
        self.assertIn('total.txt', read['upper-tree.txt'])
        self.assertNotIn('retry.txt', read['base-tree.txt'])
        self.assertIn('+total = 1.00', read['fix.diff'])
        self.assertIn('+retries = 1', read['lower.diff'])
        self.assertEqual(read['conflicts.txt'].splitlines()[0], 'total.txt')
        self.assertIn('CONFLICT (content)', read['conflicts.txt'])
        self.assertIn('conflicts: 1', read['index.txt'])
        self.assertEqual(self.state(), before)

    def test_a_clean_way_down_and_the_refusals(self):
        """No conflict: "none"; --base given; an unknown commit, a file as --out: refused or usage."""
        out = os.path.join(self.root, 'clean')
        base = git('rev-parse', 'main~1', cwd=self.repo).strip()
        self.assertEqual(run('package', '--repo', self.repo, '--upper', base, '--lower', 'qa', '--out', out)[0], 0)
        self.assertEqual(Path(out, 'conflicts.txt').read_text(encoding='utf-8'), 'none\n')
        code, _, _ = run('package', '--repo', self.repo, '--upper', 'main', '--lower', 'qa', '--base', base, '--out',
                         out)  # fmt: skip
        self.assertEqual(code, 0)
        code, _, err = run('package', '--repo', self.repo, '--upper', 'gone', '--lower', 'qa', '--out', out)
        self.assertEqual(code, 1)
        self.assertIn('--upper gone is no commit', err)
        code, _, err = run('package', '--repo', self.repo, '--upper', 'main', '--lower', 'qa', '--out',
                           os.path.join(self.repo, 'total.txt'))  # fmt: skip
        self.assertEqual(code, 2)
        self.assertIn('--out is not a folder', err)
        other = os.path.join(self.root, 'other')
        os.makedirs(other)
        git('init', '-q', '-b', 'main', cwd=other)
        Path(other, 'a.txt').write_text('a\n', encoding='utf-8')
        git('add', '-A', cwd=other)
        git('commit', '-q', '-m', 'a', cwd=other)
        git('fetch', '-q', self.repo, 'main:theirs', cwd=other)
        code, _, err = run('package', '--repo', other, '--upper', 'theirs', '--lower', 'main', '--out', out)
        self.assertEqual(code, 1)
        self.assertIn('have no common base', err)


class TestNewCommandsOffline(unittest.TestCase):
    """down-version, down-changelog with its options and version's usage, with the reads of git replaced."""

    def setUp(self):
        """A billing-sdk with main at v1.4.6 (the fix v1.4.7 on it) and qa at v1.4.7-rc.3."""
        tags = {name: name for name in AC5_TAGS}
        branches = {'main': ('v1.4.7', ['v1.4.6', 'v1.4.7']), 'qa': ('v1.4.7-rc.3', ['v1.4.6', 'v1.4.7-rc.3']),
                    'developer': ('D', ['v1.4.6'])}  # fmt: skip
        repo = FakeRepo(tags, None, (), branches)
        for patcher in (mock.patch.object(fv, 'Reader', lambda path: repo),
                        mock.patch.object(fb.fpm, 'read_blob', return_value=AC5_DEVELOPER)):  # fmt: skip
            self.addCleanup(patcher.stop)
            patcher.start()

    def test_down_version(self):
        """qa: the new candidate and its message; developer: its CHANGELOG.md's title (the tip's, or --changelog)."""
        code, out, err = run('down-version', '--repo', 'r', '--remote', 'origin', '--lower', 'qa', '--fix', 'v1.4.7')
        self.assertEqual((code, out), (0, 'tag\tv1.4.8-rc.1\t1.4.8-rc.1\tv1.4.8-rc.1: includes the fix v1.4.7\n'), err)
        code, out, _ = run(
            'down-version', '--repo', 'r', '--remote', 'origin', '--lower', 'developer', '--fix', 'v1.4.7'
        )
        self.assertEqual((code, out.split('\t')[:3]), (0, ['unchanged', '-', 'Unreleased']))
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        built = Path(folder, 'CHANGELOG.md')
        built.write_text(AC5_DEVELOPER.replace('## [Unreleased]', '## [1.4.7] - Unreleased'), encoding='utf-8')
        argv = ['down-version', '--repo', 'r', '--remote', 'origin', '--lower', 'developer', '--fix', 'v1.4.7']
        code, out, _ = run(*argv, '--changelog', str(built))
        self.assertEqual(out.split('\t')[:3], ['title', '-', '1.4.8'])
        self.assertEqual(
            run('down-version', '--repo', 'r', '--remote', 'origin', '--lower', 'release', '--fix', 'v1.4.7')[0], 2
        )
        self.assertEqual(run('down-version', '--repo', 'r', '--remote', 'origin', '--lower', 'qa')[0], 2)
        self.assertEqual(run('down-version', '--repo', 'r', '--lower', 'qa', '--fix', 'v1.4.7')[0], 2)

    def test_down_changelog_options_and_version_usage(self):
        """--fix, --top and --date write the qa of AC-5, saying what they did on stderr; a --target with no version
        is a usage error; a qa fix of the command line is the next patch as a candidate."""
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        ours, theirs = Path(folder, 'qa.md'), Path(folder, 'main.md')
        ours.write_text(AC5_QA, encoding='utf-8')
        theirs.write_text(fb.to_patch(AC5_MAIN, '1.4.7', '2026-12-14')[0], encoding='utf-8')
        code, out, err = run('down-changelog', '--fix', '1.4.7', '--top', '1.4.8-rc.1', '--date', '2026-12-14',
                             str(ours), str(theirs))  # fmt: skip
        self.assertEqual(code, 0, err)
        self.assertEqual(headings(out), ['## [Unreleased]', '## [1.4.8-rc.1]', '## [1.4.7]', '## [1.4.6]'])
        self.assertIn('the top version became [1.4.8-rc.1]', err)
        code, _, err = run('version', '--repo', 'r', '--rev', 'F', '--target', 'developer')
        self.assertEqual(code, 2)
        self.assertIn('with a version (qa, main), not developer', err)
        with mock.patch.object(fb.fpm, 'read_blob', return_value=QA_FIX):
            code, out, err = run('version', '--repo', 'r', '--rev', 'F', '--target', 'qa', '--prefix', 'v')
        self.assertEqual((code, out.split('\t')[:3]), (0, ['v1.4.8-rc.1', '1.4.8-rc.1', 'candidate']), err)
        code, _, err = run('changelog', '--repo', 'r', '--rev', 'F', '--target', 'developer', '--label', '1.0.1',
                           '--date', '2026-12-05')  # fmt: skip
        self.assertEqual(code, 2)


class TestOrder(unittest.TestCase):
    """The graph walk of the order."""

    def test_reachable_follows_repos_outside_the_fix(self):
        """A depends on B through C: B is reachable from A, and nothing from B."""
        graph = {'A': {'C': []}, 'C': {'B': []}, 'B': {}}
        self.assertEqual(fb.reachable(graph, 'A'), {'B', 'C'})
        self.assertEqual(fb.reachable(graph, 'B'), set())


if __name__ == '__main__':
    unittest.main()
