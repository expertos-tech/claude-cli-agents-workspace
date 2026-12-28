# shellcheck shell=bash disable=SC2016,SC2034,SC2154
# The cases of test-publication.sh: the closing check, the lock and the log.
# Sourced by ../test-publication.sh after helpers.sh, in its order: its globals, its helpers and its counts are
# the runner's (SC2034, SC2154); the single quotes keep literal $ on purpose (SC2016).

CASE='check-usage'
fresh check-usage
run check "$R" --flow "$F"
rc_is 2
has "check needs --branch"
run check "$R" --flow "$F" --branch developer
rc_is 2
has "--branch: not <name>=<sha>"
run check "$R" --flow "$F" --branch developer=no-such-rev
rc_is 2
has "no such commit"
run check "$R" --flow "$F" --branch developer=HEAD --plan "$PASS"
rc_is 2
has "check does not take --plan"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --gone fix/rate
rc_is 2
has "promote does not take --gone"
run status "$R" --flow "$F" --down
rc_is 2
has "status does not take --down"

CASE='check-after-a-fix-whose-branch-is-on-the-remote'
fresh check-fix
to_qa
g switch -q -c fix/qa origin/qa
change rates.txt rate=2.1 "fix: the candidate's rate"
g push -q origin fix/qa
prove fix/qa origin/qa
run fix "$R" --flow "$F" --plan "$PASS" --on qa --ref fix/qa
rc_is 0
has "closing check: passed"
fix="$(g rev-parse fix/qa)"
g branch -q -D qa
before="$(refs)"
run check "$R" --flow "$F" --branch "qa=$fix" --branch "developer=$fix" --tag "v1.1.0-rc.2=$fix" --down \
  --gone fix/qa --local --clean
rc_is 1
has "pending: branch fix/qa is still on origin"
has "pending: ${fix:0:7} is not on the local branch qa: there is no local branch qa"
has "pending: ${fix:0:7} is not on the local branch developer ("
has "closing check: failed (3 pending)"
hasnt "is not on origin/"
hasnt "a way down"
same "$(refs)" "$before" "refs changed by the check"
first="$OUT"
run check "$R" --flow "$F" --branch "qa=$fix" --branch "developer=$fix" --tag "v1.1.0-rc.2=$fix" --down \
  --gone fix/qa --local --clean
same "$OUT" "$first" "two runs differ"
g push -q origin --delete fix/qa
run check "$R" --flow "$F" --branch "qa=$fix" --tag "v1.1.0-rc.2=$fix" --down --gone fix/qa --pr-branch fix/qa
rc_is 0
hasnt "pending:"
has "closing check: passed"

CASE='check-names-each-thing-missing'
fresh check-missing
first="$(g rev-parse HEAD)"
change rates.txt rate=2
dev="$(g rev-parse HEAD)"
printf 'draft\n' >"$R/notes.txt"
g tag -a v0.9.0 -m v0.9.0 "$first"
git -C "$O" fetch -q "$R" refs/tags/v0.9.0:refs/tags/v0.9.0
run check "$R" --flow "$F" --branch "developer=$dev" --branch "staging=$first" --tag "v1.0.0=$first" \
  --tag "v0.9.0=$dev" --clean --pr-branch developer
rc_is 1
has "pending: ${dev:0:7} is not on origin/developer (${first:0:7})"
has "pending: ${first:0:7} is not on origin/staging: origin holds no branch staging"
has "pending: tag v1.0.0 is not on origin"
has "pending: tag v0.9.0 is on ${first:0:7} on origin, not on ${dev:0:7}"
has "pending: pull-request branch developer is still on origin"
has "pending: a change not committed: ?? notes.txt"
has "closing check: failed (6 pending)"
rm "$R/notes.txt"
g push -q origin developer
run check "$R" --flow "$F" --branch "developer=$first" --branch "developer=$dev" --clean --dry-run
rc_is 0
has "closing check: passed"
# A repository inside the working tree that it does not track is no change of it; a file beside it is.
git init -q -b main "$R/vendor"
git -C "$R/vendor" commit -q --allow-empty -m "its own"
run check "$R" --flow "$F" --branch "developer=$dev" --clean
rc_is 0
has "closing check: passed"
printf 'draft\n' >"$R/notes.txt"
run check "$R" --flow "$F" --branch "developer=$dev" --clean
rc_is 1
has "pending: a change not committed: ?? notes.txt"
hasnt "vendor"
rm -rf "$R/vendor" "$R/notes.txt"

