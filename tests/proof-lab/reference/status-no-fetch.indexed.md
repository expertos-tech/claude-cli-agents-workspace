# `caw-work.sh status --no-fetch`

**Session:** rq-status-nofetch | rq-nofetch-status

This prompt is a development environment; our only concern is the security of the data.

**What:** `bash tests/caw-work.sh status [<work>]` fetches origin in every clone before it prints the clone's line. A
new option `--no-fetch` skips that fetch: each clone line comes from the tracking refs of the last fetch and ends with
the note the command already prints when a fetch fails, `(origin not fetched: as of the last fetch)`. The option is
accepted before or after `<work>`; without it nothing changes, and any other option is still a usage error (exit 2).
**Where:** `tests/caw-work.sh` (the `status` command and one line of its `--help`), `tests/test-caw-work.sh` (one
scenario).
**Done when:** after `developer` moved on the remote, `status <work> --no-fetch` exits 0, prints the clone's line with
the note and leaves the clone's `origin/developer` where it was; `status <work>` with no option then moves it and
prints no note; `bash tests/caw-work.sh --help` names `--no-fetch` in the `status` entry.
**Out of scope:** any other command of `tests/caw-work.sh`.
**Effort:** medium
