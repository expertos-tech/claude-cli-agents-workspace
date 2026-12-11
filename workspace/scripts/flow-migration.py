"""The migration records of a fix of qa or main (/bugfix qa|main): how each correction made on the fix branch applies
to the branch directly below its target (the lower branch: qa for a fix of main, developer for a fix of qa), so its
way down uses it, and what each step of the way down did. A facilitator, never a block: no flow command refuses
because these records are missing, invalid or incomplete; only this writer refuses a write that would leave the index
invalid, or a situation recorded without its section of the guide.

Two records per fix, in one migration folder (--dir; custom/migration/ in a workspace):
  index.json        the control and the index of every fix: written only by this script, validated against
                    scripts/flow-migration.schema.json and the rules below on every read and every write (a result
                    that fails is refused, nothing written, the field named); each write appends a history entry to
                    the fix, with its UTC time and event. Keys in a fixed order, 2-space indent, a trailing newline:
                    the same input writes the same bytes.
  <folder>/<work>.md
                    the guide, one per project folder the fix touches (the top folder below projects/; pocs, tools
                    or custom for a POC, a tool or custom/ itself), with a heading per repository; <work>.md with no
                    folders (--flat). Markdown the session writes; this script creates its skeleton and checks it:
                    one section per correction, "## C-<n>: <summary>", holding how it applies to the lower branch,
                    and after a step its notes under "### Step <branch>" (the branch the step enters).

Terms: a correction is one logical change of the fix, one or more of the fix branch's own commits; the fix base is
the commit of the target the fix clone started from; a step is one move of the way down (main -> qa, qa ->
developer).

Usage: python3 -I scripts/flow-migration.py <command> --dir <migration folder> --work <work> [options]
       python3 -I scripts/flow-migration.py list --dir <migration folder> [--status <status>]
       python3 -I scripts/flow-migration.py merge-driver <base> <ours> <theirs> [<path>]   (the merge driver, below)
       python3 -I scripts/flow-migration.py --help

create  --branch fix-qa/<slug>|fix-main/<slug> --repo <key>=<base sha>... [--flat]
        The entry of the fix (status open; target and lower branch from the branch; per repository its key, project
        folder, fix base and guide) and the skeleton of each guide it lacks (a title, a header with the work, branch,
        target and lower branch, a heading per repository, no correction yet). Run again with another repository,
        it adds it; with nothing new, it writes nothing. Only a fix-qa/ or fix-main/ branch.
suggest --key <key> --clone <key>=<clone path>... --commit <rev>... [--lower-ref <ref>]
        Read only: the situation of a correction made of those commits, against the lower ref (default
        refs/remotes/origin/<lower> of the clone): already-fixed when its patch (its commits, on its files) applies
        in reverse on the lower ref, on a temporary git index (the clone's own index and working tree are never
        touched); else merge when the lower ref changed none of its files since the fix base (counted from the
        merge-base of the base and the lower ref: the base need not be one of its ancestors); else adapt, with the
        lower commits that changed them. Prints "suggested: <situation>", "reason: <line>" and, for adapt, a
        "lower: <sha> <subject>" line per commit.
record  --id C-<n> --key <key> --clone <key>=<clone path>... --summary <line> --commit <rev>...
        --situation merge|adapt|already-fixed [--reason <line>] [--lower-ref <ref>]
        Records a correction right after it is committed, again until its way down begins (the latest wins, the
        history keeps each): its commits (each one of the fix's own: on the clone's HEAD, not on the base), the
        files they change (computed; CHANGELOG.md at any depth left out), the summary, its repository, the
        suggestion of suggest and the situation the session chose. Refused (nothing written): a fix done, or one
        whose way down began (a step outcome recorded; a fix published with none still takes a record: a correction
        committed after its version commit); a commit already in another correction (a commit belongs to exactly
        one: record that correction again to move it); a situation other than the suggested one with no --reason;
        adapt or already-fixed whose section is missing or empty in the guide of its repository (adapt: per file of
        the lower branch, how to apply the correction, "### Step" notes not counted; already-fixed: where the lower
        branch already holds it; merge: one line, not checked).
outcome --id C-<n> --step <branch> merged|synchronized|adapted
        What a step of the way down (named by the branch it enters: qa or developer, a step of this fix) did with
        the correction. adapted needs its notes: a non-empty "### Step <branch>" under the correction's section.
status  open|published|done
        The status of the fix, only forward: open -> published -> done.
reconcile --clone <key>=<clone path>... [--ref <branch>=<ref>...]
        What git says of a published fix, written: each step of a correction with no outcome whose branch holds it
        as a fast-forward left it (below) gets merged; then, when every step holds every correction and each one has
        an outcome on each, the status done. A way down whose steps were fast-forwards made no commit of its own to
        record them in; the next commit that carries the migration folder does (the maintenance of this product
        runs it at each open of a fix and each step of a way down). Nothing to record: "unchanged: ...", nothing
        written. The branches are read in each repository's clone, refs/remotes/origin/<branch> unless --ref names
        another ref.
        Judged by what no later move of a branch changes: the fix is published, the step's branch holds every
        commit of the correction, and the step has no outcome. The flow records the outcome of each step it merges
        and the session the one of each step it adapts, so a step held with none is one the flow made by a
        fast-forward. Never for a correction adapt or already-fixed on the branch below the target: the lower
        branch holds commits of its own there, so that step is never a fast-forward, and its outcome is the
        session's. Git cannot tell a fast-forward from a merge once the branch moved on (a branch started before the
        fast-forward and merged later has the shape of a step merged in a commit of its own), so the one fact read
        is the missing outcome: a merge correction whose step the session resolved and left with no outcome is read
        as merged, after the publication of that step named the outcome missing.
check   [--clone <key>=<clone path>...] [--ref <branch>=<ref>...]
        Read only: one "migration: <gap>" line per gap, nothing else on stdout but "ok: ..." when there is none and
        the "status:" line below: no record, a guide missing, a correction whose situation needs a section it
        lacks, an adapted outcome with no notes, a commit in more than one correction (a hand edit), and, per clone
        given, each of the fix's own commits (base..HEAD, merges and the version commit "chore(release): ..." left
        out) that changes a file other than a changelog or a file of the migration folder and is in no correction.
        With a clone, what reconcile would write is said first, on one line: "status: done (by fast-forward, not
        recorded yet)", or "status: <status>; merged by fast-forward, not recorded yet: <C-n> on <branch>, ...".
show    [--clone <key>=<clone path>...] [--ref <branch>=<ref>...]
        Read only: the guide for the way down: the fix, then per correction its situation, its commits and files,
        its outcomes and its section of the guide. With a clone, what reconcile would write is said: the status
        "done (by fast-forward, not recorded yet)", a step "merged (by fast-forward, not recorded yet)".
corrections [--key <key>] [--step <branch>]
        Read only, for the flow's scripts (scripts/lib/flow-migration.sh): "status<TAB><status><TAB><target><TAB>
        <lower>" ("status<TAB>none" when the index has no record of the work), then one row per correction (of the
        repository --key names, else of every one): "correction<TAB><id><TAB><key><TAB><situation><TAB><outcome on
        the --step, - when none or no --step><TAB><file>...".
list    [--status open|published|done]  (no --work)
        Read only: the works of the index, one per line, sorted; those of a status with --status.

The merge driver (git's merge driver aiwp-migration, for an index.json kept in a repository whose branches merge,
as the maintenance of this product keeps its migration/index.json):
  merge-driver <base> <ours> <theirs> [<path>]
        The structured merge of one index.json, run by git (%O %A %B %P) when both sides of a merge changed it: no
        --dir or --work. Declared by a .gitattributes line "<index.json> merge=aiwp-migration" and configured in the
        repository's own git config, merge.aiwp-migration.name and merge.aiwp-migration.driver = python3 -I
        '<absolute path of this script>' merge-driver %O %A %B %P (scripts/lib/flow-migration.sh
        migration_driver_configure). Fixes match by work: one a side added, changed or removed enters as that side
        has it; one both sides changed merges field by field: a field one side changed takes that side; the status
        the furthest of the two (only forward); the corrections by id, their outcomes by step (the same outcome
        recorded on both sides at two times, one fact: the earliest); the history as the
        base plus each side's appended entries, ordered by their time, an entry both appended once. It stops, as a
        conflict, on a field changed two ways, a fix or a correction changed on one side and removed on the other,
        a history whose base entries a side rewrote, and a side that is not a valid index. The result is written as
        every write (sorted, indented) and must be a valid index. A conflict leaves ours as it was, exits 1 (git
        marks the path conflicted) and prints one line on stderr naming the field.

A write prints "file: <path relative to --dir>" for each file the commit of the write holds (the index and, for a
guide the session writes, that guide) and "event: <event>" (the commit's title is "chore(migration): <event>
<work>"; scripts/lib/flow-migration.sh makes that commit), then what it did.

Environment: AIWP_MIGRATION_NOW=<YYYY-MM-DDTHH:MM:SSZ> replaces the clock (tests).
Exit codes: 0 done (check: no gap); 1 refused, an invalid index (the field named) or a gap (check); 2 usage error.
Examples:
  python3 -I scripts/flow-migration.py create --dir custom/migration --work 2026-12-05-total-cents \\
      --branch fix-main/total-cents --repo acme/billing-api=<sha of the fix base>
  python3 -I scripts/flow-migration.py suggest --dir custom/migration --work 2026-12-05-total-cents \\
      --key acme/billing-api --clone acme/billing-api=.work/clones/2026-12-05-total-cents/acme--billing-api \\
      --commit HEAD
  python3 -I scripts/flow-migration.py record --dir custom/migration --work 2026-12-05-total-cents --id C-1 \\
      --key acme/billing-api --clone acme/billing-api=.work/clones/2026-12-05-total-cents/acme--billing-api \\
      --summary "The total keeps its cents" --commit HEAD --situation adapt
  python3 -I scripts/flow-migration.py check --dir custom/migration --work 2026-12-05-total-cents
"""

