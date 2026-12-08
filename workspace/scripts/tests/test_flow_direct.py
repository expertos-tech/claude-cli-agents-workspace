"""Unit tests of scripts/flow-direct.py, in-process so the coverage gate measures them.

product-urgent-fixes BR-4, AC-6: the promotion of a repository of the kind custom (custom/, a POC, a tool) from
developer straight to main. The rules run on texts; the plan on an in-memory reader (FakeReader), so they are measured
where git is not installed; the targets and the changelog of a real repository on throwaway repositories when git is
on the machine. The promotion end to end is the group "custom" of scripts/tests/git-flow/. Names are invented
(cache-test, log-viewer).
"""

import contextlib
import importlib.util
import io
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location('flow_direct', SCRIPTS / 'flow-direct.py')
fdr = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(fdr)
fv = fdr.fv
VERSIONS = {'candidate': 'vX.Y.Z-rc.N', 'final': 'vX.Y.Z', 'not_versions': []}
DATE = '2026-12-08'

LOG = (
    '# Changelog\n\n## [Unreleased]\n\n### Added\n\n- Team notes.\n\n## [1.0.0] - 2026-01-01\n\n### Added\n\n- First.\n'
)
EMPTY = '# Changelog\n\n## [Unreleased]\n\n## [1.0.0] - 2026-01-01\n\n### Added\n\n- First.\n'


