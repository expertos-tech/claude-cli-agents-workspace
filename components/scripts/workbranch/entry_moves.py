"""The moves of the index beside a start: repair, drop and archive, each a transition commit on a data root of its
own, or, with a data root kept in the work repository, a commit of a work branch path (branch_move) in the work given
or in a work opened for it and removed again when it commits nothing (operation_path, move_in_path, drop_opened;
repair_in_branch, archive_in_branch; item_slug names the branch of such a work).

A mixin of entry.Entry, whose methods it calls through self. Used alone, with the folder above ./workbranch/ on
sys.path (nothing runs on import): build the Profile and the Entry, then call
it inside own_clone(), as ./workbranch.py runs repair, drop and archive:

    import argparse

    from workbranch.entry import Entry
    from workbranch.profile import Profile

    entry = Entry(Profile('/srv/acme/flow.json'), session=None, dry_run=True)
    with entry.own_clone():
        entry.repair(argparse.Namespace(name='invoice-total', reason='step2 was never done', work=None))
"""

import datetime
import os
import re

from . import common, inbranch, leave, life, link, record, requests, transition
from .entry_shared import MERGE_REFUSED


def item_slug(name):
    """The kebab-case slug of an item name for a branch: lowercase, every other character a '-', none doubled or at
    an end."""
    return re.sub(r'-+', '-', re.sub(r'[^a-z0-9]', '-', name.lower())).strip('-') or 'item'


