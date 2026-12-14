#!/usr/bin/env python3
"""The command line of the work branch component: open, status, run, push, close, discard, start over, start, merged,
index, drop, language and the git hooks of a work branch path, on the layout a profile gives.

Every place and program comes from the profile given (--profile, a JSON file) and from the arguments, never from the
caller's name, the current folder or the environment: callers differ only by the profile they pass. From its own
folder it finds only its own code: the workbranch package beside it. Its full usage is HELP below (--help).
"""

import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
# The package is this file's own folder, imported from the folder above it; the entry's own folder never shadows it.
sys.path[:] = [p for p in sys.path if os.path.realpath(p or os.curdir) != HERE]
sys.path.insert(0, os.path.dirname(HERE))

from workbranch import common, hooks, leave, life, link, place, push, record, requests, run, settings  # noqa: E402
from workbranch import transition  # noqa: E402

ENTRY = os.path.realpath(__file__)
NAME = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]*$')
PROGRAMS = ('git_flow', 'guard_bash', 'run_record', 'index_py', 'index_driver_lib')
PROFILE_KEYS = ('root', 'works', 'repository', 'remote', 'kind', 'branch_types', 'programs', 'scanner', 'data_root',
                'requests', 'index_config', 'index_args', 'env_files', 'language', 'home', 'locks',
                'local_start', 'bases', 'record_keys', 'legacy_record')  # fmt: skip

HELP = """workbranch.py: a work branch, a branch of a repository checked out at a path, on the layout a profile gives.

Usage:
  workbranch.py --profile <file> [--session <id>] [--dry-run] <command> [<arguments>]

Commands:
  open <type>/<slug> [--work <name>] [--repo <path>] [--resume] [--request <name>] [--local-start]
                    a new work branch path <works>/<work>/<repository name> (the work name: the slug by default),
                    cloned from the root (profile repository "root") or from --repo (repository "given"); --resume
                    goes on from the branch the remote has; --request links the work to a request in doing; the
                    repository name: its folder's, or, with the profile's bases, its path under the first base
                    folder holding it, each "/" written "--" (the root: the root's folder name)
  status [<work>]   each work (or the one given): its branch, base, commits, request; with none, the requests in
                    doing that no work records
  run <work> [--level <n>] [--class <k>] -- <command...>
                    runs the command in the work's path through the execution record when the judge of place says
                    it stays there and reaches nothing remote; denied in the wrong place; refused, with the recorded
                    command for the caller's permission system, when it reaches a remote or cannot be told
  push <work>       pushes the work branch, never forced, after the checks of what may not leave
  close <work>      removes the work when nothing would be lost, and deletes its merged branch on the remote
  discard <work>    removes the work whatever it holds, its request put back; the branch stays on the remote
  start-over <work> discard, once the branch is no longer on the remote (its deletion is a forced push: given as a
                    command for a person, never run)
  start <name> [--start-anyway]
                    the transition commit that moves a request to doing (--start-anyway: the person's decision for
                    a request held only by its order or its concurrency)
  merged <work>     records the merge of the work's request: a commit in its own branch (data root inside the work
                    repository) or a transition commit (data root in a repository of its own)
  index [--work <work>] <arguments...>
                    runs the index program on the data root (with --work, the one inside that work's path)
  drop <name> --reason <text> [--substitute <name>]
                    the transition commit that moves a request in to do to the status of a drop, with its reason
  record <work> [<key>[=<value>]...]
                    prints the record of the work's branch (every key, or the keys named), or sets a key (key=value;
                    key= removes it): only the record's own keys and the profile's record_keys
  language <work>   carries the "language" setting of the profile's settings file into the work's path
  hook <name> <path> [<git arguments>...]
                    the git hooks of a work branch path call this; never run by hand

Options:
  --profile <file>  the layout and the programs (a JSON file; ./docs/guide/workbranch.md "The profile")
  --session <id>    the session that runs it (none: a terminal); its commits carry the agent marker
  --dry-run         runs every check it can and prints what it would do: no file, commit, push or ref changed
  --help            this text

Exit codes:
  0  done (run: the command's own exit code)
  1  refused: a check failed, the wrong place, what may not leave, something would be lost
  2  a usage or profile error

Examples:
  workbranch.py --profile flow.json open feat/invoice-total --request invoice-total
  workbranch.py --profile flow.json --session s-1 run invoice-total -- npm test
  workbranch.py --profile flow.json --dry-run close invoice-total
  workbranch.py --profile flow.json record invoice-total start base
"""


