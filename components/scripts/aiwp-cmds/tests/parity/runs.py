"""One scenario of the matrix, run with the old programs and then with the new command: its suite assembled, its
environment, its time limit, and the file that says what the recordings were made of (done.json: the static key, the
runs, what the new variant read). Each variant runs in the area of its slot (world.py): the repositories its builders
make are kept there between cases and brought back by git; its recordings (run.json, calls/, log.txt) are in
runs/<id>/<variant>/. The new variant runs the slot's copy of the new command (slots.py), so its reads are known."""

import os
import signal
import subprocess
import threading
import time

from . import fresh, lab, reads, slots, suite, trees, world

VARIANTS = ('old', 'new')
GRACE = 10
# What git and the programs a scenario runs open when they want a person: each returns at once, the same for both
# variants (trees.QUIET stands in for those named on a line).
NOBODY = {'GIT_EDITOR': 'true', 'GIT_SEQUENCE_EDITOR': 'true', 'EDITOR': 'true', 'VISUAL': 'true', 'GIT_PAGER': 'cat',
          'PAGER': 'cat'}  # fmt: skip


class Groups:
    """The process groups this runner started, so that a limit or an interruption ends them and nothing else."""

    def __init__(self):
        """Starts with none."""
        self.lock, self.held, self.stopped = threading.Lock(), set(), False

    def start(self, words, **options):
        """Starts a command in a terminal session of its own, still a child of this process: no program of it reaches
        the terminal this runs in, so none waits there for a person. It leads a process group too, which is what a
        limit ends."""
        with self.lock:
            if self.stopped:
                raise lab.Refused('interrupted')
            process = subprocess.Popen(words, start_new_session=True, **options)
            self.held.add(process.pid)
            return process

    @staticmethod
    def send(group, number):
        """Sends a signal to a group; False when nothing of it runs."""
        try:
            os.killpg(group, number)
            return True
        except (ProcessLookupError, PermissionError):
            return False

    def end(self, process):
        """Ends what still runs in the group of a process: asked first, killed after a while."""
        deadline = time.monotonic() + GRACE
        asked = self.send(process.pid, signal.SIGTERM)
        while asked and time.monotonic() < deadline:
            process.poll()
            asked = self.send(process.pid, 0)
            time.sleep(0.05)
        self.send(process.pid, signal.SIGKILL)
        process.wait()
        with self.lock:
            self.held.discard(process.pid)

    def stop(self):
        """Ends every group: the run was interrupted."""
        with self.lock:
            self.stopped = True
            held = list(self.held)
        for group in held:
            self.send(group, signal.SIGTERM)
        time.sleep(1 if held else 0)
        for group in held:
            self.send(group, signal.SIGKILL)


def environment(facts, folder, real_docker):
    """The environment of a scenario: the inherited one, whatever says a session runs this and the git of the PATH
    included, with a home (facts "home", else <folder>/home), a temporary folder (facts "fixtures", also PARITY_T, where
    the suite makes BASE) and git settings of its own, no variable of either command, editors and pagers that return at
    once, and the docker of the lab first unless the scenario needs the real one."""
    env = {name: value for name, value in os.environ.items()
           if 'FACADE' in name or not name.startswith(('AIWP_', 'CAW_', 'PARITY_', 'XDG_', 'GIT_'))}  # fmt: skip
    env.update(
        HOME=facts.get('home') or os.path.join(folder, 'home'), TMPDIR=facts['fixtures'], PARITY_RUN=folder,
        PARITY_T=facts['fixtures'], GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1', GIT_TERMINAL_PROMPT='0',
        GIT_CEILING_DIRECTORIES=facts['fixtures'], PYTHONDONTWRITEBYTECODE='1', **NOBODY,
    )  # fmt: skip
    first = [os.path.join(facts['lab'], name) for name in (trees.QUIET, *(() if real_docker else (trees.BIN,)))]
    env['PATH'] = os.pathsep.join([*first, env.get('PATH', os.defpath)])
    return env


