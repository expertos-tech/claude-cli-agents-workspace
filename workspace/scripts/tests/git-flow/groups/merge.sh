# shellcheck shell=bash
# The group "merge" of scripts/tests/git-flow/test-git-flow.sh, sourced by it (its helpers: fixture, run, clone,
# remote_sha, in_session, outside, commit_as, git_as, has, hasnt, rc_is, rc_not, eq, check): /merge with no parameter
# takes a work branch only into the permanent branch its type gives (scripts/aiwp-gate.sh, the two phases of the gate),
# with the merge lock, the shas recorded before the branch leaves the remote, and the closing check. Every remote is a
# bare repository of the test; nothing is published.
# Run: bash scripts/tests/git-flow/test-git-flow.sh --group merge
# check takes the status of the test right before it, and OUT and RC are read by the helpers of the suite: SC2319 and
# SC2034 do not apply.
# shellcheck disable=SC2319,SC2034

# The workspace of fixture plus what the gate needs: aiwp-gate.sh and its libraries, the state script, VERSION, a
# validate.sh that passes every check, and a docker first on PATH that answers nothing (the merge destroys the clone's
# Docker copies: none here).
merge_fixture() {
  fixture
  cp "$SCRIPTS/aiwp-gate.sh" "$SCRIPTS/aiwp-project-state.sh" "$SCRIPTS/agent-copy.py" "$R/scripts/"
  cp "$SCRIPTS/lib/flow-merge.sh" "$SCRIPTS/lib/flow-lock.sh" "$SCRIPTS/lib/flow-close.sh" "$R/scripts/lib/"
  printf '0.1.0\n' >"$R/VERSION"
  mkdir -p "$R/migrations" "$BASE/bin"
  printf '#!/usr/bin/env bash\necho "PASS every check"\n' >"$R/scripts/validate.sh"
  printf '#!/usr/bin/env bash\nexit 0\n' >"$BASE/bin/docker"
  chmod +x "$BASE/bin/docker"
  case ":$PATH:" in *":$BASE/bin:"*) ;; *) export PATH="$BASE/bin:$PATH" ;; esac
}

# The gate as the session runs it (CLAUDECODE, its session id); output in OUT, status in RC.
merge_gate() {
  OUT="$(cd "$R" && in_session env CLAUDE_CODE_SESSION_ID=sess-merge bash "$R/scripts/aiwp-gate.sh" "$@" 2>&1)"
  RC=$?
}
# The person's /merge in that session, as the UserPromptSubmit hook records it: a plain order, no parameter.
merge_order() {
  mkdir -p "$R/.history/merge-orders"
  printf 'order\t%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >>"$R/.history/merge-orders/sess-merge"
}
# The heads of the remote, sorted, on one line.
merge_heads() { git -C "$REMOTE" for-each-ref --format='%(refname)' refs/heads | sort | tr '\n' ' ' | sed 's/ $//'; }
# The steps of the log of a branch's merge, "<step> <state>" joined by ";".
merge_steps() { awk -F '\t' '{ printf "%s %s;", $2, $3 }' "$R/tmp/work/merges/billing-api/${1//\//_}.log" 2>/dev/null; }
# A commit pushed to a permanent branch of the remote from elsewhere (another session's merge), outside any session.
merge_push_elsewhere() { # branch, file
  local other="$BASE/other.$CURRENT"
  rm -rf "$other"
  git clone -q -b "$1" "$REMOTE" "$other"
  printf '%s\n' "$2" >"$other/$2"
  git -C "$other" add -A
  git -C "$other" commit -q -m "elsewhere $2"
  git -C "$other" push -q origin "$1"
  git -C "$other" rev-parse HEAD
}
# The closing check of scripts/lib/flow-close.sh, run alone on the given arguments; output in OUT, status in RC.
merge_close_check() { OUT="$(bash -c '. "$1"; shift; flow_close_check "$@"' _ "$R/scripts/lib/flow-close.sh" "$@" 2>&1)"; RC=$?; }

