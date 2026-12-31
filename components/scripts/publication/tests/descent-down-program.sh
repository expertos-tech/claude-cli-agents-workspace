# shellcheck shell=bash disable=SC2016,SC2034,SC2154
# The cases of test-publication.sh: the descent tags, --down-program and fix --branch.
# Sourced by ../test-publication.sh after helpers.sh, in its order: its globals, its helpers and its counts are
# the runner's (SC2034, SC2154); the single quotes keep literal $ on purpose (SC2016).

CASE='descent-usage'
fresh descent-usage
run regularize "$R" --flow "$F" --upper qa --lower developer
rc_is 2
has 'regularize needs a descent template in the flow'
run down "$R" --flow "$F" --carries v1.0.0
rc_is 2
has '--carries needs a descent template in the flow'
descent_flow
run regularize "$R" --flow "$F" --upper main --lower developer
rc_is 2
has 'two adjacent branches of the chain'
run down "$R" --flow "$F" --carries down/v1.0.0
rc_is 2
has 'a descent tag is never a version'
run promote "$R" --flow "$F" --plan "$PASS" --to qa --carries v1.0.0
rc_is 2
has 'promote does not take --carries'
printf '{"remote": "origin", "branches": ["developer", "qa"], "tags": {}, "changelog": "CHANGELOG.md", "proofs": "refs/notes/p", "descent": "{tag}"}' >"$D/bad.json"
run status "$R" --flow "$D/bad.json"
rc_is 2
has 'descent must be a template with {tag} once'

# qa took a fix its way down held back; a person squashes it into developer by hand. Before the squash regularize is
# refused, nothing moved; after it status says the way down is pending, regularize makes the descent tag on developer's
# tip, status says none, and regularize again moves nothing.
CASE='descent-regularize-a-squash-made-by-hand'
fresh descent-regularize
descent_flow
to_qa
g switch -q -c fix/qa origin/qa
change rates.txt rate=2.1 "fix: the candidate's rate"
fix="$(g rev-parse HEAD)"
prove fix/qa origin/qa
run fix "$R" --flow "$F" --plan "$PASS" --on qa --ref fix/qa --hold-down
rc_is 0
has "tag v1.1.0-rc.2 ${fix:0:7}"
before="$(refs)"
run regularize "$R" --flow "$F" --upper qa --lower developer
rc_is 1
has 'developer does not hold the changes of qa'
has 'rates.txt'
has 'nothing moved'
same "$(refs)" "$before" "refs changed"
squash qa developer
dev="$(remote_sha developer)"
g fetch -q origin
run status "$R" --flow "$F"
has "pending: qa holds 1 commit developer lacks"
has "way down: pending"
run regularize "$R" --flow "$F" --upper qa --lower developer
rc_is 0
has "tag down/v1.1.0-rc.2 ${dev:0:7}"
has "regularized: down/v1.1.0-rc.2 on developer at ${dev:0:12}"
has "closing check: passed"
same "$(remote_sha 'down/v1.1.0-rc.2^{commit}')" "$dev" "the descent tag"
same "$(remote_sha developer)" "$dev" "developer moved"
OUT="$(tag_text down/v1.1.0-rc.2)"
has 'down/v1.1.0-rc.2: the way down of v1.1.0-rc.2 into developer, regularized (made outside the flow; its changes already in developer)'
run status "$R" --flow "$F"
has "way down: none"
before="$(refs)"
run regularize "$R" --flow "$F" --upper qa --lower developer
rc_is 0
has "regularized already: developer holds qa (${fix:0:12}); nothing moved"
same "$(refs)" "$before" "refs changed"

