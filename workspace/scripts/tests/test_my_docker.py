"""Unit tests of scripts/my-docker.py (the work behind /my-docker), in-process so the coverage gate measures them.

Every command goes through subprocess.run, replaced here by FakeDocker: no docker is reached. The stacks are
fictitious (acme-*), in a temp custom/my-dockers/ and its copy of main, .work/custom-main/my-dockers/, each with the
link data the copy gives a stack (scripts/custom-repos.sh main-copy); tests/my-docker/test-my-docker.sh covers the
same behavior end to end through my-docker.sh.
"""

import contextlib
import importlib.util
import io
import json
import os
import re
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

MODULE_PATH = Path(__file__).resolve().parent.parent / 'my-docker.py'
SPEC = importlib.util.spec_from_file_location('my_docker', MODULE_PATH)
md = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(md)
# The shared logic my-docker.py loaded (docker_stacks.py): patched and called on this instance.
ds = md.DS

CACHE_PORT, STORE_PORT = 26379, 25432
# The folder acme-store runs from, in the copy of main, as the refusals show it.
COPY_STORE = '.work/custom-main/my-dockers/acme-store'


def bind(source, target, create=True, written=None):
    """Returns (resolved, written) long-syntax bind mounts, as docker compose config prints them."""
    resolved = {'type': 'bind', 'source': source, 'target': target}
    if create:
        resolved['bind'] = {'create_host_path': True}
    return resolved, {**resolved, 'source': written if written is not None else source}


class FakeDocker:
    """Stands in for subprocess.run: answers docker compose config per project (-p), ps, inspect, image and tag from
    the state the test sets, and records every call. A regex of `fail` matched on the joined argv returns its (code,
    stderr) first."""

    def __init__(self):
        self.calls = []
        self.fail = {}
        self.stacks = {}
        self.containers = []
        self.images = {}
        self.volumes = []

    def add(self, stack, services, yaml_text='', raw=None, top=None, raw_top=None):
        """Declares the config of a stack: {service: resolved model}, its YAML and the config as written; top and
        raw_top add top-level sections (volumes, secrets, configs) to the resolved and the written config."""
        written = raw if raw is not None else services
        top = top or {}
        self.stacks[f'my-dockers-{stack}'] = {
            'json': {'name': f'my-dockers-{stack}', 'services': services, **top},
            'raw': {'name': f'my-dockers-{stack}', 'services': written, **(top if raw_top is None else raw_top)},
            'yaml': yaml_text or f'name: my-dockers-{stack}\nservices:\n',
        }

    def joined(self):
        """Returns every recorded call as one line of text each."""
        return [' '.join(call) for call in self.calls]

    def called(self, pattern):
        """Tells whether a recorded call matches the regex."""
        return any(re.search(pattern, line) for line in self.joined())

    def compose(self, args):
        """Answers docker compose config (resolved JSON, written JSON or YAML) and up/stop."""
        project = args[args.index('-p') + 1]
        stack = self.stacks.get(project)
        if 'config' in args:
            if stack is None:
                return 1, '', 'no such file\n'
            if '--no-path-resolution' in args:
                return 0, json.dumps(stack['raw']), ''
            if '--format' in args:
                return 0, json.dumps(stack['json']), ''
            return 0, stack['yaml'], ''
        return 0, '', ''

    def answer(self, args):
        """Returns (code, stdout, stderr) of a command."""
        line = ' '.join(args)
        for pattern, (code, err) in self.fail.items():
            if re.search(pattern, line):
                return code, '', err
        if args[0] != 'docker':
            raise FileNotFoundError(args[0])
        sub = args[1]
        if sub == 'compose':
            return self.compose(args)
        if sub == 'ps':
            return 0, '\n'.join(item['Id'] for item in self.containers), ''
        if sub == 'inspect':
            return 0, json.dumps(self.containers), ''
        if sub == 'volume' and args[2] == 'ls':
            return 0, ''.join(f'{name}\n' for name in self.volumes), ''
        if sub == 'image' and args[2] == 'inspect':
            ref = args[-1]
            return (0, self.images[ref] + '\n', '') if ref in self.images else (1, '', 'no such image')
        return 0, '', ''

    def __call__(self, args, **kwargs):
        self.calls.append(list(args))
        code, out, err = self.answer(args)
        return subprocess.CompletedProcess(args, code, out, err)


def container(cid, project, service, running=True, port=None, image='sha256:img'):
    """Returns the docker inspect data of one compose container."""
    ports = {'80/tcp': [{'HostIp': '127.0.0.1', 'HostPort': str(port)}]} if port else {}
    return {
        'Id': cid,
        'Name': f'/{project}-{service}-1',
        'Image': image,
        'State': {'Running': running},
        'Config': {'Labels': {ds.PROJECT_LABEL: project, ds.SERVICE_LABEL: service}},
        'NetworkSettings': {'Ports': ports},
    }


class MyDockerTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = os.path.realpath(self.tmp.name)
        self.stacks = os.path.join(self.root, 'custom', 'my-dockers')
        self.copy = os.path.join(self.root, '.work', 'custom-main', 'my-dockers')
        os.makedirs(self.stacks)
        os.makedirs(self.copy)
        self.addCleanup(self.writable)
        env = mock.patch.dict(os.environ, {})
        env.start()
        self.addCleanup(env.stop)
        for name in (ds.CUSTOM_DIR_VAR, 'CACHE_KEY'):
            os.environ.pop(name, None)
        self.fake = FakeDocker()
        self.guard = (0, '')
        self.points = []
        self.busy = set()
        self.docker = True
        for target, attr, value in (
            (ds.subprocess, 'run', self.fake),
            (ds, 'network_guard', lambda root, point: self.points.append(point) or self.guard),
            (ds, 'has_command', lambda name: self.docker),
            (ds, 'port_open', lambda port, host='': port in self.busy),
        ):
            patcher = mock.patch.object(target, attr, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.cache_stack()

    def writable(self):
        """Gives the copy of main its write permission back, so the temp folder can be deleted."""
        for top, _, files in os.walk(os.path.join(self.root, '.work')):
            os.chmod(top, 0o755)
            for name in files:
                if not os.path.islink(os.path.join(top, name)):
                    os.chmod(os.path.join(top, name), 0o644)

    def checkout(self, stack, compose=True):
        """Returns the folder of a stack in the checkout, created (with a compose.yaml when asked)."""
        path = os.path.join(self.stacks, stack)
        os.makedirs(path, exist_ok=True)
        if compose:
            Path(path, 'compose.yaml').write_text(f'name: my-dockers-{stack}\n', encoding='utf-8')
        return path

    def folder(self, stack):
        """Returns the folder a stack runs from, in the copy of main, created with its compose.yaml and the link data
        to its data folder in the checkout, as main-copy makes it; the stack's folder of the checkout too."""
        path = os.path.join(self.copy, stack)
        os.makedirs(path, exist_ok=True)
        Path(path, 'compose.yaml').write_text(f'name: my-dockers-{stack}\n', encoding='utf-8')
        if not os.path.lexists(os.path.join(path, 'data')):
            os.symlink(f'../../../../custom/my-dockers/{stack}/data', os.path.join(path, 'data'))
        self.checkout(stack)
        return path

    def cache_stack(self):
        """A valid stack, acme-cache: a named volume, a config file bound relative, a port, an x-run-tools block."""
        folder = self.folder('acme-cache')
        os.makedirs(os.path.join(folder, 'config'))
        Path(folder, 'config', 'cache.conf').write_text('x\n', encoding='utf-8')
        conf, conf_written = bind(f'{folder}/config/cache.conf', '/c', create=False, written='./config/cache.conf')
        resolved = {
            'cache': {
                'image': 'acme/cache:7',
                'ports': [{'host_ip': '127.0.0.1', 'target': 6379, 'published': str(CACHE_PORT)}],
                'volumes': [{'type': 'volume', 'source': 'data', 'target': '/data'}, conf],
            }
        }
        raw = {'cache': {**resolved['cache'], 'volumes': [resolved['cache']['volumes'][0], conf_written]}}
        yaml_text = (
            'name: my-dockers-acme-cache\nservices:\n  cache:\n    image: acme/cache:7\n    x-run-tools:\n'
            '      title: Acme cache\n      url: http://localhost:26379\n'
        )
        self.fake.add('acme-cache', resolved, yaml_text, raw)

    def store_stack(self, source, written, **service):
        """A stack, acme-store, with one bind mount: its resolved and its written source."""
        folder = self.folder('acme-store')
        mount, mount_written = bind(source, '/var/lib/data', written=written)
        resolved = {'store': {'image': 'acme/store:16', 'volumes': [mount], **service}}
        raw = {'store': {'image': 'acme/store:16', 'volumes': [mount_written], **service}}
        self.fake.add('acme-store', resolved, '', raw)
        return folder

    def quiet(self, func, *args):
        """Calls func with stdout and stderr captured; returns (result, stdout, stderr)."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            result = func(*args)
        return result, out.getvalue(), err.getvalue()

    def stacks_by_id(self):
        """Returns {id: stack} of the model of the temp workspace."""
        return {stack['id']: stack for stack in md.model(self.root)}


class ListTests(MyDockerTestCase):
    def test_list_with_and_without_x_run_tools(self):
        self.store_stack(f'{self.copy}/acme-store/data', './data')
        code, out, _ = self.quiet(md.cmd_list, self.root, True)
        self.assertEqual(code, 0)
        listed = json.loads(out)
        self.assertEqual(listed['folder'], 'custom/my-dockers')
        by_id = {item['id']: item for item in listed['stacks']}
        self.assertEqual(list(by_id), ['acme-cache', 'acme-store'])
        cache = by_id['acme-cache']
        self.assertEqual((cache['title'], cache['url']), ('Acme cache', 'http://localhost:26379'))
        self.assertEqual(
            (cache['project'], cache['state'], cache['ports']), ('my-dockers-acme-cache', 'stopped', [26379])
        )
        self.assertEqual(cache['missing'], [])
        self.assertEqual((by_id['acme-store']['title'], by_id['acme-store']['url']), ('acme-store', ''))
        self.assertEqual(by_id['acme-store']['missing'], [])

    def test_the_table_and_a_folder_without_compose(self):
        os.makedirs(os.path.join(self.stacks, 'notes'))
        Path(self.stacks, 'README.md').write_text('# My Docker\n', encoding='utf-8')
        code, out, _ = self.quiet(md.cmd_list, self.root, False)
        self.assertEqual(code, 0)
        self.assertIn('| Stack | State | URL | Notes |', out)
        self.assertIn('| acme-cache | stopped | http://localhost:26379 |  |', out)
        self.assertNotIn('notes', out)

    def test_no_folder_lists_nothing(self):
        os.rename(self.stacks, self.stacks + '.off')
        os.rename(self.copy, self.copy + '.off')
        code, out, _ = self.quiet(md.cmd_list, self.root, True)
        self.assertEqual((code, json.loads(out)['stacks']), (0, []))

    def test_a_folder_name_that_is_no_stack_id(self):
        self.folder('Acme_Bad')
        stack = self.stacks_by_id()['Acme_Bad']
        self.assertIn('not a stack name', stack['missing'][0])
        self.assertFalse(self.fake.called('my-dockers-Acme_Bad'))

    def test_a_compose_error(self):
        self.folder('acme-broken')
        self.assertEqual(self.stacks_by_id()['acme-broken']['missing'], ['compose error: no such file'])

    def test_without_docker(self):
        self.docker = False
        stack = self.stacks_by_id()['acme-cache']
        self.assertEqual((stack['missing'], stack['state']), (['docker not found'], 'stopped'))

    def test_the_other_custom_layer(self):
        """AIWP_CUSTOM_DIR=<ws>/custom: the stacks run from <ws>/.work/custom-main/, the copy beside that layer."""
        other = os.path.join(self.root, 'other-ws')
        os.makedirs(other)
        os.rename(os.path.join(self.root, 'custom'), os.path.join(other, 'custom'))
        os.rename(os.path.join(self.root, '.work'), os.path.join(other, '.work'))
        os.environ[ds.CUSTOM_DIR_VAR] = os.path.join(other, 'custom')
        code, out, _ = self.quiet(md.cmd_list, self.root, True)
        listed = json.loads(out)
        self.assertEqual((code, listed['folder']), (0, 'other-ws/custom/my-dockers'))
        self.assertEqual(listed['copy'], 'other-ws/.work/custom-main/my-dockers')
        self.assertEqual([item['id'] for item in listed['stacks']], ['acme-cache'])
        self.assertTrue(self.fake.called(f'-f {other}/.work/custom-main/my-dockers/acme-cache/compose.yaml config'))

    def test_state_up_needs_every_service_running(self):
        services = {name: {'image': f'acme/{name}:1'} for name in ('api', 'worker')}
        self.folder('acme-pair')
        self.fake.add('acme-pair', services)
        self.fake.containers = [
            container('p1', 'my-dockers-acme-pair', 'api'),
            container('p2', 'my-dockers-acme-pair', 'worker', running=False),
        ]
        self.assertEqual(self.stacks_by_id()['acme-pair']['state'], 'stopped')
        self.fake.containers[1] = container('p2', 'my-dockers-acme-pair', 'worker')
        self.assertEqual(self.stacks_by_id()['acme-pair']['state'], 'up')

    def test_state_up_and_its_own_port(self):
        self.fake.containers = [container('c1', 'my-dockers-acme-cache', 'cache', port=CACHE_PORT)]
        self.busy = {CACHE_PORT}
        stack = self.stacks_by_id()['acme-cache']
        self.assertEqual((stack['state'], stack['missing']), ('up', []))


class BindRuleTests(MyDockerTestCase):
    """AC-2: a bind mount written absolute, or resolving outside the stack folder, refuses the stack."""

    def refusals(self):
        """Returns the missing list of acme-store."""
        return self.stacks_by_id()['acme-store']['missing']

    def test_relative_inside_is_accepted(self):
        self.store_stack(f'{self.copy}/acme-store/data', './data')
        self.assertEqual(self.refusals(), [])

    def test_the_stack_folder_itself_is_accepted(self):
        self.store_stack(f'{self.copy}/acme-store', '.')
        self.assertEqual(self.refusals(), [])

    def test_an_absolute_path_is_refused_even_inside_the_folder(self):
        self.store_stack('/srv/acme/data', '/srv/acme/data')
        self.assertEqual(len(self.refusals()), 1)
        self.assertIn('service store mounts /srv/acme/data at /var/lib/data, an absolute path', self.refusals()[0])
        inside = f'{self.copy}/acme-store/data'
        self.store_stack(inside, inside)
        self.assertIn(f'mounts {inside} at /var/lib/data, an absolute path', self.refusals()[0])

    def test_a_relative_path_outside_is_refused(self):
        self.store_stack(f'{self.copy}/shared', '../shared')
        self.assertIn(f'service store mounts ../shared at /var/lib/data, outside {COPY_STORE}', self.refusals()[0])

    def test_home_and_variables_count_by_where_they_resolve(self):
        self.store_stack(f'{self.root}/home/data', '~/data')
        self.assertIn('mounts ~/data at /var/lib/data, outside', self.refusals()[0])
        self.store_stack(f'{self.copy}/acme-store/data', '${STORE_DIR}/data')
        self.assertEqual(self.refusals(), [])
        self.store_stack(f'{self.root}/other', '${STORE_DIR}')
        self.assertIn('mounts ${STORE_DIR} at', self.refusals()[0])

    def test_a_link_that_leaves_the_folder_is_refused(self):
        folder = self.folder('acme-store')
        os.makedirs(os.path.join(self.root, 'outside'))
        os.remove(os.path.join(folder, 'data'))
        os.symlink(os.path.join(self.root, 'outside'), os.path.join(folder, 'data'))
        self.store_stack(f'{folder}/data', './data')
        self.assertIn('mounts ./data at /var/lib/data, outside', self.refusals()[0])

    def test_written_and_resolved_mounts_pair_by_target_whatever_their_order(self):
        folder = self.folder('acme-store')
        os.makedirs(os.path.join(self.stacks, 'acme-store', 'data'))
        inside, inside_written = bind(f'{folder}/data', '/b', create=False, written='./data')
        absolute, absolute_written = bind('/srv/acme', '/a', written='/srv/acme')
        resolved = {'store': {'image': 'acme/store:16', 'volumes': [inside, absolute]}}
        raw = {'store': {'image': 'acme/store:16', 'volumes': [absolute_written, inside_written]}}
        self.fake.add('acme-store', resolved, '', raw)
        self.assertEqual(len(self.refusals()), 1)
        self.assertIn('service store mounts /srv/acme at /a, an absolute path', self.refusals()[0])

    def test_without_the_written_config_only_the_resolved_path_counts(self):
        self.store_stack('/srv/acme/data', '/srv/acme/data')
        self.fake.fail[r'--no-path-resolution'] = (1, 'unknown flag')
        self.assertIn('mounts /srv/acme/data at /var/lib/data, outside', self.refusals()[0])

    def test_up_refuses_that_stack_and_starts_the_other(self):
        self.store_stack('/srv/acme/data', '/srv/acme/data')
        code, out, _ = self.quiet(md.cmd_up, self.root, ['acme-store', 'acme-cache'])
        self.assertEqual(code, 1)
        self.assertIn('refused: acme-store: bind mount refused: service store mounts /srv/acme/data', out)
        self.assertTrue(self.fake.called(r'-p my-dockers-acme-cache .*up -d --build --wait --wait-timeout 300$'))
        self.assertFalse(self.fake.called(r'-p my-dockers-acme-store .* up '))
        self.assertIn('| acme-cache |', out)


class TopLevelPathTests(MyDockerTestCase):
    """The bind mount rule also holds for a named volume bound to a device and a secret or config read from a file."""

    def refusals(self, top, raw_top=None):
        """Declares acme-store with these top-level sections and returns its missing list."""
        self.folder('acme-store')
        self.fake.add('acme-store', {'store': {'image': 'acme/store:16'}}, '', None, top, raw_top)
        return self.stacks_by_id()['acme-store']['missing']

    @staticmethod
    def device(path, **opts):
        """Returns a named volume of the local driver bound to a host path."""
        return {'driver_opts': {'type': 'none', 'o': 'bind', 'device': path, **opts}}

    def test_a_volume_bound_to_an_absolute_device_is_refused(self):
        missing = self.refusals({'volumes': {'data': self.device('/srv/acme')}})
        self.assertEqual(len(missing), 1)
        self.assertIn('volume refused: data binds /srv/acme, an absolute path', missing[0])
        bound = {'data': {'driver_opts': {'o': 'rbind,ro', 'device': '/srv/acme'}}}
        self.assertIn('volume refused: data binds /srv/acme', self.refusals({'volumes': bound})[0])

    def test_a_volume_bound_to_a_relative_device_inside_is_accepted(self):
        self.assertEqual(self.refusals({'volumes': {'data': self.device('./data')}}), [])
        self.assertEqual(self.refusals({'volumes': {'data': {'driver_opts': {'type': 'nfs', 'device': ':/x'}}}}), [])

    def test_a_volume_bound_outside_is_refused(self):
        missing = self.refusals({'volumes': {'data': self.device('../shared')}})
        self.assertIn(f'volume refused: data binds ../shared, outside {COPY_STORE}', missing[0])

    def test_a_secret_file_absolute_is_refused(self):
        missing = self.refusals({'secrets': {'key': {'file': '/etc/acme/key'}}})
        self.assertEqual(missing[0].split(';')[0], 'secret refused: key reads /etc/acme/key, an absolute path')

    def test_a_secret_and_config_file_inside_are_accepted(self):
        folder = f'{self.copy}/acme-store'
        top = {'secrets': {'key': {'file': f'{folder}/key'}}, 'configs': {'conf': {'file': f'{folder}/app.conf'}}}
        raw_top = {'secrets': {'key': {'file': './key'}}, 'configs': {'conf': {'file': './app.conf'}}}
        self.assertEqual(self.refusals(top, raw_top), [])

    def test_a_config_file_resolving_outside_is_refused(self):
        top = {'configs': {'conf': {'file': f'{self.copy}/app.conf'}}}
        missing = self.refusals(top, {'configs': {'conf': {'file': '../app.conf'}}})
        self.assertIn(f'config refused: conf reads ../app.conf, outside {COPY_STORE}', missing[0])

    def test_an_entry_no_service_uses_is_read_as_written(self):
        missing = self.refusals({}, {'secrets': {'old': {'file': '/etc/acme/old'}, 'env': {'environment': 'HOME'}}})
        self.assertEqual(len(missing), 1)
        self.assertIn('secret refused: old reads /etc/acme/old, an absolute path', missing[0])


class NameTests(MyDockerTestCase):
    """The top name: of a stack's compose file is its project, my-dockers-<stack>; another name refuses it."""

    def test_another_name_refuses_the_stack(self):
        folder = self.store_stack(f'{self.copy}/acme-store/data', './data')
        Path(folder, 'compose.yaml').write_text('name: acme-store\nservices: {}\n', encoding='utf-8')
        missing = self.stacks_by_id()['acme-store']['missing']
        self.assertEqual(len(missing), 1)
        self.assertIn('name: acme-store in compose.yaml, expected name: my-dockers-acme-store', missing[0])
        result, out, _ = self.quiet(md.cmd_up, self.root, ['acme-store', 'acme-cache'])
        self.assertEqual(result, 1)
        self.assertIn('refused: acme-store: name: acme-store', out)
        started = [call for call in self.fake.joined() if ' up -d ' in call]
        self.assertEqual(len(started), 1)
        self.assertIn('-p my-dockers-acme-cache ', started[0])

    def test_the_right_name_or_none_is_accepted(self):
        folder = self.store_stack(f'{self.copy}/acme-store/data', './data')
        self.assertEqual(self.stacks_by_id()['acme-store']['missing'], [])
        Path(folder, 'compose.yaml').write_text('services: {}\n', encoding='utf-8')
        self.assertEqual(self.stacks_by_id()['acme-store']['missing'], [])


class ConfigurationTests(MyDockerTestCase):
    def test_a_missing_file_and_variable(self):
        os.remove(os.path.join(self.copy, 'acme-cache', 'config', 'cache.conf'))
        self.fake.stacks['my-dockers-acme-cache']['yaml'] += '      requires:\n        - CACHE_KEY\n'
        missing = self.stacks_by_id()['acme-cache']['missing']
        self.assertIn(
            'configuration missing: .work/custom-main/my-dockers/acme-cache/config/cache.conf '
            '(README of custom/my-dockers)',
            missing,
        )
        self.assertIn(
            'configuration missing: CACHE_KEY in custom/my-dockers/acme-cache/.env; create it with /local-env '
            'custom/my-dockers/acme-cache',
            missing,
        )

    def test_the_env_file_of_the_stack(self):
        self.fake.stacks['my-dockers-acme-cache']['yaml'] += '      requires:\n        - CACHE_KEY\n'
        env = os.path.join(self.stacks, 'acme-cache', '.env')
        self.assertFalse(self.fake.called('--env-file'))
        Path(env).write_text('CACHE_KEY=\n', encoding='utf-8')
        self.assertEqual(
            self.stacks_by_id()['acme-cache']['missing'],
            ['configuration missing: CACHE_KEY in custom/my-dockers/acme-cache/.env'],
        )
        self.assertTrue(self.fake.called(f'-p my-dockers-acme-cache --env-file {env} -f '))
        Path(env).write_text('CACHE_KEY=s3cr3t\n', encoding='utf-8')
        self.assertEqual(self.stacks_by_id()['acme-cache']['missing'], [])
        os.remove(env)
        os.environ['CACHE_KEY'] = 'from-env'
        self.assertEqual(self.stacks_by_id()['acme-cache']['missing'], [])


class PortTests(MyDockerTestCase):
    """AC-3: a busy host port refuses the stack naming the port."""

    def test_a_port_another_process_holds(self):
        self.busy = {CACHE_PORT}
        code, out, _ = self.quiet(md.cmd_up, self.root, ['acme-cache'])
        self.assertEqual(code, 1)
        self.assertIn(f'refused: acme-cache: port {CACHE_PORT} busy: another process', out)
        self.assertFalse(self.fake.called(' up '))

    def test_a_port_another_container_holds(self):
        self.fake.containers = [container('x1', 'billing-api', 'db', port=CACHE_PORT)]
        missing = self.stacks_by_id()['acme-cache']['missing']
        self.assertEqual(missing, [f'port {CACHE_PORT} busy: container billing-api-db-1'])


class UpTests(MyDockerTestCase):
    def test_up_tags_the_rollback_before_the_build(self):
        self.fake.containers = [container('c1', 'my-dockers-acme-cache', 'cache', running=False, image='sha256:old')]
        code, out, _ = self.quiet(md.cmd_up, self.root, ['acme-cache'])
        self.assertEqual(code, 0)
        self.assertIn('starting: acme-cache in my-dockers-acme-cache', out)
        calls = self.fake.joined()
        tag = next(i for i, line in enumerate(calls) if line == 'docker tag sha256:old acme/cache:rollback-latest')
        up = next(i for i, line in enumerate(calls) if ' up -d ' in line)
        self.assertLess(tag, up)
        self.assertEqual(self.points, ['tools'])

    def test_a_first_build_and_a_failed_tag(self):
        code, out, _ = self.quiet(md.cmd_up, self.root, ['acme-cache'])
        self.assertEqual(code, 0)
        self.assertIn('first build of acme/cache:7: no checkpoint yet', out)
        self.fake.images['acme/cache:7'] = 'sha256:local'
        self.fake.fail[r'^docker tag '] = (1, 'no space')
        code, out, _ = self.quiet(md.cmd_up, self.root, ['acme-cache'])
        self.assertEqual(code, 1)
        self.assertIn('refused: acme-cache: docker tag sha256:local failed: no space', out)

    def test_compose_up_failing(self):
        self.fake.fail[r' up -d '] = (1, 'boom')
        with mock.patch.object(ds, 'run_live', return_value=1):
            code, out, _ = self.quiet(md.cmd_up, self.root, ['acme-cache'])
        self.assertEqual(code, 1)
        self.assertIn('error: acme-cache: docker compose up failed', out)

    def test_an_unknown_stack(self):
        code, _, err = self.quiet(md.cmd_up, self.root, ['acme-nothing', 'acme-cache'])
        self.assertEqual(code, 2)
        self.assertIn('not a stack of custom/my-dockers/: acme-nothing (stacks: acme-cache)', err)
        self.assertEqual(self.points, [])


class NetworkGuardTests(MyDockerTestCase):
    def test_a_blocked_check_starts_nothing(self):
        self.guard = (3, '╭─ ⛔ DOCKER PUBLISHING BLOCKED')
        code, out, _ = self.quiet(md.cmd_up, self.root, ['acme-cache'])
        self.assertEqual(code, 3)
        self.assertIn('DOCKER PUBLISHING BLOCKED', out)
        self.assertIn('blocked: no stack started', out)
        self.assertFalse(self.fake.called(r' up |^docker tag'))

    def test_a_check_that_cannot_run(self):
        self.guard = (2, '')
        code, out, _ = self.quiet(md.cmd_up, self.root, ['acme-cache'])
        self.assertEqual(code, 1)
        self.assertIn('the Docker network check could not run (exit 2): no stack started', out)
        self.assertFalse(self.fake.called(' up '))


class DownTests(MyDockerTestCase):
    """AC-4: down stops the containers; volumes and images stay."""

    def test_down_stops_only(self):
        self.fake.containers = [container('c1', 'my-dockers-acme-cache', 'cache', port=CACHE_PORT)]
        with mock.patch.object(ds, 'run_live', side_effect=lambda args, root: self.fake(args).returncode):
            code, out, _ = self.quiet(md.cmd_down, self.root, ['acme-cache'])
        self.assertEqual(code, 0)
        self.assertIn('stopping: acme-cache', out)
        compose = f'{self.copy}/acme-cache/compose.yaml'
        self.assertTrue(self.fake.called(f'^docker compose -p my-dockers-acme-cache -f {compose} stop$'))
        # The only volume call is the read-only listing of the legacy check (docker volume ls).
        self.assertFalse(self.fake.called(r' down|\brm\b|-v\b|volume (rm|prune|create)|image rm'))

    def test_down_failing_and_unknown(self):
        with mock.patch.object(ds, 'run_live', return_value=1):
            code, out, _ = self.quiet(md.cmd_down, self.root, ['acme-cache'])
        self.assertEqual(code, 1)
        self.assertIn('error: acme-cache: docker compose stop failed', out)
        self.assertEqual(self.quiet(md.cmd_down, self.root, ['acme-nothing'])[0], 2)


class CopyOfMainTests(MyDockerTestCase):
    """AC-16: a stack starts from the read-only copy of main of custom/, reads the .env of the checkout and writes its
    data in the checkout's data folder, through the copy's link data; the copy stays as it was."""

    def snapshot(self):
        """Returns every entry of the copy of main, links not followed: its path, mode, and content or link target."""
        found = {}
        for top, dirs, files in os.walk(os.path.join(self.root, '.work')):
            for name in [*dirs, *files]:
                path = os.path.join(top, name)
                info = os.lstat(path)
                if stat.S_ISLNK(info.st_mode):
                    found[path] = ('link', os.readlink(path))
                elif stat.S_ISREG(info.st_mode):
                    found[path] = (stat.S_IMODE(info.st_mode), Path(path).read_bytes())
                else:
                    found[path] = (stat.S_IMODE(info.st_mode), None)
        return found

    def read_only(self):
        """Makes the copy of main read-only, as main-copy leaves it (links untouched)."""
        for top, dirs, files in os.walk(os.path.join(self.root, '.work'), topdown=False):
            for name in [*dirs, *files]:
                path = os.path.join(top, name)
                if not os.path.islink(path):
                    os.chmod(path, stat.S_IMODE(os.lstat(path).st_mode) & ~0o222)
            os.chmod(top, 0o555)

    def test_up_runs_the_copy_with_the_env_and_data_of_the_checkout(self):
        self.store_stack(f'{self.copy}/acme-store/data', './data')
        self.fake.stacks['my-dockers-acme-store']['yaml'] += '    x-run-tools:\n      requires:\n        - STORE_KEY\n'
        env = os.path.join(self.stacks, 'acme-store', '.env')
        Path(env).write_text('STORE_KEY=s3cr3t\n', encoding='utf-8')
        self.read_only()
        before = self.snapshot()
        started = []
        with mock.patch.object(ds, 'run_live', side_effect=lambda args, root: started.append(args) or 0):
            code, out, _ = self.quiet(md.cmd_up, self.root, ['acme-store'])
        self.assertEqual(code, 0, out)
        data = os.path.join(self.stacks, 'acme-store', 'data')
        self.assertIn('made: custom/my-dockers/acme-store/data', out)
        self.assertTrue(os.path.isdir(data) and not os.path.islink(data))
        compose = f'{self.copy}/acme-store/compose.yaml'
        self.assertEqual(
            started[0][:8], ['docker', 'compose', '-p', 'my-dockers-acme-store', '--env-file', env, '-f', compose]
        )
        self.assertEqual(os.path.realpath(os.path.join(self.copy, 'acme-store', 'data')), data)
        Path(self.copy, 'acme-store', 'data', 'row').write_text('1\n', encoding='utf-8')
        self.assertTrue(os.path.isfile(os.path.join(data, 'row')))
        self.assertEqual(self.snapshot(), before)
        modes = [entry[0] for entry in before.values() if entry[0] != 'link']
        self.assertTrue(modes and all(mode & 0o222 == 0 for mode in modes))
        self.assertEqual(self.quiet(md.cmd_up, self.root, ['acme-store'])[1].count('made:'), 0)

    def test_paths_under_the_data_folder_and_only_its_own(self):
        self.store_stack(f'{self.copy}/acme-store/data/pg', './data/pg')
        self.assertEqual(self.stacks_by_id()['acme-store']['missing'], [])
        self.store_stack(f'{self.copy}/acme-cache/data', '../acme-cache/data')
        missing = self.stacks_by_id()['acme-store']['missing']
        self.assertIn(f'mounts ../acme-cache/data at /var/lib/data, outside {COPY_STORE}', missing[0])

    def test_a_data_folder_of_the_checkout_that_leaves_it_is_refused(self):
        os.makedirs(os.path.join(self.root, 'outside'))
        self.checkout('acme-store')
        os.symlink(os.path.join(self.root, 'outside'), os.path.join(self.stacks, 'acme-store', 'data'))
        self.store_stack(f'{self.copy}/acme-store/data', './data')
        self.assertIn('mounts ./data at /var/lib/data, outside', self.stacks_by_id()['acme-store']['missing'][0])

    def test_no_data_folder_made_without_the_link_to_it(self):
        folder = self.store_stack(f'{self.copy}/acme-store/data', './data')
        os.remove(os.path.join(folder, 'data'))
        os.makedirs(os.path.join(folder, 'data'))
        with mock.patch.object(ds, 'run_live', return_value=0):
            code, out, _ = self.quiet(md.cmd_up, self.root, ['acme-store', 'Bad_Id'])
        self.assertEqual(code, 2)
        self.assertNotIn('made:', out)
        self.assertFalse(os.path.lexists(os.path.join(self.stacks, 'acme-store', 'data')))

    def test_a_data_folder_that_cannot_be_made(self):
        with mock.patch.object(md.os, 'makedirs', side_effect=OSError(13, 'Permission denied')):
            code, _, err = self.quiet(md.main, [self.root, 'up', 'acme-cache'])
        self.assertEqual(code, 1)
        self.assertIn('error: custom/my-dockers/acme-cache/data could not be made: Permission denied', err)
        self.assertEqual(self.points, [])

    def test_a_stack_not_on_main_yet(self):
        self.checkout('acme-new')
        stack = self.stacks_by_id()['acme-new']
        self.assertEqual(stack['missing'], [md.NOT_ON_MAIN])
        self.assertFalse(self.fake.called('my-dockers-acme-new'))
        code, out, _ = self.quiet(md.cmd_up, self.root, ['acme-new', 'acme-cache'])
        self.assertEqual(code, 1)
        self.assertIn('refused: acme-new: not on main of custom/ yet: commit it and /promote main custom', out)
        self.assertFalse(self.fake.called(r'-p my-dockers-acme-new .* up '))
        self.assertFalse(os.path.lexists(os.path.join(self.stacks, 'acme-new', 'data')))

    def test_a_stack_not_on_main_still_stops(self):
        self.checkout('acme-new')
        self.fake.containers = [container('n1', 'my-dockers-acme-new', 'app')]
        self.assertEqual(self.stacks_by_id()['acme-new']['state'], 'up')
        with mock.patch.object(ds, 'run_live', side_effect=lambda args, root: self.fake(args).returncode):
            code, _, _ = self.quiet(md.cmd_down, self.root, ['acme-new'])
        self.assertEqual(code, 0)
        self.assertTrue(self.fake.called(f'-f {self.stacks}/acme-new/compose.yaml stop$'))

    def test_no_copy_of_main(self):
        os.rename(os.path.join(self.root, '.work'), os.path.join(self.root, '.work.off'))
        code, out, _ = self.quiet(md.cmd_list, self.root, True)
        listed = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual(listed['stacks'][0]['missing'], [md.NO_COPY])
        self.assertIn('bash scripts/aiwp-cmds.sh custom-main', md.NO_COPY)
        self.assertFalse(self.fake.called('^docker compose'))


class CheckTests(MyDockerTestCase):
    """BR-5 of product-urgent-fixes: check judges the stack folders of a clone of custom/ as they are, for the gate:
    the variables against the .env.example, docker compose config with it, and the refusals of up."""

    def setUp(self):
        super().setUp()
        self.clone = os.path.join(self.root, '.work', 'clones', 'w', 'custom')

    def stack(self, stack, compose=None, example=None):
        """Writes a stack folder of the clone (its compose.yaml, and its .env.example when given); returns it."""
        folder = os.path.join(self.clone, 'my-dockers', stack)
        os.makedirs(folder, exist_ok=True)
        text = compose if compose is not None else f'name: my-dockers-{stack}\nservices:\n  db:\n    image: acme/db:1\n'
        Path(folder, 'compose.yaml').write_text(text, encoding='utf-8')
        if example is not None:
            Path(folder, '.env.example').write_text(example, encoding='utf-8')
        return folder

    def bound(self, stack, source, written):
        """Writes a stack whose one service binds source (written as given) and declares it to the fake docker."""
        folder = self.stack(stack)
        mount, mount_written = bind(source.format(folder=folder), '/var/lib/db', written=written)
        self.fake.add(
            stack, {'db': {'image': 'acme/db:1', 'volumes': [mount]}}, '', {'db': {'volumes': [mount_written]}}
        )
        return folder

    def check(self, *stacks):
        """Runs check on the clone; returns (exit code, stdout, stderr)."""
        return self.quiet(md.main, [self.root, 'check', self.clone, *stacks])

    def test_a_stack_that_holds(self):
        folder = self.bound('acme-db', '{folder}/config/db.conf', './config/db.conf')
        code, out, err = self.check('acme-db')
        self.assertEqual((code, out, err), (0, 'ok: acme-db\n', ''))
        compose = f'{folder}/compose.yaml'
        self.assertTrue(self.fake.called(f'^docker compose -p my-dockers-acme-db -f {compose} config --format json$'))
        self.assertFalse(self.fake.called('--env-file'))
        self.assertFalse(self.fake.called('custom-main'))

    def test_the_env_example_is_read_and_holds_every_variable(self):
        compose = (
            'name: my-dockers-acme-db\nservices:\n  db:\n    image: acme/db:${DB_TAG:-16}\n'
            '    environment:\n      PASSWORD: ${DB_PASSWORD:?set it}\n      USER: $DB_USER\n      COST: $$5\n'
            '      PLUS: ${DB_PLUS:+on}  # ${IN_A_COMMENT}\n# $ALSO_A_COMMENT\n'
        )
        folder = self.stack('acme-db', compose, '# the variables\nDB_PASSWORD=\nDB_USER=\n')
        self.fake.add('acme-db', {'db': {'image': 'acme/db:16'}})
        code, out, _ = self.check('acme-db')
        self.assertEqual((code, out), (0, 'ok: acme-db\n'))
        self.assertTrue(self.fake.called(f'-p my-dockers-acme-db --env-file {folder}/.env.example -f {folder}/'))
        self.assertEqual(md.needed_variables(f'{folder}/compose.yaml'), ['DB_PASSWORD', 'DB_USER'])

    def test_variables_with_no_env_example_fail_naming_them(self):
        self.stack('acme-db', 'name: my-dockers-acme-db\nservices:\n  db:\n    image: acme/db:${DB_TAG}\n')
        self.fake.add(
            'acme-db',
            {'db': {'image': 'acme/db:'}},
            'services:\n  db:\n    x-run-tools:\n      requires:\n        - DB_KEY\n',
        )
        code, out, _ = self.check('acme-db')
        self.assertEqual(code, 1)
        self.assertEqual(
            out,
            'failed: acme-db: no .env.example, and compose.yaml reads DB_KEY, DB_TAG: list them in '
            '.work/clones/w/custom/my-dockers/acme-db/.env.example, with no real value\n',
        )

    def test_a_variable_missing_from_the_env_example(self):
        self.stack('acme-db', 'name: my-dockers-acme-db\nservices:\n  db:\n    image: acme/db:${DB_TAG}\n', 'X=1\n')
        self.fake.add('acme-db', {'db': {'image': 'acme/db:'}})
        code, out, _ = self.check('acme-db')
        self.assertEqual(code, 1)
        self.assertIn(
            'failed: acme-db: not in .work/clones/w/custom/my-dockers/acme-db/.env.example: DB_TAG, read', out
        )

    def test_an_absolute_bind_fails_and_the_other_stack_holds(self):
        self.bound('acme-db', '/srv/acme', '/srv/acme')
        self.bound('acme-mq', '{folder}', '.')
        code, out, _ = self.check('acme-db', 'acme-mq', 'acme-db')
        self.assertEqual(code, 1)
        lines = out.splitlines()
        self.assertEqual(len(lines), 2)
        self.assertTrue(
            lines[0].startswith(
                'failed: acme-db: bind mount refused: service db mounts /srv/acme at /var/lib/db, an absolute path'
            ),
            lines[0],
        )
        self.assertEqual(lines[1], 'ok: acme-mq')

    def test_a_path_outside_the_stack_folder_fails(self):
        self.bound('acme-db', '{folder}/../shared', '../shared')
        code, out, _ = self.check('acme-db')
        self.assertEqual(code, 1)
        self.assertIn('mounts ../shared at /var/lib/db, outside .work/clones/w/custom/my-dockers/acme-db', out)

    def test_another_name_fails(self):
        self.stack('acme-db', 'name: acme-db\nservices: {}\n')
        self.fake.add('acme-db', {})
        code, out, _ = self.check('acme-db')
        self.assertEqual(code, 1)
        self.assertIn('failed: acme-db: name: acme-db in compose.yaml, expected name: my-dockers-acme-db', out)

    def test_ac4_the_old_name_fails_and_the_new_one_holds(self):
        """AC-4: my-dockers/redis/compose.yaml with name: my-docker-redis fails naming name: my-dockers-redis; with
        name: my-dockers-redis, ok: redis."""
        self.stack('redis', 'name: my-docker-redis\nservices: {}\n')
        self.fake.add('redis', {})
        code, out, _ = self.check('redis')
        self.assertEqual(code, 1)
        self.assertIn('failed: redis: name: my-docker-redis in compose.yaml, expected name: my-dockers-redis', out)
        self.stack('redis', 'name: my-dockers-redis\nservices: {}\n')
        self.assertEqual(self.check('redis'), (0, 'ok: redis\n', ''))

    def test_a_compose_error_a_folder_with_no_compose_and_no_stack_name(self):
        self.stack('acme-db', 'name: my-dockers-acme-db\nservices:\n  db:\n    image: acme/db:${DB_TAG}\n')
        os.makedirs(os.path.join(self.clone, 'my-dockers', 'acme-empty'))
        code, out, _ = self.check('acme-db', 'acme-empty', 'Acme_Bad')
        self.assertEqual(code, 1)
        lines = out.splitlines()
        self.assertTrue(lines[0].startswith('failed: acme-db: no .env.example, and compose.yaml reads DB_TAG'))
        self.assertEqual(lines[1], 'failed: acme-db: compose error: no such file')
        self.assertEqual(lines[2], 'failed: acme-empty: no compose.yaml in .work/clones/w/custom/my-dockers/acme-empty')
        self.assertEqual(lines[3], f'failed: Acme_Bad: {md.NOT_A_STACK}')
        self.assertFalse(self.fake.called('Acme_Bad'))

    def test_without_docker_it_judges_nothing(self):
        self.docker = False
        self.bound('acme-db', '/srv/acme', '/srv/acme')
        self.assertEqual(self.check('acme-db'), (0, 'skip: docker not found\n', ''))
        self.assertEqual(self.fake.calls, [])

    def test_usage(self):
        for args in ([], [self.clone], [os.path.join(self.root, 'missing'), 'acme-db']):
            os.makedirs(self.clone, exist_ok=True)
            code, out, err = self.quiet(md.main, [self.root, 'check', *args])
            self.assertEqual((code, out), (2, ''))
            self.assertIn('error: usage: check <custom-folder> <stack>...', err)
        self.assertEqual(self.fake.calls, [])


class LegacyFolderTests(MyDockerTestCase):
    """my-dockers-folder BR-3 and BR-4: the old home custom/my-docker/ is never read from the checkout; a copy of a main
    with only my-docker/ runs its stacks from there as my-dockers-<stack>; a stack whose data is still under the old
    name is refused naming aiwp docker-fix, the other stacks start; list and status name the old folder."""

    def legacy_copy(self, stack):
        """Leaves the copy of main with only the old folder, my-docker/<stack>/ holding name: my-docker-<stack> and the
        link data main-copy now gives it (to custom/my-dockers/<stack>/data); returns that folder."""
        shutil.rmtree(self.copy)
        folder = os.path.join(self.root, '.work', 'custom-main', 'my-docker', stack)
        os.makedirs(folder)
        Path(folder, 'compose.yaml').write_text(f'name: my-docker-{stack}\n', encoding='utf-8')
        os.symlink(f'../../../../custom/my-dockers/{stack}/data', os.path.join(folder, 'data'))
        self.fake.add(stack, {'cache': {'image': 'acme/cache:7'}})
        return folder

    def old(self, stack, *entries):
        """Writes the old folder of a stack in the checkout, custom/my-docker/<stack>/, with the entries named (.env, a
        file; data, a folder); returns it."""
        folder = os.path.join(self.root, 'custom', 'my-docker', stack)
        os.makedirs(folder, exist_ok=True)
        for entry in entries:
            if entry == 'data':
                os.makedirs(os.path.join(folder, 'data'), exist_ok=True)
            else:
                Path(folder, entry).write_text('KEY=old\n', encoding='utf-8')
        return folder

    def up(self, *ids):
        """Runs up with the stacks named; returns (exit code, output, the compose up calls)."""
        started = []
        with mock.patch.object(ds, 'run_live', side_effect=lambda args, root: started.append(args) or 0):
            code, out, _ = self.quiet(md.cmd_up, self.root, list(ids))
        return code, out, started

    def test_ac5_a_legacy_copy_runs_as_the_new_project_with_the_checkout_env(self):
        """AC-5: a copy holding only my-docker/redis/ (name: my-docker-redis) and the checkout's
        custom/my-dockers/redis/.env: compose runs -p my-dockers-redis, that .env and the copy's compose file."""
        copy = self.legacy_copy('redis')
        env = os.path.join(self.checkout('redis', compose=False), '.env')
        Path(env).write_text('KEY=new\n', encoding='utf-8')
        self.assertEqual(self.stacks_by_id()['redis']['missing'], [])
        code, out, started = self.up('redis')
        self.assertEqual(code, 0, out)
        compose = os.path.join(copy, 'compose.yaml')
        self.assertEqual(
            started[0][:8], ['docker', 'compose', '-p', 'my-dockers-redis', '--env-file', env, '-f', compose]
        )
        self.assertIn('made: custom/my-dockers/redis/data', out)

    def test_the_old_name_is_accepted_only_in_a_legacy_copy(self):
        """BR-3: name: my-docker-<stack> passes in my-docker/ of the copy only; in my-dockers/ it is refused."""
        self.legacy_copy('redis')
        self.assertEqual(self.stacks_by_id()['redis']['missing'], [])
        shutil.rmtree(os.path.join(self.root, '.work', 'custom-main'))
        folder = self.folder('redis')
        Path(folder, 'compose.yaml').write_text('name: my-docker-redis\n', encoding='utf-8')
        missing = self.stacks_by_id()['redis']['missing']
        self.assertIn('name: my-docker-redis in compose.yaml, expected name: my-dockers-redis', missing[0])

    def test_a_copy_with_my_dockers_is_read_only_from_there(self):
        """BR-3: a copy holding my-dockers/ and my-docker/ reads my-dockers/ only."""
        legacy = os.path.join(self.root, '.work', 'custom-main', 'my-docker', 'acme-old')
        os.makedirs(legacy)
        Path(legacy, 'compose.yaml').write_text('name: my-docker-acme-old\n', encoding='utf-8')
        self.assertEqual(list(self.stacks_by_id()), ['acme-cache'])

    def test_the_checkout_is_never_read_from_the_old_folder(self):
        """BR-3: a stack only in custom/my-docker/ is not a stack; its .env is never passed."""
        self.old('acme-old', '.env')
        Path(self.root, 'custom', 'my-docker', 'acme-old', 'compose.yaml').write_text(
            'services: {}\n', encoding='utf-8'
        )
        self.old('acme-cache', '.env')
        Path(self.stacks, 'acme-cache', '.env').write_text('KEY=new\n', encoding='utf-8')
        self.assertEqual(list(self.stacks_by_id()), ['acme-cache'])
        self.assertFalse(self.fake.called('custom/my-docker/'))

    def test_ac6_a_volume_of_the_old_project_refuses_only_that_stack(self):
        """AC-6: my-docker-postgres_pgdata with no my-dockers-postgres_pgdata refuses postgres naming aiwp docker-fix;
        redis starts; the exit is 1."""
        self.folder('postgres')
        self.fake.add('postgres', {'db': {'image': 'postgres:16'}})
        self.folder('redis')
        self.fake.add('redis', {'cache': {'image': 'redis:7'}})
        self.fake.volumes = ['my-docker-postgres_pgdata', 'my-docker-redisx_data', 'billing-api_pgdata']
        code, out, started = self.up('postgres', 'redis')
        self.assertEqual(code, 1)
        self.assertIn(
            'refused: postgres: its data is still in my-docker-postgres_pgdata of the old project my-docker-postgres: '
            'run aiwp docker-fix',
            out,
        )
        self.assertEqual([call[3] for call in started], ['my-dockers-redis'])

    def test_a_volume_carried_to_the_new_project_lets_the_stack_start(self):
        """BR-4: both the old and the new volume (aiwp docker-fix keeps the old one): the stack starts."""
        self.folder('postgres')
        self.fake.add('postgres', {'db': {'image': 'postgres:16'}})
        self.fake.volumes = ['my-docker-postgres_pgdata', 'my-dockers-postgres_pgdata']
        code, out, started = self.up('postgres')
        self.assertEqual((code, [call[3] for call in started]), (0, ['my-dockers-postgres']), out)

    def test_ac6_an_env_of_the_old_folder_refuses_the_stack(self):
        """AC-6: custom/my-docker/redis/.env with no custom/my-dockers/redis/.env refuses redis the same way."""
        self.folder('redis')
        self.fake.add('redis', {'cache': {'image': 'redis:7'}})
        self.old('redis', '.env')
        code, out, started = self.up('redis', 'acme-cache')
        self.assertEqual(code, 1)
        self.assertIn(
            'refused: redis: .env of custom/my-docker/redis not in custom/my-dockers/redis: run aiwp docker-fix', out
        )
        self.assertEqual([call[3] for call in started], ['my-dockers-acme-cache'])
        Path(self.stacks, 'redis', '.env').write_text('KEY=new\n', encoding='utf-8')
        self.assertEqual(self.stacks_by_id()['redis']['missing'], [])

    def test_data_of_the_old_folder_refuses_and_no_new_data_folder_is_made(self):
        """BR-4: custom/my-docker/<stack>/data with none in custom/my-dockers/: refused, and up never makes the empty
        new data folder the copy's link points to."""
        self.legacy_copy('redis')
        self.old('redis', 'data')
        code, out, started = self.up('redis')
        self.assertEqual((code, started), (1, []))
        self.assertIn('refused: redis: data of custom/my-docker/redis not in custom/my-dockers/redis', out)
        self.assertNotIn('made:', out)
        self.assertFalse(os.path.lexists(os.path.join(self.stacks, 'redis', 'data')))

    def test_volumes_that_cannot_be_listed_refuse_the_stack(self):
        """BR-4: docker volume ls failing: the stack is refused, its old volumes unchecked."""
        self.fake.fail[r'^docker volume ls'] = (1, 'cannot connect')
        missing = self.stacks_by_id()['acme-cache']['missing']
        self.assertEqual(
            missing,
            ['docker volume ls failed: the volumes of the old project my-docker-acme-cache could not be checked'],
        )

    def test_list_and_status_name_the_old_folder_while_it_exists(self):
        """BR-4: list --json gives the attention line, status prints it under the table; none once it is gone."""
        code, out, _ = self.quiet(md.cmd_list, self.root, True)
        self.assertEqual((code, json.loads(out)['attention']), (0, ''))
        self.old('postgres')
        note = (
            'attention: custom/my-docker/ is the old home of the stacks and is not read: aiwp docker-fix moves them '
            'to custom/my-dockers/'
        )
        self.assertEqual(json.loads(self.quiet(md.cmd_list, self.root, True)[1])['attention'], note)
        code, out, _ = self.quiet(md.main, [self.root, 'status'])
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines()[-1], note)


