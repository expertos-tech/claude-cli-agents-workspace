"""Unit tests of scripts/flow-projects.py, in-process so the coverage gate measures them.

The layout of projects/ is built on disk (a .git folder or file marks a repo); the reads of each repo come from an
in-memory reader (FakeReader), so the rules are measured where git is not installed. The class that reads a real
repo, and AC-16 end to end, run on throwaway repos with bare remotes when git is on the machine. Names are invented
(acme, billing-api, globex, initech).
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
SPEC = importlib.util.spec_from_file_location('flow_projects', SCRIPTS / 'flow-projects.py')
fp = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(fp)

CHANGELOG = '# Changelog\n\n## [Unreleased]\n\n### Added\n\n- Invoices.\n- Export.\n\n### Fixed\n\n- Totals.\n'


def make_reader(root, states):
    """A reader class whose repos answer from states: {repo path: dict of tags, refs, counts, files, changes, head,
    broken}."""

    class FakeReader:
        """The reads of ProjectReader for one repo."""

        def __init__(self, repo):
            """Finds the state of the repo; a broken one is not a git repository."""
            self.repo = repo
            self.state = states.get(os.path.relpath(repo, root).replace(os.sep, '/'), {})
            if self.state.get('broken'):
                raise fp.Usage(f'--repo is not a git repository: {repo}')

        def tags(self):
            """The tags given."""
            return sorted(self.state.get('tags', []))

        def commit(self, rev):
            """The sha of a ref given."""
            return self.state.get('refs', {}).get(rev)

        def count(self, tip, exclude=None, paths=()):
            """The count given for (tip, exclude), 0 by default."""
            return self.state.get('counts', {}).get((tip, exclude), 0)

        def head_branch(self):
            """The branch given, developer by default."""
            return self.state.get('head', 'developer')

        def show(self, ref, path):
            """A file given for (ref, path)."""
            return self.state.get('files', {}).get((ref, path))

        def changes(self):
            """The changes given."""
            return list(self.state.get('changes', []))

    return FakeReader


def adopted(ahead=0, tags=('v1.0.0',), changelog=CHANGELOG, **extra):
    """The state of a repo with developer, qa and main on origin, developer ahead of qa by ahead commits."""
    refs = {f'refs/remotes/origin/{b}': f'{b}-sha' for b in ('developer', 'qa', 'main')}
    refs['refs/heads/developer'] = 'developer-sha'
    state = {
        'tags': list(tags),
        'refs': refs,
        'counts': {('developer-sha', 'qa-sha'): ahead, ('qa-sha', 'main-sha'): 0},
        'files': {('refs/remotes/origin/developer', 'CHANGELOG.md'): changelog} if changelog is not None else {},
    }
    state.update(extra)
    return state


class Workspace(unittest.TestCase):
    """A throwaway workspace root with projects/."""

    def setUp(self):
        """An empty projects/."""
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        os.makedirs(os.path.join(self.root, 'projects'))

    def repo(self, path, git_file=False):
        """Marks projects/<path> as a repo (a .git folder, or a .git file)."""
        folder = os.path.join(self.root, 'projects', path)
        os.makedirs(folder, exist_ok=True)
        if git_file:
            Path(folder, '.git').write_text('gitdir: elsewhere\n', encoding='utf-8')
        else:
            os.makedirs(os.path.join(folder, '.git'), exist_ok=True)
        return folder

    def run_main(self, states, *argv):
        """Runs main on the root with the fake reader; returns (exit code, stdout, stderr)."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = fp.main(['--root', self.root, *argv], make_reader(self.root, states))
        return code, out.getvalue(), err.getvalue()


