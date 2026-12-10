# Functional request: session names for plans and requests

**Session:** rq-session-names | rq-plan-names

This prompt is a development environment; our only concern is the security of the data.

The design is the plan `session-names` (the names and their life), with the rename trigger of the request
`session-rename-now`.

## Requested

The owner, 2026-12-06, at the merge of `session-rename-now`: "outra coisa que não existia quando criamos esse
request, branch de plans e branch de new-requests, veja se eles estão sendo contemplados, algo como: plan- e new-rq-,
analise e elabore, mas esse último pode ser um novo request para ser executado depois desse aqui entrar na developer".

What happens today (read in the code): `/draft-prompt` and `/new-request`, and their `caw-` layers, name nothing. They
are not in `LIFE_COMMANDS` of `workspace/scripts/session-title.py` (only `promote` and `bugfix`), `request_life` reads
only `/request`, the scripts' tests assert that a typed `/new-request` or `/draft-prompt` leaves the name as it is, and
neither skill has a "The session name" section. `/merge` of a plans-and-requests clone says "no rename (the session ran
no request)". So such a session keeps `ai-workspace-NN` (`caw-NN` in the maintenance) from its start to its merge.

## 1. Objective

A session that writes a plan or a request on its own branch is named after it, as a session that runs a request is:
`plan-<words>` for `/draft-prompt`, `new-rq-<words>` for `/new-request`, and their closed forms at the `/merge` of that
clone. One implementation in the product; the maintenance only maps it.

## 3. Business rules

- BR-1: `/draft-prompt`, at its first save of the conversation (the plan committed in its `docs/<slug>` clone), records
  `plan-<words>`, the words the kebab slug of the plan's file (the date in front left out). `screen` saves nothing and
  renames nothing. A later save in the same conversation renames nothing.
- BR-2: `/new-request`, at its first save, records `new-rq-<words>`, the words the kebab slug of the request's file;
  from a draft plan written in the same session, the name moves from `plan-<words>` to `new-rq-<words>`.
- BR-3: The name is recorded by the existing rename (`scripts/session-rename.py text --kind plan|new-rq <words>`, which
  takes `-02`, `-03`... when another running session holds it), and at its exit 0 the rename trigger runs as in the
  other skills (a background subagent, model haiku, effort low, the prompt `Rename trigger, just say Ok`); exit 1 or 2:
  no trigger, nothing said.
- BR-4: `/merge` of a plans-and-requests clone, run in the session that wrote in that clone, records right before its
  summary `plan-closed-<words>` or `new-rq-closed-<words>` (`closed` alone, the life of this session), with the trigger
  at exit 0 and the exit-3 question of "The session name" of `/merge`. From a session that wrote nothing there: no
  rename, as today.
- BR-5: The typed `/draft-prompt` and `/new-request` still change nothing at their prompt (assumed decision): the hook
  only applies the name the skill recorded.
- BR-6: The maintenance behaves the same through its profile: `/caw-draft-prompt` and `/caw-new-request` record
  `plan-<words>` and `new-rq-<words>` with `tests/caw-session-name.py text --kind ...`, and `/caw-merge` of a
  plans-and-requests clone the closed form; no logic copied (BR-1 of `session-names-maintenance`).
- BR-7: The places that list the session names (the docstrings of `session-rename.py` and `session-title.py`, the
  scripts README, `workspace/docs/usage.md`, `docs/hooks.md`) list the new ones.

## 4. Acceptance criteria

- AC-1: Given a session id, when `session-rename.py text --kind plan login-sso` runs, then it exits 0 and records
  `plan-login-sso`, and the hook's next firing applies it; the same with `--kind new-rq` gives `new-rq-login-sso`.
- AC-2: Given a session whose last recorded name is `plan-login-sso` (or `new-rq-login-sso`), when `closed` runs, then
  it records `plan-closed-login-sso` (or `new-rq-closed-login-sso`); the name held by another running session: exit 3,
  nothing recorded; with `--suffix`: `-02`.
- AC-3: Given a store file with the kind `plan` or `new-rq`, when it is read back, then its kind and words are kept.
- AC-4: Given a prompt `/draft-prompt ideas` or `/new-request ideas`, when the hook fires, then the name stays as it
  is (the existing test, unchanged).
- AC-5: Given the skills `draft-prompt`, `new-request` and `merge` and their `caw-` layers, when read, then each says
  when it renames, with which command, and the trigger at exit 0 only (BR-1 to BR-4, BR-6).
- AC-6: Given the maintenance's suite `tests/test-caw-session-name.py`, when `text --kind plan` then `closed` run from a
  work clone, then the names are `plan-<words>` and `plan-closed-<words>` in the main root's store.

## 7. Out of scope

- Naming at the typed command from its arguments (a loose dictated text gives poor words).
- A `done` form: the save of a plan or request is a checkpoint, with no closing board.
- Any change to the names of `/request`, `/promote`, `/bugfix`, or to the rename trigger itself.
- Updating the design plan `maintainers/plans/session-names.md` (a record of its time).

## Depends on

session-rename-now: the rename trigger and the `text` and `closed` commands of `session-rename.py` this one extends.

## 11. Steps and effort

### step1: the product names plans and requests

Why: product skills and the store a hook of the mandatory core reads. The kinds `plan` and `new-rq` in
`session-rename.py` and its tests, the "session name" lines of `draft-prompt`, `new-request` and `merge`, the docs
that list the names. Covers: BR-1 to BR-5, BR-7, AC-1 to AC-5. Proofs: `caw-session-name`, `product-gate`, and
`test-install` when `session-title.py` changes.

### step2: the maintenance maps them

Why: layers over step 1. The mapping rows of `caw-draft-prompt`, `caw-new-request`, `caw-merge`, and a scenario in
`tests/test-caw-session-name.py`. Covers: BR-6, AC-5, AC-6. Proofs: `caw-session-name`.

The subagents of each step run with the step's effort, passed in the call.

## Assumed decisions

- Open: the exact prefixes. Decided: `plan-` and `new-rq-`, the owner's words; closed `plan-closed-` and
  `new-rq-closed-`, the `<kind>-closed-<words>` of the existing names. Reason: the owner suggested them; the closed form
  falls out of the code that names `rq-closed-`.
- Open: when the name is given. Decided: at the first save, by the skill, from the slug of the file it saves (BR-1,
  BR-2, BR-5). Reason: the slug is the subject the skill already chose (the branch `docs/<slug>` shares it), while the
  arguments of the command are often a long dictated text; the questions asked before the first save keep the
  numbered name.
- Open: the length of the words. Decided: the whole slug, under the existing 60-character cut. Reason: the name then
  matches the file and the branch.
- Open: the closed form at `/merge`. Decided: yes, only in the session that wrote in the clone (BR-4). Reason: it fits
  the life `rq-` -> `rq-closed-`; another session has no such life, and `closed` alone would give it a wrong name.
- Open: a `done` form. Decided: none. Reason: these skills end at a save, with no closing board.
- Open: a plan before the change, as `.claude/rules/product.md` asks for the mandatory core. Decided: none, as
  `session-rename-now`. Reason: it adds two names to the store and the skills; the hook's code and no protection
  change.
- Open: acceptance criteria. Decided: AC-1 to AC-6, derived from the BRs, by unit tests, the maintenance's scenarios and
  the skill texts. Reason: the rename trigger is already proven in real sessions.
