#!/usr/bin/env bash
# caw-plan-qa.sh: the plan of the proof of a promotion to qa where the repository is the root of the maintenance: the
# deterministic validations of the difference from the base, never a suite or a test installation (each area was proven
# by the request that changed it). The program the profile names as caller.publication.plans.qa; publication.py runs
# it as <plan> <worktree> <base> <commit>, in a temporary worktree of the commit, the same program at the proof and at
# the publication.
#
# Usage: caw-plan-qa.sh <worktree> <base> <commit>
# Exit: the validations' own: 0 passed; anything else failed; 2 a usage error.
# Example: caw-plan-qa.sh /tmp/publication-x/tree 0123abc 4567def
set -euo pipefail

[ $# -eq 3 ] || { echo "error: usage: caw-plan-qa.sh <worktree> <base> <commit>" >&2; exit 2; }
cd "$1"
# The maintenance's scripts: scripts/, or tests/ in a tree from before their move (a fix of qa or main cut before
# the promotion that carries it; until the request remove-tests-stubs).
dir=scripts
[ -f scripts/check.sh ] || [ ! -f tests/check.sh ] || dir=tests
exec bash "$dir/check.sh" --validations --base "$2" --i18n-pending
