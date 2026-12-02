# Functional request: `/import-workspace` brings every code folder

**Project:** claude-cli-agents-workspace

**State:** ready

This is a development environment; the only concern is data security.

**Where it runs:** at the repository root, where the project is maintained, with the product in `workspace/`. Design
and the owner's decisions: `maintainers/plans/import-workspace-code-folders.md`. Runs after `import-workspace` is on
`developer`; it replaces BR-7, AC-4 and the code-folder part of BR-9 of that request. Source: warning W-1 of its AC-10
run, answered `request` by the owner on 2026-11-19.

## 1. Objective

`/import-workspace` brings today only what has a git repository of its own, and finds other code only by a manifest:
folders of scripts or infrastructure are missed with no word, a project made of parts is asked about part by part,
and the backlog of a project with no repository can only be dropped. After this request every folder of the older
workspace is accounted for, the person classifies the unclear ones as POC, tool or project in rounds of checkboxes,
and each one taken is brought, with a local repository and its history when there is one.

## 3. Business rules

- BR-1: detection is deterministic, in `scripts/workspace-import.py`. It walks every folder of the older workspace
  that no repository, worktree or clone holds (the older workspace's own repository does not count as holding),
  skipping `.git`, `node_modules`, `.venv` and the build and data folders `dist`, `build`, `.data`, `target`,
  `coverage`. A folder **has code** when it holds a build or package manifest, a `Dockerfile` or compose file, or a
  file with one of the extensions `.go .py .ts .tsx .js .jsx .mjs .cjs .java .kt .cs .rb .php .rs .swift .c .h .cpp
  .sh .ps1 .tf .hcl .sql`. It **has documents only** when it holds no code and one of `.md .docx .pdf .xlsx .pptx`.
- BR-2: a **candidate** is a folder with code whose parent holds no code file of its own; its subfolders are its parts
  and come with it (its top files, `deploy/`, `docs/` included). Its evidence: size, file count by extension (the top
  5), manifests, whether the older workspace's repository tracks it and with how many commits.
- BR-3: a folder with documents only is judged by the model: the script gives it the folder's tree (paths and sizes,
  no file opened) and the model answers whether it is a project of documents or a guide (a candidate) or not (left
  behind). This is the only kind judgement the model makes alone.
- BR-4: settled without a question, as today: a candidate a tool of this workspace's `tools/` covers (already here),
  the older workspace's own folders (its instructions, its scripts), scratch. A repository outside the projects folder
  is a candidate too.
- BR-5: the rounds. The open candidates go through three rounds, in this order: POCs, tools, projects. Each round
  shows the candidates still open as checkboxes, each with its evidence in one line; the person selects and confirms;
  the selected leave the next rounds. In a session, a round is `AskUserQuestion` with `multiSelect` (at most 4 options
  a question, 4 questions a call; more candidates take several calls); with no such tool, a text list and a text
  answer. The script records a round in one call: `answer --kind <poc|tool|project> <id>...`. What no round takes is
  left behind.
- BR-6: a candidate taken as a **project** with no repository of its own becomes a new local repository at
  `projects/<kebab-name>`, branch `main`, no remote. When the older workspace's repository tracks the folder and its
  objects are whole, the history is split from it (`git subtree split --prefix`, in a temporary clone under `tmp/`),
  then one commit adds what the files have beyond it; otherwise one commit with the files, "import from the older
  workspace", and the plan says why.
- BR-7: a candidate taken as a **POC** or a **tool** goes to `custom/pocs/<kebab-name>` or `custom/tools/<kebab-name>`
  with its row in the custom layer's index (`scripts/init-repo.sh`), and never holds a repository of its own. When its
  source is a git repository, its `.git` is not brought and its history enters the custom layer's repository under
  that folder (`git subtree add`, from a temporary clone), when its objects are whole; otherwise, and for a folder
  with no repository of its own, its files enter the import's commit of `custom/`.
- BR-8: the files brought (BR-6, BR-7) are those the older workspace's repository tracks in the folder plus those it
  neither tracks nor ignores; never a `.env`, a key, a credential, an ignored file or a build or data folder of BR-1.
  The import's secret scan runs over them; a file with a secret is not brought and the plan names it.
- BR-9: the backlog questions come after the rounds and accept every candidate taken; an item about one becomes an
  `idea` request whose `**Project:**` names it.
- BR-10: the plan accounts for every top folder of the older workspace in exactly one bucket: brought (with its kind),
  the older workspace's own, scratch, left behind. Every folder left behind is listed with the reason of its
  analysis (no code; documents, judged not a project; taken by no round). The plan ends inviting final adjustments in
  the person's own words ("X is a tool", "leave Y"); the model turns each into answers through the script, writes the
  plan again, and applies only on the person's confirmation.
