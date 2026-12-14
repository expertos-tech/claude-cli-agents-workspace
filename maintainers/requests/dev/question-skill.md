# Feature: every question asked through one question skill

**Session:** rq-question-skill | rq-skill-ask

This prompt is a development environment; our only concern is the security of the data.

Built from section 2 of the plan `product-use-fixes`, part 2 of 2; part 1 is the request `question-models`. Target:
the product and the maintenance, with no rule of the maintenance's own: the maintenance runs the product's hook and
skill, and only the command's name differs.

## 1. Objective

Every question is asked through one skill, `/question` in the product and `/caw-question` in the maintenance. The skill
builds the text in the models of `question-models`, so the format never depends on the model's writing. One rule
replaces the format that the question hook puts in every session today.

## 3. Business rules

- BR-1: The question skill. The session calls it to ask a question, and the person may type it. It works on the text
  it is given. With no text, it works on the last reply of the session. It finds the questions in that text; when it
  finds none, it says so in one line and stops. For each question, the session gives the type and the content of each
  part. The skill builds the text in the model of that type and in the person's preferred language, then calls
  `AskUserQuestion`.
- BR-2: The rule: the product and the maintenance never call `AskUserQuestion` directly, and every question goes
  through the question skill. One rule file of the product holds it, and the product's `AGENTS.md` points at it with
  `@`. The root `CLAUDE.md` points at the maintenance's layer of that rule, which only maps `/question` to
  `/caw-question`. Every skill, rule, agent and hook text of the product and of the maintenance that tells the session
  to call `AskUserQuestion` names the question skill instead. This includes the maintenance's session-start questions
  about the language and about root or global.
- BR-3: The hook no longer puts the format in the context at session start, nor the reminder on each prompt: the rule
  of BR-2 and the skill replace them. Its check stays as the guard. Its refusal names the question skill of the
  installation: `/question` in a workspace and `/caw-question` at the maintenance root. The `global` copy in the user
  settings names none, because other projects have no skill (assumed decision).

## 4. Acceptance criteria

- AC-1: Given a reply of the session that ends with two questions in prose, when the person types `/question`, then one
  `AskUserQuestion` call shows both, each in the model of its type, and the hook lets it pass.
- AC-2: Given a reply with no question, when `/question` runs, then it says so in one line and asks nothing.
- AC-3: Given a new session in an installed workspace or at the maintenance root, when it starts and the person
  prompts, then the hook adds nothing to the context, and the rule is reached from `AGENTS.md` or from the root
  `CLAUDE.md`.
- AC-4: Given the same input, when `/question` and `/caw-question` build the question, then the text is identical.
- AC-5: Given `workspace/` and `.claude/`, when they are searched for an instruction to call `AskUserQuestion`, then
  none is found outside the question skill, its rule and the ASSISTED boxes.

## 7. Out of scope

- The other items of the plan `product-use-fixes`.
- The ASSISTED boxes (`rules/assisted.md`), which keep their own procedure.

## Depends on

- `question-models`: the five models and the hook's check, which the skill builds into.

## 11. Steps and effort

### step1: the question skill and its rule

Why: one delivery; it changes every text that asks and the hook's modes together. Covers: BR-1, BR-2, BR-3, AC-1 to
AC-5.

## Assumed decisions

- Open: more than four questions in one reply. Decided: asked in calls of at most four, in order. Reason: the limit of
  `AskUserQuestion`.
- Open: the refusal of the `global` copy. Decided: the template only, with no skill named. Reason: outside this
  repository, a session has no question skill.
- Open: acceptance criteria. Decided: AC-1 to AC-5, derived from the BRs. Reason: the plan brings only the rules.

## Authorizations

- Authorized: the question hook loses its session-start and per-prompt modes, and its check stays. Reason: the owner
  moved the rule into the question skill and into `AGENTS.md` and `CLAUDE.md`.

## Execution

### step1: the question skill and its rule (done)

- `1ef24bf` feat(scripts): `ask-question-format.py` gains `build` (the type and parts of each question in, the
  `AskUserQuestion` questions out, at most four per call, checked by its own check before printing); `context` and
  `remind` print nothing; the product's settings and the root's `.claude/settings.json` no longer register the
  per-prompt reminder (the product's, no session-start context either); a refusal names the question skill (as first
  built, the one beside the hook; since the qa's fixes, the one of the session's project, below).
