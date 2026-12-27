"""Tests of aiwp-cmds.sh and lib/: what the command itself adds (usage, parsing, profile, dispatch, bridges), with a
stand-in of workbranch that prints its arguments and no repository made: a link to the one holding this test stands for
one. Everything runs in temporary folders.

Run: python3 -I components/scripts/aiwp-cmds/tests/test_command.py [<TestCase>[.<test>]...]
"""

import datetime
import io
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
COMMAND = os.path.dirname(HERE)
SCRIPT = os.path.join(COMMAND, 'aiwp-cmds.sh')
SESSION_ENV = os.path.join(os.path.dirname(COMMAND), 'session-env', 'session-env.py')
# The publication component as a profile's components hold it: its entry and the package beside it.
PUBLICATION_COMPONENT = os.path.join(os.path.dirname(COMMAND), 'publication')
PUBLICATION_LEFT_OUT = shutil.ignore_patterns('__pycache__', 'tests', '*.sh', '*.md')
PROFILES = {side: os.path.join(COMMAND, 'profiles', f'{side}.json') for side in ('product', 'maintenance')}
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(COMMAND, 'lib'))

import caller  # noqa: E402
import direct  # noqa: E402
import fix_record  # noqa: E402
import index_bridge  # noqa: E402
import order_bridge  # noqa: E402
import pr_bridge  # noqa: E402
import release  # noqa: E402
import scan_bridge  # noqa: E402

WORKBRANCH = """import json, os, sys
words = sys.argv[1:]
out = [json.dumps(words)]
if '--repos' in words:
    out.append(open(words[words.index('--repos') + 1]).read().strip())
print('\\n'.join(out + os.environ.get('STUB_SAYS', '').splitlines()))
sys.exit(int(os.environ.get('STUB_EXIT', '0')))
"""
ECHO = 'import json, sys\nprint(json.dumps(sys.argv[1:]))\nsys.exit("feat/no" in sys.argv and "refused: by the flow")\n'


def run(words, **options):
    """Runs a command with no stdin; returns its CompletedProcess."""
    return subprocess.run(words, capture_output=True, text=True, stdin=subprocess.DEVNULL, check=False, **options)


def run_with(text, words):
    """Runs a command with a text on its stdin; returns its CompletedProcess."""
    return subprocess.run(words, capture_output=True, text=True, input=text, check=False)


class Lab(unittest.TestCase):
    """A root with a stand-in of the components, a works folder and a profile of its own."""

    def setUp(self):
        """Makes the folders and a profile of a given repository with an own data root."""
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.top = os.path.realpath(holder.name)
        self.root = os.path.join(self.top, 'root')
        for folder in ('root/works', 'root/projects', 'root/bin', 'root/data', 'parts/workbranch', 'elsewhere'):
            os.makedirs(os.path.join(self.top, folder))
        self.write('parts/workbranch/workbranch.py', WORKBRANCH)
        os.makedirs(os.path.join(self.top, 'parts', 'session-env'))
        shutil.copy(SESSION_ENV, os.path.join(self.top, 'parts', 'session-env'))
        self.write('root/bin/echo.py', ECHO)
        self.data = {
            'root': 'root', 'works': 'works', 'repository': 'given', 'remote': 'origin', 'bases': ['projects', '.'],
            'data_root': {'in': 'own', 'repository': 'data', 'path': '.'},
            'caller': {
                'scripts': '../parts', 'session_env': 'SAMPLE_SESSION',
                'repositories': {'base': 'projects', 'named': {'data': None, 'data/tools/*': '{repo} is not one yet'}},
                'programs': {'git_flow': 'bin/echo.py', 'index': 'bin/echo.py', 'session_names': 'bin/echo.py'},
                'commands': {'copy': {'run': ['python3', '{root}/bin/echo.py', '{works}'], 'usage': ['copy <x>']},
                             'apply': {'run': ['python3', '{root}/bin/echo.py'], 'usage': []}},
                'usage': {'about': ['About this layout.'], 'examples': ['  {command} status']},
            },
        }  # fmt: skip
        self.save()

    def write(self, rel, text):
        """Writes a file below the temporary folder."""
        with open(os.path.join(self.top, rel), 'w', encoding='utf-8') as handle:
            handle.write(text)

    def save(self):
        """Writes the profile as self.data holds it."""
        self.write('profile.json', json.dumps(self.data))
        self.profile = os.path.join(self.top, 'profile.json')

    def cmds(self, *words, **env):
        """Runs aiwp-cmds.sh with the profile, from a folder that is no part of the layout."""
        clean = {k: v for k, v in os.environ.items() if k != 'SAMPLE_SESSION'}
        return run(['bash', SCRIPT, '--profile', self.profile, *words], cwd=os.path.join(self.top, 'elsewhere'),
                   env={**clean, **env})  # fmt: skip

    def passed(self, *words, **env):
        """The arguments workbranch got after --profile <file>, the call having passed."""
        done = self.cmds(*words, **env)
        self.assertEqual(done.returncode, 0, done.stderr)
        got = json.loads(done.stdout.splitlines()[0])
        self.assertEqual(got[:2], ['--profile', self.profile])
        return got[2:]

    def fails(self, code, said, *words):
        """A call that exits with code, its message on stderr and workbranch never run."""
        done = self.cmds(*words)
        self.assertEqual((done.returncode, done.stdout), (code, ''), done.stderr)
        self.assertIn(said, done.stderr)

    def repository(self, rel):
        """A repository below the root: a link to the one holding this test, read and never written."""
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        os.symlink(run(['git', '-C', HERE, 'rev-parse', '--show-toplevel']).stdout.strip(), path)
        return path

    def folder(self, rel):
        """A folder below the root with a .git of its own, for what only looks for one."""
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.join(path, '.git'))
        return path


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


class Bridges(Lab):
    """What stands between workbranch and the programs of a side."""

    def bridge(self, name, *words, **options):
        """Runs a bridge of lib/ with the profile."""
        return run([sys.executable, '-I', '-B', os.path.join(COMMAND, 'lib', name), '--profile', self.profile, *words],
                   **options)  # fmt: skip

    def test_flow(self):
        """Every command but check-push is the side's program; check-push is the flow component."""
        self.assertEqual(json.loads(self.bridge('flow_bridge.py', 'type', 'feat/x').stdout), ['type', 'feat/x'])
        self.data['caller']['scripts'] = os.path.dirname(COMMAND)
        self.save()
        zero, sha = '0' * 40, 'a' * 40
        ask = ['check-push', '--repo', HERE, 'feat/x', 'refs/heads/feat/x', zero, sha]
        self.assertEqual(self.bridge('flow_bridge.py', *ask).returncode, 0)
        other = ['check-push', '--repo', HERE, '--locks', 'feat/x', 'refs/heads/feat/y', zero, sha]
        done = self.bridge('flow_bridge.py', *other)
        self.assertEqual(done.returncode, 1)
        self.assertIn('only refs/heads/feat/x is pushed, never refs/heads/feat/y', done.stderr)
        self.assertEqual(self.bridge('flow_bridge.py', 'check-push', 'x').returncode, 2)

    def test_a_start_from_before_the_adoption(self):
        """Refused, naming the branch and the base, only where the profile says so; any other start is the program's."""
        self.write(
            'root/bin/flow.py',
            'import sys\nw = sys.argv\n'
            'print("developer" if w[1] == "base" else "main " + "a" * 40 + (" tip" if "fix/x" in w else '
            '" pre-adoption"))\nprint("a note", file=sys.stderr)\nsys.exit(4 if "fix/y" in w else 0)\n',
        )
        self.data['caller']['programs']['git_flow'] = 'bin/flow.py'
        ask = ['start', '--repo', self.root, '--remote', '', '--kind', 'repo']
        given = f'main {"a" * 40} pre-adoption\n'
        for refuse, branch, expected in ((False, 'feat/x', (0, given, 'a note\n')),
                                         (True, 'fix/x', (0, given.replace('pre-adoption', 'tip'), 'a note\n')),
                                         (True, 'fix/y', (4, given, 'a note\n')),
                                         (True, 'feat/x', (1, '', 'refused: feat/x starts from developer, and the '
                                                                  'repository has no developer\n'))):  # fmt: skip
            self.data['caller'].update({'pre_adoption': 'refuse'} if refuse else {})
            self.save()
            done = self.bridge('flow_bridge.py', *ask, branch)
            self.assertEqual((done.returncode, done.stdout, done.stderr), expected)
        self.data['caller']['pre_adoption'] = 'accept'
        self.save()
        self.fails(2, "the caller's pre_adoption is refuse, or absent", 'status')

    def test_flow_never_forces(self):
        """A remote sha the pushed one does not hold is refused; read from the repository holding this test."""
        found = run(['git', '-C', HERE, 'rev-list', '--max-count=2', '--first-parent', 'HEAD']).stdout.split()
        if len(found) < 2:
            self.skipTest('the repository of this test has no two commits')
        new, old = found
        self.data['caller']['scripts'] = os.path.dirname(COMMAND)
        self.save()
        for remote, local, code, said in ((old, new, 0, ''), (new, old, 1, 'a force push'),
                                          ('a' * 40, new, 1, 'fetch it first')):  # fmt: skip
            done = self.bridge('flow_bridge.py', 'check-push', '--repo', HERE, 'feat/x', 'refs/heads/feat/x', remote,
                               local)  # fmt: skip
            self.assertEqual(done.returncode, code, done.stderr)
            self.assertIn(said, done.stderr)

    def test_session_names(self):
        """The works on stdin are the argument of the side's program."""
        done = run([sys.executable, '-I', '-B', os.path.join(COMMAND, 'lib', 'names_bridge.py'), '--profile',
                    self.profile])  # fmt: skip
        self.assertEqual(json.loads(done.stdout), ['works', ''])
        given = '[{"work": "w", "request": "request:r", "clones": ["/works/w/api"]}]'
        bridge = os.path.join(COMMAND, 'lib', 'names_bridge.py')
        done = run_with(given, [sys.executable, '-I', '-B', bridge, '--profile', self.profile])
        self.assertEqual(json.loads(json.loads(done.stdout)[1]), [{'work': 'w', 'request': 'r', 'clones': ['api']}])
        self.assertEqual(index_bridge.with_plain_works(['status', '--works', given, '--json'])[2:],
                         ['[{"work": "w", "request": "r", "clones": ["api"]}]', '--json'])  # fmt: skip
        self.assertEqual(index_bridge.with_plain_works(['list', '--works', given]), ['list', '--works', given])

    def test_scan(self):
        """A program of the profile gets the repository and the range; gitleaks gets them below the mount."""
        self.data['caller']['secret_scan'] = {'command': ['python3', '{root}/bin/echo.py']}
        self.save()
        done = self.bridge('scan_bridge.py', '/x', 'a --not b')
        self.assertEqual((done.returncode, done.stdout, json.loads(done.stderr)), (0, '', ['/x', 'a --not b']))
        self.data['caller']['secret_scan'] = {'command': [os.path.join(self.root, 'bin/none')]}
        self.save()
        self.assertEqual(self.bridge('scan_bridge.py', '/x', 'a').returncode, 2)
        compose = {'compose': 'c.yaml', 'config': 'bin/g.toml', 'mount': '.'}
        for wrong in ({}, {'inside': 'work', 'mount_env': 'ROOT_DIR'}, {'inside': '/scan', 'mount_env': 'a b'}):
            self.data['caller']['secret_scan'] = {**compose, **wrong}
            self.save()
            with self.assertRaises(caller.Usage):
                caller.Profile(self.profile)
        self.data['caller']['secret_scan'] = {**compose, 'inside': '/scan', 'mount_env': 'ROOT_DIR'}
        self.save()
        profile = caller.Profile(self.profile)
        words, env = scan_bridge.words_of(profile, os.path.join(self.root, 'works/w/api'), 'a --not b')
        self.assertEqual(env['ROOT_DIR'], self.root)
        self.assertIn('/scan/works/w/api', words)
        self.assertIn('/scan/bin/g.toml', words)
        with self.assertRaises(caller.Usage):
            scan_bridge.words_of(profile, self.top, 'a')
        for said, code in (('Finding:     REDACTED', 1), ('leaks found: 1', 1), ('image pull failed', 2)):
            done = mock.Mock(returncode=1, stdout=f'{said}\n')
            with mock.patch.object(scan_bridge.subprocess, 'run', return_value=done), mock.patch('sys.stderr') as err:
                got = scan_bridge.main(['--profile', self.profile, os.path.join(self.root, 'works/w/api'), 'a'])
            self.assertEqual(got, code, said)
            self.assertIn(f'{said}\n', [call.args[0] for call in err.write.call_args_list])

    def test_points(self):
        """The programs of a point run in order, one failing not stopping the next; none is a pass."""
        self.assertEqual(self.bridge('points.py', 'status', 'w').returncode, 0)
        self.data['caller']['points'] = {'status': [['python3', '-c', 'raise SystemExit(4)'],
                                                    ['python3', '{root}/bin/echo.py']]}  # fmt: skip
        self.save()
        done = self.bridge('points.py', 'status', 'w', '/p', 'feat/x')
        self.assertEqual((done.returncode, json.loads(done.stdout)), (1, ['w', '/p', 'feat/x']))
        self.assertEqual(self.bridge('points.py', 'other', 'w').returncode, 2)

    def test_index_plain(self):
        """A person's call: the options of its command, the language of status, nothing else changed."""
        self.data['caller'].update(index={'status': ['--run-command', '/go']}, language='settings.json')
        self.save()
        self.write('root/settings.json', '{"language": " pt-BR "}')
        ask = ['--root', self.root, '--plain']
        got = json.loads(self.bridge('index_bridge.py', *ask, 'status', '--doing').stdout)
        self.assertEqual(got[2:], ['--run-command', '/go', 'status', '--doing', '--language', 'pt-BR'])
        self.assertEqual(json.loads(self.bridge('index_bridge.py', *ask, 'status', '--language', 'en').stdout)[-2:],
                         ['--language', 'en'])  # fmt: skip
        self.assertEqual(json.loads(self.bridge('index_bridge.py', *ask, 'next').stdout), ['--root', self.root, 'next'])
        self.assertEqual(json.loads(self.bridge('index_bridge.py', 'merge-driver', 'a', 'b', 'c', 'd').stdout),
                         ['merge-driver', 'a', 'b', 'c', 'd'])  # fmt: skip

    def test_index_merge(self):
        """workbranch's merge of three files gets the path the side's program asks; a conflict is told in its terms."""
        self.write('root/bin/echo.py', 'import json, sys\nprint(json.dumps(sys.argv[1:]), file=sys.stderr)\n'
                   'print("index merge: x: CONFLICT\\n  request:a: status\\n  ours (HEAD) is left as it was in x",\n'
                   '      file=sys.stderr)\nsys.exit(1)\n')  # fmt: skip
        words = [f'{self.top}/copy/requests/index.json', '/m', '/n']
        done = self.bridge('index_bridge.py', '--root', f'{self.top}/copy', 'merge-driver', *words)
        self.assertEqual((done.returncode, done.stdout, done.stderr), (1, '', 'conflict: request:a: status\n'))
        self.write('root/bin/echo.py', 'import json, sys\nprint(json.dumps(sys.argv[1:]), file=sys.stderr)\n')
        done = self.bridge('index_bridge.py', '--root', f'{self.top}/copy', 'merge-driver', *words)
        self.assertEqual((done.returncode, json.loads(done.stderr)),
                         (0, ['merge-driver', *words, 'requests/index.json']))  # fmt: skip

    def test_index_merge_in_folders_of_its_own(self):
        """A merge whose files lie in folders named for no collection gets the collection the entries name."""
        self.write('root/bin/echo.py', 'import json, sys\nprint(json.dumps(sys.argv[1:]), file=sys.stderr)\n')
        entry = {'kind': 'plan', 'name': 'p', 'path': 'custom/plans/planning/p.md'}
        words = []
        for side, items in (('base', []), ('ours', [entry]), ('theirs', [])):
            os.makedirs(os.path.join(self.top, side))
            self.write(f'{side}/index.json', json.dumps({'version': 1, 'items': items}))
            words.append(os.path.join(self.top, side, 'index.json'))
        done = self.bridge('index_bridge.py', '--root', self.top, 'merge-driver', *words)
        self.assertEqual(json.loads(done.stderr)[-1], 'plans/index.json')
        self.write('ours/index.json', '{')
        done = self.bridge('index_bridge.py', '--root', self.top, 'merge-driver', *words)
        self.assertEqual(json.loads(done.stderr)[-1], 'base/index.json')

    def test_index_of_a_path(self):
        """The data root of a path is judged by the index program that path holds; the root's own by the root's."""
        self.data['data_root'] = {'in': 'work', 'path': 'data', 'branch': 'developer'}
        self.save()
        data = os.path.join(self.root, 'works/w/api/data')
        os.makedirs(data)
        ask = ['index_bridge.py', '--root', data]
        done = self.bridge(*ask, 'next')
        self.assertEqual((done.returncode, done.stderr), (1, 'refused: bin/echo.py not found in w/api\n'))
        self.assertEqual(json.loads(self.bridge(*ask, 'check').stdout), ['--root', data, 'check'])
        os.makedirs(os.path.join(self.root, 'works/w/api/bin'))
        self.write('root/works/w/api/bin/echo.py', 'print("its own")\n')
        for words in (['next'], ['--plain', 'check']):
            self.assertEqual(self.bridge(*ask, *words).stdout, 'its own\n')
        self.assertEqual(json.loads(self.bridge('index_bridge.py', '--root', self.root, 'next').stdout),
                         ['--root', self.root, 'next'])  # fmt: skip


