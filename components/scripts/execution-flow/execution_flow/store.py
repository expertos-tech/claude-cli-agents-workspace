"""The runs of the flows on disk: one JSON file per run in <data>/runs/, written whole or not at all.

Example:
    store = Store("/tmp/data")
    with store.locked("a1b2c3"):
        run = store.read("a1b2c3")
        store.write(run)
"""

import contextlib
import fcntl
import json
import os
import re

from . import flow as flows

RUN_ID = re.compile(r'[0-9a-f]{6}')


class Store:
    """The runs of one data folder."""

    def __init__(self, data):
        self.data = data
        self.folder = os.path.join(data, 'runs')

    def _path(self, run_id, suffix='.json'):
        """The file of a run."""
        return os.path.join(self.folder, run_id + suffix)

    @contextlib.contextmanager
    def locked(self, run_id):
        """Only one process at a time changes a run. Reading needs no lock: a write replaces the file in one move."""
        os.makedirs(self.folder, exist_ok=True)
        with open(self._path(run_id, '.lock'), 'w', encoding='utf-8') as file:
            fcntl.flock(file, fcntl.LOCK_EX)
            yield

    def read(self, run_id):
        """The run, or None when there is none with this id."""
        if not RUN_ID.fullmatch(run_id):
            return None
        try:
            with open(self._path(run_id), encoding='utf-8') as file:
                return json.load(file)
        except FileNotFoundError:
            return None

    def write(self, run):
        """Keeps the run, its file replaced in one move."""
        temporary = self._path(run['id'], f'.{os.getpid()}.tmp')
        with open(temporary, 'w', encoding='utf-8') as file:
            json.dump(run, file, ensure_ascii=False, indent=2)
            file.write('\n')
        os.replace(temporary, self._path(run['id']))

    def all(self):
        """Every run, by the time it started."""
        if not os.path.isdir(self.folder):
            return []
        names = [name[:-5] for name in os.listdir(self.folder) if name.endswith('.json')]
        runs = [run for run in map(self.read, names) if run]
        return sorted(runs, key=lambda run: (run['started'], run['id']))

    def open_of(self, session):
        """The open flow of a session, the last one started; None with none."""
        runs = [run for run in self.all() if session and run['session'] == session]
        runs = [run for run in runs if run['state'] != flows.END and not run.get('left')]
        return max(runs, key=lambda run: run['started']) if runs else None

    def named(self, token, session=''):
        """The run a token names, whatever the step it was given at; with a token of none, the open flow of the
        session; None with neither."""
        return self.read(token.partition('-')[0]) or self.open_of(session)
