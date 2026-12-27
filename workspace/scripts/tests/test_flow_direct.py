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


# ----- a type repository (pocs-tools-type-repos BR-5): one repository for the module, each case on its branches -----

TYPE = {}
FINAL = '# Changelog\n\n## [Unreleased]\n\n## [1.0.0] - 2026-01-01\n\n### Added\n\n- First.\n'
STARTED = '# Changelog\n\n## [Unreleased]\n\n### Added\n\n- Started.\n'


def type_git(*args):
    """Runs git in the type repository of the module; returns its stdout."""
    return git(TYPE['repo'], *args)


def type_commit(message, files):
    """Writes the files ({path: content}) in the type repository, commits them all; returns the sha."""
    for name, content in files.items():
        path = TYPE['repo'] / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
    type_git('add', '-A')
    type_git('commit', '-q', '-m', message)
    return type_git('rev-parse', 'HEAD')


def setUpModule():
    """A workspace whose custom/pocs is a type repository with no remote, and custom/tools a folder that is no
    repository. main (M0) holds the items a and b (each at a/v1.0.0, b/v1.0.0), c (no tag, an entry under Unreleased),
    d (no tag, no entry) and r (its own format, r/release-1.0.0); developer adds a commit to a (an Added entry), the new
    item e (no changelog), a commit to r (no entry) and one to the root README.md. The checkout stays on the branch
    side, so developer and main move freely."""
    if not shutil.which('git'):
        return
    folder = tempfile.TemporaryDirectory()
    TYPE['folder'] = folder
    env = {
        'GIT_CONFIG_GLOBAL': os.devnull,
        'GIT_CONFIG_NOSYSTEM': '1',
        'GIT_AUTHOR_NAME': 't',
        'GIT_AUTHOR_EMAIL': 't@example.com',
        'GIT_COMMITTER_NAME': 't',
        'GIT_COMMITTER_EMAIL': 't@example.com',
    }
    TYPE['env'] = mock.patch.dict(os.environ, env)
    TYPE['env'].start()
    TYPE['root'] = Path(folder.name)
    TYPE['repo'] = TYPE['root'] / 'custom/pocs'
    TYPE['repo'].mkdir(parents=True)
    (TYPE['root'] / 'custom/tools/log-viewer').mkdir(parents=True)
    type_git('init', '-q', '-b', 'main')
    first = {'README.md': '# POCs\n', 'c/CHANGELOG.md': STARTED, 'd/CHANGELOG.md': '# Changelog\n\n## [Unreleased]\n'}
    first.update({f'{item}/CHANGELOG.md': FINAL for item in ('a', 'b', 'r')})
    TYPE['M0'] = type_commit('feat: first', first)
    for tag in ('a/v1.0.0', 'b/v1.0.0', 'r/release-1.0.0'):
        type_git('tag', '-a', '-m', tag, tag)
    type_git('switch', '-q', '-c', 'developer')
    added = FINAL.replace('[Unreleased]\n', '[Unreleased]\n\n### Added\n\n- X.\n', 1)
    type_commit('feat: a x', {'a/x.txt': 'x\n', 'a/CHANGELOG.md': added})
    type_commit('feat: e new', {'e/y.txt': 'y\n'})
    type_commit('feat: r y', {'r/y.txt': 'y\n'})
    TYPE['D4'] = type_commit('docs: the index', {'README.md': '# POCs, edited\n'})
    type_git('switch', '-q', '-c', 'side')


def tearDownModule():
    """Removes the workspace of the module."""
    if TYPE:
        TYPE['env'].stop()
        TYPE['folder'].cleanup()


