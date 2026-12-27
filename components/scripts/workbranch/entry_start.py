"""The start of a request: start, and the moves of open --request (its start, or its birth with --new): the options
checked (request_options, draft_of); with a data root in a repository of its own, the checks made before any path opens
and the start in a temporary clone of its remote (not_pushed, own_open_move, disk_index_read, hand_checked,
doing_absent, start_viewed, view_checked, with_hand_entry, draft_scanned, remove_if_empty, start_request, start_own,
born_own); with a data root kept in the work repository, the start as the first commit of the new work branch
(start_first, start_checks, start_checked, start_in_path, start_in_reopened, send_or_say).

A mixin of entry.Entry, whose methods it calls through self. Used alone, with the folder above ./workbranch/ on
sys.path (nothing runs on import): build the Profile and the Entry, then call:

    import argparse

    from workbranch.entry import Entry
    from workbranch.profile import Profile

    entry = Entry(Profile('/srv/acme/flow.json'), session=None, dry_run=True)
    raise SystemExit(entry.start(argparse.Namespace(name='invoice-total', branch=None, start_anyway=False)))
"""

import json
import os
import shutil

from . import common, leave, life, record, requests, transition


class Start:
    """The start of a request, by start and by open --request."""

    # The moves of open --request: the start (or the birth, --new) of the request.

    @staticmethod
    def request_options(args):
        """common.Usage for --start-anyway or --new with no --request, and for both together."""
        new, anyway = getattr(args, 'new', None), getattr(args, 'start_anyway', False)
        if (new is not None or anyway) and not args.request:
            raise common.Usage('--start-anyway and --new go only with --request <name>')
        if new is not None and anyway:
            raise common.Usage('--new makes a new request, eligible by birth: no --start-anyway with it')

    def draft_of(self, text):
        """The physical path of the draft of open --new: a file under the drafts folder, requests/ beside the works
        folder (<works>/../requests/: the root's .work/requests/ when the works are .work/clones), a regular file (no
        symbolic link) with a "# <title>" line, the summary of the request; common.Refused for anything else, nothing
        created."""
        after = 'nothing was created'
        drafts = os.path.realpath(os.path.join(os.path.dirname(self.profile.works), 'requests'))
        folder = os.path.realpath(os.path.dirname(os.path.abspath(text)))
        if not os.path.join(folder, os.path.basename(text)).startswith(drafts + os.sep):
            shown = os.path.relpath(drafts, self.profile.root)
            raise common.Refused(f'--new: the draft is a file under {shown}/: {text}; {after}')
        draft = os.path.realpath(text)
        if os.path.islink(text) or not os.path.isfile(draft):
            raise common.Refused(f'--new: the draft is not a regular file: {text}; {after}')
        try:
            with open(draft, encoding='utf-8', errors='replace') as handle:
                title = requests.draft_title(handle.read())
        except OSError as error:
            raise common.Refused(f'--new: the draft cannot be read: {text}: {error.strerror}; {after}') from error
        if not title:
            raise common.Refused(f'--new: the draft has no "# <title>" line, the summary of the request: {text}; '
                                 f'{after}')  # fmt: skip
        return draft

    def not_pushed(self, name, root):
        """With a data root of its own that has a remote: the refusal of request:<name> when the index of root (the
        remote's branch: its temporary clone, or a copy of it) has no entry of it and the checkout's HEAD has one (a
        commit its remote lacks): a move is made on the remote's branch alone, so it never moves such a request; None
        otherwise (on the remote's branch, written by hand and not committed, or in neither)."""
        data, _, index_py = self.profile.requests_layout()
        spec, options = f'request:{name}', self.profile.index_args
        if data['in'] != 'own' or not self.data_remote() or requests.show(index_py, root, spec, options)[0] != 2:
            return None
        top, rel = self.checkout_top()
        tmp, copy = transition.remote_copy(top, common.rev(top, 'HEAD'), rel, os.path.basename(data['abs']))
        try:
            code = requests.show(index_py, copy, spec, options)[0] if copy else 2
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        if code == 2:
            return None
        remote, branch = self.data_remote(), self.data_branch()
        return (
            f'{spec} is in the checkout of {top} only, not on {remote}/{branch} (a commit not pushed): push it '
            f'first (git -C {top} push {remote} {branch}), then run it again'
        )

    def own_open_move(self, name, draft=None, branch=None, anyway=False):
        """With a data root of its own, what open --request does for the request, read where its transition is made
        (the branch as the remote holds it, branch_copy; a request the branch lacks, written by hand: the data root as
        it is here): 'own' (a start, made once the work's paths are open) for one in to do whose start checks pass on
        the in-progress view (start_viewed; branch: the branch opened, anyway: --start-anyway); None for one in
        progress; common.Refused for any other status, for an index of the requests changed here that cannot be read
        (disk_index_read), for one in to do whose copy written by hand its start would refuse (hand_checked) or whose
        file in progress is here already (doing_absent), and for a request the checkout holds only in a commit its
        remote lacks (not_pushed). With
        draft (--new): 'own' (its birth in progress, born_own) when that branch has no item of its name, no file of its
        name waits or runs and the draft passes the secret scan (draft_scanned); common.Refused otherwise. Refused:
        nothing created."""
        _, statuses, index_py = self.profile.requests_layout()
        if draft is not None:
            files = requests.file_templates(statuses, self.profile.index_config)
            problems = self.branch_copy(lambda copy: requests.birth_problems(
                index_py, copy, name, where=self.where(), files=files, statuses=statuses,
                index_args=self.profile.index_args))  # fmt: skip
            if problems:
                raise transition.refusal(f'request:{name} was not added, nothing was created', problems)
            self.draft_scanned(name, draft)
            return 'own'
        self.disk_index_read(statuses)
        spec = f'request:{name}'
        found = self.branch_copy(lambda copy: [requests.show(index_py, copy, spec, self.profile.index_args),
                                               self.not_pushed(name, copy)])  # fmt: skip
        if len(found) > 1 and found[1]:
            raise common.Refused(f'{found[1]}; nothing was created')
        code, item, _ = found[0] if isinstance(found[0], tuple) else (1, None, '')
        by_hand = not (code == 0 and item)
        item = self.show(spec) if by_hand else item
        status = item.get('status')
        if status == statuses.to_do:
            self.hand_checked(name)
            self.doing_absent(name, statuses)
            self.start_viewed(name, branch, anyway, item if by_hand else None)
            return 'own'
        if status != statuses.doing:
            raise common.Refused(f'request:{name} is in {status}, not {statuses.to_do} or {statuses.doing}: open '
                                 f'--request starts a request in {statuses.to_do}; nothing was created')  # fmt: skip
        return None

    def disk_index_read(self, statuses):
        """open --request with a data root of its own, before any path opens: the index of its requests with a change
        not committed here (its bytes on disk not HEAD's) read as JSON with a list of items; common.Refused naming it
        when it cannot be, nothing created, as the command of today refuses: a start would commit beside an index no
        one can read, then fail on it. The index as HEAD holds it, and a data root that is no repository, are left to
        the checks of the start."""
        data = self.profile.data_root
        rel = os.path.join(statuses.requests, 'index.json')
        raw = self.bytes_of(os.path.join(data['abs'], rel))
        try:
            top, data_rel = self.data_top()
        except common.Refused:
            return
        inside = f'{transition.prefix_of(data_rel)}{statuses.requests}/index.json'
        if raw is None or not raw.strip() or raw == self.blob_bytes(top, f'HEAD:{inside}'):
            return
        try:
            items = json.loads(raw.decode('utf-8')).get('items', [])
            if not isinstance(items, list):
                raise ValueError('its items are no list')
        except (ValueError, AttributeError) as error:
            shown = f'{os.path.basename(data["abs"])}/{rel}'.replace(os.sep, '/')
            raise common.Refused(f'{shown} cannot be read ({error}; {self.profile.command} index check); nothing was '
                                 'created') from error  # fmt: skip

    def hand_checked(self, name):
        """open --request with a data root of its own and the request in to do, before any path opens: what a person
        wrote or edited of it by hand and did not commit (hand_found), checked as its start checks it, so that a
        refusal creates nothing, as the command of today refuses: a path git ignores; each path scanned for secrets
        as it is on disk against the checkout's HEAD (leave.scan_files, the profile's scanner; with no scanner, or
        --dry-run, no scan). common.Refused naming every reason, nothing created."""
        found = self.hand_found(name)
        if found is None:
            return
        top, paths = found[0], found[5] or found[6]
        problems = [f'{path} is ignored by git: a transition commit never carries it' for path in paths
                    if common.git(top, 'check-ignore', '-q', '--', path, check=False).returncode == 0]  # fmt: skip
        head = common.rev(top, 'HEAD')
        if paths and not problems and self.profile.scanner and not self.dry_run and head:
            _, problems = leave.scan_files(top, head, paths, self.profile.scanner, self.warn)
        if problems:
            raise transition.refusal(f'request:{name} was not started, nothing was created', problems)

    def doing_absent(self, name, statuses):
        """open --request with a data root of its own and the request in to do, before any path opens: common.Refused,
        nothing created, when the file of request:<name> in progress is in the data root here already (written by
        hand, or left by a start not committed), as the command of today refuses: its start could only fail on it once
        the work's paths are open."""
        files = requests.file_templates(statuses, self.profile.index_config)
        data = self.profile.data_root['abs']
        rel = files[statuses.doing].replace('{name}', name)
        if os.path.lexists(os.path.join(data, rel)):
            shown = f'{os.path.basename(data)}/{rel}'.replace(os.sep, '/')
            raise common.Refused(f'{shown} exists: that request is in progress (the caller resumes it or starts it '
                                 'over); nothing was created')  # fmt: skip

    def start_viewed(self, name, branch, anyway, hand=None):
        """open --request with a data root of its own and the request in to do, before any path opens: the checks of
        its start (requests.start_problems: in to do, ready, eligible; held only by the person's decision, refused
        without anyway, --start-anyway) on a copy of the data root at what the remote's branch holds that keeps the
        in-progress view (view_checked; the remote fetched again with --prune first, so a branch deleted there holds
        nothing), so a request a work branch of the remote holds in progress, or a notWith in
        progress there, refuses here; hand: the entry of a request written by hand that the branch lacks, put in the
        copy first (with_hand_entry). The warnings are left to the start itself. common.Refused naming every reason,
        nothing created."""
        data, statuses, index_py = self.profile.requests_layout()
        top, rel = self.data_top()
        remote, where = self.data_remote(), self.where()
        local = f'refs/heads/{self.data_branch()}'
        if remote and not self.dry_run:
            # The tracking refs pruned: a branch deleted on the remote holds nothing in progress (a clone would not
            # have it); a fetch that fails leaves them as they are, as branch_copy read them.
            common.git(top, 'fetch', '-q', '--prune', remote, check=False, timeout=120)
        ref = f'refs/remotes/{remote}/{self.data_branch()}' if remote else local
        ref = ref if common.rev(top, ref) else local

        def checks(copy):
            """The checks of the start on the copy."""
            if copy is None:
                return [f'{where} holds no data root {rel}/']
            if hand is not None:
                self.with_hand_entry(copy, hand)
            return requests.start_problems(
                index_py, copy, name, repo=top, data_rel=rel, where=where, run_command='the caller',
                statuses=statuses, index_args=self.profile.index_args, anyway=anyway,
                hint=f'open {branch} --request {name}',
            )  # fmt: skip

        problems = self.view_checked(top, ref, rel, remote, checks)
        if problems:
            raise transition.refusal(f'request:{name} was not started, nothing was created', problems)

    def view_checked(self, top, ref, rel, remote, checks, leave=()):
        """checks(copy) on a copy of the data root at ref of the repository top that keeps the in-progress view
        (transition.view_copy: top's tracking refs of remote, but those of the branches in leave), copy None when ref
        names nothing or holds no data root rel; returns what checks returned. The copy removed after."""
        tmp, copy = transition.view_copy(top, common.rev(top, ref), rel, remote, leave)
        try:
            return checks(copy)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def with_hand_entry(self, copy, item):
        """Writes into a copy of the data root the entry of item, a request written by hand in the data root here that
        the copy's branch lacks, alone beside the copy's own entries (entry_alone), and its file: the checks of a start
        read it there as its transition will (by_hand, carry). Nothing for an item with no path."""
        parts = str(item.get('path', '')).split('/')
        if len(parts) < 3:
            return
        index, own = os.path.join(parts[1], 'index.json'), os.path.join(*parts[1:])
        data = self.profile.data_root['abs']
        target = os.path.join(copy, index)
        alone, _ = self.entry_alone(self.bytes_of(target) or b'', self.bytes_of(os.path.join(data, index)) or b'', item)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, 'wb') as handle:
            handle.write(alone)
        if os.path.isfile(os.path.join(data, own)):
            os.makedirs(os.path.dirname(os.path.join(copy, own)), exist_ok=True)
            shutil.copyfile(os.path.join(data, own), os.path.join(copy, own))

    def draft_scanned(self, name, draft):
        """open --request <name> --new <draft> with a data root of its own, before any path opens: the secret scan of
        the draft, as the file of the request in progress it becomes, on the data root's HEAD, by the profile's
        scanner (leave.scan_source; no scanner: none, as the push of a transition with none). common.Refused, naming
        the draft as shown from the root and never what it holds, for a secret found (what the scanner printed on
        stderr first) or a scan that cannot run: nothing created. With --dry-run: the scan named, not run."""
        scanner = self.profile.scanner
        if not scanner:
            return
        if self.dry_run:
            self.say(f'dry-run: would scan {os.path.relpath(draft, self.profile.root)} for secrets before anything is '
                     'created')  # fmt: skip
            return
        _, statuses, _ = self.profile.requests_layout()
        top, rel = self.data_top()
        head = common.rev(top, 'HEAD')
        files = requests.file_templates(statuses, self.profile.index_config)
        target = transition.prefix_of(rel) + files[statuses.doing].replace('{name}', name)
        shown = os.path.relpath(draft, self.profile.root)
        _, secret, why = leave.scan_source(top, head, target, draft, scanner, self.warn) if head else (None, False, '')
        if secret:
            raise common.Refused(f'{shown} holds a secret (the scan above): take it out, then run it again; nothing '
                                 'was created')  # fmt: skip
        if why:
            raise common.Refused(f'the secret scan of {shown} did not run ({why}): a new request is committed only '
                                 'after the scan passes; run it again once the scan runs; nothing was '
                                 'created')  # fmt: skip

    def remove_if_empty(self, folder):
        """Removes a work folder an open left empty."""
        try:
            os.rmdir(folder)
        except OSError:
            pass

    def start_first(self, path, folder, work, args, draft, result):
        """open --request with a data root kept in the work repository, in the path just opened (not pushed yet): the
        start (or the birth) as the first commit of its branch, then the branch pushed with it; returns the lines of
        that push. Refused, or its push failing: the path removed, nothing left on the remote, common.Refused naming
        why."""
        name = args.request
        try:
            self.start_in_path(path, work, args.branch, name, args.start_anyway, draft)
            lines = life.first_push(path, self.profile.remote, self.profile.programs['git_flow'], result['branch'],
                                    result['resumed'], self.hook_command(), self.push_command(path))  # fmt: skip
            if record.read(path)['pushed'] is None:
                raise common.Refused('\n'.join([*lines, f'{args.branch} could not be pushed: a start another session '
                                                         'cannot see is no start']))  # fmt: skip
        except (common.Refused, common.Usage) as error:
            life.remove_folder(path)
            self.remove_if_empty(folder)
            raise common.Refused(f'{error}\nrequest:{name} was not started; nothing was created') from error
        return lines

    def start_checks(self, index_py, name, where, branch, anyway, draft, say=None):
        """checks(copy) of open --request on a copy of a data root kept in the work repository: those of the birth
        (draft given: no item of its name yet) or of the start (in to do, ready, eligible; --start-anyway for one held
        only by its order or its concurrency); where: how they name the branch read; say: where a warning goes (a
        suggested predecessor out of order), None for none."""
        data, statuses, _ = self.profile.requests_layout()
        options = self.profile.index_args
        if draft is not None:
            files = requests.file_templates(statuses, self.profile.index_config)

            def born(copy):
                """The checks of the birth on the copy."""
                return requests.birth_problems(index_py, copy, name, where=where, files=files, statuses=statuses,
                                               index_args=options)  # fmt: skip

            return born
        command = f'{self.profile.command} open {branch} --request {name}'

        def started(copy):
            """The checks of the start on the copy."""
            return requests.start_problems(
                index_py, copy, name, repo=self.profile.root, data_rel=data['rel'], where=where,
                run_command='the caller', statuses=statuses, index_args=options, say=say, anyway=anyway,
                hint=command, again=command,
            )  # fmt: skip

        return started

    def start_checked(self, name, branch, anyway, draft):
        """open --request with a data root kept in the work repository, before anything is created: the checks of the
        start (or of the birth, draft) on the data root as <remote>/<its branch> holds it, fetched now with --prune
        (not with --dry-run; the root's remote refs alone move: never its files or branches; a branch deleted on the
        remote holds nothing in progress), on a copy that keeps the in-progress view (view_checked;
        the branch opened left out, its own state being the start's), so a request another work branch of the remote
        holds in progress refuses here, by the index program's refusal of the move on that copy, which names the
        branch (requests.in_progress_refusal), and a notWith in progress there holds it. Whether a start is to be made:
        False for a
        request in progress there already (a start made on that branch before the moves went into the work branches),
        said. common.Refused naming every reason, nothing created."""
        data, statuses, index_py = self.profile.requests_layout()
        root, remote = self.profile.root, data['remote'] or self.profile.remote
        after = f'request:{name} was not started; nothing was created'
        prune = [] if self.dry_run else ['--prune']
        done = common.git(root, 'fetch', '-q', *prune, remote, check=False, timeout=120)
        if done.returncode != 0:
            raise common.Refused(f'could not fetch {remote} of {root} ({" ".join(done.stderr.split())}): {after}')
        where = f'{remote}/{data["branch"]}'

        def checked(copy):
            """None for a request in progress on that branch already, else the problems of the checks on the copy."""
            code, item, _ = (
                requests.show(index_py, copy, f'request:{name}', self.profile.index_args) if copy else (2, None, '')
            )
            if draft is None and code == 0 and item.get('status') == statuses.doing:
                return None
            if not copy:
                return [f'{where} holds no data root {data["rel"]}/']
            problems = self.start_checks(index_py, name, where, branch, anyway, draft, say=self.warn)(copy)
            if draft is not None:
                return problems
            options = self.profile.index_args
            return requests.in_progress_refusal(index_py, copy, name, problems, statuses=statuses, index_args=options)

        problems = self.view_checked(root, f'refs/remotes/{where}', data['rel'], remote, checked, leave=(branch,))
        if problems is None:
            self.say(f'request:{name} is in {statuses.doing} on {where} already (started there): no start')
            return False
        if problems:
            raise transition.refusal(f'request:{name} was not started, nothing was created', problems)
        return True

    def start_in_path(self, path, work, branch, name, anyway, draft):
        """The start of request:<name> (draft: its birth in progress, open --new) as a commit of the work branch at
        path, read on the index that branch holds; nothing when it is in progress there already. Pushed by the path's
        hooks, or by the caller. Returns the commit made, or None. common.Refused with every reason, nothing
        written."""
        data, statuses, _ = self.profile.requests_layout()
        index_py = self.path_index(path, 'nothing was created')
        spec, options = f'request:{name}', self.profile.index_args
        root = os.path.normpath(os.path.join(path, data['rel']))
        code, item, _ = requests.show(index_py, root, spec, options)
        if code == 0 and item.get('status') == statuses.doing:
            self.say(f'request:{name} is in {statuses.doing} in {branch} already: no start')
            return None
        checks = self.start_checks(index_py, name, branch, branch, anyway, draft)
        body = f'- in progress: {work}, branch {branch}'
        if draft is not None:
            files = requests.file_templates(statuses, self.profile.index_config)
            operation = requests.birth_operation(index_py, root, name, draft, files=files, statuses=statuses,
                                                 index_args=options)  # fmt: skip
            title = f'chore(requests): add {name}'
            body += f'\n- born in {statuses.doing}, from {os.path.basename(draft)}'
        else:
            operation = requests.move_operation(index_py, root, spec, statuses.doing, options, anyway=anyway)
            title = f'chore(requests): start {name}'
        done = self.branch_move(path, title, operation, checks, body, index_py)
        if done is not None:
            self.say_request(name, statuses.doing, 'in progress)')
        return done

    def start_in_reopened(self, path, work, branch, name, anyway, draft):
        """start_in_path in a path that was open already, after a fetch of its remote, its commit pushed (a push that
        fails: an attention line, the commit stays in the path)."""
        why = life.unfetched(path, self.profile.remote)
        if why:
            raise common.Refused(f'{path}: {self.profile.remote} could not be fetched: {why}; request:{name} was not '
                                 f'started; nothing was changed')  # fmt: skip
        if self.start_in_path(path, work, branch, name, anyway, draft) is not None:
            self.send_or_say(path)

    def send_or_say(self, path):
        """Pushes a work branch path; a push that fails is an attention line naming the push to run."""
        try:
            self.send(path)
            self.say(f'pushed: {record.branch_of(path)}')
        except common.Refused as error:
            self.warn(f'{error}\nattention: committed in {path}, not pushed: {self.push_command(path)}')

    def start(self, args):
        """start: the transition commit that moves a request to doing (after the commit of its file and index entry
        written by hand, with a data root of its own). --branch: the branch the request will run on, checked as open
        checks a new one before anything moves, named in the body, and the open to run next printed."""
        data, statuses, index_py = self.profile.requests_layout()
        name = self.given_request(args.name)
        if data['in'] == 'work':
            raise common.Usage(f'a request of a data root kept in the work repository starts in its work branch, '
                               f'never on {data["branch"]}: {self.profile.command} open <type>/<slug> --request '
                               f'{name} [--start-anyway]')  # fmt: skip
        if args.branch:
            self.check_branch(args.branch, self.kind_of(self.profile.root))
        with self.own_clone():
            return self.start_request(name, args.branch, args.start_anyway)

    def start_request(self, name, branch, anyway, then=True):
        """The transition commit of a start of request:<name> (start, open --request with a data root of its own);
        branch: the branch it runs on, named in the body, or None. then: the open to run next printed."""
        data, statuses, index_py = self.profile.requests_layout()
        body = f'- in progress on the branch {branch}' if branch else ''
        top, rel = self.data_top()
        problem = self.not_pushed(name, data['abs']) if self.in_clone else None
        if problem:
            raise common.Refused(f'{problem}; nothing was changed')
        new, edited = self.by_hand(name)
        if self.dry_run:
            self.say_by_hand(name, new or edited, [])
        if self.dry_run and new:
            self.say(f'dry-run: would commit chore(requests): start {name} on {self.where()}')
            self.next_open(name, branch)
            return 0

        def checks(copy):
            """The checks of a start on the copy of the data root."""
            return requests.start_problems(
                index_py, copy, name, repo=top, data_rel=rel, where=self.where(), run_command='the caller',
                statuses=statuses, index_args=self.profile.index_args, say=self.warn, anyway=anyway,
                hint=f'start {name}' if then else f'open {branch} --request {name}',
            )  # fmt: skip

        title = f'chore(requests): start {name}'
        if self.dry_run:
            problems = self.data_problems(checks)
            if problems:
                raise transition.refusal(f'{title}: nothing would be committed', problems)
            self.say(f'dry-run: would commit {title} on {self.where()}')
            self.next_open(name, branch)
            return 0
        operation = requests.move_operation(index_py, data['abs'], f'request:{name}', statuses.doing,
                                            self.profile.index_args, anyway=anyway)  # fmt: skip
        first = self.add_by_hand(name, new or edited, known=bool(edited))
        if self.transition(title, operation, checks, body=body, first=first) is not None and then:
            self.next_open(name, branch)
        return 0

    def start_own(self, name, branch, anyway, draft=None):
        """open --request with a data root of its own and the request in to do: its start, a transition commit made
        in a temporary clone of the data root's remote (own_clone), once the work's paths are open; with draft (--new),
        its birth in progress instead (born_own). Refused: exit 1, the paths stay open, the request is not linked,
        nothing of the data root changed."""
        try:
            with self.own_clone():
                if draft is not None:
                    self.born_own(name, branch, draft)
                else:
                    self.start_request(name, branch, anyway, then=False)
        except common.Refused as error:
            done = 'added' if draft is not None else 'started'
            raise common.Refused(f'{error}\nrequest:{name} was not {done}: the paths of the work stay open; run the '
                                 f'same open --request again') from error  # fmt: skip
        self.say_request(name, self.profile.statuses.doing, 'in progress)')

    def born_own(self, name, branch, draft):
        """The birth of request:<name> in progress from draft (open --request --new) on a data root of its own: one
        transition commit "chore(requests): add <name>" that adds its file and its entry straight in progress, never
        through to do, pushed when the data root has a remote; branch: the branch it runs on, named in the body."""
        data, statuses, index_py = self.profile.requests_layout()
        files = requests.file_templates(statuses, self.profile.index_config)
        options = self.profile.index_args

        def checks(copy):
            """The checks of the birth on the copy of the data root."""
            return requests.birth_problems(index_py, copy, name, where=self.where(), files=files, statuses=statuses,
                                           index_args=options)  # fmt: skip

        operation = requests.birth_operation(index_py, data['abs'], name, draft, files=files, statuses=statuses,
                                             index_args=options)  # fmt: skip
        body = '\n'.join([*([f'- in progress on the branch {branch}'] if branch else []),
                          f'- born in {statuses.doing}, from {os.path.basename(draft)}'])  # fmt: skip
        self.transition(f'chore(requests): add {name}', operation, checks, body=body)
