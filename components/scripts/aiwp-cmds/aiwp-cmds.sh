#!/usr/bin/env bash
# aiwp-cmds.sh: the work-branch command, one for every layout: what differs between two callers is a fact of the
# profile given (--profile), never the name of a caller. It reads the command line and dispatches: the work branch, its
# record, its request and its index are workbranch's (components, by its path in the profile), a command of one side the
# program the profile names (caller.commands). aiwp-cmds.sh --profile <file> --help prints the commands of a profile.
#
# Usage: aiwp-cmds.sh --profile <file> [--session <id>] [--dry-run] <command> [args]
# Exit: 0 ok; 1 refused or failed; 2 a usage error; 3 a merge conflict of step start, or what a command of one side says.
# Example: aiwp-cmds.sh --profile profiles/product.json open feat/add-export billing-api
set -euo pipefail

command_folder="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"

# die <code> <message>: the error on stderr and the exit.
die() {
  echo "error: $2" >&2
  exit "$1"
}

# The profile's own fields, read by lib/caller.py.
caller() { python3 -I -B "$command_folder/lib/caller.py" "$profile" "$@"; }

usage() { caller usage; }

# workbranch <command> [args]: the component, with the profile, the session and the dry run of this call.
workbranch() {
  local options=(--profile "$profile")
  [ -z "$session" ] || options+=(--session "$session")
  [ "$dry_run" = 0 ] || options+=(--dry-run)
  python3 -I -B "$scripts/workbranch/workbranch.py" "${options[@]}" "$@"
}

# help_asked <args>: whether an argument before -- asks for the usage.
help_asked() {
  local word
  for word in "$@"; do
    case "$word" in
      --) return 1 ;;
      --help | -h) return 0 ;;
    esac
  done
  return 1
}

# target <text>: <work> or <work>/<path name>, whatever form it was given in; read_target puts it in $target.
read_target() {
  [ -n "${1:-}" ] || die 2 "$2"
  target="$(caller target "$1")"
}

# side <name> <args>: the program of the profile for a command of one side.
side() {
  local name="$1" word words=()
  shift
  while IFS= read -r -d '' word; do words+=("$word"); done < <(caller argv "$name")
  [ "${#words[@]}" -gt 0 ] || die 2 "the profile names no command $name"
  [ "$dry_run" = 0 ] || die 2 "--dry-run: $name is a program of its own side; ask its --help"
  exec "${words[@]}" "$@"
}

# promote | prove | bugfix <args>: the publications of the git flow, lib/release.py on the publication component.
cmd_release() {
  local options=(--profile "$profile")
  [ -z "$session" ] || options+=(--session "$session")
  [ "$dry_run" = 0 ] || options+=(--dry-run)
  exec python3 -I -B "$command_folder/lib/release.py" "${options[@]}" "$@"
}

# has_side <name>: whether the profile names a command of one side of that name.
has_side() {
  case " $side_commands " in *" $1 "*) return 0 ;; *) return 1 ;; esac
}

# check_branch <type>/<slug>: the creation lock, asked before anything else: a name that cannot be opened by hand, or of a
# type off the profile's branch_types, is a usage error, whatever the repositories (workbranch refuses it too, exit 1).
check_branch() {
  local why
  why="$(python3 -I -B "$command_folder/lib/flow_bridge.py" --profile "$profile" check-create --by open "$1" 2>&1 >/dev/null)" ||
    die 2 "refused: ${why#refused: }"
  [ -n "$branch_types" ] || return 0
  case " $branch_types " in
    *" ${1%%/*} "*) ;;
    *) die 2 "<type>/<slug> must be one of $branch_types, a / and a kebab-case slug: $1" ;;
  esac
}

