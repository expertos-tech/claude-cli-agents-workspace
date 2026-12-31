# workbranch.py

What it is and what it holds: [./workbranch/README.md](../../workbranch/README.md). Its full usage is its `--help`.

## Run it

```sh
python3 -I ./workbranch/workbranch.py --profile <file> [--session <id>] [--dry-run] <command> [<arguments>]
```

| Command | What it does |
| --- | --- |
| `open <type>/<slug> [--work <name>] [--repo <path> \| --repos <file>] [--resume] [--request <name> [--start-anyway \| --new <draft>]] [--local-start]` | A new work branch path `<works>/<work>/<repository name>`, cloned from the root (profile `repository` `root`) or from `--repo` (`given`); the work name is the slug by default, or as the profile's `work_name` says (`<yyyy-mm-dd>-<slug>` on the local date); the repository name is its folder's, or, with the profile's `bases`, its path under the first base folder holding it ("The profile"). The git flow decides the branch, with the repository's kind ("The profile", `kinds`); the profile's `branch_types` narrow it. `--resume` goes on from the branch the remote has; `--request` links the work to a request in doing, after its start when it is in to do ("The moves of the index": with a data root `in` `work` the first commit of the new branch, its checks made before anything is created, `--start-anyway` the person's decision for one held only by its order or its concurrency, `--new <draft>` the birth of a new request in progress; with `own`, a transition made in a temporary clone of its remote once the paths are open, its checks, the in-progress view among them, and the secret scan of a draft made before any path opens), and, with a data root `own`, sends what waits there ("A transition commit left unpushed"). `--repos`: one work of several repositories ("A work of several repositories"). A repository with no remote of the profile's name is its own remote ("A repository with no remote"). `--local-start`: as the profile's `local_start`. A base the remote does not have: `refused: <remote> has no <base>, the base of <branch>: create <base> there first, or choose a branch of another type; nothing was created` ("The refs of a new path"). What the git flow says on stderr beside its answer is printed, `attention: <line>`. A path that exists is reopened ("Reopen") |
| `open <branch> --by flow --fix <work of the fix> [--carry <sha>] [--resume]` | The path of a way down, a branch only the git flow creates ("The way down of a fix"): `<works>/<fix>-to-<lower>/<repository name>`, its record `fix=<work of the fix>`, pushed at open; `--carry` starts the merge of the fix there and leaves it for the session. With no `--by`, `open` is as above, and the git flow's `check-create --by open` refuses a way down |
| `open --release <target> --at <sha> [--work <name>] [--repo <path>] [--set <key>=<value>...]` | A release path, a checkout where a session completes a version commit, which pushes nothing ("A release path"): `<works>/<work>/<repository name>`, the work `release-<target>` by default, HEAD detached at `<sha>`, no local branch. With no `--release`, `open` is as above |
| `status [<work>] [--json]` | Each work, or the one given, each of its paths: its branch, base, commits ahead, not pushed and not committed, its owner (`owner=<session>`, the record's `session`, or `owner=none`), the line `a merge not committed: <sha12> (finish it: commit, or git merge --abort)` when a merge started there is not committed (its `MERGE_HEAD`), the line `held: <sha12>` when its record holds a held commit (`held`), then the work's `request=` line (`(missing)` after it when the file is neither in the root's data root nor, with `in` `work`, in the one of the work's path that holds it); with no work, the requests in doing that no work records (`stale:`). A folder of the works that is no work branch path (a folder holding no repository, a repository of a work that records no work branch) prints `<path relative to the works>  not a work branch path` and status goes on; a work given that is not there prints `no work <work>`. A path whose record lost its base prints `base=?, ahead ?, not pushed <n>, uncommitted <n>, in its base: ?` ("The record"). Exit `0` but a usage error (`2`). `--json`: one JSON list, one object per path, `work`, `path`, `branch`, `base`, `ahead` (`null` when unknown), `not_pushed`, `uncommitted`, `in_base` (`null`, as `base`, when the base is unknown), `session` and `request` (`null` when none), `detached` (HEAD names no branch), and `merging` (the sha of a merge not committed) and `held` (the held commit) only when there is one; the point `status` is not run, and the other lines (`not a work branch path`, `no work`, `stale:`) go to stderr |
| `stop-check` | A Claude Code Stop hook ("Stop check"): reads the hook's JSON on stdin and says which work branch paths hold commits not on the remote; always exit `0` |
| `run <work>[/<path name>] [--level <n>\|production] [--class <k>] -- <command...>` | In the work's path, or, for a work of several paths, the one named (`run <work>` on it is a usage error naming them). The judge of place decides, with no list of commands: a line that stays in the work's path and reaches nothing remote runs through the execution record, its exit code passed through (a command that cannot be started: `error: cannot run <command>: <why>; nothing was run`, exit `127` not found, `126` not executable); the wrong place (a permanent branch, another session's branch, a path outside) is denied (`denied:`), naming where the session's branch is; the right place but a remote, or a line the judge cannot tell, is refused (`refused:`), its last line the command that runs it through the execution record, for the caller's permission system to judge (a test of a flow: its step ends with `barred`, and the flow asks the person). A line of docker is judged by what it reaches ("Containers"). `/dev/null` is no place, as an operand or a redirection; a `git config` that only reads the repository's own configuration (`--get`, `--get-all`, `--get-regexp`, `--list`, `get`, `list`) runs, one that writes, or names another scope or file (`--global`, `--system`, `-f`), does not. A command that deletes or moves the `.git` of the path is refused, `<command> deletes or moves the .git of <path>, with its hooks`: `rm -rf .`, and a `find` with `-delete`, or with `-exec`, `-execdir`, `-ok` or `-okdir` of `rm`, `mv`, `unlink` or `rmdir` (of any other command but one known to only read, as `grep`, `cat`, `ls` or `wc`: `find runs a command that may change the .git of <path>, with its hooks`; a shell, `sudo` and `sed` are such), that starts at the path, at a folder holding it (no starting point: the current folder) or at its `.git`, when that action may reach the `.git`. The line is tried on every file the `.git` holds then, from left to right as `find` tries it, so a test after the action keeps it off nothing (what the action does to the file `{}` stands for is judged, not to another place its command names), and a name the `.git` has too is refused (`-name hooks`, `-name config`, `-name '*.*'`). `-name`, `-path`, `-wholename` (their `-i` forms too) and `-type` are read; any other test (`-regex`, `-inum`, `-mtime`, `-size`, `-prune`, `-maxdepth`...) keeps it off nothing. `-type f -not -path '*/.git/*'` before the action leaves out what the `.git` folder holds. `find . -name '*.pyc' -delete` and `find build -delete` run. The same holds, `<command> changes the modes or the owner of the .git of <path>, with its hooks`, for a recursive `chmod`, `chown` or `chgrp` of the path (`chmod -R 644 .`) and a `find` that runs one there: git runs no hook that is not executable. `chmod -R u+w src` and `chmod 755 .` run. `--level`: a whole number of 1 or more, or the word `production`, given to the execution record as it is; anything else is a usage error (exit `2`), nothing run. A `git merge` that brings an index the index check refuses: exit `1`, the check's own lines first, then which index failed, the merge standing. With `in` `work`, a `git merge` that stops is completed when it was given a message and stops only on the files of indexed items, each line `resolved: ...`, exit `0`; else its reason on stderr and git's exit; with no message, one attention line ("The moves of the index") |
| `push <work>[/<path name>]` | Pushes the work branch of each path, or, with `/<path name>`, of that path alone, never forced, after the checks of what may not leave (a local env file, the secret scan, once per push ("One secret scan per push"): a scanner that cannot run refuses the push, the commit stays in the path). A refused push names the branch and the command that sends it: `NOT pushed: <branch> stays only in this path; run: <command> push <work>/<path name>` (`<command>`: the profile's `command`), or a line ending in `; NOT pushed: <branch>; run: ...` when the remote holds commits the path lacks; the hooks that push after a commit, and the first push of `open`, print the same. With `HEAD` elsewhere: `HEAD is not on <branch>: nothing pushed; HEAD is on <other>: what is committed there stays only in this path` (`HEAD is detached: ...` for a detached one; the commits inside a rebase say nothing). A remote that cannot be read: `the remote <remote> cannot be read: nothing pushed`, the same `NOT pushed:` line, with git's own command to push it later too, `git -C <path> push <remote> HEAD:refs/heads/<branch>`. A path name the work does not hold: `refused: no path <name> in the work <work> (<its paths>): nothing pushed`, exit `1` |
| `leave <work or path> <sha> --not <ref>...` | The checks of what may not leave (a local env file, the secret scan) on the commits of `<sha>` not in the refs given, with no remote read: the gate's check of a range at a merge. `<work>` (a work of several paths: `<work>/<path name>`, as `run`) is judged with its record's checks and scanner, as its `push`; the absolute path of a repository with its record's when it is a work branch path (one local branch records a base), else with the profile's (every check, the profile's `scanner`), nothing written in it. The sha and each ref are resolved first; the scanner is given `<sha> --not <ref sha>...`. Exit `0` nothing found (`clean: the commits of <sha> not in <refs> (<checks>)`); `1` something found, a scan that did not run, or a sha or ref that names no commit (`<name> names no commit: the range cannot be read`), never judged clean; `2` no `--not` ref or a relative path. Read-only: `--dry-run` runs it as usual |
| `close <work>` | Removes the work when no path would lose anything (otherwise nothing is removed, each loss listed under its path; with the profile's `work_files`, any other entry of the work folder too: `<name>: not a work branch path`, listed after them, and the point `before_close` does not run), then deletes its merged branches on the remote under a lease on the tip judged merged (`git push --force-with-lease=refs/heads/<branch>:<tip> <url> :refs/heads/<branch>`), and with each one its tracking ref `refs/remotes/<remote>/<branch>` in the repository the path was cloned from, when that repository has it and its `<remote>` is the same URL (it could not be deleted: `attention: <remote>/<branch> could not be deleted in <repo>: it stays; run the close again:` followed by git's error, on stderr, exit `1`); a branch that stays on the remote keeps its tracking ref; a branch that moved on the remote since: `attention: <branch> moved on the remote since it was judged merged: it stays`, the work closed, exit `1`; a deletion the remote refuses while it still holds that tip (a permission, a protected ref, the network): `attention: <branch> could not be deleted on the remote: it stays; run the close again:` followed by git's error, the work closed, exit `1`; run again, it finishes the deletions a close left. After `closed:` (or the dry run's lines), `attention: request:<name> is still in progress (<doing>): merged records its merge; until then status lists it as stale` on stderr when the request the work linked is still in doing in the index of the data root. A path of several local branches where none records a base is refused ("The record"). A work folder with no work branch path: "A work folder with no path". A branch the base took through another commit (a squash merge), its commit recorded by `held`: while the branch is still at the commit `held` recorded (`held-tip`) and the held commit is in `<remote>/<base>`, the branch counts as in its base and its commits up to there as on the remote (its remote branch may be gone since the merge); a branch that moved since, or a held commit the base does not hold: `held` is ignored, the usual checks. The other losses are judged as always, and a remote branch still there is deleted under the lease on its tip |
| `held <work>[/<path name>] <sha>` | Records in the record of the path (a work of several paths: the one named) the commit of its base that holds its branch's change through another commit, as a squash merge does (`held=<sha>`), and the commit the branch is at now (`held-tip=<sha>`), then `held: <path> <sha12>`; `close` reads them. `<sha>` is read as the path knows it, with no fetch: one that names no commit of the repository is a usage error, exit `2`, nothing recorded; a release path is refused, exit `1`. `--dry-run`: `dry-run: would record held: <path> <sha12> (<branch> at <sha12>)`, nothing written |
| `discard <work>` | Removes the work whatever it holds, printing what is lost (`lost: <reason>`, with `work_files` each entry of the work folder `close` would refuse for, `lost: <name>: not a work branch path`); its request, in doing, is put back to to do ("The moves of the index": with a data root `in` `work` a commit of the work's branch, pushed before the folder goes, then `request: <file> (<to do> again, in <branch>; its base gets it with that branch)`; with `own`, a transition commit, then `request: <file> (<to do> again)`); the branch stays on the remote. Whether the request can go back is judged before anything is deleted: its file still in the doing folder while the index does not say doing, a file of its name in the to do folder already, or a put back that is refused (another session moved it on the remote): exit `1`, naming the file and the index status, `<work> was not deleted`, the path, its branch and its `.request` there; `--dry-run` refuses the same. Its file no longer in the doing folder: left as it is, one line (`attention: request:<name> is in <status> in the index, and <file> is not there: left as it is`), and the work goes. A work folder with no work branch path: "A work folder with no path" |
| `start-over <work>` | Every path checked first: its remote holds its branch at exactly the sha the path pushed last (record key `pushed`), or no longer holds it. Then each branch is deleted on its remote under a lease on that sha (`git push --force-with-lease=refs/heads/<branch>:<sha> <remote> :refs/heads/<branch>`, `deleted on the remote: <branch> (lease <sha>)`) and the work removed, whatever it holds (`lost:` lines). A remote holding another sha (a commit pushed from elsewhere) or that cannot be read: exit `1`, why, nothing deleted on any remote, nothing removed; no `pushed` recorded while the remote holds the branch: exit `1`, with the command for a person to check and delete it. A linked request whose line could not be committed in a data root of its own (it is on no branch or not in its index, or an `index.json` or the file of the request has changes not committed): exit `1`, why, nothing deleted. Never a permanent branch or a tag. The linked request stays where it is (in doing), never put back: `started over: <work>; request:<name> stays in progress`, then `next: open <branch> [--work <work>] [--repos <file>] --request <name>`. With a data root `own`, a request file whose last `## Stopped` section has no line `Discarded on <yyyy-mm-dd>: started over.` after it gets that line there, in one transition commit `chore(requests): start over <name>` (with a remote, made in a temporary clone of it, "The moves of the index"); any other: no line, no commit |
| `start <name> [--branch <type>/<slug>] [--start-anyway]` | A data root `own` only (one `in` `work`: exit `2`, naming `open <type>/<slug> --request <name> [--start-anyway]`, "The moves of the index"): the transition commit that moves a request from to do to doing; `--start-anyway`: the person's decision for a request held only by its order or its concurrency (the index program's `eligible` exit `3`). With a data root `own`, a request written by hand is added first, and an edit of its file is committed alone first, before the move ("A request written by hand"). `README` is no request: exit `2`. `--branch`: the branch the request will run on, checked before anything moves as `open` checks a new branch (the git flow's `check-create --by open` with the root's kind, then the profile's `branch_types`; refused: exit `1`, nothing moved); the commit body gets the line `- in progress on the branch <branch>` (before the line of `--start-anyway`); without `--branch`, no body line. The output ends with `request: <file> (in progress); next: <command> open <branch> --request <name>`, `<command>` the profile's `command`, `<branch>` `<type>/<slug>` with no `--branch` (`dry-run: next: ...` with `--dry-run`) |
| `repair <name> --reason <text> [--work <work>]` | With a data root `in` `work`, a commit of the work given, else of `fix/repair-<name>` opened for it ("The moves of the index"). The transition commit `chore(requests): repair <name>`, its body `- reason: <text>` (blanks squeezed), that moves a request in the delivered status with a step not done back to the in-progress status, through the index program's `move <name> <doing> --repair --reason <text>` (the history entry of the move keeps `"repair": true` and the reason), the shape checked with `--to <doing> --repair`. Refused, exit `1`, nothing committed: the request not in the delivered status, or every step done (the index program's `steps-left` exit `0`), read on the remote's copy of the data root, and every other check of a transition commit; no reason, or a blank one: exit `2`. Then `repaired: request:<name> <delivered> -> <doing>` and `next <unit> of request:<name>: <id> (<status>)`, the first step `steps-left` names, in the profile's statuses, `<unit>` the profile's `steps` word (`step` when the profile has no `steps`), and `request: <file> (in progress again); next: <command> open <type>/<slug> --request <name>, a new work branch`. The index configuration needs `steps` and a `repair` rule for requests |
| `merged <work>[/<path name>] [--request <name>] [--sha <sha>]` | Records the merge of the work's request, or of `--request` (a request in to do, in progress or delivered that the work does not link), at the commit the merge judged, `--sha` (default `HEAD` of the path): a commit in its own branch (data root `in` `work`; no `<work>`: exit `2`; `<remote>` fetched first; a request `<remote>/<base>` holds delivered or after, or archived, with no merged commit there naming this work: `delivered by the other work`, nothing committed, "The moves of the index"), run by the path's own copy of the index program when the profile's `index_py` lies in the root, or a transition commit in the data root's repository (`own`), with its file edited by hand, or after the commit of a request written by hand ("A request written by hand"), its body `- <repository> at <sha12>, the commit the merge judges` and `- work: <works folder>/<work>`; with `own`, its branch holding the request delivered with no merged commit naming this work: `delivered by the other work`, nothing committed, and a request in to do whose file was edited by hand committed alone first, `chore(requests): add <name>`. With `own`, a `--sha` must already be in `<remote>/<base>` of the path or of its source, or in the source's local `<base>`. Refused, exit `1`, `...; nothing was changed`: a `--sha` the base does not hold (`the work <work> (<path>): <base> does not hold <sha12> yet: ...`), a path whose record lost its base, a branch whose flow type the profile's `merge_refused` names (`<branch> is a fix of a permanent branch (the flow's type <type>)`, `a way down`, `a release path`), a request run in several steps (more than one, the test of `step start`) with a step not done (`request:<name> has a <unit> not done: its next <unit> is <id> (<status>)`, by the index program's `steps-left`, `<unit>` the profile's `steps` word, `step` when the profile has no `steps`); a request of one step or none is recorded as before the step commands, its step not checked; a work with no path is refused as every command (`<folder> holds 0 work branch paths`). A work that links no request, and no `--request`: exit `2`, `the work <work> records no request: give it with --request <name>`, said after what refuses the path itself (a release path, a type of `merge_refused`, no base). With `in` `work`, a path with no index: `<path> has no index of <requests>/ (<requests>/index.json): nothing to move`, and a request its index does not have: `request:<name> in <path>: <why>; nothing was changed`. A request whose steps the index cannot tell, with `own` one it does not have among them: `the index could not say whether request:<name> has <unit>s left: <why>; nothing was changed`; one whose file the branch of an `own` data root does not have: `<file> is not committed: commit it by path first; nothing was changed`. Recorded, it ends with `request: <file> (<delivered>; <repository> at <sha12>)` |
| `step start <work> [--request <name>]` | The next step of a request with several steps ("Steps") |
| `step done <work> [--request <name>] [--at <path name>=<sha>,...]` | The step in doing recorded done, with the sha of each path; `--at <sha>` alone in a work of one path ("Steps") |
| `step range <work>[/<path name>] [--request <name>] [--json]` | The commits the review of the step covers ("Steps") |
| `index [--work <work>] <arguments...>` | Runs the index program on the data root (with `--work`, the one inside that work's path), its output and exit code passed through. Its `status` (the first word after the index's global options) is also given, after the call's own words: `--works <json>` when the call gives no `--works`, a JSON list, in work name order, of one object per work that links a request, `{"work": <work>, "request": "request:<name>", "clones": [<each path of the work holding a .git>]}`, passed through the program `session_names` when the profile names one (External programs); and `--language <value>` when the call gives no `--language`, the profile has `language` and its settings file holds a non-empty `language`. Every other index command gets its arguments unchanged; `next`, `eligible` and `status` fetch the remote first, so the index program's in-progress view reads what it holds now. With a data root `own`, the three commands that change the steps of a request are each one transition commit ("Steps"); with `in` `work`, `move <name> <doing> --repair --reason <text>` is `repair` ("The moves of the index") |
| `drop [request:\|plan:]<name> [--reason <text>] [--substitute <name> \| --by <name>] [--work <work>]` | With a data root `in` `work`, a commit of the work given, else of `docs/drop-<name>` opened for it ("The moves of the index"). The transition commit that moves a request in to do, or a plan in the `planning` status (`plan:<name>`; a profile with no `planning`: exit `2`), to the `dropped` status, through the index program's `drop` (`--reason`, `--by`): its title `chore(requests): drop <name>` (`chore(plans): drop <name>` for a plan), its body `- reason: <text>` and `- substitute: <name>`, each only when given (an empty or blank reason is none); once it is made, what the index program printed goes to stdout as it is (the move, who references the item), with or without a substitute, and with `--dry-run` what its own `--dry-run drop` prints; the history entry of the move keeps them as `reason` and `by`, the shape checked with `--to <dropped> --set reason --set by`. With a substitute, the index program moves every other item's `after` and `notWith` naming the dropped item to the substitute in the same commit, its body one more line `- moved: <kind>:<name> <after\|notWith> <dropped> -> <substitute>` per reference moved, the shape checked with `--references <substitute>` too; with none, the references stay. A drop into another collection (the index configuration keeps the dropped items in the archive) that has no README writes one there, the text of the README `archive` writes (the profile's `archive_readme`, else the component's own), in the same commit, its body one more line `- <collection>/README.md written`, the shape checked with `--new-file` too; a README there is left alone. `--by` is another name of `--substitute` (both: exit `2`). A request a work records (its `.request`): exit `1`, naming the work, nothing committed. The index configuration needs a `drop` rule for the kind |
| `archive [--plans \| --requests] [--days <n>] [--work <work>]` | With a data root `in` `work`, a commit of the work given, else of `chore/archive-<yyyy-mm-dd>` opened for it ("The moves of the index"). The transition commit that moves to the archive every request in a final status of the profile (the last of `released`, the delivered status when it names none, and `dropped`) and every plan in `promoted` or `dropped`, through the index program's `archive` (the archive status and its file come from the index configuration's `archive` rule); `--plans`, `--requests`: those only; `--days <n>`: only the items older than `<n>` days in their status. Its title `chore(archive): archive <n> requests and <m> plans`, its body one line `- <kind>:<name> <from> -> <to>` per item and `- <collection>/README.md written` for the README it writes in a collection of the archive that has none, its text the profile's `archive_readme`, else the component's own. The same checks as every transition commit, its shape checked with `--to <kind>=<status>` and `--new-file`; an item the index would archive from a status that is no final status of the profile: exit `1`, nothing moved. Nothing to archive: `nothing to archive`, exit `0`, no commit. `--dry-run` reads the data root as this repository holds it and says what it would commit. The lines the index program printed (`moved: ...`, the counts) go to stdout as they are, after those, with `--dry-run` too |
| `release <status> --at <repository>=<sha>[,...] [--stage <path>] [--check <commit>]` | The moves of the requests a publication reached, to `<status>`, one of the profile's `released` statuses (another: exit `2`): the requests in the status before it (the delivered status, or the released one before) whose recorded commits (`repos`) every repository named holds, from the index program's `reached <status> --at ... --left --json` (a repository: the data root's own repository by its name, another by its path); each other request of that status prints `request:<name> stays: <why>`. A data root `own`: one transition commit `chore(requests): promote <n> requests to <status>`, its body one line `- request:<name> <from> -> <status>` each, with the checks of every transition commit and its shape `<items> --to <status>`, pushed when the data root has a remote (made then in a temporary clone of the remote's branch as it holds it, scanned first, "The moves of the index"; a commit the checkout holds and the remote lacks is never pushed, but for commits that change only the files of the requests it moves, taken into it first, `with the commits of the checkout of <data root>/ on the files it moves: <n> (...)`); then `promoted: request:<name> <from> -> <status>` each. That commit is built from what the branch holds, never from the working tree: the requests reached are read on the committed index (`reached --in`), moved on a copy of the data root at that commit, and the commit, made in a temporary index file (`GIT_INDEX_FILE`), holds exactly their files (before and after) and the `index.json` of their collections. A change another session left not committed in the data root never holds it up and never enters it: with a remote the checkout stays as it was ("The moves of the index"); with none, a change to an `index.json`, to any entry, that of a request it moves included, stays on disk after the commit, on top of the moves (merged by the index program's `merge-driver`), `<index file> kept its change not committed (another session's?), on top of the moves`, and a change to the file of a request it moves goes to its new place with its edit ("A data root whose repository has no remote"). A data root `work`: `--stage <path>` is required (else exit `2`), the top of a checkout of the work repository (a release path, where a version commit is made): the moves are written in its data root with the index program and only their files (before and after) and the `index.json` of their collections are staged (`git add`), nothing else written or committed, `staged: request:<name> <from> -> <status>` each; a data root there with changes not committed: refused, exit `1`, nothing staged; `--stage` with a data root `own`: exit `2`. Nothing reached: exit `3`, `nothing reached: no request moves to <status>`, nothing committed or staged. `--check <commit>` moves nothing: the requests reached are read on the commit's one parent (`reached --in <parent>`), and the commit must change in the data root exactly their moves to `<status>` (the index program's `shape <commit> <items> --to <status> --root-only`, files outside the data root not judged; none reached: the data root unchanged); else exit `1` with its problems; it reads the `--stage` path when given, else the data root's repository. `--dry-run` says what it would commit or stage |
| `record <work> [<key>[=<value>]...]` | Prints the record of the work's branch (with no key, `branch=` then every key holding a value; with keys named, `<key>=<value>` for each, empty when unset), or sets a key (`<key>=<value>`, `recorded:`; `<key>=` removes it, `removed:`). Only the keys of "The record" and the profile's `record_keys`; another key is a usage error, and nothing is written |
| `language <work>` | Carries the `language` setting of the profile's settings file into each path of the work, only into a file git ignores there |
| `hook <name> <path> [<arguments>...]` | What the git hooks `open` installs run; never by hand |

| Option | What it does |
| --- | --- |
| `--profile <file>` | The layout and the programs ("The profile"); required |
| `--session <id>` | The session that runs it; none is a terminal. The judge of place checks it against the session a work records, and, with no `agent_env` in the profile, the commits it makes on the requests (transitions, step records, `merged`) end with `[#automatic-agent-commit]` |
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
| `bases` | Optional: the base folders, a list in order (`["projects", "."]`). The work branch path of a repository is named by its path relative to the first base folder that holds it, each `/` written `--` (`projects/acme/billing-api`: `acme--billing-api`); the place it is given at counts first, so a symbolic link of a base folder names it by the link's own path there, wherever it points (`projects/billing-api`, a link to a repository elsewhere: `billing-api`); the root itself, by the root's folder name. A repository under no base folder is refused (`refused: <repository> is under no base folder of the profile (<bases>)`). A path of the work that records the repository as its `source` is its path, whatever its folder name ("Reopen"); else a path of the work that records another repository (its `source`) than the one its name gives is refused (`refused: <name> is the path of <recorded repository>, not of <repository>`); nothing is created. Absent: the name of the repository's folder, as before |
| `kinds` | Optional, with `bases`: an object from a base folder of `bases` to a kind (`{"infra": "infrastructure"}`); a repository under that base folder (the first holding it) is given that kind by the git flow, any other the profile's `kind` |
| `branch_types` | Optional: the work types accepted, on top of the git flow's answer (`check-create`), which decides first: the word before the first `/` of the branch name must be in the list, whatever the git flow's `type` prints; a name with no `/` is refused. Absent, the flow's answer alone |
| `merge_refused` | Optional: an object from a work type of the git flow to what that branch is, `fix` (a fix of a permanent branch), `down` (a way down) or `release` (a release path, a checkout where a version commit is made): `merged` refuses a path on such a branch. Absent, `merged` refuses no type |
| `programs` | `git_flow` (required), `guard_bash`, `run_record`, `index_py`, `index_driver_lib`, `session_names`: each a path or, but for `index_driver_lib`, a list, the argv it is started with ("Programs with arguments"; External programs) |
| `scanner` | The secret scan, an argv ("Programs with arguments") |
| `data_root` | Optional: `in` `work` (a folder `path` of the root, which is the repository cloned) or `own` (in its own `repository`, `path` `.` for the repository itself), its `branch` (`own`: optional; absent, the branch checked out in its repository when the command runs, a detached HEAD there refused before anything changes, exit `1`, `the data root <repository> is on a detached HEAD, and the profile names no data_root branch: ...`), its `remote` (`own`: null for one with no remote, whose transition commits are made and not pushed; a name the repository has no remote of, `git remote get-url` failing, is as null, "A data root whose repository has no remote") |
| `requests` | The collection and statuses of the requests: `requests`, `to_do`, `doing`, `delivered`, `released` (a list), `dropped`, `planning`, `promoted`; the first four required |
| `index_config` | The configuration of the index program (its kinds, statuses and layout), a path: given as `--config <file>` before each of its commands, the `index` command's included; `./index/index.py` needs it to add, move and judge a start, and a `drop` rule for each kind `drop` moves (one without it refuses the drop, exit `1`, nothing committed) |
| `index_args` | Other global options of the index program, given after `--config` before each of its commands, `{root}` and `{profile}` replaced ("Programs with arguments") |
| `env_files` | `true`: `open` copies the local env files of the repository into the path |
| `language` | `{"from": <settings file>, "to": <its place in a path>}`: carried at `open` and by `language`; the value of `from` is given to the index's `status` (`--language`) |
| `home` | The folder a word starting with `~` names, for the judge of place and the command-line parser it is given; absent, such a word cannot be told (refused), never the `HOME` of the environment |
| `locks` | Whether the hooks hold the flow locks of a session: `true` (default), `false`, `{"env": "<name>"}`, held when that variable is set and not empty in the hook's process, or `{"env": "<name>", "program": [argv]}`, held when that variable is set and not empty, otherwise asked to the program (an argv: "Programs with arguments"), run from `root` with no arguments added, stdin closed and its stdout dropped: exit `1` means surely no session and releases them; any other exit, or a program that cannot run, holds them |
| `local_start` | `true`: when the remote cannot be fetched, `open` starts from the local base, only for a type that starts from the default base of a work branch (the base the git flow gives an ordinary type, `feat`), at its tip; a type that starts from another permanent branch (a fix of `qa` or `main`), whether that branch has a version tag or not, and a start it gives as a version (any word but `tip` and `pre-adoption`, `tag`), wait for the remote and are refused, `could not fetch <base> from <remote>: a <type>/ branch starts from the last version of <base> of the remote; nothing was created`, exit `1` |
| `record_keys` | Optional: more key names the caller keeps in the record of a work branch, beside its own ("The record"); `record` prints and sets them |
| `legacy_record` | Optional: `{"section": "<prefix>", "keys": {"<old key>": "<new key>"}, "default_base": "<base>", "release": "<old key>"}`, a record kept under other keys, adopted ("The record"); a new key is one of the record's, of `record_keys`, or `branch` (the name of the branch); `release` the old key only a checkout opened to publish holds; the last two optional |
| `work_files` | Optional: a list of globs (`fnmatch`, case-sensitive) of the files that may sit beside the paths in a work folder (`[".request", "attempts.json", "agent-*.compose.yaml", "gate-*.md", ".gate-*"]`). Present, every other entry of the folder (not a path of the work, not its `.request`) is a loss `close` refuses for and `discard` prints. Absent, `close` judges only the paths and removes the folder with whatever else it holds, as before |
| `points` | Optional: the programs run at fixed points of a command, `after_open`, `before_close` and `status`, each an argv ("Points"); absent, nothing runs |
| `command` | Optional: how the `next:` line of `start --branch` names the program the caller runs (its own command, such as `bash tools/work.sh`); default `workbranch.py` |
| `test_points` | Optional, for tests only (absent in a real profile): a shell command line run at each moment of a transition commit, `after_checks`, `after_operation`, `before_commit`, `before_push` and `at_push` ("Test points"); absent, nothing runs and nothing prints |
| `agent_env` | Optional: the name of an environment variable (`"CLAUDECODE"`) that says an agent runs the command: set and not empty, every commit made on the requests (the transition commits, the step records, `merged` in a work branch) ends with the line `[#automatic-agent-commit]`, last, after a blank line, whether `--session` is given or not; unset or empty, none has it, `--session` given or not. Default (absent): a `--session` given says it, as before. Only the variable's being set is read. A value that is no text, or empty: exit `2` |
| `work_name` | Optional: `{"pattern": "<regex>", "default": "date-slug" \| "slug"}`. Every command taking a `<work>` (the work part of `<work>/<path name>` too, `--repos`, `index --work`, `step` and a `leave` target that is no absolute path included) refuses a name the pattern does not match (`error: <work> must match <pattern>: <given>`, exit 2), on top of the file-name check of every work name; `open` with no `--work` names the work `<yyyy-mm-dd>-<slug>` on the local date (`date-slug`) or the slug (`slug`, the default when absent). The names `open` builds are checked too: the work `<fix>-to-<lower>` of a way down (and its `--fix`) and the `release-<target>` of a release path, refused before anything is written when the pattern does not take them. A work named before keeps working when it matches; `status` with no work lists every work, whatever its name. Under `date-slug`, the next open `start-over` prints always names the work (`--work`). Absent: any work name and the slug, as before |
| `archive_readme` | Optional: the path of a file whose bytes, as they are, `archive` and `drop` write as the `README.md` of a collection of the archive that has none; one that is there is never touched. Absent: the component's own text. Those two commands read it first, whether they will write it or not: one that cannot be read is exit `2`, `the profile archive_readme cannot be read: <file>: <why>; nothing was changed`; no other command reads it |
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

### Programs with arguments

`git_flow`, `guard_bash`, `run_record`, `index_py` and `session_names` each take:

- a path: a Python file run as `python3 -I -B <path> <arguments>` (`session_names`: any program);
- or a list: the argv the program is started with, the component's arguments added after it.

```json
{"programs": {"git_flow": ["python3", "-I", "-B", "{root}/tools/flow.py", "--profile", "{profile}"]}}
```

In every argv of the profile (these lists, `scanner`, `points`, the `program` of `locks`, `index_args`):

- `{root}` is the profile's `root` and `{profile}` the absolute path of the profile file, anywhere in a word; an
  unknown `{name}` stays as it is;
- the first word (`index_args` has none), when it holds a slash, is a path relative to `root`; a bare name (`python3`,
  `bash`) is looked up on the `PATH`; the other words are given as they are: write `{root}/...` for a path.

What a list means for each program:

- `guard_bash` is loaded as a module, not started: its Python file is the first word, or the one after the
  interpreter, and the words after it are its `sys.argv` while it loads.
- `index_py`, for `merged` and `release --stage`, whose index program is the path's own copy: only the program's file
  (the first word, or the one after `python3`, `bash` or `sh` and its options) is taken from the path, when it lies in
  the root; the other words stay, a `{root}/...` or `{profile}` of the root included.
- `index_py`, for the merge driver of the index: the functions of `index_driver_lib` take one path, so for a list the
  component writes `merge.<name>.driver` itself, `<argv> merge-driver %O %A %B %P`, each word quoted for the shell, and
  runs `<argv> --root <data root> check` itself after a merge; `<name>` is the library's `INDEX_DRIVER`, or its
  `INDEX_DRIVER_NAME` when it sets no `INDEX_DRIVER`. `index_driver_require` is the library's, as for a path.
- `index_driver_lib` is a path only: a bash library that is sourced.

An empty list, a word that is no text (an empty one included), or a listed program that does not exist (its first
word, or its file after an interpreter): exit `2`, `error: the profile programs <field> ...`, nothing done.

## The record

The record of a work branch is `branch.<name>.<key>` of its path's own `.git/config`. Its own keys: `base`, `pushed`,
`session`, `leave`, `scanner`, `kind`, `source`, `start` (the start the git flow gave at `open`, on a new path and
on a resume alike), and `held` and `held-tip` (the commit of the base that holds the branch, and the branch's tip then,
written by `held`); the profile's `record_keys` add the caller's own keys in the same section. A release path has no
branch: its record is the section `release.<key>`, with `flow` beside those keys ("A release path"). `open --by flow` writes
one caller key there, `fix`, the work of the fix a way down belongs to ("The way down of a fix"), whether
`record_keys` name it or not; `record` prints and sets it only when they do.

The work branch of a path is the one local branch whose section holds a `base`. When none does (the key was removed), it
is the one whose section holds any other key of the record, so a second local branch hides nothing: `status` shows the
path with `?` for its base and what depends on it, and `push` pushes. `close`, `discard` and `start-over` refuse such a
path of several local branches, and `merged`, which would not know what it was merged into, any path with no base.
Sections of two branches holding keys, or none among several branches: no work branch path, as before.

With `legacy_record`, a path whose local branches record no `base` but whose configuration holds
`<prefix>.<old key>` values is adopted by the first command that reads its record (`status`, `push`, `close`, `run`,
the hooks...): each value written under `branch.<branch>.<new key>` (the branch named by the old key mapped to
`branch`, else the path's one local branch), the old keys left as they are, a record with no base taking
`default_base` and one with no scanner the profile's `scanner`, so what the path pushes is still scanned. It says, on stderr, `adopted: <path>: <prefix>.* -> branch.<branch>.*`; a value the new section
already holds is kept, and the difference said: `adopted: <path>: kept branch.<branch>.<key>=<value>, not
<prefix>.<old key>=<value>`. With `--dry-run` nothing is written: `dry-run: would adopt: ...`, and the values are
read from memory. Until the path is opened again its hooks are those of the old command, which write their own keys: the
sha pushed last is the one of the old key when it is ahead of the record's, or the record holds none.

A path holding `<prefix>.<release>`, the old key only a checkout opened to publish has, is a release path as long as it
holds it: it pushes nothing, no request is recorded as merged from it, and `status` and `close` read its base from the
old keys. Nothing is written there.

Example: `"legacy_record": {"section": "acme", "keys": {"branch": "branch", "base": "base", "session": "session",
"start": "start", "pushed": "pushed"}, "default_base": "developer"}`.

## The refs of a new path

`open` (a work branch, a release path) takes a local clone of the source repository, fast and with no network, then
fetches the remote. Right after it, the tags and the tracking refs of the path are the remote's, never the source's:

- the tags of the source are not copied (`git clone --no-tags`), and the `remote.<remote>.tagOpt` git keeps of that is
  removed, so a later fetch follows tags as in any clone; then every tag of the remote is fetched;
- the tracking refs copied are made the remote's by a fetch that prunes, `<remote>/HEAD` deleted first; when the
  remote cannot be fetched and `--local-start` lets the branch start, they are deleted, one git command each.

The base the git flow gives must be on the remote after that fetch. When it is not (the source still has a local or
tracking branch the remote deleted), the git flow is asked again with the remote's branches alone: another base the
remote has is taken, with `attention: <remote> has no <base>: <branch> starts from <other>, the base the git flow names
there`; else `refused: <remote> has no <base>, the base of <branch>: create <base> there first, or choose a branch of
another type; nothing was created`, exit `1`, the path removed.

No command reads refs from its stdin (`git update-ref --stdin`): a git guard placed before git on the `PATH` can read
every ref it moves or deletes. The number of git commands does not depend on how many tags the source has.

## A repository with no remote

A repository with no remote of the profile's name is opened, alone or among `--repos`, with the repository itself as
its remote: the remote of its path is the repository's physical path, and `open` prints one line, `attention: <repo>
has no remote; the branch is pushed to <repo> itself, not off the machine`. The branch is pushed into the repository,
`status` and `close` judge it on the repository's local branches (a local merge into its base lets it close), and
`close` and `start-over` delete it there under the same lease as on any remote. A repository with the remote is
opened as before.

## Reopen

`open <type>/<slug>` on a path that exists and records that branch reopens it, and changes nothing else: the hooks and
the index merge driver installed again, the profile's scanner recorded again, the session recorded (`--session`; none: the one recorded stays, so a
reopen from a terminal never takes a path from its session), the language carried, the request (`--request`) checked and
recorded again, then the point `after_open` run ("Points"), with no `--resume`; it prints `path: <path relative to the
profile's root> (already open)`, exits `0` and pushes nothing of the work (`--resume` and `--local-start` change nothing
there); with `--request`, what waits in the data root is sent, as in any open ("A push that fails"). A
record kept under the profile's `legacy_record` is adopted first ("The record").

- The path of the repository in the work is the one whose record names it as its `source`, whatever its folder name (a
  path opened as `billing-api` before the profile's `bases` named it `acme--billing-api`): it keeps that name, and no
  second path of the repository is made. With none, the path of the name `open` gives.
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
creates (`fix-<upper>-<sha12>/<slug>` in the stand-in's flow); `open` opens its path when the caller names it so:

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
- `close`, after a fetch: refused for files not committed, for a stash, and for a HEAD not in `<remote>/<base>` (the
  publication moves `<base>` to it), `<name>: its version commit is not in <remote>/<base>`, `<name>` the path's folder
  name; nothing is deleted on the remote (no lease delete: it has no branch), and the commits not on the remote are not
  judged. `discard` removes it as any path, `lost:` the same losses.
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
   remote of that name is its own remote, "A repository with no remote"), or `local_start` lets the branch start
   from the local base, judged as for one repository; its path name
   is free in the work and not the name of another repository of the file; the base the git flow gives (`start`) is
   on that remote, or, asked again on what the remote has (in a clone of its own, removed), the one it names there, and
   the branch is not, unless `--resume`; the request, when given, may be linked. Any failure: exit `1`, one line
   `refused: <repository>: <reason>` per failure (`refused: request:<name>: <reason>` for the request), then `nothing
   was created`; the works folder, the request link and every record stay as they were.
2. Each repository is opened in the order of the file, one `opened:` block per path. No branch is pushed until every
   path exists; then each is pushed (`<path>: pushed: <branch>`). A failure while opening removes what the call
   created (`removed: <path>` for each), pushes nothing, exit `1`.

The other commands act on each path of the work, in name order, each line of a path naming it: `status` (one block per
path, the request once), `push` (exit `1` when any path refused, the others pushed), `close` (nothing removed while any
path would lose something), `discard`, `start-over` and `language`. `run` and `merged` take `<work>/<path name>`; for
a work of one path, `<work>` alone works as before. `push <work>/<path name>` pushes that path alone: what the other
paths hold is not looked at.

## One secret scan per push

The scan of the commits that leave runs once for each push. Before it pushes, `push` (the command, the hooks after a
commit, the first push of `open`, the `step` commands) asks git which file it runs as the `pre-push` hook of the path
(`git rev-parse --git-path hooks/pre-push`, which follows `core.hooksPath` wherever it is set) and compares it with the
text `open` writes there for this entry and this profile:

- the same bytes, executable: git runs that hook in the push, so the hook alone scans. Its refusal reads as the one of
  `push`: the scanner's lines, then `NOT pushed: ...`;
- anything else (changed, not executable, missing, a hooks path elsewhere, the hooks of another entry, interpreter or
  profile): `push` scans before it pushes, and a hook that is there scans too.

The hook always scans: no option, variable or file tells it that a scan was done, and a hook that cannot start fails the
push. The other checks (the env files, the branch, a force) run in `push` and in the hook, as each has them.

## The moves of the index

A move of the index of requests and plans (a start, the birth of a request in progress, a put back, a drop, an
archive, a repair, a merge recorded, a step record, the steps set, a start over, the moves of a release) is never a
commit on the base branch of a checkout a person or another session works in. Where it goes is the data root's layout:

- a data root kept in the work repository (`in` `work`): every move is a commit of a work branch path, checked by the
  index program's `shape` (that move and nothing else) before `HEAD` moves, committed by path (`git commit --only`, any
  other file not committed staying as it is), and pushed by the path's hooks after its secret scan. The root and its
  base branch never move: `start` is a usage error there (exit `2`, naming `open <type>/<slug> --request <name>`).
  - `open <type>/<slug> --request <name> [--start-anyway]`, the request in to do on `<remote>/<base>`: the checks of the
    start run first, on the data root as `<remote>/<base>` holds it, fetched now with `--prune` (the root's tracking
    refs alone move; a branch deleted on the remote holds nothing), before anything is created: not committed yet, not
    on the remote's base (committed only here), not ready, not eligible (`--start-anyway`: the person's decision, for
    the order and the concurrency only). They run on a copy of that data root that keeps the root's tracking refs (the
    branch being opened left out: its state is the start's), so the index program's in-progress view counts a request a
    work branch of the remote holds in doing as doing: a start another work made is refused there (the index program's
    refusal of the start, tried on that copy, which names the branch: `request:<name> is doing on the work branch
    <branch> (<remote>/<branch>): in progress there, it does not start again` with the side's), and a `notWith` in doing
    on a work branch holds the start for the person's decision. A refusal names every reason, `request:<name> was not
    started, nothing was created`, each on a line of its own. Then the path is opened, and the start, `chore(requests):
    start <name>`, its body `- in progress: <work>, branch <branch>` (and `- started by the person's decision, out of:
    <reasons>` with `--start-anyway`), is the first commit of its branch, pushed with it. The index program runs there
    on a clone that knows every branch of the remote too. Refused there, or its push failing, the path is removed and
    nothing is left on the remote, `request:<name> was not started; nothing was created`. A request in doing on
    `<remote>/<base>` already (started there before the moves went into the work branches): no start, the work is linked
    to it. A path that is open already: the start is made there, after a fetch, when its branch does not hold the
    request in doing yet; a push that fails then leaves the commit in the path, with an attention line naming the push
    to run.
  - `open ... --request <name> --new <draft>`: the birth of a request in progress, never through to do, the first
    commit of the branch, `chore(requests): add <name>`, its body naming the draft: the draft's bytes as the request's
    file, its `# <title>` line the summary. A name the remote's base has, a file of that name there, or a draft with no
    `# <title>` line: refused, nothing created. `--new` with `--start-anyway`, or with no `--request`: exit `2`. The
    draft, whatever the data root, is a file under the drafts folder, `requests/` beside the works folder (the works
    `.work/clones`: `.work/requests/`); any other path is refused before anything is created, exit `1`, `--new: the
    draft is a file under <drafts folder>/: <draft>; nothing was created`, the folder shown from the profile's root.
  - `discard <work>`: the put back, `chore(requests): put back <name>`, committed in the work's branch and pushed
    before the folder goes; the base gets it with that branch. When `<remote>/<base>` of the path, as last fetched,
    holds the request in doing (a start made there before the moves went into the work branches), one line on stdout
    after the put back: `attention: request:<name> is in <doing> on <remote>/<base> (started there before the moves
    went into the branches): <base> keeps it in <doing> until a branch holding its put back enters it by the merge`.
  - `drop`, `archive` and `repair` (and `index move <name> <doing> --repair --reason <text>`, which is that repair):
    each a commit of the work given with `--work <work>`, else of a work opened for it, `docs/drop-<name>`,
    `chore/archive-<yyyy-mm-dd>` or `fix/repair-<name>`, removed again when the move is refused or commits nothing;
    `next: take <branch> into its base through the merge (the base holds it only then)`. A file of the move with changes
    not committed in that path refuses, exit `1`, nothing committed: `the clone <path> has changes not committed in what
    the commit would hold (<status lines>): commit or restore them, then drop again` (`<path>` from the profile's root,
    the status lines of `git status --porcelain` with `;` between them; `archive again`, `the repair again`, and for
    `discard`, `discard again`). A repair of a request the work branch does not hold
    delivered: `request:<name> is in <status> on <branch>, not <delivered>: only a request in <delivered> with a step
    not done is repaired`.
  - `merged <work>`: in the work's branch, its body naming the work, `- work: <works folder>/<work>` (the works
    folder relative to the profile's root); no `<work>`: exit `2`. Before it, `<remote>` is fetched in the path (one
    that cannot be fetched: exit `1`, `could not fetch <remote> in <path>; nothing was changed`); a request
    `<remote>/<base>` holds delivered or after, or archived (a status of another collection than the requests', not
    dropped), with no merged commit there naming this work (a merged commit of it with no `- work:` line, written
    before that line existed, counts as this work's): `request:<name> was delivered by the other work (<status> on
    <base>): nothing committed; its file and entry stay as <base> has them`, exit `0`; the rest of the branch enters
    with its merge.
  - `index next`, `eligible` and `status` fetch the remote first (`--prune`, its refs only), so the index program's
    in-progress view reads what the remote holds now.
  - `step start`, and `run` of a `git merge` given a message (`-m <message>`, `-m<message>`, a group of short flags
    ending in `m`, `--message <message>`, `--message=<message>`), complete a merge that stopped only on the files of
    indexed items of collections whose `index.json` the index merge driver merges (`.gitattributes` names the driver for
    it), decided by the index paths: the merged index (the working tree's) names where each item goes; its file is kept
    there from the commit merged in when that is its path there, from the branch when that is its path here, else from
    the stage the merge left there (3, then 2); its other copies are removed, and the merge is committed with that
    message (`Merge <remote>/<base> into <branch>` for `step start`) and pushed by the path's hooks. One line per item:
    `resolved: <kind>:<name> kept as <what was merged in, its remote taken off> has it: <path>` (`kept as this branch
    has it`, `kept as the merge left it`). An item both sides hold at the same path (a content conflict of its text), a
    path that is no file of such an item (an `index.json` still unmerged among them), or an item no merged index names
    leaves the merge stopped for a person, on stderr: `the merge in <path> stays stopped: paths left unmerged that are
    no file of an item of a merged index:` and a line `<path> (<why>)` each, two spaces before it; `step start` then
    exits `3` (its `conflict:` line), `run` with git's exit. A `git merge` run with no message that stops: `attention:
    the merge stopped; with -m <message> the conflicts of the files of the index are completed by the command, else
    resolve them by hand`, git's exit, the merge left stopped.
  - `status`: the request a work records is missing (`(missing)` after its line) only when its file is neither in the
    root's data root nor in the one of the work's path that holds it, where a request in progress lives until its merge.
- a data root in a repository of its own (`in` `own`) with a remote: every transition (`start`, `discard`'s put back,
  `drop`, `archive`, `repair`, `merged`, a step record, the three `index` commands of the steps, a start over, a
  `release`, the start and the birth of `open --request`) is made in a temporary clone of that remote, on its branch as
  the remote holds it, inside the checkout's git folder, running the checkout's own git hooks, scanned for secrets and
  pushed from there; the clone is removed after. `step start` and `step done` run whole there, so their checks read
  what the remote holds, never a checkout an earlier transition left behind; so do the checks of `open --request`, made
  on the remote's branch, fetched now, before any path opens. The checkout must be on that branch (another branch: exit
  `1`, nothing changed). Nothing of the checkout goes into the clone: a commit of its branch the remote lacks is never
  pushed by a transition ("Commits a person made in the data root"), and a change not committed (another session's, an
  `index.json` included) never stops a transition and never enters its commit. The one exception is what a person
  wrote by hand of the request the transition moves ("A request written by hand"). Also:
  - `open --request <name>` checks the start before any path opens, on a copy of the remote's branch that keeps the
    checkout's tracking refs of the remote (fetched just before, with `--prune`), so the index program's in-progress
    view refuses a request a work branch of the remote holds in doing, and a `notWith` in doing there holds it for the
    person's decision: `request:<name> was not started, nothing was created` and each reason, among them `request:<name>
    starts only with the person's decision: <reasons>; the caller asks it (open <branch> --request <name>
    --start-anyway)`; nothing is created. With `--new <draft>`, the draft passes the secret scan first, as the file of
    the request in progress it becomes, before any path opens: a secret, `<draft> holds a secret (the scan above): take
    it out, then run it again; nothing was created` (the scanner's lines above, never what the draft holds); a scan that
    cannot run, `the secret scan of <draft> did not run (<why>): a new request is committed only after the scan passes;
    run it again once the scan runs; nothing was created` (`<draft>` shown from the profile's root). A profile with no
    `scanner` scans nothing; `--dry-run` names the scan, `dry-run: would scan <draft> for secrets before anything is
    created`, and runs none. Without `--new`, a request in to do that a person wrote or edited by hand and did not
    commit ("A request written by hand") is checked before any path opens as its start checks it: a path git ignores
    (`<path> is ignored by git: a transition commit never carries it`) and the secret scan of each path as it is on
    disk (`<path> holds a secret (the scan above); nothing changed`, or `the secret scan of <path> did not run
    (<why>)`), under `request:<name> was not started, nothing was created`; with no `scanner`, or `--dry-run`, no scan.
    The file of the request in progress already in the data root here refuses too: `<data root>/<file> exists: that
    request is in progress (the caller resumes it or starts it over); nothing was created`.
  - `merged`: its body names the work, `- work: <works folder>/<work>`; its branch holding the request delivered or
    after with no merged commit there naming this work (one with no `- work:` line counts as this work's):
    `request:<name> was delivered by the other work (<status> on <branch> of <data root>/): nothing committed; its
    file and entry stay as <branch> has them`, exit `0`. A request in to do whose file a person edited by hand: that
    file alone is committed first, `chore(requests): add <name>`, its body `- written by merged for <works
    folder>/<work>/<path name>`, then the merge, both in one push or neither.
  - `release`: the commits of the checkout on its branch that the remote lacks are taken into the clone first when
    every path they change is the file of a request in a status the release moves from (delivered, and each released
    status before `<status>`): a fast-forward, or a merge `Merge the commits of the checkout of <data root>/ into
    <branch>: the request files the move takes` with the index merge driver, one line `with the commits of the
    checkout of <data root>/ on the files it moves: <n> (git -C <path> log <from>..<to>)`; pushed with the move, so the
    checkout fast-forwards after it. Any other path: nothing taken, the checkout stays as it was, its attention line.
    Commits that do not merge: exit `1`, `the commits of the checkout of <data root>/ on the files this move takes do
    not merge with <branch>: nothing moved`.
  - `index next`, `eligible` and `status` fetch the remote first, every branch into its tracking refs, no tag (30
    seconds at most); one that cannot be fetched: `attention: the remote of <data root>/ could not be fetched: the
    work in progress is read from its refs as they are`, the index program run anyway.

  Then:
  - pushed: the checkout is fast-forwarded to `<remote>/<branch>`, saying nothing, when nothing in it is uncommitted,
    its own copies of what was pushed (a file identical to what was pushed, a file carried and committed) set aside
    first; otherwise it stays as it was, `HEAD` and files, exit `0`, with one line on stderr: `attention: the checkout
    of <path> holds commits its remote lacks: it stays as it was, HEAD and files (git -C <path> log
    <remote>/<branch>..HEAD)`, or `attention: the checkout of <path> could not fast-forward to the pushed commit
    (changes not committed in <files>): it stays as it was, HEAD and files; git -C <path> merge --ff-only
    <remote>/<branch> once it has nothing uncommitted` (or why else: another branch checked out, the remote that cannot
    be fetched again);
  - a secret in the commit that would be pushed (each transition commit, `merged` and the three `index` commands of the
    steps included, scanned by the profile's `scanner` before its push), or a scan that cannot run: refused, exit `1`,
    `a secret in the commits that would leave`, the scanner's lines, nothing committed or pushed;
  - a remote that cannot be fetched: refused, exit `1`, `could not fetch <remote>/<branch> of <path> (<why>): nothing
    was changed`;
  - a push the remote refuses: rolled back, exit `1`, `the push of <title> was refused (<why>): rolled back; nothing was
    pushed`; `open --request`: the paths of the work stay open, the request not started; a `drop` or an `archive` still
    prints what its operation made before it was undone (the index program's lines: the item dropped, the references
    moved to the substitute, the items archived);
  - `<remote>/<branch>` moved during the push: the transition is made again on top of it, once; a start another session
    made meanwhile is then refused by its checks; moved again: `<remote>/<branch> moved again during the push: rolled
    back; nothing was pushed; run it again`.
- a data root in a repository of its own with no remote: the transition is a commit of the checkout's branch, made
  from what `HEAD` holds, not pushed, another session's change not committed never stopping it ("A data root whose
  repository has no remote").
- a data root of its own that is no git repository: every transition refused, exit `1`, `<data root> is not a git repo:
  the request cannot move (<why>); nothing was changed`; `open --request` refuses so before any path opens: no clone
  is made, no branch pushed.

`--dry-run` reads the data root as it is and creates nothing: no clone, no path.

## A request written by hand

With a data root `own` (in a repository of its own), `start <name>` and `merged` first look at the request's file and
its index entry as the checkout holds them on disk; with a remote, what they find is brought into the temporary clone
of the remote ("The moves of the index"), the one thing of the checkout that goes there:

- a request the branch does not have yet: its file and its entry alone in the `index.json` of its collection are
  committed first, in one transition commit `chore(requests): add <name>`, checked by the index program's `shape`
  (`--add`); then the transition. Another change of that `index.json` (another session's) is never in the commit: it
  stays on disk, not committed (with a remote the checkout stays as it was, its attention line naming the file; with
  none, the change is merged back on top of the commits, `<index file> kept its change not committed (another
  session's?), on top of the moves`). A request the checkout holds only in a commit its remote lacks is no request of
  the remote's branch: refused as an unknown name, naming `<remote>/<branch>`. Both commits are built and checked before anything is pushed, and go in one push: a refusal of either (the
  shape, a hook, a secret) undoes both, the files left not committed as they were; when the remote moved during the
  push, both are made again on top, once; a push that fails undoes both ("A push that fails"). On a branch that
  has no index yet, the `index.json` on disk, not tracked, is its first one, and that commit creates it;
- a request whose entry the branch has and whose file it does not (not tracked): refused before anything is built, exit
  `1`, `<file> is not committed: commit it by path first; nothing was changed`;
- a request the branch has, its file edited and not committed: a `start` commits the file alone first,
  `chore(requests): add <name>` too, then the move, both in one push or neither; a `merged` takes the edit in the one
  commit of the move, but for a request in to do, whose edited file it commits alone first, `chore(requests): add
  <name>`, its body `- written by merged for <works folder>/<work>/<path name>`, then the merge, both in one push or
  neither. The commit that carries it otherwise says in its body `- the request file edited by hand, scanned for
  secrets first`;
- a request the branch has, the `index.json` of its collection with changes not committed, of this request or of
  another one: never a refusal; the move is made from what the branch holds, the change left on disk as above.

Any transition commit that carries a file the caller edited is scanned for secrets before it is committed: each file
it carries, as it is on disk, by the profile's `scanner` (External programs), given the data root's repository and
the range of a commit of that file alone on the branch, which no ref names. Refused, exit `1`, nothing committed and
the files left as they were:

- a secret found: the scanner's lines, then `<file> holds a secret (the scan above); nothing changed`;
- a scan that cannot run (no scanner, a scanner that cannot start or exits other than `0` or `1`): the scanner's lines
  but the last, then `the secret scan of <file> did not run (<why>)`, the last one in `<why>`;
- a file git ignores: `<file> is ignored by git: a transition commit never carries it; nothing changed`;
- a file whose bytes changed between the scan and the commit: `<file> changed between the secret scan and the
  commit; nothing changed`, the commit undone.

With a data root `in` `work`, nothing changes: a request not committed is refused as before. `--dry-run` names the
files it would scan and the commits it would make.

## A data root whose repository has no remote

With a data root `own`, a repository that has no remote of the name the profile gives (`git remote get-url <name>`
fails; no network is asked) is as one whose profile gives `remote` null: every transition and step record is made on
the branch and stays there, `<title>: <sha> committed, not pushed (no remote)`, with the exit code it has there, and
one line on stderr per command, `attention: <data root name> has no remote <name>: the commit stays local`. Each commit
is made from what `HEAD` holds: an `index.json` of the data root with changes not committed (another session's) is set
aside while it is made, then merged back on top of it by the index program's merge driver, and one line on stdout says
so, `<index file> kept its change not committed (another session's?), on top of the moves`; a merge that fails leaves
the file as the person had it, one attention line. Any other file of the data root git tracks, changed and not
committed (the file of a request, another session's edit), is set aside the same way: one the commit leaves as it was
gets its change back; one the commit moves unchanged (a start, a drop, a repair) goes to its new place with its edit;
one the commit changes otherwise is left as the person had it, `attention: <path> holds a change not committed
(another session's?): it was left as it was; the moves are committed (git -C <repository> diff -- <path>)`. A file the
transition carries (a request edited by hand, "A request written by hand") is never set aside. Once the remote is added and holds the branch, those commits stay on
the checkout's branch: the next transition is made on the remote's branch alone ("Commits a person made in the data
root"). A remote that is there and cannot be reached is no such case: the command is refused ("A push that fails").

## What a transition commit needs clean

Every transition commit (`start`, `discard`'s put back, `drop`, `repair`, `archive`, `release`, `merged`, a start over, an add,
the reset of steps of `open --request`) judges the files not committed by the data root's layout:

- data root `in` `work` (a folder of the work repository): the move is a commit of a work branch path ("The moves of
  the index"): an `index.json` of the data root or a file of the move with changes not committed there refuses it,
  exit `1`, `the clone <path> has changes not committed in what the commit would hold (<status lines>): commit or
  restore them, then <command> again`; any other file not committed stays as it is, never in the commit;
- data root `own` with a remote: nothing of the checkout needs to be clean. The transition is made in the temporary
  clone of the remote, which holds nothing of the checkout but the request written by hand it carries ("The moves of
  the index"); a change not committed in the checkout, another session's, never stops it and never enters it;
- data root `own` with no remote: the commit is made from what `HEAD` holds, and nothing needs to be clean either: a
  file of the data root git tracks with changes not committed (an index file, the file of an item) is set aside while
  it is made, then given back on top of it ("A data root whose repository has no remote"); the edited file of the
  request of a `start` or `merged` goes with them instead ("A request written by hand"). A file git does not track,
  or one outside the data root, stays as it is, never staged or committed, and is named once the commit is made, one
  line each on stdout: `left uncommitted: <path>`.

A step record (`step start`, `step done`) and the three `index` commands that change the steps of a request, on a data
root `own`, need nothing clean either: their commit is made from what HEAD holds ("Steps"). So is the commit of
`release` on a data root `own`.

A commit that carries a file the caller edited (a request file written by hand) is checked by the index program's
`shape` with `--edited`, added when the transition's own shape has neither `--edited` nor `--add`. Once the commit
passes it, the line the shape prints, `shape: ok <sha> (<items>)`, is printed on stdout, before the transition's own
line.

## A transition commit left unpushed

A transition commit made on a data root of its own with a remote is made in a temporary clone of the remote and
pushed from there, or undone ("The moves of the index"): the entry never leaves one on the checkout's branch. A commit
left there before (by an earlier version, or made while the data root had no remote) stays there: no transition pushes
it ("Commits a person made in the data root"). What follows is the judge of `transition.commit` and its `pending`
(`commit` in `./workbranch/commit_move.py`, which runs `publish_pending` of `./workbranch/upstream.py`), for a caller
that commits a transition on a branch with a remote itself: right after its fetch, it looks at the commits of
`<branch>` ahead of `<remote>/<branch>`:

- each one, oldest first, one parent each, is judged by its title and by the index program's `shape` of the
  transition that title names, with the options that transition uses: `chore(requests): start <name>` (`--to` doing,
  whatever its body: the `--branch` and `--start-anyway` lines alike),
  `put back <name>` (`--to` to do), `drop <name>` and `chore(plans): drop <name>` (`--to` the dropped status, `--set reason --set by`, with or without them; with a body line `- substitute: <name>`, `--references <name>` too), `start over <name>` (`--edited`),
  `add <name>` (`--add` for an item its parent has not, else `--edited` with `--set` for each field changed),
  `repair <name>` (`--to` doing, `--repair`),
  `merged <name> into <base>` (`--to` the delivered status unless it was there, `--set repos`),
  `step <id> of <name>` and `reset steps of <name>` (`--set steps`), `steps of <name>` (`--set steps --edited`: the
  request's file may be in it),
  `promote <n> requests to <status>` (the requests its body lists, as many as the title counts, all to that status,
  `--to <status>`),
  `chore(archive): archive <n> requests and <m> plans` (the items its body lists, as many of each kind as the title
  counts, `--to <kind>=<status>` of each and `--new-file` for each README its body names); a drop that names a README
  in its body too; a `merged` whose body says the request file was edited by hand, `--edited` too;
- any other commit ahead (another title, a commit its shape refuses, a merge): refused, exit `1`, nothing pushed,
  with `<branch> has <n> commit(s) not on <remote>/<branch>` and one line naming each such commit, `<sha> <title>: not
  a transition commit` or `<sha> <title>: not that transition commit alone: <the shape's problems>`;
- every one a transition commit alone: each is then scanned for secrets on its own, `<sha> --not <its parent>`, by the
  profile's `scanner`, the one the transition's own scan uses, whatever its shape. The shape says what a commit is,
  never what its text holds (the free text of a history entry, the path of a moved item, the raw text of an
  `index.json`), so every commit left is scanned. A secret found, or a scanner that cannot run, refuses, exit `1`,
  nothing pushed, one line naming that commit, `<sha> <title>: <the scan's problem>`, with what the scanner printed;
- with no `scanner` in the profile, none is pushed: refused as before commits left were pushed first, exit `1`, with
  `<branch> has <n> commit(s) not on <remote>/<branch>`, the line `a transition commit left unpushed is pushed first
  only with a scanner (its secret scan), and none is given: nothing was pushed`, and one line naming each commit,
  `<sha> <title>: not scanned, not pushed`;
- every one scanned clean: each is pushed by its sha, a plain fast-forward, never forced, one line
  `pushed: <title> <sha>` each on stdout; then the transition goes on as usual, on them.

Nothing ahead of the remote: nothing changes, and no `scanner` is needed. A data root with no remote makes its commits
unpushed by design and pushes none. `--dry-run` reads no remote and pushes nothing.

## A push that fails

With a data root `own` and a remote, a transition is made in a temporary clone of the remote ("The moves of the
index"), so nothing of it stays when its push fails: the command is refused, exit `1`, and nothing changes, in the
checkout or on the remote (a `discard` keeps the work, an `open --request` keeps its paths open, the request not
started):

- the remote cannot be read (no network, no access): `could not fetch <remote>/<branch> of <data root> (<why>):
  nothing was changed`, `<why>` git's message, before anything is made;
- the remote declines the push (a hook, a permission): `the push of <title> was refused (<why>): rolled back; nothing
  was pushed`, `<why>` the first line the remote printed;
- the remote moved during the push: the transition is undone and made again on top of it, once, its checks read again
  (a start another session made meanwhile is refused there); moved again: `<remote>/<branch> moved again during the
  push: rolled back; nothing was pushed; run it again`.

A refused push of a `drop` or an `archive` still prints what its operation made before it was undone: the lines the
index program printed (the item dropped, the references moved to the substitute, the items archived), so the person
sees what the command would have done.

The checkout's own commits the remote lacks never go with a transition: it is made on the remote's branch as the remote
holds it and pushed, and the checkout stays as it was, `HEAD` and files, exit `0`, one line, `attention: the checkout of
<path> holds commits its remote lacks: it stays as it was, HEAD and files (git -C <path> log <remote>/<branch>..HEAD)`.
A commit that was already here is never pushed, merged, rebased, reset or forced by a transition. `open --request`
sends nothing of the checkout either: no move of the index pushes a commit it holds.

What still refuses, exit `1`, with nothing committed and nothing pushed:

- the checks of the operation (the status, the order, an unknown name, the shape), read on the remote's branch;
- a secret in the commit that would be pushed, or a scan that cannot run: every transition commit pushed (`merged` and
  the three `index` commands of the steps included) is scanned first by the profile's `scanner`, `<tip> --not <its
  base>`, and one found undoes it, `<title>: rolled back; nothing was committed or pushed`, then `<sha> <title>: a
  secret in the commits that would leave; ...` with what the scanner printed. A file the transition carries edited is
  scanned on its own before its commit too ("A request written by hand"). With no `scanner` in the profile, a
  transition alone (the index program's own writing) is pushed unscanned.

With a data root `in` `work`, the move is a commit of a work branch ("The moves of the index"): a push that fails
refuses, exit `1`, the path opened for it removed. `close` refuses on both layouts while the remote of the work's
repository cannot be read, since it deletes only what it knows the remote has.

## Commits a person made in the data root

With a data root `own`, the branch may be ahead of its remote with commits that are no move of the index pushed (a
note, a request committed by hand, the first commit of the index, a transition an earlier version left). With a remote,
no transition, and none of the three `index` commands that change steps, ever pushes them or sits on them:

- the transition is made on the remote's branch as the remote holds it, in a temporary clone ("The moves of the
  index"): its checks read the remote's branch, so a request that is only in a local commit is no request there: a
  `start`, an `open --request` (before any path opens) and a `merged` refuse it, exit `1`, `request:<name> is in the
  checkout of <path> only, not on <remote>/<branch> (a commit not pushed): push it first (git -C <path> push <remote>
  <branch>), then run it again; nothing was created` (`nothing was changed`), and a `drop` as an unknown name, naming
  `<remote>/<branch>`; a refusal of the operation (a promoted plan, an unknown name) is the one printed, no word of
  those commits;
- the commit is scanned and pushed alone; the checkout stays as it was, `HEAD` and files, exit `0`, one line on stderr,
  `attention: the checkout of <path> holds commits its remote lacks: it stays as it was, HEAD and files (git -C <path>
  log <remote>/<branch>..HEAD)`;
- those commits are never read for secrets by a transition, since none of them leaves;
- nothing to move (nothing to archive, a merge recorded already): exit `0` (a `release` that reaches nothing: `3`, as
  always), nothing pushed, no line;
- the commits made by hand are never rewritten, dropped or pushed: no merge, rebase, reset or force of them. A person
  brings the remote in (`git -C <path> merge <remote>/<branch>`) and pushes them. The one exception is a `release`:
  commits that change only the files of the requests it moves are taken into it and pushed with it ("The moves of the
  index").

With no remote, every transition is a commit of the checkout's branch, on top of them. `--dry-run` reads the remote's
branch as last fetched (with no remote, the branch as it is). A data root `in` `work` never commits on that branch: its
moves go in work branches ("The moves of the index").

## A work folder with no path

What an `open` cut short leaves: `<works>/<work>` with no work branch path in it. `close` and `discard` remove it, exit
`0`, `closed: <work>` or `discarded: <work>`, the point `before_close` not run, when it is empty or holds only the
component's own `.request` and entries the profile's `work_files` name; `discard` puts the request it links back first,
as for any work. Any other entry, with or without `work_files`, refuses it, exit `1`, each one named (`- <name>`),
nothing deleted. A link in the place of the folder is refused and never followed.

## Points

The profile's `points` name programs run at fixed points of a command: an object with the optional keys `after_open`,
`before_close` and `status`, each an argv as "Programs with arguments" says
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
an archive, an add, a start over, a repair, a merged, a step record, the steps set, a reset of steps, a release of
requests), for
example to move the remote's branch as another session would. An object with the optional keys below, each a
shell command line (`{"before_push": "bin/move-developer.sh"}`), run by `sh -c` from the repository the transition is
made in (a data root `own` with a remote: the temporary clone of that remote), stdin closed, its stdout and stderr
dropped and its exit code ignored: the transition goes on as it would, and its own checks after the moment judge what
the command changed.

| Moment | When |
| --- | --- |
| `after_checks` | The checks of the transition passed; the move is not written yet |
| `after_operation` | The move is written (and its files scanned when it carries an edited one); not staged yet |
| `before_commit` | Right before the commit |
| `before_push` | Right before the push (after the last check of the branch); a data root with no remote pushes nothing and runs neither push moment |
| `at_push` | While the push runs: `git push` started, the command run, then the push's result read. The command and the push run at the same time, so whether a change it makes lands before the push reads the remote is not fixed |

Each moment runs once per attempt: when the remote moved during the push, the commit is undone and made again once
on the moved remote, and the moments run again then. So a
`before_push` that moves the remote's branch every time ends as with a remote that moves for real: with a data root
exit `1`, `<remote>/<branch> moved again during the push: rolled back; nothing was pushed; run it again`, the commit
undone and nothing of the move left ("A push that fails"); one that moves it only once gets the transition made
again and pushed on top.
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
commands act on `--request <name>`, or on the request the work links (none linked and none given: exit `2`); every path
of the work takes part. The words of their messages (`<unit>`, `<merge>`) are the profile's.

- `step start`: refused (exit `1`, nothing changed) for a request of one step or none (`request:<name> runs as one
  <unit>, with no step start`), every step done, a path of a stepless branch type, a path whose `HEAD` is not on its
  work branch, with changes not committed or commits not on the remote (after a fetch): one `refused: <path>: <reason>` line each. A step in doing already:
  `already: request:<name> <id> started (its base is recorded)`, exit `0`. Otherwise, for each path, the base is
  fetched and merged with `--no-ff` when it has something new (`merged: <path>: <remote>/<base> into <branch> (<sha>)`,
  then the branch pushed, `pushed: <branch>`), or `up to date: <path>: <base> has nothing new`. A conflict in any path:
  `conflict: <path>: <files>` per path, then the hint to resolve, commit (`git commit --no-edit`) and run `step start` again, exit `3`, nothing
  recorded (the merge stays in the path to resolve; a merge with no conflict whose commit a hook refuses is one too,
  `conflict: <path>: in no file; the merge is made and its commit was refused: <why>`). Then the step record: the next step not done gets `status=<doing>`
  and `base=[{"name", "sha"}...]` (the `HEAD` of each path), committed with the title `chore(requests): step <id> of
  <name>` and one `- <field>=<value>` body line per field.
- `step done`: the step in doing gets `status=<done>` and `sha=[...]`: each path's `HEAD`, or the sha `--at` gives for
  it (a sha alone, in a work of one path), which must be a commit of that path's branch (exit `1` otherwise). Refused
  with no step started, every step done, one step or none, or a path whose `HEAD` is not on its work branch or with
  changes not committed (one `refused: <path>: <reason>` line each, then `nothing was recorded`); the commits its hook
  left behind are pushed first. A `--at` pair with no sha or an unknown path name: exit `2`. Then `next: step start
  <work> (<id>)`, or `next: <merge>` after the last step.
- `step range`: for each path (or the one named), its remote fetched first (exit `1` when it cannot be, or when a path
  with no step done records no base), from the last reviewed point (the sha of the step done last, else
  the merge base of `HEAD` with `<remote>/<base>`) to `HEAD`: `from: <sha> (<why>) to <head>`, then one line per
  commit, oldest first: `review: <sha> <title>`, `resolution: <sha> <title>` (a merge with a change of its own) or
  `skip: <sha> <title> (<why>)` (a merge with nothing of its own, or a step record: a commit that changes only the
  request's index and file), then `summary: <n> to review, <n> resolutions, <n> skipped`. Several paths: each line
  starts with `<path name>:`. `--json`: `{"from", "why", "head", "commits": [{"sha", "title", "as", "why"}]}`; for
  several paths `{"paths": [{"name", "from", "why", "head", "commits"}...]}`.
- The step record sits where the data root is: data root `in` `work`, a commit of the work's own branch, checked by
  the index program's `shape <commit> request:<name> --set steps` first, then pushed; `own`, a transition commit of its
  repository (pushed when it has a remote). Its line names the branch pushed: `<title>: <sha> pushed to <branch>`.
- With a data root `own`, `open --request` puts back the steps done whose sha a path of the new branch lacks (the
  index program's `steps-reset --keep <the others>`), in one transition commit `chore(requests): reset steps of
  <name>`, one `- <id>: not in the new branch (...)` body line per step.
- With a data root `own`, the three index commands that change the steps of a request, given to `index`, are each one
  transition commit of the data root with that change alone, its shape `--set steps`, pushed when it has a remote:

  | `index` command | Title | Body |
  | --- | --- | --- |
  | `set request:<name> --step <id> <field>=<value>...` | `chore(requests): step <id> of <name>` | `- <field>=<value>` per field given |
  | `set request:<name> steps=<json>` (that field alone, a request in progress) | `chore(requests): steps of <name>` | none |
  | `steps-reset request:<name> [--keep <id>...]` | `chore(requests): reset steps of <name>` | none |

  A bare `<name>` is taken as `request:<name>`. Once committed, the index program's own output is printed after the
  lines of the commit. One it refuses: its output and exit code, nothing committed. One that changes nothing:
  `nothing changed: no commit <title>`, no commit, its exit code. `--dry-run` adds
  `dry-run: would commit <title> on <branch>, when it changes something` to the `would run` line. The index program
  alone runs, the change left on disk, as for any other index command, when the data root's repository is no git
  repository of its own or has no commit yet, or when the call gives the index program `--root` or `--dry-run`; also
  for a request HEAD does not hold yet, with the line `attention: request:<name> is not committed yet: ...`.
- `set request:<name> steps=<json>` goes with the request's file, whose headings give the steps too. For a request in
  progress (the profile's `doing`), the file as it is on disk, when it has changes not committed, is scanned for
  secrets by the profile's `scanner`; then the index program runs on the copy of HEAD with that file in it, and the one
  commit holds the file and the index entry alone (`shape` with `--set steps --edited`), neither left uncommitted. A
  secret, a scan that cannot run, or a refusal of the index program: exit `1` (the index program's own
  code for its refusal), the index as it was, the edit of the file kept on disk. The file with nothing to commit: the
  index alone. For a request in any other status, the index program changes the disk and nothing is committed.
- With a data root `own`, these three commands, `step start` and `step done` commit from what HEAD holds, never from
  the files on disk, so a change of another session waiting there never holds them up and never enters their commit:
  - the index program runs on a copy of the data root at HEAD, and the commit holds the request's index file (and, for
    `steps=<json>`, the request's file) alone, as that copy has it, checked by `shape`; the git hooks of a commit (`pre-commit`, `commit-msg`) do not run for it.
    HEAD moves to it only from the commit that was read: moved meanwhile, it is made again once, then refused, exit
    `1`, nothing committed;
  - the index file on disk follows: every change not committed in it stays, not committed, on top of the record (a
    staged one is no longer staged), merged by the index program's `merge-driver`. A change of the same field of the
    same request cannot be merged: the commit is made, the file on disk stays as it was, and one line says it,
    `attention: <index file> on disk stays as it was: its change not committed cannot be merged with <title> (<why>)`;
    committing that file as it is would undo the record. Any other file not committed is never touched, the file of the
    request included, but for `steps=<json>` (above);
  - a push that fails leaves the commit on the branch, exit `0`, as every transition commit does ("A push that fails").

## Containers

A container that mounts only the path reaches less than the same command run there with no container, so `run` lets it
through. What is judged is what a container adds (`docker`, `docker-compose` and `podman`):

| What the line does | What happens |
| --- | --- |
| Mounts the path or a folder of it, read or write; runs, builds, starts a compose service | It runs |
| Makes a container, a volume, a network or an image, and later changes or removes it | It runs: what the work made is kept in a file of the path's `.git`, with the identity docker gave it |
| Mounts a folder outside the path, the socket of docker, or the path's `.git` to write | `refused:`, naming the folder |
| Writes in a volume, or removes a container, a volume, a network or an image, that was there before the work | `refused:`, naming it; a volume mounted read only runs |
| Asks for more rights (`--privileged`, `--cap-add`, `--device`, `--pid=host`), or goes to another engine (`-H`, `DOCKER_HOST`, a remote context) | `refused:` |
| Publishes from inside (`npm publish`, `terraform apply`, `git push`), pushes an image, prunes | `refused:` |
| Has an option, a subcommand or a compose key `./workbranch/containers.json` does not name | `refused:`: what is not known is asked about |

- A compose command is judged by what docker resolves of its files (`docker compose config`), each service it starts and
  the ones it depends on. A compose project has the name of its folder unless it is given one, so a clone and the
  checkout it came from share it: when its containers run from another folder, the line is refused and asks for a name
  of its own (`-p`).
- When a container may write in the path's `.git`, its hooks and its configuration are taken before and put back after:
  a change there fails the run, `error: the container changed the .git of <path>: <what>`, exit `1`.
- It is a guard against mistakes, not against a hostile program: what a script does on the network from inside a
  container, and an image tag that a build moves, are not seen.

## What it prints

Each line of what happened, naming the work, the path or the branch it is about, on stdout (`opened:`, `pushed:`,
`closed:`, `discarded:`, the transition commit's title and
sha with its `shape: ok` line and its `left uncommitted:` lines, the index program's lines of a `drop` or an `archive`,
`clean:` of `leave`); attention lines and refusals on
stderr. `run` passes the command's own output through.

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Done (`run`: the command's own exit code; `index`: the index program's; `status` and `stop-check`: always, but a usage error of `status`) |
| `1` | Refused: a failed check, the wrong place, what may not leave, something a close would lose, a branch a start over or a close may not delete, a data root that is no git repository (`refused: <data root> is not a git repo: the request cannot move (...); nothing was changed`, `open --request` before any path opens; the three `index` commands that change steps run the index program alone there) |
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

Each is given in the profile by its path or its argv ("Programs with arguments"); the docstring of the module named holds its full contract.

| Program | Contract | Module |
| --- | --- | --- |
| `git_flow` | A Python file: `type`, `check-create` (`--by open`, and `--by flow` for a way down), `start`, `check-commit`, `check-push`; exit `0` yes, `1` refused (`refused: <reason>` on stderr), `2` usage; this folder's `./flow/flow.py` answers it through a launcher `bind` writes ([./docs/guide/flow.md](flow.md)) | `common.py` |
| `guard_bash` | A Python file loaded as a module: `walk(line, cwd, shared=...)` (`shared` holding `home`), `word_stays(word, folder, place, home)`, `resolve_folder(folder, target, variables, home)` and the helpers and constants `place.py` lists; this folder's `./shell-line/shell-line.py` answers it ([./docs/guide/shell-line.md](shell-line.md)) | `place.py` |
| `run_record` | A Python file: `init --root --clone --base` and `run --root --clone [--script] [--level] [--class] -- <command>`, `--level` a number or `production` as `run` was given it; this folder's `./run-record/run-record.py` answers it ([./docs/guide/run-record.md](run-record.md)), a number only: it refuses `production` (exit `2`) and runs nothing | `run.py` |
| `index_py` | A Python file run with `--root <data root>`, then `--config <index_config>` and `index_args`: `show`, `shape` (with `--to <kind>=<status>` and `--new-file <path>` for an archive, `--repair` for a repair), `move` (with `--repair --reason <text>` for a repair), `drop <kind>:<name> [--reason <text>] [--by <substitute>]` (it needs the configuration's `drop` rule for the kind; `--dry-run` before it for a dry run; its lines printed as they are, and its `moved:` lines read, `moved: <kind>:<name> <after\|notWith> <dropped> -> <substitute>` for each reference moved), `steps-left` (`<id> <status>` of each step not done, exit `1` when any, `0` when none), `set`, `set <spec> --step <id> <field>=<value>...` and `steps-reset <spec> [--keep <id>...]` (the `step` commands; the configuration's `steps` statuses), `eligible` (exit `3`: held only by the person's decision, its line `ask: request:<name>: <reasons>`), `archive` (with `--dry-run` before it; its lines `moved: <kind>:<name> <from> -> <to> (<path>)`, or `would be moved: ...`), `reached <status> --at <repository>=<rev>[,...] --left --json [--in <commit>]` (`{"items": [...], "left": [{"item", "why"}]}`) and `shape ... --root-only` (`release`); this folder's `./index/index.py` answers it ([./docs/guide/index.md](index.md)) | `transition.py`, `requests.py`, `steps.py` |
| `index_driver_lib` | A bash library: `index_driver_configure`, `index_driver_require`, `index_check_changed`, and the name of its driver ("Programs with arguments"); this folder's `./index/index-driver.sh` answers it | `life.py`, `run.py`, `driver.py` |
| `session_names` | Optional: a program given the works JSON of `index status` on its stdin, run from `root` (a `.py` file with the interpreter running the entry, any other by its path, a list as its argv); its stdout, when it exits `0` and is JSON, is the `--works` given to the index. One that cannot start, exits non-zero or prints no JSON: `attention: session_names: ...` on stderr, the plain JSON is given. With `--dry-run` it is not run (`dry-run: would pass the works through ...`) | `workbranch.py` |
| `scanner` | An argv run with the path and a range: exit `0` nothing found, `1` a secret found, anything else (or no scanner) not run, so nothing leaves; also the scan of a range `leave` is given, and the scan of a file a transition commit carries ("A request written by hand") | `leave.py`, `transition.py` |
| `git`, `bash` | On the `PATH` | `common.py` |

The Python programs given by a path run with the interpreter running the entry.

## Its libraries

`workbranch.py` runs every command on the package beside it, `./workbranch/`, one module per responsibility. The
transition commit and the moves of the requests are each a set of small modules behind one module that keeps every
name its callers use: `transition` (`data_root`, `work_tree`, `one_commit`, `upstream`, `commit_move`, `from_head`),
whose docstring is the contract of a transition commit, and `requests` (`request_forms`, `request_checks`,
`request_moves`, `request_merge`, `request_batch`), whose docstring is what the index program answers for the
requests. The entry itself only reads the command line: its usage is `usage`, the profile `profile` (`Profile`), and
each command a method of `entry.Entry`, built from the profile, the session and `--dry-run`, whose methods come from one
mixin per responsibility (`entry_works`, `entry_data`, `entry_own_clone`, `entry_open`, `entry_start`, `entry_moves`,
`entry_flow_paths`, `entry_status`, `entry_paths`, `entry_close`, `entry_merged`, `entry_index`, `entry_release`,
`entry_steps`; `entry_shared` holds the names they share). A caller runs the entry by its path, as above; one that
builds a flow of its own may import a module alone, with the folder above `./workbranch/` on `sys.path`: its functions
take what they work on as parameters, call git and the programs they are given as they do under the entry, and raise
`Refused` where the entry exits `1` and `Usage` where it exits `2`; or it builds the `Profile` and the `Entry` and calls
a command, given the fields the entry gives it as an `argparse.Namespace`
([./workbranch/README.md](../../workbranch/README.md) "Libraries").

## Its tests

```sh
bash ./workbranch/tests/test-workbranch.sh --tmp <folder> [--real] [--only <name>]
bash ./workbranch/tests/test-real-components.sh --tmp <folder> [--only <name>]   # the same as --real
```

The scenarios run with the stand-ins of `./workbranch/tests/standins/`; with `--real`, with the real components of
this folder in their place: the flow through a launcher `bind` writes for `./workbranch/tests/fixtures/flow-table.json`,
`./shell-line/shell-line.py`, `./run-record/run-record.py`, and `./index/index.py` with `./index/index-driver.sh`. Both
give the index the configuration `./workbranch/tests/fixtures/index-config.json`.

Everything it writes stays in a folder of its own made in the folder given by `--tmp` (an existing folder outside this
one, required, with no fallback): the copy of the package, the launcher, the repositories, and the temporary folders
of the tests through `TMPDIR`; it removes that folder when it ends. git stops at the folder given
(`GIT_CEILING_DIRECTORIES`), so a test's git never reaches the repository that holds it; stopped by a signal, the runner ends its tests before it removes its folder
([./docs/testing.md](../testing.md)). The whole run takes about seven minutes; `--only <name>` runs the tests whose
name holds `<name>`.
