# shellcheck shell=bash disable=SC2016,SC2034,SC2154
# The cases of test-publication.sh: promote --ref and --from.
# Sourced by ../test-publication.sh after helpers.sh, in its order: its globals, its helpers and its counts are
# the runner's (SC2034, SC2154); the single quotes keep literal $ on purpose (SC2016).

CASE='ref-promote-moves-the-branch-below-and-the-target'
fresh ref-promote
version_commit v1.1.0-rc.1
prove "$vc" origin/qa
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref "$vc" --dry-run
rc_is 0
has "branch developer"
has "(version commit on developer)"
has "dry run: would publish 2 branches and 1 tag"
same "$(remote_sha developer)" "$(g rev-parse HEAD~1)" "a dry run moved developer"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref "$vc"
rc_is 0
has "promote qa: ${vc:0:7} on developer"
has "tag v1.1.0-rc.1 ${vc:0:7}"
has "published: 2 branches and 1 tag to origin in one atomic push"
has "closing check: passed"
same "$(remote_sha developer)" "$vc" "developer"
same "$(remote_sha qa)" "$vc" "qa"
same "$(remote_sha 'v1.1.0-rc.1^{commit}')" "$vc" "the tag"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref "$vc"
rc_is 1
has "nothing to promote: developer and qa are at ${vc:0:7}"

CASE='ref-promote-resumes-by-the-remote-state'
fresh ref-resume
version_commit "vm1.0.0-rc.1 v1.1.0-rc.1"
prove "$vc" origin/qa
g push -q origin "$vc:refs/heads/developer" "$vc:refs/heads/qa"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref "$vc" --tag v1.1.0-rc.1 --tag vm1.0.0-rc.1
rc_is 0
has "branch developer ${vc:0:7} (already on origin)"
has "branch qa ${vc:0:7} (already on origin)"
has "published: 0 branches and 2 tags"
has "closing check: passed"
same "$(remote_sha 'vm1.0.0-rc.1^{commit}')" "$vc" "the maintenance tag"
same "$(remote_sha 'v1.1.0-rc.1^{commit}')" "$vc" "the product tag"
fresh ref-resume-template
version_commit v1.1.0-rc.1
g push -q origin "$vc:refs/heads/developer" "$vc:refs/heads/qa"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref "$vc"
rc_is 1
has "against any base (no proof recorded)"
prove "$vc" "$vc^"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref "$vc"
rc_is 0
has "published: 0 branches and 1 tag"
same "$(remote_sha 'v1.1.0-rc.1^{commit}')" "$vc" "the tag"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref "$vc"
rc_is 1
has "nothing to promote"
hasnt "v1.1.0-rc.2"

CASE='ref-fixes-on-the-version-commit'
fresh ref-fixes
version_commit v1.1.0-rc.1
prove "$vc" origin/qa
change rates.txt rate=3 "fix: the rate"
change notes.txt n "fix: the notes"
last="$(g rev-parse HEAD)"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref "$last"
rc_is 1
has "${last:0:7} has no recorded pass"
prove "$last" origin/qa
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref "$last"
rc_is 0
has "on the version commit ${vc:0:7}: fix: the rate"
has "on the version commit ${vc:0:7}: fix: the notes"
has "published: 2 branches and 1 tag to origin in one atomic push"
has "closing check: passed"
same "$(remote_sha developer)" "$last" "developer"
same "$(remote_sha qa)" "$last" "qa"
same "$(remote_sha 'v1.1.0-rc.1^{commit}')" "$last" "the tag"

CASE='ref-fixes-resume-by-the-remote-state'
fresh ref-fixes-resume
version_commit v1.1.0-rc.1
change rates.txt rate=3 "fix: the rate"
last="$(g rev-parse HEAD)"
prove "$last" origin/qa
g push -q origin "$last:refs/heads/developer" "$last:refs/heads/qa"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref "$last" --tag v1.1.0-rc.1
rc_is 0
has "published: 0 branches and 1 tag"
same "$(remote_sha 'v1.1.0-rc.1^{commit}')" "$last" "the tag"

CASE='ref-fixes-refused-with-a-merge-or-off-the-tip'
fresh ref-fixes-merge
version_commit v1.1.0-rc.1
g switch -q -c side
change side.txt s "fix: aside"
g switch -q developer
change rates.txt rate=3 "fix: the rate"
g merge -q --no-ff -m "Merge side" side
last="$(g rev-parse HEAD)"
prove "$last" origin/qa
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref "$last"
rc_is 1
has "is not one commit on origin/developer"
same "$(refs)" "$before" "refs changed"
fresh ref-fixes-off
change early.txt e "feat: not on the remote"
version 1.1.0
change notes.txt n "chore(release): v1.1.0-rc.1"
change rates.txt rate=3 "fix: the rate"
last="$(g rev-parse HEAD)"
prove "$last" origin/qa
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref "$last"
rc_is 1
has "is not one commit on origin/developer"
has "the parents of its version commit"
same "$(refs)" "$before" "refs changed"

