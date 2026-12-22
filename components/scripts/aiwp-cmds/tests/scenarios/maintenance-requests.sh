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
# unknown option are usage errors; the form <work>/<clone> finds no recorded request; merged in the clone leaves the root
# free to start, merged at the root stops every later start until its commit is on the remote.
test_s_332() {
  requests_fixture
  local usage="usage: merged [<work>] [--request <name>]"
  run start sample
  rc_is 0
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
  has "error: merged with no <work> needs --request <name>"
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
  run start other
  rc_is 0
  has "chore(requests): start other"
  run merged --request idea
  rc_is 0
  has "request: maintainers/requests/dev/idea.md (dev; claude-cli-agents-workspace at "
  run start sample
  rc_is 1
  has "developer has 1 commit(s) not on origin/developer: /caw-merge takes them first"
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

# S-335 (I-501, I-520, I-521): index on maintainers/: --root twice is a usage error; set steps=, set --step and steps-reset
# write and commit nothing; eligible gives index.py's exit 3; show prints what index.py prints, the sha of this
# repository included.
test_s_335() {
  steps_fixture
  run start multi
  rc_is 0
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

# S-339 (I-559, I-567, I-568, I-569, I-576, I-1411): drop: --help prints the usage, exit 0; refused with a dirty index at the root,
# for a request in dev, a plan promoted, an item dropped already and one archived; the index read is the one of
# origin/developer.
test_s_339() {
  requests_fixture
  local name to dir dev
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
  run drop gone
  rc_is 0
  dev="$(remote_sha developer)"
  run drop --help
  rc_is 0
  has "Usage: bash tests/caw-work.sh <command> [args] [--help]"
  for dir in requests plans archive; do
    printf ' ' >>"$R/maintainers/$dir/index.json"
    run drop other
    rc_is 1
    has "refused: chore(requests): drop other: nothing was committed or pushed:"
    has "1 file(s) not committed at the root (git status): commit or remove them first"
    git -C "$R" checkout -q -- "maintainers/$dir/index.json"
  done
  run drop d
  rc_is 1
  has "request:d is in dev: its code already entered dev"
  run drop plan:p
  rc_is 1
  has "plan:p is promoted (its request carries it): it goes to the archive by /caw-archive"
  run drop gone
  rc_is 1
  has "request:gone is dropped, in the archive already"
  run drop old
  rc_is 1
  has "request:old is archived, in the archive already"
  # A request only the local index holds: the index of origin/developer does not know it.
  s_request "$R" local-one
  git -C "$R" add -A
  git -C "$R" commit -q -m "only here"
  run drop local-one
  rc_is 1
  has "developer has 1 commit(s) not on origin/developer: /caw-merge takes them first"
  has "local-one cannot be dropped: "
  has "(the index of origin/developer)"
  eq "nothing pushed" "$dev" "$(remote_sha developer)"
}

# S-340 (I-1410): archive and drop refuse, committing nothing: a root that is no git repository, a dirty index, an index.py that
# refuses.
test_s_340() {
  requests_fixture
  local command state dev
  s_index_stub "$R"
  s_root_commit "an index.py that refuses on demand"
  dev="$(remote_sha developer)"
  mv "$R/.git" "$BASE/root-git.$CURRENT"
  for command in archive "drop other"; do
    # shellcheck disable=SC2086  # "drop other" is two arguments
    run $command
    rc_is 1
    has "error: could not fetch origin at the root: nothing was committed or pushed"
  done
  mv "$BASE/root-git.$CURRENT" "$R/.git"
  printf ' ' >>"$R/maintainers/requests/index.json"
  for command in archive "drop other"; do
    # shellcheck disable=SC2086
    run $command
    rc_is 1
    has "1 file(s) not committed at the root (git status): commit or remove them first"
  done
  git -C "$R" checkout -q -- maintainers/requests/index.json
  state="$(s_state "$R")"
  S_INDEX_REFUSE=archive run archive
  rc_is 1
  has "refused: by the test"
  has "error: chore(archive): archive was refused by the index script (above): rolled back; nothing was committed or pushed"
  S_INDEX_REFUSE=drop run drop other
  rc_is 1
  has "refused: by the test"
  has "error: chore(requests): drop other was refused by the index script (above): rolled back; nothing was committed or pushed"
  eq "the root as it was" "$state" "$(s_state "$R")"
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

# S-343 (I-1340, I-1343, I-1367, I-1371, I-1373, I-1374, I-1378, I-1384): start refuses, rolled back and nothing pushed: an index that cannot
# be read, a request in the archive, HEAD moved midway, a move index.py refuses, a file of another session in the
# commit; then its title, body and trailer.
test_s_343() {
  requests_fixture
  local dev other
  printf '{' >"$R/maintainers/requests/index.json"
  s_root_commit "a broken index"
  run start sample
  rc_is 1
  has "refused: chore(requests): start sample: nothing was committed or pushed:"
  has "the index of origin/developer cannot be read: "
  git -C "$R" revert --no-edit HEAD >/dev/null
  git -C "$R" push -q origin developer
  run drop other
  rc_is 0
  run start other
  rc_is 1
  has "request:other is dropped, in the archive of origin/developer: it does not run"
  s_index_stub "$R"
  s_root_commit "an index.py that refuses on demand"
  dev="$(remote_sha developer)"
  other="$(other_merge)"
  export CAW_TEST_HOOK_AFTER_CHECKS="git merge -q --ff-only $other"
  run start sample
  unset CAW_TEST_HOOK_AFTER_CHECKS
  moved_refused "$dev" "$other"
  has "the root's developer moved during this operation"
  git -C "$R" reset -q --hard "$dev"
  S_INDEX_REFUSE=move run start sample
  rc_is 1
  has "refused: by the test"
  has "error: chore(requests): start sample was refused by the index script (above): rolled back; nothing was committed or pushed"
  eq "the root as it was" "$dev" "$(s_state "$R")"
  run start sample --branch "$B"
  rc_is 0
  eq "the title" "chore(requests): start sample" "$(dev_title)"
  eq "one commit" "$dev" "$(git -C "$REMOTE" rev-parse developer^)"
  OUT="$(git -C "$REMOTE" log -1 --format=%B developer)"
  has "- in progress on the branch $B"
  has "[#automatic-agent-commit]"
  # Last, because the two commands part here: another session writes a file while the move is made.
  s_request "$R" second
  s_root_commit "one more request"
  dev="$(remote_sha developer)"
  export CAW_TEST_HOOK_AFTER_OPERATION="printf 'x\n' >maintainers/requests/stray.txt"
  run start second
  unset CAW_TEST_HOOK_AFTER_OPERATION
  rc_is 1
  has "refused: the commit is not only chore(requests): start second: rolled back, nothing was pushed:"
  eq "developer of the root undone" "$dev" "$(git -C "$R" rev-parse HEAD)"
  eq "nothing pushed" "$dev" "$(remote_sha developer)"
}

# S-346 (I-1387, I-1388, I-1442): the put back of close --discard: refused with nothing deleted while the request is in to-do or in
# dev in the index of origin/developer; a request gone from doing/ there is only an attention line; a move index.py
# refuses is rolled back and the work stays.
test_s_346() {
  requests_fixture
  local dev w2="$TODAY-second-change"
  run start sample
  run open "$B" --request sample
  rc_is 0
  ix_at "$R" move sample to-do
  mkdir -p "$R/maintainers/requests/doing"
  cp "$R/maintainers/requests/to-do/sample.md" "$R/maintainers/requests/doing/sample.md"
  s_root_commit "sample in to-do, a copy left in doing"
  run close "$W" --discard
  rc_is 1
  has "refused: chore(requests): put back sample: nothing was committed or pushed:"
  has "request:sample is in to-do on origin/developer, not doing: nothing to put back"
  has "error: .work/clones/$W was not deleted: fix what the lines above say and close again"
  ix_at "$R" move sample dev
  s_root_commit "sample in dev, a copy left in doing"
  run close "$W" --discard
  rc_is 1
  has "request:sample is in dev on origin/developer, not doing: nothing to put back"
  [ -d "$C" ]; check "the clone stays" $?
  git -C "$R" rm -q -- maintainers/requests/doing/sample.md
  s_root_commit "the copy gone"
  run close "$W" --discard
  rc_is 0
  has "attention: maintainers/requests/doing/sample.md is not on origin/developer (moved or put back already): no request to move"
  has "discarded: .work/clones/$W (the remote branch stays)"
  run start other
  run open feat/second-change --request other
  rc_is 0
  s_index_stub "$R"
  s_root_commit "an index.py that refuses on demand"
  dev="$(remote_sha developer)"
  S_INDEX_REFUSE=move run close "$w2" --discard
  rc_is 1
  has "error: chore(requests): put back other was refused by the index script (above): rolled back; nothing was committed or pushed"
  has "error: .work/clones/$w2 was not deleted: fix what the lines above say and close again"
  [ -d "$(s_clone_of "$w2")" ]; check "the second clone stays" $?
  eq "nothing pushed" "$dev" "$(remote_sha developer)"
  eq "other stays in doing" doing "$(status_on_remote other)"
}

# S-347 (I-1338, I-1370, I-1441): a start and a repair read the index of origin/developer, never the local one; its copy failing
# refuses; both print index.py's "moved:" line and never "shape: ok".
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
  run start local-one
  rc_is 1
  has "request:local-one is not on origin/developer: committed here only"
  git -C "$R" reset -q --hard "$dev"
  s_git_shim
  # Today's copy is made by git archive, the new one by git checkout-index.
  S_GIT_FAIL="archive checkout-index" PATH="$S_SHIM:$PATH" run start sample
  rc_is 1
  has "error: the index of origin/developer could not be read: nothing was committed or pushed"
  eq "nothing pushed" "$dev" "$(remote_sha developer)"
  run start sample
  rc_is 0
  has "moved: request:sample to-do -> doing maintainers/requests/doing/sample.md"
  hasnt "shape: ok"
  run index move multi doing --repair --reason "step2 left"
  rc_is 0
  has "moved: request:multi dev -> doing"
  hasnt "shape: ok"
  eq "the title" "chore(requests): repair multi" "$(dev_title)"
}

# S-336 (I-523 to I-526, I-528, I-542, I-552, I-1408): the usage of step: no action, --help, no work, a request name that is
# none, a work that records no request, --at with nothing, or with a name and no sha, which is HEAD today; a range of
# the work.
test_s_336() {
  steps_fixture
  local none="$TODAY-none"
  run start multi
  rc_is 0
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
  run start multi
  rc_is 0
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
  run start multi
  rc_is 0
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

# S-345 (I-1359, I-1439): the repair takes request:<name>.md as the name, and refuses a request the index does not have.
test_s_345() {
  steps_fixture
  ix_at "$R" move request:multi doing
  ix_at "$R" move request:multi dev
  s_root_commit "to dev before the steps flow"
  local before
  before="$(remote_sha developer)"
  run index move request:nope.md doing --repair --reason x
  rc_is 1
  has "request:nope cannot be repaired: "
  has "nothing was committed or pushed"
  eq "nothing moved" "$before" "$(remote_sha developer)"
  run index move request:multi.md doing --repair --reason x
  rc_is 0
  has "chore(requests): repair multi"
  eq "one commit" "$before" "$(git -C "$REMOTE" rev-parse developer^)"
  eq "the request is in doing" doing "$(status_on_remote multi)"
}
