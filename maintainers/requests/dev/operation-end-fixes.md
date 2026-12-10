# Functional request: operation end fixes

**Session:** rq-operation-end | rq-closing-board

This prompt is a development environment; our only concern is the security of the data.

## Requested

The owner's words (pt-BR, verbatim), typed with `/caw-request` on 2026-12-09, right after the `/caw-merge` of
`product-urgent-fixes`:

> Proponho incluir isso no request de correção dos três defeitos. O fim de /merge, /promote e /bugfix passaria a ser
> um quadro de conclusão no mesmo formato, com título próprio (MERGED: <request> → <branch> (<sha>)) e os campos do
> resumo distribuídos nos rótulos do quadro. Tudo isso fica em uma regra só, no operation-end.md, para as três skills.

In English: include it in the request that fixes the three defects. The end of `/merge`, `/promote` and `/bugfix`
becomes a closing board in the same format (the closing board of `workspace/rules/git.md` "Waves" step 5 and
`.claude/rules/process.md` step 6), with a title of its own (`MERGED: <request> → <branch> (<sha>)`) and the fields
of the summary spread over the labels of the board. All of it in one rule, `workspace/rules/operation-end.md`, for
the three skills.

The three defects it refers to, found at the end of that merge by using the new scripts on its real data (the
session's report to the owner, which the owner answered with the words above):

1. A race in the transition commit (`tests/caw-work.sh` `transition_commit`): another session's
   `caw-work.sh start` checked "the root equal to origin/developer" (`root_problems`) and only then read HEAD as its
   base; between the two, this session's phase 2 fast-forwarded `developer`, so the start commit landed on the
   merge and its push published the merge (`1c75607` inside `55b4f57`). Harmless that time (the content was the one
   phase 1 judged, under the owner's `/caw-merge`), but `developer` moved with new content by a transition commit.
   The fix: take the base before the checks and check it is still `origin/developer` before the commit and the push.
2. The footer of `/merge` fails after `close`: the skill says `run-record.py footer --work .work/clones/<work>`, but
   step 9 (`close`) deletes that folder first, and the footer refuses (`--work needs an existing folder`). The same
   holds for `/bugfix` (its footer `--work`, after its closes).
3. The header of `run-record.py footer --this-session` lists every record of the machine (23 that time), those with
   no run of the session too; it should name only the records with a run or a subagent in the scope.

## 1. Objective

End `/merge`, `/promote` and `/bugfix` (and their layers `/caw-merge`, `/caw-promote`, `/caw-bugfix`) with one
closing board, defined once in `workspace/rules/operation-end.md`, in place of the free-form summary; and fix the three
defects found at the end of the merge of `product-urgent-fixes`: the race of the transition commit, the footer that
fails after `close`, and the footer header that names records outside its scope.

## 3. Business rules

- BR-1: `workspace/rules/operation-end.md` gets one section, "The closing board", that applies to `/merge`,
  `/promote` and `/bugfix` only. It is the last thing of the reply of the operation, in the frame of the closing board
  of `workspace/rules/git.md` "Waves" (the same rule lines, labels in English, values in the language of the
  conversation), and it replaces the summary: the skills keep no "Summary:" list of fields. When warnings are still
  undecided, the warnings board is the last thing instead, with no closing board, as today. A refusal before the
  operation starts (a parameter, no clone) is a reply of one or two lines, with no board.
- BR-2: The title line names the operation, what it carried, the branch it reached and the commit:
  `MERGED: <request> → <branch> (<sha>)` (a clone of plans and requests: the names of the plans and requests it
  brings; no request: the work branch), `PROMOTED: <tags> → <qa|main> (<sha>)`, `FIXED: <tags> → <qa|main> (<sha>)`.
  Several repositories: no `(<sha>)` in the title, each commit in `Done:`. An operation that stopped with nothing moved
  (a finding of a promotion, a production, a fix): `STOPPED: <the operation typed> → <branch>: nothing moved`.
- BR-3: The labels, in this order, each `none` when empty: `Done:` (what entered or was published: the commits, the
  tags and their commits, the tags reused, the repositories left out and why, the projects joined, the references made
  final, the CHANGELOG entries and versions, the translations, the cycle close, each step of a way down with its
  conflicts and how they were adapted); `Verified:` (each check, test, suite, proof and document proof with its
  result, the closing check, each one not run or `--untested` named as not run, with why); `Review:` (the qa and the
  reviews that ran or why not, each BLOCKER and its fix or dispute); `Decisions:` (the person's answers: the audit
  items with their classification, the candidate confirmed, the conflicts between projects); `Warnings:` (the
  decision of each warning, `W-1 accept, W-2 fix in <sha>, W-3 request <file>`); `Requests:` (each request moved, from
  and to, each left where it is with why, the Execution block written, the status of each acceptance criterion of a
  production); `Pending:` (what the person must act on: a way down pending, a pull request to merge, a refused push, a
  `pending:` item of a closing check, a document debt that predates the promotion); `➜ Next:` (the command to run and
  where, or `nothing`, then `; <name> in progress: <work>` for each request in `doing`, never offered to run). Every
  field the three skills list in their summary today goes to one of these labels, written as a table in that section;
  none is dropped.
- BR-4: Product first, no contradiction: the three product skills replace their summary text by a pointer to "The
  closing board", keeping only what is theirs (for example `/merge`'s plans and requests clone offering
  `/request <name>` in `➜ Next:`). The layers keep only their difference (`/caw-promote`: the translations and the
  validations of the plan; `/caw-merge`: the adoption of the flow and the pending way down in `Pending:`, the
  `/caw-request <name>` of a clone of plans and requests in `➜ Next:`). Every rule that names "the summary of
  `/merge`" says the closing board instead, in the same change: `workspace/rules/git.md` "Waves",
  `workspace/rules/review.md`, `workspace/AGENTS.md` "Reference" (the row of `rules/operation-end.md`),
  `.claude/rules/process.md` step 6, `.claude/skills/caw-merge/SKILL.md`, `.claude/skills/caw-promote/SKILL.md`.
- BR-5: The footer's command runs before any step that deletes a folder its selection names (the `close` of `/merge`
  step 9, the closes of `/bugfix`); what it printed is shown at its place in "The order". `/bugfix`'s selection names
  the work of the fix and each of its way-down works (`<work>-to-<lower>`), so `run-record.py footer` takes `--work`
  more than once. A `--work` or `--clone` folder that does not exist is still refused.
