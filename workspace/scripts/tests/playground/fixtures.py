"""Fixtures of the playground tests: a mirror of the official sources with fake runtimes, and fixture projects.

python3 -I fixtures.py <folder> [--real-gpg] writes, under <folder>:
  mirror/      the files the playground reads (AIWP_PLAYGROUND_MIRROR=file://<folder>/mirror): the indexes of
               nodejs.org, python-build-standalone, go.dev, Adoptium, Maven Central (Maven, the PostgreSQL binaries),
               downloads.mariadb.org and fastdl.mongodb.org, with archives of fake runtimes and their real checksums;
               the signatures the signed sources publish (Node.js SHASUMS256.txt.sig, Go .asc, Temurin .sig, Maven
               .asc, MariaDB's signature, MongoDB .sig) and their keys at the sources' key addresses, the pinned
               key's and another one's;
  fingerprints the fingerprint of the key that signs (AIWP_PLAYGROUND_FINGERPRINTS), then of the other key, which
               is never pinned;
  fake-gpg/gpg a stand-in for gpg (no OpenPGP: a signature names its key and the sha256 of what it signs), put
               first in PATH where gpg is missing (the coverage container) or by the tests that want it.
With --real-gpg the signatures are real: two throwaway ed25519 keys made by gpg --quick-gen-key with no passphrase in
<folder>/signer-gnupg (its agent stopped after), and the playground checks them with the real gpg.
  bin/docker   a fake docker: "compose ... config --format json" prints compose.json of the current folder, or fails
               with no compose file (AIWP_PLAYGROUND_DOCKER=<folder>/bin/docker);
  os-release   an Ubuntu 24.04 (AIWP_PLAYGROUND_OS_RELEASE);
  projects/    static, shop (Node.js, postgres, redis), api (Python, mariadb, mongo, mysql), tool (Go), svc (Java with
               Maven), spa (a site built by Node.js), bare (no compose file: the app alone), site (an nginx image with
               a bound site), gradle (Gradle with no wrapper).
Each fake runtime starts fake-server.py, which listens on 127.0.0.1 (every interface with FAKE_WIDE=1) on the port of
its arguments (-p, --port, --port=, :<port>) or of PORT, and answers GET with {argv, cwd, env} as JSON. Invented data
only (shop, example.com).
"""

import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path

PY = sys.executable

FAKE_SERVER = r"""import http.server, json, os, re, socketserver, sys
args = sys.argv[1:]
port = 0
for index, word in enumerate(args):
    if word in ('-p', '--port') and index + 1 < len(args):
        port = int(args[index + 1])
    elif word.startswith('--port='):
        port = int(word.split('=', 1)[1])
    elif re.fullmatch(r'(127\.0\.0\.1)?:\d+', word):
        port = int(word.rsplit(':', 1)[1])
port = port or int(os.environ.get('PORT', '0'))
class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        body = json.dumps({'argv': sys.argv, 'cwd': os.getcwd(), 'env': dict(os.environ)}).encode()
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(body)
    def log_message(self, *args):
        pass
class Server(socketserver.TCPServer):
    allow_reuse_address = True
host = '0.0.0.0' if os.environ.get('FAKE_WIDE') else '127.0.0.1'
print('fake server on', host, port, flush=True)
Server((host, port), Handler).serve_forever()
"""


def serve(name='fake-server.py'):
    """Returns a shell line that runs fake-server.py of the script's own folder with the script's arguments."""
    return f'exec {PY} -I "$(dirname "$0")/{name}" "$@"\n'


def sh(body):
    """Returns a POSIX shell script."""
    return '#!/bin/sh\n' + body


