---
name: caw-draft-prompt
description: "Organize a loose text of the owner into a draft plan in maintainers/plans/planning/ of a work clone (docs/<slug>), recorded in the index with its criticality and priority and committed there, in the owner's language, or printed with screen; /caw-new-request turns it into a request; --drop drops a plan still in planning. Use only when the owner asks."
argument-hint: "[screen] [text | path] | --drop <name> [reason] [--by <name>]"
disable-model-invocation: true
model: claude-opus-5-5
effort: medium
---

@workspace/rules/skills/draft-prompt/SKILL.md

**MANDATORY, NON-NEGOTIABLE, MAINTENANCE ONLY: the product first, the maintenance by reference.** This repository
exists to deliver the product, a multi-agent development workspace (`workspace/`). Every skill, plugin, script, rule
or improvement of the process (reason: an installation of the product showed its flow differing from the
maintenance's, the maintenance much more stable; the maintenance must run the product's code, never a copy of it):

1. Is built in the product, always. The maintenance never copies it: its skills, rules, agents and scripts reference
   the product's (the `@` line of a layer, a call of the product's script), never repeat it.
2. Has its target in the index entry of its plan or request, the field `target` (`both`, `product`, `maintenance`),
   read with `bash tests/caw-work.sh index show <kind>:<name> --json`, never guessed. Present: no question. Missing:
   the first action of the skill is `AskUserQuestion`, in the decision format, with `Both (Recommended)`,
   `Product only` and `Maintenance only`, and the answer is written in the entry (`target=<value>` in its
   `index add`, for a new plan or request; `index set <kind>:<name> target=<value>` for one that exists). Items 2 and
   3 are for the skill that writes or runs the plan or request; the review judges a change by items 1, 4 and 5.
3. Target `both` or `maintenance`: a second `AskUserQuestion`, "Are there rules specific to the maintenance in this
   feature?", with `No (Recommended)` and `Yes`. `Yes`, and neither the request nor the conversation describes them:
   stop with one question, "Describe what changes in the maintenance's behavior", and go on only with the answer.
4. Tests: the product first, then the maintenance. With the same input both give identical results and output, but
   what a rule of item 3 changes.
5. Scripts: small parts that can be reused, never one monolith. The same behavior: the maintenance runs the product's
   script. A different behavior: the maintenance writes `caw-<name>.<ext>`, beside its other scripts, which
   imports the product's common flow and implements only the difference.

Read that file in full and follow it as the procedure, with the sections below over it: they win where they differ.

---

## Ignore from the product skill

- Saving to `custom/plans/planning/`, the checkout or clone of `custom/` it writes in, and its commit and push: here
  the files go to `maintainers/plans/planning/` of a work clone of this repository (CAW rules).
- "Drop", its one call with `--reason` and `--by` and its two commits in `custom/`: here "Drop" of CAW rules.
- The `focus` of the plan: one project here, so it is left out.

## Mapping

| Product | Here |
| --- | --- |
| `custom/plans/planning/<yyyy-mm-dd>-<kebab-slug>.md` | `maintainers/plans/planning/<kebab-name>.md` of the clone |
| `bash scripts/aiwp-cmds.sh index <command>` (`show`, `add`, `set`) | `bash tests/caw-work.sh run <work> -- bash tests/caw-work.sh index <command>`: the product's script on `maintainers/` of the clone |
| `plans/index.json` of `custom/` | `maintainers/plans/index.json` of the clone |
| `custom/groups.json`, `rules/index.md` | `maintainers/groups.json`; `workspace/rules/index.md`, with `maintainers/` for `custom/` |
| `bash scripts/aiwp-cmds.sh drop plan:<name> [--reason "<reason>"] [--by <substitute>]` | `bash tests/caw-work.sh drop plan:<name>` at the root, then the reason and the substitute in a work clone (CAW rules) |
| `rules/request-writing.md` | `workspace/rules/request-writing.md` |
| `/new-request <file>`, `/archive` | `/caw-new-request <file>`, `/caw-archive` |
| a work clone of `custom/` on a work branch, its commit and push | a clone of `bash tests/caw-work.sh open docs/<slug>`, committed by path, pushed by its hooks (CAW rules) |
| `/merge` | `/caw-merge` |
| `python3 -I -B scripts/session-rename.py text --kind plan <kebab-slug>` of "The session name" | `python3 -I -B tests/caw-session-name.py text --kind plan <kebab-name>`, from the root: the plan's name, in the one store of the main root |
| the person | the owner |

## CAW rules

The flow probe, temporary, for every operation of its table this skill performs (read in full when the skill runs):

@.claude/flow-probe.md

- Ask the index for the pending plans and requests of the subject (`bash tests/caw-work.sh index find <words>`, then
  `index show <name>` and only the file it gives), never listing a folder of `maintainers/`: one this plan depends on,
  or one of the same subject, is named among the gaps.
- The plan is saved in the owner's language (`CLAUDE.md` "Language"), its `summary` and `keywords` too; no status
  line: its status, criticality and priority live only in the index.
- Public text: no company names, no customer or project names, no personal paths, no internal URLs
  (`.claude/rules/security.md`).
- Never written at the root (`.claude/rules/git.md` "Remote"). Before the first write, `screen` aside, open a work
  clone: `bash tests/caw-work.sh open docs/<slug>`, the slug in kebab-case from the subject, and write only there, by
  the clone's absolute path. A later change in the same conversation reuses that clone.
- Commit each save, every later change too, by path in the clone: the plan and `maintainers/plans/index.json`, a
  `docs(plans): ...` message (`.claude/rules/git.md`) in the clone's `tmp/caw-commit-msg.txt`, then
  `bash tests/caw-work.sh run <work> -- git add -- <paths>` and
  `bash tests/caw-work.sh run <work> -- git commit -F tmp/caw-commit-msg.txt -- <paths>`, the paths written out. The
  clone's hooks push the branch after the company-terms scan; a refused push is reported, never worked around. No
  suite here: it runs at `/caw-merge`.
- The summary's `File:` line is the plan's path in the clone, and it ends with
  `➜ Next: /caw-new-request <the plan's path in the clone>, on the same branch; then /caw-merge from the clone`. A
  request runs (`/caw-request`) only once `/caw-merge` took it into `developer`.

### Drop

`--drop <name> [reason] [--by <name>]`: at the root, alone, `bash tests/caw-work.sh drop plan:<name>`, the transition
commit of the move alone, pushed to `developer` within its checks (`.claude/rules/git.md` "Remote"); refused (a plan
`promoted`, which `/caw-archive` takes; one not on `origin/developer` yet): show its reasons, never work around them.
A reason or a substitute given: then a clone opened after the drop, `bash tests/caw-work.sh open docs/drop-<name>`,
where `bash tests/caw-work.sh run <work> -- bash tests/caw-work.sh index set plan:<name> reason=<text> by=<substitute>`
records them, committed by path (`maintainers/archive/index.json`) in a `chore(plans): ...` commit, and
`➜ Next: /caw-merge from the clone`. Neither given: nothing more.
