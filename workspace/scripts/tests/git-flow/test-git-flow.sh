#!/usr/bin/env bash
# Scenarios of the git flow (scripts/git-flow.py and its wiring) in a throwaway workspace: projects/billing-api with a
# bare remote holding developer, qa and main with their version tags, a stub for the secret scan, and clones made by
# scripts/aiwp-cmds.sh open (open <type>/<slug> <repo> --work <work>), its record read through aiwp-cmds.sh record. Each
# group of scenarios is a stage of the flow; "locks" is the creation, commit and push locks of the clones. Nothing real
# is touched: every remote is a folder of the test. The publications (/promote, /bugfix, the adoption of qa) are the
# unified command's, tested with it (components/scripts/aiwp-cmds/tests/).
# The components of the command are those of AIWP_COMPONENTS, else the repository's components/scripts.
# Run: bash scripts/tests/git-flow/test-git-flow.sh [--group <group>] [--only <test_name>] [--jobs <n>]
# The scenarios run side by side, each in a process of its own (--jobs, default the processors; --jobs 1: one after
# the other, in this process).
# Later groups: groups/<group>.sh (test_<group>_* functions), sourced before the run.
# check takes the status of the test right before it on purpose: SC2319 does not apply.
# shellcheck disable=SC2319
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPTS="$(cd "$HERE/../.." && pwd)"
[ -n "${AIWP_COMPONENTS:-}" ] ||
  AIWP_COMPONENTS="$(cd "$SCRIPTS/../../components/scripts" 2>/dev/null && pwd -P)" || AIWP_COMPONENTS=""
[ -f "$AIWP_COMPONENTS/aiwp-cmds/aiwp-cmds.sh" ] || { echo "error: no components: set AIWP_COMPONENTS" >&2; exit 2; }
export AIWP_COMPONENTS
BASE="$(cd "$(mktemp -d)" && pwd -P)"
# Anything a scenario left read-only (the rendered profile of the command, mode 444) is made writable before it goes.
trap 'chmod -R u+w "$BASE" 2>/dev/null; rm -rf "$BASE"' EXIT
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.com GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.com
# The pull-request route never runs the real gh: a test that needs it gives its own stub (AIWP_GH).
export AIWP_GH=false
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE
# The suite may run from a Claude Code session: every scenario says whether its command is a session's (in_session) or
# a terminal's (outside), never inheriting it.
unset CLAUDECODE
FAILED=0
COUNT=0
OUT=""
RC=0
CURRENT=""
R=""
REMOTE=""
W="2026-12-05-login-null"
SHA_RC1=""
SHA_V1=""

check() { # description, status (0 = ok)
  if [ "$2" -ne 0 ]; then
    FAILED=$((FAILED + 1))
    echo "FAIL $CURRENT: $1 (rc=$RC out=[$OUT])"
  fi
}
has() { case "$OUT" in *"$1"*) check "has [$1]" 0 ;; *) check "missing [$1]" 1 ;; esac; }
hasnt() { case "$OUT" in *"$1"*) check "unexpected [$1]" 1 ;; *) check "no [$1]" 0 ;; esac; }
rc_is() { [ "$RC" -eq "$1" ]; check "rc $1" $?; }
rc_not() { [ "$RC" -ne 0 ]; check "refused" $?; }
eq() { [ "$2" = "$3" ]; check "$1: expected [$2] got [$3]" $?; }

# A command of a Claude Code session, and one of a terminal; with_old_release: a session command (a ! command the
# person types included) carrying GIT_GATE_OVERRIDE=human, the variable of the release the flow had before W-1 of
# 2026-12-05: nothing releases the locks inside a session, so it is held like any session command.
in_session() { env CLAUDECODE=1 "$@"; }
# A script of the flow as the session runs it: in a session, with the git facade of the workspace R first on PATH (as
# scripts/setup-claude.sh puts it), so every git the script runs is judged as a session's and its own moves pass.
in_flow() {
  if [ ! -x "$R/scripts/facade/git" ]; then
    mkdir -p "$R/scripts/facade"
    cp "$SCRIPTS/facade/git" "$R/scripts/facade/git"
    cp "$SCRIPTS/guard_flow.py" "$SCRIPTS/run-cached.py" "$R/scripts/"
  fi
  env CLAUDECODE=1 PATH="$R/scripts/facade:$PATH" "$@"
}
outside() { env -u CLAUDECODE "$@"; }
with_old_release() { env CLAUDECODE=1 GIT_GATE_OVERRIDE=human "$@"; }

