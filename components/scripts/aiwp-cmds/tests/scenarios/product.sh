# shellcheck shell=bash
# The new parity scenarios of aiwp-cmds, product side: open, run, status, close and the gate. A
# fragment: the parity runner sources it after the head of the product's suite
# (workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh: fixture, run, has, rc_is, eq, check) and calls each function.
# Each one writes the command lines of today and asserts what the command does today. product-push.sh,
# product-requests.sh and product-docker.sh use the s_ helpers written here, so they are sourced after this file.
# SC2319: check takes the status of the test right before it. SC2154, SC2034: the variables are the suite's (OUT, RC,
# FAKE_*). SC2329: the runner calls each function by name.
# shellcheck disable=SC2319,SC2154,SC2034,SC2329

# Prints a folder with links to the tools the command and git need, but the ones named: a PATH without them.
s_path_without() { # tool...
  local dir="$BASE/path.$CURRENT.$1" tool at
  if [ ! -d "$dir" ]; then
    mkdir -p "$dir"
    for tool in bash sh env git python3 docker timeout awk sed grep tr head tail sort uniq cat cut wc mkdir rm rmdir mv \
      cp ln ls mktemp dirname basename date find chmod touch sleep uname id ps xargs tee cmp comm diff expr od tar \
      readlink stat; do
      case " $* " in *" $tool "*) continue ;; esac
      at="$(type -P "$tool" || true)"
      [ -z "$at" ] || ln -s "$at" "$dir/$tool"
    done
  fi
  printf '%s\n' "$dir"
}

# Writes a git, in the folder S_SHIM, that fails the subcommands S_GIT_FAIL (one or more, separated by spaces) when its
# arguments hold S_GIT_FAIL_ARG (none: always) and passes every other call to the git of the PATH.
s_git_shim() {
  S_SHIM="$BASE/shim.$CURRENT"
  mkdir -p "$S_SHIM"
  {
    printf '#!/usr/bin/env bash\nreal=%q\n' "$(type -P git)"
    cat <<'SHIM'
words=("$@")
i=0
while [ "$i" -lt "$#" ]; do
  case "${words[$i]}" in
    -C | -c) i=$((i + 2)) ;;
    -*) i=$((i + 1)) ;;
    *) break ;;
  esac
done
case " ${S_GIT_FAIL:-} " in
  *" ${words[$i]:-no subcommand} "*)
    case "$*" in *"${S_GIT_FAIL_ARG:-}"*) echo "fatal: refused by the test" >&2; exit 128 ;; esac
    ;;
esac
exec "$real" "$@"
SHIM
  } >"$S_SHIM/git"
  chmod +x "$S_SHIM/git"
}

# Points origin of a repository at a folder that does not exist (off) or back at the bare remote of the fixture (on).
s_remote() { # off|on, repository
  if [ "$1" = off ]; then
    git -C "$2" remote set-url origin "$BASE/gone.$CURRENT.git"
  else
    git -C "$2" remote set-url origin "$BASE/remote.$CURRENT.git"
  fi
}

# Replaces scripts/aiwp-gate.sh by one that prints its arguments, one per <>, and exits S_GATE_EXIT.
s_gate_stub() {
  cat >"$R/scripts/aiwp-gate.sh" <<'STUB'
#!/usr/bin/env bash
printf 'gate:'
printf ' <%s>' "$@"
printf '\n'
exit "${S_GATE_EXIT:-0}"
STUB
}

# S-285 (I-006, I-007, I-028, I-037, I-039): the usage: its opening, the internal list, the exit table, Environment.
test_s_285() {
  fixture
  run --help
  rc_is 0
  has "Usage: scripts/aiwp-cmds.sh <command> [args] [--help]"
  has "Work happens in .work/clones/<work>/<clone>/: a local clone"
  has "<work> is <yyyy-mm-dd>-<kebab-slug>, one folder per request."
  hasnt "The transition commits on developer"
  has "Internal: _autopush <clone>, _precommit <clone>, _prepush <clone> <remote> (refs on stdin)"
  has "_close-check <work>..."
  hasnt "_open-way-down"
  hasnt "_scan-custom"
  has "Exit: 0 ok; 1 refused or failed; 2 usage error; 3 blocked by the Docker network check"
  has "Environment: AIWP_SECRETS_CMD replaces the gitleaks run"
  hasnt "Examples:"
}

