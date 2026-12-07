# shellcheck shell=bash
# The group "bugfix" of scripts/tests/git-flow/test-git-flow.sh, sourced by it (its helpers: fixture, run, clone,
# remote_sha, in_session, outside, commit_as, git_as, has, hasnt, rc_is, eq, check; of the group "merge": merge_fixture,
# merge_tools, merge_gate, merge_order; of the group "promote": promote_fixture, promote_tools, promote_remote, rsha,
# rshow, rrefs, promote_order, promote_test; of the group "production": prod_push, prod_qa): /bugfix qa and /bugfix main
# (scripts/aiwp-cmds.sh bugfix, scripts/aiwp-flow.sh with scripts/lib/flow-bugfix.sh and flow-down.sh) in the
# throwaway workspace of the group "promote" with a cycle in qa and new work on developer. The session's steps (open,
# the fix commit, the gate) run as a session runs them; nothing is published: the remotes are folders of the test.
# Run: bash scripts/tests/git-flow/test-git-flow.sh --group bugfix
# check takes the status of the test right before it, and OUT and RC are read by the helpers of the suite: SC2319 and
# SC2034 do not apply.
# shellcheck disable=SC2319,SC2034

BWORK="2026-12-05-total-cents"

# The workspace of the group "promote" with the gate's tools and the scan stub of fixture: billing-sdk and
# acme/billing-api (which depends on it) at v1.0.0 on main and v1.1.0-rc.1 on qa, then new work on developer of both.
bugfix_fixture() {
  fixture
  promote_fixture
  merge_tools
  prod_push billing-sdk developer retry.txt "- Retries once." >/dev/null
  prod_qa billing-sdk --untested billing-sdk
  prod_qa acme --untested acme --untested acme/billing-api
  prod_push billing-sdk developer next.txt "- Streams the invoices." >/dev/null
  prod_push acme/billing-api developer next.txt "- Invoices by e-mail." >/dev/null
  git -C "$R/projects/billing-sdk" pull -q --ff-only origin developer
  git -C "$R/projects/acme/billing-api" pull -q --ff-only origin developer
}

