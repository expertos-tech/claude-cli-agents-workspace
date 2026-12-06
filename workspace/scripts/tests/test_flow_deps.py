"""Unit tests of scripts/flow-deps.py, in-process so the coverage gate measures them.

Each test builds a throwaway workspace on disk: repos marked by a .git folder (with a config holding the origin URL
when a test needs one) and the manifests of each technology. Nothing calls git. Names are invented (acme, billing-api,
billing-sdk, globex, initech, example.com).
"""

import contextlib
import importlib.util
import io
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location('flow_deps', SCRIPTS / 'flow-deps.py')
fd = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(fd)


class Workspace(unittest.TestCase):
    """A throwaway workspace root with projects/."""

    def setUp(self):
        """An empty projects/."""
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        os.makedirs(os.path.join(self.root, 'projects'))

    def repo(self, path, origin=None):
        """Marks projects/<path> as a repo, with an origin URL in its git config when given."""
        git = os.path.join(self.root, 'projects', path, '.git')
        os.makedirs(git, exist_ok=True)
        if origin:
            Path(git, 'config').write_text(
                f'[core]\n\tbare = false\n[remote "origin"]\n\turl = {origin}\n', encoding='utf-8'
            )

    def write(self, path, text):
        """Writes projects/<path>, its folders made."""
        full = Path(self.root, 'projects', path)
        full.parent.mkdir(parents=True, exist_ok=True)
        full.write_text(text, encoding='utf-8')

    def deps(self):
        """{repo: {dependency: reasons}} of the workspace."""
        return fd.build_graph(self.root)[0]

    def run_main(self, *argv):
        """Runs main on the root; returns (exit code, stdout, stderr)."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = fd.main(['--root', self.root, *argv])
        return code, out.getvalue(), err.getvalue()


class TestManifests(Workspace):
    """Each technology's manifests, crossed with the repos of the workspace (BR-16)."""

    def setUp(self):
        """billing-api uses; billing-sdk, acme-core and globex provide."""
        super().setUp()
        for path in ('acme/billing-api', 'acme/billing-sdk', 'globex', 'initech'):
            self.repo(path)

    def test_npm(self):
        """A name another package.json declares, an alias, a file: path; a git URL to an origin; bad JSON noted."""
        self.repo('globex', origin='git@example.com:globex/globex.git')
        self.write('acme/billing-sdk/package.json', '{"name": "@acme/billing-sdk"}')
        self.write('initech/web/package.json', '{"name": "@initech/web", "version": "1"}')
        self.write(
            'acme/billing-api/package.json',
            json.dumps({
                'name': '@acme/billing-api',
                'dependencies': {'@acme/billing-sdk': '^1.0.0', 'left-pad': '1'},
                'devDependencies': {'web': 'npm:@initech/web@1'},
                'peerDependencies': {'g': 'git+https://example.com/globex/globex.git#v1'},
                'optionalDependencies': {'local': 'file:../../initech'},
            }),
        )  # fmt: skip
        self.write(
            'acme/billing-api/node_modules/@acme/x/package.json',
            '{"name": "@globex/never", "dependencies": {"@acme/billing-api": "1"}}',
        )
        self.write('globex/package.json', '[1, 2]')
        self.write('initech/package.json', '{not json')
        graph, notes, _ = fd.build_graph(self.root)
        self.assertEqual(
            graph['projects/acme/billing-api'],
            {
                'projects/acme/billing-sdk': ['package.json: @acme/billing-sdk'],
                'projects/globex': ['package.json: g'],
                'projects/initech': ['package.json: @initech/web', 'package.json: local'],
            },
        )
        self.assertEqual(graph['projects/acme/billing-sdk'], {})
        self.assertEqual(
            notes, ['projects/initech: not JSON: ' + os.path.join(self.root, 'projects/initech/package.json')]
        )

    def test_dotnet(self):
        """PackageReference of a PackageId, an AssemblyName or a file name; ProjectReference by path; a BOM and a
        namespace are fine; bad XML noted."""
        self.write(
            'acme/billing-sdk/src/Sdk.csproj',
            '﻿<Project xmlns="http://schemas.example.com/msbuild"><PropertyGroup><PackageId>Acme.Billing.Sdk</PackageId></PropertyGroup></Project>',
        )
        self.write(
            'globex/Globex.Core.fsproj',
            '<Project><PropertyGroup><AssemblyName>Globex.Core</AssemblyName></PropertyGroup></Project>',
        )
        self.write('initech/Initech.Tools.vbproj', '<Project/>')
        self.write(
            'acme/billing-api/Api.csproj',
            '<Project><ItemGroup><PackageReference Include="acme.billing.sdk" Version="1"/>'
            '<PackageReference Include="Globex.Core"/>'
            '<PackageReference/><ProjectReference Include="..\\..\\initech\\Initech.Tools.vbproj"/>'
            '</ItemGroup></Project>',
        )
        self.write('acme/billing-api/Broken.csproj', '<Project>')
        graph, notes, _ = fd.build_graph(self.root)
        self.assertEqual(
            sorted(graph['projects/acme/billing-api']),
            ['projects/acme/billing-sdk', 'projects/globex', 'projects/initech'],
        )
        self.assertEqual(
            graph['projects/acme/billing-api']['projects/initech'],
            ['Api.csproj: ..\\..\\initech\\Initech.Tools.vbproj'],
        )
        self.assertIn('not XML', notes[0])

    def test_python(self):
        """pyproject names, optional and group dependencies, poetry and uv sources; requirements in every form."""
        self.write('acme/billing-sdk/pyproject.toml', '[project]\nname = "Billing_SDK"  # the SDK\n')
        self.write('globex/pyproject.toml', "[tool.poetry]\nname = 'globex-core'\n")
        self.write(
            'acme/billing-api/pyproject.toml',
            '[project]\nname = "billing-api"\ndependencies = [\n  "billing.sdk>=1.0",  # pinned\n  "requests",\n]\n'
            '[project.optional-dependencies]\ncli = ["globex-core[extra] ; python_version>\'3\'"]\n'
            '[dependency-groups]\ntest = [{include-group = "lint"}, "pytest"]\n'
            '[tool.poetry.dependencies]\npython = "^3.9"\nglobex-core = "^1"\ntools = { path = "../../initech" }\n'
            '[tool.poetry.group.dev.dependencies]\nremote = { git = "https://example.com/acme/x.git" }\n'
            '[tool.uv.sources]\nbilling-sdk = { path = "../billing-sdk", editable = true }\n',
        )
        self.write(
            'initech/requirements-dev.txt',
            '# tools\n-r requirements.txt\n--index-url https://example.com/simple\n-e ../acme/billing-sdk\n./vendored\n'
            'globex_core==1.0 # pinned\nsdk @ file:../acme/billing-sdk\ngit+https://example.com/globex/globex.git@v1\n'
            'file:../globex\n\n',
        )
        self.repo('globex', origin='https://example.com/globex/globex')
        graph = self.deps()
        api = graph['projects/acme/billing-api']
        self.assertEqual(sorted(api), ['projects/acme/billing-sdk', 'projects/globex', 'projects/initech'])
        self.assertEqual(
            api['projects/acme/billing-sdk'], ['pyproject.toml: billing-sdk', 'pyproject.toml: billing.sdk']
        )
        self.assertEqual(api['projects/globex'], ['pyproject.toml: globex-core'])
        initech = graph['projects/initech']
        self.assertEqual(sorted(initech), ['projects/acme/billing-sdk', 'projects/globex'])
        self.assertEqual(len(initech['projects/globex']), 3)

    def test_go(self):
        """require of a module another go.mod declares, single and in a block; replace to a path or a module."""
        self.write('acme/billing-sdk/go.mod', 'module example.com/acme/billing-sdk\n\ngo 1.22\n')
        self.write('globex/go.mod', 'module "example.com/globex/core"\n')
        self.write('initech/tools/go.mod', 'module example.com/initech/tools\n')
        self.write(
            'acme/billing-api/go.mod',
            'module example.com/acme/billing-api // the API\n\nrequire example.com/acme/billing-sdk v1.2.0\n'
            'require (\n\texample.com/other v1.0.0 // indirect\n)\n'
            'replace example.com/old => example.com/globex/core v1.0.0\n'
            'replace (\n\texample.com/tools => ../../initech/tools\n)\n',
        )
        self.assertEqual(
            sorted(self.deps()['projects/acme/billing-api']),
            ['projects/acme/billing-sdk', 'projects/globex', 'projects/initech'],
        )

    def test_maven_and_gradle(self):
        """A pom's coordinates (groupId from its parent), its parent and dependencies; a Gradle group with its root
        project's name; coordinates and includeBuild."""
        self.write(
            'acme/billing-sdk/pom.xml',
            '<project xmlns="http://maven.example.com/POM/4.0.0"><parent><groupId>com.acme</groupId><artifactId>parent</artifactId></parent>'
            '<artifactId>billing-sdk</artifactId></project>',
        )
        self.write('globex/build.gradle.kts', 'group = "com.globex"\nversion = "1"\n')
        self.write('globex/settings.gradle.kts', 'rootProject.name = "globex-core"\n')
        self.write('initech/build.gradle', "group = 'com.initech'\n")
        self.write(
            'acme/billing-api/pom.xml',
            '<project><groupId>com.acme</groupId><artifactId>billing-api</artifactId><dependencies>'
            '<dependency><groupId>com.acme</groupId><artifactId>billing-sdk</artifactId></dependency>'
            '<dependency><artifactId>no-group</artifactId></dependency></dependencies></project>',
        )
        self.write(
            'acme/billing-api/web/build.gradle',
            'dependencies {\n  implementation "com.globex:globex-core:1.0"\n  testImplementation(":app")\n}\n',
        )
        self.write('acme/billing-api/web/settings.gradle', "includeBuild('../../../initech')\n")
        self.write('acme/billing-api/broken/pom.xml', '<project')
        api = self.deps()['projects/acme/billing-api']
        self.assertEqual(sorted(api), ['projects/acme/billing-sdk', 'projects/globex', 'projects/initech'])
        self.assertEqual(api['projects/initech'], ['settings.gradle: includeBuild ../../../initech'])

    def test_cargo(self):
        """A crate another Cargo.toml declares, renamed, by path or git URL, in any [*dependencies] table."""
        self.repo('globex', origin='ssh://git@example.com/globex/globex.git')
        self.write('acme/billing-sdk/Cargo.toml', '[package]\nname = "billing_sdk"\n')
        self.write(
            'acme/billing-api/Cargo.toml',
            '[package]\nname = "billing-api"\n[dependencies]\n'
            'sdk = { package = "billing-sdk", version = "1" }\nserde = "1"\n'
            '[target.\'cfg(unix)\'.dev-dependencies]\ntools = { path = "../../initech" }\n'
            '[build-dependencies]\ng = { git = "https://example.com/globex/globex" }\n[features]\ndefault = []\n',
        )
        api = self.deps()['projects/acme/billing-api']
        self.assertEqual(api, {
            'projects/acme/billing-sdk': ['Cargo.toml: billing-sdk'],
            'projects/globex': ['Cargo.toml: g'],
            'projects/initech': ['Cargo.toml: tools'],
        })  # fmt: skip

    def test_docker_images(self):
        """FROM and COPY --from of an image another repo builds, by its full name (compose build: with image:, or
        the path of its origin on a private registry); stages, scratch, ARG images and an image used without build:
        are not."""
        self.repo('acme/billing-sdk', origin='git@example.com:acme/billing-sdk.git')
        self.write(
            'globex/compose.yaml',
            '# stack\nservices:\n  core:\n    build: .\n    image: "registry.example.com/globex/core-image:1"\n'
            '  db:\n    image: initech-db\n  web:\n    build: .\n    image: ${REGISTRY}/web\nvolumes:\n  data:\n',
        )
        self.write(
            'acme/billing-api/Dockerfile',
            'ARG BASE=x\nFROM --platform=linux/amd64 registry.example.com/acme/billing-sdk:1.2 AS sdk\nFROM $BASE\n'
            'FROM scratch AS out\nCOPY --from=sdk /a /a\nCOPY --from=0 /b /b\n'
            'COPY --from=registry.example.com/globex/core-image:1 /c /c\nFROM initech-db\nFROM core-image\n',
        )
        self.write('initech/docker/api.Dockerfile', 'FROM sdk\n')
        graph = self.deps()
        self.assertEqual(graph['projects/acme/billing-api'], {
            'projects/acme/billing-sdk': ['Dockerfile: FROM registry.example.com/acme/billing-sdk:1.2'],
            'projects/globex': ['Dockerfile: COPY --from=registry.example.com/globex/core-image:1'],
        })  # fmt: skip
        self.assertEqual(graph['projects/initech'], {})

    def test_a_public_image_never_matches_a_repo_by_its_folder_name(self):
        """B-1: node:22 and nginx:alpine are public images, not the repos tools/node and infra/nginx: no edge, and no
        false cycle when each of those repos uses the other's public image."""
        for path in ('web/frontend', 'tools/node', 'infra/nginx'):
            self.repo(path)
        self.write(
            'web/frontend/Dockerfile',
            'FROM node:22 AS build\nRUN npm ci\nFROM nginx:alpine\nCOPY --from=build /app /usr/share/nginx/html\n',
        )
        self.write('infra/nginx/Dockerfile', 'FROM node:22 AS assets\nFROM docker.io/library/nginx:1.27\n')
        self.write('tools/node/Dockerfile', 'FROM nginx:1.27 AS docs\nFROM ghcr.io/acme/node:22\n')
        self.assertEqual({r: d for r, d in self.deps().items() if d}, {})
        code, out, err = self.run_main()
        self.assertEqual((code, err), (0, ''))
        self.assertIn('dependencies (the manifests of each repo, crossed with projects/):\n  none', out)

    def test_an_image_a_build_script_or_ci_file_tags(self):
        """A build script, a Makefile line continued, a docker tag and a GitHub workflow tag the images the repo
        builds; a public registry path matches only that full name, never a repo's origin."""
        self.repo('globex', origin='https://github.com/acme/billing-sdk.git')
        self.write('acme/billing-sdk/scripts/build.sh', 'docker build -t registry.example.com/acme/sdk:"$V" .\n')
        self.write('initech/Makefile', 'image:\n\tpodman build \\\n\t  --tag=initech/tools:1 .\n')
        self.write('globex/release.sh', 'docker tag x example.com:5000/globex/core:1\nls -t\n')
        self.write('globex/.github/workflows/ci.yml', 'run: docker buildx build --tag ghcr.io/globex/app:1 .\n')
        self.write(
            'acme/billing-api/Dockerfile',
            'FROM registry.example.com/acme/sdk:2\nFROM initech/tools\nFROM example.com:5000/globex/core\n'
            'FROM ghcr.io/globex/app:3\nFROM ghcr.io/acme/billing-sdk\nFROM docker.io/initech/tools:1\n',
        )
        self.assertEqual(self.deps()['projects/acme/billing-api'], {
            'projects/acme/billing-sdk': ['Dockerfile: FROM registry.example.com/acme/sdk:2'],
            'projects/globex': [
                'Dockerfile: FROM example.com:5000/globex/core', 'Dockerfile: FROM ghcr.io/globex/app:3'
            ],
            'projects/initech': ['Dockerfile: FROM docker.io/initech/tools:1', 'Dockerfile: FROM initech/tools'],
        })  # fmt: skip

    def test_a_stage_named_like_a_built_image_is_a_stage(self):
        """FROM ... AS billing-sdk then COPY --from=billing-sdk is the stage, never the image globex builds under
        that name; the image itself, before the stage is named, is globex's."""
        self.write('globex/compose.yaml', 'services:\n  sdk:\n    build: .\n    image: billing-sdk\n')
        self.write(
            'acme/billing-api/Dockerfile',
            'FROM node:22 AS billing-sdk\nCOPY --from=billing-sdk /a /a\nFROM billing-sdk AS out\n',
        )
        self.assertEqual(self.deps()['projects/acme/billing-api'], {})
        self.write('initech/Dockerfile', 'COPY --from=billing-sdk:1 /a /a\nFROM node:22 AS billing-sdk\n')
        self.assertEqual(
            self.deps()['projects/initech'], {'projects/globex': ['Dockerfile: COPY --from=billing-sdk:1']}
        )

    def test_registry_origins_take_the_longest_path(self):
        """An image path below two origins: the repo of the longer one; a one-part origin path never claims it."""
        self.repo('acme/billing-sdk', origin='git@example.com:acme/billing.git')
        self.repo('globex', origin='git@example.com:acme/billing/sdk.git')
        self.repo('initech', origin='git@example.com:acme.git')
        self.write('acme/billing-api/Dockerfile', 'FROM registry.example.com/acme/billing/sdk/worker:1\n')
        self.write('initech/Dockerfile', 'FROM registry.example.com/acme/other\nFROM localhost/acme/billing\n')
        graph = self.deps()
        self.assertEqual(list(graph['projects/acme/billing-api']), ['projects/globex'])
        self.assertEqual(list(graph['projects/initech']), ['projects/acme/billing-sdk'])
        self.assertIsNone(fd.image_name('${REGISTRY}/acme/x'))
        self.assertEqual(fd.image_name('library/nginx@sha256:00'), 'nginx')
        self.assertIsNone(fd.registry_path('ghcr.io/acme/x'))

    def test_submodules_and_origins(self):
        """A submodule: the nested repo at its path, else the repo whose origin is its url; a .git file is followed."""
        self.repo('acme/billing-api/vendor-sdk')
        os.makedirs(os.path.join(self.root, 'projects', 'globex', 'gitdir'))
        Path(self.root, 'projects', 'globex', 'gitdir', 'config').write_text(
            '[remote "origin"]\n\turl = https://example.com/globex/globex.git\n', encoding='utf-8'
        )
        shutil.rmtree(os.path.join(self.root, 'projects', 'globex', '.git'))
        Path(self.root, 'projects', 'globex', '.git').write_text('gitdir: gitdir\n', encoding='utf-8')
        self.write(
            'acme/billing-api/.gitmodules',
            '[submodule "sdk"]\n\tpath = vendor-sdk\n\turl = https://example.com/acme/billing-sdk.git\n'
            '[submodule "core"]\n\tpath = core\n\turl = git@example.com:globex/globex.git\n'
            '[submodule "none"]\n\turl = x\n',
        )
        self.assertEqual(
            self.deps()['projects/acme/billing-api'],
            {'projects/acme/billing-api/vendor-sdk': ['.gitmodules'], 'projects/globex': ['.gitmodules']},
        )
        self.assertIsNone(fd.origin_url(os.path.join(self.root, 'projects', 'initech')))

    def test_worktree_origin_and_url_forms(self):
        """A .git file with a commondir; the forms of one URL compare equal; what is not a URL is None."""
        common = os.path.join(self.root, 'common')
        os.makedirs(os.path.join(common, 'worktrees', 'w'))
        Path(common, 'config').write_text(
            '[remote "origin"]\n\turl = git@Example.com:acme/billing-sdk.git\n', encoding='utf-8'
        )
        Path(common, 'worktrees', 'w', 'commondir').write_text('../..\n', encoding='utf-8')
        folder = os.path.join(self.root, 'projects', 'wt')
        os.makedirs(folder)
        Path(folder, '.git').write_text(f'gitdir: {os.path.join(common, "worktrees", "w")}\n', encoding='utf-8')
        self.assertEqual(fd.origin_url(folder), 'example.com/acme/billing-sdk')
        self.assertEqual(fd.norm_url('github:acme/billing-sdk'), 'github.com/acme/billing-sdk')
        self.assertEqual(fd.norm_url('https://user@example.com/acme/billing-sdk/'), 'example.com/acme/billing-sdk')
        self.assertIsNone(fd.norm_url('plain'))
        self.assertEqual(fd.key('pypi', 'Billing.SDK'), 'pypi:billing-sdk')

    def test_unreadable_manifest_is_noted(self):
        """A manifest that is not UTF-8 is a note, never a failure."""
        Path(self.root, 'projects', 'globex', 'go.mod').write_bytes(b'\xff\xfe\x00')
        _, notes, _ = fd.build_graph(self.root)
        self.assertTrue(notes[0].startswith('projects/globex: unreadable: '))