@unittest.skipUnless(shutil.which('git'), 'needs git')
class TestTypeRepository(unittest.TestCase):
    """pocs-tools-type-repos BR-5: the targets, the plan and the changelog of a type repository; each case puts
    developer, main and its tags back as they were."""

    def setUp(self):
        """developer at D4 and main at M0, and the tags of the module, put back after the case."""
        self.addCleanup(self.restore, type_git('tag').split())
        self.at(TYPE['D4'], TYPE['M0'])

    def restore(self, tags):
        """developer and main back on D4 and M0; the tags the case made deleted."""
        for tag in set(type_git('tag').split()) - set(tags):
            type_git('tag', '-d', tag)
        self.at(TYPE['D4'], TYPE['M0'])

    def at(self, dev, main):
        """developer and main on the commits given."""
        type_git('branch', '-f', 'developer', dev)
        type_git('branch', '-f', 'main', main)

    def plan(self, *names, **options):
        """The plan of the targets (default custom/pocs) as a dict."""
        return fdr.plan(str(TYPE['root']), list(names) or ['custom/pocs'], date=DATE, **options)

    def test_targets_an_item_names_its_type(self):
        """With no name: the type repository; an item: its type, once, with the note; a type that is no repository:
        refused naming init-repo.sh, an item of it that is no repository of its own either: refused naming apply; an
        item that is not there: not found."""
        self.assertEqual(fdr.targets(str(TYPE['root']), []), ['custom/pocs'])
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            found = fdr.targets(str(TYPE['root']), ['custom/pocs/a', 'custom/pocs/b/', 'custom/pocs'])
        self.assertEqual(found, ['custom/pocs'])
        self.assertIn('custom/pocs/a: an item of custom/pocs; the promotion is of that repository: every item changed '
                      'since its last tag', err.getvalue())  # fmt: skip
        self.assertIn('custom/pocs/b: an item of custom/pocs', err.getvalue())
        with self.assertRaisesRegex(fdr.Refused, 'init-repo.sh --type tool --name <name> makes it'):
            fdr.targets(str(TYPE['root']), ['custom/tools'])
        with self.assertRaisesRegex(fdr.Refused, 'not a repository of its own yet: bash scripts/custom-repos.sh apply'):
            fdr.targets(str(TYPE['root']), ['custom/tools/log-viewer'])
        with self.assertRaisesRegex(fdr.Refused, 'not found: custom/pocs/nope'):
            fdr.targets(str(TYPE['root']), ['custom/pocs/nope'])

    def test_plan_releases_each_changed_item_with_its_tag(self):
        """a (a commit since its tag, Added: a minor), c (no tag, no commit after main, but an Unreleased entry), e (no
        tag, a commit after main, no changelog: a patch) and r (its own format, no entry: a patch) are released; b (no
        change since its tag) and d (no tag, no commit, no entry) are left out, named with why."""
        row = self.plan('custom/pocs/a')['rows'][0]
        self.assertEqual((row['action'], row['sha'], row['main']), ('promote', TYPE['D4'], TYPE['M0']))
        self.assertEqual(row['tag'], 'a/v1.1.0,c/v0.1.0,e/v0.0.1,r/release-1.0.1')
        self.assertEqual(row['label'], 'a=1.1.0,c=0.1.0,e=0.0.1,r=1.0.1')
        self.assertEqual(row['why'], '4 commit(s); 4 item(s): a, c, e, r; left out: b, d')
        lines = fdr.readable({'rows': [row], 'stop': []})
        self.assertEqual(lines[1], f'custom/pocs: promote 4 item(s) from developer at {TYPE["D4"][:12]}: 4 commit(s)')
        self.assertTrue(lines[2].startswith('  a: a/v1.1.0 (1 commit(s) since a/v1.0.0; minor'), lines[2])
        self.assertTrue(lines[3].startswith('  c: c/v0.1.0 (no tag yet and no commit after main, but entries under '
                                            'Unreleased; minor'), lines[3])  # fmt: skip
        self.assertIn('  e: e/v0.0.1 (1 commit(s) after main, no tag yet; Unreleased had no entries', lines[4])
        self.assertIn('no e/CHANGELOG.md: the version commit adds one', lines[4])
        self.assertTrue(lines[5].startswith('  r: r/release-1.0.1 (1 commit(s) since r/release-1.0.0'), lines[5])
        self.assertEqual(lines[6], '  left out: b (no change since b/v1.0.0)')
        self.assertEqual(lines[7], '  left out: d (no tag yet, no commit after main and no entry under Unreleased)')
        self.assertEqual(lines[8], f'  difference to main: {TYPE["M0"][:12]}..{TYPE["D4"][:12]}')

    def test_major_of_an_item_and_its_refusals(self):
        """--major custom/pocs/a: a major for a alone; of b, unchanged: said on stderr, not used; the bare type names
        the items; an item it lacks, a usage."""
        row = self.plan(majors=['custom/pocs/a/'])['rows'][0]
        self.assertEqual(row['label'], 'a=2.0.0,c=0.1.0,e=0.0.1,r=1.0.1')
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            row = self.plan(majors=['custom/pocs/b'])['rows'][0]
        self.assertEqual(row['label'], 'a=1.1.0,c=0.1.0,e=0.0.1,r=1.0.1')
        said = '--major custom/pocs/b: no change since b/v1.0.0, no version: --major not used\n'
        self.assertEqual(err.getvalue(), said)
        with self.assertRaisesRegex(fdr.Usage, r'name the item, --major custom/pocs/<item> \(a, b, c, d, e, r\)'):
            self.plan(majors=['custom/pocs'])
        with self.assertRaisesRegex(fdr.Usage, 'zz is not an item of custom/pocs on developer'):
            self.plan(majors=['custom/pocs/zz'])
        code, _, err = run('plan', '--root', str(TYPE['root']), '--major', 'custom/tools/x', 'custom/pocs')
        self.assertEqual(code, fdr.EXIT_USAGE)
        self.assertIn('--major names a target of this promotion, not custom/tools/x', err)

    def test_only_the_root_changed_and_an_item_that_cannot_release(self):
        """Every item unchanged since its tag (c tagged for the case) and only README.md new: skip, each item left out;
        an item whose only commit is a transition of the index and whose Unreleased is empty stops the promotion,
        named."""
        type_git('tag', '-a', '-m', 'c', 'c/v0.1.0', TYPE['M0'])
        type_git('switch', '-q', '-c', 'case-root', TYPE['M0'])
        self.addCleanup(type_git, 'branch', '-q', '-D', 'case-root')
        self.addCleanup(type_git, 'switch', '-q', 'side')
        root_only = type_commit('docs: index only', {'README.md': '# POCs, again\n'})
        self.at(root_only, TYPE['M0'])
        row = self.plan()['rows'][0]
        self.assertEqual(row['action'], 'skip')
        self.assertEqual(row['why'], 'nothing to release: no item changed since its last tag')
        lines = fdr.readable({'rows': [row], 'stop': []})
        self.assertEqual(lines[1], 'custom/pocs: left out (nothing to release: no item changed since its last tag)')
        self.assertIn('  left out: c (no change since c/v0.1.0)', lines)
        transition = type_commit('chore(requests): start x', {'d/note.txt': 'n\n'})
        self.at(transition, TYPE['M0'])
        result = self.plan()
        self.assertEqual(result['rows'][0]['action'], 'stop')
        self.assertTrue(result['stop'][0].startswith('custom/pocs: d: nothing to release'), result['stop'])

    def test_a_version_commit_resumes_push_tag_done_or_stops(self):
        """developer at the version commit of a/v1.1.0: push (main behind), tag (untagged), done (tagged), stop (the
        tag on another commit); type_release_tags of a commit that changes another file, or of no release: None."""
        type_git('switch', '-q', '-c', 'case-version', TYPE['D4'])
        self.addCleanup(type_git, 'branch', '-q', '-D', 'case-version')
        self.addCleanup(type_git, 'switch', '-q', 'side')
        labels = (('a', '1.1.0'), ('c', '0.1.0'))
        released = {f'{item}/CHANGELOG.md': FINAL.replace('1.0.0', label) for item, label in labels}
        version = type_commit('chore(release): a/v1.1.0 c/v0.1.0', released)
        reader = fdr.fp.ProjectReader(str(TYPE['repo']))
        self.assertEqual(fdr.type_release_tags(reader, version), ['a/v1.1.0', 'c/v0.1.0'])
        self.assertIsNone(fdr.type_release_tags(reader, TYPE['D4']))
        self.at(version, TYPE['D4'])
        row = self.plan()['rows'][0]
        self.assertEqual((row['action'], row['tag'], row['label'], row['sha']),
                         ('push', 'a/v1.1.0,c/v0.1.0', 'a=1.1.0,c=0.1.0', version))  # fmt: skip
        self.at(version, version)
        type_git('tag', '-a', '-m', 'a 1.1.0', 'a/v1.1.0', version)
        row = self.plan()['rows'][0]
        self.assertEqual((row['action'], row['why']),
                         ('tag', 'developer and main are at the version commit of a/v1.1.0 c/v0.1.0, c/v0.1.0 '
                                 'untagged'))  # fmt: skip
        type_git('tag', '-a', '-m', 'c 0.1.0', 'c/v0.1.0', version)
        self.assertEqual(self.plan()['rows'][0]['action'], 'done')
        lines = fdr.readable(self.plan())
        self.assertEqual(lines[1], 'custom/pocs: done a/v1.1.0 c/v0.1.0: main is at the version commit of a/v1.1.0 '
                                   'c/v0.1.0, tagged')  # fmt: skip
        type_git('tag', '-d', 'c/v0.1.0')
        type_git('tag', '-a', '-m', 'c 0.1.0', 'c/v0.1.0', TYPE['D4'])
        self.assertIn('c/v0.1.0 exists on another commit', self.plan()['rows'][0]['why'])
        other = type_commit('chore(release): a/v1.2.0', {'a/CHANGELOG.md': FINAL.replace('1.0.0', '1.2.0'),
                                                          'README.md': '# POCs, released\n'})  # fmt: skip
        self.assertIsNone(fdr.type_release_tags(reader, other))

    def test_changelog_of_an_item(self):
        """changelog --item r: r/CHANGELOG.md released, its entries the subjects of the commits since r/release-1.0.0
        that touch r/ alone; --item of no folder: usage."""
        code, out, err = run('changelog', '--repo', str(TYPE['repo']), '--rev', TYPE['D4'], '--item', 'r', '--version',
                             '1.0.1', '--date', DATE)  # fmt: skip
        self.assertEqual((code, err), (0, ''))
        self.assertIn('## [Unreleased]\n\n## [1.0.1] - 2026-12-08\n\n### Changed\n\n- feat: r y\n\n## [1.0.0]', out)
        self.assertNotIn('feat: a x', out)
        code, _, err = run('changelog', '--repo', str(TYPE['repo']), '--rev', TYPE['D4'], '--item', '../x', '--version',
                           '1.0.1', '--date', DATE)  # fmt: skip
        self.assertEqual(code, fdr.EXIT_USAGE)


