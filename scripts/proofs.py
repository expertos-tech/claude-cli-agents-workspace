"""The map of proofs of this repository: its areas, the paths that form each one and the proofs that judge it, plus the
paths that need no proof (.claude/rules/git.md "Proofs"). They are what scripts/check.sh --merge checks with --proofs;
a stage, /caw-merge, a fix of qa or main and an adapted way down (bash scripts/caw-work.sh bugfix, down) test what
workspace/scripts/execute-before-commit.sh names, and find the tests of a path here (list, areas).

Usage: python3 -I -B scripts/proofs.py [--root <dir>] list [--json]
       python3 -I -B scripts/proofs.py [--root <dir>] areas <path>...
       python3 -I -B scripts/proofs.py [--root <dir>] unmapped [--base <ref>]
       python3 -I -B scripts/proofs.py [--root <dir>] check --base <ref> [--main-root <dir>] [--dry-run]
       python3 -I -B scripts/proofs.py --help

--root <dir>, before the command, takes <dir> in place of the repository root (the folder above scripts/): the tree
whose map is read and whose git is asked, a work clone or the repository itself. The map is
<root>/scripts/proofs.json, read only by this script and bash scripts/check.sh --list:
  {"areas": [{"name", "about", "paths": [<pattern>...], "proofs": [{"name", "command": [<word>...], "about",
   "accepts"?, "refuses"?}...]}...], "no_proof": {"about", "paths": [<pattern>...]}}
A pattern ending in / covers every path under that folder; any other is matched on the whole path relative to the
root, folder by folder: * any characters but /, ? one character but /, **/ any number of folders (none included), **
elsewhere any characters, / included; every other character stands for itself. A path may fall in several areas; it
has no proof only when it is in no area and matches a pattern of no_proof. "accepts": "prefix" lets a recorded pass
of the command followed by more words count (bash scripts/tests/test-caw-entry.sh --only <test>); without it only the
exact command counts. "refuses" (only with "accepts": "prefix") lists the options that weaken a run (--allow-suites,
--jobs): a recorded command with one of them among its more words is no run of the proof, nor with <option>=<value>,
nor with a shorter form of a long option (--allow), which argparse would take for it. A command is written as a stage
runs it through the execution record, bash scripts/caw-work.sh run <work> -- <command>, so only in forms run's list
accepts (python3 <file>, with only -I or -B before the file).

list [--json]
        Prints each area: one paragraph of what it proves and when, its paths and its proofs; then the paths with no
        proof. --json prints the map as it is.
areas <path>...
        Prints one line per path: <path>: <area>, <area>..., or no-proof, or unmapped.
unmapped [--base <ref>]
        Prints every file git tracks under the root that is in no area and not among the paths with no proof, one per
        line, or nothing. With --base, only the paths of the difference instead: what changed since the merge base of
        HEAD and <ref>, committed or not, deleted and untracked files included (the validations of scripts/check.sh).
check --base <ref> [--main-root <dir>] [--dry-run]
        The check of the proofs of a merge (scripts/check.sh --merge with --proofs). The difference
        is the one of unmapped --base; a path of it that is unmapped fails the check, named, and nothing runs. For
        each area the difference touches, each proof of the area needs a recorded pass in the execution record of
        the root: a step of
        <main root>/.work/logs/<id>/request-steps.json (<id>, line 1 of <root>/.work-branch-hash;
        workspace/scripts/run-record.py --help) whose command is a run of the proof ("accepts" above), whose result
        is pass, recorded on a clean tree that did not move while it ran (dirty and end_dirty false, end_commit the
        same as commit: a pass on uncommitted changes, or one whose record has no end state, never counts), on a
        commit that HEAD holds and that holds every commit of <merge base>..HEAD that changed a path of the area. A
        merge commit changed the paths where its tree differs from the merge git makes by itself of its two parents
        (git merge-tree --write-tree): a clean merge changed nothing, a resolved conflict changed what it resolved;
        one git cannot judge (another number of parents, git before 2.38) changed what differs from its first parent.
        An area with uncommitted changes has no such pass; one changed by no commit needs a pass on HEAD.
        Each proof prints one line:
          proof <area>/<name>: recorded pass on <sha12> (<date>)
          proof <area>/<name>: missing (<why>): <command>
        A missing proof then runs there, alone, from the root, through the record (run-record.py run, so its pass is
        recorded), each command once even when several areas call it, between the lines
          proof <area>/<name>: running: <command>
          proof <area>/<name>: ran: pass | ran: fail          (a command that already ran: "(above)" after it)
        Areas changed only by paths with no proof: nothing runs. The main root is <main root> of
        <main root>/.work/clones/<work>/<repo> when the root is such a work clone, else --main-root; with neither
        (the repository itself, a throwaway copy) there is no record: every proof due is missing and runs, not
        recorded. A proof run by the check gets CAW_PROOF_CHECK=<depth>: a check inside a proof inside a proof is
        refused (a proof would call itself).
        --dry-run  prints the lines above and what would run, running nothing; exit 1 when something would.

Writes nothing but what check runs: the record of each proof it runs (run-record.py) and what the proof writes;
git merge-tree adds the trees of the merges it judges to the repository's objects (no ref, no file).
Exit codes: 0 ok; 1 failed (the map cannot be read or is not of the shape above, git cannot list the files, a path
is unmapped: areas, unmapped and check; check: a proof that ran failed, or --dry-run would run one); 2 usage error
(check: <ref> has no merge base with HEAD).
Examples: python3 -I -B scripts/proofs.py list
          python3 -I -B scripts/proofs.py areas scripts/caw-work.sh docs/releases.md
          python3 -I -B scripts/proofs.py unmapped --base origin/developer
          python3 -I -B scripts/proofs.py check --base origin/developer --dry-run
"""

