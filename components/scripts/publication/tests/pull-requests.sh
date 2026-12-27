# shellcheck shell=bash disable=SC2016,SC2034,SC2154
# The cases of test-publication.sh: the pull requests of a protected branch.
# Sourced by ../test-publication.sh after helpers.sh, in its order: its globals, its helpers and its counts are
# the runner's (SC2034, SC2154); the single quotes keep literal $ on purpose (SC2016).

CASE='pr-usage'
fresh pr-usage
protect main
run promote "$R" --flow "$F" --plan "$PASS" --to qa --who "the owner"
rc_is 2
has "--who goes with --pull-request"
run status "$R" --flow "$F" --pull-request "$PR"
rc_is 2
has "status does not take --pull-request"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --pull-request relative/open-pr.sh
rc_is 2
has "--pull-request is not an absolute path"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --pull-request "$D/none.sh"
rc_is 2
has "not an executable file"

CASE='pr-protected-main-without-the-option-is-refused'
fresh pr-none
to_qa
prove origin/qa origin/main
protect main
main_before="$(remote_sha main)"
run promote "$R" --flow "$F" --plan "$PASS" --to main
rc_is 1
has "rejected the push: nothing published (the push is atomic)"
same "$(remote_sha main)" "$main_before" "main moved"
same "$(calls)" 0 "the program ran"

CASE='pr-protected-main-goes-by-pull-request'
fresh pr-main
to_qa
qa="$(remote_sha qa)"
prove origin/qa origin/main
protect main
main_before="$(remote_sha main)"
run promote "$R" --flow "$F" --plan "$PASS" --to main --pull-request "$PR" --who "the owner"
rc_is 0
has "protected: origin/main (hook declined)"
has "side branch promote-main/v1.1.0 ${qa:0:7}"
has "opened: pull request promote-main/v1.1.0 -> main"
has "next: the owner merges the pull request"
same "$(printf '%s\n' "$OUT" | tail -n 1)" "pending: pull request promote-main/v1.1.0 -> main" "last line"
hasnt "published: 1 branch"
same "$(remote_sha main)" "$main_before" "main moved"
same "$(remote_sha promote-main/v1.1.0)" "$qa" "the side branch"
if remote_sha v1.1.0 >/dev/null; then bad "tagged"; else ok; fi
same "$(cat "$CALLS")" "$R|promote-main/v1.1.0|main|promote main: main to ${qa:0:7} v1.1.0|" "the program's arguments"
run promote "$R" --flow "$F" --plan "$PASS" --to main --pull-request "$PR" --who "the owner"
rc_is 0
has "pending: pull request promote-main/v1.1.0 -> main"
same "$(calls)" 1 "the program ran again"
squash promote-main/v1.1.0 main
merged="$(remote_sha main)"
run promote "$R" --flow "$F" --plan "$PASS" --to main --pull-request "$PR" --who "the owner"
rc_is 0
has "merged: pull request promote-main/v1.1.0 -> main (${merged:0:7})"
has "tag v1.1.0 ${merged:0:7}"
has "deleted: side branch promote-main/v1.1.0"
has "closing check: passed"
same "$(remote_sha 'v1.1.0^{commit}')" "$merged" "the tag on the squash"
if remote_sha promote-main/v1.1.0 >/dev/null; then bad "side branch left"; else ok; fi
run status "$R" --flow "$F"
has "way down: none"
version 1.2.0 "More rates"
change rates.txt rate=4
g push -q origin developer
prove developer origin/qa
run promote "$R" --flow "$F" --plan "$PASS" --to qa
rc_is 0
prove origin/qa "$(g merge-base origin/qa origin/main)"
run promote "$R" --flow "$F" --plan "$PASS" --to main
rc_is 1
has "main is not an ancestor of qa"
run promote "$R" --flow "$F" --plan "$PASS" --to main --pull-request "$PR"
rc_is 0
has "protected: origin/main (not a fast-forward: origin/main took its last commits by a squash merge)"
has "next: the person merges the pull request"
has "pending: pull request promote-main/v1.2.0 -> main"

