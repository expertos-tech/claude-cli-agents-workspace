"""The data root and its transition commits: the repository that holds it (data_top, checkout_top), checks read on
a copy of it (data_problems, branch_copy), its branch and remote and how a refusal names them (data_branch,
data_remote, where), one transition commit made, said and pushed (transition, committed; the seams of the profile's
test points, test_hooks; the judge of a commit a stopped run left, pending), a transition commit made from what HEAD
holds, the changes another session did not commit set aside and put back on top (set_aside, blob_bytes, back_on_top,
file_on_top, merged_on_top, transition_from_head, kept_line), and the item of its index for a name (show).

A mixin of entry.Entry, whose methods it calls through self. Used alone, with the folder above ./workbranch/ on
sys.path (nothing runs on import): build the Profile and the Entry, then call:

    import argparse

    from workbranch.entry import Entry
    from workbranch.profile import Profile

    entry = Entry(Profile('/srv/acme/flow.json'), session=None, dry_run=True)
    print(entry.data_top(), entry.data_branch(), entry.show('request:invoice-total'))
"""

import os
import shutil
import subprocess
import tempfile

from . import common, points, requests, transition


def kept_line(path):
    """The line of an index file whose change not committed (another session's) stays on disk on top of the moves of
    a transition commit."""
    return f"{path} kept its change not committed (another session's?), on top of the moves"


