# shellcheck shell=bash disable=SC2016,SC2034,SC2154
# The cases of test-publication.sh: a repository with no remote.
# Sourced by ../test-publication.sh after helpers.sh, in its order: its globals, its helpers and its counts are
# the runner's (SC2034, SC2154); the single quotes keep literal $ on purpose (SC2016).

CASE='local-fix-moves-main-and-tags-it'
local_ready local-fix
same "$(g rev-parse main)" "$(g rev-parse qa)" "main promoted"
same "$(g rev-parse 'v1.1.0^{commit}')" "$(g rev-parse main)" "the release tag"
same "$(g rev-parse 'v1.1.0-rc.1^{commit}')" "$(g rev-parse qa)" "the candidate tag"
run status "$R" --flow "$F"
rc_is 0
has "remote: local"
has "way down: none"
main_before="$(g rev-parse main)"
dev_before="$(g rev-parse developer)"
before="$(refs)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --dry-run
rc_is 0
has "branch main ${main_before:0:7}..${fix:0:7} (fix)"
has "branch developer ${dev_before:0:7}..merge (merge of qa)"
has "dry run: would publish 3 branches and 1 tag to local in one atomic push; nothing published"
same "$(refs)" "$before" "the dry run wrote"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --log "$D/run.log"
rc_is 0
has "fix main: ${fix:0:7}, version 1.1.1"
has "tag v1.1.1 ${fix:0:7}"
has "published: 3 branches and 1 tag to local in one atomic push"
has "closing check: passed"
hasnt "attention:"
same "$(g rev-parse main)" "$fix" "local main"
same "$(g rev-parse qa)" "$fix" "local qa"
same "$(g cat-file -t v1.1.1)" "tag" "an annotated tag"
same "$(g rev-parse 'v1.1.1^{commit}')" "$fix" "the tag"
if g merge-base --is-ancestor "$fix" developer && g merge-base --is-ancestor "$dev_before" developer; then ok; else bad "developer lacks the fix or its work"; fi
same "$(g log -1 --format=%s developer)" "Merge branch 'qa' into developer" "merge message"
same "$(cat "$R/rates.txt")" "rate=2.5" "the working tree of developer"
same "$(g status --porcelain)" "" "the working tree is clean"
same "$(g remote)" "" "a remote appeared"
same "$(git -C "$O" for-each-ref)" "$OREFS" "the old remote was written"
if grep -qF '"step": "pushed"' "$D/run.log" && grep -qF '"step": "tagged"' "$D/run.log"; then ok; else bad "steps not logged"; fi
run check "$R" --flow "$F" --branch "main=$fix" --tag "v1.1.1=$fix" --down
rc_is 0
has "closing check: passed"
run status "$R" --flow "$F"
has "branch main ${fix:0:7} v1.1.1"
has "way down: none"

CASE='local-refusals'
local_ready local-refused
printf 'rate=9\n' >"$R/billing.conf"
before="$(refs)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate
rc_is 1
has "refused: developer is checked out in $R with changes not committed: nothing published"
has "M billing.conf"
same "$(refs)" "$before" "a refusal moved a ref"
g checkout -q -- billing.conf
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --pull-request "$PASS"
rc_is 2
has '--pull-request needs a remote: the flow has "remote": null'
g switch -q -c fix/old qa~1
change rates.txt rate=0 "fix: built on an old qa"
g switch -q developer
prove fix/old qa~1
qa_before="$(g rev-parse qa)"
run fix "$R" --flow "$F" --plan "$PASS" --on qa --ref fix/old
rc_is 1
has "is not built on local/qa"
has "git -C $R update-ref refs/heads/qa $(g rev-parse fix/old) $qa_before"
hasnt "push --force"
same "$(g rev-parse qa)" "$qa_before" "qa moved"

