#!/usr/bin/env bash
# Removes what macos/install-relay.sh wrote: the LaunchAgent, the binary and the launcher app. It keeps the queues and
# the dead letters (~/.local/state/telemetry-relay), the configuration of the custom layer and the log
# (~/Library/Logs/telemetry-relay.log). Runs with the bash 3.2 of macOS.
set -euo pipefail

readonly MARKER="Installed by telemetry-relay"
readonly LABEL="com.aiworkspace.telemetry-relay"

binary_target="$HOME/.local/bin/telemetry-relay"
plist_target="$HOME/Library/LaunchAgents/$LABEL.plist"
app_target="$HOME/Applications/Telemetry Relay.app"
app_marker="$app_target/Contents/Resources/installed-by-telemetry-relay"
lsregister="${RELAY_LSREGISTER:-/System/Library/Frameworks/CoreServices.framework/Versions/A/Frameworks/LaunchServices.framework/Versions/A/Support/lsregister}"

launchctl bootout "gui/$(id -u)/$LABEL" >/dev/null 2>&1 || true
if [[ -e "$app_target" ]]; then
  if [[ -f "$app_marker" ]]; then
    if [[ -x "$lsregister" ]]; then
      "$lsregister" -u "$app_target" >/dev/null 2>&1 || true
    fi
    rm -rf "$app_target"
  else
    echo "uninstall-relay: kept $app_target: it was not written by the installer" >&2
  fi
fi
if [[ -e "$plist_target" ]]; then
  if grep -qF "$MARKER" "$plist_target"; then
    rm -f "$plist_target"
  else
    echo "uninstall-relay: kept $plist_target: it was not written by the installer" >&2
  fi
fi
rm -f "$binary_target"
echo "removed $LABEL and the app $app_target"
