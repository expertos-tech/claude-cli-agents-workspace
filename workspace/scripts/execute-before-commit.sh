#!/usr/bin/env bash
# Prints the test rules and the local changes of a work branch: what to test, and nothing more.
#
# Usage: bash scripts/execute-before-commit.sh <path> <branch>
#   <path>    the folder where the work branch is checked out
#   <branch>  the name of that work branch (the path must be on it)
#
# The diff is every local change against the last commit of the branch: staged, not staged and new files (those
# .gitignore ignores left out), read through a temporary git index, so the real index is never touched.
# On main it prints nothing and exits 0.
#
# Exit: 0 the rules printed (or nothing to test); 1 not a git repository, no commit, or the path on another branch;
# 2 usage.
set -euo pipefail

usage() { sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//'; }

case "${1:-}" in
  -h | --help) usage; exit 0 ;;
esac
[ $# -eq 2 ] && [ -n "$1" ] && [ -n "$2" ] || { usage >&2; exit 2; }
path="$1"
branch="$2"

if [ "$branch" = "main" ]; then
  exit 0
fi

git -C "$path" rev-parse --is-inside-work-tree > /dev/null 2>&1 || { echo "refused: $path is not a git repository" >&2; exit 1; }
head="$(git -C "$path" rev-parse --verify -q --short HEAD)" || { echo "refused: $path has no commit yet" >&2; exit 1; }
current="$(git -C "$path" symbolic-ref -q --short HEAD || true)"
[ "$current" = "$branch" ] || { echo "refused: $path is on ${current:-a detached HEAD}, not on $branch" >&2; exit 1; }

top="$(git -C "$path" rev-parse --show-toplevel)"
tmp="$(mktemp -d "${TMPDIR:-/tmp}/execute-before-commit.XXXXXX")"
trap 'rm -rf "$tmp"' EXIT
export GIT_INDEX_FILE="$tmp/index"
# The output is printed whole, never through a pager: the one who runs it reads it all.
export GIT_PAGER=cat PAGER=cat
git -C "$top" read-tree HEAD
git -C "$top" add -A
diff_opts=(--no-pager -c core.quotepath=off diff --cached --no-color --no-ext-diff HEAD)

cat << EOF
# MANDATORY: TEST RULES

Running this script is mandatory after source code, a script, a configuration or a document is created or changed:
right BEFORE running any test and, when no test ran on the current changes, BEFORE the commit on the work branch.
Every subagent gets, in its brief, how to run this script and the duty to run it.

Work branch: $branch at $path

EOF

if git -C "$top" diff --cached --quiet HEAD; then
  echo "Nothing to test: no local change against $head."
  exit 0
fi

cat << 'EOF'
## WHAT CHANGED

EOF
git -C "$top" "${diff_opts[@]}" --stat=120

cat << 'EOF'

## HARD RULE: TEST ONLY WHAT IS IN THE DIFF BELOW, NOTHING MORE

How to test:
1. Build the code, when the project has a build.
2. Create or update the unit tests of the changed code, where the project has a test framework.
3. Run only the tests of the new or changed modules, by name (a file, a class, an --only).
4. Find where the changed code is called and run the tests of those call sites too, only those.
5. A changed document: the lint of that file alone and the links it holds.

Forbidden:
- Running a whole suite, the gate or a full validation.
- Running again a test of code that is not in the diff.
- Running again what already passed with no change since.

EOF
echo "## DIFF (local changes against $head, the last commit of the work branch)"
echo
git -C "$top" "${diff_opts[@]}"
