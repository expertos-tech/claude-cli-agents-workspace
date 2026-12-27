"""merged: the merge of a work's request recorded at the commit the merge judged (judged_sha), in the work's own
branch or by a transition commit; refused, nothing changed, for a branch whose flow type the profile's merge_refused
names (merge_type_refused) and for a request with a step not done (steps_problem, steps_root, steps_refused); nothing
committed when another work delivered it (delivered_status, delivered_on_own, delivered_by_other). Beside them: the
body line naming the work (work_line), a request edited by hand in to do (written_in_to_do), and the index program of
a path (path_index).

A mixin of entry.Entry, whose methods it calls through self. Used alone, with the folder above ./workbranch/ on
sys.path (nothing runs on import): build the Profile and the Entry, then call
it inside own_clone(), as ./workbranch.py runs merged:

    import argparse

    from workbranch.entry import Entry
    from workbranch.profile import Profile

    entry = Entry(Profile('/srv/acme/flow.json'), session=None, dry_run=True)
    with entry.own_clone():
        entry.merged(argparse.Namespace(work='invoice-total', request=None, sha=None))
"""

import os
import shutil

from . import common, push, record, requests, steps, transition
from .entry_shared import MERGE_REFUSED


class Merged:
    """merged, and the checks of a request before its merge is recorded."""

    def merged(self, args):
        """merged: the merge of the work's request (or of --request) recorded at the commit the merge judged (--sha,
        default HEAD), in its own branch or by a transition commit; every check before anything is changed."""
        data, statuses, _ = self.profile.requests_layout()
        path = self.work_path(args.work)
        work = args.work.partition('/')[0]
        rec = record.read(path)
        repo = os.path.basename(path)
        after = 'nothing was changed'
        if rec['branch'] is None:
            raise common.Refused(f'{path} is {MERGE_REFUSED["release"]}: merged records the merge of a work branch '
                                 f'only; {after}')  # fmt: skip
        self.merge_type_refused(rec['branch'], after)
        if not rec['base']:
            raise common.Refused(f'{path}: {rec["branch"]} records no base: what it was merged into is unknown; '
                                 f'{after}')  # fmt: skip
        name = self.request_name(args.request) if args.request else self.request_of(work)
        if not name:
            raise common.Usage(f'the work {work} records no request: give it with --request <name>')
        if data['in'] == 'work':
            index_py = self.path_index(path, after)
            sha = self.judged_sha(path, rec, args.sha, after)
            requests.item_in_branch(path, data['rel'], index_py, name, statuses.requests, self.profile.index_args)
            self.steps_refused(index_py, os.path.join(path, data['rel']), name, after)
            other = self.delivered_by_other(path, rec, index_py, name, work)
            if other:
                self.say(other)
                return 0
            if self.dry_run:
                self.say(f'dry-run: would commit chore(requests): merged {name} into {rec["base"]} in {path}')
                return 0
            done = requests.merged_in_branch(path, data['rel'], index_py, name, repo, rec['base'], statuses=statuses,
                                             index_args=self.profile.index_args, agent_marker=self.agent,
                                             sha=sha if args.sha else None, work=self.work_line(work))  # fmt: skip
            if done['already']:
                self.say(f'request:{name} is recorded merged already ({done["sha"][:12]})')
                return 0
            if done['output']:
                self.say(done['output'])
            self.say(f'merged: request:{name} recorded in {rec["branch"]} ({done["commit"][:12]})')
            self.say_request(name, statuses.delivered, f'{statuses.delivered}; {repo} at {done["sha"][:12]})')
            return 0
        index_py = self.profile.program('index_py')
        sha = self.judged_sha(path, rec, args.sha, after, work if args.sha is not None else None)
        problem = self.not_pushed(name, data['abs']) if self.in_clone else None
        if problem:
            raise common.Refused(f'{problem}; {after}')
        self.steps_refused(index_py, self.steps_root(name), name, after)
        other = self.delivered_on_own(index_py, name, work)
        if other:
            self.say(other)
            return 0
        title = f'chore(requests): merged {name} into {rec["base"]}'
        new, edited = self.by_hand(name)
        written = self.written_in_to_do(name, edited)
        if self.dry_run:
            self.say_by_hand(name, new or written, [] if written else edited)
            self.say(f'dry-run: would commit {title} on {self.where()}')
            return 0

        def checks(copy):
            """The step check of the merge on the copy of the data root."""
            left = self.steps_problem(index_py, copy, name)
            return [left] if left else []

        operation = requests.merged_operation(index_py, data['abs'], name, repo, sha, statuses,
                                              self.profile.index_args)  # fmt: skip
        first = self.add_by_hand(name, new)
        if written:
            # A request in to do whose file was changed by hand: that file committed first, alone, in its own commit.
            body = f'- written by merged for {requests.work_place(self.profile.works, self.profile.root, work)}/{repo}'
            first, edited = self.add_by_hand(name, written, known=True, body=body), []
        body = requests.with_line(f'- {repo} at {sha[:12]}, the commit the merge judges', self.work_line(work))
        body = requests.with_line(body, requests.EDITED if edited else '')
        if self.transition(title, operation, checks, body=body, edited=edited, first=first) is not None:
            self.say_request(name, statuses.delivered, f'{statuses.delivered}; {repo} at {sha[:12]})')
        return 0

    def work_line(self, work):
        """The body line of a merged commit naming the work (requests.work_line, the profile's works folder relative to
        its root)."""
        return requests.work_line(self.profile.works, self.profile.root, work)

    def written_in_to_do(self, name, edited):
        """The paths of edited (by_hand's: the request's file, changed by hand) when that file is the request's file in
        to do, as the profile's file templates name it: a merged commits it first, in a commit of its own (add_by_hand);
        [] otherwise (a request in progress or delivered: its file goes in the move itself)."""
        if not edited:
            return []
        _, statuses, _ = self.profile.requests_layout()
        _, rel = self.checkout_top()
        files = requests.file_templates(statuses, self.profile.index_config)
        waiting = transition.prefix_of(rel) + files[statuses.to_do].replace('{name}', name)
        return list(edited) if list(edited) == [waiting] else []

    def delivered_status(self, index_py, data, name):
        """The status of request:<name> in the index of the data root at data when its code entered the base: delivered
        or a status after it (statuses.merged), or a status in a collection other than the requests' that is not
        dropped (archived after its release); None otherwise, or when the index holds no such request."""
        _, statuses, _ = self.profile.requests_layout()
        code, item, _ = requests.show(index_py, data, f'request:{name}', self.profile.index_args)
        if code != 0:
            return None
        status = item.get('status')
        if status in statuses.merged:
            return status
        archived = requests.collection_of(item.get('path')) not in (None, statuses.requests)
        return status if archived and status != statuses.dropped else None

    def delivered_on_own(self, index_py, name, work):
        """With a data root of its own: the line saying request:<name> was delivered by the other work, when its branch
        (the remote's, in a temporary clone of it; else as it is here) holds it delivered or after (statuses.merged) and
        no merged commit there names this work (requests.merged_by_work); else ''. Nothing is committed then."""
        data, statuses, _ = self.profile.requests_layout()
        code, item, _ = requests.show(index_py, data['abs'], f'request:{name}', self.profile.index_args)
        status = item.get('status') if code == 0 else None
        if status not in statuses.merged:
            return ''
        top, _ = self.data_top()
        if requests.merged_by_work(top, 'HEAD', name, self.work_line(work)):
            return ''
        branch, shown = self.data_branch(), os.path.basename(data['abs'])
        return (f'request:{name} was delivered by the other work ({status} on {branch} of {shown}/): nothing '
                f'committed; its file and entry stay as {branch} has them')  # fmt: skip

    def delivered_by_other(self, path, rec, index_py, name, work):
        """With a data root kept in the work repository: the line saying request:<name> was delivered by the other
        work, when <remote>/<base> of the path, fetched now (with --dry-run: as last fetched), holds it delivered or
        after, or archived (delivered_status), and no merged commit there names this work (requests.merged_by_work);
        else ''. Nothing is committed then: the rest of the branch enters with its merge. common.Refused when the
        remote cannot be fetched: nothing was changed."""
        data, _, _ = self.profile.requests_layout()
        remote, base = self.profile.remote, rec['base']
        if not self.dry_run:
            try:
                fetched = common.git(path, 'fetch', '-q', '--prune', remote, check=False).returncode == 0
            except common.Refused:
                fetched = False
            if not fetched:
                raise common.Refused(f'could not fetch {remote} in {path}; nothing was changed')
        ref = f'refs/remotes/{remote}/{base}'
        tmp, copy = transition.remote_copy(path, common.rev(path, ref), data['rel'], os.path.basename(data['abs']))
        try:
            status = self.delivered_status(index_py, copy, name) if copy else None
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        if status is None or requests.merged_by_work(path, ref, name, self.work_line(work)):
            return ''
        return (f'request:{name} was delivered by the other work ({status} on {base}): nothing committed; its file and '
                f'entry stay as {base} has them')  # fmt: skip

    def merge_type_refused(self, branch, after):
        """common.Refused when the git flow types the branch as a work type the profile's merge_refused names."""
        if not self.profile.merge_refused:
            return
        kind = push.flow_type(self.profile.program('git_flow'), branch)
        what = self.profile.merge_refused.get(kind)
        if what:
            raise common.Refused(f'{branch} is {MERGE_REFUSED[what]} (the flow\'s type {kind}): merged records the '
                                 f'merge of a work branch only; {after}')  # fmt: skip

    def path_index(self, path, after):
        """The index program of a work branch path: its own copy of the profile's index program when that program
        lies in the root (the code the merge judges); the profile's otherwise. Of an argv, the program's file alone
        (common.program_at) is the path's own, its other words as they are. common.Refused when the path holds no such
        copy."""
        index_py = self.profile.program('index_py')
        at = None if isinstance(index_py, str) else common.program_at(index_py)
        file = index_py if isinstance(index_py, str) else index_py[at] if at is not None else ''
        if not os.path.isabs(file) or not common.inside(file, self.profile.root):
            return index_py
        rel = os.path.relpath(os.path.realpath(file), os.path.realpath(self.profile.root))
        own = os.path.join(path, rel)
        if not os.path.isfile(own):
            raise common.Refused(f'{path} holds no copy of the index program ({rel}); {after}')
        return own if at is None else [*index_py[:at], own, *index_py[at + 1 :]]

    def judged_sha(self, path, rec, given, after, in_base_for=None):
        """The full sha of the commit the merge judged: given (a revision) or HEAD of the path. in_base_for: the work
        its refusal names, when the commit must be
        in <remote>/<base> of the path or of its source, or in the source's local <base> (the source: the record's,
        else the root). common.Refused when it names no commit or the base does not hold it."""
        source = rec.get('source') or self.profile.root
        base, remote = rec['base'], self.profile.remote
        if given is None:
            return common.rev(path, 'HEAD')
        sha = common.rev(path, given) or common.rev(source, given)
        if not sha:
            raise common.Refused(f'--sha {given} names no commit in {path} or {source}; {after}')
        if in_base_for is None:
            return sha
        places = ((path, f'refs/remotes/{remote}/{base}'), (source, f'refs/remotes/{remote}/{base}'),
                  (source, f'refs/heads/{base}'))  # fmt: skip
        if any(common.rev(repo, ref) and common.is_ancestor(repo, sha, ref) for repo, ref in places):
            return sha
        raise common.Refused(f'the work {in_base_for} ({path}): {base} does not hold {sha[:12]} yet: it is in neither '
                             f'{remote}/{base} nor the local {base} of {source}; merge it first; {after}')  # fmt: skip

    def steps_problem(self, index_py, data, name, told=False):
        """The refusal of a request run in several steps (steps.multi, the test of step start) with a step not done
        (index_py steps-left exit 1), naming the next step in the profile's word of a step; None otherwise (a request
        of one step or none, every step done). Steps the index cannot tell: a refusal too with told, else None (the
        copy of a remote that does not hold the request yet)."""
        spec = f'request:{name}'
        unit = self.profile.steps.unit if self.profile.steps else 'step'
        code, item, _ = requests.show(index_py, data, spec, self.profile.index_args)
        try:
            if code == 0 and not steps.multi(item):
                return None
        except common.Refused:
            pass
        code, left, said = requests.steps_left(index_py, data, spec, self.profile.index_args)
        if told and code != 0 and not (code == 1 and left):
            return f'the index could not say whether {spec} has {unit}s left: {said}'
        if code != 1 or not left:
            return None
        step_id, _, status = left[0].partition(' ')
        return (
            f'{spec} has a {unit} not done: its next {unit} is {step_id} ({status}); merged records a request '
            f'whose {unit}s are all done'
        )

    def steps_root(self, name):
        """The data root whose index the step check of merged reads before the move: the data root; inside a temporary
        clone of its remote (own_clone) whose index has no entry of request:<name> (a request written by hand, which
        goes there only with its move, by_hand), the checkout's, where the person wrote it."""
        data, _, index_py = self.profile.requests_layout()
        if not self.in_clone:
            return data['abs']
        code, _, _ = requests.show(index_py, data['abs'], f'request:{name}', self.profile.index_args)
        if code != 2:
            return data['abs']
        top, rel = self.checkout_top()
        return os.path.normpath(os.path.join(top, rel))

    def steps_refused(self, index_py, data, name, after):
        """common.Refused for a request with a step not done, or whose steps the index cannot tell, on the data root
        given."""
        problem = self.steps_problem(index_py, data, name, told=True)
        if problem:
            raise common.Refused(f'{problem}; {after}')
