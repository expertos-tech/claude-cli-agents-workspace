#!/usr/bin/env bash
# The flow lab (maintenance-speed part 1, BR-8, BR-9): one temporary git repository per work, where a request that
# changes git, the flow or its rules proves it by hand. A root on developer, a local bare remote with developer, qa and
# main, and a work clone, running the flow scripts of the branch under change; return points kept by git's own
# commands. It writes only under .work/clones/<work>/agent-flow-lab/ of the main root, which close of
# scripts/caw-work.sh removes with the work. It never pushes anywhere but the lab's own bare remote, and never touches
# this repository's refs.
# The point names are kebab-case; the stubs' text is meant for the lab, not this script: SC2016 does not apply.
# shellcheck disable=SC2016
set -uo pipefail

usage() {
  cat <<'USAGE'
Usage: bash scripts/flow-lab.sh <command> <work> [args] [--help]

The flow lab of a work: .work/clones/<work>/agent-flow-lab/ of the main root (the root whose .work/clones/<work> holds
the calling clone; run inside a work clone, <work> must be that clone's own work), one folder holding:
  root/         the lab's root repository on developer, origin the bare remote below; its first commit is the working
                tree of the branch under change (the tree of the repository this script is in: tracked and
                untracked files, git-ignored ones aside), so the lab runs the flow scripts being changed.
                scripts/check.sh, every scripts/tests/test-*.sh and test-*.py and every tests/test-*.sh
                (tests/test-install.sh among them) there are stubs that record their call in proof.log and pass
                (they fail while proof.fail exists): a plan of the proof stays cheap. The Unreleased of
                CHANGELOG.md and workspace/CHANGELOG.md is emptied there and their sections above [0.1.0] left
                out, so the versions a promotion in the lab writes come from the lab's own groups alone.
  remote.git/   the local bare remote: developer, qa and main at that first commit, the product's v0.1.0 on it (the
                maintenance has no vm tag yet: its first is vm0.2.0, as in this repository).
  root/.work/clones/<day>-lab-change/root
                the work clone, opened by the lab root's own scripts/caw-work.sh open feat/lab-change (the unified
                command with the maintenance profile and the lab root's components), its hooks set; named, as the
                command names the clone of a root, after the root's folder.
  home/, proof.log, lab.log, bin/ (a docker stub, only when Docker is not reachable at open).
  ws/, ws-remotes/, install-home/
                an installed workspace a proof made in the lab, the bare remotes of its repositories and the HOME of
                its install, when there: mark and back keep and restore them too (below).
Every command runs in a sandbox: HOME is home/, no global or system git config, the git facades of a session left out
of PATH (the lab root's own scripts/facade first for what the session would run), CLAUDECODE=1 with the session
flow-lab, AIWP_GH=false, AIWP_COMPONENTS the lab root's components/scripts and FLOW_SCRIPTS its workspace/scripts
(exported by this script, never on a command line).

Commands:
  open <work>
        Opens the lab (above), then marks the point "opened". Refused when the lab exists: close removes it.
  mark <work> <point>
        A return point, by git's own commands, all kept in the lab root's repository under refs/flow-lab/<point>/:
        every ref of the root (root/...), of the remote (remote/...: fetched) and of each clone under the root's
        .work/clones/ (c<n>/...: fetched, with its HEAD, so a clone deleted later comes back), and one commit,
        refs/flow-lab/<point>/state, whose tree holds the manifest (the HEAD of each repository, the clones and the
        work folders), the git config of each repository (the record branch.<name>.* among them), the hooks and
        info/ of each clone, and the git-ignored state the flow reads: .history/ (the owner's orders, the check
        ledger of a proof) of the root and of each clone, the root's .work/merges/ (the flow's lock and log) and a
        clone's .work-branch-hash. When there, the installed workspace too: each repository of ws/ and each bare
        remote of ws-remotes/ (w<n>/...: fetched, with its HEAD; its config, hooks and info/), its work folders, and
        the git-ignored state its flow reads, ws/.history/ and every folder of ws/.work/ but clones/. No folder is
        copied. Marking a point again replaces it.
  back <work> <point>
        Restores the point: every ref of the three repositories (and of each clone) as marked, refs made after it
        deleted; HEAD, config, hooks and the state above as marked; each work tree reset (git reset --hard) and
        cleaned (git clean -ffdx; the root keeps .work/); a clone or work folder made after the mark removed, a
        clone deleted since recreated (git init, then fetched from the root). The installed workspace likewise: its
        repositories, remotes and work folders made after the point removed, the others restored and reset, its
        state as marked; a point marked before the workspace existed removes ws/, ws-remotes/ and install-home/.
        Then it checks the refs against the point and that every work tree is clean, and lays the code over (below).
        Prints one line per repository.
  status <work>
        The points marked, then one line per repository: the root, the remote, the work clone, and any other clone
        with the branch of its record (bash scripts/caw-work.sh --dry-run record <work>; a release path: release).
  flow <work> -- <args of scripts/caw-work.sh>
        Runs the lab root's scripts/caw-work.sh with those arguments, from the lab root, in the sandbox, as the session
        would (for a step by hand: publishing again after back).
  order <work> promote|bugfix qa|main | bugfix --merge [<fix work>]
        Records the owner's order in the lab root, as scripts/caw-order.py would for /caw-promote or /caw-bugfix
        (--merge: the order that versions, publishes, takes down and closes a fix).
  close <work>
        Removes the lab (read-only files included). Nothing to remove: says so.

The code laid over: at the end of back, each script of scripts/, tests/, workspace/scripts/ and components/scripts/
(*.sh, *.py, *.json, the facades, the stubs aside) of the branch under change that differs from the lab root's copy is
copied over it, marked skip-worktree (git update-index) or, when new, excluded in the root's .git/info/exclude: the lab
runs the fixed code with nothing left uncommitted at its root. Prints "code: N file(s) ..." when there is any.

Exit codes: 0 ok; 1 a failed step, a refusal of this script (flow: the exit code of scripts/caw-work.sh); 2 usage error.

Examples:
  bash scripts/flow-lab.sh open 2026-12-06-request-speed
  bash scripts/flow-lab.sh mark 2026-12-06-request-speed before-publish
  bash scripts/flow-lab.sh order 2026-12-06-request-speed promote qa
  bash scripts/flow-lab.sh flow 2026-12-06-request-speed -- promote qa 2026-12-07-promote-qa <sha>
  bash scripts/flow-lab.sh back 2026-12-06-request-speed before-publish
  bash scripts/flow-lab.sh status 2026-12-06-request-speed
  bash scripts/flow-lab.sh close 2026-12-06-request-speed
USAGE
}