import argparse
import functools
import importlib.util
import json
import os
import re
import shlex
import subprocess
import sys
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MAP_FILE = os.path.join('scripts', 'proofs.json')
# The map's place in a tree from before the move of the maintenance's scripts to scripts/ (a work clone opened before
# it, a fix of qa or main cut before a promotion carried it), read when MAP_FILE is not there: its paths are that
# tree's. The request remove-tests-stubs removes it.
OLD_MAP_FILE = os.path.join('tests', 'proofs.json')
EXIT_OK, EXIT_FAILED, EXIT_USAGE = 0, 1, 2
NO_PROOF = 'no-proof'
UNMAPPED = 'unmapped'
WIDTH = 116
# The execution record (workspace/scripts/run-record.py --help): the identity in the clone, the record at the main root;
# its files, its identity and its reading are the product's, loaded from this tree (load_module).
RECORDER = os.path.join('workspace', 'scripts', 'run-record.py')
# The main root of a work clone: the one rule of the maintenance (scripts/lib/caw_common.py).
COMMON = os.path.join('scripts', 'lib', 'caw_common.py')
# The maintenance's command, whose record gives the base of a work branch (bash scripts/caw-work.sh record --help).
ENTRY = os.path.join('scripts', 'caw-work.sh')
_MODULES = {}
# The fields of a step's state, each with the type it has when git could tell it (run-record.py: None when not).
KNOWN_STATE = (('commit', str), ('dirty', bool), ('end_commit', str), ('end_dirty', bool))
# The depth of proof checks a proof runs under: a check inside a proof inside a proof is refused.
DEPTH_VAR = 'CAW_PROOF_CHECK'
MAX_DEPTH = 2
# The tree git merge-tree --write-tree prints first: a SHA-1 or SHA-256 object name.
TREE_RE = re.compile(r'^[0-9a-f]{40}(?:[0-9a-f]{24})?$')
# What a git command run here never inherits: a hook's or a caller's repository would replace the root's.
GIT_ENV_DROPPED = ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_OBJECT_DIRECTORY', 'GIT_COMMON_DIR')


class Refused(Exception):
    """A usage error: exit 2."""


class Failed(Exception):
    """The map cannot be read or has another shape, or git cannot list the files: exit 1."""


def load_module(name, rel):
    """Loads a Python file of this tree (<rel>, relative to its root) as a module, once per process."""
    if name not in _MODULES:
        spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, rel))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _MODULES[name] = module
    return _MODULES[name]


