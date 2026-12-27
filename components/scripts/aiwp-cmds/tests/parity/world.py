"""The world of a case: the repositories the builders of a suite make, built once per slot, variant, suite and key,
marked by repo-marks (components/scripts/repo-marks) and brought back by git for every later case, never made again.

An area (worlds/<slot>/<variant>/<suite path, / as ->/) holds t/ (TMPDIR, with BASE, t/<prefix>.parityworld), home/
(HOME), cwd/ (the case's folder), parked/<root>/<child> (the world's children, out of sight between cases),
replays/<key>.sh (what a builder set in the shell) and area.json (the keys, what is in use and parked, the counters).
The slot's marks live in worlds/<slot>/store.git, outside every root.

The wrapper of a builder (suite.WORLD) asks `_world use <builder> <static> <argument>...` with a dump of the shell on
its input: `hit <replay>` (its children are in place, as marked; the wrapper sources the replay) or `miss <n>` (the
builder runs as written, then `_world mark <n> <exit code>` marks what it changed). A failure is written to
<run>/world.failed; the wrapper then ends the case (exit 97), which is not run, never a verdict."""

import hashlib
import os
import shutil
import stat
import subprocess
import sys
import time

from . import builders, lab

FORMAT = 1
STATE = 'area.json'
ROOTS = ('base', 'home')
COUNTERS = ('built', 'hits', 'remade', 'refused', 'failures', 'cases', 'worldless')
FAILED = 'world.failed'


class WorldError(Exception):
    """A world that cannot be put in place or brought back."""


def today():
    """The UTC day: a key holds it, so a world is at most a day old."""
    return time.strftime('%Y-%m-%d', time.gmtime())


def area_name(suite):
    """The folder of an area: the suite's path, / as -."""
    return suite.replace('/', '-')


def remove(path):
    """Removes a file, a link or a folder (a read-only one included); nothing when it is not there."""
    if os.path.islink(path) or (os.path.lexists(path) and not os.path.isdir(path)):
        os.unlink(path)
    else:
        lab.remove(path)


def children(folder):
    """The names in a folder, sorted ([] when it is not there)."""
    return sorted(os.listdir(folder)) if os.path.isdir(folder) else []


def fingerprint(path):
    """A digest of what a path holds as the file system sees it: every entry's name, kind, mode, size, time and inode,
    and the target of each link. A change a builder makes moves it; reading never does."""
    made = hashlib.sha256()

    def add(full, rel):
        """One entry."""
        info = os.lstat(full)
        link = os.readlink(full) if stat.S_ISLNK(info.st_mode) else ''
        made.update(f'{rel}\0{info.st_mode}\0{info.st_size}\0{info.st_mtime_ns}\0{info.st_ino}\0{link}\0'.encode())

    add(path, '.')
    if os.path.isdir(path) and not os.path.islink(path):
        for top, names, files in os.walk(path):
            names.sort()
            for name in sorted([*names, *files]):
                add(os.path.join(top, name), os.path.relpath(os.path.join(top, name), path))
    return made.hexdigest()


