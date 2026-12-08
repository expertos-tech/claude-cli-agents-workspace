#!/usr/bin/env python3
"""The flow probe: after an operation of a skill on the index of a data root (a plan or request added, a plan
promoted, start, conversion, put back, drop, merge, promotion, bugfix, archive), checks the index, the item's status,
its file, its history, the remote, that the commit holds only the items' files, and the request format, then prints
the FLOW PROBE board, and with --json the one log line of the run. Read only, but the `git fetch -q origin` of its
remote check; --log appends that line to a file, and with the usage log of the workspace holding --root on, one
flow-probe event goes to that log (scripts/usage-log.py). A failed check never stops the skill: the exit code is 0
whatever the checks find, 2 only for a usage error."""

import argparse
import datetime
import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
INDEX = SCRIPTS / 'index.py'
REQUEST_FORMAT = SCRIPTS / 'request-format.py'
USAGE_LOG = SCRIPTS / 'usage-log.py'

USAGE_EPILOG = """\
Usage:
  python3 -I -B scripts/flow-probe.py --root <data root> --skill </skill> [--session <name>] [--since <UTC>]
      [--group-alias <f>=<t>]... [--self-repo <name>] [--no-focus] [--json] [--log <file>]
      [<defaults>] --op <operation> <kind>:<name> [<op options>] [--op ...]

  Every option after an --op belongs to that operation; given before the first --op (or the --root above), it is the
  default of every operation. The op options:
    --status <s>       the expected status (default: the operation's, table below)
    --sha <sha>        the commit of the operation
    --branch <b>       the branch the commit must reach on origin (default: --ref)
    --tag <tag>        a tag of a publication, on origin (repeat for each)
    --request <name>   plan-promote: the request the plan names
    --root <data root> the data root the item is read at (a clone's data root: .work/clones/<work>/custom)
    --ref <branch>     read the item at origin/<branch> instead of a checkout (a publication)
    --remote-at <repo> the repository of the remote and only checks (default: that of the data root; a project's
                       repository for its version commit and tags)

Operations and their default expected status:
  plan-add planning; request-add to-do; plan-promote promoted; start doing; convert doing; put-back to-do;
  drop dropped; merge-dev dev; promote-qa qa; promote-main main; bugfix (none: it moves no request); archive archived.

Places: --root alone reads the data root's checkout (the index script and `git ls-files`); with --ref, the entry of
the published <collection>/index.json and the files of `git ls-tree -r origin/<branch>` in the repository of the
data root, after `git fetch -q origin`. The remote and only checks run in --remote-at.

The checks, each ok, fail or skip: <why>:
  index-check  `index.py check` prints OK; at --ref: skip: a published ref.
  status       the entry's status is the expected one; plan-promote: also its request.
  file         the entry's path lies in the folder of that status, and the item's folders (a request: requests/ and
               archive/requests/; a plan: plans/ and archive/plans/; archive/dropped/ too for dropped), filtered by
               its name, hold exactly that one file.
  history      the last history entry goes to the expected status, at or after --since (default: 24 hours before
               the probe); convert: skip: no status change.
  remote       `git fetch -q origin`, then `git merge-base --is-ancestor <sha> origin/<branch>`; each --tag listed by
               `git ls-remote --tags origin <tag>`, one line. No --sha: skip: no commit given.
  only         judged per commit: `git show --name-status --format= <sha>` lists only files of the items probed with
               that sha, an index.json of the data root, and for drop or archive the archive's README.md the commit
               added; bugfix, and promote-qa or promote-main read at --ref: skip: a version commit, checked by
               the flow.
  format       request-add and convert: `request-format.py --root <data root> [--no-focus] <name>` exits 0; any
               other operation: skip: not request-add or convert.
  bugfix: status, file and history are skip: /bugfix moves no request.

Output: the board, always:
  ━━━ FLOW PROBE: <skill> ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  <operation> <item>:  index-check ok · status ok · file ok · history ok · remote ok · only ok · format skip
  Result:  OK | FAIL (<item> <check>: expected <x>, seen <y>; ...)   log: <file> | not written
  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
--json: the log line instead, {"at", "skill", "session", "operations": [{"operation", "item", "sha", "checks",
"result", "detail"}]}. --log <file>: also appends that line to the file, in one write (O_APPEND), the folder created
when missing; a failed append is named on stderr and in the board.
The usage log (product-urgent-fixes BR-13): when the workspace holding the data root (the nearest folder at or above
it with scripts/usage-log.py) has its usage log on (.work/usage-log/on), the probe also appends one "flow-probe"
event to its logs/usage/<yyyy-mm-dd>.jsonl, through usage-log.py's own append: the skill, the session name, and for
each operation its operation, item, sha, result and each check's ok, fail or skip, never the detail of a failure.
Off, nothing; any error of that log is dropped silently: it never stops the probe and never warns.

Exit codes: 0 the probe ran, whatever the checks found; 2 usage error.
Examples:
  python3 -I -B scripts/flow-probe.py --root .work/clones/2026-12-08-invoices/custom --skill /draft-prompt \\
      --op plan-add plan:invoices --sha 1a2b3c4 --branch docs/invoices
  python3 -I -B scripts/flow-probe.py --root custom --skill /promote --op promote-qa request:billing-api --ref qa \\
      --sha 5d6e7f8 --tag v1.2.0-rc.1
"""

