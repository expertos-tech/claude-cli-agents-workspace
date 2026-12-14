#!/usr/bin/env python3
"""publication: publish a git flow to its remote: promotions up a chain of branches with their version tags, a fix on
a branch above the first and its way down, each in one atomic push, never forced.

Usage:
  publication.py status  <repo> --flow <file> [--timeout <s>] [--dry-run]
  publication.py prove   <repo> --flow <file> --plan <program> --commit <rev> --base <rev> [--dry-run]
  publication.py promote <repo> --flow <file> --plan <program> --to <branch> [--ref <rev> [--from <path>]]
                         [--timeout <s>] [--dry-run]
  publication.py fix     <repo> --flow <file> --plan <program> --on <branch> --ref <rev> [--from <path>]
                         [--timeout <s>] [--dry-run]
  publication.py down    <repo> --flow <file> [--into <branch> --ref <rev> --plan <program>] [--timeout <s>]
                         [--dry-run]
  publication.py check   <repo> --flow <file> --branch <b>=<sha>... [--tag <t>=<sha>...] [--local] [--clean]
                         [--down] [--gone <branch>...] [--pr-branch <b>...] [--timeout <s>] [--dry-run]
  publication.py lock    <folder> --what <text> [--session <id>] [--dry-run] -- <command...>
  publication.py log     <file> <step> --repo <repo> --run <run> --branch <b> --target <t> --sha <sha> [--dry-run]
  publication.py order-check <file> --kind promote|bugfix --target <branch> [--order-max-age <hours>]
                         [--order-hint <text>] [--dry-run]
  promote, fix, down and prove also take: [--lock <folder> [--session <id>]] [--log <file>]
  promote, fix and down also take: [--order <file> [--order-max-age <hours>] [--order-hint <text>]] [--tag <name>...]

Inputs, the paths absolute:
  <repo>              the git repository that publishes; it never checks out, commits or moves a branch there
  --flow <file>       the flow, a JSON file:
                        {"remote": "origin", "branches": ["developer", "qa", "main"],
                         "tags": {"qa": "v{version}-rc.{n}", "main": "v{version}"},
                         "changelog": "CHANGELOG.md", "proofs": "refs/notes/proofs"}
                      remote: the remote it publishes to; branches: the chain, lowest first, each promoted from the
                      one below it; tags: the tag of a publication on a branch, {version} from the changelog, {n} the
                      next number of that version (a branch with no template gets no tag; the last branch's template,
                      with no {n}, names the released versions); changelog: its path in the repository; proofs: the
                      notes ref where the proofs are recorded
  --plan <program>    the planned proof: an executable run as <program> <worktree> <base> <commit>, in a temporary
                      worktree of the commit; exit 0 is a pass. It is the same program at the proof and at the publish
  --ref <rev>         promote: the version commit its caller made, one commit on the remote tip of the branch below
                      --to (its only parent) with the subject "chore(release): <tags>", the tags of the publication
                      (the --tag names, or the flow's tag of --to), in any order. The branch below and --to move to it
                      together, with the tags, in one atomic push; a branch or a tag the remote holds at its value
                      already is left out (branch <name> <sha> (already on <remote>)), so the same command resumes a
                      run by the state of the remote. Not built on that tip: refused, with the commands that build it
                      again, never a forced push. Without --ref, promote moves --to alone, as before
  --from <path>       promote and fix, with --ref: a work branch path of the same repository, absolute; --ref is read
                      there and its commit fetched from it into <repo> first (a local fetch, within --timeout), unless
                      <repo> holds it already (fetched <sha> from <path>). A dry run fetches nothing: the commit must
                      be in <repo> already
  --timeout <s>       the time limit of each network call (every fetch, ls-remote and push), in seconds, a whole
                      number from 1; default 120. A call that passes it is stopped and the run refused
  --dry-run           runs every check and says what it would publish; fetches, records, pushes and writes nothing
  --lock <folder>     the lock of the repository: <folder>/lock, made with mkdir, holding the file owner with the line
                      "pid=<n> host=<name> session=<id> what=<text> since=<ISO time>". Held by a live process: refused,
                      nothing done; held by a process that is gone (same host): taken over, with an attention line on
                      stderr. Released at the end, whatever the exit. A dry run only checks it
  --session <id>      the session written in the lock line, with no blank; empty when not given
  --log <file>        the log of the run: one JSON line per step done (keys branch, repo, run, sha, step, target), so
                      the same command resumes a run that stopped after its push and before its tag, and down finds the
                      fix whose way down is pending; a target that no longer holds the logged commit is refused.
                      Steps: version, tested, pushed, tagged, close, pr, recorded, deleted; this script writes tested,
                      pushed and tagged, a caller appends the others with the log command. A dry run writes nothing
  --order <file>      a person's order the publication requires, an absolute path: one JSON object per line, an order
                      {"kind": "promote"|"bugfix", "target": "<branch>", "at": "<ISO time>"} (a time with no offset is
                      UTC) or a spent one {"spent": <line number>, "by": "<what published>"}. promote needs an order of
                      kind promote and target --to; fix, of kind bugfix and target --on; down, of kind bugfix and target
                      the branch whose way down it brings (the fix of the log, else the highest branch that holds
                      commits the one below it lacks). The order must be younger than --order-max-age and not spent;
                      otherwise refused, nothing published. It is spent (a spent line appended) only after the push
                      and a passed closing check; a refusal, a failed proof or check, a way down stopped by a conflict
                      (a fix's too) or nothing to publish leave it unspent. Without --order nothing is asked
  --order-max-age <h> the maximum age of an order, in hours, a positive number; default 12. Only with --order
  --order-hint <text> who gives an order and with what command, shown in the refusal; only with --order
  --tag <name>        promote, fix and down, repeatable: the tags of this publication, given by the caller (several
                      series in one publication), all annotated, on the commit published (down: the commit of the
                      highest branch it moves), in its one atomic push; the changelog is not read and the flow's
                      templates are not used. Each is checked before anything moves, here and on the remote: the same
                      name on another commit, a lightweight tag, or a tag object that is not that tag on that commit is
                      refused, nothing moved; a tag the remote holds on that commit already is left out of the push
                      (tag <name> <sha> (already on <remote>)), a local tag object already right is reused. Without
                      --tag, the tag of the flow's template
  check's options, each repeatable but the booleans:
    --branch <b>=<sha>  the commit must be on the remote branch b (its tip or one of its ancestors)
    --tag <t>=<sha>     the tag t must be on the remote, on that commit
    --local             each --branch commit must be on the local branch b too
    --clean             nothing left uncommitted in the working tree of <repo> (untracked files included)
    --down              no way down pending on the remote (as status says)
    --gone <branch>     the branch must no longer be on the remote; --pr-branch <b>, the same for a pull-request branch

Commands:
  status   the remote tip of each branch, its tags, and the ways down pending; reads the remote, fetches nothing
  prove    runs the plan on --commit against --base and records the result on the commit, in the proofs notes ref;
           only a recorded pass of the same plan, for the commit and the base it is published over, lets it publish
  promote  moves --to to the tip of the branch below it, a fast-forward, with the tag of --to for the version the
           changelog holds at that commit; with --ref, moves the branch below and --to together to the version commit
  fix      moves --on to --ref, a commit built on its tip, with its tag, and brings it down to every branch below
           (a fast-forward or a merge commit), in the same atomic push; a way down that conflicts is left pending
  down     brings down what a branch holds and the one below it lacks, from the top of the chain; with --into and
           --ref, a merge the person resolved for that branch, proven against its tip
  lock     runs <command...> under the lock of <folder> (the same lock --lock takes), so another program shares it;
           the command's exit code passed through, or 1 when the lock is held
  order-check  answers whether <file> holds an order of --kind and --target younger than --order-max-age and not
           spent, as --order requires it: exit 0 and the line "order: <kind> <target> on line <n> of <file>", or the
           refusal and exit 1; it writes nothing, so a caller checks the order before its own steps
  log      appends one step to the log <file>, for a step this script does not perform (version, close, pr, recorded,
           deleted) or any other of the steps
  check    the closing check, read only (one ls-remote, nothing fetched or written): one pending line per thing
           missing, then the verdict. promote, fix and down run it at their end on what they published (its branches,
           its tags and, but after a way down stopped by a conflict, no way down pending); a check that fails there
           makes the command exit 1 after the publication, nothing undone

Refused (exit 1), nothing published:
  - with --order, no order of its kind and target, young enough and not spent:
    refused: no order <kind> <target> in <file> (<--order-hint>);
  - a promotion or a fix while a way down is pending (a branch holds commits a branch below it lacks);
  - a commit with no recorded pass of the plan against the tip it is published over (promote --ref with --to at
    the commit already: a recorded pass of the plan on it, against any base);
  - promote --ref: a commit that is not one commit on the remote tip of the branch below, or whose subject is not
    chore(release): <its tags>; nothing left to publish;
  - a changelog with entries under Unreleased, with no version, or a version not newer than the last released
    (without --tag);
  - a --tag on another commit, here or on the remote, a lightweight one, or a tag object that differs;
  - nothing to publish; a push the remote rejects (the push is atomic: all of it or nothing);
  - anything that would need a forced push: it says why and prints the command for the person to run;
  - a network call that passes --timeout: it names the call; a fetch or ls-remote stops before anything is pushed,
    and a push stopped by it is atomic, so the remote took all of it or nothing (status says which).

What it prints, on stdout, with no clock and no environment in it:
  branch <name> <old>..<new> [(<how>)]   a branch it publishes (status: branch <name> <sha> [<tags>]); "<name> <sha>
                                         (already on <remote>)": promote --ref, a branch at the commit already
  fetched <sha> from <path>              --from: the commit fetched into <repo>
  tag <name> <commit>                    a tag it publishes, annotated; "(already on <remote>)": a --tag the remote
                                         holds on that commit, not pushed again
  pending: ...                           a way down left to do, with the next commands
  published: ... | dry run: ...          the last line of the publication
  pending: <what>                        check: a thing missing; a remote that cannot be read is one too
  closing check: passed | failed (<n> pending)   the closing check's verdict, the last line after a publication
                                                 (but the order spent line)
  resume <run>: ... | fix <branch>: ...  a run of the log resumed; the fix of the log a down brings down
  logged: <step> ...                     the log command
  order spent: line <n> of <file>        --order: the order spent, after the closing check passed
  order: <kind> <target> on line <n> of <file>   order-check: the order found
  A refusal goes to stderr as refused: <reason>, with what to do; an error as publication: <reason>.

Exit: 0 done (a fix whose way down conflicts is published, its way down pending); 1 refused (a lock held by a live
process among them), or a proof that failed, or a way down stopped by a conflict, or a closing check that failed; 2 a
usage or environment error. lock: the command's own exit code, 1 when the lock is held, 2 a usage error.

Examples:
  publication.py status  /srv/acme --flow /srv/acme-flow.json
  publication.py prove   /srv/acme --flow /srv/acme-flow.json --plan /srv/plan.sh --commit origin/developer \\
    --base origin/qa
  publication.py promote /srv/acme --flow /srv/acme-flow.json --plan /srv/plan.sh --to qa --dry-run
  publication.py fix     /srv/acme --flow /srv/acme-flow.json --plan /srv/plan.sh --on main --ref fix/billing-api
  publication.py promote /srv/acme --flow /srv/acme-flow.json --plan /srv/plan.sh --to qa --ref 3f2a9c1 \\
    --from /srv/work/acme-release --tag v1.2.0-rc.1 --tag vm1.4.0-rc.1
  publication.py check   /srv/acme --flow /srv/acme-flow.json --branch main=<sha> --tag v1.2.1=<sha> --down \\
    --gone fix/billing-api
  publication.py promote /srv/acme --flow /srv/acme-flow.json --plan /srv/plan.sh --to qa --lock /srv/locks/acme \\
    --session s-42 --log /srv/logs/acme-promote.log
  publication.py lock    /srv/locks/acme --what "merge into developer" -- git -C /srv/acme merge --ff-only work
  publication.py order-check /srv/orders/acme.jsonl --kind promote --target qa
  publication.py promote /srv/acme --flow /srv/acme-flow.json --plan /srv/plan.sh --to qa \\
    --order /srv/orders/acme.jsonl --order-hint "the owner gives it with /promote qa"
  publication.py promote /srv/acme --flow /srv/acme-flow.json --plan /srv/plan.sh --to qa \\
    --tag v1.2.0-rc.1 --tag vm1.4.0-rc.1
"""