def recorder():
    """The product's execution record, workspace/scripts/run-record.py of this tree."""
    return load_module('caw_run_record', RECORDER)


class Parser(argparse.ArgumentParser):
    """An argument parser whose errors are Refused, so main prints them in the script's form."""

    def error(self, message):
        """Raises Refused with the message."""
        raise Refused(message)


# ---- load ----


def text_list(value, where):
    """The value when it is a non-empty list of non-empty strings; else Failed naming where."""
    if not isinstance(value, list) or not value or not all(isinstance(v, str) and v for v in value):
        raise Failed(f'{where} must be a non-empty list of non-empty strings')
    return value


def text(value, where):
    """The value when it is a non-empty string; else Failed naming where."""
    if not isinstance(value, str) or not value.strip():
        raise Failed(f'{where} must be a non-empty string')
    return value


def check_proof(proof, where):
    """Fails unless proof is {"name", "command", "about", "accepts"?, "refuses"?} with "accepts" "prefix" when
    present, and "refuses" a list of words only beside it."""
    if not isinstance(proof, dict):
        raise Failed(f'{where} must be an object')
    text(proof.get('name'), f'{where}.name')
    text_list(proof.get('command'), f'{where}.command')
    text(proof.get('about'), f'{where}.about')
    if 'accepts' in proof and proof['accepts'] != 'prefix':
        raise Failed(f'{where}.accepts must be "prefix"')
    if 'refuses' in proof:
        text_list(proof['refuses'], f'{where}.refuses')
        if proof.get('accepts') != 'prefix':
            raise Failed(f'{where}.refuses needs "accepts": "prefix"')


def check_map(data):
    """Fails unless data has the shape of the map (the docstring of this module); returns it."""
    if not isinstance(data, dict):
        raise Failed('the map must be a JSON object')
    areas = data.get('areas')
    if not isinstance(areas, list) or not areas:
        raise Failed('areas must be a non-empty list')
    names = set()
    for i, area in enumerate(areas):
        where = f'areas[{i}]'
        if not isinstance(area, dict):
            raise Failed(f'{where} must be an object')
        name = text(area.get('name'), f'{where}.name')
        if name in names or name in (NO_PROOF, UNMAPPED):
            raise Failed(f'{where}.name {name!r} is repeated or reserved')
        names.add(name)
        text(area.get('about'), f'{where}.about')
        text_list(area.get('paths'), f'{where}.paths')
        proofs = area.get('proofs')
        if not isinstance(proofs, list) or not proofs:
            raise Failed(f'{where}.proofs must be a non-empty list')
        for j, proof in enumerate(proofs):
            check_proof(proof, f'{where}.proofs[{j}]')
    no_proof = data.get('no_proof')
    if not isinstance(no_proof, dict):
        raise Failed('no_proof must be an object')
    text(no_proof.get('about'), 'no_proof.about')
    text_list(no_proof.get('paths'), 'no_proof.paths')
    return data


def load(root):
    """The map of <root>/scripts/proofs.json (tests/proofs.json in a tree from before the move, OLD_MAP_FILE),
    checked; Failed when it cannot be read or has another shape."""
    path = os.path.join(root, MAP_FILE)
    if not os.path.exists(path) and os.path.isfile(os.path.join(root, OLD_MAP_FILE)):
        path = os.path.join(root, OLD_MAP_FILE)
    try:
        with open(path, encoding='utf-8') as handle:
            data = json.load(handle)
    except (OSError, ValueError) as error:
        raise Failed(f'cannot read {MAP_FILE}: {error}') from None
    try:
        return check_map(data)
    except Failed as error:
        raise Failed(f'{MAP_FILE}: {error}') from None


# ---- match ----


def normalize(path):
    """The path relative to the root as the map writes it: forward slashes, no leading ./"""
    path = path.replace(os.sep, '/')
    while path.startswith('./'):
        path = path[2:]
    return path