class LegacyCommandTests(MyDockerTestCase):
    """my-dockers-folder BR-5: legacy, what aiwp docker-fix records the move of, read only and with no docker call."""

    def old_stack(self, stack, compose=True):
        """Writes custom/my-docker/<stack>/, with a compose.yaml when asked."""
        folder = os.path.join(self.root, 'custom', 'my-docker', stack)
        os.makedirs(folder)
        if compose:
            Path(folder, 'compose.yaml').write_text(f'name: my-docker-{stack}\n', encoding='utf-8')

    def test_the_stacks_of_the_old_folder(self):
        """The folder line, then one line per folder holding a compose.yaml, sorted; a folder with none is no stack."""
        self.old_stack('redis')
        self.old_stack('postgres')
        self.old_stack('notes', compose=False)
        code, out, _ = self.quiet(md.main, [self.root, 'legacy'])
        self.assertEqual(code, 0)
        self.assertEqual(
            out.splitlines(),
            [
                'folder\tcustom/my-docker\tcustom/my-dockers',
                'stack\tpostgres\tmy-docker-postgres\tmy-dockers-postgres',
                'stack\tredis\tmy-docker-redis\tmy-dockers-redis',
            ],
        )
        self.assertEqual(self.fake.calls, [])

    def test_an_old_folder_with_no_stack(self):
        os.makedirs(os.path.join(self.root, 'custom', 'my-docker'))
        code, out, _ = self.quiet(md.main, [self.root, 'legacy'])
        self.assertEqual((code, out), (0, 'folder\tcustom/my-docker\tcustom/my-dockers\n'))

    def test_refusals(self):
        """No old folder: nothing to fix; a link, a file or a stack name with a tab: refused; an argument: usage."""
        code, _, err = self.quiet(md.main, [self.root, 'legacy'])
        self.assertEqual(code, 1)
        self.assertIn(
            'nothing to fix: no custom/my-docker/ in this workspace; the stacks live in custom/my-dockers/', err
        )
        Path(self.root, 'custom', 'my-docker').write_text('', encoding='utf-8')
        code, _, err = self.quiet(md.main, [self.root, 'legacy'])
        self.assertEqual(code, 1)
        self.assertIn('custom/my-docker is a link or not a folder', err)
        os.remove(os.path.join(self.root, 'custom', 'my-docker'))
        os.symlink(self.stacks, os.path.join(self.root, 'custom', 'my-docker'))
        self.assertEqual(self.quiet(md.main, [self.root, 'legacy'])[0], 1)
        os.remove(os.path.join(self.root, 'custom', 'my-docker'))
        self.old_stack('odd\tname')
        code, _, err = self.quiet(md.main, [self.root, 'legacy'])
        self.assertEqual(code, 1)
        self.assertIn("has a tab or a line break in its name: 'odd\\tname'", err)
        code, _, err = self.quiet(md.main, [self.root, 'legacy', 'extra'])
        self.assertEqual(code, 2)
        self.assertIn('usage: legacy', err)


