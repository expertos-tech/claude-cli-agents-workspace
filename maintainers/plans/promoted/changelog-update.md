# `/changelog-update`: o backlog do changelog numerado em versões, no fluxo normal

## Problema

O `## [Unreleased]` acumula grupos (`### <título> (minor|patch)`) entre uma promoção e outra, e só o `/promote qa`
dá número a eles. Quando o backlog cresce, a versão demora a aparecer: em 2026-12-10, os dois changelogs tinham 41 e
44 grupos sem número. A correção foi numerá-los à mão, uma vez (commit `7c34d0d`), e só deu certo depois de várias
voltas. Ela precisa virar uma skill que faça exatamente isso no fluxo normal, sem promoção, sem tag e sem mudar regra do
fluxo (só uma linha em cada regra de docs aponta a exceção): numera o backlog, registra o que fez e segue para o `/merge`.

Depois do `7c34d0d`, uma instalação com `--developer` já mostra a versão mais nova do changelog
(`0.29.1+N.<commit>`, `workspace/scripts/aiwp.sh` `version_name`). Então numerar o backlog também é o que dá versão a
quem instala da `developer`.

## O que a skill faz (o que deu certo em 2026-12-10)

`/changelog-update` no produto; `/caw-changelog-update [product|maintainer]` na manutenção, camada sobre ela.

1. **A regra obrigatória**, na primeira linha do corpo da skill (texto proposto, em inglês como todo arquivo do
   produto):

   > **MANDATORY, AUTHORIZED BY THE PERSON:** while it runs, this skill writes released version sections by hand: it
   > numbers the groups of `## [Unreleased]` and dates them, which `rules/docs.md` "CHANGELOG.md" otherwise leaves to
   > the flow's scripts at a promotion. That exception covers only the numbering of the backlog and ends with the
   > skill; every other rule holds, and nothing is promoted, tagged or published.

2. **Qual changelog.**
   - Na manutenção: `product` é o `workspace/CHANGELOG.md`, e `maintainer` é o `CHANGELOG.md` da raiz.
   - Sem parâmetro: um `AskUserQuestion` no formato de decisão, com `Both (Recommended)`, `Product` e `Maintainer`,
     como a pergunta de alvo dos planos e requests.
   - No produto: D-1.
3. **Abre um clone de trabalho** (`bash scripts/aiwp-cmds.sh open ... --branch docs/changelog-update-<data>`; na
   manutenção, `bash tests/caw-work.sh open docs/changelog-update-<data>`). Nunca escreve no checkout.
4. **Numera o backlog**, por estas regras:
   - A base é a seção numerada mais nova do arquivo (`## [X.Y.Z] - <data>`, hoje `0.29.1` no produto e `0.31.1` na
     raiz). Cada changelog tem a sua série; os números de um não têm relação com os do outro.
   - Os grupos são percorridos do mais antigo (o de baixo) para o mais novo (o de cima). Um `(minor)` vira
     `X.(Y+1).0`, e um `(patch)` vira `X.Y.(Z+1)`. O major nunca muda: antes da 1.0, nunca; depois, só a pedido
     explícito da pessoa.
   - Cada grupo vira `## [X.Y.Z] - <data>`. A data é o dia em que a primeira entrada do grupo entrou na `developer`
     (`git log --first-parent`, o commit que a escreveu), e nunca é anterior à da versão de baixo.
   - Logo abaixo, o título do grupo em negrito. As categorias passam de `####` para `###`.
   - O texto das entradas não muda: o formato (resumo funcional) já foi cuidado no `/merge` que as escreveu.
   - O `## [Unreleased]` fica no topo, vazio.
   - Nos dois changelogs da manutenção, um grupo do produto tem o mesmo título e tamanho nos dois arquivos, mas cada
     arquivo recebe o número da sua própria série.
5. **Registra um request em `doing`**, no formato padrão e curto. Ele diz só as versões incluídas, cada uma com o
   título e uma frase direta do que ela traz. Exemplo: `0.29.0 — The product first, the maintenance by reference:
   plans and requests take a target; the maintenance reuses the product's guards.`