# AC-1: an ordinary branch merged by /merge moves only developer on the remote; the work branch leaves it, its shas
# recorded first; no tag, no promotion, no publication; the closing check passes.
test_merge_an_ordinary_branch_moves_only_developer() {
  merge_fixture
  local c sha qa0 main0 tags0
  run open "$W" billing-api --branch feat/login-null
  rc_is 0
  c="$(clone)"
  commit_as in_session "$c" login.txt fixed
  qa0="$(remote_sha qa)"
  main0="$(remote_sha main)"
  tags0="$(git -C "$REMOTE" tag | sort | tr '\n' ' ')"
  merge_gate gate "$W/billing-api" --test "test -f login.txt"
  rc_is 0
  has "== 1/6 base: developer of projects/billing-api"
  has "merge lock: feat/login-null brings only its own commits into developer"
  sha="$(git -C "$c" rev-parse HEAD)"
  merge_order
  merge_gate gate --merge "$W/billing-api" "$sha"
  rc_is 0
  has "merged: $sha into developer of projects/billing-api"
  has "recorded: feat/login-null at $sha into developer"
  has "deleted from the remote: feat/login-null"
  has "closing check: passed"
  hasnt "way down"
  eq "developer moved to the sha phase 1 judged" "$sha" "$(remote_sha developer)"
  eq "qa untouched" "$qa0" "$(remote_sha qa)"
  eq "main untouched" "$main0" "$(remote_sha main)"
  eq "no tag created" "$tags0" "$(git -C "$REMOTE" tag | sort | tr '\n' ' ')"
  eq "the work branch left the remote" "refs/heads/developer refs/heads/main refs/heads/qa" "$(merge_heads)"
  eq "the log: the shas recorded before the branch left" \
    "phase1 done;phase2 started;merged done;recorded done;deleted done;close passed;" "$(merge_steps feat/login-null)"
  [ ! -e "$R/tmp/work/merges/billing-api/.lock" ]; check "the lock of the repository is freed" $?
}

# AC-2 (merge): fix-qa/ enters qa only and fix-main/ main only, the base and the destination given by the script; the
# checkout of projects/<repo> stays on developer, which never moves; the way down is left to /bugfix, and said.
test_merge_each_fix_type_enters_only_its_destination() {
  local type lower w c sha before
  for type in qa main; do
    merge_fixture
    w="2026-12-05-$type-fix"
    run open "$w" billing-api --branch "fix-$type/login-null"
    rc_is 0
    c="$(clone billing-api "$w")"
    commit_as in_session "$c" fix.txt fixed
    eq "the base of fix-$type/ is the script's" "$type" "$(python3 -I "$R/scripts/git-flow.py" base "fix-$type/login-null")"
    before="$(remote_sha developer) $(remote_sha qa) $(remote_sha main)"
    merge_gate gate "$w/billing-api" --test "test -f fix.txt"
    rc_is 0
    has "== 1/6 base: $type of projects/billing-api (the checkout stays on developer)"
    sha="$(git -C "$c" rev-parse HEAD)"
    merge_order
    merge_gate gate --merge "$w/billing-api" "$sha"
    rc_is 0
    has "merged: $sha into $type of projects/billing-api"
    has "closing check: passed"
    if [ "$type" = qa ]; then lower=developer; else lower=qa; fi
    has "attention: way down pending: $type is not in $lower; /bugfix takes the fix down"
    eq "$type moved" "$sha" "$(remote_sha "$type")"
    eq "the local $type too" "$sha" "$(git -C "$R/projects/billing-api" rev-parse "$type")"
    case "$type" in
      qa) eq "developer and main untouched" "$(echo "$before" | cut -d' ' -f1,3)" "$(remote_sha developer) $(remote_sha main)" ;;
      main) eq "developer and qa untouched" "$(echo "$before" | cut -d' ' -f1,2)" "$(remote_sha developer) $(remote_sha qa)" ;;
    esac
    eq "the checkout stays on developer" developer "$(git -C "$R/projects/billing-api" symbolic-ref --short HEAD)"
    eq "the fix branch left the remote" none "$(remote_sha "refs/heads/fix-$type/login-null")"
  done
}

