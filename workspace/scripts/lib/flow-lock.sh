# shellcheck shell=bash
# The lock of one git repository while an operation writes one of its bases (a /merge now; a promotion, a fix, a way
# down and a cycle close when their scripts come), and the log of that operation, a line per step. Sourced by
# scripts/aiwp-gate.sh, and by any flow script that writes a base: one operation at a time per repository, each with
# its log, which the resumption of an unfinished operation reads.
#
# The folder of a repository: .work/merges/<repo>/ of the workspace, <repo> its path under projects/ with each /
# written -- (billing/billing-api -> billing--billing-api); a repository of custom/ its path from the root the same way
# (custom/pocs -> custom--pocs; a legacy item repository custom--pocs--cache-test), so it never shares the folder of a
# project of the same name;
# else the folder name of a repository outside projects/ (custom). The lock is the folder .lock/ there, made by mkdir (one holder at a time, on every system), with a file
# owner: "pid=<pid> session=<id or -> operation=<what> branch=<branch> since=<UTC time>". A second operation on the
# same repository is refused, naming the one that runs; a lock whose process is gone (killed, a crash) is taken over,
# and said, by one operation only when several find it at once (flow_take_over). The log of an operation:
# <branch, each / written _>.log there (feat/login-retry -> feat_login-retry.log), appended, one line per step:
#   <UTC time yyyy-mm-ddThh:mm:ssZ><TAB><step><TAB><state><TAB><what the step produced, key=value separated by spaces>
# Steps of /merge: phase1 (done: sha, base, destination), phase2 (started; or resumed: a phase 2 again after the
# destination already moved to the sha), merged (destination, before, after), recorded (the shas a way down or a
# resumption needs, written before the work branch leaves the remote: branch, tip, destination, before), deleted (the
# work branch off the remote), close (passed or failed).

FLOW_LOCK=""
FLOW_LOG=""

# Prints the key of a repository (a physical path) under .work/merges/ of the workspace root: its path under
# projects/ with each / written --; a repository below custom/ (a POC or tool), its path from the root the same way;
# else its folder name.
flow_repo_key() {
  local root="$1" src="$2" rel
  case "$src/" in
    "$root/projects/"*) rel="${src#"$root"/projects/}" ;;
    "$root/custom/"?*) rel="${src#"$root"/}" ;;
    *) rel="${src##*/}" ;;
  esac
  printf '%s\n' "${rel//\//--}"
}

# Sets FLOW_LOG to the log of the operation of a branch on a repository, creating its folder. Returns 1 when the folder
# cannot be made.
flow_log_open() {
  local root="$1" src="$2" branch="$3" dir
  dir="$root/.work/merges/$(flow_repo_key "$root" "$src")"
  mkdir -p "$dir" 2>/dev/null || return 1
  FLOW_LOG="$dir/${branch//\//_}.log"
}

# Appends one line to FLOW_LOG: the time, the step, its state and what it produced. Returns 1 when it cannot be
# written (no log open, or a write that failed): a caller that needs the record (the shas before a deletion) stops.
flow_log() {
  local step="$1" state="$2"
  shift 2
  [ -n "$FLOW_LOG" ] || return 1
  printf '%s\t%s\t%s\t%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$step" "$state" "$*" >>"$FLOW_LOG" 2>/dev/null
}

# Succeeds when FLOW_LOG holds a line of the step, done, with the given key=value (flow_logged recorded tip=<sha>): a
# step a resumption needs not do again.
flow_logged() {
  [ -n "$FLOW_LOG" ] || return 1
  awk -F '\t' -v step="$1" -v kv="$2" '$2 == step && $3 == "done" && index(" " $4 " ", " " kv " ") { found = 1 }
    END { exit !found }' "$FLOW_LOG" 2>/dev/null
}

# Takes over the lock of a gone operation, atomically: of several operations that found the same gone lock at once,
# only the one whose mkdir of takeover/ inside it succeeds, and that finds there still the owner it judged gone, moves
# it aside (a rename to a name of its own, then removed) and makes the new lock. Any other one, or a lock that changed
# meanwhile (a takeover/ made inside a new live lock is removed again), returns 1 with the lock left as it is.
flow_take_over() {
  local dir="$1" owner="$2" gone="$1/.lock.gone.$$"
  mkdir "$dir/.lock/takeover" 2>/dev/null || return 1
  if [ "$(cat "$dir/.lock/owner" 2>/dev/null || true)" != "$owner" ]; then
    rmdir "$dir/.lock/takeover" 2>/dev/null || true
    return 1
  fi
  rm -rf "$gone"
  mv "$dir/.lock" "$gone" 2>/dev/null || return 1
  rm -rf "$gone"
  mkdir "$dir/.lock" 2>/dev/null
}

# Takes the lock of a repository for an operation on a branch, and opens its log (flow_log_open). Held by another
# running operation: prints why on stderr, naming it, and returns 1 with nothing changed. A lock whose process is gone
# is taken over, with an attention: line. The caller frees it with flow_unlock (a trap on EXIT).
flow_lock() {
  local root="$1" src="$2" operation="$3" branch="$4" dir owner pid
  dir="$root/.work/merges/$(flow_repo_key "$root" "$src")"
  mkdir -p "$dir" 2>/dev/null || { echo "refused: could not create ${dir#"$root"/} for the lock of the repository" >&2; return 1; }
  if ! mkdir "$dir/.lock" 2>/dev/null; then
    owner="$(cat "$dir/.lock/owner" 2>/dev/null || true)"
    pid="$(printf '%s\n' "$owner" | sed -n 's/^pid=\([0-9][0-9]*\) .*/\1/p')"
    if [ -z "$pid" ] || kill -0 "$pid" 2>/dev/null; then
      echo "refused: another operation is writing a base of this repository: ${owner:-one that is starting now}; it must end first, in its own session; nothing changed" >&2
      return 1
    fi
    flow_take_over "$dir" "$owner" ||
      { echo "refused: another operation took the lock of this repository just now; nothing changed" >&2; return 1; }
    echo "attention: took over the lock of a gone operation ($owner): its log tells where it stopped"
  fi
  printf 'pid=%s session=%s operation=%s branch=%s since=%s\n' "$$" "${CLAUDE_CODE_SESSION_ID:--}" "$operation" \
    "$branch" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >"$dir/.lock/owner"
  FLOW_LOCK="$dir/.lock"
  FLOW_LOG="$dir/${branch//\//_}.log"
}

# Frees the lock this process holds; a lock of another process is never touched.
flow_unlock() {
  [ -n "$FLOW_LOCK" ] || return 0
  if grep -q "^pid=$$ " "$FLOW_LOCK/owner" 2>/dev/null; then
    rm -rf "$FLOW_LOCK"
  fi
  FLOW_LOCK=""
}
