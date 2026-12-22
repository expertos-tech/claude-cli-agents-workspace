"""Unit tests of scripts/workspace-tag.py (the tag of an installed workspace, the first part of the names of its
sessions: request session-name-summary-and-tag, BR-7 to BR-9)."""

import contextlib
import importlib.util
import io
import json
import os
import tempfile
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parent.parent / 'workspace-tag.py'
SPEC = importlib.util.spec_from_file_location('workspace_tag', MODULE_PATH)
tag = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(tag)


class WorkspaceTagTests(unittest.TestCase):
    """What a tag is, the suggestion of a folder, the tags of the other workspaces, and the file."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = os.path.realpath(self.tmp.name)
        self.registry = os.path.join(self.base, 'workspaces.json')

    def workspace(self, name, text=None):
        """Makes the folder of a workspace, its tag file holding text when given; returns its path."""
        root = os.path.join(self.base, name)
        os.makedirs(os.path.join(root, '.claude'), exist_ok=True)
        if text is not None:
            with open(os.path.join(root, '.claude', 'workspace-tag'), 'w', encoding='utf-8') as handle:
                handle.write(text)
        return root

    def register(self, *folders):
        """Writes the registry of the machine's workspaces."""
        with open(self.registry, 'w', encoding='utf-8') as handle:
            json.dump({'workspaces': [{'path': folder} for folder in folders]}, handle)

    def run_main(self, *argv):
        """Runs main; returns (exit code, stdout, stderr)."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = tag.main(list(argv))
            except SystemExit as stop:
                code = stop.code
        return code, out.getvalue(), err.getvalue()

    def test_what_a_tag_is(self):
        """BR-7: 3 to 5 characters, a lowercase letter first, then lowercase letters or digits, none reserved."""
        for text in ('acmep', 'games', 'aiw2', 'abc'):
            self.assertEqual(tag.shape_problem(text), '', text)
        for text in ('', 'ab', 'abcdef', '1abc', 'Acme', 'ac-me', 'a_bc', 'ação', 'abc\n', ' abc'):
            self.assertIn('3 to 5 characters', tag.shape_problem(text), repr(text))
        for text in ('fix', 'plan', 'new', 'caw', 'done'):
            self.assertIn('reserved', tag.shape_problem(text), text)
        for text in ('ai', 'rq', 'release', 'closed'):
            self.assertNotEqual(tag.shape_problem(text), '', text)

    def test_the_suggestion_of_a_folder(self):
        """BR-9: the folder's name with its ai-workspace or aiwp- prefix left out, normalized and cut to 5; none when
        nothing valid is left."""
        cases = {
            'ai-workspace-acmeplatform': 'acmep',
            'ai-workspace-games': 'games',
            'aiwp-billing': 'billi',
            'AI-Workspace-Ação_2': 'acao2',
            'my-shop': 'mysho',
            'ai-workspace': '',
            'ai-workspace-ab': '',
            'ai-workspace-1shop': '',
            'ai-workspace-plan': '',
        }
        for name, wanted in cases.items():
            self.assertEqual(tag.suggestion(self.workspace(name)), wanted, name)

    def test_the_tag_of_another_workspace_is_refused(self):
        """BR-7, BR-9: the tags of the registered folders are read; the workspace's own entry, a folder that is gone and
        an invalid tag hold nothing; a registry that cannot be read holds nothing."""
        root = self.workspace('ai-workspace-games')
        other = self.workspace('other', 'games\n')
        self.register(root, other, os.path.join(self.base, 'gone'), self.workspace('bad', 'NOT A TAG\n'))
        self.assertEqual(self.run_main('suggest', '--root', root, '--registry', self.registry)[:2], (1, ''))
        code, _, err = self.run_main('set', '--root', root, '--registry', self.registry, 'games')
        self.assertEqual((code, err.strip()), (1, f'games is the tag of another workspace: {other}'))
        self.assertEqual(self.run_main('set', '--root', other, '--registry', self.registry, 'games')[0], 0, 'its own')
        self.assertEqual(self.run_main('set', '--root', root, '--registry', self.registry, 'game2')[0], 0)
        os.remove(os.path.join(root, '.claude', 'workspace-tag'))
        for text in ('', '[]', '{"workspaces": [1]}'):
            with open(self.registry, 'w', encoding='utf-8') as handle:
                handle.write(text)
            self.assertEqual(self.run_main('suggest', '--root', root, '--registry', self.registry)[1], 'games\n', text)

    def test_the_file(self):
        """BR-8: one line, written whole; a link is replaced, never followed; show prints a valid tag only."""
        root = self.workspace('ws')
        path = os.path.join(root, '.claude', 'workspace-tag')
        self.assertEqual(self.run_main('show', '--root', root), (1, '', ''))
        self.assertEqual(self.run_main('set', '--root', root, 'acmep'), (0, '', ''))
        self.assertEqual(Path(path).read_text(encoding='utf-8'), 'acmep\n')
        self.assertEqual(self.run_main('show', '--root', root), (0, 'acmep\n', ''))
        self.assertEqual(os.listdir(os.path.dirname(path)), ['workspace-tag'], 'no temporary file left')
        self.assertEqual(self.run_main('set', '--root', root, 'ai')[0], 1)
        self.assertEqual(Path(path).read_text(encoding='utf-8'), 'acmep\n', 'a refused tag writes nothing')
        elsewhere = os.path.join(self.base, 'elsewhere')
        Path(elsewhere).write_text('NOT A TAG\n', encoding='utf-8')
        os.remove(path)
        os.symlink(elsewhere, path)
        self.assertEqual(self.run_main('show', '--root', root)[0], 1)
        self.assertEqual(self.run_main('set', '--root', root, 'games')[0], 0)
        self.assertFalse(os.path.islink(path))
        self.assertEqual(Path(elsewhere).read_text(encoding='utf-8'), 'NOT A TAG\n')

    def test_a_file_that_cannot_be_written(self):
        """BR-9: exit 3, so the installer warns and goes on; no temporary file is left."""
        root = self.workspace('ws')
        os.makedirs(os.path.join(root, '.claude', 'workspace-tag', 'x'))
        code, _, err = self.run_main('set', '--root', root, 'acmep')
        self.assertEqual(code, 3)
        self.assertIn('could not be written', err)
        self.assertEqual(os.listdir(os.path.join(root, '.claude')), ['workspace-tag'])


if __name__ == '__main__':
    unittest.main()
