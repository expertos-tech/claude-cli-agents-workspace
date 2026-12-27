"""One run of the command line of a work branch: Entry, built from a profile (profile.Profile), the session that runs
it (None: a terminal) and dry-run. Each command of the entry is a method of it named for the command ("-" written
"_": start_over), taking the command's arguments as an argparse.Namespace (the fields ./workbranch.py's parse gives
them) and returning the exit code, or raising common.Usage (exit 2) or common.Refused (exit 1) with the reason.

Entry keeps the state of one run (the lines it says, the last line open holds back, the temporary clone of a data root
of its own while one stands for it, what a transition carried or set aside) and gets its methods from one mixin per
responsibility, each in its own module, calling one another through self:

- entry_works.Works: the works, their paths and names, and the name of a request a command is given.
- entry_data.DataRoot: the data root of the profile and the transition commits made on it.
- entry_own_clone.OwnClone: the temporary clone of the remote of a data root of its own, and what goes into it by hand.
- entry_open.Open: open, the points of a command, and what an open checks, installs and records.
- entry_start.Start: the start of a request, by start and by open --request.
- entry_moves.Moves: repair, drop and archive, and the work branch path a move of the index is committed in.
- entry_flow_paths.FlowPaths: the path of a way down and a release path, the paths only the git flow opens.
- entry_status.Status: status and stop-check.
- entry_paths.PathCommands: run, push, leave, record, language and hook, on the paths of a work.
- entry_close.Close: close, held, discard and start-over.
- entry_merged.Merged: merged, and the checks of a request before its merge is recorded.
- entry_index.Index: index, the index program run on the data root.
- entry_release.Release: release, the moves of the requests a publication reached.
- entry_steps.Steps: step start, done and range.

The commands repair, merged, drop, archive and release with no --stage or --check run inside entry.own_clone(), as
./workbranch.py runs them.

Used alone, with the folder above ./workbranch/ on sys.path; nothing runs on import:

    import argparse

    from workbranch.entry import Entry
    from workbranch.profile import Profile

    entry = Entry(Profile('/srv/acme/flow.json'), session=None, dry_run=True)
    raise SystemExit(entry.close(argparse.Namespace(work='invoice-total')))
"""

import contextlib
import os
import sys

from . import record
from .entry_close import Close
from .entry_data import DataRoot
from .entry_flow_paths import FlowPaths
from .entry_index import Index
from .entry_merged import Merged
from .entry_moves import Moves
from .entry_open import Open
from .entry_own_clone import OwnClone
from .entry_paths import PathCommands
from .entry_release import Release
from .entry_start import Start
from .entry_status import Status
from .entry_steps import Steps
from .entry_works import Works


class Entry(
    Works,
    DataRoot,
    OwnClone,
    Open,
    Start,
    Moves,
    FlowPaths,
    Status,
    PathCommands,
    Close,
    Merged,
    Index,
    Release,
    Steps,
):
    """One run of the command line: the profile, the session, dry-run, and where its lines go."""

    def __init__(self, profile, session, dry_run):
        """Keeps what the run works on."""
        self.profile, self.session, self.dry_run = profile, session or None, dry_run
        # While open runs: its last stdout line so far, held back (None: nothing held), so the point after_open runs
        # before open prints its last line.
        self.held_back = None
        # Whether the line of a data root whose repository lacks its remote was said (committed).
        self.said_local = False
        # Whether a transition commit of this run was made: it sent what waited in the data root, or said why not.
        self.wrote = False
        # Whether the data root is, for now, that of a temporary clone of its remote (own_clone), and (that clone, the
        # checkout it stands for) while it is.
        self.in_clone, self.shown = False, None
        # What by_hand brought from the checkout of a data root of its own into the commits (carry): {path: the blob
        # of the checkout's file}; and the index files a transition set aside while it commits from what HEAD holds
        # (set_aside): {path: (the bytes on disk, the bytes the commit starts from)}.
        self.carried, self.aside = {}, {}
        # Whether an agent runs this command, so its commits end with the agent's line: the variable of the profile's
        # agent_env set and not empty; with no agent_env, a session given.
        self.agent = bool(os.environ.get(profile.agent_env) if profile.agent_env else self.session)
        record.configure(
            profile.record_keys, profile.legacy_record, write=not dry_run, say=self.warn, scanner=profile.scanner
        )

    def say(self, line):
        """A line of what happened, on stdout. While open holds its last line (self.held_back a list), the line held
        before is printed and this one held instead."""
        line = self.shown_path(line)
        if self.held_back is None:
            print(line, flush=True)
            return
        for before in self.held_back:
            print(before, flush=True)
        self.held_back = [line]

    def warn(self, line):
        """An attention or progress line, on stderr."""
        print(self.shown_path(line), file=sys.stderr, flush=True)

    def say_lines(self, lines):
        """The lines a program printed, on stdout as they are."""
        for line in lines:
            self.say(line)

    @contextlib.contextmanager
    def saying(self, told):
        """Runs the body, then prints the lines the index program printed into told (say_lines), also when the body is
        refused once its operation ran (a push refused, the move undone): what the operation made before it was
        undone is said all the same."""
        try:
            yield
        finally:
            self.say_lines(told)