class IndexTerms(Lab):
    """The translation between the contract of workbranch and the index program of a side."""

    def test_shape(self):
        """The shapes of each transition commit."""
        shape = index_bridge.shape
        self.assertEqual(shape(['abc', 'request:a', '--to', 'doing'], ''), ['abc', 'request:a', '--to', 'doing'])
        self.assertEqual(shape(['abc', 'request:a', '--to', 'dropped', '--set', 'reason', '--set', 'by',
                                '--references', 'b'], ''),
                         ['abc', 'request:a', '--to', 'dropped', '--set', 'reason,by'])  # fmt: skip
        self.assertEqual(shape(['abc', 'plan:a', 'request:b', '--to', 'plan=archived', '--to', 'request=archived',
                                '--new-file', 'archive/README.md'], ''),
                         ['abc', 'plan:a', 'request:b', '--to', 'archived', '--readme'])  # fmt: skip
        self.assertEqual(shape(['abc', 'request:a', '--to', 'dropped', '--set', 'reason', '--set', 'by', '--new-file',
                                'archive/README.md'], ''),
                         ['abc', 'request:a', '--to', 'dropped', '--set', 'reason,by', '--readme'])  # fmt: skip
        for edited in (['--to', 'doing'], ['--to', 'dev', '--set', 'repos']):
            self.assertEqual(shape(['abc', 'request:a', *edited, '--edited'], ''),
                             ['abc', 'request:a', '--edited', *edited])  # fmt: skip
        steps = ['abc', 'request:a', '--set', 'steps']
        self.assertEqual(shape(steps, 'chore(requests): step s2 of a'), ['abc', 'request:a', '--step', 's2'])
        self.assertEqual(shape(steps, 'chore(requests): reset steps of a'), ['abc', 'request:a', '--reset'])
        self.assertEqual(shape(steps, 'chore(requests): steps of a'), ['abc', 'request:a', '--steps'])
        with self.assertRaises(caller.Usage):
            shape(['abc', 'plan:a', '--to', 'plan=archived', '--to', 'request=main'], '')

    def test_shape_of_a_steps_change(self):
        """Steps set with the request's file edited: the program's --steps goes alone, and accepts the file."""
        self.assertEqual(index_bridge.shape(['abc', 'request:a', '--set', 'steps', '--edited'], 'chore: steps of a'),
                         ['abc', 'request:a', '--steps'])  # fmt: skip

    def test_shape_of_a_drop(self):
        """A drop with its reason, its substitute and the references it moves in one commit passes as the program's own
        drop would write it; anything else the program refuses stays refused."""
        asked = 'shape c1 request:old --to dropped --set reason --set by --references new'.split()
        wait = {'kind': 'request', 'name': 'x', 'after': [{'name': 'old'}]}
        old = {'kind': 'request', 'name': 'old', 'status': 'dropped', 'reason': 'text', 'by': 'new'}
        fails = ['request:x: its entry changed, and it is not an item of this operation',
                 'request:old: field by changed ((none) -> new), not a field of this operation',
                 'request:old: field reason changed ((none) -> text), not a field of this operation']  # fmt: skip
        moved = {**wait, 'after': [{'name': 'new'}]}

        def answer(lines, now, again):
            """What the bridge answers when the program names those failures."""
            bridge = index_bridge.Bridge(caller.Profile(self.profile), ['--root', self.root])
            failed = [f'FAIL shape: {line}' for line in lines]
            said = '\n'.join(['refused: 0123456789ab is not that operation alone:', *failed])
            asks = []

            def ask(words, options=None):
                """The program: every shape refused with those lines, or passed with none."""
                asks.append(words)
                return subprocess.CompletedProcess(words, 1 if lines else 0, '' if lines else 'shape: ok\n',
                                                   said if lines else '')  # fmt: skip

            items = {'requests/index.json': [now], 'archive/index.json': [old]}
            files = {path: json.dumps({'items': held}) for path, held in items.items()}
            with mock.patch.multiple(bridge, ask=ask, index_files=lambda data, commit: files,
                                     drop_again=lambda item, by, before: again):  # fmt: skip
                code, out, err = bridge.answer(list(asked), False)
            self.assertEqual(asks, [['shape', 'c1', 'request:old', '--to', 'dropped']])
            return code, out, err

        good = {'request:x': moved, 'request:old': old}
        self.assertEqual(answer(fails, moved, good), (0, 'shape: ok 0123456789ab (request:old)\n', ''))
        self.assertEqual(answer(fails[1:], moved, {}), (0, 'shape: ok 0123456789ab (request:old)\n', ''))
        self.assertEqual(answer([], moved, {})[:2], (0, 'shape: ok\n'))
        for lines, now in ((fails, {**moved, 'summary': 'other'}), ([*fails, 'notes.md: changed by the commit'], moved),
                           ([*fails, 'request:old: field summary changed (a -> b)'], moved)):  # fmt: skip
            self.assertEqual(answer(lines, now, good)[0], 1)
        self.assertIsNone(index_bridge.drop_of(['shape', 'c1', 'request:old', '--to', 'dropped']))
        self.assertIsNone(index_bridge.drop_of(['shape', 'c1', 'request:old', '--to', 'dev', '--set', 'repos']))

    def test_the_references_a_drop_moves(self):
        """What the product's index program writes when it drops an item replaced by another, on a copy of its files."""
        with open(PROFILES['product'], encoding='utf-8') as handle:
            facts = json.load(handle)
        product = os.path.join(os.path.dirname(PROFILES['product']), facts['root'])
        program = os.path.realpath(os.path.join(product, facts['caller']['programs']['index']))
        bridge = index_bridge.Bridge(caller.Profile(self.profile), ['--root', os.path.join(self.root, 'data')], program)

        def entry(name, **more):
            """A request in to-do."""
            return {'kind': 'request', 'name': name, 'path': f'data/requests/to-do/{name}.md', 'status': 'to-do',
                    'summary': name, 'ready': True, 'since': '2026-11-16', 'created': '2026-11-16', **more,
                    'history': [{'at': '2026-11-16T10:00:00Z', 'event': 'status', 'from': None,
                                 'to': 'to-do'}]}  # fmt: skip

        waiting = entry('x', after=[{'name': 'old', 'order': 'required'}], notWith=['old'])
        before = {'requests/index.json': json.dumps({'version': 1, 'items': [entry('old'), entry('new'), waiting]})}
        after = bridge.drop_again('request:old', 'new', before)
        self.assertEqual((after['request:x']['after'], after['request:x']['notWith']),
                         ([{'name': 'new', 'order': 'required'}], ['new']))  # fmt: skip
        self.assertNotIn('request:old', after)
        self.assertEqual(bridge.drop_again('request:none', 'new', before), {})

    def test_lines(self):
        """The lines of archive, drop and steps-left as workbranch reads them."""
        self.assertEqual(index_bridge.archive_lines('archived: plan:a data/archive/plans/a.md\n'),
                         'moved: plan:a promoted -> archived (data/archive/plans/a.md)\n')  # fmt: skip
        self.assertEqual(index_bridge.archive_lines('nothing to archive\n'), 'nothing to archive\n')
        self.assertEqual(index_bridge.drop_lines('dropped: request:a to-do -> dropped p\n'
                                                 'referenced by: request:c (after), now b\n'
                                                 'referenced by: plan:d (request)\n', 'a'),
                         'dropped: request:a to-do -> dropped p\nmoved: request:c after a -> b\n'
                         'referenced by: plan:d (request)\n')  # fmt: skip
        self.assertEqual(index_bridge.left_lines('{"left": [{"id": "s1", "status": "doing", "effort": "low"}]}'),
                         's1 doing\n')  # fmt: skip

    def test_names(self):
        """acme--billing-api in workbranch is acme/billing-api in the index, both ways."""
        self.folder('projects/acme/billing-api')
        self.folder('data/tools/t')
        os.makedirs(os.path.join(self.root, 'data/.git'))
        names = index_bridge.Names(caller.Profile(self.profile))
        self.assertEqual([names.recorded(n) for n in ('acme--billing-api', 'data', 'gone--x')],
                         ['acme/billing-api', 'data', 'gone--x'])  # fmt: skip
        word = names.field('repos=[{"name":"acme--billing-api","sha":"1"}]')
        self.assertEqual(word, 'repos=[{"name":"acme/billing-api","sha":"1"}]')
        self.assertEqual(names.field('summary=[a--b]'), 'summary=[a--b]')
        entry = [{'name': 'acme/billing-api', 'sha': '1'}]
        shown = names.shown(json.dumps({'item': {'repos': entry, 'steps': [{'id': 's', 'sha': entry}]}}))
        self.assertNotIn('acme/billing-api', shown)

    def test_steps_reset(self):
        """--keep becomes the paths of the work that records the request."""
        self.folder('projects/acme/billing-api')
        os.makedirs(os.path.join(self.root, 'works/w/acme--billing-api/.git'))
        self.write('root/works/w/.request', 'data/requests/doing/a.md\n')
        bridge = index_bridge.Bridge(caller.Profile(self.profile), ['--root', self.root])
        path = os.path.join(self.root, 'works/w/acme--billing-api')
        self.assertEqual(bridge.reset_words(['steps-reset', 'request:a', '--keep', 's1']),
                         ['steps-reset', 'request:a', '--at', f'acme/billing-api={path}'])  # fmt: skip
        with self.assertRaises(caller.Refused):
            bridge.reset_words(['steps-reset', 'request:b'])

    def test_shape_root_only(self):
        """shape --root-only for the program of today: a commit of no ref holding the commit's data root alone on its
        parent, so a path outside the data root is not judged; the commit itself where the data root is the top."""
        repo = os.path.join(self.root, 'repo')
        os.makedirs(os.path.join(repo, 'data', 'requests'))

        def git(*args):
            return subprocess.run(['git', '-C', repo, *args], capture_output=True, text=True, check=True).stdout.strip()

        git('init', '-q', '-b', 'work')
        git('config', 'user.name', 'acme')
        git('config', 'user.email', 'acme@example.com')
        for text in ('a', 'b'):
            self.write('root/repo/CHANGELOG.md', f'{text}\n')
            self.write('root/repo/data/requests/index.json', f'{{"{text}": 1}}\n')
            git('add', '-A')
            git('commit', '-qm', f'chore(release): {text}')
        made = index_bridge.root_only(os.path.join(repo, 'data'), 'HEAD')
        self.assertEqual(git('diff-tree', '-r', '--name-only', '--no-commit-id', 'HEAD^', made),
                         'data/requests/index.json')  # fmt: skip
        self.assertEqual(git('log', '-1', '--format=%s', made), 'chore(release): b')
        self.assertEqual(git('status', '--short'), '')
        self.assertEqual(index_bridge.root_only(repo, 'HEAD'), 'HEAD')

    def test_reached(self):
        """reached --left --json: the program's rows as the requests reached and those left, each with why it stays,
        in the words of the program of today; its own call has no --left; an unknown option is a usage error."""
        rows = [{'name': 'a', 'reached': True, 'repos': [{'name': 'r', 'state': 'in'}]},
                {'name': 'b', 'reached': False, 'repos': [{'name': 'r', 'state': 'missing'}]},
                {'name': 'c', 'reached': False, 'repos': []},
                {'name': 'd', 'reached': False, 'repos': [{'name': 'custom', 'state': None}]},
                {'name': 'e', 'reached': False, 'repos': [{'name': 'x', 'state': 'outside'}]}]  # fmt: skip
        bridge = index_bridge.Bridge(caller.Profile(self.profile), ['--root', self.root])
        asked = []

        def ask(words, options=None):
            asked.append(words)
            return subprocess.CompletedProcess(words, 0, json.dumps(rows), '')

        bridge.ask = ask
        done = bridge.reached(['reached', 'qa', '--at', 'r=abc', '--left', '--json'])
        self.assertEqual(asked, [['reached', 'qa', '--at', 'r=abc', '--json', '--workspace', self.root]])
        self.assertEqual(json.loads(done.stdout), {
            'items': [{'kind': 'request', 'name': 'a'}],
            'left': [{'item': 'request:b', 'why': 'r (not in qa yet)'},
                     {'item': 'request:c', 'why': 'no repos recorded'},
                     {'item': 'request:d', 'why': 'no qa, its repositories of custom/ go to main'},
                     {'item': 'request:e', 'why': 'every repository is outside the git flow'}],
        })  # fmt: skip
        self.assertNotIn('left', json.loads(bridge.reached(['reached', 'qa', '--json']).stdout))
        with self.assertRaises(caller.Usage):
            bridge.reached(['reached', 'qa', '--fast'])

    def test_reached_reads_the_repositories_of_the_workspace(self):
        """reached finds the repositories a request names from the side's workspace: above the data root of its own
        checkout, even when workbranch gives the data root of a temporary clone of it; above the data root given when
        that root lives in the work repository."""
        asked = []

        def ask(words, options=None):
            asked.append(words[words.index('--workspace') + 1])
            return subprocess.CompletedProcess(words, 0, '[]', '')

        moves = os.path.join(self.top, 'root', 'data', '.git', 'workbranch-moves.x', 'data')
        bridge = index_bridge.Bridge(caller.Profile(self.profile), ['--root', moves])
        bridge.ask = ask
        bridge.reached(['reached', 'qa', '--at', 'r=abc', '--left', '--json'])
        self.data['data_root'] = {'in': 'work', 'path': 'maintainers', 'branch': 'developer'}
        self.save()
        work = os.path.join(self.top, 'root', 'works', 'w', 'given', 'maintainers')
        bridge = index_bridge.Bridge(caller.Profile(self.profile), ['--root', work])
        bridge.ask = ask
        bridge.reached(['reached', 'qa', '--json'])
        self.assertEqual(asked, [self.root, os.path.dirname(work)])


