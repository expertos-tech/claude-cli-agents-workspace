# shellcheck shell=bash
# The group "content" of scripts/tests/git-flow/test-git-flow.sh, sourced by it (its helpers: fixture, run, clone,
# remote_sha, in_session, commit_as, git_as, has, hasnt, rc_is, rc_not, eq, check; and merge_fixture, merge_gate of the
# group "merge"): the merge lock of the gate refuses a branch that carries a commit of another permanent branch by its
# content, not only by its sha (a cherry-pick, git merge --squash), and lets the branch rebuilt with only its own
# changes through. Every remote is a bare repository of the test; nothing is published.
# Run: bash scripts/tests/git-flow/test-git-flow.sh --group content
# check takes the status of the test right before it, and OUT and RC are read by the helpers of the suite: SC2319 and
# SC2034 do not apply.
# shellcheck disable=SC2319,SC2034

# Two commits pushed to developer of the remote from elsewhere, outside any session, each three lines in a file of its
# own; prints their shas, oldest first.
content_developer_work() {
  local other="$BASE/dev.$CURRENT" name
  rm -rf "$other"
  git clone -q -b developer "$REMOTE" "$other"
  for name in report export; do
    printf '%s 1\n%s 2\n%s 3\n' "$name" "$name" "$name" >"$other/$name.txt"
    git -C "$other" add -A
    git -C "$other" commit -q -m "developer $name"
    git -C "$other" rev-parse HEAD
  done
  git -C "$other" push -q origin developer
}

# AC-2 (merge lock, content): a fix-qa/ with a cherry-pick of a developer commit is refused by phase 1 with nothing
# changed; the branch started again with only its own commit (cherry-picked) passes.
test_content_a_cherry_pick_of_developer_is_refused_and_the_rebuilt_branch_passes() {
  merge_fixture
  local w=2026-12-05-qa-fix c own head pushed qa0 shas
  shas="$(content_developer_work)"
  run open "$w" billing-api --branch fix-qa/login-null
  c="$(clone billing-api "$w")"
  commit_as in_session "$c" fix.txt fixed
  own="$(git -C "$c" rev-parse HEAD)"
  git -C "$c" fetch -q origin developer
  git_as in_session "$c" cherry-pick "$(echo "$shas" | head -n 1)"
  rc_is 0
  head="$(git -C "$c" rev-parse HEAD)"
  pushed="$(remote_sha refs/heads/fix-qa/login-null)"
  eq "the cherry-pick was pushed by the clone's hooks" "$head" "$pushed"
  qa0="$(remote_sha qa)"
  merge_gate gate "$w/billing-api" --test true
  rc_is 1
  has "refused: fix-qa/login-null carries 1 commit(s) of developer that qa does not have, by their content"
  has "is the same change as $(echo "$shas" | head -n 1 | cut -c1-12) of developer"
  has "git cherry-pick of its own commits"
  has "nothing changed"
  hasnt "GIT_GATE_OVERRIDE"
  eq "the clone unchanged" "$head" "$(git -C "$c" rev-parse HEAD)"
  eq "qa unchanged" "$qa0" "$(remote_sha qa)"
  [ ! -f "$R/tmp/work/$w/.gate-billing-api" ]; check "no record of phase 1" $?
  # The way out: a branch started again from the flow's start, with only its own commit.
  w=2026-12-05-qa-fix-again
  run open "$w" billing-api --branch fix-qa/login-null-again
  rc_is 0
  c="$(clone billing-api "$w")"
  git -C "$c" fetch -q origin fix-qa/login-null
  git_as in_session "$c" cherry-pick "$own"
  rc_is 0
  merge_gate gate "$w/billing-api" --test true
  rc_is 0
  has "merge lock: fix-qa/login-null-again brings only its own commits into qa"
}

# AC-2 (merge lock, content): git merge --squash of developer into a fix-qa/, committed as one commit of the branch,
# holds the whole change of developer's commits: refused by phase 1, nothing changed.
test_content_a_squash_of_developer_into_a_qa_fix_is_refused() {
  merge_fixture
  local w=2026-12-05-qa-fix c head qa0
  content_developer_work >/dev/null
  run open "$w" billing-api --branch fix-qa/login-null
  c="$(clone billing-api "$w")"
  commit_as in_session "$c" fix.txt fixed
  git -C "$c" fetch -q origin developer
  git -C "$c" merge -q --squash FETCH_HEAD >/dev/null 2>&1
  git_as in_session "$c" commit -q -m "bring the reports"
  rc_is 0
  head="$(git -C "$c" rev-parse HEAD)"
  qa0="$(remote_sha qa)"
  merge_gate gate "$w/billing-api" --test true
  rc_is 1
  has "refused: fix-qa/login-null carries 2 commit(s) of developer that qa does not have, by their content"
  has "holds the whole change of"
  has "nothing changed"
  eq "the clone unchanged" "$head" "$(git -C "$c" rev-parse HEAD)"
  eq "qa unchanged" "$qa0" "$(remote_sha qa)"
}
