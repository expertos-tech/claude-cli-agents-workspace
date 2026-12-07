---
name: caw-commit
description: "Create one Conventional Commit per logical change of this session in its work clone of .work/clones/, by path, per .claude/rules/git.md; at the root it refuses and points at the clone flow. Use only when the owner asks to commit."
argument-hint: "[--all]"
disable-model-invocation: true
model: claude-opus-5-5
effort: medium
---

@workspace/rules/skills/commit/SKILL.md

Read that file in full and follow it as the procedure, with the sections below over it: they win where they differ.

---

## Ignore from the product skill

- `--repo`, the clones of `.work/clones/` as separate repos and `custom/`: here there is one repository, and its commits
  are made only in the clone of `.work/clones/` the session works in (CAW rules).
- The step that checks a project's `CHANGELOG.md`: `/caw-merge` writes both changelogs.
- The product's pre-push secret scan of a clone: here the clone's hooks run the company-terms scan
  (`tests/caw-work.sh`).

## Mapping

| Product | Here |
| --- | --- |
| `rules/git.md` "Commits" | `.claude/rules/git.md` |
| keys, tokens, credentials, `.env` | also company terms, personal paths, e-mail addresses, internal URLs (`.claude/rules/security.md`) |
| the checkout of a clone | this session's clone in `.work/clones/` |

## CAW rules

### At the root

Nothing is committed at the root (`.claude/rules/git.md` "Remote"): with no clone (none opened in this conversation,
and the session not started in one), refuse, commit nothing, and say why: what enters `developer` goes through a work
branch and `/caw-merge`. Point at the clone flow: `bash tests/caw-work.sh open <type>/<slug>`, the change written and
committed there, then `/caw-merge` from the clone; a plan or a request by `/caw-draft-prompt` or `/caw-new-request`,
which open their clone themselves. The root keeps only the transition commits of `bash tests/caw-work.sh` (start, put
back, drop, archive).

### In a work clone

- `--all`: every pending change of the clone, not only this session's.
- This request authorizes commits only: no push, no branch, no tag, no merge.
- No suite before a commit: the proofs of a stage run in the stage (`.claude/rules/process.md` step 4).
- A finding of company data: stop and report it without printing the term.
- Stage, then commit by the same paths, written out in the command (never in a shell variable: zsh passes an unquoted
  variable as one word): the message of `.claude/rules/git.md` in the clone's `tmp/caw-commit-msg.txt` (git-ignored,
  never committed; `run` refuses a path in `.git`), then `bash tests/caw-work.sh run <work> -- git add -- <paths>`
  and `bash tests/caw-work.sh run <work> -- git commit -F tmp/caw-commit-msg.txt -- <paths>`. The clone's hooks push
  it; a refused push (a company term) is reported, never worked around.
