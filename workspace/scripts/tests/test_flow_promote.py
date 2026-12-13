"""Unit tests of scripts/flow-promote.py, in-process so the coverage gate measures them.

The rules run on texts; the reads of a repository on an in-memory reader (FakeReader) and the plan with its reads
replaced, so they are measured where git is not installed. The promotion end to end is proven by the group "promote"
of scripts/tests/git-flow/. Names are invented (acme, billing-api, billing-sdk).
"""

import contextlib
import importlib.util
import io
import subprocess
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location('flow_promote', SCRIPTS / 'flow-promote.py')
fpm = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(fpm)
fv = fpm.fv
REPO_PLAN = fpm.RepoPlan
VERSIONS = {'candidate': 'vX.Y.Z-rc.N', 'final': 'vX.Y.Z', 'not_versions': []}

LOG = """# Changelog

## [Unreleased]

### Added

- Export of invoices.

## [1.0.0] - 2026-11-01

### Added

- Invoices.

### Components

| Repository | Version | Changes |
| --- | --- | --- |
| billing-api | 1.0.0 | [changelog](billing-api/CHANGELOG.md) |
"""
EMPTY = '# Changelog\n\n## [Unreleased]\n\n## [1.0.0] - 2026-11-01\n\n### Added\n\n- Invoices.\n'


