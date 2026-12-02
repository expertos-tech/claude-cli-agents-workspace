"""Unit tests of scripts/docker-network.py, in-process so the coverage gate measures them.

Every command the module runs goes through its run and run_live, replaced here: no real Docker, sudo or network
probe is reached. The data is invented (acme, billing); tests/docker-network/test-docker-network.sh covers the same
behavior end to end with a fake docker.
"""

import contextlib
import importlib.util
import io
import ipaddress
import json
import os
import signal
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

MODULE_PATH = Path(__file__).resolve().parent.parent / 'docker-network.py'
SPEC = importlib.util.spec_from_file_location('docker_network', MODULE_PATH)
dn = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(dn)

ID_EDGE = '0123456789ab' + '0' * 52
CLEAN_ENV = {
    key: ''
    for key in (
        'AIWP_NET_DOCKER',
        'AIWP_NET_HOST_JSON',
        'AIWP_NET_DAEMON_JSON',
        'AIWP_NET_COLIMA_DIR',
        'AIWP_NET_ENGINE',
        'AIWP_NET_SUDO',
        'AIWP_NET_RESTART',
        'CLAUDECODE',
        'CLAUDE_PROJECT_DIR',
        'DOCKER_HOST',
        'COLIMA_HOME',
    )
}


def net4(text):
    """Returns an IPv4 network."""
    return ipaddress.ip_network(text)


def addr4(text):
    """Returns an IPv4 address."""
    return ipaddress.ip_address(text)


def raw_network(name, subnet, project='', net_id=ID_EDGE, driver='bridge', options=None):
    """Returns a docker network inspect entry."""
    return {
        'Name': name,
        'Id': net_id,
        'Driver': driver,
        'IPAM': {'Config': [{'Subnet': subnet}]},
        'Labels': {'com.docker.compose.project': project} if project else {},
        'Options': options or {},
    }


def home_host():
    """Returns a machine on the home network 192.168.0.0/24, router and DNS 192.168.0.1."""
    host = dn.empty_host()
    host['routes'].append((net4('192.168.0.0/24'), 'wlp2s0'))
    host['addresses'].append((addr4('192.168.0.112'), 'wlp2s0'))
    host['gateways'].append(addr4('192.168.0.1'))
    host['dns'].append(addr4('192.168.0.1'))
    return host


def info(pools=None, **extra):
    """Returns a docker info dict."""
    data = {'ServerVersion': '28.4.0', 'OperatingSystem': 'Ubuntu', 'DefaultAddressPools': pools}
    data.update(extra)
    return data


class FakeRun:
    """Answers the module's run() from a table of command prefixes: (code, stdout, stderr); records each call."""

    def __init__(self, table):
        """Keeps the table: {tuple of leading words: answer}."""
        self.table = table
        self.calls = []

    def __call__(self, args, timeout=None, cwd=None, env=None):
        """Returns the answer of the longest matching prefix, else 127."""
        self.calls.append(list(args))
        for size in range(len(args), 0, -1):
            key = tuple(args[:size])
            if key in self.table:
                return self.table[key]
        return 127, '', 'not found'


class Base(unittest.TestCase):
    """Runs each test with no AIWP_NET_* override and no session set, in a temporary folder."""

    def setUp(self):
        """Clears the environment the module reads and makes a temporary folder."""
        patcher = mock.patch.dict(os.environ, CLEAN_ENV)
        patcher.start()
        self.addCleanup(patcher.stop)
        for key in CLEAN_ENV:
            os.environ.pop(key, None)
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(self._cleanup)
        os.environ['CLAUDE_PROJECT_DIR'] = self.tmp

    def _cleanup(self):
        """Removes the temporary folder, giving write permission back first."""
        for root, dirs, _files in os.walk(self.tmp):
            for name in dirs:
                os.chmod(os.path.join(root, name), 0o755)
        os.chmod(self.tmp, 0o755)
        subprocess.run(['rm', '-rf', self.tmp], check=False)

    def capture(self, func, *args):
        """Runs a function and returns (its result, stdout, stderr)."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            result = func(*args)
        return result, out.getvalue(), err.getvalue()


class CommandsTest(Base):
    """run, run_live and the executables."""

    def test_run(self):
        """A command's output, a missing command, a timeout."""
        code, out, _ = dn.run([sys.executable, '-c', 'print("hi")'])
        self.assertEqual((code, out.strip()), (0, 'hi'))
        self.assertEqual(dn.run([os.path.join(self.tmp, 'none')])[0], 127)
        self.assertEqual(dn.run([sys.executable, '-c', 'import time; time.sleep(5)'], timeout=0.2)[0], 124)
        script = 'import os; print(os.getcwd(), os.environ.get("ACME"))'
        code, out, _ = dn.run([sys.executable, '-c', script], cwd=self.tmp, env={'ACME': 'billing'})
        self.assertEqual(out.split(), [os.path.realpath(self.tmp), 'billing'])
        self.assertEqual(dn.first_line('\n  \n first \nsecond'), 'first')
        self.assertEqual(dn.first_line(None), '')

    def test_run_live(self):
        """The exit code; 127 when missing."""
        self.assertEqual(dn.run_live([sys.executable, '-c', 'raise SystemExit(4)']), 4)
        self.assertEqual(dn.run_live([os.path.join(self.tmp, 'none')]), 127)

    def test_executables(self):
        """docker and sudo from the overrides, else from PATH."""
        self.assertEqual((dn.docker_cmd(), dn.sudo_cmd()), ('docker', 'sudo'))
        os.environ.update(AIWP_NET_DOCKER='/x/docker', AIWP_NET_SUDO='/x/sudo')
        self.assertEqual((dn.docker_cmd(), dn.sudo_cmd()), ('/x/docker', '/x/sudo'))


class DockerTest(Base):
    """docker info, the pools, the networks and the engine kind."""

    def test_docker_info(self):
        """None when the engine does not answer, gives no JSON, an error or no version; the dict otherwise."""
        cases = [
            ((1, '', 'cannot connect'), None),
            ((0, 'not json', ''), None),
            ((0, '[]', ''), None),
            ((0, json.dumps({'ServerErrors': ['down'], 'ServerVersion': '28'}), ''), None),
            ((0, json.dumps({'ServerVersion': ''}), ''), None),
            ((0, json.dumps(info()), ''), info()),
        ]
        for answer, expected in cases:
            with mock.patch.object(dn, 'run', FakeRun({('docker', 'info'): answer})):
                self.assertEqual(dn.docker_info(), expected)

    def test_read_pools(self):
        """IPv4 pools with their size; bad and IPv6 entries skipped; none set is []."""
        self.assertEqual(dn.read_pools(info(None)), [])
        pools = [{'Base': '10.200.0.0/16', 'Size': 24}, {'Base': 'bad'}, {'Base': 'fd00::/8', 'Size': 64}, 'x']
        self.assertEqual(dn.read_pools(info(pools)), [(net4('10.200.0.0/16'), 24)])
        self.assertEqual(dn.read_pools(info([{'Base': '10.1.0.0/16'}])), [(net4('10.1.0.0/16'), 24)])

    def test_network_entry(self):
        """The bridge from the option, else br-<id12> for a bridge; the copy label; IPv4 subnets only."""
        entry = dn.network_entry(raw_network('agent_1120-acme_edge', '192.168.0.0/20', 'agent_1120-acme'))
        self.assertEqual(entry['bridge'], 'br-0123456789ab')
        self.assertTrue(entry['copy'])
        self.assertEqual(entry['subnets'], [net4('192.168.0.0/20')])
        default = dn.network_entry(raw_network('bridge', '172.17.0.0/16', options={dn.BRIDGE_OPTION: 'docker0'}))
        self.assertEqual((default['bridge'], default['copy']), ('docker0', False))
        raw = raw_network('host', '', driver='host')
        raw['IPAM']['Config'] = [{'Subnet': 'fd00::/64'}, {'Subnet': 'bad'}, 'x']
        hostnet = dn.network_entry(raw)
        self.assertEqual((hostnet['bridge'], hostnet['subnets']), ('', []))
        self.assertEqual(dn.network_entry({'Id': ID_EDGE})['name'], '0123456789ab')

    def test_docker_networks(self):
        """[] when ls or inspect fail or give nothing usable; the entries otherwise."""
        listing = (0, ID_EDGE + '\n', '')
        good = (0, json.dumps([raw_network('a', '10.1.0.0/24'), 'x']), '')
        cases = [
            ({('docker', 'network', 'ls'): (1, '', 'down')}, 0),
            ({('docker', 'network', 'ls'): (0, '', '')}, 0),
            ({('docker', 'network', 'ls'): listing, ('docker', 'network', 'inspect'): (1, '', '')}, 0),
            ({('docker', 'network', 'ls'): listing, ('docker', 'network', 'inspect'): (0, 'bad', '')}, 0),
            ({('docker', 'network', 'ls'): listing, ('docker', 'network', 'inspect'): (0, '{}', '')}, 0),
            ({('docker', 'network', 'ls'): listing, ('docker', 'network', 'inspect'): good}, 1),
        ]
        for table, count in cases:
            with mock.patch.object(dn, 'run', FakeRun(table)):
                self.assertEqual(len(dn.docker_networks()), count)

    def test_colima_profile(self):
        """From DOCKER_HOST, else from the docker context; '' for anything else."""
        os.environ['DOCKER_HOST'] = 'unix:///Users/acme/.colima/work/docker.sock'
        self.assertEqual(dn.colima_profile(), 'work')
        os.environ.pop('DOCKER_HOST')
        for answer, expected in (
            ((0, 'colima\n', ''), 'default'),
            ((0, 'colima-dev\n', ''), 'dev'),
            ((0, 'default\n', ''), ''),
            ((1, '', ''), ''),
        ):
            with mock.patch.object(dn, 'run', FakeRun({('docker', 'context', 'show'): answer})):
                self.assertEqual(dn.colima_profile(), expected)

    def test_engine_kind(self):
        """The override wins; Desktop, rootless and Colima are told apart; else the system engine."""
        context = FakeRun({('docker', 'context', 'show'): (0, 'default\n', '')})
        with mock.patch.object(dn, 'run', context):
            os.environ['AIWP_NET_ENGINE'] = 'rootless'
            self.assertEqual(dn.engine_kind(info()), ('rootless', ''))
            os.environ['AIWP_NET_ENGINE'] = 'colima'
            self.assertEqual(dn.engine_kind(info()), ('colima', 'default'))
            os.environ.pop('AIWP_NET_ENGINE')
            self.assertEqual(dn.engine_kind(info(OperatingSystem='Docker Desktop')), ('desktop', ''))
            self.assertEqual(dn.engine_kind(info(SecurityOptions=['name=rootless'])), ('rootless', ''))
            self.assertEqual(dn.engine_kind(info()), ('system', ''))
        with mock.patch.object(dn, 'run', FakeRun({('docker', 'context', 'show'): (0, 'colima\n', '')})):
            self.assertEqual(dn.engine_kind(info()), ('colima', 'default'))


