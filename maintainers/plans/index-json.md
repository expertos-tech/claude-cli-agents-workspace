# Um `index.json` por pasta de coleção: requests, planos e arquivo

Status: draft (2026-12-05). Criticality: medium.

## Problema

- A situação dos requests vive numa tabela markdown (`maintainers/requests/README.md`, "Ready: the plan") e numa lista
  de rodadas em prosa. Scripts e skills a leem e a editam como texto: `tests/caw-work.sh start` e `close --discard`
  trocam a célula Status; `/caw-request`, `/caw-merge` e o quadro de fechamento deduzem ordem, dependências e "o que
  está rodando" lendo `.md`.
- O texto mantido à mão já divergiu: o README diz "Nothing runs now" com `git-flow` e `ask-question-format` em
  `doing/`.
- As dependências ("depois de X", "nunca junto com Y") são frases soltas, que nenhum script confere.
- As pastas (`requests/`, `doing/`, `qa/`, `done/`) foram desenhadas para `developer → main`. Com o git flow
  `developer → qa → main` (`plans/git-flow.md`, em `doing/`), `qa/` passa a ter dois sentidos: "em `developer`, sem
  release" (hoje) e "publicado na branch `qa`". O próprio `git-flow.md` deixou isso em aberto.
- Não há campo para o foco (qual projeto, POC, ferramenta ou a manutenção), a criticidade ou o tipo de um request.

## Proposta do dono

1. `status` no JSON e pasta com o mesmo nome: `to-do`, `doing`, `dev`, `qa`, `main`, e o arquivo `maintainers/archive/` (esboços anteriores: `backlog`,
   `to-qa`, `to-merge`; depois `to-promote-qa`, `to-promote-main`). O nome diz onde o código está.
2. `index.json` como única fonte da situação; o README fica só com o comportamento (sem tabela).
3. Um script lê e escreve o JSON; ninguém interpreta `.md` para saber a situação.
4. `/request --status` (aqui `/caw-request --status`) para leitura humana.
5. Por request no JSON: o foco (projeto, POC ou ferramenta, pelo nome, ou a manutenção), a criticidade e o tipo
   (security, fix, feature, doc...).

## Desenho recomendado

### O padrão: `index.json` em cada pasta de coleção

- Toda pasta que guarda uma coleção (requests, planos, arquivo) tem um `index.json` na raiz dela, e ele é a verdade:
  o que existe, onde está (`path`), em que status e com que atributos.
- Nenhum `.md` guarda índice de arquivos: nem tabela, nem lista de caminhos, nem status. Um README pode citar um item
  pelo nome e uma descrição curta, para o humano; a verdade continua no `index.json`, e o `check` falha num nome citado
  que não está em nenhum índice, num caminho de item ou num status escrito num `.md`.
- Só o script escreve um `index.json`. O modelo pergunta ao script; ninguém lê as pastas.
- Este plano aplica o padrão a `maintainers/requests/`, `maintainers/plans/` e `maintainers/archive/` (e, no produto,
  a `custom/requests/`, `custom/plans/` e ao arquivo deles). O resto vem depois ("Próximos passos").

### Um esquema, um script, uma regra; vários arquivos

- **Um esquema para o projeto inteiro:** todo `index.json` tem a mesma forma, descrita uma vez no produto
  (`workspace/schemas/index.schema.json`) e validada pelo `check`. Campos comuns a qualquer item:

  | Campo | O que é | Quem grava |
  | --- | --- | --- |
  | `name` | o identificador, único no projeto | o script, na criação |
  | `kind` | `request`, `plan`... | o script |
  | `path` | o caminho a partir da raiz | o script, a cada movimento |
  | `status` | o status do tipo | o script |
  | `summary` | uma linha, para o humano e para a busca | quem cria |
  | `keywords` | até 10 palavras ou trechos curtos de como alguém procuraria esse arquivo, inclusive sinônimos e termos na língua do dono | quem cria ou muda o conteúdo |
  | `created` | a data da criação | o script |
  | `since` | a data do status atual | o script |
  | `history` | `[{status, date}]`, cada movimento | o script, no mesmo commit do movimento |

  Os campos de cada tipo (`focus`, `type`, `criticality`, `after`, `plan`, `request`...) vêm por cima, no esquema.
- **Um script para ler e escrever qualquer índice** (`workspace/scripts/index.py`, pelo `aiwp-cmds.sh index ...`;
  aqui pela camada): `list`, `show <name>`, `find <palavras>`, `next`, `move`, `add`, `set`, `history <name>`,
  `check`. `find` procura em `name`, `summary` e `keywords` de todos os índices e devolve uma linha por item
  (`name  status  path  summary`); sem resultado, cai num `grep` do conteúdo dos arquivos indexados e diz isso.
- **Uma regra de leitura no produto** (`workspace/rules/index.md`, com camada aqui): para achar um item, pergunte ao
  script; nunca liste as pastas nem leia um `index.json` inteiro; leia só o arquivo que o script devolveu.
- **Padrão único, arquivos por pasta** (como o dono pediu: um padrão para o projeto inteiro, não um arquivo): um
  `index.json` por pasta de coleção, todos no mesmo esquema; `find` e `list` percorrem todos.

### O que foi avaliado e ficou de fora

- **O hash do commit de cada movimento, gravado no índice:** impossível no próprio commit (o hash depende do conteúdo,
  que incluiria o hash), e gravar depois exige um commit extra a cada movimento, com ruído e conflito. O git já guarda
  isso sem erro: `history <name> --git` mostra os commits (`git log --follow` do `path`), com hash e data, na hora.
- **A data do último push:** também está no git (`origin/developer`), e uma cópia no índice só pode ficar atrasada.
- **Um índice binário:** um JSON de centenas de itens é lido pelo script em milissegundos; o ganho de tempo é nulo, e
  um binário não se lê num diff, não passa pela revisão, precisa ser reconstruído e pode ficar velho. Aumentaria o
  erro. Se um dia for preciso, um cache em `tmp/`, nunca versionado.
- **O modelo lendo `index.json` direto:** o arquivo cresce com o projeto; o script devolve só as linhas pedidas.

### Status e pastas

O `status` de cada request, no JSON, segue o código pelo git flow; a pasta do arquivo tem o mesmo nome:

| `status` e pasta | Onde está o código | Entra por |
| --- | --- | --- |
| `to-do` | em nenhum lugar ainda (`ready: true` ou `false`, a ideia com decisões abertas) | plano aprovado, ideia, achado de revisão; `close --discard` devolve |
| `doing` | no clone, estágios rodando | `start <name>`, antes do clone abrir |
| `dev` | em `developer` | `/caw-merge` (merge de trabalho) |
| `qa` | publicado na branch `qa` (uma `rc`), esperando a homologação | `/promote qa` |
| `main` | em `main`, lançado; "Released in vX.Y.Z" | `/promote main` |

