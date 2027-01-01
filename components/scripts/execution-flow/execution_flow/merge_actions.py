"""The actions of /merge on a real workspace (see request_actions.py). The gate of the workspace still judges
everything: the order the person typed, the checks, the review of nothing else than what enters."""

import datetime
import json
import os
import re
import sys

from . import commit_message, ending, next_request, tests_config
from .config import any_of, section
from .flow import END
from .machine import as_list
from .request_actions import (
    allowed_barred,
    answers_given,
    catch_up,
    clone_clean,
    find_waiting,
    find_wrong_line,
    keep_allowed,
    proofs_valid,
    result,
    runner_answered,
    runner_failed,
    runner_valid,
    save_answers,
    save_proofs,
    save_runner,
    tests_barred,
    tests_recorded,
)
from .side import SideError, git, not_clean, quoted, said, slug_of, unsettled
from .tests_of import PROGRAM, answers_of_now, label, learned, list_all, of_clone, wherever, with_config

ENTER = re.compile(r'gate --merge \S+ (?P<sha>[0-9a-f]{40})')
AUDIT = re.compile(r'^audit: (?P<path>\S+)$', re.MULTILINE)
LISTS = section('merge')


def tail(done):
    """The end of what a command printed."""
    return '\n'.join(said(done).splitlines()[-LISTS['linesOfRefusal'] :])


def target(side, clone):
    """The remote branch a clone goes into."""
    return f'origin/{side.base_of(clone)}'


def changed(side, clone):
    """The paths a clone brings."""
    return git(clone, 'diff', '--name-only', f'{target(side, clone)}...HEAD').splitlines()


def only_requests(side, clone):
    """Whether a clone brings only plans and requests of the custom layer."""
    return os.path.basename(clone) == side.config['custom'] and all(
        map(any_of(LISTS['requestFolders'], after='/').match, changed(side, clone))
    )


def brought_focus(side, clone):
    """The project of the request a clone brings, when that is all it brings; else ''."""
    if not only_requests(side, clone):
        return ''
    with open(os.path.join(clone, 'requests', 'index.json'), encoding='utf-8') as file:
        items = json.load(file)['items']
    paths = changed(side, clone)
    return next((item.get('focus', '') for item in items if item['path'].partition('/')[2] in paths), '')


def find_work(side, run):
    """The next work of this session not merged yet; after the last one, the order the person gave ends."""
    done = side.run(*side.config['sessionClones'], '--session', run['session'])
    if done.returncode:
        raise SideError(said(done))
    entered = run['data'].get('entered', [])
    ready = [entry['clone'].split('/', 1) for entry in json.loads(done.stdout)['clones']]
    works = sorted({work for work, _clone in ready if work not in entered})
    if not works:
        if not entered:
            return result('none')
        side.ask('gate', '--end-order')
        return result('all-merged', next=next_request.of(side, run['data'].get('focus', '')))
    if run['text'].strip():
        return result('refused', why='/merge takes no argument: the person types it alone')
    open_ones = {entry['path']: entry for entry in side.works() if entry['work'] == works[0]}
    clones = [path for path in open_ones if [works[0], os.path.basename(path)] in ready]
    recorded = next((entry['request'] for entry in open_ones.values() if entry.get('request')), '') or ''
    name = os.path.basename(recorded)[:-3]
    focus = side.item('request', name)['item'].get('focus') if name else brought_focus(side, clones[0])
    branch = open_ones[clones[0]]['branch']
    if any_of(LISTS['notItsBranches']).match(branch):
        why = f'{works[0]}: {branch} is a fix of a version: the person types /bugfix --merge'
        return result('refused', why=why)
    data = {'work': works[0], 'clones': clones, 'branch': branch, 'name': name}
    return result('work', **data, focus=focus or os.path.basename(clones[0]).replace('--', '/'))


def check_steps(side, run):
    """Every step of the request is done, as the remote has them."""
    behind = catch_up(side)
    if not run['data']['name'] or len(side.steps(run['data']['name'])) < 2:
        return result('ready')
    done = side.ask('index', 'steps-left', run['data']['name'])
    if done.returncode != 1:
        return result('ready')
    return result('steps-left', why='\n'.join(filter(None, [said(done), behind])))