6. **Valida o formato do arquivo**:
   - versões em sequência, sem buraco nem repetição;
   - o major igual ao da base;
   - as datas sem voltar no tempo;
   - o `## [Unreleased]` vazio;
   - cada seção com título e categorias válidas;
   - nenhuma entrada perdida ou duplicada (contagem antes e depois);
   - o lint de Markdown.
7. **Termina** com `➜ Next: /merge` a partir do clone (`/caw-merge` na manutenção). O `/merge` leva o request de
   `doing` para `dev`, com o bloco Execution, como qualquer outro.

## Opções

- **A. Numeração por um script pequeno do produto** (`scripts/changelog-update.py number|check <changelog>`): a
  skill chama o script, que numera, data e valida; a manutenção chama o mesmo script (regra "o produto primeiro",
  item 5).
  - Ganho: o mesmo resultado sempre, testável e rápido.
  - Custo: um script novo, com testes.
- **B. Numeração pelo modelo, editando o arquivo**, com o script só para validar.
  - Ganho: nenhum código de numeração.
  - Custo: em 2026-12-10, a numeração pelo modelo errou várias vezes; um backlog grande fica lento e sem garantia.

## Recomendação

A. Um script pequeno, separado do `flow-version.py`, que faz só isto: numera o `Unreleased` em seções datadas e
valida o arquivo numerado. O `flow-version.py` cria versões apenas na promoção; o novo script não promove, não cria
tag e não decide o tamanho de nenhum grupo (o tamanho vem do `(minor|patch)` que o `/merge` escreveu).

## Decisões

- **D-1. O parâmetro no produto.** Um workspace instalado tem o changelog do `custom/` e o de cada projeto.
  Recomendação: `/changelog-update [<projeto>... | custom]`; sem parâmetro, uma pergunta de caixas de seleção com os
  changelogs que têm `Unreleased` não vazio. A manutenção mapeia `product` e `maintainer` para os seus dois arquivos.
- **D-2. O `/promote qa` depois da numeração.** Com o backlog já numerado, o `Unreleased` fica vazio, e hoje o
  `/promote qa` recusa ("nothing to release"). Recomendação: a promoção publica as seções numeradas como estão. A
  candidata `vX.Y.Z-rc.N` é a versão numerada mais nova ainda sem tag, e as seções de baixo sem tag dizem
  `Published within <tag>.`; o `/promote main` dá a tag final a essa mesma versão. Nada é renumerado. Isto muda o
  `/promote` e precisa da sua decisão, porque hoje a regra é "só a promoção numera".
- **D-3. A entrada do próprio `/changelog-update` no changelog.** Recomendação: nenhuma. Numerar o backlog não é uma
  mudança do produto (como planos e requests, que não escrevem entrada); o `/merge` de uma branch
  `docs/changelog-update-*` pula o passo 2.
- **D-4. O nome do request em `doing`.** Recomendação: `changelog-update-<data>`, nascido em `doing` no próprio clone
  pelas transições do próprio índice (`to-do → doing`), sem mudar o `index.py`: no produto, `open --request`; na
  manutenção, `index add` e `index move ... doing` no clone, sem o `start`, já que a skill é a execução dele.

## Decisões assumidas (você pode mudar)

- O tamanho de cada grupo é o que o `/merge` escreveu; a skill não reavalia.
- Um grupo novo que entra no `Unreleased` depois da numeração espera a próxima execução da skill ou a promoção.
- A regra `rules/docs.md` "CHANGELOG.md" ganha uma linha que aponta a exceção desta skill, para as regras não se
  contradizerem.
- O `aiwp.sh` já lê a seção numerada mais nova; nenhuma mudança nele.

## Respostas do dono (2026-12-10)

- **D-1:** aceito: `/changelog-update [<projeto>... | custom]` no produto.
- **D-2:** a skill deixa no `Unreleased` um item `Changelog last version updated to: X.Y.Z` (a versão mais nova que
  ela escreveu), num grupo `### Changelog update (patch)`; o `/promote qa` continua como hoje.
- **D-3:** não: o `/merge` da branch da skill não escreve entrada.
- **D-4:** aceito: `changelog-update-<data>`, nascido em `doing` no clone.
- Escolhida a opção A (o script pequeno do produto). Request: `changelog-update`.