CASE='ref-fixes-on-the-production'
fresh ref-fixes-main
to_qa
rc="$(remote_sha qa)"
change version.txt 1.1.0 "chore(release): v1.1.0"
change rates.txt rate=3 "fix: the rate"
last="$(g rev-parse HEAD)"
prove "$last" origin/main
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$last" --close
rc_is 0
has "closing check: passed"
same "$(remote_sha main)" "$last" "main"
same "$(remote_sha qa)" "$last" "qa"
same "$(remote_sha developer)" "$last" "developer"
same "$(remote_sha 'v1.1.0^{commit}')" "$last" "the tag"

CASE='ref-fixes-on-a-past-candidate'
past_version ref-fixes-past
g switch -q --detach "$vc"
change rates.txt rate=9 "fix: the rate"
last="$(g rev-parse HEAD)"
g switch -q developer
prove "$last" origin/main
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$last" --close
rc_is 0
has "kept: qa holds 1 commit after ${rc:0:12}: they stay out"
has "closing check: passed"
same "$(remote_sha main)" "$last" "main"
if git -C "$O" merge-base --is-ancestor "$last" developer; then ok; else bad "developer lacks the fix"; fi

CASE='ref-promote-refused-off-the-tip'
fresh ref-off
version_commit v1.1.0-rc.1
prove "$vc" origin/qa
g switch -q --detach origin/developer
change other.txt x "feat: pushed from elsewhere"
g push -q origin HEAD:developer
g switch -q developer
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref "$vc"
rc_is 1
has "is not built on origin/developer"
has "never forces a push"
has "cherry-pick ${vc}"
hasnt "push --force"
same "$(refs)" "$before" "refs changed"
fresh ref-grandparent
change rates.txt rate=2
version 1.1.0
change notes.txt n "chore(release): v1.1.0-rc.1"
vc="$(g rev-parse HEAD)"
prove "$vc" origin/qa
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref "$vc"
rc_is 1
has "is not one commit on origin/developer"
same "$(refs)" "$before" "refs changed"
fresh ref-subject
version_commit v9.9.9
prove "$vc" origin/qa
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref "$vc"
rc_is 1
has "is not the version commit of this publication"
has "not 'chore(release): v1.1.0-rc.1'"
same "$(refs)" "$before" "refs changed"
change rates.txt rate=3 "fix: the rate"
last="$(g rev-parse HEAD)"
prove "$last" origin/qa
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref "$last"
rc_is 1
has "is not the version commit of this publication"
same "$(refs)" "$before" "refs changed"

CASE='ref-past-candidate-main-takes-it'
past_candidate ref-past
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$rc"
rc_is 0
has "promote main: ${rc:0:7} in the history of qa ${qa_tip:0:7}, version 1.1.0"
has "kept: qa holds 1 commit after ${rc:0:12}: they stay out"
has "tag v1.1.0 ${rc:0:7}"
has "published: 1 branch and 1 tag to origin in one atomic push"
has "closing check: passed"
hasnt "branch qa"
same "$(remote_sha main)" "$rc" "main"
same "$(remote_sha 'v1.1.0^{commit}')" "$rc" "the tag"
same "$(remote_sha qa)" "$qa_tip" "qa"
same "$(remote_sha developer)" "$dev_tip" "developer"

CASE='ref-past-candidate-close-leaves-developer'
past_candidate ref-past-close developer
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$rc" --close
rc_is 0
has "kept: qa holds 1 commit after ${rc:0:12}: they stay out"
has "close: qa holds main already"
has "close: developer holds main already"
has "published: 1 branch and 1 tag to origin in one atomic push"
has "closing check: passed"
same "$(remote_sha main)" "$rc" "main"
same "$(remote_sha qa)" "$qa_tip" "qa"
same "$(remote_sha developer)" "$dev_tip" "developer"

CASE='ref-past-candidate-side-branch-refused'
past_candidate ref-past-side
g switch -q -c side "$rc"
change side.txt s "feat: off the candidate"
side="$(g rev-parse HEAD)"
prove "$side" origin/main
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$side"
rc_is 1
has "is not built on origin/qa"
hasnt "kept:"
same "$(refs)" "$before" "refs changed"

