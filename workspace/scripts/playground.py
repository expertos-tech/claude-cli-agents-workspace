"""The playground: a project run without Docker, the option 2 of box C (scripts/aiwp-cmds.sh playground).

While Docker cannot publish (the network check fails), the project's app runs directly on this machine, on a free
port of 127.0.0.1, from a temporary folder .work/playgrounds/<work>/<clone>/ (a task copy) or
.work/playgrounds/final/<repo>/ (the final stack, from projects/<repo> as it is checked out), kept out of tmp/ so that
deleting tmp/ never takes a running playground down. Its runtimes and services (a database, for example) are portable
versions downloaded into that folder from their official sources over https, each verified against its published
checksum and, where its source signs it, against its OpenPGP signature before anything of it is unpacked or run (a
mismatch, a bad or missing signature is refused and nothing of the file is kept); its dependencies are installed there
too
(npm, pip, Go, Maven and Gradle caches, TMPDIR, XDG_CACHE_HOME, the JVM's java.io.tmpdir and the Go toolchain's
configuration folder all point inside the folder; the JVM writes no hsperfdata file). Nothing is installed on the
machine. The app loses Docker's isolation: it sees the machine's network.

Signatures: the trust anchor is the fingerprints of each source's signing keys, pinned in this file; the keys are read
at run time from the source's own address into a throwaway keyring (<playground>/.gnupg-*, removed after; never
~/.gnupg) and gpg --verify must report a valid signature by a pinned key (a key read there that is not pinned signs
nothing). Signed: Node.js (SHASUMS256.txt.sig, the checksum file its sha256 then comes from), Go (<file>.asc),
the Temurin JDK (<file>.sig), Maven (<file>.asc), MariaDB (its signature of the REST API), MongoDB (<file>.sig).
Checksum only, said in a line "checksum only: ...": python-build-standalone (it publishes no signature) and the
PostgreSQL binaries of io.zonky.test.postgres (their .asc is made with a subkey bound for encryption only and expired,
which OpenPGP cannot accept as a signature). A signed source needs gpg (gnupg): without it that runtime or service
fails with how to install it, never with the signature skipped.

Usage: python3 -I playground.py start --root <workspace> --source <folder> --folder <playground> --target <label>
                                      [-- <docker compose options>...]
       python3 -I playground.py stop --root <workspace> --folder <playground> [--delete]
       python3 -I playground.py status --root <workspace> [--folder <playground>] [--detail]
       python3 -I playground.py --help

start   Reads the services of the project: docker compose config --format json in <source> (the docker CLI answers
        even while Docker cannot publish), else the project files alone (one service, the app). Per service:
          a build (an app)  the copy of its build context in <playground>/app/<service>/; the runtime from the
                            Dockerfile's FROM (every stage) and the project files: Node.js (package.json; npm ci or
                            npm install, npm run build when the Dockerfile runs it), Python (requirements.txt,
                            pyproject.toml; a venv of the portable Python), Go (go.mod; go build), Java (pom.xml,
                            build.gradle; the Temurin JDK, the project's mvnw or gradlew, else portable Maven; Gradle
                            with no wrapper is left out), and static files served by an nginx or httpd image (the
                            folder its COPY puts in the web root, built by a Node.js stage first when it comes from
                            one), served by this machine's python3 -m http.server. The command: compose's command and
                            entrypoint, else the Dockerfile's ENTRYPOINT and CMD, when they run that runtime, with
                            the container's paths and port rewritten; else the usual start (npm start, node
                            <main>, python manage.py runserver, python app.py, the built binary, java -jar <jar>).
          postgres          the PostgreSQL binaries of io.zonky.test.postgres on Maven Central (initdb with
                            POSTGRES_USER, POSTGRES_PASSWORD and POSTGRES_DB);
          mariadb           the MariaDB tarball of downloads.mariadb.org, Linux only (MARIADB_* or MYSQL_* users and
                            database created);
          mongo             the MongoDB tarball of fastdl.mongodb.org (Ubuntu 22.04 and 24.04, Debian 12, macOS),
                            without authentication;
          nginx, httpd      with a bind on the web root: those files, served as above;
          anything else     left out and named (mysql, redis, rabbitmq...: no official portable build to verify).
        Versions follow the image tags (node:20 -> the newest Node.js 20; postgres:16 -> PostgreSQL 16), else the
        current default. The environment of each app is compose's (env files included) with the host name of each
        service started rewritten to 127.0.0.1 and its port to the playground's (DATABASE_URL, DB_HOST, DB_PORT...).
        Each app is told to listen on 127.0.0.1: PORT and HOST always; BIND, BIND_ADDRESS, BIND_HOST,
        LISTEN_ADDRESS, SERVER_HOST, APP_HOST and its runtime's own (Node.js HOSTNAME, NITRO_HOST, NITRO_PORT; Python
        FLASK_RUN_HOST, FLASK_RUN_PORT, UVICORN_HOST, UVICORN_PORT, GUNICORN_CMD_ARGS=--bind; Java SERVER_ADDRESS,
        SERVER_PORT, QUARKUS_HTTP_HOST, QUARKUS_HTTP_PORT, MICRONAUT_SERVER_HOST, MICRONAUT_SERVER_PORT) unless
        the app's environment sets them; any variable holding 0.0.0.0 or :: (with or without a port) and any
        0.0.0.0 or :: of the start command get 127.0.0.1; python -m http.server gets --bind 127.0.0.1. Services
        start first, then the apps in the order of depends_on; each is waited for on its port. Then the TCP sockets
        each process of the playground listens on are checked (Linux /proc/net/tcp and tcp6 matched to the
        processes' sockets; macOS lsof): a socket on anything but 127.0.0.0/8 or ::1 stops that service at once
        (SIGKILL) and fails it, naming the address and how to make it bind 127.0.0.1; the check runs again once
        everything started. Each process runs in its own process group, its log in <playground>/logs/, its pid in
        <playground>/playground.json. Running again restarts it; downloads already verified are kept. Prints
        "started: <service> <runtime> <address>", "left out: <service> (<image>): <why>", "failed: <service>:
        <why>". Exit 0 when every service started or was left out by design, 1 when one failed (the others keep
        running; stop them with stop).
stop    Stops every process of the playground: SIGTERM to each process group, SIGKILL after 15 s, then any process
        still running from inside the folder. The folder stays (its logs); --delete removes it (close and the
        gate's merge do this through aiwp-cmds.sh).
status  "playground: <label> running|partial|stopped ports=<service>:<port>,..." for the folder given, else for every
        playground of <workspace>/.work/playgrounds/; --detail adds the address of each service and what was left out.

The folder must be <workspace>/.work/playgrounds/<a>/<b>/; any other path is refused.
Environment, tests only: AIWP_PLAYGROUND_MIRROR (a base URL; https://<host>/<path> is read from
<mirror>/<host>/<path>, a path ending in / as .../index, a query as __<query with each other character as _>),
AIWP_PLAYGROUND_DOCKER (the docker executable; "none": no docker),
AIWP_PLAYGROUND_PLATFORM (<linux|darwin>-<x64|arm64>),
AIWP_PLAYGROUND_OS_RELEASE (the os-release file), AIWP_PLAYGROUND_WAIT (seconds to wait for a port, default 120),
AIWP_PLAYGROUND_FINGERPRINTS (comma-separated fingerprints of throwaway keys that replace the pinned ones of every
signed source; honored only with AIWP_PLAYGROUND_MIRROR, refused without it).
Exit: 0 ok; 1 failed or refused; 2 usage error.
"""

import hashlib
import ipaddress
import json
import os
import platform
import re
import shlex
import shutil
import signal
import socket
import stat
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

EXIT_OK = 0
EXIT_FAILED = 1
EXIT_USAGE = 2
LOOPBACK = '127.0.0.1'
STATE_FILE = 'playground.json'
MIRROR_VARIABLE = 'AIWP_PLAYGROUND_MIRROR'
DOCKER_VARIABLE = 'AIWP_PLAYGROUND_DOCKER'
PLATFORM_VARIABLE = 'AIWP_PLAYGROUND_PLATFORM'
OS_RELEASE_VARIABLE = 'AIWP_PLAYGROUND_OS_RELEASE'
WAIT_VARIABLE = 'AIWP_PLAYGROUND_WAIT'
FINGERPRINTS_VARIABLE = 'AIWP_PLAYGROUND_FINGERPRINTS'
DEFAULT_WAIT = 120
STOP_GRACE = 15
READ_TIMEOUT = 60
STEP_TIMEOUT = 1800
COMPOSE_TIMEOUT = 30
VERIFIED_MARKER = '.aiwp-verified'
PROC_NET = ('/proc/net/tcp', '/proc/net/tcp6')
PROC = Path('/proc')
# What is never copied from a build context into the playground: the repository and dependencies installed elsewhere.
COPY_IGNORE = ('.git', 'node_modules', '.venv', 'venv', '__pycache__')

# Official sources. Each download is verified against the checksum the same source publishes.
NODE_INDEX = 'https://nodejs.org/dist/index.json'
NODE_DIST = 'https://nodejs.org/dist/'
PBS_LATEST = 'https://raw.githubusercontent.com/astral-sh/python-build-standalone/latest-release/latest-release.json'
PBS_PREFIX = 'https://github.com/astral-sh/python-build-standalone/releases/download/'
GO_INDEX = 'https://go.dev/dl/?mode=json&include=all'
GO_DL = 'https://go.dev/dl/'
ADOPTIUM = 'https://api.adoptium.net/v3/assets/latest/{feature}/hotspot?architecture={arch}&image_type=jdk&os={os}&vendor=eclipse'
MAVEN_BASE = 'https://repo1.maven.org/maven2/org/apache/maven/apache-maven/'
ZONKY_BASE = 'https://repo1.maven.org/maven2/io/zonky/test/postgres/embedded-postgres-binaries-{}/'
MARIADB_API = 'https://downloads.mariadb.org/rest-api/mariadb/{}/latest/'
MONGODB_DL = 'https://fastdl.mongodb.org/'
MONGODB_VERSION = '8.0.38'
GPG_INSTALL = 'install gnupg (sudo apt install gnupg, brew install gnupg) and run again'


class Signer:
    """A source that signs what it publishes: the fingerprints of its keys, pinned here (the trust anchor), and where
    its public keys are read at run time (one address, or one per key with {fingerprint} in it)."""

    def __init__(self, source, fingerprints, keys):
        """Keeps the fields; the fingerprints are full, upper-case, of primary keys."""
        self.source, self.fingerprints, self.keys = source, frozenset(fingerprints), keys

    def key_urls(self, pinned, issuer):
        """Returns the addresses of the keys to read: the one address, or, per key, the key of the issuer of the
        signature when it is pinned, else every pinned key (a signature made by a subkey names the subkey)."""
        if '{fingerprint}' not in self.keys:
            return [self.keys]
        chosen = [issuer] if issuer in pinned else sorted(pinned)
        return [self.keys.format(fingerprint=fingerprint) for fingerprint in chosen]


# The signing keys of each signed source. Every fingerprint below was checked against a real signature of its source
# (gpg --verify: VALIDSIG with that primary key). Node.js: the release keys of https://github.com/nodejs/release-keys
# (README.md, active and retired) that signed a release; 655F3B5C1FB3FA8D1A0CA6BDE4A7D232B936D2FD, listed there as
# active, is left out until a release signed by it is seen.
NODE_SIGNER = Signer(
    'nodejs.org',
    (
        '5BE8A3F6C8A5C01D106C0AD820B1A390B168D356',
        'DD792F5973C6DE52C432CBDAC77ABFA00DDBF2B7',
        'CC68F5A3106FF448322E48ED27F5E38D5B0A215F',
        '890C08DB8579162FEE0DF9DB8BEAB4DFCF555EF4',
        'C82FA3AE1CBEDC6BE46B9360C43CEC45C17AB93C',
        '108F52B48DB57BB0CC439B2997B01419BD92F80A',
        'A363A499291CBBC940DD62E41F10027AF002F8B0',
        'C0D6248439F1D5604AAFFB4021D900FFDB233756',
        '8FCCA13FEF1D0C2E91008E09770F7A9A5AE15600',
        'B9E2F5981AA6E0CD28160D9FF13993A75599653C',
        'A48C2BEE680E841632CD4E44F07496B3EB3C1762',
        'C4F0DFFF4E8C1A8236409D08E73BC641CC11F4C8',
        '4ED778F539E3634C779C87C6D7062848A1AB005C',
        'B9AE9905FFD7803F25714661B63B535A4C206CA9',
    ),
    'https://raw.githubusercontent.com/nodejs/release-keys/main/keys/{fingerprint}.asc',
)
# Go: go.dev/dl/<file>.asc is signed by Google's Linux package signing key, listed on
# https://www.google.com/linuxrepositories/ (EB4C 1BFD 4F04 2F6D DDCC EC91 7721 F63B D38B 4796).
GO_SIGNER = Signer(
    'go.dev', ('EB4C1BFD4F042F6DDDCCEC917721F63BD38B4796',), 'https://dl.google.com/linux/linux_signing_key.pub'
)
# Temurin: the Adoptium key of https://adoptium.net/news/2022/07/gpg-signed-releases/, read from the Ubuntu key server
# that page names.
TEMURIN_SIGNER = Signer(
    'Adoptium',
    ('3B04D753C9050D9A5D343F39843C48A565F8F04B',),
    'https://keyserver.ubuntu.com/pks/lookup?op=get&search=0x3B04D753C9050D9A5D343F39843C48A565F8F04B',
)
# Maven: the release managers of Maven 3.9 and 3.10 in https://downloads.apache.org/maven/KEYS.
MAVEN_SIGNER = Signer(
    'Apache Maven',
    (
        '88BE34F94BDB2B5357044E2E3A387D43964143E3',
        '84789D24DF77A32433CE1F079EB80E92EB2135B1',
        '29BEA2A645F2D6CED7FB12E02B172E3E156466E8',
    ),
    'https://downloads.apache.org/maven/KEYS',
)
# MariaDB: the MariaDB Signing Key of https://mariadb.com/kb/en/gpg/.
MARIADB_SIGNER = Signer(
    'MariaDB',
    ('177F4010FE56CA3336300305F1656F24C74CD1D8',),
    'https://mariadb.org/mariadb_release_signing_key.pgp',
)
# MongoDB: the release key of its series, https://www.mongodb.com/docs/v8.0/tutorial/verify-mongodb-packages/.
MONGODB_SIGNER = Signer(
    'MongoDB',
    ('4B0752C1BCA238C0B4EE14DC41DE058A4E7DCA05',),
    f'https://pgp.mongodb.com/server-{MONGODB_VERSION.rsplit(".", 1)[0]}.asc',
)
# The sources the playground can verify only by their checksum, and why.
PBS_UNSIGNED = 'python-build-standalone publishes no signature'
ZONKY_UNSIGNED = (
    'embedded-postgres-binaries publishes no signature OpenPGP can verify (its .asc files are made with a subkey bound '
    'for encryption only, expired since 2020)'
)

