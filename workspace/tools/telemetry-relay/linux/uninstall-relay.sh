#!/usr/bin/env bash
# Removes what linux/install-relay.sh wrote: the service, its binary and the launcher of the screen. It keeps the
# queues and the dead letters (~/.local/state/telemetry-relay) and the configuration of the custom layer.
set -euo pipefail

readonly MARKER="Installed by telemetry-relay"
readonly UNIT_NAME="telemetry-relay.service"

config_home="${XDG_CONFIG_HOME:-$HOME/.config}"
data_home="${XDG_DATA_HOME:-$HOME/.local/share}"
binary_target="$HOME/.local/bin/telemetry-relay"
unit_target="$config_home/systemd/user/$UNIT_NAME"
open_target="$HOME/.local/bin/telemetry-relay-open"
desktop_target="$data_home/applications/telemetry-relay.desktop"
icon_dir="$data_home/telemetry-relay"

# Removes a file only when it carries the marker of the installer.
remove_ours() {
  if [[ ! -e "$1" ]]; then
    return
  fi
  if grep -qF "$MARKER" "$1"; then
    rm -f "$1"
  else
    echo "uninstall-relay: kept $1: it was not written by the installer" >&2
  fi
}

systemctl --user disable --now "$UNIT_NAME" 2>/dev/null || true
remove_ours "$unit_target"
remove_ours "$desktop_target"
remove_ours "$open_target"
rm -f "$binary_target" "$icon_dir/icon.png"
rmdir "$icon_dir" 2>/dev/null || true
systemctl --user daemon-reload
if command -v update-desktop-database >/dev/null; then
  update-desktop-database "$(dirname "$desktop_target")" || true
fi
echo "removed $UNIT_NAME and the launcher $desktop_target"