die() {
  local code="$1"
  shift
  echo "error: $*" >&2
  exit "$code"
}

POINT_RE='^[a-z0-9][a-z0-9-]{0,62}$'
LAB_BRANCH=feat/lab-change

# The tree of the branch under change: the repository this script is in.
SELF="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
# The main root: the root whose .work/clones/<work>/ holds SELF as a work clone (the one rule of
# scripts/lib/caw_common.py: the shape scripts/caw-work.sh open makes), else SELF itself.
MAIN="$(python3 -I -B "$SELF/scripts/lib/caw_common.py" main-root "$SELF")" ||
  die 1 "the main root cannot be told (scripts/lib/caw_common.py, above)"
OWN_WORK=""
[ "$MAIN" = "$SELF" ] || OWN_WORK="$(basename "$(dirname "$SELF")")"

# The git facades of a session leave PATH (the root's scripts/facade, the stub tests/facade, which only refuses, in a
# session started before the move, the product's scripts/facade): the lab puts its own root's facade first where the
# session would have it.
kept=""
IFS=: read -r -a path_entries <<<"${PATH:-}"
for entry in ${path_entries[@]+"${path_entries[@]}"}; do
  case "${entry%/}" in */tests/facade | */scripts/facade) continue ;; esac
  kept="$kept:$entry"
done
PATH="${kept#:}"
export PATH
unset kept path_entries entry
REAL_HOME="${HOME:-}"

LAB=""
LR=""
RM=""
# An installed workspace in the lab, when a proof made one, and the bare remotes of its repositories.
WS=""
WR=""
OUT=""
RC=0
LASTCMD=""

# The sandbox of every command of the lab (see usage).
lab_env() {
  export HOME="$LAB/home"
  export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1 GIT_TERMINAL_PROMPT=0
  export GIT_AUTHOR_NAME=flow-lab GIT_AUTHOR_EMAIL=flow-lab@example.com
  export GIT_COMMITTER_NAME=flow-lab GIT_COMMITTER_EMAIL=flow-lab@example.com
  unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_OBJECT_DIRECTORY GIT_ALTERNATE_OBJECT_DIRECTORIES GIT_CEILING_DIRECTORIES
  unset CLAUDE_ENV_FILE GIT_SSH_COMMAND
  export CLAUDECODE=1 CLAUDE_CODE_SESSION_ID=flow-lab
  export AIWP_WORKSPACE="$LAB/home/no-workspace" AIWP_GH=false
  # The lab root's own components and flow scripts: the unified command and the product's flow libraries read them.
  export AIWP_COMPONENTS="$LR/components/scripts" FLOW_SCRIPTS="$LR/workspace/scripts"
  export DOCKER_CONFIG="${DOCKER_CONFIG:-$REAL_HOME/.docker}"
  if [ -x "$LAB/bin/docker" ]; then
    case ":$PATH:" in *":$LAB/bin:"*) ;; *) PATH="$LAB/bin:$PATH" ;; esac
    export PATH
  fi
}

# Validates <work> and sets LAB, LR, RM.
resolve() {
  local work="$1"
  # The product's work-name pattern (workspace/scripts/guard-bash.py WORK_NAME, through scripts/lib/caw_common.py).
  python3 -I -B "$SELF/scripts/lib/caw_common.py" work-name "$work" ||
    die 2 "<work> must be <yyyy-mm-dd>-<kebab-slug>: $work"
  if [ -n "$OWN_WORK" ] && [ "$work" != "$OWN_WORK" ]; then
    die 2 "this clone is of the work $OWN_WORK: its lab is bash scripts/flow-lab.sh <command> $OWN_WORK"
  fi
  [ -d "$MAIN/.work/clones/$work" ] ||
    die 1 "no work .work/clones/$work at $MAIN: open the work first (bash scripts/caw-work.sh open)"
  LAB="$MAIN/.work/clones/$work/agent-flow-lab"
  LR="$LAB/root"
  RM="$LAB/remote.git"
  WS="$LAB/ws"
  WR="$LAB/ws-remotes"
}

need_lab() {
  [ -d "$LR/.git" ] && [ -d "$RM" ] || die 1 "no lab at ${LAB#"$MAIN"/}: bash scripts/flow-lab.sh open <work>"
  lab_env
}

log() { [ -z "$LAB" ] || [ ! -d "$LAB" ] || printf '%s\n' "$*" >>"$LAB/lab.log"; }

# --- Running commands as the session would --------------------------------------------------------------------------

# The lab root's scripts/caw-work.sh, from the lab root, its facade first on PATH. Output in OUT, exit code in RC.
cw() {
  LASTCMD="bash scripts/caw-work.sh $*"
  OUT="$(cd "$LR" && PATH="$LR/scripts/facade:$PATH" bash "$LR/scripts/caw-work.sh" "$@" 2>&1)"
  RC=$?
  log "\$ $LASTCMD  [exit $RC]" "$OUT"
}