# AC-2 (merge lock): a fix-qa/ carrying a commit of developer, through a merge commit (no pre-commit runs for it), and
# an ordinary branch carrying a commit of qa that developer lacks, are refused by phase 1 with nothing changed.
test_merge_refuses_a_branch_carrying_another_permanent_branchs_commit() {
  merge_fixture
  local w=2026-12-05-qa-fix c head pushed qa0 dev0
  run open "$w" billing-api --branch fix-qa/login-null
  c="$(clone billing-api "$w")"
  commit_as in_session "$c" fix.txt fixed
  git -C "$c" fetch -q origin developer
  git_as in_session "$c" merge -q --no-edit FETCH_HEAD
  rc_is 0
  head="$(git -C "$c" rev-parse HEAD)"
  pushed="$(remote_sha refs/heads/fix-qa/login-null)"
  qa0="$(remote_sha qa)"
  merge_gate gate "$w/billing-api" --test true
  rc_is 1
  has "refused: fix-qa/login-null carries 1 commit(s) of developer that qa does not have"
  has "nothing changed"
  hasnt "GIT_GATE_OVERRIDE"
  eq "the clone unchanged" "$head" "$(git -C "$c" rev-parse HEAD)"
  eq "the remote branch unchanged" "$pushed" "$(remote_sha refs/heads/fix-qa/login-null)"
  eq "qa unchanged" "$qa0" "$(remote_sha qa)"
  [ ! -f "$R/tmp/work/$w/.gate-billing-api" ]; check "no record of phase 1" $?
  # A fix merged on qa that has not gone down: an ordinary branch that takes it in carries a commit of qa.
  merge_push_elsewhere qa qa-fix.txt >/dev/null
  run open "$W" billing-api --branch feat/login-null
  c="$(clone)"
  commit_as in_session "$c" login.txt fixed
  git -C "$c" fetch -q origin qa
  git_as in_session "$c" merge -q --no-edit FETCH_HEAD
  dev0="$(remote_sha developer)"
  merge_gate gate "$W/billing-api" --test true
  rc_is 1
  has "refused: feat/login-null carries 1 commit(s) of qa that developer does not have"
  eq "developer unchanged" "$dev0" "$(remote_sha developer)"
}

# AC-2 (merge lock, phase 2): phase 2 judges the sha again; a commit of the branch that reached developer after
# phase 1 is refused there, and qa does not move.
test_merge_phase_two_judges_the_merge_lock_again() {
  merge_fixture
  local w=2026-12-05-qa-fix c sha fix qa0 other="$BASE/other.$CURRENT"
  run open "$w" billing-api --branch fix-qa/login-null
  c="$(clone billing-api "$w")"
  commit_as in_session "$c" fix.txt fixed
  fix="$(git -C "$c" rev-parse HEAD)"
  merge_gate gate "$w/billing-api" --test true
  rc_is 0
  sha="$(git -C "$c" rev-parse HEAD)"
  qa0="$(remote_sha qa)"
  rm -rf "$other"
  git clone -q -b developer "$REMOTE" "$other"
  git -C "$other" fetch -q origin fix-qa/login-null
  git -C "$other" merge -q --no-edit "$fix" >/dev/null 2>&1
  git -C "$other" push -q origin developer
  merge_order
  merge_gate gate --merge "$w/billing-api" "$sha"
  rc_is 1
  has "refused: fix-qa/login-null carries 1 commit(s) of developer that qa does not have"
  eq "qa unchanged" "$qa0" "$(remote_sha qa)"
  eq "the branch stays on the remote" "$sha" "$(remote_sha refs/heads/fix-qa/login-null)"
  [ ! -e "$R/tmp/work/merges/billing-api/.lock" ]; check "the lock is freed after a refusal" $?
}

# AC-10: the closing check passes only with nothing pending, and fails naming each item otherwise: a commit not on the
# local destination, a way down, a tag missing or on another commit, a work branch still on the remote.
test_merge_the_closing_check_names_what_is_pending() {
  merge_fixture
  local src="$R/projects/billing-api" sha
  merge_close_check "$src" qa "$(remote_sha qa)" --down --tag "v1.1.0-rc.1=$SHA_RC1"
  rc_is 0
  has "closing check: passed"
  hasnt "pending:"
  sha="$(merge_push_elsewhere qa qa-fix.txt)"
  merge_close_check "$src" qa "$sha" --down --tag "v1.0.0=$SHA_RC1" --tag "v9.9.9=$sha"
  rc_is 1
  has "pending: ${sha:0:12} is not on the local qa of the repository"
  has "pending: a way down: qa is not in developer (a fix merged on qa has not gone down yet)"
  has "pending: the tag v1.0.0 is on another commit"
  has "pending: the tag v9.9.9 is not on the remote"
  has "closing check: failed (4 pending)"
  # Through the gate: a remote that refuses to delete the work branch leaves it pending, and phase 2 says so.
  run open "$W" billing-api --branch feat/login-null
  commit_as in_session "$(clone)" login.txt fixed
  merge_gate gate "$W/billing-api" --test true
  rc_is 0
  sha="$(git -C "$(clone)" rev-parse HEAD)"
  # shellcheck disable=SC2016  # the hook's own variables, expanded when it runs
  printf '#!/usr/bin/env bash\nwhile read -r _ new _; do case "$new" in *[!0]*) ;; *) echo "no deletions here" >&2; exit 1 ;; esac; done\n' \
    >"$REMOTE/hooks/pre-receive"
  chmod +x "$REMOTE/hooks/pre-receive"
  merge_order
  merge_gate gate --merge "$W/billing-api" "$sha"
  rc_is 1
  has "merged: $sha into developer"
  has "pending: the work branch feat/login-null is still on the remote"
  has "closing check: failed (1 pending)"
  has "the merge stands"
  eq "developer merged" "$sha" "$(remote_sha developer)"
  case "$(merge_steps feat/login-null)" in *"recorded done;close failed;") check "the failed close is logged" 0 ;; *) check "the failed close is logged" 1 ;; esac
}

