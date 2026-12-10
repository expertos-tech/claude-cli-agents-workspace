#!/usr/bin/env bash
# The work-branch scenarios of scripts/tests/aiwp-cmds/test-aiwp-cmds.sh, run against scripts/work-branch.py with the
# product's profile (scripts/work-branch.json) in a throwaway workspace: a project with a bare remote, a custom/ repo
# with none, and stubs for the secret scan and for docker. The real workspace is never touched. Every assertion is the
# old suite's but where a comment "# difference: <which>" names why it changed: one of the owner's decided differences
# (the record keys, run judged by place, never a force, only the own branch in a session) or one named in the report
# of the request's step2 (the wording or rule of a library).
# Run: bash scripts/tests/work-branch/test-work-branch.sh [--only <test_name>]
# check takes the status of the test right before it on purpose: SC2319 does not apply.
# shellcheck disable=SC2319
set -uo pipefail

# A command of these tests with no CLAUDECODE is a terminal's. The hooks of a clone also tell a session by Claude Code
# among the processes above a command (python3 -I scripts/git-flow.py session), so when the suite runs inside a session
# (an agent, a person's !) it runs itself once more detached from its caller: in a grandchild whose parent has exited
# (a double fork), its output where the caller's goes and its exit code passed back. AIWP_TEST_DETACHED only marks
# that second run; it relaxes no lock.
if [ -z "${AIWP_TEST_DETACHED:-}" ]; then
  AIWP_TEST_DETACHED=1 exec python3 -I -c '
import os, subprocess, sys, time
read, write = os.pipe()
middle = os.fork()
if middle == 0:
    os.close(read)
    parent = os.getpid()
    if os.fork() == 0:
        while os.getppid() == parent:
            time.sleep(0.005)
        code = subprocess.call(sys.argv[1:])
        os.write(write, str(code).encode())
    os._exit(0)
os.close(write)
os.waitpid(middle, 0)
answer = b""
while True:
    chunk = os.read(read, 16)
    if not chunk:
        break
    answer += chunk
sys.exit(int(answer) if answer else 1)
' bash "${BASH_SOURCE[0]}" "$@"
fi

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPT_DIR="$(cd "$HERE/../.." && pwd)"
SCRIPT="$SCRIPT_DIR/work-branch.py"
BASE="$(cd "$(mktemp -d)" && pwd -P)"
trap 'rm -rf "$BASE"' EXIT
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.com GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.com
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE
# The commits open and close make in custom/ carry [#automatic-agent-commit] only inside Claude Code.
unset CLAUDECODE
# The owner of a clone is the session of CLAUDE_CODE_SESSION_ID at open: a test names its session itself (as_session).
unset CLAUDE_CODE_SESSION_ID
FAILED=0
COUNT=0
OUT=""
RC=0
CURRENT=""
R=""
W="2026-11-16-sample-change"

check() { # description, status (0 = ok)
  if [ "$2" -ne 0 ]; then
    FAILED=$((FAILED + 1))
    echo "FAIL $CURRENT: $1 (rc=$RC out=[$OUT])"
  fi
}
has() { case "$OUT" in *"$1"*) check "has [$1]" 0 ;; *) check "missing [$1]" 1 ;; esac; }
hasnt() { case "$OUT" in *"$1"*) check "unexpected [$1]" 1 ;; *) check "no [$1]" 0 ;; esac; }
rc_is() { [ "$RC" -eq "$1" ]; check "rc $1" $?; }
eq() { [ "$2" = "$3" ]; check "$1: expected [$2] got [$3]" $?; }

