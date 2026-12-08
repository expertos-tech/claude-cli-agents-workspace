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
