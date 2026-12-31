# publication.py

What it is and why: [./publication/README.md](../../publication/README.md). Its full usage is its `--help`.

## Run it

```sh
P=./publication/publication.py
python3 -I $P status  <repo> --flow <file> [--timeout <s>] [--dry-run]
python3 -I $P prove   <repo> --flow <file> --plan <program> --commit <rev> --base <rev> [--untested] [--dry-run]
python3 -I $P promote <repo> --flow <file> --plan <program> --to <branch> [--ref <rev> [--from <path>]] \
  [--untested] [--close [--close-program <program>]] [--timeout <s>] [--dry-run]
python3 -I $P fix     <repo> --flow <file> --plan <program> --on <branch> --ref <rev> [--from <path>] [--hold-down] \
  [--branch <work branch>] [--carries <series>]... [--untested] [--timeout <s>] [--dry-run]
python3 -I $P down    <repo> --flow <file> [--into <branch> --ref <rev> --plan <program>] [--carries <tag>] \
  [--carries <series>]... [--timeout <s>] [--dry-run]
python3 -I $P check   <repo> --flow <file> --branch <b>=<sha>... [--tag <t>=<sha>...] [--local] [--clean] [--down] \
  [--gone <branch>...] [--pr-branch <b>...] [--timeout <s>] [--dry-run]
python3 -I $P lock    <folder> --what <text> [--session <id>] [--dry-run] -- <command...>
python3 -I $P log     <file> <step> --repo <repo> --run <run> --branch <b> --target <t> --sha <sha> [--dry-run]
python3 -I $P order-check <file> --kind promote|bugfix --target <branch>|--order-target <word>... \
  [--order-work <name>] [--order-max-age <hours>] [--order-hint <text>] [--dry-run]
python3 -I $P adopt   <repo> --flow <file> --branch <name> --at <rev> [--timeout <s>] [--dry-run]
python3 -I $P regularize <repo> --flow <file> --upper <branch> --lower <branch> [--carries <tag>] \
  [--carries <series>]... \
  [--order <file> [--order-max-age <hours>] [--order-hint <text>] [--order-target <word>]... [--order-work <name>]] \
  [--timeout <s>] [--dry-run]
```

`promote`, `fix`, `down`, `prove`, `adopt` and `regularize` also take `[--lock <folder> [--session <id>]]
[--log <file>]` (below); `promote`, `fix` and `down` also take `[--order <file> [--order-max-age <hours>]
[--order-hint <text>] [--order-target <word>]... [--order-work <name>]]`, `[--tag <name>]...`,
`[--tag-message <name>=<text>]...` and `[--pull-request <program> [--who <text>]]` (below); `status`, `promote`,
`fix`, `down`, `check`, `adopt` and `regularize` also take `[--merge-config <file> [--merge-attributes <file>]]`
(below); `promote`, `fix`, `down` and `adopt` also take `[--follow-local]` (below); `fix` and `down` also take
`[--down-program <program>]` (below).

| Command | What it does |
| --- | --- |
| `status` | The remote tip of each branch with its tags, and the ways down pending; reads the remote, fetches nothing |
| `prove` | Runs the plan on `--commit` against `--base` in a temporary worktree and records the result on the commit; with `--untested`, runs nothing and records `untested` (below) |
| `promote` | Moves `--to` to the tip of the branch below it, a fast-forward, with its tag; with `--ref`, the branch below and `--to` together to the caller's version commit (below) |
| `fix` | Moves `--on` to `--ref`, built on its tip, with its tag, and brings it down the chain in the same atomic push; with `--hold-down`, `--on` and its tags only (below) |
| `down` | Brings down what a branch holds and the one below it lacks; with `--into` and `--ref`, a merge a person resolved |
| `check` | The closing check, read only: one `pending:` line per thing missing, then the verdict. `promote`, `fix` and `down` run it at their end (below) |
| `lock` | Runs `<command...>` under the lock of `<folder>`, the same lock `--lock` takes, so another program (the merge into the lowest branch) shares it; the command's exit code passed through, `1` when the lock is held |
| `log` | Appends one step to the log `<file>`: a step this script does not perform (`version`, `close`, `pr`, `recorded`, `deleted`), or any other step |
| `adopt` | Creates on the remote a branch of the chain it lacks, at `--at`, which the branch above it holds, or else the branch below it (below) |
| `regularize` | Ends a way down a person made outside the flow (a squash merge by hand): the descent tag of the version `--upper` carries, on the tip of `--lower`, pushed alone, only when `--lower` holds the changes of `--upper` already (below) |
| `order-check` | Answers whether `<file>` holds an order of `--kind` and `--target` (or of one of `--order-target`, with `--order-work`) that `--order` would accept: exit `0` and `order: <kind> <target> on line <n> of <file>`, the target of the order found, or the refusal and exit `1`; it writes nothing, so a caller checks the order before its own steps (a version commit, a proof) |

| Input | What it is |
| --- | --- |
| `<repo>` | The repository that publishes, an absolute path; nothing is checked out, committed or moved there but its remote-tracking refs, its local tags and the proofs notes ref (with `--follow-local`, its local branches too; with `"remote": null`, its local branches and tags are the ones published, below) |
| `--flow <file>` | The flow, a JSON file, an absolute path (below) |
| `--plan <program>` | The planned proof, an executable, an absolute path: run as `<program> <worktree> <base> <commit>` in a temporary worktree of the commit; exit `0` is a pass, but a plan that leaves a tracked file of the worktree changed fails (below). Its identity is the sha256 of its content: the same program at the proof and at the publish |
| `--ref <rev>` | `promote`: the caller's version commit (below); without it, `promote` moves `--to` alone, as before. `fix`: the fix, built on the tip of `--on`, with no commit of a branch below it that it lacks (below) |
| `--from <path>` | `promote` and `fix`, with `--ref`: a work branch path of the same repository, absolute; `--ref` is read there and its commit fetched into `<repo>` first (below) |
| `--untested` | `prove`: records `untested`, the plan not run; `promote` and `fix`: publish a commit whose last record is `untested` (below); without it, as before |
| `--hold-down` | `fix`: publishes `--on` and its tags only and leaves the way down for a later `down` (below); without it, as before |
| `--timeout <s>` | The time limit of each network call (every `fetch`, `ls-remote` and `push`), in whole seconds from `1`; default `120`. A call that passes it is stopped and the run refused, naming the call. `prove` makes no network call and does not take it |
| `--branch <name>` | `adopt`: the branch of the chain to create, any but the last, given once; `fix`: the work branch of the fix, deleted on the remote once published (below); `check` takes `--branch <b>=<sha>` (below) |
| `--at <rev>` | `adopt`: the commit the branch is created at, a revision of `<repo>` read after the fetch (`origin/main` works) |
| `--lock <folder>` | The lock of the repository, `<folder>/lock` (below); `promote`, `fix`, `down`, `prove`, `adopt` and `regularize` |
| `--session <id>` | The session written in the lock line, one word with no blank; empty when not given; only with `--lock` |
| `--log <file>` | The log of the run, an absolute path, made when missing (below); `promote`, `fix`, `down`, `prove`, `adopt` and `regularize` |
| `--order <file>` | A person's order the publication requires, an absolute path (below); `promote`, `fix`, `down`, `regularize` |
| `--order-max-age <hours>` | The maximum age of an order, a positive number of hours; default `12`; only with `--order` |
| `--order-hint <text>` | Who gives an order and with what command, one line, shown in the refusal; only with `--order` |
| `--order-target <word>` | Repeatable, one word: the order must hold one of these targets instead of the branch the command needs (below); only with `--order`; `order-check` takes it in place of `--target` |
| `--order-work <name>` | One word: the order must name no work or this one (below); only with `--order` |
| `--tag <name>` | `promote`, `fix`, `down`, repeatable: the tags of this publication, given by the caller (below); without it, the tag of the flow's template |
| `--tag-message <name>=<text>` | `promote`, `fix`, `down`, repeatable: the message of the annotated tag `<name>`, one of the `--tag` names, one line (below); without it, the tag's name |
| `--pull-request <program>` | `promote`, `fix`, `down`: an executable, an absolute path, that opens a pull request into a protected branch (below); without it nothing changes |
| `--who <text>` | Who merges the pull requests, one line, in the `next:` line; default `the person`; only with `--pull-request` |
| `--merge-config <file>` | The merge drivers the repository declares, a git config file, an absolute path: every merge the script makes or judges applies them (below); without it, git's own merges with no driver, as before. `prove` merges nothing and does not take it |
| `--merge-attributes <file>` | Only with `--merge-config`: a gitattributes file, an absolute path, of `<pattern> merge=<name>` lines, each name a driver of `--merge-config`, read over the `.gitattributes` of the commit merged into by every merge the script makes or judges (below); without it, the attributes of that commit alone, as before |
| `--carries <tag>` | `down` and `regularize`, with `descent` in the flow: the version tag the way down carries, held by the commit it brings; without it, the newest version tag that commit holds (below) |
| `--carries <series>` | `fix`, `down` and `regularize`, repeatable, with `descent` in the flow: a series (`v`, `vm`) in place of the tag: one descent tag per series carried (below). A tag and a series, or two tags: exit `2` |
| `--upper <branch>`, `--lower <branch>` | `regularize`: two adjacent branches of the chain, `--lower` right below `--upper` (below) |
| `--follow-local` | `promote`, `fix`, `down`, `adopt`: after the push, the local branches and tags follow what was published (below); without it, the local branches are never moved, as before |
| `--close` | `promote --to <the last branch>`: every branch below takes the final commit in the same atomic push (below); without it, nothing changes |
| `--close-program <program>` | With `--close`: an executable, an absolute path, that prints the tree of a close commit (below) |
| `--down-program <program>` | `fix`, `down`: an executable, an absolute path, that decides the version of each step of the way down: its tags, its tree, the lines it says (below); without it, everything as before |
| `--dry-run` | Runs every check and prints what it would publish; fetches, records, pushes and writes nothing (no lock taken, no log line; a held lock still refuses); `check` accepts it and runs as usual |