- O JSON é o controle total: cada entrada traz o `path` do arquivo (`maintainers/requests/<status>/<name>.md`), e só
  por ele se chega a um request. Nenhuma regra, skill, agente, hook ou brief manda listar ou ler as pastas de
  requests para descobrir a situação: quem precisa de um request pergunta ao script (`next`, `show <name>`, que dá o
  `path`) e lê só aquele arquivo. Evita ler dezenas de requests a cada sessão só para saber o que está rodando.
- `check` também procura nas instruções (`.claude/`, `workspace/rules/`, `workspace/AGENTS.md`) uma ordem de listar
  ou varrer as pastas de requests e falha se achar.
- O JSON manda e a pasta segue: só o script muda o `status`, e move o arquivo para a pasta na mesma operação. Ninguém
  faz `git mv` à mão.
- `check` (no `tests/check.sh`) falha se um arquivo estiver numa pasta diferente do seu `status`.
- `fix-qa/` e `fix-main/` do git flow: o request do fix nasce em `to-do` e entra em `qa` ou `main` direto quando o
  fix vai para `qa` ou `main`.

### `maintainers/requests/index.json`

Uma entrada por request, chave pelo nome do arquivo, numa ordem estável (a ordem de execução), um objeto por linha
para diminuir conflitos entre sessões paralelas:

```json
{
  "version": 1,
  "requests": [
    {"name": "git-flow", "path": "maintainers/requests/doing/git-flow.md", "status": "doing", "ready": true, "round": 1, "focus": {"kind": "maintenance"}, "criticality": "high", "type": "feat", "effort": "high", "after": ["test-the-difference", "merge-queue"], "notWith": [], "work": "tmp/work/2026-12-04-git-flow", "branch": "feat/git-flow", "summary": "git flow developer → qa → main"},
    {"name": "tools-hub", "path": "maintainers/requests/to-do/tools-hub.md", "status": "to-do", "ready": true, "round": 2, "focus": {"kind": "tool", "name": "console"}, "criticality": "low", "type": "feat", "effort": "medium", "after": ["run-tools"], "notWith": [], "work": null, "branch": null, "summary": "tools page"}
  ]
}
```

- `path`: o caminho do arquivo a partir da raiz; o script o atualiza a cada mudança de `status`.
- `status`: `to-do` | `doing` | `dev` | `qa` | `main` (descartado ou antigo: `maintainers/archive/`).
- `ready`: `true` | `false` (uma ideia com decisões abertas); só tem sentido em `to-do`.
- `focus.kind`: `project` | `poc` | `tool` | `maintenance` (aqui também `product`, o `workspace/`); `name` obrigatório
  menos em `maintenance`.
- `criticality`: `high` | `medium` | `low`, a mesma escala dos planos.
- `type`: os tipos do Conventional Commits do repositório (`feat`, `fix`, `docs`, `refactor`, `test`, `chore`,
  `style`...) mais `security`; o `type` também propõe o prefixo da branch de trabalho.
- `after` / `notWith`: as dependências e as exclusões que hoje são prosa; o script as confere.
- `work` / `branch`: preenchidos em `doing/`, limpos ao sair.

### Script (no produto; aqui pela camada, "Produto primeiro")

- `list [--json]`: pasta + JSON + `caw-work.sh status`, cruzados.
- `next`: o primeiro `to-do` com `ready: true` cujo `after` já está em `dev` ou além e cujo
  `notWith` não está em `doing`.
- `show <name>`, `set <name> <campo> <valor>`, `add`, `move <name> <status>` (só os passos permitidos; muda o campo e a pasta juntos).
- `check`: todo arquivo de request tem entrada, e toda entrada tem arquivo; valores dos enums; `after` aponta para
  requests existentes; sem ciclo. Roda no `tests/check.sh`.

### `/caw-request --status`

Somente leitura: roda o script do produto (`list`) e mostra uma tabela (ordem, nome, pasta, estado, foco, criticidade,
tipo, dependências, clone e branch em `doing/`) e o `next`. Não abre clone, não move, não faz push, e nunca oferece um
request de `doing/` para rodar.

### Planos: `planning` e `promoted`

Um plano é só um plano: sem burocracia. Dois status, com as regras do índice (o script move, ninguém lê as pastas):

| `status` e pasta | O que é | Quem leva para lá |
| --- | --- | --- |
| `planning` | Em escrita ou esperando as respostas do dono e o `/caw-new-request` | `/caw-draft-prompt` ou um plano novo |
| `promoted` | Virou request; o índice guarda só o nome do request (`request`), sem caminho | `/caw-new-request` |

- Depois de `promoted`, a verdade é o request: o plano não precisa acompanhá-lo nem ser atualizado.
- A linha de status do `.md`: `Status: promoted to git-flow (2026-12-04).`
- A ordem do array é a prioridade dos `planning`. As tabelas de `maintainers/plans/README.md` somem.
- Migração: os planos com request vão para `promoted/`, os outros para `planning/`, `terms-list` para o arquivo.

### Arquivo: `maintainers/archive/`

As pastas de uso ficam só com o que anda ou foi entregue há pouco. O resto vai para o arquivo, que ninguém lê sem
pedir.

```text
maintainers/archive/
  README.md       só isto: as subpastas e o index.json são lidos apenas quando o dono pede
  index.json      um JSON único: requests, planos e descartados
  requests/       requests em main há mais de N dias
  plans/          planos promoted há mais de N dias
  dropped/        requests e planos descartados, na hora
```

- Entrada do `index.json`: `kind` (`request` | `plan`), `name`, `path`, `status` final (`main`, `promoted` ou
  `dropped`), `since` (a data em que chegou a esse status), `archived` (a data do arquivamento) e os campos que tinha
  no JSON vivo (`focus`, `type`, `criticality`, `plan` ou `request`, `summary`); em `dropped`, também `reason`, `by` e
  `from` (o status em que estava).
- Para isso, os JSONs vivos ganham `since` em cada entrada, gravado pelo script a cada mudança de `status`.
- Descartar não espera: `drop <name> --reason "..." [--by <name>]` leva na hora o arquivo para `archive/dropped/` e a
  entrada para o `index.json`. `dropped` deixa de ser status dos JSONs vivos.
- Um nome é único entre os três JSONs; o script resolve `by`, `plan` e `request` em qualquer um deles, e o `check`
  confere.

