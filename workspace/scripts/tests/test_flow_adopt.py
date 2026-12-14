"""Unit tests of scripts/flow-adopt.py, in-process so the coverage gate measures them.

Each test builds a throwaway repository (billing-api, main at v1.0.0 and developer ahead of it, no qa), read through
its local branches (--remote '') or through a bare remote of the test. Names are invented (acme, billing-api,
example.com).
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
SPEC = importlib.util.spec_from_file_location('flow_adopt', SCRIPTS / 'flow-adopt.py')
fa = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(fa)
HAS_GIT = shutil.which('git') is not None
IDENT = (('NAME', 't'), ('EMAIL', 't@example.com'))


def git(*args, cwd):
    """Runs git quietly in a folder; returns its stdout, stripped."""
    env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1')
    env.update({f'GIT_{who}_{what}': value for who in ('AUTHOR', 'COMMITTER') for what, value in IDENT})
    done = subprocess.run(['git', *args], cwd=cwd, env=env, check=True, capture_output=True, text=True)
    return done.stdout.strip()


def run(*argv):
    """Runs main in-process; returns (exit code, stdout, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = fa.main(list(argv))
    return code, out.getvalue(), err.getvalue()


class TestNames(unittest.TestCase):
    """The words of the QA environment in a tag name."""

    def test_env_tag(self):
        """A word of QA counts, split on / - _ .; part of a word does not."""
        for name in ('qa', 'deployed-qa-2026-11-20', 'env/HML/42', 'staging.7', 'uat_3'):
            self.assertTrue(fa.is_env_tag(name), name)
        for name in ('v1.0.0', 'quality', 'aqua-1', 'release-1'):
            self.assertFalse(fa.is_env_tag(name), name)


class TestUsage(unittest.TestCase):
    """The help and the usage errors."""

    def test_help_and_usage(self):
        """--help prints the reference; no command or an unknown one is a usage error."""
        code, out, _ = run('--help')
        self.assertEqual(code, 0)
        self.assertIn('plan --repo <path>', out)
        self.assertEqual(run()[0], 2)
        self.assertEqual(run('adopt')[0], 2)
        self.assertEqual(run('plan')[0], 2)

    @unittest.skipUnless(HAS_GIT, 'git is not on this machine')
    def test_not_a_repository(self):
        """A folder that is no repository is a usage error."""
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        code, _, err = run('plan', '--repo', folder, '--remote', '')
        self.assertEqual(code, 2)
        self.assertIn('not a git repository', err)


class FakeReader(fa.Reader):
    """A Reader over an invented history held in memory, so the plan is tested where git is missing (the coverage
    container). Commits are letters; GRAPH gives the parents, DATES the committer dates."""

    GRAPH = {'a': [], 'b': ['a'], 'c': ['b'], 'd': ['b'], 'x': []}
    DATES = {'a': 10, 'b': 20, 'c': 30, 'd': 40, 'x': 50}

    def __init__(self, repo, remote, refs=None, tags=None):
        """Keeps the refs ({full ref name: commit}) and the tags ({name: (object, commit) or commit})."""
        self.refs = dict(refs or {})
        self.tag_refs = dict(tags or {})
        super().__init__(repo, remote)

    def ancestors(self, sha):
        """Every commit reachable from sha, itself included."""
        seen, todo = set(), [sha]
        while todo:
            one = todo.pop()
            if one not in seen:
                seen.add(one)
                todo.extend(self.GRAPH.get(one, []))
        return seen

    def run(self, *args, data=None):
        """Answers the git commands the plan runs, from the history in memory."""
        if args[:2] == ('rev-parse', '--git-dir'):
            return 0, '.git\n'
        if args[0] == 'rev-parse':
            rev = args[-1].removesuffix('^{commit}')
            sha = self.refs.get(rev) or (rev if rev in self.GRAPH else None)
            tag = self.tag_refs.get(rev)
            sha = sha or (tag[1] if isinstance(tag, tuple) else tag)
            return (0, sha + '\n') if sha else (1, '')
        if args[0] == 'for-each-ref' and args[-1] == 'refs/tags':
            lines = [f'{n} {t[0]} {t[1]}' if isinstance(t, tuple) else f'{n} {t} ' for n, t in self.tag_refs.items()]
            return 0, '\n'.join(lines + ['broken']) + '\n'
        if args[0] == 'for-each-ref':
            lines = [f'{ref} {sha}' for ref, sha in self.refs.items() if ref.startswith(args[-1])]
            return 0, '\n'.join(lines) + '\n'
        if args[0] == 'log':
            date = self.DATES.get(args[-1])
            return (0, f'{date}\n') if date else (128, '')
        if args[:2] == ('merge-base', '--is-ancestor'):
            return (0 if args[2] in self.ancestors(args[3]) else 1), ''
        if args[0] == 'merge-base':
            return (0 if self.ancestors(args[1]) & self.ancestors(args[2]) else 1), ''
        raise AssertionError(f'unexpected git {args}')


class TestPlanInMemory(unittest.TestCase):
    """The plan over a history in memory: main at a (v1.0.0), developer at c, a fix d on main or on a branch."""

    VERSIONS = fa.gf.load_flow(fa.gf.FLOW_FILE).versions

    def reader(self, refs, tags=None, remote='origin'):
        """A FakeReader with these remote-tracking branches (short names) and tags."""
        full = {f'refs/remotes/{remote}/{name}' if remote else f'refs/heads/{name}': sha for name, sha in refs.items()}
        full[f'refs/remotes/{remote}/HEAD'] = 'a'
        return FakeReader('billing-api', remote, full, {'v1.0.0': ('t0', 'a'), **(tags or {})})

    def test_stops_without_main_or_developer(self):
        """No main, then no developer: a stop that says which, with the remote named."""
        plan = fa.make_plan(self.reader({'developer': 'c'}), self.VERSIONS)
        self.assertEqual(plan.action, 'stop')
        self.assertIn('no main on the remote (origin)', fa.readable(plan, None)[0])
        plan = fa.make_plan(self.reader({'main': 'a'}), self.VERSIONS)
        self.assertIn('no developer on the remote (origin)', plan.why)
        self.assertTrue(fa.tsv(plan).startswith('stop\t-\t'))

    def test_evidence_in_order_and_main_by_default(self):
        """An rc wins over an env tag and a branch; with none, the tip of main; no remote reads no branch."""
        refs = {'main': 'a', 'developer': 'c', 'release/1.1': 'b'}
        plan = fa.make_plan(self.reader(refs, {'v1.1.0-rc.1': 'c', 'qa-7': 'b', 'v0.9.0-rc.1': 'a'}), self.VERSIONS)
        self.assertEqual((plan.action, plan.qa, plan.source, plan.evidence), ('create', 'c', 'rc', 'v1.1.0-rc.1'))
        self.assertEqual([c.verdict for c in plan.seen], ['taken', None, None])
        text = '\n'.join(fa.readable(plan, None))
        self.assertIn('evidence: env-tag qa-7 at b: left out: an earlier one was taken', text)
        self.assertIn('way down pending: none', text)
        plan = fa.make_plan(self.reader({'main': 'a', 'developer': 'c', 'qa/old': 'x'}), self.VERSIONS)
        self.assertEqual((plan.qa, plan.source), ('a', 'main'))
        self.assertEqual(plan.seen[0].verdict, 'it shares no history with main')
        plan = fa.make_plan(self.reader({'main': 'a', 'developer': 'c'}, remote=''), self.VERSIONS)
        self.assertEqual((plan.qa, plan.source, plan.seen), ('a', 'main', []), 'no remote: no branch is read')

    def test_ways_down_and_given(self):
        """A fix d on main: qa at it leaves qa -> developer, with its tag; --at b leaves main -> qa; refusals."""
        refs = {'main': 'd', 'developer': 'c'}
        plan = fa.make_plan(self.reader(refs, {'v1.0.1': 'd'}), self.VERSIONS)
        self.assertEqual((plan.qa, plan.down, plan.down_sha, plan.down_tag), ('d', 'qa', 'd', 'v1.0.1'))
        self.assertIn('qa -> developer, by /bugfix --merge of the fix', fa.readable(plan, None)[-1])
        plan = fa.make_plan(self.reader({'main': 'd', 'developer': 'c', 'qa': 'c'}), self.VERSIONS, 'b')
        self.assertEqual((plan.action, plan.down, plan.down_tag), ('present', 'main', None))
        lines = fa.readable(plan, 'b')
        self.assertIn('attention: --at b is not used', lines[1])
        self.assertIn('main -> qa -> developer, by /bugfix --merge of the fix', lines[-1])
        plan = fa.make_plan(self.reader({'main': 'a', 'developer': 'c'}), self.VERSIONS, 'c')
        self.assertEqual((plan.qa, plan.source, plan.evidence), ('c', 'given', 'c'))
        refs = {'main': 'a', 'developer': 'c'}
        for given, why in (('nothing', 'names no commit'), ('x', 'shares no history')):
            with self.assertRaises(fa.Refused) as caught:
                fa.make_plan(self.reader(refs), self.VERSIONS, given)
            self.assertIn(why, str(caught.exception))
        with self.assertRaises(fa.Refused) as caught:
            fa.make_plan(self.reader({'main': 'd', 'developer': 'c'}), self.VERSIONS, 'b')
        self.assertIn('main already holds it', str(caught.exception))

    def test_a_descent_tag_ends_a_way_down(self):
        """BR-8 of bugfix-flow: qa not in developer, but the descent tag of its version exists: no way down pending;
        main not in qa with the descent of its version: the next pair is judged."""
        refs = {'main': 'd', 'developer': 'c'}
        plan = fa.make_plan(self.reader(refs, {'v1.0.1': 'd', 'down/v1.0.1': 'c'}), self.VERSIONS)
        self.assertEqual((plan.qa, plan.down, plan.down_sha, plan.down_tag), ('d', None, None, None))
        self.assertIn('way down pending: none', fa.readable(plan, None)[-1])
        three = {'main': 'd', 'developer': 'b', 'qa': 'c'}
        plan = fa.make_plan(self.reader(three, {'v1.0.1': 'd', 'down/v1.0.1': 'c'}), self.VERSIONS)
        self.assertEqual((plan.down, plan.down_tag), ('qa', None))
        plan = fa.make_plan(self.reader(refs, {'v1.0.1': 'd', 'down/v1.0.0': 'c'}), self.VERSIONS)
        self.assertEqual((plan.down, plan.down_tag), ('qa', 'v1.0.1'), 'the descent of another version counts not')
        plan = fa.make_plan(self.reader(refs, {'v1.0.1': 'd', 'vm1.0.1': 'd', 'down/vm1.0.1': 'c'}), self.VERSIONS)
        self.assertEqual((plan.down, plan.down_tag), (None, None), 'the descent of another series of the commit counts')

    def test_the_way_down_pairs_come_from_the_table(self):
        """BR-1: the chain the adoption judges is the table's (Flow.way_down_pairs), top first; a table with only the
        pair qa -> developer never judges main -> qa."""
        self.assertEqual(fa.gf.load_flow().way_down_pairs(), [('main', 'qa'), ('qa', 'developer')])
        three = {'main': 'd', 'developer': 'b', 'qa': 'c'}
        self.assertEqual(fa.make_plan(self.reader(three, {}), self.VERSIONS).down, 'main')
        plan = fa.make_plan(self.reader(three, {}), self.VERSIONS, pairs=[('qa', 'developer')])
        self.assertEqual(plan.down, 'qa')

    def test_main_prints_the_plan_and_the_refusal(self):
        """main with a Reader in memory: the readable plan, the TSV, a stop (exit 1) and a refusal (exit 1)."""
        cases = {'ok': {'main': 'a', 'developer': 'c'}, 'stop': {'developer': 'c'}}

        def make(repo, remote):
            """The reader of the case the repo names."""
            return self.reader(cases[repo], remote=remote)

        with mock.patch.object(fa, 'Reader', make):
            code, out, _ = run('plan', '--repo', 'ok')
            self.assertEqual((code, out.splitlines()[0]), (0, 'qa: to create at a, no code published in QA found: '
                                                                'the tip of main'))  # fmt: skip
            code, out, _ = run('plan', '--repo', 'ok', '--tsv')
            self.assertEqual(out.split('\t')[:3], ['create', 'a', 'main'])
            self.assertEqual(run('plan', '--repo', 'stop')[0], 1)
            code, _, err = run('plan', '--repo', 'ok', '--at', 'x')
            self.assertEqual(code, 1)
            self.assertIn('refused: --at x cannot hold qa', err)

    def test_dates_of_an_unreadable_commit(self):
        """A commit with no readable date sorts as 0."""
        self.assertEqual(self.reader({}).date('nothing'), 0)


@unittest.skipUnless(HAS_GIT, 'git is not on this machine')
class TestPlan(unittest.TestCase):
    """The plan on a throwaway repository."""

    def setUp(self):
        """billing-api: main at v1.0.0, developer one commit ahead, no qa; read through local branches."""
        self.base = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.base)
        self.repo = os.path.join(self.base, 'billing-api')
        os.makedirs(self.repo)
        git('init', '-q', '-b', 'main', cwd=self.repo)
        self.commit('app.txt')
        git('tag', '-a', '-m', 'v1.0.0', 'v1.0.0', cwd=self.repo)
        self.main = git('rev-parse', 'HEAD', cwd=self.repo)
        git('switch', '-q', '-c', 'developer', cwd=self.repo)
        self.dev = self.commit('login.txt')

    def commit(self, name):
        """Commits a new file on the checked-out branch; returns the commit."""
        Path(self.repo, name).write_text(name + '\n', encoding='utf-8')
        git('add', '-A', cwd=self.repo)
        git('commit', '-q', '-m', f'add {name}', cwd=self.repo)
        return git('rev-parse', 'HEAD', cwd=self.repo)

    def plan(self, *extra, remote=''):
        """The TSV fields of the plan, and the readable output."""
        code, out, err = run('plan', '--repo', self.repo, '--remote', remote, '--tsv', *extra)
        _, text, _ = run('plan', '--repo', self.repo, '--remote', remote, *extra)
        return code, out.rstrip('\n').split('\t'), text, err

    def test_no_main_and_no_developer_stop(self):
        """With no developer, and with no main, the plan stops, saying which."""
        git('branch', '-q', '-m', 'developer', 'work', cwd=self.repo)
        code, fields, text, _ = self.plan()
        self.assertEqual((code, fields[0]), (1, 'stop'))
        self.assertIn('no developer on the repository', text)
        git('branch', '-q', '-m', 'main', 'trunk', cwd=self.repo)
        code, fields, text, _ = self.plan()
        self.assertEqual((code, fields[0]), (1, 'stop'))
        self.assertIn('STOP: no main on the repository', text)

    def test_nothing_in_qa_lands_on_main(self):
        """No evidence: qa on the tip of main, no way down pending."""
        code, fields, text, _ = self.plan()
        self.assertEqual(code, 0)
        self.assertEqual(fields[:5], ['create', self.main, 'main', '-', '-'])
        self.assertEqual(fields[7:9], [self.main, self.dev])
        self.assertIn('no code published in QA found: the tip of main', text)
        self.assertIn('way down pending: none', text)

    def test_the_newest_open_candidate_wins(self):
        """rc.2 of the open cycle wins over rc.1, an env tag and a branch; a released candidate never counts."""
        git('tag', 'v1.0.0-rc.1', self.main, cwd=self.repo)
        git('tag', 'v1.1.0-rc.1', self.main, cwd=self.repo)
        git('tag', 'v1.1.0-rc.2', self.dev, cwd=self.repo)
        git('tag', 'qa-2026-11-20', self.dev, cwd=self.repo)
        code, fields, text, _ = self.plan()
        self.assertEqual((code, fields[:4]), (0, ['create', self.dev, 'rc', 'v1.1.0-rc.2']))
        self.assertIn(f'evidence: rc v1.1.0-rc.2 at {self.dev[:12]}: taken', text)
        self.assertIn('evidence: rc v1.1.0-rc.1', text)
        self.assertIn('evidence: env-tag qa-2026-11-20', text)
        self.assertNotIn('v1.0.0-rc.1', text)

    def test_an_env_tag_main_holds_is_left_out(self):
        """An env tag on a commit main already holds is left out; the next one, newer by date, wins."""
        git('switch', '-q', 'main', cwd=self.repo)
        fix = self.commit('fix.txt')
        git('tag', 'qa-old', f'{fix}~1', cwd=self.repo)
        older = git('rev-parse', 'HEAD~1', cwd=self.repo)
        git('switch', '-q', 'developer', cwd=self.repo)
        git('tag', 'qa-new', self.dev, cwd=self.repo)
        code, fields, text, _ = self.plan()
        self.assertEqual(fields[:4], ['create', self.dev, 'env-tag', 'qa-new'])
        self.assertIn(f'evidence: env-tag qa-old at {older[:12]}: left out: main already holds it', text)
        self.assertEqual(fields[4:6], ['main', fix], 'qa does not hold the fix on main: a way down of main')
        self.assertIn('main -> qa -> developer, by /bugfix --merge of the fix', text)

    def test_given_commit_and_its_refusals(self):
        """--at names the commit; one main holds, one with no history and an unknown one are refused."""
        code, fields, _, _ = self.plan('--at', self.dev)
        self.assertEqual((code, fields[:4]), (0, ['create', self.dev, 'given', self.dev]))
        code, _, _, err = self.plan('--at', 'no-such-commit')
        self.assertEqual(code, 1)
        self.assertIn('names no commit', err)
        git('switch', '-q', 'main', cwd=self.repo)
        self.commit('fix.txt')
        code, _, _, err = self.plan('--at', self.main)
        self.assertEqual(code, 1)
        self.assertIn('main already holds it', err)
        tree = git('hash-object', '-t', 'tree', os.devnull, cwd=self.repo)
        orphan = git('commit-tree', tree, '-m', 'elsewhere', cwd=self.repo)
        code, _, _, err = self.plan('--at', orphan)
        self.assertEqual(code, 1)
        self.assertIn('shares no history with main', err)

    def test_qa_present_is_checked_never_moved(self):
        """qa already there: present, --at ignored and said; qa not in developer is a way down of qa, with its tag."""
        git('switch', '-q', '-c', 'qa', self.main, cwd=self.repo)
        fix = self.commit('fix.txt')
        git('tag', '-a', '-m', 'v1.0.1-rc.1', 'v1.0.1-rc.1', cwd=self.repo)
        code, fields, text, _ = self.plan('--at', self.dev)
        self.assertEqual(code, 0)
        self.assertEqual(fields[:7], ['present', fix, 'present', '-', 'qa', fix, 'v1.0.1-rc.1'])
        self.assertIn(f'qa: present at {fix[:12]}: checked, never moved', text)
        self.assertIn('--at', text)
        self.assertIn('qa -> developer, by /bugfix --merge of the fix', text)

    def test_a_published_branch_through_the_remote(self):
        """Through a remote: a published release branch is evidence; the plan reads the remote-tracking refs."""
        remote = os.path.join(self.base, 'remote.git')
        git('init', '-q', '--bare', '-b', 'main', remote, cwd=self.base)
        git('remote', 'add', 'origin', remote, cwd=self.repo)
        git('push', '-q', 'origin', 'main', 'developer', f'{self.dev}:refs/heads/release/1.1', cwd=self.repo)
        git('fetch', '-q', 'origin', cwd=self.repo)
        code, fields, text, _ = self.plan(remote='origin')
        self.assertEqual((code, fields[:4]), (0, ['create', self.dev, 'branch', 'release/1.1']))
        self.assertIn('the newest published release or fix branch of QA release/1.1', text)
        git('branch', '-q', 'qa', self.main, cwd=self.repo)
        code, fields, _, _ = self.plan(remote='origin')
        self.assertEqual(fields[0], 'create', 'a local qa never counts when the remote is read')


if __name__ == '__main__':
    unittest.main()