# ----- the same type repository with git's answers faked, for a machine with no git (the coverage image) -----


class MemoryRepo:
    """git's raw answers for one type repository held in memory: its commits (oldest first, each with its parents,
    subject and the files it writes) and its refs. Only the reads of the promotion are answered; any other command, or
    any other folder, fails as git does. The script does every reading and deciding itself."""

    def __init__(self, path):
        """The repository at path, with no commit, no ref and no remote."""
        self.path, self.order, self.commits, self.refs = path, [], {}, {}

    def add(self, sha, parents, subject, files):
        """A commit: its tree is the one of its first parent with the files ({path: text}) written; returns the sha."""
        tree = dict(self.commits[parents[0]]['tree']) if parents else {}
        tree.update(files)
        self.commits[sha] = {'parents': list(parents), 'subject': subject, 'files': sorted(files), 'tree': tree}
        self.order.append(sha)
        return sha

    def resolve(self, rev):
        """The sha a revision names (a ref, a branch, a tag or a sha, ^{commit} or ^{tree} left out), or None."""
        rev = rev.split('^{')[0]
        for name in (rev, f'refs/heads/{rev}', f'refs/tags/{rev}'):
            if name in self.refs:
                return self.refs[name]
        return rev if rev in self.commits else None

    def reachable(self, rev):
        """The shas a revision holds, itself included."""
        seen, todo = set(), [self.resolve(rev)] if self.resolve(rev) else []
        while todo:
            sha = todo.pop()
            if sha not in seen:
                seen.add(sha)
                todo += self.commits[sha]['parents']
        return seen

    def span(self, spec, paths=()):
        """The commits of <base>..<tip> or <tip>, oldest first, touching the paths when given."""
        base, _, tip = spec.rpartition('..')
        shas = self.reachable(tip) - (self.reachable(base) if base else set())
        kept = [sha for sha in self.order if sha in shas]
        if not paths:
            return kept
        return [sha for sha in kept if any(f.startswith(p) for f in self.commits[sha]['files'] for p in paths)]

    def reply(self, args):
        """The stdout of a git command, or None when git fails."""
        command, rest = args[0], args[1:]
        cut = rest.index('--') if '--' in rest else len(rest)
        words, paths = [a for a in rest[:cut] if not a.startswith('-')], rest[cut + 1 :]
        if command == 'rev-parse':
            if '--git-dir' in rest or '--show-toplevel' in rest:
                return '.git\n' if '--git-dir' in rest else self.path + '\n'
            sha = self.resolve(words[-1])
            return sha + '\n' if sha else None
        if command == 'tag':
            return ''.join(f'{name[10:]}\n' for name in sorted(self.refs) if name.startswith('refs/tags/'))
        if command == 'merge-base':
            return '' if self.resolve(words[0]) in self.reachable(words[1]) else None
        if command == 'rev-list' and '--count' in rest:
            exclude = words[1][1:] if len(words) > 1 else ''
            return f'{len(self.span(f"{exclude}..{words[0]}" if exclude else words[0], paths))}\n'
        if command == 'rev-list':
            return ' '.join([words[-1]] + self.commits[words[-1]]['parents']) + '\n'
        if command == 'log':
            shas = self.span(words[-1], paths)[-1:] if '-1' in rest else self.span(words[-1], paths)
            if '--no-merges' in rest:
                shas = [sha for sha in shas if len(self.commits[sha]['parents']) < 2]
            return ''.join(f'{self.commits[sha]["subject"]}\n' for sha in shas)
        if command == 'diff-tree':
            return ''.join(f'{name}\n' for name in self.commits[words[-1]]['files'])
        if command == 'cat-file':
            rev, _, name = words[-1].partition(':')
            return self.commits[self.resolve(rev)]['tree'].get(name)
        if command == 'ls-tree':
            tree = self.commits[self.resolve(words[-1])]['tree']
            tops = {path.partition('/')[0]: path.partition('/')[1] for path in tree}
            return ''.join(f'040000 tree 0\t{n}\0' if s else f'100644 blob 0\t{n}\0' for n, s in sorted(tops.items()))
        return {'symbolic-ref': 'side\n', 'status': ''}.get(command)

    def answer(self, argv, **options):
        """subprocess.run of git -C <folder> <command>: the reply, as text or bytes as the caller asked."""
        args = [a for a in argv[3:] if a != '--no-optional-locks']
        out = self.reply(args) if argv[2] == self.path else None
        code, out = (1, '') if out is None else (0, out)
        text = options.get('text')
        return subprocess.CompletedProcess(argv, code, out if text else out.encode(), '' if text else b'')


