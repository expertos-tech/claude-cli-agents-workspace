---
name: new-request
description: "Turn the user's loose ideas, or a plan of /draft-prompt, into a functional request (templates/request.md format), asking only the doubts with no best alternative and listing the rest as assumed decisions; written with its entry in the index in a work clone of custom/ that /merge takes into custom/requests/to-do/ for /request, with a summary on screen; --status lists what exists (--doing, --open, --done, --archive <days>). Use only when the user asks."
argument-hint: "[ideas | plan | path] | --status [--doing | --open | --done | --archive <days>]"
disable-model-invocation: true
model: claude-opus-5-5
effort: high
---

Arguments: `$ARGUMENTS`. Starting with `--status`: "Status" below, and nothing else. Otherwise the user's ideas as free text, the path of a file holding them, or a plan of `/draft-prompt` (`custom/plans/planning/<file>`, or its name: `bash scripts/aiwp-cmds.sh index show plan:<name>` gives its path; `.work/clones/<work>/custom/plans/planning/<file>` for one not merged yet); a plan is never required. Empty: ask for the ideas in one line and stop.

1. Read `rules/request-writing.md` in full and follow everything below its `<!-- paste below -->` marker as this command's procedure: ideas or a file are organized first by its "Organize", and a plan follows its own final guidance ("Flow" step 1). Never implement, design how it is built, or delegate here.
2. Delivery: the request carries, right below its title, the line `**Session:** rq-<a>-<b> | rq-<c>-<d>` with two suggestions for the name of the session that runs it, and no `**Project:**` or `**State:**` line (`rules/request-writing.md` "Request format"). Always save it in a work clone of `custom/` (a git repo of its own), never in its checkout: each `custom/` path of that file's "Delivery" and "Index" is the clone's, `<clone>/requests/to-do/<yyyy-mm-dd>-<kebab-slug>.md` for the request. The clone: for a plan given in a clone of `custom/` (`.work/clones/<work>/custom/plans/planning/<file>`, a draft not merged yet), that clone, on the draft's branch, so the plan and the request enter together; else, before the first write, `bash scripts/aiwp-cmds.sh open <yyyy-mm-dd>-<kebab-slug> custom --branch docs/<kebab-slug>`, the slug from the subject, with a work folder that does not exist yet and a branch the remote does not hold (`open` refuses one): `-2`, `-3`. A later change in this conversation reuses that clone. `<clone>` is the path `open` prints (`.work/clones/<work>/custom`), and the index script runs on it: `python3 -I -B scripts/index.py --root <clone> <command>` (`<index> <command>` below), wherever that file says `bash scripts/aiwp-cmds.sh index <command>`. Then record it in the index by that file's "Index": `<index> add request <name> <field>=<value>...` with `summary`, `keywords`, `focus`, `criticality`, `priority` (proposed from the criticality), `type`, `ready`, `round`, `after` and `notWith` (the order `required` or `suggested` asked; the reason of a `required` written in the request, "Depends on"), `plan` and `steps`; from a plan, `<index> move <plan> promoted --request <name>`. Model and effort of each step: `claude-opus-5-5`, `medium`, unless the person confirmed a proposal ("Effort": every proposal, with its one-line reason, in one question in the decision format; nothing saved or recorded before the answer; `claude-haiku-5-5` never for a step with code; never Fable). `<index> check` passes before the summary. The first delivery shows the summary of "Delivery", never the whole request unless the user asks for it; later changes follow that file's "Flow" step 11, and a field that changed is written with `<index> set <name> <field>=<value>`.
3. After each save, the first and every later change in this conversation, commit the files of this save alone in the clone, with a message per `rules/git.md` "Commits", scope `requests`: the request (`requests/to-do/<file>`) and `requests/index.json` and, at the first save from a plan, the plan's two paths (`plans/planning/<plan file>`, `plans/promoted/<plan file>`) and `plans/index.json`; `git -C <clone> add -A -- <those paths>`, then `git -C <clone> commit -F <message file> -- <those paths>`, so nothing else in the index goes in. The clone's hooks push the branch; never push by hand. `open`, the index script and these commits are the one exception to the "never run commands" of `rules/request-writing.md` "Role", and nothing else runs. This is the command's checkpoint: it opens no wave and shows no closing board (`rules/git.md` "Waves").
   Profile: the architect (`rules/agents/architect.md`, `rules/models.md` "Profiles"). The ideas are a hypothesis: evaluate them and propose the best solution, even a different one, as improvements `I-n` and decisions the user answers; never impose one, and the request stays functional (`rules/request-writing.md` "Role"). Each step of "Steps and effort" is a `### step<n>:` heading, and its profile, model and effort go only into the index (`rules/request-writing.md` "Effort", `rules/models.md` "Effort of a step"); a step that changes a project or a script names, in the line below its heading, the tests it calls: those of what it changes, never a suite of what it does not change, never `/merge` (`rules/quality.md` "Tests").
