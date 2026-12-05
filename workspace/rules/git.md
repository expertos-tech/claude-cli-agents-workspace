# git.md

## Repos

- Repos: `custom/`, each folder of `projects/` that holds a `.git` at any depth, and the clones of `tmp/work/`. A commit belongs to one repo. The workspace root is an installation, not a repo: the core has no `.git`, and `guard-bash` refuses a `git init` or `git clone` that would make one in it.
- Run git as `git -C <repo>`, or through `bash scripts/aiwp-cmds.sh run <work>/<clone> -- <command>`. Do not `cd` into a repo in a compound command: the cwd stays there.
- Inspecting a repo that must stay unchanged: `git --no-optional-locks -C <repo>`, because a plain `git status` writes to its `.git`.

## Authorization

- A clone of `tmp/work/` (`AGENTS.md` "Where work happens"): anything, with no question: commit, amend, rebase, reset, branch. Each commit, rewrite or merge is pushed by the clone's own hooks, after a secret scan of the commits that leave; never push it by hand, and never with `--no-verify`.
- `projects/`: read only (`status`, `log`, `diff`, `fetch`...). The `guard-bash` hook refuses any other git command there. It changes only by `bash scripts/aiwp-cmds.sh gate`, `release`, `hotfix`, `hotfix-tag`, `hotfix-down` and `apply` (below), and by the steps of `/normalize-projects`: `developer`, `checkpoint` and `bring` (`bash scripts/aiwp-gate.sh --help`). The core is no repo and changes only by `aiwp update`, run by the person in a terminal.
- The custom layer (`custom/`): commit and push the files the session wrote there (requests, lessons, the project index), by path. A POC is worked on in a clone of `custom/`, like a project.
- A new remote and pushing a tag: only when the human asks. Each request covers that operation only. The tags the workspace pushes: the release tag `vX.Y.Z` of `/merge --main` (`bash scripts/aiwp-cmds.sh release <repo> --tag vX.Y.Z`, annotated, on the released `main`), the patch tag of `/merge --hotfix` (`bash scripts/aiwp-cmds.sh hotfix-tag <repo> vX.Y.Z`, the same way), and the checkpoint tags of `/normalize-projects` (`ai-workspace-migration/<yyyy-mm-dd>/developer` and `.../main`, annotated, on the heads before any change), by `bash scripts/aiwp-cmds.sh checkpoint <repo>` after the human confirms; they are never moved or deleted.
- Never change git config (user, hooks, remotes) unless asked.
- Verifying a push block on a remote: read the effective permissions of each branch the block covers. Never test it with a real push.

## Work area

- One work folder per request: `tmp/work/<yyyy-mm-dd>-<kebab-slug>/`, never `tmp/` itself. Open a clone of each repo the request touches: `bash scripts/aiwp-cmds.sh open <work> <repo>... [--branch <type>/<slug>]` (`<repo>` relative to `projects/`, or `custom` for a POC). Say the clone's path to the human and work only there.
- Base branch: `developer` where the repo has it, else `main`. `projects/<repo>` stays checked out on its base and is never edited.
- Branch name: `<type>/<kebab-description>`, ASCII, lowercase, with the types of "Commits"; it must not exist on the remote yet, but for a resumed request (`open --resume`).
- The clone has the repo's local `.env` files (copied by `open`); install its dependencies there.
- `bash scripts/aiwp-cmds.sh status` lists the request of each work, the clones, what is not pushed and what is not committed, and a request of `custom/requests/doing/` no work records as `stale`; `close <work>` deletes a work folder once everything in it is merged and on the remote. `close <work> --discard` puts its request back in `custom/requests/`; `--discard --start-over` also deletes its remote work branches and keeps the request in `doing/` ("Requests"). That delete is not the force push of `rules/security.md` "Hard rules": it removes only the work's own branches, each with a lease on the sha its clone last pushed (someone pushed there since: refused, nothing deleted), never `developer`, `main` or a tag.
- A hotfix (`/merge --hotfix`) works on `fix-main/<slug>`, in `tmp/work/<yyyy-mm-dd>-hotfix-<slug>/`, opened with `--branch fix-main/<slug>`: from the last version of the remote `main`, which is its base. Its conflict with `developer`, when there is one, on `fix/<slug>-developer`, from `developer`.
- A release (`/merge --main`) works on `fix/release-vX-Y-Z`, in `tmp/work/<yyyy-mm-dd>-release-vX-Y-Z/`: the full check and the final review of `developer`, its fixes and the dated CHANGELOG.
- A normalization (`/normalize-projects`) works on `feat/ai-workspace-migration` and goes through the gate like any work, after the human approved its plan and tested the branch.

