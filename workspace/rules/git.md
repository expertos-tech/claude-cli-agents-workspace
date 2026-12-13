# git.md

> **Mandatory until this notice is removed:** the complete git flow (`/merge`, `/promote qa`, `/promote main`, `/bugfix`) has not run end to end on a real repository yet. During a merge, a promotion or a fix, anything that does not happen as the skill and its scripts say (an unexpected error or output, a branch, a tag or a request in a state the step does not expect, a check that cannot run) stops the operation where it is, and the human is asked with `AskUserQuestion` how to proceed; a refusal the flow defines (a lock, a missing order, a failing test) is not such a case. It is a validation stage that lasts until the maintenance project (the maintenance and the product) first reaches `main`: the version commit of that first promotion removes this notice, with no other change and no mention anywhere, so no final version carries it, and the cycle close takes that commit down to `qa` and `developer`; from then on the notice is gone for good and never returns.

## Repos

- Repos: `custom/`, each folder of `projects/` that holds a `.git` at any depth, and the clones of `.work/clones/`. A commit belongs to one repo. The workspace root is an installation, not a repo: the core has no `.git`, and `guard-bash` refuses a `git init` or `git clone` that would make one in it.
- Run git as `git -C <repo>`, or through `bash scripts/aiwp-cmds.sh run <work>/<clone> -- <command>`. Do not `cd` into a repo in a compound command: the cwd stays there.
- Inspecting a repo that must stay unchanged: `git --no-optional-locks -C <repo>`, because a plain `git status` writes to its `.git`.

## The flow

Every repo of `projects/` follows the git flow `developer` → `qa` → `main`: three permanent branches, `developer` (reviewed code in evolution), `qa` (code released for homologation) and `main` (code released for production), nothing developed on `qa` or `main`. Which branch starts from where and enters what is the table of the flow, one source for every script, hook, rule and skill: `python3 -I scripts/git-flow.py table`. Never copy it; read it, or ask the script (`type`, `base`, `start`). The workspace itself is outside the flow. `custom/`, and each POC and tool of its own, follow it without `qa` (the kind `custom` of the table, `python3 -I scripts/git-flow.py kind <repo>`): an ordinary branch from `developer`, `/merge` into `developer` after the tests of what changed (a POC or tool: the command of its README "How to test"; `custom/` itself: the check of each index it changes and of its rules configuration), and `/promote main <target>` from `developer` straight to `main` with a final tag `vX.Y.Z`, no candidate, its requests of `custom/` alone moving from `dev` to `main` in that promotion's commit `chore(requests): promote <n> requests to main` (a request that also changes a project follows the project's promotions); no `fix-qa/` or `fix-main/` branch (a fix is an ordinary branch, then `/promote main`). A new one is born with `developer`; an older one gets it from `aiwp update` (`bash scripts/custom-repos.sh adopt`: `developer` from `main`, pushed where there is a remote, the checkout of `custom/` moved to `developer`); until then its branches start from `main` and enter `main`, as before. The checkout of `custom/` stays on `developer`: the container stacks start from the read-only copy of its `main`, `.work/custom-main/` (`rules/rules.md` "Workspace layout"). A repo gets `qa` once, at its adoption (`/normalize-projects`, `migrations/0.2.0.md`); before it has `developer`, an ordinary branch starts from `main`.

- Each permanent branch moves only by the operation the human orders for it: `/merge` (a work branch into its destination), `/promote qa|main` (a candidate `vX.Y.Z-rc.N` into `qa`, its final `vX.Y.Z` into `main`), `/bugfix qa|main` (a fix and its way down).
- A fix of `qa` or `main` goes down in a chain carrying only the fix, `main` → `qa` → `developer`, so `main` stays in `qa` and `qa` in `developer`; it ends only when its last step is merged.
- Three locks, in the scripts and the hooks of the clones: creation (the script gives the base by the name), commit (on the base the clone recorded) and merge (the branch brings only its own commits, nothing of another permanent branch). A permanent branch or a tag moved by any other path is refused (`rules/security.md` "Hard rules").

## Authorization