# Fresh workspace: scripts/work-branch.py with its profile and the workbranch package, the scripts the profile names
# (the git flow, the guard's parser, the execution record, the index and its driver), projects/app (developer and
# main, a bare remote, a git-ignored .env) and a custom/ repo with no remote.
fixture() {
  R="$BASE/ws.$CURRENT"
  rm -rf "$R" "$BASE/remote.$CURRENT.git"
  mkdir -p "$R/scripts/lib" "$R/projects" "$R/tmp"
  cp "$SCRIPT" "$SCRIPT_DIR/work-branch.json" "$R/scripts/"
  cp -R "$SCRIPT_DIR/workbranch" "$R/scripts/workbranch"
  cp "$SCRIPT_DIR/lib/index-driver.sh" "$R/scripts/lib/"
  cp "$SCRIPT_DIR/git-flow.py" "$SCRIPT_DIR/git-flow.json" "$SCRIPT_DIR/guard-bash.py" "$SCRIPT_DIR/guard_flow.py" "$R/scripts/"
  cp "$SCRIPT_DIR/index.py" "$SCRIPT_DIR/index.schema.json" "$R/scripts/"
  cp "$SCRIPT_DIR/agent-copy.py" "$R/scripts/"
  git init -q --bare -b main "$BASE/remote.$CURRENT.git"
  git init -q -b main "$R/projects/app"
  printf '.env\n' >"$R/projects/app/.gitignore"
  printf 'v1\n' >"$R/projects/app/app.txt"
  git -C "$R/projects/app" add -A
  git -C "$R/projects/app" commit -q -m base
  git -C "$R/projects/app" branch developer
  git -C "$R/projects/app" switch -q developer
  git -C "$R/projects/app" remote add origin "$BASE/remote.$CURRENT.git"
  git -C "$R/projects/app" push -q origin main developer
  printf 'KEY=local\n' >"$R/projects/app/.env"
  git init -q -b main "$R/custom"
  printf '# custom\n' >"$R/custom/README.md"
  git -C "$R/custom" add -A
  git -C "$R/custom" commit -q -m base
  # The secret scan stub: a commit in the range that adds a line with LEAKED is a finding; SCAN_EXIT forces an exit.
  cat >"$BASE/scan.sh" <<'STUB'
#!/usr/bin/env bash
[ -z "${SCAN_EXIT:-}" ] || exit "$SCAN_EXIT"
[ -z "${SCAN_EAT_STDIN:-}" ] || cat >/dev/null
# shellcheck disable=SC2086  # the range is a list of revisions
if git -C "$1" log -p -m $2 | grep -q '^+.*LEAKED'; then echo "finding in $2"; exit 1; fi
exit 0
STUB
  chmod +x "$BASE/scan.sh"
  export AIWP_SECRETS_CMD="$BASE/scan.sh"
  unset SCAN_EXIT
  # The file scan open --request runs on a request it commits: docker info answers DOCKER_INFO_EXIT (default 0); the
  # validate.sh stub logs each call and finds a GitHub token shape in a listed file, printing what gitleaks prints.
  cat >"$BASE/docker-info.sh" <<'STUB'
#!/usr/bin/env bash
exit "${DOCKER_INFO_EXIT:-0}"
STUB
  cat >"$BASE/validate.sh" <<'STUB'
#!/usr/bin/env bash
echo "validate $*" >>"$VALIDATE_LOG"
list=""
while [ $# -gt 0 ]; do [ "$1" = --files ] && list="$2"; shift; done
while IFS= read -r p; do
  if grep -Eq 'ghp_[0-9A-Za-z]{36}' "$p"; then
    printf 'Finding:     REDACTED\nRuleID:      github-pat\nFile:        /work/%s\nleaks found: 1\n' "$p"
    exit 1
  fi
done <"$list"
echo "PASS secrets"
STUB
  chmod +x "$BASE/docker-info.sh" "$BASE/validate.sh"
  export AIWP_DOCKER="$BASE/docker-info.sh" AIWP_VALIDATE="$BASE/validate.sh" VALIDATE_LOG="$BASE/validate.$CURRENT.log"
  rm -f "$VALIDATE_LOG"
  unset DOCKER_INFO_EXIT
}

# The entry as the workspace calls it: its root and its profile given, absolute.
entry() { python3 -I -B "$R/scripts/work-branch.py" --root "$R" --profile "$R/scripts/work-branch.json" "$@"; }
run() {
  OUT="$(cd "$R" && entry "$@" 2>&1)"
  RC=$?
}

clone() { echo "$R/.work/clones/$W/${1:-app}"; }
as_session() { # session id, work-branch.py arguments...: runs it as that Claude Code session would, the output in OUT
  local id="$1"
  shift
  OUT="$(cd "$R" && CLAUDE_CODE_SESSION_ID="$id" entry "$@" 2>&1)"
  RC=$?
}
stop_as() { # session id: the Stop hook of that session, its output in OUT
  OUT="$(printf '{"stop_hook_active": false, "session_id": "%s"}' "$1" | entry _stop-check)"
}
# A key of the record of a clone: branch.<its branch>.<key> of its own configuration.
rec() { git -C "$1" config --local --get "branch.$(git -C "$1" for-each-ref --format='%(refname:short)' refs/heads).$2"; }
remote_sha() { git -C "$BASE/remote.$CURRENT.git" rev-parse -q --verify "refs/heads/$1" 2>/dev/null || echo none; }
commit_in() { # clone, file, content: commits and returns the hook output in OUT
  printf '%s\n' "$3" >"$1/$2"
  git -C "$1" add -- "$2"
  OUT="$(git -C "$1" commit -q -m "change $2" 2>&1)"
  RC=$?
}

test_open_creates_a_pushed_clone() {
  fixture
  run open "$W" app
  rc_is 0
  has "path: .work/clones/$W/app"
  has "pushed: feat/sample-change"
  has "copied: .env"
  local c
  c="$(clone)"
  eq "branch" "feat/sample-change" "$(git -C "$c" symbolic-ref --short HEAD)"
  eq "origin is the real remote" "$BASE/remote.$CURRENT.git" "$(git -C "$c" remote get-url origin)"
  eq "starts at the base" "$(git -C "$R/projects/app" rev-parse developer)" "$(git -C "$c" rev-parse HEAD)"
  eq "branch on the remote" "$(git -C "$c" rev-parse HEAD)" "$(remote_sha feat/sample-change)"
  [ -x "$(git -C "$c" rev-parse --git-path hooks)/pre-push" ] || [ -x "$c/.git/hooks/pre-push" ]; check "pre-push hook" $?
  [ -f "$c/.env" ]; check ".env copied" $?
  # difference: the record keys are branch.<name>.*, not aiwp.*
  eq "base recorded" developer "$(rec "$c" base)"
  # The merge driver of the index (index-json BR-10), in the clone's own configuration, the workspace's index.py.
  eq "the driver of the index" "python3 -I -B '$R/scripts/index.py' merge-driver %O %A %B %P" \
    "$(git config --file "$c/.git/config" merge.aiwp-index.driver)"
  eq "its name" "the index.json merge of scripts/index.py" "$(git -C "$c" config merge.aiwp-index.name)"
  git -C "$c" config --unset merge.aiwp-index.driver
  run open "$W" app
  rc_is 0
  has "(already open)"
  eq "a reused clone gets it back" "python3 -I -B '$R/scripts/index.py' merge-driver %O %A %B %P" \
    "$(git -C "$c" config merge.aiwp-index.driver)"
}

# product-urgent-fixes BR-19, AC-20: run goes through the execution record of the work branch (scripts/run-record.py,
# copied in here; the other scenarios run with none, so run is there exactly what it was): the output and the exit code
# as they are, the step in .work/logs/<id>/request-steps.json with the --level and --class it passes through, the
# footer built from it; a value off the list of run-record.py is refused with 2, running nothing.
test_run_goes_through_the_execution_record() {
  fixture
  cp "$(dirname "$SCRIPT")/run-record.py" "$R/scripts/"
  run open "$W" app
  rc_is 0
  local c id record
  c="$(clone)"
  run run "$W/app" -- sh -c 'echo plain'
  rc_is 0
  eq "the output as it is" "plain" "$OUT"
  id="$(head -n 1 "$c/.work-branch-hash" 2>/dev/null)"
  [[ "$id" =~ ^[0-9a-f]{12}$ ]]; check "the identity of the branch: [$id]" $?
  eq "its base" "base: developer" "$(sed -n 3p "$c/.work-branch-hash")"
  eq "out of git" "" "$(git -C "$c" status --porcelain)"
  run run "$W/app" --level 1 --class environment -- sh -c 'echo "Error: port 5432 busy"; exit 3'
  rc_is 3
  eq "the failure as it is" "Error: port 5432 busy" "$OUT"
  run run "$W/app" --level 2 -- true
  rc_is 0
  record="$R/.work/logs/$id/request-steps.json"
  eq "the steps with their level, class and signature" "- pass - -
1 fail environment sh -c echo \"Error: port 5432 busy\"; exit 3: Error: port <n> busy
2 pass - -" "$(python3 -I -c 'import json, sys
for s in json.load(open(sys.argv[1], encoding="utf-8"))["steps"]:
    print(s.get("level", "-"), s["result"], s.get("class", "-"), s.get("signature", "-"))
' "$record" 2>&1)"
  OUT="$(cd "$R" && python3 -I -B scripts/run-record.py footer --root . --work ".work/clones/$W" 2>&1)"
  RC=$?
  rc_is 0
  has "━━━ TESTS: "
  has "━━━ SUBAGENTS ━"
  has "━━━ SCRIPTS ━"
  has "failed"
  has "passed"
  hasnt "level 1"
  # difference: run asks the judge of place: a command that reaches a remote runs nothing, and the refusal gives the
  # command that runs it through the execution record.
  run run "$W/app" -- git push origin feat/sample-change
  rc_is 1
  has "Nothing was run. Run it yourself through the execution record"
  has "run-record.py run --root $R --clone $c"
  run run "$W/app" --level 5 -- touch marker
  rc_is 2
  [ ! -e "$c/marker" ]; check "nothing ran" $?
  run run "$W/app" --class -- true
  rc_is 2
  run run "$W/app" --verbose -- true
  rc_is 2
  has "usage: run <work>/<clone> [--level 1|2|3|4|production] [--class <class>] -- <command>..."
  run run "$W/app" --level 1
  rc_is 2
}

# W-16 of git-flow: open of a clone already open writes its hooks again and points its core.hooksPath at them (the
# clone's own configuration file, scripts/lib/flow-hooks.sh), so a clone opened before a hook existed gets it and its
# locks hold.
test_open_repairs_the_hooks_of_an_old_clone() {
  fixture
  run open "$W" app
  rc_is 0
  local c hooks h
  c="$(clone)"
  hooks="$(git -C "$c" rev-parse --absolute-git-dir)/hooks"
  eq "hooks path is the clone's own" "$hooks" "$(git -C "$c" config core.hooksPath)"
  # An old clone: no commit lock, no push hooks, and its hooks path pointed elsewhere; a commit of a session
  # (CLAUDECODE) on a detached HEAD goes through.
  rm -f "$hooks/pre-commit" "$hooks/pre-push" "$hooks/post-commit"
  git -C "$c" config core.hooksPath "$BASE/no-hooks"
  git -C "$c" switch -q --detach
  printf 'one\n' >"$c/one.txt"
  git -C "$c" add one.txt
  OUT="$(CLAUDECODE=1 git -C "$c" commit -q -m one 2>&1)"
  RC=$?
  rc_is 0
  git -C "$c" reset -q --hard HEAD^
  git -C "$c" switch -q feat/sample-change
  run open "$W" app
  rc_is 0
  has "(already open)"
  eq "hooks path repaired" "$hooks" "$(git -C "$c" config core.hooksPath)"
  for h in pre-commit pre-push post-commit post-merge post-rewrite; do
    [ -x "$hooks/$h" ]; check "hook $h back" $?
  done
  git -C "$c" switch -q --detach
  printf 'two\n' >"$c/two.txt"
  git -C "$c" add two.txt
  OUT="$(CLAUDECODE=1 git -C "$c" commit -q -m two 2>&1)"
  RC=$?
  [ "$RC" -ne 0 ]; check "the commit lock holds again" $?
  has "never on a detached HEAD"
  git -C "$c" reset -q
  rm -f "$c/two.txt"
  git -C "$c" switch -q feat/sample-change
  commit_in "$c" three.txt three
  rc_is 0
  eq "the push hook runs again" "$(git -C "$c" rev-parse HEAD)" "$(remote_sha feat/sample-change)"
}

# Design item 5 of the request's step2: a clone of the old shape (aiwp.* keys, the developer git clone --local copied,
# no record, no hooks) opened again is repaired: its record (branch.<name>.*) and hooks written anew, its other local
# branch (on the remote) deleted, and the aiwp.* keys left in place.
test_open_repairs_a_clone_of_the_old_shape() {
  fixture
  local c
  c="$(clone)"
  mkdir -p "$R/.work/clones/$W"
  git clone -q --local "$R/projects/app" "$c"
  git -C "$c" remote set-url origin "$BASE/remote.$CURRENT.git"
  git -C "$c" fetch -q origin
  git -C "$c" switch -q -c feat/sample-change origin/developer
  git -C "$c" push -q origin feat/sample-change
  git -C "$c" config aiwp.source "$R/projects/app"
  git -C "$c" config aiwp.branch feat/sample-change
  git -C "$c" config aiwp.base developer
  run open "$W" app
  rc_is 0
  has "path: .work/clones/$W/app (already open)"
  eq "the record written" "developer $R/projects/app" "$(rec "$c" base) $(rec "$c" source)"
  eq "the aiwp keys left in place" "feat/sample-change developer" "$(git -C "$c" config aiwp.branch) $(git -C "$c" config aiwp.base)"
  eq "one local branch" feat/sample-change "$(git -C "$c" for-each-ref --format='%(refname:short)' refs/heads)"
  commit_in "$c" a.txt a
  has "aiwp: pushed feat/sample-change"
  eq "the hooks push again" "$(git -C "$c" rev-parse HEAD)" "$(remote_sha feat/sample-change)"
}

test_open_refuses_bad_arguments() {
  fixture
  run open not-a-work app
  rc_is 2
  run open "$W" ../outside
  rc_is 2
  run open "$W" missing
  rc_is 1
  run open "$W" app --branch main
  rc_is 2
  run open "$W" app --branch feat/developer
  rc_is 2
  [ ! -e "$R/.work/clones/$W" ]; check "nothing created" $?
}

test_every_commit_is_pushed() {
  fixture
  run open "$W" app
  local c
  c="$(clone)"
  local held
  commit_in "$c" a.txt one
  has "aiwp: pushed feat/sample-change"
  eq "remote has the commit" "$(git -C "$c" rev-parse HEAD)" "$(remote_sha feat/sample-change)"
  held="$(remote_sha feat/sample-change)"
  printf 'two\n' >>"$c/a.txt"
  OUT="$(git -C "$c" commit -q -am amended --amend 2>&1)"
  # difference: a push is never forced (D-6): the amend of a pushed commit is refused, the remote keeps its commit,
  # and the commands a person runs in a terminal are printed; the change is kept by committing on top of the remote.
  eq "an amend of a pushed commit is not pushed" "$held" "$(remote_sha feat/sample-change)"
  has "that is a force push"
  has "a person runs these in a terminal outside Claude Code"
  has "push --force-with-lease=refs/heads/feat/sample-change:$held"
  git -C "$c" reset -q --soft "$held"
  OUT="$(git -C "$c" commit -q -m "two, on top" 2>&1)"
  eq "the change on top is pushed" "$(git -C "$c" rev-parse HEAD)" "$(remote_sha feat/sample-change)"
  commit_in "$c" b.txt b
  commit_in "$c" c.txt c
  OUT="$(GIT_SEQUENCE_EDITOR=true git -C "$c" rebase -q -i "HEAD~2" --exec true 2>&1)"
  hasnt "HEAD is not on"
  eq "a rebase is pushed at the end" "$(git -C "$c" rev-parse HEAD)" "$(remote_sha feat/sample-change)"
  held="$(remote_sha feat/sample-change)"
  OUT="$(git -C "$c" commit -q --amend -m "rewritten again" --no-verify 2>&1)"
  # difference: a push is never forced (D-6): --no-verify still runs the push, which refuses the rewrite.
  eq "--no-verify does not skip the push, which refuses the rewrite" "$held" "$(remote_sha feat/sample-change)"
  has "that is a force push"
}

test_prepush_refuses_bases_env_files_and_secrets() {
  fixture
  run open "$W" app
  local c before
  c="$(clone)"
  before="$(remote_sha developer)"
  commit_in "$c" n.txt new
  # Inside a Claude Code session (the flow locks); outside one, scripts/tests/git-flow/test-git-flow.sh.
  OUT="$(CLAUDECODE=1 git -C "$c" push origin HEAD:developer 2>&1)"
  RC=$?
  [ "$RC" -ne 0 ]; check "push to developer refused" $?
  # difference: in a session, a push of anything but the own branch is refused by git-flow.py check-push --locks,
  # whose reason names the permanent branch.
  has "developer is a permanent branch"
  eq "developer untouched" "$before" "$(remote_sha developer)"
  printf 'K=1\n' >"$c/conf.env"
  printf 'K=1\n' >"$c/.env"
  git -C "$c" add -f .env
  OUT="$(git -C "$c" commit -q -m env 2>&1)"
  has "carry a local env file"
  has "NOT pushed"
  [ "$(remote_sha feat/sample-change)" != "$(git -C "$c" rev-parse HEAD)" ]; check "env commit stays local" $?
  git -C "$c" reset -q --hard HEAD~1
  commit_in "$c" s.txt "token LEAKED"
  # difference: wording of a library (leave.py): "a secret in the commits that would leave", not "in the commits above".
  has "a secret in the commits that would leave"
  [ "$(remote_sha feat/sample-change)" != "$(git -C "$c" rev-parse HEAD)" ]; check "secret stays local" $?
  run status "$W"
  has "not-pushed=1"
  git -C "$c" reset -q --hard HEAD~1
  export SCAN_EXIT=3
  commit_in "$c" ok.txt fine
  has "the secret scan did not run (exit 3)"
  unset SCAN_EXIT
  run push "$W/app"
  rc_is 0
  has "aiwp: pushed"
  eq "pushed once the scan runs" "$(git -C "$c" rev-parse HEAD)" "$(remote_sha feat/sample-change)"
}

test_stop_check_blocks_once_while_a_commit_is_off_the_remote() {
  fixture
  as_session s-one open "$W" app
  local c
  c="$(clone)"
  stop_as s-one
  eq "all pushed: silent" "" "$OUT"
  export SCAN_EXIT=3
  commit_in "$c" x.txt x
  unset SCAN_EXIT
  stop_as s-one
  has '"decision": "block"'
  has "$W/app"
  OUT="$(echo '{"stop_hook_active": true, "session_id": "s-one"}' | entry _stop-check)"
  eq "second stop in a row passes" "" "$OUT"
  # Not JSON, or no session id: no session owns the clone, so nothing to block.
  OUT="$(echo 'not json' | entry _stop-check)"
  hasnt '"decision": "block"'
}

# product-urgent-fixes BR-1, BR-2 (AC-1, AC-2, AC-3): the Stop hook asks only the session that owns the clone; a
# clone with no owner warns; a session that opens another one's clone again becomes its owner, and status shows it.
test_stop_check_asks_only_the_owner_of_the_clone() {
  fixture
  as_session s-one open "$W" app
  as_session s-two open "$W-b" app --branch feat/other-change
  rc_is 0
  local c1 c2
  c1="$(clone)"
  c2="$R/.work/clones/$W-b/app"
  # difference: the record keys are branch.<name>.*, not aiwp.*
  eq "open records the owner" "s-one" "$(rec "$c1" session)"
  export SCAN_EXIT=3
  commit_in "$c1" one.txt one
  commit_in "$c2" two.txt two
  unset SCAN_EXIT
  stop_as s-one
  has '"decision": "block"'
  has "$W/app"
  hasnt "$W-b/app"
  stop_as s-two
  has '"decision": "block"'
  has "$W-b/app"
  hasnt "$W/app[ .]"
  stop_as s-three
  eq "a session with no clone of its own is not asked" "" "$OUT"
  # AC-3: s-three resumes the work of s-one (open again) and becomes its owner; s-one is asked no more.
  as_session s-three open "$W" app
  rc_is 0
  has "(already open)"
  stop_as s-three
  has '"decision": "block"'
  has "$W/app"
  stop_as s-one
  eq "the former owner is not asked" "" "$OUT"
  run status "$W"
  has "owner=s-three"
  # A terminal opening it again leaves the owner as it is.
  run open "$W" app
  # difference: the record keys are branch.<name>.*, not aiwp.*
  eq "a terminal keeps the owner" "s-three" "$(rec "$c1" session)"
  # AC-2: a clone with no owner (opened before the owner was recorded, or by a terminal) warns, never blocks.
  # difference: the record keys are branch.<name>.*, not aiwp.*
  git -C "$c1" config --unset "branch.feat/sample-change.session"
  stop_as s-three
  hasnt '"decision": "block"'
  has '"systemMessage"'
  has "no owning session: $W/app"
  run status "$W"
  has "owner=none"
  # A session id that could break a path or a command is not recorded.
  as_session 'x;rm' open "$W" app
  # difference: the record keys are branch.<name>.*, not aiwp.*
  eq "an invalid id is not recorded" "" "$(rec "$c1" session || true)"
}

test_close_keeps_what_would_be_lost() {
  fixture
  run open "$W" app
  local c
  c="$(clone)"
  commit_in "$c" a.txt a
  printf 'dirty\n' >"$c/d.txt"
  run close "$W"
  rc_is 1
  has "files changed and not committed"
  has "is not in developer"
  rm "$c/d.txt"
  git -C "$R/projects/app" fetch -q origin feat/sample-change
  git -C "$R/projects/app" merge -q --ff-only FETCH_HEAD
  # The effort-ladder counter is part of the work folder; any other file that is no clone is still refused.
  printf '{"attempts": []}\n' >"$R/.work/clones/$W/attempts.json"
  printf 'notes\n' >"$R/.work/clones/$W/notes.txt"
  run close "$W"
  rc_is 1
  has "notes.txt: not a clone made by open"
  hasnt "attempts.json"
  [ -f "$R/.work/clones/$W/attempts.json" ]; check "nothing deleted on a refusal" $?
  rm "$R/.work/clones/$W/notes.txt"
  run close "$W"
  rc_is 0
  has "closed: .work/clones/$W"
  [ ! -e "$R/.work/clones/$W" ]; check "folder deleted, the counter with it" $?
  run open "$W" app
  rc_is 1
  has "already exists on the remote"
  run open "$W" app --branch fix/second-try
  c="$(clone)"
  commit_in "$c" b.txt b
  run close "$W" --discard
  rc_is 0
  [ "$(remote_sha feat/sample-change)" != none ]; check "discard keeps the remote branch" $?
}

# Regression of the port: open prints the state of a project of projects/ (the profile's project_state, its porcelain
# line) and each version with no tag of a POC or tool of its own (custom_repos check), before it opens; both are
# notes, never a failure. The fixture copies neither script, so the other scenarios print none, as before.
test_open_prints_the_state_of_a_project_and_the_tags_of_an_own_repo() {
  fixture
  cat >"$R/scripts/aiwp-project-state.sh" <<'STUB'
#!/usr/bin/env bash
[ "$*" = "--porcelain -- app" ] || exit 2
printf 'project\tapp\tprojects/app\toutdated\t1.2.0\t1.4.0\tm1,m2\tdeveloper\tyes\tdeveloper\tno\tyes\n'
STUB
  cat >"$R/scripts/custom-repos.sh" <<'STUB'
#!/usr/bin/env bash
[ "$*" = "check custom/pocs/demo" ] || exit 2
echo "missing tag: custom/pocs/demo 0.2.0"
echo "ok: something else"
exit 1
STUB
  git init -q -b main "$R/custom/pocs/demo"
  printf 'demo\n' >"$R/custom/pocs/demo/demo.txt"
  git -C "$R/custom/pocs/demo" add -A
  git -C "$R/custom/pocs/demo" commit -q -m base
  run open "$W" app
  rc_is 0
  has "attention: projects/app has a way down pending: a fix merged on main or qa is not in the branch below it yet"
  has "attention: projects/app is on workspace version 1.2.0, the workspace on 1.4.0, with migrations m1, m2 pending. Ask the person for authorization to run /normalize-projects app; the work goes on either way"
  hasnt "custom/pocs/demo"
  run open 2026-11-17-demo-change custom/pocs/demo --branch poc/demo-change
  has "attention: custom/pocs/demo 0.2.0, a published version with no tag; the work goes on"
  hasnt "something else"
  hasnt "is on workspace version"
}

# Fake docker on PATH: records every call in DOCKER_LOG. The state it answers from lives in $STUB: containers/<project>
# (one line: the compose folder; the container is c-<project>, running, web 80/tcp on host port 61500), mounts/<project>
# (the source of one bind of that container),
# res/<kind>.<project> (the lines of docker <kind> ls for that label), config.json (docker compose config --format json).
docker_stub() {
  STUB="$BASE/stub.$CURRENT"
  rm -rf "$STUB"
  mkdir -p "$BASE/bin" "$STUB/containers" "$STUB/res" "$STUB/mounts"
  export STUB
  cat >"$BASE/bin/docker" <<'STUB'
#!/usr/bin/env bash
echo "docker $*" >>"$DOCKER_LOG"
label="com.docker.compose.project"
case "$*" in
  "version "*) [ -z "${DOCKER_DOWN:-}" ] || exit 1; echo 28.0 ;;
  "ps -aq --filter label=$label="*) p="${4##*=}"; [ ! -f "$STUB/containers/$p" ] || echo "c-$p" ;;
  "ps -aq --filter label=$label" | "ps -aq") for f in "$STUB"/containers/*; do [ -f "$f" ] && echo "c-${f##*/}"; done ;;
  "ps --format "*) [ -z "${BUSY:-}" ] || echo "0.0.0.0:$BUSY->80/tcp" ;;
  "inspect -f "*) echo "app-web sha256:aaa" ;;
  "inspect "*)
    shift
    sep=""
    printf '['
    for id in "$@"; do
      p="${id#c-}"
      mounts="[]"
      [ ! -f "$STUB/mounts/$p" ] || mounts="[{\"Source\":\"$(cat "$STUB/mounts/$p")\"}]"
      printf '%s{"Id":"%s","Name":"/%s-web-1","Config":{"Labels":{"%s":"%s","%s.working_dir":"%s","com.docker.compose.service":"web"}},"State":{"Running":true},"NetworkSettings":{"Ports":{"80/tcp":[{"HostIp":"0.0.0.0","HostPort":"61500"}]}},"Mounts":%s}' \
        "$sep" "$id" "$p" "$label" "$p" "$label" "$(cat "$STUB/containers/$p")" "$mounts"
      sep=","
    done
    printf ']\n'
    ;;
  "network ls --filter label=$label="* | "volume ls --filter label=$label="* | "image ls --filter label=$label="*)
    kind="${1}"
    p="${4#label="$label"=}"
    [ ! -f "$STUB/res/$kind.$p" ] || cat "$STUB/res/$kind.$p"
    ;;
  "image ls --format "*) printf 'rollback-20260101-000001\nrollback-20260102-000001\nrollback-20260103-000001\nrollback-20260104-000001\npublished-20260105-000001-abc1234\nlatest\n' ;;
  "image inspect app-web:rollback-latest") [ -z "${NO_ROLLBACK:-}" ]; exit ;;
  compose*" config --format json"* | compose*" config --no-path-resolution --format json"*) cat "$STUB/config.json" ;;
  compose*" config --images"*) echo app-web ;;
  compose*" ps -aq"*) [ -n "${STACK_DOWN:-}" ] || echo c1 ;;
  compose*" up -d --build"*)
    echo "cwd $PWD" >>"$DOCKER_LOG"
    [ -z "${UP_STATE:-}" ] || cp "$UP_STATE" "$FAKE_DOCKER_STATE"
    for a in "$@"; do case "$a" in *.binds.compose.yaml) cp "$a" "$STUB/binds.yaml" ;; esac; done
    [ -z "${UP_FAILS:-}" ] || exit 1
    ;;
