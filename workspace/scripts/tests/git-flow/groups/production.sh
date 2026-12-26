# shellcheck shell=bash
# The group "production" of scripts/tests/git-flow/test-git-flow.sh, sourced by it (its helpers: has, hasnt, rc_is,
# check, eq, in_session, outside; and of the group "promote": promote_fixture, promote, promote_order, promote_remote,
# rsha, rshow, rrefs, promote_push_elsewhere): /promote main (scripts/aiwp-flow.sh promote main, through
# scripts/aiwp-cmds.sh) in the throwaway workspace of the group "promote", its candidates made by /promote qa run in a
# terminal. Nothing is published: the remotes are folders, a protected main is a pre-receive hook, the pull request a
# stub of gh (AIWP_GH) that records its call.
# Run: bash scripts/tests/git-flow/test-git-flow.sh --group production
# check takes the status of the test right before it, and OUT and RC are read by the helpers of the suite: SC2319 and
# SC2034 do not apply.
# shellcheck disable=SC2319,SC2034

# /promote qa run by the person in a terminal (no order needed): the candidates the production starts from.
prod_qa() {
  OUT="$(cd "$R" && outside bash "$R/scripts/aiwp-cmds.sh" promote qa "$@" 2>&1)"
  RC=$?
  [ "$RC" = 0 ] || echo "FIXTURE $CURRENT: promote qa $* failed: $OUT"
}
# A commit of another session on a branch of a repo's remote: the file and a changelog entry under ### <category>,
# with an optional edit of the clone first (a command run in it).
prod_push() { # repo, branch, file, entry, [category], [command]
  local other="$BASE/other.$CURRENT"
  rm -rf "$other"
  git clone -q -b "$2" "$(promote_remote "$1")" "$other"
  printf '%s\n' "$3" >"$other/$3"
  [ -z "${6:-}" ] || (cd "$other" && bash -c "$6")
  python3 - "$other/CHANGELOG.md" "${5:-Added}" "$4" <<'PY'
import sys
path, category, entry = sys.argv[1:]
text = open(path, encoding='utf-8').read()
text = text.replace('## [Unreleased]\n', f'## [Unreleased]\n\n### {category}\n\n{entry}\n', 1)
open(path, 'w', encoding='utf-8').write(text)
PY
  git -C "$other" add -A
  git -C "$other" commit -q -m "feat: $3"
  git -C "$other" push -q origin "$2"
  git -C "$other" rev-parse HEAD
}
# The way down of a commit on qa into developer of a repo's remote: a merge of qa into developer, outside a session.
prod_down() { # repo
  local other="$BASE/other.$CURRENT"
  rm -rf "$other"
  git clone -q -b developer "$(promote_remote "$1")" "$other"
  git -C "$other" merge -q --no-edit -m "Merge qa into developer" origin/qa
  git -C "$other" push -q origin developer
}
# A pre-receive hook of the remote of a repo that refuses the refs matching a pattern; none: removed.
prod_refuse() { # repo, pattern
  local hook
  hook="$(promote_remote "$1")/hooks/pre-receive"
  if [ -z "${2:-}" ]; then
    rm -f "$hook"
    return
  fi
  # shellcheck disable=SC2016  # the hook's own variables, expanded when it runs
  printf '#!/usr/bin/env bash\nwhile read -r old new ref; do case "$ref" in %s) echo "protected: $ref" >&2; exit 1 ;; esac; done\nexit 0\n' "$2" >"$hook"
  chmod +x "$hook"
}
# The suite of a repo: records "<repo> <commit>" and passes, or fails when the second argument is fail.
prod_suite() { # repo, [fail]
  # shellcheck disable=SC2016  # $(git rev-parse HEAD) runs in the suite's worktree, not here
  printf '%s=echo "%s $(git rev-parse HEAD)" >>%s%s' "$1" "$1" "$BASE/suites.$CURRENT.log" "${2:+ && false}"
}
prod_lock() {
  printf '%s' "acme/billing-api=python3 -c \"import pathlib; p = pathlib.Path('package-lock.json'); p.write_text(p.read_text().replace('1.1.0-rc.1', '1.1.0'))\""
}
# The section of a version of a changelog, heading included.
prod_section() { # text, label
  printf '%s\n' "$1" | awk -v h="## [$2]" 'index($0, h) == 1 { on = 1; print; next } /^## / { on = 0 } on'
}

