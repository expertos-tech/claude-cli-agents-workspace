# shellcheck shell=bash disable=SC2016,SC2034,SC2154
# The cases of test-publication.sh: adopt and --follow-local.
# Sourced by ../test-publication.sh after helpers.sh, in its order: its globals, its helpers and its counts are
# the runner's (SC2034, SC2154); the single quotes keep literal $ on purpose (SC2016).

CASE='adopt-creates-the-branch-once'
no_qa adopt
run status "$R" --flow "$F"
rc_is 2
has "the remote origin holds no branch qa"
main="$(remote_sha main)"
before="$(refs)"
run adopt "$R" --flow "$F" --branch qa --at origin/main --dry-run
rc_is 0
has "branch qa would be created at ${main:0:7}"
has "pending: qa holds 1 commit developer lacks"
has "dry run: would create qa on origin by a plain push; nothing published"
same "$(refs)" "$before" "the dry run wrote"
run adopt "$R" --flow "$F" --branch qa --at origin/main --log "$D/run.log"
rc_is 0
has "branch qa created at ${main:0:7}"
has "pending: qa holds 1 commit developer lacks"
hasnt "pending: main holds"
has "closing check: passed"
same "$(remote_sha qa)" "$main" "qa on the remote"
same "$(g rev-parse origin/qa)" "$main" "origin/qa here"
same "$(remote_sha main)" "$main" "main moved"
if grep -qF '"run": "adopt qa"' "$D/run.log" && grep -qF '"step": "pushed"' "$D/run.log"; then ok; else bad "no pushed step logged"; fi
run adopt "$R" --flow "$F" --branch qa --at origin/main
rc_is 0
has "branch qa present at ${main:0:7}"
hasnt "created"
run status "$R" --flow "$F"
rc_is 0
has "pending: qa holds 1 commit developer lacks"

CASE='adopt-refusals'
no_qa adopt-refused
main="$(remote_sha main)"
change outside.txt z "feat: only on developer"
outside="$(g rev-parse HEAD)"
before="$(refs)"
run adopt "$R" --flow "$F" --branch qa --at "$outside"
rc_is 1
has "refused: --at ${outside:0:7} is not held by origin/main"
same "$(refs)" "$before" "a refusal wrote"
run adopt "$R" --flow "$F" --branch qa --at origin/main~1
rc_is 0
has "branch qa created at"
has "pending: main holds 1 commit qa lacks"
run adopt "$R" --flow "$F" --branch qa --at origin/main
rc_is 1
has "refused: origin/qa is at"
has "adopt never moves a branch"
run adopt "$R" --flow "$F" --branch main --at origin/main
rc_is 2
has "not a branch of the chain below the last"
run adopt "$R" --flow "$F" --at origin/main
rc_is 2
has "adopt needs one --branch <name>"
run adopt "$R" --flow "$F" --branch qa
rc_is 2
has "adopt needs --at"
run adopt "$R" --flow "$F" --branch qa --at origin/main --order "$D/orders.jsonl"
rc_is 2
has "adopt does not take --order"
run adopt "$R" --flow "$F" --branch qa --at origin/main --tag v9.9.9
rc_is 2
has "adopt does not take --tag"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --at origin/main
rc_is 2
has "promote does not take --at"

# qa at a commit only developer has, the code published in QA that main lacks: created there, the way down from main
# left pending.
CASE='adopt-at-a-commit-only-the-branch-below-holds'
no_qa adopt-below
change only-dev.txt d "feat: published in QA, not in production"
g push -q origin developer
dev="$(remote_sha developer)"
run adopt "$R" --flow "$F" --branch qa --at origin/developer --log "$D/run.log"
rc_is 0
has "branch qa created at ${dev:0:7}"
has "pending: main holds 1 commit qa lacks"
hasnt "pending: qa holds"
same "$(remote_sha qa)" "$dev" "qa on the remote"
same "$(remote_sha developer)" "$dev" "developer moved"
if grep -qF '"branch": "developer", "repo"' "$D/run.log" && grep -qF '"run": "adopt qa"' "$D/run.log"; then ok; else bad "no pushed step from developer"; fi

