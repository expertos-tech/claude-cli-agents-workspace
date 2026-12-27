"""Unit tests of scripts/git-flow.py, in-process so the coverage gate measures them.

The decisions run on an in-memory repository (FakeRepo), so they are measured where git is not installed; the class
that reads a real repository is proven on throwaway repositories when git is on the machine. The end-to-end scenarios
of the locks are scripts/tests/git-flow/test-git-flow.sh. Names are invented (billing-api).
"""

import contextlib
import hashlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from fnmatch import fnmatch
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location('git_flow', SCRIPTS / 'git-flow.py')
gf = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(gf)

ZERO = '0' * 40
ONE = '1' * 40
TWO = '2' * 40


class FakeRepo:
    """An in-memory repository: commits with their parents, and refs (branches, remote-tracking refs, tags)."""

    def __init__(self):
        """An empty repository."""
        self.parents = {}
        self.order = []
        self.refs = {}

    def commit(self, *parents):
        """Adds a commit with the given parents; returns its sha."""
        sha = hashlib.sha1(str(len(self.order)).encode()).hexdigest()
        self.parents[sha] = list(parents)
        self.order.append(sha)
        return sha

    def chain(self, start, count):
        """Adds count commits in a line after start; returns the shas, oldest first."""
        shas = []
        for _ in range(count):
            start = self.commit(start)
            shas.append(start)
        return shas

    def ancestors(self, sha):
        """The commits reachable from sha, itself included."""
        seen, todo = set(), [sha]
        while todo:
            current = todo.pop()
            if current not in seen:
                seen.add(current)
                todo.extend(self.parents[current])
        return seen


class FakeGit:
    """The reads of git-flow.py's Git, answered from a FakeRepo."""

    def __init__(self, repo):
        """Binds the fake repository."""
        self.repo = repo

    def commit(self, rev):
        """The sha a full ref or a sha prefix names, or None."""
        if rev in self.repo.refs:
            return self.repo.refs[rev]
        found = [s for s in self.repo.order if s.startswith(rev)]
        return found[0] if len(found) == 1 else None

    def last_tag(self, rev, excludes):
        """The nearest tag reachable from rev, by distance, the excluded patterns left out."""
        tags = {sha: ref[len('refs/tags/') :] for ref, sha in self.repo.refs.items() if ref.startswith('refs/tags/')}
        level, seen = [rev], set()
        while level:
            for sha in level:
                name = tags.get(sha)
                if name and not any(fnmatch(name, p) for p in excludes):
                    return name
            seen.update(level)
            level = [p for sha in level for p in self.repo.parents[sha] if p not in seen]
        return None

    def tags_at(self, rev, excludes):
        """The tags that point at the commit a revision names (a ref, or a ref followed by ^{commit}), sorted, the
        excluded patterns left out."""
        sha = self.commit(rev[: -len('^{commit}')] if rev.endswith('^{commit}') else rev)
        names = [r[len('refs/tags/') :] for r, s in self.repo.refs.items() if r.startswith('refs/tags/') and s == sha]
        return sorted(n for n in names if not any(fnmatch(n, p) for p in excludes))

    def rev_list(self, tip, exclude=None):
        """The commits reachable from tip and not from exclude, newest first."""
        keep = self.repo.ancestors(tip) - (self.repo.ancestors(exclude) if exclude else set())
        return [s for s in reversed(self.repo.order) if s in keep]

    def is_ancestor(self, older, newer):
        """True when older is reachable from newer."""
        return older in self.repo.ancestors(newer)

    def changed_files(self, *revs):
        """The fake commits change no file: the content half of the merge lock finds nothing (TestContent reads it
        on real repositories)."""
        return {}


class Base(unittest.TestCase):
    """main in-process, with Git replaced by the fake repository."""

    def setUp(self):
        """A repository with developer one commit ahead of qa and main, which are on the same commit."""
        self.repo = FakeRepo()
        self.root = self.repo.commit()
        self.dev = self.repo.commit(self.root)
        self.set('developer', self.dev)
        self.set('qa', self.root)
        self.set('main', self.root)
        patcher = mock.patch.object(gf, 'Git', lambda path: FakeGit(self.repo))
        patcher.start()
        self.addCleanup(patcher.stop)

    def set(self, name, sha, kind='refs/heads/'):
        """Points a ref at a commit."""
        self.repo.refs[kind + name] = sha

    def drop(self, name, kind='refs/heads/'):
        """Removes a ref."""
        del self.repo.refs[kind + name]

    def run_main(self, *argv, flow_file=gf.FLOW_FILE):
        """Runs main in-process; returns (exit code, stdout, stderr)."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = gf.main(list(argv), flow_file=flow_file)
        return code, out.getvalue().strip(), err.getvalue().strip()

    def assert_refused(self, argv, *parts):
        """Asserts exit 1 with each part in the one-line reason, and nothing printed."""
        code, out, err = self.run_main(*argv)
        self.assertEqual(code, gf.EXIT_REFUSED, err)
        self.assertEqual(out, '')
        self.assertTrue(err.startswith('refused: '), err)
        self.assertEqual(len(err.splitlines()), 1, err)
        self.assertNotIn('OVERRIDE', err)
        for part in parts:
            self.assertIn(part, err)

    def answer(self, *argv):
        """The printed answer of an allowed command."""
        code, out, err = self.run_main(*argv)
        self.assertEqual(code, gf.EXIT_OK, err)
        return out


class TestFlowFile(Base):
    """The source of truth is read and checked once."""

    def write(self, data):
        """A flow file with the given content; returns its path."""
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = os.path.join(folder.name, 'git-flow.json')
        Path(path).write_text(data if isinstance(data, str) else json.dumps(data))
        return path

    def table(self):
        """The real table, as data."""
        return json.loads(Path(gf.FLOW_FILE).read_text())

    def test_the_real_table_loads(self):
        """The permanents, the protected master and the five types."""
        flow = gf.load_flow()
        self.assertEqual(flow.permanents, ['developer', 'qa', 'main'])
        self.assertEqual(flow.reserved, ['developer', 'qa', 'main', 'master'])
        self.assertEqual(set(flow.types), {'ordinary', 'fix-qa', 'fix-main', 'fix-qa-down', 'fix-main-down'})
        self.assertNotIn('deploy', json.dumps(self.table()))

    def test_the_readers_of_the_table(self):
        """The chain of a kind, lowest first, and what each fix type enters: the table's, read for every consumer."""
        flow = gf.load_flow()
        self.assertEqual(flow.chain(), ['developer', 'qa', 'main'])
        self.assertEqual(flow.chain('custom'), ['developer', 'main'])
        self.assertEqual(tuple(flow.destination(key) for key in gf.FIX_TYPES), ('qa', 'main'))
        data = self.table()
        data['types']['fix-qa']['destination'] = 'main'
        path = self.write(data)
        self.assertEqual(gf.load_flow(path).destination('fix-qa'), 'main')

    def test_a_table_with_no_fix_type_refuses(self):
        """FIX_TYPES are types of the table, or it is no table of the flow."""
        data = self.table()
        del data['types']['fix-main']
        for kind in data['kinds'].values():
            kind['types'] = [t for t in kind['types'] if t != 'fix-main']
        code, _, err = self.run_main('type', 'feat/x', flow_file=self.write(data))
        self.assertEqual(code, gf.EXIT_REFUSED)
        self.assertIn('fix-qa, fix-main must be types of the table', err)

    def test_a_missing_or_broken_file_refuses(self):
        """No file, no JSON: exit 1, never a guess."""
        code, _, err = self.run_main('type', 'feat/x', flow_file='/nonexistent/git-flow.json')
        self.assertEqual(code, gf.EXIT_REFUSED)
        self.assertIn('cannot be read', err)
        code, _, err = self.run_main('type', 'feat/x', flow_file=self.write('{not json'))
        self.assertEqual(code, gf.EXIT_REFUSED)

    def test_a_table_of_the_wrong_shape_refuses(self):
        """A missing key, a type without its fields, a start of no kind, a pattern that does not compile."""
        data = self.table()
        del data['protected']
        code, _, err = self.run_main('type', 'feat/x', flow_file=self.write(data))
        self.assertEqual(code, gf.EXIT_REFUSED)
        self.assertIn('not the table of the flow', err)
        data = self.table()
        del data['types']['fix-qa']['base']
        code, _, err = self.run_main('type', 'feat/x', flow_file=self.write(data))
        self.assertIn('type fix-qa: base missing or wrong', err)
        data = self.table()
        data['types']['fix-qa']['start'] = 'anywhere'
        code, _, err = self.run_main('type', 'feat/x', flow_file=self.write(data))
        self.assertIn('type fix-qa: start missing or wrong', err)
        data = self.table()
        data['types']['fix-qa']['pattern'] = '('
        code, _, err = self.run_main('type', 'feat/x', flow_file=self.write(data))
        self.assertEqual(code, gf.EXIT_REFUSED)