def run(*argv):
    """Runs main in-process; returns (exit code, stdout, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = fdr.main(list(argv))
    return code, out.getvalue(), err.getvalue()


class FakeReader:
    """The reads of a repository, from refs, ancestry, counts, commits and a checkout given."""

    def __init__(self, refs=None, ancestors=(), counts=None, commits=None, head='developer', changes=()):
        """commits: {sha: (subject, parents count, [files])}."""
        self.repo = 'custom'
        self.refs, self.ancestors, self.counts, self.commits = refs or {}, set(ancestors), counts or {}, commits or {}
        self.head, self.changed = head, list(changes)

    def commit(self, rev):
        """The sha of a ref, or None."""
        return self.refs.get(rev)

    def is_ancestor(self, older, newer):
        """The same commit or a pair given (a ref read first)."""
        older = self.refs.get(older, older)
        return older == newer or (older, newer) in self.ancestors

    def count(self, tip, exclude=None):
        """The count given, 0 by default."""
        return self.counts.get((tip, exclude), 0)

    def read(self, *args):
        """log of a sha or a range, rev-list --parents -n 1 and diff-tree of a sha."""
        subject, parents, files = self.commits.get(args[-1], ('feat: cache hit', 1, ['a.txt']))
        if args[0] == 'log':
            return subject + '\n'
        if args[0] == 'rev-list':
            return ' '.join([args[-1]] + ['P'] * parents) + '\n'
        return '\n'.join(files) + '\n'

    def head_branch(self):
        """The branch of the checkout."""
        return self.head

    def changes(self):
        """The changes of the checkout."""
        return self.changed


def direct(tags=None, dev='D', main='M', remote='origin', **reader):
    """A DirectPlan with the tags and a FakeReader, never reading a disk; developer and main on the remote."""
    tags = tags or {'v1.0.0': 'M0'}
    found = fdr.DirectPlan.__new__(fdr.DirectPlan)
    found.path, found.repo, found.remote = 'custom', '/w/custom', remote
    refs = {f'refs/tags/{t}': s for t, s in tags.items()}
    refs.update({'refs/heads/developer': dev, 'refs/remotes/origin/developer': dev})
    refs.update(reader.pop('refs', {}))
    found.reader = FakeReader(refs, **reader)
    found.fmt = fv.tag_format(list(tags), VERSIONS)
    found.dev, found.main = dev, main
    return found


class TestRelease(unittest.TestCase):
    """The changelog of a version commit: Unreleased released as the final version."""

    def test_unreleased_becomes_the_final_section(self):
        """Its entries under [X.Y.Z] - date, an empty Unreleased on top, the older sections kept."""
        text, note = fdr.to_release(LOG, '1.1.0', DATE)
        self.assertIn('## [Unreleased]\n\n## [1.1.0] - 2026-12-08\n\n### Added\n\n- Team notes.\n', text)
        self.assertIn('## [1.0.0] - 2026-01-01', text)
        self.assertEqual(note, 'Unreleased released as [1.1.0]')

    def test_already_done_nothing_and_usage(self):
        """The section there and Unreleased empty: the text; entries again: refused; nothing; a bad version or
        date."""
        done, _ = fdr.to_release(LOG, '1.1.0', DATE)
        again, note = fdr.to_release(done, '1.1.0', DATE)
        self.assertEqual(again, done)
        self.assertIn('already done', note)
        with self.assertRaisesRegex(fdr.Refused, 'already a section'):
            fdr.to_release(LOG.replace('1.0.0', '1.1.0'), '1.1.0', DATE)
        with self.assertRaisesRegex(fdr.Refused, 'nothing to release'):
            fdr.to_release(EMPTY, '1.1.0', DATE)
        with self.assertRaises(fdr.Usage):
            fdr.to_release(LOG, '1.1', DATE)
        with self.assertRaises(fdr.Usage):
            fdr.to_release(LOG, '1.1.0', '2026-13-01')


@mock.patch.object(fdr.fpr, 'read_blob', lambda repo, rev, path: LOG)
class TestPlan(unittest.TestCase):
    """The action of a target, from its state."""

    def test_no_developer_or_main(self):
        """No developer: stop, the adoption first (skip when listing); no main: stop."""
        row = direct(dev=None).plan(DATE)
        self.assertEqual(row['action'], 'stop')
        self.assertIn('has not adopted the git flow yet; aiwp update adopts it', row['why'])
        self.assertEqual(direct(dev=None).plan(DATE, listing=True)['action'], 'skip')
        self.assertEqual(direct(main=None).plan(DATE)['why'], 'no main: tell the human')

    def test_pending_work_and_no_fast_forward(self):
        """A change not committed on developer, a commit not pushed, main off developer: stop."""
        row = direct(changes=['?? notes.txt']).plan(DATE)
        self.assertEqual((row['action'], row['why']), ('stop', 'pending work: change not committed: ?? notes.txt'))
        row = direct(refs={'refs/heads/developer': 'L'}, counts={('L', 'D'): 2}).plan(DATE)
        self.assertIn('2 commit(s) of developer not on origin/developer', row['why'])
        self.assertEqual(direct(remote='', changes=['?? x']).plan(DATE)['action'], 'stop')
        self.assertIn('main is not in developer', direct().plan(DATE)['why'])

    def test_promote_with_entries(self):
        """Added: a minor, the final tag in the repository's format, the tip of developer."""
        row = direct(ancestors=[('M', 'D')], counts={('D', 'M'): 3}).plan(DATE)
        self.assertEqual((row['action'], row['tag'], row['label'], row['sha'], row['main']),
                         ('promote', 'v1.1.0', '1.1.0', 'D', 'M'))  # fmt: skip
        self.assertTrue(row['why'].startswith('3 commit(s); minor of last final tag v1.0.0'), row['why'])
        row = direct({'1.0.0': 'M0'}, ancestors=[('M', 'D')]).plan(DATE, major=True)
        self.assertEqual((row['tag'], row['label']), ('2.0.0', '2.0.0'))

    def test_promote_an_empty_unreleased_and_no_changelog(self):
        """No entries: the commit subjects, a patch; no CHANGELOG.md: one is made; nothing at all: stop."""
        with mock.patch.object(fdr.fpr, 'read_blob', lambda repo, rev, path: EMPTY):
            row = direct(ancestors=[('M', 'D')]).plan(DATE)
        self.assertEqual(row['tag'], 'v1.0.1')
        self.assertIn('1 entry(ies) from the commit subjects under ### Changed, a patch: 1.0.1', row['why'])
        with mock.patch.object(fdr.fpr, 'read_blob', lambda repo, rev, path: None):
            row = direct(ancestors=[('M', 'D')]).plan(DATE)
        self.assertEqual(row['tag'], 'v1.0.1')
        self.assertIn('no CHANGELOG.md on developer: the version commit adds one', row['why'])
        with mock.patch.object(fdr.fpr, 'read_blob', lambda repo, rev, path: EMPTY):
            row = direct(ancestors=[('M', 'D')], commits={'M..D': ('chore(requests): start x', 1, [])}).plan(DATE)
        self.assertEqual(row['action'], 'stop')
        self.assertIn('nothing to release', row['why'])

    def test_nothing_to_promote(self):
        """main already holds developer, with no version commit on top: skip."""
        row = direct(dev='M').plan(DATE)
        self.assertEqual((row['action'], row['why']), ('skip', 'nothing to promote: main already holds developer'))

    def test_a_version_commit_on_developer(self):
        """push (main behind), tag (untagged), done (tagged), stop (a tag elsewhere, a candidate)."""
        version = {'D': ('chore(release): v1.1.0', 1, ['CHANGELOG.md'])}
        row = direct(ancestors=[('M', 'D')], commits=version).plan(DATE)
        self.assertEqual((row['action'], row['tag'], row['label'], row['sha']), ('push', 'v1.1.0', '1.1.0', 'D'))
        self.assertEqual(direct(main='D', commits=version).plan(DATE)['action'], 'tag')
        tagged = {'v1.0.0': 'M0', 'v1.1.0': 'D'}
        self.assertEqual(direct(tagged, main='D', commits=version).plan(DATE)['action'], 'done')
        row = direct({'v1.0.0': 'M0', 'v1.1.0': 'X'}, main='D', commits=version).plan(DATE)
        self.assertIn('v1.1.0 exists on another commit', row['why'])
        candidate = {'D': ('chore(release): v1.1.0-rc.1', 1, ['CHANGELOG.md'])}
        row = direct(main='D', commits=candidate).plan(DATE)
        self.assertIn('a repository of custom/ has no candidate', row['why'])


