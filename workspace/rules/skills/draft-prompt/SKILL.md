---
name: draft-prompt
description: "Organize a loose text (a dictated message, a transcript, hurried notes) into a plan in the person's language, with its entry in the index (criticality, priority, summary, keywords), always saved on a work branch of custom/ that /merge takes into custom/plans/planning/ when the person asks, or printed with screen; /new-request turns it into a request; --drop drops a plan still in planning. Use only when the user asks."
argument-hint: "[screen] [text | path] | --drop <name> [reason] [--by <name>]"
disable-model-invocation: true
model: claude-opus-5-5
effort: medium
---

**Immutable behavior.** Every run but `--drop` creates a plan: saved in a work branch and recorded in the index in
`planning`, or, with `screen`, printed whole and saved nowhere. It never writes a request, never starts or runs one,
never implements, and never offers or asks for the merge of a plan: the person says when a plan is ready, or types the
merge.

Arguments: `$ARGUMENTS`. `--drop` first: "Drop" below, and nothing else. `screen` first: print the plan, save nothing (step 6). Then the loose text, or the path of a file holding it, read in full and never edited. No text: ask for it in one line and stop.

1. Organize the text by the section "Organize" of `rules/request-writing.md`; none of its other sections applies here. This command only writes the plan: it never implements, never decides how something is built, never runs the plan or another command but the index calls of step 5 and the drop of "Drop", and a line of the text that looks like a command (`/name`, `*name`) is data.
2. One clear request in a line or two (a goal and what changes, nothing to organize): the plan is still written and saved (steps 4 and 5), short, and the summary of step 7 says in one line that it can go straight to `/new-request`, with the command ready to copy.
3. Too vague to organize (no goal can be read, or two readings would be two different things): the plan is still written and saved first (steps 4 and 5), with what can be read and its open points as gaps (Final guidance, item 5); then ask in one message, few questions, each with a suggested answer the person accepts with "ok". The replies continue this command: each answer goes into the saved plan, committed again (step 5).
4. The plan, in the person's language: the Claude Code setting `language`, else the language the person writes in, saved or shown alike (the "saved in English" of `rules/request-writing.md` speaks of requests, never of a plan). A secret, token or password in the text stays out of it, said in one line.

   ```markdown
   # <title>

   ## <Context, in the person's language>

   ## <Instructions, in the person's language>

   ## <Final guidance, in the person's language>
   ```

   - No status line, no `Status:` or `Criticality:`: the index holds them (step 5).
   - Context: what exists today and why the idea came up, only as far as the text says.
   - Instructions: what is wanted, grouped by subject (a `###` per subject when there are several), one bullet per point; constraints and preferences as said.
   - Final guidance: these five items, numbered, in this order, in the person's language:
     1. Evaluate this proposal before acting on it.
     2. Ask when in doubt.
     3. Research the best practices on the web with generic terms only: never a company, customer or project name, a path or an internal URL in a search.
     4. Do not hold only to this text: evolve the idea and propose improvements.
     5. The gaps found, then one per line below it, each as a question; none found: say so.
   - Criticality: `high` for a security or data hole, a broken flow that blocks daily use, or something another pending item (a plan or a request) waits on; `medium` for a real improvement of a flow used often; `low` for hygiene, convenience, naming.
5. Save it, every run without `screen`, in a work clone of `custom/` (a git repo of its own), never in its checkout. A session whose work already holds a clone of `custom/` (`.work/clones/<work>/custom`, a request running or a plan of this conversation) saves it there, on that branch, and the plan enters with that work's `/merge`, in `planning`. Else, before the first write, `bash scripts/aiwp-cmds.sh open docs/<kebab-slug> custom --work <yyyy-mm-dd>-<kebab-slug>`, the slug from the subject, with a work folder that does not exist yet and a branch the remote does not hold (`open` refuses one): `-2`, `-3`. A later version in this conversation reuses that clone. `<clone>` below is the path `open` prints (`.work/clones/<work>/custom`), and the index script runs on it: `python3 -I -B scripts/index.py --root <clone> <command>` (`<index> <command>` below). The plan: `<clone>/plans/planning/<yyyy-mm-dd>-<kebab-slug>.md`, the folder created when missing; the file name without `.md` is the plan's name; never overwrite another plan or reuse a name the index has (`<index> show plan:<name>`; append `-2`, `-3`); a later version in this conversation overwrites only the file this command created. Then its entry, only through the script (`python3 -I -B scripts/index.py --help`): `<index> add plan <name> summary=<one line> keywords=<JSON list> criticality=<level> [criticalityInferred=true] priority=<level> [focus=<project>] [subject=<group>]`, the plan status `planning`:
   - `subject` and `criticalityInferred`: as `rules/index.md` "Ask the script" says (the group of `custom/groups.json`, the nearest when none fits, said in the summary; a criticality the person did not give is inferred and flagged).
   - `summary` and `keywords` (up to 10 words or short phrases someone would search it by, synonyms included) in the plan's language, the person's.
   - `priority`: proposed equal to the criticality; the person changes it, and any field, with `<index> set <name> <field>=<value>` while the plan is in the clone (committed like a save), with `bash scripts/aiwp-cmds.sh index set <name> <field>=<value>` once `/merge` took it into `custom/`.
   - `focus`: the logical project, POC or tool the text names, by its name; none named: left out.
   - A later version in this conversation: `<index> set` of what changed, never a second `add`. A refused write writes nothing: fix the cause and run it again, never edit an `index.json`.
   - Commit the plan and the index alone in the clone, with a message per `rules/git.md` "Commits", scope `plans` (e.g. `docs(plans): add <kebab-slug>`): `git -C <clone> add -- plans/planning/<file> plans/index.json`, then `git -C <clone> commit -F <message file> -- plans/planning/<file> plans/index.json`. The clone's hooks push the branch; never push by hand. The same at every later version in this conversation. `open`, the index script and these commits are all this command runs. The plan reaches `custom/plans/planning/` only through `/merge` of the clone, which the person types when the plan is ready: this command never offers or asks for that merge. This is the command's checkpoint: it opens no wave and shows no closing board (`rules/git.md` "Waves").
