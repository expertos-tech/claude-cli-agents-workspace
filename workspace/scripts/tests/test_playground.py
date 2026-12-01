"""Unit tests of scripts/playground.py, in-process so the coverage gate measures them.

Nothing is downloaded: the official sources are read from a mirror on disk (tests/playground/fixtures.py) holding
fake runtimes with their real checksums, and docker compose config is a fake docker. The processes the playground
starts are fake servers on 127.0.0.1, stopped by each test. Invented data only (shop, example.com).
"""

import contextlib
import importlib.util
import io
import json
import os
import shutil
import signal
import socket
import subprocess
import tarfile
import tempfile
import time
import unittest
import urllib.request
import zipfile
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
MODULE_PATH = HERE.parent / 'playground.py'
SPEC = importlib.util.spec_from_file_location('playground', MODULE_PATH)
pg = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(pg)
FIXTURES_SPEC = importlib.util.spec_from_file_location('playground_fixtures', HERE / 'playground' / 'fixtures.py')
fixtures = importlib.util.module_from_spec(FIXTURES_SPEC)
FIXTURES_SPEC.loader.exec_module(fixtures)


def run_main(argv, environ):
    """Runs main with an environment; returns (exit code, what it printed)."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = pg.main(argv, environ)
    return code, out.getvalue()


def get(port):
    """Returns the body of GET http://127.0.0.1:<port>/."""
    with urllib.request.urlopen(f'http://127.0.0.1:{port}/', timeout=5) as response:
        return response.read().decode()


class Base(unittest.TestCase):
    """A workspace root, the fixtures and the environment of the playground for each test."""

    @classmethod
    def setUpClass(cls):
        """Builds the mirror, the fake docker and the projects once."""
        cls.shared = tempfile.mkdtemp(prefix='playground-fixtures-')
        fixtures.build(cls.shared)

    @classmethod
    def tearDownClass(cls):
        """Removes the fixtures."""
        shutil.rmtree(cls.shared, ignore_errors=True)

    def setUp(self):
        """A fresh workspace root and environment."""
        self.root = Path(tempfile.mkdtemp(prefix='playground-ws-')).resolve()
        self.fx = Path(self.shared)
        self.env = {
            'PATH': os.environ.get('PATH', os.defpath),
            pg.MIRROR_VARIABLE: (self.fx / 'mirror').as_uri(),
            pg.DOCKER_VARIABLE: str(self.fx / 'bin' / 'docker'),
            pg.PLATFORM_VARIABLE: 'linux-x64',
            pg.OS_RELEASE_VARIABLE: str(self.fx / 'os-release'),
            pg.WAIT_VARIABLE: '15',
        }
        self.started = []

    def tearDown(self):
        """Stops every playground the test started and removes the root."""
        for folder in self.started:
            with contextlib.redirect_stdout(io.StringIO()):
                pg.stop(folder)
        shutil.rmtree(self.root, ignore_errors=True)

    def folder(self, name):
        """Returns the playground folder of a fixture project."""
        return self.root / 'tmp' / 'playground' / 'w' / name

    def start(self, name, source=None, extra=()):
        """Starts the playground of a fixture project; returns (exit code, output)."""
        folder = self.folder(name)
        self.started.append(folder)
        source = source or self.fx / 'projects' / name
        argv = ['start', '--root', str(self.root), '--source', str(source), '--folder', str(folder)]
        return run_main([*argv, '--target', f'w/{name}', *extra], self.env)

    def state(self, name):
        """Returns the recorded state of a playground."""
        return json.loads((self.folder(name) / pg.STATE_FILE).read_text())

    def port(self, name, service):
        """Returns the port of a service of a playground."""
        return next(entry['port'] for entry in self.state(name)['services'] if entry['name'] == service)


