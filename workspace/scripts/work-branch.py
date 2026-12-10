#!/usr/bin/env python3
"""The work branches of a workspace: a thin entry over the libraries of scripts/workbranch/.

It maps a layout, given as a JSON profile and a root, to the parameters of the libraries (the source of each
repository, the works folder, the data root and its repository, the product scripts they call) and runs one command.
Nothing is inferred from where this file lives but its own code (the workbranch package beside it): the root and the
profile are required. The protections are fixed here, never in a profile: the secret scan and the refusal of local
env files at push, only the own branch leaving in a session, never a force, the scanner command.

Run: python3 -I -B scripts/work-branch.py --root <folder> --profile <file> <command> [args] (--help).
"""

import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from workbranch import common, hooks, leave, life, link, push, record, run, transition  # noqa: E402

USAGE = """\
Usage: python3 -I -B scripts/work-branch.py --root <folder> --profile <file> <command> [args] [--help]

The work branches of a workspace: a branch of a repository checked out in its own path, <works>/<work>/<clone>/,
where everything is allowed; it is pushed at every commit and reaches its base only through the gate. --root is the
workspace's folder and --profile the JSON file of its layout (paths relative to the root: the sources of the
repositories, the works folder, the data root, the product scripts); both are required. <work> is
<yyyy-mm-dd>-<kebab-slug>, one folder per request.

Commands:
  open <work> <repo>... [--branch <type>/<slug>] [--request <name>] [--resume]
        <repo>: a folder relative to the projects folder of the profile, at any depth, a repo inside another one
        included; <own folder>/<name> for a repository of its own (custom/pocs/<name>, custom/tools/<name>); or the
        name of the data root's repository (custom). Optional when the profile has one repository. For each: clones
        it to <works>/<work>/<clone>/ (<clone>: its path with each / as --), its remote the real one, on the branch
        (default feat/<slug of work>) the git flow starts (git-flow.py start: type, base and start are the flow's);
        records the base, the source, the kind, the owning session (CLAUDE_CODE_SESSION_ID) in branch.<name>.* of
        the clone's own configuration; installs its hooks (below), copies its .env and local.settings.json files,
        configures the merge driver of the index, and pushes the branch. Prints "path: <clone>". A clone open
        already is reused ("(already open)"): its record and hooks written anew (a clone of the old aiwp.* shape
        too, those keys left in place), its owner the session that opens it. A fix-qa/ or fix-main/ branch needs
        its base on the remote of every repo, checked before any clone.
        --request <name>: the request the work runs, through the index of the data root: in to-do it starts (a
        request not committed is scanned for secrets, then committed as "chore(requests): add <name>"; then the
        move, "chore(requests): start <name>", each checked by index.py shape); in doing it resumes. Refused before
        any clone: a name the index lacks, a request merged or archived, one not eligible, a doing/ file of the
        same name, another work recording it, a work recording another one. The data root is pushed after (no
        remote, or a failed push: an attention: line, the commits stay; a later run pushes what was left).
        --resume: a branch on the remote already is gone on from there.
  run <work>/<clone> [--level 1|2|3|4|production] [--class <class>] -- <command>...
        Runs the command in the clone through the execution record (run-record.py run), once the judge of place
        says it stays there: a wrong place is denied; a remote or an unclear command is refused with the command
        that runs it through the record, for the permission mode to judge.
  status [<work>]
        Per work that records a request: "<works>/<work>  request=<file>" ("(missing)" when gone). Per clone:
        "<path>  branch= base= ahead= not-pushed= uncommitted= owner=", then its Docker copy groups ("  copy: <group>
        <state> ports=<ports>", agent-copy.py list; "Docker: not reachable" once) and its playground ("  playground:
        ...", playground.py status). Without <work>, last: the playgrounds of <playgrounds>/final/, then one "stale:
        <file>" line per file of requests/doing/ no work records.
  push <work>/<clone>
        Pushes the branch now, never forced, with the checks of what leaves.
  close <work> [--discard [--start-over]]
        Deletes <works>/<work>/ when no clone would lose anything (files not committed, a stash, commits off the
        remote, its branch not in <base> of the repository it was cloned from) and the folder holds only clones and
        the work's own files. Before the folder goes, the Docker copy groups of its clones are destroyed (agent-copy.py
        destroy: only agent_ groups, by their compose project label) and its playgrounds stopped and deleted
        (playground.py stop --delete); one that stays is an attention line, and the folder goes anyway.
        --discard deletes anyway and puts the request back in to-do ("chore(requests): put back <name>");
        --start-over first deletes each work branch on its remote (with the lease of the sha it pushed last), keeps
        the request in doing and marks its "## Stopped" section.
  merged <work>/<clone> [--request <name>]
        After the gate merged the clone: the request (the work's, else --request) goes to dev with the repo and the
        sha phase 1 judged, its Execution block committed with the move ("chore(requests): merged <name> into
        <base>"), then pushed. Run again: "already".
  index <command> [args]
        python3 -I -B <index.py> --root <data root> <command> [args]; status gets the names and the works of the
        profile; set <name> --step <id> <field>=<value>... is committed at once from HEAD and pushed.
  drop <name> [--reason <text>] [--by <name>]
        A request in to-do or a plan in planning goes to the archive's dropped/, committed and pushed.
  archive [--plans|--requests] [--days <n>]
        The requests in main and plans promoted for more than <n> days (default 7) go to the archive, one commit.
  hook <name> <path> [git arguments]
        What the clone's hooks exec: pre-commit (the commit lock, in a session), post-commit, post-merge,
        post-rewrite (push the branch), pre-push (never a force; in a session only the own branch; no local env
        file, no secret).
  _stop-check
        The Claude Code Stop hook (its JSON on stdin): blocks once while a clone the session owns has a commit not
        on the remote; a clone with no owner warns.

Not here (scripts/aiwp-cmds.sh): up, down, deploy, rollback, playground, custom-main, gate, apply, developer,
checkpoint, bring, bring-branch, promote, bugfix, qa.

The locks of a session hold when CLAUDE_CODE_SESSION_ID or CLAUDECODE is set, or Claude Code is among the processes
above (git-flow.py session). Environment: AIWP_SECRETS_CMD replaces the gitleaks run (tests: it gets the path and the
range); AIWP_DOCKER and AIWP_VALIDATE replace docker and validate.sh in the scan of a request it commits (tests).

Examples:
  python3 -I -B scripts/work-branch.py --root . --profile scripts/work-branch.json open 2026-12-10-invoice-total \\
      billing-api --request invoice-total
  python3 -I -B scripts/work-branch.py --root . --profile scripts/work-branch.json run \\
      2026-12-10-invoice-total/billing-api --level 1 -- npm test

Exit: 0 ok; 1 refused or failed; 2 usage error.
"""

WORK_RE = re.compile(r'^[0-9]{4}-[0-9]{2}-[0-9]{2}-[a-z0-9]+(-[a-z0-9]+)*$')
NAME_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]*$')
SESSION_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$')
VERSIONED = ('fix-qa', 'fix-main')
FIX_KINDS = ('fix-qa', 'fix-main', 'fix-qa-down', 'fix-main-down')
SCRIPT_KEYS = ('git_flow', 'guard_bash', 'run_record', 'index', 'index_driver', 'session_rename', 'validate',
               'compose', 'gitleaks_config')  # fmt: skip
# The scripts of the notes open prints, each optional in a profile (absent or null: no such note).
NOTE_KEYS = ('project_state', 'custom_repos')
# The scripts of the Docker copies and the playgrounds of status and close, each optional in a profile (absent or
# null: none of those lines or actions), with the profile's playgrounds folder.
DOCKER_KEYS = ('agent_copy', 'playground')
OVERRIDE_GROUP = re.compile(r'^name: "(agent_[0-9a-z_-]*)"$')
DOCKER_DOWN = 3
STATE_TIMEOUT = 20
TAGS_TIMEOUT = 30
ARCHIVE_README = """\
# Archive

What left the work: `requests/` (requests in production for more than the days of `/archive`), `plans/` (plans
promoted for more than those days) and `dropped/` (requests and plans dropped by `/request --drop` and
`/draft-prompt --drop`), each with its entry in `index.json`, written only by `scripts/index.py`.

Nothing here is read unless the person asks: no skill, rule or session lists these folders or opens their files on
its own. `/new-request --status --archive <days>` lists what was archived in the last days.
"""


class Stop(Exception):
    """Ends the command with an exit code, after its message was printed."""

    def __init__(self, code):
        """Keeps the exit code."""
        super().__init__(code)
        self.code = code


class IndexRefused(common.Refused):
    """index.py refused a command inside an operation: its exit code is the command's."""

    def __init__(self, message, code):
        """Keeps the message and index.py's exit code."""
        super().__init__(message)
        self.code = code


def say(line=''):
    """Prints a line on stdout at once (subprocesses write to the same stream)."""
    print(line, flush=True)


def tell(line):
    """Prints a line on stderr at once."""
    sys.stdout.flush()
    print(line, file=sys.stderr, flush=True)


def die(code, text):
    """Prints "error: <text>" on stderr and stops with the code."""
    tell(f'error: {text}')
    raise Stop(code)