# Fresh workspace: projects/billing-api, its bare remote with main (v1.0.0), qa (v1.1.0-rc.1, then a commit and a
# checkpoint tag after it) and developer ahead of qa; a tag only in projects/billing-api (v1.1.0-rc.9, never pushed),
# which no start may read. The secret scan stub logs each call to SCAN_LOG and fails on a line with LEAKED.
fixture() {
  R="$BASE/ws.$CURRENT"
  REMOTE="$BASE/remote.$CURRENT.git"
  rm -rf "$R" "$REMOTE"
  mkdir -p "$R/scripts/lib" "$R/projects" "$R/tmp"
  # The command's entry, its renderer of the profile and the git flow; the migration records of a fix (its point
  # after_open) and the index they are pushed with.
  cp "$SCRIPTS/aiwp-cmds.sh" "$SCRIPTS/aiwp-profile.py" "$SCRIPTS/git-flow.py" "$SCRIPTS/git-flow.json" \
    "$SCRIPTS/flow-migration.py" "$SCRIPTS/flow-migration.schema.json" "$SCRIPTS/index.py" \
    "$SCRIPTS/index.schema.json" "$R/scripts/"
  cp "$SCRIPTS/lib/aiwp-entry.sh" "$SCRIPTS/lib/projects.sh" "$SCRIPTS/lib/index-driver.sh" \
    "$SCRIPTS/lib/flow-migration.sh" "$R/scripts/lib/"
  git init -q --bare -b main "$REMOTE"
  local p="$R/projects/billing-api"
  git init -q -b main "$p"
  printf 'v1\n' >"$p/app.txt"
  git -C "$p" add -A
  git -C "$p" commit -q -m "release 1.0.0"
  git -C "$p" tag -a -m v1.0.0 v1.0.0
  git -C "$p" switch -q -c qa
  printf 'rc\n' >"$p/rc.txt"
  git -C "$p" add -A
  git -C "$p" commit -q -m "candidate 1.1.0-rc.1"
  git -C "$p" tag v1.1.0-rc.1
  printf 'after\n' >"$p/after.txt"
  git -C "$p" add -A
  git -C "$p" commit -q -m "a fix merged on qa after rc.1"
  git -C "$p" tag ai-workspace-migration/0.2.0
  git -C "$p" switch -q -c developer
  printf 'work\n' >"$p/work.txt"
  git -C "$p" add -A
  git -C "$p" commit -q -m "work in progress"
  git -C "$p" remote add origin "$REMOTE"
  git -C "$p" push -q origin main qa developer v1.0.0 v1.1.0-rc.1 ai-workspace-migration/0.2.0
  git -C "$p" tag v1.1.0-rc.9 qa
  SHA_RC1="$(git -C "$p" rev-parse 'v1.1.0-rc.1^{commit}')"
  SHA_V1="$(git -C "$p" rev-parse 'v1.0.0^{commit}')"
  cat >"$BASE/scan.sh" <<'STUB'
#!/usr/bin/env bash
echo "scan $2" >>"$SCAN_LOG"
# shellcheck disable=SC2086  # the range is a list of revisions
if git -C "$1" log -p -m $2 | grep -q '^+.*LEAKED'; then echo "finding in $2"; exit 1; fi
exit 0
STUB
  chmod +x "$BASE/scan.sh"
  export AIWP_SECRETS_CMD="$BASE/scan.sh" SCAN_LOG="$BASE/scan.$CURRENT.log"
  : >"$SCAN_LOG"
}