### `/caw-archive [--plans|--requests] [--days N]` (no produto, `/archive`)

- Sem opção, arquiva os dois; `--plans` ou `--requests` limita a um.
- Requests: os de `status: main` com `since` de mais de N dias (padrão 7).
- Planos: os `promoted` com `since` de mais de N dias, como os requests: depois de promovido, a verdade é o request.
- Mostra a lista antes de mover e move tudo num commit só (`chore(requests): archive <n> requests and <m> plans`).
- Nada a arquivar: diz isso e não faz commit.

### O que o arquivo muda no resto

- `maintainers/archive/README.md` é o único arquivo dali que uma instrução pode citar. O `check` falha numa regra,
  skill, agente, hook ou brief que mande ler `archive/` ou o `index.json`, menos o script e a skill `/caw-archive`.
- O script lê o `index.json` (por exemplo para `show <name>` de um request antigo, com `--archive`); o modelo não.
- A revisão da release lê os requests em `qa` e `main` do ciclo pelo JSON vivo: o padrão de 7 dias deixa os da última
  release fora do arquivo. Se a release atrasar mais que isso, o script nunca arquiva um request em `main` cuja
  versão é mais nova que a última tag lançada.

### Produto primeiro, manutenção por camada (nada copiado)

- A lógica existe uma vez, no produto: um script em `workspace/scripts/` (por exemplo `requests.py`, chamado por
  `aiwp-cmds.sh requests ...`) lê e escreve os JSONs de requests, planos e arquivo, recebendo a raiz dos dados
  (`custom/` no produto, `maintainers/` aqui) e os nomes das bases. Os testes de cenário ficam em
  `workspace/scripts/tests/`.
- A manutenção não tem `tests/caw-requests.sh` com lógica própria: no máximo um wrapper de poucas linhas que chama o
  script do produto com `--root maintainers`. O `tests/caw-work.sh` chama o mesmo script para o commit de start.
- O comportamento é descrito nas regras e skills do produto (`workspace/rules/git.md` "Requests", `/request --status`,
  `/archive`, `/new-request`, `/merge`, `/promote`); aqui só as camadas: `/caw-request` e `/caw-new-request` ganham
  linhas de "Mapping" (`custom/requests/` → `maintainers/requests/`), `/caw-archive` nasce como camada
  (`@workspace/rules/skills/archive/SKILL.md`, "Ignore from the product skill", "Mapping", "CAW rules"), e
  `.claude/rules/process.md` passa a apontar para a regra do produto em vez de repetir o ciclo de vida.
- O `caw-layers` do `tests/check.sh` já cobre skills, regras e agentes com contraparte no produto.

### O commit de start e a regra de segurança

A exceção de `git.md` "Remote" e `security.md` passa de "rename puro + a célula Status" para "rename puro de
`to-do/` para `doing/` + só os campos `status`, `work` e `branch` da entrada desse request no JSON". O script confere esse
formato antes do push, como hoje.

### Migração

Um script, uma vez, num commit só: as pastas renomeadas (`requests/*.md` → `to-do/`, `qa/` → `dev/`, `done/` → `main/`, menos os absorvidos, que vão para
`maintainers/archive/dropped/` com `by: git-flow`; depois, um
`/caw-archive` arquiva o que já tem mais de 7 dias em `main` e `promoted`;
atenção: a `qa/` de hoje quer dizer "em `developer`" e vira `dev/`, e a nova `qa/` nasce vazia), o JSON gerado da tabela atual e das rodadas, os campos novos preenchidos com um valor proposto para o dono
conferir, e a tabela removida do README.

## Próximos passos (fora deste plano)

Depois que este estiver em `main`, o plano `index-everywhere` leva o padrão ao resto da manutenção e do produto: os índices
escritos em `.md` hoje (por exemplo a seção "Reference" de `workspace/AGENTS.md`, de onde `tests/caw-session-index.py`
monta o índice da sessão; as listas de skills, scripts e ferramentas dos READMEs; `docs/`) viram um `index.json` por
pasta, e o hook do índice da sessão passa a ler JSON. Fica fora daqui porque mexe em hooks e no que toda sessão
carrega (esforço alto).

## Opções

- **A. Fazer tudo, depois do `git-flow`** (recomendada): pastas, JSON, script, `--status`, aqui e no produto.
  Ganho: situação determinística, pastas alinhadas com as branches. Custo: toca `caw-work.sh`, `aiwp-cmds.sh`, as
  skills de request e merge, `git.md`, `security.md`, `check.sh` e os testes de `session-rename`/`session-title`, que
  leem as pastas.
- **B. Só o JSON e o `--status`, pastas como hoje.** Menor, mas o sentido duplo de `qa/` fica para outro request.
- **C. Só na manutenção, produto depois.** Menor, mas quebra a camada: `/caw-request` e `/caw-merge` são camadas sobre
  `/request` e `/merge`, e o mapeamento de pastas divergiria.

## Recomendação

A, rodando depois que `git-flow` estiver em `developer`: os status `dev` e `qa` só têm
sentido com a branch `qa` e o `/promote`, e os dois mexem nas mesmas skills e scripts.

## Decisões para o dono

- **D-1.** Decidida pelo dono: `status` `to-do`, `doing`, `dev`, `qa`, `main`, pela posição do código no git flow;
  os descartados (cancelados, absorvidos ou substituídos) em `maintainers/archive/dropped/` (D-2d).
- **D-2.** Decidida pelo dono: o `status` no JSON e a pasta com o mesmo nome; o JSON manda, o script move, o `check`
  confere.
- **D-2b.** Decidida pelo dono: o JSON traz o `path` de cada request e nenhuma instrução manda ler as pastas; o
  `check` falha numa instrução que mande.
- **D-2c.** Decidida pelo dono: planos só `planning` e `promoted`; sem regras a mais.
- **D-2d.** Decidida pelo dono: `maintainers/archive/` com `requests/`, `plans/`, `dropped/`, um `index.json` único e
  um README que manda não ler nada dali sem pedido; `/caw-archive [--plans|--requests]` (no produto, `/archive`).
  Decidido: arquiva o que está em `main` ou `promoted` há mais de 7 dias (planos pela idade, como os requests); só pelo
  comando, nunca sozinho na release.
- **D-2e.** Decidida pelo dono: o padrão `index.json` por pasta de coleção, com os `.md` sem índice de arquivos (só
  nome e descrição para o humano); aqui para requests, planos e arquivo, depois para toda a manutenção e o produto
  num plano próprio.