class Layout:
    """The layout of a workspace: the root and the profile's places, as absolute paths, and its names."""

    def __init__(self, root, profile_path):
        """Reads the profile; raises common.Usage for a root or profile that is missing or not a profile."""
        self.root = common.physical(root)
        if self.root is None:
            raise common.Usage(f'--root is no folder: {root}')
        self.profile = os.path.realpath(profile_path)
        try:
            with open(self.profile, encoding='utf-8') as handle:
                data = json.load(handle)
        except (OSError, ValueError) as error:
            raise common.Usage(f'--profile cannot be read as JSON: {profile_path} ({error})') from error
        try:
            self.name = str(data['name'])
            self.command = str(data['command'])
            self.remote = str(data['remote'])
            self.works = self.path(data['works'])
            repos = data['repos']
            self.projects = self.path(repos['projects'])
            self.own = [str(folder).strip('/') for folder in repos['own']]
            self.single = repos.get('single')
            data_root = data['data']
            self.data_rel = str(data_root['root']).strip('/')
            self.data_root = self.path(self.data_rel)
            self.data_own = bool(data_root['own_repository'])
            self.data_repo = self.data_root if self.data_own else self.root
            self.data_branch = data_root.get('branch')
            self.data_remote = str(data_root['remote'])
            self.clean = str(data_root['clean'])
            self.scripts = {key: self.path(data['scripts'][key]) for key in SCRIPT_KEYS}
            self.scripts.update(
                {
                    key: self.path(data['scripts'][key]) if data['scripts'].get(key) else None
                    for key in NOTE_KEYS + DOCKER_KEYS
                }
            )
            self.playgrounds = self.path(data['playgrounds']) if data.get('playgrounds') else None
            self.hooks_cwd = self.path(data['hooks_cwd'])
            self.work_files = [str(pattern) for pattern in data['work_files']]
            self.gate_record = str(data['gate_record'])
            self.settings = self.path(data['settings'])
            names = data['index_status']
            self.run_command = str(names['run_command'])
            self.plan_command = str(names['plan_command'])
            self.works_source = str(names['works_source'])
        except (KeyError, TypeError, AttributeError) as error:
            raise common.Usage(f'--profile is not a profile of work-branch.py: {error} missing or wrong') from error
        if self.clean not in transition.CLEAN:
            raise common.Usage(f'--profile: data.clean is one of {", ".join(transition.CLEAN)}')

    def path(self, rel):
        """A place of the profile, relative to the root, as an absolute path."""
        rel = str(rel)
        if os.path.isabs(rel) or '..' in rel.split('/'):
            raise common.Usage(f'--profile: a place is relative to the root, inside it: {rel}')
        return os.path.normpath(os.path.join(self.root, rel))

    def rel(self, path):
        """A path relative to the root, for the messages."""
        return os.path.relpath(path, self.root)

    def label(self):
        """The data root's repository as the messages name it: <data root>/."""
        return f'{self.data_rel}/'

    def entry(self, *tail):
        """The argv that runs this entry with the root and the profile, absolute, then tail."""
        return [sys.executable, '-I', '-B', os.path.realpath(__file__), '--root', self.root, '--profile', self.profile,
                *tail]  # fmt: skip

    def doing_prefix(self):
        """The folder of the requests in progress as a work records them, relative to the root."""
        return f'{self.data_rel}/requests/doing'

    def data_prefix(self):
        """The data root relative to its repository, with a trailing /, '' when it is the repository."""
        rel = os.path.relpath(self.data_root, self.data_repo)
        return '' if rel == '.' else rel.replace(os.sep, '/') + '/'


# The environment the entry reads: the session, and whether the locks of a session hold.


def session_id():
    """The Claude Code session of the caller (CLAUDE_CODE_SESSION_ID), None when unset or not a safe id."""
    value = os.environ.get('CLAUDE_CODE_SESSION_ID', '')
    return value if SESSION_RE.match(value) else None


def locks(layout):
    """Whether the flow locks of a session hold: CLAUDE_CODE_SESSION_ID or CLAUDECODE set, or Claude Code among the
    processes above (git-flow.py session; only its "no session" releases them)."""
    if os.environ.get('CLAUDE_CODE_SESSION_ID') or os.environ.get('CLAUDECODE'):
        return True
    code, _, _ = common.flow(layout.scripts['git_flow'], 'session')
    return code != 1


def agent():
    """Whether a commit is made inside Claude Code (its message then ends with the agent marker)."""
    return bool(os.environ.get('CLAUDECODE'))


# The product scripts the entry calls: the git flow, the index and the shell functions of lib/index-driver.sh.


def flow_out(layout, *args):
    """Asks git-flow.py: (exit code, stdout, the reason)."""
    return common.flow(layout.scripts['git_flow'], *args)


def index(layout, *args, root=None):
    """Runs index.py on the data root (or root): its CompletedProcess."""
    return transition.index_run(layout.scripts['index'], root or layout.data_root, *args)


def driver(layout, function, *args, capture=True):
    """Calls a shell function of lib/index-driver.sh: (exit code, stdout). Its stderr goes to this stderr; with
    capture False its stdout too."""
    sys.stdout.flush()
    done = subprocess.run(
        ['bash', '-c', '. "$1" && shift && "$@"', 'index-driver', layout.scripts['index_driver'], function, *args],
        stdout=subprocess.PIPE if capture else None,
        text=True,
        stdin=subprocess.DEVNULL,
        check=False,
    )
    return done.returncode, (done.stdout or '') if capture else ''


def push_data(layout, own=()):
    """Pushes the data root's repository (index_push): the commits of this run and the transition commits an earlier
    run left; never fails the command (an attention: line says what stays)."""
    if not layout.data_own and not os.path.isdir(os.path.join(layout.data_repo, '.git')):
        return
    driver(layout, 'index_push', layout.data_repo, layout.scripts['index'], layout.data_root, layout.label(), *own,
           capture=False)  # fmt: skip


# The places: a repo argument, a clone path, the work branch paths.


def source_of(layout, repo):
    """(the source repository's physical path, its clone name, its kind argument) of a repo argument; stops 1 or 2
    as aiwp-cmds.sh open does. '.' is the root itself, only for a profile whose one repository it is (repos.single)."""
    given = repo
    repo = repo.rstrip('/') if repo not in ('', '/') else repo
    data_name = layout.data_rel
    if repo == '.' and layout.single == '.':
        src, name = layout.root, os.path.basename(layout.root)
    elif repo == data_name and layout.data_own:
        src, name = layout.data_root, data_name
    elif any(re.fullmatch(re.escape(own) + r'/[A-Za-z0-9][A-Za-z0-9._-]*', repo) for own in layout.own):
        src, name = os.path.join(layout.root, repo), repo.replace('/', '--')
        if not os.path.isdir(src):
            die(1, f'not found: {repo}')
        if not os.path.lexists(os.path.join(src, '.git')):
            die(1, f'{repo} is not a repository of its own yet; open {data_name}')
    else:
        if repo.startswith('/') or '..' in repo or not repo:
            die(2, f'<repo> is a folder relative to {layout.rel(layout.projects)}/: {given}')
        src, name = os.path.join(layout.projects, repo), None
    real = common.physical(src)
    if real is None:
        die(1, f'repo not found: {given}')
    if real == common.physical(layout.projects):
        die(2, f'<repo> is a folder relative to {layout.rel(layout.projects)}/: {given}')
    top = common.git(real, 'rev-parse', '--show-toplevel', check=False).stdout.strip()
    if not top or os.path.realpath(top) != real:
        die(1, f'not the root of a git repo: {given}')
    if name is None:
        projects = common.physical(layout.projects)
        if projects and common.inside(real, projects):
            name = os.path.relpath(real, projects).replace(os.sep, '--')
        else:
            parts = [part for part in repo.split('/') if part not in ('', '.')]
            name = '--'.join(parts)
    return real, name, repo


def clone_path(layout, given):
    """The physical path of <work>/<clone> under the works folder (also given relative to the root, or absolute);
    stops 1 when it is no clone there."""
    works = layout.works
    if given.startswith('/'):
        path = given
    elif given.startswith(layout.rel(works) + '/'):
        path = os.path.join(layout.root, given)
    else:
        path = os.path.join(works, given)
    real = common.physical(path)
    if real is None:
        die(1, f'not found: {given}')
    real_works = common.physical(works) or works
    parent = os.path.dirname(real)
    if os.path.dirname(parent) != real_works:
        die(1, f'refused: {given} is not a clone under {layout.rel(works)}/<work>/')
    top = common.git(real, 'rev-parse', '--show-toplevel', check=False).stdout.strip()
    if os.path.realpath(top or '/') != real:
        die(1, f'not a clone: {given}')
    return real


def work_folders(layout):
    """The work folders of the works folder, sorted."""
    if not os.path.isdir(layout.works):
        return []
    return sorted(
        os.path.join(layout.works, name)
        for name in os.listdir(layout.works)
        if os.path.isdir(os.path.join(layout.works, name))
    )


def clones_of(folder):
    """The clones of a work folder (its folders holding .git), sorted."""
    return sorted(
        os.path.join(folder, name)
        for name in os.listdir(folder)
        if os.path.isdir(os.path.join(folder, name)) and os.path.isdir(os.path.join(folder, name, '.git'))
    )


def branch_paths(layout):
    """Every work branch path of the works folder: <works>/<work>/<clone>."""
    return [clone for folder in work_folders(layout) for clone in clones_of(folder)]


def recorded_request(layout, folder):
    """The request a work folder records, relative to the root, or None."""
    return link.recorded(folder, layout.doing_prefix())


def read_record(path):
    """The record of a clone, or None when it has none readable."""
    try:
        return record.read(path)
    except common.Refused:
        return None


def old_key(path, key):
    """A key of the old shape of a clone (aiwp.<key> of its own configuration), or None."""
    done = common.git(path, 'config', '--local', '--get', f'aiwp.{key}', check=False)
    return done.stdout.strip() if done.returncode == 0 and done.stdout.strip() else None


# The data root: its repository, the request files, the secret scan of a request committed by open.


def data_branch(layout):
    """The branch of the data root's repository the transition commits go on: the profile's, else the one checked
    out; stops 1 when there is none."""
    if layout.data_branch:
        return layout.data_branch
    branch = common.out(layout.data_repo, 'symbolic-ref', '-q', '--short', 'HEAD', check=False)
    if not branch:
        die(1, f'{layout.label()} is not on a branch: nothing was changed')
    return branch


def is_data_repo(layout):
    """Whether the data root's repository is a git repository at its own top."""
    top = common.git(layout.data_repo, 'rev-parse', '--show-toplevel', check=False).stdout.strip()
    return bool(top) and os.path.realpath(top) == common.physical(layout.data_repo)


def require_index(layout):
    """Stops 1 unless the data root's repository is a git repository and the index scripts are there."""
    if not is_data_repo(layout):
        die(1, f'{layout.label()} is not a git repo: the request cannot move; nothing was changed')
    if not os.path.isfile(layout.scripts['index']):
        die(1, f'{layout.rel(layout.scripts["index"])} not found: the request cannot move; nothing was changed')
    if not os.path.isfile(layout.scripts['index_driver']):
        die(1, f'{layout.rel(layout.scripts["index_driver"])} not found')


