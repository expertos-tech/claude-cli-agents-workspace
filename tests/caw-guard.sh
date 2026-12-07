#!/usr/bin/env bash
# The PreToolUse hooks of the root guard, as .claude/settings.json registers them: python3 -I -B tests/caw-guard.py bash
# or write, whose decision (deny, ask, or nothing) it prints as is; when the guard cannot judge (no python3, input it
# cannot read, an internal error, out of time), it asks, never a silent pass. The logic is the product's, read by
# tests/caw-guard.py (workspace/scripts/guard-bash.py, guard_flow.py).
set -uo pipefail

usage() {
  cat <<'USAGE'
Usage: bash tests/caw-guard.sh bash|write [--help]

PreToolUse hook of the maintenance (matcher Bash: bash; matcher Write|Edit|NotebookEdit: write). Reads the hook JSON on
stdin and prints the decision of python3 -I -B tests/caw-guard.py <bash|write> (its --help says what it denies and
asks), or nothing. Asks, with the cause, when that check cannot run.

Exit codes: 0 a decision or nothing printed; 2 usage error.

Example:
  echo '{"tool_input": {"command": "git push origin HEAD:qa"}, "cwd": "."}' | bash tests/caw-guard.sh bash
USAGE
}

# Prints the decision that hands the call to the owner, with the cause.
ask() {
  printf '{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"ask","permissionDecisionReason":"the root guard (tests/caw-guard.py) could not judge this call (%s). Confirm only if it moves no permanent branch or tag, skips no hook and writes nothing inside a .git folder."}}\n' "$1"
}

case "${1:-}" in
  --help | -h) usage; exit 0 ;;
  bash | write) [ $# -eq 1 ] || { usage >&2; exit 2; } ;;
  *) echo "error: unknown command: ${1:-}" >&2; usage >&2; exit 2 ;;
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
# The script runs through the product's run-cached.py, its bytecode kept in .work/cache/python/ of this checkout.
if ! result="$(python3 -I -B "$here/../workspace/scripts/run-cached.py" "$here/.." "$here/caw-guard.py" "$1" 2>"$errfile")"; then
  ask "$(head -c 80 "$errfile" | tr -cd 'A-Za-z0-9_ ' || true)"
  exit 0
fi
[ -z "$result" ] || printf '%s\n' "$result"
