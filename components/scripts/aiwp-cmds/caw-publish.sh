#!/usr/bin/env bash
# caw-publish.sh: what the change of a work branch publishes on this machine, by the files it changes, committed or not:
# a tool's copy in the local Docker, a test installation, or nothing. The program aiwp-cmds.sh runs for publish when the
# profile names it.
#
# Usage: caw-publish.sh --profile <file> <options> <work>[/<path>]
# With only <work>, its path is the one named as the root's folder. The change is read against the remote's --base:
# - a file of a tool (<--tools>/<tool>/, other than its *.md and docs/): that tool as a copy, in its own Docker group
#   agent_<MMDD>-<slug>--<tool>, through the override file agent-<tool>.compose.yaml of the work folder, configured by
#   the installed workspace: its custom/env/<tool>.env and its custom/. A tool with no compose.yaml publishes nothing.
# - a file of the area installer of the path's scripts/proofs.json: a test installation, its output in
#   agent-test-install.log of the work folder.
# - anything else alone: nothing to publish.
#
# Options, all required but the last three; a relative path is relative to the work branch path:
#   --profile <file>             the profile
#   --agent-copy <file>          the program of the Docker copies (agent-copy.py), absolute
#   --proofs <file>              the reader of the map of proofs (scripts/proofs.py), absolute
#   --base <branch>              the branch of the remote the change is read against
#   --tools <folder>             where the tools are, relative
#   --custom <folder>            the custom folder whose binds the copy reads from the installed workspace, relative
#   --install-script <file>      the script that makes a test installation, relative, run in the path
#   --installed <folder>         the installed workspace, absolute or from the home folder (~/...)
#   --installed-env <variable>   the environment variable that, when set, gives that folder instead
#   --test-install <file>        a program run in place of --install-script, given the path
#   --test-install-env <variable>  the environment variable that, when set, names that program
# Exit: 0 ok, nothing to publish included; 1 refused, or a copy or the installation failed; 2 a usage error.
# Example:
#   caw-publish.sh --profile maintenance.json --agent-copy /repo/workspace/scripts/agent-copy.py \
#     --proofs /repo/scripts/proofs.py --base developer --tools workspace/tools --custom workspace/custom \
#     --install-script tests/test-install.sh --installed '~/workspace' 2026-12-07-add-export
# shellcheck source-path=SCRIPTDIR
set -euo pipefail

command_folder="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
# shellcheck source=lib/side-common.sh
. "$command_folder/lib/side-common.sh"
# shellcheck source=lib/publish-parts.sh
. "$command_folder/lib/publish-parts.sh"

# option_relative <option> [<value>]: a path inside the work branch path.
option_relative() {
  option_value "$@"
  case "/$2/" in //* | */../*) die 2 "$1 takes a path relative to the work branch path: $2" ;; esac
}

# option_variable <option> [<value>]: the name of an environment variable.
option_variable() {
  option_value "$@"
  [[ "$2" =~ ^[A-Za-z_][A-Za-z0-9_]*$ ]] || die 2 "$1 takes the name of an environment variable: $2"
}

# named_value <variable> <value>: what that environment variable holds when it is named and set, else the value.
named_value() {
  local held=""
  [ -z "$1" ] || held="$(printenv "$1" || true)"
  echo "${held:-$2}"
}

# publish_path <work>[/<path>]: the work branch path of the argument, or the exit (2 for a malformed one).
publish_path() {
  local given="$1" work name path branch
  work="${given%%/*}"
  name="${root##*/}"
  [ "$work" = "$given" ] || name="${given#*/}"
  is_work_name "$work" || die 2 "<work> must be <yyyy-mm-dd>-<kebab-slug>: $given"
  [[ "$name" =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ ]] || die 2 "<clone> must be a folder name of $works_label/<work>/: $given"
  path="$works/$work/$name"
  [ "$(cd "$path" 2>/dev/null && pwd -P)" = "$path" ] || die 1 "not found: $works_label/$work/$name"
  branch="$(record_of "$work/$name" | sed -n 's/^branch=//p')" || branch=""
  [ -n "$branch" ] || die 1 "not a clone made by open: $works_label/$work/$name"
  echo "$path"
}

