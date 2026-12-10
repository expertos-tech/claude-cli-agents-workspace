# telemetry-relay: plain http:// destinations on listed local networks, and macOS support

**Session:** rq-relay-plaintext | rq-relay-macos

This prompt is a development environment; our only concern is the security of the data.

## 1. Objective

Let a destination of the relay use plain `http://` on the local networks the person lists
(`RELAY_PLAINTEXT_NETWORKS`), so one relay forwards to another relay of the same network, and install the relay on
macOS as it installs on Linux: the signed binary, a LaunchAgent, a launcher app and the screen's controls through
`launchctl`. Where: `workspace/tools/telemetry-relay`. A loose request of the owner (2026-12-10); its words follow in
"Requested", its rules and criteria were written by the architect and decided by the owner.

### Requested

#### Problem

A destination accepts plain `http://` only on the loopback host (`internal/config/config.go`, `parseEndpoint`).
The relay's own receivers are plain OTLP with no TLS (`RELAY_ALLOWED_NETWORKS`), so one relay cannot forward to
another relay of the same local network: `http://192.168.0.112:24317` stops the start with
`endpoint: http:// only for a loopback host; use https://`.

#### Change asked

A new optional setting, `RELAY_PLAINTEXT_NETWORKS`, symmetrical to `RELAY_ALLOWED_NETWORKS`:

- Comma-separated CIDR networks, IPv4 or IPv6 (`192.168.0.112/32`, `192.168.0.0/24`), parsed by the same
  `parseNetworks`, which now takes the setting's name for its error message.
- A destination may use plain `http://` when its host is a loopback host (as today) or an IP address inside one of
  those networks. A host name never matches: what it resolves to can change after the start.
- Empty, the default: behavior unchanged, plain `http://` only on the loopback host.
- An invalid entry stops the start, naming `RELAY_PLAINTEXT_NETWORKS`.
- The exporter needs no change: an `http` gRPC endpoint already uses insecure credentials.

#### Files

- `internal/config/config.go`: `Config.PlaintextNetworks`; `parseNetworks(key, raw)`; `LoadDestinations`,
  `validate` and `parseEndpoint` take the plaintext networks; new `inNetworks(host, networks)`; the refusal message
  becomes `endpoint: http:// only for a loopback host or an IP address of RELAY_PLAINTEXT_NETWORKS; use https://`.
- `internal/config/config_test.go`: `TestLoadPlaintextNetworks` (an IPv4 and an IPv6 address in the list accepted;
  no list, an address outside it and a host name refused; an invalid entry refused); `LoadDestinations` call updated.
- `README.md`: "How to run" step 1 and a new step 6; "How to test".
- `.env.example`: the new setting.

The patch against the current tool was mentioned as attached (`telemetry-relay-plaintext-networks.patch`) but is not
in the conversation; `go vet`, `gofmt` and `go test ./...` passed with it.

#### Also asked: macOS support

The tool installs only on Linux (`systemd --user`, a `.desktop` launcher). On macOS the binary builds and every Go
test passes; what is missing is the installation. It was done by hand on one Mac and works (service, both
destinations, screen, launcher). The ask is a `macos/` folder next to `linux/`, with the same pieces, chosen by
`make install` / `make uninstall` from `uname -s`:

| Linux (today) | macOS (to add) |
| --- | --- |
| `~/.local/bin/telemetry-relay` | the same path; after the copy, `codesign -f -s - --identifier com.aiworkspace.telemetry-relay` (see below) |
| unit `~/.config/systemd/user/telemetry-relay.service`, `systemctl --user enable --now` | LaunchAgent `~/Library/LaunchAgents/com.aiworkspace.telemetry-relay.plist`, `launchctl bootstrap gui/$(id -u) <plist>` |
| `Environment=RELAY_DESTINATIONS_FILE=...` and `EnvironmentFile=` of the custom layer | the plist's `EnvironmentVariables` (`RELAY_DESTINATIONS_FILE`); launchd has no env file, so the install reads the `RELAY_*` settings of the env file into that dict, never the credentials (or a small wrapper that loads the env file and `exec`s the binary) |
| `Restart=on-failure`, started at every login | `RunAtLoad` true, `KeepAlive` `{SuccessfulExit: false}`, `ThrottleInterval` 5 |
| log in the journal | `StandardOutPath` / `StandardErrorPath` `~/Library/Logs/telemetry-relay.log` |
| launcher `.desktop` + icon + `telemetry-relay-open` | an app `~/Applications/Telemetry Relay.app`, built with `osacompile` from an AppleScript: running (`launchctl print gui/$(id -u)/<label>` shows `state = running`), `open location` of the screen (the variable is not named `running`, a reserved word of AppleScript: error -10006); stopped, `display notification` with the start command. Its icon: `internal/screen/static/icon.png` turned into `applet.icns` (`sips` + `iconutil`), `CFBundleIconName` and `Assets.car` removed so the icon is used, ad hoc signed, registered with `lsregister -f` so Spotlight and Launchpad list it |
| `systemctl --user restart telemetry-relay` | `launchctl kickstart -k gui/$(id -u)/com.aiworkspace.telemetry-relay` |
| uninstall: disable, stop, remove what it wrote | `launchctl bootout gui/$(id -u)/<label>`, remove the plist, the binary and the app; keep the queues and the configuration |