# A way down into developer leaves its descent tag in the same push; a later one (qa took a commit with a candidate of
# its own) carrying the same version, whose target holds that tag already, keeps it and makes none.
CASE='descent-down-tags-developer-and-keeps-it'
fresh descent-down
descent_flow
to_qa
g switch -q -c fix/qa origin/qa
change rates.txt rate=2.1 "fix: the candidate's rate"
fix="$(g rev-parse HEAD)"
prove fix/qa origin/qa
run fix "$R" --flow "$F" --plan "$PASS" --on qa --ref fix/qa --hold-down
rc_is 0
run down "$R" --flow "$F"
rc_is 0
has "branch developer"
has "tag down/v1.1.0-rc.2 ${fix:0:7}"
has "published: 1 branch and 1 tag to origin in one atomic push"
has "closing check: passed"
same "$(remote_sha developer)" "$fix" "developer"
same "$(remote_sha 'down/v1.1.0-rc.2^{commit}')" "$fix" "the descent tag"
OUT="$(tag_text down/v1.1.0-rc.2)"
has 'down/v1.1.0-rc.2: the way down of v1.1.0-rc.2 into developer'
g switch -q -c hot origin/qa
change hot.txt y "fix: straight on qa"
g push -q origin HEAD:qa
hot="$(g rev-parse HEAD)"
run status "$R" --flow "$F"
has "way down: none"
git -C "$O" tag -a -m v1.1.0-rc.3 v1.1.0-rc.3 "$hot"
run status "$R" --flow "$F"
has "way down: pending"
run down "$R" --flow "$F" --carries v1.1.0-rc.2
rc_is 0
has "kept: down/v1.1.0-rc.2 on ${fix:0:12}, which developer holds now"
has "published: 1 branch and 0 tags"
same "$(remote_sha developer)" "$hot" "developer"
same "$(remote_sha 'down/v1.1.0-rc.2^{commit}')" "$fix" "the descent tag moved"

# The way down of a fix of main goes in the fix's own push, with the descent tag of the version it carries on the
# commit developer takes.
CASE='descent-fix-tags-its-own-way-down'
fresh descent-fix
descent_flow
to_qa
prove origin/qa origin/main
run promote "$R" --flow "$F" --plan "$PASS" --to main
change other.txt x "feat: developer moves on"
g push -q origin developer
g switch -q -c fix/rate origin/main
version 1.1.1 "Rate rounding"
change rates.txt rate=2.5 "fix: round the rate"
fix="$(g rev-parse HEAD)"
prove fix/rate origin/main
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate
rc_is 0
has "tag v1.1.1 ${fix:0:7}"
has "published: 3 branches and 2 tags to origin in one atomic push"
has "closing check: passed"
dev="$(remote_sha developer)"
has "tag down/v1.1.1 ${dev:0:7}"
same "$(remote_sha 'down/v1.1.1^{commit}')" "$dev" "the descent tag"
OUT="$(tag_text down/v1.1.1)"
has 'down/v1.1.1: the way down of v1.1.1 into developer'
run status "$R" --flow "$F"
has "way down: none"

# A fix of main whose way down into a protected qa is merged by a squash: the rerun makes the descent tag on the commit
# qa took, brings it down to developer, and no way down is left.
CASE='descent-protected-qa-merged-by-a-squash'
fresh descent-pr
descent_flow
to_qa
prove origin/qa origin/main
run promote "$R" --flow "$F" --plan "$PASS" --to main
g switch -q -c fix/rate origin/main
version 1.1.1 "Rate rounding"
change rates.txt rate=2.5 "fix: round the rate"
fix="$(g rev-parse HEAD)"
prove fix/rate origin/main
protect qa
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --pull-request "$PR"
rc_is 0
has "protected: origin/qa (hook declined)"
same "$(remote_sha main)" "$fix" "main"
run down "$R" --flow "$F" --pull-request "$PR"
rc_is 0
side="$(side_of down qa)"
has "pending: pull request $side -> qa"
if remote_sha down/v1.1.1 >/dev/null; then bad "tagged"; else ok; fi
squash "$side" qa
qa="$(remote_sha qa)"
run down "$R" --flow "$F" --pull-request "$PR"
rc_is 0
has "merged: pull request $side -> qa"
has "tag down/v1.1.1 ${qa:0:7}"
has "closing check: passed"
same "$(remote_sha 'down/v1.1.1^{commit}')" "$qa" "the descent tag"
same "$(remote_sha developer)" "$qa" "developer"
same "$(remote_sha main)" "$fix" "main"
OUT="$(tag_text down/v1.1.1)"
has 'down/v1.1.1: the way down of v1.1.1 into qa, its pull request merged by a squash'
run status "$R" --flow "$F"
has "way down: none"

