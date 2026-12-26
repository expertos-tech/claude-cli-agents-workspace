# shellcheck shell=bash
# The new parity scenarios of aiwp-cmds, maintenance side: the requests and the index of maintainers/ (start, merged,
# close --discard, index, drop, archive, repair). A fragment whose way to run and s_ helpers are those of
# maintenance.sh.
# SC2016, SC2319, SC2329, SC2154, SC2034: as in maintenance.sh.
# shellcheck disable=SC2016,SC2319,SC2329,SC2154,SC2034

# Puts a script before the workspace/scripts/index.py of a checkout: it refuses the command S_INDEX_REFUSE names.
s_index_stub() { # checkout
  mv "$1/workspace/scripts/index.py" "$1/workspace/scripts/index-real.py"
  cat >"$1/workspace/scripts/index.py" <<'PY'
import os, subprocess, sys
argv = sys.argv[1:]
if os.environ.get('S_INDEX_REFUSE') in argv:
    print('refused: by the test', file=sys.stderr)
    sys.exit(1)
real = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'index-real.py')
sys.exit(subprocess.call([sys.executable, '-I', '-B', real, *argv]))
PY
}

# Commits everything of the root on developer and pushes it (a fixture's own change).
s_root_commit() { # message
  git -C "$R" add -A
  git -C "$R" commit -q -m "$1"
  git -C "$R" push -q origin developer
}

# Commits everything of the clone; its hooks push it.
s_clone_commit() { # message
  git -C "$C" add -A
  in_clone commit -q -m "$1"
  rc_is 0
}

# Writes a request of to-do in a checkout and its entry, committed nowhere.
s_request() { # checkout, name
  mkdir -p "$1/maintainers/requests/to-do"
  printf '# %s\n' "$2" >"$1/maintainers/requests/to-do/$2.md"
  ix_at "$1" add request "$2" summary="$2" ready=true
}

# Takes a branch of the remote into developer at the root and pushes it, as /caw-merge does (the moves of the index of
# maintainers/ reach developer only by a merge of their work branch).
s_take_branch() { # branch
  git -C "$R" fetch -q origin
  git -C "$R" merge -q --no-edit "origin/$1" >/dev/null
  git -C "$R" push -q origin developer
}

# Prints the HEAD and the changed files of a checkout: two equal answers, nothing changed.
s_state() { # checkout
  git -C "$1" rev-parse HEAD
  git -C "$1" status --porcelain
}

# S-317 (I-057, I-075, I-076): what index gives workspace/scripts/index.py: --root, the group alias, this repository's name,
# the commands and the works of status, the index command of repairs; open needs lib/index-driver.sh.
test_s_317() {
  fixture
  local common="index.py: --root $R/maintainers --group-alias all=prod --self-repo claude-cli-agents-workspace"
  printf 'import sys\nprint("index.py:", " ".join(sys.argv[1:]))\n' >"$R/workspace/scripts/index.py"
  run index list
  rc_is 0
  eq "list" "$common list" "$OUT"
  run index status
  rc_is 0
  eq "status" "$common --run-command /caw-request --plan-command /caw-new-request --works-source caw-work.sh status --close-command bash tests/caw-work.sh close status --works []" "$OUT"
  run index repairs
  rc_is 0
  eq "repairs" "$common --index-command bash tests/caw-work.sh index repairs" "$OUT"
  rm -f "$R/workspace/scripts/lib/index-driver.sh"
  run open "$B"
  rc_is 1
  has "error: workspace/scripts/lib/index-driver.sh not found"
}