DEFAULT_PYTHON = '3.12'
DEFAULT_JAVA = '21'
DEFAULT_MARIADB = '11.4'
PBS_TRIPLES = {
    ('linux', 'x64'): 'x86_64-unknown-linux-gnu',
    ('linux', 'arm64'): 'aarch64-unknown-linux-gnu',
    ('darwin', 'x64'): 'x86_64-apple-darwin',
    ('darwin', 'arm64'): 'aarch64-apple-darwin',
}
ZONKY_PLATFORMS = {
    ('linux', 'x64'): 'linux-amd64',
    ('linux', 'arm64'): 'linux-arm64v8',
    ('darwin', 'x64'): 'darwin-amd64',
    ('darwin', 'arm64'): 'darwin-arm64v8',
}
GO_ARCH = {'x64': 'amd64', 'arm64': 'arm64'}
ADOPTIUM_ARCH = {'x64': 'x64', 'arm64': 'aarch64'}
LONG_ARCH = {'x64': 'x86_64', 'arm64': 'aarch64'}

# The image of a Dockerfile stage -> the runtime it runs.
RUNTIME_IMAGES = {
    'node': 'node',
    'python': 'python',
    'golang': 'go',
    'eclipse-temurin': 'java',
    'openjdk': 'java',
    'amazoncorretto': 'java',
    'ibm-semeru-runtimes': 'java',
    'maven': 'java',
    'gradle': 'java',
    'nginx': 'static',
    'nginx-unprivileged': 'static',
    'httpd': 'static',
}
# The image of a service with no build -> the portable service that replaces it.
SERVICE_IMAGES = {'postgres': 'postgres', 'mariadb': 'mariadb', 'mongo': 'mongodb'}
SERVICE_PORTS = {'postgres': 5432, 'mariadb': 3306, 'mongodb': 27017}
DEFAULT_APP_PORTS = {'node': 3000, 'python': 8000, 'go': 8080, 'java': 8080, 'static': 80}
WEB_ROOTS = ('/usr/share/nginx/html', '/usr/local/apache2/htdocs')
LEFT_OUT_REASONS = {
    'mysql': 'MySQL publishes its portable build with no checksum file to verify it against (an image mariadb runs)',
}
# The first word of a command that runs the runtime of an app, so the command can run from the playground.
RUNTIME_COMMANDS = {
    'node': {'node', 'npm', 'npx'},
    'python': {'python', 'python3', 'uvicorn', 'gunicorn', 'flask', 'hypercorn', 'waitress-serve', 'daphne', 'fastapi'},
    'java': {'java'},
}
SHELL_OPERATORS = ('&&', '||', ';', '|', '>', '<', '$')
# The variables frameworks read for the address to listen on. Every app gets 127.0.0.1 in HOST, and in each other one
# its environment does not set; a variable holding an address of every interface (0.0.0.0, ::) gets 127.0.0.1 instead.
BIND_VARIABLES = ('BIND', 'BIND_ADDRESS', 'BIND_HOST', 'LISTEN_ADDRESS', 'SERVER_HOST', 'APP_HOST')
RUNTIME_BIND_VARIABLES = {
    'node': ('HOSTNAME', 'NITRO_HOST'),
    'python': ('FLASK_RUN_HOST', 'UVICORN_HOST'),
    'java': ('SERVER_ADDRESS', 'QUARKUS_HTTP_HOST', 'MICRONAUT_SERVER_HOST'),
}
# The variables of the port they read with them, set to the playground's port when the environment does not set them.
RUNTIME_PORT_VARIABLES = {
    'node': ('NITRO_PORT',),
    'python': ('FLASK_RUN_PORT', 'UVICORN_PORT'),
    'java': ('SERVER_PORT', 'QUARKUS_HTTP_PORT', 'MICRONAUT_SERVER_PORT'),
}
WILDCARD_ADDRESS = re.compile(r'(0\.0\.0\.0|::|\[::\])(:\d+)?')
# The processes started by this run, kept referenced while it lasts (they outlive it, in their own sessions).
LAUNCHED = []


class PlaygroundError(Exception):
    """A step that failed: the message says what and why."""


class Unavailable(PlaygroundError):
    """A service with no portable version the playground can run: left out by design, never a failure."""


def say(text):
    """Prints one line of the playground's report at once."""
    print(text, flush=True)


# --- the machine


def machine_platform(environ):
    """Returns (system, arch): linux or darwin, x64 or arm64; raises PlaygroundError on any other machine."""
    given = environ.get(PLATFORM_VARIABLE, '')
    if given:
        system, _, arch = given.partition('-')
    else:
        system = sys.platform
        machine = platform.machine().lower()
        arch = {'x86_64': 'x64', 'amd64': 'x64', 'aarch64': 'arm64', 'arm64': 'arm64'}.get(machine, machine)
    if system not in ('linux', 'darwin') or arch not in ('x64', 'arm64'):
        raise PlaygroundError(
            f'no portable versions for this machine ({system} {arch}): Linux or macOS, x86_64 or arm64'
        )
    return system, arch


def os_release(environ):
    """Returns the fields of the machine's os-release file ({} when it cannot be read)."""
    path = environ.get(OS_RELEASE_VARIABLE) or '/etc/os-release'
    fields = {}
    try:
        text = Path(path).read_text(encoding='utf-8')
    except OSError:
        return fields
    for line in text.splitlines():
        key, sep, value = line.partition('=')
        if sep:
            fields[key.strip()] = value.strip().strip('"')
    return fields


