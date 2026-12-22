#!/usr/bin/env bash
# Installer of Claude CLI Agents Workspace: clones the repository into the local data folder at the newest release
# tag, links the aiwp command into ~/.local/bin, requires a Docker engine and sets its address pools, and creates a
# workspace (aiwp new). Administrator rights (sudo) only to install Docker CE on Linux and WSL, when the person picks it,
# and to write /etc/docker/daemon.json and restart Docker; Colima on macOS comes from Homebrew, with no sudo.
# Under curl | bash its input is the script itself, so the questions read the terminal (/dev/tty).
# Run: curl -fsSL https://raw.githubusercontent.com/expertos-tech/claude-cli-agents-workspace/main/install.sh | bash
# With --developer it checks out the branch developer instead: the unreleased product, for testers.
set -euo pipefail

# Prints folder $1 as an absolute path: ~ expanded, a relative path taken from the current folder.
abs_path() {
  # shellcheck disable=SC2088  # the literal ~ a person types, expanded here
  case "$1" in
    "~") echo "$HOME" ;;
    "~/"*) echo "$HOME/${1#"~/"}" ;;
    /*) echo "$1" ;;
    *) echo "$PWD/$1" ;;
  esac
}

# Prints why folder $1 cannot hold a new workspace, or nothing when it can: a missing folder or an empty one.
folder_problem() {
  if [ -e "$1" ] || [ -L "$1" ]; then
    if [ ! -d "$1" ]; then
      echo "$1 exists and is not a folder"
    elif [ -n "$(ls -A "$1" 2>/dev/null)" ]; then
      echo "$1 is not empty"
    fi
  fi
  case "$1" in *$'\t'* | *$'\n'* | *$'\r'*) echo "a folder name with a tab or a line break is not supported" ;; esac
}

# Prints the message of folder $1 that is not empty: a framed block naming the folder, the entries found in it (at most
# 10, a folder with a trailing /, then how many more) and what to do; $2 is what was not done ("nothing was
# installed"). In bold red when stdout is a terminal, so it stands out of the lines around it.
not_empty_message() {
  local dir="$1" done_line="$2" on="" off="" name found="" count=0 line
  if [ -t 1 ]; then on=$'\033[1;31m'; off=$'\033[0m'; fi
  while IFS= read -r name; do
    count=$((count + 1))
    [ "$count" -le 10 ] || continue
    if [ -d "$dir/$name" ] && [ ! -L "$dir/$name" ]; then name="$name/"; fi
    found="${found:+$found  }$name"
  done < <(LC_ALL=C ls -A "$dir" 2>/dev/null)
  [ "$count" -le 10 ] || found="$found  (and $((count - 10)) more)"
  line='━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━'
  printf '%s━━━ THE FOLDER IS NOT EMPTY ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━%s\n' "$on" "$off"
  printf 'Folder:      %s\n' "$dir"
  printf 'Found:       %s\n' "$found"
  printf 'Why:         a new workspace goes only into a new or an empty folder; %s.\n' "$done_line"
  printf 'What to do:  empty this folder (move what is in it somewhere else), or choose another folder.\n'
  printf '             Work of an older workspace there: install into another folder, then bring it with\n'
  printf '             /import-workspace <this folder> in a session of the new one.\n'
  printf '             Folders that came back after a Docker restart: containers of an older installation\n'
  printf '             mount them; stop those containers, then empty the folder.\n'
  printf '%s%s%s\n' "$on" "$line" "$off"
}

# Succeeds when $1 is a folder (not a link to one) with something in it: the case of not_empty_message.
not_empty_folder() {
  [ -d "$1" ] && [ ! -L "$1" ] && [ -n "$(ls -A "$1" 2>/dev/null)" ]
}

# Asks on the terminal (/dev/tty) for a new or empty folder until the answer is one; sets WORKSPACE_DIR. $1 = 1 when
# an installation exists: an empty answer then only updates it (WORKSPACE_DIR stays empty). Fails when the terminal
# closes (Ctrl-D).
ask_folder() {
  local installed="$1" answer path problem hint=""
  [ "$installed" -eq 0 ] || hint="; empty: only update the installation"
  while :; do
    printf 'Folder of the new workspace (a new or an empty folder%s): ' "$hint" >/dev/tty
    IFS= read -r answer </dev/tty || { echo >/dev/tty; return 1; }
    if [ -z "$answer" ]; then
      [ "$installed" -eq 0 ] || return 0
      continue
    fi
    path="$(abs_path "$answer")"
    problem="$(folder_problem "$path")"
    if [ -z "$problem" ]; then
      WORKSPACE_DIR="$path"
      return 0
    fi
    if not_empty_folder "$path"; then
      not_empty_message "$path" "give another path below" >/dev/tty
    else
      echo "$problem: give a new or an empty folder." >/dev/tty
    fi
  done
}

# Asks where to create the workspace, by the current folder: an empty one offers itself or another path; one with
# content asks for the path. $1 = 1 when an installation exists: then it also offers to only update it. Sets
# WORKSPACE_DIR (empty: no new workspace); fails when the terminal closes.
ask_workspace() {
  local installed="$1" here answer last=2
  here="$(pwd -P)"
  if [ -n "$(folder_problem "$here")" ]; then
    not_empty_message "$here" "give another path below" >/dev/tty
    ask_folder "$installed"
    return
  fi
  {
    echo "Where to create the workspace?"
    echo "  1) Install here: $here"
    echo "  2) Give another path"
    if [ "$installed" -eq 1 ]; then echo "  3) No new workspace: only update the installation"; fi
  } >/dev/tty
  [ "$installed" -eq 0 ] || last=3
  while :; do
    printf 'Choose [1-%s]: ' "$last" >/dev/tty
    IFS= read -r answer </dev/tty || { echo >/dev/tty; return 1; }
    case "$answer" in
      1) WORKSPACE_DIR="$here"; return 0 ;;
      2) ask_folder "$installed"; return ;;
      3) if [ "$installed" -eq 1 ]; then return 0; fi; echo "Answer 1 or 2." >/dev/tty ;;
      *) if [ "$installed" -eq 1 ]; then echo "Answer 1, 2 or 3." >/dev/tty; else echo "Answer 1 or 2." >/dev/tty; fi ;;
    esac
  done
}

# Takes the update lock that aiwp update holds (file $1, flock on descriptor 9), so the data folder never moves under
# a running update; released when the descriptor closes or the installer ends. Fails when an update runs. From then
# on git runs with 9>&-: a child it leaves running (gc, maintenance, fsmonitor) must not keep the lock.
update_lock() {
  local file="$1" pid rc=0
  mkdir -p "$(dirname "$file")"
  exec 9>>"$file" || { echo "error: cannot take the lock $file" >&2; return 1; }
  python3 -I -c 'import fcntl, sys
try:
    fcntl.flock(9, fcntl.LOCK_EX | fcntl.LOCK_NB)
except BlockingIOError:
    sys.exit(1)
except OSError as error:
    print(f"error: flock failed: {error}", file=sys.stderr)
    sys.exit(2)' || rc=$?
  if [ "$rc" -ne 0 ]; then
    exec 9>&-
    if [ "$rc" -ne 1 ]; then
      echo "error: cannot lock $file" >&2
      return 1
    fi
    pid="$(head -n 1 "$file" 2>/dev/null | tr -cd '0-9')" || pid=""
    echo "error: an aiwp update is running (pid ${pid:-unknown}); nothing was changed; run the installer again when it ends" >&2
    return 1
  fi
  echo "$$" >"$file"
}

# Records in data folder $1 the ref $2 it was just checked out from and the commit (.git/aiwp/source, ref= and
# commit=, the file aiwp reads: aiwp.sh --help "Versions"); printable characters only. A failure only warns.
record_source() {
  local file="$1/.git/aiwp/source" ref commit
  ref="${2//[^[:graph:]]/}"
  commit="$(git 9>&- -C "$1" rev-parse HEAD)" || commit=""
  if ! { printf 'ref=%s\ncommit=%s\n' "$ref" "$commit" >"$file"; } 2>/dev/null; then
    echo "warning: could not record the ref of the installation in $file"
  fi
}

# Returns 0 when a Docker engine answers docker info within 20 seconds (AIWP_NET_DOCKER, else docker on PATH). With
# arguments (sg docker -c), the probe runs through them: a user just added to the group docker, before a new login.
docker_answers() {
  local docker="${AIWP_NET_DOCKER:-docker}"
  if [ $# -gt 0 ]; then
    set -- "$@" "$(printf '%q ' "$docker" info --format '{{.ServerVersion}}')"
  else
    set -- "$docker" info --format '{{.ServerVersion}}'
  fi
  python3 -I -c 'import subprocess, sys
try:
    done = subprocess.run(sys.argv[1:], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL, timeout=20, check=False)
except (OSError, subprocess.TimeoutExpired):
    sys.exit(1)
sys.exit(done.returncode)' "$@"
}

# Asks on the terminal whether to install Docker: $1 the platform, $2 why it is needed. Returns 0 to install (1 or an
# empty answer, the default), 1 to go on without Docker; fails like 2 when the terminal closes.
ask_docker() {
  local what answer
  case "$1" in
    macos) what="Colima, the docker command and Compose, with Homebrew" ;;
    *) what="Docker CE with its official script (get.docker.com), through sudo" ;;
  esac
  {
    echo "$2. The workspace needs a Docker engine: the validations, the copies of a task, the tools."
    echo "  1) Install Docker (default): $what"
    echo "  2) Go on without Docker"
  } >/dev/tty
  while :; do
    printf 'Choose [1-2, Enter: 1]: ' >/dev/tty
    IFS= read -r answer </dev/tty || { echo >/dev/tty; return 1; }
    case "$answer" in
      "" | 1) return 0 ;;
      2) return 1 ;;
      *) echo "Answer 1 or 2." >/dev/tty ;;
    esac
  done
}

# Installs Docker CE on Linux and WSL when docker is missing (the official convenience script of get.docker.com, run
# with sudo on the terminal), starts its service (systemctl, or service without systemd, as on WSL) and adds the user
# to the group docker. sudo is AIWP_NET_SUDO when set (tests). Prints why and fails when a step fails.
install_docker_linux() {
  local sudo="${AIWP_NET_SUDO:-sudo}" script rc=0 user
  user="$(id -un)"
  if ! command -v "${AIWP_NET_DOCKER:-docker}" >/dev/null 2>&1; then
    command -v curl >/dev/null 2>&1 ||
      { echo "curl not found: install Docker CE by hand: https://docs.docker.com/engine/install/"; return 1; }
    script="$(mktemp "${TMPDIR:-/tmp}/get-docker.XXXXXX")" || return 1
    echo "downloading the official install script of Docker CE: https://get.docker.com"
    if ! curl -fsSL https://get.docker.com -o "$script"; then
      rm -f "$script"
      echo "the download of https://get.docker.com failed"
      return 1
    fi
    echo "installing Docker CE through sudo, which asks for your administrator password"
    "$sudo" sh "$script" </dev/tty || rc=$?
    rm -f "$script"
    [ "$rc" -eq 0 ] || { echo "the install script of Docker CE failed (exit $rc)"; return 1; }
  fi
  if [ -d /run/systemd/system ] && command -v systemctl >/dev/null 2>&1; then
    "$sudo" systemctl enable --now docker </dev/tty || { echo "systemctl could not start the service docker"; return 1; }
  else
    "$sudo" service docker start </dev/tty || { echo "service could not start docker"; return 1; }
  fi
  if ! id -nG "$user" 2>/dev/null | tr ' ' '\n' | grep -qx docker; then
    "$sudo" usermod -aG docker "$user" </dev/tty || { echo "could not add $user to the group docker"; return 1; }
    echo "note: $user is now in the group docker; it takes effect at the next login (log out and in; on WSL, wsl --shutdown)"
  fi
}

# Installs Colima, the docker command and Compose with Homebrew on macOS, then starts Colima. With no Homebrew, says
# how to get it and fails.
install_docker_macos() {
  if ! command -v brew >/dev/null 2>&1; then
    echo "Homebrew not found: get it from https://brew.sh, then run: brew install colima docker docker-compose && colima start"
    return 1
  fi
  echo "installing Colima, the docker command and Compose with Homebrew"
  brew install colima docker docker-compose </dev/tty || { echo "brew install failed"; return 1; }
  echo "starting Colima"
  colima start </dev/tty || { echo "colima start failed"; return 1; }
  echo "note: for docker compose, follow the caveat of brew info docker-compose (cliPluginsExtraDirs in ~/.docker/config.json)"
}

# Requires a Docker engine (BR-1) and sets its address pools (BR-2); never fails the install. $1 the platform, $2 the
# data folder, $3 1 with a terminal. With no engine answering: on a terminal it offers to install one (the default) or
# to go on without; with no terminal it only warns. With an engine: setup of the data folder's docker-network.py,
# which keeps a safe pool or sets an uncommon one, asking before it restarts Docker.
docker_step() {
  local os="$1" data="$2" tty="$3" module why group=0 rc=0 installed=0
  module="$data/workspace/scripts/docker-network.py"
  echo
  if ! docker_answers; then
    if command -v "${AIWP_NET_DOCKER:-docker}" >/dev/null 2>&1; then
      why="Docker is installed, but no engine answers (docker info failed)"
    else
      why="Docker is not installed (docker not found)"
    fi
    if [ "$tty" -eq 0 ]; then
      echo "warning: $why, and there is no terminal to ask: nothing was installed."
    elif ask_docker "$os" "$why"; then
      if [ "$os" = macos ]; then
        if install_docker_macos; then installed=1; fi
      elif install_docker_linux; then
        installed=1
      fi
    fi
    if ! docker_answers; then
      # Linux and WSL just installed: the group docker counts only from the next login, but sg takes it at once.
      if [ "$installed" -eq 1 ] && [ "$os" != macos ] && command -v sg >/dev/null 2>&1 && docker_answers sg docker -c; then
        group=1
      elif [ "$installed" -eq 1 ] && [ "$os" != macos ]; then
        echo "note: Docker answers only after your next login (the group docker); then run the installer again to set its address pools."
        return 0
      else
        echo "note: going on without Docker: the install finishes, and a feature that needs Docker says so when used."
        echo "Install Docker later and run the installer again, which sets its address pools."
        return 0
      fi
    fi
  fi
  if [ ! -f "$module" ]; then
    echo "note: this release has no docker-network.py: Docker's address pools were not checked"
    return 0
  fi
  echo "Docker answers: checking its address pools"
  if [ "$group" -eq 1 ]; then
    sg docker -c "$(printf '%q ' python3 -I "$module" setup)" </dev/tty || rc=$?
  elif [ "$tty" -eq 1 ]; then
    python3 -I "$module" setup </dev/tty || rc=$?
  else
    python3 -I "$module" setup </dev/null || rc=$?
  fi
  case "$rc" in
    0) ;;
    3) echo "warning: Docker's address pools are not set yet: run the command above in a terminal" ;;
    *) echo "warning: Docker's address pools were not set (exit $rc): a Docker network may take an address of your network; run the installer again to set them" ;;
  esac
}

# The whole installer is one function, read in full before it runs: a pipe from curl that stops halfway runs nothing.
install_main() {
  local default_url="https://github.com/expertos-tech/claude-cli-agents-workspace.git"
  local url="${AIWP_REPO_URL:-$default_url}"
  local os data ref version exact bin link target missing="" tool tty=0 problem installed=0 developer=0 folder="" folders=0 arg
  WORKSPACE_DIR=""

  # The arguments in order: --developer and one folder, before or after each other; --help as soon as it comes.
  for arg in "$@"; do
    case "$arg" in
      --help | -h)
        cat <<'HELP'
Usage: bash install.sh [--developer] [<workspace folder>] [--help]
       curl -fsSL <installer URL> | bash [-s -- [--developer] [<workspace folder>]]

Installs or updates Claude CLI Agents Workspace for the current user, then creates a workspace:
  1. checks the prerequisites: git and python3 are required; claude is recommended. It installs none of them.
  2. clones the full repository into the local data folder, or fetches it when it is already there, and checks out
     the newest release tag vX.Y.Z (with --developer, the newest commit of the branch developer), records that ref
     and its commit in .git/aiwp/source of the data folder, and prints it with the exact version (from a tag, the
     tag: 0.2.0; from developer or another ref, the newest tag reachable, the commits after it and the commit:
     0.2.0-rc.1+12.9cca36d):
       Linux and WSL  ${XDG_DATA_HOME:-~/.local/share}/claude-cli-agents-workspace
       macOS          ~/Library/Application Support/claude-cli-agents-workspace
  3. links ~/.local/bin/aiwp to the aiwp command of that folder, and says how to put ~/.local/bin on PATH.
  Docker: the workspace needs a Docker engine. With none answering (docker missing, or docker info fails), on a
     terminal it offers 1) Install Docker (the default) or 2) Go on without Docker; with no terminal it only warns.
       Linux and WSL  Docker CE with the official script of get.docker.com, run with sudo; then it starts the service
                      (systemctl, or service docker start without systemd) and adds you to the group docker, which
                      takes effect at the next login
       macOS          Colima, docker and docker-compose with Homebrew, then colima start (no Homebrew: it says how
                      to get it)
     Without Docker the install finishes, and a feature that needs Docker says so when used. With an engine answering
     it runs setup of scripts/docker-network.py: a pool already set outside 192.168.0.0/16 (or inside
     192.168.255.0/24) that collides with no network of the machine is kept; otherwise Docker's default address pools
     become 10.213.0.0/16 in /24 blocks (or the next free of a short list, the last 192.168.255.0/24 in /28 blocks),
     and it asks before restarting Docker, since running containers stop. The system engine's /etc/docker/daemon.json
     and its restart go through sudo.
  4. creates the workspace with aiwp new <folder> (which also asks, on the terminal, for the custom layer's repository,
     the preferred language of communication with Claude and the tag its session names carry) and adds it to the registry of workspaces. The
     folder: the argument, else AIWP_WORKSPACE, else a question on the terminal (/dev/tty, which works under
     curl | bash): in an empty current folder, 1) install here or 2) give another path; in a folder with content,
     only the path. The folder must be new or empty; a bad answer is asked again. A folder with content shows a
     highlighted message: the folder, what is in it and what to do.
     When the data folder is installed already, the question also offers to only update it (3, or an empty path).
     With no terminal and no folder given, only the data folder is installed, and it says how to create one.
Running it again updates the data folder; it never updates a workspace (aiwp update does, in a terminal). Native
Windows shells (Git Bash, MSYS, Cygwin) are refused: use WSL2. sudo runs only for Docker: to install Docker CE, to
write /etc/docker/daemon.json and to restart the system engine.

Options:
  --developer     check out the branch developer of the repository instead of the newest release tag: the unreleased
                  product, for testers (it wins over AIWP_REF). It is not a release, and its version says so
                  (0.2.0-rc.1+12.9cca36d): aiwp update moves it only to a release newer than its workspace/VERSION,
                  never to a newer commit of developer; run the installer with --developer again to follow
                  developer, or without it to go back to the newest release.
  --help, -h      this help

Environment:
  AIWP_WORKSPACE  the folder of the new workspace, with no question (the argument wins over it)
  AIWP_REF        check out this ref (a tag, a branch or a commit) instead of the newest release tag (--developer
                  wins over it)
  AIWP_REPO_URL   clone from this URL instead of the public repository
  AIWP_OS         linux, macos or windows: the platform to assume (tests)
  AIWP_NET_*      the test overrides of scripts/docker-network.py (its --help); AIWP_NET_DOCKER and AIWP_NET_SUDO
                  also replace docker and sudo in the Docker steps here (tests)

Exit codes: 0 installed; 1 a prerequisite is missing, the folder is not new or empty, or a step failed; 2 usage
error.

Examples:
  curl -fsSL https://raw.githubusercontent.com/expertos-tech/claude-cli-agents-workspace/main/install.sh | bash
  curl -fsSL https://raw.githubusercontent.com/expertos-tech/claude-cli-agents-workspace/main/install.sh | bash -s -- ~/my-workspace
  AIWP_WORKSPACE=~/my-workspace bash install.sh </dev/null
  The unreleased product, with the installer of the branch developer (an installer older than 0.2.0 lacks --developer):
  curl -fsSL https://raw.githubusercontent.com/expertos-tech/claude-cli-agents-workspace/developer/install.sh | bash -s -- --developer ~/my-workspace
HELP
        return 0 ;;
      --developer) developer=1 ;;
      -*) echo "error: unknown option: $arg; see --help" >&2; return 2 ;;
      *) folder="$arg"; folders=$((folders + 1)) ;;
    esac
  done
  [ "$folders" -le 1 ] || { echo "error: one workspace folder only; see --help" >&2; return 2; }

  os="${AIWP_OS:-}"
  if [ -z "$os" ]; then
    case "$(uname -s)" in
      Linux) os=linux ;;
      Darwin) os=macos ;;
      MINGW* | MSYS* | CYGWIN*) os=windows ;;
      *) os=unknown ;;
    esac
  fi
  case "$os" in
    linux) data="${XDG_DATA_HOME:-$HOME/.local/share}/claude-cli-agents-workspace" ;;
    macos) data="$HOME/Library/Application Support/claude-cli-agents-workspace" ;;
    windows)
      echo "error: native Windows shells are not supported. Install WSL2 with a Linux distribution and run the" >&2
      echo "installer inside it: https://learn.microsoft.com/windows/wsl/install" >&2
      return 1 ;;
    *) echo "error: unsupported platform: $(uname -s); Linux, macOS and WSL2 are supported" >&2; return 1 ;;
  esac

  for tool in git python3; do
    command -v "$tool" >/dev/null 2>&1 || missing="$missing $tool"
  done
  if [ -n "$missing" ]; then
    echo "error: missing prerequisites:$missing. Install them with your package manager and run the installer again." >&2
    return 1
  fi
  command -v claude >/dev/null 2>&1 || echo "warning: claude not found: the workspace needs it to open sessions"

  # The workspace folder, asked before anything is installed: a run cancelled at the question changes nothing.
  if (exec </dev/tty) 2>/dev/null; then tty=1; fi
  if [ -n "$folder" ] || [ -n "${AIWP_WORKSPACE:-}" ]; then
    WORKSPACE_DIR="$(abs_path "${folder:-$AIWP_WORKSPACE}")"
    problem="$(folder_problem "$WORKSPACE_DIR")"
    if [ -n "$problem" ] && not_empty_folder "$WORKSPACE_DIR"; then
      not_empty_message "$WORKSPACE_DIR" "nothing was installed" >&2
      return 1
    elif [ -n "$problem" ]; then
      echo "error: $problem: the workspace goes into a new or an empty folder; nothing was installed" >&2
      return 1
    fi
  elif [ "$tty" -eq 1 ]; then
    if [ -d "$data/.git" ]; then installed=1; fi
    ask_workspace "$installed" || { echo "error: no answer; nothing was installed" >&2; return 1; }
  fi


  export GIT_TERMINAL_PROMPT=0
  if [ -d "$data/.git" ]; then
    echo "updating: $data"
    git -C "$data" remote set-url origin "$url"
    git -C "$data" fetch --quiet --tags --force --prune origin
  elif [ -e "$data" ] && [ -n "$(ls -A "$data" 2>/dev/null)" ]; then
    echo "error: $data exists and is not an installation; move it away and run the installer again" >&2
    return 1
  else
    echo "cloning: $url -> $data"
    mkdir -p "$(dirname "$data")"
    git clone --quiet -- "$url" "$data"
  fi

  # aiwp update moves the data folder and then each workspace to it: hold its lock while moving the data folder.
  update_lock "$data/.git/aiwp/update.lock" || return 1

  if [ -n "$(git 9>&- -C "$data" status --porcelain --untracked-files=no)" ]; then
    echo "error: the installation has local changes, and nobody edits it: $data" >&2
    echo "discard them (git -C \"$data\" checkout -- .) and run the installer again" >&2
    return 1
  fi

  ref="${AIWP_REF:-}"
  if [ "$developer" -eq 1 ]; then
    ref=developer
    git 9>&- -C "$data" rev-parse -q --verify "refs/remotes/origin/developer^{commit}" >/dev/null ||
      { echo "error: $url has no branch developer" >&2; return 1; }
  elif [ -z "$ref" ]; then
    ref="$(git 9>&- -C "$data" tag -l 'v*' | grep -E '^v[0-9]+\.[0-9]+\.[0-9]+$' |
      sed 's/^v//' | sort -t. -k1,1n -k2,2n -k3,3n | tail -n 1)" || true
    [ -n "$ref" ] || { echo "error: no release tag vX.Y.Z in $url; set AIWP_REF to install a branch" >&2; return 1; }
    ref="v$ref"
  fi
  target="$ref"
  if git 9>&- -C "$data" rev-parse -q --verify "refs/remotes/origin/$ref^{commit}" >/dev/null; then
    target="origin/$ref"
  fi
  git 9>&- -C "$data" rev-parse -q --verify "$target^{commit}" >/dev/null ||
    { echo "error: $ref is not a tag, branch or commit of $url" >&2; return 1; }
  git 9>&- -C "$data" checkout --quiet --detach "$target"
  version="$(cat "$data/workspace/VERSION" 2>/dev/null || echo 'no VERSION')"
  record_source "$data" "$ref"
  # The exact version (0.2.0, 0.2.0-rc.1, 0.2.0-rc.1+12.9cca36d), computed by the aiwp.sh just checked out; a release
  # older than it says only its VERSION.
  exact="$("$BASH" "$data/workspace/scripts/aiwp.sh" _exact "$data" HEAD 9>&- 2>/dev/null </dev/null)" || exact=""
  [ -n "$exact" ] || exact="$version"
  echo "checked out: $ref ($exact)"
  if [ "$developer" -eq 1 ]; then
    echo "note: developer is not a release: aiwp update moves this installation only to a release newer than $version, never to a newer commit of developer; run the installer with --developer again to follow developer, or without it to go back to the newest release"
  fi

  [ -f "$data/workspace/scripts/aiwp.sh" ] ||
    { echo "error: $ref has no workspace/scripts/aiwp.sh; it predates the installer" >&2; return 1; }
  bin="$HOME/.local/bin"
  link="$bin/aiwp"
  mkdir -p "$bin"
  if [ -e "$link" ] && [ ! -L "$link" ]; then
    echo "error: $link exists and is not a link to aiwp; move it away and run the installer again" >&2
    return 1
  fi
  ln -sfn "$data/workspace/scripts/aiwp.sh" "$link"
  echo "linked: $link -> $data/workspace/scripts/aiwp.sh"
  exec 9>&-

  case ":${PATH:-}:" in
    *":$bin:"*) ;;
    *)
      echo "warning: $bin is not on PATH. Add this line to your shell profile (~/.bashrc, ~/.zshrc) and open a new shell:"
      echo "  export PATH=\"\$HOME/.local/bin:\$PATH\"" ;;
  esac

  docker_step "$os" "$data" "$tty"

  if [ -z "$WORKSPACE_DIR" ] && [ "$installed" -eq 1 ]; then
    echo
    echo "Updated the installation; no new workspace. Update your workspaces with: aiwp update"
    return 0
  fi
  if [ -z "$WORKSPACE_DIR" ]; then
    cat <<NEXT

Installed the data folder only: no terminal to ask, and no workspace folder given. Create a workspace with:
  aiwp new ~/my-workspace
  cd ~/my-workspace && aiwp
(or run the installer again with AIWP_WORKSPACE=<folder>, or with bash -s -- <folder> under curl)
NEXT
    return 0
  fi
  echo
  echo "creating the workspace: $WORKSPACE_DIR"
  # aiwp new asks for the custom layer's repository, the preferred language and the tag on the terminal; never on the pipe
  # that holds this script.
  if [ "$tty" -eq 1 ]; then
    bash "$data/workspace/scripts/aiwp.sh" new "$WORKSPACE_DIR" </dev/tty || return 1
  else
    bash "$data/workspace/scripts/aiwp.sh" new "$WORKSPACE_DIR" </dev/null || return 1
  fi
}

install_main "$@"
exit $?
