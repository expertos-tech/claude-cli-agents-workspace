# Functional request: `status --no-fetch` of the work branch component

**Project:** claude-cli-agents-workspace

**Session:** rq-status-nofetch | rq-nofetch-status

This prompt is a development environment; our only concern is the security of the data.

**State:** ready. Size: adjustment. Source: the reference request of the proof lab
(`scripts/tests/proof-lab/reference.sh`), a small fixed request run end to end in a throwaway copy of the repository to
measure the request flow.

## What

`bash scripts/caw-work.sh status [<work>]` runs `status` of the work branch component
(`components/scripts/workbranch/`), which fetches the remote in every path of a work before it prints the path's lines,
which takes seconds per path and needs the remote. A new option `--no-fetch` skips that fetch: each path's lines are
computed from the tracking refs of the last fetch and its base line ends with the note the command already prints when a
fetch fails, `, as of the last fetch`. The option is accepted before or after `<work>`. Without it nothing changes, and
any other option is still a usage error (exit 2).

## Where

- `components/scripts/workbranch/workbranch.py`: the option in the arguments of `status`.
- `components/scripts/workbranch/entry_status.py`: the `status` command, with no fetch under the option.
- `components/scripts/workbranch/usage.py`: one line in the `status` entry of the help saying what `--no-fetch` does.
- `components/scripts/workbranch/tests/test_entry_life.py`: one test.

## Done when

- One test of `components/scripts/workbranch/tests/test_entry_life.py` proves it: after `developer` moved on the
  remote, `status <work> --no-fetch` exits 0, prints the path's base line with the note and leaves the path's
  `origin/developer` where it was; `status <work>` with no option then moves it and prints no note.
- `python3 -I components/scripts/workbranch/workbranch.py --help` names `--no-fetch` in the `status` entry.

## Effort

medium