# The owner's order of the session flow-lab: <kind> <target>, recorded by the lab root's own UserPromptSubmit hook
# (scripts/caw-order.py, through the product's session-title.py: under a lock, never through a link) from the prompt
# /caw-<kind> <target>, as the owner's typing would; a record that did not grow fails.
write_order() {
  local file before after
  file="$(python3 -I -B "$LR/scripts/lib/caw_common.py" merge-orders "$LR")/$1/flow-lab"
  before="$({ wc -l <"$file"; } 2>/dev/null || echo 0)"
  LASTCMD="scripts/caw-order.py < /caw-$1 $2"
  OUT="$(printf '{"session_id": "flow-lab", "hook_event_name": "UserPromptSubmit", "prompt": "/caw-%s %s"}' "$1" "$2" |
    (cd "$LR" && python3 -I -B "$LR/scripts/caw-order.py") 2>&1)"
  RC=$?
  after="$({ wc -l <"$file"; } 2>/dev/null || echo 0)"
  [ "$RC" -eq 0 ] && [ "$after" -gt "$before" ] || fail "the order /caw-$1 $2 was not recorded in ${file#"$LAB"/}"
}

remote_sha() { git -C "$RM" rev-parse -q --verify "$1^{commit}" 2>/dev/null || echo none; }
# The record of a work of the lab (key=value lines, branch first), read through the lab root's command with nothing
# written: bash scripts/caw-work.sh --dry-run record <work> [<key>...].
lab_record() { # work [key...]
  (cd "$LR" && bash "$LR/scripts/caw-work.sh" --dry-run record "$@" 2>/dev/null)
}

# --- Checks -----------------------------------------------------------------------------------------------------------

# A failed step of a command: what failed, the last command run, its exit code and output; exit 1.
fail() {
  local indented
  indented="$(printf '%s\n' "$OUT" | sed 's/^/    /')"
  {
    echo "FAIL: $1"
    echo "  command: $LASTCMD (exit $RC)"
    echo "  output:"
    printf '%s\n' "$indented"
  } >&2
  log "FAIL: $1"
  exit 1
}

# --- Points ---------------------------------------------------------------------------------------------------------

# The clones under the lab root, one path per line (relative to the root).
lab_clones() {
  local c
  for c in "$LR"/.work/clones/*/*; do
    [ -d "$c/.git" ] || continue
    printf '%s\n' "${c#"$LR"/}"
  done
}
head_of() { git -C "$1" symbolic-ref -q HEAD 2>/dev/null || echo detached; }

# Adds the files of a folder to an --index-info list under <prefix>, their blobs written in the root.
add_dir() { # src prefix out
  local src="$1" prefix="$2" out="$3" list
  [ -d "$src" ] || return 0
  list="$(mktemp)"
  (cd "$src" && find . -type f) | sed 's#^\./##' | LC_ALL=C sort >"$list"
  if [ -s "$list" ]; then
    awk -v p="$src/" '{ print p $0 }' "$list" | git -C "$LR" hash-object -w --no-filters --stdin-paths >"$list.sha" ||
      { rm -f "$list" "$list.sha"; return 1; }
    paste "$list" "$list.sha" | while IFS=$'\t' read -r rel sha; do
      if [ -x "$src/$rel" ]; then printf '100755 %s\t%s/%s\n' "$sha" "$prefix" "$rel"; else printf '100644 %s\t%s/%s\n' "$sha" "$prefix" "$rel"; fi
    done >>"$out"
  fi
  rm -f "$list" "$list.sha"
}
add_file() { # file path out
  local sha
  [ -f "$1" ] || return 0
  sha="$(git -C "$LR" hash-object -w --no-filters "$1")" || return 1
  printf '100644 %s\t%s\n' "$sha" "$2" >>"$3"
}

# Prints "update <dst><name> <sha>" lines for every ref of a repository but refs/flow-lab/.
ref_updates() { # repo dst-prefix
  git -C "$1" for-each-ref --format='%(objectname) %(refname)' refs/ |
    awk -v p="$2" '$2 !~ /^refs\/flow-lab\// { sub(/^refs\//, "", $2); print "update " p $2 " " $1 }'
}

# The repositories of an installed workspace in the lab, when there, one path per line relative to the lab: each
# repository under ws/ (a .git folder: the repositories of projects/, custom/ and its POCs and tools, the product's
# clones of ws/.work/clones/; a worktree, whose .git is a file, aside), then each bare remote of ws-remotes/.
ws_repos() {
  local d
  [ -d "$WS" ] || return 0
  find "$WS" \( -path "$WS/.work/release-tests" -o -path "$WS/.work/undone-repos" -o -path "$WS/.work/custom-main" \) -prune -o \
    -type d -name .git -prune -print 2>/dev/null | sed -e 's#/\.git$##' -e "s#^$LAB/##" | LC_ALL=C sort
  for d in "$WR"/*.git; do
    [ -d "$d" ] || continue
    printf '%s\n' "${d#"$LAB"/}"
  done
}

# The installed workspace in a point (BR-7), kept like a clone: each repository of ws_repos (w<n>: its refs fetched
# into the lab root with its HEAD, a bare one with its HEAD in the manifest; its config, hooks and info/), each work
# folder of ws/.work/clones/, and the git-ignored state the product's flow reads: ws/.history/ (the orders) and every
# folder of ws/.work/ but clones/ (the locks and logs of .work/merges/, the records of a way down). Nothing when the
# workspace is not there.
mark_ws() { # P manifest lines
  local P="$1" manifest="$2" lines="$3" m=0 c d
  [ -d "$WS" ] || return 0
  printf 'ws\tpresent\n' >>"$manifest"
  while IFS= read -r c; do
    [ -n "$c" ] || continue
    m=$((m + 1))
    if [ -d "$LAB/$c/.git" ]; then
      git -C "$LR" fetch -q --no-tags --no-write-fetch-head "$LAB/$c" "+refs/*:$P/w$m/*" "+HEAD:$P/head/w$m" ||
        die 1 "could not keep the refs of $c"
      printf 'wrepo\t%s\t%s\t%s\n' "$m" "$c" "$(head_of "$LAB/$c")" >>"$manifest"
      { add_file "$LAB/$c/.git/config" "w$m/config" "$lines" && add_dir "$LAB/$c/.git/hooks" "w$m/hooks" "$lines" &&
        add_dir "$LAB/$c/.git/info" "w$m/info" "$lines"; } || die 1 "could not keep the state of $c"
    else
      git -C "$LR" fetch -q --no-tags --no-write-fetch-head "$LAB/$c" "+refs/*:$P/w$m/*" || die 1 "could not keep the refs of $c"
      printf 'wbare\t%s\t%s\t%s\n' "$m" "$c" "$(head_of "$LAB/$c")" >>"$manifest"
      { add_file "$LAB/$c/config" "w$m/config" "$lines" && add_dir "$LAB/$c/hooks" "w$m/hooks" "$lines"; } ||
        die 1 "could not keep the state of $c"
    fi
  done < <(ws_repos)
  for d in "$WS"/.work/clones/*/; do
    [ -d "$d" ] || continue
    d="${d%/}"
    printf 'wwork\t%s\n' "${d##*/}" >>"$manifest"
  done
  add_dir "$WS/.history" ws/history "$lines" || die 1 "could not keep the state of the workspace"
  for d in "$WS"/.work/*/; do
    [ -d "$d" ] || continue
    d="${d%/}"
    [ "${d##*/}" != clones ] || continue
    add_dir "$d" "ws/work/${d##*/}" "$lines" || die 1 "could not keep the state of the workspace"
  done
}