def run(*argv):
    """Runs main in-process; returns (exit code, stdout, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = fpm.main(list(argv))
    return code, out.getvalue(), err.getvalue()


class FakeReader:
    """The reads of a repo, from refs, ancestry, counts and commits given."""

    def __init__(self, refs=None, ancestors=(), counts=None, commits=None):
        """commits: {sha: (subject, parents count, [files])}."""
        self.repo = 'projects/acme/billing-api'
        self.refs, self.ancestors, self.counts, self.commits = refs or {}, set(ancestors), counts or {}, commits or {}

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
        """log -1 --format=%s, rev-list --parents -n 1 and diff-tree of a sha."""
        subject, parents, files = self.commits.get(args[-1], ('feat: x', 1, ['a.txt']))
        if args[0] == 'log':
            return subject + '\n'
        if args[0] == 'rev-list':
            return ' '.join([args[-1]] + ['P'] * parents) + '\n'
        return '\n'.join(files) + '\n'


def plan_repo(tags, dev='D', qa='Q', role='selected', path='projects/acme/billing-api', **reader):
    """A RepoPlan with the tags and a FakeReader, never reading a disk."""
    found = REPO_PLAN.__new__(REPO_PLAN)
    found.path, found.project, found.role, found.remote = path, 'acme', role, 'origin'
    found.repo = f'/w/{path}'
    found.reader = FakeReader({f'refs/tags/{t}': s for t, s in tags.items()}, **reader)
    found.fmt = fv.tag_format(list(tags), VERSIONS)
    found.dev, found.qa = dev, qa
    return found


class TestTexts(unittest.TestCase):
    """Labels, levels, the Components table and the changelog of a version commit."""

    def test_labels_and_levels(self):
        """A label without the prefix; the bump between two versions."""
        self.assertEqual(fpm.label_of('v1.2.0-rc.1'), '1.2.0-rc.1')
        self.assertEqual(fpm.label_of('latest'), 'latest')
        self.assertEqual(fpm.level_between((1, 0, 0), (2, 0, 0)), 'major')
        self.assertEqual(fpm.level_between((1, 0, 0), (1, 1, 0)), 'minor')
        self.assertEqual(fpm.level_between((1, 0, 0), (1, 0, 0)), 'patch')

    def test_components(self):
        """The table of the newest released section; a spec parsed; a bad spec refused; the entry."""
        self.assertEqual(fpm.previous_components(LOG), {'billing-api': '1.0.0'})
        self.assertEqual(fpm.previous_components(None), {})
        spec = fpm.parse_components('billing-api=1.1.0-rc.1=new,billing-web=2.0.0=unchanged')
        self.assertEqual(spec, [('billing-api', '1.1.0-rc.1', True), ('billing-web', '2.0.0', False)])
        with self.assertRaises(fpm.Usage):
            fpm.parse_components('billing-api=1.1.0-rc.1=maybe')
        self.assertEqual(fpm.components_entry(spec), 'Components: billing-api 1.1.0-rc.1, billing-web 2.0.0.')

    def test_entry_and_table(self):
        """An empty Unreleased gets the entry; one with entries keeps them; the table replaces the old one."""
        spec = [('billing-api', '1.1.0-rc.1', True), ('billing-web', '2.0.0', False)]
        self.assertIn(
            '### Changed\n\n- Components: billing-api 1.1.0-rc.1, billing-web 2.0.0.\n', fpm.with_entry(EMPTY, spec)
        )
        self.assertEqual(fpm.with_entry(LOG, spec), LOG)
        self.assertIn('## [Unreleased]', fpm.with_entry('# Changelog\n', spec))
        text = fpm.release_text(LOG, '1.1.0-rc.1', '2026-12-05', components=spec)
        section = text.split('## [1.1.0-rc.1] - 2026-12-05')[1].split('## [1.0.0]')[0]
        self.assertIn('| billing-api | 1.1.0-rc.1 | [changelog](billing-api/CHANGELOG.md) |', section)
        self.assertIn('| billing-web | 2.0.0 | unchanged |', section)
        again = fpm.with_table(text, '1.1.0-rc.1', spec[:1])
        self.assertEqual(again.split('## [1.0.0]')[0].count('### Components'), 1)
        self.assertNotIn('billing-web', again.split('## [1.0.0]')[0])
        self.assertIn('## [1.1.0-rc.1]', fpm.release_text(LOG, '1.1.0-rc.1', '2026-12-05'))
        with self.assertRaises(fpm.Refused):
            fpm.with_table(LOG, '9.9.9', spec)

    def test_a_new_candidate_keeps_only_its_components_entry(self):
        """e2e of git-flow: a second rc of the cycle renames the section in place; the entry of the first one goes."""
        first = [('billing-api', '1.1.0-rc.1', True), ('billing-web', '2.0.0', False)]
        second = [('billing-api', '1.1.0-rc.2', True), ('billing-web', '2.0.0', False)]
        text = fpm.release_text(EMPTY, '1.1.0-rc.1', '2026-12-05', components=first)
        text = fpm.release_text(text, '1.1.0-rc.2', '2026-12-06', components=second)
        section = text.split('## [1.1.0-rc.2] - 2026-12-06')[1].split('\n## [')[0]
        self.assertEqual(section.count('- Components: '), 1, section)
        self.assertIn('- Components: billing-api 1.1.0-rc.2, billing-web 2.0.0.', section)
        self.assertNotIn('1.1.0-rc.1', text)
        self.assertEqual(fpm.only_entry(text, '9.9.9', second), text)

    def test_read_blob(self):
        """A file, none, a git that cannot run, a file that is not UTF-8."""
        done = mock.Mock(returncode=0, stdout=b'text')
        with mock.patch.object(fpm.subprocess, 'run', return_value=done):
            self.assertEqual(fpm.read_blob('/r', 'HEAD', 'CHANGELOG.md'), 'text')
            done.returncode = 128
            self.assertIsNone(fpm.read_blob('/r', 'HEAD', 'CHANGELOG.md'))
            done.returncode, done.stdout = 0, b'\xff'
            with self.assertRaises(fpm.Refused):
                fpm.read_blob('/r', 'HEAD', 'CHANGELOG.md')
        with mock.patch.object(fpm.subprocess, 'run', side_effect=subprocess.TimeoutExpired('git', 1)):
            with self.assertRaises(fpm.Refused):
                fpm.read_blob('/r', 'HEAD', 'CHANGELOG.md')


class TestState(unittest.TestCase):
    """The action of a repo from the state of developer and qa."""

    VERSION = {'D': ('chore(release): v1.1.0-rc.1', 1, ['CHANGELOG.md'])}

    def test_release_tag_and_held_tag(self):
        """Only a version commit with one parent and the changelog alone names its tag; the newest tag held."""
        reader = FakeReader(commits={**self.VERSION, 'M': ('chore(release): v1', 2, ['CHANGELOG.md'])})
        self.assertEqual(fpm.release_tag(reader, 'D'), 'v1.1.0-rc.1')
        self.assertIsNone(fpm.release_tag(reader, 'M'))
        self.assertIsNone(fpm.release_tag(reader, 'X'))
        other = FakeReader(commits={'D': ('chore(release): v1.1.0-rc.1', 1, ['CHANGELOG.md', 'a.txt'])})
        self.assertIsNone(fpm.release_tag(other, 'D'))
        found = plan_repo({'v1.0.0': 'A', 'v1.1.0': 'B'}, ancestors={('A', 'D'), ('B', 'D')})
        self.assertEqual(fpm.held_tag(found.reader, found.fmt, 'D').name, 'v1.1.0')
        self.assertIsNone(fpm.held_tag(found.reader, found.fmt, 'Z'))

    def test_the_states(self):
        """skip, stop, a version commit pushed or tagged or done, a tag elsewhere, reuse, or None (to promote)."""
        self.assertEqual(plan_repo({}, qa=None).state()['why'], 'no qa (the repo has not adopted the git flow)')
        self.assertEqual(plan_repo({}, dev=None).state()['action'], 'skip')
        self.assertEqual(plan_repo({}).state()['action'], 'stop')
        anc = {('Q', 'D')}
        self.assertEqual(plan_repo({}, ancestors=anc, commits=self.VERSION).state()['action'], 'push')
        self.assertEqual(plan_repo({}, qa='D', commits=self.VERSION).state()['action'], 'tag')
        self.assertEqual(plan_repo({'v1.1.0-rc.1': 'D'}, qa='D', commits=self.VERSION).state()['action'], 'done')
        # A final release qa sits on, nothing new on developer since: reused (BR-17), never "done".
        final = {'D': ('chore(release): v1.1.0', 1, ['CHANGELOG.md'])}
        released = plan_repo({'v1.1.0': 'D'}, qa='D', commits=final).state()
        self.assertEqual((released['action'], released['tag'], released['sha']), ('reuse', 'v1.1.0', 'D'))
        self.assertEqual(released['why'], 'nothing new on developer since v1.1.0: qa is at its version commit')
        elsewhere = plan_repo({'v1.1.0-rc.1': 'X'}, qa='D', commits=self.VERSION).state()
        self.assertIn('exists on another commit', elsewhere['why'])
        reuse = plan_repo({'v1.0.0': 'A'}, qa='D', ancestors={('A', 'D')}).state()
        self.assertEqual((reuse['action'], reuse['tag'], reuse['label']), ('reuse', 'v1.0.0', '1.0.0'))
        self.assertIn('holds no version tag', plan_repo({}, qa='D').state()['why'])
        self.assertIsNone(plan_repo({}, ancestors=anc).state())

    def test_changed_promote_and_count(self):
        """unchanged decides changed; promote proposes the candidate, or stops with the reason."""
        found = plan_repo({'v1.0.0': 'A'}, ancestors={('Q', 'D')}, counts={('D', 'Q'): 2})
        with mock.patch.object(fv, 'unchanged', return_value=(True, 'same')):
            self.assertFalse(found.changed())
        with mock.patch.object(fv, 'unchanged', side_effect=fpm.Refused('no tag')):
            self.assertTrue(found.changed())
        with mock.patch.object(fpm, 'read_blob', return_value=LOG):
            row = found.promote('2026-12-05', False)
        self.assertEqual((row['action'], row['tag'], row['label']), ('promote', 'v1.1.0-rc.1', '1.1.0-rc.1'))
        self.assertTrue(row['why'].startswith('2 commit(s); '))
        with mock.patch.object(fpm, 'read_blob', return_value=None):
            self.assertIn('no CHANGELOG.md', found.promote('2026-12-05', False)['why'])

    def test_an_empty_unreleased_is_promoted_as_a_patch(self):
        """W-1 of git-flow (BR-9): commits to promote and no Unreleased entry: one ### Changed entry per commit
        subject, the version a patch (a major only when asked); in a cycle in QA, its next candidate."""
        found = plan_repo({'v1.0.0': 'A'}, ancestors={('Q', 'D')}, counts={('D', 'Q'): 2})
        found.reader.read = mock.Mock(return_value='docs: the install guide\nchore: a typo\n')
        with mock.patch.object(fpm, 'read_blob', return_value=EMPTY):
            row = found.promote('2026-12-05', False)
            self.assertEqual((row['action'], row['tag']), ('promote', 'v1.0.1-rc.1'))
            self.assertIn(
                'Unreleased had no entries: 2 entry(ies) from the commit subjects under ### Changed', row['why']
            )
            self.assertIn('a patch: 1.0.1', row['why'])
            self.assertEqual(found.promote('2026-12-05', True)['tag'], 'v2.0.0-rc.1')
        found.reader.read.assert_any_call('log', '--no-merges', '--reverse', '--format=%s', 'Q..D')
        cycle = plan_repo({'v1.0.0': 'A', 'v1.1.0-rc.1': 'R'}, ancestors={('Q', 'D')}, counts={('D', 'Q'): 1})
        cycle.reader.read = mock.Mock(return_value='docs: a note\n')
        with mock.patch.object(fpm, 'read_blob', return_value=EMPTY):
            self.assertEqual(cycle.promote('2026-12-05', False)['tag'], 'v1.1.0-rc.2')

    def test_commit_subjects_and_the_generated_entries(self):
        """Merges are left out unless every commit is one, the transition commits of the index always; the entries go
        under ### Changed of an empty Unreleased, never into one with entries; release_text releases them."""
        reader = mock.Mock()
        reader.read.side_effect = ['', 'Merge branch x\n']
        self.assertEqual(fpm.commit_subjects(reader, 'D', None), ['Merge branch x'])
        reader.read.assert_any_call('log', '--reverse', '--format=%s', 'D')
        # AC-6 of index-json part 3: the transition commits of the index are never an entry, merges or not.
        reader.read.side_effect = [
            'chore(requests): start login\nfeat: login\nchore(requests): promote 2 requests to qa\n'
            'chore(archive): archive 1 requests and 0 plans\nchore(requests): put back x\n'
        ]
        self.assertEqual(fpm.commit_subjects(reader, 'D', 'Q'), ['feat: login'])
        reader.read.side_effect = ['chore(requests): drop x\n', 'Merge branch y\nchore(requests): merged x into dev\n']
        self.assertEqual(fpm.commit_subjects(reader, 'D', 'Q'), ['Merge branch y'])
        self.assertTrue(fv.is_transition(' chore(requests): start x'))
        self.assertFalse(fv.is_transition('chore(requests): add x'))
        # multi-step-requests: the repair and the step records share the released repository in the maintenance.
        for subject in ('repair x', 'step step2 of x', 'steps of x', 'steps of x reset'):
            self.assertTrue(fv.is_transition(f'chore(requests): {subject}'), subject)
        self.assertFalse(fv.is_transition('chore(requests): stepping x'))
        self.assertFalse(fv.is_transition('feat(requests): start x'))
        self.assertFalse(fpm.has_entries(EMPTY))
        self.assertTrue(fpm.has_entries(LOG))
        self.assertEqual(fpm.with_entries(EMPTY, []), EMPTY)
        self.assertEqual(fpm.with_entries(LOG, ['docs: x']), LOG)
        text = fpm.release_text(EMPTY, '1.0.1-rc.1', '2026-12-05', subjects=['docs: x', 'chore: y'])
        self.assertIn('## [1.0.1-rc.1] - 2026-12-05\n\n### Changed\n\n- docs: x\n- chore: y\n', text)

    def test_a_root_repo(self):
        """The version of a root repo follows its repos' levels, a minor at most unless major, never below its
        cycle; its Components entry and spec."""
        root = plan_repo({'v1.0.0': 'A', 'v1.1.0-rc.1': 'R'}, path='projects/acme', ancestors={('Q', 'D')})
        self.assertEqual(root.root_version(EMPTY, ('major',), False), '1.1.0')
        self.assertEqual(root.root_version(EMPTY, ('major',), True), '2.0.0')
        self.assertEqual(root.root_version(EMPTY, (), False), '1.1.0')
        cycle = EMPTY.replace('## [1.0.0]', '## [1.2.0-rc.1] - 2026-12-01\n\n### Fixed\n\n- A fix.\n\n## [1.0.0]')
        self.assertEqual(root.root_version(cycle, (), False), '1.2.0')
        spec = [('billing-api', '1.1.0-rc.1', True)]
        with mock.patch.object(fpm, 'read_blob', return_value=EMPTY):
            row = root.promote('2026-12-05', False, spec, ('minor',))
        self.assertEqual(row['components'], 'billing-api=1.1.0-rc.1=new')
        self.assertIn('the versions of its repos changed', row['why'])
        self.assertEqual(fpm.new_level(root, 'v2.0.0'), 'major')
        self.assertEqual(fpm.new_level(plan_repo({}), 'v0.1.0'), 'minor')
        self.assertEqual(fpm.new_level(root, 'latest'), 'patch')


