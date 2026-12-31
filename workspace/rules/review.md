# review.md

## Two roles

- During a request the agent is its developer: it implements, tests what it did, makes sure it works, fixes and tests again. No independent review runs during the waves, hooks and security included, but the review that closes each step of a request with more than one step ("When"): the agent's own tests of its difference close each wave (a work session, `rules/quality.md` "Tests"). No whole suite closes a wave: the test of the difference with the base (what `scripts/execute-before-commit.sh` names) runs at `/merge`, with the review, because a merge can bring code nobody tested yet (`rules/quality.md` "Test levels").
- The review runs once per merge, once per step of a request with more than one step, and once more on the integration of a promotion to `qa`, as the tech lead: it validates what the agent did against the request and the standards already defined, before it enters the base. It stops only a real BLOCKER ("Findings"); a warning (`rules/security.md` "Warnings") reaches the human once, in the warnings board and the closing board of the merge, and a small fix is applied by the developer.

## When

Once per merge, between the two phases of the gate (`rules/git.md` "Gate", `/merge`), on every change to a project, once per step of a request with more than one step, before the step is `done`, and once per promotion to `qa`, on its published candidate. A further round only when the human asks, or after the fixes of its findings ("The return review"). Each with `claude-opus-5-5` and the effort of its row; the test that comes with it is the level of `rules/quality.md` "Test levels".

| Merge | Scope | Effort |
| --- | --- | --- |
| Into `developer` (`/merge`) | Only the difference that enters: the range phase 1 printed; a request with more than one step, every step `done`: only what no review saw yet, `step range` after phase 1 (below) | `medium` |
| A step of a request with more than one step (`/request`), before it is `done` | What no review saw yet: in each clone, the commits `bash scripts/aiwp-cmds.sh step range <work>/<clone>` lists to review and each merge whose resolution it names | `medium` |
| The integration of a promotion to `qa` (`/promote qa`), on the published candidate | Each repo promoted from the previous `qa` to the candidate, one `reviewer` per project: whether the work of the merges it brings works together (contracts, configuration, migrations, the calls between what different merges changed), with the results of the complete test of that difference | `medium` |
| A fix of `qa` or `main` (`/bugfix --merge`) | All the clones of the fix together, each with the range its phase 1 printed against its destination: one `reviewer`, before any push in any repository (a BLOCKER stops the fix with nothing pushed). Its way down has none, even when a step adapted a conflict: only the build and the tests of the difference of a step resolved in its clone (`prove`); a step that needs no person goes down in the publication's push | `high` |
| Into `main` (`/promote main`) | Everything since the last final tag, widened to what the reviewer judges necessary: callers, dependents, the docs of what changed | `high` |

- A step of a request with more than one step (multi-step-requests BR-4, BR-11): its review covers everything the work branch gained since the last reviewed point, read when it runs and never stored, `step range` (`scripts/step-range.py --help`): from the `sha` of the step done last while the work branch holds it, else `developer...HEAD` (no step done with a `sha`: steps done before this flow, a request that gained its steps after committing work; the step closing has no `base`). What `developer` brought by a merge is left out, its conflict resolution kept (`git show --remerge-diff <merge>`); so a fix of a warnings board or a plan committed between two steps is reviewed by the next step. The `qa` first ("QA at the merge"), then one `reviewer`; the brief adds the step's business rules and acceptance criteria (its `Covers:`), the draft of its `## Stopped — <step id> — <yyyy-mm-dd>` section (its `Review:` filled after the review) and each resolution of the merge of its start (`rules/git.md` "Waves"). A BLOCKER is fixed in the step, with the return review; a WARNING goes to the wave's warnings board; a FIX is applied. Only an approved review lets the step be `done` (`bash scripts/aiwp-cmds.sh step done <work>`, its `sha` the commit the review approved); nothing moves on `developer` and the work branch stays.
- The merge of a request with more than one step (multi-step-requests BR-7, BR-11): only after its last step is `done` (`/merge`, the gate and `merged` refuse it before). Each step's review covered its work, so the merge's covers only what no review saw yet, `bash scripts/aiwp-cmds.sh step range <work>/<clone>` after phase 1: from the `sha` of the step done last, the merge of the base of phase 1 (its resolution only), the CHANGELOG commit, the fixes and anything committed after that step; with no step holding a `sha` (steps done before that record), the whole range phase 1 printed, as before. The qa as "QA at the merge" says. Nothing to review and no resolution: no review. The brief adds the steps' `## Stopped` sections as text, the evidence of their reviews.
- `/promote main`: the final review runs once per project of the promotion, all in parallel, each its own `reviewer` with effort `high` (git-flow BR-38): its range, each repo of that project from its last final tag to the candidate promoted; its requests, every one in `qa` the promotion covers (`bash scripts/aiwp-cmds.sh index reached main --at <repo>=<candidate>,...`). A conflict between two projects (an API, a contract or a shared configuration one ships and the other uses) is named with its effect and the options, and asked once.
- `/promote qa`: each merge reviewed its own work, so its review judges only the integration, after the publication (`rules/skills/promote/SKILL.md` step 8), never each change again; its plan names the conflicts between projects, asked once, before. A BLOCKER it finds goes to `/bugfix qa` from that candidate.
- A finding of a promotion before its publication (a failing build or suite, a BLOCKER of the final review) holds it before `qa` or `main` moves, and the person decides in one question: fixed inside the promotion, or the promotion cancelled. In `/promote main` a fix made there gets a return review, effort `high`, on the commits after the version commit, which also checks that each one has its entry in the changelog section published. One of the integration comes after the publication of the candidate: `rules/skills/promote/SKILL.md` "What a promotion finds".
- One `reviewer` subagent per merge, with the effort of its base. A range too large for one context is split in parts, each to its own `reviewer` with the same effort, in parallel.
- A change to an existing script (an installer, a hook): the review covers only its difference. The reviewer reads the rest of the file to understand the difference, never to review the whole script again.

