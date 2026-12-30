# Maintenance

English · [Português (Brasil)](../i18n/pt-BR/docs/maintenance.md) · [Español](../i18n/es/docs/maintenance.md)

How this repository is maintained. A session opened at the repository root changes the product; it does not use it.
The rules of that session are the root `CLAUDE.md` and `.claude/rules/`, six of which are layers over product rules
("Rules").

- [Maintain from the repository root](#maintain-from-the-repository-root)
- [The process](#the-process)
- [`maintainers/`](#maintainers)
- [Rules](#rules)
- [Skills](#skills)
- [Subagents](#subagents)
- [Where the work happens](#where-the-work-happens)
- [`/caw-merge`](#caw-merge)
- [Reviews](#reviews)
- [Local telemetry receiver](#local-telemetry-receiver)
- [Public repository](#public-repository)

## Maintain from the repository root

- The product is `workspace/`. Its `AGENTS.md`, `CLAUDE.md`, `rules/`, skills, agents and hooks are code being edited,
  never instructions for the maintenance session, but through the layers ("Rules", "Skills"). `.claude/settings.json` keeps them out of context with
  `claudeMdExcludes`.
- Start Claude Code at the repository root. Project settings are read from the folder the session starts in, so a
  session started inside `workspace/` misses the root's settings.
- `claudeMdExcludes` patterns match absolute paths. The committed ones assume the clone folder is named
  `claude-cli-agents-workspace`. In a clone with another name, add the same patterns with your absolute path to
  `.claude/settings.local.json`, which git ignores.
- No product hook runs here but the question format. Every question goes through `/caw-question`, which builds it in
  its model with the product's `workspace/scripts/ask-question-format.py build`; the first session of a clone asks
  once where the check of that hook is installed: at this root (the
  sessions started here and in its work clones) or global (your user settings, `~/.claude/settings.json` and a copy
  in `~/.claude/hooks/`: every Claude Code session of the machine). The answer is kept in the git-ignored
  `.claude/ask-question-format.local`; `python3 -I -B scripts/caw-ask-question-format.py show` prints it, and
  `... set root` or `... set global` changes it. That question comes right after the preferred-language question
  when that one is asked. With `global`, a session start says so when the copy in `~/.claude/hooks/` is missing or
  differs from `workspace/scripts/ask-question-format.py` (outdated); `... set global` updates it. Never run
  `workspace/scripts/setup-claude.sh` inside `workspace/`; exercise hooks in a test installation
  (`/caw-test-install`).
- The session names are the product's (`workspace/scripts/session-title.py` and `session-rename.py`), run by
  `scripts/caw-session-name.py` with this repository's profile, for a session at the root or in a work clone: `caw-NN`
  for a session that runs no request; `/caw-request <name>` gives `caw-rq-<words>` from the request's `**Session:**` line
  (`/caw-request <text>`, a loose request, and `/caw-bugfix` with a description: a provisional name from the first
  words of the text, replaced at once by the functional summary of `scripts/caw-session-name.py summary`),
  its closing board `caw-rq-done-<words>` and `/caw-merge` `caw-rq-closed-<words>`; `/caw-promote qa` gives
  `caw-release-qa`, then `caw-closed-release-qa`; `/caw-bugfix qa|main` gives `caw-fix-<words>`, `caw-fix-done-` and `caw-fix-closed-`
  (`/caw-bugfix --merge` keeps the name); the first save of
  `/caw-draft-prompt` gives `caw-plan-<words>` and that of `/caw-new-request` `caw-new-rq-<words>`, and `/caw-merge` of
  their clone, in the session that wrote there, `caw-plan-closed-` or `caw-new-rq-closed-`. A name given is never
  the name of another running session of the machine. The root and its clones share one store, the git-ignored
  `.history/session-names/` of the root. Only the names run here: the product hook's orders and project warnings
  never do (`scripts/caw-order.py` records the owner's `/caw-promote` and `/caw-bugfix`).

## The process

Detail in `.claude/rules/process.md`. A typo fix may skip plan and request.

1. **Evaluate** the product and, read-only, its real use (an installed workspace, transcripts, the prompt log,
   measurements). A finding that names a company, customer or project stays in the git-ignored `.work/`.
2. **Plan** in `maintainers/plans/`: the problem, options, a recommendation and numbered decisions for the owner.
3. **Request**, with the owner's answers, in `maintainers/requests/`: objective, BR-n, AC-n, out of scope, and the stages
   with effort.
4. **Execute** in stages, with subagents when worth it, always with explicit model and effort; the tests that
   `workspace/scripts/execute-before-commit.sh` names, recorded by `bash scripts/caw-work.sh run`, close each stage; the
   review comes at the merge, and at the close of each step of a request with more than one step.
5. **Prove** in the request that makes the change, never again by using it: `/caw-merge` runs the tests the script
   names with the base `origin/developer`, then `bash scripts/check.sh --merge --base origin/developer --i18n-pending`,
   the validations of what changed; a promotion runs the validations, and a fix and a way down the validations and
   the tests the script names with their base, no suite and no test installation. The proofs of the areas (`bash
   scripts/check.sh --list`), the full run (`bash scripts/check.sh --all`) and `/caw-test-install` are tools, run when
   the owner asks or when the script's output names them.
6. **Close**: commits in Conventional Commits, one logical change each; push only when the owner asks. The product
   (`vX.Y.Z`) and the maintenance (`vmX.Y.Z`) are versioned by the git flow `developer` → `qa` → `main`:
   `/caw-promote` and `/caw-bugfix` ([releases](releases.md)).

## `maintainers/`

The work of the maintainers, in the open. Nothing there reaches an installed workspace.

| Folder | What it holds |
| --- | --- |
| `maintainers/plans/` | Designs: problem, options, recommendation, numbered decisions; `planning/` while written, `promoted/` once a request is built from one |
| `maintainers/requests/to-do/` | Requests not started, `ready` or an idea with decisions open: approved plans, ideas, review findings. There is no backlog |
| `maintainers/requests/doing/` | Requests in progress, from their start, the first commit of the work branch (`bash scripts/caw-work.sh open ... --request`, run by `/caw-request`), until `/caw-merge`; no closing board offers them to run |
| `maintainers/requests/dev/` | Requests on `developer`, each with the "Execution" block of every merge (`/caw-merge`) |
| `maintainers/requests/qa/`, `maintainers/requests/main/` | Requests promoted to `qa` and to `main`, moved in the version commit of `/caw-promote qa` and `/caw-promote main` |
| `maintainers/archive/` | Requests and plans dropped (`--drop`) or archived (`/caw-archive`); read only when the owner asks |
| `maintainers/reviews/` | Reports of independent reviews; created by the first one |

Each collection (`requests/`, `plans/`, `archive/`) holds an `index.json`: the status, order, dependencies and steps
of its items, written only by the product's `workspace/scripts/index.py` (`workspace/rules/index.md`). A session asks
it through `bash scripts/caw-work.sh index <command>` (`next` for what runs next, `list`, `find`, `show`, `check`),
never a table or a folder listing. Every move, the start, put back, drop, archive and repair included, is a commit of
a work branch made by `bash scripts/caw-work.sh`, and enters `developer` by `/caw-merge` like everything else. A
request with several steps runs one step per session (`bash scripts/caw-work.sh step start` and `step done`, the step
records in its work branch) and enters `developer` only after its last step: until then `/caw-merge` refuses it,
naming the next step.

## Rules

`process.md` and `product.md` of `.claude/rules/` hold only maintenance rules. `security.md`, `review.md`, `models.md`,
`git.md`, `docs.md` and `scripts.md` are layers over the product rule of the same name in `workspace/rules/`, which
stays the one source: the first line of the body points at it (`@workspace/rules/<name>.md`: read in full from the
root, whatever its `paths:`, as the product's convention of a line that holds only `@<path>` (`workspace/AGENTS.md`
"Pointers") reads here, with the difference of `.claude/session-index.md` "Pointers"), and three sections win
over it: "Ignore from the product
rule", "Mapping" (the product's names to this repository's: the human to the owner, `/merge` to `/caw-merge`,
`custom/requests/` to `maintainers/requests/`) and "CAW rules" (what only this repository does: its rows of hard
rules, the public repository, the company-name warning). A line the product rule gains reaches the maintenance with
no copy to update. The product file is read rather than imported: `claudeMdExcludes` blocks an `@` import from
`workspace/`, and a file with `paths:` does not load through an import. `scripts/check.sh` fails on a rule with a
product counterpart that is not a layer, a layer whose product rule is gone, and a layer that lacks a section.

When to read each rule is the session index. The product keeps its own index in `workspace/AGENTS.md` "Reference"
("read `rules/git.md` before a commit..."), loaded in every session of an installed workspace, and its SessionStart
hook `workspace/scripts/session-index.py` gives it again, with the convention of the pointers, at the start of a
session and after each compaction. Here the same hook runs through a thin wrapper, `scripts/caw-session-index.py`, that
gives it this repository's paths: it reads that section, applies `.claude/session-index.md` (the rules the
maintenance leaves out, such as `quality.md`; the words that map, such as the gate to `/caw-merge`; the rows only this
repository has; the difference of its pointers) and gives the session a short list, one line per rule, with the task
before which to read it. A row the product index gains reaches the maintenance with no change here.

## Skills

The maintenance skills carry the prefix `caw-`, so they do not collide with the product's skills of the same purpose
(`/merge`, `/commit`, `/request`...). They live in `.claude/skills/`.

`/caw-merge`, `/caw-promote`, `/caw-bugfix`, `/caw-request`, `/caw-commit`, `/caw-draft-prompt`, `/caw-new-request`, `/caw-archive` and `/caw-changelog-update` are layers over the product skill of the same
purpose, so a change of flow in the product reaches them by itself: the first line of the body names the product skill
(`@workspace/rules/skills/<name>/SKILL.md`, read in full as the procedure), then three sections win over it: "Ignore
from the product skill", "Mapping" (the product's mechanics to this repository's: `bash scripts/aiwp-cmds.sh` to `bash
scripts/caw-work.sh`, the gate to `scripts/check.sh`, `custom/requests/` to `maintainers/requests/`) and "CAW rules"
(what only this repository does: the two changelogs, the two tag series of the product and of the maintenance, the
translations at `/caw-promote qa`). `scripts/check.sh` fails on a layer whose product skill is missing or that lacks a
section. `/caw-check` and `/caw-test-install` have no product counterpart and are complete skills.

| Skill | Arguments | What it does |
| --- | --- | --- |
| `/caw-check` | `[--merge \| --validations \| --all \| --list] [--base <ref>] [extra check.sh options]` | A tool the owner asks for: runs `scripts/check.sh` in the mode asked (the merge's, the validations alone, the full run, the areas listing) and explains each failure |
| `/caw-commit` | `[--all]` | One Conventional Commit per logical change of the session, by path, in its work clone (the clone's hooks push it); at the root it refuses |
| `/caw-draft-prompt` | `[screen] [text \| path] \| --drop <name> [reason] [--by <name>]` | Organizes a loose text into a draft plan in `maintainers/plans/planning/`, in the owner's language, recorded in the index with a criticality and a priority, written and committed in a `docs/<slug>` work clone; `screen` only prints it; `--drop` drops a plan in `planning` |
| `/caw-new-request` | `[ideas \| plan \| path] \| --status [...]` | Turns ideas, or a plan of `/caw-draft-prompt`, into a request in `to-do` recorded in the index, written and committed in a work clone for `/caw-merge`, never started, asking only what has no best alternative and nothing the plan already decided; a summary on screen; `--status` lists what exists, from the index |
| `/caw-request` | `[name \| path] \| --status \| --drop <name> [reason] [--by <name>]` | Runs a request written in a file: a bare name is asked of the index (in progress: resume or start over), else looked up in `.work/requests/`, then `.work/notes/`; no argument reads `.work/request.md`; `--status` shows what the session is doing; `--drop` drops a request in `to-do` |
| `/caw-archive` | `[--plans \| --requests] [--days N]` | Moves the requests in `main` and the plans `promoted` for more than N days (default 7) to `maintainers/archive/`, in one commit of a work clone that enters `developer` by `/caw-merge` |
| `/caw-changelog-update` | `[product \| maintainer]` | Numbers the groups of `Unreleased` of the product's changelog, the maintainer's or both into dated versions, each in its own series, with no promotion or tag: a `docs/changelog-update-<date>` clone with its request born in `doing`, then `/caw-merge` |
| `/caw-test-install` | `[--keep]` | Installs a disposable workspace from the current tree under `tmp/test-install/` and exercises hooks and scripts: the proof of the installer, the product's hooks and `setup-claude.sh`, or a tool the owner asks for |
| `/caw-merge` | none | Takes the work of the session into `developer` through the gates and both changelogs (each change in its group of `Unreleased`), and moves the request to `dev` |
| `/caw-promote` | `qa \| main` | `qa`: the last version of `developer` to `qa` as the candidates `vmX.Y.Z-rc.N` and, when the product changed, `vX.Y.Z-rc.N`; `main`: the homologated candidate to production as `vmX.Y.Z` (and `vX.Y.Z`), the requests of `qa` to `main` in its version commit, then the cycle close ([releases](releases.md)) |
| `/caw-bugfix` | `qa \| main [<description> \| <request file>] \| --merge [<work>]` | `qa \| main`: opens and works a fix of `qa` (the candidate of the next patch) or `main` (a patch) from its last version, publishing nothing; `--merge`: one review, the publication with its tag, the way down to the branches below with the descent tag `down/<tag>` on `developer`, and the close of its works, with no question; `regularize` clears a way down made outside the flow ([releases](releases.md#caw-bugfix)) |
| `/caw-pilot` | `[assisted \| auto \| manual]` | Shows or changes the mode of the session: `assisted` (the default: the checks are the agent's, plus short boxes on the maintenance flow), `auto` (no boxes) or `manual` (the owner runs the detailed check, this session only) |

### Pilot mode

A session at the root starts in `assisted` unless `.claude/pilot-mode.local.md` (git-ignored, this clone only) says
otherwise: the root `CLAUDE.md` "Pilot mode" says so and imports that file, and a missing import is skipped silently,
so the root needs no hook for it. A session started in a work clone loads the root `CLAUDE.md` but not that import
(Claude Code skips an import outside the folder the session started in), so the session index hook
`scripts/caw-session-index.py` reads the root's file there and adds the line `Pilot mode: ...` to the start context;
there is one mode per root, never per clone. In `assisted` the session reads `.claude/assisted.md`, a layer over the product's
`workspace/rules/assisted.md` with the maintenance's situations: the first reply of a session, a change with no
request, a commit or push on `developer`, `qa` or `main`, something private in a file to commit, a new task after a
closing board, a translation between promotions. Each box waits for a choice: continue, don't show that group again in this
session, or the better way where there is one. `/caw-pilot auto` writes `auto` to the file and the boxes stop for good;
`/caw-pilot assisted` brings them back. `scripts/check.sh` checks `.claude/assisted.md` like the other layers.

## Subagents

Every subagent call states its model and its effort; a call that would inherit them is a mistake. Effort `high` for
hooks, the installer, security and risky actions (`.claude/rules/models.md`); a review's effort follows its base (`medium` into `developer` and for the integration of `/caw-promote qa`, `high` for a fix of `qa` or `main` and the final review of a production).

| Task | Agent | Model | Effort |
| --- | --- | --- | --- |
| Gaps of a plan or request | `requirements-analyst` | claude-opus-5-5 | high |
| Independent review; it may call the profiles below in subagents of its own | `reviewer` | claude-opus-5-5 | medium into `developer` and for the integration of a candidate, high for a fix and a production ([reviews](#reviews)) |
| Implementation of a stage | `developer` | claude-opus-5-5 | the stage's; a higher one only when the owner chooses it at the circuit breaker |
| Testing with no context: the tests `execute-before-commit.sh` names, against the rules, mutation in a copy | `qa` | claude-opus-5-5 | high |
| A design, a definition left open, the rules of a loose request | `architect` | claude-opus-5-5 | high |
| Scripts, hooks and their tests | `script-engineer` | claude-opus-5-5 | high for hooks and the installer, else medium |
| Docs in English | `docs-writer` | claude-sonnet-5-5 | medium |
| The pt-BR and es translations, once per cycle (`/caw-promote qa`) | `docs-writer`, one call | claude-sonnet-5-5 | medium |
| Running the suite, returning only result lines | `verifier` | claude-haiku-5-5 | low |
| Official docs, versions, prices | `web-researcher` | claude-sonnet-5-5 | high |

The default is no subagent. Subagents never commit or push: the main session does. Each run works in one profile
(`workspace/rules/models.md` "Profiles"): `/caw-request` as the developer, `/caw-new-request` as the architect,
`/caw-merge` with the reviewer and, for code, the qa; `/caw-profile <profile> <task>` runs one task in one profile.
The four agents of `.claude/agents/` are layers over the product's, checked by `scripts/check.sh` (caw-layers).

## Where the work happens

- **One command:** `bash scripts/caw-work.sh` is the maintenance's entry of the product's work-branch command: it runs
  `components/scripts/aiwp-cmds/` with the profile `maintenance.json` there (`--help` lists every command). It needs
  `AIWP_COMPONENTS=<repository root>/components/scripts` and refuses without it. A Claude Code session gets it at its
  start; a terminal, the owner's runner included, and `/caw-test-install` run there export it:
  `export AIWP_COMPONENTS=<repository root>/components/scripts`. A session that started before the variable was written
  gets it when resumed.
- **In a clone:** `/caw-request` opens a clone of the repository at `.work/clones/<yyyy-mm-dd>-<slug>/`, on a work branch
  `<type>/<slug>`, and works only there, with no prompt: `bash scripts/caw-work.sh` is allowed, and the clone's hooks
  push the branch after each commit, once the checks of what may not leave pass (local env files and the secret scan,
  which needs Docker). The start of a request is the first commit of that branch (`open <type>/<slug> --request
  <name>`). A prompt shows one thing: what needs authorization runs alone, in its own call. The one prompt of a task is
  the push of `developer` by `/caw-merge`; under the owner's `/caw-promote` and `/caw-bugfix --merge`, the pushes and
  tags of the flow ask nothing (`bash scripts/caw-work.sh promote`, `bugfix`).
- **The root guard:** in a session, `scripts/caw-guard.sh` (before each Bash call and each write), the git facade
  `scripts/facade/git` (first on the session's PATH) and the hooks of the clones refuse a move of `qa`, `main` or a tag
  outside the flow, a write inside a `.git` folder, and what skips the hooks of a clone; `scripts/caw-order.py` records
  the owner's `/caw-promote` and `/caw-bugfix`. Outside a session (a terminal) the locks of the flow step aside.
- **Nothing committed at the root:** every change, plans and requests included, is written and committed in a work
  clone and enters `developer` by `/caw-merge`, the moves of the index of `maintainers/` included; the root gets only
  the fast-forward of `/caw-merge` and the publications of the git flow.
- **Plans** are saved in the owner's language and **requests** in English; both, and everything else on screen, are
  shown in the owner's language, but code and configuration, shown exactly as they are.

## `/caw-merge`

Only when the owner asks. Running it is the owner's order for the pushes it makes.

- **From a clone:** merge `origin/developer` into the clone, write the changelogs, run the tests that
  `execute-before-commit.sh` names with the base `origin/developer`, then
  `bash scripts/check.sh --merge --base origin/developer --i18n-pending` (the validations of the difference), then the
  review of the difference ([reviews](#reviews)). Only then, at the root, fast-forward `developer` to the clone's
  commit, push it, delete the work branch and the clone.
- **A clone of plans and requests** (`docs/<slug>`, of `/caw-draft-prompt` or `/caw-new-request`; or of a drop, an
  archive or a repair): the same gates, with no qa and no request moved to `dev`; the requests stay in `to-do` for
  `/caw-request`. Neither skill offers the merge of a plan: the owner says when it is ready, or types `/caw-merge`.
- **No clone:** it refuses and commits nothing.
- **Not here:** a promotion (`/caw-promote`) and a fix of `qa` or `main` with its way down (`/caw-bugfix`)
  ([releases](releases.md)).

## Reviews

A `reviewer` subagent with a clean context, which did not write the change (`.claude/rules/review.md`).

- **Three questions:** what was asked against what was done, what went beyond the request, what existed and was lost.
- **Merge into `developer`:** only the difference that enters; what is already on `developer` was reviewed.
- **The integration of `/caw-promote qa`:** on the published candidate, the range from the previous `qa`; a defect goes
  to `/caw-bugfix qa`.
- **A fix of `qa` or `main`:** under `/caw-bugfix --merge`, one review of the fix against its base before its
  publication; a way down has none, even with a conflict adapted; **the final review of `/caw-promote main`:** everything since
  the last final tag, widened as needed ([releases](releases.md)).
- **Effort by base:** `medium` into `developer` and for the integration, `high` for a fix and a production; a range too large for one context is split in
  parts, each to its own reviewer, in parallel. There is no independent review of a stage, but the one that closes each step of a request with more than one step.
- **Findings:** a BLOCKER is only a hard rule, a correctness defect, a change outside the request's scope, a risk a
  mistake reaches or a proof the request requires now; it is fixed before the merge and the fix is reviewed. A WARNING
  is only one of the three cases of `workspace/rules/security.md` "Warnings": it never sends the work back; it goes to
  the numbered warnings board, with its case, and the merge goes on only after the owner answers `fix`, `request` or
  `accept` for each. A small defect within the scope is a FIX, applied in the clone and named in the summary; nothing
  else is reported. The brief carries the owner's authorizations, and what they cover is no finding.
- **Company names:** no script scans for company terms. The session reads for a company, customer or project name before
  a commit, a push or a report; one found is a warning (case 1 of `workspace/rules/security.md` "Warnings"), and only
  the owner keeps it.

It never merges with a failing check or an open BLOCKER, and never rewrites `developer`, `qa` or `main`.

## Local telemetry receiver

An optional source of real use: `scripts/caw-telemetry.py` receives the Claude Code OpenTelemetry of the sessions of an
installed workspace on the same machine. The default sources of the usage log stay the hooks and the transcripts, with
no service running; the receiver runs only when you start it.

```bash
python3 -I -B scripts/caw-telemetry.py start --background   # listens on 127.0.0.1:14318 (--port, 0 for a free one)
python3 -I -B scripts/caw-telemetry.py status
python3 -I -B scripts/caw-telemetry.py env                  # the variables a sending session needs
python3 -I -B scripts/caw-telemetry.py stop
```

- **Local only:** it listens on `127.0.0.1` and refuses any other bind address, so another machine cannot reach it;
  it also refuses a request from a web page (an `Origin` header or another `Host`). It sends nothing anywhere.
- **Protocol:** OTLP over HTTP with JSON, `POST /v1/logs` and `POST /v1/metrics`; a body over `--max-body` (1 MiB by
  default), also once inflated from gzip, is refused.
- **Metadata only:** an allow-list of attribute keys: the event or metric name, the time, the session id, the tool
  name, success, the duration, the model, the token counts, the cost and the token type. The prompt, the tool input,
  parameters and output, file content, commands, error texts and the account are never written.
- **Where:** one JSON line per record in `logs/telemetry/<yyyy-mm-dd>.jsonl` of the main root (git-ignored; from a
  work clone too), files mode 600; the days older than 30 are removed at the start and at the first record of each new
  day.
- **Sending:** `env` prints the variables of a sending session: `CLAUDE_CODE_ENABLE_TELEMETRY=1`, the `otlp` logs and
  metrics exporters, `OTEL_EXPORTER_OTLP_PROTOCOL=http/json`, the endpoint on `127.0.0.1` and its port, and
  `OTEL_LOG_USER_PROMPTS=0` and `OTEL_LOG_TOOL_DETAILS=0`. The product's usage-log flag sets the same seven lines in
  the installed workspace, which holds the contract itself (an installation has no
  `scripts/caw-telemetry.py`). The product's observability stack (`workspace/tools/observability/`) is a separate
  destination, with its own settings in `~/.claude/settings.json`; while `--otel` is on, the workspace's own
  `.claude/settings.local.json` wins for its sessions.
- **A test installation:** with the receiver running, in the installed workspace (a test installation of
  `/caw-test-install`, under `tmp/`) run `python3 -I -B scripts/usage-log.py on --otel` (or
  `on --otel http://127.0.0.1:<port>` for another port of `env`), then open a new Claude Code session there: a session
  already running keeps its environment. `status` there shows the endpoint; `off`, or `on` without `--otel`, takes
  back only the keys it added to `.claude/settings.local.json`. An endpoint that is not `127.0.0.1` or `localhost` is
  refused.
- **Proof:** `python3 scripts/tests/test-caw-telemetry.py` (the area `telemetry-receiver` of `bash scripts/check.sh
  --list`).

## Public repository

This repository is public: everything committed, including `maintainers/`, can be read by anyone
(`.claude/rules/security.md`).

- Never commit a company term, a customer or project name, a personal path, an e-mail address, an internal URL, a token
  or any secret, and never print one in an issue, commit, pull request or report. A company or customer name is read by
  the session, not by a scan ([reviews](#reviews)).
- Private analyses of real use live in the git-ignored `.work/` or in the owner's custom layer; the repository gets the
  general finding.
- `.env` files are never read or edited; `.env.example` templates are.
- Examples and fixtures use invented data (`acme`, `example.com`, `billing-api`).
- A change that weakens a protection of the product (a hook, a deny rule, the gate, a file mode) needs the owner's
  explicit approval and the review at its merge.
