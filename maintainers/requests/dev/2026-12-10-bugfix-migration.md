# Functional request: the migration file of a fix, the guide of its way down

**Session:** rq-bugfix-migration | rq-bugfix-way-down

This prompt is a development environment; our only concern is the security of the data.

**Target:** both (the owner: "in the maintenance or in the product"; product first, the maintenance by reference)

## Requested

The owner typed (pt-BR), verbatim:

> criar uma regra dura, mandatory para o fluxo do bugfix.
> ao executar um bugfix seja no mantenedor ou no produto deve haver uma pasta ./migration/ ou custom/migration/ aqui um
> arquivo json de controle e idexação
> esse arquivo deve ser atualizado em tempo real durante a execução, cada correção efetuada deve entender como ela será
> aplicada na versão anterior
> ou seja:
> na branch do fix faz a alteração
> analise a branch diretamente anterior
> analisa o código e descreve como atualizar
> pode ser só um merge direto, mas se as regras, arquivos, comportamentos da branch anterior mudou, deve haver detalhes
> de como aplicar a correção ali
> ao finalizar o merge com a branch que está sendo corrigida e publicar a tag de correção, ao iniciar a descida da
> atualização, esse arquivo será consultado como orientação para aplicar o fix.
> situações:
>
> - o cenário do bug já pode estar corrigido na anterior, então a alteração não deve descer, apenas sincronizar sem
>   código
> - precisar aplicar o fix, a implementação deve ficar o mais próxima posível adequando ao código da branch anterior
> - esse arquivo serve apenas para a branch diretamente anterior, ao concluir ele indica o que foi feito em cada
>   situação
> - se foi de main para qa, ao fazer o merge de qa para developer, ele vai comparar o código, tentar fazer o merge e
>   também usar o arquivo como orientações se necessário
>
> analise, elabore e inicie esse request

In English: a hard, mandatory rule of the fix flow (`/bugfix` in the product, `/caw-bugfix` in the maintenance). Every
fix keeps a JSON control and index file in a folder `custom/migration/` (the product) or `./migration/` (the
maintenance, at the repository root), updated in real time while the fix runs. For each correction made on the fix
branch, the session analyses the branch directly below (main -> qa, qa -> developer), reads its code and writes how
the correction applies there: a plain merge, or, when the rules, files or behavior of that branch changed, the details
of how to apply it. Once the fix is merged into the branch it fixes and its tag published, the way down reads that
file as its guide. The situations:

- the bug is already fixed in the branch below: the change does not go down; the step only synchronizes, with no code;
- the fix must be applied: the implementation stays as close as possible to the fix, adapted to the code of the branch
  below;
- the file serves only the branch directly below; once that step ends, it records what was done in each situation;
- a fix of `main` going down to `qa` and then `developer`: the merge of `qa` into `developer` compares the code, tries
  the merge, and uses the file as guidance where needed.

## Objective

Make the way down of every fix of `qa` or `main` follow a written, checked guide instead of a blind merge. While a fix
runs, each correction is recorded, as it is made, with how it applies to the branch directly below (a plain merge, the
bug already fixed there, or detailed instructions to adapt it); the way down reads that record and records what each
step did. Keeping that file is a hard, mandatory rule of the process of `/bugfix` (product) and `/caw-bugfix`
(maintenance); the file is a facilitator, never a block: without it, the way down goes on by the code. Built once in
the product and mapped by the maintenance.

Terms used below: the **lower branch** is the branch directly below the one fixed (`qa` for a fix of `main`,
`developer` for a fix of `qa`); a **correction** is one logical change of the fix, made of one or more of the fix
branch's own commits; a **step** is one move of the way down (`main` -> `qa`, `qa` -> `developer`); the **fix base**
is the commit of `qa` or `main` the fix clone started from.

## Business rules

- BR-1: The files (D-4). Two kinds: one `index.json`, the control and index of every fix, written only by the
  script; and one Markdown guide per fix, `<work>.md`, the step by step, written by the session. Product: one
  `custom/migration/index.json` at the root of `custom/migration/`, and the guides in one folder per project the fix
  touches: `custom/migration/<project>/`, `custom/migration/pocs/`, `custom/migration/tools/`,
  `custom/migration/custom/` (a fix touching two projects has one guide in each folder). Maintenance: one project, no
  folders: `migration/index.json` and `migration/<work>.md` at the repository root (persisted as D-1 says). The entry of
  a fix is created, with its guide's skeleton (a heading per repository, no correction yet), when the fix's clones open
  (`open ... --branch fix-qa/<slug>` or `fix-main/<slug>`): the work, the fix branch, the target (`qa` or `main`), the
  lower branch, the status `open`, per repository its project folder and fix base, and the path of each guide; the
  index holds a schema version. A promotion, a cycle close, a `/merge` and the adoption of `qa` keep none.
