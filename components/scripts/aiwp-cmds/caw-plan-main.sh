#!/usr/bin/env bash
# caw-plan-main.sh: the plan of the proof of a production where the repository is the root of the maintenance: the
# strict deterministic validations of what it promotes, from the newest final tag main holds (the maintenance's, else
# the product's, else main itself), never a suite or a test installation (each area was proven by the request that
# changed it). The program the profile names as caller.publication.plans.main; publication.py runs it as
# <plan> <worktree> <base> <commit>, <base> the tip of main, in a temporary worktree of the commit, the same program at
# the proof and at the publication. The documents are proven by the publication itself.
#
# Usage: caw-plan-main.sh <worktree> <base> <commit>
# Exit: the validations' own: 0 passed; anything else failed; 2 a usage error.
# Example: caw-plan-main.sh /tmp/publication-x/tree 0123abc 4567def
set -euo pipefail

[ $# -eq 3 ] || { echo "error: usage: caw-plan-main.sh <worktree> <base> <commit>" >&2; exit 2; }
cd "$1"
# The maintenance's scripts: scripts/, or tests/ in a tree from before their move (a fix of qa or main cut before
# the promotion that carries it; until the request remove-tests-stubs).
dir=scripts
[ -f scripts/check.sh ] || [ ! -f tests/check.sh ] || dir=tests
from=""
for series in vm v; do
  from="$(git tag --merged "$2" --list "${series}[0-9]*" --sort=-v:refname | { grep -v -- '-rc' || true; } | head -n 1)"
  [ -z "$from" ] || break
done
exec bash "$dir/check.sh" --validations --base "${from:-$2}"
