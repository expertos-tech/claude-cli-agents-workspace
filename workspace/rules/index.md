---
paths:
  - "custom/requests/**"
  - "custom/plans/**"
  - "custom/archive/**"
---

# index.md

The requests and plans of `custom/` are indexed: `custom/requests/`, `custom/plans/` and `custom/archive/` each hold an `index.json` at their root, with what exists, where it is (`path`), its status and its fields. Only `scripts/index.py` writes it, and it moves each file to the folder of its status in the same operation. `bash scripts/aiwp-cmds.sh index <command>` runs it on `custom/`; on a work clone of `custom/` (the `docs/<slug>` branch of `/draft-prompt` and `/new-request`, before `/merge` takes it into `custom/`), `python3 -I -B scripts/index.py --root <clone> <command>` runs it there, `<clone>` the path `open` prints (`.work/clones/<work>/custom`), and everything below holds the same. `python3 -I -B scripts/index.py --help` gives every command, field and transition.

## Ask the script

- Which requests or plans exist, in what status, in what order, which one is next: ask the script (`index list`, `index next`, `index find <words>`, `index show <name>`, `index progress <name>`, `index eligible <name>`; where the code of a delivered request is, its tags and the repositories it waits for: `index show <name>`, `index reached qa|main`, read from git), then read only the file it returned.
- Never list a collection folder (`custom/requests/`, `custom/plans/`, `custom/archive/` or one of their status folders) to find an item, and never read a whole `index.json`.
- Never edit an `index.json` and never move an item's file by hand (`git mv` included): a status changes by `index move`, a field by `index set`, a drop by `bash scripts/aiwp-cmds.sh drop`, the archive by `bash scripts/aiwp-cmds.sh archive`. A refused write writes nothing: fix the cause it names and run it again.
- The `.md` of a request or plan holds the content (objective, rules, criteria, decisions, steps, the "Execution" block); its status, project (`focus`), criticality, priority, order, dependencies, model and effort of each step live only in the index, never in a header line (`**State:**`, `**Project:**`, `Status:`, `Criticality:`) or in a table of a `README.md`.
- The archive (`custom/archive/`) is read only when the person asks (`/new-request --status --archive <days>`); a name the index resolves there is fine to show.
- After a write, `index check` passes; a failure is reported to the person with its line, never repaired by hand.

## Who reads the files

Whoever works on the mechanism itself reads the files directly: a change to `scripts/index.py` or `scripts/index.schema.json`, or an `index.json` that fails `index check` or cannot be read. Nobody else.
