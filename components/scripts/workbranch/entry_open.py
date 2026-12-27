"""open: the programs the profile names at fixed points of a command (point, after_open, before_close), the open of
one repository (open, open_any, repository_given) and of several (open --repos: read_repos, check_repo, open_several
and its steps several_checked, several_request, several_dry_run, several_opened, several_done), and what an open
checks, installs and records: a new branch checked (check_branch), the command of the hooks (hook_command), the push of
a path (push_command, send), the index merge driver (index_driver), a path that exists reopened (work_on, open_record,
relative, reopen), and the request recorded in the work (record_request).

A mixin of entry.Entry, whose methods it calls through self. Used alone, with the folder above ./workbranch/ on
sys.path (nothing runs on import): build the Profile and the Entry, then call:

    import argparse

    from workbranch.entry import Entry
    from workbranch.profile import Profile

    entry = Entry(Profile('/srv/acme/flow.json'), session=None, dry_run=True)
    args = argparse.Namespace(branch='feat/invoice-total', release=None, at=None, fields=None, work=None,
                             repo=None, repos=None, resume=False, request=None, start_anyway=False, new=None,
                             local_start=False, by=None, fix=None, carry=None)
    raise SystemExit(entry.open(args))
"""

import json
import os
import shlex
import subprocess
import sys

from . import common, hooks, leave, life, link, points, push, record
from .entry_shared import ENTRY