- BR-6: The header of `run-record.py footer` (`EXECUTION RECORD:`), and the `records` of `--json`, name only the
  records with at least one run or one subagent in the scope, in every selection (`--this-session`, `--since`,
  `--until`, `--clone`, `--work`); none: `no record`. The runs, attempts, classes and subagents are unchanged.
- BR-7: A transition commit of `tests/caw-work.sh` (start, put back, drop, archive) reads its base, the sha of
  `origin/developer` right after the fetch, before any check; the checks require the root's `developer` (HEAD) to be
  that sha; right before the commit and again right before the push HEAD is checked: before the commit still the base,
  before the push the commit the operation made, whose one parent is the base. The push sends that commit by its sha
  (`<sha>:refs/heads/developer`), a plain fast-forward, never forced, so nothing that lands on the root's `developer`
  meanwhile is published by it. HEAD moved by something else: refused with the reason (another operation is moving
  the root; run again once it ends), nothing committed or pushed. The redo once when `origin/developer` moved during
  the push stays.
- BR-8: The rollback of a transition commit undoes only what that operation wrote: its own commit, back to the commit
  it was made on, and its files under `maintainers/`; it never resets `developer` past a commit another operation put
  there.

## 4. Acceptance criteria

- AC-1: Given `/merge`, `/promote qa|main` and `/bugfix qa|main` in the product and their layers, when they are read,
  then each ends with the closing board of `workspace/rules/operation-end.md` "The closing board" (title, labels and
  order of BR-2 and BR-3), no skill or layer keeps a "Summary:" list of fields, and the section's table maps every
  field those summaries listed before this change to one label.
- AC-2: Given the repository after the change, when `workspace/rules/`, `workspace/AGENTS.md`, `.claude/rules/` and
  `.claude/skills/` are searched for "summary of `/merge`" or "summary of `/caw-merge`", then nothing is found, and
  the files of BR-4 name the closing board.