OPERATIONS = {
    'plan-add': 'planning',
    'request-add': 'to-do',
    'plan-promote': 'promoted',
    'start': 'doing',
    'convert': 'doing',
    'put-back': 'to-do',
    'drop': 'dropped',
    'merge-dev': 'dev',
    'promote-qa': 'qa',
    'promote-main': 'main',
    'bugfix': None,
    'archive': 'archived',
}
CHECKS = ('index-check', 'status', 'file', 'history', 'remote', 'only', 'format')
VERSION_COMMITS = ('promote-qa', 'promote-main', 'bugfix')
COLLECTION = {'request': 'requests', 'plan': 'plans'}
ARCHIVED = ('archived', 'dropped')
ITEM_RE = re.compile(r'^(request|plan|work):([A-Za-z0-9][A-Za-z0-9._-]*)$')
RULE = '━' * 64


class Usage(Exception):
    """A usage error: exit 2."""


class Failed(Exception):
    """A check that failed: its message says what was expected and what was seen."""


def utc_now():
    """The current UTC time, to the second."""
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)


def stamp(moment):
    """A UTC datetime as YYYY-MM-DDTHH:MM:SSZ."""
    return moment.strftime('%Y-%m-%dT%H:%M:%SZ')


def parse_stamp(text):
    """A YYYY-MM-DDTHH:MM:SSZ string as an aware UTC datetime, or None."""
    try:
        moment = datetime.datetime.strptime(str(text), '%Y-%m-%dT%H:%M:%SZ')
    except ValueError:
        return None
    return moment.replace(tzinfo=datetime.timezone.utc)


def run(argv, cwd=None):
    """Runs a command; returns (exit code, stdout, stderr), never raising for a non-zero exit."""
    proc = subprocess.run(argv, cwd=cwd, capture_output=True, text=True, check=False)  # noqa: S603
    return proc.returncode, proc.stdout, proc.stderr


def git(repo, *args):
    """Runs git -C <repo> <args>; returns (exit code, stdout, stderr)."""
    return run(['git', '-C', str(repo), *args])


def first_line(text):
    """The first non-empty line of a text, or (nothing)."""
    for line in str(text).splitlines():
        if line.strip():
            return line.strip()
    return '(nothing)'


def folder_of(kind, status):
    """The folder of a status, relative to the data root; None for a status the kind does not have."""
    if status == 'archived':
        return f'archive/{COLLECTION[kind]}'
    if status == 'dropped':
        return 'archive/dropped'
    return f'{COLLECTION[kind]}/{status}'


def kind_folders(kind, status):
    """The folders a file of that kind may be in, relative to the data root: dropped/ only for a dropped item."""
    folders = [COLLECTION[kind], f'archive/{COLLECTION[kind]}']
    return folders + (['archive/dropped'] if status == 'dropped' else [])


def build_parsers():
    """(the parser of the run's options, the parser of one operation's options)."""
    head = argparse.ArgumentParser(
        prog='flow-probe.py',
        description=__doc__,
        epilog=USAGE_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        exit_on_error=False,
        add_help=True,
    )
    head.add_argument('--root', help='the data root: custom/ in a workspace, maintainers/ in the maintenance')
    head.add_argument('--skill', help='the skill that ran the operations, as /name')
    head.add_argument('--session', default='', help='the session name, for the log line')
    head.add_argument('--since', help='history at or after this UTC time (default: 24 hours before the probe)')
    head.add_argument('--group-alias', action='append', default=[], help='passed to index.py')
    head.add_argument('--self-repo', help='passed to index.py')
    head.add_argument('--no-focus', action='store_true', help='passed to request-format.py')
    head.add_argument('--json', action='store_true', help='print the log line instead of the board')
    head.add_argument('--log', help='append the log line to this file')
    add_op_options(head)
    op = argparse.ArgumentParser(prog='flow-probe.py --op', add_help=False, exit_on_error=False)
    op.add_argument('operation')
    op.add_argument('item')
    op.add_argument('--root')
    add_op_options(op)
    return head, op


