#!/usr/bin/env bash
# Manages the optional local SonarQube (docker/sonar/) and scans a workspace folder.
# shellcheck source-path=SCRIPTDIR
set -euo pipefail

usage() {
  cat <<'USAGE'
Usage: scripts/sonar.sh <up|down|status|scan|check> [--key <project-key>] [--path <dir>] [--help]

Commands:
  up       Start SonarQube and its database (http://127.0.0.1:29000). Needs custom/env/docker-sonar.env. First the
           machine check (check below): a limit missing prints it with its commands, nothing starts, exit 4. Then,
           a publication to Docker, the network check (scripts/docker-network.py guard --point sonar); while a Docker
           network or address pool collides with a network of this machine, nothing starts, box C is printed and the
           exit code is 3.
  down     Stop them (data volumes kept).
  status   Print the server status.
  scan     Analyze a folder. Needs SONAR_TOKEN in custom/env/docker-sonar.env and --key. The folder is mounted
           read-only; the scanner's working folder (.scannerwork) stays in the container's /tmp.
  check    Whether this machine can run SonarQube (its Elasticsearch), read only. On Linux: vm.max_map_count >= 524288,
           fs.file-max >= 131072, MemAvailable >= 4 GiB (4194304 kB), and, unless the sonarqube service of
           docker/sonar/compose*.yaml sets them under ulimits, the open files (nofile >= 131072) and processes
           (nproc >= 8192) limits of containerd (else dockerd), which a new container inherits; with neither
           visible in /proc (Docker Desktop, hidepid, podman) they print "unknown: ..." and do not fail, since this
           shell's limits are not the container's. Each one short prints "missing: <what> (<have> < <need>)", then
           the commands for the person to run in a terminal outside Claude Code (sudo sysctl -w ..., valid until the
           next boot; prlimit until the daemon restarts), exit 4; a value it cannot read prints "unknown: <what>" and
           does not fail. It never changes the machine: no sysctl -w, no write to /proc or /etc. Not Linux: the
           limits belong to the Docker VM (Docker Desktop, Colima); one line, exit 0.

The variables come from custom/env/docker-sonar.env, the filled copy of docker/sonar/.env.example in the custom
layer, passed to compose with --env-file. Create it with /local-env docker/sonar in a session, or
bash scripts/sync-env.sh --path docker/sonar.

Options:
  --key <project-key>  Sonar project key (kebab-case), required by scan.
  --path <dir>         Folder to scan, relative to the workspace root. Default: workspace root.
                       A sonar-project.properties inside it is honored (coverage report paths, exclusions).
  --help               Show this help.

Environment: AIWP_SONAR_PROC  the /proc folder check reads (default /proc), for tests.

Exit codes: 0 done; 1 failed; 2 usage error or configuration missing; 3 blocked by the network check (up);
4 the machine cannot run SonarQube as it is (check, up).

Example:
  bash scripts/sync-env.sh --path docker/sonar && scripts/sonar.sh up
  scripts/sonar.sh check
  scripts/sonar.sh scan --key billing --path projects/billing
USAGE
}

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
[ -r "$root/scripts/lib/env.sh" ] || { echo "error: scripts/lib/env.sh not found" >&2; exit 2; }
# shellcheck source=lib/env.sh
. "$root/scripts/lib/env.sh"
compose_file="$root/docker/sonar/compose.yaml"
cmd="${1:-}"
[ -n "$cmd" ] || { usage >&2; exit 2; }
case "$cmd" in --help|-h) usage; exit 0 ;; esac
shift
key=""
target="."

while [ $# -gt 0 ]; do
  case "$1" in
    --key|--path)
      [ $# -ge 2 ] || { echo "error: $1 needs a value" >&2; exit 2; }
      case "$1" in
        --key) key="$2" ;;
        --path) target="$2" ;;
      esac
      shift ;;
    --help|-h) usage; exit 0 ;;
    *) echo "error: unknown option: $1" >&2; usage >&2; exit 2 ;;
  esac
  shift
done

env_file=""

# Sets env_file to custom/env/docker-sonar.env, or stops with the message that names /local-env.
require_env() {
  env_file="$(env_file_for_compose "$root" docker/sonar)" || exit 2
}

# Runs docker compose against the Sonar stack with the workspace mounted read-only. Without the filled file (down),
# the template gives compose the variables it interpolates.
compose() {
  local file="$env_file"
  [ -n "$file" ] || file="$(env_file_for_compose "$root" docker/sonar optional)"
  WORKSPACE_DIR="$root" docker compose --progress quiet --env-file "$file" -f "$compose_file" "$@"
}