class MainTests(MyDockerTestCase):
    def test_usage_and_unknown_command(self):
        code, _, err = self.quiet(md.main, [self.root])
        self.assertEqual(code, 2)
        self.assertIn('usage: my-docker.py', err)
        code, _, err = self.quiet(md.main, [self.root, 'start'])
        self.assertEqual(code, 2)
        self.assertIn('error: unknown command start', err)

    def test_commands(self):
        code, out, _ = self.quiet(md.main, [self.root, 'list', '--json'])
        self.assertEqual((code, json.loads(out)['folder']), (0, 'custom/my-dockers'))
        self.assertIn('| Stack |', self.quiet(md.main, [self.root, 'list'])[1])
        self.assertEqual(self.quiet(md.main, [self.root, 'status'])[0], 0)
        with mock.patch.object(ds, 'run_live', return_value=0):
            self.assertEqual(self.quiet(md.main, [self.root, 'up', 'acme-cache'])[0], 0)
            self.assertEqual(self.quiet(md.main, [self.root, 'down', 'acme-cache'])[0], 0)

    def test_a_refusal_exits_1(self):
        os.environ[ds.CUSTOM_DIR_VAR] = os.path.join(self.root, 'missing')
        code, _, err = self.quiet(md.main, [self.root, 'status'])
        self.assertEqual(code, 1)
        self.assertIn('is not a folder', err)


if __name__ == '__main__':
    unittest.main()
