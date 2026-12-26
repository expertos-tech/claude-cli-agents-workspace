# shellcheck shell=bash
# The new parity scenarios of aiwp-cmds, maintenance side: open, run, status and close. A fragment: the parity runner
# sources it after the head of the maintenance's suite (tests/test-caw-work.sh: fixture, run, has, rc_is, eq, check, B,
# W, C) and calls each function. Each one writes the command lines of today and asserts what the command does today.
# maintenance-push.sh, maintenance-requests.sh and maintenance-publish.sh use the s_ helpers written here.
# SC2016, SC2319, SC2329: as in the suite (text for another shell in single quotes; check takes the status of the test
# right before it; the runner calls each function by name). SC2154, SC2034: the variables are the suite's.
# shellcheck disable=SC2016,SC2319,SC2329,SC2154,SC2034

# Prints a folder with links to the tools the command and git need, but the ones named: a PATH without them.
s_path_without() { # tool...
  local dir="$BASE/path.$CURRENT.$1" tool at
  if [ ! -d "$dir" ]; then
    mkdir -p "$dir"
    for tool in bash sh env git python3 docker timeout awk sed grep tr head tail sort uniq cat cut paste wc mkdir rm \
      rmdir mv cp ln ls mktemp dirname basename date find chmod touch sleep uname id ps xargs tee cmp comm diff expr od \
      tar readlink stat; do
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
    git -C "$2" remote set-url origin "$REMOTE"
  fi
}

# Prints the clone of a work.
s_clone_of() { # work
  printf '%s\n' "$R/.work/clones/$1/claude-cli-agents-workspace"
}

# Checks that .work/clones holds no work.
s_no_work() {
  [ -z "$(ls -A "$R/.work/clones" 2>/dev/null)" ]
  check "nothing created" $?
}

# S-285 (I-006, I-007, I-028, I-037, I-039): the usage: its opening, the moves of the index, the internal list, the exit
# table, Environment and Examples.
test_s_285() {
  fixture
  run --help
  rc_is 0
  has "Usage: bash tests/caw-work.sh <command> [args] [--help]"
  has "The maintenance works in .work/clones/<work>/claude-cli-agents-workspace/: a local clone of this repository"
  has "The moves of the index of maintainers/ (index-moves-in-branch BR-4): every one is a commit of a work branch"
  has "Internal: _autopush <clone> [<post-rewrite kind>], _prepush <clone> <remote> (the ref lines on stdin), _precommit"
  has "Environment: AIWP_WORKSPACE (publish: the installed workspace"
  has "Exit codes: 0 ok; 1 refused or failed; 2 usage error."
  hasnt "3 blocked"
  has "Examples:"
  has "bash tests/caw-work.sh index next"
}

# S-286 (I-001, I-040, I-100): a refusal is "error: <msg>" on stderr with its exit; without tests/lib/terms.sh or flow.sh
# every command refuses, --help too.
test_s_286() {
  fixture
  local none="2026-11-17-none" lib
  run close "$none"
  rc_is 1
  eq "the message alone" "error: not found: .work/clones/$none" "$OUT"
  OUT="$(cd "$R" && bash "$R/tests/caw-work.sh" close "$none" 2>/dev/null)"
  eq "nothing on stdout" "" "$OUT"
  for lib in terms.sh flow.sh; do
    mv "$R/tests/lib/$lib" "$BASE/$lib.$CURRENT"
    run --help
    rc_is 1
    eq "--help without $lib" "error: tests/lib/$lib not found" "$OUT"
    run close "$none"
    rc_is 1
    eq "close without $lib" "error: tests/lib/$lib not found" "$OUT"
    mv "$BASE/$lib.$CURRENT" "$R/tests/lib/$lib"
  done
}

# S-287 (I-042, I-239, I-277): open, status and close print the usage with --help, exit 0, doing nothing.
test_s_287() {
  fixture
  local command
  for command in open status close; do
    run "$command" --help
    rc_is 0
    has "Usage: bash tests/caw-work.sh <command> [args] [--help]"
  done
  s_no_work
}

