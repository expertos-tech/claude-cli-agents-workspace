# shellcheck shell=bash
# The new parity scenarios of aiwp-cmds, product side: the requests and the index of custom/ (open --request, merged,
# close --discard, index, drop, archive). A fragment, sourced after product.sh, whose header says how it runs and whose
# s_ helpers it uses. The product has no start of its own: a request starts with open --request.
# SC2319, SC2154, SC2034, SC2329: as in product.sh.
# shellcheck disable=SC2319,SC2154,SC2034,SC2329

# Puts a script before the real scripts/index.py: it refuses the command S_INDEX_REFUSE names; at the first shape with
# S_MOVE_HEAD set (a file it makes then), it commits something else in the repository of the data root first.
s_index_stub() {
  mv "$R/scripts/index.py" "$R/scripts/index-real.py"
  cat >"$R/scripts/index.py" <<'PY'
import os, subprocess, sys
argv = sys.argv[1:]
if os.environ.get('S_INDEX_REFUSE') in argv:
    print('refused: by the test', file=sys.stderr)
    sys.exit(1)
flag = os.environ.get('S_MOVE_HEAD')
if flag and 'shape' in argv and not os.path.exists(flag):
    open(flag, 'w').close()
    root = argv[argv.index('--root') + 1]
    subprocess.check_call(['git', '-C', root, 'commit', '-q', '--allow-empty', '-m', 'another session'])
real = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'index-real.py')
sys.exit(subprocess.call([sys.executable, '-I', '-B', real, *argv]))
PY
}

# Replaces scripts/index.py by one that prints the arguments it got, a space between them.
s_index_echo() {
  printf 'import sys\nprint("index.py:", " ".join(sys.argv[1:]))\n' >"$R/scripts/index.py"
}

# Commits everything of custom/ (a fixture's own change of its index and files).
s_custom_commit() { # message
  git -C "$R/custom" add -A
  git -C "$R/custom" commit -q -m "$1"
}

# S-301 (I-054, I-184, I-193, I-195): open --request refuses, creating nothing: custom/ with no git, a request in the
# archive, a name the index does not have, a path elsewhere; one in doing with a change not committed in the checkout
# opens again, the change left as it is.
test_s_301() {
  fixture
  todo_request old
  todo_request r
  run drop old
  rc_is 0
  mv "$R/custom/.git" "$BASE/custom-git.$CURRENT"
  run open "$W" app --request r
  rc_is 1
  has "custom/ is not a git repo: the request cannot move (bash scripts/setup-claude.sh clones it); nothing was changed"
  mv "$BASE/custom-git.$CURRENT" "$R/custom/.git"
  run open "$W" app --request old
  rc_is 1
  has "request:old is dropped, in the archive: it does not run; nothing was created"
  run open "$W" app --request README
  rc_is 1
  has "request not found in the index of custom/: README"
  has "; nothing was created"
  run open "$W" app --request acme/r
  rc_is 2
  has "--request is a name of the index of custom/, or its file in custom/requests/to-do/ or custom/requests/doing/: acme/r"
  [ ! -e "$R/.work/clones/$W" ]; check "nothing created" $?
  run open "$W" app --request r
  rc_is 0
  printf 'a line not committed\n' >>"$R/custom/requests/doing/r.md"
  run open "$W" app --request r
  rc_is 0
  has "path: .work/clones/$W/app (already open)"
  grep -qxF 'a line not committed' "$R/custom/requests/doing/r.md"; check "the change stays in the checkout" $?
}

# S-317 (I-057, I-075, I-076): what index gives scripts/index.py: --root alone, the commands, the works and the language of
# status, nothing for repairs; a step record needs lib/index-driver.sh.
test_s_317() {
  fixture
  s_index_echo
  run index list
  rc_is 0
  eq "list" "index.py: --root $R/custom list" "$OUT"
  run index status
  rc_is 0
  eq "status" "index.py: --root $R/custom --run-command /request --plan-command /new-request --works-source aiwp-cmds.sh status status --works []" "$OUT"
  run index repairs
  rc_is 0
  eq "repairs" "index.py: --root $R/custom repairs" "$OUT"
  rm -f "$R/scripts/lib/index-driver.sh"
  run index set r --step step1 status=doing
  rc_is 1
  has "error: scripts/lib/index-driver.sh not found"
}