CASE='pr-declined-push-goes-by-pull-request'
fresh pr-declined
to_qa
qa="$(remote_sha qa)"
prove origin/qa origin/main
decline_main
main_before="$(remote_sha main)"
run promote "$R" --flow "$F" --plan "$PASS" --to main --pull-request "$PR"
rc_is 0
has "protected: origin/main (pre-receive hook declined)"
has "opened: pull request promote-main/v1.1.0 -> main"
same "$(printf '%s\n' "$OUT" | tail -n 1)" "pending: pull request promote-main/v1.1.0 -> main" "last line"
same "$(remote_sha main)" "$main_before" "main moved"
same "$(remote_sha promote-main/v1.1.0)" "$qa" "the side branch"
if remote_sha v1.1.0 >/dev/null; then bad "tagged"; else ok; fi
squash promote-main/v1.1.0 main
merged="$(remote_sha main)"
run promote "$R" --flow "$F" --plan "$PASS" --to main --pull-request "$PR"
rc_is 0
has "merged: pull request promote-main/v1.1.0 -> main (${merged:0:7})"
has "tag v1.1.0 ${merged:0:7}"
has "deleted: side branch promote-main/v1.1.0"
has "closing check: passed"
same "$(remote_sha 'v1.1.0^{commit}')" "$merged" "the tag on the merge"

CASE='pr-declined-push-without-the-option-is-refused'
fresh pr-declined-none
to_qa
prove origin/qa origin/main
decline_main
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to main
rc_is 1
has "origin rejected the push: nothing published"
hasnt "pending: pull request"
same "$(refs)" "$before" "refs changed"
same "$(calls)" 0 "the program ran"

# A branch of the remote named like a side branch that no publication made (a fix work branch of the flow): never
# read as a pull request.
CASE='pr-foreign-side-branch-is-not-a-pull-request'
fresh pr-foreign
to_qa
protect
g switch -q -c fix/qa origin/qa
change rates.txt rate=2.1 "fix: the login null"
fix="$(g rev-parse HEAD)"
g push -q origin fix/qa:fix-qa/login-null
prove fix/qa origin/qa
run fix "$R" --flow "$F" --plan "$PASS" --on qa --ref fix/qa --pull-request "$PR"
rc_is 0
hasnt "pending: pull request"
has "tag v1.1.0-rc.2 ${fix:0:7}"
has "closing check: passed"
same "$(remote_sha qa)" "$fix" "qa"
same "$(calls)" 0 "the program ran"

# The whole push declined by a hook touching main: one pull request, for main; qa and developer wait for its merge,
# then the rerun pushes them directly.
CASE='pr-declined-push-main-alone-then-the-way-down-directly'
fresh pr-declined-fix
to_qa
prove origin/qa origin/main
run promote "$R" --flow "$F" --plan "$PASS" --to main
g switch -q -c fix/rate origin/main
version 1.1.1 "Rate rounding"
change rates.txt rate=2.5 "fix: round the rate"
fix="$(g rev-parse HEAD)"
prove fix/rate origin/main
decline_main
qa_before="$(remote_sha qa)"
dev_before="$(remote_sha developer)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --pull-request "$PR"
rc_is 0
has "protected: origin/main (pre-receive hook declined)"
same "$(printf '%s\n' "$OUT" | grep -c '^pending: pull request')" 1 "pull requests"
has "pending: pull request fix-main/v1.1.1 -> main"
same "$(remote_sha qa)" "$qa_before" "qa moved"
same "$(remote_sha developer)" "$dev_before" "developer moved"
if remote_sha v1.1.1 >/dev/null; then bad "tagged"; else ok; fi
git -C "$O" update-ref refs/heads/main "$(remote_sha fix-main/v1.1.1)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --pull-request "$PR"
rc_is 0
has "merged: pull request fix-main/v1.1.1 -> main (${fix:0:7})"
has "tag v1.1.1 ${fix:0:7}"
has "deleted: side branch fix-main/v1.1.1"
has "closing check: passed"
same "$(remote_sha qa)" "$fix" "qa"
if git -C "$O" merge-base --is-ancestor "$fix" developer; then ok; else bad "developer lacks the fix"; fi
same "$(calls)" 1 "the program's calls"