# S-286 (I-001, I-040, I-100): a refusal is "error: <msg>" on stderr with its exit; the usage needs no library, open
# refuses without lib/projects.sh.
test_s_286() {
  fixture
  local none="2026-11-17-none"
  rm -f "$R/scripts/lib/projects.sh" "$R/scripts/lib/flow-hooks.sh" "$R/scripts/lib/index-driver.sh"
  run close "$none"
  rc_is 1
  eq "the message alone" "error: not found: .work/clones/$none" "$OUT"
  OUT="$(cd "$R" && bash "$R/scripts/aiwp-cmds.sh" close "$none" 2>/dev/null)"
  eq "nothing on stdout" "" "$OUT"
  run --help
  rc_is 0
  has "Usage: scripts/aiwp-cmds.sh"
  run open "$W" app
  rc_is 1
  has "error: scripts/lib/projects.sh not found"
  [ ! -e "$R/.work/clones/$W" ]; check "nothing created" $?
}

# S-287 (I-042, I-239, I-277): the product has no help per command: an unknown option, a work name, the usage line.
test_s_287() {
  fixture
  run open --help
  rc_is 2
  has "error: unknown option: --help"
  run status --help
  rc_is 0
  has "no clone under .work/clones/--help"
  run close --help
  rc_is 2
  has "usage: close <work> [--discard [--start-over]]"
}

# S-288 (I-046, I-048, I-056, I-058, I-059, I-061): .work/clones is a link: open, status and close work through it, run
# refuses the clone, whose physical path is not under it.
test_s_288() {
  fixture
  local works="$BASE/works.$CURRENT"
  mkdir -p "$R/.work" "$works"
  ln -s "$works" "$R/.work/clones"
  run open "$W" app
  rc_is 0
  has "path: .work/clones/$W/app"
  [ -d "$works/$W/app/.git" ]; check "the clone is in the folder the link names" $?
  eq "its source" "$R/projects/app" "$(git -C "$works/$W/app" config aiwp.source)"
  eq "pushed" "$(git -C "$works/$W/app" rev-parse HEAD)" "$(remote_sha feat/sample-change)"
  run run "$W/app" -- pwd
  rc_is 1
  has "refused: $W/app is not a clone under .work/clones/<work>/"
  run status "$W"
  rc_is 0
  has ".work/clones/$W/app  branch=feat/sample-change base=developer"
  run close "$W"
  rc_is 0
  has "closed: .work/clones/$W"
  [ ! -e "$works/$W" ]; check "the work is gone" $?
  [ -L "$R/.work/clones" ]; check "the link stays" $?
}

# S-294 (I-081, I-084, I-085, I-086, I-087): a second positional is a second repo; an unknown option and --request with no
# value are usage errors; of a repeated --request or --branch the last one wins.
test_s_294() {
  fixture
  local_repo other
  run open "$W" app other
  rc_is 0
  has "path: .work/clones/$W/app"
  has "path: .work/clones/$W/other"
  local w2="2026-11-17-second" w3="2026-11-18-third"
  run open "$w2" app --nope
  rc_is 2
  has "error: unknown option: --nope"
  run open "$w2" app --request
  rc_is 2
  has "error: --request needs a file"
  [ ! -e "$R/.work/clones/$w2" ]; check "nothing created" $?
  todo_request r
  run open "$w2" app --request nope --request r
  rc_is 0
  has "request: custom/requests/doing/r.md (in progress in .work/clones/$w2)"
  run open "$w3" app --branch feat/one --branch feat/two
  rc_is 0
  has "pushed: feat/two"
  eq "the first one is not created" none "$(remote_sha feat/one)"
}

# S-295 (I-116, I-118, I-119): open prints the state of the project scripts/aiwp-project-state.sh gives.
test_s_295() {
  fixture
  cat >"$R/scripts/aiwp-project-state.sh" <<'STUB'
#!/usr/bin/env bash
printf 'project\tapp\tapp\t%s\t%s\t0.3.0\t%s\tdeveloper\t-\t-\t-\t%s\n' "$S_STATE" "$S_MARKER" "$S_PENDING" "$S_DOWN"
STUB
  export S_STATE=outdated S_MARKER=0.1.0 S_PENDING=0.2.0,0.3.0 S_DOWN=yes
  run open "$W" app
  rc_is 0
  has "attention: projects/app has a way down pending: a fix merged on main or qa is not in the branch below it yet (/bugfix takes it down); nothing is blocked"
  has "attention: projects/app is on workspace version 0.1.0, the workspace on 0.3.0, with migrations 0.2.0, 0.3.0 pending."
  export S_STATE=current S_MARKER=0.3.0 S_PENDING=- S_DOWN=no
  run open "$W" app
  rc_is 0
  has "state: projects/app is up to date (marker 0.3.0)"
  hasnt "attention:"
  export S_STATE=newer S_MARKER=0.4.0
  run open "$W" app
  rc_is 0
  has "state: projects/app has marker 0.4.0, newer than the workspace (0.3.0)"
  export S_STATE=workspace S_MARKER=-
  run open "$W" app
  rc_is 0
  has "state: projects/app is the workspace's own repository"
  unset S_STATE S_MARKER S_PENDING S_DOWN
}