# S-288 (I-046, I-048, I-056, I-058, I-059, I-061): .work/clones is a link: open, status and close work through it, run
# does not find the clone, whose physical path is not under it.
test_s_288() {
  fixture
  local works="$BASE/works.$CURRENT" real
  real="$works/$W/claude-cli-agents-workspace"
  mkdir -p "$R/.work" "$works"
  ln -s "$works" "$R/.work/clones"
  run open "$B"
  rc_is 0
  has "path: .work/clones/$W/claude-cli-agents-workspace"
  [ -d "$real/.git" ]; check "the clone is in the folder the link names" $?
  eq "pushed" "$(git -C "$real" rev-parse HEAD)" "$(remote_sha "heads/$B")"
  run run "$W" -- git status --short
  rc_is 1
  has "error: not found: .work/clones/$W/claude-cli-agents-workspace"
  run status "$W"
  rc_is 0
  has ".work/clones/$W/claude-cli-agents-workspace  branch=$B"
  run close "$W"
  rc_is 0
  has "closed: .work/clones/$W"
  [ ! -e "$works/$W" ]; check "the work is gone" $?
  [ -L "$R/.work/clones" ]; check "the link stays" $?
}

# S-294 (I-081, I-084, I-085, I-086, I-087): one branch only, a second positional or the branch again is a usage error, so
# are an unknown option and --request with no value; of a repeated --request the last one wins.
test_s_294() {
  requests_fixture
  local usage="usage: open <type>/<slug> [--request <name> [--start-anyway] [--new <draft>]] [--resume]"
  run open "$B" feat/other-change
  rc_is 2
  has "$usage"
  run open "$B" "$B"
  rc_is 2
  has "$usage"
  run open "$B" --nope
  rc_is 2
  has "$usage"
  run open "$B" --request
  rc_is 2
  has "error: --request needs a request name"
  s_no_work
  run open "$B" --request nope --request sample
  rc_is 0
  has "request: maintainers/requests/doing/sample.md (in progress in .work/clones/$W)"
}

# S-296 (I-093, I-125, I-126): what stops an open while it clones, each one leaving nothing in .work/clones/ and nothing on
# the remote: a flow with no base, a fix whose remote cannot be read, a git clone that fails. The maintenance has one
# repository, of one kind.
test_s_296() {
  fixture
  local engine="$R/workspace/scripts/git-flow.py"
  mv "$engine" "$R/workspace/scripts/git-flow-real.py"
  cat >"$engine" <<'PY'
import os, subprocess, sys
if sys.argv[1:2] == ['start']:
    sys.exit('refused: no base, by the test')
real = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'git-flow-real.py')
sys.exit(subprocess.call([sys.executable, '-I', real, *sys.argv[1:]]))
PY
  run open "$B"
  rc_is 1
  has "error: refused: no base, by the test; nothing was created"
  mv "$R/workspace/scripts/git-flow-real.py" "$engine"
  s_no_work
  s_remote off "$R"
  run open fix-main/sample
  rc_is 1
  has "error: could not fetch origin ($BASE/gone.$CURRENT.git); nothing was created"
  s_remote on "$R"
  s_no_work
  s_git_shim
  S_GIT_FAIL=clone PATH="$S_SHIM:$PATH" run open "$B"
  rc_is 1
  has "fatal: refused by the test"
  has "error: could not clone this repository; nothing was created"
  s_no_work
  eq "nothing on the remote" "none none" "$(remote_sha "heads/$B") $(remote_sha heads/fix-main/sample)"
}

# S-298 (I-129, I-131, I-133, I-137, I-142): open and its remote: a fetch that fails stops an ordinary branch and a fix, so do a
# remote with no developer and an unreadable ls-remote; a normal open sets the upstream and drops the copied tracking
# refs and tags.
test_s_298() {
  fixture
  local b dev
  s_git_shim
  for b in "$B" fix-main/sample; do
    S_GIT_FAIL=fetch PATH="$S_SHIM:$PATH" run open "$b"
    rc_is 1
    has "error: could not fetch origin ($REMOTE); nothing was created"
  done
  dev="$(remote_sha developer)"
  git -C "$REMOTE" update-ref -d refs/heads/developer
  run open "$B"
  rc_is 1
  has "error: origin has no developer; nothing was created"
  git -C "$REMOTE" update-ref refs/heads/developer "$dev"
  S_GIT_FAIL=ls-remote PATH="$S_SHIM:$PATH" run open "$B"
  rc_is 1
  has "error: could not read origin; nothing was created"
  s_no_work
  git -C "$R" branch local-only
  git -C "$R" tag t-local
  run open "$B"
  rc_is 0
  has "pushed: $B"
  eq "the upstream" "origin/$B" "$(git -C "$C" rev-parse --abbrev-ref '@{upstream}')"
  eq "the copied refs of the root are gone" "" "$(git -C "$C" for-each-ref refs/remotes/origin/local-only)"
  eq "the copied tags too" "" "$(git -C "$C" tag)"
  eq "developer is the remote's" "$dev" "$(git -C "$C" rev-parse refs/remotes/origin/developer)"
}