- BR-11: the older workspace stays read-only: no file written, nothing of it run, `.env` files never read; a split or
  a subtree runs in a temporary clone. Nothing is pushed; `custom/` is committed, not pushed, as today.

## 4. Acceptance criteria

- AC-1: Given a folder with only `.tf` and `.sh` files and no manifest, then it is a candidate with its evidence.
- AC-2: Given a folder with a compose file, a README, `deploy/` and two parts with a manifest each, then it is one
  candidate; taken as a project, `projects/<name>` holds its top files, `deploy/` and both parts.
- AC-3: Given a folder of documents only, then the model receives its tree and no file of it is opened; answered a
  project, it is a candidate; answered not, it is listed as left behind with that reason.
- AC-4: Given six open candidates, when the person takes two as POCs, then two of the other four as tools, then one of
  the last two as a project, then each is in its destination and the last one is listed as left behind; a round with
  more than four candidates spans several questions.
- AC-5: Given a project with no repository of its own that the older repository tracks with N commits, objects whole,
  then `projects/<name>` is a repository with no remote whose history holds those N commits, plus one commit when the
  files differ; given a missing object, then one commit and the plan says why.
- AC-6: Given a POC whose source is a repository with 3 commits, then `custom/pocs/<name>` holds its files and no
  `.git`, and the custom layer's history holds the 3 commits; given a tool with no repository, then its files are in
  the import's commit of `custom/`.
- AC-7: Given a `.env`, a key file, an ignored file and a `node_modules/` in a candidate, then none is brought and the
  `.env` was never opened.
- AC-8: Given a backlog item about a candidate taken as a project, then it is an `idea` request whose `**Project:**`
  names it.
- AC-9: Given the plan written, when the person says "X is a tool", then the plan is written again with X as a tool
  before any apply, and apply runs only after the person confirms.
- AC-10: Given any older workspace of the scenario tests, then every top folder is in exactly one bucket of the plan,
  and a folder with code in none fails the test.
- AC-11: Given an import run, then the older workspace is identical before and after (a snapshot of refs, configs,
  statuses, entries and hashes), and nothing was pushed.
- AC-12: Given the copy of a real older workspace of the `import-workspace` AC-10 run, then the folders it missed and
  the project it split are candidates, and that project's backlog items are `idea` requests. The proof is recorded in
  this request, with no company, project, person or path names.

## 7. Out of scope

- Analysing or changing the code brought; normalizing it (that is `/normalize-projects`).
- Creating a remote or pushing anything.
- Importing rules, skills, agents or hooks of the older workspace.

## 11. Stages and effort

| Stage | Effort | Why |
| --- | --- | --- |
| 1. Detection, candidates, buckets and the documents question (BR-1 to BR-4, BR-10), with scenario tests (AC-1 to AC-3, AC-10) | medium | Read-only scan over a tested script |
| 2. The rounds and the final adjustments: `answer --kind`, the skill's checkboxes and text fallback (BR-5, BR-10; AC-4, AC-9) | medium | Questions and answers, no write |
| 3. Bringing what has no repository: file selection and secret scan, the local repository with its split, the custom layer's items with their subtree (BR-6 to BR-8, BR-11; AC-5 to AC-7, AC-11) | high | Git writes, history rewriting in a temporary clone, secrets |
| 4. Backlog to the new candidates, docs, the run on the copy (BR-9; AC-8, AC-12) | medium | Over tested steps |

The agents of each stage run with the stage's effort, passed in the call.

## AC-12 proof — 2026-12-02, on 55ea128

`scripts/workspace-import.py` ran with no model, from the root of a test installation made from the work branch, on a
fresh copy of the real older workspace of the `import-workspace` AC-10 run (a snapshot taken on another machine while
its agents were running; its remotes already moved to a throwaway test project). The agent played the person: the
repositories in scratch answered `data`, the six folders of documents `leave`, the 13 repositories of the projects
folder skipped to keep the run short (they were proven by AC-10), and the rest as below. Nothing was pushed.

- Scan: 15 repositories, 15 code folders with no git (4 covered by tools of this workspace), 6 folders of documents
  only, 38 backlog items; 11 candidates in the rounds. The three folders the AC-10 run missed are candidates, with
  their evidence: the folder of Terraform and shell scripts (`.tf`, `.hcl`, `.sh`, no manifest), the folder of Python
  scripts with their reports (no manifest), and the project of the tools folder as one candidate with its parts
  `api/`, `deploy/`, `docs/`, `web/` (none asked on its own), 235 files tracked by the older workspace's repository.