- BR-2: The index is written only by the script. The product's script (`workspace/scripts/flow-migration.py`,
  called as `bash scripts/aiwp-cmds.sh bugfix migration <work> <command>`; in the maintenance `bash tests/caw-work.sh
  migration <work> <command>`, the same script with this repository's paths) is the only writer of `index.json`: every
  write validates the whole index against its schema and refuses, writing nothing, a result that fails; every reader
  validates it first. Each write keeps a history entry with its time. The guide is Markdown the session writes; the
  script checks it (one section per correction, named by its id, holding the instructions of BR-5 and, after a step,
  its outcome notes). Product: each write of the index or a guide is committed alone in `custom/` and pushed at once
  (`chore(migration): <event> <work>`, only those files, made from `HEAD` as the step records of `/request` are).
- BR-3: Each correction, in real time. Right after a correction is committed in the fix clone, the session records it:
  its commits and the files it changes. Every own commit of the fix branch that changes a file other than the
  changelogs (and, in the maintenance, the migration file) belongs to exactly one correction; the version commit and a
  merge of the target into the clone are none. A correction may be recorded again until its way down begins,
  that is, while no step has an outcome (the latest wins, the history keeps each): a correction committed after the
  publication (a proof that failed, say) is still recorded.
- BR-4: The analysis of the lower branch. For each correction the script computes, read only, from the lower branch of
  the remote, a suggested situation with its reason: `already-fixed` when the correction's change is already there (its
  patch applies in reverse on the lower branch); else `merge` when the lower branch changed none of its files since the
  fix base; else `adapt`. For `adapt` it lists the commits of the lower branch that changed those files since the fix
  base, so the session reads that code.
- BR-5: The situation recorded. The session records in the index the suggested situation, or another one with a
  reason, and writes the correction's section of the guide: for `adapt`, per file of the lower branch, how to apply the
  correction there, as close as possible to the fix and fitted to that branch's rules, files and behavior; for
  `already-fixed`, where the lower branch already holds the fix; for `merge`, one line saying a plain merge. The script
  refuses, writing nothing, a situation other than the suggested one with no reason, and an `adapt` or `already-fixed`
  whose guide section is missing or empty.