NODE = sh(serve())
NPM = sh(
    'case "$1" in\n'
    '  ci|install) mkdir -p node_modules && echo "$1 $npm_config_cache" > node_modules/.installed ;;\n'
    '  run) [ "$2" = build ] && mkdir -p dist && echo "<h1>built</h1>" > dist/index.html ;;\n'
    '  start) exec "$(dirname "$0")/node" start ;;\n'
    'esac\n'
)
PYTHON = sh(
    'here="$(dirname "$0")"\n'
    'if [ "$1" = -m ] && [ "$2" = venv ]; then\n'
    '  mkdir -p "$3/bin" && cp "$0" "$3/bin/python" && cp "$here/fake-server.py" "$3/bin/" && exit 0\n'
    'fi\n'
    'if [ "$1" = -m ] && [ "$2" = pip ]; then echo "$*" >> "$VIRTUAL_ENV/pip.log"; exit 0; fi\n' + serve()
)
INITDB = sh(
    'while [ $# -gt 0 ]; do [ "$1" = -D ] && data="$2"; echo "$1" >> "$TMPDIR/initdb.args"; shift; done\n'
    'mkdir -p "$data" && echo 16 > "$data/PG_VERSION"\n'
)
POSTGRES = sh(
    'if [ "$1" = --single ]; then cat >> "$3/single.sql"; exit 0; fi\n'
    '[ -z "$FAKE_POSTGRES_FAILS" ] || { echo "FATAL: could not start"; exit 3; }\n' + serve()
)
INSTALL_DB = sh('for a in "$@"; do case "$a" in --datadir=*) mkdir -p "${a#--datadir=}/mysql" ;; esac; done\n')
MARIADB_CLIENT = sh('cat >> users.sql\n')
GO = sh(
    'out=""; while [ $# -gt 0 ]; do [ "$1" = -o ] && out="$2"; last="$1"; shift; done\n'
    f'cp "$(dirname "$0")/fake-server.py" "$(dirname "$out")/" && printf \'#!/bin/sh\\n{serve()}\' > "$out"\n'
    'chmod 755 "$out"; echo "built $last" > "$out.package"\n'
    'printf "XDG_CONFIG_HOME=%s\\nGOENV=%s\\n" "$XDG_CONFIG_HOME" "$GOENV" > "$out.env"\n'
)
MVN = sh('mkdir -p target && echo jar > target/app-1.0.jar && echo jar > target/app-1.0-sources.jar\n')
MVNW = sh('mkdir -p target && echo jar > target/svc.jar\n')


def tar_bytes(top, files, mode='w:gz'):
    """Returns a tar archive of {relative path: (text, executable)} under the folder <top> ('' for none)."""
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode=mode) as bundle:
        for name, (text, executable) in sorted(files.items()):
            data = text.encode() if isinstance(text, str) else text
            info = tarfile.TarInfo(f'{top}/{name}' if top else name)
            info.size, info.mode = len(data), 0o755 if executable else 0o644
            bundle.addfile(info, io.BytesIO(data))
    return buffer.getvalue()


def write(path, data):
    """Writes text or bytes, making the folders."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, str):
        path.write_text(data, encoding='utf-8')
    else:
        path.write_bytes(data)
    return path


def sha(data, algorithm='sha256'):
    """Returns the hex digest of bytes."""
    return hashlib.new(algorithm, data).hexdigest()


def runtime(*names):
    """Returns the files of a fake runtime: each name an executable script, with fake-server.py beside them."""
    files = {name: (script, True) for name, script in names}
    folder = os.path.dirname(names[0][0])
    files[f'{folder}/fake-server.py'] = (FAKE_SERVER, False)
    return files


# The stand-in for gpg: --import keeps the "FAKEKEY <primary> [<subkey>] [revoked]" lines of a key file in
# $GNUPGHOME/fake-keys; --verify <signature> <data> answers in gpg's status lines for a "FAKESIG <key> <sha256>".
FAKE_GPG = r"""import hashlib, os, sys
home = os.environ['GNUPGHOME']
store = os.path.join(home, 'fake-keys')
argv = sys.argv[1:]
args = argv[min(argv.index(op) for op in ('--import', '--verify') if op in argv) :]
if args[0] == '--import':
    # A user ID that is not UTF-8, as gpg prints those of Apache's KEYS (a regression: it broke the decoding).
    sys.stderr.buffer.write(b'gpg: key 0000: "Ren\xe9 <rene@example.com>" imported\n')
    lines = [line for line in open(args[1], errors='replace').read().splitlines() if line.startswith('FAKEKEY ')]
    with open(store, 'a') as out:
        out.write(''.join(line + '\n' for line in lines))
    print('[GNUPG:] IMPORT_RES %d' % len(lines))
    sys.exit(0 if lines else 2)