# S-332 (I-464, I-466, I-467, I-1443): the arguments of merged: --help prints the usage, exit 0; no target, two targets and an
# unknown option are usage errors (with no target: the root commits nothing); the form <work>/<clone> finds no recorded
# request; a request of to-do merged in a work that started another one; the root and developer never move.
test_s_332() {
  requests_fixture
  local usage="usage: merged <work> [--request <name>]" head dev
  head="$(git -C "$R" rev-parse HEAD)"
  dev="$(remote_sha developer)"
  run open "$B" --request sample
  rc_is 0
  run merged --help
  rc_is 0
  has "Usage: bash tests/caw-work.sh <command> [args] [--help]"
  run merged "$W" --request
  rc_is 2
  has "error: --request needs a request name"
  run merged "$W" --nope
  rc_is 2
  has "$usage"
  run merged
  rc_is 2
  has "error: $usage (the root commits nothing: merged runs in the work's clone)"
  run merged --request idea
  rc_is 2
  has "(the root commits nothing: merged runs in the work's clone)"
  run merged "$W" "$W"
  rc_is 2
  has "$usage"
  run merged "$W/claude-cli-agents-workspace"
  rc_is 2
  has "error: .work/clones/$W/claude-cli-agents-workspace records no request: give --request <name>"
  run merged ".work/clones/$W"
  rc_is 2
  has "error: <work> must be <yyyy-mm-dd>-<kebab-slug>: .work/clones/$W"
  run merged "$W"
  rc_is 0
  has "request: maintainers/requests/dev/sample.md (dev; claude-cli-agents-workspace at "
  run open feat/other-change --request other
  rc_is 0
  has "chore(requests): start other"
  run merged "$TODAY-other-change" --request idea
  rc_is 0
  has "request: maintainers/requests/dev/idea.md (dev; claude-cli-agents-workspace at "
  eq "the root commits nothing" "$head" "$(git -C "$R" rev-parse HEAD)"
  eq "developer never moves" "$dev" "$(remote_sha developer)"
}

# S-333 (I-480, I-481, I-482): merged refuses, changing nothing: a fix, a clone with no record, one of a promotion, an unknown
# request, one in main, one whose file is gone, a clone with no index.
test_s_333() {
  flow_requests_fixture
  local state index config
  run open fix-main/login
  rc_is 0
  run merged "$TODAY-login" --request alpha
  rc_is 1
  has "error: refused: fix-main/login is a fix of qa or main or its way down: /caw-bugfix records its request, never merged; nothing was changed"
  run open "$B"
  rc_is 0
  # The whole record goes, the old one and the branch's own section, and comes back as it was.
  config="$(cat "$C/.git/config")"
  git -C "$C" config --remove-section caw 2>/dev/null
  git -C "$C" config --remove-section "branch.$B" 2>/dev/null
  run merged "$W" --request alpha
  rc_is 1
  has "error: not a clone made by open: .work/clones/$W/claude-cli-agents-workspace"
  printf '%s\n' "$config" >"$C/.git/config"
  git -C "$C" config caw.flow promote-qa
  run merged "$W" --request alpha
  rc_is 1
  has "error: refused: .work/clones/$W is a promotion clone: /caw-promote moves its requests; nothing was changed"
  git -C "$C" config --unset caw.flow
  s_request "$C" late
  ix_at "$C" move alpha qa
  ix_at "$C" move alpha main
  s_clone_commit "alpha in main, late written"
  state="$(s_state "$C")"
  run merged "$W" --request nope
  rc_is 1
  has "error: request:nope in .work/clones/$W: "
  has "nope; nothing was changed"
  run merged "$W" --request alpha
  rc_is 1
  has "error: refused: request:alpha is main: merged records a request in to-do, doing or dev; nothing was changed"
  eq "nothing was changed" "$state" "$(s_state "$C")"
  rm -f "$C/maintainers/requests/to-do/late.md"
  run merged "$W" --request late
  rc_is 1
  has "error: request:late in .work/clones/$W: "
  has '"path": "maintainers/requests/to-do/late.md"'
  has "; nothing was changed"
  git -C "$C" checkout -q -- maintainers/requests/to-do/late.md
  index="$C/maintainers/requests/index.json"
  mv "$index" "$BASE/index.$CURRENT"
  run merged "$W" --request late
  rc_is 1
  has "error: .work/clones/$W has no index of maintainers/requests/ (requests/index.json): nothing to move; nothing was changed"
  mv "$BASE/index.$CURRENT" "$index"
  eq "the clone as it was" "$state" "$(s_state "$C")"
}

