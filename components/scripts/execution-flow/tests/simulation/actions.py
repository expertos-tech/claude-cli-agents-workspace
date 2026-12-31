#!/usr/bin/env python3
"""The actions of the simulated workspace: what the machine asks it to do or to prove (execution_flow/machine.py)."""

import json
import os
import re
import subprocess
import sys

import workspace

DATA = os.path.join(workspace.WORK, 'flow')
CONTROL = os.path.join(os.path.dirname(workspace.program('')), '..', 'change-control', 'change-control.py')


def open_clone(run):
    """A clone of the project on a new branch."""
    slug = re.sub(r'[^a-z0-9]+', '-', run['data'].get('words', 'work').lower()).strip('-')
    clone = os.path.join(workspace.WORK, 'clones', slug, 'billing-api')
    branch = f'feat/{slug}'
    workspace.git(workspace.ROOT, 'clone', '-q', os.path.join(workspace.WORK, 'remote.git'), clone)
    workspace.git(clone, 'switch', '-q', '-c', branch)
    workspace.git(clone, 'push', '-q', '-u', 'origin', branch)
    return {'result': 'opened', 'data': {'work': slug, 'branch': branch, 'clones': [clone]}}


def changed(clone):
    """The files the work changed."""
    base = workspace.git(clone, 'merge-base', 'HEAD', 'origin/developer')
    names = workspace.git(clone, 'diff', '--name-only', base).split()
    return names + workspace.git(clone, 'ls-files', '--others', '--exclude-standard').split()


def flow_tests(command, clone, *arguments):
    """A call of the facade of the tests."""
    line = [sys.executable, workspace.program('flow-tests.py'), command, '--repo', clone, '--data', DATA, *arguments]
    return subprocess.run(line, capture_output=True, text=True, check=False)


def list_tests(run):
    """The tests of what the work changed and not proven yet, and why each other one is left out."""
    control = ('--change-control', CONTROL, '--base', 'origin/developer', '--json')
    done = flow_tests('list', run['data']['clones'][0], *control)
    if done.returncode:
        sys.exit(done.stderr)
    plan = json.loads(done.stdout)
    left_out = [f'{item["test"]}: {item["why"]}' for item in plan['skip']]
    tests = [item['test'] for item in plan['run']]
    data = {'tests': tests, 'not_run': left_out, 'no_test_yet': plan['write'] + plan['callers']}
    return {'result': plan['verdict'], 'data': data}


def prove(name, run):
    """Why a result is not proven; nothing when it is."""
    data = run['data']
    if name in ('draft-exists', 'draft-updated'):
        path = os.path.join(workspace.ROOT, data['draft'])
        if not os.path.isfile(path):
            return f'{path} does not exist'
        if name == 'draft-updated' and os.path.getmtime(path) < int(
            workspace.git(data['clones'][0], 'log', '-1', '--format=%ct')
        ):
            return 'the draft was not changed after the last commit'
        return ''
    clone = data['clones'][0]
    if name == 'clone-changed':
        return '' if changed(clone) else f'nothing changed in {clone}'
    if name == 'tests-recorded':
        listed = data['tests'] if run['state'] == 'test' else data['failures']
        done = flow_tests('passed', clone, '--', *(listed if isinstance(listed, list) else [listed]))
        return (done.stdout + done.stderr).strip() if done.returncode else ''
    if name in ('clone-clean', 'clone-clean-and-pushed'):
        if workspace.git(clone, 'status', '--porcelain'):
            return 'there are files not committed in the clone'
        branch = workspace.git(clone, 'symbolic-ref', '--short', 'HEAD').strip()
        if workspace.git(clone, 'rev-list', f'refs/remotes/origin/{branch}..HEAD'):
            return 'there are commits not pushed'
        return ''
    return f'unknown proof {name}'


ACTS = {
    'identify': lambda run: {'result': 'text'},
    'open-clone': open_clone,
    'find-asks': lambda run: {'result': 'none'},
    'list-tests': list_tests,
    'find-failed': lambda run: {'result': 'some' if run['data'].get('failures') else 'none'},
    'find-review': lambda run: {'result': 'no-steps'},
    'find-copy': lambda run: {'result': 'none'},
    'find-delivery': lambda run: {'result': 'none'},
    'find-record': lambda run: {'result': 'draft'},
    'ending': lambda run: {'result': 'ready'},
}

FACADE = f'python3 {workspace.program("flow-facade.py")} --data .work/flow --token {{token}} --action'
COMMANDS = {
    'write-draft': '.work/requests/<slug>.md',
    'write-clone': 'any file of the clone',
    'run-test': f'{FACADE} run-test --target "<test>" -- python3 scripts/run-test.py <clone> "<test>"',
    'commit': f'{FACADE} commit -- python3 scripts/commit.py <clone> "<message>"',
}

if __name__ == '__main__':
    kind, name = (sys.argv[1:3] + [''])[:2]
    given = json.load(sys.stdin)
    if kind == 'commands':
        print(json.dumps(COMMANDS))
    elif kind == 'act':
        print(json.dumps(ACTS[name](given)))
    else:
        why = prove(name, given)
        print(json.dumps({'ok': not why, 'why': why}))