CASE='local-adopt-creates-the-branch'
local_ready local-adopt
g branch -q -D qa
main="$(g rev-parse main)"
run status "$R" --flow "$F"
rc_is 2
has "the remote local holds no branch qa"
run adopt "$R" --flow "$F" --branch qa --at main
rc_is 0
has "branch qa created at ${main:0:7}"
has "closing check: passed"
same "$(g rev-parse qa)" "$main" "local qa"
run adopt "$R" --flow "$F" --branch qa --at main
rc_is 0
has "branch qa present at ${main:0:7}"

CASE='local-follow-local-does-nothing-more'
local_ready local-follow
main_before="$(g rev-parse main)"
moves="$(g reflog show --format=%H refs/heads/main | wc -l | tr -d ' ')"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --follow-local
rc_is 0
has "published: 3 branches and 1 tag to local in one atomic push"
has "closing check: passed"
hasnt "attention:"
hasnt "local main"
hasnt "local qa"
hasnt "local developer"
hasnt "local tag"
same "$(g rev-parse main)" "$fix" "local main"
same "$(g rev-parse qa)" "$fix" "local qa"
same "$(g reflog show --format=%H refs/heads/main | wc -l | tr -d ' ')" "$((moves + 1))" "main moved more than once"
same "$(g status --porcelain)" "" "the working tree is clean"
# shellcheck disable=SC2001  # a pattern of seven digits
with="$(sed 's/[0-9a-f]\{7\}/<sha>/g' <<<"$OUT")"
local_ready local-follow-off
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate
rc_is 0
# shellcheck disable=SC2001  # a pattern of seven digits
same "$with" "$(sed 's/[0-9a-f]\{7\}/<sha>/g' <<<"$OUT")" "the output with --follow-local"

CASE='local-close-fast-forwards-the-branches-below'
fresh local-close
g remote remove origin
OREFS="$(git -C "$O" for-each-ref)"
printf '{"remote": null, "branches": ["developer", "qa", "main"], "tags": {"qa": "v{version}-rc.{n}", "main": "v{version}"}, "changelog": "CHANGELOG.md", "proofs": "refs/notes/proofs"}' >"$F"
version 1.1.0 "Billing rates"
change rates.txt rate=2
prove developer qa
run promote "$R" --flow "$F" --plan "$PASS" --to qa
g switch -q -c release qa
version 1.1.0 "Billing rates, released"
g add -A
g commit -qm "chore(release): v1.1.0"
vc="$(g rev-parse HEAD)"
prove "$vc" main
g switch -q developer
qa_before="$(g rev-parse qa)"
same "$(g rev-parse developer)" "$qa_before" "developer where qa is"
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$vc" --close --dry-run
rc_is 0
has "branch developer ${qa_before:0:7}..${vc:0:7} (fast-forward to main)"
has "dry run: would publish 3 branches and 1 tag to local in one atomic push; nothing published"
same "$(refs)" "$before" "a dry run wrote"
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$vc" --close --log "$D/run.log"
rc_is 0
has "branch qa ${qa_before:0:7}..${vc:0:7} (version commit on qa)"
has "branch developer ${qa_before:0:7}..${vc:0:7} (fast-forward to main)"
has "tag v1.1.0 ${vc:0:7}"
has "published: 3 branches and 1 tag to local in one atomic push"
has "closing check: passed"
hasnt "attention:"
same "$(g rev-parse developer)" "$vc" "local developer"
same "$(g rev-parse qa)" "$vc" "local qa"
same "$(g rev-parse main)" "$vc" "local main"
same "$(g rev-parse 'v1.1.0^{commit}')" "$vc" "the tag"
if grep -q '"step": "close"' "$D/run.log"; then ok; else bad "no close step in the log"; fi
if grep -qF "Billing rates, released" "$R/CHANGELOG.md"; then ok; else bad "the working tree of developer"; fi
same "$(g status --porcelain)" "" "the working tree is clean"
same "$(git -C "$O" for-each-ref)" "$OREFS" "the old remote was written"
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$vc" --close
rc_is 0
has "already closed: every branch below main holds ${vc:0:7}"
same "$(refs)" "$before" "a second run moved a ref"

