#!/usr/bin/env python3
"""Replays, on the real commands of a throwaway workspace, the wrong answers of real sessions that once held a flow
until the person came: each one has to be corrected by the flow itself, with nobody asked and nothing done outside it.
No Docker, no network.

Usage: python3 dead-ends.py <workspace> [lines|left|record|loose]...    a workspace of build-workspace.sh, made for this
run, since it is changed; each replay alone, for one workspace each at the same time; none: all of them

  lines    how the project runs Node, written for a shell; then on a folder only read; in /request and in /merge; the
           install refused by a protection, in /merge; several lines in one value; scripts/test.sh as the test asked for
  left     /request goes on with no proof of a barred install, nor of what waits for it, and says so
  record   the section of a step with a file of another session open in custom/, from the beginning
  loose    a file not committed as the next step starts, as it ends and as /merge starts (after record)

Exit: 0 every flow went on by itself; 1 one did not, with its last answer; 2 a usage error.
"""

import glob
import json
import os
import re
import subprocess
import sys

NODE = """#!/usr/bin/env bash
# Stand-in for the container of the project. Usage: node.sh [--read-only|--outside] <folder> npm|npx ...
mode=""
case "$1" in --*) mode="$1"; shift ;; esac
if [ "$2 $3" = "npm ci" ]; then
  [ "$mode" != "--read-only" ] || { echo "npm error EROFS: read-only file system, mkdir '/w/node_modules'"; exit 1; }
  [ "$mode" != "--outside" ] || { echo "refused: it mounts a folder out of the clone"; exit 2; }
  mkdir -p "$1/node_modules" && touch "$1/node_modules/.package-lock.json"
fi
echo "done: $*"
"""
FILES = {
    'scripts/node.sh': NODE,
    'scripts/test.sh': '#!/usr/bin/env bash\necho "the page is there"\n',
    'web/.gitignore': 'node_modules/\n',
    'web/package.json': '{"name": "web", "scripts": {"build": "x"}, "devDependencies": {"prettier": "3.0.0"}}\n',
    'web/package-lock.json': '{"name": "web", "lockfileVersion": 3, "packages": {}}\n',
    'web/freight.js': 'export const FREE_FROM = 100\n',
    'local/compose.yaml': 'services: {}\n',
}
SHELL = 'tool:node => bash "$PWD/scripts/node.sh" {root}'
READ_ONLY, OUTSIDE, GOOD = (
    f'tool:node => bash scripts/node.sh {mode}{{root}}' for mode in ('--read-only ', '--outside ', '')
)


STOPPED = '\n---\n\n## Stopped — {} — 2026-12-31\n\nCriteria: AC-{}: proven, by the test of the report.\n'


class Stopped(Exception):
    """A flow that did not go on by itself."""