import copy
import datetime
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def load_sibling(file_name):
    """Loads a script of this folder as a module (its name has a hyphen or is a script, so it cannot be imported)."""
    spec = importlib.util.spec_from_file_location(file_name[:-3].replace('-', '_'), os.path.join(HERE, file_name))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


gf = load_sibling('git-flow.py')
ix = load_sibling('index.py')
Refused, Usage, Parser = gf.Refused, gf.Usage, gf.Parser
EXIT_OK, EXIT_REFUSED, EXIT_USAGE = gf.EXIT_OK, gf.EXIT_REFUSED, gf.EXIT_USAGE

SCHEMA_FILE = os.path.join(HERE, 'flow-migration.schema.json')
INDEX = 'index.json'
VERSION = 1
LOWER = {'main': 'qa', 'qa': 'developer'}
# The steps of the way down of a fix of each target, named by the branch each step enters.
STEPS = {'main': ('qa', 'developer'), 'qa': ('developer',)}
STATUSES = ('open', 'published', 'done')
SITUATIONS = ('merge', 'adapt', 'already-fixed')
OUTCOMES = ('merged', 'synchronized', 'adapted')
# The situations whose section of the guide must say something.
NEEDS_SECTION = ('adapt', 'already-fixed')
WORK_RE = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}-[a-z0-9]+(-[a-z0-9]+)*')
ID_RE = re.compile(r'C-[1-9][0-9]*')
SEGMENT = r'[A-Za-z0-9][A-Za-z0-9._-]*'
KEY_RE = re.compile(rf'{SEGMENT}(/{SEGMENT})*')
SHA_RE = re.compile(r'[0-9a-f]{40}|[0-9a-f]{64}')
CORRECTION_HEADING = re.compile(r'## (C-[1-9][0-9]*)(?=[:\s]|$)')
STEP_HEADING = re.compile(r'### Step ([A-Za-z0-9._-]+)\s*$')
RELEASE_SUBJECT = 'chore(release): '
CHANGELOG = 'CHANGELOG.md'
FIX_TYPES = {'fix-qa': 'qa', 'fix-main': 'main'}


# ----- the clock, the folders, the keys -----


def now():
    """Now in UTC, YYYY-MM-DDTHH:MM:SSZ, from AIWP_MIGRATION_NOW when it is set."""
    given = os.environ.get('AIWP_MIGRATION_NOW')
    if given:
        if not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z', given):
            raise Usage(f'AIWP_MIGRATION_NOW must be YYYY-MM-DDTHH:MM:SSZ, got {given!r}')
        return given
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def normal_key(key):
    """The key of a repository: its path below projects/ (a leading projects/ dropped), custom, custom/pocs/<name> or
    custom/tools/<name>, with no trailing /; raises Usage for anything else (an absolute path, .., an empty part)."""
    key = key.strip().rstrip('/')
    if key.startswith('projects/'):
        key = key[len('projects/') :]
    if not KEY_RE.fullmatch(key) or any(part in ('.', '..') for part in key.split('/')):
        raise Usage(f'not a repository key (below projects/; custom, custom/pocs/<name>, custom/tools/<name>): {key!r}')
    return key


def folder_of(key):
    """The folder of the guide of a repository: the project, the top folder below projects/ (acme/billing-api ->
    acme, billing-api -> billing-api); pocs and tools for a POC or tool of custom/; custom for custom/ itself."""
    key = normal_key(key)
    if key == 'custom':
        return 'custom'
    for kind in ('pocs', 'tools'):
        if key.startswith(f'custom/{kind}/'):
            return kind
    return key.split('/')[0]


def guide_of(key, work, flat):
    """The guide of a repository, relative to the migration folder: <folder>/<work>.md, or <work>.md when flat."""
    return f'{work}.md' if flat else f'{folder_of(key)}/{work}.md'


def is_changelog(path):
    """True for a CHANGELOG.md at any depth."""
    return path.rsplit('/', 1)[-1] == CHANGELOG


def short(sha):
    """The first 12 characters of a sha."""
    return sha[:12]


# ----- the index: read, check, write -----


def load_schema(path=SCHEMA_FILE):
    """The schema of the index (scripts/index.py reads it the way it reads its own); raises Refused."""
    try:
        return ix.load_schema(path)
    except ix.Refused as error:
        raise Refused(str(error)) from error


