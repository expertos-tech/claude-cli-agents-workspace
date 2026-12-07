# Functional request: `aiwp remove`, removing an installed workspace and keeping the person's data

**MUST:** the tests of this command are development tests, never part of what it delivers. They prove the code
while it is built, and run again only when a later change touches the command or what it calls (`aiwp remove` in
`workspace/scripts/aiwp.sh`, its `guard-bash` rule, its suite and fixtures). What is delivered is code ready and
tested, with its execution rules: the checks before deleting (BR-4) and the questions (BR-5) are the command's
behavior, not tests. Nothing that uses the command or sits beside it runs its suite again: not `aiwp remove` itself,
not `aiwp update`, a hook or a skill, and not the check of a merge or a promotion whose difference does not touch
those files. The suite stays in the repository for the next change. The mistake this avoids, made in `git-flow`: its
development scenarios (`tests/test-caw-work.sh`, 74 scenarios that build real repositories) run in every
`tests/check.sh`, so a merge that changed only this request's text ran them twice, about ten minutes each
(2026-12-07). Every stage of this request, its tests and its merge follow this rule.

**Project:** claude-cli-agents-workspace
**Session:** rq-aiwp-remove | rq-remove-workspace

This prompt is a development environment; our only concern is the security of the data.

**State:** ready. Size: feature. Design: `maintainers/plans/aiwp-remove.md`. Runs in round 2, after `work-folder` is
on `developer`: it defines the work folder `.work/` this command reads and deletes. The command exists only in the
product (`workspace/scripts/`, its suites, `guard-bash`, README and guide).

## 1. Objective

The core of an installed workspace is read only, so a plain `rm -rf` fails, and the documented manual line
(`chmod -R u+w <folder> && rm -rf <folder>`) checks nothing and takes the person's projects and custom layer with it.
`aiwp remove <folder>` removes one installed workspace and keeps the person's data: it deletes the workspace's own
files, leaves `custom/` and `projects/` where they are, keeps the logs and the history, takes the workspace out of the
list of installed ones and leaves a `README.md` saying what was done. It stops, changing nothing, only on work the
deletion would lose.

## 3. Business rules

- BR-1, the folder: it acts on one folder that is an installed workspace (it has `.aiwp/manifest.json`) or is in the
  list of installed workspaces, links resolved before deciding. Any other folder is refused with the reason and
  nothing changes. Outside that folder it changes only the workspace's entry in the list: never the data folder, the
  `aiwp` command or another workspace. A folder a finished removal left answers "already removed on `<date>`", from
  its `pre-remove/remove.log`, changes nothing and exits 0.
- BR-2, the session: never inside a Claude Code session: `aiwp` refuses it and `guard-bash` denies it, telling the
  person to close the session and run it in a terminal, as for `aiwp forget`. The one exception is `--dry-run` (BR-7).
- BR-3, what stays and what goes. Kept: `custom/` and `projects/`, where they are and as they are, never moved;
  `logs/` and `.history/`, moved to `pre-remove/logs/` and `pre-remove/history/`. Deleted: everything else in the
  folder: the core, `.claude/`, `tmp/`, the work folder `.work/` whole, the tool outputs and anything else at the
  root. Write permission is given back only inside that folder. A link inside `projects/` that points to something
  deleted is removed, and listed with its path and where it pointed.
- BR-4, the stops. Before anything changes, the command checks all of the following; with any of them found it says
  what it is and where, changes nothing and exits 1, and no option forces the removal:
  - a `claude` process running in the workspace: each pid, with the request to close it;
  - a work clone with an uncommitted change, a commit or a branch not on its remote, or no remote;
  - a worktree of the work folder with an uncommitted change, and only that (assumed decision): its commits and
    branches live in the project's repository, which is kept;
  - a folder of another owner it cannot read or delete (written by a container as root, for example), with how to
    free it. A folder of the person's own with no read permission gets it back, without `sudo`, and is not a stop.

  The same pending work in `custom/` or `projects/` never stops the command, because they are kept: it goes to the
  summary and to the new README, with what it is and where.