# S-296 (I-093, I-125, I-126): what stops an open before or while it clones: a flow with no base, a kind with no such type,
# a fix whose remote cannot be read, a second repo that is missing (the first clone stays), a git clone that fails.
test_s_296() {
  fixture
  mv "$R/scripts/git-flow.py" "$R/scripts/git-flow-real.py"
  cat >"$R/scripts/git-flow.py" <<'PY'
import os, subprocess, sys
if sys.argv[1:2] in (['base'], ['start']):  # today's open asks for the base first; the new one, for both at once
    sys.exit('refused: no base, by the test')
real = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'git-flow-real.py')
sys.exit(subprocess.call([sys.executable, '-I', real, *sys.argv[1:]]))
PY
  run open "$W" app
  rc_is 1
  has "the git flow gave no base for feat/sample-change"
  mv "$R/scripts/git-flow-real.py" "$R/scripts/git-flow.py"
  run open "$W" custom --branch fix-qa/sample
  rc_is 1
  has "error: custom: fix-qa/sample: a "
  has "is not of the flow of custom/"
  has "; nothing was created"
  s_remote off "$R/projects/app"
  run open "$W" app --branch fix-main/sample
  rc_is 1
  has "could not read the remote of app: a fix-main/ branch starts from the last version of main of the remote; nothing was created"
  s_remote on "$R/projects/app"
  [ ! -e "$R/.work/clones/$W" ]; check "nothing created so far" $?
  eq "nothing on the remote" "none none" "$(remote_sha feat/sample-change) $(remote_sha fix-main/sample)"
  local_repo other
  run open "$W" app missing other
  rc_is 1
  has "error: repo not found: missing"
  [ -d "$(clone)" ]; check "the clone of the first repo stays" $?
  eq "its branch is on the remote" "$(git -C "$(clone)" rev-parse HEAD)" "$(remote_sha feat/sample-change)"
  local w2="2026-11-17-no-clone"
  s_git_shim
  S_GIT_FAIL=clone PATH="$S_SHIM:$PATH" run open "$w2" app
  rc_is 128
  has "fatal: refused by the test"
  [ ! -e "$R/.work/clones/$w2/app" ]; check "no clone" $?
  [ -d "$R/.work/clones/$w2" ]; check "its work folder stays, empty" $?
  eq "no branch on the remote" none "$(remote_sha feat/no-clone)"
}

# S-298 (I-129, I-131, I-133, I-137, I-142): open and its remote: a common branch goes on from the local base when the fetch
# fails, a fix does not; no developer anywhere: main; an unreadable ls-remote of the branch counts as absent; a normal
# open sets no upstream, drops the copied tracking refs and keeps the copied tags.
test_s_298() {
  fixture
  local app="$R/projects/app" c w2="2026-11-17-fix" w3="2026-11-18-plain" w4="2026-11-19-unread"
  s_remote off "$app"
  run open "$W" app
  rc_is 0
  has "attention: could not fetch developer from the remote of app; the branch starts from the local developer"
  has "attention: the first push of feat/sample-change failed; run: bash scripts/aiwp-cmds.sh push $W/app"
  eq "from the local developer" "$(git -C "$app" rev-parse developer)" "$(git -C "$(clone)" rev-parse HEAD)"
  s_remote on "$app"
  s_git_shim
  S_GIT_FAIL=fetch PATH="$S_SHIM:$PATH" run open "$w2" app --branch fix-main/sample
  rc_is 1
  has "could not fetch main from the remote of app: a fix-main/ branch starts from the last version of main of the remote; nothing was created for app"
  [ ! -e "$R/.work/clones/$w2" ]; check "nothing created" $?
  local_repo plain
  git -C "$R/projects/plain" switch -q main
  git -C "$R/projects/plain" branch -q -D developer
  git init -q --bare -b main "$BASE/plain.$CURRENT.git"
  git -C "$R/projects/plain" remote add origin "$BASE/plain.$CURRENT.git"
  git -C "$R/projects/plain" push -q origin main
  run open "$w3" plain
  rc_is 0
  has "attention: plain has no developer (the git flow is not adopted there yet): feat/plain starts from main, its base until then"
  eq "its base" main "$(git -C "$R/.work/clones/$w3/plain" config aiwp.base)"
  git -C "$app" branch local-only
  git -C "$app" tag t-local
  S_GIT_FAIL=ls-remote S_GIT_FAIL_ARG=refs/heads/feat/unread PATH="$S_SHIM:$PATH" run open "$w4" app
  rc_is 0
  has "pushed: feat/unread"
  c="$R/.work/clones/$w4/app"
  eq "no upstream" "" "$(git -C "$c" config branch.feat/unread.merge)"
  eq "the copied refs of projects/app are gone" "" "$(git -C "$c" for-each-ref refs/remotes/origin/local-only)"
  eq "developer is the remote's" "$(remote_sha developer)" "$(git -C "$c" rev-parse refs/remotes/origin/developer)"
  eq "the copied tag stays" t-local "$(git -C "$c" tag)"
}