# The workspace of AC-7: billing-sdk in qa at v1.1.0-rc.1; acme/billing-api using it (its package.json and
# package-lock.json at 1.1.0-rc.1) in qa at v1.1.0-rc.1 with the root repo acme; then a fix on qa after that candidate,
# gone down to developer, and new work on developer.
prod_fixture() {
  promote_fixture
  prod_push billing-sdk developer retry.txt "- Retries once." >/dev/null
  prod_qa billing-sdk --untested billing-sdk
  prod_push acme/billing-api developer sdk.txt "- Uses the SDK retries." Changed \
    "printf '{\"name\": \"billing-api\", \"dependencies\": {\"@acme/billing-sdk\": \"1.1.0-rc.1\"}}\n' >package.json && printf '{\"packages\": {\"node_modules/@acme/billing-sdk\": {\"version\": \"1.1.0-rc.1\"}}}\n' >package-lock.json" >/dev/null
  prod_qa acme --untested acme --untested acme/billing-api
  prod_push acme/billing-api qa cents.txt "- The total keeps its cents." Fixed >/dev/null
  prod_down acme/billing-api
  prod_push acme/billing-api developer next.txt "- Invoices by e-mail." >/dev/null
  rm -f "$BASE/suites.$CURRENT.log"
}
prod_all() { # [fail]
  promote main acme --rc acme/billing-api=v1.1.0-rc.1 --test "$(prod_suite billing-sdk)" \
    --test "$(prod_suite acme/billing-api "${1:-}")" --untested acme --lock "$(prod_lock)"
}

# AC-7: commits on qa after the newest candidate stay out; a dependency still in rc becomes final with its consumer's
# reference and lockfile updated; one failing suite among several: all ran, consolidated, nothing moved; once green,
# main is the candidate plus the version commit; the cycle close leaves developer with Unreleased and qa with [X.Y.Z];
# a second cycle close changes no file.
test_production_promotes_the_homologated_candidate() {
  prod_fixture
  local before rc api sdk log dev qa
  rc="$(rsha acme/billing-api v1.1.0-rc.1)"
  promote main --plan acme
  rc_is 0
  has "projects/billing-sdk (joined): promote v1.1.0 from v1.1.0-rc.1"
  has "projects/acme/billing-api (selected): promote v1.1.0 from v1.1.0-rc.1 at ${rc:0:12}"
  has "qa holds 1 commit(s) after v1.1.0-rc.1: they stay out"
  has "lockfiles to regenerate (--lock <repo>=<command>): package-lock.json"
  has "projects/acme (selected): promote v1.1.0 from v1.1.0-rc.1"
  before="$(rrefs billing-sdk) $(rrefs acme/billing-api) $(rrefs acme)"
  promote_order main
  promote main acme --test "$(prod_suite billing-sdk)" --test "$(prod_suite acme/billing-api)" --untested acme
  rc_is 2
  has "--lock projects/acme/billing-api=<command> (package-lock.json)"
  prod_all fail
  rc_is 1
  has "proof: projects/billing-sdk at"
  has "projects/acme/billing-api at"
  has "FAILED (exit 1)"
  has "proof: 1 passed, 1 failed, 1 untested"
  has "nothing moved"
  eq "both suites ran" 2 "$(grep -c . "$BASE/suites.$CURRENT.log")"
  eq "nothing moved anywhere" "$before" "$(rrefs billing-sdk) $(rrefs acme/billing-api) $(rrefs acme)"
  # W-15: an --untested repo is never logged as proven: the rerun names it again, or stops before anything changes.
  promote main acme --rc acme/billing-api=v1.1.0-rc.1 --test "$(prod_suite billing-sdk)" \
    --test "$(prod_suite acme/billing-api)" --lock "$(prod_lock)"
  rc_is 2
  has "(or --untested <repo> when it has none) for: projects/acme; nothing changed"
  hasnt "passed before this run"
  prod_all
  rc_is 0
  has "made before this run"
  has "proof: projects/billing-sdk at $(git -C "$R/projects/billing-sdk" rev-parse --short=12 "$(rsha billing-sdk v1.1.0)"): passed, reused from run "
  has "proof: projects/acme at "
  has ": untested, not run (--untested: the repo has no suite)"
  has "proof: 2 passed, 0 failed, 1 untested (not run: projects/acme)"
  has "untested, not run (--untested: no suite), never counted passed: projects/acme"
  has "promotion done"
  has "closing check: passed"
  api="$(rsha acme/billing-api v1.1.0)"
  sdk="$(rsha billing-sdk v1.1.0)"
  has "projects/acme/billing-api: v1.1.0 at $api"
  eq "main at the final tag" "$api" "$(rsha acme/billing-api main)"
  eq "the version commit on the candidate" "$rc" "$(git -C "$(promote_remote acme/billing-api)" rev-parse "$api^")"
  eq "main = the candidate + the version files" "CHANGELOG.md package-lock.json package.json" \
    "$(git -C "$(promote_remote acme/billing-api)" diff --name-only "$rc" "$api" | LC_ALL=C sort | tr '\n' ' ' | sed 's/ $//')"
  ! git -C "$(promote_remote acme/billing-api)" cat-file -e "$api:cents.txt" 2>/dev/null
  check "the fix on qa after the candidate stays out" $?
  rshow acme/billing-api main package.json | grep -q '"@acme/billing-sdk": "1.1.0"'
  check "the reference made final" $?
  eq "the lockfile regenerated" 0 "$(rshow acme/billing-api main package-lock.json | grep -c 'rc')"
  eq "the dependency final on its candidate" "$(rsha billing-sdk v1.1.0-rc.1)" "$(git -C "$(promote_remote billing-sdk)" rev-parse "$sdk^")"
  eq "the suites ran on the tagged commits" "$(printf 'acme/billing-api %s\nbilling-sdk %s' "$api" "$sdk")" \
    "$(sort -u "$BASE/suites.$CURRENT.log")"
  rshow acme main CHANGELOG.md | grep -q '^| billing-api | 1.1.0 | \[changelog\]'
  check "acme: its Components table final" $?
  rshow acme main README.md | grep -q "^| billing-api | 1.1.0 | $(date -u +%Y-%m-%d) |$"
  check "acme: the production versions table" $?
  # The cycle close.
  qa="$(rshow acme/billing-api qa CHANGELOG.md)"
  dev="$(rshow acme/billing-api developer CHANGELOG.md)"
  eq "qa: [1.1.0] with exactly the published entries" "$(prod_section "$(rshow acme/billing-api main CHANGELOG.md)" 1.1.0)" \
    "$(prod_section "$qa" 1.1.0)"
  eq "qa: no candidate section left" 0 "$(printf '%s\n' "$qa" | grep -c '^## \[1.1.0-rc')"
  printf '%s\n' "$qa" | awk '/^## \[Unreleased\]/ { on = 1; next } /^## / { on = 0 } on' | grep -q '^- The total keeps its cents.$'
  check "qa: the later fix back in Unreleased" $?
  printf '%s\n' "$dev" | awk '/^## \[Unreleased\]/ { on = 1; next } /^## / { on = 0 } on' | grep -q '^- Invoices by e-mail.$'
  check "developer: its work in Unreleased" $?
  eq "developer: [1.1.0] too" "$(prod_section "$qa" 1.1.0)" "$(prod_section "$dev" 1.1.0)"
  rshow acme/billing-api developer package.json | grep -q '"@acme/billing-sdk": "1.1.0"'
  check "developer: the reference made final" $?
  for repo in billing-sdk acme/billing-api acme; do
    git -C "$(promote_remote "$repo")" merge-base --is-ancestor main qa && git -C "$(promote_remote "$repo")" merge-base --is-ancestor qa developer
    check "$repo: main in qa in developer" $?
  done
  # A second cycle close: nothing changes.
  before="$(rrefs billing-sdk) $(rrefs acme/billing-api) $(rrefs acme)"
  log="$(md5sum "$R/projects/acme/billing-api/CHANGELOG.md")"
  promote_order main
  prod_all
  rc_is 0
  has "projects/acme/billing-api: reused v1.1.0"
  eq "no ref moved" "$before" "$(rrefs billing-sdk) $(rrefs acme/billing-api) $(rrefs acme)"
  eq "no file changed" "$log" "$(md5sum "$R/projects/acme/billing-api/CHANGELOG.md")"
}