@functools.cache
def pattern_re(pattern):
    """The regular expression of a pattern that is no folder pattern: * any characters but /, ? one character but /,
    **/ any number of whole folders (none included), ** elsewhere any characters; every other character as it is."""
    parts, i = [], 0
    while i < len(pattern):
        if pattern.startswith('**/', i):
            parts.append('(?:[^/]*/)*')
            i += 3
        elif pattern.startswith('**', i):
            parts.append('.*')
            i += 2
        else:
            parts.append({'*': '[^/]*', '?': '[^/]'}.get(pattern[i]) or re.escape(pattern[i]))
            i += 1
    return re.compile(''.join(parts) + r'\Z', re.DOTALL)


def covers(pattern, path):
    """Whether pattern covers path: a folder pattern (ending in /) every path under it, else the pattern on the whole
    path, folder by folder (pattern_re)."""
    if pattern.endswith('/'):
        return path.startswith(pattern)
    return pattern_re(pattern).match(path) is not None


def areas_of(data, path):
    """The names of the areas path falls in, in the order of the map."""
    path = normalize(path)
    return [a['name'] for a in data['areas'] if any(covers(p, path) for p in a['paths'])]


def classify(data, path):
    """The areas of path, else [no-proof] when a pattern of no_proof covers it, else [unmapped]."""
    found = areas_of(data, path)
    if found:
        return found
    if any(covers(p, normalize(path)) for p in data['no_proof']['paths']):
        return [NO_PROOF]
    return [UNMAPPED]


def narrows(word, refused):
    """Whether a word of a recorded command is the refused option: itself, with =<value>, or a shorter form of a long
    option (--onl for --only), which argparse takes for it."""
    if word == refused or word.startswith(refused + '='):
        return True
    name = word.split('=', 1)[0]
    return refused.startswith('--') and name.startswith('--') and len(name) > 2 and refused.startswith(name)


def proof_matches(proof, command):
    """Whether a recorded command (a list of words) is a run of proof: the same words, or with "accepts": "prefix",
    the same words followed by more, none of them an option of "refuses"."""
    want = proof['command']
    if proof.get('accepts') == 'prefix':
        more = list(command[len(want) :])
        refused = proof.get('refuses', [])
        return list(command[: len(want)]) == want and not any(narrows(w, r) for w in more for r in refused)
    return list(command) == want


def tracked(root):
    """The files git tracks under root, relative to it; Failed when git cannot list them."""
    try:
        out = subprocess.run(['git', '-C', root, 'ls-files', '-z'], capture_output=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError) as error:
        raise Failed(f'git cannot list the files of {root}: {error}') from None
    return [p for p in out.decode('utf-8', 'surrogateescape').split('\0') if p]


# ---- the difference ----


def git_env():
    """The environment of a git command run here: this process's, without the variables that name another
    repository."""
    return {k: v for k, v in os.environ.items() if k not in GIT_ENV_DROPPED}


def git_out(root, *args):
    """The output of a git command in root, as text; Failed with git's message when it fails."""
    try:
        done = subprocess.run(
            ['git', '-C', root, '-c', 'core.quotePath=false', *args],
            capture_output=True,
            stdin=subprocess.DEVNULL,
            env=git_env(),
            check=False,
        )
    except OSError as error:
        raise Failed(f'git cannot run: {error}') from None
    if done.returncode != 0:
        why = done.stderr.decode('utf-8', 'replace').strip()
        raise Failed(f'git {args[0]} failed in {root}: {why}')
    return done.stdout.decode('utf-8', 'surrogateescape')


def nul_list(text):
    """The non-empty items of a NUL-separated git listing."""
    return [p for p in text.split('\0') if p]


def merge_base(root, base):
    """The merge base of HEAD and base; Refused when there is none (base unknown, unrelated history)."""
    try:
        return git_out(root, 'merge-base', 'HEAD', base).strip()
    except Failed:
        raise Refused(f'--base {base}: no merge base with HEAD (fetch it, or name another ref)') from None