# aiwp-cmds.sh from the workspace root, as a session runs it.
run() {
  OUT="$(cd "$R" && in_flow bash "$R/scripts/aiwp-cmds.sh" "$@" 2>&1)"
  RC=$?
}
clone() { echo "$R/.work/clones/${2:-$W}/${1:-billing-api}"; }
# The value of a key of the record of a clone's work branch (branch.<name>.<key>), read through the command.
record_of() { # key, work (default W), path (default billing-api)
  (cd "$R" && bash "$R/scripts/aiwp-cmds.sh" record "${2:-$W}/${3:-billing-api}" "$1" 2>/dev/null) | sed -n "s|^$1=||p"
}
# A session that rewrote the record of a clone, around the command and its guard: the record of the branch <from>
# (its section branch.<from>) moved by git itself onto the local branch <to>, made at HEAD when the clone lacks it.
record_moved() { # clone, from, to
  git -C "$1" show-ref -q --verify "refs/heads/$3" || git -C "$1" branch -q "$3"
  git -C "$1" config --rename-section "branch.$2" "branch.$3"
}
remote_sha() { git -C "$REMOTE" rev-parse -q --verify "$1" 2>/dev/null || echo none; }
scans() { grep -c . "$SCAN_LOG" || true; }
# Runs a git command in a clone through one of in_session, outside, with_old_release; output in OUT, status in RC.
git_as() { # mode, clone, git args...
  local mode="$1" c="$2"
  shift 2
  OUT="$("$mode" git -C "$c" "$@" 2>&1)"
  RC=$?
}
# Writes a file in a clone and commits it the given way (git_as).
commit_as() { # mode, clone, file, content
  printf '%s\n' "$4" >"$2/$3"
  git -C "$2" add -- "$3"
  git_as "$1" "$2" commit -q -m "change $3"
}

# A commit made with no hook at all (git commit-tree), so nothing pushes it: the next push is the test's own.
quiet_commit() { # clone, file, content
  local tree sha
  printf '%s\n' "$3" >"$1/$2"
  git -C "$1" add -- "$2"
  tree="$(git -C "$1" write-tree)"
  sha="$(git -C "$1" commit-tree "$tree" -p HEAD -m "quiet $2")"
  git -C "$1" update-ref HEAD "$sha"
}

# AC-2, creation: each type open may create starts where the flow says, recorded as its base, and is pushed.
test_locks_open_starts_each_type_from_the_flow() {
  fixture
  local c
  run open feat/login-null billing-api --work "$W"
  rc_is 0
  c="$(clone)"
  eq "feat/ from the tip of developer" "$(remote_sha developer)" "$(git -C "$c" rev-parse HEAD)"
  eq "feat/ base" developer "$(record_of base)"
  eq "feat/ pushed" "$(git -C "$c" rev-parse HEAD)" "$(remote_sha refs/heads/feat/login-null)"
  run open fix-qa/login-null billing-api --work 2026-12-05-qa-fix
  rc_is 0
  has "base: qa (${SHA_RC1:0:12}, tag=v1.1.0-rc.1)"
  c="$(clone billing-api 2026-12-05-qa-fix)"
  eq "fix-qa/ from the last version of qa, not its tip nor a tag only local" "$SHA_RC1" "$(git -C "$c" rev-parse HEAD)"
  eq "fix-qa/ base" qa "$(record_of base 2026-12-05-qa-fix)"
  eq "fix-qa/ holds only its branch" fix-qa/login-null "$(git -C "$c" for-each-ref --format='%(refname:short)' refs/heads)"
  eq "the clone has the remote's tags only" "" "$(git -C "$c" tag --list v1.1.0-rc.9)"
  eq "fix-qa/ pushed" "$SHA_RC1" "$(remote_sha refs/heads/fix-qa/login-null)"
  run open fix-main/login-null billing-api --work 2026-12-05-prod-fix
  rc_is 0
  has "base: main (${SHA_V1:0:12}, tag=v1.0.0)"
  hasnt "hotfix:"
  c="$(clone billing-api 2026-12-05-prod-fix)"
  eq "fix-main/ from the last version of main" "$SHA_V1" "$(git -C "$c" rev-parse HEAD)"
  eq "fix-main/ base" main "$(record_of base 2026-12-05-prod-fix)"
  eq "fix-main/ holds only its branch" fix-main/login-null "$(git -C "$c" for-each-ref --format='%(refname:short)' refs/heads)"
  eq "no hotfix mark any more (the bridge is gone)" "" "$(git -C "$c" config --get aiwp.hotfix)"
}

# AC-2, creation: the way-down names and the names the flow does not know are refused by open, nothing created.
test_locks_open_refuses_way_down_and_unknown_names() {
  fixture
  local sha branch
  sha="$(remote_sha qa)"
  for branch in "fix-qa-${sha:0:7}/login-null" "fix-main-$SHA_V1/login-null"; do
    run open "$branch" billing-api --work "$W"
    rc_is 2
    has "created only by the way down of /bugfix"
    has "never by open"
  done
  for branch in qa main qa/login-null feat/qa fix-qa/main Feat/x deploy-qa/v1.1.0; do
    run open "$branch" billing-api --work "$W"
    rc_is 2
  done
  run open feat/login-null billing-api --work "$W" --from-main
  rc_is 2
  [ ! -e "$R/.work/clones/$W" ]; check "nothing created" $?
  eq "no work branch on the remote" "refs/heads/developer refs/heads/main refs/heads/qa" \
    "$(git -C "$REMOTE" for-each-ref --format='%(refname)' refs/heads | sort | tr '\n' ' ' | sed 's/ $//')"
}