import argparse
import contextlib
import datetime
import hashlib
import json
import os
import re
import shlex
import shutil
import signal
import socket
import subprocess
import sys
import tempfile

USAGE = ('usage: publication.py status|prove|promote|fix|down|check <repo> --flow <file> [--plan <program>] '
         '[--to <branch>] [--on <branch>] [--into <branch>] [--ref <rev>] [--from <path>] [--commit <rev>] '
         '[--base <rev>] '
         '[--branch <b>=<sha>]... [--tag <t>=<sha>]... [--local] [--clean] [--down] [--gone <branch>]... '
         '[--pr-branch <b>]... [--timeout <s>] [--lock <folder> [--session <id>]] [--log <file>] '
         '[--order <file> [--order-max-age <hours>] [--order-hint <text>]] [--tag <name>]... [--dry-run]; '
         'lock <folder> --what <text> [--session <id>] [--dry-run] -- <command...>; '
         'log <file> <step> --repo <repo> --run <run> --branch <b> --target <t> --sha <sha> [--dry-run]; '
         'order-check <file> --kind <kind> --target <branch> [--order-max-age <hours>] [--order-hint <text>] '
         '[--dry-run] (--help)')
TIMEOUT = 120
COMMANDS = ('status', 'prove', 'promote', 'fix', 'down', 'check')
FLOW_KEYS = ('branches', 'changelog', 'proofs', 'remote', 'tags')
VERSION_HEADING = re.compile(r'^##\s+\[?v?(\d+)\.(\d+)\.(\d+)\]?(?:\s|$)')
UNRELEASED_HEADING = re.compile(r'^##\s+\[?unreleased\]?\s*$', re.I)
SHORT = 7
LOCKED = ('promote', 'fix', 'down', 'prove')  # the commands that take --lock, --session and --log
STEPS = ('version', 'tested', 'pushed', 'tagged', 'close', 'pr', 'recorded', 'deleted')
ORDERED = ('promote', 'fix', 'down')  # the commands that take --order, --order-max-age and --order-hint
ORDER_KINDS = ('promote', 'bugfix')
ORDER_MAX_AGE = 12
LOCK_LINE = re.compile(r'^pid=(\d+) host=(\S*) session=(\S*) what=(.+) since=(\S+)$')


class Refused(Exception):
    """Nothing published, by rule: exit 1. lines: what to do, printed under the reason."""

    def __init__(self, message, lines=()):
        super().__init__(message)
        self.lines = list(lines)


class Usage(Exception):
    """A wrong call or an environment that cannot be used: exit 2."""


# ---------- Git ----------


def git(repo, *args, data=None, env=None, ok=(0,)):
    """Runs git -C <repo> <args>; a return code outside ok is a Usage error with git's message."""
    try:
        done = subprocess.run(['git', '-C', repo, *args], input=data, capture_output=True, text=True, env=env,
                              check=False)
    except OSError as err:
        raise Usage(f'git cannot run: {err}') from err
    if done.returncode not in ok:
        message = (done.stderr or done.stdout).strip().splitlines()
        raise Usage(f'git {args[0]}: {message[-1] if message else f"exit {done.returncode}"}')
    return done


def network(argv, timeout, call, data=None, env=None, ok=(0,), label=None):
    """Runs argv, a call that reaches the network (a fetch, an ls-remote, a push, a pull-request program), with a time
    limit of timeout seconds: past it, the call is stopped and the run is refused, naming the call. It keeps the
    terminal and the standard input of the caller, so a prompt for a password still reaches the person, within the
    limit. A return code outside ok is a Usage error with the program's message, after label (call when none). Every
    network call goes through here, so none waits forever on a remote that never answers."""
    try:
        process = subprocess.Popen(argv, stdin=subprocess.PIPE if data is not None else None, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, text=True, env=env)
    except OSError as err:
        raise Usage(f'{call} cannot run: {err}') from err
    try:
        out, err_out = process.communicate(data, timeout=timeout)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()
        raise Refused(f'{call} did not answer within {timeout} s: stopped',
                      ['retry when the remote answers, or give a longer --timeout'])
    done = subprocess.CompletedProcess(argv, process.returncode, out, err_out)
    if done.returncode not in ok:
        message = (done.stderr or done.stdout).strip().splitlines()
        raise Usage(f'{label or call}: {message[-1] if message else f"exit {done.returncode}"}')
    return done


def git_network(repo, timeout, *args, ok=(0,)):
    """git -C <repo> <args>, a call to the remote, through network() with its time limit; the call is named by its
    command and its remote, the first argument that is not an option."""
    target = next((arg for arg in args[1:] if not arg.startswith('-')), '')
    return network(['git', '-C', repo, *args], timeout, f'git {args[0]} {target}'.strip(), ok=ok,
                   label=f'git {args[0]}')


def short(sha):
    """The short form of a commit id, fixed length."""
    return sha[:SHORT]


def resolve(repo, rev, name):
    """The commit id of rev in repo; a rev that names no commit is a usage error."""
    done = git(repo, 'rev-parse', '--verify', '--quiet', f'{rev}^{{commit}}', ok=(0, 1, 128))
    if done.returncode != 0:
        raise Usage(f'{name} {rev}: no such commit in the repository')
    return done.stdout.strip()


def ancestor(repo, older, newer, env=None):
    """True when older is newer or one of its ancestors; env: the objects of a Quarantine."""
    return git(repo, 'merge-base', '--is-ancestor', older, newer, env=env, ok=(0, 1)).returncode == 0


def count(repo, lower, upper):
    """The number of commits upper holds and lower lacks."""
    return int(git(repo, 'rev-list', '--count', f'{lower}..{upper}').stdout.strip())


def commits(number):
    """'1 commit', '2 commits'."""
    return f'{number} commit' + ('' if number == 1 else 's')


# ---------- Inputs ----------


def absolute(name, value):
    """A path input: given, absolute, on one line."""
    if not value:
        raise Usage(f'{name} is missing or empty')
    if '\n' in value or '\r' in value:
        raise Usage(f'{name} holds a line break: {value!r}')
    if not os.path.isabs(value):
        raise Usage(f'{name} is not an absolute path: {value}')
    return os.path.normpath(value)


def check_repo(repo):
    """repo is a git repository."""
    if not os.path.isdir(repo):
        raise Usage(f'<repo> is not a folder: {repo}')
    git(repo, 'rev-parse', '--git-dir')


def ref_ok(repo, ref):
    """True when ref is a valid full ref name."""
    return git(repo, 'check-ref-format', ref, ok=(0, 1)).returncode == 0


def load_flow(repo, path):
    """The flow file, checked: its keys, the remote, the chain of branches, the tag templates, the changelog path and
    the notes ref of the proofs."""
    try:
        with open(path, encoding='utf-8') as handle:
            flow = json.load(handle)
    except (OSError, UnicodeDecodeError, ValueError) as err:
        raise Usage(f'--flow {path}: cannot be read as JSON: {err}') from err
    if not isinstance(flow, dict):
        raise Usage(f'--flow {path}: not a JSON object')
    unknown = sorted(set(flow) - set(FLOW_KEYS))
    missing = sorted(set(FLOW_KEYS) - set(flow))
    if unknown or missing:
        raise Usage(f'--flow {path}: ' + '; '.join(
            ([f'unknown keys: {", ".join(unknown)}'] if unknown else [])
            + ([f'missing keys: {", ".join(missing)}'] if missing else [])))
    remote, branches, tags = flow['remote'], flow['branches'], flow['tags']
    if not isinstance(remote, str) or not remote or git(repo, 'remote', 'get-url', remote, ok=(0, 2, 128)).returncode:
        raise Usage(f'--flow {path}: remote {remote!r} is not a remote of the repository')
    if (not isinstance(branches, list) or len(branches) < 2 or len(set(map(str, branches))) != len(branches)
            or not all(isinstance(b, str) and b and ref_ok(repo, f'refs/heads/{b}') for b in branches)):
        raise Usage(f'--flow {path}: branches must be a list of two or more distinct branch names, lowest first')
    if not isinstance(tags, dict):
        raise Usage(f'--flow {path}: tags must be an object of a branch and its tag template')
    for branch, template in sorted(tags.items()):
        if branch not in branches[1:]:
            raise Usage(f'--flow {path}: tags: {branch} is not a branch of the chain above the first')
        if (not isinstance(template, str) or '{version}' not in template
                or re.sub(r'\{version\}|\{n\}', '', template).count('{')
                or not ref_ok(repo, 'refs/tags/' + tag_name(template, '0.0.0', 1))):
            raise Usage(f'--flow {path}: tags: {branch}: a template with {{version}}, and {{n}} optional, '
                        f'that makes a valid tag name: {template!r}')
    changelog = flow['changelog']
    if (not isinstance(changelog, str) or not changelog or changelog.startswith('/')
            or '..' in changelog.split('/') or '\n' in changelog):
        raise Usage(f'--flow {path}: changelog must be a path inside the repository: {changelog!r}')
    proofs = flow['proofs']
    if not isinstance(proofs, str) or not proofs.startswith('refs/notes/') or not ref_ok(repo, proofs):
        raise Usage(f'--flow {path}: proofs must be a notes ref, refs/notes/<name>: {proofs!r}')
    return flow