# S-332 (I-464, I-466, I-467, I-1443): the arguments of merged: --help is the usage line, exit 2, and no target too; every form
# of the target reaches the same clone; merged leaves nothing that stops the next start.
test_s_332() {
  fixture
  todo_request r
  todo_request s
  run open "$W" app --request r
  rc_is 0
  local usage="usage: merged <work>/<clone> [--request <name>]" target
  run merged --help
  rc_is 2
  has "$usage"
  run merged "$W/app" --request
  rc_is 2
  has "error: --request needs a name"
  run merged "$W/app" --nope
  rc_is 2
  has "$usage"
  run merged
  rc_is 2
  has "$usage"
  run merged "$W/app" "$W/app"
  rc_is 2
  has "$usage"
  for target in "$W/app" ".work/clones/$W/app" "$(clone)"; do
    run merged "$target"
    rc_is 1
    has "phase 1 of the gate has not passed for $W/app"
  done
  run merged "$W"
  rc_is 1
  has "refused: $W is not a clone under .work/clones/<work>/"
  commit_in "$(clone)" a.txt one
  gate_passed app
  run merged "$W/app"
  rc_is 0
  has "request: custom/requests/dev/r.md (dev; app at "
  run open 2026-11-17-next app --request s
  rc_is 0
  has "request: custom/requests/doing/s.md (in progress in .work/clones/2026-11-17-next)"
}

# S-333 (I-480, I-481, I-482): merged refuses, changing nothing: a clone with no record, a fix, no index, an unknown request,
# one in main, one whose file custom/ no longer holds (committed). A clone of a promotion is not a clone of this command.
test_s_333() {
  fixture
  run open "$W" app
  rc_is 0
  local c fix="2026-11-17-login" state
  c="$(clone)"
  run merged "$W/app" --request r
  rc_is 1
  has "refused: the index could not say whether request:r has steps left"
  has "nothing changed"
  git -C "$c" config --unset aiwp.source
  run merged "$W/app" --request r
  rc_is 1
  has "error: not a clone made by open: $W/app"
  git -C "$c" config aiwp.source "$R/projects/app"
  run open "$fix" app --branch fix-main/login
  rc_is 0
  todo_request r
  todo_request s
  local to
  for to in dev qa main; do ixc move r "$to" >/dev/null; done
  s_custom_commit "r in main"
  commit_in "$c" a.txt one
  gate_passed app
  state="$(custom_state)"
  run merged "$fix/app" --request s
  rc_is 1
  has "refused: fix-main/login is a fix of main or its way down: /bugfix records its request, never merged; nothing was changed"
  run merged "$W/app" --request nope
  rc_is 1
  has "refused: the index could not say whether request:nope has steps left: error: unknown request: nope; nothing changed"
  run merged "$W/app" --request r
  rc_is 1
  has "refused: request:r is main: merged records a request in to-do, doing or dev; nothing was changed"
  eq "nothing was changed" "$state" "$(custom_state)"
  git -C "$R/custom" rm -q -- requests/to-do/s.md
  git -C "$R/custom" commit -q -m "the file of s gone"
  state="$(custom_state)"
  run merged "$W/app" --request s
  rc_is 1
  has "error: the index of custom/ cannot be read: "
  has '"path": "custom/requests/to-do/s.md"'
  has "; nothing was changed"
  eq "no commit" "$state" "$(custom_state)"
}

