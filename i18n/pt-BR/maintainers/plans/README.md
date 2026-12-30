<!-- source: maintainers/plans/README.md sha256:8f4a347b81268d214713b8493b6924ee52bac3cfd1a843f8a5976e92a27ae339 -->

# Planos

[English](../../../../maintainers/plans/README.md) · Português (Brasil) · [Español](../../../es/maintainers/plans/README.md)

Os desenhos por trás dos pedidos em `maintainers/requests/`. Um plano diz o que construir e por quê; o pedido dele diz o
que precisa ser verdade quando estiver pronto. Leia o plano antes de rodar o pedido:
`bash tests/caw-work.sh index show <request>` o nomeia, e `index show plan:<name>` dá o caminho dele, também no
arquivo.

## O índice

Cada plano é um arquivo na pasta do seu status e uma entrada do `index.json`, que só o script do produto escreve
(`workspace/rules/index.md`, com `maintainers/` no lugar de `custom/`); o status, a criticidade e a prioridade dele
vivem só ali, nunca numa linha de status. Pergunte ao índice, nunca a esta pasta:
`bash tests/caw-work.sh index list --kind plan`, `index find <words>`, `index show plan:<name>`.

| Status e pasta | O que é | Quem move para lá |
| --- | --- | --- |
| `planning/` | Sendo escrito, ou esperando as respostas do dono e o `/caw-new-request` | `/caw-draft-prompt`, num clone de trabalho, pelo `/caw-merge`, que o dono digita quando o plano está pronto |
| `promoted/` | Virou um pedido, que a entrada dele nomeia; a partir daí o pedido é a verdade | `/caw-new-request`, na branch do novo pedido |

Um plano em `planning` sai do trabalho para `maintainers/archive/dropped/` por `/caw-draft-prompt --drop`; um plano em
`promoted` vai para o arquivo por `/caw-archive`; cada um é um commit de um clone de trabalho que entra em `developer`
por `/caw-merge`.