esac
exit 0
STUB
  chmod +x "$BASE/bin/docker"
  export DOCKER_LOG="$BASE/docker.$CURRENT.log"
  : >"$DOCKER_LOG"
  unset DOCKER_DOWN BUSY STACK_DOWN NO_ROLLBACK UP_FAILS
}

dock() { # work-branch.py with the docker stub first on PATH; output in OUT
  OUT="$(cd "$R" && PATH="$BASE/bin:$PATH" entry "$@" 2>&1)"
  RC=$?
}

test_status_lists_the_groups_of_each_clone() {
  fixture
  docker_stub
  run open "$W" app
  clone >"$STUB/containers/agent_1116-sample-change"
  echo /elsewhere >"$STUB/containers/agent_0101-other"
  dock status
  rc_is 0
  has "copy: agent_1116-sample-change running 1/1 ports=web:80->61500"
  hasnt "agent_0101-other"
  printf 'name: "agent_1116-sample-change--app"\n' >"$R/.work/clones/$W/agent-app.compose.yaml"
  dock status "$W"
  has "copy: agent_1116-sample-change--app down ports=-"
  DOCKER_DOWN=1 dock status
  rc_is 0
  has "Docker: not reachable"
  [ "$(printf '%s\n' "$OUT" | grep -c 'Docker: not reachable')" -eq 1 ]; check "said once" $?
}

test_close_destroys_only_the_copy_groups_by_label() {
  fixture
  docker_stub
  run open "$W" app
  local g=agent_1116-sample-change
  clone >"$STUB/containers/$g"
  # A project that is not a copy, started by hand in the clone: never touched.
  clone >"$STUB/containers/app"
  echo "${g}_default" >"$STUB/res/network.$g"
  echo "${g}_data" >"$STUB/res/volume.$g"
  printf 'sha256:bbb %s-web:latest\nsha256:ccc other-name:latest\nsha256:ddd <none>:<none>\n' "$g" >"$STUB/res/image.$g"
  echo "app_data" >"$STUB/res/volume.app"
  dock close "$W" --discard
  rc_is 0
  has "destroyed: $g (1 containers, 1 networks, 1 volumes, 2 images)"
  has "kept: app (not a copy group)"
  has "kept: other-name:latest"
  grep -qx "docker rm -f c-$g" "$DOCKER_LOG"; check "containers by label" $?
  grep -qx "docker network rm ${g}_default" "$DOCKER_LOG"; check "networks" $?
  grep -qx "docker volume rm -f ${g}_data" "$DOCKER_LOG"; check "volumes" $?
  grep -qx "docker image rm $g-web:latest" "$DOCKER_LOG"; check "built image" $?
  grep -qx "docker image rm sha256:ddd" "$DOCKER_LOG"; check "untagged image of the group" $?
  grep -q 'other-name\|c-app\|app_data\|label=com.docker.compose.project=app ' "$DOCKER_LOG" &&
    ! grep -q 'rm .*\(other-name\|c-app\|app_data\)' "$DOCKER_LOG"; check "another project removed" $?
  [ ! -e "$R/.work/clones/$W" ]; check "folder closed" $?
}

test_a_name_that_is_not_a_copy_group_is_never_destroyed() {
  fixture
  docker_stub
  echo /x >"$STUB/containers/app"
  echo "app_data" >"$STUB/res/volume.app"
  local name
  for name in app agent_1116 agent_11-x AGENT_1116-x agent_1116-X agent_1116--x/.. claude-cli-agents-tools; do
    OUT="$(PATH="$BASE/bin:$PATH" python3 -I "$R/scripts/agent-copy.py" destroy "$name" 2>&1)"
    RC=$?
    rc_is 1
    has "refused: $name is not a copy group"
  done
  ! grep -q '^docker \(rm\|network rm\|volume rm\|image rm\)' "$DOCKER_LOG"; check "nothing removed" $?
  OUT="$(PATH="$BASE/bin:$PATH" python3 -I "$R/scripts/agent-copy.py" destroy agent_1116-x 2>&1)"
  RC=$?
  rc_is 0
  has "nothing to destroy: agent_1116-x"
  OUT="$(DOCKER_DOWN=1 PATH="$BASE/bin:$PATH" python3 -I "$R/scripts/agent-copy.py" destroy agent_1116-x 2>&1)"
  RC=$?
  rc_is 1
  has "Docker: not reachable: nothing destroyed"
}

# Regression of the port: status prints the playground of each clone (.work/playgrounds/<work>/<clone>, indented) and,
# with no work given, those of .work/playgrounds/final/ before the stale requests; close stops and deletes the work's
# playgrounds (playground.py stop --delete), and one that stays is an attention line, the folder going anyway. A stub
# stands in for scripts/playground.py, which the fixture does not copy.
test_status_and_close_of_the_playgrounds() {
  fixture
  run open "$W" app
  cat >"$R/scripts/playground.py" <<'STUB'
import os, shutil, sys
args = sys.argv[1:]
folder = args[args.index('--folder') + 1]
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'playground.log'), 'a', encoding='utf-8') as log:
    log.write(' '.join(args[:1] + [os.path.basename(folder)] + args[-1:]) + '\n')
if args[0] == 'status':
    if os.path.exists(os.path.join(folder, 'broken')):
        sys.exit(1)
    print(f'playground: {os.path.basename(folder)} running on 127.0.0.1:61600')
elif args[0] == 'stop':
    if os.path.exists(os.path.join(folder, 'stuck')):
        print(f'could not stop {os.path.basename(folder)}')
        sys.exit(1)
    shutil.rmtree(folder)
STUB
  mkdir -p "$R/.work/playgrounds/$W/app" "$R/.work/playgrounds/final/billing--api" "$R/.work/playgrounds/final/web"
  touch "$R/.work/playgrounds/$W/app/playground.json" "$R/.work/playgrounds/final/billing--api/playground.json"
  touch "$R/.work/playgrounds/final/web/playground.json" "$R/.work/playgrounds/final/web/broken"
  run status
  rc_is 0
  has ".work/clones/$W/app  branch=feat/sample-change"
  has "
  playground: app running on 127.0.0.1:61600"
  has "
playground: billing--api running on 127.0.0.1:61600
playground: .work/playgrounds/final/web: its state cannot be read"
  run status "$W"
  hasnt "billing--api"
  mkdir -p "$R/.work/playgrounds/$W/api"
  touch "$R/.work/playgrounds/$W/api/stuck"
  run close "$W"
  rc_is 0
  has "could not stop api"
  has "attention: a playground of .work/playgrounds/$W was not destroyed (above); the folder goes anyway"
  has "closed: .work/clones/$W"
  [ ! -e "$R/.work/playgrounds/$W/app" ]; check "the clone's playground deleted" $?
  [ -d "$R/.work/playgrounds/$W/api" ]; check "the stuck one stays" $?
  [ -d "$R/.work/playgrounds/final/web" ]; check "the final playgrounds untouched" $?
}

test_run_and_status() {
  fixture
  run open "$W" app
  run run "$W/app" -- pwd
  rc_is 0
  has ".work/clones/$W/app"
  run run "$W/app" pwd
  rc_is 2
  run run ../../projects/app -- pwd
  rc_is 1
  has "is not a clone under .work/clones"
  run run "$W/nowhere" -- pwd
  rc_is 1
  has "not found"
  OUT="$(cd "$R" && entry run "$R/projects/app" -- pwd 2>&1)"
  RC=$?
  rc_is 1
  has "is not a clone under .work/clones"
  run status
  has ".work/clones/$W/app  branch=feat/sample-change base=developer ahead=0 not-pushed=0 uncommitted=0"
  # difference: run has no list of commands and asks the judge of place: a path outside the clone is denied, nothing
  # run; a command that reaches a remote is refused with the command to run, here (no run-record.py) as it is.
  run run "$W/app" -- cat "$R/projects/app/app.txt"
  rc_is 1
  has "denied: $R/projects/app/app.txt is outside the work branch path"
  hasnt "v1"
  run run "$W/app" -- git push origin feat/sample-change
  rc_is 1
  has "Nothing was run. Run it yourself in $(cd "$(clone)" && pwd -P)"
  has "git push origin feat/sample-change"
  hasnt "run-record.py"
}

test_open_custom_for_a_poc() {
  fixture
  run open "$W" custom --branch poc/sample
  rc_is 0
  has "has no remote"
  local c
  c="$(clone custom)"
  # difference: the record keys are branch.<name>.*, not aiwp.*
  eq "base of a repo with no developer" main "$(rec "$c" base)"
  hasnt "the git flow is not adopted"
  eq "a clone of custom/ gets the driver of the index" "python3 -I -B '$R/scripts/index.py' merge-driver %O %A %B %P" \
    "$(git -C "$c" config merge.aiwp-index.driver)"
  commit_in "$c" pocs.md poc
  eq "pushed to custom itself" "$(git -C "$c" rev-parse HEAD)" "$(git -C "$R/custom" rev-parse refs/heads/poc/sample)"
}

test_prepush_reads_every_ref_before_the_scanner() {
  fixture
  run open "$W" app
  local c before
  c="$(clone)"
  before="$(remote_sha main)"
  commit_in "$c" a.txt a
  export SCAN_EAT_STDIN=1
  OUT="$(CLAUDECODE=1 git -C "$c" push origin HEAD:refs/heads/feat/sample-change HEAD:refs/heads/main 2>&1)"
  RC=$?
  [ "$RC" -ne 0 ]; check "a second ref to main is still refused" $?
  eq "main untouched" "$before" "$(remote_sha main)"
  git -C "$c" switch -q -c fix/other
  commit_in "$c" s.txt "token LEAKED"
  OUT="$(git -C "$c" push origin feat/sample-change fix/other 2>&1)"
  RC=$?
  [ "$RC" -ne 0 ]; check "a secret in a second ref is still refused" $?
  eq "the secret branch never reached the remote" none "$(remote_sha fix/other)"
  unset SCAN_EAT_STDIN
}

test_prepush_scans_what_the_remote_lacks_not_the_local_tracking_refs() {
  fixture
  # projects/app has a local commit nobody pushed; the remote is unreachable when open runs.
  printf 'TOKEN=LEAKED\n' >"$R/projects/app/local.txt"
  git -C "$R/projects/app" add local.txt
  git -C "$R/projects/app" commit -q -m local
  mv "$BASE/remote.$CURRENT.git" "$BASE/away.git"
  run open "$W" app
  has "could not fetch developer"
  mv "$BASE/away.git" "$BASE/remote.$CURRENT.git"
  local c
  c="$(clone)"
  run push "$W/app"
  rc_is 1
  # difference: wording of a library (leave.py): "a secret in the commits that would leave".
  has "a secret in the commits that would leave"
  eq "nothing reached the remote" none "$(remote_sha feat/sample-change)"
}