# The network check of a publication: box C and exit 3 while a Docker network collides with the machine's networks.
network_guard() {
  local rc=0
  CLAUDE_PROJECT_DIR="$root" python3 -I "$root/scripts/docker-network.py" guard --point sonar || rc=$?
  case "$rc" in
    0) ;;
    3) echo "blocked: SonarQube not started (the Docker network check fails)" >&2; exit 3 ;;
    *) echo "error: the Docker network check could not run (exit $rc): SonarQube not started" >&2; exit 1 ;;
  esac
}

# The limits SonarQube's Elasticsearch needs, and the folder they are read from.
proc="${AIWP_SONAR_PROC:-/proc}"
need_map=524288
need_file_max=131072
need_mem_kb=4194304
need_nofile=131072
need_nproc=8192

# Succeeds when the whole number $1 is at least $2 (digit strings of any length, "unlimited" always is).
at_least() {
  [ "$1" = unlimited ] && return 0
  [ "${#1}" -gt "${#2}" ] && return 0
  [ "${#1}" -eq "${#2}" ] && { [[ "$1" > "$2" ]] || [ "$1" = "$2" ]; }
}

# Succeeds when the sonarqube service of docker/sonar/compose*.yaml sets ulimits.$1 (nofile, nproc).
compose_sets_ulimit() {
  local file
  for file in "$root"/docker/sonar/compose*.yaml; do
    [ -f "$file" ] || continue
    awk -v kind="$1:" '
      /^[^ #]/ { services = ($1 == "services:"); service = ""; next }
      services && /^  [^ #]/ { service = $1; ulimits = 0; next }
      service == "sonarqube:" && /^    [^ #]/ { ulimits = ($1 == "ulimits:"); next }
      service == "sonarqube:" && ulimits && $1 == kind { found = 1 }
      END { exit !found }' "$file" && return 0
  done
  return 1
}

# Prints "<name> <pid>" of the process whose limits a new container inherits: containerd, else dockerd; nothing when
# neither runs (or the folder cannot be read).
daemon_process() {
  local dir name containerd="" dockerd=""
  for dir in "$proc"/[0-9]*; do
    [ -r "$dir/comm" ] || continue
    read -r name <"$dir/comm" 2>/dev/null || continue
    case "$name" in
      containerd) [ -n "$containerd" ] || containerd="${dir##*/}" ;;
      dockerd) [ -n "$dockerd" ] || dockerd="${dir##*/}" ;;
    esac
  done
  if [ -n "$containerd" ]; then echo "containerd $containerd"; elif [ -n "$dockerd" ]; then echo "dockerd $dockerd"; fi
}

# Prints the soft limit "$2" (e.g. "Max open files") of a limits file $1, or nothing.
soft_limit() {
  [ -r "$1" ] || return 0
  awk -v label="$2" 'index($0, label) == 1 { $0 = substr($0, length(label) + 1); print $1; exit }' "$1" \
    2>/dev/null || true
}

# Prints a whole number read from a file, or nothing.
read_number() {
  local value=""
  [ -r "$1" ] && read -r value <"$1" 2>/dev/null || true
  case "$value" in ''|*[!0-9]*) ;; *) echo "$value" ;; esac
}