class TestUsage(Base):
    """Help and usage errors."""

    def test_help_and_no_arguments(self):
        """--help prints the docstring (exit 0); nothing at all is a usage error on stderr."""
        code, out, _ = self.run_main('--help')
        self.assertEqual(code, gf.EXIT_OK)
        self.assertIn('check-merge <branch> <destination>', out)
        code, _, _ = self.run_main('type', '--help')
        self.assertEqual(code, gf.EXIT_OK)
        code, out, err = self.run_main()
        self.assertEqual(code, gf.EXIT_USAGE)
        self.assertIn('Usage:', err)

    def test_unknown_command_or_missing_arguments(self):
        """argparse errors are usage errors in the script's form."""
        for argv in (['nope'], ['type'], ['start', 'feat/x'], ['check-ref', 'refs/heads/x', ONE]):
            code, _, err = self.run_main(*argv)
            self.assertEqual(code, gf.EXIT_USAGE, argv)
            self.assertTrue(err.startswith('error: '), err)


class TestSession(unittest.TestCase):
    """The one test of whether a command comes from a Claude Code session (B-3 of the qa of stage 2b): CLAUDECODE, or
    Claude Code among the processes above the caller, whatever the environment says."""

    @staticmethod
    def tree(*processes):
        """A reader of a process tree: processes are (pid, parent, comm, args[, exe])."""
        table = {p[0]: (p[1], p[2], list(p[3]), p[4] if len(p) > 4 else '') for p in processes}
        return table.get

    def test_claudecode_or_an_ancestor(self):
        shell = (30, 20, 'bash', ['bash'])
        for claude in (
            (20, 10, 'claude', ['claude', '--resume', 'x']),
            (20, 10, '2.1.337', ['/opt/x/2.1.337'], '/home/u/.local/share/claude/versions/2.1.337'),
            (20, 10, 'node', ['node', '/usr/lib/node_modules/@anthropic-ai/claude-code/cli.js']),
            (20, 10, 'MainThread', ['/usr/local/bin/claude']),
        ):  # fmt: skip
            read = self.tree(shell, claude, (10, 1, 'systemd', ['systemd']))
            self.assertIn('is Claude Code', gf.session_reason({}, pid=30, read=read), claude)
        self.assertEqual(gf.session_reason({'CLAUDECODE': '1'}, pid=30, read=self.tree()), 'CLAUDECODE is set')

    def test_a_terminal_has_no_claude_above_it(self):
        """No session only when the walk reaches pid 1 (or 0) with no Claude Code on the way."""
        for tree in (
            [(30, 20, 'bash', ['bash']), (20, 10, 'tmux', ['tmux']), (10, 1, 'systemd', ['systemd'])],
            [(30, 1, 'bash', ['bash', '-c', 'echo /usr/lib/node_modules/@anthropic-ai/claude-code/cli.js claude'])],
            [(30, 0, 'node', ['node', '-e', 'require("/@anthropic-ai/claude-code/cli.js")'])],
            [(30, 1, 'node', ['node', '--require=/x/@anthropic-ai/claude-code/cli.js', 'app.js'])],
            [(30, 1, 'claudette', ['claudette'])],
        ):  # fmt: skip
            self.assertEqual(gf.session_reason({}, pid=30, read=self.tree(*tree)), '', tree)
        self.assertEqual(gf.session_reason({'CLAUDECODE': ''}, pid=1, read=self.tree()), '')
        self.assertEqual(gf.session_reason({}, pid=0, read=self.tree()), '')

    def test_w3_an_inconclusive_walk_keeps_the_locks(self):
        """W-3 of 2026-12-05: a loop, a process it cannot read, a pid that is no process number, or a walk longer than
        it reads is "cannot tell", which every caller takes for a session; never "no session"."""
        many = [(pid, pid + 1, 'bash', ['bash']) for pid in range(2, 200)] + [(200, 1, 'claude', ['claude'])]
        for pid, tree, why in (
            (30, [(30, 20, 'node', ['node']), (20, 30, 'b', ['b'])], 'a loop in the parent chain at process 30'),
            (30, [(30, 20, 'bash', ['bash'])], 'process 20 cannot be read'),
            (30, [(30, -4, 'bash', ['bash'])], '-4 is no process number'),
            (2, many, 'more than 64 processes above'),
        ):  # fmt: skip
            self.assertEqual(gf.session_reason({}, pid=pid, read=self.tree(*tree)),
                             f'cannot tell ({why}), the locks hold', tree[:2])  # fmt: skip

    def test_the_command(self):
        tree = self.tree((30, 20, 'bash', ['bash']), (20, 1, 'claude', ['claude']))
        for env, read, code, said in (
            ({}, tree, gf.EXIT_OK, 'session: process 20 (claude) is Claude Code'),
            ({}, self.tree((30, 1, 'bash', ['bash'])), gf.EXIT_REFUSED, 'no session'),
            ({}, self.tree(), gf.EXIT_OK, 'session: cannot tell (process 30 cannot be read), the locks hold'),
            ({'CLAUDECODE': '1'}, self.tree(), gf.EXIT_OK, 'session: CLAUDECODE is set'),
        ):
            with mock.patch.object(gf.os, 'getppid', return_value=30), contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(gf.cmd_session(env, read), code)
            self.assertEqual(out.getvalue().strip(), said)

        def broken(pid):
            """A reader that fails."""
            raise ValueError(pid)

        with mock.patch.object(gf.os, 'getppid', return_value=30), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(gf.cmd_session({}, broken), gf.EXIT_OK)
        self.assertIn('cannot tell', out.getvalue())
        with mock.patch.object(gf, 'cmd_session', return_value=gf.EXIT_REFUSED) as called:
            self.assertEqual(gf.main(['session']), gf.EXIT_REFUSED)
        called.assert_called_once_with()
        with mock.patch.object(gf, 'load_flow', side_effect=AssertionError('the table is never read')):
            with contextlib.redirect_stdout(io.StringIO()):
                gf.main(['session'])

    def test_the_readers(self):
        info = gf.proc_info(os.getpid()) if os.path.isdir('/proc/self') else None
        if info is not None:
            self.assertEqual(info[0], os.getppid())
            self.assertTrue(info[2])
        self.assertIsNone(gf.proc_info(-1))
        answers = {'ppid=': Completed(0, '  41 /Applications/Claude Code.app/claude\n'), 'args=': Completed(0, 'a b\n')}

        def ps(cmd, **kwargs):
            """A fake ps: answers by the field it asks."""
            return next(answer for field, answer in answers.items() if field in cmd)

        self.assertEqual(gf.ps_info(7, run=ps), (41, '/Applications/Claude Code.app/claude', ['a', 'b'], ''))
        answers['ppid='] = Completed(1, '')
        self.assertIsNone(gf.ps_info(7, run=ps))
        self.assertIsNone(gf.ps_info(7, run=mock.Mock(side_effect=OSError)))
        with mock.patch.object(gf.os.path, 'isdir', return_value=False), mock.patch.object(gf, 'ps_info') as fake:
            gf.process_info(7)
        fake.assert_called_once_with(7)