test_close_and_stop_look_at_branches_stashes_and_extra_files() {
  fixture
  as_session s-one open "$W" app
  local c
  c="$(clone)"
  export SCAN_EXIT=3
  commit_in "$c" a.txt a
  unset SCAN_EXIT
  git -C "$c" switch -q --detach HEAD~1
  stop_as s-one
  has '"decision": "block"'
  run close "$W"
  rc_is 1
  has "commits not on the remote"
  git -C "$c" switch -q feat/sample-change
  run push "$W/app"
  git -C "$R/projects/app" fetch -q origin feat/sample-change
  git -C "$R/projects/app" merge -q --ff-only FETCH_HEAD
  printf 'wip\n' >"$c/w.txt"
  git -C "$c" stash -q -u
  mkdir -p "$R/.work/clones/$W/notes"
  run close "$W"
  rc_is 1
  has "a stash"
  has "notes: not a clone made by open"
  [ -d "$R/.work/clones/$W" ]; check "nothing deleted" $?
}

test_every_kind_of_env_file_commit_is_refused() {
  fixture
  run open "$W" app
  local c
  c="$(clone)"
  rm -f "$c/.env"
  printf 'K=1\n' >"$c/a.env"
  git -C "$c" add a.env
  git -C "$c" commit -q -m "a.env" >/dev/null 2>&1
  OUT="$(git -C "$c" mv a.env .env 2>&1 && git -C "$c" commit -q -m rename 2>&1)"
  has "carry a local env file"
  git -C "$c" reset -q --hard HEAD~1
  git -C "$c" switch -q -c side
  printf 'K=1\n' >"$c/.env"
  git -C "$c" add -f .env
  git -C "$c" commit -q -m side-env >/dev/null 2>&1
  git -C "$c" switch -q feat/sample-change
  OUT="$(git -C "$c" merge -q --no-ff -m merge side 2>&1)"
  has "carry a local env file"
  [ "$(remote_sha feat/sample-change)" != "$(git -C "$c" rev-parse HEAD)" ]; check "merge with .env not pushed" $?
}

test_a_merge_is_pushed() {
  fixture
  run open "$W" app
  local c
  c="$(clone)"
  git -C "$c" switch -q -c side
  commit_in "$c" s.txt s
  git -C "$c" switch -q feat/sample-change
  commit_in "$c" m.txt m
  git -C "$c" merge -q --no-ff -m merge side >/dev/null 2>&1
  eq "post-merge pushed" "$(git -C "$c" rev-parse HEAD)" "$(remote_sha feat/sample-change)"
}

test_prepush_scans_against_the_remote_being_pushed_to() {
  fixture
  printf 'token=LEAKED\n' >"$R/custom/local.txt"
  git -C "$R/custom" add local.txt
  git -C "$R/custom" commit -q -m local
  run open "$W" custom --branch poc/sample
  local c
  c="$(clone custom)"
  git init -q --bare "$BASE/external.$CURRENT.git"
  OUT="$(git -C "$c" push "$BASE/external.$CURRENT.git" HEAD:refs/heads/x 2>&1)"
  RC=$?
  [ "$RC" -ne 0 ]; check "a push to another remote is scanned against that remote" $?
  # difference: wording of a library (leave.py): "a secret in the commits that would leave", not "in the commits above".
  has "a secret in the commits that would leave"
  ! git -C "$BASE/external.$CURRENT.git" rev-parse -q --verify refs/heads/x >/dev/null; check "nothing reached the other remote" $?
}

test_a_commit_on_a_detached_head_is_not_lost() {
  fixture
  as_session s-one open "$W" app
  local c
  c="$(clone)"
  git -C "$c" switch -q --detach
  printf 'precious\n' >"$c/p.txt"
  git -C "$c" add p.txt
  git -C "$c" commit -q -m precious >/dev/null 2>&1
  stop_as s-one
  has '"decision": "block"'
  run close "$W"
  rc_is 1
  has "commits not on the remote"
  [ -d "$c" ]; check "the clone stays" $?
}

# Creates a repo at projects/$1 with one commit on main and developer, and no remote.
local_repo() {
  git init -q -b main "$R/projects/$1"
  printf '%s\n' "$1" >"$R/projects/$1/readme.txt"
  git -C "$R/projects/$1" add readme.txt
  git -C "$R/projects/$1" commit -q -m base
  git -C "$R/projects/$1" switch -q -c developer
}

# A repo inside a repo: its clone is named after its whole path (/ as --), run and status reach it, a clone opened
# under the last folder (as before) is reused, and a clone folder of another repo with the same name is refused.
test_open_names_a_nested_repo_after_its_path() {
  fixture
  local_repo app/inner
  run open "$W" app/inner
  rc_is 0
  has "path: .work/clones/$W/app--inner"
  # difference: the record keys are branch.<name>.*, not aiwp.*
  eq "source" "$R/projects/app/inner" "$(rec "$(clone app--inner)" source)"
  run run "$W/app--inner" -- git rev-parse --abbrev-ref HEAD
  rc_is 0
  has "feat/sample-change"
  run status "$W"
  has ".work/clones/$W/app--inner  branch=feat/sample-change"
  mv "$(clone app--inner)" "$(clone inner)"
  run open "$W" app/inner
  rc_is 0
  has "path: .work/clones/$W/inner (already open)"
  [ ! -e "$(clone app--inner)" ]; check "no second clone of the same repo" $?
  local w2="2026-11-17-other-change"
  local_repo app--inner
  run open "$w2" app--inner
  rc_is 0
  has "path: .work/clones/$w2/app--inner"
  run open "$w2" app/inner
  rc_is 1
  has ".work/clones/$w2/app--inner exists and is not a clone of app/inner"
  run open "$w2" .
  rc_is 2
}

# AC-1: a fix-main/ clone (/bugfix main) starts from main of the remote (production), never from developer nor from
# a local main behind the remote, and records the base main; the hotfix bridge is gone.
test_open_fix_main_starts_from_the_remote_main() {
  fixture
  local hw="2026-11-17-hotfix-login-null" remote="$BASE/remote.$CURRENT.git" c
  printf 'unreleased\n' >"$R/projects/app/unreleased.txt"
  git -C "$R/projects/app" add unreleased.txt
  git -C "$R/projects/app" commit -q -m "unreleased work"
  git -C "$R/projects/app" push -q origin developer
  rm -rf "$BASE/other"
  git clone -q -b main "$remote" "$BASE/other"
  printf 'released later\n' >"$BASE/other/released.txt"
  git -C "$BASE/other" add released.txt
  git -C "$BASE/other" commit -q -m "released by another release"
  git -C "$BASE/other" push -q origin main
  run open "$hw" app --branch fix-main/login-null
  rc_is 0
  hasnt "hotfix:"
  has "start: fix-main/login-null starts from the tip of main, which has no version tag yet"
  has "pushed: fix-main/login-null"
  has "path: .work/clones/$hw/app"
  c="$R/.work/clones/$hw/app"
  eq "branch" fix-main/login-null "$(git -C "$c" symbolic-ref --short HEAD)"
  eq "starts at the remote main" "$(remote_sha main)" "$(git -C "$c" rev-parse HEAD)"
  if git -C "$c" merge-base --is-ancestor "$(remote_sha developer)" HEAD; then check "no commit of developer" 1; fi
  # difference: the record keys are branch.<name>.*, not aiwp.*
  eq "base recorded" main "$(rec "$c" base)"
  eq "no hotfix mark" "" "$(git -C "$c" config --get aiwp.hotfix)"
  # Regression: git clone --local copied the checked-out developer as a local branch, which close saw as commits off
  # the remote; a fix clone holds only its fix branch.
  eq "only the fix branch" fix-main/login-null "$(git -C "$c" for-each-ref --format='%(refname:short)' refs/heads)"
  run close "$hw"
  rc_is 1
  has "fix-main/login-null is not in main"
  hasnt "commits not on the remote"
  eq "projects/app untouched" developer "$(git -C "$R/projects/app" symbolic-ref --short HEAD)"
  run status "$hw"
  has "branch=fix-main/login-null base=main ahead=0"
  run open "$hw" app --branch fix-main/login-null
  rc_is 0
  has "(already open)"
  run open "$hw" app
  rc_is 1
  has ".work/clones/$hw/app is open already on fix-main/login-null, not feat/hotfix-login-null: use another <work>"
  run open "$W" app
  run open "$W" app --branch fix-main/login-null
  rc_is 1
  has "is open already on feat/sample-change, not fix-main/login-null"
  run open 2026-11-17-other-fix app --branch fix-main/session-expiry
  rc_is 0
  has "pushed: fix-main/session-expiry"
}

# Regression: projects/<repo> cloned with developer as its default branch has no local main; a fix-main/ open read
# refs/heads/main, exited 128 and left a half-made clone behind.
test_open_fix_main_without_a_local_main() {
  fixture
  local hw="2026-11-17-hotfix-no-local-main" c
  git -C "$R/projects/app" branch -q -D main
  run open "$hw" app --branch fix-main/no-local-main
  rc_is 0
  has "pushed: fix-main/no-local-main"
  c="$R/.work/clones/$hw/app"
  eq "branch" fix-main/no-local-main "$(git -C "$c" symbolic-ref --short HEAD)"
  eq "starts at the remote main" "$(remote_sha main)" "$(git -C "$c" rev-parse HEAD)"
  eq "projects/app still has no local main" "" "$(git -C "$R/projects/app" branch --list main)"
}

# AC-8: a repo with no main stops a fix-main/ open with a warning, and nothing is created for any repo; a repo with no
# developer (before the adoption) is no reason to stop any more: the bridge that needed it is gone.
test_open_fix_main_refuses_a_repo_without_main_or_developer() {
  fixture
  local hw="2026-11-17-hotfix-login-null" remote="$BASE/remote.$CURRENT.git"
  git -C "$remote" update-ref -d refs/heads/main
  run open "$hw" app --branch fix-main/login-null
  rc_is 1
  has "app has no main on its remote: a fix-main/ branch starts from the last version of main; nothing was created"
  [ ! -e "$R/.work/clones/$hw" ]; check "no clone folder" $?
  eq "no branch on the remote" none "$(remote_sha fix-main/login-null)"
  local_repo solo
  git -C "$R/projects/solo" branch -q -D main
  run open "$hw" solo --branch fix-main/login-null
  rc_is 1
  has "solo has no main: a fix-main/ branch starts from the last version of main"
  # Several repos: one refused, none created.
  local_repo good
  run open "$hw" good solo --branch fix-main/login-null
  rc_is 1
  [ ! -e "$R/.work/clones/$hw" ]; check "nothing created for the good repo either" $?
  # Regression: a repo that does not exist stops the check of the others, never passes as an empty folder.
  run open "$hw" good missing --branch fix-main/login-null
  rc_is 1
  has "repo not found: missing"
  hasnt "missing has no main"
  [ ! -e "$R/.work/clones/$hw" ]; check "nothing created with a missing repo" $?
  run open "$hw" good --from-main
  rc_is 2
  has "unknown option: --from-main"
  run open "$hw" good --branch fix-main/main
  rc_is 2
  has "the slug cannot be a base (main)"
  [ ! -e "$R/.work/clones/$hw" ]; check "still nothing created" $?
  run open "$hw" good --branch fix-main/login-null
  rc_is 0
  has "attention: good has no remote"
  eq "no remote: from the local main" "$(git -C "$R/projects/good" rev-parse main)" "$(git -C "$R/.work/clones/$hw/good" rev-parse HEAD)"
}

# The index of custom/ (scripts/index.py on custom/, the clock fixed) and a request committed in requests/to-do/ with
# its entry, ready to start (extra arguments are fields).
ixc() { (cd "$R" && AIWP_INDEX_NOW="${AIWP_INDEX_NOW:-2026-12-06T10:00:00Z}" python3 -I -B scripts/index.py --root custom "$@"); }
todo_request() { # name, field=value...
  local name="$1"
  shift
  mkdir -p "$R/custom/requests/to-do"
  printf '# %s\n' "$name" >"$R/custom/requests/to-do/$name.md"
  ixc add request "$name" summary="the $name request" ready=true "$@" >/dev/null || echo "FAIL fixture: add $name"
  git -C "$R/custom" add -- requests/index.json "requests/to-do/$name.md"
  git -C "$R/custom" commit -q -m "add $name" -- requests/index.json "requests/to-do/$name.md"
}
custom_remote() {
  git init -q --bare -b main "$BASE/custom.$CURRENT.git"
  git -C "$R/custom" remote add origin "$BASE/custom.$CURRENT.git"
  git -C "$R/custom" push -q origin main
}
custom_commits() { git -C "$R/custom" rev-list --count HEAD; }
custom_title() { git -C "$R/custom" log -1 --format=%s; }
# The state of custom/ the tests compare: HEAD and the porcelain status with untracked files.
custom_state() { git -C "$R/custom" rev-parse HEAD; git -C "$R/custom" status --porcelain --untracked-files=all; }
# A field of a request's entry in the index, as JSON.
entry_field() { ixc show "request:$1" --json | python3 -I -c 'import json, sys; print(json.dumps(json.load(sys.stdin)["item"].get(sys.argv[1])))' "$2"; }
# The paths a commit of custom/ changes, renames as R<score>, sorted.
custom_paths() { git -C "$R/custom" show -M --format= --name-status "${1:-HEAD}" | LC_ALL=C sort; }