NETSTAT = """Routing tables

Internet:
Destination        Gateway            Flags               Netif Expire
default            192.168.0.1        UGScg                 en0
127                127.0.0.1          UCS                   lo0
169.254            link#14            UCS                   en0      !
192.168.0          link#14            UCS                   en0      !
192.168.0.1/32     link#14            UCS                   en0      !
192.168.0.1        a4:2b:b0:aa:bb:cc  UHLWIir               en0   1186
10/8               10.8.0.1           UGSc                  utun3
10.8               link#20            UCS                   utun3
bad.x              link#14            UCS                   en0
short
"""
IFCONFIG = """lo0: flags=8049<UP,LOOPBACK,RUNNING,MULTICAST> mtu 16384
\tinet 127.0.0.1 netmask 0xff000000
en0: flags=8863<UP,BROADCAST,SMART,RUNNING,SIMPLEX,MULTICAST> mtu 1500
\tinet6 fe80::1%en0 prefixlen 64 scopeid 0xe
\tinet 192.168.0.112 netmask 0xffffff00 broadcast 192.168.0.255
"""
SCUTIL = """DNS configuration

resolver #1
  nameserver[0] : 192.168.0.1
  nameserver[1] : fe80::1
"""


class HostTest(Base):
    """The probes of the machine and their parsers."""

    def test_conversions(self):
        """IPv4 only; ignored ranges."""
        self.assertIsNone(dn.to_network('fd00::/8'))
        self.assertIsNone(dn.to_network('bad'))
        self.assertEqual(dn.to_network('192.168.0.1'), net4('192.168.0.1/32'))
        self.assertIsNone(dn.to_address('fe80::1'))
        self.assertIsNone(dn.to_address('bad'))
        self.assertEqual(dn.to_address('10.0.0.5/8'), addr4('10.0.0.5'))
        for text in ('127.0.0.0/8', '169.254.0.0/16', '224.0.0.0/4', '0.0.0.0/0'):
            self.assertTrue(dn.ignored(net4(text)), text)
        self.assertFalse(dn.ignored(net4('10.0.0.0/8')))

    def test_host_from_json(self):
        """Both forms of routes and addresses; loopback and duplicates left out."""
        path = os.path.join(self.tmp, 'host.json')
        data = {
            'routes': ['10.20.0.0/16', {'dst': '192.168.0.0/24', 'dev': 'wlp2s0'}, {'dst': '127.0.0.0/8', 'dev': 'lo'}],
            'addresses': ['10.20.0.5', {'address': '192.168.0.112/24', 'dev': 'wlp2s0'}],
            'gateways': ['192.168.0.1', '192.168.0.1'],
            'dns': ['127.0.0.53', '192.168.0.1'],
        }
        Path(path).write_text(json.dumps(data), encoding='utf-8')
        host = dn.host_from_json(path)
        self.assertEqual(host['routes'], [(net4('10.20.0.0/16'), ''), (net4('192.168.0.0/24'), 'wlp2s0')])
        self.assertEqual(len(host['addresses']), 2)
        self.assertEqual(host['gateways'], [addr4('192.168.0.1')])
        self.assertEqual(host['dns'], [addr4('192.168.0.1')])

    def test_parse_ip(self):
        """On-link routes, default gateways, inet addresses; bad input ignored."""
        host = dn.empty_host()
        dn.parse_ip_routes(host, 'bad')
        dn.parse_ip_routes(host, '{}')
        routes = [
            {'dst': 'default', 'gateway': '192.168.0.1', 'dev': 'wlp2s0'},
            {'dst': '192.168.0.0/24', 'dev': 'wlp2s0', 'scope': 'link'},
            {'dst': '10.9.0.0/16', 'gateway': '192.168.0.50', 'dev': 'wlp2s0'},
            {'dst': '10.66.0.0/16', 'type': 'blackhole'},
            'x',
        ]
        dn.parse_ip_routes(host, json.dumps(routes))
        self.assertEqual(host['routes'], [(net4('192.168.0.0/24'), 'wlp2s0')])
        self.assertEqual(host['gateways'], [addr4('192.168.0.1')])
        dn.parse_ip_addresses(host, 'bad')
        links = [
            {'ifname': 'lo', 'addr_info': [{'family': 'inet', 'local': '127.0.0.1'}]},
            {'ifname': 'wlp2s0', 'addr_info': [{'family': 'inet', 'local': '192.168.0.112'}, {'family': 'inet6'}]},
            'x',
        ]
        dn.parse_ip_addresses(host, json.dumps(links))
        self.assertEqual(host['addresses'], [(addr4('192.168.0.112'), 'wlp2s0')])

    def test_dns_of_linux(self):
        """resolv.conf; behind the stub, resolvectl, else systemd-resolved's file; nothing when there is none."""
        resolv = os.path.join(self.tmp, 'resolv.conf')
        resolved = os.path.join(self.tmp, 'resolved.conf')
        with mock.patch.object(dn, 'RESOLV_CONF', resolv), mock.patch.object(dn, 'RESOLVED_CONF', resolved):
            Path(resolv).write_text('# c\nnameserver 192.168.0.1\nsearch x\n', encoding='utf-8')
            host = dn.empty_host()
            dn.linux_dns(host)
            self.assertEqual(host['dns'], [addr4('192.168.0.1')])
            Path(resolv).write_text('nameserver 127.0.0.53\n', encoding='utf-8')
            text = 'Global: 1.1.1.1\nLink 3 (wlp2s0): 192.168.0.1 fe80::1%3\nLink 9 (docker0): 10.1.0.1\nnoise\n'
            with mock.patch.object(dn, 'run', FakeRun({('resolvectl', 'dns'): (0, text, '')})):
                host = dn.empty_host()
                dn.linux_dns(host)
            self.assertEqual(host['dns'], [addr4('1.1.1.1'), addr4('192.168.0.1')])
            Path(resolved).write_text('nameserver 10.0.0.2\n', encoding='utf-8')
            with mock.patch.object(dn, 'run', FakeRun({})):
                host = dn.empty_host()
                dn.linux_dns(host)
            self.assertEqual(host['dns'], [addr4('10.0.0.2')])
            os.unlink(resolv)
            host = dn.empty_host()
            dn.linux_dns(host)
            self.assertEqual(host['dns'], [])

    def test_mac_parsers(self):
        """netstat, ifconfig and scutil of macOS."""
        self.assertEqual(dn.mac_destination('192.168.0'), net4('192.168.0.0/24'))
        self.assertEqual(dn.mac_destination('10/8'), net4('10.0.0.0/8'))
        self.assertIsNone(dn.mac_destination('a.b'))
        self.assertIsNone(dn.mac_destination('1.2.3.4.5'))
        host = dn.empty_host()
        dn.parse_netstat(host, NETSTAT)
        self.assertEqual(
            host['routes'],
            [
                (net4('192.168.0.0/24'), 'en0'),
                (net4('192.168.0.1/32'), 'en0'),
                (net4('192.168.0.1/32'), 'en0'),
                (net4('10.8.0.0/16'), 'utun3'),
            ],
        )
        self.assertEqual(host['gateways'], [addr4('192.168.0.1')])
        dn.parse_ifconfig(host, IFCONFIG)
        self.assertEqual(host['addresses'], [(addr4('192.168.0.112'), 'en0')])
        dn.parse_scutil(host, SCUTIL)
        self.assertEqual(host['dns'], [addr4('192.168.0.1')])

    def test_host_networks(self):
        """The JSON override (and a broken one); the probes of Linux and macOS, a failing one noted."""
        path = os.path.join(self.tmp, 'host.json')
        Path(path).write_text('{"gateways": ["192.168.0.1"]}', encoding='utf-8')
        os.environ['AIWP_NET_HOST_JSON'] = path
        notes = []
        self.assertEqual(dn.host_networks(notes)['gateways'], [addr4('192.168.0.1')])
        Path(path).write_text('not json', encoding='utf-8')
        self.assertEqual(dn.host_networks(notes), dn.empty_host())
        self.assertIn('AIWP_NET_HOST_JSON could not be read', notes[0])
        os.environ.pop('AIWP_NET_HOST_JSON')
        routes = json.dumps([{'dst': '192.168.0.0/24', 'dev': 'wlp2s0'}])
        fake = FakeRun({('ip', '-j', 'route'): (0, routes, ''), ('ip', '-j', 'addr'): (1, '', 'denied')})
        notes = []
        with (
            mock.patch.object(dn, 'run', fake),
            mock.patch.object(dn, 'linux_dns'),
            mock.patch.object(dn.sys, 'platform', 'linux'),
        ):
            host = dn.host_networks(notes)
        self.assertEqual(host['routes'], [(net4('192.168.0.0/24'), 'wlp2s0')])
        self.assertEqual(notes, ['ip -j addr show failed: denied'])
        mac = FakeRun({('netstat',): (0, NETSTAT, ''), ('ifconfig',): (0, IFCONFIG, ''), ('scutil',): (0, SCUTIL, '')})
        with mock.patch.object(dn, 'run', mac), mock.patch.object(dn.sys, 'platform', 'darwin'):
            host = dn.host_networks([])
        self.assertEqual(host['dns'], [addr4('192.168.0.1')])