class TestOutput(unittest.TestCase):
    """The readable plan and the lines for scripts."""

    def test_readable_and_tsv(self):
        """One line per action, the stops named; TSV in its column order."""
        rows = [
            fdr.row('custom', 'promote', 'w', tag='v1.1.0', label='1.1.0', sha='d' * 40, main='m' * 40),
            fdr.row('custom/pocs/cache-test', 'done', 'w', tag='v1.0.1'),
            fdr.row('custom/tools/log-viewer', 'skip', 'no developer'),
            fdr.row('custom/tools/other', 'stop', 'pending work'),
        ]
        lines = fdr.readable({'rows': rows, 'stop': []})
        self.assertEqual(lines[1], f'custom: promote v1.1.0 from developer at {"d" * 12}: w')
        self.assertEqual(lines[2], f'  difference to main: {"m" * 12}..{"d" * 12}')
        self.assertEqual(lines[3], 'custom/pocs/cache-test: done v1.0.1: w')
        self.assertEqual(lines[4], 'custom/tools/log-viewer: left out (no developer)')
        self.assertEqual(lines[5], 'custom/tools/other: STOP: pending work')
        self.assertIn('no repository of custom/', fdr.readable({'rows': [], 'stop': []})[1])
        self.assertEqual(fdr.tsv({'rows': rows[:1]})[0], '\t'.join(['custom', 'promote', 'v1.1.0', '1.1.0', 'd' * 40,
                                                                      'm' * 40, 'w']))  # fmt: skip

    def test_usage(self):
        """--help, no arguments, plan with no target, a bad date, an unknown command."""
        self.assertEqual(run('--help')[0], fdr.EXIT_OK)
        self.assertEqual(run()[0], fdr.EXIT_USAGE)
        self.assertIn('plan needs the targets, or --all', run('plan')[2])
        self.assertEqual(run('plan', '--date', '2026-1-1', 'custom')[0], fdr.EXIT_USAGE)
        self.assertEqual(run('nope')[0], fdr.EXIT_USAGE)


