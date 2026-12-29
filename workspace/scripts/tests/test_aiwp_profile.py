"""Tests of scripts/aiwp-profile.py, in-process, on throwaway folders: a components folder holding a small product
profile written as the components write theirs (the paths into ../components/scripts, with and without {root}/), and a
workspace root. The names are invented (billing-api).
"""

import contextlib
import importlib.util
import io
import json
import os
import stat
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location('aiwp_profile', SCRIPTS / 'aiwp-profile.py')
ap = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ap)

FLOW = '{root}/../components/scripts/aiwp-cmds/lib/flow_bridge.py'
PROFILE = {
    'root': '../../../../workspace',
    'works': '.work/clones',
    'repository': 'given',
    'remote': 'origin',
    'programs': {
        'git_flow': ['python3', '-I', '-B', FLOW, '--profile', '{profile}'],
        'guard_bash': '../components/scripts/shell-line/shell-line.py',
        'run_record': 'scripts/run-record.py',
    },
    'archive_readme': '../components/scripts/aiwp-cmds/archive-readme.md',
    'caller': {
        'scripts': '../components/scripts',
        'secret_scan': {'compose': 'docker/compose.yaml', 'config': 'docker/config/gitleaks-history.toml'},
        'words': {'stack': ['bash', '{command}/aiwp-stack.sh', '--custom', '{root}/custom']},
        'look_alike': '../components/scripts-old/x.py',
    },
}


class Base(unittest.TestCase):
    """A workspace root and a components folder with the profile, both throwaway."""

    def setUp(self):
        """Makes the folders and writes the profile."""
        self.tmp = tempfile.TemporaryDirectory()
        top = os.path.realpath(self.tmp.name)
        self.ws = os.path.join(top, 'ws')
        self.components = os.path.join(top, 'ws', 'scripts', 'components')
        os.makedirs(os.path.join(self.components, 'aiwp-cmds', 'profiles'))
        with open(os.path.join(self.components, ap.SOURCE), 'w', encoding='utf-8') as handle:
            json.dump(PROFILE, handle)

    def tearDown(self):
        """Removes the folders (the cache is read-only, so its modes go first)."""
        for folder, _dirs, files in os.walk(self.tmp.name):
            os.chmod(folder, 0o700)
            for name in files:
                os.chmod(os.path.join(folder, name), 0o600)
        self.tmp.cleanup()

    def render(self, *extra):
        """Runs render on the root and the components; returns (code, stdout, stderr)."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = ap.main(['render', '--root', self.ws, '--components', self.components, *extra])
        return code, out.getvalue().strip(), err.getvalue()

    def rendered(self, *extra):
        """The profile render stored, read back."""
        code, path, err = self.render(*extra)
        self.assertEqual((code, err), (0, ''))
        with open(path, encoding='utf-8') as handle:
            return json.load(handle)


class Render(Base):
    """What render maps, and what it leaves."""

    def test_render_maps_component_paths(self):
        """The paths into the components, with {root}/ before them or not, become paths into the folder given."""
        made = self.rendered()
        self.assertEqual(made['programs']['git_flow'][3], f'{self.components}/aiwp-cmds/lib/flow_bridge.py')
        self.assertEqual(made['programs']['guard_bash'], f'{self.components}/shell-line/shell-line.py')
        self.assertEqual(made['archive_readme'], f'{self.components}/aiwp-cmds/archive-readme.md')
        self.assertEqual(made['caller']['scripts'], self.components)

    def test_render_keeps_root_relative_paths(self):
        """A path relative to the root, a placeholder and a look-alike prefix stay as they are."""
        made = self.rendered()
        self.assertEqual(made['programs']['run_record'], 'scripts/run-record.py')
        self.assertEqual(made['caller']['words']['stack'], ['bash', '{command}/aiwp-stack.sh', '--custom',
                                                            '{root}/custom'])  # fmt: skip
        self.assertEqual(made['caller']['look_alike'], '../components/scripts-old/x.py')
        self.assertEqual(made['caller']['secret_scan'], PROFILE['caller']['secret_scan'])

    def test_render_sets_absolute_root(self):
        """The root is the absolute workspace, whatever form it was given in."""
        made = self.rendered()
        self.assertEqual(made['root'], self.ws)
        relative = os.path.relpath(self.ws)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(ap.main(['render', '--root', relative, '--components', self.components]), 0)
        with open(out.getvalue().strip(), encoding='utf-8') as handle:
            self.assertEqual(json.load(handle)['root'], self.ws)

    def test_render_secrets_cmd(self):
        """--secrets-cmd makes the secret scan that program; with none, the profile's scan stays."""
        made = self.rendered('--secrets-cmd', '/opt/acme/no-secrets.sh')
        self.assertEqual(made['caller']['secret_scan'], {'command': ['/opt/acme/no-secrets.sh']})
        self.assertNotIn('command', self.rendered()['caller']['secret_scan'])

    def test_store_is_content_addressed_and_read_only(self):
        """The file is named by its content, mode 444, in a folder 700; the same content again is the same file; a
        new content gets a new file and the old one stays."""
        code, first, _ = self.render()
        self.assertEqual(code, 0)
        folder = os.path.join(self.ws, '.work', 'cache', 'aiwp-cmds')
        self.assertEqual(os.path.dirname(first), folder)
        self.assertRegex(os.path.basename(first), r'^profile-[0-9a-f]{12}\.json$')
        self.assertEqual(stat.S_IMODE(os.stat(first).st_mode), 0o444)
        self.assertEqual(stat.S_IMODE(os.stat(folder).st_mode), 0o700)
        with open(first, 'rb') as handle:
            text = handle.read()
        self.assertTrue(os.path.basename(first).startswith('profile-' + ap.hashlib.sha256(text).hexdigest()[:12]))
        self.assertEqual(self.render()[1], first)
        second = self.render('--secrets-cmd', '/opt/acme/no-secrets.sh')[1]
        self.assertNotEqual(second, first)
        self.assertTrue(os.path.isfile(first))
        self.assertEqual(sorted(os.listdir(folder)), sorted([os.path.basename(first), os.path.basename(second)]))

    def test_render_refuses_missing_components(self):
        """Components with no product profile, a root that is not a folder, a missing argument: exit 2, named."""
        empty = os.path.join(self.tmp.name, 'empty')
        os.makedirs(empty)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(ap.main(['render', '--root', self.ws, '--components', empty]), 2)
            self.assertEqual(ap.main(['render', '--root', os.path.join(self.ws, 'none'), '--components',
                                      self.components]), 2)  # fmt: skip
            self.assertEqual(ap.main(['render', '--root', self.ws]), 2)
        said = err.getvalue()
        self.assertIn('--components holds no aiwp-cmds/profiles/product.json', said)
        self.assertIn('--root is not a folder', said)
        self.assertIn('render needs --components', said)
        self.assertFalse(os.path.exists(os.path.join(self.ws, '.work')))