def dpath(layout, rel):
    """A path under the data root, relative to its repository."""
    return layout.data_prefix() + rel


def porcelain(layout, *paths, untracked=False):
    """git status --porcelain of paths under the data root (relative to it), in its repository."""
    args = ['status', '--porcelain'] + (['--untracked-files=all'] if untracked else [])
    return common.out(layout.data_repo, *args, '--', *[dpath(layout, p) for p in paths], check=False)


def tracked(layout, rel):
    """Whether a path under the data root is tracked by its repository."""
    done = common.git(layout.data_repo, 'ls-files', '--error-unmatch', '--', dpath(layout, rel), check=False)
    return done.returncode == 0


def clean_file(layout, rel):
    """Whether a path under the data root is tracked and has no change."""
    return tracked(layout, rel) and not porcelain(layout, rel)


def require_clean(layout, *paths):
    """Stops 1 unless the data root's repository is git and the paths given have no change not committed."""
    if not is_data_repo(layout):
        die(1, f'{layout.label()} is not a git repo; nothing was changed')
    dirty = porcelain(layout, *paths, untracked=True)
    if dirty:
        listed = ';'.join(dirty.splitlines())
        die(1, f'{layout.label()} has changes not committed in what this commit would hold (another session\'s?): '
               f'{listed}; commit them by path first; nothing was changed')  # fmt: skip


def require_committed(layout, rel):
    """Stops 1 unless the request file (relative to the data root) is committed with no change."""
    lab = layout.label()
    if not is_data_repo(layout):
        die(1, f'{lab} is not a git repo: the request cannot move; nothing was changed')
    if not tracked(layout, rel):
        die(1, f'{lab}{rel} is not committed in {lab}: commit it by path first; nothing was changed')
    if porcelain(layout, rel):
        die(1, f'{lab}{rel} has changes not committed: commit them by path in {lab} first; nothing was changed')


def request_entry(layout, name, after):
    """(status, path) of a request of the index; stops 1 for a name it lacks or an index it cannot read."""
    lab = layout.label()
    done = index(layout, 'show', f'request:{name}', '--json')
    said = (done.stdout + done.stderr).strip()
    if done.returncode == 2:
        die(1, f'request not found in the index of {lab}: {name} ({said.removeprefix("error: ")}); {after}')
    if done.returncode != 0:
        die(1, f'the index of {lab} cannot be read: {said.removeprefix("refused: ")}; {after}')
    try:
        item = json.loads(done.stdout)['item']
        return item['status'], item['path']
    except (ValueError, KeyError, TypeError):
        die(1, f'the index of {lab} gave no entry for request:{name}; {after}')
    return None, None


def scan_files(layout, rels):
    """Scans files of the data root (relative to it) for secrets as guard-bash scans a commit there (validate.sh
    --only secrets once docker info answers): (0 clean | 1 a secret | 2 not run, the reason)."""
    docker = os.environ.get('AIWP_DOCKER') or 'docker'
    validate = os.environ.get('AIWP_VALIDATE') or layout.scripts['validate']
    found = shutil.which(docker)
    try:
        answered = found and subprocess.run([found, 'info'], capture_output=True, timeout=15, check=False)
    except (OSError, subprocess.TimeoutExpired):
        answered = None
    if not answered or answered.returncode != 0:
        return 2, 'Docker did not respond'
    listing = os.path.join(layout.root, 'tmp', f'work-branch-scan.{os.getpid()}')
    try:
        os.makedirs(os.path.dirname(listing), exist_ok=True)
        with open(listing, 'w', encoding='utf-8') as handle:
            handle.write(''.join(f'{layout.data_rel}/{rel}\n' for rel in rels))
        done = subprocess.run(
            ['bash', validate, '--only', 'secrets', '--path', layout.data_rel, '--files', listing],
            cwd=layout.root, capture_output=True, text=True, timeout=180, stdin=subprocess.DEVNULL, check=False,
        )  # fmt: skip
    except (OSError, subprocess.TimeoutExpired) as error:
        return 2, f'validate.sh did not run ({error})'
    finally:
        if os.path.exists(listing):
            os.remove(listing)
    if done.returncode == 0:
        return 0, ''
    said = re.sub(r'\x1b\[[0-9;]*[A-Za-z]', '', done.stdout + done.stderr)
    tell('\n'.join(said.strip().splitlines()[-30:]))
    if done.returncode == 1 and re.search(r'leaks found|RuleID|Finding:|tracked by git', said):
        return 1, ''
    return 2, f'validate.sh exit {done.returncode} with no finding'


def pending_shape(layout, name):
    """The shape of the commit of a request of to-do written by hand: an addition, or its file edited."""
    known = common.git(layout.data_repo, 'cat-file', '-e', f'HEAD:{dpath(layout, f"requests/to-do/{name}.md")}',
                       check=False).returncode == 0  # fmt: skip
    return f'request:{name} --edited' if known else f'request:{name} --add'


def blobs(layout, rel):
    """The blobs of a request file and of requests/index.json as they are on disk."""
    files = (dpath(layout, rel), dpath(layout, 'requests/index.json'))
    return ','.join(common.out(layout.data_repo, 'hash-object', '--', f, check=False) for f in files)


def pending_request(layout, name, after):
    """'-' when a request of to-do is committed with its entry, else the blobs open commits once its scan passed and
    a commit of it alone passes index.py shape (built, not committed). Stops 1 before anything changes."""
    lab = layout.label()
    rel = f'requests/to-do/{name}.md'
    index_clean = not porcelain(layout, 'requests/index.json')
    if clean_file(layout, rel) and index_clean:
        return '-'
    ignored = common.git(layout.data_repo, 'check-ignore', '-q', '--no-index', '--', dpath(layout, rel), check=False)
    if ignored.returncode == 0:
        die(1, f'{lab}{rel} is ignored by git in {lab}: it cannot be committed; change {lab}.gitignore or rename it; '
               f'{after}')  # fmt: skip
    files = ([] if clean_file(layout, rel) else [rel]) + ([] if index_clean else ['requests/index.json'])
    code, why = scan_files(layout, files)
    if code == 1:
        die(1, f'{lab}{" ".join(files)} holds a secret (the scan above): take it out, then run it again; {after}')
    if code != 0:
        die(1, f'the secret scan of {lab}{rel} did not run ({why}): a request written by hand is committed only after '
               f'the scan passes. Start Docker and run it again, or commit it and requests/index.json by path in '
               f'{lab} yourself (guard-bash asks you to confirm), then run it again; {after}')  # fmt: skip
    head = common.out(layout.data_repo, 'rev-parse', 'HEAD')
    sys.stdout.flush()
    done = subprocess.run(
        ['bash', '-c', '. "$1" && shift && "$@"', 'index-driver', layout.scripts['index_driver'], 'index_commit_object',
         layout.data_repo, layout.scripts['index'], layout.data_root, 'probe', pending_shape(layout, name), head,
         dpath(layout, 'requests/index.json'), dpath(layout, rel)],
        capture_output=True, text=True, stdin=subprocess.DEVNULL, check=False,
    )  # fmt: skip
    if done.returncode == 1:
        die(1, f'{lab}{rel} and requests/index.json cannot be committed as request:{name} alone:\n'
               f'{done.stderr.strip()}\ncommit the other changes of {lab}requests/index.json first (another '
               f'session\'s?); {after}')  # fmt: skip
    return blobs(layout, rel)


def commit_pending(layout, own, name, scanned, line, after):
    """Commits a request of to-do written by hand as it is on disk (its file and its entry, index_commit, checked by
    index.py shape), once its blobs are still those the scan passed."""
    lab = layout.label()
    rel = f'requests/to-do/{name}.md'
    if blobs(layout, rel) != scanned:
        die(1, f'{lab}{rel} or requests/index.json changed after the secret scan: nothing committed in {lab}; {after}')
    title = f'chore(requests): add {name}'
    message = f'{title}\n\n- {line}' + (f'\n\n{transition.MARKER}' if agent() else '')
    paths = (dpath(layout, 'requests/index.json'), dpath(layout, rel))
    code, out = driver(layout, 'index_commit', layout.data_repo, layout.scripts['index'], layout.data_root, message,
                       pending_shape(layout, name), *paths)  # fmt: skip
    if code != 0:
        die(1, f'the commit of {lab}{rel} and its entry was refused (above): nothing committed in {lab}; {after}')
    sha = out.strip().splitlines()[-1]
    own.append(sha)
    say(f'committed in {lab}: {common.out(layout.data_repo, "rev-parse", "--short", sha)} {title}')


def transition_commit(layout, own, title, body, operation, **options):
    """One transition commit of the data root (transition.commit on the tip of its branch, the clean mode of the
    profile, the shape line said; the push is push_data's). Returns the sha, or None when there was nothing to move;
    raises common.Refused as transition.commit does."""
    result = transition.commit(
        layout.data_repo, layout.data_root, data_branch(layout), layout.data_remote, title, operation,
        layout.scripts['index'], body=body, agent_marker=agent(), say=say, clean=layout.clean, on='head',
        shape_line=True, **options,
    )  # fmt: skip
    if result is None:
        return None
    own.append(result['sha'])
    short = common.out(layout.data_repo, 'rev-parse', '--short', result['sha'])
    say(f'committed in {layout.label()}: {short} {result["title"]}')
    return result['sha']


def move_request(layout, own, name, source, target, title, body, after):
    """Moves a request between two statuses (index move) in one transition commit, checked by index.py shape; a
    refusal puts the move back and stops 1, saying what follows (after)."""
    lab = layout.label()
    paths = ('requests/index.json', f'requests/{source}/{name}.md', f'requests/{target}/{name}.md')
    if porcelain(layout, *paths):
        die(1, f'{lab} has changes not committed in requests/index.json or the files of request:{name} (another '
               f'session\'s?): commit them by path first; {after}')  # fmt: skip

    def operation(move):
        """index move request:<name> <target>."""
        move.items = [f'request:{name}']
        done = index(layout, 'move', f'request:{name}', target)
        if done.returncode != 0:
            said = (done.stdout + done.stderr).strip().removeprefix('refused: ')
            raise IndexRefused(f'index move {name} {target} refused: {said}', done.returncode)
        move.shape = [f'request:{name}', '--to', target]

    try:
        transition_commit(layout, own, title, body, operation)
    except common.Refused as error:
        tell(str(error))
        tell(f'nothing committed or pushed: the move written on disk was put back, {lab} is as it was')
        die(1, f'the commit of the move of request:{name} to {target} was refused (above); {after}')