- BR-6: The hard rule is the process, never a block (D-2, the owner: "the hard rule is creating the file in the
  process; if it does not exist, it does not block; it is a facilitator, and the LLM can do the merge without it").
  Mandatory: the scripts create the file at `open` (BR-1), and `/bugfix` (`/caw-bugfix`) records every correction
  and every outcome as it goes; `rules/git.md` and the bugfix skill state it as a mandatory step. No script refuses a
  publication or a step because the file is missing, invalid or incomplete: the publication of a fix (product
  `bugfix publish <work>`; maintenance `bash tests/caw-work.sh bugfix <work> <tags>`), `bugfix plan <work>` (product)
  and `bugfix <work> --version` (maintenance) print one `migration:` line per gap (an own commit in no correction, a
  correction without its situation or the details of BR-5, a file missing or invalid) and go on, exit as today.
- BR-7: The way down follows the file. The step into the lower branch prints the guide (per correction: its situation
  and instructions) and, per the situations recorded:
  - all `merge`: as today; a clean merge is committed and the script records each outcome `merged`; a conflict stops as
    today, the session adapts it and records the outcomes.
  - `already-fixed`: the change does not go down; the step only synchronizes the branches, keeping the lower branch's
    code in that correction's files. When every correction is `already-fixed`, the script makes the step itself: a
    merge whose tree is the lower branch's but for the changelogs (and the migration file), outcomes `synchronized`.
    Such a step carries no new code: it is judged like a clean merge (no new test, no proof).
  - any `adapt`: the merge is left uncommitted even when git merges cleanly; the session applies the instructions,
    keeping the fix as close as possible, commits, and records the outcomes.
- BR-8: The outcomes of each step. Every correction gets its outcome for the step: `merged`, `synchronized` or
  `adapted`, recorded in the index, with notes of what was done written under the correction's section of the guide
  (required by the script for `adapted`); the script records `merged` and
  `synchronized` itself when it makes the step (BR-7), the session records `adapted`. The publication of a step
  (product: `gate --merge` of the way-down clone; maintenance: `bash tests/caw-work.sh down <work>`) never refuses for
  the file: it prints one `migration:` line per correction with no outcome, and one per file of a `synchronized`
  correction that differs from the lower branch (other than the changelogs and the migration file), and goes on. A
  fast-forward step (the lower branch with nothing of its own) needs no record: its outcome is `merged`, read from
  git.
- BR-9: The file serves only the branch directly below. The analysis of BR-4 and BR-5 is made against the lower branch
  only. For a fix of `main`, the step `qa` -> `developer` compares the code and tries the merge as today; a conflict
  prints the file's guide as guidance for the adaptation; its outcomes are recorded as in BR-8 (D-3).
- BR-10: The end. At `fix done` the file records its status `done` with the time, and stays as the record of the fix;
  the closing check prints the steps' missing outcomes as `migration:` lines, never failing for them.
- BR-11: No file (a fix published before this rule, or a file lost): the way down goes on as before, by the code and
  the merge, with one line saying it has no migration file; nothing is asked or refused.
- BR-12: Product first. The logic lives only in the product's script and libraries; the maintenance maps its commands
  and paths, and implements only its differences: where the file is kept and committed (D-1), the migration file left
  out of what judges a way down's adaptation (it never makes a step "adapted"), and a `synchronized` step published
  with no proof. With the same input, both write the same file content and print the same lines, but the paths.
- BR-13: The file is in English; the maintenance's one is public: the company-terms scan covers it as any file that
  leaves.

## Acceptance criteria

- AC-1: Given `open <work> acme/billing-api --branch fix-main/total-cents` (product), then `custom/migration/index.json`
  holds the entry of `<work>` (target `main`, lower `qa`, the fix base of `billing-api`, project folder `acme`, status
  `open`) and `custom/migration/acme/<work>.md` exists with its skeleton, in one commit of `custom/` holding only those
  files; in the maintenance, `open fix-main/total-cents` writes `migration/index.json` and `migration/<work>.md` with
  the
  same content but the paths and the repository key.
- AC-2: Given a correction changing `src/total.js` in a throwaway repository, when `qa` did not touch the file since the
  fix base, then the suggestion is `merge`; when `qa` changed it, `adapt` with those commits of `qa` listed; when `qa`
  already holds the same change, `already-fixed`.
- AC-3: Given a correction recorded as `adapt` with no section in the guide, or as another situation than the suggested
  one with no reason, then exit 1 and the index is unchanged; with them, the index entry holds its commits, files,
  suggestion, situation and time, the guide its section, and (product) the commit `chore(migration): ...` holds only
  the index and that guide.
- AC-4: Given a hand-edited `index.json` that breaks the schema, when any command of the script reads it, then exit 1
  naming the field, nothing written.
- AC-5: Given a fix with one own commit in no correction, when `bugfix plan` / `bugfix <work> --version` and the
  publication run, then each prints a `migration:` line naming that commit and the publication goes on and passes as
  today; the same with the file deleted (one line: no migration file).
- AC-6: Given a complete file, the publication prints no `migration:` line and passes as today.
- AC-7: Given every correction `merge` and a clean merge into the lower branch, the step is committed, each outcome
  `merged` is recorded by the script, and the step is published.
- AC-8: Given every correction `already-fixed`, the step is made by the script with the lower branch's tree but the
  changelogs (and the migration file), outcomes `synchronized`, and is published with no proof asked; a step recorded
  `synchronized` whose tree differs elsewhere prints a `migration:` line naming the file, and is published.
- AC-9: Given a correction `adapt` and a merge git makes cleanly, the merge stays uncommitted with the instructions
  printed; once committed, the step's publication prints a `migration:` line per correction with no outcome and
  passes; recorded `adapted` with notes, no line.
- AC-10: Given a fix of `main`, the step `qa` -> `developer` with a conflict prints the file's guide; a clean one
  records its outcomes `merged` by the script (D-3).
- AC-11: At `fix done` the file's status is `done`; a step outcome missing is printed as a `migration:` line, and
  `fix done` is printed all the same.
- AC-12: Given a fix with no file (published before this rule, or the file deleted), `down` takes it down as before and
  prints one line saying it has no migration file; no exit changes.
- AC-13: The same scenario (a fix of `main`, one correction of each situation) run in the product's suite and in the
  flow rehearsal gives the same suggestions, the same file content but the paths, and the same outcomes.

## Out of scope

- Writing or adapting the code of the lower branch by the script: it suggests and checks; the session adapts.
- A file for a fix published before this rule (BR-11), for a promotion or its cycle close, or for `custom/`, a POC or a
  tool (they have no fix branch).
- A hook that refuses a hand edit of the file: the schema check of every read and write and the rule stand for it.
- Any refusal of a publication, a way-down step or `fix done` because of the file (D-2): it guides, never blocks.
- A row in `rules/security.md` "Hard rules" (D-2): the rule lives in `rules/git.md` and the bugfix skills.
- Any change to how versions, tags and changelogs of a fix are made, and any deploy.

## 11. Steps and effort

### step1: the migration file and its script, in the product

Why: the record and its checks are usable and testable alone before any flow reads them. Covers: BR-1 to BR-5, BR-13,
AC-1 to AC-4. `workspace/scripts/flow-migration.py` (create, suggest, record, outcome, check, show), its unit tests
(`workspace/scripts/tests/test_flow_migration.py`, registered in `suite_inputs` of `check-workspace.sh`), the commit in
`custom/` (`workspace/scripts/lib/flow-migration.sh`), `bugfix migration` of `aiwp-cmds.sh` and the creation at `open`;
`rules/rules.md` "Workspace layout" names `custom/migration/`. Profile: `developer` (`script-engineer`). Effort: high.
Proof: `product-gate`; the proofs of the `git-flow` and `work-clones` areas run once at the end of step3.

### step2: the hard rule in the product's flow

Why: the guided way down and the mandatory step of the process are the rule itself. Covers: BR-6 to BR-11, AC-5 to
AC-12. `flow-bugfix.sh` (publish, plan: the `migration:` lines), `flow-down.sh` (the guide, the three situations, the
automatic outcomes, the closing check's lines), `aiwp-gate.sh` (`gate --merge` of a way-down clone prints the missing
outcomes; phase 1 of a `synchronized` step as a clean merge); their suites (`tests/git-flow/groups/bugfix.sh`,
`tests/aiwp-gate/`, `test_flow_bugfix.py`); and every
rule, skill and doc that describes the fix (`rules/git.md` "The flow" and "Commits" scope `migration`,
`rules/skills/bugfix/SKILL.md`, `scripts/README.md`, the `--help` texts). Profile: `developer` (`script-engineer`).
Effort: high. Proof: `product-gate`.

### step3: the maintenance by reference

Why: the maintenance runs the product's code, never a copy. Covers: BR-12, AC-13 (and AC-1, AC-5 to AC-12 in the
maintenance). `tests/caw-work.sh` (`migration`, the creation at `open fix-*`), `tests/lib/flow.sh` (`bugfix_publish`,
`bugfix_version`, `down_step`, `down_prove`, `down_adapted`), the persistence of D-1, `tests/proofs.json` (`migration/`
among the paths with no proof), `tests/flow-lab.sh` (the rehearsal records a correction of each situation),
`tests/test-caw-work.sh` (its fix scenarios get their records, their assertions kept), the Mapping rows of
`.claude/skills/caw-bugfix/SKILL.md` and the scope `migration` of `.claude/rules/git.md`. Profile: `developer`
(`script-engineer`), then `qa`. Effort: high. Proofs, whole and recorded through `bash tests/caw-work.sh run`:
`bash tests/flow-lab.sh rehearse <work>`,
`python3 -m unittest discover -s workspace/scripts/tests -p test_guard_flow.py`, `bash tests/test-caw-guard.sh`,
`bash tests/test-caw-work.sh`, `product-gate`; with `tests/proofs.json` changed, the `gate` area's
`python3 tests/test-proofs.py`, `bash tests/test-check.sh` and the planted defects.

