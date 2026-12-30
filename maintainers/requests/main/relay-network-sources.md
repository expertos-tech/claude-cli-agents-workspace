# telemetry-relay receives from the local network when configured

**Session:** rq-relay-network | rq-relay-lan

This prompt is a development environment; our only concern is the security of the data.

## 1. Objective

Let other machines of the local network send telemetry to the relay. Today its OTLP receivers (gRPC and HTTP) listen
only on `127.0.0.1`, so only this machine can send. A setting, `RELAY_ALLOWED_NETWORKS`, lists the networks allowed
to send; the receivers may then listen on `0.0.0.0`, each connection is checked on entry, and the screen stays on
`127.0.0.1`, because the service controls are there. Where: `workspace/tools/telemetry-relay` (config, receivers,
`.env.example`, README), and this machine's installation.

## 3. Business rules

- **BR-1 The setting.** A new setting `RELAY_ALLOWED_NETWORKS` holds the list of networks allowed to send telemetry
  (comma-separated CIDR networks, e.g. `192.168.0.0/24`). Empty, the default, keeps today's behavior: only this
  machine sends, and `RELAY_GRPC_LISTEN` and `RELAY_HTTP_LISTEN` accept only the host `127.0.0.1` (today's
  `checkLoopback` in `internal/config/config.go`). Like every `RELAY_*` value, an invalid one stops the start.
- **BR-2 Receiving from the network.** With the list set, `RELAY_GRPC_LISTEN` and `RELAY_HTTP_LISTEN` may listen on
  `0.0.0.0`. Each connection to the gRPC and the HTTP receiver is checked on entry: accepted only if it comes from this
  machine (a loopback address) or from an address inside a network of the list. Any other is closed before any of its
  data is read, and the log names the refused address.
- **BR-3 The screen.** `RELAY_UI_LISTEN` stays on `127.0.0.1` always, with or without the list, because the service
  controls are there; the list never applies to the screen.
- **BR-4 Documentation and tests.** `.env.example` and the README explain `RELAY_ALLOWED_NETWORKS`; tests cover its
  configuration and the check of each connection.
- **BR-5 This machine's installation.** The git-ignored env file of the custom layer
  (`custom/env/telemetry-relay.env`) holds `RELAY_ALLOWED_NETWORKS=192.168.0.0/24` (the Wi-Fi network),
  `RELAY_GRPC_LISTEN=0.0.0.0:24317` and `RELAY_HTTP_LISTEN=0.0.0.0:24318`. Other machines of the network send to this
  machine's LAN address on `24317` (gRPC) or `24318` (HTTP); this machine keeps sending through `127.0.0.1`.

## 4. Acceptance criteria

- **AC-1 (BR-1)** Given `RELAY_ALLOWED_NETWORKS` unset or empty, when `config.Load` runs, then the defaults
  `127.0.0.1:24317`, `127.0.0.1:24318` and `127.0.0.1:24319` load as today, and `RELAY_GRPC_LISTEN=0.0.0.0:24317` or
  `RELAY_HTTP_LISTEN=0.0.0.0:24318` returns an error naming that setting (a Go test of `internal/config`).
- **AC-2 (BR-1)** Given `RELAY_ALLOWED_NETWORKS=192.168.0.0/24,10.20.0.0/16`, when `config.Load` runs, then the
  configuration holds both networks; given an entry that is not a CIDR network (e.g. `192.168.0.300/24` or `lan`),
  then `config.Load` returns an error naming `RELAY_ALLOWED_NETWORKS` (a Go test).
- **AC-3 (BR-2)** Given `RELAY_ALLOWED_NETWORKS=192.168.0.0/24`, when `config.Load` runs with
  `RELAY_GRPC_LISTEN=0.0.0.0:24317` and `RELAY_HTTP_LISTEN=0.0.0.0:24318`, then it loads with no error (a Go test).
- **AC-4 (BR-2)** Given the list `192.168.0.0/24`, when a connection reaches the gRPC or the HTTP receiver from
  `127.0.0.1` or from `192.168.0.42`, then it is accepted and its export is served (a Go test with the remote address
  given to the check, per receiver).
- **AC-5 (BR-2)** Given the list `192.168.0.0/24`, when a connection reaches the gRPC or the HTTP receiver from
  `192.168.1.42` or `10.0.0.5`, then it is closed with no byte read from it, nothing is queued, and the log has a line
  naming the refused address (a Go test with a connection that records its reads and the captured log, per receiver).
- **AC-6 (BR-3)** Given `RELAY_ALLOWED_NETWORKS` empty or set to `192.168.0.0/24`, when `config.Load` runs with
  `RELAY_UI_LISTEN=0.0.0.0:24319`, then it returns an error naming `RELAY_UI_LISTEN` (a Go test, both cases).
- **AC-7 (BR-4)** Given the delivered tool, when `.env.example` and the README are read, then both name
  `RELAY_ALLOWED_NETWORKS`, its empty default (this machine only), its CIDR list format, that it allows
  `0.0.0.0` for gRPC and HTTP, the refusal in the log, and that the screen stays on `127.0.0.1`; and
  `go test ./...` of the tool passes with the tests of AC-1 to AC-6.
- **AC-8 (BR-5)** Given the env file of BR-5 and the service restarted (`systemctl --user restart telemetry-relay`),
  when the listening sockets are listed (`ss -ltn`), then the service listens on `0.0.0.0:24317`, `0.0.0.0:24318` and
  `127.0.0.1:24319`, and on nothing else.
