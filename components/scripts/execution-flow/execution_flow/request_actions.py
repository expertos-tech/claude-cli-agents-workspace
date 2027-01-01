"""The actions of /request on a real workspace: what the program does alone (ACTS) and what a result has to prove
(PROOFS), each a function of the side and the run (see machine.py)."""

import datetime
import os
import re

from . import asks, commit_message, contradictions, ending, next_request
from .commit_message import sample
from .config import any_of, section
from .machine import TIME, as_list
from .several import PRINTED, many
from .side import SideError, git, not_clean, quoted, said, slug_of, unsettled
from .store import Store
from .tests_of import (
    answers_of_now,
    answers_wrong,
    errors_of,
    keep_answers,
    keep_proofs,
    keep_runners,
    lines_that_failed,
    list_all,
    not_barred,
    not_passed,
    proofs_wrong,
    ran_and_failed,
    runner_wrong,
    still_listed,
    waiting_for,
)

CONFLICT = 3  # the exit of step start with a conflict to resolve, and of a Docker copy whose network collides
HELD = 3  # the exit of index eligible for a request held by its order, which the person may start anyway
NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]*')
DATED = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}-')  # a name of the index starts so: never the first word of a text


def result(verdict, /, **data):
    """The answer of an act."""
    return {'result': verdict, 'data': data}


# what the program does


def identify(side, run):
    """What was typed: an option, nothing, a name of the index (alone, or with the person's instructions after it), a
    path, or a text."""
    words = run['text'].split()
    if words[:1] == ['--status']:
        return result('status')
    if words[:1] == ['--drop'] and len(words) > 1:
        rest, _by, substitute = ' '.join(words[2:]).partition('--by ')
        return result('drop', name=words[1], reason=rest.strip(), by=substitute.strip())
    if not words:
        words = ['.work/request.md']
    first, more = words[0], ' '.join(words[1:])
    if '/' in first:
        if more:
            return result('text')
        found = os.path.isfile(side.path(first))
        return result('file', file=first) if found else result('not-found', name=first)
    if not NAME.fullmatch(first):
        return result('text')
    name = first[:-3] if first.endswith('.md') else first
    shown = side.item('request', name)
    if shown is None:
        return result('not-found', name=first) if not more or DATED.match(name) else result('text')
    behind = catch_up(side)
    shown = side.item('request', name) or shown
    status = shown['item']['status']
    data = {'name': name, 'request': shown['item']['path'], 'status': status, 'type': shown['item'].get('type', 'feat')}
    data['repos'] = [repo['name'] for repo in shown['item'].get('repos', [])]
    data['behind'] = behind
    verdict = {'to-do': 'name-to-do', 'doing': 'name-doing'}.get(status, 'name-finished')
    if more and verdict != 'name-finished':
        return result('instructions', instructions=more, **data)
    return result(verdict, **data)


def check_instructions(side, run):
    """The step and the branch the person's instructions name, against the index and the remote: refused with why, a
    step out of the order of the index for the person to decide, or the way of the request's status."""
    data = run['data']
    found = contradictions.find(data.get('instructions', ''), contradictions.load())
    if found and not any(past.get('state') == 'ask-instruction-rules' for past in run.get('history', [])):
        return result('contradictions', contradictions=contradictions.named(found))
    wanted, branch = data.get('wanted_step'), data.get('wanted_branch')
    if wanted:
        shown = side.item('request', data['name'])
        steps = {step['id']: step for step in shown['item'].get('steps', [])}
        if wanted not in steps:
            return result('refused', why=f'the request has no step {wanted}: {", ".join(steps) or "no steps"}')
        if steps[wanted]['status'] == 'done':
            return result('refused', why=f'{wanted} is done, and a step done never runs again')
        if wanted != shown.get('next'):
            return result('ask-step', current=shown.get('next'))
    if branch:
        why = branch_refused(side, data, branch)
        if why:
            return result('refused', why=why)
    return route(side, run)


def branch_refused(side, data, branch):
    """Why the branch the instructions name cannot hold this request; '' when it can: it is on the remote of each
    repository of the request, no other request's work holds it, and this request's work is open on no other."""
    for repo in data['repos']:
        folder = side.path(side.config['projects'], side.repo(repo))
        if not git(folder, 'ls-remote', '--heads', 'origin', branch, check=False):
            return f'{branch} is not on the remote of {repo}'
    mine = f'/{data["name"]}.md'
    for entry in side.works():
        request = entry.get('request') or ''
        if entry['branch'] == branch and request and not request.endswith(mine):
            return f'{branch} holds the work of another request: {request}'
        if entry['branch'] != branch and request.endswith(mine):
            return f'the work of this request is open on {entry["branch"]}: close it, or name that branch'
    return ''


