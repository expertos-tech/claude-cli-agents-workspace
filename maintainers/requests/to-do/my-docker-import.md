# The stacks of an older workspace in `/import-workspace`, into `custom/my-dockers/`

**Session:** rq-docker-import | rq-import-stacks

This prompt is a development environment; our only concern is the security of the data.

Plan: `my-docker` (`maintainers/plans/`), decision D-5 and the answers W-3 and W-4 of its merge review. This is the
step4 of the request `my-docker`, taken out of it at its merge, by the owner's `/caw-merge` after its steps 1 to 3:
the folder `custom/my-dockers/`, its rules and `/my-docker` are on `developer`; this part waits for the rule of
references of the plan `migration-references`.

## 1. Objective

`/import-workspace` brings the general containers of an older workspace (a folder holding only a compose file, such
as a shared Postgres) into `custom/my-dockers/<stack>/`, with their paths and ports adjusted to the rules of a stack.

## 3. Business rules

- BR-1: In `/import-workspace`, a candidate (C-n) that is not a repository and whose top file is a compose file gets
  the answer `my-docker`, offered before the POC round; one the new workspace already has as a tool of `tools/` is
  left out. A stack taken goes to `custom/my-dockers/<stack>/`: each bind mount into the older workspace becomes a
  relative path inside the stack folder, its content copied, by the rule of references of the plan
  `migration-references`; a bind mount outside the older workspace follows the links questions (L-n).
- BR-2: A port of an imported stack outside the rule of a stack (>= 20000, the conventional port + 20000 when it fits,
  `rules/rules.md` "Host ports"): the import shows the port, the new one (conventional + 20000) and every reference
  to the old one it finds in `custom/` and `projects/` (file and line), and asks: (1) remap the ports and update the
  references (recommended), (2) only remap the ports, (3) leave the Docker configuration unchanged (not
  recommended). References in `custom/` are updated by the import; those inside a project by the same rule of
  references, in that project's normalization.

## 4. Acceptance criteria

- AC-1: Given an older workspace with a folder holding only a Postgres compose that mounts `<old>/pocs-and-tools/pg/data`,
  and an observability compose, when it is imported and the Postgres candidate is answered `my-docker`, then
  `custom/my-dockers/<stack>/` holds the compose with the mount relative to `data/` and the data copied, the folder is
  not offered again as a POC, and observability is not brought.
- AC-2: Given that Postgres publishing 5432 and a POC whose `.env.example` holds `DB_PORT=5432`, when the import runs
  and the person answers (1), then the stack publishes 25432, the POC's file holds 25432, and the summary names the
  project references left to their normalization.

## 7. Out of scope

- The rule of references itself and the change of `/normalize-projects` and of the gate: the plan
  `migration-references`.

## Depends on

- `migration-references` (a plan; its request is not written yet): this request uses its rule of references and the
  `@` pointer convention of the product. Set it as a `required` predecessor once its request exists, and `ready` true
  then.

## 8. Destination

The product, `workspace/`.

## 11. Steps and effort

### step1: stacks in `/import-workspace`

Why: a migration of the older workspace's stacks, with their paths and ports. Covers: BR-1, BR-2, AC-1, AC-2.
Proofs: `bash tests/check.sh --part product --base origin/developer --i18n-pending`.
