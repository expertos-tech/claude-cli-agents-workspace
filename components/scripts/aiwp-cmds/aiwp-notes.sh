#!/usr/bin/env bash
# aiwp-notes.sh: what an open and the gate say of a repository, for the layouts whose profile names it: its state as a
# workspace project, the versions of a POC or tool with no tag, and a request started under another work. It only
# warns: a check that cannot run says nothing, and the exit is 0 but for a usage error.
#
# Usage: aiwp-notes.sh --profile <file> [options] <command> [args]
#   state <repo>
#         The state of a repository, its path relative to the base folder of the profile (projects/): the marker, the
#         migrations pending, a way down pending.
#   tags <custom/pocs/name | custom/tools/name>
#         An attention line per version with no tag of a legacy item repository (a POC or tool that an older core made
#         a repository of its own, its path <folder>/<type>/<name> from the root); the items of a type repository
#         (custom/pocs) get their tags from the promotion and have none.
#   after-open [--resume] [--request <name>] [--release <target>] <work> <path> <branch> [<path> <branch>]...
#         The point after_open of a work: the notes above of the repository each path was cloned from (the source of its
#         record), then, for a request, whether it started under another work. --release: nothing to say.
#
# Options, each an absolute path but --profile; with one not given, its note is skipped:
#   --profile <file>        the profile (required)
#   --project-state <file>  the program of the state (aiwp-project-state.sh)
#   --custom-repos <file>   the program of the POCs and tools (custom-repos.sh)
# Exit: 0 done; 1 a profile whose facts cannot be read; 2 a usage error.
# Examples:
#   aiwp-notes.sh --profile product.json --project-state /ws/scripts/aiwp-project-state.sh state billing-api
#   aiwp-notes.sh --profile product.json --custom-repos /ws/scripts/custom-repos.sh tags custom/tools/rates
# shellcheck source-path=SCRIPTDIR
set -euo pipefail

command_folder="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
# shellcheck source=lib/side-common.sh
. "$command_folder/lib/side-common.sh"

# state_note <repo>: the state of a repository of the base folder.
state_note() {
  local rel="$1" line kind state marker version pending down where="$base_label/$1"
  [ -n "$project_state" ] || return 0
  line="$(with_timeout 20 bash "$project_state" --porcelain -- "$rel" 2>/dev/null | head -n 1)" || true
  [ -n "$line" ] || return 0
  # Field 12, down: yes when a fix merged on main or qa has not gone down yet.
  IFS=$'\t' read -r kind _ _ state marker version pending _ _ _ _ down _ <<<"$line"
  [ "$kind" = project ] || return 0
  [ "$down" != yes ] || echo "attention: $where has a way down pending: a fix merged on main or qa is not in the branch below it yet (/bugfix takes it down); nothing is blocked"
  case "$state" in
    none) echo "attention: $where has no AI-WORKSPACE-PROJECT marker: not a workspace project yet. Ask the person for authorization to run /normalize-projects $rel; the work goes on either way" ;;
    outdated) echo "attention: $where is on workspace version $marker, the workspace on $version, with migrations ${pending//,/, } pending. Ask the person for authorization to run /normalize-projects $rel; the work goes on either way" ;;
    current) echo "state: $where is up to date (marker $marker)" ;;
    newer) echo "state: $where has marker $marker, newer than the workspace ($version)" ;;
    workspace) echo "state: $where is the workspace's own repository" ;;
  esac
}

# tag_note <repo>: the versions with no tag of a legacy item repository (<folder>/<type>/<name>, a repository of its
# own); a type repository and any other path say nothing.
tag_note() {
  local line
  [ -n "$custom_repos" ] && [ -r "$custom_repos" ] || return 0
  [[ "${1%/}" =~ ^[^/]+/[^/]+/[^/]+$ ]] && [ -e "$root/${1%/}/.git" ] || return 0
  while IFS= read -r line; do
    case "$line" in "missing tag: "*) echo "attention: ${line#missing tag: }, a published version with no tag; the work goes on" ;; esac
  done < <(with_timeout 30 bash "$custom_repos" check "$1" 2>/dev/null || true)
}