words = open(args[1], errors='replace').read().split()
if len(words) != 3 or words[0] != 'FAKESIG':
    print('[GNUPG:] NODATA 1')
    sys.exit(2)
key, digest = words[1], words[2]
keys = [line.split()[1:] for line in open(store).read().splitlines()] if os.path.exists(store) else []
found = next((entry for entry in keys if key in entry[:2]), None)
if found is None:
    print('[GNUPG:] ERRSIG %s 22 8 00 0 9 %s' % (key[-16:], key))
    print('[GNUPG:] NO_PUBKEY %s' % key[-16:])
    sys.exit(2)
if hashlib.sha256(open(args[2], 'rb').read()).hexdigest() != digest:
    print('[GNUPG:] BADSIG %s fake' % key[-16:])
    sys.exit(1)
print('[GNUPG:] %s %s fake' % ('REVKEYSIG' if 'revoked' in found else 'GOODSIG', key[-16:]))
print('[GNUPG:] VALIDSIG %s 2026-01-01 0 0 4 0 22 8 00 %s' % (key, found[0]))
"""
FAKE_PINNED = 'A' * 40
FAKE_OTHER = 'B' * 40


class FakeSigner:
    """Signs with the stand-in for gpg: the pinned key FAKE_PINNED and another, FAKE_OTHER."""

    def __init__(self, folder):
        """Writes the stand-in gpg under <folder>/fake-gpg/."""
        self.pinned, self.other = FAKE_PINNED, FAKE_OTHER
        self.bin = folder / 'fake-gpg'
        write(self.bin / 'fake-gpg.py', FAKE_GPG)
        write(self.bin / 'gpg', sh(f'exec {PY} -I "$(dirname "$0")/fake-gpg.py" "$@"\n')).chmod(0o755)

    def sign(self, data, key=None, armor=True):
        """Returns a signature of <data> by <key> (the pinned one by default)."""
        return f'FAKESIG {key or self.pinned} {sha(data)}\n'.encode()

    def public(self, *keys):
        """Returns the key file of <keys> (both keys by default)."""
        return ''.join(f'FAKEKEY {key}\n' for key in keys or (self.pinned, self.other)).encode()

    def close(self):
        """Nothing to stop."""


class RealSigner:
    """Signs with the real gpg: two throwaway ed25519 keys with no passphrase in <folder>/signer-gnupg."""

    def __init__(self, folder):
        """Makes the two keys; the stand-in gpg is written too, for the tests that want it."""
        self.fake = FakeSigner(folder)
        self.bin = self.fake.bin
        self.home = folder / 'signer-gnupg'
        self.home.mkdir(parents=True, exist_ok=True)
        self.home.chmod(0o700)
        keys = []
        for name in ('pinned', 'other'):
            self.gpg(
                '--passphrase',
                '',
                '--quick-gen-key',
                f'Playground {name} <{name}@example.com>',
                'ed25519',
                'sign',
                'never',
            )
            listing = self.gpg('--with-colons', '--list-keys', f'{name}@example.com').stdout
            keys.append(next(line.split(':')[9] for line in listing.splitlines() if line.startswith('fpr:')))
        self.pinned, self.other = keys

    def gpg(self, *args, data=None):
        """Runs gpg on the signer's keyring; returns the completed process (output in bytes when <data> is given)."""
        env = {**os.environ, 'GNUPGHOME': str(self.home)}
        command = ['gpg', '--batch', '--yes', '--pinentry-mode', 'loopback', *args]
        return subprocess.run(command, input=data, capture_output=True, text=data is None, env=env, check=True)

    def sign(self, data, key=None, armor=True):
        """Returns a detached signature of <data> by <key> (the pinned one by default), armored or binary."""
        return self.gpg(
            '--local-user', key or self.pinned, '--detach-sign', *(['--armor'] if armor else []), '-o', '-', data=data
        ).stdout

    def public(self, *keys):
        """Returns the armored public keys of <keys> (both keys by default)."""
        return self.gpg('--armor', '--export', *(keys or (self.pinned, self.other)), data=b'').stdout

    def close(self):
        """Stops the agent of the signer's keyring."""
        subprocess.run(['gpgconf', '--kill', 'all'], env={**os.environ, 'GNUPGHOME': str(self.home)}, check=False)


