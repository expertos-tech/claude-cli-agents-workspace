"""The logic /run-tools and /my-docker share: reading a compose file and its x-run-tools block, the missing
configuration and busy port checks, the Docker network guard (box C), the rollback tags of the images and a stop that
removes nothing.

run-tools.py and my-docker.py, next to this file, load it as a module (python3 -I keeps this folder off sys.path).
Every command goes through subprocess.run with the docker command on PATH, so the tests replace them with fakes.
"""

import json
import os
import re
import shutil
import socket
import subprocess
import sys

PROJECT_LABEL = 'com.docker.compose.project'
SERVICE_LABEL = 'com.docker.compose.service'
VOLUME_LABEL = 'com.docker.compose.volume'
WAIT_SECONDS = 300
KEEP_ROLLBACK_TAGS = 3
CUSTOM_DIR_VAR = 'AIWP_CUSTOM_DIR'
NETWORK_CHECK = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'docker-network.py')
BLOCKED = 3
# The top name: line of a compose file, its project name.
NAME_LINE = re.compile(r"""^name:\s*["']?([a-z0-9][a-z0-9_-]*)["']?\s*$""")


class Refused(Exception):
    """A tool or stack that cannot start or stop now, with the message for the person."""


def run(args, root, check=False, timeout=None):
    """Runs a command in the workspace root and returns (exit code, stdout, stderr); 127 when it is not on PATH."""
    try:
        done = subprocess.run(args, cwd=root, capture_output=True, text=True, timeout=timeout, check=False)
    except FileNotFoundError:
        return 127, '', f'{args[0]} not found'
    except subprocess.TimeoutExpired:
        return 124, '', f'{args[0]} timed out'
    if check and done.returncode != 0:
        raise Refused(f'{" ".join(args[:3])} failed: {first_line(done.stderr or done.stdout)}')
    return done.returncode, done.stdout, done.stderr


def run_live(args, root):
    """Runs a command in the workspace root with its output on this terminal; returns its exit code."""
    try:
        return subprocess.run(args, cwd=root, check=False).returncode
    except FileNotFoundError:
        return 127


def first_line(text):
    """Returns the first non-empty line of a text, or an empty string."""
    for line in (text or '').splitlines():
        if line.strip():
            return line.strip()
    return ''


def say(text):
    """Prints a line of progress at once."""
    print(text, flush=True)


def has_command(name):
    """Tells whether a command is on PATH."""
    return shutil.which(name) is not None


def read_env_file(path):
    """Reads KEY=VALUE lines of an env file, without comments; never prints a value."""
    values = {}
    try:
        with open(path, encoding='utf-8') as handle:
            lines = handle.read().splitlines()
    except OSError:
        return values
    for line in lines:
        line = line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, value = line.split('=', 1)
        key = key.strip().removeprefix('export ').strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in '"\'':
            value = value[1:-1]
        values[key] = value
    return values


def custom_dir(root):
    """Returns the custom layer the configuration comes from: AIWP_CUSTOM_DIR (the custom/ of another workspace, for
    the maintenance of the product, which has none) when set, else custom/ of the root."""
    value = os.environ.get(CUSTOM_DIR_VAR, '')
    if not value:
        return os.path.join(root, 'custom')
    if not os.path.isdir(value):
        raise Refused(f'{CUSTOM_DIR_VAR} is not a folder: {value}')
    return os.path.realpath(value)


def unquote(value):
    """Returns the text of a scalar of the YAML that docker compose config prints."""
    value = value.strip()
    if value.startswith('"'):
        try:
            return json.loads(value)
        except ValueError:
            return value.strip('"')
    if value.startswith("'") and value.endswith("'") and len(value) >= 2:
        return value[1:-1].replace("''", "'")
    return value


def extensions(yaml_text):
    """Returns {service: x-run-tools block} from the normalized YAML of docker compose config.

    Its JSON output drops the extensions of a service, so the block is read from the YAML, whose layout is fixed:
    services at two spaces, their keys at four, the keys of the block at six and list items at eight.
    """
    blocks, service, block, key, in_services = {}, None, None, None, False
    for line in yaml_text.splitlines():
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip(' '))
        if indent == 0:
            in_services = line.rstrip() == 'services:'
            service = block = None
            continue
        if not in_services:
            continue
        if indent == 2:
            service, block = line.strip().rstrip(':'), None
        elif indent == 4:
            block = {} if line.strip() == 'x-run-tools:' else None
            if block is not None:
                blocks[service] = block
        elif block is not None and indent == 6:
            name, _, value = line.strip().partition(':')
            key = name.strip()
            block[key] = unquote(value) if value.strip() else []
        elif block is not None and indent >= 8 and line.strip().startswith('- ') and isinstance(block.get(key), list):
            block[key].append(unquote(line.strip()[2:]))
    return blocks