# S-334 (I-485, I-489, I-490, I-492, I-494, I-495, I-496): merged with a request of to-do not committed, a file git does not
# track, an index.py that refuses move, set or shape, a commit that cannot be built or that git refuses, and the trailer
# of a session; run again: nothing to commit.
test_s_334() {
  requests_fixture
  run open "$B"
  rc_is 0
  local state late="maintainers/requests/to-do/late.md"
  s_request "$C" late
  run merged "$W" --request late
  rc_is 1
  has "error: refused: .work/clones/$W has changes not committed besides $late ("
  has "commit them, or put them away, first; nothing was changed"
  git -C "$C" add maintainers/requests/index.json
  in_clone commit -q -m "the entry alone"
  rc_is 0
  run merged "$W" --request late
  rc_is 1
  has "error: $late is not committed in .work/clones/$W: a request is recorded first (index.py add, committed with its file); nothing was changed"
  s_index_stub "$C"
  s_clone_commit "the file of late, and an index.py that refuses on demand"
  state="$(s_state "$C")"
  S_INDEX_REFUSE=move run merged "$W" --request late
  rc_is 1
  has "error: index move request:late dev refused: by the test; nothing was changed"
  eq "move refused: the clone as it was" "$state" "$(s_state "$C")"
  S_INDEX_REFUSE="set" run merged "$W" --request late
  rc_is 1
  has "error: index set request:late repos= refused: by the test; nothing was changed"
  eq "set refused: the clone as it was" "$state" "$(s_state "$C")"
  S_INDEX_REFUSE=shape run merged "$W" --request late
  rc_is 1
  has "refused: by the test"
  has "error: the commit of request:late into dev is not that move alone (above): nothing was committed or pushed; the move written was put back"
  eq "shape refused: the clone as it was" "$state" "$(s_state "$C")"
  s_git_shim
  S_GIT_FAIL=commit-tree PATH="$S_SHIM:$PATH" run merged "$W" --request late
  rc_is 1
  has "error: the commit could not be built in .work/clones/$W; nothing was changed"
  eq "no commit built: the clone as it was" "$state" "$(s_state "$C")"
  S_GIT_FAIL=commit PATH="$S_SHIM:$PATH" run merged "$W" --request late
  rc_is 1
  has "error: the commit of request:late into dev failed (above): the move is written and staged in .work/clones/$W, not committed"
  git -C "$C" diff --cached --name-only | grep -qx maintainers/requests/index.json; check "the move stays staged" $?
  git -C "$C" reset -q --hard HEAD
  run merged "$W" --request late
  rc_is 0
  eq "the title" "chore(requests): merged late into developer" "$(git -C "$C" log -1 --format=%s)"
  git -C "$C" log -1 --format=%B | grep -qxF '[#automatic-agent-commit]'; check "the trailer of a session" $?
  run merged "$W" --request late
  rc_is 0
  has "already: request:late is in dev with claude-cli-agents-workspace at "
  has ": nothing to commit"
}

# S-335 (I-501, I-520, I-521): index on maintainers/ (a request in doing on developer): --root twice is a usage error; set
# steps=, set --step and steps-reset write and commit nothing; eligible gives index.py's exit 3; show prints what index.py prints, the sha of this
# repository included.
test_s_335() {
  steps_fixture
  ix_at "$R" move multi doing
  s_root_commit "multi in doing"
  local head steps direct
  head="$(git -C "$R" rev-parse HEAD)"
  run index --root /tmp list
  rc_is 2
  has "--root given twice"
  printf '\n### step3: the third\n' >>"$R/maintainers/requests/doing/multi.md"
  steps="$(python3 -I -c 'import json
print(json.dumps([{"id": "step%d" % n, "profile": ["developer"], "model": "m", "effort": "low", "status": "pending"} for n in (1, 2, 3)]))')"
  run index set multi "steps=$steps"
  rc_is 0
  has "set: request:multi steps"
  run index set multi --step step1 status=doing "base=[{\"name\": \"claude-cli-agents-workspace\", \"sha\": \"$head\"}]"
  rc_is 0
  has "set: request:multi step1 base, step1 status"
  run index steps-reset multi --at "claude-cli-agents-workspace=$R"
  rc_is 0
  has "already: no step to reset"
  eq "no commit" "$head" "$(git -C "$R" rev-parse HEAD)"
  eq "the changes stay in the files" "$(printf ' M maintainers/requests/doing/multi.md\n M maintainers/requests/index.json')" \
    "$(git -C "$R" status --porcelain)"
  ix_at "$R" set other 'after=[{"name": "multi", "order": "required"}]' "repos=[{\"name\": \"claude-cli-agents-workspace\", \"sha\": \"$head\"}]"
  run index eligible other
  rc_is 3
  has "ask: request:other: required multi is doing"
  direct="$(cd "$R" && python3 -I -B workspace/scripts/index.py --root maintainers --self-repo claude-cli-agents-workspace show other 2>&1)"
  run index show other
  rc_is 0
  has "repo: claude-cli-agents-workspace ${head:0:12}"
  eq "show is index.py's" "$direct" "$OUT"
}