# A permanent branch the remote lacks is named, before any clone; a repo before the adoption starts an ordinary branch
# from main, its start said pre-adoption.
test_locks_open_names_a_missing_permanent_and_the_pre_adoption_base() {
  fixture
  git -C "$REMOTE" update-ref -d refs/heads/qa
  run open fix-qa/login-null billing-api --work "$W"
  rc_is 1
  has "the base qa is not on origin"
  has "the base of fix-qa/login-null: create qa there first"
  has "nothing was created"
  [ ! -e "$R/.work/clones/$W" ]; check "nothing created" $?
  git -C "$REMOTE" update-ref -d refs/heads/developer
  git -C "$R/projects/billing-api" switch -q main
  git -C "$R/projects/billing-api" branch -q -D developer qa
  run open feat/login-null billing-api --work "$W"
  rc_is 0
  has "base: main ($(remote_sha main | cut -c1-12), pre-adoption)"
  eq "base main before the adoption" main "$(record_of base)"
  eq "from the tip of main" "$(remote_sha main)" "$(git -C "$(clone)" rev-parse HEAD)"
  commit_as in_session "$(clone)" a.txt a
  rc_is 0
  eq "a commit on the pre-adoption base is allowed" "$(git -C "$(clone)" rev-parse HEAD)" "$(remote_sha refs/heads/feat/login-null)"
}

# AC-2, commit: in a session a commit goes only on the clone's branch, whose name must match the recorded base, and
# the variable of the old release changes nothing (W-1); outside a session it is never blocked.
test_locks_commit_lock() {
  fixture
  run open feat/login-null billing-api --work "$W"
  local c head
  c="$(clone)"
  commit_as in_session "$c" ok.txt ok
  rc_is 0
  eq "a commit on its own branch is pushed" "$(git -C "$c" rev-parse HEAD)" "$(remote_sha refs/heads/feat/login-null)"
  git -C "$c" switch -q -c fix-qa/other
  head="$(git -C "$c" rev-parse HEAD)"
  commit_as in_session "$c" x.txt x
  rc_not
  has "a commit in this path goes only on feat/login-null, its own branch, never on fix-qa/other"
  eq "nothing committed" "$head" "$(git -C "$c" rev-parse HEAD)"
  # A session that also rewrote the clone's record onto that branch: the name is judged against the recorded base.
  record_moved "$c" feat/login-null fix-qa/other
  commit_as in_session "$c" x.txt x
  rc_not
  has "fix-qa/other is a fix-qa/<slug> branch, based on qa, but this clone was opened from developer"
  eq "still nothing committed" "$head" "$(git -C "$c" rev-parse HEAD)"
  commit_as with_old_release "$c" z.txt z
  rc_not
  has "fix-qa/other is a fix-qa/<slug> branch"
  eq "W-1: the pre-commit hook holds a session command carrying the old release" "$head" "$(git -C "$c" rev-parse HEAD)"
  commit_as outside "$c" y.txt y
  rc_is 0
  [ "$(git -C "$c" rev-parse HEAD)" != "$head" ]; check "a terminal commits" $?
  # A detached HEAD is no branch of the clone; a rebase of the clone's branch is.
  record_moved "$c" fix-qa/other feat/login-null
  git -C "$c" switch -q feat/login-null
  git -C "$c" switch -q --detach
  commit_as in_session "$c" d.txt d
  rc_not
  has "never on a detached HEAD"
  git -C "$c" switch -q feat/login-null
  commit_as in_session "$c" e.txt e
  commit_as in_session "$c" f.txt f
  OUT="$(GIT_SEQUENCE_EDITOR=true in_session git -C "$c" rebase -q -i HEAD~2 --exec true 2>&1)"
  RC=$?
  rc_is 0
  eq "the rebase ends on the branch" feat/login-null "$(git -C "$c" symbolic-ref --short HEAD)"
  # A commit on a permanent branch the record was moved onto.
  git -C "$c" switch -q -c qa-copy
  git -C "$c" branch -q -m qa-copy qa
  record_moved "$c" feat/login-null qa
  commit_as in_session "$c" p.txt p
  rc_not
  has "qa is a permanent branch"
}

