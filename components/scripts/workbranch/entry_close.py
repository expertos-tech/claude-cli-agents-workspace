"""The end of a work: close (folder_losses, holds_no_path, remove_empty, still_in_progress, delete_merged), held,
discard with its request put back (to_put_back, in_work, put_back_in_branch, say_base_doing, put_back_or_stop,
put_back), and start-over (start_over_paths, start_over_marks, start_over_ready, started_over).

A mixin of entry.Entry, whose methods it calls through self. Used alone, with the folder above ./workbranch/ on
sys.path (nothing runs on import): build the Profile and the Entry, then call:

    import argparse

    from workbranch.entry import Entry
    from workbranch.profile import Profile

    entry = Entry(Profile('/srv/acme/flow.json'), session=None, dry_run=True)
    raise SystemExit(entry.close(argparse.Namespace(work='invoice-total')))
"""

import contextlib
import datetime
import fnmatch
import os
import shutil

from . import common, life, link, record, requests, transition
from .entry_shared import RELEASE_HEAD


class Close:
    """close, held, discard and start-over."""

    def delete_merged(self, folder):
        """Deletes the merged branches a close left to do beside the folder, the pushes made from the source of each
        URL (the repository its path was cloned from, kept with them; none known, or no longer there: the root), and,
        once a branch is gone from the remote, its tracking ref in that source; returns whether all went."""
        all_gone = True
        sources = life.pending_sources(folder)
        for url, branch, sha in life.pending_deletions(folder):
            if self.dry_run:
                self.say(f'dry-run: would delete {branch} on the remote (merged at {sha[:12]})')
                continue
            source = sources.get(url)
            if not source or not os.path.isdir(source):
                source = self.profile.root
            deleted, line = life.delete_remote_branch(source, url, branch, self.profile.programs['git_flow'], sha=sha)
            self.say(line)
            failed = life.delete_tracking_ref(source, url, self.profile.remote, branch) if deleted else None
            if failed:
                self.warn(f'attention: {self.profile.remote}/{branch} could not be deleted in {source}: it stays; run '
                          f'the close again:\n{failed}')  # fmt: skip
                deleted = False
            all_gone = all_gone and deleted
        if all_gone and not self.dry_run:
            life.forget_deletions(folder)
        return all_gone

    def folder_losses(self, work, paths):
        """The entries of a work folder a removal would lose beside its paths, in name order, each "<name>: not a
        work branch path": with the profile's work_files, every entry that is no path of the work, not its .request
        and matches none of the globs; [] with no work_files in the profile."""
        globs = self.profile.work_files
        if globs is None:
            return []
        folder = self.work_folder(work)
        own = {os.path.basename(path) for path in paths} | {link.RECORD}
        return [f'{name}: not a work branch path' for name in sorted(os.listdir(folder))
                if name not in own and not any(fnmatch.fnmatchcase(name, glob) for glob in globs)]  # fmt: skip

    @staticmethod
    def holds_no_path(folder):
        """Whether a work folder that is there holds no work branch path (what an open cut short leaves)."""
        return os.path.isdir(folder) and not any(
            os.path.lexists(os.path.join(folder, name, '.git')) for name in os.listdir(folder)
        )

    def remove_empty(self, work, word):
        """close and discard of a work folder with no work branch path: removed, its line "<word>: <work>", with no
        point run, when it holds only the component's own .request and files of the profile's work_files;
        common.Refused naming each other entry, with or without work_files, and for a link in the place of the folder,
        which is never followed."""
        folder = self.work_folder(work)
        if os.path.islink(folder):
            raise common.Refused(f'{folder} is a link, not a work folder: it is not followed; {work} was not {word}')
        globs = self.profile.work_files or []
        beside = [name for name in sorted(os.listdir(folder)) if name != link.RECORD
                  and not any(fnmatch.fnmatchcase(name, glob) for glob in globs)]  # fmt: skip
        if beside:
            raise common.Refused('\n'.join([f'refused: {work} was not {word}: {folder} holds no work branch path, and '
                                            'this would be lost:', *(f'  - {name}' for name in beside)]))  # fmt: skip
        if word == 'discarded':
            self.put_back_or_stop(work, self.to_put_back(work))
        # Read before the folder, and its .request, go.
        request = self.request_of(work)
        if self.dry_run:
            self.say(f'dry-run: would remove {folder}')
        elif not life.remove_folder(folder):
            raise common.Refused(f'{folder} could not be removed in full: run the command again')
        else:
            self.say(f'{word}: {work}')
        attention = self.still_in_progress(request) if word == 'closed' else None
        if attention:
            self.warn(attention)
        if life.pending_deletions(folder):
            return 0 if self.delete_merged(folder) else 1
        return 0

    def still_in_progress(self, name):
        """The attention line of a closed work whose request is still in doing, or None (no request, no requests in
        the profile, or an index that cannot say)."""
        if not name:
            return None
        try:
            _, statuses, _ = self.profile.requests_layout()
            status = self.show(f'request:{name}').get('status')
        except (common.Refused, common.Usage):
            return None
        if status != statuses.doing:
            return None
        return (f'attention: request:{name} is still in progress ({statuses.doing}): merged records its merge; until '
                'then status lists it as stale')  # fmt: skip

    def close(self, args):
        """close: the work removed when nothing would be lost, its merged branch deleted on the remote, with its
        tracking ref in the repository it was cloned from."""
        folder = self.work_folder(args.work)
        if not os.path.isdir(folder):
            if life.pending_deletions(folder):
                self.delete_merged(folder)
                return 0
            raise common.Refused(f'no work {args.work} in {self.profile.works}')
        if self.holds_no_path(folder):
            return self.remove_empty(args.work, 'closed')
        paths = self.work_paths(args.work)
        gots = [(path, life.close(path, self.profile.remote, refresh=not self.dry_run)) for path in paths]
        beside = self.folder_losses(args.work, paths)
        if beside or any(got['lose'] for _, got in gots):
            lines = [f'refused: closing {args.work} would lose (nothing was closed):']
            for path, got in gots:
                if len(paths) == 1:
                    lines += [f'  - {reason}' for reason in got['lose']]
                elif got['lose']:
                    lines += [f'  {path}:', *(f'    - {reason}' for reason in got['lose'])]
            lines += [f'  - {reason}' for reason in beside]
            raise common.Refused('\n'.join(lines))
        pairs = [(path, record.judged(path) or RELEASE_HEAD) for path in paths]
        # Read before the folder, and its .request, go.
        request = self.request_of(args.work)
        if self.dry_run:
            self.before_close(args.work, pairs)
            self.say(f'dry-run: would remove {folder}')
            for _, got in gots:
                for _, branch in got['delete']:
                    self.say(f'dry-run: would delete {branch} on the remote (it is merged)')
            attention = self.still_in_progress(request)
            if attention:
                self.warn(attention)
            return 0
        sources, deletions = {}, []
        for path, got in gots:
            source = record.read(path).get('source')
            for url, branch in got['delete']:
                sources[url] = source
                deletions.append((url, branch, got['sha']))
        if deletions and not life.remember_deletions(folder, deletions, sources):
            raise common.Refused(f'the deletions to do could not be kept beside {folder}: nothing was closed')
        self.before_close(args.work, pairs)
        if not life.remove_folder(folder):
            raise common.Refused(f'{folder} could not be removed in full: run close again')
        self.say(f'closed: {args.work}')
        attention = self.still_in_progress(request)
        if attention:
            self.warn(attention)
        return 0 if self.delete_merged(folder) else 1

    def held(self, args):
        """held: records in the record of the path named the commit of its base that holds its branch's change
        through another commit (a squash merge), and the commit the branch is at now: close counts the branch in its
        base while it stays there (life.held_tip). common.Usage for a sha that names no commit of the repository;
        common.Refused for a release path (no branch)."""
        path = self.work_path(args.work)
        branch = record.branch_of(path)
        if branch is None:
            raise common.Refused(f'{path} is a release path: it has no branch a base could hold')
        sha = None if args.sha.startswith('-') else common.rev(path, args.sha)
        if not sha:
            raise common.Usage(f'not a commit of the repository at {path}: {args.sha}')
        tip = common.rev(path, f'refs/heads/{branch}')
        if self.dry_run:
            self.say(f'dry-run: would record held: {path} {sha[:12]} ({branch} at {tip[:12]})')
            return 0
        record.write(path, **{'held': sha, 'held-tip': tip})
        self.say(f'held: {path} {sha[:12]}')
        return 0

    def to_put_back(self, work):
        """The request of a work a discard puts back, judged before anything is deleted, or None: no request, or one
        whose file is no longer in the doing folder (it moved on, or was moved or deleted by hand), left as it is, one
        line. common.Refused, naming the file and the index status, when its file is in that folder and the index does
        not say doing, or a file of its name is in the to do folder already: nobody could put it back once its work is
        gone."""
        name = self.request_of(work)
        if not name:
            return None
        data, statuses, index_py = self.profile.requests_layout()
        code, item, said = requests.show(index_py, data['abs'], f'request:{name}', self.profile.index_args)
        status = item.get('status') if code == 0 else None
        held = f'is in {status} in the index' if code == 0 else f'is not in the index ({said})'
        files = requests.file_templates(statuses, self.profile.index_config)
        file, back = (files[key].replace('{name}', name) for key in (statuses.doing, statuses.to_do))
        top = os.path.basename(data['abs'])
        if not os.path.lexists(os.path.join(data['abs'], file)):
            if code == 0 and status != statuses.doing:
                self.say(f'request:{name} is in {status}: left as it is')
            else:
                self.warn(f'attention: request:{name} {held}, and {top}/{file} is not there: left as it is')
            return None
        if status != statuses.doing:
            raise common.Refused(f'request:{name} {held}, and its file is still in {statuses.doing}: {top}/{file}: it '
                                 f'cannot be put back; make the two agree first\n{work} was not deleted')  # fmt: skip
        if os.path.lexists(os.path.join(data['abs'], back)):
            raise common.Refused(f'request:{name} {held} ({top}/{file}), and {top}/{back} exists already: it cannot be '
                                 f'put back; move one of the two away first\n{work} was not deleted')  # fmt: skip
        return name

    def in_work(self):
        """Whether the profile's data root is kept in the work repository (in work)."""
        data = self.profile.data_root
        return data is not None and data['in'] == 'work' and self.profile.statuses is not None

    def put_back_in_branch(self, work, paths):
        """With a data root kept in the work repository: the request the work links, in progress in the index of
        its branch, put back to to do by a commit of that branch, pushed, before anything is deleted. Nothing when the
        work links none or its branch does not hold it in progress (said). common.Refused, saying the work was not
        deleted, when the commit or its push is refused."""
        name = self.request_of(work)
        if not name:
            return
        data, statuses, _ = self.profile.requests_layout()
        holders = [path for path in paths if os.path.isdir(os.path.join(path, data['rel']))
                   and record.branch_of(path) is not None]  # fmt: skip
        if not holders:
            self.warn(f'attention: request:{name}: no path of {work} holds {data["rel"]}/: left as it is')
            return
        path = holders[0]
        spec = f'request:{name}'
        index_py = self.path_index(path, f'{work} was not deleted')
        root = os.path.normpath(os.path.join(path, data['rel']))
        code, item, said = requests.show(index_py, root, spec, self.profile.index_args)
        branch = record.branch_of(path)
        if code != 0 or item.get('status') != statuses.doing:
            held = f'is in {item.get("status")}' if code == 0 else f'is not in the index ({said})'
            self.say(f'request:{name} {held} in {branch}: left as it is')
            return
        title = f'chore(requests): put back {name}'
        if self.dry_run:
            self.say(f'dry-run: would commit {title} in {branch} and push it')
            return

        def checks(copy):
            """The checks of a put back on the copy of the branch's data root."""
            return requests.put_back_problems(index_py, copy, name, where=branch, statuses=statuses,
                                              index_args=self.profile.index_args)  # fmt: skip

        operation = requests.move_operation(index_py, root, spec, statuses.to_do, self.profile.index_args)
        try:
            self.branch_move(path, title, operation, checks, f'- discarded: {work}', index_py, again='discard')
            self.send(path)
        except (common.Refused, common.Usage) as error:
            raise common.Refused(f'{error}\nrequest:{name} was not put back; {work} was not deleted') from error
        self.say(f'pushed: {branch}')
        self.say_request(name, statuses.to_do, f'{statuses.to_do} again, in {branch}; its base gets it with that '
                                               f'branch)')  # fmt: skip
        self.say_base_doing(path, name, index_py)

    def say_base_doing(self, path, name, index_py):
        """After the put back of request:<name> in the work branch at path: the attention line, on stdout, when
        <remote>/<base> of the path (as last fetched) holds it in progress, read by index_py (the path's): a start made
        there before the moves went into the work branches, which the base keeps until a branch holding the put back
        enters it."""
        data, statuses, _ = self.profile.requests_layout()
        base, remote = record.read(path)['base'], self.profile.remote
        tip = common.rev(path, f'refs/remotes/{remote}/{base}') if base else None
        tmp, copy = transition.remote_copy(path, tip, data['rel'], os.path.basename(data['abs']))
        try:
            code, item, _ = (
                requests.show(index_py, copy, f'request:{name}', self.profile.index_args) if copy else (2, None, '')
            )
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        if code == 0 and item.get('status') == statuses.doing:
            self.say(f'attention: request:{name} is in {statuses.doing} on {remote}/{base} (started there before the '
                     f'moves went into the branches): {base} keeps it in {statuses.doing} until a branch holding its '
                     f'put back enters it by the merge')  # fmt: skip

    def put_back_or_stop(self, work, name):
        """put_back (in a temporary clone of the remote of a data root of its own, own_clone); its refusal says that the
        work was not deleted, and names the file of the request. No request: nothing."""
        if not name:
            return
        try:
            with self.own_clone():
                self.put_back(name)
        except (common.Refused, common.Usage) as error:
            raise common.Refused(f'{error}\nrequest:{name} was not put back ({self.request_prefix()}/{name}.md); '
                                 f'{work} was not deleted') from error  # fmt: skip

    def put_back(self, name):
        """Puts request:<name> (to_put_back; None: nothing) back to to do, a transition commit."""
        if not name:
            return
        data, statuses, index_py = self.profile.requests_layout()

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
        if self.transition(f'chore(requests): put back {name}', operation, checks) is not None:
            self.say_request(name, statuses.to_do, f'{statuses.to_do} again)')

    def discard(self, args):
        """discard: the work removed whatever it holds, its request put back; its branch stays on the remote."""
        folder = self.work_folder(args.work)
        if self.holds_no_path(folder):
            return self.remove_empty(args.work, 'discarded')
        paths = self.work_paths(args.work)
        try:
            branches = [(path, record.judged(path) or RELEASE_HEAD) for path in paths]
        except common.Refused as error:
            raise common.Refused(f'{error}\n{args.work} was not deleted') from error
        if self.in_work():
            self.put_back_in_branch(args.work, paths)
            name = None
        else:
            name = self.to_put_back(args.work)
        released = {path for path in paths if record.branch_of(path) is None}
        for path in paths:
            named = f'{path}: ' if len(paths) > 1 else ''
            for reason in life.close(path, self.profile.remote, refresh=not self.dry_run)['lose']:
                self.say(f'{"dry-run: would lose" if self.dry_run else "lost"}: {named}{reason}')
        for reason in self.folder_losses(args.work, paths):
            self.say(f'{"dry-run: would lose" if self.dry_run else "lost"}: {reason}')
        self.put_back_or_stop(args.work, name)
        self.before_close(args.work, branches)
        if self.dry_run:
            self.say(f'dry-run: would remove {folder}')
            return 0
        if not life.remove_folder(folder):
            raise common.Refused(f'{folder} could not be removed in full: run discard again')
        if len(paths) == 1 and not released:
            branch = branches[0][1]
            self.say(f'discarded: {args.work}; {branch} stays on the remote when it is there (open {branch} --resume)')
            return 0
        self.say(f'discarded: {args.work}')
        for path, branch in branches if len(paths) > 1 else []:
            if path in released:
                self.say(f'  {path}: a release path, nothing on the remote')
                continue
            self.say(f'  {path}: {branch} stays on the remote when it is there')
        return 0

    def start_over(self, args):
        """start-over: every path checked (the remote holds its branch at the sha it pushed last, or no longer holds
        it) and the request line one that can be committed (start_over_ready, a data root of its own), then each
        branch deleted on its remote under a lease on that sha, the line written, the work removed; the request stays
        in doing. Nothing is deleted unless every path passes."""
        paths = self.work_paths(args.work)
        git_flow, remote = self.profile.programs['git_flow'], self.profile.remote
        several = len(paths) > 1
        found, refusals = [], []
        for path in paths:
            try:
                record.judged(path)
                found.append((path, life.start_over(path, remote, git_flow)))
            except common.Refused as error:
                said = str(error).removeprefix('refused: ')
                refusals.append(f'refused: {path}: {said}' if several else said)
        if refusals:
            raise common.Refused('\n'.join(refusals + ['nothing was deleted on any remote; the work stays']))
        name = self.request_of(args.work)
        marks = bool(name) and self.start_over_marks(name)
        # The line of the request is a transition: with a data root of its own, made in a temporary clone of its
        # remote, cloned before anything is deleted.
        with self.own_clone() if marks else contextlib.nullcontext():
            return self.start_over_paths(args, found, name, marks)

    def start_over_paths(self, args, found, name, marks):
        """start_over once every path passed (found: [(path, life.start_over's answer)]): the request line checked
        (marks), each branch deleted on its remote under its lease, the line written, the work removed."""
        folder = self.work_folder(args.work)
        paths = [path for path, _ in found]
        remote = self.profile.remote
        several = len(paths) > 1
        if marks:
            self.start_over_ready(name)
        for path in paths:
            named = f'{path}: ' if several else ''
            for reason in life.close(path, remote, refresh=not self.dry_run)['lose']:
                self.say(f'{"dry-run: would lose" if self.dry_run else "lost"}: {named}{reason}')
        if self.dry_run:
            for path, got in found:
                named = f'{path}: ' if several else ''
                if got['held']:
                    self.say(f'dry-run: would delete {named}{got["branch"]} on the remote (lease {got["held"][:12]})')
                else:
                    self.say(f'{named}not on the remote: {got["branch"]}')
            if marks:
                self.say(f'dry-run: would commit chore(requests): start over {name} on {self.where()}')
            self.before_close(args.work, [(path, got['branch']) for path, got in found])
            self.say(f'dry-run: would remove {folder}')
            return 0
        for path, got in found:
            named = f'{path}: ' if several else ''
            branch = got['branch']
            if not got['held']:
                self.say(f'{named}not on the remote: {branch}')
            elif life.leased_deletion(path, remote, branch, got['held']):
                self.say(f'{named}deleted on the remote: {branch} (lease {got["held"][:12]})')
            else:
                raise common.Refused(
                    f'{named}{branch} moved on the remote during the start over, or its deletion failed: it stays; '
                    f'the work stays; run the start over again to see why'
                )
        if marks:
            self.started_over(name)
        self.before_close(args.work, [(path, got['branch']) for path, got in found])
        if not life.remove_folder(folder):
            raise common.Refused(f'{folder} could not be removed in full: run start-over again')
        branch = found[0][1]['branch']
        slug = branch.partition('/')[2]
        command = f'open {branch}'
        # Under a dated default, open with no --work would name another work: the work is always given then.
        if args.work != slug or self.profile.work_name['default'] == 'date-slug':
            command += f' --work {args.work}'
        if several:
            command += ' --repos <file>'
        if name:
            command += f' --request {name}'
        state = f'; request:{name} stays in progress' if name else ''
        self.say(f'started over: {args.work}{state}')
        self.say(f'next: {command}')
        return 0

    def start_over_marks(self, name):
        """Whether a start over writes its line in the file of request:<name>: a data root of its own, and a
        "## Stopped" section with no such line after it. A request the index cannot show: True, so start_over_ready
        says why."""
        if not self.profile.data_root or self.profile.data_root['in'] != 'own':
            return False
        data, _, index_py = self.profile.requests_layout()
        code, item, _ = requests.show(index_py, data['abs'], f'request:{name}', self.profile.index_args)
        if code != 0:
            return True
        return requests.awaits_discarded_line(os.path.join(os.path.dirname(data['abs']), item.get('path', '')))

    def start_over_ready(self, name):
        """common.Refused before any deletion when the commit of started_over could not be made: the data root on no
        branch, the request not in its index, an index.json or the file of the request with changes not committed in
        the checkout (checkout_top)."""
        data, _, index_py = self.profile.requests_layout()
        self.data_branch()
        top, rel = self.checkout_top()
        spec = f'request:{name}'
        code, _, said = requests.show(index_py, data['abs'], spec, self.profile.index_args)
        problems = [f'{spec}: {said}'] if code != 0 else []
        changed = transition.status_map(top)
        files = {*transition.index_files(changed, rel),
                 *transition.own_paths(top, rel, [spec], index_py, None, self.profile.index_args)}  # fmt: skip
        dirty = sorted(files & {*changed})
        problems += [f'{path} has changes not committed: commit it by path first' for path in dirty]
        if problems:
            problems.append('nothing was deleted on any remote; the work stays')
            raise transition.refusal(f'chore(requests): start over {name}: nothing would be committed', problems)

    def started_over(self, name):
        """The transition commit "chore(requests): start over <name>" on a data root of its own: the line
        "Discarded on <date>: started over." written into the request file after its last "## Stopped" section."""
        data, _, index_py = self.profile.requests_layout()
        spec = f'request:{name}'
        line = f'Discarded on {datetime.date.today().isoformat()}: started over.'

        def operation(move):
            """Writes the line into the request file; its shape: the item, edited, not moved."""
            move.items = [spec]
            code, item, said = requests.show(index_py, data['abs'], spec, self.profile.index_args)
            if code != 0:
                raise common.Refused(f'{spec}: {said}')
            file = os.path.join(os.path.dirname(data['abs']), item.get('path', ''))
            requests.add_discarded_line(file, line)
            move.shape = [spec, '--edited']

        self.transition(f'chore(requests): start over {name}', operation, None)
