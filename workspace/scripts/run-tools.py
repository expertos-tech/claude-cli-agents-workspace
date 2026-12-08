"""Lists, starts and stops the workspace's local tools: the work behind scripts/run-tools.sh and /run-tools.

The container tools come from the include list of tools/compose.yaml, one compose project (the group), with the title,
description, URL and required variables of each in the x-run-tools block of its main service. The container consoles
are machine services, declared here, and only the one of this machine shows. Everything goes through the docker,
systemctl, launchctl and make commands on PATH, so the tests replace them with fakes. Nothing is written in the
workspace core: builds go to the outputs each tool's git ignores. Starting a container tool is a publication to Docker:
the network check of docker-network.py (next to this file) runs first, and while it fails nothing starts (exit 3).
"""

import importlib.util
import json
import os
import re
import sys
import time

# The logic /my-docker shares, in docker_stacks.py next to this file: reading a compose file and its x-run-tools block,
# the missing configuration and busy port checks, the network guard, the rollback tags and the stop.
_SPEC = importlib.util.spec_from_file_location(
    'docker_stacks', os.path.join(os.path.dirname(os.path.realpath(__file__)), 'docker_stacks.py')
)
DS = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(DS)
Refused, run, run_live, first_line, say = DS.Refused, DS.run, DS.run_live, DS.first_line, DS.say

GROUP_FILE = 'tools/compose.yaml'
MACHINE_WAIT_SECONDS = 15
DOCKER_CE_UNIT = 'container-console-docker-ce.service'
COLIMA_LABEL = 'io.github.expertos-tech.claude-cli-agents-workspace.container-console-colima'
MACHINE_TOOLS = [
    {
        'id': 'container-console-docker-ce',
        'title': 'Container console (docker-ce)',
        'description': 'Browser console to watch docker-ce and manage containers, Compose and Kubernetes',
        'url': 'http://127.0.0.1:27850/',
        'port': 27850,
        'os': 'Linux',
    },
    {
        'id': 'container-console-colima',
        'title': 'Container console (Colima)',
        'description': 'Browser console to control Colima and manage containers, Compose and Kubernetes',
        'url': 'http://127.0.0.1:17850/',
        'port': 17850,
        'os': 'Darwin',
    },
]
OVERRIDE_FILE = 'tmp/run-tools/custom-dir.compose.yaml'
INCLUDE_LINE = re.compile(r"""^\s*-\s*(?:path:\s*)?["']?([a-z0-9][a-z0-9-]*)/compose\.ya?ml["']?\s*$""")
NAME_LINE = re.compile(r"""^name:\s*["']?([a-z0-9][a-z0-9_-]*)["']?\s*$""")


def group_layout(root):
    """Returns (group project name, tool ids) read from tools/compose.yaml."""
    path = os.path.join(root, GROUP_FILE)
    try:
        with open(path, encoding='utf-8') as handle:
            lines = handle.read().splitlines()
    except OSError as error:
        raise Refused(f'cannot read {GROUP_FILE}: {error.strerror}') from error
    name, ids = '', []
    for line in lines:
        found = NAME_LINE.match(line)
        if found and not name:
            name = found.group(1)
        found = INCLUDE_LINE.match(line)
        if found:
            ids.append(found.group(1))
    if not name:
        raise Refused(f'{GROUP_FILE} has no name: line')
    return name, ids


def shown_custom(root, *parts):
    """Returns a path of the configuration as the person reads it: custom/... of the root, else absolute."""
    path = os.path.join(DS.custom_dir(root), *parts)
    return os.path.relpath(path, root) if path.startswith(root + os.sep) else path


def moved_source(root, source):
    """Returns where a bind source under custom/ of the root is read from (AIWP_CUSTOM_DIR); other paths unchanged."""
    own = os.path.join(root, 'custom')
    source = os.path.normpath(source)
    if source == own or source.startswith(own + os.sep):
        return os.path.normpath(os.path.join(DS.custom_dir(root), os.path.relpath(source, own)))
    return source


def env_args(root, ids):
    """Returns the --env-file arguments of every included tool that has an env file in the configuration folder."""
    args = []
    for tool_id in ids:
        path = os.path.join(DS.custom_dir(root), 'env', f'{tool_id}.env')
        if os.path.isfile(path):
            args += ['--env-file', path]
    return args


