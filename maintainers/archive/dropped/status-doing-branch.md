# `index status --doing` sem o branch do trabalho

## Problema

A visão `--doing` do comando `index status` (request `new-request-status-script`) mostra `branch -` para uma request
em `doing`, porque lê o campo `branch` da entrada do índice, e ele está vazio. A seção "Status" de
`workspace/rules/skills/new-request/SKILL.md` diz que `--doing` mostra o `branch`, e a BR-1 daquele request pede que
nada da visão fique de fora.

Exemplo real, em 2026-12-07, no índice da raiz, com a request em `doing` no branch `feat/new-request-status-script`:

```text
  new-request-status-script in progress: 2026-12-07-new-request-status-script  [caw-work.sh status]
    branch   [index list]          -
```

O índice tem o campo `branch` (`index.py set <name> branch=...`), mas nem `caw-work.sh start --branch` nem
`aiwp-cmds.sh open --request` o preenchem. O branch só existe no clone (`git -C <clone> branch --show-current`) e no
corpo do commit de start.

## Opções

- **A. O `--works` leva o branch de cada clone.** Os wrappers já montam `--works` a partir do arquivo `.request` de
  cada trabalho; acrescentam o branch de cada clone, e o `status` o mostra com a fonte `[caw-work.sh status]` (ou
  `[aiwp-cmds.sh status]`). Custo: uma mudança em `index.py` e nos dois wrappers; as provas das áreas `work-clones` e
  `product-scripts` rodam de novo (a suíte do `caw-work.sh`, ~10 min, e as suítes do produto que leem `index.py` e
  `aiwp-cmds.sh`, ~27 min sem cache).
- **B. O start grava `branch` no índice.** `caw-work.sh start --branch` e `aiwp-cmds.sh open --request` fazem
  `index set <name> branch=<branch>` na mesma transição. Custo: muda a forma do commit de start, que `index.py shape`
  checa (só status, path, since e history hoje), e o guard das transições.
- **C. Aceitar `-`.** O branch continua no `caw-work.sh status`.

## Recomendação

A: não mexe no commit de transição nem no seu `shape`, e a fonte do dado é a mesma dos clones, que já vem do wrapper.

## Decisões

- D-1: a opção (A, B ou C).
- D-2: as escolhas que o subagente do step1 fez onde o request era aberto, aceitas por ora e para revisar junto:
  o layout do texto (fixado em `Status.EXPECTED` de `test_index.py`); `--works` como lista JSON de
  `{work, request, clones}` lida do `.request` de cada trabalho; sem `--works`, `in progress: unknown (no --works
  given)`; sem request elegível, `➜ Run: none (...)`; `--status` não lista as de `doing` (só a contagem);
  `--archive` de 0 a N dias, até 5 dígitos; o motivo de um drop em `dropReason` no JSON; `--done` com ~6 s (um git
  por repo); em `--open`, `to-do` antes de `doing` no grupo.