# aiwp-cmds.sh bugfix as the session runs it (the gate's session, so one /bugfix covers both); output in OUT, status
# in RC.
bugfix() {
  OUT="$(cd "$R" && in_flow env CLAUDE_CODE_SESSION_ID=sess-merge bash "$R/scripts/aiwp-cmds.sh" bugfix "$@" 2>&1)"
  RC=$?
}
# The person's /bugfix <environment> in that session, as the UserPromptSubmit hook records it.
bugfix_order() {
  mkdir -p "$R/.history/merge-orders/bugfix"
  printf 'order\t%s\t%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "${1:-main}" >>"$R/.history/merge-orders/bugfix/sess-merge"
}
# The fix the session commits in a clone: a file and its entry under ### Fixed of Unreleased.
bugfix_commit() { # clone, file, entry
  printf '%s fixed\n' "$2" >"$1/$2"
  python3 - "$1/CHANGELOG.md" "$3" <<'PY'
import sys
path, entry = sys.argv[1:]
text = open(path, encoding='utf-8').read()
text = text.replace('## [Unreleased]\n', f'## [Unreleased]\n\n### Fixed\n\n{entry}\n', 1)
open(path, 'w', encoding='utf-8').write(text)
PY
  git -C "$1" add -A
  git_as in_session "$1" commit -q -m "fix: $2"
}
# The fix of a work opened, committed and judged by the gate's phase 1: per repo "<repo>:<file>:<entry>".
bugfix_ready() { # work, branch, repo:file:entry...
  local work="$1" branch="$2" spec repo c
  shift 2
  for spec in "$@"; do
    repo="${spec%%:*}"
    run open "$work" "$repo" --branch "$branch"
    [ "$RC" = 0 ] || echo "FIXTURE $CURRENT: open $repo failed: $OUT"
    c="$R/.work/clones/$work/${repo//\//--}"
    spec="${spec#*:}"
    bugfix_commit "$c" "${spec%%:*}" "${spec#*:}"
    merge_gate gate "$work/${repo//\//--}" --test true
    [ "$RC" = 0 ] || echo "FIXTURE $CURRENT: the gate of $repo failed: $OUT"
    # e2e of git-flow: phase 1 of a fix points to /bugfix, never to the gate's merge, which refuses it.
    has "bash scripts/aiwp-cmds.sh bugfix publish $work"
    hasnt "gate --merge"
  done
}
# The session's part of a way-down step: the gate's two phases on each clone of the work, under the /bugfix; the
# outputs joined in STEP_OUT, the last status in RC.
bugfix_step() { # work
  local c name sha
  STEP_OUT=""
  for c in "$R/.work/clones/$1"/*/; do
    name="$(basename "$c")"
    merge_gate gate "$1/$name" --test true
    STEP_OUT+="$OUT"$'\n'
    [ "$RC" = 0 ] || return
    sha="$(git -C "$c" rev-parse HEAD)"
    merge_gate gate --merge "$1/$name" "$sha"
    STEP_OUT+="$OUT"$'\n'
    [ "$RC" = 0 ] || return
  done
}
# Succeeds when <older> of a repo's remote is in <newer>.
bugfix_in() { git -C "$(promote_remote "$1")" merge-base --is-ancestor "$2" "$3"; }
# The heads of a repo's remote that are work branches, sorted, on one line.
bugfix_work_heads() {
  git -C "$(promote_remote "$1")" for-each-ref --format='%(refname:lstrip=2)' refs/heads |
    grep -v -x -e main -e qa -e developer | sort | tr '\n' ' '
}

# AC-8: /bugfix main touching a library and the application that uses it, with work on developer and qa: both start
# from main, are published in dependency order with patch tags, and go down main -> qa -> developer carrying only the
# fix, one step at a time; no version goes back, and the fix ends only after its last step.
test_bugfix_main_publishes_a_unit_and_takes_it_down() {
  bugfix_fixture
  local sdk_v api_v sdk_dev api_qa
  sdk_dev="$(rsha billing-sdk developer)"
  api_qa="$(rsha acme/billing-api qa)"
  bugfix_ready "$BWORK" fix-main/total-cents "billing-sdk:cents.txt:- The total keeps its cents." \
    "acme/billing-api:total.txt:- The invoice total uses the SDK's cents."
  eq "the library starts from main" "$(rsha billing-sdk v1.0.0)" "$(git -C "$R/.work/clones/$BWORK/billing-sdk" rev-parse HEAD~1)"
  bugfix publish "$BWORK" --untested billing-sdk --untested acme/billing-api
  rc_is 1
  has "no /bugfix from this session yet (a /merge or a /promote is no order to fix)"
  bugfix_order main
  bugfix plan "$BWORK"
  rc_is 0
  has "projects/billing-sdk: publish v1.0.1 on main"
  has "projects/acme/billing-api: publish v1.0.1 on main"
  bugfix publish "$BWORK" --untested billing-sdk --untested acme/billing-api
  rc_is 0
  sdk_v="$(rsha billing-sdk v1.0.1)"
  api_v="$(rsha acme/billing-api v1.0.1)"
  eq "the library: main at its patch tag" "$sdk_v" "$(rsha billing-sdk main)"
  eq "the application: main at its patch tag" "$api_v" "$(rsha acme/billing-api main)"
  [[ "$OUT" == *"published: projects/billing-sdk"*"published: projects/acme/billing-api"* ]]
  check "the dependency is published first" $?
  eq "the version commit holds the fix's section" 1 "$(rshow billing-sdk main CHANGELOG.md | grep -c '^## \[1.0.1\] - ')"
  eq "the fix branches left the remotes" "" "$(bugfix_work_heads billing-sdk | grep fix-main/ || true)"
  has "fix not done: 2 way-down step(s) left"
  hasnt "fix done"
  # Step 1: main -> qa, one way-down clone per repo, opened and merged by the flow; the gate takes it in.
  [ -d "$R/.work/clones/$BWORK-to-qa/billing-sdk" ]
  check "the way-down clone of the library" $?
  eq "its branch carries the published commit" "fix-main-${sdk_v:0:12}/total-cents" \
    "$(git -C "$R/.work/clones/$BWORK-to-qa/billing-sdk" config aiwp.branch)"
  bugfix_step "$BWORK-to-qa"
  rc_is 0
  [[ "$STEP_OUT" == *"next: bash scripts/aiwp-cmds.sh bugfix down $BWORK"* ]]
  check "the gate names the next step of the fix" $?
  bugfix down "$BWORK"
  rc_is 0
  has "fix not done: 2 way-down step(s) left"
  [ -d "$R/.work/clones/$BWORK-to-developer/acme--billing-api" ]
  check "step 2 opened" $?
  bugfix_step "$BWORK-to-developer"
  rc_is 0
  bugfix down "$BWORK"
  rc_is 0
  has "closing check: passed"
  has "fix done: fix-main/total-cents"
  for repo in billing-sdk acme/billing-api; do
    bugfix_in "$repo" "$(rsha "$repo" v1.0.1)" qa && bugfix_in "$repo" qa developer && bugfix_in "$repo" main qa
    check "$repo: main in qa in developer, the fix in each" $?
    eq "$repo: no work branch left" "" "$(bugfix_work_heads "$repo")"
  done
  ! bugfix_in billing-sdk "$sdk_dev" qa
  check "only the fix went down to qa: developer's work stays out" $?
  bugfix_in acme/billing-api "$api_qa" qa
  check "qa keeps its candidate" $?
  eq "developer keeps its Unreleased, its candidate and gets the patch below it" \
    "## [Unreleased]|## [1.1.0-rc.1]|## [1.0.1]|## [1.0.0]" \
    "$(rshow billing-sdk developer CHANGELOG.md | grep '^## ' | sed 's/ - .*//' | tr '\n' '|' | sed 's/|$//')"
  eq "developer keeps its own work" 1 "$(rshow billing-sdk developer CHANGELOG.md | grep -c 'Streams the invoices')"
  eq "qa: the candidate above the patch" "## [Unreleased]|## [1.1.0-rc.1]|## [1.0.1]|## [1.0.0]" \
    "$(rshow acme/billing-api qa CHANGELOG.md | grep '^## ' | sed 's/ - .*//' | tr '\n' '|' | sed 's/|$//')"
  eq "the order is spent" fixed "$(tail -n 1 "$R/.history/merge-orders/bugfix/sess-merge" | cut -f1)"
  bugfix down "$BWORK"
  rc_is 1
  has "the last /bugfix already ended in a fix"
}

