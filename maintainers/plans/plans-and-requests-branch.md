# plans-and-requests-branch.md

Status: draft (2026-12-04). Criticality: high.

Decidido pelo dono (2026-12-04): D-1. Abertas: D-2 a D-6. Request: nenhum ainda.

## Problema

- `/caw-draft-prompt` e `/caw-new-request` gravam planos e requests direto na raiz, que fica em `developer`, e não
  fazem commit: o commit fica para quando o dono pedir (`/caw-commit`) ou para o próximo `/caw-merge` sem clone.
- A raiz é compartilhada por todas as sessões. Um arquivo solto de uma sessão:
  - trava as outras: `bash tests/caw-work.sh start` recusa com "file(s) not committed at the root";
  - entra no commit de outra sessão: o `/caw-merge` sem clone commita tudo o que está pendente na raiz;
  - não existe para o `/caw-request`, que só enxerga `origin/developer`.
- Esses commits entram em `developer` sem branch e sem commit de merge.
- O modo raiz do `/caw-merge` (`.claude/skills/caw-merge/SKILL.md`, "Where the session is") é o que leva esses
  arquivos para o remoto.

## Objetivo

Nenhuma ação do workspace, seja manutenção ou produto, deixa arquivo não commitado ou fora do remoto na raiz em
`developer`, `qa` ou `main`.

## Decisão D-1 (do dono)

Criar um plano ou um request segue o mesmo fluxo de qualquer tarefa:

- a skill lê o contexto, abre um clone com um branch de trabalho nomeado por ele (`bash tests/caw-work.sh open
  docs/<slug>`), grava ali e commita a cada gravação; os hooks do clone fazem o push depois da varredura de termos;
- entra em `developer` por `/caw-merge`, com a suíte e a revisão, como todo mundo;
- não há branch fixo, nem exceção nova à regra "`developer` só anda pelo `/caw-merge`", nem mudança no git-flow.

Descartados: um branch fixo `feat/plans-and-requests` (concorrência entre sessões no mesmo branch e conflito com o
git-flow) e o commit direto em `developer` por script (uma segunda exceção à regra dura).

## Desenho

- `/caw-draft-prompt` e `/caw-new-request`: abrem o clone antes da primeira gravação (ou reaproveitam o clone da
  conversa, para as mudanças seguintes) e commitam por path (`docs(plans)`, `docs(requests)`). O resumo termina com
  `➜ Next: /caw-merge` do clone; o `/caw-request` vem depois do merge.
- `/caw-merge`: o modo raiz sai; sem clone, recusa e explica. A raiz só recebe fast-forward de `origin/developer` e o
  commit de início ou de devolução do `caw-work.sh`, que já sai com push.
- `/caw-commit` na raiz: recusa e aponta o fluxo do clone.
- `.claude/rules/git.md`, `.claude/rules/process.md` passos 2 e 3, `CLAUDE.md` "The maintenance process".

## Decisões abertas

- **D-2. Quando o request pode rodar.** Sugestão: como hoje, só depois de entrar em `origin/developer`. Isso exige um
  `/caw-merge` do plano ou request, com revisão.
- **D-3. Planejar e executar no mesmo clone.** Sugestão: não. O plano e o request entram primeiro e depois o
  `/caw-request` abre o clone dele. Alternativa: o `/caw-request` continua no clone do request, com um merge só, mas
  aí o commit de início não acha o request em `origin/developer`.
- **D-4. Produto, `custom/`.** O `/draft-prompt` e o `/new-request` do produto já fazem commit e push a cada gravação,
  direto no branch do checkout de `custom/`, então nada fica solto. Sugestão: manter. Alternativa: o mesmo fluxo de
  clone, com `/merge`. O checkout de `custom/` é a camada viva das regras, por isso a gravação nunca troca o branch
  dele.
- **D-5. Aviso de arquivo solto.** Sugestão: um hook `Stop` que só avisa, na raiz da manutenção e, no produto, em
  `custom/` e nas raízes de `projects/` em `developer`, `qa` ou `main`. Alternativa: não ter aviso; ou bloquear o
  fim da sessão.
- **D-6. Tamanho.** Sugestão: um request `feature` em duas etapas: as skills e o `/caw-merge` (medium); o hook
  (high), se a D-5 ficar.

## Fora do escopo

- O fluxo `developer → qa → main` (`git-flow.md`).
- Os arquivos que o git ignora na raiz (`tmp/`, `logs/`, `.claude/*.local.*`).