def git(cwd, *args):
    """Runs git in a folder; returns its stdout."""
    return subprocess.run(['git', '-C', str(cwd), *args], capture_output=True, text=True, check=True).stdout.strip()


@unittest.skipUnless(shutil.which('git'), 'needs git')
class TestRealGit(unittest.TestCase):
    """The targets, the plan and the changelog on throwaway repositories."""

    def setUp(self):
        """A workspace with custom/ (main, then developer one commit ahead with no changelog entry), the POC
        cache-test of its own, a folder of custom/tools/ that is no repository, and projects/billing-api."""
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        env = {
            'GIT_CONFIG_GLOBAL': os.devnull,
            'GIT_CONFIG_NOSYSTEM': '1',
            'GIT_AUTHOR_NAME': 't',
            'GIT_AUTHOR_EMAIL': 't@example.com',
            'GIT_COMMITTER_NAME': 't',
            'GIT_COMMITTER_EMAIL': 't@example.com',
        }
        patcher = mock.patch.dict(os.environ, env)
        patcher.start()
        self.addCleanup(patcher.stop)
        for rel in ('custom', 'custom/pocs/cache-test', 'projects/billing-api'):
            path = self.root / rel
            path.mkdir(parents=True)
            git(path, 'init', '-q', '-b', 'main')
            (path / 'CHANGELOG.md').write_text(EMPTY)
            (path / '.gitignore').write_text('/pocs/\n/tools/\n' if rel == 'custom' else '')
            git(path, 'add', '-A')
            git(path, 'commit', '-q', '-m', 'feat: first')
            git(path, 'tag', '-a', '-m', 'v1.0.0', 'v1.0.0')
        (self.root / 'custom/tools/log-viewer').mkdir(parents=True)
        custom = self.root / 'custom'
        self.main = git(custom, 'rev-parse', 'HEAD')
        git(custom, 'switch', '-q', '-c', 'developer')
        (custom / 'notes.txt').write_text('notes\n')
        git(custom, 'add', 'notes.txt')
        git(custom, 'commit', '-q', '-m', 'feat: team notes')
        self.dev = git(custom, 'rev-parse', 'HEAD')

    def test_targets(self):
        """Every repository of the kind; the names given, each once; a project, a missing one, a folder."""
        code, out, _ = run('targets', '--root', str(self.root))
        self.assertEqual((code, out.split()), (0, ['custom', 'custom/pocs/cache-test']))
        code, out, _ = run('targets', '--root', str(self.root), 'custom/', './custom', 'custom/pocs/cache-test')
        self.assertEqual(out.split(), ['custom', 'custom/pocs/cache-test'])
        code, _, err = run('targets', '--root', str(self.root), 'billing-api')
        self.assertEqual(code, fdr.EXIT_USAGE)
        self.assertIn('is not a repository of custom/', err)
        code, _, err = run('targets', '--root', str(self.root), 'custom/tools/nope')
        self.assertEqual((code, err.strip()), (1, 'refused: not found: custom/tools/nope'))
        code, _, err = run('targets', '--root', str(self.root), 'custom/tools/log-viewer')
        self.assertIn('not a repository of its own yet: bash scripts/custom-repos.sh apply', err)

    def test_plan_and_changelog(self):
        """With no remote: the local branches; a promote row; --major of another target; the changelog."""
        code, out, _ = run('plan', '--root', str(self.root), '--date', DATE, '--tsv', 'custom')
        self.assertEqual(code, 0, out)
        path, action, tag, label, sha, main, _ = out.strip().split('\t')
        self.assertEqual((path, action, tag, label, sha, main), ('custom', 'promote', 'v1.0.1', '1.0.1', self.dev,
                                                                  self.main))  # fmt: skip
        code, out, _ = run('plan', '--root', str(self.root), '--all')
        self.assertEqual(code, 0)
        self.assertIn('custom/pocs/cache-test: left out (no developer', out)
        code, _, err = run('plan', '--root', str(self.root), '--major', 'custom/pocs/cache-test', 'custom')
        self.assertIn('--major names a target of this promotion', err)
        code, out, _ = run('changelog', '--repo', str(self.root / 'custom'), '--rev', self.dev, '--version', '1.0.1',
                           '--date', DATE)  # fmt: skip
        self.assertEqual(code, 0)
        self.assertIn('## [Unreleased]\n\n## [1.0.1] - 2026-12-08\n\n### Changed\n\n- feat: team notes\n', out)


