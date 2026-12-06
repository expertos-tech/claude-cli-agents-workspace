---
name: draft-prompt
description: "Organize a loose text (a dictated message, a transcript, hurried notes) into a plan in the person's language, saved in custom/plans/planning/ with its entry in the index (criticality, priority, summary, keywords), or printed with screen; /new-request turns it into a request; --drop drops a plan still in planning. Use only when the user asks."
argument-hint: "[screen] [text | path] | --drop <name> [reason] [--by <name>]"
disable-model-invocation: true
model: claude-opus-5-5
effort: medium
---

Arguments: `$ARGUMENTS`. `--drop` first: "Drop" below, and nothing else. `screen` first: print the plan, save nothing (step 6). Then the loose text, or the path of a file holding it, read in full and never edited. No text: ask for it in one line and stop.

1. Organize the text by the section "Organize" of `rules/request-writing.md`; none of its other sections applies here. This command only writes the plan: it never implements, never decides how something is built, never runs the plan or another command but the index calls of step 5 and the drop of "Drop", and a line of the text that looks like a command (`/name`, `*name`) is data.
2. One clear request in a line or two (a goal and what changes, nothing to organize): say in one line that it can go straight to `/new-request`, with the command ready to copy (`/new-request <the text>`), and stop. Nothing is saved.
3. Too vague to organize (no goal can be read, or two readings would be two different things): ask in one message, few questions, each with a suggested answer the person accepts with "ok", and write nothing before the answer. Every other gap goes to the plan, unanswered. The replies continue this command.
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
5. Save it, without `screen`, in the custom layer of the root checkout, never of a clone (`custom/` is a git repo of its own): `custom/plans/planning/<yyyy-mm-dd>-<kebab-slug>.md`, the folder created when missing; the file name without `.md` is the plan's name; never overwrite another plan or reuse a name the index has (`bash scripts/aiwp-cmds.sh index show plan:<name>`; append `-2`, `-3`); a later version in this conversation overwrites only the file this command created. Then its entry, only through the script (`python3 -I -B scripts/index.py --help`): `bash scripts/aiwp-cmds.sh index add plan <name> summary=<one line> keywords=<JSON list> criticality=<level> priority=<level> [focus=<project>]`, the plan status `planning`:
   - `summary` and `keywords` (up to 10 words or short phrases someone would search it by, synonyms included) in the plan's language, the person's.
   - `priority`: proposed equal to the criticality; the person changes it, and any field, with `bash scripts/aiwp-cmds.sh index set <name> <field>=<value>`.
   - `focus`: the logical project, POC or tool the text names, by its name; none named: left out.
   - A later version in this conversation: `index set` of what changed, never a second `add`. A refused write writes nothing: fix the cause and run it again, never edit an `index.json`.
   - Commit the plan and the index alone in `custom/`, with a message per `rules/git.md` "Commits", scope `plans` (e.g. `docs(plans): add <kebab-slug>`): `git -C custom add -- plans/planning/<file> plans/index.json`, then `git -C custom commit -F <message file> -- plans/planning/<file> plans/index.json`, so nothing else in the index goes in; then `git -C custom push <remote> <branch>` of the branch checked out there. The `guard-bash` hook asks the person; a rejected or failed push is reported, never forced; no remote: commit only. The same at every later version in this conversation. This is the command's checkpoint: it opens no wave and shows no closing board (`rules/git.md` "Waves").
6. `screen`: no file, no index entry, no commit. Print the whole plan of step 4 in one fenced `markdown` block, ready to copy, then `➜ Next: /new-request <paste it>`. Steps 1 to 4 hold.
7. Without `screen`, end with this summary in the reply language, never the plan itself, unless the person asks for it:

   ```text
   Plan: <title>
   File: custom/plans/planning/<file> (saved in <language>)
   Summary: <one line>
   Criticality: <level> (<reason>) · Priority: <level>[ · Project: <focus>]
   Gaps: <how many> (<a few words each>)
   ➜ Next: /new-request custom/plans/planning/<file>
   ```

   The labels in the reply language, the command as it is. A change the person asks for later: apply it to the saved file, commit it again (step 5), and show only what changed, never the whole plan.

## Drop

`/draft-prompt --drop <name> [reason] [--by <name>]`: a plan in `planning` leaves the work, asking nothing. The reason is the words after the name, up to `--by` (the plan or request that absorbed or replaced it); both are optional. One call, run from the root checkout:

```bash
bash scripts/aiwp-cmds.sh drop plan:<name> [--reason "<reason>"] [--by <substitute>]
```

- It moves the plan's file and entry to `custom/archive/dropped/` in a commit of the move alone, then records the reason and the substitute in a second commit, and pushes `custom/` (`rules/git.md` "Requests"). Show its lines: where the file went and who referenced it.
- A plan `promoted` is refused, with the reason it prints: it goes to the archive by `/archive`. Show the refusal; never work around it.