# Restores the installed workspace of a point (mark_ws): with none in it, the workspace, its remotes and the lab's
# install home leave; else the repositories and work folders made after it leave, each one kept is restored (made
# again when gone: git init, then fetched from the lab root), its work tree reset and cleaned (git clean -fdx: a
# repository inside it, which its parent ignores, stays), and the state of ws/.history/ and ws/.work/ comes back.
# Then the refs of each one and its clean work tree are checked; prints the number of repositories, or fails.
back_ws() { # point state manifest
  local p="$1" P="refs/flow-lab/$1" state="$2" manifest="$3" c n path head w name bad=0 count=0
  if ! printf '%s\n' "$manifest" | grep -qx "ws	present"; then
    remove_tree "$WS"
    remove_tree "$WR"
    remove_tree "$LAB/install-home"
    echo 0
    return 0
  fi
  while IFS= read -r c; do
    [ -n "$c" ] || continue
    printf '%s\n' "$manifest" | awk -F '\t' -v c="$c" '($1 == "wrepo" || $1 == "wbare") && $3 == c { found = 1 } END { exit !found }' ||
      remove_tree "$LAB/$c"
  done < <(ws_repos)
  for w in "$WS"/.work/clones/*/; do
    [ -d "$w" ] || continue
    w="${w%/}"
    printf '%s\n' "$manifest" | awk -F '\t' -v w="${w##*/}" '$1 == "wwork" && $2 == w { found = 1 } END { exit !found }' ||
      remove_tree "$w"
  done
  while IFS=$'\t' read -r name n path head; do
    count=$((count + 1))
    c="$LAB/$path"
    if [ "$name" = wbare ]; then
      [ -d "$c" ] || { mkdir -p "$c" && git init -q --bare "$c"; } || return 1
      git -C "$c" fetch -q --no-tags --no-write-fetch-head --prune "$LR" "+$P/w$n/*:refs/*" || return 1
      [ "$head" = detached ] || git -C "$c" symbolic-ref HEAD "$head" || return 1
      { restore_file "$state" "w$n/config" "$c/config" && restore_dir "$state" "w$n/hooks" "$c/hooks"; } || return 1
      continue
    fi
    if [ ! -d "$c/.git" ]; then
      remove_tree "$c"
      { mkdir -p "$c" && git init -q "$c"; } || return 1
    fi
    git -C "$c" fetch -q --no-tags --no-write-fetch-head --prune --update-head-ok "$LR" "+$P/w$n/*:refs/*" \
      "+$P/head/w$n:refs/flow-lab-head" || return 1
    set_head "$c" "$head" refs/flow-lab-head || return 1
    git -C "$c" update-ref -d refs/flow-lab-head
    { restore_file "$state" "w$n/config" "$c/.git/config" && restore_dir "$state" "w$n/hooks" "$c/.git/hooks" &&
      restore_dir "$state" "w$n/info" "$c/.git/info"; } || return 1
    { git -C "$c" reset -q --hard && git -C "$c" clean -fdxq; } || return 1
  done < <(printf '%s\n' "$manifest" | awk -F '\t' '$1 == "wrepo" || $1 == "wbare"')
  restore_dir "$state" ws/history "$WS/.history" || return 1
  for w in "$WS"/.work/*/; do
    [ -d "$w" ] || continue
    w="${w%/}"
    [ "${w##*/}" = clones ] || remove_tree "$w"
  done
  while IFS= read -r name; do
    [ -n "$name" ] || continue
    restore_dir "$state" "ws/work/$name" "$WS/.work/$name" || return 1
  done < <(git -C "$LR" ls-tree --name-only "$state:ws/work" 2>/dev/null)
  while IFS=$'\t' read -r name n path _; do
    [ "$(refs_of "$LAB/$path")" = "$(refs_kept "$p" "w$n")" ] || { echo "back: the refs of $path differ from $p" >&2; bad=1; }
    [ "$name" = wbare ] || [ -z "$(git -C "$LAB/$path" status --porcelain)" ] || { echo "back: $path is not clean" >&2; bad=1; }
  done < <(printf '%s\n' "$manifest" | awk -F '\t' '$1 == "wrepo" || $1 == "wbare"')
  [ "$bad" -eq 0 ] || return 1
  echo "$count"
}

