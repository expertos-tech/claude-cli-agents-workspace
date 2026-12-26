---
name: caw-changelog-update
description: "Number the groups of ## [Unreleased] of the product's changelog (workspace/CHANGELOG.md), the maintainer's (CHANGELOG.md of the root) or both into dated version sections, in the normal flow: no promotion, no tag. A work clone, a request in doing listing the versions, the files checked, then /caw-merge. Use only when the owner asks."
argument-hint: "[product | maintainer]"
disable-model-invocation: true
model: claude-opus-5-5
effort: medium
---

@workspace/rules/skills/changelog-update/SKILL.md

Read that file in full and follow it as the procedure, with the sections below over it: they win where they differ.

---

## Ignore from the product skill

- The arguments `<project>...` and `custom`, the candidates of `aiwp-project-state.sh` and the checkbox question:
  here the two changelogs of this repository ("CAW rules").
- Steps 2 and 3, the request written in `custom/requests/to-do/` and moved to `doing` by `open --request`, and the
  flow probe of `start`: here the request is born in the clone, recorded and moved to `doing` there, in the commit of
  the numbering ("CAW rules"); `bash tests/caw-work.sh open ... --request` and the eligibility of `index next` do not
  apply to it, since this skill is its execution, and no operation of `.claude/flow-probe.md` runs.
- Step 4's rewrite of the request in `custom/`: the request is written after the numbering, in the clone, from the
  versions written there.

## Mapping

| Product | Here |
| --- | --- |
| `python3 -I scripts/changelog-update.py`, `scripts/git-flow.py` | `python3 -I workspace/scripts/changelog-update.py`, `workspace/scripts/git-flow.py`, from the root |
| the repository and its `CHANGELOG.md` | this repository: `product` is `workspace/CHANGELOG.md`, `maintainer` the root `CHANGELOG.md` |
| step 1 at `origin/<base>` | `git fetch -q origin`, then `number --repo . --at origin/developer --json <file>` at the root, each file |
| `bash scripts/aiwp-cmds.sh open <work> <repo>... --branch docs/changelog-update-<date> --request <name>` | `bash tests/caw-work.sh open docs/changelog-update-<yyyy-mm-dd>` (`-2`, `-3` when the remote holds it): one clone for both files, with no `--request` |
| `number --repo .work/clones/<work>/<clone>`, `check --repo ...` | the same, `--repo .work/clones/<work>/claude-cli-agents-workspace`, each file |
| the Markdown lint, `bash scripts/validate.sh --path <clone> --only markdown ...` | `bash tests/caw-work.sh run <work> -- bash tests/check.sh --validations --base origin/developer --i18n-pending`: the validations of the difference, which lint every changed Markdown file, the root's included |
| `custom/requests/to-do/<name>.md`, `bash scripts/aiwp-cmds.sh index ...` | `maintainers/requests/doing/<name>.md` of the clone, `bash tests/caw-work.sh run <work> -- bash tests/caw-work.sh index ...` |
| `focus=<the project, or custom>` | no `focus` (one project here); `target=product`, `maintenance` or `both`, by the files numbered |
| the commit of the changelog alone | one commit of the numbered files with the request and `maintainers/requests/index.json` ("CAW rules") |
| `/merge` | `/caw-merge` from the clone |
| the person | the owner |

## CAW rules

- Arguments: `product`, `maintainer`, or nothing. Anything else: say the three in one line and stop. Nothing: one
  decision through `/caw-question`, with `Both (Recommended)`, `Product` and `Maintainer`, its example the
  versions step 1 found for each file (a file with nothing to number said so); `Both` numbers both files.
- Each file is its own series: the product's versions (`vX.Y.Z`) and the maintenance's (`vmX.Y.Z`) never follow each
  other's, and numbering one never touches the other's `Unreleased`.
- Step 1 runs at the root, read only, before the clone; nothing to number in every file chosen: open nothing, write
  and commit nothing, and say so.
- The request, after steps 4 and 5 passed in the clone: `changelog-update-<yyyy-mm-dd>` (`-2`, `-3` when the index of
  `origin/developer` has it), written to `maintainers/requests/to-do/<name>.md` of the clone in the product's short
  form, one `**What:**` list per file under its path, each line `X.Y.Z — <title>: <one direct sentence of what it
  brings>`; then, in the clone, `index add request <name> summary=... keywords=... type=docs criticality=low
  priority=low criticalityInferred=true ready=true target=<value>`, `index move request:<name> doing` and
  `index check`, and `python3 workspace/scripts/request-format.py --root maintainers --no-focus <name>` exits 0.
- One commit, in the clone, by path: the numbered changelogs, `maintainers/requests/doing/<name>.md` and
  `maintainers/requests/index.json`, its message in the clone's `tmp/caw-commit-msg.txt`,
  `docs(changelog): number the Unreleased into versions` with one body line per file (`<file>: <first> to <top>`);
  `bash tests/caw-work.sh run <work> -- git add -A -- <paths>`, then `... -- git commit -F tmp/caw-commit-msg.txt --
  <paths>`. The clone's hooks push it after the company-terms scan.
- `/caw-merge` takes the clone like any other, with its "A changelog update": no entry in either changelog, and the
  request moved to `dev` by `bash tests/caw-work.sh merged <work> --request <name>`, since the work records none.
- The footer: `--work .work/clones/<work>`.