def route(side, run):
    """The way of the request's status."""
    return result(run['data']['status'])


def open_clone(side, run):
    """The clones of a free text or of a file: no request is recorded."""
    data = run['data']
    branch = f'{data.get("type", "feat")}/{slug_of(data["words"])}'
    verdict, given = side.open(branch, as_list(data['repos']))
    return result(verdict, **given, **ending.named(side, 'summary', data['words']))


def check_eligible(side, run):
    """Whether the index lets the request start."""
    done = side.ask('index', 'eligible', run['data']['name'])
    if done.returncode == 0:
        return result('eligible', why=[line for line in said(done).splitlines() if line.startswith('warning:')])
    return result('held' if done.returncode == HELD else 'refused', why=said(done))


def branch_of(data):
    """The branch of a request of the index."""
    return f'{data.get("type", "feat")}/{slug_of(re.sub(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}-", "", data["name"]))}'


def check_rules(side, run):
    """A request written before a rule, or a file written by hand, never met the check of /new-request."""
    with open(side.path(run['data'].get('request') or run['data']['file']), encoding='utf-8') as file:
        found = contradictions.find(file.read(), contradictions.load())
    return result('contradictions', contradictions=contradictions.named(found)) if found else result('clean')


def open_request(side, run):
    """The clones of a request, which goes to doing."""
    options = ['--request', run['data']['name']]
    if any(past['result'] == 'start-anyway' for past in run['history']):
        options.append('--start-anyway')
    branch = run['data'].get('wanted_branch')
    options += ['--resume'] if branch else []
    verdict, given = side.open(branch or branch_of(run['data']), as_list(run['data']['repos']), *options)
    if verdict == 'opened':
        given['request'] = side.item('request', run['data']['name'])['item']['path']
    return result(verdict, **given)


def find_work(side, run):
    """The open work of a request in doing, for who shows it: (the work, its clones)."""
    path = f'/{run["data"]["name"]}.md'
    found = [entry for entry in side.works() if (entry.get('request') or '').endswith(path)]
    return found[0]['work'] if found else '', found


def others_on(side, run):
    """The flows of other sessions that worked on the same request in the last hours, one line each."""
    since = datetime.datetime.now(datetime.timezone.utc)
    since = (since - datetime.timedelta(hours=section('resume')['otherSessionHours'])).strftime(TIME)
    found = []
    for one in Store(side.data).all():
        last = one['history'][-1]['at'] if one.get('history') else one['started']
        same = one['data'].get('name') == run['data']['name'] and one['session'] != run.get('session')
        if same and one['state'] != 'end' and not one.get('left') and last >= since:
            found.append(f'a flow of another session is at {one["state"]}, since {last}')
    return found


def find_progress(side, run):
    """What is known of a request in progress: to ask the person only when they want it started over, or when another
    session is on it."""
    work, clones = find_work(side, run)
    lines = []
    for entry in clones:
        last = git(entry['path'], 'log', '-1', '--format=%h %cs %s')
        lines.append(
            f'{entry["path"]}: branch {entry["branch"]}, last commit {last}, '
            f'{entry["uncommitted"]} not committed, {entry["not_pushed"]} not pushed'
        )
    repos = [os.path.basename(entry['path']).replace('--', '/') for entry in clones]
    branch = clones[0]['branch'] if clones else run['data'].get('wanted_branch') or branch_of(run['data'])
    asked, busy = run['data'].get('start_over'), others_on(side, run)
    lines = [*(lines or ['no clone']), *busy, *([f'the person asks to start over: {asked}'] if asked else [])]
    given = {'work': work, 'branch': branch, 'repos': repos or run['data']['repos'], 'progress': lines}
    return result('ask' if asked or busy else 'found', **given)


def resume(side, run):
    """The clones of the branch of a request in doing, again."""
    data = run['data']
    options = ['--request', data['name']] + (['--work', data['work']] if data['work'] else ['--resume'])
    verdict, given = side.open(data['branch'], as_list(data['repos']), *options)
    return result(verdict, **given)


def start_over(side, run):
    """Gives up the work of a request and opens a new clone of the same branch."""
    data = run['data']
    if data['work']:
        done = side.ask('close', data['work'], '--discard', '--start-over')
        if done.returncode:
            return result('refused', why=said(done))
    verdict, given = side.open(data['branch'], as_list(data['repos']), '--request', data['name'])
    return result(verdict, **given)