- A clone of `.work/clones/` (`AGENTS.md` "Where work happens"): anything, with no question: commit, amend, rebase, reset, branch. Each commit, rewrite or merge is pushed by the clone's own hooks, after a secret scan of the commits that leave; never push it by hand, and never with `--no-verify`.
- `projects/`: read only (`status`, `log`, `diff`, `fetch`...). The `guard-bash` hook refuses any other git command there. It changes only by `bash scripts/aiwp-cmds.sh gate` and `apply` (below), `promote` and `bugfix` (`bash scripts/aiwp-flow.sh --help`), and by the steps of `/normalize-projects`: `developer`, `qa`, `checkpoint` and `bring` (`bash scripts/aiwp-gate.sh --help`, `bash scripts/aiwp-cmds.sh qa --help`). The core is no repo and changes only by `aiwp update`, run by the person in a terminal.
- Within the flow, branches, commits, merges, pushes and tags happen with no intermediate question: under the person's `/merge`, `/promote` or `/bugfix`, every step of that operation runs, its locks and reviews included. Only the operation itself is the person's order, and only the person completes a publication (the deploy) from the commit and tag the flow returns.
- The custom layer (`custom/`): commit and push the files the session wrote there (requests, lessons, the project index), by path. A POC or a tool is worked on in a clone of its own repository and `custom/` itself in a clone of `custom/`, like a project, and so are the plans and requests of `/draft-prompt` and `/new-request`, which enter `custom/` only through `/merge`.
- A new remote: only when the human asks; each request covers that operation only. The tags the workspace pushes, annotated, never moved, deleted or reused: the version tags of the flow, made only by its scripts on the commit the checks judged (`vX.Y.Z-rc.N` by `/promote qa` and `/bugfix qa`, `vX.Y.Z` by `/promote main` and `/bugfix main`, in the format each project already uses), and the checkpoint tags of `/normalize-projects` (`ai-workspace-migration/<yyyy-mm-dd>/developer` and `.../main`, on the heads before any change), by `bash scripts/aiwp-cmds.sh checkpoint <repo>` after the human confirms. A new publication of the same candidate gets a new `rc.N`.
- Never change git config (user, hooks, remotes) unless asked.
- Verifying a push block on a remote: read the effective permissions of each branch the block covers. Never test it with a real push.

## Work area

