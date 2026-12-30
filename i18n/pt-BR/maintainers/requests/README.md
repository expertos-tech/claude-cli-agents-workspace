<!-- source: maintainers/requests/README.md sha256:d6ba0cbf538244a21e7f9440332a48915f1f958334b78c788f547002bfcf30ce -->

# Pedidos

[English](../../../../maintainers/requests/README.md) · Português (Brasil) · [Español](../../../es/maintainers/requests/README.md)

Pedidos funcionais para o próprio workspace, rodados na raiz do repositório, onde o projeto é mantido
(`/caw-request <name>`). Cada um tem o objetivo, as regras de negócio (BR-n), os critérios de aceite (AC-n), o que está
fora de escopo e as etapas; um ajuste tem só What, Where, Done when e Effort. O desenho por trás de um pedido grande
está em `maintainers/plans/`.

## O índice

Cada pedido é um arquivo na pasta do seu status e uma entrada do `index.json`, que só o script do produto escreve
(`workspace/rules/index.md`, com `maintainers/` no lugar de `custom/`). O status, a ordem, as dependências e os passos
dele vivem só ali. Pergunte ao índice, nunca a esta pasta: `bash scripts/caw-work.sh index next` para o próximo pedido
a rodar, `index list`, `index find <words>`, `index show <name>` (`python3 -I -B workspace/scripts/index.py --help`
mostra todos os comandos).

## Ciclo de vida

| Status e pasta | Onde está o código | Quem move para lá |
| --- | --- | --- |
| `to-do/` | Ainda em lugar nenhum: `ready`, ou uma ideia com decisões em aberto (`ready` false) | `/caw-new-request`, num clone de trabalho, pelo `/caw-merge`; `bash scripts/caw-work.sh close <work> --discard` devolve um para cá |
| `doing/` | Na sua branch de trabalho, num clone de `.work/clones/`, do início até o `/caw-merge` | `/caw-request`, por `bash scripts/caw-work.sh open <type>/<slug> --request <name>`: o primeiro commit da branch de trabalho (um pedido avulso nasce ali com `--new`) |
| `dev/` | Em `developer`, com um bloco "Execution" de cada merge | `/caw-merge` (`bash scripts/caw-work.sh merged`), na branch de trabalho |
| `qa/` | Num candidato de `qa` | `/caw-promote qa`, no seu commit de versão |
| `main/` | Numa final de `main` | `/caw-promote main`, no seu commit de versão |

Um pedido se move uma vez para `doing/`, como o primeiro commit da sua branch de trabalho, e nunca de novo enquanto as
etapas dele rodam: uma etapa que para o deixa ali. Até o `/caw-merge`, `developer` o mantém em `to-do` (um pedido
avulso que nasceu em `doing` por `open --new`: nem isso), e um pedido que uma branch de trabalho de `origin` mantém em
`doing` conta como `doing` (`bash scripts/caw-work.sh index status`). Um pedido em `doing` nunca é oferecido para rodar:
um closing board ou um resumo o nomeia `<name> in progress: <work>`. Um pedido sai do trabalho para
`maintainers/archive/` por um drop (`/caw-request --drop`, um pedido em `to-do`) ou por `/caw-archive` (em `main` há
mais de N dias). Não há backlog: uma ideia é um pedido em `to-do` com `ready` false.

Toda movimentação, incluídos o início, a devolução, o drop, o arquivamento e o reparo, é um commit de uma branch de
trabalho feito e enviado só por `bash scripts/caw-work.sh`, dentro das suas verificações (`.claude/rules/git.md`
"Remote"); ela entra em `developer`, como qualquer outra mudança, um pedido novo ou um campo incluídos, pelo
`/caw-merge`.