class Profile:
    """The layout and programs of a profile file, every path resolved: root against the profile's folder, the others
    against root."""

    def __init__(self, file):
        """Reads and checks the profile; raises common.Usage for a file that cannot be read or a wrong field."""
        self.file = os.path.abspath(file)
        try:
            with open(self.file, encoding='utf-8') as handle:
                data = json.load(handle)
        except (OSError, ValueError) as error:
            raise common.Usage(f'the profile cannot be read: {file}: {error}') from error
        if not isinstance(data, dict):
            raise common.Usage(f'the profile is not a JSON object: {file}')
        unknown = sorted(set(data) - set(PROFILE_KEYS))
        if unknown:
            raise common.Usage(f'not a field of a profile: {", ".join(unknown)}')
        self.data = data
        self.root = os.path.normpath(os.path.join(os.path.dirname(self.file), self.text('root', '.')))
        self.works = self.path(self.text('works'))
        self.repository = self.text('repository', 'root')
        if self.repository not in ('root', 'given'):
            raise common.Usage('the profile repository is "root" or "given"')
        self.bases = data.get('bases')
        if self.bases is not None and (
            not isinstance(self.bases, list) or not all(isinstance(b, str) and b for b in self.bases)
        ):
            raise common.Usage('the profile bases is a list of folders')
        self.remote = self.text('remote')
        self.kind = self.text('kind')
        self.types = data.get('branch_types')
        if self.types is not None and (
            not isinstance(self.types, list) or not all(isinstance(t, str) and t for t in self.types)
        ):
            raise common.Usage('the profile branch_types is a list of names')
        programs = data.get('programs') or {}
        if not isinstance(programs, dict) or set(programs) - set(PROGRAMS):
            raise common.Usage(f'the profile programs is an object of: {", ".join(PROGRAMS)}')
        self.programs = {name: self.path(programs[name]) if programs.get(name) else None for name in PROGRAMS}
        if not self.programs['git_flow']:
            raise common.Usage('the profile names no git_flow program')
        self.scanner = self.argv('scanner')
        # The index program's global options: --config <the profile's index_config, resolved against root> first,
        # then the profile's index_args, given before each of its commands.
        config = self.path(data['index_config']) if data.get('index_config') is not None else None
        self.index_args = (['--config', config] if config else []) + self.words('index_args')
        self.env_files = data.get('env_files') is True
        self.local_start = data.get('local_start') is True
        self.home = self.path(data['home']) if data.get('home') else None
        self.locks = data.get('locks', True)
        if not (isinstance(self.locks, bool) or (isinstance(self.locks, dict) and set(self.locks) == {'env'})):
            raise common.Usage('the profile locks is true, false or {"env": "<name>"}')
        self.language = data.get('language')
        if self.language is not None and (not isinstance(self.language, dict) or set(self.language) != {'from', 'to'}):
            raise common.Usage('the profile language is {"from": "<settings file>", "to": "<its place in a path>"}')
        self.statuses = requests.Statuses.of(data['requests']) if data.get('requests') is not None else None
        self.data_root = self.read_data_root(data.get('data_root'))
        self.record_keys = self.words('record_keys')
        self.legacy_record = data.get('legacy_record')
        if self.legacy_record is not None and (
            not isinstance(self.legacy_record, dict)
            or not {'section', 'keys'} <= set(self.legacy_record) <= {'section', 'keys', 'default_base'}
        ):
            raise common.Usage('the profile legacy_record is {"section": "<prefix>", "keys": {"<old key>": "<new key>"}'
                               ', "default_base": "<base>"} (default_base optional)')  # fmt: skip

    def text(self, key, default=None):
        """A field that is a non-empty string (default when absent; common.Usage when absent with no default)."""
        value = self.data.get(key, default)
        if not isinstance(value, str) or not value:
            raise common.Usage(f'the profile needs {key}: a non-empty string')
        return value

    def words(self, key):
        """A field that is a list of strings ([] when absent)."""
        value = self.data.get(key) or []
        if not isinstance(value, list) or not all(isinstance(word, str) for word in value):
            raise common.Usage(f'the profile {key} is a list of strings')
        return value

    def argv(self, key):
        """A command (a list of strings) whose first word, when it holds a slash, is a path resolved against root;
        None when absent."""
        value = self.words(key)
        if not value:
            return None
        first = self.path(value[0]) if '/' in value[0] else value[0]
        return [first, *value[1:]]

    def path(self, value):
        """A path of the profile: absolute, or relative to root."""
        if not isinstance(value, str) or not value:
            raise common.Usage(f'a path of the profile is a non-empty string: {value!r}')
        return os.path.normpath(os.path.join(self.root, value))

    def read_data_root(self, value):
        """The data root: {'in', 'repo', 'rel', 'abs', 'branch', 'remote'}, or None when the profile has none."""
        if value is None:
            return None
        if not isinstance(value, dict) or value.get('in') not in ('work', 'own'):
            raise common.Usage('the profile data_root is an object whose "in" is "work" or "own"')
        if value['in'] == 'work':
            if self.repository != 'root' or 'repository' in value:
                raise common.Usage('a data root "in" the work repository needs the profile repository "root" and no '
                                   'data_root repository of its own')  # fmt: skip
            repo = self.root
        else:
            if not value.get('repository'):
                raise common.Usage('a data root "own" names its repository')
            repo = self.path(value['repository'])
        rel = value.get('path', '.')
        branch = value.get('branch')
        if not isinstance(rel, str) or not isinstance(branch, str) or not branch:
            raise common.Usage('the profile data_root needs path (a string) and branch')
        remote = value.get('remote', self.remote if value['in'] == 'work' else None)
        if remote is not None and (not isinstance(remote, str) or not remote):
            raise common.Usage('the profile data_root remote is a name or null')
        return {'in': value['in'], 'repo': repo, 'rel': rel, 'abs': os.path.normpath(os.path.join(repo, rel)),
                'branch': branch, 'remote': remote}  # fmt: skip

    def program(self, name):
        """The path of a program of the profile; common.Usage when the profile names none."""
        if not self.programs.get(name):
            raise common.Usage(f'the profile names no {name} program')
        return self.programs[name]

    def requests_layout(self):
        """(the data root, the statuses, the index program); common.Usage when the profile lacks one."""
        if self.data_root is None or self.statuses is None:
            raise common.Usage('the profile names no data_root and requests')
        return self.data_root, self.statuses, self.program('index_py')

    def locked(self):
        """Whether the flow locks of a session apply to the hooks: the profile's locks, or, for {"env": <name>},
        whether that variable is set and not empty (the variable named by the profile, the caller's choice)."""
        if isinstance(self.locks, bool):
            return self.locks
        return bool(os.environ.get(self.locks['env']))


