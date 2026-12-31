"""Unit tests of scripts/flow-production.py, in-process so the coverage gate measures them.

The state of a repo runs on an in-memory reader (FakeReader); the plan with its reads replaced; the texts of the
commits on texts; the files of a commit on a throwaway repository when git is on the machine. Names are invented
(acme, billing-api, billing-sdk, example.com).
"""

import contextlib
import importlib.util
import io
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location('flow_production', SCRIPTS / 'flow-production.py')
fpr = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(fpr)
fv, frf = fpr.fv, fpr.frf
REPO_MAIN = fpr.RepoMain
# A copy of workspace/ alone (the container of the product's checks) holds no components: those tests skip there.
COMPONENT_SCRIPTS = SCRIPTS.parent.parent / 'components' / 'scripts'
VERSIONS = {'candidate': 'vX.Y.Z-rc.N', 'final': 'vX.Y.Z', 'not_versions': []}

RC_LOG = """# Changelog

## [Unreleased]

### Added

- Invoices by e-mail.

## [1.1.0-rc.2] - 2026-12-02

### Fixed

- The total keeps its cents.

## [1.1.0-rc.1] - 2026-12-01

### Added

- Retries once.
- Components: billing-api 1.1.0-rc.1.

## [1.0.0] - 2026-11-01

### Added

- Invoices.
"""
PUBLISHED = """# Changelog

## [Unreleased]

## [1.1.0] - 2026-12-05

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
        code = fpr.main(list(argv))
    return code, out.getvalue(), err.getvalue()


class FakeReader:
    """The reads of a repo, answered from refs, ancestry, counts, trees and commits given."""

    def __init__(self, refs, ancestors=(), counts=None, trees=None, commits=None):
        """refs: {ref: sha}; ancestors: (older, newer) pairs; counts: {(tip, exclude): n}; trees: {sha: tree};
        commits: {sha: (subject, [parents])}."""
        self.refs, self.ancestors, self.counts = refs, set(ancestors), counts or {}
        self.trees, self.commits = trees or {}, commits or {}

    def commit(self, rev):
        """The sha of a ref, or None."""
        return self.refs.get(rev)

    def is_ancestor(self, older, newer):
        """True for the same commit or a pair given (a ref is read first)."""
        older = self.refs.get(older, older)
        return older == newer or (older, newer) in self.ancestors

    def count(self, tip, exclude=None):
        """The count given, 0 by default."""
        return self.counts.get((tip, exclude), 0)

    def read(self, *args):
        """rev-parse <sha>^{tree}, log -1 --format=%s%x00%P <sha> and log --first-parent <sha> ^<sha>."""
        if args[0] == 'rev-parse':
            return self.trees.get(args[1].split('^')[0], 'T-' + args[1]) + '\n'
        if '--first-parent' in args:
            sha, out = args[-2], []
            while sha != args[-1].lstrip('^') and sha in self.commits:
                subject, parents = self.commits[sha]
                out.append(f'{sha}\0{" ".join(parents)}\0{subject}\n')
                sha = parents[0]
            return ''.join(out)
        subject, parents = self.commits.get(args[-1], ('feat: x', ['P']))
        return f'{subject}\0{" ".join(parents)}\n'


def repo(tags, refs, dev='D', qa='Q', main='M', remote='origin', **reader):
    """A RepoMain of projects/acme/billing-api with the tags and a FakeReader, never reading a disk."""
    found = REPO_MAIN.__new__(REPO_MAIN)
    found.path, found.project, found.role, found.remote = 'projects/acme/billing-api', 'acme', 'selected', remote
    found.repo = '/w/projects/acme/billing-api'
    all_refs = {f'refs/tags/{t}': s for t, s in tags.items()}
    all_refs.update(refs)
    found.reader = FakeReader(all_refs, **reader)
    found.fmt = fv.tag_format(list(tags), VERSIONS)
    found.dev, found.qa, found.main, found.row = dev, qa, main, None
    return found


class TestState(unittest.TestCase):
    """The action of a repo from its state."""

    def test_a_repo_without_the_flow_is_left_out(self):
        """No qa: skip."""
        row = repo({}, {}, qa=None).state()
        self.assertEqual((row['action'], row['why']), ('skip', 'no qa (the repo has not adopted the git flow)'))

    def test_no_candidate(self):
        """qa not in developer stops; a final on main reuses; nothing at all is left out."""
        self.assertEqual(repo({}, {}).state()['why'], fpr.WAY_DOWN)
        row = repo({'v1.0.0': 'A'}, {}, ancestors={('Q', 'D'), ('A', 'M')}).state()
        self.assertEqual((row['action'], row['tag'], row['sha']), ('reuse', 'v1.0.0', 'A'))
        self.assertEqual(repo({}, {}, ancestors={('Q', 'D')}).state()['action'], 'skip')

    def test_the_confirmed_candidate(self):
        """A pin that is not the newest candidate stops; a version that goes back stops."""
        tags = {'v1.0.0': 'A', 'v1.1.0-rc.1': 'R1', 'v1.1.0-rc.2': 'R2'}
        anc = {('R1', 'Q'), ('R2', 'Q'), ('Q', 'D'), ('A', 'M'), ('R1', 'R2')}
        row = repo(tags, {}, ancestors=anc).state('v1.1.0-rc.1')
        self.assertEqual(row['action'], 'stop')
        self.assertIn('the newest candidate of qa is v1.1.0-rc.2, not v1.1.0-rc.1', row['why'])
        back = repo({'v2.0.0': 'A', 'v1.1.0-rc.1': 'R1'}, {}, ancestors={('R1', 'Q'), ('Q', 'D')}).state()
        self.assertIn('v1.1.0-rc.1 is not above v2.0.0', back['why'])

    def test_a_candidate_with_its_final(self):
        """The final on another commit, not on main, in production and closed, closed half, or a way down."""
        tags = {'v1.1.0-rc.1': 'R', 'v1.1.0': 'F'}
        on_qa = {('R', 'Q'), ('R', 'F')}
        row = repo(tags, {}, ancestors={('R', 'Q')}).state()
        self.assertIn('v1.1.0 exists on another commit (F), not on v1.1.0-rc.1', row['why'])
        self.assertIn('which main does not hold', repo(tags, {}, ancestors=on_qa).state()['why'])
        prod = on_qa | {('F', 'M')}
        self.assertEqual(repo(tags, {}, ancestors=prod | {('F', 'Q'), ('Q', 'D')}).state()['action'], 'reuse')
        self.assertEqual(repo(tags, {}, ancestors=prod | {('Q', 'D')}).state()['action'], 'done')
        close = {'Q': ('chore(release): close v1.1.0', ['Q0', 'F'])}
        half = repo(tags, {}, ancestors=prod | {('F', 'Q'), ('Q0', 'D')}, commits=close).state()
        self.assertEqual(half['action'], 'done')
        self.assertEqual(repo(tags, {}, ancestors=prod).state()['why'], fpr.WAY_DOWN)
        self.assertEqual(fpr.mapping_of(repo(tags, {}, ancestors=prod)), {'1.1.0-rc.1': '1.1.0'})

    def test_the_production_actions(self):
        """promote, join, tag (the version commit, on the candidate or on its join) and the stops."""
        tags = {'v1.0.0': 'A', 'v1.1.0-rc.1': 'R'}
        base = {('R', 'Q'), ('Q', 'D'), ('A', 'M')}
        row = repo(tags, {}, ancestors=base | {('M', 'R')}, counts={('Q', 'R'): 2}).state()
        self.assertEqual((row['action'], row['tag'], row['sha']), ('promote', 'v1.1.0', 'R'))
        self.assertIn('qa holds 2 commit(s) after v1.1.0-rc.1: they stay out', row['why'])
        self.assertEqual(repo(tags, {}, ancestors=base | {('M', 'Q')}).state()['action'], 'stop')
        join = repo(tags, {}, ancestors=base | {('M', 'D')}, counts={('M', 'R'): 3}).state()
        self.assertEqual(join['action'], 'join')
        self.assertIn('main holds 3 commit(s) never homologated', join['why'])
        self.assertIn('developer lacks', repo(tags, {}, ancestors=base).state()['why'])
        version = {'M': ('chore(release): v1.1.0', ['R'])}
        self.assertEqual(repo(tags, {}, ancestors=base, commits=version).state()['action'], 'tag')
        joined = {
            'M': ('chore(release): v1.1.0', ['J']),
            'J': ('chore(release): join main to v1.1.0-rc.1', ['M0', 'R']),
        }
        self.assertEqual(repo(tags, {}, ancestors=base, commits=joined).state()['action'], 'tag')
        other = {'M': ('chore(release): v1.1.0', ['J']), 'J': ('feat: x', ['M0', 'R'])}
        self.assertEqual(repo(tags, {}, ancestors=base | {('M', 'R')}, commits=other).state()['action'], 'promote')
        two = {'M': ('chore(release): v1.1.0', ['R', 'X'])}
        self.assertEqual(repo(tags, {}, ancestors=base | {('M', 'R')}, commits=two).state()['action'], 'promote')

    def test_a_pull_request_of_a_protected_main(self):
        """Merged with the same tree: tag; still open: waits; main moved elsewhere: stop; another head: not it."""
        tags = {'v1.0.0': 'A', 'v1.1.0-rc.1': 'R'}
        base = {('R', 'Q'), ('Q', 'D'), ('A', 'M')}
        head = {'refs/remotes/origin/promote-main/v1.1.0': 'H'}
        version = {'H': ('chore(release): v1.1.0', ['R'])}
        merged = repo(tags, head, ancestors=base, commits=version, trees={'H': 'T', 'M': 'T'}).state()
        self.assertEqual((merged['action'], merged['sha']), ('tag', 'M'))
        waits = repo(tags, head, ancestors=base | {('M', 'H'), ('M', 'R')}, commits=version).state()
        self.assertIn('waits for its merge', waits['why'])
        self.assertIn(
            'main moved since the pull request', repo(tags, head, ancestors=base, commits=version).state()['why']
        )
        self.assertEqual(repo(tags, head, ancestors=base | {('M', 'R')}).state()['action'], 'promote')
        self.assertEqual(repo(tags, head, ancestors=base | {('M', 'R')}, remote='').state()['action'], 'promote')


class TestVersionCommit(unittest.TestCase):
    """The version commit of a production on main, alone or with the fixes made on it inside the promotion."""

    def action(self, **commits):
        """The action of a candidate R whose production main (M) may hold, from the commits given."""
        tags = {'v1.0.0': 'A', 'v1.1.0-rc.1': 'R'}
        base = {('R', 'Q'), ('Q', 'D'), ('A', 'M'), ('M', 'Q')}
        return repo(tags, {}, ancestors=base, commits=commits).state()['action']

    def test_with_and_without_fixes(self):
        """main at the last of its fixes: its tag is left; not over a merge, nor on another commit."""
        made, fix = ('chore(release): v1.1.0', ['R']), ('fix: the rate', ['V'])
        self.assertEqual(self.action(M=made), 'tag')
        self.assertEqual(self.action(M=('fix: the notes', ['F']), F=fix, V=made), 'tag')
        self.assertEqual(self.action(M=('Merge x', ['F', 'X']), F=fix, V=made), 'stop')
        self.assertEqual(self.action(M=fix, V=('chore(release): v1.1.0', ['Z']), Z=('feat: z', ['R'])), 'stop')
        self.assertEqual(self.action(M=('fix: the rate', ['R'])), 'stop')


class TestPlan(unittest.TestCase):
    """The plan of a promotion: order, proof, maps, references and what stops it."""

    def plan(self, rows, pinned=None, graph=None):
        """The plan with every read replaced: rows is {path: (project, row fields)}."""
        repos = {}

        def make(root, path, project, role, remote, versions):
            """A RepoMain whose state is the row given."""
            found = repo({'v1.0.0': 'A', 'v1.0.0-rc.1': 'R0'}, {}, ancestors={('R0', 'A')})
            found.path, found.project, found.role = path, project, role
            found.state = lambda pin=None, f=found: f.make(**rows[path][1])
            repos[path] = found
            return found

        deps = {
            'closure': ['acme', 'billing-sdk'],
            'repos': [{'repo': p, 'depends_on': (graph or {}).get(p, {})} for p in rows],
            'joined': [{'project': 'billing-sdk', 'because': ['billing-api uses it']}],
        }
        order = {}
        for path, (project, _) in rows.items():
            order.setdefault(project, []).append(path)
        flow = mock.Mock(versions=VERSIONS)
        with (
            mock.patch.object(fpr.fd, 'analyze', return_value=deps),
            mock.patch.object(fpr.fpm, 'ordered', return_value=list(order.items())),
            mock.patch.object(fpr.gf, 'load_flow', return_value=flow),
            mock.patch.object(fpr, 'RepoMain', side_effect=make),
            mock.patch.object(fpr, 'pending', return_value=['projects/acme: a change not committed']),
            mock.patch.object(fpr, 'check_refs', return_value='package-lock.json') as refs,
        ):
            result = fpr.plan('/w', ['acme'], date='2026-12-05', pinned=pinned)
        return result, refs

    def test_rows_proof_and_maps(self):
        """The changed repos and a reused dependent are proven; maps cover the graph and a root repo's repos."""
        rows = {
            'projects/billing-sdk': (
                'billing-sdk',
                {'action': 'promote', 'why': 'w', 'rc': 'v1.1.0-rc.1', 'label': '1.1.0', 'tag': 'v1.1.0'},
            ),
            'projects/acme/billing-api': ('acme', {'action': 'reuse', 'why': 'w'}),
            'projects/acme/billing-web': ('acme', {'action': 'reuse', 'why': 'w'}),
            'projects/acme': ('acme', {'action': 'done', 'why': 'w'}),
            'projects/other': ('acme', {'action': 'stop', 'why': 'a way down'}),
        }
        graph = {'projects/acme/billing-api': {'projects/billing-sdk': ['package.json']}}
        result, refs = self.plan(rows, {'acme/nope': 'v1.0.0-rc.1'}, graph)
        by = {r['path']: r for r in result['rows']}
        self.assertEqual(by['projects/billing-sdk']['proof'], 'yes')
        self.assertEqual(by['projects/acme/billing-api']['proof'], 'yes')
        self.assertEqual(by['projects/acme/billing-web']['proof'], 'no')
        self.assertEqual(by['projects/billing-sdk']['lock'], 'package-lock.json')
        self.assertEqual(refs.call_count, 1)
        self.assertIn('projects/acme/billing-api=1.0.0-rc.1=1.0.0', by['projects/acme']['maps'])
        self.assertEqual(result['joined'], {'billing-sdk': ['billing-api uses it']})
        self.assertEqual(
            result['stop'],
            [
                'projects/acme: a change not committed',
                'projects/other: a way down',
                '--rc names projects/acme/nope, which is no repo of this promotion',
            ],
        )
        lines = fpr.readable(result)
        self.assertIn('joins: billing-sdk (billing-api uses it)', lines)
        self.assertIn('  projects/billing-sdk (joined): promote v1.1.0 from v1.1.0-rc.1: w', lines)
        self.assertIn('    lockfiles to regenerate (--lock <repo>=<command>): package-lock.json', lines)
        self.assertIn('stop: the promotion stops before anything changes:', lines)

    def test_depends_through_the_graph(self):
        """Directly, through another repo, never in a cycle forever."""
        graph = {'a': {'b': []}, 'b': {'c': []}, 'c': {'b': []}}
        self.assertTrue(fpr.depends(graph, 'a', {'c'}))
        self.assertFalse(fpr.depends(graph, 'a', {'z'}))

    def test_pending_and_check_refs(self):
        """The stops of both promotions, once each; the references of a candidate checked strictly."""
        with mock.patch.object(fpr.fp, 'build', side_effect=[{'stop': ['b', 'a']}, {'stop': ['a']}]):
            self.assertEqual(fpr.pending('/w', 'origin', ['acme']), ['a', 'b'])
        found = repo({}, {})
        found.make('promote', 'w', sha='R', maps='-')
        self.assertEqual(fpr.check_refs('/w', found, []), '-')
        found.make('promote', 'w', sha='R', maps='projects/billing-sdk=1.1.0-rc.2=1.1.0')
        files = {
            'package.json': '"@acme/billing-sdk": "1.1.0-rc.1"',
            'package-lock.json': '@acme/billing-sdk 1.1.0-rc.2',
        }
        stop = []
        with (
            mock.patch.object(frf, 'provided', return_value={'npm:@acme/billing-sdk'}),
            mock.patch.object(frf, 'repo_files', return_value=files),
        ):
            self.assertEqual(fpr.check_refs('/w', found, stop), 'package-lock.json')
        self.assertIn('projects/acme/billing-api: package.json:1 uses projects/billing-sdk 1.1.0-rc.1', stop[0])

    def test_deps_of_a_map(self):
        """Items ; separated, each with three parts."""
        with mock.patch.object(frf, 'provided', return_value={'npm:a'}):
            found = fpr.deps_of('/w', 'projects/a=1.0.0-rc.1=1.0.0;projects/a=1.1.0-rc.1=1.1.0;')
        self.assertEqual(found[0].labels, {'1.0.0-rc.1': '1.0.0', '1.1.0-rc.1': '1.1.0'})
        with self.assertRaises(fpr.Usage):
            fpr.deps_of('/w', 'projects/a=1.0.0-rc.1')


