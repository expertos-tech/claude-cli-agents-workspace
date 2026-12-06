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

## AC-12 proof — 2026-12-02, on 3e27d47

`scripts/workspace-import.py` ran with no model, from the root of test installations made from the work branch, on a
fresh copy of the real older workspace of the `import-workspace` AC-10 run (a snapshot taken on another machine while
its agents were running; the original of that copy is still on this machine, so the worktree pointers of the copy name
it). The agent played the person as in the earlier proof: the repositories in scratch `data`, the six folders of
documents `leave`, the Terraform folder a POC, the Python folder a tool, the split project a project, the backlog. Of
the 13 repositories of the projects folder three were imported, the other ten skipped to keep the run short: one with
a remote, three worktrees, a changed file and unpushed branches; one with no remote, two worktrees and 13 branches
never pushed; one with a remote, one worktree, a changed file and an unpushed branch. The copy holds no repository
with a ref to a missing object or a gone alternates but its own (its `HEAD` points to a missing object): those cases
are proven by the scenarios with invented data. Nothing was pushed, and no remote was added.

- Scan: 15 repositories, 13 worktrees, 38 backlog items; the three folders the AC-10 run missed are still
  candidates, and the backlog items still `idea` requests (11 kept: 6, 4 and 1 by the project, POC or tool they are
  about), asked after the rounds.
- Defect found by the first run: the copy's worktrees, whose pointers name the original still on this machine, were
  taken for worktrees outside the older workspace, read there and not copied. Fixed in `3e27d47` with a scenario
  test (a copy whose original stays): a worktree paired with its entry in the copy is read and copied where it is
  in the copy, never in the original. The next runs copied all six.
- Repositories: the three copied whole: their 2430 working-tree entries all equal (the hash of each file, the target
  of each link), their 68 refs all in the copies, the same uncommitted, untracked and ignored files (4 status
  lines); each copy's hook moved to `.git/hooks.disabled-by-import/` (3), no setting that runs a command found. The
  six worktrees copied to `projects/.imported/<project>/` (2103 entries, all equal), each a worktree of its
  project's copy, its git folder inside the workspace.
- Candidates: copied whole (281 entries, all equal); committed: the tool 9 of 9 files, the POC 35 of 35, the project
  235 of 237 (a `.env` and an ignored file stay in its working tree, listed in its `.git/info/exclude`). gitleaks
  flagged none of these files, where the core's patterns of the earlier run had left out 18 (W-1).
- History: with the copy's `HEAD` on a missing object, the project came in one commit, and the plan said why
  before apply. A second run, on the copy with its branch moved to its newest complete ref (in the copy only), split
  134 commits; gitleaks found 2 findings in them; the history came whole, and the project's pending-work request
  names the 2 findings by file, commit and rule (BR-8c), where the earlier code left that history out.
- Secrets (BR-8b): the 2 `.env` and key files of the imported folders hold 22 values; none is in the state, the plan,
  a request, the output of a run, or an object of `custom/` or of the new project (compared by count, never shown).
- Every top folder in exactly one bucket (`accounted.py`: no problem), on each run. The copy identical before and
  after each run (every entry, mode, size, time and hash, and the refs, config and status of its 96 repositories and
  worktrees). 4 pending-work requests, one commit of `custom/`, not pushed.

### Again on `9ea9b7f`, after the merge-review fixes (W-1..W-8)

One run, from a test installation of the work branch (installer checks PASS), on a fresh copy of the same older
workspace, the person played as above; one more repository of the projects folder imported (four, nine skipped),
the one whose copy holds links, so that links of real data are proven. The link questions would have been answered
with their recommendation: none was asked.

- Links: 114 in the older workspace, 37 of them in what is copied (relative links of a dependency folder); each
  recorded with the target it had and the one it has (37 in the state, the plan's table and the pending-work
  request), all naming their copy as they were: 0 pointed elsewhere, 0 L-n questions, 0 brought, kept or removed.
  The other 77 are in scratch and in worktrees of another machine, not copied.
- Repositories: the four copied whole, 25,454 working-tree entries all equal, 97 refs all in the copies, the same
  status (7 lines) and stashes; one hook moved aside in each (4), no setting that runs a command; no active hooks
  folder left in any copy. The six worktrees: 2,103 entries all equal, each with its git folder in the workspace.
