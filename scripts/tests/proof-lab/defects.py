"""The planted-defects lab: a fixed set of defects and a runner that tells, for a proof command, which of them the
proof catches and how long it takes. It judges whether a faster arrangement of tests still catches what a slower one
caught.

Usage: python3 -I -B scripts/tests/proof-lab/defects.py list [--check]
       python3 -I -B scripts/tests/proof-lab/defects.py run --proof '<shell command>' [--name <arrangement>]
                                                            [--only <ids>] [--jobs <n>] [--timeout <seconds>]
                                                            [--out <json>] [--dirty] [--defect-alone]
                                                            [--clean-first] [--expect-caught]
                                                            [--tail <lines>] [--keep] [--verbose]
       python3 -I -B scripts/tests/proof-lab/defects.py compare [<json>] [--baseline <arrangement>]
       python3 -I -B scripts/tests/proof-lab/defects.py --help

A defect is one file of scripts/tests/proof-lab/defects/, <id>.json: a small deterministic edit of one real file of
this repository (README.md there says how to add one). A proof is any shell command that exits 0 when it finds nothing
wrong: a suite, a gate, a lint, several of them joined by &&.

list    Prints the defects: id, class, file, what the defect is and which check is expected to catch it.
        --check also makes every find/replace edit on the file as HEAD holds it, writing nothing: a find text that is
        not there the number of times the definition says is an error (exit 2). A patch is only checked by run.
run     For the clean tree and for each defect, a throwaway copy of this repository's HEAD:
        tmp/proof-lab/defects-<timestamp>/<id>/<repository folder> (git clone --local; tmp/ is git-ignored). In each
        copy origin/developer, origin/qa and origin/main are set to the commits this repository holds for them, so a
        proof that compares against a base works (--base origin/developer), and the push address of origin is taken
        away. The defect is made and committed in its copy, on the copy's own branch, local only, never pushed. Every
        copy is prepared before any proof starts: a definition that does not apply stops the run there (exit 2).
        Then the proof runs in each copy, with the copy as the current folder (bash -c), and the lab records:
          clean copy   pass (exit 0), fail or timeout: a proof that fails with no defect makes the arrangement
                       invalid, and its caught lines mean nothing;
          a defect     caught (exit not 0), missed (exit 0) or timeout (neither);
        with the seconds the proof took and the last lines of its output. It prints the table and records the run in
        the JSON, under the arrangement's name. The copies are removed at the end; the logs stay in
        tmp/proof-lab/defects-<timestamp>/<id>.log.
        --proof <cmd>     the proof, one shell command line, run from the root of each copy.
        --name <name>     the arrangement's name in the table and the JSON (default: the proof itself). A run with a
                          name the JSON already holds replaces it.
        --only <ids>      comma-separated defect ids, or prefixes that match one id each (01,03-caw). The clean copy
                          always runs.
        --jobs <n>        proofs run at the same time (default 1). The seconds of a proof grow when several run
                          together: compare arrangements run with the same --jobs.
        --timeout <s>     seconds one proof may take (default 1800); past it the proof and its children are stopped.
        --out <json>      the JSON to record in (default tmp/proof-lab/results.json), kept across runs:
                          {"arrangements": {"<name>": {"proof", "valid", "clean": {...}, "defects": [{"id", "class",
                          "file", "result", "caught", "exit", "seconds", "tail"}, ...], ...}}}.
        --dirty           the copies also hold what this repository has not committed (changed, deleted and new files
                          that git does not ignore), committed in the copies as a baseline before any defect. Without
                          it they hold HEAD only, and the run says so when something is uncommitted.
        --defect-alone    origin/developer, origin/qa and origin/main of every copy are the commit the copies start
                          from (HEAD, or the baseline commit of --dirty) instead of this repository's, so a proof
                          that judges the difference from a base (bash scripts/check.sh --merge --base
                          origin/developer) judges the defect alone, as a branch whose only change is the defect; the
                          clean copy is a branch with no change. The arrangement of the check of the area proofs
                          (scripts/proofs.json, gate).
        --clean-first    run the proof on the clean copy alone first, and stop there when it fails (nothing else
                          runs): for an expensive proof that may not pass yet.
        --expect-caught   every defect of the run that is not a control ("control": true in its definition, a
                          defect no mechanical check is expected to catch) must be caught: one missed, timed out or
                          not run is named ("NOT CAUGHT, expected caught: <ids>") and the run exits 1. A control the
                          proof catches is no failure. The arrangement of the check of the area proofs uses it
                          (scripts/proofs.json, gate).
        --tail <lines>    the last lines of output kept for each proof (default 12).
        --keep            leave the copies in place.
        --verbose         print the last lines of output of every proof, not only of a clean copy that fails.
compare Prints, from the JSON (default tmp/proof-lab/results.json), one column per arrangement: the result and the
        seconds of each defect, the total, and for each arrangement the defects it misses that the baseline catches
        (--baseline, default the first arrangement of the file). Exit 1 when there is one, or an arrangement is
        invalid.

Standard library only; it writes only under tmp/proof-lab/ (and --out). The copies start with an empty check ledger
(.history/), so a gate runs cold there: no CACHED line shortens a proof.
Exit codes: 0 ok (run: the proof passes on the clean copy and no proof timed out; whatever was missed, unless
--expect-caught); 1 an invalid arrangement, a timeout, a copy that could not be made, (run --expect-caught) a defect
that is not a control and was not caught, or (compare) a defect the baseline catches and another arrangement misses;
2 usage error, or a definition that cannot be read or does not apply.
Examples: python3 -I -B scripts/tests/proof-lab/defects.py list --check
          python3 -I -B scripts/tests/proof-lab/defects.py run --name syntax --jobs 4 \\
            --proof 'bash -n scripts/caw-work.sh'
          python3 -I -B scripts/tests/proof-lab/defects.py run --name gate --jobs 4 \\
              --proof 'bash scripts/check.sh --base origin/developer --i18n-pending'
          python3 -I -B scripts/tests/proof-lab/defects.py run --name merge --defect-alone --expect-caught --jobs 4 \\
              --proof 'bash scripts/check.sh --merge --proofs --base origin/developer --i18n-pending'
          python3 -I -B scripts/tests/proof-lab/defects.py compare --baseline gate
"""

