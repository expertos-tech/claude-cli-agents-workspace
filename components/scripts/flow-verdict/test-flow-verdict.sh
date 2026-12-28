#!/usr/bin/env bash
# Scenarios of flow-verdict.py in a throwaway repository (acme, billing-api): each judges one command line and checks
# what the report says and its exit code.
# Usage: bash test-flow-verdict.sh --tmp <folder>
# --tmp <folder>: an existing folder outside the components' folder (the folder above ./flow-verdict/), required,
# with no fallback. Everything the run writes stays in a folder of its own made there, its temporary folders
# through TMPDIR too; it removes that folder when it ends.
# Exit: 0 every case passed; 1 a case failed; 2 a usage error.
# The single quotes keep literal $ on purpose: lines to judge, programs written to a file.
# shellcheck disable=SC2016
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TOOL="$HERE/flow-verdict.py"
usage() {
  echo "usage: test-flow-verdict.sh --tmp <folder>" >&2
  exit 2
}
tmp=""
while [ $# -gt 0 ]; do
  case "$1" in
    --tmp)
      [ $# -ge 2 ] || usage
      tmp="$2"
      shift 2
      ;;
    --help | -h)
      sed -n '2,8p' "$0" | sed 's/^# \{0,1\}//'
      exit 0
      ;;
    *) usage ;;
  esac
