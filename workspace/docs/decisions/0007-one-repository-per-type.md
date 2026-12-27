# 0007 One repository per type for the POCs and the tools

Status: accepted

## Context

Each POC of `custom/pocs/` and each tool of `custom/tools/` was a git repository of its own, ignored by `custom/`
through one line per item. A person with many POCs had as many remotes to create, as many repositories to adopt and
promote, and as many tag series to keep; a piece of work that touched two POCs needed two clones, two merges and two
promotions, and the gate of one repository had no way to test a change that crossed items.

## Options

1. Keep one repository per item: nothing to migrate, but every cost above stays.
2. One repository for both types: one remote, but a POC and a tool have different lives (a POC is thrown away, a tool
   is kept) and one item's leftovers would block the other type's merges.
3. `custom/` tracking the items again: no extra repository, but every POC change would go through the custom layer's
   registry and its promotion, which moves the person's container stacks.
4. One repository per type: `custom/pocs/` holding every POC and `custom/tools/` every tool, one folder per item.

## Decision

Option 4.

- `custom/pocs/` and `custom/tools/` are each one git repository (a type repository), one top folder per item, with
  the type index `README.md` and a `.gitignore` at the root (the one that keeps excluded POCs outside the workspace).
  `custom/` ignores each one whole: one line, `/pocs/` or `/tools/`, in `custom/.gitignore`.
- Each follows the flow without `qa` of the custom layer (the kind `custom`): `developer` and `main`, a work branch in
  a clone of the type repository, `/merge` into `developer`, and the promotion straight to `main`. Born with
  `developer` and `main` and no remote; the person gives it one, as for `custom/`.
- The first item of a type makes the repository (`scripts/init-repo.sh`, through `scripts/custom-repos.sh apply
  custom/<type>`, which carries the history of the folder in `custom/`). Every later item goes in through a work clone
  of it and `/merge`, never a commit of a script on `developer`.
- The gate of a type repository runs the test of each item the difference touches: the first fenced block under
  `## How to test` of the item's README (`scripts/type-repo.py`), or `--item-test <item>=<command>`. A difference in
  several items is no refusal; an item with no command refuses before any test runs. The placeholder `init-repo.sh`
  writes in a new README (a block of comments alone) is no command: an item new in the difference that still holds it
  is skipped and said so, never shown as tested.
- The versions of an item are tagged per item, `<item>/vX.Y.Z`, by the promotion of its type repository; the names
  `down` and `ai-workspace-migration` are refused for an item, so its tags never read as a tag of the flow.

## Reason

One remote, one adoption and one promotion per type instead of per item, and a change that crosses items is one
clone, one merge and one gate that tests every item it touches. The README stays the one source of an item's test.
Keeping the types apart keeps a disposable POC from blocking a kept tool, and the custom layer's promotion, which the
container stacks follow, out of the POCs' work.

## Consequences

- One item's leftovers in the checkout of a type repository (a change not committed) block the merges of every item
  of that type until they are committed or removed.
- A POC whose README has no fenced block under `## How to test`, or only the placeholder once the POC is on
  `developer`, is refused by the gate until it gets its command, or `--item-test` gives it.
- A POC or tool an older core made a repository of its own still opens and merges as before until the update brings
  it into the repository of its type; that repository is kept, never deleted.

## Change history