# A commit neither developer nor main holds: refused, nothing created.
CASE='adopt-at-a-commit-neither-branch-holds'
no_qa adopt-neither
change stray.txt s "feat: never pushed"
stray="$(g rev-parse HEAD)"
before="$(refs)"
run adopt "$R" --flow "$F" --branch qa --at "$stray"
rc_is 1
has "refused: --at ${stray:0:7} is not held by origin/main"
has "nor by origin/developer"
same "$(refs)" "$before" "a refusal wrote"
if remote_sha refs/heads/qa >/dev/null; then bad "qa created"; else ok; fi

CASE='adopt-the-branch-above-moved'
no_qa adopt-moved
main="$(remote_sha main)"
g switch -q -c later origin/main
change later.txt w "fix: later on main"
later="$(g rev-parse HEAD)"
g push -q origin HEAD:refs/keep/later
g switch -q developer
# The remote moves main as it takes the creation of qa: another publication during the adoption.
printf '#!/bin/sh\ngit update-ref refs/heads/main %s\n' "$later" >"$O/hooks/post-receive"
chmod +x "$O/hooks/post-receive"
mkdir -p "$D/locks"
run adopt "$R" --flow "$F" --branch qa --at origin/main --lock "$D/locks"
rc_is 1
has "refused: origin/main moved during the adoption (${main:0:7} to ${later:0:7})"
if [ -d "$D/locks/lock" ]; then bad "lock left"; else ok; fi

CASE='adopt-the-new-branch-moved'
no_qa adopt-new-moved
main="$(remote_sha main)"
dev="$(remote_sha developer)"
# The remote takes the creation of qa, then someone moves qa to developer before the adoption reads it again.
printf '#!/bin/sh\ngit update-ref refs/heads/qa %s\n' "$dev" >"$O/hooks/post-receive"
chmod +x "$O/hooks/post-receive"
run adopt "$R" --flow "$F" --branch qa --at origin/main
rc_is 1
has "refused: origin/qa is at ${dev:0:7}, not at ${main:0:7}: someone moved it meanwhile; nothing else changed"
hasnt "closing check"
same "$(remote_sha qa)" "$dev" "qa where the other one put it"
same "$(g rev-parse -q --verify refs/remotes/origin/qa)" "$dev" "the remote-tracking ref shows where qa is"

CASE='follow-local-fast-forwards'
fix_ready follow-ff
qa_local="$(g rev-parse qa)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --dry-run --follow-local
rc_is 0
has "local developer would follow origin/developer (its new commit is made at the push)"
has "local qa ${qa_local:0:7}..${fix:0:7} would be moved (fast-forward)"
same "$(g rev-parse qa)" "$qa_local" "the dry run moved qa"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --follow-local
rc_is 0
dev="$(remote_sha developer)"
has "local developer "
has "(fast-forward, in $R)"
has "local qa ${qa_local:0:7}..${fix:0:7} (fast-forward)"
has "local main "
hasnt "attention:"
has "closing check: passed"
same "$(g rev-parse developer)" "$dev" "local developer"
same "$(g rev-parse qa)" "$fix" "local qa"
same "$(g rev-parse main)" "$fix" "local main"
same "$(g rev-parse 'v1.1.1^{commit}')" "$fix" "local tag"
same "$(g symbolic-ref --short HEAD)" "developer" "checked out"
same "$(cat "$R/rates.txt")" "rate=2.5" "the working tree"
same "$(g status --porcelain)" "" "the working tree is clean"

# The promotion already on the remote, the local qa and its tag behind: --follow-local brings them up, exit 0.
CASE='follow-local-nothing-to-push-catches-up'
fresh follow-caught-up
to_qa
qa_remote="$(remote_sha qa)"
qa_local="$(g rev-parse qa)"
g tag -d v1.1.0-rc.1 >/dev/null
run promote "$R" --flow "$F" --plan "$PASS" --to qa --follow-local
rc_is 0
hasnt "nothing to promote"
has "local qa ${qa_local:0:7}..${qa_remote:0:7} (fast-forward)"
same "$(g rev-parse qa)" "$qa_remote" "local qa"
same "$(g rev-parse 'v1.1.0-rc.1^{commit}')" "$qa_remote" "local tag"
run promote "$R" --flow "$F" --plan "$PASS" --to qa
rc_is 1
has "nothing to promote"

