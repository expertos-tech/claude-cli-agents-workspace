"""Docker's address pools and networks against the networks of this machine.

A Docker network that takes an address of a network the machine uses (its router, its DNS server, the network of one
of its interfaces) cuts the machine off when that network comes back. Docker hands out addresses from its default
address pools, and its own defaults include 192.168.0.0/16, the range of home networks.

Usage: python3 -I docker-network.py check [--json | --quiet | --box A|C [--point <point>]] [--limit <seconds>]
       python3 -I docker-network.py session-start [--limit <seconds>]
       python3 -I docker-network.py setup [--yes]
       python3 -I docker-network.py fix [--yes]
       python3 -I docker-network.py guard --point <point> [--project <name>] [--limit <seconds>]
       python3 -I docker-network.py --help

check   Reads the engine (docker info, docker network ls/inspect, a 5-second limit) and the IPv4 networks of this
        machine (Linux and WSL: ip -j route, ip -j addr, /etc/resolv.conf or resolvectl dns; macOS: netstat -rn,
        ifconfig, scutil --dns), leaving out loopback, link-local, multicast and Docker's own bridges and veths.
        A conflict: the pools are not set (Docker then takes its defaults, which include 192.168.0.0/16); a pool lies
        in 192.168.0.0/16 (a pool inside 192.168.255.0/24 is the one exception); a pool or a Docker network overlaps
        a network of this machine, one of its addresses, its router or a DNS server. Prints one line per conflict,
        "conflict: <what>", naming the network, its subnet, its compose project (a task copy's when it starts with
        agent_) and what it collides with; or one "ok:" line.
        --json prints {"docker", "engine", "pools", "target", "networks", "conflicts", "notes"} instead (target: the
        range the fix would move the pools to, null when they are safe); --quiet prints nothing.
        --box A prints, on a conflict, box A in the person's language: "DOCKER NETWORK CONFLICT", what collides,
        the risk, the cause and what the fix does, then 1. Fix, 2. Go on without fixing. --box C prints box C,
        "DOCKER PUBLISHING BLOCKED", with option 2 by --point: "run without Docker" (a temporary playground) for up
        and deploy, "do not publish now" for rollback, tools, sonar, caw-docker-deploy, caw-test-install, test, or
        with no --point. No conflict: the ok line. The language: "language" of .claude/settings.local.json at the
        workspace root (portuguese or português: Portuguese; spanish or español: Spanish; anything else: English).
        --limit <seconds> (1 to 600): past it, the check stops as if no engine answered: exit 0, nothing printed.
session-start  The SessionStart hook (matcher startup|resume|clear): on a conflict it prints one JSON object, the
        box A as "systemMessage" (Claude Code shows it before any reply, with or without the AI service) and, in
        hookSpecificOutput.additionalContext, what the session does: show box A, ask 1 or 2; 1 runs the fix (asking
        first when Docker restarts), message D when it needs the administrator password, then the check again;
        2 shows message B; nothing is published to Docker while the conflict lasts. No engine answering, no
        conflict, any error, or past the limit (default 10 s): nothing printed. Always exit 0, but 2 on usage.
setup   The pools of the installer: a pool already set that lies outside 192.168.0.0/16 (or inside 192.168.255.0/24)
        and collides with nothing is kept; otherwise the first of 10.213.0.0/16, 10.217.0.0/16, 10.229.0.0/16,
        10.241.0.0/16 (in /24 blocks) and, last, 192.168.255.0/24 (in /28 blocks: 16 networks of 14 hosts, for a VPN
        that routes all of 10.0.0.0/8) that overlaps no network of this machine and no Docker network is set, merged
        into the engine's configuration with every other key kept:
          the system engine  /etc/docker/daemon.json, then systemctl restart docker (service docker restart without
                             systemd); both through sudo, which asks for the administrator password on the terminal
          rootless           ~/.config/docker/daemon.json, then systemctl --user restart docker
          Colima             ~/.colima/<profile>/colima.yaml, key docker:, then colima restart <profile>; read by
                             indentation: a value on its line (docker: {} or a JSON map) gets the pools merged,
                             a nested block gets its default-address-pools replaced or one line added, every other
                             line kept; a tab, an anchor, an alias, a tag, more than one document or a sub-key it
                             cannot delimit is refused with the line to set by hand; the pools are read back from
                             the written file before the restart
          Docker Desktop     ~/.docker/daemon.json; restart Docker Desktop yourself
        Before the restart it asks on the terminal ([y/N]), saying that running containers stop; --yes skips the
        question (a session asks the person in its reply first). When it needs the administrator password inside a
        Claude Code session (CLAUDECODE=1) or with no terminal, it runs nothing, prints what to run in a terminal
        outside Claude Code, and exits 3.
fix     The fix of the conflicts (aiwp network --fix, or aiwp network --fix --yes; a session runs it after box A or
        box C, with --yes once the person agreed to the restart). A conflicting network of a task copy (compose
        project agent_<MMDD>-<slug>) goes with its group: docker compose -p <group> down (containers and networks;
        volumes and images kept), then docker network rm of what is left of it. A conflicting network of another
        project is never touched: it is named with the command to remove it, once its containers stop. Pools not set,
        in 192.168.0.0/16 (outside 192.168.255.0/24) or colliding move as setup moves them (the same files and
        restart). Before the restart it asks on the terminal, unless --yes; with no terminal and no --yes, nothing
        changes. When the pools need the administrator password inside
        a Claude Code session or with no terminal, nothing runs at all: message D, exit 3. Then the check runs again;
        exit 0 only when it passes. Run again, it changes nothing more.
guard   The check before a publication to Docker (aiwp-cmds.sh up, deploy and rollback, run-tools.sh up,
        my-docker.sh up, sonar.sh up):
        no engine answers or nothing collides: exit 0, nothing printed. A conflict: box C of --point (as --box C),
        exit 3. The check does not finish within --limit (default 30 s): one blocked: line, exit 3, so nothing is
        published blind. --project <name>: the check after a publication; only a colliding network of that compose
        project blocks, and the caller takes that project down.

Exit codes:
  check  0 no Docker engine answers, or nothing collides; 1 a conflict; 2 usage error
  session-start  0 always; 2 usage error
  setup  0 the pools are safe (kept or set); 1 failed, refused at the question, or no Docker engine answers;
         3 needs the administrator password (the command to run is printed); 2 usage error
  fix    0 nothing collides after it; 1 failed, refused at the question, or conflicts remain (each named);
         3 needs the administrator password (message D printed, nothing changed); 2 usage error
  guard  0 publish; 3 blocked (box C printed, or the check did not finish); 2 usage error

Environment:
  CLAUDE_PROJECT_DIR    the workspace root, where .claude/settings.local.json gives the language (default: the folder
                        above this script's folder)
Environment (tests only):
  AIWP_NET_DOCKER      the docker executable (default: docker on PATH)
  AIWP_NET_HOST_JSON    a file {"routes": [...], "addresses": [...], "gateways": [...], "dns": [...]} that replaces
                        the probes of the machine; a route is "<cidr>" or {"dst", "dev"}, an address "<ip>[/len]" or
                        {"address", "dev"}
  AIWP_NET_DAEMON_JSON  the daemon.json to write (system, rootless and Desktop engines)
  AIWP_NET_COLIMA_DIR   the Colima folder (default: COLIMA_HOME, else ~/.colima)
  AIWP_NET_ENGINE       the engine kind: system, rootless, colima or desktop
  AIWP_NET_SUDO         the sudo executable
  AIWP_NET_RESTART      the restart command, run as given with no sudo, so a test never restarts Docker

Examples:
  python3 -I scripts/docker-network.py check
  python3 -I scripts/docker-network.py check --json
  python3 -I scripts/docker-network.py check --box A
  python3 -I scripts/docker-network.py check --box C --point up
  python3 -I scripts/docker-network.py setup
  python3 -I scripts/docker-network.py fix
  python3 -I scripts/docker-network.py guard --point up
"""

import ipaddress
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import textwrap
import time

# The pools the setup and the fix choose from, in order, each (base, the size of the networks Docker takes from it).
# 192.168.255.0/24 is the last resort, for a machine whose VPN routes the whole of 10.0.0.0/8: a /24 holds 16 networks
# of /28 (14 hosts each).
CANDIDATES = (
    ('10.213.0.0/16', 24),
    ('10.217.0.0/16', 24),
    ('10.229.0.0/16', 24),
    ('10.241.0.0/16', 24),
    ('192.168.255.0/24', 28),
)
POOL_SIZE = 24
HOME_RANGE = ipaddress.ip_network('192.168.0.0/16')
# The one part of HOME_RANGE a pool may lie in: home routers rarely use it. A pool there still conflicts with any
# network of the machine or Docker network it overlaps, like any other pool.
SPARE_RANGE = ipaddress.ip_network('192.168.255.0/24')
COPY_PREFIX = 'agent_'
PROJECT_LABEL = 'com.docker.compose.project'
BRIDGE_OPTION = 'com.docker.network.bridge.name'
POOLS_KEY = 'default-address-pools'
FIX_COMMAND = 'aiwp network --fix'
ENGINES = ('system', 'rootless', 'colima', 'desktop')
DOCKER_TIMEOUT = 5
RESTART_WAIT = 60
RESTART_POLL = 2
# Docker's own devices on the host: the default bridge, the swarm bridge, a user network's br-<first 12 of its id>,
# and the veth pair of each container. Their routes and addresses are Docker's, not the machine's networks.
DOCKER_DEVICE_RE = re.compile(r'^(docker0|docker_gwbridge|br-[0-9a-f]{12}|veth[0-9a-z]+)$')
LOOPBACK_DEVICES = ('lo', 'lo0')
SYSTEM_DAEMON_JSON = '/etc/docker/daemon.json'
RESOLV_CONF = '/etc/resolv.conf'
RESOLVED_CONF = '/run/systemd/resolve/resolv.conf'
SYSTEMD_DIR = '/run/systemd/system'
TTY = '/dev/tty'
SESSION_LIMIT = 10
GUARD_LIMIT = 30
# A task copy's compose project, as scripts/agent-copy.py names it: the fix removes only these.
COPY_GROUP_RE = re.compile(r'^agent_[0-9]{4}-[a-z0-9][a-z0-9-]*$')
PROJECT_RE = re.compile(r'^[a-z0-9][a-z0-9_-]*$')
DOWN_TIMEOUT = 180
MAX_LIMIT = 600
# Where a publication stops (box C): option 2 is the playground for the project's app, "do not publish now" elsewhere.
POINTS = ('up', 'deploy', 'rollback', 'tools', 'sonar', 'caw-docker-deploy', 'caw-test-install', 'test')
PLAYGROUND_POINTS = ('up', 'deploy')
BOX_WIDTH = 61
BOX_SHOWN = 6
BULLET = '• '
# Claude Code caps each string of a hook's JSON at 10 000 characters.
HOOK_CAP = 9500
MESSAGE_D = (
    "This fix changes Docker's configuration and needs your administrator password, which cannot be typed from "
    'here. Open a terminal outside Claude Code, run the command below, and say when it ends, so the check runs '
    f'again:\n  {FIX_COMMAND}'
)


