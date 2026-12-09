"""Unit tests of scripts/docker_stacks.py, the logic /run-tools and /my-docker share, in-process for the coverage gate.

The helpers it took from run-tools.py (run, the x-run-tools reading, the rollback tags, the containers) keep their
tests in test_run_tools.py, through the instance run-tools.py loads; these cover what the two scripts call in common.
"""

import importlib.util
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

MODULE_PATH = Path(__file__).resolve().parent.parent / 'docker_stacks.py'
SPEC = importlib.util.spec_from_file_location('docker_stacks', MODULE_PATH)
ds = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ds)


def answers(table):
    """Returns a fake subprocess.run: (code, stdout, stderr) of table["json"] for a call with --format, else "yaml"."""

    def fake(args, **kwargs):
        key = 'json' if '--format' in args else 'yaml'
        code, out, err = table[key]
        return subprocess.CompletedProcess(args, code, out, err)

    return fake


class LoadComposeTests(unittest.TestCase):
    def test_config_and_blocks(self):
        config = {'services': {'db': {}, 'web': {}}}
        yaml_text = 'services:\n  web:\n    x-run-tools:\n      title: Web\n'
        fake = answers({'json': (0, json.dumps(config), ''), 'yaml': (0, yaml_text, '')})
        with mock.patch.object(ds.subprocess, 'run', fake):
            self.assertEqual(
                ds.load_compose('/w', ['docker', 'compose', 'config']), (config, {'web': {'title': 'Web'}}, '')
            )

    def test_an_unreadable_yaml_keeps_the_config(self):
        fake = answers({'json': (0, '{"services": {}}', ''), 'yaml': (1, '', 'bad')})
        with mock.patch.object(ds.subprocess, 'run', fake):
            self.assertEqual(ds.load_compose('/w', ['c']), ({'services': {}}, {}, ''))

    def test_a_compose_error(self):
        fake = answers({'json': (1, '', '\nno such file\nmore'), 'yaml': (0, '', '')})
        with mock.patch.object(ds.subprocess, 'run', fake):
            self.assertEqual(ds.load_compose('/w', ['c']), (None, {}, 'no such file'))


class DescribeTests(unittest.TestCase):
    def test_the_first_service_with_a_block(self):
        item = {'title': 'pg', 'url': ''}
        config = {'services': {'admin': {}, 'db': {}, 'web': {}}}
        blocks = {
            'web': {'title': 'Web'},
            'db': {'title': 'Postgres', 'url': 'u', 'description': '', 'requires': ['A', []]},
        }
        ds.describe(item, config, blocks)
        self.assertEqual(item, {'title': 'Postgres', 'url': 'u', 'requires': ['A']})

    def test_no_block_leaves_the_item(self):
        item = {'title': 'pg'}
        ds.describe(item, {'services': {'db': {}}}, {})
        self.assertEqual(item, {'title': 'pg'})


class ServiceModelTests(unittest.TestCase):
    SERVICE = {
        'build': {'context': '.'},
        'stop_grace_period': '1m',
        'ports': [{'published': '8080-8081', 'host_ip': '127.0.0.1'}, {'target': 9}],
        'volumes': [
            {'type': 'bind', 'source': '/w/custom/a.json', 'target': '/a', 'read_only': True},
            {'type': 'bind', 'source': '/w/data', 'target': '/d', 'bind': {'create_host_path': True}},
            {'type': 'volume', 'source': 'data', 'target': '/v'},
            {'type': 'volume', 'target': '/anon'},
        ],
    }

    def test_without_a_source_map(self):
        model = ds.service_model('web', self.SERVICE, 'acme')
        self.assertEqual(model['image'], 'acme-web')
        self.assertTrue(model['build'])
        self.assertEqual(model['ports'], [{'host_ip': '127.0.0.1', 'port': 8080}])
        self.assertEqual(model['needed_files'], ['/w/custom/a.json'])
        self.assertEqual((model['named_volumes'], model['moved_binds'], model['grace']), (['data'], [], 60))

    def test_a_source_map_moves_a_bind(self):
        def moved(source):
            """Moves a source under /w/custom to /other."""
            return source.replace('/w/custom', '/other')

        model = ds.service_model('web', {**self.SERVICE, 'image': 'acme/web:1'}, 'acme', moved)
        self.assertEqual(model['image'], 'acme/web:1')
        self.assertEqual(model['needed_files'], ['/other/a.json'])
        self.assertEqual(model['moved_binds'], [{'source': '/other/a.json', 'target': '/a', 'read_only': True}])


class ChecksTests(unittest.TestCase):
    def test_missing_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.realpath(tmp)
            Path(root, 'here').touch()
            services = [{'needed_files': [f'{root}/here', f'{root}/gone', '/elsewhere/gone', '']}]
            self.assertEqual(
                ds.missing_files(root, services, 'README of x'),
                ['configuration missing: gone (README of x)', 'configuration missing: /elsewhere/gone (README of x)'],
            )

    def test_missing_variables(self):
        self.assertEqual(
            ds.missing_variables(['A', 'B', 'C'], {'A': '1', 'B': ''}, 'x/.env', '; hint'),
            ['configuration missing: B in x/.env; hint', 'configuration missing: C in x/.env; hint'],
        )

    def test_busy_ports(self):
        services = [{'ports': [{'port': 1, 'host_ip': ''}, {'port': 2, 'host_ip': ''}, {'port': 3, 'host_ip': ''}]}]
        running = [
            {'running': True, 'ports': {2}, 'name': 'acme-db-1'},
            {'running': False, 'ports': {3}, 'name': 'acme-old-1'},
        ]
        with mock.patch.object(ds, 'port_open', lambda port, host='': port == 3):
            self.assertEqual(
                ds.busy_ports(services, {1}, running),
                ['port 2 busy: container acme-db-1', 'port 3 busy: another process'],
            )

    def test_has_command(self):
        with mock.patch.object(ds.shutil, 'which', lambda name: '/bin/x' if name == 'docker' else None):
            self.assertTrue(ds.has_command('docker'))
            self.assertFalse(ds.has_command('colima'))


class DockerTests(unittest.TestCase):
    def test_compose_stop_stops_only(self):
        with mock.patch.object(ds.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0)) as call:
            self.assertEqual(ds.compose_stop('/w', ['docker', 'compose', '-p', 'acme'], ['web']), 0)
            self.assertEqual(ds.compose_stop('/w', ['docker', 'compose', '-p', 'acme']), 0)
        self.assertEqual(
            [c.args[0] for c in call.call_args_list],
            [['docker', 'compose', '-p', 'acme', 'stop', 'web'], ['docker', 'compose', '-p', 'acme', 'stop']],
        )

    def test_network_guard_passes_the_point(self):
        done = subprocess.CompletedProcess([], 0, '', '')
        with mock.patch.object(ds.subprocess, 'run', return_value=done) as call:
            self.assertEqual(ds.network_guard('/w', 'tools'), (0, ''))
        self.assertEqual(call.call_args.args[0][-4:], [ds.NETWORK_CHECK, 'guard', '--point', 'tools'])
        self.assertTrue(os.path.isfile(ds.NETWORK_CHECK))


if __name__ == '__main__':
    unittest.main()
