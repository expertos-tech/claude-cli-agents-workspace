#!/usr/bin/env bash
# Tests of scripts/aiwp-cmds.sh in a throwaway workspace: a project with a bare remote, a custom/ repo with none, and
# stubs for the secret scan and for docker. The real workspace is never touched.
# Run: bash scripts/tests/aiwp-cmds/test-aiwp-cmds.sh [--only <test_name>]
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
SCRIPT="$SCRIPT_DIR/aiwp-cmds.sh"
BASE="$(cd "$(mktemp -d)" && pwd -P)"
trap 'real_cleanup; rm -rf "$BASE"' EXIT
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

# Fresh workspace: scripts/aiwp-cmds.sh, projects/app (developer and main, a bare remote, a git-ignored .env) and a
# custom/ repo with no remote.
fixture() {
  R="$BASE/ws.$CURRENT"
  rm -rf "$R" "$BASE/remote.$CURRENT.git"
  mkdir -p "$R/scripts/lib" "$R/projects" "$R/tmp"
  cp "$SCRIPT" "$R/scripts/aiwp-cmds.sh"
  cp "$(dirname "$SCRIPT")/lib/projects.sh" "$(dirname "$SCRIPT")/lib/flow-hooks.sh" "$(dirname "$SCRIPT")/lib/index-driver.sh" "$R/scripts/lib/"
  cp "$(dirname "$SCRIPT")/agent-copy.py" "$(dirname "$SCRIPT")/docker-network.py" "$R/scripts/"
  cp "$(dirname "$SCRIPT")/git-flow.py" "$(dirname "$SCRIPT")/git-flow.json" "$R/scripts/"
  cp "$(dirname "$SCRIPT")/index.py" "$(dirname "$SCRIPT")/index.schema.json" "$(dirname "$SCRIPT")/step-range.py" "$R/scripts/"
  # The network check reads the docker of PATH (the stub, or the real one) unless a test gives it the fake engine.
  unset AIWP_NET_DOCKER AIWP_NET_HOST_JSON FAKE_DOCKER_STATE FAKE_DOCKER_LOG UP_STATE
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

run() {
  OUT="$(cd "$R" && bash "$R/scripts/aiwp-cmds.sh" "$@" 2>&1)"
  RC=$?
}

clone() { echo "$R/.work/clones/$W/${1:-app}"; }
as_session() { # session id, aiwp-cmds.sh arguments...: runs it as that Claude Code session would, the output in OUT
  local id="$1"
  shift
  OUT="$(cd "$R" && CLAUDE_CODE_SESSION_ID="$id" bash "$R/scripts/aiwp-cmds.sh" "$@" 2>&1)"
  RC=$?
}
stop_as() { # session id: the Stop hook of that session, its output in OUT
  OUT="$(printf '{"stop_hook_active": false, "session_id": "%s"}' "$1" | bash "$R/scripts/aiwp-cmds.sh" _stop-check)"
}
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
  eq "base recorded" developer "$(git -C "$c" config aiwp.base)"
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
  commit_in "$c" a.txt one
  has "aiwp: pushed feat/sample-change"
  eq "remote has the commit" "$(git -C "$c" rev-parse HEAD)" "$(remote_sha feat/sample-change)"
  printf 'two\n' >>"$c/a.txt"
  OUT="$(git -C "$c" commit -q -am amended --amend 2>&1)"
  eq "an amend is pushed with lease" "$(git -C "$c" rev-parse HEAD)" "$(remote_sha feat/sample-change)"
  commit_in "$c" b.txt b
  commit_in "$c" c.txt c
  OUT="$(GIT_SEQUENCE_EDITOR=true git -C "$c" rebase -q -i "HEAD~2" --exec true 2>&1)"
  hasnt "HEAD is not on"
  eq "a rebase is pushed at the end" "$(git -C "$c" rev-parse HEAD)" "$(remote_sha feat/sample-change)"
  git -C "$c" commit -q --amend -m "rewritten again" --no-verify
  eq "--no-verify does not skip the push" "$(git -C "$c" rev-parse HEAD)" "$(remote_sha feat/sample-change)"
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
  has "a clone never pushes to developer"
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
  has "a secret in the commits above"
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
  OUT="$(echo '{"stop_hook_active": true, "session_id": "s-one"}' | bash "$R/scripts/aiwp-cmds.sh" _stop-check)"
  eq "second stop in a row passes" "" "$OUT"
  # Not JSON, or no session id: no session owns the clone, so nothing to block.
  OUT="$(echo 'not json' | bash "$R/scripts/aiwp-cmds.sh" _stop-check)"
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
  eq "open records the owner" "s-one" "$(git -C "$c1" config --get aiwp.session)"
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
  eq "a terminal keeps the owner" "s-three" "$(git -C "$c1" config --get aiwp.session)"
  # AC-2: a clone with no owner (opened before the owner was recorded, or by a terminal) warns, never blocks.
  git -C "$c1" config --unset aiwp.session
  stop_as s-three
  hasnt '"decision": "block"'
  has '"systemMessage"'
  has "no owning session: $W/app"
  run status "$W"
  has "owner=none"
  # A session id that could break a path or a command is not recorded.
  as_session 'x;rm' open "$W" app
  eq "an invalid id is not recorded" "" "$(git -C "$c1" config --get aiwp.session || true)"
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
  OUT="$(cd "$R" && bash scripts/aiwp-cmds.sh run "$R/projects/app" -- pwd 2>&1)"
  RC=$?
  rc_is 1
  has "is not a clone under .work/clones"
  run status
  has ".work/clones/$W/app  branch=feat/sample-change base=developer ahead=0 not-pushed=0 uncommitted=0"
}