## Gate

The base of a project receives only what the gate checked: `/merge [<work>/<clone>]` (`rules/skills/merge/SKILL.md`). Before phase 1, `/merge` merges the base into the branch and writes the CHANGELOG section of what enters (`rules/docs.md` "CHANGELOG.md").

1. Phase 1, `bash scripts/aiwp-cmds.sh gate <work>/<clone> --test "<full test command>"` (`--docs-only` when only documentation changed): the base updated from the remote and merged into the branch, the full tests, `validate.sh` with every check, env files and secrets in the commits, and the audit of what leaves the base.
2. The review against the request (`rules/review.md`), then the human's answers when the gate found something the request does not explain.
3. Phase 2, `bash scripts/aiwp-cmds.sh gate --merge <work>/<clone> <sha>`: only the sha phase 1 checked, only if the base did not move; fast-forward, push of the base, the work branch deleted from the remote.

- The normalization branch (`feat/ai-workspace-migration`) is judged on what it adds: line 1 of `README.md` must be the marker of the workspace version, `validate.sh` runs its lint checks on the changed files only, and the secret check is the scan of the commits the branch adds (a new secret or env file fails; one already in the base does not, and is reported by `/normalize-projects`). It applies only to a project that needs it (no marker, or out of date; a `-x-y-z` suffix names a pending migration), and the branch may add or change only documentation, images, `.gitignore` and the sample `.env` (deletions allowed). `--untested` replaces `--test` only when the human chose to go on untested, and `guard-bash` asks before it. The branch stays on the remote after phase 2.
- Never merge with a BLOCKER open or a failing check.
- `main` moves only by `/merge --main <project>`, on the human's explicit request: a release clone with the full check, the final review (`rules/review.md`, since the last tag) and its fixes, the CHANGELOG dated, the gate into `developer`, then `bash scripts/aiwp-cmds.sh release <repo> --tag vX.Y.Z` (`developer` into `main` by fast-forward, and the tag).
- A hotfix (`/merge --hotfix <project> <description>`, on the human's request): a clone from `main`, only what the error needs, phase 1 against `main` and a review of the fix (`rules/review.md`), the human's OK, then `bash scripts/aiwp-cmds.sh hotfix <work>/<clone> <sha>` (`main` by fast-forward), `hotfix-tag <repo> vX.Y.Z` when the human says to publish, and `hotfix-down <repo>`: `main` merged into `developer` (a merge commit; a conflict goes through a `fix/<slug>-developer` clone and the gate).
- Blocked repo: while the remote `main` holds a commit the remote `developer` does not, the gate refuses every merge into that `developer` (except a branch that holds that `main`, which clears it) and `release` refuses; computed from git at each run, so it survives a cancel or a crash, and clears when `developer` holds `main`.
- Terraform changes the cloud only by `bash scripts/aiwp-cmds.sh apply <repo> <module>` (plan from `main`), then `... --apply <plan>` after the human confirms that plan; both on the human's explicit request.

## Waves

A wave is one step of a plan in steps ("Steps and effort" of a request); a request with one step or none is one wave, closed when it ends. A question or read-only work opens none, and neither does `/new-request`: its own commit and push are its checkpoint.

- A part never goes through the gate on its own: the merge happens only when the human types `/merge` (the gate refuses phase 2 otherwise).
- End of a task: the tests of what changed pass; publish the task's Docker copy (`bash scripts/aiwp-cmds.sh up <work>/<clone>`; a project with no compose stack: nothing to publish); the closing board gives the copy's addresses, what to test (one item per acceptance criterion) and the two ways out. `/pilot` decides who runs the detailed check of the copy (`rules/quality.md` "Verification mode").
- `up` exits 3 when the Docker network check fails (`rules/security.md`): nothing was published, or the copy it just started collided and was destroyed. Show box C exactly as printed and ask 1 or 2. 1, fix: `python3 -I scripts/docker-network.py fix`; when it stops because Docker must restart, say that its running containers stop, ask, and on yes run it with `--yes`; exit 3: show the message it prints (the command for a terminal outside Claude Code) and wait until the person says it ran; then `up` again. 2, run without Docker: `bash scripts/aiwp-cmds.sh playground <work>/<clone>`. The board's `Copy:` never claims a copy that was not published.
- A base that publishes to production (a pipeline of the repo deploys from it, or its docs say so): the gate asks the human before phase 2.

Closing a wave, in this order:

1. Checkpoint of the work: commit in each clone what the session changed ("Commits"). The clone pushes it; `bash scripts/aiwp-cmds.sh status` shows `not-pushed=0`. A push that fails goes to the board; never force it.
2. Warnings board, only when the wave gathered warnings (`rules/security.md` "Warnings"): the board below, numbered, the last thing of the reply. Then stop, with no closing board, until the human has decided every warning; the board stays until then, with or without a person watching (the human runs `/merge` afterwards in any case). An answer that misses a warning or is unclear: the board again with only those. The answers:
   - `fix`: done now, in the clone; the tests of what changed run again; committed and pushed as in step 1.
   - `request`: a `ready` request in `custom/requests/`, adjustment size of `templates/request.md`, with the warning as its source; committed in step 4.
   - `accept`: the risk is kept. It is an authorization: `/merge` gives it to the review and never reports it again.
3. Resume point. Work left in the plan: append to the request, after a `---`, `## Stopped — <yyyy-mm-dd>`: where the work stopped (the work folder, the clone, its branch and the sha of step 1), the decisions taken (those of the warnings board included), the pending items, and the next steps with their effort ("Steps and effort"). The request stays in `custom/requests/doing/`, where `/request` moved it: the next `/request <name>` finds it there and resumes. A loose request already has its file in `doing/` (`AGENTS.md` "Where work happens"). Another one typed in the conversation, or `tmp/request.md`, is first written in `custom/requests/` as `<yyyy-mm-dd>-<kebab-slug>.md` (never overwriting: `-2`, `-3`), with a "Requested" section, and stays there. Nothing left: nothing appended; `/merge` records the delivery ("Requests").
4. Checkpoint of `custom/`: commit by path only this session's files there (both paths of a move), then push. Other sessions' files stay out.
5. Closing board, the last thing of the reply: it is the delivery report. Its labels stay as below; the values are in the language of the conversation. Its `Warnings:` line lists the decision of each warning of step 2. Then stop: the next wave starts in a new session, from the request.

The closing board, the summary of `/merge` and any "next request" line never offer a request of `custom/requests/doing/` as one to run: it is in progress in another work, and they name it `<file>.md in progress: <work>` (`bash scripts/aiwp-cmds.sh status` gives the work), the words `in progress:` in English like the labels, with no `/request` command. The one exception is this wave's own request with steps left: its next step runs with `/request <file>.md`, which resumes it.

The warnings board looks like the closing board, so it stands out. Its labels stay as below; the values are in the language of the conversation, each warning in the format of `rules/security.md` "Warnings":

```text
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
⚠ WARNINGS: <n> — decide each one before the closing
W-1  <what was seen>
     Why:      <why it may be a problem>
     Risk:     <HIGH | MEDIUM | LOW> — <impact>
     Suggest:  <what the human can do> (recommended: fix | request | accept)
W-2  ...
➜ Answer: W-1 fix|request|accept, W-2 fix|request|accept
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

The closing board:

```text
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
WAVE CLOSED: <step>
Done:       <what changed; repo, branch and sha pushed>
Verified:   <check and result>
Copy:       <group agent_<MMDD>-<slug>: each address with its port | none: no compose stack | not published: Docker network check (playground: each address | waits for the fix)>
Test:       <one item per acceptance criterion: what to do on the copy and what to see>
Left:       <next steps, with effort | nothing: the plan is over>
Pending:    <refused push | none>
Warnings:   <the decision of each warning of the board: W-1 accept, W-2 fix in <sha>, W-3 request <file> | none>
Request:    custom/requests/<file>.md | none
➜ Approved: /merge <work>/<clone>   Not approved: bash scripts/aiwp-cmds.sh close <work> --discard
➜ You can clear the context and start a new session[: /request <file>.md][; <file>.md in progress: <work>]
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

## Requests

A request goes through four folders of `custom/requests/`, one per state of its work:

| Folder | State | Moved by |
| --- | --- | --- |
| `custom/requests/` | Pending: `idea` (decisions open) or `ready` | `/new-request`, the human, a review finding; `bash scripts/aiwp-cmds.sh close <work> --discard` puts one back |
| `custom/requests/doing/` | In progress: its work is open in `tmp/work/<work>/`, from the open of its clone until `/merge` | `/request`, through `bash scripts/aiwp-cmds.sh open ... --request <file>`, right after the clones open |
| `custom/requests/qa/<project>/` | On `developer`, not released; a hotfix: on `main`, marked `Merge into developer pending.` | `/merge`, after phase 2; `/merge --hotfix`, once `main` has the fix |
| `custom/requests/done/<project>/` | Released | `/merge --main <project>`; `/merge --hotfix`, once `developer` holds `main` |

- A request moves once, to `doing/`, when its clone opens, and never again while its waves run: a wave that stops leaves it there, and `/merge` takes it from there (or from `custom/requests/`, for one that never went through `doing/`) to `qa/<project>/`. `doing/` is one flat folder (the `**Project:**` line names the project). `tmp/request.md` and a request typed in the conversation never go to `doing/`. `<project>` is the project the release names (`rules/rules.md` "Workspace projects"); a request that touched several projects gets one copy per project.
- At each merge into `developer`, `/merge` appends to the request, after a `---`, `## Execution — <yyyy-mm-dd>, merged into developer at <sha>`: what was done by step with the commits, the decisions taken while running, the deviations from the request, the status of each acceptance criterion (proven: how; pending: what is missing; failed: why), the checks, the decision of each warning (of the waves' boards and of the merge's: `W-1 accept`, `W-2 fix in <sha>`, `W-3 request <file>`), and what is left. A request with no file gets one in `qa/<project>/` with a "Requested" section that sums up what the human asked.
- `/merge --main` validates everything in `qa/<project>/` against what was done, and adds `Released in <project> vX.Y.Z` to each file it moves to `done/<project>/`.
- There is no backlog: an idea is a pending request in state `idea`, in the adjustment size of `templates/request.md`. A warning becomes a `ready` request when the human answers `request` in a warnings board ("Waves"), of a wave or of `/merge`.
- Commit and push of `custom/` by path, as in "Authorization".

## Commits

- One logical change per commit. Never mix a refactor with a feature, or unrelated files.
- Stage by path, then commit by the same paths: `git add -- <paths>`, then `git commit -F <file> -- <paths>`; a commit by path alone fails for a file git does not track yet. Never `git add -A` or `git add .` without reading what it adds.
- Write the paths out in the command, never in a shell variable: the session's shell may be zsh, which passes an unquoted variable as one word.
- Never stage a secret, `.env`, a credential or personal data. A clone's pre-push hook refuses commits that add `.env` or `local.settings.json` and commits gitleaks finds a secret in, so they never leave the machine; in `custom/`, the `guard-bash` hook refuses such a commit.
- Ignoring a folder at the repo root: anchor the pattern (`/reports/`). An unanchored one hides same-named folders elsewhere.
- Message: Conventional Commits, English, imperative and specific title of at most 72 characters, no final period. A body with at least one bullet: what changed and why.
- A commit made by an agent ends its body with the paragraph `[#automatic-agent-commit]`. No co-author or tool trailer.

```text
<type>(<scope>): <imperative summary>

- <what changed and why>

[#automatic-agent-commit]
```

- Types: `feat`, `fix`, `docs`, `refactor`, `test`, `chore`, `perf`, `build`, `ci`. Breaking change: `!` after the scope and a `BREAKING CHANGE:` footer.
- Workspace scopes: `ai` (`AGENTS.md`, `rules/`), `agents`, `skills`, `scripts`, `docker`, `docs`, `decisions`, `projects`, or the item name under `tools/`. Custom layer scopes: `requests`, `plans`, `docs`, `rules`, `projects`, or the POC name under `custom/pocs/`. Project scopes: the module name; `docs`, `infra`, `deps`.

## Return points

- The work branch is on the remote at every commit: that is the return point of the work. Before a normalization, the checkpoint tags ("Authorization") are the return point of `developer` and `main`. Before rewriting a branch whose commits matter (a rebase that drops commits), an annotated local tag `backup/<yyyy-mm-dd>-<kebab-description>` in the clone. Never push it.
- The final local stack always has its checkpoint: `/docker-deploy` (`bash scripts/aiwp-cmds.sh deploy`) tags the images it replaces, and `rollback <repo>` returns to them. A task's copy needs none: it lives in its own `agent_` group and is destroyed at the merge or at `close --discard`.
- Deleting a whole project, POC or tool: `AGENTS.md` "Safety".
