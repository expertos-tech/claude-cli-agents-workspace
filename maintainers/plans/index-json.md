# Um `index.json` por pasta de coleção: requests, planos e arquivo

Status: draft (2026-12-05). Criticality: medium.

## Problema

- A situação dos requests vive numa tabela markdown (`maintainers/requests/README.md`, "Ready: the plan") e numa lista
  de rodadas em prosa. Scripts e skills a leem e a editam como texto: `tests/caw-work.sh start` e `close --discard`
  trocam a célula Status (`readme_status`); `/caw-request`, `/caw-merge` e o quadro de fechamento deduzem ordem,
  dependências e "o que está rodando" lendo `.md`; os hooks `session-title.py` e `session-rename.py` acham o request
  pela pasta.
- O texto mantido à mão já divergiu: o README diz "Nothing runs now" com `git-flow` e `ask-question-format` em
  `doing/`, e `maintainers/plans/README.md` aponta para caminhos que já mudaram.
- As dependências ("depois de X", "nunca junto com Y") são frases soltas, que nenhum script confere.
- As pastas (`requests/`, `doing/`, `qa/`, `done/`) foram desenhadas para `developer → main`. Com o git flow
  `developer → qa → main` (plano `git-flow`, em execução), `qa/` passa a ter dois sentidos: "em `developer`, sem
  release" (hoje) e "publicado na branch `qa`".
- Não há campo para o foco (o produto, a manutenção, um projeto, uma POC, uma ferramenta), a criticidade, a
  prioridade ou o tipo de um request.

## Pontos fixos

Não se discutem; o desenho abaixo tem de ser coerente com eles.

- Um `index.json` por pasta de coleção, nunca um JSON do projeto inteiro.
- Um script único, no produto (`workspace/scripts/`), que atende o produto e a manutenção; a manutenção só por camada
  ou wrapper, sem lógica copiada.
- O `index.json` é a única fonte da verdade, e só o script o escreve; nenhum `.md` guarda índice de arquivos, caminho
  ou status.
- Nenhuma instrução manda listar as pastas ou ler um `index.json` inteiro: pergunta-se ao script.
- Produto primeiro; as skills e regras `caw-` são camadas (`@` + Mapping) sobre as do produto.
- Nenhuma regra rígida de `.claude/rules/security.md` é enfraquecida.
- Arquivos em inglês, planos em português, repositório público.
- Premissas: uma implementação por responsabilidade; uma fonte de verdade por informação; o git como persistência,
  histórico e integração; JSON como estado estruturado; Markdown como conteúdo funcional; scripts para as operações
  determinísticas; o modelo consome e pede operações, nunca persiste estado nem resolve conflito; nenhuma
  infraestrutura nova (trava em arquivo, fila, banco, serviço residente); nenhuma expansão de escopo.
- Sem burocracia: cada campo e cada regra reduzem erro ou leitura; durante a execução de um request a sessão é
  independente (trabalha no seu clone e não precisa da raiz até o merge).

## Desenho

### O padrão

- Toda pasta de coleção (requests, planos, arquivo) tem um `index.json` na raiz dela: o que existe, onde está
  (`path`), em que status e com que atributos.
- Só o script escreve um `index.json`, e move o arquivo para a pasta do status na mesma operação; ninguém faz
  `git mv` à mão. O modelo pergunta ao script (`next`, `show`, `find`) e lê só o arquivo que ele devolveu.
- Este plano aplica o padrão a `maintainers/requests/`, `maintainers/plans/` e `maintainers/archive/` e, no produto,
  a `custom/requests/`, `custom/plans/` e ao arquivo deles. O resto do projeto fica para o plano `index-everywhere`.

### Identidade

- Um item é identificado por `kind` e `name`: `plan:git-flow` e `request:git-flow` coexistem; um plano não é
  renomeado porque gerou um request de mesmo nome.
- `name` é o nome do arquivo sem `.md`, único dentro do seu `kind` contando as coleções ativas e o arquivo. Os
  comandos aceitam o nome com ou sem `.md`, e com ou sem o tipo quando não há ambiguidade (`show git-flow` com plano e
  request de mesmo nome pede o tipo).
- O script resolve as referências entre itens (`plan`, `request`, `after`, `notWith`, `by`) nas coleções ativas e,
  para uma referência conhecida, no arquivo; o `check` confere que toda referência resolve.

### Status e pastas

Requests: o `status` segue a posição do código no git flow; a pasta tem o mesmo nome.

| `status` e pasta | Onde está o código |
| --- | --- |
| `to-do` | em nenhum lugar ainda (`ready: true`, ou `false` para uma ideia com decisões abertas) |
| `doing` | na branch de trabalho, etapas rodando |
| `dev` | em `developer` |
| `qa` | promovido para `qa` (uma `rc` com tag) |
| `main` | promovido para `main` (versão final com tag) |

