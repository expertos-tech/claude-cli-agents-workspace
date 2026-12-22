# publication

The publication of a git flow: it moves a chain of branches on a remote (`developer → qa → main`, the names an
input) with their version tags, and never rewrites what is published.

- A promotion moves a branch to the tip of the branch below it, a fast-forward, with its tag (`v1.2.0-rc.1` on `qa`,
  `v1.2.0` on `main`, the templates an input), branch and tag in one atomic push.
- A fix moves a branch above the first to a commit built on its tip, with its tag, and brings it down to every branch
  below (a fast-forward, or a merge commit made from git objects), all in the same atomic push. A way down that
  conflicts is left pending, with the commands for the person to resolve it.
- While a way down is pending (a branch holds commits the branch below it lacks), a fix and a promotion are refused.
- The version comes from the changelog at the commit published: its first version heading, never an `Unreleased`
  section with entries, and never a version that is not newer than the last released.
- Only a commit whose planned proof passed and was recorded is published: the plan, a program given as input, runs in
  a temporary worktree of the commit against the tip it will be published over, and its result is recorded on the
  commit in a notes ref.
- Never a forced push: when one would be needed, it stops, says why and prints the command for the person to run.
- A remote that takes no atomic push (git's own message: the server does not advertise it): the same refs go one at a
  time, the branches first, then each tag, each checked on the remote before the next, so a tag never points at a
  commit outside its branch. A rerun of the same command after a stop skips what is on the remote already at the
  right sha, and stops, moving nothing, when a ref is there at another sha. A remote that takes an atomic push is
  published in one atomic push, as always.

How to run it: [./docs/guide/publication.md](../docs/guide/publication.md).

## What it holds

| File | What it is |
| --- | --- |
| `./publication/publication.py` | The entry: one file, standard library only |
| `./publication/test-publication.sh` | Its tests: scenarios on throwaway repositories (`billing-api`) with a throwaway bare remote, inside `./tmp/` |

## Not met yet

What the rules of [./docs/architecture.md](../docs/architecture.md) and
[./docs/components.md](../docs/components.md) ask and this component does not do yet:

- None known. Limits by design: the proofs are recorded in the notes ref of the repository given and never pushed, so a
  proof recorded in another clone does not count; local branches are never moved (only the remote, the
  remote-tracking refs and the local tags it published); a clean merge of a way down needs no proof, only a merge a
  person resolved does. On a remote that takes no atomic push, a publication is not all or nothing: it is recorded in
  `publication-pending/` of the repository's git folder until its last ref is on the remote, and a stop halfway
  leaves the remote with its first refs (the branches before the tags) until the same command is run again.
