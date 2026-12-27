# shellcheck shell=bash disable=SC2016,SC2034,SC2154
# The cases of test-publication.sh: the atomic push, a remote that takes none, a fix and its way down, the time limit.
# Sourced by ../test-publication.sh after helpers.sh, in its order: its globals, its helpers and its counts are
# the runner's (SC2034, SC2154); the single quotes keep literal $ on purpose (SC2016).

CASE='atomic-a-rejected-tag-moves-no-branch'
fresh atomic
printf '#!/bin/sh\ncase "$1" in refs/tags/*) echo "acme: no tags"; exit 1;; esac\n' >"$O/hooks/update"
chmod +x "$O/hooks/update"
qa_before="$(remote_sha qa)"
to_qa
rc_is 1
has "rejected the push: nothing published (the push is atomic)"
same "$(remote_sha qa)" "$qa_before" "qa moved"
if g rev-parse --verify --quiet refs/tags/v1.1.0-rc.1 >/dev/null; then bad "local tag written"; else ok; fi

CASE='no-atomic-remote-the-branch-first-then-the-tag'
fresh no-atomic
no_atomic
ready_for_qa
promote_qa
rc_is 0
dev="$(g rev-parse HEAD)"
has "no atomic push: origin does not take one; one ref at a time, the branches first"
has "pushed refs/heads/qa ${dev:0:7}: checked on origin"
has "pushed refs/tags/v1.1.0-rc.1 ${dev:0:7}: checked on origin"
has "published: 1 branch and 1 tag to origin, one ref at a time (origin takes no atomic push)"
same "$(wc -l <"$D/pushes.log" | tr -d ' ')" 2 "pushes"
same "$(pushes)" "refs/heads/qa refs/tags/v1.1.0-rc.1" "order"
same "$(remote_sha qa)" "$dev" "qa"
same "$(remote_sha 'v1.1.0-rc.1^{commit}')" "$dev" "rc tag"
same "$(g rev-parse 'v1.1.0-rc.1^{commit}')" "$dev" "local tag"
same "$(records_left)" 0 "record left"
run promote "$R" --flow "$F" --plan "$PASS" --to qa
rc_is 1
has "nothing to promote: qa already holds developer"

CASE='no-atomic-a-stop-after-the-branch-then-a-rerun-pushes-the-tag'
fresh no-atomic-stop
no_atomic
ready_for_qa
touch "$D/no-tags"
promote_qa
rc_is 1
dev="$(g rev-parse HEAD)"
has "pushed refs/heads/qa ${dev:0:7}: checked on origin"
has "refs/tags/v1.1.0-rc.1 ${dev:0:7} is not on origin: the publication stopped after 1 of 2 refs"
has "rerun the same command to finish it"
has "promote $R --flow $F --plan $PASS --to qa"
same "$(remote_sha qa)" "$dev" "qa"
if remote_sha refs/tags/v1.1.0-rc.1 >/dev/null; then bad "tag on the remote"; else ok; fi
if g rev-parse --verify --quiet refs/tags/v1.1.0-rc.1 >/dev/null; then bad "local tag written"; else ok; fi
same "$(records_left)" 1 "record"
run promote "$R" --flow "$F" --plan "$PASS" --to main
rc_is 1
has "a publication to origin was left halfway (promote --to qa): finish it first"
rm "$D/no-tags" "$D/pushes.log"
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --dry-run
rc_is 0
has "skip refs/heads/qa ${dev:0:7}: already on origin"
has "would push refs/tags/v1.1.0-rc.1 ${dev:0:7}"
has "dry run: would finish publishing 1 branch and 1 tag to origin"
same "$(refs)" "$before" "refs changed"
run promote "$R" --flow "$F" --plan "$PASS" --to qa
rc_is 0
has "resume: the publication to origin left halfway (promote --to qa)"
has "skip refs/heads/qa ${dev:0:7}: already on origin"
has "pushed refs/tags/v1.1.0-rc.1 ${dev:0:7}: checked on origin"
has "published: 1 branch and 1 tag to origin, one ref at a time"
same "$(pushes)" "refs/tags/v1.1.0-rc.1" "only the tag pushed"
same "$(remote_sha 'v1.1.0-rc.1^{commit}')" "$dev" "rc tag"
same "$(g rev-parse 'v1.1.0-rc.1^{commit}')" "$dev" "local tag"
same "$(records_left)" 0 "record left"

CASE='no-atomic-a-tag-at-another-sha-stops-the-rerun-nothing-moved'
fresh no-atomic-other
no_atomic
ready_for_qa
touch "$D/closed"
qa_before="$(remote_sha qa)"
promote_qa
rc_is 1
has "the publication stopped after 0 of 2 refs"
same "$(remote_sha qa)" "$qa_before" "qa moved"
rm "$D/closed"
g push -q origin "$qa_before:refs/tags/v1.1.0-rc.1"
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to qa
rc_is 1
has "a ref is on origin at another sha: stopped, nothing moved"
has "refs/tags/v1.1.0-rc.1 is on origin at ${qa_before:0:7}"
has "rm "
same "$(refs)" "$before" "refs changed"
same "$(remote_sha qa)" "$qa_before" "qa moved"