## Assumed decisions

- Open: the unit of a correction. Decided: one or more own commits; every own commit outside the changelogs belongs to
  one (BR-3). Reason: fixup commits are common; per-commit records would be noise.
- Open: how the situation is suggested. Decided: the git rule of BR-4, the session confirming or overriding with a
  reason. Reason: verifiable, and the session still reads the lower code.
- Open: when the product commits the file. Decided: each write, alone, pushed (BR-2). Reason: "real time" survives a
  lost session, as the step records do.
- Open: `adapt` with a clean git merge. Decided: left uncommitted for the session (BR-7). Reason: a clean text merge can
  still break a changed behavior.
- Open: fixes already published, hand edits, names. Decided: BR-11; no hook (schema checks); one `index.json` and one
  `<work>.md` per fix (D-4);
  `flow-migration.py` in the `git-flow` area; commit scope `migration`. Reason: the smallest change that holds the rule.
- Open: the proofs of steps 1 and 2. Decided: `product-gate` at each; the `git-flow` and `work-clones` proofs once,
  whole,
  at the end of step3, the last change of those areas (the check of `/caw-merge` counts a pass on or after it). Reason:
  one rehearsal for the whole flow change.

## Decisions

The owner's answers, 2026-12-10:

- D-1: where the maintenance keeps its migration files (`migration/index.json` and `migration/<work>.md`): **B**,
  tracked and committed in the fix clone (each record pushed by its hooks) and, with the outcomes, in each way-down
  clone, so the guide travels with the fix into the lower branch. `migration/` joins the paths with no proof and never
  makes a way-down step "adapted"; the index, merged between branches by the way down, may need the merge driver the
  index of `maintainers/` uses (step3 decides by a test).