class TestTexts(unittest.TestCase):
    """The changelog of a cycle close, the Components table and the production versions table."""

    def test_close_takes_exactly_the_published_entries(self):
        """The candidate sections become [1.1.0] as published; a later fix goes back to Unreleased; the Components
        entry is dropped; a second close changes nothing."""
        closed = fpr.close_text(RC_LOG, PUBLISHED, '1.1.0')
        self.assertIn('## [1.1.0] - 2026-12-05\n\n### Added\n\n- Retries once.\n\n## [1.0.0]', closed)
        self.assertNotIn('1.1.0-rc', closed)
        self.assertNotIn('Components:', closed)
        unreleased = closed.split('## [1.1.0]')[0]
        self.assertIn('- Invoices by e-mail.', unreleased)
        self.assertIn('### Fixed\n\n- The total keeps its cents.', unreleased)
        self.assertEqual(fpr.close_text(closed, PUBLISHED, '1.1.0'), closed)
        exact = RC_LOG.replace('- The total keeps its cents.\n', '- Retries once.\n').replace(
            '- Retries once.\n- Comp', '- Comp'
        )
        self.assertNotIn(
            '### Fixed',
            fpr.close_text(
                exact, PUBLISHED.replace('- Retries once.', '- Retries once.\n- Retries once.'), '1.1.0'
            ).split('## [1.1.0]')[0],
        )

    def test_close_refuses_what_it_cannot_close(self):
        """No published final section, or no candidate section here."""
        with self.assertRaises(fpr.Refused):
            fpr.close_text(RC_LOG, RC_LOG, '1.1.0')
        with self.assertRaises(fpr.Refused):
            fpr.close_text(PUBLISHED.replace('## [1.1.0] - 2026-12-05', '## [1.2.0] - 2026-12-05'), PUBLISHED, '1.1.0')

    GROUPS = (
        '# Changelog\n\n## [Unreleased]\n\n### Git flow (minor)\n\n- Product: groups.\n\n#### Added\n\n- Groups.\n\n'
        '### Requests index (patch)\n\n#### Fixed\n\n- The index sorts.\n\n### Installer (minor)\n\n#### Changed\n\n'
        '- The installer asks once.\n\n## [0.1.0] - 2026-01-10\n\n### Added\n\n- First.\n'
    )

    def grouped(self):
        """(developer, published): a grouped cycle 0.2.0, 0.2.1, 0.3.0 on developer, made final on main."""
        rc, _ = fv.to_rc(self.GROUPS, '0.3.0-rc.1', '2026-12-09')
        published, _ = fv.to_final(rc, '0.3.0', '2026-12-20')
        return rc, published

    def test_close_of_a_grouped_cycle(self):
        """Every candidate section of the cycle becomes the published final sections; a second close changes
        nothing; the category form of one candidate is closed as before (BR-20)."""
        rc, published = self.grouped()
        later, _ = fv.add_group_entry(rc, 'Docs', 'patch', 'A guide.', 'Added')
        closed = fpr.close_text(later, published, '0.3.0')
        self.assertEqual(closed, later.split('## [0.3.0-rc.1]')[0] + published.split('## [Unreleased]\n\n')[1])
        self.assertNotIn('-rc.', closed)
        self.assertEqual(fpr.close_text(closed, published, '0.3.0'), closed)
        with self.assertRaises(fpr.Refused):
            fpr.close_text(self.GROUPS, published, '0.3.0')

    def test_the_numbered_sections_say_what_main_says(self):
        """The final sections a changelog update numbered on developer (one grouped, one plain), above the previous
        final, take from main the "Published within" line of the production: every released section equal in both; the
        work of developer stays in Unreleased; a cycle in groups, the same."""
        numbered = (
            '## [0.2.1] - 2026-12-08\n\n**Requests index**.\n\n### Fixed\n\n- The index sorts.\n\n'
            '## [0.2.0] - 2026-12-07\n\n### Added\n\n- Groups.\n\n'
            '## [0.1.0] - 2026-01-10\n\n### Added\n\n- First.\n'
        )
        head, work = '# Changelog\n\n## [Unreleased]\n\n', '### Added\n\n- Later work.\n\n'
        for title in ('', '**Installer**.\n\n'):
            cycle = f'## [0.3.0-rc.1] - 2026-12-09\n\n{title}### Added\n\n- The installer asks once.\n\n'
            published, _ = fv.to_final(head + cycle + numbered, '0.3.0', '2026-12-20', 'v', (), (0, 1, 0))
            self.assertEqual(published.count('Published within v0.3.0.'), 2)
            closed = fpr.close_text(head + work + cycle + numbered, published, '0.3.0')
            self.assertEqual(closed, published.replace(head, head + work))

    def test_what_was_not_published_goes_back_as_its_group(self):
        """An entry of a candidate section main lacks goes back to Unreleased: as the group of its section (title,
        size by its version) at the bottom, merged into a group of that title; into the categories of an Unreleased
        in category form."""
        rc, published = self.grouped()
        extra = rc.replace('- The index sorts.\n', '- The index sorts.\n- Only here.\n').replace(
            '- Groups.\n', '- Groups.\n- Also here.\n'
        )
        closed = fpr.close_text(extra, published, '0.3.0')
        self.assertEqual(
            closed.split('## [0.3.0]')[0],
            '# Changelog\n\n## [Unreleased]\n\n### Git flow (minor)\n\n#### Added\n\n- Also here.\n\n'
            '### Requests index (patch)\n\n#### Fixed\n\n- Only here.\n\n',
        )
        self.assertEqual(fv.check_text(closed, groups=True), [])
        mine, _ = fv.add_group_entry(extra, 'Requests index', 'patch', 'New.', 'Added')
        mine, _ = fv.add_group_entry(mine, 'Docs', 'minor', 'A guide.')
        closed = fpr.close_text(mine, published, '0.3.0')
        self.assertEqual(
            closed.split('## [0.3.0]')[0],
            '# Changelog\n\n## [Unreleased]\n\n### Docs (minor)\n\n- A guide.\n\n### Requests index (patch)\n\n'
            '#### Added\n\n- New.\n\n#### Fixed\n\n- Only here.\n\n'
            '### Git flow (minor)\n\n#### Added\n\n- Also here.\n\n',
        )
        patch, _ = fv.add_group_entry(extra, 'Git flow', 'patch', 'Later.', 'Fixed')
        closed = fpr.close_text(patch, published, '0.3.0')
        self.assertIn('### Git flow (minor)', closed.split('## [0.3.0]')[0])
        self.assertNotIn('### Git flow (patch)', closed)
        categories = extra.replace('## [Unreleased]\n', '## [Unreleased]\n\n### Fixed\n\n- Mine.\n', 1)
        closed = fpr.close_text(categories, published, '0.3.0')
        self.assertIn(
            '## [Unreleased]\n\n### Added\n\n- Also here.\n\n### Fixed\n\n- Mine.\n- Only here.\n\n## [0.3.0]', closed
        )

    def test_components_made_final(self):
        """The table and the entry; a final kept; a candidate no final comes from stops; no section: nothing."""
        text = (
            '# Changelog\n\n## [Unreleased]\n\n## [1.1.0] - 2026-12-05\n\n### Changed\n\n'
            '- Components: billing-api 1.1.0-rc.2.\n\n### Components\n\n| Repository | Version | Changelog |\n'
            '| --- | --- | --- |\n| billing-api | 1.1.0-rc.2 | [changelog](billing-api/CHANGELOG.md) |\n'
            '| billing-web | 2.0.0 | [changelog](billing-web/CHANGELOG.md) |\n'
        )
        maps = {'billing-api': {'1.1.0-rc.2': '1.1.0'}}
        new, rows = fpr.components_final(text, '1.1.0', maps)
        self.assertIn('| billing-api | 1.1.0 | [changelog]', new)
        self.assertIn('- Components: billing-api 1.1.0.', new)
        self.assertEqual(rows, [('billing-api', '1.1.0'), ('billing-web', '2.0.0')])
        self.assertEqual(fpr.components_final(text, '9.9.9', maps), (text, []))
        with self.assertRaises(fpr.Refused):
            fpr.components_final(text, '1.1.0', {})

    def test_components_made_final_keep_one_entry(self):
        """e2e of git-flow: a final section that still holds the entry of an earlier candidate keeps only the newest."""
        text = (
            '# Changelog\n\n## [Unreleased]\n\n## [0.2.0] - 2026-12-06\n\n### Changed\n\n'
            '- Components: billing-api 0.2.0-rc.2, billing-web 0.1.0.\n'
            '- Components: billing-api 0.2.0-rc.1, billing-web 0.1.0.\n\n### Components\n\n'
            '| Repository | Version | Changes |\n| --- | --- | --- |\n'
            '| billing-api | 0.2.0-rc.2 | [changelog](billing-api/CHANGELOG.md) |\n'
        )
        new, _ = fpr.components_final(text, '0.2.0', {'billing-api': {'0.2.0-rc.2': '0.2.0'}})
        self.assertEqual(new.count('- Components: '), 1, new)
        self.assertIn('- Components: billing-api 0.2.0, billing-web 0.1.0.\n\n### Components', new)

    def test_the_production_versions_table(self):
        """Added at the end, replaced in place, a date kept for an unchanged version, CRLF kept, copied."""
        added = fpr.production_table('# acme\n\nThe billing.\n', [('billing-api', '1.1.0', '2026-12-05')])
        self.assertEqual(
            added,
            '# acme\n\nThe billing.\n\n## Production versions\n\n| Repository | Version | Date |\n| --- | --- | --- |\n'
            '| billing-api | 1.1.0 | 2026-12-05 |\n',
        )
        more = added + '\n## License\n\nMIT.\n'
        rows = fpr.dated_rows(more, [('billing-api', '1.1.0'), ('billing-web', '2.0.0')], '2026-12-09')
        self.assertEqual(rows, [('billing-api', '1.1.0', '2026-12-05'), ('billing-web', '2.0.0', '2026-12-09')])
        replaced = fpr.production_table(more, rows)
        self.assertIn('| billing-web | 2.0.0 | 2026-12-09 |\n\n## License', replaced)
        self.assertEqual(replaced.count('## Production versions'), 1)
        self.assertTrue(fpr.production_table('# a\r\n', []).endswith('| --- | --- | --- |\r\n'))
        self.assertEqual(fpr.production_table(None, []).splitlines()[0], '## Production versions')
        self.assertEqual(fpr.dated_rows(None, [('a', '1.0.0')], 'd'), [('a', '1.0.0', 'd')])
        self.assertEqual(fpr.copied_table('# x\n', None), '# x\n')
        self.assertIn('| billing-web | 2.0.0 | 2026-12-09 |', fpr.copied_table('# x\n', replaced))