- Work lives in `.work/`, never in `tmp/`, which can be deleted at any time, even while a stack, a playground or a promotion runs (`rules/rules.md` "Workspace layout").
- One work folder per request: `.work/clones/<yyyy-mm-dd>-<kebab-slug>/`, never `.work/` itself. Open a clone of each repo the request touches: `bash scripts/aiwp-cmds.sh open <work> <repo>... [--branch <type>/<slug>]` (`<repo>` relative to `projects/`; `custom/pocs/<name>` or `custom/tools/<name>` for a POC or a tool; `custom` for `custom/` itself, the plans and requests of `/draft-prompt` and `/new-request` on `docs/<slug>` included). Say the clone's path to the human and work only there.
- Base branch: the one the branch's type gives ("The flow"), with the commit it starts from, computed by `open` from the table, never chosen. `projects/<repo>` stays checked out on `developer` and is never edited; `qa` and `main` are moved as refs, never checked out.
- Branch name: `<type>/<kebab-description>`, ASCII, lowercase, with the types of "Commits", or `fix-qa/<slug>`, `fix-main/<slug>` under `/bugfix`; it must not exist on the remote yet, but for a resumed request (`open --resume`). The way-down branches (`fix-qa-<sha>/`, `fix-main-<sha>/`) are created only by the flow's scripts.
- The clone has the repo's local `.env` files (copied by `open`); install its dependencies there.
- `bash scripts/aiwp-cmds.sh status` lists the request of each work, the clones, what is not pushed and what is not committed, and a request of `custom/requests/doing/` no work records as `stale`; `close <work>` deletes a work folder once everything in it is merged and on the remote. `close <work> --discard` puts its request back in `custom/requests/to-do/`; `--discard --start-over` also deletes its remote work branches and keeps the request in `doing/` ("Requests"). That delete is not the force push of `rules/security.md` "Hard rules": it removes only the work's own branches, each with a lease on the sha its clone last pushed (someone pushed there since: refused, nothing deleted), never `developer`, `qa`, `main` or a tag.
- A fix of `qa` or `main` (`/bugfix qa|main`) works on `fix-qa/<slug>` or `fix-main/<slug>`, one clone per repo it touches, all on the same branch name; each step of its way down gets its own clone, opened by `bash scripts/aiwp-cmds.sh bugfix down <work>` (`rules/skills/bugfix/SKILL.md`).
- **Mandatory:** every fix of `qa` or `main` keeps its migration record and guide in `custom/migration/` as it runs (`bash scripts/aiwp-cmds.sh bugfix migration <work> ...`, `python3 -I scripts/flow-migration.py --help`): `open` creates them; after each correction is committed, `suggest`, its section `## C-<n>: <summary>` in the guide, then `record`; at each step of the way down, read the guide (`show`, which `bugfix down` prints), follow the situation of each correction and record the outcomes the flow does not record itself (`outcome`; `adapted` with its notes in the guide). A facilitator, never a block: the flow prints what is missing as `migration:` lines and goes on, and without a record the way down goes on by the code.
- A promotion (`/promote qa|main`) opens no clone: its script makes the version commit without touching a checkout and moves `qa` or `main` by a fast-forward (`rules/skills/promote/SKILL.md`).
- A normalization (`/normalize-projects`) works on `feat/ai-workspace-migration` and goes through the gate like any work, after the human approved its plan and tested the branch.
- A clone opened by the flow before this one (its recorded base is not the one its type gives, such as a `fix/` branch from `main`) is refused by the gate with the way out: `close <work> --discard` (its commits stay on the remote branch) and open again, bringing only its own changes.

## Gate

A permanent branch receives a work branch only through the gate: `/merge`, with no parameter (`rules/skills/merge/SKILL.md`), into the one destination the branch's type gives. Before phase 1, `/merge` merges the destination into the branch and writes the CHANGELOG entries of what enters (`rules/docs.md` "CHANGELOG.md").

1. Phase 1, `bash scripts/aiwp-cmds.sh gate <work>/<clone> --test "<command>"` (the complete test of the difference, level 3 of `rules/quality.md` "Test levels") (`--docs-only` when only documentation changed): the destination updated from the remote and merged into the branch, the merge lock, the full tests, `validate.sh` with every check, env files and secrets in the commits, and the audit of what leaves the destination.
2. The review against the request (`rules/review.md`), then the human's answers when the gate found something the request does not explain.
3. Phase 2, `bash scripts/aiwp-cmds.sh gate --merge <work>/<clone> <sha>`: under the lock of the repo, only the sha phase 1 checked, only if the destination did not move; fast-forward, push of the destination, the shas recorded in the log of the merge, the work branch deleted from the remote, then the closing check (every commit on the remote, nothing pending).

