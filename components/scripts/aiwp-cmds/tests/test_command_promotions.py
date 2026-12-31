"""Tests of promote and prove: what the command adds to the publication component (the forms of each layout, the proof,
the closing checks, the plan file, the lock folder, the plan rows, the close program, a production left halfway), the
pull request of a protected branch and the orders of a session, with stand-ins and no repository made
(command_support.py). Everything runs in temporary folders; the other half of Publications: test_command_fixes.py.

Run: python3 -I components/scripts/aiwp-cmds/tests/test_command_promotions.py [<TestCase>[.<test>]...]
"""

import datetime
import io
import json
import os
import shutil
import sys
import unittest
from contextlib import redirect_stderr
from unittest import mock

TESTS = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path[:0] = [TESTS, os.path.join(os.path.dirname(TESTS), 'lib')]

import caller  # noqa: E402
import down_steps  # noqa: E402
import order_bridge  # noqa: E402
import pr_bridge  # noqa: E402
import promote_program  # noqa: E402
import release  # noqa: E402
import release_basics  # noqa: E402
import release_closing  # noqa: E402
import release_context  # noqa: E402
import release_log  # noqa: E402
import release_plans  # noqa: E402
import release_programs  # noqa: E402
import release_steps  # noqa: E402

# isort: split
from command_support import COMMAND, PUBLICATION_COMPONENT, PUBLICATION_LEFT_OUT, PublicationLab, run  # noqa: E402

SPENDS = (
    'import sys\nprint("published: x")\nprint("order spent: line 2 of " + sys.argv[sys.argv.index("--order") + 1])\n'
)