def add_op_options(parser):
    """The options an operation takes, also given before the first --op as the defaults of every operation."""
    parser.add_argument('--status')
    parser.add_argument('--sha')
    parser.add_argument('--branch')
    parser.add_argument('--tag', action='append', default=None)
    parser.add_argument('--request')
    parser.add_argument('--ref')
    parser.add_argument('--remote-at')


def parse(argv):
    """The run's options and its list of operations (dicts); raises Usage."""
    head_parser, op_parser = build_parsers()
    cuts = [i for i, a in enumerate(argv) if a == '--op']
    head_argv = argv[: cuts[0]] if cuts else argv
    try:
        head = head_parser.parse_args(head_argv)
    except (argparse.ArgumentError, SystemExit) as error:
        raise Usage(str(error) or 'bad options') from None
    if not cuts:
        raise Usage('at least one --op <operation> <kind>:<name> is required')
    if not head.skill:
        raise Usage('--skill is required')
    ops = []
    for start, end in zip(cuts, [*cuts[1:], len(argv)]):
        try:
            got, rest = op_parser.parse_known_args(argv[start + 1 : end])
        except (argparse.ArgumentError, SystemExit) as error:
            raise Usage(f'--op: {error}') from None
        if rest:
            raise Usage(f'--op {" ".join(argv[start + 1 : end])}: unknown {" ".join(rest)}')
        ops.append(make_op(head, got))
    if head.since is not None and parse_stamp(head.since) is None:
        raise Usage(f'--since {head.since!r}: YYYY-MM-DDTHH:MM:SSZ')
    return head, ops


def make_op(head, got):
    """One operation, its options over the run's defaults; raises Usage."""
    if got.operation not in OPERATIONS:
        raise Usage(f'unknown operation {got.operation!r}: one of {", ".join(OPERATIONS)}')
    match = ITEM_RE.match(got.item)
    if not match:
        raise Usage(f'item {got.item!r}: request:<name> or plan:<name> (work:<name> for bugfix only)')
    if match.group(1) == 'work' and got.operation != 'bugfix':
        raise Usage(f'item {got.item!r}: work:<name> only for bugfix')
    root = got.root or head.root
    if not root:
        raise Usage(f'--op {got.operation} {got.item}: no --root')
    status = got.status or head.status or OPERATIONS[got.operation]
    if status is None and got.operation != 'bugfix':
        raise Usage(f'--op {got.operation}: no expected status')
    ref = got.ref or head.ref
    return {
        'operation': got.operation,
        'item': got.item,
        'kind': match.group(1),
        'name': match.group(2),
        'root': Path(root),
        'status': status,
        'sha': got.sha or head.sha,
        'branch': got.branch or head.branch or ref,
        'tags': got.tag if got.tag is not None else (head.tag or []),
        'request': got.request or head.request,
        'ref': ref,
        'remote_at': got.remote_at or head.remote_at,
    }