# S-334 (I-485, I-489, I-490, I-492, I-494, I-495, I-496): merged with a request of to-do not committed (added first), one the
# checkout of custom/ committed and did not push (refused), an index.py that refuses move, set or shape, a commit git
# refuses, and the trailer of a session; run again: nothing to commit.
test_s_334() {
  fixture
  custom_remote
  run open "$W" app
  rc_is 0
  commit_in "$(clone)" a.txt one
  gate_passed app
  local state name
  mkdir -p "$R/custom/requests/to-do"
  printf '# h\n' >"$R/custom/requests/to-do/h.md"
  ixc add request h summary=h >/dev/null
  run merged "$W/app" --request h
  rc_is 0
  has "chore(requests): add h"
  has "chore(requests): merged h into developer"
  printf '# u\n' >"$R/custom/requests/to-do/u.md"
  ixc add request u summary=u ready=true >/dev/null
  s_custom_commit "u, not pushed"
  run merged "$W/app" --request u
  rc_is 1
  # The index of the remote, read first for the steps left, does not know it yet.
  has "refused: the index could not say whether request:u has steps left: error: unknown request: u; nothing changed"
  git -C "$R/custom" push -q origin main
  todo_request m
  s_index_stub
  state="$(custom_state)"
  S_INDEX_REFUSE=move run merged "$W/app" --request m
  rc_is 1
  has "index move m dev refused: by the test; nothing was changed"
  eq "move refused: custom/ as it was" "$state" "$(custom_state)"
  S_INDEX_REFUSE="set" run merged "$W/app" --request m
  rc_is 1
  has "index set m repos= refused: by the test; nothing was changed"
  eq "set refused: custom/ as it was" "$state" "$(custom_state)"
  S_INDEX_REFUSE=shape run merged "$W/app" --request m
  rc_is 1
  has "the commit of request:m into dev was refused (above)"
  eq "shape refused: custom/ as it was" "$state" "$(custom_state)"
  s_git_shim
  # The commit is built by one command and made by the other: both are stopped at it.
  S_GIT_FAIL="commit-tree commit" PATH="$S_SHIM:$PATH" run merged "$W/app" --request m
  rc_is 1
  has "fatal: refused by the test"
  has "the commit of request:m into dev was refused (above)"
  eq "commit refused: custom/ as it was" "$state" "$(custom_state)"
  CLAUDECODE=1 run merged "$W/app" --request m
  rc_is 0
  eq "the title" "chore(requests): merged m into developer" "$(custom_title)"
  git -C "$R/custom" log -1 --format=%B | grep -qxF '[#automatic-agent-commit]'; check "the trailer of a session" $?
  run merged "$W/app" --request m
  rc_is 0
  has "already: request:m is in dev with app at "
  has ": nothing to commit"
}

# S-335 (I-501, I-520, I-521): index on custom/: --root twice is a usage error; set steps= and set --step commit at once,
# steps-reset with nothing to reset does not; eligible gives index.py's exit 3; show prints what index.py prints.
test_s_335() {
  fixture
  custom_remote
  multi_request r doing "$(two_steps 'done' pending)"
  local before steps direct
  before="$(custom_commits)"
  run index --root /tmp list
  rc_is 2
  has "--root given twice"
  printf '\n### step3: c\n' >>"$R/custom/requests/doing/r.md"
  steps="$(two_steps 'done' pending | sed 's/}]$/}, {"id": "step3", "profile": ["developer"], "model": "m", "effort": "low", "status": "pending"}]/')"
  run index set r "steps=$steps"
  rc_is 0
  has "shape: ok"
  eq "the title of a steps change" "chore(requests): steps of r" "$(custom_title)"
  run index set r --step step2 status=doing \
    "base=[{\"name\": \"app\", \"sha\": \"$(git -C "$R/projects/app" rev-parse developer)\"}]"
  rc_is 0
  eq "the title of a step record" "chore(requests): step step2 of r" "$(custom_title)"
  eq "two commits" "$((before + 2))" "$(custom_commits)"
  run index steps-reset r --at "app=$R/projects/app"
  rc_is 0
  has "already: no step to reset"
  eq "no commit more" "$((before + 2))" "$(custom_commits)"
  todo_request b 'after=[{"name":"r","order":"required"}]'
  run index eligible b
  rc_is 3
  has "ask: request:b: required r is doing"
  direct="$(cd "$R" && python3 -I -B scripts/index.py --root custom show r --json 2>&1)"
  run index show r --json
  rc_is 0
  eq "show is index.py's" "$direct" "$OUT"
}