cmd_mark() {
  local p="$1" P="refs/flow-lab/$1" lines idx manifest n=0 c tree commit w
  [[ "$p" =~ $POINT_RE ]] || die 2 "<point> must be kebab-case: $p"
  git -C "$LR" for-each-ref --format='delete %(refname)' "$P/" | git -C "$LR" update-ref --stdin || die 1 "could not drop the old $p"
  lines="$(mktemp)"
  manifest="$(mktemp)"
  idx="$(mktemp -u)"
  printf 'point\t%s\t%s\n' "$p" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >"$manifest"
  # The root: its refs in its own repository, its HEAD, config and state.
  { ref_updates "$LR" "$P/root/"; printf 'update %s/head/root %s\n' "$P" "$(git -C "$LR" rev-parse HEAD)"; } |
    git -C "$LR" update-ref --stdin || die 1 "could not keep the refs of the root"
  printf 'root\t%s\n' "$(head_of "$LR")" >>"$manifest"
  { add_file "$LR/.git/config" root/config "$lines" && add_dir "$LR/.history" root/history "$lines" &&
    add_dir "$LR/.work/merges" root/merges "$lines"; } || die 1 "could not keep the state of the root"
  # The remote: fetched into the root.
  git -C "$LR" fetch -q --no-tags --no-write-fetch-head "$RM" "+refs/*:$P/remote/*" || die 1 "could not keep the refs of the remote"
  printf 'remote\t%s\n' "$(head_of "$RM")" >>"$manifest"
  add_file "$RM/config" remote/config "$lines" || die 1 "could not keep the config of the remote"
  # Each clone: fetched into the root with its HEAD.
  while IFS= read -r c; do
    [ -n "$c" ] || continue
    n=$((n + 1))
    git -C "$LR" fetch -q --no-tags --no-write-fetch-head "$LR/$c" "+refs/*:$P/c$n/*" "+HEAD:$P/head/c$n" ||
      die 1 "could not keep the refs of $c"
    printf 'clone\t%s\t%s\t%s\n' "$n" "$c" "$(head_of "$LR/$c")" >>"$manifest"
    { add_file "$LR/$c/.git/config" "c$n/config" "$lines" && add_dir "$LR/$c/.git/hooks" "c$n/hooks" "$lines" &&
      add_dir "$LR/$c/.git/info" "c$n/info" "$lines" && add_dir "$LR/$c/.history" "c$n/history" "$lines" &&
      add_file "$LR/$c/.work-branch-hash" "c$n/files/.work-branch-hash" "$lines"; } || die 1 "could not keep the state of $c"
  done < <(lab_clones)
  for w in "$LR"/.work/clones/*/; do
    [ -d "$w" ] || continue
    w="${w%/}"
    printf 'work\t%s\n' "${w##*/}" >>"$manifest"
  done
  mark_ws "$P" "$manifest" "$lines"
  add_file "$manifest" manifest "$lines" || die 1 "could not keep the manifest"
  GIT_INDEX_FILE="$idx" git -C "$LR" update-index --add --index-info <"$lines" || die 1 "could not build the state of $p"
  tree="$(GIT_INDEX_FILE="$idx" git -C "$LR" write-tree)" || die 1 "could not build the state of $p"
  commit="$(git -C "$LR" commit-tree "$tree" -m "flow-lab point $p")" || die 1 "could not build the state of $p"
  git -C "$LR" update-ref "$P/state" "$commit" || die 1 "could not keep the state of $p"
  rm -f "$lines" "$manifest" "$idx"
  log "mark $p: root, remote, $n clone(s)"
  echo "marked: $p (root, remote, $n clone(s))"
}

# Restores a folder of the state tree <state>:<path> into <dest> (emptied first).
restore_dir() { # state path dest
  rm -rf "${3:?}"
  git -C "$LR" cat-file -e "$1:$2" 2>/dev/null || return 0
  mkdir -p "$3" && git -C "$LR" archive --format=tar "$1:$2" | tar -xf - -C "$3"
}
restore_file() { # state path dest
  git -C "$LR" cat-file -e "$1:$2" 2>/dev/null || { rm -f "$3"; return 0; }
  git -C "$LR" show "$1:$2" >"$3.flow-lab" && mv "$3.flow-lab" "$3"
}
set_head() { # repo symbolic|detached ref-of-the-sha
  if [ "$2" = detached ]; then
    git -C "$1" update-ref --no-deref HEAD "$3"
  else
    git -C "$1" symbolic-ref HEAD "$2"
  fi
}
remove_tree() { chmod -R u+rwX "$1" 2>/dev/null; rm -rf "${1:?}"; }

# The refs of a repository as "<sha> <ref>" lines, sorted, refs/flow-lab/ aside.
refs_of() { git -C "$1" for-each-ref --format='%(objectname) %(refname)' refs/ | grep -v ' refs/flow-lab/' | LC_ALL=C sort; }
# The refs a point keeps for <key> (root, remote, c<n>), as refs_of prints them.
refs_kept() { git -C "$LR" for-each-ref --format='%(objectname) %(refname)' "refs/flow-lab/$1/$2/" | sed "s# refs/flow-lab/$1/$2/# refs/#" | LC_ALL=C sort; }