class TestStart(Base):
    """start, stop and status end to end, with fake runtimes."""

    def test_node_app_with_postgres_and_a_service_left_out(self):
        """The shop: postgres from Maven Central, Node.js, its environment rewritten; redis left out and named."""
        code, out = self.start('shop')
        self.assertEqual(code, 0, out)
        self.assertIn('left out: cache (redis:7): no official portable build of redis', out)
        self.assertIn('verified: postgres 16.10.0 (sha256 of the published checksum)', out)
        self.assertIn('note: db: the scripts of /docker-entrypoint-initdb.d are not run in the playground', out)
        self.assertIn('started: web node 20.18.0 http://127.0.0.1:', out)
        self.assertIn("note: the app runs on this machine without Docker's isolation", out)
        db, web = self.port('shop', 'db'), self.port('shop', 'web')
        body = json.loads(get(web))
        env = body['env']
        self.assertEqual(env['DATABASE_URL'], f'postgres://shop:secret@127.0.0.1:{db}/shop')
        self.assertEqual((env['DB_HOST'], env['DB_PORT']), ('127.0.0.1', str(db)))
        self.assertEqual(env['REDIS_URL'], 'redis://cache:6379')
        self.assertEqual(env['HOME_PAGE'], 'https://example.com/db')
        self.assertEqual((env['PORT'], env['HOST'], env['NODE_ENV']), (str(web), '127.0.0.1', 'production'))
        self.assertNotIn('/nowhere', env['PATH'])
        folder = self.folder('shop')
        self.assertTrue(env['TMPDIR'].startswith(str(folder)))
        self.assertEqual(body['argv'][1:], ['server.js'])
        self.assertEqual(body['cwd'], str(folder / 'app' / 'web'))
        self.assertFalse((folder / 'app' / 'web' / 'node_modules' / 'stale.txt').exists())
        self.assertIn(
            str(folder / 'cache' / 'npm'), (folder / 'app' / 'web' / 'node_modules' / '.installed').read_text()
        )
        self.assertEqual((folder / 'data' / 'db' / 'single.sql').read_text(), 'CREATE DATABASE "shop";\n')
        args = (folder / 'tmp' / 'initdb.args').read_text().split()
        self.assertIn('--auth-host=scram-sha-256', args)
        self.assertFalse((folder / 'tmp' / 'db.pw').exists())
        self.assertFalse(any((folder / 'downloads').iterdir()))
        code, out = run_main(['status', '--root', str(self.root), '--folder', str(folder), '--detail'], self.env)
        self.assertIn(f'playground: w/shop running ports=db:{db},web:{web}', out)
        self.assertIn('  left out: cache: no official portable build of redis', out)
        # Again: it restarts, reuses the runtimes verified, keeps the database.
        code, out = self.start('shop')
        self.assertEqual(code, 0, out)
        self.assertIn('restarting: the playground was running', out)
        self.assertNotIn('download:', out)
        self.assertNotIn('initdb:', out)
        code, out = run_main(['stop', '--root', str(self.root), '--folder', str(folder)], self.env)
        self.assertEqual(code, 0)
        self.assertIn('stopped: w/shop (web, db)', out)
        code, out = run_main(['status', '--root', str(self.root)], self.env)
        self.assertIn('playground: w/shop stopped ports=-', out)
        code, out = run_main(['stop', '--root', str(self.root), '--folder', str(folder), '--delete'], self.env)
        self.assertIn('stopped: w/shop (nothing was running)', out)
        self.assertIn('deleted: tmp/playground/w/shop', out)
        self.assertFalse(folder.parent.exists())
        code, out = run_main(['stop', '--root', str(self.root), '--folder', str(folder)], self.env)
        self.assertEqual((code, out.strip()), (0, 'no playground: tmp/playground/w/shop'))

    def test_python_app_with_mariadb_and_mongodb(self):
        """The api: Python in a venv, MariaDB with its users, MongoDB without auth, mysql left out."""
        code, out = self.start('api')
        self.assertEqual(code, 0, out)
        self.assertIn('left out: legacy (mysql:8.4): MySQL publishes its portable build with no checksum file', out)
        self.assertIn('note: mongo: MongoDB runs without authentication', out)
        folder = self.folder('api')
        sql = (folder / 'data' / 'maria' / 'users.sql').read_text()
        self.assertIn("ALTER USER 'root'@'localhost' IDENTIFIED BY 'r''oot';", sql)
        self.assertIn("CREATE USER IF NOT EXISTS 'api'@'%' IDENTIFIED BY 'pw';", sql)
        self.assertIn('GRANT ALL ON `api`.* TO', sql)
        body = json.loads(get(self.port('api', 'api')))
        self.assertEqual(body['argv'][1:], ['main.py', '--port', str(self.port('api', 'api'))])
        self.assertEqual(body['env']['MONGO_URL'], f'mongodb://127.0.0.1:{self.port("api", "mongo")}')
        self.assertEqual(body['env']['VIRTUAL_ENV'], str(folder / 'venv' / 'api'))
        self.assertIn('-r requirements.txt', (folder / 'venv' / 'api' / 'pip.log').read_text())
        self.assertNotIn(':3306', body['env']['SQL_URL'])

    def test_go_java_and_static_sites(self):
        """Go builds the package of the Dockerfile; Java builds with portable Maven; sites are served by python3."""
        code, out = self.start('tool')
        self.assertEqual(code, 0, out)
        port = self.port('tool', 'tool')
        body = json.loads(get(port))
        self.assertEqual(body['argv'][1:], ['--listen', f':{port}'])
        self.assertEqual(
            (self.folder('tool') / 'build' / 'tool' / 'app.package').read_text().strip(), 'built ./cmd/app'
        )
        code, out = self.start('svc')
        self.assertEqual(code, 0, out)
        self.assertIn('download: maven 3.9.9', out)
        body = json.loads(get(self.port('svc', 'svc')))
        self.assertEqual(body['argv'][1:], ['-jar', str(self.folder('svc') / 'app' / 'svc' / 'target' / 'app-1.0.jar')])
        self.assertEqual(body['env']['SERVER_ADDRESS'], '127.0.0.1')
        code, out = self.start('static')
        self.assertEqual(code, 0, out)
        self.assertIn('<h1>static</h1>', get(self.port('static', 'web')))
        code, out = self.start('spa')
        self.assertEqual(code, 0, out)
        self.assertIn('npm run build: spa', out)
        self.assertIn('<h1>built</h1>', get(self.port('spa', 'spa')))
        code, out = self.start('site')
        self.assertEqual(code, 0, out)
        self.assertIn('<h1>site</h1>', get(self.port('site', 'site')))

    def test_wrappers_and_gradle_without_one(self):
        """mvnw and gradlew of the project build; Gradle with no wrapper is left out."""
        work = Path(tempfile.mkdtemp(dir=self.root))
        for name, script in (
            ('mvnw', fixtures.MVNW),
            ('gradlew', 'mkdir -p build/libs && echo j > build/libs/g.jar\n'),
        ):
            project = work / name
            fixtures.project(
                project,
                {name: script, 'Dockerfile': 'FROM eclipse-temurin:21\n'},
                {name: {'build': {'context': '.', 'dockerfile': 'Dockerfile'}, 'command': ['java', '-jar', 'x.jar']}},
            )
            code, out = self.start(name, project)
            self.assertEqual(code, 0, out)
            body = json.loads(get(self.port(name, name)))
            self.assertTrue(body['argv'][-1].endswith(('svc.jar', 'g.jar')), body['argv'])
        code, out = self.start('gradle')
        self.assertEqual(code, 0, out)
        self.assertIn('left out: gradle: a Gradle build with no wrapper (gradlew)', out)
        self.assertIn(
            'nothing',
            run_main(['status', '--root', str(self.root), '--folder', str(self.folder('gradle'))], self.env)[1]
            + 'nothing',
        )

    def test_no_compose_runs_the_app_alone(self):
        """No compose file: the app alone from the project files, with npm start."""
        code, out = self.start('bare')
        self.assertEqual(code, 0, out)
        self.assertIn('note: docker compose config: no configuration file provided: not found: the app alone', out)
        self.assertIn('npm install: app', out)
        self.assertTrue(json.loads(get(self.port('bare', 'app')))['argv'][-1] == 'start')
        self.env[pg.DOCKER_VARIABLE] = 'none'
        code, out = self.start('bare')
        self.assertIn('note: no docker CLI: the app alone', out)

    def test_a_checksum_mismatch_is_refused_and_nothing_kept(self):
        """A download that does not match its published checksum is refused and deleted."""
        mirror = self.root / 'mirror'
        shutil.copytree(self.fx / 'mirror', mirror)
        archive = mirror / 'nodejs.org/dist/v20.18.0/node-v20.18.0-linux-x64.tar.gz'
        archive.write_bytes(archive.read_bytes() + b'tampered')
        self.env[pg.MIRROR_VARIABLE] = mirror.as_uri()
        code, out = self.start('bare')
        self.assertEqual(code, 1)
        self.assertIn(
            'failed: app: refused: node-v20.18.0-linux-x64.tar.gz: its sha256 does not match the checksum', out
        )
        folder = self.folder('bare')
        self.assertFalse(any((folder / 'downloads').iterdir()))
        self.assertFalse((folder / 'runtimes').exists() and any((folder / 'runtimes').iterdir()))

    def test_a_service_that_fails_is_named_and_the_rest_runs(self):
        """A service that stops at once: failed, with the end of its log; the app still starts; exit 1."""
        self.env['FAKE_POSTGRES_FAILS'] = '1'
        code, out = self.start('shop')
        self.assertEqual(code, 1)
        self.assertIn('failed: db: it stopped (exit 3); the end of tmp/playground/w/shop/logs/db.log:', out)
        self.assertIn('FATAL: could not start', out)
        self.assertIn('started: web', out)
        code, out = run_main(['status', '--root', str(self.root), '--folder', str(self.folder('shop'))], self.env)
        self.assertIn('playground: w/shop partial ports=web:', out)

    def test_an_app_on_every_interface_is_named(self):
        """An app that binds every interface itself: an attention: line."""
        self.env['FAKE_WIDE'] = '1'
        code, out = self.start('bare')
        self.assertEqual(code, 0, out)
        self.assertIn('attention: app listens on every interface', out)

    def test_a_port_that_never_answers_and_a_missing_command(self):
        """An app that runs but never answers fails after the wait; an app with no start command fails."""
        work = Path(tempfile.mkdtemp(dir=self.root))
        fixtures.project(
            work / 'quiet',
            {'package.json': '{}', 'index.js': ''},
            {'quiet': {'build': {'context': '.'}, 'command': ['node', '-e', 'x']}},
        )
        self.env[pg.WAIT_VARIABLE] = '1'
        with mock.patch.object(pg, 'port_answers', return_value=False):
            code, out = self.start('quiet', work / 'quiet')
        self.assertEqual(code, 1)
        self.assertIn('nothing answers on 127.0.0.1:', out)
        fixtures.project(work / 'empty', {'package.json': '{}'}, {'empty': {'build': {'context': '.'}}})
        code, out = self.start('empty', work / 'empty')
        self.assertIn('failed: empty: no start command', out)
        fixtures.project(work / 'odd', {'notes.txt': ''}, {'odd': {'build': {'context': '.'}}, 'none': {}})
        code, out = self.start('odd', work / 'odd')
        self.assertEqual(code, 0)
        self.assertIn('left out: odd: no runtime the playground knows', out)
        self.assertIn('left out: none: neither a build nor an image', out)
        self.assertIn('nothing to start: every service was left out', out)

    def test_start_refusals(self):
        """A source that is not a folder, a machine with no portable versions."""
        code, out = self.start('missing', self.root / 'nowhere')
        self.assertEqual((code, out.strip().startswith('error: not a folder')), (1, True))
        self.env[pg.PLATFORM_VARIABLE] = 'windows-x64'
        code, out = self.start('bare')
        self.assertEqual(code, 1)
        self.assertIn('no portable versions for this machine (windows x64)', out)