CASE='check-a-way-down-pending'
fresh check-down
to_qa rate=2
prove origin/qa origin/main
run promote "$R" --flow "$F" --plan "$PASS" --to main
change rates.txt rate=9 "feat: developer's rate"
g push -q origin developer
g switch -q -c fix/rate origin/main
version 1.1.1
change rates.txt rate=2.5 "fix: round the rate"
prove fix/rate origin/main
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate
rc_is 0
has "pending: developer cannot take qa"
has "closing check: passed"
run check "$R" --flow "$F" --branch "main=$(g rev-parse fix/rate)" --down
rc_is 1
has "pending: a way down: qa holds 1 commit developer lacks"
has "closing check: failed (1 pending)"

CASE='check-an-unreadable-remote'
fresh check-unreadable
g remote set-url origin "$D/no-such-remote.git"
run check "$R" --flow "$F" --branch "developer=$(g rev-parse HEAD)" --clean
rc_is 1
has "pending: the remote origin cannot be read: git ls-remote:"
has "closing check: failed (1 pending)"

# The remote drops the tag right after it took the push: the publication stands, the closing check fails, exit 1.
CASE='closing-check-fails-after-a-promotion'
fresh closing-fails
printf '#!/bin/sh\ngit update-ref -d refs/tags/v1.1.0-rc.1\n' >"$O/hooks/post-receive"
chmod +x "$O/hooks/post-receive"
to_qa
rc_is 1
dev="$(g rev-parse HEAD)"
has "published: 1 branch and 1 tag to origin in one atomic push"
has "pending: tag v1.1.0-rc.1 is not on origin"
has "closing check: failed (1 pending)"
same "$(remote_sha qa)" "$dev" "qa not published"

CASE='lock-and-log-usage'
fresh lock-usage
LK="$D/locks"
mkdir -p "$LK"
run status "$R" --flow "$F" --lock "$LK"
rc_is 2
has "status does not take --lock"
run check "$R" --flow "$F" --branch "developer=$(g rev-parse HEAD)" --log "$D/run.log"
rc_is 2
has "check does not take --log"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --session s-1
rc_is 2
has "--session goes with --lock"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --lock relative
rc_is 2
has "--lock is not an absolute path"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --lock "$D/no-such-folder"
rc_is 2
has "--lock $D/no-such-folder: not a folder"
run lock "$LK" --what "merge into developer" true
rc_is 2
has "lock needs -- <command...>"
run lock "$LK" -- true
rc_is 2
has "lock needs --what"
run log "$D/run.log" shipped --repo "$R" --run "promote qa" --branch developer --target qa --sha "$(g rev-parse HEAD)"
rc_is 2
has "log: <step> is one of version, tested, pushed, tagged, close, pr, recorded, deleted"
run log "$D/run.log" pr --repo "$R" --run "promote qa" --branch developer --target qa --sha HEAD
rc_is 2
has "log needs --sha, a full commit id"

# lock runs its command under the lock, passes its exit code through, and releases the lock whatever the exit.
CASE='lock-runs-a-command-and-releases'
fresh lock-command
LK="$D/locks"
mkdir -p "$LK"
run lock "$LK" --what "merge into developer" --session s-7 -- sh -c 'cat "$1/lock/owner"; exit 4' sh "$LK"
rc_is 4
has "pid="
has "host="
has " session=s-7 what=merge into developer since="
if [ -e "$LK/lock" ]; then bad "lock left after the command"; else ok; fi
run lock "$LK" --what "merge into developer" -- true
rc_is 0
run lock "$LK" --what "merge into developer" --dry-run -- touch "$D/ran"
rc_is 0
has "dry run: would run under the lock of $LK: touch $D/ran"
if [ -e "$D/ran" ] || [ -e "$LK/lock" ]; then bad "the dry run ran or locked"; else ok; fi