class Entry:
    """One run of the command line: the profile, the session, dry-run, and where its lines go."""

    def __init__(self, profile, session, dry_run):
        """Keeps what the run works on."""
        self.profile, self.session, self.dry_run = profile, session or None, dry_run
        record.configure(profile.record_keys, profile.legacy_record, write=not dry_run, say=self.warn)

    @staticmethod
    def say(line):
        """A line of what happened, on stdout."""
        print(line, flush=True)

    @staticmethod
    def warn(line):
        """An attention or progress line, on stderr."""
        print(line, file=sys.stderr, flush=True)

    # The works: <works>/<work>/<repository name>.

    def work_folder(self, work):
        """The folder of a work; common.Usage for a name that is no work name."""
        if not NAME.fullmatch(work or ''):
            raise common.Usage(f'not a work name: {work!r}')
        return os.path.join(self.profile.works, work)

    def work_path(self, work):
        """The work branch path of a work: the one folder of it holding a .git; common.Refused when it has none or
        several."""
        folder = self.work_folder(work)
        if not os.path.isdir(folder):
            raise common.Refused(f'no work {work} in {self.profile.works}')
        found = [os.path.join(folder, name) for name in sorted(os.listdir(folder))
                 if os.path.lexists(os.path.join(folder, name, '.git'))]  # fmt: skip
        if len(found) != 1:
            raise common.Refused(f'{folder} holds {len(found)} work branch paths, one is expected')
        return found[0]

    def path_name(self, repo):
        """The name of the work branch path of a repository. With no bases in the profile: the name of its real
        path. With bases: the root itself is named by the root's folder name; another repository by its path relative
        to the first base folder that holds it (inside it, not the folder itself), each "/" written "--";
        common.Refused when no base folder holds it."""
        real = os.path.realpath(repo)
        bases = self.profile.bases
        if bases is None or real == os.path.realpath(self.profile.root):
            return os.path.basename(real)
        for base in bases:
            folder = os.path.realpath(self.profile.path(base))
            rel = os.path.relpath(real, folder)
            if rel != os.curdir and rel != os.pardir and not rel.startswith(os.pardir + os.sep):
                return rel.replace(os.sep, '--')
        raise common.Refused(f'refused: {repo} is under no base folder of the profile ({", ".join(bases)})')

    def check_source(self, path, repo):
        """With bases in the profile: common.Refused when the path exists and its record names another repository
        (its source) than repo; nothing is changed."""
        if self.profile.bases is None or not os.path.lexists(os.path.join(path, '.git')):
            return
        try:
            source = record.read(path).get('source')
        except common.Refused:
            return
        if source and os.path.realpath(source) != os.path.realpath(repo):
            raise common.Refused(f'refused: {os.path.basename(path)} is the path of {source}, not of {repo}')

    def works(self):
        """The works of the folder of the works, sorted: [(work, path)]."""
        if not os.path.isdir(self.profile.works):
            return []
        found = []
        for name in sorted(os.listdir(self.profile.works)):
            if not NAME.fullmatch(name) or not os.path.isdir(os.path.join(self.profile.works, name)):
                continue
            try:
                found.append((name, self.work_path(name)))
            except common.Refused:
                continue
        return found

    def request_prefix(self):
        """The prefix a work records its request under (<data root name>/<requests>/<doing>), or None with no
        requests in the profile."""
        if self.profile.data_root is None or self.profile.statuses is None:
            return None
        statuses = self.profile.statuses
        return f'{os.path.basename(self.profile.data_root["abs"])}/{statuses.requests}/{statuses.doing}'

    def request_of(self, work):
        """The name of the request a work records, or None."""
        prefix = self.request_prefix()
        line = link.recorded(self.work_folder(work), prefix) if prefix else None
        return os.path.splitext(os.path.basename(line))[0] if line else None

    # The data root and its transition commits.

    def data_problems(self, problems):
        """Runs problems(copy) on a copy of the data root at what this repository knows of its branch (no fetch, a
        temporary folder of its own, removed): the checks a transition commit would run, for --dry-run."""
        data, _, _ = self.profile.requests_layout()
        top, rel = transition.locate(data['repo'], data['abs'])
        ref = f'refs/remotes/{data["remote"]}/{data["branch"]}' if data['remote'] else f'refs/heads/{data["branch"]}'
        tmp, copy = transition.remote_copy(top, common.rev(top, ref), rel, os.path.basename(data['abs']))
        try:
            return problems(copy) if copy else [f'{ref} holds no data root at {rel}']
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def where(self):
        """How the refusals name the branch of the data root."""
        data = self.profile.data_root
        return f'{data["remote"]}/{data["branch"]}' if data['remote'] else data['branch']

    def transition(self, title, operation, checks, body=''):
        """One transition commit on the data root (pushed when it has a remote); prints its line."""
        data, _, index_py = self.profile.requests_layout()
        top, rel = transition.locate(data['repo'], data['abs'])
        done = transition.commit(
            top, rel, data['branch'], data['remote'] or '', title, operation, index_py, body=body, checks=checks,
            agent_marker=bool(self.session), say=self.warn, on='remote' if data['remote'] else 'head',
            index_args=self.profile.index_args,
        )  # fmt: skip
        if done is None:
            self.say(f'nothing to move: {title}')
            return None
        state = 'pushed' if done.get('pushed', True) else 'committed, not pushed (no remote)'
        self.say(f'{done["title"]}: {done["sha"][:12]} {state}')
        return done

    def show(self, spec, root=None):
        """The item of the index of the data root (or root) for spec; common.Refused when the index has none."""
        data, _, index_py = self.profile.requests_layout()
        code, item, said = requests.show(index_py, root or data['abs'], spec, self.profile.index_args)
        if code != 0:
            raise common.Refused(f'{spec}: {said}')
        return item

    # The commands.

    def open(self, args):
        """open: a new work branch path, linked to its request when one is given."""
        profile = self.profile
        if profile.repository == 'root':
            if args.repo:
                raise common.Usage('the profile clones the root itself: open takes no --repo')
            repo = profile.root
        else:
            if not args.repo:
                raise common.Usage('the profile clones a repository given: open needs --repo <path>')
            repo = profile.path(args.repo)
        if common.physical(repo) is None:
            raise common.Usage(f'no such repository: {repo}')
        work = args.work or args.branch.split('/', 1)[-1].replace('/', '-')
        folder = self.work_folder(work)
        path = os.path.join(folder, self.path_name(repo))
        self.check_source(path, repo)
        url = common.out(repo, 'remote', 'get-url', profile.remote, check=False)
        if not url:
            raise common.Refused(f'{repo} has no remote {profile.remote}')
        request = None
        if args.request:
            data, statuses, _ = profile.requests_layout()
            item = self.show(f'request:{args.request}')
            if item.get('status') != statuses.doing:
                raise common.Refused(f'request:{args.request} is in {item.get("status")}, not {statuses.doing}: '
                                     f'start it first (start {args.request}); nothing was created')  # fmt: skip
            prefix = self.request_prefix()
            request = f'{prefix}/{args.request}.md'
            link.check(folder, request, profile.works, prefix)
        if self.dry_run:
            if os.path.lexists(path):
                raise common.Refused(f'{path} exists already: a work branch is opened in a new path')
            code, _, why = common.flow(profile.programs['git_flow'], 'check-create', '--by', 'open', '--kind',
                                       profile.kind, args.branch)  # fmt: skip
            if code != 0:
                raise (common.Usage if code == common.EXIT_USAGE else common.Refused)(why)
            refused = life.type_refused(profile.programs['git_flow'], args.branch, profile.types)
            if refused:
                raise common.Refused(refused)
            self.say(f'dry-run: would open {args.branch} at {path}, cloned from {repo} ({profile.remote} {url})')
            if request:
                self.say(f'dry-run: would record {request} in {folder}')
            return 0
        index_py, driver = profile.programs['index_py'], profile.programs['index_driver_lib']
        result = life.open(
            repo, url, args.branch, path, kind=profile.kind, git_flow=profile.programs['git_flow'],
            hook_command=[sys.executable, '-I', '-B', ENTRY, '--profile', profile.file, 'hook'],
            remote=profile.remote, session=self.session, resume=args.resume, checks=leave.CHECKS,
            scanner=profile.scanner, env_files_from=repo if profile.env_files else None,
            index_driver=(driver, index_py) if driver and index_py else None,
            local_start=args.local_start or profile.local_start, types=profile.types,
        )  # fmt: skip
        record.write(path, source=repo)
        self.say(f'opened: {result["branch"]} at {path}')
        self.say(f'base: {result["base"]} ({result["start"][:12]}, {result["from"]})')
        for line in result['lines']:
            self.say(line)
        if request:
            link.record(folder, request)
            self.say(f'request: {request}')
        if profile.language:
            self.carry_language(path)
        return 0

    def status(self, args):
        """status: each work, or the one given; with none, the requests in doing no work records."""
        works = [(args.work, self.work_path(args.work))] if args.work else self.works()
        if not works:
            self.say(f'no work in {self.profile.works}')
        for work, path in works:
            got = life.status(path, self.profile.remote, refresh=not self.dry_run)
            ahead = 'unknown' if got['ahead'] is None else got['ahead']
            known = '' if got['fetched'] else ', as of the last fetch'
            self.say(f'{work}: {got["branch"]} at {path}')
            self.say(f'  base {got["base"]}, ahead {ahead}, not pushed {got["not_pushed"]}, uncommitted '
                     f'{got["uncommitted"]}, in {self.profile.remote}/{got["base"]}: '
                     f'{"yes" if got["in_base"] else "no"}{known}')  # fmt: skip
            line = link.recorded(self.work_folder(work), self.request_prefix()) if self.request_prefix() else None
            self.say(f'  request={line or "none"}')
        prefix = self.request_prefix()
        if not args.work and prefix:
            data, statuses, _ = self.profile.requests_layout()
            doing = os.path.join(data['abs'], statuses.requests, statuses.doing)
            for line in link.stale(self.profile.works, doing, prefix):
                self.say(f'stale: {line} is in {statuses.doing} and no work records it')
        return 0

    def run(self, args):
        """run: a command in the work's path, as the judge of place decides, through the execution record."""
        if not args.argv:
            raise common.Usage('run needs a command after --')
        profile = self.profile
        path = self.work_path(args.work)
        paths = [p for _, p in self.works()]
        run_record = profile.program('run_record')
        guard = profile.program('guard_bash')
        if self.dry_run:
            verdict = place.judge(shlex.join(args.argv), path, path, paths, self.session,
                                  profile.programs['git_flow'], guard, home=profile.home)  # fmt: skip
            for warning in verdict.warnings:
                self.warn(f'warning: {warning}')
            if verdict.outcome != place.RUN:
                raise common.Refused(verdict.reason if verdict.outcome == place.DENY else f'refused: {verdict.reason}')
            self.say(f'dry-run: would run in {path} through the execution record: {shlex.join(args.argv)}')
            return 0
        return run.run(
            path, args.argv, self.session, paths, profile.root, run_record, profile.programs['git_flow'], guard,
            level=args.level, klass=args.klass, index_py=profile.programs['index_py'],
            index_driver_lib=profile.programs['index_driver_lib'], own_path=path, home=profile.home,
        )  # fmt: skip

    def push(self, args):
        """push: the work branch, never forced."""
        path = self.work_path(args.work)
        if self.dry_run:
            rec = push.work_branch_of(path, self.profile.programs['git_flow'])
            self.say(f'dry-run: would push {rec["branch"]} from {path} to {self.profile.remote}')
            return 0
        sha = push.push(path, self.profile.remote, self.profile.programs['git_flow'])
        self.say(f'pushed: {record.branch_of(path)} {sha[:12]}')
        return 0

    def delete_merged(self, folder, source=None):
        """Deletes the merged branches a close left to do beside the folder, the pushes made from source (the
        repository the work was cloned from; none: the root); returns whether all went."""
        all_gone = True
        for url, branch, sha in life.pending_deletions(folder):
            if self.dry_run:
                self.say(f'dry-run: would delete {branch} on the remote (merged at {sha[:12]})')
                continue
            deleted, line = life.delete_remote_branch(source or self.profile.root, url, branch,
                                                      self.profile.programs['git_flow'], sha=sha)  # fmt: skip
            self.say(line)
            all_gone = all_gone and deleted
        if all_gone and not self.dry_run:
            life.forget_deletions(folder)
        return all_gone

    def close(self, args):
        """close: the work removed when nothing would be lost, its merged branch deleted on the remote."""
        folder = self.work_folder(args.work)
        if not os.path.isdir(folder):
            if life.pending_deletions(folder):
                self.delete_merged(folder)
                return 0
            raise common.Refused(f'no work {args.work} in {self.profile.works}')
        path = self.work_path(args.work)
        got = life.close(path, self.profile.remote, refresh=not self.dry_run)
        if got['lose']:
            raise common.Refused('\n'.join([f'refused: closing {args.work} would lose (nothing was closed):',
                                            *(f'  - {reason}' for reason in got['lose'])]))  # fmt: skip
        if self.dry_run:
            self.say(f'dry-run: would remove {folder}')
            for _, branch in got['delete']:
                self.say(f'dry-run: would delete {branch} on the remote (it is merged)')
            return 0
        source = record.read(path).get('source')
        if got['delete'] and not life.remember_deletions(folder, [(u, b, got['sha']) for u, b in got['delete']]):
            raise common.Refused(f'the deletions to do could not be kept beside {folder}: nothing was closed')
        if not life.remove_folder(folder):
            raise common.Refused(f'{folder} could not be removed in full: run close again')
        self.say(f'closed: {args.work}')
        return 0 if self.delete_merged(folder, source) else 1

    def put_back(self, work):
        """Puts the request of a work back to to do (a transition commit), when it is in doing; prints what it did."""
        name = self.request_of(work)
        if not name:
            return
        data, statuses, index_py = self.profile.requests_layout()
        status = self.show(f'request:{name}').get('status')
        if status != statuses.doing:
            self.say(f'request:{name} is in {status}: left as it is')
            return

        def checks(copy):
            """The checks of a put back on the copy of the data root."""
            return requests.put_back_problems(index_py, copy, name, where=self.where(), statuses=statuses,
                                              index_args=self.profile.index_args)  # fmt: skip

        if self.dry_run:
            problems = self.data_problems(checks)
            if problems:
                raise transition.refusal(f'chore(requests): put back {name}: nothing would be committed', problems)
            self.say(f'dry-run: would commit chore(requests): put back {name} on {self.where()}')
            return
        operation = requests.move_operation(index_py, data['abs'], f'request:{name}', statuses.to_do,
                                            self.profile.index_args)  # fmt: skip
        self.transition(f'chore(requests): put back {name}', operation, checks)

    def discard(self, args):
        """discard: the work removed whatever it holds, its request put back; its branch stays on the remote."""
        folder = self.work_folder(args.work)
        path = self.work_path(args.work)
        branch = record.branch_of(path)
        for reason in life.close(path, self.profile.remote, refresh=not self.dry_run)['lose']:
            self.say(f'{"dry-run: would lose" if self.dry_run else "lost"}: {reason}')
        self.put_back(args.work)
        if self.dry_run:
            self.say(f'dry-run: would remove {folder}')
            return 0
        if not life.remove_folder(folder):
            raise common.Refused(f'{folder} could not be removed in full: run discard again')
        self.say(f'discarded: {args.work}; {branch} stays on the remote when it is there (open {branch} --resume)')
        return 0

    def start_over(self, args):
        """start-over: once the branch is no longer on the remote, a discard."""
        path = self.work_path(args.work)
        self.say(life.start_over(path, self.profile.remote, self.profile.programs['git_flow']))
        return self.discard(args)

    def start(self, args):
        """start: the transition commit that moves a request to doing."""
        data, statuses, index_py = self.profile.requests_layout()
        name = self.request_name(args.name)
        top, rel = transition.locate(data['repo'], data['abs'])

        def checks(copy):
            """The checks of a start on the copy of the data root."""
            return requests.start_problems(
                index_py, copy, name, repo=top, data_rel=rel, where=self.where(), run_command='the caller',
                statuses=statuses, index_args=self.profile.index_args, say=self.warn, anyway=args.start_anyway,
                hint=f'start {name}',
            )  # fmt: skip

        title = f'chore(requests): start {name}'
        if self.dry_run:
            problems = self.data_problems(checks)
            if problems:
                raise transition.refusal(f'{title}: nothing would be committed', problems)
            self.say(f'dry-run: would commit {title} on {self.where()}')
            return 0
        operation = requests.move_operation(index_py, data['abs'], f'request:{name}', statuses.doing,
                                            self.profile.index_args, anyway=args.start_anyway)  # fmt: skip
        self.transition(title, operation, checks)
        return 0

    def merged(self, args):
        """merged: the merge of the work's request recorded, in its own branch or by a transition commit."""
        data, statuses, index_py = self.profile.requests_layout()
        path = self.work_path(args.work)
        name = self.request_of(args.work)
        if not name:
            raise common.Refused(f'the work {args.work} records no request')
        rec = record.read(path)
        repo = os.path.basename(path)
        if data['in'] == 'work':
            if self.dry_run:
                self.say(f'dry-run: would commit chore(requests): merged {name} into {rec["base"]} in {path}')
                return 0
            done = requests.merged_in_branch(path, data['rel'], index_py, name, repo, rec['base'], statuses=statuses,
                                             index_args=self.profile.index_args,
                                             agent_marker=bool(self.session))  # fmt: skip
            if done['already']:
                self.say(f'request:{name} is recorded merged already ({done["sha"][:12]})')
                return 0
            if done['output']:
                self.say(done['output'])
            self.say(f'merged: request:{name} recorded in {rec["branch"]} ({done["commit"][:12]})')
            return 0
        title = f'chore(requests): merged {name} into {rec["base"]}'
        if self.dry_run:
            self.say(f'dry-run: would commit {title} on {self.where()}')
            return 0
        operation = requests.merged_operation(index_py, data['abs'], name, repo, common.rev(path, 'HEAD'), statuses,
                                              self.profile.index_args)  # fmt: skip
        self.transition(title, operation, None)
        return 0

    def index(self, args):
        """index: the index program on the data root, its output and exit code passed through."""
        data, _, index_py = self.profile.requests_layout()
        root = data['abs']
        if args.work:
            if data['in'] != 'work':
                raise common.Usage('--work: only a data root inside the work repository is in a work')
            root = os.path.join(self.work_path(args.work), data['rel'])
        command = [sys.executable, '-I', '-B', index_py, '--root', root, *self.profile.index_args, *args.arguments]
        if self.dry_run:
            self.say(f'dry-run: would run {shlex.join(command)}')
            return 0
        return subprocess.run(command, stdin=subprocess.DEVNULL, check=False).returncode

    def drop(self, args):
        """drop: the transition commit that moves a request in to do to the status of a drop, with its reason."""
        data, statuses, index_py = self.profile.requests_layout()
        if not statuses.dropped:
            raise common.Usage('the profile requests name no dropped status')
        name = self.request_name(args.name)
        reason = ' '.join(args.reason.split())
        if not reason:
            raise common.Usage('drop needs a reason')
        body = f'- reason: {reason}'
        if args.substitute:
            body += f'\n- substitute: {self.request_name(args.substitute)}'
        spec = f'request:{name}'

        def checks(copy):
            """The checks of a drop on the copy of the data root."""
            return requests.drop_problems(index_py, copy, spec, where=self.where(), close_hint='discard <work>',
                                          archive_command='an archive', statuses=statuses,
                                          index_args=self.profile.index_args)  # fmt: skip

        title = f'chore(requests): drop {name}'
        if self.dry_run:
            problems = self.data_problems(checks)
            if problems:
                raise transition.refusal(f'{title}: nothing would be committed', problems)
            self.say(f'dry-run: would commit {title} on {self.where()}')
            return 0
        operation = requests.move_operation(index_py, data['abs'], spec, statuses.dropped, self.profile.index_args)
        self.transition(title, operation, checks, body=body)
        return 0

    def record(self, args):
        """record: prints the record of the work's branch (every key with a value, or the keys named), or sets the
        keys given as key=value (key=: removed); every word checked before anything is written."""
        names = record.keys()
        wanted = []
        for word in args.pairs:
            key, eq, value = word.partition('=')
            if key not in names:
                raise common.Usage(f'not a key of the record: {key} (the keys: {", ".join(names)})')
            if eq and value and key in record.JSON_KEYS:
                try:
                    value = json.loads(value)
                except ValueError as error:
                    raise common.Usage(f'{key} holds JSON: {error}') from error
            wanted.append((key, eq, value))
        path = self.work_path(args.work)
        for key, eq, value in wanted:
            if not eq:
                continue
            text = json.dumps(value) if key in record.JSON_KEYS and value != '' else value
            if self.dry_run:
                self.say(f'dry-run: would {"record" if value != "" else "remove"}: {key}{"=" + text if text else ""}')
                continue
            record.write(path, **{key: value if value != '' else None})
            self.say(f'recorded: {key}={text}' if value != '' else f'removed: {key}')
        shown = [key for key, eq, _ in wanted if not eq]
        if wanted and not shown:
            return 0
        rec = record.read(path)
        if not wanted:
            self.say(f'branch={rec["branch"]}')
        for key in shown or names:
            value = rec.get(key)
            if value is None and not shown:
                continue
            text = '' if value is None else json.dumps(value) if key in record.JSON_KEYS else value
            self.say(f'{key}={text}')
        return 0

    def carry_language(self, path):
        """Carries the profile's language setting into a path; prints its line."""
        language = self.profile.language
        if self.dry_run:
            self.say(f'dry-run: would carry the language of {language["from"]} into {language["to"]} of {path}')
            return
        line = settings.copy_language(self.profile.path(language['from']), path, language['to'],
                                      label=language['from'])  # fmt: skip
        self.say(line or 'language: nothing to carry')

    def language(self, args):
        """language: the profile's language setting carried into the work's path."""
        if not self.profile.language:
            raise common.Usage('the profile names no language settings file')
        self.carry_language(self.work_path(args.work))
        return 0

    def hook(self, args):
        """hook: what a git hook of a work branch path does (hooks.py), with the profile's flow, remote and locks."""
        profile, name, path, rest = self.profile, args.name, args.path, args.arguments
        git_flow = profile.programs['git_flow']
        if name == 'pre-commit':
            hooks.pre_commit(path, git_flow, profile.locked())
        elif name in ('post-commit', 'post-merge', 'post-rewrite'):
            rewrite = rest[0] if name == 'post-rewrite' and rest else None
            said = hooks.post(path, profile.remote, git_flow, rewrite)
            if said:
                self.warn(said)
        elif name == 'pre-push':
            if not rest:
                raise common.Usage('pre-push needs the remote git gives')
            lines = sys.stdin.read().splitlines()
            hooks.pre_push(path, rest[0], lines, git_flow, profile.locked(), origin=profile.remote)
        else:
            raise common.Usage(f'not a hook of a work branch path: {name}')
        return 0

    @staticmethod
    def request_name(name):
        """A request name checked; common.Usage for one that is no file name."""
        if not NAME.fullmatch(name or ''):
            raise common.Usage(f'not a request name: {name!r}')
        return name