- `dev`, `qa` e `main` dizem a posição do código, nunca a publicação efetiva: merge, tag e deploy são coisas
  distintas. O git flow não guarda registro de deploy (a publicação deste repositório é a tag; uma aplicação publica
  pelo mecanismo do projeto), então `main` quer dizer "na tag de `main`".
- Descartados (cancelados, absorvidos, substituídos) não são status das coleções ativas: vão para o arquivo
  (`dropped`).
- Planos: `planning` (em escrita ou esperando as respostas do dono e o `/caw-new-request`) e `promoted` (virou
  request; a entrada guarda o nome do request). Depois de `promoted`, a verdade operacional é o request.

### Onde cada mudança acontece: branch de trabalho ou commit de transição

A regra é uma só:

- **Conteúdo novo ou alterado** (escrever ou editar um plano ou request, código, o bloco "Execution", o estado das
  etapas) vai numa branch de trabalho e entra pelo merge, como qualquer tarefa (request `plans-and-requests-branch`).
- **Mover um arquivo que já existe, sem tocar no conteúdo dele** (e os ajustes de planejamento que só mudam campos do
  índice) é um **commit de transição**: o script o faz na hora, direto na **branch de origem** do movimento, com push
  fast-forward, e só depois a operação segue (abrir a branch, promover).

| Transição | Operação | Onde |
| --- | --- | --- |
| Criação de request ou plano | `/new-request`, `/draft-prompt` | branch de trabalho; entra pelo merge |
| Plano `planning → promoted` | `/new-request` | na mesma branch do request novo |
| `to-do → doing` | `start` (`/request`) | commit de transição em `developer`; a branch de trabalho abre depois, a partir dele |
| `doing → to-do` | `close --discard` | commit de transição em `developer` |
| `doing → dev` (ou `to-do → dev`, o request que nunca passou por `doing/`) | `/merge` | na branch de trabalho, junto com o código e o bloco "Execution" |
| `dev → qa` | `/promote qa` | commit de transição em `developer`, com push, imediatamente antes da promoção, que leva esse commit para `qa` |
| `qa → main` | `/promote main` | commit de transição em `qa`, com push, imediatamente antes da promoção |
| Etapa `pending → doing → done`, subida de esforço | `/request` | na branch de trabalho |
| Qualquer status → `dropped` | `drop` | commit de transição em `developer` |
| `main` ou `promoted` antigos → arquivo | `/archive` | commit de transição em `developer` |
| `priority`, `round`, `ready`, `after`, `notWith`, `criticality`, `keywords`, `summary` | `set` | commit de transição em `developer` |

- `/bugfix` não é promoção e não move nada.
- Forma conferida pelo script antes do push, como o `start` de hoje: no commit, só renomeações puras (conteúdo 100%
  igual) dos itens da operação e, nos `index.json`, só as entradas desses itens e só os campos que a operação grava,
  comparados campo a campo (nunca "o arquivo inteiro pode mudar"); nada além disso.
- Pré-condições, como hoje: a branch de origem sem nada pendente e igual ao remoto depois de um fetch; o arquivo do
  item já no remoto; a elegibilidade revalidada no estado buscado (para o `start`: `ready`, as `required` satisfeitas,
  nenhum `notWith` em `doing` nos dois sentidos, o item ainda em `to-do`); push fast-forward. O remoto andou: busca,
  confere e refaz uma vez; senão recusa com o motivo e nada é enviado.
- Efeito: duas sessões nunca iniciam o mesmo request (o push da segunda falha, o fetch mostra `doing`, ela recusa),
  sem trava nova; o `next` de qualquer sessão vê o início na hora; a sessão no clone não escreve mais na raiz até o
  merge.
- Mensagens: `chore(requests): start <name>`, `chore(requests): put back <name>`, `chore(requests): drop <name>`,
  `chore(requests): promote <n> requests to qa`, `chore(requests): promote <n> requests to main`,
  `chore(archive): archive <n> requests and <m> plans`, `chore(plans): set <field> of <name>`.
- O commit em `qa` antes do `/promote main` é um movimento novo de uma permanente: entra na tabela do git flow
  (`workspace/scripts/git-flow.json`) como operação que `qa` aceita, feita só pelo script, e tem de descer para
  `developer`, porque o git flow mantém `main ⊂ qa ⊂ developer` (A-14 do plano `git-flow`) e o próximo fast-forward
  do `/promote qa` falharia. O fechamento do ciclo (BR-29 do `git-flow`), que já mexe em `developer` e `qa`, é o
  ponto natural da descida.
- No produto, o índice vive em `custom/` (um repositório de uma branch só, sem git flow, BR-1 do `git-flow`), e os
  projetos promovidos são outros repositórios: os commits de transição são feitos em `custom/` imediatamente antes da
  operação no projeto, sem sobrescrever no checkout de `custom/` o que outra sessão tenha mudado.

### A regra de segurança

