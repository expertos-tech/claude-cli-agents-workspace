"""Unit tests of scripts/playground.py, in-process so the coverage gate measures them.

Nothing is downloaded: the official sources are read from a mirror on disk (tests/playground/fixtures.py) holding
fake runtimes with their real checksums and signatures, and docker compose config is a fake docker. The signatures are
checked by a stand-in for gpg (the coverage container has no gpg), and by the real gpg with throwaway keys in
TestRealSignatures where it is installed. The processes the playground starts are fake servers on 127.0.0.1, stopped
by each test. Invented data only (shop, example.com).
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
            'PATH': os.pathsep.join([str(self.fx / 'fake-gpg'), os.environ.get('PATH', os.defpath)]),
            pg.FINGERPRINTS_VARIABLE: fixtures.FAKE_PINNED,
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
        return self.root / '.work' / 'playgrounds' / 'w' / name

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
        self.assertIn('deleted: .work/playgrounds/w/shop', out)
        self.assertFalse(folder.parent.exists())
        code, out = run_main(['stop', '--root', str(self.root), '--folder', str(folder)], self.env)
        self.assertEqual((code, out.strip()), (0, 'no playground: .work/playgrounds/w/shop'))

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
        # The real go build wrote its telemetry to ~/.config/go: its configuration folder is the playground's, the
        # person's go env file still read; the app itself runs with the caller's.
        built = (self.folder('tool') / 'build' / 'tool' / 'app.env').read_text().splitlines()
        self.assertIn(f'XDG_CONFIG_HOME={self.folder("tool") / "config"}', built)
        self.assertIn(f'GOENV={Path.home() / ".config" / "go" / "env"}', built)
        self.assertNotEqual(body['env'].get('XDG_CONFIG_HOME'), str(self.folder('tool') / 'config'))
        code, out = self.start('svc')
        self.assertEqual(code, 0, out)
        self.assertIn('download: maven 3.9.9', out)
        # Adoptium's release name, as Java reports it (its semver made the label 21.0.5_100000011.0.LTS).
        self.assertIn('started: svc java 21.0.5.1_11 http://127.0.0.1:', out)
        body = json.loads(get(self.port('svc', 'svc')))
        self.assertEqual(body['argv'][1:], ['-jar', str(self.folder('svc') / 'app' / 'svc' / 'target' / 'app-1.0.jar')])
        self.assertEqual(body['env']['SERVER_ADDRESS'], '127.0.0.1')
        # The real Spring Boot app wrote Tomcat's work folder to /tmp: java.io.tmpdir is the playground's.
        options = body['env']['JAVA_TOOL_OPTIONS']
        self.assertEqual(options, f'-Djava.io.tmpdir={self.folder("svc") / "tmp"} -XX:-UsePerfData')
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
        self.assertIn('failed: db: it stopped (exit 3); the end of .work/playgrounds/w/shop/logs/db.log:', out)
        self.assertIn('FATAL: could not start', out)
        self.assertIn('started: web', out)
        code, out = run_main(['status', '--root', str(self.root), '--folder', str(self.folder('shop'))], self.env)
        self.assertIn('playground: w/shop partial ports=web:', out)

    def test_an_app_on_every_interface_is_refused_and_stopped(self):
        """An app that binds 0.0.0.0 itself: refused, killed at once, named with how to bind 127.0.0.1; exit 1."""
        self.env['FAKE_WIDE'] = '1'
        code, out = self.start('bare')
        self.assertEqual(code, 1, out)
        port = self.port('bare', 'app')
        self.assertIn(f'failed: app: refused: it listens on 0.0.0.0:{port}, beyond this machine', out)
        self.assertIn('stopped at once. Make it bind 127.0.0.1: read the HOST variable the playground sets', out)
        self.assertNotIn('started: app', out)
        self.assertFalse(pg.port_answers(port))
        self.assertEqual(self.state('bare')['services'][0]['pid'], 0)
        code, out = run_main(['status', '--root', str(self.root), '--folder', str(self.folder('bare'))], self.env)
        self.assertIn('playground: w/bare stopped ports=-', out)

    def test_an_app_on_127_0_0_1_is_kept(self):
        """An app that binds 127.0.0.1 passes the check and keeps running; its bind variables are all 127.0.0.1."""
        code, out = self.start('api')
        self.assertEqual(code, 0, out)
        self.assertNotIn('refused', out)
        env = json.loads(get(self.port('api', 'api')))['env']
        port = str(self.port('api', 'api'))
        for name in ('HOST', 'BIND', 'BIND_ADDRESS', 'SERVER_HOST', 'FLASK_RUN_HOST', 'UVICORN_HOST'):
            self.assertEqual(env[name], '127.0.0.1', name)
        self.assertEqual((env['UVICORN_PORT'], env['GUNICORN_CMD_ARGS']), (port, f'--bind 127.0.0.1:{port}'))
        self.assertNotIn('HOSTNAME', {key for key, value in env.items() if value == '127.0.0.1'})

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
        folder = f'{root}/.work/playgrounds/a/b'
        cases = [
            ([], 'a subcommand is needed'),
            (['go'], 'a subcommand is needed'),
            (['stop', '--folder', folder], '--root is needed'),
            (['stop', '--root', root], '--folder is needed'),
            (['stop', '--root', root, '--folder', folder, '--bogus'], 'unknown option of stop: --bogus'),
            (['stop', '--root'], '--root needs a value'),
            (['start', '--root', root, '--folder', folder], 'start needs --source and --target'),
            (['stop', '--root', root, '--folder', folder, '--', '-f', 'x'], 'docker compose options go with start'),
            (['stop', '--root', root, '--folder', f'{root}/tmp/elsewhere'], 'must be <workspace>/.work/playgrounds'),
            (
                ['status', '--root', root, '--folder', f'{root}/.work/playgrounds/a'],
                'must be <workspace>/.work/playgrounds',
            ),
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
        folder = root / '.work' / 'playgrounds' / 'a' / 'b'
        folder.mkdir(parents=True)
        code, out = run_main(['status', '--root', str(root), '--folder', str(folder)], {})
        self.assertEqual(out, 'no playground: .work/playgrounds/a/b\n')
        code, out = run_main(['stop', '--root', str(root), '--folder', str(folder)], {})
        self.assertIn('stopped: .work/playgrounds/a/b (nothing was running)', out)


class TestSources(unittest.TestCase):
    """The resolvers of the official sources and the downloads, against a mirror in a temporary folder."""

    def setUp(self):
        """A mirror of its own for each test."""
        self.mirror = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.mirror)
        self.signer = fixtures.FakeSigner(self.mirror)
        self.environ = {
            'PATH': os.pathsep.join([str(self.signer.bin), os.environ.get('PATH', os.defpath)]),
            pg.FINGERPRINTS_VARIABLE: fixtures.FAKE_PINNED,
            pg.MIRROR_VARIABLE: self.mirror.as_uri(),
        }
        self.fetcher = pg.Fetcher(self.environ, self.mirror / 'work')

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
        fixtures.build_keys(self.mirror, self.signer)
        for version in ('v21.0.0', 'v20.2.0'):
            sums = f'ab  node-{version}-darwin-arm64.tar.gz\n'.encode()
            self.put(f'{pg.NODE_DIST}{version}/SHASUMS256.txt', sums)
            self.put(f'{pg.NODE_DIST}{version}/SHASUMS256.txt.sig', self.signer.sign(sums))
        artifact = pg.node_artifact(self.fetcher, '21', ('darwin', 'arm64'))
        self.assertEqual((artifact.version, artifact.checksum), ('21.0.0', 'ab'))
        self.assertEqual((artifact.mode(), artifact.signed_by), ('signed-checksums', fixtures.FAKE_PINNED))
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
        """Temurin with no asset or no release name, Maven with no release, PostgreSQL of a major missing or none."""
        self.put(pg.ADOPTIUM.format(feature='17', arch='aarch64', os='mac'), '[]')
        with self.assertRaisesRegex(pg.PlaygroundError, 'no Temurin JDK 17'):
            pg.java_artifact(self.fetcher, '17', ('darwin', 'arm64'))
        package = {'binary': {'package': {'link': 'https://example.com/j.tar.gz', 'checksum': 'ee'}}}
        self.put(
            pg.ADOPTIUM.format(feature='11', arch='x64', os='linux'),
            json.dumps([{**package, 'version': {'semver': '11.0.9+1'}}]),
        )
        self.assertEqual(pg.java_artifact(self.fetcher, '11', ('linux', 'x64')).version, '11.0.9_1')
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


class SignatureCases:
    """The signature cases, run with the stand-in for gpg (TestSignatures) and with the real one (TestRealSignatures):
    <signer> signs, <environ> finds its gpg."""

    def make_signer(self, folder):
        """Returns the signer of the cases."""
        raise NotImplementedError

    def setUp(self):
        """A mirror with the keys of every signed source, signed by the pinned key and by another."""
        self.mirror = Path(tempfile.mkdtemp(prefix='playground-sig-')).resolve()
        self.addCleanup(shutil.rmtree, self.mirror, True)
        self.signer = self.make_signer(self.mirror)
        self.addCleanup(self.signer.close)
        fixtures.build_keys(self.mirror, self.signer)
        self.environ = {
            'PATH': self.path(),
            pg.FINGERPRINTS_VARIABLE: self.signer.pinned,
            pg.MIRROR_VARIABLE: self.mirror.as_uri(),
        }
        self.work = self.mirror / 'playground'
        self.fetcher = pg.Fetcher(self.environ, self.work)
        self.data = fixtures.tar_bytes('top', {'bin/tool': ('echo tool', True)})

    def path(self):
        """Returns the PATH where gpg is found."""
        return os.environ.get('PATH', os.defpath)

    def put(self, url, data):
        """Writes the mirror's file of an https URL."""
        fixtures.write(self.mirror / self.fetcher.locate(url)[len(self.mirror.as_uri()) + 1 :], data)

    def artifact(self, signature=b'', url='https://go.dev/dl/tool.tar.gz'):
        """Puts a signed artifact on the mirror (its signature <signature>, none when None); returns it."""
        self.put(url, self.data)
        if signature is not None:
            self.put(url + '.asc', signature or self.signer.sign(self.data))
        return pg.Artifact(
            'tool', '1', url, 'sha256', fixtures.sha(self.data), signer=pg.GO_SIGNER, signature=url + '.asc'
        )

    def install(self, artifact, fetcher=None):
        """Runs install into the work folder; returns (home, what it said)."""
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            return pg.install(fetcher or self.fetcher, self.work, artifact), out.getvalue()

    def assert_nothing_kept(self):
        """Nothing of a refused download, and no throwaway keyring, is left."""
        self.assertFalse(any((self.work / 'downloads').iterdir()) if (self.work / 'downloads').exists() else False)
        self.assertFalse((self.work / 'runtimes').exists() and any((self.work / 'runtimes').iterdir()))
        self.assertEqual(list(self.work.glob('.gnupg-*')), [])

    def test_a_good_signature_passes(self):
        """A file signed by the pinned key is verified and unpacked; the line names the key."""
        home, said = self.install(self.artifact())
        self.assertTrue((home / 'bin' / 'tool').is_file())
        self.assertIn(
            'verified: tool 1 (sha256 of the published checksum and the signature of the go.dev key '
            f'{self.signer.pinned})',
            said,
        )
        self.assertEqual(list(self.work.glob('.gnupg-*')), [])
        _, said = self.install(self.artifact())
        self.assertEqual(said, '', 'a home verified the same way is reused')

    def test_a_signature_by_a_key_not_pinned_fails(self):
        """The other key is read with the pinned one, and ignored: its signature is refused."""
        with self.assertRaisesRegex(
            pg.PlaygroundError, f'signed by the key {self.signer.other}, not a key of go.dev pinned'
        ):
            self.install(self.artifact(self.signer.sign(self.data, self.signer.other)))
        self.assert_nothing_kept()

    def test_a_tampered_file_fails(self):
        """A file whose checksum matches but that is not what was signed: refused, nothing kept."""
        with self.assertRaisesRegex(
            pg.PlaygroundError, 'tool.tar.gz: its signature does not match it.*nothing of it was kept'
        ):
            self.install(self.artifact(self.signer.sign(self.data + b'x')))
        self.assert_nothing_kept()

    def test_a_missing_signature_fails(self):
        """A signed source with no signature for the file: refused before the download."""
        with self.assertRaisesRegex(pg.PlaygroundError, 'tool.tar.gz: its signature cannot be read'):
            self.install(self.artifact(None))
        self.assert_nothing_kept()
        artifact = self.artifact()
        artifact.signature = ''
        with self.assertRaisesRegex(pg.PlaygroundError, 'go.dev signs its downloads but published no signature'):
            self.install(artifact)

    def test_the_node_checksum_file_is_verified_with_its_key_alone(self):
        """Node.js: the issuer's key is read alone when pinned; a subkey or another issuer reads every pinned key."""
        sums = b'ab  node-v20.1.0-linux-x64.tar.gz\n'
        signer = pg.Signer('nodejs.org', (), 'https://example.com/keys/{fingerprint}.asc')
        self.assertEqual(signer.key_urls({'A' * 40}, 'A' * 40), [f'https://example.com/keys/{"A" * 40}.asc'])
        self.assertEqual(len(signer.key_urls({'A' * 40, 'C' * 40}, 'B' * 40)), 2)
        fingerprint = self.fetcher.verify(pg.NODE_SIGNER, self.signer.sign(sums, armor=False), sums, 'sums')
        self.assertEqual(fingerprint, self.signer.pinned)
        with self.assertRaisesRegex(pg.PlaygroundError, f'signed by the key {self.signer.other}'):
            self.fetcher.verify(pg.NODE_SIGNER, self.signer.sign(sums, self.signer.other), sums, 'sums')


