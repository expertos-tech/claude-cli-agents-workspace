"""What may not leave the machine in a push from a work branch path.

What leaves is every commit of the sha pushed that the remote does not have, read with git ls-remote of that remote
(never the local tracking refs, which may be stale or copied from elsewhere). Two checks judge those commits:

- env-files  a commit that adds, changes or renames to a local env file (.env, local.settings.json), merges included.
- secrets    the secret scan: a command (argv) run with the path and the range "<sha> --not <sha>...": exit 0 none,
             1 a secret found, anything else (or no command) the scan did not run, so nothing leaves.

The same two checks judge a range a caller gives (check_range): the commits of a sha not in the refs given, each
resolved first, so a range that cannot be read is a problem, never a clean result; no remote is read.

The same scan judges a file not committed yet that a transition commit is about to carry (scan_files), and any file
given as the file it is to become (scan_source: the draft of a new request, before anything is created): its bytes are
written as a git object, in a commit of its own on the base that no ref names, and the scanner is run with the
repository and the range "<that commit> --not <base>", its contract unchanged.
"""

import os
import re
import shutil
import subprocess
import tempfile

from . import common

CHECKS = ('env-files', 'secrets')
ENV_FILE = re.compile(r'(^|/)(\.env|local\.settings\.json)$')
SCAN_TIMEOUT = 300
LS_REMOTE_TIMEOUT = 60


def remote_known(path, remote):
    """The shas of the branches the remote holds that this path has as commits (git ls-remote <remote>). Raises
    common.Refused when the remote cannot be read."""
    done = common.git(path, 'ls-remote', remote, 'refs/heads/*', check=False, timeout=LS_REMOTE_TIMEOUT)
    if done.returncode != 0:
        raise common.Refused('the remote cannot be read to know what is already there')
    known = []
    for line in done.stdout.splitlines():
        sha = line.split('\t', 1)[0].strip()
        if sha and sha not in known and common.rev(path, sha):
            known.append(sha)
    return known


def env_files(path, revs):
    """The local env files the commits of revs add, change or rename to (merges against each parent), sorted."""
    names = common.out(path, '-c', 'core.quotePath=false', 'log', '--format=', '--name-only', '-m', '--no-renames',
                       '--diff-filter=d', *revs)  # fmt: skip
    return sorted({name for name in names.splitlines() if ENV_FILE.search(name)})