done
[ -n "$tmp" ] || usage
[ -d "$tmp" ] || {
  echo "test-flow-verdict.sh: --tmp $tmp: not a folder" >&2
  exit 2
}
TMP_ROOT="$(cd "$tmp" && pwd -P)"
case "$TMP_ROOT/" in
  "$(cd "$HERE/.." && pwd -P)"/*)
    echo "test-flow-verdict.sh: --tmp $tmp: inside the components' folder" >&2
    exit 2
    ;;
esac
WORK="$(mktemp -d "$TMP_ROOT/test-flow-verdict.XXXXXX")" || exit 2
trap 'rm -rf "$WORK"' EXIT
export TMPDIR="$WORK/tmp"
mkdir -p "$TMPDIR"
# git never walks up out of the folder holding the run's folder: a git command in a folder of the run that is no
# repository fails ("not a git repository") instead of reaching the repository holding it; no global or system
# configuration is read or written. Absolute and real, as git takes it.
GIT_CEILING_DIRECTORIES="$TMP_ROOT"
export GIT_CEILING_DIRECTORIES GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
# A signal stops the run between two of its commands, and first ends the tests it started in the background (each
# with what it runs): no test still writes when the EXIT trap removes the run's folder.
stop() {
  trap - INT TERM HUP
  local job
  for job in $(jobs -p); do kill -TERM -- "-$job" 2>/dev/null || kill -TERM "$job" 2>/dev/null || true; done
  wait || true
  exit "$1"
}
trap 'stop 130' INT
trap 'stop 143' TERM
trap 'stop 129' HUP
fails=0
passes=0

ok() { passes=$((passes + 1)); }
bad() {
  fails=$((fails + 1))
  echo "FAIL [$CASE] $1"
}
has() { if grep -qF -- "$1" <<<"$OUT"; then ok; else bad "missing: $1"; fi; }
hasnt() { if grep -qF -- "$1" <<<"$OUT"; then bad "unexpected: $1"; else ok; fi; }
rc_is() { if [ "$RC" -eq "$1" ]; then ok; else bad "exit $RC, want $1"; fi; }
# judge <line> [options...]: runs the tool on the repository with the flow's table and the rules.
judge() {
  local line="$1"
  shift
  OUT="$(python3 -I -B "$TOOL" "$R" --table "$TABLE" --rules "$RULES" --line "$line" "$@" 2>&1)"
  RC=$?
}
g() { git -C "$R" -c user.name=t -c user.email=t@example.com "$@"; }

# The repository: developer, qa and main on one commit, a tag, and the work branch feat/billing-api checked out.
R="$WORK/acme"
git init -q -b developer "$R"
echo 'billing-api' >"$R/README.md"
g add -A
g commit -qm 'docs: start billing-api'
echo 'v2' >>"$R/README.md"
g commit -qam 'docs: second line'
g branch qa
g branch main
g branch release/1.0
g tag -a v1.0.0 -m v1.0.0
g tag note-1
g switch -qc feat/billing-api
mkdir -p "$WORK/other"
git init -q "$WORK/other"
# The flow's table, as the flow program reads it, and the verdict's rules.
TABLE="$WORK/flow.json"
cat >"$TABLE" <<'EOF'
{
  "permanent": ["developer", "qa", "main", "release/*"],
  "types": {"feat": "developer", "fix": "developer"},
  "slug": "^[a-z0-9][a-z0-9._-]*$"
}
EOF
RULES="$WORK/verdict.json"
cat >"$RULES" <<'EOF'
{
  "tags": ["v*"],
  "allow": [
    {"kinds": ["root"], "branches": ["developer"], "actions": ["merge-ff-only", "pull-ff-only"]},
    {"kinds": ["promotion"], "branches": ["qa", "main"], "tags": ["v*"], "actions": ["push", "tag-create"]}
  ]
}
EOF

CASE='no move'
judge 'git status && git log --oneline -3'
rc_is 0
has 'VERDICT: allowed'
has '  (none)'

CASE='push of a permanent branch'
judge 'git push origin main'
rc_is 1
has 'branch main: push to origin, refused, by: git push origin main'
has 'VERDICT: refused'
has 'the flow allows it for none of the kinds given (no kind was given)'

CASE='push of the work branch, forced, with a redirection'
judge 'git push --force origin feat/billing-api 2>&1'
rc_is 0
has 'VERDICT: allowed'

CASE='push with no refspec, from the work branch and from a permanent one'
judge 'git push'
rc_is 0
judge 'git switch main && git push'
rc_is 1
has 'branch main: push to origin, refused'

CASE='push of HEAD to a permanent branch, and a glob permanent'
judge 'git push origin HEAD:refs/heads/qa'
rc_is 1
has 'branch qa: push to origin'
judge 'git push origin release/1.0'
rc_is 1
has 'branch release/1.0: push to origin'

CASE='push deletions and a forced push'
judge 'git push origin :qa'
has 'branch qa: push-delete to origin'
judge 'git push origin --delete main'
has 'branch main: push-delete to origin'
judge 'git push origin +developer'
has 'branch developer: push-force to origin'
rc_is 1

CASE='push of tags: only the tags the table judges'
judge 'git push --tags'
rc_is 1
has 'tag v1.0.0: push to origin'
hasnt 'note-1'
judge 'git push origin note-1'
rc_is 0

CASE='a dry-run push moves nothing'
judge 'git push -n origin main'
rc_is 0

CASE='tags: create, list, delete'
judge 'git tag -a v2.0.0 -m v2.0.0'
rc_is 1
has 'tag v2.0.0: tag-create, refused'
judge 'git tag -l'
rc_is 0
judge 'git tag -d v1.0.0'
has 'tag v1.0.0: tag-delete'
judge 'git tag note-2'
rc_is 0

CASE='branches: delete, force, rename, create'
judge 'git branch -D qa'
rc_is 1
has 'branch qa: branch-delete'
judge 'git branch -d feat/billing-api'
rc_is 0
judge 'git branch -f main HEAD~1'
has 'branch main: branch-force'
judge 'git branch -m main old'
has 'branch main: branch-rename'
judge 'git branch -dr origin/main'
rc_is 0
judge 'git checkout -B qa'
has 'branch qa: branch-force'
judge 'git switch -c feat/invoices'
rc_is 0

CASE='reset of the current branch'
judge 'git switch main && git reset --hard HEAD~1'
rc_is 1
has 'branch main: reset'
judge 'git switch main && git reset --hard'
rc_is 0
judge 'git switch main && git reset HEAD README.md'
rc_is 0
judge 'git reset --hard HEAD~1'
rc_is 0

CASE='commit, merge and rebase on a permanent branch'
judge 'git switch developer && git commit -m x'
has 'branch developer: commit, refused'
judge 'git switch developer && git commit --dry-run'
rc_is 0
judge 'git rebase developer main'
has 'branch main: rebase'
judge 'git switch main && git merge --squash feat/billing-api'
rc_is 0

CASE='the kinds: an allow rule for one kind'
judge 'git switch developer && git merge --ff-only feat/billing-api' --kind root
rc_is 0
has 'KINDS: root'
has 'branch developer: merge-ff-only, allowed'
judge 'git switch developer && git merge --ff-only feat/billing-api' --kind clone
rc_is 1
has 'the flow allows it for none of the kinds given (clone)'
judge 'git switch developer && git merge feat/billing-api' --kind root
rc_is 1
has 'branch developer: merge, refused'
judge 'git push origin qa && git tag v2.0.0' --kind clone --kind promotion
rc_is 0
has 'KINDS: clone, promotion'

CASE='fetch into a local branch'
judge 'git fetch . developer:qa'
rc_is 1
has 'branch qa: fetch, refused'
judge 'git fetch origin'
rc_is 0

CASE='update-ref'
judge 'git update-ref refs/heads/main HEAD'
has 'branch main: update-ref'
judge 'git update-ref --stdin'
rc_is 1
has 'cannot tell'

CASE='what cannot be told is refused'
judge 'git push origin $BRANCH'
rc_is 1
has "cannot tell: git push origin '\$BRANCH'"
judge 'git push origin $(git branch --show-current)'
rc_is 1
judge 'echo main | xargs git push origin'
rc_is 1
has 'xargs gives it arguments the line does not show'
judge 'git commit -m "$MESSAGE"'
rc_is 0
judge 'git push origin "main'
rc_is 1
has 'the line cannot be read'

CASE='with no rules: every tag judged, nothing allowed'
OUT="$(python3 -I -B "$TOOL" "$R" --table "$TABLE" --kind root --line 'git tag note-2 && git push origin developer' 2>&1)"
RC=$?
rc_is 1
has 'tag note-2: tag-create, refused'
has 'branch developer: push to origin, refused'

CASE='where the command runs'
judge "git -C $WORK/other push origin main"
rc_is 1
has 'not in the repository judged'
judge "cd $WORK/other && git push origin main"
rc_is 1
judge "(cd $WORK/other && git status) && git push origin feat/billing-api"
rc_is 0
judge "git -C $WORK/other switch main"
rc_is 0
mkdir -p "$R/docs"
OUT="$(python3 -I -B "$TOOL" "$R/docs" --table "$TABLE" --line 'cd .. && git -C docs push origin main' 2>&1)"
RC=$?
rc_is 1
has 'branch main: push to origin'
judge 'git --git-dir=/elsewhere push origin main'
rc_is 1

CASE='wrapped and nested commands'
judge "bash -c 'git push origin qa'"
has 'branch qa: push to origin'
judge 'GIT_TRACE=1 env -i command git push origin main'
has 'branch main: push to origin'
judge 'git -c alias.ship="push origin main" ship'
has 'branch main: push to origin, refused, by: git -c'
judge "git -c alias.ship='!git push origin qa' ship"
has 'branch qa: push to origin'
judge "$(printf 'cat <<EOF\ngit push origin main\nEOF\ngit status')"
rc_is 0

CASE='json and dry-run give the same verdict, deterministic'
judge 'git push origin main' --json
rc_is 1
has '"verdict": "refused"'
has '"action": "push"'
first="$OUT"
judge 'git push origin main' --json --dry-run
rc_is 1
if [ "$OUT" = "$first" ]; then ok; else bad 'a second run differs'; fi

CASE='the repository is left as it was'
judge 'git switch main && git reset --hard HEAD~1 && git tag v9'
if [ "$(g symbolic-ref --short HEAD)" = 'feat/billing-api' ] &&
  [ "$(g rev-parse main)" = "$(g rev-parse developer)" ] && ! g show-ref -q --verify refs/tags/v9; then
  ok
else
  bad 'the repository changed'
fi

CASE='usage errors'
OUT="$(python3 -I -B "$TOOL" "$R" --line 'git status' 2>&1)"
RC=$?
rc_is 2
OUT="$(python3 -I -B "$TOOL" "$WORK/none" --table "$TABLE" --line 'git status' 2>&1)"
RC=$?
rc_is 2
OUT="$(python3 -I -B "$TOOL" "$WORK" --table "$TABLE" --line 'git status' 2>&1)"
RC=$?
rc_is 2
has 'not in a git repository'
echo '{"types": {}}' >"$WORK/bad.json"
OUT="$(python3 -I -B "$TOOL" "$R" --table "$WORK/bad.json" --line 'git status' 2>&1)"
RC=$?
rc_is 2
has '"permanent" is needed'
echo '{"tag": ["v*"]}' >"$WORK/bad.json"
OUT="$(python3 -I -B "$TOOL" "$R" --table "$TABLE" --rules "$WORK/bad.json" --line 'git status' 2>&1)"
RC=$?
rc_is 2
has 'unknown keys tag'
echo '{"allow": [{"branch": ["main"], "actions": ["push"]}]}' >"$WORK/bad.json"
OUT="$(python3 -I -B "$TOOL" "$R" --table "$TABLE" --rules "$WORK/bad.json" --line 'git status' 2>&1)"
RC=$?
rc_is 2
has 'allow rule 1'
OUT="$(python3 -I -B "$TOOL" --help 2>&1)"
RC=$?
rc_is 0
has 'Exit: 0 allowed; 1 refused; 2 a usage error'

echo "flow-verdict: $passes passed, $fails failed"
[ "$fails" -eq 0 ]