# AC-3 (part): in a session only the clone's own branch leaves: a tag, a permanent branch, another branch or ref is
# refused before any scan, with nothing pushed; the own branch pushes, and its deletion works.
test_locks_push_lock_in_a_session() {
  fixture
  run open feat/login-null billing-api --work "$W"
  local c ref before
  c="$(clone)"
  commit_as in_session "$c" a.txt a
  : >"$SCAN_LOG"
  for ref in qa main developer master; do
    before="$(remote_sha "refs/heads/$ref")"
    git_as in_session "$c" push origin "HEAD:refs/heads/$ref"
    rc_not
    has "with the locks only refs/heads/feat/login-null is pushed, never refs/heads/$ref"
    eq "$ref untouched" "$before" "$(remote_sha "refs/heads/$ref")"
  done
  git -C "$c" tag v1.2.0
  git_as in_session "$c" push origin v1.2.0
  rc_not
  has "never refs/tags/v1.2.0"
  eq "no tag pushed" none "$(remote_sha refs/tags/v1.2.0)"
  git -C "$c" tag -f -a -m moved v1.0.0 HEAD >/dev/null
  git_as in_session "$c" push -f origin v1.0.0
  rc_not
  has "never refs/tags/v1.0.0"
  eq "the published tag stays" "$SHA_V1" "$(git -C "$REMOTE" rev-parse 'v1.0.0^{commit}')"
  git_as in_session "$c" push origin --delete v1.1.0-rc.1
  rc_not
  eq "a published tag is never deleted" "$SHA_RC1" "$(remote_sha refs/tags/v1.1.0-rc.1)"
  git_as in_session "$c" push origin HEAD:refs/heads/feat/other
  rc_not
  has "with the locks only refs/heads/feat/login-null is pushed, never refs/heads/feat/other"
  eq "no other branch" none "$(remote_sha refs/heads/feat/other)"
  git_as in_session "$c" push origin HEAD:refs/notes/review
  rc_not
  eq "no other ref" none "$(remote_sha refs/notes/review)"
  # The own branch and a permanent one in one push: nothing leaves.
  quiet_commit "$c" b.txt b
  before="$(remote_sha refs/heads/feat/login-null)"
  git_as in_session "$c" push origin HEAD:refs/heads/feat/login-null HEAD:refs/heads/qa
  rc_not
  eq "the own branch did not leave either" "$before" "$(remote_sha refs/heads/feat/login-null)"
  eq "no scan ran for a refused ref" 0 "$(scans)"
  git_as in_session "$c" push origin HEAD:refs/heads/feat/login-null
  rc_is 0
  eq "the own branch pushes" "$(git -C "$c" rev-parse HEAD)" "$(remote_sha refs/heads/feat/login-null)"
  git_as in_session "$c" push origin --delete feat/login-null
  rc_is 0
  eq "its deletion works" none "$(remote_sha refs/heads/feat/login-null)"
}

# BR-6: outside a session the hooks skip the flow locks at once; the secret scan still runs. W-1: a session command
# carrying the variable of the old release is held by the pre-push hook like any session command.
test_locks_outside_a_session_only_the_scans_hold() {
  fixture
  run open feat/login-null billing-api --work "$W"
  local c before
  c="$(clone)"
  commit_as outside "$c" a.txt a
  : >"$SCAN_LOG"
  quiet_commit "$c" q.txt q
  git_as outside "$c" push origin HEAD:refs/heads/qa
  rc_is 0
  eq "a terminal moves qa" "$(git -C "$c" rev-parse HEAD)" "$(remote_sha refs/heads/qa)"
  [ "$(scans)" -ge 1 ]; check "the scan ran" $?
  git -C "$c" tag v1.2.0
  git_as with_old_release "$c" push origin v1.2.0
  rc_not
  has "never refs/tags/v1.2.0"
  eq "W-1: no tag pushed from a session" none "$(remote_sha refs/tags/v1.2.0)"
  before="$(remote_sha refs/heads/main)"
  git_as with_old_release "$c" push origin HEAD:refs/heads/main
  rc_not
  has "never refs/heads/main"
  eq "W-1: main untouched from a session" "$before" "$(remote_sha refs/heads/main)"
  quiet_commit "$c" s.txt "token LEAKED"
  before="$(remote_sha refs/heads/main)"
  git_as outside "$c" push origin HEAD:refs/heads/main
  rc_not
  has "a secret in the commits that would leave"
  eq "the scan still refuses outside a session" "$before" "$(remote_sha refs/heads/main)"
}

