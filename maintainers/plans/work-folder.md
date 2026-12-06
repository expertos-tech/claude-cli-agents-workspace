# Pasta `.work` para o que não pode ser apagado, `tmp/` só para o descartável

Status: draft (2026-12-06). Criticality: high.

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