class Probe:
    """The checks of a run: the git facts it reads once (the prefix of a data root, the fetch of a repository)."""

    def __init__(self, head, ops, now):
        """Keeps the run's options, its operations and its clock."""
        self.head, self.ops, self.now = head, ops, now
        self.since = parse_stamp(head.since) if head.since else now - datetime.timedelta(hours=24)
        self.fetched = {}

    # Places -----------------------------------------------------------------------------------------------------

    def repo_of(self, root):
        """(the top of the git repository holding a data root, the data root's prefix in it); raises Failed."""
        code, out, err = git(root, 'rev-parse', '--show-toplevel', '--show-prefix')
        if code != 0:
            raise Failed(f'expected a git repository at {root}, seen: {first_line(err)}')
        lines = out.splitlines()
        return Path(lines[0]), (lines[1] if len(lines) > 1 else '')

    def fetch(self, repo):
        """git fetch -q origin in a repository, once per run; raises Failed."""
        key = str(repo)
        if key not in self.fetched:
            code, _out, err = git(repo, 'fetch', '-q', 'origin')
            self.fetched[key] = None if code == 0 else first_line(err)
        if self.fetched[key] is not None:
            raise Failed(f'expected git fetch -q origin to pass in {repo}, seen: {self.fetched[key]}')

    def index(self, op, *args):
        """Runs index.py on the operation's data root; returns (exit code, stdout, stderr)."""
        extra = [a for pair in self.head.group_alias for a in ('--group-alias', pair)]
        if self.head.self_repo:
            extra += ['--self-repo', self.head.self_repo]
        return run([sys.executable, '-I', '-B', str(INDEX), '--root', str(op['root']), *extra, *args])

    def entry(self, op):
        """The item's entry at its place: index.py show --json, or the published index.json at --ref."""
        if op['ref']:
            repo, prefix = self.repo_of(op['root'])
            self.fetch(repo)
            found = []
            for collection in (COLLECTION[op['kind']], 'archive'):
                code, out, _err = git(repo, 'show', f'origin/{op["ref"]}:{prefix}{collection}/index.json')
                if code != 0:
                    continue
                try:
                    items = json.loads(out).get('items', [])
                except (ValueError, AttributeError):
                    raise Failed(f'expected a JSON index at origin/{op["ref"]}:{prefix}{collection}/index.json, '
                                 'seen one that does not parse') from None  # fmt: skip
                found += [i for i in items if i.get('kind') == op['kind'] and i.get('name') == op['name']]
            if len(found) != 1:
                raise Failed(f'expected one entry of {op["item"]} at origin/{op["ref"]}, seen {len(found)}')
            return found[0]
        code, out, err = self.index(op, 'show', op['item'], '--json')
        try:
            return json.loads(out)['item']
        except (ValueError, KeyError, TypeError):
            raise Failed(f'expected an entry of {op["item"]}, seen: {first_line(err or out)} (exit {code})') from None

    def files(self, op):
        """The git paths of the item's kind folders that end in /<name>.md, at its place."""
        repo, prefix = self.repo_of(op['root'])
        folders = [prefix + f for f in kind_folders(op['kind'], op['status'])]
        if op['ref']:
            self.fetch(repo)
            code, out, err = git(repo, 'ls-tree', '-r', '--name-only', f'origin/{op["ref"]}', '--', *folders)
        else:
            code, out, err = git(repo, 'ls-files', '--', *folders)
        if code != 0:
            raise Failed(f'expected the files of {", ".join(folders)}, seen: {first_line(err)}')
        pattern = re.compile(r'(^|/)' + re.escape(op['name']) + r'\.md$')
        return [p for p in out.splitlines() if pattern.search(p)], prefix

    # The checks -------------------------------------------------------------------------------------------------

    def check_index(self, op):
        """index-check: index.py check prints OK."""
        if op['ref']:
            return 'skip: a published ref'
        code, out, err = self.index(op, 'check')
        if code != 0 or out.strip() != 'OK':
            raise Failed(f'expected index check OK, seen: {first_line(out or err)}')
        return 'ok'

    def check_status(self, op):
        """status: the expected status, and plan-promote's request."""
        if op['operation'] == 'bugfix':
            return 'skip: /bugfix moves no request'
        entry = self.entry(op)
        if entry.get('status') != op['status']:
            raise Failed(f'expected status {op["status"]}, seen {entry.get("status")}')
        if op['operation'] == 'plan-promote' and op['request'] and entry.get('request') != op['request']:
            raise Failed(f'expected request {op["request"]}, seen {entry.get("request")}')
        return 'ok'

    def check_file(self, op):
        """file: the path in the folder of the status, and exactly that one file of the name."""
        if op['operation'] == 'bugfix':
            return 'skip: /bugfix moves no request'
        entry = self.entry(op)
        path = str(entry.get('path'))
        top = op['root'].resolve().name
        wanted = f'{top}/{folder_of(op["kind"], op["status"])}/{op["name"]}.md'
        if path != wanted:
            raise Failed(f'expected path {wanted}, seen {path}')
        found, prefix = self.files(op)
        git_path = prefix + path.split('/', 1)[1]
        if found != [git_path]:
            raise Failed(f'expected the one file {git_path}, seen {", ".join(found) or "none"}')
        return 'ok'

    def check_history(self, op):
        """history: the last entry goes to the expected status, during this run."""
        if op['operation'] == 'bugfix':
            return 'skip: /bugfix moves no request'
        if op['operation'] == 'convert':
            return 'skip: no status change'
        history = self.entry(op).get('history') or [{}]
        last = history[-1] if isinstance(history[-1], dict) else {}
        if last.get('to') != op['status']:
            raise Failed(f'expected the last history to {op["status"]}, seen to {last.get("to")}')
        moment = parse_stamp(last.get('at'))
        if moment is None or moment < self.since:
            raise Failed(f'expected the last history at or after {stamp(self.since)}, seen {last.get("at")}')
        return 'ok'

    def remote_repo(self, op):
        """The repository of the remote check."""
        return Path(op['remote_at']) if op['remote_at'] else self.repo_of(op['root'])[0]

    def check_remote(self, op):
        """remote: the sha reached origin/<branch>, and each tag is on origin."""
        if not op['sha']:
            return 'skip: no commit given'
        if not op['branch']:
            raise Failed('expected --branch with --sha, seen none')
        repo = self.remote_repo(op)
        self.fetch(repo)
        code, _out, err = git(repo, 'merge-base', '--is-ancestor', op['sha'], f'origin/{op["branch"]}')
        if code != 0:
            raise Failed(f'expected {op["sha"]} in origin/{op["branch"]}, seen {first_line(err) if err else "not"}')
        for tag in op['tags']:
            code, out, err = git(repo, 'ls-remote', '--tags', 'origin', tag)
            lines = [line for line in out.splitlines() if line.strip()]
            if code != 0 or len(lines) != 1:
                raise Failed(f'expected one tag {tag} on origin, seen {len(lines)}')
        return 'ok'

    def check_only(self, op):
        """only: the commit holds only the files of the items probed with its sha."""
        if op['operation'] == 'bugfix' or (op['operation'] in VERSION_COMMITS and op['ref']):
            return 'skip: a version commit, checked by the flow'
        if not op['sha']:
            return 'skip: no commit given'
        repo = self.remote_repo(op)
        self.fetch(repo)
        code, out, err = git(repo, 'show', '--name-status', '--format=', op['sha'])
        if code != 0:
            raise Failed(f'expected the commit {op["sha"]}, seen: {first_line(err)}')
        prefix = self.repo_of(op['root'])[1]
        mates = [o for o in self.ops if o['sha'] == op['sha']]
        stray = [p[1] for p in commit_paths(out) if not allowed(p, prefix, mates)]
        if stray:
            raise Failed(f'expected only the files of {", ".join(o["item"] for o in mates)}, seen {", ".join(stray)}')
        return 'ok'

    def check_format(self, op):
        """format: request-format.py passes for request-add and convert."""
        if op['operation'] not in ('request-add', 'convert'):
            return 'skip: not request-add or convert'
        argv = [sys.executable, '-I', '-B', str(REQUEST_FORMAT), '--root', str(op['root'])]
        code, out, err = run([*argv, *(['--no-focus'] if self.head.no_focus else []), op['name']])
        if code != 0:
            raise Failed(f'expected request-format.py to pass, seen: {first_line(out or err)}')
        return 'ok'

    def probe(self, op):
        """The seven results of an operation, and its detail."""
        checks, details = {}, []
        for name, method in zip(CHECKS, (self.check_index, self.check_status, self.check_file, self.check_history,
                                         self.check_remote, self.check_only, self.check_format)):  # fmt: skip
            try:
                checks[name] = method(op)
            except Failed as failure:
                checks[name] = 'fail'
                details.append(f'{name}: {failure}')
            except Exception as error:  # noqa: BLE001 - a fault of the probe never stops the skill
                checks[name] = 'fail'
                details.append(f'{name}: expected the check to run, seen {type(error).__name__}: {error}')
        return {
            'operation': op['operation'],
            'item': op['item'],
            'sha': op['sha'],
            'checks': checks,
            'result': 'fail' if details else 'ok',
            'detail': '; '.join(details),
        }