# S-339 (I-559, I-567, I-568, I-569, I-576, I-1411): drop: --help is the usage line, exit 2; a change of another session in the
# checkout's index never blocks it and stays there; refused for a request in dev, a plan promoted and an item archived;
# one already dropped says so, exit 0; the index read is the one of the remote, where the checkout pushed.
test_s_339() {
  fixture
  export AIWP_INDEX_NOW=2026-11-20T10:00:00Z
  indexed_custom "request a summary=a" "request d summary=d" "request old summary=old" "request gone summary=gone" \
    "plan p summary=p"
  local to file state before
  for to in dev qa main; do ixc move old "$to" >/dev/null; done
  ixc move d dev >/dev/null
  ixc move plan:p promoted --request a >/dev/null
  s_custom_commit "the moves"
  git -C "$R/custom" push -q origin main
  export AIWP_INDEX_NOW=2026-12-06T10:00:00Z
  run archive --requests
  rc_is 0
  has "archived: request:old custom/archive/requests/old.md"
  run drop gone
  rc_is 0
  run drop --help
  rc_is 2
  has "usage: drop <name> [--reason <text>] [--by <name>]"
  printf ' ' >>"$R/custom/requests/index.json"
  run drop a
  rc_is 0
  has "dropped: request:a to-do -> dropped custom/archive/dropped/a.md"
  has "could not fast-forward to the pushed commit"
  [ -n "$(git -C "$R/custom" status --porcelain -- requests/index.json)" ]; check "the change of another session stays" $?
  git -C "$R/custom" checkout -q -- requests/index.json
  git -C "$R/custom" fetch -q origin
  git -C "$R/custom" merge -q --ff-only origin/main
  state="$(custom_state)"
  run drop d
  rc_is 1
  has "refused: request:d is in dev: its code already entered dev; nothing was changed"
  run drop plan:p
  rc_is 1
  has "refused: plan:p is promoted (its request carries it): it goes to the archive by /archive; nothing was changed"
  run drop gone
  rc_is 0
  has "already: request:gone dropped custom/archive/dropped/gone.md"
  run drop old
  rc_is 1
  has "refused: request:old is archived in the archive"
  eq "nothing changed" "$state" "$(custom_state)"
  # A request the checkout pushed: one commit, the checkout fast-forwarded to it.
  todo_request n
  before="$(custom_commits)"
  run drop n
  rc_is 0
  has "dropped: request:n to-do -> dropped custom/archive/dropped/n.md"
  eq "one commit" "$((before + 1))" "$(custom_commits)"
  eq "its title" "chore(requests): drop n" "$(custom_title)"
  unset AIWP_INDEX_NOW
}

# S-340 (I-1410): archive and drop refuse, committing nothing: custom/ with no git, an index.py that refuses; a change of
# another session in the checkout's index refuses neither and stays on top of the moves.
test_s_340() {
  fixture
  todo_request a
  todo_request b
  local command state
  mv "$R/custom/.git" "$BASE/custom-git.$CURRENT"
  for command in archive "drop a"; do
    # shellcheck disable=SC2086  # "drop a" is two arguments
    run $command
    rc_is 1
    has "custom/ is not a git repo: the request cannot move (bash scripts/setup-claude.sh clones it); nothing was changed"
  done
  mv "$BASE/custom-git.$CURRENT" "$R/custom/.git"
  printf ' ' >>"$R/custom/requests/index.json"
  run archive
  rc_is 0
  has "nothing to archive: nothing committed"
  run drop b
  rc_is 0
  has "dropped: request:b to-do -> dropped custom/archive/dropped/b.md"
  has "requests/index.json kept its change not committed (another session's?), on top of the moves"
  git -C "$R/custom" checkout -q -- requests/index.json
  s_index_stub
  state="$(custom_state)"
  S_INDEX_REFUSE=archive run archive
  rc_is 1
  has "refused: by the test"
  S_INDEX_REFUSE=drop run drop a
  rc_is 1
  has "refused: by the test"
  eq "nothing committed, nothing changed" "$state" "$(custom_state)"
}