def difference(root, base):
    """(merge base, committed, uncommitted): the paths changed since the merge base of HEAD and base, split into those
    commits changed (<merge base>..HEAD) and those not committed yet (tracked changes, deletions and untracked files
    git does not ignore). Renames count as their two paths."""
    since = merge_base(root, base)
    committed = set(nul_list(git_out(root, 'diff', '--name-only', '--no-renames', '-z', since, 'HEAD')))
    uncommitted = set(nul_list(git_out(root, 'diff', '--name-only', '--no-renames', '-z', 'HEAD')))
    uncommitted |= set(nul_list(git_out(root, 'ls-files', '-z', '--others', '--exclude-standard')))
    return since, committed, uncommitted


def merge_changes(root, sha, parents):
    """The paths a merge commit changed: where its tree differs from the merge git makes by itself of its two parents
    (git merge-tree --write-tree; a clean merge changed nothing, a resolved conflict what it resolved); with another
    number of parents, or a git that cannot make that merge, every path that differs from its first parent."""
    if len(parents) == 2:
        try:
            done = subprocess.run(
                ['git', '-C', root, 'merge-tree', '--write-tree', '--no-messages', *parents],
                capture_output=True,
                stdin=subprocess.DEVNULL,
                env=git_env(),
                check=False,
            )
        except OSError as error:
            raise Failed(f'git cannot run: {error}') from None
        tree = done.stdout.decode('utf-8', 'replace').split('\n', 1)[0].strip()
        if done.returncode in (0, 1) and TREE_RE.match(tree):
            return nul_list(git_out(root, 'diff', '--name-only', '--no-renames', '-z', tree, sha))
    return nul_list(git_out(root, 'diff', '--name-only', '--no-renames', '-z', parents[0], sha))


def branch_commits(root, since):
    """The commits of since..HEAD, newest first, each as (sha, [paths it changed]); a merge commit with the paths of
    merge_changes."""
    out = git_out(
        root, 'log', '--diff-merges=off', '--no-renames', '--format=%x01%H %P', '--name-only', f'{since}..HEAD'
    )
    commits = []
    for chunk in out.split('\x01')[1:]:
        lines = [line for line in chunk.split('\n') if line]
        if lines:
            sha, *parents = lines[0].split()
            commits.append((sha, merge_changes(root, sha, parents) if len(parents) > 1 else lines[1:]))
    return commits


def in_area(area, paths):
    """Whether one of paths falls in the area."""
    return any(covers(pattern, normalize(path)) for path in paths for pattern in area['paths'])


class Ancestry:
    """git merge-base --is-ancestor in one tree, each answer kept; a commit git does not know is no ancestor."""

    def __init__(self, root):
        """Answers about the commits of root."""
        self.root = root
        self.known = {}

    def __call__(self, older, newer):
        """Whether older is newer or one of its ancestors."""
        key = (older, newer)
        if key not in self.known:
            done = subprocess.run(
                ['git', '-C', self.root, 'merge-base', '--is-ancestor', older, newer],
                capture_output=True,
                stdin=subprocess.DEVNULL,
                env=git_env(),
                check=False,
            )
            self.known[key] = done.returncode == 0
        return self.known[key]


# ---- the record ----


def find_main_root(root):
    """The main root of a work clone <main root>/.work/clones/<work>/claude-cli-agents-workspace (the shape
    scripts/caw-work.sh open makes, scripts/lib/caw_common.py), or None when root is no such clone."""
    return load_module('caw_common', COMMON).main_root_of_clone(os.path.realpath(root))


def read_identity(root):
    """The identity of the work branch of root (run-record.py read_identity: {"id", ...}), or None when it has none;
    Failed when the file cannot be read or is not an identity."""
    record = recorder()
    try:
        return record.read_identity(root)
    except record.Failed as error:
        raise Failed(str(error)) from None


def record_path(main_root, ident):
    """The record of an identity at the main root (run-record.py logs_dir and RECORD_FILE)."""
    record = recorder()
    return os.path.join(record.logs_dir(main_root, ident), record.RECORD_FILE)


def read_steps(main_root, ident):
    """The steps of the record of an identity at the main root ([] when there is none yet; run-record.py
    load_record); Failed when the record cannot be read or is not a record."""
    record = recorder()
    try:
        return record.load_record(record_path(main_root, ident), ident)['steps']
    except record.Failed as error:
        raise Failed(str(error)) from None


