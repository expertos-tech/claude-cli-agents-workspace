"""What the tests of aiwp-cmds.sh and lib/ (test_command_*.py) share: the places of the command, a stand-in of
workbranch that prints its arguments, the Lab every test of the command builds on (a root with a stand-in of the
components, a works folder and a profile of its own, in temporary folders, a link to the repository holding this
test standing for a repository), the publication of its profile and PublicationLab, the base of Publications. It
holds no test, and its name does not start with test_, so discovery never takes it for tests. Its importer puts
this folder and lib/ on sys.path first."""

import json
import os
import shutil
import subprocess
import tempfile
import unittest

import caller
import release
import scratch  # noqa: F401  (TMPDIR, required: scratch.py)

HERE = os.path.dirname(os.path.abspath(__file__))
COMMAND = os.path.dirname(HERE)
SCRIPT = os.path.join(COMMAND, 'aiwp-cmds.sh')
SESSION_ENV = os.path.join(os.path.dirname(COMMAND), 'session-env', 'session-env.py')
# The publication component as a profile's components hold it: its entry and the package beside it.
PUBLICATION_COMPONENT = os.path.join(os.path.dirname(COMMAND), 'publication')
PUBLICATION_LEFT_OUT = shutil.ignore_patterns('__pycache__', 'tests', '*.sh', '*.md')
PROFILES = {side: os.path.join(COMMAND, 'profiles', f'{side}.json') for side in ('product', 'maintenance')}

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


PUBLICATION = {
    'flow': {'remote': 'origin', 'branches': ['developer', 'qa', 'main'], 'tags': {'qa': 'v{version}-rc.{n}'},
             'changelog': 'CHANGELOG.md', 'proofs': 'refs/notes/proofs'},
    'locks': '.work/merges',
    'orders': {'folder': '.history/merge-orders', 'commands': {'promote': '/promote', 'bugfix': '/bugfix'}},
    'version': {'by': 'program', 'run': ['python3', '{root}/bin/echo.py']},
}  # fmt: skip


class PublicationLab(Lab):
    """The Lab with a publication of its own: the base of Publications (test_command_promotions.py and
    test_command_fixes.py)."""

    def setUp(self):
        """The Lab's profile with a publication of its own."""
        super().setUp()
        self.data['caller']['publication'] = json.loads(json.dumps(PUBLICATION))
        self.save()

    def context(self):
        """A release Context of the Lab's profile."""
        ctx = release.Context(caller.Profile(self.profile), '', False, True)
        self.addCleanup(ctx.close)
        return ctx