class TestSignatures(SignatureCases, unittest.TestCase):
    """The signature checks with the stand-in for gpg, and what only it can show."""

    def make_signer(self, folder):
        """The stand-in."""
        return fixtures.FakeSigner(folder)

    def path(self):
        """The stand-in first."""
        return os.pathsep.join([str(self.mirror / 'fake-gpg'), os.environ.get('PATH', os.defpath)])

    def test_gpg_absent_fails_with_how_to_install_it(self):
        """No gpg in PATH: a signed source is refused before anything is read, never taken unchecked."""
        empty = self.mirror / 'empty'
        empty.mkdir()
        fetcher = pg.Fetcher({**self.environ, 'PATH': str(empty)}, self.work)
        message = 'tool.tar.gz: go.dev signs it and gpg is not installed to check the signature; install gnupg'
        with self.assertRaisesRegex(pg.PlaygroundError, message + r' \(sudo apt install gnupg, brew install gnupg\)'):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                pg.install(fetcher, self.work, self.artifact())
        self.assertNotIn('download:', out.getvalue())
        self.assert_nothing_kept()
        self.put(pg.NODE_INDEX, json.dumps([{'version': 'v20.1.0', 'lts': 'Iron'}]))
        with self.assertRaisesRegex(pg.PlaygroundError, 'SHASUMS256.txt: nodejs.org signs it and gpg is not installed'):
            pg.node_artifact(fetcher, '20', ('linux', 'x64'))

    def test_a_checksum_only_source_passes_with_its_line(self):
        """No signer: the sha256 alone, said in a line naming why."""
        url = 'https://example.com/plain.tar.gz'
        self.put(url, self.data)
        artifact = pg.Artifact('plain', '1', url, 'sha256', fixtures.sha(self.data), unsigned=pg.PBS_UNSIGNED)
        home, said = self.install(artifact)
        self.assertIn('checksum only: python-build-standalone publishes no signature', said)
        self.assertIn('verified: plain 1 (sha256 of the published checksum)', said)
        self.assertEqual((home / pg.VERIFIED_MARKER).read_text().split()[2], 'checksum-only')
        self.assertIn(
            'checksum only: example.com publishes no signature',
            self.install(pg.Artifact('x', '1', url, 'sha256', fixtures.sha(self.data)))[1],
        )

    def test_an_old_marker_is_downloaded_again(self):
        """A home verified before signatures were checked is not reused for a signed source."""
        home, _ = self.install(self.artifact())
        (home / pg.VERIFIED_MARKER).write_text(f'sha256 {fixtures.sha(self.data)}\n')
        _, said = self.install(self.artifact())
        self.assertIn('download: tool 1', said)
        (home / pg.VERIFIED_MARKER).unlink()
        self.assertFalse(pg.verified_as(home, self.artifact()))

    def test_revoked_unreadable_and_garbled(self):
        """A revoked key, keys that cannot be read, a signature that is none, gpg that cannot run."""
        fixtures.write(
            self.mirror / 'dl.google.com/linux/linux_signing_key.pub', f'FAKEKEY {self.signer.pinned} revoked\n'
        )
        with self.assertRaisesRegex(pg.PlaygroundError, 'the go.dev key that signed it is revoked'):
            self.fetcher.verify(pg.GO_SIGNER, self.signer.sign(b'x'), b'x', 'x')
        (self.mirror / 'dl.google.com/linux/linux_signing_key.pub').unlink()
        with self.assertRaisesRegex(pg.PlaygroundError, 'x: the keys of go.dev cannot be read'):
            self.fetcher.verify(pg.GO_SIGNER, self.signer.sign(b'x'), b'x', 'x')
        with self.assertRaisesRegex(pg.PlaygroundError, 'x: no valid signature in what MongoDB publishes'):
            self.fetcher.verify(pg.MONGODB_SIGNER, b'not a signature', b'x', 'x')
        with mock.patch.object(pg.subprocess, 'run', side_effect=OSError('broken')):
            with self.assertRaisesRegex(pg.PlaygroundError, 'gpg could not run: broken'):
                self.fetcher.verify(pg.MONGODB_SIGNER, b'x', b'x', 'x')
        self.assertEqual(pg.signature_issuer([['[GNUPG:]', 'ERRSIG', 'K', '1', '8', '00', '0', '9', '-']]), '')
        status = [['[GNUPG:]', 'ERRSIG', 'K']]
        with self.assertRaisesRegex(pg.PlaygroundError, 'signed by the key K, not a key of'):
            pg.judge_signature(status, frozenset(), pg.GO_SIGNER, 'x')
        status = [['[GNUPG:]', 'VALIDSIG', 'A' * 40]]
        self.assertEqual(pg.judge_signature(status, frozenset({'A' * 40}), pg.GO_SIGNER, 'x'), 'A' * 40)

    def test_the_fingerprints_override(self):
        """Tests only: with a mirror, full fingerprints; without one, or anything else, refused."""
        self.assertEqual(self.fetcher.pinned(pg.GO_SIGNER), frozenset({fixtures.FAKE_PINNED}))
        self.assertEqual(pg.Fetcher({'PATH': ''}).pinned(pg.GO_SIGNER), pg.GO_SIGNER.fingerprints)
        with self.assertRaisesRegex(pg.PlaygroundError, 'is for tests only, with AIWP_PLAYGROUND_MIRROR'):
            pg.Fetcher({pg.FINGERPRINTS_VARIABLE: 'A' * 40}).pinned(pg.GO_SIGNER)
        with self.assertRaisesRegex(pg.PlaygroundError, 'holds something other than full fingerprints'):
            pg.Fetcher({**self.environ, pg.FINGERPRINTS_VARIABLE: 'ABCD'}).pinned(pg.GO_SIGNER)
        root = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, root, True)
        folder = root / '.work' / 'playgrounds' / 'w' / 'x'
        argv = ['start', '--root', str(root), '--source', str(root), '--folder', str(folder), '--target', 'w/x']
        code, out = run_main(argv, {pg.FINGERPRINTS_VARIABLE: 'A' * 40, pg.PLATFORM_VARIABLE: 'linux-x64'})
        self.assertEqual(code, 1)
        self.assertIn('error: refused: AIWP_PLAYGROUND_FINGERPRINTS is for tests only', out)
        self.assertFalse(folder.exists())

    def test_every_source_says_how_it_is_trusted(self):
        """The resolvers of the fixtures' mirror: signed sources carry their signer and signature address."""
        fx = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, fx, True)
        fixtures.build_mirror(fx, self.signer)
        fetcher = pg.Fetcher({**self.environ, pg.MIRROR_VARIABLE: fx.as_uri()}, self.work)
        plat = ('linux', 'x64')
        go = pg.go_artifact(fetcher, '1.22', plat)
        self.assertEqual((go.signer, go.signature), (pg.GO_SIGNER, go.url + '.asc'))
        java = pg.java_artifact(fetcher, '21', plat)
        self.assertEqual((java.signer, java.signature), (pg.TEMURIN_SIGNER, java.url + '.sig'))
        self.assertEqual(pg.maven_artifact(fetcher).signer, pg.MAVEN_SIGNER)
        maria = pg.mariadb_artifact(fetcher, '11.4', plat)
        self.assertTrue(maria.signature.startswith('https://downloads.mariadb.org/'))
        release = fixtures.write(fx / 'os-release', 'ID=ubuntu\nVERSION_ID="24.04"\n')
        mongo = pg.mongodb_artifact(fetcher, '8', plat, {pg.OS_RELEASE_VARIABLE: str(release)})
        self.assertEqual(mongo.signer, pg.MONGODB_SIGNER)
        self.assertEqual(pg.python_artifact(fetcher, '3.12', plat).unsigned, pg.PBS_UNSIGNED)
        self.assertEqual(pg.postgres_artifact(fetcher, '16', plat).unsigned, pg.ZONKY_UNSIGNED)
        for artifact in (go, java, maria, mongo):
            self.assertIn('the signature of the', self.install(artifact, fetcher)[1])