def find_step(side, run):
    """The first step not done, as the remote has it; a request with one step is recorded here, with no life of a
    step."""
    behind = catch_up(side)
    shown = side.item('request', run['data']['name'])
    steps = shown['item'].get('steps', [])
    if not steps:
        return result('no-steps')
    current = next((step for step in steps if step['id'] == shown.get('next')), None)
    if current is None:
        return result('all-done')
    data = {'step': current['id'], 'effort': current.get('effort', ''), 'profile': current.get('profile', [])}
    data['behind'] = behind
    if len(steps) > 1:
        return result('step', **data)
    if current['status'] == 'pending':
        side.must('index', 'set', run['data']['name'], '--step', current['id'], 'status=doing')
    return result('no-steps', **data)


def start_step(side, run):
    """The base brought in, and the step recorded as started. Refused, with nothing done: what is loose in the clones
    is for the session to settle. A step already started goes on with its work open."""
    done = side.ask('step', 'start', run['data']['work'])
    if done.returncode == CONFLICT:
        return result('conflict', why=said(done))
    if done.returncode:
        return held(run, done)
    return result('started', behind=catch_up(side))


def held(run, done):
    """The answer of a step whose command was refused: the clones to settle; SideError when they hold nothing loose."""
    loose = unsettled(run['data']['clones'])
    if not loose:
        raise SideError(said(done))
    return result('unsettled', unsettled=loose)


def starts(side, run):
    """Where the change of each clone starts: {clone: (the branch it goes into, the base of the current step or that
    branch, the titles of the commits of the step made before its base)}. Those came after the last of the other steps
    done, as the clone was settled for this one to start, and are its own once it is done too."""
    data, given = run['data'], {}
    steps = side.steps(data['name']) if data.get('step') and data.get('name') else []
    for clone in data['clones']:

        def shas(field, step, clone=clone):
            """What the record of a step keeps of this clone."""
            named = os.path.basename(clone).replace('--', '/')
            return [one['sha'] for one in step.get(field, []) if one['name'].replace('--', '/') == named]

        into = f'origin/{side.base_of(clone)}'
        base = next((sha for step in steps if step['id'] == data['step'] for sha in shas('base', step)), into)
        others = [sha for step in steps if step['id'] != data['step'] for sha in shas('sha', step)]
        ended = [sha for sha in others if git(clone, 'cat-file', '-t', sha, check=False)]
        line = ('log', '--reverse', '--no-merges', '--format=%s', base, '--not', into, *ended)
        given[clone] = into, base, git(clone, *line, check=False).splitlines()
    return given


def bases(side, run):
    """The base of the current step in each clone; the branch it goes into with no step, or with commits of the step
    before that base, which a list from it would leave out."""
    return {clone: into if before else base for clone, (into, base, before) in starts(side, run).items()}


def find_asks(side, run):
    """What the words of the person ask for besides the change, not answered yet."""
    found = asks.left(side, run)
    return result('some' if found else 'none', asks=[f'{number}. {one}' for number, one in enumerate(found, 1)])


def save_asks(_side, run):
    """Keeps what was asked for, and goes on where the work was: a test asked for after the change runs at once."""
    kept = asks.kept(run)
    states = [past['state'] for past in run['history']]
    came = next((one for one in reversed(states) if one not in ('name-asks', 'ask-person')), '')
    if came in ('find-asks', 'implement'):
        return result('implement', **kept)
    if set(kept['asked_tests']) - set(run['data'].get('asked_tests', [])):
        return result('tests', **kept)
    return result('copy' if came == 'ask-warnings' else 'deliveries', **kept)


def list_tests(side, run):
    """The tests of what changed and the ones that were asked for, less what was left with no proof: a test a protection
    barred, and what a step over its limit did not settle."""
    asked, without = (run['data'].get(name, []) for name in ('asked_tests', 'unproven'))
    verdict, data = list_all(side, run['data']['clones'], bases(side, run), run['skill'], asked, without)
    return result(verdict, **data, failures=[])


def save_answers(side, run):
    """Keeps why each survivor answered with none does not matter; the others run again with their better test."""
    data = run['data']
    said_now = keep_answers(side, many(data['answers']), as_list(data['survivors']))
    return result('saved', explained=[*as_list(data.get('explained', [])), *said_now])