def bring_base(side, run):
    """The branch each clone goes into, brought into it, once none holds a loose change: git merge would refuse only one
    it had to overwrite, and mix any other."""
    loose = unsettled(run['data']['clones'])
    if loose:
        return result('unsettled', unsettled=loose)
    for clone in run['data']['clones']:
        name = side.name_of(clone)
        git(clone, 'fetch', '-q', 'origin')
        done = side.ask('run', name, '--', 'git', 'merge', '--no-edit', target(side, clone))
        if done.returncode:
            if not git(clone, 'ls-files', '--unmerged'):
                raise SideError(said(done))
            return result('conflict', why=tail(done))
    return result('updated')


def bases(side, run):
    """Where the change of each clone starts: the branch it goes into."""
    return {clone: target(side, clone) for clone in run['data']['clones']}


def asked_open(side, run):
    """The tests the person asked for that their flow may have left with no proof: it went outside, or did not end. No
    changed file has to lead to one, so the list of the work would miss it. The last flow with a test decides, and a
    file that is not there any more is no test."""
    clones, found = run['data']['clones'], {}
    now = {os.path.basename(clone): clone for clone in clones}
    for past in ending.flows_of(side, [run['data']['work']]):
        still = bool(past.get('outside')) or past['state'] != END
        for name in as_list(past['data'].get('asked_tests', [])):
            for clone, test in wherever(as_list(past['data'].get('clones', [])), name):
                at = now.get(os.path.basename(clone))
                if at and (' ' in test or os.path.isfile(os.path.join(at, test))):
                    found[label(clones, at, test)] = still
    return [name for name, still in found.items() if still]


def list_tests(side, run):
    """The tests of all the work not proven yet, with the ones asked for that no flow proved."""
    verdict, data = list_all(side, run['data']['clones'], bases(side, run), run['skill'], asked_open(side, run))
    return result(verdict, **data, failures=[])


def test_option(side, run, clone):
    """How the gate knows the tests: documents have none; else that nothing is left to run on this content."""
    if all(map(any_of(LISTS['documents']).search, changed(side, clone))) or only_requests(side, clone):
        return ['--docs-only']
    control = side.path(side.config['changeControl'])
    line = [sys.executable, '-I', '-B', PROGRAM, 'left', '--repo', clone, '--data', side.data]
    line += with_config(side, clone)
    line += [
        word for test in of_clone(run['data']['clones'], clone, asked_open(side, run)) for word in ('--asked', test)
    ]
    return ['--test', quoted(*line, '--change-control', control, '--base', target(side, clone), '--by', run['skill'])]


def check(side, run):
    """The first phase of the gate, on each clone."""
    shas, notes, audits = {}, [], []
    for clone in run['data']['clones']:
        done = side.ask('gate', side.name_of(clone), *test_option(side, run, clone))
        found = ENTER.search(said(done))
        if done.returncode or not found:
            return result('failed', message=tail(done))
        shas[clone] = found['sha']
        audits += [side.path(one['path']) for one in AUDIT.finditer(said(done))]
        notes += [line for line in said(done).splitlines() if line.startswith('WARNING')]
    titles = [title for clone in shas for title in ending.made(clone, target(side, clone))]
    return result('passed', shas=shas, notes=notes, audits=audits, titles=titles)