def free_port():
    """Returns a TCP port of 127.0.0.1 that nothing listens on now."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind((LOOPBACK, 0))
        return probe.getsockname()[1]


def port_answers(port):
    """Tells whether something accepts a TCP connection on 127.0.0.1:<port>."""
    try:
        with socket.create_connection((LOOPBACK, port), timeout=1):
            return True
    except OSError:
        return False


def proc_address(text):
    """Returns the address of a /proc/net/tcp{,6} field (hex, each 32-bit word in host order, little-endian here)."""
    raw = bytes.fromhex(text)
    return ipaddress.ip_address(b''.join(raw[index : index + 4][::-1] for index in range(0, len(raw), 4)))


def loopback(address):
    """Tells whether an address (an ipaddress object, or '*' for every interface) is of this machine only."""
    if address == '*':
        return False
    mapped = getattr(address, 'ipv4_mapped', None)
    return (mapped or address).is_loopback


def session_pids(leader):
    """Returns the pids of the processes a playground process started: its session (Linux) or its process group (no
    /proc: ps), the leader included while it runs."""
    found = []
    if PROC.is_dir():
        for entry in PROC.iterdir():
            if not entry.name.isdigit():
                continue
            try:
                fields = (entry / 'stat').read_text(encoding='ascii').rsplit(')', 1)[1].split()
            except (OSError, IndexError):
                continue
            if int(fields[3]) == leader:
                found.append(int(entry.name))
        return found
    try:
        out = subprocess.run(['ps', '-A', '-o', 'pid=,pgid='], capture_output=True, text=True, check=False).stdout
    except OSError:
        return [leader]
    for line in out.splitlines():
        words = line.split()
        if len(words) == 2 and words[1] == str(leader) and words[0].isdigit():
            found.append(int(words[0]))
    return found


def listeners(pids):
    """Returns (address, port) of each TCP socket the processes <pids> listen on: /proc/net/tcp{,6} matched to the
    sockets of /proc/<pid>/fd (Linux), else lsof (macOS). Raises PlaygroundError when they cannot be seen."""
    if not pids:
        return []
    if PROC.is_dir():
        inodes = set()
        for pid in pids:
            try:
                fds = list((PROC / str(pid) / 'fd').iterdir())
            except OSError:
                continue
            for fd in fds:
                try:
                    link = os.readlink(fd)
                except OSError:
                    continue  # closed since the listing: no socket of it listens now
                if link.startswith('socket:['):
                    inodes.add(link[len('socket:[') : -1])
        found = []
        for name in PROC_NET:
            try:
                lines = Path(name).read_text(encoding='ascii').splitlines()[1:]
            except OSError:
                continue
            for line in lines:
                parts = line.split()
                if len(parts) > 9 and parts[3] == '0A' and parts[9] in inodes:
                    address, _, port = parts[1].partition(':')
                    found.append((proc_address(address), int(port, 16)))
        return found
    command = ['lsof', '-nP', '-iTCP', '-sTCP:LISTEN', '-a', '-p', ','.join(map(str, pids)), '-Fn']
    try:
        out = subprocess.run(command, capture_output=True, text=True, timeout=COMPOSE_TIMEOUT, check=False)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise PlaygroundError(f'the addresses it listens on cannot be seen (lsof: {error})') from error
    found = []
    for line in out.stdout.splitlines():
        host, _, port = line[1:].rpartition(':')
        if line.startswith('n') and port.isdigit():
            host = host.strip('[]')
            found.append(('*' if host == '*' else ipaddress.ip_address(host.split('%')[0]), int(port)))
    return found


def wide_listeners(pids):
    """Returns '<address>:<port>' of each socket of <pids> that listens beyond this machine (not 127.0.0.0/8, ::1)."""
    wide = []
    for address, port in listeners(pids):
        if not loopback(address):
            shown = '*' if address == '*' else f'[{address}]' if address.version == 6 else str(address)
            wide.append(f'{shown}:{port}')
    return sorted(set(wide))


# --- processes


def process_token(pid):
    """Returns what identifies a running process beyond its pid (its start time), or None when it is not running."""
    stat_file = PROC / str(pid) / 'stat'
    if PROC.is_dir():
        try:
            fields = stat_file.read_text(encoding='ascii').rsplit(')', 1)[1].split()
        except (OSError, IndexError):
            return None
        return None if fields[0] in ('Z', 'X') else fields[19]
    try:
        out = subprocess.run(['ps', '-o', 'lstart=', '-p', str(pid)], capture_output=True, text=True, check=False)
    except OSError:
        return None
    return out.stdout.strip() or None


def signal_group(pid, sig):
    """Sends a signal to the process group of <pid>; True when the group still existed."""
    try:
        os.killpg(pid, sig)
        return True
    except (ProcessLookupError, PermissionError):
        return False


def ours(entry):
    """Tells whether the process group of a recorded entry is still the playground's: its leader runs with the start
    time recorded, or the leader is gone (a pid is never reused while its process group lives)."""
    pid = entry.get('pid')
    if not pid:
        return False
    token = process_token(pid)
    return token is None or token == entry.get('token')


def running(entry):
    """Tells whether the leader of a recorded entry runs, with the start time recorded."""
    return bool(entry.get('pid')) and process_token(entry['pid']) == entry.get('token')


def processes_inside(folder, sessions):
    """Returns the pids of this user's processes left by the playground (Linux): an executable inside <folder> (the
    portable runtimes and services), or a working folder inside it in one of the playground's own <sessions>. A shell
    of the person that only sits in the folder is never one."""
    found = []
    if not PROC.is_dir():
        return found
    prefix = str(folder) + os.sep
    for entry in PROC.iterdir():
        if not entry.name.isdigit() or int(entry.name) == os.getpid():
            continue
        try:
            if entry.stat().st_uid != os.getuid():
                continue
            exe = os.readlink(entry / 'exe') + os.sep
            cwd = os.readlink(entry / 'cwd') + os.sep
            session = int((entry / 'stat').read_text(encoding='ascii').rsplit(')', 1)[1].split()[3])
        except (OSError, IndexError, ValueError):
            continue
        if exe.startswith(prefix) or (cwd.startswith(prefix) and session in sessions):
            found.append(int(entry.name))
    return found


# --- downloads


class Fetcher:
    """Reads the official sources over https, or a test mirror (AIWP_PLAYGROUND_MIRROR)."""

    def __init__(self, environ, workdir=None):
        """Keeps the mirror of the environment, if any, its PATH (where gpg is looked for), the fingerprints that
        replace the pinned ones in tests, and the folder of the throwaway keyrings (<workdir>: the playground's)."""
        self.mirror = environ.get(MIRROR_VARIABLE, '').rstrip('/')
        self.path = environ.get('PATH') or os.defpath
        self.override = environ.get(FINGERPRINTS_VARIABLE, '')
        self.workdir = workdir

    def locate(self, url):
        """Returns where an https URL is read from: itself, or its file on the mirror. Refuses any other scheme."""
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme != 'https':
            raise PlaygroundError(f'refused: {url}: the playground downloads only over https')
        if not self.mirror:
            return url
        path = urllib.parse.unquote(parsed.path)
        if path.endswith('/'):
            path += 'index'
        if parsed.query:
            path += '__' + re.sub(r'[^A-Za-z0-9._-]', '_', parsed.query)
        return f'{self.mirror}/{parsed.netloc}{path}'

    def open(self, url):
        """Opens a URL for reading; a redirect that leaves https is refused."""
        located = self.locate(url)
        request = urllib.request.Request(located, headers={'User-Agent': 'aiwp-playground'})
        try:
            response = urllib.request.urlopen(request, timeout=READ_TIMEOUT)
        except (OSError, ValueError) as error:
            raise PlaygroundError(f'download failed: {url}: {error}') from error
        if not self.mirror and not response.geturl().startswith('https://'):
            response.close()
            raise PlaygroundError(f'refused: {url} redirects to {response.geturl()}, not https')
        return response

    def text(self, url):
        """Returns the text at a URL."""
        with self.open(url) as response:
            try:
                return response.read().decode('utf-8')
            except (OSError, UnicodeDecodeError) as error:
                raise PlaygroundError(f'download failed: {url}: {error}') from error

    def data(self, url):
        """Returns the bytes at a URL."""
        with self.open(url) as response:
            try:
                return response.read()
            except OSError as error:
                raise PlaygroundError(f'download failed: {url}: {error}') from error

    def json(self, url):
        """Returns the JSON at a URL."""
        try:
            return json.loads(self.text(url))
        except ValueError as error:
            raise PlaygroundError(f'{url} is not the JSON expected: {error}') from error

    def file(self, url, dest, algorithm, expected):
        """Downloads a URL to <dest>, verifying it against the published checksum; a mismatch deletes it, refused."""
        digest = hashlib.new(algorithm)
        dest.parent.mkdir(parents=True, exist_ok=True)
        with self.open(url) as response, open(dest, 'wb') as out:
            try:
                for chunk in iter(lambda: response.read(1 << 20), b''):
                    digest.update(chunk)
                    out.write(chunk)
            except OSError as error:
                raise PlaygroundError(f'download failed: {url}: {error}') from error
        if digest.hexdigest() != expected.strip().lower():
            dest.unlink()
            raise PlaygroundError(
                f'refused: {dest.name}: its {algorithm} does not match the checksum its source publishes; '
                'nothing of it was kept'
            )

    def pinned(self, signer):
        """Returns the fingerprints a signature of <signer> must come from: its pinned ones, or in tests those of
        AIWP_PLAYGROUND_FINGERPRINTS (only with a mirror)."""
        if not self.override:
            return signer.fingerprints
        if not self.mirror:
            raise PlaygroundError(f'refused: {FINGERPRINTS_VARIABLE} is for tests only, with {MIRROR_VARIABLE}')
        given = {part.strip().upper() for part in self.override.split(',') if part.strip()}
        if not given or not all(re.fullmatch(r'[0-9A-F]{40}', part) for part in given):
            raise PlaygroundError(f'refused: {FINGERPRINTS_VARIABLE} holds something other than full fingerprints')
        return frozenset(given)

    def gpg(self, signer, label):
        """Returns the gpg executable, or raises PlaygroundError: a signed source is never taken unchecked."""
        found = shutil.which('gpg', path=self.path)
        if not found:
            raise PlaygroundError(
                f'refused: {label}: {signer.source} signs it and gpg is not installed to check the signature; '
                + GPG_INSTALL
            )
        return found

    def signature(self, url, signer, label):
        """Returns the signature at <url>, or raises PlaygroundError: a signed source with no signature is refused."""
        if not url:
            raise PlaygroundError(f'refused: {label}: {signer.source} signs its downloads but published no signature')
        try:
            return self.data(url)
        except PlaygroundError as error:
            raise PlaygroundError(f'refused: {label}: its signature cannot be read ({error})') from error

    def run_gpg(self, gpg, home, *args):
        """Runs gpg on the throwaway keyring <home> (no agent, no terminal); returns its status lines, split."""
        env = {'PATH': self.path, 'GNUPGHOME': str(home), 'LC_ALL': 'C'}
        command = [gpg, '--batch', '--no-tty', '--no-autostart', '--status-fd', '1', *map(str, args)]
        try:
            # A user ID of a key file may be in any encoding (Latin-1 in Apache's KEYS): never fatal.
            out = subprocess.run(
                command, capture_output=True, text=True, errors='replace', env=env, timeout=READ_TIMEOUT, check=False
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            raise PlaygroundError(f'gpg could not run: {error}') from error
        return [line.split() for line in out.stdout.splitlines() if line.startswith('[GNUPG:] ')]

    def verify(self, signer, signature, data, label):
        """Checks a detached OpenPGP <signature> (bytes) of <data> (a file, or bytes) with the keys of <signer>, read
        into a throwaway keyring inside the playground folder and removed after. Returns the fingerprint of the
        primary key that signed it; raises PlaygroundError naming <label> and why."""
        gpg = self.gpg(signer, label)
        pinned = self.pinned(signer)
        parent = Path(self.workdir or tempfile.gettempdir())
        parent.mkdir(parents=True, exist_ok=True)
        home = Path(tempfile.mkdtemp(prefix='.gnupg-', dir=parent))
        try:
            # An empty common.conf: the keyring is a file of this folder, never a keyboxd daemon.
            (home / 'common.conf').write_text('', encoding='utf-8')
            sig = home / 'signature'
            sig.write_bytes(signature)
            if isinstance(data, bytes):
                (home / 'data').write_bytes(data)
                data = home / 'data'
            issuer = ''
            if '{fingerprint}' in signer.keys:
                issuer = signature_issuer(self.run_gpg(gpg, home, '--verify', sig, data))
            for url in signer.key_urls(pinned, issuer):
                try:
                    (home / 'keys').write_bytes(self.data(url))
                except PlaygroundError as error:
                    raise PlaygroundError(
                        f'refused: {label}: the keys of {signer.source} cannot be read ({error})'
                    ) from error
                self.run_gpg(gpg, home, '--import', home / 'keys')
            status = self.run_gpg(gpg, home, '--verify', sig, data)
        finally:
            remove(home)
        return judge_signature(status, pinned, signer, label)


def signature_issuer(status):
    """Returns the fingerprint of the key that made a signature, from gpg's ERRSIG with no key yet ('' if none)."""
    for fields in status:
        if fields[1] == 'ERRSIG' and len(fields) > 8 and re.fullmatch(r'[0-9A-F]{40}', fields[8]):
            return fields[8]
    return ''


def judge_signature(status, pinned, signer, label):
    """Returns the primary fingerprint of a valid signature by a pinned key in gpg's status lines, else raises
    PlaygroundError: a signature that does not match, by a revoked key, by a key not pinned, or none."""
    kinds = {fields[1] for fields in status}
    if 'BADSIG' in kinds:
        raise PlaygroundError(
            f'refused: {label}: its signature does not match it (the file was changed, or the signature is not its own)'
        )
    signers = []
    for fields in status:
        if fields[1] == 'VALIDSIG' and len(fields) > 2:
            primary = fields[11] if len(fields) > 11 else fields[2]
            signers.append(primary)
            if {fields[2], primary} & pinned:
                if 'REVKEYSIG' in kinds:
                    raise PlaygroundError(f'refused: {label}: the {signer.source} key that signed it is revoked')
                return primary
        elif fields[1] == 'ERRSIG' and len(fields) > 2:
            signers.append(fields[8] if len(fields) > 8 and fields[8] != '-' else fields[2])
    if signers:
        raise PlaygroundError(
            f'refused: {label}: signed by the key {signers[0]}, not a key of {signer.source} pinned in the playground'
        )
    raise PlaygroundError(f'refused: {label}: no valid signature in what {signer.source} publishes as its signature')


class Artifact:
    """A portable runtime or service: where it comes from, the checksum it must match and how that is trusted: the
    signature of <signer> at <signature> (the file), <signed_by> (the fingerprint of the key that signed the checksum
    file, checked already), or neither (checksum only, <unsigned> saying why)."""

    def __init__(self, name, version, url, algorithm, checksum, inner='', *, signer=None, signature='', **trust):
        """Keeps the fields; <inner> is the suffix of an archive inside the download to unpack instead (.txz);
        <trust>: signed_by or unsigned."""
        self.name, self.version, self.url = name, version, url
        self.algorithm, self.checksum, self.inner = algorithm, checksum, inner
        self.signer, self.signature = signer, signature
        self.signed_by, self.unsigned = trust.get('signed_by', ''), trust.get('unsigned', '')

    def mode(self):
        """Returns how the download is trusted: signature, signed-checksums or checksum-only."""
        if self.signer:
            return 'signature'
        return 'signed-checksums' if self.signed_by else 'checksum-only'


def checksum_in(text, filename):
    """Returns the checksum of <filename> in a "<sum>  <file>" list, or raises PlaygroundError."""
    for line in text.splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1].lstrip('*') == filename:
            return parts[0]
    raise PlaygroundError(f'no published checksum for {filename}')


def first_word(text):
    """Returns the first word of a checksum file (the sum), or raises PlaygroundError when it is empty."""
    words = text.split()
    if not words:
        raise PlaygroundError('an empty checksum file')
    return words[0]


def version_key(version):
    """Returns a sort key of a dotted version: its numbers."""
    return tuple(int(part) for part in re.findall(r'\d+', version))


def node_artifact(fetcher, hint, plat):
    """Node.js of nodejs.org: the newest release of the major of <hint>, else the newest LTS."""
    releases = [
        entry
        for entry in fetcher.json(NODE_INDEX)
        if isinstance(entry, dict) and re.fullmatch(r'v\d+\.\d+\.\d+', str(entry.get('version', '')))
    ]
    if hint:
        major = 'v' + hint.split('.')[0]
        chosen = next((entry for entry in releases if entry['version'].split('.')[0] == major), None)
    else:
        chosen = next((entry for entry in releases if entry.get('lts')), None)
    if chosen is None:
        raise PlaygroundError(f'no Node.js {hint or "LTS"} release in {NODE_INDEX}')
    version = chosen['version']
    filename = f'node-{version}-{plat[0]}-{plat[1]}.tar.gz'
    # The checksum comes from SHASUMS256.txt only once its signature by a pinned release key is verified.
    sums_url = f'{NODE_DIST}{version}/SHASUMS256.txt'
    label = f'{filename}: SHASUMS256.txt'
    fetcher.gpg(NODE_SIGNER, label)
    sums = fetcher.data(sums_url)
    signed_by = fetcher.verify(NODE_SIGNER, fetcher.signature(sums_url + '.sig', NODE_SIGNER, label), sums, label)
    checksum = checksum_in(sums.decode('utf-8', 'replace'), filename)
    url = f'{NODE_DIST}{version}/{filename}'
    return Artifact('node', version[1:], url, 'sha256', checksum, signed_by=signed_by)


def python_artifact(fetcher, hint, plat):
    """Python of python-build-standalone (the portable CPython uv uses): the newest patch of the minor of <hint>,
    else of 3.12; a minor the latest release lacks takes its newest stable one, said in a note."""
    latest = fetcher.json(PBS_LATEST)
    prefix = str(latest.get('asset_url_prefix', '')) if isinstance(latest, dict) else ''
    if not prefix.startswith(PBS_PREFIX):
        raise PlaygroundError(f'{PBS_LATEST}: an asset address outside {PBS_PREFIX}')
    sums = fetcher.text(prefix + '/SHA256SUMS')
    pattern = re.compile(
        r'cpython-(\d+)\.(\d+)\.(\d+)\+\d+-' + re.escape(PBS_TRIPLES[plat]) + r'-install_only\.tar\.gz'
    )
    found = {}
    for line in sums.splitlines():
        parts = line.split()
        match = pattern.fullmatch(parts[1]) if len(parts) == 2 else None
        if match:
            minor = (int(match.group(1)), int(match.group(2)))
            if minor not in found or int(match.group(3)) > found[minor][0]:
                found[minor] = (int(match.group(3)), parts[1], parts[0])
    if not found:
        raise PlaygroundError(f'no portable Python for this machine in {prefix}')
    want = tuple(int(part) for part in (hint or DEFAULT_PYTHON).split('.')[:2])
    if want not in found:
        newest = max(found)
        say(f'note: Python {".".join(map(str, want))} has no portable build now: Python {newest[0]}.{newest[1]}')
        want = newest
    patch, filename, checksum = found[want]
    version = f'{want[0]}.{want[1]}.{patch}'
    url = f'{prefix}/{urllib.parse.quote(filename)}'
    return Artifact('python', version, url, 'sha256', checksum, unsigned=PBS_UNSIGNED)


def go_artifact(fetcher, hint, plat):
    """Go of go.dev: the newest stable release of the version of <hint>, else the newest stable."""
    stable = [entry for entry in fetcher.json(GO_INDEX) if isinstance(entry, dict) and entry.get('stable')]
    if not stable:
        raise PlaygroundError(f'no stable Go release in {GO_INDEX}')
    chosen = stable[0]
    if hint:
        want = 'go' + hint
        matching = [entry for entry in stable if entry['version'] == want or entry['version'].startswith(want + '.')]
        if matching:
            chosen = matching[0]
        else:
            say(f'note: Go {hint} has no stable release now: {chosen["version"]}')
    files = [
        entry
        for entry in chosen.get('files', [])
        if entry.get('os') == plat[0] and entry.get('arch') == GO_ARCH[plat[1]] and entry.get('kind') == 'archive'
    ]
    if not files:
        raise PlaygroundError(f'no Go {chosen["version"]} archive for this machine')
    url = GO_DL + files[0]['filename']
    return Artifact(
        'go', chosen['version'][2:], url, 'sha256', files[0]['sha256'], signer=GO_SIGNER, signature=url + '.asc'
    )


def java_artifact(fetcher, hint, plat):
    """The Temurin JDK of Adoptium: the newest of the feature version of <hint>, else of 21."""
    feature = hint or DEFAULT_JAVA
    url = ADOPTIUM.format(feature=feature, arch=ADOPTIUM_ARCH[plat[1]], os='mac' if plat[0] == 'darwin' else 'linux')
    data = fetcher.json(url)
    try:
        package = data[0]['binary']['package']
        link, checksum, version = package['link'], package['checksum'], data[0]['version']['semver']
        signature = str(package.get('signature_link') or '')
    except (AttributeError, IndexError, KeyError, TypeError) as error:
        raise PlaygroundError(f'no Temurin JDK {feature} for this machine') from error
    # The release name (jdk-21.0.13.1+2) is the version Java reports; semver turns a fourth number into the build.
    release = str(data[0].get('release_name') or '')
    if release.startswith('jdk-'):
        version = release[len('jdk-') :]
    version = re.sub(r'[^A-Za-z0-9.]', '_', version)
    return Artifact('temurin', version, link, 'sha256', checksum, signer=TEMURIN_SIGNER, signature=signature)


def maven_artifact(fetcher):
    """Apache Maven 3 of Maven Central: its newest release."""
    versions = re.findall(r'<version>(3\.\d+\.\d+)</version>', fetcher.text(MAVEN_BASE + 'maven-metadata.xml'))
    if not versions:
        raise PlaygroundError('no Maven 3 release on Maven Central')
    version = max(versions, key=version_key)
    url = f'{MAVEN_BASE}{version}/apache-maven-{version}-bin.tar.gz'
    checksum = first_word(fetcher.text(url + '.sha512'))
    return Artifact('maven', version, url, 'sha512', checksum, signer=MAVEN_SIGNER, signature=url + '.asc')


def postgres_artifact(fetcher, hint, plat):
    """PostgreSQL of the embedded-postgres binaries on Maven Central: the newest of the major of <hint>, else the
    newest; a major they lack takes the newest, said in a note."""
    name = ZONKY_PLATFORMS[plat]
    base = ZONKY_BASE.format(name)
    versions = re.findall(r'<version>(\d+\.\d+\.\d+)</version>', fetcher.text(base + 'maven-metadata.xml'))
    if not versions:
        raise PlaygroundError('no PostgreSQL binaries on Maven Central for this machine')
    versions.sort(key=version_key)
    chosen = versions[-1]
    if hint:
        matching = [version for version in versions if version.split('.')[0] == hint.split('.')[0]]
        if matching:
            chosen = matching[-1]
        else:
            say(f'note: PostgreSQL {hint} has no portable build: PostgreSQL {chosen}')
    url = f'{base}{chosen}/embedded-postgres-binaries-{name}-{chosen}.jar'
    checksum = first_word(fetcher.text(url + '.sha256'))
    return Artifact('postgres', chosen, url, 'sha256', checksum, inner='.txz', unsigned=ZONKY_UNSIGNED)


def mariadb_artifact(fetcher, hint, plat):
    """MariaDB of downloads.mariadb.org, Linux only: the newest of the series of <hint> (11.4 when the tag names
    none)."""
    if plat[0] != 'linux':
        raise Unavailable('MariaDB publishes no portable build for macOS')
    series = hint if re.fullmatch(r'\d+\.\d+', hint or '') else DEFAULT_MARIADB
    data = fetcher.json(MARIADB_API.format(series))
    arch = LONG_ARCH[plat[1]]
    candidates = []
    releases = data.get('releases', {}) if isinstance(data, dict) else {}
    for version, entry in releases.items():
        for item in entry.get('files', []) if isinstance(entry, dict) else []:
            name = str(item.get('file_name', ''))
            if name.endswith((f'-linux-systemd-{arch}.tar.gz', f'-linux-{arch}.tar.gz')):
                candidates.append((version_key(version), 'systemd' in name, version, item))
    if not candidates:
        raise PlaygroundError(f'no MariaDB {series} tarball for this machine')
    _, _, version, item = max(candidates, key=lambda candidate: candidate[:2])
    location = urllib.parse.urlparse(str(item.get('file_download_url', '')))
    if not location.netloc.endswith(('mariadb.org', 'mariadb.com')):
        raise PlaygroundError(f'MariaDB {version}: a download address outside mariadb.org')
    url = urllib.parse.urlunparse(location._replace(scheme='https'))
    signed = urllib.parse.urlparse(str(item.get('signature_url', '')))
    signature = ''
    if signed.netloc.endswith(('mariadb.org', 'mariadb.com')):
        signature = urllib.parse.urlunparse(signed._replace(scheme='https'))
    checksum = str(item.get('checksum', {}).get('sha256sum', ''))
    return Artifact('mariadb', version, url, 'sha256', checksum, signer=MARIADB_SIGNER, signature=signature)


def mongodb_target(environ):
    """Returns the MongoDB build of this Linux (ubuntu2204, ubuntu2404, debian12), or ''."""
    fields = os_release(environ)
    system, version = fields.get('ID', ''), fields.get('VERSION_ID', '')
    if system == 'ubuntu' and version in ('22.04', '24.04'):
        return 'ubuntu' + version.replace('.', '')
    if system == 'debian' and version == '12':
        return 'debian12'
    return ''


def mongodb_artifact(fetcher, hint, plat, environ):
    """MongoDB of fastdl.mongodb.org, the version the playground knows (8.0)."""
    if hint and hint.split('.')[0] != MONGODB_VERSION.split('.')[0]:
        say(f'note: the playground runs MongoDB {MONGODB_VERSION}, not {hint}')
    if plat[0] == 'darwin':
        url = f'{MONGODB_DL}osx/mongodb-macos-{LONG_ARCH[plat[1]].replace("aarch64", "arm64")}-{MONGODB_VERSION}.tgz'
    else:
        target = mongodb_target(environ)
        if not target:
            raise Unavailable('MongoDB has no portable build the playground knows for this Linux')
        url = f'{MONGODB_DL}linux/mongodb-linux-{LONG_ARCH[plat[1]]}-{target}-{MONGODB_VERSION}.tgz'
    checksum = first_word(fetcher.text(url + '.sha256'))
    return Artifact('mongodb', MONGODB_VERSION, url, 'sha256', checksum, signer=MONGODB_SIGNER, signature=url + '.sig')


def check_member(name, dest):
    """Refuses an archive member that would land outside <dest>."""
    target = os.path.normpath(os.path.join(str(dest), name))
    if os.path.isabs(name) or not (target + os.sep).startswith(str(dest) + os.sep):
        raise PlaygroundError(f'refused: the archive holds {name}, outside its folder')


def extract(archive, dest):
    """Unpacks a tar (gz, xz) or zip archive into <dest>, refusing a member or a link that leaves it."""
    dest.mkdir(parents=True, exist_ok=True)
    try:
        if zipfile.is_zipfile(archive):
            with zipfile.ZipFile(archive) as bundle:
                for name in bundle.namelist():
                    check_member(name, dest)
                bundle.extractall(dest)
            return
        with tarfile.open(archive) as bundle:
            for member in bundle.getmembers():
                check_member(member.name, dest)
                if member.issym() or member.islnk():
                    base = os.path.dirname(member.name) if member.issym() else ''
                    check_member(os.path.join(base, member.linkname), dest)
            # The data filter where this Python has it (3.9.17+, 3.12): no device, no setuid bit, no link outside.
            bundle.extraction_filter = getattr(tarfile, 'data_filter', None)
            bundle.extractall(dest)
    except (OSError, tarfile.TarError, zipfile.BadZipFile) as error:
        raise PlaygroundError(f'{archive.name} cannot be unpacked: {error}') from error


def only_child(folder):
    """Returns the one folder inside <folder> when it holds just that, else <folder>."""
    entries = list(folder.iterdir())
    return entries[0] if len(entries) == 1 and entries[0].is_dir() else folder


def install(fetcher, folder, artifact):
    """Downloads, verifies and unpacks an artifact into <folder>/runtimes/<name>-<version>/ (once: a home already
    verified is reused). Returns the home."""
    runtimes = folder / 'runtimes'
    home = runtimes / f'{artifact.name}-{artifact.version}'
    if verified_as(home, artifact):
        return home
    remove(home)
    filename = urllib.parse.unquote(urllib.parse.urlparse(artifact.url).path.rsplit('/', 1)[-1])
    archive = folder / 'downloads' / filename
    signature, how = b'', 'the published checksum'
    if artifact.signer:
        # gpg and the signature first: nothing is downloaded that could not be verified.
        fetcher.gpg(artifact.signer, filename)
        signature = fetcher.signature(artifact.signature, artifact.signer, filename)
    elif artifact.signed_by:
        how = f'the checksum file signed by the key {artifact.signed_by}'
    else:
        host = urllib.parse.urlparse(artifact.url).netloc
        say(f'checksum only: {artifact.unsigned or host + " publishes no signature"}')
    say(f'download: {artifact.name} {artifact.version} ({artifact.url})')
    fetcher.file(artifact.url, archive, artifact.algorithm, artifact.checksum)
    signed_by = artifact.signed_by
    if artifact.signer:
        try:
            signed_by = fetcher.verify(artifact.signer, signature, archive, filename)
        except PlaygroundError as error:
            archive.unlink(missing_ok=True)
            raise PlaygroundError(f'{error}; nothing of it was kept') from error
        how += f' and the signature of the {artifact.signer.source} key {signed_by}'
    staging = runtimes / (home.name + '.partial')
    remove(staging)
    extract(archive, staging)
    archive.unlink()
    if artifact.inner:
        inner = sorted(staging.rglob('*' + artifact.inner))
        if not inner:
            raise PlaygroundError(f'{filename} holds no {artifact.inner} archive')
        unpacked = runtimes / (home.name + '.inner')
        remove(unpacked)
        extract(inner[0], unpacked)
        remove(staging)
        staging = unpacked
    only_child(staging).rename(home)
    remove(staging)
    marker = f'{artifact.algorithm} {artifact.checksum} {artifact.mode()} {signed_by or "-"}\n'
    (home / VERIFIED_MARKER).write_text(marker, encoding='utf-8')
    say(f'verified: {artifact.name} {artifact.version} ({artifact.algorithm} of {how})')
    return home


def verified_as(home, artifact):
    """Tells whether <home> was unpacked from this artifact, verified the way it must be now (an older marker with no
    signature is downloaded again)."""
    try:
        words = (home / VERIFIED_MARKER).read_text(encoding='utf-8').split()
    except OSError:
        return False
    return words[:3] == [artifact.algorithm, artifact.checksum, artifact.mode()]


def remove(path):
    """Deletes a file or folder tree if it exists, read-only entries included (the Go module cache)."""

    def writable(function, name, _error):
        """Makes the entry and its folder writable, then retries."""
        os.chmod(os.path.dirname(name), stat.S_IRWXU)
        if os.path.isdir(name) and not os.path.islink(name):
            os.chmod(name, stat.S_IRWXU)
        function(name)

    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.is_dir():
        # onexc from Python 3.12, onerror before it: the same handler.
        shutil.rmtree(path, **{'onexc' if sys.version_info >= (3, 12) else 'onerror': writable})


# --- the project


class Stage:
    """One stage of a Dockerfile."""

    def __init__(self, image, name):
        """A stage FROM <image> AS <name>."""
        self.image, self.name = image, name
        self.workdir = '/'
        self.command, self.entrypoint = None, None
        self.expose, self.env, self.copies, self.runs = [], {}, [], []


def logical_lines(text):
    """Returns the instructions of a Dockerfile, each on one line: continuations joined, comments dropped."""
    lines, current = [], ''
    for raw in text.splitlines():
        stripped = raw.strip()
        if not current and (not stripped or stripped.startswith('#')):
            continue
        if stripped.startswith('#'):
            continue
        if stripped.endswith('\\'):
            current += stripped[:-1].rstrip() + ' '
            continue
        lines.append(current + stripped)
        current = ''
    if current.strip():
        lines.append(current.strip())
    return lines


def command_form(text):
    """Returns a CMD or ENTRYPOINT as a list: the exec form as written, the shell form as sh -c <text>."""
    text = text.strip()
    if text.startswith('['):
        try:
            value = json.loads(text)
        except ValueError:
            value = None
        if isinstance(value, list) and all(isinstance(item, str) for item in value):
            return value
    return ['/bin/sh', '-c', text]


def parse_env(text):
    """Returns the variables of an ENV instruction: KEY=value pairs, or the old KEY value form."""
    try:
        words = shlex.split(text)
    except ValueError:
        return {}
    if words and '=' not in words[0]:
        return {words[0]: ' '.join(words[1:])}
    return dict(word.split('=', 1) for word in words if '=' in word)


def parse_dockerfile(text):
    """Returns the stages of a Dockerfile, each with its workdir, command, entrypoint, ports, env, copies and runs."""
    stages = []
    for line in logical_lines(text):
        instruction, _, rest = line.partition(' ')
        instruction, rest = instruction.upper(), rest.strip()
        if instruction == 'FROM':
            words = [word for word in rest.split() if not word.startswith('--')]
            if not words:
                continue
            name = words[2] if len(words) >= 3 and words[1].upper() == 'AS' else ''
            stage = Stage(words[0], name)
            parent = next((earlier for earlier in stages if earlier.name and earlier.name == words[0]), None)
            if parent:
                stage.workdir, stage.env = parent.workdir, dict(parent.env)
                stage.command, stage.entrypoint = parent.command, parent.entrypoint
            stages.append(stage)
            continue
        if not stages:
            continue
        stage = stages[-1]
        if instruction == 'WORKDIR':
            stage.workdir = os.path.normpath(os.path.join(stage.workdir, rest))
        elif instruction == 'CMD':
            stage.command = command_form(rest)
        elif instruction == 'ENTRYPOINT':
            stage.entrypoint = command_form(rest)
            stage.command = None
        elif instruction == 'EXPOSE':
            stage.expose += [int(port.split('/')[0]) for port in rest.split() if port.split('/')[0].isdigit()]
        elif instruction == 'ENV':
            stage.env.update(parse_env(rest))
        elif instruction in ('COPY', 'ADD'):
            stage.copies.append(parse_copy(rest))
        elif instruction == 'RUN':
            stage.runs.append(rest)
    return stages


def parse_copy(text):
    """Returns (from stage or '', sources, destination) of a COPY or ADD: its flags, then the shell or JSON form."""
    source = ''
    flags = re.match(r'((?:--\S+(?:\s+|$))*)(.*)', text, re.S)
    for flag in flags.group(1).split():
        if flag.startswith('--from='):
            source = flag[len('--from=') :]
    rest = flags.group(2).strip()
    try:
        plain = json.loads(rest) if rest.startswith('[') else shlex.split(rest)
    except ValueError:
        plain = rest.split()
    plain = [str(word) for word in plain] if isinstance(plain, list) else []
    return source, plain[:-1], plain[-1] if plain else ''


def image_parts(image):
    """Returns (base name, tag) of an image reference: docker.io/library/node:20-alpine -> (node, 20-alpine)."""
    reference = image.split('@')[0]
    name, _, tag = reference.rpartition(':') if ':' in reference.rsplit('/', 1)[-1] else (reference, '', '')
    return name.rsplit('/', 1)[-1].lower(), tag


def tag_hint(kind, image):
    """Returns the version an image tag asks for, as the runtime's resolver takes it ('' for none)."""
    base, tag = image_parts(image)
    if kind == 'java':
        match = re.search(r'(?:temurin|jdk|openjdk|corretto|java)-?(\d+)', tag)
        if match:
            return match.group(1)
        if base in ('maven', 'gradle'):
            return ''
    patterns = {'python': r'(\d+\.\d+)', 'go': r'(\d+\.\d+)', 'mariadb': r'(\d+(?:\.\d+)?)'}
    match = re.match(patterns.get(kind, r'(\d+)'), tag)
    return match.group(1) if match else ''


def stage_image(stages, stage):
    """Returns the image a stage is built on, following FROM <earlier stage>."""
    seen = set()
    while stage is not None and stage.image not in seen:
        seen.add(stage.image)
        parent = next((earlier for earlier in stages if earlier.name and earlier.name == stage.image), None)
        if parent is None:
            return stage.image
        stage = parent
    return stage.image if stage else ''


def runtime_of(stages, stage):
    """Returns (runtime, version hint) of a stage's image, or ('', '')."""
    image = stage_image(stages, stage)
    kind = RUNTIME_IMAGES.get(image_parts(image)[0], '')
    return kind, tag_hint(kind, image) if kind else ''


def files_runtime(folder):
    """Returns the runtime the project files of a folder ask for, or ''."""
    checks = (
        ('node', ('package.json',)),
        ('python', ('requirements.txt', 'pyproject.toml', 'setup.py', 'manage.py')),
        ('go', ('go.mod',)),
        ('java', ('pom.xml', 'build.gradle', 'build.gradle.kts', 'mvnw', 'gradlew')),
        ('static', ('index.html',)),
    )
    for kind, names in checks:
        if any((folder / name).is_file() for name in names):
            return kind
    return ''


class App:
    """What runs one app: its runtime, the version asked, the stage that builds it and the one that runs it."""

    def __init__(self, kind, hint, final, builder, static_dir='', builder_kind='', builder_hint=''):
        """Keeps the fields; static_dir is the folder a static site serves, relative to the app's copy."""
        self.kind, self.hint, self.final, self.builder = kind, hint, final, builder
        self.static_dir, self.builder_kind, self.builder_hint = static_dir, builder_kind, builder_hint


def detect_app(context, stages):
    """Returns the App of a build context and its Dockerfile stages, or raises Unavailable."""
    final = stages[-1] if stages else None
    kind, hint = runtime_of(stages, final) if final else ('', '')
    if kind == 'static':
        return static_app(stages, final, hint)
    builder = final
    if not kind:
        for stage in reversed(stages[:-1]):
            kind, hint = runtime_of(stages, stage)
            if kind and kind != 'static':
                builder = stage
                break
        else:
            kind, hint = files_runtime(context), ''
    if not kind:
        raise Unavailable('no runtime the playground knows in its Dockerfile or project files')
    if kind == 'static':
        return App('static', '', final, None, '.')
    return App(kind, hint, final, builder)


def static_app(stages, final, hint):
    """Returns the App of a site an nginx or httpd image serves: the folder its COPY puts in the web root, built by
    a Node.js stage first when it comes from one."""
    for source, sources, dest in reversed(final.copies):
        if not sources or not any(dest.rstrip('/').startswith(root) for root in WEB_ROOTS):
            continue
        builder = next((stage for stage in stages if stage.name and stage.name == source), None) if source else None
        if source and builder is None:
            continue
        relative = relative_to_workdir(sources[0], builder.workdir if builder else '/')
        if builder is None:
            return App('static', hint, final, None, relative)
        kind, builder_hint = runtime_of(stages, builder)
        if kind != 'node':
            raise Unavailable(f'its site is built by a {kind or "stage"} the playground does not build')
        return App('static', hint, final, builder, relative, 'node', builder_hint)
    return App('static', hint, final, None, '.')


def relative_to_workdir(path, workdir):
    """Returns a path of a container as a path relative to the app's copy ('.' for the workdir itself)."""
    path = os.path.normpath(os.path.join(workdir, path))
    if workdir != '/' and (path == workdir or path.startswith(workdir.rstrip('/') + '/')):
        return os.path.relpath(path, workdir)
    return path.lstrip('/') or '.'


def compose_services(source, compose_args, environ):
    """Returns (the services of docker compose config, '') or (None, why it did not answer)."""
    docker = environ.get(DOCKER_VARIABLE, '')
    if docker == 'none':
        return None, 'no docker CLI'
    docker = docker or shutil.which('docker', path=environ.get('PATH')) or ''
    if not docker:
        return None, 'no docker CLI'
    try:
        out = subprocess.run(
            [docker, 'compose', *compose_args, 'config', '--format', 'json'],
            cwd=source,
            env=environ,
            capture_output=True,
            text=True,
            timeout=COMPOSE_TIMEOUT,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return None, f'docker compose config: {error}'
    if out.returncode != 0:
        lines = (out.stderr or out.stdout).strip().splitlines()
        return None, f'docker compose config: {lines[-1] if lines else "exit " + str(out.returncode)}'
    try:
        services = json.loads(out.stdout).get('services')
    except (ValueError, AttributeError):
        services = None
    if not isinstance(services, dict):
        return None, 'docker compose config printed no services'
    return services, ''


def fallback_services(source):
    """Returns the one service of a project read from its files alone: the app, built from the folder."""
    return {'app': {'build': {'context': str(source), 'dockerfile': 'Dockerfile'}}}


def container_ports(service):
    """Returns the container ports of a compose service: its published ports, then its exposed ones."""
    ports = []
    for entry in service.get('ports') or []:
        target = entry.get('target') if isinstance(entry, dict) else str(entry).rsplit(':', 1)[-1].split('/')[0]
        if str(target).isdigit():
            ports.append(int(target))
    for entry in service.get('expose') or []:
        value = str(entry).split('/')[0].split('-')[0]
        if value.isdigit():
            ports.append(int(value))
    return ports


def service_env(service):
    """Returns the environment compose gives a service (env files included), as strings."""
    env = service.get('environment') or {}
    if isinstance(env, list):
        env = dict(item.split('=', 1) if '=' in item else (item, None) for item in env)
    return {str(key): str(value) for key, value in env.items() if value is not None}


def binds(service):
    """Returns (source, target) of each bind mount of a compose service."""
    found = []
    for volume in service.get('volumes') or []:
        if isinstance(volume, dict) and volume.get('type') == 'bind' and volume.get('source'):
            found.append((volume['source'], str(volume.get('target', ''))))
    return found


def inside(path, folder):
    """Tells whether <path> lies in <folder> (or is it), links resolved."""
    try:
        Path(path).resolve().relative_to(Path(folder).resolve())
        return True
    except ValueError:
        return False


class Unit:
    """One service of the playground: what it is, its ports, its environment and, once started, its process."""

    def __init__(self, name, kind, service):
        """A unit of compose service <name>, run as <kind>."""
        self.name, self.kind, self.service = name, kind, service
        self.hint, self.app, self.context = '', None, None
        self.static_source = None
        self.cport = 0
        self.port = 0
        self.env = service_env(service)
        self.version, self.url = '', ''
        self.pid, self.token = 0, None
        self.depends = [str(name) for name in service.get('depends_on') or []]


def plan(name, service, source):
    """Returns the Unit of a compose service, or raises Unavailable with the reason it is left out."""
    build = service.get('build')
    if isinstance(build, dict) and build.get('context'):
        context = Path(build['context'])
        if not context.is_absolute():
            context = source / context
        if not inside(context, source):
            raise Unavailable('its build context lies outside the project')
        dockerfile = context / str(build.get('dockerfile') or 'Dockerfile')
        stages = []
        if dockerfile.is_file() and inside(dockerfile, source):
            stages = parse_dockerfile(dockerfile.read_text(encoding='utf-8', errors='replace'))
        app = detect_app(context, stages)
        unit = Unit(name, app.kind, service)
        unit.app, unit.context, unit.hint = app, context, app.hint
        ports = container_ports(service) or (app.final.expose if app.final else [])
        unit.cport = ports[0] if ports else DEFAULT_APP_PORTS[app.kind]
        if app.final:
            image_env = {key: value for key, value in app.final.env.items() if key not in ('PATH', 'HOME')}
            unit.env = {**image_env, **unit.env}
        return unit
    image = str(service.get('image') or '')
    base, _ = image_parts(image)
    kind = SERVICE_IMAGES.get(base, '')
    if kind:
        unit = Unit(name, kind, service)
        unit.hint = tag_hint(kind, image)
        unit.cport = (container_ports(service) or [SERVICE_PORTS[kind]])[0]
        return unit
    if RUNTIME_IMAGES.get(base) == 'static':
        for bind_source, target in binds(service):
            if target.rstrip('/') in WEB_ROOTS and inside(bind_source, source) and Path(bind_source).is_dir():
                unit = Unit(name, 'static', service)
                unit.static_source = Path(bind_source)
                unit.cport = (container_ports(service) or [80])[0]
                return unit
        raise Unavailable(f'{base} with no site of the project bound to its web root')
    if not image:
        raise Unavailable('neither a build nor an image')
    raise Unavailable(LEFT_OUT_REASONS.get(base, f'no official portable build of {base}'))


def order(units):
    """Returns the units in start order: the services first, then each app after the ones it depends on."""
    services = [unit for unit in units if unit.kind in SERVICE_PORTS]
    apps = [unit for unit in units if unit.kind not in SERVICE_PORTS]
    ordered, placed = list(services), {unit.name for unit in services}
    while apps:
        ready = [
            unit for unit in apps if all(name in placed or name not in {a.name for a in apps} for name in unit.depends)
        ]
        ready = ready or apps[:1]
        for unit in ready:
            ordered.append(unit)
            placed.add(unit.name)
            apps.remove(unit)
    return ordered


def rewrite_env(env, hosts):
    """Returns an environment with each service's host name and port as the playground runs them: db:5432 ->
    127.0.0.1:<port>, a URL host db -> 127.0.0.1, the value db of a *HOST*, *ADDR* or *SERVER* variable -> 127.0.0.1,
    a *PORT variable holding the container port of exactly one service -> its port."""
    rewritten = {}
    for key, value in env.items():
        new = value
        for name, (cport, port) in hosts.items():
            escaped = re.escape(name)
            new = re.sub(rf'(?<![\w.-]){escaped}:{cport}(?!\d)', f'{LOOPBACK}:{port}', new)
            new = re.sub(rf'(?:(?<=//)|(?<=@)){escaped}(?=[:/?]|$)', LOOPBACK, new)
            if new == name and re.search(r'HOST|ADDR|SERVER', key.upper()):
                new = LOOPBACK
        if key.upper().endswith('PORT') and new.isdigit():
            matching = [port for cport, port in hosts.values() if str(cport) == new]
            if len(matching) == 1:
                new = str(matching[0])
        rewritten[key] = new
    return rewritten


def rewrite_word(word, cport, port, workdir):
    """Returns one word of a command with the container's address, port and paths as the playground runs them."""
    word = word.replace('0.0.0.0', LOOPBACK)
    if word in ('::', '[::]'):
        word = LOOPBACK
    if cport:
        if word == str(cport):
            word = str(port)
        word = re.sub(rf'(?<=[:=]){cport}$', str(port), word)
    if workdir and workdir != '/':
        if word == workdir:
            word = '.'
        elif word.startswith(workdir.rstrip('/') + '/'):
            word = word[len(workdir.rstrip('/')) + 1 :]
    return word


def rewrite_shell(text, cport, port, workdir):
    """Returns a shell command line with the container's address, port and paths as the playground runs them."""
    text = text.replace('0.0.0.0', LOOPBACK)
    if cport:
        text = re.sub(rf'(?<![\w.]){cport}(?![\w.])', str(port), text)
    if workdir and workdir != '/':
        text = re.sub(rf'(?<![\w.]){re.escape(workdir.rstrip("/"))}/', '', text)
    return text


def declared_command(unit):
    """Returns the command compose or the Dockerfile gives the app (entrypoint and command joined), or []."""
    service, final = unit.service, unit.app.final
    entrypoint = service.get('entrypoint')
    command = service.get('command')
    if entrypoint is None and final is not None:
        entrypoint = final.entrypoint
    if command is None and final is not None and service.get('entrypoint') is None:
        command = final.command
    as_list = [] if entrypoint is None else entrypoint if isinstance(entrypoint, list) else command_form(entrypoint)
    as_list += [] if command is None else command if isinstance(command, list) else shlex.split(command)
    return [str(word) for word in as_list]


def mapped_command(unit, accepted):
    """Returns the declared command rewritten for the playground when its first word runs the runtime, else []."""
    words = declared_command(unit)
    workdir = unit.app.final.workdir if unit.app.final else '/'
    if len(words) >= 3 and words[0] in ('/bin/sh', 'sh') and words[1] == '-c':
        line = words[2]
        try:
            parts = shlex.split(line)
        except ValueError:
            return []
        if not parts or os.path.basename(parts[0]) not in accepted:
            return []
        if any(operator in line for operator in SHELL_OPERATORS):
            return ['/bin/sh', '-c', rewrite_shell(line, unit.cport, unit.port, workdir)]
        words = parts
    if not words or os.path.basename(words[0]) not in accepted:
        return []
    return bind_arguments([rewrite_word(word, unit.cport, unit.port, workdir) for word in words])


def bind_arguments(words):
    """Returns a command with --bind 127.0.0.1 added to python -m http.server, which listens on every interface
    unless told otherwise (other commands keep their own default, 127.0.0.1, or read the variables of bind_env)."""
    for index in range(len(words) - 1):
        if words[index] == '-m' and words[index + 1] == 'http.server':
            if not any(word in ('-b', '--bind') or word.startswith('--bind=') for word in words):
                return [*words[: index + 2], '--bind', LOOPBACK, *words[index + 2 :]]
    return words


def bind_env(kind, declared, env, port):
    """Returns <env> with the variables that make an app of <kind> listen on 127.0.0.1:<port>: HOST and PORT always;
    the other bind and port variables of the runtime when the app's own environment (<declared>: compose's and the
    Dockerfile's) does not set them; then every variable holding an address of every interface (0.0.0.0, ::, with or
    without a port) rewritten to 127.0.0.1."""
    env = dict(env)
    for name in BIND_VARIABLES + RUNTIME_BIND_VARIABLES.get(kind, ()):
        if not declared.get(name):
            env[name] = LOOPBACK
    for name in RUNTIME_PORT_VARIABLES.get(kind, ()):
        if not declared.get(name):
            env[name] = str(port)
    if kind == 'python' and not declared.get('GUNICORN_CMD_ARGS'):
        env['GUNICORN_CMD_ARGS'] = f'--bind {LOOPBACK}:{port}'
    env.update({'PORT': str(port), 'HOST': LOOPBACK})
    for name, value in env.items():
        match = WILDCARD_ADDRESS.fullmatch(value.strip())
        if match:
            env[name] = LOOPBACK + (match.group(2) or '')
    return env


# --- running


class Context:
    """The playground being started: its folders, the machine, the downloads and the environment of its processes."""

    def __init__(self, root, folder, environ, plat):
        """Keeps the fields and prepares the folders every process writes in."""
        self.root, self.folder, self.environ, self.plat = root, folder, environ, plat
        self.fetcher = Fetcher(environ, folder)
        self.wait = DEFAULT_WAIT
        if environ.get(WAIT_VARIABLE, '').isdigit():
            self.wait = int(environ[WAIT_VARIABLE])
        for name in ('logs', 'tmp', 'cache', 'run'):
            (folder / name).mkdir(parents=True, exist_ok=True)

    def rel(self, path):
        """Returns a path relative to the workspace root, for the report."""
        try:
            return str(Path(path).relative_to(self.root))
        except ValueError:
            return str(path)

    def base_env(self, unit, path_first=()):
        """Returns the environment of a process: the caller's, every cache and temporary folder inside the playground,
        the unit's own variables, and <path_first> ahead of PATH."""
        cache = self.folder / 'cache'
        env = {
            key: value
            for key, value in self.environ.items()
            if key not in ('PYTHONHOME', 'PYTHONPATH', 'VIRTUAL_ENV', 'NODE_OPTIONS', 'JAVA_HOME', 'GOROOT')
        }
        env.update(
            {
                'TMPDIR': str(self.folder / 'tmp'),
                'XDG_CACHE_HOME': str(cache / 'xdg'),
                'npm_config_cache': str(cache / 'npm'),
                'npm_config_update_notifier': 'false',
                'npm_config_fund': 'false',
                'npm_config_audit': 'false',
                'PIP_CACHE_DIR': str(cache / 'pip'),
                'PIP_DISABLE_PIP_VERSION_CHECK': '1',
                'GOPATH': str(cache / 'go'),
                'GOMODCACHE': str(cache / 'go' / 'mod'),
                'GOCACHE': str(cache / 'go' / 'build'),
                'GOFLAGS': '-modcacherw',
                'GOTOOLCHAIN': 'local',
                'GRADLE_USER_HOME': str(cache / 'gradle'),
                'MAVEN_USER_HOME': str(cache / 'm2'),
            }
        )
        env.update(unit.env)
        env['PATH'] = os.pathsep.join([str(path) for path in path_first] + [self.environ.get('PATH', os.defpath)])
        return env

    def step(self, unit, what, argv, cwd, env, stdin_text=None):
        """Runs an install or build step of a unit, its output in logs/<unit>.build.log; raises on failure."""
        log = self.folder / 'logs' / f'{unit.name}.build.log'
        say(f'{what}: {unit.name} (log: {self.rel(log)})')
        with open(log, 'ab') as out:
            out.write(f'$ {shlex.join(str(word) for word in argv)}\n'.encode())
            out.flush()
            try:
                code = subprocess.run(
                    [str(word) for word in argv],
                    cwd=cwd,
                    env=env,
                    input=stdin_text.encode() if stdin_text is not None else None,
                    stdin=None if stdin_text is not None else subprocess.DEVNULL,
                    stdout=out,
                    stderr=subprocess.STDOUT,
                    timeout=STEP_TIMEOUT,
                    check=False,
                ).returncode
            except (OSError, subprocess.TimeoutExpired) as error:
                raise PlaygroundError(f'{what} did not run: {error}') from error
        if code != 0:
            raise PlaygroundError(f'{what} failed (exit {code}); the end of {self.rel(log)}:\n{tail(log)}')

    def launch(self, unit, argv, cwd, env, state):
        """Starts the unit's process in its own process group, records it, and waits for its port."""
        log = self.folder / 'logs' / f'{unit.name}.log'
        with open(log, 'ab') as out:
            out.write(f'$ {shlex.join(str(word) for word in argv)}\n'.encode())
            out.flush()
            try:
                process = subprocess.Popen(
                    [str(word) for word in argv],
                    cwd=cwd,
                    env=env,
                    stdin=subprocess.DEVNULL,
                    stdout=out,
                    stderr=subprocess.STDOUT,
                    start_new_session=True,
                )
            except OSError as error:
                raise PlaygroundError(f'{argv[0]} did not start: {error}') from error
        LAUNCHED.append(process)
        unit.pid, unit.token = process.pid, process_token(process.pid)
        record(state, unit)
        write_state(self.folder, state)
        deadline = time.monotonic() + self.wait
        while not port_answers(unit.port):
            if process.poll() is not None:
                raise PlaygroundError(
                    f'it stopped (exit {process.returncode}); the end of {self.rel(log)}:\n{tail(log)}'
                )
            if time.monotonic() > deadline:
                raise PlaygroundError(
                    f'nothing answers on 127.0.0.1:{unit.port} after {self.wait} s; see {self.rel(log)}'
                )
            time.sleep(0.2)


def tail(log, lines=15):
    """Returns the last lines of a log, indented."""
    try:
        text = log.read_text(encoding='utf-8', errors='replace').splitlines()[-lines:]
    except OSError:
        return '  (no log)'
    return '\n'.join('  ' + line for line in text)


def copy_context(ctx, unit, source):
    """Copies a build context (or a bound site) into <playground>/app/<unit>/, fresh, and returns the copy."""
    dest = ctx.folder / 'app' / unit.name
    remove(dest)
    shutil.copytree(source, dest, symlinks=True, ignore=shutil.ignore_patterns(*COPY_IGNORE))
    return dest


def builder_runs(unit):
    """Returns the RUN lines of the stage that builds the app."""
    return unit.app.builder.runs if unit.app and unit.app.builder else []


def node_steps(ctx, unit, app_dir, hint, build):
    """Installs Node.js and the app's dependencies (npm ci with a lock file, else npm install) and runs npm run build
    when asked; returns (node home, environment)."""
    home = install(ctx.fetcher, ctx.folder, node_artifact(ctx.fetcher, hint, ctx.plat))
    unit.version = f'node {home.name.split("-", 1)[1]}'
    env = ctx.base_env(unit, [home / 'bin'])
    npm = home / 'bin' / 'npm'
    if (app_dir / 'package.json').is_file():
        locked = (app_dir / 'package-lock.json').is_file() or (app_dir / 'npm-shrinkwrap.json').is_file()
        ctx.step(unit, 'npm ci' if locked else 'npm install', [npm, 'ci' if locked else 'install'], app_dir, env)
        if build:
            ctx.step(unit, 'npm run build', [npm, 'run', 'build'], app_dir, env)
    return home, env


def node_default(app_dir):
    """Returns the usual start of a Node.js app: npm start, else node <main or a usual file>."""
    try:
        package = json.loads((app_dir / 'package.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        package = {}
    if isinstance(package, dict) and isinstance(package.get('scripts'), dict) and package['scripts'].get('start'):
        return ['npm', 'start']
    main = package.get('main') if isinstance(package, dict) else None
    for name in [main] if isinstance(main, str) else ['index.js', 'server.js', 'app.js', 'main.js']:
        if (app_dir / name).is_file():
            return ['node', name]
    raise PlaygroundError('no start command: package.json has no start script and no main file')


def python_default(app_dir, port):
    """Returns the usual start of a Python app: Django's runserver, else python <a usual file>."""
    if (app_dir / 'manage.py').is_file():
        return ['python', 'manage.py', 'runserver', f'{LOOPBACK}:{port}']
    for name in ('app.py', 'main.py', 'server.py', 'wsgi.py'):
        if (app_dir / name).is_file():
            return ['python', name]
    raise PlaygroundError('no start command: no CMD the playground can run and no app.py, main.py or server.py')


def prepare_node(ctx, unit, app_dir):
    """Returns (argv, environment) of a Node.js app."""
    build = any('npm run build' in line for line in builder_runs(unit))
    _, env = node_steps(ctx, unit, app_dir, unit.hint, build)
    return mapped_command(unit, RUNTIME_COMMANDS['node']) or node_default(app_dir), env


def prepare_python(ctx, unit, app_dir):
    """Returns (argv, environment) of a Python app, its dependencies in a venv of the portable Python."""
    home = install(ctx.fetcher, ctx.folder, python_artifact(ctx.fetcher, unit.hint, ctx.plat))
    unit.version = f'python {home.name.split("-", 1)[1]}'
    venv = ctx.folder / 'venv' / unit.name
    env = ctx.base_env(unit, [venv / 'bin', home / 'bin'])
    env['VIRTUAL_ENV'] = str(venv)
    if not (venv / 'bin' / 'python').exists():
        ctx.step(unit, 'venv', [home / 'bin' / 'python3', '-m', 'venv', venv], app_dir, env)
    pip = [venv / 'bin' / 'python', '-m', 'pip', 'install', '-q']
    if (app_dir / 'requirements.txt').is_file():
        ctx.step(unit, 'pip install', [*pip, '-r', 'requirements.txt'], app_dir, env)
    elif (app_dir / 'pyproject.toml').is_file() or (app_dir / 'setup.py').is_file():
        ctx.step(unit, 'pip install', [*pip, '.'], app_dir, env)
    return mapped_command(unit, RUNTIME_COMMANDS['python']) or python_default(app_dir, unit.port), env


def go_package(unit):
    """Returns the package a Dockerfile's go build builds (./cmd/server), else '.'."""
    for line in builder_runs(unit):
        match = re.search(r'go build\b(.*)', line)
        if match:
            words = [word for word in match.group(1).split('&&')[0].split() if word.startswith('./')]
            if words:
                return words[-1]
    return '.'


def prepare_go(ctx, unit, app_dir):
    """Returns (argv, environment) of a Go app: go build with the portable Go, then the binary with the command's
    arguments."""
    home = install(ctx.fetcher, ctx.folder, go_artifact(ctx.fetcher, unit.hint, ctx.plat))
    unit.version = f'go {home.name.split("-", 1)[1]}'
    env = ctx.base_env(unit, [home / 'bin'])
    binary = ctx.folder / 'build' / unit.name / 'app'
    binary.parent.mkdir(parents=True, exist_ok=True)
    build_env = {**env, **go_build_env(ctx.environ, ctx.folder, ctx.plat[0])}
    ctx.step(unit, 'go build', [home / 'bin' / 'go', 'build', '-o', binary, go_package(unit)], app_dir, build_env)
    workdir = unit.app.final.workdir if unit.app.final else '/'
    words = declared_command(unit)
    if words and words[0] in ('/bin/sh', 'sh'):
        words = []
    arguments = [rewrite_word(word, unit.cport, unit.port, workdir) for word in words[1:]]
    return [str(binary), *arguments], env


def find_jar(app_dir):
    """Returns the newest runnable jar a build left in target/ or build/libs/."""
    jars = [
        jar
        for folder in ('target', 'build/libs')
        for jar in (app_dir / folder).glob('*.jar')
        if not jar.name.endswith(('-plain.jar', '-sources.jar', '-javadoc.jar', '-tests.jar'))
        and not jar.name.startswith('original-')
    ]
    if not jars:
        raise PlaygroundError('the build left no jar in target/ or build/libs/')
    return max(jars, key=lambda jar: jar.stat().st_mtime)


def java_options(folder, declared):
    """Returns JAVA_TOOL_OPTIONS for every JVM of the playground (the build and the app): the app's own options, then
    java.io.tmpdir inside the folder (the JVM ignores TMPDIR: Tomcat's work folder went to /tmp) and no hsperfdata
    file (always /tmp/hsperfdata_<user>), last so they win."""
    tmpdir = f'-Djava.io.tmpdir={folder / "tmp"}'
    if any(character.isspace() for character in tmpdir):
        tmpdir = f'"{tmpdir}"'
    return ' '.join(part for part in (declared.strip(), tmpdir, '-XX:-UsePerfData') if part)


def go_build_env(environ, folder, system):
    """Returns the variables of a go build that keep the Go toolchain's own files (its telemetry counters, written to
    the user's configuration folder) inside <folder>, while it still reads the person's go env file, .netrc and git
    configuration (private modules): XDG_CONFIG_HOME (Linux) or HOME (macOS) inside the folder, the others pinned to
    where they were."""
    home = Path(environ.get('HOME') or Path.home())
    xdg = Path(environ.get('XDG_CONFIG_HOME') or home / '.config')
    user_config = home / 'Library' / 'Application Support' if system == 'darwin' else xdg
    env = {'GOENV': environ.get('GOENV') or str(user_config / 'go' / 'env'), 'XDG_CONFIG_HOME': str(folder / 'config')}
    env['NETRC'] = environ.get('NETRC') or str(home / '.netrc')
    gitconfig = next((path for path in (home / '.gitconfig', xdg / 'git' / 'config') if path.is_file()), None)
    if gitconfig and not environ.get('GIT_CONFIG_GLOBAL'):
        env['GIT_CONFIG_GLOBAL'] = str(gitconfig)
    if system == 'darwin':
        env['HOME'] = str(folder / 'home')
    return env


def prepare_java(ctx, unit, app_dir):
    """Returns (argv, environment) of a Java app: the Temurin JDK, the project's mvnw or gradlew (else portable
    Maven), then java -jar."""
    home = install(ctx.fetcher, ctx.folder, java_artifact(ctx.fetcher, unit.hint, ctx.plat))
    java_home = home / 'Contents' / 'Home' if (home / 'Contents' / 'Home' / 'bin').is_dir() else home
    unit.version = f'java {home.name.split("-", 1)[1]}'
    repository = f'-Dmaven.repo.local={ctx.folder / "cache" / "m2" / "repository"}'
    if (app_dir / 'mvnw').is_file():
        env = ctx.base_env(unit, [java_home / 'bin'])
        argv = ['sh', './mvnw', '-q', '-B', '-DskipTests', repository, 'package']
    elif (app_dir / 'gradlew').is_file():
        env = ctx.base_env(unit, [java_home / 'bin'])
        argv = ['sh', './gradlew', '-q', '--no-daemon', 'assemble']
    elif (app_dir / 'pom.xml').is_file():
        maven = install(ctx.fetcher, ctx.folder, maven_artifact(ctx.fetcher))
        env = ctx.base_env(unit, [java_home / 'bin', maven / 'bin'])
        argv = [maven / 'bin' / 'mvn', '-q', '-B', '-DskipTests', repository, 'package']
    else:
        raise Unavailable('a Gradle build with no wrapper (gradlew): no portable Gradle in the playground')
    env.update({'JAVA_HOME': str(java_home), 'SERVER_PORT': str(unit.port), 'SERVER_ADDRESS': LOOPBACK})
    env['JAVA_TOOL_OPTIONS'] = java_options(ctx.folder, unit.env.get('JAVA_TOOL_OPTIONS', ''))
    ctx.step(unit, 'build', argv, app_dir, env)
    jar = find_jar(app_dir)
    words = mapped_command(unit, RUNTIME_COMMANDS['java'])
    if words and any(word.endswith('.jar') for word in words):
        return [str(jar) if word.endswith('.jar') else word for word in words], env
    return ['java', '-jar', str(jar)], env


def prepare_static(ctx, unit, app_dir):
    """Returns (argv, environment) of a static site, served by this machine's python3 (built by Node.js first when
    its Dockerfile builds it)."""
    env = ctx.base_env(unit)
    if unit.app and unit.app.builder_kind == 'node':
        _, env = node_steps(ctx, unit, app_dir, unit.app.builder_hint, True)
    site = (app_dir / unit.app.static_dir) if unit.app else app_dir
    if not inside(site, app_dir) or not site.is_dir():
        raise PlaygroundError(f'the site folder {unit.app.static_dir} is not in the build')
    unit.version = 'static (python3 http.server)'
    argv = [sys.executable, '-I', '-m', 'http.server', '--bind', LOOPBACK, '--directory', str(site), str(unit.port)]
    return argv, env


def quote_sql(value):
    """Returns a SQL string literal."""
    return "'" + value.replace('\\', '\\\\').replace("'", "''") + "'"


def quote_name(value, mark):
    """Returns a SQL identifier quoted with <mark> (" or `)."""
    return mark + value.replace(mark, mark * 2) + mark


def prepare_postgres(ctx, unit):
    """Returns (argv, environment) of PostgreSQL: initdb into <playground>/data/<unit>/ once (POSTGRES_USER,
    POSTGRES_PASSWORD, POSTGRES_DB), then postgres on 127.0.0.1 with no Unix socket."""
    home = install(ctx.fetcher, ctx.folder, postgres_artifact(ctx.fetcher, unit.hint, ctx.plat))
    unit.version = f'postgres {home.name.split("-", 1)[1]}'
    env = ctx.base_env(unit, [home / 'bin'])
    env['LD_LIBRARY_PATH'] = str(home / 'lib')
    data = ctx.folder / 'data' / unit.name
    user = unit.env.get('POSTGRES_USER') or 'postgres'
    password = unit.env.get('POSTGRES_PASSWORD', '')
    database = unit.env.get('POSTGRES_DB') or user
    if not (data / 'PG_VERSION').is_file():
        remove(data)
        data.parent.mkdir(parents=True, exist_ok=True)
        trust = not password or unit.env.get('POSTGRES_HOST_AUTH_METHOD') == 'trust'
        argv = [home / 'bin' / 'initdb', '-D', data, '-U', user, '-E', 'UTF8', '--auth-local=trust']
        argv.append('--auth-host=' + ('trust' if trust else 'scram-sha-256'))
        secret = ctx.folder / 'tmp' / f'{unit.name}.pw'
        if password:
            secret.write_text(password + '\n', encoding='utf-8')
            secret.chmod(0o600)
            argv.append(f'--pwfile={secret}')
        try:
            ctx.step(unit, 'initdb', argv, ctx.folder, env)
        finally:
            remove(secret)
        if database != 'postgres':
            single = [home / 'bin' / 'postgres', '--single', '-D', data, 'postgres']
            ctx.step(
                unit, 'create database', single, ctx.folder, env, f'CREATE DATABASE {quote_name(database, chr(34))};\n'
            )
        if any(target.startswith('/docker-entrypoint-initdb.d') for _, target in binds(unit.service)):
            say(f'note: {unit.name}: the scripts of /docker-entrypoint-initdb.d are not run in the playground')
    argv = [home / 'bin' / 'postgres', '-D', data, '-p', str(unit.port)]
    argv += ['-c', f'listen_addresses={LOOPBACK}', '-c', 'unix_socket_directories=']
    return argv, env


def mariadb_values(env):
    """Returns (root password, database, user, password) of the MARIADB_* or MYSQL_* variables."""

    def value(name):
        """The MARIADB_ variable, else the MYSQL_ one."""
        return env.get('MARIADB_' + name) or env.get('MYSQL_' + name) or ''

    return value('ROOT_PASSWORD'), value('DATABASE'), value('USER'), value('PASSWORD')


def mariadb_sql(env):
    """Returns the SQL that creates the users and database the MARIADB_* or MYSQL_* variables ask for."""
    root_password, database, user, password = mariadb_values(env)
    lines = []
    if root_password:
        lines.append(f"ALTER USER 'root'@'localhost' IDENTIFIED BY {quote_sql(root_password)};")
        lines.append(f"CREATE USER IF NOT EXISTS 'root'@'%' IDENTIFIED BY {quote_sql(root_password)};")
        lines.append("GRANT ALL ON *.* TO 'root'@'%' WITH GRANT OPTION;")
    if database:
        lines.append(f'CREATE DATABASE IF NOT EXISTS {quote_name(database, "`")};')
    if user:
        lines.append(f"CREATE USER IF NOT EXISTS {quote_sql(user)}@'%' IDENTIFIED BY {quote_sql(password)};")
        scope = f'{quote_name(database, "`")}.*' if database else '*.*'
        lines.append(f"GRANT ALL ON {scope} TO {quote_sql(user)}@'%';")
    return '\n'.join(lines) + '\n'


def prepare_mariadb(ctx, unit):
    """Returns (argv, environment, the step after the start) of MariaDB: mariadb-install-db once, mariadbd on
    127.0.0.1 with its socket in its data folder, then the users and database of its variables."""
    home = install(ctx.fetcher, ctx.folder, mariadb_artifact(ctx.fetcher, unit.hint, ctx.plat))
    unit.version = f'mariadb {home.name.split("-", 1)[1]}'
    env = ctx.base_env(unit, [home / 'bin'])
    data = ctx.folder / 'data' / unit.name
    flags = ['--no-defaults', f'--basedir={home}', f'--datadir={data}']
    fresh = not (data / 'mysql').is_dir()
    if fresh:
        remove(data)
        data.mkdir(parents=True)
        install_db = [home / 'scripts' / 'mariadb-install-db', *flags, '--auth-root-authentication-method=normal']
        ctx.step(unit, 'mariadb-install-db', [*install_db, '--skip-test-db'], data, env)
    argv = [home / 'bin' / 'mariadbd', *flags, f'--port={unit.port}', f'--bind-address={LOOPBACK}']
    argv += ['--socket=mariadb.sock', '--skip-name-resolve']

    def after():
        """Creates the users and database once, through the socket, as root with no password yet."""
        if fresh:
            client = [home / 'bin' / 'mariadb', '--no-defaults', '--socket=mariadb.sock', '-uroot']
            ctx.step(unit, 'create users', client, data, env, mariadb_sql(unit.env))

    return argv, env, data, after


def prepare_mongodb(ctx, unit):
    """Returns (argv, environment) of MongoDB: mongod on 127.0.0.1 with no Unix socket and no authentication."""
    home = install(ctx.fetcher, ctx.folder, mongodb_artifact(ctx.fetcher, unit.hint, ctx.plat, ctx.environ))
    unit.version = f'mongodb {home.name.split("-", 1)[1]}'
    data = ctx.folder / 'data' / unit.name
    data.mkdir(parents=True, exist_ok=True)
    if unit.env.get('MONGO_INITDB_ROOT_USERNAME'):
        say(f'note: {unit.name}: MongoDB runs without authentication; MONGO_INITDB_ROOT_USERNAME is not created')
    argv = [home / 'bin' / 'mongod', '--dbpath', data, '--bind_ip', LOOPBACK, '--port', str(unit.port)]
    return [*argv, '--nounixsocket'], ctx.base_env(unit, [home / 'bin'])


def start_unit(ctx, unit, state):
    """Prepares and starts one unit and waits for its port; raises PlaygroundError or Unavailable."""
    after = None
    cwd = ctx.folder
    if unit.kind == 'postgres':
        argv, env = prepare_postgres(ctx, unit)
    elif unit.kind == 'mariadb':
        argv, env, cwd, after = prepare_mariadb(ctx, unit)
    elif unit.kind == 'mongodb':
        argv, env = prepare_mongodb(ctx, unit)
    else:
        cwd = copy_context(ctx, unit, unit.static_source or unit.context)
        prepare = {'node': prepare_node, 'python': prepare_python, 'go': prepare_go, 'java': prepare_java}
        argv, env = prepare.get(unit.kind, prepare_static)(ctx, unit, cwd)
        env = bind_env(unit.kind, unit.env, env, unit.port)
    ctx.launch(unit, argv, cwd, env, state)
    if after:
        after()
    check_loopback(unit)
    unit.url = f'{LOOPBACK}:{unit.port}' if unit.kind in SERVICE_PORTS else f'http://{LOOPBACK}:{unit.port}'


class WideListener(PlaygroundError):
    """A process of the playground that listens beyond this machine: it was stopped at once."""


def check_loopback(unit):
    """Refuses a unit whose processes listen on anything but 127.0.0.0/8 or ::1: kills its process group and session
    at once (SIGKILL) and raises WideListener, naming the address and how to make the app bind 127.0.0.1."""
    if not unit.pid:
        return
    try:
        wide = wide_listeners(session_pids(unit.pid))
    except PlaygroundError as error:
        kill_now(unit.pid)
        raise WideListener(f'{error}; stopped at once, so nothing is left listening unchecked') from error
    if not wide:
        return
    kill_now(unit.pid)
    how = (
        'the playground gives it that address itself, so this is a defect of the playground to report'
        if unit.kind in SERVICE_PORTS
        else 'read the HOST variable the playground sets (127.0.0.1), or give its start command --host 127.0.0.1 '
        "(or its framework's bind option), then run the playground again"
    )
    raise WideListener(
        f'refused: it listens on {", ".join(wide)}, beyond this machine (other machines of your network could reach '
        f'it); stopped at once. Make it bind 127.0.0.1: {how}'
    )


def kill_now(leader):
    """Kills <leader>, its process group and every process of its session at once (SIGKILL), and reaps it."""
    pids = {leader, *session_pids(leader)}
    signal_group(leader, signal.SIGKILL)
    for pid in sorted(pids):
        try:
            os.kill(pid, signal.SIGKILL)
        except OSError:
            pass
    reap(leader)


# --- state


def read_state(folder):
    """Returns the recorded state of a playground ({} when there is none)."""
    try:
        state = json.loads((folder / STATE_FILE).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    return state if isinstance(state, dict) else {}


def write_state(folder, state):
    """Writes the state of a playground."""
    (folder / STATE_FILE).write_text(json.dumps(state, indent=2) + '\n', encoding='utf-8')


def record(state, unit):
    """Records a unit's process and address in the state."""
    entry = {'name': unit.name, 'kind': unit.kind, 'version': unit.version, 'port': unit.port, 'url': unit.url}
    entry.update({'pid': unit.pid, 'token': unit.token})
    state['services'] = [item for item in state.get('services', []) if item.get('name') != unit.name] + [entry]


def check_folder(root, folder):
    """Returns the resolved playground folder; refuses one that is not <root>/.work/playgrounds/<a>/<b>."""
    base = (Path(root) / '.work' / 'playgrounds').resolve()
    resolved = Path(folder).resolve()
    if resolved.parent.parent != base or resolved.name in ('', '.', '..'):
        raise ValueError(f'the playground folder must be <workspace>/.work/playgrounds/<a>/<b>, not {folder}')
    return resolved


# --- commands


def cmd_start(root, source, folder, target, compose_args, environ):
    """Starts the playground of a project; returns the exit code."""
    if not source.is_dir():
        say(f'error: not a folder: {source}')
        return EXIT_FAILED
    try:
        plat = machine_platform(environ)
        if environ.get(FINGERPRINTS_VARIABLE):
            Fetcher(environ).pinned(NODE_SIGNER)
    except PlaygroundError as error:
        say(f'error: {error}')
        return EXIT_FAILED
    if any(running(entry) for entry in read_state(folder).get('services', [])):
        say('restarting: the playground was running')
        stop(folder)
    folder.mkdir(parents=True, exist_ok=True)
    ctx = Context(root, folder, environ, plat)
    say(f'playground: {ctx.rel(folder)} (from {ctx.rel(source)})')
    services, why = compose_services(source, compose_args, environ)
    if services is None:
        say(f'note: {why}: the app alone, from the project files')
        services = fallback_services(source)
    state = {'target': target, 'source': str(source), 'started': time.strftime('%Y-%m-%dT%H:%M:%S'), 'services': []}
    state['left_out'] = []
    units = []
    for name, service in sorted(services.items()):
        try:
            units.append(plan(name, service if isinstance(service, dict) else {}, source))
        except Unavailable as error:
            image = (service or {}).get('image') if isinstance(service, dict) else ''
            state['left_out'].append({'name': name, 'reason': str(error)})
            say(f'left out: {name}{f" ({image})" if image else ""}: {error}')
    for unit in units:
        unit.port = free_port()
    hosts = {unit.name: (unit.cport, unit.port) for unit in units}
    for unit in units:
        unit.env = rewrite_env(unit.env, hosts)
    failed = []
    for unit in order(units):
        try:
            start_unit(ctx, unit, state)
        except Unavailable as error:
            state['left_out'].append({'name': unit.name, 'reason': str(error)})
            say(f'left out: {unit.name}: {error}')
            continue
        except PlaygroundError as error:
            failed.append(unit.name)
            say(f'failed: {unit.name}: {error}')
            if unit.pid:
                stop_entry({'pid': unit.pid, 'token': unit.token})
                unit.pid = 0
            record(state, unit)
            write_state(folder, state)
            continue
        record(state, unit)
        write_state(folder, state)
        say(f'started: {unit.name} {unit.version} {unit.url}')
    failed += recheck(folder, [unit for unit in units if unit.pid and unit.name not in failed], state)
    write_state(folder, state)
    if not units:
        say('nothing to start: every service was left out')
    say(f'logs: {ctx.rel(folder / "logs")}')
    say("note: the app runs on this machine without Docker's isolation and sees its network")
    return EXIT_FAILED if failed else EXIT_OK


def recheck(folder, started, state):
    """Checks again, once everything started, that no process of the playground listens beyond this machine (a socket
    opened after the port answered): each unit's session, then any process left from the folder in no session of
    them. Each one found is killed at once and named; returns the names of the units that failed."""
    failed = []
    for unit in started:
        try:
            check_loopback(unit)
        except WideListener as error:
            failed.append(unit.name)
            say(f'failed: {unit.name}: {error}')
            unit.pid = 0
            record(state, unit)
    sessions = {unit.pid for unit in started if unit.pid}
    known = {pid for leader in sessions for pid in session_pids(leader)}
    for pid in processes_inside(folder, set()):
        if pid in known:
            continue
        try:
            wide = wide_listeners([pid])
        except PlaygroundError:
            wide = ['an address it cannot see']
        if wide:
            kill_now(pid)
            say(f'failed: process {pid} of the playground: refused: it listens on {", ".join(wide)}; stopped at once')
            failed.append(f'process {pid}')
    return failed


def stop_entry(entry):
    """Stops the process group of one recorded entry: SIGTERM, then SIGKILL after the grace time."""
    if not ours(entry):
        return
    signal_group(entry['pid'], signal.SIGTERM)
    deadline = time.monotonic() + STOP_GRACE
    while time.monotonic() < deadline and signal_group(entry['pid'], 0):
        reap(entry['pid'])
        time.sleep(0.2)
    signal_group(entry['pid'], signal.SIGKILL)
    reap(entry['pid'])


def reap(pid):
    """Collects the exit of <pid> when it is a child of this process (start and stop in one run), so its group ends."""
    try:
        os.waitpid(pid, os.WNOHANG)
    except OSError:
        pass


def stop(folder):
    """Stops every process of a playground, the last started first, then any process still running from inside the
    folder; returns the names stopped."""
    state = read_state(folder)
    stopped = []
    sessions = set()
    for entry in reversed(state.get('services', [])):
        if entry.get('pid') and ours(entry):
            sessions.add(entry['pid'])
            stop_entry(entry)
            stopped.append(entry.get('name', '?'))
        entry['pid'], entry['token'] = 0, None
    for pid in processes_inside(folder, sessions):
        try:
            os.kill(pid, signal.SIGKILL)
            stopped.append(f'process {pid}')
        except OSError:
            pass
    if state:
        write_state(folder, state)
    return stopped


def cmd_stop(root, folder, delete):
    """Stops a playground and, with delete, removes its folder; returns the exit code."""
    label = read_state(folder).get('target') or str(folder.relative_to(root))
    if not folder.is_dir():
        say(f'no playground: {label}')
        return EXIT_OK
    stopped = stop(folder)
    say(f'stopped: {label}' + (f' ({", ".join(stopped)})' if stopped else ' (nothing was running)'))
    if delete:
        remove(folder)
        with_parent = folder.parent
        try:
            with_parent.rmdir()
        except OSError:
            pass
        say(f'deleted: {folder.relative_to(root)}')
    return EXIT_OK


def status_lines(root, folder, detail):
    """Returns the status lines of one playground."""
    state = read_state(folder)
    services = state.get('services', [])
    alive = [entry for entry in services if running(entry)]
    word = 'running' if alive and len(alive) == len(services) else 'partial' if alive else 'stopped'
    ports = ','.join(f'{entry["name"]}:{entry["port"]}' for entry in alive) or '-'
    lines = [f'playground: {state.get("target") or folder.relative_to(root)} {word} ports={ports}']
    if detail:
        for entry in services:
            state_word = 'running' if entry in alive else 'stopped'
            lines.append(f'  {entry.get("name")} {entry.get("version", "")} {entry.get("url", "")} {state_word}')
        for entry in state.get('left_out', []):
            lines.append(f'  left out: {entry.get("name")}: {entry.get("reason")}')
        lines.append(f'  folder: {folder.relative_to(root)}')
    return lines


def cmd_status(root, folders, detail):
    """Prints the status of the playgrounds given, else of every one of the workspace; returns the exit code."""
    if not folders:
        folders = sorted(path.parent for path in (root / '.work' / 'playgrounds').glob(f'*/*/{STATE_FILE}'))
        if not folders:
            say('no playground')
    for folder in folders:
        if not (folder / STATE_FILE).is_file():
            say(f'no playground: {folder.relative_to(root)}')
            continue
        for line in status_lines(root, folder, detail):
            say(line)
    return EXIT_OK


def take(options, name):
    """Removes '<name> <value>' from options and returns the value ('' when absent); raises ValueError when the value
    is missing."""
    if name not in options:
        return ''
    index = options.index(name)
    if index + 1 >= len(options) or options[index + 1].startswith('--'):
        raise ValueError(f'{name} needs a value')
    value = options[index + 1]
    del options[index : index + 2]
    return value


def main(argv, environ=None):
    """Parses the command line and runs a subcommand; returns the exit code."""
    environ = dict(os.environ if environ is None else environ)
    if argv and argv[0] in ('--help', '-h'):
        print(__doc__.strip())
        return EXIT_OK
    if not argv or argv[0] not in ('start', 'stop', 'status'):
        print('error: a subcommand is needed: start, stop or status (--help)', file=sys.stderr)
        return EXIT_USAGE
    command, options = argv[0], list(argv[1:])
    compose_args = []
    if '--' in options:
        index = options.index('--')
        options, compose_args = options[:index], options[index + 1 :]
    try:
        root_text = take(options, '--root')
        folder_text = take(options, '--folder')
        source_text = take(options, '--source') if command == 'start' else ''
        target = take(options, '--target') if command == 'start' else ''
        flags = {'stop': ('--delete',), 'status': ('--detail',)}.get(command, ())
        unknown = [option for option in options if option not in flags]
        if unknown:
            raise ValueError(f'unknown option of {command}: {unknown[0]}')
        if not root_text:
            raise ValueError('--root is needed')
        root = Path(root_text).resolve()
        if command != 'status' and not folder_text:
            raise ValueError('--folder is needed')
        if command == 'start' and (not source_text or not target):
            raise ValueError('start needs --source and --target')
        if compose_args and command != 'start':
            raise ValueError('docker compose options go with start only')
        folder = check_folder(root, folder_text) if folder_text else None
    except ValueError as error:
        print(f'error: {error}', file=sys.stderr)
        return EXIT_USAGE
    if command == 'start':
        return cmd_start(root, Path(source_text).resolve(), folder, target, compose_args, environ)
    if command == 'stop':
        return cmd_stop(root, folder, '--delete' in options)
    return cmd_status(root, [folder] if folder else [], '--detail' in options)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