# AC-1 of index-json part 3: open --request moves the request to-do -> doing through the index, in one commit holding
# the rename (content 100% equal) and its entry, pushed; resuming makes no second commit.
test_open_request_moves_it_to_doing_once() {
  fixture
  custom_remote
  todo_request r
  local before
  before="$(custom_commits)"
  export CLAUDECODE=1
  run open "$W" app --request r.md
  unset CLAUDECODE
  rc_is 0
  has "path: .work/clones/$W/app"
  has "shape: ok"
  has "committed in custom/"
  has "chore(requests): start r"
  has "pushed: custom/ main"
  # W-6: the commit it sits on (the request added, not pushed) leaves with it, named.
  has "  with a commit it sits on, not a transition of the index: $(git -C "$R/custom" log -1 --format=%h HEAD~1) add r"
  has "request: custom/requests/doing/r.md (in progress in .work/clones/$W)"
  [ -f "$R/custom/requests/doing/r.md" ] && [ ! -e "$R/custom/requests/to-do/r.md" ]; check "moved to doing/" $?
  eq "one commit in custom/" "$((before + 1))" "$(custom_commits)"
  eq "start commit title" "chore(requests): start r" "$(custom_title)"
  git -C "$R/custom" log -1 --format=%B | grep -q "in progress: .work/clones/$W, branch feat/sample-change, repos app"; check "body names the work" $?
  git -C "$R/custom" log -1 --format=%B | grep -qx '\[#automatic-agent-commit\]'; check "agent trailer inside Claude Code" $?
  eq "the rename and its entry only" "$(printf 'M\trequests/index.json\nR100\trequests/to-do/r.md\trequests/doing/r.md')" "$(custom_paths)"
  eq "the entry is doing" '"doing"' "$(entry_field r status)"
  eq "one history entry more" 2 "$(ixc history r | wc -l | tr -d ' ')"
  eq "custom/ clean" "" "$(git -C "$R/custom" status --porcelain)"
  eq "pushed to the remote of custom/" "$(git -C "$R/custom" rev-parse HEAD)" "$(git -C "$BASE/custom.$CURRENT.git" rev-parse main)"
  eq "the work records it" "custom/requests/doing/r.md" "$(cat "$R/.work/clones/$W/.request")"
  run status
  has ".work/clones/$W  request=custom/requests/doing/r.md"
  has ".work/clones/$W/app  branch=feat/sample-change"
  hasnt "stale:"
  # Resume in the same work: found in doing through the index, the clone reused, no new commit.
  run open "$W" app --request r
  rc_is 0
  has "(already open)"
  eq "no second start commit" "$((before + 1))" "$(custom_commits)"
  run open "$W" app --request custom/requests/doing/r.md
  rc_is 0
  eq "the path form too" "$((before + 1))" "$(custom_commits)"
}

test_open_request_commits_an_untracked_request_then_moves_it() {
  fixture
  mkdir -p "$R/custom/requests/to-do"
  printf '# U, written by hand\n' >"$R/custom/requests/to-do/u.md"
  ixc add request u summary="by hand" ready=true >/dev/null
  # Unrelated work in custom/: an untracked note, a staged file and a changed tracked one stay as they are.
  printf 'draft\n' >"$R/custom/notes.md"
  printf 'staged\n' >"$R/custom/staged.md"
  git -C "$R/custom" add -- staged.md
  printf 'changed\n' >>"$R/custom/README.md"
  local before
  before="$(custom_commits)"
  run open "$W" app --request u
  rc_is 0
  has "committed in custom/: "
  has "chore(requests): add u"
  has "chore(requests): start u"
  has "request: custom/requests/doing/u.md (in progress in .work/clones/$W)"
  [ -f "$R/custom/requests/doing/u.md" ] && [ ! -e "$R/custom/requests/to-do/u.md" ]; check "moved to doing/" $?
  eq "two commits in custom/" "$((before + 2))" "$(custom_commits)"
  eq "the add commit holds the request and its entry" "$(printf 'A\trequests/index.json\nA\trequests/to-do/u.md')" "$(custom_paths HEAD~1)"
  eq "the file as written" "# U, written by hand" "$(git -C "$R/custom" show HEAD~1:requests/to-do/u.md)"
  eq "then the rename and the entry" "$(printf 'M\trequests/index.json\nR100\trequests/to-do/u.md\trequests/doing/u.md')" "$(custom_paths)"
  grep -q "^validate --only secrets --path custom --files " "$VALIDATE_LOG"; check "the files were scanned" $?
  eq "the rest of custom/ untouched" "A  staged.md
 M README.md
?? notes.md" "$(git -C "$R/custom" status --porcelain --untracked-files=all | sort)"
  eq "staged.md still staged, not committed" "staged" "$(git -C "$R/custom" show :staged.md)"
  eq "the work records it" "custom/requests/doing/u.md" "$(cat "$R/.work/clones/$W/.request")"
}

test_open_request_commits_a_changed_request_then_moves_it() {
  fixture
  todo_request c
  printf 'more, not committed\n' >>"$R/custom/requests/to-do/c.md"
  printf 'draft\n' >"$R/custom/notes.md"
  local before
  before="$(custom_commits)"
  run open "$W" app --request c.md
  rc_is 0
  has "chore(requests): add c"
  has "chore(requests): start c"
  eq "two commits in custom/" "$((before + 2))" "$(custom_commits)"
  eq "the change committed first" "M	requests/to-do/c.md" "$(custom_paths HEAD~1)"
  eq "with the text on disk" "# c
more, not committed" "$(git -C "$R/custom" show HEAD:requests/doing/c.md)"
  eq "then the rename" "$(printf 'M\trequests/index.json\nR100\trequests/to-do/c.md\trequests/doing/c.md')" "$(custom_paths)"
  eq "only notes.md left out" "?? notes.md" "$(git -C "$R/custom" status --porcelain --untracked-files=all)"
  # A committed request needs no scan: the next one goes straight to the rename.
  rm -f "$VALIDATE_LOG"
  todo_request d
  run open 2026-11-17-other app --branch feat/other --request d
  rc_is 0
  hasnt "chore(requests): add d"
  [ ! -e "$VALIDATE_LOG" ]; check "no scan of a committed request" $?
  # Another entry changed and not committed in requests/index.json: refused before any clone, nothing changed.
  printf 'by hand\n' >>"$R/custom/requests/to-do/e.md"
  ixc add request e summary=e ready=true >/dev/null
  ixc set d priority=high >/dev/null
  local state
  state="$(custom_state)"
  run open 2026-11-18-third app --branch feat/third --request e
  rc_is 1
  has "cannot be committed as request:e alone"
  has "request:d: its entry changed, and it is not an item of this operation"
  [ ! -e "$R/.work/clones/2026-11-18-third" ]; check "nothing cloned" $?
  eq "custom/ unchanged" "$state" "$(custom_state)"
}

test_open_request_with_a_secret_is_refused_with_nothing_changed() {
  fixture
  mkdir -p "$R/custom/requests/to-do"
  # An invented token in the shape gitleaks' github-pat rule finds, built at run time so no file holds it.
  printf '# S\ntoken: %s%s\n' "ghp_" "0123456789abcdefghijABCDEFGHIJabcdef" >"$R/custom/requests/to-do/s.md"
  ixc add request s summary=s ready=true >/dev/null
  printf 'draft\n' >"$R/custom/notes.md"
  local before
  before="$(custom_state)"
  run open "$W" app --request s
  rc_is 1
  has "leaks found"
  has "holds a secret"
  hasnt "ghp_0123"
  [ ! -e "$R/.work/clones/$W" ]; check "nothing cloned" $?
  eq "no branch on the remote" none "$(remote_sha feat/sample-change)"
  eq "custom/ unchanged" "$before" "$(custom_state)"
  [ ! -e "$R/custom/requests/doing" ]; check "nothing moved" $?
  # The same file tracked, with the secret as a change not committed: refused the same way.
  rm -f "$R/custom/requests/to-do/s.md" "$R/custom/requests/index.json"
  todo_request t
  printf 'token: %s%s\n' "ghp_" "0123456789abcdefghijABCDEFGHIJabcdef" >>"$R/custom/requests/to-do/t.md"
  before="$(custom_state)"
  run open "$W" app --request t
  rc_is 1
  has "custom/requests/to-do/t.md holds a secret"
  eq "custom/ unchanged again" "$before" "$(custom_state)"
  [ ! -e "$R/.work/clones/$W" ]; check "still nothing cloned" $?
}

test_open_request_refuses_when_the_scan_cannot_run() {
  fixture
  mkdir -p "$R/custom/requests/to-do"
  printf '# U\n' >"$R/custom/requests/to-do/u.md"
  ixc add request u summary=u ready=true >/dev/null
  local before
  before="$(custom_state)"
  export DOCKER_INFO_EXIT=1
  run open "$W" app --request u
  unset DOCKER_INFO_EXIT
  rc_is 1
  has "the secret scan of custom/requests/to-do/u.md did not run (Docker did not respond)"
  has "commit it and requests/index.json by path in custom/"
  [ ! -e "$VALIDATE_LOG" ]; check "validate not called without Docker" $?
  [ ! -e "$R/.work/clones/$W" ]; check "nothing cloned" $?
  eq "custom/ unchanged" "$before" "$(custom_state)"
  # validate.sh failing with no finding (a tool error) is no pass either.
  printf '#!/usr/bin/env bash\necho "FAIL secrets: image pull failed"\nexit 1\n' >"$BASE/validate.sh"
  run open "$W" app --request u
  rc_is 1
  has "the secret scan of custom/requests/to-do/u.md did not run"
  eq "custom/ still unchanged" "$before" "$(custom_state)"
  # Ignored by custom/.gitignore: refused before any scan.
  printf 'requests/to-do/i.md\n' >"$R/custom/.gitignore"
  printf '# I\n' >"$R/custom/requests/to-do/i.md"
  ixc add request i summary=i ready=true >/dev/null
  run open "$W" app --request i
  rc_is 1
  has "custom/requests/to-do/i.md is ignored by git in custom/"
  [ ! -e "$R/.work/clones/$W" ]; check "still nothing cloned" $?
}

test_open_request_refuses_before_anything_is_created() {
  fixture
  todo_request c
  run open "$W" app --request nope.md
  rc_is 1
  has "request not found in the index of custom/: nope"
  run open "$W" app --request .work/request.md
  rc_is 2
  run open "$W" app --request custom/requests/qa/c.md
  rc_is 2
  run open "$W" app --request
  rc_is 2
  run open "$W" app --request custom/requests/doing/c.md
  rc_is 1
  has "request:c is to-do (custom/requests/to-do/c.md), not in doing/"
  # A required predecessor still pending, an idea not ready: refused, naming why.
  todo_request first
  todo_request second 'after=[{"name":"first","order":"required"}]'
  run open "$W" app --request second
  rc_is 1
  has "not eligible: request:second"
  has "first"
  todo_request idea ready=false
  run open "$W" app --request idea
  rc_is 1
  has "ready"
  # A file of the same name in doing/: refused.
  mkdir -p "$R/custom/requests/doing"
  printf '# C in progress\n' >"$R/custom/requests/doing/c.md"
  run open "$W" app --request c
  rc_is 1
  has "custom/requests/doing/c.md exists: that request is in progress"
  rm -f "$R/custom/requests/doing/c.md"
  [ ! -e "$R/.work/clones/$W" ]; check "nothing created" $?
  eq "no branch on the remote" none "$(remote_sha feat/sample-change)"
  eq "c did not move" '"to-do"' "$(entry_field c status)"
  # Merged already: refused.
  ixc move first dev >/dev/null
  git -C "$R/custom" add -A
  git -C "$R/custom" commit -q -m "first merged"
  run open "$W" app --request first
  rc_is 1
  has "request:first is in dev: it was merged and does not run again"
  # Another work records the request in doing/; a work that records another request.
  run open "$W" app --request c
  rc_is 0
  run open 2026-11-17-other app --branch feat/other --request c
  rc_is 1
  # difference: wording of a library (link.py): "resume it there, or start it over".
  has "is in progress in .work/clones/$W: resume it there, or start it over"
  [ ! -e "$R/.work/clones/2026-11-17-other" ]; check "no other work created" $?
  todo_request d
  run open "$W" app --request d
  rc_is 1
  has ".work/clones/$W records another request (custom/requests/doing/c.md)"
  eq "d did not move" '"to-do"' "$(entry_field d status)"
}

# A stand-in for scripts/index.py that runs the real one, then, after the command named in FAKE_INDEX_ON (move or
# set), spoils what it wrote as FAKE_INDEX says: field (a field of the item's entry no move changes), other (another
# entry), content (the item's file), so the commit is not the operation alone and the shape check refuses it.
fake_index() {
  mv "$R/scripts/index.py" "$R/scripts/index-real.py"
  cat >"$R/scripts/index.py" <<'PY'
import json, os, subprocess, sys
here = os.path.dirname(os.path.abspath(__file__))
code = subprocess.call([sys.executable, '-I', '-B', os.path.join(here, 'index-real.py'), *sys.argv[1:]])
argv = sys.argv[1:]
on, how = os.environ.get('FAKE_INDEX_ON'), os.environ.get('FAKE_INDEX')
if code == 0 and on and how and on in argv:
    root = argv[argv.index('--root') + 1]
    name = argv[argv.index(on) + 1].split(':')[-1]
    path = os.path.join(root, 'requests', 'index.json')
    data = json.load(open(path))
    for item in data['items']:
        if how == 'field' and item['name'] == name:
            item['priority'] = 'low'
        if how == 'other' and item['name'] != name:
            item['summary'] = 'changed by another hand'
        if how == 'content' and item['name'] == name:
            with open(os.path.join(os.path.dirname(root), item['path']), 'a') as handle:
                handle.write('one more line\n')
    if how != 'content':
        with open(path, 'w') as handle:
            json.dump(data, handle, indent=2)
            handle.write('\n')
sys.exit(code)
PY
}