- A exceção de `.claude/rules/security.md` e de `.claude/rules/git.md` "Remote" (hoje: o commit de start e o seu
  inverso) passa a ser a lista fechada de commits de transição acima, com a mesma conferência de forma.
- A propriedade que a regra protege continua: nenhum conteúdo novo chega a uma base sem o merge e a revisão. Um commit
  de transição só renomeia arquivos sem mudar o conteúdo e muda campos do índice que o script confere um a um; uma
  operação fora da lista, um arquivo a mais ou um campo a mais é recusado.
- Como é uma regra rígida, a mudança vai por este plano (`product.md`), com a decisão do dono (D-13).

### Composição das promoções e requests de vários projetos

- Um request pode envolver mais de um projeto, biblioteca, SDK, POC ou ferramenta. `focus` é o escopo (o grupo da
  ordem de execução); `projects` são as unidades de implementação e publicação. Na manutenção, o único projeto é este
  repositório, e `projects` não aparece.
- A composição de uma promoção vem do git, sem lista paralela: um request entra numa promoção de um projeto quando o
  commit que o merge dele registrou é ancestral do commit promovido. O `/promote` grava no item só a referência (a tag
  de cada projeto), que preserva a história quando uma `rc` vira final ou o ciclo fecha.
- O status geral só avança quando todos os projetos que a transição exige chegaram lá; `show` diz quais faltam. Nada
  de uma segunda estrutura de releases: versões, tags e o fechamento do ciclo continuam no git flow.
- As linhas `Published in qa vX.Y.Z-rc.N` (BR-39 do `git-flow`), `Released in ...` e `Merge into developer pending.`
  saem dos `.md`: a tag fica no índice; o estado de cada critério de aceite continua no `.md`, que é conteúdo.

### Integração do índice entre branches

- Toda mudança do índice fora dos commits de transição está numa branch de trabalho; a integração é do merge, com o
  git e a trava por repositório que o git flow já tem (etapa 3: trava e log por repositório, a costura do
  `merge-queue`). Nenhuma trava, fila ou coordenação nova.
- O merge de um `index.json` é determinístico e estruturado, em três vias (a base comum, o destino e a origem), com
  as entradas como registros casados por `kind` e `name`, nunca como linhas de texto: inclusões, exclusões, mudanças
  de pasta e de coleção (o arquivamento) de cada lado; só as diferenças integradas; mudanças independentes
  preservadas; incompatíveis recusadas. Os campos de uma mesma operação (`status`, `path`, `since`, `history`) andam
  juntos.
- Roda sempre que os dois lados mudaram um índice, mesmo sem conflito de texto. O estado resultante é validado (o
  `check`) antes de o merge ser confirmado; um conflito sem solução determinística recusa a operação e mostra os
  registros e campos envolvidos.
- O modelo nunca resolve conflito, reconstrói o JSON ou escolhe o que preservar.
- O mecanismo (um merge driver registrado pelo `open` dos dois lados, um passo do `/merge`, outro) é escolha do
  `/caw-new-request`, conferida no código do git flow.

### Campos

Comuns a todo item:

| Campo | O que é | Quem grava |
| --- | --- | --- |
| `kind` | `request` ou `plan` | o script, na criação |
| `name` | o nome do arquivo sem `.md`, único no `kind` | o script, na criação |
| `path` | o caminho a partir da raiz | o script, a cada movimento |
| `status` | o status do tipo | o script |
| `summary` | uma linha, para o humano e para a busca, no idioma do arquivo | quem cria |
| `keywords` | até 10 palavras ou trechos curtos de como alguém procuraria esse arquivo, com sinônimos, no idioma do arquivo (plano em português, request em inglês) | quem cria ou muda o conteúdo |
| `created` | a data da criação | o script |
| `since` | a data do status atual | o script |
| `history` | `[{date, event, from, to, step?}]`: cada mudança de status e cada subida de esforço de uma etapa | o script, no mesmo commit da mudança |
| `focus` | na manutenção `caw` (só a manutenção), `prod` (só o produto) ou `all` (os dois); no produto o projeto, a POC ou a ferramenta, pelo nome | quem cria; herdado pela cadeia (plano, request, etapas, `/merge`, os changelogs) |
| `criticality` | `high`, `medium` ou `low`: o impacto de não fazer | quem cria |
| `priority` | `high`, `medium` ou `low`: a ordem dentro do grupo; o `/new-request` propõe a da `criticality` | quem cria; muda por `set` |

Dos requests: `ready`, `type` (os tipos do Conventional Commits do repositório mais `security`, que propõe o prefixo
`fix/`), `round`, `after`, `notWith`, `branch` (em `doing`; está no remoto), `plan`, `projects` (no produto) e
`steps`. Dos planos: `request` (em `promoted`). Do arquivo: os campos que o item tinha, mais `archived` e, em
`dropped`, `reason`, `by` e `from`.