class Completed:
    """What a fake run answers: an exit code and a stdout."""

    def __init__(self, returncode, stdout):
        """Keeps the answer."""
        self.returncode, self.stdout = returncode, stdout


class TestType(Base):
    """The type comes from the name only."""

    def test_each_type_by_name(self):
        """Every row of the table, and the permanents."""
        cases = {
            'feat/login-null': 'ordinary',
            'docs/x': 'ordinary',
            'style/x2': 'ordinary',
            'fix-qa/login-null': 'fix-qa',
            'fix-main/login-null': 'fix-main',
            'fix-qa-abcdef1/login-null': 'fix-qa-down',
            'fix-main-' + 'a' * 40 + '/login-null': 'fix-main-down',
            'developer': 'permanent',
            'qa': 'permanent',
            'main': 'permanent',
            'master': 'permanent',
        }
        for branch, key in cases.items():
            self.assertEqual(self.answer('type', branch), key, branch)

    def test_names_the_flow_does_not_know(self):
        """Upper case, no slug, deeper paths, a short or long or upper sha, a hyphen in the type."""
        for branch in ('Feat/x', 'feat', 'feat/x/y', 'feat/X', 'fix-qa-abc/x', 'fix-qa-' + 'a' * 41 + '/x',
                       'fix-main-ABCDEF1/x', 'deploy-qa/v1', 'feat/-x', 'feat/x--y'):  # fmt: skip
            self.assert_refused(['type', branch], 'matches no branch type', 'git-flow.py table')

    def test_a_permanent_name_as_type_or_slug(self):
        """qa/x would collide with the ref of qa; feat/main is refused like a base."""
        self.assert_refused(['type', 'qa/x'], 'a branch type cannot be a permanent branch (qa/)')
        self.assert_refused(['type', 'master/x'], '(master/)')
        self.assert_refused(['type', 'feat/main'], 'the slug cannot be a base (main)')
        self.assert_refused(['type', 'fix-qa/developer'], 'the slug cannot be a base (developer)')
        self.assert_refused(['type', 'fix-main-abcdef1/qa'], 'the slug cannot be a base (qa)')


class TestBase(Base):
    """The base of a branch."""

    def test_the_base_of_each_type(self):
        """Without a repository: the table's base."""
        self.assertEqual(self.answer('base', 'feat/x'), 'developer')
        self.assertEqual(self.answer('base', 'fix-qa/x'), 'qa')
        self.assertEqual(self.answer('base', 'fix-main/x'), 'main')
        self.assertEqual(self.answer('base', 'fix-qa-abcdef1/x'), 'developer')
        self.assertEqual(self.answer('base', 'fix-main-abcdef1/x'), 'qa')
        self.assert_refused(['base', 'qa'], 'qa is a permanent branch')

    def test_the_destination_of_each_type(self):
        """The table's destination, with no repository read; a permanent branch enters nothing."""
        self.assertEqual(self.answer('destination', 'feat/x'), 'developer')
        self.assertEqual(self.answer('destination', 'fix-qa/x'), 'qa')
        self.assertEqual(self.answer('destination', 'fix-main/x'), 'main')
        self.assertEqual(self.answer('destination', 'fix-qa-abcdef1/x'), 'developer')
        self.assertEqual(self.answer('destination', 'fix-main-abcdef1/x'), 'qa')
        self.assert_refused(['destination', 'main'], 'main is a permanent branch: it enters nothing')
        self.assert_refused(['destination', 'nothing'], 'matches no branch type of the flow')

    def test_the_pre_adoption_base_with_a_repository(self):
        """No developer: an ordinary branch has the base main; with neither, refused."""
        self.assertEqual(self.answer('base', '--repo', '.', 'feat/x'), 'developer')
        self.drop('developer')
        self.assertEqual(self.answer('base', '--repo', '.', 'feat/x'), 'main')
        self.drop('main')
        self.assert_refused(['base', '--repo', '.', 'feat/x'], 'the repository has no developer')


class TestStart(Base):
    """The commit a branch starts from, computed here."""

    def test_an_ordinary_branch_starts_from_the_tip_of_developer(self):
        """The tip, from the remote-tracking ref when there is one, else the local branch."""
        self.assertEqual(self.answer('start', '--repo', '.', 'feat/x'), f'developer {self.dev} tip')
        newer = self.repo.commit(self.dev)
        self.set('origin/developer', newer, 'refs/remotes/')
        self.assertEqual(self.answer('start', '--repo', '.', 'feat/x'), f'developer {newer} tip')
        self.assertEqual(self.answer('start', '--repo', '.', '--remote', '', 'feat/x'), f'developer {self.dev} tip')
        self.assertEqual(self.answer('start', '--repo', '.', '--remote', 'up', 'feat/x'), f'developer {self.dev} tip')

    def test_before_the_adoption_an_ordinary_branch_starts_from_main(self):
        """No developer: main, said; neither: refused."""
        self.drop('developer')
        self.assertEqual(self.answer('start', '--repo', '.', 'feat/x'), f'main {self.root} pre-adoption')
        self.drop('main')
        self.assert_refused(['start', '--repo', '.', 'feat/x'], 'has no developer, the base of feat/x')

    def test_a_qa_fix_starts_from_the_last_version_of_qa(self):
        """The newest tag reachable from qa, even when qa moved on after it; the checkpoint tags never count."""
        rc1, rc2, after = self.repo.chain(self.root, 3)
        self.set('qa', after)
        self.set('v1.1.0-rc.1', rc1, 'refs/tags/')
        self.set('v1.1.0-rc.2', rc2, 'refs/tags/')
        self.set('ai-workspace-migration/0.2.0', after, 'refs/tags/')
        self.assertEqual(self.answer('start', '--repo', '.', 'fix-qa/x'), f'qa {rc2} tag=v1.1.0-rc.2')

    def test_with_no_version_tag_a_fix_starts_from_the_tip(self):
        """Only a checkpoint tag, or none: the tip of the permanent branch."""
        self.set('ai-workspace-migration/0.2.0', self.root, 'refs/tags/')
        self.assertEqual(self.answer('start', '--repo', '.', 'fix-main/x'), f'main {self.root} tip')

    def test_a_production_fix_starts_from_the_last_version_of_main(self):
        """A tag of developer only is not a version of main."""
        self.set('v1.0.0', self.root, 'refs/tags/')
        self.set('v1.1.0-rc.1', self.dev, 'refs/tags/')
        self.assertEqual(self.answer('start', '--repo', '.', 'fix-main/x'), f'main {self.root} tag=v1.0.0')

    def test_a_missing_permanent_branch_is_named(self):
        """No qa for fix-qa/: refused, naming qa, with what to do."""
        self.drop('qa')
        self.assert_refused(['start', '--repo', '.', 'fix-qa/x'], 'the repository has no qa', 'adopt the flow')

    def test_a_way_down_starts_from_the_tip_of_the_lower_branch(self):
        """fix-qa-<sha>/ from the tip of developer, fix-main-<sha>/ from the tip of qa; <sha> on the upper branch."""
        fix = self.repo.commit(self.root)
        self.set('qa', fix)
        self.assertEqual(self.answer('start', '--repo', '.', f'fix-qa-{fix[:7]}/x'), f'developer {self.dev} tip')
        self.set('main', fix)
        self.assertEqual(self.answer('start', '--repo', '.', f'fix-main-{fix}/x'), f'qa {fix} tip')

    def test_a_way_down_of_a_commit_off_the_upper_branch_is_refused(self):
        """A sha of developer is not a fix of qa; an unknown sha neither; no qa at all is named."""
        self.assert_refused(
            ['start', '--repo', '.', f'fix-qa-{self.dev[:9]}/x'], f'{self.dev[:9]} is not a commit of qa'
        )
        self.assert_refused(['start', '--repo', '.', 'fix-qa-abcdef1/x'], 'abcdef1 is not a commit of qa')
        self.drop('qa')
        self.assert_refused(['start', '--repo', '.', f'fix-qa-{self.root[:7]}/x'], 'the repository has no qa')

    def test_a_permanent_branch_has_no_start(self):
        """Only the adoption creates a permanent branch."""
        self.assert_refused(['start', '--repo', '.', 'qa'], 'only the adoption of the flow creates it')