# AC-12: the first production of a main that holds commits of developer never homologated: main is joined to the
# candidate with its tree, no history rewritten, those commits stay on developer, and a later qa and main promotion
# brings them whole.
test_production_joins_a_main_ahead_of_the_candidate() {
  promote_fixture
  local remote old rc final join
  remote="$(promote_remote globex/shop-web)"
  prod_qa globex --untested globex/shop-web
  rc="$(rsha globex/shop-web v1.0.1-rc.1)"
  old="$(prod_push globex/shop-web developer legacy.txt "- Legacy export.")"
  git -C "$remote" update-ref refs/heads/main "$old"
  prod_push globex/shop-web developer later.txt "- Later work." >/dev/null
  promote main --plan globex
  rc_is 0
  has "join, then promote v1.0.1 from v1.0.1-rc.1"
  has "the first production: main holds"
  promote_order main
  promote main globex --untested globex/shop-web
  rc_is 0
  has "first production: projects/globex/shop-web: main ${old:0:12} joined to v1.0.1-rc.1"
  final="$(rsha globex/shop-web v1.0.1)"
  join="$(git -C "$remote" rev-parse "$final^")"
  eq "the join has the candidate's tree" "$(git -C "$remote" rev-parse "$rc^{tree}")" "$(git -C "$remote" rev-parse "$join^{tree}")"
  eq "main = the candidate + the version commit" "CHANGELOG.md" "$(git -C "$remote" diff --name-only "$rc" main)"
  git -C "$remote" merge-base --is-ancestor "$old" main
  check "no history rewritten: the old main is in the new one" $?
  ! git -C "$remote" cat-file -e "main:legacy.txt" 2>/dev/null
  check "the code never homologated left production" $?
  git -C "$remote" cat-file -e "developer:legacy.txt"
  check "it stays on developer" $?
  # A later promotion brings it whole.
  prod_qa globex --untested globex/shop-web
  promote_order main
  promote main globex --untested globex/shop-web
  rc_is 0
  git -C "$remote" cat-file -e "main:legacy.txt" && git -C "$remote" cat-file -e "main:later.txt"
  check "the later production brings it whole" $?
  eq "every file of developer is on main" "" "$(git -C "$remote" diff --name-only main developer -- . ':!CHANGELOG.md')"
}