def runs_of(steps, proof):
    """The finished steps that are runs of the proof, newest first."""
    found = [s for s in steps if isinstance(s.get('command'), list) and proof_matches(proof, s['command'])]
    return sorted(found, key=lambda s: s.get('n') if isinstance(s.get('n'), int) else 0, reverse=True)


def settled(step):
    """Whether a step ran on a clean tree that did not move while it ran: its commit known, dirty and end_dirty false,
    end_commit the same as commit (a record with no end state never is)."""
    commit = step.get('commit')
    return (
        isinstance(commit, str)
        and bool(commit)
        and step.get('dirty') is False
        and step.get('end_dirty') is False
        and step.get('end_commit') == commit
    )


def unsettled(step):
    """Why a step is not settled, in a few words."""
    if step.get('dirty') is True or step.get('end_dirty') is True:
        return 'on uncommitted changes'
    if 'end_commit' not in step or 'end_dirty' not in step:
        return 'with no end state (a record from before end_commit and end_dirty)'
    if any(not isinstance(step.get(key), want) for key, want in KNOWN_STATE):
        return 'on a tree whose state git could not tell'
    return 'on a commit that moved while it ran'


def counts(step, head, touching, ancestor):
    """Whether a step is a pass that proves the area: pass, settled, on a commit HEAD holds that holds every commit
    that changed the area."""
    if step.get('result') != 'pass' or not settled(step):
        return False
    return ancestor(step['commit'], head) and all(ancestor(t, step['commit']) for t in touching)


def why_missing(runs, head, touching, ancestor):
    """Why no run of the proof counts, in a few words."""
    passes = [s for s in runs if s.get('result') == 'pass']
    if not passes:
        return 'no recorded pass' if not runs else 'no recorded pass, only failures'
    clean = [s for s in passes if settled(s)]
    if not clean:
        return f'its last pass was recorded {unsettled(passes[0])}'
    mine = [s for s in clean if ancestor(s['commit'], head)]
    if not mine:
        return 'its passes were recorded on commits HEAD does not hold'
    last = mine[0]['commit']
    later = next((t for t in touching if not ancestor(t, last)), touching[0] if touching else head)
    return f'the last pass, on {last[:12]}, comes before {later[:12]}, which changed the area'


# ---- commands ----


def paragraph(body, indent):
    """body wrapped at the width of the listing, each line indented."""
    return textwrap.fill(body, WIDTH, initial_indent=indent, subsequent_indent=indent)


def cmd_list(root, args):
    """Prints the map for a person (or as JSON with --json)."""
    data = load(root)
    if args.json:
        print(json.dumps(data, indent=2, ensure_ascii=False))
        return EXIT_OK
    for area in data['areas']:
        print(area['name'])
        print(paragraph(area['about'], '  '))
        print(paragraph('paths: ' + ', '.join(area['paths']), '  '))
        print('  proofs:')
        for proof in area['proofs']:
            words = shlex.join(proof['command'])
            more = ' ... (more words after it count)' if proof.get('accepts') == 'prefix' else ''
            if proof.get('refuses'):
                more += ', but not ' + ', '.join(proof['refuses'])
            print(f'    {proof["name"]}: {words}{more}')
            print(paragraph(proof['about'], '      '))
        print()
    print('no proof')
    print(paragraph(data['no_proof']['about'], '  '))
    print(paragraph('paths: ' + ', '.join(data['no_proof']['paths']), '  '))
    return EXIT_OK


def cmd_areas(root, args):
    """Prints the areas of each path given; exit 1 when one is unmapped."""
    data = load(root)
    code = EXIT_OK
    for path in args.paths:
        found = classify(data, path)
        if found == [UNMAPPED]:
            code = EXIT_FAILED
        print(f'{normalize(path)}: {", ".join(found)}')
    return code


def cmd_unmapped(root, args):
    """Prints every tracked file (with --base, every path of the difference) in no area and not among the paths with
    no proof; exit 1 when there is one."""
    data = load(root)
    if args.base:
        _since, committed, uncommitted = difference(root, args.base)
        paths = sorted(committed | uncommitted)
    else:
        paths = tracked(root)
    missing = [p for p in paths if classify(data, p) == [UNMAPPED]]
    for path in missing:
        print(path)
    return EXIT_FAILED if missing else EXIT_OK


