"""What the review of a step covers: everything the work branch gained since the last reviewed point, and nothing else
(multi-step-requests BR-11). Read only: it reads git and the request's entry, and writes nothing.

Usage: python3 -I -B scripts/step-range.py --clone <clone> --base <ref> [--reviewed <sha> [--reviewed-by <words>]]
                                           [--request-json <file> | -] [--repo <name>] [--exclude <path>]... [--json]
       python3 -I -B scripts/step-range.py --help

<clone> is the work clone, a git work tree on its work branch; <ref> is the branch it enters, as the clone reads it
(origin/developer, fetched by the caller). The last reviewed point:
  --reviewed <sha>   given: that commit (--reviewed-by names it in the output), when it is an ancestor of HEAD.
  --request-json     the JSON of index show request:<name> --json (its "item"), or of the entry itself; - reads
                     stdin. In a request with more than one step: the sha, for --repo (or the only repository the
                     step names), of the step done last (its latest history entry to done; with none, the last
                     step done in order), when it is an ancestor of HEAD. A step closing with no base (the step
                     doing, else the first one not done) has none: the whole work branch.
  Neither, or no such sha: <ref> itself, its merge base with HEAD (<ref>...HEAD, as the review of a merge).
The commits of <from>..HEAD that <ref> does not hold, in order, each one:
  review       a commit of the work: the review reads it (git show <sha>).
  resolution   a merge whose result is not git's own merge of its parents (a conflict resolved, or a change made in
               the merge): the review reads that difference (git show --remerge-diff <sha>).
  skip         a merge with nothing of its own (what <ref> brought, already reviewed when it entered <ref>), or a
               step record: a commit that changes only paths given by --exclude (the request's index and its file,
               where they share the work branch; in custom/ they never do).
Prints "from: <sha> (<why>)", "head: <sha>", one line per commit ("review: <sha> <title>", "resolution: <sha>
<title>", "skip: <sha> <title> (<why>)") and "summary: <n> to review, <n> resolutions, <n> skipped"; with nothing to
review and no resolution, "nothing to review" before the summary. --json prints {"from", "why", "head", "commits":
[{"sha", "title", "kind", "why"}]} instead.

Exit codes: 0 printed; 1 a clone or a ref git cannot read, or a JSON that is not a request's entry; 2 a usage error.

Examples:
  python3 -I -B scripts/step-range.py --clone .work/clones/2026-12-13-export/billing-api --base origin/developer \\
      --request-json - --repo billing-api < entry.json
  python3 -I -B scripts/step-range.py --clone . --base origin/developer --reviewed 166596c --reviewed-by step1 \\
      --exclude maintainers/requests/index.json --exclude maintainers/requests/doing/export.md
"""

import argparse
import json
import subprocess
import sys


class Refused(Exception):
    """A failed check: the message is printed with exit 1."""


class Parser(argparse.ArgumentParser):
    """An argument parser whose errors exit 2 with the usage, and whose --help is this module's docstring."""

    def error(self, message):
        """Prints the usage error and exits 2."""
        print(f'error: {message}', file=sys.stderr)
        sys.exit(2)

    def print_help(self, file=None):
        """Prints the module's docstring."""
        print(__doc__, file=file or sys.stdout)


def git(clone, *args):
    """Runs git in the clone and returns its stdout; raises Refused on a failure."""
    done = subprocess.run(['git', '-C', clone, *args], capture_output=True, text=True, check=False)
    if done.returncode != 0:
        said = (done.stderr or done.stdout).strip().splitlines()
        raise Refused(f'git {" ".join(args)}: {said[-1] if said else "failed"}')
    return done.stdout


def is_ancestor(clone, sha, head):
    """Tells whether sha is an ancestor of head (or head itself) in the clone."""
    done = subprocess.run(
        ['git', '-C', clone, 'merge-base', '--is-ancestor', sha, head], capture_output=True, text=True, check=False
    )
    return done.returncode == 0


def entry_of(data):
    """Returns the request's entry of index show --json (its "item"), or the entry itself; raises Refused otherwise."""
    entry = data.get('item', data) if isinstance(data, dict) else None
    if not isinstance(entry, dict) or not isinstance(entry.get('steps', []), list):
        raise Refused('the JSON is not the entry of a request (index show request:<name> --json)')
    return entry


def repo_sha(record, repo):
    """Returns the sha a step's base or sha list gives for repo, or for its only repository when repo is empty."""
    items = [item for item in record or [] if isinstance(item, dict) and item.get('sha')]
    if repo:
        items = [item for item in items if item.get('name') == repo]
    return items[0]['sha'] if len(items) == 1 else ''