# start <name> [--branch <type>/<slug>] [--start-anyway]: a branch that cannot be opened moves no request.
cmd_start() {
  local word before=""
  [ $# -ge 1 ] || die 2 "start needs a name (--help)"
  for word in "$@"; do
    [ "$before" != --branch ] || check_branch "$word"
    before="$word"
  done
  workbranch start "$@"
}

# open <type>/<slug> [<repo>...]: every repository of the call goes to workbranch at once, which checks them all before
# it creates any. --request starts a request in to-do there (workbranch's start, or the birth of --new <draft>), with
# --start-anyway the person's decision; workbranch judges how they go together.
cmd_open() {
  local branch="" options=() names=() list="" rc=0
  while [ $# -gt 0 ]; do
    case "$1" in
      --work | --request | --new)
        [ $# -ge 2 ] && [ -n "$2" ] || die 2 "$1 needs a value"
        options+=("$1" "$2")
        shift
        ;;
      --resume | --local-start | --start-anyway) options+=("$1") ;;
      -*) die 2 "unknown option: $1" ;;
      *) if [ -z "$branch" ]; then branch="$1"; else names+=("$1"); fi ;;
    esac
    shift
  done
  [ -n "$branch" ] || die 2 "open needs <type>/<slug>"
  check_branch "$branch"
  if [ "$repository" = root ]; then
    [ "${#names[@]}" -eq 0 ] || die 2 "open takes one <type>/<slug> here: the repository is this one"
    workbranch open "$branch" ${options[@]+"${options[@]}"}
    return
  fi
  [ "${#names[@]}" -gt 0 ] || die 2 "open needs at least one <repo>"
  list="$(mktemp "${TMPDIR:-/tmp}/aiwp-open.XXXXXX")"
  caller repositories "${names[@]}" >"$list" || rc=$?
  [ "$rc" -ne 0 ] || workbranch open "$branch" --repos "$list" ${options[@]+"${options[@]}"} || rc=$?
  rm -f "$list"
  return "$rc"
}

cmd_run() {
  local words=() given=""
  while [ $# -gt 0 ] && [ "$1" != -- ]; do
    case "$1" in
      --level | --class)
        [ $# -ge 2 ] || die 2 "$1 needs a value"
        words+=("$1" "$2")
        shift
        ;;
      -*) die 2 "unknown option: $1" ;;
      *) [ -z "$given" ] || die 2 "run needs -- before the command"; given="$1" ;;
    esac
    shift
  done
  [ $# -ge 2 ] || die 2 "usage: run <work>[/<path>] [--level <n>|production] [--class <class>] -- <command>..."
  read_target "$given" "usage: run <work>[/<path>] [--level <n>|production] [--class <class>] -- <command>..."
  workbranch run "$target" ${words[@]+"${words[@]}"} "$@"
}

# status [<work>] [--json]: with no work, what the side adds (status_all) comes before the requests no work records.
cmd_status() {
  local words=() word rc=0 lines all=0
  for word in "$@"; do
    case "$word" in
      --json) words+=("$word") ;;
      -*) die 2 "unknown option: $word" ;;
      *) read_target "$word" "usage: status [<work>] [--json]"; words+=("${target%%/*}") ;;
    esac
  done
  [ $# -gt 0 ] || [ "$dry_run" = 1 ] || all=1
  # A line of the profile's once, which a point says for each work, is printed the first time only.
  lines="$(workbranch status ${words[@]+"${words[@]}"} | said_once="$once" awk '
    BEGIN { count = split(ENVIRON["said_once"], lines, "\n"); for (i = 1; i <= count; i++) once[lines[i]] = 1 }
    !($0 != "" && ($0 in once) && seen[$0]++)')" || rc=$?
  if [ "$all" = 0 ]; then
    [ -z "$lines" ] || printf '%s\n' "$lines"
    return "$rc"
  fi
  [ -z "$lines" ] || printf '%s\n' "$lines" | awk '!/^stale: /'
  python3 -I -B "$command_folder/lib/points.py" --profile "$profile" status_all ||
    echo "attention: status_all: a program of the profile failed (above)" >&2
  printf '%s\n' "$lines" | awk '/^stale: /'
  return "$rc"
}

cmd_push() {
  [ $# -eq 1 ] || die 2 "usage: push <work>[/<path>]"
  read_target "$1" "usage: push <work>[/<path>]"
  workbranch push "$target"
}

cmd_close() {
  local work="" discard=0 start_over=0 said="usage: close <work> [--discard [--start-over]]"
  while [ $# -gt 0 ]; do
    case "$1" in
      --discard) discard=1 ;;
      --start-over) start_over=1 ;;
      -*) die 2 "$said" ;;
      *) [ -z "$work" ] || die 2 "$said"; work="$1" ;;
    esac
    shift
  done
  read_target "$work" "$said"
  if [ "$start_over" = 1 ]; then
    [ "$discard" = 1 ] || die 2 "--start-over goes with --discard: close <work> --discard --start-over"
    workbranch start-over "$target"
  elif [ "$discard" = 1 ]; then
    workbranch discard "$target"
  else
    workbranch close "$target"
  fi
}

