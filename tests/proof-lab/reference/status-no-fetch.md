# Functional request: `caw-work.sh status --no-fetch`

**Project:** claude-cli-agents-workspace

**Session:** rq-status-nofetch | rq-nofetch-status

This prompt is a development environment; our only concern is the security of the data.

**State:** ready. Size: adjustment. Source: the reference request of the proof lab (`tests/proof-lab/reference.sh`), a
small fixed request run end to end in a throwaway copy of the repository to measure the request flow.

## What

`bash tests/caw-work.sh status [<work>]` fetches origin in every clone before it prints the clone's line, which takes
seconds per clone and needs the remote. A new option `--no-fetch` skips that fetch: each clone line is computed from
the tracking refs of the last fetch and ends with the note the command already prints when a fetch fails,
`(origin not fetched: as of the last fetch)`. The option is accepted before or after `<work>`. Without it nothing
changes, and any other option is still a usage error (exit 2).

## Where

- `tests/caw-work.sh`: the `status` command, and one line in the `status` entry of its `--help` saying what
  `--no-fetch` does.
- `tests/test-caw-work.sh`: one scenario.

## Done when

- One scenario of `tests/test-caw-work.sh` proves it: after `developer` moved on the remote, `status <work> --no-fetch`
  exits 0, prints the clone's line with the note and leaves the clone's `origin/developer` where it was; `status
  <work>` with no option then moves it and prints no note.
- `bash tests/caw-work.sh --help` names `--no-fetch` in the `status` entry.

## Effort

medium