class Moves:
    """repair, drop and archive, and the work branch path a move of the index is committed in."""

    def branch_move(self, path, title, operation, checks, body, index_py, nothing=None, again=None):
        """One move of the index of a data root kept in the work repository, a commit of the work branch at path
        (inbranch.commit), its lines printed. again: the command a person runs again once the files of the move not
        committed in the path are committed or restored; its refusal then names the path (as shown, relative to the
        root). Returns what inbranch.commit returned."""
        data = self.profile.data_root
        branch = record.branch_of(path)
        place = (self.relative(path), again) if again else None
        done = inbranch.commit(path, data['rel'], branch, title, operation, index_py, body=body, checks=checks,
                               agent_marker=self.agent, index_args=self.profile.index_args, say=self.warn,
                               place=place)  # fmt: skip
        if done is None:
            self.say(nothing or f'nothing to move: {title}')
            return None
        self.wrote = True
        if done['said']:
            self.say(done['said'])
        self.say(f'{done["title"]}: {done["sha"][:12]} committed in {branch}')
        return done

    def operation_path(self, given, branch):
        """The work branch path a move of a data root kept in the work repository is committed in, as (path, opened):
        the work given (--work; a path of the root, on a branch of a work type the profile's merge_refused does not
        name); else the work that holds a path on branch; else a new work opened on branch, not pushed (opened True:
        a refusal removes it). An open path is fetched first. common.Refused when it cannot."""
        after = 'nothing was changed'
        if given:
            path = self.work_path(given)
        else:
            work = self.work_on(branch)
            path = self.work_path(work) if work else None
        if path is None:
            root = self.profile.root
            work = self.default_work(branch)
            self.check_work_name(work)
            folder = self.work_folder(work)
            path = self.path_in(folder, root)
            url, _ = self.remote_url(root)
            life.open(
                root, url, branch, path, kind=self.kind_of(root), git_flow=self.profile.programs['git_flow'],
                hook_command=self.hook_command(), remote=self.profile.remote, session=self.session,
                checks=leave.CHECKS, scanner=self.profile.scanner, index_driver=self.index_driver(),
                types=self.profile.types, push_first=False,
            )  # fmt: skip
            record.write(path, source=root)
            self.say(f'opened: {branch} at {path}')
            return path, True
        rec = record.read(path)
        if rec['branch'] is None:
            raise common.Refused(f'{path} is {MERGE_REFUSED["release"]}: a move of the index goes in a work branch; '
                                 f'{after}')  # fmt: skip
        self.merge_type_refused(rec['branch'], after)
        if not os.path.isdir(os.path.join(path, self.profile.data_root['rel'])):
            raise common.Refused(f'{path} holds no data root {self.profile.data_root["rel"]}/: a move of the index '
                                 f'goes in a path of {self.profile.root}; {after}')  # fmt: skip
        why = life.unfetched(path, self.profile.remote)
        if why:
            raise common.Refused(f'{path}: {self.profile.remote} could not be fetched: {why}; {after}')
        return path, False

    def drop_opened(self, path):
        """Removes a path opened for a move of the index that committed nothing (nothing was pushed from it)."""
        folder = os.path.dirname(path)
        life.remove_folder(path)
        self.remove_if_empty(folder)
        self.warn(f'removed: {path} (opened for it, nothing pushed)')

    def move_in_path(self, given, branch, title, build, body='', nothing=None, again=None):
        """A move of a data root kept in the work repository (a drop, an archive, a repair) in the path operation_path
        gives: build(index_py, data) -> (operation, checks) on that path's data root; then pushed, with the path and
        the next step said. again: as branch_move's. A refusal removes a path opened for it (nothing was pushed).
        Returns what inbranch.commit returned."""
        path, opened = self.operation_path(given, branch)
        index_py = self.path_index(path, 'nothing was changed')
        operation, checks = build(index_py, os.path.normpath(os.path.join(path, self.profile.data_root['rel'])))
        try:
            done = self.branch_move(path, title, operation, checks, body, index_py, nothing, again)
        except (common.Refused, common.Usage):
            if opened:
                self.drop_opened(path)
            raise
        if opened and done is None:
            self.drop_opened(path)
            return None
        if opened:
            branch_now = record.branch_of(path)
            for line in life.first_push(path, self.profile.remote, self.profile.programs['git_flow'], branch_now,
                                        False, self.hook_command(), self.push_command(path)):  # fmt: skip
                self.say(line)
        elif done is not None:
            self.send_or_say(path)
        self.say(f'path: {self.relative(path)}')
        if done is not None:
            self.say(f'next: take {record.branch_of(path)} into its base through the merge (the base holds it only '
                     f'then)')  # fmt: skip
        return done

    def repair(self, args):
        """repair: the transition commit that moves a request in the delivered status with a step not done back to the
        in-progress status, its reason in the body and in the history entry of the move; then its next step."""
        data, statuses, index_py = self.profile.requests_layout()
        name = self.request_name(args.name)
        reason = ' '.join((args.reason or '').split())
        if not reason:
            raise common.Usage('repair needs --reason <text>: why the request goes back to work')
        spec = f'request:{name}'
        title = f'chore(requests): repair {name}'
        if data['in'] == 'work':
            return self.repair_in_branch(name, reason, args.work)
        if args.work:
            raise common.Usage('--work: only a data root kept in the work repository moves in a work')

        def checks(copy):
            """The checks of a repair on the copy of the data root."""
            return requests.repair_problems(index_py, copy, name, where=self.where(), statuses=statuses,
                                            index_args=self.profile.index_args)  # fmt: skip

        if self.dry_run:
            problems = self.data_problems(checks)
            if problems:
                raise transition.refusal(f'{title}: nothing would be committed', problems)
            self.say(f'dry-run: would commit {title} on {self.where()}: {spec} {statuses.delivered} -> '
                     f'{statuses.doing}')  # fmt: skip
            return 0
        operation = requests.repair_operation(index_py, data['abs'], spec, statuses.doing, reason,
                                              self.profile.index_args)  # fmt: skip
        if self.transition(title, operation, checks, body=f'- reason: {reason}') is None:
            return 0
        self.say(f'repaired: {spec} {statuses.delivered} -> {statuses.doing}')
        _, left, said = requests.steps_left(index_py, data['abs'], spec, self.profile.index_args)
        if left:
            step_id, _, status = left[0].partition(' ')
            self.say(
                f'next {self.profile.steps.unit if self.profile.steps else "step"} of {spec}: {step_id} ({status})'
            )
        else:
            self.warn(f'attention: the next step of {spec} cannot be read: {said or "no step left"}')
        self.say_request(name, statuses.doing, f'in progress again); {self.open_line(name)}, a new work branch')
        return 0

    def repair_in_branch(self, name, reason, given):
        """repair with a data root kept in the work repository: the commit of the repair in a work branch (--work, else
        the work of fix/repair-<name>), pushed; the base gets it with that branch's merge."""
        _, statuses, _ = self.profile.requests_layout()
        spec, title = f'request:{name}', f'chore(requests): repair {name}'
        branch = f'fix/repair-{item_slug(name)}'
        if self.dry_run:
            self.say(f'dry-run: would commit {title} in {given or branch}: {spec} {statuses.delivered} -> '
                     f'{statuses.doing}')  # fmt: skip
            return 0
        found = {}

        def build(index_py, data):
            """The repair's operation and checks on the data root of the path."""
            found.update(index_py=index_py, data=data)

            where = inbranch.head_branch(data) or 'the work branch'

            def checks(copy):
                """The checks of a repair on the copy of the branch's data root."""
                return requests.repair_problems(index_py, copy, name, where=where, statuses=statuses,
                                                index_args=self.profile.index_args)  # fmt: skip

            operation = requests.repair_operation(index_py, data, spec, statuses.doing, reason,
                                                  self.profile.index_args)  # fmt: skip
            return operation, checks

        if self.move_in_path(given, branch, title, build, body=f'- reason: {reason}', again='the repair') is None:
            return 0
        self.say(f'repaired: {spec} {statuses.delivered} -> {statuses.doing}')
        _, left, said = requests.steps_left(found['index_py'], found['data'], spec, self.profile.index_args)
        if left:
            step_id, _, status = left[0].partition(' ')
            unit = self.profile.steps.unit if self.profile.steps else 'step'
            self.say(f'next {unit} of {spec}: {step_id} ({status})')
        else:
            self.warn(f'attention: the next step of {spec} cannot be read: {said or "no step left"}')
        self.say_request(name, statuses.doing, f'in progress again, once that branch is merged); '
                                               f'{self.open_line(name)}, a new work branch')  # fmt: skip
        return 0

    def drop(self, args):
        """drop: the transition commit that moves a request in to do, or a plan in its first status, to the status of a
        drop, through the index program's drop, its reason and substitute (both optional) in its body and in the
        history entry of the move (reason, by)."""
        data, statuses, index_py = self.profile.requests_layout()
        if not statuses.dropped:
            raise common.Usage('the profile requests name no dropped status')
        kind, name = requests.item_form(
            args.name, ('request', 'plan'),
            unknown=f'drop takes a request or a plan (request:<name>, plan:<name>): {args.name!r}',
        )  # fmt: skip
        if kind == 'plan' and not statuses.planning:
            raise common.Usage('the profile requests name no planning status: plans are not dropped')
        readme = self.profile.readme_text()
        reason = ' '.join((args.reason or '').split())
        by = self.request_name(args.substitute) if args.substitute else ''
        body = '\n'.join([*([f'- reason: {reason}'] if reason else []), *([f'- substitute: {by}'] if by else [])])
        spec = f'{kind}:{name}'
        if data['in'] != 'work':
            if args.work:
                raise common.Usage('--work: only a data root kept in the work repository moves in a work')
            self.data_top()
        if kind == 'request':
            works = link.recording(self.profile.works, f'{self.request_prefix()}/{name}.md')
            if works:
                work = works[0]
                raise common.Refused(f'request:{name} is recorded by the work {work}: a drop never deletes the work '
                                     f'of a session: close its work first (discard {work}), then drop')  # fmt: skip

        def checks(copy):
            """The checks of a drop on the copy of the data root."""
            return requests.drop_problems(index_py, copy, spec, where=self.where(), close_hint='discard <work>',
                                          archive_command='an archive', statuses=statuses,
                                          index_args=self.profile.index_args)  # fmt: skip

        title, told = f'chore({kind}s): drop {name}', []
        if data['in'] == 'work':
            if self.dry_run:
                self.say(f'dry-run: would commit {title} in {args.work or f"docs/drop-{item_slug(name)}"}')
                return 0

            def build(index_py, root):
                """The drop's operation and checks on the data root of the path."""

                def in_branch(copy):
                    """The checks of a drop on the copy of the branch's data root."""
                    return requests.drop_problems(index_py, copy, spec, where='the work branch',
                                                  close_hint='discard <work>', archive_command='an archive',
                                                  statuses=statuses, index_args=self.profile.index_args)  # fmt: skip

                operation = requests.drop_operation(index_py, root, spec, statuses.dropped, reason, by,
                                                    self.profile.index_args, readme, told)  # fmt: skip
                return operation, in_branch

            with self.saying(told):
                self.move_in_path(args.work, f'docs/drop-{item_slug(name)}', title, build, body=body, again='drop')
            return 0

        def tried(copy):
            """The checks of a drop, then the index program's own dry run of it, both on the copy."""
            problems = checks(copy)
            if not problems:
                told[:], problems = requests.drop_dry_run(index_py, copy, spec, reason, by, self.profile.index_args)
            return problems

        if self.dry_run:
            problems = self.data_problems(tried)
            if problems:
                raise transition.refusal(f'{title}: nothing would be committed', problems)
            self.say(f'dry-run: would commit {title} on {self.where()}')
            self.say_lines(told)
            return 0
        operation = requests.drop_operation(index_py, data['abs'], spec, statuses.dropped, reason, by,
                                            self.profile.index_args, readme, told)  # fmt: skip
        with self.saying(told):
            self.transition(title, operation, checks, body=body)
        return 0

    def archive(self, args):
        """archive: the transition commit that moves to the archive the requests and plans in a final status."""
        data, statuses, index_py = self.profile.requests_layout()
        options = ['--plans'] if args.plans else ['--requests'] if args.requests else []
        if args.days is not None and args.days < 0:
            raise common.Usage(f'archive --days: a whole number of days: {args.days}')
        readme = self.profile.readme_text()
        if data['in'] == 'work':
            return self.archive_in_branch(args, options, readme)
        if args.work:
            raise common.Usage('--work: only a data root kept in the work repository moves in a work')
        self.data_top()
        if self.dry_run:
            days = ['--days', str(args.days)] if args.days is not None else []
            done = transition.index_run(index_py, data['abs'], *self.profile.index_args, '--dry-run', 'archive',
                                        *options, *days)  # fmt: skip
            if done.returncode != 0:
                said = (done.stdout + done.stderr).strip().removeprefix('refused: ').removeprefix('error: ')
                raise common.Refused(f'index archive refused: {said}')
            moves = requests.archive_moves(done.stdout, requests.archive_finals(statuses))
            if not moves:
                self.say('dry-run: nothing to archive')
                return 0
            counts = [sum(1 for spec, *_ in moves if spec.startswith(f'{kind}:')) for kind in ('request', 'plan')]
            self.say(f'dry-run: would commit {requests.archive_title(*counts)} on {self.where()}, from what this '
                     'repository holds:')  # fmt: skip
            for spec, was, now, _ in moves:
                self.say(f'  {spec} {was} -> {now}')
            self.say_lines(requests.lines_said(done.stdout))
            return 0
        told = []
        operation = requests.archive_operation(index_py, data['abs'], statuses, options, args.days,
                                               self.profile.index_args, readme, told)  # fmt: skip
        with self.saying(told):
            self.transition('chore(archive): archive', operation, None, nothing='nothing to archive')
        return 0

    def archive_in_branch(self, args, options, readme):
        """archive with a data root kept in the work repository: its commit in a work branch (--work, else the work
        of chore/archive-<yyyy-mm-dd>), pushed; the base gets it with that branch's merge."""
        _, statuses, _ = self.profile.requests_layout()
        branch = f'chore/archive-{datetime.date.today().isoformat()}'
        if self.dry_run:
            self.say(f'dry-run: would commit chore(archive): archive in {args.work or branch}')
            return 0
        told = []

        def build(index_py, data):
            """The archive's operation on the data root of the path (no checks: it archives what it finds)."""
            operation = requests.archive_operation(index_py, data, statuses, options, args.days,
                                                   self.profile.index_args, readme, told)  # fmt: skip
            return operation, None

        with self.saying(told):
            self.move_in_path(args.work, branch, 'chore(archive): archive', build, nothing='nothing to archive',
                              again='archive')  # fmt: skip
        return 0