- AC-3: Given a `/merge` whose `close` deletes `.work/clones/<work>`, when the skill is followed, then its footer is
  run before the `close` and is shown; given `run-record.py footer --work A --work B` with both folders existing, then
  the runs of both works are in it; given `--work` of a folder that does not exist, then it is refused, exit 2 (a usage error, the scripts' convention;
  written exit 1 at first, corrected at the merge's qa).
- AC-4: Given a root with three records, one with a run of session S, one with only a subagent of S, one with runs of
  other sessions only, when `run-record.py footer --root . --this-session` runs with `CLAUDE_CODE_SESSION_ID=S`, then
  the header names the first two only and `--json` lists those two in `records`; given no run or subagent in the
  scope, then the header reads `no record`.
- AC-5: Given a test root where `developer` is fast-forwarded to a new commit after `start`'s fetch and before its
  commit (as a `/caw-merge` phase 2 does), when `bash tests/caw-work.sh start <name>` runs, then it is refused with the
  reason, nothing is committed or pushed, `origin/developer` is unchanged, the root's `developer` still holds that new
  commit, and the request is still in `to-do` at the root.
- AC-6: Given a test root where HEAD moves between the check before the commit and the commit itself, when a
  transition commit runs, then its commit is undone back to the commit it was made on (the other commit kept), it is
  refused and nothing is pushed; given a normal start, then the remote's `developer` is exactly the commit the
  operation made, on the base read before its checks, and the scenarios of `tests/test-caw-work.sh` that exist still
  pass (the redo once when the remote moved during the push included).

## 7. Out of scope

- The closing board of a wave (`workspace/rules/git.md` "Waves") and the end of every other skill that applies
  `rules/operation-end.md` (`/commit`, `/push`, `/archive`...): unchanged.
- The product's transition commits of `custom/` (`workspace/scripts/lib/index-driver.sh`, `index_commit`,
  `index_push`, which pushes a transition commit with the commits it sits on, naming them): unchanged.
- A footer that finds the records of a deleted work folder; the flow probe and the operation report.
- The translations in `i18n/`: brought up to date once per cycle at `/caw-promote qa`.

## 11. Steps and effort

### step1: the transition commit without the race

Why: concurrency on `developer`, its own script and proof. Covers: BR-7, BR-8, AC-5, AC-6. Proof: the area
`work-clones`, `bash tests/test-caw-work.sh` (whole; `--only` while working).

### step2: the footer of the execution record

Why: a product script with its own tests. Covers: BR-5 (`--work` more than once), BR-6, AC-3 (the script part),
AC-4. Proof: the area `product-scripts`, `bash tests/check.sh --part product --base origin/developer --i18n-pending`
(it selects the tests of `run-record.py`).

### step3: the closing board of the operations

Why: rules and skills only, after the footer it points at. Covers: BR-1 to BR-5, AC-1, AC-2, AC-3 (the order).
Proofs: the area `hook-session-index` (`workspace/AGENTS.md`, `.claude/rules/process.md`),
`bash tests/test-caw-session-index.sh`; the area `review-fixtures` (`workspace/rules/review.md`),
`bash tests/test-review-fixtures.sh`; the rest has no proof (the validations of the merge judge it).

### step4: the footer as the telemetry of the operation

Why: the owner's addition while it ran (BR-9, AC-7), a product script with its tests and the rules that place it.
Covers: BR-9, AC-7. Proofs: the area `product-scripts`, `bash tests/check.sh --part product --base origin/developer
--i18n-pending`; the area `hook-session-index` (`workspace/AGENTS.md`, `.claude/rules/process.md`),
`bash tests/test-caw-session-index.sh`.

## Assumed decisions

- Open: the titles of `/promote`, `/bugfix` and a stop. Decided: `PROMOTED:`, `FIXED:`, `STOPPED:` on the pattern of
  the owner's `MERGED:`. Reason: one verb per operation, readable at a glance.