class Area:
    """The area of one slot, variant and suite."""

    def __init__(self, folder, slot, variant, suite, prefix, git):
        """folder: the lab; slot: its number; variant: old or new; suite: the suite's path; prefix: the start of
        BASE's name (suite.world_prefix); git: the git program the marks use (an absolute path)."""
        self.lab, self.slot, self.variant, self.name = folder, slot, variant, area_name(suite)
        self.store = os.path.join(folder, 'worlds', str(slot), 'store.git')
        self.folder = os.path.join(folder, 'worlds', str(slot), variant, self.name)
        self.t = os.path.join(self.folder, 't')
        self.base_name = f'{prefix}.parityworld'
        self.roots = {'base': os.path.join(self.t, self.base_name), 'home': os.path.join(self.folder, 'home')}
        self.cwd = os.path.join(self.folder, 'cwd')
        self.parked = os.path.join(self.folder, 'parked')
        self.replays = os.path.join(self.folder, 'replays')
        self.marks = os.path.join(folder, 'components', 'repo-marks', 'repo-marks.py')
        self.git = git

    @classmethod
    def of_run(cls, facts):
        """The area of a run, from its run.json."""
        return cls(facts['lab'], facts['slot'], facts['variant'], facts['suite'], facts['prefix'], facts['git'])

    def facts(self):
        """What run.json says of the area."""
        return {'area': self.folder, 'fixtures': self.t, 'home': self.roots['home'], 'cwd': self.cwd,
                'base': self.roots['base'], 'store': self.store, 'slot': self.slot, 'git': self.git}  # fmt: skip

    def load(self):
        """area.json, or a new one."""
        state = lab.read_json(os.path.join(self.folder, STATE)) or {}
        if state.get('format') != FORMAT:
            state = {'format': FORMAT, 'keys': {}, 'inuse': {}, 'parked': {}}
        state.setdefault('case', {'calls': 0, 'next': 0})
        state.setdefault('counters', {})
        for name in COUNTERS:
            state['counters'].setdefault(name, 0)
        return state

    def save(self, state):
        """Writes area.json whole."""
        os.makedirs(self.folder, exist_ok=True)
        lab.write_json(os.path.join(self.folder, STATE), state)

    def mark_name(self, key, root):
        """The name of the mark of a key's children of a root, in the slot's store."""
        return f'{self.variant}/{self.name}/{key}/{root}'

    def replay_file(self, key):
        """The replay of a key."""
        return os.path.join(self.replays, f'{key}.sh')

    def cli(self, command, *words):
        """(exit code, output) of repo-marks."""
        done = subprocess.run([sys.executable, '-I', '-B', self.marks, command, '--store', self.store,
                               '--git', self.git, *words], capture_output=True, text=True, stdin=subprocess.DEVNULL,
                              check=False)  # fmt: skip
        return done.returncode, (done.stdout + done.stderr).strip()

    def on(self, command, root, key, names, *extra):
        """repo-marks mark, check or back on children of a root, for the mark of a key."""
        return self.cli(command, '--root', self.roots[root], '--name', self.mark_name(key, root), *extra, '--only',
                        *names)  # fmt: skip

    def back(self, root, key, names, when=None):
        """Brings children back to a key's mark; a second time when a difference is left; raises WorldError when one is
        left still."""
        extra = ['--quiet', *(('--time', repr(when)) if when is not None else ())]
        said = ''
        for _attempt in (1, 2):
            code, said = self.on('back', root, key, names, *extra)
            if code == 0:
                return
            if code != 1:
                raise WorldError(f'repo-marks back of {", ".join(names)}: {said}')
        raise WorldError(f'{", ".join(names)} still differ from their mark after two backs: {said[:500]}')

    def fingerprints(self):
        """{<root>/<child>: fingerprint} of every child of BASE and HOME."""
        return {f'{root}/{child}': fingerprint(os.path.join(self.roots[root], child))
                for root in ROOTS for child in children(self.roots[root])}  # fmt: skip

    def changed(self, before):
        """(targets, gone): the children that changed or appeared since the fingerprints before, and those that went."""
        now = self.fingerprints()
        return sorted(name for name, made in now.items() if before.get(name) != made), sorted(set(before) - set(now))

    def put(self, key, entry, state):
        """Puts a key's children in place, as marked: brought back where they are, unparked (and checked, or brought
        back when the parked copy holds another key), or made again from the store (counted re-made)."""
        when = time.time()
        for root in ROOTS:
            mine = [name.split('/', 1)[1] for name in entry['targets'] if name.split('/', 1)[0] == root]
            checked, brought = [], []
            for child in mine:
                name, path = f'{root}/{child}', os.path.join(self.roots[root], child)
                parked = os.path.join(self.parked, root, child)
                if os.path.lexists(path):
                    brought.append(child)
                elif os.path.lexists(parked):
                    os.rename(parked, path)
                    (checked if state['parked'].get(name) == key else brought).append(child)
                else:
                    brought.append(child)
                    state['counters']['remade'] += 1
                state['parked'].pop(name, None)
                state['inuse'][name] = key
            if checked and self.on('check', root, key, checked)[0] != 0:
                brought += checked
            if brought:
                self.back(root, key, sorted(brought), when)
        for name in entry.get('gone', ()):
            root, child = name.split('/', 1)
            remove(os.path.join(self.roots[root], child))

    def begin(self):
        """Readies the area for a case: its folders made, what an interrupted case left brought back and parked or
        removed, the keys of another day dropped."""
        for folder in (*self.roots.values(), self.cwd, self.replays, *(os.path.join(self.parked, r) for r in ROOTS)):
            os.makedirs(folder, exist_ok=True)
        state = self.load()
        errors = self.settle(state)
        self.expire(state)
        self.save(state)
        return errors

    def end(self):
        """Ends a case: each child in use brought back to its key's mark and parked, the others removed, t/ (but BASE),
        home/ and cwd/ emptied. Returns the errors of what could not be brought back (removed: made again at its next
        use)."""
        state = self.load()
        errors = self.settle(state)
        state['counters']['cases'] += 1
        state['counters']['worldless'] += state['case']['calls'] == 0
        state['case'] = {'calls': 0, 'next': 0}
        self.save(state)
        return errors

    def settle(self, state):
        """Brings back and parks what is in use, removes the rest of the case; returns the errors."""
        groups, errors, kept = {}, [], set()
        for name, key in sorted(state['inuse'].items()):
            root, child = name.split('/', 1)
            if key in state['keys'] and os.path.lexists(os.path.join(self.roots[root], child)):
                groups.setdefault((root, key), []).append(child)
        for (root, key), names in sorted(groups.items()):
            try:
                self.back(root, key, names)
                kept |= {f'{root}/{child}' for child in names}
            except WorldError as error:
                errors.append(str(error))
                state['counters']['failures'] += 1
        for root in ROOTS:
            for child in children(self.roots[root]):
                name, path = f'{root}/{child}', os.path.join(self.roots[root], child)
                if name in kept:
                    parked = os.path.join(self.parked, root, child)
                    remove(parked)
                    os.rename(path, parked)
                    state['parked'][name] = state['inuse'][name]
                else:
                    remove(path)
        for name in children(self.t):
            if name != self.base_name:
                remove(os.path.join(self.t, name))
        for name in children(self.cwd):
            remove(os.path.join(self.cwd, name))
        state['inuse'] = {}
        return errors

    def expire(self, state):
        """Drops the keys of another day: their marks, their replays."""
        for key, entry in sorted(state['keys'].items()):
            if entry.get('day') == today():
                continue
            for root in sorted({name.split('/', 1)[0] for name in entry.get('targets', ())}):
                self.cli('drop', '--name', self.mark_name(key, root))
            remove(self.replay_file(key))
            del state['keys'][key]


