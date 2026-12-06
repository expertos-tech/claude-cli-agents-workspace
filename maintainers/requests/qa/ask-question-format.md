# Feature: the decision format of every question

**Project:** claude-cli-agents-workspace

This prompt is a development environment; our only concern is the security of the data.

**State:** ready. **Where it runs:** a work clone of this repository; it changes the product (`workspace/`) and the
maintenance (`.claude/`, `tests/`). Source: the owner, 2026-12-04, from a hook of their own (a reference script
`ask-question-format.py` with its README, kept outside the repository; the owner gives its folder when the request
starts).

## 1. Objective

Every question Claude asks with `AskUserQuestion` follows one decision format, so the person decides from the problem, a
real example, the alternatives with their result and a recommendation. The product ships it in every installed
workspace; a maintainer of this repository chooses, once per clone, to have it at the repository root or in every
Claude Code session of the machine.

## 3. Business rules

- BR-1: The format of the question text, each title alone on its line, a blank line before each title from the second,
  text right below each title: `Problem identified`, `Example` (a real case: data, file, command or value),
  `Alternatives` (at least two, each a line `<name>: <what it is>` followed by a line `Result: <what happens>`; the
  name is the option's label), `Recommendation` (`<alternative>, because <reason>`), `Decision` (the question, ending in
  `?`). An optional one-line context may come first. The recommended option comes first, with `(Recommended)` in its
  label, and matches the Recommendation.
- BR-2: Three moments: at session start (startup, resume, clear, compact, fork) the format and its template go into the
  context; on each prompt of the person a one-line reminder; before each `AskUserQuestion` a question out of the format
  is refused with the reason and the template, so Claude rewrites it.
- BR-3: The hook's texts are in English; they tell Claude to show the titles and the question in the person's preferred
  language (the Claude Code setting `language`, else the language of the conversation). The titles are recognized in
  English, Portuguese and Spanish (`Problema identificado`, `Exemplo`, `Alternativas`, `Recomendação`, `Decisão` and
  their Spanish forms), case and accents ignored; a preferred language outside these three uses the English titles
  (assumed decision).
- BR-4: The questions whose form a product procedure already defines keep it and are not refused: the boxes of the
  `assisted` mode, the checkbox selections of `/run-tools` and `/import-workspace`, and the same at the maintenance root
  (assumed decision).
- BR-5: An internal error of the hook lets the question pass: it gates the form of Claude's own questions, never what
  the person asked.
- BR-6: Product: the hook is part of the workspace and registered in the workspace's own Claude Code settings only, so
  every session of an installed workspace has it from its start (`aiwp new`, `aiwp update`). The product never writes
  the person's user settings (`~/.claude`) for it.
- BR-7: Maintenance: in a clone of this repository with no choice recorded yet, the session asks the maintainer once,
  first, where to install it: at the repository root (sessions started here) or global (the user settings of the
  machine, every Claude Code session). The answer is recorded in a git-ignored file of the clone and never asked again;
  each choice installs from `workspace/`, the same hook the product ships, and a global install keeps the other user
  settings intact.