# ----- the targets, the plan and the changelog with no git: fake readers in place of the module's git -----


class RepoReader(FakeReader):
    """A FakeReader that also answers the reads DirectPlan and cmd_changelog make at their start: the remote, the
    tags."""

    def __init__(self, remote=True, tag_names=('v1.0.0',), **reader):
        """remote: whether git remote get-url origin passes; tag_names: what tags() returns."""
        super().__init__(**reader)
        self.has_origin, self.tag_names = remote, list(tag_names)

    def run(self, *args):
        """git remote get-url <remote>: 0 with a remote, 2 without."""
        return (0, 'https://example.com/acme/custom.git\n') if self.has_origin else (2, '')

    def tags(self):
        """The tag names given."""
        return self.tag_names


class FakeGit:
    """gf.Git in is_repo_root: rev-parse --show-toplevel prints the folder itself, or fails for a folder broken."""

    def __init__(self, repo):
        """Keeps the folder."""
        self.repo = repo

    def run(self, *args):
        """The folder as its own top level; exit 128 for a folder named broken."""
        if os.path.basename(self.repo) == 'broken':
            return 128, ''
        return 0, self.repo + '\n'


class NoGitBase(unittest.TestCase):
    """product-urgent-fixes BR-3: a workspace on disk whose repositories are folders with a .git, read by fakes."""

    def setUp(self):
        """custom/ and the POC cache-test with a .git; tools: log-viewer (no .git), broken (rev-parse fails), a link;
        projects/billing-api with a .git."""
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        for rel in ('custom', 'custom/pocs/cache-test', 'custom/tools/broken', 'projects/billing-api'):
            (self.root / rel / '.git').mkdir(parents=True)
        (self.root / 'custom/tools/log-viewer').mkdir(parents=True)
        os.symlink(self.root / 'custom/pocs/cache-test', self.root / 'custom/tools/link')
        patcher = mock.patch.object(fdr.gf, 'Git', FakeGit)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.readers = {}

    def use_readers(self, blob=LOG, **readers):
        """Each repository path gets its RepoReader (default: developer D one commit ahead of main M, on origin); the
        CHANGELOG.md of every commit is blob."""
        self.readers = readers

        def make(repo):
            """The reader of a repository folder."""
            rel = os.path.relpath(repo, self.root)
            return self.readers.get(rel) or promotable()

        for name, value in (('ProjectReader', make), ('read_blob', lambda repo, rev, path: blob)):
            patcher = mock.patch.object(fdr.fp if name == 'ProjectReader' else fdr.fpr, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)


def promotable(**extra):
    """A RepoReader of a repository whose developer (D) is one commit ahead of main (M), both on origin."""
    refs = {
        'refs/remotes/origin/developer': 'D',
        'refs/heads/developer': 'D',
        'refs/remotes/origin/main': 'M',
        'refs/tags/v1.0.0': 'M',
    }
    refs.update(extra.pop('refs', {}))
    return RepoReader(refs=refs, ancestors=[('M', 'D')], counts={('D', 'M'): 1}, **extra)