Fora do índice: o caminho do clone (`tmp/work/...`), que é estado local; o `list` e o `--status` o cruzam na hora com
o `status` de `caw-work.sh` (no produto, `aiwp-cmds.sh`). O hash do commit de cada movimento e a data do push, que o
git já guarda (`history <name> --git`). Modelo e esforço no topo do request, que derivam das etapas.

Exemplo (manutenção):

```json
{
  "version": 1,
  "items": [
    {
      "kind": "request",
      "name": "git-flow",
      "path": "maintainers/requests/doing/git-flow.md",
      "status": "doing",
      "summary": "git flow developer → qa → main, here and in the product",
      "keywords": ["branches", "promote", "bugfix", "release candidate", "facade", "guard"],
      "created": "2026-12-04",
      "since": "2026-12-04",
      "history": [{"date": "2026-12-04", "event": "status", "from": "to-do", "to": "doing"}],
      "ready": true,
      "focus": "all",
      "type": "feat",
      "criticality": "high",
      "priority": "high",
      "round": 1,
      "after": [{"name": "merge-queue", "order": "suggested"}],
      "notWith": [],
      "branch": "feat/git-flow",
      "plan": "git-flow",
      "steps": [
        {"id": "step1", "profile": ["architect"], "model": "claude-opus-5-5", "effort": "high", "status": "done"},
        {"id": "step2", "profile": ["developer", "qa"], "model": "claude-opus-5-5", "effort": "high", "status": "pending"}
      ]
    }
  ]
}
```

No produto, um request de vários projetos:

```json
{"kind": "request", "name": "invoice-export", "focus": "billing", "status": "dev",
 "projects": [{"name": "billing-api", "tag": null}, {"name": "billing-sdk", "tag": null}]}
```

- O arquivo é indentado, um campo por linha, com as entradas ordenadas por `kind` e `name`: legível no diff da
  revisão, e a ordem nunca é dado (a prioridade é calculada).
- O esquema (`workspace/schemas/index.schema.json`, ou onde o `/caw-new-request` decidir) cobre requests, planos e
  arquivo, sem antecipar outras coleções, e é lido pelo próprio script, que valida o subconjunto que usa (tipos,
  enums, obrigatórios) só com a biblioteca padrão: uma fonte, sem dependência nova.

### Dependências e o `next`

- `after` é uma lista de `{name, order}`: `required` (o request usa o que o outro cria: o esqueleto antes do backend;
  `-part-1` antes de `-part-2`) ou `suggested` (uma sequência que ajuda, sem dependência real). Sem `order`,
  `suggested`; o `/new-request` pergunta o tipo e escreve no request o motivo de uma `required` ("Depends on").
- Uma `required` está satisfeita com o outro em `dev` ou além, e continua satisfeita depois que ele for arquivado; um
  request descartado nunca a satisfaz. Um request absorvido ou substituído reconcilia as referências que apontavam para
  ele, explicitamente, no mesmo `drop` (`--by`).
- `notWith` (não rodar ao mesmo tempo) vale nos dois sentidos, seja qual for o lado que o declarou: é colisão de
  arquivos, sempre obrigatória.
- Um marco que não é request ("depois da primeira release", "a primeira instalação") vai para `round` ou fica em prosa
  no request; `after` só aponta para requests.
- `next` só recomenda; o `start` revalida (commit de transição). `/request <name>` recusa uma `required` pendente e diz
  qual falta; uma `suggested` fora da ordem roda com um aviso de uma linha.
- A ordem é sempre **dentro de um grupo**, nunca geral: na manutenção, os grupos `caw` e `prod` (um `all` muda o
  produto e entra em `prod`); no produto, cada projeto, POC ou ferramenta é um grupo, com a sua ordem. Dentro do
  grupo, entre os elegíveis (`to-do`, `ready`, as `required` satisfeitas, nenhum `notWith` em `doing`): `round`
  crescente, depois `priority`, depois as `suggested` (nunca antes de uma predecessora ainda em `to-do`), depois
  `created`, depois `name`. `round` é planejamento de release, não uma restrição de execução.
- `next` sem grupo mostra o próximo de cada grupo; `next <grupo>`, só daquele.

### Etapas, modelo e esforço

- As etapas são fatias de um mesmo merge; uma parte (`<name>-part-N`, D-5) é um request que entra em `developer`
  sozinho, com o resto funcionando. As partes são `required` entre si, gravadas pelo script.
- No índice, cada etapa tem `id`, `profile` (lista, na ordem em que atuam), `model`, `effort` e `status` (`pending`,
  `doing`, `done`). Uma etapa só vira `done` depois que a implementação e as validações dela terminaram. O `/request`
  retoma pela primeira etapa não `done`; nenhum outro mecanismo de execução de etapas.