- **AC-9 (BR-5)** Given the installed service of AC-8, when a source of this machine exports through
  `http://127.0.0.1:24317` and another machine of `192.168.0.0/24` exports to this machine's LAN address on `24317` or
  `24318`, then both exports are served and reach the destinations.

## 7. Out of scope

- Encryption (TLS) or authentication of the receivers; the network list is the only check on entry.
- Any listen host for gRPC and HTTP other than `127.0.0.1` and `0.0.0.0`, and any change to the screen's address or
  its own guards.
- Firewall rules of the machine, and the configuration of the sources on the other machines.
- Changes to the destinations, the queues, the retries or the dead letters.

## 11. Steps and effort

### step1: the allowed networks, the check on entry, and this machine's installation

Why: one change, small enough for one step. Covers: BR-1 to BR-5, AC-1 to AC-9.
Proofs: the tool's own tests, and the product gate (`bash tests/check.sh --part product --base origin/developer --i18n-pending`).

## Execution — 2026-12-09, merged into developer

Done, by step (branch `feat/relay-network-sources`):

- step1 (high): `520cdd4` `feat(telemetry-relay): receive from the allowed networks of RELAY_ALLOWED_NETWORKS`:
  `internal/config` reads `RELAY_ALLOWED_NETWORKS` (CIDR list; an invalid entry stops the start), the receivers
  accept the host `0.0.0.0` only with the list set, the screen accepts only `127.0.0.1`; `internal/receiver/access.go`
  `Restrict` wraps the gRPC and HTTP listeners, closing a connection from outside loopback and the list before reading
  it and logging a Warn line with the refused address; `.env.example` and the README explain the setting.
- `7af7973` `fix(telemetry-relay): count a delivery after its entry leaves the queue`: a status read between the
  count and the delete showed the item delivered and still queued, which made `TestStatusShowsARefusingDestination`
  flaky; the delivery is now counted after the delete.
- `fabbfb2` `docs(changelog): unreleased entries`: `workspace/CHANGELOG.md` and the root `CHANGELOG.md`.
- After the qa of the merge: `a9f3ec9` `test(telemetry-relay): serve a connection from a listed network through
  serve`: `TestServeWithAllowedNetworksServesAllowedConnections` also sends one connection from `192.168.0.42` to
  each receiver through `serve` and expects its export served, so `serve` dropping the list fails it (the qa's
  mutant, checked); `50fbdbe` `fix(telemetry-relay): read the counts of a status before its queue`: `Status` read
  the queue before the delivered count, so a delivery between the two reads still showed the item queued;
  `TestStatusShowsARefusingDestination` then passed 100 runs in a row.
- BR-5, outside the repository: the git-ignored `custom/env/telemetry-relay.env` of this machine's workspace holds
  the three values, mode 600, and the service was reinstalled.

Decisions taken while running:

- Loopback addresses are always accepted, with or without the list, so this machine keeps sending through
  `127.0.0.1`.
- A refused connection is closed in the listener's `Accept`, before gRPC or HTTP reads anything from it; the log
  line names the receiver and the remote address.

Deviations: none from the business rules.

Acceptance criteria:

- AC-1: proven by `TestLoadWithoutAllowedNetworksKeepsLoopback` (config).
- AC-2: proven by `TestLoadAllowedNetworks` (config).
- AC-3: proven by `TestLoadReceiversOnAnyHostWithAllowedNetworks` (config).
- AC-4: proven by `TestAllowedConnectionsAreServed`, `TestRestrictAddresses` (receiver) and
  `TestServeWithAllowedNetworksServesAllowedConnections` (gRPC and HTTP, from loopback and from `192.168.0.42`,
  through `serve`).
- AC-5: proven by `TestRefusedConnectionsAreClosedUnread` (receiver: no byte read, the log line) and
  `TestServeRefusesConnectionsOutsideAllowedNetworks` (gRPC and HTTP, nothing queued).
- AC-6: proven by `TestLoadUIListenStaysLoopbackWithAllowedNetworks` (config, both cases).
- AC-7: `.env.example` and the README name the setting, its empty default, the CIDR format, `0.0.0.0`, the refusal in
  the log and the screen on `127.0.0.1`; `go test ./...` passes (below).
- AC-8: proven on this machine: after the reinstall, `ss -ltn` shows `0.0.0.0:24317`, `0.0.0.0:24318` and
  `127.0.0.1:24319`, and the journal shows `allowed_networks=[192.168.0.0/24]`.
- AC-9: this machine's part proven (`curl` of an OTLP/HTTP export to `127.0.0.1:24318` and to this machine's LAN
  address on `24318`: 200); an export from another machine of the network is pending, a manual check of the owner
  (with the firewall opened if the machine has one).

Checks seen in this work:

- `make check` in `workspace/tools/telemetry-relay` (gofmt, vet, build, the Go tests, `bash -n` of `linux/*.sh`, the
  launcher and installer tests): pass on `50fbdbe`; `go test -race -count=3 ./...`: pass on `50fbdbe`;
  `go test -count=100 -run TestStatusShowsARefusingDestination ./internal/screen`: pass on `50fbdbe`. Plain runs:
  the execution record does not take `make`.
- The proof of the area `product-scripts`, `bash tests/check.sh --part product --base origin/developer
  --i18n-pending`, through the execution record: pass on `50fbdbe`.
- Phase 1 of the merge, `bash tests/check.sh --merge --base origin/developer --i18n-pending`, runs after this block,
  on the commit that holds it; its result is in the summary of the merge.

The merge review: the qa (effort high) found one BLOCKER, a missing test of a listed network through `serve`, and one
WARNING, the order of the reads of `Status`; both fixed above.

Warnings: none.

Left: the export from another machine of the network (AC-9).