class RuleTest(Base):
    """machine_items and conflicts_of (BR-3)."""

    def test_machine_items(self):
        """Docker's devices left out; an address inside its route not repeated; duplicates once."""
        host = home_host()
        host['routes'] += [
            (net4('10.213.1.0/24'), 'br-0123456789ab'),
            (net4('10.30.0.0/16'), ''),
            (net4('10.5.0.0/16'), 'mybr'),
        ]
        host['addresses'] += [(addr4('172.17.0.1'), 'docker0'), (addr4('10.99.0.1'), ''), (addr4('10.98.0.1'), 'tun0')]
        host['dns'].append(addr4('192.168.0.1'))
        texts = [text for _net, text in dn.machine_items(host, {'mybr'})]
        self.assertEqual(
            texts,
            [
                'your router 192.168.0.1',
                'your DNS server 192.168.0.1',
                'the network 192.168.0.0/24 of wlp2s0',
                'the network 10.30.0.0/16',
                'your address 10.99.0.1',
                'your address 10.98.0.1 on tun0',
            ],
        )

    def test_conflicts(self):
        """Pools unset, a pool at home, a pool over a host network, a network over the router."""
        networks = [
            dn.network_entry(raw_network('agent_1120-acme_edge', '192.168.0.0/20', 'agent_1120-acme')),
            dn.network_entry(raw_network('billing_default', '192.168.0.128/25', 'billing', net_id='f' * 64)),
            dn.network_entry(raw_network('plain', '192.168.0.0/26', net_id='e' * 64)),
            dn.network_entry(raw_network('fine', '172.20.0.0/16', net_id='d' * 64)),
        ]
        host = home_host()
        host['routes'].append((net4('10.20.0.0/16'), 'tun0'))
        found = dn.conflicts_of([], networks, host)
        self.assertEqual([item['kind'] for item in found], ['pools-unset', 'network', 'network', 'network'])
        self.assertEqual(
            found[1]['text'],
            'the Docker network agent_1120-acme_edge (192.168.0.0/20, task copy agent_1120-acme) overlaps your router '
            '192.168.0.1, your DNS server 192.168.0.1 and the network 192.168.0.0/24 of wlp2s0',
        )
        self.assertIn(
            '(192.168.0.128/25, compose project billing) overlaps the network 192.168.0.0/24', found[2]['text']
        )
        self.assertIn('plain (192.168.0.0/26) overlaps', found[3]['text'])
        pools = [(net4('192.168.0.0/16'), 24), (net4('10.0.0.0/8'), 24), (net4('10.213.0.0/16'), 24)]
        pools.append((net4('192.168.255.0/24'), 28))
        found = dn.conflicts_of(pools, [], host)
        self.assertEqual([item['kind'] for item in found], ['pool-home', 'pool'])
        self.assertEqual(
            found[1]['text'], "Docker's address pool 10.0.0.0/8 (size 24) overlaps the network 10.20.0.0/16 of tun0"
        )
        host['routes'].append((net4('192.168.255.0/24'), 'eth1'))
        found = dn.conflicts_of([(net4('192.168.255.0/24'), 28), (net4('192.168.0.0/20'), 24)], [], host)
        self.assertEqual([item['kind'] for item in found], ['pool', 'pool-home'])
        self.assertEqual(
            found[0]['text'],
            "Docker's address pool 192.168.255.0/24 (size 28) overlaps the network 192.168.255.0/24 of eth1",
        )

    def test_check_state_and_cmd_check(self):
        """No engine: ok; conflicts: lines, JSON, nothing with --quiet; no conflict: one ok line."""
        with mock.patch.object(dn, 'docker_info', return_value=None):
            state = dn.check_state()
            self.assertFalse(state['docker'])
            code, out, _ = self.capture(dn.cmd_check, 'lines')
        self.assertEqual((code, out), (0, 'ok: no Docker engine answers; nothing to check\n'))

        def probe(notes):
            """A machine on the home network, with a note."""
            notes.append('a probe failed')
            return home_host()

        nets = [dn.network_entry(raw_network('agent_1120-acme_edge', '192.168.0.0/20', 'agent_1120-acme'))]
        with (
            mock.patch.object(dn, 'docker_info', return_value=info(None)),
            mock.patch.object(dn, 'docker_networks', return_value=nets),
            mock.patch.object(dn, 'host_networks', side_effect=probe),
            mock.patch.object(dn, 'engine_kind', return_value=('system', '')),
        ):
            code, out, err = self.capture(dn.cmd_check, 'lines')
            self.assertEqual(code, 1)
            self.assertIn("conflict: Docker's address pools are not set", out)
            self.assertIn('conflict: the Docker network agent_1120-acme_edge', out)
            self.assertIn('note: a probe failed', err)
            code, out, _ = self.capture(dn.cmd_check, 'json')
            self.assertEqual((code, len(json.loads(out)['conflicts'])), (1, 2))
            self.assertEqual(json.loads(out)['target'], '10.213.0.0/16')
            self.assertEqual(self.capture(dn.cmd_check, 'quiet')[:2], (1, ''))
        safe = info([{'Base': '10.213.0.0/16', 'Size': 24}])
        with (
            mock.patch.object(dn, 'docker_info', return_value=safe),
            mock.patch.object(dn, 'docker_networks', return_value=[]),
            mock.patch.object(dn, 'host_networks', return_value=home_host()),
            mock.patch.object(dn, 'engine_kind', return_value=('system', '')),
        ):
            code, out, _ = self.capture(dn.cmd_check, 'lines')
        self.assertEqual(code, 0)
        self.assertIn("ok: Docker's address pools 10.213.0.0/16 (size 24) and its 0 networks collide with no", out)


def conflict_state(pools=None, extra=()):
    """Returns a check state with a task copy's network over the router, and the conflicts given after it."""
    networks = [dn.network_entry(raw_network('agent_1120-acme_edge', '192.168.0.0/20', 'agent_1120-acme'))]
    networks += list(extra)
    found = dn.conflicts_of(pools if pools is not None else [(net4('10.213.0.0/16'), 24)], networks, home_host())
    return {'docker': True, 'target': None, 'conflicts': found, 'notes': []}


def flat(text):
    """Returns a box read as one line: the frame and the wrapping gone."""
    return ' '.join(text.replace('│', ' ').split())


class LanguageTest(Base):
    """The workspace root and the person's language."""

    def write_language(self, value):
        """Writes .claude/settings.local.json of the temporary workspace with a language."""
        os.makedirs(os.path.join(self.tmp, '.claude'), exist_ok=True)
        with open(os.path.join(self.tmp, '.claude', 'settings.local.json'), 'w', encoding='utf-8') as handle:
            handle.write(value)

    def test_root(self):
        """CLAUDE_PROJECT_DIR, else the folder above the script's folder."""
        self.assertEqual(dn.workspace_root(), self.tmp)
        os.environ.pop('CLAUDE_PROJECT_DIR')
        self.assertEqual(dn.workspace_root(), str(MODULE_PATH.parent.parent))

    def test_language_code(self):
        """Portuguese and Spanish by name or code; anything else, a broken file or none: English."""
        self.assertEqual(dn.language_code(), 'en')
        cases = {
            'portuguese': 'pt',
            'Português': 'pt',
            'Brazilian Portuguese': 'pt',
            'pt-BR': 'pt',
            'spanish': 'es',
            'Español': 'es',
            'castellano': 'es',
            'es': 'es',
            'german': 'en',
            'espresso': 'en',
            'ptx': 'en',
            '': 'en',
        }
        for value, code in cases.items():
            self.write_language(json.dumps({'language': value}))
            self.assertEqual(dn.language_code(), code, value)
        self.write_language('{broken')
        self.assertEqual(dn.language_code(), 'en')
        self.write_language('["portuguese"]')
        self.assertEqual(dn.language_code(), 'en')
        self.write_language('{"language": null}')
        self.assertEqual(dn.language_code(self.tmp), 'en')

    def test_messages(self):
        """Message D in each language; the English one is MESSAGE_D; an unknown language is English."""
        self.assertEqual(dn.message_d('en'), dn.MESSAGE_D)
        self.assertEqual(dn.message_d('xx'), dn.MESSAGE_D)
        self.assertIn('precisa da sua senha de administrador', dn.message_d('pt'))
        self.assertIn('necesita tu contraseña de administrador', dn.message_d('es'))
        for lang in ('en', 'pt', 'es'):
            self.assertTrue(dn.message_d(lang).endswith('\n  aiwp network --fix'), lang)
            self.assertIn('`aiwp network --fix`', dn.TEXTS[lang]['message_b'])
        self.assertEqual(set(dn.TEXTS['en']), set(dn.TEXTS['pt']))
        self.assertEqual(set(dn.TEXTS['en']), set(dn.TEXTS['es']))