def find_range(side, run):
    """What the review of the merge covers."""
    data, ranges = run['data'], []
    life = data['name'] and len(side.steps(data['name'])) > 1
    for clone, sha in data['shas'].items():
        if not life:
            ranges.append(f'{clone}: {target(side, clone)}..{sha}')
            continue
        said_range = side.must('step', 'range', side.name_of(clone))
        if 'nothing to review' not in said_range:
            ranges.append(f'{clone}: {said_range.strip()}')
    unseen = [*as_list(data.get('not_mutated', [])), *as_list(data.get('broken', []))]
    # with no step, no review saw the answers a request gave to the errors that survived in it: this one does
    explained = as_list(data.get('explained', []))
    if not life:
        explained = answers_of_now(side, data['clones'], bases(side, run), run['skill'], explained)
    more = {'explained': explained, 'unseen': sorted(set(unseen))}
    if unseen:
        whole = [f'{clone}: {target(side, clone)}..{sha}' for clone, sha in data['shas'].items()]
        return result('unseen', range=ranges or whole, **more)
    return result('range', range=ranges, **more) if ranges else result('nothing')


def enter(side, run):
    """The second phase of the gate, on each clone: only on the order the person typed in this session."""
    entered = []
    for clone, sha in run['data']['shas'].items():
        done = side.ask('gate', '--merge', side.name_of(clone), sha)
        if done.returncode:
            return result('moved' if 'moved after phase 1' in said(done) else 'refused', why=tail(done))
        entered.append(f'{side.name_of(clone)} at {sha[:12]}')
    return result('entered', commits=run['data'].get('commits', []) + entered)


def draft_of(side, clones):
    """The draft of the free text that made these clones: (its path, the text), empty when no flow made them."""
    from .store import Store

    for past in Store(side.data).all():
        if past['data'].get('draft') and set(as_list(past['data'].get('clones', []))) & set(clones):
            return past['data']['draft'], past['text']
    return '', ''


def find_record(side, run):
    """The request the work ran, or the file its text gets now, already concluded."""
    data, outside = run['data'], ending.outside_of(side, [run['data'].get('work')])
    if data['name']:
        return result('request', request=side.item('request', data['name'])['item']['path'], outside=outside)
    if all(only_requests(side, clone) for clone in data['clones']):
        return result('docs')
    draft, text = draft_of(side, data['clones'])
    name = f'{datetime.date.today()}-{slug_of(data["branch"].partition("/")[2])}'
    path = f'{side.config["custom"]}/requests/to-do/{name}.md'
    return result('draft', name=name, request=path, draft=draft, words=text, outside=outside)


def publish_config(side, clones):
    """What the work learned of the tests of its projects, into the configuration of the workspace: committed in the
    custom layer and pushed, that file alone."""
    custom, target_file = side.path(side.config['custom']), side.path(side.config['testsConfig'])
    source = learned(side, clones[0])
    for project, part in tests_config.read(source).items():
        tests_config.keep(target_file, project, part)
    path = os.path.relpath(target_file, custom)
    if not os.path.isfile(target_file) or not git(custom, 'status', '--porcelain', '--', path):
        return
    message = ['-m', 'chore(tests): what a work learned of its tests', '-m', '- How a file or a folder is proven']
    git(custom, 'add', '--', path)
    git(custom, 'commit', '-q', *message, '-m', side.config['commit']['last'], '--', path)
    git(custom, 'push', '-q')


def record(side, run):
    """The request as delivered; one with no entry gets it now, and goes straight from to-do to dev."""
    data = run['data']
    if side.item('request', data['name']) is None:
        fields = [f'summary={data["summary"]}', f'keywords={json.dumps(as_list(data["keywords"]))}']
        fields += [f'focus={data["focus"]}', f'type={data["branch"].partition("/")[0]}', 'ready=true']
        side.must('index', 'add', 'request', data['name'], *fields)
    publish_config(side, data['clones'])
    for clone in data['clones']:
        side.must('merged', side.name_of(clone), '--request', data['name'])
    title = f'chore(requests): merged {data["name"]} into '
    probe = ending.moved(side, 'merge', 'merge-dev', data['name'], title)
    return result(
        'recorded',
        moved=[*as_list(data.get('moved', [])), data['name']],
        probes=[*as_list(data.get('probes', [])), *filter(None, [probe])],
    )