# S-342 (I-1125, I-1129): open configures the merge driver of the index in the clone, which merges an index.json both sides
# changed; without lib/index-driver.sh open refuses.
test_s_342() {
  fixture
  printf '/requests/index.json merge=aiwp-index\n' >"$R/custom/.gitattributes"
  s_custom_commit "the merge attribute of the index"
  todo_request a
  run open "$W" custom --branch chore/index
  rc_is 0
  local c
  c="$(clone custom)"
  eq "the driver" "python3 -I -B '$R/scripts/index.py' merge-driver %O %A %B %P" "$(git -C "$c" config merge.aiwp-index.driver)"
  eq "its name" "the index.json merge of scripts/index.py" "$(git -C "$c" config merge.aiwp-index.name)"
  eq "the path with the attribute" "requests/index.json: merge: aiwp-index" "$(git -C "$c" check-attr merge -- requests/index.json)"
  printf '# b\n' >"$c/requests/to-do/b.md"
  python3 -I -B "$R/scripts/index.py" --root "$c" add request b summary=b >/dev/null
  git -C "$c" add -A
  git -C "$c" commit -q -m "add b" 2>/dev/null
  todo_request other
  git -C "$c" fetch -q origin "+refs/heads/main:refs/remotes/origin/main"
  OUT="$(git -C "$c" merge -m "merge main" origin/main 2>&1)"
  RC=$?
  rc_is 0
  OUT="$(python3 -I -B "$R/scripts/index.py" --root "$c" list 2>&1)"
  has "request:a"
  has "request:b"
  has "request:other"
  rm -f "$R/scripts/lib/index-driver.sh"
  run open 2026-11-17-no-driver app
  rc_is 1
  has "error: scripts/lib/index-driver.sh not found"
  run open "$W" custom --branch chore/index
  rc_is 1
  has "error: scripts/lib/index-driver.sh not found"
  run open 2026-11-18-no-request app --request a
  rc_is 1
  has "error: scripts/lib/index-driver.sh not found"
  [ ! -e "$R/.work/clones/2026-11-18-no-request" ]; check "with a request nothing is created" $?
}

# S-343 (I-1340, I-1343, I-1367, I-1371, I-1373, I-1374, I-1378, I-1384): the start of a request by open --request: an index that cannot
# be read, a request in the archive, HEAD of custom/ moved midway (made again on it), a move index.py refuses, files of
# others left alone, the title and the trailer.
test_s_343() {
  fixture
  todo_request r
  todo_request s
  todo_request old
  run drop old
  rc_is 0
  printf '{' >"$R/custom/requests/index.json"
  run open "$W" app --request r
  rc_is 1
  has "error: custom/requests/index.json cannot be read (bash scripts/aiwp-cmds.sh index check); nothing was created"
  git -C "$R/custom" checkout -q -- requests/index.json
  run open "$W" app --request old
  rc_is 1
  has "error: request:old is dropped, in the archive: it does not run; nothing was created"
  [ ! -e "$R/.work/clones/$W" ]; check "nothing created" $?
  s_index_stub
  S_MOVE_HEAD="$BASE/moved.$CURRENT" run open "$W" app --request r
  rc_is 0
  has "moved while the commit was made: made again on the new HEAD"
  eq "the title" "chore(requests): start r" "$(custom_title)"
  eq "on the commit of the other session" "another session" "$(git -C "$R/custom" log -1 --format=%s HEAD~1)"
  local w2="2026-11-17-second" head
  head="$(git -C "$R/custom" rev-parse HEAD)"
  S_INDEX_REFUSE=move run open "$w2" app --request s
  rc_is 1
  has "index move s doing refused: by the test; the clones stay open: run the same open again"
  [ -d "$R/.work/clones/$w2/app" ]; check "the clone stays open" $?
  eq "nothing committed" "$head" "$(git -C "$R/custom" rev-parse HEAD)"
  eq "s stays in to-do" '"to-do"' "$(entry_field s status)"
  printf 'of another session\n' >"$R/custom/notes.txt"
  printf 'of another session\n' >>"$R/custom/README.md"
  CLAUDECODE=1 run open "$w2" app --request s
  rc_is 0
  eq "the start alone" "$(printf 'M\trequests/index.json\nR100\trequests/to-do/s.md\trequests/doing/s.md')" "$(custom_paths)"
  eq "the files of others stay as they were" "$(printf ' M README.md\n?? notes.txt')" "$(git -C "$R/custom" status --porcelain)"
  git -C "$R/custom" log -1 --format=%B | grep -qxF '[#automatic-agent-commit]'; check "the trailer of a session" $?
}