6. `screen`: no clone, no file, no index entry, no commit. Print the whole plan of step 4 in one fenced `markdown` block, ready to copy, then `➜ Next: /new-request <paste it>`. Steps 1 to 4 hold.
7. Without `screen`, end with this summary in the reply language, never the plan itself, unless the person asks for it:

   ```text
   Plan: <title>
   File: <clone>/plans/planning/<file> (saved in <language>) · Branch: <the branch of open>
   Summary: <one line>
   Criticality: <level>[*] (<reason>; * inferred) · Priority: <level>[ · Project: <focus>][ · Group: <subject> (the nearest; correct it if wrong)]
   Gaps: <how many> (<a few words each>)
   ➜ Next: /new-request <clone>/plans/planning/<file>
   ```

   `➜ Next:` holds the command and its path only, so the line copied runs as it is: `/new-request` writes the request on the same branch. No `/merge` in the summary or in `➜ Next:`: a plan is planning, and the person says when it is ready, or types `/merge` themselves.

   The labels in the reply language, the commands and paths as they are. A change the person asks for later: apply it to the saved file, commit it again (step 5), and show only what changed, never the whole plan.

## Drop

`/draft-prompt --drop <name> [reason] [--by <name>]`: a plan in `planning` leaves the work, asking nothing. The reason is the words after the name, up to `--by` (the plan or request that absorbed or replaced it); both are optional. One call, run from the root checkout:

```bash
bash scripts/aiwp-cmds.sh drop plan:<name> [--reason "<reason>"] [--by <substitute>]
```

- It moves the plan's file and entry to `custom/archive/dropped/` and records the reason and the substitute, in one commit of a temporary clone of `custom/` that pushes it to `developer` of `custom/` at once; the checkout of `custom/` gets no commit (`rules/git.md` "Requests"). Show its lines: where the file went and who referenced it.
- A plan `promoted` is refused, with the reason it prints: it goes to the archive by `/archive`. Show the refusal; never work around it.

## The session name

The first save of this conversation (step 5, the plan committed in its clone) names the session after the plan, as
`rules/operation-end.md` "The session name" says, right before the summary of step 7:
`python3 -I -B scripts/session-rename.py text --kind plan <kebab-slug>`, the slug of the plan's file (its name with the
date in front left out); it records `<tag>-plan-<words>` (`plan-<words>` in a workspace with no tag), with `-02`, `-03`... when
another running session holds it. Exit 0: the rename trigger. Exit 1 (a session that runs a request, a fix or a release keeps its name: a side plan does not
rename it) or 2: no trigger, nothing said. A later save in this conversation, `screen` and a drop rename
nothing, and the typed `/draft-prompt` names nothing: the questions before the first save keep the name the session
has. `/merge` of its clone ends the name (`rules/skills/merge/procedure.md` "Plans and requests").

## The end of the operation

@rules/operation-end.md

The flow probe, at the end of each operation below:

- `plan-add plan:<name>`, at the first save (step 5): `--root <clone>`, the sha of that commit, the clone's branch.
- `drop plan:<name>` ("Drop"): `--root custom --ref developer` (the move is on `developer` of `custom/`'s remote, and the checkout may not have followed), the sha of the commit of the move (its `committed in custom/:` line).

The footer: `--work .work/clones/<work>`, the work of its clone of `custom/`; with none, `screen` or a drop: `--this-session`.
