# telemetry-relay

- [What it is](#what-it-is)
- [How to run](#how-to-run)
- [How to test](#how-to-test)
- [How to uninstall](#how-to-uninstall)
- [How to deploy](#how-to-deploy)

## What it is

A local service of this Linux machine that receives OTLP telemetry (traces, metrics and logs) and sends every item,
as received, to every destination you list: the `observability` tool, another OTLP collector or an OTLP endpoint
of a service. Each destination has its own queue and its own dead letter, kept in a SQLite file, so a destination
that is slow or down never delays the others, and what was received and not delivered yet survives a restart of the
service or of the machine.

It is a Go service with no Docker. It listens only on the loopback host, on its own ports: OTLP/gRPC on
`127.0.0.1:24317` and OTLP/HTTP (protobuf or JSON) on `127.0.0.1:24318`. The `observability` tool keeps `4317` and
`4318`, and it can be one of the destinations. A source uses the relay only when you point it there. It starts by
itself at every login to the graphical session (`systemd --user`).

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

Prerequisites: Linux with `systemd --user` and a graphical session, Go (the version in `go.mod`) and `make`, which
only the build uses.

1. The destinations, in the custom layer: copy `destinations.example.json` to
   `custom/config/telemetry-relay/destinations.json` and list yours. Each one has a `name` (lowercase letters, digits
   and `-`), a `protocol` (`grpc` or `http`), an `endpoint` and, optionally, `headers` and a `timeout` (default
   `10s`). The endpoint is a base URL: OTLP/HTTP appends `/v1/traces`, `/v1/metrics` or `/v1/logs`; a gRPC one needs
   its port and no path. Plain `http://` is accepted only for a loopback host, so the telemetry never crosses a
   network unencrypted; any other host takes `https://`. Unknown fields stop the start.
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
   this workspace's custom layer, enables it for every login and starts it. It refuses to run with no destinations
   file, and to overwrite a unit it did not write. Running it again is safe; after changing the destinations or the
   env file, `systemctl --user restart telemetry-relay` applies them.
4. Point a source at the relay. For Claude Code, in its settings: `OTEL_EXPORTER_OTLP_PROTOCOL` `grpc` and
   `OTEL_EXPORTER_OTLP_ENDPOINT` `http://127.0.0.1:24317` (or `http/protobuf` and `http://127.0.0.1:24318`).

The queues and the dead letters live in `~/.local/state/telemetry-relay/relay.db` (`RELAY_STATE_DIR`), readable
only by you. The log goes to the journal: `journalctl --user -u telemetry-relay`; it names each refusal and its
error, each move to a dead letter, replay and discard, never the telemetry. A destination removed from the file keeps
its queued and dead letter items, named in the log at each start, until it comes back.

## How to test

```bash
make check
```

It runs `gofmt`, `go vet`, the build and the tests. The tests start the receivers and fake destinations on free
loopback ports: every destination receives every item with the same fields (gRPC, http/protobuf and http/json
sources), a destination that refuses the connection keeps its items and does not delay the others, the refused
items enter its dead letter only after the dead letter time, a replay delivers them once the destination is back and
a discard sends nothing, and the queue and the dead letter survive a restart of the service.

By hand, after `make install`: `systemctl --user status telemetry-relay` shows it running, with no container
(`docker ps` lists nothing for it); after a restart of the machine and a login, it is running again.

## How to uninstall

```bash
make uninstall
```

It stops and disables the service and removes the unit and the binary. It keeps the queues, the dead letters and the
configuration of the custom layer.

## How to deploy

Local only, on this machine: there is no cloud, server or cost. `make install` is the deployment.