def compose_tool(root, group, ids, tool_id):
    """Reads one tool's compose file alone and returns its model, with what keeps it from starting."""
    rel = f'tools/{tool_id}/compose.yaml'
    tool = {
        'id': tool_id,
        'kind': 'compose',
        'title': tool_id,
        'description': '',
        'url': '',
        'requires': [],
        'old_project': '',
        'services': [],
        'networks': [],
        'volumes': [],
        'missing': [],
    }
    base = ['docker', 'compose', *env_args(root, ids), '-f', rel, 'config']
    config, blocks, error = DS.load_compose(root, base)
    if config is None:
        tool['missing'].append(f'compose error: {error}')
        return tool
    DS.describe(tool, config, blocks)
    tool['old_project'] = config.get('name', '')
    for name, service in config.get('services', {}).items():
        tool['services'].append(DS.service_model(name, service, group, lambda source: moved_source(root, source)))
    old = tool['old_project']
    for key, network in (config.get('networks') or {}).items():
        if network.get('external'):
            continue
        real = network.get('name') or f'{old}_{key}'
        tool['networks'].append({'key': key, 'name': real, 'fixed': real != f'{old}_{key}'})
    for key, volume in (config.get('volumes') or {}).items():
        if volume.get('external'):
            continue
        real = volume.get('name') or f'{old}_{key}'
        if real == f'{old}_{key}':
            tool['volumes'].append({'key': key, 'old': real, 'new': f'{group}_{key}'})
    check_configuration(root, ids, tool)
    return tool


def check_configuration(root, ids, tool):
    """Adds to the tool's missing list each file and required variable its configuration lacks."""
    tool['missing'] += DS.missing_files(root, tool['services'], f'README of tools/{tool["id"]}')
    if tool['requires']:
        values = {}
        for tool_id in ids:
            values.update(DS.read_env_file(os.path.join(DS.custom_dir(root), 'env', f'{tool_id}.env')))
        values.update(os.environ)
        env_file = os.path.join(DS.custom_dir(root), 'env', f'{tool["id"]}.env')
        hint = '' if os.path.isfile(env_file) else f'; create it with /local-env tools/{tool["id"]}'
        tool['missing'] += DS.missing_variables(
            tool['requires'], values, shown_custom(root, 'env', f'{tool["id"]}.env'), hint
        )


def add_runtime(tool, group, running):
    """Adds the state of a compose tool (up, stopped), its old project when it runs there, and busy ports."""
    names = {service['name'] for service in tool['services']}
    projects = {group, tool['old_project']}
    mine = [item for item in running if item['service'] in names and item['project'] in projects]
    tool['containers'] = mine
    up = [item for item in mine if item['running']]
    tool['state'] = 'up' if up and all(any(i['service'] == n for i in up) for n in names) else 'stopped'
    if any(item['project'] != group for item in mine if item['running']) or (
        not up and any(item['project'] != group for item in mine)
    ):
        tool['project'] = tool['old_project']
    else:
        tool['project'] = group
    owned = {port for item in mine if item['running'] for port in item['ports']}
    tool['missing'] += DS.busy_ports(tool['services'], owned, running)


def uname(root):
    """Returns the kernel name (Linux, Darwin...)."""
    code, out, _ = run(['uname', '-s'], root)
    return out.strip() if code == 0 else ''


def docker_ce(root):
    """Tells whether this machine runs Docker Engine - Community (docker-ce)."""
    code, out, _ = run(['docker', 'version', '--format', '{{.Server.Platform.Name}}'], root, timeout=10)
    if code == 0 and 'Docker Engine - Community' in out:
        return True
    code, out, _ = run(['dpkg-query', '-W', '-f=${Status}', 'docker-ce'], root)
    if code == 0 and 'install ok installed' in out:
        return True
    code, _, _ = run(['rpm', '-q', 'docker-ce'], root)
    return code == 0


def machine_tools(root):
    """Returns the console of this machine: docker-ce on Linux and WSL with Docker Engine, Colima on macOS."""
    system = uname(root)
    shown = []
    for spec in MACHINE_TOOLS:
        if spec['os'] != system:
            continue
        if spec['id'] == 'container-console-docker-ce' and not docker_ce(root):
            continue
        if spec['id'] == 'container-console-colima' and not DS.has_command('colima'):
            continue
        tool = {key: spec[key] for key in ('id', 'title', 'description', 'url', 'port')}
        tool.update({'kind': 'machine', 'missing': [], 'project': ''})
        if machine_active(root, spec['id']):
            tool['state'] = 'up'
        elif os.path.isfile(machine_unit(spec['id'])):
            tool['state'] = 'stopped'
        else:
            tool['state'] = 'not installed'
            needs = [name for name in ('make', 'go', 'npm') if not DS.has_command(name)]
            if needs:
                tool['missing'].append(f'to install it: {", ".join(needs)} on PATH (README of tools/{spec["id"]})')
        shown.append(tool)
    return shown


