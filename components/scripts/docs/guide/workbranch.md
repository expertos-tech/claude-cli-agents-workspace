# workbranch.py

What it is and what it holds: [./workbranch/README.md](../../workbranch/README.md). Its full usage is its `--help`.

## Run it

```sh
python3 -I ./workbranch/workbranch.py --profile <file> [--session <id>] [--dry-run] <command> [<arguments>]
```

| Command | What it does |
| --- | --- |
| `open <type>/<slug> [--work <name>] [--repo <path> \| --repos <file>] [--resume] [--request <name>] [--local-start]` | A new work branch path `<works>/<work>/<repository name>`, cloned from the root (profile `repository` `root`) or from `--repo` (`given`); the work name is the slug by default, or as the profile's `work_name` says (`<yyyy-mm-dd>-<slug>` on the local date); the repository name is its folder's, or, with the profile's `bases`, its path under the first base folder holding it ("The profile"). The git flow decides the branch, with the repository's kind ("The profile", `kinds`); the profile's `branch_types` narrow it. `--resume` goes on from the branch the remote has; `--request` links the work to a request in doing. `--repos`: one work of several repositories ("A work of several repositories"). A repository with no remote of the profile's name is its own remote ("A repository with no remote"). `--local-start`: as the profile's `local_start`. A path that exists is reopened ("Reopen") |
| `open <branch> --by flow --fix <work of the fix> [--carry <sha>] [--resume]` | The path of a way down, a branch only the git flow creates ("The way down of a fix"): `<works>/<fix>-to-<lower>/<repository name>`, its record `fix=<work of the fix>`, pushed at open; `--carry` starts the merge of the fix there and leaves it for the session. With no `--by`, `open` is as above, and the git flow's `check-create --by open` refuses a way down |
| `open --release <target> --at <sha> [--work <name>] [--repo <path>] [--set <key>=<value>...]` | A release path, a checkout where a session completes a version commit, which pushes nothing ("A release path"): `<works>/<work>/<repository name>`, the work `release-<target>` by default, HEAD detached at `<sha>`, no local branch. With no `--release`, `open` is as above |
| `status [<work>] [--json]` | Each work, or the one given, each of its paths: its branch, base, commits ahead, not pushed and not committed, its owner (`owner=<session>`, the record's `session`, or `owner=none`), the line `a merge not committed: <sha12> (finish it: commit, or git merge --abort)` when a merge started there is not committed (its `MERGE_HEAD`), then the work's `request=` line (` (missing)` after it when the file is not in the data root); with no work, the requests in doing that no work records (`stale:`). A folder of the works that is no work branch path (a folder holding no repository, a repository of a work that records no work branch) prints `<path relative to the works>  not a work branch path` and status goes on; a work given that is not there prints `no work <work>`. Exit `0` but a usage error (`2`). `--json`: one JSON list, one object per path, `work`, `path`, `branch`, `base`, `ahead` (`null` when unknown), `not_pushed`, `uncommitted`, `in_base`, `session` and `request` (`null` when none), `detached` (HEAD names no branch), and `merging` (the sha of a merge not committed) only when there is one; the point `status` is not run, and the other lines (`not a work branch path`, `no work`, `stale:`) go to stderr |
| `stop-check` | A Claude Code Stop hook ("Stop check"): reads the hook's JSON on stdin and says which work branch paths hold commits not on the remote; always exit `0` |
| `run <work>[/<path name>] [--level <n>] [--class <k>] -- <command...>` | In the work's path, or, for a work of several paths, the one named (`run <work>` on it is a usage error naming them). The judge of place decides, with no list of commands: a line that stays in the work's path and reaches nothing remote runs through the execution record, its exit code passed through; the wrong place (a permanent branch, another session's branch, a path outside) is denied (`denied:`), naming where the session's branch is; the right place but a remote, or a line the judge cannot tell, is refused (`refused:`), its last line the command that runs it through the execution record, for the caller's permission system to judge |
| `push <work>` | Pushes the work branch of each path, never forced, after the checks of what may not leave (a local env file, the secret scan: a scanner that cannot run refuses the push, the commit stays in the path) |
| `leave <work or path> <sha> --not <ref>...` | The checks of what may not leave (a local env file, the secret scan) on the commits of `<sha>` not in the refs given, with no remote read: the gate's check of a range at a merge. `<work>` (a work of several paths: `<work>/<path name>`, as `run`) is judged with its record's checks and scanner, as its `push`; the absolute path of a repository with its record's when it is a work branch path (one local branch records a base), else with the profile's (every check, the profile's `scanner`), nothing written in it. The sha and each ref are resolved first; the scanner is given `<sha> --not <ref sha>...`. Exit `0` nothing found (`clean: the commits of <sha> not in <refs> (<checks>)`); `1` something found, a scan that did not run, or a sha or ref that names no commit (`<name> names no commit: the range cannot be read`), never judged clean; `2` no `--not` ref or a relative path. Read-only: `--dry-run` runs it as usual |
| `close <work>` | Removes the work when no path would lose anything (otherwise nothing is removed, each loss listed under its path; with the profile's `work_files`, any other entry of the work folder too: `<name>: not a work branch path`, listed after them, and the point `before_close` does not run), then deletes its merged branches on the remote under a lease on the tip judged merged (`git push --force-with-lease=refs/heads/<branch>:<tip> <url> :refs/heads/<branch>`); a branch that moved on the remote since: `attention: <branch> moved on the remote since it was judged merged: it stays`, the work closed, exit `1`; a deletion the remote refuses while it still holds that tip (a permission, a protected ref, the network): `attention: <branch> could not be deleted on the remote: it stays; run the close again:` followed by git's error, the work closed, exit `1`; run again, it finishes the deletions a close left. After `closed:` (or the dry run's lines), `attention: request:<name> is still in progress (<doing>)` on stderr when the request the work linked is still in doing in the index of the data root |
| `discard <work>` | Removes the work whatever it holds, printing what is lost (`lost: <reason>`, with `work_files` each entry of the work folder `close` would refuse for, `lost: <name>: not a work branch path`); its request, in doing, is put back to to do (a transition commit); the branch stays on the remote |
| `start-over <work>` | Every path checked first: its remote holds its branch at exactly the sha the path pushed last (record key `pushed`), or no longer holds it. Then each branch is deleted on its remote under a lease on that sha (`git push --force-with-lease=refs/heads/<branch>:<sha> <remote> :refs/heads/<branch>`, `deleted on the remote: <branch> (lease <sha>)`) and the work removed, whatever it holds (`lost:` lines). A remote holding another sha (a commit pushed from elsewhere) or that cannot be read: exit `1`, why, nothing deleted on any remote, nothing removed; no `pushed` recorded while the remote holds the branch: exit `1`, with the command for a person to check and delete it. Never a permanent branch or a tag. The linked request stays where it is (in doing), never put back: `started over: <work>; request:<name> stays in progress`, then `next: open <branch> [--work <work>] [--repos <file>] --request <name>`. With a data root `own`, the request file gets the line `Discarded on <yyyy-mm-dd>: started over.` after its last `## Stopped` section (at its end when it has none), in one transition commit `chore(requests): start over <name>` |
| `start <name> [--branch <type>/<slug>] [--start-anyway]` | The transition commit that moves a request from to do to doing; `--start-anyway`: the person's decision for a request held only by its order or its concurrency (the index program's `eligible` exit `3`). With a data root `own`, a request written or edited by hand is added first ("A request written by hand"). `--branch`: the branch the request will run on, checked before anything moves as `open` checks a new branch (the git flow's `check-create --by open` with the root's kind, then the profile's `branch_types`; refused: exit `1`, nothing moved); the commit body gets the line `- in progress on the branch <branch>` (before the line of `--start-anyway`), and the output ends with `request: <file> (in progress); next: <command> open <branch> --request <name>`, `<command>` the profile's `command` (`dry-run: next: ...` with `--dry-run`). Without `--branch`: no such line, no body line |
| `repair <name> --reason <text>` | The transition commit `chore(requests): repair <name>`, its body `- reason: <text>` (blanks squeezed), that moves a request in the delivered status with a step not done back to the in-progress status, through the index program's `move <name> <doing> --repair --reason <text>` (the history entry of the move keeps `"repair": true` and the reason), the shape checked with `--to <doing> --repair`. Refused, exit `1`, nothing committed: the request not in the delivered status, or every step done (the index program's `steps-left` exit `0`), read on the remote's copy of the data root, and every other check of a transition commit; no reason, or a blank one: exit `2`. Then `repaired: request:<name> <delivered> -> <doing>` and `next <unit> of request:<name>: <id> (<status>)`, the first step `steps-left` names, in the profile's statuses, `<unit>` the profile's `steps` word (`step` when the profile has no `steps`). The index configuration needs `steps` and a `repair` rule for requests |
| `merged <work>[/<path name>] [--request <name>] [--sha <sha>]` | Records the merge of the work's request, or of `--request` (a request in to do, in progress or delivered that the work does not link), at the commit the merge judged, `--sha` (default `HEAD` of the path): a commit in its own branch (data root `in` `work`), run by the path's own copy of the index program when the profile's `index_py` lies in the root, or a transition commit in the data root's repository (`own`), after the commit of its file edited by hand ("A request written by hand"), its body `- <repository> at <sha12>, the commit the merge judges`. With `own`, a `--sha` must already be in `<remote>/<base>` of the path or of its source, or in the source's local `<base>`. Refused, exit `1`, `...; nothing was changed`: a `--sha` the base does not hold (`<base> does not hold <sha12> yet: ...`), a branch whose flow type the profile's `merge_refused` names (`<branch> is a fix of a permanent branch (the flow's type <type>)`, `a way down`, `a release path`), a request run in several steps (more than one, the test of `step start`) with a step not done (`request:<name> has a <unit> not done: its next <unit> is <id> (<status>)`, by the index program's `steps-left`, `<unit>` the profile's `steps` word, `step` when the profile has no `steps`); a request of one step or none is recorded as before the step commands, its step not checked; a work with no path is refused as every command (`<folder> holds 0 work branch paths`) |
| `step start <work> [--request <name>]` | The next step of a request with several steps ("Steps") |
| `step done <work> [--request <name>] [--at <path name>=<sha>,...]` | The step in doing recorded done, with the sha of each path ("Steps") |
| `step range <work>[/<path name>] [--request <name>] [--json]` | The commits the review of the step covers ("Steps") |
| `index [--work <work>] <arguments...>` | Runs the index program on the data root (with `--work`, the one inside that work's path), its output and exit code passed through. Its `status` (the first word after the index's global options) is also given, after the call's own words: `--works <json>` when the call gives no `--works`, a JSON list, in work name order, of one object per work that links a request, `{"work": <work>, "request": "request:<name>", "clones": [<each path of the work holding a .git>]}`, passed through the program `session_names` when the profile names one (External programs); and `--language <value>` when the call gives no `--language`, the profile has `language` and its settings file holds a non-empty `language`. Every other index command gets its arguments unchanged |
| `drop [request:\|plan:]<name> [--reason <text>] [--substitute <name> \| --by <name>]` | The transition commit that moves a request in to do, or a plan in the `planning` status (`plan:<name>`; a profile with no `planning`: exit `2`), to the `dropped` status, through the index program's `drop` (`--reason`, `--by`): its title `chore(requests): drop <name>` (`chore(plans): drop <name>` for a plan), its body `- reason: <text>` and `- substitute: <name>`, each only when given (an empty or blank reason is none); the history entry of the move keeps them as `reason` and `by`, the shape checked with `--to <dropped> --set reason --set by`. With a substitute, the index program moves every other item's `after` and `notWith` naming the dropped item to the substitute in the same commit, its body one more line `- moved: <kind>:<name> <after\|notWith> <dropped> -> <substitute>` per reference moved, the shape checked with `--references <substitute>` too; with none, the references stay. `--by` is another name of `--substitute` (both: exit `2`). A request a work records (its `.request`): exit `1`, naming the work, nothing committed. The index configuration needs a `drop` rule for the kind |
| `archive [--plans \| --requests] [--days <n>]` | The transition commit that moves to the archive every request in a final status of the profile (the last of `released`, the delivered status when it names none, and `dropped`) and every plan in `promoted` or `dropped`, through the index program's `archive` (the archive status and its file come from the index configuration's `archive` rule); `--plans`, `--requests`: those only; `--days <n>`: only the items older than `<n>` days in their status. Its title `chore(archive): archive <n> requests and <m> plans`, its body one line `- <kind>:<name> <from> -> <to>` per item and `- <collection>/README.md written` for the README it writes in a collection of the archive that has none. The same checks as every transition commit, its shape checked with `--to <kind>=<status>` and `--new-file`; an item the index would archive from a status that is no final status of the profile: exit `1`, nothing moved. Nothing to archive: `nothing to archive`, exit `0`, no commit. `--dry-run` reads the data root as this repository holds it and says what it would commit |
| `release <status> --at <repository>=<sha>[,...] [--stage <path>] [--check <commit>]` | The moves of the requests a publication reached, to `<status>`, one of the profile's `released` statuses (another: exit `2`): the requests in the status before it (the delivered status, or the released one before) whose recorded commits (`repos`) every repository named holds, from the index program's `reached <status> --at ... --left --json` (a repository: the data root's own repository by its name, another by its path); each other request of that status prints `request:<name> stays: <why>`. A data root `own`: one transition commit `chore(requests): promote <n> requests to <status>`, its body one line `- request:<name> <from> -> <status>` each, with the checks of every transition commit and its shape `<items> --to <status>`, pushed when the data root has a remote (a release a stopped run left unpushed is pushed first, as the others are); then `promoted: request:<name> <from> -> <status>` each. A data root `work`: `--stage <path>` is required (else exit `2`), the top of a checkout of the work repository (a release path, where a version commit is made): the moves are written in its data root with the index program and only their files (before and after) and the `index.json` of their collections are staged (`git add`), nothing else written or committed, `staged: request:<name> <from> -> <status>` each; a data root there with changes not committed: refused, exit `1`, nothing staged; `--stage` with a data root `own`: exit `2`. Nothing reached: exit `3`, `nothing reached: no request moves to <status>`, nothing committed or staged. `--check <commit>` moves nothing: the requests reached are read on the commit's one parent (`reached --in <parent>`), and the commit must change in the data root exactly their moves to `<status>` (the index program's `shape <commit> <items> --to <status> --root-only`, files outside the data root not judged; none reached: the data root unchanged); else exit `1` with its problems; it reads the `--stage` path when given, else the data root's repository. `--dry-run` says what it would commit or stage |
| `record <work> [<key>[=<value>]...]` | Prints the record of the work's branch (with no key, `branch=` then every key holding a value; with keys named, `<key>=<value>` for each, empty when unset), or sets a key (`<key>=<value>`, `recorded:`; `<key>=` removes it, `removed:`). Only the keys of "The record" and the profile's `record_keys`; another key is a usage error, and nothing is written |
| `language <work>` | Carries the `language` setting of the profile's settings file into each path of the work, only into a file git ignores there |
| `hook <name> <path> [<arguments>...]` | What the git hooks `open` installs run; never by hand |

| Option | What it does |
| --- | --- |
| `--profile <file>` | The layout and the programs ("The profile"); required |
| `--session <id>` | The session that runs it; none is a terminal. The judge of place checks it against the session a work records, and the transition commits it makes end with `[#automatic-agent-commit]` |
| `--dry-run` | Runs every check it can and prints what it would do: no file, commit, push or ref changed (no fetch either: what the paths know of the remote) |
| `--help` | The usage, the commands, the exit codes and examples |

## How a request is given

Every command that takes a request (`start`, `repair`, `open --request`, `merged --request`, `drop`, and the
substitute of `drop`) takes it as `<name>`, `<name>.md`, `request:<name>` or `request:<name>.md`: the same request,
the same commit. `drop` also takes a plan, `plan:<name>` (or `plan:<name>.md`). `start` and `open --request` also take
the path of the request's file, absolute or relative to the current folder, in the to do or the doing folder of the
data root, where the index configuration (the profile's `index_config`: the request kind's `files` over its `file`)
places it, else `<requests>/<status>/<name>.md`. Its name is the file's, less `.md`.

- A path in the folder of a status other than the one the index holds the request in: exit `1`,
  `request:<name> is <status> (<path>), not in <folder>/; nothing was created`, `<path>` where the index holds it and
  `<folder>` the folder given, both from the folder above the data root (`data/requests/to-do`).
- Anything else, exit `2`: another kind (`plan:` outside `drop`), a name that is no file name, a name holding `.md`
  before another suffix (`request:x.md.txt`, `x.md.txt`), a path outside those two folders.

## The profile

A JSON file: the only difference between two callers. Every relative path in it is relative to `root`, and `root` is
relative to the folder of the profile file.

| Field | What it is |
| --- | --- |
| `root` | The main root: the repository the works are cloned from when `repository` is `root`; the execution record is kept under it (default `.`) |
| `works` | The folder of the works |
| `repository` | `root`: the root itself is cloned; `given`: `open --repo <path>` names the repository |
| `remote` | The name of the remote, always given |
| `kind` | The kind of the repository, as the git flow takes it (`--kind`) |
| `bases` | Optional: the base folders, a list in order (`["projects", "."]`). The work branch path of a repository is named by its path relative to the first base folder that holds it, each `/` written `--` (`projects/acme/billing-api`: `acme--billing-api`); the root itself, by the root's folder name. A repository under no base folder is refused (`refused: <repository> is under no base folder of the profile (<bases>)`), and so is a path of the work that records another repository (its `source`) than the one its name gives (`refused: <name> is the path of <recorded repository>, not of <repository>`); nothing is created. Absent: the name of the repository's folder, as before |
| `kinds` | Optional, with `bases`: an object from a base folder of `bases` to a kind (`{"infra": "infrastructure"}`); a repository under that base folder (the first holding it) is given that kind by the git flow, any other the profile's `kind` |
| `branch_types` | Optional: the work types accepted, on top of the git flow's answer; absent, the flow's answer alone |
| `merge_refused` | Optional: an object from a work type of the git flow to what that branch is, `fix` (a fix of a permanent branch), `down` (a way down) or `release` (a release path, a checkout where a version commit is made): `merged` refuses a path on such a branch. Absent, `merged` refuses no type |
| `programs` | `git_flow` (required), `guard_bash`, `run_record`, `index_py`, `index_driver_lib`, `session_names`: their paths (External programs) |
| `scanner` | The secret scan, an argv; its first word, when it holds a slash, is a path |
| `data_root` | Optional: `in` `work` (a folder `path` of the root, which is the repository cloned) or `own` (in its own `repository`, `path` `.` for the repository itself), its `branch`, its `remote` (`own`: null for one with no remote, whose transition commits are made and not pushed) |
| `requests` | The collection and statuses of the requests: `requests`, `to_do`, `doing`, `delivered`, `released` (a list), `dropped`, `planning`, `promoted`; the first four required |
| `index_config` | The configuration of the index program (its kinds, statuses and layout), a path: given as `--config <file>` before each of its commands, the `index` command's included; `./index/index.py` needs it to add, move and judge a start, and a `drop` rule for each kind `drop` moves (one without it refuses the drop, exit `1`, nothing committed) |
| `index_args` | Other global options of the index program, given after `--config` before each of its commands |
| `env_files` | `true`: `open` copies the local env files of the repository into the path |
| `language` | `{"from": <settings file>, "to": <its place in a path>}`: carried at `open` and by `language`; the value of `from` is given to the index's `status` (`--language`) |
| `home` | The folder a word starting with `~` names, for the judge of place and the command-line parser it is given; absent, such a word cannot be told (refused), never the `HOME` of the environment |
| `locks` | Whether the hooks hold the flow locks of a session: `true` (default), `false`, `{"env": "<name>"}`, held when that variable is set and not empty in the hook's process, or `{"env": "<name>", "program": [argv]}`, held when that variable is set and not empty, otherwise asked to the program (its first word, when it holds a slash, a path relative to `root`), run from `root` with no arguments added, stdin closed and its stdout dropped: exit `1` means surely no session and releases them; any other exit, or a program that cannot run, holds them |
| `local_start` | `true`: when the remote cannot be fetched, `open` starts from the local base, only for a start the git flow gives as the base's tip (`tip`); a start it gives as a version (any other word, `tag`) is refused, `could not fetch <base> from <remote>: a <type>/ branch starts from the last version of <base> of the remote; nothing was created`, exit `1` |
| `record_keys` | Optional: more key names the caller keeps in the record of a work branch, beside its own ("The record"); `record` prints and sets them |
| `legacy_record` | Optional: `{"section": "<prefix>", "keys": {"<old key>": "<new key>"}, "default_base": "<base>"}`, a record kept under other keys, adopted ("The record"); a new key is one of the record's, of `record_keys`, or `branch` (the name of the branch); `default_base` optional |
| `work_files` | Optional: a list of globs (`fnmatch`, case-sensitive) of the files that may sit beside the paths in a work folder (`[".request", "attempts.json", "agent-*.compose.yaml", "gate-*.md", ".gate-*"]`). Present, every other entry of the folder (not a path of the work, not its `.request`) is a loss `close` refuses for and `discard` prints. Absent, `close` judges only the paths and removes the folder with whatever else it holds, as before |
| `points` | Optional: the programs run at fixed points of a command, `after_open`, `before_close` and `status`, each an argv ("Points"); absent, nothing runs |
| `command` | Optional: how the `next:` line of `start --branch` names the program the caller runs (its own command, such as `bash tools/work.sh`); default `workbranch.py` |
| `test_points` | Optional, for tests only (absent in a real profile): a shell command line run at each moment of a transition commit, `after_checks`, `after_operation`, `before_commit`, `before_push` and `at_push` ("Test points"); absent, nothing runs and nothing prints |
| `work_name` | Optional: `{"pattern": "<regex>", "default": "date-slug" \| "slug"}`. Every command taking a `<work>` (the work part of `<work>/<path name>` too, `--repos`, `index --work`, `step` and a `leave` target that is no absolute path included) refuses a name the pattern does not match (`error: <work> must match <pattern>: <given>`, exit 2), on top of the file-name check of every work name; `open` with no `--work` names the work `<yyyy-mm-dd>-<slug>` on the local date (`date-slug`) or the slug (`slug`, the default when absent). The names `open` builds are checked too: the work `<fix>-to-<lower>` of a way down (and its `--fix`) and the `release-<target>` of a release path, refused before anything is written when the pattern does not take them. A work named before keeps working when it matches; `status` with no work lists every work, whatever its name. Under `date-slug`, the next open `start-over` prints always names the work (`--work`). Absent: any work name and the slug, as before |
| `caller` | Optional, any JSON value, never read: the fields of the program that calls `workbranch`, so one profile file serves both |
| `steps` | Optional: `{"statuses": ["<to do>", "<doing>", "<done>"], "unit": "<word>", "merge": "<command>", "stepless": ["<branch type>"...]}`: the statuses of a step (as the index configuration's `steps`), the word of a step in the messages (`wave`, `stage`), the command that merges a work, and the branch types the git flow gives that run with no steps (a promotion, a fix; optional). The `step` commands need it; absent, `merged` and `open` behave as before ("Steps") |

Any other field is refused (`not a field of a profile`, exit `2`).

Example:

```json
{
  "root": "..",
  "works": ".work/clones",
  "repository": "root",
  "remote": "origin",
  "kind": "maintenance",
  "branch_types": ["feat", "fix", "docs", "chore", "refactor", "test"],
  "programs": {"git_flow": "bin/git-flow.py", "index_py": "bin/index.py"},
  "scanner": ["bin/scan-secrets.sh"],
  "data_root": {"in": "work", "path": "maintainers", "branch": "developer"},
  "requests": {"requests": "requests", "to_do": "to-do", "doing": "doing", "delivered": "dev",
               "released": ["qa", "main"], "dropped": "dropped"},
  "index_config": "bin/index-config.json"
}
```

## The record

The record of a work branch is `branch.<name>.<key>` of its path's own `.git/config`. Its own keys: `base`, `pushed`,
`session`, `leave`, `scanner`, `kind`, `source` and `start` (the start the git flow gave at `open`, on a new path and
on a resume alike); the profile's `record_keys` add the caller's own keys in the same section. A release path has no
branch: its record is the section `release.<key>`, with `flow` beside those keys ("A release path"). `open --by flow` writes
one caller key there, `fix`, the work of the fix a way down belongs to ("The way down of a fix"), whether
`record_keys` name it or not; `record` prints and sets it only when they do.

With `legacy_record`, a path whose local branches record no `base` but whose configuration holds
`<prefix>.<old key>` values is adopted by the first command that reads its record (`status`, `push`, `close`, `run`,
the hooks...): each value written under `branch.<branch>.<new key>` (the branch named by the old key mapped to
`branch`, else the path's one local branch), the old keys left as they are, a record with no base taking
`default_base`. It says, on stderr, `adopted: <path>: <prefix>.* -> branch.<branch>.*`; a value the new section
already holds is kept, and the difference said: `adopted: <path>: kept branch.<branch>.<key>=<value>, not
<prefix>.<old key>=<value>`. With `--dry-run` nothing is written: `dry-run: would adopt: ...`, and the values are
read from memory.

Example: `"legacy_record": {"section": "acme", "keys": {"branch": "branch", "base": "base", "session": "session",
"start": "start", "pushed": "pushed"}, "default_base": "developer"}`.

## A repository with no remote

A repository with no remote of the profile's name is opened, alone or among `--repos`, with the repository itself as
its remote: the remote of its path is the repository's physical path, and `open` prints one line, `attention: <repo>
has no remote; the branch is pushed to <repo> itself, not off the machine`. The branch is pushed into the repository,
`status` and `close` judge it on the repository's local branches (a local merge into its base lets it close), and
`close` and `start-over` delete it there under the same lease as on any remote. A repository with the remote is
opened as before.

## Reopen

`open <type>/<slug>` on a path that exists and records that branch reopens it, and changes nothing else: the hooks and
the index merge driver installed again, the session recorded (`--session`; none: the record's session removed, as a
new `open` does), the language carried, the request (`--request`) checked and recorded again, then the point
`after_open` run ("Points"), with no `--resume`; it prints
`path: <path relative to the profile's root> (already open)`, exits `0` and pushes nothing (`--resume` and
`--local-start` change nothing there). A record kept under the profile's `legacy_record` is adopted first ("The
record").

- With no `--work`, the work is the one holding a path on that branch, among all the works (none: the slug, as
  before); several works holding it: exit `2`, naming them.
- A path open on another branch, or recording another source: exit `1`,
  `refused: <path> is open already on <branch>, not <given>: use another <work>` (for the source:
  `... on <branch> from <source>, not <repository>: use another <work>`); with `bases`, another source keeps its
  refusal of "The profile". A path that is no work branch path (no repository, no `base` recorded): exit `1`, as
  before.
- `--repos`: each path that exists is reopened the same way, after the checks of every repository (the branch being
  on the remote is then no refusal); the others are opened, and only those are pushed; `after_open` gets every path
  of the file, in its order.

## The way down of a fix

A way down brings a fix of a permanent branch down into the branch below it. Its branch is one only the git flow
creates (`fix-<upper>-<sha12>/<slug>` in the product's flow); `open` opens its path when the caller names it so:

```sh
python3 -I ./workbranch/workbranch.py --profile flow.json open fix-qa-0123456789ab/rate --by flow --fix rate \
  --carry 0123456789ab
```

- The branch: the git flow's `check-create --by flow` accepts it and `check-create --by open` refuses it; with the
  profile's `merge_refused`, a type it names is a way down only when it names it `down`. Any other branch: exit `2`,
  `only the way down of a fix opens with --by flow: <branch>: <why>`, nothing created. The profile's `branch_types`
  are not applied: the type is the git flow's.
- The path: `<works>/<fix>-to-<lower>/<repository name>`, `<fix>` the work of the fix (`--fix`, a work name), `<lower>`
  the base the git flow's `start` gives the branch (the branch the way down goes into), the repository name as `open`
  names it. In everything else it is a work branch path as any other: cloned from the root (or `--repo`), its hooks,
  the index merge driver, the record (base `<lower>`, the session, and `fix=<work of the fix>`), pushed at open
  (`pushed: <branch>`), then `fix: <work>`; `status`, `run`, `push`, `close` and `discard` treat it as any path.
- `--carry <sha>`: a commit of the repository (none: exit `1`, nothing created). After the push, `git merge --no-ff
  --no-commit <sha>` is started in the path: `carry: <sha12> merged, not committed: the session finishes the merge in
  <path>`, then one line `conflict: <file>` per file in conflict, sorted; exit `0`, the merge left for the session to
  resolve and commit (its hooks push it). A merge that cannot start: exit `1`, the path stays open with no merge.
- `--resume`: the branch already on the remote is gone on from there (`resumed: <branch> from <remote> (<sha12>)`);
  without it, a branch on the remote is refused (`... is on <remote> already`), as `open` refuses one.
- A path that exists on the branch is reopened as "Reopen" says, `fix` recorded again; `--carry` is not started there
  (`attention: --carry <sha12> is not started: <path> was open already`, on stderr).
- `--fix` or `--carry` with no `--by flow`, `--by` with another value, `--by flow` with no `--fix`, or with `--work`,
  `--repos` or `--request`: exit `2`.
- `--dry-run`: `dry-run: would open <branch> at <path>, ..., the way down of <fix> into <lower>`, `dry-run: would
  record fix=<fix>`, and with `--carry` `dry-run: would start the merge of <sha12> ...`; nothing created.

## A release path

A release path is a checkout of a commit to publish (the tip of the branch below the one the publication moves),
where a session completes a version commit. It has no branch, and it pushes nothing: its publication does.

```sh
python3 -I ./workbranch/workbranch.py --profile flow.json open --release qa --at 0123456789ab \
  --set tags=v1.2.0-rc.1 --set candidate=1
```

- `open --release <target> --at <sha>`: `<target>` a permanent branch of the git flow (its `type` says `permanent`;
  else exit `2`). The path `<works>/<work>/<repository name>`, the work `--work <name>` or `release-<target>`, cloned
  from the root (or `--repo`) as `open` clones, the remote fetched (none: exit `1`, nothing created); `<sha>` must name
  a commit some branch of the remote holds (`--at <sha> is no commit of <repository>`, `<sha12> is on no branch of
  <remote>: a release path starts from a commit the remote holds`: exit `1`, nothing created). HEAD is detached at it
  and every local branch deleted. The hooks, the index merge driver, the env files and the language as `open`. It
  prints `opened: a release path for <target> at <path>`, `head: <sha> (detached, no branch; it pushes nothing: its
  publication does)`, then `recorded: <key>=<value>` for each `--set`. Nothing is pushed.
- The work exists already (any folder of that name): exit `1`, `refused: <work> is open already: publish it or
  discard it`. There is no reopen of a release path.
- The record: the section `release.<key>` of the path's own `.git/config` (it has no branch): `base=<target>`,
  `flow=<target>`, `kind=release`, `session`, `source`, `start=<sha>`, `leave`, `scanner`, and each `--set
  <key>=<value>`, a key the profile's `record_keys` name (the tags, the candidate number), once each, with a value;
  another key, a repeated one or no value: exit `2`. A path whose release section records a base and whose local
  branches record none is a release path, a branch made there later included.
- Usage errors, exit `2`, nothing created: no `--at`; a branch with `--release`; `--by`, `--fix`, `--carry`, `--repos`,
  `--request`, `--resume` or `--local-start` with `--release`; `--at` or `--set` with no `--release`.
- Its hooks: `pre-commit` allows a commit on the detached HEAD, and, holding the locks of a session, refuses one on a
  branch made there (`a commit in this release path goes on its detached HEAD, never on <ref>`); `post-commit`,
  `post-merge` and `post-rewrite` push nothing; `pre-push`, holding the locks, refuses every push: `a release path
  pushes nothing: its publication does` (without them, a terminal's push is judged as a path with no record: never a
  force, what leaves). The `push` command refuses it with the same line.
- `status`: one line, `<path>  flow=<target> tag=<tags> head=<sha> uncommitted=<n> in-<base>=yes|no`, after a fetch
  (`, as of the last fetch` when it could not fetch); `<tags>` the record key `tags`, else `tag`, else `none`.
  `--json`: its object has `branch` `null`, `detached` `true`, and `release` `true`, `flow`, `head` and `tags`.
- `close`: one check, after a fetch: HEAD in `<remote>/<base>` (the publication moved `<base>` to it), else the loss
  `<name>: its version commit is not in <remote>/<base>`, `<name>` the path's folder name; nothing is deleted on the
  remote (no lease delete: it has no branch), and the commits not on the remote, files not committed and stashes are
  not judged. `discard` removes it as any path, `lost:` the same loss.
- What does not apply to it: `start-over` refuses it (`<path> is a release path: it has no branch to delete; discard
  it`), `merged` refuses it (`a release path (a checkout where a version commit is made)`, whatever the profile's
  `merge_refused`), the `step` commands refuse it, `stop-check` never names it (its version commit is not to be
  pushed). `run` judges it as any path, named `a release path (HEAD detached)`. `release --stage <path>` stages the
  request moves there as in any checkout.
- The points get `--release <target>` (`after_open`) and `HEAD` as its branch in their `<path> <branch>` pairs.
- `--dry-run`: `dry-run: would open a release path at <path>, ...` and `dry-run: would record flow=<target>
  kind=release <key>=<value>...`; nothing created.

## A work of several repositories

`open <type>/<slug> --repos <file>` opens one work with one path per repository. `<file>` is a JSON list of repository
paths, absolute or relative to `root`, at least one and none twice (`["projects/acme/billing-api",
"projects/globex/billing-api"]`); `--repos` and `--repo` together are a usage error (exit `2`), and a profile whose
`repository` is `root` takes no `--repos`.

1. Every repository is checked before anything is created: the git flow accepts the branch for its kind
   (`check-create`, then `branch_types`); the profile's remote can be read (`git ls-remote`; a repository with no
   remote of that name is its own remote, "A repository with no remote"); its path name
   is free in the work and not the name of another repository of the file; the base the git flow gives (`start`) is
   on that remote, and the branch is not, unless `--resume`; the request, when given, may be linked. Any failure:
   exit `1`, one line `refused: <repository>: <reason>` per failure (`refused: request:<name>: <reason>` for the
   request), then `nothing was created`; the works folder, the request link and every record stay as they were.
2. Each repository is opened in the order of the file, one `opened:` block per path. No branch is pushed until every
   path exists; then each is pushed (`<path>: pushed: <branch>`). A failure while opening removes what the call
   created (`removed: <path>` for each), pushes nothing, exit `1`.

The other commands act on each path of the work, in name order, each line of a path naming it: `status` (one block per
path, the request once), `push` (exit `1` when any path refused, the others pushed), `close` (nothing removed while any
path would lose something), `discard`, `start-over` and `language`. `run` and `merged` take `<work>/<path name>`; for
a work of one path, `<work>` alone works as before.

## A request written by hand

With a data root `own` (in a repository of its own), `start <name>` and `merged` first look at the request's file and
its index entry as the data root holds them on disk. When either is new or changed and not committed (or the file is
one git ignores), they are committed alone first, in one transition commit `chore(requests): add <name>` of those two
paths, checked by the index program's `shape` (`--add` for an item the branch has not; else `--edited`, with `--set`
for each field of the entry changed), pushed when the data root has a remote; then the transition goes on as usual.

Any transition commit that carries a file the caller edited is scanned for secrets before it is committed: each file
it carries, as it is on disk, by the profile's `scanner` (External programs), given the data root's repository and
the range of a commit of that file alone on the branch, which no ref names. Refused, exit `1`, nothing committed and
the files left as they were:

- a secret found: the scanner's lines, then `<file> holds a secret (the scan above); nothing changed`;
- a scan that cannot run (no scanner, a scanner that cannot start or exits other than `0` or `1`): `the secret scan
  of <file> did not run (<why>)`;
- a file git ignores: `<file> is ignored by git: a transition commit never carries it; nothing changed`;
- a file whose bytes changed between the scan and the commit: `<file> changed between the secret scan and the
  commit; nothing changed`, the commit undone.

With a data root `in` `work`, nothing changes: a request not committed is refused as before. `--dry-run` names the
files it would scan and the commits it would make.

## What a transition commit needs clean

Every transition commit (`start`, `discard`'s put back, `drop`, `repair`, `archive`, `release`, `merged`, a start over, an add,
a step record and a reset of steps on a data root of its own) judges the files not committed by the data root's layout:

- data root `in` `work` (a folder of the work repository): nothing may be uncommitted in the whole repository, or it
  is refused, exit `1`, `<n> file(s) not committed in the repository (git status): commit or remove them first`;
- data root `own` (a repository of its own): only the index files (`<collection>/index.json`) and the files of the
  items the transition moves or edits (where the index places them before and after the move, and the README an
  archive writes) must be committed; one of those with changes not committed refuses it, exit `1`, naming it, the
  person's version kept. Any other file not committed stays as it is, never staged or committed, and is named once the
  commit is made, one line each on stdout: `left uncommitted: <path>`.

A commit that carries a file the caller edited (a request file written by hand) is checked by the index program's
`shape` with `--edited`, added when the transition's own shape has neither `--edited` nor `--add`. Once the commit
passes it, the line the shape prints, `shape: ok <sha> (<items>)`, is printed on stdout, before the transition's own
line.

## A transition commit left unpushed

A transition commit made on a data root with a remote sits on `<remote>/<branch>` and is pushed at once. A run that
stopped between the two (its push failed, or it was killed) leaves it on `<branch>`, ahead of the remote. The next
transition (`start`, `discard`'s put back, `drop`, `repair`, `archive`, `release`, `merged`, a start over, an add, a step record) looks, right after its fetch, at
the commits of `<branch>` ahead of `<remote>/<branch>`:

- each one, oldest first, one parent each, is judged by its title and by the index program's `shape` of the
  transition that title names, with the options that transition uses: `chore(requests): start <name>` (`--to` doing,
  whatever its body: the `--branch` and `--start-anyway` lines alike),
  `put back <name>` (`--to` to do), `drop <name>` and `chore(plans): drop <name>` (`--to` the dropped status, `--set reason --set by`, with or without them; with a body line `- substitute: <name>`, `--references <name>` too), `start over <name>` (`--edited`),
  `add <name>` (`--add` for an item its parent has not, else `--edited` with `--set` for each field changed),
  `repair <name>` (`--to` doing, `--repair`),
  `merged <name> into <base>` (`--to` the delivered status unless it was there, `--set repos`),
  `step <id> of <name>` and `reset steps of <name>` (`--set steps`),
  `promote <n> requests to <status>` (the requests its body lists, as many as the title counts, all to that status,
  `--to <status>`),
  `chore(archive): archive <n> requests and <m> plans` (the items its body lists, as many of each kind as the title
  counts, `--to <kind>=<status>` of each and `--new-file` for each README its body names);
- each one whose shape lets it carry content the shape does not pin is then scanned for secrets on its own,
  `<sha> --not <its parent>`, by the profile's `scanner`, the one the transition's own scan uses: a shape with
  `--add`, `--edited` or `--new-file` (a file written or edited by hand: an add, a start over, an archive's README),
  `--set` or `--repair` (a free text of the index: a drop's reason and substitute, a repair's reason, a merge's
  `repos`, a step record) or `--root-only` (paths outside the data root, not judged). A secret found, or a scan that
  cannot run (no `scanner` included), refuses, exit `1`, nothing pushed, one line naming that commit,
  `<sha> <title>: <the scan's problem>`, with what the scanner printed. So is the commit of a pure move (`start`,
  `put back`, `promote`, an archive with no README: `--to` alone) whose move carries free text its shape lets through,
  read by the index program's `show` of each item at the commit and at its parent: a field of the history entry the
  move appended besides `from` and `to` (the `accepted` of a start by the person's decision, any text), or the new
  status of an item no `--to` names; its line names that text, `<sha> <title>: free text in its move (<kind>:<name>
  history accepted): <the scan's problem>`. A pure move with none is not scanned and needs no `scanner`;
- every one a transition commit alone: each is pushed by its sha, a plain fast-forward, never forced, one line
  `pushed: <title> <sha>` each on stdout; then the transition goes on as usual, on them;
- any other commit ahead (another title, a commit its shape refuses, a merge): refused as before, exit `1`, nothing
  pushed, with `<branch> has <n> commit(s) not on <remote>/<branch>` and one line naming each such commit,
  `<sha> <title>: not a transition commit` or `<sha> <title>: not that transition commit alone: <the shape's
  problems>`.

Nothing ahead of the remote: nothing changes. A data root with no remote makes its commits unpushed by design and
pushes none. `--dry-run` reads no remote and pushes nothing, as before.

## Points

The profile's `points` name programs run at fixed points of a command: an object with the optional keys `after_open`,
`before_close` and `status`, each an argv whose first word, when it holds a slash, is a path relative to `root`
(`{"after_open": ["bin/after-open.sh"], "status": ["bin/status.sh", "--short"]}`). Each is run once per work, from the
work's folder, stdin closed, its stderr passed through, with the options of its point, then the work, then each path
of the work and its branch, in pairs:

```text
<argv> [--resume] [--request <name>] <work> <path> <branch> [<path> <branch>...]
```

| Point | When | Its output and exit |
| --- | --- | --- |
| `after_open` | After every path of the open is opened and recorded (new, resumed or reopened; the pushes of `--repos`, the request link and the language carried included), right before `open` prints its last line on stdout (its output, then that line, whatever the line is: `path: <path> (already open)` for a reopen with no request or language to carry, `request: <file>` when it links one; also with `--dry-run`). Given `--resume` when the open resumed (a reopen never does) and `--request <name>` when it links a request | Its stdout printed as it is; a non-zero exit prints `attention: after_open: exit <n>` on stderr and the open stands (exit `0`) |
| `before_close` | After the checks of `close`, `discard` or `start-over` pass (a close refused for what it would lose runs nothing; discard after its request is put back; start-over after the deletions on the remote), before the folder is removed | Its stdout printed as it is; a non-zero exit prints `attention: before_close: exit <n> (above); the folder goes anyway`, and the command goes on |
| `status` | In `status`, after the lines of each work (its paths and its `request=` line); not with `--json`, whose stdout is the JSON alone | Its stdout printed once, under the work; a non-zero exit prints `attention: status: <work>: exit <n>` |

A program that cannot start is an attention line, `attention: <point>: it could not run: <reason>`, handled as a
non-zero exit. With `--dry-run` nothing runs: `dry-run: would run <point> <argv>`, the argv in full. A profile with no
`points` runs nothing, as before. A wrong `points` is a usage error (exit `2`).

## Test points

The profile's `test_points` let a test act at fixed moments of every transition commit (a start, a put back, a drop,
an archive, an add, a start over, a repair, a merged, a step record, a reset of steps, a release of requests), for
example to move the remote's branch as another session would. An object with the optional keys below, each a
shell command line (`{"before_push": "bin/move-developer.sh"}`), run by `sh -c` from the repository holding the data
root, stdin closed, its stdout and stderr dropped and its exit code ignored: the transition goes on as it would, and
its own checks after the moment judge what the command changed.

| Moment | When |
| --- | --- |
| `after_checks` | The checks of the transition passed; the move is not written yet |
| `after_operation` | The move is written (and its files scanned when it carries an edited one); not staged yet |
| `before_commit` | Right before the commit |
| `before_push` | Right before the push (after the last check of the branch); a data root with no remote pushes nothing and runs neither push moment |
| `at_push` | While the push runs: `git push` started, the command run, then the push's result read. The command and the push run at the same time, so whether a change it makes lands before the push reads the remote is not fixed |

Each moment runs once per attempt: when the remote moved during the push, the commit is undone and made again once
on the moved remote, and the moments run again then. So a
`before_push` that moves the remote's branch every time ends in the refusal of a remote that moves for real, exit
`1`, `<remote>/<branch> moved again during the push: rolled back; nothing was pushed; run it again`, the commit
undone and nothing of the move left; one that moves it only once gets the transition made again and pushed on top.
The commits a stopped run left, pushed first, run no moment. An unknown moment or a value that is not a non-empty
string is a usage error (exit `2`). A profile with no `test_points` runs nothing and prints nothing, as before.

## Stop check

`stop-check` is the command of a Claude Code Stop hook. It reads the JSON the hook gets on stdin and uses
`stop_hook_active` and `session_id` (none given: `--session`). With `stop_hook_active` true it prints nothing, so a
blocked stop is never blocked again. Otherwise it looks at every work branch path, with no fetch (what the path knows
of the remote, which every push updates), for commits of HEAD or of a local branch no tracking ref of the remote has (a
detached HEAD counts), each said as `<path> (<branch> | a detached HEAD): <n> commit(s) not on <remote>; push them:
push <work>`:

| Paths with such commits | What it prints, one JSON object on stdout |
| --- | --- |
| The session's own (the record's `session`) | `{"decision": "block", "reason": "<the paths and what to do>"}`: the stop is blocked until they are pushed or the reason why they stay is said |
| With no owner (no `session` recorded) | `{"systemMessage": "<the paths>"}`, shown to the person; the stop goes on |
| Both | One object with the three keys |
| None, or only another session's | Nothing |

It exits `0` whatever happens (stdin that is not JSON, a profile that cannot be read, a usage error), the error said on
stderr only, since a Stop hook's exit `2` would block the stop. In the settings of Claude Code:
`{"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "python3 -I <scripts>/workbranch/workbranch.py --profile <file> stop-check"}]}]}}`.

## Steps

A request item may hold `steps`, an ordered list of objects, each with an `id`, a `status` (the profile's `steps`
statuses) and, once started or done, `base` and `sha` (lists of `{"name": <path name>, "sha": <commit>}`). The step
commands act on the request the work links, or on `--request <name>` (the work linking another: refused); every path
of the work takes part. The words of their messages (`<unit>`, `<merge>`) are the profile's.

- `step start`: refused (exit `1`, nothing changed) for a request of one step or none (`request:<name> runs as one
  <unit>, with no step start`), every step done, a path of a stepless branch type, a path with changes not committed
  or commits not on the remote (after a fetch): one `refused: <path>: <reason>` line each. A step in doing already:
  `already: request:<name> <id> started (its base is recorded)`, exit `0`. Otherwise, for each path, the base is
  fetched and merged with `--no-ff` when it has something new (`merged: <path>: <remote>/<base> into <branch> (<sha>)`,
  then the branch pushed), or `up to date: <path>: <base> has nothing new`. A conflict in any path: `conflict: <path>:
  <files>` per path, then the hint to resolve, commit and run `step start` again, exit `3`, nothing recorded (the
  merge stays in the path to resolve). Then the step record: the next step not done gets `status=<doing>` and
  `base=[{"name", "sha"}...]` (the `HEAD` of each path), committed with the title `chore(requests): step <id> of
  <name>` and one `- <field>=<value>` body line per field.
- `step done`: the step in doing gets `status=<done>` and `sha=[...]`: each path's `HEAD`, or the sha `--at` gives for
  it, which must be a commit of that path's branch (exit `1` otherwise). Refused with no step started, every step
  done, or one step or none; a `--at` pair with no sha or an unknown path name: exit `2`. Then `next: step start
  <work> (<id>)`, or `next: <merge>` after the last step.
- `step range`: for each path (or the one named), from the last reviewed point (the sha of the step done last, else
  the merge base of `HEAD` with `<remote>/<base>`) to `HEAD`: `from: <sha> (<why>) to <head>`, then one line per
  commit, oldest first: `review: <sha> <title>`, `resolution: <sha> <title>` (a merge with a change of its own) or
  `skip: <sha> <title> (<why>)` (a merge with nothing of its own, or a step record: a commit that changes only the
  request's index and file), then `summary: <n> to review, <n> resolutions, <n> skipped`. Several paths: each line
  starts with `<path name>: `. `--json`: `{"from", "why", "head", "commits": [{"sha", "title", "as", "why"}]}`; for
  several paths `{"paths": [{"name", "from", "why", "head", "commits"}...]}`.
- The step record sits where the data root is: data root `in` `work`, a commit of the work's own branch, checked by
  the index program's `shape <commit> request:<name> --set steps` first, then pushed; `own`, a transition commit of its
  repository (pushed when it has a remote).
- With a data root `own`, `open --request` puts back the steps done whose sha a path of the new branch lacks (the
  index program's `steps-reset --keep <the others>`), in one transition commit `chore(requests): reset steps of
  <name>`, one `- <id>: not in the new branch (...)` body line per step.

## What it prints

Each line of what happened on stdout (`opened:`, `pushed:`, `closed:`, `discarded:`, the transition commit's title and
sha with its `shape: ok` line and its `left uncommitted:` lines, `clean:` of `leave`); attention lines and refusals on stderr. `run` passes the command's own output through.

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Done (`run`: the command's own exit code; `index`: the index program's; `status` and `stop-check`: always, but a usage error of `status`) |
| `1` | Refused: a failed check, the wrong place, what may not leave, something a close would lose, a branch a start over or a close may not delete |
| `2` | A usage or profile error |
| `3` | `step start`: a conflict to resolve in a path; `release`: no request reached, nothing moved |

## Examples

```sh
python3 -I ./workbranch/workbranch.py --profile flow.json start invoice-total
python3 -I ./workbranch/workbranch.py --profile flow.json open feat/invoice-total --request invoice-total
python3 -I ./workbranch/workbranch.py --profile flow.json --session s-1 run invoice-total -- npm test
python3 -I ./workbranch/workbranch.py --profile flow.json --dry-run close invoice-total
python3 -I ./workbranch/workbranch.py --profile flow.json open feat/invoice-total --repos repos.json
python3 -I ./workbranch/workbranch.py --profile flow.json run invoice-total/acme--billing-api -- npm test
python3 -I ./workbranch/workbranch.py --profile flow.json status --json
python3 -I ./workbranch/workbranch.py --profile flow.json leave invoice-total HEAD --not origin/developer
python3 -I ./workbranch/workbranch.py --profile flow.json merged invoice-total --request tax-rounding --sha 4f2a9c1
echo '{"session_id": "s-1", "stop_hook_active": false}' | python3 -I ./workbranch/workbranch.py --profile flow.json stop-check
python3 -I ./workbranch/workbranch.py --profile flow.json step start invoice-total
python3 -I ./workbranch/workbranch.py --profile flow.json step done invoice-total --at billing-api=3f2a9c1
python3 -I ./workbranch/workbranch.py --profile flow.json step range invoice-total --json
python3 -I ./workbranch/workbranch.py --profile flow.json release qa --at billing-api=3f2a9c1 --stage ./release/billing-api
```

## External programs

Each is given by its path in the profile; the docstring of the module named holds its full contract.

| Program | Contract | Module |
| --- | --- | --- |
| `git_flow` | A Python file: `type`, `check-create` (`--by open`, and `--by flow` for a way down), `start`, `check-commit`, `check-push`; exit `0` yes, `1` refused (`refused: <reason>` on stderr), `2` usage; the product's `./flow/flow.py` answers it through a launcher `bind` writes ([./docs/guide/flow.md](flow.md)) | `common.py` |
| `guard_bash` | A Python file loaded as a module: `walk(line, cwd, shared=...)` (`shared` holding `home`), `word_stays(word, folder, place, home)`, `resolve_folder(folder, target, variables, home)` and the helpers and constants `place.py` lists; the product's `./shell-line/shell-line.py` answers it ([./docs/guide/shell-line.md](shell-line.md)) | `place.py` |
| `run_record` | A Python file: `init --root --clone --base` and `run --root --clone [--script] [--level] [--class] -- <command>`; the product's `./run-record/run-record.py` answers it ([./docs/guide/run-record.md](run-record.md)) | `run.py` |
| `index_py` | A Python file run with `--root <data root>`, then `--config <index_config>` and `index_args`: `show`, `shape` (with `--to <kind>=<status>` and `--new-file <path>` for an archive, `--repair` for a repair), `move` (with `--repair --reason <text>` for a repair), `drop <kind>:<name> [--reason <text>] [--by <substitute>]` (it needs the configuration's `drop` rule for the kind; its `moved:` lines, `moved: <kind>:<name> <after\|notWith> <dropped> -> <substitute>` for each reference moved), `steps-left` (`<id> <status>` of each step not done, exit `1` when any, `0` when none), `set`, `set <spec> --step <id> <field>=<value>...` and `steps-reset <spec> [--keep <id>...]` (the `step` commands; the configuration's `steps` statuses), `eligible` (exit `3`: held only by the person's decision, its line `ask: request:<name>: <reasons>`), `archive` (with `--dry-run` before it; its lines `moved: <kind>:<name> <from> -> <to> (<path>)`, or `would be moved: ...`), `reached <status> --at <repository>=<rev>[,...] --left --json [--in <commit>]` (`{"items": [...], "left": [{"item", "why"}]}`) and `shape ... --root-only` (`release`); the product's `./index/index.py` answers it ([./docs/guide/index.md](index.md)) | `transition.py`, `requests.py`, `steps.py` |
| `index_driver_lib` | A bash library: `index_driver_configure`, `index_driver_require`, `index_check_changed`; the product's `./index/index-driver.sh` answers it | `life.py`, `run.py` |
| `session_names` | Optional: a program given the works JSON of `index status` on its stdin, run from `root` (a `.py` file with the interpreter running the entry, any other by its path); its stdout, when it exits `0` and is JSON, is the `--works` given to the index. One that cannot start, exits non-zero or prints no JSON: `attention: session_names: ...` on stderr, the plain JSON is given. With `--dry-run` it is not run (`dry-run: would pass the works through ...`) | `workbranch.py` |
| `scanner` | An argv run with the path and a range: exit `0` nothing found, `1` a secret found, anything else (or no scanner) not run, so nothing leaves; also the scan of a range `leave` is given, and the scan of a file a transition commit carries ("A request written by hand") | `leave.py`, `transition.py` |
| `git`, `bash` | On the `PATH` | `common.py` |

The Python programs run with the interpreter running the entry.

## Its tests

```sh
bash ./workbranch/tests/test-workbranch.sh [--real] [--only <name>]
bash ./workbranch/tests/test-real-components.sh [--only <name>]   # the same as --real
```

The scenarios run with the stand-ins of `./workbranch/tests/standins/`; with `--real`, with the product's own
components in their place: the flow through a launcher `bind` writes for `./workbranch/tests/fixtures/flow-table.json`,
`./shell-line/shell-line.py`, `./run-record/run-record.py`, and `./index/index.py` with `./index/index-driver.sh`. Both
give the index the configuration `./workbranch/tests/fixtures/index-config.json`. `./change-control/` names
`test-real-components.sh` when a component it names changes.

Everything it writes stays in `./tmp/` of the product (the folder above `./workbranch/`): the copy of the package, the
launcher, the repositories, and the temporary folders of the tests through `TMPDIR`; it removes its folder there when
it ends. git stops at the folder holding that folder (`GIT_CEILING_DIRECTORIES`), so a test's git never reaches the
product's repository; stopped by a signal, the runner ends its tests before it removes its folder
([./docs/testing.md](../testing.md)). The whole run takes about seven minutes; `--only <name>` runs the tests whose
name holds `<name>`.