PUBLICATION = {
    'flow': {'remote': 'origin', 'branches': ['developer', 'qa', 'main'], 'tags': {'qa': 'v{version}-rc.{n}'},
             'changelog': 'CHANGELOG.md', 'proofs': 'refs/notes/proofs'},
    'locks': '.work/merges',
    'orders': {'folder': '.history/merge-orders', 'commands': {'promote': '/promote', 'bugfix': '/bugfix'}},
    'version': {'by': 'program', 'run': ['python3', '{root}/bin/echo.py']},
}  # fmt: skip
SPENDS = (
    'import sys\nprint("published: x")\nprint("order spent: line 2 of " + sys.argv[sys.argv.index("--order") + 1])\n'
)


class Publications(Lab):
    """promote and prove: what the command adds to the publication component: the forms, the order, the plan file,
    the lock folder."""

    def setUp(self):
        """The Lab's profile with a publication of its own."""
        super().setUp()
        self.data['caller']['publication'] = json.loads(json.dumps(PUBLICATION))
        self.save()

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

    def test_each_series_of_the_profile_is_carried(self):
        """fix.carries gives one --carries per series, in its order; a single prefix still works; none gives none.
        The profile accepts a prefix or a list of distinct ones, never an empty list."""
        import caller

        def words(fix):
            return release.carried_series(mock.Mock(publication={'fix': fix}))

        self.assertEqual(words({'carries': ['vm', 'v']}), ['--carries', 'vm', '--carries', 'v'])
        self.assertEqual(words({'carries': 'vm'}), ['--carries', 'vm'])
        self.assertEqual(words({}), [])
        self.assertTrue(caller.series_shape(['vm', 'v']) and caller.series_shape('vm'))
        self.assertFalse(caller.series_shape([]) or caller.series_shape(['v', 'v']) or caller.series_shape(['v-1']))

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
        self.assertEqual(release.proven(log, 'abc'), untested)
        write(untested, tested)
        self.assertIsNone(release.proven(log, 'abc'))
        write(ran, tested)
        self.assertEqual(release.proven(log, 'abc'), ran)
        write(untested, tested, untested)
        self.assertEqual(release.proven(log, 'abc'), untested)
        write(untested, {'step': 'version', 'run': 'promote main', 'sha': 'abc'})
        self.assertIsNone(release.proven(log, 'abc'))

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
        with mock.patch.object(release, 'captured', captured), mock.patch('sys.stdout', new=io.StringIO()) as out:
            missing = release.promotion_closing(ctx, repos, ('qa', 'developer'), True)
        self.assertEqual(missing, ['projects/a'])
        self.assertEqual(asked[0], ['pub', 'check', '/p/a', '--flow', '/p/a.json', '--local', '--clean', '--branch',
                                    'qa=abc', '--branch', 'developer=abc', '--tag', 'v1.1.0-rc.1=abc'])  # fmt: skip
        self.assertEqual(out.getvalue(), f'pending: projects/a: {late[len("pending: ") :]}')
        with mock.patch.object(release, 'captured', captured), mock.patch('sys.stdout', new=io.StringIO()) as out:
            missing = release.promotion_closing(ctx, repos[:1], ('qa',), False)
        self.assertEqual((missing, out.getvalue()), (['projects/a'], late))
        with mock.patch.object(release, 'captured', captured), mock.patch('sys.stdout', new=io.StringIO()):
            release.promotion_closing(ctx, repos[1:], ['main', ('developer', 'ddd')], False, ('--down',))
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
            mock.patch.object(release, 'promotion_closing', closing),
            mock.patch.object(release, 'fetch'),
            mock.patch.object(release, 'remote_tip', lambda _src, _remote, name: tips[name]),
            mock.patch.object(release, 'git', lambda *words: mock.Mock(returncode=1)),
            mock.patch('sys.stdout', new=io.StringIO()) as out,
            redirect_stderr(io.StringIO()) as heard,
        ):
            self.assertIsNone(release.session_closing(ctx, 'w', 'qa', 'v1-rc.1 vm1-rc.1', 'abc'))
            found = ['w']
            with self.assertRaises(release.Exit) as stopped:
                release.session_closing(ctx, 'w', 'main', 'v1 vm1', 'abc')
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
            mock.patch.object(release, 'promotion_closing', closing),
            mock.patch.object(release, 'git', lambda *words, **_kw: fetched.append(words) or mock.Mock(returncode=0)),
            mock.patch.object(release, 'remote_tip', lambda src, _remote, name: tips.get((src, name), '')),
            mock.patch.object(release, 'fix_tags', return_value=['v1.0.1', 'vm1.0.1']),
            mock.patch.object(release, 'fix_state', return_value={'commit': 'c1'}),
        ):
            found = ['projects/a']
            missing = release.flow_closing(ctx, [('projects/a', '/a'), ('projects/b', '/b')],
                                           ('main', 'qa', 'developer'), True, down=True)  # fmt: skip
            self.assertEqual(missing, ['projects/a'])
            pairs = [('main', 'm1'), ('qa', 'q1'), ('developer', 'd1')]
            self.assertEqual(asked[0], ([('projects/a', '/a', '', '')], pairs, True, ('--down',)))
            self.assertEqual(asked[1][1], [('developer', 'd2')])
            self.assertIn(('/a', 'fetch', '-q', 'origin'), fetched)
            release.flow_closing(ctx, [('projects/a', '/a')], ('main',), True, tags={'/a': ('v1.0.1', '')})
            self.assertEqual(asked[-1][0], [('projects/a', '/a', '', '')])  # no commit: no tag to check
            found, heard = ['p/a'], io.StringIO()
            with redirect_stderr(heard), self.assertRaises(release.Exit) as stopped:
                release.fix_closing(ctx, 'w', [({}, '/a')], 'qa')
            self.assertEqual(stopped.exception.code, 1)
            self.assertEqual(asked[-1][:2], ([('p/a', '/a', 'v1.0.1 vm1.0.1', 'c1')], [('developer', 'd1'),
                                                                                    ('qa', 'q1')]))  # fmt: skip
            self.assertIn('the fix stands, but its closing check found what is pending (above) in p/a: settle it, and '
                          'aiwp-cmds.sh bugfix down w again ends it', heard.getvalue())  # fmt: skip
            ctx.by, found, heard = 'session', ['w'], io.StringIO()
            with (mock.patch('sys.stdout', new=io.StringIO()) as out, redirect_stderr(heard),
                  self.assertRaises(release.Exit)):  # fmt: skip
                release.fix_closing(ctx, 'w', [({}, '/a')], 'qa')
            self.assertEqual((asked[-1][1:], out.getvalue()), (([('developer', 'd1')], False, ('--down',)),
                                                               'closing check: failed\n'))  # fmt: skip
            self.assertEqual(asked[-1][0], [('w', '/a', '', '')])  # the down of the root checks no tag, as today
            self.assertIn('the fix stands, but its closing check found what is pending (above): settle it, and '
                          'aiwp-cmds.sh bugfix down w again ends it', heard.getvalue())  # fmt: skip
            ctx.dry_run, count = True, len(asked)
            self.assertFalse(release.fix_closing(ctx, 'w', [({}, '/a')], 'qa'))
            self.assertEqual(len(asked), count)
        publish = [('projects/a', '/a', 'v1.0.1', 'c1', 'plan', False, {})]
        closes = [('projects/b', '/b', 'v2.0.0', 'c2')]
        with mock.patch.object(release, 'flow_closing', return_value=[]) as closing:
            release.production_closing(ctx, publish, closes)
        closing.assert_called_once_with(ctx, [('projects/a', '/a'), ('projects/b', '/b')], ('main', 'qa', 'developer'),
                                        True, down=True)  # fmt: skip
        heard = io.StringIO()
        with (mock.patch.object(release, 'flow_closing', return_value=['projects/b']), redirect_stderr(heard),
              self.assertRaises(release.Exit)):  # fmt: skip
            release.production_closing(ctx, publish, closes)
        self.assertIn('the production stands, but the closing check found what is pending (above) in projects/b: '
                      'settle it, and the promotion to main again goes on from where it stopped',
                      heard.getvalue())  # fmt: skip

    def test_resumes_its_own_halfway(self):
        """A dry run refused only by the publication this same one left halfway (its words and the order's target)
        goes on; another publication left halfway does not."""
        said = ('refused: a publication to origin was left halfway (promote --to main --ref abc --tag v1.0.1 '
                '--order-target main): finish it first\n')  # fmt: skip
        words = ['promote', '/r', '--flow', 'f', '--to', 'main', '--ref', 'abc', '--tag', 'v1.0.1', '--close']
        self.assertTrue(release.resumes(said, words, 'main'))
        self.assertFalse(release.resumes(said, [*words[:7], 'abd', *words[8:]], 'main'))
        self.assertFalse(release.resumes(said, words, 'qa'))
        self.assertFalse(release.resumes('refused: something else\n', words, 'main'))

    def test_the_plan_file_is_made_of_the_command_alone(self):
        """The same command, the same file; another command, another; --untested its own, which runs nothing."""
        folder = os.path.join(self.top, 'lock')
        one, again = release.write_plan(folder, 'make test'), release.write_plan(folder, 'make test')
        other, none = release.write_plan(folder, 'make check'), release.write_plan(folder, None)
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
            self.assertEqual(release.lock_folder(profile, os.path.join(self.root, rel)), os.path.join(merges, key))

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
              self.assertRaises(release.Exit) as stopped):  # fmt: skip
            ctx.under_locks([os.path.join(self.root, 'projects', 'acme')], 'promote qa', ['promote', 'qa', 'acme'])
        self.assertEqual(stopped.exception.code, 1)
        self.assertIn('refused: could not create .work/merges/acme for the lock of the repository', heard.getvalue())
        ran.assert_not_called()

    def test_a_fix_by_session_brings_only_its_own_commits(self):
        """The publication of a fix whose version commit the session made runs the merge lock on its path once the
        remote is read, before any scan or publication: a refusal there publishes nothing."""
        ctx = self.context()
        path = os.path.join(self.root, '.work', 'clones', 'w', 'app')
        item = {'path': path, 'branch': 'fix-qa/login'}
        found = []
        with (mock.patch.object(ctx, 'orders'), mock.patch.object(ctx, 'under_locks', return_value=None),
              mock.patch.object(release, 'session_fix_commit', return_value=(item, 'qa', ['v1.0.1-rc.2'], 'abc')),
              mock.patch.object(release, 'fetch', side_effect=lambda *a, **k: found.append('fetch')),
              mock.patch.object(release, 'fix_paths', return_value=('fix-qa/login', 'qa', [(item, self.root)])),
              mock.patch.object(release, 'own_commits', side_effect=release.Exit(1)) as lock,
              mock.patch.object(release, 'scan_leaving') as scanned,
              mock.patch.object(release, 'publish_step') as published,
              self.assertRaises(release.Exit) as stopped):  # fmt: skip
            release.session_fix_publish(ctx, ['bugfix', 'publish', 'w'], 'w')
        self.assertEqual(stopped.exception.code, 1)
        self.assertEqual(found, ['fetch'])
        lock.assert_called_once_with(ctx, ctx.root, path, 'fix-qa/login', 'qa')
        scanned.assert_not_called()
        published.assert_not_called()

    def test_a_plan_of_a_fix_says_stop_and_goes_on(self):
        """The read-only plan of a fix: a version the program cannot make is a STOP line of its repository with the
        program's first line, never a refusal; a version made is its fields."""
        ctx = self.context()
        src = os.path.join(self.root, 'projects', 'acme')
        heard = io.StringIO()
        none = (1, '', 'refused: the fix has no entry in the Unreleased section of CHANGELOG.md\nerror: no version\n')
        with (mock.patch.object(ctx, 'version', return_value=['true']),
              mock.patch.object(release, 'captured', return_value=none), redirect_stdout(heard)):  # fmt: skip
            self.assertIsNone(release.fix_version_stop(ctx, src, 'abc', 'qa'))
        self.assertEqual(
            heard.getvalue(), 'projects/acme: STOP: the fix has no entry in the Unreleased section of CHANGELOG.md\n'
        )
        made = (0, 'v1.0.1-rc.2\t1.0.1-rc.2\t\tv1.0.1-rc.2: a patch\n', '')
        with (mock.patch.object(ctx, 'version', return_value=['true']),
              mock.patch.object(release, 'captured', return_value=made)):  # fmt: skip
            self.assertEqual(
                release.fix_version_stop(ctx, src, 'abc', 'qa'), ('v1.0.1-rc.2', '1.0.1-rc.2', 'v1.0.1-rc.2: a patch')
            )

    def test_a_fix_names_its_build_before_its_version_commit(self):
        """A repository of the fix that still needs its version commit needs --test or --untested (its path or its
        key); one with a build named, one published and one whose path is gone need none."""
        ctx = self.context()
        src = os.path.join(self.root, 'projects', 'acme')
        path = os.path.join(self.root, '.work', 'clones', 'w', 'acme')
        os.makedirs(path)
        item = {'path': path}
        with (mock.patch.object(release, 'fix_state', return_value={}),
              mock.patch.object(release, 'remote_tip', return_value='tip')):  # fmt: skip
            self.assertTrue(release.fix_needs_build(ctx, item, src, 'w', 'qa', {}, []))
            self.assertFalse(release.fix_needs_build(ctx, item, src, 'w', 'qa', {'acme': 'make'}, []))
            self.assertFalse(release.fix_needs_build(ctx, item, src, 'w', 'qa', {}, ['projects/acme']))
            self.assertFalse(release.fix_needs_build(ctx, {'path': path + '-gone'}, src, 'w', 'qa', {}, []))
        merged = mock.Mock(returncode=0)
        with (mock.patch.object(release, 'fix_state', return_value={'commit': 'abc'}),
              mock.patch.object(release, 'rev', return_value='abc'),
              mock.patch.object(release, 'remote_tip', return_value='tip'),
              mock.patch.object(release, 'git', return_value=merged)):  # fmt: skip
            self.assertFalse(release.fix_needs_build(ctx, item, src, 'w', 'qa', {}, []))

    def test_the_plan_rows(self):
        """The columns of the release plan."""
        rows = release.plan_rows('projects/a\ta\tselected\tpromote\tv1.1.0-rc.1\t1.1.0-rc.1\tabc\t\twhy\n\n')
        self.assertEqual(rows, [{'path': 'projects/a', 'project': 'a', 'role': 'selected', 'action': 'promote',
                                 'tag': 'v1.1.0-rc.1', 'label': '1.1.0-rc.1', 'sha': 'abc', 'components': '',
                                 'why': 'why'}])  # fmt: skip

    def test_the_plan_rows_of_main(self):
        """The columns of the production's plan."""
        line = 'projects/a\ta\tselected\tjoin\tv1.1.0\t1.1.0\tabc\tv1.1.0-rc.2\tdef\tyes\t-\tpackage-lock.json\twhy'
        rows = release.plan_rows(line + '\n', 'main')
        self.assertEqual(rows, [{'path': 'projects/a', 'project': 'a', 'role': 'selected', 'action': 'join',
                                 'tag': 'v1.1.0', 'label': '1.1.0', 'sha': 'abc', 'rc': 'v1.1.0-rc.2', 'main': 'def',
                                 'proof': 'yes', 'maps': '-', 'lock': 'package-lock.json', 'why': 'why'}])  # fmt: skip

    def context(self):
        """A release Context of the Lab's profile."""
        ctx = release.Context(caller.Profile(self.profile), '', False, True)
        self.addCleanup(ctx.close)
        return ctx

    def test_a_fix_of_two_repositories_holds_its_order_until_fix_done(self):
        """A fix over two repositories: the first one's way down conflicts and waits, the second one is clean and its
        publication would spend the order; the order stays held through the publications and the way down, and only
        the end of the fix spends it, once (BR-4, O-1(a))."""
        ctx = self.context()
        a, b = (os.path.join(self.root, 'projects', name) for name in ('a', 'b'))
        repos = [({'path': a}, a), ({'path': b}, b)]
        events = []

        def run(_profile, argv, kind, target, work=None, what=None, lines=None, order=True, held=None):
            events.append(('publication', argv[-1], order, held is not None))
            if order and held is not None:
                held.append(True)  # the publication says it spent its own order
            elif order:
                events.append(('spent', what))
            return 0

        def rest(_ctx, work, _branch, _target, _repos):
            # The way down of a, which conflicted, is brought down now: the order must still be there.
            self.assertNotIn('spent', [event[0] for event in events])
            release.run_down(ctx, a, work, ['v1.0.1'], None, True)
            return 1

        state = {'commit': 'c' * 40, 'tag': 'v1.0.1', 'plan': '/plan', 'untested': True}
        with (
            mock.patch.multiple(
                release,
                fix_paths=mock.Mock(return_value=('fix-main/x', 'main', repos)),
                fetch=mock.DEFAULT,
                migration_point=mock.Mock(return_value='code'),
                fix_order=mock.Mock(return_value=repos),
                fix_state=mock.Mock(return_value=state),
                remote_tip=mock.Mock(return_value='d' * 40),
                rev=mock.Mock(return_value='c' * 40),
                git=mock.Mock(return_value=mock.Mock(returncode=0, stdout='')),
                pull_request_merged=mock.Mock(return_value=True),
                fix_words=mock.Mock(side_effect=lambda _c, src, *rest, **kw: ['fix', src]),
                scan_leaving=mock.DEFAULT,
                published_point=mock.Mock(return_value='published'),
                way_down_rest=rest,
                down_program=mock.Mock(return_value=None),
                fix_merge_config=mock.Mock(return_value=(None, None)),
                fix_tags=mock.DEFAULT,
                way_down_paths=mock.Mock(return_value=[]),
            ),
            mock.patch.object(release.order_bridge, 'run', side_effect=run),
            mock.patch.object(release.order_bridge, 'spent') as spent,
            redirect_stdout(io.StringIO()),
        ):
            self.assertEqual(release.program_fix_publish(ctx, [], 'w', {}, []), 0)
        self.assertEqual([event[:2] for event in events if event[0] == 'publication'][-1][0], 'publication')
        self.assertTrue(all(event[3] for event in events if event[0] == 'publication'))
        self.assertNotIn('spent', [event[0] for event in events])
        spent.assert_not_called()
        with (
            mock.patch.object(release.order_bridge, 'spent') as spent,
            mock.patch.object(release, 'migration_point'),
            mock.patch.object(release, 'way_down_paths', return_value=[]),
            mock.patch.object(release, 'captured', return_value=(0, '[]', '')),
            mock.patch.object(release, 'shows', return_value=0),
            mock.patch.object(release, 'fix_closing', return_value=False),
            redirect_stdout(io.StringIO()),
        ):
            self.assertEqual(release.fix_done(ctx, 'w', 'fix-main/x', repos, 'main'), 0)
        spent.assert_called_once_with(ctx.profile, 'bugfix', 'merge', 'w')

    def test_a_fix_on_its_target_untagged_is_not_published(self):
        """A fix whose target holds its version commit is published only once it is tagged: a tagged step of that
        commit in its log, or every tag it decided on that commit here; a push left halfway, or made by hand, with no
        tag is given to the publication again, which pushes what is left."""
        ctx = self.context()
        src, commit = os.path.join(self.root, 'projects', 'a'), 'c' * 40
        tags = {'v1.0.1': ''}
        with (
            mock.patch.object(release, 'fix_tags', return_value=['v1.0.1']),
            mock.patch.object(release, 'rev', side_effect=lambda _src, name: tags.get(name.rpartition('/')[2], '')),
        ):
            self.assertFalse(release.fix_tagged(ctx, src, 'w', commit))
            tags['v1.0.1'] = 'd' * 40  # the tag on another commit
            self.assertFalse(release.fix_tagged(ctx, src, 'w', commit))
            tags['v1.0.1'] = commit
            self.assertTrue(release.fix_tagged(ctx, src, 'w', commit))
            tags['v1.0.1'] = ''
            os.makedirs(ctx.lock_dir(src), exist_ok=True)
            with open(release.fix_log(ctx, src, 'w'), 'w', encoding='utf-8') as handle:
                handle.write(json.dumps({'step': 'tested', 'sha': commit}) + '\n')
            self.assertFalse(release.fix_tagged(ctx, src, 'w', commit))
            with open(release.fix_log(ctx, src, 'w'), 'a', encoding='utf-8') as handle:
                handle.write(json.dumps({'step': 'tagged', 'sha': commit, 'target': 'v1.0.1'}) + '\n')
            self.assertTrue(release.fix_tagged(ctx, src, 'w', commit))
        with mock.patch.object(release, 'fix_tags', return_value=[]):
            self.assertFalse(release.fix_tagged(ctx, src, 'w2', commit))

    def test_the_target_of_a_proof(self):
        """A commit the production's log names (its version commit, or one whose proof it waits for) is proven
        against main; any other, against qa."""
        ctx = self.context()
        src = os.path.join(self.root, 'projects', 'acme')
        log = ctx.log(src, 'main')
        os.makedirs(os.path.dirname(log))
        with open(log, 'w', encoding='utf-8') as handle:
            handle.write(json.dumps({'step': 'version', 'sha': 'a' * 40, 'target': 'v1.1.0'}) + '\n')
            handle.write(json.dumps({'step': 'recorded', 'sha': 'b' * 40, 'run': release.DUE}) + '\n')
            handle.write(json.dumps({'step': 'recorded', 'sha': 'c' * 40, 'run': 'plan'}) + '\n')
        self.assertEqual([release.proof_target(ctx, src, sha * 40) for sha in 'abcd'], ['main', 'main', 'qa', 'qa'])
        self.assertEqual(os.path.basename(log), 'promote-main.log')

    def test_the_lockfile_commands_are_kept(self):
        """A --lock given is kept for the next call of the production; one given again wins."""
        ctx = self.context()
        repos = [('projects/acme', os.path.join(self.root, 'projects', 'acme'))]
        self.assertEqual(release.lock_commands(ctx, repos, {}), {})
        self.assertEqual(release.lock_commands(ctx, repos, {'projects/acme': 'npm i'}), {'projects/acme': 'npm i'})
        self.assertEqual(release.lock_commands(ctx, repos, {}), {'projects/acme': 'npm i'})
        self.assertEqual(release.lock_commands(ctx, repos, {'projects/acme': 'pnpm i'}), {'projects/acme': 'pnpm i'})

    def test_the_close_program(self):
        """The close program runs the version program's close with the three arguments of publication, then the
        label, the date, the maps and the lockfile command of its row, each quoted."""
        ctx = self.context()
        row = {'label': '1.1.0', 'maps': 'projects/b=1.0.0-rc.1=1.0.0'}
        path = release.close_program(ctx, '/w/projects/a', row, "npm i --prefix 'x'")
        self.assertTrue(os.access(path, os.X_OK))
        with open(path, encoding='utf-8') as handle:
            last = handle.read().splitlines()[-1]
        self.assertTrue(last.startswith('exec python3 '), last)
        self.assertIn(' close "$1" "$2" "$3" 1.1.0 ', last)
        self.assertTrue(last.endswith(" projects/b=1.0.0-rc.1=1.0.0 'npm i --prefix '\"'\"'x'\"'\"''"), last)
        with open(release.close_program(ctx, '/w/b', {'label': '1.0.0', 'maps': ''}, None), encoding='utf-8') as handle:
            self.assertTrue(handle.read().endswith(f' 1.0.0 {release.today()} -\n'))
        # A production left halfway goes on with the close program its first call wrote, whatever its row says.
        resumed = release.close_program(ctx, '/w/projects/a', {'action': 'resume', 'label': '', 'maps': '-'}, None)
        self.assertEqual(resumed, path)
        with open(path, encoding='utf-8') as handle:
            self.assertEqual(handle.read().splitlines()[-1], last)

    def test_the_merge_drivers_of_a_repository(self):
        """The merge drivers the repository's config declares, each with its driver, as a config file; none: None."""
        ctx = self.context()
        repo = os.path.join(self.top, 'repo')
        run(['git', 'init', '-q', repo])
        self.assertIsNone(release.merge_config(ctx, repo))
        run(['git', '-C', repo, 'config', 'merge.aiwp-index.name', 'the index'])
        run(['git', '-C', repo, 'config', 'merge.aiwp-index.driver', 'python3 index.py merge %O %A %B'])
        run(['git', '-C', repo, 'config', 'merge.half.name', 'no driver'])
        with open(release.merge_config(ctx, repo), encoding='utf-8') as handle:
            self.assertEqual(handle.read(), '[merge "aiwp-index"]\n\tname = the index\n'
                             '\tdriver = python3 index.py merge %O %A %B\n')  # fmt: skip

    def test_a_wrong_fix_section(self):
        """The publication's fix: a down argv and drivers with a name, a run argv and paths; another shape is a usage
        error of the profile."""
        fix = {'down': ['x'], 'drivers': {'aiwp-changelog': {'name': 'n', 'run': ['y'], 'paths': ['CHANGELOG.md']}}}
        self.data['caller']['publication']['fix'] = fix
        self.save()
        self.assertEqual(caller.Profile(self.profile).section('publication')['fix'], fix)
        for wrong in ({'down': []}, {'down': ['x'], 'drivers': {'a': {'name': 'n', 'run': ['y'], 'paths': []}}},
                      {'down': ['x'], 'more': 1}, {'drivers': {}}):  # fmt: skip
            self.data['caller']['publication']['fix'] = wrong
            self.save()
            self.fails(2, "the caller's publication is", 'status')

    def test_the_programs_of_a_fix(self):
        """The down program: the profile's fix.down with --fix of each tag, the date and the remote; the merge config:
        the repository's drivers, then the profile's, each run with %O %A %B %P, and the paths of the profile's as the
        attributes; the publication gets both and the fix's work branch; none named: None."""
        self.data['caller']['publication']['fix'] = {
            'down': ['python3', 'down.py', 'down', '--series', 'v=CHANGELOG.md'],
            'drivers': {'aiwp-changelog': {'name': 'the changelog', 'run': ['python3', 'd y.py', 'driver'],
                                           'paths': ['CHANGELOG.md']}},
        }  # fmt: skip
        self.save()
        ctx = self.context()
        repo = os.path.join(self.top, 'repo')
        run(['git', 'init', '-q', repo])
        with open(release.down_program(ctx, repo, ['v1.4.7', 'vm1.2.3']), encoding='utf-8') as handle:
            last = handle.read().splitlines()[-1]
        self.assertEqual(last, f'exec python3 down.py down --series v=CHANGELOG.md --fix v1.4.7 --fix vm1.2.3 --date '
                               f'{release.today()} "$@"')  # fmt: skip
        run(['git', '-C', repo, 'remote', 'add', 'origin', os.path.join(self.top, 'remote.git')])
        with open(release.down_program(ctx, repo, ['v1.4.7']), encoding='utf-8') as handle:
            self.assertIn(' --remote origin "$@"', handle.read())
        run(['git', '-C', repo, 'config', 'merge.aiwp-index.driver', 'python3 index.py merge %O %A %B'])
        config, attributes = release.fix_merge_config(ctx, repo)
        with open(config, encoding='utf-8') as handle:
            self.assertEqual(handle.read(), '[merge "aiwp-index"]\n\tname = aiwp-index\n'
                             '\tdriver = python3 index.py merge %O %A %B\n[merge "aiwp-changelog"]\n'
                             "\tname = the changelog\n\tdriver = python3 'd y.py' driver %O %A %B %P\n")  # fmt: skip
        with open(attributes, encoding='utf-8') as handle:
            self.assertEqual(handle.read(), 'CHANGELOG.md merge=aiwp-changelog\n')
        words = release.fix_words(ctx, repo, '2026-12-22-total', 'qa', 'abc', ['v1.4.7'], {}, 'plan.sh', False,
                                  branch='fix-qa/total')  # fmt: skip
        for option, value in (('--merge-config', config), ('--merge-attributes', attributes),
                              ('--branch', 'fix-qa/total')):  # fmt: skip
            self.assertEqual(words[words.index(option) + 1], value)
        del self.data['caller']['publication']['fix']
        self.save()
        ctx = self.context()
        self.assertIsNone(release.down_program(ctx, repo, ['v1.4.7']))
        run(['git', '-C', repo, 'config', '--unset', 'merge.aiwp-index.driver'])
        self.assertEqual(release.fix_merge_config(ctx, repo), (None, None))
        self.assertNotIn('--branch', release.fix_words(ctx, repo, '2026-12-22-total', 'qa', 'abc', [], {}, 'p', False))
        self.assertNotIn('--hold-down', release.fix_words(ctx, repo, 'w', 'qa', 'abc', [], {}, 'p', False))
        self.assertIn('--hold-down', release.fix_words(ctx, repo, 'w', 'qa', 'abc', [], {}, 'p', False, hold=True))

    def test_the_lines_of_a_way_down(self):
        """What the way down reads of publication: the step a conflict stopped (its sha from the merge line), the steps
        the remote waits for; the slug of a production's close; where the analysis package goes."""
        sha = 'ab' * 20
        lines = ['fix qa: 0123456789ab, v1.4.8-rc.1',
                 'pending: developer cannot take qa (abababababab) without a person: conflict in a.txt, b/c.md',
                 'next: resolve the merge in a worktree of your choice, then prove it and bring it down:',
                 '  git -C /r worktree add --detach /t 0123456789abcdef0123456789abcdef01234567',
                 f'  git -C /t merge {sha}  # resolve, then commit']  # fmt: skip
        self.assertEqual(release.conflict_in(lines, '/nowhere'), ('developer', 'qa', sha, ['a.txt', 'b/c.md']))
        self.assertIsNone(release.conflict_in(lines[:1], '/nowhere'))
        self.assertEqual(release.WAITING.match('pending: main holds 1 commit qa lacks').groups(), ('main', 'qa'))
        self.assertEqual(release.WAITING.match('pending: qa holds 3 commits developer lacks').groups(),
                         ('qa', 'developer'))  # fmt: skip
        self.assertIsNone(release.WAITING.match('pending: developer cannot take qa (ab) without a person: x'))
        self.assertEqual(release.close_slug({'tags': 'vm1.4.0 v2.10.1'}), 'close-1-4-0')
        self.assertEqual(release.close_slug({}), 'close-0-0-0')
        self.assertTrue(release.DOWN_BRANCH.match('fix-main-0123456789ab/close-1-4-0'))
        self.assertFalse(release.DOWN_BRANCH.match('fix-main/total'))
        self.assertTrue(release.PATH_WORK.match('2026-12-22-total-to-developer'))
        self.assertFalse(release.PATH_WORK.match('2026-12-22-total'))
        ctx = self.context()
        beside = os.path.join(os.path.dirname(os.path.normpath(ctx.profile.works)), 'way-down', 'w')
        src = os.path.join(self.root, 'projects', 'acme', 'billing-api')
        key = os.path.basename(release.lock_folder(ctx.profile, src))
        ctx.by = 'program'
        self.assertEqual(release.package_folder(ctx, 'w', 'qa', src), os.path.join(beside, key, 'qa'))
        ctx.by = 'session'
        self.assertEqual(release.package_folder(ctx, 'w', 'qa', src), os.path.join(beside, 'qa'))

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
            mock.patch.object(release, 'read_log', lambda _path: items),
            mock.patch.object(release, 'remote_tip', lambda _src, _remote, name: tips.get(name, '')),
            mock.patch.object(release, 'rev', lambda _src, name: tags.get(name, '')),
        ):
            got, left, resumed = release.production_resumed(ctx, rows, said, sources)
            self.assertEqual(resumed, 1)
            self.assertEqual([(row['action'], row['tag'], row['sha']) for row in got],
                             [('resume', 'v1.0.1', sha), ('stop', '', '')])  # fmt: skip
            self.assertEqual(left, 'stop: projects/acme/billing-web: another reason\n')
            src = sources['projects/acme/billing-api']
            self.assertEqual(release.production_left(ctx, src), ('v1.0.1', sha))
            tags['refs/tags/v1.0.1'] = sha
            self.assertIsNone(release.production_left(ctx, src))
            tags.clear()
            tips['main'] = other
            self.assertIsNone(release.production_left(ctx, src))
            tips['main'] = sha
            items.pop()
            self.assertIsNone(release.production_left(ctx, src))

    def test_only_a_clone_of_a_way_down_is_a_path(self):
        """I-952: of the entries status gives for the works of a way down, only the clone open made on the branch of a
        way down is a path (the way down, its proof and its publication take no other); a release path (no branch)
        and a clone of another branch are none. A folder open did not make is no entry at all: status --json says it
        on stderr ("not a work branch path")."""
        ctx = self.context()
        lower = '2026-12-22-total-to-developer'
        made = {'path': f'/w/{lower}/billing-api', 'branch': 'fix-qa-0123456789ab/total', 'base': 'developer'}
        other = {'path': f'/w/{lower}/billing-web', 'branch': 'feat/total', 'base': 'developer'}
        release_path = {'path': f'/w/{lower}/shop-web', 'branch': None, 'release': True}
        works = {lower: [release_path, other, made], '2026-12-22-total-to-qa': [other]}
        with mock.patch.object(release, 'status_of', lambda _ctx, work: works.get(work, [])):
            self.assertEqual(release.way_down_paths(ctx, '2026-12-22-total'), [('developer', made)])
            self.assertEqual(release.way_down_paths(ctx, '2026-12-22-total', {'path': '/p/billing-web'}), [])
            self.assertEqual(release.path_entry(ctx, lower), made)
            self.assertEqual(release.path_entry(ctx, f'{lower}/billing-api'), made)
            for name in ('billing-web', 'shop-web', 'missing'):
                self.assertIsNone(release.path_entry(ctx, f'{lower}/{name}'))
            self.assertIsNone(release.path_entry(ctx, '2026-12-22-total-to-qa'))
            self.assertIsNone(release.path_entry(ctx, '2026-12-22-total'))

    def test_the_changelog_driver(self):
        """The driver writes into ours the changelog of ours with the sections of theirs it lacks, by the product's
        down-changelog; its usage errors exit 2, a file it cannot read 1."""
        bugfix = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(COMMAND))), 'workspace', 'scripts',
                              'flow-bugfix.py')  # fmt: skip
        head = '# Changelog\n\n## [Unreleased]\n\n'
        self.write('ours.md', head + '## [1.4.7-rc.2] - 2026-12-20\n\n### Added\n\n- the rc.\n')
        self.write('theirs.md', head + '## [1.4.7] - 2026-12-21\n\n### Fixed\n\n- the fix.\n')
        self.write('base.md', head)
        driver = [sys.executable, '-I', '-B', os.path.join(COMMAND, 'lib', 'down_version.py'), 'driver', '--bugfix',
                  bugfix]  # fmt: skip
        files = [os.path.join(self.top, name) for name in ('base.md', 'ours.md', 'theirs.md')]
        done = run([*driver, *files, 'CHANGELOG.md'])
        self.assertEqual(done.returncode, 0, done.stderr)
        with open(files[1], encoding='utf-8') as handle:
            text = handle.read()
        self.assertIn('## [1.4.7] - 2026-12-21', text)
        self.assertIn('## [1.4.7-rc.2] - 2026-12-20', text)
        self.assertEqual(run([*driver, files[0]]).returncode, 2)
        self.assertEqual(run([*driver, files[0], os.path.join(self.top, 'none'), files[2]]).returncode, 1)
        down = driver[:4] + ['down', '--bugfix', bugfix]
        self.assertEqual(run(down).returncode, 2)
        self.assertEqual(run([*down, '--date', 'd', '--repo', 'r', '--branch', 'b', '--commit', 'c', '--fix', 'v1',
                              '--series', 'v']).returncode, 2)  # fmt: skip

    def test_the_migration_record_of_a_fix_at_its_open(self):
        """aiwp-migration.sh after-open, the records in the fix path: the product's writer creates the entry and the
        guide of the fix from its record's start, committed alone in the path ("chore(migration): create <work>");
        opened again, nothing new; a path on another branch, nothing; at its version, with no mode that sends a step to
        a path, the status done (each step merged, its way down in the fix's one push, O-6) left for the version
        commit; once published, nothing more in the path."""
        scripts = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(COMMAND))), 'workspace', 'scripts')
        path, branch, work = os.path.join(self.top, 'fix', 'repo'), 'fix-qa/total', '2026-12-22-total'
        os.makedirs(path)
        for words in (['init', '-q', '-b', branch], ['config', 'user.email', 'a@example.com'],
                      ['config', 'user.name', 'a'], ['commit', '-q', '--allow-empty', '-m', 'start']):  # fmt: skip
            run(['git', '-C', path, *words])
        start = run(['git', '-C', path, 'rev-parse', 'HEAD']).stdout.strip()
        run(['git', '-C', path, 'config', f'branch.{branch}.start', start])
        program = ['bash', os.path.join(COMMAND, 'aiwp-migration.sh'), '--root', self.top, '--library',
                   os.path.join(scripts, 'lib', 'flow-migration.sh'), '--writer',
                   os.path.join(scripts, 'flow-migration.py'), '--dir', 'migration', '--agent-env', 'CLAUDECODE',
                   '--in-path', '--flat', 'after-open', work, path,
                   branch]  # fmt: skip
        env = {key: value for key, value in os.environ.items() if key != 'CLAUDECODE'}
        done = run(program, env=env)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn(f'chore(migration): create {work}', done.stdout)
        log = run(['git', '-C', path, 'log', '-1', '--format=%s', '--name-only']).stdout.split()
        self.assertEqual(log[:2], ['chore(migration):', 'create'])
        self.assertIn('migration/index.json', log)
        self.assertIn(f'migration/{work}.md', log)
        done = run(program, env=env)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(run(['git', '-C', path, 'rev-list', '--count', 'HEAD']).stdout.strip(), '2')
        other = program[:-1] + ['feat/total']
        self.assertEqual(run(other, env=env).stdout, '')
        version = [word if word != 'after-open' else 'version' for word in program]
        done = run(version, env=env)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(run(['git', '-C', path, 'status', '--porcelain']).stdout, ' M migration/index.json\n')
        with open(os.path.join(path, 'migration', 'index.json'), encoding='utf-8') as handle:
            self.assertEqual(json.load(handle)['fixes'][work]['status'], 'done')
        published = [word if word != 'after-open' else 'published' for word in program]
        self.assertEqual(run(published, env=env).stdout, '')

    def test_the_agent_of_a_migration_record_is_the_variable_the_profile_names(self):
        """The commit of the records ends with the agent's line when the variable --agent-env names is set, whatever
        other variable is: CLAUDECODE set and SAMPLE_AGENT not, no line; SAMPLE_AGENT set, the line."""
        scripts = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(COMMAND))), 'workspace', 'scripts')
        clean = {key: value for key, value in os.environ.items() if key not in ('CLAUDECODE', 'SAMPLE_AGENT')}
        bodies = []
        for name, env in (('one', {'CLAUDECODE': '1'}), ('two', {'SAMPLE_AGENT': '1'})):
            path, branch = os.path.join(self.top, name, 'repo'), 'fix-qa/total'
            os.makedirs(path)
            for words in (['init', '-q', '-b', branch], ['config', 'user.email', 'a@example.com'],
                          ['config', 'user.name', 'a'], ['commit', '-q', '--allow-empty', '-m', 'start']):  # fmt: skip
                run(['git', '-C', path, *words])
            start = run(['git', '-C', path, 'rev-parse', 'HEAD']).stdout.strip()
            run(['git', '-C', path, 'config', f'branch.{branch}.start', start])
            done = run(['bash', os.path.join(COMMAND, 'aiwp-migration.sh'), '--root', self.top, '--library',
                        os.path.join(scripts, 'lib', 'flow-migration.sh'), '--writer',
                        os.path.join(scripts, 'flow-migration.py'), '--dir', 'migration', '--agent-env', 'SAMPLE_AGENT',
                        '--in-path', '--flat', 'after-open', '2026-12-22-total', path, branch],
                       env={**clean, **env}, cwd=os.path.join(self.top, 'elsewhere'))  # fmt: skip
            self.assertEqual(done.returncode, 0, done.stderr)
            bodies.append(run(['git', '-C', path, 'log', '-1', '--format=%B']).stdout)
        self.assertNotIn('[#automatic-agent-commit]', bodies[0])
        self.assertIn('[#automatic-agent-commit]', bodies[1])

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
        for wrong in ({'who': 'a\nb'}, {'who': ''}, {'pull_request': 'gh'}):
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