# S-299 (I-164, I-168): the language of the root is not copied into a clone whose .claude is a file, nor when the copy
# fails: one attention line each, and open goes on.
test_s_299() {
  fixture
  printf 'a file\n' >"$R/.claude"
  git -C "$R" add .claude
  git -C "$R" commit -q -m "a file named .claude"
  git -C "$R" push -q origin developer
  rm -f "$R/.claude"
  mkdir -p "$R/.claude"
  printf '{"language": "portuguese"}\n' >"$R/.claude/settings.local.json"
  run open "$B"
  rc_is 0
  has "attention: the preferred language was not copied: .claude of the clone is not a folder"
  has "pushed: $B"
  [ -f "$C/.claude" ]; check "the file of the clone stays" $?
  local stub="$BASE/python.$CURRENT"
  mkdir -p "$stub"
  printf '#!/usr/bin/env bash\ncase "$*" in "-I - "*/.claude/settings.local.json" "*) exit 1 ;; esac\nexec %q "$@"\n' \
    "$(type -P python3)" >"$stub/python3"
  chmod +x "$stub/python3"
  PATH="$stub:$PATH" run open feat/second-change
  rc_is 0
  has "attention: the preferred language was not copied into the clone"
  has "pushed: feat/second-change"
}

# S-302 (I-211, I-212, I-215, I-1403): run with no arguments or a crooked --level runs nothing, exit 2; a repeated --level is
# passed on and the last one is recorded.
test_s_302() {
  fixture
  cp "$HERE/../workspace/scripts/run-record.py" "$R/workspace/scripts/"
  run open "$B"
  rc_is 0
  local id usage="usage: run <work>[/<clone>] [--level 1|2|3|4|production] [--class <class>] -- <command>..."
  run run
  rc_is 2
  has "$usage"
  run run "$W" --level
  rc_is 2
  has "$usage"
  run run "$W" --level -- touch marker
  rc_is 2
  has "$usage"
  [ ! -e "$C/marker" ]; check "nothing ran" $?
  run run "$W" --level 1 --level 2 -- touch marker
  rc_is 0
  [ -e "$C/marker" ]; check "the command ran" $?
  id="$(head -n 1 "$C/.work-branch-hash" 2>/dev/null)"
  eq "one step recorded, with the last level" "2 pass" "$(python3 -I -c 'import json, sys
for step in json.load(open(sys.argv[1], encoding="utf-8"))["steps"]:
    print(step.get("level", "-"), step["result"])
' "$R/.work/logs/$id/request-steps.json" 2>&1)"
}

# S-303 (I-067, I-241, I-242): status fetches each clone and says when it could not, takes a clone whose .git is a file, names
# a repository with no record, and counts the commits off the remote.
test_s_303() {
  fixture
  run open "$B"
  rc_is 0
  local work="$R/.work/clones/$W"
  mkdir -p "$work/linked"
  printf 'gitdir: %s/.git\n' "$C" >"$work/linked/.git"
  git init -q -b main "$work/unknown"
  s_remote off "$C"
  commit_in a.txt one
  has "caw-work: NOT pushed"
  run status "$W"
  rc_is 0
  has ".work/clones/$W/claude-cli-agents-workspace  branch=$B ahead=1 not-pushed=1 uncommitted=0 in-developer=no  (origin not fetched: as of the last fetch)"
  has ".work/clones/$W/linked  branch=$B ahead=1 not-pushed=1"
  has ".work/clones/$W/unknown  not a clone made by open"
}

# S-304 (I-066): with no timeout(1) the remote calls run as they are: open, push, status and close work.
test_s_304() {
  fixture
  local bare
  bare="$(s_path_without timeout)"
  PATH="$bare" run open "$B"
  rc_is 0
  has "pushed: $B"
  PATH="$bare" run push "$W"
  rc_is 0
  has "caw-work: pushed $B"
  PATH="$bare" run status "$W"
  rc_is 0
  has "branch=$B ahead=0 not-pushed=0 uncommitted=0 in-developer=yes"
  hasnt "origin not fetched"
  PATH="$bare" run close "$W"
  rc_is 0
  has "closed: .work/clones/$W"
  eq "the remote branch is deleted" none "$(remote_sha "heads/$B")"
}

