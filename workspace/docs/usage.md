# Using the workspace

Day-to-day guide. The design and its reasons are in [overview.md](overview.md) and in [decision 0001](decisions/0001-base-design.md).

- [The idea in one sentence](#the-idea-in-one-sentence)
- [Before the first session](#before-the-first-session)
- [Opening a session](#opening-a-session)
- [The registry and updating](#the-registry-and-updating)
- [Making a request](#making-a-request)
- [Where the work happens](#where-the-work-happens)
- [Waves: checkpoint, merge and resume](#waves-checkpoint-merge-and-resume)
- [What Claude asks you](#what-claude-asks-you)
- [Commands](#commands)
- [Review](#review)
- [Tests a human would run by hand](#tests-a-human-would-run-by-hand)
- [Projects](#projects)
- [Several sessions at once](#several-sessions-at-once)
- [Validating](#validating)
- [Changing the workspace itself](#changing-the-workspace-itself)
- [When something goes wrong](#when-something-goes-wrong)
- [Where everything is](#where-everything-is)

## The idea in one sentence

You say **what** you want; Claude decides **how** and does it in an isolated clone, where everything is allowed. The heavy checks and the questions stay in one place: the gate that takes the work to the base.

## Before the first session

Once per workspace:

| Step | Command |
| --- | --- |
| Create the workspace: the read-only core, the custom layer in `custom/` and the `.claude/` folder | the installer does it (it asks for the folder); another one: `aiwp new <folder>` (asks for the URL of the custom layer's repository, or `--custom <url>`; an empty answer starts a local one) |
| Check Docker, used by the validations | `docker info` |
| Create the filled `.env` of the validation tools, `custom/env/docker.env` | `/local-env docker`, in a session; then fill the values in an editor |
| Optional, but the only way to measure the sessions: start the observability stack (a local Grafana) | `/run-tools`, in a session, ticking Observability; then its README turns on the Claude Code telemetry |

From then on `.claude/` keeps itself up to date: a session start hook runs `setup-claude.sh`.

To remove a workspace, give write permission back first, since the core is read only: `chmod -R u+w <folder> && rm -rf <folder>`. Push `custom/` and your projects before: they go with it.

## Opening a session

```bash
cd <workspace> && aiwp
```

`aiwp` checks for a new release (at most once a day, 5 s limit; offline it goes on) and, when there is one, prints "A new workspace version X was detected (this workspace: Y). Run `aiwp update` to update; opening this workspace on Y." Then it runs `setup-claude.sh` and starts `claude` on the current version, with the arguments you give after `--` (`aiwp -- --resume`). Opening never updates. After an update that was interrupted, it refuses to open until `aiwp repair` (or `aiwp update`) restores the workspace. `claude` alone also opens the workspace: when a new release exists, the session start says so, and Claude tells you to close the session and run `aiwp update` in a terminal.

**Never inside a session.** From a Claude Code session (its Bash tool, a hook) `aiwp` refuses `update`, `rollback`, `repair`, `forget`, the opening and a `new` over a registered folder, and `guard-bash` denies them too: they change the rules of the open session or start `claude` inside it. `aiwp list`, `check`, `network`, `docker-fix`, `version` and `--help` work anywhere. An unknown command is a usage error; arguments for `claude` go after `--`.

- **The components:** `scripts/aiwp-cmds.sh` runs the programs of `scripts/components/`, found through `AIWP_COMPONENTS`. A session gets it from `env` of `.claude/settings.json`, which `setup-claude.sh` writes; in your own terminal, export it before running the script (`export AIWP_COMPONENTS=<workspace>/scripts/components`), else it refuses naming the variable.
- **Always at the workspace root**, even to work on a project: that is where `AGENTS.md`, the rules and the hooks apply.
- **One session per request.** When the subject is over, use `/clear` or open another session. A long session gets expensive: each step reads the whole context again.
- **Effort:** `medium` fits work with a clear scope. Raise it to `high` with `/effort high` when the change touches a hook, a permission, a merge or security, or to debug a hard failure. For a single hard step, write `ultrathink` in the prompt.
- **Session name:** the list of sessions (`/resume`) shows which workspace and which request each session belongs to, and where the request is. The first part is the tag of the workspace, `<tag>` below ("Tag" below; with no tag the names are the same without it: `ai-workspace-01`, `rq-<words>`, `ai-workspace-release-<...>`). A new session is `ai-<tag>-01`, `ai-<tag>-02`... (one more than the highest numbered session open with the same tag, by the name the session list shows, `ai-<tag>-01` with none; after `/clear`, at the first prompt). `/request <file>` names it `<tag>-rq-<words>` from the request's `**Session:** rq-<a>-<b> | rq-<c>-<d>` line, the first suggestion no open session holds, else the second (no such line: the first words of the file name; `/request <text>`, a request typed with no file, and `/bugfix qa|main <description>`: a provisional name from the first words of the text, which Claude replaces at once with a functional summary of the work, two to four words in your language, such as `atualizar-indice-reqs`); both held: Claude asks you for a new name. Its closing board makes it `<tag>-rq-done-<words>`, its merge into `developer` `<tag>-rq-closed-<words>`; `/promote qa|main <project>...` is `ai-<tag>-release-<the first project>` (with no project, `ai-<tag>-release-<qa|main>`), then `ai-<tag>-closed-release-<...>`, and `/bugfix qa|main <description>` `<tag>-fix-<words>`, `<tag>-fix-done-<words>`, `<tag>-fix-closed-<words>`; the first save of `/draft-prompt` names it `<tag>-plan-<words>` and that of `/new-request` `<tag>-new-rq-<words>` (the words of the file's slug; typing either command names nothing), and the `/merge` of their clone, in the session that wrote there, `<tag>-plan-closed-<words>` or `<tag>-new-rq-closed-<words>`; `/merge` takes no parameter and otherwise keeps the name the session has. A name another open session already holds is never given: an end name held by a finished session you left open first asks you to close it or to take the suffix `02`. `/rename-workspace <text>` names the session `<tag>-rq-<text>`; Claude Code's `/rename` works as always, until the next of these renames. A name a skill gives changes in a few seconds, with no message from you: Claude launches a small background subagent, whose end fires the hook.
- **Tag:** 3 to 5 characters that say, in the name of every session, which workspace it belongs to, so the tabs of two workspaces are never confused: a lowercase letter first, then lowercase letters or digits (`acmep`, `games`), different in each workspace of the machine. `aiwp new` asks for it, with a suggestion from the folder's name (`ai-workspace-games` gives `games`), and `aiwp update` asks a workspace that has none, once. It is the one line of `.claude/workspace-tag`, in your workspace only: edit it to change the tag, and the names given after that carry the new one.
- **Language:** Claude replies in your preferred language of communication, the one `aiwp new` asked when it created the workspace, even when it runs a request file written in English. It is the Claude Code setting `language` in `.claude/settings.local.json` of the workspace (for example `"language": "portuguese"`); `aiwp update` never changes that file. With none set there or in your `~/.claude/settings.json`, Claude replies in the language you write in. To set or change it later, edit that key. Whatever Claude shows you is in that language: plans, requests, documents, rules, summaries and boards. Code and configuration are shown exactly as they are; comments and docstrings shown for reading are in your language; a block to copy into a file, a diff, a patch, an error message or a command's output is shown verbatim and explained around it. A plan (`custom/plans/`) is saved in your language; a request is saved in English, its headings and bold labels included.

## The registry and updating

The data folder keeps `workspaces.json`, with every installed workspace (path, version, created, updated). `aiwp new` registers a workspace, and the first `aiwp` run in one that is not registered adds it.

Every version `aiwp` shows, at install, in `list`, `update` and `version`, and the line `Workspace version: X.` at the session start, is the exact version of what is installed: from a release or candidate tag, that tag (`0.2.0`, `0.2.0-rc.1`); from `developer` or any other ref, the newest tag reachable, the commits after it and the commit (`0.2.0-rc.1+12.9cca36d`). `aiwp version` also names the ref and the commit it came from; `bash scripts/aiwp.sh version --exact` prints only the version, for a script.

| Command | Does |
| --- | --- |
| `aiwp list` | Each registered workspace with its exact version and state: up to date, update available (X), core changed, folder missing, pinned at X, stopped halfway |
| `aiwp forget <folder>` | Removes the entry (for a folder that is gone, or one you no longer update); never touches the folder |
| `aiwp update` | Lists the registered workspaces (number, version, state, path) and asks `[1] Update all` (the default), `[2] Choose which` (numbers) or `[3] Cancel` |
| `aiwp update <folder>` | Updates only that workspace, without asking |
| `aiwp update --all` | Updates every registered workspace, without asking |
| `aiwp docker-fix` | Records the request that moves your general containers from the old `custom/my-docker/` to `custom/my-dockers/` ("General containers") |

Updating happens only by command, in a terminal, with no session open. `aiwp update` moves the data folder to the newest release once, then updates each chosen workspace: it verifies it against its manifest, backs up what it replaces in `.aiwp/backup/<version>/`, writes a journal, swaps files by rename and shows the changelog. The core includes `scripts/components/`, read only like the rest. A workspace where a direct promotion of `custom/` by the replaced command (`/promote main custom`) stopped halfway is not updated, and the run says so: finish that promotion with the release installed, then update. A workspace whose core changed or whose folder is missing is skipped and reported, and the others go on; a summary table ends the run. An update from a version that kept the work in `tmp/` moves the old `tmp/work/merges/` to `.work/merges/`, the rest of `tmp/work/` to `.work/clones/`, `tmp/worktrees/`, `tmp/request.md`, `tmp/normalize/` and `tmp/deploy/` to the same names in `.work/`, `tmp/custom-repos/undone/` to `.work/undone-repos/`, `tmp/playground/` to `.work/playgrounds/` and `tmp/flow/` to `.work/release-tests/` (`scripts/work-folder.py`), with the clones' hooks and the worktrees kept working; a final stack deployed from `main` or a playground running from there is named in an `attention:` line: redeploy it with `/docker-deploy`, or stop and start the playground again. From then on `tmp/` can be deleted at any time, even while something runs. Each update also adopts the git flow without `qa` in your custom layer, once: `developer` created from `main` in `custom/` and in each repository of a type (`custom/pocs`, `custom/tools`; pushed where there is a remote), the checkout of `custom/` moved to `developer`, and `.work/custom-main/`, the read-only copy of `main` of `custom/` your container stacks start from, made again (`bash scripts/custom-repos.sh adopt`). Once `custom/` is on `developer`, it first brings your POCs and tools to one repository per type (`bash scripts/custom-repos.sh apply`): those `custom/` still tracks and those an older core made repositories of their own, each with its whole history, its tags renamed `<item>/<tag>`, `main` holding each at its own `main` and `developer` its unreleased work. An older repository is never deleted: its `.git` is kept in `.work/item-repos/` with its remote, which gets nothing, with what is not brought (its other branches, its stash, notes, the staged version of a file) named, each with the command that shows it; a `kept:` line says what it still holds that is nowhere else and gives the command that removes it when you no longer need it, its small map of old to new commits kept for the requests recorded on it. Each step is journaled: an update that stops is finished or put back by the next one. What it cannot do (a failed push, changes not committed in `custom/`, staged changes of `custom/` under `pocs/` or `tools/`, an older repository checked out on another branch or with a linked worktree) is a warning with the command to run, and the next update tries again.

- **Pinned workspaces** (after `aiwp rollback`) are left as they are by `--all` and by Update all; choosing one by number or by folder updates it and clears the pin.
- **No terminal:** `--all` or a folder is required; otherwise it is a usage error (exit 2).
- **A running `claude`:** before swapping a workspace where a `claude` process runs (its current folder inside the workspace), it names the pid and asks. With `--all` it skips that workspace unless you add `--force`.
- **Exit code 1** when a workspace was skipped for a changed core, a running `claude` or an error.

## Making a request

**A simple request:** write it in words.

```text
fix the broken link in the README of my-project
```

**A functional request (a feature, a system):** the form is `templates/request.md`. Its headings and bold labels stay in English; the content is in your language. There are two ways to fill it in.

| Way | How |
| --- | --- |
| From a loose text, organized first | `/draft-prompt <text or file>` turns a dictated or hurried text into a plan in your language (context, instructions, final guidance with the gaps as questions), saved in `custom/plans/planning/` with its criticality and priority in the index; `/new-request <plan name or file>` then writes the request, after evaluating the plan, researching it and proposing numbered improvements, each one in the request only if you accept it |
| From loose ideas | `/new-request I want a monthly report of...`; Claude organizes the text first (no plan saved), asks only what blocks, marks the rest as "assumed decision" and saves it in `custom/requests/to-do/`, with its entry in the index |
| Yourself | copy `templates/request.md` to `.work/request.md` and fill it in |

Then `/request <name>` asks the index of `custom/` where the request is and runs it from its first step not done; `/request` alone reads `.work/request.md`.

- The requests of `/new-request` live in `custom/requests/`, inside the custom layer, a git repository of its own: the history of the requests is versioned there.
- The requests and plans of `custom/` are indexed: `custom/requests/`, `custom/plans/` and `custom/archive/` each hold an `index.json`, written only by `scripts/index.py` (`bash scripts/aiwp-cmds.sh index <command>`), with each item's status, project (`focus`), criticality, priority, order (`round`, the `required` or `suggested` requests it comes after, the ones it must not run with) and the model, effort and status of each step. Claude asks the script and reads only the file it returns; the `.md` keep the content, with no status line, and the folders' `README.md` hold no table (`rules/index.md`).
- A request goes through these folders: `custom/requests/to-do/` while pending (`ready`, or an idea with decisions open); `custom/requests/doing/` from the moment `/request` opens its clone until `/merge` (no list or closing board offers it again, and running it again asks whether to resume it or start over; `bash scripts/aiwp-cmds.sh close <work> --discard` puts it back in `to-do/`, and `status` flags as `stale` one no open work records); `custom/requests/dev/` once `/merge` took it into `developer`, with an "Execution" block of what was done and, per repository, the commit the gate judged; `custom/requests/qa/` once `/promote qa` took its code to `qa` in every repository it touches; `custom/requests/main/` once `/promote main` took it to production, after validating it against the code. A request of `custom/` alone (its POCs, its tools, `custom/` itself), which have no `qa`, goes from `dev/` straight to `main/` with `/promote main <target>`. A change typed in the conversation, with no request file, is done at once from a short draft in `.work/requests/`, with no entry in the index: `/merge` records it, already delivered, in `custom/requests/dev/`. A request is in progress while `developer` of `custom/` or any work branch of its remote holds it in `doing`: no list, panel or other session offers it. Each move is made by the index script, the file and its entry together, in a temporary clone of `custom/`, checked to hold that move alone and pushed to `developer` of `custom/` at once (another session's push meanwhile is merged by the index's own merge driver, with no question; a move another session made of the same request refuses it); the checkout of `custom/` gets no commit and only fast-forwards when it has nothing uncommitted; a promotion moves its requests right after its publication, and one with a repository not promoted yet waits (`bash scripts/aiwp-cmds.sh index show <name>` names it, with the tag of each repository read from git). An idea is a request in `to-do` with `ready` false; there is no backlog.
- `/request` resumes a request at its first step not done and records the start and end of each step, and each effort raise, with its time; it refuses a request with `ready` false; one whose `required` predecessor is still pending, or whose `notWith` request is in `doing`, it asks you about first, naming each (`Wait`, recommended, or `Start anyway`, which it records with the start), and it runs one out of its `suggested` order with a one-line warning. `/request --status` shows what this session is doing: the steps, the percent of the effort done (weights `low` 1, `medium` 2, `high` 3), the time running and a forecast from the steps already done ("no basis yet" before the first), each datum saying where it comes from. `/new-request --status` shows the pending panel, read only, as Markdown tables in your language with a traffic light per row (🔵 running, 🔴 high, 🟡 medium, 🟢 low, ⚪ no criticality), the pending items only: per group of `custom/groups.json` (each plan and request has its `subject`; with no groups file, per project), the requests running and the free ones to run, then the blocked ones with what is left to decide and by whom and the plans with no request yet; each with its criticality (`*` when inferred, `—` for backlog), then the decisions waiting for you, the sessions that no longer run with the commands to resume or end them, and last the next request to run and the plan to turn into one; `--open` shows the same panel; `--doing` (with the branch, the clone, the current step and the percent), `--done` (`dev`, `qa` and `main`, with the tag of each repository) and `--archive <days>` one table per status. A running request is never offered to run: it is named `<name> running: session <session>, step <step>, branch <branch>`.
- `/request --drop <name> [reason] [--by <name>]` and `/draft-prompt --drop <name> ...` drop a pending request or a plan still in planning to `custom/archive/dropped/`, asking nothing: a commit of the move, then one of the reason and the substitute (the references to the dropped item move to it), pushed to `developer` of `custom/` at once. A request whose clone is open, or already merged, and a plan already promoted are refused. `/archive [--plans | --requests] [--days N]` moves the requests in production and the plans promoted for more than N days (default 7) to `custom/archive/` in one commit, pushed the same way, only when you ask; nothing in the archive is read unless you ask.
- The plans of `/draft-prompt` live in `custom/plans/planning/`, with no status line: the index keeps each one's criticality (`high`: a security or data hole, a broken flow that blocks daily use, or something another pending item waits on; `medium`: a real improvement of a flow used often; `low`: hygiene, convenience, naming), its priority (proposed equal to the criticality) and its status (`planning`, then `promoted` with the name of its request). The summary on screen says where the new plan went and why. `/draft-prompt screen <text>` saves nothing: it prints the whole plan, ready to copy. A clear request of a line or two still gets its plan, short and saved, and the summary gives the `/new-request` command.
- `/draft-prompt` and `/new-request` never write in the checkout of `custom/`: before their first write they open a work clone of it on `docs/<slug>` (a request from a plan not merged yet goes on the plan's branch; a plan or request written during a work, in the clone of `custom/` that work already has, entering with its `/merge`), and commit there the plan and its index, or the request and its index, at every version (from a plan, with the plan moved to `promoted` under the request's name); the clone pushes its branch, and `/merge`, which you type, takes them into `custom/`, where `/request <name>` then finds the request; `/request` commits and pushes the move to doing (through `bash scripts/aiwp-cmds.sh open --request`), its steps' record with each wave, `/merge` the move to dev, `/promote qa` and `/promote main` the moves to qa and main, each from a temporary clone of `custom/`, never in its checkout, and a wave its resume point ([Waves](#waves-checkpoint-merge-and-resume)).
- `aiwp new` sets up `custom/`: it clones the repository whose URL you give (an empty one gets a skeleton), or starts a local one; then it adds `custom/my-dockers/README.md`, the rules of your general containers, uncommitted (every `aiwp update` adds it again when missing, never over yours). If the folder is missing later, the session says so at the start, and `bash scripts/setup-claude.sh --custom-repo <url>` in a terminal clones it.

The written request is as large as what you asked for. `/new-request` picks one of three sizes before writing, and says which one:

| Size | When | What comes out | Ceiling |
| --- | --- | --- | --- |
| Adjustment | changes a behavior of something that exists ("add a confirmation overlay") | a few lines: what, where, done when, effort | about 120 words |
| Feature | a new capability in a system that exists | objective, rules, acceptance criteria, out of scope, steps and effort | about 400 words, at most 8 rules |
| System | a new system, architecture, infra, external integration, personal data | the full form | no ceiling |

- A rule you did not state is not written, unless without it two different things could be built.
- Too large or too small? Answer "smaller" or "bigger".
- A request of the adjustment size can go straight into the session, with no file.
- On screen it shows a summary, not the request: the file, the size, the objective, one line per business rule, what the acceptance criteria cover, every assumed decision, the improvements accepted and declined, the open questions, the authorizations and the steps with their effort. Ask for the whole request to see it.

**Effort per step.** Every written request carries the effort each step asks for: one line in the adjustment size, and in the others one `### stepN:` heading per step in "Steps and effort", with the model and effort of each step in the index. You set the session with `/effort <level>` before each step; Claude says at the start of each one which level it asks for and passes that level to the step's subagents.

| Effort | When |
| --- | --- |
| `low` | a mechanical change: a text, a label, a rename |
| `medium` | a clear scope; the default |
| `high` | where verification matters: security, personal data, money, permissions, migration, a destructive step, a bug in code that exists |

What to expect:

- Claude asks the **functional gaps**, all at once, before starting. It does not ask your approval for technical decisions.
- A question or a read-only request is answered directly, with no branch and no test.
- At the end, a short summary: what changed, what was verified and how, what is left. A failing check is reported as a failure, with its output.

## Where the work happens

- **A question or reading:** Claude answers; nothing is opened.
- **A change to a project or a POC:** Claude opens a clone in `.work/clones/<date>-<subject>/<clone>/` (`<clone>`: the repo's path relative to `projects/`, each `/` written as `--`) (`bash scripts/aiwp-cmds.sh open`), says the path and works only there. In the clone Claude works without asking: `guard-bash` approves a line when every command of it runs in that clone, every path it names stays in it and nothing acts on a remote system (a push, a publish, a deploy, a cloud CLI, `ssh`); anything it cannot tell follows Claude Code's permission mode. Each commit goes to the remote by itself, after a secret scan of the commits that leave; a commit with a secret or a `.env` stays in the clone.
- **A step at a time:** `/request`, `/merge` and `/new-request` run as flows: a program (`bash scripts/flow.sh`) tells Claude the next step, does by itself what needs no decision (the clone, the tests of what changed with their lint and build, the commits, the records, the closing board) and refuses, the first time, what the step does not authorize, so the work does not depend on what the session still remembers. The flow never stops the work and needs no key: what it refuses twice for the same reason goes on outside it, and Claude comes back to it at the next step. A test that a protection bars, or that still fails after some corrections, is left with no proof. You find each of these in the `Outside:` line of the closing board, and `/merge`, which never goes outside its steps, asks for that proof again and enters nothing without it. A request already started is resumed with no question, unless you ask to start over or another session is working on it.
- **What the tests of a project are:** the program finds the test of each changed file by the pattern of its language; what leaves the pattern is a line of `custom/tests-config.json`, which Claude proposes and `/merge` keeps. At `/merge` it also puts small errors in the lines that changed and shows the ones no test noticed: each one gets a better test, or the reason it does not matter.
- **What comes next:** the board offers the next request of the same project, else of its group. The groups are yours, in `custom/project-groups.json`: `{"billing": ["billing-api", "billing-web"]}`; with no file, each project is its own group.
- **Taking it to the base:** `/merge`, with no parameter, takes every ready work of this session (each clone it opened with a commit ahead of its base), listed in its first reply, with no question of which: one `/merge` for all of them. Several works enter one after the other, each with its own tests and its own review; you get one warnings board for all of them, a question only for a problem a work cannot solve (fix it your way, leave that work out, or hold the others), and one closing board; the works that are ready enter meanwhile. A work that did not enter needs a new `/merge`. The destination is the one branch the clone's branch type gives (`python3 -I scripts/git-flow.py table`; `developer` for ordinary work). It merges the destination into the clone and writes the entries of the project's `CHANGELOG.md` under `## [Unreleased]`, with no version number (the version comes from `/promote` and `/bugfix`, `rules/docs.md`), before the gate. The gate brings the destination up to date, refuses a branch that carries another permanent branch's commits (the merge lock), runs the test of the difference (the tests `scripts/execute-before-commit.sh` names with the base) and the complete `validate.sh`, scans every incoming commit for secrets, writes the audit of what leaves the base (files deleted or renamed away, tests removed or disabled, destructive SQL, infra, dependencies, the warnings) and asks for a review against the request. Only a hard rule stops the gate: a secret or an env file, a failing test command, a check that changes tracked files, the normalization scope rule. Every other failing check of `validate.sh` (lint, vulnerabilities, infra, coverage...) is a warning: it goes into the audit under "Warnings", `/merge` shows it in its warnings board and goes on only after you decide each one. `/merge` is typed only by you: the gate refuses phase 2 otherwise. You are asked only about what the request does not explain. Then the destination moves by fast-forward to exactly the commit that passed, and the clone can be closed (`aiwp-cmds.sh close`). `/merge` never promotes and never deploys.
- **Homologation and production:** `/promote qa` and `/promote main` take a project from `developer` to `qa`, then the homologated candidate to `main`; `/bugfix qa` and `/bugfix main` open and work a fix of `qa` or production from its last version, publishing nothing, and `/bugfix --merge` publishes it and takes it down. You type each one; under that order the branches, merges, pushes and tags run with no further question ([Projects](#projects)).
- **The task's copy:** at the end of a task Claude publishes it to the local Docker with `aiwp-cmds.sh up <work>/<clone>`, as a copy in its own compose group `agent_<MMDD>-<slug>` (`--<clone>` added when another clone of the work owns it), with every port moved to a free one in 61000-65535. It never touches the final stack. Its networks are internal, with an isolated gateway (Docker Engine 28 or later), so a container with no published port reaches neither the host nor the outside; `up` refuses what its isolation needs (host networking, a Docker socket or a bind outside the clone, external networks or volumes, Docker older than 28). A service with a key off the safe list (privileges, capabilities, devices, sysctls...) starts with a warning, and `exec` into it follows the permission mode instead of being approved by the hook. `aiwp-cmds.sh down <work>/<clone>` stops it; `close` and the gate destroy it. Claude works freely inside that group with no prompt (`down -v`, `logs`, `exec` into an isolated container), volumes included; starting or rebuilding it goes through `up` again.
- **Publishing and deploying:** ask for it, in the request ("At the end, publish the candidate version in the feed") or in a message, and Claude does it: a package, an image, a site, an application in a cloud, whatever the project publishes, by the project's own command. In a request it is the end of the work, or of the step that asks for it, after the tests; in a message, it is done now, with or without a request, from any branch, and with files not committed Claude warns and asks what goes. Each command that reaches another system follows Claude Code's permission mode. Claude then reads it back from where it went and shows the line (`Delivered:` in the closing board); without that the step stays open, unless you say you saw it there or give it up. `developer`, `qa`, `main` and the version tags still move only by their commands.
- **Tests you ask for:** write them in the step ("Tests: the library's tests"), or say it during the work. They run even when no code changed, besides the ones the change itself calls for.
- **`projects/` always stays on `developer`.** Nobody edits there; only the gate moves the base.

## Waves: checkpoint, merge and resume

A wave is each step of a plan in steps (the request's "Steps and effort" section, the state of each step in the index). A request with one step, or none, is one wave, closed when it ends. A question or reading opens no wave.

- **A part goes to the base only when you type `/merge`**, whenever you decide. A base that publishes to production: the gate asks before merging. A migration branch also waits for your order.
- **When the wave closes**, Claude:
  1. makes the checkpoint: a commit in the clone, which goes to the remote by itself (`aiwp-cmds.sh status` shows `not-pushed=0`);
  2. appends to the request that was running, in `custom/requests/doing/`, where it stopped (the work, the clone, the branch and the sha), decisions taken, open items and the next steps with their effort; the request stays in `doing/`, and the next `/request` resumes it;
  3. when the wave gathered warnings, first shows the warnings board: each warning numbered (`W-1`, `W-2`...), with what was seen, its case (1: the session cannot resolve it; 2: it would break a hard rule; 3: the request, as asked, breaks a flow), why it may be a problem and a suggestion. Nothing else is a warning: a small defect within the scope is fixed and named in the board, and no warning, the normal result, means no warnings board. The session stops there until you answer each one: `fix` (done now and tested again), `request` (a `ready` request in `custom/requests/to-do/`) or `accept` (the risk kept, never reported again);
  4. ends the reply with the closing board: first a summary in plain words of what was done in the session and what changes for you, then the technical lines (one with nothing to say is left out), whose `Warnings:` line lists your decision on each warning: what was done and verified, the addresses of the copy, one item to test per acceptance criterion, what is left, the request to resume and the two ways out: `/merge` to approve, `aiwp-cmds.sh close <work> --discard` to drop the work. In a request with more than one step, a step with steps left after it offers `/request <name>` for the next one instead of `/merge`: the work enters `developer`, and the request `dev`, only after its last step (`/merge` refuses it before, changing nothing), and the merge's review then covers only what the steps' reviews did not see. After the board the session stops; the next wave starts in a new session, with `/request <file>`.
- The session does not end its reply with a commit missing from the remote: a hook makes it try again or say why it could not.

Full rule: `rules/git.md`, sections "Gate" and "Waves".

## What Claude asks you

The rest follows Claude Code's permission mode: auto mode judges what is destructive.

| Situation | What happens |
| --- | --- |
| A gate with something the request does not explain, destruction outside the machine, or a base that publishes to production | one question, in one round, before merging |
| A line that mixes an approved command with commands in the clone | refused with "Run it alone": Claude runs the others first and the asked one alone, so the question shows only it |
| Deleting a database: `docker volume rm`, `docker compose down -v`, `DROP`/`TRUNCATE`, deleting a `.data/` folder | Claude says what goes, and the hook asks for your confirmation |
| `/promote qa`, `/promote main`, `/bugfix --merge` (`qa` or `main` moves, and its tag is pushed; `/bugfix qa` and `/bugfix main` only open and work the fix) | only when you type the command; then one plan and no question in between, except a conflict between projects, a choice the plan cannot make, or a defect found before the publication (fix it in the promotion, or cancel) |
| `aiwp-cmds.sh apply --apply` (Terraform in the cloud) | confirmation of the plan shown, and only at your request |
| A publication or a deploy you asked for, with files not committed | a warning and one question: commit them first, or publish as it is |
| A step with an acceptance criterion not proven, or something asked to publish that nobody saw arrive | what is missing, and your decision: do it now, leave the step open, or close it as it is |
| Deleting, moving or emptying Grafana's data (`tools/observability/.data`), wherever it runs | confirmation, even in a clone |
| `aiwp-cmds.sh deploy` (updates the final stack of a project, by the steps of `/docker-deploy`), `checkpoint`, `developer --create`, `qa --create` and `gate --untested` | the hook prints a warning and the permission mode decides |
| `aiwp-cmds.sh close --discard` (deleting work not merged) | confirmation |
| A git write in `projects/` or in the core outside the gate and the flow's scripts, Terraform outside `apply`, `git push --no-verify`, a move outside the git flow (a branch on the wrong base, a permanent branch or a tag moved by hand) | refused, with the right way |
| A subagent on Fable | the hook asks for your confirmation |
| Deleting a whole project, POC or tool | Claude shows the command; **you** run it |

## Commands

| Command | Does |
| --- | --- |
| `/merge` | Takes every ready work of this session's clones, with no parameter, each into the one branch its type gives, through the gate, writing the `CHANGELOG.md` entries under `Unreleased` and moving the request to `custom/requests/dev/` with what was done |
| `/promote qa [<project>...]` | `developer` to `qa` in the chosen projects and the ones they depend on: the candidate `vX.Y.Z-rc.N` (a new candidate of the same cycle renames its `CHANGELOG.md` section in place), the build on the exact commit (a defect found here is fixed inside the promotion when you say so, with its changelog entry, or the promotion is cancelled), `qa` by a fast-forward and the tag, then, on the published candidate, the complete test of the difference from the previous `qa` and the review of the integration (a defect goes to `/bugfix qa`); returns the tag and the commit to deploy |
| `/promote main [<project>...]` | The homologated candidate of `qa` to production: the final `vX.Y.Z`, the dependencies made final, the full suites proportional to the change and consolidated, the final review per project (the requests in `qa` it covers validated against the code), a defect found there fixed inside the promotion when you say so, with its changelog entry, a new proof and a return review, or the promotion cancelled, `main` by a fast-forward (a pull request when `main` is protected), the tag and its release on GitHub (a repository not there is named, and the promotion stands), then the cycle closed on `qa` and `developer`; the requests move to `main/` |
| `/bugfix qa\|main [<description>]`, `/bugfix --merge [<work>]` | A fix of homologation or production from its last version, in every repo it touches as one unit: `/bugfix qa\|main` opens a clone per repo on `fix-qa/` or `fix-main/` (a repo found later joins it by `open <type>/<slug> <repo> --work <work>` on the same branch) and works the fix, with nothing published, tagged or versioned; `/bugfix --merge` runs it to its end with no question: the gate of each clone, one review of all of them before any push (a BLOCKER stops it with nothing pushed), the candidate `vX.Y.(Z+1)-rc.1` or the patch `vX.Y.(Z+1)` with its tag in every repo or in none (the same order again completes a stop), then the way down `main` → `qa` → `developer` with no review, only the build and the tests of each step, each lower changelog written by the flow and a descent tag `down/<tag>` left on `developer`, and at the end every work of the fix closed, all or none; a way down left pending blocks nothing. `bash scripts/aiwp-cmds.sh bugfix analyze <work>` writes the analysis package of the next step to `.work/way-down/`; `bugfix regularize <repo> <upper> <lower>` clears a way down made outside the flow (a squash) |
| `/changelog-update [<project>... \| custom]` | Numbers the groups of a changelog's `Unreleased` into dated versions with no promotion or tag, in a work clone with a request in `doing` that lists them, then `/merge` |
| `/commit [--all] [--repo <dir>]` | One commit per logical change, in a clone or in `custom/` |
| `/push [--repo custom \| <work>/<clone>]` | Pushes `custom/`, or pushes again a clone whose automatic push failed |
| `/docker-deploy [developer\|main] [<repo>]` | Updates the final local Docker stack of a repo from `developer` or `main`, tagging the replaced images for rollback and deleting no volume; only at your request |
| `/validate [folder] [--only <checks>] [--sonar]` | Runs the validations in Docker |
| `/draft-prompt [screen] [text \| file]` | Organizes a loose text into a plan with its criticality and priority in the index, or prints it with `screen`; `--drop <name>` drops a plan in planning |
| `/new-request [ideas \| plan \| file]` | Builds a functional request from ideas or a plan of `/draft-prompt`, and shows a summary; `--status [--doing \| --open \| --done \| --archive <days>]` lists what exists |
| `/request [name \| path \| text]` | Runs the request written in a file from its first step not done, or does what you typed at once, naming the session after it ("Session name" above); `--status` shows this session's progress; `--drop <name>` drops a pending request |
| `/archive [--plans \| --requests] [--days N]` | Moves what is in production or promoted for more than N days (default 7) to `custom/archive/`, in one commit |
| `/rename-workspace <text>` | Names the session `<tag>-rq-<text>` normalized (`-02` when held); opens nothing, and offers a clone with the branch `feat/<the same words>` |
| `/profile <developer\|architect\|qa\|reviewer> <task>` | Runs one task in one profile (`/profile-dev`, `-architect`, `-qa`, `-reviewer` are shortcuts); the reviewer here is no gate approval |
| `/rules [exclude <name> \| include <name> \| add <subject> \| replace <rule> \| lessons]` | Shows and changes the rules, skills and agents a session loads (below, "Changing the workspace itself") |
| `/pilot [assisted\|auto\|manual]` | Shows or changes the mode: who runs the manual tests, and whether Claude explains the flow in boxes (below, "Tests a human would run by hand") |
| `/local-env [folder]` | Creates or completes a filled `.env` without showing values (`custom/env/<name>.env` for `docker/`, `docker/sonar/` and a tool) |
| `/run-tools [--down [tool...]]` | Starts the local tools you tick (below, "Local tools"); `--down` stops |
| `/my-docker [--down [stack...]]` | Starts the general containers of `custom/my-dockers/` you tick (below, "General containers"); `--down` stops |
| `/normalize-projects [<project>... \| --from <url \| folder>]` | Lists the state of the projects, or brings one or several into the workspace or up to date (below, "Projects") |
| `/import-workspace <folder>` | Brings the work of an older workspace, losing nothing and showing no secret: repositories copied whole, their worktrees and work clones, folders with no repository of their own, pending work and backlog (below, "Changing the workspace itself") |
| `/question [text]` | Asks the questions of the text, or of Claude's last reply, each in the model of its kind and in your language; every question Claude asks goes through it |
| `/bug-report <what happened> \| --gather <since> [<until>]` | Writes a report of a problem in `custom/bug-reports/`: your text with the time, the session, the operation running, the exact version, the last errors of the execution record (and of the usage log when it is on) and the operating system, with no secret, ready to send to the product; `--gather` puts the reports of a period in one document ordered by severity, ready to become a plan. With the usage log on or off |

The work area's command: `bash scripts/aiwp-cmds.sh --help` (`open`, `start`, `run`, `status`, `push`, `leave`, `record`, `close`, `merged`, `step`, `index`, `up`, `down`, `deploy`, `rollback`, `gate`, `promote`, `prove`, `bugfix`, `apply`, `developer`, `qa`, `checkpoint`, `bring`, `bring-branch`, among others).

Claude Code's own commands that help most here:

| Command | For |
| --- | --- |
| `/rewind` (or Esc twice) | undo file edits and take the conversation back to an earlier point |
| `/clear` | start another request with a clean context |
| `/effort`, `/model` | change the effort and the model |
| `/usage` | see the cost and usage of the session |

## Review

- One round per gate, between the two phases, by the `reviewer` subagent: clean context, read only. Into `developer` it sees only the difference that enters; a `/bugfix --merge` sees all the repos of the fix together against their destination, before any push, and its way down has none; `/promote main` sees everything since the last final tag, widened to callers, dependents and docs. `/promote qa` reviews only the integration, on the published candidate: each change was reviewed at its `/merge`, so it judges whether they work together.
- One `reviewer` per merge, effort `medium` into `developer` and for the integration of `/promote qa`, `high` for `/promote main` and `/bugfix --merge` (one for all the repos of a fix); a range too large for one context is split in parts, in parallel. The brief carries what you authorized, and that is never a finding.
- Three questions: what was asked against what was done (each rule and criterion, proven or not), what went beyond the request (a consequence or unexplained), and what existed and was lost (a behavior, a test or a protection removed or weakened with no request). It reports only defects.
- A **BLOCKER** is only a hard rule, a correctness defect, a change outside the request's scope, a risk a mistake reaches or a proof the request requires now; it is fixed in the clone, and the gate runs again. A **WARNING** is only what the session cannot resolve, a hard rule or a request that breaks a flow: it never sends the branch back; `/merge` shows it in its warnings board, with its case, and you decide (`fix`, `request` or `accept`) before the merge goes on. A small defect within the scope is a **FIX**, applied by the session and named in the summary; nothing else is reported.
- If Claude disagrees with a finding, it brings both positions and you decide.

## Tests a human would run by hand

Each session starts in the default of your workspace and changes with `/pilot`. The start of the session says which mode is in force.

| Mode | Who tests | Boxes | Lasts |
| --- | --- | --- | --- |
| `assisted` | Claude, as in `auto` | yes | the default of a new workspace, until you choose `auto` |
| `auto` | Claude, visual checks included, with the browser the session has | no | your default once you choose it |
| `manual` | you: Claude gives a numbered list with what changed, where to see it, the steps and what to report back, and waits | no | this session only: for a test that needs your eye, a real login or a physical device |

In every mode, unit tests, coverage, lint and the secret scan are Claude's.

The default is kept in `.claude/pilot-mode`, in your workspace only: the custom layer is shared with your team, and a new teammate starts in `assisted` whatever you chose. A workspace updated from a version without this mode, with a project or a prompt log already, starts in `auto`. With `/pilot` turned off in `custom/rules-config.json`, every session is in `auto`.

### The boxes of `assisted`

At the moments a newcomer usually gets the flow wrong, Claude stops before acting with a choice that shows a box next to its options, and waits:

```text
╭─ ASSISTED · Branches · Push to main ─────────────
│ What:  a push straight to main
│ Why:   main moves only by /promote main and /bugfix main
│ How:   work in a clone, /merge, then /promote qa and /promote main
╰─ /pilot auto turns these boxes off ──────────────
```

- **Continue**: the work goes on as you asked. The rules still apply: the push above is still refused.
- **Don't show this again**: the work goes on, and boxes of that kind stop until the session ends. A new session shows them again, until `/pilot auto`.
- **The better way**, where there is one (here "Do it in a clone"): Claude does it that way.

The moments: the first reply of a session; a new task in a session that already closed one (clear the context and start from the request); a commit, push or merge on `developer`, `qa`, `main` or `master`; a change straight in `projects/`; a large or vague request typed in the prompt (`/new-request` first); a change to the read-only core (your own rule in `custom/my-rules/` instead); a secret or a `.env` in the conversation; a refusal of a hook or the gate (in plain words, with the allowed way); and the closing board (what comes next). The boxes only explain: they never change what is allowed or refused, and a subagent never shows one.

## Projects

- Each project is an independent git repository in `projects/`, never part of the core. The list is in `custom/projects.md`.
- **Creating:** ask ("create the project X in projects/client-y"). Claude uses `scripts/init-repo.sh`. The folder of a new project is your decision; if you do not say it, Claude asks.
- **Branches, the git flow `developer` → `qa` → `main`:** the checkout in `projects/` stays on `developer`; the work happens in a clone under `.work/clones/`, on a branch whose type gives its base and its one destination (`python3 -I scripts/git-flow.py table`), and comes back through the gate. `qa` moves only by `/promote qa` (a candidate `vX.Y.Z-rc.N`) and a fix of `qa`; `main` only by `/promote main` (the final `vX.Y.Z` of the candidate you homologated, by a fast-forward) and a fix of `main` (a patch); a fix is opened by `/bugfix qa|main` and published by `/bugfix --merge`. A fix is the next patch of the version published on its branch (`v1.4.6` → `v1.4.7`; on `qa`, `v1.4.2-rc.4` → `v1.4.3-rc.1`). It goes down the chain, `main` → `qa` → `developer`, one step at a time through the gate, with no review; a lower branch changes number only when it holds the version the fix took, and `developer` gets a descent tag `down/<tag>` per fix, never a version. Three locks hold the flow: the branch base (a branch opens only from the base its type gives), the merge lock (a branch brings only its own commits) and the lock of the protected branches (no session moves `developer`, `qa`, `main` or a tag outside the flow's scripts). The flow ends with the tag and deploys nothing: a deploy from it is done when you ask for it (`rules/git.md` "Publications and deploys"). Terraform applies only from `main`, with `aiwp-cmds.sh apply`, at your request and with the plan confirmed.
- **Adopting the flow:** `/normalize-projects` creates `qa` on the remote of each repo (`migrations/0.2.0.md`): on the code published in QA when it finds it by reading only (a candidate tag, an environment tag, a release branch), else on the tip of `main`, after you confirm; `main` never moves. A fix on `main` that never went back to `developer` is recorded for your `/bugfix --merge <work>`.
- **Local Docker:** `aiwp-cmds.sh up <work>/<clone>` publishes a task's copy in its own `agent_` group and never over the final stack; `aiwp-cmds.sh up <repo>` is refused. The final stack changes only on your order, with `/docker-deploy` (`aiwp-cmds.sh deploy`), which first tags the images it replaces; `aiwp-cmds.sh rollback <repo>` goes back to them. A copy has no rollback tag: run `up` again.
- **Workspace projects:** the first line of each project's `README.md` (and of each POC folder's) is a marker with the workspace version it was last normalized with: `<!-- AI-WORKSPACE-PROJECT 0.1.0 -->`. `bash scripts/aiwp-project-state.sh` shows the state of each one. When a message names a project without the marker, or one that a newer workspace version asks something of (`migrations/`), Claude says so and asks whether to run `/normalize-projects <project>`. Saying no never blocks the request; the warning comes back the next time you name the project. `aiwp-cmds.sh open` and the gate show the same warning.
- **Bringing in an existing project:** `/normalize-projects --from <url | folder>` clones it into `projects/` (from a folder, its local branches come along and `origin` points to its real remote; uncommitted changes there are listed, since a clone does not carry them). A project cloned by hand or a POC moved into `custom/pocs/` is normalized the same way: `/normalize-projects <project>`.
- **How a normalization goes:** first, four analysts read a fresh clone and Claude writes a plan in `custom/migrations/`, one line per finding: what goes to your custom layer (company and environment knowledge), what stays in the project as documentation, what changes in it (marker, "How to test", `.env` ignored, instruction files of other tools removed), and the gaps and security alerts it only reports. You approve, edit or drop each line and choose the language of the documentation. Then, after you confirm each push: `developer` on the remote, checkpoint tags `ai-workspace-migration/<date>/developer` and `.../main` on the old heads, `qa` created on the remote where the code published in QA is, else at `main` (the adoption of the git flow, `migrations/0.2.0.md`), a branch `feat/ai-workspace-migration` with the plan in commits and the complete documentation, a test of the branch with you, and `/merge` into `developer`. `main` never moves: production is your `/promote qa`, then `/promote main`. A project already at `0.1.0` only gets `qa` and the new marker, with no analysis. It never rewrites code, writes tests or fixes a security gap: the gaps go to `AI-WORKSPACE-MIGRATION.md` at the project root, and the security alerts (file, line and type, never the value) are shown to you at the end. A POC gets the same analysis and approval, with its changes made in a clone of the repository of the POCs and taken in by `/merge`. Several projects at once (`/normalize-projects acme-back acme-front`, or a folder that groups several repositories): each in its own work and subagent, at most 3 at a time, the rest queued; you still answer every approval of each project, gathered in rounds, each one reply with one block per project (the plans and the language, then the base, the tags and `qa`, then the test); a project you refuse changes nothing and the others go on. It ends with one `/merge` that takes every normalization of the session.
- **POC or local tool:** a POC is a folder of `custom/pocs/`, one repository holding every POC, and is worked on in a clone of that repository (`open <type>/<slug> custom/pocs`); `bash scripts/init-repo.sh --type poc` makes the repository with the first POC and adds each later one through a work clone and `/merge`. The gate runs the test of each POC the work touches, the command under "How to test" of its README. Like `custom/` itself and your tools of `custom/tools/` (one repository the same way), it follows the git flow without `qa` once it has `developer`: a work branch, `/merge` into `developer`, and `/promote main <target>` (`custom`, `custom/pocs`, `custom/tools`; a POC or tool names its type) straight to `main`, no candidate: `custom/` with a final tag, a type repository releasing every POC or tool changed since its last tag, each with its own version and its tag `<item>/vX.Y.Z`, the plan listing those left out; its requests move from `dev` to `main` with it, and a request that also changes a project follows the project's promotions. A tool lives in `tools/`, part of the core, and changes only with the product. Both only need to compile, pass the secret scan and have a README.
- **Ports:** POCs and `docker/` stacks from 20000 up; tools and projects on their conventional port.
- **Language:** English code is recommended in your projects, not required (`rules/rules.md` "Language").
- **Infrastructure:** you do not size it. Without a number from you, it starts at the smallest size that runs the delivery (consumption plan, one node, one region) and ready to grow: the limits are Terraform variables, and the project's docs say which signal tells it is time to scale and how much the next step costs. If you have a real requirement (a volume, a deadline, a budget ceiling), say it in the request and it becomes a requirement. Before creating a resource that is billed, Claude gives the monthly estimate.
- **Ideas:** an idea not yet ready is a request in `custom/requests/to-do/` with `ready` false in the index, in the adjustment size of `templates/request.md` (What, Where, Done when, Effort).

## Docker and the machine's network

Docker creates a network for every compose project and takes its addresses from its address pools. Its default pools include `192.168.0.0/16`, the range of home networks, and Docker checks a collision only when it creates a network. When the machine later joins a network that uses the same range (a laptop that changes Wi-Fi), a Docker network that already holds that address, the router's for example, takes the traffic meant for it: the machine loses the network, and the AI service with it. The workspace guards against that in four places:

- **Install:** the installer installs Docker (it can go on without) and sets its address pools to a range outside the usual home and office ones: `10.213.0.0/16` or the next free `10.x`, and `192.168.255.0/24`, a range home routers rarely use, only when a VPN takes every `10.x` (`docker/README.md`). A pool in `192.168.0.0/16` counts as a conflict, except one inside `192.168.255.0/24`; any pool that overlaps a network of the machine does.
- **Session start:** a hook checks Docker's pools and networks against the networks of the machine (its interfaces, its router, its DNS servers). On a conflict, before any reply, a box shows what collides, the risk and what the fix does, and asks `1. Fix` or `2. Go on without fixing`. No Docker engine answering, or no conflict: nothing shows.
- **Fix:** `aiwp network` shows the same check in a terminal (exit 1 on a conflict); `aiwp network --fix` removes the conflicting networks of a task's copy (containers and networks; volumes and images stay), names the one of another project with the command to remove it, and moves the pools to a safe range, asking before it restarts Docker, since running containers stop (`aiwp network --fix --yes` skips that question, for when you already agreed or there is no terminal to ask in). A fix that needs the administrator password does not run inside Claude Code: it prints the command (message D) to run in a terminal outside it, and then you run `aiwp network` again.
- **Publication:** `up`, `deploy`, `rollback`, `/run-tools`, `/my-docker` and the Sonar `up` run the check first. While it fails, nothing is published and a box (C) offers `1. Fix` or `2.`: for `up` and `deploy`, run the project without Docker in a playground (`aiwp-cmds.sh playground <work>/<clone>`, the app directly on this machine, on a free port of `127.0.0.1`, in `.work/playgrounds/`, with runtimes checked against their checksums and signatures, which needs `gpg`; it loses Docker's isolation, and `close` deletes it); for the others, do not publish now. A publication that leaves a colliding network is taken down at once.

Two hard rules protect the machine: Claude publishes nothing to Docker and creates no Docker network while the check reports a conflict, and it never changes the machine's network (interfaces, routes, firewall, DNS, the network service, Docker's network configuration files outside the fix). Starting, stopping or restarting Docker itself (its service, Colima, `dockerd`) is not such a change, and `docker rm` keeps its own rules. Any other change of that kind is yours, in a terminal.

## Local tools

`/run-tools` shows checkboxes with the tools of this machine, grouped in two questions (observability and consoles; simulators), each with its URL and state, and starts the ones you tick. Unticking a tool that is up stops nothing; `/run-tools --down` stops.

- The container tools (observability, the login and Safe Browsing simulators, the Azurite console) run in one compose project, `claude-cli-agents-tools`: the container console shows them as one group (`tools/compose.yaml`).
- Only this machine's container console shows: docker-ce on Linux and WSL with Docker Engine, Colima on macOS. It is a machine service: `/run-tools` installs it (`make install`) or starts it.
- A tool's configuration lives in `custom/`: `custom/env/<tool>.env` (`/local-env tools/<tool>`) and `custom/config/<tool>/`. Without it the tool is listed as "configuration missing" and does not start; a busy port is shown the same way.
- Each start tags the images it replaces as `<name>:rollback-latest`.
- A tool installed before the group, still running in its own compose project, moves into the group at its first start. A named volume (Azurite's) is copied to the group's name first; the old one stays until you confirm its deletion. When a project's stack still uses one of the tool's networks, `/run-tools` says which, changes nothing, and you stop that stack first.

## General containers

Your general containers, services shared by several projects and third-party images (Postgres, Redis, Kafka...), live in `custom/my-dockers/<stack>/`, one folder per stack, by the rules of `custom/my-dockers/README.md`. `/my-docker` shows checkboxes with the stacks, each with its URL and state, and starts the ones you tick; `/my-docker --down` stops them.

- Each stack is its own compose project, `my-dockers-<stack>`, so it starts and stops on its own and the container console shows one group per stack. Its filled `.env` lives in the stack folder (`/local-env custom/my-dockers/<stack>`).
- A stack starts from the read-only copy of `main` of `custom/` (`.work/custom-main/my-dockers/<stack>/`), with the `.env` and the `data/` folder of `custom/my-dockers/<stack>/`: a new or changed stack runs only after you commit it in `custom/` and promote it (`/promote main custom`); until then `/my-docker` lists it as not on main yet.
- A stack whose bind mount, named volume bound to a host path (`device:`), or secret or config `file:` is written as an absolute path, or resolves outside its folder, is refused with the reason; so is one with a busy port or a missing file or variable. The other stacks ticked still start.
- Each start tags the images it replaces as `<name>:rollback-latest`; `--down` only stops: containers, volumes and images stay.
- No stack yet: ask Claude to write one by the rules of the folder's README; there is no command that generates it.
- A workspace from before the plural keeps its stacks in `custom/my-docker/`: it is never read, `aiwp update` writes nothing of `custom/my-dockers/` beside it and names `aiwp docker-fix`, and `/my-docker` refuses a stack whose data is still under the old name (a volume `my-docker-<stack>_<volume>`, or its `.env` or `data/` in the old folder) until it is moved. Until `main` of `custom/` holds `my-dockers/`, its stacks run from the old folder of the copy, as `my-dockers-<stack>`.
- To move them, run `aiwp docker-fix` (after `aiwp update`, in a terminal or a session): it runs no Docker command and touches no stack; it records the request `docker-fix-my-dockers` in `custom/requests/to-do/`, with the stacks of the old folder, commits it alone on `developer` of `custom/` and pushes it. Then `/request docker-fix-my-dockers` moves each stack: the folder renamed in a fix commit for your `/merge`, each named volume of the old project copied into the new project's and checked equal, the `.env` and `data/` moved, and the stacks that were running pulled and started again. Nothing is deleted or overwritten: the old volumes, containers and images stay for you to clean up, a stack that cannot be carried stays as it was with the reason, and `/promote main custom` stays yours. Run again, it says the request is already recorded; once the fix is merged with the old folder still there, it names what that folder holds.

## Several sessions at once

- **One clone per work.** Each session works in its own clone under `.work/clones/`; two sessions share nothing but the remote. Two cannot open the same branch.
- **The gate by fast-forward.** If another session merged first, phase 2 refuses and the gate starts again with the new base.
- **`scripts/heavy-run.sh`.** Before a task heavy on CPU or GPU (graphics, 3D rendering), it reads the temperature: at 88 °C or more, it waits for 85 °C. Tests, builds and containers run directly, with no queue.
- **A shared resource** (a port, a Compose project in use): two clones of the same project compete for the same ports. Start the stack of one at a time, and tell the session what is already running.

## The usage log

A detailed log of what the sessions do, off by default, to see where an operation spends its time and to report a
problem. `python3 -I -B scripts/usage-log.py on` turns it on, `off` turns it off, `status` shows the state, the folder
and the days kept. On, the hooks write, with no model involved, one JSON line per event in
`logs/usage/<yyyy-mm-dd>.jsonl`, readable only by you and kept 30 days: the start and end of each session with the
version of the installation, each skill or command called, each tool call with its duration, the hooks with theirs,
each refusal or question of a guard, each permission question, each subagent with its model, effort and tokens, and
each of your messages with whether it got an answer, a message sent while the session works included. Only metadata:
never the text of a prompt, a command, the input or output of a tool, or a file. Off, nothing is written and nothing
runs for it. It never leaves the machine. On, the flow probe of the skills also writes there one line per run: the
operation, the item and each check's result; each skill that changes state marks its phases there, and its operation
entry (the numbers of the operation and a line of diagnosis) goes to `logs/usage/operations.jsonl`
(`scripts/operation-report.py --help`).

Optionally, Claude Code's own OpenTelemetry can go to a receiver running on this machine (the maintainers' local
receiver): `python3 -I -B scripts/usage-log.py on --otel [<endpoint>]` (default `http://127.0.0.1:14318`; only
`http://127.0.0.1:<port>` or `http://localhost:<port>` is taken, anything else is refused) adds to the `env` of your
`.claude/settings.local.json` the variables that turn telemetry on, send it to that endpoint and keep the prompts and
the content of tool calls off (`OTEL_LOG_USER_PROMPTS=0`, `OTEL_LOG_TOOL_DETAILS=0`). Your other settings and `env`
keys stay as they are; `off`, or `on` without `--otel`, takes back exactly what it added, and `status` shows the
endpoint or `telemetry: off`. A session already running keeps its environment: the change applies to the next session.
The usage log itself needs no service: the hooks and the transcripts stay its sources.

## The footer, the operation report and bug reports

Every command a session runs for a work goes through the execution record of the work branch
(`bash scripts/aiwp-cmds.sh run <work>/<clone> [--level 1|2|3|4|production] [--class <class>] -- <command>`): the
command, its test level, its start, its duration, its result and the commit it ran on, and for a failure its
signature (the test and its first error line, the same for the same failure) and its class (code, environment,
infrastructure, unstable test).
Every skill that changes state (`/request` at each step, `/merge`, `/promote`, `/bugfix`, `/new-request`,
`/draft-prompt`, `/import-workspace`, `/normalize-projects`, `/archive`, `/changelog-update`, `/commit`, `/push`,
`/docker-deploy`, `/local-env`, `/rules`, `/run-tools`) ends with a footer built from that record by
`python3 -I -B scripts/run-record.py footer`, with the usage log on or off, shown right below the closing board: each test
in words with its result, attempts and time; each subagent with its model, effort, task, time, rounds and the time spent
correcting; each script with how many times it ran and its time; and the work's time, in tests, in subagents and in
correction.

With the usage log on, the same skills also write an operation entry to `logs/usage/operations.jsonl`
(`python3 -I -B scripts/operation-report.py --help`): the total time, the time per phase, the time waiting for you,
the slowest tools, the repeated calls, the refusals, the tokens per subagent and each message of yours left with no
answer (its time and length, never its text), computed by the script from the log and
the transcripts, the same numbers every time it runs on the same events; a background subagent (`claude-sonnet-5-5`,
effort `medium`) only adds one line of diagnosis.

`/bug-report <what happened>` writes a report in `custom/bug-reports/`, yours until you delete it, with the usage log on
or off: your text, the time, the session, the operation running, the exact version, the last errors of the execution
record (and of the usage log when it is on), the operating system and a few lines of context. Secrets are removed before it
is written. You send it to the product yourself;
`/bug-report --gather <since> [<until>]` puts the reports of a period in one document ordered by severity, ready to
become a plan.

## Validating

| What | Command |
| --- | --- |
| A clone or a folder | `/validate .work/clones/<work>/<clone>`, or `bash scripts/validate.sh --path <folder>` |
| Only some checks | `bash scripts/validate.sh --path <dir> --only secrets,markdown` |
| SonarQube, when you want it | `/validate <dir> --sonar` |

The checks live in `docker/compose.yaml`, with a fixed version and digest. A check that already passed for the same content shows as `CACHED` and does not run again; `--no-cache` forces it.

## Changing the workspace itself

- **A session never changes the core.** `AGENTS.md`, `rules/`, `scripts/`, `docker/`, `docs/` and `tools/` are read only: in an installed workspace their files are read only on disk, Claude Code refuses the edit and the hook refuses the write, a `chmod`, a `chown` and a `git init` there. The workspace root is not a git repository: `custom/` and each project are. Your own tools go to `custom/tools/` (`bash scripts/init-repo.sh --type tool`). When a rule gets in the way, Claude writes the proposal in `custom/docs/lessons.md` and tells you.
- **Updates:** a new release reaches the workspace only through `aiwp update`, in a terminal with no session open, which replaces only the core files that changed ([The registry and updating](#the-registry-and-updating)). Opening with `aiwp` only says that one exists.
- **Who changes the product:** a pull request to the product repository, maintained from its root.
- **Your own rules:** `/rules` shows the rules a session loads, with where each comes from, and turns core rules, skills and agents off, replaces a core rule or adds your own, in `custom/rules-config.json` and `custom/my-rules/`; the mandatory core always loads. You can also edit those files by hand. A change reaches the next sessions, never the open one. A workspace that still has `custom/rules/`: rename it with `git -C custom mv rules my-rules`.
- **An older workspace:** `/import-workspace <folder>` brings its work, never changing it: a script reads it and asks Claude only what needs judgement (is this repository a project, which project, POC or tool a backlog item is about), each question with its evidence. Its folders with no repository of their own (code found by its files, not only a manifest; a project in parts is one folder) come to you in three rounds of checkboxes, POCs, then tools, then projects, each with its evidence in one line (size, kinds of files, manifests, how much history the older workspace's own repository has of it): what a round takes leaves the next ones, and what none takes is left behind. A repository of its own outside its projects folder comes to the rounds too. What you take is the project: it is copied whole, as it is, with every repository and worktree inside it (none asked or copied on its own), and brought: a project as a new local repository in `projects/` with no remote (add one before you normalize it), with the history the older workspace's own repository has of that folder when its objects are whole; a POC or a tool into the repository of its type, `custom/pocs/` or `custom/tools/`, with its row in its index and the history of its own repository when it has one: a type with no repository yet gets one, with the items on its `developer`; a type whose repository exists gets them in a work clone, in one commit on `feat/import-<slug>`, its branch pushed by the clone's hooks like any work, and they enter by your `/merge` of that work. Only what may be committed is: its `.env` files, keys, ignored files, build folders and files gitleaks flags stay in the copy, uncommitted, listed by path in its `.git/info/exclude` (from a work clone, also copied to `custom/<type>/<name>/` and listed there) and named in the plan, their values never shown; a history comes whole, what gitleaks finds in it named in the project's pending-work request (into `custom/`, a history with a finding stays on a local ref that no push carries; every other ref of a POC's or tool's repository, its branches, tags and stash entries, goes to local refs of `custom/` that no push carries, its git folder, worktrees and work clones copied whole under `projects/.imported/.custom/`, the branches of its work clones not in it on local refs of `custom/` too). A destination can be renamed (`answer <C-n> <kind> --name <name>`). A folder of documents only is judged from its list of files, none opened. You get a plan: every project with where it goes, its size and `import` or `skip` (leave out the heavy ones you do not need), the branches of its worktrees and work clones that come along, the pending work (each repository is copied whole, with its uncommitted files, stashes and every branch; its worktrees and work clones are copied under `projects/.imported/`; hooks and settings that would run a command are disabled in the copies, a submodule's, a bare or nested repository's too, so nothing in a copy runs; a request per project lists what came to review), the links (every link stays a link: one that names a place the import copies is pointed at its copy; one that names any other place, in the older workspace or outside it, is a question for you, one per place, recommending to bring it into the workspace, or keep the link as it is, or remove it; a link of a git folder is never kept pointing outside; the plan can be written while one is open, and apply waits for your answer; the plan lists every link with its target before and after, the pending-work request each with the one it got, and no write of the import ever follows a link out of the workspace), the backlog items that become requests (asked after the rounds, so an item about a folder you took, POC, tool or project, keeps it as its project), what is not imported, and every folder of the older workspace in one bucket (brought, its own, scratch, left behind with why). It ends inviting adjustments in your own words ("X is a tool", "leave Y"): the plan is written again, and nothing is applied until you confirm it. A workspace copied from another machine, or a snapshot taken while git was writing, is handled as it is: worktrees whose pointers name the old path are counted once with their branch and pointed at the copy, and refs to a missing object come as they are, named. Its rules are only listed: they were written for another way of working and could block this one; bring one by hand with `/rules add` if it is worth it. Nothing is written before you confirm, and `custom/` is not pushed; a repository whose remote is a local path keeps it, and apply names it at the end. Then `/normalize-projects <project>` brings each project to the workspace's standards.
- **Lessons:** when something goes wrong because of how the work was done, Claude writes one dated line in `custom/docs/lessons.md`. That file is not loaded in sessions. Review it from time to time and decide, line by line: it becomes a hook (no exception allowed), a sentence in a rule, or it goes.
- **Before adding a rule, ask:** does Claude already do it right without it? Can a hook guarantee it? If the answer to either is yes, the rule does not go in.

## When something goes wrong

| Symptom | What to do |
| --- | --- |
| Claude edited what it should not | `/rewind`, or Esc twice; in a clone, `git restore <file>` as a last resort |
| A command, a skill or a subagent does not show | `bash scripts/setup-claude.sh` and restart the session |
| The hook asks or refuses where it should not | write it in `custom/docs/lessons.md`; the set is in `scripts/guard-bash.py` (`bash scripts/guard-bash.sh --help`) |
| "NOT pushed" in the clone | the pre-push hook refused (a secret, a `.env`) or the remote did not answer: read the output, rewrite the branch in the clone if needed, and `aiwp-cmds.sh push` |
| "The secret scan did not run" | Docker did not answer: start Docker and run `aiwp-cmds.sh push`; the commit stays in the clone until then |
| Box "DOCKER NETWORK CONFLICT" or "DOCKER PUBLISHING BLOCKED", or `aiwp-cmds.sh` exits 3 | a Docker network or address pool collides with the machine's network: choose `1. Fix` or run `aiwp network --fix` ("Docker and the machine's network") |
| The publication to Docker went wrong | `bash scripts/aiwp-cmds.sh rollback <repo>` goes back to the previous image of the final stack; a task's copy has no rollback: run `up <work>/<clone>` again |
| `heavy-run.sh` exited with 75 | nothing ran: the machine did not reach 85 °C in 30 minutes. The output has the last reading; run it again later |
| The gate refused phase 2 | the base moved, or the clone changed after phase 1: the gate runs again |
| A rule blocks the simplest solution | Claude stops and shows the options. You can override any rule |

## Where everything is

| What | Where |
| --- | --- |
| What applies in every session | `AGENTS.md` |
| Rules by topic | `rules/*.md` |
| Subagents and commands | `rules/agents/`, `rules/skills/` |
| Hooks and permissions | `rules/agents/settings.json`, `scripts/guard-bash.sh`, `scripts/guard-subagent-model.sh`, `scripts/aiwp-cmds.sh` (the clones' hooks and `Stop`) |
| Scripts | `scripts/README.md` |
| Validation tools | `docker/README.md` |
| Decisions | `docs/decisions/` |
| Lessons | `custom/docs/lessons.md` |
| Written requests | `custom/requests/` (in the custom layer) |
| Requests (`to-do/`, `doing/`, `dev/`, `qa/`, `main/`), plans, the archive | `custom/requests/`, `custom/plans/`, `custom/archive/`, asked through `bash scripts/aiwp-cmds.sh index` (`rules/index.md`) |
| Company: cloud, visual identity, projects and ports | `custom/` (`custom/README.md`) |
| Work clones, worktrees and drafts: what exists nowhere else | `.work/` (outside git; the clones in `.work/clones/<work>/`, `aiwp-cmds.sh status`) |
| Temporary files, deletable at any time | `tmp/` |
| The usage log, when on (`scripts/usage-log.py status`) | `logs/usage/` |