# The code of the branch under change laid over the lab root (see usage): each script whose content differs from the
# one the lab root's index holds (or that it lacks) is copied over, then marked skip-worktree, or excluded when new.
# Idempotent: run again, it lays the same files and marks them again.
sync_code() {
  local list f sha tracked n=0 rel="" ex="$LR/.git/info/exclude"
  drop_exclude_block
  list="$(mktemp)"
  git -C "$SELF" ls-files -z -co --exclude-standard -- scripts tests workspace/scripts components/scripts |
    tr '\0' '\n' | while IFS= read -r f; do
    case "$f" in
      scripts/check.sh | scripts/tests/test-*.sh | scripts/tests/test-*.py | tests/test-*.sh) continue ;;
      *.sh | *.py | *.json | scripts/facade/* | tests/facade/* | workspace/scripts/facade/*) ;;
      *) continue ;;
    esac
    [ ! -f "$SELF/$f" ] || printf '%s\n' "$f"
  done >"$list"
  awk -v p="$SELF/" '{ print p $0 }' "$list" | git -C "$LR" hash-object --no-filters --stdin-paths >"$list.sha" ||
    die 1 "could not read the scripts of $SELF"
  paste "$list.sha" "$list" >"$list.self"
  git -C "$LR" ls-files -s | awk '{ split($0, a, "\t"); split(a[1], b, " "); print b[2] "\t" a[2] }' >"$list.lab"
  : >"$list.new"
  while IFS=$'\t' read -r f tracked; do
    if ! [ -f "$LR/$f" ] || ! cmp -s "$SELF/$f" "$LR/$f"; then
      { mkdir -p "$(dirname "$LR/$f")" && cp -p "$SELF/$f" "$LR/$f"; } || die 1 "could not lay $f over the lab"
    fi
    if [ "$tracked" = 1 ]; then git -C "$LR" update-index --skip-worktree -- "$f"; else printf '/%s\n' "$f" >>"$list.new"; fi
    n=$((n + 1))
    rel="$f"
  done < <(awk -F '\t' 'NR == FNR { lab[$2] = $1; next } !($2 in lab) { print $2 "\t0"; next } lab[$2] != $1 { print $2 "\t1" }' \
    "$list.lab" "$list.self")
  if [ -s "$list.new" ]; then
    { echo "# flow-lab overlay start"; cat "$list.new"; echo "# flow-lab overlay end"; } >>"$ex"
  fi
  rm -f "$list" "$list.sha" "$list.self" "$list.lab" "$list.new"
  sha="$(git -C "$SELF" rev-parse --short=12 HEAD 2>/dev/null || echo none)"
  [ "$n" -eq 0 ] || echo "code: $n script(s) of the branch under change ($sha and its working tree) laid over the lab: $rel among them"
}
drop_exclude_block() {
  local ex="$LR/.git/info/exclude"
  if [ -f "$ex" ] && grep -q '^# flow-lab overlay start$' "$ex"; then
    awk '/^# flow-lab overlay start$/ { skip = 1; next } /^# flow-lab overlay end$/ { skip = 0; next } !skip' "$ex" >"$ex.flow-lab" && mv "$ex.flow-lab" "$ex"
  fi
}
# Drops the overlay: its skip-worktree marks and its block of the root's .git/info/exclude.
strip_exclude() {
  git -C "$LR" ls-files -v | awk '/^S / { print substr($0, 3) }' | git -C "$LR" update-index --no-skip-worktree --stdin 2>/dev/null
  drop_exclude_block
}

cmd_back() {
  local p="$1" P="refs/flow-lab/$1" state manifest c n path head w keep bad=0 batch nclones=0 nws
  [[ "$p" =~ $POINT_RE ]] || die 2 "<point> must be kebab-case: $p"
  state="$(git -C "$LR" rev-parse -q --verify "$P/state")" ||
    die 1 "no point $p in the lab (bash scripts/flow-lab.sh status <work> lists them)"
  manifest="$(git -C "$LR" show "$state:manifest")" || die 1 "the point $p has no manifest"
  # The root.
  strip_exclude
  batch="$(mktemp)"
  { refs_kept "$p" root | awk '{ print "update " $2 " " $1 }'
    LC_ALL=C join -v1 -1 2 -2 2 <(refs_of "$LR" | LC_ALL=C sort -k2) <(refs_kept "$p" root | LC_ALL=C sort -k2) | awk '{ print "delete " $1 }'
  } >"$batch"
  git -C "$LR" update-ref --stdin <"$batch" || die 1 "could not restore the refs of the root"
  rm -f "$batch"
  head="$(printf '%s\n' "$manifest" | awk -F '\t' '$1 == "root" { print $2 }')"
  set_head "$LR" "$head" "$P/head/root" || die 1 "could not restore HEAD of the root"
  restore_file "$state" root/config "$LR/.git/config" || die 1 "could not restore the config of the root"
  { git -C "$LR" reset -q --hard && git -C "$LR" clean -ffdxq -e /.work/; } || die 1 "could not reset the root"
  { restore_dir "$state" root/history "$LR/.history" && restore_dir "$state" root/merges "$LR/.work/merges"; } ||
    die 1 "could not restore the state of the root"
  # The remote.
  git -C "$RM" fetch -q --no-tags --no-write-fetch-head --prune --update-head-ok "$LR" "+$P/remote/*:refs/*" ||
    die 1 "could not restore the refs of the remote"
  head="$(printf '%s\n' "$manifest" | awk -F '\t' '$1 == "remote" { print $2 }')"
  [ "$head" = detached ] || git -C "$RM" symbolic-ref HEAD "$head"
  restore_file "$state" remote/config "$RM/config" || die 1 "could not restore the config of the remote"
  # The clones and work folders made after the point leave; the others are restored, recreated when gone.
  while IFS= read -r c; do
    [ -n "$c" ] || continue
    printf '%s\n' "$manifest" | awk -F '\t' -v c="$c" '$1 == "clone" && $3 == c { found = 1 } END { exit !found }' ||
      remove_tree "$LR/$c"
  done < <(lab_clones)
  for w in "$LR"/.work/clones/*/; do
    [ -d "$w" ] || continue
    w="${w%/}"
    keep="${w##*/}"
    printf '%s\n' "$manifest" | awk -F '\t' -v w="$keep" '$1 == "work" && $2 == w { found = 1 } END { exit !found }' ||
      remove_tree "$w"
  done
  while IFS=$'\t' read -r _ n path head; do
    nclones=$((nclones + 1))
    c="$LR/$path"
    if [ ! -d "$c/.git" ]; then
      remove_tree "$c"
      { mkdir -p "$c" && git init -q "$c"; } || die 1 "could not recreate $path"
    fi
    git -C "$c" fetch -q --no-tags --no-write-fetch-head --prune --update-head-ok "$LR" "+$P/c$n/*:refs/*" \
      "+$P/head/c$n:refs/flow-lab-head" || die 1 "could not restore the refs of $path"
    set_head "$c" "$head" refs/flow-lab-head || die 1 "could not restore HEAD of $path"
    git -C "$c" update-ref -d refs/flow-lab-head
    { restore_file "$state" "c$n/config" "$c/.git/config" && restore_dir "$state" "c$n/hooks" "$c/.git/hooks" &&
      restore_dir "$state" "c$n/info" "$c/.git/info"; } || die 1 "could not restore the git state of $path"
    { git -C "$c" reset -q --hard && git -C "$c" clean -ffdxq; } || die 1 "could not reset $path"
    { restore_dir "$state" "c$n/history" "$c/.history" &&
      restore_file "$state" "c$n/files/.work-branch-hash" "$c/.work-branch-hash"; } || die 1 "could not restore the state of $path"
  done < <(printf '%s\n' "$manifest" | awk -F '\t' '$1 == "clone"')
  # An installed workspace in the lab, its repositories and remotes, when there.
  nws="$(back_ws "$p" "$state" "$manifest")" || die 1 "back to $p could not restore the installed workspace (above)"
  # The check: the refs of the point, clean work trees.
  [ "$(refs_of "$LR")" = "$(refs_kept "$p" root)" ] || { echo "back: the refs of the root differ from $p" >&2; bad=1; }
  [ "$(refs_of "$RM")" = "$(refs_kept "$p" remote)" ] || { echo "back: the refs of the remote differ from $p" >&2; bad=1; }
  [ -z "$(git -C "$LR" status --porcelain)" ] || { echo "back: the root is not clean" >&2; bad=1; }
  while IFS=$'\t' read -r _ n path _; do
    [ "$(refs_of "$LR/$path")" = "$(refs_kept "$p" "c$n")" ] || { echo "back: the refs of $path differ from $p" >&2; bad=1; }
    [ -z "$(git -C "$LR/$path" status --porcelain)" ] || { echo "back: $path is not clean" >&2; bad=1; }
  done < <(printf '%s\n' "$manifest" | awk -F '\t' '$1 == "clone"')
  [ "$bad" -eq 0 ] || die 1 "back to $p left the lab unlike the point (above)"
  log "back $p: root, remote, $nclones clone(s), $nws repositories of the workspace"
  echo "back: $p: the root, the remote and $nclones clone(s) hold the refs of the point, work trees clean$([ "$nws" = 0 ] || echo "; the installed workspace: $nws repositories and remotes as marked")"
  sync_code
}