# AC-10 (the clone and the log): the closing check names a commit of the work branch in the clone beyond the sha, a
# file of the clone never added (a git-ignored one is not pending), and a log that does not record the shas of the
# merge; a clean clone and a log that records them pass.
test_merge_the_closing_check_names_what_the_clone_and_the_log_leave() {
  merge_fixture
  local src="$R/projects/billing-api" c dev log="$BASE/merge.$CURRENT.log" exclude
  run open "$W" billing-api --branch feat/login-null
  rc_is 0
  c="$(clone)"
  dev="$(remote_sha developer)"
  git -C "$REMOTE" update-ref -d refs/heads/feat/login-null
  printf '2026-12-05T10:00:00Z\trecorded\tdone\tbranch=feat/login-null tip=%s destination=developer before=%s\n' \
    "$dev" "$dev" >"$log"
  merge_close_check "$src" developer "$dev" --branch feat/login-null --clone "$c" --recorded "$log"
  rc_is 0
  has "closing check: passed"
  quiet_commit "$c" beyond.txt beyond
  merge_close_check "$src" developer "$dev" --branch feat/login-null --clone "$c" --recorded "$log"
  rc_is 1
  has "pending: 1 commit(s) of feat/login-null in the clone billing-api not on developer"
  has "closing check: failed (1 pending)"
  git -C "$c" reset -q --hard "$dev"
  printf '2026-12-05T10:00:00Z\tphase1\tdone\tsha=%s\n' "$dev" >"$log"
  merge_close_check "$src" developer "$dev" --branch feat/login-null --clone "$c" --recorded "$log"
  rc_is 1
  has "pending: the shas of the merge are not recorded in its log"
  printf '2026-12-05T10:00:00Z\trecorded\tdone\tbranch=feat/login-null tip=%s destination=developer\n' "$SHA_V1" >>"$log"
  merge_close_check "$src" developer "$dev" --branch feat/login-null --clone "$c" --recorded "$log"
  rc_is 1
  has "pending: the shas of the merge are not recorded in its log"
  printf '2026-12-05T10:00:00Z\trecorded\tdone\tbranch=feat/login-null tip=%s destination=developer\n' "$dev" >>"$log"
  exclude="$(git -C "$c" rev-parse --git-path info/exclude)"
  case "$exclude" in /*) ;; *) exclude="$c/$exclude" ;; esac
  mkdir -p "$(dirname "$exclude")" "$c/build"
  printf 'build/\n' >>"$exclude"
  printf 'out\n' >"$c/build/out.bin"
  printf 'notes\n' >"$c/notes.txt"
  merge_close_check "$src" developer "$dev" --branch feat/login-null --clone "$c" --recorded "$log"
  rc_is 1
  has "pending: a file never added in the clone billing-api: notes.txt"
  hasnt "out.bin"
  has "closing check: failed (1 pending)"
  rm -f "$c/notes.txt"
  merge_close_check "$src" developer "$dev" --branch feat/login-null --clone "$c" --recorded "$log"
  rc_is 0
  has "closing check: passed"
}

# BR-26: the work branch leaves the remote only once the destination there holds its sha; a branch already gone is
# said, never an error.
test_merge_the_work_branch_leaves_only_once_the_destination_holds_it() {
  merge_fixture
  local src="$R/projects/billing-api" c sha
  merge_delete() { OUT="$(cd "$R" && bash -c 'root="$1"; . "$2"; shift 2; flow_delete_work_branch "$@"' _ "$R" "$R/scripts/lib/flow-merge.sh" "$@" 2>&1)"; RC=$?; }
  run open "$W" billing-api --branch feat/login-null
  c="$(clone)"
  commit_as in_session "$c" login.txt fixed
  sha="$(git -C "$c" rev-parse HEAD)"
  eq "the commit is on the remote branch" "$sha" "$(remote_sha refs/heads/feat/login-null)"
  git -C "$src" fetch -q origin feat/login-null
  merge_delete "$src" feat/login-null developer "$sha"
  rc_is 0
  has "attention: developer of the remote does not show $sha: feat/login-null stays on the remote"
  eq "the branch stays while developer lacks it" "$sha" "$(remote_sha refs/heads/feat/login-null)"
  git -C "$REMOTE" update-ref refs/heads/developer "$sha"
  merge_delete "$src" feat/login-null developer "$sha"
  rc_is 0
  has "deleted from the remote: feat/login-null"
  eq "the branch left once developer holds it" none "$(remote_sha refs/heads/feat/login-null)"
  merge_delete "$src" feat/login-null developer "$sha"
  rc_is 0
  has "already gone from the remote: feat/login-null"
}

# BR-28 (B-1 of the qa): phase 2 goes on from where it stopped. A lock file in the checkout of projects/<repo>
# (.git/index.lock) while phase 2 runs: developer moves on the remote and the local developer cannot follow; the run
# says what blocks it, still records the shas and takes the work branch off the remote, and its closing check names the
# local developer, each step in the log. Phase 2 again with the lock file still there says it again; once it is gone,
# phase 2 again (the same /merge) resumes: the local developer follows and the closing check passes.
test_merge_phase_two_resumes_after_the_merge_happened() {
  merge_fixture
  local src="$R/projects/billing-api" c sha
  run open "$W" billing-api --branch feat/login-null
  c="$(clone)"
  commit_as in_session "$c" login.txt fixed
  merge_gate gate "$W/billing-api" --test true
  rc_is 0
  sha="$(git -C "$c" rev-parse HEAD)"
  merge_order
  : >"$src/.git/index.lock"
  merge_gate gate --merge "$W/billing-api" "$sha"
  rc_is 1
  has "merged: $sha into developer of projects/billing-api"
  has "attention: developer of the remote is at $sha, but the local developer could not fast-forward to it"
  has "index.lock"
  has "recorded: feat/login-null at $sha into developer"
  has "deleted from the remote: feat/login-null"
  has "pending: ${sha:0:12} is not on the local developer of the repository"
  has "closing check: failed (1 pending)"
  eq "developer of the remote moved" "$sha" "$(remote_sha developer)"
  eq "the work branch left the remote" none "$(remote_sha refs/heads/feat/login-null)"
  eq "the log tells what is true" "phase1 done;phase2 started;merged done;recorded done;deleted done;close failed;" \
    "$(merge_steps feat/login-null)"
  merge_gate gate --merge "$W/billing-api" "$sha"
  rc_is 1
  has "resumed: developer of the remote is already at $sha"
  has "index.lock"
  has "closing check: failed (1 pending)"
  rm -f "$src/.git/index.lock"
  merge_gate gate --merge "$W/billing-api" "$sha"
  rc_is 0
  has "resumed: developer of the remote is already at $sha"
  hasnt "moved after phase 1"
  has "closing check: passed"
  eq "the local developer followed" "$sha" "$(git -C "$src" rev-parse developer)"
  eq "the merge recorded once in the order" 1 "$(grep -c "	$W/billing-api	$sha\$" "$R/.history/merge-orders/sess-merge")"
  case "$(merge_steps feat/login-null)" in
    *"close failed;phase2 resumed;close failed;phase2 resumed;close passed;") check "each resumption logged" 0 ;;
    *) check "each resumption logged: $(merge_steps feat/login-null)" 1 ;;
  esac
  [ ! -e "$R/tmp/work/merges/billing-api/.lock" ]; check "the lock of the repository is freed" $?
}

# BR-28: a destination that holds the merged sha but moved past it since matches no step of phase 2: it stops, says
# so and changes nothing; one that moved to anything else is refused as before.
test_merge_phase_two_stops_on_a_destination_that_moved_past_the_merge() {
  merge_fixture
  local src="$R/projects/billing-api" c sha after
  run open "$W" billing-api --branch feat/login-null
  c="$(clone)"
  commit_as in_session "$c" login.txt fixed
  merge_gate gate "$W/billing-api" --test true
  rc_is 0
  sha="$(git -C "$c" rev-parse HEAD)"
  merge_order
  : >"$src/.git/index.lock"
  merge_gate gate --merge "$W/billing-api" "$sha"
  rc_is 1
  rm -f "$src/.git/index.lock"
  after="$(merge_push_elsewhere developer later.txt)"
  merge_gate gate --merge "$W/billing-api" "$sha"
  rc_is 1
  has "developer of the remote holds $sha but moved past it since"
  has "tell the human"
  eq "developer unchanged" "$after" "$(remote_sha developer)"
  [ ! -e "$R/tmp/work/merges/billing-api/.lock" ]; check "the lock is freed after the stop" $?
}