class TestGraph(Workspace):
    """The order, the closure, cycles and the command line (BR-16, part of AC-5)."""

    def setUp(self):
        """acme (root repo with billing-api) uses billing-sdk of shared; shared's tools use initech; globex alone."""
        super().setUp()
        for path in ('acme', 'acme/billing-api', 'shared/billing-sdk', 'shared/tools', 'initech', 'globex'):
            self.repo(path)
        self.write('shared/billing-sdk/package.json', '{"name": "@acme/billing-sdk"}')
        self.write('acme/billing-api/package.json', '{"dependencies": {"@acme/billing-sdk": "1", "self": "file:."}}')
        self.write('acme/package.json', '{"dependencies": {"x": "file:./billing-api", "y": "file:../../outside"}}')
        self.write('shared/tools/package.json', '{"dependencies": {"i": "file:../../initech"}}')

    def test_order_and_the_closure_of_a_selection(self):
        """Dependencies first; acme takes shared and, through shared, initech; globex stays out."""
        result = fd.analyze(self.root, ['acme'])
        self.assertEqual(
            result['order'],
            [
                'projects/globex',
                'projects/initech',
                'projects/shared/billing-sdk',
                'projects/acme/billing-api',
                'projects/acme',
                'projects/shared/tools',
            ],
        )
        self.assertEqual(result['project_order'], ['globex', 'initech', 'shared', 'acme'])
        self.assertEqual(result['closure'], ['initech', 'shared', 'acme'])
        self.assertEqual(
            result['joined'],
            [
                {'project': 'initech', 'because': ['projects/shared/tools -> projects/initech (package.json: i)']},
                {
                    'project': 'shared',
                    'because': [
                        'projects/acme/billing-api -> projects/shared/billing-sdk (package.json: @acme/billing-sdk)'
                    ],
                },
            ],
        )
        self.assertEqual(result['repos'][0]['depends_on'], {'projects/acme/billing-api': ['package.json: x']})

    def test_readable_and_json_the_same_twice(self):
        """The same files give the same bytes."""
        code, out, _ = self.run_main('acme')
        self.assertEqual(code, 0)
        self.assertIn(
            '  projects/acme/billing-api -> projects/shared/billing-sdk (package.json: @acme/billing-sdk)', out
        )
        self.assertIn('order of the projects: globex, initech, shared, acme', out)
        self.assertIn('joins: shared (', out)
        self.assertIn('promotion order: initech, shared, acme', out)
        self.assertEqual(self.run_main('acme'), (code, out, ''))
        self.assertEqual(self.run_main('--json'), self.run_main('--json'))
        self.assertNotIn('closure', self.run_main('--json')[1])
        self.assertIn('joins: none', self.run_main('globex')[1])

    def test_a_name_two_repos_declare(self):
        """Both join, with a note."""
        self.write('globex/package.json', '{"name": "@acme/billing-sdk"}')
        result = fd.analyze(self.root)
        self.assertEqual(sorted(result['repos'][1]['depends_on']), ['projects/globex', 'projects/shared/billing-sdk'])
        self.assertIn(
            'npm:@acme/billing-sdk is declared by projects/globex, projects/shared/billing-sdk', result['notes'][0]
        )
        self.assertIn('note: npm:@acme/billing-sdk', self.run_main()[1])

    def test_a_cycle_of_repos_is_named(self):
        """billing-sdk uses billing-api back: exit 1 naming the cycle."""
        self.write(
            'shared/billing-sdk/package.json',
            '{"name": "@acme/billing-sdk", "dependencies": {"a": "file:../../acme/billing-api"}}',
        )
        code, out, err = self.run_main()
        self.assertEqual((code, out), (1, ''))
        self.assertIn(
            'refused: the repos depend on each other in a cycle: projects/acme/billing-api -> '
            'projects/shared/billing-sdk -> projects/acme/billing-api',
            err,
        )

    def test_a_cycle_of_projects_is_named(self):
        """initech uses acme's root repo: the repos have no cycle, the projects do."""
        self.write('initech/package.json', '{"dependencies": {"a": "file:../acme"}}')
        code, _, err = self.run_main()
        self.assertEqual(code, 1)
        self.assertIn('the projects depend on each other in a cycle: acme -> shared -> initech -> acme', err)

    def test_usage(self):
        """--help, a bad --root, an unknown option, a project not in projects/."""
        code, out, _ = self.run_main('--help')
        self.assertEqual(code, 0)
        self.assertIn('Usage: python3 -I scripts/flow-deps.py', out)
        self.assertEqual(self.run_main('--bogus')[0], 2)
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            self.assertEqual(fd.main(['--root', os.path.join(self.root, 'none')]), 2)
        code, _, err = self.run_main('nope')
        self.assertEqual(code, 1)
        self.assertIn('not a project of projects/: nope', err)
        shutil.rmtree(os.path.join(self.root, 'projects'))
        self.assertIn('dependencies (', self.run_main()[1])


if __name__ == '__main__':
    unittest.main()