# S-339 (I-559, I-567, I-568, I-569, I-576, I-1411): drop, a commit of a work clone: --help prints the usage, exit 0; refused,
# nothing committed, on a change not committed in its paths in the clone, for a request in dev, a plan promoted, an item
# dropped already and one archived; a request only the root holds is not in the index of the branch, and the clone
# opened for it is closed again; developer never moves.
test_s_339() {
  requests_fixture
  local name to file dev state work="$TODAY-drop-other" other
  mkdir -p "$R/maintainers/plans/planning"
  printf '# p\n' >"$R/maintainers/plans/planning/p.md"
  ix_at "$R" add plan p summary=p
  for name in d old gone; do s_request "$R" "$name"; done
  for to in doing dev qa main; do
    AIWP_INDEX_NOW=2026-11-01T10:00:00Z python3 -I -B "$R/workspace/scripts/index.py" --root "$R/maintainers" move old "$to" >/dev/null
  done
  ix_at "$R" move d dev
  ix_at "$R" move plan:p promoted --request sample
  s_root_commit "the items of the test"
  run archive --requests --days 7
  rc_is 0
  has "archived: request:old maintainers/archive/requests/old.md"
  has "next: /caw-merge from the clone"
  s_take_branch "chore/archive-$(date +%Y-%m-%d)"
  run drop gone
  rc_is 0
  has "chore(requests): drop gone"
  s_take_branch docs/drop-gone
  dev="$(remote_sha developer)"
  run drop --help
  rc_is 0
  has "Usage: bash tests/caw-work.sh <command> [args] [--help]"
  run open docs/drop-other
  rc_is 0
  other="$(s_clone_of "$work")"
  state="$(s_state "$other")"
  for file in requests/index.json archive/index.json requests/to-do/other.md; do
    printf ' ' >>"$other/maintainers/$file"
    run drop other --work "$work"
    rc_is 1
    has "refused: the drop of request:other: nothing was committed:"
    has "has changes not committed in what the commit would hold"
    git -C "$other" checkout -q -- "maintainers/$file"
  done
  run drop d --work "$work"
  rc_is 1
  has "request:d is in dev: its code already entered dev"
  run drop plan:p --work "$work"
  rc_is 1
  has "plan:p is promoted (its request carries it): it goes to the archive by /caw-archive"
  run drop gone --work "$work"
  rc_is 1
  has "request:gone is dropped, in the archive already"
  run drop old --work "$work"
  rc_is 1
  has "request:old is archived, in the archive already"
  eq "nothing committed in the clone" "$state" "$(s_state "$other")"
  # A request only the root holds: the index of the branch, from origin/developer, does not know it.
  s_request "$R" local-one
  git -C "$R" add -A
  git -C "$R" commit -q -m "only here"
  run drop local-one
  rc_is 1
  has "refused: the drop of local-one: nothing was committed:"
  has "local-one cannot be dropped: "
  has "(the index of docs/drop-local-one)"
  [ ! -e "$R/.work/clones/$TODAY-drop-local-one" ]; check "the clone opened for it is closed again" $?
  eq "developer never moves" "$dev" "$(remote_sha developer)"
}