def rule_failures(data):
    """The failures of the rules a schema cannot say, each "<field>: <problem>"."""
    fails = []
    for work, fix in data['fixes'].items():
        where = f'fixes.{work}'
        if not WORK_RE.fullmatch(work):
            fails.append(f'{where}: the key is not a work name (<yyyy-mm-dd>-<kebab-slug>)')
        target = fix['target']
        if fix['lower'] != LOWER[target]:
            fails.append(f'{where}.lower: {fix["lower"]} is not the branch below {target} ({LOWER[target]})')
        if fix['branch'].split('/')[0] != f'fix-{target}':
            fails.append(f'{where}.branch: {fix["branch"]} is not a fix of {target}')
        if not fix['repos']:
            fails.append(f'{where}.repos: no repository')
        for key, repo in fix['repos'].items():
            spot = f'{where}.repos.{key}'
            try:
                if normal_key(key) != key:
                    raise Usage(key)
            except Usage:
                fails.append(f'{spot}: the key is not a repository key')
                continue
            if repo['folder'] != folder_of(key):
                fails.append(f'{spot}.folder: {repo["folder"]} is not the folder of {key} ({folder_of(key)})')
            if repo['guide'] not in (f'{repo["folder"]}/{work}.md', f'{work}.md'):
                fails.append(f'{spot}.guide: {repo["guide"]} is not {repo["folder"]}/{work}.md nor {work}.md')
        seen = set()
        for pos, item in enumerate(fix['corrections']):
            spot = f'{where}.corrections[{pos}]'
            if item['id'] in seen:
                fails.append(f'{spot}.id: {item["id"]} is given twice')
            seen.add(item['id'])
            if item['repo'] not in fix['repos']:
                fails.append(f'{spot}.repo: {item["repo"]} is not a repository of the fix')
            if not item['commits']:
                fails.append(f'{spot}.commits: no commit')
            if not item['files']:
                fails.append(f'{spot}.files: no file')
            if '\n' in item['summary'] or '\r' in item['summary']:
                fails.append(f'{spot}.summary: more than one line')
            if item['situation'] != item['suggested']['situation'] and not (item['reason'] or '').strip():
                fails.append(f'{spot}.reason: the situation {item["situation"]} is not the suggested one '
                             f'({item["suggested"]["situation"]}) and has no reason')  # fmt: skip
            for step in item['outcomes']:
                if step not in STEPS[target]:
                    steps = ', '.join(STEPS[target])
                    fails.append(f'{spot}.outcomes.{step}: not a step of a fix of {target} ({steps})')
    return fails


def failures(data, schema):
    """The schema failures of the index, then (when it has its shape) the failures of the rules."""
    fails = ix.validate(data, schema, schema, 'index')
    if fails:
        return fails
    return [f'index.{f}' for f in rule_failures(data)]


def require_valid(data, schema, what):
    """Raises Refused naming every failure of the index (what: read or to write)."""
    fails = failures(data, schema)
    if fails:
        raise Refused(f'{what} is not a valid migration index:\n  ' + '\n  '.join(fails))


def read_index(folder, schema):
    """The index of the migration folder, validated first; an empty index when the file does not exist."""
    path = os.path.join(folder, INDEX)
    if not os.path.lexists(path):
        return {'schema': VERSION, 'fixes': {}}
    if os.path.islink(path) or not os.path.isfile(path):
        raise Refused(f'{path} is not a regular file')
    try:
        with open(path, encoding='utf-8') as handle:
            data = json.load(handle)
    except (OSError, ValueError) as error:
        raise Refused(f'{path} is not valid JSON: {error}') from error
    require_valid(data, schema, path)
    return data


def dump(data):
    """The text of the index: keys sorted, 2-space indent, a trailing newline."""
    return json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + '\n'


