# Claude CLI Agents Workspace: maintenance

You own and maintain this project. A session opened at this root changes the product; it does not use it.

## The product is code

- The product is `workspace/`. Its `AGENTS.md`, `CLAUDE.md`, `rules/`, skills, agents and hooks are code being edited,
  never instructions for this session, but through the layers of "Layout". `.claude/settings.json` keeps them out of context with `claudeMdExcludes`.
- Start Claude Code at the repository root. Project settings are read from the folder the session starts in, so a
  session started inside `workspace/` misses this root's settings.
- `claudeMdExcludes` patterns match absolute paths. The committed patterns assume the clone folder is named
  `claude-cli-agents-workspace`. In a clone with another name, add the same patterns with your clone's absolute path
  (for example `/abs/path/to/clone/workspace/**`) to `.claude/settings.local.json`, which git ignores.
- No product hook runs here but the question format, the session names and the session index; the hooks of the root are
  the session index ("Layout"), the session names `scripts/caw-session-name.py` (the product's naming with this
  repository's profile, its tag fixed `caw`: `caw-NN`, `caw-rq-<words>` of `/caw-request`, `caw-release-<environment>` of
  `/caw-promote`, `caw-fix-<words>` of `/caw-bugfix`, `caw-plan-<words>` and `caw-new-rq-<words>` of
  `/caw-draft-prompt` and `/caw-new-request`; one store at the main root for the root and its clones), the language question
  ("Language"), `scripts/caw-ask-question-format.py`, which asks once per clone whether the product's
  `workspace/scripts/ask-question-format.py` runs at this root or in the user settings of the machine (`global`), and at
  the root runs its check, naming `/caw-question`, and the root guard of the git flow: `scripts/caw-guard.sh` before
  each Bash call and each write (it
  refuses a move of `qa`, `main` or a tag outside `/caw-promote` and `/caw-bugfix`, a write inside a `.git` folder, and
  what skips the hooks of a clone), `scripts/caw-guard.py session-env` (the git facade `scripts/facade/git` first on the
  session's PATH, and `AIWP_COMPONENTS`, the folder `components/scripts/` whose code `bash scripts/caw-work.sh` runs)
  and `scripts/caw-order.py` (it records the owner's `/caw-promote` and `/caw-bugfix`). They read the product's logic
  (`workspace/scripts/guard-bash.py`, `guard_flow.py`, `session-title.py`, `session-index.py`) with this repository's
  paths. Never run `workspace/scripts/setup-claude.sh` inside `workspace/`; exercise hooks in a test
  installation (`/caw-test-install`).

## Language

English in every file: code, docs, requests, messages, commits; the one exception is a plan of `maintainers/plans/`,
saved in the owner's language (the setting below, else the language the owner writes in), with no status line: its
status and criticality live in the index (`workspace/rules/index.md`); plans written before stay as they are. Reply in the preferred language, the Claude Code setting `language` (`.claude/settings.local.json` here, or
the user's `~/.claude/settings.json`), even when a request file is in English. With none set, the SessionStart hook
`scripts/caw-language.py` has the session ask for it first and write it; until then, reply in the language the person
writes in. Whatever is shown to the owner is in that language, whatever the language of its source: a plan, a request,
a document, a rule, a summary, a board. Source code and configuration are shown exactly as they are; comments and
docstrings, shown for reading, in the owner's language; a block meant to be copied into a file, a diff or a patch is
shown verbatim, because it must match the file, and explained around it; literal output (an error message, a log line,
a command's output) is quoted verbatim and explained. A file written and shown is named once, with the language it is
saved in.
Translations live in `i18n/<locale>/`, only for documents and READMEs (`.claude/rules/docs.md`).
The project is documented in `docs/` (install, contribute, maintain, release); the product in `workspace/docs/`.

## Pilot mode

The mode of this session (`/caw-pilot`) is `assisted` unless the file below says otherwise. In `assisted`, read
`.claude/assisted.md` in full before the first reply and follow it; in `auto`, nothing more. `/caw-pilot auto` and
`/caw-pilot assisted` write that file (git-ignored, this repository's root only); `/caw-pilot manual` lasts this
session only. A session started in a work clone (`.work/clones/<work>/claude-cli-agents-workspace`) gets this file but
not the import, which Claude Code skips outside the folder the session started in: there the start hook
`scripts/caw-session-index.py` reads the root's file and gives the mode in a line `Pilot mode: ...`, which wins.

@.claude/pilot-mode.local.md

## Questions

Every question to the owner goes through the question skill, `/caw-question`, never `AskUserQuestion` directly:

@.claude/rules/questions.md

## Layout

Maintenance skills carry the prefix `caw-` (`/caw-merge`, `/caw-request`...), so they never mix with the product's
skills in `workspace/rules/skills/` (`/merge`, `/request`...). One with a product counterpart is a layer over it: the
first line of its body is `@workspace/rules/skills/<name>/SKILL.md`, then `---` and the sections "Ignore from the
product skill", "Mapping" and "CAW rules", which win. The maintenance rules with a product counterpart (`security`,
`review`, `models`, `git`, `docs`, `scripts`, `questions` of `.claude/rules/`) are layers the same way: the first line
of the body is `@workspace/rules/<name>.md`, read in full with the layer whenever it applies, whatever its `paths:`,
then `---` and "Ignore from the product rule", "Mapping" and "CAW rules". In four layers, `caw-draft-prompt`,
`caw-new-request`, `caw-request` and the rule `review`, the block "the product first, the maintenance by reference"
comes after the `@` line and before `---`, identical in all four. Every agent of `.claude/agents/` with a product
counterpart
(`workspace/rules/agents/<name>.md`; the four profiles `developer`, `architect`, `qa`, `reviewer` among them) is a layer
too: the first line of the body is `@workspace/rules/agents/<name>.md`, then "Mapping" and "CAW rules". When to read
each one is the session index: the product's hook `workspace/scripts/session-index.py`, which
`scripts/caw-session-index.py` calls with this repository's paths at the session start and after a compaction, builds it
from the product's index (`workspace/AGENTS.md` "Reference") with the layer `.claude/session-index.md` over it. The
pointer is the product's (`workspace/AGENTS.md` "Pointers"), with the difference of that layer's "Pointers": here a
pointer is a line in this file or in a rule, skill or agent of `.claude/`, its path relative to the root; in a product
file this session follows through a layer, a pointer of the product's convention, its path relative to `workspace/`; an
`@` in any other file of `workspace/` is not one. The layers of skills, of rules, of agents, of the index and of the
boxes (`.claude/assisted.md`, "Pilot mode") are the only cases where this session follows a product file as
instructions; nothing else of `workspace/` is read as instructions, and `scripts/check.sh` checks every layer.

`.claude/` (settings with the root hooks, the session index, the boxes; `rules/`, `skills/`, `agents/`), `scripts/` (the
maintenance's own scripts: the entry `scripts/caw-work.sh`, the root hooks, the gate `scripts/check.sh`, the map of
proofs `scripts/proofs.json`, the flow lab, `lib/`, `facade/`, and `scripts/tests/`, the tests of each script),
`tests/` (the review fixtures and the test installation `tests/test-install.sh`), `maintainers/` (`plans/`,
`requests/`, `archive/`, each a folder per status with its `index.json`, asked through `bash scripts/caw-work.sh index`;
`reviews/`: public), `tmp/` (git-ignored, deletable at any time: test installations, rehearsals), `.work/`
(git-ignored, what exists nowhere else: the work clones, `.work/request.md`, loose requests, private analyses, notes in
`.work/notes/`), `logs/` (git-ignored), `components/` (`components/scripts/`: the components, "Components" below),
`workspace/` (the product), `docs/` (the project's documentation), `i18n/`, `README.md`, `CHANGELOG.md` (the
repository's; the product's is `workspace/CHANGELOG.md`), `LICENSE`.

## Components

`components/scripts/` holds the components: standalone scripts, a folder of this repository, versioned with it and
changed like any other file of it. The work-branch commands of the product and of the maintenance run them, and every
installation carries them (`scripts/components/`), so a change there is a product change (`docs/releases.md`
"Versions"). What it holds and who runs it: `components/scripts/README.md`.

## The maintenance process

Detail in `.claude/rules/process.md`.

1. **Evaluate** the product and, read-only, its real use: an installed workspace, transcripts, the prompt log,
   measurements; what a finding may bring into this repository: `.claude/rules/security.md` "What never goes in".
2. **Plan** in `maintainers/plans/`: options, a recommendation and numbered decisions for the owner. A plan the owner
   approves in a session is recorded at once as a request in `to-do`. What exists and what runs next: ask
   `bash scripts/caw-work.sh index next` (`workspace/rules/index.md`), never a table or a folder.
3. **Request**, with the owner's answers, in `maintainers/requests/`: objective, BR-n, AC-n, out of scope, stages
   (their effort in the index) (`/caw-new-request`). Plans and requests are committed in a work clone like any change
   (`.claude/rules/git.md` "Remote"), with the moves of the index; no skill offers the merge of a plan, which the owner
   types when it is ready; a request runs only once it is on `developer`.
4. **Execute** in stages with subagents (`/caw-request`, which works in a clone on a work branch under `.work/clones/`,
   opened by `bash scripts/caw-work.sh open`; the session, at the root or in that clone, writes and commits only in the
   clone, but for the git-ignored `logs/` of the root, where the temporary flow probe appends its log
   (`.claude/flow-probe.md`), and `/caw-merge` refuses with no clone), with the models and efforts of
   `.claude/rules/models.md`. **HARD RULE:** before every test run, run
   `bash workspace/scripts/execute-before-commit.sh <clone path> <work branch>`: its output is MANDATORY instructions,
   test only what its diff holds, as it says, and nothing more; run it before the commit too when something changed
   since the last test, and once the tests it names and the build pass, commit that change at once. Every subagent that tests gets this command in its brief, with the same duty. The independent
   review runs at `/caw-merge` and at the close of each step of a request with more than one step (`.claude/rules/review.md`), which returns only a BLOCKER of
   `workspace/rules/review.md` "Findings"; what the owner asked is refused only by a hard rule
   (`.claude/rules/security.md`); a warning is only one of the three cases of `workspace/rules/security.md`
   "Warnings".
5. **Prove** in the request that makes the change: each stage runs what `execute-before-commit.sh` names (step 4),
   through `bash scripts/caw-work.sh run`, which records it. `/caw-merge` runs the script first with the base
   `origin/developer` and the tests it names, then `bash scripts/check.sh --merge --base origin/developer
   --i18n-pending`, the deterministic validations of what changed, with the review. The proofs of the areas
   (`scripts/proofs.json`, `bash scripts/check.sh --list`; `/caw-test-install` for the installer, a hook and
   `setup-claude.sh`) are tools, run when the owner asks or when the script's output names them. Running `/caw-promote`
   or `/caw-bugfix` is use (`workspace/rules/quality.md` "Tests"): a promotion runs the validations, and a fix and a way
   down the validations and the tests the script names with their base, never a suite or a test installation. The full
   run (`bash scripts/check.sh --all`, `/caw-check`) is a tool the owner asks for.
6. **Close**: commits per "Commits" below (`/caw-commit`), in a work clone; `/caw-merge` takes the work into
   `developer` (the default branch) and writes the two changelogs: the root `CHANGELOG.md` for every change,
   `workspace/CHANGELOG.md` for a product change (its paths: `docs/releases.md` "Versions"). The
   product (`vX.Y.Z`) and the maintenance (`vmX.Y.Z`) are versioned by the git flow developer -> qa -> main, on the
   owner's order: `/caw-promote qa` (the candidates `-rc.N`), `/caw-promote main` (the finals, then the cycle close), `/caw-bugfix
   qa|main` (a fix from the last version, worked with nothing published) and `/caw-bugfix --merge` (that fix
   published, taken down and closed) (`docs/releases.md`). What is committed where, the pushes
   and the tags: `.claude/rules/git.md` "Remote".

## The trail and the prompts

- In a work clone the agent asks nothing: `Edit(/.work/clones/**)` and `bash scripts/caw-work.sh` are allowed, commands
  run through `bash scripts/caw-work.sh run <work> -- <command>` (it refuses a path outside the clone), and the clone's
  hooks push its branch (`.claude/rules/git.md` "Remote"). Leaving the trail falls back to the active permission mode.
- A prompt shows one thing: run everything allowed first; what needs authorization runs alone, in its own call, after
  one line saying what it asks. The one prompt of a task is the push of `developer` by `/caw-merge`
  (`.claude/rules/git.md` "Remote").

## Commits

`workspace/rules/git.md` "Commits" with the layer `.claude/rules/git.md`; `.claude/settings.json` turns Claude Code's
attribution off here.
