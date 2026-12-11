"""Lists, starts and stops the person's general containers: the work behind scripts/my-docker.sh and /my-docker.

A stack is a folder of the custom layer, custom/my-dockers/<stack>/ (AIWP_CUSTOM_DIR names another custom layer, as in
/run-tools), with its compose.yaml, run as the compose project my-dockers-<stack>. It starts from the read-only copy of
main of custom/, .work/custom-main/my-dockers/<stack>/ beside the custom layer (bash scripts/aiwp-cmds.sh custom-main):
its compose file, build contexts and versioned files come from there, so a stack never runs what was not promoted.
What is local to it stays in the checkout of custom/: its filled .env (--env-file) and its data folder,
custom/my-dockers/<stack>/data/, which the copy's link data reaches and up makes when missing; the copy is never
written. A stack of the checkout not in the copy is listed and refused until it is promoted (/promote main custom).

The legacy home, custom/my-docker/ (singular, before aiwp docker-fix moves it): the checkout is never read there. A copy
of a main that has no my-dockers/ yet but has my-docker/ runs its stacks from .work/custom-main/my-docker/<stack>/,
always as the project my-dockers-<stack>, accepting name: my-docker-<stack> there only. A stack whose data is still
under the old name (a volume my-docker-<stack>_<volume> with no my-dockers-<stack>_<volume>, or a .env or data of
custom/my-docker/<stack>/ missing from custom/my-dockers/<stack>/) is refused naming aiwp docker-fix, and list and
status name the legacy folder while it exists.
Title, description and URL come from the x-run-tools block of its main service, else the folder name. The logic it
shares with /run-tools (compose reading, missing configuration, busy port, the Docker network guard, the rollback
tags, a stop that removes nothing) is docker_stacks.py, next to this file. Before up, a stack whose bind mount, named
volume bound to a device, or secret or config file is written absolute or resolves outside its folder of the copy
(its data folder of the checkout aside) is refused, and the other stacks still start. Everything goes through the
docker command on PATH, so the tests replace it with a fake.

check <custom-folder> <stack>... judges the stack folders of a custom layer as they are, a clone of custom/ too (the
gate of a clone of custom/, scripts/aiwp-gate.sh, runs it on the stacks a branch changes): each variable its
compose.yaml reads with no default, and each one its x-run-tools block requires, listed in its .env.example (a stack
that reads variables with no .env.example fails, naming them); docker compose -p my-dockers-<stack> --env-file
<stack>/.env.example -f <stack>/compose.yaml config (the .env.example only when present); then the refusals of up,
judged against that folder: a host path written absolute or resolving outside it, a name: other than
my-dockers-<stack>. The stacks are those of my-dockers/ of that folder. One line per stack, ok: <stack>, or
failed: <stack>: <reason> per reason; exit 0 every stack holds, 1 one fails, 2 a usage error. With no docker on PATH
it prints skip: docker not found and exits 0, judging nothing.

legacy prints, read only and with no docker call, what aiwp docker-fix (scripts/docker-fix.sh) records the move of:
"folder<TAB>custom/my-docker<TAB>custom/my-dockers", then
"stack<TAB><stack><TAB>my-docker-<stack><TAB>my-dockers-<stack>" per folder of the legacy folder holding a
compose.yaml; exit 1 with no legacy folder (nothing to fix) or one that is a link or not a folder.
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

STACKS = 'my-dockers'
PROJECT_PREFIX = 'my-dockers-'
# The legacy home of the stacks, before the plural: read only in a copy of a main that has no my-dockers/ yet, and
# judged only so a stack never starts on new empty data while its own is still under the old name.
LEGACY_STACKS = 'my-docker'
LEGACY_PREFIX = 'my-docker-'
DOCKER_FIX = 'aiwp docker-fix'
COMPOSE_FILE = 'compose.yaml'
ENV_FILE = '.env'
DATA = 'data'
EXAMPLE_FILE = '.env.example'
STACK_ID = re.compile(r'^[a-z0-9]+(-[a-z0-9]+)*$')
NOT_A_STACK = 'not a stack name: lowercase letters, digits and hyphens only'
# A variable compose interpolates: $$ (an escaped $), ${NAME<modifier>} or $NAME.
VARIABLE = re.compile(r'\$(?:\$|\{([A-Za-z_][A-Za-z0-9_]*)([^}]*)\}|([A-Za-z_][A-Za-z0-9_]*))')
# A YAML comment: a whole line, or what follows a # after a space.
COMMENT = re.compile(r'(^|\s)#.*$')
# The read-only copy of main of custom/, beside the custom layer (scripts/custom-repos.sh main-copy).
COPY = os.path.join('.work', 'custom-main')
NOT_ON_MAIN = 'not on main of custom/ yet: commit it and /promote main custom'
NO_COPY = 'no read-only copy of main of custom/: bash scripts/aiwp-cmds.sh custom-main'


def stacks_dir(root):
    """Returns the folder of the stacks in the checkout: my-dockers/ of the custom layer."""
    return os.path.join(DS.custom_dir(root), STACKS)


def legacy_dir(root):
    """Returns the legacy home of the stacks in the checkout, my-docker/ of the custom layer, never read as stacks."""
    return os.path.join(DS.custom_dir(root), LEGACY_STACKS)


def copy_dir(root):
    """Returns the read-only copy of main of the custom layer: .work/custom-main/ of the folder that holds it."""
    return os.path.join(os.path.dirname(DS.custom_dir(root)), COPY)


def copy_stacks_dir(root):
    """Returns the folder of the stacks in the copy of main: .work/custom-main/my-dockers/, or my-docker/ of a copy of
    a main that holds no my-dockers/ but holds the legacy folder (until /promote main custom carries the rename)."""
    current = os.path.join(copy_dir(root), STACKS)
    legacy = os.path.join(copy_dir(root), LEGACY_STACKS)
    return legacy if not os.path.isdir(current) and os.path.isdir(legacy) else current


def legacy_copy(root):
    """Tells whether the stacks run from the legacy folder of the copy of main (copy_stacks_dir)."""
    return os.path.basename(copy_stacks_dir(root)) == LEGACY_STACKS


def accepted_names(root, stack_id):
    """Returns the compose names: a stack of the copy may have: its project, and in a legacy copy its old one too."""
    names = [f'{PROJECT_PREFIX}{stack_id}']
    return [*names, f'{LEGACY_PREFIX}{stack_id}'] if legacy_copy(root) else names


def run_dir(root, stack_id):
    """Returns the folder a stack runs from: its folder in the copy of main."""
    return os.path.join(copy_stacks_dir(root), stack_id)


def checkout_dir(root, stack_id):
    """Returns the folder of a stack in the checkout of custom/, where its .env and its data folder live."""
    return os.path.join(stacks_dir(root), stack_id)


def data_dir(root, stack_id):
    """Returns the data folder of a stack in the checkout, its last part as written (a link there is not followed)."""
    return os.path.join(os.path.realpath(checkout_dir(root, stack_id)), DATA)


def shown(root, path):
    """Returns a path as the person reads it: relative to the workspace root when under it, else absolute."""
    return os.path.relpath(path, root) if path.startswith(root + os.sep) else path


def with_compose(folder):
    """Returns the names of the folders of a folder that hold a compose.yaml, sorted; none when it cannot be read."""
    try:
        names = os.listdir(folder)
    except OSError:
        return []
    return sorted(name for name in names if os.path.isfile(os.path.join(folder, name, COMPOSE_FILE)))


def stack_ids(root):
    """Returns the stacks of the copy of main and of the checkout of custom/my-dockers/, sorted."""
    return sorted(set(with_compose(copy_stacks_dir(root))) | set(with_compose(stacks_dir(root))))


def compose_args(root, stack_id):
    """Returns docker compose with the stack's project, the .env of the checkout when the file exists, and the compose
    file of the copy (of the checkout for a stack the copy lacks, which only down reaches). The project directory is
    compose's default, the folder of that file, so build contexts and relative paths stay in the copy."""
    env = os.path.join(checkout_dir(root, stack_id), ENV_FILE)
    env_args = ['--env-file', env] if os.path.isfile(env) else []
    compose = os.path.join(run_dir(root, stack_id), COMPOSE_FILE)
    if not os.path.isfile(compose):
        compose = os.path.join(checkout_dir(root, stack_id), COMPOSE_FILE)
    return ['docker', 'compose', '-p', f'{PROJECT_PREFIX}{stack_id}', *env_args, '-f', compose]