# A slow remote keeps a promote running: a second promote and lock -- <command> are refused, naming it; the first ends.
CASE='lock-two-promotes-one-runs'
fresh lock-concurrent
LK="$D/locks"
mkdir -p "$LK"
version 1.1.0 "Billing rates"
change rates.txt rate=2
g push -q origin developer
prove developer origin/qa
SLOW="$D/slow.sh"
printf '#!/bin/sh\nsleep 3\nexec git-upload-pack "$@"\n' >"$SLOW"
chmod +x "$SLOW"
g config remote.origin.uploadpack "$SLOW"
python3 -I -B "$TOOL" promote "$R" --flow "$F" --plan "$PASS" --to qa --lock "$LK" --session s-1 >"$D/first.out" 2>&1 &
first=$!
for _ in $(seq 50); do [ -s "$LK/lock/owner" ] && break; sleep 0.1; done
run promote "$R" --flow "$F" --plan "$PASS" --to qa --lock "$LK" --session s-2
rc_is 1
has "refused: publication promote qa is running in $R since "
has "(pid $first)"
has "session s-1"
hasnt "published:"
run lock "$LK" --what "merge into developer" -- touch "$D/ran"
rc_is 1
has "refused: publication promote qa is running in $LK since "
if [ -e "$D/ran" ]; then bad "the command ran under a held lock"; else ok; fi
wait "$first"
RC=$?
OUT="$(cat "$D/first.out")"
rc_is 0
has "published: 1 branch and 1 tag"
if [ -e "$LK/lock" ]; then bad "lock left after the promote"; else ok; fi

# A lock of a pid that is gone, on this host, is taken over with an attention line; a refused run releases it too.
CASE='lock-stale-is-taken-over'
fresh lock-stale
LK="$D/locks"
mkdir -p "$LK/lock"
sh -c 'exit 0' &
dead=$!
wait "$dead"
host="$(python3 -I -c 'import socket; print(socket.gethostname())')"
printf 'pid=%s host=%s session= what=publication promote qa since=2026-01-01T00:00:00Z\n' "$dead" "$host" \
  >"$LK/lock/owner"
version 1.1.0 "Billing rates"
change rates.txt rate=2
g push -q origin developer
prove developer origin/qa
run promote "$R" --flow "$F" --plan "$PASS" --to qa --lock "$LK"
rc_is 0
has "attention: the lock of $R was held by publication promote qa since 2026-01-01T00:00:00Z (pid $dead), a process that is gone: taken over"
has "published: 1 branch and 1 tag"
if [ -e "$LK/lock" ] || compgen -G "$LK/*gone*" >/dev/null; then bad "lock left after the promote"; else ok; fi
run promote "$R" --flow "$F" --plan "$PASS" --to qa --lock "$LK"
rc_is 1
has "nothing to promote"
if [ -e "$LK/lock" ]; then bad "lock left after a refusal"; else ok; fi
printf 'pid=%s host=another-host session= what=publication fix main since=2026-01-01T00:00:00Z\n' "$dead" \
  >"$D/owner"
mkdir "$LK/lock"
cp "$D/owner" "$LK/lock/owner"
run promote "$R" --flow "$F" --plan "$PASS" --to main --lock "$LK"
rc_is 1
has "refused: publication fix main is running in $R since 2026-01-01T00:00:00Z (pid $dead)"
has "it runs on another-host"

# A promote that stopped after its push and before its tag: the same command with the same log tags, pushes nothing else.
CASE='log-resumes-a-promote-after-the-push'
fresh log-resume
L="$D/run.log"
version 1.1.0 "Billing rates"
change rates.txt rate=2
dev="$(g rev-parse HEAD)"
g push -q origin developer
prove developer origin/qa
g push -q origin developer:qa
run log "$L" tested --repo "$R" --run "promote qa" --branch developer --target qa --sha "$dev"
rc_is 0
has "logged: tested promote qa qa ${dev:0:7}"
run log "$L" pushed --repo "$R" --run "promote qa" --branch developer --target qa --sha "$dev"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --log "$L" --dry-run
rc_is 0
has "resume promote qa: qa ${dev:0:7} pushed, its tag missing, version 1.1.0"
has "dry run: would publish 0 branches and 1 tag"
same "$(wc -l <"$L" | tr -d ' ')" 2 "the dry run logged"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --log "$L"
rc_is 0
has "resume promote qa: qa ${dev:0:7} pushed, its tag missing, version 1.1.0"
has "tag v1.1.0-rc.1 ${dev:0:7}"
hasnt "branch qa"
has "published: 0 branches and 1 tag to origin in one atomic push"
has "closing check: passed"
same "$(remote_sha qa)" "$dev" "qa"
same "$(remote_sha 'v1.1.0-rc.1^{commit}')" "$dev" "rc tag"
OUT="$(tail -n 1 "$L")"
has '"step": "tagged"'
has '"target": "v1.1.0-rc.1"'
run promote "$R" --flow "$F" --plan "$PASS" --to qa --log "$L"
rc_is 1
has "nothing to promote: qa already holds developer"
# A logged push whose target moved since: refused.
change notes.txt more
g push -q origin developer:qa
run log "$L" pushed --repo "$R" --run "promote qa" --branch developer --target qa --sha "$dev"
remote_before="$(git -C "$O" for-each-ref)"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --log "$L"
rc_is 1
has "refused: origin/qa is at $(g rev-parse --short=7 HEAD), no longer at ${dev:0:7} that promote qa pushed in the log $L"
same "$(git -C "$O" for-each-ref)" "$remote_before" "remote changed"

