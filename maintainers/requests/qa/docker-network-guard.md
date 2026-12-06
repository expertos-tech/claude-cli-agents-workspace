# Functional request: Docker never takes an address of the machine's network

**Project:** claude-cli-agents-workspace

This prompt is a development environment; our only concern is the security of the data.

**State:** ready. **Where it runs:** a work clone of this repository; it changes the product (`install.sh`, `aiwp`,
the start hooks, every script that publishes to Docker or creates a Docker network, `guard-bash`,
`workspace/rules/security.md`, the skills that publish, the docs) and this repository's test installation and
`/caw-docker-deploy`. Design: `maintainers/plans/docker-network-guard.md`. Source: the owner, 2026-11-30, after a
task copy's network took the address of the home router and cut the machine's network. Runs before round 0.

## 1. Objective

A Docker network must never take an address of a network the machine uses. The installer leaves Docker installed
and set to an uncommon address range; every session starts by checking for a conflict; while one exists, nothing is
published to Docker, and the person chooses to fix it or to go on, with a temporary playground that runs without
Docker in place of a blocked publication.

## 3. Business rules

- BR-1: The installer requires a Docker engine. With none answering, it offers to install one (the default) or to go
  on without Docker: Colima on macOS, Docker CE on Linux and WSL. Without Docker the install finishes, and a feature
  that needs Docker says so when used.
- BR-2: On a new or an existing engine, the installer sets Docker's default address pools to an uncommon range,
  `10.213.0.0/16` in `/24` blocks, or the next range of a short list when that one collides with a network of the
  machine. A pool already set that lies outside `192.168.0.0/16` and collides with nothing is kept. It asks before
  restarting Docker, saying that running containers stop.
- BR-3: The network check exits `0` when no Docker engine answers or nothing collides, and `1` with a message naming
  each conflict when the pools are not set or lie in `192.168.0.0/16`, or a Docker network or pool overlaps a network
  of the machine (its on-link routes, its addresses, its gateway, its DNS servers).
- BR-4: The check runs at every session start. On `1`, box A of the plan is shown in the terminal at once, even when
  the session cannot reach the AI service: an upper-case title in the person's language ("DOCKER NETWORK
  CONFLICT"), what collides, the risk, the cause and what the fix does. The first reply asks: 1. Fix, 2. Go on
  without fixing. "Go on" shows message B of the plan: nothing is published to Docker while the conflict lasts,
  because if the machine's network goes down the agent loses the AI service and can fix nothing; `aiwp network --fix`
  fixes it later.
- BR-5: Fix: removes the conflicting networks of the workspace's task copies and moves the pools of Docker (Colima or
  the installed engine) to the range of BR-2, asking before the restart. A conflicting network of another project is
  not removed: the message names it with the command to remove it. When the fix needs the administrator password, the
  agent runs nothing and shows message D of the plan: the command, to run in a terminal outside Claude Code, because
  a session cannot take a password. Then the check runs again.
- BR-6: Every publication to Docker runs the check first: the task copy at the end of a wave, `/docker-deploy` and
  `rollback` of the final stack, `/run-tools`, Sonar, and in this repository `/caw-docker-deploy`,
  `/caw-test-install` and every test that creates a Docker network (`tests/test-caw-work.sh`, the product's script
  tests); a new publication point joins it. On `1` it stops with box C of the plan ("DOCKER PUBLISHING
  BLOCKED"): 1. Fix, then publish; 2. Run without Docker, for the task copy and the final stack; for the tools, Sonar
  and `rollback`, 2 is "do not publish now". The workspace's own containers (validations, gate, gitleaks, the Sonar
  scanner) are not publications: they run as they do today, and the check never stops them.
- BR-7: Run without Docker: a temporary playground in `tmp/playground/<work>/<clone>/`, the app on a free port of the
  machine; runtimes, services (a database, for example) and dependencies in portable versions, downloaded into and
  run from that folder; nothing installed on the machine. It starts what it can and names each service with no
  portable version, left out. `/merge` and `close` destroy it, as they destroy a copy.
- BR-8: Two hard rules in `workspace/rules/security.md`, refused by the scripts and `guard-bash`: publishing to
  Docker or creating a Docker network while the check fails; the agent changing the machine's network (interfaces,
  routes, firewall, DNS, the network service). Docker's network configuration changes only through the fix of BR-5,
  which `aiwp network --fix` also runs from a terminal with no session; `aiwp network` runs the check.

## 4. Acceptance criteria

- AC-1: Given a machine with no Docker, when the installer runs, then it offers Colima (macOS) or Docker CE (Linux,
  WSL) and finishes either way.