# AC-1: a start commit with any other difference than the rename and the entry's move is refused before HEAD moves:
# nothing is committed or pushed, and the move is put back while it is still what the script wrote.
test_open_request_refuses_a_commit_that_is_not_the_move_alone() {
  fixture
  custom_remote
  todo_request r
  todo_request o
  git -C "$R/custom" push -q origin main
  fake_index
  local state remote how w
  state="$(custom_state)"
  remote="$(git -C "$BASE/custom.$CURRENT.git" rev-parse main)"
  for how in field other; do
    w="2026-11-2$([ "$how" = field ] && echo 0 || echo 1)-$how"
    FAKE_INDEX_ON=move FAKE_INDEX=$how run open "$w" app --branch "feat/$how" --request r
    rc_is 1
    has "is not that operation alone"
    has "the move written on disk was put back"
    has "the commit of the move of request:r to doing was refused"
    hasnt "pushed: custom/"
    eq "$how: custom/ as it was" "$state" "$(custom_state)"
    eq "$how: nothing pushed" "$remote" "$(git -C "$BASE/custom.$CURRENT.git" rev-parse main)"
  done
  has "FAIL shape: request:o: its entry changed, and it is not an item of this operation"
  FAKE_INDEX_ON=move FAKE_INDEX=field run open 2026-11-22-again app --branch feat/again --request r
  has "FAIL shape: request:r: field priority changed"
  # The file's content changed: not a pure rename; what is no longer the script's is left on disk, and named.
  FAKE_INDEX_ON=move FAKE_INDEX=content run open 2026-11-23-content app --branch feat/content --request r
  rc_is 1
  has "is not a pure rename: its content changed"
  # difference: a refused transition commit is rolled back in full by transition.py, the operation's own writes
  # included, so the content changed by the operation is put back too and custom/ is as it was.
  has "the move written on disk was put back"
  eq "content: custom/ as it was" "$state" "$(custom_state)"
  eq "content: HEAD as it was" "$(printf '%s' "$state" | head -n 1)" "$(git -C "$R/custom" rev-parse HEAD)"
  eq "content: nothing pushed" "$remote" "$(git -C "$BASE/custom.$CURRENT.git" rev-parse main)"
}

test_close_discard_puts_the_request_back_in_to_do() {
  fixture
  todo_request r
  run open "$W" app --request r
  local c before
  c="$(clone)"
  commit_in "$c" a.txt half-done
  # A file of the same name in to-do/, or a change not committed in doing/ or in the index: refused, nothing deleted.
  printf '# another r\n' >"$R/custom/requests/to-do/r.md"
  run close "$W" --discard
  rc_is 1
  has "custom/requests/to-do/r.md exists"
  [ -d "$c" ]; check "folder kept" $?
  rm -f "$R/custom/requests/to-do/r.md"
  printf 'not committed\n' >>"$R/custom/requests/doing/r.md"
  run close "$W" --discard
  rc_is 1
  has "has changes not committed"
  [ -d "$c" ]; check "folder kept again" $?
  git -C "$R/custom" checkout -q -- requests/doing/r.md
  printf ' ' >>"$R/custom/requests/index.json"
  run close "$W" --discard
  rc_is 1
  has "custom/ has changes not committed in what this commit would hold"
  [ -d "$c" ]; check "folder kept a third time" $?
  git -C "$R/custom" checkout -q -- requests/index.json
  before="$(custom_commits)"
  run close "$W" --discard
  rc_is 0
  has "closed: .work/clones/$W"
  has "shape: ok"
  has "attention: custom/ has no remote: the commit stays in custom/"
  has "request: custom/requests/to-do/r.md (pending again)"
  [ -f "$R/custom/requests/to-do/r.md" ] && [ ! -e "$R/custom/requests/doing/r.md" ]; check "back in to-do" $?
  eq "one commit in custom/" "$((before + 1))" "$(custom_commits)"
  eq "put back title" "chore(requests): put back r" "$(custom_title)"
  eq "the rename and its entry only" "$(printf 'M\trequests/index.json\nR100\trequests/doing/r.md\trequests/to-do/r.md')" "$(custom_paths)"
  eq "the entry is to-do" '"to-do"' "$(entry_field r status)"
  ! git -C "$R/custom" log -1 --format=%B | grep -q '\[#automatic-agent-commit\]'; check "no agent trailer outside Claude Code" $?
  eq "custom/ clean" "" "$(git -C "$R/custom" status --porcelain)"
  [ "$(remote_sha feat/sample-change)" != none ]; check "discard keeps the remote branch" $?
  run close 2026-11-17-none --start-over
  rc_is 2
  run close "$W" --bogus
  rc_is 2
}

# AC-1: the put back with any other difference is refused: nothing committed or pushed, the move put back.
test_close_discard_refuses_a_commit_that_is_not_the_move_alone() {
  fixture
  custom_remote
  todo_request r
  todo_request o
  git -C "$R/custom" push -q origin main
  run open "$W" app --request r
  rc_is 0
  fake_index
  local state remote
  state="$(custom_state)"
  remote="$(git -C "$BASE/custom.$CURRENT.git" rev-parse main)"
  FAKE_INDEX_ON=move FAKE_INDEX=other run close "$W" --discard
  rc_is 1
  has "FAIL shape: request:o: its entry changed"
  has "the move written on disk was put back"
  has "the request stays in doing/"
  eq "custom/ as it was" "$state" "$(custom_state)"
  eq "nothing pushed" "$remote" "$(git -C "$BASE/custom.$CURRENT.git" rev-parse main)"
}

test_status_names_the_request_and_flags_stale_doing_files() {
  fixture
  todo_request old
  ixc move old doing >/dev/null
  git -C "$R/custom" add -A
  git -C "$R/custom" commit -q -m "old in doing"
  todo_request r
  run status
  has "no clone under .work/clones/"
  has "stale: custom/requests/doing/old.md (no open work records it: /request old.md resumes it or starts over)"
  run open "$W" app --request r
  run status
  has ".work/clones/$W  request=custom/requests/doing/r.md"
  has "stale: custom/requests/doing/old.md"
  hasnt "stale: custom/requests/doing/r.md"
  run status "$W"
  has ".work/clones/$W  request=custom/requests/doing/r.md"
  hasnt "stale:"
  # The file left doing/ while the work stays open: named missing.
  git -C "$R/custom" mv requests/doing/r.md requests/r2.md
  run status
  has ".work/clones/$W  request=custom/requests/doing/r.md (missing)"
  # A plain close after the work merged: the work goes; a file still in doing/ becomes stale.
  git -C "$R/custom" mv requests/r2.md requests/doing/r.md
  git -C "$R/projects/app" fetch -q origin feat/sample-change
  git -C "$R/projects/app" merge -q --ff-only FETCH_HEAD
  run close "$W"
  rc_is 0
  has "attention: custom/requests/doing/r.md is still in doing/: /merge moves it to dev/"
  run status
  has "stale: custom/requests/doing/r.md"
}

test_start_over_deletes_the_work_and_its_remote_branch() {
  fixture
  todo_request r
  run open "$W" app --request r
  local c dev before w2="2026-11-17-sample-change"
  c="$(clone)"
  dev="$(remote_sha developer)"
  commit_in "$c" a.txt half-done
  printf -- '---\n\n## Stopped — 2026-11-16\n\nwave 1 done\n' >>"$R/custom/requests/doing/r.md"
  git -C "$R/custom" commit -q -m stopped -- requests/doing/r.md
  # Someone else pushed to the branch: the lease keeps it, nothing deleted.
  git clone -q -b feat/sample-change "$BASE/remote.$CURRENT.git" "$BASE/other.$CURRENT"
  git -C "$BASE/other.$CURRENT" commit -q --allow-empty -m "from elsewhere"
  git -C "$BASE/other.$CURRENT" push -q origin feat/sample-change
  run close "$W" --discard --start-over
  rc_is 1
  has "could not be deleted on the remote"
  [ -d "$c" ]; check "folder kept" $?
  eq "branch kept" "$(git -C "$BASE/other.$CURRENT" rev-parse HEAD)" "$(remote_sha feat/sample-change)"
  git -C "$c" pull -q --no-rebase --no-edit origin feat/sample-change
  before="$(custom_commits)"
  run close "$W" --discard --start-over
  rc_is 0
  # difference: wording of a library (life.py): the line ends "(start over)", not the clone's name.
  has "deleted on the remote: feat/sample-change (start over)"
  has "closed: .work/clones/$W"
  has "request: custom/requests/doing/r.md stays in doing/"
  [ ! -e "$R/.work/clones/$W" ]; check "no old work folder" $?
  eq "no remote branch" none "$(remote_sha feat/sample-change)"
  eq "developer untouched" "$dev" "$(remote_sha developer)"
  eq "still in doing/" "Discarded on $(date +%Y-%m-%d): started over." "$(tail -n 1 "$R/custom/requests/doing/r.md")"
  eq "one commit in custom/" "$((before + 1))" "$(custom_commits)"
  eq "start over title" "chore(requests): start over r" "$(custom_title)"
  eq "custom/ clean" "" "$(git -C "$R/custom" status --porcelain)"
  eq "the entry still doing" '"doing"' "$(entry_field r status)"
  # The new clone: same branch name, from the base, no start commit.
  run open "$w2" app --branch feat/sample-change --request r
  rc_is 0
  has "pushed: feat/sample-change"
  eq "new clone from the base" "$(git -C "$R/projects/app" rev-parse developer)" "$(git -C "$R/.work/clones/$w2/app" rev-parse HEAD)"
  eq "no new commit in custom/" "$((before + 1))" "$(custom_commits)"
  eq "the new work records it" "custom/requests/doing/r.md" "$(cat "$R/.work/clones/$w2/.request")"
  # A ## Stopped section already marked: no second line, no commit.
  run close "$w2" --discard --start-over
  rc_is 0
  eq "no second Discarded line" 1 "$(grep -c '^Discarded on' "$R/custom/requests/doing/r.md")"
  eq "no commit for an unchanged file" "$((before + 1))" "$(custom_commits)"
}

test_resume_opens_the_remote_branch_when_the_folder_is_gone() {
  fixture
  todo_request r
  run open "$W" app --request r
  local c sha before
  c="$(clone)"
  commit_in "$c" a.txt wave-one
  sha="$(git -C "$c" rev-parse HEAD)"
  rm -rf "${R:?}/.work/clones/$W"
  before="$(custom_commits)"
  run status
  has "stale: custom/requests/doing/r.md"
  run open "$W" app --request r
  rc_is 1
  has "already exists on the remote of app: choose another --branch (or --resume to go on with it)"
  run open "$W" app --request r --resume
  rc_is 0
  # difference: wording of a library (life.py): the remote is named, "from origin".
  has "resumed: feat/sample-change from origin"
  eq "on the remote branch" "$sha" "$(git -C "$c" rev-parse HEAD)"
  eq "no commit in custom/" "$before" "$(custom_commits)"
  commit_in "$c" b.txt wave-two
  has "aiwp: pushed feat/sample-change"
  eq "the next commit is pushed" "$(git -C "$c" rev-parse HEAD)" "$(remote_sha feat/sample-change)"
  run status "$W"
  has "not-pushed=0"
  run open 2026-11-17-fresh app --branch feat/fresh --resume
  rc_is 0
  has "attention: feat/fresh is not on the remote of app: it starts from developer"
}

# What phase 1 and phase 2 of the gate leave for merged, without running them: the clone's HEAD recorded as the sha
# phase 1 judged, kept by a passed phase 2 (.work/clones/<work>/.gate-<clone>.merged; .gate-<clone> while phase 2 has not
# passed), and developer of projects/<repo> and of its remote at it.
gate_passed() { # clone
  local c sha
  c="$(clone "${1:-app}")"
  sha="$(git -C "$c" rev-parse HEAD)"
  rm -f "$R/.work/clones/$W/.gate-${1:-app}"
  printf '%s %s %s\n' "$sha" "$(git -C "$R/projects/app" rev-parse developer)" "$(date +%s)" \
    >"$R/.work/clones/$W/.gate-${1:-app}.merged"
  git -C "$R/projects/app" fetch -q origin feat/sample-change
  git -C "$R/projects/app" merge -q --ff-only "$sha"
  git -C "$R/projects/app" push -q origin developer
}
execution() { printf -- '\n---\n\n## Execution — 2026-12-06, merged into developer\n\n%s\n' "$2" >>"$R/custom/requests/$1"; }

# BR-2 and AC-1 of index-json part 3: /merge's merged takes the request doing -> dev with its Execution block in one
# commit of custom/, recording the repo with the sha phase 1 judged; run again it says already; a later merge of the
# same repo replaces its sha; anything else in the commit refuses it, nothing pushed.
test_merged_moves_the_request_to_dev_with_the_judged_sha() {
  fixture
  custom_remote
  todo_request r
  git -C "$R/custom" push -q origin main
  run open "$W" app --request r
  rc_is 0
  local c sha before
  c="$(clone)"
  commit_in "$c" a.txt "done"
  # Before phase 1: refused, nothing changed.
  run merged "$W/app"
  rc_is 1
  has "phase 1 of the gate has not passed for $W/app"
  sha="$(git -C "$c" rev-parse HEAD)"
  printf '%s x 0\n' "$sha" >"$R/.work/clones/$W/.gate-app"
  run merged "$W/app"
  rc_is 1
  has "developer of projects/app does not hold $sha yet: run phase 2 first"
  gate_passed app
  execution doing/r.md "- AC-1 proven: the test of a.txt"
  printf ' ' >>"$R/custom/requests/index.json"
  run merged "$W/app"
  rc_is 1
  has "changes not committed in what this commit would hold"
  git -C "$R/custom" checkout -q -- requests/index.json
  rm -f "$VALIDATE_LOG"
  before="$(custom_commits)"
  export CLAUDECODE=1
  run merged "$W/app"
  unset CLAUDECODE
  rc_is 0
  has "shape: ok"
  has "chore(requests): merged r into developer"
  has "pushed: custom/ main"
  has "request: custom/requests/dev/r.md (dev; app at ${sha:0:12})"
  grep -q "^validate --only secrets --path custom --files " "$VALIDATE_LOG"; check "the Execution block was scanned" $?
  eq "one commit" "$((before + 1))" "$(custom_commits)"
  eq "its paths" "$(printf 'D\trequests/doing/r.md\nA\trequests/dev/r.md\nM\trequests/index.json' | LC_ALL=C sort)" \
    "$(git -C "$R/custom" show --no-renames --format= --name-status HEAD | LC_ALL=C sort)"
  git -C "$R/custom" log -1 --format=%B | grep -q "app at ${sha:0:12}, the commit phase 1 judged"; check "body names the sha" $?
  git -C "$R/custom" log -1 --format=%B | grep -q "the Execution block of the merge"; check "body names the block" $?
  eq "status dev" '"dev"' "$(entry_field r status)"
  eq "repos" "[{\"name\": \"app\", \"sha\": \"$sha\"}]" "$(entry_field r repos)"
  git -C "$R/custom" show HEAD:requests/dev/r.md | grep -q "AC-1 proven"; check "the block committed with the move" $?
  eq "custom/ clean" "" "$(git -C "$R/custom" status --porcelain)"
  eq "pushed" "$(git -C "$R/custom" rev-parse HEAD)" "$(git -C "$BASE/custom.$CURRENT.git" rev-parse main)"
  eq "check" "OK" "$(ixc check)"
  # Again: nothing to commit.
  before="$(custom_commits)"
  run merged "$W/app"
  rc_is 0
  has "already: request:r is in dev with app at ${sha:0:12}"
  eq "no commit" "$before" "$(custom_commits)"
  # A later merge of the same repo (the request of several merges): its sha replaced, the request stays dev.
  commit_in "$c" b.txt more
  gate_passed app
  sha="$(git -C "$c" rev-parse HEAD)"
  run merged "$W/app"
  rc_is 0
  eq "the sha replaced" "[{\"name\": \"app\", \"sha\": \"$sha\"}]" "$(entry_field r repos)"
  eq "only the index" "M	requests/index.json" "$(custom_paths)"
  eq "one history entry for dev" 1 "$(ixc history r | grep -c 'doing -> dev')"
  # A request in qa is refused.
  ixc move r qa >/dev/null
  git -C "$R/custom" add -A && git -C "$R/custom" commit -q -m qa
  run merged "$W/app"
  rc_is 1
  has "refused: request:r is qa"
}