class Publications(PublicationLab):
    """promote and prove: what the command adds to the publication component: the forms, the order, the plan file,
    the lock folder."""

    def orders_file(self, *lines):
        """The session's file of promote orders, with the lines given."""
        folder = os.path.join(self.root, '.history', 'merge-orders', 'promote')
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, 'sess-1')
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(''.join(f'{line}\n' for line in lines))
        return path

    def test_usage_errors(self):
        """The forms of a given repository and of a root: exit 2, nothing run."""
        self.fails(2, 'usage: promote qa|main --plan', 'promote')
        self.fails(2, 'usage: promote qa|main --plan', 'promote', 'staging')
        self.fails(2, 'usage: promote qa <project>...', 'promote', 'qa')
        self.fails(2, 'usage: promote qa --open <project>...', 'promote', 'qa', '--open')
        self.fails(2, '--test goes with prove', 'promote', 'qa', 'acme', '--test', 'make')
        self.fails(2, 'unknown option: --fast', 'promote', 'qa', '--open', 'acme', '--fast')
        self.fails(2, '--major needs a repo', 'promote', 'qa', '--open', 'acme', '--major')
        self.fails(2, 'unknown option: --lock', 'promote', 'qa', 'acme', '--lock', 'a=b')
        self.fails(2, 'usage: promote main <project>...', 'promote', 'main')
        self.fails(2, 'usage: promote main --open <project>...', 'promote', 'main', '--open')
        self.fails(2, 'promote main takes no --major', 'promote', 'main', '--open', 'acme', '--major', 'acme')
        self.fails(2, '--rc needs <repo>=<value>', 'promote', 'main', '--open', 'acme', '--rc', 'acme')
        self.fails(2, '--lock needs <repo>=<value>', 'promote', 'main', 'acme', '--lock', '=make')
        self.fails(2, 'unknown option: --rc', 'promote', 'main', 'acme', '--rc', 'a=v1.0.0-rc.1')
        self.fails(2, '--untested goes with prove', 'promote', 'main', 'acme', '--untested', 'acme')
        self.fails(2, 'usage: promote qa|main --plan', 'prove', 'acme', 'abc')
        self.fails(2, 'usage: promote qa|main --plan', 'prove', 'acme', 'abc', '--test', ' ')
        self.data['caller']['publication']['version']['by'] = 'session'
        self.save()
        said = 'usage: promote qa|main --open | promote qa|main <work> <sha>'
        self.fails(2, said, 'promote', 'qa', 'acme')
        self.fails(2, said, 'promote', 'main', '--open', 'x')
        self.fails(2, said, 'promote', 'main', 'w', '--rc')
        self.fails(2, said, 'prove', 'w')
        said = 'usage: bugfix plan|publish|down|analyze <work> | bugfix migration <work> <subcommand>'
        self.fails(2, said, 'bugfix')
        self.fails(2, said, 'bugfix', 'nope', 'w')
        self.fails(2, said, 'bugfix', 'down', 'w', 'x')
        self.fails(2, said, 'bugfix', 'analyze', 'w', 'x')
        self.fails(2, said, 'bugfix', 'plan', '--x')
        self.fails(2, said, 'bugfix', 'plan', 'a', 'b')
        said = 'usage: bugfix regularize <upper> <lower> (a pair of the way down: '
        self.fails(2, said, 'bugfix', 'regularize', 'qa')
        self.fails(2, said, 'bugfix', 'regularize', 'acme', 'qa', 'developer')
        self.fails(2, '--test goes with prove: aiwp-cmds.sh prove w <sha>', 'bugfix', 'publish', 'w', '--test', 'a=b')
        self.data['caller']['publication']['version']['by'] = 'program'
        self.save()
        said = 'usage: bugfix plan|down|analyze <work> | bugfix publish <work> [--test <repo>=<command>]...'
        self.fails(2, said, 'bugfix', 'publish', 'w', '--x')
        pair = 'usage: bugfix regularize <repo> <upper> <lower> (a pair of the way down: '
        self.fails(2, pair, 'bugfix', 'regularize', 'qa', 'developer')
        self.fails(2, pair, 'bugfix', 'regularize', 'acme', '--x', 'developer')
        self.fails(2, said, 'bugfix', 'plan', 'w', '--test', 'a=b')
        self.fails(2, '--test needs <repo>=<command>', 'bugfix', 'publish', 'w', '--test', 'a=')
        self.fails(2, '--untested needs <repo>', 'bugfix', 'publish', 'w', '--untested')

    def test_the_work_of_a_fix_is_a_name_first(self):
        """A <work> the profile's work_name does not match is a usage error of every form of bugfix, before the order
        or the fix is read; the word help of a layout of programs is the usage of bugfix, exit 0."""
        self.data['work_name'] = {'pattern': '^[0-9]{4}-[0-9]{2}-[0-9]{2}-[a-z0-9]+(-[a-z0-9]+)*$',
                                  'default': 'date-slug'}  # fmt: skip
        self.save()
        said = '<work> must be <yyyy-mm-dd>-<kebab-slug>: not-a-work'
        for words in (['plan'], ['publish'], ['down'], ['analyze'], ['migration', 'status']):
            self.fails(2, said, 'bugfix', words[0], 'not-a-work', *words[1:])
        self.data['caller']['publication']['version']['by'] = 'program'
        self.save()
        done = self.cmds('bugfix', 'help')
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn('bugfix plan|down|analyze <work>', done.stdout)
        self.data['caller']['publication']['version']['by'] = 'session'
        self.save()
        self.fails(2, 'usage: bugfix plan|publish|down|analyze <work>', 'bugfix', 'help')

    def test_a_wrong_publication(self):
        """A publication of the wrong shape is a usage error of the profile."""
        self.data['caller']['publication']['version'] = {'by': 'person', 'run': ['x']}
        self.save()
        self.fails(2, "the caller's publication is", 'status')

    def test_the_usage_of_each_layout(self):
        """The usage names the forms of the profile's version; the production is among them."""
        done = self.cmds('--help')
        self.assertIn('prove <repo> <sha> --test <command> | --untested', done.stdout)
        self.assertIn('promote main --open <project>... [--rc <repo>=<tag>]... [--lock <repo>=<command>]...',
                      done.stdout)  # fmt: skip
        self.assertNotIn('prove <work> <sha>', done.stdout)
        self.assertIn(' [--at <revision>] [--create]\n        The adoption of qa.', done.stdout)
        self.assertNotIn('promote main <target>...', done.stdout)
        self.assertIn('bugfix publish <work> [--test <repo>=<command>]... [--untested <repo>]...', done.stdout)
        for text in ('bugfix down <work>', 'bugfix analyze <work>', 'bugfix regularize <repo> <upper> <lower>',
                     'prove <path work>[/<name>] <sha> --test <command>',
                     'bugfix migration <work> create|'):  # fmt: skip
            self.assertIn(text, done.stdout)
        self.data['caller']['publication']['version']['by'] = 'session'
        self.save()
        done = self.cmds('promote', '--help')
        self.assertIn('prove <work> <sha>', done.stdout)
        self.assertIn('promote qa|main <work> <sha>', done.stdout)
        self.assertIn('bugfix publish <work>\n', done.stdout)
        self.assertIn('bugfix regularize <upper> <lower>\n', done.stdout)
        self.assertIn('prove <path work> <sha>\n', done.stdout)
        self.assertNotIn('--untested', done.stdout)

    def test_an_untested_proof_is_never_passed_on_a_rerun(self):
        """An untested proof is spent once a publication checked its commit or an open named it again; a proof that
        ran stays; a new prove --untested counts again."""
        log = os.path.join(self.top, 'promote-qa.log')

        def write(*items):
            with open(log, 'w', encoding='utf-8') as handle:
                handle.writelines(json.dumps(item) + '\n' for item in items)

        untested = {'step': 'recorded', 'run': 'plan untested', 'sha': 'abc', 'target': 'p'}
        ran = {'step': 'recorded', 'run': 'plan', 'sha': 'abc', 'target': 'p'}
        tested = {'step': 'tested', 'run': 'promote', 'sha': 'abc'}
        write(untested)
        self.assertEqual(release_log.proven(log, 'abc'), untested)
        write(untested, tested)
        self.assertIsNone(release_log.proven(log, 'abc'))
        write(ran, tested)
        self.assertEqual(release_log.proven(log, 'abc'), ran)
        write(untested, tested, untested)
        self.assertEqual(release_log.proven(log, 'abc'), untested)
        write(untested, {'step': 'version', 'run': 'promote main', 'sha': 'abc'})
        self.assertIsNone(release_log.proven(log, 'abc'))

    def test_the_closing_check_of_a_promotion(self):
        """Each repository asked to publication check with --local and --clean, the commit on each branch given and its
        tags on it; a pending line said with the path when named, alone otherwise; the paths with something pending
        returned, a passing one left out."""
        ctx = mock.Mock(flow=lambda src: f'{src}.json', pub=lambda *words: ['pub', *words])
        late = 'pending: abc is not on the local branch qa (def)\n'
        said = {'/p/a': (1, f'{late}closing check: failed (1 pending)\n', ''),
                '/p/b': (0, 'closing check: passed\n', '')}  # fmt: skip
        asked = []

        def captured(words):
            asked.append(words)
            return said[words[2]]

        repos = [('projects/a', '/p/a', 'v1.1.0-rc.1', 'abc'), ('projects/b', '/p/b', 'v2.0.0-rc.1', 'bcd')]
        with (
            mock.patch.object(release_closing, 'captured', captured),
            mock.patch('sys.stdout', new=io.StringIO()) as out,
        ):
            missing = release_closing.promotion_closing(ctx, repos, ('qa', 'developer'), True)
        self.assertEqual(missing, ['projects/a'])
        self.assertEqual(asked[0], ['pub', 'check', '/p/a', '--flow', '/p/a.json', '--local', '--clean', '--branch',
                                    'qa=abc', '--branch', 'developer=abc', '--tag', 'v1.1.0-rc.1=abc'])  # fmt: skip
        self.assertEqual(out.getvalue(), f'pending: projects/a: {late[len("pending: ") :]}')
        with (
            mock.patch.object(release_closing, 'captured', captured),
            mock.patch('sys.stdout', new=io.StringIO()) as out,
        ):
            missing = release_closing.promotion_closing(ctx, repos[:1], ('qa',), False)
        self.assertEqual((missing, out.getvalue()), (['projects/a'], late))
        with mock.patch.object(release_closing, 'captured', captured), mock.patch('sys.stdout', new=io.StringIO()):
            release_closing.promotion_closing(ctx, repos[1:], ['main', ('developer', 'ddd')], False, ('--down',))
        self.assertEqual(asked[-1][5:], ['--local', '--clean', '--branch', 'main=bcd', '--branch', 'developer=ddd',
                                         '--tag', 'v2.0.0-rc.1=bcd', '--down'])  # fmt: skip

    def test_the_closing_check_of_a_promotion_of_the_root(self):
        """qa: developer and qa at the commit, its tags on it; main: main at the commit it published (the tip of main
        when main took it by a pull request) and developer as the remote holds it, with no way down pending; something
        pending: "closing check: failed", then refused."""
        ctx = mock.Mock(root='/r', remote='origin')
        asked, found, tips = [], [], {'main': 'fff', 'developer': 'ddd'}

        def closing(_ctx, repos, branches, named, more=()):
            asked.append((repos, branches, named, more))
            return found

        with (
            mock.patch.object(release_closing, 'promotion_closing', closing),
            mock.patch.object(release_closing, 'fetch'),
            mock.patch.object(release_closing, 'remote_tip', lambda _src, _remote, name: tips[name]),
            mock.patch.object(release_closing, 'git', lambda *words: mock.Mock(returncode=1)),
            mock.patch('sys.stdout', new=io.StringIO()) as out,
            redirect_stderr(io.StringIO()) as heard,
        ):
            self.assertIsNone(release_closing.session_closing(ctx, 'w', 'qa', 'v1-rc.1 vm1-rc.1', 'abc'))
            found = ['w']
            with self.assertRaises(release_basics.Exit) as stopped:
                release_closing.session_closing(ctx, 'w', 'main', 'v1 vm1', 'abc')
        self.assertEqual(stopped.exception.code, 1)
        self.assertEqual(asked[0], ([('w', '/r', 'v1-rc.1 vm1-rc.1', 'abc')], ['developer', 'qa'], False, ()))
        self.assertEqual(asked[1], ([('w', '/r', 'v1 vm1', 'fff')], ['main', ('developer', 'ddd')], False, ('--down',)))
        self.assertEqual(out.getvalue(), 'closing check: failed\n')
        said = 'the promotion to main stands, published and its order spent, but the closing check found what is'
        self.assertEqual(heard.getvalue(), f'error: {said} pending (above): settle it there\n')

    def test_the_closing_check_after_a_production_or_a_fix(self):
        """flow_closing: each repository fetched, each branch it has checked at the tip the remote holds, with --down
        when asked, and the tags given on their commit; fix_closing: by program the target and the branches below it
        and the tags the fix decided on its version commit (today's --tag), refused naming the repositories; by session
        developer alone, said by "closing check: failed"; a dry run checks nothing; production_closing: main, qa and
        developer of each repository published or closed, refused naming the repositories."""
        ctx = mock.Mock(remote='origin', by='program', dry_run=False, command='aiwp-cmds.sh',
                        publication={'flow': {'branches': ['developer', 'qa', 'main']}},
                        shown=lambda src: f'p{src}')  # fmt: skip
        tips = {('/a', 'main'): 'm1', ('/a', 'qa'): 'q1', ('/a', 'developer'): 'd1', ('/b', 'developer'): 'd2'}
        asked, found = [], []

        def closing(_ctx, repos, branches, named, more=()):
            asked.append((repos, list(branches), named, more))
            return [path for path, *_rest in repos if path in found]

        fetched = []
        with (
            mock.patch.object(release_closing, 'promotion_closing', closing),
            mock.patch.object(
                release_closing, 'git', lambda *words, **_kw: fetched.append(words) or mock.Mock(returncode=0)
            ),
            mock.patch.object(release_closing, 'remote_tip', lambda src, _remote, name: tips.get((src, name), '')),
            mock.patch.object(down_steps, 'fix_tags', return_value=['v1.0.1', 'vm1.0.1']),
            mock.patch.object(down_steps, 'fix_state', return_value={'commit': 'c1'}),
        ):
            found = ['projects/a']
            missing = release_closing.flow_closing(ctx, [('projects/a', '/a'), ('projects/b', '/b')],
                                           ('main', 'qa', 'developer'), True, down=True)  # fmt: skip
            self.assertEqual(missing, ['projects/a'])
            pairs = [('main', 'm1'), ('qa', 'q1'), ('developer', 'd1')]
            self.assertEqual(asked[0], ([('projects/a', '/a', '', '')], pairs, True, ('--down',)))
            self.assertEqual(asked[1][1], [('developer', 'd2')])
            self.assertIn(('/a', 'fetch', '-q', 'origin'), fetched)
            release_closing.flow_closing(ctx, [('projects/a', '/a')], ('main',), True, tags={'/a': ('v1.0.1', '')})
            self.assertEqual(asked[-1][0], [('projects/a', '/a', '', '')])  # no commit: no tag to check
            found, heard = ['p/a'], io.StringIO()
            with redirect_stderr(heard), self.assertRaises(release_basics.Exit) as stopped:
                down_steps.fix_closing(ctx, 'w', [({}, '/a')], 'qa')
            self.assertEqual(stopped.exception.code, 1)
            self.assertEqual(asked[-1][:2], ([('p/a', '/a', 'v1.0.1 vm1.0.1', 'c1')], [('developer', 'd1'),
                                                                                    ('qa', 'q1')]))  # fmt: skip
            self.assertIn('the fix stands, but its closing check found what is pending (above) in p/a: settle it, and '
                          'aiwp-cmds.sh bugfix down w again ends it', heard.getvalue())  # fmt: skip
            ctx.by, found, heard = 'session', ['w'], io.StringIO()
            with (mock.patch('sys.stdout', new=io.StringIO()) as out, redirect_stderr(heard),
                  self.assertRaises(release_basics.Exit)):  # fmt: skip
                down_steps.fix_closing(ctx, 'w', [({}, '/a')], 'qa')
            self.assertEqual((asked[-1][1:], out.getvalue()), (([('developer', 'd1')], False, ('--down',)),
                                                               'closing check: failed\n'))  # fmt: skip
            self.assertEqual(asked[-1][0], [('w', '/a', '', '')])  # the down of the root checks no tag, as today
            self.assertIn('the fix stands, but its closing check found what is pending (above): settle it, and '
                          'aiwp-cmds.sh bugfix down w again ends it', heard.getvalue())  # fmt: skip
            ctx.dry_run, count = True, len(asked)
            self.assertFalse(down_steps.fix_closing(ctx, 'w', [({}, '/a')], 'qa'))
            self.assertEqual(len(asked), count)
        publish = [('projects/a', '/a', 'v1.0.1', 'c1', 'plan', False, {})]
        closes = [('projects/b', '/b', 'v2.0.0', 'c2')]
        with mock.patch.object(release_closing, 'flow_closing', return_value=[]) as closing:
            release_closing.production_closing(ctx, publish, closes)
        closing.assert_called_once_with(ctx, [('projects/a', '/a'), ('projects/b', '/b')], ('main', 'qa', 'developer'),
                                        True, down=True)  # fmt: skip
        heard = io.StringIO()
        with (mock.patch.object(release_closing, 'flow_closing', return_value=['projects/b']), redirect_stderr(heard),
              self.assertRaises(release_basics.Exit)):  # fmt: skip
            release_closing.production_closing(ctx, publish, closes)
        self.assertIn('the production stands, but the closing check found what is pending (above) in projects/b: '
                      'settle it, and the promotion to main again goes on from where it stopped',
                      heard.getvalue())  # fmt: skip

    def test_resumes_its_own_halfway(self):
        """A dry run refused only by the publication this same one left halfway (its words and the order's target)
        goes on; another publication left halfway does not."""
        said = ('refused: a publication to origin was left halfway (promote --to main --ref abc --tag v1.0.1 '
                '--order-target main): finish it first\n')  # fmt: skip
        words = ['promote', '/r', '--flow', 'f', '--to', 'main', '--ref', 'abc', '--tag', 'v1.0.1', '--close']
        self.assertTrue(release_steps.resumes(said, words, 'main'))
        self.assertFalse(release_steps.resumes(said, [*words[:7], 'abd', *words[8:]], 'main'))
        self.assertFalse(release_steps.resumes(said, words, 'qa'))
        self.assertFalse(release_steps.resumes('refused: something else\n', words, 'main'))

    def test_the_plan_file_is_made_of_the_command_alone(self):
        """The same command, the same file; another command, another; --untested its own, which runs nothing."""
        folder = os.path.join(self.top, 'lock')
        one, again = release_plans.write_plan(folder, 'make test'), release_plans.write_plan(folder, 'make test')
        other, none = release_plans.write_plan(folder, 'make check'), release_plans.write_plan(folder, None)
        self.assertEqual(one, again)
        self.assertEqual(len({one, other, none}), 3)
        self.assertTrue(os.access(one, os.X_OK))
        with open(one, encoding='utf-8') as handle:
            self.assertIn('\nmake test\n', handle.read())
        self.assertEqual(run([none, '/']).returncode, 0)
        self.assertEqual(os.path.basename(os.path.dirname(one)), 'plans')

    def test_the_lock_folder_of_a_repository(self):
        """The key: the path from the root with its base left out, "/" written "--"; the root: its folder name."""
        profile = caller.Profile(self.profile)
        merges = os.path.join(self.root, '.work', 'merges')
        for rel, key in (('projects/acme/billing-api', 'acme--billing-api'), ('data/tools/x', 'data--tools--x'),
                         ('data', 'data'), ('.', 'root')):  # fmt: skip
            self.assertEqual(
                release_context.lock_folder(profile, os.path.join(self.root, rel)), os.path.join(merges, key)
            )

    def test_a_lock_folder_that_cannot_be_made(self):
        """The call is refused, exit 1, naming the folder from the root, before any lock is taken or anything runs."""
        ctx = self.context()
        ctx.held = False
        merges = os.path.join(self.root, '.work', 'merges')
        os.makedirs(merges)
        os.chmod(merges, 0o555)
        self.addCleanup(os.chmod, merges, 0o755)
        heard = io.StringIO()
        with (mock.patch.object(release.subprocess, 'run') as ran, redirect_stderr(heard),
              self.assertRaises(release_basics.Exit) as stopped):  # fmt: skip
            ctx.under_locks([os.path.join(self.root, 'projects', 'acme')], 'promote qa', ['promote', 'qa', 'acme'])
        self.assertEqual(stopped.exception.code, 1)
        self.assertIn('refused: could not create .work/merges/acme for the lock of the repository', heard.getvalue())
        ran.assert_not_called()

    def test_the_plan_rows(self):
        """The columns of the release plan."""
        rows = release_plans.plan_rows('projects/a\ta\tselected\tpromote\tv1.1.0-rc.1\t1.1.0-rc.1\tabc\t\twhy\n\n')
        self.assertEqual(rows, [{'path': 'projects/a', 'project': 'a', 'role': 'selected', 'action': 'promote',
                                 'tag': 'v1.1.0-rc.1', 'label': '1.1.0-rc.1', 'sha': 'abc', 'components': '',
                                 'why': 'why'}])  # fmt: skip

    def test_the_plan_rows_of_main(self):
        """The columns of the production's plan."""
        line = 'projects/a\ta\tselected\tjoin\tv1.1.0\t1.1.0\tabc\tv1.1.0-rc.2\tdef\tyes\t-\tpackage-lock.json\twhy'
        rows = release_plans.plan_rows(line + '\n', 'main')
        self.assertEqual(rows, [{'path': 'projects/a', 'project': 'a', 'role': 'selected', 'action': 'join',
                                 'tag': 'v1.1.0', 'label': '1.1.0', 'sha': 'abc', 'rc': 'v1.1.0-rc.2', 'main': 'def',
                                 'proof': 'yes', 'maps': '-', 'lock': 'package-lock.json', 'why': 'why'}])  # fmt: skip

    def test_the_target_of_a_proof(self):
        """A commit the production's log names (its version commit, or one whose proof it waits for) is proven
        against main; any other, against qa."""
        ctx = self.context()
        src = os.path.join(self.root, 'projects', 'acme')
        log = ctx.log(src, 'main')
        os.makedirs(os.path.dirname(log))
        with open(log, 'w', encoding='utf-8') as handle:
            handle.write(json.dumps({'step': 'version', 'sha': 'a' * 40, 'target': 'v1.1.0'}) + '\n')
            handle.write(json.dumps({'step': 'recorded', 'sha': 'b' * 40, 'run': release_log.DUE}) + '\n')
            handle.write(json.dumps({'step': 'recorded', 'sha': 'c' * 40, 'run': 'plan'}) + '\n')
        self.assertEqual([release_log.proof_target(ctx, src, sha * 40) for sha in 'abcd'], ['main', 'main', 'qa', 'qa'])
        self.assertEqual(os.path.basename(log), 'promote-main.log')

    def test_the_lockfile_commands_are_kept(self):
        """A --lock given is kept for the next call of the production; one given again wins."""
        ctx = self.context()
        repos = [('projects/acme', os.path.join(self.root, 'projects', 'acme'))]
        self.assertEqual(release_programs.lock_commands(ctx, repos, {}), {})
        self.assertEqual(
            release_programs.lock_commands(ctx, repos, {'projects/acme': 'npm i'}), {'projects/acme': 'npm i'}
        )
        self.assertEqual(release_programs.lock_commands(ctx, repos, {}), {'projects/acme': 'npm i'})
        self.assertEqual(
            release_programs.lock_commands(ctx, repos, {'projects/acme': 'pnpm i'}), {'projects/acme': 'pnpm i'}
        )

    def test_the_close_program(self):
        """The close program runs the version program's close with the three arguments of publication, then the
        label, the date, the maps and the lockfile command of its row, each quoted."""
        ctx = self.context()
        row = {'label': '1.1.0', 'maps': 'projects/b=1.0.0-rc.1=1.0.0'}
        path = release_programs.close_program(ctx, '/w/projects/a', row, "npm i --prefix 'x'")
        self.assertTrue(os.access(path, os.X_OK))
        with open(path, encoding='utf-8') as handle:
            last = handle.read().splitlines()[-1]
        self.assertTrue(last.startswith('exec python3 '), last)
        self.assertIn(' close "$1" "$2" "$3" 1.1.0 ', last)
        self.assertTrue(last.endswith(" projects/b=1.0.0-rc.1=1.0.0 'npm i --prefix '\"'\"'x'\"'\"''"), last)
        with open(
            release_programs.close_program(ctx, '/w/b', {'label': '1.0.0', 'maps': ''}, None), encoding='utf-8'
        ) as handle:
            self.assertTrue(handle.read().endswith(f' 1.0.0 {release_basics.today()} -\n'))
        # A production left halfway goes on with the close program its first call wrote, whatever its row says.
        resumed = release_programs.close_program(
            ctx, '/w/projects/a', {'action': 'resume', 'label': '', 'maps': '-'}, None
        )
        self.assertEqual(resumed, path)
        with open(path, encoding='utf-8') as handle:
            self.assertEqual(handle.read().splitlines()[-1], last)

    def test_a_production_left_halfway_goes_on(self):
        """A production whose push stopped at developer (main of the remote at its logged version commit, which the
        publication checked, its tag not there): the plan's stop line of that repository goes, its row resumes at the
        logged tag and commit; another stop stays, and a tag on the remote, main elsewhere or a version commit the
        publication never checked resume nothing."""
        ctx = self.context()
        sha, other = 'a' * 40, 'b' * 40
        items = [{'step': 'version', 'run': 'promote main', 'target': 'v1.0.1', 'sha': sha},
                 {'step': 'recorded', 'sha': sha}, {'step': 'tested', 'sha': sha}]  # fmt: skip
        tips, tags = {'main': sha}, {}
        said = ('stop: projects/acme/billing-api: qa is not in developer: a way down is pending; tell the human\n'
                'stop: projects/acme/billing-web: another reason\n')  # fmt: skip
        rows = [{'path': 'projects/acme/billing-api', 'action': 'stop', 'tag': '', 'sha': ''},
                {'path': 'projects/acme/billing-web', 'action': 'stop', 'tag': '', 'sha': ''}]  # fmt: skip
        sources = {'projects/acme/billing-api': os.path.join(self.root, 'projects', 'acme', 'billing-api')}
        with (
            mock.patch.object(promote_program, 'read_log', lambda _path: items),
            mock.patch.object(promote_program, 'remote_tip', lambda _src, _remote, name: tips.get(name, '')),
            mock.patch.object(promote_program, 'rev', lambda _src, name: tags.get(name, '')),
        ):
            got, left, resumed = promote_program.production_resumed(ctx, rows, said, sources)
            self.assertEqual(resumed, 1)
            self.assertEqual([(row['action'], row['tag'], row['sha']) for row in got],
                             [('resume', 'v1.0.1', sha), ('stop', '', '')])  # fmt: skip
            self.assertEqual(left, 'stop: projects/acme/billing-web: another reason\n')
            src = sources['projects/acme/billing-api']
            self.assertEqual(promote_program.production_left(ctx, src), ('v1.0.1', sha))
            tags['refs/tags/v1.0.1'] = sha
            self.assertIsNone(promote_program.production_left(ctx, src))
            tags.clear()
            tips['main'] = other
            self.assertIsNone(promote_program.production_left(ctx, src))
            tips['main'] = sha
            items.pop()
            self.assertIsNone(promote_program.production_left(ctx, src))

    def test_the_pull_request_program(self):
        """pr_bridge runs the profile's program with gh's arguments in the repository, its output on stdout and its
        exit code its own; with no program named, gh; a wrong call is a usage error that runs nothing."""
        repo = os.path.join(self.top, 'repo')
        os.makedirs(repo)
        self.write('gh.py', 'import os, sys\nprint(os.getcwd() + " " + " ".join(sys.argv[1:4]))\nsys.exit(3)\n')
        self.data['caller']['publication']['pull_request'] = [sys.executable, os.path.join(self.top, 'gh.py')]
        self.save()
        bridge = [sys.executable, '-I', '-B', os.path.join(COMMAND, 'lib', 'pr_bridge.py'), '--profile', self.profile]
        done = run([*bridge, repo, 'promote-main/v1.1.0', 'main', 'promote: main to abc v1.1.0'])
        self.assertEqual(done.returncode, 3, done.stderr)
        self.assertEqual(done.stdout, f'{os.path.realpath(repo)} pr create --base\n')
        self.write('gh.py', 'import sys\nprint(sys.argv[1:])\n')
        done = run([*bridge, repo, 'promote-main/v1.1.0', 'main', 'the title'])
        said = ['pr', 'create', '--base', 'main', '--head', 'promote-main/v1.1.0', '--title', 'the title', '--body']
        self.assertTrue(done.stdout.startswith(repr(said)[:-1]), done.stdout)
        self.assertIn('Nothing is tagged before its merge', done.stdout)
        self.assertEqual(run([*bridge, 'relative', 'a', 'b', 'c']).returncode, 2)
        self.assertEqual(run([*bridge, repo, 'a', 'b']).returncode, 2)
        del self.data['caller']['publication']['pull_request']
        self.save()
        self.assertEqual(pr_bridge.words_of(caller.Profile(self.profile)), ['gh'])

    def test_the_route_of_a_protected_branch(self):
        """A repository with the flow's remote gets --pull-request (a script that runs pr_bridge with the profile) and
        the profile's --who; one with none gets nothing."""
        ctx = self.context()
        repo = os.path.join(self.top, 'repo')
        run(['git', 'init', '-q', repo])
        self.assertEqual(ctx.pull_request(repo), [])
        run(['git', '-C', repo, 'remote', 'add', 'origin', os.path.join(self.top, 'remote.git')])
        words = ctx.pull_request(repo)
        self.assertEqual(words[0], '--pull-request')
        self.assertEqual(len(words), 2)
        with open(words[1], encoding='utf-8') as handle:
            text = handle.read()
        self.assertIn('pr_bridge.py --profile ' + self.profile + ' "$@"', text)
        self.assertTrue(os.access(words[1], os.X_OK))
        self.data['caller']['publication']['who'] = 'the owner'
        self.save()
        ctx = self.context()
        self.assertEqual(ctx.pull_request(repo)[2:], ['--who', 'the owner'])
        for wrong in ({'who': 'a\nb'}, {'who': ''}, {'pull_request': 'gh'}, {'github_release': {'run': ['gh']}}):
            self.data['caller']['publication'].update(wrong)
            self.save()
            self.fails(2, "the caller's publication is", 'status')
            self.data['caller']['publication'].pop(next(iter(wrong)))

    def test_the_orders_as_json_lines(self):
        """Line for line: an order its object, a spent line the spent entry of the order before it, the rest notes."""
        path = self.orders_file(
            'order\t2026-12-22T10:00:00Z\tqa',
            'promoted\t2026-12-22T11:00:00Z\tqa',
            'junk',
            'order\t2026-12-22T12:00:00Z\tmerge\t2026-12-22-fix',
            'fixed\tx\ty',
        )
        lines = [json.loads(line) for line in order_bridge.converted(path, 'promote').splitlines()]
        self.assertEqual(lines, [
            {'at': '2026-12-22T10:00:00Z', 'kind': 'promote', 'target': 'qa'},
            {'by': 'qa', 'spent': 1},
            {'note': 'junk'},
            {'at': '2026-12-22T12:00:00Z', 'kind': 'promote', 'target': 'merge', 'work': '2026-12-22-fix'},
            {'note': 'fixed\tx\ty'},
        ])  # fmt: skip
        self.assertIsNone(order_bridge.converted(path + '.none', 'promote'))

    def bridge(self, *words, **env):
        """Runs lib/order_bridge.py with the profile; the session's variable only when given."""
        clean = {k: v for k, v in os.environ.items() if k not in ('SAMPLE_SESSION', 'CLAUDECODE')}
        return run([sys.executable, '-I', '-B', os.path.join(COMMAND, 'lib', 'order_bridge.py'), '--profile',
                    self.profile, *words], env={**clean, **env})  # fmt: skip

    def test_the_order_is_spent_back(self):
        """run: the command gets the order file, said as the session's; once it spends it, the session's file gets
        the spent line; with no order in it, publication refuses and nothing is written."""
        self.write('root/bin/spends.py', SPENDS)
        now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        path = self.orders_file(f'order\t{now}\tqa')
        done = self.bridge('run', 'promote', 'qa', '--what', 'v1.1.0-rc.1', '--', sys.executable,
                           os.path.join(self.root, 'bin', 'spends.py'), SAMPLE_SESSION='sess-1')  # fmt: skip
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stdout.splitlines()[1], 'order spent: line 2 of .history/merge-orders/promote/sess-1')
        with open(path, encoding='utf-8') as handle:
            last = handle.read().splitlines()[-1].split('\t')
        self.assertEqual((last[0], last[2]), ('promoted', 'v1.1.0-rc.1'))
        os.unlink(path)
        parts = os.path.join(self.top, 'parts', 'publication')
        shutil.copytree(PUBLICATION_COMPONENT, parts, ignore=PUBLICATION_LEFT_OUT)
        done = self.bridge('check', 'promote', 'qa', SAMPLE_SESSION='sess-1')
        self.assertEqual(done.returncode, 1)
        self.assertIn('no order promote qa in .history/merge-orders/promote/sess-1', done.stderr)
        self.assertIn('the person types /promote qa in this session', done.stderr)
        self.assertFalse(os.path.exists(path))
        self.orders_file(f'order\t{now}\tmain')
        done = self.bridge('check', 'promote', 'qa', SAMPLE_SESSION='sess-1')
        self.assertIn('the order on line 1 is for main, not qa', done.stderr)
        self.assertEqual(self.bridge('check', 'promote', 'qa').returncode, 1)
        self.assertIn('no SAMPLE_SESSION in this environment', self.bridge('check', 'promote', 'qa').stderr)

    def test_outside_a_session_no_order(self):
        """The profile's locks say no session: check passes saying nothing, run runs the command as it is."""
        self.data['locks'] = {'env': 'CLAUDECODE', 'program': ['python3', '-c', 'raise SystemExit(1)']}
        self.save()
        done = self.bridge('check', 'promote', 'qa')
        self.assertEqual((done.returncode, done.stdout, done.stderr), (0, '', ''))
        done = self.bridge('run', 'promote', 'qa', '--', sys.executable, '-c', 'import sys; print(sys.argv[1:])', 'x')
        self.assertEqual(done.stdout, "['x']\n")

    def test_the_session_is_what_session_env_answers(self):
        """Whether a session runs and its id come from session-env's query, by the components folder of the profile,
        with the variables and the program the profile names: the locks' variable set, a session; else the program's
        exit 1 alone no session, one that cannot run holds; locks with neither, no session; a wrong name, a usage error
        of the profile; an id the query refuses, no order; the component missing, a usage error."""
        profile = caller.Profile(self.profile)
        no = ['python3', '-c', 'raise SystemExit(1)']
        cases = (
            ({'env': 'SAMPLE_LOCK', 'program': no}, {'SAMPLE_LOCK': '1'}, True),
            ({'env': 'SAMPLE_LOCK', 'program': no}, {}, False),
            ({'env': 'SAMPLE_LOCK', 'program': ['python3', '-c', 'raise SystemExit(0)']}, {}, True),
            ({'env': 'SAMPLE_LOCK', 'program': [os.path.join(self.top, 'no-such-program')]}, {}, True),
            ({'env': 'SAMPLE_LOCK'}, {}, False),
            ({}, {}, False),
            (False, {'SAMPLE_LOCK': '1'}, False),
            (True, {}, True),
        )
        for locks, env, runs in cases:
            profile.data['locks'] = locks
            with mock.patch.dict(os.environ):
                os.environ.pop('SAMPLE_LOCK', None)
                os.environ.update(env)
                self.assertEqual(order_bridge.in_session(profile), runs, (locks, env))
        profile.data['locks'] = {'env': 'A B'}
        with self.assertRaises(caller.Usage):
            order_bridge.in_session(profile)
        for value, said in (('sess-1', None), ('', 'no SAMPLE_SESSION in this environment'),
                            ('a/b', 'SAMPLE_SESSION is not a session id')):  # fmt: skip
            with mock.patch.dict(os.environ, {'SAMPLE_SESSION': value}):
                if said is None:
                    self.assertEqual(release.session_of(profile, None), value)
                    continue
                self.assertEqual(release.session_of(profile, None), '')
                with self.assertRaises(caller.Refused) as raised:
                    order_bridge.session_file(profile, 'promote', 'qa', None)
                self.assertIn(said, str(raised.exception))
        self.assertEqual(release.session_of(profile, 'given'), 'given')
        os.unlink(os.path.join(self.top, 'parts', 'session-env', 'session-env.py'))
        with self.assertRaises(caller.Usage):
            release.session_of(profile, None)


if __name__ == '__main__':
    unittest.main()