# S-340 (I-1410): archive and drop refuse, committing nothing: a root that is no git repository (no clone opens for them), a
# change not committed in the paths of the commit in the clone, an index.py that refuses (the clone opened for it is
# closed again).
test_s_340() {
  requests_fixture
  local command state dev work="$TODAY-other-change" other
  s_index_stub "$R"
  s_root_commit "an index.py that refuses on demand"
  dev="$(remote_sha developer)"
  mv "$R/.git" "$BASE/root-git.$CURRENT"
  run archive
  rc_is 1
  has "the clone of chore/archive-$(date +%Y-%m-%d) could not be opened (above); nothing was changed"
  run drop other
  rc_is 1
  has "the clone of docs/drop-other could not be opened (above); nothing was changed"
  mv "$BASE/root-git.$CURRENT" "$R/.git"
  run open feat/other-change
  rc_is 0
  other="$(s_clone_of "$work")"
  state="$(s_state "$other")"
  printf ' ' >>"$other/maintainers/requests/index.json"
  for command in archive "drop other"; do
    # shellcheck disable=SC2086  # "drop other" is two arguments
    run $command --work "$work"
    rc_is 1
    has "has changes not committed in what the commit would hold"
  done
  git -C "$other" checkout -q -- maintainers/requests/index.json
  eq "the clone as it was" "$state" "$(s_state "$other")"
  S_INDEX_REFUSE=archive run archive
  rc_is 1
  has "refused: the archive: nothing was committed:"
  has "by the test"
  S_INDEX_REFUSE=drop run drop other
  rc_is 1
  has "refused: the drop of request:other: nothing was committed:"
  has "by the test"
  [ ! -e "$R/.work/clones/$TODAY-archive-$(date +%Y-%m-%d)" ] && [ ! -e "$R/.work/clones/$TODAY-drop-other" ]
  check "the clones opened for them are closed again" $?
  eq "nothing pushed" "$dev" "$(remote_sha developer)"
}

# S-342 (I-1125, I-1129): open configures the merge driver of the index in the clone, which merges an index.json both sides
# changed; without lib/index-driver.sh open and a merge refuse.
test_s_342() {
  requests_fixture
  run open "$B"
  rc_is 0
  eq "the driver" "python3 -I -B '$R/workspace/scripts/index.py' merge-driver %O %A %B %P" "$(git -C "$C" config merge.aiwp-index.driver)"
  eq "its name" "the index.json merge of scripts/index.py" "$(git -C "$C" config merge.aiwp-index.name)"
  eq "the path with the attribute" "maintainers/requests/index.json: merge: aiwp-index" \
    "$(git -C "$C" check-attr merge -- maintainers/requests/index.json)"
  s_request "$C" from-clone
  s_clone_commit "add from-clone"
  s_request "$R" from-root
  s_root_commit "add from-root"
  in_clone fetch -q origin
  run run "$W" -- git merge -m "merge developer" origin/developer
  rc_is 0
  OUT="$(show_at "$C" from-clone; show_at "$C" from-root)"
  has "name: from-clone"
  has "name: from-root"
  rm -f "$R/workspace/scripts/lib/index-driver.sh"
  run open "$B"
  rc_is 1
  has "error: workspace/scripts/lib/index-driver.sh not found"
  run run "$W" -- git merge -m "again" origin/developer
  rc_is 1
  has "error: workspace/scripts/lib/index-driver.sh not found"
  run open feat/second-change
  rc_is 1
  has "error: workspace/scripts/lib/index-driver.sh not found"
}