class TestLayout(Workspace):
    """The repos of projects/ and the names (BR-37)."""

    def test_repos_at_any_depth_as_lib_projects_finds_them(self):
        """Nested repos and .git files are listed; hidden folders, node_modules and the inside of a link are not."""
        self.repo('acme')
        self.repo('acme/billing-api')
        self.repo('acme/billing-api/libs/core', git_file=True)
        self.repo('acme/node_modules/dep')
        self.repo('acme/.cache/hidden')
        os.makedirs(os.path.join(self.root, 'projects', 'plain', 'docs'))
        self.repo('plain/billing-web')
        os.symlink(os.path.join(self.root, 'projects', 'acme'), os.path.join(self.root, 'projects', 'linked'))
        os.symlink(os.path.join(self.root, 'projects', 'plain'), os.path.join(self.root, 'projects', 'folder-link'))
        self.assertEqual(
            fp.find_repos(self.root),
            [
                'projects/acme',
                'projects/acme/billing-api',
                'projects/acme/billing-api/libs/core',
                'projects/linked',
                'projects/plain/billing-web',
            ],
        )

    def test_projects_itself_and_a_missing_folder(self):
        """projects/ as a repo is not a repo of it; no projects/: nothing."""
        os.makedirs(os.path.join(self.root, 'projects', '.git'))
        self.assertEqual(fp.find_repos(self.root), [])
        self.assertEqual(fp.find_repos(os.path.join(self.root, 'none')), [])

    def test_project_work_name_and_repo_of(self):
        """<project> is the top folder; the work name turns / into -; a path belongs to the nearest repo."""
        self.assertEqual(fp.project_of('projects/acme/billing-api'), 'acme')
        self.assertEqual(fp.work_name('projects/acme/billing-api'), 'acme-billing-api')
        repos = ['projects/acme', 'projects/acme/billing-api']
        self.assertEqual(fp.repo_of('projects/acme/billing-api/src', repos), 'projects/acme/billing-api')
        self.assertEqual(fp.repo_of('projects/acme/docs', repos), 'projects/acme')
        self.assertIsNone(fp.repo_of('projects/acmex', repos))

    def test_two_repos_with_one_work_name_stop_the_listing(self):
        """W-5: projects/acme/svc/a-b and projects/acme/svc-a/b are both acme-svc-a-b: exit 1 naming both; a
        listing of another project is not stopped."""
        self.repo('acme/svc/a-b')
        self.repo('acme/svc-a/b')
        self.repo('globex')
        code, out, err = self.run_main({'projects/globex': adopted(1)})
        self.assertEqual((code, out), (1, ''))
        self.assertIn(
            'refused: two repos get the same work name: acme-svc-a-b (projects/acme/svc-a/b, projects/acme/svc/a-b)',
            err,
        )
        self.assertEqual(self.run_main({'projects/globex': adopted(1)}, 'globex')[0], 0)

    def test_status_lines(self):
        """A rename keeps one line, a nested repo's folder is not a change, the lines are sorted."""
        self.repo('acme/billing-api')
        out = ' M z.txt\0R  new.txt\0old.txt\0?? billing-api/\0?? notes/\0\0'
        self.assertEqual(
            fp.parse_status(out, os.path.join(self.root, 'projects', 'acme')), [' M z.txt', '?? notes/', 'R  new.txt']
        )


