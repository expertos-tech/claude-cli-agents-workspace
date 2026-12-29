#!/usr/bin/env bash
# caw-plan-fix-qa.sh: the plan of the proof of a fix of qa where the repository is the root of the maintenance: the check
# of a merge of the fix against the base, the validations of the difference and its tests, never a suite or a test
# installation. The program the profile names as caller.publication.plans.fix-qa; publication.py runs it as
# <plan> <worktree> <base> <commit>, in a temporary worktree of the commit, the same program at the proof and at the
# publication.
#
# Usage: caw-plan-fix-qa.sh <worktree> <base> <commit>
# Exit: the check's own: 0 passed; anything else failed; 2 a usage error.
# Example: caw-plan-fix-qa.sh /tmp/publication-x/tree 0123abc 4567def
set -euo pipefail

[ $# -eq 3 ] || { echo "error: usage: caw-plan-fix-qa.sh <worktree> <base> <commit>" >&2; exit 2; }
cd "$1"
# The maintenance's scripts: scripts/, or tests/ in a tree from before their move (a fix of qa or main cut before
# the promotion that carries it; until the request remove-tests-stubs).
dir=scripts
[ -f scripts/check.sh ] || [ ! -f tests/check.sh ] || dir=tests
exec bash "$dir/check.sh" --merge --base "$2" --i18n-pending
