"""The log of a publication: a file of JSON lines, one step each, that lets a run stopped halfway resume.

log_read() and log_append() read and write it; logged() logs a step of a run (version, tested, pushed, tagged, close,
pr, recorded, deleted) unless it is a dry run or there is no log; unfinished() and pushed_unlogged() find a run stopped
after its push and before its tag; run_log() appends one step (publication.py log).

Alone:

    from publication.log import log_append, log_read
    log_append('/srv/acme-publication.log', {'repo': '/srv/acme', 'run': 'promote qa', 'step': 'pushed',
                                             'branch': 'developer', 'target': 'qa', 'sha': '3f2a9c1...'})
    print(log_read('/srv/acme-publication.log')[-1]['step'])
"""

import json
import os

from .common import Usage, short


def log_read(path):
    """The entries of the log, oldest first: its JSON lines that are objects; a missing log is empty."""
    try:
        with open(path, encoding='utf-8') as handle:
            lines = handle.read().splitlines()
    except FileNotFoundError:
        return []
    except (OSError, UnicodeDecodeError) as err:
        raise Usage(f'--log {path}: cannot be read: {err}') from err
    found = []
    for line in lines:
        try:
            item = json.loads(line)
        except ValueError:
            continue
        if isinstance(item, dict):
            found.append(item)
    return found


def log_append(path, entry):
    """Appends one entry to the log, a JSON line with sorted keys, flushed to the disk."""
    try:
        with open(path, 'a', encoding='utf-8') as handle:
            handle.write(json.dumps(entry, sort_keys=True) + '\n')
            handle.flush()
            os.fsync(handle.fileno())
    except OSError as err:
        raise Usage(f'--log {path}: cannot be written: {err}') from err


def logged(args, step, run, branch, target, sha):
    """Logs a step of this run, when there is a log and it is not a dry run."""
    if getattr(args, 'log', None) and not args.dry_run:
        log_append(
            args.log, {'branch': branch, 'repo': args.repo, 'run': run, 'sha': sha, 'step': step, 'target': target}
        )


def unfinished(args, flow, run, target):
    """The run's last push of target in the log with no tag after it, when target takes a tag (a template of the
    flow, or the caller's --tag): (that entry, the run's entries), or None."""
    if not args.log or not (flow['tags'].get(target) or args.tag):
        return None
    mine = [e for e in log_read(args.log) if e.get('repo') == args.repo and e.get('run') == run]
    pushes = [i for i, e in enumerate(mine) if e.get('step') == 'pushed' and e.get('target') == target]
    if not pushes or any(e.get('step') == 'tagged' for e in mine[pushes[-1] + 1 :]):
        return None
    return mine[pushes[-1]], mine


def pushed_unlogged(args, flow, state, run, target, sha):
    """fix whose --ref is the tip of --on on the remote already, its push not in the log (a stop right after the push,
    before its step was written, or the same commit pushed by hand): resumed as unfinished resumes a logged push, when
    the log holds the run's tested step of that commit and a tag of --tag is not on the remote at it. The pushed step
    is logged first (but in a dry run); returns (that entry, the run's entries), or None: then --ref at the tip is
    nothing to fix."""
    if not args.log or not args.tag or sha is None or state['heads'].get(target) != sha:
        return None
    if all(state['tags'].get(name) == sha for name in args.tag):
        return None
    mine = [e for e in log_read(args.log) if e.get('repo') == args.repo and e.get('run') == run]
    if not any(e.get('step') == 'tested' and e.get('sha') == sha for e in mine):
        return None
    logged(args, 'pushed', run, args.ref, target, sha)
    entry = {'branch': args.ref, 'repo': args.repo, 'run': run, 'sha': sha, 'step': 'pushed', 'target': target}
    return entry, [*mine, entry]


def run_log(args):
    """Appends one step to the log."""
    entry = {
        'branch': args.branch,
        'repo': args.repo,
        'run': args.run,
        'sha': args.sha,
        'step': args.step,
        'target': args.target,
    }
    if args.dry_run:
        print(f'dry run: would log {args.step} {args.run} {args.target} {short(args.sha)}')
        return 0
    log_append(args.file, entry)
    print(f'logged: {args.step} {args.run} {args.target} {short(args.sha)}')
    return 0