def plan_identity(plan):
    """The identity of the plan: the sha256 of its content. It must be an executable file."""
    if not os.path.isfile(plan) or not os.access(plan, os.X_OK):
        raise Usage(f'--plan {plan}: not an executable file')
    try:
        with open(plan, 'rb') as handle:
            return hashlib.sha256(handle.read()).hexdigest()
    except OSError as err:
        raise Usage(f'--plan {plan}: cannot be read: {err}') from err


# ---------- The remote ----------


def remote_refs(repo, remote, timeout):
    """Every branch tip and every tag of the remote, read with one ls-remote within timeout seconds: the heads and the
    tags, two dicts of a name and its commit (an annotated tag given by the commit it points to), and the tag refs as
    they are, a dict of a name and (the object the ref holds, whether it is annotated)."""
    heads, tags, peeled = {}, {}, {}
    for line in git_network(repo, timeout, 'ls-remote', '--heads', '--tags', remote).stdout.splitlines():
        sha, _, ref = line.partition('\t')
        if ref.startswith('refs/heads/'):
            heads[ref[len('refs/heads/'):]] = sha
        elif ref.startswith('refs/tags/') and ref.endswith('^{}'):
            peeled[ref[len('refs/tags/'):-3]] = sha
        elif ref.startswith('refs/tags/'):
            tags[ref[len('refs/tags/'):]] = sha
    objects = {name: (obj, name in peeled) for name, obj in tags.items()}
    tags.update(peeled)
    return heads, tags, objects


def read_remote(repo, remote, timeout):
    """Every branch tip and every tag of the remote, read with one ls-remote within timeout seconds: two dicts of a
    name and its commit, an annotated tag given by the commit it points to."""
    heads, tags, _objects = remote_refs(repo, remote, timeout)
    return heads, tags


def remote_state(repo, flow, fetch, timeout):
    """The tips of the chain's branches and the tags on the remote, read with ls-remote; with fetch, the branches'
    objects are fetched first, otherwise they must be in the repository already; each call within timeout seconds."""
    remote, branches = flow['remote'], flow['branches']
    if fetch:
        git_network(repo, timeout, 'fetch', '--quiet', '--no-tags', remote, *[f'refs/heads/{b}' for b in branches])
    heads, tags, objects = remote_refs(repo, remote, timeout)
    missing = [b for b in branches if b not in heads]
    if missing:
        raise Usage(f'the remote {remote} holds no branch {", ".join(missing)}')
    for branch in branches:
        if git(repo, 'cat-file', '-e', f'{heads[branch]}^{{commit}}', ok=(0, 1, 128)).returncode:
            raise Usage(f'{remote}/{branch} {short(heads[branch])} is not in the repository: '
                        f'run git -C {shlex.quote(repo)} fetch {remote} first')
    return {'heads': {b: heads[b] for b in branches}, 'tags': tags, 'objects': objects}


def pending(repo, flow, heads):
    """The ways down left to do: each branch that holds commits the branch below it lacks, from the top."""
    chain, found = flow['branches'], []
    for i in range(len(chain) - 1, 0, -1):
        upper, lower = chain[i], chain[i - 1]
        if not ancestor(repo, heads[upper], heads[lower]):
            found.append(f'{upper} holds {commits(count(repo, heads[lower], heads[upper]))} {lower} lacks')
    return found


# ---------- Versions and tags ----------


def tag_name(template, version, number):
    """The tag a template makes for a version and a number."""
    return template.replace('{version}', version).replace('{n}', str(number))


def version_at(repo, flow, sha):
    """The version of the changelog at sha: its first version heading. Entries under an Unreleased section above it are
    refused: the version must be cut first."""
    path = flow['changelog']
    done = git(repo, 'show', f'{sha}:{path}', ok=(0, 128))
    if done.returncode:
        raise Refused(f'{path} does not exist at {short(sha)}: the version is taken from it')
    unreleased, entries = False, False
    for line in done.stdout.splitlines():
        match = VERSION_HEADING.match(line)
        if match:
            if entries:
                raise Refused(f'{path} at {short(sha)} has entries under Unreleased: cut its version first')
            return tuple(int(part) for part in match.groups())
        if UNRELEASED_HEADING.match(line):
            unreleased = True
        elif line.startswith('## '):
            unreleased = False
        elif unreleased and line.strip() and not line.startswith('#'):
            entries = True
    if entries:
        raise Refused(f'{path} at {short(sha)} has entries under Unreleased: cut its version first')
    raise Refused(f'{path} at {short(sha)} has no version heading (## X.Y.Z)')


def dotted(version):
    """'1.2.3'."""
    return '.'.join(map(str, version))


def released(flow, tags):
    """The released versions: the tags of the last branch's template, when it has no {n}."""
    template = flow['tags'].get(flow['branches'][-1])
    if not template or '{n}' in template:
        return []
    pattern = re.compile('^' + re.escape(template).replace(re.escape('{version}'), r'(\d+)\.(\d+)\.(\d+)') + '$')
    return sorted(tuple(int(p) for p in m.groups()) for m in map(pattern.match, tags) if m)


def next_tag(flow, tags, branch, version):
    """The tag of a publication of version on branch, or None when the branch has no template. A version not newer
    than the last released one is refused."""
    done = released(flow, tags)
    if done and version <= done[-1]:
        raise Refused(f'version {dotted(version)} is not newer than the released {dotted(done[-1])}: '
                      f'cut a new version in {flow["changelog"]}')
    template = flow['tags'].get(branch)
    if not template:
        return None
    if '{n}' not in template:
        name = tag_name(template, dotted(version), 0)
        if name in tags:
            raise Refused(f'the tag {name} already exists on {flow["remote"]}: cut a new version in '
                          f'{flow["changelog"]}')
        return name
    head = re.escape(template.replace('{version}', dotted(version))).replace(re.escape('{n}'), r'(\d+)')
    used = [int(m.group(1)) for m in map(re.compile(f'^{head}$').match, tags) if m]
    return tag_name(template, dotted(version), max(used, default=0) + 1)


def tag_fields(repo, obj):
    """The headers of the tag object obj (object, type, tag), or None when obj is not a tag object of the repository
    (a lightweight tag, or an object the repository lacks)."""
    if git(repo, 'cat-file', '-t', obj, ok=(0, 1, 128)).stdout.strip() != 'tag':
        return None
    fields = {}
    for line in git(repo, 'cat-file', 'tag', obj).stdout.splitlines():
        if not line:
            break
        key, _, value = line.partition(' ')
        fields.setdefault(key, value)
    return fields


def tag_right(fields, name, sha):
    """True when the tag object of fields is the annotated tag name on the commit sha."""
    return fields.get('object') == sha and fields.get('type') == 'commit' and fields.get('tag') == name


def caller_tags(repo, flow, state, names, sha):
    """The tags a caller gives (--tag) for the commit sha, each checked here and on the remote before anything moves:
    the same name on another commit, a lightweight tag, or a tag object that is not that tag on that commit is
    refused. Returns the tags to push [(name, sha)], those the remote already holds on sha [(name, sha)], and the
    local tag objects already right, reused {name: object}."""
    remote, push, present, reuse = flow['remote'], [], [], {}
    never = 'a tag is never moved or replaced: give another tag name'
    for name in names:
        local = git(repo, 'rev-parse', '--verify', '--quiet', f'refs/tags/{name}', ok=(0, 1)).stdout.strip()
        if local:
            fields = tag_fields(repo, local)
            if fields is None:
                at = git(repo, 'rev-parse', '--verify', '--quiet', f'{local}^{{commit}}', ok=(0, 1)).stdout.strip()
                raise Refused(f'the tag {name} is a lightweight tag here, on {short(at or local)}: the tags of a '
                              'publication are annotated', [never])
            at = git(repo, 'rev-parse', '--verify', '--quiet', f'{local}^{{commit}}', ok=(0, 1)).stdout.strip()
            if at != sha:
                raise Refused(f'the tag {name} is on {short(at or local)} here, not on {short(sha)}', [never])
            if not tag_right(fields, name, sha):
                raise Refused(f'the tag {name} here is a tag object that differs: it names {fields.get("tag")!r} '
                              f'on {fields.get("type")} {short(fields.get("object", ""))}', [never])
            reuse[name] = local
        if name not in state['objects']:
            push.append((name, sha))
            continue
        obj, annotated = state['objects'][name]
        at = state['tags'][name]
        if not annotated:
            raise Refused(f'the tag {name} is a lightweight tag on {remote}, on {short(at)}: the tags of a '
                          'publication are annotated', [never])
        if at != sha:
            raise Refused(f'the tag {name} is on {short(at)} on {remote}, not on {short(sha)}', [never])
        fields = tag_fields(repo, obj)
        if (local and local != obj) or (fields is not None and not tag_right(fields, name, sha)):
            raise Refused(f'the tag {name} on {remote} is a tag object that differs from '
                          + (f'the one here ({short(local)})' if local and local != obj else f'the tag {name}'),
                          [never])
        present.append((name, sha))
    return push, present, reuse


# ---------- Proofs ----------


def records(repo, flow, sha):
    """The proof records on sha, oldest first: JSON objects, one a line, in the notes of the proofs ref."""
    done = git(repo, 'notes', '--ref', flow['proofs'], 'show', sha, ok=(0, 1))
    found = []
    for line in done.stdout.splitlines() if done.returncode == 0 else []:
        try:
            item = json.loads(line)
        except ValueError:
            continue
        if isinstance(item, dict):
            found.append(item)
    return found


def require_proof(repo, flow, args, sha, base, hint=None):
    """A recorded pass of the plan for sha against base; otherwise refused, with the command that records one. base
    None: against any base (a commit already on its branch, the tip it was published over gone); hint, the base of the
    command then."""
    identity = plan_identity(args.plan)
    mine = [r for r in records(repo, flow, sha) if base in (None, r.get('base')) and r.get('plan') == identity]
    if mine and mine[-1].get('result') == 'pass':
        return
    state = f'its last proof {mine[-1].get("result")}' if mine else 'no proof recorded'
    against = f'against {short(base)}' if base else 'against any base'
    raise Refused(
        f'{short(sha)} has no recorded pass of the plan {args.plan} {against} ({state})',
        ['record it first:', '  ' + command(args, 'prove', '--commit', sha, '--base', base or hint, plan=True)])


def command(args, name, *extra, plan=False):
    """The command line of this script for the person to run, the inputs of this run kept."""
    words = ['python3', '-I', sys.argv[0], name, args.repo, '--flow', args.flow]
    words += ['--plan', args.plan] if plan and args.plan else []
    return ' '.join(shlex.quote(w) for w in [*words, *extra])


