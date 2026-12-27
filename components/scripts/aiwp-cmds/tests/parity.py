#!/usr/bin/env python3
"""parity.py: proves that aiwp-cmds.sh gives, for the same input, what each side's command of today gives.

Each scenario of parity/matrix.json runs twice in a throwaway workspace: with the command of the base commit, and with
the new one in its place. After every call it keeps the exit code, the output and what every repository of the
workspace holds (refs, own configuration, hooks, status, files), and compares the two. A difference that no decision of
the matrix admits fails the scenario; an admitted one is written too. Run it in a terminal, from a folder of the
repository: in a Claude Code session (CLAUDECODE set) it runs nothing but --list and --judge.

Usage: python3 -I parity.py --lab <folder> --base <commit> [options]
       python3 -I parity.py --list [--side P|M] [--only S-<nnn>,...]
       python3 -I parity.py --lab <folder> --worlds|--drop-worlds
  --lab <folder>       where everything is written: a new or empty folder, or one of an earlier run, in a temporary
                       folder or where git ignores it. Run again with the same one, it runs only what is missing or
                       stale (another base, harness, side or suite, or a change of a file of the command or of its
                       components that the scenario read, or of a folder it listed); a recording that is not stale is
                       judged again, failed or not, and not run
  --base <commit>      the commit whose commands, and the suites that run them, are the old ones
  --repository <dir>   the repository of the base and of the suites (default: the one of the current folder)
  --side P|M           the product's or the maintenance's scenarios only
  --only <list>        these scenarios only, separated by commas
  --jobs <n>           how many run at the same time (default: half the cores)
  --timeout <seconds>  the limit of each of the two runs of a scenario (default: 600)
  --again              runs every scenario asked, stale or not
  --judge              runs nothing: compares again what the lab holds (after a change of the matrix)
  --kept               only with --judge: compares the recordings the lab holds whatever command, components and suites
                       made them (what a changed command does now, they do not say)
  --real-docker        also the scenarios that need the Docker of this machine
  --list               prints the scenarios and runs nothing
  --worlds             prints the worlds of the lab (per slot, variant and suite: the keys built, the counters) and
                       runs nothing
  --drop-worlds        removes the worlds of the lab: every builder runs as written again at its next case
Worlds: the repositories a builder of a suite makes (matrix.json, sides.worlds) are built once per slot, variant, suite
and key, marked, and brought back by git for every later case (parity/world.py); a case runs in the area of its slot.
Results: <lab>/results/summary.txt and summary.json, and <lab>/results/scenarios/S-<nnn>.<side>.txt (every difference;
for a failure, both outputs and both logs).
Exit: 0 every scenario passed; 1 one failed, or did not run; 2 a usage error, or a run that cannot start.
Examples:
  python3 -I components/scripts/aiwp-cmds/tests/parity.py --lab /tmp/parity --base origin/developer
  python3 -I components/scripts/aiwp-cmds/tests/parity.py --lab /tmp/parity --base origin/developer --only S-015,S-098
"""

import argparse
import os
import signal
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)

from parity import fresh, lab, matrix, record, report, runs, slots, suite, trees, world  # noqa: E402

MATRIX = os.path.join(HERE, 'parity', 'matrix.json')
SCENARIOS = os.path.join(HERE, 'scenarios')


class Parser(argparse.ArgumentParser):
    """The parser, with the errors and the help of the commands of this folder."""

    def error(self, message):
        """A usage error: exit 2."""
        raise lab.Refused(f'{message} (--help)')


def number(text):
    """A number of 1 or more."""
    if not text.isdigit() or int(text) < 1:
        raise argparse.ArgumentTypeError(f'not a number of 1 or more: {text}')
    return int(text)


