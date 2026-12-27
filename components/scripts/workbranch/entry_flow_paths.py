"""The paths the git flow opens beside the work branches: the path of a way down (open <branch> --by flow --fix
<work of the fix>: way_down, open_way_down, record_fix, carry_merge; FIX_KEY, the key of its record) and a release
path, a checkout with HEAD detached where a version commit is made (open --release <target> --at <sha>: open_release,
release_fields). open (entry_open) hands them over.

A mixin of entry.Entry, whose methods it calls through self. Used alone, with the folder above ./workbranch/ on
sys.path (nothing runs on import): build the Profile and the Entry, then call:

    import argparse

    from workbranch.entry import Entry
    from workbranch.profile import Profile

    entry = Entry(Profile('/srv/acme/flow.json'), session=None, dry_run=True)
    args = argparse.Namespace(release='qa', at='0123456789ab', fields=None, work=None, repo=None, branch=None,
                             by=None, fix=None, carry=None, repos=None, request=None, resume=False,
                             local_start=False)
    raise SystemExit(entry.open_release(args))
"""

import os

from . import common, leave, life, push, record
from .entry_shared import MERGE_REFUSED, NAME, RELEASE_HEAD

# The caller key open --by flow keeps in the record of a way down: the work of the fix it belongs to, written even
# when the profile's record_keys do not name it (record prints and sets it only when they do).
FIX_KEY = 'fix'


