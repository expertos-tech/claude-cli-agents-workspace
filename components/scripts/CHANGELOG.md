# Changelog

The version history of the product, written by the product itself. Versions follow SemVer, `MAJOR.MINOR.PATCH`:

- `MAJOR`: a change that breaks a caller (an option, an output or an exit code a caller relies on).
- `MINOR`: a new capability.
- `PATCH`: a fix or an adjustment that does not change how it is used.

Every change someone would notice has an entry under `Unreleased`, written in the commit that makes the change. A
release turns `Unreleased` into its version ([./docs/gitflow.md](docs/gitflow.md)).

## Unreleased

### Added

- The product's own repository, with the branches `developer`, `qa` and `main`, and its git flow.
- The product's documentation: its architecture, its components, who decides what to test, and one guide page per
  script.
- The roadmap of the product's components: what each does, what is done and what is missing.
- `change-control`: what a change in a git repository needs, from its diff alone.
- `flow`: the git flow program, answering from a table given as input the type of a branch, whether it may be
  created, where it starts and whether a commit or a push is accepted; `bind` makes it the git flow `workbranch` is
  given.
- `flow-verdict`: the flow's verdict on a git command line, whether it moves a permanent branch or a tag, allowed
  or refused with the reason, for the repository kinds given.
- `workbranch`: the work branch component and its command line, `./workbranch/workbranch.py`, on the layout a
  profile gives (where the data root lives, whether the root itself is cloned, the branch types accepted): open,
  status, run (the judge of place decides, the execution record keeps it), push, close, discard, start over, start a
  request (also by the person's decision), merged, drop with a reason, the index's arguments, the language setting
  and the git hooks, each with `--help`, `--dry-run` and the exit codes `0`, `1`, `2`.
- `workbranch`: a profile's `bases` name a work branch path after the repository's place among the base folders
  (`projects/acme/billing-api` gives `acme--billing-api`), so two repositories of one folder name no longer collide;
  a repository under no base folder, or a path that records another repository, is refused.
- `workbranch`: the record of a work branch keeps the start the flow gave at `open`, holds the caller's own keys
  (the profile's `record_keys`), printed and set by the new command `record`, and adopts a path recorded under other
  keys (the profile's `legacy_record`), nothing lost.
- `workbranch`: one work holds several repositories (`open --repos <file>`), every one checked before any path is
  created and none pushed until all exist; a profile's `kinds` give each repository its own kind; `status`, `push`,
  `close`, `discard`, `start-over` and `language` act on each path, and `run` and `merged` name one
  (`<work>/<path name>`).
- `workbranch`: with a data root in a repository of its own, `start` and `merged` take a request file or index entry
  written or edited by hand and not committed: scanned for secrets, committed alone first (`chore(requests): add
  <name>`), then moved; any transition commit carrying a file the caller edited is scanned first, and refused when
  the scan finds a secret or cannot run.
- `index`: `shape --add` checks a commit that adds new items with their files and nothing else.
- `index`: `drop --by <substitute>` moves every other item's `after` and `notWith` naming the dropped item to the
  substitute (one entry, the stronger link, when it named both; the substitute never lists itself), one `moved:` line
  each; `shape --references <substitute>` accepts exactly those changes in a drop's commit. With no `--by`, nothing
  changes.
- `index`: the merge driver library takes the driver's name (`--name <name>`, `json-index` by default), so a
  repository whose `.gitattributes` names another driver keeps merging its index files with it; a named driver is
  configured with the file's path (`%P`), which `merge-driver` now accepts and ignores. With no name, nothing changes.
- `workbranch`: `drop --by` moves the references to the substitute in the one drop commit, its body one line per
  reference moved; a drop left unpushed with a substitute is recognized with them.
- `workbranch`: a transition commit a stopped run left unpushed is pushed first by the next transition, by a plain
  fast-forward (`pushed: <title> <sha>`), when every commit ahead of the remote is a transition commit alone (its
  title and the index program's shape of it); any other commit ahead is refused as before, now named. One whose
  shape lets it carry content the shape does not pin (a file written or edited by hand: an add, a start over, an
  archive's README; a free text of the index: a drop, a repair, a merge, a step record), or whose pure move carries
  free text in its history entry (the reasons of a start by the person's decision), is scanned for secrets first, by
  the profile's scanner: a secret found, or a scan that cannot run, refuses it, naming the commit, with nothing
  pushed. A pure move with no free text needs no scanner.
- `workbranch`: a profile's `points` name programs run once per work at fixed points of a command, given the work
  and each path with its branch: `after_open` at the end of an open (new or resumed), right before its last line,
  `before_close` before a close, a discard or a start over removes the folder, and `status` under each work's lines;
  a failing program is an attention line, never a refusal.
- `workbranch`: `status` says the owner of each path (`owner=<session>` or `owner=none`) and a request file missing
  from the data root (` (missing)`); a folder of the works that is no work branch path is said and status goes on, a
  work that is not there is `no work <work>`, and status exits `0` but a usage error; `status --json` gives one object
  per path. The new command `stop-check`, a Claude Code Stop hook, blocks the stop of a session whose own paths hold
  commits not on the remote and says the paths with no owner that hold some.
- `workbranch`: a profile's `locks` may name a program beside the variable (`{"env": "<name>", "program": [argv]}`):
  with the variable empty, the program decides whether the hooks hold the flow locks of a session, its exit `1`
  releasing them and any other exit, or a program that cannot run, holding them.
- `workbranch`: a profile's `work_files` name the files that may sit beside the paths of a work; `close` refuses a
  work folder holding anything else (`<name>: not a work branch path`), removing nothing, and `discard` prints it as
  lost; with no `work_files`, close removes the folder as before. After `closed:`, an attention line says a linked
  request still in progress.
- `workbranch`: `merged` takes `--request <name>`, a request the work does not link, and `--sha <sha>`, the commit
  the merge judged, recorded instead of `HEAD` (with a data root of its own, only once the base holds it), the
  transition commit saying it in its body; it refuses a request with a step not done, naming the next step, and a
  branch the profile's new `merge_refused` names as a fix of a permanent branch, a way down or a release path; with
  the data root inside the work repository, the path's own copy of the index program records the merge.
- `workbranch`: `open` on a path that exists and records that branch reopens it: the hooks, the index merge driver,
  the session, the language and the request recorded again, `after_open` run, nothing pushed; with no `--work` the
  work holding that branch is found; a path on another branch or from another source is refused.
- `workbranch`: a profile's `work_name` gives the pattern of a work name, checked by every command taking a work
  (exit 2 outside it), and the default of `open`, the slug or `<yyyy-mm-dd>-<slug>` on the local date. Without
  `work_name` nothing changes.
- `session-env`: puts a git facade first on a session's `PATH`, through the environment file it is given, once per
  file; with the facade missing it writes nothing, and it never changes the shell profile.
- `run-record`: the execution record of a path, which runs each command given in it, records the command with
  its result and marks the path as recorded; it answers the `run_record` program `workbranch` is given.
- `change-control`: `--dry-run`, accepted with the same report; the conflicts to read of a new or changed rule (the
  other rules on the same subject) and of a new or changed script (the other scripts of the same name or that define a
  function it adds).
- `publication`: promotes a chain of branches (`developer → qa → main`, the names an input) with the version tags,
  in one atomic push of branches and tags; a fix on a branch above the first and its way down to the branches below;
  a fix or a promotion refused while a way down is pending; the version taken from the changelog; only a commit whose
  planned proof passed and was recorded is published; never a forced push: when one would be needed, it stops and
  gives the person the command.
- `shell-line`: reads a shell line, without running it, and says each command, the folder it runs in, each path it
  touches and whether it reaches anything remote; the judge of place of `workbranch` can be given it in place of its
  stand-in.
- `index`: the index of requests and plans of a data root, its kinds, statuses and layout given by a
  configuration: add, show, move, set, whether an item may start, the shape check of a transition commit, and the
  merge driver of the index file.
- `publication`: `--order <file>` on `promote`, `fix` and `down`: the publication runs only when a person's order of
  its kind and target, younger than `--order-max-age` (12 hours by default) and not spent, is in the file, and spends
  it only once it pushed and its closing check passed; `order-check` answers the same question and writes nothing.
  Without `--order` nothing changes.
- `publication`: `--tag <name>` (repeatable) on `promote`, `fix` and `down` publishes the tags the caller gives,
  several series in one atomic push, with no changelog read; each is checked here and on the remote before anything
  moves (another commit, a lightweight tag or a differing tag object is refused), a tag the remote already holds on
  that commit is left out, also when a run of the log resumes. Without `--tag` nothing changes.
- `publication`: `promote --ref <sha>` publishes a version commit its caller made, one commit on the remote tip of
  the branch below with the subject `chore(release): <tags>`: the branch below and the target move to it together,
  with the tags, in one atomic push; a commit not built on that tip is refused with the commands that build it again,
  never a forced push; a branch or a tag the remote holds already is left out, so the same command resumes by the
  state of the remote. `--from <path>` on `promote` and `fix` fetches `--ref` from a work branch path first. Without
  `--ref` nothing changes.
- `publication`: `adopt <repo> --flow <file> --branch <name> --at <rev>` creates on the remote a branch of the chain
  it lacks, at a commit the branch above it holds, by a plain push of a creation; a branch already there at that
  commit is left as it is, one elsewhere refused; it prints the ways down it leaves.
- `workbranch`: a profile may hold a `caller` field, any JSON value it never reads, so one profile file serves
  `workbranch` and the program that calls it; every other unknown field is still refused.
- `index`: the commands both of its callers use, each with its output and exit codes as a contract and every status
  from the configuration: the status board with the works linked to each item (`status`, its words in a language of
  the configuration), `list`, `next`, `history`, the steps of a request (`set --step`, `steps-left`, `steps-reset`),
  the repair move and its list (`move --repair --reason`, `repairs`), `archive` (also by age) and `drop` with an
  optional reason, `reached` (the items whose recorded commits the repositories named hold), and the global options
  `--hint`, `--group` and `--repo-name`.
- `publication`: `--pull-request <program>` on `promote`, `fix` and `down` publishes to a protected branch: when the
  remote refuses that branch, nothing is published, its commit goes to a side branch and the program opens a pull
  request (`pending: pull request <side> -> <branch>`, exit 0, nothing tagged); the same command run again after the
  merge, a squash merge too, tags the commit the branch holds, publishes the rest in one atomic push and deletes the
  side branches; another tree is refused. A promotion merged by a merge commit brings that commit down to the
  branches below in the same push, so no way down is left; a way down or a close into a protected branch below goes
  by a pull request of its own, which the same command waits for (pending, nothing opened again) and completes with
  the rest, its side branch deleted (a side branch the tip is an ancestor of is still open, even at the same tree).
  With `--ref`, a merged side branch of an earlier publication with another `--ref` is refused, nothing published,
  with the command that completes it (for a fix, the `--on` of that publication; for a promotion, its `--close` and
  `--close-program` kept). `--who` names who merges. Without `--pull-request` nothing changes.
- `publication`: `fix --hold-down` publishes the fix on `--on` and its tags without bringing it down in the same
  push: it prints the way down it leaves (`pending: <upper> holds ... <lower> lacks`) and the `down` that clears it,
  exit 0; its order stays unspent until that `down` spends it. Without the option, `fix` is as before.
- `index`: `shape` checks a commit that moves items of several kinds to different statuses (`--to <kind>=<status>`,
  repeatable) and one that adds a file besides, absent before it (`--new-file <path>`, an archive's README). Without
  them, `shape` is as before.
- `workbranch`: `archive [--plans | --requests] [--days <n>]`, one transition commit `chore(archive): archive <n>
  requests and <m> plans` that moves to the archive every request in its last released status or dropped and every
  plan promoted or dropped, through the index program's `archive`, its body listing each item, the archive's README
  written when missing; nothing to archive prints `nothing to archive`, exit 0. An archive a stopped run left
  unpushed is pushed first by the next transition, as the others.
- `workbranch`: `drop` takes a plan in its first status too (`plan:<name>`, its commit `chore(plans): drop
  <name>`), and `--by` as another name of `--substitute`.
- `index`: `shape --set <field>` also lets that field be a text in the history entry of the move (a drop's `reason`
  and `by`). Without it, `shape` is as before.
- `workbranch`: `index status` is given `--works <json>`, one entry per work that links a request (`work`,
  `request`, `clones`), passed through the profile's optional program `session_names`, and `--language` from the
  profile's language settings file, each only when the call gives none. The other index commands are as before.
- `index`: `status --works` also takes the list `workbranch index status` gives (`work`, `request`, optional `clones`
  and `sessions`); a work with sessions shows them after it, `<work> (<session>, ...)`. The object form is as before.
- `workbranch`: `leave <work or path> <sha> --not <ref>...` runs the checks of what may not leave (local env files,
  the secret scan) on a range a caller gives, with no remote: the gate's check of a range at a merge. A ref that names
  no commit or a scan that did not run is exit `1`, never clean. The push and its hook judge as before.
- `index`: `shape --repair` checks the commit of a `move --repair`: each item moves, its history entry holding
  `"repair": true` and a reason. Without it, `shape` is as before.
- `workbranch`: `repair <name> --reason <text>`, the transition commit `chore(requests): repair <name>` that moves a
  request delivered with a step not done back to in progress, then names its next step; refused, nothing committed,
  for a request in another status or with every step done. A repair a stopped run left unpushed is pushed first by
  the next transition, as the others are.
- `workbranch`: every command that takes a request takes it as `<name>`, `<name>.md` or `request:<name>`; `start`
  and `open --request` also take the path of its file in the to do or doing folder of the data root.
- `workbranch`: the steps of a request with several steps, with the profile's `steps` (the statuses of a step, the
  word of a step and the command that merges, the branch types that run with no steps): `step start` merges the base
  into each path when it has something new (exit `3` on a conflict, nothing recorded) and records the step in doing
  with its base, `step done` records the sha of each path, `step range` lists what the review of the step covers
  (review, resolution, skip); with a data root of its own `open --request` puts back the steps done the new branch
  lacks, and a step record a stopped run left unpushed is pushed first by the next transition; `repair` names the next
  step in the profile's word. Without `steps` in the profile nothing changes.
- `publication`: `--merge-config <file>` gives the merge drivers the repository declares (`merge.<name>.name` and
  `merge.<name>.driver`): a way down and the judgment of a squash merge apply them, the attributes read from the
  commit merged into, so a fix of `main` with a changelog entry goes down with no conflict and no entry lost; a
  driver that fails is a conflict as before. Without the option, nothing changes.
- `publication`: `--follow-local` on `promote`, `fix`, `down` and `adopt` brings the local branches to what was
  published: an absent branch created, an ancestor fast-forwarded (`merge --ff-only` where it is checked out), the
  publication's tags written here when absent; a branch with commits the remote lacks, a move or a tag that fails is an
  `attention:` line with the command for a person, never fatal. Without the option, nothing changes.
- `publication`: a flow file with `"remote": null` publishes a repository that has no remote: its local branches and
  tags are the published ones, named `local` in every line in place of the remote; nothing is fetched or pushed, and
  each publication moves the branches (their old values as a lease) and writes the tags in one `git update-ref
  --stdin` transaction, all of it or nothing, with the same checks and lines. A branch checked out in a worktree with
  changes not committed is refused, and a clean one gets its files; the moves of `--close` go in the same transaction;
  `--pull-request` needs a remote, and `--follow-local` has nothing more to do. A flow with a remote is unchanged.
- `publication`: `prove --untested` records a proof that was not run, result `untested`, never a pass; `promote` and
  `fix` publish a commit on such a record only when given `--untested` too, printing that it was not run and never
  counted passed, and refuse it otherwise.
- `workbranch`: `start <name> --branch <type>/<slug>` names the branch the request will run on: checked first as
  `open` checks a new branch (the git flow and the profile's `branch_types`; refused, nothing moved), named in the
  commit body, then the `open` to run next printed with the profile's new `command` (default `workbranch.py`).
  Without `--branch`, nothing changes.
- `workbranch`: `open <branch> --by flow --fix <work> [--carry <sha>] [--resume]` opens the path of a way down, a
  branch only the git flow creates, in the work `<fix>-to-<lower>`, its record keeping `fix=<work>`, pushed at open;
  `--carry` starts the merge of the fix there, prints its conflicts and leaves it for the session; `status` names a
  path with a merge not committed. An `open` with no `--by` is as before.
- `index`: `reached --left` also names each item of the status below that a publication did not reach, with why it
  stays; `reached --in <commit>` reads the index as a commit holds it; `shape --root-only` judges only the data root
  of a commit that carries other files (a version commit). Without them, nothing changes.
- `workbranch`: `release <status> --at <repository>=<sha>[,...]` moves the requests a publication reached to that
  status, each other one named with why it stays: one transition commit `chore(requests): promote <n> requests to
  <status>` for a data root of its own (pushed, one left unpushed pushed first), or the moves staged in a release path
  (`--stage <path>`) for its version commit; nothing reached is exit `3`. `--check <commit>` refuses a commit whose
  data root changes anything but exactly those moves.
- `workbranch`: `open --release <target> --at <sha> [--work <name>] [--set <key>=<value>...]` opens a release path,
  a checkout with HEAD detached at a commit the remote holds and no branch, where a session completes a version
  commit; its record keeps `flow=<target>`, `kind=release` and the tags and candidate number given (keys of the
  profile's `record_keys`); a commit there pushes nothing and a push from it is refused; `status` prints one line
  with its tags, HEAD and whether HEAD is in `<remote>/<base>`; `close` checks only that, and deletes nothing on the
  remote. An `open` with no `--release` is as before.
- `publication`: `promote --to <last> --close [--close-program <program>]` closes the cycle after a production: in the
  same atomic push every branch below takes the final commit, by a fast-forward when it holds nothing of its own,
  otherwise by a close commit whose tree the program prints, or with no program the merge of a way down (its merge
  drivers applied). A branch whose close conflicts is left as it is, the production and the other closes published
  all the same, with its `pending:` lines and the `down --into` command for a person, the order unspent, exit 1; a
  program that fails for want of what it needs stops before anything moves, exit 1; run again with only that close
  left, with `--ref` or without, nothing is published, exit 1; run again with everything done, it prints `already
  closed`, exit 0. Without the option, nothing changes.
- `workbranch`: a profile's `test_points`, for tests only, run a shell command line at fixed moments of every
  transition commit (`after_checks`, `after_operation`, `before_commit`, `before_push`, `at_push`), from the
  repository holding the data root, its output and exit ignored, so a test can move a branch at that moment; with
  none, nothing changes.
- `publication`: `check`, a read-only closing check that prints one `pending:` line per thing missing (a commit not on
  a remote or local branch, a tag absent or on another commit, a way down pending, a branch still on the remote, a
  change not committed, a remote that cannot be read) and its verdict; `promote`, `fix` and `down` run it at their
  end and exit 1 when it fails, after the publication.
- `publication`: `--lock <folder>` on `promote`, `fix`, `down`, `prove` and `adopt`, a lock per repository that a run
  takes before anything moves and releases whatever the exit, refused while a live process holds it and taken over
  from a process that is gone; `lock`, which runs another program under the same lock; `--log <file>`, one line per
  step, so the same command resumes a run stopped after its push and before its tag, and `down` finds the fix whose
  way down is pending; `log`, which appends a step a caller performs.

### Changed

- `publication`: `prove` fails a plan that leaves a tracked file of its worktree changed, whatever its exit, and prints
  the `status --short` lines; a file the plan writes that git does not track is not a change.
- `workbranch`: a transition commit follows the data root's layout: with a data root in a repository of its own, only
  the index files and the files of the items it moves or edits must be committed, and a file of another kind left
  uncommitted there stays out of the commit, named in a line `left uncommitted: <path>`; with the data root inside
  the work repository, the whole repository must be clean, as before. A commit that carries a file the caller edited
  is checked with the shape's `--edited`, and every transition prints the shape's line `shape: ok <sha> (<items>)`.
- `workbranch`: `drop` no longer needs a reason: with none (or a blank one) its commit has no `- reason:` line. It
  moves the item through the index program's `drop`, which keeps the reason and the substitute in the history entry
  of the move (`reason`, `by`), checked by `shape --to <dropped> --set reason --set by`, also for a drop a stopped
  run left unpushed; a request a work records is refused naming the work. A drop with a reason commits the same
  title and body as before. The index configuration now needs a `drop` rule for the item's kind: one without it,
  valid before, refuses the drop (`index drop <kind>:<name> refused: the configuration has no drop for <kind>`),
  nothing committed.

- `workbranch`: runs with the product's own components in place of its stand-ins: the profile's `index_config` is
  given to the index program as `--config` before each command (the index needs it to add, move and judge a start),
  and the profile's `home` reaches the command-line parser too, so `~` never stands for the `HOME` of the
  environment.
- `workbranch`: its tests take `--real`, and `./workbranch/tests/test-real-components.sh` runs every scenario with
  `flow`, `shell-line`, `run-record` and `index` instead of the stand-ins; the stand-ins of the index and of the
  command-line parser now answer as those components do.
- `change-control`: a Python test runs through its package's own runner, only its own module when the runner takes
  `--only`, or with the standard library's `unittest`; `pytest` only for a test that uses it.
- `change-control`: its tests write only in `./tmp/`, with no `TMPDIR` to set.
- `workbranch`: `start-over` deletes the work branch on its remote itself, under a lease on the sha the path pushed
  last, and removes the work; a commit pushed there from elsewhere, or a remote that cannot be read, refuses it with
  nothing deleted on any remote. The request stays in progress and the next `open` is printed; with a data root of
  its own, the request file records the start over in one transition commit. `close` deletes a merged branch under a
  lease on the tip judged merged, so a branch that moved since stays, the reason printed.
- `workbranch`: the remote's name, the request statuses, the home folder and the interpreter of the programs come
  from the input, never from a default, the code or the environment; the copy of the remote's data root goes into the
  repository's own git folder, never the system's temporary folder.
- `workbranch`: its tests write only in `./tmp/` of the product, with no `TMPDIR` to set, and remove what they wrote.
- `workbranch`: `open` takes a repository with no remote of the profile's name, alone or among `--repos`: the
  repository is its own remote, with an attention line saying the branch is pushed to it and not off the machine,
  and `close` judges the merge on its local base. `--local-start` (or the profile's `local_start`) never starts from
  the local base a branch whose start the git flow gives as a version: with the fetch failing, it is refused and
  nothing is created.
- `publication`: every network call (each fetch, ls-remote and push) has a time limit, 120 seconds by default,
  `--timeout <s>` to change it; a call that passes it is stopped and the run refused, naming the call, with nothing
  published.
- `publication`: a branch that took a commit by a squash merge counts as holding it in `status`, the ways down and
  `check --down`.
- `publication`: `fix` and `down --into` refuse a `--ref` that carries another branch's work, commits of a branch
  below the target that the target lacks (a squash merge holds them): `refused: --ref carries <n> commit(s) of
  <branch> that <target> lacks; nothing published`, exit 1, before the order is checked and before anything moves.
  `fix` now checks its order after the fetch. A fix with its own commits only publishes as before.
- `workbranch`: `merged` refuses a step not done only for a request run in several steps, in the profile's word of
  a step (`has a <unit> not done: its next <unit> is ...`); a request of one step, which `step start` refuses, is
  recorded again.
- The tests of every component keep their git inside their own repositories: each runner and the fixtures of the
  `index` and `workbranch` tests stop git at the folder holding the run's temporary folders
  (`GIT_CEILING_DIRECTORIES`), so a git command in a folder of a run that is no repository fails instead of
  committing into the repository holding `TMPDIR`, and no test reads or writes a global or system git configuration.
  A runner stopped by a signal ends the tests it started before it removes its folder.