def save_runner(side, run):
    """Keeps how one test file of the project runs, for this request and the next ones."""
    keep_runners(side, run['data']['clones'], many(run['data']['runner']))
    return result('saved')


def find_wrong_line(side, run):
    """The lines that say how the project runs its tests and tools and made the ones that failed: each needs another."""
    names, lines, guessed = lines_that_failed(side, run['data']['clones'], as_list(run['data'].get('failures', [])))
    return result('found', no_runner=names, wrong_line=lines, guessed=guessed)


def save_proofs(side, run):
    """Keeps how the files no pattern reaches are proven, for this request and, from its merge on, the next ones."""
    lines = many(run['data']['proofs'])
    keep_proofs(side, run['data']['clones'], lines)
    return result('saved', learned=sorted({*run['data'].get('learned', []), *lines}))


def find_waiting(side, run):
    """The tests that wait for a barred one, whoever said it is barred."""
    return result('found', waiting=waiting_for(side, run['data']['clones'], as_list(run['data']['barred'])))


def leave(verdict, run, names, why):
    """These out of the list, with no proof: one note for the board, and the merge lists them again."""
    notes = [f'not proven, for the merge: {", ".join(names)}: {why}'] if names else []
    return {**result(verdict, unproven=sorted({*run['data'].get('unproven', []), *names})), 'outside': notes}


def leave_barred(side, run):
    """The barred tests with what waits for them, but the errors put in the code: they wait for it no more
    (flow-tests.py --without), and run."""
    barred, clones = as_list(run['data']['barred']), run['data']['clones']
    waiting = [name for name in waiting_for(side, clones, barred) if name not in errors_of(side, clones)]
    why = f'a protection barred it, or what it waits for: {"; ".join(as_list(run["data"].get("refusal", [])))}'
    return leave('left', run, [*barred, *waiting], why)


def leave_unproven(side, run):
    """What a step did not settle: the tests that failed with what waits for them, the line of a check, the files with
    no test, or the errors put in the code."""
    data, clones, last = run['data'], run['data']['clones'], run['history'][-1]
    limited = 'fix' if (last['state'], last['result']) == ('fix', 'leave') else run.get('limited', 'fix')
    if limited == 'choose-tests':
        names = as_list(data.get('not_tested', []))
    elif limited == 'survivors':
        names = errors_of(side, clones)
    else:
        failures = as_list(data.get('failures', []))
        names = [*failures, *waiting_for(side, clones, failures)] or as_list(data.get('message', []))
    return leave('left', run, names, data.get('why') or f'over the limit of {limited}')


def keep_allowed(_side, run):
    """The barred tests the person said yes to, which run as they are from now on (workspace-flow.py, by_record)."""
    names = [*run['data'].get('allowed', []), *as_list(run['data']['allow'])]
    return result('kept', allowed=sorted(set(names)))


def has_life(side, run):
    """Whether the request has more than one step: each one with its review, its stop and its record."""
    name = run['data'].get('name')
    return bool(name) and len(side.steps(name)) > 1


def find_failed(side, run):
    """The tests that failed, which run again alone before the list. One the correction took away, or whose files it
    renamed, could never pass: the list is made again."""
    failures = as_list(run['data'].get('failures', []))
    return result('some' if failures and still_listed(side, run['data']['clones'], failures) else 'none')


def find_review(side, run):
    """The range of the review of a step."""
    if not has_life(side, run):
        return result('no-steps')
    heads = [git(clone, 'rev-parse', 'HEAD') for clone in run['data']['clones']]
    reviews = [past['result'] for past in run['history'] if past['state'] == 'review']
    if reviews[-1:] == ['approved'] and heads == run['data'].get('reviewed'):
        return result('reviewed')
    ranges = [side.must('step', 'range', side.name_of(clone)) for clone in run['data']['clones']]
    # a step answered in one session and reviewed in another keeps its answers for the review
    explained = as_list(run['data'].get('explained', []))
    explained = answers_of_now(side, run['data']['clones'], bases(side, run), run['skill'], explained)
    return result('step', range='\n'.join(ranges).strip(), reviewed=heads, explained=explained)


def next_of(side, run):
    """The next request of the group of projects of this one."""
    data = run['data']
    item = side.item('request', data['name'])['item'] if data.get('name') else {}
    return next_request.of(side, item.get('focus') or side.repo(as_list(data['repos'])[0]))