def machine_unit(tool_id):
    """Returns the path of the service file the console's installer writes."""
    home = os.path.expanduser('~')
    if tool_id == 'container-console-docker-ce':
        config = os.environ.get('XDG_CONFIG_HOME') or os.path.join(home, '.config')
        return os.path.join(config, 'systemd', 'user', DOCKER_CE_UNIT)
    return os.path.join(home, 'Library', 'LaunchAgents', f'{COLIMA_LABEL}.plist')


def machine_active(root, tool_id):
    """Tells whether the service of a console runs, as systemd or launchd reports it."""
    if tool_id == 'container-console-docker-ce':
        code, out, _ = run(['systemctl', '--user', 'is-active', DOCKER_CE_UNIT], root)
        return code == 0 and out.strip() == 'active'
    code, out, _ = run(['launchctl', 'print', f'gui/{os.getuid()}/{COLIMA_LABEL}'], root)
    return code == 0 and 'state = running' in out


def model(root):
    """Returns (group, include ids, tools of this machine) with their state and what is missing."""
    group, ids = group_layout(root)
    tools = []
    docker_ok = DS.has_command('docker')
    running = DS.containers(root) if docker_ok else []
    for tool_id in ids:
        if not docker_ok:
            tools.append(
                {
                    'id': tool_id,
                    'kind': 'compose',
                    'title': tool_id,
                    'description': '',
                    'url': '',
                    'services': [],
                    'state': 'stopped',
                    'project': group,
                    'missing': ['docker not found'],
                    'containers': [],
                }
            )
            continue
        tool = compose_tool(root, group, ids, tool_id)
        add_runtime(tool, group, running)
        add_old_volumes(root, tool, group)
        tools.append(tool)
    tools += machine_tools(root)
    return group, ids, tools


def add_old_volumes(root, tool, group):
    """Adds the volumes of the tool's old project still on disk once the tool is in the group. Next to the group's
    volume, an old one is data the group does not use, which the person keeps or deletes (old_volumes). Without the
    group's volume it is the only copy of the data, never offered for deletion: the next up copies it
    (unmoved_volumes)."""
    tool['old_volumes'], tool['unmoved_volumes'] = [], []
    if tool['project'] != group:
        return
    for volume in tool['volumes']:
        if run(['docker', 'volume', 'inspect', volume['old']], root)[0] != 0:
            continue
        if run(['docker', 'volume', 'inspect', volume['new']], root)[0] == 0:
            tool['old_volumes'].append(volume['old'])
        else:
            tool['unmoved_volumes'].append(volume['old'])


def public(tool):
    """Returns the fields of a tool that list --json prints."""
    ports = {p['port'] for s in tool.get('services', []) for p in s['ports']}
    if 'port' in tool:
        ports.add(tool['port'])
    return {
        'id': tool['id'],
        'title': tool['title'],
        'description': tool.get('description', ''),
        'url': tool.get('url', ''),
        'kind': tool['kind'],
        'state': tool['state'],
        'project': tool.get('project', ''),
        'ports': sorted(ports),
        'missing': tool['missing'],
        'old_volumes': tool.get('old_volumes', []),
        'unmoved_volumes': tool.get('unmoved_volumes', []),
    }


def cmd_list(root, as_json):
    """Prints the tools of this machine, as JSON or as a table."""
    group, _, tools = model(root)
    if as_json:
        print(json.dumps({'group': group, 'tools': [public(tool) for tool in tools]}, indent=2))
        return 0
    print_table(tools, group)
    return 0


def print_table(tools, group):
    """Prints tool, kind, state, URL and notes as a Markdown table."""
    print('| Tool | Kind | State | URL | Notes |')
    print('| --- | --- | --- | --- | --- |')
    for tool in tools:
        notes = list(tool['missing'])
        if tool.get('project') and tool['project'] != group and tool['kind'] == 'compose':
            notes.insert(0, f'runs in the old project {tool["project"]}; up moves it to {group}')
        notes += [f'old volume kept: {name}' for name in tool.get('old_volumes', [])]
        notes += [f'volume {name} not moved yet: up copies it' for name in tool.get('unmoved_volumes', [])]
        print(f'| {tool["id"]} | {tool["kind"]} | {tool["state"]} | {tool.get("url", "")} | {"; ".join(notes)} |')