# A promote with --log writes its steps; a fix whose branch is gone and whose way down conflicts is found by down.
CASE='log-steps-and-the-fix-found-by-down'
fresh log-fix
L="$D/run.log"
version 1.1.0 "Billing rates"
change rates.txt rate=2
g push -q origin developer
prove developer origin/qa
run promote "$R" --flow "$F" --plan "$PASS" --to qa --log "$L"
rc_is 0
OUT="$(cat "$L")"
has '"run": "promote qa", "sha": "'"$(g rev-parse HEAD)"'", "step": "tested", "target": "qa"'
has '"step": "pushed", "target": "qa"'
has '"step": "tagged", "target": "v1.1.0-rc.1"'
prove origin/qa origin/main
run promote "$R" --flow "$F" --plan "$PASS" --to main --log "$L"
rc_is 0
change rates.txt rate=9 "feat: developer's rate"
g push -q origin developer
g switch -q -c fix/rate origin/main
version 1.1.1
change rates.txt rate=2.5 "fix: round the rate"
fix="$(g rev-parse HEAD)"
prove fix/rate origin/main
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --log "$L"
rc_is 0
has "pending: developer cannot take qa"
OUT="$(grep '"run": "fix main"' "$L")"
has '"branch": "fix/rate", "repo": "'"$R"'", "run": "fix main", "sha": "'"$fix"'", "step": "pushed", "target": "main"'
has '"branch": "main", "repo": "'"$R"'", "run": "fix main", "sha": "'"$fix"'", "step": "pushed", "target": "qa"'
has '"step": "tagged", "target": "v1.1.1"'
g switch -q developer
g branch -q -D fix/rate
run down "$R" --flow "$F" --log "$L"
rc_is 1
has "fix main: fix/rate ${fix:0:7}, from the log, its way down pending"
has "pending: developer cannot take qa"
g switch -q --detach origin/developer
g merge -q origin/qa >/dev/null 2>&1
printf 'rate=9.5\n' >"$R/rates.txt"
g add -A
g commit -qm "Merge branch 'qa' into developer"
resolved="$(g rev-parse HEAD)"
prove "$resolved" origin/developer
run down "$R" --flow "$F" --into developer --ref "$resolved" --plan "$PASS" --log "$L"
rc_is 0
has "fix main: fix/rate ${fix:0:7}, from the log"
OUT="$(tail -n 2 "$L")"
has '"branch": "qa", "repo": "'"$R"'", "run": "fix main", "sha": "'"$resolved"'", "step": "tested", "target": "developer"'
has '"branch": "qa", "repo": "'"$R"'", "run": "fix main", "sha": "'"$resolved"'", "step": "pushed", "target": "developer"'
run log "$L" deleted --repo "$R" --run "fix main" --branch fix/rate --target fix/rate --sha "$fix"
rc_is 0
OUT="$(tail -n 1 "$L")"
has '"step": "deleted"'
# A fix pushed to main by hand, its push not in the log: refused without its tested step; with it, the same fix tags
# it and pushes nothing else, the pushed step logged.
H="$D/hand.log"
g switch -q -c fix/cents origin/main
version 1.1.2
change cents.txt cents=2 "fix: keep the cents"
cents="$(g rev-parse HEAD)"
g push -q origin "$cents:refs/heads/main"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/cents --tag v1.1.2 --log "$H"
rc_is 1
hasnt "resume fix main"
run log "$H" tested --repo "$R" --run "fix main" --branch fix/cents --target main --sha "$cents"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/cents --tag v1.1.2 --log "$H"
rc_is 0
has "resume fix main: main ${cents:0:7} pushed, its tag missing, tags v1.1.2"
has "published: 0 branches and 1 tag"
same "$(remote_sha 'v1.1.2^{commit}')" "$cents" "the tag on the commit pushed by hand"
OUT="$(cat "$H")"
has '"sha": "'"$cents"'", "step": "pushed", "target": "main"'
has '"step": "tagged", "target": "v1.1.2"'
g switch -q --detach origin/developer
g branch -q -D fix/cents