# open


def resolve_request(layout, given, work_folder):
    """The --request of open: ('pending', <name>, <scan>) for a request of to-do or ('doing', <name>, '-'). Stops 2
    for a path elsewhere or no name, 1 for the refusals, before anything is created."""
    lab = layout.label()
    after = 'nothing was created'
    folder = None
    if '/' in given:
        name = given.removeprefix(layout.root + '/').removeprefix('./')
        for status in ('to-do', 'doing'):
            prefix = f'{layout.data_rel}/requests/{status}/'
            if name.startswith(prefix):
                folder, name = status, name[len(prefix) :]
        if folder is None:
            die(2, f'--request is a name of the index of {lab}, or its file in {lab}requests/to-do/ or '
                   f'{lab}requests/doing/: {given}')  # fmt: skip
    else:
        name = given.removeprefix('request:')
    name = name.removesuffix('.md')
    if not NAME_RE.match(name):
        die(2, f'--request names one request of the index of {lab}: {given}')
    require_index(layout)
    status, path = request_entry(layout, name, after)
    if folder and folder != status:
        die(1, f'request:{name} is {status} ({path}), not in {folder}/; {after}')
    scan = '-'
    if status == 'to-do':
        if os.path.exists(os.path.join(layout.data_root, 'requests', 'doing', f'{name}.md')):
            die(1, f'{lab}requests/doing/{name}.md exists: that request is in progress ({layout.run_command} {name} '
                   f'resumes it or starts over); {after}')  # fmt: skip
        done = index(layout, 'eligible', f'request:{name}')
        if done.returncode != 0:
            lines = (done.stdout + done.stderr).strip().splitlines()
            die(1, f'{lines[-1] if lines else "not eligible"}; {after}')
        scan = pending_request(layout, name, after)
    elif status == 'doing':
        require_committed(layout, f'requests/doing/{name}.md')
    elif status in ('dev', 'qa', 'main'):
        die(1, f'request:{name} is in {status}: it was merged and does not run again; {after}')
    else:
        die(1, f'request:{name} is {status}, in the archive: it does not run; {after}')
    try:
        link.check(layout.rel(work_folder), f'{layout.doing_prefix()}/{name}.md', layout.rel(layout.works),
                   layout.doing_prefix())  # fmt: skip
    except common.Refused as error:
        die(1, str(error))
    return ('pending' if status == 'to-do' else 'doing'), name, scan


def require_start_source(layout, repo, src, base, kind):
    """Stops 1, before anything is created, unless the repo has the permanent branch a version start reads on its
    remote (with no remote, locally)."""
    url = common.out(src, 'remote', 'get-url', layout.remote, check=False)
    if url:
        done = common.git(src, 'ls-remote', layout.remote, f'refs/heads/{base}', check=False, timeout=120)
        if done.returncode != 0:
            die(1, f'could not read the remote of {repo}: a {kind} branch starts from the last version of {base} of '
                   f'the remote; nothing was created')  # fmt: skip
        if f'refs/heads/{base}' not in done.stdout.split():
            die(1, f'{repo} has no {base} on its remote: a {kind} branch starts from the last version of {base}; '
                   f'nothing was created')  # fmt: skip
    elif common.rev(src, f'refs/heads/{base}') is None:
        die(1, f'{repo} has no {base}: a {kind} branch starts from the last version of {base}; nothing was created')


def write_record(layout, clone, src, kind, base, session):
    """Writes the record of a clone anew (base, source, kind, the checks of what leaves, the scanner, the session
    when there is one), its hooks and the merge driver of the index."""
    fields = {'base': base, 'source': src, 'kind': kind, 'leave': list(leave.CHECKS),
              'scanner': layout.entry('_scan-secrets')}  # fmt: skip
    if session:
        fields['session'] = session
    record.write(clone, **fields)
    hooks.install(clone, layout.entry('hook'))
    life.configure_index_driver(clone, layout.scripts['index_driver'], layout.scripts['index'])


def reopen(layout, clone, src, repo, branch, kind, work, name):
    """Opens a clone that exists again: refused when it is another repo's or on another branch; else its record and
    hooks written anew (a clone of the old aiwp.* shape: its other local branches, each on the remote, deleted; the
    aiwp.* keys left in place) and its owner the session that opens it."""
    shown = f'{layout.rel(layout.works)}/{work}/{name}'
    rec = read_record(clone)
    source = (rec or {}).get('source') or old_key(clone, 'source')
    if source is None:
        url = common.out(clone, 'remote', 'get-url', layout.remote, check=False)
        expected = common.out(src, 'remote', 'get-url', layout.remote, check=False) or src
        source = src if url and url == expected else None
    if source is None or os.path.realpath(source) != src:
        die(1, f'{shown} exists and is not a clone of {repo}')
    current = (rec or {}).get('branch') or old_key(clone, 'branch')
    if current != branch:
        die(1, f'{shown} is open already on {current or "another branch"}, not {branch}: use another <work>')
    if rec is None:
        for other in common.out(clone, 'for-each-ref', '--format=%(refname:short)', 'refs/heads').splitlines():
            if other == branch:
                continue
            if common.out(clone, 'rev-list', other, '--not', f'--remotes={layout.remote}', check=False):
                die(1, f'{shown} holds the local branch {other} with commits not on the remote: push or delete it, '
                       f'then open again')  # fmt: skip
            common.git(clone, 'branch', '-q', '-D', other)
    base = (rec or {}).get('base') or old_key(clone, 'base')
    if not base:
        code, said, why = flow_out(layout, 'base', '--kind', kind, branch)
        if code != 0:
            die(1, why)
        base = said
    try:
        write_record(layout, clone, src, kind, base, session_id())
    except common.Refused as error:
        die(1, str(error))
    say(f'path: {shown} (already open)')


def note_output(script, args, cwd, timeout):
    """The stdout of bash script args (a note's script), or '' when it is missing, fails to start or times out; its
    exit code is not judged."""
    if not script or not os.path.isfile(script):
        return ''
    try:
        done = subprocess.run(['bash', script, *args], cwd=cwd, capture_output=True, text=True, timeout=timeout,
                              stdin=subprocess.DEVNULL, check=False)  # fmt: skip
    except (OSError, subprocess.SubprocessError):
        return ''
    return done.stdout


def state_note(layout, src):
    """The lines of the state of a repository of the projects folder before it is opened (the profile's
    project_state, --porcelain, its first line): a way down pending, no marker, an outdated marker, or the state.
    Never fails."""
    if not common.inside(src, layout.projects) or os.path.realpath(src) == os.path.realpath(layout.projects):
        return []
    rel = os.path.relpath(src, layout.projects)
    shown = layout.rel(src)
    text = note_output(layout.scripts['project_state'], ['--porcelain', '--', rel], layout.root, STATE_TIMEOUT)
    fields = (text.splitlines() or [''])[0].split('\t') + [''] * 13
    kind, state, marker, version, pending, down = fields[0], fields[3], fields[4], fields[5], fields[6], fields[11]
    if kind != 'project':
        return []
    ask = f'Ask the person for authorization to run /normalize-projects {rel}; the work goes on either way'
    lines = []
    if down == 'yes':
        lines.append(f'attention: {shown} has a way down pending: a fix merged on main or qa is not in the branch '
                     f'below it yet (/bugfix takes it down); nothing is blocked')  # fmt: skip
    said = {
        'none': f'attention: {shown} has no AI-WORKSPACE-PROJECT marker: not a workspace project yet. {ask}',
        'outdated': f'attention: {shown} is on workspace version {marker}, the workspace on {version}, with '
        f'migrations {pending.replace(",", ", ")} pending. {ask}',
        'current': f'state: {shown} is up to date (marker {marker})',
        'newer': f'state: {shown} has marker {marker}, newer than the workspace ({version})',
        'workspace': f"state: {shown} is the workspace's own repository",
    }.get(state)
    return lines + ([said] if said else [])


def tag_note(layout, src):
    """The attention lines of a repository of an own folder (a POC or tool of its own) before it is opened: each
    published version with no tag (the profile's custom_repos, check). Never fails."""
    if not any(common.inside(src, os.path.join(layout.root, own)) for own in layout.own):
        return []
    text = note_output(layout.scripts['custom_repos'], ['check', layout.rel(src)], layout.root, TAGS_TIMEOUT)
    prefix = 'missing tag: '
    return [f'attention: {line[len(prefix) :]}, a published version with no tag; the work goes on'
            for line in text.splitlines() if line.startswith(prefix)]  # fmt: skip


def start_line(layout, repo, branch, result, versioned):
    """The line saying where a new branch starts (from git-flow.py start), or None."""
    origin, base = result.get('from') or '', result.get('base')
    if origin == 'pre-adoption':
        if repo.split('/')[0] == layout.data_rel:
            return None
        return (f'attention: {repo} has no developer (the git flow is not adopted there yet): {branch} starts from '
                f'main, its base until then')  # fmt: skip
    if origin.startswith('tag='):
        return f'start: {branch} starts from the last version of {base}, {origin[4:]} ({result["start"][:7]})'
    if versioned:
        return f'start: {branch} starts from the tip of {base}, which has no version tag yet ({result["start"][:7]})'
    return None