class Refused(Exception):
    """A step that cannot run, with the message for the person."""


# --- commands


def run(args, timeout=DOCKER_TIMEOUT, cwd=None, env=None):
    """Runs a command and returns (exit code, stdout, stderr); 127 when it is not found, 124 on a timeout."""
    try:
        done = subprocess.run(args, capture_output=True, text=True, timeout=timeout, check=False, cwd=cwd, env=env)
    except (FileNotFoundError, PermissionError):
        return 127, '', f'{args[0]} not found'
    except subprocess.TimeoutExpired:
        return 124, '', f'{args[0]} timed out'
    return done.returncode, done.stdout, done.stderr


def run_live(args):
    """Runs a command with its output on this terminal (what was printed before goes first); returns its exit code
    (127 when it is not found)."""
    sys.stdout.flush()
    sys.stderr.flush()
    try:
        return subprocess.run(args, check=False).returncode
    except (FileNotFoundError, PermissionError):
        return 127


def docker_cmd():
    """Returns the docker executable: AIWP_NET_DOCKER, else docker on PATH."""
    return os.environ.get('AIWP_NET_DOCKER') or 'docker'


def sudo_cmd():
    """Returns the sudo executable: AIWP_NET_SUDO, else sudo on PATH."""
    return os.environ.get('AIWP_NET_SUDO') or 'sudo'


# --- Docker


def docker_info():
    """Returns the engine's docker info as a dict, or None when no engine answers within the time limit."""
    code, out, _ = run([docker_cmd(), 'info', '--format', '{{json .}}'])
    if code != 0:
        return None
    try:
        info = json.loads(out)
    except ValueError:
        return None
    if not isinstance(info, dict) or info.get('ServerErrors') or not info.get('ServerVersion'):
        return None
    return info


def read_pools(info):
    """Returns the default address pools of docker info as [(network, size)], or [] when none is set."""
    pools = []
    for entry in info.get('DefaultAddressPools') or []:
        try:
            base = ipaddress.ip_network(entry.get('Base', ''), strict=False)
        except (ValueError, AttributeError):
            continue
        if base.version == 4:
            pools.append((base, int(entry.get('Size') or POOL_SIZE)))
    return pools


def network_entry(raw):
    """Returns the fields of one docker network inspect entry the rule reads: name, id, project, subnets, bridge."""
    labels = raw.get('Labels') or {}
    options = raw.get('Options') or {}
    net_id = raw.get('Id') or ''
    subnets = []
    for config in (raw.get('IPAM') or {}).get('Config') or []:
        try:
            subnet = ipaddress.ip_network(config.get('Subnet', ''), strict=False)
        except (ValueError, AttributeError):
            continue
        if subnet.version == 4:
            subnets.append(subnet)
    bridge = options.get(BRIDGE_OPTION) or ''
    if not bridge and raw.get('Driver') == 'bridge' and net_id:
        bridge = f'br-{net_id[:12]}'
    project = labels.get(PROJECT_LABEL) or ''
    return {
        'name': raw.get('Name') or net_id[:12],
        'id': net_id,
        'project': project,
        'copy': project.startswith(COPY_PREFIX),
        'subnets': subnets,
        'bridge': bridge,
    }


def docker_networks():
    """Returns the engine's networks (network_entry each); [] when they cannot be read."""
    docker = docker_cmd()
    code, out, _ = run([docker, 'network', 'ls', '-q', '--no-trunc'])
    ids = out.split()
    if code != 0 or not ids:
        return []
    code, out, _ = run([docker, 'network', 'inspect', *ids], timeout=DOCKER_TIMEOUT * 3)
    if code != 0:
        return []
    try:
        data = json.loads(out)
    except ValueError:
        return []
    return [network_entry(raw) for raw in data if isinstance(raw, dict)] if isinstance(data, list) else []


def colima_profile():
    """Returns the Colima profile the docker command talks to, or '' when it is not Colima."""
    host = os.environ.get('DOCKER_HOST') or ''
    found = re.search(r'/\.colima/([^/]+)/docker\.sock', host)
    if found:
        return found.group(1)
    code, out, _ = run([docker_cmd(), 'context', 'show'])
    name = out.strip() if code == 0 else ''
    if name == 'colima':
        return 'default'
    if name.startswith('colima-'):
        return name[len('colima-') :]
    return ''


def engine_kind(info):
    """Returns (kind, Colima profile) of the engine: system, rootless, colima or desktop (AIWP_NET_ENGINE wins)."""
    forced = os.environ.get('AIWP_NET_ENGINE') or ''
    if forced:
        return forced, (colima_profile() or 'default') if forced == 'colima' else ''
    if 'Docker Desktop' in (info.get('OperatingSystem') or ''):
        return 'desktop', ''
    if any('rootless' in str(option) for option in info.get('SecurityOptions') or []):
        return 'rootless', ''
    profile = colima_profile()
    if profile:
        return 'colima', profile
    return 'system', ''


# --- the machine


def to_network(text):
    """Returns an IPv4 network for a CIDR or a bare address (a /32), or None for anything else."""
    try:
        net = ipaddress.ip_network(str(text).strip(), strict=False)
    except ValueError:
        return None
    return net if net.version == 4 else None


def to_address(text):
    """Returns an IPv4 address from '<ip>' or '<ip>/<len>', or None for anything else."""
    try:
        addr = ipaddress.ip_interface(str(text).strip()).ip
    except ValueError:
        return None
    return addr if addr.version == 4 else None


def ignored(net):
    """Returns True for what is never a network of the machine: loopback, link-local, multicast, unspecified."""
    return net.is_loopback or net.is_link_local or net.is_multicast or net.is_unspecified or net.prefixlen == 0


def empty_host():
    """Returns an empty description of the machine's networks."""
    return {'routes': [], 'addresses': [], 'gateways': [], 'dns': []}


def add_route(host, dst, dev):
    """Adds an on-link route (a network and its device) unless it is ignored."""
    net = to_network(dst)
    if net is not None and not ignored(net) and dev not in LOOPBACK_DEVICES:
        host['routes'].append((net, dev or ''))


def add_address(host, text, dev):
    """Adds an address of the machine (and its device) unless it is ignored."""
    addr = to_address(text)
    if addr is not None and not ignored(ipaddress.ip_network(addr)) and dev not in LOOPBACK_DEVICES:
        host['addresses'].append((addr, dev or ''))


def add_point(host, key, text):
    """Adds a gateway or a DNS server unless it is ignored or already there."""
    addr = to_address(text)
    if addr is not None and not ignored(ipaddress.ip_network(addr)) and addr not in host[key]:
        host[key].append(addr)


def host_from_json(path):
    """Returns the machine's networks from the test file of AIWP_NET_HOST_JSON."""
    with open(path, encoding='utf-8') as handle:
        data = json.load(handle)
    host = empty_host()
    for route in data.get('routes') or []:
        if isinstance(route, dict):
            add_route(host, route.get('dst', ''), route.get('dev', ''))
        else:
            add_route(host, route, '')
    for address in data.get('addresses') or []:
        if isinstance(address, dict):
            add_address(host, address.get('address', ''), address.get('dev', ''))
        else:
            add_address(host, address, '')
    for key in ('gateways', 'dns'):
        for value in data.get(key) or []:
            add_point(host, key, value)
    return host


def parse_ip_routes(host, text):
    """Reads `ip -j route show table main`: on-link routes (no gateway) and the default gateways."""
    try:
        routes = json.loads(text or '[]')
    except ValueError:
        return
    for route in routes if isinstance(routes, list) else []:
        if not isinstance(route, dict) or route.get('type') in ('unreachable', 'blackhole', 'prohibit'):
            continue
        if route.get('dst') == 'default':
            add_point(host, 'gateways', route.get('gateway', ''))
        elif not route.get('gateway'):
            add_route(host, route.get('dst', ''), route.get('dev', ''))


def parse_ip_addresses(host, text):
    """Reads `ip -j addr show`: the IPv4 addresses of each interface."""
    try:
        links = json.loads(text or '[]')
    except ValueError:
        return
    for link in links if isinstance(links, list) else []:
        if not isinstance(link, dict):
            continue
        for info in link.get('addr_info') or []:
            if info.get('family') == 'inet':
                add_address(host, info.get('local', ''), link.get('ifname', ''))