def signer_of(folder, real):
    """Returns the signer of the fixtures: real gpg when asked and installed, else the stand-in."""
    if real and shutil.which('gpg'):
        return RealSigner(Path(folder))
    return FakeSigner(Path(folder))


KEY_ADDRESSES = (
    'dl.google.com/linux/linux_signing_key.pub',
    'keyserver.ubuntu.com/pks/lookup__op_get_search_0x3B04D753C9050D9A5D343F39843C48A565F8F04B',
    'downloads.apache.org/maven/KEYS',
    'mariadb.org/mariadb_release_signing_key.pgp',
    'pgp.mongodb.com/server-8.0.asc',
)
NODE_KEYS = 'raw.githubusercontent.com/nodejs/release-keys/main/keys/{}.asc'


def build_keys(mirror, signer):
    """Writes both keys at the key address of each signed source, and each key at its own for Node.js."""
    for address in KEY_ADDRESSES:
        write(mirror / address, signer.public())
    for key in (signer.pinned, signer.other):
        write(mirror / NODE_KEYS.format(key), signer.public(key))


def build_mirror(mirror, signer):
    """Writes the mirror of the official sources with fake runtimes, signed by <signer>; returns {name: archive
    path}."""
    archives = {}
    build_keys(mirror, signer)

    node = tar_bytes('node-v20.18.0-linux-x64', runtime(('bin/node', NODE), ('bin/npm', NPM)))
    archives['node'] = write(mirror / 'nodejs.org/dist/v20.18.0/node-v20.18.0-linux-x64.tar.gz', node)
    sums = f'{sha(node)}  node-v20.18.0-linux-x64.tar.gz\n'.encode()
    write(mirror / 'nodejs.org/dist/v20.18.0/SHASUMS256.txt', sums)
    write(mirror / 'nodejs.org/dist/v20.18.0/SHASUMS256.txt.sig', signer.sign(sums, armor=False))
    index = [
        {'version': 'v23.0.0-rc.1', 'lts': False},
        {'version': 'v22.1.0', 'lts': False},
        {'version': 'v20.18.0', 'lts': 'Iron'},
    ]
    write(mirror / 'nodejs.org/dist/index.json', json.dumps(index))

    prefix = 'https://github.com/astral-sh/python-build-standalone/releases/download/20261124'
    latest = {'version': 1, 'tag': '20261124', 'asset_url_prefix': prefix}
    write(
        mirror / 'raw.githubusercontent.com/astral-sh/python-build-standalone/latest-release/latest-release.json',
        json.dumps(latest),
    )
    python = tar_bytes('python', runtime(('bin/python3', PYTHON)))
    name = 'cpython-3.12.16+20261124-x86_64-unknown-linux-gnu-install_only.tar.gz'
    base = mirror / 'github.com/astral-sh/python-build-standalone/releases/download/20261124'
    archives['python'] = write(base / name, python)
    sums = f'{sha(python)}  {name}\n{sha(b"x")}  cpython-3.12.3+20261124-x86_64-unknown-linux-gnu-install_only.tar.gz\n'
    sums += f'{sha(b"y")}  cpython-3.13.1+20261124-x86_64-unknown-linux-gnu-install_only.tar.gz\n'
    write(base / 'SHA256SUMS', sums)

    go = tar_bytes('go', runtime(('bin/go', GO)))
    archives['go'] = write(mirror / 'go.dev/dl/go1.22.5.linux-amd64.tar.gz', go)
    write(mirror / 'go.dev/dl/go1.22.5.linux-amd64.tar.gz.asc', signer.sign(go))
    files = [
        {
            'filename': 'go1.22.5.linux-amd64.tar.gz',
            'os': 'linux',
            'arch': 'amd64',
            'kind': 'archive',
            'sha256': sha(go),
        }
    ]
    releases = [
        {'version': 'go1.23.0', 'stable': True, 'files': []},
        {'version': 'go1.22.5', 'stable': True, 'files': files},
    ]
    write(mirror / 'go.dev/dl/index__mode_json_include_all', json.dumps(releases))

    jdk = tar_bytes('jdk-21.0.5+11', runtime(('bin/java', sh(serve()))))
    link = 'https://github.com/adoptium/temurin21-binaries/releases/download/jdk-21.0.5/OpenJDK21U-jdk_x64_linux.tar.gz'
    archives['java'] = write(mirror / link[len('https://') :], jdk)
    write(mirror / (link[len('https://') :] + '.sig'), signer.sign(jdk, armor=False))
    package = {
        'link': link,
        'checksum': sha(jdk),
        'name': 'OpenJDK21U-jdk_x64_linux.tar.gz',
        'signature_link': link + '.sig',
    }
    asset = [
        {
            'binary': {'package': package},
            'release_name': 'jdk-21.0.5.1+11',
            'version': {'semver': '21.0.5+100000011.0.LTS'},
        }
    ]
    write(
        mirror
        / 'api.adoptium.net/v3/assets/latest/21/hotspot__architecture_x64_image_type_jdk_os_linux_vendor_eclipse',
        json.dumps(asset),
    )

    maven_base = mirror / 'repo1.maven.org/maven2/org/apache/maven/apache-maven'
    write(
        maven_base / 'maven-metadata.xml',
        '<versions><version>3.8.8</version><version>3.9.9</version><version>4.0.0-rc-2</version></versions>',
    )
    maven = tar_bytes('apache-maven-3.9.9', {'bin/mvn': (MVN, True)})
    archives['maven'] = write(maven_base / '3.9.9/apache-maven-3.9.9-bin.tar.gz', maven)
    write(maven_base / '3.9.9/apache-maven-3.9.9-bin.tar.gz.sha512', sha(maven, 'sha512') + '\n')
    write(maven_base / '3.9.9/apache-maven-3.9.9-bin.tar.gz.asc', signer.sign(maven))

    zonky = mirror / 'repo1.maven.org/maven2/io/zonky/test/postgres/embedded-postgres-binaries-linux-amd64'
    write(
        zonky / 'maven-metadata.xml',
        '<versions><version>16.4.0</version><version>16.10.0</version><version>17.2.0</version></versions>',
    )
    for version in ('16.10.0', '17.2.0'):
        inner = tar_bytes(
            '', {**runtime(('bin/postgres', POSTGRES), ('bin/initdb', INITDB)), 'lib/.keep': ('', False)}, 'w:xz'
        )
        jar = io.BytesIO()
        with zipfile.ZipFile(jar, 'w') as bundle:
            bundle.writestr('META-INF/MANIFEST.MF', 'Manifest-Version: 1.0\n')
            bundle.writestr('postgres-linux-x86_64.txz', inner)
        data = jar.getvalue()
        name = f'embedded-postgres-binaries-linux-amd64-{version}.jar'
        archives[f'postgres-{version}'] = write(zonky / version / name, data)
        write(zonky / version / (name + '.sha256'), sha(data))

    mariadb = tar_bytes(
        'mariadb-11.4.4-linux-systemd-x86_64',
        {
            **runtime(('bin/mariadbd', sh(serve())), ('bin/mariadb', MARIADB_CLIENT)),
            'scripts/mariadb-install-db': (INSTALL_DB, True),
        },
    )
    path = 'downloads.mariadb.org/rest-api/mariadb/11.4.4/mariadb-11.4.4-linux-systemd-x86_64.tar.gz'
    archives['mariadb'] = write(mirror / path, mariadb)
    # The real address is <file>/signature/; a file of the mirror cannot also be a folder.
    signature = 'downloads.mariadb.org/rest-api/mariadb/11.4.4/signature/mariadb-11.4.4-linux-systemd-x86_64.asc'
    write(mirror / signature, signer.sign(mariadb))
    api = {
        'releases': {
            '11.4.4': {
                'files': [
                    {
                        'file_name': 'mariadb-11.4.4-linux-x86_64.tar.gz',
                        'file_download_url': 'http://downloads.mariadb.org/x',
                        'checksum': {'sha256sum': 'no'},
                    },
                    {
                        'file_name': 'mariadb-11.4.4-linux-systemd-x86_64.tar.gz',
                        'file_download_url': 'http://' + path,
                        'checksum': {'sha256sum': sha(mariadb)},
                        'signature_url': 'http://' + signature,
                    },
                    {'file_name': 'mariadb-11.4.4.tar.gz', 'file_download_url': 'http://downloads.mariadb.org/y'},
                ]
            }
        }
    }
    write(mirror / 'downloads.mariadb.org/rest-api/mariadb/11.4/latest/index', json.dumps(api))

    mongo = tar_bytes('mongodb-linux-x86_64-ubuntu2404-8.0.38', runtime(('bin/mongod', sh(serve()))))
    path = 'fastdl.mongodb.org/linux/mongodb-linux-x86_64-ubuntu2404-8.0.38.tgz'
    archives['mongodb'] = write(mirror / path, mongo)
    write(mirror / (path + '.sig'), signer.sign(mongo))
    write(mirror / (path + '.sha256'), f'{sha(mongo)}  mongodb-linux-x86_64-ubuntu2404-8.0.38.tgz\n')
    return archives


