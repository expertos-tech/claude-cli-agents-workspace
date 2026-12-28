"""The moves of one git command: the branches and tags it creates, moves, forces or deletes, here or on a remote.

Command(repo, inline, table, state) judges one git command in a repo.Repo, with the -c values of the command (inline),
the table of table.load_table and the state of the line (a dict its commands share: the current branch once a command
of the line switched). run(sub, args) adds its moves to moves, each {'type': 'branch' | 'tag', 'ref', 'action',
'where': 'local' | 'remote <name>'}: push and its refspecs, fetch and pull, merge, commit, cherry-pick, revert, am,
rebase, reset, branch, tag, checkout, switch, worktree add, update-ref, filter-branch and filter-repo. A command that
may move a ref and cannot be read raises common.Unclear. Every move is listed, whatever the table: the judgement keeps
those of a permanent branch or a judged tag.

Alone, with the folder ./flow-verdict/ on sys.path:

    from flow_verdict.moves import Command
    from flow_verdict.repo import Repo
    command = Command(Repo('/srv/acme'), {}, {'permanent': ['main'], 'tags': ['*'], 'allow': []}, {})
    command.run('push', ['origin', 'HEAD:main', '--force'])
    print(command.moves)   # [{'type': 'branch', 'ref': 'main', 'action': 'push-force', 'where': 'remote origin'}]
"""

import os
import re

from .common import UNREADABLE, Unclear, clear
from .options import BRANCH_LIST, TAG_LIST, VALUED, Options
from .table import is_glob

UNKNOWN, LOST = object(), object()  # the current branch not read yet; switched to a branch that cannot be told