import argparse
import concurrent.futures
import fcntl
import json
import os
import re
import shutil
import signal
import stat
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.realpath(__file__))
# The repository this file belongs to (three folders up: scripts/tests/proof-lab/): the work clone (or the root) whose
# HEAD the copies hold.
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
DEFECTS = os.path.join(HERE, 'defects')
LAB = os.path.join(REPO, 'tmp', 'proof-lab')
RESULTS = os.path.join(LAB, 'results.json')
EXIT_OK, EXIT_FAILED, EXIT_USAGE = 0, 1, 2
CLEAN = 'clean'
# The bases a proof may compare against: each one this repository holds as origin/<base> is set in the copies.
BASES = ('developer', 'qa', 'main')
ID_RE = re.compile(r'^[a-z0-9]+(-[a-z0-9]+)*$')
KEYS = {'id', 'class', 'file', 'description', 'expect', 'control', 'edits', 'patch'}
EDIT_KEYS = {'find', 'replace', 'count'}
# The push address of origin in a copy: nothing a proof runs there can push to this repository.
NO_PUSH = 'no-push://proof-lab'
# The identity of the commits the lab makes in its copies.
IDENTITY = {
    'GIT_AUTHOR_NAME': 'proof-lab',
    'GIT_AUTHOR_EMAIL': 'proof-lab@example.com',
    'GIT_COMMITTER_NAME': 'proof-lab',
    'GIT_COMMITTER_EMAIL': 'proof-lab@example.com',
}
DEFAULT_TIMEOUT = 1800
DEFAULT_TAIL = 12
TAIL_BYTES = 65536
STOP_WAIT = 10


class Refused(Exception):
    """A usage error, or a definition that cannot be read or does not apply: exit 2."""


class Failed(Exception):
    """The lab could not do its own work (a copy, a commit, the JSON): exit 1."""


class Parser(argparse.ArgumentParser):
    """An argument parser whose errors are Refused, so main prints them in the script's form."""

    def error(self, message):
        """Raises Refused with the message."""
        raise Refused(message)


def shown(path):
    """A path as the messages name it: relative to the repository when inside it."""
    relative = os.path.relpath(path, REPO)
    return path if relative.startswith('..') else relative


# --- The definitions ------------------------------------------------------------------------------------------------