def nameservers(text):
    """Returns the nameserver addresses of a resolv.conf text, in order."""
    found = []
    for line in (text or '').splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[0] == 'nameserver':
            found.append(parts[1])
    return found


def read_text(path):
    """Returns a file's text, or '' when it cannot be read."""
    try:
        with open(path, encoding='utf-8', errors='replace') as handle:
            return handle.read()
    except OSError:
        return ''


def parse_resolvectl(host, text):
    """Reads `resolvectl dns`: the IPv4 DNS servers of each link but Docker's own, and the global ones."""
    for line in (text or '').splitlines():
        found = re.match(r'^(?:Global|Link \d+ \(([^)]*)\)):(.*)$', line.strip())
        if not found or DOCKER_DEVICE_RE.match(found.group(1) or ''):
            continue
        for token in found.group(2).split():
            add_point(host, 'dns', token.split('%')[0])


def linux_dns(host):
    """Adds the DNS servers of Linux and WSL: resolv.conf, and behind the 127.0.0.53 stub resolvectl or its file."""
    servers = nameservers(read_text(RESOLV_CONF))
    for server in servers:
        add_point(host, 'dns', server)
    if host['dns'] or not servers:
        return
    code, out, _ = run(['resolvectl', 'dns'])
    if code == 0:
        parse_resolvectl(host, out)
    if not host['dns']:
        for server in nameservers(read_text(RESOLVED_CONF)):
            add_point(host, 'dns', server)


def mac_destination(text):
    """Returns the network of a destination of macOS netstat: '192.168.0' is 192.168.0.0/24, '10/8' is 10.0.0.0/8."""
    base, _, length = text.partition('/')
    parts = base.split('.')
    if not 1 <= len(parts) <= 4 or not all(part.isdigit() for part in parts):
        return None
    prefix = length if length else str(8 * len(parts))
    return to_network('.'.join(parts + ['0'] * (4 - len(parts))) + '/' + prefix)


def parse_netstat(host, text):
    """Reads `netstat -rn -f inet` of macOS: on-link routes (gateway link#N or a MAC) and the default gateways."""
    for line in (text or '').splitlines():
        parts = line.split()
        if len(parts) < 4 or parts[0] == 'Destination':
            continue
        dest, gateway, dev = parts[0], parts[1], parts[3]
        if dest == 'default':
            add_point(host, 'gateways', gateway)
            continue
        if not (gateway.startswith('link#') or re.match(r'^[0-9a-f]{1,2}(:[0-9a-f]{1,2}){5}$', gateway)):
            continue
        net = mac_destination(dest)
        if net is not None:
            add_route(host, str(net), dev)


def parse_ifconfig(host, text):
    """Reads `ifconfig` of macOS: the IPv4 address of each interface."""
    dev = ''
    for line in (text or '').splitlines():
        if line and not line[0].isspace():
            dev = line.split(':', 1)[0]
            continue
        parts = line.split()
        if len(parts) >= 2 and parts[0] == 'inet':
            add_address(host, parts[1], dev)


def parse_scutil(host, text):
    """Reads `scutil --dns` of macOS: every IPv4 nameserver."""
    for line in (text or '').splitlines():
        found = re.match(r'^\s*nameserver\[\d+\]\s*:\s*(\S+)', line)
        if found:
            add_point(host, 'dns', found.group(1))


def host_networks(notes):
    """Returns the machine's IPv4 networks: on-link routes, addresses, gateways, DNS servers; notes what failed."""
    path = os.environ.get('AIWP_NET_HOST_JSON') or ''
    if path:
        try:
            return host_from_json(path)
        except (OSError, ValueError, AttributeError) as error:
            notes.append(f'AIWP_NET_HOST_JSON could not be read: {error}')
            return empty_host()
    host = empty_host()
    if sys.platform == 'darwin':
        probes = (
            (['netstat', '-rn', '-f', 'inet'], parse_netstat),
            (['ifconfig'], parse_ifconfig),
            (['scutil', '--dns'], parse_scutil),
        )
    else:
        probes = (
            (['ip', '-j', 'route', 'show', 'table', 'main'], parse_ip_routes),
            (['ip', '-j', 'addr', 'show'], parse_ip_addresses),
        )
    for args, parse in probes:
        code, out, err = run(args)
        if code == 0:
            parse(host, out)
        else:
            notes.append(f'{" ".join(args)} failed: {err.strip() or code}')
    if sys.platform != 'darwin':
        linux_dns(host)
    return host


# --- the rule


def own_devices(networks):
    """Returns the bridge names of Docker's networks: their routes and addresses are Docker's own."""
    return {net['bridge'] for net in networks if net['bridge']}


def machine_items(host, devices):
    """Returns the machine's networks as (network, description) pairs: router, DNS, on-link networks, addresses."""

    def docker_device(dev):
        """Returns True for a device of Docker."""
        return bool(dev) and (dev in devices or bool(DOCKER_DEVICE_RE.match(dev)))

    items = [(ipaddress.ip_network(addr), f'your router {addr}') for addr in host['gateways']]
    items += [(ipaddress.ip_network(addr), f'your DNS server {addr}') for addr in host['dns']]
    routes = [(net, dev) for net, dev in host['routes'] if not docker_device(dev)]
    for net, dev in routes:
        items.append((net, f'the network {net} of {dev}' if dev else f'the network {net}'))
    for addr, dev in host['addresses']:
        if docker_device(dev) or any(addr in net and dev == rdev for net, rdev in routes):
            continue
        items.append((ipaddress.ip_network(addr), f'your address {addr} on {dev}' if dev else f'your address {addr}'))
    seen, unique = set(), []
    for net, text in items:
        if text not in seen:
            seen.add(text)
            unique.append((net, text))
    return unique


def collisions(subnet, items):
    """Returns the descriptions of the machine's networks a subnet overlaps."""
    return [text for net, text in items if subnet.overlaps(net)]


def join(parts):
    """Joins descriptions as 'a', 'a and b', 'a, b and c'."""
    return parts[0] if len(parts) == 1 else ', '.join(parts[:-1]) + ' and ' + parts[-1]


def network_label(net, subnet):
    """Returns '<name> (<subnet>, <owner>)' of a Docker network: a task copy's or a compose project's."""
    owner = ''
    if net['copy']:
        owner = f', task copy {net["project"]}'
    elif net['project']:
        owner = f', compose project {net["project"]}'
    return f'{net["name"]} ({subnet}{owner})'


def in_home(base):
    """Returns True when a pool overlaps 192.168.0.0/16, the range of home networks, outside 192.168.255.0/24."""
    return base.overlaps(HOME_RANGE) and not base.subnet_of(SPARE_RANGE)


def candidates_text():
    """Returns the candidate pools as '10.213.0.0/16, ... and 192.168.255.0/24 (size 28)', for the messages."""
    return join([base if size == POOL_SIZE else f'{base} (size {size})' for base, size in CANDIDATES])


def conflicts_of(pools, networks, host):
    """Returns the conflicts of the rule (BR-3), each a dict with its kind, subject, subnet and its line of text."""
    items = machine_items(host, own_devices(networks))
    found = []
    if not pools:
        text = "Docker's address pools are not set, so Docker takes its defaults, which include 192.168.0.0/16"
        found.append({'kind': 'pools-unset', 'subject': '', 'subnet': '', 'collides': [], 'text': text})
    for base, size in pools:
        if in_home(base):
            text = f"Docker's address pool {base} (size {size}) lies in {HOME_RANGE}, the range of home networks"
            found.append({'kind': 'pool-home', 'subject': str(base), 'subnet': str(base), 'collides': [], 'text': text})
            continue
        hits = collisions(base, items)
        if hits:
            text = f"Docker's address pool {base} (size {size}) overlaps {join(hits)}"
            found.append({'kind': 'pool', 'subject': str(base), 'subnet': str(base), 'collides': hits, 'text': text})
    for net in networks:
        for subnet in net['subnets']:
            hits = collisions(subnet, items)
            if hits:
                found.append(
                    {
                        'kind': 'network',
                        'subject': net['name'],
                        'subnet': str(subnet),
                        'id': net['id'],
                        'project': net['project'],
                        'copy': net['copy'],
                        'collides': hits,
                        'text': f'the Docker network {network_label(net, subnet)} overlaps {join(hits)}',
                    }
                )
    return found


def check_state():
    """Reads Docker and the machine and applies the rule: the dict --json prints (the boxes of later stages use it)."""
    notes = []
    info = docker_info()
    if info is None:
        return {
            'docker': False,
            'engine': '',
            'pools': None,
            'target': None,
            'networks': 0,
            'conflicts': [],
            'notes': notes,
        }
    pools = read_pools(info)
    networks = docker_networks()
    host = host_networks(notes)
    items = machine_items(host, own_devices(networks))
    target = None if safe_pools(pools, items) else choose_pool(items, networks)
    return {
        'docker': True,
        'engine': engine_kind(info)[0],
        'pools': [{'base': str(base), 'size': size} for base, size in pools],
        'target': str(target) if target else None,
        'networks': len(networks),
        'conflicts': conflicts_of(pools, networks, host),
        'notes': notes,
    }


def pools_text(pools):
    """Returns the pools as '10.213.0.0/16 (size 24)', joined."""
    return ', '.join(f'{base} (size {size})' for base, size in pools) or 'not set'


def cmd_check(mode, box='', point='', limit=0):
    """The check subcommand: prints the conflicts (or ok), as plain lines, a box, JSON or nothing; exit 0 or 1."""
    state = within(limit, check_state)
    if state is None:
        return 0
    code = 1 if state['conflicts'] else 0
    if mode == 'json':
        print(json.dumps(state, indent=2))
        return code
    if mode == 'quiet':
        return code
    for note in state['notes']:
        print(f'note: {note}', file=sys.stderr)
    if not state['docker']:
        print('ok: no Docker engine answers; nothing to check')
        return 0
    if code and box:
        lang = language_code()
        print(box_a(state, lang) if box == 'A' else box_c(state, point, lang))
        return code
    for conflict in state['conflicts']:
        print(f'conflict: {conflict["text"]}')
    if not code:
        print(ok_line(state))
    return code


