# Um `index.json` por pasta de coleção: requests, planos e arquivo

Status: request: maintainers/requests/index-json-part-1.md a index-json-part-5.md (2026-12-06). Criticality: medium.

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
- Nenhuma regra rígida de `.claude/rules/security.md` é enfraquecida, exceto a ampliação da exceção aprovada pelo dono
  em D-13.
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
  distintas. O índice acompanha o git, não o deploy: `qa` e `main` querem dizer "na tag de `qa`" e "na tag de `main`"
  (D-24).
- Descartados (cancelados, absorvidos, substituídos) não são status das coleções ativas: vão para o arquivo
  (`dropped`).
- Planos: `planning` (em escrita ou esperando as respostas do dono e o `/caw-new-request`) e `promoted` (virou
  request; a entrada guarda o nome do request). Depois de `promoted`, a verdade operacional é o request.

### Onde cada mudança acontece: branch de trabalho ou commit de transição

A regra é uma só:

- **Conteúdo novo ou alterado** (escrever ou editar um plano ou request, código, o bloco "Execution", o estado das
  etapas) vai numa branch de trabalho e entra pelo merge, como qualquer tarefa (request `plans-and-requests-branch`).
- **Mover um arquivo que já existe, sem tocar no conteúdo dele, e atualizar o status dele** é um **commit de
  transição**: o script o faz na hora, direto na **branch de origem** do movimento, com push fast-forward, e só depois
  a operação segue (abrir a branch, promover). Só isso: todo o resto (outro campo, um texto, uma referência) vai numa
  branch de trabalho.

| Transição | Operação | Onde |
| --- | --- | --- |
| Criação de request ou plano | `/new-request`, `/draft-prompt` | branch de trabalho; entra pelo merge |
| Plano `planning → promoted` | `/new-request` | na mesma branch do request novo |
| `to-do → doing` | `start` (`/request`) | commit de transição em `developer`; a branch de trabalho abre depois, a partir dele |
| `doing → to-do` | `close --discard` | commit de transição em `developer` |
| `doing → dev` (ou `to-do → dev`, o request que nunca passou por `doing/`) | `/merge` | na branch de trabalho, junto com o código e o bloco "Execution" |
| `dev → qa` | `/promote qa` | em `developer`, com push, imediatamente antes da promoção, que leva o commit para `qa` |
| `qa → main` | `/promote main` | em `qa`, com push, imediatamente antes da promoção, que o leva para `main`; desce para `developer` com o resto da promoção |
| Etapa `pending → doing → done`, subida de esforço | `/request` | na branch de trabalho |
| Plano `planning` ou request `to-do` → `dropped` | `/draft-prompt --drop`, `/request --drop` | commit de transição em `developer` |
| `main` ou `promoted` antigos → arquivo | `/archive` | commit de transição em `developer` |
| `priority`, `round`, `ready`, `after`, `notWith`, `criticality`, `keywords`, `summary` | `set` | branch de trabalho; entra pelo merge |

- `/bugfix` não é promoção e não move nada.
- Vale só para requests, planos e os `index.json` deles, e só para as operações da tabela. Não é uma autorização para
  editar o `index.json` nem para commitar numa branch permanente: a autorização é da operação e da diferença que ela
  pode produzir. Nenhum outro arquivo, coleção ou componente do workspace entra num commit de transição.
- Forma conferida pelo script antes do push, como o `start` de hoje: no commit, só renomeações puras (conteúdo 100%
  igual) dos itens da operação e, nos `index.json`, só as entradas desses itens e só os campos do movimento (`status`,
  `path`, `since` e uma entrada nova de `history`), comparados campo a campo; qualquer outra diferença recusa o commit
  e nada é enviado.
- Pré-condições, como hoje: a branch de origem sem nada pendente e igual ao remoto depois de um fetch; o arquivo do
  item já no remoto; a elegibilidade revalidada no estado buscado (para o `start`: `ready`, as `required` satisfeitas,
  nenhum `notWith` em `doing` nos dois sentidos, o item ainda em `to-do`); push fast-forward. O remoto andou: busca,
  confere e refaz uma vez; senão recusa com o motivo e nada é enviado.
