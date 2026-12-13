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
- The order of the requests free to run is one, the script's: `round` ascending (none last), then criticality (`high`, `medium`, `low`, none; an inferred one as its level), then `priority` (none: `medium`), never before a request it comes after (`after`, `required` or `suggested`), then `created`, then name. `index next` gives the first of each group (`focus`) in it; the **Requests** table of the pending panel (`/new-request --status`) lists the free ones of a group in it, and its **Next to run** offers, of the firsts `index next` prints, the first in it, whatever subject group it sits in: the panel, the closing boards and `/merge` name the same request.
- A request may start when `index eligible <name>` exits 0. Exit 1 is a refusal (`ready` not true, not in `to-do`). Exit 3 (last line `ask:`) means its only reasons are its order or its concurrency (a `required` after not delivered yet, a `notWith` request in `doing`): the person's decision, which `/request` asks and passes to the scripts as `--start-anyway` (`index move <name> doing --start-anyway`, `bash scripts/aiwp-cmds.sh open ... --request <name> --start-anyway`), kept as `accepted` on that start's `history` entry. Such a request stays out of `index next`, the panel's **Requests** and **Next to run** and the closing boards; nobody changes its `after` or `notWith` to get past it.
- Never list a collection folder (`custom/requests/`, `custom/plans/`, `custom/archive/` or one of their status folders) to find an item, and never read a whole `index.json`.
- Never edit an `index.json` and never move an item's file by hand (`git mv` included): a status changes by `index move`, a field by `index set`, a drop by `bash scripts/aiwp-cmds.sh drop`, the archive by `bash scripts/aiwp-cmds.sh archive`. A refused write writes nothing: fix the cause it names and run it again.
- The `.md` of a request or plan holds the content (objective, rules, criteria, decisions, steps, the "Execution" block); its status, project (`focus`), criticality, priority, order, dependencies, model and effort of each step live only in the index, never in a header line (`**State:**`, `**Project:**`, `Status:`, `Criticality:`) or in a table of a `README.md`.
- `subject` and `criticalityInferred`, written on every plan and request recorded (`/draft-prompt`, `/new-request`): `subject` is the id of a group of `custom/groups.json` (the groups of the pending panel of `/new-request --status`, each an `id` and a `title` in `en`, `pt` and `es`, in display order; the script refuses any other id, and any `subject` with no valid groups file), the nearest group when none fits, said to the person in the summary so they can correct it with `index set <name> subject=<id>`; no groups file: no `subject`. A criticality the person did not give is inferred from the impact (blocking: `high`; debt: `medium`; improvement: `low`; adjusted by the effort) and written with `criticalityInferred=true` (shown `<level>*`); a criticality the person gives later, by `index set <name> criticality=<level>`, removes the flag; a request with `ready` false that is backlog with no deadline gets none (shown `—`).
- The archive (`custom/archive/`) is read only when the person asks (`/new-request --status --archive <days>`); a name the index resolves there is fine to show.
- After a write, `index check` passes; a failure is reported to the person with its line, never repaired by hand.

## Who reads the files

Whoever works on the mechanism itself reads the files directly: a change to `scripts/index.py` or `scripts/index.schema.json`, or an `index.json` that fails `index check` or cannot be read. Nobody else.