CASE='pr-no-atomic-protected-main-goes-by-pull-request'
fresh pr-no-atomic
to_qa
qa="$(remote_sha qa)"
prove origin/qa origin/main
protect main
no_atomic
main_before="$(remote_sha main)"
run promote "$R" --flow "$F" --plan "$PASS" --to main --pull-request "$PR" --who "the owner"
rc_is 0
has "no atomic push: origin does not take one"
has "protected: origin/main (hook declined)"
has "side branch promote-main/v1.1.0 ${qa:0:7}"
has "pending: pull request promote-main/v1.1.0 -> main"
same "$(remote_sha main)" "$main_before" "main moved"
same "$(remote_sha promote-main/v1.1.0)" "$qa" "the side branch"
same "$(records_left)" 0 "record left"
squash promote-main/v1.1.0 main
merged="$(remote_sha main)"
run promote "$R" --flow "$F" --plan "$PASS" --to main --pull-request "$PR" --who "the owner"
rc_is 0
has "pushed refs/tags/v1.1.0 ${merged:0:7}: checked on origin"
has "deleted: side branch promote-main/v1.1.0"
has "closing check: passed"
same "$(remote_sha 'v1.1.0^{commit}')" "$merged" "the tag on the squash"
if remote_sha promote-main/v1.1.0 >/dev/null; then bad "side branch left"; else ok; fi
same "$(records_left)" 0 "record left"

CASE='pr-another-tree-is-refused'
fresh pr-other
to_qa
prove origin/qa origin/main
protect main
run promote "$R" --flow "$F" --plan "$PASS" --to main --pull-request "$PR"
rc_is 0
c="$(git -C "$O" commit-tree "main^{tree}" -p main -m "something else")"
git -C "$O" update-ref refs/heads/main "$c"
run promote "$R" --flow "$F" --plan "$PASS" --to main --pull-request "$PR"
rc_is 1
has "holds neither the side branch promote-main/v1.1.0"
if remote_sha v1.1.0 >/dev/null; then bad "tagged"; else ok; fi

CASE='pr-way-down-into-a-protected-branch'
fresh pr-fix
to_qa
prove origin/qa origin/main
run promote "$R" --flow "$F" --plan "$PASS" --to main
change other.txt x "feat: developer moves on"
g push -q origin developer
dev_before="$(remote_sha developer)"
g switch -q -c fix/rate origin/main
version 1.1.1 "Rate rounding"
change rates.txt rate=2.5 "fix: round the rate"
fix="$(g rev-parse HEAD)"
prove fix/rate origin/main
protect developer
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --pull-request "$PR"
rc_is 0
has "protected: origin/developer (hook declined)"
has "tag v1.1.1 ${fix:0:7}"
has "published: 2 branches and 1 tag"
hasnt "pending: pull request"
same "$(remote_sha main)" "$fix" "main"
same "$(remote_sha qa)" "$fix" "qa"
same "$(remote_sha developer)" "$dev_before" "developer held"
run down "$R" --flow "$F" --pull-request "$PR"
rc_is 0
side="$(side_of down developer)"
has "pending: pull request $side -> developer"
if git -C "$O" merge-base --is-ancestor "$fix" "$side"; then ok; else bad "the side branch lacks the fix"; fi
squash "$side" developer
run down "$R" --flow "$F" --pull-request "$PR"
rc_is 0
has "merged: pull request $side -> developer"
has "deleted: side branch $side"
has "closing check: passed"
run status "$R" --flow "$F"
has "way down: none"

# qa protected below --on: main and its tag go in one new atomic push, qa and developer held, no pull request; a later
# down --pull-request takes qa by its own pull request, then developer directly.
CASE='pr-fix-holds-a-protected-qa-below-main'
held_fix_ready pr-held-qa
protect qa
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --pull-request "$PR" --log "$L"
rc_is 0
has "protected: origin/qa (hook declined)"
has "pending: main holds 1 commit qa lacks"
has "next: the way down is held (qa protected, by pull request); bring it down with:"
has "published: 1 branch and 1 tag"
has "closing check: passed"
hasnt "pending: pull request"
same "$(remote_sha main)" "$fix" "main"
same "$(remote_sha 'v1.1.1^{commit}')" "$fix" "the tag"
same "$(remote_sha qa)" "$qa_before" "qa held"
same "$(remote_sha developer)" "$dev_before" "developer held"
same "$(git -C "$O" for-each-ref --format='%(refname)' 'refs/heads/fix-qa/*')" "" "a fix-qa side branch"
same "$(calls)" 0 "the program ran"
run down "$R" --flow "$F" --log "$L" --pull-request "$PR"
rc_is 0
has "fix main: fix/rate ${fix:0:7}, from the log, its way down pending"
side="$(side_of down qa)"
has "pending: pull request $side -> qa"
same "$(calls)" 1 "the program's calls"
git -C "$O" update-ref refs/heads/qa "$(remote_sha "$side")"
run down "$R" --flow "$F" --log "$L" --pull-request "$PR"
rc_is 0
has "merged: pull request $side -> qa"
has "closing check: passed"
same "$(remote_sha developer)" "$fix" "developer took the fix directly"
same "$(calls)" 1 "the program's calls"
run status "$R" --flow "$F"
has "way down: none"