macOS details found on the way:

- The binary built with `-trimpath` is ad hoc signed as `a.out`. It needs a stable identifier, so the Local Network
  permission can be granted to it and survives a reinstall with the same identifier.
- A process started by launchd that dials a LAN address needs the Local Network permission (System Settings >
  Privacy & Security > Local Network). Without it the dial fails with `no route to host`, while the same address
  answers from a terminal. After the person turns it on, the service must be restarted to take it. The README
  should say this in "How to run".
- `internal/autostart` calls `systemctl`: the screen's "Stop the service" and "start at login" fail on macOS. The
  macOS control is `launchctl bootout` (stop) and `launchctl enable|disable gui/$(id -u)/<label>` (start at login).
- The state folder default (`~/.local/state/telemetry-relay`) works on macOS; no change needed.

## 3. Business rules

### Plain `http://` on listed networks

- **BR-1 The setting.** `RELAY_PLAINTEXT_NETWORKS` is optional: comma-separated CIDR networks, IPv4 or IPv6
  (`192.168.0.112/32`, `192.168.0.0/24`, `fd00::/64`), read by the same `parseNetworks(key, raw)` as
  `RELAY_ALLOWED_NETWORKS`, with its rules (spaces around an entry allowed, an address with host bits stands for its
  network, blank is the empty list). An invalid entry, an empty one included, stops the start with an error naming
  `RELAY_PLAINTEXT_NETWORKS`; `RELAY_ALLOWED_NETWORKS` keeps an error naming itself. The list is `Config.PlaintextNetworks`.
- **BR-2 Which destinations may use plain `http://`.** A destination endpoint (`grpc` or `http`) may use `http://`
  when its host is a loopback host, as today (`localhost` or a loopback address), or an IP address literal (IPv4, or
  IPv6 in brackets) inside one of the listed networks (`inNetworks(host, networks)`). A host name never matches,
  whatever it resolves to. Any other `http://` endpoint stops the start with
  `endpoint: http:// only for a loopback host or an IP address of RELAY_PLAINTEXT_NETWORKS; use https://`.
  `https://` endpoints and the other endpoint checks are unchanged. The exporter is unchanged: an `http` gRPC
  endpoint already dials with insecure credentials, an OTLP/HTTP one with plain HTTP.
- **BR-3 Default and independence.** Empty, the default, behaves exactly as today: plain `http://` only on the
  loopback host. The setting concerns only the destinations: it never changes what the receivers listen on or accept,
  and `RELAY_ALLOWED_NETWORKS` never allows a plain `http://` destination.
- **BR-4 Documentation.** `.env.example` and the README ("How to run" step 1, a new step 6, "How to test") explain
  the setting: its empty default, the CIDR list format, IP addresses only (never a host name), that the telemetry then
  crosses the network unencrypted (list only trusted networks, ideally single addresses), and the case it solves: one
  relay forwarding to another relay of the local network (`http://192.168.0.112:24317`). The comment of
  `Destination.Endpoint` in `internal/config/config.go` says the same.

### macOS support

- **BR-5 One entry point.** `make install` and `make uninstall` choose the folder by `uname -s`: `Linux` runs
  `linux/`, `Darwin` runs `macos/`, any other system stops with a message naming it and runs no installer. `make build`
  and `make test` are unchanged. `make check` also parses `macos/*.sh` and runs `macos/test-install.sh`, which runs on
  Linux. The Linux installer, uninstaller, unit and launcher behave exactly as today.
- **BR-6 The binary.** `macos/install-relay.sh` copies the built binary to `~/.local/bin/telemetry-relay` (mode 0755)
  and then signs it ad hoc with a stable identifier:
  `codesign -f -s - --identifier com.aiworkspace.telemetry-relay ~/.local/bin/telemetry-relay`, so the Local Network
  permission granted to it survives a reinstall.