- Candidates: 281 entries, all equal; committed: the tool 9 of 9, the POC 35 of 35, the project 235 of 237. History:
  the copy's `HEAD` still points to a missing object, so the project came in one commit, as the plan said.
- Secrets: 2 `.env` and key files, 22 values; none in the state, the plan, a request, the output, or an object of
  `custom/` or of the new project.
- The copy identical before and after (322,803 snapshot lines: every entry, mode, size, time and hash, and the refs,
  config and status of its 96 repositories and worktrees). 5 pending-work requests, 15 backlog requests, one commit of
  `custom/`, nothing pushed; no remote that is a local path among the four.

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
  push has no history scan, it stays on a local ref `refs/imports/<kind>/<name>/HEAD` that no branch push carries, and
  `main` of `custom/` gets the files in the import's commit. Nothing of a repository taken as a POC or a tool is lost
  either: every other ref of it (local branches, tags, stash entries, the heads of its worktrees) goes to local refs
  under `refs/imports/<kind>/<name>/` of `custom/`, which no branch push carries, and its git folder and worktrees,
  with their uncommitted work, are copied as-is to `projects/.imported/.custom/<pocs|tools>/<name>.git` and beside
  it. Its work clones too, like a project's: each copied whole beside it (hooks and settings that run a command
  disabled), its branches not in the repository (not pushed, or local only) fetched to
  `refs/imports/<kind>/<name>/clones/<clone>/` of `custom/`. The plan and the summary name them.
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

## Execution — 2026-12-02, merged into developer

Done, by stage (work branch `feat/import-workspace-code-folders`):

- Stage 1, detection, candidates, buckets and the documents question (medium): `b069a6a`. Code found by its files
  (manifests, `Dockerfile` or compose file, the extensions of BR-1), a candidate with its parts and evidence, a D-n
  question with the folder's tree, every top folder in one bucket; `accounted.py` fails a plan that misses one.
- Stage 2, the rounds and the adjustments (medium): `b9d9d49`. `answer --kind <poc|tool|project> <id>...`, the skill's
  checkboxes (`AskUserQuestion`, `multiSelect`) and its text fallback, the adjustments after the plan.
- Stage 3, bringing what has no repository (high): `ce79595`. A repository outside the projects folder became a
  candidate of the rounds (the gap of BR-4 and AC-6), the file selection, the split into a local repository, the
  subtree into `custom/`, the apply steps.
- Stage 4, backlog, docs, the run on the copy (medium): `3e50339` (B-n after the rounds, about any candidate taken),
  `55ea128` (a defect AC-12 found: the plan promised a split a broken `HEAD` could not make).
- The warnings board of stage 4, answered `fix` for W-1..W-5, with the owner's decision D-7 ("Owner decisions" above;
  `b8a886a`, `b02ab23`): `b38d343` (every folder and repository copied whole, only what gitleaks finds safe
  committed, the rest in `.git/info/exclude`, hooks and command settings disabled in the copy, worktrees and work
  clones under `projects/.imported/`, a history with findings kept, rename in the adjustments, the end-to-end suite
  split in two), `c55349b` (skill, docs, one line in `rules/security.md` "Secrets"), `3e27d47` (a defect AC-12
  found: in a copied workspace the worktrees were read at the original), `0251a59` (the AC-12 proof again),
  `65f4a50` and `ff8c5db` (every ref of a POC or tool repository kept on `refs/imports/...`), `fcb9848` and `a94d38a`
  (the work clones of a POC or tool copied and their own branches kept).
- The two security BLOCKERs of the merge review, fixed in `598bb5c` (BR-8d, BR-11): the links of a git folder (a
  `.git` that is a link, a linked `hooks/` or `config`) are copied as files, never as links, and a `.git` link is a
  repository for the scan, so no git command runs through it into the older workspace; a submodule's git folder is
  disabled like the top one; a `.git` file of no repository is kept, pointed at the copy, made the copy's own `.git`
  or moved aside; a folder taken as a project leaves the repositories and worktrees inside it to their own steps; a
  last check after every copy fails the step when a git folder could still run or reach the older workspace; the
  untracked `.env` and key files of a repository copied whole go to its `.git/info/exclude`. A third end-to-end suite,
  `test-workspace-import-git.sh`.