def cmd_open(layout, args):
    """open <work> <repo>... [--branch <type>/<slug>] [--request <name>] [--resume]."""
    work, branch, request, resume, repos = None, None, None, False, []
    i = 0
    while i < len(args):
        word = args[i]
        if word == '--branch':
            if i + 1 >= len(args):
                die(2, '--branch needs a value')
            branch, i = args[i + 1], i + 1
        elif word == '--request':
            if i + 1 >= len(args) or not args[i + 1]:
                die(2, '--request needs a file')
            request, i = args[i + 1], i + 1
        elif word == '--resume':
            resume = True
        elif word.startswith('-'):
            die(2, f'unknown option: {word}')
        elif work is None:
            work = word
        else:
            repos.append(word)
        i += 1
    if not work or not WORK_RE.match(work):
        die(2, f'<work> must be <yyyy-mm-dd>-<kebab-slug>: {work or ""}')
    if not repos and layout.single:
        repos = [str(layout.single)]
    if not repos:
        die(2, 'open needs at least one <repo>')
    branch = branch or f'feat/{work[11:]}'
    code, branch_type, why = flow_out(layout, 'type', branch)
    if code != 0:
        die(2, f'--branch: {why}')
    code, _, why = flow_out(layout, 'check-create', '--by', 'open', branch)
    if code != 0:
        die(2, f'--branch: {why}')
    code, base, why = flow_out(layout, 'base', branch)
    if code != 0:
        die(1, f'the git flow gave no base for {branch}')
    versioned = branch_type in VERSIONED
    kinds = {}
    for repo in repos:
        code, kind, why = flow_out(layout, 'kind', repo)
        kinds[repo] = kind
        code, _, why = flow_out(layout, 'check-create', '--by', 'open', '--kind', kind, branch)
        if code != 0:
            die(1, f'{repo}: {why}; nothing was created')
    folder = os.path.join(layout.works, work)
    state = None
    if request:
        state = resolve_request(layout, request, folder)
    sources = [(repo, *source_of(layout, repo)) for repo in repos]
    if versioned:
        for repo, src, _, _ in sources:
            require_start_source(layout, repo, src, base, f'{branch.split("/")[0]}/')
    session = session_id()
    for repo, src, name, _ in sources:
        kind = kinds[repo]
        for line in state_note(layout, src) + tag_note(layout, src):
            say(line)
        clone = os.path.join(folder, name)
        last = os.path.join(folder, os.path.basename(src))
        if not os.path.exists(clone) and os.path.exists(last):
            old = (read_record(last) or {}).get('source') or old_key(last, 'source')
            if old and os.path.realpath(old) == src:
                clone, name = last, os.path.basename(src)
        if os.path.exists(clone):
            reopen(layout, clone, src, repo, branch, kind, work, name)
            continue
        url = common.out(src, 'remote', 'get-url', layout.remote, check=False)
        if not url:
            say(f'attention: {repo} has no remote; the branch is pushed to {layout.rel(src)} itself, not off the '
                f'machine')  # fmt: skip
            url = src
        held = common.git(src, 'ls-remote', url, f'refs/heads/{branch}', check=False, timeout=120)
        on_remote = held.returncode == 0 and bool(held.stdout.strip())
        if on_remote and not resume:
            die(1, f'{branch} already exists on the remote of {repo}: choose another --branch (or --resume to go on '
                   f'with it)')  # fmt: skip
        if resume and held.returncode == 0 and not on_remote:
            say(f'attention: {branch} is not on the remote of {repo}: it starts from {base}')
        try:
            result = life.open(
                src, url, branch, clone, kind=kind, git_flow=layout.scripts['git_flow'],
                hook_command=layout.entry('hook'), remote=layout.remote, session=session, resume=on_remote,
                scanner=layout.entry('_scan-secrets'), env_files_from=src,
                index_driver=(layout.scripts['index_driver'], layout.scripts['index']), local_start=not versioned,
            )  # fmt: skip
        except (common.Refused, common.Usage) as error:
            die(1, f'{repo}: {error}')
        record.write(clone, source=src)
        line = start_line(layout, repo, branch, result, versioned)
        if line:
            say(line)
        for line in result['lines']:
            say(line)
        say(f'path: {layout.rel(clone)}')
    if not request:
        return 0
    _, name, scan = state
    own = []
    if state[0] == 'doing':
        push_data(layout)
    else:
        after = (f'the clones stay open: run the same open again, or close them with {layout.command} close {work} '
                 f'--discard')  # fmt: skip
        require_index(layout)
        if scan != '-':
            commit_pending(layout, own, name, scan, f'written by hand, committed as it was by open --request for '
                           f'{layout.rel(folder)}', after)  # fmt: skip
        body = f'- in progress: {layout.rel(folder)}, branch {branch}, repos {" ".join(repos)}'
        move_request(layout, own, name, 'to-do', 'doing', f'chore(requests): start {name}', body, after)
        push_data(layout, own)
    rel = f'{layout.doing_prefix()}/{name}.md'
    link.record(folder, rel)
    say(f'request: {rel} (in progress in {layout.rel(folder)})')
    return 0


# run, status, push


def cmd_run(layout, args):
    """run <work>/<clone> [--level <n>] [--class <class>] -- <command>..."""
    usage = 'usage: run <work>/<clone> [--level 1|2|3|4|production] [--class <class>] -- <command>...'
    if not args:
        die(2, usage)
    target, rest = args[0], args[1:]
    level = klass = None
    while rest and rest[0] != '--':
        if rest[0] in ('--level', '--class') and len(rest) >= 2:
            if rest[0] == '--level':
                level = rest[1]
            else:
                klass = rest[1]
            rest = rest[2:]
        else:
            die(2, usage)
    if len(rest) < 2:
        die(2, usage)
    argv = rest[1:]
    clone = clone_path(layout, target)
    sys.stdout.flush()
    try:
        return run.run(
            clone, argv, session_id(), branch_paths(layout), layout.root, layout.scripts['run_record'],
            layout.scripts['git_flow'], layout.scripts['guard_bash'], level=level, klass=klass,
            index_py=layout.scripts['index'], index_driver_lib=layout.scripts['index_driver'],
        )  # fmt: skip
    except run.Asked as error:
        tell(str(error))
        return 1
    except common.Refused as error:
        tell(str(error))
        return 1


def clone_line(layout, clone):
    """The status line of one clone."""
    rec = read_record(clone)
    if rec is None:
        return f'{layout.rel(clone)}  branch=? base=? ahead=? not-pushed=? uncommitted=? owner=none'
    state = life.status(clone, layout.remote)
    ahead = '?' if state['ahead'] is None else state['ahead']
    owner = rec.get('session') or 'none'
    return (f'{layout.rel(clone)}  branch={state["branch"]} base={state["base"] or "?"} ahead={ahead} '
            f'not-pushed={state["not_pushed"]} uncommitted={state["uncommitted"]} owner={owner}')  # fmt: skip


def cmd_status(layout, args):
    """status [<work>]."""
    if len(args) > 1:
        die(2, 'usage: status [<work>]')
    folders = [os.path.join(layout.works, args[0])] if args else work_folders(layout)
    found, seen = False, {}
    for folder in folders:
        if not os.path.isdir(folder):
            continue
        rel = recorded_request(layout, folder)
        if rel:
            missing = '' if os.path.isfile(os.path.join(layout.root, rel)) else ' (missing)'
            say(f'{layout.rel(folder)}  request={rel}{missing}')
        for clone in clones_of(folder):
            found = True
            say(clone_line(layout, clone))
            lines = copies_status(layout, clone, seen)
            if layout.playgrounds:
                place = os.path.join(layout.playgrounds, os.path.basename(folder), os.path.basename(clone))
                lines += playground_status(layout, place, '  ')
            for line in lines:
                say(line)
    if not found:
        say(f'no clone under {layout.rel(layout.works)}/{args[0] if args else ""}')
    if args:
        return 0
    final = os.path.join(layout.playgrounds, 'final') if layout.playgrounds else None
    for name in sorted(os.listdir(final)) if final and os.path.isdir(final) else []:
        if os.path.isdir(os.path.join(final, name)):
            for line in playground_status(layout, os.path.join(final, name), ''):
                say(line)
    for rel in link.stale(layout.works, os.path.join(layout.data_root, 'requests', 'doing'), layout.doing_prefix()):
        say(f'stale: {rel} (no open work records it: {layout.run_command} {os.path.basename(rel)} resumes it or '
            f'starts over)')  # fmt: skip
    return 0


# The Docker copies and the playgrounds of a work: their scripts (agent-copy.py, playground.py) do the work and hold
# the safety; here only the glue that names what to give them.


def copy_override(clone):
    """The override file of a clone's Docker copy: agent-<clone>.compose.yaml beside it, in its work folder."""
    return os.path.join(os.path.dirname(clone), f'agent-{os.path.basename(clone)}.compose.yaml')


def override_group(file):
    """The copy group an override file records (its first line name: "agent_..."), or None."""
    try:
        with open(file, encoding='utf-8') as handle:
            for line in handle:
                found = OVERRIDE_GROUP.match(line.rstrip('\n'))
                if found:
                    return found.group(1)
    except OSError:
        return None
    return None


def docker_found():
    """Whether a docker command is on PATH."""
    return shutil.which('docker') is not None


def script_run(layout, key, args, capture=True):
    """Runs the profile's Python script of key (python3 -I) with args from the root; returns (exit code, stdout).
    Not captured: its output goes to this process's stdout, its stderr with it."""
    sys.stdout.flush()
    command = [sys.executable, '-I', layout.scripts[key], *args]
    if capture:
        done = subprocess.run(command, cwd=layout.root, capture_output=True, text=True, stdin=subprocess.DEVNULL,
                              check=False)  # fmt: skip
        return done.returncode, done.stdout
    done = subprocess.run(command, cwd=layout.root, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, check=False)
    return done.returncode, ''


def copies_status(layout, clone, seen):
    """The "copy:" lines of a clone (agent-copy.py list of its groups: under it, and its override file's). Docker not
    reachable: "Docker: not reachable", once per run (seen['down'] records it)."""
    if not layout.scripts['agent_copy'] or seen.get('down'):
        return []
    args = ['list', '--under', clone]
    group = override_group(copy_override(clone))
    if group:
        args += ['--group', group]
    code, out = script_run(layout, 'agent_copy', args) if docker_found() else (DOCKER_DOWN, '')
    if code == DOCKER_DOWN:
        seen['down'] = True
        return ['Docker: not reachable']
    if code != 0:
        return ['  copy: the groups could not be listed']
    lines = []
    for line in out.splitlines():
        group, state, ports = (line.split('\t', 2) + ['', ''])[:3]
        if group:
            lines.append(f'  copy: {group} {state} ports={ports}')
    return lines


