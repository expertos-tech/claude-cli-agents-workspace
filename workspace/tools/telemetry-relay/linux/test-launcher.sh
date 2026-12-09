#!/usr/bin/env bash
# Tests linux/telemetry-relay-open.sh, filled in as the installer does, with stub systemctl, xdg-open,
# notify-send and gdbus on a PATH of their own and a temporary env file: nothing of the session is touched.
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
bash_path="$(command -v bash)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

failures=0

# Records a failure without stopping the other scenarios.
fail() {
  echo "FAIL: $1" >&2
  failures=$((failures + 1))
}

# Writes a stub that appends its arguments to $tmp/<name>.log; systemctl answers active when $tmp/active exists.
write_stub() {
  local name="$1"
  {
    echo "#!$bash_path"
    echo "echo \"\$*\" >>\"$tmp/$name.log\""
    if [[ "$name" == "systemctl" ]]; then
      echo "[[ -e \"$tmp/active\" ]] || exit 3"
    fi
  } >"$tmp/bin/$name"
  chmod 0755 "$tmp/bin/$name"
}

# Builds the PATH of a scenario: the tools the script reads with, and the stubs asked for.
setup() {
  rm -rf "$tmp/bin" "$tmp"/*.log "$tmp/active" "$tmp/relay.env"
  mkdir -p "$tmp/bin"
  local tool
  for tool in bash sed tail; do
    ln -s "$(command -v "$tool")" "$tmp/bin/$tool"
  done
  for tool in "$@"; do
    write_stub "$tool"
  done
}

# Runs the filled script with only the scenario's PATH.
launch() {
  PATH="$tmp/bin" "$bash_path" "$tmp/telemetry-relay-open" >"$tmp/out" 2>&1 || true
}

# Prints a stub's log, empty when it was not called.
called() {
  cat "$tmp/$1.log" 2>/dev/null || true
}

# The script as the installer writes it.
ENV_FILE="$tmp/relay.env" ICON_PATH="$tmp/icon.png" perl -pe \
  's/\@ENV_FILE\@/$ENV{ENV_FILE}/g; s/\@ICON_PATH\@/$ENV{ICON_PATH}/g' \
  "$script_dir/telemetry-relay-open.sh" >"$tmp/telemetry-relay-open"
grep -q '@ENV_FILE@\|@ICON_PATH@' "$tmp/telemetry-relay-open" && fail "a placeholder was left unfilled"

# Running, no env file: the default address opens.
setup systemctl xdg-open notify-send
touch "$tmp/active"
launch
[[ "$(called systemctl)" == "--user is-active --quiet telemetry-relay.service" ]] ||
  fail "running: systemctl called as '$(called systemctl)'"
[[ "$(called xdg-open)" == "http://127.0.0.1:24319/" ]] || fail "running: opened '$(called xdg-open)'"
[[ -z "$(called notify-send)" ]] || fail "running: a notification was shown"

# Running, RELAY_UI_LISTEN set (the last one wins, quotes allowed): that address opens.
setup systemctl xdg-open notify-send
touch "$tmp/active"
printf 'BACKUP_OTLP_TOKEN=x\nRELAY_UI_LISTEN=127.0.0.1:25000\nRELAY_UI_LISTEN="127.0.0.1:25001"\n' >"$tmp/relay.env"
launch
[[ "$(called xdg-open)" == "http://127.0.0.1:25001/" ]] || fail "custom listen: opened '$(called xdg-open)'"

# Running, an invalid RELAY_UI_LISTEN: the default address opens, never the invalid one.
for invalid in "0.0.0.0:25000" "evil.example:24319" "127.0.0.1:25000/x" "127.0.0.1" '$(touch pwned)'; do
  setup systemctl xdg-open notify-send
  touch "$tmp/active"
  printf 'RELAY_UI_LISTEN=%s\n' "$invalid" >"$tmp/relay.env"
  launch
  [[ "$(called xdg-open)" == "http://127.0.0.1:24319/" ]] ||
    fail "invalid listen '$invalid': opened '$(called xdg-open)'"
done
[[ ! -e pwned && ! -e "$tmp/pwned" ]] || fail "the env file was run"

# Stopped: a notification with the command, and no browser.
setup systemctl xdg-open notify-send
launch
notification="$(called notify-send)"
[[ "$notification" == *"Telemetry relay is stopped"* ]] || fail "stopped: notification '$notification'"
[[ "$notification" == *"systemctl --user start telemetry-relay"* ]] || fail "stopped: no command in '$notification'"
[[ "$notification" == *"$tmp/icon.png"* ]] || fail "stopped: no icon in '$notification'"
[[ -z "$(called xdg-open)" ]] || fail "stopped: the browser was opened"
[[ ! -e "$tmp/systemctl.log" ]] || ! grep -q 'start' "$tmp/systemctl.log" || fail "stopped: the service was started"

# Stopped, no notify-send: the notification goes over D-Bus.
setup systemctl xdg-open gdbus
launch
notification="$(called gdbus)"
[[ "$notification" == *"org.freedesktop.Notifications.Notify"* ]] || fail "gdbus: call '$notification'"
[[ "$notification" == *"Telemetry relay is stopped"*"systemctl --user start telemetry-relay"* ]] ||
  fail "gdbus: text '$notification'"
[[ -z "$(called xdg-open)" ]] || fail "gdbus: the browser was opened"

# Stopped, no systemctl at all: still the notification.
setup xdg-open notify-send
launch
[[ "$(called notify-send)" == *"Telemetry relay is stopped"* ]] || fail "no systemctl: no notification"
[[ -z "$(called xdg-open)" ]] || fail "no systemctl: the browser was opened"

if ((failures > 0)); then
  echo "test-launcher: $failures failure(s)" >&2
  exit 1
fi
echo "test-launcher: ok"
