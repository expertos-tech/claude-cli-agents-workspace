"""index: the index program run on the data root, its output and exit code passed through: the remote fetched first for
the in-progress view (fetch_view; VIEWS, the commands that read it), the commands that change the steps of a request as
one transition commit (steps_committed, index_steps, carry_file; index_command_at finds the command after the global
options, INDEX_VALUED), a repair given as an index move (repair_words), and what index status is given (status_options,
index_works, session_names).

A mixin of entry.Entry, whose methods it calls through self. Used alone, with the folder above ./workbranch/ on
sys.path (nothing runs on import): build the Profile and the Entry, then call:

    import argparse

    from workbranch.entry import Entry
    from workbranch.profile import Profile

    entry = Entry(Profile('/srv/acme/flow.json'), session=None, dry_run=True)
    raise SystemExit(entry.index(argparse.Namespace(work=None, arguments=['status'])))
"""

import json
import os
import shlex
import subprocess
import sys

from . import common, settings, steps, transition

# The global options of the index program that take a value: the words before its command are skipped by them.
INDEX_VALUED = ('--root', '--config', '--group', '--repo-name', '--hint')
# The index commands that read the in-progress view: a fetch of the data root's remote comes first.
VIEWS = ('next', 'eligible', 'status')


def index_command_at(arguments):
    """The position of the index program's command in its arguments (after its global options and their values), or
    None when there is none."""
    at = 0
    while at < len(arguments) and arguments[at].startswith('--'):
        at += 2 if arguments[at] in INDEX_VALUED else 1
    return at if at < len(arguments) else None