# A promotion to a protected main merged by a squash, with a descent template: the same promote --close run again after
# the merge tags main, closes qa onto the final (a close commit: its tip and the final) and developer onto qa's new
# tip (a fast-forward: developer was where qa was), makes no descent tag, and leaves no way down. The dry run before it
# prints the same branch lines.
CASE='descent-promotion-squashed-settled-by-the-close'
fresh descent-close
descent_flow
to_qa
qa="$(remote_sha qa)"
prove origin/qa origin/main
protect main
run promote "$R" --flow "$F" --plan "$PASS" --to main --close --pull-request "$PR"
rc_is 0
has "pending: pull request promote-main/v1.1.0 -> main"
squash promote-main/v1.1.0 main
final="$(remote_sha main)"
g fetch -q origin
run promote "$R" --flow "$F" --plan "$PASS" --to main --close --pull-request "$PR" --dry-run
rc_is 0
dry="$(grep '^branch ' <<<"$OUT")"
has "branch qa ${qa:0:7}..merge (merge of main)"
has "branch developer ${qa:0:7}..merge (fast-forward to main)"
run promote "$R" --flow "$F" --plan "$PASS" --to main --close --pull-request "$PR"
rc_is 0
has "merged: pull request promote-main/v1.1.0 -> main (${final:0:7})"
has "tag v1.1.0 ${final:0:7}"
has "(merge of main)"
hasnt "down/"
has "closing check: passed"
same "$(grep '^branch ' <<<"$OUT" | sed 's/\.\.[0-9a-f]* /..merge /')" "$dry" "the dry run's branch lines"
same "$(remote_sha 'v1.1.0^{commit}')" "$final" "the tag"
same "$(git -C "$O" rev-list --no-walk --parents qa | cut -d' ' -f2-)" "$qa $final" "the close commit of qa"
same "$(remote_sha developer)" "$(remote_sha qa)" "developer onto qa's close commit"
same "$(git -C "$O" tag -l 'down/*')" "" "a descent tag"
run status "$R" --flow "$F"
has "way down: none"

# One atomic push carries main with v1.4.7, qa's merge of main with the program's v1.4.8-rc.1 and developer's merge of
# qa with the program's tree, and down/v1.4.8-rc.1 on developer; the program saw what each step carries.
CASE='down-program-fix-gives-each-step-its-version'
down_case down-program-fix descent
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --tag v1.4.7 --down-program "$P"
rc_is 0
has "qa takes v1.4.8-rc.1"
has "developer: the title of 1.4.8"
has "(merge of main)"
has "(merge of qa, its version decided)"
has "tag v1.4.7 ${fix:0:7}"
has "published: 3 branches and 3 tags to origin in one atomic push"
has "closing check: passed"
qa="$(remote_sha qa)"
dev="$(remote_sha developer)"
has "tag v1.4.8-rc.1 ${qa:0:7}"
has "tag down/v1.4.8-rc.1 ${dev:0:7}"
same "$(remote_sha main)" "$fix" "main"
same "$(remote_sha 'v1.4.7^{commit}')" "$fix" "the fix's tag"
same "$(git -C "$O" rev-list --no-walk --parents qa | cut -d' ' -f2-)" "$qa_before $fix" "qa's merge"
same "$(remote_sha 'v1.4.8-rc.1^{commit}')" "$qa" "qa's tag"
same "$(tag_text v1.4.8-rc.1)" "v1.4.8-rc.1: includes the fix v1.4.7" "qa's tag message"
same "$(git -C "$O" rev-list --no-walk --parents developer | cut -d' ' -f2-)" "$dev_before $qa" "developer's merge"
same "$(git -C "$O" log -1 --format=%s developer)" "Merge branch 'qa' into developer" "developer's merge message"
same "$(git -C "$O" show developer:CHANGELOG.md | sed -n 3p)" "## 1.4.8 (on developer)" "developer's changelog title"
same "$(git -C "$O" show developer:fix.txt)" "round" "developer holds the fix"
same "$(remote_sha 'down/v1.4.8-rc.1^{commit}')" "$dev" "the descent tag"
same "$(git -C "$O" tag -l 'down/*')" "down/v1.4.8-rc.1" "the descent tags"
OUT="$(down_calls)"
has "--repo $R --branch qa --commit $qa --carries v1.4.7"
has "--repo $R --branch developer --commit "
has " --carries v1.4.8-rc.1"
same "$(wc -l <"$D/down.calls" | tr -d ' ')" 2 "the program's calls"
run status "$R" --flow "$F"
has "way down: none"