# AC-8 (qa): /bugfix qa makes a new candidate rc.N on qa, the cycle renamed in place (the previous homologation of
# that version no longer holds), then goes down to developer, whose Unreleased stays on top.
test_bugfix_qa_makes_a_new_candidate_and_goes_down() {
  bugfix_fixture
  local v rc1
  rc1="$(rsha acme/billing-api v1.1.0-rc.1)"
  bugfix_ready "$BWORK" fix-qa/total-nulls "acme/billing-api:nulls.txt:- The total accepts no null line."
  eq "the fix starts from the last version of qa" "$rc1" "$(git -C "$R/.work/clones/$BWORK/acme--billing-api" rev-parse HEAD~1)"
  # BR-5 of index-json part 3: /bugfix moves no request, not even one in dev whose code the fix takes to qa.
  promote_custom "nulls acme/billing-api=$(git -C "$R/.work/clones/$BWORK/acme--billing-api" rev-parse HEAD)"
  bugfix_order qa
  bugfix publish "$BWORK" --test "acme/billing-api=test -f nulls.txt"
  rc_is 0
  v="$(rsha acme/billing-api v1.1.0-rc.2)"
  eq "qa at the new candidate" "$v" "$(rsha acme/billing-api qa)"
  eq "main untouched" "$(rsha acme/billing-api v1.0.0)" "$(rsha acme/billing-api main)"
  eq "qa: rc.1 renamed in place to rc.2, with the fix" "## [Unreleased]|## [1.1.0-rc.2]|## [1.0.0]" \
    "$(rshow acme/billing-api qa CHANGELOG.md | grep '^## ' | sed 's/ - .*//' | tr '\n' '|' | sed 's/|$//')"
  eq "the rc.1 tag stays where it was" "$rc1" "$(rsha acme/billing-api v1.1.0-rc.1)"
  has "fix not done: 1 way-down step(s) left"
  bugfix_step "$BWORK-to-developer"
  rc_is 0
  bugfix down "$BWORK"
  rc_is 0
  has "fix done"
  bugfix_in acme/billing-api qa developer
  check "qa in developer" $?
  ! bugfix_in acme/billing-api developer qa
  check "developer's work stays out of qa" $?
  eq "developer: its Unreleased on top, the candidate renamed" "## [Unreleased]|## [1.1.0-rc.2]|## [1.0.0]" \
    "$(rshow acme/billing-api developer CHANGELOG.md | grep '^## ' | sed 's/ - .*//' | tr '\n' '|' | sed 's/|$//')"
  eq "developer keeps its entry" 1 "$(rshow acme/billing-api developer CHANGELOG.md | grep -c 'Invoices by e-mail')"
  eq "no request moved by the fix" "dev 0" "$(pstatus nulls) $(promotes)"
  eq "custom/ untouched" "" "$(git -C "$R/custom" status --porcelain)"
}