- BR-5, what is shown and asked. With no stop, the command shows what it keeps and what it deletes, naming the work
  clones that still exist, each repository kept from an undone POC or tool (its commits exist nowhere else and go
  with `.work/`) and the active containers of the workspace (BR-8), then asks once whether to go on. When a
  playground of the workspace still has something active, it first lists each one, says it will be deleted, and asks:
  cancel or continue. With no terminal it refuses, unless `--yes` is given, which answers both questions (assumed
  decision).
- BR-6, a failure in the middle. Every step is recorded in `pre-remove/remove.log`. A failure says what is left;
  running the command again finishes from where it stopped; the workspace leaves the list of installed ones only at
  the end. At no point is anything BR-3 keeps deleted.
- BR-7, `--dry-run`: it shows everything BR-4 and BR-5 show (what would stop, be kept, be deleted), changes nothing
  and asks nothing. Read only, it also runs inside a Claude Code session.
- BR-8, Docker and Kubernetes are never touched: no container, volume, network or image is stopped or deleted, and no
  cluster is acted on. The command lists, read only, the active containers whose compose folder
  (`com.docker.compose.project.working_dir`) is inside the workspace, and one line with how many other containers
  are active on the machine: before the question and again at the end, with the notice that the local Docker and
  Kubernetes were not changed and need a manual review.
- BR-9, the new README. At the end the root gets a new `README.md` in the person's language (the `language` of
  `.claude/settings.local.json`, read before deleting; without it, English): what was done, where each kept thing
  is, the pending work of `custom/` and `projects/`, the links removed, and the Docker notice.
- BR-10, the docs: the product's README and `docs/usage.md`, and the project's `docs/commands-and-updates.md`,
  replace the manual `chmod -R u+w ... && rm -rf ...` line with the command.

## 4. Acceptance criteria

- AC-1: Given a registered workspace with projects, a custom layer, logs and history and nothing pending, when
  `aiwp remove <folder>` runs in a terminal and the person confirms, then the folder holds only `custom/` and
  `projects/` (the same files and the same `git status` as before), `pre-remove/` (logs, history, the log) and the
  new `README.md`, and `aiwp list` no longer shows it.
- AC-2: Given a work clone with a commit not on its remote, when the command runs, then it names the clone and the
  commit, changes nothing and exits 1. Given the same pending work only in `projects/` or `custom/`, then the
  removal goes on and the summary and the new README name it.
- AC-3: Given a `claude` running in the workspace, when the command runs, then each pid is shown, nothing changes
  and the exit code is 1.
- AC-4: Given a folder with no manifest and not in the list, then nothing changes and the exit code is not 0. Given a
  link to a workspace, then the real workspace is the one removed and the permissions of no other path change.
- AC-5: Given a Claude Code session, when it runs `aiwp remove <folder>`, then `aiwp` refuses and `guard-bash`
  denies it; when it runs it with `--dry-run`, then the report is shown and no file, permission or list entry
  changes.
- AC-6: Given a removal interrupted after the deletion started, when the command runs again, then it finishes,
  `custom/` and `projects/` are as before the first run and `pre-remove/remove.log` holds the steps of both runs;
  when it runs once more, then it answers "already removed on `<date>`" and exits 0.
- AC-7: Given no terminal and no `--yes`, then nothing changes; with `--yes`, the workspace is removed.
- AC-8: Given a folder of another owner inside the workspace that the command cannot read, then it names it with how
  to free it, changes nothing and exits 1. Given the workspace root owned by the person with no read permission,
  then it gets read permission back and the removal goes on.
- AC-9: Given active containers whose compose folder is inside the workspace, then they are listed before the
  question and at the end, with the count of the other active containers, and the same containers, volumes and
  networks exist after the removal.
- AC-10: Given a playground with a live process, when the command runs, then it lists it, says it will be deleted
  and asks cancel or continue; cancel changes nothing.
- AC-11: Given a link in `projects/` that points into the core and the `language` setting in Portuguese, when the
  workspace is removed, then the link is gone and listed in the summary and in the new README, which is written in
  Portuguese.