def find_copy(side, run):
    """Whether a clone has something to publish on Docker, for the person to try."""
    names = section('copy')['files']
    some = any(os.path.isfile(os.path.join(clone, name)) for clone in run['data']['clones'] for name in names)
    return result('some') if some else result('none', copy='')


def no_copy(_side, _run):
    """The person goes on with nothing published."""
    return result('none', copy='not published: the check of the Docker networks')


def publish(side, run):
    """The Docker copy of each clone, or the project run without Docker: (the result of the step, what it gives)."""
    rule, lines, command = section('copy'), [], 'playground' if run['state'] == 'run-without-docker' else 'up'
    for clone in run['data']['clones']:
        done = side.ask(command, side.name_of(clone))
        if done.returncode == CONFLICT:
            return 'network', {'why': said(done)}
        if done.returncode and rule['none'] not in said(done):
            return 'failed', {'why': '\n'.join(said(done).splitlines()[-section('merge')['linesOfRefusal'] :])}
        shown = any_of(rule['linesShown'])
        lines += [line for line in said(done).splitlines() if shown.search(line) and not done.returncode]
    return ('published' if lines else 'none'), {'copy': '; '.join(lines)}


def find_delivery(side, run):
    """What was asked to publish or deploy and nobody read back yet. What the last delivery proved is kept, with its
    commit, and what the person saw there by themselves; what they asked for meanwhile is named first."""
    data = run['data']
    heads = ', '.join(git(clone, 'rev-parse', '--short=12', 'HEAD') for clone in data['clones'])
    proven = [
        *as_list(data.get('proven', [])),
        *(f'{one} ({heads})' for one in many(data.get('delivered', []), PRINTED)),
    ]
    if data.get('confirmed'):
        seen = f'{asks.ARROW}confirmed by the person: {data["confirmed"]}'
        proven += [one + seen for one in asks.waiting({**data, 'proven': proven})]
    found = asks.left(side, run)
    if found:
        return result('unnamed', proven=proven, asks=[f'{number}. {one}' for number, one in enumerate(found, 1)])
    to_deliver = asks.waiting({**data, 'proven': proven})
    return result('some' if to_deliver else 'none', proven=proven, to_deliver=to_deliver)


def give_up(_side, run):
    """The deliveries the person no longer wants, with their words."""
    data, gone = run['data'], asks.waiting(run['data'])
    kept = [one for one in as_list(data.get('deliveries', [])) if one not in gone]
    said_so = [f'{one}: given up by the person: {data["given_up"]}' for one in gone]
    return result('none', deliveries=kept, to_deliver=[], not_delivered=said_so)


def leave_open(_side, run):
    """The end of the session with the work open: what is left of it, for its board."""
    data = run['data']
    left = [f'not delivered: {one}' for one in asks.waiting(data)] or as_list(data.get('criteria', []))
    return result('left', left=f'{data.get("step") or "the work"} stays open: {"; ".join(left)}')


def delivered_all(run):
    """SideError with a delivery nobody read back: such a work is never recorded as done."""
    left = asks.waiting(run['data'])
    if left:
        raise SideError(f'not recorded as done, nobody read back: {"; ".join(left)}')


def made(side, run):
    """The titles of the commits of the step, or of the work with no step, in every clone."""
    found = starts(side, run).items()
    return [title for clone, (_into, base, before) in found for title in [*before, *ending.made(clone, base)]]


def ending_of(side, run):
    """The end of the work: the name of the session, the prompts kept, and the board with its telemetry."""
    data = run['data']
    names = ending.renamed(side, run, 'done')
    if 'held' in names:
        return result('held', **names)
    ending.prompts_kept(side)
    name, clones = data.get('name', ''), data.get('clones', [])
    commits = [
        f'{os.path.basename(one)}, {data["branch"]} at {git(one, "rev-parse", "--short=12", "HEAD")}' for one in clones
    ]
    left = data.get('left', '')
    path = side.item('request', name)['item']['path'] if name else data.get('draft') or data.get('file', '')
    values = {
        'title': ' — '.join(filter(None, [name or data['branch'], data.get('step', '')])),
        'commits': '; '.join(commits),
        'copy': data.get('copy', ''),
        'delivered': '; '.join([*as_list(data.get('proven', [])), *data.get('not_delivered', [])]),
        'outside': '; '.join(run.get('outside', [])),
        'left': left or '<what was asked and not done, with why>',
        'request': path,
        'next': f'Next step: /request {name}' if left and name else 'Approved: /merge',
        'discard': f'{quoted(*side.config["command"])} close {data["work"]} --discard',
        'then': data.get('next') or next_of(side, run),
    }
    telemetry = ending.of_work(side, data['work'], '--since', run['started'])
    title = f'chore(requests): start {name}'
    probe = ending.moved(side, 'request', 'start', name, title) if data.get('status') == 'to-do' else ''
    board = ending.board('request', values, telemetry)
    return result('ready', board=board, probe=probe, made=made(side, run), earlier=ending.earlier(side, run), **names)