def say(line):
    """Prints a line at once, so it keeps its place among the output of the proofs that run."""
    print(line, flush=True)


def recorded_base(root):
    """The base of the work branch of the work clone root, read from its record (branch.<name>.base, an older clone's
    caw.* adopted by the read) through the clone's own command, bash scripts/caw-work.sh --dry-run record <work> base,
    nothing written; '' when the clone has no such command, the command fails (AIWP_COMPONENTS unset among the
    causes) or the record holds no base."""
    command = os.path.join(root, ENTRY)
    if not os.path.isfile(command):
        return ''
    work = os.path.basename(os.path.dirname(os.path.realpath(root)))
    try:
        done = subprocess.run(
            ['bash', command, '--dry-run', 'record', work, 'base'],
            cwd=root,
            capture_output=True,
            text=True,
            stdin=subprocess.DEVNULL,
            check=False,
        )
    except OSError:
        return ''
    if done.returncode != 0:
        return ''
    for line in done.stdout.splitlines():
        if line.startswith('base='):
            return line[len('base=') :].strip()
    return ''


def run_proof(root, main_root, command, depth):
    """Runs a proof's command from root, its output to this terminal: through the execution record when there is a
    main root (run-record.py run, which records it), else as it is. Returns its exit code."""
    env = dict(os.environ)
    env[DEPTH_VAR] = str(depth + 1)
    recorder = os.path.join(root, RECORDER)
    argv = list(command)
    if main_root and os.path.isfile(recorder):
        if read_identity(root) is None:
            base = recorded_base(root)
            init = ['python3', '-I', '-B', recorder, 'init', '--root', main_root, '--clone', root]
            subprocess.run(init + (['--base', base] if base else []), stdout=subprocess.DEVNULL, check=False)
        argv = ['python3', '-I', '-B', recorder, 'run', '--root', main_root, '--clone', root, '--script', command[0]]
        argv += ['--', *command]
    try:
        return subprocess.run(argv, cwd=root, env=env, stdin=subprocess.DEVNULL, check=False).returncode
    except OSError as error:
        say(f'error: {command[0]} cannot run: {error}')
        return 127


def plan_proofs(root, data, args, main_root):
    """The proofs the difference calls: prints one line per proof of each touched area (recorded or missing) and
    returns the missing ones as [(area, proof)], or None when a path is unmapped."""
    since, committed, uncommitted = difference(root, args.base)
    changed = sorted(committed | uncommitted)
    unmapped = [p for p in changed if classify(data, p) == [UNMAPPED]]
    if unmapped:
        for path in unmapped:
            say(f'unmapped: {path}')
        say(
            f'proofs: {len(unmapped)} changed path(s) above in no area of {MAP_FILE} and not among the paths with no'
            ' proof: map them first; nothing runs'
        )
        return None
    areas = [a for a in data['areas'] if in_area(a, changed)]
    head = git_out(root, 'rev-parse', 'HEAD').strip()
    say(
        f'proofs: {since[:12]}..{head[:12]}, {len(changed)} changed path(s), area(s): '
        + (', '.join(a['name'] for a in areas) or 'none')
    )
    if not areas:
        say('proofs: no area touched (the paths changed need no proof): nothing runs')
        return []
    steps, where = [], 'no record: not a work clone, so every proof due runs, not recorded'
    if main_root:
        ident = read_identity(root)
        if ident is None:
            where = f'no record yet ({recorder().IDENTITY_FILE} missing): every proof due runs, recorded'
        else:
            steps = read_steps(main_root, ident)
            where = f'record: {record_path(main_root, ident)} ({len(steps)} step(s))'
    say(f'proofs: {where}')
    commits = branch_commits(root, since)
    ancestor = Ancestry(root)
    missing = []
    for area in areas:
        dirty = in_area(area, uncommitted)
        touching = [sha for sha, paths in commits if in_area(area, paths)]
        if not touching:
            touching = [head]
        for proof in area['proofs']:
            label = f'proof {area["name"]}/{proof["name"]}'
            runs = runs_of(steps, proof)
            step = None if dirty else next((s for s in runs if counts(s, head, touching, ancestor)), None)
            if step:
                when = str(step.get('end') or step.get('start') or '?')
                say(f'{label}: recorded pass on {step["commit"][:12]} ({when})')
                continue
            why = 'uncommitted changes in the area' if dirty else why_missing(runs, head, touching, ancestor)
            say(f'{label}: missing ({why}): {shlex.join(proof["command"])}')
            missing.append((area, proof))
    return missing