class FixRecords(Lab):
    """G-125: the way down an adoption leaves pending, recorded as a published fix with no path, and taken down by
    bugfix down <work> as any published fix whose path closed."""

    def setUp(self):
        """The Lab's profile with a publication of its own, and the publication component beside the workbranch
        stand-in (its log command writes the pushed step)."""
        super().setUp()
        self.data['caller']['publication'] = json.loads(json.dumps(PUBLICATION))
        self.save()
        parts = os.path.join(self.top, 'parts', 'publication')
        shutil.copytree(PUBLICATION_COMPONENT, parts, ignore=PUBLICATION_LEFT_OUT)
        self.locks = os.path.join(self.root, '.work', 'merges')

    def context(self):
        """A release Context of the Lab's profile, holding its locks."""
        ctx = release.Context(caller.Profile(self.profile), '', False, True)
        self.addCleanup(ctx.close)
        return ctx

    def test_the_record_of_a_fix_with_no_path(self):
        """The record in the format of today: one line, path, branch and target; an earlier adoption of the same
        repository reused, never written twice; a name taken gets -2; a record with no target refused; read alone by
        its program."""
        made = fix_record.record(self.locks, 'projects/billing-api', 'billing-api', 'qa', '2026-12-27')
        self.assertEqual(made, ('2026-12-27-adopt-billing-api', 'fix-qa/adoption', 'qa'))
        with open(os.path.join(self.locks, '.fixes', made[0]), encoding='utf-8') as handle:
            self.assertEqual(handle.read(), 'projects/billing-api\tfix-qa/adoption\tqa\n')
        self.assertEqual(fix_record.record(self.locks, 'projects/billing-api', 'billing-api', 'main', '2026-12-28'),
                         made)  # fmt: skip
        other = fix_record.record(self.locks, 'projects/Billing_API', 'Billing_API', 'main', '2026-12-27')
        self.assertEqual(other, ('2026-12-27-adopt-billing-api-2', 'fix-main/adoption', 'main'))
        self.assertEqual(fix_record.read(self.locks, made[0]), ('projects/billing-api', 'fix-qa/adoption', 'qa'))
        self.assertIsNone(fix_record.read(self.locks, '2026-12-27-other'))
        self.assertEqual(fix_record.slug('acme--billing-web'), 'acme-billing-web')
        self.write('root/.work/merges/.fixes/2026-01-01-adopt-x', 'projects/x\tfix-qa/adoption\tdeveloper\n')
        with self.assertRaises(fix_record.Refused) as raised:
            fix_record.record(self.locks, 'projects/x', 'x', 'qa', label='.work/merges/.fixes')
        self.assertEqual(str(raised.exception), 'the record .work/merges/.fixes/2026-01-01-adopt-x names no target '
                         '(main or qa): tell the human')  # fmt: skip
        program = os.path.join(COMMAND, 'lib', 'fix_record.py')
        done = run([sys.executable, '-I', program, self.locks, 'read', made[0]])
        self.assertEqual((done.returncode, done.stdout), (0, 'projects/billing-api\nfix-qa/adoption\nqa\n'))
        self.assertEqual(run([sys.executable, '-I', program, self.locks, 'read', 'none']).returncode, 1)
        self.assertEqual(run([sys.executable, '-I', program, self.locks]).returncode, 2)

    def test_an_adoption_records_its_way_down_once(self):
        """adoption_down: the record, what the fix decided (its commit and tag) and the pushed step of its log, written
        once however many times the adoption runs; the record is then the fix of its work, with no path."""
        ctx, sha = self.context(), 'a' * 40
        src = self.folder('projects/billing-api')
        for _time in range(2):
            work = release.adoption_down(ctx, src, 'qa', sha, 'v1.0.1')
        self.assertRegex(work, r'^\d{4}-\d{2}-\d{2}-adopt-billing-api$')
        self.assertEqual(os.listdir(os.path.join(self.locks, '.fixes')), [work])
        state = release.fix_state(ctx, src, work)
        self.assertEqual((state['commit'], state['tag'], state['branch'], state['target']),
                         (sha, 'v1.0.1', 'fix-qa/adoption', 'qa'))  # fmt: skip
        pushed = [item for item in release.read_log(release.fix_log(ctx, src, work)) if item.get('step') == 'pushed']
        self.assertEqual([(item['run'], item['sha'], item['branch'], item['target'], item['repo']) for item in pushed],
                         [('fix qa', sha, 'fix-qa/adoption', 'qa', src)])  # fmt: skip
        branch, target, repos = release.fix_paths(ctx, work)
        self.assertEqual((branch, target, [found for _item, found in repos]), ('fix-qa/adoption', 'qa', [src]))
        self.assertEqual(repos[0][0]['path'], os.path.join(self.root, 'works', work, 'billing-api'))
        self.assertTrue(repos[0][0]['record'])
        self.assertEqual(release.fix_tags(ctx, src, work), ['v1.0.1'])
        os.unlink(release.fix_log(ctx, src, work))
        self.assertIsNone(release.recorded_fix(ctx, work))

    def test_a_work_with_no_path_and_no_published_record_is_refused(self):
        """A work with no path that no record names, or whose record is not published, keeps today's refusal."""
        ctx = self.context()
        fix_record.record(self.locks, 'projects/billing-api', 'billing-api', 'qa', '2026-12-27')
        for work in ('2026-12-27-none', '2026-12-27-adopt-billing-api'):
            with redirect_stdout(io.StringIO()), mock.patch('sys.stderr', new_callable=io.StringIO) as err:
                with self.assertRaises(release.Exit) as raised:
                    release.fix_paths(ctx, work)
            self.assertEqual(raised.exception.code, 1)
            self.assertIn(f'no fix in {work}: open it first', err.getvalue())

    def test_the_adoption_says_the_fix_it_recorded(self):
        """qa <repo> --create with a way down left pending: the fix recorded after the publication, said with the
        command that takes it down; none left, nothing recorded."""
        self.data['caller']['publication']['adopt'] = ['python3', 'adopt.py']
        self.save()
        ctx, sha = self.context(), 'b' * 40
        src = self.folder('projects/billing-api')
        for down, recorded in ((f'qa\t{sha}\tv1.0.1', True), ('-\t-\t-', False)):
            tsv = f'present\t{"c" * 40}\tpresent\t-\t{down}\t{"d" * 40}\t{"e" * 40}\twhy\n'
            with (
                mock.patch.object(release, 'git', return_value=mock.Mock(returncode=0, stdout='', stderr='')),
                mock.patch.object(release, 'captured', return_value=(0, tsv, '')),
                mock.patch.object(release, 'shows', return_value=0),
                mock.patch.object(release, 'adoption_down', return_value='2026-12-27-adopt-billing-api') as record,
                redirect_stdout(io.StringIO()) as out,
            ):
                self.assertEqual(release.adopt(ctx, [], ['billing-api', '--create']), 0)
            self.assertEqual(record.call_args_list, [mock.call(ctx, src, 'qa', sha, 'v1.0.1')] if recorded else [])
            said = out.getvalue().splitlines()
            self.assertEqual(said[-1], 'adoption done: projects/billing-api')
            line = ("way down pending: recorded as the fix 2026-12-27-adopt-billing-api: under the person's /bugfix "
                    '--merge 2026-12-27-adopt-billing-api, aiwp-cmds.sh bugfix down 2026-12-27-adopt-billing-api takes '
                    'it down (aiwp-cmds.sh bugfix --help)')  # fmt: skip
            self.assertEqual(line in said, recorded)

    def test_a_record_is_taken_down_as_a_published_fix(self):
        """bugfix down <work> of a record: the order, the lock, the fetch, then the rest of its way down, as for a
        published fix whose path closed; at its end no work to close, the order spent once; no migration point and no
        down program for a fix with no path or no tag."""
        self.data['caller']['words'] = {'migration': ['python3', '{root}/bin/echo.py']}
        self.data['caller']['publication']['fix'] = {'down': ['python3', 'down.py', 'down']}
        self.save()
        ctx, sha = self.context(), 'a' * 40
        src = os.path.realpath(self.folder('projects/billing-api'))
        work = release.adoption_down(ctx, src, 'qa', sha, '')
        with (
            mock.patch.object(ctx, 'orders') as orders,
            mock.patch.object(release, 'fetch'),
            mock.patch.object(release, 'fix_unpublished', return_value=False),
            mock.patch.object(release, 'way_down_rest', return_value=0) as rest,
        ):
            self.assertEqual(release.bugfix_down(ctx, [], work), 0)
        self.assertEqual(orders.call_args_list[-1], mock.call('bugfix', 'merge', work))
        self.assertEqual(rest.call_args.args[1:4], (work, 'fix-qa/adoption', 'qa'))
        repos = rest.call_args.args[4]
        with mock.patch.object(release, 'captured') as asked:
            self.assertIsNone(release.migration_point(ctx, 'mode', work, repos, 'fix-qa/adoption'))
        asked.assert_not_called()
        self.assertIsNone(release.down_program(ctx, src, release.fix_tags(ctx, src, work)))
        self.assertIsNotNone(release.down_program(ctx, src, ['v1.0.1']))
        with (
            mock.patch.object(release.order_bridge, 'spent') as spent,
            mock.patch.object(release, 'way_down_paths', return_value=[]),
            mock.patch.object(release, 'captured') as asked,
            mock.patch.object(release, 'fix_closing', return_value=False) as closing,
            redirect_stdout(io.StringIO()) as out,
        ):
            self.assertEqual(release.fix_done(ctx, work, 'fix-qa/adoption', repos, 'qa'), 0)
        closing.assert_called_once_with(ctx, work, repos, 'qa')
        asked.assert_not_called()
        self.assertEqual(out.getvalue(), 'fix done: fix-qa/adoption\n')
        spent.assert_called_once_with(ctx.profile, 'bugfix', 'merge', work)