def text_of(value, what):
    """The text of a find or replace value: a string as it is, a list of lines joined by line breaks."""
    if isinstance(value, str):
        return value
    if isinstance(value, list) and all(isinstance(line, str) for line in value):
        return '\n'.join(value)
    raise Refused(f'{what} must be a string or a list of lines')


def read_edit(raw, what):
    """One edit of a definition as (find, replace, count); Refused when it is not a valid one."""
    if not isinstance(raw, dict) or not set(raw) <= EDIT_KEYS or 'find' not in raw or 'replace' not in raw:
        raise Refused(f'{what} must hold find and replace (and count), nothing else')
    find, replace = text_of(raw['find'], f'{what}: find'), text_of(raw['replace'], f'{what}: replace')
    count = raw.get('count', 1)
    if not find or find == replace:
        raise Refused(f'{what}: find is empty or equal to replace')
    if not isinstance(count, int) or isinstance(count, bool) or count < 1:
        raise Refused(f'{what}: count must be a number from 1')
    return find, replace, count


def read_defect(path):
    """The definition of one defect file, checked: id (the file's name), class, file, description, expect, control
    (optional, true or false: false when left out), and its edits or its patch. Refused when the file is not a valid
    definition."""
    name = os.path.basename(path)
    try:
        with open(path, encoding='utf-8') as handle:
            raw = json.load(handle)
    except (OSError, ValueError) as error:
        raise Refused(f'{name}: cannot be read as JSON: {error}') from error
    if not isinstance(raw, dict) or not set(raw) <= KEYS:
        raise Refused(f'{name}: must be an object with only {", ".join(sorted(KEYS))}')
    for key in ('id', 'class', 'file', 'description', 'expect'):
        if not isinstance(raw.get(key), str) or not raw[key].strip():
            raise Refused(f'{name}: {key} is missing or empty')
    if raw['id'] + '.json' != name or not ID_RE.match(raw['id']) or raw['id'] == CLEAN:
        raise Refused(f'{name}: id must be the file name without .json, in kebab-case, and not "{CLEAN}"')
    target = raw['file']
    if os.path.isabs(target) or '..' in target.split('/') or target.startswith('.git/'):
        raise Refused(f'{name}: file must be a path inside the repository')
    if ('edits' in raw) == ('patch' in raw):
        raise Refused(f'{name}: give edits or patch, one of them')
    if not isinstance(raw.get('control', False), bool):
        raise Refused(f'{name}: control must be true or false')
    defect = {key: raw[key] for key in ('id', 'class', 'file', 'description', 'expect')}
    defect['control'] = raw.get('control', False)
    defect['edits'], defect['patch'] = [], None
    if 'patch' in raw:
        patch = raw['patch']
        if not isinstance(patch, str) or '/' in patch or not os.path.isfile(os.path.join(DEFECTS, patch)):
            raise Refused(f'{name}: patch must name a file of {shown(DEFECTS)}')
        defect['patch'] = os.path.join(DEFECTS, patch)
        return defect
    if not isinstance(raw['edits'], list) or not raw['edits']:
        raise Refused(f'{name}: edits must be a list with at least one edit')
    defect['edits'] = [read_edit(edit, f'{name}: edit {number}') for number, edit in enumerate(raw['edits'], 1)]
    return defect


def load_defects():
    """Every defect of scripts/tests/proof-lab/defects/, in the order of their ids."""
    try:
        names = sorted(name for name in os.listdir(DEFECTS) if name.endswith('.json'))
    except OSError as error:
        raise Refused(f'no defects folder: {error}') from error
    if not names:
        raise Refused(f'{shown(DEFECTS)} holds no defect')
    return [read_defect(os.path.join(DEFECTS, name)) for name in names]


def select(defects, only):
    """The defects --only names (ids, or prefixes that match one id each), in the order of the set; all without it."""
    if only is None:
        return defects
    chosen = set()
    for word in (part.strip() for part in only.split(',')):
        found = [d['id'] for d in defects if d['id'] == word] or [d['id'] for d in defects if d['id'].startswith(word)]
        if not word or len(found) != 1:
            raise Refused(f'--only {word!r} names {len(found)} defects; the ids: {", ".join(d["id"] for d in defects)}')
        chosen.add(found[0])
    return [d for d in defects if d['id'] in chosen]