def commit_paths(name_status):
    """(status letter, path) of each path in git show --name-status, both paths of a rename."""
    out = []
    for line in name_status.splitlines():
        parts = line.split('\t')
        if len(parts) >= 2:
            out += [(parts[0][:1], p) for p in parts[1:]]
    return out


def allowed(entry, prefix, mates):
    """Whether a (status, path) of a commit belongs to the items probed with that commit."""
    letter, path = entry
    if not path.startswith(prefix):
        return False
    inner = path[len(prefix) :]
    if inner in ('requests/index.json', 'plans/index.json', 'archive/index.json'):
        return True
    if inner == 'archive/README.md':
        return letter == 'A' and any(o['operation'] in ('drop', 'archive') for o in mates)
    for op in mates:
        if op['kind'] not in COLLECTION:
            continue
        folders = kind_folders(op['kind'], 'dropped')
        parent, _sep, base = inner.rpartition('/')
        if base == f'{op["name"]}.md' and any(parent == f or parent.startswith(f + '/') for f in folders):
            return True
    return False


def board(skill, operations, log_note):
    """The FLOW PROBE board."""
    title = f'━━━ FLOW PROBE: {skill} '
    lines = [title + '━' * max(3, len(RULE) - len(title))]
    for result in operations:
        shown = ' · '.join(f'{k} {v.split(":")[0]}' for k, v in result['checks'].items())
        lines.append(f'{result["operation"]} {result["item"]}:  {shown}')
    fails = [f'{r["item"]} {r["detail"]}' for r in operations if r['result'] == 'fail']
    verdict = f'FAIL ({"; ".join(fails)})' if fails else 'OK'
    lines.append(f'Result:  {verdict}   log: {log_note}')
    lines.append(RULE)
    return '\n'.join(lines)