class Flow:
    """A flow driven as a session does, by the short command."""

    def __init__(self, workspace, skill, text='', session=''):
        self.workspace, self.state, self.token, self.said = workspace, '', '', ''
        self.environment = {**os.environ, 'CLAUDE_CODE_SESSION_ID': session or f'replay-{skill}'}
        with open(os.path.join(workspace, 'env.sh'), encoding='utf-8') as file:
            self.environment.update(re.findall(r'(\w+)="?([^"\s]+)"?', file.read()))
        self.call('start', skill, '--', *([text] if text else []))

    def call(self, *words):
        """One call; its exit code."""
        line = ['bash', 'scripts/flow.sh', *words]
        done = subprocess.run(
            line, cwd=self.workspace, env=self.environment, capture_output=True, text=True, check=False
        )
        self.said = done.stdout + done.stderr
        at = re.search(r'^FLOW +\S+ \w+, step \d+: (\S+)', self.said, re.MULTILINE)
        self.state = at[1] if at else self.state
        self.token = (re.findall(r'\b[0-9a-f]{6}-[0-9a-f]{12}\b', self.said) or [self.token])[-1]
        return done.returncode

    def run(self):
        """The flow, as its file has it."""
        with open(f'{self.workspace}/.work/flow/runs/{self.token.partition("-")[0]}.json', encoding='utf-8') as file:
            return json.load(file)

    def data(self):
        """What the flow keeps."""
        return self.run()['data']

    def at(self, state):
        """The flow has to be at a step."""
        if self.state != state:
            raise Stopped(f'at {self.state}, not at {state}:\n{self.said[-2500:]}')
        return self

    def done(self, result, to, **given):
        """A result that has to lead to a step."""
        pairs = [
            (name, one) for name, value in given.items() for one in (value if isinstance(value, list) else [value])
        ]
        self.call('done', self.token, result, *(word for name, one in pairs for word in ('--set', f'{name}={one}')))
        return self.at(to)

    def refused(self, result, why, **given):
        """A result that has to be refused, for a reason."""
        state = self.state
        if (
            self.call(
                'done', self.token, result, *(word for name in given for word in ('--set', f'{name}={given[name]}'))
            )
            != 3
        ):
            raise Stopped(f'{result} was not refused at {state}:\n{self.said[-2500:]}')
        if why not in self.said:
            raise Stopped(f'{result}: refused for something else than "{why}":\n{self.said[-2500:]}')
        return self.at(state)

    def prove(self, to):
        """The tests of the step."""
        self.call('prove', self.token)
        return self.at(to)

    def git(self, folder, *words):
        """What a git command prints."""
        line = ['git', '-C', folder, *words]
        done = subprocess.run(line, env=self.environment, capture_output=True, text=True, check=False)
        if done.returncode:
            raise Stopped(f'{" ".join(line)}: {done.stderr}')
        return done.stdout

    def commit(self, folder, title, action='commit'):
        """A commit, by the flow."""
        self.call(
            'run',
            self.token,
            action,
            '--',
            'git',
            '-C',
            folder,
            'add',
            '-A',
            *(['requests'] if action != 'commit' else []),
        )
        message = ['-m', title, '-m', '- What the replay changes', '-m', '[#automatic-agent-commit]']
        if self.call('run', self.token, action, '--', 'git', '-C', folder, 'commit', *message):
            raise Stopped(f'no commit: {self.said[-2500:]}')


def write(folder, files):
    """Files of a clone."""
    for path, text in files.items():
        os.makedirs(os.path.dirname(os.path.join(folder, path)), exist_ok=True)
        with open(os.path.join(folder, path), 'w', encoding='utf-8') as file:
            file.write(text)


def lists_and_runner(workspace):
    """The line for a shell, the one of a folder only read, the barred install; the lists; then the same in /merge."""
    text = 'Bring the freight to the page, free from 100 reais. Run the tests of the page.'
    flow = Flow(workspace, 'request', text)
    if flow.state == 'classify':
        flow.call('done', flow.token, 'work')
    if flow.state == 'name-session':
        flow.call('done', flow.token, 'named', '--set', 'words=page freight')
    flow.at('write-draft')
    draft = '.work/requests/2026-12-31-page-freight.md'
    write(workspace, {draft: f'# The freight on the page\n\n## Requested\n\n{text}\n'})
    flow.done('written', 'name-asks', draft=draft, repos='billing-api', type='feat')
    flow.done('named', 'implement', asked='1 => test: bash scripts/test.sh --only page')
    clone = flow.data()['clones'][0]
    write(clone, FILES)
    flow.done('done', 'find-runner')
    flow.refused('found', 'runs with no shell', runner=SHELL)
    flow.done('found', 'choose-tests', runner=READ_ONLY)
    files = flow.data()['not_tested']
    if len(files) < 2:
        raise Stopped(f'the replay needs two files with no test: {files}')
    last = f'{files[-1]} => none: a stand-in; nothing of the page'
    flow.done('answered', 'test', proofs='; '.join([*(f'{one} => scripts/test.sh' for one in files[:-1]), last]))
    flow.prove('fix').done('runner-wrong', 'find-runner')
    flow.refused('found', 'is the line that failed', runner=READ_ONLY)
    flow.done('found', 'test', runner=GOOD).prove('commit')
    flow.commit(clone, 'feat(page): show the freight')
    flow.done('committed', 'warnings')
    print('PASSED runner, lists: /request')
    in_merge(workspace, os.path.basename(os.path.dirname(clone)), clone)