- D-2: where the hard rule is written: the owner, in words: "the hard rule is creating the file in the process; if it
  does not exist, it does not block; it is a facilitator, and the LLM can do the merge without it". So the rule is a
  mandatory step of `/bugfix` and `/caw-bugfix` (`rules/git.md`, the bugfix skills), the file created by `open`; no
  script refuses for it (BR-6, BR-8, BR-10, BR-11), and no row in `rules/security.md` "Hard rules".
- D-3: the step `qa` -> `developer` of a fix of `main`: **A**, its outcomes recorded too (a clean merge by the script).
- Rules specific to the maintenance: **none**; its differences are mapping and persistence (BR-12).
- D-4 (the owner, correcting the first design): the step by step is a Markdown guide per fix, the control is an
  `index.json`; in the product the guides are organized in folders per project (`pocs/`, `tools/`, `<project>/`,
  `custom/`) under one `custom/migration/index.json` at the root (the owner chose one index, not one per folder); the
  maintenance, a single project, has no folders. POCs, tools and `custom/` have no `fix-qa/` or `fix-main/` branch
  today: their folders are part of the layout and get a guide only when a fix reaches them.

## Execution — 2026-12-13, merged into developer (this merge)

- **Done:** step1, the product's records (4c84ab1): `workspace/scripts/flow-migration.py` (create, suggest, record,
  outcome, status, check, show) with its schema, `lib/flow-migration.sh` (each write committed alone in `custom/`),
  `bugfix migration` of `aiwp-cmds.sh` and the creation at `open` of a fix clone, `rules/rules.md` naming
  `custom/migration/`. step2, the product's flow (112dcfa): the guide printed at each step of the way down, the merge
  by the situations (merge, already-fixed synchronized with the lower files kept, adapt left uncommitted), the
  outcomes recorded, the `migration:` lines at plan, publish, the gate of a way-down clone and fix done; the mandatory
  step in `rules/git.md` and the bugfix skill. step3, the maintenance by reference (4492293): `bash tests/caw-work.sh
  migration`, the creation at `open fix-*`, the records committed in the fix and way-down clones with the merge driver
  `aiwp-migration`, `migration/` among the paths with no proof, the rehearsal recording one correction of each
  situation. The fixes of the four qa rounds: a8458aa, 3489beb, b8ee194, 5b1dabd, 61297fd (below). The merge of
  `developer` (0aa78a8) and the changelogs (77daa92).
- **Decisions taken while running:** D-1 to D-4 above. The fast-forward steps: after two rounds that derived a
  step's outcome from git (a8458aa, 3489beb) wrote wrong outcomes on stale copies of the records and conflicted in the
  merge driver, the third round (5b1dabd) removed that derivation: in the maintenance a step of a fix whose record is
  published goes through its way-down clone even when it could fast-forward, and commits its own outcomes there (done
  at the last step); each branch's copy holds only what its own step recorded. The merge driver takes one outcome
  recorded on both sides at two times as one fact (the earliest). BR-3 reworded to what the code does: a correction is
  recorded again until the way down begins (a step outcome), so a correction committed after `--version` is recorded.
  A fix whose record does not end `done` on `developer` prints one `migration:` line at `fix done` (61297fd).
- **Deviations:** BR-8's "a fast-forward step needs no record, read from git" holds in the product (its records live
  in `custom/`, written at the step); in the maintenance a step of a fix with a record is never a bare fast-forward
  (above), so `qa` takes a commit `main` lacks, and the next fix of `main` goes down into `qa` by a merge.