class FakedTypeBase(unittest.TestCase):
    """pocs-tools-type-repos BR-5 with no git: a workspace on disk whose custom/pocs has a .git and a folder per item,
    and custom/tools a folder that is no repository; custom/pocs is a MemoryRepo the shape of the real one above."""

    def setUp(self):
        """main (M0) holds a and b (tagged a/v1.0.0, b/v1.0.0), c (no tag, an entry under Unreleased), d (no tag, no
        entry) and r (its own format, r/release-1.0.0); developer adds a commit to a (an Added entry), the new item e
        (no changelog), a commit to r (no entry) and one to the root README.md (D4)."""
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        (self.root / 'custom/pocs/.git').mkdir(parents=True)
        for item in ('a', 'b', 'c', 'd', 'e', 'r'):
            (self.root / 'custom/pocs' / item).mkdir()
        (self.root / 'custom/tools/log-viewer').mkdir(parents=True)
        self.git = MemoryRepo(str(self.root / 'custom/pocs'))
        first = {'README.md': '# POCs\n', 'c/CHANGELOG.md': STARTED, 'd/CHANGELOG.md': fdr.NEW_CHANGELOG}
        first.update({f'{item}/CHANGELOG.md': FINAL for item in ('a', 'b', 'r')})
        self.git.add('M0', [], 'feat: first', first)
        added = FINAL.replace('[Unreleased]\n', '[Unreleased]\n\n### Added\n\n- X.\n', 1)
        self.git.add('D1', ['M0'], 'feat: a x', {'a/x.txt': 'x\n', 'a/CHANGELOG.md': added})
        self.git.add('D2', ['D1'], 'feat: e new', {'e/y.txt': 'y\n'})
        self.git.add('D3', ['D2'], 'feat: r y', {'r/y.txt': 'y\n'})
        self.git.add('D4', ['D3'], 'docs: the index', {'README.md': '# POCs, edited\n'})
        for tag in ('a/v1.0.0', 'b/v1.0.0', 'r/release-1.0.0'):
            self.tag(tag, 'M0')
        self.at('D4', 'M0')
        patcher = mock.patch.object(fdr.gf.subprocess, 'run', self.git.answer)
        patcher.start()
        self.addCleanup(patcher.stop)

    def at(self, dev, main):
        """developer and main on the commits given (None: no such branch)."""
        for name, sha in (('developer', dev), ('main', main)):
            self.git.refs.pop(f'refs/heads/{name}', None)
            if sha:
                self.git.refs[f'refs/heads/{name}'] = sha

    def tag(self, name, sha):
        """A tag on a commit."""
        self.git.refs[f'refs/tags/{name}'] = sha

    def plan(self, *argv):
        """run of plan with the workspace and the date: (exit code, stdout lines, stderr)."""
        code, out, err = run('plan', '--root', str(self.root), '--date', DATE, *argv)
        return code, out.splitlines(), err