KIND = 'import sys\nprint("custom" if sys.argv[-1].startswith("custom") else "project")\n'
DIRECT = """import json, os, sys
words = sys.argv[1:]
with open(os.path.join(os.path.dirname(__file__), 'direct.log'), 'a') as log:
    log.write(json.dumps(words) + '\\n')
given = [w for w in words[3:] if not w.startswith('-')] if words[0] == 'targets' else []
if words[0] == 'targets':
    print('\\n'.join(given or ['custom', 'custom/pocs/a']))
elif '--tsv' in words:
    print(open(os.path.join(os.path.dirname(__file__), 'rows.tsv')).read(), end='')
else:
    print('plan: ' + ' '.join(words[1:]))
"""


class DirectPromotions(Lab):
    """G-124: the repositories of a kind promoted straight from developer to main in one call (lib/direct.py): the
    dispatch, its refusals, the order of its steps, the words of its publication, the listing and the copy of main."""

    def setUp(self):
        """The Lab's profile with a publication and its direct promotion, the kind and the plan by stand-ins."""
        super().setUp()
        self.write('root/bin/kind.py', KIND)
        self.write('root/bin/direct.py', DIRECT)
        self.data['caller']['programs']['git_flow'] = 'bin/kind.py'
        self.data['caller']['publication'] = json.loads(json.dumps(PUBLICATION))
        self.data['caller']['publication']['direct'] = {
            'kind': 'custom', 'one': 'a repository of custom/',
            'many': 'the repositories of custom/ (custom, custom/pocs/<name>, custom/tools/<name>)',
            'plan': ['python3', '{root}/bin/direct.py'],
            'copy': {'repository': 'custom', 'run': ['python3', '{root}/bin/echo.py'],
                     'refresh': 'custom-main --refresh'},
        }  # fmt: skip
        self.save()

    def context(self):
        """A release Context of the Lab's profile, holding its locks."""
        ctx = release.Context(caller.Profile(self.profile), '', False, True)
        self.addCleanup(ctx.close)
        return ctx

    def refused(self, code, said, call, *args):
        """A call that ends with code, said on stderr."""
        with redirect_stdout(io.StringIO()), mock.patch('sys.stderr', new_callable=io.StringIO) as err:
            with self.assertRaises(release.Exit) as raised:
                call(*args)
        self.assertEqual(raised.exception.code, code, err.getvalue())
        self.assertIn(said, err.getvalue())

    def test_the_kind_of_a_call(self):
        """Every target of the kind: the direct promotion; none: the projects'; both: a usage error, today's words; the
        value of an option of the projects is no target; a profile with no direct promotion asks no kind."""
        ctx = self.context()
        self.assertTrue(direct.is_direct(ctx, ['custom', 'custom/pocs/a/', '--major', 'custom']))
        self.assertFalse(direct.is_direct(ctx, ['--open', 'billing-api', '--rc', 'custom=v1']))
        self.assertTrue(direct.is_direct(ctx, ['custom', '--untested', 'billing-api']))
        self.refused(2, 'promote main takes the projects of projects/ or the repositories of custom/ (custom, '
                     'custom/pocs/<name>, custom/tools/<name>), never both in one call: promote each kind by its own '
                     'call, each under its own /promote main',
                     direct.is_direct, ctx, ['custom', 'billing-api'])  # fmt: skip
        del self.data['caller']['publication']['direct']
        self.save()
        with mock.patch.object(direct, 'kind') as asked:
            self.assertFalse(direct.is_direct(self.context(), ['custom']))
        asked.assert_not_called()

    def test_the_refusals_of_its_forms(self):
        """qa of the kind, with --plan or without; an option of the projects; --major with no target; any other
        option: each a usage error before anything else."""
        ctx = self.context()
        for words, said in (
            (['qa', 'custom'], 'a repository of custom/ has no qa: it goes from developer straight to main by /promote '
                               'main (promote main <target>)'),
            (['qa', '--plan', 'custom/pocs/a'], 'has no qa: it goes from developer straight to main, promote main '
                                                '--plan custom/pocs/a'),
            (['main', 'custom', '--test', 'x'], '--test: a repository of custom/ is promoted from developer straight '
                                                'to main, with no candidate and no suite of a project: promote main '
                                                '<target> [--major <target>]'),
            (['main', 'custom', '--major'], '--major needs a target'),
            (['main', '--open', 'custom'], 'unknown option: --open'),
        ):  # fmt: skip
            with mock.patch.object(ctx, 'orders') as orders:
                self.refused(2, said, release.promote, ctx, [], words)
            orders.assert_not_called()

    def test_a_promotion_in_its_order(self):
        """The order, the targets, the fetch, the plan; every version commit before any publication; each target
        published in the plan's order, the last one with the order; a target left out, said; the copy of main, the
        requests that reached main, the closing check of each target published, the order spent, the report."""
        ctx, events = self.context(), []
        c1, c2 = 'a' * 40, 'b' * 40
        self.write('root/bin/rows.tsv', f'custom\tpromote\tv1.1.0\t1.1.0\t{"c" * 40}\t{"d" * 40}\twhy\n'
                   f'custom/pocs/a\tdone\tv1.0.0\t1.0.0\t{c2}\t{c2}\twhy\n'
                   'custom/tools/b\tskip\t\t\t\t-\tnothing to promote\n')  # fmt: skip

        def publish(_ctx, path, _src, row, commit, last, held):
            events.append(('publish', path, row['action'], commit, last))
            if last:
                held.append(True)

        with (
            mock.patch.object(ctx, 'orders', side_effect=lambda *a: events.append(('order', *a))),
            mock.patch.object(release, 'fetch', side_effect=lambda src, _r: events.append(('fetch', src))),
            mock.patch.object(direct, 'version_commit', side_effect=lambda *a: events.append(('version', a[1])) or c1),
            mock.patch.object(direct, 'publish', side_effect=publish),
            mock.patch.object(direct, 'copy_main', side_effect=lambda _c, *made: events.append(('copy', *made))),
            mock.patch.object(release, 'release_requests', return_value=0) as requests,
            mock.patch.object(release, 'promotion_closing',
                              side_effect=lambda _c, repos, *rest: events.append(('closing', repos, *rest)) or []),
            mock.patch.object(release.order_bridge, 'spent') as spent,
            redirect_stdout(io.StringIO()) as out,
        ):  # fmt: skip
            self.assertEqual(release.promote(ctx, [], ['main', 'custom', 'custom/pocs/a', 'custom/tools/b']), 0)
        self.assertEqual(events[0], ('order', 'promote', 'main'))
        self.assertEqual([e[0] for e in events[1:]],
                         ['fetch'] * 3 + ['version', 'publish', 'publish', 'copy', 'copy', 'closing'])  # fmt: skip
        self.assertEqual([(path, tag, commit) for path, _src, tag, commit in events[-1][1]],
                         [('custom', 'v1.1.0', c1), ('custom/pocs/a', 'v1.0.0', c2)])  # fmt: skip
        self.assertEqual(events[-1][2:], (('main', 'developer'), True))
        self.assertEqual([e[1:] for e in events if e[0] == 'publish'],
                         [('custom', 'promote', c1, True), ('custom/pocs/a', 'done', c2, False)])  # fmt: skip
        requests.assert_called_once_with(ctx, 'main', f'custom={c1},custom/pocs/a={c2}')
        spent.assert_called_once_with(ctx.profile, 'promote', 'main', 'main')
        self.assertEqual(out.getvalue().splitlines(), ['promotion done', f'  custom: v1.1.0 at {c1}',
                                                       f'  custom/pocs/a: v1.0.0 at {c2}',
                                                       '  custom/tools/b: left out (nothing to promote)'])  # fmt: skip
        with open(os.path.join(self.root, 'bin', 'direct.log'), encoding='utf-8') as handle:
            calls = [json.loads(line) for line in handle]
        self.assertEqual(calls[0], ['targets', '--root', self.root, 'custom', 'custom/pocs/a', 'custom/tools/b'])
        self.assertEqual(calls[1][:7], ['plan', '--root', self.root, '--remote', 'origin', '--tsv', '--date'])

    def test_the_words_of_a_publication(self):
        """A target published on the chain developer -> main, its proof recorded untested first, by promote --to main
        --ref <its version commit> --tag <its tag>, the local refs following, with the order when it is the last; one
        the remote holds already (done), with no remote: nothing published, said."""
        ctx = self.context()
        src = os.path.join(self.top, 'repo')
        run(['git', 'init', '-q', src])
        run(['git', '-C', src, 'remote', 'add', 'origin', os.path.join(self.top, 'remote.git')])
        row = {'path': 'custom', 'action': 'promote', 'tag': 'v1.1.0', 'sha': 'c' * 40}
        with (
            mock.patch.object(release, 'remote_tip', return_value='d' * 40),
            mock.patch.object(release, 'captured', return_value=(0, '', '')) as proved,
            mock.patch.object(release, 'publish_step', return_value=(0, False)) as step,
            redirect_stdout(io.StringIO()) as out,
        ):
            direct.publish(ctx, 'custom', src, row, 'a' * 40, True, [])
        prove = proved.call_args.args[0]
        self.assertEqual(prove[prove.index('--commit') + 1 :][:4], ['a' * 40, '--base', 'd' * 40, '--untested'])
        argv = step.call_args.args[1]
        for option, value in (('--to', 'main'), ('--ref', 'a' * 40), ('--tag', 'v1.1.0')):
            self.assertEqual(argv[argv.index(option) + 1], value)
        self.assertIn('--follow-local', argv)
        self.assertEqual(step.call_args.args[2:4], ('main', True))
        with open(argv[argv.index('--flow') + 1], encoding='utf-8') as handle:
            flow = json.load(handle)
        self.assertEqual((flow['branches'], flow['tags']), (['developer', 'main'], {}))
        self.assertEqual(out.getvalue(), f'in production: custom: main and developer at {"a" * 12}, tagged v1.1.0\n')
        run(['git', '-C', src, 'remote', 'remove', 'origin'])
        with mock.patch.object(release, 'shows') as shown, redirect_stdout(io.StringIO()) as out:
            direct.publish(ctx, 'custom', src, {**row, 'action': 'done'}, 'a' * 40, False, [])
        shown.assert_not_called()
        self.assertIn('already in production: custom: main and developer at', out.getvalue())

    def test_the_listing_follows_the_projects(self):
        """promote main --plan: the projects, then every repository of the kind (each fetched), with --all; with
        targets of the kind, their plan alone; qa lists no repository of the kind."""
        ctx = self.context()
        with (
            mock.patch.object(release, 'program_listing', return_value=0) as projects,
            mock.patch.object(release, 'fetch') as fetched,
            mock.patch.object(release, 'shows', return_value=0) as shown,
        ):
            self.assertEqual(release.promote(ctx, [], ['main', '--plan']), 0)
            self.assertEqual(shown.call_args.args[0][-3:], ['--remote', 'origin', '--all'])
            self.assertEqual(fetched.call_count, 2)
            self.assertEqual(release.promote(ctx, [], ['main', '--plan', 'custom']), 0)
            self.assertEqual(shown.call_args.args[0][-3:], ['--remote', 'origin', 'custom'])
            shown.reset_mock()
            self.assertEqual(release.promote(ctx, [], ['qa', '--plan']), 0)
            shown.assert_not_called()
        self.assertEqual(projects.call_count, 2)

    def test_the_copy_of_main(self):
        """The copy of main of the repository the profile names, made again at the new main; a failure, an attention
        line naming the command that makes it again; another repository, none."""
        ctx = self.context()
        with mock.patch.object(release, 'shows', return_value=1) as shown, redirect_stdout(io.StringIO()) as out:
            direct.copy_main(ctx, 'custom', 'a' * 40)
            direct.copy_main(ctx, 'custom/pocs/a', 'a' * 40)
        self.assertEqual(shown.call_count, 1)
        self.assertEqual(shown.call_args.args[0][-1], 'a' * 40)
        self.assertEqual(out.getvalue(), 'attention: the copy of main of custom/ the stacks start from still holds the '
                                         'old main: aiwp-cmds.sh custom-main --refresh\n')  # fmt: skip

    def test_the_usage_names_the_kind(self):
        """The usage of a profile with a direct promotion names its form and the repositories of its kind."""
        text = caller.usage_text(caller.Profile(self.profile))
        self.assertIn('promote main <target>... [--major <target>]...\n        Promotes the repositories of custom/ '
                      '(custom, custom/pocs/<name>, custom/tools/<name>) straight from developer to main',
                      text)  # fmt: skip

    def test_a_wrong_direct_section(self):
        """A direct section of the wrong shape is a wrong profile."""
        self.data['caller']['publication']['direct']['copy'] = {'run': ['x']}
        self.save()
        with self.assertRaises(caller.Usage):
            caller.Profile(self.profile)


