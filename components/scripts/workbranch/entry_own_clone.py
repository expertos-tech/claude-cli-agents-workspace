"""A data root in a repository of its own with a remote: every transition made in a temporary clone of that remote
(own_clone, own_clone_of; shown_path names the checkout the clone stands for in the lines printed), what a person
wrote or edited by hand of a request and did not commit, carried into the commits (by_hand, hand_found, add_by_hand,
say_by_hand, carry, entry_alone, blob_at, bytes_of), the checkout brought to what was pushed (follow_checkout,
restore_aside), and the lines that follow a start (next_open, open_line, say_request).

A mixin of entry.Entry, whose methods it calls through self. Used alone, with the folder above ./workbranch/ on
sys.path (nothing runs on import): build the Profile and the Entry, then call
it inside own_clone(), as ./workbranch.py runs drop:

    import argparse

    from workbranch.entry import Entry
    from workbranch.profile import Profile

    entry = Entry(Profile('/srv/acme/flow.json'), session=None, dry_run=True)
    with entry.own_clone():
        entry.drop(argparse.Namespace(name='invoice-total', reason=None, substitute=None, work=None))
"""

import contextlib
import json
import os
import re
import shutil
import tempfile

from . import common, requests, transition


class OwnClone:
    """The temporary clone of the remote of a data root of its own, and what goes into it by hand."""

    def by_hand(self, name):
        """What a person wrote or edited by hand of request:<name> and did not commit, on a data root of its own, read
        in its checkout (checkout_top): (new, edited), paths relative to its repository. new: the request's file and
        the index.json of its collection, when HEAD has no entry of the request (they go in the commit add_by_hand
        makes: the file and, of the index, that entry alone); edited: the request's file, when HEAD has its entry and
        the file is changed (a start commits it first, add_by_hand too; a merged takes it in the move itself). Both made
        ready for the commit (carry). ([], []) for a data root inside the work repository, or nothing of the request
        uncommitted. A branch with no index yet has no entry: the index.json written by hand is its first one. Any
        other change of the index.json, of another entry or of the entry of a request HEAD has, may be another
        session's: it never stops the move and never goes into its commit. common.Refused, nothing written, for a
        request whose entry HEAD has and whose file it does not (it is committed by path first)."""
        found = self.hand_found(name)
        if found is None:
            return [], []
        top, spec, file, index, item, new, edited = found
        if (new or edited) and not self.dry_run:
            self.carry(top, spec, file, index if new else None, item)
        return new, edited

    def hand_found(self, name):
        """What by_hand reads, nothing set aside: None for a data root inside the work repository or a request with
        no path; else (the checkout's repository, the spec, the request's file, the index.json of its collection, its
        entry as the index here holds it or None, new, edited), paths relative to that repository. common.Refused as
        by_hand, nothing written."""
        data, _, index_py = self.profile.requests_layout()
        if data['in'] != 'own':
            return None
        spec, options = f'request:{name}', self.profile.index_args
        top, rel = self.checkout_top()
        name_of = os.path.basename(data['abs'])
        tmp, copy = transition.remote_copy(top, common.rev(top, 'HEAD'), rel, name_of)
        try:
            code, was, _ = requests.show(index_py, copy, spec, options) if copy else (2, None, '')
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        known = code != 2  # 1: an entry whose file HEAD does not have
        code, now, _ = requests.show(index_py, os.path.normpath(os.path.join(top, rel)), spec, options)
        item = now if code == 0 else was if known else None
        parts = str((item or {}).get('path', '')).split('/')
        if len(parts) < 3:
            return None
        prefix = transition.prefix_of(rel)
        file, index = prefix + '/'.join(parts[1:]), f'{prefix}{parts[1]}/index.json'
        status = transition.status_map(top)
        if known and file in status and common.git(top, 'cat-file', '-e', f'HEAD:{file}', check=False).returncode != 0:
            raise common.Refused(f'{file} is not committed: commit it by path first; nothing was changed')
        changed = file in status or common.git(top, 'check-ignore', '-q', '--', file, check=False).returncode == 0
        if known:
            new, edited = [], [file] if changed else []
        else:
            new, edited = ([file, index] if changed or index in status else []), []
        return top, spec, file, index, (now if code == 0 else None), new, edited

    def add_by_hand(self, name, paths, known=False, body=None):
        """The commit "chore(requests): add <name>" made right before the move of a request written by hand (paths, from
        by_hand): its file and its index entry alone, or, known to the branch, its edited file alone; scanned for
        secrets first, checked by the index program's shape (--add, --edited). body: its body (None: the line saying
        which). A transition.Written, or None when there is nothing to add."""
        if not paths:
            return None
        spec = f'request:{name}'

        def operation(move):
            """Writes nothing: the person's files are the move; its shape."""
            move.items = [spec]
            move.shape = [spec, '--edited' if known else '--add']

        if body is None:
            written = '- the request file and its index entry, written by hand, scanned for secrets first'
            body = requests.EDITED if known else written
        return transition.Written(f'chore(requests): add {name}', operation, body, tuple(paths))

    def say_by_hand(self, name, new, edited):
        """The dry-run lines of what by_hand found: new, what goes in a commit of its own first; edited, what goes in
        the commit of the move."""
        if new:
            self.say(f'dry-run: would scan {", ".join(new)} for secrets and commit chore(requests): add {name} on '
                     f'{self.where()}')  # fmt: skip
        if edited:
            self.say(f'dry-run: would scan {", ".join(edited)} for secrets, its edit in the commit of the move')

    # A data root of its own with a remote: every transition in a temporary clone of that remote.

    @contextlib.contextmanager
    def own_clone(self):
        """With a data root of its own whose repository has the remote, and no --dry-run: the body runs with the data
        root of a temporary clone of that remote, on its branch as the remote holds it (own_clone_of), so every
        transition commit is made and pushed from there, and nothing of it stays when it is refused; then, when one was
        made, the checkout follows (follow_checkout). Nothing of the checkout goes into the clone, neither a commit the
        remote lacks nor a change not committed, but what a person wrote by hand of the request moved (by_hand,
        carry). Anything else: the body runs on the data root as it is. Nested calls clone once."""
        data = self.profile.data_root
        if self.in_clone or self.dry_run or data is None or data['in'] != 'own' or not self.data_remote():
            yield
            return
        top, rel = self.data_top()
        branch, remote = self.data_branch(), self.data_remote()
        head = common.out(top, 'symbolic-ref', '-q', '--short', 'HEAD', check=False) or 'a detached HEAD'
        if head != branch:
            raise common.Refused(f'{top}: the repository is on {head}, not {branch}: a transition of its data root '
                                 f'goes on {branch}, checked out there; nothing was changed')  # fmt: skip
        tmp, clone = self.own_clone_of(top, branch, remote)
        self.profile.data_root = {**data, 'repo': clone, 'abs': os.path.normpath(os.path.join(clone, rel)),
                                  'branch': branch}  # fmt: skip
        self.in_clone, self.shown, self.carried = True, (clone, top), {}
        settled = {}
        try:
            yield
            left = transition.status_map(clone)
            settled = {path: blob for path, blob in self.carried.items() if path not in left}
        except common.Usage as error:
            raise common.Usage(self.shown_path(str(error))) from error
        except common.Refused as error:
            raise common.Refused(self.shown_path(str(error))) from error
        finally:
            self.profile.data_root, self.in_clone, self.shown, self.carried = data, False, None, {}
            shutil.rmtree(tmp, ignore_errors=True)
        if self.wrote:
            self.follow_checkout(top, branch, remote, settled)

    def shown_path(self, text):
        """text with the temporary clone of the data root (own_clone) written as the checkout it stands for, so a
        line printed from inside it names a path that stays."""
        return text.replace(self.shown[0], self.shown[1]) if self.shown else text

    def own_clone_of(self, top, branch, remote):
        """A temporary clone of the remote of the data root's repository top, on branch as the remote holds it, inside
        top's git folder, named as top, its remote of the same name, that runs top's own git hooks and ignores what
        top's info/exclude ignores too. Nothing of top goes into it: the commits of branch the remote lacks stay in top
        alone, never pushed by a transition, and so do its changes not committed (carry brings a request a person wrote
        by hand). Returns (the folder, the clone). common.Refused when the remote cannot be cloned or the clone
        prepared: nothing was changed."""
        url = common.out(top, 'remote', 'get-url', remote)
        if not re.match(r'^[A-Za-z][A-Za-z0-9+.-]*://', url) and not os.path.isabs(url) and ':' not in url:
            url = os.path.normpath(os.path.join(top, url))
        gitdir = common.out(top, 'rev-parse', '--absolute-git-dir')
        tmp = tempfile.mkdtemp(prefix='workbranch-moves.', dir=gitdir)
        clone = os.path.join(tmp, os.path.basename(top))
        done = common.git(tmp, 'clone', '-q', '--no-local', '-o', remote, '-b', branch, '--', url, clone, check=False,
                          timeout=300)  # fmt: skip
        if done.returncode != 0:
            shutil.rmtree(tmp, ignore_errors=True)
            why = ' '.join((done.stderr or done.stdout).split()) or f'exit {done.returncode}'
            raise common.Refused(f'could not fetch {remote}/{branch} of {top} ({why}): nothing was changed')
        try:
            hooks = common.out(top, 'rev-parse', '--path-format=absolute', '--git-path', 'hooks')
            common.git(clone, 'config', 'core.hooksPath', hooks)
            exclude = common.out(top, 'rev-parse', '--path-format=absolute', '--git-path', 'info/exclude')
            if os.path.isfile(exclude):
                target = common.out(clone, 'rev-parse', '--path-format=absolute', '--git-path', 'info/exclude')
                os.makedirs(os.path.dirname(target), exist_ok=True)
                shutil.copyfile(exclude, target)
        except (common.Refused, OSError) as error:
            shutil.rmtree(tmp, ignore_errors=True)
            raise common.Refused(f'the temporary clone of {top} could not be prepared ({error}): nothing was '
                                 f'changed') from error  # fmt: skip
        return tmp, clone

    def carry(self, top, spec, file, index=None, item=None):
        """What a person wrote by hand of a request in the checkout top of a data root of its own (by_hand), made ready
        for its commit. Inside a temporary clone (own_clone): its file, when it is not committed as it is, copied there
        as it is, once the clone's HEAD holds its path as the checkout's HEAD does; with index (a request HEAD has no
        entry of) and item (its entry on disk), that entry alone in the clone's index file (entry_alone): another change
        of that file stays in the checkout. Each path so brought is kept in self.carried with the blob of the checkout's
        file (the index only when it holds no other change), so the checkout takes them as its own copy of what was
        committed (follow_checkout). On the checkout itself (no remote): only the index file, when it holds another
        change: set aside (self.aside) and written with that entry alone, so the commit holds no other change and
        back_on_top brings it back on top. common.Refused, nothing committed: the file or the index changed on the
        remote since this checkout, or the entry does not merge there."""
        after = 'nothing was changed'
        clone = self.shown[0] if self.in_clone else None
        if clone and (file in transition.status_map(top)
                      or common.git(top, 'check-ignore', '-q', '--', file, check=False).returncode == 0):  # fmt: skip
            source = os.path.join(top, file)
            here = common.out(top, 'hash-object', '--', file) if os.path.isfile(source) else ''
            if here and not os.path.islink(source) and here != self.blob_at(clone, file):
                if self.blob_at(clone, file) != self.blob_at(top, file):
                    raise common.Refused(
                        f'{file} changed on {self.where()} since this checkout: bring it in first '
                        f'(git -C {top} merge --ff-only {self.where()}), then run it again; {after}'
                    )
                target = os.path.join(clone, file)
                os.makedirs(os.path.dirname(target), exist_ok=True)
                shutil.copy2(source, target)
                self.carried[file] = here
        if index is None or item is None:
            return
        disk = os.path.join(top, index)
        mine, head = self.bytes_of(disk), self.blob_bytes(top, f'HEAD:{index}')
        target = os.path.join(clone, index) if clone else disk
        if mine is None:
            return
        if head is None:
            # The first index of the branch: the file written by hand, whole.
            if clone and os.path.lexists(target):
                raise common.Refused(
                    f'{index} changed on {self.where()} since this checkout: bring it in first '
                    f'(git -C {top} merge --ff-only {self.where()}), then run it again; {after}'
                )
            if clone:
                os.makedirs(os.path.dirname(target), exist_ok=True)
                shutil.copyfile(disk, target)
                self.carried[index] = common.out(top, 'hash-object', '--', index)
            return
        alone, others = self.entry_alone(head, mine, item)
        if not clone and not others:
            return
        ours = self.bytes_of(target) if clone else head
        if ours is None:
            raise common.Refused(
                f'{index} changed on {self.where()} since this checkout: bring it in first '
                f'(git -C {top} merge --ff-only {self.where()}), then run it again; {after}'
            )
        merged = os.path.join(tempfile.mkdtemp(prefix='workbranch-entry.'), 'index.json')
        try:
            with open(merged, 'wb') as handle:
                handle.write(ours)
            _, _, index_py = self.profile.requests_layout()
            why = self.merged_on_top(merged, alone, head, ours, index_py)
            if why:
                raise common.Refused(f'the entry of {spec} in {index} does not merge with the index of {self.where()} '
                                     f'({why}): {after}')  # fmt: skip
            if not clone:
                # Written by set_aside, inside the transition that puts it back.
                self.aside[index] = (mine, self.bytes_of(merged))
                return
            if not others:
                self.carried[index] = common.out(top, 'hash-object', '--', index)
            shutil.copyfile(merged, target)
        finally:
            shutil.rmtree(os.path.dirname(merged), ignore_errors=True)

    @staticmethod
    def entry_alone(head, mine, item):
        """(the bytes of the index file head, HEAD's, with the entry of item as mine, the one on disk, holds it, as
        JSON; whether mine holds another change than that entry). The index file: {"items": [...]}, each item with its
        kind and name."""
        key = (item.get('kind'), item.get('name'))

        def items(data):
            """The items of the bytes of an index file, [] for none."""
            try:
                found = json.loads(data.decode('utf-8')) if data.strip() else {}
            except (ValueError, UnicodeDecodeError):
                return []
            return [one for one in found.get('items', []) if isinstance(one, dict)] if isinstance(found, dict) else []

        def others(found):
            """The entries of the other items, comparable."""
            return sorted(json.dumps(one, sort_keys=True) for one in found if (one.get('kind'), one.get('name')) != key)

        try:
            whole = json.loads(head.decode('utf-8')) if head.strip() else {}
        except (ValueError, UnicodeDecodeError):
            whole = {}
        whole = whole if isinstance(whole, dict) else {}
        mine_items = [one for one in items(mine) if (one.get('kind'), one.get('name')) == key] or [item]
        kept = [one for one in items(head) if (one.get('kind'), one.get('name')) != key]
        text = json.dumps({**whole, 'items': kept + mine_items[:1]}, indent=2) + '\n'
        return text.encode('utf-8'), others(items(head)) != others(items(mine))

    @staticmethod
    def blob_at(repo, path, commit='HEAD'):
        """The blob of path at the commit in the repository, '' when it holds none there."""
        return common.out(repo, 'rev-parse', '-q', '--verify', f'{commit}:{path}', check=False)

    def follow_checkout(self, top, branch, remote, settled=None):
        """After a transition pushed from a temporary clone: the checkout top fast-forwarded to <remote>/<branch> when
        nothing in it is uncommitted, its own copies of what was pushed set aside first: a file identical to what the
        tip holds at its path (or gone from both), and one carried into the clone and committed there, unchanged since
        (settled: their blobs, '' for one deleted); nothing printed. Otherwise it stays, HEAD and files as they were,
        one attention line naming why: commits of its own the remote lacks ("holds commits its remote lacks"), files
        not committed ("could not fast-forward to the pushed commit (changes not committed in <files>)"), another
        branch checked out, a remote that cannot be fetched."""
        settled = settled or {}
        stays = f'attention: the checkout of {top}'
        again = f'git -C {top} merge --ff-only {remote}/{branch} once it has nothing uncommitted'
        done = common.git(top, 'fetch', '-q', remote, check=False, timeout=120)
        if done.returncode != 0:
            self.warn(f'{stays} stays as it was, HEAD and files: {remote} could not be fetched: '
                      f'{" ".join(done.stderr.split())}')  # fmt: skip
            return
        tip = common.rev(top, f'refs/remotes/{remote}/{branch}')
        head = common.rev(top, 'HEAD')
        if tip is None or head == tip:
            return
        if common.out(top, 'symbolic-ref', '-q', '--short', 'HEAD', check=False) != branch:
            self.warn(f'{stays} stays as it was, HEAD and files: it is not on {branch}')
            return
        if not common.is_ancestor(top, head, tip):
            self.warn(f'{stays} holds commits its remote lacks: it stays as it was, HEAD and files (git -C {top} log '
                      f'{remote}/{branch}..HEAD)')  # fmt: skip
            return
        aside, left = {}, []
        for path in sorted(transition.status_map(top)):
            full = os.path.join(top, path)
            here = common.out(top, 'hash-object', '--', path, check=False) if os.path.isfile(full) else ''
            if here == self.blob_at(top, path, tip) or (path in settled and here == settled[path]):
                aside[path] = self.bytes_of(full)
            else:
                left.append(path)
        if left:
            self.warn(f'{stays} could not fast-forward to the pushed commit (changes not committed in '
                      f'{", ".join(left)}): it stays as it was, HEAD and files; {again}')  # fmt: skip
            return
        tracked = set(common.out(top, 'ls-files', '--', *aside).splitlines()) if aside else set()
        for path in aside:
            if path in tracked:
                common.git(top, 'checkout', '-q', 'HEAD', '--', path)
            elif os.path.lexists(os.path.join(top, path)):
                os.remove(os.path.join(top, path))
        moved = common.git(top, 'merge', '-q', '--ff-only', tip, check=False)
        if moved.returncode != 0:
            self.restore_aside(top, aside)
            self.warn(f'{stays} could not fast-forward to the pushed commit ({" ".join(moved.stderr.split())}): it '
                      f'stays as it was, HEAD and files; {again}')  # fmt: skip

    @staticmethod
    def restore_aside(top, saved):
        """Writes back the files follow_checkout set aside (saved: {path: its bytes, None for none})."""
        for path, data in saved.items():
            full = os.path.join(top, path)
            if data is None:
                continue
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, 'wb') as handle:
                handle.write(data)

    @staticmethod
    def bytes_of(full):
        """The bytes of a regular file, None for a path that holds none."""
        if not os.path.isfile(full) or os.path.islink(full):
            return None
        with open(full, 'rb') as handle:
            return handle.read()

    def next_open(self, name, branch):
        """After a start: "request: <file> (in progress); next: <command> open <branch> --request <name>", the command
        the profile's (else this program's name), <type>/<slug> for a start with no --branch; "dry-run: next: ..." with
        --dry-run."""
        then = self.open_line(name, branch)
        if self.dry_run:
            self.say(f'dry-run: {then}')
            return
        self.say_request(name, self.profile.statuses.doing, f'in progress); {then}')

    def open_line(self, name, branch=None):
        """The open a request in doing runs next: "next: <command> open <branch> --request <name>"."""
        return f'next: {self.profile.command} open {branch or "<type>/<slug>"} --request {name}'

    def say_request(self, name, status, note):
        """Prints where a move left the request's file: "request: <file> (<note>" (the note closes its bracket)."""
        folder = f'{os.path.basename(self.profile.data_root["abs"])}/{self.profile.statuses.requests}'
        self.say(f'request: {folder}/{status}/{name}.md ({note}')