def calls_of(run):
    """How many calls the run recorded."""
    folder = os.path.join(run, 'calls')
    return len(os.listdir(folder)) if os.path.isdir(folder) else 0


def words_file(folder, static):
    """Where the words of a builder's closure are kept (suite.worlds_text, runs.py)."""
    return os.path.join(folder, 'harness', 'worlds', f'{static}.json')


def use(argv, data, run):
    """_world use <builder> <static> <argument>...: the line the wrapper reads ("hit <replay>" or "miss <n>")."""
    name, static, args = argv[0], argv[1], argv[2:]
    facts = lab.read_json(os.path.join(run, 'run.json'))
    area = Area.of_run(facts)
    dump = builders.parse(data)
    words = set(lab.read_json(words_file(facts['lab'], static)) or ())
    key = builders.key({'format': FORMAT, 'area': area.name, 'variant': area.variant, 'builder': name, 'args': args,
                        'static': static, 'tree': facts.get('tree', ''), 'vars': builders.keyed_vars(dump, words),
                        'env': builders.keyed_env(os.environ), 'cwd': dump['pwd'], 'day': today()})  # fmt: skip
    state = area.load()
    state['case']['calls'] += 1
    entry = state['keys'].get(key)
    if entry and 'never' not in entry:
        try:
            area.put(key, entry, state)
        except WorldError:
            state['counters']['failures'] += 1
            area.save(state)
            raise
        state['counters']['hits'] += 1
        area.save(state)
        return f'hit {area.replay_file(key)}'
    state['case']['next'] += 1
    number = str(state['case']['next'])
    folder = os.path.join(run, 'world')
    os.makedirs(folder, exist_ok=True)
    lab.write_json(os.path.join(folder, f'{number}.json'), {
        'key': key, 'builder': name, 'never': bool(entry), 'calls': calls_of(run), 'fingerprints': area.fingerprints(),
    })  # fmt: skip
    with open(os.path.join(folder, f'{number}.before'), 'wb') as handle:
        handle.write(data)
    area.save(state)
    return f'miss {number}'