## How

- The reviewer has a clean context and did not write the code: the `reviewer` subagent (`rules/models.md`), read-only. For a project diff, `/code-review` is an equivalent.
- Its brief gives, as text (`rules/models.md` "Brief"), only what applies to the review: the clone path, the range (its part of it) with the files it changes, the audit file phase 1 printed, the request (or requests: at `/promote main` every one in `qa` it covers, with its Execution blocks, whose acceptance criteria it records each as proven, pending or failed, BR-39; at a `/bugfix` the defect as the human described it), what phase 1 already verified, and the authorizations: each decision of the human in the request, its plan or the conversation that allows something a validator would flag (an allow rule, an accepted risk, a public push after the warning; each warning answered `accept` or `request` in a warnings board), quoted with where it came from. It asks only these three questions:

  ```text
  1. What was asked against what was done: for each business rule and acceptance criterion of the request, done and
     proven by a test, done and not proven, or not done; a change that does not do what was asked or reads it wrong.
  2. What went beyond the request: each change of the range with no request behind it, classified CONSEQUENCE (of
     what) or UNEXPLAINED.
  3. What existed and was lost: behavior, a test, a protection (a hook, a gate, a permission) or a documented promise
     that worked before the range and is removed or weakened with no request behind it.
  Before reporting, check each finding against the authorizations: what the human authorized is not a finding.
  Report each defect as BLOCKER or WARNING ("Findings"), with path:line.
  ```

- The reviewer never edits, and never re-runs a check that passed on the tree it reviews. Nothing with valid evidence for the same state of code, configuration and environment runs again (the check ledger, `rules/scripts.md`).
- The `qa` of the merge ("QA at the merge") runs before the review; its result goes into the reviewer's brief as evidence, never as a verdict.
- `/promote main` also checks the CHANGELOG against question 1 (an entry with no change behind it, a change a user would notice with no entry), and its brief adds a fourth question, on the documents the range promotes (each Markdown file it adds, changes or renames): "4. For each document promoted, does what it says conflict with another document (of the repo, of the project, or a rule it cites)? Name both, with path:line." A conflict is a finding like any other. Its place, its references and its standard are the script's document proof, never the reviewer's (`rules/skills/promote/SKILL.md`). A fix of `qa` or `main` (`/bugfix`) goes straight to homologation or production: every change beyond the defect described is a BLOCKER, even when it is right, and so is a commit that depends on anything not on its destination.

## Profiles the reviewer calls

- A proof the reviewer needs and cannot read from the code: it calls the `qa`, the `developer` (to show a fix is possible, in a temporary copy of the clone, discarded after; never in the clone) or the `architect`, in a subagent of its own. Its brief carries the request's rules and criteria, the range and the paths, the question, and none of the reviewer's context or conclusions.
- The limits of `rules/models.md` hold for them: at most 4 subagents at once in all, in every call the model of the profile's row in `rules/models.md` "Subagents" and an explicit effort, the `guard-subagent-model` hook. A `qa` the reviewer calls calls no other profile.
- The verdict cites each result it relies on; the subagent's finding is weighed like the reviewer's own ("Findings").

## QA at the merge

The `qa` profile (`rules/agents/qa.md`) tests with no context: its brief carries the business rules and acceptance criteria of the request, how to run, the addresses of the Docker copy, the range and the paths, never the developer's summary, tests or claims. It returns results and evidence, never a fix.