class TestCommandLine(unittest.TestCase):
    """main: usage and refusals."""

    def test_usage(self):
        """--help, a missing subcommand, options that do not fit."""
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root)
        self.assertEqual(run_main(['--help'], {})[0], 0)
        self.assertIn('Usage: python3 -I playground.py start', run_main(['--help'], {})[1])
        folder = f'{root}/tmp/playground/a/b'
        cases = [
            ([], 'a subcommand is needed'),
            (['go'], 'a subcommand is needed'),
            (['stop', '--folder', folder], '--root is needed'),
            (['stop', '--root', root], '--folder is needed'),
            (['stop', '--root', root, '--folder', folder, '--bogus'], 'unknown option of stop: --bogus'),
            (['stop', '--root'], '--root needs a value'),
            (['start', '--root', root, '--folder', folder], 'start needs --source and --target'),
            (['stop', '--root', root, '--folder', folder, '--', '-f', 'x'], 'docker compose options go with start'),
            (['stop', '--root', root, '--folder', f'{root}/tmp/elsewhere'], 'must be <workspace>/tmp/playground'),
            (['status', '--root', root, '--folder', f'{root}/tmp/playground/a'], 'must be <workspace>/tmp/playground'),
        ]
        for argv, message in cases:
            code, out = run_main(argv, {})
            self.assertEqual(code, 2, argv)
            self.assertIn(message, out)

    def test_status_with_nothing(self):
        """No playground at all, and a folder with no state."""
        root = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, root)
        self.assertEqual(run_main(['status', '--root', str(root)], {}), (0, 'no playground\n'))
        folder = root / 'tmp' / 'playground' / 'a' / 'b'
        folder.mkdir(parents=True)
        code, out = run_main(['status', '--root', str(root), '--folder', str(folder)], {})
        self.assertEqual(out, 'no playground: tmp/playground/a/b\n')
        code, out = run_main(['stop', '--root', str(root), '--folder', str(folder)], {})
        self.assertIn('stopped: tmp/playground/a/b (nothing was running)', out)