test_usage() {
  fixture
  OUT="$(python3 -I "$R/scripts/git-flow.py" --help 2>&1)"
  RC=$?
  rc_is 0
  has "check-merge --repo <path> [--remote <name>] <branch> <destination>"
  OUT="$(python3 -I "$R/scripts/git-flow.py" 2>&1)"
  RC=$?
  rc_is 2
  OUT="$(python3 -I "$R/scripts/git-flow.py" table 2>&1)"
  RC=$?
  rc_is 0
  has "| \`fix-main/<slug>\` | fix-main | the last version of \`main\` | \`main\` |"
}

# The groups of later stages live in groups/<group>.sh, each defining its test_<group>_* functions with the helpers
# above; sourced here so each stage writes its own file.
for g in "$HERE"/groups/*.sh; do
  [ -e "$g" ] || continue
  # shellcheck source=/dev/null
  . "$g"
done

group=""
only=""
jobs="${GIT_FLOW_JOBS:-$(getconf _NPROCESSORS_ONLN 2>/dev/null || echo 4)}"
while [ $# -gt 0 ]; do
  case "$1" in
    --group) [ $# -ge 2 ] || { echo "error: --group needs a name" >&2; exit 2; }; group="$2"; shift ;;
    --only) [ $# -ge 2 ] || { echo "error: --only needs a test name" >&2; exit 2; }; only="$2"; shift ;;
    --jobs) [ $# -ge 2 ] && [[ "$2" =~ ^[1-9][0-9]*$ ]] || { echo "error: --jobs needs a number" >&2; exit 2; }; jobs="$2"; shift ;;
    *) echo "error: unknown option: $1" >&2; exit 2 ;;
  esac
  shift
done
[[ "$jobs" =~ ^[1-9][0-9]*$ ]] || jobs=4
tests="$(declare -F | awk '{print $3}' | grep '^test_')"
[ -z "$group" ] || tests="$(printf '%s\n' "$tests" | grep "^test_${group}_" || true)"
[ -z "$only" ] || tests="$only"
[ -n "$tests" ] || { echo "error: no test in group $group" >&2; exit 2; }
if [ -n "$only" ] || [ "$jobs" -eq 1 ] || [ "$(printf '%s\n' "$tests" | grep -c .)" -eq 1 ]; then
  for t in $tests; do
    CURRENT="$t"
    "$t"
    COUNT=$((COUNT + 1))
  done
  if [ "$FAILED" -eq 0 ]; then echo "ok: $COUNT tests"; else echo "failed: $FAILED checks"; exit 1; fi
  exit 0
fi
# Every scenario builds its own workspace and remotes in a folder of its own, so they run side by side: each as a
# process of its own (this script with --only), --jobs at a time (default: the processors; GIT_FLOW_JOBS), the slow
# groups first; the outputs are printed in the order of the tests. xargs -P keeps it portable (no wait -n on macOS).
order="$(printf '%s\n' "$tests" | grep -E '^test_(merge|content)_' || true)"
order="$order"$'\n'"$(printf '%s\n' "$tests" | grep -v -E '^test_(merge|content)_' || true)"
results="$BASE/results"
mkdir -p "$results"
# shellcheck disable=SC2016  # the variables of the inner bash, expanded when it runs
printf '%s\n' "$order" | grep . | xargs -P "$jobs" -I{} bash -c 'bash "$0" --only "$1" >"$2/$1.log" 2>&1' \
  "${BASH_SOURCE[0]}" {} "$results"
for t in $tests; do
  COUNT=$((COUNT + 1))
  last="$(tail -n 1 "$results/$t.log" 2>/dev/null)"
  case "$last" in
    "ok: 1 tests") sed '$d' "$results/$t.log" ;;
    "failed: "*" checks")
      sed '$d' "$results/$t.log"
      last="${last#failed: }"
      FAILED=$((FAILED + ${last% checks}))
      ;;
    *)
      cat "$results/$t.log" 2>/dev/null
      echo "FAIL $t: the scenario ended with no result"
      FAILED=$((FAILED + 1))
      ;;
  esac
done
if [ "$FAILED" -eq 0 ]; then echo "ok: $COUNT tests"; else echo "failed: $FAILED checks"; exit 1; fi