# The program fails for developer: refused with its first line of stderr, nothing pushed.
CASE='down-program-failing-refuses-nothing-pushed'
down_case down-program-fail descent
touch "$D/fail-developer"
before="$(git -C "$O" for-each-ref)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --tag v1.4.7 --down-program "$P"
rc_is 1
has "refused: the version of developer on the way down could not be decided: acme: the changelog of developer cannot be read"
hasnt "published:"
same "$(git -C "$O" for-each-ref)" "$before" "the remote changed"
same "$(remote_sha main)" "$(g rev-parse 'v1.4.6^{commit}')" "main moved"
same "$(remote_sha qa)" "$qa_before" "qa moved"
same "$(remote_sha developer)" "$dev_before" "developer moved"

# down --into qa --ref <a resolved merge>: the resolved step takes the program's tag, carrying the newest version tag
# of main's series; developer goes on with its tree.
CASE='down-program-down-into-qa-tags-the-resolved-step'
down_case down-program-into
g push -q origin fix/rate:main
g switch -q --detach origin/qa
g merge -q --no-edit origin/main
resolved="$(g rev-parse HEAD)"
prove "$resolved" origin/qa
run down "$R" --flow "$F" --into qa --ref "$resolved" --plan "$PASS" --down-program "$P"
rc_is 0
has "(merge of main, resolved)"
has "tag v1.4.8-rc.1 ${resolved:0:7}"
has "(merge of qa, its version decided)"
has "closing check: passed"
same "$(remote_sha qa)" "$resolved" "qa"
same "$(remote_sha 'v1.4.8-rc.1^{commit}')" "$resolved" "the resolved step's tag"
same "$(tag_text v1.4.8-rc.1)" "v1.4.8-rc.1: includes the fix v1.4.7" "its message"
same "$(git -C "$O" show developer:CHANGELOG.md | sed -n 3p)" "## 1.4.8 (on developer)" "developer's changelog title"
OUT="$(down_calls)"
has "--repo $R --branch qa --commit $resolved --carries v1.4.6"
has " --carries v1.4.8-rc.1"

# The dry run of the first case says the same branch and tag lines, the tags' messages among them, and pushes nothing.
CASE='down-program-dry-run-says-the-same'
down_case down-program-dry descent
before="$(refs)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --tag v1.4.7 --down-program "$P" --dry-run
rc_is 0
has "qa takes v1.4.8-rc.1"
has "branch qa ${qa_before:0:7}..merge (merge of main)"
has "branch developer ${dev_before:0:7}..version (merge of qa, its version decided)"
has "would tag v1.4.7 ${fix:0:12}: v1.4.7"
has ": v1.4.8-rc.1: includes the fix v1.4.7"
has ": down/v1.4.8-rc.1: the way down of v1.4.8-rc.1 into developer"
has "dry run: would publish 3 branches and 3 tags to origin in one atomic push; nothing published"
same "$(refs)" "$before" "a dry run wrote"
if grep -qE '^would tag v1\.4\.8-rc\.1 [0-9a-f]{12}: v1\.4\.8-rc\.1: includes the fix v1\.4\.7$' <<<"$OUT"; then ok; else
  bad "the dry run's line of v1.4.8-rc.1"
fi
dry="$(mask <<<"$OUT")"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --tag v1.4.7 --down-program "$P"
rc_is 0
same "$(mask <<<"$OUT")" "$dry" "the dry run's branch and tag lines"

# Without --down-program the same fix goes down as before: git's merges, the descent tag of the fix's own version.
CASE='down-program-left-out-as-before'
down_case down-program-none descent
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --tag v1.4.7
rc_is 0
hasnt "its version decided"
hasnt "v1.4.8"
has "published: 3 branches and 2 tags to origin in one atomic push"
dev="$(remote_sha developer)"
same "$(remote_sha 'down/v1.4.7^{commit}')" "$dev" "the descent tag"
same "$(git -C "$O" show developer:CHANGELOG.md | sed -n 3p)" "## 1.4.7" "developer's changelog"
same "$(down_calls)" "" "the program ran"

