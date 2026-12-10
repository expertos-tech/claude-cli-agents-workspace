# A base da promoção vem do changelog, não só da tag

## Problema

O `/promote qa` (e o `/caw-promote qa`) calcula a próxima versão a partir de uma base: `last_final_version` de
`workspace/scripts/flow-version.py` usa a última tag final `vX.Y.Z` e só lê a seção final mais nova do changelog quando
não há nenhuma tag. Desde que o backlog passou a ser numerado sem promoção (a numeração manual de 2026-12-10, commit
`7c34d0d`, e agora `/changelog-update`), o changelog pode estar à frente da última tag.

Caso real, em 2026-12-10: o produto tem só a tag `v0.1.0` (commit `727e1c1`, 2026-11-16), e o
`workspace/CHANGELOG.md` já tem seções finais até `0.29.1`. `flow-version.py next --repo . --changelog
workspace/CHANGELOG.md` propõe `v0.1.1-rc.1`: a próxima promoção do produto escreveria uma versão abaixo das que o
changelog já publicou como texto. A raiz não tem tag `vm` e propõe `vm0.31.2-rc.1`, correto, só porque cai no caso
"sem tag".

O mesmo `last_final_version` é usado por `flow-promote.py`, `flow-direct.py` e `next`; `flow-production.py` já lê o
changelog (`newest_final`).

## Opções

- **A. A base é a maior entre a última tag final e a seção final mais nova do changelog.**
  - Ganho: o changelog numerado vale sem tag, e a versão nunca volta abaixo de uma tag já publicada (um projeto com
    tags e um changelog sem seções numeradas continua como hoje).
  - Custo: uma mudança pequena no motor, com a prova completa do git flow.
- **B. A base é só a seção final mais nova do changelog; a tag é ignorada.**
  - Ganho: uma única fonte da verdade.
  - Custo: um repositório com tags e changelog atrasado (um projeto importado, um changelog em categorias sem seções
    finais) teria a versão proposta abaixo de uma tag existente; a promoção recusaria só no fim, ao criar a tag.
- **C. Criar a tag da última versão do changelog depois de numerar.**
  - Custo: a tag é a publicação (o `install.sh` instala a `vX.Y.Z` mais nova), só o `/promote` e o `/bugfix` criam
    tags, e `/changelog-update` foi decidido sem tag. Descartada.

## Recomendação

A. Na prática, para o caso de hoje, é "a base vem do changelog": o changelog está à frente e ganha. A tag fica como
piso, para a versão nunca voltar.

## O desenho

1. `last_final_version(fmt, log)` devolve o maior entre a versão da última tag final da série (com `--prefix`, a série
   `vm` da manutenção) e a seção final mais nova do changelog, com o motivo dizendo qual venceu
   (`newest final section [0.29.1], above the last final tag v0.1.0`).
2. O ciclo em QA (a candidata aberta) continua igual: só conta acima dessa base.
3. As seções numeradas sem tag ficam como estão: a promoção numera os grupos do `Unreleased` acima delas, e a tag da
   promoção marca a versão do topo; as seções sem tag abaixo dela não ganham tag (nada é publicado de novo).
4. A documentação de `flow-version.py` (`--help`, "next"), `workspace/scripts/README.md` e `workspace/rules/docs.md`
   "CHANGELOG.md" dizem a regra nova; a skill `/changelog-update` deixa de depender do caso "sem tag".
5. Provas: os testes de `flow-version.py` e a prova completa do git flow (`bash tests/flow-lab.sh rehearse <work>`,
   os testes do flow guard e a suíte do root guard, `.claude/rules/git.md` "Proofs").

## Decisões

- **D-1. A regra da base.** Recomendação: A, o maior entre a tag e o changelog. Alternativa: B, só o changelog.
- **D-2. As seções numeradas sem tag abaixo da primeira promoção.** Recomendação: ficam sem tag; a candidata da
  promoção é a versão do topo, e as de baixo ficam como texto do changelog. Alternativa: a promoção escreve
  `Published within <tag>.` também nessas seções, como faz com as que ela mesma numera.

## Decisões assumidas (você pode mudar)

- Criticidade `high` e alvo `both`, como você pediu; a manutenção usa o mesmo motor (`--prefix vm`), sem regra própria.
- Nenhuma tag é criada ou movida fora do `/promote` e do `/bugfix`.
- A mudança não toca o `install.sh`: ele continua instalando a tag `vX.Y.Z` mais nova.
- Origem: o aviso W-1 da etapa final de `changelog-update` (2026-12-10).