class Refusals(Base):
    """The command line and the profiles render refuses."""

    def write_profile(self, text):
        """Writes text as the product profile of the components."""
        with open(os.path.join(self.components, ap.SOURCE), 'w', encoding='utf-8') as handle:
            handle.write(text)

    def test_help(self):
        """--help and -h print the module's docstring, exit 0."""
        for word in ('--help', '-h'):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(ap.main([word]), 0)
            self.assertEqual(out.getvalue(), ap.__doc__)

    def test_usage_errors(self):
        """No command or another, an unknown argument, a value missing or empty: exit 2, named, nothing stored."""
        cases = [
            ([], 'the command is render (--help)'),
            (['show'], 'the command is render (--help)'),
            (['render', '--root', self.ws, '--profile', 'x'], 'unknown argument: --profile (--help)'),
            (['render', '--root'], '--root needs a value'),
            (['render', '--root', '', '--components', self.components], '--root needs a value'),
            (['render', '--components', self.components], 'render needs --root (--help)'),
        ]
        for argv, said in cases:
            with self.subTest(argv=argv):
                err = io.StringIO()
                with contextlib.redirect_stderr(err):
                    self.assertEqual(ap.main(argv), 2)
                self.assertIn(f'error: {said}', err.getvalue())
        self.assertFalse(os.path.exists(os.path.join(self.ws, '.work')))

    def test_render_refuses_unreadable_profiles(self):
        """A profile that is not JSON, not an object, with no caller.scripts or a caller that is not an object: exit
        1, named, nothing stored."""
        cases = [
            ('{"root": ', 'is not JSON: '),
            ('["root"]', 'is not a JSON object'),
            ('{"caller": {"scripts": ""}}', 'the profile has no caller.scripts'),
            ('{"caller": ["../components/scripts"]}', 'the profile has no caller.scripts'),
            ('{"root": "."}', 'the profile has no caller.scripts'),
        ]
        for text, said in cases:
            with self.subTest(text=text):
                self.write_profile(text)
                code, out, err = self.render()
                self.assertEqual((code, out), (1, ''))
                self.assertIn(said, err)
        self.assertFalse(os.path.exists(os.path.join(self.ws, '.work')))

    def test_load_refuses_missing_file(self):
        """A profile that cannot be read: Failed, naming it."""
        missing = os.path.join(self.components, 'none.json')
        with self.assertRaisesRegex(ap.Failed, 'cannot be read'):
            ap.load(missing)

    def test_render_keeps_other_values(self):
        """Numbers, booleans and null stay as they are; a path into the components with a trailing / on
        caller.scripts still maps."""
        profile = dict(PROFILE, retries=3, strict=True, proxy=None)
        profile['caller'] = dict(PROFILE['caller'], scripts='{root}/../components/scripts/')
        self.write_profile(json.dumps(profile))
        made = self.rendered()
        self.assertEqual((made['retries'], made['strict'], made['proxy']), (3, True, None))
        self.assertEqual(made['programs']['guard_bash'], f'{self.components}/shell-line/shell-line.py')
        self.assertEqual(made['caller']['scripts'], f'{self.components}/')

    def test_render_refuses_a_cache_it_cannot_write(self):
        """A cache folder that cannot be made, or a rename that fails: exit 1, named, no temporary file left."""
        os.makedirs(os.path.join(self.ws, '.work', 'cache'))
        with open(os.path.join(self.ws, ap.CACHE), 'w', encoding='utf-8') as handle:
            handle.write('billing-api\n')
        code, out, err = self.render()
        self.assertEqual((code, out), (1, ''))
        self.assertIn('the profile cannot be stored in ', err)
        os.unlink(os.path.join(self.ws, ap.CACHE))
        with mock.patch.object(ap.os, 'replace', side_effect=OSError(28, 'No space left on device')):
            code, out, err = self.render()
        self.assertEqual((code, out), (1, ''))
        self.assertIn('No space left on device', err)
        self.assertEqual(os.listdir(os.path.join(self.ws, ap.CACHE)), [])


if __name__ == '__main__':
    unittest.main()
