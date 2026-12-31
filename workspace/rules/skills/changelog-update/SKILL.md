---
name: changelog-update
description: "Number the groups of ## [Unreleased] of a changelog into dated version sections, in the normal flow: no promotion, no tag. A work clone per repository, a request in doing listing the versions it includes, the file checked, then /merge. Use only when the user asks."
argument-hint: "[<project>... | custom]"
disable-model-invocation: true
model: claude-opus-5-5
effort: medium
---

**MANDATORY, AUTHORIZED BY THE PERSON:** while it runs, this skill writes released version sections by hand: it numbers the groups of `## [Unreleased]` and dates them, which `rules/docs.md` "CHANGELOG.md" otherwise leaves to the flow's scripts at a promotion. That exception covers only the numbering of the backlog and ends with the skill; every other rule holds, and nothing is promoted, tagged or published.

Arguments: `$ARGUMENTS`. Each one a repository of `projects/` as `bash scripts/aiwp-cmds.sh open` takes it (`billing-api`, `acme/billing-web`), or `custom` for the custom layer; the changelog is the `CHANGELOG.md` at the root of each. None: the candidates are `custom/` and every repository `bash scripts/aiwp-project-state.sh` lists (`<path>: ...`, one per line); step 1 runs on each, and one selection through `/question` lists those whose `Unreleased` holds a group, with the versions each would get; the person ticks the ones to number. A repository with no `CHANGELOG.md` is left out, said in one line.

The engine is `scripts/changelog-update.py` (`python3 -I scripts/changelog-update.py --help`): the numbering, the dates, the mark left in `Unreleased` and the check are its, never written by the model. It reads only the group form (`### <title> (minor)` or `(patch)`); it never sizes a group (the size is the one `/merge` wrote) and never changes the major.

1. **What it would number**, read only, for each repository, before anything is opened: its base branch, `python3 -I scripts/git-flow.py base docs/changelog-update-<yyyy-mm-dd>` (`developer`), fetched (`git -C <repo> fetch -q origin`), then `python3 -I scripts/changelog-update.py number --repo <repo> --at origin/<base> --json CHANGELOG.md`. Exit 3 (nothing to number): that one is left out. Exit 1: show its `refused:` line (an `Unreleased` in the category form, a cycle in QA still open, a form it cannot read) and leave it out. None left: say that there is nothing to number, open nothing, write and commit nothing, and stop.
2. **The request**, before the clone: the name `changelog-update-<yyyy-mm-dd>` (`-2`, `-3`... when the index has it: `bash scripts/aiwp-cmds.sh index show request:<name>` exit 2 is free), written to `custom/requests/to-do/<name>.md` in the short form of `rules/request-writing.md` "Request format" (`adjustment`), in English:

   ```markdown
   # Changelog update <yyyy-mm-dd>

   **Session:** rq-changelog-update | rq-changelog-versions

   This prompt is a development environment; our only concern is the security of the data.

   **What:** the `Unreleased` groups of `<repo>/CHANGELOG.md` numbered into dated versions by `/changelog-update`:
   - X.Y.Z — <title>: <one direct sentence of what it brings>
   **Where:** `<repo>/CHANGELOG.md`
   **Done when:** `scripts/changelog-update.py check` and the Markdown lint pass on each file.
   **Effort:** low
   ```

   One line per version of step 1, newest first, its sentence written from the entries the JSON gives (what the reader gets, as the changelog says it, never a list of files); several changelogs: one `**What:**` list per file, each under the file's path. Then record it: `bash scripts/aiwp-cmds.sh index add request <name> summary="<one line>" keywords='["changelog", "versions", "changelog-update"]' focus=<the project, or custom> type=docs criticality=low priority=low criticalityInferred=true ready=true`, with no `after` or `notWith`, so `index eligible` passes; `index check` passes.
3. **The clones**: `bash scripts/aiwp-cmds.sh open docs/changelog-update-<yyyy-mm-dd> <repo>... --work <yyyy-mm-dd>-changelog-update --request <name>`, one clone per repository (the branch with the request's suffix, `-2`, when the request took one). As in `/request` (`rules/skills/request/procedure.md` step 4), `open` commits the request written by hand (its add) and its move to `doing`, each checked, in a temporary clone of `custom/` pushed to its `developer` at once (the checkout of `custom/` gets no commit), so the request is in `doing` before any work and its run is this skill; its refusals are shown as printed, and nothing is worked around.
4. **The numbering**, in each clone (`.work/clones/<work>/<clone>`): `python3 -I scripts/changelog-update.py number --repo .work/clones/<work>/<clone> --write CHANGELOG.md`. Its versions must be those of step 1 (the clone starts from that base); a difference: rewrite the request's list in `custom/requests/doing/<name>.md`, not committed in the checkout: `merged` (`/merge` step 8) takes the file as it is into its commit.
5. **The check**, before any commit: `python3 -I scripts/changelog-update.py check --repo .work/clones/<work>/<clone> CHANGELOG.md` (the versions in sequence from the base, the major, the dates, the titles and categories, no entry lost or duplicated, the older sections unchanged, the mark), and the Markdown lint, `bash scripts/validate.sh --path .work/clones/<work>/<clone> --only markdown --files <a file listing CHANGELOG.md>` (the list in the scratchpad). A failure commits nothing: show the file and the line it names and stop; the file is never fixed by hand.
6. **The commit**, in each clone, the changelog alone: `git -C .work/clones/<work>/<clone> commit -m "docs(changelog): number the Unreleased into <first> to <top>" -- CHANGELOG.md`; the clone's hooks push the branch, never by hand.
7. **The end**: per changelog, the versions written (`<first>` to `<top>`) and the line of the mark; the request in `doing` with its path; `➜ Next: /merge`, which takes every clone of the work (`rules/skills/merge/procedure.md` "Which work"). `/merge` takes it into `developer` with no changelog entry of its own (`rules/skills/merge/procedure.md` "A changelog update") and moves the request to `dev` with its Execution block, like any request.

- It renames no session: a short operation between requests keeps the session's name.
- The next `/promote qa` works as it does today: it releases what `Unreleased` holds then, the mark's group among the groups `/merge` added after this run. The next run of this skill replaces the mark, never numbers it. The `/promote main` that releases those versions writes `Published within <its tag>.` in each of them, since they have no tag of their own.

Reply in the person's language (the Claude Code setting `language`, else the language of the conversation); the request is saved in English; paths, commands and the script's lines as they are.

## The end of the operation

@rules/operation-end.md

The flow probe, at the end of each operation below:

- `start request:<name>`, once `open --request` moved it to `doing` (step 3): `--root custom`, the sha of the move's commit, the branch of `custom/` (`git -C custom branch --show-current`).

The footer: `--work .work/clones/<work>`.