# AC-9: interrupted after each step of the production and of the cycle close, then run again: it goes on, with no
# tag duplicated and no version changed twice; a state no step matches stops.
test_production_resumes_after_each_step() {
  promote_fixture
  local remote final qa0 dev0 main0
  remote="$(promote_remote globex/shop-web)"
  prod_qa globex --untested globex/shop-web
  prod_push globex/shop-web developer more.txt "- More." >/dev/null
  # 1. A remote with no atomic push (BR-2 of bugfix-flow): main first, on its own, then the tag; the tag refused, it
  # stops halfway, main on the remote and no tag, and the next run skips main.
  main0="$(rsha globex/shop-web main)"
  git -C "$remote" config receive.advertiseAtomic false
  prod_refuse globex/shop-web "refs/tags/*"
  promote_order main
  promote main globex --untested globex/shop-web
  rc_is 1
  has "pushed refs/heads/main"
  has "stopped after 1 of 2 refs"
  has "/promote main again pushes the rest"
  [ "$(rsha globex/shop-web main)" != "$main0" ]
  check "main moved first" $?
  eq "no tag" none "$(rsha globex/shop-web v1.0.1)"
  prod_refuse globex/shop-web
  git -C "$remote" config receive.advertiseAtomic true
  # 2. Again, the cycle close refused: main tagged, qa and developer as they were.
  qa0="$(rsha globex/shop-web qa)"
  dev0="$(rsha globex/shop-web developer)"
  prod_refuse globex/shop-web "refs/heads/qa|refs/heads/developer"
  promote main globex --untested globex/shop-web
  rc_is 1
  has "refused the cycle close of v1.0.1"
  final="$(rsha globex/shop-web main)"
  [ "$final" != "$main0" ]
  check "main took the version commit" $?
  eq "the tag on main" "$final" "$(rsha globex/shop-web v1.0.1)"
  eq "qa as it was" "$qa0" "$(rsha globex/shop-web qa)"
  # 3. Again, developer refused alone: the cycle close is one atomic push, so qa does not close either.
  prod_refuse globex/shop-web "refs/heads/developer"
  promote main globex --untested globex/shop-web
  rc_is 1
  eq "main did not move again" "$final" "$(rsha globex/shop-web main)"
  eq "qa as it was, with developer" "$qa0" "$(rsha globex/shop-web qa)"
  eq "developer as it was" "$dev0" "$(rsha globex/shop-web developer)"
  # 4. Again, everything taken.
  prod_refuse globex/shop-web
  promote main globex --untested globex/shop-web
  rc_is 0
  has "promotion done"
  eq "one final tag" "v1.0.1" "$(git -C "$remote" tag --list 'v1.0.1' | tr '\n' ' ' | sed 's/ $//')"
  eq "one version commit" 1 "$(git -C "$remote" log --format=%s main | grep -c '^chore(release): v1.0.1$')"
  eq "one final section on developer" 1 "$(rshow globex/shop-web developer CHANGELOG.md | grep -c '^## \[1.0.1\]')"
  git -C "$remote" merge-base --is-ancestor qa developer
  check "qa in developer" $?
  # 5. A state no step matches: main holds a commit developer lacks; nothing moves.
  prod_push globex/shop-web developer next.txt "- Next." >/dev/null
  prod_qa globex --untested globex/shop-web
  prod_push globex/shop-web main hot.txt "- Hot." Fixed >/dev/null
  qa0="$(rrefs globex/shop-web)"
  promote_order main
  promote main globex --untested globex/shop-web
  rc_is 1
  has "main holds commits developer lacks"
  has "the promotion stops before anything changes"
  eq "nothing moved" "$qa0" "$(rrefs globex/shop-web)"
}