def options_of(words):
    """The options of a line; raises lab.Refused for a wrong one."""
    parser = Parser(add_help=False, allow_abbrev=False)
    for name in ('--lab', '--base', '--repository'):
        parser.add_argument(name)
    parser.add_argument('--side', choices=('P', 'M'))
    parser.add_argument('--only', default='')
    parser.add_argument('--jobs', type=number, default=max(1, (os.cpu_count() or 2) // 2))
    parser.add_argument('--timeout', type=number, default=600)
    for name in ('--again', '--judge', '--kept', '--real-docker', '--list', '--worlds', '--drop-worlds'):
        parser.add_argument(name, action='store_true')
    options = parser.parse_args(words)
    if (options.worlds or options.drop_worlds) and not options.lab:
        parser.error('--worlds and --drop-worlds go with --lab')
    if not (options.list or options.worlds or options.drop_worlds) and not (options.lab and options.base):
        parser.error('--lab and --base are required')
    if options.again and options.judge:
        parser.error('--again runs everything and --judge nothing: give one')
    if options.kept and not options.judge:
        parser.error('--kept goes with --judge')
    return options


def chosen(held, options):
    """[(S-<nnn>, side)] of the scenarios asked, in order; raises lab.Refused for one that is not in the run list."""
    names = [name for name in options.only.split(',') if name]
    for name in names:
        if name in held.left_out:
            raise lab.Refused(f'{name} is left out of the run list: {held.left_out[name]["why"]}')
        if name not in held.entries:
            raise lab.Refused(f'no scenario {name} (--list)')
    return [(name, side) for name, entry in sorted(held.entries.items()) for side in entry['sources']
            if (not names or name in names) and options.side in (None, side)]  # fmt: skip


def listed(held, pairs):
    """The lines of --list."""
    for name, side in pairs:
        entry = held.entries[name]
        source = entry['sources'][side]
        marks = [mark for mark in ('new', 'mirror', 'real_docker') if source.get(mark) or entry.get(mark)]
        yield f'{name} {side}  {source["suite"]}:{source["function"]}  rows: {len(entry["rows"])}' + ''.join(
            f'  [{mark}]' for mark in marks)  # fmt: skip
    yield f'{len(pairs)} runs: ' + ', '.join(f'{sum(s == side for _, s in pairs)} {side}' for side in held.sides)
    for name, left in sorted(held.left_out.items()):
        yield f'left out: {name}  {left["why"]}'
    groups = ', '.join(f'{many} {group}' for group, many in held.left_groups().items())
    yield f'{len(held.left_out)} left out: {groups}'


class Run:
    """One run of the command."""

    def __init__(self, options, held, pairs):
        """Checks the lab and the base, and asks whether commits can be made; raises lab.Refused."""
        self.options, self.held, self.pairs = options, held, pairs
        self.repository = os.path.abspath(options.repository or os.curdir)
        code, top = lab.git(self.repository, 'rev-parse', '--show-toplevel')
        if code != 0:
            raise lab.Refused(f'not in a git repository: {self.repository}')
        self.repository = os.path.realpath(top)
        self.lab = lab.check(options.lab)
        self.base = lab.base_commit(self.repository, options.base)
        lab.own(self.lab)
        self.results = os.path.join(self.lab, 'results', 'scenarios')
        self.groups, self.print_lock = runs.Groups(), threading.Lock()
        self.pool = slots.Pool(options.jobs)
        self.verdicts, self.texts, self.labels = {}, {}, {}

    def refusal(self):
        """Why no scenario may run here: a session, or what git says to a commit on main, as this terminal runs it and
        as a scenario does; '' when they may. The session is asked first: its git refuses such a commit in the
        repositories it guards, not in a folder of the lab."""
        if os.environ.get('CLAUDECODE'):
            return 'a Claude Code session: CLAUDECODE is set'
        folder = os.path.join(self.lab, 'probe')
        facts = {'fixtures': folder, 'lab': self.lab}
        said = lab.probe(self.lab) or lab.probe(self.lab, runs.environment(facts, folder, False))
        return said.partition('\n')[0]

    def layout(self):
        """Makes the trees of the lab (laid out again only for another base, side or harness; the command and its
        components copied file by file as they change); returns what every recording depends on (fresh.recording_key),
        '' with --kept, which leaves the trees as they were."""
        if self.options.kept:
            return ''
        command = os.path.dirname(HERE)
        places = {'command': command, 'components': os.path.dirname(command), 'tests': HERE}
        layout = trees.layout_key(self.base, self.held.sides, HERE)
        trees.build(self.lab, layout, self.repository, self.base, places, self.held.sides)
        trees.sync_command(self.lab, places)
        marks = os.path.join(places['components'], 'repo-marks')
        return fresh.recording_key(self.base, os.path.join(HERE, 'parity'), marks)

    def one(self, scenario, text):
        """Runs a scenario when its recording is stale (or with --again), judges it and keeps the verdict. A fresh
        recording is judged again, whatever its last verdict, and labelled kept (passed before and now) or judged."""
        key = scenario.key(text)
        before = lab.read_json(os.path.join(self.results, f'{scenario.id}.json')) or {}
        recorded = self.options.kept or scenario.recorded(key)
        ran = not self.options.judge and (self.options.again or not recorded)
        if ran:
            with self.pool.slot() as slot:
                scenario.run(text, key, self.options.timeout, self.groups, slot)
        if self.groups.stopped:
            return {'status': report.NOT_RUN, 'why': 'interrupted'}
        if self.options.judge and not recorded:
            return {'status': report.NOT_RUN, 'why': 'no recording of these programs'}
        verdict = report.keep(self.results, scenario, report.judge(scenario, self.held))
        kept = before.get('status') == report.PASSED and verdict['status'] == report.PASSED
        self.labels[scenario.id] = 'ran' if ran else 'kept' if kept else 'judged'
        return verdict

    def tasks(self, made_of):
        """[(scenario, its assembled suite)] of what can run, a slot meeting one suite at a time as far as it can; the
        verdict of the others says why not. Raises lab.Refused for a builder the base does not define."""
        problems = matrix.missing_builders(self.held, self.repository, self.base)
        if problems:
            raise lab.Refused('; '.join(problems))
        missing = matrix.missing_functions(self.held, self.repository, SCENARIOS, self.base)
        extra = {side: matrix.scenario_text(SCENARIOS, facts['profile']) for side, facts in self.held.sides.items()}
        found = []
        for name, side in self.pairs:
            scenario = runs.Scenario(self.lab, self.held, name, side, made_of)
            why = missing.get((name, side))
            if scenario.entry.get('real_docker') and not self.options.real_docker:
                why = 'needs the Docker of this machine (--real-docker)'
            if not why:
                try:
                    found.append((scenario, scenario.text(extra[side])))
                    continue
                except suite.Wrong as error:
                    why = str(error)
            self.verdicts[scenario.id] = {'status': report.NOT_RUN, 'why': why}
        return sorted(found, key=lambda task: (task[0].side, task[0].suite, task[0].id))

    def all(self):
        """Runs what was asked, writes the summary and returns the exit code."""
        started, worlds = time.time(), world.totals(self.lab)
        tasks = self.tasks(self.layout())
        if self.options.kept:
            print('the recordings kept, whatever programs made them: nothing here proves the programs as they are now')
        print(f'{len(tasks)} runs, {self.options.jobs} at a time, in {self.lab}', flush=True)
        with ThreadPoolExecutor(max_workers=self.options.jobs) as pool:
            waiting = {pool.submit(self.one, *task): task[0].id for task in tasks}
            try:
                for many, future in enumerate(as_completed(waiting), 1):
                    self.finished(waiting[future], future, f'{many}/{len(tasks)}')
            except KeyboardInterrupt:
                print('interrupted: what ended is kept; run it again to go on', file=sys.stderr, flush=True)
                self.groups.stop()
                for future in waiting:
                    future.cancel()
        for name in waiting.values():
            self.verdicts.setdefault(name, {'status': report.NOT_RUN, 'why': 'interrupted'})
        facts = {'base': self.base, 'started': round(started), 'seconds': round(time.time() - started),
                 'sides': sorted({side for _, side in self.pairs}),
                 'worlds': world.summary_line(worlds, world.totals(self.lab)), 'asked': self.asked()}  # fmt: skip
        print('\n' + report.summary(os.path.dirname(self.results), self.held, self.verdicts, facts))
        print(f'results: {os.path.dirname(self.results)}')
        return 0 if all(one['status'] == report.PASSED for one in self.verdicts.values()) else 1

    def asked(self):
        """The line of what was asked: how many, and how many were kept, judged again and run."""
        labels = list(self.labels.values())
        return (f'asked: {len(self.pairs)}, kept: {labels.count("kept")}, judged: {labels.count("judged")}, '
                f'ran: {labels.count("ran")}')  # fmt: skip

    def finished(self, name, future, count):
        """Keeps and says the verdict of a scenario that ended."""
        try:
            self.verdicts[name] = future.result()
        except (OSError, lab.Refused, suite.Wrong, world.WorldError) as error:
            self.verdicts[name] = {'status': report.NOT_RUN, 'why': f'{type(error).__name__}: {error}'}
        verdict = self.verdicts[name]
        label = f' ({self.labels[name]})' if name in self.labels else ''
        print(f'{count} {name} {verdict["status"]}{label}' + (f': {verdict["why"]}' if verdict['why'] else ''),
              flush=True)  # fmt: skip


def main(words):
    """The command; returns its exit code."""
    if words[:1] and words[0] in record.INTERNAL:
        return record.INTERNAL[words[0]](words[1:])
    if not words or words[0] in ('-h', '--help', 'help'):
        print(__doc__, file=sys.stdout if words else sys.stderr, end='')
        return 0 if words else 2
    try:
        options = options_of(words)
        held = matrix.load(MATRIX)
        pairs = chosen(held, options)
        if options.list:
            print('\n'.join(listed(held, pairs)))
            return 0
        if options.worlds or options.drop_worlds:
            folder = os.path.abspath(options.lab)
            if options.drop_worlds:
                world.drop(folder)
            print('\n'.join(world.listing(folder)))
            return 0
        run = Run(options, held, pairs)
        said = '' if options.judge else run.refusal()
        if said:
            raise lab.Refused(f'the scenarios make commits on main, refused here: run this in a terminal ({said})')
        return run.all()
    except (lab.Refused, matrix.Wrong) as error:
        print(f'error: {error}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    if sys.argv[1:2] and sys.argv[1] not in record.INTERNAL:
        signal.signal(signal.SIGTERM, signal.default_int_handler)
    sys.exit(main(sys.argv[1:]))
