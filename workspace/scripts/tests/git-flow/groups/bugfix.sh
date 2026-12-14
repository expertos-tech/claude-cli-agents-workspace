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
# The scenario shared with the maintenance's flow rehearsal (AC-13 of bugfix-migration).
# shellcheck source=/dev/null
. "$HERE/migration-parity.sh"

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
  bugfix_custom
}
# custom/ as a git repo with a bare remote of the test, where open of a fix keeps its migration records
# (custom/migration/, scripts/flow-migration.py); promote_custom adds its requests to it.
bugfix_custom() {
  local custom="$R/custom"
  mkdir -p "$custom"
  git init -q -b main "$custom"
  git init -q --bare -b main "$BASE/custom.$CURRENT.git"
  printf '# custom\n' >"$custom/README.md"
  git -C "$custom" add -A
  git -C "$custom" commit -q -m "custom"
  git -C "$custom" remote add origin "$BASE/custom.$CURRENT.git"
  git -C "$custom" push -q -u origin main
}

# aiwp-cmds.sh bugfix as the session runs it (the gate's session, so one /bugfix covers both); output in OUT, status
# in RC.
bugfix() {
  OUT="$(cd "$R" && in_flow env CLAUDE_CODE_SESSION_ID=sess-merge bash "$R/scripts/aiwp-cmds.sh" bugfix "$@" 2>&1)"
  RC=$?
}
# The person's order in that session, as the UserPromptSubmit hook records it: merge, the /bugfix --merge that
# publishes, takes down and closes the fix (with a work: /bugfix --merge <work>), or qa or main, the /bugfix qa|main
# that only opens and works it.
bugfix_order() { # merge|qa|main, [work]
  mkdir -p "$R/.history/merge-orders/bugfix"
  printf 'order\t%s\t%s%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "${1:-merge}" "${2:+$'\t'$2}" \
    >>"$R/.history/merge-orders/bugfix/sess-merge"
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
# The Unreleased section of the CHANGELOG.md of a branch of a repo's remote, its heading left out.
bugfix_unreleased() { rshow "$1" "$2" CHANGELOG.md | awk '/^## / { n++; next } n == 1'; }
# The subject of an annotated tag of a repo's remote, and its type.
bugfix_tag_message() {
  [ "$(git -C "$(promote_remote "$1")" cat-file -t "refs/tags/$2" 2>/dev/null)" = tag ] || { echo "not annotated"; return; }
  git -C "$(promote_remote "$1")" tag -l --format='%(contents:subject)' "$2"
}
# The way down field of the state of a repo (scripts/aiwp-project-state.sh --porcelain, field 12) after a fetch of
# projects/<repo>: no, yes or -.
bugfix_state_down() {
  git -C "$R/projects/$1" fetch -q --tags origin
  (cd "$R" && bash scripts/aiwp-project-state.sh --porcelain "$1" | cut -f12)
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
  bugfix_order merge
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
  # BR-6 of bugfix-flow: qa (v1.1.0-rc.1, another version than the fix's) takes its next rc, the cycle renamed with
  # the fix in it; developer keeps its Unreleased and gets that candidate and the patch below it.
  eq "developer keeps its Unreleased, gets the new candidate and the patch below it" \
    "## [Unreleased]|## [1.1.0-rc.2]|## [1.0.1]|## [1.0.0]" \
    "$(rshow billing-sdk developer CHANGELOG.md | grep '^## ' | sed 's/ - .*//' | tr '\n' '|' | sed 's/|$//')"
  eq "developer keeps its own work" 1 "$(rshow billing-sdk developer CHANGELOG.md | grep -c 'Streams the invoices')"
  eq "qa: the new candidate above the patch" "## [Unreleased]|## [1.1.0-rc.2]|## [1.0.1]|## [1.0.0]" \
    "$(rshow acme/billing-api qa CHANGELOG.md | grep '^## ' | sed 's/ - .*//' | tr '\n' '|' | sed 's/|$//')"
  for repo in billing-sdk acme/billing-api; do
    bugfix_in "$repo" "$(rsha "$repo" v1.1.0-rc.2)" qa && bugfix_in "$repo" "$(rsha "$repo" down/v1.1.0-rc.2)" developer
    check "$repo: qa's new candidate and developer's descent tag" $?
  done
  eq "the order is spent" fixed "$(tail -n 1 "$R/.history/merge-orders/bugfix/sess-merge" | cut -f1)"
  bugfix down "$BWORK"
  rc_is 1
  has "the last /bugfix already ended in a fix"
}

# AC-8 (qa): /bugfix qa makes a new candidate on qa, the next patch of the version qa holds as its rc.1 (BR-5 of
# bugfix-flow: v1.1.0-rc.1 gives v1.1.1-rc.1; the tag's message names what it patches), then goes down to developer,
# whose Unreleased stays on top, gets the fix's entry in its Fixed (BR-9) and the descent tag (BR-7).
test_bugfix_qa_makes_a_new_candidate_and_goes_down() {
  bugfix_fixture
  local v rc1
  rc1="$(rsha acme/billing-api v1.1.0-rc.1)"
  bugfix_ready "$BWORK" fix-qa/total-nulls "acme/billing-api:nulls.txt:- The total accepts no null line."
  eq "the fix starts from the last version of qa" "$rc1" "$(git -C "$R/.work/clones/$BWORK/acme--billing-api" rev-parse HEAD~1)"
  # BR-5 of index-json part 3: /bugfix moves no request, not even one in dev whose code the fix takes to qa.
  promote_custom "nulls acme/billing-api=$(git -C "$R/.work/clones/$BWORK/acme--billing-api" rev-parse HEAD)"
  bugfix_order merge
  bugfix publish "$BWORK" --test "acme/billing-api=test -f nulls.txt"
  rc_is 0
  v="$(rsha acme/billing-api v1.1.1-rc.1)"
  eq "qa at the new candidate" "$v" "$(rsha acme/billing-api qa)"
  eq "its message says what it patches" "v1.1.1-rc.1: a patch of v1.1.0-rc.1" "$(bugfix_tag_message acme/billing-api v1.1.1-rc.1)"
  eq "main untouched" "$(rsha acme/billing-api v1.0.0)" "$(rsha acme/billing-api main)"
  eq "qa: the fix's candidate above rc.1" "## [Unreleased]|## [1.1.1-rc.1]|## [1.1.0-rc.1]|## [1.0.0]" \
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
  eq "developer: its Unreleased on top, the fix's candidate below it" "## [Unreleased]|## [1.1.1-rc.1]|## [1.1.0-rc.1]|## [1.0.0]" \
    "$(rshow acme/billing-api developer CHANGELOG.md | grep '^## ' | sed 's/ - .*//' | tr '\n' '|' | sed 's/|$//')"
  eq "developer keeps its entry" 1 "$(rshow acme/billing-api developer CHANGELOG.md | grep -c 'Invoices by e-mail')"
  # AC-7 (BR-9): the fix's entry enters Fixed of developer's Unreleased; its section stays in its version's place.
  eq "developer: the fix in Fixed of its Unreleased" "### Fixed|- The total accepts no null line." \
    "$(bugfix_unreleased acme/billing-api developer | grep -e '^### Fixed' -e 'null line' | tr '\n' '|' | sed 's/|$//')"
  # BR-7: developer gets the descent tag of the fix's candidate, never a version tag of its own.
  eq "the descent tag on developer" "$(rsha acme/billing-api developer)" "$(rsha acme/billing-api down/v1.1.1-rc.1)"
  eq "its message" "down/v1.1.1-rc.1: the way down of v1.1.1-rc.1 into developer" "$(bugfix_tag_message acme/billing-api down/v1.1.1-rc.1)"
  eq "no way down pending" no "$(bugfix_state_down acme/billing-api)"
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
  bugfix_order merge
  bugfix publish "$BWORK" --untested acme/billing-api
  rc_is 1
  has "conflict: the way down of v1.1.1-rc.1 into developer"
  has "login.txt"
  has "stopped: a conflict of the way down to adapt in its clone"
  # AC-13 (BR-15): an adapted way down asks no review, only the build and the tests of the difference of the step.
  has "gate --merge (no review: a way down has none)"
  hasnt "the review"
  eq "qa published before the way down" "$(rsha acme/billing-api v1.1.1-rc.1)" "$(rsha acme/billing-api qa)"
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
  [[ "$STEP_OUT" == *"next: no review (a way down has none, even with a conflict adapted)"* ]]
  check "AC-13: the gate's phase 1 of the adapted step asks no review" $?
  [[ "$STEP_OUT" != *"review the audit"* ]]
  check "AC-13: no review of the step" $?
  bugfix down "$BWORK"
  rc_is 0
  has "fix done"
  eq "developer holds the adapted file" "passkey|the code expires" "$(rshow acme/billing-api developer login.txt | tr '\n' '|' | sed 's/|$//')"
  eq "developer keeps its entry" 1 "$(rshow acme/billing-api developer CHANGELOG.md | grep -c 'Login with a passkey')"
  # BR-9 of bugfix-flow: the fix's entry in Fixed of developer's Unreleased, and in its own section below.
  eq "the fix's entry in Unreleased and in its section" 2 \
    "$(rshow acme/billing-api developer CHANGELOG.md | grep -c 'one-time code expires')"
  eq "in Unreleased" 1 "$(bugfix_unreleased acme/billing-api developer | grep -c 'one-time code expires')"
}

# AC-9: interrupted after each step of the fix and of its way down, then run again: it goes on, with no tag
# duplicated, no branch created twice, no version changed twice; a state no step matches stops.
test_bugfix_resumes_after_each_step() {
  bugfix_fixture
  local remote v tagobj step1 other="$BASE/other.$CURRENT"
  remote="$(promote_remote billing-sdk)"
  bugfix_ready "$BWORK" fix-main/total-cents "billing-sdk:cents.txt:- The total keeps its cents."
  bugfix_order merge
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

# AC-1 of bugfix-flow (BR-2): a remote that takes no atomic push gets the destination and the tag of a fix one ref at
# a time, the destination first, each checked on the remote; a stop after the destination is completed by the same
# publish, which pushes only the tag. AC-2, a remote that takes atomic pushes, is every other scenario here.
test_bugfix_no_atomic_push_one_ref_at_a_time() {
  bugfix_fixture
  local remote main0 main1
  remote="$(promote_remote billing-sdk)"
  bugfix_ready "$BWORK" fix-main/total-cents "billing-sdk:cents.txt:- The total keeps its cents."
  main0="$(rsha billing-sdk main)"
  git -C "$remote" config receive.advertiseAtomic false
  prod_refuse billing-sdk "refs/tags/*"
  bugfix_order merge
  bugfix publish "$BWORK" --untested billing-sdk
  rc_is 1
  has "no atomic push: the remote of projects/billing-sdk takes none"
  has "pushed refs/heads/main"
  has "stopped after 1 of 2 refs"
  has "the same command (bugfix publish $BWORK) pushes the rest"
  hasnt "pull request"
  main1="$(rsha billing-sdk main)"
  [ "$main1" != "$main0" ]
  check "main first, on its own" $?
  eq "no tag yet" none "$(rsha billing-sdk v1.0.1)"
  prod_refuse billing-sdk
  bugfix publish "$BWORK" --untested billing-sdk
  rc_is 0
  has "pushed refs/tags/v1.0.1"
  hasnt "pushed refs/heads/main"
  eq "main not moved again" "$main1" "$(rsha billing-sdk main)"
  eq "the tag on main" "$main1" "$(rsha billing-sdk v1.0.1)"
  git -C "$remote" config receive.advertiseAtomic true
}

# BR-2 of bugfix-flow, in the push itself (scripts/lib/flow-commit.sh push_refs): on a remote with no atomic push, the
# branches go before the tags whatever their order; a ref already at its object is skipped; a tag at another object
# or a branch moved elsewhere stops it before anything moves.
test_bugfix_push_refs_one_by_one_stops_before_moving() {
  fixture
  local src="$BASE/push.$CURRENT" bare="$BASE/push.$CURRENT.git" a b c tagc other out rc
  rm -rf "$src" "$bare"
  git init -q --bare "$bare"
  git -C "$bare" config receive.advertiseAtomic false
  git init -q -b main "$src"
  git -C "$src" remote add origin "$bare"
  git -C "$src" commit -q --allow-empty -m a && a="$(git -C "$src" rev-parse HEAD)"
  git -C "$src" commit -q --allow-empty -m b && b="$(git -C "$src" rev-parse HEAD)"
  git -C "$src" commit -q --allow-empty -m c && c="$(git -C "$src" rev-parse HEAD)"
  git -C "$src" push -q origin "$a:refs/heads/main"
  git -C "$src" tag -a -m v2 v2 "$c" && tagc="$(git -C "$src" rev-parse v2)"
  git -C "$src" tag -a -m other other "$b" && other="$(git -C "$src" rev-parse other)"
  pushed() { # specs...
    # shellcheck source=/dev/null
    out="$(root="$BASE" && . "$SCRIPTS/lib/flow-merge.sh" && . "$SCRIPTS/lib/flow-commit.sh" &&
      push_refs "$src" "$@" 2>&1)"
    rc=$?
  }
  # 1. A tag at another object on the remote: nothing moves, main included.
  git -C "$src" push -q origin "$other:refs/tags/v2"
  pushed "$tagc:refs/tags/v2" "$c:refs/heads/main"
  eq "stopped, rc 1" 1 "$rc"
  case "$out" in *"refs/tags/v2 is on the remote at ${other:0:12}"*"nothing moved"*) check "the tag named" 0 ;; *) check "the tag named: $out" 1 ;; esac
  eq "main not moved" "$a" "$(git -C "$bare" rev-parse main)"
  git -C "$bare" update-ref -d refs/tags/v2
  # 2. A branch moved elsewhere (not an ancestor of its commit), after one that could move: nothing moves.
  git -C "$src" push -q origin "$c:refs/heads/side"
  pushed "$c:refs/heads/main" "$b:refs/heads/side" "$tagc:refs/tags/v2"
  eq "stopped, rc 1" 1 "$rc"
  eq "main not moved" "$a" "$(git -C "$bare" rev-parse main)"
  eq "no tag" "" "$(git -C "$bare" tag --list v2)"
  git -C "$bare" update-ref -d refs/heads/side
  # 3. The tag given first still goes after main; then a rerun skips both.
  pushed "$tagc:refs/tags/v2" "$c:refs/heads/main"
  eq "pushed, rc 0" 0 "$rc"
  case "$out" in *"pushed refs/heads/main"*"pushed refs/tags/v2"*) check "main before the tag" 0 ;; *) check "main before the tag: $out" 1 ;; esac
  eq "main on the remote" "$c" "$(git -C "$bare" rev-parse main)"
  eq "the tag object on the remote" "$tagc" "$(git -C "$bare" rev-parse refs/tags/v2)"
  pushed "$tagc:refs/tags/v2" "$c:refs/heads/main"
  eq "again, rc 0" 0 "$rc"
  case "$out" in *"skip refs/heads/main"*"skip refs/tags/v2"*) check "both skipped" 0 ;; *) check "both skipped: $out" 1 ;; esac
  rm -rf "$src" "$bare"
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
  bugfix_order qa
  OUT="$(cd "$R" && in_flow env CLAUDE_CODE_SESSION_ID=sess-merge bash "$R/scripts/aiwp-cmds.sh" _open-way-down \
    "$w-to-developer" billing-api --branch "fix-qa-${SHA_RC1:0:12}/login-null" --fix "$w" 2>&1)"
  RC=$?
  rc_is 1
  has "the last /bugfix was for qa, which only opens and works the fix"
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
  bugfix_order merge
  bugfix publish "$w" --untested billing-api
  rc_is 1
  has "refused: fix-qa/login-null carries 1 commit(s) of developer that qa does not have"
  eq "qa unchanged" "$qa0" "$(remote_sha qa)"
  eq "the branch stays on the remote" "$sha" "$(remote_sha refs/heads/fix-qa/login-null)"
  [ ! -e "$R/.work/merges/billing-api/.lock" ]
  check "the lock is freed after a refusal" $?
}

