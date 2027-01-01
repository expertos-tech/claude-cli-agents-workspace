#!/usr/bin/env bash
# flow.sh: the flows of /request, /merge and /new-request on this workspace. It runs the component execution-flow
# (workspace-flow.py) with this workspace as its root and the product's side file: the program says each step, does what
# needs no decision, and accepts a result only with its proof. The skills and the hooks of a session call it.
#
# Usage: scripts/flow.sh <command> [args]
#   start <skill> -- <what the person typed after it>   the first step of a flow
#   done <token> <result> [--set <name>=<value>]...     the result of a step: the next one
#   done <token> --goto <step>                          another step, when no result leads where the work is
#   where [<token>]                                     the current step again, after the context was lost
#   again <token>                                       a step of the program that failed, once more
#   prove <token> | test <token> "<test>" | copy <token> | diff <token> [<path>]... | run <token> commit -- <command>
#                                                       what a step authorizes
#   hook prompt|session|stop|write|bash                 the hooks of rules/agents/settings.json
#
# The flow is tried first and never stops the work: what a step refuses is refused once, and the same again goes on
# outside the flow, with a note of it; a step of the program that failed twice is done by the session. The flow of /merge
# has no way outside. <token> names the flow: any one it gave will do.
#
# Environment: AIWP_COMPONENTS, the folder of the components, used where the workspace holds none of its own in
# scripts/components/ (the repository of the product).
# What it keeps: .work/flow/ (the steps of each flow, what each test last did, what was done outside them).
#
# Examples:
#   bash scripts/flow.sh start request -- add-export
#   bash scripts/flow.sh where
#
# Exit: 0 done; 2 a usage error, or components that cannot be found; 3 refused, not valid at this step; 4 the program
# failed at its step (again; the second time, do it by hand). A hook never fails: with no components it says nothing.
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
components="$root/scripts/components"
[ -d "$components" ] || components="${AIWP_COMPONENTS:-}"
program="$components/execution-flow/workspace-flow.py"

case "${1:-}" in
  "" | --help | -h | help)
    sed -n '2,/^set /{/^set /d;s/^# \{0,1\}//;p;}' "${BASH_SOURCE[0]}"
    [ $# -gt 0 ] || exit 2
    exit 0
    ;;
  _*)
    # only the program calls them, by itself, after it checked the step
    echo "refused: $1 is of the program itself; bash scripts/flow.sh where says the step and its call" >&2
    exit 3
    ;;
esac
if [ ! -f "$program" ] || ! command -v python3 >/dev/null 2>&1; then
  [ "$1" != hook ] || exit 0
  echo "error: the flow needs python3 and the component execution-flow, in scripts/components/ or in AIWP_COMPONENTS" >&2
  exit 2
fi
exec python3 -I -B "$program" --root "$root" --side "$components/execution-flow/sides/product.json" "$@"
