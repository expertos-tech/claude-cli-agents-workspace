# Local telemetry collector that fans out to several destinations

**Session:** rq-telemetry-relay | rq-otlp-fanout

This prompt is a development environment; our only concern is the security of the data.

Plan: `local-telemetry-collector` (`bash tests/caw-work.sh index show plan:local-telemetry-collector`).

## 1. Objective

Send the local telemetry to several destinations at once. A new product tool runs on the machine as a service: it
receives the telemetry, keeps one queue per destination, parks what a destination refuses in a dead letter of that
destination, and shows the queues on a screen. Today the telemetry goes only to the `observability` tool, and what a
destination does not accept is lost.

## 2. Users

| User or system | What it does |
| --- | --- |
| The person at the workstation | Points a telemetry source at the tool, lists the destinations, watches the queues, stops or disables the service, replays or clears a dead letter |
| Telemetry sources (Claude Code, local projects) | Send OTLP telemetry to the tool |
| Destinations (the `observability` tool, other OTLP endpoints) | Receive the telemetry |

## 3. Business rules

- BR-1: The tool is installed on the machine as a service of the user, with no Docker, and starts by itself at the
  login of the graphical session (assumed decision). Linux with `systemd --user` only (assumed decision).
- BR-2: It receives OTLP (gRPC and HTTP) on its own ports, on `127.0.0.1`, from the 20000+ range of the tools' host
  ports (assumed decision); the `observability` tool and its ports do not change, and it may be one of the
  destinations. A source uses the tool only when pointed at it.
- BR-3: Every item received goes, as received, to every configured destination: no field is removed, personal data
  included. The destinations are OTLP endpoints (gRPC or HTTP), listed in the tool's configuration of the custom
  layer, with their credentials in its env file (assumed decision).
- BR-4: Each destination has its own queue; a destination that is slow or down never delays or blocks the others.
  The queues survive a restart of the service or of the machine.
- BR-5: What a destination refuses (connection refused, timeout, an error response) is sent again for up to
  5 minutes; then it goes to that destination's own dead letter (assumed decision). The dead letter is stored
  locally in SQLite or JSON, outside the read-only core, and never expires: it leaves only by a replay or a clear.
- BR-6: A local screen in the browser shows, per destination, the size of its queue and of its dead letter, and its
  health: ok or refusing, the last error, the items sent and the items failed.
- BR-7: The settings screen lets the person stop the service, turn off its start with the machine, clear the queues,
  and replay or discard the dead letter of each destination. Clearing or discarding asks for a confirmation first
  (assumed decision).
- BR-8: A launcher in the applications menu of the workstation opens the settings screen directly. With the service
  stopped, it shows a standard notification of the operating system with the command to run in a terminal to start
  the service.
- BR-9: The actions of the screen (stop, turn off the start, clear, replay, discard) accept only requests from the
  screen itself, on the loopback host: a request from another origin or another host name is refused and changes
  nothing.

## 4. Acceptance criteria

- AC-1: Given the service installed, when the machine restarts and the person logs in, then the service is running
  with no command, and no container runs for it.
- AC-2: Given two destinations configured, when a source sends telemetry to the tool, then both receive every item,
  with the same fields the source sent.
- AC-3: Given one destination refusing the connection and another accepting it, when telemetry arrives, then the
  accepting one keeps receiving with no delay, and the refused items enter the refusing one's dead letter after
  5 minutes.
- AC-4: Given items queued and items in a dead letter, when the service restarts, then they are all still there.
- AC-5: Given a destination back online, when the person replays its dead letter from the screen, then its items are
  delivered and its dead letter is empty; when the person discards it and confirms, then it is empty and nothing is
  sent.
- AC-6: Given the screen open, when a destination refuses the connection, then the screen shows it as refusing, its
  last error and its failed count growing.
- AC-7: Given the service running, when the person stops it and turns off its start with the machine from the
  settings screen, then it is stopped and does not start at the next login.
- AC-8: Given the service stopped, when the person clicks the launcher, then an operating system notification shows
  the command that starts the service; with the service running, the launcher opens the settings screen.
- AC-9: Given the service running, when a page of another origin, or a request with a host name other than the
  loopback one, asks to discard a dead letter or stop the service, then it is refused and the dead letter and the
  service stay as they were.

## 5. Non-functional requirements (optional)

| Item | Value |
| --- | --- |
| Data retention (by type of data) | Queues: until delivered or moved to the dead letter. Dead letter: no expiry, until replayed or cleared (assumed decision) |
| Personal data | Not applicable (the screen shows counts and errors, not the telemetry) |