CASE='local-promote-moves-the-branch-then-creates-the-tag'
local_to_qa_ready local-promote
dev="$(g rev-parse developer)"
qa_before="$(g rev-parse qa)"
moves="$(g reflog show --format=%H refs/heads/qa | wc -l | tr -d ' ')"
run promote "$R" --flow "$F" --plan "$PASS" --to qa
rc_is 0
has "branch qa ${qa_before:0:7}..${dev:0:7}"
has "tag v1.1.0-rc.1 ${dev:0:7}"
has "published: 1 branch and 1 tag to local in one atomic push"
has "closing check: passed"
hasnt "refused:"
hasnt "attention:"
same "$(g rev-parse qa)" "$dev" "local qa"
same "$(g cat-file -t v1.1.0-rc.1)" "tag" "an annotated tag"
same "$(g rev-parse 'v1.1.0-rc.1^{commit}')" "$dev" "the tag"
same "$(g reflog show --format=%H refs/heads/qa | wc -l | tr -d ' ')" "$((moves + 1))" "qa moved more than once"
same "$(g remote)" "" "a remote appeared"

# The tag of the publication made locally on another object between the read and the write: the tag's command fails,
# the branch moved before it is put back, nothing published.
CASE='local-a-tag-there-meanwhile-puts-the-branch-back'
local_to_qa_ready local-tag-meanwhile
dev="$(g rev-parse developer)"
qa_before="$(g rev-parse qa)"
main="$(g rev-parse main)"
meanwhile qa "$dev" refs/tags/v1.1.0-rc.1 "$main"
run promote "$R" --flow "$F" --plan "$PASS" --to qa
rc_is 1
has "refused: local rejected the push: nothing published (the push is atomic)"
has "refs/tags/v1.1.0-rc.1"
hasnt "left moved:"
hasnt "published:"
same "$(g rev-parse qa)" "$qa_before" "qa left moved"
same "$(g rev-parse 'v1.1.0-rc.1^{commit}')" "$main" "the tag made meanwhile"
if [ -e "$D/meanwhile" ]; then ok; else bad "the tag was not made meanwhile"; fi

# A branch moved between the read and the write, the last one the publication moves: its lease fails, every ref moved
# before it is put back, no tag made.
CASE='local-a-branch-moved-meanwhile-moves-nothing'
local_ready local-branch-meanwhile
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --dry-run
rc_is 0
order="$(sed -n 's/^branch \([a-z]*\) .*/\1/p' <<<"$OUT")"
first="$(head -n 1 <<<"$order")"
last="$(tail -n 1 <<<"$order")"
same "$(wc -l <<<"$order" | tr -d ' ')" "3" "the branches of the fix"
root="$(g rev-list --max-parents=0 HEAD)"
before="$(g for-each-ref --format='%(refname) %(objectname)' refs/heads refs/tags | grep -v "^refs/heads/$last ")"
first_new="$(sed -n "s/^branch $first [0-9a-f]*\.\.\([0-9a-f]*\).*/\1/p" <<<"$OUT")"
meanwhile "$first" "$first_new" "refs/heads/$last" "$root"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate
rc_is 1
has "refused: local rejected the push: nothing published (the push is atomic)"
has "refs/heads/$last"
hasnt "left moved:"
hasnt "published:"
same "$(g for-each-ref --format='%(refname) %(objectname)' refs/heads refs/tags | grep -v "^refs/heads/$last ")" "$before" \
  "a ref left moved"
same "$(g rev-parse "$last")" "$root" "the branch moved meanwhile"
if g rev-parse --verify --quiet refs/tags/v1.1.1 >/dev/null; then bad "the tag made"; else ok; fi
if [ -e "$D/meanwhile" ]; then ok; else bad "the branch was not moved meanwhile"; fi
