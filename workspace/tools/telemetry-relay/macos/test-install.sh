#!/usr/bin/env bash
# Tests macos/install-relay.sh, macos/uninstall-relay.sh and the platform choice of the Makefile, on Linux or macOS,
# with a temporary HOME and workspace, a fake built binary, and fake launchctl, codesign, osacompile, sips, iconutil,
# plutil and lsregister that record their calls: nothing of the session, launchd or the system is touched.
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
tool_dir="$(dirname "$script_dir")"
bash_path="$(command -v bash)"
env_path="$(command -v env)"
cksum_path="$(command -v cksum)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

readonly MARKER="Installed by telemetry-relay"
readonly LABEL="com.aiworkspace.telemetry-relay"
readonly FAKES="launchctl codesign osacompile sips iconutil plutil"
uid="$(id -u)"
failures=0

# Records a failure without stopping the other scenarios.
fail() {
  echo "FAIL: $1" >&2
  failures=$((failures + 1))
}

# Writes a fake that appends its arguments to $tmp/log/<name>.log, then runs the extra lines given.
write_fake() {
  local name="$1" path="$2" extra="${3:-}"
  {
    echo "#!$bash_path"
    echo "echo \"\$*\" >>\"$tmp/log/$name.log\""
    echo "echo \"$name \$*\" >>\"$tmp/log/all.log\""
    printf '%s\n' "$extra"
  } >"$path"
  chmod 0755 "$path"
}

# Builds a fresh scenario: the PATH with the tools the scripts use and the fakes, a HOME, a workspace (the folder
# given, under $tmp) with a destinations file and an env file, and the fake binary.
setup() {
  local workspace_name="${1:-workspace}"
  rm -rf "${tmp:?}"/*
  mkdir -p "$tmp/bin" "$tmp/log"
  local tool
  for tool in bash perl grep sed tail mkdir chmod dirname rm cp mv id mktemp cat; do
    ln -s "$(command -v "$tool")" "$tmp/bin/$tool"
  done
  # launchctl bootout fails when $tmp/fail-bootout exists (the service is not loaded), bootstrap when
  # $tmp/fail-bootstrap does.
  write_fake launchctl "$tmp/bin/launchctl" "[[ \"\$1\" != bootout || ! -e \"$tmp/fail-bootout\" ]] || exit 1
[[ \"\$1\" != bootstrap || ! -e \"$tmp/fail-bootstrap\" ]] || { echo 'Bootstrap failed: 5' >&2; exit 5; }"
  # codesign also records the content of the file it signs: the binary must be in place first.
  write_fake codesign "$tmp/bin/codesign" "[[ ! -f \"\${@: -1}\" ]] || $cksum_path <\"\${@: -1}\" >>\"$tmp/log/signed.log\""
  write_fake plutil "$tmp/bin/plutil"
  # osacompile -o <app> <script>: keeps the script and writes the skeleton of an applet bundle.
  write_fake osacompile "$tmp/bin/osacompile" "cp \"\$3\" \"$tmp/compiled.applescript\"
mkdir -p \"\$2/Contents/Resources\"
echo '<plist><dict><key>CFBundleIconName</key></dict></plist>' >\"\$2/Contents/Info.plist\"
echo assets >\"\$2/Contents/Resources/Assets.car\"
echo icon >\"\$2/Contents/Resources/applet.icns\""
  # sips ... --out <file> and iconutil ... -o <file> <iconset>: write their output file.
  write_fake sips "$tmp/bin/sips" "echo png >\"\${@: -1}\""
  write_fake iconutil "$tmp/bin/iconutil" "echo icns >\"\$4\""
  # lsregister fails when $tmp/fail-lsregister exists.
  write_fake lsregister "$tmp/lsregister" "[[ ! -e \"$tmp/fail-lsregister\" ]]"
  home="$tmp/home"
  workspace="$tmp/$workspace_name"
  mkdir -p "$home" "$workspace/custom/config/telemetry-relay" "$workspace/custom/env"
  destinations="$workspace/custom/config/telemetry-relay/destinations.json"
  env_file="$workspace/custom/env/telemetry-relay.env"
  echo '{"destinations": []}' >"$destinations"
  printf '%s\n' "BACKUP_OTLP_TOKEN=test-token-value" "RELAY_PLAINTEXT_NETWORKS=192.168.0.112/32" \
    "RELAY_UI_LISTEN=\"127.0.0.1:25319\"" >"$env_file"
  binary="$tmp/cache/telemetry-relay/bin/telemetry-relay"
  mkdir -p "$(dirname "$binary")"
  printf '#!/bin/sh\necho fake relay\n' >"$binary"
  chmod 0755 "$binary"
  binary_target="$home/.local/bin/telemetry-relay"
  plist="$home/Library/LaunchAgents/$LABEL.plist"
  app="$home/Applications/Telemetry Relay.app"
  log_file="$home/Library/Logs/telemetry-relay.log"
}

# Runs a script of macos/ with only the scenario's environment; its status is in $status.
run_script() {
  status=0
  "$env_path" -i PATH="$tmp/bin" HOME="$home" RELAY_WORKSPACE="$workspace" RELAY_BINARY="$binary" \
    RELAY_LSREGISTER="$tmp/lsregister" "$bash_path" "$script_dir/$1" >"$tmp/out" 2>&1 || status=$?
}

# Prints a fake's log, empty when it was not called.
called() {
  cat "$tmp/log/$1.log" 2>/dev/null || true
}

# Lists the files under HOME: what an install writes.
written() {
  find "$home" -type f 2>/dev/null
}

# Fails unless the file holds the text.
has() {
  grep -qF -- "$2" "$1" 2>/dev/null || fail "$3: $1 lacks '$2'"
}

# Fails unless the line after <key>$2</key> of the plist is $3, trimmed.
key_value() {
  local got
  got="$(grep -A1 -F "<key>$2</key>" "$1" 2>/dev/null | tail -n 1 | sed 's/^[[:space:]]*//; s/[[:space:]]*$//' || true)"
  [[ "$got" == "$3" ]] || fail "$4: <key>$2</key> holds '$got', want '$3'"
}

