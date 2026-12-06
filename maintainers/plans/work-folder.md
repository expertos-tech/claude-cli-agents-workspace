# Pasta `.work` para o que não pode ser apagado, `tmp/` só para o descartável

Status: request: maintainers/requests/work-folder.md (2026-12-06). Criticality: high.

## Contexto

- Hoje muita coisa importante usa a pasta `./tmp`.
- `tmp/` deveria poder ser apagada a qualquer momento, sem preocupação; com o que é importante dentro dela, isso não é
  possível.

## Instruções

### Separar o importante do descartável

- Tirar de `./tmp` tudo o que não pode ser apagado a qualquer momento sem preocupação.
- `./tmp` fica só com o que pode ser apagado a qualquer momento.

### A nova pasta `./.work`

- O que não pode ser apagado passa a usar a nova pasta `./.work`.
- `./.work` entra no `.gitignore`.

## Orientações finais

1. Avalie esta proposta antes de agir sobre ela.
2. Pergunte quando houver dúvida.
3. Pesquise as boas práticas na web só com termos genéricos: nunca o nome de uma empresa, cliente ou projeto, um
   caminho ou uma URL interna numa busca.
4. Não se prenda só a este texto: evolua a ideia e proponha melhorias.
5. Lacunas encontradas:
   - Vale só para a raiz (a manutenção) ou também para o produto? Um workspace instalado usa `tmp/work`,
     `tmp/worktrees`, `tmp/qa` e `tmp/playground`, e `tmp/` está na lista de pastas graváveis de
     `workspace/scripts/aiwp.sh`; mudar o produto é uma regra de `.claude/rules/product.md` e pede decisão do dono.
   - O que conta como "não pode ser apagado"? Candidatos de hoje: os clones de trabalho (`tmp/work/`), o
     `tmp/request.md` de um estágio parado, as análises privadas (`tmp/analyses/`), os rascunhos de pedidos
     (`tmp/pending-requests/`), notas e handoffs soltos. E as instalações de teste (`tmp/test-install/`) e as cópias de
     importação (`tmp/import-*`, vários GB): descartáveis?
   - Como fica a estrutura de dentro? Os clones em `.work/<data>-<slug>/` direto, ou em `.work/work/...`, com
     subpastas por tipo (`analyses/`, `requests/`, `notes/`)?
   - O que acontece com os clones abertos hoje (`git-flow`, `index-json`, `plans-and-requests-branch` e o deste plano)?
     Mudam de lugar na hora, ficam em `tmp/work/` até o merge, ou o script aceita os dois lugares por um tempo?
   - Em que ordem roda com `index-json`, `git-flow` e `scripts-no-copy`, que mudam `tests/caw-work.sh` (o script que
     cria os clones) e estão em clones abertos?
   - Algo garante que nada importante volte para `tmp/` (uma checagem, um aviso do script), ou basta a regra escrita?
   - `.claude/settings.json` (`claudeMdExcludes`, a permissão `Edit(/tmp/work/**)`) e o trilho sem pergunta do
     `CLAUDE.md` passam para `.work/`?
   - No produto, `/import-workspace` e `aiwp remove` (plano `aiwp-remove`) leem `tmp/work` de um workspace: passam a ler
     os dois lugares?

## Avaliação (2026-12-06)

- `tmp/work` aparece cerca de 170 vezes na raiz (`CLAUDE.md`, `.claude/`, `tests/`, `docs/`) e cerca de 620 no
  produto, inclusive nos guards (`workspace/scripts/guard-bash.py`, `guard_flow.py`), em `aiwp-cmds.sh` e em
  `/import-workspace`.
- Hoje, na raiz, `tmp/` mistura o que não existe em outro lugar (os clones de `tmp/work/`, os rascunhos de
  `tmp/pending-requests/`, as análises de `tmp/analyses/`, notas e handoffs soltos) com o que um comando regenera (as
  instalações de teste, cerca de 0,5 GB; as cópias de ensaio de importação `tmp/import-*`, cerca de 11 GB; logs de
  checagem).
- Cada clone guarda o caminho absoluto dos seus hooks (`core.hooksPath` em `.git/config`): mover a pasta de um clone
  sem reescrever esse valor deixa o clone sem hooks, ou seja, sem o push e sem a varredura de termos.
- No produto, `tmp/` está na lista de pastas graváveis (`AIWP_WRITABLE_ROOT` em `workspace/scripts/aiwp.sh`): incluir
  `.work` mexe numa regra de `.claude/rules/product.md` e foi decidido aqui (D-1).

## Problema

`tmp/` não pode ser apagada sem perder trabalho. Uma limpeza, ou um `rm -rf tmp` dado por engano, leva junto commits
não enviados e textos não commitados, na manutenção e em todo workspace instalado.

## Opções

- **A. Produto e raiz, por substituição de caminhos.** O produto passa a usar `.work/` para o que não pode ser
  apagado; a manutenção segue por camada. Ganho: o mesmo risco some nos workspaces instalados, e produto e manutenção
  continuam iguais (o que ajuda `scripts-no-copy`). Custo: pedido maior, guards em esforço `high`, `/caw-test-install`.
- **B. Só a raiz.** Entrega rápida; produto e manutenção divergem e o produto mantém o risco.
- **C. Sem mudar caminhos, só proteger `tmp/`** (um guard ou uma lista do que não se apaga). Não resolve: `tmp/`
  continua não descartável, que é o problema.

## Recomendação

