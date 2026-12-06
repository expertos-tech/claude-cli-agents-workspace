#!/usr/bin/env bash
# Claude Code PreToolUse hook for Write, Edit and NotebookEdit (git-flow stage 2b): refuses a path inside a .git
# folder (the hooks and the configuration of a clone hold the locks of the git flow). The decision logic lives in
# guard_flow.py, next to this file.
set -euo pipefail

# Prints the command reference.
usage() {
  cat <<'USAGE'
Usage: scripts/guard-write.sh [--help]

PreToolUse hook (matcher: Write|Edit|NotebookEdit). Reads the hook JSON on stdin.
  deny  a file_path or notebook_path inside a .git folder, or a .git file, as given or with its links resolved: the
        hooks, the configuration and the refs of a repository, written only by git and the scripts of the git flow.
  ask   input it cannot read, no python3, or any internal error: never a silent pass.
  anything else -> silent (the normal permission flow decides).
What a file holds is not judged: the guard of the Bash tool (scripts/guard-bash.sh), the git facade
(scripts/facade/git) and the hooks of the clones hold the locks of the flow on their own, for every command of a
session.

Example:
  echo '{"tool_name":"Write","tool_input":{"file_path":"/tmp/a.env","content":"A=1"}}' | scripts/guard-write.sh
USAGE
}

# Prints the decision that hands the edit to the human, with the cause.
ask() {
  printf '{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"ask","permissionDecisionReason":"guard-write could not evaluate the edit (%s). Confirm only if it writes nothing inside a .git folder."}}\n' "$1"
}

case "${1:-}" in
  --help|-h) usage; exit 0 ;;
  "") ;;
  *) echo "error: unknown option: $1" >&2; usage >&2; exit 2 ;;
esac

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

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
if ! result="$(python3 -I -B "$here/guard_flow.py" write 2>"$errfile")"; then
  ask "$(head -c 80 "$errfile" | tr -cd 'A-Za-z0-9_ ' || true)"
  exit 0
fi
[ -z "$result" ] || printf '%s\n' "$result"