- **D-3.** Decidida pelo dono: `type` dos Conventional Commits mais `security`; e `priority` `high` | `medium` |
  `low`, uma classificação, não uma posição. A ordem não é guardada: `next` a calcula (maior `priority` cujo `after`
  já está em `dev` ou além e cujo `notWith` não está em `doing`; empate pela `created` mais antiga). Mudar a ordem é
  mudar um campo de um item, nunca reescrever o índice.
- **D-4.** Decidida pelo dono: `focus` na manutenção é `all` (produto e manutenção), `caw` (só a manutenção) ou `prod`
  (só o produto), dito uma vez no plano e herdado pela cadeia (request, estágios, `/caw-merge`, os changelogs: o de
  `workspace/` só em `prod` e `all`). No produto, `focus` é o projeto, a POC ou a ferramenta, pelo nome. O `check`
  avisa quando o diff contradiz o `focus` (um `caw` que mexe em `workspace/`).
- **D-5.** Decidida pelo dono: o script nasce no produto e serve os dois; um `index.json` é criado quando o primeiro
  arquivo daquela coleção é criado, em qualquer lado (nada de índice vazio instalado). `/new-request` divide um request
  grande em `<name>-part-1`, `-part-2`... ao criá-lo, cada parte com `after` na anterior.
- **D-6.** Decidida pelo dono: `round` no índice, perguntado pelo `/new-request` e gravado pelo script; o cabeçalho
  do request não o repete.
- **D-6b.** Decidida pelo dono: esquema comum para requests e planos, dois arquivos (`maintainers/plans/index.json` e
  `maintainers/requests/index.json`).
- **D-7.** Decidida pelo dono: os requests de `qa/` de hoje vão todos para `dev/` (o git flow ainda não existe); no
  primeiro `/promote qa`, todos os de `dev` sobem para `qa`.
- **D-8.** Decidida pelo dono: fora deste plano, no plano `scripts-no-copy`. Por enquanto, uma linha provisória em
  `.claude/rules/scripts.md` ("CAW rules"), lida na criação de um script, faz o código novo nascer no produto com um
  wrapper aqui; o request daquele plano a substitui e remove. O script do índice já nasce assim.
- **D-9.** Decidida pelo dono: sem esquema único do projeto por agora; um esquema para requests e planos. O resto da
  análise (keywords, `created`, `history` sem hash, nada de binário) vale.

### Ordem de execução: obrigatória ou sugerida

