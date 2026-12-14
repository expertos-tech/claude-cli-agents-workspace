# One /merge takes every work of the session at once

**Session:** rq-isso-aqui | rq-merge-all

This prompt is a development environment; our only concern is the security of the data.

**Target:** both (the product's `/merge` and gate, and the maintenance's `/caw-merge` as a layer over them).
**Maintenance-specific rules:** `/caw-merge` behaves exactly as `/merge`, the works of one repository entering in
sequence (each brings the destination the previous one moved, and its phase 1 runs again); the one difference, by
the owner's later answer (BR-21): the root's `developer` is pushed once, at the end, for every work that entered,
where the product pushes each repository's destination in its own phase 2.

## Requested

The owner, in their words (translated from Portuguese): "This is a real problem in the product: whatever a request
changed, whichever it is (here, the normalization), the merge has to do everything at once when it is called, both
here and in the product."

What happened (the log the owner gave, with invented names): a normalization of a group of three repositories
(`acme-back`, `acme-front`, `acme-landing`) opened one work per repository, each on
`feat/ai-workspace-migration`, each with its own request. The session then offered "type /merge three times, one
per repo". The owner typed `/merge` once and, asked which clone enters, answered: "take all of them, one subagent per
clone; at the end of the merge, all must enter developer at once". The session ran steps 1 to 4 (phase 1) in the
three clones, one reviewer per repository in parallel, applied a review FIX in the three, ran phase 1 again (green),
then ran phase 2 in sequence: the gate merged the first and refused the second, "the last /merge took in the work
<first>; <second> is another work and needs a new /merge from the person"
(`workspace/scripts/aiwp-gate.sh`, `require_merge_order`). The closing board asked the owner to type `/merge` twice
more, for works already gated and reviewed.

Today: one typed `/merge` covers the clones of one work only (`workspace/rules/git.md` "Gate",
`workspace/rules/skills/merge/SKILL.md` "Which work": several clones ahead → ask which), and `/caw-merge` takes "the
clone of this session".

Wanted: one `/merge` (and one `/caw-merge`) takes in every work this session has ready, all of them, under that one
order: no question of which clone, no further `/merge` for the others.

Owner's answers (2026-12-13), translated from Portuguese:

1. On a work that fails while the others are green, the owner widened the scope: "First, normalize has to accept
   several projects; subagents, up to 3, run in parallel; when all the normalizations reach the end, a single
   `/merge` at the end takes up all the branches, each subagent taking care of its own; what went right goes up,
   problems that can be fixed are fixed, problems that cannot be fixed are asked to the human."
2. On the maintenance's push: "just make sure `/(caw-)merge` has this behavior of sending everything together."

## 1. Objective

One `/merge` the person types takes in, in one operation, every work the session has ready when it is typed: the
clones of every work it owns with commits ahead of their base, whatever request each one ran. One subagent per work
(at most 3 at a time) brings its work to green and fixes what it can; what went right enters, and what only the person
can decide becomes a question, never a work left out in silence. The gate merges only what that order covered, each
clone once, and the order never stays open for work that was not ready when it was typed. `/normalize-projects` takes
several projects in one run, in parallel subagents, and ends with that one `/merge`. The maintenance's `/caw-merge`
does the same by reference to the product, and pushes `developer` once, at the end.

## 3. Business rules

### The order and the gate

- BR-1: What one order covers. When the person types a plain `/merge`, the `UserPromptSubmit` hook
  (`scripts/session-title.py`) records, in the same single write as its `order<TAB><UTC time>` line, one
  `cover<TAB><work>/<clone><TAB><HEAD sha>` line per clone that is ready at that moment: owned by this session
  (`aiwp.session`, set by `aiwp-cmds.sh open`) and with at least one commit ahead of its recorded base (the local
  `origin/<aiwp.base>` ref: no fetch, no network). The order line keeps its format, so the gate still reads a
  parameter, an expiry and a malformed time as today.
- BR-2: The listing of a session's ready clones is one small reusable part of the product (a script of
  `scripts/`, with its tests), taking the root, the session id and the configuration namespace of the clones as
  inputs, never inferring them. The hook, the "Which work" of `/merge` and the maintenance call it; none repeats it.
- BR-3: The hook never blocks a prompt: the listing runs only for a prompt that is a plain `/merge`, under the lock
  the hook already takes; a listing that fails or finds nothing writes the order line alone.
