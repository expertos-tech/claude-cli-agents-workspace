# `status --no-fetch` of the work branch component

**Session:** rq-status-nofetch | rq-nofetch-status

This prompt is a development environment; our only concern is the security of the data.

**What:** `bash scripts/caw-work.sh status [<work>]` runs `status` of the work branch component
(`components/scripts/workbranch/`), which fetches the remote in every path of a work before it prints the path's lines.
A new option `--no-fetch` skips that fetch: each path's lines come from the tracking refs of the last fetch and its
base line ends with the note the command already prints when a fetch fails, `, as of the last fetch`. The option is
accepted before or after `<work>`; without it nothing changes, and any other option is still a usage error (exit 2).
**Where:** `components/scripts/workbranch/workbranch.py` (the option of `status`), `entry_status.py` beside it (the
`status` command), `usage.py` beside it (one line of the `status` entry of the help),
`components/scripts/workbranch/tests/test_entry_life.py` (one test).
**Done when:** after `developer` moved on the remote, `status <work> --no-fetch` exits 0, prints the path's base line
with the note and leaves the path's `origin/developer` where it was; `status <work>` with no option then moves it and
prints no note; `python3 -I components/scripts/workbranch/workbranch.py --help` names `--no-fetch` in the `status`
entry.
**Out of scope:** any other command of the work branch component.
**Effort:** medium