def project(folder, files, compose=None):
    """Writes a fixture project; compose holds its services as docker compose config prints them (contexts made
    absolute)."""
    for name, text in files.items():
        write(folder / name, text)
    if compose is not None:
        for service in compose.values():
            if 'build' in service:
                service['build']['context'] = str(folder / service['build']['context'])
            for volume in service.get('volumes', []):
                volume['source'] = str(folder / volume['source'])
        write(folder / 'compose.json', json.dumps({'name': folder.name, 'services': compose}))


def build_projects(projects):
    """Writes the fixture projects."""
    project(
        projects / 'static',
        {
            'Dockerfile': 'FROM nginx:1.27-alpine\nCOPY site /usr/share/nginx/html\n',
            'site/index.html': '<h1>static</h1>\n',
        },
        {'web': {'build': {'context': '.', 'dockerfile': 'Dockerfile'}, 'ports': [{'target': 80}]}},
    )
    project(
        projects / 'shop',
        {
            'Dockerfile': '# the shop\nFROM node:20-alpine\nWORKDIR /app\nCOPY . .\nRUN npm ci\n'
            'ENV NODE_ENV=production \\\n    PATH=/nowhere\nEXPOSE 3000\nCMD ["node", "/app/server.js"]\n',
            'package.json': '{"name": "shop", "main": "server.js"}\n',
            'package-lock.json': '{}\n',
            'server.js': '// the shop\n',
            'node_modules/stale.txt': 'never copied\n',
        },
        {
            'web': {
                'build': {'context': '.', 'dockerfile': 'Dockerfile'},
                'ports': [{'target': 3000, 'published': '3000'}],
                'depends_on': {'db': {'condition': 'service_started'}},
                'environment': {
                    'DATABASE_URL': 'postgres://shop:secret@db:5432/shop',
                    'DB_HOST': 'db',
                    'DB_PORT': '5432',
                    'REDIS_URL': 'redis://cache:6379',
                    'HOME_PAGE': 'https://example.com/db',
                },
            },
            'db': {
                'image': 'postgres:16-alpine',
                'environment': {'POSTGRES_USER': 'shop', 'POSTGRES_PASSWORD': 'secret', 'POSTGRES_DB': 'shop'},
                'volumes': [{'type': 'bind', 'source': 'initdb', 'target': '/docker-entrypoint-initdb.d'}],
            },
            'cache': {'image': 'redis:7'},
        },
    )
    project(
        projects / 'api',
        {
            'Dockerfile': 'FROM python:3.12-slim\nWORKDIR /srv\nCOPY . .\nRUN pip install -r requirements.txt\n'
            'CMD ["python", "/srv/main.py", "--port", "8000"]\n',
            'requirements.txt': 'fastapi\n',
            'main.py': '# api\n',
        },
        {
            'api': {
                'build': {'context': '.', 'dockerfile': 'Dockerfile'},
                'expose': ['8000'],
                'environment': {'MONGO_URL': 'mongodb://mongo:27017', 'SQL_URL': 'mysql://maria:3306/api'},
            },
            'maria': {
                'image': 'mariadb:11.4',
                'environment': {
                    'MARIADB_ROOT_PASSWORD': "r'oot",
                    'MARIADB_DATABASE': 'api',
                    'MARIADB_USER': 'api',
                    'MARIADB_PASSWORD': 'pw',
                },
            },
            'mongo': {'image': 'mongo:8', 'environment': {'MONGO_INITDB_ROOT_USERNAME': 'root'}},
            'legacy': {'image': 'mysql:8.4'},
        },
    )
    project(
        projects / 'tool',
        {
            'Dockerfile': 'FROM golang:1.22 AS build\nWORKDIR /src\nCOPY . .\nRUN go build -o /out/app ./cmd/app\n'
            'FROM gcr.io/distroless/static\nCOPY --from=build /out/app /app\nEXPOSE 8080\n'
            'ENTRYPOINT ["/app", "--listen", ":8080"]\n',
            'go.mod': 'module example.com/tool\n',
            'cmd/app/main.go': 'package main\n',
        },
        {'tool': {'build': {'context': '.', 'dockerfile': 'Dockerfile'}}},
    )
    project(
        projects / 'svc',
        {
            'Dockerfile': 'FROM maven:3.9-eclipse-temurin-21 AS build\nWORKDIR /b\nCOPY . .\nRUN mvn package\n'
            'FROM eclipse-temurin:21-jre\nCOPY --from=build /b/target/app.jar /app/app.jar\n'
            'CMD ["java", "-jar", "/app/app.jar"]\n',
            'pom.xml': '<project/>\n',
        },
        {'svc': {'build': {'context': '.', 'dockerfile': 'Dockerfile'}, 'ports': [{'target': 8080}]}},
    )
    project(
        projects / 'spa',
        {
            'Dockerfile': 'FROM node:20 AS build\nWORKDIR /app\nCOPY . .\nRUN npm ci && npm run build\n'
            'FROM nginx:alpine\nCOPY --from=build /app/dist /usr/share/nginx/html\n',
            'package.json': '{"name": "spa", "scripts": {"build": "vite build"}}\n',
        },
        {'spa': {'build': {'context': '.', 'dockerfile': 'Dockerfile'}}},
    )
    project(
        projects / 'bare',
        {'package.json': '{"name": "bare", "scripts": {"start": "node index.js"}}\n', 'index.js': '// bare\n'},
    )
    project(
        projects / 'site',
        {'public/index.html': '<h1>site</h1>\n'},
        {
            'site': {
                'image': 'nginx:1.27',
                'volumes': [{'type': 'bind', 'source': 'public', 'target': '/usr/share/nginx/html'}],
            }
        },
    )
    project(
        projects / 'gradle',
        {'build.gradle': '// gradle\n', 'Dockerfile': 'FROM gradle:8-jdk21\n'},
        {'gradle': {'build': {'context': '.', 'dockerfile': 'Dockerfile'}}},
    )


DOCKER = """#!/bin/sh
echo "docker $*" >> "${FAKE_DOCKER_LOG:-/dev/null}"
[ -f compose.json ] || { echo "no configuration file provided: not found" >&2; exit 1; }
exec cat compose.json
"""


def build(folder, real_gpg=False):
    """Writes the mirror, the fake docker, the os-release and the projects under <folder>; returns {name: archive
    path}, the signer's fingerprints under 'fingerprints'."""
    folder = Path(folder)
    signer = signer_of(folder, real_gpg)
    try:
        archives = build_mirror(folder / 'mirror', signer)
    finally:
        signer.close()
    archives['fingerprints'] = (signer.pinned, signer.other)
    write(folder / 'fingerprints', f'{signer.pinned}\n{signer.other}\n')
    write(folder / 'bin/docker', DOCKER).chmod(0o755)
    write(folder / 'os-release', 'NAME="Ubuntu"\nID=ubuntu\nVERSION_ID="24.04"\n')
    build_projects(folder / 'projects')
    return archives


if __name__ == '__main__':
    build(sys.argv[1], '--real-gpg' in sys.argv[2:])