# S-343 (I-1340, I-1343, I-1367, I-1371, I-1373, I-1374, I-1378, I-1384): the start of open --request, the first commit of the
# work branch, refuses and creates nothing: a request dropped on origin/developer, an index there that cannot be read, a
# move index.py refuses; then its title, body and trailer, the branch on origin/developer, which never moves.
test_s_343() {
  requests_fixture
  local dev
  run drop other
  rc_is 0
  s_take_branch docs/drop-other
  run open feat/other-change --request other
  rc_is 1
  has "refused: request:other does not start:"
  has "request:other is dropped, in the archive of origin/developer: it does not run"
  has "error: request:other was not started (above); nothing was created"
  [ ! -e "$R/.work/clones/$TODAY-other-change" ]; check "nothing created" $?
  printf '{' >"$R/maintainers/requests/index.json"
  s_root_commit "a broken index"
  run open "$B" --request sample
  rc_is 1
  has "refused: request:sample does not start:"
  has "the index of $B cannot be read: "
  has "error: request:sample was not started (above); nothing was created"
  git -C "$R" revert --no-edit HEAD >/dev/null
  git -C "$R" push -q origin developer
  s_index_stub "$R"
  s_root_commit "an index.py that refuses on demand"
  dev="$(remote_sha developer)"
  S_INDEX_REFUSE=move run open "$B" --request sample
  rc_is 1
  has "refused: request:sample does not start:"
  has "by the test"
  [ ! -e "$C" ]; check "nothing created" $?
  eq "nothing pushed" none "$(remote_sha "heads/$B")"
  CLAUDECODE=1 run open "$B" --request sample
  rc_is 0
  has "chore(requests): start sample"
  eq "the title" "chore(requests): start sample" "$(git -C "$REMOTE" log -1 --format=%s "$B")"
  eq "the first commit of the branch" "$dev" "$(git -C "$REMOTE" rev-parse "$B^")"
  OUT="$(git -C "$REMOTE" log -1 --format=%B "$B")"
  has "- in progress: .work/clones/$W, branch $B"
  has "[#automatic-agent-commit]"
  eq "developer never moves" "$dev" "$(remote_sha developer)"
}

# S-346 (I-1387, I-1388, I-1442): the put back of close --discard, a commit of the work branch: refused with nothing deleted on
# a change not committed in its paths and on a move index.py refuses; a request not in doing in the branch is only an
# attention line; the put back committed and pushed, the remote branch kept; developer never moves.
test_s_346() {
  requests_fixture
  local dev w2="$TODAY-second-change" second
  run open "$B" --request sample
  rc_is 0
  printf 'a line not committed\n' >>"$C/maintainers/requests/doing/sample.md"
  run close "$W" --discard
  rc_is 1
  has "refused: the put back of request:sample: nothing was committed:"
  has "has changes not committed in what the commit would hold"
  has "error: .work/clones/$W was not deleted: fix what the lines above say and close again"
  [ -d "$C" ]; check "the clone stays" $?
  git -C "$C" checkout -q -- maintainers/requests/doing/sample.md
  ix_at "$C" move sample dev
  s_clone_commit "sample in dev in the branch"
  run close "$W" --discard
  rc_is 0
  has "attention: request:sample is in dev in the branch of .work/clones/$W, not doing: nothing to put back"
  has "discarded: .work/clones/$W (the remote branch stays)"
  s_index_stub "$R"
  s_root_commit "an index.py that refuses on demand"
  dev="$(remote_sha developer)"
  run open feat/second-change --request other
  rc_is 0
  second="$(s_clone_of "$w2")"
  S_INDEX_REFUSE=move run close "$w2" --discard
  rc_is 1
  has "refused: the put back of request:other: nothing was committed:"
  has "by the test"
  has "error: .work/clones/$w2 was not deleted: fix what the lines above say and close again"
  [ -d "$second" ]; check "the second clone stays" $?
  eq "other stays in doing in the branch" doing "$(status_on_remote other feat/second-change)"
  run close "$w2" --discard
  rc_is 0
  has "chore(requests): put back other"
  has "request: maintainers/requests/to-do/other.md (to-do again, in the work branch, which stays on origin)"
  has "discarded: .work/clones/$w2 (the remote branch stays)"
  eq "the put back on the remote branch" "chore(requests): put back other" "$(git -C "$REMOTE" log -1 --format=%s feat/second-change)"
  eq "other in to-do in the branch" to-do "$(status_on_remote other feat/second-change)"
  eq "developer never moves" "$dev" "$(remote_sha developer)"
}

# S-347 (I-1338, I-1370, I-1441): a start and a repair read the index of origin/developer through a clone, never the root's;
# both print "shape: ok" and never index.py's "moved:" line.
test_s_347() {
  steps_fixture
  local dev
  ix_at "$R" move multi doing
  ix_at "$R" move multi dev
  s_root_commit "multi in dev with its steps left"
  dev="$(remote_sha developer)"
  s_request "$R" local-one
  git -C "$R" add -A
  git -C "$R" commit -q -m "only here"
  run open feat/local-one --request local-one
  rc_is 1
  has "request:local-one is not on origin/developer: committed at the root only"
  has "error: request:local-one was not started (above); nothing was created"
  git -C "$R" reset -q --hard "$dev"
  run open "$B" --request sample
  rc_is 0
  has "shape: ok"
  hasnt "moved: request:sample"
  eq "a request of origin/developer starts" doing "$(status_on_remote sample "$B")"
  run index move multi doing --repair --reason "step2 left"
  rc_is 0
  has "shape: ok"
  hasnt "moved: request:multi"
  eq "the title" "chore(requests): repair multi" "$(git -C "$REMOTE" log -1 --format=%s fix/repair-multi)"
  eq "developer never moves" "$dev" "$(remote_sha developer)"
}