- AC-12: Given the command delivered, when a merge or a promotion runs its check on a difference that touches none of
  the files the MUST line names, then the suite of `aiwp remove` does not run; when the difference touches one of
  them, then it runs once. When `aiwp remove`, `aiwp update` or any skill runs in an installed workspace, then no
  test of the command runs.

## 7. Out of scope

- `aiwp uninstall` (taking `aiwp` itself off the machine), and documenting the manual steps of that.
- Docker's address pools, and a notice of forgotten workspaces in `aiwp list` or `aiwp check`.
- Reinstalling in the same folder: `aiwp new` still needs an empty or missing folder. Bringing the folder of a
  removed workspace into a new one is `maintainers/plans/import-removed-workspace.md`.
- A `caw-` counterpart or a layer in the maintenance.
- An option that forces the removal past a stop, and pushing anything on the person's behalf.
- The hub's button: it belongs to `tools-hub`, which can call this command.
- The workspace's modules and anything outside the folder.

## 11. Steps and effort

| Step | Profile | Effort | Why |
| --- | --- | --- | --- |
| 1. The report: the folder check, the stops, what is kept and deleted, the containers, `--dry-run` and its exception in `guard-bash`, with the suite | developer | high | the installer's script and a hook; reads git state and permissions |
| 2. The removal: the questions, the deletion, `pre-remove/` and its log, the resume, the list of installed ones, the new README, the refusal in a session, with the suite and a test installation | developer, qa to prove | high | a destructive step that opens permissions |
| 3. The product's README and guide, and the project's commands page | developer | low | text only |

The subagents of each step run with the step's effort, passed in the call.

## Evidence from use (2026-12-05 and 2026-12-06)

- A test workspace left aside still had its compose group running two weeks later, with the database volume: the
  reason the containers are listed (BR-8), while Docker itself is never touched, because every compose of the product
  has a fixed name shared by all the workspaces of the machine.
- The one unreadable folder found on a real installation was the workspace root itself, with no read permission and
  owned by the person: the case of BR-4 that is not a stop.

## Assumed decisions

- Open: the order. Decided: round 2, after `work-folder` is on `developer`; the file is written in today's format
  and the migration of `index-json` carries it. Reason: `work-folder` defines `.work/`; nothing of `index-json` is
  copied here.
- Open: a workspace not updated since `work-folder`. Decided: the check of BR-4 and the list of BR-5 read the work of
  the older places in `tmp/` too. Reason: its clones are still there until its next update.
- Open: a worktree of the work folder. Decided: only an uncommitted change in it stops the command (BR-4), never a
  commit or a branch off the remote; a deleted worktree whose registration stays in a project's repository is listed
  in the new README. Reason: the owner's rule stops on what the deletion would lose, and a worktree's commits stay
  in `projects/`.
- Open: a deploy of the work folder with running containers. Decided: it appears only in the list of containers
  (BR-8). Reason: Docker is never touched.
- Open: the playground question with no terminal, and its processes. Decided: `--yes` answers it too, and the
  command stops no process. Reason: one flag for an unattended run; the command acts on files only.
- Open: the languages of the new README. Decided: English, Portuguese (Brazil) and Spanish; any other, English.
  Reason: the languages the project is translated into.
- Open: Docker missing or stopped. Decided: the notice says the containers could not be listed, and the removal goes
  on. Reason: the list is information, never a condition.
- Open: acceptance criteria. Decided: AC-1 to AC-12, derived from the BRs and the MUST line. Reason: the plan
  brings only the rules.
- Open: the size. Decided: ten rules, above the ceiling of a feature. Reason: a destructive command, where each rule
  changes what is deleted or kept.

## Authorizations

- Authorized: `aiwp remove` gives write permission back inside one installed workspace and deletes its core,
  `.claude/`, `tmp/`, `.work/`, its tool outputs and anything else at its root. Reason: the owner decided to build
  the command (the plan, 2026-12-05) and kept this warning (2026-12-07).
- Authorized: the permissions given back (BR-3, BR-4) and the stop on a folder of another owner (BR-4) hold for the
  whole workspace folder as written, `custom/` and `projects/` included. Reason: the owner accepted the warning of
  the merge review that asked to limit them to what is deleted (2026-12-07).