# merged <work>[/<path>] [--request <name>]: at the sha the gate of the side judged, when the profile says where it is.
# With no such sha, what workbranch itself refuses (no record, a step not done) is said first, then the gate.
cmd_merged() {
  local given="" words=() sha rc=0 said="usage: merged <work>[/<path>] [--request <name>]"
  while [ $# -gt 0 ]; do
    case "$1" in
      --request)
        [ $# -ge 2 ] && [ -n "$2" ] || die 2 "--request needs a name"
        words+=(--request "$2")
        shift
        ;;
      -*) die 2 "$said" ;;
      *) [ -z "$given" ] || die 2 "$said"; given="$1" ;;
    esac
    shift
  done
  read_target "$given" "$said"
  sha="$(caller judged "$target" 2>&1)" || rc=$?
  if [ "$rc" -ne 0 ]; then
    (dry_run=1 && workbranch merged "$target" ${words[@]+"${words[@]}"}) >/dev/null || return $?
    printf '%s\n' "$sha" >&2
    return "$rc"
  fi
  [ -z "$sha" ] || words+=(--sha "$sha")
  workbranch merged "$target" ${words[@]+"${words[@]}"}
}

cmd_step() {
  local action="${1:-}" word given="" words=() said="usage: step start|done|range <work> [--request <name>] [--at <repo>=<sha>,...] [--json]"
  case "$action" in start | done | range) shift ;; *) die 2 "$said" ;; esac
  while [ $# -gt 0 ]; do
    word="$1"
    case "$word" in
      --request | --at)
        [ $# -ge 2 ] && [ -n "$2" ] || die 2 "$word needs a value"
        words+=("$word" "$2")
        shift
        ;;
      -*) words+=("$word") ;;
      *) [ -z "$given" ] || die 2 "$said"; given="$word" ;;
    esac
    shift
  done
  read_target "$given" "$said"
  workbranch step "$action" "$target" ${words[@]+"${words[@]}"}
}

# has_word <word> <args>: whether an argument is that word.
has_word() {
  local wanted="$1" word
  shift
  for word in "$@"; do [ "$word" != "$wanted" ] || return 0; done
  return 1
}

# step_first set <args>: the arguments of a set in ordered, the step right after the name (set <name> --step <id> ...),
# the one form workbranch commits; the index program takes the option anywhere, and as --step=<id>.
step_first() {
  local step=() rest=()
  shift
  while [ $# -gt 0 ]; do
    case "$1" in
      --step=*) step+=(--step "${1#--step=}") ;;
      --step)
        step+=("$1" ${2+"$2"})
        [ $# -lt 2 ] || shift
        ;;
      *) rest+=("$1") ;;
    esac
    shift
  done
  ordered=(set ${rest[@]+"${rest[0]}"} ${step[@]+"${step[@]}"})
  [ "${#rest[@]}" -lt 2 ] || ordered+=("${rest[@]:1}")
}

# index [--work <work>] <command> [args]: the index program as it is; a repair (in the work given, before the command
# or among its words), and a change of the steps where the requests are in a repository of their own, are commits of
# workbranch.
cmd_index() {
  local words=() name="" work=()
  if [ "${1:-}" = --work ]; then
    [ $# -ge 2 ] || die 2 "--work needs a value"
    read_target "$2" "--work needs a value"
    work=(--work "$target")
    shift 2
  fi
  [ $# -ge 1 ] || die 2 "index needs a command"
  if [ "$1" = move ] && has_word --repair "$@"; then
    shift
    while [ $# -gt 0 ]; do
      case "$1" in
        --repair) ;;
        --reason) [ $# -ge 2 ] || die 2 "--reason needs a value"; words=(--reason "$2"); shift ;;
        --work)
          [ $# -ge 2 ] && [ -n "$2" ] || die 2 "--work needs a value"
          read_target "$2" "--work needs a value"
          work=(--work "$target")
          shift
          ;;
        -*) die 2 "unknown option: $1" ;;
        *) if [ -z "$name" ]; then name="$1"; elif [ "$1" != doing ]; then die 2 "a repair moves a request to doing: $1"; fi ;;
      esac
      shift
    done
    [ -n "$name" ] || die 2 "usage: index move <name> doing --repair --reason <text> [--work <work>]"
    workbranch repair "$name" ${words[@]+"${words[@]}"} ${work[@]+"${work[@]}"}
    return
  fi
  if [ "$1" = set ]; then
    step_first "$@"
    set -- ${ordered[@]+"${ordered[@]}"}
  fi
  # The open works are this command's own answer; a second list would be one of the two, silently.
  if [ "$1" = status ]; then
    for name in "$@"; do
      case "$name" in --works | --works=*) die 2 "status: --works given twice" ;; esac
    done
  fi
  workbranch index ${work[@]+"${work[@]}"} --plain "$@"
}