# S-344 (I-1355): a request in doing opened again under another work: an attention line names the work whose Docker copy it
# keeps.
test_s_344() {
  fixture
  custom_remote
  todo_request r
  git -C "$R/custom" push -q origin main
  run open "$W" app --request r
  rc_is 0
  hasnt "its Docker copy keeps its group"
  rm -rf "$R/.work/clones/$W"
  run open 2026-11-18-again app --branch feat/sample-change --request r --resume
  rc_is 0
  has "resumed: feat/sample-change from the remote"
  has "attention: request:r started in .work/clones/$W: its Docker copy keeps its group and ports only under that name (open $W <repo>... --request r --resume)"
}

# S-346 (I-1387, I-1388, I-1442): the put back of close --discard: refused with nothing deleted while the request is in to-do or
# is not in doing in the index of developer of custom/; a request gone from doing/ there is only an attention line; a
# move whose commit is refused leaves custom/ as it was and keeps the folder.
test_s_346() {
  fixture
  todo_request r
  run open "$W" app --request r
  rc_is 0
  ixc move r to-do >/dev/null
  mkdir -p "$R/custom/requests/doing"
  cp "$R/custom/requests/to-do/r.md" "$R/custom/requests/doing/r.md"
  s_custom_commit "r in to-do, a copy left in doing"
  run close "$W" --discard
  rc_is 1
  has "refused: custom/requests/to-do/r.md exists on developer of custom/, so custom/requests/doing/r.md cannot go back there"
  has "nothing was deleted"
  ixc move r dev >/dev/null
  s_custom_commit "r in dev, a copy left in doing"
  run close "$W" --discard
  rc_is 1
  has "refused: request:r is dev in the index of custom/, not doing, so it cannot go back to to-do"
  has "nothing was deleted"
  [ -d "$(clone)" ]; check "the folder stays" $?
  git -C "$R/custom" rm -q -- requests/doing/r.md
  git -C "$R/custom" commit -q -m "the copy gone"
  run close "$W" --discard
  rc_is 0
  has "attention: custom/requests/doing/r.md is not in doing/ on developer of custom/ (moved or deleted): no request to move"
  has "closed: .work/clones/$W"
  todo_request s
  local w2="2026-11-17-second" state
  run open "$w2" app --request s
  rc_is 0
  fake_index
  state="$(custom_state)"
  FAKE_INDEX_ON=move FAKE_INDEX=field run close "$w2" --discard
  rc_is 1
  has "FAIL shape: request:s: field priority changed"
  has "nothing committed or pushed, custom/ is as it was"
  has "the folder is kept and the request stays in doing/: run the same close again"
  [ -d "$R/.work/clones/$w2" ]; check "the folder stays" $?
  eq "custom/ as it was" "$state" "$(custom_state)"
}

# S-347 (I-1338, I-1370, I-1441): a start and a repair read the local index of custom/, use no git archive for it, print
# "shape: ok" and never index.py's "moved:" line.
test_s_347() {
  fixture
  custom_remote
  multi_request m dev "$(two_steps 'done' pending)"
  todo_request r
  s_git_shim
  S_GIT_FAIL=archive PATH="$S_SHIM:$PATH" run open "$W" app --request r
  rc_is 0
  has "shape: ok"
  hasnt "moved: request:r"
  eq "a request the remote did not have starts" '"doing"' "$(entry_field r status)"
  run index move m doing --repair --reason "step2 left"
  rc_is 0
  has "shape: ok"
  hasnt "moved: request:m"
  eq "the title" "chore(requests): repair m" "$(custom_title)"
}