# S-336 (I-523 to I-526, I-528, I-542, I-552, I-1408): the usage of step: no action, --help, no work, a request name that is
# none, a work that records no request, --at with nothing, or with a name and no sha, which is HEAD today; a range of
# the work.
test_s_336() {
  steps_fixture
  local none="$TODAY-none"
  run open "$B" --request multi
  rc_is 0
  run open feat/none
  rc_is 0
  run step
  rc_is 2
  has "usage: step start <work> [--request <name>]"
  run step --help
  rc_is 0
  has "Usage: bash tests/caw-work.sh <command> [args] [--help]"
  run step start
  rc_is 2
  has "usage: step start <work> [--request <name>]"
  run step start "$W" --request
  rc_is 2
  has "--request needs a name"
  run step "done" "$W" --request ""
  rc_is 2
  has "--request needs a name"
  run step start "$W" --request acme/multi
  rc_is 2
  has "is one request of the index of maintainers/"
  run step start "$none"
  rc_is 2
  has ".work/clones/$none records no request: give --request <name>"
  run step start "$W"
  rc_is 0
  has "up to date: developer has nothing new"
  run step "done" "$W" --at ""
  rc_is 2
  has "--at needs a sha"
  # An empty sha is HEAD: what refuses the done is the index, for want of the summary of the step.
  run step "done" "$W" --at claude-cli-agents-workspace=
  rc_is 1
  has "Stopped"
  eq "the step stays started" doing "$(step_field step1 status)"
  run step range "$W"
  rc_is 0
}

# S-337 (I-527, I-530, I-532, I-535, I-545, I-546, I-553, I-557): what the steps refuse, recording nothing: no index.py in the
# clone, an index not readable, a done with no start, --at outside the branch, no lib/index-driver.sh, every step done;
# with no base recorded a range takes developer. The clones of a promotion and of a fix (I-527) are of step5.
test_s_337() {
  steps_fixture
  run open "$B" --request multi
  rc_is 0
  local state words program="$C/workspace/scripts/index.py" lib="$R/workspace/scripts/lib/index-driver.sh"
  local here=claude-cli-agents-workspace config other
  state="$(s_state "$C")"
  mv "$program" "$BASE/index.$CURRENT.py"
  run step start "$W"
  rc_is 1
  has "no workspace/scripts/index.py; nothing was changed"
  mv "$BASE/index.$CURRENT.py" "$program"
  printf 'not json\n' >"$C/maintainers/requests/index.json"
  for words in start "done"; do
    run step "$words" "$W"
    rc_is 1
    has "request:multi: the index of the work branch could not be read"
  done
  run step range "$W"
  rc_is 1
  has "request:multi: the index of the work branch could not be read"
  git -C "$C" checkout -q -- maintainers/requests/index.json
  config="$(cat "$C/.git/config")"
  git -C "$C" config --unset caw.base
  run step range "$W"
  rc_is 0
  printf '%s\n' "$config" >"$C/.git/config"
  run step "done" "$W"
  rc_is 1
  has "request:multi step1 is pending with no base: bash tests/caw-work.sh step start $W first"
  eq "nothing recorded" "$state" "$(s_state "$C")"
  run step start "$W"
  rc_is 0
  state="$(s_state "$C")"
  run step "done" "$W" --at "$here=nope"
  rc_is 1
  has "--at: the work branch has no commit nope"
  developer_gains d.txt elsewhere
  git -C "$C" fetch -q origin developer
  run step "done" "$W" --at "$here=origin/developer"
  rc_is 1
  has "--at: origin/developer is not in the work branch"
  run step "done" "$W" --at nope
  rc_is 1
  has "--at: the work branch has no commit nope"
  mv "$lib" "$BASE/driver.$CURRENT.sh"
  run step start "$W"
  rc_is 1
  has "workspace/scripts/lib/index-driver.sh not found"
  mv "$BASE/driver.$CURRENT.sh" "$lib"
  eq "nothing more recorded" "$state" "$(s_state "$C")"
  # A request of two steps done, in the index of a work that records none.
  run open feat/other-change
  rc_is 0
  other="$(s_clone_of "$TODAY-other-change")"
  mkdir -p "$other/maintainers/requests/to-do"
  printf '# All\n\n## 11. Steps and effort\n\n### step1: a\n\n### step2: b\n' >"$other/maintainers/requests/to-do/all.md"
  ix_at "$other" add request all summary="All done" ready=true \
    'steps=[{"id": "step1", "profile": ["developer"], "model": "m", "effort": "low", "status": "done"}, {"id": "step2", "profile": ["developer"], "model": "m", "effort": "low", "status": "done"}]'
  for words in start "done"; do
    run step "$words" "$TODAY-other-change" --request all
    rc_is 1
    has "every step of request:all is done: /caw-merge takes it"
  done
}

