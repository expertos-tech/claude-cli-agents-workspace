"""Lists, starts and stops the person's general containers: the work behind scripts/my-docker.sh and /my-docker.

A stack is a folder of the custom layer, custom/my-docker/<stack>/ (AIWP_CUSTOM_DIR names another custom layer, as in
/run-tools), with its compose.yaml, run as the compose project my-docker-<stack>, and its filled .env in the same
folder. Title, description and URL come from the x-run-tools block of its main service, else the folder name. The
logic it shares with /run-tools (compose reading, missing configuration, busy port, the Docker network guard, the
rollback tags, a stop that removes nothing) is docker_stacks.py, next to this file. Before up, a stack whose bind mount
is written absolute or resolves outside its folder is refused, and the other stacks still start. Everything goes
through the docker command on PATH, so the tests replace it with a fake.
"""

import importlib.util
import json
import os
import re
import sys
import time

_SPEC = importlib.util.spec_from_file_location(
    'docker_stacks', os.path.join(os.path.dirname(os.path.realpath(__file__)), 'docker_stacks.py')
)
DS = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(DS)

STACKS = 'my-docker'
PROJECT_PREFIX = 'my-docker-'
COMPOSE_FILE = 'compose.yaml'
ENV_FILE = '.env'
STACK_ID = re.compile(r'^[a-z0-9]+(-[a-z0-9]+)*$')


def stacks_dir(root):
    """Returns the folder of the stacks: my-docker/ of the custom layer."""
    return os.path.join(DS.custom_dir(root), STACKS)


def shown(root, path):
    """Returns a path as the person reads it: relative to the workspace root when under it, else absolute."""
    return os.path.relpath(path, root) if path.startswith(root + os.sep) else path


def stack_ids(root):
    """Returns the names of the folders of custom/my-docker/ that hold a compose.yaml, sorted."""
    folder = stacks_dir(root)
    try:
        names = os.listdir(folder)
    except OSError:
        return []
    return sorted(name for name in names if os.path.isfile(os.path.join(folder, name, COMPOSE_FILE)))


def compose_args(root, stack_id):
    """Returns docker compose with the stack's project, its .env when the file exists, and its compose file."""
    folder = os.path.join(stacks_dir(root), stack_id)
    env = os.path.join(folder, ENV_FILE)
    env_args = ['--env-file', env] if os.path.isfile(env) else []
    return [
        'docker',
        'compose',
        '-p',
        f'{PROJECT_PREFIX}{stack_id}',
        *env_args,
        '-f',
        os.path.join(folder, COMPOSE_FILE),
    ]


def inside(path, folder):
    """Tells whether a path, its links resolved, is the folder or under it."""
    path, folder = os.path.realpath(path), os.path.realpath(folder)
    return path == folder or path.startswith(folder + os.sep)


def bind_refusals(root, folder, config, raw):
    """Returns the reason of each bind mount of a stack that breaks its rule: one written as an absolute path, or one
    whose source, resolved (.., ~, ${VAR}, a link), falls outside the stack's folder. raw is the config printed with
    --no-path-resolution --no-interpolate, the paths as written (None: only the resolved check runs); its mounts are
    matched to the resolved ones by their target, unique within a service, so an order compose may change never
    pairs a mount with another one's source."""
    refusals = []
    for name, service in (config.get('services') or {}).items():
        written_mounts = (((raw or {}).get('services') or {}).get(name) or {}).get('volumes') or []
        written_by_target = {m.get('target'): m.get('source', '') for m in written_mounts if isinstance(m, dict)}
        for mount in service.get('volumes') or []:
            if mount.get('type') != 'bind':
                continue
            source = os.path.join(folder, mount.get('source', ''))
            written = written_by_target.get(mount.get('target'), '')
            if written.startswith('/'):
                why = 'an absolute path'
            elif not inside(source, folder):
                why = f'outside {shown(root, folder)}'
            else:
                continue
            refusals.append(
                f'bind mount refused: service {name} mounts {written or source} at {mount.get("target", "")}, '
                f'{why}; keep the data in a named volume, or mount a path inside the stack folder written relative '
                f'(README of {shown(root, stacks_dir(root))})'
            )
    return refusals


