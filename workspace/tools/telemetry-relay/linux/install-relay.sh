#!/usr/bin/env bash
# Installs the built binary, the systemd --user unit and the launcher of the screen for the current user, enables
# the unit for each login to the graphical session and starts it. Safe to repeat. It refuses to overwrite a unit, a
# launcher or an open script it did not write.
set -euo pipefail

readonly MARKER="Installed by telemetry-relay"
readonly UNIT_NAME="telemetry-relay.service"

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
tool_dir="$(dirname "$script_dir")"
config_home="${XDG_CONFIG_HOME:-$HOME/.config}"
cache_home="${XDG_CACHE_HOME:-$HOME/.cache}"
data_home="${XDG_DATA_HOME:-$HOME/.local/share}"

# The workspace that holds this tool (tools/telemetry-relay), whose custom layer holds the configuration.
workspace="${RELAY_WORKSPACE:-$(cd "$tool_dir/../.." && pwd)}"
binary_source="${RELAY_BINARY:-$cache_home/telemetry-relay/bin/telemetry-relay}"
destinations_file="$workspace/custom/config/telemetry-relay/destinations.json"
env_file="$workspace/custom/env/telemetry-relay.env"
binary_target="$HOME/.local/bin/telemetry-relay"
unit_target="$config_home/systemd/user/$UNIT_NAME"
icon_source="$tool_dir/internal/screen/static/icon.png"
open_source="$script_dir/telemetry-relay-open.sh"
open_target="$HOME/.local/bin/telemetry-relay-open"
desktop_target="$data_home/applications/telemetry-relay.desktop"
icon_target="$data_home/telemetry-relay/icon.png"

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
  # The paths go into the unit, the open script and the launcher: a space, a quote, a backslash, a backquote,
  # % (a systemd specifier) or $ would break them.
  local where
  for where in "$workspace" "$HOME" "$data_home"; do
    case "$where" in
      *[[:space:]\"\'\`\\%\$]*) die "the path $where holds a space, quote, backquote, backslash, % or \$" ;;
    esac
  done
  [[ -f "$destinations_file" ]] ||
    die "$destinations_file does not exist: copy $tool_dir/destinations.example.json there and list your destinations"
  command -v systemctl >/dev/null || die "systemctl not found"
  systemctl --user show-environment >/dev/null || die "the systemd user manager is not reachable"
  [[ -f "$icon_source" ]] || die "$icon_source does not exist"
  require_ours "$unit_target"
  require_ours "$open_target"
  require_ours "$desktop_target"
}

# Copies the binary and writes the unit with the paths of this workspace.
install_files() {
  install -D -m 0755 "$binary_source" "$binary_target"
  mkdir -p "$(dirname "$unit_target")"
  DESTINATIONS_FILE="$destinations_file" ENV_FILE="$env_file" perl -pe \
    's/\@DESTINATIONS_FILE\@/$ENV{DESTINATIONS_FILE}/g; s/\@ENV_FILE\@/$ENV{ENV_FILE}/g' \
    "$script_dir/$UNIT_NAME" >"$unit_target"
  chmod 0644 "$unit_target"
  install -D -m 0644 "$icon_source" "$icon_target"
  ENV_FILE="$env_file" ICON_PATH="$icon_target" perl -pe \
    's/\@ENV_FILE\@/$ENV{ENV_FILE}/g; s/\@ICON_PATH\@/$ENV{ICON_PATH}/g' \
    "$open_source" >"$open_target"
  chmod 0755 "$open_target"
  mkdir -p "$(dirname "$desktop_target")"
  OPEN_SCRIPT="$open_target" ICON_PATH="$icon_target" perl -pe \
    's/\@OPEN_SCRIPT\@/$ENV{OPEN_SCRIPT}/g; s/\@ICON_PATH\@/$ENV{ICON_PATH}/g' \
    "$script_dir/telemetry-relay.desktop" >"$desktop_target"
  chmod 0644 "$desktop_target"
}

# Enables the unit for each login to the graphical session and restarts it with the new binary.
activate_service() {
  systemctl --user daemon-reload
  systemctl --user enable "$UNIT_NAME" >/dev/null
  systemctl --user restart "$UNIT_NAME"
  if command -v update-desktop-database >/dev/null; then
    update-desktop-database "$(dirname "$desktop_target")" || true
  fi
}

check_prerequisites
install_files
activate_service
echo "installed $UNIT_NAME, reading $destinations_file, and the launcher $desktop_target"