- **Acceptance criteria:**
  - AC-1: proven by `test_open_fix_main_records_its_migration` (`test-aiwp-cmds.sh`), `TestCreate` and `TestFolders`
    (`test_flow_migration.py`), `test_migration_open_and_command` (`tests/test-caw-work.sh`).
  - AC-2: proven by `TestSuggest` and `TestSuggestModel` (`test_flow_migration.py`).
  - AC-3: proven by `TestRecord`, `TestRecordModel` and `test_refusals_of_a_record` (`test_flow_migration.py`).
  - AC-4: proven by `TestIndex` and the schema tests of each command (`test_flow_migration.py`).
  - AC-5, AC-6: proven by `test_bugfix_migration_gaps_never_block_the_publication`,
    `test_bugfix_migration_complete_record_prints_no_gap` (`groups/bugfix.sh`).
  - AC-7: proven by `test_bugfix_migration_merge_steps_record_merged`; in the maintenance
    `test_migration_fix_of_main_fast_forward`, `test_migration_a_way_down_of_fast_forwards_ends_done`.
  - AC-8: proven by `test_bugfix_migration_already_fixed_synchronizes`,
    `test_bugfix_migration_mixed_keeps_the_lower_files`;
    `test_migration_fix_of_qa_mixed_way_down` in the maintenance.
  - AC-9: proven by `test_bugfix_migration_adapt_leaves_the_merge_to_the_session`,
    `test_migration_adapt_is_left_to_the_session`, `test_migration_an_adapted_step_merges_with_the_next_fix`.
  - AC-10: proven by `test_bugfix_migration_main_fix_goes_to_developer_by_the_code`.
  - AC-11: proven by `test_bugfix_migration_fix_done_names_a_missing_outcome`,
    `test_migration_a_record_left_open_is_named_at_fix_done`.
  - AC-12: proven by `test_bugfix_migration_no_record_goes_down_by_the_code`,
    `test_migration_no_record_goes_down_by_the_code`, `test_migration_no_record_fast_forward_says_so`.
  - AC-13: proven by `test_bugfix_migration_parity_fix_of_main` (`groups/bugfix.sh`) and the rehearsal's fix of `main`
    (`tests/flow-lab.sh`), both compared with `workspace/scripts/tests/git-flow/migration-parity.expected`.
- **Checks:** recorded through `bash tests/caw-work.sh run` on 61297fd, the last commit of code before the merge of
  `developer`, each passing: `bash tests/flow-lab.sh rehearse 2026-12-10-bugfix-migration` (418 checks),
  `bash tests/test-caw-work.sh` (99), `bash tests/check.sh --part product --base origin/developer --i18n-pending`,
  `python3 -m unittest discover -s workspace/scripts/tests -p test_guard_flow.py`, `bash tests/test-caw-guard.sh`;
  the gate area's proofs on 4492293 (`python3 tests/test-proofs.py`, `bash tests/test-check.sh`, the planted
  defects). The validations and the check of the proofs after the merge of `developer`: the closing board.
- **Review:** four independent qa rounds during the work (claude-opus-5-5, high): a BLOCKER (AC-13 untested), two
  WARNINGs and FIXes on 4492293, fixed in a8458aa; a regression BLOCKER on a8458aa (an outcome written twice
  conflicted), fixed in 3489beb; a regression BLOCKER on 3489beb (outcomes derived from stale copies), fixed in
  5b1dabd; on 5b1dabd no BLOCKER, one FIX applied in 61297fd. The qa of this merge (claude-opus-5-5, high, read
  only): two BLOCKERs of tests (an already-fixed correction with no section; the maintenance's lines of a missing
  outcome and of a file a synchronized step changes, asserted only absent), three WARNINGs of tests (an invalid index
  in the flow, a fast-forward step in the product, the fetch of the lower branch before suggest) and two comments:
  each covered by a test that fails with its line mutated, no code changed (d9cbb00). The reviewer of this merge
  (claude-opus-5-5, medium): APPROVED, no BLOCKER, no WARNING; one FIX applied: in the maintenance a fix with no
  record whose step fast-forwards now prints the product's line "migration: no record of <work>: the way down goes on
  by the code" (AC-12), with its test `test_migration_no_record_fast_forward_says_so`.
- **Warnings:** none.
- **Left:** nothing.