- BR-4: The gate's phase 2 (`require_merge_order` in `scripts/aiwp-gate.sh`) accepts a clone only when it is among
  the `cover` lines of the session's last order and not merged under that order yet, the order unexpired, plain, and
  not ended (BR-6). A clone outside that set (another session's, a work opened or taken over after the order, a clone
  that had no commit ahead when the order was typed) is refused before anything moves, with a message that names it
  as not covered by the last `/merge` and asks for a new `/merge` from the person. The resumption of the same merge
  (BR-28 of git-flow: the destination already at that sha) still runs under the same order.
- BR-5: An order with no `cover` line (recorded by an older hook, or by a listing that failed) keeps today's rule: it
  binds to the first work it merges, each of its clones once. No existing refusal is weakened.
- BR-6: The end of the operation spends the order: right before its closing board, `/merge` appends an `ended` line
  to the session's order file through the gate (a command of `scripts/aiwp-cmds.sh gate` that can only restrict).
  After it, no clone enters under that order; a work that did not enter (BR-11) needs a new `/merge` from the person.
  An order never ended this way still expires after `MERGE_ORDER_TTL`, as today. While a question of BR-11 waits for
  the person, the operation has not ended, so the order stays open for the covered works only.

### The merge of several works

- BR-7: "Which work" of `/merge`: the ready clones of BR-1 (the part of BR-2), all of them, listed in the first reply
  in the order they will enter; none: nothing to merge, stop. The question "several clones ahead → ask which" is
  removed. A `fix-qa/`, `fix-main/` or way-down clone among them is still never merged here: named, with `/bugfix`.
  One work alone runs as today, with no subagent of BR-8.
- BR-8: One subagent per work, at most 3 running at a time, the rest queued and started as one ends. Each runs steps
  1 to 5 of its own work (the destination brought in, the changelog, the test command, phase 1, the qa and the
  review), in its own clones only, its brief naming only its work, its request and its clones; it is the developer of
  its work (`rules/review.md` "Two roles") and fixes in its own clones what it can fix itself: a failing check, a
  BLOCKER or a FIX of its review, then phase 1 again and, for a BLOCKER, the return review. The qa and the reviewer of
  a work get the brief of step 5 with that work only, never the subagent's conclusions; no brief carries another
  work's request or range. Each subagent is recorded in the execution record of its clone
  (`rules/operation-end.md` "The footer").
- BR-9: A subagent never asks the person and never runs phase 2. It returns, for its work: green with the sha phase 1
  printed and the review's verdict; or the problem it cannot fix itself; and the warnings of its phase 1 and review.
- BR-10: One warnings board for the whole operation, numbered across the works, each warning naming its work. A work
  enters only once every warning of its own is decided; another work's undecided warning never holds it. A warning
  new in a later phase 1 brings the board back with only the new ones.
- BR-11: A problem a subagent cannot fix itself (it needs a decision of the person: a BLOCKER disputed with evidence,
  a conflict that changes a business rule, a failure two rounds did not fix, the circuit breaker of
  `rules/quality.md` "Test levels") becomes a question to the person in the decision format, one per problem, naming
  its work, with the options (the fix the person chooses, back to that work's subagent; leave the work out of this
  `/merge`, its clone and request kept; or hold the other works too). The merge waits for the answer for that work
  only: the green works enter meanwhile, unless the person answers to hold them. A work is never left out without the
  person's answer, and a work whose question is unanswered when the person ends the operation is named in `Pending:`
  with its question.
- BR-12: Phase 2 runs one clone at a time, by the main session, never by a subagent: the gate itself tells no
  subagent from its session (it reads only `CLAUDE_CODE_SESSION_ID` and the order file), so the rule is the skill's,
  for three reasons in the code: `record_merge` appends to the one order file of the session; the `merged` commits of
  BR-13 are one checkout of `custom/` that takes one write at a time; and phase 2 of works of the same repository must
  follow each other. A work enters only when every one of its clones is green. Works of the same repository (the
  custom layer included) enter in sequence: after the first one's phase 2, the next work's subagent brings in the
  destination the first moved (step 1 again, its changelog conflict resolved by keeping both entries) and runs phase
  1 again, and only then the main session runs its phase 2 with the new sha. Its review stands when step 1 changed
  nothing of its own difference; a conflict resolved in it gets the return review on that resolution only.