# A-3 of git-flow for /bugfix, BR-14 of bugfix-flow: inside a session only the person's /bugfix --merge publishes a
# fix (a /merge, a /promote, a /bugfix qa or main, which only open and work it, an expired one or one naming another
# work are none; outside a session it runs), and a /bugfix is no order to merge or to promote; a way down is opened
# and enters only under a /bugfix --merge, never under a /merge or a /bugfix qa.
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
  has "offer /bugfix --merge $BWORK"
  # The /bugfix qa that opened the fix only opens and works it: no publication, no way down under it.
  bugfix_order qa
  bugfix publish "$BWORK" --untested acme/billing-api
  rc_is 1
  has "the last /bugfix was for qa, which only opens and works the fix"
  has "need the person's /bugfix --merge $BWORK"
  bugfix down "$BWORK"
  rc_is 1
  has "no fix of $BWORK published"
  bugfix_order main
  bugfix publish "$BWORK" --untested acme/billing-api
  rc_is 1
  has "the last /bugfix was for main, which only opens and works the fix"
  bugfix_order merge 2026-12-05-other-fix
  bugfix publish "$BWORK" --untested acme/billing-api
  rc_is 1
  has "the last /bugfix --merge named 2026-12-05-other-fix, not $BWORK"
  printf 'order\t2026-01-01T00:00:00Z\tmerge\n' >>"$R/.history/merge-orders/bugfix/sess-merge"
  bugfix publish "$BWORK" --untested acme/billing-api
  rc_is 1
  has "older than 12 hours"
  printf 'order\t%s\ttext\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >>"$R/.history/merge-orders/bugfix/sess-merge"
  bugfix publish "$BWORK" --untested acme/billing-api
  rc_is 1
  has "the last /bugfix was for text, not --merge"
  eq "nothing moved" "$before" "$(rrefs acme/billing-api)"
  # A /bugfix is no /promote: only the bugfix order of this session.
  rm -f "$R/.history/merge-orders/promote/sess-merge" "$R/.history/merge-orders/sess-merge"
  bugfix_order merge "$BWORK"
  OUT="$(cd "$R" && in_flow env CLAUDE_CODE_SESSION_ID=sess-merge bash "$R/scripts/aiwp-cmds.sh" promote qa globex --untested globex/shop-web 2>&1)"
  RC=$?
  rc_is 1
  has "no /promote from this session yet"
  # Published under the /bugfix --merge of its work; the way down is merged only under it, never a /merge nor a
  # /bugfix qa.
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
  bugfix_order qa
  merge_gate gate --merge "$BWORK-to-developer/acme--billing-api" "$(git -C "$c" rev-parse HEAD)"
  rc_is 1
  has "the last /bugfix was for qa, which only opens and works the fix"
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
  bugfix_order merge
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
  bugfix_order merge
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
  bugfix_order merge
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
  # BR-8 of bugfix-flow: the squash keeps no ancestry, so the gate leaves the descent tag of the version the step
  # carries on the commit qa took; the way down is read from it, never from the content.
  has "tagged: down/v1.0.1 on qa at ${squash:0:12}"
  eq "the descent tag on the squash" "$squash" "$(rsha billing-sdk down/v1.0.1)"
  eq "annotated, naming the squash" "down/v1.0.1: the way down of v1.0.1 into qa, its pull request merged by a squash" \
    "$(bugfix_tag_message billing-sdk down/v1.0.1)"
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
  eq "no way down pending after the fix (the qa's repro)" no "$(bugfix_state_down billing-sdk)"
  eq "no work branch left" "" "$(bugfix_work_heads billing-sdk)"
  export AIWP_GH=false
  prod_refuse billing-sdk
}