- No `.md`, a seção 11 do template ("Steps and effort") deixa de ser tabela: um subtítulo por etapa,
  `### step1: <o que entrega>`, com o porquê e as BR e AC que ela cobre; modelo, esforço e estado só no índice. O
  `check` confere que os ids do `.md` e do índice são os mesmos, só nos requests ainda não entregues.
- Padrão de toda etapa: `claude-opus-5-5`, `medium`. O `/new-request` propõe outro, etapa a etapa, com uma linha de
  justificativa, e grava só depois que o dono confirma (uma pergunta no formato de decisão, com todas as propostas):

  | Proposta | Quando | Limite |
  | --- | --- | --- |
  | `opus` `high` | hooks, instalador, segurança, migração, ação destrutiva, um bug em código que existe (`models.md`) | o piso de `high` nesses casos não baixa |
  | `sonnet` `medium` | código mecânico ou que segue um padrão existente; documentação | nunca em hook, instalador ou segurança |
  | `haiku` `low` | só leitura e escrita de texto: levantar onde algo é usado, resumir, ajustar um documento | **nunca código**: nem script, nem teste, nem configuração |

- Fable nunca: só o dono o liga, pela `/model`.
- `workspace/rules/models.md` é adaptado: a sessão principal fica no modelo dela; uma etapa com outro modelo roda num
  subagente do perfil da etapa com aquele modelo e esforço (a exceção ao "um agente, sem subagente", só para essa
  etapa); a escada de esforço continua por item e, quando sobe, o script grava o novo esforço da etapa e o `history`
  guarda a subida.
- O modelo acerta o que é objetivo (caminhos tocados, código ou texto, padrão existente ou desenho novo, tamanho); a
  dificuldade escondida fica com a escada. Medir depois, pelo `history`, quanto o `/new-request` acerta é próximo
  passo, não deste plano.

### Arquivo: `maintainers/archive/`

```text
maintainers/archive/
  README.md       só isto: as subpastas e o index.json são lidos apenas quando o dono pede
  index.json      requests, planos e descartados
  requests/       requests em main há mais de N dias
  plans/          planos promoted há mais de N dias
  dropped/        requests e planos descartados, na hora
```

- `drop <name> --reason "..." [--by <name>]` leva na hora o arquivo e a entrada para o arquivo (commit de transição).
- `/caw-archive [--plans|--requests] [--days N]` (no produto, `/archive`), só sob demanda, nunca sozinho na release:
  requests em `main` com `since` de mais de N dias (padrão 7) cuja tag de `main` existe em todos os seus projetos;
  planos `promoted` com `since` de mais de N dias, seja qual for o estado do request (depois da promoção, a verdade é
  o request). Mostra a lista antes, move tudo num commit de transição; nada a arquivar: diz isso e não faz commit.
- As consultas operacionais (`list`, `next`, `find`) excluem o arquivo por padrão; o script o consulta com `--archive`
  ou para resolver uma referência conhecida. Por isso a regra "leia o plano do request" (`/caw-request`,
  `process.md` passo 2, `maintainers/plans/README.md`) passa a pedir o caminho do plano ao script, que o acha também
  no arquivo.

### Markdown e validações

- Saem dos `.md` os índices, as tabelas operacionais e os estados duplicados: as tabelas de
  `maintainers/requests/README.md` e `maintainers/plans/README.md` (ficam só o comportamento: ciclo de vida, quem move
  o quê), a lista de rodadas em prosa e, no cabeçalho dos itens, `**State:**`, `**Project:**`, `Status:` e
  `Criticality:` (a linha de status dos planos, `CLAUDE.md` "Language" e `/draft-prompt`), `Published in qa`,
  `Released in` e `Merge into developer pending.`. `show <name>` imprime os campos do índice em cima do arquivo.
- O Markdown continua com o conteúdo: objetivo, regras, critérios, decisões, o bloco "Execution", a documentação.
  Exemplos de caminhos, referências históricas e explicações de status continuam permitidos.
- Nenhum analisador semântico procura menções a caminho, status ou nome nos `.md`. O `check` (`index check`, no
  `tests/check.sh`, em toda escrita do script e na fase 1 do gate) confere só invariantes objetivos:
  - toda entrada tem arquivo, e todo arquivo da coleção tem entrada;
  - a pasta bate com o `status`;
  - `kind` + `name` únicos, contando o arquivo;
  - toda referência resolve;
  - os campos são válidos pelo esquema;
  - a última mudança de status é uma transição permitida;
  - as `required` não têm ciclo;
  - os ids das etapas do `.md` e do índice batem (requests não entregues).
- A regra de consultar o script não impede a investigação técnica do próprio mecanismo: quem mexe no script, no
  esquema ou num `index.json` quebrado lê os arquivos.

### Retomada e integridade

- Cada operação do script é idempotente e confere o estado antes de agir: uma interrupção entre a mudança do índice,
  a movimentação do arquivo, o commit, o push, a abertura do clone, a integração ou o arquivamento é retomada rodando
  a mesma operação, que completa o que falta ou desfaz o que ficou pela metade, sem duplicar registro, sobrescrever
  mudança de outra sessão ou perder trabalho.