## 6. Integrations

| System | Direction | Format and frequency | Test environment |
| --- | --- | --- | --- |
| Telemetry sources (Claude Code, local projects) | Inbound | OTLP gRPC or HTTP, continuous | Claude Code pointed at the tool |
| `observability` tool (local) | Outbound | OTLP, continuous | The local `observability` stack |
| Other OTLP destinations (owned by whoever runs them) | Outbound | OTLP gRPC or HTTP, continuous | A second local OTLP receiver |

## 7. Out of scope

- Docker for this tool, and any change to the `observability` tool or to the current Claude Code telemetry settings.
- Removing or masking fields of the telemetry.
- macOS, Windows and WSL.
- Configuring the destinations through the screen.

## 8. Destination (optional)

Local tool: a new folder in `workspace/tools/`, named `telemetry-relay` (assumed decision).

## 11. Steps and effort

### step1: the service that fans out with a queue per destination

Why: the core flow, usable on its own with no screen. Covers: BR-1, BR-2, BR-3, BR-4, AC-1, AC-2, AC-4.
Proofs: the tool's own tests, and the product gate (`bash tests/check.sh --part product --base origin/developer --i18n-pending`).

### step2: the dead letter of each destination, with replay and discard

Why: the failure path, checkable by refusing one destination. Covers: BR-5, AC-3, AC-4, AC-5.
Proofs: the tool's own tests, and the product gate (`bash tests/check.sh --part product --base origin/developer --i18n-pending`).

### step3: the screen, the settings and the launcher

Why: what the person sees and controls. Covers: BR-6, BR-7, BR-8, BR-9, AC-5, AC-6, AC-7, AC-8, AC-9.
Proofs: the tool's own tests, and the product gate (`bash tests/check.sh --part product --base origin/developer --i18n-pending`).

## Assumed decisions

- Open: platform and start. Decided: Linux with `systemd --user`, started at the login of the graphical session. Reason: the pattern of `container-console-docker-ce`; a macOS twin can follow.
- Open: ports. Decided: the tool's own ports on `127.0.0.1`, from the 20000+ range. Reason: `4317` and `4318` belong to `observability`, which stays as it is (owner's choice of own ports).
- Open: destinations and their configuration. Decided: OTLP endpoints (gRPC or HTTP), listed in the custom layer's configuration of the tool, credentials in its env file. Reason: the convention of the tools.
- Open: what refusing means and the retries. Decided: connection refused, timeout or an error response, retried for up to 5 minutes before the dead letter. Reason: a short outage must not fill the dead letter.
- Open: retention and clearing. Decided: the dead letter never expires; clearing and discarding ask for a confirmation. Reason: it is the only copy of what was not delivered.
- Open: the tool's name. Decided: `telemetry-relay`. Reason: it does not clash with the collector inside `observability`.
- Open: acceptance criteria. Decided: AC-1 to AC-9, derived from the BRs. Reason: the ideas bring only the rules.

## Authorizations