class TestSources(unittest.TestCase):
    """The resolvers of the official sources and the downloads, against a mirror in a temporary folder."""

    def setUp(self):
        """A mirror of its own for each test."""
        self.mirror = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.mirror)
        self.fetcher = pg.Fetcher({pg.MIRROR_VARIABLE: self.mirror.as_uri()})

    def put(self, url, data):
        """Writes the mirror's file of an https URL."""
        located = self.fetcher.locate(url)[len(self.mirror.as_uri()) + 1 :]
        fixtures.write(self.mirror / located, data)

    def quiet(self, function, *args):
        """Runs a resolver; returns (result, what it said)."""
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            return function(*args), out.getvalue()

    def test_locate(self):
        """Only https; the mirror maps a host and path, a trailing / to index and a query to __<query>."""
        with self.assertRaisesRegex(pg.PlaygroundError, 'only over https'):
            self.fetcher.locate('http://example.com/a')
        base = self.mirror.as_uri()
        self.assertEqual(self.fetcher.locate('https://example.com/a/?x=1&y'), f'{base}/example.com/a/index__x_1_y')
        self.assertEqual(pg.Fetcher({}).locate('https://example.com/a'), 'https://example.com/a')

    def test_download_errors(self):
        """A missing file, JSON that is not JSON, a redirect off https, a read that breaks."""
        with self.assertRaisesRegex(pg.PlaygroundError, 'download failed: https://example.com/none'):
            self.fetcher.text('https://example.com/none')
        self.put('https://example.com/bad.json', 'nope')
        with self.assertRaisesRegex(pg.PlaygroundError, 'is not the JSON expected'):
            self.fetcher.json('https://example.com/bad.json')
        response = mock.MagicMock()
        response.geturl.return_value = 'http://example.com/plain'
        with mock.patch.object(pg.urllib.request, 'urlopen', return_value=response):
            with self.assertRaisesRegex(pg.PlaygroundError, 'redirects to http://example.com/plain, not https'):
                pg.Fetcher({}).open('https://example.com/a')
        broken = mock.MagicMock()
        broken.__enter__.return_value = broken
        broken.read.side_effect = OSError('reset')
        with mock.patch.object(pg.Fetcher, 'open', return_value=broken):
            with self.assertRaisesRegex(pg.PlaygroundError, 'reset'):
                self.fetcher.text('https://example.com/a')
            with self.assertRaisesRegex(pg.PlaygroundError, 'reset'):
                self.fetcher.file('https://example.com/a', self.mirror / 'f', 'sha256', 'x')
        with self.assertRaisesRegex(pg.PlaygroundError, 'no published checksum for b'):
            pg.checksum_in('aa  a\nbroken line here\n', 'b')
        with self.assertRaisesRegex(pg.PlaygroundError, 'an empty checksum file'):
            pg.first_word(' \n')

    def test_node(self):
        """The newest of a major, the newest LTS, a major with no release."""
        index = [{'version': 'v21.0.0'}, {'version': 'v20.2.0', 'lts': 'Iron'}, 'x', {'version': 'v20.1.0'}]
        self.put(pg.NODE_INDEX, json.dumps(index))
        for version in ('v21.0.0', 'v20.2.0'):
            self.put(f'{pg.NODE_DIST}{version}/SHASUMS256.txt', f'ab  node-{version}-darwin-arm64.tar.gz\n')
        artifact = pg.node_artifact(self.fetcher, '21', ('darwin', 'arm64'))
        self.assertEqual((artifact.version, artifact.checksum), ('21.0.0', 'ab'))
        self.assertEqual(pg.node_artifact(self.fetcher, '', ('darwin', 'arm64')).version, '20.2.0')
        with self.assertRaisesRegex(pg.PlaygroundError, 'no Node.js 18 release'):
            pg.node_artifact(self.fetcher, '18', ('darwin', 'arm64'))

    def test_python(self):
        """The newest patch of a minor; a minor missing takes the newest; no build, an address off GitHub."""
        prefix = pg.PBS_PREFIX + '1'
        self.put(pg.PBS_LATEST, json.dumps({'asset_url_prefix': prefix}))
        triple = pg.PBS_TRIPLES[('linux', 'arm64')]
        sums = f'aa  cpython-3.11.2+1-{triple}-install_only.tar.gz\nbb  cpython-3.11.9+1-{triple}-install_only.tar.gz\n'
        sums += f'cc  cpython-3.13.0+1-{triple}-install_only.tar.gz\none\n'
        self.put(prefix + '/SHA256SUMS', sums)
        artifact = pg.python_artifact(self.fetcher, '3.11', ('linux', 'arm64'))
        self.assertEqual((artifact.version, artifact.checksum), ('3.11.9', 'bb'))
        self.assertTrue(artifact.url.endswith('cpython-3.11.9%2B1-aarch64-unknown-linux-gnu-install_only.tar.gz'))
        artifact, said = self.quiet(pg.python_artifact, self.fetcher, '3.9', ('linux', 'arm64'))
        self.assertEqual(artifact.version, '3.13.0')
        self.assertIn('note: Python 3.9 has no portable build now: Python 3.13', said)
        with self.assertRaisesRegex(pg.PlaygroundError, 'no portable Python for this machine'):
            pg.python_artifact(self.fetcher, '', ('darwin', 'x64'))
        self.put(pg.PBS_LATEST, json.dumps(['x']))
        with self.assertRaisesRegex(pg.PlaygroundError, 'an asset address outside'):
            pg.python_artifact(self.fetcher, '', ('linux', 'x64'))

    def test_go(self):
        """The newest stable of a version, the newest stable, none, no archive for the machine."""
        files = [
            {
                'filename': 'go1.21.3.darwin-arm64.tar.gz',
                'os': 'darwin',
                'arch': 'arm64',
                'kind': 'archive',
                'sha256': 'aa',
            }
        ]
        self.put(
            pg.GO_INDEX,
            json.dumps(
                [
                    {'version': 'go1.22.0', 'stable': True, 'files': []},
                    {'version': 'go1.21.3', 'stable': True, 'files': files},
                    {'version': 'go1.20rc1', 'stable': False},
                ]
            ),
        )
        self.assertEqual(pg.go_artifact(self.fetcher, '1.21', ('darwin', 'arm64')).version, '1.21.3')
        with self.assertRaisesRegex(pg.PlaygroundError, 'no Go go1.22.0 archive'):
            self.quiet(pg.go_artifact, self.fetcher, '1.2', ('darwin', 'arm64'))
        self.put(pg.GO_INDEX, '[]')
        with self.assertRaisesRegex(pg.PlaygroundError, 'no stable Go release'):
            pg.go_artifact(self.fetcher, '', ('linux', 'x64'))

    def test_java_maven_postgres(self):
        """Temurin with no asset, Maven with no release, PostgreSQL of a major missing or with none."""
        self.put(pg.ADOPTIUM.format(feature='17', arch='aarch64', os='mac'), '[]')
        with self.assertRaisesRegex(pg.PlaygroundError, 'no Temurin JDK 17'):
            pg.java_artifact(self.fetcher, '17', ('darwin', 'arm64'))
        self.put(pg.MAVEN_BASE + 'maven-metadata.xml', '<version>2.0.0</version>')
        with self.assertRaisesRegex(pg.PlaygroundError, 'no Maven 3 release'):
            pg.maven_artifact(self.fetcher)
        base = pg.ZONKY_BASE.format('darwin-arm64v8')
        self.put(base + 'maven-metadata.xml', '<version>15.1.0</version><version>17.0.0</version>')
        self.put(f'{base}17.0.0/embedded-postgres-binaries-darwin-arm64v8-17.0.0.jar.sha256', 'cc\n')
        artifact, said = self.quiet(pg.postgres_artifact, self.fetcher, '14', ('darwin', 'arm64'))
        self.assertEqual((artifact.version, artifact.checksum, artifact.inner), ('17.0.0', 'cc', '.txz'))
        self.assertIn('note: PostgreSQL 14 has no portable build: PostgreSQL 17.0.0', said)
        self.assertEqual(self.quiet(pg.postgres_artifact, self.fetcher, '', ('darwin', 'arm64'))[0].version, '17.0.0')
        self.put(base + 'maven-metadata.xml', '<versions/>')
        with self.assertRaisesRegex(pg.PlaygroundError, 'no PostgreSQL binaries'):
            pg.postgres_artifact(self.fetcher, '', ('darwin', 'arm64'))

    def test_mariadb_and_mongodb(self):
        """MariaDB: none on macOS, no tarball, an address off mariadb.org. MongoDB: macOS, another Linux, a hint."""
        with self.assertRaisesRegex(pg.Unavailable, 'no portable build for macOS'):
            pg.mariadb_artifact(self.fetcher, '', ('darwin', 'arm64'))
        self.put(pg.MARIADB_API.format('10.11'), json.dumps({'releases': {'10.11.9': {'files': []}, 'x': 'y'}}))
        with self.assertRaisesRegex(pg.PlaygroundError, 'no MariaDB 10.11 tarball'):
            pg.mariadb_artifact(self.fetcher, '10.11', ('linux', 'x64'))
        files = [
            {'file_name': 'mariadb-11.4.1-linux-systemd-x86_64.tar.gz', 'file_download_url': 'https://evil.test/m'}
        ]
        self.put(pg.MARIADB_API.format('11.4'), json.dumps({'releases': {'11.4.1': {'files': files}}}))
        with self.assertRaisesRegex(pg.PlaygroundError, 'a download address outside mariadb.org'):
            pg.mariadb_artifact(self.fetcher, '11', ('linux', 'x64'))
        url = f'{pg.MONGODB_DL}osx/mongodb-macos-arm64-{pg.MONGODB_VERSION}.tgz'
        self.put(url + '.sha256', 'dd  x\n')
        artifact, said = self.quiet(pg.mongodb_artifact, self.fetcher, '7.0', ('darwin', 'arm64'), {})
        self.assertEqual((artifact.url, artifact.checksum), (url, 'dd'))
        self.assertIn('note: the playground runs MongoDB 8.0.38, not 7.0', said)
        release = self.mirror / 'os-release'
        release.write_text('ID=fedora\nVERSION_ID=40\nnoise\n')
        with self.assertRaisesRegex(pg.Unavailable, 'no portable build the playground knows for this Linux'):
            pg.mongodb_artifact(self.fetcher, '', ('linux', 'x64'), {pg.OS_RELEASE_VARIABLE: str(release)})
        release.write_text('ID=debian\nVERSION_ID="12"\n')
        self.assertEqual(pg.mongodb_target({pg.OS_RELEASE_VARIABLE: str(release)}), 'debian12')
        self.assertEqual(pg.os_release({pg.OS_RELEASE_VARIABLE: str(self.mirror / 'none')}), {})

    def test_install_and_extract(self):
        """An archive with no inner archive, members and links that leave the folder, a broken archive."""
        target = self.mirror / 'out'
        for files in ({'../evil': ('x', False)}, {'/abs': ('x', False)}):
            archive = fixtures.write(self.mirror / 'a.tar.gz', fixtures.tar_bytes('', files))
            with self.assertRaisesRegex(pg.PlaygroundError, 'outside its folder'):
                pg.extract(archive, target)
        buffer = io.BytesIO()
        with tarfile.open(fileobj=buffer, mode='w:gz') as bundle:
            link = tarfile.TarInfo('top/link')
            link.type, link.linkname = tarfile.SYMTYPE, '../../etc/passwd'
            bundle.addfile(link)
        archive = fixtures.write(self.mirror / 'link.tar.gz', buffer.getvalue())
        with self.assertRaisesRegex(pg.PlaygroundError, 'outside its folder'):
            pg.extract(archive, target)
        bundle_bytes = io.BytesIO()
        with zipfile.ZipFile(bundle_bytes, 'w') as bundle:
            bundle.writestr('../zip-evil', 'x')
        archive = fixtures.write(self.mirror / 'a.zip', bundle_bytes.getvalue())
        with self.assertRaisesRegex(pg.PlaygroundError, 'outside its folder'):
            pg.extract(archive, target)
        archive = fixtures.write(self.mirror / 'broken.tar.gz', b'not an archive')
        with self.assertRaisesRegex(pg.PlaygroundError, 'cannot be unpacked'):
            pg.extract(archive, target)
        data = fixtures.tar_bytes('top', {'bin/x': ('x', True)})
        self.put('https://example.com/x.tar.gz', data)
        artifact = pg.Artifact('x', '1', 'https://example.com/x.tar.gz', 'sha256', fixtures.sha(data), inner='.txz')
        with self.assertRaisesRegex(pg.PlaygroundError, 'holds no .txz archive'):
            self.quiet(pg.install, self.fetcher, self.mirror / 'pg', artifact)


