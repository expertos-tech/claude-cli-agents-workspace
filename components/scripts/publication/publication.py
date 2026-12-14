#!/usr/bin/env python3
"""publication: publish a git flow to its remote: promotions up a chain of branches with their version tags, a fix on
a branch above the first and its way down, each in one atomic push, never forced.

Usage:
  publication.py status  <repo> --flow <file> [--timeout <s>] [--dry-run]
  publication.py prove   <repo> --flow <file> --plan <program> --commit <rev> --base <rev> [--dry-run]
  publication.py promote <repo> --flow <file> --plan <program> --to <branch> [--timeout <s>] [--dry-run]
  publication.py fix     <repo> --flow <file> --plan <program> --on <branch> --ref <rev> [--timeout <s>] [--dry-run]
  publication.py down    <repo> --flow <file> [--into <branch> --ref <rev> --plan <program>] [--timeout <s>]
                         [--dry-run]
  publication.py check   <repo> --flow <file> --branch <b>=<sha>... [--tag <t>=<sha>...] [--local] [--clean]
                         [--down] [--gone <branch>...] [--pr-branch <b>...] [--timeout <s>] [--dry-run]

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
  --timeout <s>       the time limit of each network call (every fetch, ls-remote and push), in seconds, a whole
                      number from 1; default 120. A call that passes it is stopped and the run refused
  --dry-run           runs every check and says what it would publish; fetches, records, pushes and writes nothing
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
           changelog holds at that commit
  fix      moves --on to --ref, a commit built on its tip, with its tag, and brings it down to every branch below
           (a fast-forward or a merge commit), in the same atomic push; a way down that conflicts is left pending
  down     brings down what a branch holds and the one below it lacks, from the top of the chain; with --into and
           --ref, a merge the person resolved for that branch, proven against its tip
  check    the closing check, read only (one ls-remote, nothing fetched or written): one pending line per thing
           missing, then the verdict. promote, fix and down run it at their end on what they published (its branches,
           its tags and, but after a way down stopped by a conflict, no way down pending); a check that fails there
           makes the command exit 1 after the publication, nothing undone

Refused (exit 1), nothing published:
  - a promotion or a fix while a way down is pending (a branch holds commits a branch below it lacks);
  - a commit with no recorded pass of the plan against the tip it is published over;
  - a changelog with entries under Unreleased, with no version, or a version not newer than the last released;
  - nothing to publish; a push the remote rejects (the push is atomic: all of it or nothing);
  - anything that would need a forced push: it says why and prints the command for the person to run;
  - a network call that passes --timeout: it names the call; a fetch or ls-remote stops before anything is pushed,
    and a push stopped by it is atomic, so the remote took all of it or nothing (status says which).

What it prints, on stdout, with no clock and no environment in it:
  branch <name> <old>..<new> [(<how>)]   a branch it publishes (status: branch <name> <sha> [<tags>])
  tag <name> <commit>                    a tag it publishes, annotated
  pending: ...                           a way down left to do, with the next commands
  published: ... | dry run: ...          the last line of the publication
  pending: <what>                        check: a thing missing; a remote that cannot be read is one too
  closing check: passed | failed (<n> pending)   the closing check's verdict, the last line after a publication
  A refusal goes to stderr as refused: <reason>, with what to do; an error as publication: <reason>.

Exit: 0 done (a fix whose way down conflicts is published, its way down pending); 1 refused, or a proof that failed,
or a way down stopped by a conflict, or a closing check that failed; 2 a usage or environment error.

Examples:
  publication.py status  /srv/acme --flow /srv/acme-flow.json
  publication.py prove   /srv/acme --flow /srv/acme-flow.json --plan /srv/plan.sh --commit origin/developer \\
    --base origin/qa
  publication.py promote /srv/acme --flow /srv/acme-flow.json --plan /srv/plan.sh --to qa --dry-run
  publication.py fix     /srv/acme --flow /srv/acme-flow.json --plan /srv/plan.sh --on main --ref fix/billing-api
  publication.py check   /srv/acme --flow /srv/acme-flow.json --branch main=<sha> --tag v1.2.1=<sha> --down \\
    --gone fix/billing-api
"""

import argparse
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile

USAGE = ('usage: publication.py status|prove|promote|fix|down|check <repo> --flow <file> [--plan <program>] '
         '[--to <branch>] [--on <branch>] [--into <branch>] [--ref <rev>] [--commit <rev>] [--base <rev>] '
         '[--branch <b>=<sha>]... [--tag <t>=<sha>]... [--local] [--clean] [--down] [--gone <branch>]... '
         '[--pr-branch <b>]... [--timeout <s>] [--dry-run] (--help)')