class FakeGit:
    """gf.Git on files in memory: {repo: {rev: {path: text}}}; a rev it does not know fails like git."""

    REPOS = {}
    TAGS = {}

    def __init__(self, repo):
        """Keeps the revisions of the repo, and its tags ({repo: {'*': every tag, rev: the tags rev holds}})."""
        self.repo, self.revs = repo, self.REPOS[repo]

    def read(self, *args):
        """ls-tree -r -z --name-only <rev>."""
        return '\0'.join(self.revs[args[-1]]) + '\0'

    def run(self, *args):
        """cat-file blob <rev>:<path>; tag --list [--merged <rev>] from TAGS (none: no tag)."""
        if 'tag' in args:
            tags = self.TAGS.get(self.repo, {})
            found = tags.get(args[-1] if '--merged' in args else '*')
            return (128, '') if found is None and tags else (0, '\n'.join(found or []))
        rev, _, path = args[-1].partition(':')
        text = self.revs.get(rev, {}).get(path)
        return (128, '') if text is None else (0, text)


COMPONENTS = (
    '### Components\n\n| Repository | Version | Changelog |\n| --- | --- | --- |\n'
    '| billing-api | 1.1.0-rc.1 | [changelog](billing-api/CHANGELOG.md) |\n\n'
)


class TestFiles(unittest.TestCase):
    """The files of the version commit and of a cycle close, on repos in memory, and the command line."""

    def setUp(self):
        """projects/acme (a root repo) and projects/acme/billing-api, each at its candidate (rc) and its final."""
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.root = f'{self.tmp}/projects/acme'
        self.api = f'{self.root}/billing-api'
        root_log = RC_LOG.replace('## [1.1.0-rc.1]', COMPONENTS + '## [1.1.0-rc.1]')
        published = '# acme\n\n## Production versions\n\n| Repository | Version | Date |\n| --- | --- | --- |\n'
        published += '| billing-api | 1.1.0 | 2026-12-05 |\n'
        FakeGit.REPOS = {
            self.api: {
                'rc': {'CHANGELOG.md': RC_LOG, 'package.json': '{"@acme/billing-sdk": "1.1.0-rc.2"}\n'},
                'old': {'CHANGELOG.md': RC_LOG, 'package.json': '{"@acme/billing-sdk": "1.1.0-rc.1"}\n'},
                'none': {'package.json': '{}\n'},
            },
            self.root: {
                'rc': {'CHANGELOG.md': root_log, 'README.md': '# acme\n'},
                'final': {'CHANGELOG.md': PUBLISHED, 'README.md': published},
                'qa': {'CHANGELOG.md': RC_LOG, 'README.md': '# acme\n'},
            },
        }
        for patch in (
            mock.patch.object(fpr.gf, 'Git', FakeGit),
            mock.patch.object(frf, 'provided', return_value={'npm:@acme/billing-sdk'}),
        ):
            patch.start()
            self.addCleanup(patch.stop)

    def files(self, repo, rev, *extra):
        """Runs files into a fresh out folder; returns (code, stdout, stderr, out folder)."""
        out = tempfile.mkdtemp(dir=self.tmp)
        spec = (
            'projects/billing-sdk=1.1.0-rc.2=1.1.0'
            if repo == self.api
            else 'projects/acme/billing-api=1.1.0-rc.1=1.1.0'
        )
        argv = ['files', '--root', self.tmp, '--repo', repo, '--rev', rev, '--version', '1.1.0', '--out', out]
        return (*run(*argv, *extra, '--map', spec), out)

    def test_the_version_commit_of_a_repo(self):
        """CHANGELOG made final and the reference to the SDK made final."""
        code, out, err, folder = self.files(self.api, 'rc', '--mode', 'final', '--date', '2026-12-05')
        self.assertEqual((code, err), (0, ''))
        self.assertEqual(out.splitlines(), ['file\tCHANGELOG.md', 'file\tpackage.json'])
        self.assertIn('## [1.1.0] - 2026-12-05', Path(folder, 'CHANGELOG.md').read_text(encoding='utf-8'))
        self.assertEqual(Path(folder, 'package.json').read_text(encoding='utf-8'), '{"@acme/billing-sdk": "1.1.0"}\n')

    def test_the_version_commit_of_a_root_repo_and_its_close(self):
        """Its Components table and README table; the close copies the published table."""
        code, out, _, folder = self.files(self.root, 'rc', '--mode', 'final', '--date', '2026-12-05')
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines(), ['file\tCHANGELOG.md', 'file\tREADME.md'])
        self.assertIn('| billing-api | 1.1.0 | 2026-12-05 |', Path(folder, 'README.md').read_text(encoding='utf-8'))
        code, out, err, folder = self.files(self.root, 'qa', '--mode', 'close', '--published', 'final')
        self.assertEqual((code, err), (0, ''))
        self.assertEqual(out.splitlines(), ['file\tCHANGELOG.md', 'file\tREADME.md'])
        self.assertIn('| billing-api | 1.1.0 | 2026-12-05 |', Path(folder, 'README.md').read_text(encoding='utf-8'))

    def test_a_cycle_whose_versions_a_fix_took(self):
        """AC-9: released at the cycle's highest version, its section naming the candidates it replaces; a git that
        fails to list the tags refuses."""
        names = ['v1.0.0', 'v1.0.1-rc.1', 'v1.0.1-rc.2', 'v1.0.1', 'v1.1.0-rc.1', 'v1.1.0-rc.2']
        FakeGit.TAGS = {
            self.api: {
                '*': names,
                'rc': names,
                'refs/tags/v1.0.0': ['v1.0.0'],
                'refs/tags/v1.0.1': ['v1.0.0', 'v1.0.1'],
            }
        }
        self.addCleanup(setattr, FakeGit, 'TAGS', {})
        code, _, err, folder = self.files(self.api, 'rc', '--mode', 'final', '--date', '2026-12-05')
        self.assertEqual((code, err), (0, ''))
        self.assertIn('## [1.1.0] - 2026-12-05\n\nReleased as v1.1.0: the candidates 1.0.1-rc.1 to 1.0.1-rc.2.\n',
                      Path(folder, 'CHANGELOG.md').read_text(encoding='utf-8'))  # fmt: skip
        FakeGit.TAGS = {self.api: {'*': names}}
        code, _, err, _ = self.files(self.api, 'rc', '--mode', 'final', '--date', '2026-12-05')
        self.assertEqual(code, 1)
        self.assertIn('git tag --list failed', err)

    def test_what_the_files_refuse(self):
        """A mode, a missing date or published commit, a reference the flow cannot update, no changelog."""
        self.assertEqual(self.files(self.api, 'rc', '--mode', 'other')[0], 2)
        self.assertEqual(self.files(self.api, 'rc', '--mode', 'final')[0], 2)
        self.assertEqual(self.files(self.api, 'rc', '--mode', 'close')[0], 2)
        code, _, err, _ = self.files(self.api, 'old', '--mode', 'final', '--date', '2026-12-05')
        self.assertEqual(code, 1)
        self.assertIn('a candidate no final version comes from', err)
        code, _, err, _ = self.files(self.api, 'none', '--mode', 'final', '--date', '2026-12-05')
        self.assertEqual((code, err.strip()), (1, 'refused: no CHANGELOG.md on none of projects/acme/billing-api'))

    def test_lockcheck_and_the_command_line(self):
        """A lockfile with a candidate fails; --help; no argument; a plan with no project, a bad --rc or date."""
        Path(self.tmp, 'package-lock.json').write_text('@acme/billing-sdk 1.1.0-rc.2\n', encoding='utf-8')
        argv = ['lockcheck', '--root', self.tmp, '--dir', self.tmp, '--map', 'projects/billing-sdk=1.1.0-rc.2=1.1.0']
        self.assertEqual(run(*argv, 'package-lock.json')[0], 1)
        self.assertEqual(run(*argv, 'package.json')[0], 0)
        self.assertEqual(run('--help')[0], 0)
        self.assertEqual(run()[0], 2)
        self.assertEqual(run('plan')[0], 2)
        self.assertEqual(run('plan', '--rc', 'acme', 'acme')[0], 2)
        self.assertEqual(run('plan', '--date', '2026-13-01', 'acme')[0], 2)

    def test_a_repo_is_read_from_its_branches(self):
        """RepoMain reads the format and the three permanent branches (the remote's first)."""
        reader = mock.Mock(tags=mock.Mock(return_value=['v1.0.0']))
        tips = {'developer': ('origin', 'D'), 'qa': ('origin', 'Q'), 'main': None}
        with (
            mock.patch.object(fpr.fp, 'ProjectReader', return_value=reader),
            mock.patch.object(fpr.gf, 'permanent_tip', side_effect=lambda r, remote, name: tips[name]),
        ):
            found = REPO_MAIN('/w', 'projects/acme', 'acme', 'selected', 'origin', VERSIONS)
        self.assertEqual((found.dev, found.qa, found.main, found.repo), ('D', 'Q', None, '/w/projects/acme'))
        self.assertEqual(found.state()['why'], 'no main (the repo has not adopted the git flow)')