- Hoje toda ordem é lida como obrigatória: `.claude/rules/process.md` passo 4 ("a request starts only after the ones it
  depends on are merged") e o README dos requests não distinguem uma dependência real de uma sugestão de sequência.
- Cada dependência passa a ter um tipo, no índice:

  ```json
  "after": [{"name": "project-skeleton", "order": "required"}, {"name": "docs-polish", "order": "suggested"}]
  ```

  | `order` | Quando usar | O que `next` e `/request` fazem |
  | --- | --- | --- |
  | `required` | o request usa o que o outro cria: o esqueleto antes do backend; `-part-1` antes de `-part-2` | não oferece nem abre o request até o outro estar em `dev` ou além; `/request <name>` recusa e diz qual falta |
  | `suggested` | uma sequência que ajuda, sem dependência real: várias melhorias soltas | usa para ordenar depois da `priority`; `/request <name>` roda mesmo fora da ordem, com um aviso de uma linha |

- Sem `order`, a dependência é `suggested`: obrigatória só quando quem escreve o request diz por quê. O `/new-request`
  pergunta o tipo de cada dependência e escreve o motivo de uma `required` no request ("Depends on").
- As partes de um request dividido (`-part-1`, `-part-2`...) são sempre `required` entre si, gravadas pelo script.
- `notWith` (não rodar ao mesmo tempo) continua sempre obrigatório: é colisão de arquivos, não ordem.
- O comportamento vai para a skill `/request` do produto (e para `/new-request`, que grava), e a camada
  `/caw-request` só mapeia; a frase de `process.md` passo 4 passa a apontar para a regra.

### Etapas (steps): modelo e esforço no índice, número da etapa no `.md`

- As etapas são as de um mesmo request, não as partes `-part-N`, que são requests separados.
- No índice, cada etapa tem `id`, `model`, `effort`, `status` (`pending` | `doing` | `done`) e o perfil:

  ```json
  {"name": "git-flow", "model": "claude-opus-5-5", "effort": "high", "steps": [
    {"id": "step1", "model": "claude-opus-5-5", "effort": "high", "profile": "developer", "status": "done"},
    {"id": "step2", "model": "claude-sonnet-5-5", "effort": "medium", "profile": "developer", "status": "pending"}
  ]}
  ```

- No `.md` não há tabela de etapas: o número da etapa vai antes do título de cada seção ou subtítulo que pertence a
  ela (`## step1: BR-1 ...`, `### step2: AC-4 ...`). Quem lê o request vê o que cada etapa faz; o modelo, o esforço e o
  estado ficam só no índice. O `check` confere que todo `stepN` citado no `.md` existe no índice e vice-versa.
- O `model` e o `effort` no topo do request são os da partida, calculados pelo `/new-request` a partir da `step1`;
  o `--status` mostra também os da próxima etapa não feita.
- O `/request` retoma pela primeira etapa não `done`, lida no índice; fechar uma etapa é `set <name> step2 done`
  pelo script. A escada de esforço (`workspace/rules/models.md` "Effort ladder") continua por item; quando ela sobe
  uma etapa, o script grava o novo esforço e o `history` guarda a subida.

### Modelo e esforço de cada etapa: o `/new-request` decide, perguntando

- Padrão de toda etapa: `claude-opus-5-5`, `medium`.
- O `/new-request` pode propor outro, etapa a etapa, sempre com uma linha de justificativa, e grava só depois que o
  dono confirma (uma pergunta no formato de decisão, com todas as propostas juntas):

  | Proposta | Quando | Limite |
  | --- | --- | --- |
  | `opus` `high` | hooks, instalador, segurança, migração, ação destrutiva, um bug em código que existe (já é regra: `models.md`) | o piso de `high` nesses casos não baixa |
  | `sonnet` `medium` | código mecânico ou que segue um padrão já existente (renomear, mover, um caso a mais de um teste); documentação | nunca em hook, instalador ou segurança |
  | `haiku` `low` | só leitura e escrita de texto: levantar onde algo é usado, resumir, escrever ou ajustar um documento | **nunca código**: nem script, nem teste, nem configuração |

- Fable nunca: só o dono o liga, pela `/model` (`models.md`).
- A sessão principal continua em `opus`; o modelo de uma etapa é o dos subagentes que a executam, passado na chamada
  (`models.md`: toda chamada diz modelo e esforço). Trocar o modelo da sessão principal relê a sessão sem cache.

### Avaliação: o modelo consegue fazer essa escolha?

- Sim, para o que é objetivo, que é a maior parte: quais caminhos a etapa toca (hook, instalador, segurança já têm piso
  `high`), se é código ou texto, se segue um padrão existente ou cria um desenho novo, o tamanho. São os mesmos
  critérios da seção 11 do `workspace/templates/request.md`, só que aplicados por etapa.
- Não, para a dificuldade escondida: um bug que só aparece rodando, um código legado pior que parece. Ninguém acerta
  isso na hora de escrever o request. A rede é a escada de esforço, que já existe e sobe a etapa sozinha.
- O erro barato é o que importa: errar para cima custa dinheiro; errar para baixo em código custa retrabalho. Por isso
  `haiku` fica fora de código e `sonnet` fora das áreas de piso `high`, e qualquer desvio do padrão passa pelo dono.
- Com o `history` das etapas (o esforço proposto, o que a escada precisou), dá para medir depois quanto o `/new-request`
  acerta e ajustar a tabela; fica como próximo passo, não neste plano.

### Rodadas

- A rodada (em que release o request entra) é atributo de planejamento, como `priority`: fica no índice (`round`), e o
  `/new-request` a pergunta e a grava pelo script. O cabeçalho do request não a repete, para não haver duas fontes;
  `show <name>` mostra o arquivo com os campos do índice em cima.
- Não há JSON separado de ordem: com `priority`, `round` e `after`, nenhuma mudança de ordem reescreve o índice.

- **D-10.** Decidida pelo dono: dependência com `order` `required` ou `suggested`, na skill `/request` do produto;
  sem `order` dito, `suggested`. Na migração, cada dependência atual é classificada com o dono.
- **D-11.** Decidida pelo dono: `model`, `effort` e `steps` no índice; no `.md`, o número da etapa antes do título de
  cada seção (`## step1: BR-1 ...`), sem tabela.
- **D-12.** Decidida pelo dono: o `/new-request` calcula modelo e esforço de cada etapa; padrão `opus` `medium`; propõe
  subir, ou baixar para `sonnet` ou `haiku`, com justificativa e confirmação do dono; `haiku` nunca para código.

## Decisões assumidas (o dono pode reverter)

- O README de `maintainers/requests/` fica só com o comportamento: as fases, o ciclo de vida e quem move o quê.
- A ordem de execução é a ordem do array no JSON.
- `/caw-request --status` é só leitura e não precisa de request aberto.
- O JSON é em inglês, como todo arquivo do repositório; o `--status` mostra na língua do dono.
- Depende de: `git-flow` (pastas e `/promote`), `plans-and-requests-branch` e `merge-queue` (mexem em `/caw-merge`).

## REVISÃO

Revisão de contexto limpo (2026-12-05), só leitura do código e das regras. "plano:N" é a linha deste arquivo antes
desta seção. O que não pôde ser conferido está marcado "não verificado".

### 1. Resumo

- O diagnóstico é real e o núcleo (um índice por pasta, um script, status pela posição do código) é bom e cabe nos
  pontos fixos.
- O plano ainda não é executável: faltam a resolução de conflitos do `index.json` entre sessões paralelas, qual branch
  guarda a verdade nas promoções, e o lado do produto (vários projetos por request, `custom/` compartilhado, migração
  das instalações).
- Há sobras de rascunhos que se contradizem (ordem do array x `priority`, `criticality` x `priority`, `focus`, nome do
  script, unicidade do nome) e o texto da exceção do commit de start não bate com o que o script grava.
- `model` por etapa, o marcador `## stepN:`, `keywords`, `history`, `round` e o arquivo por idade somam burocracia sem
  reduzir erro; dá para cortar ou adiar.

### 2. Achados, do mais grave ao mais leve

#### R-1. Conflito de merge no `index.json` entre sessões paralelas, sem resolução determinística (lacuna, risco)

- Evidência: plano:106-107 só diz "um objeto por linha para diminuir conflitos". O índice é escrito em branches de
  trabalho: `set <name> step2 done` (plano:330); o movimento para `dev` é commitado no clone antes da fase 1
  (`.claude/skills/caw-merge/SKILL.md:21-23`, `81-88`); a resposta `request` do quadro de avisos cria um request no
  clone (`.claude/rules/process.md` passo 6); planos e requests passam a nascer em branch de trabalho, aqui e em
  `custom/` (`maintainers/requests/plans-and-requests-branch.md:19-28`). Ao mesmo tempo `developer` anda pelos commits
  de start (`tests/caw-work.sh:564-611`) e pelos merges das outras sessões.
- Comportamento do git (conhecido; não verificado por execução nesta revisão): duas mudanças em linhas vizinhas
  conflitam, dois acréscimos no mesmo ponto conflitam, e o último elemento de um array JSON muda de linha quando ganha
  a vírgula.
- Se ficar: conflito rotineiro no passo 1 de `/merge` ("Bring the base in"), resolvido à mão pelo modelo dentro de um
  JSON, contra "só o script escreve" e com erro silencioso (uma entrada perdida ou duplicada).
- Sugestão: um comando `merge` no script (três versões, casadas por `name`, campo a campo), registrado como merge
  driver pelo `open` dos dois lados (ele já configura os hooks do clone) ou chamado pelo `/merge` quando o passo 1
  conflita; entradas ordenadas por `name` (D-3 já diz que a ordem não é guardada). Sobra conflito só quando o mesmo
  campo do mesmo item mudou dos dois lados, e esse vai ao humano. Com o driver, o arquivo pode ser um campo por linha
  (ver R-16).

#### R-2. Não está dito qual branch guarda a verdade nem em que commit entram `dev → qa`, `qa → main` e o fix (lacuna)

- Evidência: plano:84-90 e 101-102 dão só "entra por `/promote qa`" e "`/promote main`". No git flow, a produção parte
  da `rc` e nunca há merge de `developer` para `main` (`maintainers/plans/git-flow.md:106-109`); `developer` e `qa` só
  aprendem a versão final no fechamento do ciclo (`git-flow.md:158-170`); um fix nasce da ponta da `qa` ou da `main`
  (`git-flow.md:135-156`), onde o request dele não existe. Hoje o request "lives only on `developer`"
  (`.claude/skills/caw-merge/SKILL.md:246-248`).
- Se ficar: três cópias diferentes do índice (`developer`, `qa`, `main`); a `main` publica um índice que diz `doing`
  ou `qa`; cada descida de fix conflita no índice; `next` responde diferente conforme a branch.
- Sugestão: declarar que a verdade é o índice da `developer` (no produto, o de `custom/`), e que as cópias em `qa` e
  `main` nunca são lidas; `dev → qa` no commit de versão do `/promote qa`; `qa → main` na branch do fechamento do
  ciclo em `developer`; o request de um fix muda de `doing` direto para `qa` ou `main` na descida que chega a
  `developer`. E a tabela fechada das transições, que "só os passos permitidos" (plano:135) supõe e não lista:
  `to-do → doing`, `doing → to-do`, `doing → dev`, `to-do → dev` (o que nunca passou por `doing/` e o request solto:
  `caw-merge/SKILL.md:49`, `84-85`), `dev → qa`, `qa → main`, `doing → qa`, `doing → main`, qualquer um → descartado.

#### R-3. Falta o campo que diz quais requests sobem em cada promoção (lacuna)

- Evidência: plano:196-198 fala da "versão" de um request, que nenhum campo guarda. D-7 (plano:283-284) só resolve o
  primeiro `/promote qa`. A produção leva a `rc` homologada, não a ponta da `qa` (`git-flow.md:107`); o request do git
  flow manda escrever `Published in qa vX.Y.Z-rc.N` dentro de cada request (`maintainers/requests/doing/git-flow.md:216-217`),
  que é um status num `.md` (contra plano:35-37).
- Se ficar: `/promote main` não tem como saber quais requests de `qa` entraram na `rc` homologada e quais vieram numa
  `rc` posterior; alguém volta a ler os `.md`.
- Sugestão: campos `rc` (gravado no `/promote qa`) e `version` (no `/promote main`); `/promote qa` move todo `dev` do
  foco promovido; `/promote main` move os `qa` com `rc` até a homologada; a linha da BR-39 vira esse campo.

#### R-4. No produto, um status por request não cabe num request de vários projetos (divergência)

- Evidência: plano:39-40 e 92 dão `custom/requests/<status>/<name>.md`. Hoje é `qa/<project>/` e `done/<project>/`, e
  "a request that touched several projects gets one copy per project" (`workspace/rules/git.md:106-109`;
  `workspace/rules/skills/merge/SKILL.md:36`, `58`, `76`). No git flow cada repositório de `projects/` tem a sua `qa`
  e a sua `main`, e o humano escolhe quais projetos promover (`git-flow.md:334-335`).
- Se ficar: projeto A promovido e B não, e o request não tem status certo; a revisão da release perde o filtro "todo
  request de `qa/<project>/`".
- Sugestão: no produto, um request tem um projeto só (`focus`), e o `/new-request` divide o que toca vários em partes
  por projeto (o mecanismo de D-5); a revisão filtra por `focus`. A alternativa (status por projeto dentro da entrada)
  é mais cara. Decisão do dono (pergunta P-1). Junto: a linha `**Project:**` do request
  (`workspace/templates/request.md:3`) passa a duplicar `focus`.

#### R-5. No produto, o `index.json` de `custom/` é um arquivo de trabalho compartilhado entre sessões (lacuna, risco)

- Evidência: `/request` resolve e escreve no checkout da raiz, "never a clone" (`workspace/rules/skills/request/SKILL.md:12`);
  `custom/` é commitado por caminho, e "Other sessions' files stay out" (`workspace/rules/git.md:61`, `113`).
- Se ficar: duas sessões leem, mudam e gravam o mesmo arquivo (a última apaga a outra), e o commit por caminho de uma
  leva a mudança ainda não commitada da outra.
- Sugestão: toda escrita do script é trava + leitura + validação + troca atômica do arquivo (o padrão de
  `workspace/scripts/attempts.py:165`, `184`) e, em `custom/`, o commit por caminho dentro da mesma trava. Na
  manutenção a raiz só é escrita pelo `start`, que já confere árvore limpa.

#### R-6. O texto da exceção do commit de start não bate com o que o script grava (divergência com o ponto fixo 6)

- Evidência: plano:217-219 diz "só os campos `status`, `work` e `branch`"; o esquema manda gravar também `path`,
  `since` e `history` a cada movimento (plano:51, 56, 57, 119, 177). Hoje o formato é conferido antes do push: um
  rename 100% igual e uma célula (`tests/caw-work.sh:533-545`).
- Se ficar: ou a conferência recusa o próprio commit, ou a regra dura descreve menos do que entra.
- Sugestão: a exceção passa a "rename puro entre `to-do/` e `doing/` + no `index.json`, só a entrada desse request, só
  os campos que o movimento grava", com a lista fechada no texto; a conferência é semântica (os dois JSONs comparados
  campo a campo) e mora no script do produto, no lugar do `readme_status` embutido (`tests/caw-work.sh:350-480`).
  Tirar `work` (R-7) e `history` (R-16) deixa a lista em `status`, `path`, `since`, `branch`: tão estreita quanto
  hoje. O `start` também recusa por `after` `required` e `notWith`.

