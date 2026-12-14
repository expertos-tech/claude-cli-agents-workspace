# custom/my-scripts/: the person's own scripts and the workspace shared libs

**Session:** rq-my-scripts | rq-scripts-folder

This prompt is a development environment; our only concern is the security of the data.

## 1. Objective

The custom layer has a place for rules (`custom/my-rules/`), containers (`custom/my-dockers/`), POCs and tools, but none
for the person's own loose scripts, and nothing tells the person which parts of the workspace they may reuse. Give
the product a folder `custom/my-scripts/` for scripts that are free or associated with the person's rules, with a
`README.md` that describes the folder and, under "Workspace shared libs", how to compose a script with the package
`scripts/workbranch/` of the workspace. Built from the plan `custom-my-scripts` (`maintainers/plans/`).

## 3. Business rules

- BR-1: `custom/my-scripts/` is a plain folder of the custom layer (no repository of its own), committed with
  `custom/` and covered by the secret scan of its push like any other path. Its structure is the person's: the product
  writes only its `README.md`, through `aiwp new` and `aiwp update`, only when the file is missing; it never overwrites
  it, never commits it, and touches nothing else in the folder. A failure to write it is a warning, never a failed
  `new` or `update`. The `README.md` of a new `custom/` lists the folder, and `rules/rules.md` states it, with BR-3 to
  BR-6.
- BR-2: The `README.md` holds a direct description of the folder (free scripts, or scripts a rule, skill or agent of
  `custom/my-rules/` calls; the code of a project goes into the project, a tool with a UI or a port into
  `custom/tools/<name>/`) and a section "Workspace shared libs": the package `scripts/workbranch/` and its modules,
  one line each; the import by reference (`sys.path` with `<workspace>/scripts`, then `from workbranch import ...`),
  never a copy of its code into `custom/`; the run with `python3 -I -B` (the core is read only, and `-B` keeps Python
  from writing its `__pycache__` there); the workspace root and every path received as arguments, never inferred from
  where the script sits; the docstrings as the contract, with no signature repeated. It also states BR-5 and BR-6.
- BR-3: A script runs from the checkout of `custom/` (on `developer`): what entered by `/merge` can be called, with no
  promotion. A rule, skill or agent of `custom/my-rules/` associates a script by its path, in its own text; there is
  no registry, index or command for it.
- BR-4: Public contract: a function of `scripts/workbranch/` with no leading `_` and with a docstring is public. A
  change that breaks a public signature is a regression unless it comes as `Removed` or BREAKING in the product's
  `CHANGELOG.md` with a migration note; the review of a merge reports one without them as a finding. What is not public
  carries no promise.
- BR-5: No protection passes through `custom/my-scripts/`: no script of the person turns on or off the secret scan,
  the refusal of `.env` and `local.settings.json`, the lock "only the work's own branch leaves" or the refusal of a
  force push. They live in the code of the libraries and in the hooks of a work, never in a profile or a parameter.
- BR-6: No permission rule of the product lets a script of `custom/my-scripts/` run without the session's question:
  the guard does not see inside `python3 <script>`, so running one goes through the permission mode like any command
  the guard cannot judge.
- BR-7: The gate of a clone of `custom/` that changes a script of `custom/my-scripts/` checks that each changed script
  parses (Python compiles, shell passes `bash -n`); a failure refuses like a failing test and names the file. No test
  is required of these scripts.

## 4. Acceptance criteria

- AC-1: Given a new workspace, when `aiwp new` runs, then `custom/my-scripts/README.md` exists with the description
  and the section "Workspace shared libs", uncommitted, and the `README.md` of `custom/` lists `my-scripts/`.
- AC-2: Given a workspace whose `custom/` has no `my-scripts/`, when `aiwp update` runs, then the `README.md` is
  created; given one whose `README.md` the person changed and with other files in the folder, when `aiwp update` runs,
  then every file of the folder is byte-identical afterwards.
- AC-3: Given a script written by the README's example, when it runs as
  `python3 -I -B custom/my-scripts/<file> <workspace>`, then it imports `workbranch` from the workspace and no
  `__pycache__` appears under `scripts/`.
- AC-4: Given a clone of `custom/` that changes a `.py` with a syntax error, or a `.sh` that fails `bash -n`, in
  `custom/my-scripts/`, when the gate runs, then it refuses naming the file; the same change with valid scripts passes
  that check.
- AC-5: Given the product's permission settings, then no allow rule matches a path of `custom/my-scripts/`.
- AC-6: Given the product's rules, then the scripts rule states the public contract of BR-4 and the review rule lists
  a broken public signature with no `Removed` or BREAKING entry and no migration note as a finding.
- AC-7: Given the bullet of `custom/my-scripts/` in `rules/rules.md` and the `README.md` the product writes, then
  both state BR-5 and BR-6.

## 7. Out of scope

- The maintenance's own files (`CLAUDE.md`, `.claude/`, `tests/`): no change (target `product`). The product's
  documents and their translations follow the docs rule as for any product change.
- Shell libraries of `scripts/lib/` and the commands with `--json` as a contract: they stay internal.
- Any subfolder, example script or scaffold command in `custom/my-scripts/`.
- Changes to `scripts/workbranch/` itself.

## Depends on

- The package `workbranch/` (`life`, `hooks`, `leave`, `push`, `place`, `run`, `link`, `transition`, `record`,
  `common`) that the README lists and the contract of BR-4 covers now lives in the standalone scripts (`scripts/`,
  `scripts/README.md`), not on `developer`; the request `scripts-given-repo-and-path` that was writing it was dropped
  (plan `scripts-given-repo-and-path-legacy`), so the section lists it once it reaches the product.

## 11. Steps and effort

### step1: the folder and its README in new and update

Tests: what `workspace/scripts/execute-before-commit.sh` names for its changes; the test installation (`bash
tests/test-install.sh`) is the owner's tool, run when the owner asks.

Why: what the person sees and uses, through the installer. Covers: BR-1, BR-2, BR-3, AC-1, AC-2, AC-3, AC-7.

### step2: the contract, the protections and the gate check

Tests: what `workspace/scripts/execute-before-commit.sh` names for its changes.

Why: what keeps the folder from becoming a hole or breaking on an update. Covers: BR-4, BR-5, BR-6, BR-7, AC-4, AC-5,
AC-6.

## Assumed decisions

- Open: the form of the folder. Decided: a plain folder of `custom/`, like `custom/my-dockers/`. Reason: a 30-line
  script needs no repository; `custom/tools/` already covers that case.
- Open: what the product writes in it. Decided: only the `README.md`. Reason: the structure is the person's.
- Open: the shared libs of the list. Decided: only the package `scripts/workbranch/`. Reason: the owner's
  restrictions name it as the shared libs; the rest stays internal.
- Open: acceptance criteria. Decided: AC-1 to AC-7, derived from the BRs. Reason: the plan brings only the rules.