# BR-7, BR-8 of bugfix-flow with a closed cycle (qa at v1.0.0, main's version) and a protected qa: the way down of the
# main fix v1.0.1 into qa is a fast-forward, merged by a squash, which gets down/v1.0.1; the step into developer
# carries the same version, so that tag, held by the squash developer now holds, is kept as its own (never made again)
# and the fix ends with no way down pending.
test_bugfix_closed_cycle_squash_keeps_the_descent_tag_below() {
  fixture
  promote_fixture
  merge_tools
  bugfix_custom
  local remote head squash step c sha qa0 before
  remote="$(promote_remote billing-sdk)"
  # developer with work of its own, so its step is a merge (a fast-forward would take the squash, and its tag, as is).
  prod_push billing-sdk developer next.txt "- Streams the invoices." >/dev/null
  git -C "$R/projects/billing-sdk" pull -q --ff-only origin developer
  eq "a closed cycle: qa at main's version" "$(rsha billing-sdk v1.0.0)" "$(rsha billing-sdk qa)"
  # shellcheck disable=SC2016  # the stub's own expansions, made when it runs
  printf '#!/usr/bin/env bash\necho "gh $*" >>"%s/gh.log"\necho https://example.com/acme/billing-sdk/pull/1\n' "$BASE" >"$BASE/gh.sh"
  chmod +x "$BASE/gh.sh"
  : >"$BASE/gh.log"
  export AIWP_GH="$BASE/gh.sh"
  bugfix_ready "$BWORK" fix-main/total-cents "billing-sdk:cents.txt:- The total keeps its cents."
  prod_refuse billing-sdk "refs/heads/qa"
  bugfix_order merge
  bugfix publish "$BWORK" --untested billing-sdk
  rc_is 0
  has "version: the way down into qa: fast-forward"
  c="$R/.work/clones/$BWORK-to-qa/billing-sdk"
  step="$(git -C "$c" config aiwp.branch)"
  qa0="$(rsha billing-sdk qa)"
  bugfix_step "$BWORK-to-qa"
  rc_is 1
  sha="$(git -C "$c" rev-parse HEAD)"
  head="$(rsha billing-sdk "refs/heads/bugfix-qa/${step//\//-}")"
  squash="$(git -C "$remote" commit-tree "$head^{tree}" -p "$qa0" -m "Way down (#1)")"
  git -C "$remote" update-ref refs/heads/qa "$squash"
  merge_gate gate --merge "$BWORK-to-qa/billing-sdk" "$sha"
  rc_is 0
  has "tagged: down/v1.0.1 on qa at ${squash:0:12}"
  hasnt "homologation: restarts"
  bugfix down "$BWORK"
  rc_is 0
  has "into developer"
  before="$(bugfix_tags billing-sdk)"
  bugfix_step "$BWORK-to-developer"
  rc_is 0
  [[ "$STEP_OUT" == *"kept: down/v1.0.1 on ${squash:0:12}"* ]]
  check "the descent tag of the squash kept as the step's own" $?
  eq "no tag made" "$before" "$(bugfix_tags billing-sdk)"
  eq "down/v1.0.1 stays on the squash" "$squash" "$(rsha billing-sdk down/v1.0.1)"
  bugfix_in billing-sdk "$squash" developer
  check "developer holds the squash" $?
  [ "$(rsha billing-sdk developer)" != "$squash" ]
  check "by a merge of its own" $?
  bugfix down "$BWORK"
  rc_is 0
  has "fix done: fix-main/total-cents"
  eq "no way down pending" no "$(bugfix_state_down billing-sdk)"
  eq "no work branch left" "" "$(bugfix_work_heads billing-sdk)"
  export AIWP_GH=false
  prod_refuse billing-sdk
}

# ----- The versions of the end of a fix (bugfix-flow step 3): the patch, the way down's versions, the descent tag ----

# A candidate published on qa of a repo's remote by another route: a commit releasing <label> in CHANGELOG.md, its
# annotated tag v<label>, then taken down to developer (prod_down), so no way down is pending.
bugfix_qa_candidate() { # repo, label
  local other="$BASE/other.$CURRENT"
  rm -rf "$other"
  git clone -q -b qa "$(promote_remote "$1")" "$other"
  printf 'waits\n' >"$other/retry.txt"
  python3 - "$other/CHANGELOG.md" "$2" <<'PYTHON'
import sys
path, label = sys.argv[1:]
text = open(path, encoding='utf-8').read()
text = text.replace('## [Unreleased]\n', f'## [Unreleased]\n\n## [{label}] - 2026-12-01\n\n### Fixed\n\n- The retry waits.\n', 1)
open(path, 'w', encoding='utf-8').write(text)
PYTHON
  git -C "$other" add -A
  git -C "$other" commit -q -m "chore(release): v$2"
  git -C "$other" tag -a -m "v$2" "v$2"
  git -C "$other" push -q origin qa "v$2"
  prod_down "$1"
}
# A pre-receive hook of the remote of a repo that logs each push: its ref lines, then a line "---".
bugfix_push_log() { # repo
  local hook
  hook="$(promote_remote "$1")/hooks/pre-receive"
  # shellcheck disable=SC2016  # the hook's own expansions, made when it runs
  printf '#!/usr/bin/env bash\n{ cat; echo ---; } >>"%s"\nexit 0\n' "$BASE/pushes.$CURRENT.log" >"$hook"
  chmod +x "$hook"
  : >"$BASE/pushes.$CURRENT.log"
}
# Succeeds when one push of the log of bugfix_push_log held every ref given.
bugfix_one_push() { # ref...
  awk -v want="$*" 'BEGIN { n = split(want, w, " ") }
    $0 == "---" { ok = 1; for (i = 1; i <= n; i++) if (!(w[i] in seen)) ok = 0; if (ok) found = 1; delete seen; next }
    { seen[$3] = 1 }
    END { exit !found }' "$BASE/pushes.$CURRENT.log"
}
# The tags of a repo's remote, sorted, on one line.
bugfix_tags() { git -C "$(promote_remote "$1")" tag -l | sort | tr '\n' ' ' | sed 's/ $//'; }

# AC-6 (BR-5), AC-15: a fix of qa of two repos, each with qa at v1.1.0-rc.1: nothing of its end before the
# publication (no tag, no version, no way down pending); then every repo gets v1.1.1-rc.1, the next patch as its rc.1,
# its annotated tag saying what it patches; no descent tag before the way down.
test_bugfix_qa_fix_numbers_each_repo_from_its_qa() {
  bugfix_fixture
  local repo before
  bugfix_ready "$BWORK" fix-qa/total-nulls "billing-sdk:nulls.txt:- The SDK skips null lines." \
    "acme/billing-api:nulls.txt:- The total accepts no null line."
  for repo in billing-sdk acme/billing-api; do
    eq "$repo: no candidate before the publication" none "$(rsha "$repo" v1.1.1-rc.1)"
    eq "$repo: no descent tag" "" "$(git -C "$(promote_remote "$repo")" tag -l 'down/*')"
    eq "$repo: no way down pending while the fix is open" no "$(bugfix_state_down "$repo")"
  done
  # AC-15 (BR-13): the /bugfix qa that opened the fix publishes nothing: no tag, no version, no way down pending.
  bugfix_order qa
  before="$(rrefs billing-sdk) | $(rrefs acme/billing-api)"
  bugfix publish "$BWORK" --untested billing-sdk --untested acme/billing-api
  rc_is 1
  has "only opens and works the fix"
  eq "no tag, no branch moved before the /bugfix --merge" "$before" "$(rrefs billing-sdk) | $(rrefs acme/billing-api)"
  for repo in billing-sdk acme/billing-api; do
    eq "$repo: still no way down pending" no "$(bugfix_state_down "$repo")"
  done
  eq "no version made" "" "$(cat "$R"/.work/merges/*/fix-qa_total-nulls.log 2>/dev/null | grep '	version	' || true)"
  bugfix_order merge
  bugfix plan "$BWORK"
  rc_is 0
  has "projects/billing-sdk: publish v1.1.1-rc.1 on qa"
  has "projects/acme/billing-api: publish v1.1.1-rc.1 on qa"
  has "(v1.1.1-rc.1: a patch of v1.1.0-rc.1)"
  bugfix publish "$BWORK" --untested billing-sdk --untested acme/billing-api
  rc_is 0
  for repo in billing-sdk acme/billing-api; do
    eq "$repo: qa at v1.1.1-rc.1" "$(rsha "$repo" v1.1.1-rc.1)" "$(rsha "$repo" qa)"
    eq "$repo: annotated, saying what it patches" "v1.1.1-rc.1: a patch of v1.1.0-rc.1" \
      "$(bugfix_tag_message "$repo" v1.1.1-rc.1)"
    eq "$repo: no descent tag before the way down" "" "$(git -C "$(promote_remote "$repo")" tag -l 'down/*')"
  done
}

# AC-5 (BR-6, BR-7): main v1.0.0 and qa at v1.0.1-rc.3: the fix of main is v1.0.1 (a candidate never blocks a final);
# its way down into qa makes v1.0.2-rc.1 (the next free patch), the CHANGELOG.md of the merge topped by it and its tag,
# naming the fix, pushed by the gate with qa; developer gets only down/v1.0.2-rc.1, in the same push as developer.
test_bugfix_main_fix_gives_qa_a_new_candidate_and_developer_its_descent() {
  fixture
  promote_fixture
  merge_tools
  bugfix_custom
  bugfix_qa_candidate billing-sdk 1.0.1-rc.3
  local before
  bugfix_ready "$BWORK" fix-main/total-cents "billing-sdk:cents.txt:- The total keeps its cents."
  bugfix_order merge
  bugfix publish "$BWORK" --untested billing-sdk
  rc_is 0
  eq "main at v1.0.1" "$(rsha billing-sdk v1.0.1)" "$(rsha billing-sdk main)"
  eq "its message" "v1.0.1: a patch of v1.0.0" "$(bugfix_tag_message billing-sdk v1.0.1)"
  has "version: the way down into qa: tag (v1.0.2-rc.1: includes the fix v1.0.1)"
  eq "no candidate before the gate's merge" none "$(rsha billing-sdk v1.0.2-rc.1)"
  bugfix_step "$BWORK-to-qa"
  rc_is 0
  [[ "$STEP_OUT" == *"tagged: v1.0.2-rc.1 on qa"* ]]
  check "the gate tags qa" $?
  [[ "$STEP_OUT" == *"homologation: restarts on v1.0.2-rc.1"* ]]
  check "BR-6: the homologation restarts on the new candidate" $?
  eq "qa at its new candidate" "$(rsha billing-sdk qa)" "$(rsha billing-sdk v1.0.2-rc.1)"
  eq "annotated, naming the fix" "v1.0.2-rc.1: includes the fix v1.0.1" "$(bugfix_tag_message billing-sdk v1.0.2-rc.1)"
  eq "qa: its candidate renamed on top, the fix's entry in it" "## [1.0.2-rc.1]|- The total keeps its cents." \
    "$(rshow billing-sdk qa CHANGELOG.md | awk '/^## / { n++ } n == 2' | grep -e '^## ' -e 'cents' | sed 's/ - 20.*//' | tr '\n' '|' | sed 's/|$//')"
  eq "the candidate rc.3 stays where it was" "$(rsha billing-sdk v1.0.1-rc.3)" "$(git -C "$(promote_remote billing-sdk)" rev-parse 'qa~1')"
  bugfix down "$BWORK"
  rc_is 0
  before="$(bugfix_tags billing-sdk)"
  bugfix_push_log billing-sdk
  bugfix_step "$BWORK-to-developer"
  rc_is 0
  eq "developer gets only the descent tag" "down/v1.0.2-rc.1" \
    "$(comm -13 <(printf '%s\n' "$before" | tr ' ' '\n') <(bugfix_tags billing-sdk | tr ' ' '\n') | tr '\n' ' ' | sed 's/ $//')"
  eq "on developer" "$(rsha billing-sdk developer)" "$(rsha billing-sdk down/v1.0.2-rc.1)"
  eq "annotated" "down/v1.0.2-rc.1: the way down of v1.0.2-rc.1 into developer" "$(bugfix_tag_message billing-sdk down/v1.0.2-rc.1)"
  bugfix_one_push refs/heads/developer refs/tags/down/v1.0.2-rc.1
  check "BR-7: the descent tag in the same push as developer" $?
  rm -f "$(promote_remote billing-sdk)/hooks/pre-receive"
  bugfix down "$BWORK"
  rc_is 0
  has "fix done: fix-main/total-cents"
}

# BR-7, BR-2: a remote with no atomic push takes developer, then refuses the descent tag: the gate's merge stops
# halfway, naming the rerun; once the remote takes it, the same gate --merge resumes and pushes only the tag, and the
# closing check names it.
test_bugfix_descent_tag_resumes_after_a_push_one_ref_at_a_time() {
  bugfix_fixture
  local c sha remote
  remote="$(promote_remote acme/billing-api)"
  bugfix_ready "$BWORK" fix-qa/total-nulls "acme/billing-api:nulls.txt:- The total accepts no null line."
  bugfix_order merge
  bugfix publish "$BWORK" --untested acme/billing-api
  rc_is 0
  c="$R/.work/clones/$BWORK-to-developer/acme--billing-api"
  merge_gate gate "$BWORK-to-developer/acme--billing-api" --test true
  rc_is 0
  sha="$(git -C "$c" rev-parse HEAD)"
  git -C "$remote" config receive.advertiseAtomic false
  prod_refuse acme/billing-api "refs/tags/down/*"
  merge_gate gate --merge "$BWORK-to-developer/acme--billing-api" "$sha"
  rc_is 1
  has "no atomic push"
  has "pushed refs/heads/developer"
  has "the same bash scripts/aiwp-cmds.sh gate --merge $BWORK-to-developer/acme--billing-api $sha pushes the rest"
  eq "developer moved first" "$sha" "$(rsha acme/billing-api developer)"
  eq "no descent tag yet" none "$(rsha acme/billing-api down/v1.1.1-rc.1)"
  prod_refuse acme/billing-api
  merge_gate gate --merge "$BWORK-to-developer/acme--billing-api" "$sha"
  rc_is 0
  has "resumed:"
  has "pushed refs/tags/down/v1.1.1-rc.1"
  hasnt "pushed refs/heads/developer"
  has "tagged: down/v1.1.1-rc.1 on developer"
  has "closing check: passed"
  eq "the descent tag on developer" "$sha" "$(rsha acme/billing-api down/v1.1.1-rc.1)"
  git -C "$remote" config receive.advertiseAtomic true
  bugfix down "$BWORK"
  rc_is 0
  has "fix done"
}

# AC-8 (BR-8): a way down made by hand by a squash (outside the flow) keeps the warning: the content is never read;
# regularize, only under the person's /bugfix, refuses while developer lacks the fix and, once it holds its changes,
# makes the descent tag of qa's version on developer's tip; the warning is gone, the fix ends.
test_bugfix_squash_by_hand_stays_pending_until_regularized() {
  fixture
  promote_fixture
  merge_tools
  prod_qa acme --untested acme --untested acme/billing-api
  bugfix_custom
  local other="$BASE/other.$CURRENT" before squash
  bugfix_ready "$BWORK" fix-qa/total-nulls "acme/billing-api:nulls.txt:- The total accepts no null line."
  bugfix_order merge
  bugfix publish "$BWORK" --untested acme/billing-api
  rc_is 0
  eq "pending after the publication" yes "$(bugfix_state_down acme/billing-api)"
  # Before the squash: developer lacks the fix; nothing moves.
  before="$(rrefs acme/billing-api)"
  bugfix regularize acme/billing-api qa developer
  rc_is 1
  has "refused: projects/acme/billing-api: developer does not hold the changes of qa"
  has "nothing moved"
  eq "nothing moved" "$before" "$(rrefs acme/billing-api)"
  bugfix regularize acme/billing-api main developer
  rc_is 2
  # The squash by hand: one commit with the tree of qa on developer.
  rm -rf "$other"
  git clone -q -b developer "$(promote_remote acme/billing-api)" "$other"
  git -C "$other" merge -q --squash origin/qa >/dev/null
  git -C "$other" commit -q -m "Take qa down by hand (squash)"
  git -C "$other" push -q origin developer
  squash="$(git -C "$other" rev-parse HEAD)"
  eq "the squash keeps the warning (never by content)" yes "$(bugfix_state_down acme/billing-api)"
  OUT="$(cd "$R" && in_flow env CLAUDE_CODE_SESSION_ID=sess-other bash "$R/scripts/aiwp-cmds.sh" bugfix regularize acme/billing-api qa developer 2>&1)"
  RC=$?
  rc_is 1
  has "no /bugfix from this session yet"
  eq "no descent tag without the order" none "$(rsha acme/billing-api down/v1.1.1-rc.1)"
  bugfix regularize acme/billing-api qa developer
  rc_is 0
  has "regularized: projects/acme/billing-api: down/v1.1.1-rc.1 on developer at ${squash:0:12}"
  eq "the descent tag on developer's tip" "$squash" "$(rsha acme/billing-api down/v1.1.1-rc.1)"
  [[ "$(bugfix_tag_message acme/billing-api down/v1.1.1-rc.1)" == "down/v1.1.1-rc.1: the way down of v1.1.1-rc.1 into developer, regularized"* ]]
  check "annotated, saying it was regularized" $?
  eq "no way down pending" no "$(bugfix_state_down acme/billing-api)"
  bugfix regularize acme/billing-api qa developer
  rc_is 0
  has "regularized already"
  bugfix down "$BWORK"
  rc_is 0
  has "fix done: fix-qa/total-nulls"
}

# AC-10 (BR-11): a way down that conflicts names the analysis package; bugfix analyze writes it, read only, under
# .work/way-down/<work>/<repo>/<lower>/: the index, the trees, the diffs and the file in conflict.
test_bugfix_analyze_writes_the_way_down_package() {
  bugfix_fixture
  local dir before f
  prod_push acme/billing-api developer passkey.txt "- Login with a passkey." Added "printf 'passkey\\n' >login.txt" >/dev/null
  bugfix_ready "$BWORK" fix-qa/login-code "acme/billing-api:login.txt:- The one-time code expires."
  bugfix analyze "$BWORK"
  rc_is 1
  has "no fix of $BWORK published"
  bugfix_order merge
  bugfix publish "$BWORK" --untested acme/billing-api
  rc_is 1
  has "conflict: the way down of v1.1.1-rc.1 into developer"
  has "the analysis package of the step: bash scripts/aiwp-cmds.sh bugfix analyze $BWORK"
  before="$(rrefs acme/billing-api)"
  bugfix analyze "$BWORK"
  rc_is 0
  dir=".work/way-down/$BWORK/acme--billing-api/developer"
  has "projects/acme/billing-api: the way down qa -> developer"
  for f in index.txt upper-tree.txt base-tree.txt fix.diff lower.diff conflicts.txt; do
    has "  $dir/$f"
    [ -s "$R/$dir/$f" ]
    check "$f written" $?
  done
  # The package shows git's own merge, CHANGELOG.md included (the flow, not git, decides that file: BR-9).
  eq "the files in conflict" "CHANGELOG.md login.txt" "$(sed '/^$/q' "$R/$dir/conflicts.txt" | sed '/^$/d' | tr '\n' ' ' | sed 's/ $//')"
  grep -q '^conflicts: 2$' "$R/$dir/index.txt"
  check "the index counts them" $?
  eq "read only: the remote unchanged" "$before" "$(rrefs acme/billing-api)"
}

# ----- One /bugfix --merge to the end (bugfix-flow step 4): several repositories, all or none, the close ----------

# Succeeds when every tag of a repo's remote points into one of its permanent branches (no tag outside its branch).
bugfix_tags_in_branches() { # repo
  local remote t
  remote="$(promote_remote "$1")"
  for t in $(git -C "$remote" tag -l); do
    git -C "$remote" merge-base --is-ancestor "refs/tags/$t^{commit}" main 2>/dev/null ||
      git -C "$remote" merge-base --is-ancestor "refs/tags/$t^{commit}" qa 2>/dev/null ||
      git -C "$remote" merge-base --is-ancestor "refs/tags/$t^{commit}" developer 2>/dev/null || {
      echo "$t"
      return 1
    }
  done
}

# AC-11 (BR-12, BR-2): a fix of qa in two repositories, the second joined later to the open work by the same open on
# its work: the push of the second fails after the first is published; the same /bugfix --merge (the same publish
# under it) completes it without pushing the first again, and no tag points outside its branch.
test_bugfix_two_repos_joined_later_complete_on_a_rerun() {
  bugfix_fixture
  local sdk_qa repo
  bugfix_ready "$BWORK" fix-qa/total-nulls "billing-sdk:nulls.txt:- The SDK skips null lines."
  # The application joins the open fix later: the same open, on the work of the fix, on the same branch.
  bugfix_ready "$BWORK" fix-qa/total-nulls "acme/billing-api:nulls.txt:- The total accepts no null line."
  eq "one branch name in every repository" "fix-qa/total-nulls fix-qa/total-nulls" \
    "$(git -C "$R/.work/clones/$BWORK/billing-sdk" config aiwp.branch) $(git -C "$R/.work/clones/$BWORK/acme--billing-api" config aiwp.branch)"
  bugfix_order merge "$BWORK"
  prod_refuse acme/billing-api "refs/heads/qa|refs/heads/bugfix-qa/*"
  bugfix publish "$BWORK" --untested billing-sdk --untested acme/billing-api
  rc_is 1
  has "published: projects/billing-sdk: qa at"
  has "the remote of projects/acme/billing-api refused qa"
  sdk_qa="$(rsha billing-sdk qa)"
  eq "the library is published" "$(rsha billing-sdk v1.1.1-rc.1)" "$sdk_qa"
  eq "the application is not, nor tagged" none "$(rsha acme/billing-api v1.1.1-rc.1)"
  prod_refuse acme/billing-api
  bugfix_push_log billing-sdk
  bugfix publish "$BWORK" --untested billing-sdk --untested acme/billing-api
  rc_is 0
  has "publication: passed"
  hasnt "published: projects/billing-sdk"
  eq "the application is published" "$(rsha acme/billing-api v1.1.1-rc.1)" "$(rsha acme/billing-api qa)"
  eq "the library's qa did not move again" "$sdk_qa" "$(rsha billing-sdk qa)"
  eq "no push of the library's qa or tag again" 0 \
    "$(grep -c -e ' refs/heads/qa$' -e ' refs/tags/v1.1.1-rc.1$' "$BASE/pushes.$CURRENT.log" || true)"
  for repo in billing-sdk acme/billing-api; do
    bugfix_tags_in_branches "$repo" >/dev/null
    check "$repo: no tag outside its branch" $?
  done
}

# AC-14 (BR-16): at the end of the way down, the works of the fix are checked with close's own check, all or none: a
# commit not pushed in a way-down clone closes nothing, the order stays open and the output names it; once it is gone,
# bugfix down lists "close: <work>" for the fix's work and each way-down work; close removes the clones, the remote
# keeps no work branch, and every tag remains.
test_bugfix_fix_done_lists_the_works_to_close_all_or_none() {
  bugfix_fixture
  local c tags
  bugfix_ready "$BWORK" fix-qa/total-nulls "acme/billing-api:nulls.txt:- The total accepts no null line."
  bugfix_order merge "$BWORK"
  bugfix publish "$BWORK" --untested acme/billing-api
  rc_is 0
  bugfix_step "$BWORK-to-developer"
  rc_is 0
  c="$R/.work/clones/$BWORK-to-developer/acme--billing-api"
  quiet_commit "$c" later.txt "not pushed"
  bugfix down "$BWORK"
  rc_is 1
  has "closing check: passed"
  has "refused: closing .work/clones/$BWORK-to-developer would lose:"
  has "  acme--billing-api: commits not on the remote"
  has "nothing is closed in any of them"
  hasnt "close: "
  hasnt "fix done"
  [ -d "$R/.work/clones/$BWORK" ] && [ -d "$c" ]
  check "nothing closed" $?
  eq "the order stays open" order "$(tail -n 1 "$R/.history/merge-orders/bugfix/sess-merge" | cut -f1)"
  git -C "$c" reset -q --hard HEAD~1
  bugfix down "$BWORK"
  rc_is 0
  has "close: $BWORK"
  has "close: $BWORK-to-developer"
  has "fix done: fix-qa/total-nulls"
  eq "the order is spent" fixed "$(tail -n 1 "$R/.history/merge-orders/bugfix/sess-merge" | cut -f1)"
  tags="$(bugfix_tags acme/billing-api)"
  run close "$BWORK"
  rc_is 0
  run close "$BWORK-to-developer"
  rc_is 0
  [ ! -e "$R/.work/clones/$BWORK" ] && [ ! -e "$c" ]
  check "the work clones are gone" $?
  eq "no work branch on the remote" "" "$(bugfix_work_heads acme/billing-api)"
  eq "every tag remains" "$tags" "$(bugfix_tags acme/billing-api)"
  [[ " $tags " == *" v1.1.1-rc.1 "* && " $tags " == *" down/v1.1.1-rc.1 "* ]]
  check "the fix's tag and its descent tag" $?
}

# ----- The migration records of a fix in its flow (scripts/lib/flow-migration.sh): a facilitator, never a block -----

# The guide of the fix in a repo's project folder (custom/migration/<folder>/<work>.md).
bugfix_guide() { echo "$R/custom/migration/${1%%/*}/$BWORK.md"; }
# Appends lines to the guide of a repo, as the session writes it.
bugfix_guide_add() { printf '%s\n' "$2" >>"$(bugfix_guide "$1")"; }
# A correction of the fix recorded as the session records it (bugfix migration record), its commits HEAD unless given.
bugfix_record() { # id, repo, situation, [args...]
  local id="$1" repo="$2" situation="$3"
  shift 3
  bugfix migration "$BWORK" record --id "$id" --key "$repo" --summary "The $id correction" --situation "$situation" "$@"
  rc_is 0
}
# A field of the record of the fix: status, or the outcome of a correction on a step.
bugfix_record_of() { # status | <id> <step>
  python3 - "$R/custom/migration/index.json" "$BWORK" "$@" <<'PY'
import json
import sys
path, work, *what = sys.argv[1:]
fix = json.load(open(path, encoding='utf-8'))['fixes'][work]
if what == ['status']:
    print(fix['status'])
else:
    item = next(c for c in fix['corrections'] if c['id'] == what[0])
    print(item['outcomes'].get(what[1], {}).get('outcome', '-'))
PY
}
# The clone of a way-down step of acme/billing-api.
bugfix_down_clone() { echo "$R/.work/clones/$BWORK-to-$1/${2:-acme--billing-api}"; }

# AC-5 of bugfix-migration (BR-6): a fix whose own commit is in no correction: plan and publish each name it on a
# migration: line, and the publication passes as before.
test_bugfix_migration_gaps_never_block_the_publication() {
  bugfix_fixture
  local fix
  bugfix_ready "$BWORK" fix-qa/total-nulls "acme/billing-api:nulls.txt:- The total accepts no null line."
  fix="$(git -C "$R/.work/clones/$BWORK/acme--billing-api" rev-parse HEAD)"
  [ -f "$R/custom/migration/index.json" ] && [ -f "$(bugfix_guide acme/billing-api)" ]
  check "open created the record and the guide" $?
  bugfix_order merge
  bugfix plan "$BWORK"
  rc_is 0
  has "migration: acme/billing-api: ${fix:0:12} fix: nulls.txt: in no correction"
  has "projects/acme/billing-api: publish v1.1.1-rc.1 on qa"
  bugfix publish "$BWORK" --untested acme/billing-api
  rc_is 0
  has "migration: acme/billing-api: ${fix:0:12} fix: nulls.txt: in no correction"
  has "publication: passed"
  eq "qa at the new candidate" "$(rsha acme/billing-api v1.1.1-rc.1)" "$(rsha acme/billing-api qa)"
  eq "the record is published" published "$(bugfix_record_of status)"
}

# AC-6 (BR-6): a complete record: the plan and the publication print no migration: line, and the record is published.
test_bugfix_migration_complete_record_prints_no_gap() {
  bugfix_fixture
  bugfix_ready "$BWORK" fix-qa/total-nulls "acme/billing-api:nulls.txt:- The total accepts no null line."
  bugfix_record C-1 acme/billing-api merge --commit HEAD
  bugfix_order merge
  bugfix plan "$BWORK"
  rc_is 0
  hasnt "migration:"
  bugfix publish "$BWORK" --untested acme/billing-api
  rc_is 0
  hasnt "migration:"
  has "publication: passed"
  eq "the record is published" published "$(bugfix_record_of status)"
  eq "the record committed and pushed with custom/" "$(git -C "$R/custom" rev-parse HEAD)" \
    "$(git -C "$BASE/custom.$CURRENT.git" rev-parse main)"
}

# AC-7 (BR-7, BR-8): every correction merge and a clean merge: the step committed by the flow, merged recorded by the
# script, the guide printed; the gate publishes the step with no migration: line; the fix ends with the record done.
test_bugfix_migration_merge_steps_record_merged() {
  bugfix_fixture
  local c
  bugfix_ready "$BWORK" fix-qa/total-nulls "acme/billing-api:nulls.txt:- The total accepts no null line."
  bugfix_record C-1 acme/billing-api merge --commit HEAD
  bugfix_order merge
  bugfix publish "$BWORK" --untested acme/billing-api
  rc_is 0
  has "migration guide of the step into developer"
  has "C-1 acme/billing-api: merge: The C-1 correction"
  has "way down: merged"
  hasnt "migration:"
  c="$(bugfix_down_clone developer)"
  eq "the step committed: a merge commit" 2 "$(git -C "$c" log -1 --format=%P | wc -w | tr -d ' ')"
  eq "merged recorded by the script" merged "$(bugfix_record_of C-1 developer)"
  bugfix_step "$BWORK-to-developer"
  rc_is 0
  [[ "$STEP_OUT" != *"migration:"* ]]
  check "the gate's merge of the step prints no migration: line" $?
  bugfix down "$BWORK"
  rc_is 0
  has "fix done"
  hasnt "migration:"
  eq "the record is done" "done" "$(bugfix_record_of status)"
}

# AC-8 (BR-7, BR-8): every correction already-fixed (developer fixed it its own way): the flow makes the step itself,
# a merge commit with developer's tree but the changelogs, synchronized recorded; a later change of the step in
# another file is named by the gate on a migration: line, and the step is published all the same.
test_bugfix_migration_already_fixed_synchronizes() {
  bugfix_fixture
  local c dev
  dev="$(prod_push acme/billing-api developer nulls.txt "- Null lines are skipped." Fixed "printf 'skipped on developer\\n' >nulls.txt")"
  bugfix_ready "$BWORK" fix-qa/total-nulls "acme/billing-api:nulls.txt:- The total accepts no null line."
  bugfix_guide_add acme/billing-api $'\n## C-1: The total accepts no null line\n\n- developer skips null lines since its own commit.'
  bugfix_record C-1 acme/billing-api already-fixed --commit HEAD --reason "developer fixed it another way"
  bugfix_order merge
  bugfix publish "$BWORK" --untested acme/billing-api
  rc_is 0
  hasnt "conflict:"
  has "migration: the way down into developer, every correction is already on developer"
  c="$(bugfix_down_clone developer)"
  eq "the step is a merge of developer and the candidate" "$dev $(rsha acme/billing-api v1.1.1-rc.1)" \
    "$(git -C "$c" log -1 --format=%P)"
  eq "its tree is developer's but the changelog" CHANGELOG.md "$(git -C "$c" diff --name-only "$dev" HEAD)"
  eq "developer's own fix kept" "skipped on developer" "$(cat "$c/nulls.txt")"
  eq "synchronized recorded by the script" synchronized "$(bugfix_record_of C-1 developer)"
  printf 'extra\n' >"$c/extra.txt"
  git -C "$c" add extra.txt
  git_as in_session "$c" commit -q -m "fix: extra"
  bugfix_step "$BWORK-to-developer"
  rc_is 0
  [[ "$STEP_OUT" == *"migration: C-1 synchronized on developer, but extra.txt differs from developer"* ]]
  check "the gate names the file the synchronized step changes" $?
  [[ "$STEP_OUT" != *"nulls.txt differs"* ]]
  check "and only that file" $?
  bugfix down "$BWORK"
  rc_is 0
  has "fix done"
}

# AC-9 (BR-7, BR-8): a correction adapt (chosen with a reason) whose merge git makes cleanly: the merge stays
# uncommitted with the guide; once committed, the gate names each correction with no outcome on the step and
# publishes it; the one recorded adapted with its notes is not named.
test_bugfix_migration_adapt_leaves_the_merge_to_the_session() {
  bugfix_fixture
  local c w
  run open "$BWORK" acme/billing-api --branch fix-qa/total-nulls
  w="$R/.work/clones/$BWORK/acme--billing-api"
  bugfix_commit "$w" nulls.txt "- The total accepts no null line."
  printf 'rounded\n' >"$w/round.txt"
  git -C "$w" add round.txt
  git_as in_session "$w" commit -q -m "fix: round"
  merge_gate gate "$BWORK/acme--billing-api" --test true
  rc_is 0
  bugfix_guide_add acme/billing-api $'\n## C-1: The total accepts no null line\n\n- nulls.txt: keep the guard developer added.'
  bugfix_record C-1 acme/billing-api adapt --commit HEAD~1 --reason "developer reads the totals in another way"
  bugfix_record C-2 acme/billing-api merge --commit HEAD
  bugfix_order merge
  bugfix publish "$BWORK" --untested acme/billing-api
  rc_is 0
  has "migration guide of the step into developer"
  has "is left uncommitted in .work/clones/$BWORK-to-developer/acme--billing-api: C-1 to adapt by the guide above"
  has "fix not done: 1 way-down step(s) left"
  hasnt "way down: merged"
  c="$(bugfix_down_clone developer)"
  git -C "$c" rev-parse -q --verify MERGE_HEAD >/dev/null
  check "the merge is left uncommitted" $?
  eq "with no conflict" "" "$(git -C "$c" diff --name-only --diff-filter=U)"
  git_as in_session "$c" commit -q --no-edit
  rc_is 0
  bugfix_guide_add acme/billing-api $'\n### Step developer\n\nThe guard of developer kept, the null lines skipped.'
  bugfix migration "$BWORK" outcome --id C-1 --step developer adapted
  rc_is 0
  bugfix_step "$BWORK-to-developer"
  rc_is 0
  [[ "$STEP_OUT" == *"migration: C-2 (merge) has no outcome on developer"* ]]
  check "the gate names the correction with no outcome" $?
  [[ "$STEP_OUT" != *"migration: C-1"* ]]
  check "not the one recorded adapted with its notes" $?
  bugfix down "$BWORK"
  rc_is 0
  has "fix done"
}

# AC-10 (BR-9): a fix of main: its step qa -> developer is the code's (today's merge): a clean one records merged by
# the script, a conflict prints the record's guide.
test_bugfix_migration_main_fix_goes_to_developer_by_the_code() {
  bugfix_fixture
  prod_push acme/billing-api developer total.txt "- The total in cents." Changed "printf 'cents on developer\\n' >total.txt" >/dev/null
  bugfix_ready "$BWORK" fix-main/total-cents "billing-sdk:cents.txt:- The total keeps its cents." \
    "acme/billing-api:total.txt:- The invoice total uses the SDK's cents."
  bugfix_record C-1 billing-sdk merge --commit HEAD
  bugfix_record C-2 acme/billing-api merge --commit HEAD
  bugfix_order merge
  bugfix publish "$BWORK" --untested billing-sdk --untested acme/billing-api
  rc_is 0
  eq "the step into qa: merged recorded" "merged merged" "$(bugfix_record_of C-1 qa) $(bugfix_record_of C-2 qa)"
  bugfix_step "$BWORK-to-qa"
  rc_is 0
  bugfix down "$BWORK"
  rc_is 1
  has "conflict: the way down of v1.0.1 into developer"
  has "migration guide of the step into developer"
  has "C-2 acme/billing-api: merge: The C-2 correction"
  has "migration: the guide above says how each correction applies to developer"
  eq "the clean step of the library: merged recorded by the script" merged "$(bugfix_record_of C-1 developer)"
  eq "the conflict: nothing recorded" - "$(bugfix_record_of C-2 developer)"
}

# AC-11 (BR-10): the fix ends with an outcome missing: fix done all the same, the gap on a migration: line, the record
# done.
test_bugfix_migration_fix_done_names_a_missing_outcome() {
  bugfix_fixture
  local c
  prod_push acme/billing-api developer passkey.txt "- Login with a passkey." Added "printf 'passkey\\n' >login.txt" >/dev/null
  bugfix_ready "$BWORK" fix-qa/login-code "acme/billing-api:login.txt:- The one-time code expires."
  bugfix_guide_add acme/billing-api $'\n## C-1: The one-time code expires\n\n- login.txt: keep the passkey line of developer.'
  bugfix_record C-1 acme/billing-api adapt --commit HEAD
  bugfix_order merge
  bugfix publish "$BWORK" --untested acme/billing-api
  rc_is 1
  has "conflict: the way down of v1.1.1-rc.1 into developer"
  c="$(bugfix_down_clone developer)"
  printf 'passkey\nthe code expires\n' >"$c/login.txt"
  git -C "$c" add login.txt
  git_as in_session "$c" commit -q --no-edit
  bugfix_step "$BWORK-to-developer"
  rc_is 0
  [[ "$STEP_OUT" == *"migration: C-1 (adapt) has no outcome on developer"* ]]
  check "the gate names it" $?
  bugfix down "$BWORK"
  rc_is 0
  has "migration: C-1 has no outcome on developer"
  has "fix done: fix-qa/login-code"
  eq "the record is done" "done" "$(bugfix_record_of status)"
}

# AC-12 and AC-5 (BR-11): a fix with no record (the file lost): plan and publish say so on one line each, and the way
# down goes on by the code, one line saying so per run; no exit changes.
test_bugfix_migration_no_record_goes_down_by_the_code() {
  bugfix_fixture
  bugfix_ready "$BWORK" fix-main/total-cents "billing-sdk:cents.txt:- The total keeps its cents."
  rm -f -- "$R/custom/migration/index.json"
  bugfix_order merge
  bugfix plan "$BWORK"
  rc_is 0
  eq "plan: one line" 1 "$(printf '%s\n' "$OUT" | grep -c '^migration: no record of')"
  bugfix publish "$BWORK" --untested billing-sdk
  rc_is 0
  eq "publish: the gap and the way down, one line each" 2 "$(printf '%s\n' "$OUT" | grep -c '^migration: no record of')"
  has "migration: no record of $BWORK: the way down goes on by the code"
  has "way down: merged"
  hasnt "attention: migration"
  bugfix_step "$BWORK-to-qa"
  rc_is 0
  bugfix down "$BWORK"
  rc_is 0
  eq "down: one line" 1 "$(printf '%s\n' "$OUT" | grep -c '^migration:')"
  bugfix_step "$BWORK-to-developer"
  rc_is 0
  bugfix down "$BWORK"
  rc_is 0
  has "fix done: fix-main/total-cents"
  hasnt "migration:"
}

# BR-7 (mixed): a correction merge and one already-fixed: the merge keeps developer's version of the files of the one
# already-fixed (its conflict resolved so), takes the other as git merges it, synchronized and merged recorded; the
# gate names nothing.
test_bugfix_migration_mixed_keeps_the_lower_files() {
  bugfix_fixture
  local c w
  prod_push acme/billing-api developer nulls.txt "- Null lines are skipped." Fixed "printf 'skipped on developer\\n' >nulls.txt" >/dev/null
  run open "$BWORK" acme/billing-api --branch fix-qa/total-nulls
  w="$R/.work/clones/$BWORK/acme--billing-api"
  bugfix_commit "$w" nulls.txt "- The total accepts no null line."
  printf 'rounded\n' >"$w/round.txt"
  git -C "$w" add round.txt
  git_as in_session "$w" commit -q -m "fix: round"
  merge_gate gate "$BWORK/acme--billing-api" --test true
  rc_is 0
  bugfix_guide_add acme/billing-api $'\n## C-1: The total accepts no null line\n\n- developer skips null lines its own way.'
  bugfix_record C-1 acme/billing-api already-fixed --commit HEAD~1 --reason "developer fixed it another way"
  bugfix_record C-2 acme/billing-api merge --commit HEAD
  bugfix_order merge
  bugfix publish "$BWORK" --untested acme/billing-api
  rc_is 0
  hasnt "conflict:"
  has "migration: the way down into developer, the files of the corrections already on developer kept as developer has them"
  c="$(bugfix_down_clone developer)"
  eq "developer's own fix kept" "skipped on developer" "$(cat "$c/nulls.txt")"
  eq "the other correction merged" rounded "$(cat "$c/round.txt")"
  eq "the outcomes" "synchronized merged" "$(bugfix_record_of C-1 developer) $(bugfix_record_of C-2 developer)"
  bugfix_step "$BWORK-to-developer"
  rc_is 0
  [[ "$STEP_OUT" != *"migration:"* ]]
  check "the gate names nothing" $?
}

# BR-6, BR-11: an index broken by a hand edit (a status no schema has) during the flow: the publication's check and
# each read of the way down say so on an attention: line, and the fix is published and goes down by the code, ending
# done; no exit changes.
test_bugfix_migration_an_invalid_index_never_stops_the_flow() {
  bugfix_fixture
  bugfix_ready "$BWORK" fix-qa/total-nulls "acme/billing-api:nulls.txt:- The total accepts no null line."
  bugfix_record C-1 acme/billing-api merge --commit HEAD
  python3 - "$R/custom/migration/index.json" "$BWORK" <<'PY'
import json
import sys
path, work = sys.argv[1:]
data = json.load(open(path, encoding='utf-8'))
data['fixes'][work]['status'] = 'closed'
open(path, 'w', encoding='utf-8').write(json.dumps(data))
PY
  bugfix_order merge
  bugfix publish "$BWORK" --untested acme/billing-api
  rc_is 0
  has "attention: migration: the record of $BWORK could not be checked: refused: $R/custom/migration/index.json is not a valid migration index"
  has "attention: migration: the record of $BWORK could not be read: refused: $R/custom/migration/index.json is not a valid migration index"
  has "publication: passed"
  has "way down: merged"
  hasnt "migration guide of the step"
  eq "qa at the new candidate" "$(rsha acme/billing-api v1.1.1-rc.1)" "$(rsha acme/billing-api qa)"
  bugfix_step "$BWORK-to-developer"
  rc_is 0
  bugfix down "$BWORK"
  rc_is 0
  has "attention: migration: the record of $BWORK could not be read: "
  has "fix done: fix-qa/total-nulls"
  bugfix_in acme/billing-api "$(rsha acme/billing-api v1.1.1-rc.1)" developer
  check "developer holds the fix" $?
}

# BR-8: a step the lower branch has nothing of its own for is a fast-forward: the flow records merged for each
# correction at the step, the gate's merge of the step names nothing, and fix done names no missing outcome.
test_bugfix_migration_fast_forward_step_records_merged() {
  fixture
  promote_fixture
  merge_tools
  prod_qa acme --untested acme --untested acme/billing-api
  bugfix_custom
  bugfix_ready "$BWORK" fix-qa/total-nulls "acme/billing-api:nulls.txt:- The total accepts no null line."
  bugfix_record C-1 acme/billing-api merge --commit HEAD
  bugfix_order merge
  bugfix publish "$BWORK" --untested acme/billing-api
  rc_is 0
  has "way down: .work/clones/$BWORK-to-developer/acme--billing-api fast-forwarded to"
  eq "merged recorded by the flow at the step" merged "$(bugfix_record_of C-1 developer)"
  bugfix_step "$BWORK-to-developer"
  rc_is 0
  [[ "$STEP_OUT" != *"migration:"* ]]
  check "the gate's merge of the step names nothing" $?
  bugfix down "$BWORK"
  rc_is 0
  hasnt "has no outcome"
  has "fix done: fix-qa/total-nulls"
  eq "the record is done" "done" "$(bugfix_record_of status)"
}

# BR-8: a fast-forward step whose outcome the flow could not write (the migration folder read only while it ran): the
# flow says so and goes on; the gate's merge of the step reads it as a fast-forward and records merged itself.
test_bugfix_migration_fast_forward_step_recorded_by_the_gate() {
  fixture
  promote_fixture
  merge_tools
  prod_qa acme --untested acme --untested acme/billing-api
  bugfix_custom
  bugfix_ready "$BWORK" fix-qa/total-nulls "acme/billing-api:nulls.txt:- The total accepts no null line."
  bugfix_record C-1 acme/billing-api merge --commit HEAD
  bugfix_order merge
  chmod 555 "$R/custom/migration"
  bugfix publish "$BWORK" --untested acme/billing-api
  chmod 755 "$R/custom/migration"
  rc_is 0
  has "fast-forwarded to"
  has "attention: migration: outcome --id C-1 --step developer merged of $BWORK was not recorded (above); the flow goes on"
  eq "no outcome written by the flow" - "$(bugfix_record_of C-1 developer)"
  bugfix_step "$BWORK-to-developer"
  rc_is 0
  [[ "$STEP_OUT" == *"migration: the step into developer is a fast-forward: merged recorded for C-1"* ]]
  check "the gate records the fast-forward" $?
  eq "merged recorded by the gate" merged "$(bugfix_record_of C-1 developer)"
  bugfix down "$BWORK"
  rc_is 0
  hasnt "has no outcome"
  has "fix done: fix-qa/total-nulls"
}

# BR-4: suggest reads the lower branch of the remote as it is now: developer moves after the fix clone opened (another
# session's commit on the file the fix changes), and the suggestion is adapt, naming that commit.
test_bugfix_migration_suggest_reads_the_lower_branch_of_now() {
  bugfix_fixture
  local w later
  run open "$BWORK" acme/billing-api --branch fix-qa/total-nulls
  rc_is 0
  w="$R/.work/clones/$BWORK/acme--billing-api"
  bugfix_commit "$w" nulls.txt "- The total accepts no null line."
  # The clone knows developer as it was then: the next suggestion must not read that copy.
  git -C "$w" fetch -q origin "+refs/heads/developer:refs/remotes/origin/developer"
  bugfix migration "$BWORK" suggest --key acme/billing-api --commit HEAD
  rc_is 0
  has "suggested: merge"
  later="$(prod_push acme/billing-api developer nulls.txt "- Null lines are skipped." Fixed)"
  bugfix migration "$BWORK" suggest --key acme/billing-api --commit HEAD
  rc_is 0
  has "suggested: adapt"
  has "lower: ${later:0:12} feat: nulls.txt"
}

# AC-13 of bugfix-migration: the scenario the maintenance's flow rehearsal runs too (migration-parity.sh): a fix of
# main with one correction of each situation, qa holding a commit of its own (taken down to developer); the step into
# qa conflicts on the file to
# adapt, which the session adapts, recording each outcome; the step into developer merges clean. The records,
# normalized, are migration-parity.expected, as the rehearsal's are.
test_bugfix_migration_parity_fix_of_main() {
  bugfix_fixture
  local other="$BASE/parity.$CURRENT" w c n
  git clone -q -b qa "$(promote_remote acme/billing-api)" "$other"
  parity_lower "$other"
  git -C "$other" add -A
  git -C "$other" commit -q -m "$PARITY_LOWER_SUBJECT"
  git -C "$other" push -q origin qa
  # Taken down to developer, as the maintenance's lower commit is (a fix of qa there): no earlier fix left pending.
  prod_down acme/billing-api
  eq "developer holds the lower side" "$(rsha acme/billing-api qa)" \
    "$(git -C "$(promote_remote acme/billing-api)" merge-base qa developer)"
  run open "$BWORK" acme/billing-api --branch fix-main/total-cents
  rc_is 0
  w="$R/.work/clones/$BWORK/acme--billing-api"
  for n in 1 2 3; do
    parity_correction "$w" "$n"
    if [ "$n" = 1 ]; then
      python3 - "$w/CHANGELOG.md" <<'PY'
import sys
path = sys.argv[1]
text = open(path, encoding='utf-8').read()
text = text.replace('## [Unreleased]\n', '## [Unreleased]\n\n### Fixed\n\n- The parity scenario.\n', 1)
open(path, 'w', encoding='utf-8').write(text)
PY
    fi
    git -C "$w" add -A
    git_as in_session "$w" commit -q -m "${PARITY_SUBJECTS[$n]}"
    parity_section "$n" >>"$(bugfix_guide acme/billing-api)"
    bugfix migration "$BWORK" suggest --key acme/billing-api --commit HEAD
    has "suggested: ${PARITY_SITUATIONS[$n]}"
    bugfix migration "$BWORK" record --id "C-$n" --key acme/billing-api --summary "${PARITY_SUMMARIES[$n]}" \
      --commit HEAD --situation "${PARITY_SITUATIONS[$n]}"
    rc_is 0
  done
  merge_gate gate "$BWORK/acme--billing-api" --test true
  rc_is 0
  bugfix_order merge
  bugfix publish "$BWORK" --untested acme/billing-api
  rc_is 1
  has "conflict: the way down of v1.0.1 into qa"
  has "$PARITY_DIR/adapt.txt"
  c="$(bugfix_down_clone qa)"
  parity_adapt "$c"
  git -C "$c" add -A
  git_as in_session "$c" commit -q --no-edit
  rc_is 0
  parity_notes qa >>"$(bugfix_guide acme/billing-api)"
  for n in 1 2 3; do
    bugfix migration "$BWORK" outcome --id "C-$n" --step qa "$(parity_outcome "$n")"
    rc_is 0
  done
  bugfix_step "$BWORK-to-qa"
  rc_is 0
  bugfix down "$BWORK"
  rc_is 0
  has "way down: merged"
  bugfix_step "$BWORK-to-developer"
  rc_is 0
  bugfix down "$BWORK"
  rc_is 0
  has "fix done"
  eq "AC-13: the records as the maintenance's rehearsal writes them (migration-parity.expected)" \
    "$(cat "$PARITY_EXPECTED")" "$(parity_normal "$R/custom/migration/index.json" "$(bugfix_guide acme/billing-api)" "$BWORK")"
}