def ok_line(state):
    """Returns the ok line of a check with an engine and no conflict: its pools and how many networks it has."""
    pools = pools_text([(item['base'], item['size']) for item in state['pools']])
    return (
        f"ok: Docker's address pools {pools} and its {state['networks']} networks collide with no network of this "
        'machine'
    )


# --- time limit


class Deadline(Exception):
    """The time limit of a run (--limit, or the one of session-start) passed."""


def on_alarm(_signum, _frame):
    """Raises Deadline when the alarm of the time limit rings."""
    raise Deadline


def within(limit, func):
    """Returns func(), or None when it does not end within limit seconds; 0 runs it with no limit."""
    if not limit:
        return func()
    previous = signal.signal(signal.SIGALRM, on_alarm)
    signal.alarm(limit)
    try:
        return func()
    except Deadline:
        return None
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, previous)


# --- the person's language and the boxes (BR-4, BR-6)

TEXTS = {
    'en': {
        'title_a': 'DOCKER NETWORK CONFLICT',
        'title_c': 'DOCKER PUBLISHING BLOCKED',
        'what': 'What:',
        'risk': 'Risk:',
        'cause': 'Cause:',
        'fix': 'Fix:',
        'why': 'Why:',
        'option1': 'Option 1:',
        'option2': 'Option 2:',
        'risk_text': 'the machine can lose the internet and DNS at any moment, and this session with it.',
        'cause_text': 'Docker hands out addresses from ranges common in home networks.',
        'remains': 'the network conflict remains: ',
        'why_text': "publishing would create another network in the same situation, and if the machine's network goes "
        'down I can no longer fix it.',
        'option1_text': 'fix now, then publish to Docker.',
        'playground_text': 'run without Docker, in a temporary playground: everything in portable versions inside the '
        "playground folder, nothing installed on the machine, and the app runs without Docker's isolation.",
        'wait_text': 'do not publish now: the rest of the work goes on, and publishing waits for the fix.',
        'choice_fix': 'Fix',
        'choice_go_on': 'Go on without fixing',
        'choice_playground': 'Run without Docker',
        'choice_wait': 'Do not publish now',
        'network': 'the network {name} ({subnet}) uses {hits}.',
        'pools_unset': "Docker's address pools are not set: Docker takes its defaults, which include 192.168.0.0/16, "
        'the range of home networks.',
        'pool_home': "Docker's address pool {base} lies in 192.168.0.0/16, the range of home networks.",
        'pool': "Docker's address pool {base} covers {hits}.",
        'router': 'the address of your router ({0})',
        'dns': 'the address of your DNS server ({0})',
        'net_dev': 'the range of the network {0} of {1}',
        'net': 'the range of the network {0}',
        'addr_dev': 'your address {0} on {1}',
        'addr': 'your address {0}',
        'and': ' and ',
        'more': 'and {n} more: aiwp network lists them all.',
        'fix_copies': 'removes the conflicting networks of task copies',
        'fix_pool': 'moves Docker to the range {target}',
        'fix_restart': 'Docker restarts, and running containers stop.',
        'fix_others': 'A network of another project is not removed: the fix names it with the command to remove it.',
        'message_b': 'Agreed, the session goes on. While the conflict lasts, the workspace publishes nothing to '
        "Docker. The reason is simple: if the machine's network goes down, I lose the connection to the AI service and "
        'can no longer fix anything, nor tell you. When it is time to publish, I offer to run without Docker. To fix '
        f'it whenever you want, run `{FIX_COMMAND}` in a terminal or open a new session.',
        'message_d': MESSAGE_D,
    },
    'pt': {
        'title_a': 'CONFLITO DE REDE NO DOCKER',
        'title_c': 'PUBLICAÇÃO NO DOCKER BLOQUEADA',
        'what': 'O quê:',
        'risk': 'Risco:',
        'cause': 'Causa:',
        'fix': 'Correção:',
        'why': 'Por quê:',
        'option1': 'Opção 1:',
        'option2': 'Opção 2:',
        'risk_text': 'a máquina pode perder a internet e o DNS a qualquer momento, e esta sessão junto.',
        'cause_text': 'o Docker distribui endereços de faixas comuns em redes domésticas.',
        'remains': 'o conflito de rede continua: ',
        'why_text': 'publicar criaria outra rede na mesma situação, e se a rede da máquina cair eu não consigo mais '
        'corrigir.',
        'option1_text': 'corrigir agora e publicar no Docker em seguida.',
        'playground_text': 'subir sem Docker, num playground temporário: tudo em versões portáteis dentro da pasta do '
        'playground, nada instalado na máquina, e o app fica sem o isolamento do Docker.',
        'wait_text': 'não publicar agora: o resto do trabalho segue, e a publicação espera a correção.',
        'choice_fix': 'Corrigir',
        'choice_go_on': 'Seguir sem corrigir',
        'choice_playground': 'Subir sem Docker',
        'choice_wait': 'Não publicar agora',
        'network': 'a rede {name} ({subnet}) usa {hits}.',
        'pools_unset': 'as faixas de endereços do Docker não estão definidas: o Docker usa as padrão, que incluem '
        '192.168.0.0/16, a faixa das redes domésticas.',
        'pool_home': 'a faixa de endereços {base} do Docker fica em 192.168.0.0/16, a faixa das redes domésticas.',
        'pool': 'a faixa de endereços {base} do Docker cobre {hits}.',
        'router': 'o endereço do seu roteador ({0})',
        'dns': 'o endereço do seu servidor DNS ({0})',
        'net_dev': 'a faixa da rede {0} de {1}',
        'net': 'a faixa da rede {0}',
        'addr_dev': 'o seu endereço {0} em {1}',
        'addr': 'o seu endereço {0}',
        'and': ' e ',
        'more': 'e mais {n}: aiwp network lista todos.',
        'fix_copies': 'remove as redes de cópia em conflito',
        'fix_pool': 'passa o Docker para a faixa {target}',
        'fix_restart': 'O Docker reinicia, e os containers em execução param.',
        'fix_others': 'A rede de outro projeto não é removida: a correção mostra o comando para removê-la.',
        'message_b': 'Combinado, a sessão segue. Enquanto o conflito existir, o workspace não publica nada no Docker. '
        'O motivo é simples: se a rede da máquina cair, eu perco a conexão com o serviço de IA e não consigo mais '
        'corrigir nada, nem avisar você. Na hora de publicar, ofereço subir sem Docker. Para corrigir quando quiser, '
        f'rode `{FIX_COMMAND}` num terminal ou abra uma nova sessão.',
        'message_d': 'Esta correção mexe na configuração do Docker e precisa da sua senha de administrador. Eu não '
        'consigo digitá-la daqui. Abra um terminal fora do Claude Code, rode o comando abaixo e me avise quando '
        f'terminar, para eu conferir de novo:\n  {FIX_COMMAND}',
    },
    'es': {
        'title_a': 'CONFLICTO DE RED EN DOCKER',
        'title_c': 'PUBLICACIÓN EN DOCKER BLOQUEADA',
        'what': 'Qué:',
        'risk': 'Riesgo:',
        'cause': 'Causa:',
        'fix': 'Corrección:',
        'why': 'Por qué:',
        'option1': 'Opción 1:',
        'option2': 'Opción 2:',
        'risk_text': 'la máquina puede perder internet y el DNS en cualquier momento, y esta sesión con ella.',
        'cause_text': 'Docker reparte direcciones de rangos comunes en redes domésticas.',
        'remains': 'el conflicto de red continúa: ',
        'why_text': 'publicar crearía otra red en la misma situación, y si la red de la máquina cae ya no puedo '
        'corregirlo.',
        'option1_text': 'corregir ahora y publicar en Docker después.',
        'playground_text': 'levantar sin Docker, en un playground temporal: todo en versiones portátiles dentro de la '
        'carpeta del playground, nada instalado en la máquina, y la app queda sin el aislamiento de Docker.',
        'wait_text': 'no publicar ahora: el resto del trabajo sigue, y la publicación espera la corrección.',
        'choice_fix': 'Corregir',
        'choice_go_on': 'Seguir sin corregir',
        'choice_playground': 'Levantar sin Docker',
        'choice_wait': 'No publicar ahora',
        'network': 'la red {name} ({subnet}) usa {hits}.',
        'pools_unset': 'los rangos de direcciones de Docker no están definidos: Docker usa los predeterminados, que '
        'incluyen 192.168.0.0/16, el rango de las redes domésticas.',
        'pool_home': 'el rango de direcciones {base} de Docker está en 192.168.0.0/16, el rango de las redes '
        'domésticas.',
        'pool': 'el rango de direcciones {base} de Docker cubre {hits}.',
        'router': 'la dirección de tu router ({0})',
        'dns': 'la dirección de tu servidor DNS ({0})',
        'net_dev': 'el rango de la red {0} de {1}',
        'net': 'el rango de la red {0}',
        'addr_dev': 'tu dirección {0} en {1}',
        'addr': 'tu dirección {0}',
        'and': ' y ',
        'more': 'y {n} más: aiwp network los lista todos.',
        'fix_copies': 'elimina las redes de copia en conflicto',
        'fix_pool': 'pasa Docker al rango {target}',
        'fix_restart': 'Docker se reinicia, y los contenedores en ejecución se detienen.',
        'fix_others': 'La red de otro proyecto no se elimina: la corrección muestra el comando para eliminarla.',
        'message_b': 'De acuerdo, la sesión sigue. Mientras exista el conflicto, el workspace no publica nada en '
        'Docker. El motivo es simple: si la red de la máquina cae, pierdo la conexión con el servicio de IA y ya no '
        'puedo corregir nada, ni avisarte. Al momento de publicar, ofrezco levantar sin Docker. Para corregirlo '
        f'cuando quieras, ejecuta `{FIX_COMMAND}` en una terminal o abre una nueva sesión.',
        'message_d': 'Esta corrección cambia la configuración de Docker y necesita tu contraseña de administrador. No '
        'puedo escribirla desde aquí. Abre una terminal fuera de Claude Code, ejecuta el comando de abajo y avísame '
        f'cuando termine, para que lo compruebe de nuevo:\n  {FIX_COMMAND}',
    },
}
# The descriptions of machine_items, read back to say them in the person's language.
HIT_PATTERNS = (
    ('router', re.compile(r'^your router (\S+)$')),
    ('dns', re.compile(r'^your DNS server (\S+)$')),
    ('net_dev', re.compile(r'^the network (\S+) of (\S+)$')),
    ('net', re.compile(r'^the network (\S+)$')),
    ('addr_dev', re.compile(r'^your address (\S+) on (\S+)$')),
    ('addr', re.compile(r'^your address (\S+)$')),
)