def mutate(defect, text):
    """The text of the defect's file with its edits made, in order. Refused when a find text is not there the number
    of times its count says: the file changed, and the definition must follow it."""
    for number, (find, replace, count) in enumerate(defect['edits'], 1):
        found = text.count(find)
        if found != count:
            raise Refused(
                f'{defect["id"]}: edit {number}: the find text is {found} time(s) in {defect["file"]}, not {count}: '
                f'the file changed, update {shown(os.path.join(DEFECTS, defect["id"] + ".json"))}'
            )
        text = text.replace(find, replace)
    return text


# --- git ------------------------------------------------------------------------------------------------------------


def git(folder, *args, check=True, env=None):
    """Runs git in a folder and returns its output; when it fails, Failed with git's message, or None without check."""
    done = subprocess.run(['git', '-C', folder, *args], capture_output=True, text=True, env=env, check=False)
    if done.returncode != 0:
        if not check:
            return None
        why = (done.stderr.strip() or done.stdout.strip()).replace(REPO, '<clone>')
        raise Failed(f'git {" ".join(args[:2])} failed in {shown(folder)}: {why}')
    return done.stdout


def commit(copy, message):
    """Commits everything changed in a copy: local only, the lab's own identity, never pushed. False when nothing
    changed."""
    git(copy, 'add', '-A')
    if git(copy, 'diff', '--cached', '--quiet', check=False) is not None:
        return False
    git(copy, '-c', 'commit.gpgsign=false', 'commit', '-q', '-m', message, env={**os.environ, **IDENTITY})
    return True


def base_commits():
    """The commit this repository holds for each base of BASES (origin/<base>); developer is required."""
    found = {}
    for base in BASES:
        sha = git(REPO, 'rev-parse', '-q', '--verify', f'refs/remotes/origin/{base}^{{commit}}', check=False)
        if sha:
            found[base] = sha.strip()
    if 'developer' not in found:
        raise Failed('this repository has no origin/developer: fetch it first')
    return found


def uncommitted():
    """The paths this repository has not committed: changed or deleted tracked files, and new files git does not
    ignore."""
    changed = git(REPO, 'diff', '--name-only', '-z', 'HEAD')
    new = git(REPO, 'ls-files', '-z', '--others', '--exclude-standard')
    return sorted({path for path in (changed + new).split('\0') if path})


def bring(paths, copy):
    """Makes each path in a copy what this repository's working tree holds: the file, the link, or nothing."""
    for path in paths:
        source, target = os.path.join(REPO, path), os.path.join(copy, path)
        if os.path.lexists(target):
            os.remove(target)
        if not os.path.lexists(source):
            continue
        os.makedirs(os.path.dirname(target), exist_ok=True)
        if os.path.islink(source):
            os.symlink(os.readlink(source), target)
        else:
            shutil.copy2(source, target)


def clone(source, copy, bases):
    """A copy of a repository's HEAD (git clone --local): origin is this repository, with no push address, and the
    bases are set as origin/<base>."""
    os.makedirs(os.path.dirname(copy))
    command = ['git', 'clone', '-q', '--local', '-c', f'remote.origin.pushurl={NO_PUSH}', source, copy]
    done = subprocess.run(command, capture_output=True, text=True, cwd=LAB, check=False)
    if done.returncode != 0:
        raise Failed(f'git clone failed for {shown(copy)}: {done.stderr.strip().replace(REPO, "<clone>")}')
    if source != REPO:
        git(copy, 'remote', 'set-url', 'origin', REPO)
    for base, sha in bases.items():
        git(copy, 'update-ref', f'refs/remotes/origin/{base}', sha)


def plant(defect, copy):
    """Makes a defect in a copy and commits it there. Refused when it does not apply or changes nothing."""
    if defect['patch']:
        done = subprocess.run(
            ['git', '-C', copy, 'apply', defect['patch']], capture_output=True, text=True, check=False
        )
        if done.returncode != 0:
            raise Refused(f'{defect["id"]}: its patch does not apply: {done.stderr.strip().replace(copy, "<copy>")}')
    else:
        path = os.path.join(copy, defect['file'])
        try:
            with open(path, encoding='utf-8', newline='') as handle:
                text = handle.read()
        except (OSError, ValueError) as error:
            raise Refused(f'{defect["id"]}: {defect["file"]} cannot be read: {error.__class__.__name__}') from error
        with open(path, 'w', encoding='utf-8', newline='') as handle:
            handle.write(mutate(defect, text))
    if not commit(copy, f'proof-lab: plant {defect["id"]}'):
        raise Refused(f'{defect["id"]}: the defect changes nothing in {defect["file"]}')


