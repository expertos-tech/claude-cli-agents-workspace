# Git flow

How to work with git in this product. Its versions and its changelog: [./CHANGELOG.md](../CHANGELOG.md).

## Branches

| Branch | What it holds |
| --- | --- |
| `developer` | The default branch: all work enters here, and only here |
| `qa` | The release candidate being validated: only a fast-forward to `developer` |
| `main` | The released versions, each tagged `vX.Y.Z`: only a fast-forward to `qa` |
| `<type>/<slug>` | A work branch: one change, from `developer`, its `<type>` one of the commit types below |

None of them is ever rewritten or force-pushed: `developer`, `qa` and `main` move only forward.

## A change

Every change is made in a worktree under `./tmp/`, never directly in the main folder. The main folder stays on
`developer` and only takes fast-forwards.

1. Open its worktree from `developer`:

   ```sh
   git worktree add ./tmp/worktrees/<slug> -b <type>/<slug> developer
   ```

2. Work and commit in `./tmp/worktrees/<slug>`, running what `./change-control/` says before testing and before each
   commit ([./docs/testing.md](testing.md)).
3. Bring it up to date with `developer` in the worktree: `git rebase developer` while the branch was never pushed,
   `git merge developer` once it was. Run what `./change-control/` says for `--base developer`.
4. Take it into `developer` from the main folder, then remove the worktree and the branch:

   ```sh
   git merge --ff-only <type>/<slug>
   git worktree remove ./tmp/worktrees/<slug>
   git branch -d <type>/<slug>
   ```

The repository's first commit, the import of the existing components, is the one commit made in the main folder: a
worktree needs a commit to start from.

## A release: `developer` to `qa` to `main`

1. Cut the version as a change (above), on a work branch `release/<X.Y.Z>`: the `Unreleased` section of
   [./CHANGELOG.md](../CHANGELOG.md) becomes `## X.Y.Z`, in one commit `chore(release): X.Y.Z`, taken into
   `developer`.
2. Move `qa` to it, from the main folder, a fast-forward only: `git fetch . developer:qa`.
3. Validate `qa` in a worktree of it: run what `./change-control/` says for `--base main`. A defect found there is
   fixed as any change, into `developer`, then released again from step 1 as a patch version.
4. Release it, a fast-forward only, and tag it: `git fetch . qa:main`, then `git tag -a vX.Y.Z -m vX.Y.Z main`.

The repository has no remote. When it has one, `developer`, `qa`, `main` and the tags are pushed as they are, never
forced.

## Commits

- Conventional Commits, in English: `<type>(<scope>): <title>`, the scope optional.
- The title: imperative and specific, at most 72 characters, no final period.
- The body: at least one bullet saying what changed and why.
- A commit made by an agent ends its body with the paragraph `[#automatic-agent-commit]`, with no co-author or tool
  trailer.
- One logical change per commit.
- Both paths of a move go in the same commit.
- Never a secret, a `.env` file, a credential or personal data.
- Types: `feat`, `fix`, `docs`, `refactor`, `test`, `chore`, `perf`, `build`, `ci`, `style`.
- Scopes: the component's name (`change-control`, `workbranch`), `docs`, `release`.

Example:

```text
docs(workbranch): add its guide page

- Say how each operation of the package is reached today and the
  contract of each program it is given, so a caller needs no code.

[#automatic-agent-commit]
```