class BoxTest(Base):
    """The sentences and boxes A and C."""

    def test_hits(self):
        """Each description of machine_items said again; an unknown one as it is."""
        words = dn.TEXTS['pt']
        said = [
            dn.say_hit(text, words)
            for text in (
                'your router 192.168.0.1',
                'your DNS server 192.168.0.53',
                'the network 192.168.0.0/24 of wlp2s0',
                'the network 10.30.0.0/16',
                'your address 10.98.0.1 on tun0',
                'your address 10.99.0.1',
                'something else',
            )
        ]
        self.assertEqual(
            said,
            [
                'o endereço do seu roteador (192.168.0.1)',
                'o endereço do seu servidor DNS (192.168.0.53)',
                'a faixa da rede 192.168.0.0/24 de wlp2s0',
                'a faixa da rede 10.30.0.0/16',
                'o seu endereço 10.98.0.1 em tun0',
                'o seu endereço 10.99.0.1',
                'something else',
            ],
        )
        self.assertEqual(dn.say_hits([], words), '?')
        self.assertEqual(dn.say_hits(['a', 'b', 'c'], dn.TEXTS['es']), 'a, b y c')

    def test_conflicts_said(self):
        """Each kind; one sentence alone, several as bullets; past BOX_SHOWN, the rest counted."""
        words = dn.TEXTS['en']
        host = home_host()
        host['routes'].append((net4('10.20.0.0/16'), 'tun0'))
        found = dn.conflicts_of([(net4('192.168.0.0/16'), 24), (net4('10.0.0.0/8'), 24)], [], host)
        said = dn.say_conflicts(found, words)
        self.assertEqual(
            said,
            [
                "• Docker's address pool 192.168.0.0/16 lies in 192.168.0.0/16, the range of home networks.",
                "• Docker's address pool 10.0.0.0/8 covers the range of the network 10.20.0.0/16 of tun0.",
            ],
        )
        self.assertEqual(dn.say_conflicts(found[:1], words, 'lead: ')[0][:6], 'lead: ')
        self.assertEqual(dn.say_conflicts(found, words, 'lead: ')[0], 'lead:')
        many = [dict(found[0]) for _ in range(dn.BOX_SHOWN + 2)]
        said = dn.say_conflicts(many, words)
        self.assertEqual(len(said), dn.BOX_SHOWN + 1)
        self.assertEqual(said[-1], '• and 2 more: aiwp network lists them all.')

    def test_fix_said(self):
        """The copies' networks, the pools (with the target), another project's networks."""
        words = dn.TEXTS['en']
        state = conflict_state()
        self.assertEqual(dn.say_fix(state, words), 'removes the conflicting networks of task copies.')
        self.assertFalse(dn.restarts(state))
        state = conflict_state(pools=[])
        state['target'] = '10.217.0.0/16'
        self.assertEqual(
            dn.say_fix(state, words),
            'removes the conflicting networks of task copies and moves Docker to the range 10.217.0.0/16. Docker '
            'restarts, and running containers stop.',
        )
        self.assertTrue(dn.restarts(state))
        other = dn.network_entry(raw_network('billing_default', '192.168.0.0/24', 'billing', net_id='f' * 64))
        state = conflict_state(extra=[other])
        self.assertIn('A network of another project is not removed', dn.say_fix(state, words))
        state['conflicts'] = state['conflicts'][1:]
        self.assertTrue(dn.say_fix(state, words).startswith('A network of another project'))

    def test_box_a(self):
        """Box A of the plan, in Portuguese: title, rows, choices; every line within the width."""
        state = conflict_state(pools=[])
        box = dn.box_a(state, 'pt')
        lines = box.splitlines()
        self.assertTrue(lines[0].startswith('╭─ ⚠ CONFLITO DE REDE NO DOCKER ─'))
        self.assertEqual(lines[-3:], ['╰' + '─' * 60, '  1. Corrigir', '  2. Seguir sem corrigir'])
        self.assertIn(
            'Correção: remove as redes de cópia em conflito e passa o Docker para a faixa 10.213.0.0/16. O Docker '
            'reinicia, e os containers em execução param.',
            flat(box),
        )
        self.assertTrue(all(len(line) <= dn.BOX_WIDTH for line in lines), box)
        self.assertIn('DOCKER NETWORK CONFLICT', dn.box_a(state, 'xx'))

    def test_box_c(self):
        """Option 2 by the point: the playground for up and deploy, do not publish now for the others."""
        state = conflict_state()
        for point in dn.POINTS + ('',):
            box = dn.box_c(state, point, 'en')
            self.assertIn('DOCKER PUBLISHING BLOCKED', box)
            self.assertIn('What: the network conflict remains: the network agent_1120-acme_edge', flat(box))
            last = box.splitlines()[-1]
            self.assertEqual(
                last, '  2. Run without Docker' if point in ('up', 'deploy') else '  2. Do not publish now'
            )
        self.assertTrue(dn.box_c(state, 'up', 'es').splitlines()[-1].endswith('Levantar sin Docker'))
        self.assertTrue(dn.box_c(state, 'tools', 'pt').splitlines()[-1].endswith('Não publicar agora'))
        many = conflict_state(pools=[])
        self.assertIn('o conflito de rede continua: • as faixas', flat(dn.box_c(many, 'up', 'pt')))


class SessionStartTest(Base):
    """The time limit, the check with a box, and session-start."""

    def test_within(self):
        """No limit; a result within the limit; past it, None; the alarm handler restored."""
        self.assertEqual(dn.within(0, lambda: 7), 7)
        self.assertEqual(dn.within(5, lambda: 8), 8)

        def slow():
            """Sleeps past the limit."""
            time.sleep(3)
            return 9

        before = signal.getsignal(signal.SIGALRM)
        self.assertIsNone(dn.within(1, slow))
        self.assertEqual(signal.getsignal(signal.SIGALRM), before)
        self.assertEqual(signal.alarm(0), 0)

    def test_check_with_a_box(self):
        """--box A and C on a conflict, in the person's language; past the limit, nothing and exit 0."""
        state = conflict_state()
        with mock.patch.object(dn, 'check_state', return_value=state):
            code, out, _ = self.capture(dn.cmd_check, 'lines', 'A')
            self.assertEqual(code, 1)
            self.assertIn('DOCKER NETWORK CONFLICT', out)
            with mock.patch.object(dn, 'language_code', return_value='pt'):
                code, out, _ = self.capture(dn.cmd_check, 'lines', 'C', 'deploy')
            self.assertEqual(code, 1)
            self.assertIn('PUBLICAÇÃO NO DOCKER BLOQUEADA', out)
            self.assertIn('2. Subir sem Docker', out)
        with mock.patch.object(dn, 'within', return_value=None):
            self.assertEqual(self.capture(dn.cmd_check, 'lines', 'A', '', 1), (0, '', ''))

    def test_session_output(self):
        """systemMessage is box A; the context holds the box, the steps and messages B and D; both under the cap."""
        state = conflict_state(pools=[])
        data = dn.session_output(state, 'es')
        box = data['systemMessage']
        self.assertTrue(box.startswith('╭─ ⚠ CONFLICTO DE RED EN DOCKER'))
        context = data['hookSpecificOutput']['additionalContext']
        self.assertEqual(data['hookSpecificOutput']['hookEventName'], 'SessionStart')
        self.assertIn(box, context)
        self.assertIn('running containers stop', context)
        self.assertIn('De acuerdo, la sesión sigue.', context)
        self.assertIn(dn.message_d('es'), context)
        context = dn.session_context(conflict_state(), 'en', 'BOX')
        self.assertIn('Run `python3 -I scripts/docker-network.py fix --yes`', context)
        self.assertNotIn('running containers stop', context)
        self.assertEqual(dn.clip('x' * (dn.HOOK_CAP + 5))[-1], '…')
        self.assertEqual(len(dn.clip('x' * (dn.HOOK_CAP + 5))), dn.HOOK_CAP)
        self.assertEqual(dn.clip('short'), 'short')

    def test_cmd_session_start(self):
        """A conflict: one JSON line; none, no engine, an error or past the limit: nothing; always 0."""
        with (
            mock.patch.object(dn, 'read_hook_input'),
            mock.patch.object(dn, 'check_state', return_value=conflict_state()),
        ):
            code, out, err = self.capture(dn.cmd_session_start, 5)
        self.assertEqual((code, err), (0, ''))
        self.assertIn('DOCKER NETWORK CONFLICT', json.loads(out)['systemMessage'])
        quiet = {'docker': True, 'target': None, 'conflicts': [], 'notes': []}
        with mock.patch.object(dn, 'session_start_state', return_value=quiet):
            self.assertEqual(self.capture(dn.cmd_session_start, 5), (0, '', ''))
        with mock.patch.object(dn, 'within', return_value=None):
            self.assertEqual(self.capture(dn.cmd_session_start, 5), (0, '', ''))
        with mock.patch.object(dn, 'within', side_effect=RuntimeError('boom')):
            self.assertEqual(self.capture(dn.cmd_session_start, 5), (0, '', ''))

    def test_hook_input(self):
        """The hook JSON is read to its end; a terminal is never read."""
        with mock.patch.object(sys, 'stdin', io.StringIO('{"source": "startup"}')) as stdin:
            with mock.patch.object(dn, 'check_state', return_value='state'):
                self.assertEqual(dn.session_start_state(), 'state')
            self.assertEqual(stdin.read(), '')
        terminal = mock.Mock()
        terminal.isatty.return_value = True
        with mock.patch.object(sys, 'stdin', terminal):
            dn.read_hook_input()
        terminal.read.assert_not_called()

    def test_arguments(self):
        """--limit, --box, --point and their errors; session-start's options."""
        self.assertEqual(dn.parse_limit(['--json'], 3), (3, ''))
        options = ['--limit', '20', '--json']
        self.assertEqual(dn.parse_limit(options, 0), (20, ''))
        self.assertEqual(options, ['--json'])
        for bad in (['--limit'], ['--limit', '0'], ['--limit', 'x'], ['--limit', str(dn.MAX_LIMIT + 1)]):
            self.assertTrue(dn.parse_limit(list(bad), 0)[1], bad)
        self.assertEqual(
            dn.parse_check(['--box', 'C', '--point', 'up', '--limit', '9']),
            ({'mode': 'lines', 'box': 'C', 'point': 'up', 'limit': 9}, ''),
        )
        self.assertEqual(dn.parse_check(['--quiet'])[0]['mode'], 'quiet')
        for bad in (
            ['--limit', '0'],
            ['--box'],
            ['--box', '--json'],
            ['--box', 'B'],
            ['--box', 'A', '--json'],
            ['--point', 'up'],
            ['--box', 'A', '--point', 'up'],
            ['--box', 'C', '--point', 'nowhere'],
            ['--x'],
            ['--json', '--quiet'],
        ):
            self.assertTrue(dn.parse_check(bad)[1], bad)
        with mock.patch.object(dn, 'cmd_session_start', return_value=0) as start:
            self.assertEqual(dn.main(['session-start']), 0)
            self.assertEqual(dn.main(['session-start', '--limit', '3']), 0)
        self.assertEqual([call.args[0] for call in start.call_args_list], [dn.SESSION_LIMIT, 3])
        for argv in (['session-start', '--x'], ['session-start', '--limit', '0'], ['check', '--box', 'Z']):
            self.assertEqual(self.capture(dn.main, argv)[0], 2, argv)
        with mock.patch.object(dn, 'cmd_check', return_value=1) as check:
            dn.main(['check', '--box', 'A', '--limit', '4'])
        self.assertEqual(check.call_args.args, ('lines',))
        self.assertEqual(check.call_args.kwargs, {'box': 'A', 'point': '', 'limit': 4})


