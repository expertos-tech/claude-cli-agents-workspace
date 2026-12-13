# Scripts

Standalone components. Every script in this folder is fully independent of the workspace (the product in
`workspace/`) and of this repository's maintenance (`CLAUDE.md`, `.claude/`, `tests/`): it imports nothing from them,
reads none of their rules, and runs on any git repository given to it as an argument.

This folder is not part of this repository's history (`.gitignore`: `/scripts/`). It is versioned on its own.

## Its own maintenance rules

The rules of the workspace and of the maintenance do not apply here, and the rules below do not apply there.

- One script, one file, with a `--help` that says its usage, what it does, its exit codes and examples.
- Standard library only: no dependency on `workspace/scripts/`, `tests/` or any tool of this repository.
- The repository, its paths and its refs are inputs; a script never infers them from where it lives.
- Deterministic: the same input gives the same output, sorted, with no clock and no environment in it.
- Exit codes: `0` success, `1` a failed check, `2` a usage or environment error.
- Read only on the repository it analyses: no checkout, no commit, no write outside a temporary folder of its own.
- Each script has its tests beside it (`test-<name>.sh`), on throwaway repositories with invented data (`acme`,
  `example.com`, `billing-api`), never on a real repository. A change runs the tests of the script it changes.
- English in code, messages and documents.

## Working on these scripts

**The rule: every change here is made by an agent that reads only this folder.** A fix, an adjustment or a new
script is never made by the maintenance session itself, nor by an agent that carries its instructions: these scripts
are an external product the maintenance uses, and they are changed the way an external product is.

The agent is a Claude Code instance opened at the root of this folder (`cd scripts && claude`), or a subagent briefed
as below:

- Its brief holds the task alone: what to change and why (a defect found while using a script, an option a flow needs,
  an output a reader cannot parse), and the path of this folder. No rule, instruction or context of the maintenance or
  of the workspace goes in it.
- It reads this README first and follows only its rules. It reads and writes nothing outside this folder, but the
  throwaway repositories of its tests and, read only, a repository the task names.
- It runs the tests of the scripts it changed, keeps this README current (its table of scripts), and reports what
  changed, the tests it ran and their result.
- Claude Code reads its project settings, skills and hooks from the folder the session starts in, so an instance
  opened here does not load the maintenance's `.claude/`. It also reads the `CLAUDE.md` of every folder above the one
  it starts in: an instance opened here still gets the maintenance's `CLAUDE.md`, unless this folder's
  `.claude/settings.json` excludes it with `claudeMdExcludes`.

## The maintainer's role

The maintenance only asks and uses:

- It asks: it opens the agent above with the task and reads its report. It never edits a file of this folder itself.
- It uses: the workspace and the maintenance call a script as an external program, by its path with arguments, and
  read its output; they never import it or copy its logic.
- It never copies a script into `workspace/` or the maintenance, and never wires one into a rule, a skill or a hook
  without the owner's decision.

## Scripts

One row per script, added with the script. Each group of files lives in a folder of its own.

| Script | Folder | What it does | Tests |
| --- | --- | --- | --- |
| `change-control.py` | `change-control/` | What a change in a git repository needs, from its diff alone: the checks of each changed file, the tests to run and why, its dependents (sections cited, call sites, importers, readers) and what it broke | `change-control/test-change-control.sh` |
| `workbranch` (a Python package of 12 modules) | `workbranch/` | A work branch: a branch of a git repository checked out at a path given as input; its record, open, status, close and start over, its git hooks, its push never forced and what may not leave in it, the judge of where a command line runs, a command run through an execution record, and the commit of a move of an index of requests | `workbranch/tests/test-workbranch.sh` (the programs the package is given played by the stand-ins of `workbranch/tests/standins/`) |

## change-control.py

`change-control/change-control.py`, its tests `change-control/test-change-control.sh`.

The central script: run before an agent acts on a change, it says deterministically what the change needs.

1. A logical lock: the agent acts on what the script says, not on its own judgment of what a change needs.
2. It analyses the kind of each change and says which checks of the platform run on it: Markdown, source code,
   configuration (JSON, YAML), and the kinds the owner did not list.
3. It decides which tests run, and returns them as instructions.
4. From the diff, it finds where each addition or change is used, and returns that list of dependents.
5. A new or changed rule: it finds the conflicts with the other rules. A new or changed script: the same.
6. All of it deterministic and precise, so that a language model neither forgets something nor tests more than it
   needs.
7. It runs during the work, inside a skill or in a free execution with no skill: before the tests and before the
   commit, and it says what to test.
8. At a merge it runs first, before anything else, against the base branch: the merge tests again, once, all the work
   of the branch. It runs again after a merge conflict is resolved.
9. It is the deterministic intelligence of every session, like an IDE.
10. It is built alone, as an external program independent of any workspace, and proven by crossing real changes of a
    repository, as one single script.
11. Agents are told to call it with one short line: `Mandatory: before <tasks>, run <script> for the instructions.`