# source_note <work> <path>: the notes of the repository a path was cloned from.
source_note() {
  local source
  source="$(record_of "$1/${2##*/}" source)" || return 0
  source="${source#source=}"
  if [ -n "$base_folder" ]; then
    case "$source" in "$base_folder"/*) state_note "${source#"$base_folder"/}"; return 0 ;; esac
  fi
  case "$source" in "$root"/*/*) tag_note "${source#"$root"/}" ;; esac
}

# started_note <request> <work> <branch> <resumed>: a request started under another work: the Docker copy of a task keeps
# its group and ports only under the name of its work. The start commit names the work, or only the branch: the work an
# open gives that branch by default is then the day of the start and its slug, read only on a resume.
started_note() {
  local name="$1" work="$2" branch="$3" said line day started="" on=""
  said="$(git -C "$data_repository" log -1 --date=short --format='%cd%n%B' --grep "^chore(requests): start $name\$" 2>/dev/null)" || return 0
  day="${said%%$'\n'*}"
  while IFS= read -r line; do
    case "$line" in
      "- in progress: $works_label/"*,*) line="${line#"- in progress: $works_label/"}"; started="${line%%,*}"; break ;;
      "- in progress on the branch "*) on="${line#"- in progress on the branch "}"; break ;;
    esac
  done <<<"$said"
  if [ -n "$started" ] && [ "$started" != "$work" ]; then
    echo "attention: request:$name started in $works_label/$started: its Docker copy keeps its group and ports only under that name (open $branch <repo>... --work $started --request $name --resume)"
  elif [ -n "$on" ] && [ "$4" = 1 ] && [ "$day-${on#*/}" != "$work" ]; then
    started="$day-${on#*/}"
    echo "attention: request:$name started on $day on the branch $on: its Docker copy keeps its group and ports only under the work opened then, $started by default (open $branch <repo>... --work $started --request $name --resume)"
  fi
}

# after-open: the notes of each path of a work just opened.
cmd_after_open() {
  local said="usage: after-open [--resume] [--request <name>] [--release <target>] <work> <path> <branch> [<path> <branch>]..."
  local resumed=0 request="" release="" work branch
  while [ $# -gt 0 ]; do
    case "$1" in
      --resume) resumed=1; shift ;;
      --request) option_value "$@"; request="$2"; shift 2 ;;
      --release) option_value "$@"; release="$2"; shift 2 ;;
      -*) die 2 "$said" ;;
      *) break ;;
    esac
  done
  [ $# -ge 3 ] && [ $(($# % 2)) -eq 1 ] || die 2 "$said"
  [ -z "$release" ] || return 0
  work="$1" branch="$3"
  shift
  while [ $# -gt 0 ]; do
    source_note "$work" "${1%/}"
    shift 2
  done
  [ -z "$request" ] || started_note "$request" "$work" "$branch" "$resumed"
}

profile="" project_state="" custom_repos=""
while [ $# -gt 0 ]; do
  case "$1" in
    --profile) option_value "$@"; profile="$2" ;;
    --project-state) option_path "$@"; project_state="$2" ;;
    --custom-repos) option_path "$@"; custom_repos="$2" ;;
    --help | -h) side_usage "${BASH_SOURCE[0]}"; exit 0 ;;
    -*) die 2 "unknown option: $1 (--help)" ;;
    *) break ;;
  esac
  shift 2
done
[ $# -ge 1 ] || die 2 "a command is needed: state, tags, after-open (--help)"
command="$1"
shift
case "$command" in state | tags | after-open) ;; *) die 2 "unknown command: $command (--help)" ;; esac
root="" works_label="" base_label="" base_folder="" data_repository=""
load_facts
case "$command" in
  state) [ -z "${1:-}" ] || state_note "$1" ;;
  tags) [ -z "${1:-}" ] || tag_note "$1" ;;
  after-open) cmd_after_open "$@" ;;
esac