- Efeito: duas sessões nunca iniciam o mesmo request (o push da segunda falha, o fetch mostra `doing`, ela recusa),
  sem trava nova; o `next` de qualquer sessão vê o início na hora; a sessão no clone não escreve mais na raiz até o
  merge.
- Mensagens: `chore(requests): start <name>`, `chore(requests): put back <name>`, `chore(requests): drop <name>`,
  `chore(requests): promote <n> requests to qa`, `chore(requests): promote <n> requests to main`,
  `chore(archive): archive <n> requests and <m> plans`.
- O commit em `qa` antes do `/promote main` move só requests (planos não passam por `qa`) e muda só o índice; é um
  movimento novo de uma permanente: entra na tabela do git flow (`workspace/scripts/git-flow.json`) como operação que
  `qa` aceita, feita só pelo script. A promoção o leva para `main` junto com a `rc` homologada, e a descida que o
  `/promote main` já faz leva tudo de volta para `developer` de uma vez (D-23): nenhum código de `developer` vai para
  `qa`, nenhuma reconciliação a cada promoção (`qa → main` é raro), e o git flow continua com `main ⊂ qa ⊂ developer`
  (A-14 do plano `git-flow`) ao fim da operação. Um impedimento que o fluxo não resolve sozinho para a operação e vai
  ao humano, com a divergência, a causa e as alternativas.
- No produto, o índice vive em `custom/` (um repositório de uma branch só, sem git flow, BR-1 do `git-flow`), e os
  projetos promovidos são outros repositórios: os commits de transição são feitos em `custom/` imediatamente antes da
  operação no projeto, sem sobrescrever no checkout de `custom/` o que outra sessão tenha mudado.

### A regra de segurança

- A exceção de `.claude/rules/security.md` e de `.claude/rules/git.md` "Remote" (hoje: o commit de start e o seu
  inverso) passa a ser a lista fechada de commits de transição acima, com a mesma conferência de forma, exclusiva para
  requests, planos e os índices deles.
- A propriedade que a regra protege continua: nenhum conteúdo novo chega a uma base sem o merge e a revisão. Um commit
  de transição só renomeia arquivos sem mudar o conteúdo e muda campos do índice que o script confere um a um; uma
  operação fora da lista, um arquivo a mais ou um campo a mais é recusado.
- Como é uma regra rígida, a mudança vai por este plano (`product.md`), com a decisão do dono (D-13).

### Commits de uma operação: nada pendente ao fim

- Toda mudança de uma operação é feita antes dos seus commits e pushes. Nenhum fluxo termina com arquivo modificado,
  commit local sem push ou integração pendente; a checagem de encerramento do git flow (BR-27) vale para o índice.
- Dois commits não são obrigatórios: quando a mudança do índice e a mudança principal fazem parte da mesma operação
  lógica, vão juntas (por exemplo, a entrada do request e o bloco "Execution" no mesmo commit do `/merge`; a mudança de
  status no commit de versão da promoção, quando o git flow fizer um antes da promoção). Quando o git flow exige
  commits distintos, todos fazem parte da mesma operação, e a operação só termina com todos no remoto.
- Uma interrupção no meio é retomada pela mesma operação ("Retomada e integridade").

### Composição das promoções e requests de vários repositórios

- Um request pertence a um **projeto lógico** (`focus`): um nome principal com os seus domínios, serviços,
  bibliotecas e componentes, cada um no seu repositório git. `repos` são os repositórios que o request toca, as
  unidades de implementação e publicação. No produto, o projeto lógico é o `<project>` que o git flow já define (BR-37
  do `git-flow`, lido pelo `flow-projects.py`); nenhuma definição nova. Na manutenção, o único repositório é este, e
  `repos` não aparece.