class SetupPartsTest(Base):
    """The pool choice, the targets, the restart, the files."""

    def test_safe_and_choice(self):
        """A safe pool; the first free candidate; none left."""
        items = dn.machine_items(home_host(), set())
        self.assertFalse(dn.safe_pools([], items))
        self.assertFalse(dn.safe_pools([(net4('192.168.0.0/16'), 24)], items))
        self.assertTrue(dn.safe_pools([(net4('10.200.0.0/16'), 24)], items))
        taken = [dn.network_entry(raw_network('x', '10.213.4.0/24'))]
        self.assertEqual(dn.choose_pool(items, taken), net4('10.217.0.0/16'))
        vpn = [(net4('10.0.0.0/8'), 'every')]
        self.assertEqual(dn.choose_pool(vpn, []), net4('192.168.255.0/24'))
        self.assertEqual(dn.pools_value(net4('192.168.255.0/24')), [{'base': '192.168.255.0/24', 'size': 28}])
        self.assertEqual(dn.pools_value(net4('10.217.0.0/16')), [{'base': '10.217.0.0/16', 'size': 24}])
        everything = [*vpn, (net4('192.168.255.0/24'), 'the network 192.168.255.0/24')]
        self.assertIsNone(dn.choose_pool(everything, []))
        self.assertTrue(dn.safe_pools([(net4('192.168.255.0/24'), 28)], items))
        self.assertTrue(dn.safe_pools([(net4('192.168.255.128/25'), 28)], items))
        self.assertFalse(dn.safe_pools([(net4('192.168.255.0/24'), 28)], everything))
        self.assertFalse(dn.safe_pools([(net4('192.168.0.0/20'), 24)], items))
        self.assertFalse(dn.safe_pools([(net4('192.168.254.0/23'), 24)], items))
        self.assertEqual(
            dn.candidates_text(),
            '10.213.0.0/16, 10.217.0.0/16, 10.229.0.0/16, 10.241.0.0/16 and 192.168.255.0/24 (size 28)',
        )

    def test_config_target(self):
        """Each engine's file, and the overrides."""
        home = os.path.expanduser('~')
        self.assertEqual(dn.config_target('system', ''), '/etc/docker/daemon.json')
        self.assertEqual(dn.config_target('desktop', ''), os.path.join(home, '.docker', 'daemon.json'))
        os.environ['XDG_CONFIG_HOME'] = '/cfg'
        self.assertEqual(dn.config_target('rootless', ''), '/cfg/docker/daemon.json')
        self.assertEqual(dn.config_target('colima', 'work'), os.path.join(home, '.colima', 'work', 'colima.yaml'))
        os.environ['COLIMA_HOME'] = '/colima'
        self.assertEqual(dn.config_target('colima', ''), '/colima/default/colima.yaml')
        os.environ.update(AIWP_NET_COLIMA_DIR='/t/colima', AIWP_NET_DAEMON_JSON='/t/daemon.json')
        self.assertEqual(dn.config_target('colima', ''), '/t/colima/default/colima.yaml')
        self.assertEqual(dn.config_target('system', ''), '/t/daemon.json')

    def test_restart_command(self):
        """Desktop none; the override; rootless, Colima; systemd or service."""
        self.assertIsNone(dn.restart_command('desktop', ''))
        self.assertEqual(dn.restart_command('rootless', ''), ['systemctl', '--user', 'restart', 'docker'])
        self.assertEqual(dn.restart_command('colima', ''), ['colima', 'restart', 'default'])
        with mock.patch.object(dn, 'SYSTEMD_DIR', self.tmp), mock.patch.object(dn.shutil, 'which', return_value='/x'):
            self.assertEqual(dn.restart_command('system', ''), ['systemctl', 'restart', 'docker'])
        with mock.patch.object(dn, 'SYSTEMD_DIR', os.path.join(self.tmp, 'none')):
            self.assertEqual(dn.restart_command('system', ''), ['service', 'docker', 'restart'])
        os.environ['AIWP_NET_RESTART'] = '/t/restart --now'
        self.assertEqual(dn.restart_command('system', ''), ['/t/restart', '--now'])
        self.assertFalse(dn.restart_needs_root('system'))
        os.environ.pop('AIWP_NET_RESTART')
        with mock.patch.object(dn.os, 'geteuid', return_value=1000):
            self.assertTrue(dn.restart_needs_root('system'))
            self.assertFalse(dn.restart_needs_root('rootless'))

    def test_daemon_content(self):
        """A new file; other keys kept; an empty file; invalid JSON, a non-object, an unreadable path refused."""
        path = os.path.join(self.tmp, 'daemon.json')
        base = net4('10.213.0.0/16')
        self.assertEqual(json.loads(dn.daemon_content(path, base)), {dn.POOLS_KEY: dn.pools_value(base)})
        Path(path).write_text('{"runtimes": {"nvidia": {}}}', encoding='utf-8')
        self.assertIn('runtimes', json.loads(dn.daemon_content(path, base)))
        Path(path).write_text('  \n', encoding='utf-8')
        self.assertEqual(list(json.loads(dn.daemon_content(path, base))), [dn.POOLS_KEY])
        for text, message in (('{bad', 'not valid JSON'), ('[1]', 'not a JSON object')):
            Path(path).write_text(text, encoding='utf-8')
            with self.assertRaisesRegex(dn.Refused, message):
                dn.daemon_content(path, base)
        with self.assertRaisesRegex(dn.Refused, 'cannot read'):
            dn.daemon_content(self.tmp, base)

    def test_colima_content(self):
        """docker: {} merged; a flow map kept; no key appended; a block, a list, bad JSON and no file refused."""
        path = os.path.join(self.tmp, 'colima.yaml')
        base = net4('10.213.0.0/16')
        pools = json.dumps(dn.pools_value(base))
        with self.assertRaisesRegex(dn.Refused, 'start Colima once'):
            dn.colima_content(path, base)
        Path(path).write_text('cpu: 2\ndocker: {}  # daemon\nvmType: vz\n', encoding='utf-8')
        self.assertEqual(
            dn.colima_content(path, base),
            f'cpu: 2\ndocker: {{"default-address-pools": {pools}}}  # daemon\nvmType: vz\n',
        )
        Path(path).write_text('docker: {"debug": true}\n', encoding='utf-8')
        self.assertIn('"debug": true, "default-address-pools"', dn.colima_content(path, base))
        Path(path).write_text('docker:\n# none\ncpu: 2\n', encoding='utf-8')
        self.assertTrue(dn.colima_content(path, base).startswith('docker: {"default-address-pools"'))
        Path(path).write_text('docker:\n', encoding='utf-8')
        self.assertTrue(dn.colima_content(path, base).startswith('docker: {'))
        Path(path).write_text('cpu: 2\n', encoding='utf-8')
        self.assertEqual(dn.colima_content(path, base), f'cpu: 2\ndocker: {{"default-address-pools": {pools}}}\n')
        Path(path).write_text('cpu: 2', encoding='utf-8')
        self.assertEqual(dn.colima_content(path, base), f'cpu: 2\ndocker: {{"default-address-pools": {pools}}}\n')
        Path(path).write_text('', encoding='utf-8')
        self.assertEqual(dn.colima_content(path, base), f'docker: {{"default-address-pools": {pools}}}\n')
        for text, message in (
            ('docker: [1]\n', 'not a mapping'),
            ('docker: {bad: yes}\n', 'not in a form'),
            ('docker: &d {}\n', 'not in a form'),
            ('docker:\n- a\n', 'is a list'),
            ('docker: {}\ndocker: {}\n', 'the docker: key twice'),
        ):
            Path(path).write_text(text, encoding='utf-8')
            with self.assertRaisesRegex(dn.Refused, message):
                dn.colima_content(path, base)

    def test_colima_nested_block(self):
        """A nested docker: block: the sub-key added at its indentation, or replaced (a block list, a flow value), every
        other line, comment and key kept byte for byte; the result reads back with the new pools."""
        path = os.path.join(self.tmp, 'colima.yaml')
        base = net4('10.213.0.0/16')
        line = 'default-address-pools: ' + json.dumps(dn.pools_value(base))
        head = '# Colima\ncpu: 2\n'
        tail = '# Kubernetes\nkubernetes:\n  enabled: false\n'
        cases = (
            (
                'docker:\n  features:\n    buildkit: true\n  # mirrors\n  registry-mirrors: ["https://m.example.com"]\n',
                f'docker:\n  {line}\n  features:\n    buildkit: true\n  # mirrors\n'
                '  registry-mirrors: ["https://m.example.com"]\n',
            ),
            (
                'docker:  # daemon.json\n    debug: true\n    default-address-pools:\n      # old\n'
                '      - base: 10.1.0.0/16\n        size: 24\n    # after\n    log-level: warn\n',
                f'docker:  # daemon.json\n    debug: true\n    {line}\n    # after\n    log-level: warn\n',
            ),
            (
                'docker:\n  default-address-pools: [{base: 10.1.0.0/16, size: 24}]  # old\n  debug: true\n',
                f'docker:\n  {line}\n  debug: true\n',
            ),
            (
                'docker:\n  "default-address-pools": [\n      {"base": "10.1.0.0/16", "size": 24}]\n  debug: true\n',
                f'docker:\n  {line}\n  debug: true\n',
            ),
        )
        for before, after in cases:
            Path(path).write_text(head + before + tail, encoding='utf-8')
            written = dn.colima_content(path, base)
            self.assertEqual(written, head + after + tail, before)
            self.assertEqual(dn.colima_pools(written), dn.pools_value(base), before)
        Path(path).write_text('docker:\n  debug: true\n  default-address-pools: []', encoding='utf-8')
        self.assertEqual(dn.colima_content(path, base), f'docker:\n  debug: true\n  {line}\n')
        Path(path).write_bytes(b'cpu: 2\r\ndocker:\r\n  debug: true\r\n')
        self.assertEqual(dn.colima_content(path, base), f'cpu: 2\r\ndocker:\r\n  {line}\r\n  debug: true\r\n')

    def test_colima_unreadable_shapes(self):
        """What an edit by indentation cannot read safely is refused with the line to set by hand."""
        path = os.path.join(self.tmp, 'colima.yaml')
        base = net4('10.213.0.0/16')
        for text, message in (
            ('docker:\n\tdebug: true\n', 'with a tab'),
            ('cpu: 2\n---\ndocker: {}\n', 'more than one document'),
            ('docker: {}\n...\n', 'more than one document'),
            ('--- !x\ndocker: {}\n', 'more than one document'),
            ('docker:\n  <<: *base\n', 'an anchor, an alias'),
            ('docker:\n  features: &f\n    buildkit: true\n', 'an anchor, an alias'),
            ('docker:\n  hosts: !!seq []\n', 'an anchor, an alias'),
            ('docker:\n    debug: true\n  features: {}\n', 'not indented evenly'),
            ('docker:\n  - debug\n', 'not a mapping of keys'),
            ('docker:\n  default-address-pools: []\n  default-address-pools: []\n', 'twice'),
            ('docker:\n  default-address-pools: [\n    {"base": "10.1.0.0/16"}\n  ]\n', 'not a mapping of keys'),
            ('docker:\n  default-address-pools: [\n    {"base": "10.1.0.0/16"}\n  debug: true\n', 'does not close'),
            ('docker:\n  default-address-pools: "a\n    b"\n', 'quoted text'),
        ):
            Path(path).write_text(text, encoding='utf-8')
            with self.assertRaisesRegex(dn.Refused, message) as caught:
                dn.colima_content(path, base)
            self.assertIn('set it by hand under docker:', str(caught.exception), text)
        self.assertEqual(Path(path).read_text(encoding='utf-8'), text)
        with mock.patch.object(dn, 'colima_pools', return_value=None):
            Path(path).write_text('docker: {}\n', encoding='utf-8')
            with self.assertRaisesRegex(dn.Refused, 'does not read back'):
                dn.colima_content(path, base)

    def test_colima_pools(self):
        """The pools read back by indentation: a flow map, a nested block; None when it cannot tell."""
        pools = [{'base': '10.213.0.0/16', 'size': 24}]
        value = json.dumps(pools)
        self.assertEqual(dn.colima_pools(f'docker: {{"default-address-pools": {value}}}\n'), pools)
        self.assertEqual(dn.colima_pools(f'docker:\n  debug: true\n  default-address-pools: {value}  # x\n'), pools)
        for text in (
            'cpu: 2\n', 'docker: [1]\n', 'docker: {bad}\n', 'docker:\n  debug: true\n', 'docker:\n\tdebug: true\n',
            'docker:\n  default-address-pools:\n    - base: 10.213.0.0/16\n',
        ):  # fmt: skip
            self.assertIsNone(dn.colima_pools(text), text)

    def test_files(self):
        """writable; write_file keeps the mode and cleans up after a failure; sudo_write through sudo."""
        nested = os.path.join(self.tmp, 'a', 'b', 'daemon.json')
        self.assertTrue(dn.writable(nested))
        dn.write_file(nested, '{}\n')
        os.chmod(nested, 0o600)
        dn.write_file(nested, '{"a": 1}\n')
        self.assertEqual((stat.S_IMODE(os.stat(nested).st_mode), Path(nested).read_text()), (0o600, '{"a": 1}\n'))
        with mock.patch.object(dn.os, 'replace', side_effect=OSError('full')):
            with self.assertRaises(OSError):
                dn.write_file(nested, '{}\n')
        self.assertEqual(sorted(os.listdir(os.path.dirname(nested))), ['daemon.json'])
        os.chmod(nested, 0o444)
        self.assertEqual(dn.writable(nested), os.geteuid() == 0)
        locked = os.path.join(self.tmp, 'locked')
        os.mkdir(locked, 0o555)
        self.assertEqual(dn.writable(os.path.join(locked, 'x', 'daemon.json')), os.geteuid() == 0)
        calls = []

        def fake_live(args):
            """Records the sudo calls; cp copies."""
            calls.append(args)
            if args[1] == 'cp':
                Path(args[3]).write_text(Path(args[2]).read_text())
            return 0

        target = os.path.join(self.tmp, 'root.json')
        with mock.patch.object(dn, 'run_live', side_effect=fake_live):
            dn.sudo_write(target, '{"b": 2}\n')
        self.assertEqual([call[:2] for call in calls], [['sudo', 'mkdir'], ['sudo', 'cp']])
        self.assertEqual(Path(target).read_text(), '{"b": 2}\n')
        self.assertFalse(os.path.exists(calls[1][2]))
        with mock.patch.object(dn, 'run_live', return_value=1):
            with self.assertRaisesRegex(dn.Refused, 'sudo could not write'):
                dn.sudo_write(target, '{}\n')

    def test_terminal(self):
        """The session flag; the terminal and its answer."""
        self.assertFalse(dn.in_session())
        os.environ['CLAUDECODE'] = '1'
        self.assertTrue(dn.in_session())
        with mock.patch.object(dn, 'TTY', os.path.join(self.tmp, 'none', 'tty')):
            self.assertFalse(dn.has_tty())
            self.assertFalse(dn.ask('Restart? '))
        fake_tty = os.path.join(self.tmp, 'tty')
        Path(fake_tty).write_text('', encoding='utf-8')
        with mock.patch.object(dn, 'TTY', fake_tty):
            self.assertTrue(dn.has_tty())
        for typed, expected in (('y\n', True), ('YES\n', True), ('\n', False), ('n\n', False)):
            with mock.patch('builtins.open', mock.mock_open(read_data=typed)):
                self.assertEqual(dn.ask('Restart? '), expected)

    def test_wait_for_pools(self):
        """True once the engine answers with the pool; False after the wait."""
        base = net4('10.213.0.0/16')
        answers = [None, info([{'Base': '10.213.0.0/16', 'Size': 24}])]
        with mock.patch.object(dn, 'docker_info', side_effect=answers), mock.patch.object(dn.time, 'sleep'):
            self.assertTrue(dn.wait_for_pools(base))
        with mock.patch.object(dn, 'docker_info', return_value=info(None)), mock.patch.object(dn, 'RESTART_WAIT', 0):
            self.assertFalse(dn.wait_for_pools(base))