# BR-35: a protected main: the push is refused, a pull request is opened from the version commit and nothing is
# tagged; after its merge the same /promote main tags main, on the tree the proof judged, and closes the cycle.
test_production_protected_main_goes_through_a_pull_request() {
  promote_fixture
  local remote before head merged
  remote="$(promote_remote globex/shop-web)"
  prod_qa globex --untested globex/shop-web
  printf '#!/usr/bin/env bash\necho "gh $*" >>"%s/gh.log"\necho https://example.com/acme/shop-web/pull/7\n' "$BASE" >"$BASE/gh.sh"
  chmod +x "$BASE/gh.sh"
  prod_refuse globex/shop-web "refs/heads/main"
  before="$(rsha globex/shop-web main)"
  promote_order main
  OUT="$(cd "$R" && in_flow env CLAUDE_CODE_SESSION_ID="$PSESSION" AIWP_GH="$BASE/gh.sh" bash "$R/scripts/aiwp-cmds.sh" \
    promote main globex --test "$(prod_suite globex/shop-web)" 2>&1)"
  RC=$?
  rc_is 1
  has "pull request https://example.com/acme/shop-web/pull/7 opened from promote-main/v1.0.1"
  grep -q "pr create --base main --head promote-main/v1.0.1" "$BASE/gh.log"
  check "gh opened the pull request" $?
  eq "main unchanged" "$before" "$(rsha globex/shop-web main)"
  eq "nothing tagged" none "$(rsha globex/shop-web v1.0.1)"
  head="$(rsha globex/shop-web refs/heads/promote-main/v1.0.1)"
  # Not merged yet: it waits.
  promote main globex --test "$(prod_suite globex/shop-web)"
  rc_is 1
  has "waits for its merge"
  # The person merges it on the server: a merge commit of the tree of the version commit.
  merged="$(git -C "$remote" commit-tree "$head^{tree}" -p main -p "$head" -m "Merge pull request 7")"
  git -C "$remote" update-ref refs/heads/main "$merged"
  promote main globex --test "$(prod_suite globex/shop-web)"
  rc_is 0
  has "promotion done"
  has "proof: projects/globex/shop-web at ${merged:0:12}: passed, reused from run "
  eq "the tag after the merge, on main" "$merged" "$(rsha globex/shop-web v1.0.1)"
  eq "on the tree the proof judged" "$(git -C "$remote" rev-parse "$head^{tree}")" "$(git -C "$remote" rev-parse "v1.0.1^{tree}")"
  eq "the suite ran once, on the version commit" "globex/shop-web $head" "$(cat "$BASE/suites.$CURRENT.log")"
  git -C "$remote" merge-base --is-ancestor main qa
  check "the cycle closed: main in qa" $?
  # W-2 (BR-26): the branch of the pull request leaves the remote once main holds it, its sha in the log first.
  has "deleted from the remote: promote-main/v1.0.1"
  eq "promote-main/v1.0.1 left the remote" none "$(rsha globex/shop-web refs/heads/promote-main/v1.0.1)"
  grep -q "recorded	done	branch=promote-main/v1.0.1 tip=$head" "$R/.work/merges/globex--shop-web/promote-main.log"
  check "its sha recorded before it left" $?
}

# BR-15, BR-28: a final tag of the version already on another commit is refused before anything moves; so is a
# candidate other than the one the person confirmed.
test_production_refuses_a_tag_on_another_commit() {
  promote_fixture
  local remote before
  remote="$(promote_remote globex/shop-web)"
  prod_qa globex --untested globex/shop-web
  git -C "$remote" tag -a -m elsewhere v1.0.1 "v1.0.0^{commit}"
  before="$(rrefs globex/shop-web)"
  promote_order main
  promote main globex --untested globex/shop-web
  rc_is 1
  has "v1.0.1 exists on another commit"
  has "the promotion stops before anything changes"
  eq "nothing moved" "$before" "$(rrefs globex/shop-web)"
  git -C "$remote" tag -d v1.0.1 >/dev/null
  git -C "$R/projects/globex/shop-web" tag -d v1.0.1 >/dev/null
  before="$(rrefs globex/shop-web)"
  promote main globex --rc globex/shop-web=v1.0.1-rc.9 --untested globex/shop-web
  rc_is 1
  has "the newest candidate of qa is v1.0.1-rc.1, not v1.0.1-rc.9"
  eq "nothing moved either" "$before" "$(rrefs globex/shop-web)"
}

# A-3: inside a session the production needs the person's /promote main: a /promote qa is no such order; outside a
# session it runs. --major has no place in a production.
test_production_needs_the_main_order() {
  promote_fixture
  local before
  prod_qa globex --untested globex/shop-web
  before="$(rrefs globex/shop-web)"
  promote main globex --untested globex/shop-web
  rc_is 1
  has "no /promote from this session yet"
  promote_order qa
  promote main globex --untested globex/shop-web
  rc_is 1
  has "the last /promote was for qa, not main"
  promote_order main
  promote main globex --major globex/shop-web
  rc_is 2
  has "promote main takes no --major"
  eq "nothing moved" "$before" "$(rrefs globex/shop-web)"
  OUT="$(cd "$R" && outside bash "$R/scripts/aiwp-cmds.sh" promote main globex --untested globex/shop-web 2>&1)"
  RC=$?
  rc_is 0
  has "promotion done"
  has "projects/globex/shop-web: v1.0.1 at $(rsha globex/shop-web v1.0.1)"
}