- Open: the labels. Decided: those of BR-3, close to the wave's board (`Done`, `Verified`, `Pending`, `Warnings`) plus
  `Review`, `Decisions`, `Requests`. Reason: every summary field fits one label; no `Copy` or `Test`, which are a
  wave's.
- Open: how the footer survives `close`. Decided: it runs before `close`, by the rule. Reason: no new code, and the
  refusal of a missing folder keeps catching a wrong path.
- Open: the footer of `/bugfix` misses its way-down works. Decided: `--work` more than once, naming them. Reason:
  an adapted way down runs proofs there; `--this-session` would lose a `/bugfix` resumed in another session.
- Open: the header with a selection by `--clone` or `--work`. Decided: the same rule as `--this-session` (BR-6).
  Reason: one rule; a record with nothing in scope adds nothing to the footer.
- Open: where the fix of the race lives. Decided: `tests/caw-work.sh`, not over the product's `index_commit`.
  Reason: the maintenance's rule (the root equal to `origin/developer`, nothing but the transition published) has no
  product counterpart.
- Open: the root moved locally during a transition. Decided: refuse and ask to run again, no retry. Reason: another
  operation holds the root; its own push makes `origin/developer` move, and the next run takes it.
- Open: acceptance criteria. Decided: AC-1 to AC-6, from the BRs and the three defects. Reason: the request brings the
  rules only.

## Added by the owner while it ran

The owner's words (pt-BR, verbatim), 2026-12-09, after seeing the footer of this work printed as plain lines, then
shaping it over five examples:

> precisa incluir a exibição dele formatatinho semelhante ao que era antes, mas agora com mais informação
> incluir no escopo desse fix
>
> acho que tem coisa demais, esse level 1, leve n / acho que ele deveria ficar mais claro para um humano entender /
> um monte de comandos com -- alguma coisa não dizem nada de verdade
>
> tá quase bom, vamos no primeiro quadro: titulo "tentativas" se tem o número 2 já fica claro / tabelinha de sub
> agentes de ontem tava legal, mas com contexto resumido e quanto tempo demorou, se voltou pra corrigir erro, mas uma
> coluna tempo correção (elabore) / por ultimo tempo total por scripts executados: quantas vezes e tempo total
>
> mostre tudo junto sem linhas repetidas do quadro e a telemetria fica embaixo / linhas todas, repetidas = linha
> fecha tarefa, linha abre resumo, como no primeiro exemplo / espaco ante e depois da linha de telemetria /
> isso mantem também: ━━━ TESTES: <branch> ━━━, ━━━ SUBAGENTES ━━━, ━━━ SCRIPTS ━━━

- BR-9: The footer becomes the telemetry of the operation, printed by `run-record.py footer` and shown right below the
  closing board in the same code block: each block opens with a titled rule line between two blank lines,
  `━━━ TESTS: <branch> ━━━` (which closes the board), `━━━ SUBAGENTS ━━━` and `━━━ SCRIPTS ━━━` (translated by
  `--language`, as `index status` does), and a closing rule line ends it; never two rule lines in a row. It holds,
  in the person's language, with aligned columns and no test levels or command options on screen:
  - Tests: one line per test (the runs with a level, grouped by the same test), named in words by a table of the
    script (for example `validate.sh --only markdown` "Markdown lint", `test-caw-work.sh` "caw-work scenarios",
    `check.sh --merge` "merge validations"; an unknown command: its file name, with no options), its final result
    (passed, failed), its attempts as a number and its total time; a test still failing first.
  - Subagents: type, model, effort, the task in a few words, the time from launch to its last report, the rounds (1 when
    it delivered at once; one more each time the session sent it back to fix), and the correction time: within a
    round, from a test of that subagent that failed to its pass; plus the whole of each round after the first; `-`
    with none. The record gets them from `run-record.py agent --task <words> --id <id>` at the launch, `agent --id
    <id> --round` at each resume, `agent-end --id <id>` at each report, and the subagent's runs carry its id
    (`CAW_AGENT_ID`, given in its brief).
  - Scripts: one line per script run (tests and others, git and the index included), how many times and the total
    time, the longest first.
  - One line of totals: the work's time (first run to the end of the last), in tests, in subagents, in correction.
  - `--json` keeps every run with its level, commit and start, and holds the same numbers.