def run_prove(args, flow):
    """Runs the plan on --commit against --base in a temporary worktree and records the result on the commit."""
    repo = args.repo
    sha = resolve(repo, args.commit, '--commit')
    base = resolve(repo, args.base, '--base')
    identity = plan_identity(args.plan)
    if not ancestor(repo, base, sha):
        raise Refused(f'--base {short(base)} is not an ancestor of --commit {short(sha)}: the proof is of the '
                      'difference from the base')
    if args.dry_run:
        print(f'would prove: {short(sha)} against {short(base)}, plan {args.plan} ({identity[:12]})')
        print(f'dry run: nothing run, nothing recorded in {flow["proofs"]}')
        return 0
    folder = tempfile.mkdtemp(prefix='publication-')
    tree = os.path.join(folder, 'tree')
    try:
        git(repo, 'worktree', 'add', '--quiet', '--detach', tree, sha)
        try:
            code = subprocess.run([args.plan, tree, base, sha], cwd=tree, stdout=sys.stderr, check=False).returncode
        except OSError as err:
            raise Usage(f'--plan {args.plan}: cannot run: {err}') from err
    finally:
        git(repo, 'worktree', 'remove', '--force', tree, ok=(0, 128))
        shutil.rmtree(folder, ignore_errors=True)
        git(repo, 'worktree', 'prune')
    result = 'pass' if code == 0 else 'fail'
    entry = json.dumps({'base': base, 'commit': sha, 'exit': code, 'plan': identity, 'result': result},
                       sort_keys=True)
    git(repo, 'notes', '--ref', flow['proofs'], 'append', '-m', entry, sha)
    print(f'proof {result}: {short(sha)} against {short(base)}, plan {args.plan} ({identity[:12]}), exit {code}')
    print(f'recorded: {flow["proofs"]} on {short(sha)}')
    if result == 'pass':
        logged(args, 'tested', 'prove', args.commit, base, sha)
    return 0 if result == 'pass' else 1


# ---------- Publishing ----------


def forced(args, flow, branch, old, new, reason, instead):
    """The refusal of anything that would need a forced push: why, the command for the person, and the way that needs
    none."""
    remote = flow['remote']
    return Refused(reason, [
        f'publishing it would need a forced push, which rewrites the published history of {remote}/{branch}: '
        'this script never does it.',
        'if you decide to rewrite it, run it yourself:',
        f'  git -C {shlex.quote(args.repo)} push --force-with-lease=refs/heads/{branch}:{old} {remote} '
        f'{new}:refs/heads/{branch}',
        f'otherwise: {instead}',
    ])


class Quarantine:
    """With dry, git writes its new objects into a temporary object folder of its own, removed at the end, reading the
    repository's objects as alternates: nothing is written in the repository."""

    def __init__(self, repo, dry):
        self.env, self.folder = None, None
        if dry:
            objects = git(repo, 'rev-parse', '--path-format=absolute', '--git-path', 'objects').stdout.strip()
            self.folder = tempfile.mkdtemp(prefix='publication-objects-')
            self.env = dict(os.environ, GIT_OBJECT_DIRECTORY=self.folder, GIT_ALTERNATE_OBJECT_DIRECTORIES=objects)

    def __enter__(self):
        return self.env

    def __exit__(self, *_):
        if self.folder:
            shutil.rmtree(self.folder, ignore_errors=True)


def merge(repo, ours, theirs, message, env):
    """The merge commit of theirs into ours, made from git objects (no worktree, no ref); None and the conflicting
    paths when it conflicts."""
    done = git(repo, 'merge-tree', '--write-tree', '--name-only', '--no-messages', ours, theirs, env=env, ok=(0, 1))
    lines = done.stdout.splitlines()
    if done.returncode == 1:
        return None, sorted({line for line in lines[1:] if line})
    made = git(repo, 'commit-tree', lines[0], '-p', ours, '-p', theirs, '-m', message, env=env)
    return made.stdout.strip(), []


def way_down(args, flow, heads, start, resolved, env):
    """Brings what branch start holds down the chain, each branch taking the new tip of the one above it: nothing when
    it holds it already, a fast-forward when it has nothing of its own, a merge commit otherwise. resolved: the
    (branch, commit) a person resolved. Returns the updates (branch, old, new, how) and the conflict that stopped it."""
    repo, chain, updates = args.repo, flow['branches'], []
    above_name, above = chain[start], heads[chain[start]]
    for i in range(start - 1, -1, -1):
        name, tip = chain[i], heads[chain[i]]
        if resolved and resolved[0] == name:
            ref = resolved[1]
            if ancestor(repo, above, tip, env):
                raise Refused(f'{name} already holds {above_name}: there is nothing to bring down into it')
            if not ancestor(repo, tip, ref, env):
                raise forced(args, flow, name, tip, ref, f'--ref {short(ref)} is not built on {flow["remote"]}/'
                             f'{name} ({short(tip)}): publishing it would drop the commits of {name} it lacks',
                             f'merge {above_name} into {flow["remote"]}/{name} ({short(tip)}) and run down again')
            if not ancestor(repo, above, ref, env):
                raise Refused(f'--ref {short(ref)} does not hold {above_name} ({short(above)}): merge it first')
            new, how = ref, f'merge of {above_name}, resolved'
        elif ancestor(repo, above, tip, env):
            above_name, above = name, tip
            continue
        elif ancestor(repo, tip, above, env):
            new, how = above, f'fast-forward to {above_name}'
        else:
            new, conflict = merge(repo, tip, above, f"Merge branch '{above_name}' into {name}", env)
            if new is None:
                return updates, {'branch': name, 'tip': tip, 'from': above_name, 'sha': above, 'paths': conflict}
            how = f'merge of {above_name}'
        updates.append((name, tip, new, how))
        above_name, above = name, new
    if resolved and resolved[0] not in [u[0] for u in updates]:
        raise Refused(f'--into {resolved[0]}: it is not below a branch that holds what it lacks')
    return updates, None


def make_tag(repo, name, sha):
    """An annotated tag object for sha, made with no ref; its id."""
    ident = git(repo, 'var', 'GIT_COMMITTER_IDENT').stdout.strip()
    body = f'object {sha}\ntype commit\ntag {name}\ntagger {ident}\n\n{name}\n'
    return git(repo, 'mktag', data=body).stdout.strip()


def publish(repo, flow, updates, tags, dry, timeout, pushed=None, present=(), reuse=None):
    """Prints and, but with dry, pushes the branch updates and the tags in one atomic push, never forced; then fetches
    the branches and writes the local tags; each network call within timeout seconds. pushed: called right after a
    push the remote took, before anything else (the steps of the log). present: tags the remote holds already, only
    printed; reuse: the local tag objects already right, pushed as they are."""
    for name, old, new, how in updates:
        shown = short(new) if not (dry and how.startswith('merge of') and not how.endswith('resolved')) else 'merge'
        print(f'branch {name} {short(old)}..{shown}' + (f' ({how})' if how else ''))
    for name, sha in tags:
        print(f'tag {name} {short(sha)}')
    for name, sha in present:
        print(f'tag {name} {short(sha)} (already on {flow["remote"]})')
    if dry or not (updates or tags):
        return
    reuse = reuse or {}
    made = [(name, reuse.get(name) or make_tag(repo, name, sha)) for name, sha in tags]
    specs = [f'{new}:refs/heads/{name}' for name, _old, new, _how in updates]
    specs += [f'{obj}:refs/tags/{name}' for name, obj in made]
    try:
        done = git_network(repo, timeout, 'push', '--atomic', '--porcelain', flow['remote'], *specs, ok=(0, 1, 128))
    except Refused as err:
        raise Refused(f'{err}; the push is atomic: {flow["remote"]} took all of it or nothing',
                      ['see which with the status command'] + err.lines) from err
    if done.returncode:
        said = [line for line in (done.stdout + done.stderr).splitlines() if line.strip()]
        raise Refused(f'{flow["remote"]} rejected the push: nothing published (the push is atomic)',
                      ['  ' + line for line in said])
    if pushed:
        pushed()
    for name, obj in made:
        git(repo, 'update-ref', f'refs/tags/{name}', obj, '', ok=(0, 128))
    try:
        git_network(repo, timeout, 'fetch', '--quiet', '--no-tags', flow['remote'],
                    *[f'refs/heads/{b}' for b in flow['branches']])
    except Refused as err:
        raise Refused(f'{err}, after the push: published, the remote-tracking refs not updated',
                      [f'run git -C {shlex.quote(repo)} fetch {flow["remote"]}']) from err


def summary(flow, updates, tags, dry):
    """The last line."""
    what = f'{len(updates)} branch' + ('' if len(updates) == 1 else 'es') + f' and {len(tags)} tag' + (
        '' if len(tags) == 1 else 's')
    if dry:
        return f'dry run: would publish {what} to {flow["remote"]} in one atomic push; nothing published'
    return f'published: {what} to {flow["remote"]} in one atomic push'


def steps(args, run, branch, updates, tags, chain=None):
    """Logs the steps of a push the remote took: pushed for each branch updated, its branch what it came from (branch,
    or with chain the branch above it in the chain for a way down), then tagged for each tag."""
    for name, _old, new, _how in updates:
        source = branch
        if chain and (branch is None or name != updates[0][0]):
            source = chain[chain.index(name) + 1]
        logged(args, 'pushed', run, source, name, new)
    for name, sha in tags:
        logged(args, 'tagged', run, branch or '', name, sha)


def no_pending(repo, flow, heads, args, what):
    """Refused while a way down is pending."""
    left = pending(repo, flow, heads)
    if left:
        raise Refused(f'{what} while a way down is pending: ' + '; '.join(left),
                      ['bring it down first:', '  ' + command(args, 'down')])


def conflict_lines(args, flow, conflict):
    """What to do about a way down stopped by a conflict."""
    remote, name, tip = flow['remote'], conflict['branch'], conflict['tip']
    return [
        f'pending: {name} cannot take {conflict["from"]} ({short(conflict["sha"])}) without a person: conflict in '
        + ', '.join(conflict['paths']),
        'next: resolve the merge in a worktree of your choice, then prove it and bring it down:',
        f'  git -C {shlex.quote(args.repo)} worktree add --detach <path> {tip}',
        f'  git -C <path> merge {conflict["sha"]}  # resolve, then commit',
        '  ' + command(args, 'prove', '--commit', '<merge>', '--base', tip, plan=True).replace(
            "'<merge>'", '<merge>'),
        '  ' + command(args, 'down', '--into', name, '--ref', '<merge>', plan=True).replace("'<merge>'", '<merge>'),
        f'  (the plan: any planned proof of {remote}/{name}; --plan is needed only with --ref)',
    ]