def in_merge(workspace, work, clone):
    """The wrong line found only at the merge: the project was changed meanwhile."""
    learned = f'{workspace}/.work/flow/tests-config/{work}.json'
    with open(learned, encoding='utf-8') as file:
        whole = json.load(file)
    whole['billing-api']['tools']['node'] = READ_ONLY.partition(' => ')[2]
    write(workspace, {os.path.relpath(learned, workspace): json.dumps(whole)})
    subprocess.run(['rm', '-r', f'{clone}/web/node_modules'], check=True)
    flow = Flow(workspace, 'merge', session='replay-request').at('changelog')
    write(clone, {'CHANGELOG.md': '# Changelog\n\n## [Unreleased]\n\n### Added\n\n- The page shows the freight.\n'})
    flow.commit(clone, 'docs(changelog): the freight on the page')
    flow.done('written', 'test').prove('fix').done('runner-wrong', 'find-runner')
    flow.done('found', 'test', runner=OUTSIDE).prove('ask-barred')
    if not flow.data()['waiting']:
        raise Stopped('nothing says what waits for the barred install')
    flow.done('defect', 'fix', failures=flow.data()['barred'], message='it mounts a folder out of the clone')
    flow.done('runner-wrong', 'find-runner')
    flow.call('done', flow.token, 'found', '--set', f'runner={GOOD}')
    if flow.state == 'test':  # what passed with this line on the same content does not run again
        flow.call('prove', flow.token)
    if flow.state in ('fix', 'test', 'ask-barred', 'find-runner'):
        raise Stopped(f'the merge stayed at {flow.state}:\n{flow.said[-2500:]}')
    print(f'PASSED runner, barred (another line): /merge (at {flow.state})')


def barred_and_left(workspace):
    """Nobody is asked about the barred install: it is left with what waits for it, each one noted and on the board; the
    rest is proven."""
    flow = (
        Flow(workspace, 'request', 'free-freight', 'replay-left')
        .at('read-request')
        .done('read', 'implement', repos='billing-api')
    )
    clone = flow.data()['clones'][0]
    write(clone, FILES)
    with open(f'{clone}/freight.py', 'a', encoding='utf-8') as file:
        file.write('\n\nFREE_FROM = 100\n')
    flow.done('done', 'find-runner').done('found', 'choose-tests', runner=OUTSIDE)
    lines = [f'{one} => none: a stand-in' for one in flow.data()['not_tested']]
    flow.done('answered', 'test', proofs='\n'.join(lines)).prove('commit')
    left = flow.data()['unproven']
    if not any('npm ci' in name for name in left) or not all(name in flow.run()['outside'][0] for name in left):
        raise Stopped(f'what was left is not said: {left}, {flow.run()["outside"]}')
    flow.commit(clone, 'feat(freight): the price that pays none')
    flow.done('committed', 'warnings').done('none', 'close')
    if 'Outside:    not proven, for the merge: bash scripts/node.sh' not in flow.said:
        raise Stopped(f'the board does not say what was left:\n{flow.said[-2500:]}')
    print('PASSED barred (left for the merge)')


def record(workspace):
    """The section of a step, with a file of another session never committed."""
    write(workspace, {'custom/another-session.md': 'open since before\n'})
    flow = (
        Flow(workspace, 'request', 'report-currency', 'replay-record')
        .at('read-request')
        .done('read', 'read-stopped', repos='billing-api')
    )
    flow.done('read', 'implement')
    clone, custom = flow.data()['clones'][0], f'{workspace}/custom'
    for path, old, new in (('report.py', '{name}: {', '{name}: R$ {'), ('test_report.py', ': ', ': R$ ')):
        with open(f'{clone}/{path}', encoding='utf-8') as file:
            text = file.read()
        head, mark, tail = text.partition('[')
        write(
            clone, {path: head + mark + tail.replace(old, new) if path.startswith('test') else text.replace(old, new)}
        )
    flow.done('done', 'test').prove('commit').commit(clone, 'feat(report): show reais')
    flow.done('committed', 'review').done('approved', 'warnings').done('none', 'write-stopped')
    request = f'{workspace}/{flow.data()["request"]}'
    if not os.path.isfile(request) or '/doing/' not in request:
        raise Stopped(f'the file of the request is not there: {request}')
    append(workspace, flow.data()['request'], STOPPED.format('step1', 1))
    flow.refused('written', 'its changes are not committed')
    flow.commit(custom, 'docs(requests): the stop of step1', 'commit-request')
    flow.refused('written', 'not pushed')
    flow.git(custom, 'push', '-q', 'origin', 'developer')
    flow.done('written', 'close')
    if '?? another-session.md' not in flow.git(custom, 'status', '--porcelain'):
        raise Stopped('the file of the other session was touched')
    print('PASSED record')
    return flow


