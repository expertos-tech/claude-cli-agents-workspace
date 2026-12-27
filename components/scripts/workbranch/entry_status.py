"""status and stop-check: the folders of the works and the state of each path (survey, path_states, request_line),
the line of a release path (release_tags, release_line), and the Stop hook of a session (stop_check: the session's own
paths with commits not on the remote block the stop).

A mixin of entry.Entry, whose methods it calls through self. Used alone, with the folder above ./workbranch/ on
sys.path (nothing runs on import): build the Profile and the Entry, then call:

    import argparse

    from workbranch.entry import Entry
    from workbranch.profile import Profile

    entry = Entry(Profile('/srv/acme/flow.json'), session=None, dry_run=True)
    raise SystemExit(entry.status(argparse.Namespace(work=None, json=True)))
"""

import json
import os
import sys

from . import common, life, link
from .entry_shared import NAME, RELEASE_HEAD


class Status:
    """status and stop-check."""

    def survey(self, work=None):
        """The folders of the works (or the one work given), in name order: [(work, [path...], problem)]. A work
        with its work branch paths (the folders of it holding a .git) has problem None; a folder of the works that
        is no work holding a path (no work name, or no folder of it holding a .git) is ([], its path relative to the
        folder of the works). Folders whose name starts with a dot are none; a work given that is not there: []."""
        if work is not None:
            names = [work] if os.path.isdir(self.work_folder(work)) else []
        elif os.path.isdir(self.profile.works):
            names = [name for name in sorted(os.listdir(self.profile.works))
                     if not name.startswith('.') and os.path.isdir(os.path.join(self.profile.works, name))]  # fmt: skip
        else:
            names = []
        found = []
        for name in names:
            folder = os.path.join(self.profile.works, name)
            children = sorted(os.listdir(folder)) if NAME.fullmatch(name) else []
            paths = [
                os.path.join(folder, child)
                for child in children
                if os.path.lexists(os.path.join(folder, child, '.git'))
            ]
            found.append((name, paths, None if paths else name))
        return found

    def request_line(self, work, paths=()):
        """The request a work records and whether its file is missing: (line or None, missing). The file counts as there
        in the data root of the root, or, with a data root kept in the work repository, in the one of the work's path
        that holds it (step_data; paths: the work's paths), where a request in progress lives until its merge."""
        prefix = self.request_prefix()
        line = link.recorded(self.work_folder(work), prefix) if prefix else None
        if not line:
            return None, False
        top = os.path.dirname(self.profile.data_root['abs'])
        if os.path.isfile(os.path.join(top, line)):
            return line, False
        if not paths or not self.in_work():
            return line, True
        data, _ = self.step_data(list(paths))
        return line, not os.path.isfile(os.path.join(data, line.split('/', 1)[1]))

    def path_states(self, work, paths, refresh):
        """The status of each path of a work: [(path, life.status dict or None, the line of a path that is no work
        branch path or None)]."""
        found = []
        for path in paths:
            try:
                found.append((path, life.status(path, self.profile.remote, refresh=refresh), None))
            except common.Refused:
                found.append((path, None, f'{os.path.relpath(path, self.profile.works)}  not a work branch path'))
        return found

    def status(self, args):
        """status: each work, or the one given; with none, the requests in doing no work records. A folder of the
        works that is no work branch path is said and status goes on; a work given that is not there: "no work
        <work>". --json: one JSON list of the paths (no point is run; the other lines go to stderr)."""
        as_json = getattr(args, 'json', False)
        other = self.warn if as_json else self.say
        surveyed = self.survey(args.work)
        if args.work and not surveyed:
            other(f'no work {args.work}')
        elif not args.work and not any(paths for _, paths, _ in surveyed):
            other(f'no work in {self.profile.works}')
        listed = []
        for work, paths, problem in surveyed:
            if problem:
                other(f'{problem}  not a work branch path')
                continue
            states = self.path_states(work, paths, refresh=not self.dry_run)
            line, missing = self.request_line(work, paths)
            pairs, several = [], len([got for _, got, _ in states if got]) > 1
            for path, got, bad in states:
                if bad:
                    other(bad)
                    continue
                release = got['branch'] is None
                pairs.append((path, RELEASE_HEAD if release else got['branch']))
                if as_json:
                    listed.append({'work': work, 'path': path, 'branch': got['branch'], 'base': got['base'],
                                   'ahead': got['ahead'], 'not_pushed': got['not_pushed'],
                                   'uncommitted': got['uncommitted'], 'in_base': got['in_base'],
                                   'session': got['session'], 'request': line,
                                   'detached': got['detached']})  # fmt: skip
                    if got['merging']:
                        listed[-1]['merging'] = got['merging']
                    if not release and got['held']:
                        listed[-1]['held'] = got['held']
                    if release:
                        listed[-1].update(release=True, flow=got['flow'], head=got['head'],
                                          tags=self.release_tags(got['record']))  # fmt: skip
                    continue
                if release:
                    self.say(self.release_line(path, got))
                    continue
                ahead = 'unknown' if got['ahead'] is None else got['ahead']
                known = '' if got['fetched'] else ', as of the last fetch'
                # A work of several paths names the path on each of its lines.
                named = f'{os.path.basename(path)}: ' if several else ''
                self.say(f'{work}: {got["branch"]} at {path}')
                if got['base']:
                    self.say(f'  {named}base {got["base"]}, ahead {ahead}, not pushed {got["not_pushed"]}, uncommitted '
                             f'{got["uncommitted"]}, in {self.profile.remote}/{got["base"]}: '
                             f'{"yes" if got["in_base"] else "no"}{known}')  # fmt: skip
                else:
                    self.say(f'  {named}base=?, ahead ?, not pushed {got["not_pushed"]}, uncommitted '
                             f'{got["uncommitted"]}, in its base: ?{known}')  # fmt: skip
                self.say(f'  {named}owner={got["session"] or "none"}')
                if got['merging']:
                    self.say(f'  {named}a merge not committed: {got["merging"][:12]} (finish it: commit, or git merge '
                             f'--abort)')  # fmt: skip
                if got['held']:
                    self.say(f'  {named}held: {got["held"][:12]}')
            if as_json or not pairs:
                continue
            self.say(f'  request={line or "none"}{" (missing)" if missing else ""}')
            code = self.point('status', work, pairs)
            if code:
                self.warn(f'attention: status: {work}: exit {code}')
        prefix = self.request_prefix()
        if not args.work and prefix:
            data, statuses, _ = self.profile.requests_layout()
            doing = os.path.join(data['abs'], statuses.requests, statuses.doing)
            for line in link.stale(self.profile.works, doing, prefix):
                other(f'stale: {line} is in {statuses.doing} and no work records it')
        if as_json:
            self.say(json.dumps(listed, indent=2, sort_keys=True))
        return 0

    @staticmethod
    def release_tags(rec):
        """The tags a release path records: its record key tags, else tag (keys of the profile's record_keys), or
        None."""
        return rec.get('tags') or rec.get('tag') or None

    def release_line(self, path, got):
        """The status line of a release path: "<path>  flow=<target> tag=<tags> head=<sha> uncommitted=<n>
        in-<base>=yes|no" (tag=none when it records none; ", as of the last fetch" when it could not fetch)."""
        known = '' if got['fetched'] else ', as of the last fetch'
        return (
            f'{path}  flow={got["flow"]} tag={self.release_tags(got["record"]) or "none"} head={got["head"]} '
            f'uncommitted={got["uncommitted"]} in-{got["base"]}={"yes" if got["in_base"] else "no"}{known}'
        )

    def stop_check(self, args):
        """stop-check: the JSON of a Claude Code Stop hook on stdin; the session's own paths with commits not on the
        remote block the stop, the paths with no owner and such commits are a system message. Always exit 0."""
        try:
            given = json.loads(sys.stdin.read() or '{}')
        except ValueError:
            given = {}
        if not isinstance(given, dict) or given.get('stop_hook_active') is True:
            return 0
        session = given.get('session_id') if isinstance(given.get('session_id'), str) else None
        session = session or self.session
        own, unowned = [], []
        for work, paths, problem in self.survey():
            if problem:
                continue
            for path, got, bad in self.path_states(work, paths, refresh=False):
                # A release path pushes nothing: its publication does; its version commit is never asked to be pushed.
                if bad or not got['not_pushed'] or got['branch'] is None:
                    continue
                head = 'a detached HEAD' if got['detached'] else got['branch']
                said = (f'{path} ({head}): {got["not_pushed"]} commit{"s" if got["not_pushed"] != 1 else ""} not on '
                        f'{self.profile.remote}; push them: push {work}')  # fmt: skip
                if session and got['session'] == session:
                    own.append(said)
                elif not got['session']:
                    unowned.append(said)
        answer = {}
        if own:
            answer.update(decision='block', reason='Commits of this session are not on the remote:\n' + '\n'.join(own)
                          + '\nPush them before you stop, or say why they stay.')  # fmt: skip
        if unowned:
            answer['systemMessage'] = 'Work branch paths with no owner hold commits not on the remote:\n' + '\n'.join(
                unowned
            )
        if answer:
            self.say(json.dumps(answer, sort_keys=True))
        return 0