- BR-13: The requests: `aiwp-cmds.sh merged <work>/<clone>` once per clone merged, by the main session right after
  its phase 2, one at a time; each request gets its own Execution block. A work that did not enter moves no request.
- BR-14: One end of the operation (`rules/operation-end.md`): one footer of the execution record, its selection a
  `--work .work/clones/<work>` for every work the order covered (the option repeats), run before any `close`; then
  `bash scripts/aiwp-cmds.sh close <work>` for each work that entered; one session rename, the first that applies of:
  the request this session ran (`closed` alone), the session's own `plan-`/`new-rq-` life, the first request merged;
  one closing board.
- BR-15: The closing board of several works: the title `MERGED: <request>, <request>... → <destination>` (several
  destinations: each after its requests; no `(<sha>)` in the title, as "Several repositories" says), `Done:` one item
  per clone (repository, branch, sha), `Review:` one verdict per work, `Decisions:` the person's answers of BR-11,
  `Requests:` each move, `Pending:` each work that did not enter, with the person's decision or its open question.
  One work: the board stays as today.

### Several projects in one normalization

- BR-16: `/normalize-projects <project>...` (a group of repositories, or several names) normalizes them in one run,
  each project in its own work (`<date>-normalize-<name>`, as today) and its own subagent, at most 3 at a time, the
  rest queued. A subagent never asks the person and never pushes outside its own clone; what needs the person or a
  push of `projects/` or `custom/` is the main session's.
- BR-17: Every approval the skill requires today stays, per project, never one answer for all unless the person gives
  it so: stage 1 step 6 (each plan line approved, edited or dropped; the documentation language; the choice for files
  a team still uses), stage 2 step 1 (switching the checkout, `developer --create`, a local branch with commits the
  remote lacks), step 2 (the checkpoint tags and their commits), step 3 (where `qa` lands), step 6 (the test with the
  person, or stop, or untested), and every push named and asked ("Never"). They are gathered in rounds, each one
  reply with one block per project:
  1. The subagents run stage 1 steps 1 to 4 of each project (the four analysts of each, as today) and return the
     findings; the main session writes and commits each plan in `custom/` by path, one at a time, and shows the
     approval round of step 6 for every project. A project refused ends there with nothing changed; the others go on.
  2. The main session shows, for every approved project, what stage 2 steps 1 to 3 would do (the base, the tags with
     their commits, where `qa` lands) and asks once per item; then runs them, one project at a time.
  3. The subagents run steps 4 and 5 (the branch and the approved lines; the commits of `custom/` of step 5.1 made by
     the main session by path, one at a time) and the part of step 6 they can run, returning how to run the branch and
     the evidence; the main session shows the test round of step 6 for every project.
  4. The subagents run steps 7 and 8 (report, marker).
- BR-18: Its end, once every project reached step 8 or stopped: one offer of `/merge` for all of them (step 9), which
  takes every normalization clone of the session (BR-7), each with its plan as its request and its own test command
  or `--untested`. Steps 10 and 11 run after that `/merge`, for each project it merged. The summary and the alerts
  stay per project, in one reply.

### Texts and the maintenance

- BR-19: Every text that tells the person to type `/merge` once per repository, per clone or per work, or that
  normalizes one project at a time, says what BR-7 and BR-16 say, in the same change: `rules/git.md` "Gate" (and its
  "Waves" wording of one work), `rules/skills/merge/SKILL.md` "Which work" and "The merge",
  `rules/skills/normalize-projects/SKILL.md` ("Arguments", "each one in turn", step 9, the summary),
  `rules/skills/changelog-update/SKILL.md` ("one clone per `/merge`"), `rules/operation-end.md` "The closing board",
  the gate's and the hook's `--help` and docstrings, `scripts/README.md`, `docs/usage.md` and any other match of the
  old rule. No rule, skill or doc is left saying the opposite.
- BR-20: The maintenance by reference. `.claude/skills/caw-merge/SKILL.md` "Where the session is" takes every ready
  clone of this session through the product's part of BR-2, called with this repository's paths and its clones'
  namespace; `bash tests/caw-work.sh open` records the session as the clone's owner as the product's open does,
  through the product's code; the subagents, the questions, the board, the request moves and the end are the
  product's (BR-8 to BR-15), never repeated in the layer.
