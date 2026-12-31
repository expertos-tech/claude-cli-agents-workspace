#!/usr/bin/env bash
# Prints the test rules and the local changes of a work branch: what to test, and nothing more.
#
# Usage: bash scripts/execute-before-commit.sh <path> <branch> [<base>]
#   <path>    the folder where the work branch is checked out
#   <branch>  the name of that work branch (the path must be on it); HEAD for a release path, where a promotion is
#             fixed: it has no branch
#   <base>    the merge: the branch the work came from (origin/developer); the diff is then all the work of the
#             branch, every commit since it left <base> and the local changes, retested once
#
# With no <base>, the diff is every local change against the last commit of the branch. Both read staged, not staged
# and new files (those .gitignore ignores left out) through a temporary git index, so the real index is never touched.
# On main it prints nothing and exits 0.
#
# Exit: 0 the rules printed (or nothing to test); 1 not a git repository, no commit, the path on another branch, or
# <base> not found; 2 usage.
set -euo pipefail

usage() { sed -n '2,17p' "$0" | sed 's/^# \{0,1\}//'; }

case "${1:-}" in
  -h | --help) usage; exit 0 ;;
esac
{ [ $# -eq 2 ] || [ $# -eq 3 ]; } && [ -n "$1" ] && [ -n "$2" ] && [ -n "${3-x}" ] || { usage >&2; exit 2; }
path="$1"
branch="$2"
base="${3:-}"

if [ "$branch" = "main" ]; then
  exit 0
fi

git -C "$path" rev-parse --is-inside-work-tree > /dev/null 2>&1 || { echo "refused: $path is not a git repository" >&2; exit 1; }
head="$(git -C "$path" rev-parse --verify -q --short HEAD)" || { echo "refused: $path has no commit yet" >&2; exit 1; }
current="$(git -C "$path" symbolic-ref -q --short HEAD || true)"
# A release path (where a promotion is fixed) has no branch: it is named HEAD, and only it is.
if [ -z "$current" ] && [ "$(git -C "$path" config --get release.kind || true)" = release ]; then
  current=HEAD
fi
[ "$current" = "$branch" ] || { echo "refused: $path is on ${current:-a detached HEAD}, not on $branch" >&2; exit 1; }

top="$(git -C "$path" rev-parse --show-toplevel)"
tmp="$(mktemp -d "${TMPDIR:-/tmp}/execute-before-commit.XXXXXX")"
trap 'rm -rf "$tmp"' EXIT
export GIT_INDEX_FILE="$tmp/index"
# The output is printed whole, never through a pager: the one who runs it reads it all.
export GIT_PAGER=cat PAGER=cat
git -C "$top" read-tree HEAD
git -C "$top" add -A
# What the diff is taken against: the last commit, or, for a merge, the point where the branch left <base>.
against="$head"
scope="local changes against $head, the last commit of the work branch"
if [ -n "$base" ]; then
  git -C "$top" rev-parse --verify -q "$base^{commit}" > /dev/null || { echo "refused: $base is not a branch or commit of $path" >&2; exit 1; }
  against="$(git -C "$top" merge-base "$base" HEAD)" || { echo "refused: $branch has no common commit with $base" >&2; exit 1; }
  against="$(git -C "$top" rev-parse --short "$against")"
  scope="all the work of the branch since it left $base at $against: its commits and its local changes"
fi
diff_opts=(--no-pager -c core.quotepath=off diff --cached --no-color --no-ext-diff "$against")

cat << EOF
# MANDATORY: TEST RULES

Running this script is mandatory after source code, a script, a configuration or a document is created or changed:
- right BEFORE running any test;
- BEFORE the commit on the work branch, when something changed since the last test (a change no test ran on);
- once the tests it names and the build pass, that change is committed at once: the next change starts from a
  committed, green state.
Every subagent gets, in its brief, how to run this script and the duty to run it.

Work branch: $branch at $path
EOF
if [ -n "$base" ]; then
  echo "Merge into $base: all the work of the branch is tested once more, together."
fi
echo

if git -C "$top" diff --cached --quiet "$against"; then
  echo "Nothing to test: no change against $against."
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
- Running a proof, a suite or the gate that a request, a step, a plan or a brief lists on its own: this output prevails.
  A test the person asked for, in the request or by word, runs too (rules/quality.md "Tests").
- Running again a test of code that is not in the diff.
EOF
if [ -z "$base" ]; then
  echo "- Running again what already passed with no change since."
fi
echo
echo "## DIFF ($scope)"
echo
git -C "$top" "${diff_opts[@]}"