TIMEOUT = 120
COMMANDS = ('status', 'prove', 'promote', 'fix', 'down', 'check')
FLOW_KEYS = ('branches', 'changelog', 'proofs', 'remote', 'tags')
VERSION_HEADING = re.compile(r'^##\s+\[?v?(\d+)\.(\d+)\.(\d+)\]?(?:\s|$)')
UNRELEASED_HEADING = re.compile(r'^##\s+\[?unreleased\]?\s*$', re.I)
SHORT = 7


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


def read_remote(repo, remote, timeout):
    """Every branch tip and every tag of the remote, read with one ls-remote within timeout seconds: two dicts of a
    name and its commit, an annotated tag given by the commit it points to."""
    heads, tags, peeled = {}, {}, {}
    for line in git_network(repo, timeout, 'ls-remote', '--heads', '--tags', remote).stdout.splitlines():
        sha, _, ref = line.partition('\t')
        if ref.startswith('refs/heads/'):
            heads[ref[len('refs/heads/'):]] = sha
        elif ref.startswith('refs/tags/') and ref.endswith('^{}'):
            peeled[ref[len('refs/tags/'):-3]] = sha
        elif ref.startswith('refs/tags/'):
            tags[ref[len('refs/tags/'):]] = sha
    tags.update(peeled)
    return heads, tags


def remote_state(repo, flow, fetch, timeout):
    """The tips of the chain's branches and the tags on the remote, read with ls-remote; with fetch, the branches'
    objects are fetched first, otherwise they must be in the repository already; each call within timeout seconds."""
    remote, branches = flow['remote'], flow['branches']
    if fetch:
        git_network(repo, timeout, 'fetch', '--quiet', '--no-tags', remote, *[f'refs/heads/{b}' for b in branches])
    heads, tags = read_remote(repo, remote, timeout)
    missing = [b for b in branches if b not in heads]
    if missing:
        raise Usage(f'the remote {remote} holds no branch {", ".join(missing)}')
    for branch in branches:
        if git(repo, 'cat-file', '-e', f'{heads[branch]}^{{commit}}', ok=(0, 1, 128)).returncode:
            raise Usage(f'{remote}/{branch} {short(heads[branch])} is not in the repository: '
                        f'run git -C {shlex.quote(repo)} fetch {remote} first')
    return {'heads': {b: heads[b] for b in branches}, 'tags': tags}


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


def require_proof(repo, flow, args, sha, base):
    """A recorded pass of the plan for sha against base; otherwise refused, with the command that records one."""
    identity = plan_identity(args.plan)
    mine = [r for r in records(repo, flow, sha) if r.get('base') == base and r.get('plan') == identity]
    if mine and mine[-1].get('result') == 'pass':
        return
    state = f'its last proof {mine[-1].get("result")}' if mine else 'no proof recorded'
    raise Refused(
        f'{short(sha)} has no recorded pass of the plan {args.plan} against {short(base)} ({state})',
        ['record it first:', '  ' + command(args, 'prove', '--commit', sha, '--base', base, plan=True)])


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


def publish(repo, flow, updates, tags, dry, timeout):
    """Prints and, but with dry, pushes the branch updates and the tags in one atomic push, never forced; then fetches
    the branches and writes the local tags; each network call within timeout seconds."""
    for name, old, new, how in updates:
        shown = short(new) if not (dry and how.startswith('merge of') and not how.endswith('resolved')) else 'merge'
        print(f'branch {name} {short(old)}..{shown}' + (f' ({how})' if how else ''))
    for name, sha in tags:
        print(f'tag {name} {short(sha)}')
    if dry or not (updates or tags):
        return
    made = [(name, make_tag(repo, name, sha)) for name, sha in tags]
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
    state = remote_state(repo, flow, not args.dry_run, args.timeout)
    heads = state['heads']
    no_pending(repo, flow, heads, args, f'no promotion to {target}')
    new, old = heads[source], heads[target]
    if new == old:
        raise Refused(f'nothing to promote: {target} already holds {source} ({short(new)})')
    if not ancestor(repo, old, new):
        raise forced(args, flow, target, old, new, f'{target} is not an ancestor of {source}',
                     f'bring {target} down into {source} first: ' + command(args, 'down'))
    version = version_at(repo, flow, new)
    tag = next_tag(flow, state['tags'], target, version)
    require_proof(repo, flow, args, new, old)
    print(f'promote {target}: {source} {short(new)}, version {dotted(version)}')
    updates = [(target, old, new, f'fast-forward to {source}')]
    tags = [(tag, new)] if tag else []
    publish(repo, flow, updates, tags, args.dry_run, args.timeout)
    print(summary(flow, updates, tags, args.dry_run))
    return closing(args, flow, updates, tags, True)


