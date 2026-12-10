# telemetry-relay

- [What it is](#what-it-is)
- [How to run](#how-to-run)
- [The screen](#the-screen)
- [How to test](#how-to-test)
- [How to uninstall](#how-to-uninstall)
- [How to deploy](#how-to-deploy)

## What it is

A local service of this machine, Linux or macOS, that receives OTLP telemetry (traces, metrics and logs) and sends every item,
as received, to every destination you list: the `observability` tool, another OTLP collector or an OTLP endpoint
of a service. Each destination has its own queue and its own dead letter, kept in a SQLite file, so a destination
that is slow or down never delays the others, and what was received and not delivered yet survives a restart of the
service or of the machine.

It is a Go service with no Docker. By default it listens only on the loopback host, on its own ports: OTLP/gRPC on
`127.0.0.1:24317` and OTLP/HTTP (protobuf or JSON) on `127.0.0.1:24318`; with `RELAY_ALLOWED_NETWORKS` set, these
two also receive from the machines of the networks you list ("How to run", step 5). The `observability` tool keeps
`4317` and `4318`, and it can be one of the destinations. A source uses the relay only when you point it there. It starts by
itself at every login to the graphical session (`systemd --user` on Linux, a LaunchAgent on macOS). A local screen in
the browser, on `127.0.0.1:24319`, shows the queues and the health of each destination and runs the actions on them
and on the service; the launcher "Telemetry Relay" opens it (the applications menu on Linux; Applications, Spotlight
and Launchpad on macOS).

What reaches the relay is sent unchanged: no field is removed, personal data included (a user's e-mail, account ids,
tool input and commands). Only list a destination that may receive all of it.

- An item from a gRPC or http/protobuf source reaches an HTTP destination with the same bytes, and a gRPC
  destination as the same message, the fields its OTLP version does not know included.
- An item from an http/json source reaches an HTTP destination with the same JSON; a gRPC destination gets it
  converted to protobuf, so the JSON fields OTLP does not define are not carried there.
- A refused item (connection refused, a timeout, an error response) stays at the head of its destination's queue
  and is sent again, after a wait that doubles from `RELAY_RETRY_INITIAL` up to `RELAY_RETRY_MAX`.
- Once a destination has refused for `RELAY_DEAD_LETTER_AFTER` (5 minutes), every item of its queue that waited
  that long goes to its dead letter, with the time and the error of the refusal; the items that arrived later get
  their own 5 minutes. One refusal after a success starts the time again, so a long queue is not parked by a single
  error, and a restart of the service starts it again too.
- The dead letter never expires: an item leaves it only by a replay, which puts it back at the end of the queue and
  sends it again for another 5 minutes, or by a discard, which deletes it and sends nothing.
- Delivery is at least once: a restart right after a delivery may send that item again.

## How to run

Prerequisites: Linux with `systemd --user` and a graphical session, or macOS with its own tools (`launchctl`,
`codesign`, `osacompile`, `sips`, `iconutil`, `plutil`); Go (the version in `go.mod`) and `make`, which only the build
uses. `make install` and `make uninstall` choose the installer of the system by `uname -s`: `linux/` or `macos/`; any
other system is refused before the build.

1. The destinations, in the custom layer: copy `destinations.example.json` to
   `custom/config/telemetry-relay/destinations.json` and list yours. Each one has a `name` (lowercase letters, digits
   and `-`), a `protocol` (`grpc` or `http`), an `endpoint` and, optionally, `headers` and a `timeout` (default
   `10s`). The endpoint is a base URL: OTLP/HTTP appends `/v1/traces`, `/v1/metrics` or `/v1/logs`; a gRPC one needs
   its port and no path. Plain `http://` is accepted only for a loopback host, or for an IP address of a network you
   list in `RELAY_PLAINTEXT_NETWORKS` (step 6), so the telemetry crosses a network unencrypted only where you allow
   it; any other host takes `https://`. Unknown fields stop the start.
2. The credentials: `/local-env tools/telemetry-relay` creates `custom/env/telemetry-relay.env` from `.env.example`.
   A header value names a credential as `${VAR}` (`"Authorization": "Bearer ${BACKUP_OTLP_TOKEN}"`), and the env
   file holds `BACKUP_OTLP_TOKEN=...`. A variable that is not set stops the start, never an empty header. The same
   file takes the optional `RELAY_*` settings listed in `.env.example`.
3. In the `tools/telemetry-relay` folder:

   ```bash
   make install
   ```

   It builds the binary in `~/.cache/telemetry-relay/bin` (this folder is read-only in an installed workspace), then
   `linux/install-relay.sh` installs it in `~/.local/bin`, writes the unit `telemetry-relay.service` with the paths of
   this workspace's custom layer, enables it for every login and starts it. It also installs the launcher of the
   screen: `~/.local/share/applications/telemetry-relay.desktop`, its icon and the script it runs,
   `~/.local/bin/telemetry-relay-open`. It refuses to run with no destinations file, and to overwrite a unit, a
   launcher or an open script it did not write. Running it again is safe; after changing the destinations or the
   env file, `systemctl --user restart telemetry-relay` applies them.

   On macOS, `macos/install-relay.sh` installs the binary in `~/.local/bin` and signs it ad hoc with the stable
   identifier `com.aiworkspace.telemetry-relay` (`codesign`), so a permission granted to it survives a reinstall. It
   writes the LaunchAgent `~/Library/LaunchAgents/com.aiworkspace.telemetry-relay.plist`: it runs the binary at every
   login, starts it again only after a failure (`KeepAlive` on an unsuccessful exit, 5 seconds apart), and logs to
   `~/Library/Logs/telemetry-relay.log`. Its environment holds only two paths, the destinations file and the env file
   (`RELAY_DESTINATIONS_FILE`, `RELAY_ENV_FILE`): launchd has no env file, so the service reads the env file itself at
   start, read, never run, and no credential or setting enters the plist. It builds the app
   `~/Applications/Telemetry Relay.app` with the relay's icon and registers it, then loads the LaunchAgent
   (`launchctl bootstrap`), which starts the service. It refuses to run with no destinations file or with a tool
   missing, and to overwrite a LaunchAgent or an app it did not write. After changing the destinations or the env
   file, `launchctl kickstart -k gui/$(id -u)/com.aiworkspace.telemetry-relay` applies them; the app reads
   `RELAY_UI_LISTEN` at install, so a change of it takes `make install` again.

   On macOS, a service started by launchd that sends to an address of the local network (step 6) needs the Local
   Network permission: System Settings > Privacy & Security > Local Network, turned on for `telemetry-relay`. Without
   it, the sends fail with `no route to host`, while the same address answers from a terminal. After turning it on,
   restart the service with the `kickstart -k` command above: the running process does not take it. The signing
   identifier keeps the permission across reinstalls.
4. Point a source at the relay. For Claude Code, in its settings: `OTEL_EXPORTER_OTLP_PROTOCOL` `grpc` and
   `OTEL_EXPORTER_OTLP_ENDPOINT` `http://127.0.0.1:24317` (or `http/protobuf` and `http://127.0.0.1:24318`).
5. Optional, to receive from other machines of the local network: in the env file, `RELAY_ALLOWED_NETWORKS` lists
   the networks allowed to send, as comma-separated CIDR networks, IPv4 or IPv6 (`192.168.0.0/24` or
   `192.168.0.0/24,10.20.0.0/16`). Empty, the default, only this machine sends, and `RELAY_GRPC_LISTEN` and
   `RELAY_HTTP_LISTEN` must be on `127.0.0.1`; an entry that is not a CIDR network stops the start. Set, those two
   may listen on `0.0.0.0` (`RELAY_GRPC_LISTEN=0.0.0.0:24317`, `RELAY_HTTP_LISTEN=0.0.0.0:24318`), and each
   connection is checked on entry: one from this machine or from a listed network is served, any other is closed
   before anything of it is read, and the journal names the receiver and the refused address. The screen stays on
   `127.0.0.1`, list or not. The receivers are plain OTLP, with no TLS and no authentication, so list only networks
   you trust. After `systemctl --user restart telemetry-relay`, the other machines point at this machine's address
   on the local network (`ip -4 addr` shows it, e.g. `192.168.0.10`): `OTEL_EXPORTER_OTLP_ENDPOINT`
   `http://192.168.0.10:24317` for `grpc`, or `http://192.168.0.10:24318` for `http/protobuf`; this machine keeps
   `127.0.0.1`. A firewall of the machine must let `24317` and `24318` in from those networks.
6. Optional, to send to another relay of the local network, or to any destination of a network you trust with no
   TLS: in the env file, `RELAY_PLAINTEXT_NETWORKS` lists the networks where a destination may use plain `http://`, as
   comma-separated CIDR networks, IPv4 or IPv6 (`192.168.0.112/32`, or `192.168.0.0/24`). Empty, the default, plain
   `http://` reaches only the loopback host. Set, a destination whose host is an IP address inside one of them takes
   `http://` (`http://192.168.0.112:24317` for the gRPC receiver of another relay, `http://192.168.0.112:24318` for its
   OTLP/HTTP one); a host name never does, since what it resolves to can change after the start, and any other host
   is refused with `endpoint: http:// only for a loopback host or an IP address of RELAY_PLAINTEXT_NETWORKS; use
   https://`. An entry that is not a CIDR network stops the start. The telemetry and the headers of those
   destinations cross the network unencrypted: list only networks you trust, a single address when you can. It
   concerns only the destinations: what the receivers accept stays `RELAY_ALLOWED_NETWORKS` (step 5). On macOS, the
   Local Network permission of step 3 applies.

The queues and the dead letters live in `~/.local/state/telemetry-relay/relay.db` (`RELAY_STATE_DIR`), readable
only by you. The log goes to the journal on Linux (`journalctl --user -u telemetry-relay`) and to
`~/Library/Logs/telemetry-relay.log` on macOS; it names each refusal and its
error, each move to a dead letter, replay and discard, and each connection refused by `RELAY_ALLOWED_NETWORKS`,
never the telemetry. A destination removed from the file keeps
its queued and dead letter items, named in the log at each start, until it comes back.

## The screen

The screen is a page of the service itself, at `http://127.0.0.1:24319/` (`RELAY_UI_LISTEN`, a loopback address).
It shows the project's identity, refreshes every 2 seconds and shows:

- The service: running, and whether it starts at login (on, off, or unknown when `systemctl --user`, or `launchctl`
  on macOS, cannot answer).
  When the page gets no answer, the service shows as stopped.
- Each destination, in the order of the file: its protocol and host, its health, the items in its queue and in its
  dead letter, sent, failed and the last error with its time.
  - Health: `ok`, or `refusing` from a refused attempt until the next item it accepts.
  - Sent: the items the destination accepted. Failed: the refused attempts, so one item sent again three times
    counts three. Both count since the service started, in memory, and start from zero at each start.
  - The last error is the text of the last refusal, kept after the destination accepts again. The screen never
    shows the telemetry, the headers or the credentials of a destination.

The settings area runs the actions and shows the result of each one (`backup: 12 items replayed`) or its error:

- Per destination: Replay dead letter (back to the end of its queue, sent again), Discard dead letter (deleted,
  nothing sent) and Clear queue (what waits in the queue is deleted and never sent; the dead letter stays).
  Discard and Clear ask for a confirmation first in the page.
- The service: Stop the service, after a confirmation. It stops cleanly and does not restart by itself; it starts
  again at the next login when the start at login is on, or now with `systemctl --user start telemetry-relay`.
  Turn off (or on) the start at login runs `systemctl --user disable` (or `enable`) on the unit; it does not stop
  or start the running service.
- On macOS the same actions go through `launchctl`: Stop the service unloads the LaunchAgent
  (`launchctl bootout gui/<uid>/com.aiworkspace.telemetry-relay`), then the service stops cleanly; it starts again at
  the next login when the start at login is on, or now with
  `launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.aiworkspace.telemetry-relay.plist`, the command the
  page shows. The start at login is `launchctl disable` (or `enable`) `gui/<uid>/com.aiworkspace.telemetry-relay`, read
  back from `launchctl print-disabled`. With the start at login off, launchd refuses the bootstrap: run
  `launchctl enable gui/$(id -u)/com.aiworkspace.telemetry-relay` first, which turns it on again.

Only the screen's own page acts. The service answers only the host names `127.0.0.1:<port>` and `localhost:<port>`,
which stops a site that rebinds its DNS name to the loopback host, and an action needs a `POST` with the `Origin` of
the screen itself (`http://127.0.0.1:<port>` or `http://localhost:<port>`) and a JSON body. A page of another site,
a request with no `Origin`, a link or a form is refused with 403 and changes nothing; the refusal is in the log
with its route and reason. The page runs no inline script, and no other site can frame it.

The launcher "Telemetry Relay" of the applications menu runs `~/.local/bin/telemetry-relay-open`. With the service
running, it opens the screen in the browser, at `RELAY_UI_LISTEN` of the env file when it is a `127.0.0.1:<port>`
address, else at the default. With the service stopped, it shows a notification of the desktop, "Telemetry relay is
stopped", with the command that starts it: `systemctl --user start telemetry-relay`. It never starts the service
itself. On macOS, the app "Telemetry Relay" does the same: with `launchctl print` showing the service running, it
opens the screen at `RELAY_UI_LISTEN` of the env file as it was at install (a `127.0.0.1:<port>` address, else the
default); stopped, it shows a notification with the `launchctl bootstrap` command above.

## How to test

```bash
make check
```

It runs `gofmt`, `go vet`, the build and the tests, parses the scripts of `linux/` and `macos/` and runs
`linux/test-launcher.sh`, `linux/test-install.sh` and `macos/test-install.sh`, all of them on Linux or macOS. The tests start the receivers and fake destinations on free loopback ports: every
destination receives every item with the same fields (gRPC, http/protobuf and http/json sources), a destination
that refuses the connection keeps its items and does not delay the others, the refused items enter its dead letter
only after the dead letter time, a replay delivers them once the destination is back and a discard sends nothing,
and the queue and the dead letter survive a restart of the service. The tests of the networks load
`RELAY_ALLOWED_NETWORKS` (empty, a list, an invalid entry, `0.0.0.0` with and without it, the screen refused on
`0.0.0.0` in both cases) and give each receiver connections from given addresses: one from `127.0.0.1` or a listed
network is served, one from outside is closed with nothing read and nothing queued, and the log names it. The tests
of `RELAY_PLAINTEXT_NETWORKS` load plain `http://` destinations: an IPv4 and an IPv6 address inside the list are
accepted, and with no list, an address outside it or a host name they are refused with the message of step 6; an
invalid entry stops the start naming the setting, and the list never opens the receivers. The tests of
`RELAY_ENV_FILE` read an env file with comments, quotes and a repeated key into the settings and the `${VAR}` of the
headers, the environment winning over it; a missing file loads, and a bad one stops the start naming the line, never
a value.

The tests of the screen serve it on a free port over a running relay: a refusing destination shows as refusing with
its last error and its failed count growing; replay, discard and clear from the screen, and a discard or a clear
without the confirmation refused with nothing changed; stop ends the service and turning off the start at login
calls the control (a fake, never the real systemd), and the page shows the start command the service sends; and every refusal of the guard (another origin, no origin,
another host name, another content type, a `GET` on an action) answers 403 and changes nothing. The launcher's test
runs the open script with stub `systemctl`, `xdg-open`, `notify-send` and `gdbus` and a temporary env file: running,
it opens the screen's address; stopped, it shows the notification with the command and opens nothing. The installer's test runs `install-relay.sh` and
`uninstall-relay.sh` with a temporary home, XDG folders and workspace, a fake binary and stub `systemctl` and
`update-desktop-database`: the unit, the open script and the launcher get every placeholder filled with the paths of
that workspace and the unit is enabled and restarted; a file it did not write is refused and kept, and so is a
workspace path with a forbidden character or no destinations file, before anything is written; the uninstall removes
what it wrote and keeps the rest.

The macOS control is tested with a fake runner on any system: the start at login read from `launchctl print-disabled`
in its newer and older forms (a label absent is on), `enable` and `disable`, the stop that unloads the LaunchAgent and
then ends the service even when `launchctl` fails, and the choice of the controls by the system. The macOS installer's
test (`macos/test-install.sh`) runs `install-relay.sh` and `uninstall-relay.sh` with a temporary home and workspace, a
fake binary and fake `launchctl`, `codesign`, `osacompile`, `sips`, `iconutil`, `plutil` and `lsregister` that record
their calls: the binary signed with its identifier, the LaunchAgent with only the two paths in its environment (never
the credentials of the env file), XML-escaped, linted and loaded with `bootout`, `enable` and `bootstrap`; the app's
script with the screen's address and the notification's command, its icon, signed and registered; a LaunchAgent or
an app it did not write refused and kept, and each missing piece refused before anything is written; the uninstall
removing what it wrote and keeping the queues, the configuration and the log; and `make install` choosing `linux/` or
`macos/` by the system, any other refused.

By hand, after `make install`: `systemctl --user status telemetry-relay` shows it running, with no container
(`docker ps` lists nothing for it); after a restart of the machine and a login, it is running again. The launcher
of the applications menu opens the screen; after Stop the service in the screen, the launcher shows the
notification, and `systemctl --user start telemetry-relay` starts it again.

By hand on macOS, after `make install`: `launchctl print gui/$(id -u)/com.aiworkspace.telemetry-relay` shows
`state = running`, `codesign -dv ~/.local/bin/telemetry-relay` shows `Identifier=com.aiworkspace.telemetry-relay`, and
the log fills. "Telemetry Relay" is in Spotlight and Launchpad with the relay's icon and opens the screen; after Stop
the service, it shows the notification, and its command starts the service again.

## How to uninstall

```bash
make uninstall
```

It stops and disables the service and removes the unit, the binary and the launcher (the desktop file, its icon and
the open script); a unit, launcher or open script it did not write is kept and named. It keeps the queues, the dead
letters and the configuration of the custom layer. On macOS it unloads the LaunchAgent (`launchctl bootout`),
unregisters and removes the app, and removes the LaunchAgent and the binary; a LaunchAgent or an app it did not write
is kept and named, and the log `~/Library/Logs/telemetry-relay.log` stays too.

## How to deploy

Local only, on this machine: there is no cloud, server or cost. `make install` is the deployment.
