# publication.py

What it is and why: [./publication/README.md](../../publication/README.md). Its full usage is its `--help`.

## Run it

```sh
P=./publication/publication.py
python3 -I $P status  <repo> --flow <file> [--dry-run]
python3 -I $P prove   <repo> --flow <file> --plan <program> --commit <rev> --base <rev> [--dry-run]
python3 -I $P promote <repo> --flow <file> --plan <program> --to <branch> [--dry-run]
python3 -I $P fix     <repo> --flow <file> --plan <program> --on <branch> --ref <rev> [--dry-run]
python3 -I $P down    <repo> --flow <file> [--into <branch> --ref <rev> --plan <program>] [--dry-run]
```

| Command | What it does |
| --- | --- |
| `status` | The remote tip of each branch with its tags, and the ways down pending; reads the remote, fetches nothing |
| `prove` | Runs the plan on `--commit` against `--base` in a temporary worktree and records the result on the commit |
| `promote` | Moves `--to` to the tip of the branch below it, a fast-forward, with its tag |
| `fix` | Moves `--on` to `--ref`, built on its tip, with its tag, and brings it down the chain in the same atomic push |
| `down` | Brings down what a branch holds and the one below it lacks; with `--into` and `--ref`, a merge a person resolved |

| Input | What it is |
| --- | --- |
| `<repo>` | The repository that publishes, an absolute path; nothing is checked out, committed or moved there but its remote-tracking refs, its local tags and the proofs notes ref |
| `--flow <file>` | The flow, a JSON file, an absolute path (below) |
| `--plan <program>` | The planned proof, an executable, an absolute path: run as `<program> <worktree> <base> <commit>` in a temporary worktree of the commit; exit `0` is a pass. Its identity is the sha256 of its content: the same program at the proof and at the publish |
| `--dry-run` | Runs every check and prints what it would publish; fetches, records, pushes and writes nothing |

The flow file:

```json
{"remote": "origin", "branches": ["developer", "qa", "main"],
 "tags": {"qa": "v{version}-rc.{n}", "main": "v{version}"},
 "changelog": "CHANGELOG.md", "proofs": "refs/notes/proofs"}
```

| Key | What it is |
| --- | --- |
| `remote` | The remote it publishes to |
| `branches` | The chain, lowest first: each branch is promoted from the one below it |
| `tags` | The tag template of a publication on a branch: `{version}` from the changelog, `{n}` the next number of that version on the remote. A branch with no template gets no tag. The last branch's template, with no `{n}`, names the released versions |
| `changelog` | Its path in the repository, read at the commit published: its first `## X.Y.Z` heading (`## [X.Y.Z]`, `## vX.Y.Z` too) |
| `proofs` | The notes ref where `prove` records, one JSON line per proof: `base`, `commit`, `exit`, `plan`, `result` |

## What it prints

On stdout, with no clock and no environment in it:

| Line | Meaning |
| --- | --- |
| `branch <name> <old>..<new> (<how>)` | A branch published: `fix`, `fast-forward to <branch>`, `merge of <branch>` (`merge` for its sha in a dry run), `merge of <branch>, resolved` |
| `tag <name> <commit>` | An annotated tag published |
| `pending: ...` | A way down left to do; after a conflict, the commands to resolve it |
| `no atomic push: ...` | The remote takes no atomic push: the refs go one at a time, the branches first |
| `pushed <ref> <commit>: checked on <remote>` | A ref pushed alone and read back from the remote before the next |
| `skip <ref> <commit>: already on <remote>` | A rerun: the ref is on the remote at its new sha already |
| `would push <ref> <commit>` | A rerun with `--dry-run`: the ref it would push |
| `resume: ...` | A rerun finishing a publication left halfway |
| `published: ...` or `dry run: ...` | The last line |
| `branch <name> <sha> [<tags>]`, `way down: none\|pending` | `status` |
| `proof pass\|fail: ...`, `recorded: ...` | `prove`; the plan's own output goes to stderr |

A refusal goes to stderr as `refused: <reason>`, followed by what to do: the command that records a missing proof,
the `down` that clears a pending way down, or, when only a forced push would do, why and the command for the person
to run, never run by the script. An error goes to stderr as `publication: <reason>` with the usage.

## A remote that takes no atomic push

`promote`, `fix` and `down` always try one atomic push first. Only when git refuses it with its own message, `the
receiving end does not support --atomic push` (the server does not advertise atomic push), the same refs go one at a
time:

1. The publication is recorded first, in `publication-pending/` of the repository's git folder: the command, each ref
   with its old and new sha, the lines and the exit code it ends with.
2. Each branch, in the order of the `branch` lines, then each tag, is pushed alone, never forced, and read back from
   the remote (`ls-remote`) before the next: a tag never points at a commit outside its branch.
3. When all are on the remote: the local tags are written, the branches fetched, the record removed, and the last
   line says `published: ..., one ref at a time (<remote> takes no atomic push)`.

A push that stops halfway (rejected, or not found on the remote) exits `1` and keeps the record, with the command to
run again. While it is kept, only that same command runs; any other `promote`, `fix` or `down` is refused, naming it.
The rerun checks every ref first: one already on the remote at its new sha is skipped, one still at its old sha is
pushed; one at any other sha stops the rerun with nothing moved, and prints the command that removes the record for a
person who decides to give it up. A remote that takes an atomic push never gets a record, and is published as always.

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Done; a fix whose way down conflicts is published, its way down pending |
| `1` | Refused, nothing published: a way down pending, no recorded pass, a changelog with no new version, nothing to publish, a push the remote rejected, anything that would need a forced push, a publication left halfway that another command would cross, a ref of a rerun at another sha; a proof that failed; a `down` stopped by a conflict; a publication one ref at a time stopped halfway (what it pushed stays) |
| `2` | A usage or environment error: a missing or relative path, a bad flow file, a branch the remote lacks, a commit not in the repository |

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
| `git` | 2.38 or later, on the `PATH`: `fetch`, `ls-remote`, `merge-base`, `rev-list`, `merge-tree --write-tree`, `commit-tree`, `mktag`, `notes`, `worktree add` and `remove` (a temporary worktree for `prove`), `push --atomic` never forced, run with `LC_ALL=C` to read its refusal of atomicity; `push` of one ref and `ls-remote` when the remote takes no atomic push; a dry run writes its objects into a temporary object folder of its own |
| The plan | `<program> <worktree> <base> <commit>`, run in the worktree; exit `0` a pass, anything else a fail; its output goes to stderr |
| The remote | Takes an atomic push (`--atomic`), a rejected ref rejecting all of it; or, when it does not advertise one, takes one ref per push |

## Its tests

```sh
bash ./publication/test-publication.sh  # from the root of the folder or of a worktree
```

Everything they write stays in `./tmp/` of the product, the folder above `./publication/`, with no `TMPDIR` to set.