GLOBAL = {'--profile': 'profile', '--session': 'session'}


class UsageError(Exception):
    """A command line that cannot be read: exit 2."""


class Parser(argparse.ArgumentParser):
    """An argument parser that raises UsageError instead of printing and exiting."""

    def error(self, message):
        """Raises UsageError with argparse's message."""
        raise UsageError(message)


def command_parser(name):
    """The parser of the arguments of a command, before any pass-through words."""
    sub = Parser(prog=f'workbranch.py {name}', add_help=False)
    if name == 'open':
        sub.add_argument('branch')
        sub.add_argument('--work')
        sub.add_argument('--repo')
        sub.add_argument('--resume', action='store_true')
        sub.add_argument('--request')
        sub.add_argument('--local-start', action='store_true')
    elif name == 'status':
        sub.add_argument('work', nargs='?')
    elif name == 'run':
        sub.add_argument('work')
        sub.add_argument('--level', type=int)
        sub.add_argument('--class', dest='klass')
    elif name in ('push', 'close', 'discard', 'start-over', 'merged', 'language'):
        sub.add_argument('work')
    elif name == 'record':
        sub.add_argument('work')
        sub.add_argument('pairs', nargs='*')
    elif name == 'start':
        sub.add_argument('name')
        sub.add_argument('--start-anyway', action='store_true')
    elif name == 'drop':
        sub.add_argument('name')
        sub.add_argument('--reason', required=True)
        sub.add_argument('--substitute')
    else:
        raise UsageError(f'unknown command: {name}')
    return sub


