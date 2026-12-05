# O padrão `index.json` no projeto inteiro: manutenção e produto

Status: planning (2026-12-05). Criticality: low.

## O que precisa evoluir

- O plano `index-json` cria o padrão só para requests, planos e arquivo: um `index.json` por pasta de coleção, a única
  fonte da verdade, escrito só por um script do produto, lido pelo modelo só através desse script; nenhum `.md` guarda
  índice de arquivos, caminho ou status.
- O resto do projeto ainda guarda índices em `.md`, que o modelo lê inteiros e que divergem sem ninguém ver. Exemplos:
  - a seção "Reference" de `workspace/AGENTS.md`, de onde o hook `tests/caw-session-index.py` monta o índice da sessão
    (com a camada `.claude/session-index.md`);
  - as listas de skills (`workspace/rules/skills/`, 20), de scripts (`workspace/scripts/README.md`, 31 scripts), de
    ferramentas (`workspace/tools/`) e de documentos (`workspace/docs/README.md`, `docs/`);
  - os registros de decisão (`workspace/docs/decisions/`) e as revisões de `maintainers/reviews/`;
  - no produto instalado, o que vive em `custom/` além de requests e planos (projetos, POCs, ferramentas).
- Objetivo: levar o mesmo padrão a essas coleções, onde ele reduzir erro ou leitura, com o mesmo script, a mesma regra
  de leitura e o mesmo formato base.

## Por onde começar (a avaliar no plano completo)

- Primeiro, o índice da sessão: é o que toda sessão carrega e o que mais pesa em tokens.
- Cada coleção entra só se o índice dela trouxer ganho real (menos erro, menos leitura); uma lista curta e estável
  pode continuar em `.md`.
- Mexe em hooks e no que toda sessão carrega: esforço alto.

## Fora daqui

- Requests, planos e arquivo: plano `index-json`, do qual este depende (precisa estar em `dev` ou além).
- A unificação de scripts entre produto e manutenção: plano `scripts-no-copy`.
