# Scripts sem cópia entre o produto e a manutenção

Status: planning (2026-12-05). Criticality: low.

## O que precisa evoluir

- A regra "sem cópia" está escrita para skills, regras, agentes e o índice da sessão (`CLAUDE.md` "Layout",
  `caw-layers`), mas não para scripts.
- `tests/caw-work.sh` (1620 linhas) e `workspace/scripts/aiwp-cmds.sh` (1414) fazem coisas parecidas (abrir clone,
  `run`, `status`, `close`, o commit de start), cada um com lógica própria.
- Objetivo: a lógica de um script com contraparte no produto vive no produto, e a manutenção o chama por um wrapper sem
  lógica própria; unificar os dois e o que mais houver nessa situação.

## Já feito, provisório

- Uma linha em `.claude/rules/scripts.md` ("CAW rules") faz o código novo já nascer assim (decidido no plano
  `index-json`, D-8). O request deste plano substitui essa linha pela regra definitiva (no produto ou na camada) e a
  remove.

## Fora daqui

- O script do índice (`index-json`) já nasce no produto e não espera este plano.