class TestCheckCreate(Base):
    """The creation lock."""

    def test_the_caller(self):
        """open creates the ordinary and fix types; the way downs only the flow; a permanent, nobody."""
        self.assertIn('may be created by open', self.answer('check-create', 'fix-qa/x'))
        self.assertIn('may be created by flow', self.answer('check-create', '--by', 'flow', 'fix-qa-abcdef1/x'))
        self.assert_refused(['check-create', 'fix-qa-abcdef1/x'], 'created only by the way down of /bugfix qa',
                            'never by open')  # fmt: skip
        self.assert_refused(['check-create', '--by', 'open', 'fix-main-abcdef1/x'], 'the way down of /bugfix main')
        self.assert_refused(['check-create', 'main'], 'main is a permanent branch')

    def test_usage_errors(self):
        """--by of another kind; --repo without the start, or the start without --repo."""
        for argv in (['--by', 'human', 'feat/x'], ['--repo', '.', 'feat/x'], ['feat/x', self.dev]):
            code, _, _ = self.run_main('check-create', *argv)
            self.assertEqual(code, gf.EXIT_USAGE, argv)

    def test_the_start_must_be_the_computed_one(self):
        """The computed start passes (a short sha too); another commit or an unknown one is refused."""
        self.assertIn('starts from developer', self.answer('check-create', '--repo', '.', 'feat/x', self.dev))
        self.assertIn('ok:', self.answer('check-create', '--repo', '.', 'feat/x', self.dev[:10]))
        self.assert_refused(['check-create', '--repo', '.', 'feat/x', self.root],
                            f'must start from developer at {self.dev[:12]} (tip)', 'git-flow.py start')  # fmt: skip
        self.assert_refused(['check-create', '--repo', '.', 'fix-main/x', 'deadbeef'], 'not from deadbeef')

    def test_a_way_down_created_by_the_flow(self):
        """The flow creates fix-main-<sha>/ at the tip of qa, when <sha> is on main."""
        fix = self.repo.commit(self.root)
        self.set('main', fix)
        branch = f'fix-main-{fix[:7]}/x'
        self.assertIn('ok:', self.answer('check-create', '--by', 'flow', '--repo', '.', branch, self.root))
        self.assert_refused(['check-create', '--by', 'flow', '--repo', '.', branch, fix], 'must start from qa')


class TestCheckCommit(Base):
    """The commit lock."""

    def test_the_branch_on_its_recorded_base(self):
        """Each type on its own base passes."""
        for branch, base in (('feat/x', 'developer'), ('fix-qa/x', 'qa'), ('fix-main/x', 'main'),
                             ('fix-qa-abcdef1/x', 'developer'), ('fix-main-abcdef1/x', 'qa')):  # fmt: skip
            self.assertIn('ok:', self.answer('check-commit', '--repo', '.', branch, base))

    def test_a_name_of_another_base_is_refused(self):
        """A clone of developer whose branch became fix-qa/, and the other way round."""
        self.assert_refused(['check-commit', '--repo', '.', 'fix-qa/x', 'developer'],
                            'fix-qa/x is a fix-qa/<slug> branch, based on qa, but this clone was opened from '
                            'developer')  # fmt: skip
        self.assert_refused(['check-commit', '--repo', '.', 'feat/x', 'main'], 'based on developer')

    def test_the_pre_adoption_base_counts_only_without_developer(self):
        """main recorded for an ordinary branch: allowed while the repository has no developer."""
        self.drop('developer')
        self.assertIn('ok:', self.answer('check-commit', '--repo', '.', 'feat/x', 'main'))
        self.assert_refused(['check-commit', '--repo', '.', 'fix-qa/x', 'main'], 'based on qa')

    def test_a_commit_on_a_permanent_branch_is_refused(self):
        """developer, qa, main, master."""
        for branch in ('developer', 'qa', 'main', 'master'):
            self.assert_refused(['check-commit', '--repo', '.', branch, 'developer'], f'{branch} is a permanent')

    def test_an_unknown_name_is_refused(self):
        """The name must be of the flow."""
        self.assert_refused(['check-commit', '--repo', '.', 'Feat/x', 'developer'], 'matches no branch type')