- Usa os mecanismos que existem: a reversão e o refazer-uma-vez do `start` de hoje, o `--resume` e o `--discard` do
  `open` e do `close`, a retomada do git flow (BR-28). Nenhum estado artificial, fila ou serviço residente.

### Produto primeiro, manutenção por camada

- A lógica existe uma vez, no produto: `workspace/scripts/index.py` (o nome é do `/caw-new-request`), chamado por
  `aiwp-cmds.sh index ...`, recebendo a raiz dos dados (`custom/` no produto, `maintainers/` aqui) e as bases. Os
  testes de cenário ficam em `workspace/scripts/tests/`. Comandos: `list`, `show`, `find`, `next`, `add`, `set`,
  `move`, `drop`, `archive`, `history`, `check`, o merge estruturado e a migração.
- `find` procura em `name`, `summary` e `keywords` e devolve uma linha por item (`kind:name  status  path  summary`);
  sem resultado, cai num `grep` do conteúdo dos arquivos indexados e diz isso.
- Na manutenção, nenhuma lógica própria: `bash tests/caw-work.sh index ...` repassa ao script do produto com a raiz
  `maintainers/` (já permitido, sem mudar o `settings.json`); o `start` e o `close --discard` chamam o mesmo script no
  lugar de `readme_status`. No produto, `index` entra nas permissões geradas pelo `setup-claude.sh`.
- O comportamento é descrito nas regras e skills do produto (`workspace/rules/git.md` "Requests", uma regra de leitura
  `workspace/rules/index.md`, `/request --status`, `/archive`, `/new-request`, `/merge`, `/promote`); aqui só as
  camadas: `/caw-request` e `/caw-new-request` ganham linhas de Mapping, `/caw-archive` nasce como camada, e
  `.claude/rules/process.md` passa a apontar para a regra do produto.
- `/request --status` (aqui `/caw-request --status`) é só leitura: roda `list` e mostra uma tabela (grupo, nome,
  status, foco, criticidade, prioridade, tipo, dependências, clone e branch em `doing`) e o `next` de cada grupo; por
  padrão só `to-do` e `doing`, com a contagem do resto. Não abre clone, não move, não faz push e nunca oferece um
  request em `doing` para rodar.
- O `/new-request` passa a chamar o script (`add`, `set`) para gravar os campos; a regra que hoje o limita ao request
  e ao plano (`workspace/rules/request-writing.md`) abre essa exceção.

### Migração

- Não há instalação do produto ainda: no produto é tudo instalação. Nenhum índice vazio é instalado (D-5), e nenhuma
  migração de `custom/` é escrita. O `workspace-import.py` passa a criar os requests importados pelo script.
- Na manutenção, uma vez, por um comando do script (determinístico, idempotente, num commit só): as pastas renomeadas
  (`requests/*.md` → `to-do/`, `qa/` → `dev/` ou `qa/` pela ancestralidade das tags que o git flow já tiver criado,
  `done/` → `main/`, os absorvidos e substituídos → `archive/dropped/` com o `by` certo de cada um: `git-flow` ou
  `release-main-sha-check`), os planos em `planning/` ou `promoted/`, o JSON gerado da tabela, das rodadas e dos
  cabeçalhos, as linhas de status removidas dos `.md`, as tabelas removidas dos READMEs. Depois, um `/caw-archive`.
- O que não pode ser determinado com segurança é mostrado ao dono antes do commit, nunca inventado: a classificação de
  cada dependência (`required` ou `suggested`; uma já furada, como as de `git-flow`, sugerida como `suggested`), os
  `created` sem data no git, os planos sem request (`distribution`, `terms-list`), os requests sem sha registrado.
- Nada fora de `maintainers/` muda na migração; os repositórios de `projects/` nunca.

### Onde entra no git flow

O request `git-flow` segue como está (D-14). O deste plano é escrito sobre o código do git flow já em `developer`.

| Etapa do `git-flow` | Estado (2026-12-05) | O que este plano faz ali |
| --- | --- | --- |
| 2a, 2b: `git-flow.json`, travas, facade, guard | feita | a tabela ganha o commit de transição em `qa` antes do `/promote main`; os status `dev`, `qa`, `main` seguem as permanentes dela |
| 3: `/merge` sem parâmetro, trava e log por repositório | feita | o merge estruturado do índice e o `check` na fase 1; `doing → dev` na branch |
| 4a: leitura de projetos, versões, grafo | feita | nada |
| 4b, 4c: `/promote qa`, `/promote main` | pendente | os commits de transição antes de cada promoção; a tag no índice no lugar da linha `Published in qa` (BR-39) e do `qa/ → done/` |
| 5: `/bugfix` | pendente | nada: não move |
| 6, 8: adoção, regras, docs, camadas `caw-` | pendente | `maintainers/requests/README.md`, `caw-work.sh`, `session-title.py` e `session-rename.py` perguntam ao script |