def load_compose(root, base):
    """Runs `<base> --format json` and `<base>` (docker compose ... config) and returns (config, x-run-tools blocks,
    error): config is None, with the first line of the error, when compose cannot read the file."""
    code, out, err = run([*base, '--format', 'json'], root)
    if code != 0:
        return None, {}, first_line(err or out)
    config = json.loads(out)
    code, yaml_text, _ = run(base, root)
    return config, (extensions(yaml_text) if code == 0 else {}), ''


def describe(item, config, blocks):
    """Sets title, description and URL of an item from the x-run-tools block of its main service (the first service
    that has one), and its requires list; what the block lacks is left as it was."""
    main = next((name for name in config.get('services', {}) if name in blocks), None)
    if not main:
        return
    info = blocks[main]
    for key in ('title', 'description', 'url'):
        if isinstance(info.get(key), str) and info[key]:
            item[key] = info[key]
    item['requires'] = [entry for entry in info.get('requires') or [] if isinstance(entry, str)]


def grace_seconds(value):
    """Converts a compose duration such as 45s or 1m30s to whole seconds; 10 when it has none."""
    if not value:
        return 10
    total = 0.0
    for amount, unit in re.findall(r'([0-9.]+)(ms|h|m|s)', str(value)):
        total += float(amount) * {'h': 3600, 'm': 60, 's': 1, 'ms': 0.001}[unit]
    return max(1, int(total))


def image_name(ref):
    """Returns the repository part of an image reference: no digest and no tag (a registry port is kept)."""
    ref = ref.split('@', 1)[0]
    slash, colon = ref.rfind('/'), ref.rfind(':')
    return ref[:colon] if colon > slash else ref


def service_model(name, service, project, map_source=None):
    """Returns the model of one service of a normalized compose config: its image (<project>-<name> when it only
    builds), published ports, the bind sources that must exist, its named volumes, the grace period of its stop, and
    the binds map_source moves to another folder (moved_binds)."""
    ports = []
    for port in service.get('ports') or []:
        if port.get('published'):
            ports.append({'host_ip': port.get('host_ip') or '', 'port': int(str(port['published']).split('-')[0])})
    needed, named, moved = [], [], []
    for mount in service.get('volumes') or []:
        source = mount.get('source', '')
        if mount.get('type') == 'bind' and source and map_source and map_source(source) != os.path.normpath(source):
            source = map_source(source)
            moved.append(
                {'source': source, 'target': mount.get('target', ''), 'read_only': bool(mount.get('read_only'))}
            )
        if mount.get('type') == 'bind' and not (mount.get('bind') or {}).get('create_host_path'):
            needed.append(source)
        elif mount.get('type') == 'volume' and mount.get('source'):
            named.append(mount['source'])
    return {
        'name': name,
        'image': service.get('image') or f'{project}-{name}',
        'build': 'build' in service,
        'ports': ports,
        'needed_files': needed,
        'named_volumes': named,
        'moved_binds': moved,
        'grace': grace_seconds(service.get('stop_grace_period')),
    }


def missing_files(root, services, readme):
    """Returns a 'configuration missing' line for each bind source a service needs that does not exist."""
    missing = []
    for service in services:
        for source in service['needed_files']:
            if source and not os.path.exists(source):
                shown = os.path.relpath(source, root) if source.startswith(root + os.sep) else source
                missing.append(f'configuration missing: {shown} ({readme})')
    return missing


def missing_variables(requires, values, env_shown, hint):
    """Returns a 'configuration missing' line for each required variable with no value; hint follows each line."""
    return [f'configuration missing: {name} in {env_shown}{hint}' for name in requires if not values.get(name)]