# S-386 (I-909, I-911, I-914): a fix opens only from the last version of the remote's main: no main there, or a remote that does
# not answer, creates nothing; opened, its clone holds the fix branch alone.
test_s_386() {
  flow_fixture
  local fix="fix-main/sample" main c
  c="$(s_clone_of "$TODAY-sample")"
  main="$(remote_sha main)"
  git -C "$REMOTE" update-ref -d refs/heads/main
  run open "$fix"
  rc_is 1
  has "error: refused: the repository has no main, the base of fix-main/sample"
  has "; nothing was created"
  git -C "$REMOTE" update-ref refs/heads/main "$main"
  s_remote off "$R"
  run open "$fix"
  rc_is 1
  has "error: could not fetch origin ($BASE/gone.$CURRENT.git); nothing was created"
  s_remote on "$R"
  s_no_work
  eq "no branch on the remote" none "$(remote_sha "heads/$fix")"
  git -C "$R" branch local-only
  run open "$fix"
  rc_is 0
  has "pushed: $fix"
  eq "only the fix branch is local" "$fix" "$(git -C "$c" for-each-ref --format='%(refname:short)' refs/heads)"
}

# S-291 (I-049, I-238, I-278, I-1401): a <work> off the pattern is a usage error of open, run, status and close, nothing
# created; with workspace/scripts/guard-bash.py not there, which gives the pattern, every <work> is one.
test_s_291() {
  fixture
  local guard="$R/workspace/scripts/guard-bash.py" words head
  run open feat/Foo_bar
  rc_is 2
  has "feat/Foo_bar"
  run run Foo_bar -- pwd
  rc_is 2
  has "error: <work> must be <yyyy-mm-dd>-<kebab-slug>: Foo_bar"
  run status Foo_bar
  rc_is 2
  has "usage: status [<work>]"
  run close Foo_bar
  rc_is 2
  has "usage: close <work> [--discard [--start-over]]"
  s_no_work
  run open "$B"
  rc_is 0
  commit_in a.txt one
  rc_is 0
  head="$(git -C "$C" rev-parse HEAD)"
  run run "$W" -- git status --short
  rc_is 0
  mv "$guard" "$BASE/guard.$CURRENT"
  run run "$W" -- git status --short
  rc_is 2
  has "error: workspace/scripts/guard-bash.py cannot be loaded (FileNotFoundError)"
  for words in status close; do
    run "$words" "$W"
    rc_is 2
    has "error: workspace/scripts/guard-bash.py cannot be loaded (FileNotFoundError)"
    has "usage: $words"
  done
  mv "$BASE/guard.$CURRENT" "$guard"
  eq "the clone as it was" "$head" "$(git -C "$C" rev-parse HEAD)"
}

# S-307 (I-299 to I-302): a start over that cannot tell what it would delete on the remote deletes nothing: no sha
# pushed, the remote not readable, a branch with the name of a base, no record of a branch.
test_s_307() {
  fixture
  run open "$B"
  rc_is 0
  local config head name said
  config="$(cat "$C/.git/config")"
  head="$(git -C "$C" rev-parse HEAD)"
  git -C "$C" config --unset caw.pushed
  run close "$W" --discard --start-over
  rc_is 1
  has "records no sha it pushed (caw.pushed): $B stays on origin"
  has "refused: a remote work branch of .work/clones/$W stays (above); nothing else was deleted"
  printf '%s\n' "$config" >"$C/.git/config"
  s_remote off "$C"
  run close "$W" --discard --start-over
  rc_is 1
  has "refused: origin cannot be read: $B stays"
  s_remote on "$C"
  # The record names another branch, in the old key and in the section of that branch, and nothing else.
  for name in main feat/developer; do
    said="reads as a base"
    [ "$name" != main ] || said="is not a work branch"
    git -C "$C" rev-parse -q --verify "refs/heads/$name" >/dev/null || git -C "$C" branch -q "$name"
    git -C "$C" config --remove-section caw 2>/dev/null
    git -C "$C" config --remove-section "branch.$B" 2>/dev/null
    git -C "$C" config caw.branch "$name"
    git -C "$C" config "branch.$name.base" developer
    run close "$W" --discard --start-over
    rc_is 1
    has "refused: $name $said: never deleted"
    printf '%s\n' "$config" >"$C/.git/config"
  done
  git -C "$C" config --remove-section caw 2>/dev/null
  git -C "$C" config --remove-section "branch.$B" 2>/dev/null
  run close "$W" --discard --start-over
  rc_is 1
  has "refused: .work/clones/$W/claude-cli-agents-workspace is not a clone made by open"
  printf '%s\n' "$config" >"$C/.git/config"
  [ -d "$C/.git" ]; check "the clone stays" $?
  eq "the remote branch stays" "$head" "$(remote_sha "heads/$B")"
}
