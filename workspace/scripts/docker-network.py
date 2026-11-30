"""Docker's address pools and networks against the networks of this machine.

A Docker network that takes an address of a network the machine uses (its router, its DNS server, the network of one
of its interfaces) cuts the machine off when that network comes back. Docker hands out addresses from its default
address pools, and its own defaults include 192.168.0.0/16, the range of home networks.

Usage: python3 -I docker-network.py check [--json | --quiet]
       python3 -I docker-network.py setup [--yes]
       python3 -I docker-network.py --help

check   Reads the engine (docker info, docker network ls/inspect, a 5-second limit) and the IPv4 networks of this
        machine (Linux and WSL: ip -j route, ip -j addr, /etc/resolv.conf or resolvectl dns; macOS: netstat -rn,
        ifconfig, scutil --dns), leaving out loopback, link-local, multicast and Docker's own bridges and veths.
        A conflict: the pools are not set (Docker then takes its defaults, which include 192.168.0.0/16); a pool lies
        in 192.168.0.0/16; a pool or a Docker network overlaps a network of this machine, one of its addresses, its
        router or a DNS server. Prints one line per conflict, "conflict: <what>", naming the network, its subnet, its
        compose project (a task copy's when it starts with agent_) and what it collides with; or one "ok:" line.
        --json prints {"docker", "engine", "pools", "networks", "conflicts", "notes"} instead; --quiet prints nothing.
setup   The pools of the installer: a pool already set that lies outside 192.168.0.0/16 and collides with nothing is
        kept; otherwise the first of 10.213.0.0/16, 10.217.0.0/16, 10.229.0.0/16, 10.241.0.0/16 that overlaps no
        network of this machine and no Docker network is set, in /24 blocks, merged into the engine's configuration
        with every other key kept:
          the system engine  /etc/docker/daemon.json, then systemctl restart docker (service docker restart without
                             systemd); both through sudo, which asks for the administrator password on the terminal
          rootless           ~/.config/docker/daemon.json, then systemctl --user restart docker
          Colima             ~/.colima/<profile>/colima.yaml, key docker:, then colima restart <profile>
          Docker Desktop     ~/.docker/daemon.json; restart Docker Desktop yourself
        Before the restart it asks on the terminal ([y/N]), saying that running containers stop; --yes skips the
        question (a session asks the person in its reply first). When it needs the administrator password inside a
        Claude Code session (CLAUDECODE=1) or with no terminal, it runs nothing, prints what to run in a terminal
        outside Claude Code, and exits 3.

Exit codes:
  check  0 no Docker engine answers, or nothing collides; 1 a conflict; 2 usage error
  setup  0 the pools are safe (kept or set); 1 failed, refused at the question, or no Docker engine answers;
         3 needs the administrator password (the command to run is printed); 2 usage error

Environment (tests only):
  AIWP_NET_DOCKER       the docker executable (default: docker on PATH)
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
  python3 -I scripts/docker-network.py setup
"""

import ipaddress
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time

CANDIDATES = ('10.213.0.0/16', '10.217.0.0/16', '10.229.0.0/16', '10.241.0.0/16')
POOL_SIZE = 24
HOME_RANGE = ipaddress.ip_network('192.168.0.0/16')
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
MESSAGE_D = (
    "This fix changes Docker's configuration and needs your administrator password, which cannot be typed from "
    'here. Open a terminal outside Claude Code, run the command below, and say when it ends, so the check runs '
    f'again:\n  {FIX_COMMAND}'
)


class Refused(Exception):
    """A step that cannot run, with the message for the person."""


# --- commands


def run(args, timeout=DOCKER_TIMEOUT):
    """Runs a command and returns (exit code, stdout, stderr); 127 when it is not found, 124 on a timeout."""
    try:
        done = subprocess.run(args, capture_output=True, text=True, timeout=timeout, check=False)
    except (FileNotFoundError, PermissionError):
        return 127, '', f'{args[0]} not found'
    except subprocess.TimeoutExpired:
        return 124, '', f'{args[0]} timed out'
    return done.returncode, done.stdout, done.stderr


def run_live(args):
    """Runs a command with its output on this terminal; returns its exit code (127 when it is not found)."""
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


def conflicts_of(pools, networks, host):
    """Returns the conflicts of the rule (BR-3), each a dict with its kind, subject, subnet and its line of text."""
    items = machine_items(host, own_devices(networks))
    found = []
    if not pools:
        text = "Docker's address pools are not set, so Docker takes its defaults, which include 192.168.0.0/16"
        found.append({'kind': 'pools-unset', 'subject': '', 'subnet': '', 'collides': [], 'text': text})
    for base, size in pools:
        if base.overlaps(HOME_RANGE):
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
        return {'docker': False, 'engine': '', 'pools': None, 'networks': 0, 'conflicts': [], 'notes': notes}
    pools = read_pools(info)
    networks = docker_networks()
    host = host_networks(notes)
    return {
        'docker': True,
        'engine': engine_kind(info)[0],
        'pools': [{'base': str(base), 'size': size} for base, size in pools],
        'networks': len(networks),
        'conflicts': conflicts_of(pools, networks, host),
        'notes': notes,
    }


def pools_text(pools):
    """Returns the pools as '10.213.0.0/16 (size 24)', joined."""
    return ', '.join(f'{base} (size {size})' for base, size in pools) or 'not set'


