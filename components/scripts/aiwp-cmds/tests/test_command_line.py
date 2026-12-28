"""Tests of aiwp-cmds.sh: its command line (the profile, the usage, the session, the dry run, the programs it asks for,
the exit of workbranch) and each command as workbranch gets it, with a stand-in of workbranch that prints its arguments
and no repository made (command_support.py). Everything runs in temporary folders.

Run: python3 -I components/scripts/aiwp-cmds/tests/test_command_line.py [<TestCase>[.<test>]...]
"""

import contextlib
import io
import json
import os
import shutil
import sys
import unittest
from unittest import mock

TESTS = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path[:0] = [TESTS, os.path.join(os.path.dirname(TESTS), 'lib')]

import caller  # noqa: E402

# isort: split
from command_support import SCRIPT, SESSION_ENV, WORKBRANCH, Lab, run  # noqa: E402


class CommandLine(Lab):
    """The options, the usage and the exits."""

    def test_profile_is_required(self):
        """No profile: exit 2; --help alone still answers."""
        done = run(['bash', SCRIPT, 'status'])
        self.assertEqual((done.returncode, done.stderr), (2, 'error: --profile <file> is required (--help)\n'))
        done = run(['bash', SCRIPT, '--help'])
        self.assertEqual(done.returncode, 0)
        self.assertIn('Usage: aiwp-cmds.sh --profile <file>', done.stdout)

    def test_a_wrong_profile(self):
        """A profile that is not there, holds an unknown field or names no components: exit 2."""
        done = run(['bash', SCRIPT, '--profile', os.path.join(self.top, 'none.json'), 'status'])
        self.assertEqual(done.returncode, 2)
        self.data['caller']['other'] = 1
        self.save()
        self.fails(2, "not a field of the profile's caller: other", 'status')
        del self.data['caller']['other']
        self.data['caller']['scripts'] = 'nowhere'
        self.save()
        self.fails(2, 'the components are not in the folder the profile names', 'status')

    def test_usage(self):
        """No command: usage on stderr, exit 2; --help, -h, help and <command> --help: usage on stdout, exit 0."""
        done = self.cmds()
        self.assertEqual((done.returncode, done.stdout), (2, ''))
        usage = done.stderr
        for words in (['--help'], ['-h'], ['help'], ['open', '--help'], ['status', '-h'], ['close', '--help'],
                      ['merged', '--help'], ['drop', '--help']):  # fmt: skip
            done = self.cmds(*words)
            self.assertEqual((done.returncode, done.stdout), (0, usage), words)
        for text in ('About this layout.', '  copy <x>', '  aiwp-cmds.sh status', 'open <type>/<slug> <repo>...',
                     '3 a merge conflict'):  # fmt: skip
            self.assertIn(text, usage)
        self.assertNotIn('\n  apply', usage)
        self.assertNotRegex(usage, r'(?m)^@|\{[a-z]+\}')

    def test_unknown_command(self):
        """An unknown command: the error, then the usage, on stderr, exit 2."""
        done = self.cmds('nope')
        self.assertEqual((done.returncode, done.stdout), (2, ''))
        self.assertTrue(done.stderr.startswith('error: unknown command: nope\nUsage: '))

    def test_publications_are_not_here(self):
        """down, regularize and migration are forms of bugfix now (O-4); promote, prove, bugfix and qa need the
        profile's publication."""
        self.fails(2, 'down is a form of bugfix: bugfix down <work>', 'down', 'x')
        for command in ('regularize', 'migration'):
            self.fails(2, f'{command} is a form of bugfix: bugfix {command}', command, 'x')
        for command in ('promote', 'prove', 'bugfix', 'qa'):
            self.fails(2, 'the profile has no caller.publication', command, 'qa')

    def test_session_and_dry_run(self):
        """--session wins over the variable the profile names; --dry-run goes on to workbranch."""
        self.assertEqual(self.passed('status', 'w'), ['status', 'w'])
        self.assertEqual(self.passed('status', 'w', SAMPLE_SESSION='s1'), ['--session', 's1', 'status', 'w'])
        self.assertEqual(self.passed('status', 'w', SAMPLE_SESSION='not an id'), ['status', 'w'])
        self.assertEqual(self.passed('status', 'w', SAMPLE_SESSION='x' * 129), ['status', 'w'])
        os.unlink(os.path.join(self.top, 'parts', 'session-env', 'session-env.py'))
        self.fails(2, 'the components are not in the folder the profile names', 'status')
        shutil.copy(SESSION_ENV, os.path.join(self.top, 'parts', 'session-env'))
        self.data['caller']['session_env'] = 'a b'
        self.save()
        self.fails(2, 'session_env is no variable name', 'status')
        self.data['caller']['session_env'] = 'SAMPLE_SESSION'
        self.save()
        done = run(['bash', SCRIPT, '--profile', self.profile, '--session', 's2', '--dry-run', 'status'],
                   env={**os.environ, 'SAMPLE_SESSION': 's1'})  # fmt: skip
        self.assertEqual(json.loads(done.stdout)[2:], ['--session', 's2', '--dry-run', 'status'])

    def test_few_programs(self):
        """The command asks for bash, git and python3 alone; without python3 it says so in one line."""
        folder = os.path.join(self.top, 'few')
        os.mkdir(folder)
        for name in ('bash', 'dirname', 'python3'):
            os.symlink(shutil.which(name), os.path.join(folder, name))
        words = [os.path.join(folder, 'bash'), SCRIPT, '--profile', self.profile, 'push', 'w']
        done = run(words, env={'PATH': folder, 'SAMPLE_SESSION': 's1'})
        self.assertEqual((done.returncode, done.stderr), (0, ''))
        self.assertEqual(json.loads(done.stdout)[2:], ['--session', 's1', 'push', 'w'])
        os.unlink(os.path.join(folder, 'python3'))
        done = run(words, env={'PATH': folder})
        self.assertEqual((done.returncode, done.stdout, done.stderr), (1, '', 'error: python3 not found\n'))

    def test_exit_of_workbranch(self):
        """The exit code of workbranch is the command's."""
        for words in (['status'], ['step', 'start', 'w'], ['close', 'w'], ['index', 'next']):
            self.assertEqual(self.cmds(*words, STUB_EXIT='3').returncode, 3, words)