# A pre-receive hook of the remote of custom/ that refuses every push (on), or none (off).
custom_refuse() {
  local hook="$BASE/custom.$CURRENT.git/hooks/pre-receive"
  if [ "$1" = on ]; then
    printf '#!/usr/bin/env bash\necho "refused by the test" >&2\nexit 1\n' >"$hook"
    chmod +x "$hook"
  else
    rm -f "$hook"
  fi
}
custom_on_remote() { git -C "$BASE/custom.$CURRENT.git" rev-parse main; }

# W-6 of the merge review of index-json part 3: the commit of open --request and of merged made and not pushed (its
# push failed; a run stopped before it leaves the same state): run again, each moves nothing more and pushes it, once,
# naming it; once pushed, a rerun says nothing of custom/; a commit not pushed that is not a transition stops the push
# of a rerun, named, nothing pushed.
test_a_request_commit_left_unpushed_is_pushed_by_the_rerun() {
  fixture
  custom_remote
  todo_request r
  git -C "$R/custom" push -q origin main
  local start merged before c
  custom_refuse on
  run open "$W" app --request r
  rc_is 0
  has "attention: the push of custom/ failed"
  start="$(git -C "$R/custom" rev-parse HEAD)"
  [ "$start" != "$(custom_on_remote)" ]
  check "the start commit stays only in custom/" $?
  custom_refuse off
  before="$(custom_commits)"
  run open "$W" app --request r
  rc_is 0
  has "(already open)"
  has "pushed: custom/ main"
  has "  with a commit an earlier run left unpushed: $(git -C "$R/custom" log -1 --format=%h "$start") chore(requests): start r"
  eq "the start commit pushed" "$start" "$(custom_on_remote)"
  eq "no second start commit" "$before" "$(custom_commits)"
  run open "$W" app --request r
  rc_is 0
  hasnt "pushed: custom/"
  hasnt "left unpushed"
  # merged.
  c="$(clone)"
  commit_in "$c" a.txt "done"
  gate_passed app
  custom_refuse on
  run merged "$W/app"
  rc_is 0
  has "attention: the push of custom/ failed"
  merged="$(git -C "$R/custom" rev-parse HEAD)"
  custom_refuse off
  before="$(custom_commits)"
  run merged "$W/app"
  rc_is 0
  has "already: request:r is in dev"
  has "  with a commit an earlier run left unpushed: $(git -C "$R/custom" log -1 --format=%h "$merged") chore(requests): merged r into developer"
  eq "the merged commit pushed" "$merged" "$(custom_on_remote)"
  eq "no second merged commit" "$before" "$(custom_commits)"
  # Another commit not pushed: a rerun pushes nothing, naming it.
  printf 'a note\n' >"$R/custom/notes.md"
  git -C "$R/custom" add notes.md
  git -C "$R/custom" commit -q -m "docs: a note"
  run merged "$W/app"
  rc_is 0
  has "attention: custom/ has commits not pushed that are not transitions of its index"
  has "  not pushed: $(git -C "$R/custom" log -1 --format=%h) docs: a note"
  eq "nothing pushed" "$merged" "$(custom_on_remote)"
}

# merged of a request that never went through doing (to-do -> dev, --request), one written by /merge itself (its
# entry not committed: an add first), and the refusals of a commit that is not the operation alone.
test_merged_from_to_do_and_refusals() {
  fixture
  custom_remote
  todo_request t
  todo_request o
  git -C "$R/custom" push -q origin main
  run open "$W" app
  rc_is 0
  local c sha state remote
  c="$(clone)"
  commit_in "$c" a.txt "done"
  gate_passed app
  sha="$(git -C "$c" rev-parse HEAD)"
  run merged "$W/app"
  rc_is 2
  has "records no request: give --request <name>"
  # A commit with another entry changed, or a field of the request beyond repos: refused, put back, nothing pushed.
  fake_index
  execution to-do/t.md "- AC-1 proven"
  state="$(custom_state)"
  remote="$(git -C "$BASE/custom.$CURRENT.git" rev-parse main)"
  FAKE_INDEX_ON=set FAKE_INDEX=field run merged "$W/app" --request t
  rc_is 1
  has "FAIL shape: request:t: field priority changed"
  has "the move written on disk was put back"
  eq "custom/ as it was" "$state" "$(custom_state)"
  eq "nothing pushed" "$remote" "$(git -C "$BASE/custom.$CURRENT.git" rev-parse main)"
  FAKE_INDEX_ON=set FAKE_INDEX=other run merged "$W/app" --request t
  rc_is 1
  has "FAIL shape: request:o: its entry changed"
  eq "custom/ as it was again" "$state" "$(custom_state)"
  run merged "$W/app" --request t
  rc_is 0
  has "chore(requests): merged t into developer"
  eq "to-do -> dev" '"dev"' "$(entry_field t status)"
  eq "repos" "[{\"name\": \"app\", \"sha\": \"$sha\"}]" "$(entry_field t repos)"
  # A request /merge wrote itself: its file and entry committed first, then the move.
  printf '# n\n\n## Requested\n\nby hand\n' >"$R/custom/requests/to-do/n.md"
  ixc add request n summary=n >/dev/null
  local before
  before="$(custom_commits)"
  run merged "$W/app" --request n
  rc_is 0
  has "chore(requests): add n"
  has "chore(requests): merged n into developer"
  eq "two commits" "$((before + 2))" "$(custom_commits)"
  eq "the add" "$(printf 'A\trequests/to-do/n.md\nM\trequests/index.json')" "$(custom_paths HEAD~1)"
  eq "check" "OK" "$(ixc check)"
  # A fix of qa or main is /bugfix's.
  run open 2026-11-30-fix app --branch fix-main/login-null
  printf '%s x 0\n' "$sha" >"$R/.work/clones/2026-11-30-fix/.gate-app"
  run merged 2026-11-30-fix/app --request o
  rc_is 1
  has "is a fix of main or its way down: /bugfix records its request"
}

# index passes custom/ to scripts/index.py and adds nothing: the same output and exit code as the script (AC-7).
# product-urgent-fixes BR-3: index set --step, a step record of /request, is committed at once in custom/ from HEAD
# (its entry only, checked by index shape --step) and pushed; another session's change not committed in
# requests/index.json stays on disk, out of the commit; the same record again commits nothing; a refusal commits
# nothing.
test_a_step_record_is_committed_at_once() {
  fixture
  custom_remote
  mkdir -p "$R/custom/requests/to-do"
  printf '# r\n\n## 11. Steps and effort\n\n### step1: it\n' >"$R/custom/requests/to-do/r.md"
  ixc add request r summary="the r request" ready=true \
    'steps=[{"id": "step1", "profile": ["developer"], "model": "m", "effort": "high", "status": "pending"}]' >/dev/null
  git -C "$R/custom" add -- requests/index.json requests/to-do/r.md
  git -C "$R/custom" commit -q -m "add r" -- requests/index.json requests/to-do/r.md
  todo_request o
  git -C "$R/custom" push -q origin main
  ixc set o summary="changed by another session" >/dev/null
  local before
  before="$(custom_commits)"
  export CLAUDECODE=1
  AIWP_INDEX_NOW=2026-12-06T11:00:00Z run index set r --step step1 status=doing effort=xhigh
  unset CLAUDECODE
  rc_is 0
  has "set: request:r step1 status, step1 effort"
  has "shape: ok"
  has "committed in custom/: $(git -C "$R/custom" rev-parse --short HEAD) chore(requests): step step1 of r"
  has "pushed: custom/ main"
  eq "one commit" "$((before + 1))" "$(custom_commits)"
  eq "its entry only" "$(printf 'M\trequests/index.json')" "$(custom_paths)"
  git -C "$R/custom" log -1 --format=%B | grep -qx -- '- status=doing'; check "the body names the change" $?
  git -C "$R/custom" log -1 --format=%B | grep -qx '\[#automatic-agent-commit\]'; check "agent trailer" $?
  eq "pushed" "$(git -C "$R/custom" rev-parse HEAD)" "$(git -C "$BASE/custom.$CURRENT.git" rev-parse main)"
  eq "the step on disk" '"doing"' "$(ixc show request:r --json | python3 -I -c 'import json, sys; print(json.dumps(json.load(sys.stdin)["item"]["steps"][0]["status"]))')"
  eq "the other session's change stays on disk" '"changed by another session"' "$(entry_field o summary)"
  ! git -C "$R/custom" show HEAD:requests/index.json | grep -q 'changed by another session'; check "and out of the commit" $?
  eq "only that change is left" " M requests/index.json" "$(git -C "$R/custom" status --porcelain)"
  AIWP_INDEX_NOW=2026-12-06T12:00:00Z run index set r --step step1 status=doing
  rc_is 0
  eq "the same record commits nothing" "$((before + 1))" "$(custom_commits)"
  # A record left unpushed (the remote unreachable) is a transition of the index: the next operation pushes it.
  mv "$BASE/custom.$CURRENT.git" "$BASE/custom.$CURRENT.away"
  AIWP_INDEX_NOW=2026-12-06T12:30:00Z run index set r --step step1 effort=high
  rc_is 0
  has "attention: the remote of custom/ could not be read"
  mv "$BASE/custom.$CURRENT.away" "$BASE/custom.$CURRENT.git"
  AIWP_INDEX_NOW=2026-12-06T13:00:00Z run index set r --step step1 status=done
  rc_is 0
  has "with a commit an earlier run left unpushed: $(git -C "$R/custom" rev-parse --short HEAD~1) chore(requests): step step1 of r"
  eq "both pushed" "$(git -C "$R/custom" rev-parse HEAD)" "$(git -C "$BASE/custom.$CURRENT.git" rev-parse main)"
  local now
  now="$(custom_commits)"
  run index set r --step step9 status=done
  rc_is 2
  has "has no step step9"
  eq "a refusal commits nothing" "$now" "$(custom_commits)"
  run index set r --step
  rc_is 2
}

test_index_is_the_script_on_custom() {
  fixture
  mkdir -p "$R/custom/requests/to-do"
  printf '# invoice export\n' >"$R/custom/requests/to-do/invoice-export.md"
  AIWP_INDEX_NOW=2026-12-06T10:00:00Z run index add request invoice-export summary="Export invoices" ready=true
  rc_is 0
  has "added: request:invoice-export to-do custom/requests/to-do/invoice-export.md"
  local direct args
  for args in "list" "next" "check" "show invoice-export"; do
    # shellcheck disable=SC2086  # the words of args are the arguments
    direct="$(cd "$R" && python3 -I -B scripts/index.py --root custom $args 2>&1)"
    # shellcheck disable=SC2086
    run index $args
    rc_is 0
    eq "index $args" "$direct" "$OUT"
  done
  has "status: to-do"
  run index show nope
  rc_is 2
  run index --root /tmp list
  rc_is 2
  has "--root given twice"
}

# new-request-status-script BR-5, BR-7, AC-3, AC-4, status-panel-layout BR-4, BR-5, status-panel BR-18, BR-20: index
# status gets the product's run, plan and close commands, the works of .work/clones/ that record a request, with their
# clones and the session of their request from the store of session names, and the language of the workspace's
# .claude/settings.local.json (none: English); a request in doing is never offered to run.
test_index_status_passes_the_names_and_the_works() {
  fixture
  cp "$SCRIPT_DIR/session-rename.py" "$R/scripts/"
  mkdir -p "$R/.history/session-names" "$BASE/config.$CURRENT/sessions"
  printf '{"applied": "rq-billing-sync", "kind": "rq", "words": "billing-sync", "request": "billing-sync.md", "time": 1}\n' \
    >"$R/.history/session-names/s1.json"
  mkdir -p "$R/custom/requests/to-do" "$R/custom/plans/planning"
  local name
  for name in invoice-export billing-sync ledger-csv; do
    printf '# %s\n' "$name" >"$R/custom/requests/to-do/$name.md"
    AIWP_INDEX_NOW=2026-12-06T10:00:00Z run index add request "$name" summary="The $name" ready=true
    rc_is 0
  done
  printf '# tax\n' >"$R/custom/plans/planning/tax-idea.md"
  AIWP_INDEX_NOW=2026-12-06T10:00:00Z run index add plan tax-idea summary="A tax idea"
  rc_is 0
  AIWP_INDEX_NOW=2026-12-06T10:00:00Z run index move billing-sync doing
  AIWP_INDEX_NOW=2026-12-06T10:00:00Z run index move ledger-csv doing
  mkdir -p "$(clone)/.git"
  printf 'custom/requests/doing/billing-sync.md\n' >"$R/.work/clones/$W/.request"
  rm -f "$R/.claude/settings.local.json"
  CLAUDE_CONFIG_DIR="$BASE/config.$CURRENT" AIWP_INDEX_NOW=2026-12-06T10:00:00Z run index status
  rc_is 0
  has "| 🔵 | 1 | — | billing-sync running: session rq-billing-sync, branch - | The billing-sync |"
  has "| 🔵 | 2 | — | ledger-csv running: no open work, branch - | The ledger-csv |"
  has "- $W (billing-sync): session rq-billing-sync is not running — resume: /request billing-sync, in a new session; end: bash scripts/aiwp-cmds.sh close $W --discard"
  has "- Request: \`/request invoice-export\`, in a new session"
  has "- Plan: \`/new-request tax-idea\` turns it into a request (or the architect)"
  hasnt "\`/request billing-sync\`"
  AIWP_INDEX_NOW=2026-12-06T10:00:00Z run index status --doing
  rc_is 0
  has "| 🔵 | billing-sync | custom/requests/doing/billing-sync.md | The billing-sync | $W; branch -; clones app; no steps"
  has "| 🔵 | ledger-csv | custom/requests/doing/ledger-csv.md | The ledger-csv | no open work; branch -; clones none;"
  hasnt "\`/request"
  mkdir -p "$R/.claude"
  printf '{\n  "language": "español"\n}\n' >"$R/.claude/settings.local.json"
  AIWP_INDEX_NOW=2026-12-06T10:00:00Z run index status
  rc_is 0
  has "**Siguiente a ejecutar**"
  has "- Request: \`/request invoice-export\`, en una sesión nueva"
  hasnt "Next to run"
  AIWP_INDEX_NOW=2026-12-06T10:00:00Z run index status --language=english
  rc_is 0
  has "**Next to run**"
  hasnt "Siguiente a ejecutar"
  run index status --doing --done
  rc_is 2
  has "one view at a time"
}