def playground_status(layout, folder, indent):
    """The "playground:" line of a playground folder (playground.py status) after indent, when the folder has one."""
    if not layout.scripts['playground'] or not os.path.isfile(os.path.join(folder, 'playground.json')):
        return []
    code, out = script_run(layout, 'playground', ['status', '--root', layout.root, '--folder', folder])
    line = out.rstrip('\n') if code == 0 else f'playground: {layout.rel(folder)}: its state cannot be read'
    return [f'{indent}{line}']


def destroy_copies(layout, clones):
    """Destroys the copy groups of the clones (each override file's group and --under the clone) through agent-copy.py
    destroy, which touches only agent_ groups by their compose project label. Returns False when one could not be
    destroyed or Docker is not reachable."""
    if not layout.scripts['agent_copy']:
        return True
    args = []
    for clone in clones:
        group = override_group(copy_override(clone))
        args += [group] if group else []
        args += ['--under', clone]
    if not args:
        return True
    if not docker_found():
        say('Docker: not reachable: no copy destroyed')
        return False
    return script_run(layout, 'agent_copy', ['destroy', *args], capture=False)[0] == 0


def destroy_playgrounds(layout, work):
    """Stops and deletes the playgrounds of a work (<playgrounds>/<work>/<clone>/, playground.py stop --delete), then
    its folder when empty. Returns False when one could not be stopped or deleted."""
    if not layout.scripts['playground'] or not layout.playgrounds:
        return True
    base = os.path.join(layout.playgrounds, work)
    if not os.path.isdir(base):
        return True
    done = True
    for name in sorted(os.listdir(base)):
        folder = os.path.join(base, name)
        if os.path.isdir(folder):
            args = ['stop', '--root', layout.root, '--folder', folder, '--delete']
            done = script_run(layout, 'playground', args, capture=False)[0] == 0 and done
    try:
        os.rmdir(base)
    except OSError:
        pass
    return done


def cmd_push(layout, args):
    """push <work>/<clone>."""
    if len(args) != 1:
        die(2, 'usage: push <work>/<clone>')
    clone = clone_path(layout, args[0])
    try:
        sha = push.push(clone, layout.remote, layout.scripts['git_flow'])
    except common.Refused as error:
        tell(f'{layout.name}: {error}')
        return 1
    say(f'{layout.name}: pushed {record.branch_of(clone)} {common.out(clone, "rev-parse", "--short", sha)}')
    return 0


# close


def cmd_close(layout, args):
    """close <work> [--discard [--start-over]]."""
    usage = 'usage: close <work> [--discard [--start-over]]'
    work, discard, over = None, False, False
    for word in args:
        if word == '--discard':
            discard = True
        elif word == '--start-over':
            over = True
        elif work is None and not word.startswith('-'):
            work = word
        else:
            die(2, usage)
    if not work or not WORK_RE.match(work):
        die(2, usage)
    if over and not discard:
        die(2, '--start-over goes with --discard: close <work> --discard --start-over')
    folder = os.path.join(layout.works, work)
    shown = layout.rel(folder)
    if not os.path.isdir(folder):
        die(1, f'not found: {shown}')
    problems = []
    for entry in sorted(os.listdir(folder)):
        if any(fnmatch.fnmatchcase(entry, pattern) for pattern in layout.work_files):
            continue
        path = os.path.join(folder, entry)
        if not os.path.isdir(os.path.join(path, '.git')) or read_record(path) is None:
            problems.append(f'  {entry}: not a clone made by open')
            continue
        src = read_record(path).get('source') or old_key(path, 'source') or ''
        base_in = (src if src and os.path.isdir(src) else '', layout.rel(src) if src else '')
        problems += [f'  {entry}: {reason}' for reason in life.close(path, layout.remote, base_in=base_in)['lose']]
    if problems and not discard:
        tell(f'refused: closing {shown} would lose:\n' + '\n'.join(problems))
        tell('run the gate, push, or close with --discard to delete it anyway (remote branches stay)')
        return 1
    rel = recorded_request(layout, folder)
    name = os.path.basename(rel)[:-3] if rel else None
    lab = layout.label()
    if rel and discard:
        if os.path.isfile(os.path.join(layout.root, rel)):
            require_committed(layout, f'requests/doing/{name}.md')
            if not over:
                require_index(layout)
                if os.path.exists(os.path.join(layout.data_root, 'requests', 'to-do', f'{name}.md')):
                    die(1, f'refused: {lab}requests/to-do/{name}.md exists, so {rel} cannot go back there: rename one '
                           f'of them in {lab} first; nothing was deleted')  # fmt: skip
                status, _ = request_entry(layout, name, 'nothing was deleted')
                if status != 'doing':
                    die(1, f'refused: request:{name} is {status} in the index of {lab}, not doing, so it cannot go '
                           f'back to to-do: {layout.command} index check; nothing was deleted')  # fmt: skip
                require_clean(layout, 'requests/index.json')
        else:
            say(f'attention: {rel} is not in doing/ (moved or deleted): no request to move')
            rel = None
    clones = clones_of(folder)
    if over:
        failed = False
        for clone in clones:
            try:
                say(life.start_over(clone, layout.remote, layout.scripts['git_flow']))
            except common.Refused as error:
                tell(f'refused: {os.path.basename(clone)}: {error}')
                failed = True
        if failed:
            die(1, f'refused: a remote work branch of {shown} stays (above); the folder is kept')
    if clones and not destroy_copies(layout, clones):
        say(f'attention: a copy group of {shown} was not destroyed (above); the folder goes anyway')
    if not destroy_playgrounds(layout, work):
        say(f'attention: a playground of {layout.rel(os.path.join(layout.playgrounds, work))} was not destroyed '
            f'(above); the folder goes anyway')  # fmt: skip
    if not life.remove_folder(folder):
        die(1, f'{shown} could not be deleted in full')
    say(f'closed: {shown}')
    if not rel:
        return 0
    if not discard:
        if os.path.isfile(os.path.join(layout.root, rel)):
            say(f'attention: {rel} is still in doing/: /merge moves it to dev/ ({layout.command} merged); status lists '
                f'it as stale until then')  # fmt: skip
        return 0
    own = []
    if over:
        file = os.path.join(layout.root, rel)
        with open(file, encoding='utf-8') as handle:
            lines = handle.read().splitlines()
        stopped = max([i for i, line in enumerate(lines) if line.startswith('## Stopped')], default=-1)
        marked = max([i for i, line in enumerate(lines) if re.fullmatch(r'Discarded on [0-9-]+: started over\.', line)],
                     default=-1)  # fmt: skip
        if stopped > marked:
            today = subprocess.run(['date', '+%Y-%m-%d'], capture_output=True, text=True, check=False).stdout.strip()
            with open(file, 'a', encoding='utf-8') as handle:
                handle.write(f'\nDiscarded on {today}: started over.\n')
            title = f'chore(requests): start over {name}'
            message = f'{title}\n\n- {shown} discarded with its remote work branches; the request stays in doing/'
            message += f'\n\n{transition.MARKER}' if agent() else ''
            path = dpath(layout, f'requests/doing/{name}.md')
            if common.git(layout.data_repo, 'commit', '-q', '-m', message, '--', path, check=False).returncode != 0:
                die(1, f'the commit of {rel} failed: commit it by path in {lab}')
            own.append(common.out(layout.data_repo, 'rev-parse', 'HEAD'))
            say(f'committed in {lab}: {common.out(layout.data_repo, "rev-parse", "--short", "HEAD")} {title}')
            push_data(layout, own)
        say(f'request: {rel} stays in doing/: open the new clone with the same --branch and --request {name}')
        return 0
    after = (f'the work folder is deleted and the request stays in doing/: put it back with {layout.command} index '
             f'move {name} to-do, then commit requests/index.json and both paths of its file by path in '
             f'{lab}')  # fmt: skip
    move_request(layout, own, name, 'doing', 'to-do', f'chore(requests): put back {name}',
                 f'- {shown} discarded: the request is pending again', after)  # fmt: skip
    push_data(layout, own)
    say(f'request: {lab}requests/to-do/{name}.md (pending again)')
    return 0


# merged