def reviewed_of(entry, repo):
    """Returns (sha, why) of the last reviewed point a request's entry gives, or ('', why) for the whole branch."""
    steps = entry.get('steps') or []
    if len(steps) < 2:
        return '', 'one step or none: the whole work branch'
    closing = next((s for s in steps if s.get('status') == 'doing'), None)
    closing = closing or next((s for s in steps if s.get('status') != 'done'), None)
    if closing and not repo_sha(closing.get('base'), repo):
        return '', f'{closing.get("id")} has no base: the whole work branch'
    done_at = {}
    for event in entry.get('history') or []:
        if event.get('event') == 'step' and event.get('to') == 'done':
            done_at[event.get('step')] = event.get('at') or ''
    done = [(done_at.get(s.get('id'), ''), n, s) for n, s in enumerate(steps) if s.get('status') == 'done']
    done = [item for item in done if repo_sha(item[2].get('sha'), repo)]
    if not done:
        return '', 'no step done holds a sha: the whole work branch'
    last = max(done, key=lambda item: (item[0], item[1]))[2]
    return repo_sha(last.get('sha'), repo), f'the sha of {last.get("id")}'


def classify(clone, sha, parents, exclude):
    """Returns (kind, why) of one commit: review, resolution or skip."""
    if len(parents) > 1:
        done = subprocess.run(
            ['git', '-C', clone, 'show', '--remerge-diff', '--format=', sha], capture_output=True, text=True, check=False
        )
        if done.returncode != 0:
            return 'resolution', 'its merge could not be redone: read it whole'
        if done.stdout.strip():
            return 'resolution', 'a merge with its own changes'
        return 'skip', 'a merge with nothing of its own'
    paths = [p for p in git(clone, 'diff-tree', '--no-commit-id', '--name-only', '-r', sha).splitlines() if p]
    if exclude and paths and all(path in exclude for path in paths):
        return 'skip', 'a step record'
    return 'review', ''


def step_range(clone, base, reviewed='', reviewed_by='', entry=None, repo='', exclude=()):
    """Returns {"from", "why", "head", "commits"} of what the review of a step covers in the clone."""
    head = git(clone, 'rev-parse', '--verify', 'HEAD^{commit}').strip()
    base_sha = git(clone, 'rev-parse', '--verify', f'{base}^{{commit}}').strip()
    start, why = '', ''
    if reviewed:
        start, why = reviewed, reviewed_by or 'the reviewed commit'
    elif entry is not None:
        start, why = reviewed_of(entry, repo)
    if start:
        resolved = subprocess.run(
            ['git', '-C', clone, 'rev-parse', '-q', '--verify', f'{start}^{{commit}}'],
            capture_output=True,
            text=True,
            check=False,
        ).stdout.strip()
        if not resolved or not is_ancestor(clone, resolved, head):
            start, why = '', f'{why} is not in the work branch: the whole work branch'
        else:
            start = resolved
    if not start:
        start = git(clone, 'merge-base', base_sha, head).strip()
        why = f'{base}...HEAD ({why})' if why else f'{base}...HEAD'
    commits = []
    lines = git(clone, 'rev-list', '--reverse', '--topo-order', '--parents', head, f'^{start}', f'^{base_sha}')
    for line in lines.splitlines():
        sha, *parents = line.split()
        title = git(clone, 'log', '-1', '--format=%s', sha).strip()
        kind, reason = classify(clone, sha, parents, set(exclude))
        commits.append({'sha': sha, 'title': title, 'kind': kind, 'why': reason})
    return {'from': start, 'why': why, 'head': head, 'commits': commits}


def render(result):
    """Returns the text lines of a step range."""
    lines = [f'from: {result["from"][:12]} ({result["why"]})', f'head: {result["head"][:12]}']
    counts = {'review': 0, 'resolution': 0, 'skip': 0}
    for commit in result['commits']:
        counts[commit['kind']] += 1
        line = f'{commit["kind"]}: {commit["sha"][:12]} {commit["title"]}'
        lines.append(f'{line} ({commit["why"]})' if commit['kind'] == 'skip' else line)
    if counts['review'] + counts['resolution'] == 0:
        lines.append('nothing to review')
    lines.append(f'summary: {counts["review"]} to review, {counts["resolution"]} resolutions, {counts["skip"]} skipped')
    return lines


def main(argv=None):
    """Parses the arguments, prints the range; returns the exit code."""
    parser = Parser(add_help=True)
    parser.add_argument('--clone', required=True)
    parser.add_argument('--base', required=True)
    parser.add_argument('--reviewed', default='')
    parser.add_argument('--reviewed-by', default='')
    parser.add_argument('--request-json', default=None)
    parser.add_argument('--repo', default='')
    parser.add_argument('--exclude', action='append', default=[])
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args(argv)
    if args.reviewed and args.request_json is not None:
        parser.error('--reviewed and --request-json name the reviewed point twice: give one')
    if args.reviewed_by and not args.reviewed:
        parser.error('--reviewed-by names a --reviewed commit')
    try:
        entry = None
        if args.request_json is not None:
            try:
                if args.request_json == '-':
                    data = json.load(sys.stdin)
                else:
                    with open(args.request_json, encoding='utf-8') as handle:
                        data = json.load(handle)
            except (OSError, ValueError) as error:
                raise Refused(f'--request-json: {error}') from error
            entry = entry_of(data)
        result = step_range(args.clone, args.base, args.reviewed, args.reviewed_by, entry, args.repo, args.exclude)
    except Refused as error:
        print(f'error: {error}', file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print('\n'.join(render(result)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