- The normalization branch (`feat/ai-workspace-migration`) is judged on what it adds: line 1 of `README.md` must be the marker of the workspace version, `validate.sh` runs its lint checks on the changed files only, and the secret check is the scan of the commits the branch adds (a new secret or env file fails; one already in the base does not, and is reported by `/normalize-projects`). It applies only to a project that needs it (no marker, or out of date; a `-x-y-z` suffix names a pending migration), and the branch may add or change only documentation, images, `.gitignore` and the sample `.env` (deletions allowed). `--untested` replaces `--test` only when the human chose to go on untested, and `guard-bash` warns before it. Like any work branch, it leaves the remote after phase 2, its sha recorded; the checkpoint tags stay as the record.
- Never merge with a BLOCKER open or a failing check.
- One `/merge` takes every ready work of the session, each clone once: the clones its order covers, listed first, with no question of which (`rules/skills/merge/SKILL.md` "Which work"); several works run in parallel subagents and end in one closing board ("Several works" there). Its end spends the order (`bash scripts/aiwp-cmds.sh gate --end-order`): a work that did not enter needs a new `/merge`.
- `/merge` never promotes and never deploys. `qa` moves only by `/promote qa` and `/bugfix qa` (and the way down of a fix of `main`); `main` only by `/promote main` and `/bugfix main`; each on the human's order, the version and its tag on the commit the checks judged, by a fast-forward (`bash scripts/aiwp-flow.sh --help`, `rules/skills/promote/SKILL.md`, `rules/skills/bugfix/SKILL.md`). A remote that refuses the push of `qa` or `main` (a protected branch): nothing moves and nothing is tagged; `/promote main` opens a pull request instead, and tags after its merge.
- A way down pending (a fix merged on `qa` or `main` that the branch below does not hold yet) blocks no merge into `developer`: phase 2 says it, and `/bugfix` takes it down.
- One operation at a time per repo: the gate, a promotion and a fix take the lock of the repo (`.work/merges/<repo>/`) and keep a log of each step there; a second one is refused, naming the first. Every step reads the state first and goes on from where one stopped. The listing of the operations that stalled, `/merge-sweep`, comes with a later version.
- Terraform changes the cloud only by `bash scripts/aiwp-cmds.sh apply <repo> <module>` (plan from `main`), then `... --apply <plan>` after the human confirms that plan; both on the human's explicit request.

## Waves

A wave is one step of a plan in steps ("Steps and effort" of a request); a request with one step or none is one wave, closed when it ends. A question or read-only work opens none, and neither do `/draft-prompt` and `/new-request`: their commits in their clone of `custom/` are their checkpoint, and `/merge` takes them in.

- A part never goes through the gate on its own: the merge happens only when the human types `/merge` (the gate refuses phase 2 otherwise), one `/merge` for every work ready in the session ("Gate"). A promotion or a fix of `qa` or `main` is never the end of a wave: the closing board offers `/merge` only; `/promote` and `/bugfix` are the human's to type, when the human decides.
- End of a task: the tests of what changed pass; publish the task's Docker copy (`bash scripts/aiwp-cmds.sh up <work>/<clone>`; a project with no compose stack: nothing to publish); the closing board gives the copy's addresses, what to test (one item per acceptance criterion) and the two ways out. `/pilot` decides who runs the detailed check of the copy (`rules/quality.md` "Verification mode").
- `up` exits 3 when the Docker network check fails (`rules/security.md`): nothing was published, or the copy it just started collided and was destroyed. Show box C exactly as printed and ask 1 or 2. 1, fix: `python3 -I scripts/docker-network.py fix`; when it stops because Docker must restart, say that its running containers stop, ask, and on yes run it with `--yes`; exit 3: show the message it prints (the command for a terminal outside Claude Code) and wait until the person says it ran; then `up` again. 2, run without Docker: `bash scripts/aiwp-cmds.sh playground <work>/<clone>`. The board's `Copy:` never claims a copy that was not published.
- A base that publishes to production (a pipeline of the repo deploys from it, or its docs say so): the gate asks the human before phase 2.

Closing a wave, in this order:

1. Checkpoint of the work: commit in each clone what the session changed ("Commits"). The clone pushes it; `bash scripts/aiwp-cmds.sh status` shows `not-pushed=0`. A push that fails goes to the board; never force it.
2. Warnings board, only when the wave gathered warnings (`rules/security.md` "Warnings"; none is the normal result: no board, the closing board says `Warnings: none` and names the small fixes in `Done`): the board below, numbered, the last thing of the reply. Then stop, with no closing board, until the human has decided every warning; the board stays until then, with or without a person watching (the human runs `/merge` afterwards in any case). An answer that misses a warning or is unclear: the board again with only those. The answers:
   - `fix`: done now, in the clone; the tests of what changed run again; committed and pushed as in step 1.
   - `request`: a `ready` request in `custom/requests/to-do/`, adjustment size of `templates/request.md`, with the warning as its source, recorded in the index (`index add request <name> ready=true ...`, `rules/index.md`); committed in step 4.
   - `accept`: the risk is kept. It is an authorization: `/merge` gives it to the review and never reports it again.