def catch_up(side):
    """The checkout of the requests at its remote, where every move of a request goes first: '' when it is, or has no
    remote, else why not. The commands that move one leave it as it is while a file is open there, by any session; git
    moves nothing over such a file."""
    custom = side.path(side.config['custom'])
    if not git(custom, 'remote', check=False):
        return ''
    branch = git(custom, 'symbolic-ref', '-q', '--short', 'HEAD', check=False)
    for line in (['fetch', '-q', 'origin'], ['merge', '-q', '--ff-only', f'refs/remotes/origin/{branch}']):
        done = side.run('git', '-C', custom, *line)
        if done.returncode:
            return said(done)
    return ''


def find_record(side, run):
    """Where what was done is written: for a step, the file of the request in doing, where the remote has it."""
    delivered_all(run)
    if has_life(side, run):
        behind = catch_up(side)
        name = run['data']['name']
        in_doing = f'{side.config["custom"]}/requests/doing/{name}.md'
        path = in_doing if behind else side.item('request', name)['item']['path']
        return result('step', request=path, behind=behind, outside=run.get('outside', []))
    if run['data'].get('step'):
        side.must('index', 'set', run['data']['name'], '--step', run['data']['step'], 'status=done')
    where = 'draft' if run['data'].get('draft') else 'file'
    return result(where, next=next_of(side, run), outside=run.get('outside', []))


def finish_step(side, run):
    """The step recorded as done; what is left of the request. Never with a delivery nobody read back. What is loose in
    the clones goes back to the tests, the commit and the review first."""
    delivered_all(run)
    done = side.ask('step', 'done', run['data']['work'])
    if done.returncode:
        return held(run, done)
    behind = catch_up(side)
    left = side.ask('index', 'steps-left', run['data']['name'])
    left = said(left) if left.returncode == 1 else ''
    return result('recorded', left=left, behind=behind, next=next_of(side, run))


def drop_request(side, run):
    """The request to the archive."""
    data = run['data']
    line = ['drop', f'request:{data["name"]}']
    for option in ('reason', 'by'):
        line += [f'--{option}', data[option]] if data.get(option) else []
    done = side.ask(*line)
    return result('refused' if done.returncode else 'dropped', why=said(done))


# what a result has to prove


def draft_exists(side, run):
    """The draft is there, with the repositories and the type of its work."""
    if not os.path.isfile(side.path(run['data']['draft'])):
        return f'{side.path(run["data"]["draft"])} does not exist'
    return repos_exist(side, run)


def repos_exist(side, run):
    """Every repository named is one of the workspace."""
    wrong = side.repositories(as_list(run['data']['repos']))
    if wrong:
        return f'no repository of the workspace: {", ".join(wrong)}'
    kind = run['data'].get('type', 'feat')
    types = side.config['commit']['types']
    return '' if kind in types else f'{kind} is no type: {", ".join(types)}'


def draft_updated(side, run):
    """The draft was written after the last commit."""
    path = side.path(run['data']['draft'])
    last = max(int(git(clone, 'log', '-1', '--format=%ct')) for clone in run['data']['clones'])
    return '' if os.path.getmtime(path) >= last else 'the draft was not changed after the last commit'


def asks_named(side, run):
    """What each sentence asks for, in the words of the person, with a test that can run."""
    return asks.wrong(side, run)


def asks_of_the_person(side, run):
    """The same, from the answer of the person to a question, which is in no text."""
    return asks.wrong(side, run, of_the_person=True)


def read_back(side, run):
    """Each delivery was read back from where it went, by a command of the execution record."""
    try:
        return asks.not_read_back(side, run)
    except ValueError as error:
        return str(error)


def clone_changed(side, run):
    """Something changed since the start, or there is something to test or to deliver as it is."""
    if run['data'].get('asked_tests') or run['data'].get('deliveries'):
        return ''
    for clone, base in bases(side, run).items():
        start = git(clone, 'merge-base', 'HEAD', base)
        if git(clone, 'diff', '--name-only', start) or git(clone, 'ls-files', '--others', '--exclude-standard'):
            return ''
    return 'nothing changed in the clones'