- Quem decide a composição de uma promoção é o git flow, pelo git, sem lista paralela: um request entra numa promoção
  de um repositório quando o commit que o merge dele registrou é ancestral do commit promovido. O índice guarda, por
  repositório, só o sha que o merge registrou, gravado com o merge (na branch); a tag não é gravada: `show` e
  `--done` a tiram do git (a tag mais antiga que contém o sha), o que preserva a história quando uma `rc` vira final
  ou o ciclo fecha, e o commit de transição da promoção continua só movimento e status.
- O status geral só avança quando todos os repositórios que a transição exige chegaram lá; `show` diz quais faltam.
  Nada de uma segunda estrutura de releases: versões, tags e o fechamento do ciclo continuam no git flow.
- O índice acompanha o ciclo de vida dos requests no git, nunca o deploy: as tags identificam as versões promovidas e
  servem de referência para o arquivamento; nenhum registro de publicação é criado; as decisões E-5 e E-6 do
  `git-flow` ficam como estão (D-24).
- As linhas `Published in qa vX.Y.Z-rc.N` (BR-39 do `git-flow`), `Released in ...` e `Merge into developer pending.`
  saem dos `.md`: a tag vem do git; o estado de cada critério de aceite continua no `.md`, que é conteúdo.

### Responsabilidades: quem faz o quê com o índice

| Quem | Faz | Nunca faz |
| --- | --- | --- |
| O script do índice | altera os registros (`add`, `set`, `move`, `drop`, `archive`) | decide quem entra numa promoção; integra branches |
| As regras de negócio (no script) | validam cada transição: as permitidas, a elegibilidade, os campos de cada operação | alteram registros por conta própria |
| O merge estruturado | integra as mudanças concorrentes de duas branches no índice | decide ou valida uma transição |
| O git flow | define a composição de uma promoção (ancestralidade), as branches, as travas e a fila de merges | escreve o índice |
| O modelo | consulta o script e pede operações | lê o JSON inteiro, edita o JSON, resolve um conflito |
| O humano | decide os impedimentos que nenhum dos acima resolve | — |

Nenhuma trava, fila, banco ou coordenação nova: a concorrência é do git (push fast-forward) e da trava e do log por
repositório que o git flow já tem (etapa 3, a costura do `merge-queue`).

### Merge estruturado do índice

Obrigatório; a implementação técnica é do request.

- Quando duas branches mudaram o mesmo `index.json`, o merge usa os três estados que o git fornece: a base comum; o
  destino, o que já entrou; a origem, o que está sendo trazido.
- Compara as entradas como registros, casados por `kind` e `name`, nunca como linhas de texto. Identifica, de cada
  lado, inclusões, exclusões, mudanças de campo e movimentos (de pasta e de coleção, como o arquivamento), e integra
  só essas diferenças: o que mudou de um lado só é aplicado; o que mudou igual dos dois lados entra uma vez.
- Os campos de uma mesma operação (`status`, `path`, `since`, `history`) são tratados juntos: uma transição entra
  inteira ou não entra.
- Mudanças incompatíveis (o mesmo campo do mesmo registro mudado de modos diferentes; um registro mudado de um lado e
  apagado ou arquivado do outro; duas transições diferentes do mesmo item) interrompem a integração e vão ao humano,
  com os registros e os campos envolvidos.
- Roda sempre que os dois lados mudaram o índice, mesmo sem conflito de texto. O resultado passa pelo `check` antes
  de o merge ser confirmado.
- O modelo nunca interpreta, reconstrói ou resolve um conflito do JSON.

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
| `history` | `[{at, event, from, to, step?}]` (`at` com data e hora): cada mudança de status, o início e o fim de cada etapa e cada subida de esforço | o script, no mesmo commit da mudança |
| `focus` | o grupo de planejamento e execução: na manutenção `caw` (só a manutenção), `prod` (só o produto) ou `all` (os dois); no produto o projeto lógico (o `<project>` do git flow, com todos os seus repositórios), a POC ou a ferramenta, pelo nome | quem cria; herdado pela cadeia (plano, request, etapas, `/merge`, os changelogs) |
| `criticality` | `high`, `medium` ou `low`: o impacto de não fazer | quem cria |
| `priority` | `high`, `medium` ou `low`: a ordem dentro do grupo; o `/new-request` propõe a da `criticality` | quem cria; muda por `set` |