- The owner's decisions on the warnings of the merge review (a local folder import is an as-is copy, then adapted):
  `f8cf071`, `a4b8b21`, `0909c4f`, `9ea9b7f`. Every link stays a link, in a git folder too (W-8, W-6: the copy as
  files of `598bb5c` is gone); after the copy a link that names a place copied is pointed at its copy, one that names
  any other place is an L-n question per place, recommending bring (W-2); one function handles every link and records
  each with its old and new target in the state, the plan and the pending-work request, and no write follows a link
  out of the workspace; a bare repository inside a copy is disarmed and checked (W-3); a remote that is a local path
  is kept and named after apply (W-4); every repository of a copy gets its secret files in its own exclude, those it
  already tracks named, and `rules/security.md` "Secrets" says so (W-5); a candidate taken comes whole, with the
  repositories inside it (W-7).

Decisions taken while running (the agent's, not asked): the manifest list widened (`requirements.txt`, `Pipfile`,
`Makefile`, `CMakeLists.txt`, `settings.gradle`, `.fsproj`, `.vbproj`); a top `scripts/` and every instruction
folder are the older workspace's own; a candidate a tool of `tools/` covers is "left behind: already here"; a folder
that only holds others has no row of its own and counts as accounted when every unit under it has one; the copy is
made by `workspace-import.py`, `bring` kept for its other callers; a detached head becomes a branch `import/<name>`;
command settings move to `<config>.disabled-by-import`, hooks to `.git/hooks.disabled-by-import/`; a broken `HEAD`
of the older workspace gives one commit, with no fallback to another ref.

Deviations: BR-7, BR-8, BR-11, AC-6 and AC-7 as written are replaced by the owner's decision D-7 (BR-8a to BR-8d):
`.env` files and keys are copied byte for byte (never opened by the model, never printed, never committed), and the
repositories of the older workspace are copied whole instead of fetched by `bring`.

Acceptance criteria:

- AC-1, AC-2, AC-3, AC-10: proven by unit and end-to-end scenarios; AC-10 checked by `accounted.py` at every plan of
  the end-to-end suites and on the real copy.
- AC-4, AC-9: proven by unit and end-to-end scenarios.
- AC-5: proven by scenarios (a split of N commits plus one; a missing object gives one commit) and on the real copy
  (134 commits split and kept, with their findings named).
- AC-6, AC-7 (as D-7 restates them): proven by scenarios: a POC repository's history and every other ref, its work
  clone's own branch; a `.env`, a key, an ignored file and `node_modules/` copied, none committed, no value printed.
- AC-8: proven by unit and end-to-end scenarios and on the real copy.
- AC-11: proven by the before/after snapshot in every end-to-end scenario and on the real copy (96 repositories and
  worktrees identical); nothing pushed.
- AC-12: proven on the real copy ("AC-12 proof" above). Missing objects and gone alternates in a project repository
  only by scenarios: the copy has none but its own `HEAD`.

Checks: `python3 -I -B test_workspace_import.py` (87 tests), `test-workspace-import.sh` (23, 43 s),
`test-workspace-import-folders.sh` (11, 27 s) and `test-workspace-import-git.sh` (6, 7 s); `validate.sh --only python` and `--only shell`;
`bash tests/check.sh --base origin/developer --i18n-pending` with `origin/developer` merged before every run, PASS on
`9ea9b7f`; four test installations PASS, the last one the AC-12 run again on `9ea9b7f`.

Warnings of the stages: W-1 fix in `b38d343`, W-2 fix in `b38d343`, W-3 fix in `b38d343`, W-4 fix in `b38d343`, W-5
fix in `b38d343`; the loss of a POC or tool repository's other refs and of its work clones, found after, fixed in
`65f4a50` and `fcb9848`.

Warnings of the merge review: W-1 fix (AC-12 run again on `9ea9b7f`), W-2 fix in `f8cf071` and `0909c4f` (a link
inside a git folder is offered bring or remove, never keep), W-3 fix in `f8cf071`, W-4 fix in `f8cf071` (named only),
W-5 fix in `f8cf071`, W-6 fix in `0909c4f`, W-7 fix in `f8cf071`, W-8 fix in `f8cf071` (links stay links).

Left: the translations (pending until the release).