def pick(tools, ids):
    """Returns the tools named, in order; exits 2 on a name this machine does not list."""
    by_id = {tool['id']: tool for tool in tools}
    unknown = [tool_id for tool_id in ids if tool_id not in by_id]
    if unknown:
        known = ', '.join(by_id) or 'none'
        print(f'error: not a tool of this machine: {", ".join(unknown)} (tools: {known})', file=sys.stderr)
        sys.exit(2)
    return [by_id[tool_id] for tool_id in dict.fromkeys(ids)]


def network_users(root, network):
    """Returns (exists, compose project label, {container id: name}) of a Docker network."""
    code, out, _ = run(['docker', 'network', 'inspect', network], root)
    if code != 0:
        return False, '', {}
    data = json.loads(out)
    item = data[0] if isinstance(data, list) and data else {}
    users = {cid: (info or {}).get('Name', cid[:12]) for cid, info in (item.get('Containers') or {}).items()}
    return True, (item.get('Labels') or {}).get(DS.PROJECT_LABEL, ''), users


def check_move(root, tool, group):
    """Refuses to move a tool, before anything changes, when one of its fixed networks belongs to another project or
    another stack still uses it (Compose refuses a network created by another project), or when a named volume exists
    under both names (the group would start on its own volume and leave the old data behind)."""
    own = {c['id'] for c in tool['containers'] if c['project'] != group}
    if own:
        for volume in tool['volumes']:
            if run(['docker', 'volume', 'inspect', volume['old']], root)[0] == 0 and (
                run(['docker', 'volume', 'inspect', volume['new']], root)[0] == 0
            ):
                raise Refused(
                    f'both {volume["old"]} (where {tool["old_project"]} keeps its data) and {volume["new"]} (the '
                    f"group's) exist, so moving would leave that data behind; check both, delete the one you do not "
                    f'want (docker volume rm, with confirmation), then run again'
                )
    for network in tool['networks']:
        if not network['fixed']:
            continue
        exists, project, users = network_users(root, network['name'])
        if not exists or project == group:
            continue
        if project != tool['old_project']:
            raise Refused(
                f'network {network["name"]} belongs to project {project or "none"}, not to {group}; '
                f'remove it (docker network rm {network["name"]}) once nothing uses it, then run again'
            )
        others = sorted(name for cid, name in users.items() if cid not in own)
        if others:
            raise Refused(
                f'network {network["name"]} is also used by {", ".join(others)}; stop those stacks (docker compose '
                f'down in their folders), then run again: the tool moves to {group}, and they attach again at their '
                f'next up'
            )


def copy_image(tool, volume, old):
    """Returns the image that copies a volume with its cp: the one of the service that mounts the volume (it writes
    there, so it has a shell), from its old container when there is one; never another service's image, which may
    have no cp at all (a distroless one)."""
    service = next((s for s in tool['services'] if volume['key'] in s['named_volumes']), None)
    if service is None:
        raise Refused(f'no service of {tool["id"]} mounts the volume {volume["key"]}')
    image = next((c['image_id'] for c in old if c['service'] == service['name'] and c['image_id']), '')
    return image or service['image']