class TestCheckMerge(Base):
    """The merge lock: the destination and only the branch's own commits."""

    def test_an_ordinary_branch_into_developer(self):
        """Its own commits pass."""
        work = self.repo.chain(self.dev, 2)[-1]
        self.set('feat/x', work)
        self.assertIn('2 commit(s) of its own', self.answer('check-merge', '--repo', '.', 'feat/x', 'developer'))

    def test_the_branch_is_read_from_the_remote_when_not_local(self):
        """A branch only on the remote-tracking ref is judged too; none at all is refused."""
        self.set('origin/feat/x', self.repo.commit(self.dev), 'refs/remotes/')
        self.assertIn('ok:', self.answer('check-merge', '--repo', '.', 'feat/x', 'developer'))
        self.assert_refused(['check-merge', '--repo', '.', 'feat/y', 'developer'], 'feat/y is not a branch')
        self.assert_refused(['check-merge', '--repo', '.', '--remote', '', 'feat/x', 'developer'], 'not a branch')

    def test_another_destination_is_refused(self):
        """feat/ never enters qa; fix-qa/ never enters developer; a permanent never merges as work."""
        self.set('feat/x', self.dev)
        self.assert_refused(['check-merge', '--repo', '.', 'feat/x', 'qa'], 'feat/x enters developer only, never qa')
        self.assert_refused(['check-merge', '--repo', '.', 'fix-qa/x', 'developer'], 'enters qa only')
        self.assert_refused(['check-merge', '--repo', '.', 'developer', 'main'], 'only by /promote')

    def test_before_the_adoption_an_ordinary_branch_enters_main(self):
        """No developer: main is the destination."""
        self.drop('developer')
        self.drop('qa')
        self.set('feat/x', self.repo.commit(self.root))
        self.assertIn('into main', self.answer('check-merge', '--repo', '.', 'feat/x', 'main'))
        self.assert_refused(['check-merge', '--repo', '.', 'feat/x', 'developer'], 'enters main only')

    def test_a_missing_destination_is_named(self):
        """fix-qa/ in a repository with no qa."""
        self.drop('qa')
        self.assert_refused(['check-merge', '--repo', '.', 'fix-qa/x', 'qa'], 'the repository has no qa')

    def test_a_qa_fix_carrying_a_commit_of_developer_is_refused(self):
        """The fix made on developer by mistake brings developer's work into qa."""
        fix = self.repo.commit(self.dev)
        self.set('fix-qa/x', fix)
        self.assert_refused(['check-merge', '--repo', '.', 'fix-qa/x', 'qa'],
                            f'carries 1 commit(s) of developer that qa does not have ({self.dev[:12]})',
                            'git cherry-pick')  # fmt: skip
        clean = self.repo.commit(self.root)
        self.set('fix-qa/x', clean)
        self.assertIn('1 commit(s) of its own', self.answer('check-merge', '--repo', '.', 'fix-qa/x', 'qa'))

    def test_many_foreign_commits_are_listed_short(self):
        """Three shown, the rest as ..."""
        many = self.repo.chain(self.dev, 4)
        self.set('developer', many[-1])
        self.set('fix-main/x', self.repo.commit(many[-1]))
        self.assert_refused(['check-merge', '--repo', '.', 'fix-main/x', 'main'], 'carries 5 commit(s) of developer',
                            ' ...)')  # fmt: skip

    def test_master_counts_like_a_permanent_when_present(self):
        """A commit of master in an ordinary branch is foreign; an absent master is left out."""
        other = self.repo.commit(self.root)
        self.set('master', other)
        self.set('feat/x', self.repo.commit(self.dev, other))
        self.assert_refused(['check-merge', '--repo', '.', 'feat/x', 'developer'], 'of master')

    def test_a_way_down_brings_its_fix_and_nothing_else_of_the_upper_branch(self):
        """fix-qa-<sha>/: the commits reachable from <sha> pass; a later qa commit is refused; <sha> must be held."""
        fix = self.repo.commit(self.root)
        later = self.repo.commit(fix)
        self.set('qa', later)
        branch = f'fix-qa-{fix[:7]}/x'
        self.set(branch, self.repo.commit(self.dev, fix))
        self.assertIn('into developer', self.answer('check-merge', '--repo', '.', branch, 'developer'))
        self.set(branch, self.repo.commit(self.dev, later))
        self.assert_refused(['check-merge', '--repo', '.', branch, 'developer'], 'carries 1 commit(s) of qa')
        self.set(branch, self.repo.commit(self.dev))
        self.assert_refused(['check-merge', '--repo', '.', branch, 'developer'], f'does not hold {fix[:7]}',
                            'the fix it takes down from qa')  # fmt: skip

    def test_a_production_fix_way_down_into_qa(self):
        """fix-main-<sha>/ into qa: the fix of main passes, developer's work does not."""
        fix = self.repo.commit(self.root)
        self.set('main', fix)
        branch = f'fix-main-{fix[:8]}/x'
        self.set(branch, self.repo.commit(self.root, fix))
        self.assertIn('into qa', self.answer('check-merge', '--repo', '.', branch, 'qa'))
        self.set(branch, self.repo.commit(fix, self.dev))
        self.assert_refused(['check-merge', '--repo', '.', branch, 'qa'], 'of developer')


class TestCheckRef(Base):
    """A direct move of a ref."""

    def test_permanent_branches_never_move_directly(self):
        """Creation, move and deletion of developer, qa, main, master."""
        for name in ('developer', 'qa', 'main', 'master'):
            for old, new in ((ZERO, ONE), (ONE, TWO), (ONE, ZERO)):
                self.assert_refused(['check-ref', f'refs/heads/{name}', old, new], f'{name} is a permanent branch',
                                    'only /merge, /promote and /bugfix move it')  # fmt: skip

    def test_tags(self):
        """A new tag: only the flow; a move or a deletion: never."""
        self.assert_refused(['check-ref', 'refs/tags/v1.2.0', ZERO, ONE], 'is created only by the flow')
        self.assert_refused(['check-ref', 'refs/tags/v1.2.0', ONE, TWO], 'a published tag never moves')
        self.assert_refused(['check-ref', 'refs/tags/v1.2.0', ONE, ZERO], 'never moves nor goes')

    def test_other_refs_are_allowed(self):
        """A work branch, a remote-tracking ref, a short sha."""
        self.assertEqual(self.answer('check-ref', 'refs/heads/feat/x', ZERO, ONE), 'ok: refs/heads/feat/x')
        self.assertIn('ok:', self.answer('check-ref', 'refs/heads/qa/x', 'abcd', ZERO))
        self.assertIn('ok:', self.answer('check-ref', 'refs/remotes/origin/main', ONE, TWO))

    def test_usage_errors(self):
        """A short ref name, a sha that is not hex, a nothing."""
        for argv in (['qa', ONE, TWO], ['refs/heads/x', 'xyz', TWO], ['refs/heads/x', ONE, '']):
            code, _, _ = self.run_main('check-ref', *argv)
            self.assertEqual(code, gf.EXIT_USAGE, argv)


class TestTable(Base):
    """The readable table."""

    def test_the_table_lists_every_type(self):
        """One row per type, the permanents, the versions and the scope."""
        out = self.answer('table')
        self.assertIn('| `developer`, `qa`, `main` | permanent |', out)
        self.assertIn('| `fix-qa/<slug>` | fix-qa | the last version of `qa` | `qa` |', out)
        self.assertIn('the tip of `developer` (`main` before the adoption)', out)
        self.assertIn('| `fix-main-<sha>/<slug>` | fix-main-down | the tip of `qa` | `qa` |', out)
        self.assertIn('`vX.Y.Z-rc.N`', out)
        self.assertIn('never `ai-workspace-migration/*`', out)
        self.assertIn('Scope: Every repository of projects/', out)

    def test_the_table_lists_the_kinds(self):
        """product-urgent-fixes BR-4: each kind with its permanent branches, its types and its promotion."""
        out = self.answer('table')
        self.assertIn('Kinds of repository:', out)
        self.assertIn('- project: every repository of projects/', out)
        self.assertIn(
            '- custom: custom/ itself, the repository of the POCs custom/pocs and of the tools custom/tools', out
        )
        self.assertIn('Permanent branches `developer`, `main`; branch types `<type>/<slug>`.', out)
        promotion = 'a final tag, no candidate, no qa; a type repository: a tag <item>/vX.Y.Z per item changed since'
        self.assertIn(f'developer -> main by /promote main <target> ({promotion} its last tag)', out)


class TestKind(Base):
    """product-urgent-fixes BR-4: the kind of a repository, and the branch types it takes."""

    def test_the_kind_of_a_repository(self):
        """custom/, the repository of a type and an item path (pocs-tools-type-repos decision 5) are custom, any other
        path a project; nothing is read."""
        for repo in (
            'custom',
            'custom/',
            'custom/pocs',
            'custom/tools/',
            'custom/pocs/cache-test',
            'custom/tools/log-viewer/',
        ):
            self.assertEqual(self.answer('kind', repo), 'custom', repo)
        for repo in ('billing-api', 'acme/billing-api', 'custom/x', 'custom/pocs/a/b', 'customs'):
            self.assertEqual(self.answer('kind', repo), 'project', repo)

    def test_custom_takes_only_ordinary_branches(self):
        """A fix-qa/ or fix-main/ branch of the kind custom is refused, naming its flow; an ordinary one starts from
        developer when it has one, from main before the adoption."""
        for branch in ('fix-qa/cache-miss', 'fix-main/cache-miss'):
            self.assert_refused(['check-create', '--kind', 'custom', branch], 'is not of the flow of custom/',
                                'developer, main', '/promote main <target>')  # fmt: skip
            self.assert_refused(['start', '--repo', 'r', '--kind', 'custom', branch], 'is not of the flow')
            self.assert_refused(['base', '--kind', 'custom', branch], 'is not of the flow')
        self.assertEqual(self.answer('check-create', '--kind', 'custom', 'feat/x'), 'ok: feat/x may be created by open')
        self.assertEqual(self.answer('start', '--repo', 'r', '--kind', 'custom', 'feat/x'), f'developer {self.dev} tip')
        self.drop('developer')
        self.assertEqual(self.answer('start', '--repo', 'r', '--kind', 'custom', 'feat/x'),
                         f'main {self.root} pre-adoption')  # fmt: skip
        self.assertEqual(self.answer('base', '--kind', 'project', 'fix-qa/x'), 'qa')

    def test_an_unknown_kind_is_a_usage_error(self):
        """--kind names a kind of the table."""
        code, _, err = self.run_main('base', '--kind', 'poc', 'feat/x')
        self.assertEqual(code, gf.EXIT_USAGE)
        self.assertIn('--kind is one of project, custom, not poc', err)

    def test_a_table_of_kinds_of_the_wrong_shape_refuses(self):
        """No kinds, a kind without its fields or with a type the table lacks, no default kind."""
        table = json.loads(Path(gf.FLOW_FILE).read_text())
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = os.path.join(folder.name, 'git-flow.json')
        cases = [
            (lambda d: d.pop('kinds'), 'kinds'),
            (lambda d: d['kinds']['custom'].pop('types'), 'kind custom: types missing or wrong'),
            (lambda d: d['kinds']['custom']['types'].append('hotfix'), 'kind custom: hotfix missing or wrong'),
            (lambda d: d['kinds']['custom']['permanents'].append('release'), 'kind custom: release missing'),
            (lambda d: d['kinds']['project'].update(pattern='^x$'), 'project must be the one kind with no pattern'),
        ]
        for change, part in cases:
            data = json.loads(json.dumps(table))
            change(data)
            Path(path).write_text(json.dumps(data))
            code, _, err = self.run_main('kind', 'custom', flow_file=path)
            self.assertEqual(code, gf.EXIT_REFUSED, part)
            self.assertIn(part, err)