def name_refusal(path, project):
    """Returns why the top name: line of a stack's compose file breaks its rule (a name other than its project,
    my-docker-<stack>), or None: the name matches, or there is none (the -p of every command gives the project)."""
    try:
        with open(path, encoding='utf-8') as handle:
            lines = handle.read().splitlines()
    except OSError:
        return None
    for line in lines:
        found = DS.NAME_LINE.match(line)
        if found:
            if found.group(1) == project:
                return None
            return (
                f'name: {found.group(1)} in {COMPOSE_FILE}, expected name: {project}, so the stack is the same '
                'compose project however it starts'
            )
    return None


def read_stack(root, stack_id):
    """Reads one stack's compose file and returns its model, with what keeps it from starting."""
    folder = os.path.join(stacks_dir(root), stack_id)
    project = f'{PROJECT_PREFIX}{stack_id}'
    stack = {
        'id': stack_id,
        'title': stack_id,
        'description': '',
        'url': '',
        'requires': [],
        'project': project,
        'folder': shown(root, folder),
        'services': [],
        'containers': [],
        'state': 'stopped',
        'missing': [],
    }
    if not STACK_ID.match(stack_id):
        stack['missing'].append('not a stack name: lowercase letters, digits and hyphens only')
        return stack
    base = [*compose_args(root, stack_id), 'config']
    config, blocks, error = DS.load_compose(root, base)
    if config is None:
        stack['missing'].append(f'compose error: {error}')
        return stack
    DS.describe(stack, config, blocks)
    wrong_name = name_refusal(os.path.join(folder, COMPOSE_FILE), project)
    if wrong_name:
        stack['missing'].append(wrong_name)
    for name, service in (config.get('services') or {}).items():
        stack['services'].append(DS.service_model(name, service, project))
    code, out, _ = DS.run([*base, '--format', 'json', '--no-path-resolution', '--no-interpolate'], root)
    stack['missing'] += bind_refusals(root, folder, config, json.loads(out) if code == 0 else None)
    stack['missing'] += DS.missing_files(root, stack['services'], f'README of {shown(root, stacks_dir(root))}')
    env = os.path.join(folder, ENV_FILE)
    values = {**DS.read_env_file(env), **os.environ}
    hint = '' if os.path.isfile(env) else f'; create it with /local-env {shown(root, folder)}'
    stack['missing'] += DS.missing_variables(stack['requires'], values, shown(root, env), hint)
    return stack


def add_runtime(stack, running):
    """Adds the state of a stack (up when every service runs in its project) and the ports others hold."""
    names = {service['name'] for service in stack['services']}
    mine = [item for item in running if item['project'] == stack['project']]
    stack['containers'] = mine
    up = [item for item in mine if item['running']]
    stack['state'] = 'up' if up and all(any(i['service'] == n for i in up) for n in names) else 'stopped'
    owned = {port for item in up for port in item['ports']}
    stack['missing'] += DS.busy_ports(stack['services'], owned, running)


def model(root):
    """Returns the stacks of custom/my-docker/ with their state and what keeps each from starting."""
    docker_ok = DS.has_command('docker')
    running = DS.containers(root) if docker_ok else []
    stacks = []
    for stack_id in stack_ids(root):
        if not docker_ok:
            stacks.append(
                {
                    'id': stack_id,
                    'title': stack_id,
                    'description': '',
                    'url': '',
                    'project': f'{PROJECT_PREFIX}{stack_id}',
                    'services': [],
                    'containers': [],
                    'state': 'stopped',
                    'missing': ['docker not found'],
                }
            )
            continue
        stack = read_stack(root, stack_id)
        add_runtime(stack, running)
        stacks.append(stack)
    return stacks


def public(stack):
    """Returns the fields of a stack that list --json prints."""
    return {
        'id': stack['id'],
        'title': stack['title'],
        'description': stack.get('description', ''),
        'url': stack.get('url', ''),
        'project': stack['project'],
        'state': stack['state'],
        'ports': sorted({p['port'] for s in stack.get('services', []) for p in s['ports']}),
        'missing': stack['missing'],
    }