class TestListing(Workspace):
    """What there is to promote and the pending work (BR-36, BR-37, AC-16)."""

    def setUp(self):
        """acme (a root repo with billing-api inside), globex and initech; a plain folder is no project."""
        super().setUp()
        for path in ('acme', 'acme/billing-api', 'globex', 'initech'):
            self.repo(path)
        os.makedirs(os.path.join(self.root, 'projects', 'loose'))
        self.states = {
            'projects/acme': adopted(2),
            'projects/acme/billing-api': adopted(0, tags=('v0.4.0', 'v0.5.0-rc.1')),
            'projects/globex': adopted(1, tags=('release-2.0.0',), changelog=None),
            'projects/initech': adopted(0),
        }

    def test_ac16_two_projects_to_promote_and_one_left_out(self):
        """AC-16: acme and globex with their repos and versions; initech named as left out."""
        listing = fp.build(self.root, 'qa', 'origin', (), make_reader(self.root, self.states))
        self.assertEqual([p['project'] for p in listing['projects']], ['acme', 'globex'])
        self.assertEqual(
            [(p['project'], p['why']) for p in listing['left_out']], [('initech', 'qa already holds developer')]
        )
        acme = listing['projects'][0]
        self.assertTrue(acme['root_repo'])
        self.assertTrue(listing['projects'][1]['repos'][0]['root'])
        api = acme['repos'][1]
        self.assertEqual(
            (api['path'], api['work_name'], api['to_promote']), ('projects/acme/billing-api', 'acme-billing-api', 0)
        )
        self.assertEqual(api['versions']['last_candidate'], 'v0.5.0-rc.1')
        self.assertEqual(acme['repos'][0]['unreleased'], {'Added': 2, 'Fixed': 1})
        self.assertEqual(listing['stop'], [])
        code, out, _ = self.run_main(self.states)
        self.assertEqual(code, 0)
        self.assertIn(
            'to promote: 2 project(s)\n  acme (root repo)\n    projects/acme: 2 commit(s) to promote; final v1.0.0', out
        )
        self.assertIn(
            '    projects/globex: 1 commit(s) to promote; final release-2.0.0, candidate - (release-X.Y.Z-rc.N); '
            'Unreleased: no CHANGELOG.md',
            out,
        )
        self.assertIn('left out: 1 project(s)\n  initech: qa already holds developer', out)
        self.assertNotIn('loose', out)

    def test_ac16_a_change_not_committed_stops_a_selected_project(self):
        """AC-16: nothing moves; the message names the project and the change."""
        self.states['projects/acme/billing-api']['changes'] = [' M src/app.py']
        code, out, _ = self.run_main(self.states, 'acme')
        self.assertEqual(code, 1)
        self.assertIn('stop: the promotion stops before anything changes', out)
        self.assertIn('  acme: projects/acme/billing-api: change not committed:  M src/app.py', out)
        self.assertNotIn('globex', out)
        code, out, _ = self.run_main(self.states)
        self.assertEqual(code, 0)
        self.assertIn('pending work on developer:\n  acme: projects/acme/billing-api: change not committed', out)

    def test_ac16_the_same_output_twice(self):
        """AC-16: the same projects/ gives the same bytes, readable and JSON."""
        self.assertEqual(self.run_main(self.states), self.run_main(self.states))
        self.assertEqual(self.run_main(self.states, '--json'), self.run_main(self.states, '--json'))

    def test_commits_not_pushed_and_a_branch_never_pushed(self):
        """Local commits of developer not on origin, and a developer with no remote-tracking ref, are pending."""
        self.states['projects/globex']['refs']['refs/heads/developer'] = 'local-sha'
        self.states['projects/globex']['counts'][('local-sha', 'developer-sha')] = 3
        del self.states['projects/initech']['refs']['refs/remotes/origin/developer']
        listing = fp.build(self.root, 'qa', 'origin', ('globex', 'initech'), make_reader(self.root, self.states))
        self.assertEqual(
            listing['stop'],
            [
                'globex: projects/globex: 3 commit(s) of developer not on origin/developer',
                'initech: projects/initech: developer is not on origin: never pushed',
            ],
        )
        self.assertEqual(
            fp.pending_of(
                make_reader(self.root, self.states)(os.path.join(self.root, 'projects/globex')), '', 'developer', 'x'
            ),
            ['developer is not on a remote: never pushed'],
        )

    def test_the_stop_list_is_sorted_across_promoted_and_left_out_projects(self):
        """acme is left out and globex is promoted, both with pending work: acme comes first."""
        self.states['projects/acme'] = adopted(0, changes=['?? b.txt'])
        self.states['projects/globex']['changes'] = ['?? a.txt']
        listing = fp.build(self.root, 'qa', 'origin', ('globex', 'acme'), make_reader(self.root, self.states))
        self.assertEqual(
            ([p['project'] for p in listing['projects']], listing['left_out'][0]['project']), (['globex'], 'acme')
        )
        self.assertEqual(
            listing['stop'],
            [
                'acme: projects/acme: change not committed: ?? b.txt',
                'globex: projects/globex: change not committed: ?? a.txt',
            ],
        )

    def test_a_change_on_another_branch_is_not_pending_on_the_source(self):
        """The checkout is on a work branch: its change is not the source's."""
        self.states['projects/initech'].update(head='feat/login', changes=[' M a'])
        listing = fp.build(self.root, 'qa', 'origin', ('initech',), make_reader(self.root, self.states))
        self.assertEqual(listing['stop'], [])
        self.assertEqual(listing['left_out'][0]['repos'][0]['checkout'], 'feat/login')

    def test_reasons_a_repo_has_nothing_to_promote(self):
        """No qa (not adopted), no developer, unreadable; a detached checkout is named."""
        del self.states['projects/initech']['refs']['refs/remotes/origin/qa']
        self.states['projects/initech']['head'] = None
        self.states['projects/globex'] = {'refs': {}}
        self.states['projects/acme/billing-api'] = {'broken': True}
        listing = fp.build(self.root, 'qa', 'origin', (), make_reader(self.root, self.states))
        reasons = {p['project']: p['why'] for p in listing['left_out']}
        self.assertEqual(reasons['initech'], 'no qa (the repo has not adopted the flow)')
        self.assertEqual(reasons['globex'], 'no developer')
        self.assertEqual(listing['left_out'][1]['repos'][0]['checkout'], 'detached')
        acme = listing['projects'][0]
        self.assertTrue(
            acme['pending'][0].startswith('projects/acme/billing-api: unreadable: --repo is not a git repository')
        )
        code, out, _ = self.run_main(self.states)
        self.assertIn('    projects/acme/billing-api: --repo is not a git repository', out)

    def test_promotion_to_main(self):
        """--to main reads qa against main."""
        self.states['projects/initech']['counts'][('qa-sha', 'main-sha')] = 4
        code, out, _ = self.run_main(self.states, '--to', 'main', '--json')
        self.assertEqual(code, 0)
        self.assertIn('"source": "qa"', out)
        self.assertIn('"to_promote": 4', out)

    def test_usage_and_unknown_projects(self):
        """--help, a bad --root or --to, a project not in projects/."""
        code, out, _ = self.run_main({}, '--help')
        self.assertEqual(code, 0)
        self.assertIn('Usage: python3 -I scripts/flow-projects.py', out)
        self.assertIn('the caller fetches tags first: git fetch --tags', out)
        self.assertEqual(self.run_main({}, '--to', 'prod')[0], 2)
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            self.assertEqual(fp.main(['--root', os.path.join(self.root, 'none')]), 2)
        code, _, err = self.run_main(self.states, 'acme', 'nope')
        self.assertEqual(code, 1)
        self.assertIn('not a project of projects/: nope (projects: acme, globex, initech)', err)


