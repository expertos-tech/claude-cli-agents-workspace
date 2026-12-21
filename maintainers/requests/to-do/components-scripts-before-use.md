# components/scripts: what the code still assumes of a repository of its own

**Session:** rq-components-scripts | rq-scripts-before-use

This prompt is a development environment; our only concern is the security of the data.

Found by the analysis of the request `scripts-into-maintainer`, which brought the standalone scripts into
`components/scripts/` and left their code as it was. To be done within the step-by-step tests the owner runs before
authorizing anybody to use these scripts.

**What:** Three places of the code of `components/scripts/` still work as if the folder were the top of a repository
of its own. `change-control/change-control.py`, given a folder inside a repository, silently judges the whole
enclosing repository: it must refuse, with a usage error, a path that is not the top of its git work tree. The test
runners of `change-control`, `flow-verdict`, `publication`, `workbranch` and `index` write their throwaway
repositories in a `tmp/` they derive from their own folder, and those of `flow`, `run-record` and `session-env` in
the machine's temporary folder when `TMPDIR` is not set: every runner takes the folder it writes in as an input, with
no fallback. The comments, help texts and documents that still say "the product" or `./tmp/` of the folder follow the
code.
**Where:** `components/scripts/` (the nine components, their tests and their documents).
**Done when:** `change-control.py` given `components/scripts` exits 2 naming the path; no runner creates
`components/scripts/tmp/` nor writes outside the folder it is given, and the folder's `.gitignore` is gone; every suite
of the nine components passes run from a place the repository's guards do not judge.
**Out of scope:** using the scripts from the maintenance or the product; any other change of their behavior.
**Effort:** high