def close_work(side, run):
    """The work closed; one that still holds something stays, and is said."""
    data = run['data']
    into = side.base_of(data['clones'][0])
    kept = {
        'made': [*as_list(data.get('made', [])), *as_list(data.get('titles', []))],
        'delivered': [*as_list(data.get('delivered', [])), f'{data["name"] or data["branch"]} → {into}'],
        'footers': [*as_list(data.get('footers', [])), ending.of_work(side, data['work'])],
    }
    done = side.ask('close', data['work'])
    notes = [f'{data["work"]} stays open: {tail(done)}'] if done.returncode else []
    return result('closed', entered=data.get('entered', []) + [data['work']], open=data.get('open', []) + notes, **kept)


def ending_of(side, run):
    """The end of the merge: the name of the session, and the board with the telemetry of each work."""
    data = run['data']
    moved = as_list(data.get('moved', []))
    names = ending.renamed(side, run, 'closed')
    if not names and moved:
        names = ending.renamed(side, run, 'closed', '--request', moved[0])
    if 'held' in names:
        return result('held', **names)
    values = {
        'title': '; '.join(as_list(data['delivered'])),
        'commits': '; '.join(as_list(data['commits'])),
        'outside': '; '.join(ending.outside_of(side, as_list(data.get('entered', [])))),
        'requests': '; '.join(f'{name} → dev' for name in moved),
        'open': '; '.join(as_list(data.get('open', []))),
        'next': data['next'],
    }
    board = ending.board('merge', values, *as_list(data['footers']))
    return result('ready', board=board, earlier=ending.earlier(side, run), **names)


def changelog_written(side, run):
    """A changelog changed in each clone that is not only documents, and all is committed."""
    for clone in run['data']['clones']:
        if not any(path.endswith('CHANGELOG.md') for path in changed(side, clone)):
            return f'{clone}: no CHANGELOG.md changed'
    return '\n'.join(filter(None, map(not_clean, run['data']['clones'])))


def answers_valid(side, run):
    """Every survivor has its answer; one with a better test runs again, on what is committed."""
    return answers_given(side, run) or clone_clean(side, run)


def qa_found_none(_side, run):
    """What the qa answered holds no blocker: one is corrected, or goes to the person, never past them."""
    blockers = [line for line in as_list(run['data']['qa']) if any_of(LISTS['blocker']).search(line)]
    return f'the qa found a blocker: weak, or need-person: {blockers[0]}' if blockers else ''


def execution_written(side, run):
    """The file of the request says what was done."""
    path = side.path(run['data']['request'])
    if not os.path.isfile(path):
        return f'{path} does not exist'
    with open(path, encoding='utf-8') as file:
        return '' if '\n## Execution' in file.read() else f'{path} has no section "## Execution"'


ACTS = {
    'find-work': find_work,
    'check-steps': check_steps,
    'bring-base': bring_base,
    'list-tests': list_tests,
    'find-wrong-line': find_wrong_line,
    'find-waiting': find_waiting,
    'save-runner': save_runner,
    'save-proofs': save_proofs,
    'save-answers': save_answers,
    'keep-allowed': keep_allowed,
    'check': check,
    'find-range': find_range,
    'enter': enter,
    'find-record': find_record,
    'record': record,
    'close-work': close_work,
    'ending': ending_of,
}
PROOFS = {
    'clone-clean': clone_clean,
    'changelog-written': changelog_written,
    'tests-recorded': tests_recorded,
    'tests-barred': tests_barred,
    'allowed-barred': allowed_barred,
    'runner-failed': runner_failed,
    'runner-answered': runner_answered,
    'runner-valid': runner_valid,
    'proofs-valid': proofs_valid,
    'answers-valid': answers_valid,
    'execution-written': execution_written,
    'qa-found-none': qa_found_none,
}


def commands(side):
    """What to run or write for each action a step authorizes."""
    return {
        'write-clone': 'any file of the clones',
        'write-request': 'the file of the request',
        'read-diff': f'{side.entry} diff {{token}} [<path>]...',
        'record-agent': ending.agent_lines(side),
        'prove': f'{side.entry} prove {{token}}',
        'run-test': f'{side.entry} test {{token}} "<test>"',
        'commit': commit_message.commands(side.entry, side.config['commit']),
    }
