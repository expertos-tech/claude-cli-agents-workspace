"""Unit tests of scripts/flow-refs.py, in-process so the coverage gate measures them.

The finders and the rewrite run on texts; the reads of a repository on a throwaway repository when git is on the
machine. Names are invented (acme, billing-api, billing-sdk, example.com).
"""

import contextlib
import importlib.util
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location('flow_refs', SCRIPTS / 'flow-refs.py')
frf = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(frf)
fd = frf.fd

SDK = frf.Dep('projects/billing-sdk', {'npm:@acme/billing-sdk'}, {'1.1.0-rc.2': '1.1.0'})


def dep(keys, mapping=None):
    """A Dep of billing-sdk with keys and a map (1.1.0-rc.2 -> 1.1.0 by default)."""
    return frf.Dep('projects/billing-sdk', keys, {'1.1.0-rc.2': '1.1.0'} if mapping is None else mapping)


def run(*argv):
    """Runs main in-process; returns (exit code, stdout, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = frf.main(list(argv))
    return code, out.getvalue(), err.getvalue()


class TestVersions(unittest.TestCase):
    """Candidates in any spelling, and the final written as the candidate was."""

    def test_candidates_in_any_marker(self):
        """1.1.0-rc.1, v1.1.0-rc.1 and 1.1.0rc1 are the same candidate; a final or a prefix is not one."""
        self.assertEqual(frf.candidate_of('1.1.0-rc.1'), ((1, 1, 0), 1))
        self.assertEqual(frf.candidate_of('v1.1.0-rc.1'), ((1, 1, 0), 1))
        self.assertEqual(frf.candidate_of('1.1.0rc1'), ((1, 1, 0), 1))
        for version in ('1.1.0', 'billing-1.1.0-rc.1', 'latest'):
            self.assertIsNone(frf.candidate_of(version), version)

    def test_the_final_keeps_a_leading_v(self):
        """v1.1.0-rc.1 -> v1.1.0, 1.1.0-rc.1 -> 1.1.0."""
        self.assertEqual(frf.final_text('v1.1.0-rc.1', '1.1.0'), 'v1.1.0')
        self.assertEqual(frf.final_text('1.1.0-rc.1', '1.1.0'), '1.1.0')

    def test_the_pattern_of_a_label(self):
        """Every spelling of the label, never a longer number."""
        pattern = frf.candidate_pattern('v1.1.0-rc.1')
        for text in ('1.1.0-rc.1', 'v1.1.0-rc.1', '1.1.0rc1', 'x 1.1.0-rc-1 y'):
            self.assertTrue(pattern.search(text), text)
        for text in ('1.1.0-rc.10', '11.1.0-rc.1', '1.1.0'):
            self.assertFalse(pattern.search(text), text)

    def test_short_names_and_the_dep(self):
        """The last word of a key, lower case and plain; a map of labels that are not candidates is dropped."""
        self.assertEqual(frf.short_name('npm:@acme/Billing-SDK'), 'billingsdk')
        self.assertEqual(frf.short_name('maven:com.acme:billing_sdk'), 'billingsdk')
        found = frf.Dep('p', {'npm:a'}, {'1.0.0-rc.1': '1.0.0', '1.0.0': '1.0.0'})
        self.assertEqual(found.map, {((1, 0, 0), 1): '1.0.0'})
        self.assertEqual(found.shorts, {'a'})


class TestFormats(unittest.TestCase):
    """Each manifest format: its references to the dependency, never to another package."""

    def versions(self, path, text, keys):
        """The versions found in a text, by the finder of its file name."""
        return [r.version for r in frf.finder(os.path.basename(path))(path, text, keys)]

    def test_npm(self):
        """A map entry and an alias."""
        text = (
            '{"dependencies": {"@acme/billing-sdk": "^1.1.0-rc.2", "left-pad": "1.0.0", '
            '"sdk": "npm:@acme/billing-sdk@1.1.0-rc.2"}}'
        )
        self.assertEqual(self.versions('package.json', text, {'npm:@acme/billing-sdk'}), ['1.1.0-rc.2', '1.1.0-rc.2'])

    def test_dotnet(self):
        """An attribute, a child element, a props file; another package and a self-closed element with no version."""
        text = (
            '<PackageReference Include="Acme.Billing" Version="1.1.0-rc.2" />\n'
            '<PackageReference Include="Acme.Billing">\n  <Version>1.1.0-rc.2</Version>\n</PackageReference>\n'
            '<PackageReference Include="Acme.Billing"></PackageReference>\n'
            '<PackageReference Include="Acme.Billing" />\n<PackageReference Include="Other" Version="1.0.0" />\n'
            '<PackageReference Version="1.0.0" />'
        )
        keys = {fd.key('nuget', 'Acme.Billing')}
        self.assertEqual(self.versions('api.csproj', text, keys), ['1.1.0-rc.2', '1.1.0-rc.2'])
        self.assertEqual(
            self.versions(
                'Directory.Packages.props', '<PackageVersion Include="acme.billing" Version="1.0.0" />', keys
            ),
            ['1.0.0'],
        )

    def test_python(self):
        """A pin in pyproject and requirements, a Poetry table entry."""
        keys = {fd.key('pypi', 'acme_billing')}
        text = (
            'dependencies = ["acme-billing==1.1.0rc2"]\n[tool.poetry.dependencies]\n'
            'acme-billing = { version = "^1.1.0rc2" }\n'
        )
        self.assertEqual(self.versions('pyproject.toml', text, keys), ['1.1.0rc2', '1.1.0rc2'])
        self.assertEqual(
            self.versions('requirements-dev.txt', 'acme.billing[extra] >= 1.1.0rc2\nother==1.0\n', keys), ['1.1.0rc2']
        )

    def test_go_cargo_maven_gradle(self):
        """go.mod, Cargo.toml, pom.xml (a dependency and a parent; a block with no version), build.gradle."""
        go = 'require (\n\texample.com/acme/billing v1.1.0-rc.2\n\texample.com/other v1.0.0\n)\n'
        self.assertEqual(self.versions('go.mod', go, {fd.key('go', 'example.com/acme/billing')}), ['v1.1.0-rc.2'])
        cargo = 'billing = "1.1.0-rc.2"\nother = { version = "1.0.0" }\n'
        self.assertEqual(self.versions('Cargo.toml', cargo, {fd.key('cargo', 'billing')}), ['1.1.0-rc.2'])
        pom = (
            '<parent><groupId>com.acme</groupId><artifactId>billing</artifactId><version>1.1.0-rc.2</version></parent>'
            '<dependency><groupId>com.acme</groupId><artifactId>billing</artifactId></dependency>'
            '<dependency><groupId>com.acme</groupId><artifactId>other</artifactId><version>1</version></dependency>'
        )
        maven = {fd.key('maven', 'com.acme:billing')}
        self.assertEqual(self.versions('pom.xml', pom, maven), ['1.1.0-rc.2'])
        gradle = 'implementation "com.acme:billing:1.1.0-rc.2"\nimplementation "com.acme:other:1"\n'
        self.assertEqual(self.versions('build.gradle.kts', gradle, maven), ['1.1.0-rc.2'])

    def test_images(self):
        """FROM, --from= and image:; an image with no tag, a digest only or a port is no reference."""
        keys = {'image:registry.example.com/acme/billing'}
        dockerfile = (
            'FROM --platform=linux/amd64 registry.example.com/acme/billing:1.1.0-rc.2 AS base\n'
            'COPY --from=registry.example.com/acme/billing:1.1.0-rc.2 /a /a\nFROM registry.example.com/acme/billing\n'
            'FROM nginx:1.27\n'
        )
        self.assertEqual(self.versions('Dockerfile', dockerfile, keys), ['1.1.0-rc.2', '1.1.0-rc.2'])
        compose = 'services:\n  api:\n    image: "registry.example.com/acme/billing:1.1.0-rc.2"\n'
        self.assertEqual(self.versions('compose.yaml', compose, keys), ['1.1.0-rc.2'])

    def test_no_finder(self):
        """A file that is no manifest."""
        self.assertIsNone(frf.finder('README.md'))


class TestRewrite(unittest.TestCase):
    """The rewrite: exactly the homologated candidates, strictly the rest is a problem."""

    def test_a_mapped_candidate_becomes_final(self):
        """Both references of a file, the other package untouched, nothing to say."""
        files = {
            'package.json': (
                '{"a": "1.0.0", "@acme/billing-sdk": "1.1.0-rc.2", "x": "npm:@acme/billing-sdk@v1.1.0-rc.2"}'
            ),
            'README.md': 'billing-sdk 1.1.0-rc.2',
        }
        changed, problems = frf.rewrite(files, [SDK], strict=True)
        self.assertEqual(
            changed,
            {'package.json': '{"a": "1.0.0", "@acme/billing-sdk": "1.1.0", "x": "npm:@acme/billing-sdk@v1.1.0"}'},
        )
        self.assertEqual(problems, [])

    def test_another_candidate_stops_only_strictly(self):
        """1.1.0-rc.1 is not what production gets: a problem in the version commit, left alone in the close."""
        files = {'package.json': '{\n"@acme/billing-sdk": "1.1.0-rc.1"\n}'}
        changed, problems = frf.rewrite(files, [SDK], strict=True)
        self.assertEqual(changed, {})
        self.assertIn('package.json:2 uses projects/billing-sdk 1.1.0-rc.1', problems[0])
        self.assertIn('the finals come from 1.1.0-rc.2', problems[0])
        self.assertEqual(frf.rewrite(files, [SDK], strict=False), ({}, []))
        none = frf.Dep('projects/billing-sdk', {'npm:@acme/billing-sdk'}, {})
        self.assertIn('come from none', frf.rewrite(files, [none], strict=True)[1][0])

    def test_a_line_the_flow_cannot_update(self):
        """A version in a property next to the name: named with its line."""
        files = {'pom.xml': '<properties>\n  <billing-sdk.version>1.1.0-rc.2</billing-sdk.version>\n</properties>'}
        changed, problems = frf.rewrite(files, [SDK], strict=True)
        self.assertEqual(changed, {})
        self.assertEqual(
            problems, ['pom.xml: line 2 holds projects/billing-sdk 1.1.0-rc.2, which the flow cannot update there']
        )

    def test_lockfiles(self):
        """A lockfile with the candidate and the name is stale; one without the name, or another file, is not."""
        files = {
            'package-lock.json': '"node_modules/@acme/billing-sdk": {"version": "1.1.0-rc.2"}',
            'web/yarn.lock': 'left-pad@1.1.0-rc.2',
            'package.json': '"@acme/billing-sdk": "1.1.0-rc.2"',
        }
        self.assertEqual(frf.stale_lockfiles(files, [SDK]), ['package-lock.json'])
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, 'package-lock.json').write_text(files['package-lock.json'], encoding='utf-8')
            Path(folder, 'bad.lock').write_bytes(b'\xff')
            self.assertEqual(
                frf.lockfile_problems(folder, ['package-lock.json', 'bad.lock', 'gone.lock'], [SDK]),
                ['package-lock.json: still holds a candidate its command did not update'],
            )


class FakeGit:
    """gf.Git on files in memory: {repo: {rev: {path: text}}}; a rev it does not know fails like git."""

    REPOS = {}

    def __init__(self, repo):
        """Keeps the repo; a folder it does not know is no repository."""
        if repo not in self.REPOS:
            raise frf.Usage(f'--repo is not a git repository: {repo}')
        self.revs = self.REPOS[repo]

    def read(self, *args):
        """ls-tree -r -z --name-only <rev>."""
        if args[-1] not in self.revs:
            raise frf.Refused(f'git {args[0]} failed')
        return '\0'.join(self.revs[args[-1]]) + '\0'

    def run(self, *args):
        """cat-file blob <rev>:<path>."""
        rev, _, path = args[-1].partition(':')
        text = self.revs.get(rev, {}).get(path)
        return (128, '') if text is None else (0, text)


API = {
    'package.json': '{"dependencies": {"@acme/billing-sdk": "1.1.0-rc.2"}}\n',
    'package-lock.json': '{"node_modules/@acme/billing-sdk": "1.1.0-rc.2"}\n',
    'node_modules/x/package.json': '{"@acme/billing-sdk": "1.1.0-rc.2"}\n',
    '.hidden/package.json': '{}\n',
    'web/package.json': 'a\ufffdb',
    'README.md': 'hi\n',
}


class TestRepo(unittest.TestCase):
    """The files of a repo as committed, and the command line, on repos in memory."""

    def setUp(self):
        """billing-api using billing-sdk (an npm package), and billing-sdk."""
        self.root = '/w'
        FakeGit.REPOS = {'/w/projects/billing-api': {'HEAD': API}, '/w/projects/billing-sdk': {'HEAD': {}}}
        scan = mock.Mock(provides={'npm:@acme/billing-sdk', 'url:https://example.com/acme/billing-sdk'})
        for patch in (
            mock.patch.object(frf.gf, 'Git', FakeGit),
            mock.patch.object(frf.fd, 'scan_repo', return_value=scan),
        ):
            patch.start()
            self.addCleanup(patch.stop)

    def test_repo_files_and_what_is_left_out(self):
        """The manifests and lockfiles, never node_modules, a hidden folder, a README or a blob that is not UTF-8."""
        self.assertEqual(
            sorted(frf.repo_files('/w/projects/billing-api', 'HEAD')), ['package-lock.json', 'package.json']
        )
        self.assertEqual(frf.provided('/w', 'projects/billing-sdk'), {'npm:@acme/billing-sdk'})

    def test_find(self):
        """The references of billing-api to billing-sdk and its lockfile; none from billing-sdk."""
        api = ('find', '--root', '/w', '--repo', '/w/projects/billing-api', '--rev', 'HEAD')
        code, out, _ = run(*api, '--dep', 'projects/billing-sdk')
        self.assertEqual(code, 0)
        self.assertEqual(
            out.splitlines(), ['package.json:1: projects/billing-sdk 1.1.0-rc.2', 'lockfile: package-lock.json']
        )
        sdk = ('find', '--root', '/w', '--repo', '/w/projects/billing-sdk', '--rev', 'HEAD')
        self.assertEqual(run(*sdk)[1], 'no reference\n')

    def test_command_line(self):
        """--help, no argument, a usage error, no repository, a git that fails."""
        self.assertEqual(run('--help')[0], 0)
        code, _, err = run()
        self.assertEqual(code, 2)
        self.assertIn('Usage:', err)
        self.assertEqual(run('find', '--rev', 'HEAD')[0], 2)
        self.assertEqual(run('find', '--repo', '/w/none', '--rev', 'HEAD')[0], 2)
        self.assertEqual(run('find', '--repo', '/w/projects/billing-api', '--rev', 'no-such-rev')[0], 1)


if __name__ == '__main__':
    unittest.main()
