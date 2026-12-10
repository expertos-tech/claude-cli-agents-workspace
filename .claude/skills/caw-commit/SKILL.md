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
- The product's pre-push secret scan of a clone: here the clone's hooks run the company-terms scan
  (`tests/caw-work.sh`).

## Mapping

| Product | Here |
| --- | --- |
| `rules/git.md` "Commits" | `.claude/rules/git.md` |
| keys, tokens, credentials, `.env` | also company terms, personal paths, e-mail addresses, internal URLs (`.claude/rules/security.md`) |
| the checkout of a clone | this session's clone in `.work/clones/` |
| `git -C <checkout> add -- <paths>`, then `git -C <checkout> commit -F <file> -- <paths>` | the message in the clone's `tmp/caw-commit-msg.txt` (git-ignored, never committed; `run` refuses a path in `.git`), then `bash tests/caw-work.sh run <work> -- git add -- <paths>` and `bash tests/caw-work.sh run <work> -- git commit -F tmp/caw-commit-msg.txt -- <paths>` |

## CAW rules

- No clone (none opened in this conversation, and the session not started in one): refuse and commit nothing, as
  `.claude/skills/caw-merge/SKILL.md` "Where the session is", "No clone", says.
- No suite before a commit: the proofs of a stage run in the stage (`.claude/rules/process.md` step 4).
