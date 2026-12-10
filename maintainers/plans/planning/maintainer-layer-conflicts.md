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