- BR-21: `/caw-merge` sends everything together: every work is the same repository, so they enter in sequence
  (BR-12), each brought into the root's `developer` by fast-forward, and `developer` is pushed once, at the end, the one
  prompt of the task. Each next work brings in the root's `developer` as the previous one left it (fetched into its
  clone and merged with an explicit message, never the default one, which names a local path) and runs phase 1
  against it, so the last work's sha holds every work that entered and phase 1 judged it: the push gate of the layer
  (the validations and the proofs passed on the commit pushed) holds. Each work is closed
  (`bash tests/caw-work.sh close`) only after that push. A refused push leaves the root ahead of `origin/developer`:
  the closing board's `Pending:` says so, and the same `/caw-merge` pushes it.
- BR-22: Unchanged: `/merge` takes no parameter; never merge with a failing check or an open BLOCKER; one operation
  at a time per repository (the lock); the order is recorded only by the hook, so the model cannot give it; outside
  Claude Code no order is needed; in the product each repository's destination is pushed by its own phase 2.

## 4. Acceptance criteria

- AC-1: Given a session owning three clones of three works, each with a commit ahead of its base, when the person
  types `/merge`, then the order file holds one `order` line followed by three `cover` lines with each clone and its
  HEAD, written in one append, and each `gate --merge` of the three passes in turn, each destination at its sha.
- AC-2: Given that order, when phase 2 runs on a clone of another session, on a work opened or taken over after the
  order, or on a clone that had no commit ahead when it was typed, then it is refused as not covered, naming the
  clone, and no destination moves.
- AC-3: Given a clone already merged under the order, when its phase 2 runs again, then it is refused as already
  merged, unless it is the resumption of that same merge (the destination at that sha), which goes on.
- AC-4: Given an order with its `ended` line, when phase 2 runs on a covered clone not merged yet, then it is refused
  and asks for a new `/merge`.
- AC-5: Given an order file with no `cover` line, when phase 2 runs, then today's rule holds (first work binds, each
  clone once); the existing scenarios of `test-aiwp-gate.sh` and `test_session_title.py` on the order, the parameter,
  the expiry and the terminal pass unchanged.
- AC-6: Given a prompt that is not a plain `/merge`, then the hook lists nothing; given a listing that fails, then the
  plain order line is still recorded and the prompt is not blocked.
- AC-7: Given two covered works of the same repository, when the first enters, then the second's phase 2 with its old
  sha is refused as "moved after phase 1", and after step 1 and phase 1 again it enters under the same order.
- AC-8: Given five ready works, when `/merge` runs, then it asks no question of which clone, lists the five, never
  has more than 3 work subagents running, each with one review of its own work, shows at most one warnings board,
  runs every phase 2 and every `merged` from the main session one at a time, one footer with a `--work` per work, one
  rename and one closing board of the form of BR-15.
- AC-9: Given three works where one subagent fixes a failing check of its work itself, then that work enters green
  with no question to the person.
- AC-10: Given three works where one keeps a failure after two rounds, then the person gets one question in the
  decision format naming that work, the two green works enter without waiting for the answer, and the third enters,
  stays out or holds the others only by the person's answer; an unanswered question is named in `Pending:`.
- AC-11: Given `/normalize-projects acme-back acme-front acme-landing billing-api`, then at most 3 project subagents
  run at a time, each project gets its own plan approval, language, base, tags, `qa` and test answer, a refused
  project changes nothing while the others go on, no subagent asks or pushes outside its clone, and the run ends with
  one offer of `/merge` that takes every normalization clone.
- AC-12: Given the product after the change, when the texts of BR-19 are searched for "one clone per `/merge`",
  "another work ... new `/merge`", a per-repository `/merge` or "each one in turn", then only the fallback of BR-5
  describes one work.
- AC-13: Given the product's part of BR-2 and the same clones and session, when it runs with the product's paths and
  with the maintenance's, then both return the same set; `tests/caw-work.sh open` in a session records its owner, and
  the layer `caw-merge` holds no copy of the product's steps (the layers check passes).
- AC-14: Given two ready works of this repository, when `/caw-merge` runs, then the second's phase 1 judges a sha that
  holds the first, the root's `developer` reaches that sha by fast-forward, `git push origin developer` runs once
  (one prompt), and both works are closed only after it.

## 7. Out of scope