# S-302 (I-211, I-212, I-215, I-1403): run with no arguments or a crooked --level runs nothing, exit 2; a repeated --level is
# passed on and the last one is recorded.
test_s_302() {
  fixture
  cp "$SCRIPT_DIR/run-record.py" "$R/scripts/"
  run open "$W" app
  rc_is 0
  local c id usage="usage: run <work>/<clone> [--level 1|2|3|4|production] [--class <class>] -- <command>..."
  c="$(clone)"
  run run
  rc_is 2
  has "$usage"
  run run "$W/app" --level
  rc_is 2
  has "$usage"
  run run "$W/app" --level -- touch marker
  rc_is 2
  has "$usage"
  [ ! -e "$c/marker" ]; check "nothing ran" $?
  run run "$W/app" --level 1 --level 2 -- true
  rc_is 0
  id="$(head -n 1 "$c/.work-branch-hash" 2>/dev/null)"
  eq "one step recorded, with the last level" "2 pass" "$(python3 -I -c 'import json, sys
for step in json.load(open(sys.argv[1], encoding="utf-8"))["steps"]:
    print(step.get("level", "-"), step["result"])
' "$R/.work/logs/$id/request-steps.json" 2>&1)"
}

# S-303 (I-067, I-241, I-242): status fetches nothing, skips a clone whose .git is a file, shows "?" for a repository with no
# record, and counts the commits off the remote.
test_s_303() {
  fixture
  run open "$W" app
  rc_is 0
  local c work="$R/.work/clones/$W"
  c="$(clone)"
  mkdir -p "$work/linked"
  printf 'gitdir: %s/.git\n' "$c" >"$work/linked/.git"
  git init -q -b main "$work/unknown"
  s_remote off "$c"
  commit_in "$c" a.txt one
  has "aiwp: NOT pushed: feat/sample-change stays only in this clone"
  run status "$W"
  rc_is 0
  has ".work/clones/$W/app  branch=feat/sample-change base=developer ahead=1 not-pushed=1 uncommitted=0 owner=none"
  has ".work/clones/$W/unknown  branch=? base=?"
  hasnt "$W/linked"
  hasnt "could not fetch"
}

# S-304 (I-066): with no timeout(1) every remote call fails: open starts from the local base, nothing is pushed, close
# refuses.
test_s_304() {
  fixture
  local bare
  bare="$(s_path_without timeout)"
  PATH="$bare" run open "$W" app
  rc_is 0
  has "attention: could not fetch developer from the remote of app; the branch starts from the local developer"
  has "attention: the first push of feat/sample-change failed"
  PATH="$bare" run push "$W/app"
  rc_is 1
  has "aiwp: NOT pushed: feat/sample-change stays only in this clone"
  eq "nothing on the remote" none "$(remote_sha feat/sample-change)"
  PATH="$bare" run status "$W"
  rc_is 0
  has "branch=feat/sample-change base=developer"
  PATH="$bare" run close "$W"
  rc_is 1
  has "app: commits not on the remote"
  [ -d "$(clone)" ]; check "the clone stays" $?
}