# e2e of git-flow, on the index (index-json part 3, BR-3): a request merged into developer moves to qa with the
# promotion to qa and to main with the production, each in one commit of custom/ "chore(requests): promote 1 requests
# to <qa|main>", pushed; no tag stored, show reads it from git. A commit of custom/ not pushed on the files the move
# takes (the Execution block /promote main commits by path) goes with the push of the move to main, never said to stay
# (W-8 of the merge review of index-json); the move is made in a clone of custom/ (index-moves-in-branch AC-8), and the
# checkout fast-forwards to it.
test_production_moves_the_requests_to_main_and_pushes_them() {
  promote_fixture
  local custom="$R/custom" remote="$BASE/custom.$CURRENT.git" web note
  web="$(rsha globex/shop-web developer)"
  promote_custom "cart globex/shop-web=$web"
  prod_qa globex --untested globex/shop-web
  eq "in qa after the promotion to qa" qa "$(pstatus cart)"
  printf '\n## Execution\n\nDone.\n' >>"$custom/requests/qa/cart.md"
  git -C "$custom" add requests/qa/cart.md
  git -C "$custom" -c user.name=t -c user.email= commit -q -m "docs(requests): cart, its Execution block"
  note="$(git -C "$custom" log -1 --format=%h)"
  promote_order main
  promote main globex --untested globex/shop-web
  rc_is 0
  has "requests to qa: none reached"
  hasnt "attention: custom/ has commits not pushed"
  has "requests to main: committed in custom/"
  has "  request:cart"
  has "with the commits of the checkout of custom/ on the files it moves: 1"
  has "checkout: custom/ fast-forwarded to"
  git -C "$remote" merge-base --is-ancestor "$(git -C "$custom" rev-parse "$note")" main
  check "the Execution block's commit pushed with the move" $?
  hasnt "fatal:"
  eq "in main" main "$(pstatus cart)"
  eq "custom/ clean" "" "$(git -C "$custom" status --porcelain)"
  eq "the commit of the move" "chore(requests): promote 1 requests to main" "$(git -C "$custom" log -1 --format=%s)"
  eq "pushed" "$(git -C "$custom" rev-parse HEAD)" "$(git -C "$remote" rev-parse main)"
  eq "on the remote: in main/" "requests/index.json requests/main/cart.md" \
    "$(git -C "$remote" ls-tree -r --name-only main requests | tr '\n' ' ' | sed 's/ $//')"
  OUT="$(pix show cart)"
  has "repo: globex/shop-web ${web:0:12} tag v1.0.1-rc.1"
  hasnt "missing:"
  eq "no Published line" 0 "$(grep -c '^Published in qa' "$custom/requests/main/cart.md")"
}

# BR-29 of git-flow: a branch that already holds the commit of its cycle close (developer merged main outside the
# flow while the close waited) is kept as it is: no close commit on it, a second run changes nothing.
test_production_cycle_close_keeps_a_branch_already_closed() {
  promote_fixture
  local remote other="$BASE/other.$CURRENT" final dev
  remote="$(promote_remote globex/shop-web)"
  prod_qa globex --untested globex/shop-web
  prod_push globex/shop-web developer more.txt "- More." >/dev/null
  prod_refuse globex/shop-web "refs/heads/qa|refs/heads/developer"
  promote_order main
  promote main globex --untested globex/shop-web
  rc_is 1
  has "refused the cycle close of v1.0.1"
  prod_refuse globex/shop-web
  final="$(rsha globex/shop-web main)"
  rm -rf "$other"
  git clone -q -b developer "$remote" "$other"
  git -C "$other" merge -q --no-edit -X ours -m "Merge main into developer" origin/main
  git -C "$other" push -q origin developer
  dev="$(rsha globex/shop-web developer)"
  git -C "$R/projects/globex/shop-web" fetch -q origin
  promote main globex --untested globex/shop-web
  rc_is 0
  has "closing check: passed"
  eq "qa closed at the final commit" "$final" "$(rsha globex/shop-web qa)"
  eq "developer already holds it: as it was" "$dev" "$(rsha globex/shop-web developer)"
  hasnt "developer gets a close commit"
}

# BR-17: after a production, qa and developer sit on the final release; a /promote qa with nothing new on developer
# reuses its version and tag, and says so: never "already promoted" or "done", which name a candidate of the cycle.
test_production_then_promote_qa_reuses_the_final_release() {
  promote_fixture
  local final
  prod_qa globex --untested globex/shop-web
  promote_order main
  promote main globex --untested globex/shop-web
  rc_is 0
  final="$(rsha globex/shop-web v1.0.1)"
  eq "qa on the final release" "$final" "$(rsha globex/shop-web qa)"
  eq "developer on the final release" "$final" "$(rsha globex/shop-web developer)"
  prod_qa --plan globex
  has "globex/shop-web (selected): reuse v1.0.1 at ${final:0:12}: nothing new on developer since v1.0.1: qa is at its version commit"
  hasnt "done v1.0.1"
  prod_qa globex --untested globex/shop-web
  has "projects/globex/shop-web: reused v1.0.1 at $final"
  hasnt "already promoted: projects/globex/shop-web"
  eq "qa unchanged" "$final" "$(rsha globex/shop-web qa)"
}