# Prints the permissions of a file as ls shows them (-rw-r--r--): portable to Linux and macOS.
mode() {
  # stat -c is GNU-only and stat -f BSD-only; ls -ld reads the same on both.
  # shellcheck disable=SC2012
  ls -ld "$1" 2>/dev/null | cut -c1-10 || true
}

# Prints the line number of the first call of the log of all calls that is exactly $1, or nothing.
call_line() {
  grep -nxF -- "$1" "$tmp/log/all.log" 2>/dev/null | head -n 1 | cut -d: -f1 || true
}

# Fails when the file holds the text.
lacks() {
  ! grep -qF -- "$2" "$1" 2>/dev/null || fail "$3: $1 holds '$2'"
}

# Make: the installer of the system, chosen by uname -s; another system stops before any build or installer.
if command -v make >/dev/null; then
  for case in "Darwin install macos/install-relay.sh" "Darwin uninstall macos/uninstall-relay.sh" \
    "Linux install linux/install-relay.sh" "Linux uninstall linux/uninstall-relay.sh"; do
    read -r system target script <<<"$case"
    out="$(make -s -n -C "$tool_dir" "$target" UNAME_S="$system" 2>&1)" || fail "make $target on $system: $out"
    grep -qF "bash $script" <<<"$out" || fail "make $target on $system does not run $script: $out"
  done
  for target in install uninstall; do
    if out="$(make -s -n -C "$tool_dir" "$target" UNAME_S=FreeBSD 2>&1)"; then
      fail "make $target on FreeBSD did not refuse: $out"
    fi
    grep -qF "FreeBSD" <<<"$out" || fail "make $target on FreeBSD: message '$out'"
    ! grep -qE 'install-relay|uninstall-relay|go build' <<<"$out" || fail "make $target on FreeBSD ran: $out"
  done
else
  echo "test-install: make not found, the Makefile scenario skipped" >&2
fi

# Install: the signed binary, the LaunchAgent with only the two paths in its environment, the app, then the load.
setup
touch "$tmp/fail-bootout"
run_script install-relay.sh
[[ "$status" == 0 ]] || fail "install: exit $status: $(cat "$tmp/out")"
cmp -s "$binary" "$binary_target" || fail "install: the binary was not installed"
[[ "$(mode "$binary_target")" == "-rwxr-xr-x" && ! -e "$binary_target.new" ]] ||
  fail "install: the binary is $(mode "$binary_target"), want -rwxr-xr-x, or .new left"
[[ "$(called codesign | head -n 1)" == "-f -s - --identifier $LABEL $binary_target" ]] ||
  fail "install: the binary was not signed with its identifier: $(called codesign)"
[[ "$(head -n 1 "$tmp/log/signed.log" 2>/dev/null)" == "$(cksum <"$binary")" ]] ||
  fail "install: codesign did not sign the copied binary: it ran before the copy"