@unittest.skipUnless(shutil.which('git') and COMPONENT_SCRIPTS.is_dir(), 'git and the components beside workspace/')
class TestCloseWithFixes(unittest.TestCase):
    """The cycle close of a production fixed inside its promotion, by the real close program of the product
    (components/scripts/aiwp-cmds/aiwp-version.sh, which runs this script) and the component publication."""

    def git(self, *words):
        """A git call in the repository that must pass; returns its output."""
        who = ['-c', 'user.name=Test', '-c', 'user.email=test@example.com']
        done = subprocess.run(['git', *who, '-C', self.repo, *words], capture_output=True, text=True, check=False)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout.strip()

    def commit(self, message, **files):
        """Writes files (their dots as _) and commits; returns the commit."""
        for name, text in files.items():
            Path(self.repo, name.replace('_', '.')).write_text(text, encoding='utf-8')
        self.git('add', '-A')
        self.git('commit', '-qm', message)
        return self.git('rev-parse', 'HEAD')

    def test_qa_and_developer_take_the_code_and_the_entry(self):
        """qa and developer went on after the candidate: both get the code of the fix, the final section with its
        entry, and keep their own work and entries."""
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        root = Path(holder.name).resolve()
        self.repo = str(root / 'projects' / 'acme' / 'billing-api')
        Path(self.repo).mkdir(parents=True)
        self.git('init', '-q', '-b', 'main')
        old = self.commit('feat: rates', rates_txt='rate=1\n', CHANGELOG_md='# Changelog\n\n## [Unreleased]\n')
        log = '# Changelog\n\n## [Unreleased]\n{}\n## [1.1.0{}] - 2026-12-01\n\n### Added\n\n- Rates.\n'
        candidate = self.commit('chore(release): v1.1.0-rc.1', rates_txt='rate=2\n',
                                CHANGELOG_md=log.format('', '-rc.1'))  # fmt: skip
        self.git('tag', 'v1.1.0-rc.1')
        self.commit('chore(release): v1.1.0', CHANGELOG_md=log.format('', ''))
        final = self.commit('fix: the rate', rates_txt='rate=3\n',
                            CHANGELOG_md=log.format('', '') + '\n### Fixed\n\n- The rate is rounded.\n')  # fmt: skip
        self.git('switch', '-q', '--detach', candidate)
        entry = '\n### Added\n\n- Later work.\n'
        qa = self.commit('feat: later', later_txt='l\n', CHANGELOG_md=log.format(entry, '-rc.1'))
        developer = self.commit('feat: more', more_txt='m\n')
        here = COMPONENT_SCRIPTS / 'aiwp-cmds' / 'aiwp-version.sh'
        words = ['bash', here, '--root', root, '--remote', 'origin', '--repos-base', 'projects', '--release-tests',
                 root / 'tests', '--release-plan', SCRIPTS / 'flow-promote.py', '--production',
                 SCRIPTS / 'flow-production.py', '--projects', SCRIPTS / 'flow-projects.py', '--git-flow',
                 SCRIPTS / 'git-flow.py', '--projects-lib', SCRIPTS / 'lib' / 'projects.sh', 'close']  # fmt: skip
        program = root / 'close.sh'
        program.write_text(f'#!/bin/sh\nexec {" ".join(map(str, words))} "$1" "$2" "$3" 1.1.0 2026-12-05 -\n')
        program.chmod(0o755)
        with mock.patch.object(sys, 'path', [str(COMPONENT_SCRIPTS), *sys.path]):
            close = importlib.import_module('publication.close')
        flow = {'branches': ['developer', 'qa', 'main'], 'changelog': 'CHANGELOG.md', 'tags': {}}
        tips = {'developer': developer, 'qa': qa, 'main': final}
        names = {f'GIT_{who}_{what}': value for who in ('AUTHOR', 'COMMITTER')
                 for what, value in (('NAME', 'Test'), ('EMAIL', 'test@example.com'))}  # fmt: skip
        args = types.SimpleNamespace(repo=self.repo, ref=final, close_program=str(program), timeout=60)
        with mock.patch.dict('os.environ', names):
            moves, conflicts = close.close_moves(args, flow, dict(tips, main=old), tips, final, None)
        self.assertEqual((conflicts, [move[0] for move in moves]), ([], ['qa', 'developer']))
        for _name, tip, new, _how in moves:
            self.assertEqual(self.git('show', f'{new}:rates.txt'), 'rate=3')
            self.assertEqual(self.git('show', f'{new}:later.txt'), 'l')
            text = self.git('show', f'{new}:CHANGELOG.md')
            self.assertIn('## [1.1.0] - 2026-12-01', text)
            self.assertIn('- The rate is rounded.', text)
            self.assertIn('- Later work.', text)
            self.assertEqual(self.git('rev-parse', f'{new}^1'), tip)