## A proof not run: --untested

`prove --untested` runs no plan: it records on the commit, in the proofs notes ref, a line with `result` `untested`
(the keys `base`, `commit`, `plan`, `result`, no `exit`), prints
`proof untested: <sha> against <base>, plan <program> (<id>), not run, never counted passed` and exits `0`. An
untested record is never a pass: `promote` and `fix` refuse it as a missing pass (`its last proof untested`, with the
line `an untested record is published only with --untested, never counted passed`), unless they are given `--untested`
for that repository too; then they publish it, printing
`untested, not run: <sha> against <base>, plan <program>; never counted passed`. Only the last record of the plan
against that base counts: a fail recorded after an untested one is refused, `--untested` or not, and a pass is a pass
with or without it. Every `promote` or `fix` command the script prints keeps `--untested`. `down` and the other
commands do not take it.

## A plan that changes the tree

After the plan runs, `prove` reads `git status --short --untracked-files=no` in its temporary worktree: a plan that
leaves a tracked file changed (modified, deleted, staged) is a fail, whatever its exit, recorded with the key
`changed` (the status lines) and printed before the result:

```text
plan changed tracked files in the worktree:
   M billing.conf
proof fail: 3f2a9c1 against 5d6e7f8, plan /srv/plan.sh (1a2b3c4d5e6f), exit 0
```

A file the plan writes that git does not track (an untracked or ignored file: a build output, a cache) is not a
change.

## The tags of the caller

`--tag <name>`, repeatable, on `promote`, `fix` and `down`, gives the tags of the publication: several series in one
publication (`--tag v1.2.0-rc.1 --tag vm1.4.0-rc.1`), each an annotated tag on the commit published (`down`: the
commit of the highest branch it moves), all in its one atomic push with the branches. With `--tag` the changelog is
not read and the flow's templates are not used: the caller names the versions (a candidate heading `## [X.Y.Z-rc.N]`
or a release of several versions is the caller's to tag). Without `--tag` nothing changes.

Each tag is checked before anything moves, here and on the remote (the one `ls-remote` of the run):

| The tag is | Then |
| --- | --- |
| Absent here and on the remote | Made and pushed |
| On another commit, here or on the remote | Refused, exit `1`, nothing moved |
| A lightweight tag, here or on the remote | Refused, exit `1`, nothing moved |
| A tag object that is not that tag on that commit (another name in it), or one here that differs from the remote's | Refused, exit `1`, nothing moved |
| A tag object here already right | Reused: that very object is pushed |
| On the remote on that commit already, annotated | Left out of the push, printed `tag <name> <sha> (already on <remote>)`, logged `tagged` |

The remote refusing any ref of the push refuses all of it (`--atomic`): nothing published, exit `1`. The closing
check checks every tag given, pushed or left out. A tag name given twice, or not a valid tag name, is exit `2`.

`--tag-message <name>=<text>`, repeatable, gives the message of the tag `<name>` the run makes: `<text>`, one line
(`--tag v1.4.7 --tag-message "v1.4.7=v1.4.7: a patch of v1.4.6"` makes `v1.4.7` with the subject
`v1.4.7: a patch of v1.4.6`). A tag with no `--tag-message` has its name as its message, as without the option. A
`<name>` not among the `--tag` names of the run, given twice, or an empty or multi-line `<text>` is exit `2`, nothing
published; a command other than `promote`, `fix` and `down` refuses the option, exit `2`. The checks above are
unchanged: a tag object reused, here or on the remote on that commit, is reused whatever its message. A dry run prints,
under each tag line, the message it would give: `would tag <name> <sha12>: <text>` (a reused tag object: its own
message). A publication left halfway one ref at a time is finished only by the same command, its `--tag-message`
included, and pushes the tag objects it recorded.

## The version commit of the caller