class SetupTest(Base):
    """apply_pool and cmd_setup."""

    def setUp(self):
        """A writable daemon.json and a restart command of the test."""
        super().setUp()
        self.daemon = os.path.join(self.tmp, 'daemon.json')
        os.environ.update(AIWP_NET_DAEMON_JSON=self.daemon, AIWP_NET_RESTART='/t/restart')
        self.base = net4('10.213.0.0/16')

    def apply(self, kind='system', yes=True, **patches):
        """Runs apply_pool with the patches given (has_tty, ask, run_live, wait_for_pools); returns (code, out, err)."""
        defaults = {'has_tty': True, 'ask': True, 'run_live': 0, 'wait_for_pools': True}
        defaults.update(patches)
        with contextlib.ExitStack() as stack:
            for name, value in defaults.items():
                stack.enter_context(mock.patch.object(dn, name, return_value=value))
            return self.capture(dn.apply_pool, kind, 'default', self.base, yes)

    def test_message_d(self):
        """A root-owned file inside a session, or with no terminal: nothing runs, exit 3."""
        Path(self.daemon).write_text('{}', encoding='utf-8')
        with mock.patch.object(dn, 'writable', return_value=False):
            os.environ['CLAUDECODE'] = '1'
            code, out, _ = self.apply()
            self.assertEqual(code, 3)
            self.assertIn('needs your administrator password', out)
            os.environ.pop('CLAUDECODE')
            self.assertEqual(self.apply(has_tty=False)[0], 3)
        self.assertEqual(Path(self.daemon).read_text(), '{}')

    def test_question(self):
        """No terminal and no --yes, or a no at the question: nothing changes."""
        code, out, _ = self.apply(yes=False, has_tty=False)
        self.assertEqual(code, 1)
        self.assertIn('no terminal to ask', out)
        self.assertIn('Run it in a terminal, or with --yes once the person agreed', out)
        plan = {'restart': ['/t/restart'], 'base': self.base}
        with mock.patch.object(dn, 'has_tty', return_value=False):
            done, out, _ = self.capture(dn.confirm_restart, plan, False, True)
        self.assertFalse(done)
        self.assertIn(
            'Run aiwp network --fix in a terminal, or aiwp network --fix --yes once the person agreed (in a Claude '
            'Code session: python3 -I scripts/docker-network.py fix --yes)',
            out,
        )
        code, out, _ = self.apply(yes=False, ask=False)
        self.assertEqual(code, 1)
        self.assertIn('nothing changed', out)
        self.assertFalse(os.path.exists(self.daemon))
        code, out, _ = self.apply(yes=False)
        self.assertEqual(code, 0)
        self.assertIn('set: ', out)

    def test_restart_outcomes(self):
        """A restart that fails, pools that never show, Docker Desktop with no restart, a write through sudo."""
        code, _, err = self.apply(run_live=1)
        self.assertEqual(code, 1)
        self.assertIn('Docker did not restart', err)
        code, _, err = self.apply(wait_for_pools=False)
        self.assertEqual(code, 1)
        self.assertIn('does not answer with the pool', err)
        code, out, _ = self.apply(kind='desktop')
        self.assertEqual(code, 0)
        self.assertIn('restart Docker Desktop', out)
        with mock.patch.object(dn, 'writable', return_value=False), mock.patch.object(dn, 'sudo_write') as write:
            code, out, _ = self.apply()
        self.assertEqual(code, 0)
        self.assertIn('sudo asks for the administrator password', out)
        write.assert_called_once()
        os.environ.pop('AIWP_NET_RESTART')
        with (
            mock.patch.object(dn.os, 'geteuid', return_value=1000),
            mock.patch.object(dn, 'restart_command', return_value=['systemctl', 'restart', 'docker']),
            mock.patch.object(dn, 'run_live', return_value=0) as live,
            mock.patch.object(dn, 'wait_for_pools', return_value=True),
            mock.patch.object(dn, 'has_tty', return_value=True),
        ):
            code, _, _ = self.capture(dn.apply_pool, 'system', '', self.base, True)
        self.assertEqual(code, 0)
        live.assert_called_once_with(['sudo', 'systemctl', 'restart', 'docker'])

    def test_colima_read_back(self):
        """Colima: a nested docker: block written and read back before the restart; a file that does not read back
        with the new pools stops before the restart."""
        colima = os.path.join(self.tmp, 'colima')
        target = os.path.join(colima, 'default', 'colima.yaml')
        os.makedirs(os.path.dirname(target))
        os.environ['AIWP_NET_COLIMA_DIR'] = colima
        Path(target).write_text('cpu: 2\ndocker:\n  debug: true\n', encoding='utf-8')
        code, out, _ = self.apply(kind='colima')
        self.assertEqual(code, 0, out)
        self.assertEqual(dn.colima_pools(Path(target).read_text(encoding='utf-8')), dn.pools_value(self.base))
        Path(target).write_text('cpu: 2\ndocker: {}\n', encoding='utf-8')
        real_write = dn.write_file
        with (
            mock.patch.object(dn, 'write_file', side_effect=lambda path, _: real_write(path, 'docker: {}\n')),
            mock.patch.object(dn, 'run_live', return_value=0) as live,
            mock.patch.object(dn, 'has_tty', return_value=True),
        ):
            code, _, err = self.capture(dn.apply_pool, 'colima', 'default', self.base, True)
        self.assertEqual(code, 1)
        self.assertIn('does not read back with the pool 10.213.0.0/16; Colima was not restarted', err)
        live.assert_not_called()
        os.chmod(target, 0o000)
        self.assertEqual(self.capture(dn.colima_written, target, self.base)[0], False)
        os.chmod(target, 0o644)

    def test_cmd_setup(self):
        """No engine; a safe pool kept; no candidate; a refused file; a pool set."""
        with mock.patch.object(dn, 'docker_info', return_value=None):
            self.assertEqual(self.capture(dn.cmd_setup, True)[0], 1)

        def setup_with(pools, host, apply=None):
            """Runs cmd_setup with an engine of these pools and a machine of these networks."""

            def probe(notes):
                """The machine, with a note."""
                notes.append('a probe failed')
                return host

            with (
                mock.patch.object(dn, 'docker_info', return_value=info(pools)),
                mock.patch.object(dn, 'docker_networks', return_value=[]),
                mock.patch.object(dn, 'host_networks', side_effect=probe),
                mock.patch.object(dn, 'engine_kind', return_value=('system', '')),
                mock.patch.object(dn, 'apply_pool', side_effect=apply or (lambda *args: 0)),
            ):
                return self.capture(dn.cmd_setup, True)

        code, out, err = setup_with([{'Base': '10.200.0.0/16', 'Size': 24}], home_host())
        self.assertEqual(code, 0)
        self.assertIn('kept: ', out)
        self.assertIn('note: a probe failed', err)
        vpn = home_host()
        vpn['routes'].append((net4('10.0.0.0/8'), 'tun0'))
        code, out, _ = setup_with(None, vpn)
        self.assertEqual(code, 0)
        self.assertIn('setting 192.168.255.0/24 in /28 blocks (system engine)', out)
        code, out, _ = setup_with([{'Base': '192.168.255.0/24', 'Size': 28}], vpn)
        self.assertEqual(code, 0)
        self.assertIn("kept: Docker's address pools 192.168.255.0/24 (size 28)", out)
        everything = home_host()
        everything['routes'].extend([(net4('10.0.0.0/8'), 'tun0'), (net4('192.168.255.0/24'), 'eth1')])
        code, _, err = setup_with(None, everything)
        self.assertEqual(code, 1)
        self.assertIn('every candidate pool (10.213.0.0/16, ', err)

        def refuse(*args):
            """A configuration that cannot be edited."""
            raise dn.Refused('bad file')

        code, _, err = setup_with(None, home_host(), refuse)
        self.assertEqual(code, 1)
        self.assertIn('error: bad file', err)
        code, out, _ = setup_with(None, home_host())
        self.assertEqual(code, 0)
        self.assertIn('setting 10.213.0.0/16 in /24 blocks (system engine)', out)


