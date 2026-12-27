"""The side branches of the pull requests of a publication and the answers kept for them.

A protected branch takes a publication by a pull request from a side branch (<command>-<branch>/<tag or short id>).
side_name() names one; load_sides(), save_sides() and own_sides() keep the side branches this script pushed;
keep_answers(), kept_answers() and forget_answers() keep the down program's answer of each step that went by pull
request; ref_of_side(), level_of_side() and foreign_sides() judge a merged side branch on a run again.

Alone:

    from publication.sides import load_answers, load_sides
    print(load_sides('/srv/acme', 'origin'), load_answers('/srv/acme', 'origin'))
"""

import contextlib
import hashlib
import json
import os
import re

from .common import Refused, Usage, git, short
from .log import log_read
from .merges import took
from .record import record_path
from .state import ANSWERS


def side_name(args, branch, sha, tags):
    """The side branch of a protected branch: <command>-<branch>/<the first tag of sha, or its short id>."""
    names = sorted(name for name, at in tags if at == sha)
    return f'{args.command}-{branch}/{names[0] if names else short(sha)}'


def answers_path(repo, remote):
    """The file of the --down-program answers of the steps that went by pull request to remote, beside the record of
    a publication left halfway, in the repository's git folder."""
    return record_path(repo, remote)[: -len('.json')] + '.answers.json'


def load_answers(repo, remote):
    """The kept answers {side branch: {"branch", "commit", "answer"}}; empty when there are none."""
    path = answers_path(repo, remote)
    try:
        with open(path, encoding='utf-8') as handle:
            found = json.load(handle)
    except FileNotFoundError:
        return {}
    except (OSError, UnicodeDecodeError, ValueError) as err:
        raise Usage(f'{path}: cannot be read as JSON: {err}; it keeps the answers of --down-program') from err
    if not isinstance(found, dict):
        raise Usage(f'{path}: not the answers of --down-program')
    return found


def save_answers(repo, remote, found):
    """Writes the kept answers whole, or removes the file when none is left."""
    path = answers_path(repo, remote)
    if not found:
        with contextlib.suppress(FileNotFoundError):
            os.remove(path)
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    temporary = path + '.tmp'
    with open(temporary, 'w', encoding='utf-8') as handle:
        json.dump(found, handle, indent=1, sort_keys=True)
    os.replace(temporary, path)


def sides_path(repo, remote):
    """The file of the side branches this script pushed for pull requests to remote ({side: {"branch", "commit"}}),
    in the repository's git folder, beside (not in) the folder of the record of a publication left halfway."""
    common = git(repo, 'rev-parse', '--path-format=absolute', '--git-common-dir').stdout.strip()
    return os.path.join(common, 'publication-sides', hashlib.sha256(remote.encode()).hexdigest()[:16] + '.json')


def load_sides(repo, remote):
    """The side branches this script pushed and has not deleted yet; empty when there are none."""
    path = sides_path(repo, remote)
    try:
        with open(path, encoding='utf-8') as handle:
            found = json.load(handle)
    except FileNotFoundError:
        return {}
    except (OSError, UnicodeDecodeError, ValueError) as err:
        raise Usage(f'{path}: cannot be read as JSON: {err}; it keeps the side branches of the pull requests') from err
    if not isinstance(found, dict):
        raise Usage(f'{path}: not the side branches of the pull requests')
    return found


def save_sides(repo, remote, found):
    """Writes the side branches whole, or removes the file when none is left."""
    path = sides_path(repo, remote)
    if not found:
        with contextlib.suppress(FileNotFoundError):
            os.remove(path)
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    temporary = path + '.tmp'
    with open(temporary, 'w', encoding='utf-8') as handle:
        json.dump(found, handle, indent=1, sort_keys=True)
    os.replace(temporary, path)


def own_sides(args, flow):
    """The names of the side branches this script made for its pull requests: those of its record (save_sides) and
    those a pr step of the --log names for this repository."""
    names = set(load_sides(args.repo, flow['remote']))
    for entry in log_read(args.log) if getattr(args, 'log', None) else []:
        if entry.get('repo') == args.repo and entry.get('step') == 'pr' and isinstance(entry.get('branch'), str):
            names.add(entry['branch'])
    return names


def keep_answers(repo, remote, sides):
    """The --down-program answer (ANSWERS) of each step that goes by pull request ([(side, branch, sha)]) kept by its
    side branch, with the commit the side branch carries, so the rerun after the merge (another process too) makes its
    tags on the commit the branch took and asks the program nothing for that step."""
    found = load_answers(repo, remote)
    more = {
        side: {'branch': name, 'commit': sha, 'answer': ANSWERS[name]} for side, name, sha in sides if name in ANSWERS
    }
    if more:
        save_answers(repo, remote, dict(found, **more))