- `75c191e` feat(skills): `/question` (`workspace/rules/skills/question/SKILL.md`) and its layer `/caw-question`;
  `workspace/rules/questions.md`, pointed at by `workspace/AGENTS.md`, and its layer `.claude/rules/questions.md`,
  pointed at by the root `CLAUDE.md`; every skill, rule and hook text that asked through `AskUserQuestion` names the
  skill (the four layers with the "product first" block kept identical), the language and root-or-global questions
  included; the docs that describe the hook.
- `788dcc0` docs(changelog): the entries, in the group "Question models".
- A fix after the first run of the validations of `/caw-merge`: the effective `AGENTS.md` of an installation that
  turns `questions.md` off kept its pointer line; `rules-config.py` now drops the pointer line of a turned-off rule
  and points the one of a replaced rule at its own file (`fix(scripts)`, with its unit test).
- The fixes of the merge's qa: the refusal names the skill of the session's project (above); `build` accepts a first
  label starting with a markdown marker and reports a `type` that is not a string as an error line; one test builds a
  decision and a confirmation into one call that the check accepts (AC-1); the language scenario asserts
  `/caw-question`; the `AGENTS.md` line on questions names its rule in parentheses, so turning the rule off leaves no
  dangling sentence, with a test of the real `AGENTS.md`.

### Decisions while running

- `context` and `remind` stay as silent modes instead of being removed: an installed workspace not yet updated and a
  `global` copy installed before keep registrations that call them, and an unknown mode would exit 2 there.
- The skill of the refusal is the one the session's project loads (`.claude/skills/question/` or `caw-question/` of
  `CLAUDE_PROJECT_DIR`, else of the input's `cwd`), with an explicit override the maintenance wrapper passes: so the
  user-settings copy names the skill too when it answers first in a workspace, and a skill turned off by the rules
  configuration is never named; outside a workspace or this repository it names none (BR-3). This refines the
  assumed decision on the `global` copy's refusal: in a workspace or this repository it names the skill, which BR-2
  asks for; elsewhere, as assumed, none.
- The maintenance's `context` mode stays only for its once-per-clone root-or-global question, now asked through
  `/caw-question`, with no template appended.
- The second question of the "product first" block (rules of the maintenance's own) was not asked: the request states
  there are none.

### Deviations

- `workspace/scripts/rules-config.py`, outside the request's list, changed so the new pointer line of `AGENTS.md`
  follows the rules configuration like its other references.

### Acceptance criteria

- AC-1: proven by the unit tests: the text `build` makes for each of the five types (English, Portuguese, Spanish)
  passes the hook's check, and two questions come in one call; a live session typing `/question` was not run.
- AC-2: the skill's step 1 says so and stops; pending a live run (a skill is instructions, no automated test).
- AC-3: proven: the product's settings register only the check, `context` and `remind` print nothing (unit tests),
  and the rule is reached from `workspace/AGENTS.md` and the root `CLAUDE.md`.
- AC-4: proven by construction: `/caw-question` runs the product's `build`, and the wrapper has no build of its own
  (scenario test).
- AC-5: proven by a search of `workspace/` and `.claude/`: `AskUserQuestion` remains only in the skill, its rule, the
  pointers to them, the hook and the settings' matchers; the ASSISTED boxes keep their own procedure.

### Checks

- `execute-before-commit.sh` with the base `origin/developer`, then at level 3: the unit tests of
  `ask_question_format` (75), the scenarios of `caw-ask-question-format` (24), `caw-language` (14), and the call sites
  of the changed settings (`caw-session-name`, `usage_log`, the root guard): all passed. The fix: the unit tests of
  `rules_config` (48), passed. The qa's fixes: `ask_question_format` (82), `caw-ask-question-format` (24),
  `caw-language` (`test_unset`), `rules_config` (`AgentsTests`), passed.
- The qa of the merge (effort `high`): no BLOCKER; its two warnings (which skill a refusal names with two copies
  installed or the skill turned off) and its fixes were fixed in the clone.
- The validations of `/caw-merge` (`tests/check.sh --merge`) run on the commit holding this block; their result is in
  the closing board.

- The review of the merge (effort `medium`): APPROVED, no BLOCKER and no WARNING; its two fixes (`/question` in the
  command tables of `workspace/README.md` and `workspace/docs/usage.md`; the texts on what the `global` copy names)
  applied in the clone.

### Warnings

- None.

### Left

- Nothing.
