---
name: new-request
description: "Turn the user's loose ideas, or a plan of /draft-prompt, into a functional request (templates/request.md format), asking only the doubts with no best alternative and listing the rest as assumed decisions; written with its entry in the index in a work clone of custom/ that /merge takes into custom/requests/to-do/ for /request, with a summary on screen; --status lists what exists (--doing, --open, --done, --archive <days>). Use only when the user asks."
argument-hint: "[ideas | plan | path] | --status [--doing | --open | --done | --archive <days>]"
disable-model-invocation: true
model: claude-opus-5-5
effort: high
---

**Immutable behavior.** Every run but `--status` creates a request file (or changes, in the same conversation, the one
it created) in a work branch, recorded in the index in `to-do`. It never starts, runs or implements a request, never
moves one to `doing`, never offers the merge of a plan, and never asks again what a plan already decided with the
person's answers.

Arguments: `$ARGUMENTS`. Starting with `--status`: "Status" below, and nothing else. Otherwise the user's ideas as free text, the path of a file holding them, or a plan of `/draft-prompt` (`custom/plans/planning/<file>`, or its name: `bash scripts/aiwp-cmds.sh index show plan:<name>` gives its path; `.work/clones/<work>/custom/plans/planning/<file>` for one not merged yet); a plan is never required. Empty: ask for the ideas in one line and stop.

1. Read `rules/request-writing.md` in full and follow everything below its `<!-- paste below -->` marker as this command's procedure: ideas or a file are organized first by its "Organize", and a plan follows its own final guidance ("Flow" step 1). Never implement, design how it is built, or delegate here.
2. Delivery: the request carries, right below its title, the line `**Session:** rq-<a>-<b> | rq-<c>-<d>` with two suggestions for the name of the session that runs it, two functional summaries in the person's language, never the first words of the title, and no `**Project:**` or `**State:**` line (`rules/request-writing.md` "Request format"). Always save it in a work clone of `custom/` (a git repo of its own), never in its checkout: each `custom/` path of that file's "Delivery" and "Index" is the clone's, `<clone>/requests/to-do/<yyyy-mm-dd>-<kebab-slug>.md` for the request. The clone: for a plan given in a clone of `custom/` (`.work/clones/<work>/custom/plans/planning/<file>`, a draft not merged yet), that clone, on the draft's branch, so the plan and the request enter together; a session whose work already holds a clone of `custom/` (`.work/clones/<work>/custom`, a request running), that clone, so the request enters with that work's `/merge`, in `to-do`; else, before the first write, `bash scripts/aiwp-cmds.sh open <yyyy-mm-dd>-<kebab-slug> custom --branch docs/<kebab-slug>`, the slug from the subject, with a work folder that does not exist yet and a branch the remote does not hold (`open` refuses one): `-2`, `-3`. A later change in this conversation reuses that clone. `<clone>` is the path `open` prints (`.work/clones/<work>/custom`), and the index script runs on it: `python3 -I -B scripts/index.py --root <clone> <command>` (`<index> <command>` below), wherever that file says `bash scripts/aiwp-cmds.sh index <command>`. Then record it in the index by that file's "Index": `<index> add request <name> <field>=<value>...` with `summary`, `keywords`, `focus`, `subject`, `criticality` (with `criticalityInferred=true` when inferred), `priority` (proposed from the criticality), `type`, `ready`, `round`, `after` and `notWith` (the order `required` or `suggested` asked; the reason of a `required` written in the request, "Depends on"), `plan` and `steps`; from a plan, `<index> move <plan> promoted --request <name>`. Model and effort of each step: `claude-opus-5-5`, `medium`, unless the person confirmed a proposal ("Effort": every proposal, with its one-line reason, in one decision through `/question`; nothing saved or recorded before the answer; `claude-haiku-5-5` never for a step with code; never Fable) or the plan it comes from names them (below). `<index> check` passes before the summary. The first delivery shows the summary of "Delivery", never the whole request unless the user asks for it; later changes follow that file's "Flow" step 11, and a field that changed is written with `<index> set <name> <field>=<value>`.
3. After each save, the first and every later change in this conversation, commit the files of this save alone in the clone, with a message per `rules/git.md` "Commits", scope `requests`: the request (`requests/to-do/<file>`) and `requests/index.json` and, at the first save from a plan, the plan's two paths (`plans/planning/<plan file>`, `plans/promoted/<plan file>`) and `plans/index.json`; `git -C <clone> add -A -- <those paths>`, then `git -C <clone> commit -F <message file> -- <those paths>`, so nothing else in the index goes in. The clone's hooks push the branch; never push by hand. `open`, the index script and these commits are the one exception to the "never run commands" of `rules/request-writing.md` "Role", and nothing else runs. This is the command's checkpoint: it opens no wave and shows no closing board (`rules/git.md` "Waves").
   Profile: the architect (`rules/agents/architect.md`, `rules/models.md` "Profiles"). The ideas are a hypothesis: evaluate them and propose the best solution, even a different one, as improvements `I-n` and decisions the user answers; never impose one, and the request stays functional (`rules/request-writing.md` "Role"). Each step of "Steps and effort" is a `### step<n>:` heading, and its profile, model and effort go only into the index (`rules/request-writing.md` "Effort", `rules/models.md` "Effort of a step"); a step that changes a project or a script names, in the line below its heading, the tests it calls: those of what it changes, never a suite of what it does not change, never `/merge` (`rules/quality.md` "Tests").