# A protected qa: its step goes by pull request with the program's tag in the side branch's name; after the merge (a
# merge commit), the rerun tags v1.4.8-rc.1 on the commit qa took, asks the program nothing for qa, and developer's
# step carries it. The same with a squash merge of the pull request.
# --carries by series: qa's candidate made in both series by the program, developer gets one descent tag per series
# carried, all in the fix's one push.
CASE='descent-carries-two-series'
down_case descent-two-series descent
cat >"$P" <<'EOF'
#!/bin/sh
branch=
while [ $# -gt 0 ]; do
  case "$1" in --branch) branch="$2" ;; esac
  shift 2
done
case "$branch" in
qa)
  echo '{"tags": [{"name": "v1.4.8-rc.1", "message": "v1.4.8-rc.1"}, {"name": "vm1.0.0-rc.1", "message": "vm1.0.0-rc.1"}]}'
  ;;
*) echo '{}' ;;
esac
EOF
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --tag v1.4.7 --down-program "$P" --carries vm --carries v
rc_is 0
dev="$(remote_sha developer)"
has "tag down/vm1.0.0-rc.1 ${dev:0:7}"
has "tag down/v1.4.8-rc.1 ${dev:0:7}"
has "published: 3 branches and 5 tags to origin in one atomic push"
has "closing check: passed"
same "$(remote_sha 'down/vm1.0.0-rc.1^{commit}')" "$dev" "the descent tag of vm"
same "$(remote_sha 'down/v1.4.8-rc.1^{commit}')" "$dev" "the descent tag of v"
run status "$R" --flow "$F"
has "way down: none"

# qa's step made again by the program (a new changelog section) and developer at qa's old tip: developer takes qa's
# new commit as it is, no commit of its own on top.
CASE='down-program-fast-forward-takes-the-rewritten-commit'
fresh down-program-rewritten
version 1.4.6 "Rates"
change rates.txt rate=2
g push -q origin developer
prove developer origin/qa
run promote "$R" --flow "$F" --plan "$PASS" --to qa --tag v1.4.6-rc.1
prove origin/qa origin/main
run promote "$R" --flow "$F" --plan "$PASS" --to main --tag v1.4.6
g switch -q -c fix/rate origin/main
change fix.txt round "fix: round the rate"
fix="$(g rev-parse HEAD)"
prove fix/rate origin/main
qa_before="$(remote_sha qa)"
same "$(remote_sha developer)" "$qa_before" "developer at qa's tip"
P="$D/down-program.sh"
cat >"$P" <<'EOF'
#!/bin/sh
repo=
branch=
commit=
while [ $# -gt 0 ]; do
  case "$1" in
  --repo) repo="$2" ;;
  --branch) branch="$2" ;;
  --commit) commit="$2" ;;
  esac
  shift 2
done
case "$branch" in
qa) title='## 1.4.8 (the section of qa)' ;;
developer) title='## unchanged (on developer)' ;;
*) echo '{}'; exit 0 ;;
esac
blob="$(printf '# Changelog\n\n%s\n' "$title" | git -C "$repo" hash-object -w --stdin)"
tree="$({
  git -C "$repo" ls-tree "$commit" | grep -v "	CHANGELOG.md\$"
  printf '100644 blob %s\tCHANGELOG.md\n' "$blob"
} | git -C "$repo" mktree)"
echo "{\"tree\": \"$tree\", \"say\": [\"$branch: $title\"]}"
EOF
chmod +x "$P"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --tag v1.4.7 --down-program "$P"
rc_is 0
has "qa: ## 1.4.8 (the section of qa)"
hasnt "unchanged (on developer)"
has "closing check: passed"
qa="$(remote_sha qa)"
same "$(remote_sha developer)" "$qa" "developer at qa's new commit"
same "$(git -C "$O" rev-parse "$qa^")" "$fix" "qa's commit on the fix"
same "$(git -C "$O" show developer:CHANGELOG.md | sed -n 3p)" "## 1.4.8 (the section of qa)" "developer's changelog"