# S-306 (I-280, I-294, I-308): close of an unknown work; a discard whose request left doing/ moves no request; a folder
# that cannot be deleted stops close with rm's error, the remote branch kept.
test_s_306() {
  fixture
  run close 2026-11-17-none
  rc_is 1
  has "error: not found: .work/clones/2026-11-17-none"
  todo_request r
  run open "$W" app --request r
  rc_is 0
  ixc move r dev >/dev/null
  git -C "$R/custom" add -A
  git -C "$R/custom" commit -q -m "r in dev"
  run close "$W" --discard
  rc_is 0
  has "attention: custom/requests/doing/r.md is not in doing/ on developer of custom/ (moved or deleted): no request to move"
  has "closed: .work/clones/$W"
  hasnt "pending again"
  eq "the request stays where it was" '"dev"' "$(entry_field r status)"
  local w2="2026-11-18-stuck"
  run open "$w2" app
  rc_is 0
  chmod 555 "$R/.work/clones"
  run close "$w2" --discard
  chmod 755 "$R/.work/clones"
  rc_is 1
  hasnt "closed: .work/clones/$w2"
  [ -d "$R/.work/clones/$w2" ]; check "the work folder stays" $?
  [ "$(remote_sha feat/stuck)" != none ]; check "its remote branch stays" $?
}

# S-316 (I-012): gate, apply, developer, checkpoint, bring and bring-branch with --help reach aiwp-gate.sh.
test_s_316() {
  fixture
  s_gate_stub
  local command
  for command in gate apply developer checkpoint bring bring-branch; do
    run "$command" --help
    rc_is 0
    eq "$command --help" "gate: <$command> <--help>" "$OUT"
  done
}

# S-318 (I-063): run takes the absolute path of a clone; a folder outside .work/clones/ and a subfolder of a clone are
# refused.
test_s_318() {
  fixture
  run open "$W" app
  rc_is 0
  local c
  c="$(clone)"
  run run "$c" -- pwd
  rc_is 0
  eq "runs in the clone" "$c" "$OUT"
  run run "$R/tmp" -- touch marker
  rc_is 1
  has "refused: $R/tmp is not a clone under .work/clones/<work>/"
  mkdir -p "$c/sub"
  run run "$W/app/sub" -- touch marker
  rc_is 1
  has "not a clone: $W/app/sub"
  [ ! -e "$R/tmp/marker" ] && [ ! -e "$c/sub/marker" ]; check "nothing ran" $?
}

# S-341 (I-589, I-590, I-591, I-592, I-593): the gate's own commands get their arguments as they are, and its exit comes back.
test_s_341() {
  fixture
  s_gate_stub
  S_GATE_EXIT=0 run apply acme/infra modules/net --apply "a plan.tfplan"
  rc_is 0
  eq "apply" "gate: <apply> <acme/infra> <modules/net> <--apply> <a plan.tfplan>" "$OUT"
  S_GATE_EXIT=1 run developer app
  rc_is 1
  eq "developer" "gate: <developer> <app>" "$OUT"
  S_GATE_EXIT=2 run checkpoint app before-x
  rc_is 2
  eq "checkpoint" "gate: <checkpoint> <app> <before-x>" "$OUT"
  S_GATE_EXIT=3 run bring app --from "$R/tmp"
  rc_is 3
  eq "bring" "gate: <bring> <app> <--from> <$R/tmp>" "$OUT"
  S_GATE_EXIT=7 run bring-branch app feat/x
  rc_is 7
  eq "bring-branch" "gate: <bring-branch> <app> <feat/x>" "$OUT"
}

# S-386 (I-909, I-911, I-914): a fix opens only from the last version of the remote's main: no main there, or a remote that does
# not answer, creates nothing; opened, its clone holds the fix branch alone.
test_s_386() {
  fixture
  local remote="$BASE/remote.$CURRENT.git" app="$R/projects/app" main
  main="$(remote_sha main)"
  git -C "$remote" update-ref -d refs/heads/main
  run open "$W" app --branch fix-main/sample
  rc_is 1
  has "app has no main on its remote: a fix-main/ branch starts from the last version of main; nothing was created"
  git -C "$remote" update-ref refs/heads/main "$main"
  s_remote off "$app"
  run open "$W" app --branch fix-main/sample
  rc_is 1
  has "could not read the remote of app: a fix-main/ branch starts from the last version of main of the remote; nothing was created"
  s_remote on "$app"
  [ ! -e "$R/.work/clones/$W" ]; check "nothing created" $?
  eq "no branch on the remote" none "$(remote_sha fix-main/sample)"
  git -C "$app" branch local-only
  run open "$W" app --branch fix-main/sample
  rc_is 0
  has "pushed: fix-main/sample"
  eq "only the fix branch is local" fix-main/sample "$(git -C "$(clone)" for-each-ref --format='%(refname:short)' refs/heads)"
}

