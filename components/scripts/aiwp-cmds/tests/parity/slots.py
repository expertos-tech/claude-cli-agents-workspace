"""The slots of a run: one per job, numbered from 0 and kept across runs, each running one scenario at a time (both
variants, one after the other), so the world of a slot (world.py) is never used by two cases at once."""

import contextlib
import queue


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