4. The user's replies to the questions and improvements continue this command until delivery or cancel; they are not new requests.
   What the plan it comes from already decided, with the person's answers, is never asked again: each answered decision is carried into the request as decided, its free text refining the option chosen, and so are the target, the rules specific to a layer and the efforts its recommendation names; only what is still open is asked, and an assumed decision cites the answer it comes from.
5. Never run the request: every run but `--status` creates a request file (or changes, in the same conversation, the one it created), recorded in `to-do`; it never writes a plan alone, never starts, runs or implements a request, never opens a clone with `--request` and never moves one to `doing`. It reaches `custom/requests/to-do/`, where `/request` finds it, only through `/merge` of the clone, which the person types. The summary's `File:` line is `<clone>/requests/to-do/<file> (saved in English) · Branch: <the branch of the clone>`, and it ends with `➜ Next: /merge, then /request <name>` instead of the `➜ Run:` line.
6. Reply in the person's language (the Claude Code setting `language`, else the language of the conversation): the questions, the improvements and the summary are in it. The request is saved in English; a plan keeps its own language. The summary names the file once, with the language it was saved in.

## Status

`/new-request --status [--doing | --open | --done | --archive <days>]`: what exists, read only. It opens no clone, writes, moves, commits and pushes nothing, and asks nothing.

Run, once per call, from the workspace root, with the same view option the person gave (none for `--status`):

```bash
bash scripts/aiwp-cmds.sh index status [--doing | --open | --done | --archive <days>]
```

Show its standard output as it came, as Markdown outside any code block, so its tables render, with nothing before or after it; never rebuild, reorder, count, relabel, translate or complete it, and run no other index query for the view. The script writes it in the person's language: the wrapper passes the Claude Code setting `language` of the workspace's `.claude/settings.local.json` (Portuguese or Spanish; anything else English), and every label, title, tail and the word `running` come in it; the statuses, summaries, names, paths and commands stay as the index holds them. The one part the model writes is "Changed since last time" of the panel, and only when the person pastes the previous panel: a bold title in the person's language and one line per item added, removed, moved or changed, placed right before "Next to run"; the script never prints it.

Every view starts with one line: the branch of the index and its short sha, the short sha of its remote branch as git holds it (no fetch), and the legend of the traffic light: 🔵 running, 🔴 high, 🟡 medium, 🟢 low, ⚪ no criticality. `--doing`, `--done` and `--archive` end with the line counting the other statuses (requests and plans, the archive left out); the panel has none.