## O que foi avaliado e ficou de fora

- **O hash do commit de cada movimento, gravado no índice:** impossível no próprio commit (o hash depende do conteúdo)
  e, depois, um commit extra a cada movimento; o git já guarda (`history <name> --git`).
- **A data do último push:** está no git; uma cópia só pode ficar atrasada.
- **Um índice binário:** o script lê centenas de itens em milissegundos; um binário não se lê no diff nem na revisão.
  Se um dia for preciso, um cache em `tmp/`, nunca versionado.
- **O modelo lendo `index.json` direto:** o arquivo cresce; o script devolve só o pedido.
- **Trava em arquivo, fila ou serviço para os índices:** o push fast-forward e o merge estruturado bastam.
- **Um registro de publicação efetiva:** o git flow não tem, e criá-lo seria escopo novo; `main` é a tag.
- **Migração de instalações:** não há instalações.

## Próximos passos (fora deste plano)

- `index-everywhere`: o padrão no resto da manutenção e do produto (o índice da sessão, as listas de skills, scripts,
  ferramentas e documentos), depois que este estiver em `main`.
- `scripts-no-copy`: a unificação de `tests/caw-work.sh` e `workspace/scripts/aiwp-cmds.sh`.

## Instruções para o `/caw-new-request`

O plano diz o quê; o request diz como. Ao escrevê-lo:

- Escreva depois que o `git-flow` estiver em `developer`, sobre o código dele: os comandos, os commits e as tabelas
  que o git flow criou de fato (a tabela de `git-flow.json`, o commit de versão do `/promote`, o fechamento do ciclo,
  a trava por repositório).
- Escolha e justifique: o mecanismo do merge estruturado; o nome do script e do subcomando; onde mora o esquema; o
  formato exato do `history`; como o commit em `qa` desce para `developer`; como o produto faz os commits de transição
  em `custom/` sem pisar no checkout compartilhado.
- Divida em partes (`-part-N`) o que entra em `developer` sozinho (por exemplo: o script e o esquema; a manutenção; o
  produto), com as `required` entre elas.
- Esforço `high` em toda etapa que toca a regra de segurança, os commits de transição, o merge e os hooks.

## Opções

- **A. Fazer tudo, depois do `git-flow`** (aprovada): pastas, JSON, script, `--status`, aqui e no produto. Custo:
  toca `caw-work.sh`, `aiwp-cmds.sh`, `aiwp-gate.sh`, `git-flow.json`, as skills de request, merge e promote,
  `git.md`, `security.md`, `models.md`, o template de request, `check.sh`, `session-title.py`, `session-rename.py` e
  `workspace-import.py`.
- **B. Só o JSON e o `--status`, pastas como hoje.** Menor, mas o sentido duplo de `qa/` fica.
- **C. Só na manutenção, produto depois.** Quebra a camada: `/caw-request` e `/caw-merge` são camadas sobre `/request`
  e `/merge`.

## Recomendação

A, depois que o `git-flow` estiver em `developer`: os status `dev` e `qa` só têm sentido com a branch `qa` e o
`/promote`, e os dois mexem nas mesmas skills e scripts.

## Decisões do dono

- **D-1.** `status` `to-do`, `doing`, `dev`, `qa`, `main`, pela posição do código no git flow; os descartados no
  arquivo (`dropped`).
- **D-2.** O `status` no JSON e a pasta com o mesmo nome; o JSON manda, o script move, o `check` confere.
- **D-2b.** O JSON traz o `path` de cada item e nenhuma instrução manda ler as pastas; o `check` não varre a prosa das
  instruções (D-20).
- **D-2c.** Planos só `planning` e `promoted`, em pastas com esses nomes; sem regras a mais.
- **D-2d.** `maintainers/archive/` com `requests/`, `plans/`, `dropped/`, um `index.json` e um README que manda não
  ler nada dali sem pedido; `/caw-archive [--plans|--requests]` (no produto, `/archive`), só sob demanda: o que está
  em `main` ou `promoted` há mais de 7 dias, planos pela idade, seja qual for o estado do request. Reconfirmada em
  2026-12-05.
- **D-2e.** O padrão `index.json` por pasta de coleção; os `.md` sem índice, tabela operacional ou estado duplicado;
  aqui para requests, planos e arquivo, o resto no plano `index-everywhere`.
- **D-3.** `type` dos Conventional Commits mais `security`; `priority` `high`, `medium`, `low`, uma classificação
  ao lado da `criticality`; a ordem não é guardada, o `next` a calcula (D-16).
