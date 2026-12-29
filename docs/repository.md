# Repository

English · [Português (Brasil)](../i18n/pt-BR/docs/repository.md) · [Español](../i18n/es/docs/repository.md)

## Repository layout

| Path | What it is |
| --- | --- |
| `workspace/` | The product: `AGENTS.md`, `rules/`, `scripts/`, `tools/`, `docker/`, `docs/`, `assets/`, `templates/`, `VERSION`, `CHANGELOG.md`. This is what gets installed, with `components/scripts/` |
| `components/scripts/` | The standalone components the product's work area runs; an installed workspace receives them as `scripts/components/` |
| `CLAUDE.md`, `.claude/` | The maintenance of the repository, at its root: the process, rules, skills (`.claude/skills/caw-*`) and agents for whoever maintains the product, and the settings that keep the product's rules out of that session |
| `docs/` | The documentation of the repository: how to use the workspace, contribute, maintain and release it |
| `CHANGELOG.md` | The history of the repository: every change, with the product's changes as summaries ([releases](releases.md)) |
| `scripts/` | The maintenance's own scripts: the entry `caw-work.sh`, the root hooks, the gate `check.sh`, the map of proofs, the flow lab, `lib/`, `facade/` |
| `scripts/tests/` | The tests of each script of `scripts/` |
| `tests/` | The review fixtures and the test installation (`test-install.sh`) |
| `maintainers/` | The maintainers' work, in the open: plans, requests (one folder per status, `to-do/` to `main/`), the archive, each with its `index.json`, and reviews |
| `i18n/` | Translations of the documents and READMEs (`pt-BR`, `es`), with the same structure as the repository |
| `install.sh` | The installer |
| `tmp/` | Git-ignored scratch, deletable at any time: test installations, rehearsals, proofs |
| `.work/` | Git-ignored, what exists nowhere else: work clones (`.work/clones/`), `.work/request.md`, loose requests (`.work/requests/`), private notes (`.work/notes/`); and the checkout of `main` that `/caw-docker-deploy` runs from (`.work/deploy-main`) |
| `logs/` | Git-ignored logs of the maintenance, the local telemetry of `scripts/caw-telemetry.py` in `logs/telemetry/` among them ([maintenance](maintenance.md#local-telemetry-receiver)) |