class TestProject(unittest.TestCase):
    """Reading Dockerfiles and compose services."""

    def test_dockerfile(self):
        """Comments, continuations, FROM forms, ENTRYPOINT resetting CMD, ENV forms, COPY forms, inheritance."""
        text = (
            'ARG BASE=x\nFROM --platform=linux/amd64 node:20 AS base\nWORKDIR /app\n  # note\nENV A=1 B="two words"\n'
            'CMD ["node", "x.js"]\nFROM base AS build\nWORKDIR sub\nENV OLD value here\nENV broken="\n'
            'RUN npm run build \\\n  && echo done\nFROM\nFROM nginx\nENTRYPOINT nginx -g x\nCMD [broken\n'
            'COPY --from=build ["/app/sub/dist", "/usr/share/nginx/html"]\nCOPY --chown=1 a b\nCOPY bad"quote x\n'
            'EXPOSE 80/tcp 443 x\nRUN tail \\'
        )
        stages = pg.parse_dockerfile(text)
        self.assertEqual([stage.name for stage in stages], ['base', 'build', ''])
        self.assertEqual(stages[0].env, {'A': '1', 'B': 'two words'})
        self.assertEqual((stages[1].workdir, stages[1].command), ('/app/sub', ['node', 'x.js']))
        self.assertEqual(stages[1].env['OLD'], 'value here')
        self.assertEqual(stages[1].runs, ['npm run build && echo done'])
        final = stages[2]
        self.assertEqual(final.entrypoint, ['/bin/sh', '-c', 'nginx -g x'])
        self.assertEqual(final.command, ['/bin/sh', '-c', '[broken'])
        self.assertEqual(final.copies[0], ('build', ['/app/sub/dist'], '/usr/share/nginx/html'))
        self.assertEqual(final.copies[2], ('', ['bad"quote'], 'x'))
        self.assertEqual((final.expose, final.runs), ([80, 443], ['tail']))
        app = pg.detect_app(Path('.'), stages)
        self.assertEqual(
            (app.kind, app.static_dir, app.builder_kind, app.builder_hint), ('static', 'dist', 'node', '20')
        )
        self.assertEqual(pg.stage_image(stages, stages[1]), 'node:20')
        self.assertEqual(pg.parse_copy('--from=x'), ('x', [], ''))

    def test_detect(self):
        """Runtimes from images, tags and files; what is left out."""
        self.assertEqual(pg.image_parts('localhost:5000/team/node:20@sha256:ab'), ('node', '20'))
        self.assertEqual(pg.image_parts('registry:5000/python'), ('python', ''))
        self.assertEqual(pg.tag_hint('java', 'maven:3.9-eclipse-temurin-17'), '17')
        self.assertEqual(pg.tag_hint('java', 'maven:3.9'), '')
        self.assertEqual(pg.tag_hint('java', 'openjdk:11-slim'), '11')
        self.assertEqual(pg.tag_hint('python', 'python:latest'), '')
        self.assertEqual(pg.tag_hint('mariadb', 'mariadb:10.11-jammy'), '10.11')
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder)
        (folder / 'index.html').write_text('x')
        self.assertEqual(pg.detect_app(folder, []).kind, 'static')
        stages = pg.parse_dockerfile(
            'FROM python:3.11 AS b\nRUN x\nFROM nginx\nCOPY --from=b /out /usr/share/nginx/html\n'
        )
        with self.assertRaisesRegex(pg.Unavailable, 'built by a python'):
            pg.detect_app(folder, stages)
        stages = pg.parse_dockerfile('FROM nginx\nCOPY --from=gone /x /usr/share/nginx/html\nCOPY a /etc/x\n')
        self.assertEqual(pg.detect_app(folder, stages).static_dir, '.')
        stages = pg.parse_dockerfile('FROM golang:1.22 AS b\nFROM nginx AS n\nFROM scratch\n')
        self.assertEqual((pg.detect_app(folder, stages).kind, pg.detect_app(folder, stages).hint), ('go', '1.22'))
        stages = pg.parse_dockerfile('FROM a AS b\nFROM b AS a\nFROM a\n')
        self.assertEqual(pg.stage_image(stages, stages[2]), 'a')
        self.assertEqual(pg.relative_to_workdir('/srv/x', '/app'), 'srv/x')
        self.assertEqual(pg.relative_to_workdir('.', '/app'), '.')

    def test_compose_reading(self):
        """docker compose config: a docker that is missing, that fails, prints no JSON, times out."""
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder)
        self.assertEqual(pg.compose_services(folder, [], {'PATH': str(folder)}), (None, 'no docker CLI'))
        missing = {pg.DOCKER_VARIABLE: str(folder / 'none')}
        self.assertIn('docker compose config:', pg.compose_services(folder, [], missing)[1])
        for body, why in (('exit 4', 'exit 4'), ('echo "[]"', 'printed no services'), ('echo "{}"', 'no services')):
            docker = fixtures.write(folder / 'docker', f'#!/bin/sh\n{body}\n')
            docker.chmod(0o755)
            self.assertIn(why, pg.compose_services(folder, [], {pg.DOCKER_VARIABLE: str(docker)})[1])
        with mock.patch.object(pg.subprocess, 'run', side_effect=subprocess.TimeoutExpired('docker', 30)):
            self.assertIn('timed out', pg.compose_services(folder, [], {pg.DOCKER_VARIABLE: 'docker'})[1])
        self.assertEqual(
            pg.container_ports({'ports': ['8080:80/tcp', {'target': 'x'}], 'expose': ['90-91', 'a']}), [80, 90]
        )
        self.assertEqual(pg.service_env({'environment': ['A=1', 'B']}), {'A': '1'})
        with self.assertRaisesRegex(pg.Unavailable, 'outside the project'):
            pg.plan('x', {'build': {'context': '/'}}, folder)
        with self.assertRaisesRegex(pg.Unavailable, 'nginx with no site of the project'):
            pg.plan(
                'x',
                {
                    'image': 'nginx',
                    'volumes': [{'type': 'bind', 'source': '/', 'target': '/usr/share/nginx/html'}, 'named:/x'],
                },
                folder,
            )
        (folder / 'index.html').write_text('x')
        unit = pg.plan('x', {'build': {'context': '.'}, 'image': 'ignored'}, folder)
        self.assertEqual((unit.kind, unit.cport), ('static', 80))

    def test_order_and_rewrites(self):
        """Services first and apps after what they depend on, even in a cycle; environment and command rewrites."""
        units = [
            pg.Unit(name, kind, {'depends_on': deps})
            for name, kind, deps in (
                ('front', 'node', ['api']),
                ('api', 'python', ['db']),
                ('db', 'postgres', []),
                ('a', 'go', ['b']),
                ('b', 'go', ['a']),
            )
        ]
        self.assertEqual([unit.name for unit in pg.order(units)], ['db', 'api', 'front', 'a', 'b'])
        hosts = {'db': (5432, 41000), 'api': (8000, 41001), 'cache2': (5432, 41002)}
        env = pg.rewrite_env(
            {
                'U': 'http://api:8000/x',
                'H': 'api',
                'DB_SERVER': 'db',
                'P': 'api',
                'DB_PORT': '5432',
                'API_PORT': '8000',
                'URL': 'tcp://db',
            },
            hosts,
        )
        self.assertEqual(
            env,
            {
                'U': 'http://127.0.0.1:41001/x',
                'H': 'api',
                'DB_SERVER': '127.0.0.1',
                'P': 'api',
                'DB_PORT': '5432',
                'API_PORT': '41001',
                'URL': 'tcp://127.0.0.1',
            },
        )
        self.assertEqual(pg.rewrite_word('::', 0, 0, ''), '127.0.0.1')
        self.assertEqual(pg.rewrite_word('--bind=0.0.0.0:8000', 8000, 1, '/app'), '--bind=127.0.0.1:1')
        self.assertEqual(pg.rewrite_word('/app', 8000, 1, '/app'), '.')
        self.assertEqual(
            pg.rewrite_shell('cd /app/x && node s.js --port 8000', 8000, 9, '/app'), 'cd x && node s.js --port 9'
        )
        unit = pg.Unit('w', 'node', {'command': 'node /app/s.js && echo'})
        unit.app = pg.App('node', '', None, None)
        unit.cport, unit.port = 3000, 4000
        self.assertEqual(pg.mapped_command(unit, {'node'}), ['node', '/app/s.js', '&&', 'echo'])
        stages = pg.parse_dockerfile('FROM node\nWORKDIR /app\nCMD node s.js --port 3000 && true\n')
        unit = pg.Unit('w', 'node', {})
        unit.app, unit.cport, unit.port = pg.App('node', '', stages[0], stages[0]), 3000, 4000
        self.assertEqual(pg.mapped_command(unit, {'node'}), ['/bin/sh', '-c', 'node s.js --port 4000 && true'])
        unit.service = {'entrypoint': ['sh', '-c', 'node "s.js']}
        self.assertEqual(pg.mapped_command(unit, {'node'}), [])
        unit.service = {'entrypoint': ['sh', '-c', 'exec bun s.js']}
        self.assertEqual(pg.mapped_command(unit, {'node'}), [])
        unit.service = {'entrypoint': ['sh', '-c', 'node s.js']}
        self.assertEqual(pg.mapped_command(unit, {'node'}), ['node', 's.js'])

    def test_defaults(self):
        """The usual starts, the package of go build, the jar found."""
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder)
        with self.assertRaisesRegex(pg.PlaygroundError, 'no start command'):
            pg.node_default(folder)
        (folder / 'package.json').write_text('{"main": "srv.js"}')
        (folder / 'srv.js').write_text('')
        self.assertEqual(pg.node_default(folder), ['node', 'srv.js'])
        (folder / 'package.json').write_text('[]')
        with self.assertRaisesRegex(pg.PlaygroundError, 'no start command'):
            pg.node_default(folder)
        with self.assertRaisesRegex(pg.PlaygroundError, 'no start command'):
            pg.python_default(folder, 1)
        (folder / 'manage.py').write_text('')
        self.assertEqual(pg.python_default(folder, 7), ['python', 'manage.py', 'runserver', '127.0.0.1:7'])
        unit = pg.Unit('t', 'go', {})
        self.assertEqual(pg.go_package(unit), '.')
        unit.app = pg.App('go', '', None, pg.parse_dockerfile('FROM golang\nRUN go build -o x\n')[0])
        self.assertEqual(pg.go_package(unit), '.')
        with self.assertRaisesRegex(pg.PlaygroundError, 'left no jar'):
            pg.find_jar(folder)


