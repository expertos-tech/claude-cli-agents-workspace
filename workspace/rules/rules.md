# rules.md

## Index

- `AGENTS.md` holds what applies to every session and the list of these files.
- `rules/agents/`: subagent definitions and the Claude Code settings. `rules/skills/`: commands, one `<name>/SKILL.md` each. Both are the source of `.claude/`.
- `rules/request-writing.md`: instructions of the separate Claude project that only writes requests, and the procedure of `/new-request`; its section "Organize" is also the one of `/draft-prompt`.
- `docs/decisions/`: decision records of the workspace (`rules/docs.md`). Read the ones a rule change touches before proposing it.
- `custom/docs/lessons.md`: lessons, not loaded in sessions (`AGENTS.md` "When a rule gets in the way").
- A change to the workspace updates `docs/` and `README.md` in the same commit, and the translations of the documents it changed (`i18n/` of the product repository).

## Workspace layout

- The workspace root holds the core: workspace files (`AGENTS.md`, `rules/`, `scripts/`, `docker/`, `docs/`, `assets/`, `templates/`, `projects/README.md`) plus `tools/`. Installed, the root is an installation, not a git repository (the repositories are `custom/` and each project), and the core is read only: it changes only by an update the person runs in a terminal, with the session closed (`aiwp update`; `guard-bash` refuses it inside a session). When the session start reports a new workspace version, tell the person to close this session and run `aiwp update` in a terminal; never run the update yourself. NEVER put project code in the core, and never write a file there: what the workspace generates goes to `custom/`, `projects/`, `.work/`, `tmp/` or a tool output folder (`scripts/aiwp.sh _writable`).
- `.work/` holds what exists nowhere else: an unpushed commit, an uncommitted text, a work clone, a worktree, a draft; and what a running stack, playground or promotion uses (`.work/deploy/`, `.work/playgrounds/`, `.work/release-tests/`, and `.work/custom-main/`, the read-only copy of `main` of `custom/` the container stacks start from). `tmp/` holds only temporary actions whose deletion affects neither the person nor the installed workspace, and can be deleted at any time, even while something runs. Anything that would be lost or broken with `tmp/` goes to `.work/`.
- The detailed usage log is off by default; `python3 -I -B scripts/usage-log.py on|off|status` turns it on and off and shows it (the flag `.work/usage-log/on`). Turn it on or off only when the person asks. On, the hooks record, with no model, one JSON line per event in `logs/usage/<yyyy-mm-dd>.jsonl`, kept 30 days: the start and end of each session with the installation's version, each skill or command called, each tool call with its duration, the hooks with theirs, each refusal or question of a guard, each permission question, each subagent with its model, effort and tokens, and each message of the person with whether it got an answer. Metadata only: never a prompt, a command, a tool's input or output, or a file's content. Off, no hook writes and no subagent runs for it. Only the hooks write `logs/usage/`: never write there. `on --otel` also sends the next sessions' Claude Code telemetry to a receiver on this machine only (`http://127.0.0.1:<port>`), with prompts and tool details off (`scripts/usage-log.py --help`).
- `projects/`: each project is an independent git repo, cloned or created there. Any folder of `projects/`, at any depth, may be a repo, inside another repo too: the structure is the developer's choice, and no tool refuses one. A path belongs to the nearest `.git` above it; whether a repo ignores the repos inside it is its own choice. A project is the top folder of `projects/` a promotion names (`python3 -I scripts/flow-projects.py --help`): one repo, a repo that holds others (its root repo), or a plain folder of repos. Subfolders are git-ignored; `projects/README.md` is part of the core. `scripts/lib/projects.sh` holds the rule of which folder is a repo.
- Folder of a new project in `projects/`: decided by the human, in the request. None given: ask before creating the project, never pick the folder.
- New or cloned project: add a row to the table in `custom/projects.md` (path relative to `projects/`; repo URL; purpose; the language of its documentation, once `/normalize-projects` asked it).
- `tools/`: the product's local support tools, part of the read-only core; one folder per tool: `tools/<name>/`. A tool with a UI shows the project's identity, never the custom layer's: the name Claude CLI Agents Workspace and the logo or icon of `assets/`.
- `custom/tools/`: your own tools, in the custom layer; one folder per tool: `custom/tools/<name>/`, with its `history.txt` when it keeps one. A new tool of yours never goes into `tools/`, which only an update changes.
- `custom/pocs/`: POCs (experiments, hypothesis validation), in the custom layer; one folder per POC: `custom/pocs/<name>/`.
- Each POC and each tool of yours is a git repository of its own, which `custom/` ignores (its line `/<pocs|tools>/<name>/` in `custom/.gitignore`); `bash scripts/custom-repos.sh` makes one from a folder `custom/` tracks, with the history of that folder (`migrations/0.2.0.md`). It keeps its own conventions and, like `custom/` itself, follows the git flow without `qa` (the kind `custom` of `python3 -I scripts/git-flow.py table`): a work branch from `developer`, `/merge` into `developer` after the tests of what changed, and `/promote main <target>` (`custom`, `custom/pocs/<name>`, `custom/tools/<name>`) from `developer` straight to `main` with a final tag `vX.Y.Z` (or its own format holding the version), no candidate and no `fix-qa/` or `fix-main/` branch. A new one is born with `developer` (`custom-repos.sh apply`, so `init-repo.sh` and `/import-workspace` too), and so is a new `custom/` (`aiwp new`); an older one gets it from `aiwp update` (`bash scripts/custom-repos.sh adopt`: `developer` from `main`, pushed where there is a remote). One with no `developer` yet works as before: its branch is `main`, and each published version gets its tag on the commit of `main` that publishes it, made by `bash scripts/custom-repos.sh tag`.
- The checkout of `custom/` stays on `developer`, where the registry and the work enter: the commits the scripts make there by path (requests, plans, the index, lessons) land on `developer` and reach `main` by `/promote main custom`. The container stacks of the person start from `.work/custom-main/`, a read-only copy of `main` of `custom/` (`bash scripts/aiwp-cmds.sh custom-main`), made again by every `/promote main custom` and by `aiwp update`, so a stack never runs what was not promoted. What is local to a stack and never versioned stays in the checkout of `custom/`, outside the copy: its filled `.env` (`custom/my-docker/<stack>/.env`, given to compose by `--env-file`) and its data folder (`custom/my-docker/<stack>/data/`, mounted from there); never write in the copy. `bash scripts/custom-repos.sh check` names a version of its `CHANGELOG.md` with no tag, and `open` and the gate print it.
- Names: kebab-case, by business purpose.
- Create a project, POC or tool only with `bash scripts/init-repo.sh` (its `--help`): a new project or POC starts with the marker (below); a new POC or tool is created as a repository of its own (branch `main` with `developer` on the same commit, a first commit, ignored by `custom/` through its line, committed by path: `init-repo.sh` runs `scripts/custom-repos.sh apply` itself). Bring an existing project in only with `/normalize-projects --from <git-url | folder>`, or, for the work of an older workspace, with `/import-workspace <folder>`, which then sends each project it brought to `/normalize-projects`; a project cloned or moved into `projects/` by hand, or a POC moved into `custom/pocs/`, has no marker and is normalized like any other ("Workspace projects").
- Start sessions from the workspace root so `AGENTS.md`, `rules/` and `.claude/` apply to every repo.
- Destination: new system → the folder of `projects/` the request names (above); change to an existing system → its folder in `projects/`; experiment → `custom/pocs/`; local tool of yours → `custom/tools/`. A change to a tool of `tools/` is a change to the product, made in the product repository.
- POC (validates a hypothesis) in `custom/pocs/`: worked on in a clone of its own repository (`bash scripts/aiwp-cmds.sh open <work> custom/pocs/<name>`) and taken into its `developer` by the gate (its `main` before it has `developer`) with its build or parse command, the one of its README "How to test", as `--test`. A local tool of yours in `custom/tools/`: worked on like a POC (`open <work> custom/tools/<name>`). A tool of `tools/`: part of the core, changed only in the product repository. Security rules always apply. Both exempt from unit tests, coverage gate and review: it only has to compile (interpreted code and config: parse) and pass `scripts/validate.sh --only secrets`, with a README. A POC's README also states hypothesis, how to run, result and conclusion.
- Promoting a POC to a project or tool: full Definition of Done for the target.
- Host ports: every port a project, tool, POC or `docker/` stack publishes on the host is unique in the workspace and listed once: a tool or `docker/` stack in the "Host ports" table of `tools/README.md`, a project or POC in the one of `custom/projects.md`. Read both tables before choosing one, and add the row in the same commit that starts using it. Never pick one in 32768-60999, the Linux ephemeral range. By type of stack:
  - POC in `custom/pocs/`: MUST be >= 20000, the conventional port + 20000 when it fits (e.g. 3000 → 23000), so a POC never collides with a tool or a project.
  - Tool in `tools/`: MUST keep its conventional port when it has one (e.g. Grafana 3000, OTLP 4317 and 4318). A tool with no conventional port: >= 20000.
  - Project in `projects/`: the conventional port when no other row uses it; otherwise a free one below 20000.
  - Workspace `docker/` stacks: MUST be >= 20000, the conventional port + 20000 when it fits (e.g. SonarQube 29000).