- **BR-7 The LaunchAgent.** The install writes `~/Library/LaunchAgents/com.aiworkspace.telemetry-relay.plist` (mode
  0644, carrying the installer's marker): `Label` `com.aiworkspace.telemetry-relay`, `ProgramArguments` the installed
  binary alone, `EnvironmentVariables` (BR-8), `RunAtLoad` true, `KeepAlive` `{SuccessfulExit: false}`,
  `ThrottleInterval` 5, `StandardOutPath` and `StandardErrorPath` `~/Library/Logs/telemetry-relay.log`. It checks the
  written file with `plutil -lint` before loading it.
- **BR-8 The environment.** `EnvironmentVariables` holds only `RELAY_DESTINATIONS_FILE` (the custom layer's
  `destinations.json`) and `RELAY_ENV_FILE` (the custom layer's `custom/env/telemetry-relay.env`): no setting and no
  credential is ever written into the plist. The service itself reads the env file named by `RELAY_ENV_FILE` at
  start, on any system (decided by the owner on 2026-12-10, AD-1): read, never run; `KEY=VALUE` lines, blank and `#`
  lines ignored, spaces around the key and the value trimmed, one pair of matching quotes around the value and a
  trailing `\r` stripped, the last value of a key wins; a variable already set in the process's environment wins over
  the file. The file missing is no error (as systemd's `EnvironmentFile=-`); a relative path, a file that is not
  regular, larger than 1 MiB or with a line that is not `KEY=VALUE` stops the start with an error naming
  `RELAY_ENV_FILE` and the line number, never its content. Its values serve the `RELAY_*` settings and the `${VAR}`
  of the headers alike, so credentials work on macOS, and a change of the env file applies by restarting the service.
  Unset, nothing is read: the Linux unit keeps its `EnvironmentFile=`. Every path written into the plist is
  XML-escaped.
- **BR-9 The start.** After writing, the install runs, in order, `launchctl bootout gui/<uid>/com.aiworkspace.telemetry-relay`
  (its failure ignored: not loaded), `launchctl enable gui/<uid>/com.aiworkspace.telemetry-relay` and
  `launchctl bootstrap gui/<uid> <plist>`, `<uid>` being `id -u`; a failing `bootstrap` stops the install with
  launchctl's message. The restart command, printed by the install and named in the README, is
  `launchctl kickstart -k gui/$(id -u)/com.aiworkspace.telemetry-relay`.
- **BR-10 The launcher app.** The install builds `~/Applications/Telemetry Relay.app` with `osacompile` from an
  AppleScript of `macos/`. On a click: it runs `launchctl print gui/<uid>/com.aiworkspace.telemetry-relay`; output
  holding `state = running` opens the screen with `open location "http://<address>/"`; anything else, a failing
  command included, shows `display notification` with the start command
  `launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.aiworkspace.telemetry-relay.plist`. It never starts the
  service, and no variable of the script is named `running` (a reserved word: error -10006). `<address>` is filled at
  install: `RELAY_UI_LISTEN` of the env file when it is `127.0.0.1:<port>`, else `127.0.0.1:24319`. Its icon:
  `internal/screen/static/icon.png` turned into an iconset with `sips` (16 to 512 points, with their `@2x`) and into
  `Contents/Resources/applet.icns` with `iconutil -c icns`; `CFBundleIconName` removed from `Contents/Info.plist`
  (`plutil -remove`) and `Contents/Resources/Assets.car` deleted, so that icon is used; the bundle then signed ad hoc
  (`codesign -f -s -`) and registered with `lsregister -f`, so Spotlight and Launchpad list it.
- **BR-11 Refusals.** Before anything is written, the macOS install refuses, with a message and exit status 1: a
  binary not built, no destinations file, a tool it needs missing
  (`launchctl`, `codesign`, `osacompile`, `sips`, `iconutil`, `plutil`, `lsregister`), and a plist or an app that exists
  without the installer's marker (kept as it was). A path with a space or `&` is accepted (XML-escaped). Running it
  again is safe.
- **BR-12 Uninstall.** `macos/uninstall-relay.sh` runs `launchctl bootout gui/<uid>/com.aiworkspace.telemetry-relay`
  (its failure ignored), unregisters the app (`lsregister -u`, failure ignored), and removes the plist and the app when
  they carry the marker (else keeps and names them) and the binary. It keeps the queues and dead letters, the custom
  layer's configuration and env file, and the log file.
- **BR-13 The screen's controls on macOS.** `internal/autostart` gains a launchd control, used when the binary runs on
  macOS (`runtime.GOOS` `darwin`); on Linux the systemd control and the stop are unchanged. Every `launchctl` call runs
  with no shell, the same timeout and the same bounded error as `systemctl`'s.
  - Start at login: `Enabled` reads `launchctl print-disabled gui/<uid>`: the label listed as disabled
    (`=> disabled`, or `=> true` of older macOS) is off; listed as enabled (`=> enabled`, `=> false`) or absent is on;
    a failing command is unknown. `SetEnabled` runs `launchctl enable|disable gui/<uid>/com.aiworkspace.telemetry-relay`
    and neither starts nor stops the running service.
  - Stop the service: after the answer reaches the page, as today, the service runs
    `launchctl bootout gui/<uid>/com.aiworkspace.telemetry-relay` without holding the request, then ends itself as on
    Linux, whatever that command answered; launchd's `SIGTERM` ends it gracefully, with status 0.
  - The start command the screen shows (state, stop confirmation, result, hint) comes from the service: on Linux
    `systemctl --user start telemetry-relay` as today, on macOS the bootstrap command of BR-10.
- **BR-14 Documentation.** The README covers macOS: "What it is" (Linux or macOS), the prerequisites, "How to run"
  (what `make install` writes there, the env file read by the service at start through `RELAY_ENV_FILE`, the
  restart command after changing it, and the Local Network permission: a dial from the
  launchd service to a LAN address needs System Settings > Privacy & Security > Local Network turned on for
  `telemetry-relay`; without it the dial fails with `no route to host` while the same address answers from a
  terminal; after turning it on, restart the service; the signing identifier keeps it across reinstalls), the log at
  `~/Library/Logs/telemetry-relay.log`, "The screen" (start at login and stop through `launchctl`, the start command
  after a stop, the app), "How to test" (`macos/test-install.sh` with fake commands) and "How to uninstall".
  `.env.example` says that the launcher app's address (`RELAY_UI_LISTEN`) is read at install on macOS.

## 4. Acceptance criteria

### Plain `http://` on listed networks

- **AC-1 (BR-1)** Given `RELAY_PLAINTEXT_NETWORKS=" 192.168.0.112/32 , fd00::/64"`, when `config.Load` runs, then
  `Config.PlaintextNetworks` holds both networks; given `192.168.0.300/32`, `lan` or `192.168.0.0/24,`, then it
  returns an error naming `RELAY_PLAINTEXT_NETWORKS`; and an invalid `RELAY_ALLOWED_NETWORKS` still returns an error
  naming `RELAY_ALLOWED_NETWORKS` (`TestLoadPlaintextNetworks`, and `TestLoadAllowedNetworks` unchanged and passing).
- **AC-2 (BR-2)** Given `RELAY_PLAINTEXT_NETWORKS=192.168.0.0/24,fd00::/64`, when the destinations
  `grpc http://192.168.0.112:24317` and `http http://[fd00::5]:24318` load, then both are accepted; given the same list,
  `http://192.168.1.5:24317` and `http://relay.lan:24317` are refused with the message of BR-2
  (`TestLoadPlaintextNetworks`).
- **AC-3 (BR-3)** Given `RELAY_PLAINTEXT_NETWORKS` empty, when a destination is `http://192.168.0.112:24317`, then it
  is refused with the message of BR-2, and `http://127.0.0.1:4317` and `http://localhost:4318` are accepted; given
  `RELAY_ALLOWED_NETWORKS=192.168.0.0/24` alone, `http://192.168.0.112:24317` is refused; given
  `RELAY_PLAINTEXT_NETWORKS=192.168.0.0/24` and no `RELAY_ALLOWED_NETWORKS`, `RELAY_GRPC_LISTEN=0.0.0.0:24317` still
  returns an error naming `RELAY_GRPC_LISTEN` (`TestLoadPlaintextNetworks` or a test of its own in `internal/config`).
- **AC-4 (BR-4)** Given the delivered tool, when `.env.example`, the README and the comment of `Destination.Endpoint`
  are read, then they name `RELAY_PLAINTEXT_NETWORKS`, its empty default, the CIDR format, IP addresses only, the
  unencrypted traffic and the relay-to-relay example, with the refusal message as the code writes it; and `gofmt -l`,
  `go vet ./...` and `go test ./...` of the tool pass (read by the agent; `make check`).

### macOS support

The macOS installer is proven on Linux by `macos/test-install.sh`: a temporary `HOME` and workspace, a fake built
binary, and fake `launchctl`, `codesign`, `osacompile`, `sips`, `iconutil`, `plutil` and `lsregister` on a `PATH` of
their own (the last through the variable of AD-12) that append their arguments to a log, `osacompile` also keeping a
copy of the script it is given and writing a bundle skeleton (`Contents/Info.plist`, `Contents/Resources/Assets.car`),
`sips` and `iconutil` writing their output file; nothing real is touched.

- **AC-5 (BR-5)** Given the Makefile, when `make -n install` and `make -n uninstall` run with `UNAME_S=Darwin`, then
  they print `bash macos/install-relay.sh` and `bash macos/uninstall-relay.sh`; with `UNAME_S=Linux`, the `linux/`
  scripts; with `UNAME_S=FreeBSD`, `make -n install` and `make -n uninstall` exit non-zero with a message naming
  `FreeBSD` and print no installer script;
  and `make check` runs `bash -n` on `macos/*.sh` and `bash macos/test-install.sh` (`macos/test-install.sh`, scenario
  "make"; the Makefile read).
- **AC-6 (BR-6, BR-7, BR-9)** Given a fresh scenario, when `macos/install-relay.sh` runs, then it exits 0; the binary is
  at `$HOME/.local/bin/telemetry-relay`, mode 0755, and `codesign -f -s - --identifier com.aiworkspace.telemetry-relay
  $HOME/.local/bin/telemetry-relay` is logged after the copy; the plist carries the marker and the values of BR-7, and
  `plutil -lint <plist>` is logged; `launchctl` is logged with `bootout gui/<uid>/com.aiworkspace.telemetry-relay`,
  `enable gui/<uid>/com.aiworkspace.telemetry-relay` and `bootstrap gui/<uid> <plist>`, in that order, `<uid>` being
  `id -u`, even with a fake `bootout` that fails; and a second run exits 0 (`macos/test-install.sh`, scenarios
  "install" and "reinstall").
- **AC-7 (BR-8)** Given a fresh scenario with an env file holding `BACKUP_OTLP_TOKEN=test-token-value` and
  `RELAY_PLAINTEXT_NETWORKS=192.168.0.112/32`, when the install runs, then `EnvironmentVariables` holds exactly
  `RELAY_DESTINATIONS_FILE` and `RELAY_ENV_FILE` with the custom layer's paths, and the plist holds neither the token
  nor any `RELAY_*` setting of the env file; a workspace path with a space and `&` installs with the paths escaped
  (`macos/test-install.sh`, scenarios "install", "escaped path"). Given `RELAY_ENV_FILE` naming a file with
  `RELAY_PLAINTEXT_NETWORKS="192.168.0.112/32"`, `BACKUP_TOKEN=from-file`, a comment, a blank line, a repeated key and
  a `\r`, when `config.Load` runs, then the setting and the header `${BACKUP_TOKEN}` take the file's values, the last
  one of the repeated key, and a variable of the environment wins over the file; a missing file loads as if unset; a
  relative path, a folder and a line with no `=` stop the start naming `RELAY_ENV_FILE` and the line number, and the
  error holds no value of the file (Go tests of `internal/config`: `TestLoadEnvFile`).
- **AC-8 (BR-10)** Given the install of AC-7, when the script copied by the fake `osacompile` is read, then it holds
  `gui/` with the label, `state = running`, `open location "http://127.0.0.1:25319/"`, `display notification` with the
  bootstrap command of BR-10, and no variable named `running` (no `set running to`); with `RELAY_UI_LISTEN` absent or
  `0.0.0.0:25319`, the address is `127.0.0.1:24319`; `osacompile -o $HOME/Applications/Telemetry Relay.app` is logged;
  `sips` is logged once per iconset file from `internal/screen/static/icon.png`, then `iconutil -c icns` writing
  `Contents/Resources/applet.icns`; `plutil -remove CFBundleIconName <app>/Contents/Info.plist` is logged;
  `Assets.car` no longer exists and the app carries the marker; then `codesign -f -s - <app>` and, last,
  `lsregister -f <app>` are logged (`macos/test-install.sh`, scenario "app").
- **AC-9 (BR-11)** Given a plist or an app without the marker, when the install runs, then it exits 1 naming that file,
  the file is unchanged, no binary is installed and `launchctl` is not called; given no built binary, no destinations
  file, or each needed tool removed in turn from the scenario's `PATH`, then it exits 1 with a message naming what is
  missing and nothing is written under `HOME` (`macos/test-install.sh`, scenarios "foreign", "missing").
- **AC-10 (BR-12)** Given an install, when `macos/uninstall-relay.sh` runs, even with a fake `bootout` that fails,
  then it exits 0; `launchctl bootout gui/<uid>/com.aiworkspace.telemetry-relay` and `lsregister -u <app>` are logged;
  the plist, the app and the binary are gone; a plist or app without the marker is kept and named in the output; and
  the destinations file, the env file, a file of the state folder and `~/Library/Logs/telemetry-relay.log` remain
  (`macos/test-install.sh`, scenario "uninstall").
- **AC-11 (BR-13)** Given the launchd control with an injected runner and uid 501, when `Enabled` runs, then the call is
  `launchctl print-disabled gui/501` and the label listed `=> disabled` or `=> true` reads off, `=> enabled` or
  `=> false` or absent reads on, and a runner error reads unknown; `SetEnabled(false)` and `SetEnabled(true)` call
  `disable` and `enable gui/501/com.aiworkspace.telemetry-relay` and return a runner error; the stop calls
  `bootout gui/501/com.aiworkspace.telemetry-relay` and then the service's own stop, both when the runner succeeds and
  when it fails (Go tests of `internal/autostart`: `TestLaunchdEnabled`, `TestLaunchdSetEnabled`, `TestLaunchdStop`).
- **AC-12 (BR-13)** Given the choice of the controls in `cmd/telemetry-relay` with an injected runner, when it is made
  for `darwin`, then the screen gets the launchd control, the bootout stop and the bootstrap start command, and the
  status of the screen answers that `startCommand`; for `linux`, the systemd control of
  `telemetry-relay.service` and a stop that only ends the service, running no command; and the existing tests of
  `internal/autostart`, `internal/screen`, `linux/test-launcher.sh` and `linux/test-install.sh` pass unchanged (a Go
  test of `cmd/telemetry-relay`; `make check`).
- **AC-13 (BR-14)** Given the delivered tool, when the README and `.env.example` are read, then they hold each point
  of BR-14, the Local Network paragraph in "How to run" with `no route to host` and the restart after granting it
  (read by the agent).
- **AC-14 (BR-6 to BR-13; owner-run, on a Mac)** Given a Mac, when the owner runs `make install`, then
  `launchctl print gui/$(id -u)/com.aiworkspace.telemetry-relay` shows `state = running`, `codesign -dv
  ~/.local/bin/telemetry-relay` shows `Identifier=com.aiworkspace.telemetry-relay`, and the log file fills; with Local
  Network turned on and the restart command run, a destination on another relay of the LAN
  (`http://<its address>:24317`, listed in `RELAY_PLAINTEXT_NETWORKS`) receives; "Telemetry Relay" appears in Spotlight
  and Launchpad with the relay's icon and opens the screen; the screen shows the start at login and turns it off and on
  (`launchctl print-disabled` agrees); after "Stop the service", the app shows the notification and its command starts
  the service again; a second `make install` keeps the Local Network permission; `make uninstall` removes the service,
  the app and the binary and keeps the queues.

## 7. Out of scope

- TLS or authentication between relays; host names in `RELAY_PLAINTEXT_NETWORKS`; any change to the receivers,
  `RELAY_ALLOWED_NETWORKS`, the screen's guard or the exporter.
- The Keychain for credentials.
- A Developer ID signature, notarization, a package or Homebrew formula, a universal binary, other systems than Linux
  and macOS.
- Granting the Local Network permission automatically, and rotating `~/Library/Logs/telemetry-relay.log`.
- Any change to the Linux installer, unit or launcher, and to the state folder default.

### Assumed decisions

- **AD-1 The env file on macOS: read by the binary (`RELAY_ENV_FILE`), decided by the owner on 2026-12-10.** The
  launchd program stays the signed binary, which the Local Network permission attaches to (reports of macOS 15 show a
  shell script as an agent's program never getting that permission's prompt); credentials work and never enter the
  plist; a change of the env file applies by a restart. Not chosen: the `RELAY_*` settings copied into the plist
  (credentials impossible on macOS) and a wrapper script (the Local Network risk).
- **AD-2 (replaced by AD-1)** No refusal of a `${VAR}` destinations file on macOS.
- **AD-3 A change of the env file applies by a restart** (`kickstart -k`); `make install` again only for the app's
  address (`RELAY_UI_LISTEN`, AD-10).
- **AD-4 `bootout`, `enable`, then `bootstrap` at install.** `bootstrap` fails on a label already loaded and on a
  disabled one; enabling matches the Linux install, which always enables the unit.
- **AD-5 The screen's stop on macOS: `bootout`, then the service's own stop.** The request names `bootout`, which also
  unloads the job so nothing relaunches it; the own stop, already the Linux behavior, covers a binary run by hand or a
  failing `launchctl`. Note: today's stop is the process's own exit, not `systemctl`, and exit 0 is not relaunched by
  `KeepAlive {SuccessfulExit: false}`; only the start at login really fails on macOS today.
- **AD-6 The start command shown after a stop is `launchctl bootstrap ... <plist>`**, matching the state `bootout`
  leaves; the README adds `launchctl kickstart gui/$(id -u)/com.aiworkspace.telemetry-relay` for a job still loaded.
- **AD-7 `print-disabled` read in both forms** (`disabled`/`enabled` and the older `true`/`false`), a label absent
  meaning on, because the plist sets no `Disabled` key.
- **AD-8 The control chosen by `runtime.GOOS`, no build tags**, so the launchd code compiles and is tested on Linux.
- **AD-9 `UNAME_S ?= $(shell uname -s)` in the Makefile**, overridable, so the choice is tested on Linux.
- **AD-10 The app's screen address filled at install**, like the plist's settings, instead of reading the env file at
  each click: one moment of reading the env file on macOS.
- **AD-11 The markers**: an XML comment in the plist; a file inside the app's `Contents/Resources`, written before the
  bundle is signed.
- **AD-12 `lsregister` at its system path** (it is not on `PATH`), overridable by a variable the test sets to its fake.
- **AD-13 Paths XML-escaped on macOS, not refused**: a space is common in macOS paths and the plist takes any text
  escaped; the AppleScript receives no path but the fixed label and the validated address.
- **AD-14 Destination hosts**: an IPv4-mapped IPv6 address is matched as IPv4, as the receivers' check does; an IPv6
  address with a zone never matches.
- **AD-15 The uninstall keeps the log file** (Linux keeps the journal) and unregisters the app before deleting it.

## 11. Steps and effort

### step1: plain http:// on listed networks, the env file read by the service, and the macOS installation

Why: one delivery of the owner's request, small enough for one step. Covers: BR-1 to BR-14, AC-1 to AC-14.
Proofs: the tool's own tests (`make check`) and the product gate (`bash tests/check.sh --part product --base
origin/developer --i18n-pending`).

## Execution — 2026-12-10, merged into developer

Done, by step (branch `fix/relay-plaintext-networks-macos`):

- step1 (high): `6ff2e94` `feat(telemetry-relay): plain http:// on listed networks and macOS install`:
  - `internal/config`: `RELAY_PLAINTEXT_NETWORKS` through `parseNetworks(key, raw)`, `inNetworks` for the host of a
    plain `http://` endpoint, the refusal message of BR-2; `RELAY_ENV_FILE` (`envfile.go`), the env file read by the
    service at start, the environment winning over it, a missing file no error, a bad line named by its number only.
  - `internal/autostart`: the launchd control (`print-disabled`, `enable|disable`, `bootout`) beside the systemd one,
    one runner for both commands; `cmd/telemetry-relay` chooses them by `runtime.GOOS` and logs the plaintext networks
    at start; the screen shows the start command the service sends (launchctl on macOS), no longer a fixed systemctl.
  - `macos/`: the LaunchAgent template, the launcher AppleScript, `install-relay.sh`, `uninstall-relay.sh` and
    `test-install.sh`; the Makefile chooses `linux/` or `macos/` by `uname -s` (`UNAME_S`), any other system refused
    before the build, and `make check` runs the macOS installer's test.
  - The README of the tool, `.env.example` and `workspace/tools/README.md`.
- `dfd9a3e` `docs(changelog): unreleased entries`: `workspace/CHANGELOG.md` and the root `CHANGELOG.md`.
- `bc347b6` `test(telemetry-relay): the allowed networks alone never allow a plain http:// destination`: the case of
  AC-3 the first commit did not test.
- After the qa of the merge: `65d9be1` `test(telemetry-relay): the plist values, the order of signing and loading, a
  failing bootstrap and the controls serve gives`: `macos/test-install.sh` checks the value of each key of the plist,
  the modes of the plist and the binary, the binary signed after its copy, the app signed, then registered, before
  the load, a failing `bootstrap` stopping the install, every XML escape, the `launchctl print` of the app and a
  failing `lsregister -u` at the uninstall; `serve` takes the system and the service manager's runner from package
  variables (`goos`, `runManager`), so `TestServeDrivesTheServiceManagerOfTheSystem` reads the status and the stop
  of both systems through `serve`; `TestLaunchdStopDoesNotHoldTheRequest`; the 1 MiB limit of `RELAY_ENV_FILE`.
  `0ac0ab6` explains the `ls -ld` of the test to shellcheck.

Decisions taken while running:

- The owner chose, on 2026-12-10, that the binary reads the env file itself (`RELAY_ENV_FILE`) over the request's two
  forms (the `RELAY_*` settings copied into the plist, a wrapper script): credentials work on macOS, nothing of the env
  file enters the plist, and the launchd program stays the signed binary the Local Network permission attaches to. BR-8,
  AC-7 and the assumed decisions AD-1 to AD-3 were rewritten to it.
- The start command the page shows comes from the service (`startCommand` of `/api/status`), so the macOS screen
  names `launchctl bootstrap` instead of `systemctl` (BR-13).
- `bootstrap` right after `bootout` at install, with no wait; the exact `print-disabled` output and the refusal of a
  bootstrap with the start at login off are not provable on Linux: AC-14 covers them on a Mac, and the README tells to
  run `launchctl enable` first in that case.

- A variable of the environment wins over the env file when it is set and not empty: the configuration reads the
  environment through a lookup that cannot tell an unset variable from an empty one (the qa's W-1); the LaunchAgent
  sets only the two paths, so nothing of the file is hidden by it.

Deviations: none from the business rules as rewritten by the owner's decision. The request's "Stop the service fails on
macOS" did not hold in the code (the stop is the process's own exit, status 0, which `KeepAlive {SuccessfulExit:
false}` does not relaunch); `bootout` was kept, as the request asks (AD-5). The patch the request mentions as attached
was not in the conversation; the change was written from the request's text.

Acceptance criteria:

- AC-1: proven by `TestLoadPlaintextNetworks` (IPv4 and IPv6 lists, host bits, spaces; invalid entries naming
  `RELAY_PLAINTEXT_NETWORKS` and never `RELAY_ALLOWED_NETWORKS`) and `TestLoadAllowedNetworks`, unchanged.
- AC-2: proven by `TestLoadPlaintextNetworks` (`grpc` and `http` endpoints on `192.168.0.112` and `[fd00::12]`
  accepted; outside the list and `relay.lan`, even with `0.0.0.0/0`, refused with the message) and `TestInNetworks`.
- AC-3: proven by `TestLoadPlaintextNetworks` (empty list refused, loopback hosts accepted, `RELAY_ALLOWED_NETWORKS`
  alone refused, `0.0.0.0` receivers still needing `RELAY_ALLOWED_NETWORKS`).
- AC-4: `.env.example`, the README (step 1, step 6, "How to test") and the comment of `Destination.Endpoint` name the
  setting; `make check` passes (below).
- AC-5: proven by `macos/test-install.sh`, scenario "make" (`make -n` with `UNAME_S` Darwin, Linux and FreeBSD).
- AC-6: proven by `macos/test-install.sh`, scenarios "install" (a failing `bootout`; each value of the plist, its mode
  and the binary's, the binary signed after its copy) and "reinstall"; BR-9's failing `bootstrap` by its scenario.
- AC-7: proven by `macos/test-install.sh` (the plist's environment holds exactly the two paths, never the token or a
  setting of the env file; a path with a space and `&` escaped) and `TestLoadEnvFile`.
- AC-8: proven by `macos/test-install.sh`, scenario "app" (the app signed, then registered, before the load) and the
  default address with no loopback `RELAY_UI_LISTEN` or no env file.
- AC-9: proven by `macos/test-install.sh`, scenarios "foreign" and "missing" (each tool, `lsregister`, the binary and
  the destinations file).
- AC-10: proven by `macos/test-install.sh`, scenarios "uninstall" and "uninstall foreign".
- AC-11: proven by `TestLaunchdEnabled`, `TestLaunchdSetEnabled`, `TestLaunchdStop` and `TestCommand`.
- AC-12: proven by `TestServiceControls` (darwin and linux, `bootout` failing too),
  `TestServeDrivesTheServiceManagerOfTheSystem` (the status and the stop through `serve`, both systems),
  `TestLaunchdStopDoesNotHoldTheRequest` and the screen's
  `TestStatusShowsARefusingDestination` (`startCommand`); the existing tests of `internal/autostart`,
  `internal/screen`, `linux/test-launcher.sh` and `linux/test-install.sh` pass unchanged.
- AC-13: the README and `.env.example` hold each point of BR-14, the Local Network paragraph with `no route to host`
  and the restart after granting it.
- AC-14: pending, a check of the owner on a Mac.

Checks seen in this work:

- `make check` in `workspace/tools/telemetry-relay` (gofmt, vet, build, the Go tests, `bash -n` of `linux/*.sh` and
  `macos/*.sh`, the launcher test and both installer tests): pass on `65d9be1`, and `macos/test-install.sh` again on
  `0ac0ab6`; `go test -race -count=1 ./...`: pass on `bc347b6`, and on `65d9be1` for `cmd`, `internal/config` and
  `internal/autostart`;
  `GOOS=darwin go vet ./...`: pass on `6ff2e94`. Plain runs: the execution record does not take `go` or `make`.
- Two mutants of `macos/install-relay.sh` (no `Assets.car` removal, no `launchctl enable`) and one of the Makefile (no
  platform refusal) failed `macos/test-install.sh`, then were reverted; after the qa's round, each change its report
  named as passing (the plist's `RunAtLoad` and `SuccessfulExit`, its mode 0666, the binary's 0777, `codesign` before
  the copy, `lsregister` before `codesign`, `bootstrap ... || true`, the `<` escape dropped, `StartCommand` or the
  stop of the controls left out of `serve`, `serve` fixed on linux, the `go` of the macOS stop dropped) failed its
  test, then was reverted.
- shellcheck of `macos/` through `bash workspace/scripts/validate.sh --path tools/telemetry-relay/macos --only shell`,
  recorded: pass on `0ac0ab6`.
- The proof of the area `product-scripts`, `bash tests/check.sh --part product --base origin/developer
  --i18n-pending`, recorded: pass on `6ff2e94`; phase 1 of the merge reads it again for the later commits.
- Phase 1 of the merge, `bash tests/check.sh --merge --base origin/developer --i18n-pending`, runs after this block,
  on the commit that holds it; its result and the review's are in the summary of the merge.

The merge review: the qa (effort high) found five BLOCKERs, rules its tests would let break with no wrong
behavior (the plist's values and modes, the order of copy and signing, the order of signing and registering, a
failing bootstrap, the controls `serve` gives the screen), all fixed above with tests; of its seven WARNINGs, W-2 to
W-6 were fixed with tests, W-1 is the decision above, W-7 (no test of the page's script: the tool has no JavaScript
test setup) needs nothing. The reviewer's result is in the summary of the merge.

Warnings: none.

Left: AC-14, the owner's check on a Mac (install, the Local Network permission and a LAN relay destination, the app,
the start at login, stop and start, a reinstall keeping the permission, the uninstall).