class Index:
    """index, the index program run on the data root."""

    def index(self, args):
        """index: the index program on the data root, its output and exit code passed through; a command that changes
        the steps of a request, on a data root of its own, in one transition commit (index_steps)."""
        data, _, index_py = self.profile.requests_layout()
        root = data['abs']
        arguments = list(args.arguments)
        at = index_command_at(arguments)
        repair = self.repair_words(arguments[at:]) if at is not None and data['in'] == 'work' else None
        if repair:
            return self.repair_in_branch(*repair, args.work)
        if args.work:
            if data['in'] != 'work':
                raise common.Usage('--work: only a data root inside the work repository is in a work')
            root = os.path.join(self.work_path(args.work), data['rel'])
        if at is not None and arguments[at] in VIEWS and not self.dry_run and '--root' not in arguments[:at]:
            self.fetch_view(root)
        if at is not None and arguments[at] == 'status':
            arguments += self.status_options(arguments[at + 1 :])
        change = steps.change_of(arguments[at:]) if at is not None else None
        if change:
            arguments[at:] = change.words
            change = change if self.steps_committed(arguments, at, change) else None
        command = common.program_argv(index_py, '--root', root, *self.profile.index_args, *arguments)
        if self.dry_run:
            where = f' on {self.where()}' if change else ''
            self.say(f'dry-run: would run {shlex.join(command)}')
            if change:
                self.say(f'dry-run: would commit {change.title}{where}, when it changes something')
            return 0
        if change:
            return self.index_steps(arguments, change)
        return subprocess.run(command, stdin=subprocess.DEVNULL, check=False).returncode

    def repair_words(self, words):
        """(name, reason) when the index words are move <name> <doing> --repair --reason <text> (with a data root
        kept in the work repository, the repair of a request in a work branch); else None. common.Usage for a repair
        with no reason."""
        statuses = self.profile.statuses
        if len(words) < 4 or words[0] != 'move' or words[2] != statuses.doing or '--repair' not in words[3:]:
            return None
        rest = words[3:]
        reason = rest[rest.index('--reason') + 1] if '--reason' in rest[:-1] else ''
        reason = ' '.join(reason.split())
        if not reason:
            raise common.Usage('move --repair needs --reason <text>: why the request goes back to work')
        return self.request_name(words[1]), reason

    def fetch_view(self, root):
        """Fetches the remote of the repository holding the data root at root (its refs only, its files and branches
        never move), so the in-progress view of the index program (a request a work branch of the remote holds in
        progress counts as in progress) reads what the remote holds now. A data root kept in the work repository:
        --prune, 60 s, a fetch that fails saying nothing. One of its own: every branch of the remote into its tracking
        refs, no tag, 30 s, a fetch that fails saying so in one attention line. Either way a fetch that fails leaves
        the view on the refs as they are; no remote, no fetch."""
        data = self.profile.data_root
        remote = self.profile.remote if data['in'] == 'work' else self.data_remote()
        top = common.out(root if os.path.isdir(root) else data['repo'], 'rev-parse', '--show-toplevel', check=False)
        if not remote or not top:
            return
        if data['in'] == 'work':
            common.git(top, 'fetch', '-q', '--prune', remote, check=False, timeout=60)
            return
        try:
            done = common.git(top, 'fetch', '-q', '--no-tags', remote, f'+refs/heads/*:refs/remotes/{remote}/*',
                              check=False, timeout=30)  # fmt: skip
            fetched = done.returncode == 0
        except common.Refused:
            fetched = False
        if not fetched:
            self.warn(f'attention: the remote of {os.path.basename(data["abs"])}/ could not be fetched: the work in '
                      'progress is read from its refs as they are')  # fmt: skip

    def steps_committed(self, arguments, at, change):
        """Whether the index arguments that change the steps of a request (change), their command at the position at,
        are committed: a data root of its own, in a git repository with a commit. Not when they name another data root
        (--root) or write nothing (--dry-run), nor when they set the whole list of a request not in progress (its
        plan, still being written): the index program just runs."""
        data, statuses, index_py = self.profile.requests_layout()
        if data['in'] != 'own' or '--root' in arguments[:at] or '--dry-run' in arguments:
            return False
        try:
            top, _ = transition.locate(data['repo'], data['abs'])
        except common.Usage:
            return False
        if common.rev(top, 'HEAD') is None:
            return False
        if not change.whole:
            return True
        item = transition.item_in(index_py, data['abs'], change.spec, self.profile.index_args)
        return item is not None and item.get('status') == statuses.doing

    def index_steps(self, arguments, change):
        """Runs the index arguments that change the steps of a request as one transition commit of the data root, made
        from what HEAD holds (with the request's file as it is on disk, scanned for secrets, when the whole list is
        set), then prints what the index program printed. A command the index program refuses: its
        output and its exit code, nothing committed; one that changes nothing: no commit; a request HEAD does not hold
        yet, on disk only: the index program run there, not committed, one attention line."""
        data, _, index_py = self.profile.requests_layout()
        options = self.profile.index_args
        told = {}

        def operation_on(root):
            """The command on the data root at root."""
            return steps.change_operation(index_py, root, change.spec, arguments, told, options)

        try:
            with self.own_clone():
                if change.whole:
                    self.carry_file(change.spec)
                self.transition_from_head(change.title, change.spec, operation_on, body=change.body,
                                          with_file=change.whole)  # fmt: skip
        except common.Refused:
            if 'done' not in told or told['done'].returncode == 0:
                raise
            if not told['held'] and transition.item_in(index_py, data['abs'], change.spec, options) is not None:
                self.warn(f'attention: {change.spec} is not committed yet: its steps change on disk only, and enter '
                          'the commit that adds it')  # fmt: skip
                told['done'] = transition.index_run(index_py, data['abs'], *options, *arguments)
        done = told['done']
        sys.stdout.write(done.stdout)
        sys.stdout.flush()
        sys.stderr.write(done.stderr)
        return done.returncode

    def carry_file(self, spec):
        """Inside a temporary clone (own_clone): the file of the item spec, as the clone's index names it, brought
        there from the checkout when it is not committed as it is there (carry), so a commit that takes it with its
        entry (commit_from_head with_file) holds the person's edit. Nothing outside a clone, or for an item the clone's
        index does not have."""
        if not self.in_clone:
            return
        data, _, index_py = self.profile.requests_layout()
        item = transition.item_in(index_py, data['abs'], spec, self.profile.index_args)
        parts = str((item or {}).get('path', '')).split('/')
        if len(parts) < 3:
            return
        top, rel = self.checkout_top()
        self.carry(top, spec, transition.prefix_of(rel) + '/'.join(parts[1:]))

    def status_options(self, given):
        """The options index status is given beside the call's (given, the words after status): --works <json> when
        given has none, --language <value> when given has none and the profile's language settings file holds a
        value."""
        added = []
        if '--works' not in given:
            added += ['--works', self.session_names(self.index_works())]
        if '--language' not in given and self.profile.language:
            value = settings.language_of(self.profile.path(self.profile.language['from']))
            if value:
                added += ['--language', value]
        return added

    def index_works(self):
        """The JSON of the works that link a request, in name order: [{"work", "request" (request:<name>), "clones"
        (the paths of the work holding a .git)}]."""
        entries = []
        for work, paths, problem in self.survey():
            name = None if problem else self.request_of(work)
            if name:
                entries.append({'work': work, 'request': f'request:{name}', 'clones': paths})
        return json.dumps(entries, sort_keys=True)

    def session_names(self, text):
        """The works JSON passed through the profile's session_names program (the JSON on its stdin, its stdout the
        JSON returned; a Python file runs with the interpreter running the entry, an argv as it is), text itself when
        the profile names none. A program that cannot start, exits non-zero or prints no JSON: an attention line, text
        itself."""
        program = self.profile.programs.get('session_names')
        if not program:
            return text
        # A path that is no Python file is started by itself: an argv of one word.
        words = common.program_argv([program] if isinstance(program, str) and not program.endswith('.py') else program)
        if self.dry_run:
            self.say(f'dry-run: would pass the works through {shlex.join(words)}')
            return text
        try:
            done = subprocess.run(words, cwd=self.profile.root, input=text, stdout=subprocess.PIPE, text=True,
                                  errors='replace', check=False)  # fmt: skip
        except OSError as error:
            self.warn(f'attention: session_names: it could not run: {error}; the works go as they are')
            return text
        if done.returncode != 0:
            self.warn(f'attention: session_names: exit {done.returncode}; the works go as they are')
            return text
        try:
            json.loads(done.stdout)
        except ValueError:
            self.warn('attention: session_names: its output is not JSON; the works go as they are')
            return text
        return done.stdout.strip()
