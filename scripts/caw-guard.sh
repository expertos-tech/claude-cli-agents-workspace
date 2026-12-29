#!/usr/bin/env bash
# The PreToolUse hooks of the root guard, as .claude/settings.json registers them: python3 -I -B scripts/caw-guard.py
# bash or write, whose decision (deny, ask, or nothing) it prints as is; when the guard cannot judge (no python3, input
# it cannot read, an internal error, out of time), it asks, never a silent pass. A wrapper with no logic of its own: it
# sources the product's hook command, workspace/scripts/guard-bash.sh, with its check (scripts/caw-guard.py
# <bash|write>, run through the product's run-cached.py, its bytecode in .work/cache/python/ of this checkout), its
# ask text and its name in the usage log; the decision logic is the product's too, read by scripts/caw-guard.py
# (guard-bash.py, guard_flow.py).
# shellcheck source-path=SCRIPTDIR/..
set -uo pipefail

usage() {
  cat <<'USAGE'
Usage: bash scripts/caw-guard.sh bash|write [--help]

PreToolUse hook of the maintenance (matcher Bash: bash; matcher Write|Edit|NotebookEdit: write). Reads the hook JSON on
stdin and prints the decision of python3 -I -B scripts/caw-guard.py <bash|write> (its --help says what it denies and
asks), or nothing. Asks, with the cause, when that check cannot run.

Exit codes: 0 a decision or nothing printed; 2 usage error.

Example:
  echo '{"tool_input": {"command": "git push origin HEAD:qa"}, "cwd": "."}' | bash scripts/caw-guard.sh bash
USAGE
}

# The ask when the product's hook command itself is missing: the one case it cannot answer.
missing() {
  printf '{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"ask","permissionDecisionReason":"the root guard could not judge this call (%s is missing). Confirm only if it moves no permanent branch or tag, skips no hook and writes nothing inside a .git folder."}}\n' "$1"
}

case "${1:-}" in
  --help | -h) usage; exit 0 ;;
  bash | write) [ $# -eq 1 ] || { usage >&2; exit 2; } ;;
  *) echo "error: unknown command: ${1:-}" >&2; usage >&2; exit 2 ;;
esac

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
product="$here/../workspace/scripts/guard-bash.sh"
if [ ! -f "$product" ]; then
  [ -t 0 ] || cat >/dev/null
  missing "workspace/scripts/guard-bash.sh"
  exit 0
fi
guard_root="$(cd "$here/.." && pwd)"
guard_script="$here/caw-guard.py"
guard_arg="$1"
guard_what="the root guard (scripts/caw-guard.py) could not judge this call"
guard_confirm="Confirm only if it moves no permanent branch or tag, skips no hook and writes nothing inside a .git folder."
guard_log="guard-$1"
set --
# shellcheck source=workspace/scripts/guard-bash.sh
. "$product"