- BR-9: The refusal of BR-2 stays (the owner's decision, 2026-12-04). `workspace/rules/security.md` gains a line: a gate
  on the form of Claude's own questions is not a validator of the person's work; it refuses nothing the person asked,
  only returns the question to be rewritten, and fails open (BR-5). The closed list of hard rules stays as it is.
- BR-8: Installed at more than one scope (global and a workspace or the root), each moment acts once per session: no
  doubled template, reminder or refusal (assumed decision).

## 4. Acceptance criteria

- AC-1: Given an installed workspace, when a session starts, then its context holds the template, and each prompt adds
  the reminder.
- AC-2: Given a session of an installed workspace, when Claude calls `AskUserQuestion` with a question missing a title,
  out of order, with a title glued to the previous text or with fewer than two alternatives with their result, then it
  is refused naming what is wrong, with the template; the same question in the format passes, in English, Portuguese or
  Spanish titles.
- AC-3: Given the `assisted` mode on, or `/run-tools`, when its box or selection is asked, then it is not refused.
- AC-4: Given an installed workspace, when it is installed or updated, then `~/.claude/settings.json` and `~/.claude/`
  are unchanged.
- AC-5: Given a fresh clone of this repository, when the first session starts, then it asks root or global before
  anything else; answered, the next session does not ask, and the chosen scope works (AC-1, AC-2 at that scope).
- AC-6: Given the hook global and in a workspace, when a session of that workspace starts and asks, then the template,
  the reminder and a refusal each appear once.
- AC-7: Given a hook input it cannot read, when the hook runs, then the question passes.

## 7. Out of scope

- A switch to turn the format off in the custom layer (`custom/rules-config.json`): declined (I-1).
- A product command that installs the hook in the user settings.

## 11. Steps and effort

| Step | Profile | Effort | Why |
| --- | --- | --- | --- |
| 1. The hook in the product: format, three moments, exemptions, project-scope registration | developer | high | a hook that refuses a tool |
| 2. The maintainer's choice, root or global, and the single run across scopes | developer | high | writes the user settings of the machine |

The subagents of each step run with the step's effort, passed in the call.

## Assumed decisions

- Open: titles in a language other than English, Portuguese, Spanish. Decided: English titles. Reason: the hook cannot
  recognize every language.
- Open: product procedures with a question form of their own. Decided: kept, not refused (BR-4). Reason: the hook would
  refuse the `assisted` boxes and the checkbox selections.
- Open: the hook at two scopes. Decided: each moment once per session (BR-8). Reason: a global install on a machine
  that also runs a workspace.
- Open: acceptance criteria. Decided: AC-1 to AC-7, derived from the BRs. Reason: the ideas bring only the rules.

## Authorizations

- Authorized: when the maintainer chooses global, writing `~/.claude/settings.json` and a copy of the hook under
  `~/.claude/`, outside the repository. Reason: the owner's choice for this machine, "global only".

## At the end

On this machine, answer the maintainer's question with global: the hook only in the user settings, not at the root.

---

## Execution — 2026-12-06, merged into developer at the sha of this merge

### Done, by step

1. The hook in the product (1af5179, 7777d0b): `workspace/scripts/ask-question-format.py` with the modes `context`
   (SessionStart: startup, resume, clear, compact, fork), `remind` (UserPromptSubmit) and `check` (PreToolUse of
   `AskUserQuestion`, a refusal with the reason and the template); the titles in English, Portuguese and Spanish, case
   and accents ignored; the exemptions; fail open; registered in `workspace/rules/agents/settings.json` only; its unit
   tests in `workspace/scripts/tests/test_ask_question_format.py`; the line of BR-9 in `workspace/rules/security.md`;
   the docs (`workspace/scripts/README.md`, `workspace/README.md`, `docs/hooks.md`).
2. The maintainer's choice (dbd6056, 7f3e545): `tests/caw-ask-question-format.py`, registered in the root
   `.claude/settings.json`: with no choice, the session start asks root or global in the decision format; `set root`
   runs the product hook from `workspace/`; `set global` copies it to `~/.claude/hooks/` (a different file there kept
   once as `.bak`) and registers the three moments in `~/.claude/settings.json`, keeping every other key, with a
   backup and an atomic write; the choice in the git-ignored `.claude/ask-question-format.local` of the main root (a
   work clone reads it there); `show`. Its 20 scenarios in `tests/test-caw-ask-question-format.py`, run by
   `tests/check.sh`. The single run across scopes (BR-8) is a claim per session, event and key (`tool_use_id` for
   the refusal) in a private temp folder.

### Decisions taken while running

- BR-4 exemptions by shape: a question whose option preview holds the `ASSISTED` box, and a `multiSelect` question
  with the header `Tools` (`/run-tools`) or `Round` (`/import-workspace`); both skills now name those headers.
- The `Decision` line ends in `?`, `？` or `؟`.

### Deviations

- "At the end" (answer global on this machine): not done in the work. The install command
  `python3 -I -B tests/caw-ask-question-format.py set global` was refused by the session's permission classifier, and
  the script exists at the root only after this merge: the owner runs it at the root.

### Acceptance criteria

- AC-1: proven. A headless session of a test installation had the template in its context at start; the reminder by
  the unit tests and its registration, checked in the installed `.claude/settings.json`.
- AC-2: proven. An interactive session of a test installation (pty) got the refusal with the reason and the template;
  each defect (missing title, order, glued title, fewer than two alternatives with a Result) and the English,
  Portuguese and Spanish titles by unit tests.
- AC-3: proven. In the same session the `ASSISTED` box and a `multiSelect` selection passed; `/run-tools` and
  `/import-workspace` headers by unit tests.
- AC-4: proven by `tests/test-install.sh` (b04832e, ff6c725): the hook registered in the workspace, no
  `ask-question-format` anywhere under the installation's `~/.claude`.
- AC-5: proven by scenarios (asks first, recorded, not asked again, each scope acts); the real global install on this
  machine pending (Deviations).
- AC-6: proven by unit tests and a scenario (two scopes, each moment once; a stale claim taken over; old claims
  pruned); not in a live session.
- AC-7: proven by unit tests (unreadable input, any error: the question passes).

### Checks

- `bash tests/check.sh --base origin/developer --i18n-pending`: all PASS (repo-terms SKIP: no terms list).
- `bash tests/test-install.sh` (`/caw-test-install`): PASS.

### Warnings

- Stage board: W-1 fix in b04832e and ff6c725 (AC-4 proven by the test installation), W-2 fix in 4ac5881 (the
  `multiSelect` exemption only for the headers `Tools` and `Round`).
- Merge board: W-1 fix in 4b51db6 (the first option carries `(Recommended)`, matched in English, and starts the
  Recommendation), W-2 fix in 4b51db6 (one context line at most), W-3 accept (an identical prompt within 30 s gets no
  second reminder), W-4 fix in 4b51db6 (without `tool_use_id` the claim stands 30 s), W-5 fix in a8bb251 (the root
  names an outdated global copy), W-6 fix in 4b51db6 (the L-n question of `/import-workspace` exempt by its header
  `Link`, single choice), W-7 fix in a8bb251 (root or global right after the language question).

### Left

- The owner runs `python3 -I -B tests/caw-ask-question-format.py set global` at the root after the merge.