| Merge | When the qa runs | What it does |
| --- | --- | --- |
| Into `developer` | The range changes code with business rules or their tests; never for documentation or configuration only | The mutation of the difference is run by the program, as a step of the merge (`bash scripts/flow.sh prove`), only on the files with no result that still holds (a step of the request may have left one), and what survives is answered there, with no qa. The qa runs only on the changed code no mutation reached (a language with no mutation tool here, a file it could not mutate), and reads whether the tests protect its rules (the AC-n → test list) |
| A step of a request with more than one step | What the step's review covers (`step range`) changes code with business rules or their tests; effort `high` | Reads whether the tests protect the step's rules and criteria (the AC-n → test list). The mutation of the lines the step changed is run by the program, after its tests and before its review, and what survives is answered there. In the flow of `/request` the reviewer of the step reads the tests too, with no qa, and judges each answer |
| Into `main` (`/promote main`) | The production holds such code | Mutation testing on the most important business rules of the production's difference only, and Bruno, Sonar and screens when the project has them (`rules/quality.md` "QA") |

- The closing board of the merge says in `Review:` whether the qa ran, and why or why not.
- What the qa finds follows the levels of "Findings": a BLOCKER goes back to the developer, a WARNING to the warnings board, a FIX to the developer.

## The developer's answer

The developer (the session of `/merge`) answers each BLOCKER: `fix`, or `dispute` with evidence (a test, a `path:line`, the request's text). A dispute goes to the human with both positions, and the human decides; a finding is never dropped in silence.

## The return review

After the fixes of a review's BLOCKERs, the same at a merge into `developer` and into `main`: two `reviewer` subagents in parallel, clean context, never the reviewer that found them.

| Part | Scope | Effort | Reports |
| --- | --- | --- | --- |
| Focused | Each BLOCKER of the round before and its fix | `high` | Per finding: fixed or still open; the same class of defect in another spelling or case; a test that proves the fix; what the fix itself broke |
| Light | The whole range again | `medium` | Only a BLOCKER that the fixes caused (a regression); anything else follows "Findings" |

- Brief of the focused part: each finding as reported, the commits of its fix, what the suite proved, and the authorizations. Brief of the light part: the range, the commits of the fixes and the authorizations, with no finding.
- A finding whose class comes back after a fix: the next fix changes approach (a list of what is allowed instead of what is refused, a narrower scope, a refusal instead of an approval), never one more spelling.
- A third return review with a BLOCKER still open: stop, and give the human the open findings and the options: narrow the change, merge without that part with a `ready` request for it, or keep fixing.

## Findings

- BLOCKER, only one of:
  - it breaks a hard rule (`rules/security.md` "Hard rules");
  - a correctness defect of what was asked: the change does not do what the request says, or breaks something that worked (a failing test included);
  - a change outside the scope of the request, or a loss with no request behind it (question 2 UNEXPLAINED, question 3);
  - a real security risk that a mistake reaches (a person or an agent doing its normal work), not only someone writing code to escape the checks on purpose;
  - an acceptance criterion not proven, only when the request requires that proof in this delivery.
- WARNING: only one of the three cases of `rules/security.md` "Warnings", with its case. It never returns the branch and never opens a round: it goes to the warnings board of the merge, once, and the human decides (`/merge`).
- FIX: a small, obvious defect within the scope of the request. The developer applies it in the clone, with the tests of what it changes, and names it in the closing board's `Commits:`; it opens no review round and never reaches the warnings board.
- Nothing else is reported: a best practice, a hardening idea, a deliberate-escape scenario, a theoretical possibility, a proof the request leaves for later, a check that only makes the validation slower (a mandatory review or check that must run is never a defect of the delivery).
- Not a finding: what the human authorized (the brief's authorizations), and a finding the human already decided in an earlier round (an accepted risk, a warning answered). Never repeat one.
- A finding is not accepted only because it came. Check why the code is that way. Still disagree: give the human both positions and let the human decide.
- Weighing a finding: its probability, its technical and business impact, the concrete evidence, the requirements, the real conditions of use, and the cost of not fixing it. A theoretical possibility is not a finding. A rare case with a concrete scenario and a severe impact (data loss, a vulnerability, a duplicated financial operation, a serious compromise) is a BLOCKER, within the items above (a correctness defect, a security risk a mistake reaches): the list stays closed.
- Never report style the formatter fixes. Never praise.

## Report format

```text
VERDICT: APPROVED | APPROVED_WITH_WARNINGS | REJECTED
FINDINGS:
- [BLOCKER] <path>:<line> — <problem> — <failure scenario> — <fix>
- [WARNING] <path>:<line> — <what was seen> — <why it may be a problem> — case <1 | 2 | 3>: <impact> — <what the human can do>
FIXES:
- [FIX] <path>:<line> — <the small defect> — <the fix>
```

REJECTED when a BLOCKER exists. APPROVED_WITH_WARNINGS when only warnings exist: the branch still merges. A warning has the content of `rules/security.md` "Warnings" (its case included), with its place; the merge shows it in the warnings board. The fixes change neither the verdict nor the board.
