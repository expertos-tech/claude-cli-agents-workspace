"""release: the moves of the requests a publication reached to a released status of the profile: one transition
commit on a data root of its own (release_commit, with the commits of the checkout taken first, take_checkout), the
moves written and staged in a release path (release_stage, release_stage_path), or a version commit checked
(release_check); the line of each request that stays (release_left). EXIT_NOTHING: the exit when no request is reached.

A mixin of entry.Entry, whose methods it calls through self. Used alone, with the folder above ./workbranch/ on
sys.path (nothing runs on import): build the Profile and the Entry, then call
it inside own_clone(), as ./workbranch.py runs release with no --stage or --check:

    import argparse

    from workbranch.entry import Entry
    from workbranch.profile import Profile

    entry = Entry(Profile('/srv/acme/flow.json'), session=None, dry_run=True)
    with entry.own_clone():
        entry.release(argparse.Namespace(status='qa', at='billing-api=0123456789ab', stage=None, check=None))
"""

import fnmatch
import os

from . import common, life, requests, transition

# The exit of release when no request is reached (nothing moved, nothing committed or staged).
EXIT_NOTHING = 3


class Release:
    """release, the moves of the requests a publication reached."""

    def release(self, args):
        """release: the moves of the requests a publication reached (--at), to a released status of the profile: a
        transition commit (a data root of its own), the moves staged in a release path (--stage, a data root inside
        the work repository), or the check of a commit that carries them (--check). Exit 3 when nothing is reached."""
        data, statuses, index_py = self.profile.requests_layout()
        status = args.status
        if status not in statuses.released:
            raise common.Usage(f'release takes a status after {statuses.delivered} of the profile: '
                               f'{", ".join(statuses.released) or "none"}; not {status}')  # fmt: skip
        if args.stage and data['in'] == 'own':
            raise common.Usage('--stage: the data root is in a repository of its own, where release commits the '
                               'moves itself')  # fmt: skip
        if args.check:
            return self.release_check(args, data, index_py, status)
        if data['in'] == 'own':
            return self.release_commit(args, data, index_py, status)
        if not args.stage:
            raise common.Usage('the data root is inside the work repository: release stages the moves in a release '
                               'path, --stage <path>')  # fmt: skip
        return self.release_stage(args, data, index_py, status)

    def release_stage_path(self, given):
        """(the top of the checkout --stage names, its index program): the path's own copy of the profile's index
        program when that program lies in the root, as merged reads a path; common.Usage for a path that is no top of a
        git work tree or holds no data root."""
        data = self.profile.data_root
        top, _ = transition.locate(os.path.abspath(given), os.path.join(os.path.abspath(given), data['rel']))
        return top, self.path_index(top, 'nothing was staged')

    def release_left(self, left):
        """Prints the line of each request that stays."""
        for spec, why in left:
            self.say(f'{spec} stays: {why}')

    def release_commit(self, args, data, index_py, status):
        """release with a data root in a repository of its own: one transition commit of the moves alone, made from
        what HEAD holds (transition_from_head), another session's change not committed there kept on disk; pushed."""
        nothing = f'nothing reached: no request moves to {status}'
        if self.dry_run:
            specs, left = requests.reached(index_py, data['abs'], status, args.at, self.profile.index_args)
            self.release_left(left)
            if not specs:
                self.say(f'dry-run: {nothing}')
                return EXIT_NOTHING
            self.say(f'dry-run: would commit {requests.release_title(len(specs), status)} on {self.where()}, from '
                     'what this repository holds:')  # fmt: skip
            for spec in specs:
                self.say(f'  {spec} -> {status}')
            return 0
        told = {'left': [], 'moved': []}

        def operation_on(copy):
            """The moves made on a copy of the data root at the commit they sit on, reached read there."""
            return requests.release_operation(index_py, copy, status, args.at, told, self.profile.index_args,
                                              read=data['abs'])  # fmt: skip

        title = f'chore(requests): promote requests to {status}'
        if self.in_clone:
            statuses = self.profile.statuses
            before = [statuses.delivered, *statuses.released[: statuses.released.index(status)]]
            prefix = f'{transition.prefix_of(self.data_top()[1])}{statuses.requests}'
            self.take_checkout(self.shown[0], self.shown[1], self.data_branch(), [f'{prefix}/{s}/*.md' for s in before])
        done = self.transition_from_head(title, None, operation_on, nothing=nothing)
        self.release_left(told['left'])
        if done is None:
            return EXIT_NOTHING
        for spec, was in told['moved']:
            self.say(f'promoted: {spec} {was} -> {status}')
        return 0

    def take_checkout(self, clone, top, branch, patterns):
        """Before a release made in a temporary clone of the remote (own_clone, clone): the commits of the checkout top
        on branch that the clone lacks, taken into it when every path they change matches one of patterns (globs
        relative to the repository: the files of the requests the release moves), so the move carries the person's
        edits of those files: fetched from top, then a fast-forward, or a merge "Merge the commits of the checkout of
        <data>/ into <branch>: the request files the move takes" with the profile's index merge driver; one line saying
        how many. Anything else takes nothing (top on another branch, nothing the clone lacks, a path of another file).
        common.Refused when they do not merge: the merge undone, nothing moved."""
        name = os.path.basename(self.profile.data_root['abs'])
        if common.out(top, 'symbolic-ref', '-q', '--short', 'HEAD', check=False) != branch:
            return
        head = common.rev(top, 'HEAD')
        if head is None or common.git(clone, 'fetch', '-q', '--no-tags', top, f'refs/heads/{branch}',
                                      check=False).returncode != 0:  # fmt: skip
            return
        before = common.rev(clone, 'HEAD')
        if common.rev(clone, head) is None or common.is_ancestor(clone, head, before):
            return
        base = common.out(clone, 'merge-base', before, head, check=False)
        changed = common.out(clone, 'diff', '--name-only', base, head, check=False).splitlines() if base else ['']
        if not all(any(fnmatch.fnmatchcase(path, pattern) for pattern in patterns) for path in changed):
            return
        if common.is_ancestor(clone, before, head):
            done = common.git(clone, 'merge', '-q', '--ff-only', head, check=False)
        else:
            if self.index_driver():
                life.configure_index_driver(clone, *self.index_driver())
            message = f'Merge the commits of the checkout of {name}/ into {branch}: the request files the move takes'
            done = common.git(clone, 'merge', '-q', '-m', message, head, check=False)
        if done.returncode != 0:
            common.git(clone, 'merge', '--abort', check=False)
            raise common.Refused(f'the commits of the checkout of {name}/ on the files this move takes do not merge '
                                 f'with {branch}: nothing moved')  # fmt: skip
        count = common.out(clone, 'rev-list', '--count', f'{before}..{head}')
        self.say(f'with the commits of the checkout of {name}/ on the files it moves: {count} (git -C {top} log '
                 f'{before}..{head})')  # fmt: skip

    def release_stage(self, args, data, index_py, status):
        """release --stage <path>: the moves written and staged in the release path, for its version commit."""
        path, index_py = self.release_stage_path(args.stage)
        root = os.path.join(path, data['rel'])
        if self.dry_run:
            specs, left = requests.reached(index_py, root, status, args.at, self.profile.index_args)
            self.release_left(left)
            if not specs:
                self.say(f'dry-run: nothing reached: no request moves to {status}')
                return EXIT_NOTHING
            for spec in specs:
                self.say(f'dry-run: would stage {spec} -> {status} in {path}')
            return 0
        moved, left = requests.stage_release(path, data['rel'], index_py, status, args.at, self.profile.index_args)
        self.release_left(left)
        if not moved:
            self.say(f'nothing reached: no request moves to {status}; nothing was staged')
            return EXIT_NOTHING
        for spec, was in moved:
            self.say(f'staged: {spec} {was} -> {status}')
        self.say(f'{requests.release_title(len(moved), status)}: staged in {path} for its version commit')
        return 0

    def release_check(self, args, data, index_py, status):
        """release --check <commit>: refused unless the commit changes in its data root exactly the moves of the
        requests reached on its parent."""
        if args.stage:
            path, index_py = self.release_stage_path(args.stage)
            root = os.path.join(path, data['rel'])
        else:
            root = data['abs']
        sha = common.rev(root, args.check)
        if not sha:
            raise common.Usage(f'--check: not a commit: {args.check}')
        parents = common.out(root, 'rev-list', '--parents', '-n', '1', sha).split()[1:]
        if len(parents) != 1:
            raise common.Refused(f'--check: {sha[:12]} is {"a merge" if parents else "a root commit"}: a release is '
                                 'judged on its one parent')  # fmt: skip
        specs, left = requests.reached(index_py, root, status, args.at, self.profile.index_args, rev=parents[0])
        self.release_left(left)
        if not specs:
            prefix = common.out(root, 'rev-parse', '--show-prefix').strip()
            changed = common.out(root, 'diff-tree', '-r', '--name-only', '--no-commit-id', parents[0], sha, '--',
                                 f':(top){prefix or "."}').splitlines()  # fmt: skip
            if changed:
                raise transition.refusal(f'{sha[:12]} is not the release to {status}: no request was reached, and it '
                                         'changes the data root', changed)  # fmt: skip
            self.say(f'release: ok {sha[:12]}: no request reached, the data root unchanged')
            return 0
        done = transition.index_run(index_py, root, *self.profile.index_args, 'shape', sha, *specs, '--to', status,
                                    '--root-only')  # fmt: skip
        if done.returncode != 0:
            problems = (done.stdout + done.stderr).strip().splitlines() or [f'index shape: exit {done.returncode}']
            raise transition.refusal(f'{sha[:12]} is not exactly the release of {len(specs)} requests to {status}',
                                     problems)  # fmt: skip
        self.say(done.stdout.strip())
        return 0