CASE='no-atomic-a-fix-and-its-way-down-the-branches-first'
fresh no-atomic-fix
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
no_atomic
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate
rc_is 0
has "published: 3 branches and 1 tag to origin, one ref at a time"
same "$(pushes)" "refs/heads/main refs/heads/qa refs/heads/developer refs/tags/v1.1.1" "order"
same "$(remote_sha 'v1.1.1^{commit}')" "$fix" "tag"
if git -C "$O" merge-base --is-ancestor "$fix" developer; then ok; else bad "developer lacks the fix"; fi

CASE='no-atomic-a-fix-stopped-before-its-tag-rerun-keeps-its-merge'
fresh no-atomic-fix-stop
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
no_atomic
touch "$D/no-tags"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate
rc_is 1
has "is not on origin: the publication stopped after 3 of 4 refs"
same "$(records_left)" 1 "record"
merge="$(remote_sha developer)"
same "$(git -C "$O" log -1 --format=%s developer)" "Merge branch 'qa' into developer" "merge message"
rm "$D/no-tags" "$D/pushes.log"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate
rc_is 0
has "resume: the publication to origin left halfway (fix --on main --ref fix/rate)"
has "skip refs/heads/developer ${merge:0:7}: already on origin"
has "branch developer "
has "${merge:0:7} (merge of qa)"
has "pushed refs/tags/v1.1.1 ${fix:0:7}: checked on origin"
has "published: 3 branches and 1 tag to origin, one ref at a time"
has "closing check: passed"
same "$(pushes)" "refs/tags/v1.1.1" "only the tag pushed"
same "$(remote_sha developer)" "$merge" "developer moved"
same "$(records_left)" 0 "record left"

CASE='fix-main-and-its-way-down-in-one-push'
fresh fix-main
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
before="$(refs)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --dry-run
rc_is 0
has "branch qa "
has "(fast-forward to main)"
has "branch developer ${dev_before:0:7}..merge (merge of qa)"
has "dry run: would publish 3 branches and 1 tag"
same "$(refs)" "$before" "refs changed"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate
rc_is 0
has "fix main: ${fix:0:7}, version 1.1.1"
has "tag v1.1.1 ${fix:0:7}"
has "published: 3 branches and 1 tag to origin in one atomic push"
same "$(remote_sha main)" "$fix" "main"
same "$(remote_sha qa)" "$fix" "qa"
same "$(remote_sha 'v1.1.1^{commit}')" "$fix" "tag"
if git -C "$O" merge-base --is-ancestor "$fix" developer; then ok; else bad "developer lacks the fix"; fi
if git -C "$O" merge-base --is-ancestor "$dev_before" developer; then ok; else bad "developer lost its work"; fi
same "$(git -C "$O" log -1 --format=%s developer)" "Merge branch 'qa' into developer" "merge message"
run status "$R" --flow "$F"
has "way down: none"

CASE='fix-main-needs-a-new-version'
fresh fix-version
to_qa
prove origin/qa origin/main
run promote "$R" --flow "$F" --plan "$PASS" --to main
g switch -q -c fix/rate origin/main
change rates.txt rate=2.5 "fix: round the rate"
prove fix/rate origin/main
main_before="$(remote_sha main)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate
rc_is 1
has "version 1.1.0 is not newer than the released 1.1.0"
same "$(remote_sha main)" "$main_before" "main moved"

CASE='fix-qa-takes-the-next-candidate'
fresh fix-qa
to_qa
g switch -q -c fix/qa origin/qa
change rates.txt rate=2.1 "fix: the candidate's rate"
prove fix/qa origin/qa
run fix "$R" --flow "$F" --plan "$PASS" --on qa --ref fix/qa
rc_is 0
has "tag v1.1.0-rc.2 "
has "branch developer"
same "$(remote_sha qa)" "$(g rev-parse fix/qa)" "qa"
same "$(remote_sha developer)" "$(g rev-parse fix/qa)" "developer fast-forward"
same "$(remote_sha main)" "$(g rev-parse origin/main)" "main moved"

CASE='fix-not-built-on-the-tip-needs-the-person'
fresh fix-forced
to_qa
g switch -q -c fix/old main
change rates.txt rate=0 "fix: built on an old qa"
prove fix/old main
qa_before="$(remote_sha qa)"
run fix "$R" --flow "$F" --plan "$PASS" --on qa --ref fix/old
rc_is 1
has "is not built on origin/qa"
has "would drop the 1 commit of qa it lacks"
has "this script never does it"
has "git -C $R push --force-with-lease=refs/heads/qa:$qa_before origin $(g rev-parse fix/old):refs/heads/qa"
same "$(remote_sha qa)" "$qa_before" "qa moved"