# S-338 (I-536, I-540, I-554, I-555): a step start and a range whose remote cannot be read; a merge of the base that fails
# with no conflict: git itself, and a hook that refuses the commit; a range with no workspace/scripts/step-range.py.
test_s_338() {
  steps_fixture
  run open "$B" --request multi
  rc_is 0
  local state program="$R/workspace/scripts/step-range.py"
  state="$(s_state "$C")"
  s_remote off "$C"
  run step start "$W"
  rc_is 1
  has "could not fetch developer from the remote of the clone: nothing was recorded"
  run step range "$W"
  rc_is 1
  has "could not fetch developer from the remote of the clone"
  s_remote on "$C"
  developer_gains b.txt moved
  s_git_shim
  S_GIT_FAIL=merge PATH="$S_SHIM:$PATH" run step start "$W"
  rc_is 1
  has "the merge of origin/developer into $B failed: fatal: refused by the test"
  # git keeps the merge to be finished when a hook refuses its commit: today that is a conflict with no file.
  printf '#!/bin/sh\necho "no commit today" >&2\nexit 1\n' >"$C/.git/hooks/commit-msg"
  chmod +x "$C/.git/hooks/commit-msg"
  run step start "$W"
  rc_is 3
  has "conflict: "
  rm -f "$C/.git/hooks/commit-msg"
  git -C "$C" merge --abort
  mv "$program" "$BASE/step-range.$CURRENT.py"
  run step range "$W"
  rc_is 1
  has "error: workspace/scripts/step-range.py not found"
  mv "$BASE/step-range.$CURRENT.py" "$program"
  eq "nothing recorded or merged" "$state" "$(s_state "$C")"
}

# S-345 (I-1359, I-1439): the repair, a commit of a work clone (fix/repair-<name>), takes request:<name>.md as the name, and
# refuses a request the index of the branch does not have, the clone opened for it closed again; developer never moves.
test_s_345() {
  steps_fixture
  ix_at "$R" move request:multi doing
  ix_at "$R" move request:multi dev
  s_root_commit "to dev before the steps flow"
  local before
  before="$(remote_sha developer)"
  run index move request:nope.md doing --repair --reason x
  rc_is 1
  has "refused: the repair of request:nope: nothing was committed:"
  has "request:nope cannot be repaired: "
  has "(the index of fix/repair-nope)"
  [ ! -e "$R/.work/clones/$TODAY-repair-nope" ]; check "the clone opened for it is closed again" $?
  run index move request:multi.md doing --repair --reason x
  rc_is 0
  has "chore(requests): repair multi"
  has "request: maintainers/requests/doing/multi.md (in progress again, in the branch); after the merge: /caw-request multi"
  eq "one commit on developer" "$before" "$(git -C "$REMOTE" rev-parse fix/repair-multi^)"
  eq "the request is in doing in the branch" doing "$(status_on_remote multi fix/repair-multi)"
  eq "developer never moves" "$before" "$(remote_sha developer)"
}