- AC-2: Given Docker with no pool set, when the installer runs and the person confirms the restart, then the pools
  are those of BR-2 and a new network takes its addresses there; a safe pool already set stays as it was.
- AC-3: Given a Docker network that holds the machine's gateway, when a session starts, then box A shows before the
  first reply, and the reply asks 1 or 2; given no Docker answering, nothing is shown.
- AC-4: Given the answer 1 and a fix that needs no password, when it ends, then the check exits `0`, the conflicting
  copy networks are gone, and a conflicting network of another project is still there and named.
- AC-5: Given a fix that needs the administrator password, when the person answers 1, then the agent runs nothing
  and shows the command for a terminal outside Claude Code.
- AC-6: Given the check failing, when a task copy, `/docker-deploy` or `/run-tools` would publish, then no network
  is created and box C is shown; a gate run still passes.
- AC-7: Given box C answered 2 for a project with a database service, when the playground starts, then the app runs
  from `tmp/playground/` with portable runtimes and services inside it, nothing installed outside it, each service
  with no portable version named; `close` removes it.
- AC-8: Given the agent, when it runs a command that changes an interface, a route, the firewall or DNS, then
  `guard-bash` refuses it; `aiwp network --fix` is allowed.

## 7. Out of scope

- A lifetime limit for a task copy: the check and the block prevent the problem; a change made by hand is the
  person's, after the warning.
- The person's own projects started by hand in a terminal.
- A fixed subnet per network in the task copy.

## 11. Steps and effort

| Step | Effort | Why |
| --- | --- | --- |
| Installer: Docker present, pools set | high | the installer, system packages |
| The check, `aiwp network`, box A and the start question | high | a hook |
| The fix, box C at every publication, the hard rules in `guard-bash` | high | hooks, security rules, a destructive step |
| The playground without Docker | high | runs on the machine, downloads portable versions |
| Docs, the test installation, `/caw-docker-deploy`, the repository's tests | medium | clear scope |

The subagents of each step run with the step's effort, passed in the call.

## Assumed decisions

- Open: the uncommon range. Decided: `10.213.0.0/16` in `/24` blocks, then a short list; a safe pool already set is
  kept. Reason: outside home ranges and Docker's defaults.
- Open: what the fix removes. Decided: only the networks of the workspace's task copies; others are named. Reason:
  another project's network is not the workspace's.
- Open: option 2 where no playground makes sense. Decided: "do not publish now" for the tools, Sonar and `rollback`.
  Reason: they are not the project's app.
- Open: acceptance criteria. Decided: AC-1 to AC-8, derived from the BRs. Reason: the ideas bring the rules.

## Authorizations

- Authorized: the installer installs Docker and changes and restarts its configuration, and the fix changes Docker's
  network configuration. Reason: the owner's answers to the plan.
- Authorized: the playground downloads portable runtimes and services into `tmp/playground/` and runs the app on
  the machine without Docker's isolation. Reason: the owner's answer, "sobe o que dá, sempre com versões portable".

## Execution — 2026-12-01, merged into developer at this merge

### Done, by stage

1. Installer, Docker present and pools set (BR-1, BR-2), effort high: `scripts/docker-network.py` (`check`,
   `setup`), `install.sh` requires a Docker engine, offers Colima (macOS) or Docker CE (Linux, WSL) or to go on
   without, and sets the pools, keeping a safe one (526fcd8).
2. The check, `aiwp network`, box A and the start question (BR-3, BR-4), effort high: boxes A, C and messages B, D
   in English, Portuguese and Spanish; the `SessionStart` hook (`session-start`); box A printed by the `aiwp`
   opening before claude starts; `aiwp network [--fix]` (94daa59).
3. The fix, box C at every publication, the hard rules (BR-5, BR-6, BR-8), effort high: `fix` and `guard`; the guard
   first in `aiwp-cmds.sh up`, `deploy`, `rollback`, `run-tools` and `sonar.sh up`, and again after the networks
   exist; the skills that publish and the wave board handle box C (f8b8cc9); two rows in `rules/security.md`,
   enforced by `guard-bash`; review fixtures f10 and f11 (889136f).
4. The playground without Docker (BR-7), effort high: `scripts/playground.py`, `aiwp-cmds.sh playground`, destroyed
   by `close` and `_destroy-copies` (53c20ec).
5. Docs, the test installation, `/caw-docker-deploy`, the repository's tests, effort medium (0f4743b, 82a8b58).

- The fixes of the stage's warnings board: 7acc07e (W-1, W-2), 14a729f (W-3), afee3c3 (W-4). Changelogs: c77d586.

### Decisions taken while running