CASE='down-program-pull-request-keeps-the-step-version'
down_case down-program-pr descent
protect qa
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --tag v1.4.7 --down-program "$P" --pull-request "$PR"
rc_is 0
has "protected: origin/qa (hook declined)"
same "$(remote_sha main)" "$fix" "main"
run down "$R" --flow "$F" --down-program "$P" --pull-request "$PR"
rc_is 0
side="$(side_of down qa)"
same "$side" "down-qa/v1.4.8-rc.1" "the side branch"
has "pending: pull request $side -> qa"
if remote_sha v1.4.8-rc.1 >/dev/null; then bad "tagged"; else ok; fi
same "$(wc -l <"$D/down.calls" | tr -d ' ')" 4 "the program's calls"
merge_pr="$(git -C "$O" commit-tree "$side^{tree}" -p qa -p "$side" -m "Merge pull request $side")"
git -C "$O" update-ref refs/heads/qa "$merge_pr"
run down "$R" --flow "$F" --down-program "$P" --pull-request "$PR"
rc_is 0
has "merged: pull request $side -> qa (${merge_pr:0:7})"
has "tag v1.4.8-rc.1 ${merge_pr:0:7}"
has "deleted: side branch $side"
has "closing check: passed"
same "$(remote_sha 'v1.4.8-rc.1^{commit}')" "$merge_pr" "the tag on the commit qa took"
same "$(tag_text v1.4.8-rc.1)" "v1.4.8-rc.1: includes the fix v1.4.7" "its message"
same "$(remote_sha 'down/v1.4.8-rc.1^{commit}')" "$(remote_sha developer)" "the descent tag"
same "$(wc -l <"$D/down.calls" | tr -d ' ')" 5 "the program's calls"
same "$(tail -n 1 "$D/down.calls" | sed 's/.* --carries //')" "v1.4.8-rc.1" "developer carries"
same "$(find "$R/.git/publication-pending" -type f 2>/dev/null | wc -l | tr -d ' ')" 0 "answers left"
down_case down-program-pr-squash descent
protect qa
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --tag v1.4.7 --down-program "$P" --pull-request "$PR"
rc_is 0
run down "$R" --flow "$F" --down-program "$P" --pull-request "$PR"
rc_is 0
side="$(side_of down qa)"
squash "$side" qa
squashed="$(remote_sha qa)"
run down "$R" --flow "$F" --down-program "$P" --pull-request "$PR"
rc_is 0
has "tag v1.4.8-rc.1 ${squashed:0:7}"
has "closing check: passed"
same "$(remote_sha 'v1.4.8-rc.1^{commit}')" "$squashed" "the tag on the squash commit"
same "$(wc -l <"$D/down.calls" | tr -d ' ')" 5 "the program's calls"
same "$(tail -n 1 "$D/down.calls" | sed 's/.* --carries //')" "v1.4.8-rc.1" "developer carries"

# A remote that takes no atomic push stops the fix after its branches; the rerun takes the program's answers from the
# record (the program would now name another candidate) and pushes the recorded tags.
CASE='down-program-halfway-rerun-takes-the-recorded-answers'
down_case down-program-halfway
no_atomic
touch "$D/count-calls" "$D/no-tags"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --tag v1.4.7 --down-program "$P"
rc_is 1
has "the publication stopped after 3 of 5 refs"
qa="$(remote_sha qa)"
same "$(wc -l <"$D/down.calls" | tr -d ' ')" 2 "the program's calls"
rm -f "$D/no-tags"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --tag v1.4.7 --down-program "$P"
rc_is 0
has "resume: the publication to origin left halfway"
has "qa takes v1.4.8-rc.1"
has "pushed refs/tags/v1.4.8-rc.1 ${qa:0:7}: checked on origin"
has "closing check: passed"
same "$(remote_sha 'v1.4.8-rc.1^{commit}')" "$qa" "the recorded tag"
same "$(tag_text v1.4.8-rc.1)" "v1.4.8-rc.1: includes the fix v1.4.7" "its message"
if remote_sha v1.4.8-rc.3 >/dev/null; then bad "a new answer was used"; else ok; fi
same "$(wc -l <"$D/down.calls" | tr -d ' ')" 2 "the program ran again"
same "$(git -C "$O" show developer:CHANGELOG.md | sed -n 3p)" "## 1.4.8 (on developer)" "developer's changelog title"
same "$(records_left)" 0 "record left"

