#!/usr/bin/env bash
# Scenarios of flow.py in throwaway repositories (acme, billing-api): each answers one command from a table and checks
# its output and exit code; the last one gives the same calls to a bound launcher and to the git flow stand-in of
# ./workbranch/tests/standins/git_flow.py, the contract flow.py answers.
# Usage: bash test-flow.sh --tmp <folder>
# --tmp <folder>: an existing folder outside the components' folder (the folder above ./flow/), required,
# with no fallback. Everything the run writes stays in a folder of its own made there, its temporary folders
# through TMPDIR too; it removes that folder when it ends.
# Exit: 0 every case passed; 1 a case failed; 2 a usage error.
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TOOL="$HERE/flow.py"
STANDIN="$HERE/../workbranch/tests/standins/git_flow.py"
usage() {
  echo "usage: test-flow.sh --tmp <folder>" >&2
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
      sed -n '2,9p' "$0" | sed 's/^# \{0,1\}//'
      exit 0
      ;;
    *) usage ;;
  esac
done
[ -n "$tmp" ] || usage
[ -d "$tmp" ] || {
  echo "test-flow.sh: --tmp $tmp: not a folder" >&2
  exit 2
}
TMP_ROOT="$(cd "$tmp" && pwd -P)"
case "$TMP_ROOT/" in
  "$(cd "$HERE/.." && pwd -P)"/*)
    echo "test-flow.sh: --tmp $tmp: inside the components' folder" >&2
    exit 2
    ;;
esac
WORK="$(mktemp -d "$TMP_ROOT/test-flow.XXXXXX")" || exit 2
trap 'rm -rf "$WORK"' EXIT
export TMPDIR="$WORK/tmp"
mkdir -p "$TMPDIR"
export LC_ALL=C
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
has() { if grep -qF -- "$1" <<<"$OUT"; then ok; else bad "missing: $1 (got: $OUT)"; fi; }
is() { if [ "$OUT" = "$1" ]; then ok; else bad "output '$OUT', want '$1'"; fi; }
rc_is() { if [ "$RC" -eq "$1" ]; then ok; else bad "exit $RC, want $1 (got: $OUT)"; fi; }
# flow <table> <args>: runs flow.py with the table, stdout and stderr in OUT, the exit code in RC.
flow() {
  local table="$1"
  shift
  OUT="$(python3 -I -B "$TOOL" --table "$table" "$@" 2>&1)"
  RC=$?
}
g() { git -C "$R" -c user.name=t -c user.email=t@example.com "$@"; }

TABLE="$WORK/flow.json"
cat >"$TABLE" <<'EOF'
{"permanent": ["developer", "qa", "main"],
 "types": {"feat": "developer", "fix": "developer", "hotfix": "main"},
 "slug": "^[a-z0-9][a-z0-9._-]*$"}
EOF

# A repository with developer and main, a bare origin and its tracking refs.
R="$WORK/billing-api"
git init -q -b developer "$R"
echo one >"$R/readme.txt"
g add -A
g commit -qm one
g branch main
git init -q --bare "$WORK/origin.git"
g remote add origin "$WORK/origin.git"
g push -q origin developer main
DEV="$(g rev-parse developer)"
echo two >>"$R/readme.txt"
g commit -qam two
TWO="$(g rev-parse HEAD)"
g checkout -q -b side "$DEV"
echo side >"$R/side.txt"
g add -A
g commit -qm side
SIDE="$(g rev-parse HEAD)"
g checkout -q developer
ZEROS=0000000000000000000000000000000000000000

CASE=help
OUT="$(python3 -I -B "$TOOL" --help 2>&1)"
RC=$?
rc_is 0
has "flow.py --table <file>"

CASE=no-table
OUT="$(python3 -I -B "$TOOL" type feat/x 2>&1)"
RC=$?
rc_is 2
has "--table <file> is required"
flow "$WORK/none.json" type feat/x
rc_is 2
has "cannot be read"

CASE=bad-tables
for body in \
  '[]' \
  '{"permanent": ["developer"], "types": {"feat": "developer"}}' \
  '{"permanent": ["developer"], "types": {"feat": "developer"}, "slug": "^a$", "extra": 1}' \
  '{"permanent": ["developer"], "types": {"feat": "main"}, "slug": "^a$"}' \
  '{"permanent": ["developer"], "types": {"fe/at": "developer"}, "slug": "^a$"}' \
  '{"permanent": ["developer"], "types": {"feat": "developer"}, "slug": "("}' \
  '{"permanent": ["developer", "feat/x"], "types": {"feat": "developer"}, "slug": "^x$"}' \
  '{"permanent": [], "types": {"feat": "developer"}, "slug": "^a$"}' \
  'not json'; do
  printf '%s\n' "$body" >"$WORK/bad.json"
  flow "$WORK/bad.json" type developer
  rc_is 2
  has "error: the table"
done

CASE=usage
flow "$TABLE" nothing
rc_is 2
has "unknown command nothing"
flow "$TABLE" type
rc_is 2
flow "$TABLE" type feat/x --what
rc_is 2
has "unknown option --what"
OUT="$(python3 -I -B "$TOOL" --table "$TABLE" --bogus type feat/x 2>&1)"
RC=$?
rc_is 2

CASE='type'
flow "$TABLE" type developer
rc_is 0
is permanent
flow "$TABLE" type feat/billing-api
rc_is 0
is feat
flow "$TABLE" --dry-run type hotfix/acme-1.2
rc_is 0
is hotfix
OUT="$(python3 -I -B "$TOOL" --dry-run --table "$TABLE" type fix/a 2>&1)"
RC=$?
rc_is 0
is fix
for name in wip/x feat feat/ feat/Upper feat/a..b feat/a.lock feat/a/b release/1.0; do
  flow "$TABLE" type "$name"
  rc_is 1
  has "refused: $name has no type of the flow"
done

CASE=check-create
flow "$TABLE" check-create --by open --kind project feat/billing-api
rc_is 0
is ""
flow "$TABLE" check-create --by open --kind project main
rc_is 1
has "refused: main is a permanent branch"
flow "$TABLE" check-create --by open --kind project chore/x
rc_is 1
has "no type of the flow"

CASE=start
flow "$TABLE" start --repo "$R" --remote origin --kind project feat/billing-api
rc_is 0
is "developer $DEV tip"
flow "$TABLE" start --repo "$R" --remote '' --kind project feat/billing-api
rc_is 0
is "developer $TWO tip"
flow "$TABLE" start --repo "$R" --remote origin --kind project hotfix/acme
rc_is 0
is "main $DEV tip"
flow "$TABLE" start --repo "$R" --remote upstream --kind project feat/billing-api
rc_is 1
has "refused: no refs/remotes/upstream/developer"
flow "$TABLE" start --repo "$R" --remote origin --kind project qa
rc_is 1
has "permanent branch"
flow "$TABLE" start --repo "$WORK" --remote origin --kind project feat/billing-api
rc_is 2
has "is not a git repository"

CASE=check-commit
flow "$TABLE" check-commit --repo "$R" feat/billing-api developer
rc_is 0
flow "$TABLE" check-commit --repo "$R" hotfix/acme main
rc_is 0
flow "$TABLE" check-commit --repo "$R" feat/billing-api main
rc_is 1
has "refused: feat/billing-api is based on developer, not main"
flow "$TABLE" check-commit --repo "$R" developer developer
rc_is 1
has "permanent branch"
flow "$TABLE" check-commit --repo "$R" feat/billing-api
rc_is 2

CASE=check-push
flow "$TABLE" check-push --repo "$R" --locks feat/x refs/heads/feat/x "$DEV" "$TWO"
rc_is 0
flow "$TABLE" check-push --repo "$R" --locks feat/x refs/heads/feat/x "$ZEROS" "$TWO"
rc_is 0
flow "$TABLE" check-push --repo "$R" --locks feat/x refs/heads/feat/x "$TWO" "$ZEROS"
rc_is 0
flow "$TABLE" check-push --repo "$R" --locks feat/x refs/heads/feat/x "$TWO" "$SIDE"
rc_is 1
has "a force push"
flow "$TABLE" check-push --repo "$R" feat/x refs/heads/developer "$TWO" "$SIDE"
rc_is 1
has "a force push"
flow "$TABLE" check-push --repo "$R" feat/x refs/heads/developer "$DEV" "$TWO"
rc_is 0
flow "$TABLE" check-push --repo "$R" --locks feat/x refs/heads/developer "$DEV" "$TWO"
rc_is 1
has "only refs/heads/feat/x is pushed, never refs/heads/developer"
flow "$TABLE" check-push --repo "$R" --locks feat/x refs/tags/v1 "$ZEROS" "$TWO"
rc_is 1
has "never refs/tags/v1"
flow "$TABLE" check-push --repo "$R" feat/x refs/heads/feat/x 1111111111111111111111111111111111111111 "$TWO"
rc_is 1
has "fetch it first"
flow "$TABLE" check-push --repo "$R" feat/x refs/heads/feat/x HEAD "$TWO"
rc_is 2
has "is not a sha"
flow "$TABLE" check-push --repo "$WORK" feat/x refs/heads/feat/x "$DEV" "$TWO"
rc_is 2
OUT="$(python3 -I -B "$TOOL" check-push --repo "$R" --locks feat/x refs/heads/feat/x "$DEV" "$TWO" 2>&1)"
RC=$?
rc_is 0
OUT="$(python3 -I -B "$TOOL" check-push --repo "$R" feat/x refs/heads/feat/x "$TWO" "$SIDE" 2>&1)"
RC=$?
rc_is 1
has "a force push"

CASE=bind
LAUNCHER="$WORK/git_flow.py"
flow "$TABLE" --dry-run bind "$LAUNCHER"
rc_is 0
has "would write: $LAUNCHER"
if [ -e "$LAUNCHER" ]; then bad "the dry run wrote $LAUNCHER"; else ok; fi
flow "$TABLE" bind "$LAUNCHER"
rc_is 0
is "wrote: $LAUNCHER"
flow "$TABLE" bind "$LAUNCHER"
rc_is 0
is "unchanged: $LAUNCHER"
OUT="$(python3 -I -B "$LAUNCHER" type hotfix/acme 2>&1)"
RC=$?
rc_is 0
is hotfix
OUT="$(python3 -I -B "$LAUNCHER" check-commit --repo "$R" hotfix/acme developer 2>&1)"
RC=$?
rc_is 1
has "refused: hotfix/acme is based on main, not developer"
echo other >"$WORK/other.py"
flow "$TABLE" bind "$WORK/other.py"
rc_is 1
has "exists with other content"
flow "$TABLE" bind "$WORK/missing/git_flow.py"
rc_is 2
flow "$WORK/bad.json" bind "$WORK/never.py"
rc_is 2
if [ -e "$WORK/never.py" ]; then bad "a bad table was bound"; else ok; fi

# The contract: the flow of the stand-in written as a table, bound, answers the same calls the same way.
CASE=contract
if [ ! -f "$STANDIN" ]; then
  bad "no stand-in at $STANDIN"
else
  cat >"$WORK/standin.json" <<'EOF'
{"permanent": ["developer", "qa", "main", "master"],
 "types": {"feat": "developer", "fix": "developer", "docs": "developer", "chore": "developer",
           "refactor": "developer", "test": "developer", "perf": "developer", "build": "developer",
           "ci": "developer", "style": "developer"},
 "slug": "^[a-z0-9][a-z0-9._/-]*$"}
EOF
  python3 -I -B "$TOOL" --table "$WORK/standin.json" bind "$WORK/bound.py" >/dev/null
  while IFS= read -r line; do
    eval "set -- $line"
    want="$(python3 -I -B "$STANDIN" "$@" 2>/dev/null)"
    want_rc=$?
    got="$(python3 -I -B "$WORK/bound.py" "$@" 2>/dev/null)"
    got_rc=$?
    if [ "$want_rc" = "$got_rc" ] && [ "$want" = "$got" ]; then ok; else
      bad "$line: stand-in $want_rc '$want', flow $got_rc '$got'"
    fi
  done <<EOF
type developer
type master
type feat/billing-api
type docs/acme/guide
type wip/x
type feat/Upper
check-create --by open --kind project feat/billing-api
check-create --by open --kind project qa
check-create --by open --kind project release/x
start --repo '$R' --remote origin --kind project feat/billing-api
start --repo '$R' --remote '' --kind project fix/acme
start --repo '$R' --remote upstream --kind project feat/billing-api
start --repo '$R' --remote origin --kind project main
check-commit --repo '$R' feat/billing-api developer
check-commit --repo '$R' feat/billing-api main
check-commit --repo '$R' main developer
check-push --repo '$R' --locks feat/x refs/heads/feat/x $DEV $TWO
check-push --repo '$R' --locks feat/x refs/heads/feat/x $ZEROS $TWO
check-push --repo '$R' --locks feat/x refs/heads/feat/x $TWO $ZEROS
check-push --repo '$R' --locks feat/x refs/heads/feat/x $TWO $SIDE
check-push --repo '$R' --locks feat/x refs/heads/main $DEV $TWO
check-push --repo '$R' feat/x refs/heads/main $DEV $TWO
check-push --repo '$R' feat/x refs/tags/v1 $ZEROS $TWO
EOF
fi

echo "flow.py: $passes passed, $fails failed"
[ "$fails" -eq 0 ]
