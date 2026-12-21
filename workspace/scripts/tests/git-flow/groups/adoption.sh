# shellcheck shell=bash
# The group "adoption" of scripts/tests/git-flow/test-git-flow.sh, sourced by it (its helpers: fixture, has, hasnt,
# rc_is, eq, check, in_session; of the group "merge": merge_tools; of the group "promote": promote_tools, promote_repo,
# promote_remote, rsha, rshow, rrefs; of the group "production": prod_push; of the group "bugfix": bugfix,
# bugfix_order, bugfix_step, bugfix_in): the adoption of qa by a repository of projects/ (BR-30, A-6 of git-flow;
# scripts/aiwp-cmds.sh qa, scripts/lib/flow-adopt.sh, scripts/flow-adopt.py), which /normalize-projects applies with
# migrations/0.2.0.md. Each repo has main (v1.0.0) and developer ahead of it on a bare remote of the test, and no qa.
# Nothing is published: the remotes are folders of the test.
# Run: bash scripts/tests/git-flow/test-git-flow.sh --group adoption
# check takes the status of the test right before it, and OUT and RC are read by the helpers of the suite: SC2319 and
# SC2034 do not apply.
# shellcheck disable=SC2319,SC2034

# The workspace: the flow's scripts, the gate's tools and projects/billing-api with main at v1.0.0, developer one
# commit ahead, and no qa (neither on the remote nor in the repo).
adopt_fixture() {
  fixture
  R="$BASE/ws.$CURRENT"
  rm -rf "$R" "$BASE/remotes.$CURRENT"
  mkdir -p "$R/scripts/lib" "$R/projects" "$R/tmp" "$BASE/remotes.$CURRENT"
  promote_tools
  merge_tools
  promote_repo billing-api login.txt "### Added|- Login with a one-time code."
  git -C "$(promote_remote billing-api)" branch -q -D qa
  git -C "$R/projects/billing-api" branch -q -D qa
  git -C "$R/projects/billing-api" update-ref -d refs/remotes/origin/qa
}
# aiwp-cmds.sh qa as the session runs it; output in OUT, status in RC.
adopt() {
  OUT="$(cd "$R" && in_flow env CLAUDE_CODE_SESSION_ID=sess-merge bash "$R/scripts/aiwp-cmds.sh" qa "$@" 2>&1)"
  RC=$?
}
# A tag on a commit of projects/billing-api, pushed to its remote.
adopt_tag() { # tag, revision
  git -C "$R/projects/billing-api" tag "$1" "$2"
  git -C "$R/projects/billing-api" push -q origin "refs/tags/$1"
}

# A fix merged on main outside the flow (a production fix of the old flow): its released section [1.0.1] and its tag v1.0.1, pushed.
# Prints its commit.
adopt_main_fix() {
  local other="$BASE/other.$CURRENT"
  rm -rf "$other"
  git clone -q -b main "$(promote_remote billing-api)" "$other"
  printf 'fixed\n' >"$other/fix.txt"
  python3 - "$other/CHANGELOG.md" <<'PY'
import sys
path = sys.argv[1]
text = open(path, encoding='utf-8').read()
text = text.replace('## [Unreleased]\n', '## [Unreleased]\n\n## [1.0.1] - 2026-11-30\n\n### Fixed\n\n- The login keeps the session.\n', 1)
open(path, 'w', encoding='utf-8').write(text)
PY
  git -C "$other" add -A
  git -C "$other" commit -q -m "fix: the login keeps the session"
  git -C "$other" tag -a -m v1.0.1 v1.0.1
  git -C "$other" push -q origin main v1.0.1
  git -C "$other" rev-parse HEAD
}

# BR-30, AC-11: nothing published in QA: the plan reads only, then qa lands on the tip of main; main does not move; a
# second run changes nothing.
test_adoption_creates_qa_at_main_once() {
  adopt_fixture
  local main refs
  main="$(rsha billing-api main)"
  adopt billing-api
  rc_is 0
  has "qa: to create at ${main:0:12}, no code published in QA found: the tip of main"
  has "way down pending: none"
  eq "the plan creates nothing" none "$(rsha billing-api qa)"
  adopt billing-api --create
  rc_is 0
  has "created on the remote: qa at ${main:0:12} (main)"
  has "closing check: passed"
  has "adoption done: projects/billing-api"
  eq "qa at the tip of main" "$main" "$(rsha billing-api qa)"
  eq "main did not move" "$main" "$(rsha billing-api main)"
  eq "the local qa follows" "$main" "$(git -C "$R/projects/billing-api" rev-parse -q --verify refs/heads/qa)"
  eq "the checkout stays on developer" developer "$(git -C "$R/projects/billing-api" symbolic-ref --short HEAD)"
  refs="$(rrefs billing-api)"
  adopt billing-api --create
  rc_is 0
  has "qa: present at ${main:0:12}: checked, never moved"
  hasnt "created on the remote"
  has "adoption done"
  eq "a second run changes nothing on the remote" "$refs" "$(rrefs billing-api)"
  [ ! -d "$R/.work/merges/.fixes" ]
  check "no way down recorded" $?
}