def kept_answers(args, flow, state, merged):
    """The steps of a way down its merged pull requests took ([(side, branch, sha)]) whose --down-program answer was
    kept (keep_answers) for that side branch and its commit, as [(branch, the commit the branch took, [(tag,
    message)])], decided before the way down: their tags made on that commit (the merge, the fast-forward or the
    squash commit), the program not asked again. Empty without --down-program."""
    if not getattr(args, 'down_program', None):
        return []
    found, decided = load_answers(args.repo, flow['remote']), []
    for side, branch, sha in merged:
        item = found.get(side)
        if not isinstance(item, dict) or item.get('branch') != branch or item.get('commit') != sha:
            continue
        answer = item.get('answer') or {}
        ANSWERS[branch] = answer
        tags = [(t['name'], t.get('message', t['name'])) for t in answer.get('tags') or []]
        decided.append((branch, state['heads'][branch], tags))
    return decided


def forget_answers(args, flow, merged):
    """The kept answers of the side branches of merged removed, once their publication is complete."""
    if args.dry_run or not getattr(args, 'down_program', None) or flow['local']:
        return
    found = load_answers(args.repo, flow['remote'])
    left = {side: item for side, item in found.items() if side not in {s for s, _b, _sha in merged}}
    if left != found:
        save_answers(args.repo, flow['remote'], left)


MADE_MERGE = re.compile(r"Merge branch '([^']+)' into (\S+)")


def ref_of_side(repo, flow, sha):
    """The --ref a side branch's commit sha was made for, and the branch it was published on: the commit itself and
    None, or, for a merge a way down or a close made (subject "Merge branch '<a>' into <b>", a and b branches of the
    chain), the --ref of the commit it merged and the topmost <a> of those merges."""
    chain, top = flow['branches'], None
    for _hop in chain:
        line = git(repo, 'log', '-1', '--format=%P%n%s', sha).stdout.split('\n', 1)
        parents, subject = line[0].split(), line[1].strip() if len(line) > 1 else ''
        found = MADE_MERGE.fullmatch(subject)
        if len(parents) != 2 or not found or found.group(1) not in chain or found.group(2) not in chain:
            break
        sha, top = parents[1], found.group(1)
    return sha, top


def level_of_side(args, flow, side, branch, top):
    """The branch an earlier run of this command published on, for its side branch side into branch: the run of the
    pr step of the log for that side branch (<command> <branch>), else top, the branch the merges of its commit came
    from (ref_of_side), else branch itself when it is above the first of the chain (the side branch of that branch's
    own commit), else this run's."""
    chain = flow['branches']
    found = [
        e.get('run')
        for e in (log_read(args.log) if args.log else [])
        if e.get('repo') == args.repo
        and e.get('step') == 'pr'
        and e.get('branch') == side
        and isinstance(e.get('run'), str)
        and e['run'].startswith(f'{args.command} ')
    ]
    level = found[-1].partition(' ')[2] if found else None
    if level in chain[1:]:
        return level
    if top in chain[1:]:
        return top
    return branch if branch in chain[1:] else None


def foreign_sides(args, flow, merged, sha, again):
    """--pull-request, run again with --ref sha: every merged side branch must have been made for sha (its commit holds
    sha, or took it by a squash merge: took). One of an earlier publication with another --ref is refused, nothing
    published: it names that side branch and the command that completes its publication (again(ref, level): the
    command for that ref, level the branch that publication was on, level_of_side, or None when it cannot be told);
    this run's --ref is published after it."""
    repo = args.repo
    other = [(side, branch, made) for side, branch, made in merged if not took(repo, sha, made)]
    if not other:
        return
    side, branch, made = other[0]
    ref, top = ref_of_side(repo, flow, made)
    lines = [
        f'complete that publication first, then run this command again: the same command with its --ref {short(ref)}:',
        '  ' + again(ref, level_of_side(args, flow, side, branch, top)),
    ]
    if args.tag:
        lines.append('  (with the --tag of that publication, if it was given any)')
    names = ', '.join(f'{s} -> {b} ({short(m)})' for s, b, m in other)
    raise Refused(
        f'the pull request {side} -> {branch} merged is of an earlier publication, not of --ref {short(sha)}'
        f': nothing published (side branches: {names})',
        lines,
    )