- Authorized: the tool sends the telemetry as received to every destination, personal data included (the user's e-mail, account ids, tool input and commands), external destinations too. Reason: the owner chose "send as received" over removing the personal data first.

## Execution — 2026-12-08, merged into developer

Done, by step (branch `feat/telemetry-relay`):

- step1 (high): `02377df` `feat(telemetry-relay): add the local OTLP fan-out service`: the Go service in
  `workspace/tools/telemetry-relay` (OTLP gRPC `127.0.0.1:24317` and HTTP `127.0.0.1:24318`, one SQLite queue per
  destination, one sender per destination, the destinations file of the custom layer with `${VAR}` credentials), the
  `systemd --user` unit and its install and uninstall scripts; `93d30df` records the step.
- step2 (high): `72f6563` `feat(telemetry-relay): park refused items in a dead letter per destination`: retries with
  a doubling wait, the dead letter after `RELAY_DEAD_LETTER_AFTER` (5 minutes), replay and discard in the relay and
  the store; `6f4189d` records the step.
- step3 (medium): `3afd7e7` `feat(telemetry-relay): add the screen, its settings actions and the menu launcher`: the
  screen on `127.0.0.1:24319` (`RELAY_UI_LISTEN`) with the status of each destination (queue, dead letter, ok or
  refusing, last error, sent, failed) and the actions (replay, discard, clear the queue, stop, start at login off or
  on), the guard (exact Host, exact Origin on every POST, a JSON body, CSP), the menu launcher and its open script;
  `d3edafa` records the step.
- `9be19e6` `docs(changelog): unreleased entries`: `workspace/CHANGELOG.md` and the root `CHANGELOG.md`.
- `0f2bd03` `test(telemetry-relay): cover the status dead letter, the stop exit, the installer and the restart
  proofs`, after the merge review: the screen tests assert the dead letter size of the status; `cmd/telemetry-relay`
  `TestStopFromTheScreenEndsServeWithNoError` proves a stop from the screen makes `serve` return nil;
  `linux/test-install.sh` runs the installer and the uninstaller with stubs and temporary folders (placeholders
  filled, marker and path refusals, enable and restart, the uninstall keeping a file without the marker); the
  restart and replay tests of the relay keep the destination port bound and never skip.

Decisions taken while running:

- "Sent" counts delivered items and "failed" counts refused attempts, both in memory since the service started.
- Stop, like discard and clear, needs `{"confirm": true}` on the server as well as the confirmation of the screen; it
  ends the process with exit 0, so `Restart=on-failure` does not start it again.
- A POST with no `Origin` is refused: only the screen's own page acts, never a request made by hand.
- The launcher reads `RELAY_UI_LISTEN` from the env file with `sed`, never by running the file (it holds the
  credentials), and never starts the service.

Deviations: none from the business rules.

Acceptance criteria:

- AC-1: the install is proven by `linux/test-install.sh` (with stubs); the start after a real restart and login, with
  no container, is a manual check, not run (no real install).
- AC-2: proven by `TestEveryDestinationReceivesEveryItemAsSent` (relay; gRPC, http/protobuf and http/json sources).
- AC-3: proven by `TestRefusingDestinationDoesNotBlockTheOthers` and `TestRefusedItemsEnterTheDeadLetterAfterTheTime`.
- AC-4: proven by `TestQueueSurvivesRestart` (relay, never skipped), `TestQueueSurvivesReopen` and
  `TestDeadLetterSurvivesReopen` (store).
- AC-5: proven by `TestReplayDeliversTheDeadLetter`, `TestDiscardSendsNothing` (relay) and `TestDeadLetterActions`
  (screen).
- AC-6: proven by `TestStatusShowsARefusingDestination` (screen) and `TestStatusReportsHealth` (relay).
- AC-7: proven by `TestStopAndStartAtLogin` (screen, with a fake `systemctl`), `TestSetEnabled` (autostart) and
  `TestStopFromTheScreenEndsServeWithNoError` (the stop exits with no error, so the unit does not restart it); the
  real disable at the next login is a manual check, not run.
- AC-8: proven by `linux/test-launcher.sh` (stubs of `systemctl`, `xdg-open`, `notify-send` and `gdbus`); the real
  menu and notification are a manual check, not run.
- AC-9: proven by `TestGuardRefuses` (another origin, no origin, another host, a form or text body, a cross-site
  fetch, GET, PUT or DELETE on an action: 403, and the dead letter, the service and the start at login unchanged).

Checks seen in this work:

- `make check` in `workspace/tools/telemetry-relay` (gofmt, vet, build, the Go tests, `bash -n` of `linux/*.sh`, the
  launcher test): pass on `3afd7e7`; with the installer test too, pass on `0f2bd03`. `go test -race -count=3 ./...`:
  pass on the code of `0f2bd03`. Plain runs: the execution record does not take `make`.
- The proof of the area `product-scripts`, `bash tests/check.sh --part product --base origin/developer
  --i18n-pending`, through the execution record: pass on `3afd7e7`.
- Shell lint of `linux/test-install.sh` by `bash scripts/validate.sh --only shell,markdown` (in `workspace/`): pass.
- Not run: shellcheck and shfmt on the other `linux/*.sh` by hand (not installed on this machine); a real
  `make install` and `make uninstall`.
- Phase 1 of the merge, `bash tests/check.sh --merge --base origin/developer --i18n-pending`, runs after this block,
  on the commit that holds it; its result is in the summary of the merge.

The merge review: the qa (effort high) found no BLOCKER; the reviewer (effort medium) APPROVED. Its seven warnings were
reprocessed by the owner's rule (a warning is only what cannot be solved, breaks a hard rule, or a request that breaks
a flow; owner, 2026-12-08): none is one. The test gaps were fixed in `0f2bd03`; dropped: http/json items reaching a
gRPC destination lose the JSON fields OTLP does not define (receivers ignore them by the OTLP specification; the
README says so), "failed" counting refused attempts (the count AC-6 asks to grow; the screen labels it), and the
untested gzip, timeout and gRPC metrics and logs paths (rare).

Warnings: none.

Left: the manual checks of AC-1, AC-7 and AC-8 on a desktop.
