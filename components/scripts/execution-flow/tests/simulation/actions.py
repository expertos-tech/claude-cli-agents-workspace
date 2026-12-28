#!/usr/bin/env python3
"""The actions of the simulated workspace: what the machine asks it to do or to prove (execution_flow/machine.py)."""

import json
import os
import re
import sys

import workspace

TESTS_OF = {'freight.py': ['test_freight', 'test_order'], 'order.py': ['test_order'], 'report.py': ['test_report']}


def open_clone(run):
    """A clone of the project on a new branch."""
    slug = re.sub(r'[^a-z0-9]+', '-', run['data'].get('words', 'work').lower()).strip('-')
    clone = os.path.join(workspace.WORK, 'clones', slug, 'billing-api')
    branch = f'feat/{slug}'
    workspace.git(workspace.ROOT, 'clone', '-q', os.path.join(workspace.WORK, 'remote.git'), clone)
    workspace.git(clone, 'switch', '-q', '-c', branch)
    workspace.git(clone, 'push', '-q', '-u', 'origin', branch)
    return {'result': 'opened', 'data': {'work': slug, 'branch': branch, 'clone': clone}}


def changed(clone):
    """The files the work changed."""
    base = workspace.git(clone, 'merge-base', 'HEAD', 'origin/developer')
    names = workspace.git(clone, 'diff', '--name-only', base).split()
    return names + workspace.git(clone, 'ls-files', '--others', '--exclude-standard').split()


def list_tests(run):
    """The tests of what changed, less the ones that passed on this content."""
    clone = run['data']['clone']
    wanted = set()
    for name in changed(clone):
        wanted.update(TESTS_OF.get(name, [name[:-3]] if name.startswith('test_') else []))
    known, now = workspace.passes(), workspace.content(clone)
    tests = sorted(name for name in wanted if known.get(name) != now)
    return {'result': 'some' if tests else 'none', 'data': {'tests': tests}}


def prove(name, run):
    """Why a result is not proven; nothing when it is."""
    data = run['data']
    if name in ('draft-exists', 'draft-updated'):
        path = os.path.join(workspace.ROOT, data['draft'])
        if not os.path.isfile(path):
            return f'{path} does not exist'
        if name == 'draft-updated' and os.path.getmtime(path) < int(
            workspace.git(data['clone'], 'log', '-1', '--format=%ct')
        ):
            return 'the draft was not changed after the last commit'
        return ''
    clone = data['clone']
    if name == 'clone-changed':
        return '' if changed(clone) else f'nothing changed in {clone}'
    if name == 'tests-recorded':
        listed = data['tests'] if run['state'] == 'test' else data['failures']
        now = workspace.content(clone)
        left = [
            test for test in (listed if isinstance(listed, list) else [listed]) if workspace.passes().get(test) != now
        ]
        return f'no pass on this content: {", ".join(left)}' if left else ''
    if name in ('clone-clean', 'clone-clean-and-pushed'):
        if workspace.git(clone, 'status', '--porcelain'):
            return 'there are files not committed in the clone'
        if workspace.git(clone, 'rev-list', '@{upstream}..HEAD'):
            return 'there are commits not pushed'
        return ''
    return f'unknown proof {name}'


ACTS = {
    'identify': lambda run: {'result': 'text'},
    'open-clone': open_clone,
    'list-tests': list_tests,
    'find-review': lambda run: {'result': 'no-steps'},
    'find-record': lambda run: {'result': 'draft'},
}

FACADE = f'python3 {workspace.program("flow-facade.py")} --data .work/flow --token {{token}} --action'
COMMANDS = {
    'write-draft': '.work/requests/<slug>.md',
    'write-clone': 'any file of the clone',
    'run-test': f'{FACADE} run-test --target <test> -- python3 scripts/run-test.py {{clone}} <test>',
    'commit': f'{FACADE} commit -- python3 scripts/commit.py {{clone}} "<message>"',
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
