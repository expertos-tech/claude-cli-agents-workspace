#!/usr/bin/env bash
# caw-plan-down-fix.sh: the plan of the proof of a step of a fix's way down resolved in its path, where the repository is
# the root of the maintenance: the validations of the difference against the branch below, never a suite or a test
# installation (its tests are those execute-before-commit.sh names for the path). The program the profile names as
# caller.publication.plans.down-fix; publication.py runs it as <plan> <worktree> <base> <commit>, <base> the tip of the
# branch the step goes into, in a temporary worktree of the commit, the same program at the proof and at the publication.
#
# Usage: caw-plan-down-fix.sh <worktree> <base> <commit>
# Exit: the validations' own: 0 passed; anything else failed; 2 a usage error.
# Example: caw-plan-down-fix.sh /tmp/publication-x/tree 0123abc 4567def
set -euo pipefail

[ $# -eq 3 ] || { echo "error: usage: caw-plan-down-fix.sh <worktree> <base> <commit>" >&2; exit 2; }
cd "$1"
# The maintenance's scripts: scripts/, or tests/ in a tree from before their move (a fix of qa or main cut before
# the promotion that carries it; until the request remove-tests-stubs).
dir=scripts
[ -f scripts/check.sh ] || [ ! -f tests/check.sh ] || dir=tests
exec bash "$dir/check.sh" --validations --base "$2" --i18n-pending
