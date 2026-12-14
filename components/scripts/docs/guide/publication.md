# publication.py

What it is and why: [./publication/README.md](../../publication/README.md). Its full usage is its `--help`.

## Run it

```sh
P=./publication/publication.py
python3 -I $P status  <repo> --flow <file> [--timeout <s>] [--dry-run]
python3 -I $P prove   <repo> --flow <file> --plan <program> --commit <rev> --base <rev> [--dry-run]
python3 -I $P promote <repo> --flow <file> --plan <program> --to <branch> [--timeout <s>] [--dry-run]
python3 -I $P fix     <repo> --flow <file> --plan <program> --on <branch> --ref <rev> [--timeout <s>] [--dry-run]
python3 -I $P down    <repo> --flow <file> [--into <branch> --ref <rev> --plan <program>] [--timeout <s>] [--dry-run]
python3 -I $P check   <repo> --flow <file> --branch <b>=<sha>... [--tag <t>=<sha>...] [--local] [--clean] [--down] \
  [--gone <branch>...] [--pr-branch <b>...] [--timeout <s>] [--dry-run]
```

| Command | What it does |
| --- | --- |
| `status` | The remote tip of each branch with its tags, and the ways down pending; reads the remote, fetches nothing |
| `prove` | Runs the plan on `--commit` against `--base` in a temporary worktree and records the result on the commit |
| `promote` | Moves `--to` to the tip of the branch below it, a fast-forward, with its tag |
| `fix` | Moves `--on` to `--ref`, built on its tip, with its tag, and brings it down the chain in the same atomic push |
| `down` | Brings down what a branch holds and the one below it lacks; with `--into` and `--ref`, a merge a person resolved |
| `check` | The closing check, read only: one `pending:` line per thing missing, then the verdict. `promote`, `fix` and `down` run it at their end (below) |

| Input | What it is |
| --- | --- |
| `<repo>` | The repository that publishes, an absolute path; nothing is checked out, committed or moved there but its remote-tracking refs, its local tags and the proofs notes ref |
| `--flow <file>` | The flow, a JSON file, an absolute path (below) |
| `--plan <program>` | The planned proof, an executable, an absolute path: run as `<program> <worktree> <base> <commit>` in a temporary worktree of the commit; exit `0` is a pass. Its identity is the sha256 of its content: the same program at the proof and at the publish |
| `--timeout <s>` | The time limit of each network call (every `fetch`, `ls-remote` and `push`), in whole seconds from `1`; default `120`. A call that passes it is stopped and the run refused, naming the call. `prove` makes no network call and does not take it |
| `--dry-run` | Runs every check and prints what it would publish; fetches, records, pushes and writes nothing; `check` accepts it and runs as usual |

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
the verdict last. A check that fails there makes the command exit `1` after the publication; nothing is undone. A dry
run and a run that published nothing do not run it.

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
| `published: ...` or `dry run: ...` | The last line of a publication, before the closing check |
| `pending: <what>`, `closing check: passed\|failed (<n> pending)` | The closing check: `check`, and the end of a publication |
| `branch <name> <sha> [<tags>]`, `way down: none\|pending` | `status` |
| `proof pass\|fail: ...`, `recorded: ...` | `prove`; the plan's own output goes to stderr |

A refusal goes to stderr as `refused: <reason>`, followed by what to do: the command that records a missing proof,
the `down` that clears a pending way down, or, when only a forced push would do, why and the command for the person
to run, never run by the script. A network call that passes `--timeout` is refused as
`refused: <call> did not answer within <s> s: stopped` (for example `git fetch origin`): a `fetch` or an `ls-remote`
stops before anything is pushed; a `push` stopped by it is atomic, so the remote took all of it or nothing, and
`status` says which; the `fetch` after a push that went through is refused as published, its remote-tracking refs not
updated. An error goes to stderr as `publication: <reason>` with the usage.

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Done; a fix whose way down conflicts is published, its way down pending; `check`: nothing pending |
| `1` | Refused, nothing published: a way down pending, no recorded pass, a changelog with no new version, nothing to publish, a push the remote rejected, anything that would need a forced push, a network call past `--timeout`; a proof that failed; a `down` stopped by a conflict; a closing check with something pending, published all the same |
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
python3 -I $P check   /srv/acme --flow /srv/acme-flow.json --branch main=<sha> --tag v1.2.1=<sha> --down \
  --gone fix/billing-api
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
| `git` | 2.38 or later, on the `PATH`: `fetch`, `ls-remote`, `merge-base`, `rev-list`, `merge-tree --write-tree`, `commit-tree`, `mktag`, `notes`, `worktree add` and `remove` (a temporary worktree for `prove`), `push --atomic` never forced; a dry run writes its objects into a temporary object folder of its own |
| The plan | `<program> <worktree> <base> <commit>`, run in the worktree; exit `0` a pass, anything else a fail; its output goes to stderr |
| The remote | Takes an atomic push (`--atomic`); a rejected ref rejects all of it. Each call to it (`fetch`, `ls-remote`, `push`) runs within `--timeout`, kept by the script itself, with no `timeout(1)`; every later network call, such as a pull-request program, goes through the same limit. A password prompt reaches the person as before, within the limit |

## Its tests

```sh
bash ./publication/test-publication.sh  # from the root of the folder or of a worktree
```

Everything they write stays in `./tmp/` of the product, the folder above `./publication/`, with no `TMPDIR` to set.
