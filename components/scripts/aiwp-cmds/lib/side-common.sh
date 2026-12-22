# shellcheck shell=bash
# side-common.sh: what the scripts of one side (aiwp-stack.sh, aiwp-notes.sh, caw-publish.sh) share: the errors, the
# facts of the profile and the names of a Docker copy. Sourced, never run; the script that sources it sets
# command_folder (the folder of this command) and profile.

# die <code> <message>: the error on stderr and the exit.
die() {
  echo "error: $2" >&2
  exit "$1"
}

# side_usage <script>: its usage, the comment at its top.
side_usage() {
  sed -n '2,/^set /{/^set /d;/^# shellcheck /d;s/^# \{0,1\}//;p;}' "$1"
}

# option_value <option> [<value>]: a usage error unless the option has a value.
option_value() {
  [ $# -ge 2 ] && [ -n "$2" ] || die 2 "$1 needs a value"
}

# option_path <option> [<value>]: the same, and the value an absolute path.
option_path() {
  option_value "$@"
  case "$2" in /*) ;; *) die 2 "$1 takes an absolute path: $2" ;; esac
}

facts() { python3 -I -B "${command_folder:?}/lib/side_facts.py" "${profile:?}" "$@"; }

# load_facts: the facts of the profile (lib/side_facts.py settings) as variables of the script.
load_facts() {
  local settings
  [ -n "${profile:-}" ] || die 2 "--profile <file> is required (--help)"
  command -v python3 >/dev/null 2>&1 || die 1 "python3 not found"
  settings="$(facts settings)"
  eval "$settings"
}

# record_of <work>/<path> [<key>]: the record of a work branch as workbranch prints it; fails when there is none.
record_of() {
  python3 -I -B "${scripts:?}/workbranch/workbranch.py" --profile "${profile:?}" record "$@" 2>/dev/null
}

# with_timeout <seconds> <command>...: under timeout(1) when there is one (macOS has none), else as it is.
with_timeout() {
  local seconds="$1"
  shift
  if command -v timeout >/dev/null 2>&1; then timeout "$seconds" "$@"; else "$@"; fi
}

# is_work_name <text>: whether it is the name of a work, by the pattern of the profile.
is_work_name() {
  [ -n "${work_re:-}" ] && [[ "$1" =~ $work_re ]]
}

# work_group <work>: the Docker group of a work's copy, agent_<MMDD>-<slug>.
work_group() {
  echo "agent_${1:5:2}${1:8:2}-${1:11}"
}

# agent_copy <args>: the program of the Docker copies (--agent-copy).
agent_copy() {
  python3 -I "${agent_copy_file:?}" "$@"
}
