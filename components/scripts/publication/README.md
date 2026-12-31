# publication

The publication of a git flow: it moves a chain of branches on a remote (`developer → qa → main`, the names an
input) with their version tags, and never rewrites what is published.

- A promotion moves a branch to the tip of the branch below it, a fast-forward, with its tag (`v1.2.0-rc.1` on `qa`,
  `v1.2.0` on `main`, the templates an input), branch and tag in one atomic push.
- A fix moves a branch above the first to a commit built on its tip, with its tag, and brings it down to every branch
  below (a fast-forward, or a merge commit made from git objects), all in the same atomic push. A way down that
  conflicts is left pending, with the commands for the person to resolve it.
- While a way down is pending (a branch holds commits the branch below it lacks), a fix and a promotion are refused.
- A fix given its work branch (`fix --branch <work branch>`, never a branch of the chain or a tag) deletes it on the
  remote once published (after the push, or after the merge of its pull request), by a plain push of its deletion,
  only when the remote target holds the published commit; the closing check checks it gone. Without it, as before.
- A fix, and a way down a person resolved (`down --into`), whose `--ref` carries another branch's work (commits of a
  branch below the target that the target lacks) is refused before its order is checked and before anything moves.
- The version comes from the changelog at the commit published: its first version heading, never an `Unreleased`
  section with entries, and never a version that is not newer than the last released.
- Only a commit whose planned proof passed and was recorded is published: the plan, a program given as input, runs in
  a temporary worktree of the commit against the tip it will be published over, and its result is recorded on the
  commit in a notes ref. A plan that leaves a tracked file of the worktree changed fails. A proof not run
  (`prove --untested`) is recorded as `untested`, never a pass: a publication takes it only when given `--untested`
  too, and says so.
- Never a forced push: when one would be needed, it stops, says why and prints the command for the person to run.
- A closing check, read only, says what is still missing after a publication (a commit not on a branch, a tag absent
  or elsewhere, a way down pending, a branch still on the remote, a change not committed); every publication ends with
  it, and one that fails makes the command exit 1, with nothing undone.
- A lock per repository (`--lock <folder>`, a folder made with `mkdir`), which another program takes too through the
  `lock` command: a run refused while a live process holds it, a lock of a process that is gone taken over.
- A log of the run (`--log <file>`), one line per step, so the same command resumes a run stopped after its push and
  before its tag (a fix also when its push never reached the log), and a way down finds its fix with the fix branch
  gone.
- The caller's tags (`--tag <name>`, repeatable): several series in one publication, each checked here and on the
  remote before anything moves, a tag the remote already holds on that commit left out of the push; each made with
  the caller's one-line message (`--tag-message <name>=<text>`), or with its name as its message.