`promote --to <target> --ref <rev>` publishes a version commit its caller made: one commit whose only parent is the
remote tip of the branch below `<target>` (at the last branch, the candidate it promotes), with the subject
`chore(release): <tags>`, the tags of the publication (the `--tag` names, or the flow's tag of `<target>`) in any
order. The branch below and `<target>` move to it together, with the tags, in one atomic push:
`branch developer <old>..<new> (version commit on developer)` and `branch qa <old>..<new> (fast-forward to developer)`.

A version commit fixed before its publication is published with its fixes: `--ref` the last of them, commits of one
parent each in one line on the version commit, with no merge. The version commit under them is the one judged (its
parent, its subject, the cases below), the branches and the tags go to `--ref`, and one line per fix is printed. The
module `version_commit` answers alone which commit that is (`release_chain`) and whether the fixes added an entry to
the version a changelog releases (`require_entries`), for a caller that asks it before publishing.

| The case | Then |
| --- | --- |
| Its parent is not the remote tip of the branch below (another commit, a merge, or a tip it does not hold) | Refused, exit `1`, nothing pushed: why, and the commands that build it again on the tip (a worktree, a `cherry-pick`, `prove`, `promote`); never a forced push |
| `<target>` the last branch, its parent a join of the two remote tips, and `<target>` holds commits the candidate lacks (below) | Published as any version commit, the join line first |
| A join of another shape (another tree, other parents), or a join when the tip of `<target>` is an ancestor of the candidate | Refused, exit `1`, nothing pushed; the second: `a join is only for a <last> that holds commits <below> lacks` |
| `<target>` the last branch, `--ref` a commit in the history of the branch below (not its tip) that holds the tip of `<target>`: a candidate the branch below went past (below) | `<target>` alone moves to it, with its tags; the branch below is not moved, the `kept:` line after the promote line |
| `<target>` the last branch, `--ref` one commit on such a candidate (its only parent), holding the tip of `<target>`, its subject `chore(release): <tags>`: a version commit made on it (below) | As above; the branch below lacks that commit: the close merge with `--close`, else the way down left pending |
| `--ref` the last of fixes in one line on a version commit of any case here | Published at `--ref`, a recorded pass of the plan asked on `--ref` itself: a pass on the version commit, or on an earlier fix, does not count |
| A merge among those commits | Refused as not one commit on the branch below, exit `1`, nothing pushed |
| Its subject is not `chore(release): <tags>` (but a candidate the branch below went past, whose subject is not read) | Refused, exit `1`, nothing pushed |
| A branch or a tag the remote holds at its value already (a run stopped after the push of the branches) | Left out of the push, printed `branch <name> <sha> (already on <remote>)` or `tag ... (already on <remote>)`; only what is missing goes |
| Everything already there | Refused as nothing to promote, exit `1` |

The proof is asked on the commit as for any publication: a recorded pass of the plan against the tip of `<target>`;
with `<target>` at the commit already, a recorded pass of the plan on it against any base. Without `--ref` nothing
changes.

The first production of a last branch that holds commits the candidate lacks (a production that existed before the
flow, a commit made on it alone) goes by a join: the version commit's only parent is a commit `J`, judged after the
fetch, with exactly two parents, the remote tip of the last branch and the remote tip of the branch right below it
(the candidate), in any order, and the tree of the candidate, so what is published is what was homologated; the tip
of the last branch is not an ancestor of the candidate. It prints
`join: <last> <sha> joined to <below> <sha> (a first production: <last> holds commits never homologated)` before the
usual lines, a dry run too, and publishes as any version commit: a fast-forward of the last branch, since `J` holds
its old tip; what the last branch holds of its own is then no way down pending. Everything after is as for any
version commit: the tags, the closing check, the order, the lock, the log, the pull request, the record of a
publication pushed one ref at a time, and `--close`: the branch right below fast-forwards to the version commit, and
a branch further below whose tip is in it but not in the branch above as it was before gets a close commit (a join
holds its commits without their code, below), so its files keep what only the last branch held.

A candidate the branch below went past (the branch below took more commits after the candidate was homologated) is
published on the last branch alone: `promote --to <last> --ref <sha>`, `<sha>` a commit in the history of the remote
tip of the branch below, an ancestor of it and not the tip, that holds the remote tip of the last branch. Any commit
there counts, its subject not read: the candidate itself. The last branch moves to it, a fast-forward, with its tags
(the `--tag` names, or the flow's tag of the last branch for the version of the changelog at `<sha>`); the branch below
is not moved, and the commits it holds after `<sha>` stay there:

```text
promote main: 3f2a9c1 in the history of qa 8d0e4b2, version 1.1.0
kept: qa holds 1 commit after 3f2a9c1d5e6f: they stay out
```

A dry run prints the same lines and moves nothing. The closing check judges the last branch at `<sha>` and the branch
below still holding it. `--close` closes a branch below only where it does not hold the new tip already: the branch
below holds it (`close: qa holds main already`), and so does every branch that holds that branch. A commit that is not
in that history (a side branch), or that does not hold the tip of the last branch (and is no join): refused as above,
nothing pushed. The proof, the lock, the log, the order, the pull request (a merged pull request leaves the branch
below as it is) and the record of a publication pushed one ref at a time are as for any version commit.

The production's version commit is often made on top of that candidate, so it is not in the history of the branch below:
one commit whose only parent is the candidate (in that history, not the tip), holding the tip of the last branch, with
the subject `chore(release): <tags>` of its tags (judged as on any version commit), takes the same path; any other
commit on the candidate is refused as above. The promote line names the candidate (`promote main: <sha> on <candidate>
in the history of qa <tip>, version 1.1.0`) and `kept:` counts the commits after the candidate. The branch below lacks
the version commit then. With `--close` (as a production passes it) it gets the close merge of the last branch (`branch
qa <old>..<new> (merge of main)`), the branches under it follow, and the closing check judges every branch holding the
new tip. Without `--close`, the closing check judges the last branch at `<sha>` and the branch below holding the
candidate, and leaves the way down out: `way down left: main holds 1 commit qa lacks: <the down command>`; `status`
names it as pending, and the next promotion is refused until it comes down. A commit two commits past the candidate, or
on a side branch: refused as above.

`--from <path>`, on `promote` and `fix` with `--ref`: `--ref` is read in that path (a work branch path of the same
repository) and its commit fetched from it into `<repo>`, a local fetch through the same time limit as every network
call, printed `fetched <sha> from <path>`; nothing is fetched when `<repo>` holds it already. A dry run fetches nothing:
a commit `<repo>` lacks is then exit `2`, with the fetch to run. The proof needs the commit in `<repo>`: a first run
fetches it and is refused for its missing proof, with the `prove` command; then it publishes.

## A ref that carries another branch's work

`fix` and `down --into` refuse a `--ref` that holds commits of a branch below the target on the chain (`--on` of a
fix, `--into` of a way down) that the target lacks, exit `1`, nothing published:

```text
refused: --ref carries 1 commit of developer that main lacks; nothing published
  build --ref on origin/main (5d6e7f8) with its own commits only, prove it and run fix again
```

| The case | Then |
| --- | --- |
| A fix of `main` built on its tip with a `developer` commit merged in | Refused |
| A fix of `main` with its own commits only | Published, as before |
| A commit of the branch below that the target took by a squash merge (`took`) | Not lacked: no refusal for it |
| `down --into <b>`: commits of the branches above `<b>` (the branch above it must be held, as before) | Not counted |
| The rerun of a `fix --pull-request` with its side branches on the remote (a branch below that merged one by a merge commit holds the fix) | Not checked again: the first run checked it, and the side branches are judged as below |
| `down --into <b>`: commits of a branch below `<b>` that `<b>` lacks | Refused |
| `--ref` the target holds already (a run resumed from the log, a merged pull request) | Not checked |

The branch named is the lowest of the chain that holds such commits, with their count. The check reads the remote
tips after the fetch (a dry run, those of the repository) and runs before the order of `--order` is checked and
before anything moves or is logged, so a refused `--ref` leaves the order unspent and the remote untouched.

## A fix held above: --hold-down

`fix ... --hold-down` publishes `--on` and its tags only, in one atomic push, and leaves the way down for a later
`down`. Everything else is as `fix`: the order, the proof, the lock, the log, `--tag`, `--ref` and `--from`,
`--pull-request` and the time limits. After the push it prints the way down it leaves and the command that clears it,
the `--log` and `--order` of the run kept, then exits `0`:

```text
branch main 1a2b3c4..5d6e7f8 (fix)
tag v1.2.1 5d6e7f8
pending: main holds 1 commit qa lacks
next: the way down is held (--hold-down); bring it down with:
  python3 -I ./publication/publication.py down /srv/acme --flow /srv/acme-flow.json --log /srv/logs/acme.log
published: 1 branch and 1 tag to origin in one atomic push
closing check: passed
```

`status` then says `way down: pending`. The closing check leaves the way down out (as `adopt` does), and the order of
`--order` stays unspent: the `down` that brings the fix down spends it (`down` finds the fix in the log, as for a fix
whose way down conflicts). A run resumed from the log (its tag missing) leaves the order unspent too. Until that
`down`, a `promote` or another `fix` is refused while the way down is pending, as always. Only `fix` takes the option.

## The work branch of a fix: --branch

`fix ... --branch <work branch>` deletes the branch the fix came from on the remote once the fix is published: after
the push, or, by `--pull-request`, after the merge, on the rerun that completes the publication (a run resumed from
the log, its tag missing, too). The deletion is a plain push, never forced, made only when the remote `--on` holds
the published commit; it is logged as the step `deleted`, and the closing check checks the branch gone, as
`check --gone` does:

```text
branch main 1a2b3c4..5d6e7f8 (fix)
tag v1.2.1 5d6e7f8
deleted: work branch fix/billing-api
published: 1 branch and 1 tag to origin in one atomic push
closing check: passed
```

| Case | What it prints |
| --- | --- |
| The branch deleted | `deleted: work branch <work>`, the step `deleted` in the log |
| The branch already gone from the remote | `already gone from the remote: <work>`, nothing else |
| The remote `--on` not holding the published commit | `attention: <on> of the remote does not show <sha12>: <work> stays on the remote` on stderr, the exit unchanged |
| The remote kept the branch (its push refused) | an `attention:` line; the closing check names it still on the remote, exit `1` |
| `--dry-run` | `would delete: work branch <work>`; nothing deleted |
| A flow with no remote | `no remote: nothing to delete for the work branch <work>` |

`--branch` is given once and never names a branch of the chain or a tag (one of the repository or of the remote, or a
name a tag or descent template of the flow makes): a usage error, exit `2`, nothing published. The record of a
publication pushed one ref at a time names it, so only the same command finishes it. Everything else is as `fix`:
the order, the proof, the lock, the log, `--tag`, `--ref` and `--from`, `--hold-down`, `--down-program` and the
time limits. Without it, `fix` deletes nothing, as before.

## The version of each step of a way down: --down-program

`fix ... --down-program <program>` and `down ... --down-program <program>` let a program of the caller decide the
version of each step of the way down: each branch that gets a new tip, a step resolved with `down --into <b> --ref
<rev>` among them. After the step's fast-forward or merge is made (by the drivers of `--merge-config` too) and before
anything is pushed, the program runs within `--timeout`, with the objects of a dry run's temporary folder in its
environment:

```text
<program> --repo <repo> --branch <branch> --commit <sha> [--carries <tag>]...
```

`--carries` lists the version tags the step carries. The first step: the version tags of the fix's own tags (its
`--tag`, else the flow's template); for `down`, the newest version tag of each series (`v`, `vm`: the part of the name
before `X.Y.Z`) the commit it brings holds. A next step: the version tags the step above got from the program, else
what that step carried. The program prints one JSON object on stdout, each key optional:

```json
{"tags": [{"name": "v1.4.8-rc.1", "message": "v1.4.8-rc.1: includes the fix v1.4.7"}], "tree": null,
 "say": ["qa takes v1.4.8-rc.1"]}
```

| Key | What it does |
| --- | --- |
| `say` | Each line printed as given |
| `tree` | A tree id of the repository: when it is not the tree of the step's commit, the commit is made with it instead. A merge, or a resolved commit, keeps its parents and its message; a fast-forward becomes one commit on top of the tip it took, its message the first line of `say` or `chore(release): the version of <branch>`. The branch line ends with `, its version decided`, and the step below is built on that commit: a step below that fast-forwards onto it takes that commit as it is, the program not run for it, no commit of its own on top |
| `tags` | Annotated tags on the step's final commit, each with its message (none: its name), carried to the next step |

An empty object changes nothing. The tags and commits it gives go in the same atomic push as the rest, and in the
record of a publication pushed one ref at a time, whose identity names the program: the record keeps the program's
answers too, so a rerun runs the program for no step the record holds (it cannot give other names), matches the
commits it makes again by tree and parents and pushes the recorded tag objects. A step that goes by pull request
(`--pull-request`) keeps its answer, by its side branch, in `publication-pending/` of the repository's git folder, and
its side branch carries the commit made with its tree: the same command run again after the merge makes its tags on
the commit the branch took (the merge commit, the fast-forward or the squash commit), asks the program nothing for that
step and carries them to the step below as usual; the answer is removed once the publication is complete. Each tag
is checked as any `--tag` (one on another commit refuses; a name the publication makes already refuses), the closing
check checks it, and a dry run prints it, `would tag <name> <sha12>: <message>`, its commits shown as `version`. With
`descent` in the flow, the descent tag of the lowest branch carries the version tag the step above it took from the
program, when it took one. Every `fix` or `down` command the script prints keeps the option.

A program that exits non-zero, prints no such object, or a tree that is not one is refused, exit `1`, nothing
published: `refused: the version of <branch> on the way down could not be decided: <its first line of stderr>`.
With the flow `developer`, `qa`, `main`, `main` at `v1.4.6` and `qa` at `v1.4.7-rc.2`:

```sh
python3 -I $P fix /srv/acme --flow /srv/acme-flow.json --plan /srv/plan.sh --on main --ref fix/billing-api \
  --tag v1.4.7 --down-program /srv/bin/down-version.sh
```

pushes, in one atomic push, `main` with `v1.4.7`, `qa`'s merge of `main` with the program's `v1.4.8-rc.1` (it saw
`--carries v1.4.7`), and `developer`'s merge of `qa` with the program's tree (it saw `--carries v1.4.8-rc.1`); with
`"descent": "down/{tag}"`, `down/v1.4.8-rc.1` on `developer`. Without the option, everything as before.

## The merge drivers of the repository: --merge-config

A way down merges with `git merge-tree --write-tree`, from git objects alone, with no worktree: a merge driver the
repository declares in its own git config is not applied, so a changelog changed on both branches conflicts.
`--merge-config <file>` gives the drivers: a git config file holding only `merge.<name>.name` and
`merge.<name>.driver` lines, every name with its driver (any other key, a name with no driver or a file with no driver
is a usage error, exit `2`; an `include` is not read):

```ini
[merge "changelog"]
  name = keep both sides of the changelog
  driver = git merge-file --union %A %O %B
```

Every merge the script makes or judges applies them: the merge commit of a way down (`fix`, `down`), and the merges
that judge a squash merge (a branch that took a commit by a squash merge holds it), in `status`, the ways down pending,
the refusal of a `--ref` that carries another branch's work and the closing check. The attributes (`.gitattributes`,
`<path> merge=<name>`) are read from the commit merged into: the tip of the branch taking the way down, the parent of
a squash merge; never from a worktree. A driver runs as git runs it (`%O %A %B %L %P`), in the folder of `<repo>`; one
that fails, or that leaves conflict markers and exits non-zero, is a conflict as any other: the way down stops there,
as today. Every command the script prints for the person (the `down` after a conflict or after `--hold-down`) keeps
the option; the `prove` it prints does not take it. It needs git 2.40 or later (`--attr-source`); an older git is a
usage error, exit `2`.