# AC-3 of git-flow part 2 (BR-5): the document proof of /promote main. main of billing-sdk holds a README.md and a docs/
# index that link docs/guide.md; its candidate renames that guide and adds a misnamed decision record out of standard.
# Every finding is reported (the links to the renamed guide from the other files, the record's place, its standard by
# validate.sh on the version commit), nothing moves on main, and the stop names /bugfix qa and the rerun. The plan
# names the difference the plan of the proof reads.
test_production_proves_the_documents() {
  promote_fixture
  local other="$BASE/other.$CURRENT" before
  rm -rf "$other"
  git clone -q -b main "$(promote_remote billing-sdk)" "$other"
  mkdir -p "$other/docs/decisions"
  printf '# SDK\n\nSee [the guide](docs/guide.md).\n' >"$other/README.md"
  printf '# Docs\n\n- [Guide](guide.md)\n- [API](api.md)\n- [Decisions](decisions/)\n' >"$other/docs/README.md"
  printf '# Decisions\n' >"$other/docs/decisions/README.md"
  printf '# Guide\n\nThe client retries a failed call once, after one second, and then gives up.\n' >"$other/docs/guide.md"
  printf '# API\n\nIntro.\n\nBADMD legacy\n' >"$other/docs/api.md"
  git -C "$other" add -A
  git -C "$other" commit -q -m "docs: the guide"
  git -C "$other" push -q origin main main:qa main:developer
  git -C "$other" mv docs/guide.md docs/howto.md
  printf '# API\n\nIntro, updated.\n\nBADMD legacy\n' >"$other/docs/api.md"
  mkdir -p "$other/docs/decisions"
  printf '# Retry\n\nBADMD\n' >"$other/docs/decisions/adr-retry.md"
  python3 - "$other/CHANGELOG.md" <<'PY'
import sys
text = open(sys.argv[1], encoding='utf-8').read()
open(sys.argv[1], 'w', encoding='utf-8').write(text.replace('## [Unreleased]\n', '## [Unreleased]\n\n### Changed\n\n- The guide is a how-to.\n', 1))
PY
  git -C "$other" add -A
  git -C "$other" commit -q -m "docs: the how-to"
  git -C "$other" push -q origin HEAD:developer
  prod_qa billing-sdk --untested billing-sdk
  before="$(rrefs billing-sdk)"
  promote main --plan billing-sdk
  has "    difference: main $(rsha billing-sdk main | cut -c1-12)..$(rsha billing-sdk v1.1.0-rc.1 | cut -c1-12) (git -C projects/billing-sdk diff --stat"
  promote_order main
  promote main billing-sdk --untested billing-sdk
  rc_is 1
  has "documents: projects/billing-sdk at"
  has "broken: README.md:3: docs/guide.md (docs/guide.md was renamed to docs/howto.md by this promotion)"
  has "broken: docs/README.md:3: guide.md (docs/guide.md was renamed to docs/howto.md by this promotion)"
  has "place: docs/decisions/adr-retry.md: a decision record is named NNNN-<kebab-title>.md"
  has "place: docs/howto.md: no index of its docs/ folder links it"
  has "  standard: docs/decisions/adr-retry.md:3: error MD999/badmd out of standard"
  # W-6: the debt docs/api.md already had, on a line this promotion did not change, is said and never judged.
  has "pre-existing: standard: docs/api.md:5: error MD999/badmd"
  hasnt "  standard: docs/api.md"
  has "FAILED (above)"
  has "the documents of projects/billing-sdk have findings (above); nothing moved on main and nothing is tagged: fix it by /bugfix qa"
  has "then /promote main again, on that candidate"
  eq "nothing moved on main, no tag" "$before" "$(rrefs billing-sdk)"
  grep -q '^validate --path .work/release-tests/billing-sdk --only markdown --files .* --verbose$' "$R/validate.log"
  check "the standard by validate.sh --verbose (every finding, not the last 30 lines), on the worktree of the version commit" $?
  eq "the documents listed: the ones that differ from main" \
    "listed .work/release-tests/billing-sdk/CHANGELOG.md listed .work/release-tests/billing-sdk/docs/api.md listed .work/release-tests/billing-sdk/docs/decisions/adr-retry.md listed .work/release-tests/billing-sdk/docs/howto.md" \
    "$(grep '^listed ' "$R/validate.log" | tr '\n' ' ' | sed 's/ $//')"
  [ ! -e "$R/.work/release-tests/billing-sdk" ]
  check "the worktree removed" $?
}

# W-5 and W-6 of git-flow part 2: a project with its own layout (no docs/ index, no docs/decisions/) adds a record named
# its own way and a page no index links, and changes a document whose old line is out of the standard: the place is
# never judged by the workspace's layout and the old debt never blocks, so the production goes through; the debt is
# said.
test_production_documents_judge_only_what_the_promotion_wrote() {
  promote_fixture
  local other="$BASE/other.$CURRENT"
  rm -rf "$other"
  git clone -q -b main "$(promote_remote billing-sdk)" "$other"
  printf '# SDK\n\nBADMD legacy\n\nIntro.\n' >"$other/README.md"
  git -C "$other" add -A
  git -C "$other" commit -q -m "docs: the readme"
  git -C "$other" push -q origin main main:qa main:developer
  printf '# SDK\n\nBADMD legacy\n\nIntro, longer.\n' >"$other/README.md"
  mkdir -p "$other/docs/decisions"
  printf '# Cart\n' >"$other/docs/decisions/adr-cart.md"
  printf '# Notes\n' >"$other/docs/notes.md"
  git -C "$other" add -A
  git -C "$other" commit -q -m "docs: notes"
  git -C "$other" push -q origin HEAD:developer
  prod_push billing-sdk developer notes.txt "- Notes on the cart." >/dev/null
  prod_qa billing-sdk --untested billing-sdk
  promote_order main
  promote main billing-sdk --untested billing-sdk
  rc_is 0
  hasnt "place:"
  has "pre-existing: standard: README.md:3: error MD999/badmd"
  has "standard: 0 finding(s) of this promotion, 1 pre-existing (not judged)"
  has "documents: projects/billing-sdk at"
  has "promotion done"
}

