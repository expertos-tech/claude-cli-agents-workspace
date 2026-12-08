#!/usr/bin/env bash
# Installs the built binary and the systemd --user unit for the current user, enables the unit for each login to
# the graphical session and starts it. Safe to repeat. It refuses to overwrite a unit it did not write.
set -euo pipefail

readonly MARKER="Installed by telemetry-relay"
readonly UNIT_NAME="telemetry-relay.service"

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
tool_dir="$(dirname "$script_dir")"
config_home="${XDG_CONFIG_HOME:-$HOME/.config}"
cache_home="${XDG_CACHE_HOME:-$HOME/.cache}"

# The workspace that holds this tool (tools/telemetry-relay), whose custom layer holds the configuration.
workspace="${RELAY_WORKSPACE:-$(cd "$tool_dir/../.." && pwd)}"
binary_source="${RELAY_BINARY:-$cache_home/telemetry-relay/bin/telemetry-relay}"
destinations_file="$workspace/custom/config/telemetry-relay/destinations.json"
env_file="$workspace/custom/env/telemetry-relay.env"
binary_target="$HOME/.local/bin/telemetry-relay"
unit_target="$config_home/systemd/user/$UNIT_NAME"

# Stops the script with a message on stderr.
die() {
  echo "install-relay: $1" >&2
  exit 1
}

# Refuses a file that exists and does not carry the marker of this installer.
require_ours() {
  if [[ -e "$1" ]] && ! grep -qF "$MARKER" "$1"; then
    die "refusing to overwrite $1: it was not written by this installer"
  fi
}

# Checks what the install needs before anything changes on disk.
check_prerequisites() {
  [[ -x "$binary_source" ]] || die "$binary_source does not exist: run make build first"
  # The path goes into the unit: a space, a quote, a backslash, % (a systemd specifier) or $ would break it.
  case "$workspace" in
    *[[:space:]\"\\%\$]*) die "the workspace path $workspace holds a space, quote, backslash, % or \$" ;;
  esac
  [[ -f "$destinations_file" ]] ||
    die "$destinations_file does not exist: copy $tool_dir/destinations.example.json there and list your destinations"
  command -v systemctl >/dev/null || die "systemctl not found"
  systemctl --user show-environment >/dev/null || die "the systemd user manager is not reachable"
  require_ours "$unit_target"
}

# Copies the binary and writes the unit with the paths of this workspace.
install_files() {
  install -D -m 0755 "$binary_source" "$binary_target"
  mkdir -p "$(dirname "$unit_target")"
  DESTINATIONS_FILE="$destinations_file" ENV_FILE="$env_file" perl -pe \
    's/\@DESTINATIONS_FILE\@/$ENV{DESTINATIONS_FILE}/g; s/\@ENV_FILE\@/$ENV{ENV_FILE}/g' \
    "$script_dir/$UNIT_NAME" >"$unit_target"
  chmod 0644 "$unit_target"
}

# Enables the unit for each login to the graphical session and restarts it with the new binary.
activate_service() {
  systemctl --user daemon-reload
  systemctl --user enable "$UNIT_NAME" >/dev/null
  systemctl --user restart "$UNIT_NAME"
}

check_prerequisites
install_files
activate_service
echo "installed $UNIT_NAME, reading $destinations_file"
