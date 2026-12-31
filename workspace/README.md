# Claude CLI Agents Workspace

<p align="center"><img src="assets/logo.png" alt="Claude CLI Agents Workspace" width="320"></p>

A workspace to develop with the **Claude Code CLI**: you say **what** you want, and Claude decides **how**, working in an isolated clone where everything is allowed. The heavy checks and the questions for you stay in one place: the gate that takes the work to the project's base.

> **Made for the CLI.** Hooks, permissions, skills and session names were designed and tested in the terminal Claude Code (`claude`). The Claude app (desktop or web) and the IDE extensions can probably open the workspace, but they may handle hooks, permissions and commands differently; there, what this README describes is not guaranteed.

## Get involved

This workspace grew out of daily use: making mistakes, measuring and simplifying. It gets better with every person who uses it on a real project.

Found a better way to do something? Fixed a bug? Wrote a hook that saves questions, a clearer rule, a useful tool? **Share it** as a pull request to the product repository (its README explains how).

- **Bug or idea:** open an issue with what happened, what you expected and how to reproduce it.
- **What is yours stays with you:** company, projects, visual identity and requests live in your custom layer (`custom/`), never in a pull request.
- **A new rule:** prefer a hook or a tested script to more text, and say what the change adds to or removes from every session (a step, a question, loaded text).

## Quick start

From zero to the first merged work, in six steps.

**What you need:**