class TestPlanCommand(unittest.TestCase):
    """The plan printed for a person and for a script."""

    def test_readable_and_tsv(self):
        """Readable lines, or the rows tab separated with the stops on stderr; exit 1 when it stops."""
        row = dict.fromkeys(fpr.KEYS, '-')
        row.update(
            path='projects/acme',
            project='acme',
            role='selected',
            action='join',
            tag='v1.1.0',
            rc='v1.1.0-rc.1',
            sha='R' * 40,
            main='M' * 40,
            proof='yes',
            maps='m',
            why='first',
        )
        result = {'date': '2026-12-05', 'selected': ['acme'], 'joined': {}, 'rows': [row], 'stop': []}
        with mock.patch.object(fpr, 'plan', return_value=result) as made:
            code, out, _ = run('plan', '--rc', 'acme=v1.1.0-rc.1', '--date', '2026-12-05', 'acme')
            self.assertEqual(code, 0)
            self.assertEqual(made.call_args[0][4], {'acme': 'v1.1.0-rc.1'})
            self.assertIn(
                f'  projects/acme (selected): join, then promote v1.1.0 from v1.1.0-rc.1 at {"R" * 12}: first', out
            )
            self.assertIn('    references made final: m', out)
            since, to = 'M' * 12, 'R' * 12
            self.assertIn(
                f'    difference: main {since}..{to} (git -C projects/acme diff --stat {since} {to}): '
                'the plan of the proof reads it; its documents get the document proof (scripts/flow-docs.py)',
                out,
            )
            result['stop'] = ['x']
            code, out, err = run('plan', '--tsv', 'acme')
        self.assertEqual(code, 1)
        self.assertEqual(out.split('\t')[3], 'join')
        self.assertEqual(err, 'stop: x\n')


if __name__ == '__main__':
    unittest.main()