class Commands(Lab):
    """Each command as workbranch gets it."""

    def test_open_gives_every_repository_at_once(self):
        """The repositories as absolute paths, in one call of workbranch; one reached by a link, by its link."""
        api = self.repository('projects/acme/billing-api')
        done = self.cmds('open', 'feat/x', 'acme/billing-api', 'acme/billing-api/', '--work', 'w', '--request', 'r',
                         '--resume')  # fmt: skip
        first, second = done.stdout.splitlines()
        words = json.loads(first)[2:]
        self.assertEqual(words[:3], ['open', 'feat/x', '--repos'])
        self.assertEqual(words[4:], ['--work', 'w', '--request', 'r', '--resume'])
        self.assertEqual(json.loads(second), [api])
        self.assertFalse(os.path.exists(words[3]))

    def test_the_place_of_each_repository(self):
        """In the order given, one repeated kept once: a link that stays below the base folder by where it leads, one
        that leaves it by the link itself."""
        api, web, data = (self.folder(rel) for rel in ('projects/acme/api', 'projects/globex/api', 'data/tools/t'))
        os.symlink(api, os.path.join(self.root, 'projects/same'))
        away = os.path.join(self.root, 'projects/away')
        os.symlink(os.path.join(self.top, 'elsewhere'), away)
        profile = caller.Profile(self.profile)
        with mock.patch.object(caller, 'toplevel', os.path.realpath):
            names = ['acme/api', 'globex/api/', 'data/tools/t', 'same', 'away', 'acme/api']
            found = caller.repositories(profile, names)
        self.assertEqual(found, [api, web, data, away])

    def test_an_item_opens_the_repository_of_its_type(self):
        """A named pattern with "in": an item opens the repository of its type once that is one (its folder line said,
        two items one repository), else its own repository (its own line said once it is found); the refusals of the
        type and of the item take the profile's texts, and a refused item says no line of its own."""
        self.data['caller']['repositories']['named'].update({
            'data/kits': {'hint': '{repo} is none yet', 'missing': '{repo} is none yet'},
            'data/kits/*': {'in': 'data/kits', 'folder': '{repo}: a folder of {in} (clone {clone})',
                            'own': 'attention: {repo} is on its own ({in})', 'hint': '{in} is none yet: --name {name}'},
        })  # fmt: skip
        self.save()
        kits, own = self.folder('data/kits'), self.folder('data/kits/c')
        self.folder('data/kits/d')
        profile, tops = caller.Profile(self.profile), {kits}

        def toplevel(folder):
            """The tops of this case: the folder itself when it is one, else its parent's top (none: None)."""
            real = os.path.realpath(folder)
            return real if real in tops else os.path.dirname(real) if os.path.dirname(real) in tops else None

        def resolved(names):
            """The paths of the names, and what was said on stderr."""
            said = io.StringIO()
            with mock.patch.object(caller, 'toplevel', toplevel), contextlib.redirect_stderr(said):
                found = caller.repositories(profile, names)
            return found, said.getvalue()

        self.assertEqual(resolved(['data/kits/a', 'data/kits/b/', 'data/kits']),
                         ([kits], 'data/kits/a: a folder of data/kits (clone data--kits)\n'
                                  'data/kits/b: a folder of data/kits (clone data--kits)\n'))  # fmt: skip
        tops = {own}
        self.assertEqual(resolved(['data/kits/c']), ([own], 'attention: data/kits/c is on its own (data/kits)\n'))
        refusals = (('data/kits/d', 'data/kits is none yet: --name d'), ('data/kits/none', 'not found: data/kits/none'),
                    ('data/kits', 'data/kits is none yet'))  # fmt: skip
        for name, reason in refusals:
            said = io.StringIO()
            with mock.patch.object(caller, 'toplevel', toplevel), contextlib.redirect_stderr(said):
                with self.assertRaises(caller.Refused) as refused:
                    caller.repositories(profile, [name])
            self.assertEqual((str(refused.exception), said.getvalue()), (reason, ''), name)
        shutil.rmtree(kits)
        with mock.patch.object(caller, 'toplevel', toplevel), self.assertRaises(caller.Refused) as refused:
            caller.repositories(profile, ['data/kits'])
        self.assertEqual(str(refused.exception), 'data/kits is none yet')

    def test_open_one_wrong_repository_opens_none(self):
        """One repository that cannot be opened: workbranch never runs."""
        self.repository('projects/one')
        os.makedirs(os.path.join(self.root, 'projects/plain'))
        os.makedirs(os.path.join(self.root, 'data/tools/t'))
        for code, name, said in ((1, 'gone', 'repo not found: gone'), (2, '../x', '<repo> is a folder relative to'),
                                 (2, '/x', '<repo> is a folder relative to'), (1, 'plain', 'not the root of a git'),
                                 (1, 'data/tools/t', 'data/tools/t is not one yet'),
                                 (1, 'data/tools/none', 'not found: data/tools/none')):  # fmt: skip
            self.fails(code, said, 'open', 'feat/x', 'one', name, 'one')

    def test_open_usage(self):
        """What open refuses before anything runs."""
        self.fails(2, 'open needs <type>/<slug>', 'open')
        self.fails(2, 'open needs at least one <repo>', 'open', 'feat/x')
        self.fails(2, 'unknown option: --nope', 'open', 'feat/x', '--nope')
        self.fails(2, '--request needs a value', 'open', 'feat/x', 'a', '--request')
        self.fails(2, '--new needs a value', 'open', 'feat/x', 'a', '--request', 'r', '--new')

    def test_open_starts_its_request(self):
        """--start-anyway and --new go on to workbranch with --request, which starts the request (G-121) and judges
        how they go together."""
        self.data['repository'] = 'root'
        self.save()
        for words in (['--request', 'r', '--start-anyway'], ['--request', 'r', '--new', '.work/requests/r.md'],
                      ['--start-anyway'], ['--new', 'd.md', '--start-anyway']):  # fmt: skip
            self.assertEqual(self.passed('open', 'feat/x', *words), ['open', 'feat/x', *words])

    def test_a_branch_that_cannot_be_opened(self):
        """A name the flow refuses, or of a type off the profile's list, is a usage error before anything runs."""
        for words in (['open', 'feat/no', 'one'], ['start', 'r', '--branch', 'feat/no']):
            self.fails(2, 'error: refused: by the flow', *words)
        self.data['branch_types'] = ['feat', 'fix']
        self.save()
        self.fails(2, 'error: <type>/<slug> must be one of feat fix, a / and', 'open', 'poc/x', 'one')
        self.fails(2, 'error: refused: by the flow', 'open', 'feat/no', 'one')
        self.assertEqual(self.passed('start', 'r', '--branch', 'fix/x'), ['start', 'r', '--branch', 'fix/x'])

    def test_open_of_the_root(self):
        """A profile whose repository is the root takes no repository."""
        self.data['repository'] = 'root'
        self.save()
        self.assertEqual(self.passed('open', 'feat/x', '--resume'), ['open', 'feat/x', '--resume'])
        self.fails(2, 'open takes one <type>/<slug> here', 'open', 'feat/x', 'a')

    def test_close(self):
        """--discard and --start-over are workbranch's discard and start-over."""
        self.assertEqual(self.passed('close', 'w'), ['close', 'w'])
        self.assertEqual(self.passed('close', 'w', '--discard'), ['discard', 'w'])
        self.assertEqual(self.passed('close', '--start-over', 'w', '--discard'), ['start-over', 'w'])
        self.fails(
            2, '--start-over goes with --discard: close <work> --discard --start-over', 'close', 'w', '--start-over'
        )
        for words in ([], ['w', 'x'], ['w', '--nope']):
            self.fails(2, 'usage: close <work> [--discard [--start-over]]', 'close', *words)

    def test_targets(self):
        """A target from the root, or absolute, is the work and its path; one outside the works is refused."""
        inside = os.path.join(self.root, 'works', 'w', 'api')
        for given in ('w/api', 'works/w/api', inside, inside + '/'):
            self.assertEqual(self.passed('run', given, '--', 'ls', '--help'), ['run', 'w/api', '--', 'ls', '--help'])
        self.fails(1, 'is not a path of a work', 'run', self.root, '--', 'ls')
        for given in (inside + '/deep', 'w/api/deep', '../projects/api'):
            self.fails(1, f'{given} is not a path of a work', 'run', given, '--', 'ls')
        self.data['repository'] = 'root'
        self.save()
        self.fails(2, 'a target is <work> or <work>/<path name>: ../x', 'run', '../x', '--', 'ls')

    def test_run(self):
        """run: its options before --, the command after it untouched."""
        self.assertEqual(self.passed('run', 'w', '--level', '1', '--class', 'code', '--', 'a', 'b c'),
                         ['run', 'w', '--level', '1', '--class', 'code', '--', 'a', 'b c'])  # fmt: skip
        self.fails(2, 'usage: run', 'run', 'w')
        self.fails(2, 'usage: run', 'run', 'w', '--')
        self.fails(2, '--level needs a value', 'run', 'w', '--level')
        self.assertEqual(self.passed('run', 'w', '--level', 'production', '--', 'a')[2:4], ['--level', 'production'])

    def test_push(self):
        """push takes the work, or one path of it."""
        for given in ('w', 'w/api', 'works/w/api'):
            self.assertEqual(self.passed('push', given), ['push', given.removeprefix('works/')])
        self.fails(2, 'usage: push', 'push')
        self.fails(2, 'usage: push', 'push', 'w', 'x')

    def test_merged(self):
        """merged records the sha the gate judged when the profile says where it is; else HEAD."""
        self.assertEqual(self.passed('merged', 'w/api', '--request', 'r'), ['merged', 'w/api', '--request', 'r'])
        self.data['caller']['judged'] = ['.gate-{path}', '.gate-{path}.merged']
        self.save()
        os.makedirs(os.path.join(self.root, 'works/w/api/.git'))
        self.fails(1, 'phase 1 of the gate has not passed for w/api (no works/w/.gate-api)', 'merged', 'w/api')
        stopped = 'import sys\nsys.exit("refused: step2 is not done" if "--dry-run" in sys.argv else 9)\n'
        self.write('parts/workbranch/workbranch.py', stopped)
        self.fails(1, 'refused: step2 is not done\n', 'merged', 'w/api')
        self.write('parts/workbranch/workbranch.py', WORKBRANCH)
        self.write('root/works/w/.gate-api.merged', f'{"a" * 40} developer\n')
        for given in ('w/api', 'w'):
            self.assertEqual(self.passed('merged', given), ['merged', given, '--sha', 'a' * 40])
        self.write('root/works/w/.gate-api', 'nothing\n')
        self.fails(1, 'works/w/.gate-api records no sha', 'merged', 'w/api')
        self.data['merge_refused'] = {'fix-main': 'fix'}
        self.save()
        self.fails(1, 'records no sha', 'merged', 'w/api')
        with mock.patch.object(caller, 'branch_of', return_value='fix-main/login'):
            self.assertEqual(caller.judged(caller.Profile(self.profile), 'w/api'), '')
        self.fails(2, 'usage: merged', 'merged')
        self.fails(2, 'usage: merged', 'merged', 'w', 'x')

    def test_step(self):
        """step: the action, the work, its options."""
        self.assertEqual(self.passed('step', 'done', 'w', '--at', 'api=1', '--request', 'r'),
                         ['step', 'done', 'w', '--at', 'api=1', '--request', 'r'])  # fmt: skip
        self.assertEqual(self.passed('step', 'range', 'w/api', '--json'), ['step', 'range', 'w/api', '--json'])
        self.fails(2, 'usage: step', 'step', 'other', 'w')
        self.fails(2, 'usage: step', 'step', 'start')

    def test_index(self):
        """index goes on as a person's call; a repair is workbranch's; the step of a set goes right after its name."""
        self.assertEqual(self.passed('index', 'show', 'a', '--json'), ['index', '--plain', 'show', 'a', '--json'])
        self.assertEqual(self.passed('index', '--help'), ['index', '--plain', '--help'])
        self.assertEqual(self.passed('index', '--work', 'w', 'next'), ['index', '--work', 'w', '--plain', 'next'])
        self.assertEqual(self.passed('index', 'move', 'a', 'doing', '--repair', '--reason', 'r s'),
                         ['repair', 'a', '--reason', 'r s'])  # fmt: skip
        for words in (['index', 'move', 'a', 'doing', '--repair', '--reason', 'r', '--work', 'works/w'],
                      ['index', '--work', 'w', 'move', 'a', 'doing', '--repair', '--reason', 'r']):  # fmt: skip
            self.assertEqual(self.passed(*words), ['repair', 'a', '--reason', 'r', '--work', 'w'])
        self.fails(2, '--work needs a value', 'index', 'move', 'a', 'doing', '--repair', '--work')
        self.fails(2, 'index needs a command', 'index')
        for words in (['--works', '[]'], ['--doing', '--works=[]']):
            self.fails(2, 'status: --works given twice', 'index', 'status', *words)
        step = ['set', 'a', '--step', 's', 'status=done']
        for words in (step, ['set', '--step', 's', 'a', 'status=done'], ['set', 'a', 'status=done', '--step=s']):
            self.assertEqual(self.passed('index', *words), ['index', '--plain', *step])
        for words in (['set', 'a', 'steps=[]'], ['set', 'a', '--step'], ['set'], ['steps-reset', 'a', '--at', 'x=y'],
                      ['set', 'a', 'ready=true']):  # fmt: skip
            self.assertEqual(self.passed('index', *words), ['index', '--plain', *words])

    def test_the_rest_goes_on(self):
        """start, repair, drop, archive, record, language, leave and _stop-check reach workbranch as they are."""
        for words in (['start', 'r', '--branch', 'feat/x', '--start-anyway'], ['repair', 'r', '--reason', 'x'],
                      ['drop', 'r', '--by', 's'], ['archive', '--days', '3'], ['record', 'w/api', 'a=b'],
                      ['language', 'w'], ['leave', 'w', 'HEAD', '--not', 'x']):  # fmt: skip
            self.assertEqual(self.passed(*words), words)
        self.assertEqual(self.passed('_stop-check'), ['stop-check'])
        self.fails(2, 'usage: drop', 'drop')
        self.fails(2, 'start needs a name', 'start')
        self.fails(2, 'repair needs a name', 'repair')

    def test_the_work_of_a_move(self):
        """drop, archive and repair take the work of --work as every target, from the root or absolute; a reason or a
        substitute that reads --work stays a value."""
        inside = os.path.join(self.root, 'works', 'w')
        for given in ('w', 'works/w', inside, inside + '/'):
            self.assertEqual(self.passed('drop', 'r', '--work', given, '--reason', 'x'),
                             ['drop', 'r', '--work', 'w', '--reason', 'x'])  # fmt: skip
            self.assertEqual(self.passed('archive', '--work', given), ['archive', '--work', 'w'])
            self.assertEqual(self.passed('repair', 'r', '--reason', 'y', '--work', given),
                             ['repair', 'r', '--reason', 'y', '--work', 'w'])  # fmt: skip
        self.assertEqual(self.passed('drop', 'r', '--reason', '--work', '--by', '--work'),
                         ['drop', 'r', '--reason', '--work', '--by', '--work'])  # fmt: skip
        self.fails(2, '--work needs a value', 'archive', '--work')
        self.fails(1, 'is not a path of a work', 'drop', 'r', '--work', self.root)

    def test_side_commands(self):
        """A command of one side is the profile's program, its arguments and --help after its own words."""
        done = self.cmds('copy', 'a b', '--help')
        self.assertEqual(json.loads(done.stdout), [os.path.join(self.root, 'works'), 'a b', '--help'])
        self.fails(2, '--dry-run: copy is a program of its own side', '--dry-run', 'copy')

    def test_words_of_the_profile(self):
        """@<name> in an argv stands for the profile's list of that name; one it lacks is a usage error."""
        self.data['caller']['words'] = {'say': ['python3', '{root}/bin/echo.py', '--to', '{works}']}
        self.data['caller']['commands']['copy']['run'] = ['@say', 'copy']
        self.save()
        works = os.path.join(self.root, 'works')
        self.assertEqual(json.loads(self.cmds('copy', 'x').stdout), ['--to', works, 'copy', 'x'])
        self.data['caller']['commands']['copy']['run'] = ['@other']
        self.save()
        self.fails(2, '@other is not in the words of the profile', 'copy')

    def test_status_says_a_line_once(self):
        """A line of the profile's once is printed the first time only, any other one always, the exit kept."""
        self.data['caller']['once'] = ['not reachable']
        self.save()
        done = self.cmds('status', STUB_SAYS='a\nnot reachable\na\nnot reachable\n not reachable', STUB_EXIT='1')
        self.assertEqual(done.stdout.splitlines()[1:], ['a', 'not reachable', 'a', ' not reachable'])
        self.assertEqual(done.returncode, 1)

    def test_status_of_every_work_ends_with_the_side(self):
        """status with no work runs the profile's status_all programs before the stale requests; with one, none."""
        self.data['caller']['points'] = {'status_all': [['python3', '{root}/bin/echo.py', 'final']]}
        self.save()
        self.assertEqual(self.cmds('status').stdout.splitlines()[1:], ['["final"]'])
        self.assertEqual(self.cmds('status', STUB_SAYS='a\nstale: x', STUB_EXIT='1').stdout.splitlines()[1:],
                         ['a', '["final"]', 'stale: x'])  # fmt: skip
        self.assertEqual(self.cmds('status', 'w').stdout.splitlines()[1:], [])


if __name__ == '__main__':
    unittest.main()