ID_OTHER = 'abcdef012345' + '1' * 52


def copy_state(*raws, pools=None):
    """Returns a check state of the home machine with these networks (raw inspect entries) and pools."""
    networks = [dn.network_entry(raw) for raw in raws]
    pools = [(net4(base), 24) for base in pools or ['10.213.0.0/16']] if pools != [] else []
    conflicts = dn.conflicts_of(pools, networks, home_host())
    return {
        'docker': True,
        'engine': 'system',
        'pools': [{'base': str(base), 'size': size} for base, size in pools],
        'target': None if pools else '10.213.0.0/16',
        'networks': len(networks),
        'conflicts': conflicts,
        'notes': [],
    }


EDGE = raw_network('agent_1120-acme_edge', '192.168.0.0/20', 'agent_1120-acme')
BILLING = raw_network('billing_default', '192.168.0.0/24', 'billing', net_id=ID_OTHER)
SAFE = copy_state()


class FixPartsTest(Base):
    """The parts of fix: which networks go, the group down, the lines, the plan of the pools."""

    def test_split_networks(self):
        """A copy's networks by group, once each; another project's and a look-alike's are others."""
        lookalike = raw_network('agent_side', '192.168.0.0/24', 'agent_side', net_id='9' * 64)
        state = copy_state(EDGE, BILLING, lookalike, pools=[])
        conflicts = state['conflicts'] + [state['conflicts'][-1]]
        copies, others = dn.split_networks(conflicts)
        self.assertEqual(list(copies), ['agent_1120-acme'])
        self.assertEqual([item['subject'] for item in copies['agent_1120-acme']], ['agent_1120-acme_edge'])
        self.assertEqual([item['subject'] for item in others], ['billing_default', 'agent_side'])
        line = dn.other_line(others[0])
        self.assertIn('billing_default (192.168.0.0/24, compose project billing)', line)
        self.assertTrue(line.endswith('docker network rm billing_default'))
        bare = dict(others[0], project='', subject='odd name')
        self.assertIn('(192.168.0.0/24, no compose project)', dn.other_line(bare))
        self.assertIn("docker network rm 'odd name'", dn.other_line(bare))

    def test_compose_down(self):
        """docker compose -p <group> down, never -v, from an empty folder, with no compose file of the environment."""
        os.environ.update(COMPOSE_FILE='/acme/compose.yaml', COMPOSE_PROJECT_NAME='acme', AIWP_NET_DOCKER='/t/docker')
        seen = {}

        def fake(args, timeout=None, cwd=None, env=None):
            """Records the call."""
            seen.update(args=args, timeout=timeout, files=os.listdir(cwd), env=env)
            return 1, '', 'boom'

        with mock.patch.object(dn, 'run', side_effect=fake):
            self.assertEqual(dn.compose_down('agent_1120-acme'), (1, 'boom'))
        self.assertEqual(seen['args'], ['/t/docker', 'compose', '-p', 'agent_1120-acme', 'down'])
        self.assertEqual((seen['timeout'], seen['files']), (dn.DOWN_TIMEOUT, []))
        self.assertNotIn('COMPOSE_FILE', seen['env'])
        self.assertNotIn('COMPOSE_PROJECT_NAME', seen['env'])
        os.environ.pop('COMPOSE_FILE')
        os.environ.pop('COMPOSE_PROJECT_NAME')

    def test_remove_copy(self):
        """Down, then network rm of what is left; a network that stays is said and fails."""
        nets = dn.split_networks(copy_state(EDGE)['conflicts'])[0]['agent_1120-acme']
        edge = dn.network_entry(EDGE)
        with (
            mock.patch.object(dn, 'compose_down', return_value=(0, '')),
            mock.patch.object(dn, 'docker_networks', return_value=[]),
        ):
            ok, out, _ = self.capture(dn.remove_copy, 'agent_1120-acme', nets)
        self.assertTrue(ok)
        self.assertIn('down: the task copy agent_1120-acme', out)
        self.assertIn('removed: the network agent_1120-acme_edge (192.168.0.0/20)', out)
        fake = FakeRun({('docker', 'network', 'rm'): (0, '', '')})
        with (
            mock.patch.object(dn, 'compose_down', return_value=(1, 'no compose')),
            mock.patch.object(dn, 'docker_networks', return_value=[edge]),
            mock.patch.object(dn, 'run', fake),
        ):
            ok, out, _ = self.capture(dn.remove_copy, 'agent_1120-acme', nets)
        self.assertTrue(ok)
        self.assertIn('attention: docker compose -p agent_1120-acme down failed: no compose', out)
        self.assertEqual(fake.calls, [['docker', 'network', 'rm', ID_EDGE]])
        fake = FakeRun({('docker', 'network', 'rm'): (1, '', 'has active endpoints')})
        with (
            mock.patch.object(dn, 'compose_down', return_value=(0, '')),
            mock.patch.object(dn, 'docker_networks', return_value=[edge]),
            mock.patch.object(dn, 'run', fake),
        ):
            ok, out, _ = self.capture(dn.remove_copy, 'agent_1120-acme', nets)
        self.assertFalse(ok)
        self.assertIn('stays: has active endpoints', out)

    def test_fix_plan(self):
        """No pool to move; no candidate; a file it cannot edit; the password; a plan."""
        self.assertEqual(dn.fix_plan(info(), copy_state(EDGE)), (None, None))
        unset = copy_state(pools=[])
        code, out, _ = self.capture(dn.fix_plan, info(), dict(unset, target=None))
        self.assertEqual(code, (None, None))
        self.assertIn('every candidate pool', out)
        with mock.patch.object(dn, 'engine_kind', return_value=('system', '')):
            with mock.patch.object(dn, 'pool_plan', side_effect=dn.Refused('bad file')):
                result, out, _ = self.capture(dn.fix_plan, info(), unset)
            self.assertEqual(result, (None, 1))
            self.assertIn('error: bad file; nothing changed', out)
            with (
                mock.patch.object(dn, 'pool_plan', return_value={'root': True}),
                mock.patch.object(dn, 'password_blocked', return_value=True),
            ):
                result, out, _ = self.capture(dn.fix_plan, info(), unset)
            self.assertEqual(result, (None, 3))
            self.assertIn('aiwp network --fix', out)
            with (
                mock.patch.object(dn, 'pool_plan', return_value={'root': False}) as plan,
                mock.patch.object(dn, 'password_blocked', return_value=False),
            ):
                self.assertEqual(dn.fix_plan(info(), unset), ({'root': False}, None))
            self.assertEqual(plan.call_args.args[2], net4('10.213.0.0/16'))