- Exit code 3 means "blocked, the person decides" in `setup`, `fix`, `guard` and the publishing commands.
- A guard that does not answer in time blocks the publication (exit 3); `guard-bash` asks when its check does not
  answer, and stays silent when no Docker engine answers.
- The post-check after a publication (the plan's "verificação posterior", D-3) runs after `up`, `deploy` and
  `rollback`: a network of that group that collides goes down at once.
- `guard-bash` also denies `docker compose watch` and `docker swarm init|join` under a conflict. It does not deny the
  commands that control the Docker engine (`systemctl` or `service` of docker and containerd, `colima`, `dockerd`):
  the check is about the network (plan D-16, the merge board's W-2).
- Pools: after the four `10.x` candidates, `192.168.255.0/24` in `/28` blocks, for a VPN that routes all of
  `10.0.0.0/8`; a pool inside it is the one exception to the rule on `192.168.0.0/16` (plan D-15, the merge board's
  W-1). `aiwp network --fix --yes` passes `--yes` to the fix (W-3).
- The playground checks the OpenPGP signature of each download whose source signs it, against signer fingerprints
  pinned in the code, in a throwaway keyring; `gpg` is needed for those, and without it the download stops with how
  to install it. Checksum only: python-build-standalone (no signature) and the embedded-postgres binaries (their
  signing key is an encryption-only subkey that expired in 2020) (W-4).
- The playground of a final stack is `aiwp-cmds.sh playground <repo>`, in `tmp/playground/final/<repo>/`, removed by
  `playground --destroy <repo>`. Every app is told to listen on 127.0.0.1, and one listening on another address is
  stopped (W-1).
- The owner answered `fix` to every warning of the stage's board (W-1 to W-4).

### Deviations

- `agent-copy.py` is unchanged: the post-check lives in `aiwp-cmds.sh`.
- Beyond the request: deny rules for `Edit` of `/etc/docker/**`, `~/.docker/daemon.json`,
  `~/.config/docker/daemon.json` and `~/.colima/**/colima.yaml` in `rules/agents/settings.json`, because
  `guard-bash` sees only the Bash tool.
- `tests/test-caw-work.sh` uses a fake Docker except one test, which now runs the check first; the suites that fail
  on a conflict also include `guard-bash` (its real-Docker test creates networks).
- Before the Go fix of W-2, a real playground run regenerated two files of the owner's Go telemetry under
  `~/.config/go/telemetry/local/`; the files the runs created outside the folder were removed.

### Acceptance criteria

- AC-1: proven by scenario tests of the `aiwp` suite with fake Docker, brew, colima, curl and sudo; no real Docker
  install was run.
- AC-2: proven by scenario tests (unset pools written, the next candidate on a collision, a safe pool kept) and by
  the test installation on this machine (the safe pool `10.200.0.0/16` kept).
- AC-3: proven in the test installation with a simulated conflict: the `aiwp` opening printed box A before claude
  started, and the first reply of a headless session showed it and asked 1 or 2; no Docker answering: nothing shown
  (suite).
- AC-4, AC-5: proven by scenario tests with a fake engine (copy networks removed, another project's network kept and
  named with its command, exit 3 and message D in a session with a root-owned configuration).
- AC-6: proven by scenario tests (`up`, `deploy`, `rollback`, `run-tools`, `sonar` refused with exit 3, no network
  created, box C); the validation containers never run the guard, and the suite's `validate` passed.
- AC-7: proven by real runs: PostgreSQL and MariaDB with Python, MongoDB with Node, Node, Go, a static site, Java
  with Maven and with the Maven wrapper; redis left out and named; `close` removed it with no process left. Not run
  for real: macOS, arm64, the Gradle wrapper, MongoDB for Ubuntu 22.04 and Debian 12.
- AC-8: proven by the installed `guard-bash` (route, nmcli, a write to `/etc/docker/daemon.json` and a network
  creation under a conflict denied; `ip route show` and `aiwp network --fix` not denied) and its suites.

### Checks

- `bash tests/check.sh --base origin/developer --i18n-pending`: PASS (repo-terms skipped: no terms list; 50
  translations pending until the release).
- `/caw-test-install`: PASS; markdownlint of the changed Markdown outside `workspace/`: no issue.

### Warnings

- Stage board: W-1 fix in 7acc07e, W-2 fix in 7acc07e, W-3 fix in 14a729f, W-4 fix in afee3c3.
- Merge board: W-1 fix in 5576b62, W-2 fix in 5576b62, W-3 fix in 5576b62, W-4 fix in 72dcef0.

### Left

- Nothing of the request. The Node.js releaser key `655F3B5C1FB3FA8D1A0CA6BDE4A7D232B936D2FD` is not pinned, since no
  release signed by it was seen: a Node.js release it signs is refused by the playground until the key is added.