test_open_custom_for_a_poc() {
  fixture
  run open "$W" custom --branch poc/sample
  rc_is 0
  has "has no remote"
  local c
  c="$(clone custom)"
  eq "base of a repo with no developer" main "$(git -C "$c" config aiwp.base)"
  hasnt "the git flow is not adopted"
  eq "a clone of custom/ gets the driver of the index" "python3 -I -B '$R/scripts/index.py' merge-driver %O %A %B %P" \
    "$(git -C "$c" config merge.aiwp-index.driver)"
  commit_in "$c" pocs.md poc
  eq "pushed to custom itself" "$(git -C "$c" rev-parse HEAD)" "$(git -C "$R/custom" rev-parse refs/heads/poc/sample)"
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

# The compose config of the app with the docker stub: a built web with a fixed image and container name, a database
# and a worker on the web's image, a fixed network and volume name. $1 = external: the volume is external.
stub_config() {
  local volume='{"name":"app-data"}' name="${2:-agent_1116-sample-change}"
  [ "${1:-}" != external ] || volume='{"name":"shared-data","external":true}'
  printf '{"name":"%s","services":{"web":{"build":{"context":"%s","dockerfile":"Dockerfile"},"image":"app-web","container_name":"app-web","ports":[{"target":80,"published":"8080","protocol":"tcp","host_ip":"127.0.0.1"}]},"db":{"image":"postgres:16","ports":[{"target":5432,"published":"5432","protocol":"tcp"}]},"worker":{"image":"app-web"}},"networks":{"default":{"name":"app-net"}},"volumes":{"data":%s}}\n' \
    "$name" "$(clone)" "$volume" >"$STUB/config.json"
}

dock() { # aiwp-cmds.sh with the docker stub first on PATH; output in OUT
  OUT="$(cd "$R" && PATH="$BASE/bin:$PATH" bash scripts/aiwp-cmds.sh "$@" 2>&1)"
  RC=$?
}

# The engine the network check sees (scripts/docker-network.py through AIWP_NET_DOCKER: the fake of its suite), apart
# from the stub that answers agent-copy.py and aiwp-cmds.sh: $1 the state file to write, $2 a network subnet, $3 its
# compose project (none: no network). The machine is on 192.168.0.0/24, router and DNS 192.168.0.1; the pools are safe.
net_engine() {
  mkdir -p "$BASE/net"
  printf '#!/usr/bin/env bash\nexec python3 -I %q "$@"\n' "$SCRIPT_DIR/tests/docker-network/fake-docker.py" >"$BASE/net/docker"
  chmod +x "$BASE/net/docker"
  printf '{"routes": [{"dst": "192.168.0.0/24", "dev": "wlp2s0"}], "addresses": [], "gateways": ["192.168.0.1"], "dns": ["192.168.0.1"]}\n' >"$BASE/net/host.json"
  python3 -I -c 'import json, sys
nets = []
if sys.argv[2]:
    nets.append({"Name": sys.argv[3] + "_default", "Id": "0123456789ab" + "0" * 52, "Driver": "bridge",
                 "IPAM": {"Config": [{"Subnet": sys.argv[2]}]}, "Labels": {"com.docker.compose.project": sys.argv[3]}})
json.dump({"answers": True, "info": {"ServerVersion": "28.4.0", "OperatingSystem": "Ubuntu",
           "DefaultAddressPools": [{"Base": "10.213.0.0/16", "Size": 24}]}, "networks": nets}, open(sys.argv[1], "w"))' \
    "$1" "${2:-}" "${3:-}"
  export AIWP_NET_DOCKER="$BASE/net/docker" AIWP_NET_HOST_JSON="$BASE/net/host.json"
}

# BR-6, AC-6: while the check fails, up, deploy and rollback create nothing and print box C (exit 3).
test_publications_are_blocked_by_a_network_conflict() {
  fixture
  docker_stub
  stub_config
  run open "$W" app
  printf 'services: {}\n' >"$(clone)/compose.yaml"
  export FAKE_DOCKER_STATE="$BASE/net.$CURRENT.json"
  net_engine "$FAKE_DOCKER_STATE" 192.168.0.0/20 billing
  : >"$DOCKER_LOG"
  dock up "$W/app"
  rc_is 3
  has "╭─ ⛔ DOCKER PUBLISHING BLOCKED ─"
  has "  2. Run without Docker"
  has "blocked: nothing published (the Docker network check fails)"
  ! grep -q 'compose\|network create' "$DOCKER_LOG"; check "up: nothing created" $?
  [ ! -e "$R/.work/clones/$W/agent-app.compose.yaml" ]; check "up: no override written" $?
  stub_config "" app
  dock deploy app
  rc_is 3
  has "  2. Run without Docker"
  ! grep -q 'compose\|docker tag' "$DOCKER_LOG"; check "deploy: nothing built or tagged" $?
  dock rollback app
  rc_is 3
  has "  2. Do not publish now"
  ! grep -q 'compose\|docker tag' "$DOCKER_LOG"; check "rollback: nothing moved" $?
  # The check passes: up goes on as before.
  net_engine "$FAKE_DOCKER_STATE"
  stub_config
  dock up "$W/app"
  rc_is 0
  has "published: agent_1116-sample-change"
  # The check cannot run (no module): refused, nothing published.
  rm "$R/scripts/docker-network.py"
  : >"$DOCKER_LOG"
  dock up "$W/app"
  rc_is 1
  has "the Docker network check could not run"
  ! grep -q 'compose' "$DOCKER_LOG"; check "no module: nothing created" $?
}

# The check after a publication: a network of the group that collides takes the group down at once (exit 3, box C).
test_a_publication_whose_network_collides_goes_down_at_once() {
  fixture
  docker_stub
  stub_config
  run open "$W" app
  printf 'services: {}\n' >"$(clone)/compose.yaml"
  local g=agent_1116-sample-change
  export FAKE_DOCKER_STATE="$BASE/net.$CURRENT.json" UP_STATE="$BASE/net-after.$CURRENT.json"
  net_engine "$FAKE_DOCKER_STATE"
  net_engine "$UP_STATE" 192.168.0.0/20 "$g"
  dock up "$W/app"
  rc_is 3
  has "blocked: a network of $g collides with a network of this machine: $g goes down now"
  has "╭─ ⛔ DOCKER PUBLISHING BLOCKED ─"
  has "${g}_default"
  grep -q "ps -aq --filter label=com.docker.compose.project=$g" "$DOCKER_LOG"; check "the group destroyed by its label" $?
  # deploy: the final stack goes down, its volumes kept, no published tag.
  stub_config "" app
  net_engine "$FAKE_DOCKER_STATE"
  net_engine "$UP_STATE" 192.168.0.0/20 app
  : >"$DOCKER_LOG"
  dock deploy app
  rc_is 3
  grep -qx 'docker compose -p app down' "$DOCKER_LOG"; check "deploy: compose down, never -v" $?
  ! grep -q 'published-' "$DOCKER_LOG"; check "deploy: no published tag" $?
  hasnt "deployed:"
  # Another project's network after the up is not this group's: the copy stays.
  net_engine "$FAKE_DOCKER_STATE"
  net_engine "$UP_STATE" 192.168.0.0/20 billing
  stub_config
  : >"$DOCKER_LOG"
  dock up "$W/app"
  rc_is 0
  ! grep -q 'rm -f\|network rm' "$DOCKER_LOG"; check "the copy stays" $?
}

test_up_publishes_the_copy_in_its_own_group() {
  fixture
  docker_stub
  stub_config
  run open "$W" app
  printf 'services: {}\n' >"$(clone)/compose.yaml"
  dock up "$W/app"
  rc_is 0
  local g=agent_1116-sample-change ov="$R/.work/clones/$W/agent-app.compose.yaml" web db
  has "group: $g"
  has "published: $g"
  web="$(printf '%s\n' "$OUT" | sed -n 's|^port: web 80/tcp -> \([0-9]*\) http://localhost:[0-9]* AGENT_PORT_WEB_80$|\1|p')"
  db="$(printf '%s\n' "$OUT" | sed -n 's|^port: db 5432/tcp -> \([0-9]*\) .*AGENT_PORT_DB_5432$|\1|p')"
  [ -n "$web" ] && [ "$web" -ge 61000 ] && [ "$web" -le 65535 ]; check "web port in 61000-65535: [$web]" $?
  [ -n "$db" ] && [ "$db" -ge 61000 ] && [ "$db" -le 65535 ] && [ "$db" != "$web" ]; check "db port in range, its own: [$db]" $?
  grep -q "^docker compose -p $g -f compose.yaml -f $ov up -d --build$" "$DOCKER_LOG"; check "up in the group with the override" $?
  grep -qx "cwd $(clone)" "$DOCKER_LOG"; check "from the clone" $?
  ! grep -q '^docker tag ' "$DOCKER_LOG"; check "no rollback tag for a copy" $?
  ! grep -q -- 'down\|volume rm\|rm -f' "$DOCKER_LOG"; check "nothing removed" $?
  grep -qx "name: \"$g\"" "$ov"; check "override names the group" $?
  [ "$(grep -c "image: \"$g-web\"" "$ov")" -eq 2 ]; check "web and its worker run the group's image" $?
  ! grep -q 'postgres' "$ov"; check "a pulled image stays" $?
  grep -q 'container_name: !reset null' "$ov"; check "fixed container name dropped" $?
  [ "$(grep -c '^    name: !reset null' "$ov")" -eq 2 ]; check "fixed network and volume names dropped" $?
  grep -q "published: \"$web\"" "$ov" && grep -q 'host_ip: "127.0.0.1"' "$ov"; check "web port moved, host ip kept" $?
  grep -q "AGENT_PORT_WEB_80: \"$web\"" "$ov"; check "port variable in the environment" $?
  eq "ports file" "AGENT_GROUP=$g AGENT_PORT_DB_5432=$db AGENT_PORT_WEB_80=$web" "$(sort "$R/.work/clones/$W/agent-app.ports.env" | tr '\n' ' ' | sed 's/ $//')"
  [ -z "$(git -C "$(clone)" status --porcelain -- . ':!compose.yaml')" ]; check "nothing written in the clone" $?
  # Again: the same group and the same ports while they are free.
  dock up "$W/app"
  rc_is 0
  has "port: web 80/tcp -> $web "
  # Closing the work: refused with work not merged, so no group is destroyed; --discard destroys it.
  run close "$W"
  rc_is 1
  hasnt "agent-app"
  hasnt "not a clone made by open"
}

test_a_second_clone_or_another_folder_gets_its_own_group() {
  fixture
  docker_stub
  stub_config
  run open "$W" app
  printf 'services: {}\n' >"$(clone)/compose.yaml"
  printf 'name: "agent_1116-sample-change"\n' >"$R/.work/clones/$W/agent-api.compose.yaml"
  # The base group of another work, 2026-11-16-sample-change-app, is never this clone's: the clone's name follows --.
  echo /elsewhere/sample-change-app >"$STUB/containers/agent_1116-sample-change-app"
  dock up "$W/app"
  rc_is 0
  has "group: agent_1116-sample-change--app"
  rm "$R/.work/clones/$W/agent-api.compose.yaml" "$R/.work/clones/$W/agent-app.compose.yaml"
  # The work's group runs from another folder: this clone takes its own name.
  echo /elsewhere/api >"$STUB/containers/agent_1116-sample-change"
  dock up "$W/app"
  rc_is 0
  has "group: agent_1116-sample-change--app"
  hasnt "group: agent_1116-sample-change"$'\n'
}

test_up_refuses_what_it_cannot_isolate_and_the_final_stack() {
  fixture
  docker_stub
  stub_config external
  run open "$W" app
  printf 'services: {}\n' >"$(clone)/compose.yaml"
  dock up "$W/app"
  rc_is 1
  has "volume data sets external"
  ! grep -q 'up -d' "$DOCKER_LOG"; check "nothing started" $?
  dock up app
  rc_is 1
  has "/docker-deploy"
  has "deploy app [developer|main]"
  stub_config
  local opt
  for opt in "-p other" -pother --project-name=other; do
    # shellcheck disable=SC2086  # "-p other" is two options on purpose
    dock up "$W/app" -- $opt
    rc_is 1
    has "drop -p/--project-name"
  done
  DOCKER_DOWN=1 dock up "$W/app"
  rc_is 1
  has "Docker: not reachable"
  rm "$(clone)/compose.yaml"
  dock up "$W/app"
  rc_is 1
  has "no compose file in"
}

# A service off the copy's safe list (privileged) only polices the person's compose: the copy starts and says so once.
test_up_starts_a_service_off_the_safe_list_with_a_warning() {
  fixture
  docker_stub
  run open "$W" app
  printf 'services: {}\n' >"$(clone)/compose.yaml"
  printf '{"name":"agent_1116-sample-change","services":{"web":{"image":"acme/web","privileged":true,"ports":[{"target":80,"protocol":"tcp"}]},"db":{"image":"postgres:16"}}}\n' >"$STUB/config.json"
  dock up "$W/app"
  rc_is 0
  has "WARNING: service web sets privileged, off the safe list of a copy — "
  has "so exec in web falls back to the permission mode"
  hasnt "service db sets"
  has "published: agent_1116-sample-change"
  grep -q 'up -d --build$' "$DOCKER_LOG"; check "the copy started" $?
  grep -q 'internal: true' "$R/.work/clones/$W/agent-app.compose.yaml"; check "its networks still internal" $?
  [ "$(grep -c '"com.aiwp.copy.safe": "false"' "$R/.work/clones/$W/agent-app.compose.yaml")" = 1 ]; check "web labeled unsafe" $?
  [ "$(grep -c '"com.aiwp.copy.safe": "true"' "$R/.work/clones/$W/agent-app.compose.yaml")" = 1 ]; check "db labeled safe" $?
}

test_down_stops_the_group_and_keeps_volumes() {
  fixture
  docker_stub
  stub_config
  run open "$W" app
  printf 'services: {}\n' >"$(clone)/compose.yaml"
  dock up "$W/app"
  dock down "$W/app"
  rc_is 0
  has "down: agent_1116-sample-change (volumes and images kept)"
  grep -qx 'docker compose -p agent_1116-sample-change down' "$DOCKER_LOG"; check "compose down of the group, no -v" $?
  dock down app
  rc_is 2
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

test_deploy_developer_tags_the_last_publication_first() {
  fixture
  docker_stub
  stub_config "" app
  dock deploy app
  rc_is 0
  local log first_up rollback published
  log="$(cat "$DOCKER_LOG")"
  rollback="$(grep -n 'tag sha256:aaa app-web:rollback-latest' "$DOCKER_LOG" | head -1 | cut -d: -f1)"
  first_up="$(grep -n 'compose -p app up -d --build' "$DOCKER_LOG" | head -1 | cut -d: -f1)"
  published="$(grep -n 'tag sha256:aaa app-web:published-' "$DOCKER_LOG" | head -1 | cut -d: -f1)"
  [ -n "$rollback" ] && [ -n "$first_up" ] && [ "$rollback" -lt "$first_up" ]; check "rollback tag before the build" $?
  [ -n "$published" ] && [ "$published" -gt "$first_up" ]; check "published tag after the build" $?
  case "$log" in *"image rm app-web:rollback-20260101-000001"*) check "keeps the newest 3" 0 ;; *) check "keeps the newest 3" 1 ;; esac
  case "$log" in *"rm app-web:rollback-20260104"*) check "newest tag removed" 1 ;; *) check "newest tag kept" 0 ;; esac
  case "$log" in *volume*|*"down"*) check "no volume touched" 1 ;; *) check "no volume touched" 0 ;; esac
  grep -qx "cwd $R/projects/app" "$DOCKER_LOG"; check "built from projects/app" $?
  has "deployed: app from projects/app developer at $(git -C "$R/projects/app" rev-parse --short developer)"
  # The stack is down: the checkpoint is the newest published tag.
  : >"$DOCKER_LOG"
  STACK_DOWN=1 dock deploy app developer
  rc_is 0
  has "rollback: app-web:rollback-latest (published-20260105-000001-abc1234)"
  grep -q 'tag app-web:published-20260105-000001-abc1234 app-web:rollback-latest' "$DOCKER_LOG"; check "checkpoint from the published tag" $?
}

test_deploy_main_builds_a_checkout_of_main_under_the_final_name() {
  fixture
  docker_stub
  stub_config "" app
  printf 'services: {}\n' >"$R/projects/app/compose.yaml"
  git -C "$R/projects/app" add compose.yaml
  git -C "$R/projects/app" commit -q -m stack
  git -C "$R/projects/app" branch -f main developer
  git -C "$R/projects/app" push -q origin main
  printf 'v2\n' >"$R/projects/app/app.txt"
  git -C "$R/projects/app" commit -q -am "developer only"
  dock deploy app main
  rc_is 0
  grep -q "^cwd $R/.work/deploy/app-main$" "$DOCKER_LOG"; check "built from the checkout of main" $?
  grep -q 'compose -p app -f compose.yaml up -d --build' "$DOCKER_LOG"; check "-p forced to the final name" $?
  has "deployed: app from projects/app main at $(git -C "$R/projects/app" rev-parse --short main)"
  has "copied: .env"
  [ ! -e "$R/.work/deploy/app-main" ]; check "checkout removed" $?
  eq "projects/app stays on developer" developer "$(git -C "$R/projects/app" symbolic-ref --short HEAD)"
}

# The review finding on deploy main: a bind of the checkout would run the final stack on the checkout's empty data,
# and the next deploy would delete it while bound.
test_deploy_main_binds_the_data_of_projects_and_never_deletes_a_bound_checkout() {
  fixture
  docker_stub
  local app="$R/projects/app" co="$R/.work/deploy/app-main"
  printf 'pgdata/\n' >>"$app/.gitignore"
  printf 'services: {}\n' >"$app/compose.yaml"
  printf 'services: {}\n' >"$app/compose.prod.yaml"
  # The repo's .env (git-ignored, copied into the checkout) names the compose files, as compose reads it.
  printf 'COMPOSE_FILE=compose.yaml:compose.prod.yaml\n' >>"$app/.env"
  printf 'server {}\n' >"$app/nginx.conf"
  git -C "$app" add -A
  git -C "$app" commit -q -m "stack"
  git -C "$app" branch -f main developer
  git -C "$app" push -q origin main developer
  mkdir -p "$app/pgdata"
  printf '{"name":"app","services":{"db":{"image":"postgres:16","volumes":[{"type":"bind","source":"./pgdata","target":"/var/lib/postgresql/data","bind":{"create_host_path":true}},{"type":"bind","source":"./nginx.conf","target":"/etc/nginx.conf","read_only":true},{"type":"bind","source":"/srv/acme","target":"/srv"}]}}}\n' >"$STUB/config.json"
  dock deploy app main
  rc_is 0
  grep -q "^docker compose -p app -f compose.yaml -f compose.prod.yaml -f $co.binds.compose.yaml up -d --build$" "$DOCKER_LOG"
  check "the compose files of the repo's .env, then the binds override" $?
  grep -q "\"source\": \"$app/pgdata\"" "$STUB/binds.yaml"; check "data from projects/app" $?
  grep -q "\"source\": \"$app/nginx.conf\"" "$STUB/binds.yaml"; check "the same tracked file from projects/app" $?
  grep -q '"create_host_path": true' "$STUB/binds.yaml" && grep -q '"read_only": true' "$STUB/binds.yaml"; check "bind options kept" $?
  ! grep -q '/srv/acme' "$STUB/binds.yaml"; check "a bind outside the checkout stays" $?
  [ ! -e "$co" ] && [ ! -e "$co.binds.compose.yaml" ]; check "checkout and override removed" $?
  # A tracked file of the bind that differs between main and projects/app: refused, nothing deployed.
  printf 'server { listen 81; }\n' >"$app/nginx.conf"
  : >"$DOCKER_LOG"
  dock deploy app main
  rc_is 1
  has "main differs from the repo checkout in nginx.conf"
  ! grep -q 'up -d' "$DOCKER_LOG"; check "nothing deployed" $?
  [ ! -e "$co" ]; check "refused checkout removed" $?
  git -C "$app" checkout -q -- nginx.conf
  # A checkout a container still binds is never deleted.
  mkdir -p "$co/pgdata"
  echo "$app" >"$STUB/containers/app"
  echo "$co/pgdata" >"$STUB/mounts/app"
  dock deploy app main
  rc_is 1
  has "refused: a container binds .work/deploy/app-main"
  [ -d "$co/pgdata" ]; check "bound checkout kept" $?
  ! grep -q 'up -d' "$DOCKER_LOG"; check "still nothing deployed" $?
}