CASE='ref-past-candidate-dry-run-moves-nothing'
past_candidate ref-past-dry
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$rc" --dry-run
rc_is 0
has "promote main: ${rc:0:7} in the history of qa ${qa_tip:0:7}, version 1.1.0"
has "kept: qa holds 1 commit after ${rc:0:12}: they stay out"
has "dry run: would publish 1 branch and 1 tag to origin in one atomic push; nothing published"
same "$(refs)" "$before" "a dry run moved a ref"

CASE='ref-past-version-commit-close-merges-main-into-qa'
past_version ref-past-version-close
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$vc" --close
rc_is 0
has "promote main: ${vc:0:7} on ${rc:0:7} in the history of qa ${qa_tip:0:7}, version 1.1.0"
has "kept: qa holds 1 commit after ${rc:0:12}: they stay out"
has "tag v1.1.0 ${vc:0:7}"
has "branch qa ${qa_tip:0:7}.."
has "(merge of main)"
hasnt "way down left"
has "closing check: passed"
same "$(remote_sha main)" "$vc" "main"
same "$(remote_sha 'v1.1.0^{commit}')" "$vc" "the tag"
same "$(remote_sha 'qa^1')" "$qa_tip" "qa moved only by the close merge"
if git -C "$O" merge-base --is-ancestor "$vc" qa; then ok; else bad "qa lacks the version commit"; fi
if git -C "$O" merge-base --is-ancestor "$vc" developer; then ok; else bad "developer lacks the version commit"; fi

CASE='ref-past-version-commit-without-close-leaves-the-way-down'
past_version ref-past-version-open
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$vc"
rc_is 0
has "kept: qa holds 1 commit after ${rc:0:12}: they stay out"
has "way down left: main holds 1 commit qa lacks: "
has "closing check: passed"
same "$(remote_sha main)" "$vc" "main"
same "$(remote_sha 'v1.1.0^{commit}')" "$vc" "the tag"
same "$(remote_sha qa)" "$qa_tip" "qa"
same "$(remote_sha developer)" "$dev_tip" "developer"
run status "$R" --flow "$F"
has "pending: main holds 1 commit qa lacks"
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to qa
rc_is 1
has "no promotion to qa while a way down is pending: main holds 1 commit qa lacks"
same "$(refs)" "$before" "refs changed"

CASE='ref-past-two-commits-off-qa-refused'
past_candidate ref-past-two
g switch -q --detach "$rc"
change side.txt s "feat: off the candidate"
change version.txt 1.1.0 "chore(release): v1.1.0"
two="$(g rev-parse HEAD)"
g switch -q developer
prove "$two" origin/main
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$two"
rc_is 1
has "is not built on origin/qa"
hasnt "kept:"
same "$(refs)" "$before" "refs changed"

CASE='ref-from-fetches-the-commit'
fresh ref-from
W="$D/billing-api-release"
git clone -q -b developer "$O" "$W"
printf '# Changelog\n\n## 1.1.0\n\n- Billing rates.\n' >"$W/CHANGELOG.md"
git -C "$W" add -A
git -C "$W" commit -qm "chore(release): v1.1.0-rc.1"
vc="$(git -C "$W" rev-parse HEAD)"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref "$vc" --from "$W" --dry-run
rc_is 2
has "a dry run fetches nothing"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref "$vc" --from "$W"
rc_is 1
has "fetched ${vc:0:7} from $W"
has "no recorded pass"
same "$(g cat-file -t "$vc")" commit "the commit in the repository"
prove "$vc" origin/qa
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref HEAD --from "$W"
rc_is 0
hasnt "fetched"
has "published: 2 branches and 1 tag"
same "$(remote_sha qa)" "$vc" "qa"
same "$(remote_sha developer)" "$vc" "developer"
git -C "$W" fetch -q origin
git -C "$W" switch -q -c fix/rate origin/main
printf '# Changelog\n\n## 1.0.1\n\n- Rate rounding.\n' >"$W/CHANGELOG.md"
git -C "$W" commit -qam "fix: round the rate"
fx="$(git -C "$W" rev-parse HEAD)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --from "$W"
rc_is 1
has "fetched ${fx:0:7} from $W"
prove "$fx" origin/main
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref "$fx" --from "$W"
rc_is 0
same "$(remote_sha main)" "$fx" "main"

CASE='ref-from-usage'
fresh ref-usage
run promote "$R" --flow "$F" --plan "$PASS" --to qa --from "$D"
rc_is 2
has "--from goes with --ref"
run status "$R" --flow "$F" --from "$D"
rc_is 2
has "status does not take --from"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref HEAD --from relative
rc_is 2
has "--from is not an absolute path"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref no-such --from "$R"
rc_is 2
has "--ref no-such: no such commit in --from"