# W-14 of git-flow part 2: evidence is never reused from an earlier production cycle, nor for another composition: a
# dependency promoted again makes its dependent's suite run again though the dependent's own tree did not change; within
# the same promotion, a rerun reuses a suite passed on the same code, dependencies, command and composition, and says
# from which run. Every suite runs even when one fails.
test_production_never_reuses_evidence_of_another_cycle() {
  prod_fixture
  local log="$BASE/suites.$CURRENT.log" api_tree
  promote_order main
  prod_all
  rc_is 0
  eq "cycle 1: both suites ran" 2 "$(grep -c . "$log")"
  grep -q "	production	done	run=" "$R/.work/merges/acme--billing-api/promote-main.log"
  check "the finished production ends its cycle in the log" $?
  api_tree="$(rsha acme/billing-api main)"
  # Cycle 2: only the dependency changes.
  prod_push billing-sdk developer backoff.txt "- Backs off between retries." >/dev/null
  prod_qa billing-sdk --untested billing-sdk
  rm -f "$log"
  promote main --plan acme
  has "projects/acme/billing-api (selected): reuse v1.1.0"
  promote_order main
  promote main acme --test "$(prod_suite billing-sdk fail)" --test "$(prod_suite acme/billing-api)" --untested acme
  rc_is 1
  eq "the dependent's tree did not change" "$api_tree" "$(rsha acme/billing-api main)"
  eq "its suite ran again, with the new dependency" 1 "$(grep -c '^acme/billing-api ' "$log")"
  eq "the failing suite did not stop it" 1 "$(grep -c '^billing-sdk ' "$log")"
  hasnt "reused from run"
  has "proof: 1 passed, 1 failed"
  promote main acme --test "$(prod_suite billing-sdk)" --test "$(prod_suite acme/billing-api)" --untested acme
  rc_is 0
  has "proof: projects/acme/billing-api at ${api_tree:0:12}: passed, reused from run "
  has "of this promotion (the same code, dependencies, command and composition)"
  eq "reused within the promotion: not run again" 1 "$(grep -c '^acme/billing-api ' "$log")"
  eq "the dependency ran again once fixed" 2 "$(grep -c '^billing-sdk ' "$log")"
  has "promotion done"
}

# W-14 of git-flow part 2, the cycle marker alone: a passed suite logged before the "production done" of an earlier
# cycle, under the very key the current cycle computes (the same code, dependencies, command and composition), is
# never reused: the suite runs again.
test_production_cycle_end_forgets_evidence_of_the_same_key() {
  prod_fixture
  local log="$BASE/suites.$CURRENT.log" flow="$R/.work/merges/acme--billing-api/promote-main.log"
  promote_order main
  prod_all
  rc_is 0
  prod_push billing-sdk developer backoff.txt "- Backs off between retries." >/dev/null
  prod_qa billing-sdk --untested billing-sdk
  promote main --plan acme
  promote_order main
  rm -f "$log"
  promote main acme --test "$(prod_suite billing-sdk fail)" --test "$(prod_suite acme/billing-api)" --untested acme
  rc_is 1
  eq "cycle 2: the dependent's suite ran and passed" 1 "$(grep -c '^acme/billing-api ' "$log")"
  # The passed evidence of cycle 2, with its key, moved before the line that ended cycle 1.
  python3 - "$flow" <<'PY'
import sys
path = sys.argv[1]
lines = open(path, encoding='utf-8').read().splitlines(keepends=True)
passed = max(i for i, line in enumerate(lines) if line.split('\t')[1:3] == ['proved', 'done'])
moved = lines.pop(passed)
end = max(i for i, line in enumerate(lines) if line.split('\t')[1:3] == ['production', 'done'])
lines.insert(end, moved)
open(path, 'w', encoding='utf-8').writelines(lines)
PY
  check "the evidence of the same key seeded in the earlier cycle" $?
  promote main acme --test "$(prod_suite billing-sdk)" --test "$(prod_suite acme/billing-api)" --untested acme
  rc_is 0
  hasnt "(the same code, dependencies, command and composition)"
  eq "the same key from an earlier cycle: the suite ran again" 2 "$(grep -c '^acme/billing-api ' "$log")"
  has "promotion done"
}
