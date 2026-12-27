"""step start|done|range: the steps of a request with several steps: the request (step_request), each path settled
on what the remote holds (settle), where the steps are read and written (step_data), each step record (record_step),
the base merged and a merge stopped on the files of indexed items completed (step_start, resolve_items,
item_resolution, merge_resolver), the shas of step done (step_at, step_done), the range of the review (step_range), and
the steps done a new work lacks put back (reset_steps, reset_done_steps).

A mixin of entry.Entry, whose methods it calls through self. Used alone, with the folder above ./workbranch/ on
sys.path (nothing runs on import): build the Profile and the Entry, then call:

    import argparse

    from workbranch.entry import Entry
    from workbranch.profile import Profile

    entry = Entry(Profile('/srv/acme/flow.json'), session=None, dry_run=True)
    raise SystemExit(entry.step(argparse.Namespace(action='range', work='invoice-total', request=None,
                                                  json=True)))
"""

import json
import os
import re

from . import common, driver, inbranch, life, record, steps


class Steps:
    """step start, done and range."""

    # The steps of a request with several steps.

    def step(self, args):
        """step start|done|range: the life of the steps of the work's request, with the profile's words. start and done
        run whole in the temporary clone of a data root of its own (own_clone), so their checks read what its remote
        holds, never a checkout left behind by an earlier transition."""
        if self.profile.steps is None:
            raise common.Usage('the profile names no steps (its "steps": the statuses of a step and the words of its '
                               'messages)')  # fmt: skip
        actions = {'start': self.step_start, 'done': self.step_done, 'range': self.step_range}
        work = args.work.partition('/')[0]
        for path in self.work_paths(work):
            if record.branch_of(path) is None:
                raise common.Refused(f'{path} is a release path: it runs no {self.profile.steps.unit}')
        if args.action == 'range':
            return self.step_range(args, self.profile.steps)
        with self.own_clone():
            return actions[args.action](args, self.profile.steps)

    def step_request(self, work, given):
        """The name of the request a step command acts on: --request, else the one the work links; common.Usage for an
        empty name, or when the work links none and none is given."""
        if given is not None:
            if not given.strip():
                raise common.Usage('--request needs a name')
            return self.request_name(given)
        linked = self.request_of(work)
        if not linked:
            raise common.Usage(f'the work {work} records no request: name it with --request <name>')
        return linked

    def settle(self, paths):
        """A step ends only on what the remote holds: common.Refused, one line per reason, for a path not on its work
        branch or with changes not committed (steps.unsettled); then the commits its hook left behind are pushed."""
        refusals = [f'refused: {path}: {problem}' for path in paths for problem in steps.unsettled(path)]
        if refusals:
            raise common.Refused('\n'.join([*refusals, 'nothing was recorded']))
        for path in paths:
            if not self.dry_run and life.off_remote(path, self.profile.remote):
                self.send(path)

    def step_data(self, paths):
        """(the data root the steps are read and written on, the path of the work holding it or None): a data root
        in the work repository is the one in the work's path of the root; one of its own, its own."""
        data, _, _ = self.profile.requests_layout()
        if data['in'] != 'work':
            return data['abs'], None
        own = self.path_name(self.profile.root)
        holder = next((p for p in paths if os.path.basename(p) == own), paths[0])
        return (os.path.join(holder, data['rel']) if data['rel'] != '.' else holder), holder

    def record_step(self, spec, name, step_id, fields, holder):
        """The step record "chore(requests): step <id> of <name>": a commit of the work branch holding the data
        root, pushed, or a transition commit of a data root of its own, made from what HEAD holds."""
        data, _, index_py = self.profile.requests_layout()
        title = f'chore(requests): step {step_id} of {name}'
        if self.dry_run:
            where = f'in {holder}' if holder else f'on {self.where()}'
            self.say(f'dry-run: would commit {title} {where}: {", ".join(f"{k}={v}" for k, v in fields)}')
            return
        if holder is None:

            def operation_on(root):
                """The record on the data root at root."""
                return steps.step_operation(index_py, root, spec, step_id, fields, self.profile.index_args)

            with self.own_clone():
                self.transition_from_head(title, spec, operation_on, body=steps.body(fields), named=True)
            return
        sha = steps.record_in_branch(holder, data['rel'], index_py, spec, step_id, fields, title,
                                     index_args=self.profile.index_args,
                                     agent_marker=self.agent)  # fmt: skip
        self.send(holder)
        self.say(f'{title}: {sha[:12]} pushed to {record.branch_of(holder)}')

    def step_start(self, args, words):
        """step start: the next step of the request started in every path of the work."""
        work = args.work
        paths = self.work_paths(work)
        name = self.step_request(work, args.request)
        spec = f'request:{name}'
        root, holder = self.step_data(paths)
        item = self.show(spec, root)
        if not steps.multi(item):
            raise common.Refused(f'{spec} runs as one {words.unit}, with no step start')
        started = steps.doing(item, words)
        if started:
            self.say(f'already: {spec} {started["id"]} started (its base is recorded)')
            return 0
        step = steps.next_step(item, words)
        if step is None:
            raise common.Refused(f'{spec}: every {words.unit} is done: nothing to start ({words.merge} takes it)')
        if holder is None:
            self.data_branch()  # Refused now, before any merge, when the record would have no branch.
        git_flow, remote = self.profile.programs['git_flow'], self.profile.remote
        refusals = []
        for path in paths:
            why = '' if self.dry_run else life.unfetched(path, remote)
            if why:
                refusals.append(f'refused: {path}: {remote} could not be fetched: {why}')
                continue
            refusals += [f'refused: {path}: {problem}' for problem in steps.path_problems(path, remote, git_flow,
                                                                                            words)]  # fmt: skip
        if refusals:
            raise common.Refused('\n'.join([*refusals, 'nothing was merged or recorded']))
        conflicts = []
        for path in paths:
            state, line, files = steps.merge_base(path, remote, dry_run=self.dry_run)
            if state == 'conflict' and files:
                state, line = self.resolve_items(path, state, line)
            if state == 'conflict':
                self.warn(line)
                conflicts.append(path)
                continue
            self.say(line)
            if state == 'merged':
                self.send(path)
                self.say(f'pushed: {record.branch_of(path)}')
        if conflicts:
            given = f' --request {name}' if args.request else ''
            self.warn(f'resolve each conflict in its path and commit it (git commit --no-edit; its hook pushes it), '
                      f'then run step start {work}{given} again: nothing was recorded; {step["id"]} is recorded then, '
                      f'and its review covers the resolution')  # fmt: skip
            return steps.EXIT_CONFLICT
        base = steps.pairs([(os.path.basename(path), common.rev(path, 'HEAD')) for path in paths])
        self.record_step(spec, name, step['id'], [('status', words.doing), ('base', base)], holder)
        return 0

    def resolve_items(self, path, state, line):
        """After a merge of the base stopped in a path holding a data root kept in the work repository: the files of
        the indexed items completed and the merge committed (item_resolution), one line printed per item kept
        (inbranch.resolved_lines, the base named as it is, its remote taken off); (state, line) as merge_base gives
        them, 'merged' when it committed, the conflict as it was otherwise (the reason on stderr, as
        inbranch.resolve_items words it)."""
        rec = record.read(path)
        message = f'Merge {self.profile.remote}/{rec["base"]} into {rec["branch"]}'
        found = self.item_resolution(path, message, 'nothing was recorded')
        if found is None:
            return state, line
        done, why, kept = found
        self.say_lines(inbranch.resolved_lines(kept, rec['base']))
        if not done:
            self.warn(why)
            return state, line
        sha = common.rev(path, 'HEAD')
        return 'merged', (
            f'merged: {path}: {self.profile.remote}/{rec["base"]} into {rec["branch"]} ({sha[:12]}), '
            f'the files of the items where the merged index names them'
        )

    def item_resolution(self, path, message, after):
        """inbranch.resolve_items in the work branch path, with a data root kept in the work repository that the path
        holds and an index driver library in the profile: its data root, its own index program (path_index; after: what
        its refusal ends with), the name of the profile's merge driver; (done, why, kept). None otherwise: nothing is
        completed."""
        data, lib = self.profile.data_root, self.profile.programs['index_driver_lib']
        if not self.in_work() or not lib or not os.path.isdir(os.path.join(path, data['rel'])):
            return None
        index_py = self.path_index(path, after)
        return inbranch.resolve_items(path, data['rel'], index_py, message, self.profile.index_args,
                                      merged_by=driver.name(lib))  # fmt: skip

    def merge_resolver(self, path):
        """What completes a git merge run in the work branch path that stopped on the files of the index (run.run's
        resolve), or None when item_resolution would complete nothing there: a callable (path, message, theirs) ->
        (done, lines), its lines inbranch.resolved_lines (theirs less the profile's remote), then, when it stays
        stopped, the lines saying why (inbranch.resolve_items's)."""
        data, lib = self.profile.data_root, self.profile.programs['index_driver_lib']
        if not self.in_work() or not lib or not os.path.isdir(os.path.join(path, data['rel'])):
            return None
        remote = self.profile.remote

        def resolve(at, message, theirs):
            """item_resolution in the path at, as lines."""
            done, why, kept = self.item_resolution(at, message, 'the merge stays stopped')
            lines = inbranch.resolved_lines(kept, theirs.removeprefix(f'{remote}/'))
            return (True, lines) if done else (False, [*lines, *why.splitlines()])

        return resolve

    def step_at(self, text, paths):
        """{path name: sha} of --at <path name>=<sha>,... (a sha alone in a work of one path); common.Usage for a pair
        with no sha or an unknown path."""
        names = {os.path.basename(path) for path in paths}
        if text and len(names) == 1 and re.fullmatch(r'[^=,\s]+', text):
            return {next(iter(names)): text}
        found = {}
        for pair in [p for p in (text or '').split(',') if p.strip()]:
            key, equal, sha = pair.strip().partition('=')
            if not equal or not key or not sha:
                raise common.Usage(f'--at takes <path name>=<sha>,...: {pair}')
            if key not in names:
                raise common.Usage(f'--at: no path {key} in the work (its paths: {", ".join(sorted(names))})')
            found[key] = sha
        if text is not None and not found:
            raise common.Usage('--at takes <path name>=<sha>,...')
        return found

    def step_done(self, args, words):
        """step done: the step in doing recorded done, with the sha of each path of the work."""
        work = args.work
        paths = self.work_paths(work)
        at = self.step_at(args.at, paths)
        name = self.step_request(work, args.request)
        spec = f'request:{name}'
        root, holder = self.step_data(paths)
        item = self.show(spec, root)
        if not steps.multi(item):
            raise common.Refused(f'{spec} runs as one {words.unit}, with no step done')
        step = steps.doing(item, words)
        if step is None:
            if steps.next_step(item, words) is None:
                raise common.Refused(f'{spec}: every {words.unit} is done ({words.merge} takes it)')
            raise common.Refused(f'{spec}: no {words.unit} started: run step start {work} first')
        self.settle(paths)
        found = []
        for path in paths:
            branch = record.branch_of(path)
            given = at.get(os.path.basename(path))
            sha = common.rev(path, given) if given else common.rev(path, 'HEAD')
            if given and (not sha or not common.is_ancestor(path, sha, f'refs/heads/{branch}')):
                raise common.Refused(f'{path}: {given} is not a commit of {branch}: nothing was recorded')
            found.append((os.path.basename(path), sha))
        self.record_step(spec, name, step['id'], [('status', words.done), ('sha', steps.pairs(found))], holder)
        after = next((s for s in steps.steps_of(item) if s is not step and s.get('status') != words.done), None)
        self.say(f'next: step start {work} ({after["id"]})' if after else f'next: {words.merge}')
        return 0

    def step_range(self, args, words):
        """step range: the commits of each path (or the one named) the review of the step covers."""
        work, _, named = args.work.partition('/')
        every = self.work_paths(work)
        paths = [self.work_path(args.work)] if named else every
        name = self.step_request(work, args.request)
        root, holder = self.step_data(every)
        item = self.show(f'request:{name}', root)
        data, statuses, _ = self.profile.requests_layout()
        remote = self.profile.remote
        blocks = []
        for path in paths:
            rec = record.read(path)
            why = '' if self.dry_run else life.unfetched(path, remote)
            if why:
                raise common.Refused(f'{path}: {remote} could not be fetched: {why}')
            step, sha = steps.last_done(item, words, os.path.basename(path))
            if sha and common.rev(path, sha) and common.is_ancestor(path, sha, 'HEAD'):
                start, why = common.rev(path, sha), f'the {words.unit} {step["id"]} done'
            elif not rec['base']:
                raise common.Refused(f'{path}: {rec["branch"]} records no base: where its commits start is unknown')
            else:
                tracking = f'refs/remotes/{remote}/{rec["base"]}'
                start = common.out(path, 'merge-base', 'HEAD', tracking, check=False)
                if not start:
                    raise common.Refused(f'{path}: HEAD has no merge base with {remote}/{rec["base"]}')
                why = f'the merge base with {remote}/{rec["base"]}'

            def record_of(sha, path=path):
                """Whether the commit is a record of the request (only its index and file)."""
                return steps.is_request_record(path, sha, data['rel'], statuses.requests, name)

            commits = steps.commit_range(path, start, record_of=record_of if path == holder else None)
            blocks.append({'name': os.path.basename(path), 'from': start, 'why': why, 'head': common.rev(path, 'HEAD'),
                           'commits': commits})  # fmt: skip
        if args.json:
            value = {k: v for k, v in blocks[0].items() if k != 'name'} if len(blocks) == 1 else {'paths': blocks}
            self.say(json.dumps(value, ensure_ascii=False, sort_keys=True))
            return 0
        for block in blocks:
            named_line = f'{block["name"]}: ' if len(blocks) > 1 else ''
            self.say(f'{named_line}from: {block["from"][:12]} ({block["why"]}) to {block["head"][:12]}')
            for line in [*steps.lines_of(block['commits']), steps.summary(block['commits'])]:
                self.say(f'{named_line}{line}')
        return 0

    def reset_steps(self, name, paths):
        """With steps in the profile and a data root of its own: the steps done of request:<name> whose sha a path
        of the new work lacks put back (index steps-reset, a transition commit)."""
        words, data = self.profile.steps, self.profile.data_root
        if words is None or data is None or data['in'] != 'own' or self.dry_run:
            return
        with self.own_clone():
            self.reset_done_steps(name, paths)

    def reset_done_steps(self, name, paths):
        """reset_steps, on the data root as it is now."""
        words, data = self.profile.steps, self.profile.data_root
        _, _, index_py = self.profile.requests_layout()
        spec = f'request:{name}'
        kept, back = [], []
        for step in steps.steps_of(self.show(spec)):
            if step.get('status') != words.done:
                continue
            lacking = []
            for path in paths:
                sha = steps.sha_for(step.get('sha'), os.path.basename(path))
                if sha and not (common.rev(path, sha) and common.is_ancestor(path, sha, 'HEAD')):
                    lacking.append(f'{os.path.basename(path)} {sha[:12]}')
            if lacking:
                back.append(f'- {step["id"]}: not in the new branch ({", ".join(lacking)})')
            else:
                kept.append(step['id'])
        if not back:
            return
        operation = steps.reset_operation(index_py, data['abs'], spec, kept, self.profile.index_args)
        self.transition(f'chore(requests): reset steps of {name}', operation, None, body='\n'.join(back))
