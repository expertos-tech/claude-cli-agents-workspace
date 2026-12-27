"""The commands on the paths of a work: run (a command run in a path through the execution record, as the judge of
place decides), push (push_named, push_path), leave (what may not leave, on a range; range_record), record (the record
of a work's branch printed or set), language (carry_language) and hook (what a git hook of a work branch path does).

A mixin of entry.Entry, whose methods it calls through self. Used alone, with the folder above ./workbranch/ on
sys.path (nothing runs on import): build the Profile and the Entry, then call:

    import argparse

    from workbranch.entry import Entry
    from workbranch.profile import Profile

    entry = Entry(Profile('/srv/acme/flow.json'), session=None, dry_run=True)
    raise SystemExit(entry.run(argparse.Namespace(work='invoice-total', level=None, klass=None,
                                                 argv=['npm', 'test'])))
"""

import json
import os
import shlex
import sys

from . import common, hooks, leave, place, push, record, run, settings
from .entry_shared import NAME


class PathCommands:
    """run, push, leave, record, language and hook, on the paths of a work."""

    def run(self, args):
        """run: a command in the work's path, as the judge of place decides, through the execution record."""
        if not args.argv:
            raise common.Usage('run needs a command after --')
        profile = self.profile
        path = self.work_path(args.work)
        paths = [p for _, p in self.works()]
        run_record = profile.program('run_record')
        guard = profile.program('guard_bash')
        if self.dry_run:
            verdict = place.judge(shlex.join(args.argv), path, path, paths, self.session,
                                  profile.programs['git_flow'], guard, home=profile.home)  # fmt: skip
            for warning in verdict.warnings:
                self.warn(f'warning: {warning}')
            if verdict.outcome != place.RUN:
                raise common.Refused(verdict.reason if verdict.outcome == place.DENY else f'refused: {verdict.reason}')
            self.say(f'dry-run: would run in {path} through the execution record: {shlex.join(args.argv)}')
            return 0
        return run.run(
            path, args.argv, self.session, paths, profile.root, run_record, profile.programs['git_flow'], guard,
            level=args.level, klass=args.klass, index_py=profile.programs['index_py'],
            index_driver_lib=profile.programs['index_driver_lib'], own_path=path, home=profile.home,
            resolve=self.merge_resolver(path),
        )  # fmt: skip

    def push(self, args):
        """push: the work branch of each path of the work, never forced; a work of several paths pushes every path it
        can, exit 1 when any refused. <work>/<path name>: that path alone."""
        paths = [self.push_named(args.work)] if '/' in args.work else self.work_paths(args.work)
        if len(paths) == 1:
            self.push_path(paths[0], '')
            return 0
        code = 0
        for path in paths:
            try:
                self.push_path(path, f' at {path}')
            except common.Refused as error:
                self.warn(f'refused: {path}: {str(error).removeprefix("refused: ")}')
                code = common.EXIT_REFUSED
        return code

    def push_named(self, spec):
        """The path push is given as <work>/<path name>, resolved as run's (work_path); common.Refused naming the
        paths of the work when it does not hold the one named."""
        work, _, name = spec.partition('/')
        names = [os.path.basename(path) for path in self.work_paths(work)]
        if NAME.fullmatch(name) and name not in names:
            raise common.Refused(f'no path {name} in the work {work} ({", ".join(names)}): nothing pushed')
        return self.work_path(spec)

    def push_path(self, path, where):
        """Pushes the work branch of one path (dry-run: says it would); where ends its line."""
        if self.dry_run:
            rec = push.work_branch_of(path, self.profile.programs['git_flow'])
            self.say(f'dry-run: would push {rec["branch"]} from {path} to {self.profile.remote}')
            return
        sha = self.send(path)
        self.say(f'pushed: {record.branch_of(path)} {sha[:12]}{where}')

    def leave(self, args):
        """leave: the checks of what may not leave on the commits of a sha not in the refs given, in a work's path
        (its record's checks and scanner, as push) or in the repository at an absolute path (the record's when it is
        a work branch path, else the profile's); read-only, so --dry-run runs it as usual."""
        if os.path.isabs(args.target):
            path = args.target
            if common.git(path, 'rev-parse', '--git-dir', check=False).returncode != 0:
                raise common.Refused(f'not a repository: {path}: the range cannot be read')
            rec = self.range_record(path)
        else:
            path = self.work_path(args.target)
            rec = record.read(path)
        checks = rec['leave'] if isinstance(rec['leave'], list) else list(leave.CHECKS)
        problems = leave.check_range(path, args.sha, args.refs, checks, rec['scanner'])
        if problems:
            raise common.Refused('\n'.join(problems))
        self.say(f'clean: the commits of {args.sha} not in {" ".join(args.refs)} ({", ".join(checks) or "no check"})')
        return 0

    def range_record(self, path):
        """The checks and scanner of leave in the repository at an absolute path: its record's when exactly one of
        its local branches records a base, or, with none, another key of the record (a work branch path), else the
        profile's. Never adopts a legacy record:
        nothing is written in a repository it only reads."""
        names = common.out(path, 'for-each-ref', '--format=%(refname:short)', 'refs/heads', check=False).splitlines()
        names = [name for name in names if name]
        if len(record.recorded_branches(path, names) or record.keyed_branches(path, names)) == 1:
            return record.read(path)
        return {'leave': None, 'scanner': self.profile.scanner}

    def record(self, args):
        """record: prints the record of the work's branch (every key with a value, or the keys named), or sets the
        keys given as key=value (key=: removed); every word checked before anything is written."""
        names = record.keys()
        if args.pairs and any(word.partition('=')[0] in record.RELEASE_KEYS for word in args.pairs):
            # The keys of a release path (flow) only there: read its record first.
            if record.branch_of(self.work_path(args.work)) is None:
                names = record.keys_of(None)
        wanted = []
        for word in args.pairs:
            key, eq, value = word.partition('=')
            if key not in names:
                raise common.Usage(f'not a key of the record: {key} (the keys: {", ".join(names)})')
            if eq and value and key in record.JSON_KEYS:
                try:
                    value = json.loads(value)
                except ValueError as error:
                    raise common.Usage(f'{key} holds JSON: {error}') from error
            wanted.append((key, eq, value))
        path = self.work_path(args.work)
        for key, eq, value in wanted:
            if not eq:
                continue
            text = json.dumps(value) if key in record.JSON_KEYS and value != '' else value
            if self.dry_run:
                self.say(f'dry-run: would {"record" if value != "" else "remove"}: {key}{"=" + text if text else ""}')
                continue
            record.write(path, **{key: value if value != '' else None})
            self.say(f'recorded: {key}={text}' if value != '' else f'removed: {key}')
        shown = [key for key, eq, _ in wanted if not eq]
        if wanted and not shown:
            return 0
        rec = record.read(path)
        if not wanted:
            self.say(f'branch={rec["branch"] or ""}')
            names = record.keys_of(rec['branch'])
        for key in shown or names:
            value = rec.get(key)
            if value is None and not shown:
                continue
            text = '' if value is None else json.dumps(value) if key in record.JSON_KEYS else value
            self.say(f'{key}={text}')
        return 0

    def carry_language(self, path, label=None):
        """Carries the profile's language setting into a path; prints its line (with label: after "<label>: ")."""
        language = self.profile.language
        if self.dry_run:
            self.say(f'dry-run: would carry the language of {language["from"]} into {language["to"]} of {path}')
            return
        line = settings.copy_language(self.profile.path(language['from']), path, language['to'],
                                      label=language['from'])  # fmt: skip
        self.say(f'{label}: ' * bool(label) + (line or 'language: nothing to carry'))

    def language(self, args):
        """language: the profile's language setting carried into the work's path."""
        if not self.profile.language:
            raise common.Usage('the profile names no language settings file')
        paths = self.work_paths(args.work)
        for path in paths:
            self.carry_language(path, label=path if len(paths) > 1 else None)
        return 0

    def hook(self, args):
        """hook: what a git hook of a work branch path does (hooks.py), with the profile's flow, remote and locks."""
        profile, name, path, rest = self.profile, args.name, args.path, args.arguments
        git_flow = profile.programs['git_flow']
        if name == 'pre-commit':
            hooks.pre_commit(path, git_flow, profile.locked())
        elif name in ('post-commit', 'post-merge', 'post-rewrite'):
            rewrite = rest[0] if name == 'post-rewrite' and rest else None
            said = hooks.post(path, profile.remote, git_flow, rewrite, self.hook_command(),
                              self.push_command(path))  # fmt: skip
            if said:
                self.warn(said)
        elif name == 'pre-push':
            if not rest:
                raise common.Usage('pre-push needs the remote git gives')
            lines = sys.stdin.read().splitlines()
            hooks.pre_push(path, rest[0], lines, git_flow, profile.locked(), origin=profile.remote)
        else:
            raise common.Usage(f'not a hook of a work branch path: {name}')
        return 0