Dos requests: `ready`, `type` (os tipos do Conventional Commits do repositório mais `security`, que propõe o prefixo
`fix/`), `round`, `after`, `notWith`, `branch` (em `doing`; está no remoto), `plan`, `repos` (no produto) e
`steps`. Dos planos: `request` (em `promoted`). Do arquivo: os campos que o item tinha, mais `archived` e, em
`dropped`, `from` e, opcionais, `reason` e `by`.

Fora do índice: o caminho do clone (`tmp/work/...`), que é estado local; o `list` e os `--status` o cruzam na hora com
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
      "history": [{"at": "2026-12-04T10:12:00Z", "event": "status", "from": "to-do", "to": "doing"}],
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

No produto, um request do projeto lógico `billing` que toca dois repositórios:

```json
{"kind": "request", "name": "invoice-export", "focus": "billing", "status": "qa",
 "repos": [{"name": "billing-api", "sha": "3f9c2e1"}, {"name": "billing-sdk", "sha": "a71d0b4"}]}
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
  ele, explicitamente, pelo `--by` do `--drop` (numa branch, "Descartar: `--drop`").
- `notWith` (não rodar ao mesmo tempo) vale nos dois sentidos, seja qual for o lado que o declarou: é colisão de
  arquivos, sempre obrigatória.
- Um marco que não é request ("depois da primeira release", "a primeira instalação") vai para `round` ou fica em prosa
  no request; `after` só aponta para requests.
- `next` só recomenda; o `start` revalida (commit de transição). `/request <name>` recusa uma `required` pendente e diz
  qual falta; uma `suggested` fora da ordem roda com um aviso de uma linha.
- A ordem é sempre **dentro de um grupo** (`focus`), nunca geral. Um grupo é um projeto lógico, não um repositório:
  um nome principal com os seus domínios, serviços, bibliotecas e componentes, cada um no seu git, todos no mesmo
  grupo. Na manutenção, os grupos `caw` e `prod` (um `all` muda o produto e entra em `prod`); no produto, cada projeto
  lógico, POC ou ferramenta.
- Elegibilidade, independente da ordem: `to-do`, `ready`, as `required` satisfeitas e nenhum `notWith` em `doing`;
  `required` e `notWith` valem entre grupos também.
- Ordem entre os elegíveis do grupo: 1. `round` crescente; 2. `priority`; 3. as `suggested` (nunca antes de uma
  predecessora ainda em `to-do`); 4. `created`; e `name` só para desempatar. `round` é planejamento de release, não
  uma restrição de execução.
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

- `--drop` (`/draft-prompt`, `/request`) leva na hora o arquivo e a entrada para o arquivo, por um commit de
  transição ("Descartar: `--drop`").
- `/caw-archive [--plans|--requests] [--days N]` (no produto, `/archive`), só sob demanda, nunca sozinho na release:
  requests em `main` com `since` de mais de N dias (padrão 7) cuja tag de `main` existe em todos os seus repositórios;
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
  `workspace/rules/index.md`, `/new-request --status`, `/request --status`, `--drop`, `/archive`, `/merge`,
  `/promote`); aqui só as
  camadas: `/caw-request` e `/caw-new-request` ganham linhas de Mapping, `/caw-archive` nasce como camada, e
  `.claude/rules/process.md` passa a apontar para a regra do produto.
- O `/new-request` passa a chamar o script (`add`, `set`) para gravar os campos; a regra que hoje o limita ao request
  e ao plano (`workspace/rules/request-writing.md`) abre essa exceção.

### `/new-request --status`: o que existe

Só leitura, pelo script (`list`); não abre clone, não move, não faz push. Aqui `/caw-new-request --status`.

| Chamada | Mostra |
| --- | --- |
| `/new-request --status` | `to-do`, agrupado e na ordem do `next` (D-16), e o próximo de cada grupo |
| `--doing` | `doing`, com `summary`, branch, clone (cruzado na hora com o `status` de `caw-work.sh`), etapa atual e o percentual |
| `--open` | `to-do` e `doing`, por grupo |
| `--done` | `dev`, `qa` e `main` (o entregue, ainda não arquivado), separados por status, com a tag de cada repositório |
| `--archive <dias>` | só o arquivo: os itens arquivados nos últimos `<dias>` dias; sem os dias, recusa (nunca o arquivo inteiro) |

- Cada lista termina com a contagem dos outros status, sem os itens.
- Um request em `doing` nunca é oferecido para rodar: aparece como `<name> in progress: <work>`.
- `--archive` é a única entrada no arquivo por uma skill, e só porque o dono pediu.

### `/request --status`: a sessão sobre ela mesma

Roda na sessão em atividade e mostra o resumo dela até o momento. Só leitura: não abre clone, não faz commit, não
move. Cada dado diz de onde vem.

- **Do script e do git (determinístico):**
  - o request: nome, `summary`, grupo, branch, clone;
  - as etapas: a atual, as feitas e as que faltam, com esforço e modelo;
  - o percentual: o esforço feito sobre o esforço total (pesos `low` 1, `medium` 2, `high` 3);
  - o tempo em execução: a soma da duração das etapas feitas mais o tempo da atual, pelo `history`;
  - a previsão: o tempo médio por unidade de esforço já observado neste request, vezes o esforço que falta; sem
    nenhuma etapa feita, "sem base ainda";
  - o clone: commits à frente, sem push, sem commit, já em `developer` ou não; a última suíte e o resultado.
- **Da sessão (marcado "estimativa da sessão"):** o que está fazendo agora, em uma linha; quanto falta da etapa atual
  ("começando", "meio", "fechando", nunca um número); os subagentes abertos, com tipo, modelo, esforço e o que cada um
  faz; os avisos acumulados para o quadro, as decisões pendentes do dono, um bloqueio; o próximo passo.
- Uma sessão sem request mostra só a tarefa corrente e os subagentes, sem percentual nem previsão. O que outras
  sessões rodam: `/new-request --doing` (uma sessão não vê os subagentes de outra).
- Para isso, o `history` grava data e hora (não só a data) do início e do fim de cada etapa, na branch de trabalho.

### Descartar: `--drop`

- `/draft-prompt --drop <name> [motivo] [--by <name>]` para um plano e `/request --drop <name> [motivo] [--by <name>]`
  para um request. O motivo e o `--by` (absorvido ou substituído por outro) são opcionais; a skill não pergunta nada.
- Um commit de transição em `developer` (D-13): o arquivo vai para `archive/dropped/` e a entrada para o índice do
  arquivo, só com o movimento e o status (o `from` está no `history`).
- O motivo, o `--by` e a reconciliação das referências não entram no commit de transição: o script os grava numa
  branch de trabalho, que entra pelo merge, como todo o resto.
- Pode: um plano em `planning`; um request em `to-do`. Recusa: um request em `doing` com o clone aberto (antes o
  `close --discard`: um drop nunca apaga o trabalho de outra sessão); um request em `dev`, `qa` ou `main` (o código já
  entrou); um plano `promoted` (vai ao arquivo pelo `/archive`).
- Nunca bloqueia por dependentes. Mostra quem tem o item em `after` ou `notWith`: com `--by`, as referências passam
  para o substituto, na branch; sem `--by`, ficam, e um request com uma `required` no descartado fica fora do
  `next` até o dono mudá-lo (um descartado nunca satisfaz uma `required`).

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
| 4b, 4c: `/promote qa`, `/promote main` | pendente | os commits de transição antes de cada promoção (em `developer` e em `qa`); a descida do `/promote main` leva o de `qa` para `developer` (D-23); a tag no índice no lugar da linha `Published in qa` (BR-39) e do `qa/ → done/` |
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
  ferramentas e documentos), com este em `dev` ou além.
- `scripts-no-copy`: a unificação de `tests/caw-work.sh` e `workspace/scripts/aiwp-cmds.sh`.

## Instruções para o `/caw-new-request`

O plano diz o quê; o request diz como. Ao escrevê-lo:

- Escreva depois que o `git-flow` estiver em `developer`, sobre o código dele: os comandos, os commits e as tabelas
  que o git flow criou de fato (a tabela de `git-flow.json`, o commit de versão do `/promote`, o fechamento do ciclo,
  a trava por repositório).
- Escolha e justifique: o mecanismo do merge estruturado; o nome do script e do subcomando; onde mora o esquema; o
  formato exato do `history`; como a descida do `/promote main` leva o commit de transição de `qa` (D-23) e como a
  comparação de árvores da primeira produção (BR-31) o considera; como o produto faz os commits de transição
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
- **D-13.** (2026-12-05) Commits de transição, exclusivos para requests, planos e os índices deles: mover um arquivo
  existente sem mudar o conteúdo e atualizar o status dele (`status`, `path`, `since`, uma entrada de `history`) é um
  commit feito pelo script direto na branch de origem, com push, imediatamente antes da operação; todo o resto (os
  campos de planejamento, `summary`, `keywords`, o motivo e o `--by` de um descarte, o conteúdo) vai em branch e passa
  pela revisão. Vale igual para o `/promote qa` e o `/promote main`.
  `dev → qa` em `developer` antes do `/promote qa`; `qa → main` em `qa` antes do `/promote main`; `/bugfix` não move
  nada. A exceção da regra rígida passa a ser essa lista fechada de operações: a autorização é da operação e da
  diferença que ela pode produzir, conferida campo a campo, nunca uma edição genérica do índice ou um commit numa
  permanente; nenhum outro arquivo, coleção ou componente do workspace. Aprovada pelo dono como ampliação da exceção.
- **D-14.** (2026-12-05) O request `git-flow` segue como está; este plano evolui agora, e o seu request é escrito e
  roda só depois que o `git-flow` estiver em `developer`.
- **D-15.** (2026-12-05) `keywords` (e `summary`) no idioma do arquivo: planos em português, requests em inglês.
- **D-16.** (2026-12-05) O `next` ordena sempre dentro do grupo, um projeto lógico (nome principal e os seus
  domínios, cada um no seu git), não um repositório: na manutenção `caw` e `prod`; no produto cada projeto lógico, POC
  ou ferramenta. Ordem: `round`, `priority`, as `suggested`, `created`; `required` e `notWith` são elegibilidade.
- **D-17.** (2026-12-05) Responsabilidades separadas: o script altera os registros, as regras validam as transições, o
  merge estruturado integra mudanças concorrentes, o git flow define a composição das promoções. O merge do índice é
  obrigatório: três estados do git (base comum, destino, origem), registros e não linhas, só as diferenças,
  independentes preservadas, incompatíveis ao humano, `check` antes de confirmar; o modelo nunca resolve conflito do
  JSON; sem trava, fila ou banco novos. O mecanismo é do request.
- **D-18.** (2026-12-05) A composição das promoções vem do git (ancestralidade do commit do merge de cada request
  em relação ao commit promovido); o índice guarda o sha do merge por repositório, e a tag vem do git. Toda mudança antes dos commits e pushes; dois commits não
  são obrigatórios: na mesma operação lógica, juntos; quando o git flow exige commits distintos, todos na mesma
  operação; nenhum fluxo termina com arquivo, commit, push ou integração pendente; retomada garantida.
- **D-19.** (2026-12-05) Um request pertence a um projeto lógico (`focus`) e pode tocar vários repositórios
  (`repos`), cada um com o sha do seu merge; o status avança quando todos chegaram.
- **D-20.** (2026-12-05) Sem analisador semântico nos `.md`: o `check` confere só os invariantes objetivos.
- **D-21.** (2026-12-05) `work` sai do índice (estado local); identidade por `kind` + `name`.
- **D-22.** (2026-12-05) Não há instalações: nenhuma migração no produto; só a migração única da manutenção.
- **D-23.** (2026-12-05) O commit de transição em `qa` (só requests, só o índice e as pastas) sobe para `main` com o
  `/promote main`, e tudo desce para `developer` de uma vez, na descida que a promoção já faz; nenhuma reconciliação
  `qa → developer` a cada promoção, nenhum código de `developer` em `qa` sem uma promoção pedida pelo humano; um
  impedimento para a operação e vai ao humano, com a divergência, a causa e as alternativas.
- **D-24.** (2026-12-05) Nenhum registro de publicação novo: as tags identificam as versões promovidas e servem de
  referência para o arquivamento; o índice segue o ciclo de vida no git, não o deploy; E-5 e E-6 do `git-flow` ficam.
- **D-25.** (2026-12-05) A listagem vai para `/new-request --status` (padrão `to-do`; `--doing`, `--open`, `--done`
  com `dev`, `qa` e `main`, `--archive <dias>` com os dias obrigatórios); `/request --status` passa a ser o resumo da
  sessão em atividade, com o percentual pelo esforço feito e o que falta, o tempo em execução e a previsão para o que
  falta, pelo `history` com data e hora.
- **D-26.** (2026-12-05) `/draft-prompt --drop <name>` e `/request --drop <name>` descartam um plano ou um request
  por um commit de transição; o motivo e o `--by` são opcionais, a skill não pergunta nada, e os dois vão numa branch.

- **D-27.** (2026-12-06) Exceção ao D-14, para seguir sem esperar o fim da homologação do `git-flow`: o request é
  escrito agora, sobre o código da branch `feat/git-flow` (a parte 2, `git-flow-2.md`, incluída); o clone abre a partir
  de `developer` e puxa `origin/feat/git-flow`, de novo antes de cada etapa; quando o `git-flow` entrar em
  `developer`, a branch de trabalho volta a sincronizar só com `developer`. **Regra mandatória:** o `/caw-merge` deste
  trabalho só roda depois que o `git-flow` chegar em `developer`.
- **D-28.** (2026-12-06) Substitui o D-23 e a parte das promoções do D-13: as mudanças de status das promoções
  (`dev → qa`, `qa → main`) entram no commit de versão que o `/promote` já faz (na manutenção) ou no passo do fluxo
  que hoje escreve as linhas em `custom/` (no produto), nunca num commit de transição em `qa`. Motivo: o
  `/promote main` publica a `rc` mais nova, nunca a ponta de `qa`, e um commit em `qa` depois da `rc` fica fora de
  `main`. Tudo como no `git-flow-2.md` (as duas séries de tags da manutenção, a rota de um achado de promoção, os
  testes por etapa). A exceção da regra rígida fica só com start, put back, drop e archive.
- **D-29.** (2026-12-06) Partes encadeadas em prompts separados (`index-json-part-1` a `-part-5`), só para limpar o
  contexto da sessão: todas no mesmo clone e branch, nenhuma vai para `developer` sozinha; um `/caw-merge` ao fim.
- **D-30.** (2026-12-06) As melhorias I-1 (deny de edição em `index.json`) e I-2 (`--dry-run` desde o início) não
  entram; o plano `flow-dry-run` será descartado.

## Decisões assumidas (o dono pode reverter)

- Um `all` da manutenção entra no grupo `prod` do `next`.
- `name` sem `.md`; os comandos aceitam as duas formas.
- O índice não guarda tag nem versão: o sha do merge por repositório basta, e o git dá a tag.
- O JSON indentado, um campo por linha, entradas ordenadas por `kind` e `name`.
- O esquema é lido pelo próprio script, só com a biblioteca padrão.
- `bash tests/caw-work.sh index ...` como o wrapper da manutenção, sem nova regra `allow`.
- `type: security` propõe o prefixo `fix/`.
- Um marco que não é request vai para `round` ou fica em prosa.
- `priority` proposta a partir da `criticality`, mudada por `set`.
- Depende de: `git-flow` (obrigatório, D-14), `plans-and-requests-branch` e `merge-queue` (mexem em `/merge`).
