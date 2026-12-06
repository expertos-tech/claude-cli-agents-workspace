# plans-and-requests-branch.md

Status: request: maintainers/requests/plans-and-requests-branch.md (2026-12-04). Criticality: high.

Decidido pelo dono (2026-12-04): D-1 a D-6; D-7 em 2026-12-06. Request: `maintainers/requests/plans-and-requests-branch.md`.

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
`developer` ou `main` (e `qa`, quando o `git-flow` existir).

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

## Decisões do dono (2026-12-04)

- **D-2.** Um request só roda depois de entrar em `origin/developer`, pelo `/caw-merge` do seu clone.
- **D-3.** Mesmo fluxo de qualquer execução. O `/caw-draft-prompt` e o `/caw-new-request` do mesmo assunto podem
  usar o mesmo branch: o rascunho não precisa de merge antes do request.
- **D-4.** Sempre num branch de trabalho, também no produto: o `/draft-prompt` e o `/new-request` gravam num clone
  de `custom/` e entram pelo `/merge`, nunca no checkout de `custom/`.
- **D-5.** Sem aviso de arquivo solto: o fluxo (clone, commit, merge) já evita, e o que escapar fica para o humano
  decidir.
- **D-6.** Sem hook.
- **D-7.** (2026-12-06) Exceção, para seguir sem esperar o fim da homologação do `git-flow`: o request roda sobre o
  código da branch `feat/git-flow`; o clone (`feat/plans-and-requests-branch`) abre a partir de `developer` e puxa
  `origin/feat/git-flow`, de novo antes de cada etapa; quando o `git-flow` entrar em `developer`, a branch de trabalho
  volta a sincronizar só com `developer`. **Regra mandatória:** o `/caw-merge` deste trabalho só roda depois que o
  `git-flow` chegar em `developer`.

## Fora do escopo

- O fluxo `developer → qa → main` (`git-flow.md`).
- Os arquivos que o git ignora na raiz (`tmp/`, `logs/`, `.claude/*.local.*`).