class FlowPaths:
    """The path of a way down and a release path, the paths only the git flow opens."""

    def way_down(self, branch, kind, repo):
        """The branch a way down goes into (its lower branch): the base the git flow gives the branch. Only a branch
        the git flow creates and open does not (check-create --by flow accepts it, --by open refuses it), whose type
        the profile's merge_refused names as a way down when it names it; common.Usage for any other branch,
        common.Refused when the git flow gives no base."""
        git_flow = self.profile.programs['git_flow']
        code, _, why = common.flow(git_flow, 'check-create', '--by', 'flow', '--kind', kind, branch)
        if code == common.EXIT_USAGE:
            raise common.Usage(why)
        refused = None
        if code != 0:
            refused = f'the git flow refuses it ({why})'
        elif common.flow(git_flow, 'check-create', '--by', 'open', '--kind', kind, branch)[0] == 0:
            refused = 'open creates it: open it with no --by'
        else:
            kind_of = push.flow_type(git_flow, branch)
            named = self.profile.merge_refused.get(kind_of, 'down')
            if named != 'down':
                refused = f"it is {MERGE_REFUSED[named]} (the flow's type {kind_of})"
        if refused:
            raise common.Usage(f'only the way down of a fix opens with --by flow: {branch}: {refused}')
        for remote in (self.profile.remote, ''):
            code, said, why = common.flow(git_flow, 'start', '--repo', repo, '--remote', remote, '--kind', kind,
                                          branch)  # fmt: skip
            if code == 0 and said:
                return said.split()[0]
        raise common.Refused(f'the git flow gives no base for {branch}: {why}; nothing was created')

    def open_way_down(self, args):
        """open <branch> --by flow --fix <work> [--carry <sha>] [--resume]: the path of a way down, a branch only the
        git flow creates, in the work <fix>-to-<lower>; its record keeps fix=<work>; pushed at open; --carry starts
        the merge of the sha there, never committed, its conflicts printed. A path that exists on the branch is
        reopened as open reopens one (the merge of --carry not started)."""
        profile = self.profile
        if args.by != 'flow':
            if args.by is None:
                raise common.Usage('--fix and --carry open the way down of a fix: open <branch> --by flow --fix <work>')
            raise common.Usage(f'open --by takes flow, not {args.by!r}')
        if not args.fix:
            raise common.Usage('open --by flow needs --fix <work of the fix>')
        if not NAME.fullmatch(args.fix):
            raise common.Usage(f'not a work name: {args.fix!r}')
        self.check_work_name(args.fix)
        for given, option in ((args.repos, '--repos'), (args.work, '--work'), (args.request, '--request')):
            if given is not None:
                raise common.Usage(f'open --by flow takes no {option}: the way down of a fix opens one path in the '
                                   f'work <fix>-to-<lower>, linked to no request')  # fmt: skip
        repo = self.repository_given(args)
        kind = self.kind_of(repo)
        lower = self.way_down(args.branch, kind, repo)
        work = f'{args.fix}-to-{lower}'
        # The name is built here: the profile's pattern must take it too, or the way down is refused before any write.
        self.check_work_name(work)
        folder = self.work_folder(work)
        path = self.path_in(folder, repo)
        self.check_source(path, repo)
        sha = None
        if args.carry is not None:
            sha = common.rev(repo, args.carry) if args.carry else None
            if sha is None:
                raise common.Refused(f'--carry {args.carry} is no commit of {repo}; nothing was created')
        reopen = os.path.lexists(path) and self.open_record(path, repo, args.branch) is not None
        url, attention = self.remote_url(repo)
        if reopen:
            self.reopen(path, repo)
            self.record_fix(path, args.fix)
            if profile.language:
                self.carry_language(path)
            if sha:
                self.warn(f'attention: --carry {sha[:12]} is not started: {self.relative(path)} was open already')
            self.after_open(work, [(path, args.branch)], False, None)
            return 0
        if attention:
            self.say(attention)
        if self.dry_run:
            self.say(f'dry-run: would open {args.branch} at {path}, cloned from {repo} ({profile.remote} {url}), the '
                     f'way down of {args.fix} into {lower}')  # fmt: skip
            self.record_fix(path, args.fix)
            if sha:
                self.say(f'dry-run: would start the merge of {sha[:12]} (--no-ff --no-commit), left for the session')
            self.after_open(work, [(path, args.branch)], args.resume, None)
            return 0
        result = life.open(
            repo, url, args.branch, path, kind=kind, git_flow=profile.programs['git_flow'],
            hook_command=self.hook_command(),
            remote=profile.remote, session=self.session, resume=args.resume, checks=leave.CHECKS,
            scanner=profile.scanner, env_files_from=repo if profile.env_files else None,
            index_driver=self.index_driver(), local_start=args.local_start or profile.local_start,
            types=profile.types, by='flow', again=self.push_command(path),
        )  # fmt: skip
        record.write(path, source=repo)
        self.say(f'opened: {result["branch"]} at {path}')
        self.say(f'base: {result["base"]} ({result["start"][:12]}, {result["from"]})')
        for line in result['lines']:
            self.say(line)
        self.record_fix(path, args.fix)
        if profile.language:
            self.carry_language(path)
        if sha:
            self.carry_merge(path, sha)
        self.after_open(work, [(path, result['branch'])], result['resumed'], None)
        return 0

    def open_release(self, args):
        """open --release <target> --at <sha> [--work <w>] [--set <key>=<value>...]: a release path, a checkout of the
        repository with HEAD detached at sha and no local branch, where a session completes a version commit; its
        record (the release section) keeps base and flow=<target>, kind=release and the fields given (keys of the
        profile's record_keys). Pushes nothing. Refused when the work exists."""
        profile = self.profile
        target, at = args.release, args.at
        if args.branch is not None:
            raise common.Usage('open --release takes no branch: a release path has none')
        if not at:
            raise common.Usage('open --release needs --at <sha>, the commit to publish')
        for given, option in ((args.by, '--by'), (args.fix, '--fix'), (args.carry, '--carry'), (args.repos, '--repos'),
                              (args.request, '--request')):  # fmt: skip
            if given is not None:
                raise common.Usage(f'open --release takes no {option}: a release path is one checkout, linked to no '
                                   f'request')  # fmt: skip
        for flag, option in ((args.resume, '--resume'), (args.local_start, '--local-start')):
            if flag:
                raise common.Usage(f'open --release takes no {option}')
        if not NAME.fullmatch(target) or push.flow_type(profile.programs['git_flow'], target) != 'permanent':
            raise common.Usage(f'open --release takes a permanent branch of the git flow: {target!r}')
        fields = self.release_fields(args.fields or [])
        repo = self.repository_given(args)
        work = args.work or f'release-{target}'
        self.check_work_name(work)
        folder = self.work_folder(work)
        if os.path.lexists(folder):
            raise common.Refused(f'{work} is open already: publish it or discard it')
        path = os.path.join(folder, self.path_name(repo))
        url, attention = self.remote_url(repo)
        if attention:
            self.say(attention)
        if self.dry_run:
            self.say(f'dry-run: would open a release path at {path}, cloned from {repo} ({profile.remote} {url}), '
                     f'HEAD detached at {at}, for {target}')  # fmt: skip
            self.say(f'dry-run: would record flow={target} kind={record.RELEASE_KIND}'
                     + ''.join(f' {key}={value}' for key, value in fields.items()))  # fmt: skip
            self.after_open(work, [(path, RELEASE_HEAD)], False, None, release=target)
            return 0
        result = life.open_release(
            repo, url, at, path, target=target, hook_command=self.hook_command(), remote=profile.remote,
            session=self.session, checks=leave.CHECKS, scanner=profile.scanner,
            env_files_from=repo if profile.env_files else None, index_driver=self.index_driver(), fields=fields,
        )  # fmt: skip
        record.write(path, source=repo)
        self.say(f'opened: a release path for {target} at {path}')
        self.say(f'head: {result["sha"]} (detached, no branch; it pushes nothing: its publication does)')
        for line in result['lines']:
            self.say(line)
        for key, value in fields.items():
            self.say(f'recorded: {key}={value}')
        if profile.language:
            self.carry_language(path)
        self.after_open(work, [(path, RELEASE_HEAD)], False, None, release=target)
        return 0

    def release_fields(self, words):
        """The fields --set gives a release path: {key: value} from <key>=<value> words, each key one of the
        profile's record_keys, given once, with a value; common.Usage otherwise."""
        fields = {}
        for word in words:
            key, eq, value = word.partition('=')
            if key not in self.profile.record_keys:
                named = ', '.join(self.profile.record_keys) or 'none'
                raise common.Usage(f"--set takes a key of the profile's record_keys ({named}), not {key!r}")
            if key in record.KEYS or key in record.RELEASE_KEYS:
                raise common.Usage(f'--set {key}: open --release records it itself')
            if not eq or not value:
                raise common.Usage(f'--set {key} needs a value: --set {key}=<value>')
            if key in fields:
                raise common.Usage(f'--set {key} is given twice')
            fields[key] = value
        return fields

    def record_fix(self, path, fix):
        """Records the work of the fix a way down belongs to (fix=<work>, a caller key, the profile's record_keys
        or not); dry-run: says it would."""
        if self.dry_run:
            self.say(f'dry-run: would record fix={fix}')
            return
        profile = self.profile
        if FIX_KEY not in record.keys():
            record.configure((*profile.record_keys, FIX_KEY), profile.legacy_record, write=True, say=self.warn,
                             scanner=profile.scanner)  # fmt: skip
        record.write(path, **{FIX_KEY: fix})
        self.say(f'fix: {fix}')

    def carry_merge(self, path, sha):
        """Starts the merge of sha in the path, never committed, and prints it and its conflicts; common.Refused,
        the path left open, when the merge could not start."""
        try:
            conflicts = life.carry(path, sha)
        except common.Refused as error:
            raise common.Refused(f'{error}; {self.relative(path)} is open, with no merge started') from error
        self.say(f'carry: {sha[:12]} merged, not committed: the session finishes the merge in {self.relative(path)}')
        for name in conflicts:
            self.say(f'conflict: {name}')