- A `/merge` with a parameter or a list of works: it still takes none.
- Clones of another session, or works that become ready after the order: a new `/merge`.
- An all-or-nothing merge across repositories, or one batched push of several repositories in the product: each
  repository's phase 2 pushes its own destination.
- Parallel phase 2 in one repository, a phase 2 run by a subagent, or any weakening of the lock.
- The orders of `/promote` and `/bugfix`, and their files.
- A merge order check for `/caw-merge` at the root: its protection stays the owner's prompt on the push of
  `developer`.
- A POC of `custom/pocs/` in a multi-project normalization changes nothing of its own stage 2 (no branch, gate or
  `/merge`).

## 11. Steps and effort

### step1: The order covers the session's ready works

Why: the gate is where the protection lives; it must know what the order covered before any skill relies on it.
Covers: BR-1 to BR-6, BR-22; AC-1 to AC-7. The listing part with its tests, the hook's `cover` lines, the gate's
check and its `ended` command, their `--help`, the tests of the product first (`test-aiwp-gate.sh`,
`test_session_title.py`, the listing's own). Proofs: `product-gate` (area `product-scripts`), `caw-session-name`
(area `hook-session-name`) and `test-install` (area `installer`, since the hook changes), the last one run once in
the owner's terminal at the end of the request.

### step2: One `/merge` takes every work, and the maintenance sends everything together

Why: the procedure must match the gate in the same change, and the maintenance follows it by reference. Covers:
BR-7 to BR-15, BR-19 (its texts of the merge), BR-20, BR-21; AC-8 to AC-10, AC-12 (merge texts), AC-13, AC-14. The
skill `/merge` (subagents, questions, board, phase 2 from the main session), `rules/git.md`,
`rules/operation-end.md`, `changelog-update`, `scripts/README.md`, `docs/usage.md`; then the maintenance: the owner at
`tests/caw-work.sh open` through the product's code, the layer `caw-merge` by reference with its one push, and the
scenarios of AC-13. Proofs: `caw-work` (area `work-clones`), `caw-layers` when the layers check changes; the texts by
the validations at `/caw-merge`.

### step3: `/normalize-projects` takes several projects and ends with one `/merge`

Why: a skill of its own with the person's approvals to keep, and it relies on step 2's `/merge`. Covers: BR-16 to
BR-18, BR-19 (its texts); AC-11, AC-12 (its texts). The skill's "Arguments", the rounds of approvals, the subagents
and their cap, step 9 and the summary; `docs/usage.md` where it describes the normalization. Proofs: none of its own
(a skill and docs, no area of `tests/proofs.json`); the texts by the validations at `/caw-merge`, and a `qa` reading
AC-11 against the skill.

## Execution

Run by `/caw-request` as a loose request (no `start`), in the work `2026-12-13-merge-takes-every-work`, branch
`feat/merge-takes-every-work`; merged by `/caw-merge`.

### Done by step

- step1 (BR-1 to BR-6, BR-22): `86f56a1c` the listing `workspace/scripts/session-clones.py`, the hook's `cover`
  lines, the gate's check of a covered clone and `gate --end-order`, with their scenarios; `e7092f36` and `8047fbdf`
  the listing's tests skip with no git and cover every path without it (the product's coverage container has no git).
- step2 (BR-7 to BR-15, BR-19 to BR-21): `01a28303` the `/merge` skill ("Which work" and "Several works"),
  `rules/git.md`, `rules/operation-end.md`, `rules/models.md`, `changelog-update`, `docs/usage.md`, `README.md`;
  `942f2760` `tests/caw-work.sh open` records `caw.session`; `83913fa1` the layer `caw-merge` takes every ready clone
  and pushes `developer` once; `fb1b298b` the owner scenario starts with no inherited session id.
- step3 (BR-16 to BR-19): `2fc9f8da` `/normalize-projects` takes several projects, at most 3 subagents, approvals per
  project in four rounds, one `/merge` at the end; `rules/models.md` names its project subagents as an exception.
- Merge: `4e6284df` brings in `origin/developer` (conflicts of `tests/caw-work.sh`, `workspace/scripts/README.md`
  and `check-workspace.sh` resolved keeping both sides: the owner and the migration records); `8c76da2a` the
  changelogs; `af245f0b` the tests the merge's qa found missing; `0304b6a8` brings in `origin/developer` again (the
  requests in steps: conflicts of the layer `caw-merge`, both changelogs, `workspace/docs/usage.md`,
  `workspace/rules/git.md`, `workspace/scripts/README.md` and `check-workspace.sh` resolved keeping both sides); then
  the review's FIX, a blank line the resolution dropped in `workspace/CHANGELOG.md`.

