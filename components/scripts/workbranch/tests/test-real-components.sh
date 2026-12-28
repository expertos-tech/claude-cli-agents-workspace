#!/usr/bin/env bash
# The proof of workbranch/ with the real components of this folder: every scenario of workbranch/tests/ run once with
# the flow (./flow/flow.py, through a launcher bound to workbranch/tests/fixtures/flow-table.json), the command-line
# reader (./shell-line/shell-line.py), the execution record (./run-record/run-record.py) and the index
# (./index/index.py with ./index/index-driver.sh and workbranch/tests/fixtures/index-config.json) in place of the
# stand-ins. It is the runner's --real mode, with its --tmp: everything it writes stays in a folder of its own made in
# the folder given, an existing folder outside the components' folder, required, with no fallback.
# Usage: bash workbranch/tests/test-real-components.sh --tmp <folder> [--only <name>]
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
case "${1:-}" in
  --help | -h) sed -n '2,8p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
esac
COMPONENTS="$(cd "$HERE/../.." && pwd)"
for component in flow/flow.py shell-line/shell-line.py run-record/run-record.py index/index.py index/index-driver.sh; do
  if [ ! -f "$COMPONENTS/$component" ]; then
    echo "error: no component at $COMPONENTS/$component" >&2
    exit 2
  fi
done
exec bash "$HERE/test-workbranch.sh" --real "$@"