3. Resume point. Work left in the plan: append to the request, after a `---`, `## Stopped — <yyyy-mm-dd>`: where the work stopped (the work folder, the clone, its branch and the sha of step 1), the decisions taken (those of the warnings board included), the pending items, and the next steps with their effort ("Steps and effort"). The request stays in `doing`, where `/request` moved it: the next `/request <name>` finds it through the index and resumes at its first step not `done`. A loose request already has its file in `doing/` (`AGENTS.md` "Where work happens"). Another one typed in the conversation, or `.work/request.md`, is first written in `custom/requests/to-do/` as `<yyyy-mm-dd>-<kebab-slug>.md` (never a name the index has: `-2`, `-3`), with a "Requested" section, recorded with `index add request <name>`, and stays there. Nothing left: nothing appended; `/merge` records the delivery ("Requests").
4. Checkpoint of `custom/`: commit by path only this session's files there (both paths of a move), then push. The step records of `/request` are never among them: each is committed and pushed at once by the script ("Requests"). Other sessions' files stay out.
5. Closing board, the last thing of the reply: it is the delivery report. Right below it, in the same code block, the footer of the execution record (right before the warnings board of step 2 when that board is last), shown with the usage log on or off (`rules/operation-end.md` "The footer", with the selection of `rules/skills/request/SKILL.md`). Its labels stay as below; the values are in the language of the conversation. Its `Warnings:` line lists the decision of each warning of step 2. Then stop: the next wave starts in a new session, from the request.

The closing board of a wave and of `/merge` and any "next request" line never offer a request in `doing` (its status in the index, `rules/index.md`) as one to run: it is in progress in another work, and they name it `<file>.md in progress: <work>` (`bash scripts/aiwp-cmds.sh status` gives the work), the words `in progress:` in English like the labels, with no `/request` command. The one exception is this wave's own request with steps left: its next step runs with `/request <file>.md`, which resumes it.

The warnings board looks like the closing board, so it stands out. Its labels stay as below; the values are in the language of the conversation, each warning in the format of `rules/security.md` "Warnings":

```text
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
⚠ WARNINGS: <n> — decide each one before the closing
W-1  <what was seen>
     Case:     <1 cannot resolve | 2 hard rule | 3 breaks a flow> — <impact>
     Why:      <why it may be a problem>
     Suggest:  <what the human can do> (recommended: fix | request | accept)
W-2  ...
➜ Answer: W-1 fix|request|accept, W-2 fix|request|accept
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

The closing board:

```text
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
WAVE CLOSED: <step>
Done:       <what changed; repo, branch and sha pushed; the small fixes made>
Verified:   <check and result; a failure the circuit breaker isolated: not verified>
Copy:       <group agent_<MMDD>-<slug>: each address with its port | none: no compose stack | not published: Docker network check (playground: each address | waits for the fix)>
Test:       <one item per acceptance criterion: what to do on the copy and what to see>
Left:       <next steps, with effort | nothing: the plan is over>
Pending:    <refused push | none>
Warnings:   <the decision of each warning of the board: W-1 accept, W-2 fix in <sha>, W-3 request <file> | none>
Request:    custom/requests/<status>/<file>.md | none
➜ Approved: /merge   Not approved: bash scripts/aiwp-cmds.sh close <work> --discard
➜ You can clear the context and start a new session[: /request <file>.md][; <file>.md in progress: <work>]