[[ "$(mode "$plist")" == "-rw-r--r--" ]] || fail "install: the plist is $(mode "$plist"), want -rw-r--r--"
key_value "$plist" Label "<string>$LABEL</string>" "install"
key_value "$plist" RunAtLoad "<true/>" "install"
key_value "$plist" KeepAlive "<dict>" "install"
key_value "$plist" SuccessfulExit "<false/>" "install"
key_value "$plist" ThrottleInterval "<integer>5</integer>" "install"
key_value "$plist" StandardOutPath "<string>$log_file</string>" "install"
key_value "$plist" StandardErrorPath "<string>$log_file</string>" "install"
key_value "$plist" ProgramArguments "<array>" "install"
[[ "$(grep -c '<string>' "$plist" 2>/dev/null || true)" == 6 ]] || fail "install: the plist holds other strings than the expected six"
for text in "<!-- $MARKER" "<string>$LABEL</string>" "<string>$binary_target</string>" \
  "<key>RELAY_DESTINATIONS_FILE</key>" "<string>$destinations</string>" "<key>RELAY_ENV_FILE</key>" \
  "<string>$env_file</string>" "<key>RunAtLoad</key>" "<key>SuccessfulExit</key>" "<integer>5</integer>" \
  "<string>$log_file</string>"; do
  has "$plist" "$text" "install"
done
for text in "test-token-value" "BACKUP_OTLP_TOKEN" "RELAY_PLAINTEXT_NETWORKS" "RELAY_UI_LISTEN" "@"; do
  lacks "$plist" "$text" "install"
done
[[ "$(grep -c '<key>RELAY_' "$plist")" == 2 ]] || fail "install: the environment holds more than the two paths"
grep -qxF -- "-lint $plist" <<<"$(called plutil)" || fail "install: the plist was not linted: $(called plutil)"
[[ "$(called launchctl)" == "bootout gui/$uid/$LABEL"$'\n'"enable gui/$uid/$LABEL"$'\n'"bootstrap gui/$uid $plist" ]] ||
  fail "install: launchctl calls: $(called launchctl)"
grep -qF "launchctl kickstart -k gui/\$(id -u)/$LABEL" "$tmp/out" || fail "install: no restart command printed"

# The app: the launcher script, its icon, its marker, signed and registered.
compiled="$tmp/compiled.applescript"
[[ "$(called osacompile)" == "-o $app "*"/open.applescript" ]] || fail "install: osacompile called as $(called osacompile)"
for text in "property serviceLabel : \"$LABEL\"" "http://127.0.0.1:25319/" "state = running" "open location" \
  "do shell script \"/bin/launchctl print gui/\$(/usr/bin/id -u)/\" & serviceLabel" \
  "display notification" "launchctl bootstrap gui/\$(id -u) ~/Library/LaunchAgents/$LABEL.plist"; do
  has "$compiled" "$text" "app"
done
! grep -qiE 'set running to|@[A-Z_]+@' "$compiled" || fail "app: a variable named running, or a placeholder left"
[[ "$(called sips | wc -l | tr -d ' ')" == 10 ]] || fail "app: sips calls: $(called sips)"
has "$tmp/log/sips.log" "-z 1024 1024 $tool_dir/internal/screen/static/icon.png --out" "app"
[[ "$(called iconutil)" == "-c icns -o $app/Contents/Resources/applet.icns "*"/applet.iconset" ]] ||
  fail "app: iconutil called as $(called iconutil)"
grep -qxF -- "-remove CFBundleIconName $app/Contents/Info.plist" <<<"$(called plutil)" ||
  fail "app: CFBundleIconName not removed: $(called plutil)"
[[ ! -e "$app/Contents/Resources/Assets.car" ]] || fail "app: Assets.car was kept"
has "$app/Contents/Resources/installed-by-telemetry-relay" "$MARKER" "app"
[[ "$(called codesign | tail -n 1)" == "-f -s - $app" ]] || fail "app: not signed: $(called codesign)"
[[ "$(called lsregister)" == "-f $app" ]] || fail "app: not registered: $(called lsregister)"
signed_app="$(call_line "codesign -f -s - $app")"
registered="$(call_line "lsregister -f $app")"
bootout="$(call_line "launchctl bootout gui/$uid/$LABEL")"
[[ -n "$signed_app" && -n "$registered" && -n "$bootout" && "$signed_app" -lt "$registered" &&
  "$registered" -lt "$bootout" ]] || fail "app: not signed, then registered, before the load: $(cat "$tmp/log/all.log")"

# Install again: safe, the files it wrote are overwritten.
run_script install-relay.sh
[[ "$status" == 0 ]] || fail "reinstall: exit $status: $(cat "$tmp/out")"

# The app's address: the default when the env file has no loopback RELAY_UI_LISTEN, or there is no env file.
for content in "RELAY_UI_LISTEN=0.0.0.0:25319" ""; do
  setup
  if [[ -n "$content" ]]; then echo "$content" >"$env_file"; else rm -f "$env_file"; fi
  run_script install-relay.sh
  [[ "$status" == 0 ]] || fail "address '$content': exit $status: $(cat "$tmp/out")"
  has "$tmp/compiled.applescript" "http://127.0.0.1:24319/" "address '$content'"
done