def move_tool(root, tool, group):
    """Brings a tool from its old compose project into the group: stops its old containers, copies each named volume
    to the group's name (the old one is kept), removes the old containers and the old project's networks. Does nothing
    for a tool already in the group. Returns (old volume, note) for each old volume left next to the group's."""
    old = [c for c in tool['containers'] if c['project'] != group]
    running = [c['id'] for c in old if c['running']]
    if old:
        say(f'moving {tool["id"]} from project {tool["old_project"]} to {group}')
    if running:
        grace = max((s['grace'] for s in tool['services']), default=10)
        run(['docker', 'stop', '-t', str(grace), *running], root, check=True, timeout=grace + 60)
    kept = []
    for volume in tool['volumes']:
        if run(['docker', 'volume', 'inspect', volume['old']], root)[0] != 0:
            continue
        if run(['docker', 'volume', 'inspect', volume['new']], root)[0] == 0:
            # check_move refused this when the old project still runs; here the group already had its own volume
            kept.append((volume['old'], f'not copied: the group already has {volume["new"]}; check both'))
            continue
        created = False
        try:
            run(
                [
                    'docker',
                    'volume',
                    'create',
                    '--label',
                    f'{DS.PROJECT_LABEL}={group}',
                    '--label',
                    f'{DS.VOLUME_LABEL}={volume["key"]}',
                    volume['new'],
                ],
                root,
                check=True,
            )
            created = True
            run(
                [
                    'docker',
                    'run',
                    '--rm',
                    '--network',
                    'none',
                    '--entrypoint',
                    'cp',
                    '-v',
                    f'{volume["old"]}:/from:ro',
                    '-v',
                    f'{volume["new"]}:/to',
                    copy_image(tool, volume, old),
                    '-a',
                    '/from/.',
                    '/to/',
                ],
                root,
                check=True,
                timeout=1800,
            )
        except Refused as error:
            if created:
                run(['docker', 'volume', 'rm', volume['new']], root)
            if running:
                run(['docker', 'start', *running], root)
            raise Refused(
                f'copying {volume["old"]} failed, so {tool["id"]} stays in {tool["old_project"]}: {error}'
            ) from error
        say(f'copied: {volume["old"]} -> {volume["new"]}')
        kept.append((volume['old'], 'its data is in the group now'))
    own = {c['id'] for c in old}
    if old:
        run(['docker', 'rm', *[c['id'] for c in old]], root, check=True)
    for network in tool['networks']:
        exists, project, users = network_users(root, network['name'])
        if exists and project == tool['old_project'] and project != group and not set(users) - own:
            code, _, err = run(['docker', 'network', 'rm', network['name']], root)
            if code != 0:
                say(f'attention: network {network["name"]} kept: {first_line(err)}')
    return kept


def start_machine(root, tool):
    """Starts a console service, installing it first when it is missing; waits until its port answers."""
    tool_dir = f'tools/{tool["id"]}'
    if tool['state'] == 'up':
        return
    if tool['state'] == 'not installed':
        if tool['missing']:
            raise Refused('; '.join(tool['missing']))
        say(f'installing {tool["id"]}: make -C {tool_dir} install')
        if run_live(['make', '-C', tool_dir, 'install'], root) != 0:
            raise Refused(f'make -C {tool_dir} install failed (README of {tool_dir})')
    elif tool['id'] == 'container-console-docker-ce':
        run(['systemctl', '--user', 'start', DOCKER_CE_UNIT], root, check=True)
    else:
        uid = str(os.getuid())
        run(['launchctl', 'bootstrap', f'gui/{uid}', machine_unit(tool['id'])], root)
        run(['launchctl', 'kickstart', f'gui/{uid}/{COLIMA_LABEL}'], root, check=True)
    deadline = time.monotonic() + MACHINE_WAIT_SECONDS
    while time.monotonic() < deadline:
        if machine_active(root, tool['id']):
            return
        time.sleep(0.5)
    raise Refused(f'{tool["id"]} did not start within {MACHINE_WAIT_SECONDS} s (README of tools/{tool["id"]})')


def stop_machine(root, tool):
    """Stops a console service; an installation stays as it is."""
    if tool['state'] == 'not installed':
        return
    if tool['id'] == 'container-console-docker-ce':
        run(['systemctl', '--user', 'stop', DOCKER_CE_UNIT], root, check=True)
    else:
        run(['launchctl', 'bootout', f'gui/{os.getuid()}/{COLIMA_LABEL}'], root)


def custom_override(root, tools):
    """Writes tmp/run-tools/custom-dir.compose.yaml when AIWP_CUSTOM_DIR moves a bind of the tools, and returns its -f
    arguments (compose merges a service's volumes by target); nothing to move: no file, no argument."""
    lines = []
    for tool in tools:
        for service in tool['services']:
            if not service.get('moved_binds'):
                continue
            lines += [f'  {json.dumps(service["name"])}:', '    volumes:']
            for bind in service['moved_binds']:
                lines += [
                    '      - type: bind',
                    f'        source: {json.dumps(bind["source"])}',
                    f'        target: {json.dumps(bind["target"])}',
                ]
                if bind['read_only']:
                    lines.append('        read_only: true')
    if not lines:
        return []
    path = os.path.join(root, OVERRIDE_FILE)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as handle:
        handle.write(f'# Written by run-tools.py: the configuration binds read from {DS.CUSTOM_DIR_VAR}.\nservices:\n')
        handle.write('\n'.join(lines) + '\n')
    return ['-f', OVERRIDE_FILE]