def run_promote(args, flow):
    """Moves --to to the tip of the branch below it, a fast-forward, with its tag."""
    repo, chain = args.repo, flow['branches']
    target = args.to
    if target not in chain[1:]:
        raise Usage(f'--to {target}: not a branch of the chain above the first ({", ".join(chain[1:])})')
    source = chain[chain.index(target) - 1]
    run = f'promote {target}'
    order = order_take(args, 'promote', target)
    sha = fetch_from(args) if args.from_path else None
    state = remote_state(repo, flow, not args.dry_run, args.timeout)
    heads = state['heads']
    left = unfinished(args, flow, run, target)
    if left:
        return finish(args, flow, state, run, left, True, order)
    if args.ref is not None:
        return promote_ref(args, flow, state, run, source, target, sha or resolve(repo, args.ref, '--ref'), order)
    no_pending(repo, flow, heads, args, f'no promotion to {target}')
    new, old = heads[source], heads[target]
    if new == old:
        raise Refused(f'nothing to promote: {target} already holds {source} ({short(new)})')
    if not ancestor(repo, old, new):
        raise forced(args, flow, target, old, new, f'{target} is not an ancestor of {source}',
                     f'bring {target} down into {source} first: ' + command(args, 'down'))
    tags, present, reuse, what = tags_of(args, flow, state, target, new)
    require_proof(repo, flow, args, new, old)
    logged(args, 'tested', run, source, target, new)
    print(f'promote {target}: {source} {short(new)}, {what}')
    updates = [(target, old, new, f'fast-forward to {source}')]
    publish(repo, flow, updates, tags, args.dry_run, args.timeout,
            pushed=lambda: steps(args, run, source, updates, tags + present), present=present, reuse=reuse)
    print(summary(flow, updates, tags, args.dry_run))
    return order_spend(args, order, closing(args, flow, updates, tags + present, True),
                       order_by(args, updates, tags))


RELEASE = 'chore(release):'


def fetch_from(args):
    """--from: the commit --ref names in that path, fetched into <repo> through git_network() (a local fetch, within
    --timeout) unless <repo> holds it already; its id. A dry run fetches nothing: the commit must be in <repo>."""
    path, repo = args.from_path, args.repo
    found = git(path, 'rev-parse', '--verify', '--quiet', f'{args.ref}^{{commit}}', ok=(0, 1, 128))
    if found.returncode:
        raise Usage(f'--ref {args.ref}: no such commit in --from {path}')
    sha = found.stdout.strip()
    if has_commit(repo, sha):
        return sha
    if args.dry_run:
        raise Usage(f'--ref {short(sha)} of --from {path} is not in the repository and a dry run fetches nothing: '
                    f'run git -C {shlex.quote(repo)} fetch {shlex.quote(path)} {sha} first')
    git_network(repo, args.timeout, 'fetch', '--quiet', '--no-tags', path, sha)
    if not has_commit(repo, sha):
        raise Usage(f'--from {path}: the fetch did not bring {short(sha)} into the repository')
    print(f'fetched {short(sha)} from {path}')
    return sha


def built_on(args, flow, source, target, tip, old, sha):
    """promote --ref: sha must be one commit on tip, the remote tip of source, its only parent; otherwise refused,
    with why and the commands that build it again (never a forced push)."""
    repo, remote = args.repo, flow['remote']
    parents = git(repo, 'rev-list', '--parents', '-n', '1', sha).stdout.split()[1:]
    if parents == [tip]:
        return
    again = [f'build the version commit again on {remote}/{source} ({short(tip)}), prove it and promote it:',
             f'  git -C {shlex.quote(repo)} worktree add --detach <path> {tip}',
             f'  git -C <path> cherry-pick {sha}  # or make the version commit there again',
             '  ' + command(args, 'prove', '--commit', '<new>', '--base', old, plan=True).replace("'<new>'", '<new>'),
             '  ' + command(args, 'promote', '--to', target, '--ref', '<new>', plan=True).replace("'<new>'", '<new>')]
    if not ancestor(repo, tip, sha):
        raise Refused(f'--ref {short(sha)} is not built on {remote}/{source} ({short(tip)}): publishing it would drop '
                      f'the {commits(count(repo, sha, tip))} of {source} it lacks, and this script never forces a push',
                      again)
    said = ', '.join(short(p) for p in parents) or 'none'
    raise Refused(f'--ref {short(sha)} is not one commit on {remote}/{source} ({short(tip)}): its parents are {said}',
                  again)


def promote_ref(args, flow, state, run, source, target, sha, order):
    """promote --ref: the branch below --to and --to move together to the version commit sha, with the tags, in one
    atomic push; a branch or a tag the remote holds at its value already is left out, so a run resumes by the state
    of the remote."""
    repo, remote, heads = args.repo, flow['remote'], state['heads']
    no_pending(repo, flow, heads, args, f'no promotion to {target}')
    tip, old = heads[source], heads[target]
    if tip != sha:
        built_on(args, flow, source, target, tip, old, sha)
    if old != sha and not ancestor(repo, old, sha):
        raise forced(args, flow, target, old, sha, f'{target} is not an ancestor of --ref {short(sha)}',
                     f'bring {target} down into {source} first: ' + command(args, 'down'))
    there = []
    if old == sha and not args.tag and flow['tags'].get(target):
        version = version_at(repo, flow, sha)
        head = re.escape(flow['tags'][target].replace('{version}', dotted(version))).replace(re.escape('{n}'), r'\d+')
        there = sorted(name for name, at in state['tags'].items() if at == sha and re.fullmatch(head, name))
    if there:
        tags, present, reuse, what = [], [(there[-1], sha)], {}, f'version {dotted(version)}'
    else:
        tags, present, reuse, what = tags_of(args, flow, state, target, sha)
    names = sorted(name for name, _sha in tags + present)
    subject = git(repo, 'log', '-1', '--format=%s', sha).stdout.strip()
    words = subject[len(RELEASE):].split() if subject.startswith(RELEASE) else None
    if words is None or sorted(words) != names:
        raise Refused(f'--ref {short(sha)} is not the version commit of this publication: its subject is '
                      f'{subject!r}, not {" ".join([RELEASE, *names])!r}',
                      ['give the version commit of these tags, or the tags of that commit'])
    moves = [(source, f'version commit on {source}'), (target, f'fast-forward to {source}')]
    updates = [(name, heads[name], sha, how) for name, how in moves if heads[name] != sha]
    if not updates and not tags:
        raise Refused(f'nothing to promote: {source} and {target} are at {short(sha)} on {remote}, with its tags')
    require_proof(repo, flow, args, sha, old if old != sha else None, hint=tip if tip != sha else f'{sha}^')
    logged(args, 'tested', run, source, target, sha)
    print(f'promote {target}: {short(sha)} on {source} {short(tip)}, {what}')
    for name, _how in moves:
        if heads[name] == sha:
            print(f'branch {name} {short(sha)} (already on {remote})')
    publish(repo, flow, updates, tags, args.dry_run, args.timeout,
            pushed=lambda: steps(args, run, source, updates, tags + present), present=present, reuse=reuse)
    print(summary(flow, updates, tags, args.dry_run))
    code = closing(args, flow, [(name, sha, sha, '') for name, _how in moves], tags + present, True)
    return order_spend(args, order, code, order_by(args, updates, tags))


def tags_of(args, flow, state, branch, sha):
    """The tags of a publication of sha on branch: with --tag, the caller's, checked (caller_tags), and no version
    read; otherwise the template's of branch for the version of the changelog at sha. Returns the tags to push, those
    the remote holds already, the local tag objects reused, and the words of the publication's line (its version, or
    its tags)."""
    if args.tag:
        push, present, reuse = caller_tags(args.repo, flow, state, args.tag, sha)
        return push, present, reuse, 'tags ' + ' '.join(args.tag)
    version = version_at(args.repo, flow, sha)
    tag = next_tag(flow, state['tags'], branch, version)
    return ([(tag, sha)] if tag else []), [], {}, f'version {dotted(version)}'


def run_fix(args, flow):
    """Moves --on to --ref with its tag and brings it down the chain, in one atomic push."""
    repo, chain = args.repo, flow['branches']
    level = args.on
    if level not in chain[1:]:
        raise Usage(f'--on {level}: not a branch of the chain above the first ({", ".join(chain[1:])}); '
                    f'work on {chain[0]} is not a fix')
    run = f'fix {level}'
    order = order_take(args, 'bugfix', level)
    if args.from_path:
        sha = fetch_from(args)
    else:
        found = git(repo, 'rev-parse', '--verify', '--quiet', f'{args.ref}^{{commit}}', ok=(0, 1, 128))
        sha = found.stdout.strip() if found.returncode == 0 else None
    if sha is None and not args.log:
        resolve(repo, args.ref, '--ref')
    state = remote_state(repo, flow, not args.dry_run, args.timeout)
    heads = state['heads']
    left = unfinished(args, flow, run, level)
    if left and (args.ref == left[0].get('branch') or sha == left[0].get('sha')):
        return finish(args, flow, state, run, left, False, order)
    if sha is None:
        sha = resolve(repo, args.ref, '--ref')
    no_pending(repo, flow, heads, args, f'no fix on {level}')
    tip = heads[level]
    if sha == tip:
        raise Refused(f'nothing to fix: --ref is the tip of {flow["remote"]}/{level} ({short(tip)})')
    if not ancestor(repo, tip, sha):
        raise forced(args, flow, level, tip, sha,
                     f'--ref {short(sha)} is not built on {flow["remote"]}/{level} ({short(tip)}): publishing it '
                     f'would drop the {commits(count(repo, sha, tip))} of {level} it lacks',
                     f'build the fix on {flow["remote"]}/{level} ({short(tip)}), prove it and run fix again')
    tags, present, reuse, what = tags_of(args, flow, state, level, sha)
    require_proof(repo, flow, args, sha, tip)
    logged(args, 'tested', run, args.ref, level, sha)
    print(f'fix {level}: {short(sha)}, {what}')
    after = dict(heads, **{level: sha})
    with Quarantine(repo, args.dry_run) as env:
        down, conflict = way_down(args, flow, after, chain.index(level), None, env)
        updates = [(level, tip, sha, 'fix')] + down
        publish(repo, flow, updates, tags, args.dry_run, args.timeout,
                pushed=lambda: steps(args, run, args.ref, updates, tags + present, flow['branches']),
                present=present, reuse=reuse)
    for line in conflict_lines(args, flow, conflict) if conflict else []:
        print(line)
    print(summary(flow, updates, tags, args.dry_run))
    code = closing(args, flow, updates, tags + present, conflict is None)
    return order_spend(args, order, code, order_by(args, updates, tags) if conflict is None else [])


def run_down(args, flow):
    """Brings down the chain what a branch holds and the one below it lacks."""
    repo, chain = args.repo, flow['branches']
    resolved = None
    if args.into is not None:
        if args.into not in chain[:-1]:
            raise Usage(f'--into {args.into}: not a branch of the chain below the last ({", ".join(chain[:-1])})')
        resolved = (args.into, resolve(repo, args.ref, '--ref'))
    state = remote_state(repo, flow, not args.dry_run, args.timeout)
    heads = state['heads']
    if not pending(repo, flow, heads):
        raise Refused('nothing to bring down: every branch holds the branches above it')
    fix = logged_fix(args, flow, heads)
    run = fix['run'] if fix else 'down'
    order = order_take(args, 'bugfix', fix['target'] if fix else top_pending(repo, flow, heads))
    if fix:
        print(f'{run}: {fix.get("branch", "")} {short(fix["sha"])}, from the log, its way down pending')
    if resolved:
        require_proof(repo, flow, args, resolved[1], heads[resolved[0]])
        logged(args, 'tested', run, chain[chain.index(resolved[0]) + 1], resolved[0], resolved[1])
    with Quarantine(repo, args.dry_run) as env:
        updates, conflict = way_down(args, flow, heads, len(chain) - 1, resolved, env)
        tags, present, reuse = [], [], {}
        if args.tag and updates:
            tags, present, reuse = caller_tags(repo, flow, state, args.tag, updates[0][2])
        publish(repo, flow, updates, tags, args.dry_run, args.timeout,
                pushed=lambda: steps(args, run, None, updates, tags + present, chain), present=present, reuse=reuse)
    if conflict:
        for line in conflict_lines(args, flow, conflict):
            print(line)
    if updates or not conflict:
        print(summary(flow, updates, tags, args.dry_run))
    code = closing(args, flow, updates, tags + present, conflict is None)
    return 1 if conflict else order_spend(args, order, code, order_by(args, updates, tags))