#### R-7. `work` no índice versionado é estado local da máquina e envelhece (divergência)

- Evidência: plano:113, 128. O `start` roda antes do clone abrir e só conhece `--branch` (`tests/caw-work.sh:620-639`);
  retomar não faz commit e pode usar outra pasta (`.claude/skills/caw-request/SKILL.md:99-103`;
  `workspace/rules/skills/request/SKILL.md:38`); a pasta do trabalho já vem do `status` (`tests/caw-work.sh:641-677`).
- Se ficar: um caminho de `tmp/work/` que não existe em outra máquina nem depois de um `--resume`, num arquivo público.
- Sugestão: tirar `work` do índice; `list` cruza com o `status` na hora (plano:132 já prevê). `branch` fica: está no
  remoto.

#### R-8. "Nome único entre os três JSONs" contradiz os dados: plano e request têm o mesmo nome (divergência)

- Evidência: plano:49 e 180. Existem `maintainers/plans/git-flow.md` e `maintainers/requests/doing/git-flow.md`, e o
  mesmo vale para `tools-hub`, `fork-my-rules`, `test-the-difference`, `profiles` e quase todos; o próprio exemplo do
  plano é "promoted to git-flow" (plano:155). E o nome com ou sem `.md`: plano:106 diz "nome do arquivo", o exemplo
  usa `"name": "git-flow"`, e hoje o nome é dado com `.md`, "never add `.md`"
  (`.claude/skills/caw-request/SKILL.md:46-48`; `workspace/rules/skills/request/SKILL.md:15`).
- Se ficar: a migração falha no primeiro `check`, e `show git-flow` é ambíguo.
- Sugestão: único por `kind`; os comandos recebem o tipo (`show request git-flow`); `name` é o arquivo sem `.md`, e o
  comando aceita as duas formas.

#### R-9. O plano de um request ainda em execução vai para o arquivo (divergência)