# developer protected: main and qa in the one push, developer held; a later down --pull-request opens its pull request.
CASE='pr-fix-holds-a-protected-developer-below-main'
held_fix_ready pr-held-dev
cat >"$F" <<'JSON'
{"remote": "origin", "branches": ["developer", "qa", "main"],
 "tags": {"qa": "v{version}-rc.{n}", "main": "v{version}"},
 "changelog": "CHANGELOG.md", "proofs": "refs/notes/proofs", "descent": "down/{tag}"}
JSON
protect developer
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --pull-request "$PR" --log "$L"
rc_is 0
has "protected: origin/developer (hook declined)"
has "pending: qa holds 1 commit developer lacks"
has "published: 2 branches and 1 tag"
if remote_sha down/v1.1.1 >/dev/null; then bad "developer's descent tag pushed"; else ok; fi
same "$(remote_sha main)" "$fix" "main"
same "$(remote_sha qa)" "$fix" "qa"
same "$(remote_sha developer)" "$dev_before" "developer held"
same "$(calls)" 0 "the program ran"
run down "$R" --flow "$F" --log "$L" --pull-request "$PR"
rc_is 0
side="$(side_of down developer)"
has "pending: pull request $side -> developer"
same "$(calls)" 1 "the program's calls"

# main protected: as before, nothing published, main's pull request opened.
CASE='pr-fix-protected-main-goes-by-pull-request-as-before'
held_fix_ready pr-held-main
protect main
before_main="$(remote_sha main)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --pull-request "$PR"
rc_is 0
has "protected: origin/main (hook declined)"
has "pending: pull request fix-main/v1.1.1 -> main"
hasnt "are held"
same "$(remote_sha main)" "$before_main" "main moved"
same "$(remote_sha qa)" "$qa_before" "qa moved"
if remote_sha v1.1.1 >/dev/null; then bad "tagged"; else ok; fi
same "$(calls)" 1 "the program's calls"

# A fix of qa with developer protected: qa in the one push, developer held.
CASE='pr-fix-of-qa-holds-a-protected-developer'
fresh pr-held-qa-fix
to_qa
g switch -q -c fix/qa origin/qa
change rates.txt rate=2.1 "fix: the candidate's rate"
fix="$(g rev-parse HEAD)"
prove fix/qa origin/qa
dev_before="$(remote_sha developer)"
protect developer
run fix "$R" --flow "$F" --plan "$PASS" --on qa --ref fix/qa --pull-request "$PR"
rc_is 0
has "protected: origin/developer (hook declined)"
has "tag v1.1.0-rc.2 ${fix:0:7}"
has "pending: qa holds 1 commit developer lacks"
same "$(remote_sha qa)" "$fix" "qa"
same "$(remote_sha developer)" "$dev_before" "developer held"
same "$(calls)" 0 "the program ran"

# The dry run prints the plan with nothing pushed.
CASE='pr-fix-held-dry-run-pushes-nothing'
held_fix_ready pr-held-dry
protect qa
before="$(refs)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --pull-request "$PR" --dry-run
rc_is 0
has "branch main"
has "dry run: would publish"
same "$(refs)" "$before" "a dry run wrote nothing"
same "$(calls)" 0 "the program ran"