# BR-24: a way down whose merge conflicts outside CHANGELOG.md stops, naming the file; the session adapts it in the
# destination's clone, keeping both, and the gate takes it in.
test_bugfix_way_down_conflict_is_adapted_in_the_destination() {
  bugfix_fixture
  local c
  prod_push acme/billing-api developer passkey.txt "- Login with a passkey." Added "printf 'passkey\\n' >login.txt" >/dev/null
  bugfix_ready "$BWORK" fix-qa/login-code "acme/billing-api:login.txt:- The one-time code expires."
  bugfix_order qa
  bugfix publish "$BWORK" --untested acme/billing-api
  rc_is 1
  has "conflict: the way down of v1.1.0-rc.2 into developer"
  has "login.txt"
  has "stopped: a conflict of the way down to adapt in its clone"
  eq "qa published before the way down" "$(rsha acme/billing-api v1.1.0-rc.2)" "$(rsha acme/billing-api qa)"
  c="$R/.work/clones/$BWORK-to-developer/acme--billing-api"
  bugfix down "$BWORK"
  rc_is 1
  has "is not committed yet: login.txt"
  printf 'passkey\nthe code expires\n' >"$c/login.txt"
  git -C "$c" add login.txt
  git_as in_session "$c" commit -q --no-edit
  rc_is 0
  bugfix_step "$BWORK-to-developer"
  rc_is 0
  bugfix down "$BWORK"
  rc_is 0
  has "fix done"
  eq "developer holds the adapted file" "passkey|the code expires" "$(rshow acme/billing-api developer login.txt | tr '\n' '|' | sed 's/|$//')"
  eq "developer keeps both entries" 2 \
    "$(rshow acme/billing-api developer CHANGELOG.md | grep -c -e 'Login with a passkey' -e 'one-time code expires')"
}

# AC-9: interrupted after each step of the fix and of its way down, then run again: it goes on, with no tag
# duplicated, no branch created twice, no version changed twice; a state no step matches stops.
test_bugfix_resumes_after_each_step() {
  bugfix_fixture
  local remote v tagobj step1 other="$BASE/other.$CURRENT"
  remote="$(promote_remote billing-sdk)"
  bugfix_ready "$BWORK" fix-main/total-cents "billing-sdk:cents.txt:- The total keeps its cents."
  bugfix_order main
  # 1. The remote refuses main and the branch of its pull request: nothing moved, nothing tagged; the version commit is
  # logged.
  prod_refuse billing-sdk "refs/heads/main|refs/heads/bugfix-main/*"
  bugfix publish "$BWORK" --test "billing-sdk=git rev-parse HEAD >>$BASE/tests.$CURRENT.log"
  rc_is 1
  has "nothing moved and nothing is tagged"
  eq "main unchanged" "$(rsha billing-sdk v1.0.0)" "$(rsha billing-sdk main)"
  eq "no tag" none "$(rsha billing-sdk v1.0.1)"
  # 2. The push done by hand, the log and the local refs not (a stop right after the push): the same commit is taken.
  prod_refuse billing-sdk
  v="$(git -C "$R/projects/billing-sdk" rev-parse "$(awk -F '\t' '$2 == "version" { sub(/.*sha=/, "", $4); sub(/ .*/, "", $4); print $4 }' "$R/.work/merges/billing-sdk/fix-main_total-cents.log")")"
  git -C "$R/projects/billing-sdk" push -q origin "$v:refs/heads/main"
  bugfix publish "$BWORK" --test "billing-sdk=git rev-parse HEAD >>$BASE/tests.$CURRENT.log"
  rc_is 0
  eq "main at the version commit made once" "$v" "$(rsha billing-sdk main)"
  eq "one version commit in the log" 1 "$(grep -c '	version	done' "$R/.work/merges/billing-sdk/fix-main_total-cents.log")"
  eq "the tests ran once" 1 "$(grep -c . "$BASE/tests.$CURRENT.log")"
  eq "the tag on it" "$v" "$(rsha billing-sdk v1.0.1)"
  tagobj="$(git -C "$remote" rev-parse v1.0.1)"
  # 3. Again: the publication is done; the open step is found, its clone not made again.
  step1="$(git -C "$R/.work/clones/$BWORK-to-qa/billing-sdk" rev-parse HEAD)"
  bugfix publish "$BWORK"
  rc_is 0
  eq "the tag object kept" "$tagobj" "$(git -C "$remote" rev-parse v1.0.1)"
  eq "the way-down branch not made again" "$step1" "$(rsha billing-sdk "refs/heads/fix-main-${v:0:12}/total-cents")"
  # 4. The way-down clone lost (a stop before the gate): reopened from its remote branch, no second merge.
  rm -rf "$R/.work/clones/$BWORK-to-qa"
  bugfix down "$BWORK"
  rc_is 0
  has "resumed: fix-main-${v:0:12}/total-cents"
  eq "the same branch, no new merge" "$step1" "$(git -C "$R/.work/clones/$BWORK-to-qa/billing-sdk" rev-parse HEAD)"
  bugfix_step "$BWORK-to-qa"
  rc_is 0
  bugfix down "$BWORK"
  rc_is 0
  bugfix down "$BWORK"
  rc_is 0
  eq "step 2 opened once" 1 "$(bugfix_work_heads billing-sdk | tr " " "\n" | grep -c "^fix-qa-")"
  # 5. An incoherent state: main of the remote no longer holds the published fix. Nothing moves.
  git -C "$remote" update-ref refs/heads/main "$(rsha billing-sdk v1.0.0)"
  bugfix down "$BWORK"
  rc_is 1
  has "no longer holds ${v:0:12}"
  has "a state no step matches"
  git -C "$remote" update-ref refs/heads/main "$v"
  bugfix_step "$BWORK-to-developer"
  rc_is 0
  bugfix down "$BWORK"
  rc_is 0
  has "fix done"
  eq "one tag v1.0.1, never moved" "$tagobj" "$(git -C "$remote" rev-parse v1.0.1)"
  rm -rf "$other"
}

