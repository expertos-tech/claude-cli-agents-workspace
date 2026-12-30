"""Tests for flow.sh: where it finds the component of the flows, what it hands it, and a hook that never fails without
it. Standard library only; the component is a stand-in that prints its arguments.
Run: python3 -m unittest discover -s workspace/scripts/tests -p test_flow_command.py
"""

import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import unittest

PRODUCT = pathlib.Path(__file__).resolve().parents[2]
STAND_IN = 'import json, sys\nprint(json.dumps(sys.argv[1:]))\n'


@unittest.skipUnless(shutil.which('bash'), 'flow.sh needs bash')
class FlowCommand(unittest.TestCase):
    """The product's entry of the flows, on a throwaway workspace."""

    def setUp(self):
        """A workspace holding only the command."""
        self.root = pathlib.Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.root)
        (self.root / 'scripts').mkdir()
        shutil.copy(PRODUCT / 'scripts' / 'flow.sh', self.root / 'scripts' / 'flow.sh')

    def component(self, folder):
        """The stand-in of the component in a folder of components."""
        (folder / 'execution-flow').mkdir(parents=True)
        (folder / 'execution-flow' / 'workspace-flow.py').write_text(STAND_IN)
        return folder

    def run_it(self, *arguments, **environment):
        """The command, with no components in the environment but the ones given."""
        base = {key: value for key, value in os.environ.items() if key != 'AIWP_COMPONENTS'}
        line = ['bash', str(self.root / 'scripts' / 'flow.sh'), *arguments]
        return subprocess.run(line, capture_output=True, text=True, env={**base, **environment}, check=False)

    def test_the_arguments_arrive_whole(self):
        """Its own components win over the ones of the environment, and no argument is split."""
        own = self.component(self.root / 'scripts' / 'components')
        other = self.component(self.root / 'other')
        done = self.run_it('start', 'request', '--', 'a text  with spaces', AIWP_COMPONENTS=str(other))
        side = str(own / 'execution-flow' / 'sides' / 'product.json')
        want = ['--root', str(self.root), '--side', side, 'start', 'request', '--', 'a text  with spaces']
        self.assertEqual(json.loads(done.stdout), want)

    def test_the_components_of_the_environment(self):
        """A workspace with none of its own, as the repository of the product, uses the ones the environment names."""
        done = self.run_it('where', AIWP_COMPONENTS=str(self.component(self.root / 'other')))
        self.assertEqual(json.loads(done.stdout)[-1], 'where')

    def test_no_component(self):
        """A hook says nothing and never holds the session; a command says what is missing."""
        hook = self.run_it('hook', 'prompt')
        self.assertEqual((hook.returncode, hook.stdout, hook.stderr), (0, '', ''))
        done = self.run_it('where')
        self.assertEqual(done.returncode, 2)
        self.assertIn('AIWP_COMPONENTS', done.stderr)

    def test_the_commands_of_the_program_itself(self):
        """They ask for no token, so nobody calls them from here."""
        self.component(self.root / 'scripts' / 'components')
        for name in ('_actions', '_test', '_prove', '_copy'):
            done = self.run_it(name, 'merge')
            self.assertEqual((done.returncode, done.stdout, 'refused' in done.stderr), (3, '', True), name)

    def test_the_settings(self):
        """Every hook of the flows is there, and what only the program or the person does is denied."""
        settings = json.loads((PRODUCT / 'rules' / 'agents' / 'settings.json').read_text(encoding='utf-8'))
        found = {
            (event, group.get('matcher', ''), hook['command'].rpartition(' ')[2])
            for event, groups in settings['hooks'].items()
            for group in groups
            for hook in group['hooks']
            if '/scripts/flow.sh" hook ' in hook['command']
        }
        want = {
            ('PreToolUse', 'Bash', 'bash'),
            ('PreToolUse', 'Write|Edit|NotebookEdit', 'write'),
            ('SessionStart', 'resume|compact', 'session'),
            ('Stop', '', 'stop'),
            ('UserPromptSubmit', '', 'prompt'),
        }
        self.assertEqual(found, want)
        denied = {'Edit(/.work/flow/**)', 'Bash(bash scripts/flow.sh free)', 'Bash(bash scripts/flow.sh free *)'}
        self.assertLessEqual(denied, set(settings['permissions']['deny']))

    def test_the_help(self):
        """--help prints the usage and ends well; with no command it is a usage error."""
        self.assertIn('Usage: scripts/flow.sh', self.run_it('--help').stdout)
        self.assertEqual((self.run_it('--help').returncode, self.run_it().returncode), (0, 2))


if __name__ == '__main__':
    unittest.main()