# changed_files <path>: what it changed against the remote's base, committed or not, new files included.
changed_files() {
  git -C "$1" diff --name-only "refs/remotes/$remote/$base" --
  git -C "$1" ls-files --others --exclude-standard
}

# publish <work>[/<path>]: the tools and the installation its change asks for.
publish() {
  local clone work file install=0 tools=() tool seen=" " rc=0 files=()
  clone="$(publish_path "$1")"
  work="$(basename "$(dirname "$clone")")"
  with_timeout 120 git -C "$clone" fetch -q --prune "$remote" 2>/dev/null ||
    echo "attention: $remote not fetched: compared with $remote/$base as of the last fetch"
  while IFS= read -r file; do
    [ -n "$file" ] || continue
    files+=("$file")
    case "$file" in
      "$tools_folder"/*/*.md | "$tools_folder"/*/docs/*) ;;
      "$tools_folder"/*/*)
        tool="${file#"$tools_folder"/}"
        tool="${tool%%/*}"
        case "$seen" in *" $tool "*) ;; *) seen+="$tool "; tools+=("$tool") ;; esac
        ;;
    esac
  done < <(changed_files "$clone")
  if [ "${#files[@]}" -gt 0 ] && installer_changed "$clone" "${files[@]}"; then install=1; fi
  if [ "${#tools[@]}" -eq 0 ] && [ "$install" -eq 0 ]; then
    echo "nothing to publish: no tool and no path of the area installer (scripts/proofs.json) changed"
    return 0
  fi
  for tool in ${tools[@]+"${tools[@]}"}; do
    publish_tool "$clone" "$work" "$tool" || rc=1
  done
  [ "$install" -eq 0 ] || publish_install "$clone" "$work" || rc=1
  return "$rc"
}

profile="" agent_copy_file="" proofs_file="" base="" tools_folder="" custom_folder="" install_script="" installed=""
installed_env="" test_install="" test_install_env=""
while [ $# -gt 0 ]; do
  case "$1" in
    --profile) option_value "$@"; profile="$2" ;;
    --agent-copy) option_path "$@"; agent_copy_file="$2" ;;
    --proofs) option_path "$@"; proofs_file="$2" ;;
    --base) option_value "$@"; base="$2" ;;
    --tools) option_relative "$@"; tools_folder="${2%/}" ;;
    --custom) option_relative "$@"; custom_folder="${2%/}" ;;
    --install-script) option_relative "$@"; install_script="$2" ;;
    --installed) option_value "$@"; installed="$2" ;;
    --installed-env) option_variable "$@"; installed_env="$2" ;;
    --test-install) option_path "$@"; test_install="$2" ;;
    --test-install-env) option_variable "$@"; test_install_env="$2" ;;
    --help | -h) side_usage "${BASH_SOURCE[0]}"; exit 0 ;;
    -*) die 2 "unknown option: $1 (--help)" ;;
    *) break ;;
  esac
  shift 2
done
[ $# -eq 1 ] || die 2 "usage: publish <work>[/<clone>]"
for entry in "--agent-copy=$agent_copy_file" "--proofs=$proofs_file" "--base=$base" "--tools=$tools_folder" \
  "--custom=$custom_folder" "--install-script=$install_script" "--installed=$installed"; do
  [ -n "${entry#*=}" ] || die 2 "publish needs ${entry%%=*} (--help)"
done
installed="$(named_value "$installed_env" "$(home_path "$installed")")"
test_install="$(named_value "$test_install_env" "$test_install")"
root="" works="" works_label="" remote=""
load_facts
publish "$1"