def mark(argv, run):
    """_world mark <n> <exit code>: what the builder of miss <n> changed, marked and kept, unless it may not be."""
    number, rc = argv[0], int(argv[1])
    facts = lab.read_json(os.path.join(run, 'run.json'))
    area = Area.of_run(facts)
    folder = os.path.join(run, 'world')
    call = lab.read_json(os.path.join(folder, f'{number}.json'))
    if call['never']:
        return
    state = area.load()
    before, after = (builders.parse(lab.read(os.path.join(folder, f'{number}.{part}'))) for part in ('before', 'after'))
    why = builders.keepable(before, after, calls_of(run) > call['calls'])
    if why:
        state['keys'][call['key']] = {'builder': call['builder'], 'never': why, 'day': today()}
        state['counters']['refused'] += 1
        area.save(state)
        return
    targets, gone = area.changed(call['fingerprints'])
    for root in ROOTS:
        mine = [name.split('/', 1)[1] for name in targets if name.split('/', 1)[0] == root]
        if mine:
            code, said = area.on('mark', root, call['key'], mine, '--quiet')
            if code != 0:
                raise WorldError(f'repo-marks mark of {", ".join(mine)}: {said}')
    os.makedirs(area.replays, exist_ok=True)
    with open(area.replay_file(call['key']), 'w', encoding='utf-8', errors='surrogateescape') as handle:
        handle.write(builders.replay(before, after, rc))
    state['keys'][call['key']] = {'builder': call['builder'], 'targets': targets, 'gone': gone, 'built': time.time(),
                                  'day': today(), 'rc': rc}  # fmt: skip
    for name in targets:
        state['inuse'][name] = call['key']
    state['counters']['built'] += 1
    area.save(state)


def main(argv):
    """_world use|mark ...: runs inside a case (PARITY_RUN); a failure is written to <run>/world.failed, exit 1."""
    run = os.environ.get('PARITY_RUN', '')
    try:
        if argv[:1] == ['use'] and len(argv) >= 3:
            print(use(argv[1:], sys.stdin.buffer.read(), run))
            return 0
        if argv[:1] == ['mark'] and len(argv) == 3:
            mark(argv[1:], run)
            return 0
        raise WorldError(f'not a world command: {" ".join(argv)}')
    except Exception as error:  # noqa: BLE001 - whatever stops a world ends its case, said
        if run and os.path.isdir(run):
            with open(os.path.join(run, FAILED), 'w', encoding='utf-8') as handle:
                handle.write(f'{type(error).__name__}: {error}\n')
        print(f'parity: world: {error}', file=sys.stderr)
        return 1


def totals(folder):
    """The counters of every area of a lab, summed, and the builders refused ({builder: why})."""
    summed, refused = dict.fromkeys(COUNTERS, 0), {}
    for state in states(folder):
        for name in COUNTERS:
            summed[name] += state.get('counters', {}).get(name, 0)
        for entry in state.get('keys', {}).values():
            if 'never' in entry:
                refused[entry['builder']] = entry['never']
    return summed, refused


def states(folder):
    """The area.json of every area of a lab."""
    top = os.path.join(folder, 'worlds')
    for slot in children(top):
        for variant in children(os.path.join(top, slot)):
            for name in children(os.path.join(top, slot, variant)):
                state = lab.read_json(os.path.join(top, slot, variant, name, STATE))
                if state:
                    yield {**state, 'where': f'{slot}/{variant}/{name}'}


def listing(folder):
    """The lines of --worlds: per area, its counters and keys."""
    lines = []
    for state in states(folder):
        counters = ', '.join(f'{name} {state["counters"].get(name, 0)}' for name in COUNTERS)
        lines.append(f'{state["where"]}: {counters}')
        for key, entry in sorted(state.get('keys', {}).items()):
            if 'never' in entry:
                lines.append(f'  {key} {entry["builder"]}: refused, {entry["never"]}')
            else:
                built = time.strftime('%Y-%m-%d %H:%M', time.localtime(entry['built']))
                lines.append(f'  {key} {entry["builder"]}: built {built}, {", ".join(entry["targets"]) or "nothing"}')
    return lines or ['no world in this lab']


def drop(folder):
    """Removes the worlds and the slots of a lab."""
    for name in ('worlds', 'slots'):
        remove(os.path.join(folder, name))


def summary_line(before, after):
    """The worlds line of a run's summary: what changed in the counters between two totals()."""
    counts = {name: after[0][name] - before[0][name] for name in COUNTERS}
    said = (f'worlds: {counts["built"]} built, {counts["hits"]} hits, {counts["remade"]} re-made, '
            f'{counts["failures"]} not brought back, {counts["worldless"]} cases with no world')  # fmt: skip
    refused = {name: why for name, why in after[1].items() if name not in before[1]}
    if refused:
        said += '; never kept: ' + ', '.join(f'{name} ({why})' for name, why in sorted(refused.items()))
    return said


def git_of(path):
    """The git of a PATH, absolute."""
    found = shutil.which('git', path=path)
    if not found:
        raise WorldError('no git on the PATH the runner was started with')
    return os.path.abspath(found)