# A custom/ with a bare remote, the index script, and the items given added through it and committed (index-json
# part 2): "request <name> [field=value...]" or "plan <name> [field=value...]", one per argument string.
indexed_custom() {
  git init -q --bare -b main "$BASE/custom.$CURRENT.git"
  git -C "$R/custom" remote add origin "$BASE/custom.$CURRENT.git"
  git -C "$R/custom" push -q origin main
  local spec kind name folder
  for spec in "$@"; do
    read -r kind name _ <<<"$spec"
    folder="requests/to-do"
    [ "$kind" = request ] || folder="plans/planning"
    mkdir -p "$R/custom/$folder"
    printf '# %s\n' "$name" >"$R/custom/$folder/$name.md"
    # shellcheck disable=SC2086  # the words of spec are the arguments
    (cd "$R" && python3 -I -B scripts/index.py --root custom add $spec >/dev/null) || echo "FAIL fixture: add $spec"
  done
  git -C "$R/custom" add -A
  git -C "$R/custom" commit -q -m "add the items"
  git -C "$R/custom" push -q origin main
}

# /request --drop: the move alone in one commit, the reason, the substitute and the references in a second, pushed
# once, nothing asked (index-json part 2 BR-6, AC-5).
test_drop_moves_then_records_in_a_second_commit() {
  fixture
  export AIWP_INDEX_NOW=2026-12-06T10:00:00Z
  indexed_custom "request old summary=old" "request new summary=new" \
    'request x summary=x after=[{"name":"old","order":"required"}] notWith=["old"]'
  local before
  before="$(custom_commits)"
  run drop old --reason "absorbed by new" --by new </dev/null
  rc_is 0
  has "dropped: request:old to-do -> dropped custom/archive/dropped/old.md"
  has "chore(requests): drop old"
  has "chore(requests): record the drop of old"
  has "pushed: custom/ main"
  eq "two commits" "$((before + 2))" "$(custom_commits)"
  eq "the first commit is the move and the status" "$(printf 'M\tarchive/index.json\nM\trequests/index.json\nR100\trequests/to-do/old.md\tarchive/dropped/old.md')" \
    "$(git -C "$R/custom" show -M --format= --name-status HEAD~1 | sed 's/^A\tarchive\/index.json/M\tarchive\/index.json/' | LC_ALL=C sort)"
  eq "the first holds no reason" "" "$(git -C "$R/custom" show HEAD~1:archive/index.json | grep -E '"(reason|by)"')"
  eq "the second: the details, the references and the README" "$(printf 'A\tarchive/README.md\nM\tarchive/index.json\nM\trequests/index.json')" \
    "$(git -C "$R/custom" show --format= --name-status HEAD | LC_ALL=C sort)"
  eq "the second's body, a line each" "$(printf -- '- reason: absorbed by new\n- by: new, the references to it moved there\n- the README of the archive')" \
    "$(git -C "$R/custom" log -1 --format=%b HEAD | grep '^- ')"
  eq "the reason and the substitute" '"absorbed by new" new' "$(ixc show old --json | python3 -I -c 'import json, sys; i = json.load(sys.stdin)["item"]; print(json.dumps(i["reason"]), i["by"])')"
  eq "the references moved" '[{"name": "new", "order": "required"}] ["new"]' "$(ixc show x --json | python3 -I -c 'import json, sys; i = json.load(sys.stdin)["item"]; print(json.dumps(i["after"]), json.dumps(i["notWith"]))')"
  eq "pushed" "$(git -C "$R/custom" rev-parse HEAD)" "$(git -C "$BASE/custom.$CURRENT.git" rev-parse main)"
  eq "nothing left" "" "$(git -C "$R/custom" status --porcelain --untracked-files=all)"
  eq "check" "OK" "$(ixc check)"
  grep -q 'Nothing here is read unless the person asks' "$R/custom/archive/README.md"
  check "the archive README" $?
  # A plan with no reason: the move alone, one commit (the README is there already).
  mkdir -p "$R/custom/plans/planning"
  printf '# p\n' >"$R/custom/plans/planning/p.md"
  ixc add plan p summary=p >/dev/null
  git -C "$R/custom" add -A && git -C "$R/custom" commit -q -m "add p"
  before="$(custom_commits)"
  run drop plan:p
  rc_is 0
  eq "one commit" "$((before + 1))" "$(custom_commits)"
  eq "its title" "chore(plans): drop p" "$(custom_title)"
  unset AIWP_INDEX_NOW
}

# A drop is refused with the reason, nothing changed: a request whose clone is open, one in dev, a plan promoted,
# uncommitted changes in an index (index-json part 2 BR-6, AC-5).
test_drop_refuses_and_changes_nothing() {
  fixture
  export AIWP_INDEX_NOW=2026-12-06T10:00:00Z
  indexed_custom "request busy summary=busy ready=true" "request merged summary=merged" "plan p summary=p" \
    "request r summary=r"
  ixc move busy doing >/dev/null
  ixc move merged dev >/dev/null
  ixc move plan:p promoted --request r >/dev/null
  git -C "$R/custom" add -A && git -C "$R/custom" commit -q -m "moves"
  mkdir -p "$R/.work/clones/$W"
  printf 'custom/requests/doing/busy.md\n' >"$R/.work/clones/$W/.request"
  local state
  state="$(custom_state)"
  run drop busy --reason "not needed"
  rc_is 1
  has "refused: request:busy is in progress in .work/clones/$W (its clone is open)"
  has "close $W --discard"
  rm -rf "$R/.work/clones/$W"
  run drop busy
  rc_is 1
  has "refused: request:busy is in doing"
  run drop merged
  rc_is 1
  has "refused: request:merged is in dev"
  run drop plan:p
  rc_is 1
  has "refused: plan:p is promoted"
  run drop nope
  rc_is 2
  run drop
  rc_is 2
  eq "nothing changed" "$state" "$(custom_state)"
  printf ' ' >>"$R/custom/requests/index.json"
  run drop r
  rc_is 1
  has "changes not committed"
  eq "the file stays" "yes" "$([ -f "$R/custom/requests/to-do/r.md" ] && echo yes)"
  unset AIWP_INDEX_NOW
}

# /archive: a plan promoted 8 days ago is listed and archived in one commit; nothing old enough commits nothing
# (index-json part 2 BR-7, AC-6).
test_archive_lists_and_commits_once_or_not_at_all() {
  fixture
  export AIWP_INDEX_NOW=2026-11-28T10:00:00Z
  indexed_custom "plan old summary=old" "plan fresh summary=fresh" "request r summary=r"
  ixc move plan:old promoted --request r >/dev/null
  git -C "$R/custom" add -A && git -C "$R/custom" commit -q -m "promote old"
  export AIWP_INDEX_NOW=2026-12-05T10:00:00Z
  ixc move plan:fresh promoted --request r >/dev/null
  git -C "$R/custom" add -A && git -C "$R/custom" commit -q -m "promote fresh"
  git -C "$R/custom" push -q origin main
  export AIWP_INDEX_NOW=2026-12-06T10:00:00Z
  local before
  before="$(custom_commits)"
  run archive --plans
  rc_is 0
  has "archived: plan:old custom/archive/plans/old.md"
  hasnt "plan:fresh"
  has "chore(archive): archive 0 requests and 1 plans"
  has "pushed: custom/ main"
  eq "one commit" "$((before + 1))" "$(custom_commits)"
  eq "its paths" "$(printf 'A\tarchive/README.md\nA\tarchive/index.json\nM\tplans/index.json\nR100\tplans/promoted/old.md\tarchive/plans/old.md')" \
    "$(git -C "$R/custom" show -M --format= --name-status HEAD | LC_ALL=C sort)"
  eq "nothing left" "" "$(git -C "$R/custom" status --porcelain --untracked-files=all)"
  eq "check" "OK" "$(ixc check)"
  before="$(custom_commits)"
  run archive
  rc_is 0
  has "nothing to archive: nothing committed"
  eq "no commit" "$before" "$(custom_commits)"
  run archive --plans --requests
  rc_is 2
  eq "no commit either" "$before" "$(custom_commits)"
  unset AIWP_INDEX_NOW
}

# A drop or an archive whose push failed: the same operation run again moves nothing more and pushes its commits, each
# named as left by an earlier run (index-json part 1 BR-11, M-1 of the merge review); a commit with that title that is
# not that operation alone stays unpushed, named.
test_a_drop_or_archive_left_unpushed_is_pushed_by_the_rerun() {
  fixture
  export AIWP_INDEX_NOW=2026-11-28T10:00:00Z
  indexed_custom "request old summary=old" "request new summary=new" \
    'request x summary=x after=[{"name":"old","order":"required"}] notWith=["old"]' "plan p summary=p"
  ixc move plan:p promoted --request new >/dev/null
  git -C "$R/custom" add -A && git -C "$R/custom" commit -q -m "promote p"
  git -C "$R/custom" push -q origin main
  export AIWP_INDEX_NOW=2026-12-06T10:00:00Z
  local before drop record archived
  custom_refuse on
  run drop old --reason "absorbed by new" --by new
  rc_is 0
  has "attention: the push of custom/ failed"
  drop="$(git -C "$R/custom" rev-parse HEAD~1)"
  record="$(git -C "$R/custom" rev-parse HEAD)"
  custom_refuse off
  before="$(custom_commits)"
  run drop old --reason "absorbed by new" --by new
  rc_is 0
  has "already: request:old dropped"
  has "pushed: custom/ main"
  has "  with a commit an earlier run left unpushed: $(git -C "$R/custom" log -1 --format=%h "$drop") chore(requests): drop old"
  has "  with a commit an earlier run left unpushed: $(git -C "$R/custom" log -1 --format=%h "$record") chore(requests): record the drop of old"
  eq "the drop pushed" "$record" "$(custom_on_remote)"
  eq "no commit made again" "$before" "$(custom_commits)"
  # archive.
  custom_refuse on
  run archive --plans
  rc_is 0
  has "archived: plan:p custom/archive/plans/p.md"
  has "attention: the push of custom/ failed"
  archived="$(git -C "$R/custom" rev-parse HEAD)"
  custom_refuse off
  before="$(custom_commits)"
  run archive --plans
  rc_is 0
  has "nothing to archive: nothing committed"
  has "  with a commit an earlier run left unpushed: $(git -C "$R/custom" log -1 --format=%h "$archived") chore(archive): archive 0 requests and 1 plans"
  eq "the archive pushed" "$archived" "$(custom_on_remote)"
  eq "no commit made again" "$before" "$(custom_commits)"
  # A commit titled as the record of a drop that changes another field: not a transition, nothing pushed.
  ixc set x summary=changed >/dev/null
  git -C "$R/custom" add -A
  git -C "$R/custom" commit -q -m "chore(requests): record the drop of old"
  run drop old --reason "absorbed by new" --by new
  rc_is 0
  has "attention: custom/ has commits not pushed that are not transitions of its index"
  has "  not pushed: $(git -C "$R/custom" log -1 --format=%h) chore(requests): record the drop of old"
  eq "nothing pushed" "$archived" "$(custom_on_remote)"
  unset AIWP_INDEX_NOW
}

# difference: the entry's own help: its usage line, the commands of the work branch, and the commands it leaves to
# scripts/aiwp-cmds.sh named in one line.
test_usage() {
  fixture
  run --help
  rc_is 0
  has "Usage: python3 -I -B scripts/work-branch.py --root <folder> --profile <file> <command>"
  has "open <work> <repo>... [--branch <type>/<slug>] [--request <name>] [--resume]"
  has "run <work>/<clone> [--level 1|2|3|4|production] [--class <class>] -- <command>..."
  has "merged <work>/<clone> [--request <name>]"
  has "close <work> [--discard [--start-over]]"
  has "index <command> [args]"
  has "drop <name> [--reason <text>] [--by <name>]"
  has "archive [--plans|--requests] [--days <n>]"
  has "hook <name> <path> [git arguments]"
  has "Not here (scripts/aiwp-cmds.sh): up, down, deploy, rollback, playground, custom-main, gate, apply, developer,"
  hasnt "hotfix"
  run
  rc_is 2
  run nope
  rc_is 2
  run up "$W/app"
  rc_is 2
  has "not a command of work-branch.py"
  OUT="$(cd "$R" && python3 -I -B scripts/work-branch.py status 2>&1)"
  RC=$?
  rc_is 2
  has "--root <folder> and --profile <file> are required"
}

only=""
if [ "${1:-}" = "--only" ]; then
  [ $# -ge 2 ] || { echo "error: --only needs a test name" >&2; exit 2; }
  only="$2"
fi
tests="$(declare -F | awk '{print $3}' | grep '^test_')"
[ -z "$only" ] || tests="$only"
for t in $tests; do
  CURRENT="$t"
  "$t"
  COUNT=$((COUNT + 1))
done
if [ "$FAILED" -eq 0 ]; then echo "ok: $COUNT tests"; else echo "failed: $FAILED checks"; exit 1; fi