# main and qa protected: once main's pull request merged, the resume tags main and holds qa and developer, with no
# side branch and no pull request for qa; the work branch is deleted.
CASE='pr-fix-resume-holds-a-protected-qa-below-main'
resumed_fix_ready pr-resume-held-qa main qa
rc_is 0
has "merged: pull request $side -> main (${fix:0:7})"
has "protected: origin/qa (hook declined)"
has "pending: main holds 1 commit qa lacks"
has "next: the way down is held (qa protected, by pull request); bring it down with:"
has "--pull-request $PR"
has "tag v1.1.1 ${fix:0:7}"
has "deleted: side branch $side"
has "deleted: work branch fix/rate"
has "published: 0 branches and 1 tag"
has "closing check: passed"
hasnt "pending: pull request"
same "$(remote_sha 'v1.1.1^{commit}')" "$fix" "the tag"
same "$(remote_sha main)" "$fix" "main"
same "$(remote_sha qa)" "$qa_before" "qa held"
same "$(remote_sha developer)" "$dev_before" "developer held"
same "$(git -C "$O" for-each-ref --format='%(refname)' 'refs/heads/fix-qa/*')" "" "a fix-qa side branch"
same "$(calls)" 1 "the program's calls"
if remote_sha refs/heads/fix/rate >/dev/null; then bad "the work branch is on the remote"; else ok; fi
if grep -q '"run": "fix main".*"step": "pushed".*"target": "main"' "$L"; then ok; else bad "no pushed step of main"; fi