CASE='way-down-conflict-refuses-the-next-fix-until-resolved'
fresh conflict
to_qa rate=2
prove origin/qa origin/main
run promote "$R" --flow "$F" --plan "$PASS" --to main
change rates.txt rate=9 "feat: developer's rate"
g push -q origin developer
dev_before="$(remote_sha developer)"
g switch -q -c fix/rate origin/main
version 1.1.1
change rates.txt rate=2.5 "fix: round the rate"
prove fix/rate origin/main
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate
rc_is 0
has "pending: developer cannot take qa"
has "conflict in rates.txt"
has "published: 2 branches and 1 tag"
same "$(remote_sha main)" "$(g rev-parse fix/rate)" "main"
same "$(remote_sha qa)" "$(g rev-parse fix/rate)" "qa"
same "$(remote_sha developer)" "$dev_before" "developer moved"
run status "$R" --flow "$F"
has "pending: qa holds 1 commit developer lacks"
has "way down: pending"
g switch -q -c fix/second origin/qa
version 1.1.2
change other.txt y "fix: another"
prove fix/second origin/qa
run fix "$R" --flow "$F" --plan "$PASS" --on qa --ref fix/second
rc_is 1
has "refused: no fix on qa while a way down is pending: qa holds 1 commit developer lacks"
has "down $R --flow $F"
run promote "$R" --flow "$F" --plan "$PASS" --to qa
rc_is 1
has "no promotion to qa while a way down is pending"
run down "$R" --flow "$F"
rc_is 1
has "pending: developer cannot take qa"
same "$(remote_sha developer)" "$dev_before" "developer moved"
g switch -q --detach origin/developer
g merge -q origin/qa >/dev/null 2>&1
printf 'rate=9.5\n' >"$R/rates.txt"
g add -A
g commit -qm "Merge branch 'qa' into developer"
resolved="$(g rev-parse HEAD)"
run down "$R" --flow "$F" --into developer --ref "$resolved" --plan "$PASS"
rc_is 1
has "has no recorded pass"
prove "$resolved" origin/developer
run down "$R" --flow "$F" --into developer --ref "$resolved" --plan "$PASS"
rc_is 0
has "(merge of qa, resolved)"
same "$(remote_sha developer)" "$resolved" "developer"
run status "$R" --flow "$F"
has "way down: none"
run down "$R" --flow "$F"
rc_is 1
has "nothing to bring down"

CASE='down-brings-a-branch-pushed-from-elsewhere'
fresh down
to_qa
g switch -q --detach origin/main
change hotfix.txt z "fix: pushed to main by hand"
g push -q origin HEAD:main
run down "$R" --flow "$F" --dry-run
rc_is 0
has "branch qa "
has "dry run: would publish 2 branches and 0 tags"
run down "$R" --flow "$F"
rc_is 0
has "published: 2 branches and 0 tags"
if git -C "$O" merge-base --is-ancestor main developer; then ok; else bad "developer lacks main"; fi

CASE='timeout-usage'
fresh timeout-usage
run status "$R" --flow "$F" --timeout 0
rc_is 2
has "--timeout: not a whole number of seconds from 1"
run status "$R" --flow "$F" --timeout soon
rc_is 2
has "--timeout: not a whole number of seconds from 1"
run prove "$R" --flow "$F" --plan "$PASS" --commit developer --base origin/qa --timeout 5
rc_is 2
has "prove does not take --timeout"
run status "$R" --flow "$F" --timeout 30
rc_is 0
has "way down: none"

# A remote that never answers: its upload-pack and receive-pack wait far longer than the limit of 1 second.
CASE='timeout-remote-never-answers'
fresh timeout
version 1.1.0 "Billing rates"
change rates.txt rate=2
g push -q origin developer
prove developer origin/qa
rc_is 0
HANG="$D/hang.sh"
printf '#!/bin/sh\nexec sleep 20\n' >"$HANG"
chmod +x "$HANG"
g config remote.origin.uploadpack "$HANG"
before="$(refs)"
start=$SECONDS
run status "$R" --flow "$F" --timeout 1
rc_is 1
has "refused: git ls-remote origin did not answer within 1 s"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --timeout 1
rc_is 1
has "refused: git fetch origin did not answer within 1 s"
hasnt "published:"
if [ $((SECONDS - start)) -lt 15 ]; then ok; else bad "the calls waited past the limit"; fi
same "$(refs)" "$before" "refs after the refused runs"
g config --unset remote.origin.uploadpack
g config remote.origin.receivepack "$HANG"
qa_before="$(remote_sha qa)"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --timeout 1
rc_is 1
has "refused: git push origin did not answer within 1 s"
has "the push is atomic"
hasnt "published:"
same "$(remote_sha qa)" "$qa_before" "qa after the refused push"