- Evidência: plano:154, 187 e D-2d arquivam o plano 7 dias depois de `promoted`. Mas "Read the plan the request names
  too" (`.claude/skills/caw-request/SKILL.md:54`), "The plan stays the design reference" (`.claude/rules/process.md`
  passo 2) e "Read the plan before running its request" (`maintainers/plans/README.md:5-6`). O plano `git-flow` foi
  promovido em 2026-12-04 e o request está em `doing/`.
- Se ficar: a sessão que roda o request precisa de um arquivo que nenhuma instrução pode mandar ler (plano:193-194).
- Sugestão: o plano é arquivado junto com o seu request (quando o request é arquivado ou descartado), nunca pela
  idade. Ou o dono confirma que o plano deixa de ser referência e as três frases saem (P-3). Junto: `distribution.md`
  ("Built in the 0.1.0 publication") e `terms-list.md` não têm request e não cabem em `promoted` (plano:157).

#### R-10. Status e atributos continuam escritos nos `.md` (divergência com o ponto fixo 3)

- Evidência: plano:155 mantém `Status: promoted to ...` no plano e plano:90 mantém "Released in vX.Y.Z", contra
  plano:35-37. Não são citados: `**State:** idea|ready` (`.claude/skills/caw-new-request/SKILL.md:52`),
  `Status: draft ... Criticality:` (`workspace/rules/skills/draft-prompt/SKILL.md:20`, `29`; `CLAUDE.md` "Language";
  `workspace/AGENTS.md:14`), `**Project:**`, `Merge into developer pending.` (`workspace/rules/skills/merge/SKILL.md:98`).
- Se ficar: duas fontes para `ready`, criticidade, projeto e versão, que é o problema que o plano quer acabar.
- Sugestão: listar as linhas de cabeçalho que saem dos `.md` e dizer que `show` as imprime em cima do arquivo
  (plano:366 já diz isso para `round`).

#### R-11. Os `check` de texto não são determinísticos como estão descritos (risco)

- Evidência: plano:36-37 ("um status escrito num `.md`", "um nome citado"), 96-97 ("uma ordem de listar ou varrer") e
  193-194. O `tests/check.sh` hoje não confere nada de requests (nenhuma ocorrência de `requests` nele).
- Se ficar: ou um regex largo que barra merges por falso positivo (um check que falha é consertado, nunca pulado), ou
  um check que não pega nada.
- Sugestão: trocar por padrões literais: nas instruções (`.claude/`, `workspace/rules/`, `workspace/AGENTS.md`,
  `CLAUDE.md`), nenhum caminho `requests/<status>/`, `plans/<status>/`, `archive/` nem `index.json`, fora uma lista
  de exceções (a regra do índice, o README do script, a skill do arquivo); nos itens, nenhuma das linhas de cabeçalho
  de R-10. Tirar o check do "nome citado", que não tem forma de ser detectado.

#### R-12. Sobras de rascunhos que se contradizem (divergência interna)

- Ordem: "a ordem de execução" do array (plano:106, 156, 379) e "o primeiro `to-do`" (plano:133) contra D-3 e
  plano:367 ("a ordem não é guardada").
- `criticality` (plano:113-114, 124, 141) contra `priority` (D-3, plano:364); o exemplo não tem `priority`.
- `focus`: `project|poc|tool|maintenance|product` com `name` (plano:122 e o exemplo) contra `all|caw|prod` (D-4).
- O script: `index.py` por `aiwp-cmds.sh index` (plano:60) contra `requests.py` por `aiwp-cmds.sh requests`
  (plano:202-203); `list` cita `caw-work.sh status` dentro de um script do produto (plano:132).
- "Um esquema para o projeto inteiro" (plano:44) contra D-9.
- `after` como lista de nomes (plano:113) contra lista de objetos (plano:298).
- Planos: `maintainers/plans/README.md:15` diz `draft`, `planned`, `promoted`; o plano diz `planning`, `promoted`; a
  linha de status deste plano diz `draft` e a de `scripts-no-copy.md` diz `planning`.
- Migração: "`by: git-flow`" para todos os absorvidos (plano:224), mas três foram incorporados a
  `release-main-sha-check` (`maintainers/requests/README.md:141-143`).
- `history` é `[{status, date}]` (plano:57) e depois guarda subidas de esforço (plano:332, 359).
- plano:196-198: um request em `main` já foi lançado numa tag; a ressalva não tem caso, e a revisão da release lê os
  de `qa`, que nunca são arquivados.

#### R-13. `model` por etapa não tem onde valer (divergência com `workspace/rules/models.md`)

- Evidência: plano:316-348. A sessão principal roda o perfil no modelo dela e o padrão é um agente, sem subagente
  (`models.md:39`, `85`); as skills fixam `opus` (`models.md:13`); por etapa só o esforço é passado (`models.md:80`);
  não há agente que escreva em `haiku` (`models.md:17-31`: `docs-writer` é `sonnet`, `verifier` só roda checagens). A
  escada é por item e chama um subagente `developer` em `high`, sem subir a etapa (`models.md:50-57`), ao contrário de
  plano:331-332. O perfil pode ser vários (`workspace/templates/request.md:86`), e o exemplo guarda um só.
- Se ficar: uma etapa `sonnet` ou é ignorada, ou obriga a delegar a etapa inteira a um subagente sem contexto, o que
  `models.md:85` diz para evitar; o `model` do topo do request não muda nada, porque só o dono troca o modelo.
- Sugestão: no índice, por etapa, só `effort`, `profile` (lista) e `status`; o modelo segue a tabela de agentes. Se o
  dono quiser o modelo por etapa (P-4), a regra tem de entrar em `models.md`: etapa com modelo diferente é delegada
  inteira, a qual agente. Tirar `model` e `effort` do topo (derivados da `step1`).

#### R-14. O marcador `## stepN:` nos títulos não cabe no formato do request (risco)

- Evidência: plano:325-327. No template, BR e AC são itens de lista sob dois títulos, não títulos
  (`workspace/templates/request.md:33-45`); a tabela da seção 11 é o único lugar que descreve cada etapa
  (`request.md:84-92`); os títulos são lidos pelo workspace (`request.md:9`;
  `workspace/rules/skills/request/SKILL.md:22` acha a seção "Steps and effort").
- Se ficar: uma regra vale para várias etapas e uma etapa cobre várias regras; forçar o número no título obriga a
  reescrever o request por etapa, e some a descrição do que cada etapa entrega.
- Sugestão: a seção 11 fica, como lista (`- step1: <fatia> — <por quê>`), sem esforço nem estado, que vão para o
  índice; o `check` casa os ids; requests já entregues (`dev`, `qa`, `main`, arquivo) ficam fora do check.

