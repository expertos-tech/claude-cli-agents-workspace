# Functional request: the session name changes at once

**Project:** claude-cli-agents-workspace
**Session:** rq-rename-now | rq-instant-rename

This prompt is a development environment; our only concern is the security of the data.

## Requested

The owner, 2026-12-06, in the session that merged `session-names-maintenance`, about a session that answered
"I recorded the name rq-index-json ... The hook applies the name at your next message": "o que está errado é: O hook
aplica o nome na sua próxima mensagem"; "fazer o que for necessário para ele trocar imediatamente, um sub agente só
pra trocar o nome não resolve?"; "sub-agente, hikaru com algo como 'Rename trigger, just say Ok'".

Evidence (this session, 2026-12-06): after `python3 -I -B tests/caw-session-name.py closed --request
session-names-maintenance.md`, a background subagent (model haiku, prompt "Reply with the single word ok. Use no
tools.") ended, its report fired `UserPromptSubmit`, and the hook renamed the session to `rq-closed-session-names` with
no message from the owner (about 4 s; the general-purpose agent used about 39k tokens). The plan
`maintainers/plans/session-names.md` records that the end of a background subagent fires `UserPromptSubmit`
(documented), the end of a background shell command does not (not documented).

Scope: every place a skill records a session name (`workspace/scripts/session-rename.py` and the maintenance's
`tests/caw-session-name.py`): the product skills `request`, `merge`, `promote`, `bugfix`, `rename-workspace`, the held
note of `session-title.py`, and their `caw-` layers.

## 1. Objective

A name a skill records for the session (`rq-done-`, `rq-closed-`, `fix-done-`, `fix-closed-`, the closed release,
`/rename-workspace`, the new name of the held note) is applied within seconds, with no message from the person, instead
of at the person's next message. The session itself fires the hook, with the cheapest possible background subagent.

## 3. Business rules

- BR-1: Every run of the rename that records a name (exit 0 of `scripts/session-rename.py` or
  `tests/caw-session-name.py`: `done`, `closed`, `text`, with or without `--suffix`) is followed, in the same reply,
  before the closing board or summary, by one call of the rename trigger in the background; its end fires
  `UserPromptSubmit`, and the hook applies the recorded name. Places: `/request`, `/merge`, `/promote`, `/bugfix`
  (`done` and `closed`), `/rename-workspace`, the `text` the held note of `session-title.py` asks for, and their
  `caw-` layers.
- BR-2: The rename trigger is a dedicated agent, `rename-trigger`, with a fixed prompt, "Rename trigger, just say Ok"
  (the owner's words), whose reply is `Ok`, using no tool. It runs with model haiku and effort low, decided by the owner
  on 2026-12-06: "Haiku low". Its call names no project, request or path (assumed decision), so the report wakes no
  project warning of the hook.
- BR-3: A rename that records nothing (exit 1, 2 or 3) launches no trigger. After the exit-3 question, the run made
  with the person's answer follows BR-1.
- BR-4: Nothing shown to the person or printed for the model says the name applies at the next message or prompt: the
  printed line of the rename, the held note and the "The session name" sections say the name changes in a few seconds.
  Exit 0 in `/request`, `/merge`, `/promote` and `/bugfix` still says nothing; "Session renamed to <name>." of
  `/rename-workspace` stays.
- BR-5: The session answers the trigger's report with at most one line, "Session renamed to <name>." in the person's
  language, never repeating the board (assumed decision).
- BR-6: A trigger that fails (not launched, an error, the hook not fired) stops nothing: the name applies at the next
  prompt as before; no retry, no warning (assumed decision).
- BR-7: The maintenance behaves the same: its `caw-` layers map the trigger, and its own
  `.claude/agents/rename-trigger.md` holds the same definition as the product's agent (assumed decision).
- BR-8: The subagent model guard (`scripts/guard-subagent-model.sh`) allows the trigger as it is today; the call states
  model haiku and effort low (assumed decision).

## 4. Acceptance criteria

- AC-1: Given a session of a test installation (`/caw-test-install`), when `/rename-workspace Ajuste Login` ends and
  the person types nothing, then within 15 s the name `rq-ajuste-login` is the session's title (Claude Code's registry
  of running sessions and the session list).
- AC-2: Given a maintenance session at the root, when a `caw-` skill records a name with exit 0 (for example the
  `closed` of `/caw-merge`), then within 15 s, with no message from the owner, that name is the session's title.
- AC-3: Given the trigger's call in the transcript of AC-1 and AC-2, then it is `rename-trigger`, in the background,
  with model haiku and effort low, it used no tool, its tokens are fewer than a general-purpose call's (about 39k), and
  the session's answer to its report is at most one line.
- AC-4: Given the rename exits 1 or 3, when the skill goes on, then no trigger call follows it.
- AC-5: Given the guard's tests, when an `Agent` call of `rename-trigger` with model haiku arrives, then it is allowed
  with its model unchanged.
- AC-6: Given the printed line of the rename and the held note under their unit tests, and the "The session name"
  sections of the five skills and the `caw-` layers, then none tells the person the name applies at the next message
  or prompt.
- AC-7: Given the product's and the maintenance's `rename-trigger` files, when compared, then they hold the same
  definition.

## 7. Out of scope

- Which names a session takes, when, and the exit-3 question (`maintainers/plans/session-names.md`).
- The start names the hook gives at the typed `/request`, `/promote`, `/bugfix`: they already apply at that prompt.
- A `caw-` counterpart of `/rename-workspace`.
- A rename through the end of a background shell command (not documented).
- Any change to the subagent model guard.

## 11. Steps and effort

| Step | Profile | Effort | Why |
| --- | --- | --- | --- |
| 1. The product: the trigger agent, the rename's printed line, the held note, the five skills | developer | high | product skills and a hook of the mandatory core |
| 2. The maintenance: its trigger agent and the `caw-` layers | developer | medium | layers over step 1 |
| 3. The proof in real sessions: a test installation and the root (AC-1 to AC-3) | developer | high | a hook fired by Claude Code, which no unit test reaches |

The subagents of each step run with the step's effort, passed in the call.

## Assumed decisions

- Open: a dedicated agent or a general-purpose call. Decided: the dedicated `rename-trigger` (BR-2), with the fewest
  tools Claude Code lets an agent have and without the CLAUDE.md files (the agent setting that omits them). Reason: a
  general-purpose call cost about 39k tokens for one word, and an agent with no `tools` line gets every tool.
- Open: the trigger after exit 1, 2 or 3. Decided: none (BR-3). Reason: nothing was recorded, so the hook has nothing
  to apply.
- Open: what the person is told. Decided: BR-4 and BR-5. Reason: the owner's objection was the sentence "The hook
  applies the name at your next message".
- Open: the trigger's call names a project or request. Decided: never (BR-2). Reason: its report reaches the hook,
  which warns about a project a message names.
- Open: a failing trigger. Decided: BR-6. Reason: the trigger only speeds up a rename that already works at the next
  prompt.
- Open: the subagent model guard. Decided: no change (BR-8). Reason: it allows haiku, and an explicit model or an agent
  file with its own model is never replaced by opus.
- Open: the maintenance's agent, a layer or a copy. Decided: a copy of the few lines, checked equal by AC-7. Reason: a
  layer (`@workspace/...`) would make the trigger read a file, a tool call and tokens, which defeats it.
- Open: the proof. Decided: AC-1 to AC-3 in real sessions; the texts and the guard under unit tests (AC-5, AC-6).
  Reason: `UserPromptSubmit` fired by a background subagent exists only in a running Claude Code session.
- Open: the plan `.claude/rules/product.md` asks for a change to the mandatory core. Decided: step 1 records the
  owner's order of 2026-12-06 as a decision D-20 of `maintainers/plans/session-names.md`, the design reference of the
  session names. Reason: the change speeds a hook up and weakens no protection; the owner may ask for a plan first.

## Execution

Merged into `developer` by `/caw-merge` on 2026-12-06, from `feat/session-rename-now`.

### Done

- 2947456 `feat(skills): the session name changes at once through a rename trigger`: the "The session name" sections
  of `request`, `merge`, `promote`, `bugfix` and `rename-workspace` launch, after a rename that exits 0, a background
  subagent with model haiku, effort low and the prompt `Rename trigger, just say Ok` (exit 1, 2 or 3: no trigger; its
  report answered with at most one line); the printed line of `session-rename.py` and the held note of
  `session-title.py` say the hook applies the name when the trigger ends, in a few seconds; `workspace/scripts/README.md`,
  `workspace/docs/usage.md` and `docs/hooks.md` say the same. The `caw-` layers needed no change: their mapping already
  turns `session-rename.py` into `tests/caw-session-name.py`.
- 0f45511 `docs(changelog): unreleased entries`: the trigger in the session-names entries of both changelogs.

### Deviations and decisions while running

- The owner cut the scope (2026-12-06): "essa alteração é muito simples, não precisa de nada muito complexo", with a
  session of theirs as the evidence (a Haiku low subagent "rename trigger, answer just Ok" renamed it at its end). So:
  no dedicated `rename-trigger` agent and no maintenance copy (BR-2 and BR-7 read: the trigger is a background subagent
  call with model haiku, effort low and that prompt; the session picks its type); no D-20 in
  `maintainers/plans/session-names.md`; step 3 (real-session proof) not run as a step, the mechanism already proven by
  the owner's session and this one. AC-5 (guard test) and AC-7 (two equal agent files) dropped with them.
- Left as it is: two sentences of the plan `maintainers/plans/session-names.md` still say a name applies at the next
  prompt; the plan is the design record of that time.

### Acceptance criteria

- AC-1, AC-2: proven before the change by real sessions (the owner's, and this session renamed to
  `rq-closed-session-names` about 4 s after a background Haiku subagent ended, with no message); with the changed skill
  text, not run.
- AC-3: in part: model haiku and effort low are in the skill text; the subagent type is the session's choice (a
  general-purpose call used about 39k tokens).