def append_line(path, line):
    """Appends one line to a file in a single O_APPEND write, creating its folder; returns an error text or None."""
    try:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
        try:
            os.write(fd, (line + '\n').encode('utf-8'))
        finally:
            os.close(fd)
    except OSError as error:
        return str(error)
    return None


def workspace_of(root):
    """The nearest folder at or above a data root holding scripts/usage-log.py (only a marker: the code loaded is the
    usage-log.py next to this script), or None."""
    path = Path(root).resolve()
    for folder in (path, *path.parents):
        if (folder / 'scripts' / 'usage-log.py').is_file():
            return folder
    return None


def note_usage(head, ops, results):
    """With the usage log of the workspace holding the data root on, appends one flow-probe event, metadata only,
    through usage-log.py's append; any error is dropped: the log never stops the probe nor warns."""
    try:
        workspace = workspace_of(head.root or ops[0]['root'])
        if workspace is None:
            return
        spec = importlib.util.spec_from_file_location('usage_log_of_flow_probe', USAGE_LOG)
        log = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(log)
        root = str(workspace)
        if not log.is_on(root):
            return
        operations = [
            {
                'operation': r['operation'],
                'item': log.label(r['item']),
                'sha': log.label(r['sha']),
                'result': r['result'],
                'checks': {name: value.split(':')[0] for name, value in r['checks'].items()},
            }
            for r in results
        ]
        event = {
            'event': 'flow-probe',
            'session': log.session_of({}),
            'cwd': log.where(os.getcwd(), root),
            'skill': log.label(str(head.skill).lstrip('/')),
            'name': log.label(head.session),
            'operations': operations,
        }
        log.append(root, [event])
    except Exception:  # noqa: BLE001, S110 - the usage log never stops the probe and never becomes a warning
        pass


def main(argv=None):
    """Runs the probe; prints the board (or the log line with --json); returns 0, or 2 for a usage error."""
    argv = sys.argv[1:] if argv is None else list(argv)
    if '--help' in argv or '-h' in argv:
        print(__doc__ + '\n\n' + USAGE_EPILOG)
        return 0
    try:
        head, ops = parse(argv)
    except Usage as error:
        print(f'error: {error} (python3 -I -B scripts/flow-probe.py --help)', file=sys.stderr)
        return 2
    now = utc_now()
    probe = Probe(head, ops, now)
    results = [probe.probe(op) for op in ops]
    record = {'at': stamp(now), 'skill': head.skill, 'session': head.session, 'operations': results}
    line = json.dumps(record, ensure_ascii=False)
    log_note = 'not written'
    if head.log:
        error = append_line(head.log, line)
        if error:
            print(f'flow-probe: the log line was not appended to {head.log}: {error}', file=sys.stderr)
            log_note = f'not written ({error})'
        else:
            log_note = head.log
    note_usage(head, ops, results)
    print(line if head.json else board(head.skill, results, log_note))
    return 0


if __name__ == '__main__':
    sys.exit(main())