class TestDescent(Base):
    """bugfix-flow BR-7 and BR-8: the descent tag from the table, and when a way down is done."""

    def test_the_descent_tag_and_its_parse(self):
        """down/<tag> from the table, in both series; parsed back to the version tag; anything else refused."""
        self.assertEqual(self.answer('descent', 'v1.4.8-rc.1'), 'down/v1.4.8-rc.1')
        self.assertEqual(self.answer('descent', 'vm1.4.8-rc.1'), 'down/vm1.4.8-rc.1')
        self.assertEqual(self.answer('descent', '--parse', 'down/vm1.4.8-rc.1'), 'vm1.4.8-rc.1')
        self.assert_refused(['descent', '--parse', 'v1.4.8-rc.1'], 'v1.4.8-rc.1 is no descent tag')
        self.assert_refused(['descent', '--parse', 'down/'], 'is no descent tag')
        self.assertEqual(self.run_main('descent', ' v1')[0], gf.EXIT_USAGE)
        flow = gf.load_flow()
        self.assertEqual(flow.version_kind('qa'), 'candidate')
        self.assertEqual(flow.version_kind('main'), 'final')
        self.assertIsNone(flow.version_kind('developer'))
        self.assertEqual(flow.versioned(), ['qa', 'main'])
        self.assertIn('down/*', flow.not_versions)
        self.assertIn('Descent tag: `down/<tag>`.', self.answer('table'))

    def test_a_table_without_or_with_a_wrong_descent(self):
        """No descent: none to print, nothing parsed; a format without <tag> once, or a version kind not in the list,
        refuses the table."""
        table = json.loads(Path(gf.FLOW_FILE).read_text())
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = os.path.join(folder.name, 'git-flow.json')
        data = json.loads(json.dumps(table))
        data['versions'].pop('descent')
        Path(path).write_text(json.dumps(data))
        self.assertIsNone(gf.load_flow(path).descent_source('down/v1.0.0'))
        code, _, err = self.run_main('descent', 'v1.0.0', flow_file=path)
        self.assertEqual(code, gf.EXIT_REFUSED)
        self.assertIn('no descent tag format', err)
        for change, part in (
            (lambda d: d['versions'].update(descent='down/'), 'descent must hold <tag> once'),
            (lambda d: d['versions'].update(descent='<tag>'), 'descent must hold <tag> once'),
            (lambda d: d['permanents']['qa'].update(version='rc'), 'permanent qa: version is candidate or final'),
        ):
            data = json.loads(json.dumps(table))
            change(data)
            Path(path).write_text(json.dumps(data))
            code, _, err = self.run_main('kind', 'custom', flow_file=path)
            self.assertEqual(code, gf.EXIT_REFUSED, part)
            self.assertIn(part, err)

    def test_a_way_down_is_done_by_ancestry_or_by_its_descent_tag(self):
        """qa in developer: done; a fix on qa, not in developer: pending until down/<its last version> exists; never
        by content; a branch the repository lacks: done; a name that is no permanent branch: usage."""
        self.assertEqual(
            self.answer('way-down', '--repo', 'r', '--remote', 'origin', 'qa', 'developer'), 'done: qa is in developer'
        )
        fix = self.repo.commit(self.root)
        self.set('qa', fix)
        self.set('v1.4.8-rc.1', fix, 'refs/tags/')
        code, out, _ = self.run_main('way-down', '--repo', 'r', '--remote', 'origin', 'qa', 'developer')
        self.assertEqual((code, out), (1, 'pending: qa is not in developer and there is no down/v1.4.8-rc.1'))
        squash = self.repo.commit(self.dev)
        self.set('developer', squash)
        self.assertEqual(self.run_main('way-down', '--repo', 'r', '--remote', 'origin', 'qa', 'developer')[0], 1)
        self.set('down/v1.4.8-rc.1', squash, 'refs/tags/')
        self.assertEqual(self.answer('way-down', '--repo', 'r', '--remote', 'origin', 'qa', 'developer'),
                         'done: down/v1.4.8-rc.1 exists: the way down of v1.4.8-rc.1 was made')  # fmt: skip
        self.drop('v1.4.8-rc.1', 'refs/tags/')
        self.drop('down/v1.4.8-rc.1', 'refs/tags/')
        code, out, _ = self.run_main('way-down', '--repo', 'r', '--remote', 'origin', 'qa', 'developer')
        self.assertEqual((code, out), (1, 'pending: qa is not in developer (no version on qa)'))
        self.drop('qa')
        self.assertEqual(self.answer('way-down', '--repo', 'r', '--remote', 'origin', 'qa', 'developer'), 'done: no qa')
        self.assertEqual(self.answer('way-down', '--repo', 'r', '--remote', 'origin', 'main', 'qa'), 'done: no qa')
        self.assertEqual(
            self.run_main('way-down', '--repo', 'r', '--remote', 'origin', 'qa', 'feat/x')[0], gf.EXIT_USAGE
        )
        self.assertEqual(self.run_main('way-down', '--repo', 'r', 'qa', 'developer')[0], gf.EXIT_USAGE)

    def test_a_way_down_is_done_by_the_descent_tag_of_any_series_of_the_version_commit(self):
        """The upper's last version commit tagged in two series (v0.2.1-rc.1 and vm0.2.1-rc.1): pending names both
        descent tags; only down/vm0.2.1-rc.1 present: done; a descent tag of another commit counts not."""
        fix = self.repo.commit(self.root)
        self.set('qa', fix)
        self.set('v0.2.1-rc.1', fix, 'refs/tags/')
        self.set('vm0.2.1-rc.1', fix, 'refs/tags/')
        code, out, _ = self.run_main('way-down', '--repo', 'r', '--remote', 'origin', 'qa', 'developer')
        self.assertEqual(code, 1)
        self.assertIn('there is no down/v', out)
        self.assertIn('down/v0.2.1-rc.1', out)
        self.assertIn('down/vm0.2.1-rc.1', out)
        self.set('down/vm0.2.0', self.dev, 'refs/tags/')
        self.assertEqual(self.run_main('way-down', '--repo', 'r', '--remote', 'origin', 'qa', 'developer')[0], 1)
        self.set('down/vm0.2.1-rc.1', self.dev, 'refs/tags/')
        self.assertEqual(self.answer('way-down', '--repo', 'r', '--remote', 'origin', 'qa', 'developer'),
                         'done: down/vm0.2.1-rc.1 exists: the way down of vm0.2.1-rc.1 was made')  # fmt: skip


