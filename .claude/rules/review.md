@workspace/rules/review.md

The sections below win where they differ; its `paths:` do not limit it here.

---

## Ignore from the product rule

- How, "For a project diff, `/code-review` is an equivalent": the review here is the `reviewer` subagent.
- How, the audit file phase 1 printed: this repository's gate prints none.

## Mapping

| Product | Here |
| --- | --- |
| the human | the owner |
| waves | stages |
| the gate (`rules/git.md` "Gate", `/merge`), its two phases | `/caw-merge`: `bash tests/check.sh --merge --base origin/developer --i18n-pending` (the validations and the check of the recorded proofs), then the review, then the push of `developer` |
| the range phase 1 printed | `origin/developer..<sha>` |
| what phase 1 already verified; a failing test | what the validations and the recorded proofs already proved; a failing check |
| `bash scripts/aiwp-cmds.sh index reached main --at <repo>=<candidate>,...`, the requests in `qa` | `bash tests/caw-work.sh index reached main --at claude-cli-agents-workspace=<candidate>`: the requests in `qa` its candidates cover, with their Execution blocks |
| `rules/security.md` "Hard rules", `rules/models.md` | `.claude/rules/security.md` (the product's list with this repository's rows), `.claude/rules/models.md` |
| a protection (a hook, a gate, a permission) | a hook, a deny rule, the gate, a file mode |
| a warning the human answers `request` in the warnings board of `/merge` | `maintainers/requests/to-do/<kebab-title>.md`, recorded with `index add request <kebab-title> ready=true`, adjustment size, source: the review |

## CAW rules

- The brief never gives the reviewer your conclusion.
- Into `developer`: what is already on `developer` was reviewed by the merge that brought it; never again.
- A review the owner asks for runs with the effort the owner gives.
- The brief also gives the changelog sections of the range: the root `CHANGELOG.md`, and `workspace/CHANGELOG.md` for
  a product change.
- Question 1, at every merge, not only at the final review of `/caw-promote main`: also an Execution block the code contradicts, and a changelog
  entry with no change behind it, or a change a user would notice with no entry.
- The changelogs' groups (`.claude/rules/docs.md` "Changelogs"), at every merge, within question 1: an entry in a
  group of another subject, a size its content contradicts (a new capability marked `patch`), product detail repeated
  in the root `CHANGELOG.md`, a missing `caw-` reference where the maintenance took part.
- A BLOCKER: fix it, run the validations again and, when the fix changes an area, the proofs of that area only, then
  the return review.
- A security BLOCKER counts only when a second clean-context review confirms it from the code.
- The integration of `/caw-promote qa` (the product's row of "When"): one `reviewer`, `claude-opus-5-5`, effort
  `medium`, after the publication, on the range from the previous `origin/qa` to the candidate, its brief the requests
  the version commit moved to `qa` and the recorded pass of the validations of the plan. A BLOCKER goes to
  `/caw-bugfix qa` from that candidate.
- The warnings: at a merge into `developer`, at `/caw-promote qa`, at `/caw-bugfix` and at `/caw-promote main`, the warnings board of `workspace/rules/git.md` "Waves"
  lists each one once, with its case, and the merge goes on only after the owner decided every one: fix, a `ready`
  request, or accept.