def workspace_root():
    """Returns the workspace root: CLAUDE_PROJECT_DIR, else the folder above this script's folder."""
    return os.environ.get('CLAUDE_PROJECT_DIR') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def language_code(root=None):
    """Returns en, pt or es from "language" of .claude/settings.local.json at the workspace root (en by default)."""
    path = os.path.join(root or workspace_root(), '.claude', 'settings.local.json')
    try:
        with open(path, encoding='utf-8') as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return 'en'
    value = str(data.get('language') or '' if isinstance(data, dict) else '').strip().lower()
    if 'portug' in value or re.match(r'^pt([-_ ]|$)', value):
        return 'pt'
    if any(word in value for word in ('spanish', 'español', 'espanol', 'castellano')) or re.match(
        r'^es([-_ ]|$)', value
    ):
        return 'es'
    return 'en'


def message_d(lang):
    """Returns message D, the fix that needs the administrator password, in a language (en, pt, es)."""
    return TEXTS.get(lang, TEXTS['en'])['message_d']


def say_hit(text, words):
    """Returns one description of machine_items in the language of words; an unknown one as it is."""
    for key, pattern in HIT_PATTERNS:
        found = pattern.match(text)
        if found:
            return words[key].format(*found.groups())
    return text


def say_hits(hits, words):
    """Returns descriptions joined as 'a', 'a and b', 'a, b and c' in the language of words."""
    said = [say_hit(text, words) for text in hits] or ['?']
    return said[0] if len(said) == 1 else ', '.join(said[:-1]) + words['and'] + said[-1]


def say_conflict(conflict, words):
    """Returns one conflict of conflicts_of as a sentence in the language of words."""
    kind = conflict['kind']
    if kind == 'pools-unset':
        return words['pools_unset']
    if kind == 'pool-home':
        return words['pool_home'].format(base=conflict['subject'])
    hits = say_hits(conflict['collides'], words)
    if kind == 'pool':
        return words['pool'].format(base=conflict['subject'], hits=hits)
    return words['network'].format(name=conflict['subject'], subnet=conflict['subnet'], hits=hits)


def say_conflicts(conflicts, words, lead=''):
    """Returns the paragraphs of the conflicts after a lead: one sentence, or a bullet each (at most BOX_SHOWN)."""
    said = [say_conflict(conflict, words) for conflict in conflicts[:BOX_SHOWN]]
    if len(conflicts) > BOX_SHOWN:
        said.append(words['more'].format(n=len(conflicts) - BOX_SHOWN))
    if len(said) == 1:
        return [lead + said[0]]
    return ([lead.strip()] if lead else []) + [BULLET + text for text in said]


def say_fix(state, words):
    """Returns what the fix does for these conflicts: the copies' networks, the pools, another project's networks."""
    conflicts = state['conflicts']
    networks = [item for item in conflicts if item['kind'] == 'network']
    actions = []
    if any(item.get('copy') for item in networks):
        actions.append(words['fix_copies'])
    moves = any(item['kind'] != 'network' for item in conflicts)
    if moves:
        actions.append(words['fix_pool'].format(target=state.get('target') or CANDIDATES[0][0]))
    sentences = []
    if actions:
        sentences.append(words['and'].join(actions) + '.')
    if moves:
        sentences.append(words['fix_restart'])
    if any(not item.get('copy') for item in networks):
        sentences.append(words['fix_others'])
    return ' '.join(sentences)


def restarts(state):
    """Returns True when the fix of these conflicts moves Docker's pools, which restarts Docker."""
    return any(item['kind'] != 'network' for item in state['conflicts'])


def frame(icon, title, rows, choices):
    """Returns a box: a title line, rows (label, paragraphs) wrapped beside their label, then the numbered choices."""
    column = max(10, max(len(label) for label, _ in rows) + 1)
    width = BOX_WIDTH - 2 - column
    head = f'╭─ {icon} {title} '
    lines = [head + '─' * max(3, BOX_WIDTH - len(head))]
    for label, paragraphs in rows:
        first = True
        for paragraph in paragraphs:
            indent = ' ' * len(BULLET) if paragraph.startswith(BULLET) else ''
            wrapped = textwrap.wrap(
                paragraph, width, subsequent_indent=indent, break_long_words=False, break_on_hyphens=False
            )
            for text in wrapped:
                lines.append('│ ' + (label if first else '').ljust(column) + text)
                first = False
    lines.append('╰' + '─' * (BOX_WIDTH - 1))
    lines += [f'  {number}. {choice}' for number, choice in enumerate(choices, 1)]
    return '\n'.join(lines)


def box_a(state, lang):
    """Returns box A, the conflict at the session start, in a language: what, risk, cause, fix; 1. Fix, 2. Go on."""
    words = TEXTS.get(lang, TEXTS['en'])
    rows = [
        (words['what'], say_conflicts(state['conflicts'], words)),
        (words['risk'], [words['risk_text']]),
        (words['cause'], [words['cause_text']]),
        (words['fix'], [say_fix(state, words)]),
    ]
    return frame('⚠', words['title_a'], rows, [words['choice_fix'], words['choice_go_on']])


def box_c(state, point, lang):
    """Returns box C, a publication blocked, in a language; option 2 is the playground for up and deploy only."""
    words = TEXTS.get(lang, TEXTS['en'])
    said = say_conflicts(state['conflicts'], words, words['remains'])
    playground = point in PLAYGROUND_POINTS
    rows = [
        (words['what'], said),
        (words['why'], [words['why_text']]),
        (words['option1'], [words['option1_text']]),
        (words['option2'], [words['playground_text' if playground else 'wait_text']]),
    ]
    choices = [words['choice_fix'], words['choice_playground' if playground else 'choice_wait']]
    return frame('⛔', words['title_c'], rows, choices)


# --- session start


def clip(text):
    """Returns a text cut to the cap of a hook's JSON string."""
    return text if len(text) <= HOOK_CAP else text[: HOOK_CAP - 1] + '…'


def session_context(state, lang, box):
    """Returns the additionalContext of the SessionStart hook: what the session does about the conflict."""
    words = TEXTS.get(lang, TEXTS['en'])
    script = 'python3 -I scripts/docker-network.py'
    if restarts(state):
        confirm = (
            'The fix restarts Docker: first say, in the conversation, that its running containers stop, and ask the '
            f'person to confirm; on yes, run `{script} fix --yes`'
        )
    else:
        confirm = f'Run `{script} fix --yes`'
    return '\n'.join(
        [
            'Docker network check (SessionStart, scripts/docker-network.py): a Docker network or address pool '
            "collides with a network of this machine. If the machine's network goes down, this session loses the AI "
            'service and can fix nothing.',
            'Your first reply, before anything else, shows the box below exactly as it is, in a text block, and asks '
            'the person, in their language, to choose 1 or 2; wait for the answer.',
            box,
            f'Answer 1 (fix): {confirm}, from the workspace root. Exit 3: it needs the administrator password, which '
            'a session cannot type: show message D below exactly, run nothing else for the fix, and stop until the '
            f'person says it ended. Otherwise show what it printed. Then run `{script} check` and say the result.',
            "Answer 2 (go on): show message B below exactly, then go on with the person's request.",
            f'While `{script} check` exits 1, publish nothing to Docker and create no Docker network: no docker '
            'network create, docker compose up/create/run, docker stack deploy, aiwp-cmds.sh up or deploy, run-tools, '
            "my-docker or sonar; the workspace's own validation containers (validate.sh, the gate) are not "
            'publications.',
            'Message B:',
            words['message_b'],
            'Message D:',
            message_d(lang),
        ]
    )


def session_output(state, lang):
    """Returns the hook JSON of a conflict: systemMessage (box A for the person) and the additionalContext."""
    box = clip(box_a(state, lang))
    return {
        'systemMessage': box,
        'hookSpecificOutput': {
            'hookEventName': 'SessionStart',
            'additionalContext': clip(session_context(state, lang, box)),
        },
    }


def read_hook_input():
    """Reads the hook's JSON on stdin to its end, so the writer never fails; it is not used."""
    if not sys.stdin.isatty():
        sys.stdin.read()


def session_start_state():
    """Reads the hook input, then the state of the check: what session-start runs within its time limit."""
    read_hook_input()
    return check_state()


def cmd_session_start(limit):
    """The session-start subcommand: one JSON object on a conflict, else nothing; never fails the session."""
    try:
        state = within(limit, session_start_state)
        if not state or not state['conflicts']:
            return 0
        text = json.dumps(session_output(state, language_code()), ensure_ascii=False)
    except Exception:  # noqa: BLE001 - the SessionStart hook must never fail or block the session
        return 0
    print(text)
    return 0