- AC-4: by the skill text (exit 1, 2 or 3: no trigger).
- AC-5, AC-7: dropped (above).
- AC-6: proven by the unit tests of the printed line and the held note (no "next prompt" or "next message") and by
  the skill texts.

### Warnings

- Merge board (review and qa), the owner's decisions: W-1 fix in 76d07d5 (`/request`: the trigger right after the
  rename, before the board); W-2 fix in 76d07d5 (`/rename-workspace`: the trigger's report gets no answer); W-3 fix in
  76d07d5 (the held-note test checks "model haiku, effort low" together).
- With W-3 the owner asked for the session names of the plans and requests branches (`plan-`, `new-rq-`) as a new
  request, to run after this one is on `developer`: `maintainers/requests/session-names-plans.md` (`ready`), added in
  this merge.

### Checks

- The stage: `test_session_rename.py` 17 OK, `test_session_title.py` 62 OK, `test-caw-session-name.py` 10 OK,
  `validate.sh --only python` and `--only markdown` PASS.
- After the fixes: `test_session_title.py` 62 OK; the first `bash tests/check.sh --base origin/developer
  --i18n-pending` on 7119d47 failed only in `validate` (ruff: the line of W-3's test too long), fixed by its format.
- `bash tests/test-install.sh`, run by the owner in a terminal on 7119d47: PASS.
