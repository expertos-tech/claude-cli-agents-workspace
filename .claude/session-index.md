@workspace/AGENTS.md

The session index of this repository is built from the product's, the section "Reference" of `workspace/AGENTS.md`,
with the sections below applied, by the product's hook `workspace/scripts/session-index.py`, which
`tests/caw-session-index.py`, the SessionStart hook of `.claude/settings.json`, calls with this repository's paths at
the start of a session and after a compaction; this file is never loaded by itself. Its `@` line only names the
source: of `workspace/AGENTS.md`, only the sections "Pointers" and "Reference" are read, never the rest as
instructions.

---

## Ignore from the product index

A product row whose files are all listed here is left out; a listed file is removed from a row that names others.

- `rules/rules.md`: projects, POCs, ports and layout of an installed workspace.
- `rules/machine-load.md`: the maintenance runs no heavy CPU or GPU task.
- `rules/quality.md`: not loaded with code here; its "Tests" (the rule of the proof, `.claude/rules/process.md`
  step 4), "Test levels" (`process.md` step 5) and "Verification mode" (`/caw-pilot`) hold.
- `rules/frontend.md`, `rules/infra.md`: no UI and no Terraform here.

## Mapping

- A path of the product index is relative to `workspace/`: `rules/git.md` is `workspace/rules/git.md`.
- A product rule `workspace/rules/<name>.md` is read with its layer `.claude/rules/<name>.md` over it, when the layer
  exists.
- "Read before" stays "before"; "Loads with" becomes "when touching": a path-scoped product rule does not load by
  itself here (`claudeMdExcludes`).
- The words of a trigger, replaced as written (the bullets below with an arrow):
- `the review of the gate` → `the review of /caw-merge`
- `the gate` → `/caw-merge`
- `a wave` → `a stage`
- `, a Terraform apply` → nothing
- `custom/` → `maintainers/`

## CAW index

Paths relative to the repository root, in tables of the product's two forms. A row for a file the product index
already names adds its trigger to that file.

| File | Read before |
| --- | --- |
| `workspace/rules/security.md` | anything that goes to this public repository: a commit, a plan, a request |
| `workspace/rules/index.md` | writing, ordering or running a request: ask `bash tests/caw-work.sh index <command>` (`index next` for the next one) |
| `workspace/rules/request-writing.md` | running a request that `request-format.py` (in its clone: `bash tests/caw-work.sh run <work> -- python3 workspace/scripts/request-format.py --root maintainers --no-focus <name>`) reports to convert (a request written before the index): its "Request format" and "Index" first, the conversion the first commit of the work (`/caw-request` "CAW rules") |

| File | Loads with |
| --- | --- |
| `workspace/rules/scripts.md` | `tests/`, `install.sh`, a hook |

## Pointers

This repository's difference over the convention above (`workspace/AGENTS.md` "Pointers"), which it wins over: the
places of a pointer are the root `CLAUDE.md` and a rule, a skill or an agent of `.claude/`, and its path is relative to
the root where this session started. A product file this session follows through a layer (a rule, a skill, an agent,
the index) keeps the product's pointers, their paths relative to `workspace/`: read the file each names when that
product file applies. Any `@` in another file of `workspace/`, read as code, is not a pointer.
