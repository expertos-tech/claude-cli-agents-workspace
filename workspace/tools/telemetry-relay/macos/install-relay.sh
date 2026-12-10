#!/usr/bin/env bash
# Installs the built binary, signed with a stable identifier, the LaunchAgent and the launcher app of the screen for
# the current user on macOS, then loads the LaunchAgent, which starts the service now and at every login. Safe to
# repeat. It refuses to overwrite a LaunchAgent or an app it did not write. Runs with the bash 3.2 of macOS.
set -euo pipefail

readonly MARKER="Installed by telemetry-relay"
readonly LABEL="com.aiworkspace.telemetry-relay"
readonly DEFAULT_LISTEN="127.0.0.1:24319"
readonly ICON_SIZES="16 32 128 256 512"

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
tool_dir="$(dirname "$script_dir")"
cache_home="${XDG_CACHE_HOME:-$HOME/.cache}"

# The workspace that holds this tool (tools/telemetry-relay), whose custom layer holds the configuration.
workspace="${RELAY_WORKSPACE:-$(cd "$tool_dir/../.." && pwd)}"
binary_source="${RELAY_BINARY:-$cache_home/telemetry-relay/bin/telemetry-relay}"
destinations_file="$workspace/custom/config/telemetry-relay/destinations.json"
env_file="$workspace/custom/env/telemetry-relay.env"
binary_target="$HOME/.local/bin/telemetry-relay"
plist_target="$HOME/Library/LaunchAgents/$LABEL.plist"
log_file="$HOME/Library/Logs/telemetry-relay.log"
app_target="$HOME/Applications/Telemetry Relay.app"
app_marker="$app_target/Contents/Resources/installed-by-telemetry-relay"
icon_source="$tool_dir/internal/screen/static/icon.png"
# lsregister is not on PATH; the tests name a fake of their own.
lsregister="${RELAY_LSREGISTER:-/System/Library/Frameworks/CoreServices.framework/Versions/A/Frameworks/LaunchServices.framework/Versions/A/Support/lsregister}"

# Stops the script with a message on stderr.
die() {
  echo "install-relay: $1" >&2
  exit 1
}

# Checks what the install needs before anything changes on disk.
check_prerequisites() {
  [[ -x "$binary_source" ]] || die "$binary_source does not exist: run make build first"
  [[ -f "$destinations_file" ]] ||
    die "$destinations_file does not exist: copy $tool_dir/destinations.example.json there and list your destinations"
  [[ -f "$icon_source" ]] || die "$icon_source does not exist"
  local tool
  for tool in launchctl codesign osacompile sips iconutil plutil; do
    command -v "$tool" >/dev/null || die "$tool not found: this installer is for macOS"
  done
  [[ -x "$lsregister" ]] || die "lsregister not found at $lsregister"
  if [[ -e "$plist_target" ]] && ! grep -qF "$MARKER" "$plist_target"; then
    die "refusing to overwrite $plist_target: it was not written by this installer"
  fi
  if [[ -e "$app_target" && ! -f "$app_marker" ]]; then
    die "refusing to overwrite $app_target: it was not written by this installer"
  fi
}

# Prints the screen's address: RELAY_UI_LISTEN of the env file when it is a loopback address with a port, else the
# default. The file is read, never run: it holds the credentials.
read_listen() {
  local value=""
  if [[ -r "$env_file" ]]; then
    value="$(sed -n 's/^[[:space:]]*RELAY_UI_LISTEN[[:space:]]*=[[:space:]]*//p' "$env_file" | tail -n 1)"
  fi
  value="${value%$'\r'}"
  value="${value%"${value##*[![:space:]]}"}"
  value="${value#[\"\']}"
  value="${value%[\"\']}"
  if [[ "$value" =~ ^127\.0\.0\.1:[0-9]{1,5}$ ]]; then
    echo "$value"
  else
    echo "$DEFAULT_LISTEN"
  fi
}

# Copies the binary beside the old one and moves it in place, so a running service keeps its own file, then signs it
# ad hoc with a stable identifier: the Local Network permission granted to it survives a reinstall.
install_binary() {
  mkdir -p "$(dirname "$binary_target")"
  cp "$binary_source" "$binary_target.new"
  chmod 0755 "$binary_target.new"
  mv -f "$binary_target.new" "$binary_target"
  codesign -f -s - --identifier "$LABEL" "$binary_target"
}

# Writes the LaunchAgent with the paths of this workspace, XML-escaped, and checks it.
write_plist() {
  mkdir -p "$(dirname "$plist_target")" "$(dirname "$log_file")"
  BINARY="$binary_target" DESTINATIONS_FILE="$destinations_file" ENV_FILE="$env_file" LOG_FILE="$log_file" perl -pe '
    sub esc { my $v = shift; $v =~ s/&/&amp;/g; $v =~ s/</&lt;/g; $v =~ s/>/&gt;/g; $v =~ s/"/&quot;/g; return $v }
    s/\@(BINARY|DESTINATIONS_FILE|ENV_FILE|LOG_FILE)\@/esc($ENV{$1})/ge' \
    "$script_dir/$LABEL.plist" >"$plist_target"
  chmod 0644 "$plist_target"
  plutil -lint "$plist_target" >/dev/null || die "$plist_target is not a valid property list"
}

# Builds the launcher app from the AppleScript, with the relay's icon, signs it and registers it, so Spotlight and
# Launchpad list it.
build_app() {
  local work iconset size
  work="$(mktemp -d)"
  # The folder is created right above; the trap removes it on any exit.
  # shellcheck disable=SC2064
  trap "rm -rf '$work'" EXIT
  UI_ADDRESS="$(read_listen)" perl -pe 's/\@UI_ADDRESS\@/$ENV{UI_ADDRESS}/g' \
    "$script_dir/telemetry-relay-open.applescript" >"$work/open.applescript"
  rm -rf "$app_target"
  mkdir -p "$(dirname "$app_target")"
  osacompile -o "$app_target" "$work/open.applescript"
  iconset="$work/applet.iconset"
  mkdir -p "$iconset"
  for size in $ICON_SIZES; do
    sips -z "$size" "$size" "$icon_source" --out "$iconset/icon_${size}x${size}.png" >/dev/null
    sips -z "$((size * 2))" "$((size * 2))" "$icon_source" --out "$iconset/icon_${size}x${size}@2x.png" >/dev/null
  done
  iconutil -c icns -o "$app_target/Contents/Resources/applet.icns" "$iconset"
  # Without these, macOS shows the default icon of an applet instead of applet.icns.
  plutil -remove CFBundleIconName "$app_target/Contents/Info.plist" >/dev/null 2>&1 || true
  rm -f "$app_target/Contents/Resources/Assets.car"
  echo "$MARKER (macos/install-relay.sh); a reinstall overwrites this app." >"$app_marker"
  codesign -f -s - "$app_target"
  "$lsregister" -f "$app_target"
}

# Loads the LaunchAgent again with the new binary and plist: it starts now and at every login.
activate_service() {
  local uid
  uid="$(id -u)"
  launchctl bootout "gui/$uid/$LABEL" >/dev/null 2>&1 || true
  launchctl enable "gui/$uid/$LABEL"
  launchctl bootstrap "gui/$uid" "$plist_target"
}

check_prerequisites
install_binary
write_plist
build_app
activate_service
echo "installed $LABEL, reading $destinations_file and $env_file, and the app $app_target"
echo "after changing them: launchctl kickstart -k gui/\$(id -u)/$LABEL"