# W-12 of git-flow part 2 (BR-11): the destination and the tag of a fix go in one atomic push or not at all. A remote
# with no atomic push is an impediment said on the output: no branch moved, no tag, no pull request; the same publish
# goes on once the remote takes atomic pushes.
test_bugfix_no_atomic_push_publishes_nothing() {
  bugfix_fixture
  local remote before
  remote="$(promote_remote billing-sdk)"
  bugfix_ready "$BWORK" fix-main/total-cents "billing-sdk:cents.txt:- The total keeps its cents."
  before="$(rrefs billing-sdk)"
  git -C "$remote" config receive.advertiseAtomic false
  bugfix_order main
  bugfix publish "$BWORK" --untested billing-sdk
  rc_is 1
  has "impediment: the remote of projects/billing-sdk has no atomic push"
  has "nothing moved and nothing is tagged"
  hasnt "pull request"
  eq "no branch moved, no tag" "$before" "$(rrefs billing-sdk)"
  git -C "$remote" config receive.advertiseAtomic true
  bugfix publish "$BWORK" --untested billing-sdk
  rc_is 0
  eq "main and the tag together" "$(rsha billing-sdk main)" "$(rsha billing-sdk v1.0.1)"
}

# AC-2: a way-down branch is never the session's: open refuses it, and the flow's own opener needs the /bugfix; a fix
# branch carrying a commit of developer is refused by the publication, which judges the merge lock again.
test_bugfix_way_down_and_merge_lock_are_the_flows() {
  merge_fixture
  promote_tools
  local w=2026-12-05-qa-fix c sha fix qa0 other="$BASE/other.$CURRENT"
  run open "$w-to-developer" billing-api --branch "fix-qa-${SHA_RC1:0:12}/login-null"
  rc_is 2
  has "never by open"
  OUT="$(cd "$R" && in_flow env CLAUDE_CODE_SESSION_ID=sess-merge bash "$R/scripts/aiwp-cmds.sh" _open-way-down \
    "$w-to-developer" billing-api --branch "fix-qa-${SHA_RC1:0:12}/login-null" --fix "$w" 2>&1)"
  RC=$?
  rc_is 1
  has "no /bugfix from this session yet"
  [ ! -e "$R/.work/clones/$w-to-developer" ]
  check "nothing created" $?
  run open "$w" billing-api --branch fix-qa/login-null
  c="$(clone billing-api "$w")"
  commit_as in_session "$c" fix.txt fixed
  fix="$(git -C "$c" rev-parse HEAD)"
  merge_gate gate "$w/billing-api" --test true
  rc_is 0
  sha="$(git -C "$c" rev-parse HEAD)"
  qa0="$(remote_sha qa)"
  rm -rf "$other"
  # shellcheck disable=SC2153 # REMOTE: the remote of the fixture, set by test-git-flow.sh
  git clone -q -b developer "$REMOTE" "$other"
  git -C "$other" merge -q --no-edit "$fix" >/dev/null 2>&1
  git -C "$other" push -q origin developer
  bugfix_order qa
  bugfix publish "$w" --untested billing-api
  rc_is 1
  has "refused: fix-qa/login-null carries 1 commit(s) of developer that qa does not have"
  eq "qa unchanged" "$qa0" "$(remote_sha qa)"
  eq "the branch stays on the remote" "$sha" "$(remote_sha refs/heads/fix-qa/login-null)"
  [ ! -e "$R/.work/merges/billing-api/.lock" ]
  check "the lock is freed after a refusal" $?
}