class DataRoot:
    """The data root of the profile and the transition commits made on it."""

    # The data root and its transition commits.

    def data_top(self):
        """(the physical top of the repository holding the data root, the data root's path relative to it);
        common.Refused when that repository is no git repository: nothing of the index can move."""
        data = self.profile.data_root
        try:
            return transition.locate(data['repo'], data['abs'])
        except transition.NotARepository as error:
            raise common.Refused(f'{data["abs"]} is not a git repo: the request cannot move ({error}); nothing '
                                 'was changed') from error  # fmt: skip

    def checkout_top(self):
        """data_top of the checkout of the data root's repository: while a temporary clone stands for it (own_clone),
        that checkout, the one a person writes in."""
        top, rel = self.data_top()
        return (self.shown[1], rel) if self.in_clone else (top, rel)

    def data_problems(self, problems):
        """Runs problems(copy) on a copy of the data root at what this repository knows of its branch (no fetch, a
        temporary folder of its own, removed): the checks a transition commit would run, for --dry-run. On a data root
        of its own with a remote, the remote's branch as last fetched, where the transition is made (a commit of the
        branch the remote lacks never goes with it); with none, the branch as it is here."""
        data, _, _ = self.profile.requests_layout()
        top, rel = self.data_top()
        branch = self.data_branch()
        remote = self.data_remote()
        local = f'refs/heads/{branch}'
        ref = f'refs/remotes/{remote}/{branch}' if remote else local
        if data['in'] == 'own' and common.rev(top, ref) is None:
            ref = local
        tmp, copy = transition.remote_copy(top, common.rev(top, ref), rel, os.path.basename(data['abs']))
        try:
            return problems(copy) if copy else [f'{ref} holds no data root at {rel}']
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def branch_copy(self, problems):
        """data_problems on the branch of the data root where a transition is made, its remote fetched first when it
        has one (not with --dry-run, which reads it as last fetched; a fetch that fails reads it so too: the
        transition then refuses, naming why)."""
        remote = self.data_remote()
        if self.profile.data_root['in'] == 'own' and remote and not self.dry_run:
            top, _ = self.data_top()
            common.git(top, 'fetch', '-q', remote, check=False, timeout=120)
        return self.data_problems(problems)

    def data_branch(self):
        """The branch of the data root: the profile's, else (a data root of its own whose profile names none) the one
        checked out in its repository now; common.Refused for a detached HEAD there."""
        data = self.profile.data_root
        if data['branch']:
            return data['branch']
        top, _ = self.data_top()
        branch = common.out(top, 'symbolic-ref', '-q', '--short', 'HEAD', check=False)
        if not branch:
            raise common.Refused(f'the data root {top} is on a detached HEAD, and the profile names no data_root '
                                 'branch: check out its branch there; nothing was changed')  # fmt: skip
        return branch

    def data_remote(self):
        """The remote of the data root, or '' for none: the profile's, but for a data root of its own whose repository
        has no remote of that name (git remote get-url, no network), which is as one whose profile names none."""
        data = self.profile.data_root
        if not data['remote']:
            return ''
        if data['in'] == 'own':
            found = common.git(data['repo'], 'remote', 'get-url', data['remote'], check=False)
            if found.returncode != 0:
                return ''
        return data['remote']

    def where(self):
        """How the refusals name the branch of the data root."""
        remote, branch = self.data_remote(), self.data_branch()
        return f'{remote}/{branch}' if remote else branch

    def transition(self, title, operation, checks, body='', edited=(), nothing=None, first=None):
        """One transition commit on the data root (pushed when it has a remote); prints its line. edited: the paths,
        relative to its repository, of the files the caller edited that it carries, scanned for secrets first.
        nothing: the line printed when there is nothing to move (default: "nothing to move: <title>"). first: the
        commit made right before it and pushed with it (add_by_hand), or None. On a data root of its own, a file of
        the data root with changes not committed (another session's: an index file, the file of an item) is set aside
        while the commit is made from what HEAD holds, then put back on top of it (set_aside, back_on_top). In a
        temporary clone of the remote (own_clone) a push that fails is undone and refused."""
        data, _, index_py = self.profile.requests_layout()
        top, rel = self.data_top()
        hook, at_push = self.test_hooks(top)
        remote = self.data_remote()
        own = data['in'] == 'own'
        carried = {*edited, *(first.edited if first is not None else ())}
        old = common.rev(top, 'HEAD')
        if own:
            self.set_aside(top, rel, carried)
        done, kept = None, []
        try:
            done = transition.commit(
                top, rel, self.data_branch(), remote, title, operation, index_py, body=body, checks=checks,
                agent_marker=self.agent, say=self.warn, on='remote' if remote else 'head',
                index_args=self.profile.index_args, edited=edited, scanner=self.profile.scanner,
                pending=self.pending(top, rel), tell=self.say, clean='own' if own else 'repo',
                shape_line=True, hook=hook, at_push=at_push, first=first, hand=own, stays=not self.in_clone,
            )  # fmt: skip
        finally:
            if own:
                kept = self.back_on_top(top, old, done)
        done = self.committed(done, nothing or f'nothing to move: {title}')
        self.say_lines(kept)
        return done

    def set_aside(self, top, rel, carried):
        """Before a transition commit on a data root of its own: each file of the data root git tracks whose bytes on
        disk are not what HEAD holds (another session's change, not committed: an index file, the file of an item),
        and not one the commit carries (carried: paths relative to the repository), set aside: its bytes kept in
        self.aside and the file put as HEAD holds it, so the commit is made from what HEAD holds and the change never
        stops it; back_on_top brings it back. One set aside already (carry: an entry written by hand alone) is written
        as the commit starts from."""
        for path, (mine, start) in self.aside.items():
            if self.bytes_of(os.path.join(top, path)) == mine:
                with open(os.path.join(top, path), 'wb') as handle:
                    handle.write(start)
        status = transition.status_map(top)
        for path in sorted(status):
            if path in carried or path in self.aside or not transition.under(path, rel) or 'M' not in status[path]:
                continue
            head, mine = self.blob_bytes(top, f'HEAD:{path}'), self.bytes_of(os.path.join(top, path))
            if head is None or mine is None or head == mine:
                continue
            self.aside[path] = (mine, head)
            common.git(top, 'checkout', '-q', 'HEAD', '--', path)

    @staticmethod
    def blob_bytes(repo, name):
        """The bytes of the blob <commit>:<path> (name) in the repository, or None when it names none."""
        done = subprocess.run(['git', '-C', repo, 'cat-file', 'blob', name], capture_output=True, check=False,
                              env=dict(os.environ, **common.GIT_ENV), timeout=120)  # fmt: skip
        return done.stdout if done.returncode == 0 else None

    def back_on_top(self, top, old, done):
        """After a transition commit (done, what transition.commit returned; None, or an exception raised, when nothing
        was committed): each file set aside (set_aside, carry) gets its change back. Committed: an index file's change
        merged on top of what the commit holds by the index program (merge-driver <what the commit started from> <the
        change> <what it holds>), and the line "<path> kept its change not committed (another session's?), on top of
        the moves" returned when something of it stays; a merge that fails leaves the file as the person had it, one
        attention line; any other file as file_on_top says. Not committed: the file as the person had it. Returns those
        lines."""
        saved, self.aside = self.aside, {}
        made = done is not None and common.rev(top, 'HEAD') != old
        _, _, index_py = self.profile.requests_layout()
        lines = []
        for path, (mine, start) in sorted(saved.items()):
            full = os.path.join(top, path)
            if made and not path.endswith('/index.json'):
                lines += self.file_on_top(top, path, mine, start, old)
                continue
            now = self.bytes_of(full)
            if not made or now is None or mine == start:
                if not made or now is None:
                    self.restore_aside(top, {path: mine})
                continue
            why = self.merged_on_top(full, mine, start, now, index_py)
            if why:
                self.restore_aside(top, {path: mine})
                self.warn(f'attention: {path} on disk stays as it was: its change not committed cannot be merged with '
                          f'the moves ({why})')  # fmt: skip
            elif self.bytes_of(full) != now:
                lines.append(kept_line(path))
        return lines

    def file_on_top(self, top, path, mine, start, old):
        """After a transition commit from old to HEAD: the change a person left not committed in a file of the data
        root that is no index file (path; mine, its bytes; start, HEAD's at old), set aside for the commit, given back:
        a file the commit left as it was, at its path; a file the commit moved unchanged (gone from its path, the same
        bytes added at another), at its new path, moved with its edit; any other, at its path as the person had it, one
        attention line naming it. Returns the lines."""
        full = os.path.join(top, path)
        now = self.blob_bytes(top, f'HEAD:{path}')
        if now == start:
            self.restore_aside(top, {path: mine})
            return []
        if now is None and not os.path.lexists(full):
            added = common.out(top, 'diff', '--name-only', '--no-renames', '--diff-filter=A', old, 'HEAD', check=False)
            for to in added.splitlines():
                if self.blob_bytes(top, f'HEAD:{to}') == start and self.bytes_of(os.path.join(top, to)) == start:
                    self.restore_aside(top, {to: mine})
                    return []
        self.restore_aside(top, {path: mine})
        return [
            f"attention: {path} holds a change not committed (another session's?): it was left as it was; the "
            f'moves are committed (git -C {top} diff -- {path})'
        ]

    @staticmethod
    def merged_on_top(full, mine, start, now, index_py):
        """Writes into the file full the index program's merge of an index file: the change from start to mine (the
        person's bytes) on top of now (what the commit holds), all three bytes; None, or why it could not (the file
        left as it is)."""
        folder = tempfile.mkdtemp(prefix='workbranch-aside.')
        try:
            files = []
            for name, data in (('base', start), ('ours', mine), ('theirs', now)):
                files.append(os.path.join(folder, name, 'index.json'))
                os.makedirs(os.path.dirname(files[-1]))
                with open(files[-1], 'wb') as handle:
                    handle.write(data)
            done = transition.index_run(index_py, folder, 'merge-driver', *files)
            if done.returncode != 0:
                lines = [line for line in (done.stdout + done.stderr).splitlines() if line.strip()]
                return '; '.join(line.removeprefix('conflict: ') for line in lines) or f'exit {done.returncode}'
            with open(files[1], 'rb') as handle:
                merged = handle.read()
            with open(full, 'wb') as handle:
                handle.write(merged)
            return None
        except OSError as error:
            return str(error)
        finally:
            shutil.rmtree(folder, ignore_errors=True)

    def transition_from_head(self, title, spec, operation_on, body='', nothing=None, with_file=False, named=False):
        """One transition commit of the entry of spec in its index file, on a data root of its own, made from what HEAD
        holds and pushed when it has a remote, whatever is not committed there; prints its line. operation_on(data): the
        operation on the data root at data; spec None: the moves of the items the operation names, their files with
        their entries (a release); with_file: the item's file goes with it as it is on disk
        (transition.commit_from_head); named: its line names the branch pushed. With no remote, a file of the data root
        another session changed and did not commit is set aside while the commit is made, then given back on top of it
        (set_aside, back_on_top)."""
        data, _, index_py = self.profile.requests_layout()
        top, rel = self.data_top()
        hook, at_push = self.test_hooks(top)
        # With no remote, in place: another session's change not committed is set aside and comes back on top.
        here = data['in'] == 'own' and not self.in_clone and not self.dry_run and not self.data_remote()
        old, kept, done = common.rev(top, 'HEAD'), [], None
        if here:
            item = transition.item_in(index_py, data['abs'], spec, self.profile.index_args) if with_file else None
            parts = str((item or {}).get('path', '')).split('/')
            self.set_aside(top, rel, {transition.prefix_of(rel) + '/'.join(parts[1:])} if len(parts) > 2 else set())
        waiting = set(transition.index_files(transition.status_map(top), rel))
        try:
            done = transition.commit_from_head(
                top, rel, self.data_branch(), self.data_remote(), title, spec, operation_on, index_py, body=body,
                agent_marker=self.agent, say=self.warn, index_args=self.profile.index_args,
                scanner=self.profile.scanner, pending=self.pending(top, rel), tell=self.say, hook=hook,
                at_push=at_push, with_file=with_file, stays=not self.in_clone,
            )  # fmt: skip
        finally:
            if here:
                kept = self.back_on_top(top, old, done)
        done = self.committed(done, nothing or f'nothing changed: no commit {title}', named=named)
        self.say_lines(kept)
        head = common.rev(top, 'HEAD')
        if done is not None and waiting and head != old:
            changed = set(common.out(top, 'diff', '--name-only', '--no-renames', old, head).splitlines())
            left = transition.status_map(top)
            self.say_lines([kept_line(path) for path in sorted(waiting & changed) if path in left])
        return done

    def committed(self, done, nothing, named=False):
        """Prints the line of a transition commit (done, what transition.commit or commit_from_head returned), after
        the line of the commit made before it and before those of the commits it sat on, or nothing when it made none;
        returns done. named: the line names the branch pushed. The first commit of a run in a data root whose
        repository has no remote of the profile's name says it, one attention line."""
        if done is None:
            self.say(nothing)
            return None
        self.wrote = True
        state = 'pushed' if done.get('pushed', True) else 'committed, not pushed (no remote)'
        if done.get('kept'):
            state = 'committed, not pushed'
        if named and state == 'pushed':
            state = f'pushed to {self.data_branch()}'
        for made in (done.get('first'), done):
            if made and made['sha']:
                self.say(f'{made["title"]}: {made["sha"][:12]} {state}')
        if done['sha'] is None:
            self.say(nothing)
        for line in done.get('under', ()):
            self.say(line)
        data = self.profile.data_root
        if data['remote'] and not self.said_local and not self.data_remote():
            self.said_local = True
            self.warn(f'attention: {os.path.basename(data["abs"])} has no remote {data["remote"]}: the commit stays '
                      'local')  # fmt: skip
        return done

    def test_hooks(self, top):
        """The seams transition.commit is given for the profile's test_points, (hook, at_push): hook runs the line of
        after_checks, after_operation, before_commit and before_push at their moments, at_push the line of at_push
        while the push runs, each from top (the repository holding the data root). (None, None) with no test_points,
        so nothing runs."""
        lines = self.profile.test_points
        if not lines:
            return None, None

        def hook(moment):
            """Runs the line of a moment, when the profile gives one (at_push has its own seam)."""
            line = lines.get(moment.lower()) if moment != 'AT_PUSH' else None
            if line:
                points.run_line(line, top)

        def at_push(_moment):
            """Runs the line of at_push."""
            points.run_line(lines['at_push'], top)

        return (hook if set(lines) - {'at_push'} else None), (at_push if 'at_push' in lines else None)

    def pending(self, top, rel):
        """The judge transition.commit is given of a commit a stopped run left unpushed on the data root's branch:
        pending(parent, sha, title), the shape of the transition its title names (requests.pending_shape, given the
        commit's body), each item read on a copy of the data root at that commit (removed after)."""
        data, statuses, index_py = self.profile.requests_layout()
        name = os.path.basename(data['abs'])

        def item_at(commit, spec):
            """The item of the index of the data root at commit, or None."""
            tmp, copy = transition.remote_copy(top, commit, rel, name)
            try:
                code, item, _ = requests.show(index_py, copy, spec, self.profile.index_args) if copy else (2, None, '')
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
            return item if code == 0 else None

        def pending(parent, sha, title):
            """The shape of the transition the title names, or None."""
            body = common.out(top, 'log', '-1', '--format=%b', sha, check=False)
            return requests.pending_shape(title, statuses, item_at, parent, sha, body=body)

        return pending

    def show(self, spec, root=None):
        """The item of the index of the data root (or root) for spec; common.Refused when the index has none."""
        data, _, index_py = self.profile.requests_layout()
        code, item, said = requests.show(index_py, root or data['abs'], spec, self.profile.index_args)
        if code != 0:
            raise common.Refused(f'{spec}: {said}')
        return item