# --- setup


def safe_pools(pools, items):
    """Returns True when pools are set, lie outside 192.168.0.0/16 (192.168.255.0/24 allowed) and overlap no network
    of the machine."""
    return bool(pools) and all(not in_home(base) and not collisions(base, items) for base, _ in pools)


def choose_pool(items, networks):
    """Returns the first candidate that overlaps no network of the machine and no Docker network, or None."""
    taken = [subnet for net in networks for subnet in net['subnets']]
    for candidate, _size in CANDIDATES:
        base = ipaddress.ip_network(candidate)
        if not collisions(base, items) and not any(base.overlaps(subnet) for subnet in taken):
            return base
    return None


def config_target(kind, profile):
    """Returns the file that holds the pools for an engine kind."""
    override = os.environ.get('AIWP_NET_DAEMON_JSON') or ''
    home = os.path.expanduser('~')
    if kind == 'colima':
        folder = os.environ.get('AIWP_NET_COLIMA_DIR') or os.environ.get('COLIMA_HOME') or os.path.join(home, '.colima')
        return os.path.join(folder, profile or 'default', 'colima.yaml')
    if override:
        return override
    if kind == 'rootless':
        config = os.environ.get('XDG_CONFIG_HOME') or os.path.join(home, '.config')
        return os.path.join(config, 'docker', 'daemon.json')
    if kind == 'desktop':
        return os.path.join(home, '.docker', 'daemon.json')
    return SYSTEM_DAEMON_JSON


def restart_command(kind, profile):
    """Returns the command that restarts the engine (AIWP_NET_RESTART wins), or None for Docker Desktop."""
    if kind == 'desktop':
        return None
    override = os.environ.get('AIWP_NET_RESTART') or ''
    if override:
        return shlex.split(override)
    if kind == 'rootless':
        return ['systemctl', '--user', 'restart', 'docker']
    if kind == 'colima':
        return ['colima', 'restart', profile or 'default']
    if os.path.isdir(SYSTEMD_DIR) and shutil.which('systemctl'):
        return ['systemctl', 'restart', 'docker']
    return ['service', 'docker', 'restart']


def restart_needs_root(kind):
    """Returns True when restarting the engine needs sudo: the system engine, run by a user other than root."""
    return kind == 'system' and not os.environ.get('AIWP_NET_RESTART') and os.geteuid() != 0


def pool_size(base):
    """Returns the size of the networks Docker takes from a base: its candidate's, else 24."""
    return dict(CANDIDATES).get(str(base), POOL_SIZE)


def pools_value(base):
    """Returns the pools setting of Docker for a base: [{"base": ..., "size": 24}] (28 for 192.168.255.0/24)."""
    return [{'base': str(base), 'size': pool_size(base)}]


def daemon_content(path, base):
    """Returns daemon.json with the pools set and every other key kept; refuses a file that is not a JSON object."""
    data = {}
    if os.path.exists(path):
        try:
            with open(path, encoding='utf-8') as handle:
                text = handle.read()
        except OSError as error:
            raise Refused(f'cannot read {path}: {error}') from error
        if text.strip():
            try:
                data = json.loads(text)
            except ValueError as error:
                raise Refused(f'{path} is not valid JSON ({error}); fix it by hand first') from error
            if not isinstance(data, dict):
                raise Refused(f'{path} is not a JSON object; fix it by hand first')
    data[POOLS_KEY] = pools_value(base)
    return json.dumps(data, indent=2) + '\n'


# colima.yaml is read by indentation, with no YAML library: the top-level docker: key, its sub-keys, document markers,
# and what makes a text unsafe to edit that way (an anchor, an alias, a tag or a merge key).
DOCKER_KEY = re.compile(r'^(docker|"docker"|\'docker\')\s*:(?=\s|$)')
POOLS_SUBKEY = re.compile(r'^(default-address-pools|"default-address-pools"|\'default-address-pools\')\s*:(?=\s|$)')
YAML_SUBKEY = re.compile(r'^[^\s#\-?&*!|>%@`{\[][^#]*?:(\s|$)|^"[^"]*"\s*:(\s|$)|^\'[^\']*\'\s*:(\s|$)')
YAML_UNSAFE = re.compile(r'(^|[\s\[{,])[&*!][^\s,\]}]|(^|[\s{,])<<\s*:')
YAML_COMMENT = re.compile(r'(^|\s+)#.*$')


class Unreadable(Exception):
    """colima.yaml holds a shape this module does not edit by indentation; the message says which."""


def yaml_lines(text):
    """Returns the lines of a text, each with its line end (only a newline ends a line, as in YAML)."""
    return re.findall(r'[^\n]*\n|[^\n]+\Z', text)


def bare(line):
    """Returns a line without its line end."""
    return line.rstrip('\r\n')


def indent_of(line):
    """Returns the number of spaces a line starts with."""
    return len(line) - len(line.lstrip(' '))


def is_content(line):
    """True for a line that holds YAML content: not blank and not a comment."""
    text = bare(line).strip()
    return bool(text) and not text.startswith('#')


def balanced(text):
    """True when the brackets and braces of a flow value close, quoted strings left out."""
    depth, quote, i = 0, '', 0
    while i < len(text):
        char = text[i]
        if quote:
            if char == '\\' and quote == '"':
                i += 1
            elif char == quote:
                quote = ''
        elif char in '"\'':
            quote = char
        elif char in '[{':
            depth += 1
        elif char in ']}':
            depth -= 1
        i += 1
    return depth == 0 and not quote


def yaml_checks(lines):
    """Raises Unreadable for what an edit by indentation cannot read safely: a tab in an indentation, or more than one
    document (a --- after content, or a ... marker)."""
    seen = False
    for line in lines:
        text = bare(line)
        if '\t' in text[: len(text) - len(text.lstrip(' \t'))]:
            raise Unreadable('it indents with a tab')
        if re.match(r'^(---|\.\.\.)(\s|$)', text) and (seen or text.strip() != '---'):
            raise Unreadable('it holds more than one document')
        seen = seen or is_content(line)


def pools_span(lines, first, last, size):
    """Returns (start, end) of the default-address-pools sub-key in lines[first:last] at indentation size (its line and
    the more indented lines after it, trailing comments left out), or None; raises Unreadable for a second one or a
    value whose end it cannot tell (a quoted string or a flow value that does not close)."""
    found = [i for i in range(first, last) if indent_of(lines[i]) == size and POOLS_SUBKEY.match(bare(lines[i])[size:])]
    if len(found) > 1:
        raise Unreadable('its docker: block holds default-address-pools twice')
    if not found:
        return None
    start = end = found[0]
    for i in range(start + 1, last):
        if is_content(lines[i]) and indent_of(lines[i]) <= size:
            break
        if is_content(lines[i]):
            end = i
    value = YAML_COMMENT.sub('', bare(lines[start])[size:].partition(':')[2]).strip()
    text = ' '.join(YAML_COMMENT.sub('', bare(line)) for line in lines[start : end + 1]).partition(':')[2]
    if value[:1] in ('"', "'") and not balanced(value):
        raise Unreadable('its default-address-pools is a quoted text on several lines')
    if value[:1] in ('[', '{') and not balanced(text):
        raise Unreadable('its default-address-pools is a flow value that does not close')
    return start, end + 1


def colima_docker(lines):
    """Returns where the top-level docker: key of colima.yaml lines is: None when there is none; ('flow', line, value
    text) for a value on its line (an empty block counts as {}); ('block', line, indentation, pools span or None) for
    a nested block. Raises Unreadable for a shape it does not edit by indentation."""
    yaml_checks(lines)
    headers = [i for i, line in enumerate(lines) if DOCKER_KEY.match(bare(line))]
    if len(headers) > 1:
        raise Unreadable('it holds the docker: key twice')
    if not headers:
        return None
    head = headers[0]
    value = YAML_COMMENT.sub('', bare(lines[head])[DOCKER_KEY.match(bare(lines[head])).end() :]).strip()
    if value:
        return 'flow', head, value
    ends = (i for i in range(head + 1, len(lines)) if is_content(lines[i]) and not indent_of(lines[i]))
    last = next(ends, len(lines))
    body = [i for i in range(head + 1, last) if is_content(lines[i])]
    if not body:
        if last < len(lines) and bare(lines[last]).startswith('-'):
            raise Unreadable('its docker: key is a list')
        return 'flow', head, '{}'
    size = indent_of(lines[body[0]])
    for i in body:
        text = bare(lines[i])
        if YAML_UNSAFE.search(YAML_COMMENT.sub('', text)):
            raise Unreadable('its docker: block holds an anchor, an alias, a tag or a merge key')
        if indent_of(text) < size:
            raise Unreadable('its docker: block is not indented evenly')
        if indent_of(text) == size and not YAML_SUBKEY.match(text[size:]):
            raise Unreadable('its docker: block is not a mapping of keys')
    return 'block', head, size, pools_span(lines, head + 1, last, size)


def colima_pools(text):
    """Returns the default-address-pools of the docker: key of a colima.yaml text, read by indentation as
    colima_content writes it (a JSON value on the key's line), or None when it cannot tell."""
    lines = yaml_lines(text)
    try:
        where = colima_docker(lines)
    except Unreadable:
        return None
    if where is None:
        return None
    try:
        if where[0] == 'flow':
            data = json.loads(where[2])
            return data.get(POOLS_KEY) if isinstance(data, dict) else None
        if where[3] is None:
            return None
        line = bare(lines[where[3][0]])[where[2] :]
        return json.loads(YAML_COMMENT.sub('', line.partition(':')[2]).strip())
    except ValueError:
        return None