# S-336 (I-523 to I-526, I-528, I-542, I-552, I-1408): the usage of step, on a work of two clones: no action, --help, no
# work, a request name that is none, a work that records no request, --at with nothing, with no sha or with no name, a
# range of a work with no clone named; a start and a done take every clone of the work.
test_s_336() {
  fixture
  custom_remote
  local none="2026-11-17-none" at
  git init -q --bare -b main "$BASE/other.$CURRENT.git"
  local_repo other
  git -C "$R/projects/other" remote add origin "$BASE/other.$CURRENT.git"
  git -C "$R/projects/other" push -q origin main developer
  multi_request r to-do "$(two_steps pending pending)"
  run open "$W" app other --request r
  rc_is 0
  run open "$none" app --branch feat/none
  rc_is 0
  run step
  rc_is 2
  has "usage: step start <work> [--request <name>]"
  run step --help
  rc_is 2
  has "usage: step start <work> [--request <name>]"
  run step start
  rc_is 1
  has "error: not found: .work/clones/"
  run step start "$W" --request
  rc_is 2
  has "--request needs a name"
  run step "done" "$W" --request ""
  rc_is 2
  has "--request needs a name"
  run step start "$W" --request acme/r
  rc_is 2
  has "--request names one request of the index of custom/: acme/r"
  run step start "$none"
  rc_is 2
  has ".work/clones/$none records no request: give --request <name>"
  run step range "$W"
  rc_is 2
  has "usage: step range <work>/<clone> [--request <name>] [--json]"
  run step start "$W"
  rc_is 0
  has "up to date: app: developer has nothing new"
  has "up to date: other: developer has nothing new"
  run step "done" "$W" --at ""
  rc_is 2
  has "--at needs <repo>=<sha>,..."
  for at in app= app =HEAD; do
    run step "done" "$W" --at "$at"
    rc_is 2
    has "--at needs <repo>=<sha>,...: $at"
  done
  eq "the step stays started" '"doing"' "$(step_field r 0 status)"
  stopped_section r step1
  run step "done" "$W" --at "other=HEAD"
  rc_is 0
  eq "the sha of each clone" \
    "[{\"name\": \"app\", \"sha\": \"$(git -C "$(clone)" rev-parse HEAD)\"}, {\"name\": \"other\", \"sha\": \"$(git -C "$(clone other)" rev-parse HEAD)\"}]" \
    "$(step_field r 0 sha)"
}

# S-337 (I-527, I-530, I-532, I-535, I-545, I-546, I-553, I-557): what the steps refuse, recording nothing: custom/ with no
# git, no scripts/index.py, an index the remote of custom/ holds and that cannot be read, a clone with no base, a done with no start, --at outside the branch,
# no scripts/lib/index-driver.sh, every step done. The clones of a promotion and of a fix (I-527) are of step5.
test_s_337() {
  fixture
  custom_remote
  multi_request r doing "$(two_steps pending pending)"
  multi_request all doing "$(two_steps 'done' 'done')"
  run open "$W" app --request r
  rc_is 0
  local c config state words
  c="$(clone)"
  mv "$R/custom/.git" "$BASE/custom-git.$CURRENT"
  run step start "$W"
  rc_is 1
  has "custom/ is not a git repo"
  mv "$BASE/custom-git.$CURRENT" "$R/custom/.git"
  state="$(custom_state)"
  mv "$R/scripts/index.py" "$BASE/index.$CURRENT.py"
  run step start "$W"
  rc_is 1
  has "scripts/index.py not found"
  mv "$BASE/index.$CURRENT.py" "$R/scripts/index.py"
  printf 'not json\n' >"$R/custom/requests/index.json"
  s_custom_commit "an index that cannot be read"
  git -C "$R/custom" push -q origin main
  for words in start "done"; do
    run step "$words" "$W"
    rc_is 1
    has "request:r: the index could not be read"
  done
  run step range "$W/app"
  rc_is 1
  git -C "$R/custom" revert --no-edit HEAD >/dev/null
  git -C "$R/custom" push -q origin main
  state="$(custom_state)"
  config="$(cat "$c/.git/config")"
  git -C "$c" config --unset aiwp.base
  run step start "$W"
  rc_is 1
  has "app records no base: open it again"
  run step range "$W/app"
  rc_is 1
  has "app records no base: open it again"
  printf '%s\n' "$config" >"$c/.git/config"
  run step "done" "$W"
  rc_is 1
  has "request:r step1 is pending with no base: bash scripts/aiwp-cmds.sh step start $W first"
  eq "nothing recorded" "$state" "$(custom_state)"
  run step start "$W"
  rc_is 0
  state="$(custom_state)"
  run step "done" "$W" --at app=nope
  rc_is 1
  has "--at: app has no commit nope"
  developer_moves other.txt elsewhere
  git -C "$c" fetch -q origin developer
  run step "done" "$W" --at app=origin/developer
  rc_is 1
  has "--at: app origin/developer is not in the work branch"
  mv "$R/scripts/lib/index-driver.sh" "$BASE/driver.$CURRENT.sh"
  run step start "$W"
  rc_is 1
  has "scripts/lib/index-driver.sh not found"
  mv "$BASE/driver.$CURRENT.sh" "$R/scripts/lib/index-driver.sh"
  for words in start "done"; do
    run step "$words" "$W" --request all
    rc_is 1
    has "every step of request:all is done: /merge takes it"
  done
  # The same request asked of a work that records none.
  run open 2026-11-17-other app --branch feat/other
  rc_is 0
  for words in start "done"; do
    run step "$words" 2026-11-17-other --request all
    rc_is 1
    has "every step of request:all is done: /merge takes it"
  done
  eq "nothing more recorded" "$state" "$(custom_state)"
}

