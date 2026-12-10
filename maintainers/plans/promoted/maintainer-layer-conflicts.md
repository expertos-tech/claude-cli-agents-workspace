# Conflitos e duplicações entre a camada do mantenedor e o produto

## Contexto

- A manutenção (`.claude/`: regras, skills, agents; `tests/`: scripts) é feita de camadas sobre o produto
  (`workspace/`): a primeira linha aponta o arquivo do produto (`@workspace/...`) e as seções "Ignore from the product
  ...", "Mapping" e "CAW rules" guardam só a diferença.
- O dono suspeita que, com o tempo, apareceram dois problemas nessa estrutura: peças do mantenedor que se anulam ou
  conflitam entre si, e regras do produto copiadas no mantenedor sem a referência ao produto, quando deveriam guardar
  apenas a diferença.
- O pedido é simples e direto.

## Instruções

### O que procurar

- Regras, componentes, skills e scripts do mantenedor que se anulam ou que conflitam entre si.
- Regras do produto duplicadas no mantenedor sem referência ao produto: o mantenedor deve guardar apenas a diferença.

### Como fazer

- Uma análise completa e detalhada.
- Feita a análise, um subagente sem contexto revalida os achados, com effort `medium`.

## Orientações finais

1. Avalie esta proposta antes de agir sobre ela.
2. Pergunte em caso de dúvida.
3. Pesquise na web as boas práticas, apenas com termos genéricos: nunca o nome de uma empresa, cliente ou projeto, um
   caminho ou uma URL interna numa busca.
4. Não se prenda só a este texto: evolua a ideia e proponha melhorias.
5. Lacunas encontradas:
   - O resultado é só um relatório dos achados, ou cada achado já é corrigido no mesmo pedido?
   - Onde fica o relatório da análise: no próprio pedido, em `maintainers/`, ou no `.work/` (fora do repositório)?
   - O escopo inclui também `tests/` inteiro (por exemplo `tests/caw-work.sh`, os hooks da raiz) e o `CLAUDE.md` da
     raiz, ou só `.claude/rules/`, `.claude/skills/` e `.claude/agents/`?
   - Uma regra do mantenedor sem contraparte no produto (por exemplo `process.md`, `product.md`) entra na análise de
     conflito, mesmo sem poder ser duplicação?
   - Qual modelo roda a análise e qual roda a revalidação (só o effort `medium` da revalidação foi dito)?
   - Como se resolve um achado em que o subagente discorda da análise: vale o dono decidir, ou uma terceira leitura?
   - O pedido `product-urgent-fixes` (em `doing`) já tem a regra "nenhuma regra contradiz outra" (BR-22), e o pedido
     `rules-size-budget` (em `to-do`) mede o tamanho do que cada sessão carrega: este trabalho depende deles, ou corre
     junto, ou os absorve em parte?

## Problema

A camada do mantenedor deveria guardar só a diferença sobre o produto (`@workspace/...` e depois "Ignore from the
product ...", "Mapping", "CAW rules"). Com o tempo, ela pode ter juntado peças que se anulam ou conflitam entre si e
textos do produto copiados sem a referência. Assim, a mesma regra vive em dois lugares e um deles fica desatualizado.

## Opções

- A. Só um relatório dos achados. Ganho: rápido. Custo: o problema continua até outro pedido.
- B. Análise, revalidação por um subagente sem contexto e correção dos achados confirmados, no mesmo pedido. Ganho: o
  pedido original ("apenas diferença no mantenedor") fica entregue. Custo: um pedido com três etapas.

## Recomendação

B. É o que o pedido original diz, e a correção usa as regras que já existem (`CLAUDE.md` "Layout",
`.claude/rules/process.md`, a revisão do `/caw-merge`).

## Desenho

- step1: análise completa e detalhada (`developer`), depois a revalidação por um subagente sem contexto (`qa`), com
  effort `medium`. Os achados ficam registrados no pedido.
- step2: correção dos achados confirmados em regras, skills, agents e `CLAUDE.md`: a duplicação vira referência ao
  produto mais a diferença, e cada conflito fica com uma só regra.
- step3: correção dos achados confirmados nos scripts do mantenedor, com as provas das áreas que mudarem.

## Decisões (assumidas; o dono pode revogar qualquer uma)

- D-1: o resultado é análise e correção (opção B).
- D-2: os achados ficam registrados no próprio pedido, numa seção "Findings".
- D-3: o escopo é `CLAUDE.md` da raiz, todo `.claude/` (regras, skills, agents, `session-index.md`, as caixas) e os
  scripts do mantenedor em `tests/` (`caw-*`, `check.sh`, `lib/`, `facade/`, `flow-lab.sh`), comparados com
  `workspace/`. As suítes de teste (`test-*`) e as fixtures ficam fora.
- D-4: as regras do mantenedor sem contraparte no produto (`process.md`, `product.md`) entram na busca de conflitos.
- D-5: `claude-opus-5-5` em todas as etapas; `medium` na análise e na revalidação, como foi pedido; `high` nas etapas de
  correção, porque a regra do mantenedor exige `high` para segurança e hooks.
- D-6: só o achado que a revalidação confirma é corrigido. Um achado que ela não confirma sai, com o motivo registrado.
  Um conflito cuja intenção nenhuma das duas leituras consegue decidir é warning real (o caso 1 de
  `real-warnings-only`).
- D-7: ordem sugerida depois de `product-urgent-fixes`, `real-warnings-only` e `product-first-maintenance-rule`, e nunca
  ao mesmo tempo que eles, porque mudam as mesmas regras. Os pares de scripts duplicados entre `tests/` e
  `workspace/scripts/` ficam com `product-first-maintenance-rule`, que decide cada par com o dono. `rules-size-budget` fica de fora: ele mede tamanho e não muda o que se procura aqui.