# BR-30: the code published in QA, found by reading only: the newest candidate of the open cycle wins; a tag of the QA
# environment with no history in common with main is left out, said; main does not move.
test_adoption_creates_qa_at_a_published_candidate() {
  adopt_fixture
  local p="$R/projects/billing-api" rc main orphan
  rc="$(git -C "$p" rev-parse developer)"
  adopt_tag v1.1.0-rc.1 "$rc~1"
  adopt_tag v1.1.0-rc.2 "$rc"
  orphan="$(git -C "$p" commit-tree "$(git -C "$p" hash-object -t tree /dev/null)" -m "elsewhere")"
  adopt_tag qa-2026-11-20 "$orphan"
  prod_push billing-api developer later.txt "- Later work." >/dev/null
  git -C "$(promote_remote billing-api)" branch -q release/1.1 "$rc"
  main="$(rsha billing-api main)"
  adopt billing-api
  rc_is 0
  has "qa: to create at ${rc:0:12}, the newest candidate tag of the open cycle v1.1.0-rc.2"
  has "evidence: rc v1.1.0-rc.2 at ${rc:0:12}: taken"
  has "evidence: env-tag qa-2026-11-20 at ${orphan:0:12}: left out: it shares no history with main"
  has "evidence: branch release/1.1 at ${rc:0:12}: left out: an earlier one was taken"
  adopt billing-api --create
  rc_is 0
  has "created on the remote: qa at ${rc:0:12} (rc v1.1.0-rc.2)"
  eq "qa at the published candidate" "$rc" "$(rsha billing-api qa)"
  eq "main did not move" "$main" "$(rsha billing-api main)"
  bugfix_in billing-api main qa && bugfix_in billing-api qa developer
  check "main in qa, qa in developer" $?
  has "way down pending: none"
}

# BR-30: the person names the commit in QA (--at); one main already holds is refused, nothing created; no developer on
# the remote stops before anything.
test_adoption_at_and_its_refusals() {
  adopt_fixture
  local main dev
  main="$(rsha billing-api main)"
  dev="$(rsha billing-api developer)"
  adopt_main_fix >/dev/null
  adopt billing-api --at "$main" --create
  rc_is 1
  has "cannot hold qa: main already holds it"
  eq "nothing created" none "$(rsha billing-api qa)"
  adopt billing-api --at no-such-commit
  rc_is 1
  has "names no commit"
  git -C "$(promote_remote billing-api)" branch -q -D developer
  adopt billing-api --create
  rc_is 1
  has "no developer on the remote (origin)"
  eq "nothing created" none "$(rsha billing-api qa)"
  git -C "$(promote_remote billing-api)" branch -q developer "$dev"
  adopt billing-api --at "$dev" --create
  rc_is 0
  has "created on the remote: qa at ${dev:0:12} (given $dev)"
  has "way down pending: main at"
  has "is not in qa: main -> qa -> developer, by /bugfix --merge of the fix"
}

# A-6, R-7: a main ahead of developer (a fix merged on main outside the flow) is a way down pending, recorded once as
# a published fix that the person's /bugfix --merge takes down: qa at main, then qa -> developer through the gate; main never moves.
test_adoption_main_ahead_of_developer_is_a_pending_way_down() {
  adopt_fixture
  local main work
  main="$(adopt_main_fix)"
  adopt billing-api --create
  rc_is 0
  has "way down pending: qa at ${main:0:12} is not in developer: qa -> developer, by /bugfix --merge of the fix"
  work="$(date -u +%Y-%m-%d)-adopt-billing-api"
  has "way down pending: recorded as the fix $work"
  eq "qa at main" "$main" "$(rsha billing-api qa)"
  eq "the record" "projects/billing-api	fix-qa/adoption	qa" "$(cat "$R/.work/merges/.fixes/$work")"
  adopt billing-api --create
  rc_is 0
  has "way down pending: recorded as the fix $work"
  eq "recorded once" 1 "$(find "$R/.work/merges/.fixes" -type f | wc -l | tr -d ' ')"
  eq "logged once" 1 "$(grep -c '	published	done	' "$R/.work/merges/billing-api/fix-qa_adoption.log")"
  bugfix_order merge
  bugfix plan "$work"
  rc_is 0
  has "projects/billing-api: published v1.0.1 at ${main:0:12} on qa"
  bugfix down "$work"
  rc_is 0
  has "fix not done: 1 way-down step(s) left"
  eq "the way-down branch carries main" "fix-qa-${main:0:12}/adoption" \
    "$(git -C "$R/.work/clones/$work-to-developer/billing-api" config aiwp.branch)"
  bugfix_step "$work-to-developer"
  rc_is 0
  bugfix down "$work"
  rc_is 0
  has "closing check: passed"
  has "fix done: fix-qa/adoption"
  bugfix_in billing-api main qa && bugfix_in billing-api qa developer
  check "main in qa, qa in developer" $?
  eq "main never moved" "$main" "$(rsha billing-api main)"
  eq "developer keeps its own entry" 1 "$(rshow billing-api developer CHANGELOG.md | grep -c 'Login with a one-time code')"
  eq "developer gets the fix's section below Unreleased" "## [Unreleased]|## [1.0.1]|## [1.0.0]" \
    "$(rshow billing-api developer CHANGELOG.md | grep '^## ' | sed 's/ - .*//' | tr '\n' '|' | sed 's/|$//')"
  adopt billing-api --create
  rc_is 0
  has "way down pending: none"
}