class Open:
    """open, the points of a command, and what an open checks, installs and records."""

    # The points: the programs the profile names at fixed points of a command.

    def point(self, name, work, pairs, options=()):
        """Runs the profile's program of the point name for a work (pairs: [(path, branch)] of its paths), from the
        work's folder; prints its stdout as it is. Returns its exit code, 0 when the profile names none; with
        --dry-run, says what it would run and returns 0. A program that cannot start is an attention line, exit 1."""
        command = self.profile.points.get(name)
        if not command:
            return 0
        words = points.argv(command, work, pairs, options)
        if self.dry_run:
            self.say(f'dry-run: would run {name} {shlex.join(words)}')
            return 0
        code, said = points.run(words, self.work_folder(work))
        if code is None:
            self.warn(f'attention: {name}: it could not run: {said}')
            return common.EXIT_REFUSED
        if said:
            sys.stdout.write(said if said.endswith('\n') else said + '\n')
            sys.stdout.flush()
        return code

    def after_open(self, work, pairs, resumed, request, release=None):
        """The point after_open, given --resume when the open resumed, --request <name> when it links one and
        --release <target> for a release path; a non-zero exit is an attention line, the open stands. Its output is
        printed at once, before the line open holds (open prints it last)."""
        options = (['--resume'] if resumed else []) + (['--request', request] if request else [])
        options += ['--release', release] if release else []
        held, self.held_back = self.held_back, None
        try:
            code = self.point('after_open', work, pairs, options)
        finally:
            self.held_back = held
        if code:
            self.warn(f'attention: after_open: exit {code}')

    def before_close(self, work, pairs):
        """The point before_close; a non-zero exit is an attention line, the folder is removed anyway."""
        code = self.point('before_close', work, pairs)
        if code:
            self.warn(f'attention: before_close: exit {code} (above); the folder goes anyway')

    # The commands.

    def open(self, args):
        """open: a new work branch path, linked to its request when one is given; a path that exists on the branch
        reopened (nothing pushed); --repos: one per repository. Its last stdout line is held back and printed last,
        after the point after_open (which every way of opening runs last), also when it is refused. A commit the
        checkout of a data root of its own holds and its remote lacks is never sent: no move of the index pushes it."""
        self.held_back = []
        try:
            return self.open_any(args)
        finally:
            held, self.held_back = self.held_back, None
            for line in held:
                self.say(line)

    def open_any(self, args):
        """open, its last stdout line held by open."""
        profile = self.profile
        if args.release is not None:
            return self.open_release(args)
        for given, option in ((args.at, '--at'), (args.fields, '--set')):
            if given is not None:
                raise common.Usage(f'{option} opens a release path: open --release <target> --at <sha>')
        if args.branch is None:
            raise common.Usage('open needs a branch, <type>/<slug>, or --release <target> --at <sha>')
        if args.by is not None or args.fix is not None or args.carry is not None:
            return self.open_way_down(args)
        if args.request:
            args.request = self.given_request(args.request)
        if args.repos is not None:
            if args.repo:
                raise common.Usage('open takes --repos or --repo, not both')
            return self.open_several(args)
        repo = self.repository_given(args)
        kind = self.kind_of(repo)
        work = args.work or self.work_on(args.branch) or self.default_work(args.branch)
        self.check_work_name(work)
        folder = self.work_folder(work)
        path = self.path_in(folder, repo)
        self.check_source(path, repo)
        reopen = os.path.lexists(path) and self.open_record(path, repo, args.branch) is not None
        url, attention = self.remote_url(repo)
        request, moves, draft = None, None, None
        self.request_options(args)
        if args.request:
            data, statuses, _ = profile.requests_layout()
            prefix = self.request_prefix()
            request = f'{prefix}/{args.request}.md'
            link.check(folder, request, profile.works, prefix)
            draft = self.draft_of(args.new) if args.new is not None else None
            if data['in'] == 'work':
                moves = 'work'
            else:
                # Before any path opens: a data root that is no repository moves nothing.
                self.data_top()
                moves = self.own_open_move(args.request, draft, args.branch, args.start_anyway)
        if reopen:
            self.reopen(path, repo)
            if moves == 'work':
                self.start_in_reopened(path, work, args.branch, args.request, args.start_anyway, draft)
            elif moves == 'own':
                self.start_own(args.request, args.branch, args.start_anyway, draft)
            if request:
                self.record_request(folder, request)
            if profile.language:
                self.carry_language(path)
            self.after_open(work, [(path, args.branch)], False, args.request)
            return 0
        if attention:
            self.say(attention)
        if moves == 'work':
            self.check_branch(args.branch, kind)
            moves = 'work' if self.start_checked(args.request, args.branch, args.start_anyway, draft) else None
        if self.dry_run:
            if moves != 'work':
                self.check_branch(args.branch, kind)
            self.say(f'dry-run: would open {args.branch} at {path}, cloned from {repo} ({profile.remote} {url})')
            if moves == 'work':
                title = 'add' if draft else 'start'
                self.say(f'dry-run: would commit chore(requests): {title} {args.request} as the first commit of '
                         f'{args.branch}, when it is not in progress there')  # fmt: skip
            elif moves == 'own':
                self.say(f'dry-run: would commit chore(requests): {"add" if draft else "start"} {args.request} on '
                         f'{self.where()}')  # fmt: skip
            if request:
                self.say(f'dry-run: would record {request} in {folder}')
            self.after_open(work, [(path, args.branch)], args.resume, args.request)
            return 0
        result = life.open(
            repo, url, args.branch, path, kind=kind, git_flow=profile.programs['git_flow'],
            hook_command=self.hook_command(),
            remote=profile.remote, session=self.session, resume=args.resume, checks=leave.CHECKS,
            scanner=profile.scanner, env_files_from=repo if profile.env_files else None,
            index_driver=self.index_driver(), local_start=args.local_start or profile.local_start,
            types=profile.types, again=self.push_command(path), push_first=moves != 'work',
        )  # fmt: skip
        record.write(path, source=repo)
        if moves == 'work':
            result['lines'] += self.start_first(path, folder, work, args, draft, result)
        self.say(f'opened: {result["branch"]} at {path}')
        self.say(f'base: {result["base"]} ({result["start"][:12]}, {result["from"]})')
        for line in result['lines']:
            self.say(line)
        if moves == 'own':
            self.start_own(args.request, args.branch, args.start_anyway, draft)
        if request:
            link.record(folder, request)
            self.say(f'request: {request}')
            self.reset_steps(args.request, [path])
        if profile.language:
            self.carry_language(path)
        self.after_open(work, [(path, result['branch'])], result['resumed'], args.request)
        return 0

    def repository_given(self, args):
        """The repository open clones: the root (profile repository "root", no --repo) or --repo (repository
        "given"); common.Usage otherwise, or for a repository that is not there."""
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
        return repo

    def check_branch(self, branch, kind):
        """The checks of a new work branch before anything is created or moved: the git flow's check-create (by open,
        for the kind), then the profile's branch_types on the word before the first "/" of the name; raises
        common.Usage or common.Refused with the reason."""
        git_flow = self.profile.programs['git_flow']
        code, _, why = common.flow(git_flow, 'check-create', '--by', 'open', '--kind', kind, branch)
        if code != 0:
            raise (common.Usage if code == common.EXIT_USAGE else common.Refused)(why)
        refused = life.type_refused(branch, self.profile.types)
        if refused:
            raise common.Refused(refused)

    def hook_command(self):
        """The command the git hooks of a work branch path exec: this entry's hook, with the profile."""
        return [sys.executable, '-I', '-B', ENTRY, '--profile', self.profile.file, 'hook']

    def push_command(self, path):
        """The command that pushes one work branch path, as a refused push names it: push <work>/<path name>, the
        profile's command before it."""
        folder, name = os.path.split(path)
        return f'{self.profile.command} push {os.path.basename(folder)}/{name}'

    def send(self, path):
        """push.push of a work branch path: the sha pushed."""
        return push.push(path, self.profile.remote, self.profile.programs['git_flow'], self.hook_command(),
                         self.push_command(path))  # fmt: skip

    def index_driver(self):
        """(the index driver library, the index program) of the profile, or None when it names either not."""
        index_py, driver = self.profile.programs['index_py'], self.profile.programs['index_driver_lib']
        return (driver, index_py) if driver and index_py else None

    def work_on(self, branch):
        """The one work holding a path on the branch (its record read, a legacy record adopted first), or None when no
        work does; common.Usage naming them when several do."""
        found = []
        for work, path in self.works():
            try:
                held = record.branch_of(path)
            except common.Refused:
                continue
            if held == branch and work not in found:
                found.append(work)
        if len(found) > 1:
            raise common.Usage(f'{branch} is open in several works ({", ".join(found)}): name one, --work <name>')
        return found[0] if found else None

    def open_record(self, path, repo, branch):
        """The record of a path that exists, for a reopen of branch from repo (a record kept under the profile's
        legacy_record adopted first). common.Refused when it is no work branch path made by open, or is open on another
        branch or from another source; nothing is changed."""
        if not os.path.lexists(os.path.join(path, '.git')):
            raise common.Refused(f'{path} exists already: a work branch is opened in a new path')
        rec = record.read(path)
        if rec['branch'] is None:
            raise common.Refused(f'{path} is a release path, not {branch}: use another <work>')
        if rec['branch'] != branch:
            raise common.Refused(f'{path} is open already on {rec["branch"]}, not {branch}: use another <work>')
        if not rec.get('base'):
            raise common.Refused(f'{path} exists already and {branch} records no base there: not a work branch path '
                                 f'made by open')  # fmt: skip
        source = rec.get('source')
        if source and os.path.realpath(source) != os.path.realpath(repo):
            raise common.Refused(f'{path} is open already on {branch} from {source}, not {repo}: use another <work>')
        return rec

    def relative(self, path):
        """A path as it is shown: relative to the profile's root."""
        return os.path.relpath(path, self.profile.root)

    def reopen(self, path, repo):
        """Reopens a work branch path that exists, open_record having accepted it: the hooks and the index merge
        driver installed again, the source and the profile's scanner recorded, and the session when one is given (with
        none, the one recorded stays); nothing pushed. Prints its line."""
        shown = self.relative(path)
        if self.dry_run:
            self.say(f'dry-run: would reopen {path}: the hooks and the index merge driver installed again, the session '
                     f'recorded')  # fmt: skip
            self.say(f'path: {shown} (already open)')
            return
        hooks.install(path, self.hook_command())
        if self.index_driver():
            life.configure_index_driver(path, *self.index_driver())
        given = {'session': self.session, 'scanner': self.profile.scanner}
        record.write(path, source=repo, **{key: value for key, value in given.items() if value})
        self.say(f'path: {shown} (already open)')

    def record_request(self, folder, request):
        """Records the request in the work folder (dry-run: says it would)."""
        if self.dry_run:
            self.say(f'dry-run: would record {request} in {folder}')
            return
        link.record(folder, request)
        self.say(f'request: {request}')

    def read_repos(self, file):
        """The repositories of a --repos file: a JSON list of paths (absolute, or relative to the profile's root), at
        least one, no duplicate; common.Usage otherwise."""
        try:
            with open(file, encoding='utf-8') as handle:
                data = json.load(handle)
        except (OSError, ValueError) as error:
            raise common.Usage(f'the repositories file cannot be read: {file}: {error}') from error
        if not isinstance(data, list) or not data or not all(isinstance(p, str) and p for p in data):
            raise common.Usage(f'the repositories file is a JSON list of at least one path: {file}')
        repos = [self.profile.path(p) for p in data]
        seen = set()
        for repo in repos:
            real = os.path.realpath(repo)
            if real in seen:
                raise common.Usage(f'a repository is given twice: {repo}')
            seen.add(real)
        return repos

    def check_repo(self, branch, repo, folder, names, resume, local_start):
        """The checks of one repository of open --repos, nothing created: (plan, problems), plan {'repo', 'kind',
        'url', 'path', 'attention', 'reopen'} (attention: the line of a repository with no remote, else None; reopen:
        its path exists, open on the branch from the repository), problems the reasons it is refused ([] when it may
        open). local_start: a remote that cannot be read is no problem, as for the open of one repository: the branch
        starts from the local base, but for a type that waits for the remote (life.stale_start)."""
        profile, git_flow = self.profile, self.profile.programs['git_flow']
        if common.physical(repo) is None:
            return None, ['no such repository']
        kind = self.kind_of(repo)
        problems = []
        code, _, why = common.flow(git_flow, 'check-create', '--by', 'open', '--kind', kind, branch)
        refused = why if code != 0 else life.type_refused(branch, profile.types)
        if refused:
            problems.append(refused)
        path, reopen = None, False
        try:
            path = self.path_in(folder, repo)
            name = os.path.basename(path)
            self.check_source(path, repo)
            if name in names:
                problems.append(f'its path name {name} is the path name of another repository given')
            elif os.path.lexists(path):
                reopen = self.open_record(path, repo, branch) is not None
            names.add(name)
        except common.Refused as error:
            problems.append(str(error).removeprefix('refused: '))
        url, attention = self.remote_url(repo)
        done = common.git(repo, 'ls-remote', '--heads', url, check=False, timeout=60)
        plan = {'repo': repo, 'kind': kind, 'url': url, 'path': path, 'attention': attention, 'reopen': reopen}
        if done.returncode != 0:
            if not local_start:
                return None, [*problems, f'the remote {profile.remote} ({url}) cannot be read']
            if not refused and not reopen:
                try:
                    base, _, origin, _ = life.flow_start(git_flow, repo, '', kind, branch)
                    stale = life.stale_start(repo, profile.remote, kind, git_flow, branch, base, origin)
                    problems += [stale] if stale else []
                except common.Refused as error:
                    problems.append(f'the git flow gives no base for {branch}: {error}')
            return plan, problems
        heads = {line.partition('\t')[2] for line in done.stdout.splitlines()}
        if not refused and not reopen:
            base = None
            for remote in (profile.remote, ''):
                code, said, why = common.flow(git_flow, 'start', '--repo', repo, '--remote', remote, '--kind', kind,
                                              branch)  # fmt: skip
                if code == 0 and said:
                    base = said.split()[0]
                    break
            if base is None or f'refs/heads/{base}' not in heads:
                # The branches of the repository may be older than the remote's: asked again on what the remote has.
                try:
                    life.base_on_remote(repo, url, profile.remote, kind, git_flow, branch)
                except common.Refused as error:
                    lacks = str(error) == life.no_base(profile.remote, base, branch)
                    problems.append(f'the git flow gives no base for {branch}: {why}' if base is None else
                                    f'the base {base} is not on {profile.remote} ({url}), the base of {branch}: create '
                                    f'{base} there first, or choose a branch of another type' if lacks else
                                    str(error))  # fmt: skip
            if f'refs/heads/{branch}' in heads and not resume:
                problems.append(f'{branch} is on {profile.remote} already: choose another slug (or resume it)')
        return plan, problems

    def open_several(self, args):
        """open --repos: every repository checked before anything is created, then each opened in the order of the
        file (a path that exists on the branch reopened); no branch pushed until every path exists; a failure removes
        what this call created. Its steps, in this order: several_checked, several_request, the refusals of both
        raised together, the attention lines, then several_dry_run, or several_opened and several_done."""
        profile = self.profile
        if profile.repository == 'root':
            raise common.Usage('the profile clones the root itself: open takes no --repos')
        repos = self.read_repos(args.repos)
        work = args.work or self.work_on(args.branch) or self.default_work(args.branch)
        self.check_work_name(work)
        folder = self.work_folder(work)
        refusals, plans = self.several_checked(args, repos, folder)
        request, moves, draft, refused = self.several_request(args, folder)
        refusals += refused
        if refusals:
            raise common.Refused('\n'.join([*refusals, 'nothing was created']))
        for plan in plans:
            if plan['attention'] and not plan['reopen']:
                self.say(plan['attention'])
        if self.dry_run:
            self.several_dry_run(args, work, folder, plans, (request, moves, draft))
            return 0
        opened = self.several_opened(args, folder, plans)
        self.several_done(args, work, folder, plans, opened, (request, moves, draft))
        return 0

    def several_checked(self, args, repos, folder):
        """open --repos, its first step: each repository checked in the order of the file (check_repo), nothing
        created: (refusals, plans), a "refused: <repo>: <problem>" line per problem, a plan per repository."""
        profile = self.profile
        refusals, plans, names = [], [], set()
        for repo in repos:
            plan, problems = self.check_repo(args.branch, repo, folder, names, args.resume,
                                             args.local_start or profile.local_start)  # fmt: skip
            refusals += [f'refused: {repo}: {problem}' for problem in problems]
            plans.append(plan)
        return refusals, plans

    def several_request(self, args, folder):
        """open --repos, its second step: the options of --request checked (request_options), then, with --request,
        its draft, its data root and its move read before any path opens: (request, moves, draft, refusals), request
        the file the work records (None with no --request or a refusal), moves what own_open_move answered, draft the
        draft of --new, refusals the lines of the reasons it is refused."""
        profile = self.profile
        refusals = []
        request, moves, draft = None, None, None
        self.request_options(args)
        readable = bool(args.request)
        if args.request:
            try:
                draft = self.draft_of(args.new) if args.new is not None else None
                # Before any path opens: a data root that is no repository moves nothing.
                self.data_top()
            except common.Refused as error:
                refusals.append(
                    f'refused: {str(error).removeprefix("refused: ").removesuffix("; nothing was created")}'
                )
                readable = False
        if readable:
            try:
                moves = self.own_open_move(args.request, draft, args.branch, args.start_anyway)
                prefix = self.request_prefix()
                request = f'{prefix}/{args.request}.md'
                link.check(folder, request, profile.works, prefix)
            except common.Refused as error:
                reason = str(error).removeprefix('refused: ').removesuffix('; nothing was created')
                named = reason if reason.startswith(f'request:{args.request}') else f'request:{args.request}: {reason}'
                refusals.append(f'refused: {named}')
        return request, moves, draft, refusals

    def several_dry_run(self, args, work, folder, plans, moving):
        """open --repos with --dry-run, once every check passed: what it would open, reopen, commit and record, then
        the point after_open. moving: (request, moves, draft) of several_request."""
        profile = self.profile
        request, moves, draft = moving
        for plan in plans:
            if plan['reopen']:
                self.reopen(plan['path'], plan['repo'])
                continue
            self.say(f'dry-run: would open {args.branch} at {plan["path"]}, cloned from {plan["repo"]} '
                     f'({profile.remote} {plan["url"]}, kind {plan["kind"]})')  # fmt: skip
        if moves:
            self.say(f'dry-run: would commit chore(requests): {"add" if draft else "start"} {args.request} on '
                     f'{self.where()}')  # fmt: skip
        if request:
            self.say(f'dry-run: would record {request} in {folder}')
        self.after_open(work, [(plan['path'], args.branch) for plan in plans], args.resume, args.request)

    def several_opened(self, args, folder, plans):
        """open --repos, its paths: each plan reopened or opened in the order of the file, nothing pushed (life.open
        with push_first False), its lines printed: [(plan, result)] of the paths opened (a reopen is none). A failure
        removes every path this call opened, and the work folder when this call made it: common.Refused, "nothing was
        pushed"."""
        profile = self.profile
        made_folder = not os.path.isdir(folder)
        opened = []
        for plan in plans:
            try:
                if plan['reopen']:
                    self.reopen(plan['path'], plan['repo'])
                    continue
                result = life.open(
                    plan['repo'], plan['url'], args.branch, plan['path'], kind=plan['kind'],
                    git_flow=profile.programs['git_flow'], hook_command=self.hook_command(),
                    remote=profile.remote, session=self.session, resume=args.resume, checks=leave.CHECKS,
                    scanner=profile.scanner, env_files_from=plan['repo'] if profile.env_files else None,
                    index_driver=self.index_driver(), local_start=args.local_start or profile.local_start,
                    types=profile.types, push_first=False,
                )  # fmt: skip
                record.write(plan['path'], source=plan['repo'])
            except (common.Refused, common.Usage, OSError, subprocess.SubprocessError) as error:
                if not plan['reopen'] and os.path.lexists(plan['path']):
                    opened.append((plan, None))
                self.warn(f'refused: {plan["repo"]}: {str(error).removeprefix("refused: ")}')
                for done, _ in opened:
                    life.remove_folder(done['path'])
                    self.say(f'removed: {done["path"]}')
                if made_folder:
                    try:
                        os.rmdir(folder)
                    except OSError:
                        pass
                raise common.Refused('nothing was pushed') from error
            opened.append((plan, result))
            self.say(f'opened: {result["branch"]} at {plan["path"]}')
            self.say(f'base: {result["base"]} ({result["start"][:12]}, {result["from"]})')
            for line in result['lines']:
                self.say(line)
        return opened

    def several_done(self, args, work, folder, plans, opened, moving):
        """open --repos, once every path exists: each branch opened pushed (life.first_push), the request started on a
        data root of its own and recorded in the work, the language carried into every path, then the point after_open.
        moving: (request, moves, draft) of several_request."""
        profile = self.profile
        request, moves, draft = moving
        for plan, result in opened:
            for line in life.first_push(plan['path'], profile.remote, profile.programs['git_flow'], result['branch'],
                                        result['resumed'], self.hook_command(),
                                        self.push_command(plan['path'])):  # fmt: skip
                self.say(f'{plan["path"]}: {line}')
        if moves:
            self.start_own(args.request, args.branch, args.start_anyway, draft)
        if request:
            link.record(folder, request)
            self.say(f'request: {request}')
            self.reset_steps(args.request, [plan['path'] for plan, _ in opened])
        if profile.language:
            for plan in plans:
                self.carry_language(plan['path'], label=plan['path'])
        # Every path of the file, reopened or opened, in its order; resumed only when an open resumed.
        self.after_open(work, [(plan['path'], args.branch) for plan in plans],
                        any(result['resumed'] for _, result in opened), args.request)  # fmt: skip