def top_pending(repo, flow, heads):
    """The highest branch of the chain that holds commits the branch below it lacks, or None: where a way down
    starts."""
    chain = flow['branches']
    for i in range(len(chain) - 1, 0, -1):
        if not ancestor(repo, heads[chain[i]], heads[chain[i - 1]]):
            return chain[i]
    return None


def run_status(args, flow):
    """The remote tip of each branch with its tags, and the ways down pending."""
    repo = args.repo
    state = remote_state(repo, flow, False, args.timeout)
    heads, tags = state['heads'], state['tags']
    print(f'remote: {flow["remote"]}')
    for branch in flow['branches']:
        here = sorted(name for name, sha in tags.items() if sha == heads[branch])
        print(f'branch {branch} {short(heads[branch])}' + (f' {" ".join(here)}' if here else ''))
    left = pending(repo, flow, heads)
    for line in left:
        print(f'pending: {line}')
    print('way down: ' + ('pending' if left else 'none'))
    return 0


# ---------- Closing check ----------


def has_commit(repo, sha):
    """True when the repository holds the commit sha."""
    return git(repo, 'cat-file', '-e', f'{sha}^{{commit}}', ok=(0, 1, 128)).returncode == 0


def holds(repo, tip, sha):
    """True when the commit tip is sha or holds it; a tip the repository lacks holds nothing it can tell."""
    return tip == sha or (has_commit(repo, tip) and ancestor(repo, sha, tip))


def closing_check(repo, flow, timeout, want):
    """What is missing after a publication, read only: the pending lines, empty when all of it holds. want: branches
    and tags, a list of (name, commit) each; local, clean and down, booleans; gone and pr, lists of branch names. The
    remote is read once; a remote that cannot be read is its own line, and the checks of the remote are left out."""
    remote, found = flow['remote'], []
    remote_needed = want['branches'] or want['tags'] or want['down'] or want['gone'] or want['pr']
    heads, tags = None, None
    if remote_needed:
        try:
            heads, tags = read_remote(repo, remote, timeout)
        except (Refused, Usage) as err:
            found.append(f'the remote {remote} cannot be read: {err}')
    if heads is not None:
        for name, sha in want['branches']:
            if name not in heads:
                found.append(f'{short(sha)} is not on {remote}/{name}: {remote} holds no branch {name}')
            elif not has_commit(repo, heads[name]):
                found.append(f'{short(sha)} is not known on {remote}/{name}: its tip {short(heads[name])} is not in '
                             f'the repository (fetch it)')
            elif not holds(repo, heads[name], sha):
                found.append(f'{short(sha)} is not on {remote}/{name} ({short(heads[name])})')
        for name, sha in want['tags']:
            if name not in tags:
                found.append(f'tag {name} is not on {remote}')
            elif tags[name] != sha:
                found.append(f'tag {name} is on {short(tags[name])} on {remote}, not on {short(sha)}')
        if want['down']:
            chain = flow['branches']
            absent = [b for b in chain if b not in heads or not has_commit(repo, heads[b])]
            if absent:
                found += [f'a way down cannot be judged: {remote}/{b} is not in the repository' for b in absent]
            else:
                found += [f'a way down: {line}' for line in pending(repo, flow, {b: heads[b] for b in chain})]
        found += [f'branch {name} is still on {remote}' for name in want['gone'] if name in heads]
        found += [f'pull-request branch {name} is still on {remote}' for name in want['pr'] if name in heads]
    if want['local']:
        for name, sha in want['branches']:
            local = git(repo, 'rev-parse', '--verify', '--quiet', f'refs/heads/{name}', ok=(0, 1)).stdout.strip()
            if not local:
                found.append(f'{short(sha)} is not on the local branch {name}: there is no local branch {name}')
            elif not holds(repo, local, sha):
                found.append(f'{short(sha)} is not on the local branch {name} ({short(local)})')
    if want['clean']:
        done = git(repo, 'status', '--porcelain=v1', '--untracked-files=all')
        found += [f'a change not committed: {line}' for line in sorted(done.stdout.splitlines()) if line.strip()]
    return found


def closing_report(found):
    """Prints the pending lines and the verdict; 0 when nothing is pending, 1 otherwise."""
    for line in found:
        print(f'pending: {line}')
    if found:
        print(f'closing check: failed ({len(found)} pending)')
        return 1
    print('closing check: passed')
    return 0


def closing(args, flow, updates, tags, down):
    """The closing check at the end of a publication: the branches and the tags it published, and with down no way
    down pending; nothing in a dry run or when nothing was published."""
    if args.dry_run or not (updates or tags):
        return 0
    want = {'branches': [(name, new) for name, _old, new, _how in updates], 'tags': list(tags), 'local': False,
            'clean': False, 'down': down, 'gone': [], 'pr': []}
    return closing_report(closing_check(args.repo, flow, args.timeout, want))


def pairs(repo, option, values, kind):
    """The <name>=<rev> values of a repeated option: each name a valid branch or tag name, each rev a commit of the
    repository, given as its full id."""
    found = []
    for value in values or []:
        name, sep, rev = value.partition('=')
        if not sep or not name or not rev or not ref_ok(repo, f'refs/{kind}/{name}'):
            raise Usage(f'{option}: not <name>=<sha>: {value!r}')
        found.append((name, resolve(repo, rev, option)))
    return found


def run_check(args, flow):
    """The closing check, read only: what is missing on the remote, the local branches and the working tree."""
    repo = args.repo
    for name in (args.gone or []) + (args.pr_branch or []):
        if not ref_ok(repo, f'refs/heads/{name}'):
            raise Usage(f'not a branch name: {name!r}')
    want = {'branches': pairs(repo, '--branch', args.branch, 'heads'), 'tags': pairs(repo, '--tag', args.tag, 'tags'),
            'local': args.local, 'clean': args.clean, 'down': args.down, 'gone': args.gone or [],
            'pr': args.pr_branch or []}
    return closing_report(closing_check(repo, flow, args.timeout, want))


# ---------- The lock ----------


def lock_line(what, session):
    """The line of a lock this process takes: its pid, host, session, what it runs and since when (UTC)."""
    since = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    return f'pid={os.getpid()} host={socket.gethostname()} session={session} what={what} since={since}\n'


def read_owner(lock):
    """The owner of the lock folder lock: its raw line and its fields, or None when it has no readable line (being
    taken, or broken)."""
    try:
        with open(os.path.join(lock, 'owner'), encoding='utf-8') as handle:
            raw = handle.read()
    except (OSError, UnicodeDecodeError):
        return None
    match = LOCK_LINE.match(raw.strip())
    if not match:
        return None
    pid, host, session, what, since = match.groups()
    return {'raw': raw, 'pid': int(pid), 'host': host, 'session': session, 'what': what, 'since': since}


def alive(owner):
    """True when the owner's process may still run: on this host, a pid that exists; on another host, always, since
    it cannot be told from here."""
    if owner['host'] != socket.gethostname():
        return True
    if owner['pid'] <= 0:
        return False
    try:
        os.kill(owner['pid'], 0)
    except ProcessLookupError:
        return False
    except OSError:
        return True
    return True


def held_by(owner, place):
    """The refusal of a lock held by a live process."""
    return Refused(f'{owner["what"]} is running in {place} since {owner["since"]} (pid {owner["pid"]})',
                   [f'it runs on {owner["host"]}' + (f', session {owner["session"]}' if owner['session'] else '')
                    + ': wait for it to end, then run again'])


def take(folder, place, what, session, dry):
    """Takes the lock <folder>/lock for place (the repository, named in a refusal): a folder made with mkdir, atomic,
    holding the file owner with the lock line. Held by a live process: refused. Held by a process that is gone: moved
    aside atomically, removed, taken, with an attention line on stderr. A dry run only checks it and takes nothing.
    Returns the (lock, line) taken, or None."""
    lock = os.path.join(folder, 'lock')
    if not os.path.isdir(folder):
        raise Usage(f'--lock {folder}: not a folder')
    for _ in range(5):
        if dry:
            if not os.path.isdir(lock):
                return None
        else:
            try:
                os.mkdir(lock)
            except FileExistsError:
                pass
            except OSError as err:
                raise Usage(f'--lock {folder}: cannot make {lock}: {err}') from err
            else:
                line = lock_line(what, session)
                with open(os.path.join(lock, 'owner'), 'w', encoding='utf-8') as handle:
                    handle.write(line)
                return lock, line
        owner = read_owner(lock)
        if owner is None:
            raise Refused(f'the lock {lock} is held and has no owner line: a run is taking it, or one stopped while '
                          'taking it', [f'when no run is going, remove it: rm -r {shlex.quote(lock)}'])
        if alive(owner):
            raise held_by(owner, place)
        gone = (f'attention: the lock of {place} was held by {owner["what"]} since {owner["since"]} (pid '
                f'{owner["pid"]}), a process that is gone')
        if dry:
            print(f'{gone}: a run would take it over', file=sys.stderr)
            return None
        aside = f'{lock}.gone.{os.getpid()}'
        try:
            os.rename(lock, aside)
        except OSError:
            continue
        if (read_owner(aside) or {}).get('raw') != owner['raw']:
            with contextlib.suppress(OSError):
                os.rename(aside, lock)
            continue
        shutil.rmtree(aside, ignore_errors=True)
        print(f'{gone}: taken over', file=sys.stderr)
    raise Refused(f'the lock {lock} kept changing while it was taken: run again')


def release(held):
    """Removes each lock taken, last first, only while it still holds this run's own line."""
    for lock, line in reversed(held):
        owner = read_owner(lock)
        if owner and owner['raw'] == line:
            with contextlib.suppress(OSError):
                os.remove(os.path.join(lock, 'owner'))
                os.rmdir(lock)


class Stopped(Exception):
    """A signal that stops the run while it holds a lock: exit 1, the lock released on the way out."""


def stop(signum, _frame):
    """Turns SIGTERM and SIGHUP into Stopped, so the locks are released whatever ends the run."""
    raise Stopped(f'stopped by {signal.Signals(signum).name}')