# A workspace path with a space, &, <, > and a double quote installs, the paths XML-escaped in the plist.
setup 'work space & <co> "x"'
run_script install-relay.sh
[[ "$status" == 0 ]] || fail "escaped path: exit $status: $(cat "$tmp/out")"
has "$plist" "<string>$tmp/work space &amp; &lt;co&gt; &quot;x&quot;/custom/env/telemetry-relay.env</string>" \
  "escaped path"
for text in "& <co>" '"x"'; do
  lacks "$plist" "$text" "escaped path"
done

# A failing bootstrap stops the install with launchctl's message.
setup
touch "$tmp/fail-bootstrap"
run_script install-relay.sh
[[ "$status" != 0 ]] || fail "failing bootstrap: the install exited 0"
grep -qF "Bootstrap failed: 5" "$tmp/out" || fail "failing bootstrap: message '$(cat "$tmp/out")'"

# A LaunchAgent or an app without the marker is refused and kept as it was, before anything is written.
for target in plist app; do
  setup
  if [[ "$target" == plist ]]; then
    mkdir -p "$(dirname "$plist")"
    echo "written by someone else" >"$plist"
    foreign="$plist"
  else
    mkdir -p "$app/Contents"
    echo "written by someone else" >"$app/Contents/Info.plist"
    foreign="$app"
  fi
  run_script install-relay.sh
  [[ "$status" == 1 ]] || fail "foreign $target: exit $status"
  grep -qF "refusing to overwrite $foreign" "$tmp/out" || fail "foreign $target: message '$(cat "$tmp/out")'"
  [[ "$(cat "$plist" 2>/dev/null || cat "$app/Contents/Info.plist")" == "written by someone else" ]] ||
    fail "foreign $target: the file was changed"
  [[ ! -e "$binary_target" && -z "$(called launchctl)" ]] || fail "foreign $target: installed or loaded"
done

# Something missing: refused with its name, nothing written under HOME and nothing called.
for missing in binary destinations $FAKES lsregister; do
  setup
  case "$missing" in
    binary) rm -f "$binary" ;;
    destinations) rm -f "$destinations" ;;
    lsregister) rm -f "$tmp/lsregister" ;;
    *) rm -f "$tmp/bin/$missing" ;;
  esac
  run_script install-relay.sh
  [[ "$status" == 1 ]] || fail "no $missing: exit $status"
  case "$missing" in
    binary) want="run make build first" ;;
    destinations) want="destinations.json does not exist" ;;
    *) want="$missing not found" ;;
  esac
  grep -qF "$want" "$tmp/out" || fail "no $missing: message '$(cat "$tmp/out")'"
  [[ -z "$(written)" ]] || fail "no $missing: files were written: $(written)"
  [[ -z "$(called launchctl)$(called codesign)$(called osacompile)" ]] || fail "no $missing: a tool was called"
done

# Uninstall: the LaunchAgent unloaded (even when not loaded), the app unregistered and removed, the plist and the
# binary removed; the configuration, the queues and the log kept.
setup
run_script install-relay.sh
mkdir -p "$home/.local/state/telemetry-relay"
echo queue >"$home/.local/state/telemetry-relay/relay.db"
echo log >"$log_file"
rm -f "$tmp/log/"*
touch "$tmp/fail-bootout" "$tmp/fail-lsregister"
run_script uninstall-relay.sh
[[ "$status" == 0 ]] || fail "uninstall: exit $status: $(cat "$tmp/out")"
[[ "$(called launchctl)" == "bootout gui/$uid/$LABEL" ]] || fail "uninstall: launchctl calls: $(called launchctl)"
[[ "$(called lsregister)" == "-u $app" ]] || fail "uninstall: lsregister calls: $(called lsregister)"
for file in "$plist" "$app" "$binary_target"; do
  [[ ! -e "$file" ]] || fail "uninstall: $file was kept"
done
for file in "$destinations" "$env_file" "$home/.local/state/telemetry-relay/relay.db" "$log_file"; do
  [[ -f "$file" ]] || fail "uninstall: $file was removed"
done

# Uninstall with a LaunchAgent and an app it did not write: both kept and named.
setup
mkdir -p "$(dirname "$plist")" "$app/Contents"
echo "written by someone else" >"$plist"
echo "written by someone else" >"$app/Contents/Info.plist"
run_script uninstall-relay.sh
[[ "$status" == 0 ]] || fail "uninstall foreign: exit $status: $(cat "$tmp/out")"
[[ -f "$plist" && -f "$app/Contents/Info.plist" ]] || fail "uninstall foreign: a foreign file was removed"
for file in "$plist" "$app"; do
  grep -qF "kept $file" "$tmp/out" || fail "uninstall foreign: $file not named: $(cat "$tmp/out")"
done
[[ -z "$(called lsregister)" ]] || fail "uninstall foreign: the foreign app was unregistered"

if ((failures > 0)); then
  echo "test-install: $failures failure(s)" >&2
  exit 1
fi
echo "test-install: ok"