def parse(argv):
    """The global options, the command and its arguments: an argparse.Namespace with profile, session, dry_run,
    help, command, and the command's own fields (run: argv, the words after --; index: work and arguments; hook:
    name, path and arguments). Raises UsageError."""
    found = {'profile': None, 'session': None, 'dry_run': False, 'help': False}
    rest = list(argv)
    while rest and rest[0].startswith('-'):
        word = rest.pop(0)
        if word in GLOBAL:
            if not rest:
                raise UsageError(f'{word} needs a value')
            found[GLOBAL[word]] = rest.pop(0)
        elif word == '--dry-run':
            found['dry_run'] = True
        elif word in ('--help', '-h'):
            found['help'] = True
        else:
            raise UsageError(f'unknown option: {word}')
    args = argparse.Namespace(**found, command=rest.pop(0) if rest else None)
    if args.help or args.command is None:
        return args
    if args.command == 'index':
        args.work = None
        if rest[:1] == ['--work']:
            if len(rest) < 2:
                raise UsageError('--work needs a value')
            args.work, rest = rest[1], rest[2:]
        args.arguments = rest[1:] if rest[:1] == ['--'] else rest
        return args
    if args.command == 'hook':
        if len(rest) < 2:
            raise UsageError('hook needs <name> <path>')
        args.name, args.path, args.arguments = rest[0], rest[1], rest[2:]
        return args
    if args.command == 'run':
        if '--' not in rest:
            raise UsageError('run needs the command after --')
        cut = rest.index('--')
        rest, args.argv = rest[:cut], rest[cut + 1 :]
    vars(args).update(vars(command_parser(args.command).parse_args(rest)))
    return args


def shown(error):
    """The text of a refusal: the library's own prefix kept, refused: added when it has none."""
    text = str(error)
    return text if text.startswith(('refused:', 'denied:')) else f'refused: {text}'


def main(argv):
    """Runs the command line; returns the exit code."""
    try:
        args = parse(argv)
    except UsageError as error:
        print(f'error: {error} (--help)', file=sys.stderr)
        return common.EXIT_USAGE
    if args.help:
        print(HELP, end='')
        return common.EXIT_OK
    if not args.command:
        print('error: no command given (--help)', file=sys.stderr)
        return common.EXIT_USAGE
    if not args.profile:
        print('error: --profile <file> is required (--help)', file=sys.stderr)
        return common.EXIT_USAGE
    try:
        entry = Entry(Profile(args.profile), args.session, args.dry_run)
        return getattr(entry, args.command.replace('-', '_'))(args)
    except common.Usage as error:
        print(f'error: {error}', file=sys.stderr)
        return common.EXIT_USAGE
    except common.Refused as error:
        print(shown(error), file=sys.stderr)
        return common.EXIT_REFUSED


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