# A-3 of git-flow for /bugfix: inside a session only the person's /bugfix for the environment of the fix publishes it
# (a /merge, a /promote or a /bugfix of the other environment is none; outside a session it runs), and a /bugfix is no
# order to merge or to promote; a way down enters only under a /bugfix, never under a /merge.
test_bugfix_orders_never_mix() {
  bugfix_fixture
  local before c
  bugfix_ready "$BWORK" fix-qa/total-nulls "acme/billing-api:nulls.txt:- The total accepts no null line."
  before="$(rrefs acme/billing-api)"
  merge_order
  mkdir -p "$R/.history/merge-orders/promote"
  printf 'order\t%s\tqa\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >"$R/.history/merge-orders/promote/sess-merge"
  OUT="$(cd "$R" && in_flow env CLAUDE_CODE_SESSION_ID=sess-merge bash "$R/scripts/aiwp-cmds.sh" bugfix publish "$BWORK" --untested acme/billing-api 2>&1)"
  RC=$?
  rc_is 1
  has "no /bugfix from this session yet (a /merge or a /promote is no order to fix)"
  bugfix_order main
  bugfix publish "$BWORK" --untested acme/billing-api
  rc_is 1
  has "the last /bugfix was for main, not qa"
  printf 'order\t2026-01-01T00:00:00Z\tqa\n' >>"$R/.history/merge-orders/bugfix/sess-merge"
  bugfix publish "$BWORK" --untested acme/billing-api
  rc_is 1
  has "older than 12 hours"
  eq "nothing moved" "$before" "$(rrefs acme/billing-api)"
  # A /bugfix is no /promote: only the bugfix order of this session.
  rm -f "$R/.history/merge-orders/promote/sess-merge" "$R/.history/merge-orders/sess-merge"
  bugfix_order qa
  OUT="$(cd "$R" && in_flow env CLAUDE_CODE_SESSION_ID=sess-merge bash "$R/scripts/aiwp-cmds.sh" promote qa globex --untested globex/shop-web 2>&1)"
  RC=$?
  rc_is 1
  has "no /promote from this session yet"
  # Published under its /bugfix; the way down is merged only under a /bugfix, never a /merge.
  bugfix publish "$BWORK" --untested acme/billing-api
  rc_is 0
  c="$R/.work/clones/$BWORK-to-developer/acme--billing-api"
  merge_gate gate "$BWORK-to-developer/acme--billing-api" --test true
  rc_is 0
  mv "$R/.history/merge-orders/bugfix/sess-merge" "$BASE/bugfix-order.$CURRENT"
  merge_order
  merge_gate gate --merge "$BWORK-to-developer/acme--billing-api" "$(git -C "$c" rev-parse HEAD)"
  rc_is 1
  has "no /bugfix from this session yet"
  eq "developer unchanged" "$(rsha acme/billing-api developer)" "$(git -C "$R/projects/acme/billing-api" rev-parse developer)"
  mv "$BASE/bugfix-order.$CURRENT" "$R/.history/merge-orders/bugfix/sess-merge"
  merge_gate gate --merge "$BWORK-to-developer/acme--billing-api" "$(git -C "$c" rev-parse HEAD)"
  rc_is 0
  has "next: bash scripts/aiwp-cmds.sh bugfix down $BWORK"
  # Outside a session the person needs no order.
  OUT="$(cd "$R" && outside bash "$R/scripts/aiwp-cmds.sh" bugfix down "$BWORK" 2>&1)"
  RC=$?
  rc_is 0
  has "fix done"
}

