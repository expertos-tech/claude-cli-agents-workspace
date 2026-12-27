"""The slots of a run: one per job, numbered from 0 and kept across runs, each running one scenario at a time (both
variants, one after the other), so the world of a slot (world.py) is never used by two cases at once. A slot also holds
its own copy of the new command and its components (slots/<n>/command, slots/<n>/components), the one its new variant
runs, so what that run read can be told (reads.py)."""

import contextlib
import os
import queue
import shutil

from . import lab, reads

DIGESTS = 'digests.json'


class Pool:
    """The free slots of a run."""

    def __init__(self, jobs):
        """jobs: how many scenarios run at the same time, so how many slots."""
        self.free = queue.Queue()
        for number in range(jobs):
            self.free.put(number)

    @contextlib.contextmanager
    def slot(self):
        """A free slot for the time of the block; waits for one."""
        number = self.free.get()
        try:
            yield number
        finally:
            self.free.put(number)


def folder_of(folder, slot):
    """The folder of a slot of a lab."""
    return os.path.join(folder, 'slots', str(slot))


def sync(folder, slot, digests):
    """Makes the slot's copy equal to the lab's command and components, as digests ({<part>/<path>: digest}, the lab's
    map, trees.current) says: only the files whose digest differs from what the copy holds are copied, those the lab no
    longer has removed. The copy's files are never read here. Returns the slot's folder."""
    copy = folder_of(folder, slot)
    os.makedirs(copy, exist_ok=True)
    held = lab.read_json(os.path.join(copy, DIGESTS)) or {}
    for rel, digest in sorted(digests.items()):
        target = os.path.join(copy, rel)
        if held.get(rel) == digest and os.path.lexists(target):
            continue
        os.makedirs(os.path.dirname(target), exist_ok=True)
        if os.path.lexists(target):
            os.unlink(target)
        shutil.copy2(os.path.join(folder, rel), target, follow_symlinks=False)
    for rel in sorted(set(held) - set(digests)):
        target = os.path.join(copy, rel)
        if os.path.lexists(target):
            os.unlink(target)
    for part in reads.PARTS:
        prune(os.path.join(copy, part))
    lab.write_json(os.path.join(copy, DIGESTS), digests)
    return copy


def prune(top):
    """Removes the empty folders below top, deepest first."""
    for path, _names, _files in os.walk(top, topdown=False):
        if path != top and not os.listdir(path):
            os.rmdir(path)