@contextlib.contextmanager
def holding(locks, what, session, dry):
    """Holds a lock per repository for the body: locks, a list of (folder, place) pairs, all taken before anything
    moves, in their order; a lock refused releases those taken. Every lock is released at the end, whatever the exit.
    Any command that runs over one repository or several takes its locks through here."""
    held, saved = [], {}
    try:
        for name in ('SIGTERM', 'SIGHUP'):
            number = getattr(signal, name, None)
            if number is not None:
                saved[number] = signal.signal(number, stop)
        seen = set()
        for folder, place in locks:
            if folder in seen:
                continue
            seen.add(folder)
            got = take(folder, place, what, session, dry)
            if got:
                held.append(got)
        yield
    finally:
        release(held)
        for number, handler in saved.items():
            signal.signal(number, handler)


def locks_of(args):
    """The locks a run of args takes: one (folder, repository) pair per repository; adopt, over several, gives one
    per repository the same way."""
    return [(args.lock, args.repo)] if args.lock else []


def what_of(args):
    """What a run of args is, as the lock line and a refusal name it."""
    target = {'promote': args.to, 'fix': args.on, 'down': args.into, 'prove': args.commit}.get(args.command)
    return f'publication {args.command}' + (f' {target}' if target else '')


def run_lock(args):
    """Runs the command under the lock of the folder; its exit code, or 1 when the lock is held."""
    if args.dry_run:
        with holding([(args.folder, args.folder)], args.what, args.session, True):
            print('dry run: would run under the lock of ' + args.folder + ': ' + shlex.join(args.argv))
        return 0
    with holding([(args.folder, args.folder)], args.what, args.session, False):
        try:
            return subprocess.run(args.argv, check=False).returncode
        except OSError as err:
            raise Usage(f'lock: {args.argv[0]} cannot run: {err}') from err


# ---------- The log ----------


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
        log_append(args.log, {'branch': branch, 'repo': args.repo, 'run': run, 'sha': sha, 'step': step,
                              'target': target})


def unfinished(args, flow, run, target):
    """The run's last push of target in the log with no tag after it, when target takes a tag (a template of the
    flow, or the caller's --tag): (that entry, the run's entries), or None."""
    if not args.log or not (flow['tags'].get(target) or args.tag):
        return None
    mine = [e for e in log_read(args.log) if e.get('repo') == args.repo and e.get('run') == run]
    pushes = [i for i, e in enumerate(mine) if e.get('step') == 'pushed' and e.get('target') == target]
    if not pushes or any(e.get('step') == 'tagged' for e in mine[pushes[-1] + 1:]):
        return None
    return mine[pushes[-1]], mine


def finish(args, flow, state, run, left, down, order=None):
    """Resumes a run of the log stopped after its push and before its tag: the target must still be at the logged
    commit, a tested step of it logged; then only its tag is published (or logged, when the remote has it already).
    order: the line of the order of the run, spent when the tag is pushed and the closing check passes."""
    entry, mine = left
    repo, remote, target, sha = args.repo, flow['remote'], entry['target'], entry.get('sha', '')
    tip = state['heads'][target]
    if tip != sha:
        raise Refused(f'{remote}/{target} is at {short(tip)}, no longer at {short(sha)} that {run} pushed in the log '
                      f'{args.log}: the run cannot resume',
                      ['if that run is over, log its missing step with the log command, or give a new --log'])
    if not any(e.get('step') == 'tested' and e.get('sha') == sha for e in mine):
        raise Refused(f'the log {args.log} has no tested step of {short(sha)} for {run}: the run cannot resume')
    if args.tag:
        return finish_tags(args, flow, state, run, entry, down, order)
    version = version_at(repo, flow, sha)
    print(f'resume {run}: {target} {short(sha)} pushed, its tag missing, version {dotted(version)}')
    head = re.escape(flow['tags'][target].replace('{version}', dotted(version))).replace(re.escape('{n}'), r'\d+')
    there = sorted(name for name, at in state['tags'].items() if at == sha and re.fullmatch(head, name))
    if there:
        print(f'tag {there[-1]} {short(sha)} (already on {remote})')
        logged(args, 'tagged', run, entry.get('branch', ''), there[-1], sha)
        print(summary(flow, [], [], args.dry_run))
        return 0
    tag = next_tag(flow, state['tags'], target, version)
    tags = [(tag, sha)]
    publish(repo, flow, [], tags, args.dry_run, args.timeout,
            pushed=lambda: logged(args, 'tagged', run, entry.get('branch', ''), tag, sha))
    print(summary(flow, [], tags, args.dry_run))
    code = closing(args, flow, [(target, sha, sha, '')], tags, down)
    return order_spend(args, order, code, order_by(args, [], tags))


def finish_tags(args, flow, state, run, entry, down, order):
    """finish with the caller's --tag: each tag checked as a publication checks it; those the remote holds on the
    logged commit already are logged, not pushed again; the others pushed, in one atomic push."""
    target, sha, branch = entry['target'], entry.get('sha', ''), entry.get('branch', '')
    tags, present, reuse = caller_tags(args.repo, flow, state, args.tag, sha)
    print(f'resume {run}: {target} {short(sha)} pushed, its tag missing, tags {" ".join(args.tag)}')
    if not tags:
        for name, at in present:
            print(f'tag {name} {short(at)} (already on {flow["remote"]})')
            logged(args, 'tagged', run, branch, name, at)
        print(summary(flow, [], [], args.dry_run))
        return 0
    publish(args.repo, flow, [], tags, args.dry_run, args.timeout, present=present, reuse=reuse,
            pushed=lambda: [logged(args, 'tagged', run, branch, name, at) for name, at in tags + present])
    print(summary(flow, [], tags, args.dry_run))
    code = closing(args, flow, [(target, sha, sha, '')], tags + present, down)
    return order_spend(args, order, code, order_by(args, [], tags))


def logged_fix(args, flow, heads):
    """The last fix of the log whose way down is pending: a branch below its target lacks its commit. Its target
    must still hold the logged commit, or the run is refused. Found by the log alone, its fix branch may be gone."""
    if not args.log:
        return None
    chain = flow['branches']
    for entry in reversed([e for e in log_read(args.log) if e.get('repo') == args.repo]):
        target = entry.get('target')
        if entry.get('step') != 'pushed' or entry.get('run') != f'fix {target}' or target not in chain[1:]:
            continue
        sha, below = entry.get('sha', ''), chain[:chain.index(target)]
        if not has_commit(args.repo, sha) or not ancestor(args.repo, sha, heads[target]):
            raise Refused(f'{flow["remote"]}/{target} ({short(heads[target])}) no longer holds {short(sha)}, the fix '
                          f'of the log {args.log}: its way down cannot be found')
        return entry if any(not ancestor(args.repo, sha, heads[b]) for b in below) else None
    return None


def run_log(args):
    """Appends one step to the log."""
    entry = {'branch': args.branch, 'repo': args.repo, 'run': args.run, 'sha': args.sha, 'step': args.step,
             'target': args.target}
    if args.dry_run:
        print(f'dry run: would log {args.step} {args.run} {args.target} {short(args.sha)}')
        return 0
    log_append(args.file, entry)
    print(f'logged: {args.step} {args.run} {args.target} {short(args.sha)}')
    return 0


# ---------- The order ----------


def order_time(value):
    """The time of an order, an aware datetime, from its ISO text (a time with no offset is UTC); None when it is not
    one."""
    if not isinstance(value, str) or not value:
        return None
    text = value[:-1] + '+00:00' if value.endswith(('Z', 'z')) else value
    try:
        moment = datetime.datetime.fromisoformat(text)
    except ValueError:
        return None
    return moment if moment.tzinfo else moment.replace(tzinfo=datetime.timezone.utc)


def order_find(path, kind, target, max_age):
    """The line number of the newest order of kind and target in the order file path, younger than max_age hours and
    not spent: (that number, None), or (None, why none counts). A missing file holds no order."""
    try:
        with open(path, encoding='utf-8') as handle:
            lines = handle.read().splitlines()
    except FileNotFoundError:
        return None, 'the file does not exist'
    except (OSError, UnicodeDecodeError) as err:
        raise Usage(f'--order {path}: cannot be read: {err}') from err
    orders, spent = [], set()
    for number, line in enumerate(lines, 1):
        try:
            item = json.loads(line)
        except ValueError:
            continue
        if not isinstance(item, dict):
            continue
        if isinstance(item.get('spent'), int) and not isinstance(item.get('spent'), bool):
            spent.add(item['spent'])
        elif item.get('kind') == kind and item.get('target') == target:
            orders.append((number, order_time(item.get('at'))))
    if not orders:
        return None, 'none was given'
    now = datetime.datetime.now(datetime.timezone.utc)
    why = None
    for number, moment in reversed(orders):
        if number in spent:
            why = why or f'the order on line {number} is spent'
        elif moment is None:
            why = why or f'the order on line {number} has no ISO time in "at"'
        elif moment > now + datetime.timedelta(minutes=5):
            why = why or f'the order on line {number} is dated in the future'
        elif now - moment > datetime.timedelta(hours=max_age):
            why = why or f'the order on line {number} is older than {max_age:g} hours'
        else:
            return number, None
    return None, why


def order_take(args, kind, target):
    """The order a publication of kind on target requires: with --order, the line number of a valid order, otherwise
    refused before anything is published; without --order, None. Every command that takes --order (promote, fix,
    down, and adopt with them) asks it through here before its first push."""
    if not getattr(args, 'order', None):
        return None
    number, why = order_find(args.order, kind, target, args.order_max_age)
    if number is None:
        hint = f' ({args.order_hint})' if args.order_hint else ''
        raise Refused(f'no order {kind} {target} in {args.order}{hint}', [why])
    return number


def order_spend(args, number, code, published):
    """Spends the order of line number: a spent line appended, only when the publication pushed (published), its closing
    check passed (code 0) and it is not a dry run. Returns code, so a command ends with it."""
    if number is None or code != 0 or not published or args.dry_run:
        return code
    entry = {'by': ' '.join(published), 'spent': number}
    try:
        with open(args.order, 'a', encoding='utf-8') as handle:
            handle.write(json.dumps(entry, sort_keys=True) + '\n')
            handle.flush()
            os.fsync(handle.fileno())
    except OSError as err:
        raise Usage(f'--order {args.order}: the order is not spent, it cannot be written: {err}') from err
    print(f'order spent: line {number} of {args.order}')
    return code


def order_by(args, updates, tags):
    """What a publication published, the words of its spent line: what it ran, each branch and its new commit, each
    tag; empty when it published nothing."""
    if not (updates or tags):
        return []
    return ([what_of(args) + ':'] + [f'{name} {short(new)}' for name, _old, new, _how in updates]
            + [name for name, _sha in tags])


def run_order_check(args):
    """Answers whether the order file holds a valid order of --kind and --target; writes nothing."""
    number = order_take(args, args.kind, args.target)
    print(f'order: {args.kind} {args.target} on line {number} of {args.order}')
    return 0


