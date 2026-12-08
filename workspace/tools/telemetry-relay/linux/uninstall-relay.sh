#!/usr/bin/env bash
# Removes what linux/install-relay.sh wrote. It keeps the queues and the dead letters
# (~/.local/state/telemetry-relay) and the configuration of the custom layer.
set -euo pipefail

readonly MARKER="Installed by telemetry-relay"
readonly UNIT_NAME="telemetry-relay.service"

config_home="${XDG_CONFIG_HOME:-$HOME/.config}"
binary_target="$HOME/.local/bin/telemetry-relay"
unit_target="$config_home/systemd/user/$UNIT_NAME"

systemctl --user disable --now "$UNIT_NAME" 2>/dev/null || true
if [[ -e "$unit_target" ]]; then
  if grep -qF "$MARKER" "$unit_target"; then
    rm -f "$unit_target"
  else
    echo "uninstall-relay: kept $unit_target: it was not written by the installer" >&2
  fi
fi
rm -f "$binary_target"
systemctl --user daemon-reload
echo "removed $UNIT_NAME"