class TestTargetsNoGit(NoGitBase):
    """product-urgent-fixes BR-3: the targets, every repository of the kind or the names given."""

    def test_every_repository_of_the_kind(self):
        """custom/ and the POC; a folder with no .git, a rev-parse that fails and a link are left out."""
        self.assertEqual(fdr.targets(str(self.root), []), ['custom', 'custom/pocs/cache-test'])
        code, out, _ = run('targets', '--root', str(self.root))
        self.assertEqual((code, out.split()), (0, ['custom', 'custom/pocs/cache-test']))

    def test_no_repository_at_all(self):
        """An empty workspace: nothing printed, exit 0; the readable plan of --all says so."""
        empty = self.root / 'projects'
        self.assertEqual(run('targets', '--root', str(empty)), (0, '', ''))
        self.use_readers()
        code, out, _ = run('plan', '--root', str(empty), '--all')
        self.assertEqual(code, 0)
        self.assertIn('no repository of custom/', out)

    def test_names_given(self):
        """Each once, a trailing / and ./ left out; a project: usage; missing or not its own repository: refused."""
        names = ['custom/', './custom', 'custom/pocs/cache-test']
        self.assertEqual(fdr.targets(str(self.root), names), ['custom', 'custom/pocs/cache-test'])
        code, _, err = run('targets', '--root', str(self.root), 'projects/billing-api')
        self.assertEqual(code, fdr.EXIT_USAGE)
        self.assertIn('is not a repository of custom/', err)
        code, _, err = run('targets', '--root', str(self.root), 'custom/tools/nope')
        self.assertEqual((code, err.strip()), (fdr.EXIT_REFUSED, 'refused: not found: custom/tools/nope'))
        for name in ('custom/tools/log-viewer', 'custom/tools/broken'):
            with self.subTest(name=name):
                code, _, err = run('targets', '--root', str(self.root), name)
                self.assertEqual(code, fdr.EXIT_REFUSED)
                self.assertIn('not a repository of its own yet: bash scripts/custom-repos.sh apply', err)


