"""Tests of workbranch.settings: the language of a settings file carried into a path, judged by real git (the file
git-ignored there or not). Invented data only (billing-api)."""

import json
import os

import helpers
from helpers import git
from workbranch import settings

RELATIVE = '.claude/settings.local.json'


class CopyLanguageTest(helpers.RepoCase):
    """copy_language into a repository that ignores the file, and into one that does not."""

    def setUp(self):
        """A source settings file with a language and a repository."""
        super().setUp()
        self.source = os.path.join(self.base, 'root-settings.json')
        with open(self.source, 'w', encoding='utf-8') as handle:
            json.dump({'language': 'pt-BR', 'model': 'x'}, handle)
        self.path, _ = self.repo()
        # Only the repository's own rules judge the file: no excludes file of the machine's git.
        git(self.path, 'config', 'core.excludesFile', os.devnull)

    def test_into_a_path_that_ignores_the_file(self):
        """Written alone (the source's other keys stay there), kept with the path's own keys, never replaced."""
        with open(os.path.join(self.path, '.gitignore'), 'w', encoding='utf-8') as handle:
            handle.write(f'{RELATIVE}\n')
        line = settings.copy_language(self.source, self.path, RELATIVE, label='.claude/settings.local.json')
        self.assertEqual(line, 'language: pt-BR (from the root .claude/settings.local.json)')
        target = os.path.join(self.path, RELATIVE)
        self.assertEqual(settings.read_object(target), {'language': 'pt-BR'})
        self.assertEqual(git(self.path, 'status', '--porcelain'), '?? .gitignore')
        with open(target, 'w', encoding='utf-8') as handle:
            json.dump({'language': 'es', 'other': 1}, handle)
        self.assertIsNone(settings.copy_language(self.source, self.path, RELATIVE))
        self.assertEqual(settings.read_object(target), {'language': 'es', 'other': 1})

    def test_into_a_path_that_would_commit_it(self):
        """Not ignored there: nothing written, an attention line."""
        line = settings.copy_language(self.source, self.path, RELATIVE)
        self.assertIn('git does not ignore', line)
        self.assertFalse(os.path.exists(os.path.join(self.path, RELATIVE)))