- **D-4.** `focus` na manutenção `all`, `caw` ou `prod`, dito uma vez no plano e herdado pela cadeia (o changelog de
  `workspace/` só em `prod` e `all`); no produto, o projeto, a POC ou a ferramenta. O `check` avisa quando o diff
  contradiz o `focus`.
- **D-5.** O script nasce no produto e serve os dois; um `index.json` nasce com o primeiro item da coleção; o
  `/new-request` divide um request grande em partes, cada uma com `after` `required` na anterior.
- **D-6.** `round` no índice, perguntado pelo `/new-request`; o cabeçalho do request não o repete.
- **D-6b.** Um `index.json` por coleção, no mesmo esquema.
- **D-7.** Os requests de `qa/` de hoje vão para `dev/` (ou `qa/`, pela ancestralidade das tags que o git flow já
  tiver criado); daí em diante a composição de cada promoção vem do git (D-18).
- **D-8.** A unificação dos scripts fica no plano `scripts-no-copy`; a linha provisória de `.claude/rules/scripts.md`
  faz o código novo nascer no produto com um wrapper aqui.
- **D-9.** Um esquema para requests, planos e arquivo, sem antecipar outras coleções; `keywords`, `created`, `since`,
  `history`, `priority`, `round`, `focus`, `type`, `criticality`, `after` e `notWith` ficam.
- **D-10.** Dependência com `order` `required` ou `suggested`; sem `order`, `suggested`; na migração cada uma é
  classificada com o dono.
- **D-11.** Etapas no índice (`model`, `effort`, `profile`, `status`); no `.md`, o número da etapa antes do título:
  um subtítulo `### stepN: <o que entrega>` por etapa na seção 11, sem tabela.
- **D-12.** O `/new-request` calcula modelo e esforço de cada etapa; padrão `opus` `medium`; propõe subir, ou baixar
  para `sonnet` ou `haiku`, com justificativa e confirmação do dono; `haiku` nunca para código; `models.md` adaptado
  para valer por etapa, com os pisos, a escada e o Fable só pelo dono.
- **D-13.** (2026-12-05) Commits de transição: mover um arquivo existente sem mudar o conteúdo, ou mudar só campos de
  planejamento do índice, é um commit feito pelo script direto na branch de origem, com push, imediatamente antes da
  operação; conteúdo vai em branch. `dev → qa` em `developer` antes do `/promote qa`; `qa → main` em `qa` antes do
  `/promote main`; `/bugfix` não move nada. A exceção da regra rígida passa a ser essa lista fechada, com a mesma
  conferência de forma.
- **D-14.** (2026-12-05) O request `git-flow` segue como está; este plano evolui agora, e o seu request é escrito e
  roda só depois que o `git-flow` estiver em `developer`.
- **D-15.** (2026-12-05) `keywords` (e `summary`) no idioma do arquivo: planos em português, requests em inglês.
- **D-16.** (2026-12-05) O `next` ordena sempre dentro do grupo: na manutenção `caw` e `prod`; no produto cada
  projeto, POC ou ferramenta. Dentro do grupo: `round`, `priority`, as `suggested`, `created`.
- **D-17.** (2026-12-05) Toda mudança do índice fora dos commits de transição numa branch; integração pelo merge, em
  três vias, estruturada e determinística; o modelo nunca resolve conflito; sem trava ou fila nova.
- **D-18.** (2026-12-05) Composição das promoções pela ancestralidade no git; o índice guarda só a tag.
- **D-19.** (2026-12-05) Um request pode ter vários projetos: `focus` é o escopo, `projects` as unidades; o status
  avança quando todos chegaram.
- **D-20.** (2026-12-05) Sem analisador semântico nos `.md`: o `check` confere só os invariantes objetivos.
- **D-21.** (2026-12-05) `work` sai do índice (estado local); identidade por `kind` + `name`.
- **D-22.** (2026-12-05) Não há instalações: nenhuma migração no produto; só a migração única da manutenção.

## Decisões assumidas (o dono pode reverter)

- `main` quer dizer "na tag de `main`"; o arquivamento de um request olha a tag em todos os seus projetos, porque o
  git flow não registra deploy.
- Um `all` da manutenção entra no grupo `prod` do `next`.
- `name` sem `.md`; os comandos aceitam as duas formas.
- A tag por projeto no índice é a única referência de versão guardada.
- O JSON indentado, um campo por linha, entradas ordenadas por `kind` e `name`.
- O esquema é lido pelo próprio script, só com a biblioteca padrão.
- `bash tests/caw-work.sh index ...` como o wrapper da manutenção, sem nova regra `allow`.
- `type: security` propõe o prefixo `fix/`.
- `--status` mostra por padrão `to-do` e `doing`, com a contagem do resto.
- Um marco que não é request vai para `round` ou fica em prosa.
- `priority` proposta a partir da `criticality`, mudada por `set`.
- Depende de: `git-flow` (obrigatório, D-14), `plans-and-requests-branch` e `merge-queue` (mexem em `/merge`).