@unittest.skipUnless(shutil.which('git'), 'needs git')
class TestRealGit(Workspace):
    """AC-16 on throwaway repos with bare remotes, and the reads of ProjectReader."""

    def setUp(self):
        """acme (root repo, billing-api inside it, ignored), globex and initech, each with developer, qa and main."""
        super().setUp()
        env = {'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_CONFIG_NOSYSTEM': '1', 'GIT_AUTHOR_NAME': 't'}
        env.update(
            {'GIT_AUTHOR_EMAIL': 't@example.com', 'GIT_COMMITTER_NAME': 't', 'GIT_COMMITTER_EMAIL': 't@example.com'}
        )
        patcher = mock.patch.dict(os.environ, env)
        patcher.start()
        self.addCleanup(patcher.stop)
        for path in ('acme', 'acme/billing-api', 'globex', 'initech'):
            self.make(path)
        self.write('acme', '.gitignore', 'billing-api/\n')
        self.commit('acme', 'ignore the nested repo')
        self.commit('globex', 'work')
        for path in ('acme', 'globex'):
            self.git(path, 'push', '-q', 'origin', 'developer')

    def git(self, path, *args):
        """Runs git in projects/<path>; returns its stdout."""
        done = subprocess.run(
            ['git', *args], cwd=os.path.join(self.root, 'projects', path), check=True, capture_output=True, text=True
        )
        return done.stdout

    def write(self, path, name, text):
        """Writes a file of projects/<path>."""
        Path(self.root, 'projects', path, name).write_text(text, encoding='utf-8')

    def commit(self, path, message):
        """Commits everything of projects/<path>."""
        self.git(path, 'add', '-A')
        self.git(path, 'commit', '-q', '--allow-empty', '-m', message)

    def make(self, path):
        """A repo with a changelog, tagged v1.0.0, developer, qa and main pushed to a bare remote."""
        folder = os.path.join(self.root, 'projects', path)
        os.makedirs(folder, exist_ok=True)
        subprocess.run(['git', 'init', '-q', '-b', 'main', folder], check=True, capture_output=True)
        self.write(path, 'CHANGELOG.md', CHANGELOG)
        self.commit(path, 'base')
        self.git(path, 'tag', 'v1.0.0')
        self.git(path, 'branch', 'qa')
        self.git(path, 'switch', '-q', '-c', 'developer')
        remote = os.path.join(self.root, 'remotes', path.replace('/', '-') + '.git')
        subprocess.run(['git', 'init', '-q', '--bare', remote], check=True, capture_output=True)
        self.git(path, 'remote', 'add', 'origin', remote)
        self.git(path, 'push', '-q', 'origin', 'main', 'qa', 'developer', '--tags')

    def real(self, *argv):
        """Runs main with the real reader."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = fp.main(['--root', self.root, *argv])
        return code, out.getvalue(), err.getvalue()

    def test_ac16_listing_stop_and_the_same_output_twice(self):
        """Two projects to promote, one left out; an uncommitted change stops acme; the same bytes twice."""
        first = self.real()
        self.assertEqual(first[0], 0)
        self.assertIn(
            'to promote: 2 project(s)\n  acme (root repo)\n    projects/acme: 1 commit(s) to promote', first[1]
        )
        self.assertIn('    projects/acme/billing-api: qa already holds developer; final v1.0.0', first[1])
        self.assertIn('left out: 1 project(s)\n  initech: qa already holds developer', first[1])
        self.assertEqual(first, self.real())
        self.assertEqual(self.real('--json'), self.real('--json'))
        self.write('acme/billing-api', 'app.py', 'x = 1\n')
        code, out, _ = self.real('acme')
        self.assertEqual(code, 1)
        self.assertIn('  acme: projects/acme/billing-api: change not committed: ?? app.py', out)

    def test_unpushed_commits_and_the_reads(self):
        """A local commit not pushed is pending; the reader reads the checkout, a file and the changes."""
        self.commit('initech', 'local only')
        code, out, _ = self.real('initech')
        self.assertEqual(code, 1)
        self.assertIn('initech: projects/initech: 1 commit(s) of developer not on origin/developer', out)
        reader = fp.ProjectReader(os.path.join(self.root, 'projects', 'acme'))
        self.assertEqual(reader.head_branch(), 'developer')
        self.assertEqual(reader.show('refs/remotes/origin/developer', 'CHANGELOG.md'), CHANGELOG)
        self.assertIsNone(reader.show('refs/remotes/origin/developer', 'none.md'))
        self.assertEqual(reader.changes(), [])
        self.assertEqual(reader.tags(), ['v1.0.0'])


if __name__ == '__main__':
    unittest.main()