def write_file(path, text):
    """Writes a file whole through a temporary file beside it, then a rename."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    handle, tmp = tempfile.mkstemp(prefix='.migration-', dir=os.path.dirname(path))
    try:
        with os.fdopen(handle, 'w', encoding='utf-8', newline='\n') as out:
            out.write(text)
        os.replace(tmp, path)
    except OSError:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def write_index(folder, data, schema):
    """Validates the whole index, then writes it; raises Refused (nothing written) when it fails."""
    require_valid(data, schema, 'the index to write')
    write_file(os.path.join(folder, INDEX), dump(data))


def fix_of(data, work):
    """The entry of a work; raises Refused when the index has none."""
    if work not in data['fixes']:
        raise Refused(f'no migration record of {work}: it is created when its fix clones open (open <work> <repo>... '
                      '--branch fix-qa/<slug> or fix-main/<slug>), or by create')  # fmt: skip
    return data['fixes'][work]


def add_event(fix, event, correction=None):
    """Appends an entry to the history of the fix: now and the event, and for a record the correction as recorded."""
    entry = {'at': now(), 'event': event}
    if correction is not None:
        entry['correction'] = {k: v for k, v in correction.items() if k != 'outcomes'}
    fix['history'].append(entry)


# ----- the guide -----


def guide_skeleton(work, fix):
    """The skeleton of a guide: a title and a header (work, branch, target, lower branch); no repository yet."""
    return (
        f'# Migration guide: {work}\n\n'
        f'- Work: {work}\n'
        f'- Branch: {fix["branch"]}\n'
        f'- Target: {fix["target"]}\n'
        f'- Lower: {fix["lower"]}\n'
    )  # fmt: skip


def repo_heading(key):
    """The heading of a repository in a guide."""
    return f'## Repository: {key}'


def read_guide(folder, guide):
    """The text of a guide, or None when it does not exist or cannot be read."""
    try:
        with open(os.path.join(folder, guide), encoding='utf-8') as handle:
            return handle.read()
    except (OSError, UnicodeDecodeError):
        return None


def section(text, cid):
    """The lines of the section of a correction in a guide (below its "## C-<n>" heading, up to the next "## "
    heading), or None when the guide has no such heading. A heading given twice: the first one."""
    if text is None:
        return None
    lines = text.splitlines()
    for pos, line in enumerate(lines):
        match = CORRECTION_HEADING.match(line)
        if match and match.group(1) == cid:
            body = []
            for rest in lines[pos + 1 :]:
                if rest.startswith('## '):
                    break
                body.append(rest)
            return body
    return None


def instructions(body):
    """The lines of a section above its first "### Step" sub-heading."""
    out = []
    for line in body:
        if STEP_HEADING.match(line):
            break
        out.append(line)
    return out


def step_notes(body, step):
    """The lines under the "### Step <step>" sub-heading of a section (up to the next ### heading), or None."""
    for pos, line in enumerate(body):
        match = STEP_HEADING.match(line)
        if match and match.group(1) == step:
            notes = []
            for rest in body[pos + 1 :]:
                if rest.startswith('### '):
                    break
                notes.append(rest)
            return notes
    return None


def filled(lines):
    """True when the lines hold any text."""
    return lines is not None and any(line.strip() for line in lines)


def section_gap(folder, fix, item):
    """Why the section of a correction does not hold what its situation needs, or None."""
    if item['situation'] not in NEEDS_SECTION:
        return None
    guide = fix['repos'][item['repo']]['guide']
    text = read_guide(folder, guide)
    if text is None:
        return f'{item["id"]} ({item["situation"]}): its guide {guide} is missing'
    body = section(text, item['id'])
    if body is None:
        return f'{item["id"]} ({item["situation"]}): no section "## {item["id"]}: <summary>" in {guide}'
    if not filled(instructions(body)):
        return f'{item["id"]} ({item["situation"]}): its section in {guide} is empty'
    return None


def notes_gap(folder, fix, item, step):
    """Why an adapted step of a correction has no notes in its guide, or None."""
    guide = fix['repos'][item['repo']]['guide']
    body = section(read_guide(folder, guide), item['id'])
    if body is None:
        return f'{item["id"]} adapted on {step}: no section "## {item["id"]}: <summary>" in {guide}'
    if not filled(step_notes(body, step)):
        return f'{item["id"]} adapted on {step}: no notes under "### Step {step}" of its section in {guide}'
    return None


# ----- git: the clone, the correction, the lower branch -----


def git_env(repo, *args, env=None, data=None):
    """Runs git in a repository, with an environment (a temporary index) and data on its stdin when given; returns
    (exit code, stdout). Every git this script runs goes through here (Reader too): the one seam of git."""
    try:
        done = subprocess.run(
            ['git', '-C', repo, *args], capture_output=True, text=True, check=False, timeout=gf.GIT_TIMEOUT,
            errors='replace', env=env, **({'stdin': subprocess.DEVNULL} if data is None else {'input': data}),
        )  # fmt: skip
    except (OSError, subprocess.TimeoutExpired) as error:
        raise Refused(f'git could not run in {repo}: {error}') from error
    return done.returncode, done.stdout


class Reader(gf.Git):
    """The git reads of scripts/git-flow.py (commit, is_ancestor, read, changed_files) on one clone, run by git_env."""

    def run(self, *args, data=None):
        """Runs git in the clone through git_env; returns (exit code, stdout)."""
        return git_env(self.repo, *args, data=data)


def clones_of(given):
    """{key: clone path} of the --clone <key>=<path> options."""
    clones = {}
    for pair in given or ():
        key, sep, path = pair.partition('=')
        if not sep or not path:
            raise Usage(f'--clone takes <key>=<clone path>: {pair}')
        clones[normal_key(key)] = path
    return clones


def key_of(fix, given):
    """The repository a command names (--key), or the only one of the fix; raises Usage."""
    if given:
        key = normal_key(given)
        if key not in fix['repos']:
            raise Refused(f'{key} is not a repository of the fix ({", ".join(sorted(fix["repos"]))})')
        return key
    if len(fix['repos']) != 1:
        raise Usage(f'--key: the fix has several repositories ({", ".join(sorted(fix["repos"]))})')
    return next(iter(fix['repos']))


def open_clone(clones, key):
    """The git reader of the clone of a repository; raises Usage when no --clone names it."""
    if key not in clones:
        raise Usage(f'no --clone {key}=<clone path>')
    return Reader(clones[key])


def resolve(git, rev, what):
    """The full sha of a revision in the clone; raises Refused."""
    sha = git.commit(rev)
    if not sha:
        raise Refused(f'{what} {rev} is not a commit of {git.repo}')
    return sha


def correction_commits(git, base, revs):
    """The commits of a correction, oldest first: each must be on the clone's HEAD and not on the fix base."""
    head = resolve(git, 'HEAD', 'HEAD')
    base = resolve(git, base, 'the fix base')
    shas = []
    for rev in revs:
        sha = resolve(git, rev, '--commit')
        if not git.is_ancestor(sha, head) or git.is_ancestor(sha, base):
            raise Refused(f'--commit {rev} ({short(sha)}) is not a commit of the fix: base..HEAD of {git.repo}')
        if sha not in shas:
            shas.append(sha)
    order = git.read('rev-list', '--topo-order', '--reverse', head, f'^{base}').split()
    return [sha for sha in order if sha in shas]


def correction_files(git, shas, prefix=''):
    """The files the commits change (merges left out), the changelogs and the files of the migration folder (its
    prefix in the repository, '' when it lies outside) left out, sorted."""
    changed = git.changed_files('--no-walk=unsorted', *shas)
    paths = {p for found in changed.values() for p in found}
    return sorted(p for p in paths if not is_changelog(p) and not (prefix and p.startswith(prefix)))


def applies_in_reverse(git, lower, shas, files):
    """True when the patch of the commits on those files applies in reverse on the lower commit: each commit,
    newest first, on a temporary git index read from it, so the clone's own index and working tree stay as they
    are."""
    with tempfile.TemporaryDirectory(prefix='aiwp-migration-') as tmp:
        env = dict(os.environ, GIT_INDEX_FILE=os.path.join(tmp, 'index'))
        if git_env(git.repo, 'read-tree', lower, env=env)[0] != 0:
            raise Refused(f'the tree of {lower} could not be read in {git.repo}')
        applied = False
        for sha in reversed(shas):
            code, patch = git_env(git.repo, 'diff-tree', '-p', '--binary', '--full-index', '--no-renames', '--root',
                                  sha, '--', *files)  # fmt: skip
            if code != 0:
                raise Refused(f'git diff-tree {short(sha)} failed in {git.repo}')
            if not patch.strip():
                continue
            if git_env(git.repo, 'apply', '--cached', '-R', env=env, data=patch)[0] != 0:
                return False
            applied = True
        return applied


def lower_changes(git, base, lower, files):
    """(the commit the count starts from, [(sha, subject)] of the lower commits that changed the files, oldest
    first). It starts from the merge-base of the fix base and the lower commit, not from the base: the base is a
    commit of the target (a version tag of qa or main), which the lower branch need not hold (a version commit of
    main made after qa moved on, a squashed pull request), while the merge-base is what both hold."""
    code, out = git.run('merge-base', base, lower)
    since = out.strip()
    if code != 0 or not since:
        raise Refused(f'the fix base {short(base)} and {lower} have no commit in common in {git.repo}')
    out = git.read('log', '--no-merges', '--reverse', '--format=%H%x09%s', f'{since}..{lower}', '--', *files)
    found = []
    for line in out.splitlines():
        sha, _, subject = line.partition('\t')
        if sha:
            found.append((sha, subject))
    return since, found


def suggestion(git, base, lower_ref, shas, files):
    """The suggested situation of a correction: {situation, reason, lowerCommits}."""
    lower = resolve(git, lower_ref, 'the lower ref')
    if applies_in_reverse(git, lower, shas, files):
        return {'situation': 'already-fixed', 'reason': f'its patch applies in reverse on {lower_ref}: it already '
                'holds the change', 'lowerCommits': []}  # fmt: skip
    since, found = lower_changes(git, base, lower, files)
    if not found:
        return {'situation': 'merge', 'reason': f'{lower_ref} changed none of its files since the fix base '
                f'(their common commit {short(since)})', 'lowerCommits': []}  # fmt: skip
    lower_files = git.changed_files('--no-walk=unsorted', *[sha for sha, _ in found])
    touched = sorted(set(files) & {p for paths in lower_files.values() for p in paths})
    return {
        'situation': 'adapt',
        'reason': f'{lower_ref} changed {", ".join(touched)} since the fix base (their common commit {short(since)}):'
        f' {len(found)} commit{"s" if len(found) != 1 else ""}',
        'lowerCommits': [{'sha': sha, 'subject': subject} for sha, subject in found],
    }


def analysis(folder, fix, args):
    """(key, the commits, the files, the suggestion) of the correction the options name."""
    key = key_of(fix, args.key)
    git = open_clone(clones_of(args.clone), key)
    base = fix['repos'][key]['base']
    shas = correction_commits(git, base, args.commit)
    files = correction_files(git, shas, migration_prefix(folder, git.repo))
    if not files:
        raise Refused('the commits change only changelogs or the migration records: no correction to record')
    lower_ref = args.lower_ref or f'refs/remotes/origin/{fix["lower"]}'
    return key, shas, files, suggestion(git, base, lower_ref, shas, files)


def own_commits(git, base, migration_prefix):
    """[(sha, subject, files)] of the fix's own commits that change something a correction must cover: base..HEAD,
    merges and the version commit left out, the changelogs and the files of the migration folder left out."""
    out = git.read('log', '--no-merges', '--reverse', '--format=commit %H%x09%s', '--name-only', '--no-renames',
                   'HEAD', f'^{base}', '--')  # fmt: skip
    found, current = [], None
    for line in out.splitlines():
        if line.startswith('commit '):
            sha, _, subject = line[len('commit ') :].partition('\t')
            current = (sha, subject, [])
            found.append(current)
        elif line and current:
            current[2].append(line)
    kept = []
    for sha, subject, paths in found:
        if subject.startswith(RELEASE_SUBJECT):
            continue
        paths = [p for p in paths if not is_changelog(p) and not (migration_prefix and p.startswith(migration_prefix))]
        if paths:
            kept.append((sha, subject, paths))
    return kept


def migration_prefix(folder, repo):
    """The migration folder relative to the top of the repository, with a trailing /, when it lies inside it (the
    maintenance keeps it in the repository it fixes); else ''."""
    code, out = git_env(repo, 'rev-parse', '--show-toplevel')
    if code != 0 or not out.strip():
        return ''
    top = os.path.realpath(out.strip())
    real = os.path.realpath(folder)
    if real == top or not real.startswith(top + os.sep):
        return ''
    return os.path.relpath(real, top).replace(os.sep, '/') + '/'


# ----- git: what the branches of the way down hold (reconcile) -----


def refs_of(given):
    """{branch: ref} of the --ref <branch>=<ref> options."""
    refs = {}
    for pair in given or ():
        branch, sep, ref = pair.partition('=')
        if not sep or branch not in ('main', 'qa', 'developer') or not ref:
            raise Usage(f'--ref takes <branch>=<ref>, the branch main, qa or developer: {pair}')
        refs[branch] = ref
    return refs


def branch_ref(refs, branch):
    """The ref a branch is read at: the one --ref gave, else refs/remotes/origin/<branch>."""
    return refs.get(branch, f'refs/remotes/origin/{branch}')


def holds(git, commits, rev):
    """True when the revision holds every commit."""
    return all(git.is_ancestor(sha, rev) for sha in commits)


def derive(fix, clones, refs):
    """What git says of a published fix: ([(id, step)] of the steps with no outcome whose branch holds the correction,
    a fast-forward of the flow, True when every step holds every correction and each one then has an outcome on
    each). A correction adapt or already-fixed is never filled on the lower branch of the fix (its step is a merge,
    the session's). A repository with no clone given, or a branch its clone lacks: nothing derived for it, and never
    done."""
    if fix['status'] != 'published' or not fix['corrections']:
        return [], False
    fills, complete, readers = [], True, {}
    for item in fix['corrections']:
        key = item['repo']
        if key not in clones:
            complete = False
            continue
        if key not in readers:
            readers[key] = Reader(clones[key])
        git = readers[key]
        for step in STEPS[fix['target']]:
            branch = git.commit(branch_ref(refs, step))
            if not branch or not holds(git, item['commits'], branch):
                complete = False
            elif step in item['outcomes']:
                continue
            elif step == fix['lower'] and item['situation'] != 'merge':
                complete = False
            else:
                fills.append((item['id'], step))
    return fills, complete


def derived_or_none(fix, args):
    """derive for the --clone and --ref options of a read-only command, ([], False) with no clone or when git cannot
    say: what reconcile would write is only said there, never a failure."""
    clones = clones_of(args.clone)
    if not clones:
        return [], False
    try:
        return derive(fix, clones, refs_of(args.ref))
    except (Refused, Usage):
        return [], False


# ----- the commands -----


def emit_write(files, event):
    """Prints the files the commit of a write holds and its event."""
    for path in files:
        print(f'file: {path}')
    print(f'event: {event}')


def cmd_create(folder, work, args, schema):
    """Creates the entry of a fix and the skeleton of its guides, or adds the repositories it lacks."""
    try:
        kind = gf.load_flow().classify(args.branch)
    except Refused as error:
        raise Usage(f'--branch: {error}') from error
    if kind.key not in FIX_TYPES:
        raise Usage(f'--branch: {args.branch} is not a fix of qa or main (fix-qa/<slug>, fix-main/<slug>)')
    target = FIX_TYPES[kind.key]
    repos = {}
    for pair in args.repo:
        key, sep, base = pair.partition('=')
        if not sep or not SHA_RE.fullmatch(base):
            raise Usage(f'--repo takes <key>=<full sha of the fix base>: {pair}')
        repos[normal_key(key)] = base
    if not repos:
        raise Usage('create needs a --repo <key>=<base sha>')
    data = read_index(folder, schema)
    new = copy.deepcopy(data)
    fix = new['fixes'].get(work)
    created = fix is None
    if created:
        fix = {'branch': args.branch, 'target': target, 'lower': LOWER[target], 'status': 'open', 'repos': {},
               'corrections': [], 'history': []}  # fmt: skip
        new['fixes'][work] = fix
    elif fix['branch'] != args.branch:
        raise Refused(f'the record of {work} is the fix {fix["branch"]}, not {args.branch}: one fix per work')
    added = [key for key in repos if key not in fix['repos']]
    if added and fix['status'] != 'open':
        raise Refused(f'the fix of {work} is {fix["status"]}: no repository is added to it')
    for key in added:
        fix['repos'][key] = {'folder': folder_of(key), 'base': repos[key], 'guide': guide_of(key, work, args.flat)}
    guides = {}
    for key in sorted(fix['repos']):
        guide = fix['repos'][key]['guide']
        text = guides.get(guide, read_guide(folder, guide))
        if text is None:
            text = guide_skeleton(work, fix)
        if repo_heading(key) not in text.splitlines():
            text = text.rstrip('\n') + f'\n\n{repo_heading(key)}\n'
        guides[guide] = text
    changed = sorted(g for g, text in guides.items() if text != read_guide(folder, g))
    if not created and not added and not changed:
        print(f'unchanged: the record of {work} already holds {", ".join(sorted(repos))}')
        return EXIT_OK
    event = 'create' if created else f'add {" ".join(added)}' if added else 'guide'
    if created or added:
        add_event(fix, event)
        require_valid(new, schema, 'the index to write')
    for guide in changed:
        write_file(os.path.join(folder, guide), guides[guide])
    files = [INDEX] if (created or added) else []
    if files:
        write_index(folder, new, schema)
    emit_write(files + changed, event)
    for key in added:
        print(f'recorded: {key} (folder {fix["repos"][key]["folder"]}, base {short(repos[key])}, guide '
              f'{fix["repos"][key]["guide"]})')  # fmt: skip
    return EXIT_OK


def print_suggestion(found):
    """Prints a suggestion: its situation, its reason and its lower commits."""
    print(f'suggested: {found["situation"]}')
    print(f'reason: {found["reason"]}')
    for commit in found['lowerCommits']:
        print(f'lower: {short(commit["sha"])} {commit["subject"]}')


def cmd_suggest(folder, work, args, schema):
    """Prints the suggested situation of a correction."""
    fix = fix_of(read_index(folder, schema), work)
    key, shas, files, found = analysis(folder, fix, args)
    print(f'correction: {key}: {" ".join(short(s) for s in shas)}; files: {", ".join(files)}')
    print_suggestion(found)
    return EXIT_OK


def cmd_record(folder, work, args, schema):
    """Records a correction: its commits, files, summary, repository, suggestion and situation."""
    if not ID_RE.fullmatch(args.id):
        raise Usage(f'--id is C-<n>: {args.id}')
    summary = args.summary.strip()
    if not summary or '\n' in summary or '\r' in summary:
        raise Usage('--summary is one non-empty line')
    data = read_index(folder, schema)
    new = copy.deepcopy(data)
    fix = fix_of(new, work)
    if fix['status'] == 'done':
        raise Refused(f'the fix of {work} is done: a correction is recorded until its way down begins')
    if any(item['outcomes'] for item in fix['corrections']):
        raise Refused(f'the way down of {work} began (an outcome is recorded): a correction is recorded until then')
    key, shas, files, found = analysis(folder, fix, args)
    taken = {
        sha: c['id'] for c in fix['corrections'] if c['id'] != args.id and c['repo'] == key for sha in c['commits']
    }
    for sha in shas:
        if sha in taken:
            raise Refused(f'{args.id}: {short(sha)} is already in {taken[sha]}: a commit belongs to exactly one '
                          f'correction (record {taken[sha]} again to move it)')  # fmt: skip
    reason = (args.reason or '').strip() or None
    if args.situation != found['situation'] and not reason:
        raise Refused(f'{args.id}: the situation {args.situation} is not the suggested one ({found["situation"]}: '
                      f'{found["reason"]}): give --reason')  # fmt: skip
    old = next((c for c in fix['corrections'] if c['id'] == args.id), None)
    item = {
        'id': args.id, 'repo': key, 'summary': summary, 'commits': shas, 'files': files, 'suggested': found,
        'situation': args.situation, 'reason': reason, 'recordedAt': now(),
        'outcomes': old['outcomes'] if old else {},
    }  # fmt: skip
    gap = section_gap(folder, fix, item)
    if gap:
        needed = {
            'adapt': f'per file of {fix["lower"]}, how to apply the correction',
            'already-fixed': f'where {fix["lower"]} already holds the fix',
        }  # fmt: skip
        raise Refused(f'{gap}: write it first ({needed[args.situation]})')
    others = [c for c in fix['corrections'] if c['id'] != args.id]
    fix['corrections'] = sorted(others + [item], key=lambda c: int(c['id'][2:]))
    add_event(fix, f'record {args.id}', item)
    write_index(folder, new, schema)
    emit_write([INDEX, fix['repos'][key]['guide']], f'record {args.id}')
    print(f'recorded: {args.id} {key} {args.situation}' + (f' (suggested {found["situation"]})' if args.situation
                                                            != found['situation'] else ''))  # fmt: skip
    return EXIT_OK


def cmd_outcome(folder, work, args, schema):
    """Records what a step of the way down did with a correction."""
    data = read_index(folder, schema)
    new = copy.deepcopy(data)
    fix = fix_of(new, work)
    item = next((c for c in fix['corrections'] if c['id'] == args.id), None)
    if item is None:
        raise Refused(f'{args.id} is not a correction of {work}')
    if args.step not in STEPS[fix['target']]:
        steps = ', '.join(STEPS[fix['target']])
        raise Usage(f'--step: {args.step} is not a step of a fix of {fix["target"]} ({steps})')
    if fix['status'] == 'done':
        raise Refused(f'the fix of {work} is done')
    if args.outcome == 'adapted':
        gap = notes_gap(folder, fix, item, args.step)
        if gap:
            raise Refused(f'{gap}: write how it was adapted first')
    item['outcomes'][args.step] = {'outcome': args.outcome, 'at': now()}
    event = f'outcome {args.id} {args.step} {args.outcome}'
    add_event(fix, event)
    write_index(folder, new, schema)
    emit_write([INDEX, fix['repos'][item['repo']]['guide']], event)
    print(f'recorded: {args.id} {args.outcome} on {args.step}')
    return EXIT_OK


def cmd_status(folder, work, args, schema):
    """Moves the status of a fix forward."""
    data = read_index(folder, schema)
    new = copy.deepcopy(data)
    fix = fix_of(new, work)
    if fix['status'] == args.value:
        print(f'unchanged: the fix of {work} is {args.value}')
        return EXIT_OK
    if STATUSES.index(args.value) < STATUSES.index(fix['status']):
        raise Refused(f'the fix of {work} is {fix["status"]}: its status goes only forward (open -> published -> done)')
    fix['status'] = args.value
    add_event(fix, f'status {args.value}')
    write_index(folder, new, schema)
    emit_write([INDEX], f'status {args.value}')
    print(f'recorded: {work} {args.value}')
    return EXIT_OK


def cmd_reconcile(folder, work, args, schema):
    """Writes what git says of a published fix: merged for the steps held by a fast-forward, then done."""
    data = read_index(folder, schema)
    new = copy.deepcopy(data)
    fix = fix_of(new, work)
    clones = clones_of(args.clone)
    if not clones:
        raise Usage('reconcile needs a --clone <key>=<clone path>')
    fills, complete = derive(fix, clones, refs_of(args.ref))
    if not fills and not complete:
        print(f'unchanged: the fix of {work} is {fix["status"]}: no step held by a fast-forward to record')
        return EXIT_OK
    at = now()
    by_id = {item['id']: item for item in fix['corrections']}
    for cid, step in fills:
        by_id[cid]['outcomes'][step] = {'outcome': 'merged', 'at': at}
    if complete:
        fix['status'] = 'done'
    add_event(fix, 'reconcile')
    write_index(folder, new, schema)
    emit_write([INDEX], 'reconcile')
    for cid, step in fills:
        print(f'recorded: {cid} merged on {step} (a fast-forward)')
    if complete:
        print(f'recorded: {work} done')
    return EXIT_OK


def derived_line(fix, fills, complete):
    """The "status:" line of what reconcile would write, or None."""
    if complete:
        return 'status: done (by fast-forward, not recorded yet)'
    if fills:
        steps = ', '.join(f'{cid} on {step}' for cid, step in fills)
        return f'status: {fix["status"]}; merged by fast-forward, not recorded yet: {steps}'
    return None


def check_gaps(folder, work, fix, clones):
    """The gaps of the records of a fix, one line each."""
    gaps = []
    for key in sorted(fix['repos']):
        guide = fix['repos'][key]['guide']
        if read_guide(folder, guide) is None:
            gaps.append(f'{key}: its guide {guide} is missing')
    owners = {}
    for item in fix['corrections']:
        for sha in item['commits']:
            owners.setdefault((item['repo'], sha), []).append(item['id'])
    for (key, sha), ids in owners.items():
        if len(ids) > 1:
            gaps.append(f'{key}: {short(sha)} is in more than one correction ({", ".join(ids)})')
    for item in fix['corrections']:
        gap = section_gap(folder, fix, item)
        if gap:
            gaps.append(gap)
        for step, done in sorted(item['outcomes'].items()):
            if done['outcome'] == 'adapted':
                gap = notes_gap(folder, fix, item, step)
                if gap:
                    gaps.append(gap)
    for key in sorted(clones):
        if key not in fix['repos']:
            gaps.append(f'{key}: not a repository of the record of {work}')
            continue
        git = Reader(clones[key])
        covered = {sha for c in fix['corrections'] if c['repo'] == key for sha in c['commits']}
        base = resolve(git, fix['repos'][key]['base'], 'the fix base')
        for sha, subject, _ in own_commits(git, base, migration_prefix(folder, clones[key])):
            if sha not in covered:
                gaps.append(f'{key}: {short(sha)} {subject}: in no correction')
    return gaps


def cmd_check(folder, work, args, schema):
    """Prints the gaps of the records of a fix; exit 1 when there is one."""
    data = read_index(folder, schema)
    if work not in data['fixes']:
        print(f'migration: no record of {work} in {os.path.join(folder, INDEX)}')
        return EXIT_REFUSED
    fix = data['fixes'][work]
    gaps = check_gaps(folder, work, fix, clones_of(args.clone))
    line = derived_line(fix, *derived_or_none(fix, args))
    if line:
        print(line)
    for gap in gaps:
        print(f'migration: {gap}')
    if gaps:
        return EXIT_REFUSED
    print(f'ok: {work}: {len(fix["corrections"])} corrections recorded, no gap')
    return EXIT_OK


def cmd_show(folder, work, args, schema):
    """Prints the guide of the way down of a fix."""
    fix = fix_of(read_index(folder, schema), work)
    fills, complete = derived_or_none(fix, args)
    status = 'done (by fast-forward, not recorded yet)' if complete else fix['status']
    print(f'fix {work}: {fix["branch"]}, {fix["target"]} -> {fix["lower"]}, status {status}')
    for key in sorted(fix['repos']):
        repo = fix['repos'][key]
        print(f'repository {key}: base {short(repo["base"])}, guide {repo["guide"]}')
    if not fix['corrections']:
        print('no correction recorded')
    for item in fix['corrections']:
        chosen = item['situation']
        if chosen != item['suggested']['situation']:
            chosen += f' (suggested {item["suggested"]["situation"]}; reason: {item["reason"]})'
        print(f'\n{item["id"]} {item["repo"]}: {chosen}: {item["summary"]}')
        print(f'  commits: {" ".join(short(s) for s in item["commits"])}')
        print(f'  files: {", ".join(item["files"])}')
        print(f'  why: {item["suggested"]["reason"]}')
        for commit in item['suggested']['lowerCommits']:
            print(f'  lower: {short(commit["sha"])} {commit["subject"]}')
        for step in STEPS[fix['target']]:
            if step in item['outcomes']:
                print(f'  step {step}: {item["outcomes"][step]["outcome"]} at {item["outcomes"][step]["at"]}')
            elif (item['id'], step) in fills:
                print(f'  step {step}: merged (by fast-forward, not recorded yet)')
        body = section(read_guide(folder, fix['repos'][item['repo']]['guide']), item['id'])
        if body is None:
            print(f'  guide: no section in {fix["repos"][item["repo"]]["guide"]}')
            continue
        for line in body:
            print(f'    {line}'.rstrip())
    return EXIT_OK


def cmd_corrections(folder, work, args, schema):
    """Prints the status of a fix and its corrections as tab-separated rows, for the flow's scripts."""
    data = read_index(folder, schema)
    if work not in data['fixes']:
        print('status\tnone')
        return EXIT_OK
    fix = data['fixes'][work]
    if args.step and args.step not in STEPS[fix['target']]:
        steps = ', '.join(STEPS[fix['target']])
        raise Usage(f'--step: {args.step} is not a step of a fix of {fix["target"]} ({steps})')
    key = normal_key(args.key) if args.key else None
    print(f'status\t{fix["status"]}\t{fix["target"]}\t{fix["lower"]}')
    for item in fix['corrections']:
        if key and item['repo'] != key:
            continue
        outcome = item['outcomes'].get(args.step, {}).get('outcome', '-') if args.step else '-'
        print('\t'.join(['correction', item['id'], item['repo'], item['situation'], outcome, *item['files']]))
    return EXIT_OK


# ----- the merge driver -----


class Conflict(Exception):
    """Two sides of a merge changed one field of the index two ways."""


def merge_value(base, ours, theirs, where):
    """The three-way merge of one value: the side that changed it, or the value both sides agree on; raises Conflict
    when both changed it two ways."""
    if ours == theirs:
        return ours
    if ours == base:
        return theirs
    if theirs == base:
        return ours
    raise Conflict(f'{where}: changed two ways')


def merge_history(base, ours, theirs, where):
    """The base entries, then the entries each side appended, ordered by their time, an entry both appended once."""
    base = base or []
    for side in (ours, theirs):
        if side[: len(base)] != base:
            raise Conflict(f'{where}: a side rewrote its base entries')
    added = list(ours[len(base) :])
    added += [entry for entry in theirs[len(base) :] if entry not in added]
    return base + sorted(added, key=lambda entry: entry['at'])


def merge_outcome(base, ours, theirs, where):
    """The outcome of one step: the same outcome both sides recorded at two times is one fact, the earliest kept (a
    fast-forward reconciled on two branches); else merge_value."""
    if ours and theirs and ours.get('outcome') == theirs.get('outcome'):
        return min(ours, theirs, key=lambda entry: entry.get('at', ''))
    return merge_value(base, ours, theirs, where)


def merge_correction(base, ours, theirs, where):
    """One correction both sides changed: field by field, its outcomes by step."""
    base = base or {}
    merged = {}
    for field in sorted(set(ours) | set(theirs)):
        spot = f'{where}.{field}'
        if field == 'outcomes':
            old = base.get(field) or {}
            steps = sorted(set(ours.get(field, {})) | set(theirs.get(field, {})))
            merged[field] = {
                step: merge_outcome(old.get(step), ours[field].get(step), theirs[field].get(step), f'{spot}.{step}')
                for step in steps
            }  # fmt: skip
        else:
            merged[field] = merge_value(base.get(field), ours.get(field), theirs.get(field), spot)
    return merged


def merge_keyed(old, mine, other, where, deep):
    """One record of a merge (a fix, a correction): the side that changed it, the value both agree on, or, changed on
    both sides, the deep merge of the two; None when it is removed. Raises Conflict when one side changed it and the
    other removed it."""
    if mine == other or old in (mine, other):
        return merge_value(old, mine, other, where)
    if mine is None or other is None:
        raise Conflict(f'{where}: changed on one side and removed on the other')
    return deep(old, mine, other, where)


def merge_corrections(base, ours, theirs, where):
    """The corrections of a fix both sides changed, by id, ordered by their number."""
    by_id = [{item['id']: item for item in side or []} for side in (base, ours, theirs)]
    merged = []
    for cid in set(by_id[1]) | set(by_id[2]):
        old, mine, other = (side.get(cid) for side in by_id)
        value = merge_keyed(old, mine, other, f'{where}.{cid}', merge_correction)
        if value is not None:
            merged.append(value)
    return sorted(merged, key=lambda item: int(item['id'][2:]))


def merge_fix(base, ours, theirs, where):
    """One fix both sides changed: field by field; the status the furthest; the corrections and the history merged."""
    base = base or {}
    merged = {}
    for field in sorted(set(ours) | set(theirs)):
        spot = f'{where}.{field}'
        old, mine, other = base.get(field), ours.get(field), theirs.get(field)
        if field == 'status' and mine in STATUSES and other in STATUSES:
            merged[field] = max(mine, other, key=STATUSES.index)
        elif field == 'history' and isinstance(mine, list) and isinstance(other, list):
            merged[field] = merge_history(old, mine, other, spot)
        elif field == 'corrections' and isinstance(mine, list) and isinstance(other, list):
            merged[field] = merge_corrections(old, mine, other, spot)
        else:
            merged[field] = merge_value(old, mine, other, spot)
    return merged


def merge_indexes(base, ours, theirs):
    """The three-way merge of the index: the fixes by work."""
    fixes = {}
    for work in sorted(set(ours['fixes']) | set(theirs['fixes'])):
        old, mine, other = (side['fixes'].get(work) for side in (base, ours, theirs))
        value = merge_keyed(old, mine, other, f'fixes.{work}', merge_fix)
        if value is not None:
            fixes[work] = value
    return {'schema': merge_value(base['schema'], ours['schema'], theirs['schema'], 'schema'), 'fixes': fixes}


def read_side(path, schema, what):
    """One side of a merge: the index of a file, an empty index for an empty or missing file (no base); raises
    Refused when it is not a valid index."""
    try:
        with open(path, encoding='utf-8') as handle:
            text = handle.read()
    except FileNotFoundError:
        text = ''
    except (OSError, UnicodeDecodeError) as error:
        raise Refused(f'{what}: {error}') from error
    if not text.strip():
        return {'schema': VERSION, 'fixes': {}}
    try:
        data = json.loads(text)
    except ValueError as error:
        raise Refused(f'{what} is not valid JSON: {error}') from error
    require_valid(data, schema, what)
    return data


def merge_driver(argv):
    """git's merge driver of the index: <base> <ours> <theirs> [<path>]; writes the merge over ours. Returns 0, 1 on a
    conflict (ours unchanged, the reason on stderr), 2 on a usage error."""
    if len(argv) not in (3, 4):
        print('error: usage: merge-driver <base> <ours> <theirs> [<path>]', file=sys.stderr)
        return EXIT_USAGE
    shown = argv[3] if len(argv) == 4 else INDEX
    try:
        schema = load_schema()
        sides = [read_side(path, schema, f'{shown} ({what})') for path, what in zip(argv, ('base', 'ours', 'theirs'))]
        merged = merge_indexes(*sides)
        require_valid(merged, schema, f'the merge of {shown}')
        write_file(os.path.abspath(argv[1]), dump(merged))
    except (Conflict, Refused, OSError) as error:
        print(f'conflict: {shown}: {error}', file=sys.stderr)
        return EXIT_REFUSED
    return EXIT_OK


def cmd_list(folder, work, args, schema):
    """Prints the works of the index, those of a status with --status."""
    data = read_index(folder, schema)
    for name in sorted(data['fixes']):
        if not args.status or data['fixes'][name]['status'] == args.status:
            print(name)
    return EXIT_OK


def parse_args(argv):
    """The parsed command line."""
    parser = Parser(prog='flow-migration.py', add_help=False)
    sub = parser.add_subparsers(dest='command')
    sub.required = True
    commands = {}
    for name in ('create', 'suggest', 'record', 'outcome', 'status', 'reconcile', 'check', 'show', 'corrections',
                 'list'):  # fmt: skip
        one = sub.add_parser(name, add_help=False)
        one.add_argument('--dir', required=True)
        if name != 'list':
            one.add_argument('--work', required=True)
        commands[name] = one
    commands['create'].add_argument('--branch', required=True)
    commands['create'].add_argument('--repo', action='append', default=[])
    commands['create'].add_argument('--flat', action='store_true')
    for name in ('suggest', 'record'):
        one = commands[name]
        one.add_argument('--key')
        one.add_argument('--clone', action='append', default=[])
        one.add_argument('--commit', action='append', required=True)
        one.add_argument('--lower-ref')
    commands['record'].add_argument('--id', required=True)
    commands['record'].add_argument('--summary', required=True)
    commands['record'].add_argument('--situation', required=True, choices=SITUATIONS)
    commands['record'].add_argument('--reason')
    commands['outcome'].add_argument('--id', required=True)
    commands['outcome'].add_argument('--step', required=True)
    commands['outcome'].add_argument('outcome', choices=OUTCOMES)
    commands['status'].add_argument('value', choices=STATUSES)
    for name in ('reconcile', 'check', 'show'):
        commands[name].add_argument('--clone', action='append', default=[])
        commands[name].add_argument('--ref', action='append', default=[])
    commands['list'].add_argument('--status', choices=STATUSES)
    commands['corrections'].add_argument('--key')
    commands['corrections'].add_argument('--step')
    args = parser.parse_args(argv)
    if args.command != 'list' and not WORK_RE.fullmatch(args.work):
        raise Usage(f'--work must be <yyyy-mm-dd>-<kebab-slug>: {args.work}')
    return args


COMMANDS = {
    'create': cmd_create, 'suggest': cmd_suggest, 'record': cmd_record, 'outcome': cmd_outcome,
    'status': cmd_status, 'reconcile': cmd_reconcile, 'check': cmd_check, 'show': cmd_show,
    'corrections': cmd_corrections, 'list': cmd_list,
}  # fmt: skip


def main(argv=None):
    """Runs one command; returns the exit code."""
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] == 'merge-driver':
        return merge_driver(argv[1:])
    if not argv or argv[0] in ('--help', '-h') or '--help' in argv[1:]:
        print(__doc__, file=sys.stdout if argv else sys.stderr)
        return EXIT_OK if argv else EXIT_USAGE
    try:
        args = parse_args(argv)
        folder = os.path.abspath(args.dir)
        if args.command != 'create' and not os.path.isdir(folder):
            raise Refused(f'no migration folder {args.dir}')
        return COMMANDS[args.command](folder, getattr(args, 'work', None), args, load_schema())
    except Usage as error:
        print(f'error: {error}', file=sys.stderr)
        return EXIT_USAGE
    except Refused as error:
        print(f'refused: {error}', file=sys.stderr)
        return EXIT_REFUSED


if __name__ == '__main__':
    sys.exit(main())