| Call | Shows |
| --- | --- |
| `--status`, `--open` | The pending panel, the active items only (`to-do`, `doing`, `planning`). Per group of `custom/groups.json` (`subject`), in its order, under `### <title>`; the items with no `subject` after them per `focus`, as `(group <focus>)` tables (no groups file: all of them per `focus`). Per group, two Markdown tables under their bold titles, an empty one left out, both with the columns `\| \| Order \| Criticality \| Path \| Summary \|`: **Requests**, the ones in `doing` (`<name> running: session <session>, step <step>, branch <branch>`), then the free ones in the one order of `index next` (`rules/index.md`: round, criticality, priority, their `after`, created, name); **Blocked and pending without a request**, the blocked requests and the plans in `planning`, by criticality and their `after`. The first column is the traffic light (🔵 running, else by criticality); Order counts each table from 1; Criticality is the level, `*` when inferred, `—` with none; Summary is the index's, with what it depends on, what is left to decide and by whom, or `no request`. Then **With you** (the requests with `ready` false, with the date asked), **Dead sessions** (open works whose session no longer runs, with the commands that resume or end them, never run) and, last, **Next to run**: the running ones, the request `index next` gives (of the first it prints for each group, the first in the one order of `rules/index.md`, whatever subject group it sits in) with `/request <name>` in a new session, and the plan of the highest criticality with `/new-request <plan>` (or the architect) |
| `--doing` | One table of the requests in `doing`, with the columns `\| \| Name \| Path \| Summary \| Detail \|`; Detail: the work, `branch`, the clones, the current step and the percent |
| `--done` | One table each of `dev`, `qa` and `main` (delivered, not archived yet), the same columns; Detail: the tag of each repository of its `repos` (`no tag yet`; no `repos`: `no sha recorded`), and the repositories a request in `dev` or `qa` still waits for (`missing:`) |
| `--archive <days>` | Only the archive: the window, then one table of archived and one of dropped items of the last `<days>` days (its `since`), the same columns; Detail: `since`, and `reason` and `by` of a drop |

- A request in `doing` is never offered to run: the panel shows it as running, with its session, step and branch, with no `/request` command; only **Dead sessions** names `/request <name>`, to resume a session that no longer runs, for the person to type.
- The command refuses, in one line on stderr and with nothing on stdout, `--archive` with no days or days that are not a whole number (the whole archive is never listed; it is the one way a skill reads the archive, and only because the person asked), two views at once and an unknown option: show that line as it came and stop.
- Another skill or a test that needs the data reads `index status --json` (a document with `version`), never the text.

## The session name

The first save of this conversation (step 3, the request committed in its clone) names the session after the request,
as `rules/operation-end.md` "The session name" says, right before the summary:
`python3 -I -B scripts/session-rename.py text --kind new-rq <kebab-slug>`, the slug of the request's file (its name
with the date in front left out); it records `<tag>-new-rq-<words>` (`new-rq-<words>` in a workspace with no tag), with `-02`, `-03`... when
another running session holds it. From a plan of `/draft-prompt` written in this same session, the same command moves the name from `<tag>-plan-<words>` to
`<tag>-new-rq-<words>`. Exit 0: the rename trigger. Exit 1 (a session that runs a request, a fix or a release keeps its name: a side request
does not rename it) or 2: no trigger, nothing said. A later save in this conversation
and `--status` rename nothing, and the typed `/new-request` names nothing: the questions before the first save keep the
name the session has. `/merge` of its clone ends the name (`rules/skills/merge/SKILL.md` "Plans and requests").

## The end of the operation

@rules/operation-end.md

The flow probe, at the end of each operation below:

- `request-add request:<name>`, at the first save: `--root <clone>`, the sha of that save's commit, the clone's branch.
- `plan-promote plan:<plan> --request <name>`, at the first save from a plan: the same `--op` run, the same sha and branch (one commit holds both).

The footer: `--work .work/clones/<work>`, the work of its clone of `custom/`; with none, `--status` or a drop: `--this-session`.