- **Linux.** On Windows, only through **WSL2**: install a Linux distribution (Ubuntu, for example) and do everything inside it, with the same layout as on Linux. The workspace, the projects, Docker and `claude` live in the WSL file system (`~/...`), never in `/mnt/c`. There is no native Windows version.
- The Claude Code CLI installed and logged in: `claude` opens a session.
- `git`, Docker Engine (28 or later for a task's Docker copy), `bash` and `python3`. The installer installs Docker by default (Colima with Homebrew on macOS, Docker CE with `get.docker.com` and `sudo` on Linux and WSL) and sets its address pools; you can go on without it, and what needs Docker says so.
- **Optional, but very important: the observability stack** (`tools/observability/`, a local Grafana on <http://localhost:3000>). The workspace works without it, but it is what shows what each session costs, in tokens, time and model, and `scripts/performance/measure.py` only measures with it up. Without measuring, there is no way to know whether a change to the rules made the work better or worse. Once your session is open (step 4), run `/run-tools` and tick Observability, then follow its README to turn on the Claude Code telemetry.
- **Recommended: [Claude in Chrome](https://claude.com/chrome)**, the extension that lets Claude open pages in your Chrome, click, read the console and take screenshots. With it, Claude checks layouts and screen flows on its own, as a person would by hand (`/pilot auto`). Install the extension in Chrome and connect it to the session with `/chrome` ([how to use it](https://code.claude.com/docs/en/chrome)). It does not work in WSL: on Windows, those tests stay with you (`/pilot manual`).

### 1. Create your workspace

The installer of the product repository (its README) installs the `aiwp` command and creates your workspace: it asks
for the folder, which must be new or empty (or takes it as an argument or in `AIWP_WORKSPACE`). To create another one:

```bash
aiwp new ~/my-workspace
cd ~/my-workspace
```

The core of the workspace is read only, and the workspace root is not a git repository: `custom/` and each project are the repositories. Every workspace is listed in the registry of the data folder (`aiwp list`; `aiwp forget <folder>` removes an entry and never touches the folder). New releases arrive only by command: `aiwp update`, in a terminal with no session open, lists the registered workspaces and asks to update all, choose which, or cancel; it replaces only the core files that changed, and your `custom/`, `projects/`, `.work/` and `tmp/` are never touched, but for the one move of the work an older version kept in `tmp/` to `.work/` ([usage](docs/usage.md#the-registry-and-updating)). `aiwp` only says when a new release exists. When a session starts and a new release exists, Claude tells you; close the session and run `aiwp update` in a terminal (Claude never runs it: it changes the rules of the open session).

To remove a workspace, give write permission back first, since the core is read only: `chmod -R u+w <folder> && rm -rf <folder>`. Your custom layer and projects go with it: push them first.

### 2. Connect your custom layer

The custom layer is a **private repository of yours** that holds what belongs to nobody else: your company, the cloud and the tenant, the visual identity, the list of your projects, the requests (pending, in qa, in production), the lessons, your own POCs (`custom/pocs/`) and tools (`custom/tools/`), each type one repository it ignores, your general containers (`custom/my-dockers/`) and the filled `.env` files (`custom/env/`, never committed). Create an empty repository on your git server: `aiwp new` asks for its URL (or takes it with `--custom <url>`) and clones it into `custom/`; an empty repository gets a skeleton and a first commit.

Just want to try it out? Leave the URL empty: `aiwp new` creates a local repository with the skeleton, and you can give it a remote later (`git -C custom remote add origin <url>`). What goes in the layer is in `rules/rules.md`, section "Custom layer".

### 3. Bring in a project

A project that already exists, in the session (step 4): `/normalize-projects --from <url of your project or its folder> --name my-app`. It clones the project into `projects/my-app` and normalizes it (how it goes: [docs/usage.md](docs/usage.md), "Projects"). A project you clone by hand, or a POC you move into `custom/pocs/`, works too: the session warns that it is not a workspace project yet and asks to normalize it.

`developer` is the work base; the normalization creates it when the remote lacks it, after asking. A new project: `bash scripts/init-repo.sh --type project --name my-app`, already marked as a workspace project.

### 4. Open the session at the root

```bash
aiwp
```

`aiwp` checks for a new release (it never updates), runs `scripts/setup-claude.sh` and starts `claude`; arguments for `claude` go after `--`.

`setup-claude.sh` also sets `AIWP_COMPONENTS` for the session: the folder `scripts/components/`, whose programs the work area (`scripts/aiwp-cmds.sh`) runs. To run that script in your own terminal, export it first: `export AIWP_COMPONENTS=<workspace>/scripts/components`.

Always at the workspace root, even to work on a project: that is where the rules and hooks apply. Recommended: Claude Code's auto mode. The workspace leaves to it the judgment of what is destructive and keeps in hooks only what must never happen. Claude replies in your preferred language, asked when the workspace is created (the Claude Code setting `language`), or else in the language you write in.

A new workspace starts in the `assisted` mode: at the moments a newcomer usually gets the flow wrong (a push to `main`, a change straight in `projects/`, a long session), Claude shows a short box saying what is about to happen, why, and the workspace's way, then asks: continue, don't show this kind again in this session, or do it the better way. The boxes never change what is allowed. `/pilot auto` turns them off for good; `/pilot assisted` brings them back.

### 5. Ask

```text
in my-app, create a GET /health endpoint that answers 200 with the application version
```

Claude asks only what keeps it from starting and opens a clone in `.work/clones/<date>-<subject>/my-app/`. It says the path and works only there, with tests. Each commit goes to the remote by itself, after a secret scan.

### 6. Take it to the base

```text
/merge
```

`/merge` takes no argument: it takes every ready clone of this session, all in one `/merge`, each into the branch its type gives (`developer` for an ordinary branch). The gate brings `developer` up to date, runs the test of the difference (the tests `scripts/execute-before-commit.sh` names with the base) and the validations, looks for secrets, shows what leaves the base and asks for a review against your request. You are asked only if something shows up that the request does not explain. Then `developer` moves to exactly the commit that passed. `/merge` also writes the entries of the project's `CHANGELOG.md` under `Unreleased`, with no version, before the gate.

**Next:** for larger requests, build the request with `/new-request` and run it with `/request`; the session is named after the request (`acmep-rq-login-sso`), then `acmep-rq-done-login-sso` when it ends and `acmep-rq-closed-login-sso` once merged, so the session list shows where each request is; a session with no request is `ai-acmep-01`, `ai-acmep-02`... Here `acmep` is the tag of the workspace, which `aiwp new` asks for; with no tag the names are `rq-login-sso` and `ai-workspace-01`. The full guide is in [docs/usage.md](docs/usage.md).

## How it works

1. **A question or reading:** Claude answers; nothing is opened.
2. **A change to a project or a POC:** a clone in `.work/clones/` (`bash scripts/aiwp-cmds.sh open`). Inside it Claude works without asking (commit, rebase, reset, the task's own Docker copy), and the branch is always on the remote: a hook does not let the reply end with a commit only on the machine.
3. **Base:** `/merge`, typed only by you, goes through the gate, in two phases (verification, review against the request, merge of the verified commit). A task ends with its Docker copy published and a closing board: addresses, what to test, and `/merge` or `close --discard`.
4. **Waves:** in a plan in steps, each step closes with a commit, a resume request in `custom/requests/` and a board of what was done and what is left. The next step starts in a new session.

## What never happens without you

- **`projects/` stays on `developer` and changes only through the gate.** A hook refuses any git write in `projects/` or in the core outside it.
- **Homologation, production and the cloud only at your request.** Every project follows the git flow `developer` → `qa` → `main`: `qa` moves only by `/promote qa` (a candidate `vX.Y.Z-rc.N`) or a fix of `qa`, `main` only by `/promote main` (the final `vX.Y.Z` of the candidate you homologated) or a fix of `main` (a patch): `/bugfix qa|main` opens and works the fix, publishing nothing, and `/bugfix --merge` publishes it, each typed by you; under your order the branches, merges, pushes and tags of that operation run with no further question, within the flow's locks. The flow ends with the tag and deploys nothing. A publication or a deploy of any kind (a package in a feed, an image in a registry, an application in a cloud) happens when you ask for it, in a request or in a message, from any branch: each command that reaches another system follows Claude Code's permission mode, and Claude reads it back from where it went before saying it is done. Terraform applies only with `bash scripts/aiwp-cmds.sh apply`, from `main` and with the plan confirmed.
- **Deleting a database asks for your confirmation**: a Docker volume, `DROP`, `dropdb` and the like.
- **Docker never takes your network:** a session checks Docker against the machine's network at its start and offers the fix (`aiwp network --fix`); while a conflict lasts nothing is published to Docker, and Claude never changes the machine's network (`docs/usage.md`, "Docker and the machine's network").
- **A task's Docker copy is free:** `bash scripts/aiwp-cmds.sh up <work>/<clone>` publishes it in its own `agent_` group, on ports 61000-65535, never over the final stack. The final stack changes only by `/docker-deploy`, which tags the replaced images first; `rollback <repo>` goes back to them.
- **A secret does not leave the machine:** the scan runs before each push and again at the gate.
- **The session does not change the workspace:** rules, scripts, hooks and tools are read only and change only with a new release. `guard-bash` refuses a `chmod`, `chown` or `git init` that reaches the core, and `aiwp update`, `rollback`, `repair`, `forget` and the opening inside a session.
- **The rest follows Claude Code's permission mode.**

The hooks: `scripts/guard-bash.sh` (git, Terraform, databases, secrets, the read-only core; `--help` lists everything), `scripts/release-notice.sh` (at the start of a session, says when a new release exists), `scripts/guard-subagent-model.sh` (the model of each subagent), the `Stop` hook of `scripts/aiwp-cmds.sh` (commits not on the remote), `scripts/session-title.py` (the session name, at the start and at each prompt, and the warning about a project named in the message that has no marker or is out of date), `scripts/prompt-log.py` (the prompt log; at the start of a session, the summary of the last day) and `scripts/ask-question-format.py` (the check that every question Claude asks you, built by the question skill `/question`, is in the model of its kind: a decision, with the problem, a real example, the alternatives with their result, a recommendation and the decision; a confirmation; a choice; a selection; a request for information). The design: [docs/decisions/0001-base-design.md](docs/decisions/0001-base-design.md).

## Commands

| Command | Does |
| --- | --- |
| `/merge` | Takes every ready work of this session's clones, with no parameter, each into the one branch its type gives (`developer` for an ordinary branch), through the gate, writing the `CHANGELOG.md` entries under `Unreleased`; never promotes and never deploys |
| `/promote qa [<project>...]` | Promotes the last version of `developer` to `qa` in the projects you choose and the ones they depend on: the candidate version `vX.Y.Z-rc.N` with its `CHANGELOG.md` section, the build, `qa` by a fast-forward and the tag, then the test of the difference and the review of the integration on the published candidate; returns the tag and the commit to deploy |
| `/promote main [<project>...]` | Promotes the homologated candidate of `qa` to production: the final version `vX.Y.Z`, the dependencies made final, the full suites (only what changed and what it affects, all consolidated), a final review per project, `main` by a fast-forward (a pull request when `main` is protected) and the tag, then the cycle closed on `qa` and `developer` |
| `/bugfix qa\|main [<description>]`, `/bugfix --merge [<work>]` | Fixes `qa` or production from its last version, in every repository the fix touches as one unit: `/bugfix qa\|main` opens and works the fix, publishing nothing; `/bugfix --merge` runs it to its end with no question: the gate and one review of all its repositories before any push, a new candidate `rc.N` or a patch `vX.Y.(Z+1)` with its tag in every repository or none, the fix taken down `main` → `qa` → `developer` with no review on the way, and its works closed |
| `/changelog-update [<project>... \| custom]` | Numbers the groups waiting in a changelog's `Unreleased` into dated versions in the normal flow, with no promotion or tag: a work clone, a request in `doing` listing the versions, the file checked, then `/merge`; only when you ask |
| `/docker-deploy [developer\|main] [<repo>]` | Updates the final local Docker stack from `developer` or `main`, with rollback tags and no volume deleted; only at your request |
| `/commit [--all] [--repo <dir>]` | One commit per logical change, in a clone or in `custom/` |
| `/push [--repo custom \| <work>/<clone>]` | Pushes `custom/`, or pushes again a clone whose automatic push failed |
| `/validate [folder] [--only <checks>] [--sonar]` | Runs the validations in Docker and, optionally, SonarQube |
| `/draft-prompt [screen] [text \| file]` | Organizes a loose text (dictated, transcribed, typed in a hurry) into a plan in your language, with the gaps as questions; saves it in `custom/plans/planning/` with its criticality and priority in the index, on a work branch of `custom/` that `/merge` takes into `custom/`, or only prints it with `screen`; `--drop <name> [reason] [--by <name>]` drops a plan still in planning, asking nothing |
| `/new-request [ideas \| plan \| file]` | Turns your ideas, or a plan of `/draft-prompt`, into a request of the right size (adjustment, feature or system), with the model and effort of each step; asks only what blocks, saves it in `custom/requests/to-do/` with its entry in the index, on a work branch of `custom/` that `/merge` takes into `custom/`, and shows a summary; `--status` lists what exists, read only (`to-do` in the order of `next`; `--doing`, `--open`, `--done`, `--archive <days>`) |
| `/request [name \| path \| text]` | Runs a written request from its first step not done, or does what you typed at once, one step at a time given by a program (`bash scripts/flow.sh`), recording the start and end of each step, and names the session after it (`<tag>-rq-<words>`, then `<tag>-rq-done-<words>` with its closing board); `/merge` moves it to `dev` (the session `<tag>-rq-closed-<words>`), `/promote qa` to `qa` and `/promote main` to `main`; `--status` shows what this session is doing (steps, percent, time and forecast); `--drop <name> [reason] [--by <name>]` drops a pending request, asking nothing |
| `/archive [--plans \| --requests] [--days N]` | Moves the requests in production and the plans promoted for more than N days (default 7) to `custom/archive/`, listed first, in one commit; only when you ask, and nothing there is read unless you ask |
| `/rename-workspace <text>` | Names this session `<tag>-rq-<text>` (lowercase, no accents, words joined by hyphens; `-02` when another open session holds it); opens nothing, and offers a clone with a branch of the same words |
| `/profile <developer\|architect\|qa\|reviewer> <task>` | Runs one task in exactly one profile, in this session, until it ends ("profile `<x>` ended"); a new session is recommended after it. The reviewer here is no gate approval. Shortcuts: `/profile-dev`, `/profile-architect`, `/profile-qa`, `/profile-reviewer` |
| `/rules [exclude <name> \| include <name> \| add <subject> \| replace <rule> \| lessons]` | Shows the rules, skills and agents a session loads and where each comes from; turns core ones off or on, replaces a core rule or adds your own, in `custom/rules-config.json` and `custom/my-rules/` (the mandatory core always loads); `lessons` proposes own rules from the tagged lessons |
| `/pilot [assisted\|auto\|manual]` | Shows or changes the mode: `assisted` (the default of a new workspace: Claude runs the tests a human would run by hand and explains the flow in short boxes), `auto` (the same, without the boxes) or `manual` (you run those tests, this session only); `assisted` and `auto` become your default |
| `/local-env [folder]` | Creates or completes the filled `.env` from `.env.example`, without showing values: for `docker/`, `docker/sonar/` and a tool of `tools/`, in `custom/env/<name>.env` |
| `/run-tools [--down [tool...]]` | Checkboxes with the local tools of this machine (observability, the simulators, the Azurite console, this machine's container console); starts the ones you tick, in one compose group, after saying what each one lacks; `--down` stops |
| `/my-docker [--down [stack...]]` | Checkboxes with your general containers, the stacks of `custom/my-dockers/` (Postgres, Redis...: one compose project each, `my-dockers-<stack>`); starts the ones you tick, after saying what each one lacks, and refuses a stack whose bind mount is absolute or outside its folder; `--down` stops them, keeping volumes and images |
| `/normalize-projects [<project>... \| --from <url \| folder> [--name <path>]]` | Lists the state of every project and POC; or analyses each one named (four analysts, a plan you approve, the language of its docs) and migrates it on a tested branch, with checkpoint tags, into `developer`, and creates `qa` on the remote (the adoption of the git flow); several projects run in parallel (at most 3 at a time), with every approval asked per project, and end in one `/merge` |
| `/import-workspace <folder>` | Brings the work of an older workspace of yours, losing nothing and showing no secret: its repositories copied whole into `projects/` (you choose which, seeing each one's size; every ref, stash and uncommitted file kept, nothing of them run), its worktrees and work clones copied with them, their branches, its pending work and its backlog as requests (an item about a project, POC or tool it brings keeps it as its project); its folders with no repository of their own and its other repositories, which you classify as POC, tool or project in rounds of checkboxes, copied whole and brought with their history when there is one (a project as a new local repository, a POC or a tool into the repository of its type, `custom/pocs` or `custom/tools`, made when it does not exist yet, else through a work clone you take in with `/merge`; only what may be committed is, the rest kept local); every folder accounted in the plan; its rules are listed, never imported |
| `/question [text]` | Asks you each question of the text, or of Claude's last reply, built in the model of its kind (a decision, a confirmation, a choice, a selection, a request for information) and in your language; every question Claude asks goes through it (`rules/questions.md`) |
| `/bug-report <what happened> \| --gather <since> [<until>]` | Writes a report of a problem (your text, the time, the session, the operation, the exact version, the last errors, the operating system; no secret) in `custom/bug-reports/`; `--gather` puts a period's reports in one document by severity |

The work area has its own command: `bash scripts/aiwp-cmds.sh --help` (`open`, `start`, `run`, `status`, `push`, `record`, `close`, `up`, `down`, `deploy`, `rollback`, `gate`, `promote`, `prove`, `bugfix`, `apply`, and `developer`, `qa`, `checkpoint`, `bring`, `bring-branch` for the normalization and the import, among others). Claude Code's own commands still apply: `/rewind`, `/rename`, `/usage`.

## Prompt project

To write requests outside the development session, create a project in Claude just for that: paste into its instructions everything below the `<!-- paste below -->` marker of `rules/request-writing.md` and connect the workspace folder as reference. `/new-request` follows the same file inside the workspace.

## Local environment

- Validation in Docker: `bash scripts/validate.sh --help`. SonarQube, optional: `bash scripts/sonar.sh --help`.
- Measuring the workspace's performance: `python3 -I -B scripts/performance/measure.py --name <name>` (with observability up) writes `custom/performance/<date>-<name>.md`, compared with the previous measurement and the last five.
- Tasks heavy on CPU or GPU (graphics, 3D rendering) go through `bash scripts/heavy-run.sh`, which waits for the machine to cool down; tests and builds run directly.
- Tools in `tools/`: the local Grafana for the Claude Code telemetry (`tools/observability/`, on <http://localhost:3000>), the container consoles, login and Safe Browsing simulators, the Azurite console, the usage report and the Fable alert. Each one has its README ([tools/README.md](tools/README.md)); `/run-tools` starts them, the container tools in one compose project, `claude-cli-agents-tools`. The ones that take settings read `custom/env/<name>.env` (`/local-env tools/<name>`) and `custom/config/<name>/`. Your own tools live in `custom/tools/`, one repository holding every tool (`bash scripts/init-repo.sh --type tool`).

## Layout

- `AGENTS.md`: Claude's entry point (loaded by `CLAUDE.md`). What applies in every session, in one page.
- `rules/`: rules by topic, the subagents (`rules/agents/`), the commands (`rules/skills/`) and the hooks and permissions configuration (`rules/agents/settings.json`).
- `scripts/`: the work area, the gate, the hooks, validation and repository creation (catalog in [scripts/README.md](scripts/README.md)); in `scripts/components/`, the components the work area runs.
- `docker/`: validation tools in containers.
- `docs/`: usage guide, overview and decision records.
- `assets/`: the project's logo (`logo.png`, `logo-white.png`) and the icon cut from it (`icon.png`).
- `tools/`: the product's local tools, part of the core.
- `templates/`: the forms you copy and fill in: a functional request (`templates/request.md`), whose smallest size, an adjustment, also holds an idea; and `templates/docker-fix-request.md`, the request `aiwp docker-fix` fills in and records for you.
- `VERSION` and `CHANGELOG.md`: the installed release and what each release changed.
- `projects/`: one independent git repository per project, never part of the core.
- `custom/`: your custom layer, a git repository of its own, with your POCs in `custom/pocs/` and your tools in `custom/tools/` (one repository per type, which it ignores), your general containers (shared services and third-party images, one stack per folder) in `custom/my-dockers/`, and the filled `.env` files in `custom/env/` (git-ignored). Performance measurements live in `custom/performance/`. The prompt log, per project and per week, lives outside it, in `logs/prompts/` at the workspace root, never versioned (`scripts/prompt-log.py`).
- `.work/`: what exists nowhere else, outside git: the work clones (`.work/clones/`, one per request), the worktrees (`.work/worktrees/`) and the default request of `/request` (`.work/request.md`); and what a running stack, playground or promotion uses (`.work/deploy/`, `.work/playgrounds/`, `.work/release-tests/`).
- `tmp/`: temporary files only; it can be deleted at any time, even while something runs.