def run_fix(args, flow):
    """Moves --on to --ref with its tag and brings it down the chain, in one atomic push."""
    repo, chain = args.repo, flow['branches']
    level = args.on
    if level not in chain[1:]:
        raise Usage(f'--on {level}: not a branch of the chain above the first ({", ".join(chain[1:])}); '
                    f'work on {chain[0]} is not a fix')
    sha = resolve(repo, args.ref, '--ref')
    state = remote_state(repo, flow, not args.dry_run, args.timeout)
    heads = state['heads']
    no_pending(repo, flow, heads, args, f'no fix on {level}')
    tip = heads[level]
    if sha == tip:
        raise Refused(f'nothing to fix: --ref is the tip of {flow["remote"]}/{level} ({short(tip)})')
    if not ancestor(repo, tip, sha):
        raise forced(args, flow, level, tip, sha,
                     f'--ref {short(sha)} is not built on {flow["remote"]}/{level} ({short(tip)}): publishing it '
                     f'would drop the {commits(count(repo, sha, tip))} of {level} it lacks',
                     f'build the fix on {flow["remote"]}/{level} ({short(tip)}), prove it and run fix again')
    version = version_at(repo, flow, sha)
    tag = next_tag(flow, state['tags'], level, version)
    require_proof(repo, flow, args, sha, tip)
    print(f'fix {level}: {short(sha)}, version {dotted(version)}')
    after = dict(heads, **{level: sha})
    with Quarantine(repo, args.dry_run) as env:
        down, conflict = way_down(args, flow, after, chain.index(level), None, env)
        updates = [(level, tip, sha, 'fix')] + down
        tags = [(tag, sha)] if tag else []
        publish(repo, flow, updates, tags, args.dry_run, args.timeout)
    for line in conflict_lines(args, flow, conflict) if conflict else []:
        print(line)
    print(summary(flow, updates, tags, args.dry_run))
    return closing(args, flow, updates, tags, conflict is None)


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
    if resolved:
        require_proof(repo, flow, args, resolved[1], heads[resolved[0]])
    with Quarantine(repo, args.dry_run) as env:
        updates, conflict = way_down(args, flow, heads, len(chain) - 1, resolved, env)
        publish(repo, flow, updates, [], args.dry_run, args.timeout)
    if conflict:
        for line in conflict_lines(args, flow, conflict):
            print(line)
    if updates or not conflict:
        print(summary(flow, updates, [], args.dry_run))
    code = closing(args, flow, updates, [], conflict is None)
    return 1 if conflict else code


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


# ---------- Command line ----------

NEEDS = {
    'status': (set(), set()),
    'prove': ({'plan', 'commit', 'base'}, set()),
    'promote': ({'plan', 'to'}, set()),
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
    if optional and given & optional and given & optional != optional:
        raise Usage(f'{args.command}: --into, --ref and --plan go together')
    checks = sorted(name for name in CHECK_OPTIONS if getattr(args, name))
    if args.command != 'check' and checks:
        raise Usage(f'{args.command} does not take ' + ', '.join('--' + c.replace('_', '-') for c in checks))
    if args.command == 'check' and not args.branch:
        raise Usage('check needs --branch')
    for name in ('to', 'on', 'into', 'ref', 'commit', 'base'):
        value = getattr(args, name)
        if value is not None and (not value or value.startswith('-') or '\n' in value):
            raise Usage(f'--{name}: not a branch or a revision: {value!r}')
    if args.timeout is None:
        args.timeout = TIMEOUT
    elif args.command == 'prove':
        raise Usage('prove does not take --timeout: it makes no network call')
    elif not re.fullmatch(r'[1-9][0-9]{0,5}', args.timeout):
        raise Usage(f'--timeout: not a whole number of seconds from 1: {args.timeout!r}')
    else:
        args.timeout = int(args.timeout)


def main(argv):
    """Parse the arguments and run the command; the exit code says how it went."""
    if '-h' in argv or '--help' in argv:
        print(__doc__.strip())
        return 0
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument('command', choices=COMMANDS)
    parser.add_argument('repo')
    parser.add_argument('--flow')
    for name in OPTIONS:
        parser.add_argument(f'--{name}')
    parser.add_argument('--timeout')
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
        check_repo(args.repo)
        flow = load_flow(args.repo, args.flow)
        run = {'status': run_status, 'prove': run_prove, 'promote': run_promote, 'fix': run_fix, 'down': run_down,
               'check': run_check}
        return run[args.command](args, flow)
    except Refused as err:
        sys.stdout.flush()
        print(f'refused: {err}', file=sys.stderr)
        for line in err.lines:
            print(f'  {line}', file=sys.stderr)
        return 1
    except Usage as err:
        sys.stdout.flush()
        print(f'publication: {err}\n{USAGE}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