def colima_content(path, base):
    """Returns colima.yaml with the pools under its docker: key, every other line, comment and key kept byte for byte:
    a value on the key's line (docker: {} or a JSON flow map) is merged; a nested block gets its
    default-address-pools replaced (with its own indented lines), else one line added at the block's indentation; no
    key, one docker: line added. Refuses what it cannot read by indentation (a tab, an anchor, an alias, a tag, more
    than one document, a sub-key it cannot delimit), with the line to set by hand; the result is read back the same
    way before it is returned."""
    try:
        with open(path, encoding='utf-8', newline='') as handle:
            lines = yaml_lines(handle.read())
    except OSError as error:
        raise Refused(f'cannot read {path} ({error.strerror}): start Colima once (colima start), then again') from error
    pools = json.dumps(pools_value(base))
    manual = f'set it by hand under docker: in {path}: {POOLS_KEY}: {pools}'
    newline = next((line[len(bare(line)) :] for line in lines if line != bare(line)), '\n')
    try:
        where = colima_docker(lines)
    except Unreadable as error:
        raise Refused(f'{path} is not in a form this script edits ({error}); {manual}') from error
    if where is None:
        if lines and lines[-1] == bare(lines[-1]):
            lines[-1] += newline
        lines.append('docker: ' + json.dumps({POOLS_KEY: pools_value(base)}) + newline)
    elif where[0] == 'flow':
        head, value = where[1], where[2]
        try:
            data = json.loads(value)
        except ValueError as error:
            raise Refused(f'the docker: key of {path} is not in a form this script edits; {manual}') from error
        if not isinstance(data, dict):
            raise Refused(f'the docker: key of {path} is not a mapping; {manual}')
        data[POOLS_KEY] = pools_value(base)
        text = bare(lines[head])
        key = DOCKER_KEY.match(text).group(0)
        comment = YAML_COMMENT.search(text[len(key) :])
        tail = comment.group(0) if comment else ''
        lines[head] = key + ' ' + json.dumps(data) + tail + lines[head][len(text) :]
    else:
        head, size, span = where[1], where[2], where[3]
        line = ' ' * size + f'{POOLS_KEY}: {pools}' + newline
        if span is None:
            lines.insert(head + 1, line)
        else:
            lines[span[0] : span[1]] = [line]
    content = ''.join(lines)
    if colima_pools(content) != pools_value(base):
        raise Refused(f'{path} does not read back with the new pools; {manual}')
    return content


def writable(path):
    """Returns True when this user can write the file: the nearest existing folder above it, and the file itself."""
    folder = os.path.dirname(os.path.abspath(path))
    while not os.path.isdir(folder) and os.path.dirname(folder) != folder:
        folder = os.path.dirname(folder)
    if not os.access(folder, os.W_OK):
        return False
    return not os.path.exists(path) or os.access(path, os.W_OK)


def write_file(path, content):
    """Writes a file this user owns: a temporary file beside it, then a rename; the mode of the old file is kept."""
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    mode = os.stat(path).st_mode & 0o777 if os.path.exists(path) else 0o644
    handle, temp = tempfile.mkstemp(prefix='.aiwp-', dir=folder)
    try:
        with os.fdopen(handle, 'w', encoding='utf-8') as out:
            out.write(content)
        os.chmod(temp, mode)
        os.replace(temp, path)
    except OSError:
        if os.path.exists(temp):
            os.unlink(temp)
        raise


def sudo_write(path, content):
    """Writes a root-owned file through sudo (mkdir -p, then cp keeps an existing file's owner and mode)."""
    handle, temp = tempfile.mkstemp(prefix='aiwp-daemon-')
    try:
        with os.fdopen(handle, 'w', encoding='utf-8') as out:
            out.write(content)
        os.chmod(temp, 0o644)
        sudo = sudo_cmd()
        if run_live([sudo, 'mkdir', '-p', os.path.dirname(path)]) != 0 or run_live([sudo, 'cp', temp, path]) != 0:
            raise Refused(f'sudo could not write {path}')
    finally:
        os.unlink(temp)


def in_session():
    """Returns True inside a Claude Code session (CLAUDECODE=1): it cannot take a password."""
    return os.environ.get('CLAUDECODE') == '1'


def has_tty():
    """Returns True when the terminal (/dev/tty) can be opened for a question."""
    try:
        os.close(os.open(TTY, os.O_RDWR))
    except OSError:
        return False
    return True


def ask(question):
    """Asks a [y/N] question on the terminal; returns True only for y or yes."""
    try:
        with open(TTY, 'w', encoding='utf-8') as out, open(TTY, encoding='utf-8') as answers:
            out.write(question)
            out.flush()
            answer = answers.readline()
    except OSError:
        return False
    return answer.strip().lower() in ('y', 'yes')


def wait_for_pools(base):
    """Waits for the engine to answer with the new pools after a restart; returns True when it does in time."""
    deadline = time.monotonic() + RESTART_WAIT
    while True:
        info = docker_info()
        if info is not None and [str(item[0]) for item in read_pools(info)] == [str(base)]:
            return True
        if time.monotonic() >= deadline:
            return False
        time.sleep(RESTART_POLL)


def pool_plan(kind, profile, base):
    """Returns what setting a pool takes: the file and its new content, the restart command, whether this user writes
    the file, and whether the administrator password is needed; refuses a file it cannot edit."""
    target = config_target(kind, profile)
    restart = restart_command(kind, profile)
    content = colima_content(target, base) if kind == 'colima' else daemon_content(target, base)
    direct = writable(target)
    return {
        'kind': kind,
        'base': base,
        'target': target,
        'content': content,
        'restart': restart,
        'direct': direct,
        'root': not direct or (restart is not None and restart_needs_root(kind)),
    }


def password_blocked(plan):
    """Returns True when the plan needs the administrator password where none can be typed (a session, no terminal)."""
    return plan['root'] and (in_session() or not has_tty())


def confirm_restart(plan, yes, fix=False):
    """Asks on the terminal before Docker restarts (not with --yes or with no restart); returns True to go on. With no
    terminal it says how to run it again: for the fix (fix=True), with the commands that take --yes."""
    if plan['restart'] is None or yes:
        return True
    if not has_tty():
        again = 'Run it in a terminal, or with --yes once the person agreed'
        if fix:
            again = (
                f'Run {FIX_COMMAND} in a terminal, or {FIX_COMMAND} --yes once the person agreed (in a Claude Code '
                'session: python3 -I scripts/docker-network.py fix --yes)'
            )
        print(
            f'error: no terminal to ask before restarting Docker; nothing changed. {again}: Docker restarts and its '
            'running containers stop.'
        )
        return False
    question = f'Docker restarts now to use {plan["base"]}: its running containers stop. Restart Docker? [y/N] '
    if not ask(question):
        print(f'nothing changed: Docker keeps its address pools. Run {FIX_COMMAND} when Docker can restart.')
        return False
    return True


def colima_written(path, base):
    """Reads the pools back from the colima.yaml just written, by indentation; True when they are the new ones, else
    an error printed (nothing restarts)."""
    try:
        with open(path, encoding='utf-8', newline='') as handle:
            found = colima_pools(handle.read())
    except OSError:
        found = None
    if found == pools_value(base):
        return True
    print(f'error: {path} does not read back with the pool {base}; Colima was not restarted', file=sys.stderr)
    return False


def write_pool(plan):
    """Writes the pool of a plan (directly or through sudo) and restarts the engine; returns the exit code."""
    target, base, restart, kind = plan['target'], plan['base'], plan['restart'], plan['kind']
    if plan['direct']:
        write_file(target, plan['content'])
        if kind == 'colima' and not colima_written(target, base):
            return 1
    else:
        print(f'sudo asks for the administrator password to write {target}')
        sudo_write(target, plan['content'])
    print(f'written: {target} ({POOLS_KEY} {base}, size {pool_size(base)}; every other key kept)')
    if restart is None:
        print('restart Docker Desktop (its menu: Restart) for the new address pools to apply')
        return 0
    command = [sudo_cmd(), *restart] if restart_needs_root(kind) else restart
    if run_live(command) != 0:
        print(f'error: Docker did not restart; restart it by hand: {shlex.join(command)}', file=sys.stderr)
        return 1
    if not wait_for_pools(base):
        print(f'error: Docker does not answer with the pool {base} {RESTART_WAIT} s after the restart', file=sys.stderr)
        return 1
    print(f"set: Docker's address pools are {base} in /{pool_size(base)} blocks")
    return 0


def apply_pool(kind, profile, base, yes):
    """Writes the pool into the engine's configuration and restarts it, asking first; returns the exit code."""
    plan = pool_plan(kind, profile, base)
    if password_blocked(plan):
        print(message_d(language_code()))
        return 3
    if not confirm_restart(plan, yes):
        return 1
    return write_pool(plan)


def cmd_setup(yes):
    """The setup subcommand of the installer: keeps a safe pool or sets the first free candidate (BR-2)."""
    info = docker_info()
    if info is None:
        print('error: no Docker engine answers: start Docker and run setup again', file=sys.stderr)
        return 1
    notes = []
    networks = docker_networks()
    items = machine_items(host_networks(notes), own_devices(networks))
    for note in notes:
        print(f'note: {note}', file=sys.stderr)
    pools = read_pools(info)
    if safe_pools(pools, items):
        print(f"kept: Docker's address pools {pools_text(pools)} collide with no network of this machine")
        return 0
    base = choose_pool(items, networks)
    if base is None:
        print(f'error: every candidate pool ({candidates_text()}) collides with a network here', file=sys.stderr)
        return 1
    kind, profile = engine_kind(info)
    print(f"Docker's address pools: {pools_text(pools)}; setting {base} in /{pool_size(base)} blocks ({kind} engine)")
    try:
        return apply_pool(kind, profile, base, yes)
    except (Refused, OSError) as error:
        print(f'error: {error}', file=sys.stderr)
        return 1