def order_options(parser):
    """Adds --order, --order-max-age and --order-hint to a parser: the same options on every command that takes
    them."""
    parser.add_argument('--order')
    parser.add_argument('--order-max-age')
    parser.add_argument('--order-hint')


def check_order(args, takes):
    """Checks the order options of a command: takes, whether it takes them; --order-max-age and --order-hint only with
    --order; --order an absolute path; the maximum age a positive number of hours, default 12."""
    for name in ('order', 'order_max_age', 'order_hint'):
        if getattr(args, name) is not None and not takes:
            raise Usage(f'{args.command} does not take --{name.replace("_", "-")}')
    if args.order is None:
        if args.order_max_age is not None or args.order_hint is not None:
            raise Usage('--order-max-age and --order-hint go with --order')
        args.order_max_age = ORDER_MAX_AGE
        return
    args.order = absolute('--order', args.order)
    if args.order_hint is not None and ('\n' in args.order_hint or '\r' in args.order_hint
                                        or not args.order_hint.strip()):
        raise Usage(f'--order-hint: one line of text: {args.order_hint!r}')
    if args.order_max_age is None:
        args.order_max_age = ORDER_MAX_AGE
    elif not re.fullmatch(r'[0-9]{1,6}(\.[0-9]{1,6})?', args.order_max_age) or not float(args.order_max_age) > 0:
        raise Usage(f'--order-max-age: not a positive number of hours: {args.order_max_age!r}')
    else:
        args.order_max_age = float(args.order_max_age)


# ---------- Command line ----------

NEEDS = {
    'status': (set(), set()),
    'prove': ({'plan', 'commit', 'base'}, set()),
    'promote': ({'plan', 'to'}, {'ref'}),
    'fix': ({'plan', 'on', 'ref'}, set()),
    'down': (set(), {'into', 'ref', 'plan'}),
    'check': (set(), set()),
}
CHECK_OPTIONS = ('branch', 'tag', 'gone', 'pr_branch', 'local', 'clean', 'down')
OPTIONS = ('plan', 'to', 'on', 'into', 'ref', 'commit', 'base')


def check_args(args):
    """Each command takes its own options: the required ones present, no other one; down takes --into, --ref and
    --plan all together or none."""
    required, optional = NEEDS[args.command]
    given = {name for name in OPTIONS if getattr(args, name) is not None}
    missing = sorted(required - given)
    extra = sorted(given - required - optional)
    if missing:
        raise Usage(f'{args.command} needs ' + ', '.join(f'--{m}' for m in missing))
    if extra:
        raise Usage(f'{args.command} does not take ' + ', '.join(f'--{e}' for e in extra))
    if args.command == 'down' and given & optional and given & optional != optional:
        raise Usage(f'{args.command}: --into, --ref and --plan go together')
    if args.from_path is not None and args.command not in ('promote', 'fix'):
        raise Usage(f'{args.command} does not take --from')
    if args.from_path is not None and args.ref is None:
        raise Usage('--from goes with --ref')
    checks = sorted(name for name in CHECK_OPTIONS if getattr(args, name)
                    and not (name == 'tag' and args.command in ORDERED))
    if args.command != 'check' and checks:
        raise Usage(f'{args.command} does not take ' + ', '.join('--' + c.replace('_', '-') for c in checks))
    if args.command == 'check' and not args.branch:
        raise Usage('check needs --branch')
    for name in ('to', 'on', 'into', 'ref', 'commit', 'base'):
        value = getattr(args, name)
        if value is not None and (not value or value.startswith('-') or '\n' in value):
            raise Usage(f'--{name}: not a branch or a revision: {value!r}')
    for name in ('lock', 'session', 'log'):
        if getattr(args, name) is not None and args.command not in LOCKED:
            raise Usage(f'{args.command} does not take --{name}')
    if args.session is not None and args.lock is None:
        raise Usage('--session goes with --lock')
    check_order(args, args.command in ORDERED)
    args.session = check_session(args.session)
    if args.timeout is None:
        args.timeout = TIMEOUT
    elif args.command == 'prove':
        raise Usage('prove does not take --timeout: it makes no network call')
    elif not re.fullmatch(r'[1-9][0-9]{0,5}', args.timeout):
        raise Usage(f'--timeout: not a whole number of seconds from 1: {args.timeout!r}')
    else:
        args.timeout = int(args.timeout)


def check_tags(repo, names):
    """The --tag of promote, fix and down: each a valid tag name, given once."""
    seen = set()
    for name in names or []:
        if not name or name.startswith('-') or '\n' in name or not ref_ok(repo, f'refs/tags/{name}'):
            raise Usage(f'--tag: not a tag name: {name!r}')
        if name in seen:
            raise Usage(f'--tag {name}: given twice')
        seen.add(name)


def check_session(value):
    """The session of a lock line: empty when not given, otherwise one word with no blank."""
    if value is None:
        return ''
    if not re.fullmatch(r'\S+', value):
        raise Usage(f'--session: one word with no blank: {value!r}')
    return value


def parse_lock(argv):
    """The arguments of lock: <folder> --what <text> [--session <id>] [--dry-run] -- <command...>."""
    if '--' not in argv:
        raise Usage('lock needs -- <command...>')
    cut = argv.index('--')
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument('folder')
    parser.add_argument('--what')
    parser.add_argument('--session')
    parser.add_argument('--dry-run', action='store_true')
    try:
        args = parser.parse_args(argv[:cut])
    except SystemExit:
        raise Usage('lock: <folder> --what <text> [--session <id>] [--dry-run] -- <command...>') from None
    args.argv = argv[cut + 1:]
    if not args.argv:
        raise Usage('lock needs -- <command...>')
    if not args.what or '\n' in args.what or '\r' in args.what or args.what != args.what.strip():
        raise Usage(f'lock needs --what, one line of text: {args.what!r}')
    args.folder = absolute('<folder>', args.folder)
    args.session = check_session(args.session)
    return args


def parse_log(argv):
    """The arguments of log: <file> <step> --repo <repo> --run <run> --branch <b> --target <t> --sha <sha>."""
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument('file')
    parser.add_argument('step')
    for name in ('repo', 'run', 'branch', 'target', 'sha'):
        parser.add_argument(f'--{name}')
    parser.add_argument('--dry-run', action='store_true')
    try:
        args = parser.parse_args(argv)
    except SystemExit:
        raise Usage('log: <file> <step> --repo <repo> --run <run> --branch <b> --target <t> --sha <sha>') from None
    args.file = absolute('<file>', args.file)
    if args.step not in STEPS:
        raise Usage(f'log: <step> is one of {", ".join(STEPS)}: {args.step!r}')
    for name in ('run', 'branch', 'target'):
        value = getattr(args, name)
        if not value or '\n' in value or '\r' in value:
            raise Usage(f'log needs --{name}, one line of text')
    args.repo = absolute('--repo', args.repo)
    if not args.sha or not re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}', args.sha):
        raise Usage(f'log needs --sha, a full commit id: {args.sha!r}')
    return args


def parse_order_check(argv):
    """The arguments of order-check: <file> --kind <kind> --target <branch> [--order-max-age <hours>]
    [--order-hint <text>] [--dry-run]."""
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument('order')
    parser.add_argument('--kind')
    parser.add_argument('--target')
    parser.add_argument('--order-max-age')
    parser.add_argument('--order-hint')
    parser.add_argument('--dry-run', action='store_true')
    try:
        args = parser.parse_args(argv)
    except SystemExit:
        raise Usage('order-check: <file> --kind <kind> --target <branch> [--order-max-age <hours>] '
                    '[--order-hint <text>]') from None
    args.command = 'order-check'
    if args.kind not in ORDER_KINDS:
        raise Usage(f'order-check: --kind is one of {", ".join(ORDER_KINDS)}: {args.kind!r}')
    if not args.target or args.target.startswith('-') or '\n' in args.target or '\r' in args.target:
        raise Usage(f'order-check needs --target, a branch: {args.target!r}')
    check_order(args, True)
    return args


def main(argv):
    """Parse the arguments and run the command; the exit code says how it went."""
    head = argv[:argv.index('--')] if '--' in argv else argv
    if '-h' in head or '--help' in head:
        print(__doc__.strip())
        return 0
    if argv and argv[0] in ('lock', 'log', 'order-check'):
        try:
            if argv[0] == 'lock':
                return run_lock(parse_lock(argv[1:]))
            if argv[0] == 'order-check':
                return run_order_check(parse_order_check(argv[1:]))
            return run_log(parse_log(argv[1:]))
        except (Refused, Stopped) as err:
            return refusal(err)
        except Usage as err:
            sys.stdout.flush()
            print(f'publication: {err}\n{USAGE}', file=sys.stderr)
            return 2
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument('command', choices=COMMANDS)
    parser.add_argument('repo')
    parser.add_argument('--flow')
    for name in OPTIONS:
        parser.add_argument(f'--{name}')
    parser.add_argument('--from', dest='from_path')
    parser.add_argument('--timeout')
    parser.add_argument('--lock')
    parser.add_argument('--session')
    parser.add_argument('--log')
    order_options(parser)
    parser.add_argument('--dry-run', action='store_true')
    for name in ('branch', 'tag', 'gone', 'pr-branch'):
        parser.add_argument(f'--{name}', action='append')
    for name in ('local', 'clean', 'down'):
        parser.add_argument(f'--{name}', action='store_true')
    try:
        args = parser.parse_args(argv)
    except SystemExit:
        print(f'publication: {USAGE}', file=sys.stderr)
        return 2
    try:
        check_args(args)
        args.repo = absolute('<repo>', args.repo)
        args.flow = absolute('--flow', args.flow)
        if args.plan is not None:
            args.plan = absolute('--plan', args.plan)
        for name in ('lock', 'log'):
            if getattr(args, name) is not None:
                setattr(args, name, absolute(f'--{name}', getattr(args, name)))
        check_repo(args.repo)
        if args.from_path is not None:
            args.from_path = absolute('--from', args.from_path)
            if not os.path.isdir(args.from_path):
                raise Usage(f'--from is not a folder: {args.from_path}')
            git(args.from_path, 'rev-parse', '--git-dir')
        if args.command in ORDERED:
            check_tags(args.repo, args.tag)
        flow = load_flow(args.repo, args.flow)
        run = {'status': run_status, 'prove': run_prove, 'promote': run_promote, 'fix': run_fix, 'down': run_down,
               'check': run_check}
        with holding(locks_of(args), what_of(args), args.session, args.dry_run):
            return run[args.command](args, flow)
    except (Refused, Stopped) as err:
        return refusal(err)
    except Usage as err:
        sys.stdout.flush()
        print(f'publication: {err}\n{USAGE}', file=sys.stderr)
        return 2


def refusal(err):
    """Prints a refusal and what to do; exit 1."""
    sys.stdout.flush()
    print(f'refused: {err}', file=sys.stderr)
    for line in getattr(err, 'lines', []):
        print(f'  {line}', file=sys.stderr)
    return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