# S-338 (I-536, I-540, I-554, I-555): a step start and a range whose remote cannot be read; a merge of the base that fails
# with no conflict: git itself, and a hook that refuses the commit; a range with no scripts/step-range.py.
test_s_338() {
  fixture
  custom_remote
  multi_request r doing "$(two_steps pending pending)"
  run open "$W" app --request r
  rc_is 0
  local c state head
  c="$(clone)"
  state="$(custom_state)"
  head="$(git -C "$c" rev-parse HEAD)"
  s_remote off "$c"
  run step start "$W"
  rc_is 1
  has "could not fetch developer from the remote of app: nothing was recorded"
  run step range "$W/app"
  rc_is 1
  has "could not fetch developer from the remote of app"
  s_remote on "$c"
  developer_moves b.txt moved
  s_git_shim
  S_GIT_FAIL=merge PATH="$S_SHIM:$PATH" run step start "$W"
  rc_is 1
  has "the merge of origin/developer into app failed: fatal: refused by the test"
  # git keeps the merge to be finished when a hook refuses its commit: today that is a conflict with no file.
  printf '#!/bin/sh\necho "no commit today" >&2\nexit 1\n' >"$c/.git/hooks/commit-msg"
  chmod +x "$c/.git/hooks/commit-msg"
  run step start "$W"
  rc_is 3
  has "conflict: app: "
  rm -f "$c/.git/hooks/commit-msg"
  git -C "$c" merge --abort
  mv "$R/scripts/step-range.py" "$BASE/step-range.$CURRENT.py"
  run step range "$W/app"
  rc_is 2
  has "step-range.py"
  mv "$BASE/step-range.$CURRENT.py" "$R/scripts/step-range.py"
  eq "nothing recorded" "$state" "$(custom_state)"
  eq "nothing merged" "$head" "$(git -C "$c" rev-parse HEAD)"
}

# S-345 (I-1359, I-1439): the repair takes request:<name>.md as the name, and refuses a request the index does not have.
test_s_345() {
  fixture
  custom_remote
  multi_request r dev "$(two_steps 'done' pending)"
  local state
  state="$(custom_state)"
  run index move request:nope.md doing --repair --reason x
  rc_is 1
  has "nope"
  eq "nothing changed" "$state" "$(custom_state)"
  run index move request:r.md doing --repair --reason x
  rc_is 0
  eq "the commit" "chore(requests): repair r" "$(custom_title)"
  eq "the request is in doing" '"doing"' "$(entry_field r status)"
  eq "pushed" "$(git -C "$R/custom" rev-parse HEAD)" "$(git -C "$BASE/custom.$CURRENT.git" rev-parse main)"
}