def append(clone, path, text):
    """More text in a file of a clone, not committed."""
    with open(f'{clone}/{path}', 'a', encoding='utf-8') as file:
        file.write(text)


def loose(workspace):
    """A file changed between two steps, at the end of one and before the merge: the session commits it, and the flow
    goes on. What was committed before the step started has its tests in the list of the step. The file of another
    session stays open in custom/ meanwhile, and holds neither the next step nor the merge."""
    clone = record(workspace).done('ready', 'end').data()['clones'][0]
    append(clone, 'freight.py', '\n\nFREE_FROM = 100\n')
    flow = Flow(workspace, 'request', 'report-currency', 'replay-record').at('settle-clone')
    if 'M freight.py' not in flow.said:
        raise Stopped(f'the loose file is not named:\n{flow.said[-2500:]}')
    flow.refused('settled', 'files not committed')
    flow.commit(clone, 'feat(freight): the price that pays none')
    flow.done('settled', 'read-stopped').done('read', 'implement')
    append(clone, 'report.py', '\n\ndef last(orders):\n    return f"total: R$ {sum(orders.values()):.2f}"\n')
    test = '\n    def test_last(self):\n        self.assertEqual(last({"b": 2, "a": 1}), "total: R$ 3.00")\n'
    append(clone, 'test_report.py', test)
    with open(f'{clone}/test_report.py', encoding='utf-8') as file:
        write(clone, {'test_report.py': file.read().replace('import lines', 'import last, lines')})
    if flow.data()['step'] != 'step2':
        raise Stopped(f'the step is {flow.data()["step"]}, not step2: the folder of the requests is behind its remote')
    flow.done('done', 'test')
    for name in ('test_freight', 'test_report'):
        if not any(name in one for one in flow.data()['tests']):
            raise Stopped(f'{name} is not in the tests of the step: {flow.data()["tests"]}')
    flow.prove('commit').commit(clone, 'feat(report): show the total')
    flow.done('committed', 'review').done('approved', 'warnings').done('none', 'write-stopped')
    append(workspace, flow.data()['request'], STOPPED.format('step2', 2))
    flow.commit(f'{workspace}/custom', 'docs(requests): the stop of step2', 'commit-request')
    flow.git(f'{workspace}/custom', 'push', '-q', 'origin', 'developer')
    append(clone, 'freight.py', 'LIGHT = 1\n')
    flow.done('written', 'test').prove('commit').commit(clone, 'feat(freight): the light order')
    flow.done('committed', 'review').done('approved', 'warnings').done('none', 'write-stopped').done('written', 'close')
    told = ['feat(freight): the price that pays none', 'feat(report): show the total', 'feat(freight): the light order']
    if flow.data()['made'] != told:
        raise Stopped(f'the summary of the step tells {flow.data()["made"]}, not {told}')
    flow.done('ready', 'end')
    append(clone, 'freight.py', 'HEAVY = 30\n')
    flow = Flow(workspace, 'merge', session='replay-record').at('settle-clone')
    flow.commit(clone, 'feat(freight): the heavy order')
    flow.done('settled', 'changelog')
    print('PASSED loose')


REPLAYS = {'lines': lists_and_runner, 'left': barred_and_left, 'record': record, 'loose': loose}


def main():
    """The command line."""
    names = sys.argv[2:] or list(REPLAYS)
    if len(sys.argv) < 2 or {*names} - {*REPLAYS} or not os.path.isfile(os.path.join(sys.argv[1], 'env.sh')):
        print(__doc__, file=sys.stderr)
        return 2
    workspace, left = os.path.abspath(sys.argv[1]), 0
    for name in names:
        try:
            REPLAYS[name](workspace)
        except Stopped as error:
            left = 1
            print(f'FAILED {name}: {error}')
    for path in glob.glob(f'{workspace}/.work/flow/runs/*.json'):
        with open(path, encoding='utf-8') as file:
            notes = [note for note in json.load(file).get('outside', []) if not note.startswith('not proven')]
        if notes:
            left = 1
            print(f'FAILED something was done outside the flow: {notes}')
    return left


if __name__ == '__main__':
    sys.exit(main())