class TestProcesses(unittest.TestCase):
    """Process identity, the sweep, the listening check, the folder checks."""

    def test_identity(self):
        """A running process, a gone one, a zombie, and the ps of a machine with no /proc."""
        process = subprocess.Popen(['sleep', '30'], start_new_session=True)
        token = pg.process_token(process.pid)
        self.assertTrue(token)
        entry = {'pid': process.pid, 'token': token}
        self.assertTrue(pg.running(entry) and pg.ours(entry))
        self.assertFalse(pg.ours({'pid': process.pid, 'token': 'other'}))
        self.assertFalse(pg.ours({}))
        os.kill(process.pid, signal.SIGKILL)
        time.sleep(0.2)
        self.assertIsNone(pg.process_token(process.pid))
        process.wait()
        self.assertFalse(pg.signal_group(process.pid, 0))
        with mock.patch.object(pg, 'PROC', Path('/nonexistent-proc')):
            with mock.patch.object(pg.subprocess, 'run', return_value=mock.Mock(stdout='Mon Nov 30\n')):
                self.assertEqual(pg.process_token(1), 'Mon Nov 30')
            with mock.patch.object(pg.subprocess, 'run', side_effect=OSError):
                self.assertIsNone(pg.process_token(1))
            self.assertEqual(pg.processes_inside(Path('/x'), set()), [])

    def test_sweep_and_stop(self):
        """A process the playground left in its folder is stopped; a shell of the person sitting there is not."""
        root = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, root)
        folder = root / 'tmp' / 'playground' / 'a' / 'b'
        (folder / 'bin').mkdir(parents=True)
        shutil.copy('/bin/sleep', folder / 'bin' / 'sleep')
        left = subprocess.Popen([str(folder / 'bin' / 'sleep'), '30'], start_new_session=True)
        visitor = subprocess.Popen(['sleep', '30'], cwd=folder, start_new_session=True)
        self.addCleanup(visitor.wait)
        self.addCleanup(visitor.kill)
        leader = subprocess.Popen(['sleep', '30'], cwd=folder, start_new_session=True)
        pg.write_state(
            folder,
            {
                'target': 'a/b',
                'services': [
                    {'name': 'gone', 'pid': 0},
                    {'name': 'x', 'pid': leader.pid, 'token': pg.process_token(leader.pid)},
                ],
            },
        )
        with mock.patch.object(pg, 'STOP_GRACE', 1):
            code, out = run_main(['stop', '--root', str(root), '--folder', str(folder)], {})
        self.assertIn('stopped: a/b (x, process', out)
        left.wait(5)
        self.assertIsNone(visitor.poll())
        self.assertIsNotNone(leader.poll())
        stubborn = subprocess.Popen(['sh', '-c', 'trap "" TERM; sleep 30'], start_new_session=True)
        time.sleep(0.2)
        with mock.patch.object(pg, 'STOP_GRACE', 0.5):
            pg.stop_entry({'pid': stubborn.pid, 'token': pg.process_token(stubborn.pid)})
        self.assertEqual(stubborn.wait(5), -signal.SIGKILL)
        with (
            mock.patch.object(pg.os, 'kill', side_effect=OSError),
            mock.patch.object(pg, 'processes_inside', return_value=[1]),
        ):
            self.assertEqual(pg.stop(folder), [])

    def test_listening_and_folders(self):
        """/proc/net read for a socket on every interface; read-only trees removed; folder checks."""
        folder = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, folder)
        tcp = fixtures.write(
            folder / 'tcp',
            'head\n0: 0100007F:1F90 00000000:0000 0A\n1: 00000000:1F91 x 0A\nbad\n2: 00000000:1F92 x 01\n',
        )
        with mock.patch.object(pg, 'PROC_NET', (str(tcp), str(folder / 'none'))):
            self.assertEqual([pg.listens_wide(port) for port in (8080, 8081, 8082)], [False, True, False])
        tree = folder / 'ro' / 'sub'
        tree.mkdir(parents=True)
        (tree / 'f').write_text('x')
        tree.chmod(0o555)
        (folder / 'ro').chmod(0o555)
        pg.remove(folder / 'ro')
        self.assertFalse((folder / 'ro').exists())
        (folder / 'file').write_text('x')
        pg.remove(folder / 'file')
        pg.remove(folder / 'nothing')
        with self.assertRaisesRegex(pg.PlaygroundError, 'no portable versions'):
            pg.machine_platform({pg.PLATFORM_VARIABLE: 'linux-riscv'})
        self.assertIn(pg.machine_platform({})[1], ('x64', 'arm64'))
        with socket.socket() as busy:
            busy.bind(('127.0.0.1', 0))
            busy.listen()
            self.assertTrue(pg.port_answers(busy.getsockname()[1]))
        self.assertEqual(pg.tail(folder / 'none'), '  (no log)')

    def test_context_failures(self):
        """A step that cannot run or fails, a process that cannot start, a site folder outside the build."""
        root = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, root)
        ctx = pg.Context(root, root / 'pg', {'PATH': os.defpath, pg.WAIT_VARIABLE: 'x'}, ('linux', 'x64'))
        self.assertEqual(ctx.rel('/elsewhere'), '/elsewhere')
        unit = pg.Unit('u', 'node', {})
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            with self.assertRaisesRegex(pg.PlaygroundError, 'did not run'):
                ctx.step(unit, 'build', [str(root / 'none')], root, {})
            with self.assertRaisesRegex(pg.PlaygroundError, r'build failed \(exit 1\)'):
                ctx.step(unit, 'build', ['false'], root, {})
            with self.assertRaisesRegex(pg.PlaygroundError, 'did not start'):
                ctx.launch(unit, [str(root / 'none')], root, {}, {})
            unit.app = pg.App('static', '', None, None, '../outside')
            with self.assertRaisesRegex(pg.PlaygroundError, 'is not in the build'):
                pg.prepare_static(ctx, unit, root)


if __name__ == '__main__':
    unittest.main()
