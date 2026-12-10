#!/usr/bin/env bash
# Lists, starts and stops the general containers of custom/my-dockers/, from the read-only copy of main of custom/
# (.work/custom-main/): the work behind /my-docker. The logic is in my-docker.py and docker_stacks.py (shared with
# run-tools.py), next to this file; this script validates the command line and runs it from the workspace root.
set -euo pipefail

# Prints the command reference.
usage() {
  cat <<'USAGE'
Usage: bash scripts/my-docker.sh list [--json] | status | up <stack>... | down <stack>... | --help

A stack is a folder of custom/my-dockers/ holding a compose.yaml (custom/my-dockers/README.md states its rules). Each
stack runs as its own compose project, my-dockers-<stack>, from the read-only copy of main of custom/
(bash scripts/aiwp-cmds.sh custom-main): docker compose -f .work/custom-main/my-dockers/<stack>/compose.yaml, its
build contexts and versioned files in the copy, so a stack never runs what was not promoted. What is local to it stays
in the checkout: its filled .env, custom/my-dockers/<stack>/.env, passed with --env-file when it exists, and its data
folder, custom/my-dockers/<stack>/data/, which the copy's link data reaches (a bind mount ./data lands there). The
copy is never written. A new or changed stack runs only once it is committed in custom/ and promoted (/promote main
custom); until then a stack of the checkout missing from the copy is listed and refused. Title, description and URL
come from the x-run-tools block of its main service, else the folder name. AIWP_CUSTOM_DIR names another custom/
folder to read the stacks from instead (as in run-tools.sh), its copy in .work/custom-main/ beside it.

The old home, custom/my-docker/ (singular), is never read; list and status name it while it exists, and aiwp
docker-fix moves it. Until main of custom/ holds my-dockers/, a copy holding only my-docker/ runs its stacks from
.work/custom-main/my-docker/<stack>/, still as the project my-dockers-<stack> (name: my-docker-<stack> accepted
there). A stack whose data is still under the old name is refused naming aiwp docker-fix: a volume
my-docker-<stack>_<volume> with no my-dockers-<stack>_<volume>, or a .env or data/ of custom/my-docker/<stack>/
missing from custom/my-dockers/<stack>/.

  list [--json]  The stacks: id, title, description, URL, compose project, state (up, stopped), ports, and what keeps
                 each from starting (a bind mount, a named volume's device: or a secret or config file: against the
                 rules, a compose name: other than my-dockers-<stack>, configuration missing, a busy port, not on main
                 of custom/ yet, no copy of main, data still under the old name). JSON also names the folder of the
                 stacks, the copy they run from (copy) and the line on the old folder (attention, empty when none).
                 Without --json, the same as status.
  status         The same list as a Markdown table, then the attention: line on the old folder while it exists.
  up <stack>...  Starts the stacks named. Their data folder in the checkout is made first when the copy's link data
                 points there and it is missing. A publication to Docker: the network check runs first (scripts/
                 docker-network.py guard --point tools); while a Docker network or address pool collides with a network
                 of this machine, no stack starts, box C is printed and the exit code is 3. Then each stack is checked:
                 a bind mount written as an absolute path, or whose source resolves outside the stack's folder of the
                 copy (.., ~, ${VAR}, a link) and outside its data folder of the checkout, a named volume's device: or
                 a secret or config file: written or resolving the same way, a compose name: other than
                 my-dockers-<stack>, data still under the old name, a missing file or variable, a stack not on main
                 of custom/ yet, or a host port another container or process holds refuses that stack with the
                 reason, and the others still start.
                 Before the build, the current image of each service gets the tags <name>:rollback-latest and
                 <name>:rollback-<yyyymmdd-hhmmss> (the newest 3 kept). Then docker compose -p my-dockers-<stack> up -d
                 --build --wait for each. Ends with the table of the stacks named.
  down <stack>.. Stops the stacks named (docker compose -p my-dockers-<stack> stop). Never removes a container, a volume
                 or an image.

Exit: 0 done; 1 a stack refused or failed (the others still ran); 2 usage error or a stack custom/my-dockers/ does not
hold; 3 up blocked by the Docker network check (box C printed, nothing started).

Examples:
  bash scripts/my-docker.sh list --json
  bash scripts/my-docker.sh up postgres redis
  bash scripts/my-docker.sh down redis
USAGE
}

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
root="$(cd "$here/.." && pwd -P)"

[ $# -ge 1 ] || {
  usage >&2
  exit 2
}
case "$1" in
  -h | --help)
    usage
    exit 0
    ;;
  list)
    [ $# -eq 1 ] || { [ $# -eq 2 ] && [ "$2" = --json ]; } || {
      echo "error: usage: list [--json]" >&2
      exit 2
    }
    ;;
  status)
    [ $# -eq 1 ] || {
      echo "error: status takes no argument" >&2
      exit 2
    }
    ;;
  up | down)
    [ $# -ge 2 ] || {
      echo "error: usage: $1 <stack>... (the ids of list --json)" >&2
      exit 2
    }
    for id in "${@:2}"; do
      [[ "$id" =~ ^[a-z0-9]+(-[a-z0-9]+)*$ ]] || {
        echo "error: not a stack id: $id" >&2
        exit 2
      }
    done
    ;;
  *)
    echo "error: unknown command: $1 (see --help)" >&2
    exit 2
    ;;
esac
command -v python3 >/dev/null 2>&1 || {
  echo "error: python3 not found" >&2
  exit 1
}
exec python3 -I -B "$here/my-docker.py" "$root" "$@"