# --- The proofs -----------------------------------------------------------------------------------------------------


def stop(process):
    """Stops a proof and its children (its process group): TERM, then KILL."""
    for sign in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(process.pid, sign)
        except OSError:
            pass
        try:
            process.wait(timeout=STOP_WAIT)
            return
        except subprocess.TimeoutExpired:
            continue


def run_proof(proof, copy, log, timeout, running):
    """Runs the proof in a copy, its output in the log; returns (exit status or None on a timeout, seconds)."""
    start = time.monotonic()
    with open(log, 'wb') as out:
        process = subprocess.Popen(
            ['bash', '-c', proof],
            cwd=copy,
            stdin=subprocess.DEVNULL,
            stdout=out,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        running.add(process)
        try:
            status = process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            stop(process)
            status = None
        finally:
            running.discard(process)
    return status, time.monotonic() - start


def tail_of(log, copy, count):
    """The last lines of a log, the paths of the copy and of this repository replaced by <copy> and <clone>."""
    with open(log, 'rb') as handle:
        handle.seek(0, os.SEEK_END)
        handle.seek(max(0, handle.tell() - TAIL_BYTES))
        text = handle.read().decode('utf-8', 'replace')
    text = text.replace(copy, '<copy>').replace(REPO, '<clone>')
    return [line.rstrip() for line in text.splitlines() if line.strip()][-count:] if count else []


def judge(defect, status):
    """The result of a proof: pass or fail on the clean copy, caught or missed on a defect, timeout on both."""
    if status is None:
        return 'timeout'
    if defect is None:
        return 'pass' if status == 0 else 'fail'
    return 'missed' if status == 0 else 'caught'


def not_caught(defects, records):
    """The ids of the defects --expect-caught requires that a run did not catch: each defect that is not a control
    and whose record is missed, timeout or absent (a clean copy that failed with --clean-first runs no defect), in the
    order of the defects."""
    results = {record['id']: record['result'] for record in records}
    return [defect['id'] for defect in defects if not defect['control'] and results.get(defect['id']) != 'caught']


def prove(job, args, run_folder, running):
    """Runs the proof of one job (a copy and its defect, None for the clean copy) and returns its record."""
    defect, copy = job
    name = defect['id'] if defect else CLEAN
    log = os.path.join(run_folder, name + '.log')
    status, seconds = run_proof(args.proof, copy, log, args.timeout, running)
    result = judge(defect, status)
    record = {'id': name, 'class': defect['class'] if defect else '-', 'file': defect['file'] if defect else '-'}
    record.update(result=result, exit=status, seconds=round(seconds, 1), tail=tail_of(log, copy, args.tail))
    if defect:
        record['caught'] = {'caught': True, 'missed': False}.get(result)
    return record


def remove(folder):
    """Deletes a folder of copies, read-only trees a proof left behind included."""

    def retry(function, path, _error):
        """Makes the path and its folder writable and tries once more."""
        for target in (os.path.dirname(path), path):
            try:
                os.chmod(target, os.stat(target).st_mode | stat.S_IRWXU)
            except OSError:
                pass
        try:
            function(path)
        except OSError:
            pass

    shutil.rmtree(folder, onerror=retry)


# --- The commands ---------------------------------------------------------------------------------------------------


def table(rows):
    """Prints rows of text in columns, the first row the header."""
    widths = [max(len(row[index]) for row in rows) for index in range(len(rows[0]))]
    for row in rows:
        print('  '.join(cell.ljust(width) for cell, width in zip(row, widths)).rstrip())


def cmd_list(args):
    """list: the defects; with --check, every find/replace edit made on HEAD's file, nothing written."""
    defects = load_defects()
    table([('ID', 'CLASS', 'FILE')] + [(d['id'], d['class'], d['file']) for d in defects])
    print()
    for defect in defects:
        print(f'{defect["id"]}: {defect["description"]}')
        print(f'    expected to catch it: {defect["expect"]}')
        if defect['control']:
            print('    control: --expect-caught does not require it')
    if not args.check:
        return EXIT_OK
    for defect in defects:
        if defect['patch']:
            print(f'check {defect["id"]}: a patch, checked only by run')
            continue
        text = git(REPO, 'show', f'HEAD:{defect["file"]}', check=False)
        if text is None:
            raise Refused(f'{defect["id"]}: HEAD has no {defect["file"]}')
        mutate(defect, text)
    print(f'check: the edits of {len(defects)} defect(s) apply to HEAD')
    return EXIT_OK


def prepare(defects, args, run_folder, bases):
    """Makes the clean copy (with --dirty, plus what is not committed, as a baseline commit) and, cloned from it, one
    copy per defect with the defect committed. Returns the jobs, the clean one first: (defect or None, copy)."""
    folder_name = os.path.basename(REPO)
    clean = os.path.join(run_folder, CLEAN, folder_name)
    clone(REPO, clean, bases)
    pending = uncommitted()
    if pending and args.dirty:
        bring(pending, clean)
        commit(clean, 'proof-lab: the uncommitted changes of the clone')
    elif pending:
        print(f'note: {len(pending)} uncommitted path(s) here are not in the copies, which hold HEAD (--dirty)')
    if args.defect_alone:
        start = git(clean, 'rev-parse', 'HEAD').strip()
        bases.update({base: start for base in bases})
        for base in bases:
            git(clean, 'update-ref', f'refs/remotes/origin/{base}', start)

    def one(defect):
        """Makes the copy of one defect."""
        copy = os.path.join(run_folder, defect['id'], folder_name)
        clone(clean, copy, bases)
        plant(defect, copy)
        return defect, copy

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
        return [(None, clean)] + list(pool.map(one, defects))


def run_jobs(jobs, args, run_folder):
    """Runs the proof of every job, --jobs at a time; with --clean-first the clean copy alone first, and nothing else
    when it fails. Returns the records in the order of the jobs; a proof still running when the lab stops is stopped."""
    running = set()
    try:
        first = []
        if args.clean_first:
            first = [prove(jobs[0], args, run_folder, running)]
            if first[0]['result'] != 'pass':
                return first
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
            rest = jobs[len(first) :]
            return first + list(pool.map(lambda job: prove(job, args, run_folder, running), rest))
    finally:
        for process in list(running):
            stop(process)


def record_run(out, name, entry):
    """Writes the run into the JSON under its arrangement's name, the other arrangements kept; one writer at a time."""
    try:
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        with open(out, 'a+', encoding='utf-8') as handle:
            fcntl.flock(handle, fcntl.LOCK_EX)
            handle.seek(0)
            text = handle.read()
            data = json.loads(text) if text.strip() else {}
            if not isinstance(data, dict) or not isinstance(data.setdefault('arrangements', {}), dict):
                raise Failed(f'{shown(out)} is not a JSON of this lab: choose another --out')
            data['arrangements'][name] = entry
            handle.seek(0)
            handle.truncate()
            json.dump(data, handle, indent=2)
            handle.write('\n')
    except (OSError, ValueError) as error:
        raise Failed(f'{shown(out)} cannot be read or written: {error}') from error


def report(name, entry, verbose):
    """Prints the table of a run and its summary lines."""
    print(f'arrangement: {name}')
    print(f'proof:       {entry["proof"]}')
    bases = ', '.join(f'origin/{base} {sha[:7]}' for base, sha in entry['bases'].items())
    dirty = ' + uncommitted changes' if entry['dirty'] else ''
    print(f'copies of:   {entry["head"][:7]} ({entry["branch"]}){dirty}; {bases}; jobs {entry["jobs"]}')
    print()
    records = [entry['clean']] + entry['defects']
    rows = [('ID', 'CLASS', 'FILE', 'RESULT', 'EXIT', 'SECONDS')]
    for record in records:
        status = '-' if record['exit'] is None else str(record['exit'])
        rows.append(
            (record['id'], record['class'], record['file'], record['result'], status, f'{record["seconds"]:.1f}')
        )
    table(rows)
    for record in records:
        if record['tail'] and (verbose or record is entry['clean'] and record['result'] != 'pass'):
            print(f'\n--- {record["id"]}: {record["result"]}, the last lines of its output')
            print('\n'.join(record['tail']))
    print()
    if not entry['valid']:
        print(f'INVALID: the proof does not pass on the clean copy ({entry["clean"]["result"]}): fix it or the tree')
    defects = entry['defects']
    if defects:
        caught = [record['id'] for record in defects if record['result'] == 'caught']
        print(f'caught {len(caught)} of {len(defects)}' + ('' if entry['valid'] else ' (meaningless: invalid)'))
        for result in ('missed', 'timeout'):
            ids = [record['id'] for record in defects if record['result'] == result]
            if ids:
                print(f'{result}: {", ".join(ids)}')
        seconds = [record['seconds'] for record in defects]
        print(
            f'seconds: clean {entry["clean"]["seconds"]:.1f}; defects total {sum(seconds):.1f}, '
            f'slowest {max(seconds):.1f}; the whole run {entry["wall_seconds"]:.1f}'
        )
    elif entry['valid']:
        print('no defect ran')


def cmd_run(args):
    """run: the copies, the proof in each, the table and the JSON."""
    if args.jobs < 1 or args.timeout <= 0 or args.tail < 0:
        raise Refused('--jobs and --timeout must be positive, --tail zero or more')
    if not args.proof.strip():
        raise Refused('--proof is empty')
    defects = select(load_defects(), args.only)
    name = args.name or args.proof
    head = git(REPO, 'rev-parse', 'HEAD').strip()
    branch = (git(REPO, 'symbolic-ref', '-q', '--short', 'HEAD', check=False) or 'detached').strip()
    bases = base_commits()
    stamp = time.strftime('%Y%m%d-%H%M%S')
    run_folder = os.path.join(LAB, f'defects-{stamp}')
    suffix = 1
    while os.path.exists(run_folder):
        suffix += 1
        run_folder = os.path.join(LAB, f'defects-{stamp}-{suffix}')
    os.makedirs(run_folder)
    started = time.monotonic()
    try:
        jobs = prepare(defects, args, run_folder, bases)
        prepared = time.monotonic() - started
        records = run_jobs(jobs, args, run_folder)
    finally:
        if not args.keep:
            for entry_name in os.listdir(run_folder):
                if os.path.isdir(os.path.join(run_folder, entry_name)):
                    remove(os.path.join(run_folder, entry_name))
            if not os.listdir(run_folder):
                os.rmdir(run_folder)
    entry = {
        'proof': args.proof,
        'started': stamp,
        'head': head,
        'branch': branch,
        'bases': bases,
        'dirty': bool(args.dirty),
        'jobs': args.jobs,
        'timeout': args.timeout,
        'valid': records[0]['result'] == 'pass',
        'prepare_seconds': round(prepared, 1),
        'wall_seconds': round(time.monotonic() - started, 1),
        'clean': records[0],
        'defects': records[1:],
        'expect_caught': bool(args.expect_caught),
        'not_caught': not_caught(defects, records[1:]) if args.expect_caught else [],
    }
    record_run(args.out, name, entry)
    report(name, entry, args.verbose)
    if args.expect_caught:
        controls = [defect['id'] for defect in defects if defect['control']]
        if entry['not_caught']:
            print(f'NOT CAUGHT, expected caught: {", ".join(entry["not_caught"])}')
        else:
            spared = f' (the control(s) {", ".join(controls)} not required)' if controls else ''
            print(f'expected caught: every defect that is not a control{spared}')
    kept = f'; copies kept in {shown(run_folder)}' if args.keep else ''
    print(f'json: {shown(args.out)}; logs: {shown(run_folder)}{kept}')
    timed_out = any(record['result'] == 'timeout' for record in records)
    return EXIT_OK if entry['valid'] and not timed_out and not entry['not_caught'] else EXIT_FAILED


def cmd_compare(args):
    """compare: one column per arrangement of the JSON, and what each misses that the baseline catches."""
    try:
        with open(args.json, encoding='utf-8') as handle:
            runs = json.load(handle)['arrangements']
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise Refused(f'{shown(args.json)} is not a JSON of this lab: {error.__class__.__name__}') from error
    if not runs:
        raise Refused(f'{shown(args.json)} holds no arrangement')
    baseline = args.baseline or next(iter(runs))
    if baseline not in runs:
        raise Refused(f'no arrangement {baseline!r}; the ones recorded: {", ".join(runs)}')
    names = [baseline] + [name for name in runs if name != baseline]
    by_id = {name: {record['id']: record for record in runs[name]['defects']} for name in names}
    ids, classes = [], {}
    for name in names:
        for record in runs[name]['defects']:
            if record['id'] not in classes:
                ids.append(record['id'])
                classes[record['id']] = record['class']

    def cell(record):
        """The result and the seconds of one proof, or a dash when it did not run."""
        return f'{record["result"]} {record["seconds"]:.1f}' if record else '-'

    rows = [('ID', 'CLASS', *names)]
    rows.append((CLEAN, '-', *(cell(runs[name]['clean']) for name in names)))
    rows += [(i, classes[i], *(cell(by_id[name].get(i)) for name in names)) for i in sorted(ids)]
    totals = []
    for name in names:
        caught = sum(1 for record in by_id[name].values() if record['result'] == 'caught')
        seconds = sum(record['seconds'] for record in by_id[name].values())
        totals.append(f'{caught}/{len(by_id[name])} {seconds:.1f}')
    rows.append(('caught, seconds', '', *totals))
    table(rows)
    print()
    status = EXIT_OK
    for name in names:
        if not runs[name].get('valid'):
            print(f'INVALID {name}: its proof does not pass on the clean copy; its results mean nothing')
            status = EXIT_FAILED
    held = {i for i, record in by_id[baseline].items() if record['result'] == 'caught'}
    for name in names[1:]:
        lost = sorted(i for i in held if i in by_id[name] and by_id[name][i]['result'] != 'caught')
        absent = sorted(i for i in held if i not in by_id[name])
        gained = sorted(i for i, r in by_id[name].items() if r['result'] == 'caught' and i not in held)
        if lost:
            print(f'{name} misses what {baseline} catches: {", ".join(lost)}')
            status = EXIT_FAILED
        elif held - set(absent):
            print(f'{name} catches everything {baseline} catches, of the defects it ran')
        if absent:
            print(f'{name} did not run: {", ".join(absent)}')
        if gained:
            print(f'{name} also catches: {", ".join(gained)}')
    return status


def parse(argv):
    """The arguments of the command line; Refused on a usage error. --help prints this file's docstring."""
    parser = Parser(prog='defects.py', add_help=False)
    parser.add_argument('--help', '-h', action='store_true')
    commands = parser.add_subparsers(dest='command')
    listing = commands.add_parser('list', add_help=False)
    listing.add_argument('--check', action='store_true')
    run = commands.add_parser('run', add_help=False)
    run.add_argument('--proof', required=True)
    run.add_argument('--name')
    run.add_argument('--only')
    run.add_argument('--jobs', type=int, default=1)
    run.add_argument('--timeout', type=float, default=DEFAULT_TIMEOUT)
    run.add_argument('--out', default=RESULTS)
    run.add_argument('--tail', type=int, default=DEFAULT_TAIL)
    for flag in ('--dirty', '--defect-alone', '--clean-first', '--expect-caught', '--keep', '--verbose'):
        run.add_argument(flag, action='store_true')
    compare = commands.add_parser('compare', add_help=False)
    compare.add_argument('json', nargs='?', default=RESULTS)
    compare.add_argument('--baseline')
    for sub in (listing, run, compare):
        sub.add_argument('--help', '-h', action='store_true')
    if any(word in ('--help', '-h') for word in argv):
        return None
    args = parser.parse_args(argv)
    if not args.command:
        raise Refused('a command is needed: list, run or compare')
    return args


def main(argv=None):
    """Runs the command; returns the exit code."""
    try:
        args = parse(sys.argv[1:] if argv is None else argv)
        if args is None:
            print(__doc__.strip())
            return EXIT_OK
        return {'list': cmd_list, 'run': cmd_run, 'compare': cmd_compare}[args.command](args)
    except Refused as error:
        print(f'error: {error} (--help)', file=sys.stderr)
        return EXIT_USAGE
    except Failed as error:
        print(f'error: {error}', file=sys.stderr)
        return EXIT_FAILED
    except KeyboardInterrupt:
        print('interrupted', file=sys.stderr)
        return EXIT_FAILED


if __name__ == '__main__':
    sys.exit(main())