def under(path, folder):
    """Tells whether a path, its links resolved, is the folder (taken as given) or under it."""
    path = os.path.realpath(path)
    return path == folder or path.startswith(folder + os.sep)


def inside(path, folder):
    """Tells whether a path, its links resolved, is the folder or under it."""
    return under(path, os.path.realpath(folder))


def path_refusal(root, folder, written, resolved, data=None):
    """Returns why a host path of a stack breaks its rule, or None: 'an absolute path' when written absolute, or
    'outside <folder>' when resolved (relative to the stack's folder, its links resolved) it falls outside it and
    outside data, the stack's data folder in the checkout (None: no such exception)."""
    if written.startswith('/'):
        return 'an absolute path'
    target = os.path.join(folder, resolved)
    if not inside(target, folder) and not (data and under(target, data)):
        return f'outside {shown(root, folder)}'
    return None


def refusal(root, what, path, why):
    """Returns the reason of a refused host path: what mounts or reads it, the path, why, and the rule's way out."""
    return (
        f'{what} {path}, {why}; keep the data in a named volume, or mount a path inside the stack folder written '
        f'relative (README of {shown(root, stacks_dir(root))})'
    )


def bind_refusals(root, folder, config, raw, data=None):
    """Returns the reason of each bind mount of a stack that breaks its rule: one written as an absolute path, or one
    whose source, resolved (.., ~, ${VAR}, a link), falls outside the stack's folder and outside data, its data folder
    in the checkout (None: none). raw is the config printed with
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
            source = mount.get('source', '')
            written = written_by_target.get(mount.get('target'), '')
            why = path_refusal(root, folder, written, source, data)
            if why:
                refusals.append(
                    refusal(
                        root,
                        f'bind mount refused: service {name} mounts',
                        f'{written or os.path.join(folder, source)} at {mount.get("target", "")}',
                        why,
                    )
                )
    return refusals


def host_path(section, entry):
    """Returns the host path of a top-level entry: the device a named volume binds (driver_opts with o: holding bind
    or rbind, or type: none), or the file: of a secret or config; '' when it has none."""
    if not isinstance(entry, dict):
        return ''
    if section != 'volumes':
        return entry.get('file') or ''
    opts = entry.get('driver_opts') or {}
    binds = {'bind', 'rbind'} & set(str(opts.get('o', '')).split(',')) or opts.get('type') == 'none'
    return (opts.get('device') or '') if binds else ''


def top_level_refusals(root, folder, config, raw, data=None):
    """Returns the reason of each top-level host path that breaks the bind mount rule: a named volume that binds a
    device, a secret or a config read from a file:, data as in bind_refusals. Entries pair by name; raw (None: only the
    resolved check runs) holds every entry as written, the resolved config only those a service uses, its file:
    resolved, its device: as written but interpolated."""
    refusals = []
    for section, verb in (('volumes', 'binds'), ('secrets', 'reads'), ('configs', 'reads')):
        resolved = config.get(section) or {}
        written = (raw or {}).get(section) or {}
        for name in sorted(set(resolved) | set(written)):
            as_written = host_path(section, written.get(name))
            path = host_path(section, resolved.get(name)) or as_written
            why = path_refusal(root, folder, as_written, path, data) if path else None
            if why:
                what = f'{section[:-1]} refused: {name} {verb}'
                refusals.append(refusal(root, what, as_written or path, why))
    return refusals


def name_refusal(path, names):
    """Returns why the top name: line of a stack's compose file breaks its rule (a name not in names, the first its
    project, my-dockers-<stack>), or None: the name is one of them, or there is none (the -p of every command gives the
    project)."""
    try:
        with open(path, encoding='utf-8') as handle:
            lines = handle.read().splitlines()
    except OSError:
        return None
    for line in lines:
        found = DS.NAME_LINE.match(line)
        if found:
            if found.group(1) in names:
                return None
            return (
                f'name: {found.group(1)} in {COMPOSE_FILE}, expected name: {names[0]}, so the stack is the same '
                'compose project however it starts'
            )
    return None


def rule_refusals(root, folder, base, config, data=None, names=None):
    """Returns why a stack's compose file, read by base (docker compose ... config) into config, breaks its rule: a
    name: other than its project (or one of names, None: its project only), then each host path refused by
    bind_refusals and top_level_refusals, judged against folder, the folder of its compose file, and data (None: no
    data folder elsewhere)."""
    project = base[base.index('-p') + 1]
    wrong_name = name_refusal(os.path.join(folder, COMPOSE_FILE), names or [project])
    refusals = [wrong_name] if wrong_name else []
    code, out, _ = DS.run([*base, '--format', 'json', '--no-path-resolution', '--no-interpolate'], root)
    raw = json.loads(out) if code == 0 else None
    refusals += bind_refusals(root, folder, config, raw, data)
    refusals += top_level_refusals(root, folder, config, raw, data)
    return refusals


def read_stack(root, stack_id):
    """Reads one stack's compose file in the copy of main and returns its model, with what keeps it from starting;
    its host paths are judged against its folder of the copy and its data folder of the checkout, its variables
    against the .env of the checkout."""
    folder = run_dir(root, stack_id)
    local = checkout_dir(root, stack_id)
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
        stack['missing'].append(NOT_A_STACK)
        return stack
    base = [*compose_args(root, stack_id), 'config']
    config, blocks, error = DS.load_compose(root, base)
    if config is None:
        stack['missing'].append(f'compose error: {error}')
        return stack
    DS.describe(stack, config, blocks)
    for name, service in (config.get('services') or {}).items():
        stack['services'].append(DS.service_model(name, service, project))
    names = accepted_names(root, stack_id)
    stack['missing'] += rule_refusals(root, folder, base, config, data_dir(root, stack_id), names)
    stack['missing'] += DS.missing_files(root, stack['services'], f'README of {shown(root, stacks_dir(root))}')
    env = os.path.join(local, ENV_FILE)
    values = {**DS.read_env_file(env), **os.environ}
    hint = '' if os.path.isfile(env) else f'; create it with /local-env {shown(root, local)}'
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


def unread(stack_id, reason):
    """Returns the model of a stack whose compose file is not read, with the one reason it cannot start."""
    return {
        'id': stack_id,
        'title': stack_id,
        'description': '',
        'url': '',
        'project': f'{PROJECT_PREFIX}{stack_id}',
        'services': [],
        'containers': [],
        'state': 'stopped',
        'missing': [reason],
    }


def legacy_files(root, stack_id):
    """Returns the entries (.env, data) of a stack's legacy folder, custom/my-docker/<stack>/, that its folder of
    custom/my-dockers/ lacks: what aiwp docker-fix still has to carry."""
    old, new = os.path.join(legacy_dir(root), stack_id), checkout_dir(root, stack_id)
    return [
        name
        for name in (ENV_FILE, DATA)
        if os.path.lexists(os.path.join(old, name)) and not os.path.lexists(os.path.join(new, name))
    ]


def volume_names(root):
    """Returns the names of the Docker volumes, or None when docker volume ls fails."""
    code, out, _ = DS.run(['docker', 'volume', 'ls', '--format', '{{.Name}}'], root)
    return set(out.split()) if code == 0 else None


def legacy_refusals(root, stack_id, volumes):
    """Returns why a stack must not start under its new project while its data is under the old name, each naming
    aiwp docker-fix: a volume my-docker-<stack>_<volume> with no my-dockers-<stack>_<volume> (volumes, None: they
    could not be listed, refused too), or a .env or data of custom/my-docker/<stack>/ missing from
    custom/my-dockers/<stack>/."""
    old, new = f'{LEGACY_PREFIX}{stack_id}_', f'{PROJECT_PREFIX}{stack_id}_'
    reasons = []
    if volumes is None:
        reasons.append(f'docker volume ls failed: the volumes of the old project {old[:-1]} could not be checked')
    else:
        left = sorted(name for name in volumes if name.startswith(old) and new + name[len(old) :] not in volumes)
        if left:
            reasons.append(f'its data is still in {", ".join(left)} of the old project {old[:-1]}: run {DOCKER_FIX}')
    files = legacy_files(root, stack_id)
    if files:
        old_folder = shown(root, os.path.join(legacy_dir(root), stack_id))
        new_folder = shown(root, checkout_dir(root, stack_id))
        reasons.append(f'{" and ".join(files)} of {old_folder} not in {new_folder}: run {DOCKER_FIX}')
    return reasons


def legacy_note(root):
    """Returns the attention: line naming the legacy folder of the checkout while it exists, else ''."""
    folder = legacy_dir(root)
    if not os.path.lexists(folder):
        return ''
    return (
        f'attention: {shown(root, folder)}/ is the old home of the stacks and is not read: {DOCKER_FIX} moves them to '
        f'{shown(root, stacks_dir(root))}/'
    )


def model(root):
    """Returns the stacks with their state and what keeps each from starting: those of the copy of main, read there,
    and those only in the checkout, refused until promoted (no copy at all: refused until it is made); a stack read
    is also refused while its data is under the old name (legacy_refusals)."""
    docker_ok = DS.has_command('docker')
    running = DS.containers(root) if docker_ok else []
    volumes = volume_names(root) if docker_ok else set()
    on_main = set(with_compose(copy_stacks_dir(root)))
    no_copy = not os.path.isdir(copy_dir(root))
    stacks = []
    for stack_id in stack_ids(root):
        if stack_id not in on_main:
            stack = unread(stack_id, NO_COPY if no_copy else NOT_ON_MAIN)
            add_runtime(stack, running)
            stacks.append(stack)
            continue
        if not docker_ok:
            stacks.append(unread(stack_id, 'docker not found'))
            continue
        stack = read_stack(root, stack_id)
        stack['missing'] += legacy_refusals(root, stack_id, volumes)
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
    """Prints the stacks, as JSON (with the folder they live in, the copy of main they run from and the attention:
    line of the legacy folder, '' when there is none) or as a table followed by that line."""
    stacks = model(root)
    note = legacy_note(root)
    if as_json:
        listed = {
            'folder': shown(root, stacks_dir(root)),
            'copy': shown(root, copy_stacks_dir(root)),
            'attention': note,
            'stacks': [public(s) for s in stacks],
        }
        print(json.dumps(listed, indent=2))
    else:
        print_table(stacks)
        if note:
            print(note)
    return 0


def pick(stacks, ids):
    """Returns the stacks named, in order, or None after naming on stderr the ones neither custom/my-dockers/ nor its
    copy of main holds."""
    by_id = {stack['id']: stack for stack in stacks}
    unknown = [stack_id for stack_id in ids if stack_id not in by_id]
    if unknown:
        known = ', '.join(by_id) or 'none'
        print(f'error: not a stack of custom/{STACKS}/: {", ".join(unknown)} (stacks: {known})', file=sys.stderr)
        return None
    return [by_id[stack_id] for stack_id in dict.fromkeys(ids)]


def make_data(root, stack_id):
    """Makes the data folder of a stack in the checkout, custom/my-dockers/<stack>/data/, when its link data in the
    copy of main points there and it is missing, so a bind mount ./data lands in the checkout; never writes in the
    copy, and never while the legacy folder holds its data (legacy_files: aiwp docker-fix carries it). A folder that
    cannot be made is refused."""
    if not STACK_ID.match(stack_id) or DATA in legacy_files(root, stack_id):
        return
    link, data = os.path.join(run_dir(root, stack_id), DATA), data_dir(root, stack_id)
    if not os.path.islink(link) or os.path.realpath(link) != os.path.realpath(data) or os.path.lexists(data):
        return
    try:
        os.makedirs(data)
    except OSError as error:
        raise DS.Refused(f'{shown(root, data)} could not be made: {error.strerror}') from error
    DS.say(f'made: {shown(root, data)}')


def cmd_up(root, ids):
    """Starts the stacks named, each in its own project from the copy of main: the data folder of each made in the
    checkout when missing, the network check (exit 3 blocks them all), then each stack refused with its reasons or
    tagged for rollback and started; the others go on. Ends with their table."""
    for stack_id in dict.fromkeys(ids):
        make_data(root, stack_id)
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


def needed_variables(path):
    """Returns the variables a compose file reads with no default, sorted: ${NAME}, $NAME, ${NAME?...} and
    ${NAME:?...}; one with a default or an alternative (${NAME:-...}, ${NAME-...}, ${NAME:+...}, ${NAME+...}) is not
    needed, $$ is an escaped $, and a comment is not read."""
    with open(path, encoding='utf-8') as handle:
        lines = handle.read().splitlines()
    names = set()
    for line in lines:
        for found in VARIABLE.finditer(COMMENT.sub('', line)):
            braced, modifier, bare = found.groups()
            if bare or (braced and modifier.lstrip(':')[:1] in ('', '?')):
                names.add(bare or braced)
    return sorted(names)


def variable_refusals(root, folder, requires):
    """Returns why the variables of a stack break its rule: each one its compose.yaml reads with no default, and each
    one its x-run-tools block requires, is listed in its .env.example; a stack that reads some with no .env.example
    fails, naming them."""
    names = sorted(set(needed_variables(os.path.join(folder, COMPOSE_FILE))) | set(requires))
    example = os.path.join(folder, EXAMPLE_FILE)
    if not names:
        return []
    if not os.path.isfile(example):
        return [
            f'no {EXAMPLE_FILE}, and {COMPOSE_FILE} reads {", ".join(names)}: list them in {shown(root, example)}, '
            'with no real value'
        ]
    absent = [name for name in names if name not in DS.read_env_file(example)]
    if not absent:
        return []
    return [
        f'not in {shown(root, example)}: {", ".join(absent)}, read by {COMPOSE_FILE} with no default or required by '
        'its x-run-tools block; list each one there, with no real value'
    ]


def check_stack(root, custom, stack_id):
    """Returns why a stack folder of the custom layer custom (a clone of custom/ too) breaks its rule, [] when it
    holds: its variables against its .env.example, docker compose config with that file, and the refusals of
    rule_refusals judged against that folder as it is, with no copy of main and no data folder elsewhere."""
    if not STACK_ID.match(stack_id):
        return [NOT_A_STACK]
    folder = os.path.join(custom, STACKS, stack_id)
    compose = os.path.join(folder, COMPOSE_FILE)
    if not os.path.isfile(compose):
        return [f'no {COMPOSE_FILE} in {shown(root, folder)}']
    example = os.path.join(folder, EXAMPLE_FILE)
    env_args = ['--env-file', example] if os.path.isfile(example) else []
    base = ['docker', 'compose', '-p', f'{PROJECT_PREFIX}{stack_id}', *env_args, '-f', compose, 'config']
    config, blocks, error = DS.load_compose(root, base)
    stack = {'requires': []}
    if config is not None:
        DS.describe(stack, config, blocks)
    refusals = variable_refusals(root, folder, stack['requires'])
    if config is None:
        return [*refusals, f'compose error: {error}']
    return refusals + rule_refusals(root, folder, base, config)


def cmd_check(root, rest):
    """Checks the stacks named of a custom layer's folder, rest = [<custom-folder>, <stack>...]: prints ok: <stack>,
    or failed: <stack>: <reason> per reason; with no docker on PATH, skip: docker not found, judging nothing."""
    if len(rest) < 2 or not os.path.isdir(rest[0]):
        print(f'error: usage: check <custom-folder> <stack>... (a folder holding {STACKS}/<stack>/)', file=sys.stderr)
        return 2
    if not DS.has_command('docker'):
        print('skip: docker not found')
        return 0
    custom = os.path.realpath(rest[0])
    failed = False
    for stack_id in dict.fromkeys(rest[1:]):
        refusals = check_stack(root, custom, stack_id)
        for reason in refusals:
            print(f'failed: {stack_id}: {reason}')
        if not refusals:
            print(f'ok: {stack_id}')
        failed = failed or bool(refusals)
    return 1 if failed else 0


def cmd_legacy(root, rest):
    """Prints what aiwp docker-fix (scripts/docker-fix.sh) records the move of, one tab-separated line each, read only:
    "folder <legacy folder> <new folder>" as the person reads them, then "stack <stack> <old project> <new project>" per
    folder of the legacy folder holding a compose.yaml, sorted. Refused (DS.Refused, exit 1): no legacy folder (nothing
    to fix), one that is a link or not a folder, or a stack folder whose name holds a tab or a line break."""
    if rest:
        print('error: usage: legacy (no argument)', file=sys.stderr)
        return 2
    folder = legacy_dir(root)
    if not os.path.lexists(folder):
        new = shown(root, stacks_dir(root))
        raise DS.Refused(f'nothing to fix: no {shown(root, folder)}/ in this workspace; the stacks live in {new}/')
    if os.path.islink(folder) or not os.path.isdir(folder):
        raise DS.Refused(f'{shown(root, folder)} is a link or not a folder: move it by hand')
    ids = with_compose(folder)
    odd = [stack_id for stack_id in ids if '\t' in stack_id or '\n' in stack_id]
    if odd:
        raise DS.Refused(f'a stack folder of {shown(root, folder)}/ has a tab or a line break in its name: {odd[0]!r}')
    print(f'folder\t{shown(root, folder)}\t{shown(root, stacks_dir(root))}')
    for stack_id in ids:
        print(f'stack\t{stack_id}\t{LEGACY_PREFIX}{stack_id}\t{PROJECT_PREFIX}{stack_id}')
    return 0


def main(argv):
    """Entry point: my-docker.py <root> list [--json] | status | up <stack>... | down <stack>... |
    check <custom-folder> <stack>... | legacy"""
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
        if command == 'check':
            return cmd_check(root, rest)
        if command == 'legacy':
            return cmd_legacy(root, rest)
    except DS.Refused as error:
        print(f'error: {error}', file=sys.stderr)
        return 1
    print(f'error: unknown command {command}', file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
