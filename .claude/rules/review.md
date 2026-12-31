@workspace/rules/review.md

**MANDATORY, NON-NEGOTIABLE, MAINTENANCE ONLY: the product first, the maintenance by reference.** This repository
exists to deliver the product, a multi-agent development workspace (`workspace/`). Every skill, plugin, script, rule
or improvement of the process (reason: an installation of the product showed its flow differing from the
maintenance's, the maintenance much more stable; the maintenance must run the product's code, never a copy of it):

1. Is built in the product, always. The maintenance never copies it: its skills, rules, agents and scripts reference
   the product's (the `@` line of a layer, a call of the product's script), never repeat it.
2. Has its target in the index entry of its plan or request, the field `target` (`both`, `product`, `maintenance`),
   read with `bash scripts/caw-work.sh index show <kind>:<name> --json`, never guessed. Present: no question. Missing:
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
   script. A different behavior: the maintenance writes `scripts/caw-<name>.<ext>`, which
   imports the product's common flow and implements only the difference.

The sections below win where they differ; its `paths:` do not limit it here.

---

## Ignore from the product rule

- How, "For a project diff, `/code-review` is an equivalent": the review here is the `reviewer` subagent.
- How, the audit file phase 1 printed: this repository's gate prints none.
- "QA at the merge", the mutation run by the program: `/caw-merge` has no flow, so its `qa` reads whether the tests
  protect the changed rules, with no mutation, when the range changes what `/caw-merge` "Mapping" names. The same for
  the mutation of a step of a request: `/caw-request` has no flow, and the step's `qa` reads the tests.

## Mapping

| Product | Here |
| --- | --- |
| the human | the owner |
| waves | stages |
| the gate (`rules/git.md` "Gate", `/merge`), its two phases | `/caw-merge`: the tests `execute-before-commit.sh` names with the base, `bash scripts/check.sh --merge --base origin/developer --i18n-pending` (the validations), then the review, then the push of `developer` |
| the range phase 1 printed | `origin/developer..<sha>` |
| `bash scripts/aiwp-cmds.sh step range <work>/<clone>`, the range of the review of a step | `bash scripts/caw-work.sh step range <work>` |
| what phase 1 already verified; a failing test | what the validations and the recorded tests already proved; a failing check |
| `bash scripts/aiwp-cmds.sh index reached main --at <repo>=<candidate>,...`, the requests in `qa` | `bash scripts/caw-work.sh index reached main --at claude-cli-agents-workspace=<candidate>`: the requests in `qa` its candidates cover, with their Execution blocks |
| `rules/security.md` "Hard rules", `rules/models.md` | `.claude/rules/security.md` (the product's list with this repository's rows), `.claude/rules/models.md` |
| a protection (a hook, a gate, a permission) | a hook, a deny rule, the gate, a file mode |
| the warnings board of the merge (`/merge`) | the warnings board of `/caw-merge`, `/caw-promote qa`, `/caw-bugfix` and `/caw-promote main` |
| a warning the human answers `request` in the warnings board of `/merge` | `maintainers/requests/to-do/<kebab-title>.md`, recorded with `index add request <kebab-title> ready=true`, adjustment size, source: the review |

## CAW rules

- The brief never gives the reviewer your conclusion.
- A review the owner asks for runs with the effort the owner gives.
- The brief also gives the changelog sections of the range: the root `CHANGELOG.md`, and `workspace/CHANGELOG.md` for
  a product change.
- Question 1, at every merge, not only at the final review of `/caw-promote main`: also an Execution block the code contradicts, and a changelog
  entry with no change behind it, or a change a user would notice with no entry.
- The changelogs' groups (`.claude/rules/docs.md` "Changelogs"), at every merge, within question 1: an entry in a
  group of another subject, a size its content contradicts (a new capability marked `patch`), an entry that is a log
  instead of a functional summary (a list of files, business rules in detail, how it was built), product detail
  repeated in the root `CHANGELOG.md`, a missing `- Maintenance:` line where the maintenance took part.
- A BLOCKER: fix it, run the tests `execute-before-commit.sh` names for the fix and the validations again, then the
  return review.
- A security BLOCKER counts only when a second clean-context review confirms it from the code.
- The integration of `/caw-promote qa` (the product's row of "When"): one `reviewer`, `claude-opus-5-5`, effort
  `medium`, after the publication, on the range from the previous `origin/qa` to the candidate, its brief the requests
  the version commit moved to `qa` and the recorded pass of the validations of the plan. A BLOCKER goes to
  `/caw-bugfix qa` from that candidate.
