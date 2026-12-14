---
name: caw-new-request
description: "Turn the owner's ideas, or a draft plan of /caw-draft-prompt, into a plan (maintainers/plans/planning/) or a request (maintainers/requests/to-do/, in the format of workspace/templates/request.md), recorded in the index, in a work clone, committed there for /caw-merge, asking only the doubts with no best alternative; a summary on screen; --status lists what exists. Use only when the owner asks."
argument-hint: "[plan | request] [ideas | path] | --status [--doing | --open | --done | --archive <days>]"
disable-model-invocation: true
model: claude-opus-5-5
effort: high
---

@workspace/rules/skills/new-request/SKILL.md

**MANDATORY, NON-NEGOTIABLE, MAINTENANCE ONLY: the product first, the maintenance by reference.** This repository
exists to deliver the product, a multi-agent development workspace (`workspace/`). Every skill, plugin, script, rule
or improvement of the process (reason: an installation of the product showed its flow differing from the
maintenance's, the maintenance much more stable; the maintenance must run the product's code, never a copy of it):

1. Is built in the product, always. The maintenance never copies it: its skills, rules, agents and scripts reference
   the product's (the `@` line of a layer, a call of the product's script), never repeat it.
2. Has its target in the index entry of its plan or request, the field `target` (`both`, `product`, `maintenance`),
   read with `bash tests/caw-work.sh index show <kind>:<name> --json`, never guessed. Present: no question. Missing:
   the first action of the skill is a decision through `/caw-question`, with `Both (Recommended)`, `Product only`
   and `Maintenance only`, and the answer is written in the entry (`target=<value>` in its
   `index add`, for a new plan or request; `index set <kind>:<name> target=<value>` for one that exists). Items 2 and
   3 are for the skill that writes or runs the plan or request; the review judges a change by items 1, 4 and 5.
3. Target `both` or `maintenance`: a second question through `/caw-question`, "Are there rules specific to the
   maintenance in this feature?", with `No (Recommended)` and `Yes`. `Yes`, and neither the request nor the
   conversation describes them: stop with one question, "Describe what changes in the maintenance's behavior", and go
   on only with the answer.
4. Tests: the product first, then the maintenance. With the same input both give identical results and output, but
   what a rule of item 3 changes.
5. Scripts: small parts that can be reused, never one monolith. The same behavior: the maintenance runs the product's
   script. A different behavior: the maintenance writes `caw-<name>.<ext>`, beside its other scripts, which
   imports the product's common flow and implements only the difference.

Read that file in full and follow it as the procedure, with the sections below over it: they win where they differ.

---

## Ignore from the product skill

- Saving to `custom/requests/` or `custom/plans/`, the checkout or clone of `custom/` it writes in, and its commit and
  push: here the files go to `maintainers/` of a work clone of this repository (CAW rules).
- The role of a separate Claude project (`rules/request-writing.md` "Role"): this session drafts from the repository
  root, writing in its clone.
- The `focus` of a request or plan: one project here, so it is left out.

## Mapping