def print_table(stacks):
    """Prints stack, state, URL and notes as a Markdown table."""
    print('| Stack | State | URL | Notes |')
    print('| --- | --- | --- | --- |')
    for stack in stacks:
        print(f'| {stack["id"]} | {stack["state"]} | {stack.get("url", "")} | {"; ".join(stack["missing"])} |')


def cmd_list(root, as_json):
    """Prints the stacks, as JSON (with the folder they live in) or as a table."""
    stacks = model(root)
    if as_json:
        print(json.dumps({'folder': shown(root, stacks_dir(root)), 'stacks': [public(s) for s in stacks]}, indent=2))
    else:
        print_table(stacks)
    return 0


def pick(stacks, ids):
    """Returns the stacks named, in order, or None after naming on stderr the ones custom/my-docker/ does not hold."""
    by_id = {stack['id']: stack for stack in stacks}
    unknown = [stack_id for stack_id in ids if stack_id not in by_id]
    if unknown:
        known = ', '.join(by_id) or 'none'
        print(f'error: not a stack of custom/my-docker/: {", ".join(unknown)} (stacks: {known})', file=sys.stderr)
        return None
    return [by_id[stack_id] for stack_id in dict.fromkeys(ids)]


def cmd_up(root, ids):
    """Starts the stacks named, each in its own project: the network check first (exit 3 blocks them all), then each
    stack refused with its reasons or tagged for rollback and started; the others go on. Ends with their table."""
    chosen = pick(model(root), ids)
    if chosen is None:
        return 2
    code, text = DS.network_guard(root, 'tools')
    if text:
        DS.say(text)
    if code == DS.BLOCKED:
        DS.say('blocked: no stack started (the Docker network check fails)')
        return DS.BLOCKED
    if code != 0:
        DS.say(f'error: the Docker network check could not run (exit {code}): no stack started')
        return 1
    failed = False
    stamp = time.strftime('%Y%m%d-%H%M%S')
    for stack in chosen:
        if stack['missing']:
            for reason in stack['missing']:
                DS.say(f'refused: {stack["id"]}: {reason}')
            failed = True
            continue
        try:
            DS.tag_rollback(root, stack, stack['project'], stamp)
        except DS.Refused as error:
            DS.say(f'refused: {stack["id"]}: {error}')
            failed = True
            continue
        DS.say(f'starting: {stack["id"]} in {stack["project"]}')
        args = [
            *compose_args(root, stack['id']),
            'up',
            '-d',
            '--build',
            '--wait',
            '--wait-timeout',
            str(DS.WAIT_SECONDS),
        ]
        if DS.run_live(args, root) != 0:
            failed = True
            DS.say(
                f'error: {stack["id"]}: docker compose up failed; the images before this run are <name>:rollback-latest'
            )
    wanted = dict.fromkeys(ids)
    print_table([stack for stack in model(root) if stack['id'] in wanted])
    return 1 if failed else 0


def cmd_down(root, ids):
    """Stops the stacks named (docker compose stop of each project); never removes a container, volume or image."""
    chosen = pick(model(root), ids)
    if chosen is None:
        return 2
    failed = False
    for stack in chosen:
        DS.say(f'stopping: {stack["id"]}')
        if DS.compose_stop(root, compose_args(root, stack['id'])) != 0:
            DS.say(f'error: {stack["id"]}: docker compose stop failed')
            failed = True
    return 1 if failed else 0


def main(argv):
    """Entry point: my-docker.py <root> list [--json] | status | up <stack>... | down <stack>..."""
    if len(argv) < 2:
        print('usage: my-docker.py <root> <command> [args]', file=sys.stderr)
        return 2
    root, command, rest = os.path.realpath(argv[0]), argv[1], argv[2:]
    try:
        if command == 'list':
            return cmd_list(root, rest == ['--json'])
        if command == 'status':
            return cmd_list(root, False)
        if command == 'up':
            return cmd_up(root, rest)
        if command == 'down':
            return cmd_down(root, rest)
    except DS.Refused as error:
        print(f'error: {error}', file=sys.stderr)
        return 1
    print(f'error: unknown command {command}', file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