class TestPlan(unittest.TestCase):
    """The rows of the projects, the order, the plan and the command line."""

    def test_ordered(self):
        """The root repo of a project last."""
        deps = {'order': ['projects/acme', 'projects/acme/billing-api', 'projects/billing-sdk']}
        self.assertEqual(
            fpm.ordered(deps, ['billing-sdk', 'acme']),
            [('billing-sdk', ['projects/billing-sdk']), ('acme', ['projects/acme/billing-api', 'projects/acme'])],
        )

    def rows(self, states, changed=False, role='selected', majors=()):
        """project_rows of acme with each repo's state given ({path: row or None}) and its reads replaced."""

        def make(root, path, project, role, remote, versions):
            """A RepoPlan whose state is the one given."""
            found = plan_repo({'v1.0.0': 'A'}, role=role, path=path, ancestors={('A', 'D')})
            found.state = lambda: states[path]
            found.changed = lambda: changed
            return found

        with (
            mock.patch.object(fpm, 'RepoPlan', side_effect=make),
            mock.patch.object(
                fpm, 'read_blob', side_effect=lambda repo, rev, path: EMPTY if repo.endswith('/acme') else LOG
            ),
        ):
            return fpm.project_rows('/w', 'acme', role, list(states), 'origin', VERSIONS, '2026-12-05', majors)

    def test_project_rows(self):
        """A changed repo is promoted and the root repo follows it; an unchanged joined one reuses; the root repo
        with nothing new reuses."""
        rows = self.rows({'projects/acme/billing-api': None, 'projects/acme': None})
        self.assertEqual([r['action'] for r in rows], ['promote', 'promote'])
        self.assertEqual(rows[1]['components'], 'billing-api=1.1.0-rc.1=new')
        joined = self.rows({'projects/acme/billing-api': None, 'projects/acme': None}, role='joined')
        self.assertEqual([r['action'] for r in joined], ['reuse', 'reuse'])
        done = fpm.row('projects/acme', 'acme', 'selected', 'done', 'w', tag='v1.0.0')
        kept = self.rows({'projects/acme/billing-api': None, 'projects/acme': done}, role='joined')
        self.assertEqual(kept[1]['action'], 'done')
        alone = self.rows({'projects/billing-sdk': None})
        self.assertEqual(alone[0]['action'], 'promote')

    def test_plan_readable_tsv_and_the_command_line(self):
        """The plan with --major of no repo stopping; readable and tab separated; repos; changelog; usage."""
        deps = {'closure': ['acme'], 'order': ['projects/acme'], 'joined': [{'project': 'acme', 'because': ['x']}]}
        rows = [fpm.row('projects/acme', 'acme', 'joined', 'promote', 'w', 'v1.1.0-rc.1', '1.1.0-rc.1', 'D' * 40, 'c')]
        rows.append(fpm.row('projects/b', 'acme', 'joined', 'stop', 'blocked'))
        with (
            mock.patch.object(fpm.fd, 'analyze', return_value=deps),
            mock.patch.object(fpm.fp, 'build', return_value={'stop': ['pending']}),
            mock.patch.object(fpm.gf, 'load_flow', return_value=mock.Mock(versions=VERSIONS)),
            mock.patch.object(fpm, 'project_rows', return_value=rows),
        ):
            result = fpm.plan('/w', ['acme'], date='2026-12-05', majors=['nope'])
            self.assertEqual(
                result['stop'],
                ['pending', 'projects/b: blocked', '--major names projects/nope, which is no repo of this promotion'],
            )
            code, out, _ = run('plan', '--date', '2026-12-05', 'acme')
            self.assertEqual(code, 1)
            self.assertIn(f'  projects/acme (joined): promote v1.1.0-rc.1 at {"D" * 12}: w', out)
            self.assertIn('    components: c', out)
            tip = 'D' * 12
            self.assertIn(
                f'    difference: origin/qa..{tip} (git -C projects/acme diff --stat origin/qa {tip}): its build'
                ' before the push; the test of the difference runs on the published candidate',
                out,
            )
            self.assertNotIn('projects/b diff', out)
            code, out, err = run('plan', '--tsv', 'acme')
            self.assertEqual(out.splitlines()[0].split('\t')[3], 'promote')
            self.assertIn('stop: pending', err)
            self.assertEqual(run('repos', 'acme'), (0, 'projects/acme\n', ''))
        self.assertEqual(run('plan')[0], 2)
        self.assertEqual(run('repos')[0], 2)
        self.assertEqual(run('plan', '--date', '2026-02-30', 'acme')[0], 2)
        self.assertEqual(run('--help')[0], 0)
        with mock.patch.object(fpm, 'read_blob', return_value=None):
            self.assertEqual(
                run('changelog', '--repo', '/r', '--rev', 'D', '--label', '1.1.0-rc.1', '--date', '2026-12-05')[0], 1
            )
        with mock.patch.object(fpm, 'read_blob', return_value=LOG), mock.patch.object(fv, 'write_text') as written:
            argv = ('changelog', '--repo', '/r', '--rev', 'D', '--label', '1.1.0-rc.1', '--date', '2026-12-05')
            self.assertEqual(run(*argv, '--components', 'billing-api=1.1.0-rc.1=new')[0], 0)
        self.assertIn('### Components', written.call_args[0][0])
        reader = mock.Mock()
        reader.read.return_value = 'docs: x\n'
        with (
            mock.patch.object(fpm, 'read_blob', return_value=EMPTY),
            mock.patch.object(fpm.fp, 'ProjectReader', return_value=reader),
            mock.patch.object(fpm.gf, 'permanent_tip', return_value=('refs/remotes/origin/qa', 'Q')),
            mock.patch.object(fv, 'write_text') as written,
        ):
            argv = ('changelog', '--repo', '/r', '--rev', 'D', '--label', '1.0.1-rc.1', '--date', '2026-12-05')
            self.assertEqual(run(*argv)[0], 0)
        self.assertIn('### Changed\n\n- docs: x\n', written.call_args[0][0])
        reader.read.assert_any_call('log', '--no-merges', '--reverse', '--format=%s', 'Q..D')


if __name__ == '__main__':
    unittest.main()