def cmd_check(root, args):
    """The check of the proofs of the difference (the docstring of this module): exit 0 when every proof due has a
    recorded pass or ran and passed."""
    try:
        depth = int(os.environ.get(DEPTH_VAR) or 0)
    except ValueError:
        depth = 0
    if depth >= MAX_DEPTH:
        raise Failed(
            f'a proof check inside a proof inside a proof ({DEPTH_VAR}={depth}): refused, a proof would call itself'
        )
    if args.main_root and not os.path.isdir(args.main_root):
        raise Refused('--main-root needs an existing folder')
    data = load(root)
    main_root = os.path.abspath(args.main_root) if args.main_root else find_main_root(root)
    missing = plan_proofs(root, data, args, main_root)
    if missing is None:
        return EXIT_FAILED
    if not missing:
        say('proofs: passed')
        return EXIT_OK
    commands = []
    for _area, proof in missing:
        if proof['command'] not in commands:
            commands.append(proof['command'])
    if args.dry_run:
        for command in commands:
            say(f'would run: {shlex.join(command)}')
        say(f'proofs: {len(commands)} command(s) would run (--dry-run: nothing ran)')
        return EXIT_FAILED
    results = {}
    code = EXIT_OK
    for area, proof in missing:
        key = tuple(proof['command'])
        label = f'proof {area["name"]}/{proof["name"]}'
        if key in results:
            say(f'{label}: ran: {results[key]} (above)')
        else:
            say(f'{label}: running: {shlex.join(proof["command"])}')
            results[key] = 'pass' if run_proof(root, main_root, proof['command'], depth) == 0 else 'fail'
            say(f'{label}: ran: {results[key]}')
        if results[key] != 'pass':
            code = EXIT_FAILED
    say(
        'proofs: passed'
        if code == EXIT_OK
        else 'proofs: failed: a proof above failed; fix it in the clone, commit,'
        ' and run the check again (only the proofs still missing run)'
    )
    return code


COMMANDS = {'list': cmd_list, 'areas': cmd_areas, 'unmapped': cmd_unmapped, 'check': cmd_check}


def parse_args(argv):
    """The parsed command line."""
    parser = Parser(prog='proofs.py', add_help=False)
    commands = parser.add_subparsers(dest='command', required=True, parser_class=Parser)
    listing = commands.add_parser('list', add_help=False)
    listing.add_argument('--json', action='store_true')
    areas = commands.add_parser('areas', add_help=False)
    areas.add_argument('paths', nargs='+')
    unmapped = commands.add_parser('unmapped', add_help=False)
    unmapped.add_argument('--base')
    check = commands.add_parser('check', add_help=False)
    check.add_argument('--base', required=True)
    check.add_argument('--main-root')
    check.add_argument('--dry-run', action='store_true')
    return parser.parse_args(argv)


def main(argv=None, root=ROOT):
    """Runs one command; returns the exit code."""
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ['--root']:
        if len(argv) < 2 or not os.path.isdir(argv[1]):
            print('error: --root needs an existing folder', file=sys.stderr)
            return EXIT_USAGE
        root, argv = os.path.abspath(argv[1]), argv[2:]
    if any(a in ('--help', '-h') for a in argv):
        print(__doc__.strip())
        return EXIT_OK
    try:
        args = parse_args(argv)
        return COMMANDS[args.command](root, args)
    except Refused as error:
        print(f'error: {error}', file=sys.stderr)
        return EXIT_USAGE
    except Failed as error:
        print(f'error: {error}', file=sys.stderr)
        return EXIT_FAILED


if __name__ == '__main__':
    sys.exit(main())
