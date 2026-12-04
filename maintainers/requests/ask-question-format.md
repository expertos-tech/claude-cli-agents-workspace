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

## Open questions

- The refusal before `AskUserQuestion` is a refusal outside the closed list of hard rules of
  `workspace/rules/security.md`. Suggested: keep it, and add to that rule that a gate on the form of Claude's own
  questions is not a validator of the person's work (it refuses nothing the person asked, only returns the question to
  be rewritten, and fails open); the closed list stays as it is. The alternative: no refusal, only the template and the
  reminder.

## At the end

On this machine, answer the maintainer's question with global: the hook only in the user settings, not at the root.
