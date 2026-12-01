"""A fake docker for the tests of docker-network.py and install.sh: no real engine is ever reached.

State: the JSON file of FAKE_DOCKER_STATE, {"answers": bool, "group_only": bool, "info": {...}, "context": "...",
"networks": [<docker network inspect entries>], "delay": seconds}; no file: no engine answers. "delay": docker info
sleeps that long first (an engine that hangs). "group_only": the engine answers only
when FAKE_DOCKER_GROUP=1 (the fake sg sets it: a user just added to the group docker). Every call is appended to the
file of FAKE_DOCKER_LOG when set.
"compose -p <project> down" removes the networks labeled with that compose project, "network rm <id or name>" one
network, refused (exit 1) when it has "busy": true (a container of another project holds it); FAKE_DOCKER_DOWN_FAILS
makes compose down fail.
Pseudo-commands of the tests: _install [--group] (the engine answers from now on; with --group, only to the group
docker), _restart (the pools of AIWP_NET_DAEMON_JSON,
else of the docker: line of AIWP_NET_COLIMA_DIR/default/colima.yaml, become those of docker info).
"""

import json
import os
import sys
import time

PROJECT = 'com.docker.compose.project'


def load():
    """Returns the state, or an empty one with no engine."""
    try:
        with open(os.environ.get('FAKE_DOCKER_STATE', ''), encoding='utf-8') as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return {'answers': False}


def save(state):
    """Writes the state back."""
    with open(os.environ['FAKE_DOCKER_STATE'], 'w', encoding='utf-8') as handle:
        json.dump(state, handle)


def configured_pools():
    """Returns the pools the fake restart reads: from the daemon.json of the test, else from its colima.yaml (a
    docker: line in JSON, or the default-address-pools line of a nested docker: block)."""
    daemon = os.environ.get('AIWP_NET_DAEMON_JSON', '')
    if daemon and os.path.exists(daemon):
        with open(daemon, encoding='utf-8') as handle:
            return json.load(handle).get('default-address-pools')
    colima = os.path.join(os.environ.get('AIWP_NET_COLIMA_DIR', ''), 'default', 'colima.yaml')
    with open(colima, encoding='utf-8') as handle:
        for full in handle:
            line = full.split(' #')[0]
            if line.startswith('docker:') and line[len('docker:') :].strip():
                return json.loads(line[len('docker:') :]).get('default-address-pools')
            if line.startswith(' ') and line.lstrip().startswith('default-address-pools:'):
                return json.loads(line.partition(':')[2])
    return None


def main(args):
    """Answers one docker command line from the state; returns the exit code."""
    log = os.environ.get('FAKE_DOCKER_LOG', '')
    if log:
        with open(log, 'a', encoding='utf-8') as handle:
            handle.write(' '.join(args) + '\n')
    state = load()
    if args[:1] == ['_install']:
        state['answers'] = True
        state['group_only'] = '--group' in args
        state.setdefault('info', {'ServerVersion': '28.4.0', 'OperatingSystem': 'Ubuntu 24.04 LTS'})
        save(state)
        return 0
    if args[:1] == ['_restart']:
        pools = configured_pools() or []
        state.setdefault('info', {})['DefaultAddressPools'] = [{'Base': p['base'], 'Size': p['size']} for p in pools]
        save(state)
        return 0
    if args[:2] == ['context', 'show']:
        print(state.get('context', 'default'))
        return 0
    answers = state.get('answers') and (not state.get('group_only') or os.environ.get('FAKE_DOCKER_GROUP') == '1')
    if not answers:
        print('Cannot connect to the Docker daemon at unix:///var/run/docker.sock. Is the docker daemon running?')
        return 1
    networks = state.get('networks') or []
    if args[:1] == ['info']:
        time.sleep(float(state.get('delay') or 0))
        info = dict({'ServerVersion': '28.4.0'}, **state.get('info', {}))
        print(json.dumps(info) if '{{json .}}' in args else info['ServerVersion'])
        return 0
    if args[:3] == ['network', 'ls', '-q']:
        for net in networks:
            print(net['Id'])
        return 0
    if args[:2] == ['network', 'inspect']:
        wanted = set(args[2:])
        print(json.dumps([net for net in networks if net['Id'] in wanted]))
        return 0
    if args[:2] == ['compose', '-p'] and args[3:] == ['down']:
        if os.environ.get('FAKE_DOCKER_DOWN_FAILS'):
            print('compose down failed', file=sys.stderr)
            return 1
        project = args[2]
        state['networks'] = [n for n in networks if (n.get('Labels') or {}).get(PROJECT) != project]
        save(state)
        return 0
    if args[:2] == ['network', 'rm']:
        for net in networks:
            if args[2] in (net['Id'], net['Name']):
                if net.get('busy'):
                    print(
                        f'Error response from daemon: error while removing network: {net["Name"]} has active endpoints'
                    )
                    return 1
                state['networks'] = [n for n in networks if n is not net]
                save(state)
                return 0
        print(f'Error response from daemon: network {args[2]} not found', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