test_deploy_refuses_a_moved_checkout_a_copy_and_a_clone() {
  fixture
  docker_stub
  stub_config "" app
  printf 'dirty\n' >>"$R/projects/app/app.txt"
  dock deploy app
  rc_is 1
  has "has changes in its checkout"
  git -C "$R/projects/app" checkout -q -- app.txt
  git -C "$R/projects/app" switch -q main
  dock deploy app developer
  rc_is 1
  has "is on main, not developer"
  git -C "$R/projects/app" switch -q developer
  stub_config "" agent_1116-x
  dock deploy app
  rc_is 1
  has "is a task's copy group, not a final stack"
  run open "$W" app
  dock deploy "$W/app"
  rc_is 1
  has "is a clone"
  ! grep -q 'up -d' "$DOCKER_LOG"; check "nothing deployed" $?
  dock deploy
  rc_is 2
}

test_rollback_points_the_final_stack_back_and_never_builds() {
  fixture
  docker_stub
  run open "$W" app
  dock rollback app
  rc_is 0
  has "rolled back: app-web <- app-web:rollback-latest"
  grep -q 'compose up -d --no-build' "$DOCKER_LOG"; check "up without build" $?
  ! grep -q 'build' <(grep -v -- '--no-build' "$DOCKER_LOG"); check "no build" $?
  NO_ROLLBACK=1 dock rollback app
  rc_is 1
  has "no rollback-latest tag"
  dock rollback "$W/app"
  rc_is 1
  has "its copy has no rollback tags"
}

# Real Docker, only names this test generates (aiwpt<random>, agent_<MMDD>-t<random>): the final stack of a project
# and a task's copy of the same compose file side by side, then the copy destroyed. Skipped when Docker is not
# reachable or the base image is not on this machine (a test never downloads one).
# The Docker network check before a test that creates a real Docker network (scripts/docker-network.py guard --point
# test), with the AIWP_NET_* and FAKE_DOCKER_* of the suite's start: the tests change them for their fakes. Blocked:
# box C printed, a SKIP line, and the suite fails, so a skipped real-network test never reads as a pass.
NET_ENV_AT_START="$(declare -px | grep -E '^declare -x (AIWP_NET_|FAKE_DOCKER_)' || true)"
real_network_guard() { # the test's name
  local rc=0
  (
    unset "${!AIWP_NET_@}" "${!FAKE_DOCKER_@}"
    eval "$NET_ENV_AT_START"
    python3 -I "$SCRIPT_DIR/docker-network.py" guard --point test
  ) || rc=$?
  [ "$rc" -ne 0 ] || return 0
  echo "SKIP $1: Docker network check fails (box C above)"
  FAILED=$((FAILED + 1))
  return 1
}
REAL_FINAL=""
REAL_GROUP=""
real_cleanup() {
  [ -n "$REAL_FINAL" ] || return 0
  (cd "$R/projects/app" 2>/dev/null && docker compose -p "$REAL_FINAL" down -v >/dev/null 2>&1)
  local name
  for name in "$REAL_FINAL-web" "$REAL_FINAL-db"; do
    docker image ls --format '{{.Repository}}:{{.Tag}}' "$name" | while IFS= read -r ref; do docker image rm "$ref" >/dev/null 2>&1; done
  done
  python3 -I "$SCRIPT_DIR/agent-copy.py" destroy "$REAL_GROUP" >/dev/null 2>&1
  REAL_FINAL=""
}

test_real_docker_copy_beside_the_final_stack() {
  local image="${AIWP_TEST_BASE_IMAGE:-alpine:3.20}" rnd port final_id final_image copy_port w2 g
  if ! docker version >/dev/null 2>&1 || ! docker image inspect "$image" >/dev/null 2>&1; then
    echo "SKIP $CURRENT: Docker not reachable or $image not on this machine"
    return 0
  fi
  real_network_guard "$CURRENT" || return 0
  fixture
  rnd="$(od -An -N4 -tx1 /dev/urandom | tr -d ' \n')"
  w2="$(date +%Y-%m-%d)-t$rnd"
  g="agent_$(date +%m%d)-t$rnd"
  REAL_FINAL="aiwpt$rnd"
  REAL_GROUP="$g"
  port="$(python3 -I -c 'import socket; s = socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])')"
  # A one-line HTTP answer from busybox nc: the base image has no web server.
  cat >"$R/projects/app/http.sh" <<'SH'
#!/bin/sh
printf 'HTTP/1.0 200 OK\r\nContent-Length: 3\r\n\r\nok\n'
SH
  printf 'FROM %s\nCOPY http.sh /http.sh\nRUN chmod 755 /http.sh\nCMD ["sh", "-c", "sleep 600"]\n' "$image" >"$R/projects/app/Dockerfile"
  cat >"$R/projects/app/compose.yaml" <<YAML
name: $REAL_FINAL
services:
  web:
    build: .
    image: $REAL_FINAL-web:latest
    container_name: $REAL_FINAL-web
    command: ["nc", "-lk", "-p", "80", "-e", "/http.sh"]
    ports: ["127.0.0.1:$port:80"]
    volumes: [data:/data]
    networks: [net]
  db:
    build: .
    image: $REAL_FINAL-db:latest
    networks:
      net:
        aliases: [database]
networks:
  net:
    name: $REAL_FINAL-net
volumes:
  data:
    name: $REAL_FINAL-data
YAML
  git -C "$R/projects/app" add -A
  git -C "$R/projects/app" commit -q -m stack
  git -C "$R/projects/app" push -q origin developer
  OUT="$(cd "$R" && bash scripts/aiwp-cmds.sh deploy app 2>&1)"
  RC=$?
  rc_is 0
  final_id="$(docker ps -q --filter "name=^$REAL_FINAL-web$")"
  final_image="$(docker image inspect -f '{{.Id}}' "$REAL_FINAL-web:latest")"
  [ -n "$final_id" ]; check "final stack running" $?
  run open "$w2" app
  OUT="$(cd "$R" && bash scripts/aiwp-cmds.sh up "$w2/app" 2>&1)"
  RC=$?
  rc_is 0
  has "group: $g"
  copy_port="$(printf '%s\n' "$OUT" | sed -n 's|^port: web 80/tcp -> \([0-9]*\) .*|\1|p')"
  [ -n "$copy_port" ] && [ "$copy_port" -ge 61000 ] && [ "$copy_port" -le 65535 ]; check "copy port in range [$copy_port]" $?
  eq "copy publishes its port" "127.0.0.1:$copy_port" "$(docker port "$(docker ps -q --filter "label=com.docker.compose.project=$g" --filter label=com.docker.compose.service=web)" 80/tcp)"
  eq "final container kept" "$final_id" "$(docker ps -q --filter "name=^$REAL_FINAL-web$")"
  eq "final port kept" "127.0.0.1:$port" "$(docker port "$final_id" 80/tcp)"
  eq "final image tag kept" "$final_image" "$(docker image inspect -f '{{.Id}}' "$REAL_FINAL-web:latest")"
  [ -n "$(docker volume ls -q --filter "label=com.docker.compose.project=$g")" ]; check "the copy has its own volume" $?
  # The copy reaches outside Docker only from web, through <group>_edge; db is on internal networks only.
  has "network: db internal"
  has "network: web edge"
  local db_id web_id net nets
  db_id="$(docker ps -q --filter "label=com.docker.compose.project=$g" --filter label=com.docker.compose.service=db)"
  web_id="$(docker ps -q --filter "label=com.docker.compose.project=$g" --filter label=com.docker.compose.service=web)"
  # No WARNING for either service: the override marks both safe, the label guard-bash reads before an exec.
  eq "db marked safe" "true" "$(docker inspect -f '{{index .Config.Labels "com.aiwp.copy.safe"}}' "$db_id")"
  eq "web marked safe" "true" "$(docker inspect -f '{{index .Config.Labels "com.aiwp.copy.safe"}}' "$web_id")"
  nets="$(docker inspect -f '{{range $k, $v := .NetworkSettings.Networks}}{{$k}} {{end}}' "$db_id")"
  [ -n "$nets" ]; check "db has networks" $?
  for net in $nets; do
    eq "db network $net internal" "true $g" "$(docker network inspect -f '{{.Internal}} {{index .Labels "com.docker.compose.project"}}' "$net")"
    eq "db network $net has no gateway to the host" "isolated isolated" \
      "$(docker network inspect -f '{{index .Options "com.docker.network.bridge.gateway_mode_ipv4"}} {{index .Options "com.docker.network.bridge.gateway_mode_ipv6"}}' "$net")"
  done
  eq "db has no route out of Docker" "" "$(docker exec "$db_id" ip route | grep '^default')"
  docker exec "$web_id" ip route | grep -q '^default'; check "web has its way out, through edge" $?
  # Nor any way to the host: a listener on every address of the host answers the host itself, never the db, whether
  # through the gateway of the db's own networks or the host's address on edge.
  local hostport listener addr
  hostport="$(python3 -I -c 'import socket; s = socket.socket(); s.bind(("0.0.0.0", 0)); print(s.getsockname()[1])')"
  timeout 120 python3 -I -c '
import socket, sys
s = socket.socket()
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
s.bind(("0.0.0.0", int(sys.argv[1])))
s.listen(5)
while True:
    c, _ = s.accept()
    c.sendall(b"hello\n")
    c.close()
' "$hostport" &
  listener=$!
  sleep 1
  eq "the host listener answers the host" hello "$(python3 -I -c 'import socket, sys; print(socket.create_connection(("127.0.0.1", int(sys.argv[1])), 5).recv(16).decode().strip())' "$hostport" 2>&1)"
  # shellcheck disable=SC2086  # $nets is the list of the db's networks
  for addr in $(docker network inspect -f '{{range .IPAM.Config}}{{.Gateway}} {{end}}' $nets "${g}_edge"); do
    eq "db cannot reach the host at $addr" "" "$(docker exec "$db_id" sh -c "nc -w 3 $addr $hostport </dev/null" 2>/dev/null)"
  done
  kill "$listener" 2>/dev/null
  wait "$listener" 2>/dev/null
  eq "edge keeps its gateway" "" "$(docker network inspect -f '{{index .Options "com.docker.network.bridge.gateway_mode_ipv4"}}' "${g}_edge")"
  eq "web on edge" "false $g" "$(docker network inspect -f '{{.Internal}} {{index .Labels "com.docker.compose.project"}}' "${g}_edge")"
  docker inspect -f '{{range $k, $v := .NetworkSettings.Networks}}{{$k}} {{end}}' "$web_id" | grep -q "${g}_edge"; check "web joined edge" $?
  eq "the published port answers" ok "$(python3 -I -c 'import sys, urllib.request; print(urllib.request.urlopen(sys.argv[1], timeout=10).read().decode().strip())' "http://127.0.0.1:$copy_port/" 2>&1)"
  eq "db reaches web by its name" ok "$(docker exec "$db_id" wget -q -T 5 -O- http://web/ 2>&1)"
  eq "web reaches db by its alias" 0 "$(docker exec "$web_id" sh -c 'ping -c 1 -W 3 database >/dev/null 2>&1; echo $?')"
  eq "final network unchanged" false "$(docker network inspect -f '{{.Internal}}' "$REAL_FINAL-net")"
  eq "final web on its network only" "$REAL_FINAL-net " "$(docker inspect -f '{{range $k, $v := .NetworkSettings.Networks}}{{$k}} {{end}}' "$final_id")"
  run status "$w2"
  has "copy: $g running 2/2 ports=web:80->$copy_port networks=db:internal,web:edge"
  # A second deploy of the final stack: rollback tags, no volume deleted.
  OUT="$(cd "$R" && bash scripts/aiwp-cmds.sh deploy app developer 2>&1)"
  RC=$?
  rc_is 0
  eq "rollback tag of the replaced image" "$final_image" "$(docker image inspect -f '{{.Id}}' "$REAL_FINAL-web:rollback-latest" 2>/dev/null)"
  docker volume inspect "$REAL_FINAL-data" >/dev/null 2>&1; check "final volume kept" $?
  # The copy goes with the work; the final stack stays.
  run close "$w2" --discard
  rc_is 0
  has "destroyed: $g"
  eq "copy containers gone" "" "$(docker ps -aq --filter "label=com.docker.compose.project=$g")"
  eq "copy volumes gone" "" "$(docker volume ls -q --filter "label=com.docker.compose.project=$g")"
  eq "copy networks gone" "" "$(docker network ls -q --filter "label=com.docker.compose.project=$g")"
  eq "copy images gone" "" "$(docker image ls -q --filter "label=com.docker.compose.project=$g")"
  eq "final container still there" "$final_id" "$(docker ps -q --filter "name=^$REAL_FINAL-web$")"
  local final="$REAL_FINAL"
  real_cleanup
  eq "final stack cleaned" "" "$(docker ps -aq --filter "label=com.docker.compose.project=$final")$(docker volume ls -q --filter "name=^$final")$(docker image ls -q "$final-web")"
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
  has "a secret in the commits above"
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
  has "a secret in the commits above"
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
  eq "source" "$R/projects/app/inner" "$(git -C "$(clone app--inner)" config aiwp.source)"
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
  eq "base recorded" main "$(git -C "$c" config aiwp.base)"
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
  custom_sync
}
# With a remote, what custom/ committed reaches it: the moves read developer of the remote (index-moves-in-branch).
custom_sync() {
  ! git -C "$R/custom" remote get-url origin >/dev/null 2>&1 || git -C "$R/custom" push -q origin HEAD
}
custom_remote() {
  git init -q --bare -b main "$BASE/custom.$CURRENT.git"
  git -C "$R/custom" remote add origin "$BASE/custom.$CURRENT.git"
  git -C "$R/custom" push -q origin main
}
custom_commits() { git -C "$R/custom" rev-list --count HEAD; }
# The remote of custom/: its commits on main, the title and paths of a commit there, a field of a request's entry in
# its index (index-moves-in-branch: the moves reach it from a clone of custom/, the checkout follows when it can).
remote_commits() { git -C "$BASE/custom.$CURRENT.git" rev-list --count main; }
remote_title() { git -C "$BASE/custom.$CURRENT.git" log -1 --format=%s "${1:-main}"; }
remote_paths() { git -C "$BASE/custom.$CURRENT.git" show -M --format= --name-status "${1:-main}" | LC_ALL=C sort; }
remote_field() {
  git -C "$BASE/custom.$CURRENT.git" show main:requests/index.json | python3 -I -c '
import json, sys
print(json.dumps(next(i for i in json.load(sys.stdin)["items"] if i["name"] == sys.argv[1]).get(sys.argv[2])))' "$1" "$2"
}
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
  # Made in a clone of custom/ and pushed from it; the checkout, clean and on main, fast-forwards to it.
  has "checkout: custom/ fast-forwarded to"
  [ ! -e "$R/.work/index-moves" ] || [ -z "$(ls -A "$R/.work/index-moves")" ]; check "the clone of the moves is removed" $?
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
  # Another entry changed and not committed in requests/index.json (another session's) blocks nothing
  # (index-moves-in-branch): only e's entry is committed, the other change stays in custom/, not committed.
  printf 'by hand\n' >>"$R/custom/requests/to-do/e.md"
  ixc add request e summary=e ready=true >/dev/null
  ixc set d priority=high >/dev/null
  run open 2026-11-18-third app --branch feat/third --request e
  rc_is 0
  has "chore(requests): add e"
  has "chore(requests): start e"
  eq "e started" '"doing"' "$(entry_field e status)"
  eq "the other session's change stays on disk" '"high"' "$(entry_field d priority)"
  ! git -C "$R/custom" show HEAD:requests/index.json | grep -q '"priority": "high"'; check "and out of the commits" $?
  eq "only that change is left" " M requests/index.json
