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


def reader(tags, main='M', held=()):
    """A FakeReader with the tags (name -> sha), origin/main at main, and the tags main holds."""
    refs = {f'refs/tags/{t}': s for t, s in tags.items()}
    refs['refs/remotes/origin/main'] = main
    return FakeReader(refs, [(tags[t], main) for t in held])


class TestVersion(unittest.TestCase):
    """The version a fix publishes."""

    def test_a_production_fix_is_the_patch_of_the_version_main_holds(self):
        """main: X.Y.(Z+1) of the newest final main holds, even with a cycle in QA."""
        tags = {'v1.0.0': 'A', 'v1.1.0-rc.1': 'B'}
        fmt = fv.tag_format(list(tags), VERSIONS)
        found = fb.version(reader(tags, held=['v1.0.0']), fmt, MAIN_FIX, 'main')
        self.assertEqual(found[:3], ('v1.0.1', '1.0.1', 'final'))
        self.assertIn('patch of v1.0.0', found[3])

    def test_a_qa_fix_is_the_next_candidate_of_the_cycle(self):
        """qa: rc.N+1 of the cycle in QA, its version kept."""
        tags = {'v1.0.0': 'A', 'v1.1.0-rc.1': 'B'}
        fmt = fv.tag_format(list(tags), VERSIONS)
        self.assertEqual(fb.version(reader(tags), fmt, QA_FIX, 'qa')[:3], ('v1.1.0-rc.2', '1.1.0-rc.2', 'candidate'))

    def test_the_refusals(self):
        """No entry, no main, no final on main, a newer final elsewhere, a version already used: refused."""
        tags = {'v1.0.0': 'A', 'v1.0.1-rc.1': 'C'}
        fmt = fv.tag_format(list(tags), VERSIONS)
        with self.assertRaisesRegex(fb.Refused, 'no entry in the Unreleased'):
            fb.version(reader(tags), fmt, DEVELOPER.replace('### Added\n\n- Invoices by e-mail.\n', ''), 'qa')
        with self.assertRaisesRegex(fb.Refused, 'has no main'):
            fb.version(FakeReader({}), fmt, MAIN_FIX, 'main')
        with self.assertRaisesRegex(fb.Refused, 'holds no final version tag'):
            fb.version(reader(tags), fmt, MAIN_FIX, 'main')
        with self.assertRaisesRegex(fb.Refused, 'already used by v1.0.1-rc.1'):
            fb.version(reader(tags, held=['v1.0.0']), fmt, MAIN_FIX, 'main')
        tags = {'v1.0.0': 'A', 'v2.0.0': 'D'}
        fmt = fv.tag_format(list(tags), VERSIONS)
        with self.assertRaisesRegex(fb.Refused, 'v2.0.0 is newer than v1.0.0'):
            fb.version(reader(tags, held=['v1.0.0']), fmt, MAIN_FIX, 'main')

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

    def test_a_qa_fix_renames_the_cycle_in_place(self):
        """qa: the candidate of the cycle renamed rc.2, holding the fix."""
        text = fb.release_text(QA_FIX, 'qa', '1.1.0-rc.2', '2026-12-05')
        self.assertEqual(headings(text), ['## [Unreleased]', '## [1.1.0-rc.2]', '## [1.0.0]'])
        self.assertIn('null line', text)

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
        qa = fb.release_text(QA_FIX, 'qa', '1.1.0-rc.2', '2026-12-05')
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

    def __init__(self, tags, main, held):
        """tags: {name: sha}; main: the sha of origin/main; held: the tags main holds."""
        base = reader(tags, main, held)
        super().__init__(base.refs, base.ancestors)
        self.names = sorted(tags)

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


class TestOrder(unittest.TestCase):
    """The graph walk of the order."""

    def test_reachable_follows_repos_outside_the_fix(self):
        """A depends on B through C: B is reachable from A, and nothing from B."""
        graph = {'A': {'C': []}, 'C': {'B': []}, 'B': {}}
        self.assertEqual(fb.reachable(graph, 'A'), {'B', 'C'})
        self.assertEqual(fb.reachable(graph, 'B'), set())


if __name__ == '__main__':
    unittest.main()