def cmd_up(root, ids):
    """Starts the tools named: refuses each one that lacks configuration or a port, tags the rollback, moves a tool
    from its old project, builds and starts the rest of the group, then prints the table of what was asked. A
    container tool among them runs the network check first: while it fails, nothing starts (exit 3)."""
    group, include, tools = model(root)
    chosen = pick(tools, ids)
    if any(tool['kind'] == 'compose' for tool in chosen):
        code, text = DS.network_guard(root, 'tools')
        if text:
            say(text)
        if code == DS.BLOCKED:
            say('blocked: no tool started (the Docker network check fails)')
            return DS.BLOCKED
        if code != 0:
            say(f'error: the Docker network check could not run (exit {code}): no tool started')
            return 1
    failed = False
    compose, kept = [], []
    for tool in chosen:
        if tool['kind'] == 'compose' and tool['missing']:
            for reason in tool['missing']:
                say(f'refused: {tool["id"]}: {reason}')
            failed = True
            continue
        if tool['kind'] == 'compose':
            try:
                check_move(root, tool, group)
            except Refused as error:
                say(f'refused: {tool["id"]}: {error}')
                failed = True
                continue
            compose.append(tool)
    if compose:
        stamp = time.strftime('%Y%m%d-%H%M%S')
        ready = []
        for tool in compose:
            try:
                DS.tag_rollback(root, tool, group, stamp)
                kept += move_tool(root, tool, group)
                ready.append(tool)
            except Refused as error:
                say(f'refused: {tool["id"]}: {error}')
                failed = True
        services = [s['name'] for tool in ready for s in tool['services']]
        if services:
            args = [
                'docker',
                'compose',
                *env_args(root, include),
                '-f',
                GROUP_FILE,
                *custom_override(root, ready),
                'up',
                '-d',
                '--build',
                '--wait',
                '--wait-timeout',
                str(DS.WAIT_SECONDS),
                *services,
            ]
            say(f'starting: {", ".join(tool["id"] for tool in ready)} in {group}')
            if run_live(args, root) != 0:
                failed = True
                say(
                    'error: docker compose up failed; the images before this run are <name>:rollback-latest, and a '
                    "tool's own file still starts it alone: docker compose -f tools/<tool>/compose.yaml up -d"
                )
    for tool in chosen:
        if tool['kind'] != 'machine':
            continue
        try:
            start_machine(root, tool)
        except Refused as error:
            say(f'refused: {tool["id"]}: {error}')
            failed = True
    for name, note in kept:
        say(f'old volume kept: {name} ({note}; delete it only after checking, with confirmation)')
    _, _, after = model(root)
    wanted = [tool for tool in after if tool['id'] in dict.fromkeys(ids)]
    print_table(wanted, group)
    return 1 if failed else 0


def cmd_down(root, ids):
    """Stops the tools named, in the group or in their old project; never removes a container, volume or image."""
    group, include, tools = model(root)
    chosen = pick(tools, ids)
    failed = False
    services = []
    for tool in chosen:
        if tool['kind'] == 'machine':
            try:
                stop_machine(root, tool)
                say(f'stopped: {tool["id"]}')
            except Refused as error:
                say(f'error: {tool["id"]}: {error}')
                failed = True
            continue
        old = [c['id'] for c in tool.get('containers', []) if c['project'] != group and c['running']]
        if old:
            code, _, err = run(['docker', 'stop', *old], root)
            if code != 0:
                say(f'error: {tool["id"]}: {first_line(err)}')
                failed = True
        services += [s['name'] for s in tool.get('services', [])]
        say(f'stopping: {tool["id"]}')
    if services:
        if DS.compose_stop(root, ['docker', 'compose', *env_args(root, include), '-f', GROUP_FILE], services) != 0:
            failed = True
    return 1 if failed else 0


def main(argv):
    """Entry point: run-tools.py <root> list [--json] | status | up <id>... | down <id>..."""
    if len(argv) < 2:
        print('usage: run-tools.py <root> <command> [args]', file=sys.stderr)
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
    except Refused as error:
        print(f'error: {error}', file=sys.stderr)
        return 1
    print(f'error: unknown command {command}', file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