class Scenario:
    """One entry of the matrix on one side."""

    def __init__(self, folder, matrix, name, side, made_of):
        """folder: the lab; matrix: the loaded matrix; name: S-<nnn>; side: its letter; made_of: what every recording
        depends on (fresh.recording_key)."""
        self.lab, self.name, self.side = folder, name, side
        self.entry, self.facts = matrix.entries[name], matrix.sides[side]
        self.id = f'{name}.{side}'
        self.suite = self.entry['sources'][side]['suite']
        self.worlds = self.facts.get('worlds', {}).get(self.suite, [])
        self.prefix, self.groups = 'tmp', ''
        self.folder = os.path.join(folder, 'runs', self.id)
        self.made_of = made_of
        profile = lab.read_json(os.path.join(folder, 'command', 'profiles', f'{self.facts["profile"]}.json'))
        self.legacy = profile['legacy_record']

    def text(self, extra):
        """The suite of the scenario, assembled. extra: the text of the new scenarios of the side."""
        source = self.entry['sources'][self.side]
        path = os.path.join(self.lab, 'old', source['suite'])
        text = trees.read_text(path)
        new = source.get('new', False)
        self.prefix, self.groups = suite.world_prefix(text), suite.groups_text(path)
        return suite.assemble(
            text, source['function'], trees.harness_argv(self.lab), self.legacy['section'], extra=extra if new else '',
            noted=[name for name in self.facts['noted'] if suite.defines(text, name)],
            replaced=[tuple(pair) for pair in self.facts['replaced'].get(source['suite'], ())],
            changes=[(change['old'], change['new']) for change in self.entry.get('changes', ())
                     if change['side'] == self.side],
            groups=self.groups, worlds=self.worlds, kept=self.kept,
        )  # fmt: skip

    def kept(self, static, words):
        """Keeps the words of a builder's closure where its calls read them (world.use)."""
        path = world.words_file(self.lab, static)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        lab.write_json(path, words)

    def key(self, text):
        """The static key of the scenario's recordings, wherever the lab is (fresh.static_key)."""
        return fresh.static_key(self.made_of, self.facts, self.entry, text, self.groups, self.lab)

    def recorded(self, key):
        """Whether the recording is fresh: whole, of the same static key, and what it read unchanged."""
        return fresh.is_fresh(self.folder, key, trees.current(self.lab))

    def run(self, text, key, timeout, groups, slot=0):
        """Runs both variants in a slot and writes done.json; whatever an earlier run left goes first. The slot's copy
        of the new command is made equal to the lab's first, and what the new variant reads of it is collected."""
        lab.remove(self.folder)
        os.makedirs(self.folder)
        digests = trees.current(self.lab)
        copy = slots.sync(self.lab, slot, digests)
        results = {'old': self.variant('old', text, timeout, groups, slot, copy)}
        known = reads.usable(copy)
        reads.reset(copy)
        results['new'] = self.variant('new', text, timeout, groups, slot, copy)
        found = reads.collect(copy, digests) if known else 'all'
        if not groups.stopped:
            lab.write_json(os.path.join(self.folder, 'done.json'),
                           {'key': key, 'runs': results, **fresh.dependencies(found, digests)})  # fmt: skip

    def variant(self, variant, text, timeout, groups, slot, copy):
        """Runs one variant in its area, with the slot's copy (copy) of the new command: {"exit", "timeout", "start",
        "end"}, and "world" when its world could not be put in place (the case was ended: not run)."""
        folder = os.path.join(self.folder, variant)
        os.makedirs(os.path.join(folder, 'calls'))
        area = world.Area(self.lab, slot, variant, self.suite, self.prefix, world.git_of(os.environ.get('PATH', '')))
        area.begin()
        source = self.entry['sources'][self.side]
        lab.write_json(os.path.join(folder, 'run.json'), {
            'scenario': self.id, 'variant': variant, 'lab': self.lab, **area.facts(), 'run': folder,
            'objects': os.path.join(self.folder, 'objects'), 'path': os.environ.get('PATH', os.defpath),
            'command': os.path.join(copy, 'command'), 'components': os.path.join(copy, 'components'),
            'harness': trees.harness_argv(self.lab), 'profile': self.facts['profile'],
            'legacy': self.legacy, 'mirror': bool(self.entry.get('mirror')), 'suite': self.suite,
            'prefix': self.prefix, 'current': suite.CURRENT, 'function': source['function'],
            'tree': trees.tree_digest(self.lab, variant),
        })  # fmt: skip
        file = os.path.join(self.lab, variant, os.path.dirname(self.suite), f'parity-{self.id}.sh')
        with open(file, 'w', encoding='utf-8') as handle:
            handle.write(text)
        facts = {'fixtures': area.t, 'home': area.roots['home'], 'lab': self.lab}
        started, late = time.time(), False
        with open(os.path.join(folder, 'log.txt'), 'wb') as log:
            process = groups.start(
                ['bash', file], cwd=area.cwd, stdin=subprocess.DEVNULL, stdout=log,
                stderr=subprocess.STDOUT, env=environment(facts, folder, self.entry.get('real_docker', False)),
            )  # fmt: skip
            try:
                process.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                late = True
            groups.end(process)
        os.unlink(file)
        failed = os.path.join(folder, world.FAILED)
        said = trees.read_text(failed).strip() if os.path.exists(failed) else ''
        area.end()
        for name in ('p', 'world', 'world.dump'):
            world.remove(os.path.join(folder, name))
        result = {'exit': process.returncode, 'timeout': late, 'start': started, 'end': time.time()}
        return {**result, 'world': said} if said else result