- The backlog came only after the rounds (no B-n while a round was open), and allowed every candidate taken by its
  destination name. Rounds: the Terraform folder a POC, the Python folder a tool, the split project a project; 8 left
  behind. Its 4 backlog items answered with it, and 1 item with the tool.
- Apply: the project in `projects/<name>` (branch `main`, no remote), the POC and the tool in the custom layer with
  their index rows; 5 requests `idea`, 4 whose `**Project:**` names the project and 1 the tool; 33 items dropped (about
  the older workspace itself, or a skipped project); one commit of `custom/`, not pushed. Every top folder in exactly
  one bucket (`accounted.py`: no problem). The copy identical before and after each run (every entry, mode, size,
  time and hash, and the refs, config and status of its 96 repositories and worktrees).
- History: the copy's own `HEAD` points to a missing object, so the project came in one commit. The first run found
  a defect there: the plan promised a split that apply could not make; fixed in `55ea128` with a scenario test, and
  the plan now says one commit and why before apply (checked on the copy). A second run, on the copy with its broken
  branch pointed at its last complete commit, planned the split with 134 commits; the split made them (134, checked
  in a temporary clone), and the secret scan of those commits found two findings (a token in a test file and a key
  in an example file), so the history did not come and the plan's section Applied says why: one commit.
- The secret scan of the files left out 13 of the project's 235 files, its README and compose file among them, 4 of
  the POC's 35 and 1 of the tool's 9: the core's patterns match variable references such as `AccountKey=${VAR}` and
  `password: value` keys in code (a warning of the stage).

## Owner decisions — 2026-12-02, warnings board of stage 4

The owner answered `fix` to W-1..W-5 and set a security exception for the import, which wins over BR-7, BR-8, BR-11,
AC-6 and AC-7 where they differ: **the import loses nothing; what it must never do is show a secret on the screen or
in the prompt.** A source that is a git repository comes the git way, like a fresh clone (its ignored files stay out);
a local working folder with no repository of its own is copied as-is, deterministically, by the script; adapting what
came to this workspace is the work that follows (`/normalize-projects`).

- BR-8a: a candidate with no repository of its own is copied whole, as-is (every file, `.env`, keys, ignored files and
  build or data folders included; modes, links and times kept), into its destination. Only the selection of BR-8 is
  committed, judged by gitleaks (`--redact`) instead of the core's text patterns, and with no file left out for a word
  in its name; a file gitleaks flags, a `.env`, a key or credential file, an ignored file and a build or data folder
  stay in the working tree, uncommitted, listed by path in the destination repository's `.git/info/exclude`: local
  configuration, not a leak (`rules/security.md` "Secrets"). The plan names them by path and kind before apply.
- BR-8b: no value of a file is ever printed: not by the script (stdout, state, plan, requests), not in the prompt; the
  model never opens a `.env`, a key or a credential file. The script reads them only to copy their bytes.
- BR-8c: a history with gitleaks findings is never dropped. Into `projects/<name>` (a local repository with no remote)
  it comes whole, and the findings (file, commit, rule; never the value) are written in the project's pending-work
  request for `/normalize-projects`: the clone's pre-push refuses them until they are handled. Into `custom/`, whose
  push has no history scan, it stays on a local ref `refs/imports/<kind>/<name>` that no branch push carries, and
  `main` of `custom/` gets the files in the import's commit.
- W-4: a destination name can be changed in the final adjustments; a clash is named in the plan.
- W-5: the end-to-end suite of the import back under its time budget.
- BR-8d, the repositories too (the owner, same day: "Repositórios também"): every local project of the older
  workspace that is a git repository is copied whole, as-is, into its destination (`.git` with every ref and stash,
  the working tree with its uncommitted, untracked and ignored files, `.env` included), instead of the fetch of
  `bring`; the git way (a fresh clone, its ignored files left out) is only for a source given as a remote URL. Nothing
  of the older workspace runs, in the copy either: its git hooks and every setting that runs a command (`core.hooksPath`,
  `core.fsmonitor`, `filter.*`, `diff.*.textconv`, `merge.*.driver`, `core.sshCommand`, `core.pager`, `core.editor`,
  `credential.helper`, `!` aliases and the like) are disabled in the copy, reversibly, and each one is named in the
  project's pending-work request. A worktree is copied whole too, and its pointers repaired in the destination only;
  an `alternates` is resolved in the destination (its objects repacked there, the source only read); missing objects
  and broken refs come as they are and are named. The pending-work request then says what came with the copy
  (uncommitted changes, stashes, worktrees, unpushed branches) to review, instead of "compare by hand in the older
  workspace". The proofs of `import-workspace` (AC-8, AC-10) and AC-12 here are made again on this path.