- AC-7: Given a record with a test failing once before it passed, a test passing at once, two other commands and two
  subagents, one sent back once, when `run-record.py footer --language portuguese` prints, then the rule lines are
  those of BR-9 (a blank line around the title line, never two rule lines in a row), the tests show their words,
  result, attempts 2 and 1 and their times, the subagents show their task, time, rounds 1 and 2 and the correction
  time, the scripts show counts and times, the totals add up, and no level or command option is on screen; `--json`
  holds the same numbers.

## Target

The owner's answers, 2026-12-10 (the block "the product first, the maintenance by reference" of
`.claude/rules/review.md`): target `both`; rules specific to the maintenance: yes, the two this request describes: the
race of the transition commits, only in `tests/caw-work.sh` (the product's `aiwp-cmds.sh` already pushed only its own
commits, `CUSTOM_OWN`), and the `STAGE CLOSED` board of `.claude/rules/process.md` step 6, the maintenance's stage
board, with the footer below it as in the product. At `/caw-merge`: `index add request operation-end-fixes ...
target=both`.

## Execution

Merged into `developer` by `/caw-merge` on 2026-12-10, from `fix/operation-end-fixes`. A loose request
(`.work/requests/2026-12-09-operation-end-fixes.md`, its rules by an `architect`), written here by the merge.

### Done

- step1, 602f0b1 `fix(tests): a transition commit reads its base before its checks and pushes only its own commit`:
  `transition_commit` of `tests/caw-work.sh` reads the base from `origin/developer` right after the fetch, checks HEAD
  after the checks, before the commit and before the push, pushes `<sha>:refs/heads/developer`, and its rollback
  resets `developer` only from its own commit, by compare-and-swap; the test hook points `CAW_TEST_HOOK_*`; three
  scenarios in `tests/test-caw-work.sh` (AC-5, AC-6, a commit landing during the push).
- step2, 03c2cfb `fix(scripts): the footer names only the records in its scope and takes --work more than once`.
- step3, 04af2e2 `docs(ai): /merge, /promote and /bugfix end with a closing board`: "The closing board" of
  `workspace/rules/operation-end.md`, the three skills and the `caw-merge` and `caw-promote` layers point at it; every
  rule that named the summary of `/merge` names the closing board; the footer runs before the `close`.
- step4, 56a7a0c `feat(scripts): the footer is the telemetry of the operation, in three titled blocks a person reads`
  and 5aebeb6 `docs(ai): the footer goes right below the closing board, and each subagent is recorded with its task
  and rounds`.
- d426094 and a0235a1 `docs(ai): ...`: what two sessions with no context found when they ended a `/merge` from the
  rules alone (the board's bottom rule line, the widths, `Verified:` repeating the footer, the session name's line,
  `<file>.md in progress`, `/merge`'s next request from the index, the titles in the footer's language).
- From the qa at the merge (claude-opus-5-5, high; no BLOCKER, no WARNING, seven FIX): 7d6f559 `fix(tests): a
  transition commit's push is proven by sha, and its rollback leaves files it did not write` (FIX-4: the hook point
  `CAW_TEST_HOOK_AT_PUSH`, whose scenario fails when the push goes back to a ref name; FIX-6: a rollback with HEAD
  moved elsewhere undoes only the operation's own files and names the rest); 300afed `docs(ai): the skills point at
  the closing board's table, and a subagent is recorded with its clone` (FIX-1, FIX-2, FIX-5, FIX-7; FIX-3: AC-3
  says exit 2, the scripts' usage error).
- 24e9f49 `docs(requests): add branch-final-proof`: the owner's order at this merge, a `ready` request (the proof of
  an area at the end of a branch, one final run of the tests of everything it changed).
- 21d7389, 249ed43, e1d70a5: merges of `origin/developer` (conflicts in the merge skill and the `caw-merge` and
  `caw-promote` layers, the developer's text kept with "summary" read as the closing board; the root changelog taken
  from `developer`, now in groups); 2fe5271 `docs(changelog): unreleased entries`. The merge e1d70a5 also put back,
  with no conflict shown, 13 older entries of `workspace/CHANGELOG.md` that `developer` had regrouped.
