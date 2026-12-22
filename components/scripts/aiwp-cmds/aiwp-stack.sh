#!/usr/bin/env bash
# aiwp-stack.sh: the Docker copies of the works, the final stacks and the playgrounds: the program aiwp-cmds.sh runs for
# up, down, deploy, rollback, playground and _destroy-copies, and at the points status and before_close of a work, when
# the profile names it. The works, the repositories and the name of a work come from the profile; the programs and the
# folders of the layout from the options.
#
# Usage: aiwp-stack.sh --profile <file> [options] <command> [args]
#   up <work>/<path> [-- <docker compose options>...]
#         Publishes the copy of a path of a work to the local Docker, never over the final stack: in the group
#         agent_<MMDD>-<slug> of its work, or, when another path of the work owns that one, the same with --<path>. Its
#         compose files never change: an override file beside it, agent-<path>.compose.yaml, gives it its own images,
#         names and free ports, kept in agent-<path>.ports.env. What would undo its isolation is refused.
#   down <work>/<path>
#         Stops the copy: containers and networks go, volumes and images stay.
#   deploy <repo> [developer|main] [-- <docker compose options>...]
#         Updates the final stack of a repository, only on the person's order: from the repository, on developer with no
#         change, or from a fresh checkout of main under --deploys, removed afterwards unless a container binds a path in
#         it. The images are tagged first as <name>:rollback-latest and <name>:rollback-<stamp>, after the build as
#         <name>:published-<stamp>-<sha>; the newest 3 of each stay. Never a volume removed.
#   rollback <repo> [-- <docker compose options>...]
#         Points each image of the final stack back to its rollback-latest tag, then starts it with no build.
#   playground <work>/<path> | <repo> [-- <docker compose options>...]
#   playground --stop <target> | --destroy <target> | --status [<target>]
#         Runs the project without Docker, on a free port of this machine; stops it, stops and deletes it, or says its
#         state.
#   destroy-copies <work>[/<path>]
#         Destroys the copy groups and the playgrounds of a work, or of one path of it.
#   status <work> [<path> <branch>]...
#         The point status of a work: the lines of its copies and of its playgrounds.
#   status --final
#         The playgrounds of the final stacks.
#   before-close <work> [<path> <branch>]...
#         The point before_close of a work: destroys its copies and its playgrounds; what stays is an attention line.
#
# A Docker network that collides with a network of this machine blocks up, deploy and rollback (exit 3); one found after
# the start takes the group down at once.
#
# Options, each an absolute path but --profile; status, before-close and destroy-copies skip what is not given:
#   --profile <file>        the profile (required)
#   --agent-copy <file>     the program of the Docker copies (agent-copy.py): up, down, deploy and the points
#   --network <file>        the check of the Docker networks (docker-network.py): up, deploy, rollback
#   --playground <file>     the program of the playgrounds (playground.py): playground and the points
#   --playgrounds <folder>  where the playgrounds live: playground and the points
#   --projects-lib <file>   the library of the repositories (lib/projects.sh): deploy
#   --deploys <folder>      where a checkout of main is made: deploy
#   --custom <folder>       the folder whose binds a copy reads from AIWP_CUSTOM_DIR when that variable is set: up
# Exit: 0 ok; 1 refused or failed; 2 a usage error; 3 blocked by the Docker network check (up, deploy, rollback).
# Examples:
#   aiwp-stack.sh --profile product.json --agent-copy /ws/scripts/agent-copy.py down 2026-12-07-add-export/billing-api
#   aiwp-stack.sh --profile product.json --playground /ws/scripts/playground.py --playgrounds /ws/play status --final
# shellcheck source-path=SCRIPTDIR
set -euo pipefail

command_folder="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
# shellcheck source=lib/side-common.sh
. "$command_folder/lib/side-common.sh"
# shellcheck source=lib/stack-network.sh
. "$command_folder/lib/stack-network.sh"
# shellcheck source=lib/stack-copies.sh
. "$command_folder/lib/stack-copies.sh"
# shellcheck source=lib/stack-images.sh
. "$command_folder/lib/stack-images.sh"
# shellcheck source=lib/stack-final.sh
. "$command_folder/lib/stack-final.sh"
# shellcheck source=lib/stack-playground.sh
. "$command_folder/lib/stack-playground.sh"
# shellcheck source=lib/stack-points.sh
. "$command_folder/lib/stack-points.sh"

# need <option> <value>: a command this layout gives no program or folder for.
need() {
  [ -n "$2" ] || die 2 "$command needs $1 (--help)"
}

profile="" agent_copy_file="" network_file="" playground_file="" playgrounds_folder="" projects_lib="" deploys_folder=""
custom_folder=""
while [ $# -gt 0 ]; do
  case "$1" in
    --profile) option_value "$@"; profile="$2" ;;
    --agent-copy) option_path "$@"; agent_copy_file="$2" ;;
    --network) option_path "$@"; network_file="$2" ;;
    --playground) option_path "$@"; playground_file="$2" ;;
    --playgrounds) option_path "$@"; playgrounds_folder="${2%/}" ;;
    --projects-lib) option_path "$@"; projects_lib="$2" ;;
    --deploys) option_path "$@"; deploys_folder="${2%/}" ;;
    --custom) option_path "$@"; custom_folder="${2%/}" ;;
    --help | -h) side_usage "${BASH_SOURCE[0]}"; exit 0 ;;
    -*) die 2 "unknown option: $1 (--help)" ;;
    *) break ;;
  esac
  shift 2
done
[ $# -ge 1 ] || die 2 "a command is needed: up, down, deploy, rollback, playground, destroy-copies, status, before-close (--help)"
command="$1"
shift
case "$command" in
  up | down | deploy | rollback | playground | destroy-copies | status | before-close) ;;
  *) die 2 "unknown command: $command (--help)" ;;
esac
root="" works="" works_label="" work_re="" base_label="" command_name="" remote="" named=""
load_facts
case "$command" in
  up) need --agent-copy "$agent_copy_file"; need --network "$network_file"; cmd_up "$@" ;;
  down) need --agent-copy "$agent_copy_file"; cmd_down "$@" ;;
  deploy)
    need --agent-copy "$agent_copy_file"
    need --network "$network_file"
    need --projects-lib "$projects_lib"
    need --deploys "$deploys_folder"
    cmd_deploy "$@"
    ;;
  rollback) need --network "$network_file"; cmd_rollback "$@" ;;
  playground) need --playground "$playground_file"; need --playgrounds "$playgrounds_folder"; cmd_playground "$@" ;;
  destroy-copies) cmd_destroy_copies "$@" ;;
  status) cmd_status "$@" ;;
  before-close) cmd_before_close "$@" ;;
esac