# BR-24 of git-flow: the way down carries the fix only: qa moved past the fix (a commit merged there after the step
# main -> qa) before the step qa -> developer opens; that step merges the commit the first step left on qa, never the
# newer tip of qa.
test_bugfix_way_down_carries_the_fix_not_the_upper_tip() {
  bugfix_fixture
  local carried later c
  bugfix_ready "$BWORK" fix-main/total-cents "billing-sdk:cents.txt:- The total keeps its cents."
  bugfix_order main
  bugfix publish "$BWORK" --untested billing-sdk
  rc_is 0
  bugfix_step "$BWORK-to-qa"
  rc_is 0
  later="$(prod_push billing-sdk qa later.txt "- Later on qa." Fixed)"
  bugfix down "$BWORK"
  rc_is 0
  c="$R/.work/clones/$BWORK-to-developer/billing-sdk"
  [ -d "$c" ]
  check "step 2 opened" $?
  carried="$(git -C "$c" config aiwp.branch)"
  carried="${carried#fix-qa-}"
  carried="$(git -C "$c" rev-parse "${carried%%/*}^{commit}")"
  git -C "$(promote_remote billing-sdk)" merge-base --is-ancestor "$carried" "$later~1"
  check "it carries a commit the first step left on qa, before the newer one" $?
  git -C "$c" merge-base --is-ancestor "$carried" HEAD && git -C "$c" merge-base --is-ancestor "$(rsha billing-sdk v1.0.1)" HEAD
  check "the fix carried down" $?
  ! git -C "$c" merge-base --is-ancestor "$later" HEAD
  check "the newer commit of qa stays out" $?
}

# W-4 and W-2 of git-flow: with main and qa protected on the server, /bugfix main publishes through a pull request
# from bugfix-main/<tag> (gh stubbed by AIWP_GH), tags nothing until its merge, and after it tags main on the tree
# judged and deletes that branch (its sha in the log first); its way down into qa does the same through
# bugfix-qa/<step>, and the fix ends with no work branch left.
test_bugfix_protected_main_and_qa_go_through_pull_requests() {
  bugfix_fixture
  local remote main0 head merged step c sha qa0
  remote="$(promote_remote billing-sdk)"
  # shellcheck disable=SC2016  # the stub's own expansions, made when it runs
  printf '#!/usr/bin/env bash\necho "gh $*" >>"%s/gh.log"\necho https://example.com/acme/billing-sdk/pull/$(( $(wc -l <"%s/gh.log") ))\n' \
    "$BASE" "$BASE" >"$BASE/gh.sh"
  chmod +x "$BASE/gh.sh"
  : >"$BASE/gh.log"
  export AIWP_GH="$BASE/gh.sh"
  bugfix_ready "$BWORK" fix-main/total-cents "billing-sdk:cents.txt:- The total keeps its cents."
  prod_refuse billing-sdk "refs/heads/main|refs/heads/qa"
  main0="$(rsha billing-sdk main)"
  bugfix_order main
  bugfix publish "$BWORK" --untested billing-sdk
  rc_is 1
  has "pull request https://example.com/acme/billing-sdk/pull/1 opened from bugfix-main/v1.0.1"
  grep -q "pr create --base main --head bugfix-main/v1.0.1" "$BASE/gh.log"
  check "gh opened the pull request of the fix" $?
  eq "main unchanged" "$main0" "$(rsha billing-sdk main)"
  eq "nothing tagged" none "$(rsha billing-sdk v1.0.1)"
  bugfix publish "$BWORK" --untested billing-sdk
  rc_is 1
  has "waits for its merge"
  eq "no second pull request" 1 "$(grep -c 'pr create' "$BASE/gh.log")"
  # The person merges it on the server: a merge commit of the tree of the version commit.
  head="$(rsha billing-sdk refs/heads/bugfix-main/v1.0.1)"
  merged="$(git -C "$remote" commit-tree "$head^{tree}" -p main -p "$head" -m "Merge pull request 1")"
  git -C "$remote" update-ref refs/heads/main "$merged"
  bugfix publish "$BWORK" --untested billing-sdk
  rc_is 0
  has "published: projects/billing-sdk: main at ${merged:0:12}, tagged v1.0.1"
  eq "the tag on main after the merge" "$merged" "$(rsha billing-sdk v1.0.1)"
  eq "on the tree judged" "$(git -C "$remote" rev-parse "$head^{tree}")" "$(git -C "$remote" rev-parse "v1.0.1^{tree}")"
  has "deleted from the remote: bugfix-main/v1.0.1"
  eq "the pull request branch left the remote" none "$(rsha billing-sdk refs/heads/bugfix-main/v1.0.1)"
  grep -q "recorded	done	branch=bugfix-main/v1.0.1 tip=$head" "$R/.work/merges/billing-sdk/fix-main_total-cents.log"
  check "its sha recorded before it left" $?
  has "fix not done: 1 way-down step(s) left"
  # The way down into the protected qa: the gate opens the pull request of the step.
  c="$R/.work/clones/$BWORK-to-qa/billing-sdk"
  step="$(git -C "$c" config aiwp.branch)"
  qa0="$(rsha billing-sdk qa)"
  bugfix_step "$BWORK-to-qa"
  rc_is 1
  [[ "$STEP_OUT" == *"opened from bugfix-qa/${step//\//-}"* ]]
  check "the step goes through a pull request" $?
  eq "qa unchanged" "$qa0" "$(rsha billing-sdk qa)"
  sha="$(git -C "$c" rev-parse HEAD)"
  merge_gate gate --merge "$BWORK-to-qa/billing-sdk" "$sha"
  rc_is 1
  has "waits for its merge"
  head="$(rsha billing-sdk "refs/heads/bugfix-qa/${step//\//-}")"
  eq "the pull request carries the judged step" "$sha" "$head"
  merged="$(git -C "$remote" commit-tree "$head^{tree}" -p qa -p "$head" -m "Merge pull request 2")"
  git -C "$remote" update-ref refs/heads/qa "$merged"
  merge_gate gate --merge "$BWORK-to-qa/billing-sdk" "$sha"
  rc_is 0
  has "pull request merged: bugfix-qa/${step//\//-} into qa"
  has "closing check: passed"
  eq "the step's pull request branch left the remote" none "$(rsha billing-sdk "refs/heads/bugfix-qa/${step//\//-}")"
  bugfix down "$BWORK"
  rc_is 0
  bugfix_step "$BWORK-to-developer"
  rc_is 0
  bugfix down "$BWORK"
  rc_is 0
  has "fix done: fix-main/total-cents"
  bugfix_in billing-sdk "$merged" developer && bugfix_in billing-sdk main qa
  check "main in qa in developer" $?
  eq "no work branch left" "" "$(bugfix_work_heads billing-sdk)"
  export AIWP_GH=false
  prod_refuse billing-sdk
}

# W-18 of git-flow: with qa protected on the server, the way down of /bugfix main into qa goes through a pull request
# the person merges by squash (one parent, qa before; the tree of the step the gate judged): the step counts as done,
# the next one carries that squash into developer, and the fix ends with its closing check passed.
test_bugfix_way_down_accepts_a_squash_merge() {
  bugfix_fixture
  local remote head squash step c sha qa0
  remote="$(promote_remote billing-sdk)"
  # shellcheck disable=SC2016  # the stub's own expansions, made when it runs
  printf '#!/usr/bin/env bash\necho "gh $*" >>"%s/gh.log"\necho https://example.com/acme/billing-sdk/pull/$(( $(wc -l <"%s/gh.log") ))\n' \
    "$BASE" "$BASE" >"$BASE/gh.sh"
  chmod +x "$BASE/gh.sh"
  : >"$BASE/gh.log"
  export AIWP_GH="$BASE/gh.sh"
  bugfix_ready "$BWORK" fix-main/total-cents "billing-sdk:cents.txt:- The total keeps its cents."
  prod_refuse billing-sdk "refs/heads/qa"
  bugfix_order main
  bugfix publish "$BWORK" --untested billing-sdk
  rc_is 0
  has "fix not done: 1 way-down step(s) left"
  c="$R/.work/clones/$BWORK-to-qa/billing-sdk"
  step="$(git -C "$c" config aiwp.branch)"
  qa0="$(rsha billing-sdk qa)"
  bugfix_step "$BWORK-to-qa"
  rc_is 1
  [[ "$STEP_OUT" == *"opened from bugfix-qa/${step//\//-}"* ]]
  check "the step goes through a pull request" $?
  sha="$(git -C "$c" rev-parse HEAD)"
  head="$(rsha billing-sdk "refs/heads/bugfix-qa/${step//\//-}")"
  # The person merges it on the server by squash: one commit on qa with the tree of the step, qa its only parent.
  squash="$(git -C "$remote" commit-tree "$head^{tree}" -p "$qa0" -m "Way down (#1)")"
  git -C "$remote" update-ref refs/heads/qa "$squash"
  merge_gate gate --merge "$BWORK-to-qa/billing-sdk" "$sha"
  rc_is 0
  has "pull request merged: bugfix-qa/${step//\//-} into qa at ${squash:0:12}"
  has "closing check: passed"
  hasnt "attention: way down pending: main is not in qa"
  bugfix down "$BWORK"
  rc_is 0
  hasnt "the way down of v1.0.1 into qa"
  has "into developer"
  [ -d "$R/.work/clones/$BWORK-to-developer/billing-sdk" ]
  check "the next step opens toward developer" $?
  git -C "$R/.work/clones/$BWORK-to-developer/billing-sdk" merge-base --is-ancestor "$squash" HEAD
  check "it carries the squash qa took" $?
  bugfix_step "$BWORK-to-developer"
  rc_is 0
  bugfix down "$BWORK"
  rc_is 0
  has "closing check: passed"
  has "fix done: fix-main/total-cents"
  bugfix_in billing-sdk qa developer
  check "qa in developer" $?
  eq "no work branch left" "" "$(bugfix_work_heads billing-sdk)"
  export AIWP_GH=false
  prod_refuse billing-sdk
}