# move <command> <args>: drop, archive and repair, the value of --work as a target (from the root, absolute or as
# given); the value of every other option as it is.
cmd_move() {
  local command="$1" words=()
  shift
  while [ $# -gt 0 ]; do
    case "$1" in
      --work)
        [ $# -ge 2 ] && [ -n "$2" ] || die 2 "--work needs a value"
        read_target "$2" "--work needs a value"
        words+=(--work "$target")
        shift
        ;;
      --reason | --by | --substitute | --days)
        words+=("$1")
        [ $# -lt 2 ] || { words+=("$2"); shift; }
        ;;
      *) words+=("$1") ;;
    esac
    shift
  done
  workbranch "$command" ${words[@]+"${words[@]}"}
}

cmd_leave() {
  [ $# -ge 4 ] || die 2 "usage: leave <work>[/<path>]|<absolute path> <sha> --not <ref>..."
  workbranch leave "$@"
}

profile="" session="" dry_run=0 target="" ordered=()
while [ $# -gt 0 ]; do
  case "$1" in
    --profile | --session)
      [ $# -ge 2 ] && [ -n "$2" ] || die 2 "$1 needs a value"
      if [ "$1" = --profile ]; then profile="$2"; else session="$2"; fi
      shift 2
      ;;
    --dry-run) dry_run=1; shift ;;
    *) break ;;
  esac
done
if [ -z "$profile" ]; then
  case "${1:-}" in
    --help | -h | help) sed -n '2,/^set /{/^set /d;s/^# \{0,1\}//;p;}' "${BASH_SOURCE[0]}"; exit 0 ;;
    *) die 2 "--profile <file> is required (--help)" ;;
  esac
fi
command -v python3 >/dev/null 2>&1 || die 1 "python3 not found"
settings="$(caller settings)"
scripts="" repository="" session_env="" branch_types="" once="" side_commands=""
eval "$settings"
[ -f "$scripts/workbranch/workbranch.py" ] && [ -f "$scripts/session-env/session-env.py" ] ||
  die 2 "the components are not in the folder the profile names: $scripts"
if [ -z "$session" ] && [ -n "$session_env" ]; then
  # The session id, by the query of session-env on the variable the profile names: no valid id owns nothing.
  asked=0
  session="$(python3 -I -B "$scripts/session-env/session-env.py" query --id-env "$session_env" 2>/dev/null)" || asked=$?
  [ "$asked" -ne 2 ] || die 2 "the profile's session_env is no variable name: $session_env"
  [ "$asked" -eq 0 ] || session=""
fi

[ $# -ge 1 ] || { usage >&2; exit 2; }
command="$1"
shift
# The index program and a program of one side answer for their own --help.
if [ "$command" != index ] && ! has_side "$command" && help_asked "$@"; then
  usage
  exit 0
fi
case "$command" in
  --help | -h | help) usage ;;
  open) cmd_open "$@" ;;
  run) cmd_run "$@" ;;
  status) cmd_status "$@" ;;
  push) cmd_push "$@" ;;
  close) cmd_close "$@" ;;
  merged) cmd_merged "$@" ;;
  step) cmd_step "$@" ;;
  index) cmd_index "$@" ;;
  leave) cmd_leave "$@" ;;
  promote | prove | bugfix | qa) cmd_release "$command" "$@" ;;
  start)
    cmd_start "$@"
    ;;
  record | language)
    [ $# -ge 1 ] || die 2 "$command needs a name (--help)"
    workbranch "$command" "$@"
    ;;
  repair)
    [ $# -ge 1 ] || die 2 "repair needs a name (--help)"
    cmd_move repair "$@"
    ;;
  archive) cmd_move archive "$@" ;;
  drop)
    [ $# -ge 1 ] || die 2 "usage: drop <name> [--reason <text>] [--by <name>] [--work <work>]"
    cmd_move drop "$@"
    ;;
  _stop-check) workbranch stop-check ;;
  *)
    if has_side "$command"; then
      side "$command" "$@"
    fi
    case "$command" in
      down)
        die 2 "$command is a form of bugfix: bugfix down <work> (--help); nothing was changed"
        ;;
      regularize | migration)
        die 2 "$command is a form of bugfix: bugfix $command ... (--help); nothing was changed"
        ;;
    esac
    echo "error: unknown command: $command" >&2
    usage >&2
    exit 2
    ;;
esac