- From the review at the merge (claude-opus-5-5, medium; CHANGES REQUESTED, one BLOCKER, three FIX): B-1, the 13
  duplicated entries: `workspace/CHANGELOG.md` rebuilt from `developer` with only this work's two entries, both in
  "Execution record, usage log and reports (minor)"; F-1, the root's `Product:` lines in that same group, with the
  maintenance's `#### Changed` (the `STAGE CLOSED` board); F-2, `/caw-bugfix` runs the footer before the closes of the
  way down; F-3, `workspace/rules/models.md`, `workspace/rules/quality.md` and `/caw-request` read the rounds and the
  levels from `footer --json`, the screen showing the attempts per test. The stale docstring of
  `test_ac20_the_footer_of_a_step` left as it is: changing it would rerun the product gate for a comment.
- The return review (two `reviewer`, claude-opus-5-5, focused `high` and light `medium`): both APPROVED, B-1 and
  the three FIX fixed, no regression; one FIX, `/caw-bugfix` named in the root changelog, applied.

### Deviations and decisions while running

- BR-9 and AC-7 (the footer as telemetry) were added by the owner while it ran, over five examples shown before any
  code: plain words instead of levels and command options, `Tentativas` as a number, subagents with task, time,
  rounds and correction, scripts with times, one frame whose titled rule lines close the board and open each block,
  a blank line around them. Recorded in "Added by the owner while it ran".
- The owner asked for a check of the rules by an agent with no context, on the real data of this branch: round 1 found
  six gaps, round 2 one; all fixed in d426094 and a0235a1.
- The subagents of step1, step2 and the architect ran before the record took `--task` and `--id`: they are not in
  the telemetry. The footer's own run of the stopped proofs shows `test-caw-work.sh` three times.
- Target (`.claude/rules/review.md`, the product first): the owner answered `both`, with the two maintenance rules of
  "Target"; the field `target` waits for its schema (`product-first-maintenance-rule`), not yet on `developer`.

### Acceptance criteria

- AC-1, AC-2: proven by the texts of `operation-end.md` "The closing board" and the three skills; no "summary of
  `/merge`" left in `workspace/rules`, `workspace/AGENTS.md`, `.claude/rules`, `.claude/skills` (grep); and by the two
  sessions with no context, the second of which wrote the board as the rules give it.
- AC-3: proven: `test_br5_the_work_of_a_fix_and_its_ways_down`; the order in `merge` step 9 and `bugfix` "The way
  down" step 3.
- AC-4: proven: `test_br6_the_header_names_the_records_in_scope`.
- AC-5: proven: `test_start_refuses_when_developer_moves_before_its_commit` (fails on the old script).
- AC-6: proven: `test_transition_commit_undoes_only_its_own_commit` (fails on the old script).
- AC-7: proven: the AC-7 test of `test_run_record.py` (the Portuguese screen line by line, `--json` equal), and the
  real footer of this work in the closing board.

### Warnings

- None in the stages. The qa and the review at the merge: no WARNING. No warnings board.

### Checks

- Recorded in the execution record of the clone, on 21d7389: `bash tests/test-caw-work.sh` pass (89 tests),
  `bash tests/test-caw-session-index.sh` pass (25), `bash tests/check.sh --part product --base origin/developer
  --i18n-pending` pass; `bash tests/test-review-fixtures.sh` pass on 602f0b1; `bash tests/test-caw-session-index.sh`
  pass again on d426094 and a0235a1; `bash workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh` pass (61) and
  `test_run_record.py` pass (67) on step4's tree.
- The qa at the merge: `test_run_record.py` 67 OK, `test-aiwp-cmds.sh` 61 OK, 16 transition scenarios of
  `tests/test-caw-work.sh` with `--only`; after 7d6f559, 19 scenarios with `--only` and the whole suite again (the
  proof of the area), recorded.
- Phase 1, `bash tests/check.sh --merge --base origin/developer --i18n-pending`: passed on ab79baa; after the fixes of
  the qa it runs again on the commit that holds this block, the one phase 2 merges.