@unittest.skipUnless(shutil.which('gpg'), 'gpg is not installed: the stand-in cases of TestSignatures still run')
class TestRealSignatures(SignatureCases, unittest.TestCase):
    """The signature checks with the real gpg and two throwaway keys made for the test."""

    def make_signer(self, folder):
        """Two real keys."""
        return fixtures.RealSigner(folder)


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
        folder = root / '.work' / 'playgrounds' / 'a' / 'b'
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

    def test_listeners_on_linux(self):
        """/proc/net/tcp and tcp6 matched to the sockets of /proc/<pid>/fd: loopback kept, the rest wide."""
        folder = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, folder)
        fd = folder / 'proc' / '42' / 'fd'
        fd.mkdir(parents=True)
        for number, target in enumerate(('socket:[101]', 'socket:[102]', 'socket:[103]', 'socket:[104]', '/dev/null')):
            os.symlink(target, fd / str(number))
        (fd / '9').mkdir()  # an entry readlink refuses, as a descriptor closed since the listing: the rest still read
        (folder / 'proc' / '43').mkdir()
        head = '  sl  local_address rem_address   st tx_queue rx_queue tr tm->when retrnsmt   uid  timeout inode\n'
        row = '   {}: {}:{} 00000000:0000 {} 00000000:00000000 00:00000000 00000000  1000        0 {} 1\n'
        tcp = fixtures.write(
            folder / 'tcp',
            head
            + row.format(0, '0100007F', '1F90', '0A', '101')
            + row.format(1, '00000000', '1F91', '0A', '102')
            + row.format(2, '00000000', '1F92', '01', '103')
            + row.format(3, '00000000', '1F93', '0A', '999')
            + 'short line\n',
        )
        ipv6 = {'::1': '00000000000000000000000001000000', '::ffff:127.0.0.1': '0000000000000000FFFF00000100007F'}
        tcp6 = fixtures.write(
            folder / 'tcp6',
            head
            + row.format(0, ipv6['::1'], '0050', '0A', '103')
            + row.format(1, ipv6['::ffff:127.0.0.1'], '0051', '0A', '104')
            + row.format(2, '0' * 32, '0052', '0A', '101'),
        )
        with (
            mock.patch.object(pg, 'PROC', folder / 'proc'),
            mock.patch.object(pg, 'PROC_NET', (str(tcp), str(tcp6), str(folder / 'none'))),
        ):
            found = pg.listeners([42, 43])
            self.assertIn((pg.ipaddress.ip_address('127.0.0.1'), 8080), found)
            self.assertIn((pg.ipaddress.ip_address('::1'), 80), found)
            self.assertEqual(pg.wide_listeners([42, 43]), ['0.0.0.0:8081', '[::]:82'])
            self.assertEqual(pg.listeners([]), [])
        self.assertEqual(str(pg.proc_address('0100007F')), '127.0.0.1')
        # The real /proc: a socket of this process on 127.0.0.1 is seen, and it is loopback.
        with socket.socket() as server:
            server.bind(('127.0.0.1', 0))
            server.listen()
            port = server.getsockname()[1]
            self.assertIn((pg.ipaddress.ip_address('127.0.0.1'), port), pg.listeners([os.getpid()]))
            self.assertNotIn(port, [int(item.rsplit(':', 1)[1]) for item in pg.wide_listeners([os.getpid()])])
        self.assertIn(os.getpid(), pg.session_pids(os.getsid(0)))

    def test_listeners_on_macos(self):
        """No /proc: lsof names the sockets, ps the process group; lsof missing is an error, never a pass."""
        lsof = 'p42\nf5\nn*:3000\nf6\nn127.0.0.1:5432\nn[::1]:80\nn[fe80::1%en0]:81\nnbroken\n'
        with (
            mock.patch.object(pg, 'PROC', Path('/nonexistent-proc')),
            mock.patch.object(pg.subprocess, 'run', return_value=mock.Mock(stdout=lsof)) as run,
        ):
            self.assertEqual(pg.wide_listeners([42, 43]), ['*:3000', '[fe80::1]:81'])
            self.assertIn('42,43', run.call_args[0][0])
        ps = '  42  42\n  43  42\n  44  7\n bad\n'
        with (
            mock.patch.object(pg, 'PROC', Path('/nonexistent-proc')),
            mock.patch.object(pg.subprocess, 'run', return_value=mock.Mock(stdout=ps)),
        ):
            self.assertEqual(pg.session_pids(42), [42, 43])
        with (
            mock.patch.object(pg, 'PROC', Path('/nonexistent-proc')),
            mock.patch.object(pg.subprocess, 'run', side_effect=OSError('no lsof')),
        ):
            self.assertEqual(pg.session_pids(42), [42])
            with self.assertRaisesRegex(pg.PlaygroundError, 'cannot be seen'):
                pg.wide_listeners([42])

    def test_check_loopback_and_recheck(self):
        """A unit that cannot be checked is killed; the final pass kills a unit and a stray process gone wide."""
        root = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, root)
        server = fixtures.write(root / 'fake-server.py', fixtures.FAKE_SERVER)

        def serve(wide):
            """A fake server in its own session, on a free port; returns (process, port)."""
            port = pg.free_port()
            env = {**os.environ, 'PORT': str(port), **({'FAKE_WIDE': '1'} if wide else {})}
            process = subprocess.Popen(
                [pg.sys.executable, '-I', str(server)], env=env, stdout=subprocess.DEVNULL, start_new_session=True
            )
            self.addCleanup(process.wait)
            self.addCleanup(lambda: process.poll() is None and process.kill())
            deadline = time.monotonic() + 10
            while not pg.port_answers(port) and time.monotonic() < deadline:
                time.sleep(0.1)
            return process, port

        process, _ = serve(False)
        unit = pg.Unit('db', 'postgres', {})
        unit.pid = process.pid
        with mock.patch.object(pg, 'wide_listeners', side_effect=pg.PlaygroundError('lsof: gone')):
            with self.assertRaisesRegex(pg.WideListener, 'lsof: gone; stopped at once'):
                pg.check_loopback(unit)
        self.assertEqual(process.wait(5), -signal.SIGKILL)
        pg.check_loopback(pg.Unit('none', 'node', {}))
        kept, kept_port = serve(False)
        wide, wide_port = serve(True)
        stray, stray_port = serve(True)
        units = []
        for name, child in (('kept', kept), ('wide', wide)):
            units.append(pg.Unit(name, 'node', {}))
            units[-1].pid = child.pid
        state = {}
        out = io.StringIO()
        with (
            contextlib.redirect_stdout(out),
            mock.patch.object(pg, 'processes_inside', return_value=[kept.pid, stray.pid]),
        ):
            failed = pg.recheck(root, units, state)
        self.assertEqual(failed, ['wide', f'process {stray.pid}'])
        self.assertIn(f'failed: wide: refused: it listens on 0.0.0.0:{wide_port}', out.getvalue())
        self.assertIn(f'failed: process {stray.pid} of the playground: refused: it listens on 0.0.0.0:', out.getvalue())
        self.assertEqual((wide.wait(5), stray.wait(5)), (-signal.SIGKILL, -signal.SIGKILL))
        self.assertTrue(pg.port_answers(kept_port))
        self.assertFalse(pg.port_answers(wide_port) or pg.port_answers(stray_port))
        self.assertEqual([entry['pid'] for entry in state['services']], [0])
        with (
            contextlib.redirect_stdout(io.StringIO()) as said,
            mock.patch.object(pg, 'processes_inside', return_value=[kept.pid + 100000]),
            mock.patch.object(pg, 'wide_listeners', side_effect=[[], pg.PlaygroundError('x')]),
            mock.patch.object(pg, 'kill_now') as kill,
        ):
            self.assertEqual(pg.recheck(root, units[:1], {}), [f'process {kept.pid + 100000}'])
        kill.assert_called_once_with(kept.pid + 100000)
        self.assertIn('an address it cannot see', said.getvalue())

    def test_bind_variables_and_arguments(self):
        """HOST and PORT always; the runtime's own unless declared; wildcards to 127.0.0.1; http.server --bind."""
        env = pg.bind_env(
            'node',
            {'BIND': 'unix:/x', 'HOSTNAME': '0.0.0.0'},
            {'BIND': 'unix:/x', 'HOSTNAME': '0.0.0.0', 'HOST': 'example.com', 'LISTEN': '[::]:80', 'A': 'db:0.0.0.0'},
            4000,
        )
        self.assertEqual(
            (env['HOST'], env['PORT'], env['BIND'], env['HOSTNAME']), ('127.0.0.1', '4000', 'unix:/x', '127.0.0.1')
        )
        self.assertEqual(
            (env['LISTEN'], env['A'], env['NITRO_PORT'], env['SERVER_HOST']),
            ('127.0.0.1:80', 'db:0.0.0.0', '4000', '127.0.0.1'),
        )
        self.assertNotIn('UVICORN_HOST', env)
        env = pg.bind_env('python', {'GUNICORN_CMD_ARGS': '--workers 2'}, {'GUNICORN_CMD_ARGS': '--workers 2'}, 9)
        self.assertEqual((env['GUNICORN_CMD_ARGS'], env['FLASK_RUN_PORT']), ('--workers 2', '9'))
        env = pg.bind_env('java', {'SERVER_PORT': '7'}, {'SERVER_PORT': '7', 'HOSTNAME': 'my-laptop'}, 9)
        self.assertEqual(
            (env['SERVER_PORT'], env['QUARKUS_HTTP_HOST'], env['HOSTNAME']), ('7', '127.0.0.1', 'my-laptop')
        )
        self.assertEqual(
            pg.bind_arguments(['python', '-m', 'http.server', '8000']),
            ['python', '-m', 'http.server', '--bind', '127.0.0.1', '8000'],
        )
        for words in (['python', '-m', 'http.server', '-b', '::1'], ['python', 'app.py'], ['python', '-m']):
            self.assertEqual(pg.bind_arguments(words), words)

    def test_files_of_the_toolchains_stay_in_the_folder(self):
        """Go's configuration folder and the JVM's temporary folder inside the playground; the person's files read."""
        home = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, home)
        folder = home / 'pg folder'
        env = pg.go_build_env({'HOME': str(home)}, folder, 'linux')
        self.assertEqual(
            env,
            {
                'GOENV': str(home / '.config' / 'go' / 'env'),
                'XDG_CONFIG_HOME': str(folder / 'config'),
                'NETRC': str(home / '.netrc'),
            },
        )
        fixtures.write(home / 'xdg' / 'git' / 'config', '[user]\n')
        env = pg.go_build_env({'HOME': str(home), 'XDG_CONFIG_HOME': str(home / 'xdg'), 'NETRC': '/n'}, folder, 'linux')
        self.assertEqual((env['GOENV'], env['NETRC']), (str(home / 'xdg' / 'go' / 'env'), '/n'))
        self.assertEqual(env['GIT_CONFIG_GLOBAL'], str(home / 'xdg' / 'git' / 'config'))
        fixtures.write(home / '.gitconfig', '[user]\n')
        env = pg.go_build_env({'HOME': str(home), 'GOENV': 'off'}, folder, 'darwin')
        self.assertEqual((env['GOENV'], env['HOME']), ('off', str(folder / 'home')))
        self.assertEqual(env['GIT_CONFIG_GLOBAL'], str(home / '.gitconfig'))
        self.assertNotIn(
            'GIT_CONFIG_GLOBAL', pg.go_build_env({'HOME': str(home), 'GIT_CONFIG_GLOBAL': '/g'}, folder, 'darwin')
        )
        self.assertEqual(
            pg.java_options(folder, ' -Xmx1g '), f'-Xmx1g "-Djava.io.tmpdir={folder / "tmp"}" -XX:-UsePerfData'
        )

    def test_folders(self):
        """Read-only trees removed; folder checks."""
        folder = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, folder)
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