### Decisions taken while running

- The owner (this conversation): target `both`; no rule of the maintenance of its own, but for the one push of
  `developer` at the end (BR-21); a work a subagent cannot fix becomes a question, the green ones enter (BR-11);
  `/normalize-projects` with several projects (BR-16 to BR-18).
- The sha of a `cover` line is a record only: the gate merges the sha phase 1 passed (AC-7).
- The resumption of a merge already made still runs after `gate --end-order`: it brings nothing new.
- A clone with no `origin/<base>` ref is not ready, so not covered.
- `tests/caw-work.sh` mirrors the product's `own_clone` (one `git config` with the same validation): `aiwp-cmds.sh`
  is no library the maintenance can source.

### Deviations

- None from the business rules.

### Acceptance criteria

- AC-1 to AC-7: proven by the gate's scenarios of the order (below) and the hook's `MergeOrderTests`; BR-4's "last
  order" by `test_a_clone_covered_only_by_an_earlier_order_is_refused`, which fails 6 checks under a gate weakened to
  "covered under any order" (run on a scratch copy).
- AC-8 to AC-12: proven by the text of the skills, read at the review; AC-12 by a search of the product's texts
  (only the gate's fallback for an order with no `cover` line describes one work).
- AC-13: proven by `test_open_records_the_session_as_owner`, `test_session_clones_lists_the_opened_clone` and the
  owner check after `open --resume` in `test_open_resume`.
- AC-14: proven by the text of the layer `caw-merge`; no run of `/caw-merge` with two works yet.

### Checks

- Tests named by `bash workspace/scripts/execute-before-commit.sh <clone> feat/merge-takes-every-work
  origin/developer`, all passed at level 3 on `8c76da2a` (execution record): the 14 order scenarios of
  `test-aiwp-gate.sh` (`--only`, the 6 new, `test_usage` and the 7 that call the order); `test_session_clones.py`;
  `test_session_title.py`; the two new scenarios of `test-caw-work.sh`; `test-caw-session-name.py`.
- During the stages (execution record): `product-gate` (`bash tests/check.sh --part product ...`) passed on
  `8047fbd`; `test-caw-work.sh` whole passed on `fb1b298` (94); `test-caw-session-name.py` passed.
- The test installation (`bash tests/test-install.sh`), run by the owner in a terminal in the clone on `fb1b298`
  plus nothing uncommitted: `result: PASS` (not in the execution record: run outside it).
- After the second merge of `developer`, on `0304b6a8`, at level 3: the 16 order scenarios of `test-aiwp-gate.sh`
  (`--only`, with `test_a_clone_covered_only_by_an_earlier_order_is_refused` and
  `test_an_order_with_cover_lines_expires`) and `test_open_records_the_session_as_owner`,
  `test_session_clones_lists_the_opened_clone`, `test_open_resume` of `test-caw-work.sh`: all passed.
- Phase 1 on `3896f2f4` (`bash tests/check.sh --merge --base origin/developer --i18n-pending`): every validation
  passed, `caw-work` and `product-gate` ran inside it and passed; the installer proof failed in the session only
  because the session's git facade refuses the tag `v0.1.0` the test installation makes: it is the owner's, in a
  terminal. The last phase 1 and the owner's recorded test installation: in the closing board.
- The qa (`qa`, effort high, on `3896f2f4`): every rule protected, one BLOCKER (no test of BR-4's "last order"),
  one WARNING (the expiry of an order with cover lines untested) and one FIX (the owner after `open --resume`), all
  fixed in `af245f0b`.
- The review (`reviewer`, effort medium, on `0304b6a8`): APPROVED, no BLOCKER, no WARNING; one FIX applied (the blank
  line). Its note: `own_clone` of `tests/caw-work.sh` mirrors the product's `own_clone` of `aiwp-cmds.sh` (three
  lines; `aiwp-cmds.sh` cannot be sourced), a drift risk the owner may move into a shared product library.

### Warnings

- None in the stages.

### Left

- The pt-BR and es translations of `workspace/README.md` and `workspace/docs/usage.md`, reported as pending.