def cmd_check(mode):
    """The check subcommand: prints the conflicts (or ok), as plain lines, JSON or nothing; exit 0 or 1."""
    state = check_state()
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
    for conflict in state['conflicts']:
        print(f'conflict: {conflict["text"]}')
    if not code:
        pools = pools_text([(item['base'], item['size']) for item in state['pools']])
        print(
            f"ok: Docker's address pools {pools} and its {state['networks']} networks collide with no network "
            'of this machine'
        )
    return code


# --- setup


def safe_pools(pools, items):
    """Returns True when pools are set, lie outside 192.168.0.0/16 and overlap no network of the machine."""
    return bool(pools) and all(not base.overlaps(HOME_RANGE) and not collisions(base, items) for base, _ in pools)


def choose_pool(items, networks):
    """Returns the first candidate that overlaps no network of the machine and no Docker network, or None."""
    taken = [subnet for net in networks for subnet in net['subnets']]
    for candidate in CANDIDATES:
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


def pools_value(base):
    """Returns the pools setting of Docker for a base: [{"base": ..., "size": 24}]."""
    return [{'base': str(base), 'size': POOL_SIZE}]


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


def colima_content(path, base):
    """Returns colima.yaml with the pools in its docker: key (JSON flow, valid YAML), every other line kept."""
    try:
        with open(path, encoding='utf-8') as handle:
            lines = handle.read().splitlines()
    except OSError as error:
        raise Refused(f'cannot read {path} ({error.strerror}): start Colima once (colima start), then again') from error
    manual = f'set it by hand under docker: in {path}: {POOLS_KEY}: {json.dumps(pools_value(base))}'
    for index, line in enumerate(lines):
        found = re.match(r'^docker:\s*(.*?)\s*$', line)
        if not found:
            continue
        value = re.sub(r'\s+#.*$', '', found.group(1))
        if not value:
            block = [item for item in lines[index + 1 :] if item.strip() and not item.lstrip().startswith('#')]
            if block and block[0][:1].isspace():
                raise Refused(f'the docker: key of {path} is a block this script does not edit; {manual}')
            value = '{}'
        try:
            data = json.loads(value)
        except ValueError as error:
            raise Refused(f'the docker: key of {path} is not in a form this script edits; {manual}') from error
        if not isinstance(data, dict):
            raise Refused(f'the docker: key of {path} is not a mapping; {manual}')
        data[POOLS_KEY] = pools_value(base)
        lines[index] = 'docker: ' + json.dumps(data)
        return '\n'.join(lines) + '\n'
    return '\n'.join(lines + ['docker: ' + json.dumps({POOLS_KEY: pools_value(base)})]) + '\n'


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


def apply_pool(kind, profile, base, yes):
    """Writes the pool into the engine's configuration and restarts it, asking first; returns the exit code."""
    target = config_target(kind, profile)
    restart = restart_command(kind, profile)
    content = colima_content(target, base) if kind == 'colima' else daemon_content(target, base)
    direct = writable(target)
    needs_root = not direct or (restart is not None and restart_needs_root(kind))
    if needs_root and (in_session() or not has_tty()):
        print(MESSAGE_D)
        return 3
    if restart is not None and not yes:
        if not has_tty():
            print('error: no terminal to ask before restarting Docker; nothing changed. Run setup in a terminal.')
            return 1
        question = f'Docker restarts now to use {base}: its running containers stop. Restart Docker? [y/N] '
        if not ask(question):
            print(f'nothing changed: Docker keeps its address pools. Run {FIX_COMMAND} when Docker can restart.')
            return 1
    if not direct:
        print(f'sudo asks for the administrator password to write {target}')
    if direct:
        write_file(target, content)
    else:
        sudo_write(target, content)
    print(f'written: {target} ({POOLS_KEY} {base}, size {POOL_SIZE}; every other key kept)')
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
    print(f"set: Docker's address pools are {base} in /{POOL_SIZE} blocks")
    return 0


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
        print(f'error: every candidate pool ({", ".join(CANDIDATES)}) collides with a network here', file=sys.stderr)
        return 1
    kind, profile = engine_kind(info)
    print(f"Docker's address pools: {pools_text(pools)}; setting {base} in /{POOL_SIZE} blocks ({kind} engine)")
    try:
        return apply_pool(kind, profile, base, yes)
    except (Refused, OSError) as error:
        print(f'error: {error}', file=sys.stderr)
        return 1


# --- command line


def usage_error(message):
    """Prints a usage error and returns exit code 2."""
    print(f'error: {message}; see --help', file=sys.stderr)
    return 2


def main(argv):
    """Parses the command line and runs a subcommand; returns the exit code."""
    if argv and argv[0] in ('--help', '-h'):
        print(__doc__.strip())
        return 0
    if not argv:
        return usage_error('a subcommand is needed: check or setup')
    command, options = argv[0], argv[1:]
    engine = os.environ.get('AIWP_NET_ENGINE') or ''
    if engine and engine not in ENGINES:
        return usage_error(f'AIWP_NET_ENGINE must be one of {", ".join(ENGINES)}, not {engine}')
    if command == 'check':
        unknown = [option for option in options if option not in ('--json', '--quiet')]
        if unknown:
            return usage_error(f'unknown option of check: {unknown[0]}')
        if '--json' in options and '--quiet' in options:
            return usage_error('--json and --quiet exclude each other')
        mode = 'json' if '--json' in options else 'quiet' if '--quiet' in options else 'lines'
        return cmd_check(mode)
    if command == 'setup':
        unknown = [option for option in options if option != '--yes']
        if unknown:
            return usage_error(f'unknown option of setup: {unknown[0]}')
        return cmd_setup('--yes' in options)
    return usage_error(f'unknown subcommand: {command}')


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