class Profiles(unittest.TestCase):
    """The two profiles of this folder."""

    def beside(self, path, folder):
        """A copy of a profile whose root is an empty layout in folder: the programs it names are links to this tree's,
        its works and its data root are not there or empty."""
        with open(path, encoding='utf-8') as handle:
            data = json.load(handle)
        real = os.path.normpath(os.path.join(os.path.dirname(path), data['root']))
        above, root = os.path.dirname(real), os.path.join(folder, 'above', 'root')
        os.makedirs(root)
        os.makedirs(os.path.join(root, data['data_root'].get('repository') or data['data_root']['path']))
        for source, target in ((above, os.path.dirname(root)), (real, root)):
            for name in ('components', 'workspace', 'scripts', 'tests', 'docker', 'rules'):
                if os.path.isdir(os.path.join(source, name)):
                    os.symlink(os.path.join(source, name), os.path.join(target, name))
        copy = os.path.join(folder, 'profile.json')
        with open(copy, 'w', encoding='utf-8') as handle:
            json.dump({**data, 'root': root}, handle)
        return copy

    def test_they_load(self):
        """Each is read by the command and by workbranch, its usage whole."""
        for side, path in PROFILES.items():
            done = run(['bash', SCRIPT, '--profile', path, '--help'], cwd='/')
            self.assertEqual((side, done.returncode, done.stderr), (side, 0, ''))
            self.assertNotRegex(done.stdout, r'(?m)^@|\{[a-z]+\}')
            entry = os.path.join(os.path.dirname(COMMAND), 'workbranch', 'workbranch.py')
            with tempfile.TemporaryDirectory() as folder:
                copy = self.beside(path, folder)
                done = run([sys.executable, '-I', '-B', entry, '--profile', copy, 'status', '1999-01-01-none'], cwd='/')
            self.assertEqual((side, done.returncode), (side, 0), done.stderr)
            self.assertIn('no work 1999-01-01-none', done.stdout + done.stderr)

    def test_what_leaves_has_no_terms_scan_and_keeps_the_secret_scan(self):
        """AC-8, each profile: the checks of what a push sends, as the hooks and push run them (leave, with the
        profile's scanner and its secret scan given by a stand-in), pass a commit holding a word a company would keep
        with no line about it, and refuse a commit holding a secret."""
        scan = '#!/usr/bin/env bash\nif git -C "$1" log -p $2 | grep -q "^+.*LEAKED"; then echo "finding"; exit 1; fi\n'
        for side, path in PROFILES.items():
            with tempfile.TemporaryDirectory() as folder:
                copy = self.beside(path, folder)
                stand_in = os.path.join(folder, 'scan.sh')
                with open(stand_in, 'w', encoding='utf-8') as handle:
                    handle.write(scan)
                os.chmod(stand_in, 0o755)
                with open(copy, encoding='utf-8') as handle:
                    data = json.load(handle)
                data['caller']['secret_scan'] = {'command': [stand_in]}
                with open(copy, 'w', encoding='utf-8') as handle:
                    json.dump(data, handle)
                repo = os.path.join(folder, 'repo')
                run(['git', 'init', '-q', '-b', 'feat/invoice-total', repo])
                for words in (['config', 'user.email', 'a@example.com'], ['config', 'user.name', 'a'],
                              ['commit', '-q', '--allow-empty', '-m', 'start']):  # fmt: skip
                    run(['git', '-C', repo, *words])
                base = run(['git', '-C', repo, 'rev-parse', 'HEAD']).stdout.strip()
                said = []
                for name, text in (('notes.txt', 'made for acmecorp\n'), ('config.txt', 'KEY=LEAKED\n')):
                    with open(os.path.join(repo, name), 'w', encoding='utf-8') as handle:
                        handle.write(text)
                    run(['git', '-C', repo, 'add', name])
                    run(['git', '-C', repo, 'commit', '-q', '-m', f'feat: {name}'])
                    head = run(['git', '-C', repo, 'rev-parse', 'HEAD']).stdout.strip()
                    said.append(run(['bash', SCRIPT, '--profile', copy, 'leave', repo, head, '--not', base], cwd='/'))
                    base = head if name == 'notes.txt' else base
                kept, secret = said
                self.assertEqual((side, kept.returncode), (side, 0), kept.stderr)
                self.assertIn('(env-files, secrets)', kept.stdout)
                self.assertNotRegex(kept.stdout + kept.stderr, r'(?i)term|company|WARNING')
                self.assertEqual((side, secret.returncode), (side, 1), secret.stdout)
                self.assertIn('a secret', secret.stderr)
                self.assertNotRegex(secret.stdout + secret.stderr, r'(?i)term|company')

    def test_their_programs_are_there(self):
        """Every program and script a profile names exists."""
        for side, path in PROFILES.items():
            profile = caller.Profile(path)
            given = [w if isinstance(w, list) else [w] for w in profile.data['programs'].values()]
            given += [profile.data['scanner'], profile.data['locks']['program'], *profile.data['points'].values()]
            named = [profile.path(w.replace('{root}', profile.root).replace('{profile}', path))
                     for words in given for w in words if '/' in w or w == '{profile}']  # fmt: skip
            self.assertGreater(len(named), 8)
            named += [profile.program(name) for name in caller.PROGRAMS]
            for entry in profile.section('commands').values():
                named += [w for w in profile.argv(entry['run']) if w.startswith('/')]
            for entry in profile.section('points').values():
                named += [w for words in entry for w in profile.argv(words) if w.startswith('/')]
            publication = profile.section('publication')
            for words in [publication['version']['run'], publication['orders'].get('root') or [],
                          publication.get('documents') or [], *(publication.get('plans') or {}).values()]:  # fmt: skip
                named += [w for w in profile.argv(words) if w.startswith('/')]
            missing = sorted({p for p in named if re.search(r'\.(sh|py|json)$', p) and not os.path.isfile(p)})
            self.assertEqual((side, missing), (side, []))

    def test_who_an_agent_is(self):
        """Both profiles say an agent runs the command by the variable the command of today reads for its commits."""
        old = {'product': 'scripts/aiwp-cmds.sh', 'maintenance': 'tests/caw-work.sh'}
        for side, path in PROFILES.items():
            profile = caller.Profile(path)
            with open(profile.path(old[side]), encoding='utf-8') as handle:
                read = re.findall(r'\[ -[nz] "\$\{(\w+):-\}" \][^\n]*\[#automatic-agent-commit\]', handle.read())
            self.assertEqual((side, set(read)), (side, {profile.data['agent_env']}))

    def test_a_repository_not_adopted(self):
        """I-133: a start from before the adoption is taken by the product and refused by the maintenance."""
        given = {side: caller.Profile(path).caller.get('pre_adoption') for side, path in PROFILES.items()}
        self.assertEqual(given, {'product': None, 'maintenance': 'refuse'})

    def test_each_works_on_what_its_profile_gives_from_another_folder(self):
        """AC-3, each profile: copied with its root in a layout of its own, its remote and its agent's variable
        changed, and read from a folder that is no part of either tree, every place the command and its scripts get is
        the copy's: the facts of the scripts of one side, each absolute place of an argv of the profile (in the copy's
        layout or the command's own folder), the remote and the agent's variable given to the programs of one side, and
        the command's own status, which reads the copy's works."""
        for side, path in PROFILES.items():
            with tempfile.TemporaryDirectory() as folder:
                folder = os.path.realpath(folder)
                copy = self.beside(path, folder)
                with open(copy, encoding='utf-8') as handle:
                    data = json.load(handle)
                data.update(remote='upstream', agent_env='SAMPLE_AGENT')
                with open(copy, 'w', encoding='utf-8') as handle:
                    json.dump(data, handle)
                root, elsewhere = data['root'], os.path.join(folder, 'elsewhere')
                os.makedirs(elsewhere)
                facts_py = os.path.join(COMMAND, 'lib', 'side_facts.py')
                done = run([sys.executable, '-I', '-B', facts_py, copy, 'settings'], cwd=elsewhere)
                self.assertEqual((side, done.returncode), (side, 0), done.stderr)
                facts = dict(word.split('=', 1) for word in shlex.split(done.stdout))
                self.assertEqual((side, facts['root'], facts['remote']), (side, root, 'upstream'))
                self.assertEqual((side, facts['works']), (side, os.path.join(root, '.work', 'clones')))
                self.assertTrue(facts['scripts'].startswith(folder + os.sep), (side, facts['scripts']))
                self.assertTrue(facts['data_repository'].startswith(root), (side, facts['data_repository']))
                profile = caller.Profile(copy)
                publication = profile.section('publication')
                argvs = [
                    publication['version']['run'],
                    publication['documents'],
                    publication['fix']['down'],
                    *profile.section('words').values(),
                    *(e['run'] for e in profile.section('commands').values()),
                ]
                places = [word for words in argvs for word in profile.argv(words) if word.startswith('/')]
                self.assertGreater(len(places), 10, side)
                outside = [p for p in places if not p.startswith((folder + os.sep, COMMAND + os.sep))]
                self.assertEqual((side, outside), (side, []))
                version = profile.argv(publication['version']['run'])
                self.assertEqual(version[version.index('--remote') + 1], 'upstream', side)
                migration = profile.argv(profile.section('words')['migration'])
                self.assertEqual(migration[migration.index('--agent-env') + 1], 'SAMPLE_AGENT', side)
                self.assertIn(root, profile.argv(publication['documents'])[-1], side)
                done = run(['bash', SCRIPT, '--profile', copy, 'status', '1999-01-01-none'], cwd=elsewhere)
                self.assertEqual((side, done.returncode), (side, 0), done.stderr)
                self.assertIn('no work 1999-01-01-none', done.stdout + done.stderr)
                self.assertNotIn(os.path.dirname(os.path.dirname(COMMAND)), done.stdout + done.stderr, side)

    def test_no_place_of_its_own_folder_and_no_logic_of_a_component(self):
        """AC-11: from its own folder a file of the command finds only its own code (its lib/, its scripts, usage.txt),
        never a place above it, nor a place from the folder of a program it is given; no file pushes, creates a tag,
        moves a ref or writes a session's PATH itself (workbranch, publication, session-env do), and none reads the
        session's variables by their names: the profile names them."""
        own = re.compile(r'BASH_SOURCE|__file__|command_folder|COMMAND_FOLDER')
        above = re.compile(r'\.\./|/\.\.(\W|$)|pardir|[\'"]\.\.[\'"]')
        from_program = re.compile(r'dirname "\$\w+"\)/\.\.')
        component = re.compile(
            r'\bgit\b(\s+-C\s+\S+)?\s+(push|update-ref)\b|\bgit\b(\s+-C\s+\S+)?\s+tag\s+-[afdm]|'
            r"\[\s*'git',[^\]]*'(push|update-ref)'|export PATH="
        )
        session = re.compile(
            r'(\$\{?|environ(\.get)?\(\s*\[?\s*[\'"])(CLAUDECODE|CLAUDE_CODE_SESSION_ID)\b|\{0,127\}|\$\{!session_env|'
            r'environ(\.get)?\(\s*(variable|locks)'
        )
        found = []
        for folder, dirs, files in os.walk(COMMAND):
            dirs[:] = [d for d in dirs if d not in ('__pycache__', 'tests')]
            for name in files:
                if not name.endswith(('.sh', '.py')):
                    continue
                rel = os.path.relpath(os.path.join(folder, name), COMMAND)
                with open(os.path.join(folder, name), encoding='utf-8') as handle:
                    for number, line in enumerate(handle, 1):
                        code = line.split(' #', 1)[0] if not line.lstrip().startswith('#') else ''
                        if (own.search(code) and above.search(code)) or from_program.search(code):
                            found.append(f'{rel}:{number}: a place from its own folder: {line.strip()}')
                        if component.search(code) or session.search(code):
                            found.append(f'{rel}:{number}: what a component or the profile gives: {line.strip()}')
        self.assertEqual(found, [])

    def test_one_command_for_both(self):
        """No file of the command holds the names of the retired validation, nor a side's name in a condition."""
        retired = re.compile('|'.join(f'{word}-terms' for word in ('core', 'accept', 'repo')) + '|AIWP_' + 'TERMS')
        for folder, dirs, files in os.walk(COMMAND):
            dirs[:] = [d for d in dirs if d != '__pycache__']
            for name in files:
                with open(os.path.join(folder, name), encoding='utf-8') as handle:
                    self.assertIsNone(retired.search(handle.read()), name)
        for name in (
            'aiwp-cmds.sh',
            *(f'lib/{n}' for n in os.listdir(os.path.join(COMMAND, 'lib')) if n[-3:] == '.py'),
        ):
            with open(os.path.join(COMMAND, name), encoding='utf-8') as handle:
                self.assertNotRegex(handle.read(), r'(if|case|==|=).*\b(product|maintenance)\b', name)


if __name__ == '__main__':
    unittest.main()