- The caller's version commit (`promote --ref <sha>`): one commit on the remote tip of the branch below, subject
  `chore(release): <tags>`; the branch below and the target move to it together with the tags, in one atomic push,
  what the remote holds already left out; `--from <path>` fetches it from a work branch path first. Fixes made on it
  before the publication, in one line: `<sha>` the last of them, proven, with one `fix: ...` line each. The first
  production of a last branch that holds commits the candidate lacks: the version commit may be built on a join of
  the two remote tips with the candidate's tree (`join: ...`, a first production), published as any version commit.
  A candidate the branch below went past (`promote --to <last> --ref <sha>`, `<sha>` in the history of the branch
  below and holding the last branch, or one commit on it, the production's version commit): the last branch alone
  moves to it with its tags, the branch below keeps the commits after the candidate (`kept: ...`); a version commit
  comes down by the close merge of `--close`, or is left pending (`way down left: ...`).
- A person's order (`--order <file>`): a publication runs only when the file holds an order of its kind and target,
  young enough and not spent, and spends it only after its push and a passed closing check; `order-check` answers
  the same question and writes nothing. `--order-target <word>` (repeatable) takes a target that is no branch in its
  place (`merge`, one order for every command of a fix), and `--order-work <name>` refuses an order naming another
  work; with either, the newest order of the kind is the one judged, so a newer order of another target refuses.

- A protected branch (`--pull-request <program>`): the commit goes to a side branch and the program opens a pull
  request, nothing published or tagged; the same command run again after the merge (a squash merge too) tags what was
  merged, publishes the rest in one atomic push (with the way down of a merge commit) and deletes the side branches;
  a way down or a close into a protected branch below goes by a pull request of its own, waited for and completed the
  same way, but for a fix: --on and the steps above the protected branch are published in one new atomic push and the
  protected branch and those below it are held, as with `--hold-down`, for a later `down --pull-request`, at its first
  run and at its rerun after the pull request of --on merged; a merged side branch of an earlier publication with
  another `--ref` is refused, with the command that completes it.
- The merge drivers of the repository (`--merge-config <file>`): the merges of a way down and the merges that judge a
  squash merge apply them, the attributes read from the commit merged into; a driver that fails is a conflict. With
  `--merge-attributes <file>`, `<pattern> merge=<name>` lines of the caller, each name a driver of `--merge-config`,
  are read over those attributes, never written into the repository; a line of another shape or a name with no driver
  is exit 2.
- The local branches (`--follow-local`): after the push, each local branch published follows it (created, or a
  fast-forward); one with commits the remote lacks, or a move that fails, is an attention line, left as it is.
- The close of a production (`promote --to <last> --close [--close-program <program>]`): every branch below closes, in
  the same atomic push, onto the new tip of the branch right above it (the one right under the last onto the final
  commit), by a fast-forward, a close commit whose tree the program prints, or the merge of a way down; a branch
  lower down whose commits a join holds without their code (its tip an ancestor of the final, not of the branch above
  it as it was) gets a close commit, its tree the program's or its own; the fixes the final holds over its version
  commit are merged into the tip the program gets, so none is lost; a program that fails stops before any push; a
  branch whose close conflicts is left to a person, the rest published, exit 1; run again, `already closed`.
- A repository with no remote (`"remote": null` in the flow): its local branches and tags are the published ones,
  named `local`; each ref is moved by its own `git update-ref`, a branch with its old value, a tag only when absent,
  and when one fails the ones already moved are put back, so nothing is published; the same checks and lines.
- A branch the remote lacks (`adopt --branch <name> --at <rev>`): created at a commit the branch above it holds, by a
  plain push of a creation, then read again (moved by someone else meanwhile: refused); there at that commit already,
  nothing moves; elsewhere, refused.
- The end of a way down (`"descent": "down/{tag}"` in the flow, optional): a way down into the lowest branch (`down`,
  and the way down of a fix in the fix's own push) makes an annotated descent tag of the version it carries
  (`--carries`, else the newest version tag of the commit it brings) on the commit that branch takes, in the same push;
  a way down whose pull request was merged by a squash makes it on the commit the branch took. Every judgment of a way
  down then counts a branch as holding the one above only by ancestry or by those descent tags, never by the content
  of the branch: a squash merge with no descent tag leaves the way down pending. A descent tag an earlier step made on
  a commit the branch holds is kept, never made again, and a descent tag is never a version. Without the key,
  everything as before.
- The version of each step of a way down (`fix` or `down` with `--down-program <program>`): after each step's
  fast-forward or merge, the caller's program, told the version tags the step carries, gives it its tags with their
  messages, a tree (the step's commit made again with it) and lines to print; all of it goes in the same atomic push,
  checked as any tag, and with `descent` the descent tag carries the version the step above took. A program that fails
  refuses the publication, nothing pushed. Its answers are kept: a rerun of a publication left halfway takes them from
  its record, and a step that goes by pull request keeps its own, so the rerun after the merge tags the commit the
  branch took; the program is never asked twice for a step. Without it, everything as before.
- A way down a person made by hand (`regularize --upper <b> --lower <b>`): when the lower branch holds the changes of
  the upper one already (their merge gives its own tree), the descent tag is made on its tip and pushed alone; a way
  down done already moves nothing; anything else is refused, naming the files the merge would change.
- A remote that takes no atomic push (git's own message: the server does not advertise it): the same refs go one at a
  time, the branches first, then each tag, each checked on the remote before the next, so a tag never points at a
  commit outside its branch; the side branches of `--pull-request` and their deletion go one at a time too. A rerun
  of the same command after a stop reads the remote as it was before, publishes the same refs (a merge it makes again
  replaced by the recorded one), skips what is on the remote already at the right sha, and stops, moving nothing,
  when a ref is there at another sha; then it ends as any publication (the log, the closing check, the order). A
  remote that takes an atomic push is published in one atomic push, as always.

How to run it: [./docs/guide/publication.md](../docs/guide/publication.md).

## What it holds

Its entry, `./publication/publication.py`, the command line a caller runs by its path, and behind it a Python package,
`publication`, one module per responsibility ("Libraries"). Standard library only.

| File | What it is |
| --- | --- |
| `./publication/publication.py` | The entry: its usage (`--help`), the dispatch of each command, the inputs of a run checked, the exit codes |
| `./publication/__init__.py` and the modules beside it | The libraries, each usable alone ("Libraries") |
| `./publication/test-publication.sh` | Its tests: the runner, which builds one repository (`billing-api`) and its bare remote once, inside the folder it is given (`--tmp`), and sources the cases |
| `./publication/tests/helpers.sh` | The helpers of the cases: the checks and their counts, the run of the entry, the world of each case brought back by git |
| `./publication/tests/<group>.sh` | The cases, one file per group, sourced by the runner in order |

## Libraries

Each module takes what it works on as parameters (a repository, a flow read by `flow.load_flow()`, the state of the
remote read by `remote.remote_state()`, the options of a run as a namespace with the names of the command line) and
imports only the modules below it, never the entry. Its docstring says what it does and how to use it alone, with an
example.

| Module | What it does | Main functions |
| --- | --- | --- |
| `common` | The errors (`Refused`, exit 1; `Usage`, exit 2), git calls, network calls within a time limit | `git`, `git_network`, `network`, `resolve`, `ancestor`, `has_commit`, `ref_ok`, `absolute`, `attention` |
| `state` | The state of one run the modules share, each dict empty until a run fills it | `HALFWAY`, `MESSAGES`, `ANSWERS`, `KNOWN` |
| `flow` | The inputs: the repository and the flow file, the identity of a plan, a tag template filled | `load_flow`, `check_repo`, `plan_identity`, `tag_name` |
| `record` | The record of a publication left halfway, so the same command finishes it | `halfway`, `load_record`, `save_record`, `drop_record`, `as_before` |
| `remote` | What the remote holds, read with one `ls-remote`; a commit fetched from a path | `remote_state`, `read_remote`, `remote_refs`, `remote_objects`, `fetch_from` |
| `merges` | Merges made from git objects, the caller's merge drivers, a squash merge told, the objects of a dry run | `merge`, `merge_tree`, `took`, `Quarantine`, `merge_config`, `merge_attributes` |
| `local_branches` | `--follow-local`: the local branches and tags brought to what was published | `follow_local`, `follow_branch`, `follow_tag`, `checked_out` |
| `lock` | A lock per repository any program can take, released whatever ends the run | `holding`, `take`, `release`, `run_lock` |
| `log` | The log of a publication's steps, so a run stopped halfway resumes | `log_read`, `log_append`, `logged`, `unfinished`, `run_log` |
| `order` | The person's order a publication needs, found, checked and spent once | `order_line`, `order_take`, `order_spend`, `check_order`, `run_order_check` |
| `tags` | The tags a caller gives, checked here and on the remote; annotated tag objects made with no ref | `caller_tags`, `make_tag`, `tag_message` |
| `descent` | The ways down: what a branch lacks of the branch above it, version and descent tags | `pending`, `held_down`, `is_version`, `is_descent`, `with_descents`, `carried_versions` |
| `versions` | The changelog's version and the tag of a publication; a commit carrying another branch's work refused | `version_at`, `next_tag`, `tags_of`, `carried` |
| `proofs` | The proof of a commit: a plan run against a base, its result in git notes, required to publish | `run_prove`, `records`, `require_proof`, `command` |
| `push` | One atomic push, or one ref at a time, each checked, on a remote that takes no atomic push | `push_specs`, `push_alone`, `one_ref_at_a_time`, `protected` |
| `waydown` | The way down the chain: fast-forwards and merges, the version of each step from a caller's program | `way_down`, `down_program`, `forced` |
| `publishing` | The publication: updates and tags printed, then pushed; a flow with no remote moves its local refs | `publish`, `publish_local` |
| `sides` | The side branches of pull requests and the answers kept for them | `side_name`, `load_sides`, `kept_answers`, `foreign_sides` |
| `pull` | The pull-request route of a protected branch, the side branches merged and deleted | `open_pull_requests`, `route_of`, `pull_requests`, `delete_sides` |
| `closing_check` | What is missing on the remote, the local branches and the working tree after a publication | `closing_check`, `closing_report`, `closing`, `run_check` |
| `ending` | The end of a publication: its last lines and log steps, a run resumed, one that waited completed | `complete`, `finish`, `summary`, `steps`, `delete_work` |
| `close` | `promote --close`: the branches below the last brought to the commit a production holds | `close_moves`, `closed_publish`, `close_only` |
| `promote`, `fix`, `down`, `adopt`, `regularize` | One command each (`down` also `status`) | `run_promote`, `run_fix`, `run_down`, `run_status`, `run_adopt`, `run_regularize` |
| `arguments` | The command line: the parser and the checks of each command's options | `command_parser`, `check_args`, `parse_lock`, `parse_log`, `parse_order_check` |

To use one alone, put the folder above `./publication/` on `sys.path` and import the module: only the modules it needs
load, and nothing runs on import. A function prints, writes and calls git as it does under the entry:

```python
import sys

sys.path.insert(0, '/opt/scripts')  # the folder that holds ./publication/
from publication.descent import pending
from publication.flow import load_flow
from publication.lock import holding
from publication.remote import remote_state

flow = load_flow('/srv/acme', '/srv/acme-flow.json')
with holding([('/srv/locks/acme', '/srv/acme')], 'report acme', '', False):
    heads = remote_state('/srv/acme', flow, True, 120)['heads']
    for line in pending('/srv/acme', flow, heads):
        print('pending:', line)
```

A module raises `common.Refused` and `common.Usage` where the entry exits `1` and `2`; the four dicts of `state` start
empty and a run of the entry fills them, so a caller that sets one (a tag message in `MESSAGES`) sets it for every
module.

## Not met yet

What the rules of [./docs/architecture.md](../docs/architecture.md) and
[./docs/components.md](../docs/components.md) ask and this component does not do yet:

- None known. Limits by design: the proofs are recorded in the notes ref of the repository given and never pushed, so a
  proof recorded in another clone does not count; local branches are never moved but with `--follow-local` and with a
  flow whose remote is null (otherwise only the remote, the remote-tracking refs and the local tags it published); a
  clean merge of a way down needs no proof, only a merge a person resolved does.
  On a remote that takes no atomic push, a publication is not all or nothing: it is recorded in
  `publication-pending/` of the repository's git folder until its last ref is on the remote, and a stop halfway
  leaves the remote with its first refs (the branches before the tags) until the same command is run again.