`--merge-attributes <file>`, only with `--merge-config`, gives the attributes from the caller, for a repository whose
`.gitattributes` names no driver: a gitattributes file of `<pattern> merge=<name>` lines, each name a driver
`--merge-config` sets.

```text
CHANGELOG.md merge=changelog
```

A line of another shape (a blank line, a comment, another attribute, a macro) or a name no driver of `--merge-config`
sets is a usage error, exit `2`, nothing done. Every merge the script makes or judges (the same merges as above, a dry
run too) reads its lines over the `.gitattributes` of the commit merged into: as the last lines of that commit's
`.gitattributes` at the root, so they win over every line there, while a `.gitattributes` of a subfolder still decides
for the paths below it. The script makes that attributes tree from the commit's tree in an object folder of its own,
removed at the end, and gives it to git with `--attr-source` (`core.attributesFile` was left out: git reads it below
the `.gitattributes` of the tree, so a line there would win over the caller's). Nothing is written in the repository,
its objects or its config. Every command the script prints for the person keeps the option, and it is part of the
identity of the record of a publication one ref at a time (a rerun without it, or with another file, is refused).
Without it, the attributes of the commit merged into alone, as before.

## The local branches: --follow-local

A publication moves the remote, the remote-tracking refs and the local tags it pushed, never a local branch: after it,
the local `developer` of the person who published lags behind `origin/developer`. With `--follow-local`, at the end
of the publication (before the closing check, after the `published:` line), each local branch it published is
brought to the commit the remote holds now:

| The local branch | What happens | What it prints |
| --- | --- | --- |
| Absent | Created at the commit (`update-ref`, which must find it absent) | `local <b> created at <sha>` |
| At the commit already | Nothing | `local <b> <sha> (already there)` |
| An ancestor of it, checked out in a worktree of `<repo>` | `git merge --ff-only` in that worktree | `local <b> <old>..<new> (fast-forward, in <path>)` |
| An ancestor of it, not checked out | `update-ref` with its old value, so a branch moved meanwhile is not overwritten | `local <b> <old>..<new> (fast-forward)` |
| Holding commits the remote lacks | Nothing: left as it is | `attention: local <b> (<sha>) holds <n> commits <remote>/<b> lacks: left as it is`, with the `log` that shows them |
| A fast-forward or a move that fails (uncommitted changes it would touch, a branch moved meanwhile) | Nothing: left as it is | `attention: local <b> (<sha>) was not moved to <sha>: <git's message>`, with the command to run once it can move |

Each tag of the publication absent here is fetched from the remote (`refs/tags/<name>`, within `--timeout`; a tag
pushed by the run is written here already) and printed `local tag <name> <sha> (fetched)`; a local tag on another
commit, or a fetch that fails, is an `attention:` line with the commands for the person. Every `attention:` line goes
to stderr and is never fatal: the exit code stays the closing check's. A dry run says what it would do (`would be
created`, `would be moved`, `would follow <remote>/<b>` for a merge the publication makes at its push). Every command
the script prints for the person (`down` after a conflict, a `--hold-down`) keeps the option. A flow whose remote is
null (no remote: the publication moves the local branches itself) leaves it nothing more to do.

A `promote` with nothing to push, the remote holding the promotion already (`<target>` at the tip below, or with
`--ref` both branches and the tags at the commit), prints `nothing to push: <remote> holds the promotion already
(<sha>); the local refs follow it` and, with `--follow-local`, brings the local branch below `<target>` and `<target>`
to the remote the same way (`local qa <old>..<new> (fast-forward)`), with the tags the remote holds on that commit,
exit `0`, in place of `nothing to promote` (which stays the refusal without the option).

## The close of a production: --close

`promote --to <last> ... --close` closes the cycle after a production: in the publication's one atomic push, every
branch below the last closes onto `<onto>`, the new tip of the branch right above it. The branch right under the last
closes onto the final commit, the commit the last branch holds after the publication (the tip of the branch below
it, or the version commit of `--ref`); the next one down onto that branch's new tip (its close commit, or the final
when it fast-forwarded), and so on; a branch whose branch above was left to a person by a conflict closes onto the
final. From the top of the chain down, each branch below:

| The branch | What happens | What it prints |
| --- | --- | --- |
| Holds `<onto>` already | Nothing | `close: <b> holds <last> already (<sha>)` |
| Holds nothing of its own (an ancestor of `<onto>`; below the branch right under the last, also of the branch above it as it was before the publication) | A fast-forward to `<onto>` | `branch <b> <old>..<new> (fast-forward to <last>)` |
| Below the branch right under the last, an ancestor of the final but not of the branch above as it was: a join took its tip as a parent and kept another tree | A close commit, its parents the branch tip and `<onto>`, its tree the one `--close-program` prints, or with no program the tree of its tip, so its work stays | `branch <b> <old>..<new> (close of <last>: a join holds its commits without their code)` |
| Holds work of its own, with `--close-program` | A close commit, its parents the branch tip and `<onto>`, its tree the one the program prints | `branch <b> <old>..<new> (close of <last>)` |
| Holds work of its own, no program | The merge of `<onto>` a way down makes (`git merge-tree`, the drivers of `--merge-config` applied) | `branch <b> <old>..<new> (merge of <last>)` |
| The merge conflicts | The branch is left as it is; the publication and every other close go in the push all the same; then the commands for a person (below), exit `1` | `pending: <b> cannot take <last> (<sha>) without a person: conflict in <paths>` |

The fixes the final holds over its version commit (made inside the promotion) reach every branch: a fast-forward and a
merge take them with the final, and before a close commit they are merged into the branch tip, their changes to the
changelog left to the program; `<branch tip>` is then that commit. A fix that conflicts with the work of the branch
leaves the branch to a person, as a merge that conflicts. This merge needs git 2.40 or newer.

The program is run as `<program> <repo> <branch tip> <final>`, within `--timeout`, before anything moves; it prints the
id of a tree of the repository on stdout (its stderr shown), exit `0`. What a close needs is named before anything
moves: a program that fails (a lockfile or a file it asks for is missing) is refused, exit `1`, its output shown and
nothing published; one that prints no tree of the repository is refused the same way; a lock held by a live process
(`--lock`) refuses the run before anything, as always.

After a conflict, the production and the closes that merge cleanly are published in the one atomic push; the branch
whose close conflicts keeps its tip. Its `pending:` line comes after the publication's lines, then the commands for a
person: resolve the merge in a worktree (`git worktree add --detach <path> <tip>`, `git merge <final>`), `prove` the
merge and bring it down with `down --into <b> --ref <merge>`, the `--log`, `--order` and `--merge-config` of the run
kept (with several, the commands are for the highest; `down` run again then brings the others down or names their
conflict). The closing check names the way down left (`pending: a way down: ...`) and fails: exit `1`, the order of
`--order` unspent. The same command run again with nothing else to publish prints the conflict and
`nothing published: nothing left to publish but the close of <remote>/<b>, which waits for a person`, exit `1`, with
`--ref` or without.

The branches the close moves are in the closing check (with no way down pending) and in `--follow-local`; each is
logged as the step `close` (branch: the last branch). The same command run again, with everything published and
closed, prints `already closed: every branch below <last> holds <sha>` and exits `0`; a run that published without
the close (or stopped) closes then: with the last branch at the commit it would take already (`--ref`, or without it
the tip of the branch below), only the ways down the close leaves count as pending. A dry run makes its commits in a
temporary object folder and shows `close` or `merge` for their ids. With pull requests (`--pull-request`), the close
goes with the rest of the publication once they are merged; a close into a protected branch goes by a pull request of
its own, as any branch the publication moves. Without `--close` nothing changes: `promote --to <last> --ref` still
leaves the branches below without the version commit, and its closing check names that way down.

## A protected branch: the pull request

`--pull-request <program>`, on `promote`, `fix` and `down`, publishes to a branch the remote protects. Without it a
refused push stays a refusal, exit `1`, as before.

| The case | Then |
| --- | --- |
| The atomic push is refused and a branch's line is `[remote rejected]` with a reason of its own (the other refs give the atomic failure) | That branch is protected: nothing is published. The commit it was to take is pushed to the side branch `<command>-<branch>/<tag or short sha>` (a plain push), the program is run for it, and the run ends with `pending: pull request <side branch> -> <branch>`, exit `0`. Nothing is tagged; the order of `--order` stays unspent |
| The remote declines the whole push (a hook): every ref, the tags too, is `[remote rejected]` with one same reason, the protected branch named only in a `remote:` line | The branch its `remote:` lines name as `refs/heads/<branch>` is protected, else the last branch of the chain, with that reason (`protected: origin/main (pre-receive hook declined)`), and takes the route above, nothing tagged before its merge; the other branches are not pushed, and the rerun after the merge pushes them directly (a fix on main: main by pull request, then qa and developer) |
| `fix`, the protected branch a step of the way down below `--on`, not `--on` itself (either case above) | Published anyway, in one new atomic push: `--on` at `--ref` with its tags and each step above the protected branch with its descent tags; the protected branch and every branch below it are held, as by `--hold-down` (`pending:` lines, the order unspent, the fix not done), with no side branch and no pull request; `next:` names `down ... --pull-request`, which takes the protected step by its own pull request |
| `fix`, run again once the pull request of `--on` merged, a branch of the way down below `--on` refused as protected that no pull request took | The same rule: the tags of `--on` and each step above the protected branch in one new atomic push; the protected branch and every branch below it held (`protected:` and `pending:` lines, `next:` naming `down ... --pull-request`, the order unspent, the fix not done), with no side branch and no pull request for it in this call; the side branch of `--on` is deleted and so is the work branch of `--branch`, `--on` holding the fix. A branch a pull request already took keeps the route above |
| A branch of the remote named like a side branch that this script did not make (a fix work branch `fix-qa/<slug>`) | Never read as a pull request: only the side branches the script recorded as it pushed them (`publication-sides/` in the repository's git folder, removed once deleted) and those a `pr` step of `--log` names count |
| A tag of the push gives a reason of its own (the refs giving different reasons), or no branch does | Not a protection: refused, exit `1`, as without the option |
| `promote`, the target took its last commits by a squash merge (no fast-forward reaches it) | The same route at once: `protected: <remote>/<branch> (not a fast-forward: ...)`; the proof asked is against the merge base of the target and the commit, since the target is not its ancestor |
| The same command again, a side branch whose branch tip is one of its ancestors (even at the same tree, as a way down that changes no file makes), or holds neither its commit nor its tree but is held by it | Still open: `pending:` again, exit `0`; the program is not run again |
| The same command again, every side branch merged: the branch tip is its commit, or has its tree and is not one of its ancestors (a merge, or a squash merge) | `merged: pull request <side> -> <branch> (<tip>)`; the rest of the publication goes in one atomic push: the branches no pull request took (the version commit's branch below, the fix on `--on`, the way down from the merged tips) and every tag, on the commit the branch holds now. A promotion merged by a merge commit (the tip is not the side branch's commit) brings that tip down to the branches below in the same push (`--close`: the close does), so no way down is left; a squash merge or a fast-forward leaves none. Then the side branches are deleted (a plain push; `deleted: side branch <name>`, the step `deleted` in the log), the closing check checks them gone, and the order is spent |
| The same command again with `--ref` (`promote`, `fix`), a merged side branch made for another `--ref` (an earlier publication not completed: its commit does not hold this `--ref`) | Refused, exit `1`, nothing published, the order unspent: `refused: the pull request <side> -> <branch> merged is of an earlier publication, not of --ref <sha>`, with the command that completes it (its `--ref`; the `--on` of a `fix`, the `--to` of a `promote`, of that publication: the run of the log's `pr` step of that side branch, else the branch the merges of its commit came from, else the side branch's own branch above the first, else this run's; the `--pull-request`, `--who`, `--log` and `--order` of the run, and for `promote` its `--close` and `--close-program` when that `--to` is the last branch). This `--ref` is published after it |
| The same command again, a branch at another tree | Refused, exit `1`, nothing published: the commands to settle it are given |

The same command run again looks for the side branches of every branch it can move: `promote`, `--to` and every
branch below it (the version commit's branch below, the way down of a merge commit, the close); `fix`, `--on` and every
branch below it; `down`, every branch but the last. A pull request of a branch below still open keeps the run pending
(nothing published, the program not run again, exit `0`); once merged, that branch keeps the commit it merged, and its
side branch is deleted with the others.

The program is run as `<program> <repo> <side branch> <branch> <title>`, the title
`<run>: <branch> to <sha> [<tags>]`, through the same time limit as every network call; exit `0` is opened (the step
`pr` in the log), its output goes to stderr. One that fails is a refusal, exit `1`, its side branch left on the remote
to open the pull request by hand. A branch the publication would move that the rerun finds protected too goes by the
same route. A dry run pushes nothing and runs no program: it prints `would open: pull request ...`.

Every judgment of a way down (`status`, `down`, the way down of a `fix`, `check --down`) counts a branch that took a
commit by a squash merge as holding it: a commit on its first-parent line whose tree is the merge of that commit into
its parent. With `descent` in the flow, a squash merge counts only by its descent tag (`The end of a way down`): the
way down of a pull request merged by a squash makes it.

## The closing check

`check` reads the remote once (`ls-remote`, within `--timeout`), fetches nothing and writes nothing. Each option
names what must hold; each thing that does not is one `pending: <what>` line, in the order of the options below:

| Option | Pending when |
| --- | --- |
| `--branch <b>=<sha>` (repeatable, at least one) | The commit is not on the remote branch `b` (its tip or one of its ancestors), the remote has no branch `b`, or its tip is not in the repository to tell |
| `--tag <t>=<sha>` (repeatable) | The tag is absent from the remote, or on another commit |
| `--down` | A way down is pending on the remote, as `status` says |
| `--gone <branch>` (repeatable) | The branch is still on the remote |
| `--pr-branch <b>` (repeatable) | The pull-request branch is still on the remote |
| `--local` | A `--branch` commit is not on the local branch `b`, or there is no local branch `b` |
| `--clean` | A change not committed in the working tree of `<repo>`, untracked files included: one line per path |

A remote that cannot be read (an error, or a call past `--timeout`) is its own pending line, and the checks of the
remote are left out. Then `closing check: passed`, exit `0`, or `closing check: failed (<n> pending)`, exit `1`.

At the end of `promote`, `fix` and `down` the same check runs on what the command published: its branches, its
tags and, but after a way down stopped by a conflict, no way down pending. Its lines follow the `published:` line,
the verdict last (but the `order spent:` line of `--order`). A check that fails there makes the command exit `1` after
the publication; nothing is undone. A dry run and a run that published nothing do not run it.

## The lock

`--lock <folder>` takes the lock of the repository before anything runs: the folder `<folder>/lock`, made with
`mkdir` (atomic), holding the file `owner` with one line:

```text
pid=<n> host=<name> session=<id> what=<text> since=<ISO time>
```

`what` is `publication <command> <target>` (`publication promote qa`, `publication fix main`, `publication down`), or
the `--what` of `lock`; `since` is UTC. The folder `<folder>` must exist.

| The lock is | Then |
| --- | --- |
| Free | Taken, and released at the end, whatever the exit (a refusal, an error, `SIGTERM`, `SIGHUP`) |
| Held by a live process (its pid exists on this host), or held on another host, which cannot be told | Exit `1`, nothing done: `refused: <what> is running in <repository> since <time> (pid <n>)` (`lock` names its `<folder>`) |
| Held by a process that is gone (same host, the pid absent) | Taken over: moved aside atomically and removed, with the stderr line `attention: the lock of <repository> was held by <what> since <time> (pid <n>), a process that is gone: taken over` |
| A folder with no readable line (a run taking it, or one stopped while taking it) | Exit `1`, with the command that removes it when no run is going |

A run over several repositories takes one lock per repository, all before anything moves, through the same helper;
a refused one releases those taken. A lock whose pid a new process reuses reads as live: remove it by hand.

## The log

`--log <file>` appends one JSON line, keys sorted, per step done: `branch`, `repo` (the repository), `run` (the run:
`promote <to>`, `fix <on>`, `down`, `prove`), `sha`, `step` and `target`. Nothing of the clock is in it.

| Step | Written by | `branch`, `target`, `sha` |
| --- | --- | --- |
| `tested` | `promote`, `fix`, `down --into`, `prove` (a pass), when the recorded proof is found | where it comes from, the branch it goes to, the commit |
| `pushed` | `promote`, `fix`, `down`, right after the remote took the push | where it comes from (the `--ref` of a fix, the branch above for a way down), the branch moved, its new commit |
| `tagged` | the same, after `pushed` | where it comes from, the tag, its commit |
| `close` | `promote --close`, after `pushed` and `tagged`, for each branch the close moved | the last branch, the branch moved, its new commit |
| `version`, `pr`, `recorded`, `deleted` | a caller, with the `log` command (`close` too, for a close made by the caller) | as the caller gives them |

With the log, the same command resumes the run it holds:

- `promote` and `fix` whose last `pushed` of their target has no `tagged` after it (the tag a branch takes, or the
  tags of `--tag`): the
  target must still be at the logged commit, and the run must hold a `tested` step of it; then only the tag is
  pushed (`resume <run>: ...`, `published: 0 branches and 1 tag`), or logged when the remote has it already. A
  target that moved is refused: `refused: <remote>/<target> is at <sha>, no longer at <sha> that <run> pushed in the
  log <file>`. A `fix` resumes when its `--ref` is the logged branch, even gone, or the logged commit. With
  `--tag`, the line reads `resume <run>: <target> <sha> pushed, its tag missing, tags <names>`: each tag is checked as
  above, a tag the remote already holds on that commit is logged and not pushed again, the others are pushed.
- `fix` whose push is not in the log (a stop right after the push, before its step was written, or the same commit
  pushed by hand): when its `--ref` is the tip of `--on` on the remote already, the run holds a `tested` step of it
  and a tag of `--tag` is not on the remote at it, the `pushed` step is logged and the run resumes as above. Otherwise
  a `--ref` at the tip is `refused: nothing to fix`.
- `down` finds the last fix of the log whose way down is pending, even when its fix branch and paths are closed, and
  prints `fix <on>: <branch> <sha>, from the log, its way down pending`; its steps go in that fix's run. A target that
  no longer holds the fix's commit is refused.

## The order

`--order <file>` makes the publication require a person's order. The file, given by its path and never derived, holds
one JSON object per line:

```text
{"kind": "promote", "target": "qa", "at": "2026-12-14T09:30:00Z"}
{"spent": 1, "by": "publication promote qa: qa 1a2b3c4 v1.2.0-rc.1"}
```

An order has a `kind` (`promote` or `bugfix`), a `target` (a branch) and `at`, an ISO time (a time with no offset is
UTC); a spent line names the line number of the order it spends and what published it. Other lines are skipped.

| Command | The order it needs |
| --- | --- |
| `promote --to <b>` | kind `promote`, target `<b>` |
| `fix --on <b>` | kind `bugfix`, target `<b>` |
| `down` | kind `bugfix`, target the branch whose way down it brings: the fix of the log when there is one, otherwise the highest branch that holds commits the one below it lacks |

The newest order of its kind and target counts when it is younger than `--order-max-age` (and not dated more than five
minutes ahead) and no spent line names it. Otherwise the command is refused before anything is published, exit `1`
(`promote` before anything is fetched; `fix` and `down` after the fetch, so `fix` first refuses a `--ref` that
carries another branch's work, above):

```text
refused: no order <kind> <target> in <file> (<--order-hint>)
  <why: the file does not exist | none was given | the order on line <n> is spent | ... is older than <h> hours>
```

The order is spent, a spent line appended and `order spent: line <n> of <file>` printed after the closing check, only
when the publication pushed and its closing check passed. A refusal, a failed proof, a failed closing check, a
publication that had nothing to do, a dry run, a way down or a close stopped by a conflict leave it unspent; a `fix`
whose way down conflicts leaves it unspent too, so the `down` that finishes that fix is given the same order. Without
`--order` nothing is asked and nothing changes. `adopt` does not take `--order`: where a branch is created is its
caller's choice, and it publishes no version.

A target that is no branch, and the work an order covers:

```text
{"kind": "bugfix", "target": "merge", "work": "2026-12-05-total-cents", "at": "2026-12-14T09:30:00Z"}
```

`--order-target <word>`, repeatable, makes the order hold one of these words as its target instead of the branch the
command needs: `merge`, one order for every command of one fix whatever its branch; `qa`, `main` and `merge` together,
a command any of them allows. `--order-work <name>` makes it name no work or `<name>`; without it, the `work` of a line
is ignored. With either option, the newest order of the kind is the one judged, whatever its target: its target must be
one of the words (none given: the branch), then its work none or `<name>`, then it must be young enough and not spent.
A newer order of another target replaces an older valid one, and a spent or old newest order is not passed over for an
older one. Refused, exit `1`, nothing published, the order unspent:

```text
refused: the order on line <n> is for <target>, not <word> (<--order-hint>)
refused: the order on line <n> names the work <other>, not <name> (<--order-hint>)
```

Spending is unchanged. Without both options, everything as above. Every command printed for a person that keeps
`--order` keeps them too, and they are part of the identity of a publication left halfway one ref at a time: a rerun
with other ones is refused, naming the command that finishes it.

The flow file:

```json
{"remote": "origin", "branches": ["developer", "qa", "main"],
 "tags": {"qa": "v{version}-rc.{n}", "main": "v{version}"},
 "changelog": "CHANGELOG.md", "proofs": "refs/notes/proofs"}
```

| Key | What it is |
| --- | --- |
| `remote` | The remote it publishes to, or `null` for a repository with no remote (below) |
| `branches` | The chain, lowest first: each branch is promoted from the one below it |
| `tags` | The tag template of a publication on a branch: `{version}` from the changelog, `{n}` the next number of that version on the remote. A branch with no template gets no tag. The last branch's template, with no `{n}`, names the released versions |
| `changelog` | Its path in the repository, read at the commit published: its first `## X.Y.Z` heading (`## [X.Y.Z]`, `## vX.Y.Z` too) |
| `proofs` | The notes ref where `prove` records, one JSON line per proof: `base`, `commit`, `exit`, `plan`, `result` (`pass`, `fail`, or `untested` with no `exit`), and `changed` when the plan changed tracked files |

## A repository with no remote: "remote": null

With `"remote": null` in the flow file, the repository's own local branches and tags are the published ones: every
command reads them where it would read the remote (no `fetch`, no `ls-remote`, no network call, so `--timeout` has
nothing to limit), and every line names them `local` in place of the remote (`remote: local`, `local/main`,
`published: 3 branches and 1 tag to local in one atomic push`). The checks are the same: the order, the proof, the
version, the tags, a `--ref` carrying another branch's work, a way down pending, the closing check.

| What the push would do | What it does with no remote |
| --- | --- |
| The atomic push of the branches and the tags, the moves of `--close` among them | Each ref moved by its own command, in the same order, the branches first: `git update-ref refs/heads/<b> <new> <old>` per branch (its old value a lease: a branch moved meanwhile fails it), then `git update-ref refs/tags/<name> <object> ''` per tag (it must be absent). When one fails, the ones already moved are put back, in reverse order (`git update-ref refs/heads/<b> <old> <new>`, `git update-ref -d refs/tags/<name> <object>`), and the run is refused as `refused: local rejected the push: nothing published (the push is atomic)` with git's lines of the command that failed; a ref that cannot be put back is named, `left moved: <ref>; put it back with git -C <repo> update-ref ...`, under `refused: local rejected the push, and <n> refs it moved could not be put back` |
| `adopt`'s push of a creation | `git update-ref refs/heads/<b> <sha> ''`: the branch must be absent |
| The command printed for a forced push | `git -C <repo> update-ref refs/heads/<b> <new> <old>`, for the person to run |
| The fetch after the push | None |

A branch it moves that is checked out in a worktree of `<repo>` (its own working tree among them) is refused while that
worktree holds a change not committed, untracked files included (`refused: <b> is checked out in <path> with changes
not committed: nothing published`, with its `status` lines), nothing moved; a clean one gets its files brought from the
old commit to the new one once every ref has moved (`git read-tree -u -m <old> <new>` there), as a push to a checked-out
branch with `updateInstead` does; one that fails is an `attention:` line on stderr, the publication done.
`--pull-request` needs a remote (exit `2`); `--follow-local` has nothing more to do and prints nothing. A flow with a
remote works as before.

## The end of a way down: descent tags

The flow file may hold `"descent"`, a template with `{tag}` once and a prefix or a suffix (`"down/{tag}"`); `{tag}`
is the version tag a way down carries (`down/v1.4.8-rc.1` for `v1.4.8-rc.1`). A version tag, here, is a tag whose
name holds a version `X.Y.Z` and that is no descent tag, of any series (`v1.4.8-rc.1`, `vm1.5.0`). A descent tag is
never a version: the reading of versions (the changelog's version against the released ones, the next `{n}` of a
candidate) leaves it out. Without the key, everything is as before.

With it, every judgment of a way down (`status`, `down`, the way down of `fix`, `check --down`, `adopt`, and the
refusal of a promotion or a fix while a way down is pending, and the close of `--close`) counts `<lower>` as holding
`<upper>` only when:

- the tip of `<upper>` is an ancestor of `<lower>`; or
- `<lower>` holds, by ancestry, the descent tag of the newest version tag `<upper>` holds, or of another version tag
  on that same commit (several series may tag one commit). A descent tag `<upper>` holds reads as the version it
  names; a version tag on the same commit wins.

A squash merge with no descent tag no longer counts: `status` says `way down: pending`. A promotion makes no descent
tag: a promotion to the last branch merged by a squash is settled by the close of `promote --close` (each branch
below closes onto the new tip of the branch above it, the one right under the last onto the final, so each holds the
one above by ancestry); without `--close`, the way down stays pending
and the closing check fails.

What makes a descent tag:

| The case | The descent tag |
| --- | --- |
| A way down into the lowest branch of the chain (`down`, `down --into`, and the way down of `fix` in the fix's own push) | Of the version it carries, on the commit that branch takes, annotated `<descent>: the way down of <version> into <branch>`, in the same push as the branch |
| A way down whose pull request (`--pull-request`, a protected branch) was merged by a squash | On the commit the branch took, annotated `<descent>: the way down of <version> into <branch>, its pull request merged by a squash`; the branches below it are then judged with it |
| `regularize`, a way down a person made by hand | On the tip of `--lower`, pushed alone (below) |
| A commit the branch holds already carries it (an earlier step for the same version) | Kept where it is, never made again: `kept: <descent> on <sha12>, which <branch> holds now` |
| It is on any other commit, here or on the remote | Refused as any tag is (`The tags of the caller`), nothing moved |

The version a way down carries is `--carries <version tag>` (`down`, `regularize`), which the commit it brings must
hold, else refused; without it, the newest version tag that commit holds: of the tagged commits it holds, the newest
(none of the others holds them), those the branch below lacks first; then a tag of this publication, a tag the
flow's templates make, the highest version. A commit that holds no version tag: `attention: <sha12> holds no version
tag: <branch> gets no descent tag` on stderr, and the way down goes on. The descent tags of a publication one ref at
a time are in its record, so a rerun pushes the same tag objects.

`--carries <series>`, repeatable (`fix`, `down`, `regularize`), names series instead, the part of a version tag's name
before `X.Y.Z` (`--carries vm --carries v`): the way down into the lowest branch, and `regularize`, makes one descent
tag per series, in the order given, all in the one push (`down/vm1.0.0-rc.1` and `down/v1.4.8-rc.1` on the commit
`developer` takes). For each series: the highest version tag of that series the step above took from `--down-program`,
else the newest version tag of that series the commit it brings holds; a series with neither is an `attention:` line
and gets no descent tag. A way down is judged done (`status`, the closing check, the refusal of a pending way down) by
the descent tag of any version tag of the newest tagged commit, so each of those counts. One `--carries <tag>`: as
above.

`regularize` ends a way down a person made outside the flow:

```sh
python3 -I $P regularize /srv/acme --flow /srv/acme-flow.json --upper qa --lower developer
```

| The case | Then |
| --- | --- |
| No `descent` in the flow, or `--upper` and `--lower` not adjacent in the chain (`--lower` right below) | Usage error, exit `2` |
| After the fetch, a way down already done, as judged above | `regularized already: <lower> holds <upper> (<sha12>); nothing moved`, exit `0` |
| `<upper>` holds no version tag | Refused, exit `1` |
| `git merge-tree --write-tree <lower> <upper>` succeeds and gives exactly the tree of `<lower>` | The descent tag of `--carries` (default: the newest version tag of `<upper>`) made on the tip of `<lower>`, annotated `<descent>: the way down of <version> into <lower>, regularized (made outside the flow; its changes already in <lower>)`, pushed alone; `regularized: <descent> on <lower> at <sha12>`, the closing check of the tag, exit `0` |
| Otherwise | Refused, exit `1`, naming up to ten files the merge would change, or `a conflict`; nothing moved |

Its order, with `--order`, is of kind `bugfix` and target `--upper`; with `--log`, the tag is logged as the step
`tagged`, run `regularize <lower>`. A dry run prints the tag and its message, then `dry run: would regularize: ...`.

## A branch the remote lacks: adopt

Every other command needs every branch of the chain on the remote. `adopt` creates one that is missing, so they can
run:

```sh
python3 -I $P adopt /srv/acme --flow /srv/acme-flow.json --branch qa --at origin/main
```

It reads the remote once (`ls-remote`) and fetches the branches of the chain it holds (the others may be absent too),
then resolves `--at` in `<repo>`. The branch above `--branch` must be on the remote and hold `--at`: its tip, one of its
ancestors, or a commit it took by a squash merge (with `descent` in the flow, held as a way down is judged, `The end of
a way down`); or else the branch below it must hold `--at` the same way, a commit only the branch below has (`qa` at a
`developer` commit `main` lacks, the code published in QA): the branch is created there and the way down from above
stays pending (`pending: main holds <n> commits qa lacks`). A commit neither holds is refused, nothing created
(`refused: --at <sha> is not held by <remote>/<above> (<tip>) nor by <remote>/<below> (<tip>)`). Then:

| The branch on the remote | Then |
| --- | --- |
| Absent | Created at `--at` by a plain push of a creation, never forced (a push that finds it created meanwhile is refused); the branch that holds `--at` (the branch above, else the branch below) read again, refused if it moved (`refused: <remote>/<branch> moved during the adoption (<old> to <new>)`, the branch created all the same), and so is the branch created, refused when it is not at `--at` (`refused: <remote>/<name> is at <sha>, not at <sha>: someone moved it meanwhile; nothing else changed`); the remote-tracking ref fetched; `branch <name> created at <sha>`, the `pending:` lines, then the closing check of the branch; exit `0` |
| At `--at` | Nothing moves: `branch <name> present at <sha>`, the `pending:` lines; exit `0` |
| Elsewhere | Refused, exit `1`: `adopt` never moves a branch |

The `pending:` lines are the ways down it leaves, between the branch and its neighbours on the remote: `pending: <above>
holds <n> commits <name> lacks` and `pending: <name> holds <n> commits <below> lacks`; `down` brings them down. Where
the branch goes is the caller's choice (`--at`), so `adopt` takes no `--order`, no `--tag` and no `--plan`. With
`--log`, the creation is logged as the step `pushed`, run `adopt <name>`, branch the branch that holds `--at`. A dry run
prints `branch <name> would be created at <sha>`, the `pending:` lines and `dry run: would create <name> on <remote> by
a plain push; nothing published`.

## What it prints

On stdout, with no clock and no environment in it:

| Line | Meaning |
| --- | --- |
| `branch <name> <old>..<new> (<how>)` | A branch published: `fix`, `fast-forward to <branch>`, `merge of <branch>` (`merge` for its sha in a dry run), `merge of <branch>, resolved`; `, its version decided` at the end: a commit `--down-program` made again (`version` for its sha in a dry run) |
| `branch <name> <sha> (already on <remote>)` | `promote --ref`: a branch the remote holds at the commit already, left out of the push |
| `fetched <sha> from <path>` | `--from`: the commit fetched into `<repo>` |
| `join: <last> <sha> joined to <below> <sha> (a first production: <last> holds commits never homologated)` | `promote --ref`: a version commit built on a join (the version commit of the caller) |
| `fix: <sha> on the version commit <sha>: <subject>` | `promote --ref`: each fix made on the version commit before its publication, the oldest first |
| `kept: <below> holds <n> commit(s) after <sha12>: they stay out` | `promote --to <last> --ref`: a candidate the branch below went past, published on the last branch alone (or a version commit on it) |
| `way down left: <last> holds <n> commit(s) <below> lacks: <command>` | `promote --to <last> --ref`, a version commit on a candidate the branch below went past, without `--close`: the way down left pending |
| `tag <name> <commit>` | An annotated tag published; with `(already on <remote>)`, a `--tag` the remote holds on that commit, not pushed again |
| `would tag <name> <sha12>: <text>` | A dry run: under its tag line, the message the tag would carry (its `--tag-message`, else its name; a reused tag object: its own message) |
| `pending: ...` | A way down left to do; after a conflict, the commands to resolve it; after `fix --hold-down`, the way down held and the `down` that clears it |
| `protected: <remote>/<branch> (<reason>)`, `side branch <name> <sha>`, `opened: pull request <side> -> <branch>` | `--pull-request`: a protected branch, its side branch and its pull request |
| `merged: pull request <side> -> <branch> (<sha>)`, `deleted: side branch <name>` | `--pull-request`, run again: a pull request merged; a side branch deleted |
| `deleted: work branch <name>`, `already gone from the remote: <name>`, `would delete: work branch <name>` | `fix --branch`: the work branch deleted on the remote, already gone, or what a dry run would delete |
| `next: <who> merges the pull request...`, `pending: pull request <side> -> <branch>` | `--pull-request`: what is left, the last lines, exit `0` |
| `no atomic push: ...` | The remote takes no atomic push: the refs go one at a time, the branches first |
| `pushed <ref> <commit>: checked on <remote>` | A ref pushed alone and read back from the remote before the next |
| `skip <ref> <commit>: already on <remote>` | A rerun: the ref is on the remote at its new sha already |
| `would push <ref> <commit>` | A rerun with `--dry-run`: the ref it would push |
| `resume: ...` | A rerun finishing a publication left halfway |
| `published: ...` or `dry run: ...` | The last line of a publication, before the closing check |
| `pending: <what>`, `closing check: passed\|failed (<n> pending)` | The closing check: `check`, and the end of a publication |
| `resume <run>: <target> <sha> pushed, its tag missing, version <v>` | A run of the log resumed (`tags <names>` with `--tag`) |
| `fix <on>: <branch> <sha>, from the log, its way down pending` | `down`: the fix of the log it brings down |
| `logged: <step> <run> <target> <sha>` | `log` |
| `order spent: line <n> of <file>` | `--order`: the order spent, after the closing check passed |
| `order: <kind> <target> on line <n> of <file>` | `order-check`: the order found |
| `branch <name> created at <sha>`, `branch <name> present at <sha>` | `adopt`: the branch created on the remote, or there at `--at` already |
| `kept: <descent> on <sha12>, which <b> holds now` | `descent`: a descent tag an earlier step made, not made again |
| `regularized: <descent> on <b> at <sha12>`, `regularized already: <b> holds <upper> (<sha12>); nothing moved` | `regularize` |
| `local <b> <old>..<new> (fast-forward[, in <path>])`, `local <b> created at <sha>`, `local <b> <sha> (already there)`, `local tag <name> <sha> (fetched)` | `--follow-local`: the local branches and tags that followed the publication |
| `close: <b> holds <last> already (<sha>)`, `already closed: every branch below <last> holds <sha>` | `--close`: a branch that holds the final; nothing left to publish or close (exit `0`) |
| `nothing published: nothing left to publish but the close of <remote>/<b>, which waits for a person` | `--close`: only a close stopped by a conflict left (exit `1`) |
| `branch <name> <sha> [<tags>]`, `way down: none\|pending` | `status` |
| `proof pass\|fail\|untested: ...`, `recorded: ...` | `prove`; the plan's own output goes to stderr; before a fail of a plan that changed tracked files, `plan changed tracked files in the worktree:` and its `status --short` lines |
| `untested, not run: <sha> against <base>, plan <program>; never counted passed` | `promote` and `fix --untested`: a commit published on an untested record |

A refusal goes to stderr as `refused: <reason>`, followed by what to do: the command that records a missing proof,
the `down` that clears a pending way down, or, when only a forced push would do, why and the command for the person
to run, never run by the script. A network call that passes `--timeout` is refused as
`refused: <call> did not answer within <s> s: stopped` (for example `git fetch origin`): a `fetch` or an `ls-remote`
stops before anything is pushed; a `push` stopped by it is atomic, so the remote took all of it or nothing, and
`status` says which; the `fetch` after a push that went through is refused as published, its remote-tracking refs not
updated. An error goes to stderr as `publication: <reason>` with the usage.

## A remote that takes no atomic push

`promote`, `fix` and `down` always try one atomic push first. Only when git refuses it with its own message, `the
receiving end does not support --atomic push` (the server does not advertise atomic push), the same refs go one at a
time:

1. The publication is recorded first, in `publication-pending/` of the repository's git folder: the command, the
   command line that runs it again, and each ref with its old and new sha.
2. Each branch, in the order of the `branch` lines, then each tag, is pushed alone, never forced, and read back from
   the remote (`ls-remote`) before the next: a tag never points at a commit outside its branch.
3. When all are on the remote: the record removed, then what follows any push (the log's steps, the local tags, the
   branches fetched), the last line `published: ..., one ref at a time (<remote> takes no atomic push)`, the closing
   check and the order spent.

The side branches of `--pull-request`, and their deletion once merged, go one at a time the same way, with no record.
A branch the remote refuses as protected before any ref moved goes by pull request, as with an atomic push, and the
record is removed.

A push that stops halfway (rejected, or not found on the remote) exits `1` and keeps the record, with the command to
run again. While it is kept, only that same command runs; any other `promote`, `fix` or `down` is refused, naming it.
The rerun reads the remote as it was before the publication (its branches at their old sha, its tags absent), so it
computes the same refs again; a merge or close commit it makes again is replaced by the recorded one (same tree and
parents, a parent made again read as its recorded commit), and a tag on it goes on the recorded one; anything else
that differs is refused, nothing moved. Then every ref is checked first: one already on the remote at its new sha is
skipped, one still at its old sha is pushed; one at any other sha stops the rerun with nothing moved, and prints the
command that removes the record for a person who decides to give it up. A remote that takes an atomic push, and a flow
with no remote, never get a record, and are published as always.

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Done; a fix whose way down conflicts is published, its way down pending; a `fix --hold-down`, its way down pending; with `--pull-request`, a pull request pending; `check`: nothing pending |
| `1` | A close stopped by a conflict (`--close`), the rest published, the order unspent; a close refused (`--close-program`), nothing published; a way down whose version `--down-program` could not decide, or a tag it gave on another commit or made already, nothing published; refused, nothing published: a merged side branch of an earlier publication (`--pull-request` with `--ref`), no valid order with `--order` (`order-check`: none), a lock held by a live process, a logged target that moved, a way down pending, a `fix` or `down --into` `--ref` that carries commits of a branch below its target that the target lacks, no recorded pass, a changelog with no new version (without `--tag`), a `promote --ref` not one commit on the tip below (nor a join, nor a candidate in the history below that holds the last branch) or with another subject, a `--tag` on another commit, lightweight or differing, a descent tag on another commit, `--carries` not held by the commit the way down brings, `regularize`: `<upper>` with no version tag, a merge that conflicts or changes a file, nothing to publish, `adopt`: the branch elsewhere, `--at` not held by the branch above, the branch above absent or moved during the adoption, or the branch created moved right after its push (created then), a push the remote rejected, anything that would need a forced push, a network call past `--timeout`; a proof that failed; a `down` stopped by a conflict; a closing check with something pending, published all the same; a publication left halfway that another command would cross (one ref at a time), a ref of its rerun at another sha, or that rerun computing other refs, nothing moved; a publication one ref at a time stopped halfway (what it pushed stays); an untested record without `--untested`; a proof that failed, a plan that changed tracked files among them |
| `2` | A usage or environment error: a missing or relative path, `--down-program` not an executable file or on another command, a bad flow file, a branch the remote lacks, a commit not in the repository, `--pull-request` with `"remote": null`, a `--tag-message` not of a `--tag` name, given twice or not one line, `--carries` or `regularize` with no `descent` in the flow, `--carries` naming a descent tag, `regularize` with branches not adjacent |

## Examples

```sh
P=./publication/publication.py
python3 -I $P status  /srv/acme --flow /srv/acme-flow.json
python3 -I $P prove   /srv/acme --flow /srv/acme-flow.json --plan /srv/plan.sh --commit origin/developer \
  --base origin/qa
python3 -I $P promote /srv/acme --flow /srv/acme-flow.json --plan /srv/plan.sh --to qa
python3 -I $P prove   /srv/acme --flow /srv/acme-flow.json --plan /srv/plan.sh --commit fix/billing-api \
  --base origin/main
python3 -I $P fix     /srv/acme --flow /srv/acme-flow.json --plan /srv/plan.sh --on main --ref fix/billing-api
python3 -I $P fix     /srv/acme --flow /srv/acme-flow.json --plan /srv/plan.sh --on main --ref fix/billing-api \
  --hold-down
python3 -I $P fix     /srv/acme --flow /srv/acme-flow.json --plan /srv/plan.sh --on main --ref fix/billing-api \
  --branch fix/billing-api
python3 -I $P check   /srv/acme --flow /srv/acme-flow.json --branch main=<sha> --tag v1.2.1=<sha> --down \
  --gone fix/billing-api
python3 -I $P promote /srv/acme --flow /srv/acme-flow.json --plan /srv/plan.sh --to qa --lock /srv/locks/acme \
  --session s-42 --log /srv/logs/acme-promote.log
python3 -I $P lock    /srv/locks/acme --what "merge into developer" -- git -C /srv/acme merge --ff-only work
python3 -I $P log     /srv/logs/acme-promote.log close --repo /srv/acme --run "promote qa" --branch developer \
  --target qa --sha <sha>
python3 -I $P order-check /srv/orders/acme.jsonl --kind promote --target qa
python3 -I $P promote /srv/acme --flow /srv/acme-flow.json --plan /srv/plan.sh --to qa --tag v1.2.0-rc.1 \
  --tag vm1.4.0-rc.1
python3 -I $P promote /srv/acme --flow /srv/acme-flow.json --plan /srv/plan.sh --to qa --ref 3f2a9c1 \
  --from /srv/work/acme-release --tag v1.2.0-rc.1 --tag vm1.4.0-rc.1
python3 -I $P promote /srv/acme --flow /srv/acme-flow.json --plan /srv/plan.sh --to main --ref 3f2a9c1 \
  --close --close-program /srv/bin/close-tree.sh
python3 -I $P promote /srv/acme --flow /srv/acme-flow.json --plan /srv/plan.sh --to qa \
  --order /srv/orders/acme.jsonl --order-hint "the owner gives it with /promote qa"
python3 -I $P down    /srv/acme --flow /srv/acme-flow.json --carries v1.4.8-rc.1
python3 -I $P regularize /srv/acme --flow /srv/acme-flow.json --upper qa --lower developer
```

A plan that runs what the core asks for the difference, for example:

```sh
#!/bin/sh
# plan.sh <worktree> <base> <commit>
set -e
python3 -I /opt/scripts/change-control/change-control.py "$1" --base "$2"
bash "$1/tests/run.sh"
```

## External programs

| Program | Contract |
| --- | --- |
| `python3` | 3.8 or later |
| `git` | 2.38 or later, on the `PATH`: `fetch`, `ls-remote`, `merge-base`, `rev-list`, `merge-tree --write-tree` (with `--merge-config`, git 2.40 or later, `--attr-source`; with `--merge-attributes`, `ls-tree`, `cat-file`, `hash-object` and `mktree` into an object folder of its own), `commit-tree`, `mktag`, `notes`, `worktree add` and `remove` (a temporary worktree for `prove`), `push --atomic` never forced, run with `LC_ALL=C` to read its refusal of atomicity; `push` of one ref and `ls-remote` when the remote takes no atomic push; with `--follow-local`, `worktree list --porcelain`, `update-ref` and `merge --ff-only` in the worktree that has the branch checked out; with `"remote": null`, `for-each-ref`, `update-ref` (one ref per command), `worktree list --porcelain`, `status` and `read-tree -u -m` in a worktree that has a branch moved checked out; a dry run writes its objects into a temporary object folder of its own |
| The program of `--close-program` | `<program> <repo> <branch tip> <final>`, run within `--timeout` before anything moves; exit `0` and a tree id of the repository on stdout; anything else a refusal, nothing published |
| The program of `--down-program` | `<program> --repo <repo> --branch <branch> --commit <sha> [--carries <tag>]...`, run within `--timeout` for each step of a way down, before anything moves; exit `0` and one JSON object `{"tags": [...], "tree": ..., "say": [...]}` on stdout; anything else a refusal, nothing published |
| The program of `--pull-request` | `<program> <repo> <side branch> <branch> <title>`, run within `--timeout`; exit `0` the pull request opened, anything else a refusal; its output goes to stderr |
| A merge driver of `--merge-config` | Run by git as its `driver` line says, in the folder of `<repo>`, its result written in `%A`; exit `0` merged, anything else a conflict |
| The command of `lock` | Any program, run with the caller's terminal; its exit code is `lock`'s; one that cannot run is exit `2` |
| The plan | `<program> <worktree> <base> <commit>`, run in the worktree; exit `0` a pass, anything else a fail; a tracked file it leaves changed, a fail; its output goes to stderr |
| The remote | Takes an atomic push (`--atomic`), a rejected ref rejecting all of it; or, when it does not advertise one, takes one ref per push. Each call to it (`fetch`, `ls-remote`, `push`) runs within `--timeout`, kept by the script itself, with no `timeout(1)`; every later network call, such as a pull-request program, goes through the same limit. A password prompt reaches the person as before, within the limit |

## Its libraries

`publication.py` is a thin entry: its usage, the dispatch of each command and the checks of its inputs. What each
command does lives in the package beside it, `./publication/`, one module per responsibility (the remote, the merges,
the ways down, the push, the lock, the log, the order, the proofs, the closing check, one module per command...). A
caller that publishes runs the entry by its path, as above; one that builds a flow of its own may import a module alone,
with the folder above `./publication/` on `sys.path`: its functions take the same inputs as the command line, print
the same lines and keep the same exit rules, `Refused` for `1` and `Usage` for `2`
([./publication/README.md](../../publication/README.md) "Libraries").

## Its tests

```sh
bash ./publication/test-publication.sh --tmp <folder>  # <folder>: an existing folder outside this one
bash ./publication/test-publication.sh --tmp <folder> --only ref --only order  # the cases of ./publication/tests/<group>.sh alone
```

The runner builds the repository and its bare remote once, then sources the cases of `./publication/tests/`, one file
per group in a fixed order, with their helpers in `./publication/tests/helpers.sh`; it prints each failed check and
`passed: <n>  failed: <n>` at the end. Everything they write stays in a folder of their own made in the folder given
by `--tmp`, required, outside this one ([./docs/testing.md](../testing.md)).