def containers(root):
    """Returns the inspect data of every container that carries a compose project label."""
    code, out, _ = run(['docker', 'ps', '-aq', '--filter', f'label={PROJECT_LABEL}'], root)
    ids = out.split() if code == 0 else []
    if not ids:
        return []
    code, out, _ = run(['docker', 'inspect', *ids], root)
    if code != 0:
        return []
    found = []
    for item in json.loads(out):
        labels = (item.get('Config') or {}).get('Labels') or {}
        ports = set()
        for bindings in ((item.get('NetworkSettings') or {}).get('Ports') or {}).values():
            for binding in bindings or []:
                if str(binding.get('HostPort', '')).isdigit():
                    ports.add(int(binding['HostPort']))
        found.append(
            {
                'id': item.get('Id', ''),
                'name': (item.get('Name') or '').lstrip('/'),
                'project': labels.get(PROJECT_LABEL, ''),
                'service': labels.get(SERVICE_LABEL, ''),
                'running': bool((item.get('State') or {}).get('Running')),
                'image_id': item.get('Image', ''),
                'ports': ports,
            }
        )
    return found


def port_open(port, host=''):
    """Tells whether something accepts connections on a local port."""
    target = host if host not in ('', '0.0.0.0', '::') else '127.0.0.1'
    try:
        with socket.create_connection((target, port), timeout=0.5):
            return True
    except OSError:
        return False


def busy_ports(services, owned, running):
    """Returns a 'port N busy' line for each published port of the services that another container or process holds;
    the ports in owned (the item's own running containers) never count."""
    busy = []
    for service in services:
        for port in service['ports']:
            number = port['port']
            if number in owned:
                continue
            other = next((item for item in running if item['running'] and number in item['ports']), None)
            if other:
                busy.append(f'port {number} busy: container {other["name"]}')
            elif port_open(number, port['host_ip']):
                busy.append(f'port {number} busy: another process')
    return busy


def tag_rollback(root, item, project, stamp):
    """Tags the current image of each service of an item as <name>:rollback-latest and rollback-<stamp>: the image of
    its container in the project first, then of any of its containers, then the local image; a first build says so."""
    for service in item['services']:
        name = image_name(service['image'])
        image_id = next(
            (c['image_id'] for c in item['containers'] if c['service'] == service['name'] and c['project'] == project),
            '',
        ) or next((c['image_id'] for c in item['containers'] if c['service'] == service['name']), '')
        if not image_id:
            code, out, _ = run(['docker', 'image', 'inspect', '--format', '{{.Id}}', service['image']], root)
            image_id = out.strip() if code == 0 else ''
        if not image_id:
            say(f'first build of {service["image"]}: no checkpoint yet')
            continue
        run(['docker', 'tag', image_id, f'{name}:rollback-latest'], root, check=True)
        run(['docker', 'tag', image_id, f'{name}:rollback-{stamp}'], root, check=True)
        say(f'rollback: {name}:rollback-latest ({image_id[:19]})')
        prune_rollback(root, name)


def prune_rollback(root, name):
    """Keeps the newest rollback-<stamp> tags of an image name; removes only the tag, never an image in use."""
    code, out, _ = run(['docker', 'image', 'ls', '--format', '{{.Tag}}', name], root)
    if code != 0:
        return
    stamped = sorted((t for t in out.split() if re.fullmatch(r'rollback-[0-9]{8}-[0-9]{6}', t)), reverse=True)
    for tag in stamped[KEEP_ROLLBACK_TAGS:]:
        code, _, _ = run(['docker', 'image', 'rm', f'{name}:{tag}'], root)
        say(f'untagged: {name}:{tag}' if code == 0 else f'attention: kept {name}:{tag} (in use)')


def network_guard(root, point):
    """Runs the Docker network check of a publication (docker-network.py guard --point <point>); returns (its exit
    code, what it printed): 0 go on, 3 blocked with box C, anything else the check could not run."""
    env = {**os.environ, 'CLAUDE_PROJECT_DIR': root}
    args = [sys.executable, '-I', NETWORK_CHECK, 'guard', '--point', point]
    try:
        done = subprocess.run(args, cwd=root, env=env, capture_output=True, text=True, check=False)
    except OSError as error:
        return 127, str(error)
    return done.returncode, (done.stdout + done.stderr).rstrip()


def compose_stop(root, compose_args, services=()):
    """Runs `<compose_args> stop [service...]` (docker compose with its project, env and files): containers stop,
    nothing is removed, never a container, a volume or an image. Returns its exit code."""
    return run_live([*compose_args, 'stop', *services], root)
