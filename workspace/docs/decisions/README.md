# Decision records

One record per decision about the workspace itself: a choice that is hard to reverse or that changes how the workspace works (a mechanism added or removed, a test or security policy, the layout). Smaller changes edit the record they adjust. The rule is `rules/docs.md` "Decision records".

## How a record is written

- File: `NNNN-kebab-title.md`, in English. `NNNN` is the next free number, with four digits; `scripts/check-workspace.sh` fails when two records share one.
- Title: `# NNNN Title`, then a `Status:` line: `accepted`, `partly superseded by NNNN` or `superseded by NNNN`.
- Sections: `## Context`, `## Options` (when there was a real choice), `## Decision`, `## Reason`, `## Consequences`, and `## Change history`, one line per later adjustment: `YYYY-MM-DD — what changed — why — who asked`.
- A record another one replaces keeps its file: its `Status:` line changes and its history gets a line pointing to the new one.
- A new record is added to the index below in the same commit.
- Decision records are not translated.

## Index

| No. | Decision | Status |
| --- | --- | --- |
| [0001](0001-base-design.md) | Base design: custom layer, work in clones and a merge gate, hooks, a mandatory core, a read-only installed core updated by `aiwp`, the maintenance at the repository root | partly superseded by 0003, 0004 and 0005 |
| [0002](0002-workspace-projects-and-normalization.md) | Workspace projects: the version marker, the warning at every interaction, `/normalize-projects` in two stages with checkpoint tags, and a gate that judges a normalization on what it adds | partly superseded by 0006 |
| [0003](0003-configurable-rules.md) | Configurable rules: `custom/rules-config.json` turns optional core rules, skills and agents off or replaces a core rule, own items in `custom/my-rules/`, the mandatory core in `rules/manifest.json`, the effective `AGENTS.md` generated in `.claude/` | accepted |
| [0004](0004-autonomous-work-in-the-clone.md) | Autonomous work in the clone: `guard-bash` approves lines that stay in a clone, a prompt shows one thing, a Docker copy per task in an `agent_` group, the final stack only by `/docker-deploy`, the merge only by the person, the merge review by three questions | partly superseded by 0005 and 0006 |
| [0005](0005-validators-refuse-only-hard-rules.md) | Validators refuse only hard rules: the gate, `guard-bash`, the Docker copy and the reviews refuse what a mistake cannot undo or the isolation needs; the rest is a warning and the person decides | partly superseded by 0006 |
| [0006](0006-git-flow.md) | The git flow `developer` → `qa` → `main`: one table of branch types, `/merge` with no parameter, `/promote` and `/bugfix` as the human's orders with no question in between, release candidates, the way down in a chain, three locks, the adoption of `qa` by `/normalize-projects` | accepted |
| [0007](0007-one-repository-per-type.md) | One repository per type for the POCs and the tools: `custom/pocs/` and `custom/tools/`, one folder per item, `custom/` ignoring each whole, later items through a work clone, the gate testing each item a difference touches, item tags `<item>/vX.Y.Z` | accepted |