def scan(path, revs, scanner):
    """Runs the secret scan on the range; returns None when it found nothing, else the problem (a secret found, or the
    scan did not run), with what the scanner printed."""
    if not scanner:
        return 'the secret scan did not run: no scanner command was given'
    try:
        done = subprocess.run(
            [*scanner, path, ' '.join(revs)],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=SCAN_TIMEOUT,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return f'the secret scan did not run ({error})'
    said = (done.stdout + done.stderr).strip()
    said = f':\n{said}' if said else ''
    if done.returncode == 0:
        return None
    if done.returncode == 1:
        return f'a secret in the commits that would leave; rewrite the commits not pushed yet without it{said}'
    return f'the secret scan did not run (exit {done.returncode}){said}'


# The author of the commits scan_files writes for the scanner: no ref names them, so they never leave.
SCAN_IDENTITY = {'GIT_AUTHOR_NAME': 'workbranch', 'GIT_AUTHOR_EMAIL': 'scan@workbranch.invalid',
                 'GIT_COMMITTER_NAME': 'workbranch', 'GIT_COMMITTER_EMAIL': 'scan@workbranch.invalid',
                 'GIT_AUTHOR_DATE': '@0 +0000', 'GIT_COMMITTER_DATE': '@0 +0000'}  # fmt: skip


def file_commit(repo, base, files, message=None):
    """(a commit on base whose tree is base's with the files given, {path relative to repo: the blob of each}) written
    as git objects no ref names. files: {path relative to repo: the absolute path of the file whose bytes it gets, or
    None for a path the commit removes, which gets no blob}; message: the commit's message, made with the repository's
    own identity (none: the commit of a scan, SCAN_IDENTITY). Raises common.Refused when git cannot write them."""
    gitdir = common.out(repo, 'rev-parse', '--absolute-git-dir')
    tmp = tempfile.mkdtemp(prefix='workbranch-scan.', dir=gitdir)
    env = {'GIT_INDEX_FILE': os.path.join(tmp, 'index'), **({} if message else SCAN_IDENTITY)}
    message = message or f'workbranch: the secret scan of {", ".join(sorted(files))}'
    blobs = {}
    try:
        common.git(repo, 'read-tree', base, env=env)
        for rel, source in sorted(files.items()):
            if source is None:
                common.git(repo, 'update-index', '--force-remove', '--', rel, env=env)
                continue
            blobs[rel] = common.out(repo, 'hash-object', '-w', '--path', rel, '--', source)
            mode = '100755' if os.access(source, os.X_OK) else '100644'
            common.git(repo, 'update-index', '--add', '--cacheinfo', f'{mode},{blobs[rel]},{rel}', env=env)
        tree = common.out(repo, 'write-tree', env=env)
        sha = common.out(repo, 'commit-tree', tree, '-p', base, '-m', message, env=env)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return sha, blobs


def scan_source(repo, base, rel, source, scanner, say=None):
    """The secret scan of the bytes of the file at source (an absolute path) as the file rel (relative to repo) of a
    commit on base that no ref names (file_commit), by the scanner (the contract of scan): (the blob scanned, False,
    '') when it found nothing; (None, True, '') for a secret found, what the scanner printed given to say; (None,
    False, why) when the scan cannot run (no scanner included), the last line the scanner printed in why, those before
    it given to say."""
    if not scanner:
        return None, False, 'no scanner command was given'
    try:
        sha, written = file_commit(repo, base, {rel: source})
    except common.Refused as error:
        return None, False, str(error)
    try:
        done = subprocess.run([*scanner, repo, f'{sha} --not {base}'], stdin=subprocess.DEVNULL, capture_output=True,
                              text=True, timeout=SCAN_TIMEOUT, check=False)  # fmt: skip
    except (OSError, subprocess.TimeoutExpired) as error:
        return None, False, str(error)
    said = (done.stdout + done.stderr).strip()
    if done.returncode == 0:
        return written[rel], False, ''
    lines = said.splitlines() if done.returncode == 1 else said.splitlines()[:-1]
    for line in lines:
        if say:
            say(line)
    if done.returncode == 1:
        return None, True, ''
    return None, False, f'exit {done.returncode}' + (f': {said.splitlines()[-1]}' if said else '')


def scan_files(repo, base, paths, scanner, say=None):
    """Runs the secret scan on each file of paths (relative to repo, not committed yet) as it is on disk, against the
    commit base (scan_source): ({path: the blob scanned}, the problems, one line each). A secret found: what the
    scanner printed is given to say, then "<file> holds a secret (the scan above); nothing changed"; a scan that cannot
    run: "the secret scan of <file> did not run (<why>)", the last line it printed in <why>, those before it given to
    say. A path not on disk is not scanned."""
    blobs, problems = {}, []
    for rel in sorted(paths):
        full = os.path.join(repo, rel)
        if not os.path.isfile(full) or os.path.islink(full):
            continue
        blob, secret, why = scan_source(repo, base, rel, full, scanner, say)
        if blob is not None:
            blobs[rel] = blob
        elif secret:
            problems.append(f'{rel} holds a secret (the scan above); nothing changed')
        else:
            problems.append(f'the secret scan of {rel} did not run ({why})')
    return blobs, problems


def known_checks(checks):
    """Raises common.Usage for a check that is not one of CHECKS."""
    unknown = [name for name in checks if name not in CHECKS]
    if unknown:
        raise common.Usage(f'not a check of what leaves: {", ".join(unknown)} (one of {", ".join(CHECKS)})')


def judge(path, revs, label, checks, scanner):
    """Judges the commits of revs (a git rev-list range) with the checks given: the problems, one text each, empty
    when they may leave (no commit in the range included). label names the range in the problem of one that cannot
    be read."""
    done = common.git(path, 'rev-list', '--count', *revs, check=False)
    if done.returncode != 0:
        return [f'the commits of {label} cannot be read']
    if int(done.stdout.strip() or 0) == 0:
        return []
    problems = []
    if 'env-files' in checks:
        found = env_files(path, revs)
        if found:
            problems.append('these commits carry a local env file: ' + ', '.join(found) +
                            '; rewrite the commits not pushed yet without it')  # fmt: skip
    if 'secrets' in checks:
        problem = scan(path, revs, scanner)
        if problem:
            problems.append(problem)
    return problems


def check(path, remote, local_sha, checks=CHECKS, scanner=None, also=None):
    """Judges what pushing local_sha to remote sends from the work branch path. checks is a subset of CHECKS; scanner
    the argv of the secret scan; also: another remote whose commits count as sent too (they were judged when they
    left; a push to a scratch destination of the path), one that cannot be read only widening what is judged.
    Returns the problems, one text each: empty, it may leave. Raises common.Usage for a check that is not one of
    CHECKS."""
    known_checks(checks)
    if not checks or common.ZERO.match(local_sha):
        return []
    try:
        known = remote_known(path, remote)
    except common.Refused as error:
        return [str(error)]
    if also:
        try:
            known += [sha for sha in remote_known(path, also) if sha not in known]
        except common.Refused:
            pass
    revs = [local_sha, *(['--not', *known] if known else [])]
    return judge(path, revs, local_sha[:12], checks, scanner)


def check_range(path, sha, refs, checks=CHECKS, scanner=None):
    """Judges the commits of sha not in the refs given (git rev-list <sha> --not <ref>...), in the repository at path,
    with no remote read: the gate's check of a range at a merge. Each of sha and refs is resolved to a commit first;
    one that names none is a problem (the range cannot be read), never a clean result. The scanner is given the
    range of the resolved shas. Returns the problems, one text each: empty, nothing found. Raises common.Usage for a
    check that is not one of CHECKS or no ref given."""
    known_checks(checks)
    if not refs:
        raise common.Usage('a range needs at least one ref after --not')
    problems = [f'{name} names no commit: the range cannot be read' for name in (sha, *refs)
                if common.rev(path, name) is None]  # fmt: skip
    if problems:
        return problems
    if not checks:
        return []
    nots = list(dict.fromkeys(common.rev(path, ref) for ref in refs))
    return judge(path, [common.rev(path, sha), '--not', *nots], f'{sha} --not {" ".join(refs)}', checks, scanner)