class TestPlanNoGit(NoGitBase):
    """product-urgent-fixes BR-3: the plan read from fake repositories, its output and its exit codes."""

    def test_promote_readable_and_tsv(self):
        """A target to promote: the readable line and its difference; TSV in column order; exit 0."""
        self.use_readers()
        code, out, _ = run('plan', '--root', str(self.root), '--date', DATE, 'custom')
        self.assertEqual(code, 0, out)
        self.assertIn('custom: promote v1.1.0 from developer at D: 1 commit(s); minor', out)
        self.assertIn('  difference to main: M..D', out)
        code, out, err = run('plan', '--root', str(self.root), '--date', DATE, '--tsv', 'custom')
        self.assertEqual((code, err), (0, ''))
        self.assertEqual(out.split('\t')[:6], ['custom', 'promote', 'v1.1.0', '1.1.0', 'D', 'M'])

    def test_stop_with_tsv_names_it_on_stderr(self):
        """A target that stops: exit 1, each stop named on stderr with --tsv, the readable STOP line without."""
        self.use_readers(**{'custom/pocs/cache-test': promotable(refs={'refs/remotes/origin/main': None})})
        argv = ('plan', '--root', str(self.root), '--date', DATE)
        code, out, err = run(*argv, '--tsv', 'custom', 'custom/pocs/cache-test')
        self.assertEqual(code, fdr.EXIT_REFUSED)
        self.assertEqual(err.strip(), 'stop: custom/pocs/cache-test: no main: tell the human')
        self.assertEqual(len(out.splitlines()), 2)
        code, out, _ = run(*argv, 'custom/pocs/cache-test')
        self.assertEqual(code, fdr.EXIT_REFUSED)
        self.assertIn('custom/pocs/cache-test: STOP: no main: tell the human', out)

    def test_listing_and_local_branches(self):
        """--all: no developer is left out (skip); with no remote the local branches are read."""
        local = RepoReader(remote=False, refs={'refs/heads/developer': 'D', 'refs/heads/main': 'M'},
                           ancestors=[('M', 'D')], counts={('D', 'M'): 2}, head='feature')  # fmt: skip
        self.use_readers(**{'custom': local, 'custom/pocs/cache-test': RepoReader(refs={'refs/heads/main': 'M'})})
        code, out, err = run('plan', '--root', str(self.root), '--date', DATE, '--all')
        self.assertEqual((code, err), (0, ''))
        self.assertIn('custom: promote v1.1.0 from developer at D: 2 commit(s)', out)
        self.assertIn('custom/pocs/cache-test: left out (no developer', out)
        result = fdr.plan(str(self.root), ['custom/pocs/cache-test'], date=DATE)
        self.assertEqual(result['rows'][0]['action'], 'stop')
        self.assertEqual(len(result['stop']), 1)

    def test_major_and_default_date(self):
        """--major of a target: a major; of another target: usage; no --date: today."""
        self.use_readers()
        row = fdr.plan(str(self.root), ['custom'], majors=['custom/'])['rows'][0]
        self.assertEqual((row['action'], row['label']), ('promote', '2.0.0'))
        code, _, err = run('plan', '--root', str(self.root), '--major', 'custom/pocs/cache-test', 'custom')
        self.assertEqual(code, fdr.EXIT_USAGE)
        self.assertIn('--major names a target of this promotion, not custom/pocs/cache-test', err)

    def test_has_remote(self):
        """A remote named and present; absent; none named."""
        self.assertTrue(fdr.has_remote(RepoReader(), 'origin'))
        self.assertFalse(fdr.has_remote(RepoReader(remote=False), 'origin'))
        self.assertFalse(fdr.has_remote(RepoReader(), ''))


class TestChangelogNoGit(NoGitBase):
    """product-urgent-fixes BR-3: the CHANGELOG.md of a version commit, from fake reads."""

    def test_entries_kept(self):
        """Unreleased with entries: released as the version given."""
        self.use_readers(**{'custom': promotable()})
        code, out, err = run('changelog', '--repo', str(self.root / 'custom'), '--rev', 'D', '--version', '1.1.0',
                             '--date', DATE)  # fmt: skip
        self.assertEqual((code, err), (0, ''))
        self.assertIn('## [Unreleased]\n\n## [1.1.0] - 2026-12-08\n\n### Added\n\n- Team notes.\n', out)

    def test_no_changelog_and_no_main(self):
        """No CHANGELOG.md on the commit and no main: a new one, filled from every subject of the commit."""
        self.use_readers(blob=None, **{'custom': RepoReader(remote=False, commits={'D': ('feat: cache hit', 1, [])})})
        code, out, _ = run('changelog', '--repo', str(self.root / 'custom'), '--rev', 'D', '--version', '0.0.1',
                           '--date', DATE)  # fmt: skip
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith('# Changelog\n\n## [Unreleased]\n\n## [0.0.1] - 2026-12-08\n'), out)
        self.assertIn('### Changed\n\n- feat: cache hit\n', out)

    def test_nothing_to_release_is_refused(self):
        """An empty Unreleased and only transition commits: refused, exit 1."""
        reader = promotable(commits={'M..D': ('chore(requests): start x', 1, [])})
        self.use_readers(blob=EMPTY, **{'custom': reader})
        code, _, err = run('changelog', '--repo', str(self.root / 'custom'), '--rev', 'D', '--version', '1.0.1',
                           '--date', DATE)  # fmt: skip
        self.assertEqual(code, fdr.EXIT_REFUSED)
        self.assertIn('refused: nothing to release', err)


if __name__ == '__main__':
    unittest.main()