class FixTest(Base):
    """cmd_fix: the order of its steps and its exit codes."""

    def fix(self, states, plan=(None, None), confirm=True, yes=False, write=None):
        """Runs cmd_fix with these check states in turn; returns (code, out, err, the mocks)."""
        with contextlib.ExitStack() as stack:
            mocks = {
                'docker_info': stack.enter_context(mock.patch.object(dn, 'docker_info', return_value=info())),
                'check_state': stack.enter_context(mock.patch.object(dn, 'check_state', side_effect=states)),
                'fix_plan': stack.enter_context(mock.patch.object(dn, 'fix_plan', return_value=plan)),
                'confirm': stack.enter_context(mock.patch.object(dn, 'confirm_restart', return_value=confirm)),
                'remove': stack.enter_context(mock.patch.object(dn, 'remove_copy', return_value=True)),
                'write': stack.enter_context(mock.patch.object(dn, 'write_pool', side_effect=write or (lambda p: 0))),
            }
            code, out, err = self.capture(dn.cmd_fix, yes)
        return code, out, err, mocks

    def test_nothing_to_fix(self):
        """No engine; no conflict (a note goes to stderr)."""
        with mock.patch.object(dn, 'docker_info', return_value=None):
            code, out, _ = self.capture(dn.cmd_fix, False)
        self.assertEqual((code, out.strip()), (0, 'ok: no Docker engine answers; nothing to fix'))
        code, out, err, mocks = self.fix([dict(SAFE, notes=['a probe failed'])])
        self.assertEqual(code, 0)
        self.assertIn("ok: Docker's address pools 10.213.0.0/16", out)
        self.assertIn('note: a probe failed', err)
        mocks['remove'].assert_not_called()

    def test_stops_before_anything_changes(self):
        """The password (3) and a no at the question (1) change nothing."""
        state = copy_state(EDGE, pools=[])
        code, _, _, mocks = self.fix([state], plan=(None, 3))
        self.assertEqual(code, 3)
        mocks['remove'].assert_not_called()
        code, _, _, mocks = self.fix([state], plan=({'base': 'x'}, None), confirm=False)
        self.assertEqual(code, 1)
        mocks['remove'].assert_not_called()
        mocks['write'].assert_not_called()

    def test_removes_names_moves_and_checks_again(self):
        """The copies go, the others are named, the pools move, then the check: passing, failing, no engine."""
        state = copy_state(EDGE, BILLING, pools=[])
        code, out, _, mocks = self.fix([state, SAFE], plan=({'base': 'x'}, None), yes=True)
        self.assertEqual(code, 0)
        mocks['confirm'].assert_called_once_with({'base': 'x'}, True, fix=True)
        self.assertEqual(mocks['remove'].call_args.args[0], 'agent_1120-acme')
        self.assertIn('kept: the Docker network billing_default', out)
        mocks['write'].assert_called_once_with({'base': 'x'})
        self.assertIn("ok: Docker's address pools", out)

        def broken(plan):
            """A write that fails."""
            raise dn.Refused('sudo could not write')

        left = copy_state(BILLING)
        code, out, _, _ = self.fix([state, left], plan=({'base': 'x'}, None), write=broken)
        self.assertEqual(code, 1)
        self.assertIn('error: sudo could not write', out)
        self.assertIn('conflict: the Docker network billing_default', out)
        self.assertIn('error: conflicts remain: remove the networks of other projects named above', out)
        code, out, _, _ = self.fix([copy_state(EDGE), copy_state(EDGE)])
        self.assertEqual(code, 1)
        self.assertIn('error: conflicts remain: run python3', out)
        code, out, _, _ = self.fix([copy_state(EDGE), dict(SAFE, docker=False)])
        self.assertEqual(code, 0)
        self.assertIn('ok: no Docker engine answers', out)


class GuardTest(Base):
    """cmd_guard and its options."""

    def test_cmd_guard(self):
        """Nothing printed when it passes; box C on a conflict; a project filters; a check past its limit blocks."""
        with mock.patch.object(dn, 'check_state', return_value=SAFE):
            self.assertEqual(self.capture(dn.cmd_guard, 'up', '', 0)[:2], (0, ''))
        with mock.patch.object(dn, 'check_state', return_value=copy_state(EDGE, BILLING)):
            code, out, _ = self.capture(dn.cmd_guard, 'tools', '', 0)
            self.assertEqual(code, 3)
            self.assertIn('DOCKER PUBLISHING BLOCKED', out)
            self.assertIn('2. Do not publish now', out)
            code, out, _ = self.capture(dn.cmd_guard, 'up', 'billing', 0)
            self.assertEqual(code, 3)
            self.assertIn('billing_default', out)
            self.assertNotIn('agent_1120-acme_edge', out)
            self.assertEqual(self.capture(dn.cmd_guard, 'deploy', 'acme', 0)[0], 0)
        with mock.patch.object(dn, 'within', return_value=None):
            code, out, _ = self.capture(dn.cmd_guard, 'up', '', 30)
        self.assertEqual(code, 3)
        self.assertIn('blocked: the Docker network check did not finish within 30 s', out)

    def test_parse_guard(self):
        """The point is needed, the project is a compose name, the limit defaults to GUARD_LIMIT."""
        self.assertEqual(
            dn.parse_guard(['--point', 'up']), ({'point': 'up', 'project': '', 'limit': dn.GUARD_LIMIT}, '')
        )
        args, error = dn.parse_guard(['--project', 'agent_1120-acme', '--point', 'deploy', '--limit', '5'])
        self.assertEqual((args, error), ({'point': 'deploy', 'project': 'agent_1120-acme', 'limit': 5}, ''))
        for options in (
            [],
            ['--point'],
            ['--point', 'bogus'],
            ['--point', 'up', '--project', 'Bad!'],
            ['--point', 'up', '--x'],
            ['--point', 'up', '--limit', '0'],
        ):
            self.assertTrue(dn.parse_guard(options)[1], options)


class MainTest(Base):
    """The command line."""

    def test_main(self):
        """Help, usage errors, and each subcommand with its options."""
        code, out, _ = self.capture(dn.main, ['--help'])
        self.assertEqual(code, 0)
        self.assertIn('Usage: python3 -I docker-network.py check', out)
        for argv in ([], ['bogus'], ['check', '--x'], ['check', '--json', '--quiet'], ['setup', '--force']):
            self.assertEqual(self.capture(dn.main, argv)[0], 2, argv)
        os.environ['AIWP_NET_ENGINE'] = 'podman'
        self.assertEqual(self.capture(dn.main, ['check'])[0], 2)
        os.environ.pop('AIWP_NET_ENGINE')
        with mock.patch.object(dn, 'cmd_check', return_value=1) as check:
            self.assertEqual(dn.main(['check', '--json']), 1)
            dn.main(['check', '--quiet'])
            dn.main(['check'])
        self.assertEqual([call.args[0] for call in check.call_args_list], ['json', 'quiet', 'lines'])
        with mock.patch.object(dn, 'cmd_setup', return_value=0) as setup:
            dn.main(['setup', '--yes'])
            dn.main(['setup'])
        self.assertEqual([call.args[0] for call in setup.call_args_list], [True, False])
        with mock.patch.object(dn, 'cmd_fix', return_value=3) as fix:
            self.assertEqual(dn.main(['fix', '--yes']), 3)
        fix.assert_called_once_with(True)
        self.assertEqual(self.capture(dn.main, ['fix', '--force'])[0], 2)
        with mock.patch.object(dn, 'cmd_guard', return_value=3) as guard:
            self.assertEqual(dn.main(['guard', '--point', 'sonar']), 3)
        guard.assert_called_once_with(point='sonar', project='', limit=dn.GUARD_LIMIT)
        self.assertEqual(self.capture(dn.main, ['guard'])[0], 2)


if __name__ == '__main__':
    unittest.main()