| Product | Here |
| --- | --- |
| `custom/requests/to-do/<yyyy-mm-dd>-<kebab-slug>.md` | `maintainers/requests/to-do/<kebab-name>.md` of the clone |
| a plan of `/draft-prompt`, `custom/plans/planning/<file>` | a draft plan of `/caw-draft-prompt`, `maintainers/plans/planning/<name>.md` |
| `bash scripts/aiwp-cmds.sh index <command>` that writes (`add`, `set`, `move`) or checks (`check`) | `bash tests/caw-work.sh run <work> -- bash tests/caw-work.sh index <command>`: the product's script on `maintainers/` of the clone |
| `bash scripts/aiwp-cmds.sh index status [...]` of "Status", its output shown as it came | `bash tests/caw-work.sh index status [...]` at the root, once per call: the same command on `maintainers/`, with `/caw-request`, `/caw-new-request`, `bash tests/caw-work.sh close`, the open works of this root with the session of their request and the `language` of this root's `.claude/settings.local.json` passed by the wrapper |
| `bash scripts/aiwp-cmds.sh index <command>` of a lookup (`next`, `list`, `find`, `show`, `eligible`, `progress`) | `bash tests/caw-work.sh index <command>` at the root: the product's script on `maintainers/` (`--help` of `python3 -I -B workspace/scripts/index.py`) |
| `bash scripts/aiwp-cmds.sh status` | `bash tests/caw-work.sh status` |
| `requests/index.json`, `plans/index.json` of `custom/` | `maintainers/requests/index.json`, `maintainers/plans/index.json` of the clone |
| `custom/groups.json` | `maintainers/groups.json` |
| `rules/index.md` | `workspace/rules/index.md`, with `maintainers/` for `custom/` |
| `rules/request-writing.md` | its procedure, plus `.claude/rules/process.md` steps 2 and 3 |
| `/request <file>`, `/request` | `/caw-request <name>`, `/caw-request` |
| a work clone of `custom/` on a work branch, its commit and push | a clone of `bash tests/caw-work.sh open docs/<slug>`, committed by path, pushed by its hooks (CAW rules) |
| `git -C <clone> add -A -- <those paths>`, then `git -C <clone> commit -F <message file> -- <those paths>`, pushed by the clone's hooks | the message in the clone's `tmp/caw-commit-msg.txt`, then `bash tests/caw-work.sh run <work> -- git add -A -- <paths>` and `bash tests/caw-work.sh run <work> -- git commit -F tmp/caw-commit-msg.txt -- <paths>`, the paths written out (`maintainers/requests/`, `maintainers/plans/`), scope `plans` for a plan alone; the hooks push after the company-terms scan |
| the line `➜ Next: /merge, then /request <name>` | `➜ Next: /caw-merge from the clone; then /caw-request <name>`; a plan alone, `➜ Next: /caw-merge from the clone` |
| `/merge` | `/caw-merge` |
| `python3 -I -B scripts/session-rename.py text --kind new-rq <kebab-slug>` of "The session name" | `python3 -I -B tests/caw-session-name.py text --kind new-rq <kebab-name>`, from the root: the request's name, in the one store of the main root |
| the user | the owner |

## CAW rules

The flow probe, temporary, for every operation of its table this skill performs (read in full when the skill runs):

@.claude/flow-probe.md

- Arguments: `--status [...]` first: the product's "Status", read only, at the root, and nothing else. Otherwise
  `plan` or `request` first, then the ideas as free text or the path of a file holding them. Default: `request` when
  the path is a draft plan of `/caw-draft-prompt` (a plan in `planning`, by
  `bash tests/caw-work.sh index show plan:<name>`) or a plan with the owner's answers exists for the subject, else
  `plan`. Empty: ask for the ideas in one line and stop. Never implement here.
- Read what the ideas touch in `workspace/`, and ask the index for the plans and requests of the subject
  (`bash tests/caw-work.sh index find <words>`, then `index show <name>` and only the file it gives); never duplicate
  a plan that exists: extend it.
- Never written at the root (`.claude/rules/git.md` "Remote"). Before the first write, the clone: from a draft plan of
  `/caw-draft-prompt` not yet on `origin/developer`, the draft's clone and branch (its path in `.work/clones/`, or the
  clone this conversation opened), so the draft needs no merge first; else a new one,
  `bash tests/caw-work.sh open docs/<slug>`, the slug in kebab-case from the subject. Write only there, by the clone's
  absolute path. A later change in the same conversation reuses that clone.
- **Plan** (`maintainers/plans/planning/<kebab-name>.md`): the problem, the options with trade-offs, the
  recommendation, the design, and numbered decisions (D-1, D-2...), with no status line; recorded with
  `index add plan <name> summary=<one line> keywords=<JSON list> criticality=<level> priority=<level>`.
- **A draft plan given**: as `.claude/rules/process.md` step 3, last bullet; what it writes into the plan goes below
  its sections, in its language. With `plan`, only the plan is written, and it stays in `planning` until a request is
  written from it.
- **Request**: its text names the plan it builds too, and the `steps` of its entry take the effort of each by
  `.claude/rules/models.md`. Besides `index check`, `bash tests/caw-work.sh run <work> -- python3
  workspace/scripts/request-format.py --root maintainers --no-focus <name>` passes (exit 0) before the summary; a
  later change to a request written before the index converts it the same way (`/caw-request` "CAW rules").
- The tests each step names (the product's step 3): a stage tests what `execute-before-commit.sh` names
  (`.claude/rules/process.md` step 4), so a step names a proof of an area, by its command as
  `bash tests/check.sh --list` prints it, only when the owner asks for it or a rule requires it (the git flow's,
  `.claude/rules/git.md` "Proofs"); else it names none.
- On screen, a plan by its title, file and language, the recommendation in a line and every decision still open,
  never the whole plan unless the owner asks; the files by their path in the clone.
