# A home for general containers: `custom/my-docker/` and `/my-docker`

**Session:** rq-my-docker | rq-docker-stacks

This prompt is a development environment; our only concern is the security of the data.

Plan: `my-docker` (`maintainers/plans/`), decisions D-1 to D-5.

## 1. Objective

Give the person's general containers (shared services and third-party images, such as Postgres, Redis or Kafka used
by several projects) a standard folder, `custom/my-docker/<stack>/`, and a skill, `/my-docker`, that lists, starts
and stops them. `/import-workspace` brings the stacks of an older workspace into it, and a folder that is not empty
at install time is reported clearly.

## 3. Business rules

- BR-1: A workspace has `custom/my-docker/`, created by `aiwp new` and `aiwp update`, with a README that states the
  rules of a stack; the rules also go into the workspace rules (layout and host ports).
- BR-2: A stack is `custom/my-docker/<stack>/` with its own compose project, `my-docker-<stack>`; its filled `.env`
  lives in `custom/env/my-docker-<stack>.env`, never in the stack folder.
- BR-3: A stack never mounts an absolute host path: a bind mount is relative and inside its stack folder; a new stack
  keeps data in named volumes; data of a bind mount (imported stacks only) lives in `<stack>/data/`, ignored by git.
- BR-4: A stack's host ports follow the POC rule (>= 20000, the conventional port + 20000 when it fits) and are listed
  in the host ports table of `custom/projects.md`.
- BR-5: `/my-docker` lists the stacks with checkboxes, starts the ticked ones and, with `--down`, stops them; it reuses
  the logic of `/run-tools` (busy port, missing configuration, Docker network guard, image rollback, stop never
  deletes a volume), shared with it, never copied. A stack that breaks BR-3 is refused with the reason; the others
  start.
- BR-6: A new stack is written by Claude in a session, by the rules of BR-1 to BR-4; there is no scaffold command.
- BR-7: `/import-workspace` finds each Docker stack of the older workspace (a compose file outside a project
  repository); a stack the new workspace already has as a tool of `tools/` is left out; the others go to
  `custom/my-docker/<stack>/`, each bind mount into the older workspace rewritten to a relative path inside the stack
  folder with its content copied; a bind mount outside the older workspace stays as it is and is listed in the import
  report as pending.
- BR-8: The installer and `aiwp new` accept only an empty folder; when it is not empty, the message stands out and
  shows the folder, the entries found in it and what to do (empty it or pick another folder).

## 4. Acceptance criteria

- AC-1: Given a new workspace, when `aiwp new` ends, then `custom/my-docker/README.md` exists; given an older
  workspace without it, when `aiwp update` ends, then it exists.
- AC-2: Given a stack with a bind mount to an absolute path, when `/my-docker` starts it, then that stack is refused
  naming the mount, and another valid stack ticked with it starts.
- AC-3: Given a valid stack whose port is busy, when it is started, then it is refused naming the port, as in
  `/run-tools`.
- AC-4: Given a stack that is up, when `/my-docker --down` stops it, then its containers stop and its volumes and
  images remain.
- AC-5: Given an older workspace with a Postgres compose mounting `<old>/pocs-and-tools/pg/data` and an observability
  compose, when it is imported, then `custom/my-docker/<stack>/` holds the Postgres compose with the mount relative to
  `data/` and the data copied, observability is not brought, and the report lists every mount left pending.
- AC-6: Given a target folder holding `projects/` and `.history/`, when the installer or `aiwp new` runs, then it
  stops with a highlighted message naming the folder and both entries, and nothing is created.

## 7. Out of scope

- Warning about containers before the Docker restart, or checking the folder again after it (D-4).
- A scaffold command for a new stack (D-3).
- Changing `/run-tools` beyond moving its shared logic into the common module.

## 8. Destination

The product, `workspace/`, and `install.sh`.

## 11. Steps and effort

### step1: the folder and its rules

Why: the layout every other step uses, created by install and update. Covers: BR-1 to BR-4, BR-6, AC-1. Proofs:
`bash tests/test-install.sh`, `bash tests/check.sh --part product --base origin/developer --i18n-pending`.

### step2: the `/my-docker` skill

Why: list, start and stop, on logic shared with `/run-tools`. Covers: BR-5, AC-2 to AC-4. Proofs:
`bash tests/check.sh --part product --base origin/developer --i18n-pending`.

### step3: stacks in `/import-workspace`

Why: a migration of the older workspace's stacks, with their paths rewritten. Covers: BR-7, AC-5. Proofs:
`bash tests/check.sh --part product --base origin/developer --i18n-pending`.

### step4: the message of a folder that is not empty

Why: the installer. Covers: BR-8, AC-6. Proofs: `bash tests/test-install.sh`,
`bash tests/check.sh --part product --base origin/developer --i18n-pending`.

## Assumed decisions

- Open: how stacks group in the container console. Decided: one compose project per stack. Reason: stacks start and
  stop on their own.
- Open: the restart policy of a stack. Decided: free. Reason: with no absolute bind mount, a restart recreates no host
  folder.
- Open: acceptance criteria. Decided: AC-1 to AC-6, derived from the BRs. Reason: the plan brings only the rules.
