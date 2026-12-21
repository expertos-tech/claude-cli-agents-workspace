# O laboratório de teste do fluxo: um repositório, passo a passo, sem recriar nada

## Problema

Todo teste que envolve o fluxo de git recria repositórios várias e várias vezes. Os grupos de
`workspace/scripts/tests/git-flow/` (`promote`, `bugfix`, `custom` e o próprio `test-git-flow.sh`) montam
repositórios novos a cada grupo, e o ensaio da manutenção (`tests/flow-lab.sh rehearse`) roda a cadeia inteira com os
testes trocados por stubs. O git já tem as ferramentas para ir, voltar e resetar (commits, refs, `reset --hard`), e o
`flow-lab` já usa parte delas (`mark` e `back`), mas só na manutenção, e ainda pensado como um ensaio inteiro.

Além disso, nada deve dizer que só um teste completo vale (decisão do owner, 2026-12-14): cada etapa tem as suas
regras, e todo teste aceita uma execução parcial, só com os arquivos que `execute-before-commit.sh` devolve.

## Decisões do owner (2026-12-14)

- **Produto.** O teste do fluxo:
  1. cria em `tmp/` uma instalação do workspace;
  2. cria um ou dois projetos nela, cujo remoto é um repositório local (bare) em `tmp/`;
  3. esses projetos são cópias de projetos reais, as tools da manutenção (`workspace/tools/`), para o teste acontecer
     sempre com build e testes de verdade;
  4. testa uma etapa do fluxo e valida;
  5. erro: reset do projeto temporário ao último commit bom, e a etapa roda de novo;
  6. certo: um commit e um push no projeto de teste;
  7. a etapa seguinte parte desse último commit, sem recriar nada.
- **Manutenção.** O mesmo fluxo do produto, mas o projeto testado é o repositório da manutenção inteiro, clonado com
  um remoto local.
- **Implementação dupla, depois o projeto de scripts.** Produto e manutenção primeiro; depois o projeto de scripts
  (`scripts/`) recebe só a especificação funcional e adapta ao seu cenário, como no plano `sonar-scan-script`.
- **O `/promote` muda neste plano**: a produção (`/promote main`) hoje roda "the whole unit suite of each project"
  (`workspace/rules/quality.md` "Test levels", `workspace/rules/skills/promote/SKILL.md` passos 5 e 6); passa a
  aceitar o recorte de `execute-before-commit.sh` com a base do `main` anterior.

## Elaboração

### Produto

- Um comando do produto (por exemplo `bash scripts/flow-lab.sh`, na linha do `tests/flow-lab.sh` de hoje) com
  `open`, `step`, `back` e `close`:
  - `open <lab>`: a instalação em `tmp/flow-lab/<lab>/`, os projetos copiados de `workspace/tools/<tool>` (um ou dois,
    por parâmetro), cada um com o seu remoto bare local, `developer`, `qa` e `main` no primeiro commit;
  - `step <lab> <etapa>`: roda uma etapa do fluxo (abrir um pedido, `/merge`, `/promote qa`, um fix de `qa`, a
    descida...) e valida o resultado; passou, faz o commit e o push no remoto local, e esse commit vira o ponto de
    partida da próxima etapa;
  - `back <lab>`: o reset ao último commit bom (refs, árvores, o estado ignorado que o fluxo lê), sem recriar nada;
  - `close <lab>`: remove a pasta.
- Os testes de cada etapa são os que `execute-before-commit.sh` nomeia para ela, nunca uma suíte inteira.
- Os grupos de `workspace/scripts/tests/git-flow/` passam a rodar sobre esse laboratório, cada grupo partindo do
  ponto em que o anterior parou, em vez de montar os seus repositórios.

### Manutenção

- O mesmo comando, pela camada da manutenção: o projeto do laboratório é este repositório inteiro (a árvore do branch
  em mudança), com o seu remoto local; é o `tests/flow-lab.sh` de hoje, com três mudanças: etapas encadeadas (cada
  sucesso um commit e um push, o ponto de volta), os testes reais que o script nomeia no lugar dos stubs, e a
  execução parcial (`--from <etapa>`) contando como prova.

### Projeto de scripts

- A especificação funcional do laboratório (entradas, etapas, ponto de volta, o que conta como passou), para o
  projeto de scripts adaptar ao seu cenário.

## Opções

- **A. Evoluir o `tests/flow-lab.sh` e levá-lo ao produto.** Reaproveita `mark` e `back`, que já funcionam.
- **B. Um laboratório novo no produto, e o `flow-lab` da manutenção como camada sobre ele.** Segue "the product
  first, the maintenance by reference": a lógica no produto, a manutenção só com a diferença (o repositório inteiro
  como projeto).

## Recomendação

B, construído a partir do código de `tests/flow-lab.sh` (as marcas por refs, sem copiar pastas), porque a lógica tem
que viver no produto e a manutenção só chama.

## Decisões

- **D-1, as tools usadas como projetos.** Recomendado: uma tool com build e testes rápidos por padrão e uma segunda por
  parâmetro, para os casos de vários repositórios (um fix em dois projetos).
- **D-2, o que fica dos grupos atuais de `test-git-flow.sh`.** Recomendado: cada grupo vira uma sequência de etapas do
  laboratório; os cenários que só checam uma recusa continuam como estão.
- **D-3, a produção.** Recomendado: `/promote main` roda o que `execute-before-commit.sh` nomeia com a base do `main`
  anterior, e as suítes inteiras ficam como ferramenta que a pessoa pede.

## Steps propostos

| # | Step | Alvo |
| --- | --- | --- |
| 1 | o laboratório no produto (`open`, `step`, `back`, `close`) sobre uma tool real | produto |
| 2 | a camada da manutenção: o repositório inteiro como projeto; o `tests/flow-lab.sh` sobre o laboratório do produto | manutenção |
| 3 | os grupos do fluxo como etapas encadeadas | produto e manutenção |
| 4 | a produção do `/promote main` com o recorte de `execute-before-commit.sh` | produto e manutenção |
| 5 | a especificação funcional entregue ao projeto de scripts | projeto de scripts |
