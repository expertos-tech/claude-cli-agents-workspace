<!-- source: docs/repository.md sha256:ac34cada595af62c13d0b3c75c2de202240ad3bdbf7254913f9452c905efb482 -->

# Repositório

[English](../../../docs/repository.md) · Português (Brasil) · [Español](../../es/docs/repository.md)

## Estrutura do repositório

| Caminho | O que é |
| --- | --- |
| `workspace/` | O produto: `AGENTS.md`, `rules/`, `scripts/`, `tools/`, `docker/`, `docs/`, `assets/`, `templates/`, `VERSION`, `CHANGELOG.md`. É o que é instalado, com `components/scripts/` |
| `components/scripts/` | Os componentes independentes que a área de trabalho do produto roda; um workspace instalado os recebe como `scripts/components/` |
| `CLAUDE.md`, `.claude/` | A manutenção do repositório, na raiz dele: o processo, as regras, as skills (`.claude/skills/caw-*`) e os agentes de quem mantém o produto, e a configuração que deixa as regras do produto fora dessa sessão |
| `docs/` | A documentação do repositório: como usar o workspace, contribuir, mantê-lo e lançar uma release |
| `CHANGELOG.md` | O histórico do repositório: toda mudança, com as mudanças do produto em resumo ([releases](releases.md)) |
| `scripts/` | Os scripts da própria manutenção: a entrada `caw-work.sh`, os hooks da raiz, o gate `check.sh`, o mapa de provas, o flow lab, `lib/`, `facade/` |
| `scripts/tests/` | Os testes de cada script de `scripts/` |
| `tests/` | As fixtures de revisão e a instalação de teste (`test-install.sh`) |
| `maintainers/` | O trabalho de quem mantém o projeto, às claras: planos, pedidos (uma pasta por status, de `to-do/` a `main/`), o arquivo, cada um com o seu `index.json`, e revisões |
| `i18n/` | As traduções dos documentos e READMEs (`pt-BR`, `es`), com a mesma estrutura do repositório |
| `install.sh` | O instalador |
| `tmp/` | Rascunho ignorado pelo git, apagável a qualquer momento: instalações de teste, ensaios, provas |
| `.work/` | Ignorado pelo git, o que não existe em nenhum outro lugar: os clones de trabalho (`.work/clones/`), `.work/request.md`, pedidos avulsos (`.work/requests/`), notas privadas (`.work/notes/`); e o checkout de `main` de onde roda o `/caw-docker-deploy` (`.work/deploy-main`) |
| `logs/` | Logs da manutenção ignorados pelo git, entre eles a telemetria local de `scripts/caw-telemetry.py` em `logs/telemetry/` ([manutenção](maintenance.md#receptor-local-de-telemetria)) |