class TestTypeRepositoryFaked(FakedTypeBase):
    """pocs-tools-type-repos BR-5: the targets, the plan and the changelog of a type repository, from git's answers."""

    def test_targets_an_item_names_its_type(self):
        """With no name: the type repository alone; items: their type, once, each with the note; a type that is no
        repository: refused naming init-repo.sh; an item of it: refused naming apply; an item not there: not found."""
        self.assertEqual(run('targets', '--root', str(self.root)), (0, 'custom/pocs\n', ''))
        code, out, err = run('targets', '--root', str(self.root), 'custom/pocs/a', 'custom/pocs/b/', 'custom/pocs')
        self.assertEqual((code, out), (0, 'custom/pocs\n'))
        self.assertEqual(err.splitlines(), [
            'custom/pocs/a: an item of custom/pocs; the promotion is of that repository: every item changed since its '
            'last tag',
            'custom/pocs/b: an item of custom/pocs; the promotion is of that repository: every item changed since its '
            'last tag',
        ])  # fmt: skip
        code, _, err = run('targets', '--root', str(self.root), 'custom/tools')
        self.assertEqual(code, fdr.EXIT_REFUSED)
        self.assertIn('refused: custom/tools is not a repository yet: bash scripts/init-repo.sh --type tool --name '
                      '<name> makes it', err)  # fmt: skip
        code, _, err = run('targets', '--root', str(self.root), 'custom/tools/log-viewer')
        self.assertEqual(code, fdr.EXIT_REFUSED)
        self.assertIn('its own yet: bash scripts/custom-repos.sh apply custom/tools/log-viewer', err)
        code, _, err = run('targets', '--root', str(self.root), 'custom/pocs/nope')
        self.assertEqual((code, err), (fdr.EXIT_REFUSED, 'refused: not found: custom/pocs/nope\n'))

    def test_each_changed_item_is_released_with_its_own_version(self):
        """An item named promotes its type: a (a commit since its tag, Added: a minor), c (no tag, no commit after main,
        an Unreleased entry), e (no tag, a commit after main, no changelog: a patch) and r (its own format, no entry: a
        patch) are released, each with its tag; b (no change since its tag) and d (no tag, no commit, no entry) are left
        out, with why; exit 0."""
        code, lines, err = self.plan('custom/pocs/a')
        self.assertEqual(code, fdr.EXIT_OK)
        self.assertIn('custom/pocs/a: an item of custom/pocs', err)
        self.assertEqual(lines[1], 'custom/pocs: promote 4 item(s) from developer at D4: 4 commit(s)')
        self.assertTrue(lines[2].startswith('  a: a/v1.1.0 (1 commit(s) since a/v1.0.0; minor'), lines[2])
        self.assertTrue(lines[3].startswith('  c: c/v0.1.0 (no tag yet and no commit after main, but entries under '
                                            'Unreleased; minor'), lines[3])  # fmt: skip
        self.assertIn('  e: e/v0.0.1 (1 commit(s) after main, no tag yet; Unreleased had no entries: 1 entry(ies) from '
                      'the commit subjects under ### Changed, a patch: 0.0.1', lines[4])  # fmt: skip
        self.assertIn('no e/CHANGELOG.md: the version commit adds one', lines[4])
        self.assertTrue(lines[5].startswith('  r: r/release-1.0.1 (1 commit(s) since r/release-1.0.0'), lines[5])
        self.assertEqual(lines[6:], [
            '  left out: b (no change since b/v1.0.0)',
            '  left out: d (no tag yet, no commit after main and no entry under Unreleased)',
            '  difference to main: M0..D4',
        ])  # fmt: skip
        code, lines, _ = self.plan('--tsv', 'custom/pocs')
        self.assertEqual(lines[0].split('\t'), [
            'custom/pocs', 'promote', 'a/v1.1.0,c/v0.1.0,e/v0.0.1,r/release-1.0.1', 'a=1.1.0,c=0.1.0,e=0.0.1,r=1.0.1',
            'D4', 'M0', '4 commit(s); 4 item(s): a, c, e, r; left out: b, d',
        ])  # fmt: skip

    def test_major_raises_that_item_only(self):
        """--major of a: a major for a alone; of e (an empty Unreleased): a major too, said in its reason; of b,
        unchanged: said on stderr, not used; the bare type: a usage naming the items; an item it lacks: a usage."""
        code, lines, _ = self.plan('--tsv', '--major', 'custom/pocs/a/', '--major', 'custom/pocs/e', 'custom/pocs')
        self.assertEqual((code, lines[0].split('\t')[3]), (0, 'a=2.0.0,c=0.1.0,e=1.0.0,r=1.0.1'))
        code, lines, _ = self.plan('--major', 'custom/pocs/e', 'custom/pocs')
        self.assertTrue(lines[4].startswith('  e: e/v1.0.0 (1 commit(s) after main, no tag yet; Unreleased had no '
                                            'entries: 1 entry(ies) from the commit subjects under ### Changed; major '
                                            '(--major)'), lines[4])  # fmt: skip
        code, lines, err = self.plan('--tsv', '--major', 'custom/pocs/b', 'custom/pocs')
        self.assertEqual((code, lines[0].split('\t')[3]), (0, 'a=1.1.0,c=0.1.0,e=0.0.1,r=1.0.1'))
        self.assertEqual(err, '--major custom/pocs/b: no change since b/v1.0.0, no version: --major not used\n')
        code, _, err = self.plan('--major', 'custom/pocs', 'custom/pocs')
        self.assertEqual(code, fdr.EXIT_USAGE)
        self.assertIn('each item of a type repository has its own version: name the item, --major custom/pocs/<item> '
                      '(a, b, c, d, e, r)', err)  # fmt: skip
        code, _, err = self.plan('--major', 'custom/pocs/zz', 'custom/pocs')
        self.assertEqual((code, err), (fdr.EXIT_USAGE, 'error: --major custom/pocs/zz: zz is not an item of '
                                                       'custom/pocs on developer (a, b, c, d, e, r)\n'))  # fmt: skip

    def test_only_root_files_changed_releases_nothing(self):
        """Every item unchanged since its tag (c and d tagged for the case) and only README.md new: skip, exit 0, each
        item left out with why."""
        self.tag('c/v0.1.0', 'M0')
        self.tag('d/v0.0.1', 'M0')
        self.git.add('R1', ['M0'], 'docs: index only', {'README.md': '# POCs, again\n'})
        self.at('R1', 'M0')
        code, lines, err = self.plan('custom/pocs')
        self.assertEqual((code, err), (fdr.EXIT_OK, ''))
        self.assertEqual(lines[1:], [
            'custom/pocs: left out (nothing to release: no item changed since its last tag)',
            '  left out: a (no change since a/v1.0.0)',
            '  left out: b (no change since b/v1.0.0)',
            '  left out: c (no change since c/v0.1.0)',
            '  left out: d (no change since d/v0.0.1)',
            '  left out: r (no change since r/release-1.0.0)',
        ])  # fmt: skip

    def test_an_item_that_cannot_release_stops_the_whole_promotion(self):
        """d's only commit is a transition of the index and its Unreleased is empty: the promotion stops naming d, exit
        1, the STOP line readable and the stop on stderr with --tsv."""
        self.git.add('T1', ['M0'], 'chore(requests): start x', {'d/note.txt': 'n\n'})
        self.at('T1', 'M0')
        code, lines, _ = self.plan('custom/pocs')
        self.assertEqual(code, fdr.EXIT_REFUSED)
        self.assertTrue(lines[1].startswith('custom/pocs: STOP: d: nothing to release'), lines[1])
        self.assertIn('(d/CHANGELOG.md on developer)', lines[1])
        code, _, err = self.plan('--tsv', 'custom/pocs')
        self.assertEqual(code, fdr.EXIT_REFUSED)
        self.assertTrue(err.startswith('stop: custom/pocs: d: nothing to release'), err)

    def test_no_developer(self):
        """A type repository with no developer: stop, the adoption first; with --all left out; --major of an item then
        names no item."""
        self.at(None, 'M0')
        code, lines, _ = self.plan('custom/pocs')
        self.assertEqual(code, fdr.EXIT_REFUSED)
        self.assertIn('custom/pocs: STOP: no developer: custom/pocs has not adopted the git flow yet', lines[1])
        code, lines, _ = self.plan('--all')
        self.assertEqual(code, fdr.EXIT_OK)
        self.assertTrue(lines[1].startswith('custom/pocs: left out (no developer'), lines[1])
        code, _, err = self.plan('--major', 'custom/pocs/a', 'custom/pocs')
        self.assertEqual((code, err), (fdr.EXIT_USAGE, 'error: --major custom/pocs/a: a is not an item of custom/pocs '
                                                       'on developer ()\n'))  # fmt: skip

    def test_a_version_commit_goes_on_push_tag_done_or_stops(self):
        """developer at the version commit of a/v1.1.0 c/v0.1.0: push (main behind), tag (one untagged), done (both
        tagged), stop (a tag on another commit); a candidate version commit: stop, no candidate here."""
        released = {f'{i}/CHANGELOG.md': FINAL.replace('1.0.0', v) for i, v in (('a', '1.1.0'), ('c', '0.1.0'))}
        self.git.add('V', ['D4'], 'chore(release): a/v1.1.0 c/v0.1.0', released)
        self.at('V', 'D4')
        code, lines, _ = self.plan('--tsv', 'custom/pocs')
        self.assertEqual((code, lines[0].split('\t')[:6]),
                         (0, ['custom/pocs', 'push', 'a/v1.1.0,c/v0.1.0', 'a=1.1.0,c=0.1.0', 'V', 'D4']))  # fmt: skip
        self.at('V', 'V')
        self.tag('a/v1.1.0', 'V')
        code, lines, _ = self.plan('custom/pocs')
        self.assertEqual((code, lines[1]), (0, 'custom/pocs: tag a/v1.1.0 c/v0.1.0: developer and main are at the '
                                               'version commit of a/v1.1.0 c/v0.1.0, c/v0.1.0 untagged'))  # fmt: skip
        self.tag('c/v0.1.0', 'V')
        code, lines, _ = self.plan('custom/pocs')
        self.assertEqual((code, lines[1]), (0, 'custom/pocs: done a/v1.1.0 c/v0.1.0: main is at the version commit of '
                                               'a/v1.1.0 c/v0.1.0, tagged'))  # fmt: skip
        self.tag('c/v0.1.0', 'D4')
        code, lines, _ = self.plan('custom/pocs')
        self.assertEqual((code, lines[1]), (1, 'custom/pocs: STOP: c/v0.1.0 exists on another commit (D4): a tag is '
                                               'never moved'))  # fmt: skip
        self.git.add('C', ['D4'], 'chore(release): a/v1.1.0-rc.1', {'a/CHANGELOG.md': FINAL})
        self.at('C', 'D4')
        code, lines, _ = self.plan('custom/pocs')
        self.assertEqual(code, fdr.EXIT_REFUSED)
        self.assertIn('developer is at the version commit of a/v1.1.0-rc.1, no final version: a repository of custom/ '
                      'has no candidate', lines[1])  # fmt: skip

    def test_only_a_whole_version_commit_is_resumed(self):
        """The version commit of a type is "chore(release): <item>/<tag>...", one tag per item, one parent and only the
        changelogs of its items: an item twice, a tag of no version, no item, a merge, another file changed, another
        subject: not one, so the promotion never goes on from it."""
        log = {'a/CHANGELOG.md': FINAL, 'c/CHANGELOG.md': FINAL}
        cases = {
            'twice': ('chore(release): a/v1.1.0 a/v1.2.0', ['D4'], {'a/CHANGELOG.md': FINAL}),
            'no-version': ('chore(release): a/next', ['D4'], {'a/CHANGELOG.md': FINAL}),
            'no-item': ('chore(release): v1.1.0', ['D4'], {'CHANGELOG.md': FINAL}),
            'merge': ('chore(release): a/v1.1.0 c/v0.1.0', ['D4', 'M0'], log),
            'other-file': ('chore(release): a/v1.1.0', ['D4'], {'a/CHANGELOG.md': FINAL, 'README.md': 'x\n'}),
            'subject': ('feat: a/v1.1.0', ['D4'], {'a/CHANGELOG.md': FINAL}),
        }
        reader = fdr.fp.ProjectReader(self.git.path)
        for sha, (subject, parents, files) in cases.items():
            with self.subTest(case=sha):
                self.assertIsNone(fdr.type_release_tags(reader, self.git.add(sha, parents, subject, files)))
        self.git.add('whole', ['D4'], 'chore(release): a/v1.1.0 c/v0.1.0', log)
        self.assertEqual(fdr.type_release_tags(reader, 'whole'), ['a/v1.1.0', 'c/v0.1.0'])

    def test_changelog_of_an_item(self):
        """changelog --item r: r/CHANGELOG.md released, its entries the subjects of the commits since r/release-1.0.0
        that touch r/ alone; --item e (no tag, no changelog): a new one from the commits after main that touch e/;
        --item of no folder: usage."""
        argv = ('changelog', '--repo', self.git.path, '--rev', 'D4', '--date', DATE, '--item')
        code, out, err = run(*argv, 'r', '--version', '1.0.1')
        self.assertEqual((code, err), (0, ''))
        self.assertIn('## [Unreleased]\n\n## [1.0.1] - 2026-12-08\n\n### Changed\n\n- feat: r y\n\n## [1.0.0]', out)
        self.assertNotIn('feat: a x', out)
        code, out, _ = run(*argv, 'e', '--version', '0.0.1')
        self.assertEqual((code, out), (0, '# Changelog\n\n## [Unreleased]\n\n## [0.0.1] - 2026-12-08\n\n### Changed\n\n'
                                          '- feat: e new\n\n'))  # fmt: skip
        code, _, err = run(*argv, '../x', '--version', '1.0.1')
        self.assertEqual((code, err), (fdr.EXIT_USAGE, 'error: --item names one folder of a type repository, not '
                                                       '../x\n'))  # fmt: skip


if __name__ == '__main__':
    unittest.main()