class Command:
    """One git command judged: the repository, the -c values, the table, the state of the line (the current branch
    once a command of it switched) and the moves found."""

    def __init__(self, repo, inline, table, state):
        """Keeps what the command is judged with."""
        self.repo, self.inline, self.table, self.state = repo, inline, table, state
        self.moves = []

    def current(self):
        """The current branch at this point of the line; None when HEAD is detached. Raises Unclear when an earlier
        command of the line switched to a branch that cannot be told."""
        current = self.state.get('current', UNKNOWN)
        if current is UNKNOWN:
            current = self.state['current'] = self.repo.current()
        if current is LOST:
            raise Unclear('an earlier command of the line switched to a branch that cannot be told')
        return current

    def switched(self, opts, sub):
        """Follows a switch of the current branch by git checkout or switch (-b, -c, -B, -C, --orphan, a branch,
        --detach); a checkout of paths switches nothing."""
        new = opts.value('b', 'B', 'c', 'C', 'create', 'force-create', 'orphan')
        if new:
            self.state['current'] = new
        elif opts.has('detach') or (sub == 'switch' and opts.has('d')):
            self.state['current'] = None
        elif opts.paths is None and len(opts.operands) == 1 and not opts.has('p', 'patch'):
            target = opts.operands[0]
            if any(mark in target for mark in UNREADABLE) or target == '-':
                self.state['current'] = LOST
            elif self.repo.has(f'refs/heads/{target}'):
                self.state['current'] = target
            elif self.repo.commit_of(target):
                self.state['current'] = None

    def add(self, kind, ref, action, where='local'):
        """Records a move of a branch or a tag."""
        if ref:
            self.moves.append({'type': kind, 'ref': ref, 'action': action, 'where': where})

    def branch(self, name, action, where='local'):
        """Records a move of a branch."""
        self.add('branch', name, action, where)

    def kind_of(self, name):
        """'tag' for a name that is a local tag and no local branch, else 'branch'."""
        if self.repo.has(f'refs/tags/{name}') and not self.repo.has(f'refs/heads/{name}'):
            return 'tag'
        return 'branch'

    def full(self, ref, default):
        """(type, short name) of a ref: refs/heads/ a branch, refs/tags/ a tag, any other refs/ none, a bare name
        the default type."""
        for prefix, kind in (('refs/heads/', 'branch'), ('refs/tags/', 'tag')):
            if ref.startswith(prefix):
                return kind, ref[len(prefix) :]
        if ref.startswith('refs/'):
            return None, None
        return default, ref

    def permanents_named(self):
        """The permanent branches of the table that are names, not globs."""
        return [name for name in self.table['permanent'] if not is_glob(name)]

    # -- push

    def push(self, opts):
        """git push."""
        repo, current = self.repo, self.current()
        if opts.has('n', 'dry-run'):
            return
        remote = opts.value('repo') or (opts.operands[0] if opts.operands else None)
        if remote is None:
            remote = (
                (repo.config(f'branch.{current}.pushRemote', self.inline) if current else None)
                or repo.config('remote.pushDefault', self.inline)
                or (repo.config(f'branch.{current}.remote', self.inline) if current else None)
                or 'origin'
            )
        where = f'remote {remote}'
        specs = opts.operands[1:] + (opts.paths or [])
        force = opts.has('f', 'force', 'force-with-lease', 'mirror')
        action = 'push-force' if force else 'push'
        if opts.has('mirror'):
            for name in sorted(set(repo.branches() + self.permanents_named())):
                self.branch(name, 'push-force', where)
            for name in repo.tags():
                self.add('tag', name, 'push-force', where)
            return
        if opts.has('d', 'delete'):
            for spec in specs:
                kind, name = self.full(clear(spec, 'the ref'), None)
                self.add(kind or self.kind_of(name), name, 'push-delete', where) if kind or name else None
            return
        if opts.has('prune'):
            for name in self.permanents_named():
                if name not in repo.branches():
                    self.branch(name, 'push-delete', where)
        if opts.has('all', 'branches'):
            for name in repo.branches():
                self.branch(name, action, where)
        if opts.has('tags'):
            for name in repo.tags():
                self.add('tag', name, action, where)
        if opts.has('follow-tags'):
            for name in repo.tags(annotated=True):
                self.add('tag', name, 'push', where)
        for spec in specs:
            self.refspec(clear(spec, 'the refspec'), force, where, current)
        if specs or opts.has('all', 'branches', 'tags'):
            return
        configured = repo.config_all(f'remote.{remote}.push', self.inline)
        for spec in configured:
            self.refspec(spec, force, where, current)
        mode = (repo.config('push.default', self.inline) or 'simple').lower()
        if configured or mode == 'nothing':
            return
        if mode == 'matching':
            self.refspec(':', force, where, current)
        elif current and mode in ('upstream', 'tracking'):
            merge = repo.config(f'branch.{current}.merge', self.inline) or current
            self.branch(self.full(merge, 'branch')[1], action, where)
        elif current:
            self.branch(current, action, where)

    def refspec(self, spec, force, where, current):
        """The moves of one push refspec ([+]<src>[:<dst>])."""
        repo = self.repo
        plus = spec.startswith('+')
        spec = spec[1:] if plus else spec
        action = 'push-force' if force or plus else 'push'
        if spec == ':':
            for name in repo.branches():
                self.branch(name, action, where)
            return
        source, colon, target = spec.partition(':')
        if colon and not source:
            kind, name = self.full(target, None)
            self.add(kind or self.kind_of(name), name, 'push-delete', where)
            return
        if '*' in source:
            pattern = re.compile(re.escape(source).replace(r'\*', '(.*)') + '$')
            for prefix in ('refs/heads/', 'refs/tags/'):
                for name, _ in repo.refs(prefix):
                    found = pattern.match(prefix + name) or (prefix == 'refs/heads/' and pattern.match(name))
                    if found:
                        kind, short = self.full(
                            (target or source).replace('*', found.group(1)),
                            'tag' if prefix == 'refs/tags/' else 'branch',
                        )
                        self.add(kind, short, action, where)
            return
        if source in ('HEAD', '@'):
            source_kind, source_name = 'branch', current
        elif source.startswith('refs/'):
            source_kind, source_name = self.full(source, None)
        elif repo.has(f'refs/heads/{source}') or repo.has(f'refs/tags/{source}'):
            source_kind, source_name = self.kind_of(source), source
        else:
            source_kind, source_name = 'branch', None  # a commit: only with a destination
        if colon:
            kind, name = self.full(target, source_kind or 'branch')
        else:
            kind, name = source_kind, source_name
        self.add(kind, name, action, where)

    # -- fetch and pull

    def fetched(self, specs, force):
        """The moves of fetch refspecs into a local branch or tag (src:dst, tag <name>)."""
        words = list(specs)
        while words:
            spec = clear(words.pop(0), 'the refspec')
            if spec == 'tag' and words:
                self.add('tag', clear(words.pop(0), 'the tag'), 'fetch-force' if force else 'fetch')
                continue
            plus = spec.startswith('+')
            _, colon, target = (spec[1:] if plus else spec).partition(':')
            if colon and target:
                kind, name = self.full(target, 'branch')
                self.add(kind, name, 'fetch-force' if force or plus else 'fetch')

    def fetch(self, opts):
        """git fetch."""
        if opts.has('dry-run') or opts.has('all', 'multiple'):
            return
        specs = opts.operands[1:] + (opts.paths or [])
        if not specs:
            current = self.current()
            remote = (
                opts.operands[0]
                if opts.operands
                else ((self.repo.config(f'branch.{current}.remote', self.inline) if current else None) or 'origin')
            )
            specs = self.repo.config_all(f'remote.{remote}.fetch', self.inline)
        self.fetched(specs, opts.has('f', 'force'))

    def pull(self, opts):
        """git pull: its refspecs into local refs, then a merge or a rebase of the current branch."""
        if opts.has('dry-run'):
            return
        self.fetched(opts.operands[1:], opts.has('f', 'force'))
        current = self.current()
        if not current:
            return
        rebase = opts.value('rebase')
        if opts.has('no-rebase'):
            rebase = 'false'
        elif rebase is None and opts.has('rebase', 'r'):
            rebase = 'true'
        elif rebase is None:
            rebase = (
                self.repo.config(f'branch.{current}.rebase', self.inline)
                or self.repo.config('pull.rebase', self.inline)
                or 'false'
            )
        if rebase.lower() not in ('false', 'no', 'off', '0'):
            self.branch(current, 'pull-rebase')
        elif opts.has('squash') or (opts.has('no-commit') and opts.has('no-ff')):
            return
        elif opts.has('ff-only') or (
            not opts.has('ff', 'no-ff') and (self.repo.config('pull.ff', self.inline) or '').lower() == 'only'
        ):
            self.branch(current, 'pull-ff-only')
        else:
            self.branch(current, 'pull')

    # -- on the current branch

    def merge(self, opts):
        """git merge."""
        if opts.has('abort', 'quit', 'squash') or (opts.has('no-commit') and opts.has('no-ff')):
            return
        only = opts.has('ff-only') or (
            not opts.has('ff', 'no-ff', 'continue')
            and (self.repo.config('merge.ff', self.inline) or '').lower() == 'only'
        )
        self.branch(self.current(), 'merge-ff-only' if only else 'merge')

    def commit(self, opts):
        """git commit."""
        if not opts.has('dry-run'):
            self.branch(self.current(), 'commit-amend' if opts.has('amend') else 'commit')

    def sequence(self, opts, action):
        """git cherry-pick, revert and am: a commit on the current branch, but for an abort or no commit."""
        if not opts.has('abort', 'quit', 'n', 'no-commit', 'show-current-patch'):
            self.branch(self.current(), action)

    def rebase(self, opts):
        """git rebase: the branch it names, else the current one; --continue and --skip, the branch being
        rebased."""
        if opts.has('abort', 'quit', 'show-current-patch', 'edit-todo'):
            return
        if opts.has('continue', 'skip'):
            for folder in ('rebase-merge', 'rebase-apply'):
                try:
                    with open(os.path.join(self.repo.gitdir, folder, 'head-name'), encoding='utf-8') as handle:
                        kind, name = self.full(handle.read().strip(), None)
                except OSError:
                    continue
                if kind == 'branch':
                    self.branch(name, 'rebase')
            return
        operands = opts.operands
        named = operands[0] if opts.has('root') and operands else (operands[1] if len(operands) > 1 else None)
        self.branch(clear(named, 'the branch') or self.current(), 'rebase')
        if named:
            self.state['current'] = named

    def reset(self, opts):
        """git reset: the current branch, when it names a commit other than HEAD and no path."""
        if opts.has('p', 'patch', 'pathspec-from-file') or opts.paths or len(opts.operands) != 1:
            return
        target = self.repo.commit_of(clear(opts.operands[0], 'the commit'))
        if target and target != self.repo.commit_of('HEAD'):
            self.branch(self.current(), 'reset')

    # -- branches and tags

    def create(self, name, force):
        """A branch created, or reset with force; none when it exists and there is no force."""
        exists = self.repo.has(f'refs/heads/{clear(name, "the branch")}')
        if force and exists:
            self.branch(name, 'branch-force')
        elif not exists:
            self.branch(name, 'branch-create')

    def branch_command(self, opts):
        """git branch."""
        names = [clear(name, 'the branch') for name in opts.operands]
        if opts.has('d', 'D', 'delete'):
            if not opts.has('r', 'remotes'):
                for name in names:
                    if self.repo.has(f'refs/heads/{name}'):
                        self.branch(name, 'branch-delete')
            return
        for flags, action in ((('m', 'M', 'move'), 'branch-rename'), (('c', 'C', 'copy'), 'branch-copy')):
            if opts.has(*flags):
                if not names:
                    return
                old, new = (names[0], names[1]) if len(names) > 1 else (self.current(), names[0])
                if old and self.repo.has(f'refs/heads/{old}'):
                    if action == 'branch-rename':
                        self.branch(old, action)
                    self.branch(new, action)
                return
        if names and not opts.has(*BRANCH_LIST):
            self.create(names[0], opts.has('f', 'force'))

    def tag(self, opts):
        """git tag."""
        names = [clear(name, 'the tag') for name in opts.operands]
        if opts.has('d', 'delete'):
            for name in names:
                if self.repo.has(f'refs/tags/{name}'):
                    self.add('tag', name, 'tag-delete')
            return
        if not names or opts.has(*TAG_LIST):
            return
        exists = self.repo.has(f'refs/tags/{names[0]}')
        if exists and opts.has('f', 'force'):
            self.add('tag', names[0], 'tag-force')
        elif not exists:
            self.add('tag', names[0], 'tag-create')

    def checkout(self, opts, create, force):
        """git checkout -b/-B, switch -c/-C, worktree add -b/-B, and --orphan."""
        for flag, forced in ((create, False), (force, True), ('orphan', False)):
            name = opts.value(flag)
            if name:
                self.create(name, forced)

    def update_ref(self, opts):
        """git update-ref."""
        if opts.has('stdin'):
            raise Unclear('update-ref --stdin reads the refs it moves from its input')
        if not opts.operands:
            return
        ref = clear(opts.operands[0], 'the ref')
        if ref == 'HEAD':
            kind, name = (None, None) if opts.has('no-deref') else ('branch', self.current())
        else:
            kind, name = self.full(ref, None)
        if kind and opts.has('d'):
            self.add(kind, name, f'{kind}-delete')
        elif kind and len(opts.operands) > 1:
            self.add(kind, name, 'update-ref')

    def rewrite(self, sub, args):
        """git filter-branch and filter-repo: the branches they rewrite, and the tags."""
        repo = self.repo
        if sub == 'filter-repo' or '--all' in args:
            for name in repo.branches():
                self.branch(name, 'rewrite')
            if sub == 'filter-repo' or any(word.startswith('--tag-name-filter') for word in args):
                for name in repo.tags():
                    self.add('tag', name, 'rewrite')
            return
        named = [word for word in args if repo.has(f'refs/heads/{word}')]
        for name in named or [self.current()]:
            self.branch(name, 'rewrite')

    def run(self, sub, args):
        """Finds the moves of one git command: sub and its arguments."""
        short, long = VALUED[sub]
        if sub == 'worktree':
            if not args or args[0] != 'add':
                return
            args = args[1:]
        opts = Options(args, short, long)
        if sub == 'push':
            self.push(opts)
        elif sub == 'fetch':
            self.fetch(opts)
        elif sub == 'pull':
            self.pull(opts)
        elif sub == 'merge':
            self.merge(opts)
        elif sub == 'commit':
            self.commit(opts)
        elif sub in ('cherry-pick', 'revert', 'am'):
            self.sequence(opts, sub)
        elif sub == 'rebase':
            self.rebase(opts)
        elif sub == 'reset':
            self.reset(opts)
        elif sub == 'branch':
            self.branch_command(opts)
        elif sub == 'tag':
            self.tag(opts)
        elif sub == 'worktree':
            self.checkout(opts, 'b', 'B')
        elif sub == 'checkout':
            self.checkout(opts, 'b', 'B')
            self.switched(opts, sub)
        elif sub == 'switch':
            self.checkout(opts, 'c', 'C')
            self.checkout(opts, 'create', 'force-create')
            self.switched(opts, sub)
        elif sub == 'update-ref':
            self.update_ref(opts)
        else:
            self.rewrite(sub, args)
