# Pasta `scripts/` do mantenedor: separar os scripts dos testes

## Contexto

- O mantenedor não tem pasta `scripts/`: os scripts que ele executa no dia a dia (`caw-work.sh`, `caw-guard.sh`,
  `caw-session-index.py`, `check.sh`, `flow-lab.sh`, `facade/`, `lib/` e outros) ficam em `tests/`, misturados com os
  testes de verdade (`test-*.sh`, `test-*.py`, `review-fixtures/`, `proof-lab/`).
- O nome `tests/` engana e contradiz a regra de que teste não faz parte da execução do que foi entregue
  (request `deliver-ready-software`).

## Instruções

### O que fazer

- Criar a pasta `scripts/` na raiz do mantenedor.
- Mover de `tests/` para `scripts/` tudo o que não é teste.
- Atualizar as referências por um replace simples do caminho antigo pelo novo.
- Executar os scripts movidos no modo dry-run e garantir que eles funcionam.

### O que não fazer agora

- Nenhuma correção de script.
- Nenhuma divisão de script em partes menores.

## Orientações finais

1. Avalie esta proposta antes de agir sobre ela.
2. Pergunte em caso de dúvida.
3. Pesquise as boas práticas na web só com termos genéricos: nunca o nome de uma empresa, cliente ou projeto, um
   caminho ou uma URL interna numa busca.
4. Não se prenda só a este texto: evolua a ideia e proponha melhorias.
5. Lacunas encontradas:
   - Quais arquivos de `tests/` contam como teste e quais como script: `lib/` (usada pelos dois), `flow-lab.sh`,
     `facade/`, `proofs.py`, `proofs.json`, `test-install.sh`, `review-fixtures.sh`, `caw-migrate-index/`?
   - Um script sem modo dry-run (um hook, o guard da raiz): como provar que ele funciona depois do replace?
   - O replace alcança `.claude/settings.json` (os hooks da raiz), os `claudeMdExcludes`, `tests/proofs.json`, as
     regras, as skills, `docs/` e o `CLAUDE.md`: algum deles fica de fora?
   - Sessões abertas e clones de trabalho existentes apontam para os caminhos antigos: a mudança espera todos
     fecharem, como na migração da pasta de trabalho?
   - A ordem com o request `product-first-maintenance-rule` (sua etapa de duplicidades entre mantenedor e produto):
     esta mudança vem antes ou depois dela?