# --- fix (BR-5)


def first_line(text):
    """Returns the first non-empty line of a text, or an empty string."""
    for line in (text or '').splitlines():
        if line.strip():
            return line.strip()
    return ''


def compose_down(group):
    """Takes a task copy's group down: docker compose -p <group> down, never -v, from an empty folder and with no
    compose file of the environment, so only that project's containers and networks go; returns (exit code, error)."""
    env = {key: value for key, value in os.environ.items() if key not in ('COMPOSE_FILE', 'COMPOSE_PROJECT_NAME')}
    with tempfile.TemporaryDirectory(prefix='aiwp-down-') as folder:
        code, out, err = run([docker_cmd(), 'compose', '-p', group, 'down'], DOWN_TIMEOUT, cwd=folder, env=env)
    return code, err or out


def split_networks(conflicts):
    """Returns ({copy group: its conflicting networks, one each}, the conflicting networks of other projects)."""
    copies, others, seen = {}, [], set()
    for conflict in conflicts:
        key = conflict.get('id') or conflict['subject']
        if conflict['kind'] != 'network' or key in seen:
            continue
        seen.add(key)
        if conflict.get('copy') and COPY_GROUP_RE.match(conflict.get('project') or ''):
            copies.setdefault(conflict['project'], []).append(conflict)
        else:
            others.append(conflict)
    return copies, others


def remove_copy(group, nets):
    """Removes a task copy's conflicting networks: its group down (so no container holds them), then docker network rm
    of each one still there. Returns True when none is left."""
    code, err = compose_down(group)
    if code == 0:
        print(f'down: the task copy {group} (docker compose -p {group} down; its volumes and images kept)')
    else:
        print(f'attention: docker compose -p {group} down failed: {first_line(err) or code}')
    left = {key for net in docker_networks() for key in (net['id'], net['name'])}
    removed = True
    for net in nets:
        key = net.get('id') or net['subject']
        what = f'the network {net["subject"]} ({net["subnet"]}) of the task copy {group}'
        if key in left:
            code, out, err = run([docker_cmd(), 'network', 'rm', key])
            if code != 0:
                print(f'error: {what} stays: {first_line(err or out) or code}')
                removed = False
                continue
        print(f'removed: {what}')
    return removed


def other_line(conflict):
    """Returns the line that names another project's conflicting network with the command to remove it."""
    name = conflict['subject']
    owner = f'compose project {conflict["project"]}' if conflict.get('project') else 'no compose project'
    return (
        f"kept: the Docker network {name} ({conflict['subnet']}, {owner}) is not a task copy's, so the fix never "
        f'removes it. Stop its containers (docker ps --filter network={shlex.quote(name)}), then remove it: '
        f'docker network rm {shlex.quote(name)}'
    )


def fix_plan(info, state):
    """Returns (the plan of the pools to move, or None when they stay; the exit code that stops the fix, or None)."""
    if not restarts(state):
        return None, None
    if not state['target']:
        print(f'error: every candidate pool ({candidates_text()}) collides with a network here')
        return None, None
    kind, profile = engine_kind(info)
    try:
        plan = pool_plan(kind, profile, ipaddress.ip_network(state['target']))
    except (Refused, OSError) as error:
        print(f'error: {error}; nothing changed')
        return None, 1
    if password_blocked(plan):
        print(message_d(language_code()))
        return None, 3
    return plan, None


def cmd_fix(yes):
    """The fix subcommand (BR-5): the copies' conflicting networks go, another project's are named, the pools move
    (asking before the restart); exit 0 only when the check passes after it, 3 when it needs the password."""
    info = docker_info()
    if info is None:
        print('ok: no Docker engine answers; nothing to fix')
        return 0
    state = check_state()
    for note in state['notes']:
        print(f'note: {note}', file=sys.stderr)
    if not state['conflicts']:
        print(ok_line(state))
        return 0
    plan, stop = fix_plan(info, state)
    if stop is not None:
        return stop
    if plan is not None and not confirm_restart(plan, yes, fix=True):
        return 1
    copies, others = split_networks(state['conflicts'])
    for group, nets in sorted(copies.items()):
        remove_copy(group, nets)
    for conflict in others:
        print(other_line(conflict))
    if plan is not None:
        try:
            write_pool(plan)
        except (Refused, OSError) as error:
            print(f'error: {error}')
    after = check_state()
    if not after['conflicts']:
        print(ok_line(after) if after['docker'] else 'ok: no Docker engine answers; nothing to check')
        return 0
    for conflict in after['conflicts']:
        print(f'conflict: {conflict["text"]}')
    hint = 'remove the networks of other projects named above, then ' if others else ''
    print(f'error: conflicts remain: {hint}run python3 -I scripts/docker-network.py check again')
    return 1


# --- guard (BR-6)


def cmd_guard(point, project, limit):
    """The guard subcommand: the check before a publication (with a project, after it); 0 go on, 3 blocked."""
    state = within(limit, check_state)
    if state is None:
        print(
            f'blocked: the Docker network check did not finish within {limit} s, so nothing is published blind. See '
            'why with python3 -I scripts/docker-network.py check (or aiwp network), then publish again.'
        )
        return 3
    conflicts = state['conflicts']
    if project:
        conflicts = [item for item in conflicts if item['kind'] == 'network' and item.get('project') == project]
    if not conflicts:
        return 0
    print(box_c(dict(state, conflicts=conflicts), point, language_code()))
    return 3


# --- command line


def usage_error(message):
    """Prints a usage error and returns exit code 2."""
    print(f'error: {message}; see --help', file=sys.stderr)
    return 2


def parse_limit(options, default):
    """Removes --limit <seconds> from options; returns (seconds, error message or '')."""
    if '--limit' not in options:
        return default, ''
    index = options.index('--limit')
    value = options[index + 1] if index + 1 < len(options) else ''
    del options[index : index + 2]
    if not value.isdigit() or not 1 <= int(value) <= MAX_LIMIT:
        return default, f'--limit takes whole seconds, 1 to {MAX_LIMIT}'
    return int(value), ''


def take_values(options, names):
    """Removes each '<name> <value>' of names from options; returns ({name: value}, error message or '')."""
    values = {}
    for name in names:
        if name in options:
            index = options.index(name)
            value = options[index + 1] if index + 1 < len(options) else ''
            del options[index : index + 2]
            if not value or value.startswith('--'):
                return {}, f'{name} needs a value'
            values[name] = value
    return values, ''


def parse_check(options):
    """Parses the options of check; returns (keyword arguments of cmd_check, error message or '')."""
    options = list(options)
    limit, error = parse_limit(options, 0)
    if error:
        return {}, error
    values, error = take_values(options, ('--box', '--point'))
    if error:
        return {}, error
    box, point = values.get('--box', ''), values.get('--point', '')
    unknown = [option for option in options if option not in ('--json', '--quiet')]
    if unknown:
        return {}, f'unknown option of check: {unknown[0]}'
    if '--json' in options and '--quiet' in options:
        return {}, '--json and --quiet exclude each other'
    mode = 'json' if '--json' in options else 'quiet' if '--quiet' in options else 'lines'
    if box and box not in ('A', 'C'):
        return {}, '--box takes A or C'
    if box and mode != 'lines':
        return {}, '--box excludes --json and --quiet'
    if point and box != 'C':
        return {}, '--point goes with --box C'
    if box == 'C' and point and point not in POINTS:
        return {}, f'--point takes one of {", ".join(POINTS)}'
    return {'mode': mode, 'box': box, 'point': point, 'limit': limit}, ''


def parse_guard(options):
    """Parses the options of guard; returns (keyword arguments of cmd_guard, error message or '')."""
    options = list(options)
    limit, error = parse_limit(options, GUARD_LIMIT)
    if error:
        return {}, error
    values, error = take_values(options, ('--point', '--project'))
    if error:
        return {}, error
    if options:
        return {}, f'unknown option of guard: {options[0]}'
    point, project = values.get('--point', ''), values.get('--project', '')
    if point not in POINTS:
        return {}, f'guard needs --point, one of {", ".join(POINTS)}'
    if project and not PROJECT_RE.match(project):
        return {}, f'--project takes a compose project name, not {project}'
    return {'point': point, 'project': project, 'limit': limit}, ''


def main(argv):
    """Parses the command line and runs a subcommand; returns the exit code."""
    if argv and argv[0] in ('--help', '-h'):
        print(__doc__.strip())
        return 0
    if not argv:
        return usage_error('a subcommand is needed: check, session-start, setup, fix or guard')
    command, options = argv[0], argv[1:]
    engine = os.environ.get('AIWP_NET_ENGINE') or ''
    if engine and engine not in ENGINES:
        return usage_error(f'AIWP_NET_ENGINE must be one of {", ".join(ENGINES)}, not {engine}')
    if command == 'check':
        args, error = parse_check(options)
        if error:
            return usage_error(error)
        return cmd_check(args.pop('mode'), **args)
    if command == 'session-start':
        options = list(options)
        limit, error = parse_limit(options, SESSION_LIMIT)
        if error or options:
            return usage_error(error or f'unknown option of session-start: {options[0]}')
        return cmd_session_start(limit)
    if command in ('setup', 'fix'):
        unknown = [option for option in options if option != '--yes']
        if unknown:
            return usage_error(f'unknown option of {command}: {unknown[0]}')
        return (cmd_setup if command == 'setup' else cmd_fix)('--yes' in options)
    if command == 'guard':
        args, error = parse_guard(options)
        if error:
            return usage_error(error)
        return cmd_guard(**args)
    return usage_error(f'unknown subcommand: {command}')


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