# fix --branch: main at 1.1.0 with qa and developer on it; the work branch fix-main/total-cents holds the fix 1.1.1,
# proven against main, on the remote too.
WORK_BRANCH='fix-main/total-cents'

CASE='fix-branch-deletes-the-work-branch'
branch_case fix-branch-deletes
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref "$WORK_BRANCH" --branch "$WORK_BRANCH" --log "$D/fix.log"
rc_is 0
has "fix main: ${fix:0:7}, version 1.1.1"
has "deleted: work branch $WORK_BRANCH"
has "published: 3 branches and 1 tag to origin in one atomic push"
has "closing check: passed"
hasnt "attention:"
same "$(remote_sha main)" "$fix" "main"
if remote_sha "refs/heads/$WORK_BRANCH" >/dev/null; then bad "the work branch is on the remote"; else ok; fi
if grep -q '"branch": "fix-main/total-cents".*"step": "deleted"' "$D/fix.log"; then ok; else bad "no deleted step"; fi

CASE='fix-branch-already-gone-is-no-error'
branch_case fix-branch-gone
g push -q origin --delete "$WORK_BRANCH"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref "$WORK_BRANCH" --branch "$WORK_BRANCH"
rc_is 0
has "already gone from the remote: $WORK_BRANCH"
has "published: 3 branches and 1 tag to origin in one atomic push"
has "closing check: passed"
hasnt "deleted: work branch"
hasnt "attention:"
same "$(remote_sha main)" "$fix" "main"

CASE='fix-branch-refuses-a-branch-of-the-flow-or-a-tag'
branch_case fix-branch-refused
before="$(refs)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref "$WORK_BRANCH" --branch main
rc_is 2
has "--branch main: a branch of the flow, never deleted"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref "$WORK_BRANCH" --branch v1.1.0
rc_is 2
has "--branch v1.1.0: a tag, not a work branch"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref "$WORK_BRANCH" --branch "$WORK_BRANCH" --branch other
rc_is 2
has "fix takes one --branch <work branch>"
hasnt "published:"
same "$(refs)" "$before" "refs changed"

CASE='fix-branch-dry-run-deletes-nothing'
branch_case fix-branch-dry-run
before="$(refs)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref "$WORK_BRANCH" --branch "$WORK_BRANCH" --dry-run
rc_is 0
has "would delete: work branch $WORK_BRANCH"
has "dry run: would publish 3 branches and 1 tag"
hasnt "deleted: work branch"
same "$(remote_sha "refs/heads/$WORK_BRANCH")" "$fix" "the work branch"
same "$(refs)" "$before" "refs changed"

# A fix of qa went down to developer with its descent tag; then the production: its version commit on qa, not tagged
# yet when the close is told, holds the fix's tagged commit, whose descent tag developer holds. developer still lacks the
# version commit, so the close fast-forwards it in the same push, never "developer holds main already".
CASE='descent-production-after-a-fix-of-qa-closes-developer'
fresh descent-production
descent_flow
to_qa
g switch -q -c fix/qa origin/qa
change rates.txt rate=2.1 "fix: the candidate's rate"
fix="$(g rev-parse HEAD)"
prove fix/qa origin/qa
run fix "$R" --flow "$F" --plan "$PASS" --on qa --ref fix/qa
rc_is 0
has "tag down/v1.1.0-rc.2 ${fix:0:7}"
same "$(remote_sha developer)" "$fix" "developer took the fix"
g fetch -q origin
g switch -q -c release origin/qa
version 1.1.0 "Billing rates, released"
g add -A
g commit -qm "chore(release): v1.1.0"
vc="$(g rev-parse HEAD)"
prove "$vc" origin/main
g switch -q developer
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$vc" --close
rc_is 0
has "branch developer ${fix:0:7}..${vc:0:7} (fast-forward to main)"
hasnt "close: developer holds main already"
has "closing check: passed"
same "$(remote_sha developer)" "$vc" "developer"
same "$(remote_sha main)" "$vc" "main"