@unittest.skipUnless(shutil.which('git'), 'needs git')
class TestRealGit(unittest.TestCase):
    """The class that reads a real repository, on a throwaway one."""

    def setUp(self):
        """A repository with main tagged v1.0.0, qa one candidate ahead, developer one more."""
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = os.path.join(self.tmp.name, 'billing-api')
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
        self.git('init', '-q', '-b', 'main', self.path)
        self.git('-C', self.path, 'commit', '-q', '--allow-empty', '-m', 'base')
        self.git('-C', self.path, 'tag', '-a', '-m', 'v1.0.0', 'v1.0.0')
        self.git('-C', self.path, 'switch', '-q', '-c', 'qa')
        self.git('-C', self.path, 'commit', '-q', '--allow-empty', '-m', 'rc')
        self.git('-C', self.path, 'tag', 'v1.1.0-rc.1')
        self.git('-C', self.path, 'tag', 'ai-workspace-migration/0.2.0')
        self.git('-C', self.path, 'switch', '-q', '-c', 'developer')
        self.git('-C', self.path, 'commit', '-q', '--allow-empty', '-m', 'work')

    def git(self, *args):
        """Runs git; returns its stdout, stripped."""
        return subprocess.run(['git', *args], check=True, capture_output=True, text=True).stdout.strip()

    def sha(self, rev):
        """The commit of a revision."""
        return self.git('-C', self.path, 'rev-parse', f'{rev}^{{commit}}')

    def test_tags_at_reads_every_tag_of_a_commit(self):
        """tags_at: the annotated and lightweight tags of the commit, through a tag object too, the excluded patterns
        left out."""
        self.git('-C', self.path, 'tag', '-a', '-m', 'vm1.1.0-rc.1', 'vm1.1.0-rc.1', 'qa')
        repo = gf.Git(self.path)
        excludes = ['ai-workspace-migration/*', 'down/*']
        self.assertEqual(repo.tags_at('refs/tags/v1.1.0-rc.1^{commit}', excludes), ['v1.1.0-rc.1', 'vm1.1.0-rc.1'])
        self.assertEqual(repo.tags_at('refs/tags/vm1.1.0-rc.1^{commit}', excludes), ['v1.1.0-rc.1', 'vm1.1.0-rc.1'])
        self.assertEqual(repo.tags_at('refs/heads/main', excludes), ['v1.0.0'])

    def test_the_reads(self):
        """commit, last_tag (annotated and lightweight, excluded patterns), rev_list, is_ancestor."""
        repo = gf.Git(self.path)
        self.assertEqual(repo.commit('refs/heads/qa'), self.sha('qa'))
        self.assertIsNone(repo.commit('refs/heads/nope'))
        self.assertEqual(repo.commit('refs/tags/v1.0.0'), self.sha('main'))
        self.assertEqual(repo.last_tag('qa', ['ai-workspace-migration/*']), 'v1.1.0-rc.1')
        self.assertEqual(repo.last_tag('main', []), 'v1.0.0')
        self.git('-C', self.path, 'tag', '-d', 'v1.0.0')
        self.assertIsNone(repo.last_tag('main', []))
        self.assertEqual(
            repo.rev_list(self.sha('developer'), self.sha('main')), [self.sha('developer'), self.sha('qa')]
        )
        self.assertEqual(len(repo.rev_list(self.sha('developer'))), 3)
        self.assertTrue(repo.is_ancestor(self.sha('main'), self.sha('developer')))
        self.assertFalse(repo.is_ancestor(self.sha('developer'), self.sha('main')))
        with self.assertRaises(gf.Refused):
            repo.rev_list('nope')

    def test_start_on_a_real_repository(self):
        """fix-qa/ from the candidate, the checkpoint tag left out; fix-main/ from the annotated tag's commit."""
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(gf.main(['start', '--repo', self.path, 'fix-qa/x']), gf.EXIT_OK)
            self.assertEqual(gf.main(['start', '--repo', self.path, 'fix-main/x']), gf.EXIT_OK)
        self.assertEqual(out.getvalue().splitlines(),
                         [f'qa {self.sha("qa")} tag=v1.1.0-rc.1', f'main {self.sha("main")} tag=v1.0.0'])  # fmt: skip

    def test_not_a_repository_or_no_git(self):
        """--repo of a plain folder is a usage error; git that cannot start is a refusal."""
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(gf.main(['start', '--repo', self.tmp.name, 'feat/x']), gf.EXIT_USAGE)
        self.assertIn('--repo is not a git repository', err.getvalue())
        with mock.patch.object(gf.subprocess, 'run', side_effect=OSError('no git')):
            with self.assertRaises(gf.Refused):
                gf.Git(self.path)