?? notes.md" "$(git -C "$R/custom" status --porcelain --untracked-files=all)"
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
  has "Start Docker and run it again; nothing was created"
  hasnt "by path in custom/"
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
  # A required predecessor still pending: the person's decision, refused without it, naming why; an idea not ready:
  # refused.
  todo_request first
  todo_request second 'after=[{"name":"first","order":"required"}]'
  run open "$W" app --request second
  rc_is 1
  has "request:second starts only with the person's decision: required first is to-do; /request asks it"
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
  custom_sync
  run open "$W" app --request first
  rc_is 1
  has "request:first is in dev: it was merged and does not run again"
  # Another work records the request in doing/; a work that records another request.
  run open "$W" app --request c
  rc_is 0
  run open 2026-11-17-other app --branch feat/other --request c
  rc_is 1
  has "is in progress in .work/clones/$W: resume it there, or start over"
  [ ! -e "$R/.work/clones/2026-11-17-other" ]; check "no other work created" $?
  todo_request d
  run open "$W" app --request d
  rc_is 1
  has ".work/clones/$W records another request (custom/requests/doing/c.md)"
  eq "d did not move" '"to-do"' "$(entry_field d status)"
}

# order-is-a-question AC-4: a request held only by the person's decision (a required after in doing) opens nothing
# without --start-anyway; with it the clone opens and the start commit names what was accepted, its shape checked; an
# idea stays refused with the option; the option without --request is a usage error.
test_open_request_start_anyway() {
  fixture
  custom_remote
  todo_request b
  ixc move b doing >/dev/null
  git -C "$R/custom" add -A
  git -C "$R/custom" commit -q -m "start b"
  custom_sync
  todo_request a 'after=[{"name":"b","order":"required"}]'
  todo_request idea ready=false 'after=[{"name":"b","order":"required"}]'
  local before
  before="$(custom_state)"
  run open "$W" app --start-anyway
  rc_is 2
  has "--start-anyway goes only with --request"
  run open "$W" app --request a
  rc_is 1
  has "request:a starts only with the person's decision: required b is doing; /request asks it"
  [ ! -e "$R/.work/clones/$W" ]; check "nothing cloned" $?
  eq "custom/ unchanged" "$before" "$(custom_state)"
  run open "$W" app --request idea --start-anyway
  rc_is 1
  has "ready is not true"
  [ ! -e "$R/.work/clones/$W" ]; check "still nothing cloned" $?
  eq "custom/ still unchanged" "$before" "$(custom_state)"
  run open "$W" app --request a --start-anyway
  rc_is 0
  has "shape: ok"
  has "chore(requests): start a"
  [ -d "$R/.work/clones/$W/app" ]; check "the clone opened" $?
  eq "the entry is doing" '"doing"' "$(entry_field a status)"
  git -C "$R/custom" log -1 --format=%B | grep -qx -- "- started by the person's decision, out of: required b is doing"
  check "the start commit names the decision" $?
  ixc shape HEAD request:a --to doing >/dev/null
  check "the start commit is the move alone" $?
  ixc history a | grep -q "to-do -> doing  accepted: required b is doing"
  check "history keeps the decision" $?
  # In doing it resumes: the option changes nothing.
  run open "$W" app --request a --start-anyway
  rc_is 0
  has "(already open)"
  # An eligible request started with the option: a plain start, no decision named.
  todo_request plain
  run open "$W-plain" app --request plain --start-anyway
  rc_is 0
  has "chore(requests): start plain"
  ! git -C "$R/custom" log -1 --format=%B | grep -q "started by the person's decision"
  check "an eligible start names no decision" $?
  ! ixc history plain | grep -q "accepted:"
  check "an eligible start records no accepted" $?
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
    has "the commit of the move of request:r to doing was refused (above): nothing committed or pushed, custom/ is as it was"
    hasnt "pushed: custom/"
    eq "$how: custom/ as it was" "$state" "$(custom_state)"
    eq "$how: nothing pushed" "$remote" "$(git -C "$BASE/custom.$CURRENT.git" rev-parse main)"
  done
  has "FAIL shape: request:o: its entry changed, and it is not an item of this operation"
  FAKE_INDEX_ON=move FAKE_INDEX=field run open 2026-11-22-again app --branch feat/again --request r
  has "FAIL shape: request:r: field priority changed"
  # The file's content changed: not a pure rename; made in the clone of custom/, nothing of it reaches custom/.
  FAKE_INDEX_ON=move FAKE_INDEX=content run open 2026-11-23-content app --branch feat/content --request r
  rc_is 1
  has "is not a pure rename: its content changed"
  eq "content: custom/ as it was" "$state" "$(custom_state)"
  eq "content: nothing pushed" "$remote" "$(git -C "$BASE/custom.$CURRENT.git" rev-parse main)"
}