def tests_of_step(run):
    """The tests of the step."""
    return as_list(run['data']['tests'] if run['state'] == 'test' else run['data'].get('failures', []))


def tests_recorded(side, run):
    """The tests of the step passed on the content of now."""
    return not_passed(side, run['data']['clones'], tests_of_step(run))


def answers_given(_side, run):
    """Every survivor has its answer, and no other is answered: one with a better test runs again in the list."""
    data = run['data']
    return answers_wrong(many(data['answers']), as_list(data['survivors']))


def runner_failed(side, run):
    """A test that failed ran by a line of the project, or by a command the flows guessed for its file: either may be
    what is wrong."""
    failures = as_list(run['data'].get('failures', []))
    if lines_that_failed(side, run['data']['clones'], failures)[0]:
        return ''
    return (
        'no test that failed ran by a line of the project or by a command the flows guessed for its file: it is the '
        'code'
    )


def runner_valid(_side, run):
    """The runner given runs one file, and holds every test with none."""
    data = run['data']
    old = as_list(data.get('wrong_line', []))
    guessed = as_list(data.get('guessed', []))
    return runner_wrong(data['clones'], many(data['runner']), as_list(data.get('no_runner', [])), old, guessed)


def runner_answered(side, run):
    """The person gave the command of a test that failed or waits for one: a runner that runs one file, and holds every
    test with none."""
    data = run['data']
    failures = as_list(data.get('failures', []))
    if not failures and not as_list(data.get('no_runner', [])):
        return 'no test failed and none waits for its command: this answer is for the step before, answered'
    guessed = lines_that_failed(side, data['clones'], failures)[2]
    return runner_valid(side, {**run, 'data': {**data, 'guessed': [*as_list(data.get('guessed', [])), *guessed]}})


def proofs_valid(_side, run):
    """Every file no pattern reaches has its test, which is there, or why it needs none."""
    data = run['data']
    return proofs_wrong(data['clones'], many(data['proofs']), as_list(data['not_tested']))


def tests_barred(side, run):
    """Each barred test printed the line of the protection, and the others of the step passed, or only wait for one
    and did not run."""
    names, given, clones = tests_of_step(run), as_list(run['data']['barred']), run['data']['clones']
    waiting = waiting_for(side, clones, given)
    unknown = [name for name in given if name not in names and not set(names) & set(waiting_for(side, clones, [name]))]
    if unknown:
        return f'not a test of this step: {", ".join(unknown)}'
    failed = ran_and_failed(side, clones, waiting)
    if failed:
        return (
            f'it ran on this content and did not pass, so it does not only wait: {", ".join(failed)}: failed, or '
            'barred too, with the line it printed'
        )
    others = [name for name in names if name not in given and name not in waiting]
    return not_barred(side, clones, given, as_list(run['data']['refusal'])) or not_passed(side, clones, others)


def allowed_barred(_side, run):
    """Only a test this step shows as barred is one the person may allow."""
    barred = as_list(run['data'].get('barred', []))
    others = [name for name in as_list(run['data']['allow']) if name not in barred]
    return f'not a barred test of this step: {", ".join(others)}' if others else ''


def clone_clean(_side, run):
    """Everything committed and pushed."""
    return '\n'.join(filter(None, map(not_clean, run['data']['clones'])))


def section_of_stop(side, run):
    """(why the section of the step is not on the remote of the requests, where the record of the step reads it; its
    text; the text of the request). Only its file counts: what other sessions have open in the same folder is theirs."""
    custom, heading = side.path(side.config['custom']), f'## Stopped — {run["data"]["step"]} — '
    path = os.path.relpath(side.path(run['data']['request']), custom)
    if git(custom, 'status', '--porcelain', '--', path):
        return f'{run["data"]["request"]}: its changes are not committed', '', ''
    branch = git(custom, 'symbolic-ref', '-q', '--short', 'HEAD', check=False)
    remote = f'refs/remotes/origin/{branch}'
    ahead = git(custom, 'rev-list', f'{remote}..HEAD', '--', path, check=False).split()
    if ahead:
        return f'{run["data"]["request"]}: not pushed: {" ".join(sha[:12] for sha in ahead)}', '', ''
    text = git(custom, 'show', f'{remote}:{path}', check=False)
    if heading not in text:
        return f'{run["data"]["request"]} has no section "{heading}<yyyy-mm-dd>"', '', text
    return '', re.split(r'^## |^---\s*$', text.rpartition(heading)[2], flags=re.MULTILINE)[0], text


