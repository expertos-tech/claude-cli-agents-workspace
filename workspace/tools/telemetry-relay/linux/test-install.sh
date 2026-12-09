#!/usr/bin/env bash
# Tests linux/install-relay.sh and linux/uninstall-relay.sh with a temporary HOME, XDG folders and workspace, a
# fake built binary, and stub systemctl and update-desktop-database on a PATH of their own: nothing of the session,
# the real systemd or the desktop is touched.
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
bash_path="$(command -v bash)"
env_path="$(command -v env)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

readonly MARKER="Installed by telemetry-relay"
failures=0

# Records a failure without stopping the other scenarios.
fail() {
  echo "FAIL: $1" >&2
  failures=$((failures + 1))
}

# Writes a stub that appends its arguments to $tmp/<name>.log and succeeds.
write_stub() {
  local name="$1"
  {
    echo "#!$bash_path"
    echo "echo \"\$*\" >>\"$tmp/$name.log\""
  } >"$tmp/bin/$name"
  chmod 0755 "$tmp/bin/$name"
}

# Builds a fresh scenario: the PATH with the tools the scripts use and the stubs, a HOME with its XDG folders, a
# workspace (the folder given, under $tmp) with a destinations file, and the fake binary.
setup() {
  local workspace_name="${1:-workspace}"
  rm -rf "${tmp:?}"/*
  mkdir -p "$tmp/bin"
  local tool
  for tool in bash perl install grep mkdir chmod dirname rm rmdir; do
    ln -s "$(command -v "$tool")" "$tmp/bin/$tool"
  done
  write_stub systemctl
  write_stub update-desktop-database
  home="$tmp/home"
  config_home="$tmp/config"
  data_home="$tmp/data"
  cache_home="$tmp/cache"
  workspace="$tmp/$workspace_name"
  mkdir -p "$home" "$config_home" "$data_home" "$cache_home" "$workspace/custom/config/telemetry-relay"
  echo '{"destinations": []}' >"$workspace/custom/config/telemetry-relay/destinations.json"
  binary="$cache_home/telemetry-relay/bin/telemetry-relay"
  mkdir -p "$(dirname "$binary")"
  printf '#!/bin/sh\necho fake relay\n' >"$binary"
  chmod 0755 "$binary"
  unit="$config_home/systemd/user/telemetry-relay.service"
  open_script="$home/.local/bin/telemetry-relay-open"
  desktop="$data_home/applications/telemetry-relay.desktop"
  icon="$data_home/telemetry-relay/icon.png"
  binary_target="$home/.local/bin/telemetry-relay"
}

# Runs a script of linux/ with only the scenario's environment; its status is in $status.
run_script() {
  status=0
  "$env_path" -i PATH="$tmp/bin" HOME="$home" XDG_CONFIG_HOME="$config_home" XDG_DATA_HOME="$data_home" \
    XDG_CACHE_HOME="$cache_home" RELAY_WORKSPACE="$workspace" RELAY_BINARY="$binary" \
    "$bash_path" "$script_dir/$1" >"$tmp/out" 2>&1 || status=$?
}

# Prints a stub's log, empty when it was not called.
called() {
  cat "$tmp/$1.log" 2>/dev/null || true
}

# Lists the files under HOME and the XDG config and data folders: what an install writes.
written() {
  find "$home" "$config_home" "$data_home" -type f 2>/dev/null
}

# Fails unless the file holds the line.
has_line() {
  grep -qxF "$2" "$1" || fail "$3: $1 lacks the line '$2'"
}

# Install: every file written, every placeholder filled with the right path, the unit enabled and restarted.
setup
run_script install-relay.sh
[[ "$status" == 0 ]] || fail "install: exit $status: $(cat "$tmp/out")"
cmp -s "$binary" "$binary_target" || fail "install: the binary was not installed"
[[ -x "$binary_target" ]] || fail "install: the binary is not executable"
[[ -f "$icon" ]] || fail "install: no icon"
destinations="$workspace/custom/config/telemetry-relay/destinations.json"
env_file="$workspace/custom/env/telemetry-relay.env"
has_line "$unit" "Environment=\"RELAY_DESTINATIONS_FILE=$destinations\"" "unit"
has_line "$unit" "EnvironmentFile=-$env_file" "unit"
has_line "$open_script" "readonly ENV_FILE='$env_file'" "open script"
has_line "$open_script" "readonly ICON_PATH='$icon'" "open script"
has_line "$desktop" "Exec=\"$open_script\"" "desktop"
has_line "$desktop" "Icon=$icon" "desktop"
[[ -x "$open_script" ]] || fail "install: the open script is not executable"
for file in "$unit" "$open_script" "$desktop"; do
  [[ -f "$file" ]] || continue
  grep -qF "$MARKER" "$file" || fail "install: $file lacks the marker"
  ! grep -qE '@[A-Z_]+@' "$file" || fail "install: a placeholder was left in $file"
done
log="$(called systemctl)"
for call in "--user daemon-reload" "--user enable telemetry-relay.service" "--user restart telemetry-relay.service"; do
  grep -qxF -- "$call" <<<"$log" || fail "install: systemctl not called as '$call' (calls: $log)"
done
[[ "$(called update-desktop-database)" == "$data_home/applications" ]] ||
  fail "install: update-desktop-database called as '$(called update-desktop-database)'"

# Install again: safe, the files it wrote are overwritten.
run_script install-relay.sh
[[ "$status" == 0 ]] || fail "reinstall: exit $status: $(cat "$tmp/out")"

# Uninstall: the files with the marker go, one without it is kept, and the unit is disabled and stopped.
printf '[Desktop Entry]\nName=Someone else\n' >"$desktop"
rm -f "$tmp/systemctl.log"
run_script uninstall-relay.sh
[[ "$status" == 0 ]] || fail "uninstall: exit $status: $(cat "$tmp/out")"
for file in "$unit" "$open_script" "$binary_target" "$icon"; do
  [[ ! -e "$file" ]] || fail "uninstall: $file was kept"
done
[[ "$(cat "$desktop" 2>/dev/null)" == $'[Desktop Entry]\nName=Someone else' ]] ||
  fail "uninstall: the file without the marker was removed or changed"
grep -qF "kept $desktop" "$tmp/out" || fail "uninstall: the kept file was not named"
grep -qxF -- "--user disable --now telemetry-relay.service" <<<"$(called systemctl)" ||
  fail "uninstall: systemctl not called to disable (calls: $(called systemctl))"
[[ -f "$destinations" ]] || fail "uninstall: the destinations file was removed"

# A unit, open script or launcher without the marker is refused and kept as it was.
for target in unit open_script desktop; do
  setup
  file="${!target}"
  mkdir -p "$(dirname "$file")"
  echo "written by someone else" >"$file"
  run_script install-relay.sh
  [[ "$status" != 0 ]] || fail "foreign $target: the install did not refuse"
  grep -qF "refusing to overwrite $file" "$tmp/out" || fail "foreign $target: message '$(cat "$tmp/out")'"
  [[ "$(cat "$file")" == "written by someone else" ]] || fail "foreign $target: the file was changed"
  [[ ! -e "$binary_target" ]] || fail "foreign $target: the binary was installed"
  ! grep -q -- 'enable\|restart' "$tmp/systemctl.log" 2>/dev/null || fail "foreign $target: the unit was enabled"
done

# A workspace path with a forbidden character is refused before anything is written. The quotes keep each name
# literal.
# shellcheck disable=SC2016
for name in "work space" "work%h" 'work$x' "work'q" 'work"q' 'work`q' 'work\q'; do
  setup "$name"
  run_script install-relay.sh
  [[ "$status" != 0 ]] || fail "path '$name': the install did not refuse"
  grep -qF "holds a space" "$tmp/out" || fail "path '$name': message '$(cat "$tmp/out")'"
  [[ -z "$(written)" ]] || fail "path '$name': files were written: $(written)"
  [[ -z "$(called systemctl)" ]] || fail "path '$name': systemctl was called: $(called systemctl)"
done

# No destinations file: refused, nothing written.
setup
rm -f "$workspace/custom/config/telemetry-relay/destinations.json"
run_script install-relay.sh
[[ "$status" != 0 ]] || fail "no destinations: the install did not refuse"
grep -qF "destinations.json does not exist" "$tmp/out" || fail "no destinations: message '$(cat "$tmp/out")'"
[[ -z "$(written)" ]] || fail "no destinations: files were written: $(written)"
! grep -q -- 'enable\|restart' "$tmp/systemctl.log" 2>/dev/null || fail "no destinations: the unit was enabled"

if ((failures > 0)); then
  echo "test-install: $failures failure(s)" >&2
  exit 1
fi
echo "test-install: ok"