4. The user's replies to the questions and improvements continue this command until delivery or cancel; they are not new requests.
5. Never run the request. It reaches `custom/requests/to-do/`, where `/request` finds it, only through `/merge` of the clone, which the person types. The summary's `File:` line is `<clone>/requests/to-do/<file> (saved in English) · Branch: <the branch of the clone>`, and it ends with `➜ Next: /merge, then /request <name>` instead of the `➜ Run:` line.
6. Reply in the person's language (the Claude Code setting `language`, else the language of the conversation): the questions, the improvements and the summary are in it. The request is saved in English; a plan keeps its own language. The summary names the file once, with the language it was saved in.

## Status

`/new-request --status [--doing | --open | --done | --archive <days>]`: what exists, read only. It opens no clone, writes, moves, commits and pushes nothing, and asks nothing.

Run, once per call, from the workspace root, with the same view option the person gave (none for `--status`):

```bash
bash scripts/aiwp-cmds.sh index status [--doing | --open | --done | --archive <days>]
```

Show its standard output as it came, in one `text` code block, with at most one line before it in the person's language; never rebuild, reorder, count, relabel, translate or complete it, and run no other index query for the view. The command builds each view below, every datum with its source in brackets, and ends it with the line counting the other statuses (requests and plans, the archive left out); `--status` ends with `➜ Run: /request <name>`, the first of `next`.

| Call | Shows |
| --- | --- |
| `--status` | The requests in `to-do`, by group (`focus`; none: `-`), in the order of `next`, the first of each group marked `next`; then the ones of the group `next` leaves out, each with why |
| `--doing` | The requests in `doing`: `summary`, `branch`, the work and its clones, the current step and the percent |
| `--open` | `to-do` and `doing`, by group |
| `--done` | `dev`, `qa` and `main`, one block each (delivered, not archived yet), with the tag of each repository of its `repos` (`no tag yet`; no `repos`: `no sha recorded`), and the repositories a request in `dev` or `qa` still waits for (`missing:`) |
| `--archive <days>` | Only the archive: what was archived or dropped in the last `<days>` days (its `since`), with `reason` and `by` of a drop |

- A request in `doing` is never offered to run: the command shows it as `<name> in progress: <work>` (no work records it: `<name> in progress: no open work`), with no `/request` command.
- The command refuses, in one line on stderr and with nothing on stdout, `--archive` with no days or days that are not a whole number (the whole archive is never listed; it is the one way a skill reads the archive, and only because the person asked), two views at once and an unknown option: show that line as it came and stop.
- Another skill or a test that needs the data reads `index status --json` (a document with `version`), never the text.

## The flow probe

At the end of each operation below, once its commit is pushed, run `python3 -I -B scripts/flow-probe.py --root <data root> --skill /new-request --op <operation> <kind>:<name> --sha <sha> --branch <branch>` (`--help`: the options, the place, the seven checks and the board; several operations of one reply: one run, one `--op` each) and show its `FLOW PROBE` board as printed, in one `text` code block, right before the warnings board, the closing board or the summary, which stay the last thing of the reply; always. It only reads (and fetches): a check that fails never stops this skill nor changes what it does next, and never becomes a warning: it stays in the board, for `/bug-report`.

- `request-add request:<name>`, at the first save: `--root <clone>`, the sha of that save's commit, the clone's branch.
- `plan-promote plan:<plan> --request <name>`, at the first save from a plan: the same `--op` run, the same sha and branch (one commit holds both).

## The footer

The footer of the execution record closes it: right before its warnings board, closing board, summary or last reply, which stays the last thing of the reply (after the `FLOW PROBE` board where there is one), always, with the usage log on or off, run `python3 -I -B scripts/run-record.py footer --root . --work .work/clones/<work>` (the work of its clone of `custom/`; with none, `--status` or a drop: `--this-session`) and show what it prints, as printed, in one `text` code block: the runs per test level with each duration and the total, the attempts of each failing test until it passed, the failures by class and the subagents with model and effort (`--help`). The commands of a work run through that record: `bash scripts/aiwp-cmds.sh run <work>/<clone> [--level 1|2|3] [--class <class>] -- <command>`. Record each subagent as it is launched: `python3 -I -B scripts/run-record.py agent --root . [--clone <the clone it works in>] --type <agent> --model <model> --effort <effort>`.

With the usage log on (the file `.work/usage-log/on` exists), the operation report too, `python3 -I -B scripts/operation-report.py` (`--help`): `phase start --operation /new-request` as the skill begins and `phase <n>` at each numbered step it runs; at its end, before the footer, `report --operation /new-request`, then one background subagent (model `claude-sonnet-5-5`, effort `medium`), given only the line `report` printed, that writes the line of diagnosis with `diagnose` and does nothing else.