## Workspace projects

- The marker is line 1 of a project's `README.md` (of a POC's folder `README.md`): `<!-- AI-WORKSPACE-PROJECT x.y.z -->`, the workspace version it was last normalized with. For a project, the one committed on `developer` counts. `bash scripts/aiwp-project-state.sh` reads it against `VERSION` and `migrations/`: no marker, up to date, out of date (a file of `migrations/` newer than the marker), or the workspace's own repository, which is never normalized.
- Warning, never a block: the `UserPromptSubmit` hook adds the state of every project or POC a message names (its folder name, a path, the `focus` of the request's entry in the index, or the `**Project:**` line a request written before the index still carries) when it has no marker or is out of date; `aiwp-cmds.sh open` and the gate print it too. Then tell the person and ask for authorization to run `/normalize-projects <project>`. Yes: it runs before the request. No: the request goes on as asked, and the warning comes back at the next message that names the project.
- `/normalize-projects` works in two stages, with the person's approval between them: (1) four analysts read a fresh clone and the plan goes to `custom/migrations/<name>-<date>.md`, with the language of the documentation; (2) `projects/<repo>` on `developer`, the checkpoint tags pushed, a clone on `feat/ai-workspace-migration`, the approved plan in commits (custom layer first, the marker last), the test with the person, `/merge` into `developer` and `qa` created on the remote (the adoption of the git flow, `migrations/0.2.0.md`); production is the person's `/promote qa`, then `/promote main`. A POC gets the same analysis and approval, then its changes enter its own repository like any other: a work branch and `/merge` into `developer` (before it has `developer`: commits on `main`, with no branch, gate or release); each published version gets its tag (above). What each version asks of the projects: `migrations/`.
- A normalization never rewrites code, writes tests or fixes a security gap: gaps go to the project's `AI-WORKSPACE-MIGRATION.md`, security alerts (file, line, type, never the value) are shown to the person at the end and counted in that report.

## Custom layer

- `custom/` is the custom layer: a git repo of its own at the workspace root, never part of the core. It holds what belongs to one company and its projects, and the folders of your POCs (`custom/pocs/`) and tools (`custom/tools/`), each a repository of its own that it ignores ("Workspace layout"): company, cloud and tenant, visual identity and logos, the project index with the project ports (`custom/projects.md`), the plans of `/draft-prompt` (`custom/plans/`), the requests (`custom/requests/`, one folder per state: `to-do/` pending, `doing/` running, `dev/` once integrated on `developer`, `qa/` in homologation, `main/` once in production) and their archive (`custom/archive/`), each collection with its `index.json`, asked through the index script (`rules/index.md`), the lessons (`custom/docs/lessons.md`), the performance reports (`custom/performance/`, written by `scripts/performance/measure.py`) and the data of workspace tools that are the company's.
- Text that changes with the company, a client or a project goes to `custom/`, never to `AGENTS.md`, `rules/`, `docs/`, `scripts/`, `docker/` or `tools/`. `bash scripts/check-workspace.sh` fails on a term of `custom/core-terms.txt` found here; a new company term (a project, a product) is added there.
- The workspace's own rules, skills and agents live in `custom/my-rules/` (`*.md`, `skills/<name>/`, `agents/<name>.md`), and `custom/rules-config.json` turns core ones off or replaces a core rule with an own one; `scripts/setup-claude.sh` applies both at every session start, each own item as `custom-*` in `.claude/` (an own rule without `paths:` in every session, with it when a matching file is touched). The mandatory core (`rules/manifest.json`) always loads. They change through `/rules`, on the human's request, or by hand; a change reaches the next sessions.
- No `custom/`: what it would name (cloud, identity, project folder) is asked in intake, never invented.

## Project structure

- Applies inside each repo in `projects/`. Tools in `tools/` and POCs in `custom/pocs/` follow it as guidance, not as a delivery gate.

- MUST place reusable, project-agnostic code in `components/<language>/`. NEVER put business rules of a specific project there.
- MUST place libraries for external use or internal consumption with a stable public API in `sdk/<language>/`.
- MUST keep project-specific code outside `components/` and `sdk/`, in the layout the language's modern convention favors.
- Every component and SDK MUST have its own semantic version, `README.md` and `CHANGELOG.md`.
- Breaking change in an SDK public API MUST bump MAJOR and list migration steps in its `CHANGELOG.md`.
- Before creating any module, MUST search `components/` and `sdk/` of the current repo, then of the other repos in `projects/`, of `tools/` and of `custom/pocs/`. If something fits: reuse it or evolve it. NEVER create a second version of it.
- Reuse across repos only through a versioned dependency (published SDK/component). NEVER copy code between repos; if no published version exists, report the options to the user.
- Extract to `components/` only when the logic is project-agnostic AND a second real consumer exists or the extraction simplifies the current code.

## How to decide (technical choices)

- NEVER hard-code an engineering decision in `rules/`. Rules define criteria; decisions go to `docs/` per request. Exception: what the rules fix as user-defined or workspace standard (visual identity, ports, coverage gate, Terraform).
- Hard gates (an option failing any is discarded): correctness, security rules, request NFRs.
- Rank options that pass by: maintainability > evolvability > simplicity > operability > cost. A higher criterion beats any number of lower ones.
- PREFER the language standard library and its idiomatic patterns over third-party code.
- PREFER mature, actively maintained, widely adopted libraries with compatible licenses over new or niche ones.
- PREFER the simplest design that meets the acceptance criteria and NFRs; add structure only when a current requirement needs it.
- Use OO and design patterns where the language paradigm favors them; in non-OO languages use the idiomatic equivalent.
- Check current official docs (web) before choosing a version, library or cloud service. NEVER rely on memory for versions.
- Record a decision in `docs/` when it is hard to reverse, non-obvious, or chooses between viable options, per `rules/docs.md` "Decision records" (a new record, or an adjustment of an existing one).

## Language

- Replies and written requests: in the human's preferred language, else in the language the human writes in; technical terms stay as the market uses them (`AGENTS.md` "Role").
- A message the human sends while the session works always gets a short answer in text before the session goes on: a question is answered, an instruction confirmed and applied.
- The workspace core, its tools and its records: English only (code, routes, file names, identifiers, messages, docs, commit messages). Translations of documents live in `i18n/<locale>/` of the product repository, never in the core.
- Projects in `projects/` and POCs in `custom/pocs/`: English code is recommended (file names, identifiers, routes, technical and log messages, commit messages), not required; a project's own rules or `custom/my-rules/` decide. Their docs follow `rules/docs.md`.
- MUST write a docstring/doc comment for every method and function, public or private, in the language of the code.
- Inline comments only when the code cannot express the reason. NEVER comment what the code already says.

## Git

- Every git operation: `rules/git.md`.

## Tooling

- Validation tools live in `docker/compose.yaml`, pinned by tag AND digest. Run them through `scripts/validate.sh`.
- Adding a tool: verify the current release in its official registry, pin it per `rules/security.md` "Dependencies", wire it into `scripts/validate.sh`, document it in `docker/README.md`.
- SonarQube (`docker/sonar/`, `scripts/sonar.sh`) is optional: only when the user asks (`/validate --sonar`) or the qa of `/promote main` uses it (`rules/quality.md` "QA"), for maintainability signals (duplication, cognitive complexity, smells). It does not replace the coverage gate in `rules/quality.md`.

## Local environment

- MUST respect `custom/pocs/.gitignore` before importing or creating a POC. Ignored PoCs are outside this workspace; an ignore rule never authorizes deleting files.
- This machine runs Linux with Docker Engine; the machine load limits are those of `rules/machine-load.md`.