@unittest.skipUnless(shutil.which('git'), 'needs git')
class TestContent(unittest.TestCase):
    """The content half of the merge lock, on throwaway repositories: main at v1.0.0, qa one candidate ahead, developer
    two commits ahead of qa (app.txt and lib.txt, three changed lines each)."""

    def setUp(self):
        """The repository, with git isolated from the machine's configuration."""
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = os.path.join(self.tmp.name, 'billing-api')
        env = {'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_CONFIG_NOSYSTEM': '1', 'GIT_AUTHOR_NAME': 't',
               'GIT_AUTHOR_EMAIL': 't@example.com', 'GIT_COMMITTER_NAME': 't',
               'GIT_COMMITTER_EMAIL': 't@example.com'}  # fmt: skip
        patcher = mock.patch.dict(os.environ, env)
        patcher.start()
        self.addCleanup(patcher.stop)
        subprocess.run(['git', 'init', '-q', '-b', 'main', self.path], check=True, capture_output=True)
        lines = [f'line {n}' for n in range(1, 21)]
        self.commit('base', {'app.txt': lines, 'lib.txt': lines, 'notes.txt': lines})
        self.git('tag', '-a', '-m', 'v1.0.0', 'v1.0.0')
        self.git('switch', '-q', '-c', 'qa')
        self.commit('rc', {'rc.txt': ['rc']})
        self.git('tag', 'v1.1.0-rc.1')
        self.git('switch', '-q', '-c', 'developer')
        self.d1 = self.commit('dev app', {'app.txt': self.edit(lines, 3, 'app')})
        self.d2 = self.commit('dev lib', {'lib.txt': self.edit(lines, 12, 'lib')})

    def git(self, *args):
        """Runs git in the repository; returns its stdout, stripped."""
        done = subprocess.run(['git', '-C', self.path, *args], check=True, capture_output=True, text=True)
        return done.stdout.strip()

    @staticmethod
    def edit(lines, at, word):
        """The lines with three of them, from at, rewritten with word."""
        return lines[:at] + [f'{word} {n}' for n in range(3)] + lines[at + 3 :]

    def read(self, name):
        """The lines of a file of the working tree."""
        return Path(self.path, name).read_text(encoding='utf-8').splitlines()

    def commit(self, message, files):
        """Writes the files and commits them; returns the sha."""
        for name, lines in files.items():
            Path(self.path, name).write_text(''.join(f'{line}\n' for line in lines), encoding='utf-8')
        self.git('add', '-A')
        self.git('commit', '-q', '-m', message)
        return self.git('rev-parse', 'HEAD')

    def branch(self, name, start):
        """Creates a branch at start and switches to it."""
        self.git('switch', '-q', '-c', name, start)

    def check(self, branch, destination):
        """check-merge of the branch: (exit code, stdout, stderr)."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = gf.main(['check-merge', '--repo', self.path, branch, destination])
        return code, out.getvalue().strip(), err.getvalue().strip()

    def assert_carries(self, branch, destination, *parts):
        """The branch is refused with each part in the one-line reason."""
        code, out, err = self.check(branch, destination)
        self.assertEqual((code, out), (gf.EXIT_REFUSED, ''), err)
        self.assertEqual(len(err.splitlines()), 1, err)
        for part in parts:
            self.assertIn(part, err)

    def assert_passes(self, branch, destination):
        """The branch enters its destination."""
        code, out, err = self.check(branch, destination)
        self.assertEqual(code, gf.EXIT_OK, err)
        self.assertIn(f'ok: {branch} into {destination}', out)

    def test_a_cherry_pick_of_developer_into_a_qa_fix_is_refused(self):
        """The same change as developer's commit, under another sha: refused, naming both commits and the way out."""
        self.branch('fix-qa/login-null', 'qa')
        self.commit('own fix', {'notes.txt': self.edit(self.read('notes.txt'), 0, 'fix')})
        self.git('cherry-pick', self.d1)
        self.assert_carries('fix-qa/login-null', 'qa', 'carries 1 commit(s) of developer that qa does not have',
                            'by their content', f'is the same change as {self.d1[:12]} of developer',
                            'start it again from git-flow.py start', 'git cherry-pick of its own commits')  # fmt: skip

    def test_a_cherry_pick_with_other_spaces_and_context_is_refused(self):
        """Whitespace and the lines around the change do not hide it (patch-id or the same change blocks)."""
        self.branch('fix-qa/login-null', 'qa')
        lines = self.read('app.txt')
        lines[0], lines[10] = 'other context', 'more context'
        self.commit('own', {'app.txt': lines})
        changed = self.edit(lines, 3, 'app')
        changed[3] = '  app   0'
        self.commit('by hand', {'app.txt': changed})
        self.assert_carries('fix-qa/login-null', 'qa', f'is the same change as {self.d1[:12]} of developer')

    def test_a_cherry_pick_of_main_into_an_ordinary_branch_is_refused(self):
        """A production fix that has not gone down, cherry-picked into feat/: refused as a commit of main."""
        self.git('switch', '-q', 'main')
        fix = self.commit('prod fix', {'notes.txt': self.edit(self.read('notes.txt'), 15, 'prod')})
        self.branch('feat/login-null', 'developer')
        self.git('cherry-pick', fix)
        self.assert_carries('feat/login-null', 'developer', 'carries 1 commit(s) of main that developer does not have',
                            f'is the same change as {fix[:12]} of main')  # fmt: skip

    def test_a_squash_of_two_developer_commits_into_a_qa_fix_is_refused(self):
        """git merge --squash developer and one commit: it holds the whole change of both."""
        self.branch('fix-qa/login-null', 'qa')
        self.git('merge', '-q', '--squash', 'developer')
        self.git('commit', '-q', '-m', 'squashed')
        self.assert_carries('fix-qa/login-null', 'qa', 'carries 2 commit(s) of developer', 'holds the whole change of')
        self.git('reset', '-q', '--hard', 'qa')
        self.git('merge', '-q', '--squash', 'developer')
        self.commit('squashed with more', {'notes.txt': self.edit(self.read('notes.txt'), 6, 'more')})
        self.assert_carries('fix-qa/login-null', 'qa', 'holds the whole change of')

    def test_the_branchs_own_commits_cherry_picked_on_a_fresh_start_pass(self):
        """The way out of a refusal: start again and cherry-pick only the branch's own commits."""
        self.branch('fix-qa/old', 'qa')
        own = [self.commit('fix 1', {'notes.txt': self.edit(self.read('notes.txt'), 0, 'fix')}),
               self.commit('fix 2', {'app.txt': self.edit(self.read('app.txt'), 15, 'fix')})]  # fmt: skip
        self.git('cherry-pick', self.d1)
        self.assert_carries('fix-qa/old', 'qa', 'by their content')
        self.branch('fix-qa/login-null', 'qa')
        self.git('cherry-pick', *own)
        self.assert_passes('fix-qa/login-null', 'qa')
        self.branch('feat/login-null', 'developer')
        self.git('cherry-pick', *own)
        self.assert_passes('feat/login-null', 'developer')

    def test_a_small_change_that_matches_by_chance_passes(self):
        """A commit of fewer than three changed lines only counts as the same change, never inside a larger one."""
        self.git('switch', '-q', 'developer')
        small = self.commit('one line', {'notes.txt': self.read('notes.txt') + ['import os']})
        self.branch('fix-qa/login-null', 'qa')
        self.commit('own', {'notes.txt': self.edit(self.read('notes.txt'), 4, 'own') + ['import os']})
        self.assert_passes('fix-qa/login-null', 'qa')
        self.branch('fix-qa/other', 'qa')
        self.git('cherry-pick', small)
        self.assert_carries('fix-qa/other', 'qa', f'is the same change as {small[:12]}')

    def test_a_way_down_carrying_exactly_its_fix_passes(self):
        """fix-qa-<sha>/ holds the qa fix (its range is left out of both sides, so its own commit is no copy of qa's)
        and an adjustment of its own; a later qa fix cherry-picked in is refused."""
        self.git('switch', '-q', 'qa')
        fix = self.commit('qa fix', {'notes.txt': self.edit(self.read('notes.txt'), 8, 'qafix')})
        later = self.commit('later qa fix', {'rc.txt': ['rc', 'later', 'qa', 'fix']})
        branch = f'fix-qa-{fix[:7]}/login-null'
        self.branch(branch, 'developer')
        self.git('merge', '-q', '--no-edit', fix)
        self.assert_passes(branch, 'developer')
        self.commit('adjust', {'notes.txt': self.edit(self.read('notes.txt'), 8, 'adjusted')})
        self.assert_passes(branch, 'developer')
        self.git('cherry-pick', later)
        self.assert_carries(branch, 'developer', 'carries 1 commit(s) of qa', f'{later[:12]} of qa')

    def test_change_blocks_and_holds(self):
        """The blocks of a log text, a binary patch included; holds by runs of a block of the same file."""
        text = '\n'.join([
            'commit ' + ONE, '', 'diff --git a/x b/x', '--- a/x', '+++ b/x', '@@ -1,3 +1,3 @@', ' a', '-b', '+B  b',
            '\\ No newline at end of file', '+  ', ' c', '-d', 'diff --git a/y b/y', 'GIT binary patch', 'literal 3',
            'abc', '', 'literal 0', 'commit ' + TWO, '',
        ])  # fmt: skip
        blocks = gf.change_blocks(text)
        self.assertEqual(blocks[ONE], [('diff --git a/x b/x', ('-b', '+Bb')), ('diff --git a/x b/x', ('-d',)),
                                       ('diff --git a/y b/y', ('~literal 3', '~abc')),
                                       ('diff --git a/y b/y', ('~literal 0',))])  # fmt: skip
        self.assertEqual(blocks[TWO], [])
        big = [('f', ('-a', '-b', '+c', '+d', '+e')), ('g', ('+z',))]
        self.assertEqual(gf.holds(big, [('f', ('-b', '+c', '+d'))]), 'holds the whole change of')
        self.assertEqual(gf.holds(big, [('g', ('-b', '+c', '+d'))]), '')
        self.assertEqual(gf.holds(big, [('f', ('-a', '+c', '+d'))]), '')
        self.assertEqual(gf.holds(big, [('f', ('+c', '+d'))]), '')
        self.assertEqual(gf.holds(big, list(reversed(big))), 'is the same change as')
        self.assertEqual(gf.holds(big, []), '')


if __name__ == '__main__':
    unittest.main()