A, decidida pelo dono (D-1): uma substituição direta dos caminhos importantes. Nos `.md` é texto; nos scripts, a
substituição é conferida pelo diff e testada. Nada de máquina permanente para vigiar `tmp/`: a migração roda uma vez
só, num script temporário, e depois disso `tmp/` só recebe o que é de fato temporário.

## Desenho

1. **Critério (I-1).** `.work/` guarda o que não existe em outro lugar: um commit não enviado, um texto não
   commitado, um clone de trabalho. `tmp/` guarda só ações de fato temporárias, cuja exclusão não afeta nem o
   mantenedor nem o produto instalado. A regra fica escrita uma vez no produto (`workspace/rules/rules.md`
   "Workspace layout" e `workspace/rules/git.md` "Work area") e a manutenção a herda pela camada.
2. **Estrutura: substituição direta.** Cada caminho importante `tmp/<x>` vira `.work/<x>`, com o mesmo nome de
   subpasta: `tmp/work/` → `.work/work/`, `tmp/request.md` → `.work/request.md`, e assim por diante. Uma regra só,
   sem reestruturar nada, para o diff ser lido como substituição (assumida, D-3).
3. **A lista do que muda** é verificada na implementação, na hora do merge, contra o uso real. Candidatos de hoje:
   - Raiz, para `.work/`: `tmp/work/` (os clones e `tmp/work/merges/`), `tmp/request.md`, `tmp/analyses/`,
     `tmp/pending-requests/`, notas e handoffs soltos (`tmp/*.md`).
   - Raiz, ficam em `tmp/`: `tmp/test-install/`, `tmp/import-*`, `tmp/iw-*`, `tmp/nr-*`, `tmp/proof/`,
     `tmp/baselines/`, `tmp/review-fixtures/`, os `*.log`.
   - Produto, para `.work/`: `tmp/work/`, `tmp/worktrees/`, `tmp/request.md` (a entrada padrão de `/request`); a
     verificar caso a caso: `tmp/qa/`, `tmp/playground/`, `tmp/flow/`, `tmp/deploy/`, `tmp/normalize/`,
     `tmp/custom-repos/`, `tmp/run-tools/`.
   - Ficam como estão: os caminhos `tmp/...` dos testes, que são pastas de cenário dentro de uma raiz temporária.
4. **O que acompanha a substituição.** `.work/` no `.gitignore` da raiz e no de `workspace/`; `.work` na lista
   gravável de `aiwp.sh` e na mesma lista escrita em `.claude/rules/product.md`; na raiz, `claudeMdExcludes` e a
   permissão `Edit(/tmp/work/**)` de `.claude/settings.json` e o trilho sem pergunta do `CLAUDE.md` passam para
   `.work/work/`.
5. **Migração da raiz: um script temporário, executado uma vez.** O dono pede às outras sessões que parem, executa o
   script e depois avisa todas para usarem `.work/`. O script move para `.work/` o que a lista marcou, reescreve o
   `core.hooksPath` de cada clone movido para o novo caminho, move ou repara cada worktree, confere cada clone
   (status, branch, hooks) e lista o que moveu; não apaga nada. A "limpeza" é só essa mudança de lugar: o que fica
   em `tmp/` é o descartável. O script não fica no repositório depois da migração.
6. **Migração do produto.** Um workspace instalado recebe a mesma mudança de lugar na atualização (`aiwp update`),
   pela nota de migração da versão (`workspace/migrations/`), com o mesmo ajuste de `core.hooksPath`; um worktree
   (`tmp/worktrees/`) muda com `git worktree move`, ou é reparado logo depois com `git worktree repair`, porque o
   repositório principal guarda o caminho absoluto dele e um `git worktree prune` apagaria um worktree perdido.
   `/import-workspace` lê os dois lugares de um workspace antigo (`tmp/work` e `.work/work`), porque a origem de uma
   importação pode ser anterior à mudança (assumida, D-5).
7. **Clones abertos durante o pedido.** As outras branches (`index-json`, `plans-and-requests-branch` e a deste
   plano) são movidas pelo script como qualquer clone. Ao serem mescladas depois, elas trazem `developer` para a
   branch antes do teste e aplicam a mesma substituição às linhas novas que ainda digam `tmp/work` (assumida, D-4).

## Decisões

- **D-1** Escopo: produto e raiz, por substituição direta dos caminhos importantes; `.md` por texto, scripts
  conferidos pelo diff e testados. *(dono, 2026-12-06)*
- **D-2** Melhorias: só o critério (I-1) entra, como o estado final de `tmp/`. A limpeza automática (I-2), o guard que
  protege `.work/` (I-3) e a checagem que barra um `tmp/work` novo (I-4) ficam fora: a migração é uma vez só, por um
  script temporário que o dono executa com as outras sessões paradas. *(dono, 2026-12-06)*
- **D-3** Estrutura de `.work/`: `tmp/<x>` → `.work/<x>`, mesmos nomes de subpasta. *(assumida; o dono pode mudar)*
- **D-4** Branches abertas: movidas pelo script; ao mesclar, trazem `developer` e recebem a mesma substituição.
  *(assumida)*
- **D-5** `/import-workspace` e `aiwp remove` leem `.work/`; `/import-workspace` também lê o `tmp/work` de um
  workspace antigo. *(assumida)*
- **D-6** Estágios: (1) produto: a substituição, a regra I-1, a lista gravável, o `.gitignore` e a nota de migração,
  esforço `high` (guards, instalador); (2) manutenção: a camada, `tests/`, `.claude/settings.json`, `CLAUDE.md`,
  esforço `high` (hooks da raiz); (3) o script temporário de migração da raiz, esforço `high` (ação de risco), com
  `/caw-test-install` antes do merge. *(assumida)*