# S-415 (AC-5 of the request, no row of the plan): two repositories of the same name in one work, each path named after
# the repository's place under projects/.
test_s_415() {
  fixture
  local_repo acme/billing-api
  local_repo globex/billing-api
  run open "$W" acme/billing-api globex/billing-api
  rc_is 0
  has "path: .work/clones/$W/acme--billing-api"
  has "path: .work/clones/$W/globex--billing-api"
  eq "the source of the first" "$R/projects/acme/billing-api" "$(git -C "$(clone acme--billing-api)" config aiwp.source)"
  eq "the source of the second" "$R/projects/globex/billing-api" "$(git -C "$(clone globex--billing-api)" config aiwp.source)"
}

# S-291 (I-049, I-238, I-278, I-1401): a <work> off the pattern: open and close are usage errors, run does not find it,
# status shows nothing; nothing is created.
test_s_291() {
  fixture
  run open Foo_bar app --branch feat/sample-change
  rc_is 2
  has "error: <work> must be <yyyy-mm-dd>-<kebab-slug>: Foo_bar"
  run run Foo_bar/app -- pwd
  rc_is 1
  has "error: not found: Foo_bar/app"
  run status Foo_bar
  rc_is 0
  has "no clone under .work/clones/Foo_bar"
  run close Foo_bar
  rc_is 2
  has "usage: close <work> [--discard [--start-over]]"
  [ ! -e "$R/.work/clones/Foo_bar" ]; check "nothing created" $?
  eq "nothing pushed" none "$(remote_sha feat/sample-change)"
}

# S-307 (I-299 to I-302): a start over that cannot tell what it would delete on the remote deletes nothing: no sha
# pushed, the remote not readable, a branch with the name of a base, no record of a branch.
test_s_307() {
  fixture
  run open "$W" app
  rc_is 0
  local c config head name
  c="$(clone)"
  config="$(cat "$c/.git/config")"
  head="$(git -C "$c" rev-parse HEAD)"
  git -C "$c" config --unset aiwp.pushed
  run close "$W" --discard --start-over
  rc_is 1
  has "refused: app: feat/sample-change could not be deleted on the remote"
  has "refused: a remote work branch of .work/clones/$W stays (above); the folder is kept"
  printf '%s\n' "$config" >"$c/.git/config"
  s_remote off "$c"
  run close "$W" --discard --start-over
  rc_is 1
  has "refused: app: the remote cannot be read; feat/sample-change stays"
  s_remote on "$c"
  # The record names another branch, in the old key and in the section of that branch, and nothing else.
  for name in main feat/developer; do
    git -C "$c" rev-parse -q --verify "refs/heads/$name" >/dev/null || git -C "$c" branch -q "$name"
    git -C "$c" config --remove-section aiwp 2>/dev/null
    git -C "$c" config --remove-section branch.feat/sample-change 2>/dev/null
    git -C "$c" config aiwp.branch "$name"
    git -C "$c" config "branch.$name.base" developer
    run close "$W" --discard --start-over
    rc_is 1
    has "refused: app: $name is a base and is never deleted"
    printf '%s\n' "$config" >"$c/.git/config"
  done
  git -C "$c" config --remove-section aiwp 2>/dev/null
  git -C "$c" config --remove-section branch.feat/sample-change 2>/dev/null
  run close "$W" --discard --start-over
  rc_is 1
  has "refused: app is not a clone made by open"
  printf '%s\n' "$config" >"$c/.git/config"
  [ -d "$c/.git" ]; check "the clone stays" $?
  eq "the remote branch stays" "$head" "$(remote_sha feat/sample-change)"
}

# S-319 (I-113): a folder of projects/ that is not the root of a repository, inside another one or in none.
test_s_319() {
  fixture
  mkdir -p "$R/projects/app/api" "$R/projects/notes"
  run open "$W" app/api
  rc_is 1
  has "error: not the root of a git repo: app/api"
  run open "$W" notes
  rc_is 1
  has "error: not the root of a git repo: notes"
  [ ! -e "$R/.work/clones/$W" ]; check "nothing created" $?
  eq "nothing pushed" none "$(remote_sha feat/sample-change)"
}
