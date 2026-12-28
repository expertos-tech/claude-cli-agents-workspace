#!/usr/bin/env bash
# Scenarios of run-record.py on throwaway repositories (billing-api): each runs init or run on a fresh path and checks
# its exit code, its output, the marker and the record. The last one runs the same calls on the stand-in workbranch
# is given (workbranch/tests/standins/run_record.py) and checks both answer the contract alike.
# Usage: bash run-record/test-run-record.sh --tmp <folder>
# --tmp <folder>: an existing folder outside the components' folder (the folder above ./run-record/), required,
# with no fallback. Everything the run writes stays in a folder of its own made there, its temporary folders
# through TMPDIR too; it removes that folder when it ends.
# Exit: 0 every case passed; 1 a case failed; 2 a usage error.
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TOOL="$HERE/run-record.py"
STANDIN="$HERE/../workbranch/tests/standins/run_record.py"
usage() {
  echo "usage: test-run-record.sh --tmp <folder>" >&2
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
  echo "test-run-record.sh: --tmp $tmp: not a folder" >&2
  exit 2
}
TMP_ROOT="$(cd "$tmp" && pwd -P)"
case "$TMP_ROOT/" in
  "$(cd "$HERE/.." && pwd -P)"/*)
    echo "test-run-record.sh: --tmp $tmp: inside the components' folder" >&2
    exit 2
    ;;
esac
WORK="$(mktemp -d "$TMP_ROOT/test-run-record.XXXXXX")" || exit 2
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
has() { if grep -qF -- "$1" <<<"$OUT"; then ok; else bad "missing: $1"; fi; }
absent() { if [ -e "$1" ]; then bad "${2:-written}: $1"; else ok; fi; }
rc_is() { if [ "$RC" -eq "$1" ]; then ok; else bad "exit $RC, want $1"; fi; }
is() { if [ "$1" = "$2" ]; then ok; else bad "${3:-value}: got [$1], want [$2]"; fi; }
rr() {
  OUT="$(python3 -I -B "$TOOL" "$@" 2>&1)"
  RC=$?
}
g() { git -C "$1" -c user.name=t -c user.email=t@example.com "${@:2}"; }
# The steps of the one record under a root, a Python expression over them printed: q <root> <expression of s and d>.
q() {
  python3 -I - "$1" "$2" <<'EOF'
import glob, json, os, sys
files = glob.glob(os.path.join(sys.argv[1], 'run-record', '*.json'))
d = json.load(open(files[0])) if len(files) == 1 else {'files': len(files)}
s = d.get('steps', [])
print(eval(sys.argv[2]))
EOF
}

# A fresh case: a root and a git repository billing-api with one commit.
fresh() {
  CASE="$1"
  ROOT="$WORK/$1/root"
  P="$WORK/$1/clones/billing-api"
  mkdir -p "$ROOT"
  git init -q "$P"
  echo '# billing-api' >"$P/README.md"
  g "$P" add README.md
  g "$P" commit -qm 'chore: first commit'
}

CASE=help
rr --help
rc_is 0
has "Usage:"
has "Exit codes:"
rr run --help
rc_is 0
has "run-record.py init"

fresh init-marks-the-path
rr init --root "$ROOT" --clone "$P" --base developer
rc_is 0
is "$(sed -n 1p "$P/.work-branch-hash")" "base: developer" marker
is "$(q "$ROOT" 'd["base"], d["clone"] == os.path.realpath(sys.argv[1] + "/../clones/billing-api"), s')" \
  "('developer', True, [])" record
is "$(git -C "$P" status --porcelain)" "" "git status after init"
rr run --root "$ROOT" --clone "$P" -- true
rr init --root "$ROOT" --clone "$P" --base main
rc_is 0
is "$(q "$ROOT" 'd["base"], len(s)')" "('main', 1)" "init again keeps the steps"
is "$(grep -c work-branch-hash "$P/.git/info/exclude")" "1" "excluded once"

fresh run-passes-through-and-records
head="$(git -C "$P" rev-parse HEAD)"
rr run --root "$ROOT" --clone "$P" --level 2 --class unit --script tests/test-api.sh -- \
  sh -c 'echo billing-api ok; pwd; exit 3'
rc_is 3
has "billing-api ok"
has "$(cd "$P" && pwd -P)"
is "$(q "$ROOT" 's[0]["command"], s[0]["exit_code"], s[0]["level"], s[0]["class"], s[0]["script"]')" \
  "(['sh', '-c', 'echo billing-api ok; pwd; exit 3'], 3, 2, 'unit', 'tests/test-api.sh')" step
is "$(q "$ROOT" 's[0]["commit"], s[0]["dirty"], d["base"]')" "('$head', False, None)" "commit, dirty, no init"
echo change >>"$P/README.md"
rr run --root "$ROOT" --clone "$P" -- true
rc_is 0
is "$(q "$ROOT" 'len(s), s[1]["dirty"], s[1]["level"], s[1]["class"], s[1]["script"]')" \
  "(2, True, None, None, None)" "second step"
absent "$P/.work-branch-hash" "run wrote the marker"

fresh command-not-found-and-signal
rr run --root "$ROOT" --clone "$P" -- no-such-billing-api-command
rc_is 127
has "cannot run no-such-billing-api-command"
rr run --root "$ROOT" --clone "$P" -- sh -c 'kill -TERM $$'
rc_is 143
is "$(q "$ROOT" '[x["exit_code"] for x in s]')" "[127, 143]" codes

CASE=outside-git
ROOT="$WORK/$CASE/root" P="$WORK/$CASE/plain"
mkdir -p "$ROOT" "$P"
rr init --root "$ROOT" --clone "$P"
rc_is 0
rr run --root "$ROOT" --clone "$P" -- true
rc_is 0
is "$(q "$ROOT" 'd["base"], s[0]["commit"], s[0]["dirty"]')" "('', None, None)" "no git"

fresh a-folder-inside-a-repository
mkdir -p "$P/services/api"
rr init --root "$ROOT" --clone "$P/services/api" --base developer
rc_is 0
is "$(tail -1 "$P/.git/info/exclude")" "/services/api/.work-branch-hash" "anchored to the folder"
is "$(git -C "$P" status --porcelain)" "" "git status after init"

fresh dry-run-changes-nothing
rr init --root "$ROOT" --clone "$P" --base developer --dry-run
rc_is 0
has "would write"
rr run --root "$ROOT" --clone "$P" --dry-run -- touch made
rc_is 0
has "would run"
for made in "$P/made" "$P/.work-branch-hash" "$ROOT/run-record"; do absent "$made"; done

fresh same-folder-name-two-records
P2="$WORK/$CASE/other/billing-api"
mkdir -p "$P2"
rr run --root "$ROOT" --clone "$P" -- true
rr run --root "$ROOT" --clone "$P2" -- false
is "$(find "$ROOT/run-record" -name 'billing-api-*.json' | wc -l | tr -d ' ')" "2" "records"

fresh runs-at-the-same-time-all-land
for n in 1 2 3 4 5 6 7 8 9 10; do
  python3 -I -B "$TOOL" run --root "$ROOT" --clone "$P" --level "$n" -- true &
done
wait
is "$(q "$ROOT" 'sorted(x["level"] for x in s)')" "[1, 2, 3, 4, 5, 6, 7, 8, 9, 10]" levels

fresh deterministic
for r in a b; do
  mkdir -p "$WORK/$CASE/$r"
  python3 -I -B "$TOOL" init --root "$WORK/$CASE/$r" --clone "$P" --base developer
  python3 -I -B "$TOOL" run --root "$WORK/$CASE/$r" --clone "$P" --level 1 -- sh -c 'exit 1' >/dev/null
done
if cmp -s "$WORK/$CASE/a/run-record/"*.json "$WORK/$CASE/b/run-record/"*.json; then ok; else bad "two records differ"; fi

fresh record-not-written
mkdir -p "$ROOT"
echo 'not a folder' >"$ROOT/run-record"
rr run --root "$ROOT" --clone "$P" -- true
rc_is 2
has "the step was not recorded"
rr run --root "$ROOT" --clone "$P" -- sh -c 'exit 5'
rc_is 5

fresh usage-errors
for args in "" "list" "run --clone $P -- true" "run --root $ROOT -- true" "run --root $WORK/none --clone $P -- true" \
  "run --root $ROOT --clone $P" "run --root $ROOT --clone $P --" "run --root $ROOT --clone $P --level x -- true" \
  "run --root $ROOT --clone $P --base developer -- true" "init --root $ROOT --clone $P -- true" \
  "init --root $ROOT --clone $P --base" "init --root $ROOT --root $ROOT --clone $P"; do
  # shellcheck disable=SC2086
  rr $args
  if [ "$RC" -eq 2 ]; then ok; else bad "exit $RC, want 2: $args"; fi
done
absent "$ROOT/run-record" "a usage error wrote a record"

CASE=the-contract-of-the-stand-in
if [ ! -f "$STANDIN" ]; then
  echo "skip [$CASE] no stand-in at $STANDIN"
else
  for who in standin tool; do
    ROOT="$WORK/$CASE/$who/root" P="$WORK/$CASE/$who/clones/billing-api" A="$WORK/$CASE/$who.txt"
    mkdir -p "$ROOT" "$P"
    prog="$TOOL"
    [ "$who" = standin ] && prog="$STANDIN"
    {
      python3 -I -B "$prog" init --root "$ROOT" --clone "$P" --base developer
      echo "init exit $?"
      sed -n 1p "$P/.work-branch-hash"
      python3 -I -B "$prog" run --root "$ROOT" --clone "$P" --script sh --level 1 --class unit -- \
        sh -c 'echo billing-api; exit 4'
      echo "run exit $?"
      q "$ROOT" '[(x["command"], x["exit_code"], x["level"], x["class"], x["script"]) for x in s]'
    } >"$A"
  done
  if diff "$WORK/$CASE/standin.txt" "$WORK/$CASE/tool.txt"; then ok; else bad "the tool answers unlike the stand-in"; fi
fi

echo "passed: $passes  failed: $fails"
[ "$fails" -eq 0 ]
