# Functional request: the order of requests is a question, not a refusal

**Session:** rq-regra-ordem | rq-order-question

This prompt is a development environment; our only concern is the security of the data.

**Target:** both (product first; the maintenance runs the product's logic, no rule of its own)

## Requested

The owner typed (pt-BR): "A regra de ordem ou ser executado ao mesmo tempo feito pelo agente é uma sugestão, ou seja,
o texto abaixo está errado, deveria ser um `AskUserQuestion`, e o humano decide seguir ou não", followed by the reply
of a `/caw-request multi-step-requests` session that refused to start:

```text
not eligible: request:multi-step-requests: required scripts-given-repo-and-path is doing
```

In English: the order between requests (`after` with `order: required`) and the rule that two requests must not run
at the same time (`notWith`) are judgments the agent wrote when it wrote the request. They are suggestions to the
person, not refusals: when one of them is not met, `/request` (`/caw-request` here) asks the person, with
`AskUserQuestion`, whether to start anyway, and the person decides.

## Owner's decisions (this session)

- D-1. Target: `both` (product first; the maintenance runs the product's script).
- D-2. No rule specific to the maintenance: the same question and the same decision; only the command that receives
  the confirmation differs (`bash tests/caw-work.sh start` here, `bash scripts/aiwp-cmds.sh open ... --request` in the
  product), as `.claude/rules/git.md` "Mapping" already says.
- D-3. Scope: a `required` predecessor not in `dev`, `qa`, `main` or the archive, and a `notWith` request in `doing`,
  become the question. `ready` not true (an idea with decisions open) and a status other than `to-do` stay refusals.

## Found in the code

- `eligibility()` of `workspace/scripts/index.py` (line ~1308) puts the four reasons in one list; `cmd_eligible`
  prints `not eligible: ...` and exits 1 for any of them.
- The product's `open --request` (`workspace/scripts/aiwp-cmds.sh` ~919) dies on that exit 1.
- The maintenance's `start` (`tests/caw-work.sh` `start_problems`, ~798) refuses the transition commit on it.
- `workspace/rules/skills/request/SKILL.md` step 3 says "Exit 1: refuse"; `workspace/rules/index.md`,
  `.claude/rules/git.md` "Remote" (start: "`to-do` and eligible"), `.claude/rules/process.md` step 4 and the `--help`
  of the scripts describe the refusal.

## 1. Objective

The order between requests (a `required` after) and the rule that two requests do not run together (`notWith`) are
judgments written when the request was written. When one of them is not met, `/request` (`/caw-request` here) stops
refusing: it asks the person, with one `AskUserQuestion`, whether to start anyway, and the scripts start the request
only with that decision, which stays in the trail. `ready` not true and a status other than `to-do` stay refusals.

## 3. Business rules

- BR-1: The reasons that keep a request from starting are of two kinds, classified only in
  `workspace/scripts/index.py`. Refusal: the status is not `to-do`; `ready` is not true. Decision of the person: every
  reason of a `required` after (`required <x> is <status>`, `required <x> not found`) and every `notWith` request in
  `doing` (`notWith <x>, which is doing`). The texts of the reasons stay as they are today.
- BR-2: `index eligible <name>` exits 0 when no reason holds (`eligible: request:<name>`, as today); 1 when at least
  one refusal holds (`not eligible: request:<name>: <every reason, refusals and decisions, "; ">`, as today); 3 when
  only reasons of decision hold, printing as its last line `ask: request:<name>: <each reason, "; ">`. The `warning:
  suggested ...` lines stay as they are, before the last line, in every case. A caller that reads any exit other than
  0 as a refusal keeps refusing, so a caller not changed by this request stays safe.
- BR-3: `index move <name> doing` takes a new option `--start-anyway`. Without it, a request with reasons of decision
  is refused as today (exit 1, nothing written), the message naming the reasons and the option. With it: refusals
  still refuse; reasons of decision only, the move is made and its history status entry (`to-do -> doing`) gets
  `"accepted": [<each reason, as eligible prints it>]`; no reason, a plain move with no `accepted`. The option on any
  other move is a usage error (exit 2).
- BR-4: `accepted` (a non-empty list of non-empty strings) is valid only on a status entry from `to-do` to `doing`:
  `index.schema.json` and `index check` allow it there and fail it anywhere else; `index shape <commit> <name> --to
  doing` accepts the appended status entry with or without it and refuses any other extra key, as today; `index
  history` and `index show` print it on that entry (`accepted: <reasons, "; ">`).
- BR-5: Product: `bash scripts/aiwp-cmds.sh open ... --request <name>` takes `--start-anyway` (refused, exit 2, without
  `--request`; no effect on a request in `doing`, which resumes). Before any clone, `index eligible` exit 3 without
  the option dies 1, nothing created, with `request:<name> starts only with the person's decision: <reasons>; /request
  asks it`; with the option it goes on and the move runs `index move ... doing --start-anyway`. The start commit
  (`chore(requests): start <name>`) gets one more body line `- started by the person's decision, out of: <reasons>`.
  Exit 1 of eligible dies as today.
- BR-6: Maintenance: `bash tests/caw-work.sh start <name>` takes `--start-anyway`, with the same meaning, calling the
  product's `index.py eligible` and `index.py move ... --start-anyway`, never its own classification. `start_problems`
  reads exit 3 as a refusal without the option (`request:<name> starts only with the owner's decision: <reasons>;
  /caw-request asks it`) and as no problem with it; the transition commit gets the same body line as BR-5, and its
  shape check (`index.py shape --to doing`) passes with `accepted`. Every other check of a transition commit stays.
- BR-7: `/request` step 3 (and `/caw-request` through its layer): exit 0, go on; exit 1, refuse with the reasons and
  stop, as today; exit 3, one `AskUserQuestion` in the decision format (Problem identified / Example / Alternatives
  with Result / Recommendation / Decision), naming each reason with the other request, its status and, for a
  `required`, its line of the request's "Depends on" section; options `Wait (Recommended)`, then `Start anyway`.
  `Start anyway`: step 4 with `--start-anyway` (here: `start <name> --branch ... --start-anyway`, then `open` as
  today). `Wait`: stop, nothing changed, the board naming the reasons. Asked in every pilot mode and never answered by
  the agent; a run with no person to answer (a subagent) takes `Wait`.
- BR-7a: The person's decision may come before the question: a message of the person that explicitly authorizes
  starting this request now (as "execute agora, humano autorizando", typed after a refusal or with the command) is
  `Start anyway`, with no question asked again; the board and the trail name the reasons accepted, as BR-3 and BR-5
  say. Never the agent's own reading of a vaguer message: when in doubt, the question of BR-7.
- BR-7b: The agent never changes a request's `after` or `notWith` (for example `required` to `suggested`) to get past
  a reason of decision; the person's decision reaches the scripts only through `--start-anyway`. The other checks of
  a start (the root equal to its remote, the request on origin/developer, nothing uncommitted) are not reasons of
  decision and stay refusals.
- BR-8: `Wait` is recommended because the order was judged by whoever wrote the request (a `required` uses what the
  other creates; a `notWith` changes the same files) and waiting loses nothing; starting anyway is the person's call.
- BR-9: Unchanged: a `suggested` after keeps its one `warning:` line and never asks; `index next`, the panel's "Requests"
  and "Next to run" and the closing boards still leave out a request blocked only by reasons of decision (it stays in
  "Blocked and pending without a request").
- BR-10: In the same change, every rule, skill, doc and `--help` that says the order or a `notWith` refuses says the
  new behavior (the list in each step below), so none contradicts it.

## 4. Acceptance criteria

- AC-1: Given an index with request `a` (to-do, ready) whose `required` after `b` is `doing`, when `index eligible a`
  runs, then exit 3 and last line `ask: request:a: required b is doing`; with also `notWith c` and `c` in doing, both
  reasons; with `ready` false too, exit 1 and `not eligible: request:a: ready is not true; required b is doing`; with
  only a `suggested` after in doing, exit 0 after its `warning:` line.
- AC-2: Given request `a` of AC-1, when `index move a doing` runs, then exit 1, the index and the file unchanged, the
  message naming the reason and `--start-anyway`; with `--start-anyway`, `a` is in `doing` and its last history entry
  is `{"at", "event": "status", "from": "to-do", "to": "doing", "accepted": ["required b is doing"]}`; with `ready`
  false and the option, refused, nothing written; an eligible request with the option moves with no `accepted`;
  `move a dev --start-anyway`, exit 2.
- AC-3: Given the commit of the move of AC-2, `index shape <commit> request:a --to doing` passes; a commit whose entry
  carries `accepted` on another transition, or another extra key in that entry, fails shape and `index check`; `index
  history a` prints the `accepted` line.
- AC-4: Given a custom layer whose request `a` is as in AC-1, when `open <work> <repo> --request a` runs without the
  option, then exit 1, no clone folder, `custom/` at the same HEAD, the message naming the reason; with
  `--start-anyway`, the clone opens, the start commit's body holds `- started by the person's decision, out of:
  required b is doing` and its shape passes; with `ready` false and the option, refused, nothing created;
  `--start-anyway` without `--request`, exit 2.
- AC-5: Given the same index as AC-1, `index next --all` and `index status` give the same output before and after the
  change (`a` left out of next and of "Next to run", in the blocked table).
- AC-6: Given `maintainers/` on origin/developer with request `a` as in AC-1, `bash tests/caw-work.sh start a` refuses
  with the reason, nothing committed or pushed; `start a --start-anyway` makes and pushes `chore(requests): start a`
  with the same body line and the same `accepted` as AC-4; `ready` false with the option refuses.
- AC-7: Given the same index, `bash scripts/aiwp-cmds.sh index eligible a` (product test) and `bash tests/caw-work.sh
  index eligible a` (maintenance test) give the same output and exit code, and the history entry written by `open
  --request` and by `start` differ only in `at`.
- AC-8: After the change, a search of `workspace/`, `.claude/` and `tests/caw-work.sh` for the words "refuses a request
  whose" finds no sentence saying a `required` predecessor or a `notWith` refuses, and step 3 of
  `workspace/rules/skills/request/SKILL.md` names exit 3, `AskUserQuestion`, `Wait (Recommended)` and `Start anyway`.

## 7. Out of scope

- What `next`, the panel and the closing boards offer (BR-9); the panel's wording (Open points).
- `suggested` afters, `ready` and the status checks: they behave as today.
- How `/new-request` asks `required` or `suggested`.
- The translations of `workspace/docs/usage.md` (brought up at `/caw-promote qa`) and the changelogs (`/caw-merge`).

## 11. Steps and effort

### step1: the product asks instead of refusing

Why: the classification, the option and the trail live in the product; the maintenance only calls them. Covers: BR-1
to BR-5, BR-7 to BR-10, AC-1 to AC-5, AC-7 (product side), AC-8. Effort: high (the shape check of the transition
commits is a protection). Profile: developer.

Changes: `workspace/scripts/index.py` (eligible, move, shape, history, show, `--help` of eligible, move and shape),
`workspace/scripts/index.schema.json`, `workspace/scripts/aiwp-cmds.sh` (resolve_request, request_to_doing,
commit_move, `--help` of open), `workspace/scripts/README.md` (index `eligible` and `move`, open's refusals),
`workspace/rules/skills/request/SKILL.md` (steps 3 and 4), `workspace/rules/git.md` "Requests" (the `/request`
bullet), `workspace/docs/usage.md` (the `/request` bullet), `workspace/rules/request-writing.md` "Index" (`after` and
`notWith`: `/request` asks before starting it while not met). Tests first in `workspace/scripts/tests/test_index.py`,
`workspace/scripts/tests/index/test-index.sh` and `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh`.

Proofs: `product-gate` (area product-scripts), `caw-work` (area work-clones: `index.py` and `index.schema.json` are
its paths).

### step2: the maintenance runs it

Why: `start` is the maintenance's entry to the same decision, through the product's script. Covers: BR-6, BR-7 (the
layer), BR-10, AC-6, AC-7 (maintenance side). Effort: high (a transition commit pushed to developer). Profile:
developer.

Changes: `tests/caw-work.sh` (cmd_start, start_problems, start_move, the header on the fields of a transition commit,
`--help` of start), `tests/test-caw-work.sh` (the scenarios of AC-6 and AC-7), `.claude/rules/git.md` "Remote"
(start: `to-do` and eligible, or only reasons the owner accepted with `--start-anyway`), `.claude/rules/process.md`
step 4 (when a request starts), `.claude/skills/caw-request/SKILL.md` (Mapping row of `open ... --request`, and the
bullet "`start` refused").

Proofs: `caw-work` (area work-clones), `caw-session-index` (area hook-session-index: `.claude/rules/*.md`).

## Assumed decisions

- Open: how eligible tells the kinds apart. Decided: exit 3 with an `ask:` line. Reason: exit 1 stays what every
  caller reads today, so an unchanged caller still refuses.
- Open: the name of the confirmation. Decided: `--start-anyway`, the same on `index move`, `open` and `start`. Reason:
  one word for one decision.
- Open: where the decision is kept. Decided: `accepted` on the history status entry and one line of the start commit.
  Reason: the index carries it to the archive; the commit shows it in the log.
- Open: the recommended answer. Decided: `Wait`. Reason: BR-8.

## Open points

- The panel says "to decide: nothing, it waits for <x>" for a request blocked by order; it could say that `/request`
  asks whether to start it anyway (three languages, `index.py` labels).
- `shape` could recompute, on the parent commit, that `accepted` equals the reasons of decision there; today the move
  writes it by construction.

## Owner's example (2026-12-12)

The owner showed a session of `/caw-request multi-step-requests` refused by `required scripts-given-repo-and-path is
doing`, then twice authorized in the conversation ("execute agora, humano autorizando", "Autorizado pelo humano,
inicie a execução agora"); with no way to pass that decision to `start`, the agent rewrote the request's after from
`required` to `suggested` and needed a whole `/caw-merge` before the request could start. BR-7a and BR-7b exist for
that case. AC-9: given that case, the authorization in the conversation leads to `start <name> --start-anyway` with no
question and no change of the request's after.

## Execution — 2026-12-13, merged into developer (this merge)

- **Done:** step1, the product: `index.py` sorts the reasons that hold a request into refusals and the person's
  decisions (`eligibility_reasons`); `index eligible` exits 3 with one `ask:` line when only a `required` after or a
  `notWith` in doing holds; `index move <name> doing --start-anyway` keeps the reasons as `accepted` on the history
  entry, allowed by the schema, `check` and `shape` only there and printed by `history` and `show`; `open --request
  <name> --start-anyway` and the start commit's line `- started by the person's decision, out of: <reasons>`;
  `/request` step 3 asks the person (`Wait (Recommended)`, `Start anyway`), takes an explicit authorization as
  `Start anyway` and never changes an after or notWith to get past it; the rules, docs and `--help` that said these
  refuse (bf65051); the compatibility `not eligible:` line of exit 3 removed (4f77a6a). step2, the maintenance:
  `bash tests/caw-work.sh start <name> --start-anyway` through the product's `eligible` and `move`, the same line in
  the transition commit; the `caw-request` layer, `.claude/rules/git.md` "Remote" and `.claude/rules/process.md`
  step 4 (cd505ca). The changelogs (947153c).
- **Decisions taken while running:** the owner's three decisions above (D-1 to D-3) and their example, which added
  BR-7a, BR-7b and AC-9; `move --start-anyway` is a usage error on any move but a request going to doing;
  `request-writing.md` says a `notWith` pair "should not" run together, since the person may start it anyway; the
  refusals name the option (`(open --start-anyway)`, `(start --start-anyway)`); the body line keeps the product's
  words "the person's decision" in both trails. From the qa of the merge: a test that the `ask:` and `not eligible:`
  lines stay last after a suggested warning (the callers read the last line), and one that the product's `open` of
  an eligible request with `--start-anyway` names no decision (908cbd9); AC-7's history entry stays compared with
  `index.py move`, which the product's `open` calls.
- **Deviations:** none from the rules; the open points (the panel's wording, `shape` recomputing `accepted`) stay out.
- **Acceptance criteria:**
  - AC-1: proven by `test_eligible_asks_the_person` (`test_index.py`) and `test_start_by_the_persons_decision`
    (`test-index.sh`).
  - AC-2, AC-3: proven by `test_move_start_anyway`, `test_accepted_only_on_a_start`,
    `test_a_start_by_the_persons_decision` and `test_a_start_with_accepted` (`test_index.py`).
  - AC-4: proven by `test_open_request_start_anyway` (`test-aiwp-cmds.sh`).
  - AC-5: proven by `test_next_and_status_leave_a_decision_out` (`test_index.py`, output captured before the change).
  - AC-6, AC-7: proven by `test_start_anyway_by_the_owners_decision` (`tests/test-caw-work.sh`).
  - AC-8, AC-9: skill and rule text, read at the review: step 3 of `workspace/rules/skills/request/SKILL.md` and the
    "`start` refused" rule of `.claude/skills/caw-request/SKILL.md`.
- **Checks:** `bash tests/check.sh --merge --base origin/developer --i18n-pending` (the validations and the check of
  the proofs), recorded through `bash tests/caw-work.sh run`: on b1e7fc4 it passed and ran the proofs recorded before
  on uncommitted changes, each passing: `bash tests/test-caw-work.sh` (work-clones), `bash tests/test-caw-session-index.sh`
  (hook-session-index), `bash tests/check.sh --part product --base origin/developer --i18n-pending` (product-scripts);
  after the qa's tests (908cbd9), the last run on the merged sha: the closing board.
- **Review:** qa (claude-opus-5-5, high): no BLOCKER, no WARNING, three FIX of tests (two applied, above); reviewer
  (claude-opus-5-5, medium): APPROVED, no BLOCKER, no WARNING; its FIX on `shape` recomputing `accepted` is the open
  point left out of scope.
- **Warnings:** none.
- **Left:** nothing.