# Then down --pull-request takes qa by its own pull request; after its merge, a rerun takes developer down and ends
# the way down.
CASE='pr-fix-resume-held-qa-then-down'
resumed_fix_ready pr-resume-held-down main qa
rc_is 0
run down "$R" --flow "$F" --log "$L" --pull-request "$PR"
rc_is 0
has "fix main: fix/rate ${fix:0:7}, from the log, its way down pending"
down_side="$(side_of down qa)"
has "pending: pull request $down_side -> qa"
case "$down_side" in down-qa/*) ok ;; *) bad "the side branch: $down_side" ;; esac
same "$(calls)" 2 "the program's calls"
git -C "$O" update-ref refs/heads/qa "$(remote_sha "$down_side")"
run down "$R" --flow "$F" --log "$L" --pull-request "$PR"
rc_is 0
has "merged: pull request $down_side -> qa"
has "closing check: passed"
same "$(remote_sha developer)" "$fix" "developer took the fix"
same "$(calls)" 2 "the program's calls"
run status "$R" --flow "$F"
has "way down: none"

# main alone protected: the resume publishes the tag and the whole way down in one push, the work branch deleted.
CASE='pr-fix-resume-takes-the-way-down-with-only-main-protected'
resumed_fix_ready pr-resume-main-only main
rc_is 0
has "merged: pull request $side -> main (${fix:0:7})"
has "published: 2 branches and 1 tag to origin in one atomic push"
has "deleted: work branch fix/rate"
has "closing check: passed"
hasnt "protected:"
hasnt "the way down is held"
same "$(remote_sha qa)" "$fix" "qa"
same "$(remote_sha developer)" "$fix" "developer"
same "$(remote_sha 'v1.1.1^{commit}')" "$fix" "the tag"
same "$(calls)" 1 "the program's calls"
if remote_sha refs/heads/fix/rate >/dev/null; then bad "the work branch is on the remote"; else ok; fi

CASE='pr-down-into-a-protected-branch'
fresh pr-down
to_qa
g switch -q -c hot origin/qa
change hot.txt y "fix: straight on qa"
g push -q origin HEAD:qa
hot="$(g rev-parse HEAD)"
protect developer
run down "$R" --flow "$F" --pull-request "$PR"
rc_is 0
has "side branch down-developer/${hot:0:7} ${hot:0:7}"
has "pending: pull request down-developer/${hot:0:7} -> developer"
git -C "$O" update-ref refs/heads/developer "$hot"
run down "$R" --flow "$F" --pull-request "$PR"
rc_is 0
has "merged: pull request down-developer/${hot:0:7} -> developer (${hot:0:7})"
has "deleted: side branch down-developer/${hot:0:7}"
has "closing check: passed"
if remote_sha down-developer/"${hot:0:7}" >/dev/null; then bad "side branch left"; else ok; fi

# A promotion's pull request merged in each way a host merges it: a squash (one commit with its tree), a merge commit
# (main then holds a commit qa lacks: its way down goes in the same push), a rebase or fast-forward (main at the side
# branch's commit). Each time the tag goes on main's tip, no way down is left and the order is spent.
for mode in squash merge rebase; do
  CASE=pr-promotion-merged-by-$mode
  fresh "pr-merged-by-$mode"
  to_qa
  qa="$(remote_sha qa)"
  prove origin/qa origin/main
  protect main
  OF="$D/orders"
  order "$OF" promote main
  run promote "$R" --flow "$F" --plan "$PASS" --to main --pull-request "$PR" --order "$OF"
  rc_is 0
  has "pending: pull request promote-main/v1.1.0 -> main"
  case "$mode" in
  squash) squash promote-main/v1.1.0 main ;;
  merge)
    c="$(git -C "$O" commit-tree "promote-main/v1.1.0^{tree}" -p main -p promote-main/v1.1.0 -m "Merge pull request 1")"
    git -C "$O" update-ref refs/heads/main "$c"
    ;;
  rebase) git -C "$O" update-ref refs/heads/main "$qa" ;;
  esac
  merged="$(remote_sha main)"
  run promote "$R" --flow "$F" --plan "$PASS" --to main --pull-request "$PR" --order "$OF"
  rc_is 0
  has "merged: pull request promote-main/v1.1.0 -> main (${merged:0:7})"
  has "tag v1.1.0 ${merged:0:7}"
  has "closing check: passed"
  has "order spent: line 1 of $OF"
  same "$(remote_sha 'v1.1.0^{commit}')" "$merged" "the tag"
  if [ "$mode" = merge ]; then
    has "branch qa ${qa:0:7}..${merged:0:7} (fast-forward to main)"
    has "branch developer ${qa:0:7}..${merged:0:7} (fast-forward to qa)"
    has "published: 2 branches and 1 tag"
    same "$(remote_sha qa)" "$merged" "qa"
    same "$(remote_sha developer)" "$merged" "developer"
  else
    hasnt "branch qa"
    has "published: 0 branches and 1 tag"
    same "$(remote_sha qa)" "$qa" "qa moved"
  fi
  run status "$R" --flow "$F"
  has "way down: none"
done

# A promotion merged by a merge commit while developer, protected too, has moved on: its way down goes to developer by a
# pull request of its own, nothing published; while that one is open the run is pending and opens nothing more; once
# merged, qa takes main's tip, main is tagged, both side branches are deleted and the order is spent.
CASE='pr-promotion-merged-by-merge-into-a-protected-developer'
fresh pr-merged-protected-developer
to_qa
qa="$(remote_sha qa)"
prove origin/qa origin/main
change other.txt x "feat: developer moves on"
g push -q origin developer
protect main developer
OF="$D/orders"
order "$OF" promote main
run promote "$R" --flow "$F" --plan "$PASS" --to main --pull-request "$PR" --order "$OF"
rc_is 0
has "pending: pull request promote-main/v1.1.0 -> main"
c="$(git -C "$O" commit-tree "promote-main/v1.1.0^{tree}" -p main -p promote-main/v1.1.0 -m "Merge pull request 1")"
git -C "$O" update-ref refs/heads/main "$c"
merged="$(remote_sha main)"
run promote "$R" --flow "$F" --plan "$PASS" --to main --pull-request "$PR" --order "$OF"
rc_is 0
side="$(side_of promote developer)"
has "merged: pull request promote-main/v1.1.0 -> main (${merged:0:7})"
has "protected: origin/developer (hook declined)"
has "pending: pull request $side -> developer"
hasnt "closing check"
same "$(calls)" 2 "the program's calls"
if remote_sha v1.1.0 >/dev/null; then bad "tagged"; else ok; fi
same "$(wc -l <"$OF" | tr -d ' ')" "1" "the order spent"
run promote "$R" --flow "$F" --plan "$PASS" --to main --pull-request "$PR" --order "$OF"
rc_is 0
has "nothing published: a pull request is still open, nothing tagged"
has "pending: pull request $side -> developer"
same "$(calls)" 2 "the program ran again"
same "$(side_of promote developer)" "$side" "another side branch"
same "$(remote_sha qa)" "$qa" "qa moved"
if remote_sha v1.1.0 >/dev/null; then bad "tagged"; else ok; fi
c="$(git -C "$O" commit-tree "$side^{tree}" -p developer -p "$side" -m "Merge pull request 2")"
git -C "$O" update-ref refs/heads/developer "$c"
run promote "$R" --flow "$F" --plan "$PASS" --to main --pull-request "$PR" --order "$OF"
rc_is 0
has "merged: pull request $side -> developer (${c:0:7})"
has "branch qa ${qa:0:7}..${merged:0:7} (fast-forward to main)"
has "tag v1.1.0 ${merged:0:7}"
has "deleted: side branch promote-main/v1.1.0"
has "deleted: side branch $side"
has "closing check: passed"
has "order spent: line 1 of $OF"
same "$(calls)" 2 "the program ran again"
same "$(remote_sha qa)" "$merged" "qa"
same "$(remote_sha developer)" "$c" "developer"
same "$(side_of promote developer)$(side_of promote main)" "" "side branches left"
run status "$R" --flow "$F"
has "way down: none"

# The same for promote --ref: a merged pull request of an earlier version commit is refused, and completed by the
# command it names.
CASE='pr-promote-refuses-an-earlier-side-branch'
fresh pr-earlier-promote
version_commit v1.1.0-rc.1
prove "$vc" origin/qa
protect qa
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref "$vc" --pull-request "$PR"
rc_is 0
has "pending: pull request promote-qa/v1.1.0-rc.1 -> qa"
squash promote-qa/v1.1.0-rc.1 qa
g switch -q --detach "$vc^"
version 1.1.0 "Billing rates, again"
g add -A
g commit -qm "chore(release): v1.1.0-rc.1"
vc2="$(g rev-parse HEAD)"
prove "$vc2" origin/qa
g switch -q developer
g fetch -q origin
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref "$vc2" --pull-request "$PR"
rc_is 1
earlier="the pull request promote-qa/v1.1.0-rc.1 -> qa merged is of an earlier publication"
has "refused: $earlier, not of --ref ${vc2:0:7}"
has "promote $R --flow $F --plan $PASS --to qa --ref $vc --pull-request $PR"
same "$(refs)" "$before" "a refusal moved a ref"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref "$vc" --pull-request "$PR"
rc_is 0
has "tag v1.1.0-rc.1"
has "closing check: passed"
same "$(remote_sha developer)" "$vc" "developer"

# A merged side branch of an earlier promote --to qa, never completed, met by a promote --to main: the command it
# names is the promotion to qa (the --to of that publication, not this run's), with no --close, and it completes it.
CASE='pr-promote-names-the-level-of-an-earlier-side-branch'
fresh pr-earlier-promote-level
version_commit v1.1.0-rc.1
prove "$vc" origin/qa
protect qa
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref "$vc" --pull-request "$PR"
rc_is 0
has "pending: pull request promote-qa/v1.1.0-rc.1 -> qa"
squash promote-qa/v1.1.0-rc.1 qa
g switch -q --detach "$vc"
version 1.1.0 "Billing rates, released"
g add -A
g commit -qm "chore(release): v1.1.0"
vc2="$(g rev-parse HEAD)"
prove "$vc2" origin/main
g switch -q developer
g fetch -q origin
main_before="$(remote_sha main)"
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$vc2" --close --pull-request "$PR"
rc_is 1
has "refused: the pull request promote-qa/v1.1.0-rc.1 -> qa merged is of an earlier publication, not of --ref ${vc2:0:7}"
has "promote $R --flow $F --plan $PASS --to qa --ref $vc --pull-request $PR"
hasnt "--to main --ref $vc"
hasnt "--close"
same "$(refs)" "$before" "a refusal moved a ref"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref "$vc" --pull-request "$PR"
rc_is 0
has "merged: pull request promote-qa/v1.1.0-rc.1 -> qa"
has "tag v1.1.0-rc.1"
has "closing check: passed"
same "$(remote_sha developer)" "$vc" "developer"
same "$(remote_sha main)" "$main_before" "main moved"
if remote_sha v1.1.0 >/dev/null; then bad "tagged final"; else ok; fi