def cmd_merged(layout, args):
    """merged <work>/<clone> [--request <name>]."""
    usage = 'usage: merged <work>/<clone> [--request <name>]'
    target, spec = None, None
    i = 0
    while i < len(args):
        if args[i] == '--request':
            if i + 1 >= len(args) or not args[i + 1]:
                die(2, '--request needs a name')
            spec, i = args[i + 1], i + 1
        elif args[i].startswith('-') or target is not None:
            die(2, usage)
        else:
            target = args[i]
        i += 1
    if not target:
        die(2, usage)
    clone = clone_path(layout, target)
    folder = os.path.dirname(clone)
    work, cname = os.path.basename(folder), os.path.basename(clone)
    after = 'nothing was changed'
    lab = layout.label()
    rec = read_record(clone)
    if rec is None or not rec.get('source'):
        die(1, f'not a clone made by open: {work}/{cname}')
    src, base, branch = rec['source'], rec['base'], rec['branch']
    if not base:
        die(1, f'the clone records no base: {work}/{cname}')
    code, kind, _ = flow_out(layout, 'type', branch)
    if code == 0 and kind in FIX_KINDS:
        die(1, f'refused: {branch} is a fix of {base} or its way down: /bugfix records its request, never merged; '
               f'{after}')  # fmt: skip
    gate = layout.gate_record.replace('{clone}', cname)
    if not os.path.isfile(os.path.join(folder, gate)):
        gate += '.merged'
    if not os.path.isfile(os.path.join(folder, gate)):
        die(1, f'phase 1 of the gate has not passed for {work}/{cname} (no {layout.rel(folder)}/'
               f'{layout.gate_record.replace("{clone}", cname)}): nothing to record; {after}')  # fmt: skip
    with open(os.path.join(folder, gate), encoding='utf-8') as handle:
        sha = (handle.readline().split() or [''])[0]
    if not re.fullmatch(r'[0-9a-f]{40}', sha):
        die(1, f'{layout.rel(folder)}/{gate} records no sha; {after}')
    if not (common.is_ancestor(src, sha, f'refs/heads/{base}')
            or common.is_ancestor(src, sha, f'refs/remotes/{layout.remote}/{base}')):  # fmt: skip
        die(1, f'{base} of {layout.rel(src)} does not hold {sha} yet: run phase 2 first; {after}')
    projects = common.physical(layout.projects)
    repo = os.path.relpath(src, projects) if projects and common.inside(src, projects) else layout.rel(src)
    if spec:
        spec = spec.removeprefix('request:').removesuffix('.md')
    else:
        rel = recorded_request(layout, folder)
        if not rel:
            die(2, f'{layout.rel(folder)} records no request: give --request <name> (a request of to-do that never '
                   f'went through doing)')  # fmt: skip
        spec = os.path.basename(rel)[:-3]
    if not NAME_RE.match(spec):
        die(2, f'--request names one request of the index of {lab}: {spec}')
    require_index(layout)
    status, _ = request_entry(layout, spec, after)
    if status not in ('to-do', 'doing', 'dev'):
        die(1, f'refused: request:{spec} is {status}: merged records a request in to-do, doing or dev; {after}')
    source = f'requests/{status}/{spec}.md'
    if not os.path.isfile(os.path.join(layout.data_root, source)):
        die(1, f'{lab}{source} not found: {layout.command} index check; {after}')
    own = []
    known = common.git(layout.data_repo, 'cat-file', '-e', f'HEAD:{dpath(layout, source)}', check=False)
    if status == 'to-do' and known.returncode != 0:
        scan = pending_request(layout, spec, after)
        if scan != '-':
            commit_pending(layout, own, spec, scan, f'written by /merge for {layout.rel(clone)}', after)
    require_clean(layout, 'requests/index.json')
    if not tracked(layout, source):
        die(1, f'{lab}{source} is not committed in {lab}: commit it by path first; {after}')
    edited = not clean_file(layout, source)
    if edited:
        code, why = scan_files(layout, [source])
        if code == 1:
            die(1, f'{lab}{source} holds a secret (the scan above): take it out of the file, then run merged again; '
                   f'{after}')  # fmt: skip
        if code != 0:
            die(1, f'the secret scan of {lab}{source} did not run ({why}): its Execution block is committed only after '
                   f'the scan passes. Start Docker and run merged again; {after}')  # fmt: skip
    shown = index(layout, 'show', f'request:{spec}', '--json')
    try:
        item = json.loads(shown.stdout)['item']
    except (ValueError, KeyError, TypeError):
        die(1, f'the repos of request:{spec} could not be read; {after}')
    repos = [r for r in item.get('repos') or [] if isinstance(r, dict) and r.get('name') != repo]
    repos = json.dumps(sorted(repos + [{'name': repo, 'sha': sha}], key=lambda r: r['name']), separators=(',', ':'))
    paths = ['requests/index.json', f'requests/to-do/{spec}.md', f'requests/doing/{spec}.md', f'requests/dev/{spec}.md']
    title = f'chore(requests): merged {spec} into {base}'
    body = f'- {repo} at {sha[:12]}, the commit phase 1 judged'
    if edited:
        body += '\n- the Execution block of the merge'

    def operation(move):
        """index move <name> dev (unless in dev), then index set <name> repos=."""
        move.items = [f'request:{spec}']
        if status != 'dev':
            done = index(layout, 'move', f'request:{spec}', 'dev')
            if done.returncode != 0:
                said = (done.stdout + done.stderr).strip().removeprefix('refused: ')
                raise IndexRefused(f'index move {spec} dev refused: {said}', done.returncode)
        done = index(layout, 'set', f'request:{spec}', f'repos={repos}')
        if done.returncode != 0:
            said = (done.stdout + done.stderr).strip().removeprefix('refused: ')
            raise IndexRefused(f'index set {spec} repos= refused: {said}', done.returncode)
        move.shape = [f'request:{spec}', '--to', 'dev', '--set', 'repos', '--edited']
        move.nothing = not porcelain(layout, *paths, untracked=True)

    try:
        made = transition_commit(layout, own, title, body, operation, edited=[dpath(layout, source)])
    except common.Refused as error:
        tell(str(error))
        tell(f'nothing committed or pushed: the move written on disk was put back, {lab} is as it was')
        die(1, f'the commit of request:{spec} into dev was refused (above)')
    if made is None:
        say(f'already: request:{spec} is in dev with {repo} at {sha[:12]}: nothing to commit')
        push_data(layout, own)
        return 0
    push_data(layout, own)
    say(f'request: {lab}requests/dev/{spec}.md (dev; {repo} at {sha[:12]})')
    return 0


# index, drop, archive


def works_json(layout):
    """The open works as index status --works takes them (with the session names of session-rename.py works)."""
    works = []
    for folder in work_folders(layout):
        rel = recorded_request(layout, folder)
        if rel:
            works.append({'work': os.path.basename(folder), 'request': rel,
                          'clones': [os.path.basename(c) for c in clones_of(folder)]})  # fmt: skip
    text = json.dumps(works)
    done = subprocess.run(
        [sys.executable, '-I', '-B', layout.scripts['session_rename'], 'works', text],
        capture_output=True, text=True, check=False,
    )  # fmt: skip
    return done.stdout.strip() if done.returncode == 0 and done.stdout.strip() else text


def settings_language(layout):
    """The Claude Code setting "language" of the workspace's settings file, '' when it has none."""
    try:
        with open(layout.settings, encoding='utf-8') as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return ''
    value = data.get('language') if isinstance(data, dict) else None
    return value.strip() if isinstance(value, str) else ''


def step_record(layout, args):
    """index set <name> --step <id> <field>=<value>...: committed at once from HEAD (index_head_set) and pushed."""
    name = step = ''
    i = 1
    while i < len(args):
        word = args[i]
        if word == '--step':
            step = args[i + 1] if i + 1 < len(args) else ''
            i += 1
        elif word.startswith('--step='):
            step = word[len('--step=') :]
        elif not word.startswith('-') and '=' not in word and not name:
            name = word.removeprefix('request:')
        i += 1
    if not NAME_RE.match(name) or not NAME_RE.match(step):
        die(2, 'usage: index set <name> --step <id> <field>=<value>... (status=, effort=)')
    if common.rev(layout.data_repo, 'HEAD') is None:
        return index_exec(layout, args)
    require_index(layout)
    title = f'chore(requests): step {step} of {name}'
    message = title + '\n' + ''.join(f'\n- {word}' for word in args[1:] if '=' in word and not word.startswith('-'))
    message += f'\n\n{transition.MARKER}' if agent() else ''
    code, out = driver(layout, 'index_head_set', layout.data_repo, layout.scripts['index'], layout.data_root, message,
                       f'request:{name} --step {step}', '--', *args)  # fmt: skip
    commit = ''
    for line in out.splitlines():
        if line.startswith('commit: '):
            commit = line[len('commit: ') :]
        elif line:
            say(line)
    if code == 3:
        return 0
    if code == 2:
        return 2
    if code != 0:
        die(1, f'the step record of request:{name} was not committed (above): nothing changed in {layout.label()}')
    say(f'committed in {layout.label()}: {common.out(layout.data_repo, "rev-parse", "--short", commit)} {title}')
    push_data(layout, [commit])
    return 0


def index_exec(layout, args):
    """Runs index.py on the data root with the arguments as they are; its exit code."""
    sys.stdout.flush()
    return subprocess.run(
        [sys.executable, '-I', '-B', layout.scripts['index'], '--root', layout.data_root, *args], check=False
    ).returncode


def cmd_index(layout, args):
    """index <command> [args]."""
    if args and args[0] == 'status':
        extra = list(args[1:])
        if not any(word == '--language' or word.startswith('--language=') for word in extra):
            language = settings_language(layout)
            extra = (['--language', language] if language else []) + extra
        sys.stdout.flush()
        return subprocess.run(
            [sys.executable, '-I', '-B', layout.scripts['index'], '--root', layout.data_root, '--run-command',
             layout.run_command, '--plan-command', layout.plan_command, '--works-source', layout.works_source,
             'status', '--works', works_json(layout), *extra],
            check=False,
        ).returncode  # fmt: skip
    if args and args[0] == 'set' and any(word == '--step' or word.startswith('--step=') for word in args):
        return step_record(layout, args)
    return index_exec(layout, args)


def archive_readme(layout):
    """Writes <data root>/archive/README.md when missing; returns its path relative to the data root, or None."""
    path = os.path.join(layout.data_root, 'archive', 'README.md')
    if os.path.exists(path):
        return None
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as handle:
        handle.write(ARCHIVE_README)
    return 'archive/README.md'


def refused_code(error):
    """The exit code of a refused transition: index.py's own when an operation's index command refused, else 1."""
    cause = error.__cause__
    return cause.code if isinstance(cause, IndexRefused) else 1