# --- open, close, status ---------------------------------------------------------------------------------------------

# Empties the Unreleased of a changelog of the lab (its heading kept) and leaves out every section above [0.1.0], the
# version the lab's tag names: the versions a promotion in the lab writes come from its own groups, whatever this
# repository has released since (its sections from [0.1.0] down as they are).
empty_unreleased() { # file
  awk '/^## \[Unreleased\]/ { print; print ""; skip = 1; next } skip && /^## \[0\.1\.0\]/ { skip = 0 } !skip' "$1" >"$1.flow-lab" &&
    mv "$1.flow-lab" "$1"
}

cmd_open() {
  local list f sha branch name opened
  [ ! -e "$LAB" ] || die 1 "the lab is open already: ${LAB#"$MAIN"/} (close removes it)"
  mkdir -p "$LAB/home" "$LR" || die 1 "could not make ${LAB#"$MAIN"/}"
  lab_env
  : >"$LAB/proof.log"
  : >"$LAB/lab.log"
  # The tree of the branch under change: tracked and untracked files, git-ignored ones aside.
  list="$(mktemp)"
  git -C "$SELF" ls-files -z -co --exclude-standard | while IFS= read -r -d '' f; do
    if [ -e "$SELF/$f" ] || [ -L "$SELF/$f" ]; then printf '%s\0' "$f"; fi
  done >"$list"
  (cd "$SELF" && tar --null -T "$list" -cf -) | tar -xf - -C "$LR" || { rm -f "$list"; die 1 "could not copy the tree of $SELF"; }
  rm -f "$list"
  # The stubs: scripts/check.sh, the suites of scripts/tests/ (a Python stand-in for a *.py) and those of tests/.
  for f in "$LR"/scripts/check.sh "$LR"/scripts/tests/test-*.sh "$LR"/scripts/tests/test-*.py "$LR"/tests/test-*.sh; do
    [ -f "$f" ] || continue
    name="${f#"$LR"/}"
    case "$f" in
      *.py)
        cat >"$f" <<STUB
"""The flow lab stand-in of $name (scripts/flow-lab.sh): it records its call and passes, failing only while
proof.fail exists, so a plan of the proof stays cheap."""
import datetime
import os
import sys

with open('$LAB/proof.log', 'a', encoding='utf-8') as log:
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    log.write(stamp + '\t$name\t' + ' '.join(sys.argv[1:]) + '\n')
sys.exit(1 if os.path.exists('$LAB/proof.fail') else 0)
STUB
        ;;
      *)
        cat >"$f" <<STUB