test_close_discard_puts_the_request_back_in_to_do() {
  fixture
  todo_request r
  run open "$W" app --request r
  local c before
  c="$(clone)"
  commit_in "$c" a.txt half-done
  # A file of the same name committed in to-do/ on developer: refused, nothing deleted.
  printf '# another r\n' >"$R/custom/requests/to-do/r.md"
  git -C "$R/custom" add requests/to-do/r.md && git -C "$R/custom" commit -q -m "another r"
  run close "$W" --discard
  rc_is 1
  has "custom/requests/to-do/r.md exists on developer of custom/"
  [ -d "$c" ]; check "folder kept" $?
  git -C "$R/custom" rm -q requests/to-do/r.md && git -C "$R/custom" commit -q -m "no other r"
  # A change not committed in custom/ (another session's) blocks nothing (index-moves-in-branch AC-7): it stays.
  printf 'not committed\n' >>"$R/custom/README.md"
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
  eq "custom/ keeps the other change only" " M README.md" "$(git -C "$R/custom" status --porcelain)"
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
  has "nothing committed or pushed, custom/ is as it was"
  has "the folder is kept and the request stays in doing/"
  [ -d "$R/.work/clones/$W" ]; check "the folder kept" $?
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
  has "deleted on the remote: feat/sample-change (app)"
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
  has "resumed: feat/sample-change from the remote"
  hasnt "attention: request:r started in"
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
  # multi-step-requests BR-9: resumed under another work's name, the copy of the request's work is not found there.
  rm -rf "${R:?}/.work/clones/$W"
  run open 2026-11-18-again app --branch feat/sample-change --request r --resume
  rc_is 0
  has "attention: request:r started in .work/clones/$W: its Docker copy keeps its group and ports only under that name (open $W <repo>... --request r --resume)"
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
  has "checkout: custom/ fast-forwarded to"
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
  custom_sync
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

# index-moves-in-branch AC-3, BR-4: the start of a request with the checkout of custom/ behind its remote and changed
# by another session: the start commit is made in a clone of custom/ on developer of the remote and pushed from it;
# the checkout, which fast-forwards only when it has nothing uncommitted, keeps HEAD and files as they were, said by an
# attention: line: a change in a file the remote changed too, and an untracked file the remote never touched alone.
# The failing case: the remote unreachable, refused before anything is created.
test_a_start_with_a_lagging_changed_checkout_moves_on_the_remote() {
  fixture
  custom_remote
  todo_request r
  todo_request s
  todo_request t
  local other="$BASE/custom-other.$CURRENT" state
  git clone -q "$BASE/custom.$CURRENT.git" "$other"
  printf 'from another session\n' >>"$other/README.md"
  git -C "$other" commit -q -m "docs: from another session" -- README.md
  git -C "$other" push -q origin main
  printf 'changed here\n' >>"$R/custom/README.md"
  printf 'a note\n' >"$R/custom/notes.md"
  state="$(custom_state)"
  run open "$W" app --request r
  rc_is 0
  has "chore(requests): start r"
  has "pushed: custom/ main"
  has "attention: the checkout of custom/ could not fast-forward to the pushed commit (changes not committed in README.md, notes.md): it stays as it was"
  eq "the start on the remote" "chore(requests): start r" "$(remote_title)"
  eq "over the other session's commit" "docs: from another session" "$(remote_title main~1)"
  eq "doing on the remote" '"doing"' "$(remote_field r status)"
  eq "the checkout as it was, HEAD and files" "$state" "$(custom_state)"
  eq "no clone of the moves left" "" "$(ls -A "$R/.work/index-moves" 2>/dev/null)"
  eq "the work records it" "custom/requests/doing/r.md" "$(cat "$R/.work/clones/$W/.request")"
  # AC-3: only an untracked file the remote never touched: git could fast-forward over it, the checkout does not.
  git -C "$R/custom" checkout -q -- README.md
  state="$(custom_state)"
  run open 2026-11-18-third app --branch feat/third --request t
  rc_is 0
  has "chore(requests): start t"
  has "attention: the checkout of custom/ could not fast-forward to the pushed commit (changes not committed in notes.md): it stays as it was"
  hasnt "checkout: custom/ fast-forwarded"
  eq "the checkout as it was again, HEAD and files" "$state" "$(custom_state)"
  # Failing case: the remote unreachable.
  mv "$BASE/custom.$CURRENT.git" "$BASE/custom.$CURRENT.away"
  run open 2026-11-18-second app --branch feat/second --request s
  rc_is 1
  has "could not be fetched"
  [ ! -e "$R/.work/clones/2026-11-18-second" ]; check "nothing cloned" $?
  eq "the checkout as it was, offline" "$state" "$(custom_state)"
  mv "$BASE/custom.$CURRENT.away" "$BASE/custom.$CURRENT.git"
}

# index-moves-in-branch AC-5: merged of a request another work already took to dev on developer of custom/ (a merged
# commit there naming another work) says so and commits nothing, exit 0; the contrast: one naming this work goes on.
test_merged_says_a_request_the_other_work_delivered() {
  fixture
  custom_remote
  todo_request r
  run open "$W" app --request r
  rc_is 0
  local c before
  c="$(clone)"
  commit_in "$c" a.txt "done"
  gate_passed app
  git -C "$R/custom" pull -q --ff-only origin main
  ixc move r dev >/dev/null
  git -C "$R/custom" add -A -- requests
  git -C "$R/custom" commit -q -m "chore(requests): merged r into developer" -m "- app at 000000000000, the commit phase 1 judged
- work: .work/clones/2026-11-20-other"
  custom_sync
  before="$(remote_commits)"
  run merged "$W/app"
  rc_is 0
  has "request:r was delivered by the other work (dev on developer of custom/): nothing committed"
  eq "no commit" "$before" "$(remote_commits)"
  # Contrast: a merged commit of r naming this work: merged goes on (its repo's sha recorded).
  git -C "$R/custom" commit -q --allow-empty -m "chore(requests): merged r into developer" -m "- work: .work/clones/$W"
  custom_sync
  before="$(remote_commits)"
  run merged "$W/app"
  rc_is 0
  hasnt "delivered by the other work"
  eq "one commit, its sha" "$((before + 1))" "$(remote_commits)"
  eq "the repos" "[{\"name\": \"app\", \"sha\": \"$(git -C "$c" rev-parse HEAD)\"}]" "$(remote_field r repos)"
}

# index-moves-in-branch BR-3, AC-6: open --request <name> --new <draft> adds the request born in this work, from a draft
# of .work/requests/ (ready, its title as summary), in doing: one commit adds its file in doing/ with its entry in
# doing, never through to-do/, pushed; refused before any clone: a name already in the index, a draft outside
# .work/requests/, one with no title, one holding a secret.
test_open_new_request_is_born_in_doing() {
  fixture
  custom_remote
  todo_request o
  mkdir -p "$R/.work/requests"
  printf '# The export of billing-api\n\n## Requested\n\nby the person\n' >"$R/.work/requests/export.md"
  local before state
  before="$(remote_commits)"
  state="$(custom_state)"
  run open "$W" app --request export --new .work/requests/export.md
  rc_is 0
  has "chore(requests): add export"
  hasnt "chore(requests): start export"
  has "pushed: custom/ main"
  eq "one commit" "$((before + 1))" "$(remote_commits)"
  eq "the add, in doing/" "$(printf 'A\trequests/doing/export.md\nM\trequests/index.json')" "$(remote_paths)"
  eq "its title" "chore(requests): add export" "$(remote_title)"
  eq "never in to-do/" "" "$(git -C "$BASE/custom.$CURRENT.git" log --format=%h main -- requests/to-do/export.md)"
  git -C "$BASE/custom.$CURRENT.git" log -1 --format=%B main | grep -qx -- "- in progress: .work/clones/$W, branch feat/sample-change, repos app"
  check "its body names the work" $?
  eq "doing" '"doing"' "$(remote_field export status)"
  eq "its history: created, started" '["to-do", "doing"]' \
    "$(remote_field export history | python3 -I -c 'import json, sys; print(json.dumps([e["to"] for e in json.load(sys.stdin)]))')"
  eq "its title as summary" '"The export of billing-api"' "$(remote_field export summary)"
  eq "ready" true "$(remote_field export ready)"
  eq "the content" "$(cat "$R/.work/requests/export.md")" "$(git -C "$BASE/custom.$CURRENT.git" show main:requests/doing/export.md)"
  eq "the work records it" "custom/requests/doing/export.md" "$(cat "$R/.work/clones/$W/.request")"
  [ -f "$R/.work/requests/export.md" ]; check "the draft stays" $?
  eq "the checkout followed" "$(git -C "$BASE/custom.$CURRENT.git" rev-parse main)" "$(git -C "$R/custom" rev-parse HEAD)"
  # Refusals, before any clone.
  state="$(custom_state)"
  before="$(remote_commits)"
  run open 2026-11-18-again app --branch feat/again --request o --new .work/requests/export.md
  rc_is 1
  has "request:o is in the index of custom/ already"
  printf '# Outside\n' >"$R/tmp/outside.md"
  run open 2026-11-18-again app --branch feat/again --request outside --new tmp/outside.md
  rc_is 1
  has "the draft is a file under .work/requests/"
  printf 'no title\n' >"$R/.work/requests/untitled.md"
  run open 2026-11-18-again app --branch feat/again --request untitled --new .work/requests/untitled.md
  rc_is 1
  has 'has no "# <title>" line'
  # An invented token in the shape gitleaks' github-pat rule finds, built at run time so no file holds it.
  printf '# S\ntoken: %s%s\n' "ghp_" "0123456789abcdefghijABCDEFGHIJabcdef" >"$R/.work/requests/leaky.md"
  run open 2026-11-18-again app --branch feat/again --request leaky --new .work/requests/leaky.md
  rc_is 1
  has "holds a secret"
  hasnt "ghp_0123"
  run open 2026-11-18-again app --branch feat/again --new .work/requests/export.md
  rc_is 2
  [ ! -e "$R/.work/clones/2026-11-18-again" ]; check "nothing cloned" $?
  eq "no commit" "$before" "$(remote_commits)"
  eq "custom/ unchanged" "$state" "$(custom_state)"
}

# A pre-receive hook of the remote of the project app that, once, starts request $1 in another clone of custom/ and
# pushes it: another session's start landing between this open's fetch of custom/ and its push.
race_hook() { # request
  local other="$BASE/other.$CURRENT/custom" hook="$BASE/remote.$CURRENT.git/hooks/pre-receive"
  [ -d "$other" ] || git clone -q "$BASE/custom.$CURRENT.git" "$other"
  git -C "$other" pull -q --ff-only origin main
  cat >"$hook" <<HOOK
#!/usr/bin/env bash
cat >/dev/null
[ ! -e "$BASE/raced-$1.$CURRENT" ] || exit 0
: >"$BASE/raced-$1.$CURRENT"
unset GIT_DIR GIT_QUARANTINE_PATH GIT_OBJECT_DIRECTORY GIT_ALTERNATE_OBJECT_DIRECTORIES GIT_PUSH_OPTION_COUNT
(cd "$BASE/other.$CURRENT" && python3 -I -B "$R/scripts/index.py" --root custom move "$1" doing >/dev/null) || exit 0
git -C "$other" add -A && git -C "$other" commit -q -m "chore(requests): start $1" && git -C "$other" push -q origin main
exit 0
HOOK
  chmod +x "$hook"
}

# index-moves-in-branch BR-5: another session's start of the same request pushed between this open's fetch of custom/
# and its push: the push refused as no fast-forward, the check before the merge finds the entry moved meanwhile:
# refused, nothing pushed, the remote holds one start; the clones stay open and record no request. The contrast:
# another request started meanwhile still merges, both starts pushed.
test_a_start_raced_by_another_session_is_refused() {
  fixture
  custom_remote
  todo_request r
  todo_request s
  todo_request t
  race_hook r
  run open "$W" app --request r
  rc_is 1
  has "refused: request:r was moved meanwhile by another session: doing"
  has "nothing was pushed to custom/"
  eq "one start on the remote" 1 "$(git -C "$BASE/custom.$CURRENT.git" log --format=%s main | grep -cx 'chore(requests): start r')"
  ! git -C "$BASE/custom.$CURRENT.git" log --format=%B main | grep -q "^- in progress: .work/clones/$W"
  check "the start is the other session's" $?
  [ -d "$R/.work/clones/$W/app" ] && [ ! -e "$R/.work/clones/$W/.request" ]; check "the clones stay open, no request recorded" $?
  eq "no clone of the moves left" "" "$(ls -A "$R/.work/index-moves" 2>/dev/null)"
  # Another request started meanwhile: merged with the index driver, both pushed.
  race_hook t
  run open 2026-11-18-second app --branch feat/second --request s
  rc_is 0
  has "merged: main got other moves meanwhile; the index merge resolved them"
  has "pushed: custom/ main"
  eq "s doing" '"doing"' "$(remote_field s status)"
  eq "t doing" '"doing"' "$(remote_field t status)"
}

# index-moves-in-branch: after a start whose checkout cannot fast-forward (an untracked note), the checkout's own copy
# of the request written by hand goes: its untracked file, byte-identical to what was pushed, removed, and
# requests/index.json, whose one difference from HEAD was its entry, put back as HEAD holds it; the open resumes with
# no error. The failing case: an index with another entry changed too stays, named in the attention: line.
test_a_start_removes_the_checkouts_copy_of_what_it_pushed() {
  fixture
  custom_remote
  todo_request o
  printf '# u\n\nby hand\n' >"$R/custom/requests/to-do/u.md"
  ixc add request u summary=u ready=true >/dev/null
  printf 'a note\n' >"$R/custom/notes.md"
  local head
  head="$(git -C "$R/custom" rev-parse HEAD)"
  run open "$W" app --request u
  rc_is 0
  has "chore(requests): add u"
  has "chore(requests): start u"
  has "attention: the checkout of custom/ could not fast-forward to the pushed commit (changes not committed in notes.md)"
  [ ! -e "$R/custom/requests/to-do/u.md" ]; check "the untracked copy removed" $?
  eq "only the note is left" "?? notes.md" "$(git -C "$R/custom" status --porcelain --untracked-files=all)"
  eq "HEAD as it was" "$head" "$(git -C "$R/custom" rev-parse HEAD)"
  run open "$W" app --request u
  rc_is 0
  has "(already open)"
  hasnt "shape"
  # Another entry changed in the index too: it is not only the copy of what was pushed: it stays, named.
  rm -f "$R/custom/notes.md"
  git -C "$R/custom" pull -q --ff-only origin main
  printf '# v\n\nby hand\n' >"$R/custom/requests/to-do/v.md"
  ixc add request v summary=v ready=true >/dev/null
  ixc set o priority=high >/dev/null
  run open 2026-11-18-second app --branch feat/second --request v
  rc_is 0
  has "attention: the checkout of custom/ could not fast-forward to the pushed commit (changes not committed in requests/index.json)"
  [ ! -e "$R/custom/requests/to-do/v.md" ]; check "the untracked copy removed again" $?
  eq "the other change stays" '"high"' "$(entry_field o priority)"
}

# index-moves-in-branch: a merged commit of the request in the format before the "- work:" line (none of its merged
# commits has one): merged records this repository's sha as before, never "delivered by the other work".
test_merged_after_an_old_format_merged_commit_records_its_sha() {
  fixture
  custom_remote
  todo_request r
  run open "$W" app --request r
  rc_is 0
  local c before
  c="$(clone)"
  commit_in "$c" a.txt "done"
  gate_passed app
  git -C "$R/custom" pull -q --ff-only origin main
  ixc move r dev >/dev/null
  git -C "$R/custom" add -A -- requests
  git -C "$R/custom" commit -q -m "chore(requests): merged r into developer" -m "- app at 000000000000, the commit phase 1 judged"
  custom_sync
  before="$(remote_commits)"
  run merged "$W/app"
  rc_is 0
  hasnt "delivered by the other work"
  eq "one commit" "$((before + 1))" "$(remote_commits)"
  eq "the repos" "[{\"name\": \"app\", \"sha\": \"$(git -C "$c" rev-parse HEAD)\"}]" "$(remote_field r repos)"
}

# index-moves-in-branch BR-4: the moves of open --request and of merged are made in a clone of custom/ and pushed from
# it at once; a push the remote refuses leaves nothing (custom/ and its remote as they were; open's clones stay open),
# and the same command run again moves it, once. A commit of custom/ not pushed (another session's) stays there: it
# never leaves with a move, and the checkout, ahead of its remote, does not fast-forward.
test_a_refused_push_of_custom_leaves_nothing_and_the_rerun_moves_it() {
  fixture
  custom_remote
  todo_request r
  local state remote before c
  state="$(custom_state)"
  remote="$(custom_on_remote)"
  custom_refuse on
  run open "$W" app --request r
  rc_is 1
  has "refused by the test"
  has "nothing was pushed to custom/ (above): the moves of this run are undone, custom/ is as it was"
  eq "custom/ as it was" "$state" "$(custom_state)"
  eq "the remote as it was" "$remote" "$(custom_on_remote)"
  [ -d "$R/.work/clones/$W/app" ] && [ ! -e "$R/.work/clones/$W/.request" ]; check "the clones stay open, no request recorded" $?
  custom_refuse off
  run open "$W" app --request r
  rc_is 0
  has "(already open)"
  has "pushed: custom/ main"
  eq "the start on the remote" "chore(requests): start r" "$(remote_title)"
  before="$(remote_commits)"
  run open "$W" app --request r
  rc_is 0
  hasnt "pushed: custom/"
  eq "no second start commit" "$before" "$(remote_commits)"
  # merged.
  c="$(clone)"
  commit_in "$c" a.txt "done"
  gate_passed app
  custom_refuse on
  run merged "$W/app"
  rc_is 1
  has "nothing was pushed to custom/"
  eq "still doing on the remote" '"doing"' "$(remote_field r status)"
  custom_refuse off
  # Another commit not pushed in custom/: it stays there, never pushed with the move.
  printf 'a note\n' >"$R/custom/notes.md"
  git -C "$R/custom" add notes.md
  git -C "$R/custom" commit -q -m "docs: a note"
  run merged "$W/app"
  rc_is 0
  has "pushed: custom/ main"
  has "attention: the checkout of custom/ holds commits its remote lacks: it stays as it was"
  eq "dev on the remote" '"dev"' "$(remote_field r status)"
  ! git -C "$BASE/custom.$CURRENT.git" log --format=%s main | grep -q "docs: a note"; check "the note never pushed" $?
  eq "the note stays in custom/" "docs: a note" "$(custom_title)"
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
  has "nothing committed or pushed, custom/ is as it was"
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
# product-urgent-fixes BR-3 and index-moves-in-branch BR-4: index set --step, a step record of /request, is committed
# at once in a clone of custom/ (its entry only, checked by index shape --step) and pushed from it; another session's
# change not committed in requests/index.json of custom/ stays on disk, out of the commit, and custom/ as it was (it
# cannot fast-forward over that change); the same record again commits nothing; a refusal commits nothing; with the
# remote unreachable, nothing is made.
test_a_step_record_is_committed_at_once() {
  fixture
  cp "$SCRIPT_DIR/index.py" "$SCRIPT_DIR/index.schema.json" "$R/scripts/"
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
  local before state
  before="$(remote_commits)"
  state="$(custom_state)"
  export CLAUDECODE=1
  AIWP_INDEX_NOW=2026-12-06T11:00:00Z run index set r --step step1 status=doing effort=xhigh
  unset CLAUDECODE
  rc_is 0
  has "set: request:r step1 status, step1 effort"
  has "shape: ok"
  has "committed in custom/: $(git -C "$BASE/custom.$CURRENT.git" rev-parse --short main) chore(requests): step step1 of r"
  has "pushed: custom/ main"
  has "attention: the checkout of custom/ could not fast-forward to the pushed commit (changes not committed in requests/index.json)"
  eq "one commit" "$((before + 1))" "$(remote_commits)"
  eq "its entry only" "$(printf 'M\trequests/index.json')" "$(remote_paths)"
  git -C "$BASE/custom.$CURRENT.git" log -1 --format=%B main | grep -qx -- '- status=doing'; check "the body names the change" $?
  git -C "$BASE/custom.$CURRENT.git" log -1 --format=%B main | grep -qx '\[#automatic-agent-commit\]'; check "agent trailer" $?
  eq "the step on the remote" '[{"id": "step1", "profile": ["developer"], "model": "m", "effort": "xhigh", "status": "doing"}]' "$(remote_field r steps)"
  eq "custom/ as it was" "$state" "$(custom_state)"
  eq "the other session's change stays on disk" '"changed by another session"' "$(entry_field o summary)"
  ! git -C "$BASE/custom.$CURRENT.git" show main:requests/index.json | grep -q 'changed by another session'; check "and out of the commit" $?
  AIWP_INDEX_NOW=2026-12-06T12:00:00Z run index set r --step step1 status=doing
  rc_is 0
  eq "the same record commits nothing" "$((before + 1))" "$(remote_commits)"
  # The remote unreachable: no clone of custom/, nothing made.
  mv "$BASE/custom.$CURRENT.git" "$BASE/custom.$CURRENT.away"
  AIWP_INDEX_NOW=2026-12-06T12:30:00Z run index set r --step step1 effort=high
  rc_is 1
  has "could not be fetched"
  eq "custom/ as it was, offline" "$state" "$(custom_state)"
  mv "$BASE/custom.$CURRENT.away" "$BASE/custom.$CURRENT.git"
  # The other session's change gone: the checkout fast-forwards again.
  git -C "$R/custom" checkout -q -- requests/index.json
  AIWP_INDEX_NOW=2026-12-06T13:00:00Z run index set r --step step1 effort=high
  rc_is 0
  has "checkout: custom/ fast-forwarded to"
  eq "custom/ at the remote" "$(git -C "$BASE/custom.$CURRENT.git" rev-parse main)" "$(git -C "$R/custom" rev-parse HEAD)"
  local now
  now="$(remote_commits)"
  run index set r --step step9 status=done
  rc_is 2
  has "has no step step9"
  eq "a refusal commits nothing" "$now" "$(remote_commits)"
  run index set r --step
  rc_is 2
}

# multi-step-requests: a request with several steps, in custom/ with a remote. Its file has the headings of two steps.
multi_request() { # name, status (to-do, doing or dev), steps JSON
  local name="$1" status="$2" steps="$3"
  mkdir -p "$R/custom/requests/to-do"
  printf '# %s\n\n## 11. Steps and effort\n\n### step1: a\n\n### step2: b\n' "$name" >"$R/custom/requests/to-do/$name.md"
  ixc add request "$name" summary="the $name request" ready=true "steps=$steps" >/dev/null || echo "FAIL fixture: add $name"
  [ "$status" = to-do ] || ixc move "$name" "$status" >/dev/null || echo "FAIL fixture: move $name $status"
  git -C "$R/custom" add -A -- requests
  git -C "$R/custom" commit -q -m "add $name" -- requests
  git -C "$R/custom" push -q origin main
}
# Whether a commit of custom/ (default HEAD) is a transition commit of the index (lib/index-driver.sh
# index_transition_check: its title read, its shape checked by index.py shape).
transition_ok() {
  (
    # shellcheck source=scripts/lib/index-driver.sh
    . "$R/scripts/lib/index-driver.sh"
    index_transition_check "$R/custom" "$R/scripts/index.py" "$R/custom" "$(git -C "$R/custom" rev-parse "${1:-HEAD}")"
  )
}
two_steps() { # status of step1, status of step2
  printf '[{"id": "step1", "profile": ["developer"], "model": "m", "effort": "high", "status": "%s"}, {"id": "step2", "profile": ["developer"], "model": "m", "effort": "low", "status": "%s"}]' "$1" "$2"
}

# BR-10, AC-12: index move <name> doing --repair --reason, a request of dev with a step not done back to doing in one
# commit of custom/ checked by index shape --repair, pushed; refused with nothing committed: no reason, every step done.
test_a_repair_is_committed_at_once() {
  fixture
  custom_remote
  multi_request r dev "$(two_steps 'done' pending)"
  multi_request all dev "$(two_steps 'done' 'done')"
  local before
  # index-moves-in-branch AC-7: another session's change not committed in the checkout blocks nothing below.
  printf 'changed here\n' >>"$R/custom/README.md"
  before="$(custom_commits)"
  run index repairs
  rc_is 0
  has "request:r  dev  custom/requests/dev/r.md  pending: step2"
  has 'repair: bash scripts/aiwp-cmds.sh index move r doing --repair --reason "<why>"'
  hasnt "request:all"
  run index move r doing --repair
  rc_is 2
  has "--repair needs --reason"
  run index move all doing --repair --reason "by mistake"
  rc_is 1
  has "every step is done"
  eq "a refusal commits nothing" "$before" "$(custom_commits)"
  eq "custom/ keeps the other change" " M README.md" "$(git -C "$R/custom" status --porcelain)"
  local head
  head="$(git -C "$R/custom" rev-parse HEAD)"
  AIWP_INDEX_NOW=2026-12-06T11:00:00Z run index move r doing --repair --reason "merged after step1"
  rc_is 0
  has "shape: ok"
  has "committed in custom/: $(git -C "$BASE/custom.$CURRENT.git" rev-parse --short main) chore(requests): repair r"
  has "pushed: custom/ main"
  has "attention: the checkout of custom/ could not fast-forward to the pushed commit (changes not committed in README.md)"
  eq "the checkout gets no commit" "$head" "$(git -C "$R/custom" rev-parse HEAD)"
  eq "the repair on the remote" "chore(requests): repair r" "$(remote_title)"
  eq "custom/ keeps the other change after" " M README.md" "$(git -C "$R/custom" status --porcelain)"
  # The other change gone, the checkout takes the pushed commit.
  git -C "$R/custom" checkout -q -- README.md
  git -C "$R/custom" pull -q --ff-only origin main
  eq "one commit" "$((before + 1))" "$(custom_commits)"
  eq "the rename and its entry only" "$(printf 'M\trequests/index.json\nR100\trequests/dev/r.md\trequests/doing/r.md')" "$(custom_paths)"
  git -C "$R/custom" log -1 --format=%B | grep -qx -- '- reason: merged after step1'; check "the body names the reason" $?
  eq "the entry is doing" '"doing"' "$(entry_field r status)"
  ixc history r | grep -q 'dev -> doing  (reason: merged after step1)'; check "the reason in its history" $?
  eq "pushed" "$(git -C "$R/custom" rev-parse HEAD)" "$(git -C "$BASE/custom.$CURRENT.git" rev-parse main)"
  transition_ok; check "a repair is a transition of the index" $?
  run index repairs
  has "repairs: none"
}

# BR-8, AC-10: index set <name> steps= on a request in doing commits the entry and its file, whose headings were
# edited first, checked by index shape --steps; a step done that changes is refused, nothing committed, the index put
# back as it was.
test_a_steps_change_is_committed_at_once() {
  fixture
  custom_remote
  multi_request r doing "$(two_steps 'done' pending)"
  local before steps
  before="$(custom_commits)"
  printf '\n### step3: c\n' >>"$R/custom/requests/doing/r.md"
  steps="$(two_steps 'done' pending | sed 's/}]$/}, {"id": "step3", "profile": ["developer"], "model": "m", "effort": "low", "status": "pending"}]/')"
  AIWP_INDEX_NOW=2026-12-06T11:00:00Z run index set r "steps=$steps"
  rc_is 0
  has "set: request:r steps"
  has "shape: ok"
  has "committed in custom/: $(git -C "$R/custom" rev-parse --short HEAD) chore(requests): steps of r"
  eq "one commit" "$((before + 1))" "$(custom_commits)"
  eq "its entry and its file" "$(printf 'M\trequests/doing/r.md\nM\trequests/index.json')" "$(custom_paths)"
  grep -q "^validate --only secrets --path custom --files " "$VALIDATE_LOG"; check "the file was scanned" $?
  ixc history r | grep -q 'steps  step1,step2 -> step1,step2,step3'; check "one steps entry" $?
  eq "custom/ clean" "" "$(git -C "$R/custom" status --porcelain)"
  transition_ok; check "a steps change is a transition of the index" $?
  run index set r "steps=$(two_steps pending pending)"
  rc_is 1
  has "changes the status of step1 (from done to pending)"
  # A step done only through set --step, with its sha and its summary: never through steps= (BR-5).
  run index set r "steps=$(two_steps 'done' 'done' | sed 's/}]$/}, {"id": "step3", "profile": ["developer"], "model": "m", "effort": "low", "status": "pending"}]/')"
  rc_is 1
  has "changes the status of step2 (from pending to done)"
  eq "a refusal commits nothing" "$((before + 1))" "$(custom_commits)"
  eq "custom/ clean after the refusal" "" "$(git -C "$R/custom" status --porcelain)"
  # A commit titled as a steps change that holds another change is not a transition.
  printf 'x\n' >>"$R/custom/README.md"
  git -C "$R/custom" commit -q -m "chore(requests): steps of r" -- README.md
  ! transition_ok; check "a title alone is no transition" $?
}

# BR-8, AC-10: a request with step1 done on a work that was discarded, opened again on a new work branch from the
# base: step1 is pending again, in one commit of custom/ checked by index shape --reset.
test_open_resets_the_steps_a_new_branch_lacks() {
  fixture
  custom_remote
  multi_request r to-do "$(two_steps pending pending)"
  run open "$W" app --request r
  rc_is 0
  hasnt "steps of r reset"
  local c sha base
  c="$(clone)"
  base="$(git -C "$c" rev-parse HEAD)"
  commit_in "$c" a.txt step-one
  sha="$(git -C "$c" rev-parse HEAD)"
  run index set r --step step1 status=doing "base=[{\"name\": \"app\", \"sha\": \"$base\"}]"
  rc_is 0
  printf '\n## Stopped — step1 — 2026-12-06\n\nstep1 done.\n' >>"$R/custom/requests/doing/r.md"
  git -C "$R/custom" commit -q -m "summary of step1" -- requests/doing/r.md
  custom_sync
  run index set r --step step1 status=done "sha=[{\"name\": \"app\", \"sha\": \"$sha\"}]"
  rc_is 0
  has "chore(requests): step step1 of r"
  run close "$W" --discard
  rc_is 0
  has "request: custom/requests/to-do/r.md (pending again)"
  local before
  before="$(custom_commits)"
  run open 2026-11-17-other-change app --request r
  rc_is 0
  has "reset: request:r step1 done -> pending: app ${sha:0:12} not in the work branch"
  has "chore(requests): steps of r reset"
  eq "the start and the reset" "$((before + 2))" "$(custom_commits)"
  eq "reset title" "chore(requests): steps of r reset" "$(custom_title)"
  eq "its entry only" "$(printf 'M\trequests/index.json')" "$(custom_paths)"
  eq "step1 pending again" '"pending"' "$(ixc show request:r --json | python3 -I -c 'import json, sys; print(json.dumps(json.load(sys.stdin)["item"]["steps"][0]["status"]))')"
  eq "custom/ clean" "" "$(git -C "$R/custom" status --porcelain)"
  eq "pushed" "$(git -C "$R/custom" rev-parse HEAD)" "$(git -C "$BASE/custom.$CURRENT.git" rev-parse main)"
  transition_ok; check "a reset is a transition of the index" $?
  run open 2026-11-17-other-change app --request r
  rc_is 0
  hasnt "reset: request:r"
  eq "opened again: nothing more" "$((before + 2))" "$(custom_commits)"
}

# A commit on developer of projects/app, pushed to its remote: developer moves while the work runs.
developer_moves() { # file, content
  printf '%s\n' "$2" >"$R/projects/app/$1"
  git -C "$R/projects/app" add -- "$1"
  git -C "$R/projects/app" commit -q -m "developer: $1" -- "$1"
  git -C "$R/projects/app" push -q origin developer
}
# The summary of a step in the request's file of doing/, committed in custom/.
stopped_section() { # request, step id
  printf '\n## Stopped — %s — 2026-12-13\n\n%s built.\n' "$2" "$2" >>"$R/custom/requests/doing/$1.md"
  git -C "$R/custom" commit -q -m "summary of $2" -- "requests/doing/$1.md"
  custom_sync
}
step_field() { # request, step index, field: that field of the step, as JSON
  ixc show "request:$1" --json | python3 -I -c 'import json, sys; print(json.dumps(json.load(sys.stdin)["item"]["steps"][int(sys.argv[1])].get(sys.argv[2])))' "$2" "$3"
}

# multi-step-requests BR-2, BR-3, AC-3, AC-5: step start brings developer in only when it has something new (a merge
# commit, pushed), records HEAD as the step's base; step done records the reviewed commit; step range covers what the
# branch gained since the sha of the step done last, the merge of developer left out.
test_a_step_starts_from_the_current_developer_and_ends_on_its_reviewed_commit() {
  fixture
  custom_remote
  multi_request r to-do "$(two_steps pending pending)"
  run open "$W" app --request r
  rc_is 0
  local c head one merge before
  c="$(clone)"
  head="$(git -C "$c" rev-parse HEAD)"
  before="$(custom_commits)"
  run step start "$W"
  rc_is 0
  has "up to date: app: developer has nothing new"
  has "chore(requests): step step1 of r"
  eq "no merge commit" "$head" "$(git -C "$c" rev-parse HEAD)"
  eq "step1 doing" '"doing"' "$(step_field r 0 status)"
  eq "its base" "[{\"name\": \"app\", \"sha\": \"$head\"}]" "$(step_field r 0 base)"
  eq "one step record" "$((before + 1))" "$(custom_commits)"
  run step start "$W"
  rc_is 0
  has "already: request:r step1 started"
  eq "nothing more" "$((before + 1))" "$(custom_commits)"
  commit_in "$c" a.txt step-one
  one="$(git -C "$c" rev-parse HEAD)"
  run step "done" "$W"
  rc_is 1
  has "Stopped"
  eq "step1 still doing" '"doing"' "$(step_field r 0 status)"
  stopped_section r step1
  run step "done" "$W"
  rc_is 0
  has "chore(requests): step step1 of r"
  eq "step1 done" '"done"' "$(step_field r 0 status)"
  eq "its sha" "[{\"name\": \"app\", \"sha\": \"$one\"}]" "$(step_field r 0 sha)"
  developer_moves other.txt elsewhere
  run step start "$W"
  rc_is 0
  has "merged: app: origin/developer into feat/sample-change"
  merge="$(git -C "$c" rev-parse HEAD)"
  eq "a merge commit" "2" "$(git -C "$c" rev-list --parents -n 1 HEAD | wc -w | tr -d ' ' | awk '{print $1 - 1}')"
  eq "pushed" "$merge" "$(remote_sha feat/sample-change)"
  eq "step2 doing from it" "[{\"name\": \"app\", \"sha\": \"$merge\"}]" "$(step_field r 1 base)"
  eq "base..HEAD holds nothing of developer" "" "$(git -C "$c" log --format=%s "$merge..HEAD")"
  commit_in "$c" b.txt step-two
  run step range "$W/app"
  rc_is 0
  has "from: ${one:0:12} (the sha of step1)"
  has "skip: ${merge:0:12} Merge origin/developer into feat/sample-change (a merge with nothing of its own)"
  has "review: $(git -C "$c" rev-parse --short=12 HEAD) change b.txt"
  hasnt "developer: other.txt"
  has "summary: 1 to review, 0 resolutions, 1 skipped"
  run step range "$W/app" --json
  rc_is 0
  has '"why": "the sha of step1"'
}

# multi-step-requests BR-3, AC-4: a conflict with developer stops step start before any record (exit 3), the merge left
# in the clone; resolved and committed, step start records the base, and step range names the resolution to review.
test_a_step_start_stops_at_a_conflict_and_its_resolution_is_reviewed() {
  fixture
  custom_remote
  multi_request r to-do "$(two_steps 'done' pending)"
  run open "$W" app --request r
  rc_is 0
  local c before
  c="$(clone)"
  commit_in "$c" app.txt work
  developer_moves app.txt developer
  before="$(custom_commits)"
  run step start "$W" --request r
  rc_is 3
  has "conflict: app: app.txt"
  has "then run step start again"
  eq "nothing recorded" "$before" "$(custom_commits)"
  eq "step2 pending" '"pending"' "$(step_field r 1 status)"
  run step start "$W"
  rc_is 1
  has "app has changes not committed"
  printf 'both\n' >"$c/app.txt"
  git -C "$c" add -- app.txt
  git -C "$c" commit -q --no-edit
  run step start "$W"
  rc_is 0
  has "up to date: app: developer has nothing new"
  eq "the base is the resolution" "[{\"name\": \"app\", \"sha\": \"$(git -C "$c" rev-parse HEAD)\"}]" "$(step_field r 1 base)"
  run step range "$W/app"
  rc_is 0
  has "(origin/developer...HEAD (no step done holds a sha: the whole work branch))"
  has "resolution: $(git -C "$c" rev-parse --short=12 HEAD) Merge origin/developer into feat/sample-change"
  has "review: "
}

# multi-step-requests BR-1, AC-2 and AC-8: merged refuses a request with more than one step and a step not done, before
# it reads the record of phase 1, naming the next step, with nothing committed (also with --request); once the last step
# is done, it moves the request to dev as before.
test_merged_refuses_a_request_with_steps_left() {
  fixture
  custom_remote
  multi_request r to-do "$(two_steps pending pending)"
  run open "$W" app --request r
  rc_is 0
  local c before
  c="$(clone)"
  run step start "$W"
  rc_is 0
  commit_in "$c" a.txt step-one
  stopped_section r step1
  run step "done" "$W"
  rc_is 0
  before="$(custom_commits)"
  run merged "$W/app"
  rc_is 1
  has "refused: request:r: step2 pending (low); next: step2 (low): the work enters its base and the request dev only after its last step; /request r runs step2 next; nothing changed"
  hasnt "phase 1 of the gate"
  gate_passed app
  run merged "$W/app"
  rc_is 1
  has "/request r runs step2 next"
  run merged "$W/app" --request r
  rc_is 1
  has "/request r runs step2 next"
  eq "nothing committed" "$before" "$(custom_commits)"
  eq "still doing" '"doing"' "$(entry_field r status)"
  eq "custom/ clean" "" "$(git -C "$R/custom" status --porcelain)"
  run step start "$W"
  rc_is 0
  commit_in "$c" b.txt step-two
  stopped_section r step2
  run step "done" "$W"
  rc_is 0
  gate_passed app
  execution doing/r.md "- AC-1 proven: the test of a.txt and b.txt"
  run merged "$W/app"
  rc_is 0
  has "chore(requests): merged r into developer"
  eq "status dev" '"dev"' "$(entry_field r status)"
}

# multi-step-requests AC-9: one step or none has no step start or done; done needs a step doing with its base; --at
# names a commit of the work branch.
test_the_step_commands_refuse_what_is_not_a_step() {
  fixture
  custom_remote
  multi_request r to-do "$(two_steps pending pending)"
  run open "$W" app --request r
  rc_is 0
  run step "done" "$W"
  rc_is 1
  has "step1 is pending with no base: bash scripts/aiwp-cmds.sh step start $W first"
  run step start "$W"
  rc_is 0
  local c
  c="$(clone)"
  printf 'dirty\n' >"$c/app.txt"
  run step "done" "$W"
  rc_is 1
  has "app has changes not committed"
  git -C "$c" checkout -q -- app.txt
  run step "done" "$W" --at app=0000000
  rc_is 1
  has "--at: app has no commit"
  run step "done" "$W" --at billing=HEAD
  rc_is 2
  has "--at: no clone of .work/clones/$W is billing"
  # --at: a commit of another branch is refused; an earlier commit of the work branch (the one the review approved,
  # before a fix of the warnings board) is recorded as the step's sha.
  local approved lost
  developer_moves other.txt elsewhere
  git -C "$c" fetch -q origin developer
  lost="$(git -C "$c" rev-parse origin/developer)"
  commit_in "$c" a.txt approved
  approved="$(git -C "$c" rev-parse HEAD)"
  commit_in "$c" b.txt board-fix
  stopped_section r step1
  run step "done" "$W" --at "app=$lost"
  rc_is 1
  has "--at: app $lost is not in the work branch"
  run step "done" "$W" --at "app=$approved"
  rc_is 0
  eq "the approved commit is the sha" "[{\"name\": \"app\", \"sha\": \"$approved\"}]" "$(step_field r 0 sha)"
  run step bogus
  rc_is 2
  run step range "$W"
  rc_is 2
  run step start 2026-11-30-nothing
  rc_is 1
  has "not found: .work/clones/2026-11-30-nothing"
  local one="2026-11-17-one-step"
  # The checkout followed the moves by fast-forwards: its to-do/, emptied by the start of r, is gone.
  mkdir -p "$R/custom/requests/to-do"
  printf '# s\n\n## 11. Steps and effort\n\n### step1: a\n' >"$R/custom/requests/to-do/s.md"
  ixc add request s summary="the s request" ready=true \
    'steps=[{"id": "step1", "profile": ["developer"], "model": "m", "effort": "high", "status": "pending"}]' >/dev/null
  git -C "$R/custom" add -A -- requests
  git -C "$R/custom" commit -q -m "add s" -- requests
  custom_sync
  run open "$one" app --request s
  rc_is 0
  run step start "$one"
  rc_is 1
  has "request:s has one step or none: it runs as one wave"
  run step "done" "$one"
  rc_is 1
  has "has one step or none: its end is bash scripts/aiwp-cmds.sh index set s --step <id> status=done"
}

test_index_is_the_script_on_custom() {
  fixture
  cp "$SCRIPT_DIR/index.py" "$SCRIPT_DIR/index.schema.json" "$R/scripts/"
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
  cp "$SCRIPT_DIR/index.py" "$SCRIPT_DIR/index.schema.json" "$SCRIPT_DIR/session-rename.py" "$R/scripts/"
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
  cp "$SCRIPT_DIR/index.py" "$SCRIPT_DIR/index.schema.json" "$R/scripts/"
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
  custom_sync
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
  custom_sync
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
  custom_sync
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
  # index-moves-in-branch AC-7: a change not committed in an index of custom/ (another session's) blocks nothing: the
  # drop is made in a clone of custom/ and pushed from it; custom/ keeps that change, HEAD and files as they were.
  printf ' ' >>"$R/custom/requests/index.json"
  state="$(custom_state)"
  run drop r
  rc_is 0
  has "chore(requests): drop r"
  has "pushed: custom/ main"
  has "attention: the checkout of custom/ could not fast-forward to the pushed commit"
  eq "dropped on the remote" "chore(requests): drop r" "$(remote_title main~1)"
  eq "custom/ as it was" "$state" "$(custom_state)"
  eq "the file stays in custom/" "yes" "$([ -f "$R/custom/requests/to-do/r.md" ] && echo yes)"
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
  custom_sync
  export AIWP_INDEX_NOW=2026-12-05T10:00:00Z
  ixc move plan:fresh promoted --request r >/dev/null
  git -C "$R/custom" add -A && git -C "$R/custom" commit -q -m "promote fresh"
  custom_sync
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

# index-moves-in-branch BR-4, AC-7: a drop or an archive whose push the remote refuses leaves nothing (custom/ and its
# remote as they were); the same operation run again makes it, once; a commit of custom/ not pushed never leaves with
# it.
test_a_refused_drop_or_archive_leaves_nothing_and_the_rerun_makes_it() {
  fixture
  export AIWP_INDEX_NOW=2026-11-28T10:00:00Z
  indexed_custom "request old summary=old" "request new summary=new" \
    'request x summary=x after=[{"name":"old","order":"required"}] notWith=["old"]' "plan p summary=p"
  ixc move plan:p promoted --request new >/dev/null
  git -C "$R/custom" add -A && git -C "$R/custom" commit -q -m "promote p"
  custom_sync
  export AIWP_INDEX_NOW=2026-12-06T10:00:00Z
  local state remote before
  state="$(custom_state)"
  remote="$(custom_on_remote)"
  custom_refuse on
  run drop old --reason "absorbed by new" --by new
  rc_is 1
  has "nothing was pushed to custom/"
  eq "custom/ as it was" "$state" "$(custom_state)"
  eq "the remote as it was" "$remote" "$(custom_on_remote)"
  custom_refuse off
  before="$(remote_commits)"
  run drop old --reason "absorbed by new" --by new
  rc_is 0
  has "pushed: custom/ main"
  eq "the drop's two commits" "$((before + 2))" "$(remote_commits)"
  eq "custom/ at the remote" "$(custom_on_remote)" "$(git -C "$R/custom" rev-parse HEAD)"
  # archive.
  state="$(custom_state)"
  custom_refuse on
  run archive --plans
  rc_is 1
  has "archived: plan:p custom/archive/plans/p.md"
  has "nothing was pushed to custom/"
  eq "custom/ as it was again" "$state" "$(custom_state)"
  custom_refuse off
  # A commit not pushed in custom/ (another session's): it stays there, never pushed with the archive.
  printf 'a note\n' >"$R/custom/notes.md"
  git -C "$R/custom" add notes.md
  git -C "$R/custom" commit -q -m "docs: a note"
  run archive --plans
  rc_is 0
  has "chore(archive): archive 0 requests and 1 plans"
  has "attention: the checkout of custom/ holds commits its remote lacks"
  eq "the archive on the remote" "chore(archive): archive 0 requests and 1 plans" "$(remote_title)"
  ! git -C "$BASE/custom.$CURRENT.git" log --format=%s main | grep -q "docs: a note"; check "the note never pushed" $?
  unset AIWP_INDEX_NOW
}

# AC-1 of bugfix-migration: open of a fix-main/ branch records the fix in custom/migration/index.json (target main,
# lower qa, the base of billing-api, folder acme, status open) and writes the skeleton of custom/migration/acme/<work>.md,
# in one commit of custom/ holding only those files, pushed; opened again, nothing more. Then bugfix migration records
# a correction through scripts/aiwp-flow.sh: one more commit of the index and that guide alone, after the secret scan.
test_open_fix_main_records_its_migration() {
  fixture
  custom_remote
  local hw="2026-12-05-total-cents" remote="$BASE/billing-api.$CURRENT.git" p="$R/projects/acme/billing-api" c base \
    guide="custom/migration/acme/2026-12-05-total-cents.md" f before
  cp "$SCRIPT_DIR/flow-migration.py" "$SCRIPT_DIR/flow-migration.schema.json" "$SCRIPT_DIR/aiwp-flow.sh" "$R/scripts/"
  for f in "$SCRIPT_DIR"/lib/*.sh; do cp "$f" "$R/scripts/lib/"; done
  git init -q --bare -b main "$remote"
  git init -q -b main "$p"
  mkdir -p "$p/src"
  printf 'function total(l) { return l; }\n' >"$p/src/total.js"
  git -C "$p" add -A
  git -C "$p" commit -q -m base
  git -C "$p" branch qa
  git -C "$p" switch -q -c developer
  git -C "$p" remote add origin "$remote"
  git -C "$p" push -q origin main qa developer
  base="$(git -C "$p" rev-parse main)"
  run open "$hw" acme/billing-api --branch fix-main/total-cents
  rc_is 0
  has "path: .work/clones/$hw/acme--billing-api"
  has "committed: "
  has "chore(migration): create $hw"
  hasnt "attention: migration"
  c="$R/.work/clones/$hw/acme--billing-api"
  eq "the start recorded" "$base" "$(git -C "$c" config aiwp.start)"
  eq "one commit of custom/" "chore(migration): create $hw" "$(custom_title)"
  eq "its files alone" "M	migration/acme/$hw.md|M	migration/index.json" "$(custom_paths | sed 's/^A/M/' | paste -sd '|' -)"
  eq "pushed" "$(git -C "$R/custom" rev-parse HEAD)" "$(custom_on_remote)"
  OUT="$(python3 -I -c 'import json, sys; f = json.load(open(sys.argv[1]))["fixes"][sys.argv[2]]; r = f["repos"]["acme/billing-api"]
print(f["branch"], f["target"], f["lower"], f["status"], r["folder"], r["base"], r["guide"])' "$R/custom/migration/index.json" "$hw")"
  eq "the entry" "fix-main/total-cents main qa open acme $base acme/$hw.md" "$OUT"
  OUT="$(cat "$R/$guide")"
  has "# Migration guide: $hw"
  has "- Target: main"
  has "- Lower: qa"
  has "## Repository: acme/billing-api"
  eq "nothing else uncommitted in custom/" "" "$(git -C "$R/custom" status --porcelain)"
  before="$(custom_commits)"
  run open "$hw" acme/billing-api --branch fix-main/total-cents
  rc_is 0
  has "(already open)"
  eq "opened again: no commit" "$before" "$(custom_commits)"
  # An ordinary branch records nothing.
  run open 2026-12-06-other acme/billing-api
  rc_is 0
  hasnt "migration"
  eq "a feat/ open: no commit" "$before" "$(custom_commits)"
  # The correction, through bugfix migration (aiwp-flow.sh): suggest, its section, record.
  printf 'function total(l) { return Math.round(l * 100) / 100; }\n' >"$c/src/total.js"
  git -C "$c" add -A
  git -C "$c" commit -q -m "fix(total): keep the cents"
  run bugfix migration "$hw" suggest --commit HEAD
  rc_is 0
  has "suggested: merge"
  printf '\n## C-1: The total keeps its cents\n\nMerge as it is.\n' >>"$R/$guide"
  run bugfix migration "$hw" record --id C-1 --summary "The total keeps its cents" --commit HEAD --situation merge
  rc_is 0
  has "chore(migration): record C-1 $hw"
  eq "its files alone" "M	migration/acme/$hw.md|M	migration/index.json" "$(custom_paths | paste -sd '|' -)"
  eq "pushed" "$(git -C "$R/custom" rev-parse HEAD)" "$(custom_on_remote)"
  grep -q -- "--only secrets --path custom" "$VALIDATE_LOG"
  check "the secret scan ran before the commit" $?
  run bugfix migration "$hw" check
  rc_is 0
  has "ok: $hw: 1 corrections recorded, no gap"
  run bugfix migration "$hw" nope
  rc_is 2
}

test_usage() {
  fixture
  run --help
  rc_is 0
  has "Usage: scripts/aiwp-cmds.sh"
  has "open <work> <repo>... [--branch <branch>] [--request <name> [--start-anyway] [--new <draft>]] [--resume]"
  has "merged <work>/<clone> [--request <name>]"
  has "close <work> [--discard [--start-over]]"
  has "gate, apply, developer, checkpoint, bring, bring-branch"
  has "index <command> [args]"
  has "drop <name> [--reason <text>] [--by <name>]"
  has "archive [--plans|--requests] [--days <n>]"
  has "bugfix plan <work> | bugfix publish <work>"
  hasnt "hotfix"
  has "promote main --plan [<project>...] | promote main <project>..."
  has "up <work>/<clone> [-- <docker compose options>...]"
  has "down <work>/<clone>"
  has "deploy <repo> [developer|main] [-- <docker compose options>...]"
  has "rollback <repo> [-- <docker compose options>...]"
  has "playground <work>/<clone> | <repo> [-- <docker compose options>...]"
  has "playground --stop <target> | --destroy <target> | --status [<target>]"
  has "^agent_[0-9]{4}-[a-z0-9][a-z0-9-]*$"
  run
  rc_is 2
  run nope
  rc_is 2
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
