#!/usr/bin/env bash
# Installed by telemetry-relay (linux/install-relay.sh); a reinstall overwrites this file.
# The launcher of the telemetry relay: with the service running it opens the screen in the browser; stopped, it
# shows a notification with the command that starts it. It never starts the service itself.
set -euo pipefail

readonly UNIT_NAME="telemetry-relay.service"
readonly DEFAULT_LISTEN="127.0.0.1:24319"
readonly TITLE="Telemetry relay is stopped"
readonly BODY="Start it in a terminal: systemctl --user start telemetry-relay"
# Filled in by the installer: the env file of the custom layer, and the icon.
readonly ENV_FILE='@ENV_FILE@'
readonly ICON_PATH='@ICON_PATH@'

# Prints the screen's address: RELAY_UI_LISTEN of the env file when it is a loopback address with a port, else
# the default. The file is read, never run: it holds the credentials.
read_listen() {
  local value=""
  if [[ -r "$ENV_FILE" ]]; then
    value="$(sed -n 's/^[[:space:]]*RELAY_UI_LISTEN=//p' "$ENV_FILE" | tail -n 1)"
  fi
  value="${value%$'\r'}"
  value="${value#[\"\']}"
  value="${value%[\"\']}"
  if [[ "$value" =~ ^127\.0\.0\.1:[0-9]{1,5}$ ]]; then
    echo "$value"
  else
    echo "$DEFAULT_LISTEN"
  fi
}

# Shows the standard notification of the desktop: notify-send, else the notification service over D-Bus, else
# stderr.
notify_stopped() {
  if command -v notify-send >/dev/null; then
    notify-send --app-name="Telemetry relay" --icon="$ICON_PATH" "$TITLE" "$BODY"
  elif command -v gdbus >/dev/null; then
    gdbus call --session --dest org.freedesktop.Notifications \
      --object-path /org/freedesktop/Notifications \
      --method org.freedesktop.Notifications.Notify \
      "Telemetry relay" 0 "$ICON_PATH" "$TITLE" "$BODY" "[]" "{}" 10000 >/dev/null
  else
    echo "$TITLE. $BODY" >&2
    return 1
  fi
}

if systemctl --user is-active --quiet "$UNIT_NAME" 2>/dev/null; then
  exec xdg-open "http://$(read_listen)/"
fi
notify_stopped
