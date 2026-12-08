#!/usr/bin/env bash
# Claude Code PreToolUse hook for Write, Edit and NotebookEdit (git-flow stage 2b): refuses a path inside a .git
# folder (the hooks and the configuration of a clone hold the locks of the git flow) or inside .work/cache/ (the
# bytecode the hooks run). The decision logic lives in guard_flow.py, next to this file.
set -euo pipefail

# Prints the command reference.
usage() {
  cat <<'USAGE'
Usage: scripts/guard-write.sh [--help]

PreToolUse hook (matcher: Write|Edit|NotebookEdit). Reads the hook JSON on stdin.
  deny  a file_path or notebook_path inside a .git folder, or a .git file, as given or with its links resolved: the
        hooks, the configuration and the refs of a repository, written only by git and the scripts of the git flow.
  deny  a path inside a .work/cache/ folder, as given or with its links resolved: the bytecode the hooks run
        (scripts/run-cached.py), written only by the hooks themselves.
  ask   input it cannot read, no python3, or any internal error: never a silent pass.
  anything else -> silent (the normal permission flow decides).
With the usage log on (scripts/usage-log.py), each deny or ask is recorded there: the guard and the decision only.
Workspace root: $CLAUDE_PROJECT_DIR, else the parent of this script's folder; the check runs through
scripts/run-cached.py, its bytecode in .work/cache/python/ of that root.
What a file holds is not judged: the guard of the Bash tool (scripts/guard-bash.sh), the git facade
(scripts/facade/git) and the hooks of the clones hold the locks of the flow on their own, for every command of a
session.

Example:
  echo '{"tool_name":"Write","tool_input":{"file_path":"/tmp/a.env","content":"A=1"}}' | scripts/guard-write.sh
USAGE
}

# Records a deny, an ask or a block of this guard in the usage log when its flag is on (scripts/usage-log.py,
# product-urgent-fixes BR-10): the guard and the decision only, never what it judged; a failure of the log changes
# nothing. $1: the decision JSON printed, or the decision itself.
usage_note() {
  local decision="$1"
  case "$1" in
    *'"permissionDecision": "deny"'* | *'"permissionDecision":"deny"'*) decision=deny ;;
    *'"permissionDecision": "ask"'* | *'"permissionDecision":"ask"'*) decision=ask ;;
    deny | ask | block) ;;
    *) return 0 ;;
  esac
  [ -f "$root/.work/usage-log/on" ] || return 0
  python3 -I -B "$here/run-cached.py" "$root" "$here/usage-log.py" guard "$root" guard-write "$decision" \
    </dev/null >/dev/null 2>&1 || true
}

# Prints the decision that hands the edit to the human, with the cause.
ask() {
  printf '{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"ask","permissionDecisionReason":"guard-write could not evaluate the edit (%s). Confirm only if it writes nothing inside a .git folder."}}\n' "$1"
  usage_note ask
}

case "${1:-}" in
  --help|-h) usage; exit 0 ;;
  "") ;;
  *) echo "error: unknown option: $1" >&2; usage >&2; exit 2 ;;
esac

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
root="${CLAUDE_PROJECT_DIR:-$(cd "$here/.." && pwd)}"

if ! command -v python3 >/dev/null 2>&1; then
  [ -t 0 ] || cat >/dev/null
  ask "python3 missing"
  exit 0
fi
if ! errfile="$(mktemp 2>/dev/null)"; then
  [ -t 0 ] || cat >/dev/null
  ask "mktemp failed"
  exit 0
fi
trap 'rm -f "$errfile"' EXIT
# The script runs through scripts/run-cached.py, its bytecode kept in .work/cache/python/ of the workspace root.
if ! result="$(python3 -I -B "$here/run-cached.py" "$root" "$here/guard_flow.py" write 2>"$errfile")"; then
  ask "$(head -c 80 "$errfile" | tr -cd 'A-Za-z0-9_ ' || true)"
  exit 0
fi
[ -z "$result" ] || printf '%s\n' "$result"
usage_note "$result"