def stop_written(side, run):
    """The section of the step is there, and says that each criterion the step covers is proven."""
    why, section, text = section_of_stop(side, run)
    if why:
        return why
    silent, still_open = asks.criteria_open(asks.step_of(text, run['data']['step']), section)
    if silent:
        return f'the section does not say of {", ".join(silent)}: "<criterion>: proven|pending|failed, <how or why>"'
    if still_open:
        return f'{", ".join(still_open)}: not proven, by the section: the result is open, and the person decides'
    return ''


def stop_names_the_open(side, run):
    """The section of the step is there, with every criterion it covers, proven or not."""
    why, section, text = section_of_stop(side, run)
    silent = [] if why else asks.criteria_open(asks.step_of(text, run['data']['step']), section)[0]
    return why or (f'the section does not say of {", ".join(silent)}' if silent else '')


def instructions_quoted(side, run):
    """Each step or branch read from the instructions comes with its words, and they are the person's."""
    text = ' '.join(run['data'].get('instructions', '').split())
    for value, quote in (('wanted_step', 'step_quote'), ('wanted_branch', 'branch_quote')):
        if not run['data'].get(value):
            continue
        words = ' '.join(str(run['data'].get(quote, '')).split())
        if not words or words not in text:
            return f'{value} needs {quote}: the words of the instructions that name it'
    if ' '.join(str(run['data'].get('start_over', '')).split()) not in text:
        return 'start_over: not the words of the instructions'
    return ''


ACTS = {
    'identify': identify,
    'check-instructions': check_instructions,
    'route': route,
    'open-clone': open_clone,
    'check-file': check_rules,
    'check-eligible': check_eligible,
    'check-rules': check_rules,
    'open-request': open_request,
    'find-progress': find_progress,
    'resume': resume,
    'start-over': start_over,
    'find-step': find_step,
    'start-step': start_step,
    'find-asks': find_asks,
    'save-asks': save_asks,
    'list-tests': list_tests,
    'save-answers': save_answers,
    'find-wrong-line': find_wrong_line,
    'find-waiting': find_waiting,
    'save-runner': save_runner,
    'save-proofs': save_proofs,
    'leave-barred': leave_barred,
    'leave-unproven': leave_unproven,
    'find-failed': find_failed,
    'find-review': find_review,
    'find-copy': find_copy,
    'no-copy': no_copy,
    'find-delivery': find_delivery,
    'give-up': give_up,
    'leave-open': leave_open,
    'find-record': find_record,
    'ending': ending_of,
    'finish-step': finish_step,
    'drop-request': drop_request,
}
PROOFS = {
    'instructions-quoted': instructions_quoted,
    'draft-exists': draft_exists,
    'repos-exist': repos_exist,
    'draft-updated': draft_updated,
    'clone-changed': clone_changed,
    'asks-named': asks_named,
    'asks-of-the-person': asks_of_the_person,
    'read-back': read_back,
    'tests-recorded': tests_recorded,
    'tests-barred': tests_barred,
    'answers-given': answers_given,
    'runner-failed': runner_failed,
    'runner-answered': runner_answered,
    'runner-valid': runner_valid,
    'proofs-valid': proofs_valid,
    'clone-clean': clone_clean,
    'clone-clean-and-pushed': clone_clean,
    'stop-written': stop_written,
    'stop-names-the-open': stop_names_the_open,
}


def commands(side):
    """What to run or write for each action a step authorizes."""
    custom = side.config['custom']
    message = sample(side.config['commit'], quote="'")
    publish = f'git -C {custom} commit {message} -- <path> && git -C {custom} push'
    return {
        'write-draft': f'{side.config["drafts"]}/<yyyy-mm-dd>-<words>.md',
        'write-clone': 'any file of the clones',
        'write-request': 'the file of the request',
        'read-diff': f'{side.entry} diff {{token}} [<path>]...',
        'prove': f'{side.entry} prove {{token}}',
        'run-test': f'{side.entry} test {{token}} "<test>"',
        'publish': f'{side.entry} copy {{token}}',
        'deliver': f'{quoted(*side.config["command"])} run <work>/<clone> -- <command>',
        'fix-docker': side.config.get('dockerFix', ''),
        'record-agent': ending.agent_lines(side),
        'commit': commit_message.commands(side.entry, side.config['commit']),
        'commit-request': f'{side.entry} run {{token}} commit-request -- bash -c "{publish}"',
    }