def cmd_drop(layout, args):
    """drop <name> [--reason <text>] [--by <name>]."""
    usage = 'usage: drop <name> [--reason <text>] [--by <name>]'
    spec, reason, by = None, None, None
    i = 0
    while i < len(args):
        word = args[i]
        if word in ('--reason', '--by'):
            if i + 1 >= len(args):
                die(2, f'{word} needs a {"text" if word == "--reason" else "name"}')
            if word == '--reason':
                reason = args[i + 1]
            else:
                by = args[i + 1]
            i += 1
        elif word.startswith('-') or spec is not None:
            die(2, usage)
        else:
            spec = word
        i += 1
    if not spec:
        die(2, usage)
    require_clean(layout, 'requests/index.json', 'plans/index.json', 'archive/index.json')
    done = index(layout, 'show', spec, '--json')
    if done.returncode not in (0, 1):
        die(2, (done.stdout + done.stderr).strip().removeprefix('error: '))
    try:
        item = json.loads(done.stdout)['item']
        kind, name, status, path = item['kind'], item['name'], item['status'], item['path']
    except (ValueError, KeyError, TypeError):
        die(1, f'the index could not be read: {layout.command} index check')
    if kind == 'request':
        works = link.recording(layout.works, f'{layout.doing_prefix()}/{name}.md')
        if works:
            die(1, f'refused: request:{name} is in progress in {layout.rel(layout.works)}/{" ".join(works)} (its clone '
                   f'is open): a drop never deletes the work of another session; close it first ({layout.command} '
                   f'close {works[0]} --discard), then drop; nothing was changed')  # fmt: skip
    if kind == 'request' and status == 'doing':
        die(1, f'refused: request:{name} is in doing: only a request in to-do drops ({layout.run_command} {name} '
               f'resumes it or starts it over); nothing was changed')  # fmt: skip
    if kind == 'request' and status in ('dev', 'qa', 'main'):
        die(1, f'refused: request:{name} is in {status}: its code already entered {status}; nothing was changed')
    if kind == 'plan' and status == 'promoted':
        die(1, f'refused: plan:{name} is promoted (its request carries it): it goes to the archive by /archive; '
               f'nothing was changed')  # fmt: skip
    scope = 'requests' if kind == 'request' else 'plans'
    source = path.removeprefix(layout.label())
    if status != 'dropped':
        require_clean(layout, source)
    own = []
    lab = layout.label()

    def drop(move):
        """index drop <kind>:<name>."""
        move.items = [f'{kind}:{name}']
        found = index(layout, 'drop', f'{kind}:{name}')
        if found.stdout.strip():
            say(found.stdout.strip())
        if found.returncode != 0:
            raise IndexRefused(found.stderr.strip(), found.returncode)
        move.shape = [f'{kind}:{name}', '--to', 'dropped']
        move.nothing = found.stdout.startswith('already:')

    def details(move):
        """index set <kind>:<name> reason= by=, and the archive's README when missing."""
        move.items = [f'{kind}:{name}']
        fields = ([f'reason={json.dumps(reason)}'] if reason is not None else []) + (
            [f'by={by}'] if by is not None else []
        )
        if fields:
            found = index(layout, 'set', f'{kind}:{name}', *fields)
            if found.stdout.strip():
                say(found.stdout.strip())
            if found.returncode != 0:
                raise IndexRefused(found.stderr.strip(), found.returncode)
        readme = archive_readme(layout)
        lines = ([f'- reason: {reason}'] if reason is not None else []) + (
            [f'- by: {by}, the references to it moved there'] if by is not None else []
        ) + (['- the README of the archive'] if readme else [])  # fmt: skip
        move.body = '\n'.join(lines)
        move.shape = [f'{kind}:{name}', '--to', 'dropped', '--set', 'reason,by'] + (['--readme'] if readme else [])
        move.nothing = not porcelain(layout, 'archive', 'requests/index.json', 'plans/index.json', untracked=True)

    try:
        transition_commit(layout, own, f'chore({scope}): drop {name}', f'- {lab}{source} -> {lab}archive/dropped/'
                          f'{name}.md', drop)  # fmt: skip
        transition_commit(layout, own, f'chore({scope}): record the drop of {name}', '', details)
    except common.Refused as error:
        tell(str(error))
        return refused_code(error)
    push_data(layout, own)
    return 0


def cmd_archive(layout, args):
    """archive [--plans|--requests] [--days <n>]."""
    require_clean(layout, 'requests/index.json', 'plans/index.json', 'archive/index.json', 'requests/main',
                  'plans/promoted', 'archive')  # fmt: skip
    own = []

    def operation(move):
        """index archive <args>; the items and the title from what it archived."""
        done = index(layout, 'archive', *args)
        if done.returncode != 0:
            raise IndexRefused((done.stdout + done.stderr).strip(), done.returncode)
        out = done.stdout.strip()
        if out == 'nothing to archive':
            say('nothing to archive: nothing committed')
            move.nothing = True
            return
        say(out)
        counts, body = {'request': 0, 'plan': 0}, []
        for line in out.splitlines():
            parts = line.split()
            if len(parts) >= 3 and parts[0] == 'archived:':
                kind = parts[1].split(':')[0]
                counts[kind] = counts.get(kind, 0) + 1
                move.items.append(parts[1])
                body.append(f'- {parts[1]} -> {parts[2]}')
        readme = archive_readme(layout)
        if readme:
            body.append('- the README of the archive')
        move.title = f'chore(archive): archive {counts["request"]} requests and {counts["plan"]} plans'
        move.body = '\n'.join(body)
        move.shape = [*move.items, '--to', 'archived'] + (['--readme'] if readme else [])

    try:
        transition_commit(layout, own, 'chore(archive): archive', '', operation)
    except common.Refused as error:
        tell(str(error))
        return refused_code(error)
    push_data(layout, own)
    return 0


# hook, the scanner, the Stop check


def cmd_hook(layout, args):
    """hook <name> <path> [git arguments]: what a clone's hooks exec."""
    if len(args) < 2 or args[0] not in hooks.HOOKS:
        die(2, f'usage: hook <{"|".join(hooks.HOOKS)}> <path> [git arguments]')
    name, path, rest = args[0], args[1], args[2:]
    if os.path.isdir(layout.hooks_cwd):
        os.chdir(layout.hooks_cwd)
    git_flow = layout.scripts['git_flow']
    try:
        if name == 'pre-commit':
            hooks.pre_commit(path, git_flow, locks(layout))
        elif name == 'pre-push':
            remote = rest[0] if rest else layout.remote
            hooks.pre_push(path, remote, sys.stdin.read().splitlines(), git_flow, locks(layout))
        else:
            said = hooks.post(path, layout.remote, git_flow, rest[0] if name == 'post-rewrite' and rest else None)
            if said:
                (say if said.startswith('pushed ') else tell)(f'{layout.name}: {said}')
    except common.Refused as error:
        tell(f'{layout.name}: refused: {str(error).removeprefix("refused: ")}')
        return 1
    return 0


def cmd_scan(layout, args):
    """_scan-secrets <path> <range>: the secret scan of what leaves (gitleaks as the product runs it; AIWP_SECRETS_CMD
    in tests). Exit 0 none, 1 a secret, 2 the scan did not run."""
    if len(args) != 2:
        die(2, 'usage: _scan-secrets <path> <range>')
    path, revs = args
    replaced = os.environ.get('AIWP_SECRETS_CMD')
    if replaced:
        return subprocess.run([replaced, path, revs], stdin=subprocess.DEVNULL, check=False).returncode
    docker = shutil.which('docker')
    if not docker:
        tell(f'{layout.name}: docker not found: the secret scan cannot run')
        return 2
    real = common.physical(path)
    if real is None or not common.inside(real, layout.root):
        tell(f'{layout.name}: {path} is outside the workspace: the secret scan cannot see it')
        return 2
    config = '/work/' + layout.rel(layout.scripts['gitleaks_config'])
    command = [docker, 'compose', '--progress', 'quiet', '-f', layout.scripts['compose'], 'run', '--rm', '-T',
               'gitleaks', 'git', f'/work/{layout.rel(real)}', f'--log-opts={revs}', '--no-banner', '--redact', '-v',
               '--config', config]  # fmt: skip
    try:
        done = subprocess.run(command, env=dict(os.environ, WORKSPACE_DIR=layout.root), stdin=subprocess.DEVNULL,
                              timeout=300, check=False)  # fmt: skip
    except subprocess.TimeoutExpired:
        return 2
    return done.returncode


def cmd_stop_check(layout):
    """_stop-check: the Claude Code Stop hook (its JSON on stdin)."""
    try:
        data = json.loads(sys.stdin.read() or '{}')
    except ValueError:
        data = {}
    data = data if isinstance(data, dict) else {}
    if data.get('stop_hook_active'):
        return 0
    sid = str(data.get('session_id') or '')
    session = sid if SESSION_RE.match(sid) else None
    own, orphan = [], []
    for clone in branch_paths(layout):
        rec = read_record(clone)
        if rec is None or not life.off_remote(clone, layout.remote):
            continue
        shown = os.path.relpath(clone, layout.works)
        if not rec.get('session'):
            orphan.append(shown)
        elif session and rec['session'] == session:
            own.append(shown)
    works = layout.rel(layout.works)
    if own:
        say(json.dumps({'decision': 'block', 'reason': (
            f'Commits not on the remote in {works}: {" ".join(own)}. Run {layout.command} push <work>/<clone> for '
            f'each; if the push cannot run, tell the human why and stop.')}))  # fmt: skip
    elif orphan:
        say(json.dumps({'systemMessage': (
            f'warning: commits not on the remote in {works} with no owning session: {" ".join(orphan)}. The session '
            f'that works there pushes them ({layout.command} push <work>/<clone>); opening the clone again makes a '
            f'session its owner.')}))  # fmt: skip
    return 0


COMMANDS = {
    'open': cmd_open,
    'run': cmd_run,
    'status': cmd_status,
    'push': cmd_push,
    'close': cmd_close,
    'merged': cmd_merged,
    'index': cmd_index,
    'drop': cmd_drop,
    'archive': cmd_archive,
    'hook': cmd_hook,
    '_scan-secrets': cmd_scan,
}
OUT = ('up', 'down', 'deploy', 'rollback', 'playground', 'custom-main', 'gate', 'apply', 'developer', 'checkpoint',
       'bring', 'bring-branch', 'promote', 'bugfix', 'qa')  # fmt: skip


def main(argv=None):
    """Parses --root, --profile and the command, and runs it; returns the exit code."""
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ('--help', '-h', 'help'):
        (print if argv else tell)(USAGE.rstrip())
        return 0 if argv else 2
    root = profile = None
    while argv and argv[0] in ('--root', '--profile'):
        if len(argv) < 2:
            tell(f'error: {argv[0]} needs a value')
            return 2
        if argv[0] == '--root':
            root = argv[1]
        else:
            profile = argv[1]
        argv = argv[2:]
    if argv and argv[0] in ('--help', '-h', 'help'):
        print(USAGE.rstrip())
        return 0
    if root is None or profile is None:
        tell('error: --root <folder> and --profile <file> are required, before the command')
        return 2
    if not argv:
        tell(USAGE.rstrip())
        return 2
    command, args = argv[0], argv[1:]
    try:
        layout = Layout(root, profile)
        if command == '_stop-check':
            return cmd_stop_check(layout)
        if command in OUT:
            tell(f'error: {command} is not a command of work-branch.py: bash scripts/aiwp-cmds.sh {command}')
            return 2
        if command not in COMMANDS:
            tell(f'error: unknown command: {command}')
            tell(USAGE.rstrip())
            return 2
        return COMMANDS[command](layout, args)
    except Stop as stop:
        return stop.code
    except common.Usage as error:
        tell(f'error: {error}')
        return 2
    except common.Refused as error:
        tell(f'refused: {str(error).removeprefix("refused: ")}')
        return 1


if __name__ == '__main__':
    sys.exit(main())