━━━ TESTS: <branch> ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
<the rest of the footer, as printed, down to its closing rule line>
```

## Requests

The requests and plans of `custom/` are indexed: what exists, its status, its project (`focus`), its order and the state of its steps are asked of the index script, never read from a folder listing, a table or a header line (`rules/index.md`). A request goes through these folders of `custom/requests/`, one per state of its work:

| Folder | State | Moved by |
| --- | --- | --- |
| `custom/requests/to-do/` | Pending: `ready` true, or false for an idea with decisions open | `/new-request`, through `/merge` of its clone; a review finding (recorded with `index add`); `bash scripts/aiwp-cmds.sh close <work> --discard` puts one back |
| `custom/requests/doing/` | In progress: its work is open in `.work/clones/<work>/`, from the open of its clone until `/merge` | `/request`, through `bash scripts/aiwp-cmds.sh open ... --request <name>`, right after the clones open; `/changelog-update` the same way, for the request it writes and runs itself |
| `custom/requests/dev/` | Integrated: on `developer`, its entry's `repos` naming each repository with the sha phase 1 judged | `/merge`, after phase 2, through `bash scripts/aiwp-cmds.sh merged <work>/<clone>` |
| `custom/requests/qa/` | In homologation: the sha of every repository of its `repos` in `qa` of that repository | `/promote qa`, right after its publication |
| `custom/requests/main/` | In production: the sha of every repository of its `repos` in `main` of that repository | `/promote main`, right after its publication and the cycle close |

- A request moves only through the index script, its file and its entry in the same operation, never by hand. It moves once, to `doing/`, when its clone opens, and never again while its waves run: a wave that stops leaves it there, and `/merge` takes it from there (or from `to-do/`, for one that never went through `doing/`) to `dev/`. Every status folder is flat (the entry's `focus` names the project, its `repos` the repositories).
- The commits of `custom/` that move a request, `chore(requests): start <name>` (`open --request`), `chore(requests): put back <name>` (`close <work> --discard`) and `chore(requests): merged <name> into <base>` (`merged`), are made by the script on a temporary git index from `HEAD` (the other changes of `custom/`, staged or not, stay as they are) and checked before `HEAD` moves (`index shape`): only the rename of that request's file, its content 100% equal (`merged`: its Execution block may be added), and in `requests/index.json` only its entry, only `status`, `path`, `since` and one new `history` entry (`merged`: and `repos`), compared field by field. Anything else refuses the commit: nothing is committed or pushed, and the move written on disk is put back. A request written by hand and not committed yet is first committed alone, its file and its entry (`chore(requests): add <name>`), after a secret scan.
- A promotion moves its requests in one commit of `custom/`, `chore(requests): promote <n> requests to qa|main`, right after its publication (one that stops before it moves nothing): every request in `dev` (`qa`, for `main`) whose sha, in every repository of the git flow of its `repos`, is now in that branch of its repository (`index reached qa|main`). It is made from `HEAD`'s own state, never from the working tree: the moves on a copy of what `HEAD` holds, the commit on a temporary git index, checked by `index shape`, `HEAD` moved only from the commit it read (another session's commit meanwhile: made again from it). Then the working tree follows those paths only: another session's change not committed in `custom/` stays, on top of the move. A promotion that stopped after its publication moves them when it runs again, once. A request with a repository not there yet stays where it is: `index show <name>` names the ones missing. `/bugfix` moves no request.
- The commits that move the index of `custom/` are a closed list, each made only by the scripts and holding only the paths of its operation: `add` (`chore(requests): add <name>`), start and put back (`open --request`, `close <work> --discard`), the step records of `/request` (`chore(requests): step <id> of <name>`, `index set <name> --step <id>`), `merged`, the promotion's `promote <n> requests to qa|main`, `drop` (the move, then its record) and `archive`. Start, put back, the step records, merged and the promotion are checked by `index shape` before `HEAD` moves; drop and archive commit only the paths the script wrote. A request or plan is never moved, and its entry never edited, by hand or by any other commit (`rules/security.md`).
- `/request` runs a request from the index: it resumes at its first step not `done`, records the start and the end of each step and each effort raise (`index set <name> --step <id> status=doing|done`, `effort=<level>`: `history` keeps each with its time), each committed in `custom/` and pushed at once by the script (`chore(requests): step <id> of <name>`, made from `HEAD` and checked by `index shape --step`: only that step's `status` and `effort` and their `history` entries), so no step record is left on disk to hold up another session's `/merge` of `custom/`; it refuses a request with `ready` not true, asks the person (`Wait (Recommended)` or `Start anyway`) before starting one whose `required` predecessor is still pending or whose `notWith` request is in `doing`, naming each, and starts it only on `Start anyway` (`open --request <name> --start-anyway`, the reasons kept in its `history` and its start commit), and runs one out of its `suggested` order with a one-line warning (`index eligible <name>`: exit 1 refuses, exit 3 asks).
- A request in `to-do` or a plan in `planning` is dropped, asking nothing, by `/request --drop` or `/draft-prompt --drop` (`bash scripts/aiwp-cmds.sh drop <name> [--reason <text>] [--by <name>]`): the file and its entry go to `custom/archive/dropped/` in a commit of the move alone, then the reason, the substitute and the references moved to it in a second commit right after; a request whose clone is open, one in `doing`, `dev`, `qa` or `main`, and a plan `promoted` are refused with the reason. `/archive` moves the requests in `main` and the plans `promoted` for more than 7 days (`--days N`) to `custom/archive/`, in one commit, only when the person asks. Nothing in `custom/archive/` is read unless the person asks. `.work/request.md` and a request typed in the conversation never go to `doing/`.
- At each merge into `developer`, `/merge` appends to the request, where it is, after a `---`, `## Execution — <yyyy-mm-dd>, merged into developer at <sha>`: what was done by step with the commits, the decisions taken while running, the deviations from the request, the status of each acceptance criterion (proven: how; pending: what is missing; failed: why), the checks, the decision of each warning (of the waves' boards and of the merge's: `W-1 accept`, `W-2 fix in <sha>`, `W-3 request <file>`), and what is left. A request with no file gets one in `to-do/`, recorded with `index add`, with a "Requested" section that sums up what the human asked; `merged` then moves it to `dev/`.
- No tag or publication line is written into a request: `index show <name>` reads, per repository of its `repos`, the oldest version tag holding its sha from git. `/promote main` reviews against every request it covers (those in `qa` whose every sha is in the candidates it promotes: `index reached main --at <repo>=<candidate>,...`), records in its "Execution" block the status of each acceptance criterion (proven: how; pending: what is missing; failed: why), and the production moves them to `main/`.
- There is no backlog: an idea is a request in `to-do` with `ready` false, in the adjustment size of `templates/request.md`. A warning becomes a `ready` request when the human answers `request` in a warnings board ("Waves"), of a wave or of `/merge`.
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
- Workspace scopes: `ai` (`AGENTS.md`, `rules/`), `agents`, `skills`, `scripts`, `docker`, `docs`, `decisions`, `projects`, or the item name under `tools/`. Custom layer scopes: `requests`, `plans`, `archive`, `migration` (the records of a fix, `chore(migration): <event> <work>`, written by the flow's scripts), `docs`, `rules`, `projects`, or the POC name under `custom/pocs/`. Project scopes: the module name; `docs`, `infra`, `deps`.

## Return points

- The work branch is on the remote at every commit: that is the return point of the work. Before a normalization, the checkpoint tags ("Authorization") are the return point of `developer` and `main`. Before rewriting a branch whose commits matter (a rebase that drops commits), an annotated local tag `backup/<yyyy-mm-dd>-<kebab-description>` in the clone. Never push it.
- The final local stack always has its checkpoint: `/docker-deploy` (`bash scripts/aiwp-cmds.sh deploy`) tags the images it replaces, and `rollback <repo>` returns to them. A task's copy needs none: it lives in its own `agent_` group and is destroyed at the merge or at `close --discard`.
- Deleting a whole project, POC or tool: `AGENTS.md` "Safety".

## Testing git

- A request that validates git, the flow or its rules does it in one temporary git repository, opened once per request: a root on `developer`, a local remote with `developer`, `qa` and `main`, and a work clone, running the flow scripts of the branch under change. It lives in the work's git-ignored folder and is removed with the work.
- Return points by git's own commands: marking a point keeps every ref of the root, the remote and the clone; going back restores them and cleans the work trees. Never a copied folder, never a new repository per test.
- Tests that build repositories exist only in the maintenance of the workspace, when it changes a flow of its own or of the product. The workspace gets the scripts that run the flow, never a script that tests itself at each call; running `/merge`, `/promote` or `/bugfix` is use, not a test of the flow (`rules/quality.md` "Tests").