#!/usr/bin/env bash
# The flow lab stand-in of $name (scripts/flow-lab.sh): it records its call and passes, failing only while
# proof.fail exists, so a plan of the proof stays cheap.
printf '%s\t%s\t%s\n' "\$(date -u +%Y-%m-%dT%H:%M:%SZ)" '$name' "\$*" >>'$LAB/proof.log'
[ ! -e '$LAB/proof.fail' ]
STUB
        ;;
    esac
    chmod 755 "$f"
  done
  for f in "$LR/CHANGELOG.md" "$LR/workspace/CHANGELOG.md"; do
    [ ! -f "$f" ] || empty_unreleased "$f" || die 1 "could not empty the Unreleased of ${f#"$LR"/}"
  done
  sha="$(git -C "$SELF" rev-parse --short=12 HEAD 2>/dev/null || echo none)"
  branch="$(git -C "$SELF" rev-parse --abbrev-ref HEAD 2>/dev/null || echo none)"
  if ! { git init -q -b developer "$LR" && git -C "$LR" add -A -f &&
    git -C "$LR" commit -q -m "chore: the flow lab, the tree of $branch at $sha"; }; then
    die 1 "could not make the first commit of the lab"
  fi
  git -C "$LR" tag -a v0.1.0 -m v0.1.0 || die 1 "could not tag v0.1.0"
  if ! { git init -q --bare -b developer "$RM" && git -C "$LR" remote add origin "$RM" &&
    git -C "$LR" push -q origin developer:developer developer:qa developer:main v0.1.0 &&
    git -C "$LR" fetch -q origin && git -C "$LR" branch -q -u origin/developer developer; }; then
    die 1 "could not make the remote of the lab"
  fi
  if ! docker version >/dev/null 2>&1; then
    mkdir -p "$LAB/bin"
    printf '#!/usr/bin/env bash\n# The flow lab stand-in of docker: Docker was not reachable when the lab opened.\ncase "${1:-}" in version) echo 0.0.0-flow-lab ;; esac\nexit 0\n' >"$LAB/bin/docker"
    chmod 755 "$LAB/bin/docker"
    lab_env
    echo "attention: Docker is not reachable: the document standard of the production runs against a stub that passes"
  fi
  cw open "$LAB_BRANCH"
  [ "$RC" -eq 0 ] || { echo "$OUT" >&2; die 1 "the work clone of the lab could not be opened (above)"; }
  # The command says where it opened the clone: opened: <branch> at <path>.
  opened="$(printf '%s\n' "$OUT" | sed -n "s#^opened: $LAB_BRANCH at ##p" | head -n 1)"
  if [ -z "$opened" ] || [ ! -d "$opened/.git" ]; then
    echo "$OUT" >&2
    die 1 "the open of the lab names no clone of $LAB_BRANCH (above)"
  fi
  cmd_mark opened >/dev/null
  echo "lab: ${LAB#"$MAIN"/} (the tree of $branch at $sha)"
  echo "root: developer at $(git -C "$LR" rev-parse --short=12 HEAD); remote: developer, qa, main, v0.1.0; clone: ${opened#"$LR"/}"
}

cmd_close() {
  if [ ! -e "$LAB" ]; then
    echo "nothing to close: no lab at ${LAB#"$MAIN"/}"
    return 0
  fi
  remove_tree "$LAB"
  [ ! -e "$LAB" ] || die 1 "could not remove ${LAB#"$MAIN"/}"
  echo "closed: ${LAB#"$MAIN"/}"
}

cmd_status() {
  local p c ahead dirty
  echo "lab: ${LAB#"$MAIN"/}"
  for p in $(git -C "$LR" for-each-ref --sort=committerdate --format='%(refname)' 'refs/flow-lab/*/state' | sed -e 's#^refs/flow-lab/##' -e 's#/state$##'); do
    echo "point: $p ($(git -C "$LR" show "refs/flow-lab/$p/state:manifest" | awk -F '\t' '$1 == "point" { print $3 }'))"
  done
  dirty="$(git -C "$LR" status --porcelain | wc -l | tr -d ' ')"
  echo "root: $(git -C "$LR" rev-parse --abbrev-ref HEAD) $(git -C "$LR" rev-parse --short=12 HEAD) uncommitted=$dirty"
  echo "remote: developer $(remote_sha developer | cut -c1-12) qa $(remote_sha qa | cut -c1-12) main $(remote_sha main | cut -c1-12) tags=$(git -C "$RM" tag --sort=-creatordate | head -n 4 | tr '\n' ',' | sed 's/,$//')"
  while IFS= read -r c; do
    [ -n "$c" ] || continue
    dirty="$(git -C "$LR/$c" status --porcelain | wc -l | tr -d ' ')"
    ahead="$(lab_record "$(basename "$(dirname "$c")")" | awk -F= '$1 == "branch" && $2 != "" { b = $2 } $1 == "flow" { f = $2 } END { print b ? b : f ? "release" : "?" }')"
    echo "clone: $c $ahead HEAD $(git -C "$LR/$c" rev-parse --short=12 HEAD) uncommitted=$dirty"
  done < <(lab_clones)
}

# --- Main ------------------------------------------------------------------------------------------------------------

[ $# -ge 1 ] || { usage >&2; exit 2; }
COMMAND="$1"
shift
case "$COMMAND" in
  --help | -h | help) usage; exit 0 ;;
  open | mark | back | status | close | flow | order) ;;
  *) echo "error: unknown command: $COMMAND" >&2; usage >&2; exit 2 ;;
esac
case "${1:-}" in --help | -h) usage; exit 0 ;; esac
[ $# -ge 1 ] || die 2 "usage: bash scripts/flow-lab.sh $COMMAND <work> ..."
WORK="$1"
shift
resolve "$WORK"
case "$COMMAND" in
  open)
    [ $# -eq 0 ] || die 2 "usage: open <work>"
    cmd_open
    ;;
  mark)
    [ $# -eq 1 ] || die 2 "usage: mark <work> <point>"
    need_lab
    cmd_mark "$1"
    ;;
  back)
    [ $# -eq 1 ] || die 2 "usage: back <work> <point>"
    need_lab
    cmd_back "$1"
    ;;
  status)
    [ $# -eq 0 ] || die 2 "usage: status <work>"
    need_lab
    cmd_status
    ;;
  flow)
    [ "${1:-}" = -- ] && [ $# -ge 2 ] || die 2 "usage: flow <work> -- <args of scripts/caw-work.sh>"
    shift
    need_lab
    cw "$@"
    printf '%s\n' "$OUT"
    exit "$RC"
    ;;
  order)
    case "$#:${1:-}:${2:-}" in
      2:promote:qa | 2:promote:main | 2:bugfix:qa | 2:bugfix:main | 2:bugfix:--merge | 3:bugfix:--merge) ;;
      *) die 2 "usage: order <work> promote|bugfix qa|main | order <work> bugfix --merge [<fix work>]" ;;
    esac
    need_lab
    write_order "$1" "${*:2}"
    echo "order: $* (session flow-lab of the lab root)"
    ;;
  close)
    [ $# -eq 0 ] || die 2 "usage: close <work>"
    cmd_close
    ;;
esac