CASE='follow-local-leaves-a-branch-ahead'
fix_ready follow-ahead
change local.txt l "feat: only here"
ahead="$(g rev-parse HEAD)"
qa_local="$(g rev-parse qa)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --follow-local
rc_is 0
has "attention: local developer (${ahead:0:7}) holds 1 commit origin/developer lacks: left as it is"
has "log --oneline"
has "local qa ${qa_local:0:7}..${fix:0:7} (fast-forward)"
has "closing check: passed"
same "$(g rev-parse developer)" "$ahead" "local developer moved"

CASE='follow-local-leaves-changes-it-would-touch'
fix_ready follow-dirty
dev_local="$(g rev-parse developer)"
printf 'rate=9\n' >"$R/rates.txt"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --follow-local
rc_is 0
has "attention: local developer (${dev_local:0:7}) was not moved to"
has "merge --ff-only"
has "closing check: passed"
same "$(g rev-parse developer)" "$dev_local" "local developer moved"
same "$(cat "$R/rates.txt")" "rate=9" "the uncommitted change"

CASE='follow-local-off-moves-nothing'
fix_ready follow-off
dev_local="$(g rev-parse developer)"
qa_local="$(g rev-parse qa)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate
rc_is 0
hasnt "local "
hasnt "attention:"
same "$(g rev-parse developer)" "$dev_local" "local developer moved"
same "$(g rev-parse qa)" "$qa_local" "local qa moved"

CASE='follow-local-creates-and-tags'
fresh follow-create
version 1.1.0 "Billing rates"
change rates.txt rate=2
g push -q origin developer
prove developer origin/qa
g branch -q -D qa
g tag -a -m wrong v1.1.0-rc.1 HEAD~1
run promote "$R" --flow "$F" --plan "$PASS" --to qa --follow-local
rc_is 0
dev="$(remote_sha developer)"
has "local qa created at ${dev:0:7}"
has "attention: local tag v1.1.0-rc.1 is on"
has "tag -d v1.1.0-rc.1"
has "closing check: passed"
same "$(g rev-parse qa)" "$dev" "local qa"
run status "$R" --flow "$F" --follow-local
rc_is 2
has "status does not take --follow-local"
run check "$R" --flow "$F" --branch qa="$dev" --follow-local
rc_is 2
has "check does not take --follow-local"

CASE='follow-local-adopt'
no_qa follow-adopt
main="$(remote_sha main)"
run adopt "$R" --flow "$F" --branch qa --at origin/main --follow-local
rc_is 0
has "branch qa created at ${main:0:7}"
has "local qa created at ${main:0:7}"
same "$(g rev-parse qa)" "$main" "local qa"

# A merged pull request of an earlier fix, run again with another --ref: refused before anything moves, naming the
# earlier side branch and the command that completes it, the order unspent; that command completes it.
CASE='pr-fix-refuses-an-earlier-side-branch'
fix_ready pr-earlier-fix
protect main
OF="$D/orders"
order "$OF" bugfix main
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --pull-request "$PR" --order "$OF"
rc_is 0
has "pending: pull request fix-main/v1.1.1 -> main"
squash fix-main/v1.1.1 main
g fetch -q origin
g switch -q -c fix/other origin/main
version 1.1.2 "Rate cap"
change cap.txt cap=9 "fix: cap the rate"
other="$(g rev-parse HEAD)"
prove fix/other origin/main
g switch -q developer
before="$(refs)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/other --pull-request "$PR" --order "$OF"
rc_is 1
has "refused: the pull request fix-main/v1.1.1 -> main merged is of an earlier publication, not of --ref ${other:0:7}"
has "fix $R --flow $F --plan $PASS --on main --ref $fix --pull-request $PR --order $OF"
hasnt "closing check"
hasnt "tag v1.1.1"
same "$(refs)" "$before" "a refusal moved a ref"
same "$(wc -l <"$OF" | tr -d ' ')" "1" "a refusal spent the order"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref "$fix" --pull-request "$PR" --order "$OF"
rc_is 0
has "merged: pull request fix-main/v1.1.1 -> main"
has "tag v1.1.1"
has "closing check: passed"
has "order spent: line 1 of $OF"
same "$(remote_sha 'v1.1.1^{tree}')" "$(g rev-parse "$fix^{tree}")" "the tag on fix A's tree"
