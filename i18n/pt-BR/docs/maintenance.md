<!-- source: docs/maintenance.md sha256:5f19db65ecbdb2d63fd4531c974b353113c278e3504df3fd596f9a8e02afd017 -->

# Manutenção

[English](../../../docs/maintenance.md) · Português (Brasil) · [Español](../../es/docs/maintenance.md)

Como este repositório é mantido. Uma sessão aberta na raiz do repositório muda o produto; não o usa. As regras dessa
sessão são o `CLAUDE.md` da raiz e `.claude/rules/`, das quais seis são camadas sobre regras do produto ("Regras").

- [Mantenha a partir da raiz do repositório](#mantenha-a-partir-da-raiz-do-repositório)
- [O processo](#o-processo)
- [`maintainers/`](#maintainers)
- [Regras](#regras)
- [Skills](#skills)
- [Subagentes](#subagentes)
- [Onde o trabalho acontece](#onde-o-trabalho-acontece)
- [`/caw-merge`](#caw-merge)
- [Revisões](#revisões)
- [Receptor local de telemetria](#receptor-local-de-telemetria)
- [Repositório público](#repositório-público)

## Mantenha a partir da raiz do repositório

- O produto é `workspace/`. O `AGENTS.md`, o `CLAUDE.md`, as `rules/`, as skills, os agentes e os hooks dele são código
  sendo editado, nunca instruções para a sessão de manutenção, a não ser pelas camadas ("Regras", "Skills"). O
  `.claude/settings.json` os mantém fora do contexto com `claudeMdExcludes`.
- Inicie o Claude Code na raiz do repositório. As configurações do projeto são lidas da pasta onde a sessão começa, então
  uma sessão iniciada dentro de `workspace/` não enxerga as configurações da raiz.
- Os padrões de `claudeMdExcludes` casam com caminhos absolutos. Os commitados supõem que a pasta do clone se chama
  `claude-cli-agents-workspace`. Num clone com outro nome, adicione os mesmos padrões com o seu caminho absoluto em
  `.claude/settings.local.json`, que o git ignora.
- Nenhum hook do produto roda aqui, a não ser o do formato das perguntas. Toda pergunta passa por `/caw-question`, que a
  monta no seu modelo com o `workspace/scripts/ask-question-format.py build` do produto; a primeira sessão de um clone
  pergunta uma vez onde a verificação desse hook fica instalada: nesta raiz (as sessões iniciadas aqui e nos seus clones
  de trabalho) ou global (as suas configurações de usuário, `~/.claude/settings.json` e uma cópia em
  `~/.claude/hooks/`: toda sessão do Claude Code na máquina). A resposta fica no `.claude/ask-question-format.local`,
  ignorado pelo git; `python3 -I -B scripts/caw-ask-question-format.py show` a imprime, e `... set root` ou
  `... set global` a muda. Essa pergunta vem logo depois da pergunta de idioma preferido, quando esta é feita. Com
  `global`, o início de sessão avisa quando a cópia em `~/.claude/hooks/` está ausente ou difere do
  `workspace/scripts/ask-question-format.py` (desatualizada); `... set global` a atualiza. Nunca rode
  `workspace/scripts/setup-claude.sh` dentro de `workspace/`; exercite os hooks numa instalação de teste
  (`/caw-test-install`).
- Os nomes das sessões são os do produto (`workspace/scripts/session-title.py` e `session-rename.py`), rodados por
  `scripts/caw-session-name.py` com o perfil deste repositório, para uma sessão na raiz ou num clone de trabalho:
  `caw-NN` para uma sessão que não roda nenhum pedido; `/caw-request <name>` dá `caw-rq-<words>` pela linha
  `**Session:**` do pedido (`/caw-request <text>`, um pedido avulso, e `/caw-bugfix` com uma descrição: um nome
  provisório pelas primeiras palavras do texto, trocado em seguida pelo resumo funcional de
  `scripts/caw-session-name.py summary`), o quadro de fechamento dele `caw-rq-done-<words>` e o `/caw-merge`
  `caw-rq-closed-<words>`; `/caw-promote qa` dá `caw-release-qa`, depois `caw-closed-release-qa`; `/caw-bugfix qa|main`
  dá `caw-fix-<words>`, `caw-fix-done-` e `caw-fix-closed-` (`/caw-bugfix --merge` mantém o nome); o primeiro
  salvamento do `/caw-draft-prompt` dá `caw-plan-<words>` e o do `/caw-new-request` `caw-new-rq-<words>`, e o
  `/caw-merge` do clone deles, na sessão que escreveu ali, `caw-plan-closed-` ou `caw-new-rq-closed-`. Um nome dado
  nunca é o nome de outra sessão em execução na máquina. A raiz e os seus clones compartilham um armazenamento, o
  `.history/session-names/` da raiz, ignorado pelo git. Só os nomes rodam aqui: as ordens do hook do produto e os
  avisos de projeto nunca rodam (`scripts/caw-order.py` registra o `/caw-promote` e o `/caw-bugfix` do dono).

## O processo

Detalhe em `.claude/rules/process.md`. A correção de um erro de digitação pode pular plano e pedido.

1. **Avaliar** o produto e, só para leitura, o uso real dele (um workspace instalado, transcrições, o registro de
   prompts, medições). Um achado que nomeia empresa, cliente ou projeto fica no `.work/`, ignorado pelo git.
2. **Planejar** em `maintainers/plans/`: o problema, as opções, uma recomendação e decisões numeradas para o dono.
3. **Pedir**, com as respostas do dono, em `maintainers/requests/`: objetivo, BR-n, AC-n, fora de escopo e as etapas com
   o effort.
4. **Executar** em etapas, com subagentes quando valer a pena, sempre com modelo e effort explícitos; os testes que o
   `workspace/scripts/execute-before-commit.sh` nomeia, registrados por `bash scripts/caw-work.sh run`, fecham cada
   etapa; a revisão vem no merge, e no fechamento de cada passo de um pedido com mais de um passo.
5. **Provar** no pedido que faz a mudança, nunca de novo ao usá-la: o `/caw-merge` roda os testes que o script nomeia
   com a base `origin/developer`, depois `bash scripts/check.sh --merge --base origin/developer --i18n-pending`, as
   validações do que mudou; uma promoção roda as validações, e um fix e uma descida as validações e os testes que o
   script nomeia com a base deles, sem suíte e sem instalação de teste. As provas das áreas
   (`bash scripts/check.sh --list`), a execução completa (`bash scripts/check.sh --all`) e o `/caw-test-install` são
   ferramentas, rodadas quando o dono pede ou quando a saída do script as nomeia.
6. **Fechar**: commits em Conventional Commits, um por mudança lógica; push só quando o dono pede. O produto
   (`vX.Y.Z`) e a manutenção (`vmX.Y.Z`) são versionados pelo git flow `developer` → `qa` → `main`: `/caw-promote` e
   `/caw-bugfix` ([releases](releases.md)).

## `maintainers/`

O trabalho de quem mantém, às claras. Nada ali chega a um workspace instalado.

| Pasta | O que guarda |
| --- | --- |
| `maintainers/plans/` | Desenhos: problema, opções, recomendação, decisões numeradas; `planning/` enquanto são escritos, `promoted/` quando um pedido é montado a partir de um deles |
| `maintainers/requests/to-do/` | Pedidos não iniciados, `ready` ou uma ideia com decisões em aberto: planos aprovados, ideias, achados de revisão. Não há backlog |
| `maintainers/requests/doing/` | Pedidos em andamento, desde o início, o primeiro commit da branch de trabalho (`bash scripts/caw-work.sh open ... --request`, rodado pelo `/caw-request`), até o `/caw-merge`; nenhum quadro de fechamento os oferece para rodar |
| `maintainers/requests/dev/` | Pedidos na `developer`, cada um com o bloco "Execution" de todo merge (`/caw-merge`) |
| `maintainers/requests/qa/`, `maintainers/requests/main/` | Pedidos promovidos para `qa` e para `main`, movidos no commit de versão do `/caw-promote qa` e do `/caw-promote main` |
| `maintainers/archive/` | Pedidos e planos abandonados (`--drop`) ou arquivados (`/caw-archive`); lidos só quando o dono pede |
| `maintainers/reviews/` | Relatórios de revisões independentes; criada pela primeira |

Cada coleção (`requests/`, `plans/`, `archive/`) tem um `index.json`: o status, a ordem, as dependências e os passos dos
itens, escrito apenas pelo `workspace/scripts/index.py` do produto (`workspace/rules/index.md`). Uma sessão o consulta
por `bash scripts/caw-work.sh index <command>` (`next` para o que roda em seguida, `list`, `find`, `show`, `check`),
nunca por uma tabela ou uma listagem de pasta. Todo movimento, inclusive o início, o devolver, o abandonar, o arquivar e
o reparar, é um commit de uma branch de trabalho feito por `bash scripts/caw-work.sh`, e entra na `developer` pelo
`/caw-merge` como tudo o mais. Um pedido com vários passos roda um passo por sessão (`bash scripts/caw-work.sh step
start` e `step done`, os registros de passo na branch de trabalho dele) e só entra na `developer` depois do último passo:
até lá o `/caw-merge` o recusa, nomeando o próximo passo.

## Regras

`process.md` e `product.md` de `.claude/rules/` guardam só regras de manutenção. `security.md`, `review.md`,
`models.md`, `git.md`, `docs.md` e `scripts.md` são camadas sobre a regra do produto de mesmo nome em
`workspace/rules/`, que continua sendo a única fonte: a primeira linha do corpo aponta para ela
(`@workspace/rules/<name>.md`: lida por inteiro a partir da raiz, quaisquer que sejam os `paths:` dela, como a
convenção do produto de uma linha que contém só `@<path>` (`workspace/AGENTS.md` "Pointers") se lê aqui, com a diferença
de `.claude/session-index.md` "Pointers"), e três seções prevalecem sobre ela: "Ignore from the product rule",
"Mapping" (os nomes do produto para os deste repositório: o humano para o dono, `/merge` para `/caw-merge`,
`custom/requests/` para `maintainers/requests/`) e "CAW rules" (o que só este repositório faz: as suas linhas de regras
inegociáveis, o repositório público, o aviso de nome de empresa). Uma linha que a regra do produto ganha chega à
manutenção sem cópia para atualizar. O arquivo do produto é lido e não importado: o `claudeMdExcludes` bloqueia um
import `@` de `workspace/`, e um arquivo com `paths:` não carrega por um import. O `scripts/check.sh` falha numa regra
com contraparte no produto que não é uma camada, numa camada cuja regra do produto sumiu e numa camada que não tem uma
seção.

Quando ler cada regra é o índice da sessão. O produto mantém o próprio índice em `workspace/AGENTS.md` "Reference"
("read `rules/git.md` before a commit..."), carregado em toda sessão de um workspace instalado, e o hook SessionStart
dele, `workspace/scripts/session-index.py`, o dá de novo, com a convenção dos ponteiros, no início de uma sessão e depois
de cada compactação. Aqui o mesmo hook roda por um invólucro fino, `scripts/caw-session-index.py`, que lhe dá os caminhos
deste repositório: ele lê essa seção, aplica o `.claude/session-index.md` (as regras que a manutenção deixa de fora, como
`quality.md`; as palavras que mapeiam, como o gate para `/caw-merge`; as linhas que só este repositório tem; a diferença
dos seus ponteiros) e dá à sessão uma lista curta, uma linha por regra, com a tarefa antes da qual ler. Uma linha que o
índice do produto ganha chega à manutenção sem mudança aqui.

## Skills

As skills de manutenção levam o prefixo `caw-`, para não colidir com as skills do produto de mesmo propósito (`/merge`,
`/commit`, `/request`...). Elas ficam em `.claude/skills/`.

`/caw-merge`, `/caw-promote`, `/caw-bugfix`, `/caw-request`, `/caw-commit`, `/caw-draft-prompt`, `/caw-new-request`,
`/caw-archive` e `/caw-changelog-update` são camadas sobre a skill do produto de mesmo propósito, então uma mudança de
fluxo no produto chega a elas sozinha: a primeira linha do corpo nomeia a skill do produto
(`@workspace/rules/skills/<name>/SKILL.md`, lida por inteiro como o procedimento), depois três seções prevalecem sobre
ela: "Ignore from the product skill", "Mapping" (a mecânica do produto para a deste repositório: `bash
scripts/aiwp-cmds.sh` para `bash scripts/caw-work.sh`, o gate para `scripts/check.sh`, `custom/requests/` para
`maintainers/requests/`) e "CAW rules" (o que só este repositório faz: os dois changelogs, as duas séries de tags do
produto e da manutenção, as traduções no `/caw-promote qa`). O `scripts/check.sh` falha numa camada cuja skill do
produto está ausente ou que não tem uma seção. `/caw-check` e `/caw-test-install` não têm contraparte no produto e são
skills completas.

| Skill | Argumentos | O que faz |
| --- | --- | --- |
| `/caw-check` | `[--merge \| --validations \| --all \| --list] [--base <ref>] [extra check.sh options]` | Uma ferramenta que o dono pede: roda `scripts/check.sh` no modo pedido (o do merge, só as validações, a execução completa, a listagem de áreas) e explica cada falha |
| `/caw-commit` | `[--all]` | Um Conventional Commit por mudança lógica da sessão, por caminho, no clone de trabalho dela (os hooks do clone fazem o push); na raiz ela recusa |
| `/caw-draft-prompt` | `[screen] [text \| path] \| --drop <name> [reason] [--by <name>]` | Organiza um texto solto num rascunho de plano em `maintainers/plans/planning/`, no idioma do dono, registrado no índice com uma criticidade e uma prioridade, escrito e commitado num clone de trabalho `docs/<slug>`; `screen` só o imprime; `--drop` abandona um plano em `planning` |
| `/caw-new-request` | `[ideas \| plan \| path] \| --status [...]` | Transforma ideias, ou um plano do `/caw-draft-prompt`, num pedido em `to-do` registrado no índice, escrito e commitado num clone de trabalho para o `/caw-merge`, nunca iniciado, perguntando só o que não tem melhor alternativa e nada do que o plano já decidiu; um resumo na tela; `--status` lista o que existe, a partir do índice |
| `/caw-request` | `[name \| path] \| --status \| --drop <name> [reason] [--by <name>]` | Roda um pedido escrito num arquivo: um nome simples é perguntado ao índice (em andamento: retomar ou recomeçar), senão procurado em `.work/requests/`, depois `.work/notes/`; sem argumento lê `.work/request.md`; `--status` mostra o que a sessão está fazendo; `--drop` abandona um pedido em `to-do` |
| `/caw-archive` | `[--plans \| --requests] [--days N]` | Move os pedidos em `main` e os planos `promoted` há mais de N dias (padrão 7) para `maintainers/archive/`, num commit de um clone de trabalho que entra na `developer` pelo `/caw-merge` |
| `/caw-changelog-update` | `[product \| maintainer]` | Numera os grupos de `Unreleased` do changelog do produto, do mantenedor ou de ambos em versões datadas, cada um na sua própria série, sem promoção nem tag: um clone `docs/changelog-update-<date>` com o seu pedido nascido em `doing`, depois `/caw-merge` |
| `/caw-test-install` | `[--keep]` | Instala um workspace descartável a partir da árvore atual em `tmp/test-install/` e exercita hooks e scripts: a prova do instalador, dos hooks do produto e do `setup-claude.sh`, ou uma ferramenta que o dono pede |
| `/caw-merge` | nenhum | Leva o trabalho da sessão para a `developer` pelos gates e pelos dois changelogs (cada mudança no seu grupo de `Unreleased`) e move o pedido para `dev` |
| `/caw-promote` | `qa \| main` | `qa`: a última versão da `developer` para `qa` como as candidatas `vmX.Y.Z-rc.N` e, quando o produto mudou, `vX.Y.Z-rc.N`; `main`: a candidata homologada para produção como `vmX.Y.Z` (e `vX.Y.Z`), os pedidos de `qa` para `main` no seu commit de versão, depois o fechamento do ciclo ([releases](releases.md)) |
| `/caw-bugfix` | `qa \| main [<description> \| <request file>] \| --merge [<work>]` | `qa \| main`: abre e trabalha um fix de `qa` (a candidata do próximo patch) ou `main` (um patch) a partir da última versão, sem publicar nada; `--merge`: uma revisão, a publicação com a tag, a descida para as branches de baixo com a tag de descida `down/<tag>` na `developer` e o fechamento dos seus trabalhos, sem pergunta; `regularize` limpa uma descida feita fora do flow ([releases](releases.md#caw-bugfix)) |
| `/caw-pilot` | `[assisted \| auto \| manual]` | Mostra ou muda o modo da sessão: `assisted` (o padrão: as verificações são do agente, mais caixas curtas sobre o fluxo de manutenção), `auto` (sem caixas) ou `manual` (o dono roda a verificação detalhada, só nesta sessão) |

### Modo pilot

Uma sessão na raiz começa em `assisted`, a menos que `.claude/pilot-mode.local.md` (ignorado pelo git, só deste clone)
diga o contrário: o `CLAUDE.md` da raiz, "Pilot mode", diz isso e importa esse arquivo, e um import ausente é pulado em
silêncio, então a raiz não precisa de hook para isso. Uma sessão iniciada num clone de trabalho carrega o `CLAUDE.md` da
raiz, mas não esse import (o Claude Code pula um import fora da pasta onde a sessão começou), então o hook do índice da
sessão `scripts/caw-session-index.py` lê o arquivo da raiz ali e acrescenta a linha `Pilot mode: ...` ao contexto de
início; há um modo por raiz, nunca por clone. Em `assisted` a sessão lê o `.claude/assisted.md`, uma camada sobre o
`workspace/rules/assisted.md` do produto com as situações da manutenção: a primeira resposta de uma sessão, uma mudança
sem pedido, um commit ou push em `developer`, `qa` ou `main`, algo privado num arquivo a commitar, uma nova tarefa depois
de um quadro de fechamento, uma tradução entre promoções. Cada caixa espera uma escolha: continuar, não mostrar mais esse
grupo nesta sessão, ou o caminho melhor, quando houver. `/caw-pilot auto` grava `auto` no arquivo e as caixas param de
vez; `/caw-pilot assisted` as traz de volta. O `scripts/check.sh` confere o `.claude/assisted.md` como as outras camadas.

## Subagentes

Toda chamada de subagente declara o seu modelo e o seu effort; uma chamada que os herdaria é um erro. Effort `high`
para hooks, o instalador, segurança e ações arriscadas (`.claude/rules/models.md`); o effort de uma revisão segue a base
dela (`medium` para a `developer` e para a integração do `/caw-promote qa`, `high` para um fix de `qa` ou `main` e para
a revisão final de uma produção).

| Tarefa | Agente | Modelo | Effort |
| --- | --- | --- | --- |
| Lacunas de um plano ou pedido | `requirements-analyst` | claude-opus-5-5 | high |
| Revisão independente; ela pode chamar os perfis abaixo em subagentes próprios | `reviewer` | claude-opus-5-5 | medium para a `developer` e para a integração de uma candidata, high para um fix e uma produção ([revisões](#revisões)) |
| Implementação de uma etapa | `developer` | claude-opus-5-5 | o da etapa; um mais alto só quando o dono o escolhe no circuit breaker |
| Testar sem contexto: os testes que o `execute-before-commit.sh` nomeia, contra as regras, mutação numa cópia | `qa` | claude-opus-5-5 | high |
| Um desenho, uma definição em aberto, as regras de um pedido avulso | `architect` | claude-opus-5-5 | high |
| Scripts, hooks e seus testes | `script-engineer` | claude-opus-5-5 | high para hooks e o instalador, senão medium |
| Docs em inglês | `docs-writer` | claude-sonnet-5-5 | medium |
| As traduções pt-BR e es, uma vez por ciclo (`/caw-promote qa`) | `docs-writer`, uma chamada | claude-sonnet-5-5 | medium |
| Rodar a suíte, devolvendo só as linhas de resultado | `verifier` | claude-haiku-5-5 | low |
| Docs oficiais, versões, preços | `web-researcher` | claude-sonnet-5-5 | high |

O padrão é nenhum subagente. Subagentes nunca fazem commit nem push: quem faz é a sessão principal. Cada execução
trabalha num perfil (`workspace/rules/models.md` "Profiles"): o `/caw-request` como developer, o `/caw-new-request` como
architect, o `/caw-merge` com o reviewer e, para código, o qa; `/caw-profile <profile> <task>` roda uma tarefa num
perfil. Os quatro agentes de `.claude/agents/` são camadas sobre os do produto, conferidas pelo `scripts/check.sh`
(caw-layers).

## Onde o trabalho acontece

- **Um comando:** `bash scripts/caw-work.sh` é a entrada de manutenção do comando de branch de trabalho do produto: ele
  roda o `components/scripts/aiwp-cmds/` com o perfil `maintenance.json` ali (`--help` lista todos os comandos). Precisa
  de `AIWP_COMPONENTS=<repository root>/components/scripts` e recusa sem ela. Uma sessão do Claude Code a recebe no
  início; um terminal, inclusive o runner do dono, e um `/caw-test-install` rodado ali a exportam:
  `export AIWP_COMPONENTS=<repository root>/components/scripts`. Uma sessão que começou antes de a variável ser gravada
  a recebe quando é retomada.
- **Num clone:** o `/caw-request` abre um clone do repositório em `.work/clones/<yyyy-mm-dd>-<slug>/`, numa branch de
  trabalho `<type>/<slug>`, e trabalha só ali, sem prompt: `bash scripts/caw-work.sh` é permitido, e os hooks do clone
  fazem push da branch depois de cada commit, uma vez passadas as verificações do que não pode sair (arquivos env locais
  e a varredura de segredos, que precisa do Docker). O início de um pedido é o primeiro commit dessa branch (`open
  <type>/<slug> --request <name>`). Um prompt mostra uma coisa: o que precisa de autorização roda sozinho, numa chamada
  própria. O único prompt de uma tarefa é o push da `developer` pelo `/caw-merge`; sob o `/caw-promote` e o
  `/caw-bugfix --merge` do dono, os pushes e tags do flow não perguntam nada (`bash scripts/caw-work.sh promote`,
  `bugfix`).
- **O guard da raiz:** numa sessão, o `scripts/caw-guard.sh` (antes de cada chamada Bash e de cada escrita), a facade do
  git `scripts/facade/git` (primeira no PATH da sessão) e os hooks dos clones recusam um movimento de `qa`, `main` ou de
  uma tag fora do flow, uma escrita dentro de uma pasta `.git` e o que pula os hooks de um clone; o
  `scripts/caw-order.py` registra o `/caw-promote` e o `/caw-bugfix` do dono. Fora de uma sessão (um terminal), as
  travas do flow saem do caminho.
- **Nada commitado na raiz:** toda mudança, planos e pedidos inclusive, é escrita e commitada num clone de trabalho e
  entra na `developer` pelo `/caw-merge`, inclusive os movimentos do índice de `maintainers/`; a raiz recebe só o
  fast-forward do `/caw-merge` e as publicações do git flow.
- **Planos** são salvos no idioma do dono e **pedidos** em inglês; os dois, e tudo o mais na tela, são mostrados no
  idioma do dono, menos código e configuração, mostrados exatamente como são.

## `/caw-merge`

Só quando o dono pede. Rodá-lo é a ordem do dono para os pushes que ele faz.

- **De um clone:** faz o merge de `origin/developer` no clone, escreve os changelogs, roda os testes que o
  `execute-before-commit.sh` nomeia com a base `origin/developer`, depois
  `bash scripts/check.sh --merge --base origin/developer --i18n-pending` (as validações da diferença), depois a revisão
  da diferença ([revisões](#revisões)). Só então, na raiz, avança a `developer` em fast-forward até o commit do clone,
  faz o push, apaga a branch de trabalho e o clone.
- **Um clone de planos e pedidos** (`docs/<slug>`, do `/caw-draft-prompt` ou do `/caw-new-request`; ou de um drop, um
  archive ou um repair): os mesmos gates, sem qa e sem pedido movido para `dev`; os pedidos ficam em `to-do` para o
  `/caw-request`. Nenhuma das skills oferece o merge de um plano: o dono diz quando está pronto, ou digita
  `/caw-merge`.
- **Sem clone:** ele recusa e não commita nada.
- **Não aqui:** uma promoção (`/caw-promote`) e um fix de `qa` ou `main` com a sua descida (`/caw-bugfix`)
  ([releases](releases.md)).

## Revisões

Um subagente `reviewer` com contexto limpo, que não escreveu a mudança (`.claude/rules/review.md`).

- **Três perguntas:** o que foi pedido contra o que foi feito, o que foi além do pedido, o que existia e se perdeu.
- **Merge na `developer`:** só a diferença que entra; o que já está na `developer` foi revisado.
- **A integração do `/caw-promote qa`:** na candidata publicada, o intervalo desde a `qa` anterior; um defeito vai para
  o `/caw-bugfix qa`.
- **Um fix de `qa` ou `main`:** sob `/caw-bugfix --merge`, uma revisão do fix contra a sua base antes da publicação;
  uma descida não tem nenhuma, mesmo com um conflito adaptado; **a revisão final do `/caw-promote main`:** tudo desde a
  última tag final, ampliada conforme necessário ([releases](releases.md)).
- **Effort pela base:** `medium` para a `developer` e para a integração, `high` para um fix e uma produção; um intervalo
  grande demais para um contexto é dividido em partes, cada uma para o seu reviewer, em paralelo. Não há revisão
  independente de uma etapa, a não ser a que fecha cada passo de um pedido com mais de um passo.
- **Achados:** um BLOCKER é só uma regra inegociável, um defeito de correção, uma mudança fora do escopo do pedido, um
  risco que um erro alcança ou uma prova que o pedido exige agora; é corrigido antes do merge e o fix é revisado. Um
  WARNING é só um dos três casos de `workspace/rules/security.md` "Warnings": nunca devolve o trabalho; vai para o quadro
  numerado de avisos, com o seu caso, e o merge só segue depois que o dono responde `fix`, `request` ou `accept` a cada
  um. Um defeito pequeno dentro do escopo é um FIX, aplicado no clone e nomeado no resumo; nada mais é relatado. O brief
  leva as autorizações do dono, e o que elas cobrem não é achado.
- **Nomes de empresa:** nenhum script varre termos de empresa. A sessão lê em busca de um nome de empresa, cliente ou
  projeto antes de um commit, um push ou um relatório; um encontrado é um aviso (caso 1 de `workspace/rules/security.md`
  "Warnings"), e só o dono o mantém.

Nunca faz merge com um check falhando ou um BLOCKER aberto, e nunca reescreve a `developer`, a `qa` nem a `main`.

## Receptor local de telemetria

Uma fonte opcional de uso real: o `scripts/caw-telemetry.py` recebe o OpenTelemetry do Claude Code das sessões de um
workspace instalado na mesma máquina. As fontes padrão do registro de uso continuam sendo os hooks e os transcripts, sem
serviço rodando; o receptor só roda quando você o inicia.

```bash
python3 -I -B scripts/caw-telemetry.py start --background   # listens on 127.0.0.1:14318 (--port, 0 for a free one)
python3 -I -B scripts/caw-telemetry.py status
python3 -I -B scripts/caw-telemetry.py env                  # the variables a sending session needs
python3 -I -B scripts/caw-telemetry.py stop
```

- **Só local:** escuta em `127.0.0.1` e recusa qualquer outro endereço de bind, então outra máquina não o alcança;
  também recusa uma requisição de uma página web (um header `Origin` ou outro `Host`). Não envia nada a lugar nenhum.
- **Protocolo:** OTLP sobre HTTP com JSON, `POST /v1/logs` e `POST /v1/metrics`; um corpo acima de `--max-body` (1 MiB
  por padrão), também depois de inflado do gzip, é recusado.
- **Só metadados:** uma lista de permissão de chaves de atributo: o nome do evento ou da métrica, a hora, o id da
  sessão, o nome da ferramenta, o sucesso, a duração, o modelo, as contagens de tokens, o custo e o tipo de token. O
  prompt, a entrada, os parâmetros e a saída das ferramentas, o conteúdo de arquivos, comandos, textos de erro e a conta
  nunca são gravados.
- **Onde:** uma linha JSON por registro em `logs/telemetry/<yyyy-mm-dd>.jsonl` da raiz principal (ignorado pelo git;
  também a partir de um clone de trabalho), arquivos com modo 600; os dias com mais de 30 são removidos no início e no
  primeiro registro de cada novo dia.
- **Envio:** o `env` imprime as variáveis de uma sessão que envia: `CLAUDE_CODE_ENABLE_TELEMETRY=1`, os exporters `otlp`
  de logs e métricas, `OTEL_EXPORTER_OTLP_PROTOCOL=http/json`, o endpoint em `127.0.0.1` e a sua porta, e
  `OTEL_LOG_USER_PROMPTS=0` e `OTEL_LOG_TOOL_DETAILS=0`. A flag de registro de uso do produto grava as mesmas sete
  linhas no workspace instalado, que guarda o próprio contrato (uma instalação não tem `scripts/caw-telemetry.py`). A
  stack de observabilidade do produto (`workspace/tools/observability/`) é um destino separado, com as suas próprias
  configurações em `~/.claude/settings.json`; enquanto `--otel` está ligado, o `.claude/settings.local.json` do próprio
  workspace prevalece nas sessões dele.
- **Uma instalação de teste:** com o receptor rodando, no workspace instalado (uma instalação de teste do
  `/caw-test-install`, sob `tmp/`), rode `python3 -I -B scripts/usage-log.py on --otel` (ou
  `on --otel http://127.0.0.1:<port>` para outra porta do `env`), depois abra uma nova sessão do Claude Code ali: uma
  sessão já em execução mantém o ambiente dela. O `status` ali mostra o endpoint; `off`, ou `on` sem `--otel`, retira só
  as chaves que ele acrescentou ao `.claude/settings.local.json`. Um endpoint que não seja `127.0.0.1` nem `localhost`
  é recusado.
- **Prova:** `python3 scripts/tests/test-caw-telemetry.py` (a área `telemetry-receiver` de
  `bash scripts/check.sh --list`).

## Repositório público

Este repositório é público: tudo o que é commitado, incluindo `maintainers/`, pode ser lido por qualquer pessoa
(`.claude/rules/security.md`).

- Nunca commite um termo de empresa, o nome de um cliente ou projeto, um caminho pessoal, um endereço de e-mail, uma URL
  interna, um token ou qualquer segredo, e nunca imprima um numa issue, commit, pull request ou relatório. Um nome de
  empresa ou cliente é lido pela sessão, não por uma varredura ([revisões](#revisões)).
- Análises privadas do uso real ficam no `.work/`, ignorado pelo git, ou na camada custom do dono; o repositório recebe
  o achado geral.
- Arquivos `.env` nunca são lidos nem editados; os modelos `.env.example` são.
- Exemplos e fixtures usam dados inventados (`acme`, `example.com`, `billing-api`).
- Uma mudança que enfraquece uma proteção do produto (um hook, uma regra de deny, o gate, uma permissão de arquivo)
  precisa da aprovação explícita do dono e da revisão no seu merge.