# The machine check of SonarQube: 0 when it can run, 4 when something is short (printed with the commands). Never
# changes the machine. $1 quiet: no line when everything passes (up).
machine_check() {
  local quiet="${1:-}" have process pid="" limits="" who="" missing=0 fixes=() unknown=()
  local cannot="(cannot read it under $proc)"
  if [ "$(uname -s 2>/dev/null)" != Linux ]; then
    [ -n "$quiet" ] || echo "ok: not Linux, the limits of SonarQube belong to the Docker VM (Docker Desktop, Colima)"
    return 0
  fi
  have="$(read_number "$proc/sys/vm/max_map_count")"
  if [ -z "$have" ]; then unknown+=("vm.max_map_count $cannot")
  elif ! at_least "$have" "$need_map"; then
    echo "missing: vm.max_map_count ($have < $need_map)"; missing=1
    fixes+=("sudo sysctl -w vm.max_map_count=$need_map")
  fi
  have="$(read_number "$proc/sys/fs/file-max")"
  if [ -z "$have" ]; then unknown+=("fs.file-max $cannot")
  elif ! at_least "$have" "$need_file_max"; then
    echo "missing: fs.file-max ($have < $need_file_max)"; missing=1
    fixes+=("sudo sysctl -w fs.file-max=$need_file_max")
  fi
  have=""
  [ ! -r "$proc/meminfo" ] ||
    have="$(awk '$1 == "MemAvailable:" && $2 ~ /^[0-9]+$/ { print $2; exit }' "$proc/meminfo" 2>/dev/null || true)"
  if [ -z "$have" ]; then unknown+=("MemAvailable $cannot")
  elif ! at_least "$have" "$need_mem_kb"; then
    echo "missing: MemAvailable ($have kB < $need_mem_kb kB)"; missing=1
    fixes+=("# no command: close programs or give the machine more memory (SonarQube needs 4 GiB free)")
  fi
  process="$(daemon_process)"
  if [ -n "$process" ]; then
    pid="${process#* }"; who="${process%% *} (pid $pid)"; limits="$proc/$pid/limits"
  fi
  # No daemon visible (Docker Desktop, hidepid, podman): this shell's limits say nothing of a container's.
  local nodaemon="no containerd or dockerd visible under $proc; this shell's limits are not the container's"
  if ! compose_sets_ulimit nofile; then
    have="$(soft_limit "$limits" "Max open files")"
    if [ -z "$pid" ]; then unknown+=("open files of the containers ($nodaemon)")
    elif [ -z "$have" ]; then unknown+=("open files of $who $cannot")
    elif ! at_least "$have" "$need_nofile"; then
      echo "missing: open files of $who ($have < $need_nofile)"; missing=1
      fixes+=("sudo prlimit --pid $pid --nofile=$need_nofile:$need_nofile")
    fi
  fi
  if ! compose_sets_ulimit nproc; then
    have="$(soft_limit "$limits" "Max processes")"
    if [ -z "$pid" ]; then unknown+=("processes of the containers ($nodaemon)")
    elif [ -z "$have" ]; then unknown+=("processes of $who $cannot")
    elif ! at_least "$have" "$need_nproc"; then
      echo "missing: processes of $who ($have < $need_nproc)"; missing=1
      fixes+=("sudo prlimit --pid $pid --nproc=$need_nproc:$need_nproc")
    fi
  fi
  local item
  for item in ${unknown[@]+"${unknown[@]}"}; do echo "unknown: $item"; done
  if [ "$missing" -eq 0 ]; then
    [ -n "$quiet" ] || echo "ok: this machine can run SonarQube"
    return 0
  fi
  echo "SonarQube cannot run on this machine as it is. Run these in a terminal outside Claude Code (sysctl: valid"
  echo "until the next boot; prlimit: until the daemon restarts). Nothing here changes the machine:"
  for item in "${fixes[@]}"; do echo "  $item"; done
  return 4
}

case "$cmd" in
  check) machine_check || exit $? ;;
  up)
    require_env
    machine_check quiet || { echo "blocked: SonarQube not started (the machine check fails)" >&2; exit 4; }
    network_guard; compose up -d sonarqube && echo "SonarQube starting at http://127.0.0.1:29000" ;;
  down) compose down ;;
  status) curl -fsS http://127.0.0.1:29000/api/system/status || { echo "SonarQube not reachable"; exit 1; } ;;
  scan)
    require_env
    grep -q -E '^SONAR_TOKEN=.+' "$env_file" || { echo "error: set SONAR_TOKEN in custom/env/docker-sonar.env" >&2; exit 2; }
    [[ "$key" =~ ^[a-z0-9][a-z0-9-]*$ ]] || { echo "error: --key must be kebab-case" >&2; exit 2; }
    target="${target#./}"; target="${target%/}"; [ -n "$target" ] || target="."
    case "$target" in /*|..|../*|*/..|*/../*) echo "error: --path must be relative, without '..'" >&2; exit 2 ;; esac
    [ -d "$root/$target" ] || { echo "error: folder not found: $target" >&2; exit 2; }
    compose --profile scan run --rm -T sonar-scanner \
      -Dsonar.projectKey="$key" \
      -Dsonar.projectBaseDir="/usr/src/$target" \
      -Dsonar.working.directory=/tmp/scannerwork \
      -Dsonar.qualitygate.wait=true 2>&1 | { grep -E "QUALITY GATE|ERROR|EXECUTION (SUCCESS|FAILURE)|ANALYSIS SUCCESSFUL" || true; }
    exit "${PIPESTATUS[0]}" ;;
  *) echo "error: unknown command: $cmd" >&2; usage >&2; exit 2 ;;
esac