#### R-15. Migração: ordem com o `git-flow`, o produto instalado e os dados de hoje (lacuna)

- O request `git-flow`, em `doing/`, constrói `/promote` com `requests/qa/` no sentido de hoje e `done/` no
  `/promote main` (`maintainers/requests/doing/git-flow.md:179-180`, `318`); este plano refaz as mesmas skills e
  scripts logo depois. E D-7 supõe que este plano esteja em `developer` antes do primeiro `/promote qa`; não está
  dito (P-2).
- Produto: plano:221-227 só migra a manutenção. Uma instalação tem `custom/requests/` com `doing/`, `qa/<project>/`,
  `done/<project>/` e `custom/plans/README.md` (`workspace/scripts/aiwp.sh:1387`, `1403-1405`);
  `workspace/scripts/workspace-import.py:5261` grava requests direto na pasta; os hooks resolvem o request pela pasta
  (`workspace/scripts/session-title.py:96-105`, `session-rename.py:376-383`). Nenhum está na lista de custo
  (plano:240-242).
- Dados: `git-flow` está em `doing` com as dependências ainda pendentes (`maintainers/requests/README.md:66`), então
  o check de `required` falha no primeiro dia; e há dependências de marcos que não são requests ("After the first
  release", README:64; "The first installation", README:45), que `after` não expressa.
- Sugestão: um comando `init` no script, que monta o índice a partir das pastas, usado pela migração daqui e pela de
  uma instalação (uma lógica só); dizer quem o roda no produto (P-6); `after` aceita o nível exigido (`dev` ou
  `main`), ou o marco fica em prosa no request; a classificação de D-10 marca como `suggested` o que já foi furado.

#### R-16. Campos e regras que somam burocracia sem reduzir erro (simplificação)

- `keywords`: "termos na língua do dono" (plano:54) contra "o JSON é em inglês" (plano:381) e `CLAUDE.md`
  "Language"; mantido à mão, envelhece; `find` já cai no conteúdo dos arquivos (plano:63). Tirar.
- `history`: repete o git, pelo argumento do próprio plano (71-74), e engorda o commit de start. Tirar; `since` e
  `created` bastam para o arquivo.
- `round`: `next` não o usa (D-3) e já há `priority` e `after`. Tirar, ou só etiqueta.
- `workspace/schemas/index.schema.json`: a biblioteca padrão do Python não valida JSON Schema e o produto não usa
  outra (nenhum `jsonschema` em `workspace/`); o arquivo seria uma segunda fonte ao lado do código que valida. A
  tabela de campos mora no script e sai no `--help`. (Efeito de uma pasta nova na lista de inclusão do instalador:
  não verificado.)
- Pastas por status para os planos: mover quebra as referências `plans/<name>.md` (34 em 27 arquivos, fora `i18n/`)
  sem ganho, já que ninguém lista pastas. Planos numa pasta só, status só no índice.
- Arquivo por idade e a skill `/archive`: ninguém lista as pastas e o script lê centenas de itens em milissegundos
  (plano:75); o ganho é pequeno. Agora só `dropped`; o arquivamento de `main` fica para depois, ou para a release.
- Um objeto por linha: com `steps` e `summary`, linhas de mais de mil caracteres, ilegíveis no diff da revisão. Com o
  driver de R-1, um campo por linha.
- Partes (`-part-N`, D-5) e etapas se sobrepõem: falta o critério (parte = entra em `developer` sozinha, com o resto
  funcionando; etapa = fatia do mesmo merge).

#### R-17. Lacunas menores (lacuna)

- Permissão: `.claude/settings.json:35-36` só libera `bash tests/caw-work.sh *`; um wrapper novo pede autorização a
  cada `show` ou `next`. Passar por `caw-work.sh`, ou uma regra `allow`, que só o dono muda (P-5).
- `/new-request` hoje não escreve fora do request e do plano (`workspace/rules/request-writing.md:173`) e só roda os
  comandos do seu commit (`workspace/rules/skills/new-request/SKILL.md:14`): o plano tem de abrir o script ali.
- `--status` sem filtro mostra 65 requests (18 pendentes, 2 em `doing/`, 37 em `qa/`, 8 em `done/`): por padrão só
  `to-do` e `doing`, e a contagem do resto.
- `type: security` não tem prefixo de branch no git flow (`git-flow.md:53-57`); dizer qual propõe.
- `notWith`: dizer que vale nos dois sentidos, declarado de um lado só.
- Onde o `check` do índice roda no produto: em toda escrita do script e no `status`; hoje nada confere `custom/`.

### 3. O que está bom como está

- O problema é real e conferido: o README diz "Nothing runs now" com dois requests em `doing/`
  (`maintainers/requests/README.md:32`, `66`, `69`), e `maintainers/plans/README.md:25`, `35-38` aponta para caminhos
  que já mudaram.
- Status pela posição do código resolve o sentido duplo de `qa/` que o `git-flow` deixou em aberto.
- Um script no produto com wrapper aqui, a regra de leitura única, `next` calculado, `/request --status` só leitura.
- O que ficou de fora (hash e data de push no índice, índice binário, o modelo lendo o JSON) está bem argumentado.
- `required` x `suggested`, com `suggested` como padrão; `notWith` sempre obrigatório.
- Nenhum índice vazio instalado (D-5); `haiku` nunca em código e Fable nunca; a avaliação honesta de plano:350-360.
- A exceção do commit de start continua estreita no espírito; falta só o texto (R-6).

### 4. Perguntas para o dono

- P-1. No produto, um request que toca vários projetos: dividir em partes por projeto (recomendado) ou um status por
  projeto dentro da entrada?
- P-2. O request `git-flow`, em execução, deixa de mexer no sentido de `requests/qa/` e na linha `Published in qa`
  (ficam para este plano), ou aceita-se refazer? E este plano entra antes do primeiro `/promote qa`?
- P-3. O plano é arquivado junto com o request (recomendado), ou pela idade, e então deixa de ser leitura obrigatória
  ao rodar o request?
- P-4. `model` por etapa: tirar e deixar a tabela de agentes decidir (recomendado), ou mudar `models.md` para delegar
  inteira a etapa de outro modelo?
- P-5. A regra `allow` do script do índice em `.claude/settings.json`: uma nova, ou o comando passa por
  `tests/caw-work.sh`?
- P-6. Instalações existentes: o índice de `custom/` é montado sozinho no `aiwp update`, ou por um comando que a
  pessoa roda?
- P-7. Pastas por status: mantidas para os requests (D-2); para os planos, uma pasta só com o status no índice?
