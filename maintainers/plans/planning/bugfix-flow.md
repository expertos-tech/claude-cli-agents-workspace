# Fluxo de bugfix: o que travou numa correção de `qa` em vários repositórios, e o desenho para não sair do fluxo

## Problema

Uma correção pedida pelo cliente sobre a versão homologada em `qa` atravessou cinco repositórios de um mesmo produto
(um backend com agentes, um painel web, uma plataforma de serviços, um proxy e um gatilho de assinatura), num workspace
instalado na versão 0.29.1. O fluxo do workspace não deu conta, e o trabalho terminou fora dele: o `qa` alinhado por
force push feito pela pessoa, a publicação no ambiente de homologação na nuvem pela CLI do provedor, e a descida para
o `developer` por squash e por um script rodado à mão.

O levantamento original (16 itens, a lista de comandos manuais e a proposta) foi trazido pelo owner a partir de uma
sessão real. Aqui, os nomes de cliente, de projeto e de repositório viraram descrições genéricas; os exemplos usam
`acme-api`, `acme-panel` e `billing-api`.

## Relação com outros trabalhos

- **`scripts-given-repo-and-path`** (em `doing`, referência deste plano por decisão do owner): reescreve o branch de
  trabalho nas bibliotecas do produto (`workspace/scripts/workbranch/`, a entrada `workspace/scripts/work-branch.py`
  com o seu perfil) e, no step5, as publicações do fluxo (`promote`, `bugfix`, descida) sobre os scripts do produto.
  O `_open-way-down` vai junto com o bugfix no step5. Tudo o que este plano muda em `open`, `bugfix publish` e na
  descida cai em código que aquele pedido está substituindo.
- **Pedido solto `bugfix-migration`** (clone `2026-12-10-bugfix-migration`, branch `feat/bugfix-migration`, ainda
  não está no `developer`): o registro de cada correção de um fix e o guia da descida (`flow-migration.py`, o índice
  `custom/migration/index.json` e um guia por projeto). Cobre a parte de "como adaptar a correção no branch de baixo"
  dos itens 1.5 e 1.11.
- **Plano `promote-base-from-changelog`** (em `planning`): a versão base de uma promoção. Hoje ele quebra o ensaio do
  fluxo e segura o fechamento do step2 de `scripts-given-repo-and-path`.

## Estado de cada item no `developer` de hoje

Conferido no código em 2026-12-12 (`origin/developer` em `8ceac1d`). "Existe" quer dizer que o fluxo atual já faz; a
coluna "Falta" diz o que sobra.

| Item | Estado | Evidência | Falta |
| --- | --- | --- | --- |
| 1.1 Um `/bugfix` por repositório | existe | `rules/skills/bugfix/SKILL.md` passos 1 e 3: um work, um branch, um clone por repositório, "as one unit"; `open` de um repositório a mais num work aberto (`aiwp-cmds.sh` 1095-1105) | confirmar, num teste, que um repositório entra num fix já aberto e que `bugfix publish` publica todos ou nenhum; na sessão real os fixes nasceram fora do fluxo (cada um num branch à mão) |
| 1.2 `qa` diferente do que roda | fora do fluxo (D-4) | o fluxo termina na tag; nada compara o ambiente com o branch | nada no fluxo: a publicação no ambiente é da pessoa, sempre do commit da tag |
| 1.3 Publicação no ambiente | fora do fluxo (D-4) | `aiwp-cmds.sh deploy` e `rollback` (2026, 2095) cuidam só da stack local de `projects/` | nada: continua manual |
| 1.4 Push atômico | falta, defeito confirmado | `lib/flow-commit.sh:74` `push_refs`: só `git push --atomic`; o servidor que não aceita sai com "impediment", código 3 | push por ref, com retomada (D-2) |
| 1.5 Descida com conflito | existe pelo fluxo | `git-flow.json`, tipos `fix-qa-down` e `fix-main-down` (`fix-qa-<sha>/<slug>`, `way_down_of`); `git-flow.py` `cmd_check_merge` aceita os commits do branch de cima até o fix publicado; a skill, "The way down" passo 1, adapta os conflitos no clone da descida | nada no lock. A sessão real caiu no lock porque fez a descida num branch comum (`fix/...`), já que o fix não tinha sido publicado pelo fluxo. Falta o guia da adaptação (`bugfix-migration`) e a review dela |
| 1.6 Aviso "way down pending" eterno | falta | `aiwp-project-state.sh:218` e `session-title.py:623`: só ancestralidade (`merge-base --is-ancestor`) | o registro da descida feita (D-6) |
| 1.7 CHANGELOG na descida | existe, com defeito a reproduzir | `flow-bugfix.py down-changelog` (BR-24 do `git-flow`) | reproduzir o caso (as entradas da versão do fix voltando a `Unreleased`) num teste antes de mexer (D-12) |
| 1.8 Teste de promoção no bugfix | parcial | o passo 8 da skill já pede `--test "<repo>=<build and unit tests>"`; o passo 5 roda a fase 1 do gate, "narrowed to the tests of what the fix changes" | medir onde os 40 minutos foram (fase 1 do gate, ou as suítes de `/promote main` no `/bugfix main`) e fechar a regra (D-9) |
| 1.9 Um `/merge` por work | falta | `aiwp-gate.sh:702,748`: a ordem do `/merge` vale para um work só | uma ordem para vários works prontos (D-8) |
| 1.10 `git merge-tree` recusado | falta | `guard-bash.py` ~915-937: `merge-tree` cai no julgamento de lugar ("would write", "I do not know which repository"), embora `guard_flow.py:128` o liste entre os que nunca movem branch | `merge-tree` sem `--write-tree` tratado como leitura (D-11) |
| 1.11 Pacote de análise da descida | falta | nenhum comando exporta as árvores e os diffs | um comando de leitura, junto com o guia de `bugfix-migration` (D-10) |
| 1.12 Tags fora do fluxo | parcial | as tags de versão do `qa` e do `main` já são do fluxo (`bugfix publish`); não há tag da descida | a tag da descida e o seu padrão (D-5) |
| 1.13 Testes sem os clones irmãos | falta | o gate roda o teste no clone, e um `replace ../../<repo>` não acha o irmão | outro assunto: stacks e workspaces de vários repositórios (D-7) |
| 1.14 Stack local de vários repositórios | falta | `agent-copy.py:371,429` recusa contexto, `additional_contexts` e arquivo fora do clone | idem (D-7) |
| 1.15 Stacks disputando portas e arquivos | parcial | a cópia de teste já sobe com portas próprias (`agent-copy.py`) | nenhuma stack montando arquivo de dentro de um clone; confirmar antes de parar a stack final (D-7) |
| 1.16 Comandos colados no terminal | falta | `rules/scripts.md:18` manda `set -euo pipefail` nos scripts; nada diz como entregar um comando à pessoa | a regra do script entregue como arquivo (D-11) |

## A causa

Quase tudo vem de três pontos, e o resto é consequência deles:

1. **O push atômico (1.4)** parou o `bugfix publish` no servidor de git que não aceita `--atomic`. Com a
   publicação travada, os fixes ficaram dias nos seus branches.
2. **A publicação no ambiente fora do fluxo (1.3)**: para homologar, as imagens foram construídas dos branches de
   fix, e não do `qa`. Daí o `qa` diferente do que roda (1.2), o force push e as tags feitas à mão (1.12).
3. **Os fixes nascidos fora do `/bugfix`**: um branch comum por repositório, aberto conforme a correção descobria um
   repositório novo. Sem a publicação pelo fluxo, não houve o branch de descida do fluxo, e a descida por branch
   comum caiu no merge lock por conteúdo (1.5), sem tag de descida e com o aviso eterno (1.6).

Os itens 1.13 a 1.15 são de outro assunto, o trabalho de vários repositórios na stack local, e valem para qualquer
pedido, não só para o bugfix.

## Opções de condução

- **A. Pedidos em ordem, sobre a base nova.** O 1.4 agora, porque `lib/flow-commit.sh` é uma biblioteca que o step5 de
  `scripts-given-repo-and-path` mantém ("Both use the product's libraries for ... atomic push"). O resto entra depois
  do step5 daquele pedido, já sobre `work-branch.py` e as publicações reescritas. Custo: a ordem `/bugfix --merge` e a
  publicação no ambiente esperam aquele pedido.
- **B. Tudo dentro do step5 de `scripts-given-repo-and-path`.** Uma reescrita só. Custo: aquele pedido, já grande,
  cresce mais, e o 1.4, que hoje trava toda publicação, espera junto.
- **C. Tudo agora, em `aiwp-cmds.sh` e `lib/flow-*.sh`.** Rápido. Custo: o step5 reescreve o mesmo código logo
  depois, e o trabalho se perde ou entra em conflito (`notWith`).

## Recomendação

Decidido pelo owner em 2026-12-13 (seção "Decisões do owner"): um pedido só, com vários steps, escrito depois que
`multi-step-requests` terminar. Os itens 1.13 a 1.15 vão para um plano próprio.

## Decisões do owner

Em 2026-12-13, sobre a primeira leitura do plano:

- **O princípio: o fluxo de um bugfix é o mesmo de um pedido; só o fim muda.** Abrir, trabalhar, testar, revisar e
  decidir os avisos são iguais aos de um pedido. Mudam o destino (`qa` ou `main`, e não `developer`), as tags (o
  próximo candidato ou o patch) e a descida para os branches de baixo, que nunca altera o branch de cima: `qa` e `main`
  ficam como foram publicados.
- **Todos os repositórios de um fix têm o mesmo nome de branch e sobem juntos**: todos publicados ou nenhum.
- **Um fix não muda nada ao redor enquanto acontece** (o owner, 2026-12-13; substitui D-14 e D-18): ninguém precisa
  saber que um fix está em andamento; nenhuma tag, versão ou aviso antes da subida, nem num artefato. Na subida, o fix
  faz o merge com o que está lá, e só.
- **A publicação da aplicação no ambiente continua manual** (substitui a recomendação de D-4). O fluxo não publica no
  ambiente, não conhece provedor, não compara o ambiente com o branch e não pergunta nada sobre isso. O que o fluxo não pode deixar manual é a **descida**: ela
  roda sempre pelo fluxo, até o fim, sem script nem comando da pessoa no terminal.
- **A subida é `/bugfix --merge`, digitado pela pessoa, como o `/merge` de um pedido** (substitui a pergunta
  "Publicar a correção?", que o owner propôs e retirou; nenhuma pergunta no meio). A sequência do owner: os testes da
  diferença, e só eles; o push para a origem; a tag em todos os projetos envolvidos; o branch de descida
  do fluxo (`fix-qa-<sha>/<slug>` ou `fix-main-<sha>/<slug>`, como já é, D-15); o merge com o branch de baixo, até chegar ao `developer`; a tag no
  `developer`. Tudo automático depois do `/bugfix --merge`.
- **O encerramento limpa tudo, como o de um pedido** (o owner, 2026-12-13). Depois da última descida, o fluxo confere
  que tudo o que foi feito está no remoto (nenhum arquivo sem commit, nenhum commit sem push, em cada clone do fix e de
  cada descida) e só então apaga os branches de trabalho usados, locais (os clones de `.work/clones/<work>` e
  `<work>-to-<lower>`) e remotos (o branch do fix e os de descida). Ficam só as tags (de versão e de descida) e os branches permanentes. Hoje a conferência final já exige "nenhum branch de trabalho", e o `close`
  de cada work apaga o clone, mas a skill manda rodar cada `close` à parte (`rules/skills/bugfix/SKILL.md`, "The way
  down" passo 3): passa a ser um passo do fluxo, com a conferência antes. Publicar no git é diferente de publicar a aplicação: só a
  primeira é do fluxo.
- **Um pedido com vários steps, e não cinco pedidos**: espera o pedido `multi-step-requests` (em `doing`) terminar, e
  então este plano vira um pedido só, separado em steps (a seção "Pedidos propostos" vira a lista dos steps).
- **Todo fix sobe um patch da versão publicada** (o owner, 2026-12-13), em `qa` (com rc) e em `main` (sem rc) (D-19).
- **A review só na subida** (o owner, 2026-12-13; decide D-17): uma review, de todos os clones juntos, ao subir para o
  branch de origem do fix (`qa` ou `main`). Na descida não há review: só o build e os testes unitários do que mudou,
  também quando um conflito foi adaptado.
- **Ao chegar no `developer`, o CHANGELOG se adequa** ao dele (o owner pediu a melhor forma: D-20).
- **Plano aprovado** (o owner, 2026-12-13), com as decisões D-1 a D-20 como estão. O próximo passo é o pedido com
  steps, escrito por `/caw-new-request` depois que `multi-step-requests` e `scripts-given-repo-and-path` terminarem
  (D-1).

## A arquitetura: scripts genéricos, o bugfix é parâmetro

Decisão do owner (2026-12-13), na linha de `scripts-given-repo-and-path` (D-2, D-3 e D-10 daquele pedido): os
scripts de base não têm nomes. Nenhum branch (`developer`, `qa`, `main`, `fix-qa/...`), nenhum lugar (`.work/clones`,
`custom/`, `projects/`) e nenhum remoto ficam escritos numa biblioteca. Tudo isso entra por parâmetro: o perfil da
entrada (`work-branch.json` no produto, o perfil da manutenção do outro lado) dá os lugares, e a tabela do fluxo
(`git-flow.json`) dá os branches, os tipos, as bases, os destinos e as versões. Pode existir uma entrada fina para
um pedido e outra para um bugfix, mas o que muda entre elas são parâmetros, e não o fluxo.

O bugfix, então, não é um caminho de código próprio. É o mesmo ciclo de um pedido, e o fim sai da tabela:

| Parte do ciclo | Pedido | Bugfix | De onde vem a diferença |
| --- | --- | --- | --- |
| Abrir, rodar, status, push, fechar | bibliotecas de `workbranch/` (`life`, `run`, `push`, `place`...) | as mesmas | o tipo do branch na tabela (`ordinary`, `fix-qa`, `fix-main`: base e ponto de partida, `start: last-version`) |
| Onde ficam os clones | parâmetro (`works` do perfil) | o mesmo parâmetro | nenhuma |
| A subida (`/merge`, `/bugfix --merge`) | testes da diferença, review, merge | os mesmos, mais versão e tag | o destino do tipo na tabela: um destino com versão (`qa`, `main`) gera o commit de versão e a tag pelo formato de `versions` |
| A descida | não há | o merge em cada branch de baixo | `way_down_of` dos tipos `fix-qa-down` e `fix-main-down` na tabela: a cadeia sai dela |
| A tag da descida (D-16) | não há | `down/<destino>/<tag>` | um formato novo em `versions` da tabela, nunca escrito no código |
| O push sem atomicidade (D-2) | o mesmo push | o mesmo push | a biblioteca de push recebe as refs; o comportamento sem `--atomic` vale para qualquer push de várias refs |
| O encerramento (passo 7) | `close` | o mesmo `close`, para cada branch do work | a lista de branches do work (o fix e as descidas) |
| "Descida pendente" (D-6) | não há | uma função do fluxo | a cadeia da tabela, com a tag da descida |

Assim, os nomes que aparecem neste plano (`aiwp-cmds.sh bugfix`, `lib/flow-bugfix.sh`, `lib/flow-down.sh`,
`lib/flow-commit.sh`) são o estado de hoje, a evidência dos itens, e não o lugar da mudança. A mudança entra nas
bibliotecas genéricas que `scripts-given-repo-and-path` está escrevendo: `workbranch/` (steps 2 a 4 daquele pedido)
e as publicações do fluxo (o step5, P2), já que o bugfix e a descida estão no escopo do step5 ("`_open-way-down` goes
with the bugfix flow in step5").

## Decisões

Uma decisão que diz "Recomendado" vale como decidida: o fluxo segue a recomendação, e o owner muda qualquer uma
quando quiser. Só uma lacuna (seção "Lacunas") ainda pede resposta.

- **D-1, a ordem em relação a `scripts-given-repo-and-path`.** Revisto com a arquitetura acima: o pedido inteiro vai
  `after required` `scripts-given-repo-and-path`, porque cada step dele muda uma biblioteca que aquele pedido está
  escrevendo. A recomendação anterior (o push por ref já, em `lib/flow-commit.sh`) seria uma mudança no código que o
  step5 substitui. Custo: o servidor sem `--atomic` continua travando a publicação até lá; enquanto isso, o push da
  publicação é feito pela pessoa no terminal, como no caso real.
- **D-2, o push sem atomicidade (1.4).** Recomendado: tentar `--atomic`; só quando o servidor recusa a atomicidade, o
  branch primeiro e depois a tag, cada um verificado no remoto (`ls-remote`) antes do próximo; a retomada pula a ref
  que já está no sha certo e para, sem mover nada, quando uma ref está em outro sha. Assim nunca existe tag apontando
  para um commit fora do branch. O GitHub, que aceita `--atomic`, fica como hoje, e a manutenção não muda de
  comportamento. Alternativa: push por ref sempre, mais simples, mas o caso atômico perde o "tudo ou nada".
- **D-3, um repositório a mais num fix aberto (1.1).** Assumido: nenhum comando novo. O `open <work> <repo> --branch
  fix-qa/<slug>` num work aberto já existe; o pedido só prova isso num teste e diz na skill. O owner pode pedir um
  comando explícito.
- **D-4, a publicação no ambiente (1.2, 1.3).** Decidido pelo owner: continua manual ("Decisões do owner"). O texto
  abaixo fica como registro da opção recusada. O produto não pode conhecer um provedor nem dados de uma empresa.
  Recomendado: um contrato declarado pelo projeto (por exemplo, `deploy/<ambiente>.sh` com `current`, `publish <sha>`,
  `check` e `rollback <revisão>`). O fluxo chama o contrato depois da tag: guarda o que `current` devolve, publica o
  sha da tag, confere com `check`, volta com `rollback` se a conferência falha, e pede a confirmação da pessoa uma vez
  por publicação. A invariante "o ambiente roda o que o branch tem" é `current` comparado com a tag, no fechamento e
  no estado do projeto. Sem contrato declarado, o fluxo termina na tag como hoje e diz que a publicação é da pessoa.
  Alternativas: suporte embutido a um provedor (preso a um fornecedor), ou ficar fora do fluxo (o problema continua).
  A manutenção não tem ambiente: Mapping, sem regra própria.
- **D-5, a tag da descida (1.12).** Substituída por D-16. Registro: a tag anotada `down/<tag de cima>` (`down/v1.2.0-rc.3`) no merge da
  descida em `developer` (ou em `qa`, na descida de um fix de `main`), criada pelo fluxo no mesmo push do merge. Na
  manutenção, a mesma tag, com a série da manutenção (`down/vm1.4.0-rc.2`). O padrão está marcado como "a confirmar"
  no levantamento.
- **D-6, quando a descida está feita (1.6).** Recomendado: feita quando o branch de cima é ancestral do de baixo, ou
  quando existe a tag `down/<tag>` da última versão do branch de cima. Comparar conteúdo é heurística e erra nos dois
  sentidos. Uma descida feita fora do fluxo (squash) só some do aviso com a tag, e quem cria a tag é o fluxo, numa
  regularização que confere o conteúdo e pede a ordem da pessoa.
- **D-7, os itens 1.13 a 1.15.** Recomendado: um plano próprio (`work-sibling-clones`, grupo `environments`), porque
  mexe em `agent-copy.py`, `up` e no gate de qualquer work de vários repositórios, e não só no bugfix.
- **D-8, um `/merge` para vários works (1.9).** Recomendado: o `/merge` lista os works prontos da sessão e a confirmação
  mostra a lista; uma ordem vale para aquela lista e mais nada. A ordem continua digitada pela pessoa.
- **D-9, o teste da correção (1.8).** Recomendado: um fix de `qa` ou de `main` roda o teste da diferença (build,
  testes unitários do que mudou e do que chama o que mudou) e nenhuma suíte inteira, e o `/promote main` seguinte
  cobra as suítes. Antes, o pedido mede onde foram os 40 minutos. Risco aceito: um defeito fora da diferença chega à
  produção num `/bugfix main`; é a escolha do owner ("uma correção tem que ser rápida").
- **D-10, o pacote de análise da descida (1.11).** Recomendado: um comando de leitura do fluxo (as árvores de cima e da
  base, o diff do fix, o diff do branch de baixo desde a base, a lista de conflitos de `git merge-tree`) gravado em
  `.work/`, que o guia de `bugfix-migration` usa e que o `architect`, sem Bash, lê. Entra depois de `bugfix-migration`.
- **D-11, os pequenos (1.10, 1.16).** Recomendado: `git merge-tree` sem `--write-tree` vira leitura no guard. O que o
  fluxo pede para a pessoa rodar no terminal sai como arquivo (`bash tmp/<script>.sh`), sem `set -e`, parando no
  primeiro erro com o que já mudou e podendo rodar de novo. Os dois vão no pedido 1.
- **D-12, o CHANGELOG da descida (1.7).** Recomendado: primeiro um teste que reproduz o caso (a versão do fix publicada
  em `qa`, a descida para um `developer` com `Unreleased` próprio). Só então a correção, se o teste falhar. O caso real
  pode ter vindo da descida feita fora do fluxo.
- **D-13, a ordem `/bugfix --merge` (Parte 3 do levantamento).** Decidido pelo owner: `/bugfix --merge` digitado,
  sem pergunta no meio ("Decisões do owner"). Registro da opção recusada: o `/bugfix qa|main` abre e trabalha; a
  subida (gate da diferença, uma review de todos os clones, quadro de avisos, versão e tag, ambiente, descida,
  fechamento) é uma ordem à parte, `/bugfix --merge`, digitada pela pessoa como o `/merge`. Cada etapa que pede
  decisão ou termina avisa por `AskUserQuestion` e por notificação do sistema. O nome está "a confirmar" no
  levantamento.
- **D-14, versões de um artefato durante o fix.** Removida pelo owner: um fix não muda nada ao redor enquanto acontece
  ("Decisões do owner"). Na subida, o artefato ganha a versão de D-19, como qualquer repositório do fix.
- **D-15, o nome do branch de descida.** Decidido pelo owner: fica como está, `fix-qa-<sha>/<slug>` e
  `fix-main-<sha>/<slug>` (`git-flow.json`, tipos `fix-qa-down` e `fix-main-down`), que já carregam o hash. Nada muda.
- **D-16, a tag da descida.** Revisto com D-19: o merge da descida em `qa` ganha uma tag de candidato (D-19, regra 3),
  e só o `developer` recebe a tag da descida, uma por fix: `down/<a tag que a descida leva>` (`down/v1.4.8-rc.1`). Como
  só existe uma por fix, o destino sai do nome. Substitui o padrão de D-5.
- **D-17, a review na subida.** Decidido pelo owner: só na subida ("Decisões do owner"). Registro da proposta:
  uma review só, de todos os clones juntos, entre os testes da diferença e o push, porque depois do push nada volta
  (nunca se reescreve um branch publicado) e um defeito ali vira outro bugfix. Um BLOCKER para a subida antes de
  qualquer push.
- **D-18, o artefato e quem depende dele, na subida.** Removida com D-14. A publicação na ordem das dependências, que
  já existe, fica como está.
- **D-19, as versões de um fix e da sua descida.** Decidido pelo owner (2026-12-13), com o detalhe desta análise. Hoje
  um fix de `main` `v1.4.6` com `v1.4.7-rc.3` em `qa` para: `flow-bugfix.py` recusa a versão `1.4.7`, "already used by
  v1.4.7-rc.3 ... a version is never reused; tell the human". As regras abaixo resolvem esse caso.
  1. **A versão do fix: o próximo patch da versão publicada no branch do fix**, no formato que o repositório já usa,
     em todo repositório do fix. Uma por publicação (`/bugfix --merge`): as correções de um mesmo fix saem juntas.
     `main` `v1.4.6` → `v1.4.7`; `qa` `v1.4.2-rc.4` → `v1.4.3-rc.1`. Uma versão que uma tag final já usa passa para a
     seguinte; um candidato de `qa` não bloqueia o patch de `main`.
  2. **A versão de cada branch de baixo, na descida: só muda de número quando é a mesma versão que o fix tomou.** A
     mesma regra para `main` → `qa` e para `qa` → `developer`:

     | Branch de baixo | Está em | O fix tomou | Fica em |
     | --- | --- | --- | --- |
     | `qa` | `v1.4.7-rc.3` | `v1.4.7` | `v1.4.8-rc.1` (a mesma versão: o próximo patch livre) |
     | `qa` | `v1.5.8-rc.6` | `v1.4.7` | `v1.5.8-rc.7` (outra versão: só o próximo `rc`) |
     | `qa` | `v1.4.6` (ciclo fechado, sem candidato) | `v1.4.7` | `v1.4.7` (avança junto com `main`, sem tag nova) |
     | `developer` | versão de topo do CHANGELOG `1.4.8` | `v1.4.8-rc.1` | `1.4.9` (a mesma versão: o título de topo, ainda não lançado, passa ao próximo patch livre) |
     | `developer` | `Unreleased`, ou `1.6.2` | `v1.4.8-rc.1` | nada muda |

     O `qa` ganha sempre uma tag de candidato no merge da descida (menos no ciclo fechado), porque o `qa` mudou e, sem
     tag, deixaria de ser uma versão publicada (o item 1.2); a mensagem da tag diz que ela inclui o fix. O
     `developer` nunca ganha tag de versão: só a da descida (D-16). A homologação recomeça no candidato novo, e o
     quadro final diz isso.
  3. **O texto do fix entra na versão que está no topo do CHANGELOG do branch naquele momento**, em `Fixed`: o
     candidato novo em `qa` (`[1.4.8-rc.1]` ou `[1.5.8-rc.7]`), o título de topo no `developer` (`Unreleased` ou a
     versão em construção). Em `main` e no branch do fix, na seção da sua própria versão (`[1.4.7]`). Detalhes em
     D-20.
  4. **No `/promote main` seguinte**, um ciclo cujas versões um fix tomou sai na versão mais alta do ciclo (`v1.4.8`).
     A seção dele diz quais candidatos ela substitui (`Released as v1.4.8: the candidates 1.4.7-rc.1 to 1.4.7-rc.3.`).
     A seção do fix (`[1.4.7]`) fica como está.

  O que pode dar errado, e o que cada regra faz:
  - **`v1.4.7-rc.3` sem relação com `v1.4.7`.** Quem lê as tags pode achar que `v1.4.7` traz o que o candidato
    trazia. A regra 4 diz isso na seção lançada, e a mensagem da tag de `v1.4.7` diz que ela é patch de `v1.4.6`.
  - **Versões que pulam.** Cada publicação de um fix (um `/bugfix --merge`) sobe um patch, e as correções dentro de
    um mesmo fix, quantos commits forem, saem numa versão só. Três `/bugfix qa` publicados no mesmo ciclo de
    homologação (o tempo do `qa` entre um `/promote qa` e o `/promote main`), em dias diferentes, vão de `1.4.2` a
    `1.4.5`, e só a última vira final.
  - **O ciclo fechado.** Com `qa` igual a `main` (nenhum candidato), não há "próximo `rc`": a descida é um
    fast-forward, e o `qa` fica com a própria tag do fix (terceira linha da tabela).
  - **O `/promote qa` seguinte** numera acima da versão mais alta já usada (plano `promote-base-from-changelog`),
    nunca abaixo de uma versão que um fix tomou.
- **D-20, o CHANGELOG na descida (1.7).** Substitui D-12. Decidido pelo owner (D-19, regra 3), com o detalhe
  recomendado:
  1. O fluxo escreve o `CHANGELOG.md` de cada branch de baixo; o merge de texto do git nunca decide esse arquivo na
     descida (a base já existe: `flow-bugfix.py down-changelog`).
  2. O texto do fix entra em `Fixed` da versão de topo daquele branch naquele momento (D-19, regra 3). Num
     CHANGELOG de grupos (este repositório: `### <título> (minor|patch)` em `Unreleased`), entra em `Fixed` do grupo
     mais novo, nunca como um grupo próprio, que o `/promote qa` lançaria de novo como versão.
  3. A seção lançada do fix (`[1.4.7]`) também fica no CHANGELOG de baixo, no lugar da sua versão e sem mudança: uma
     seção publicada nunca se perde, e quando o `qa` for promovido a `main`, o CHANGELOG de `main` ainda a tem. O
     texto do fix aparece duas vezes (na versão do fix e na versão de topo), e as duas são verdade.
  4. Nenhuma outra entrada de uma seção lançada vai para a versão de topo. Isso fecha o caso real, em que entradas da
     versão do fix apareceram de novo em `Unreleased`. Uma entrada igual já presente não é repetida.
  5. Primeiro um teste que reproduz o caso real; a correção vem depois.

## Steps propostos

Um pedido só, `after required` `multi-step-requests` (decisão do owner) e `scripts-given-repo-and-path` (D-1), com
estes steps na ordem, cada um nas bibliotecas genéricas ("A arquitetura"):

| # | Step | Itens | Depende de |
| --- | --- | --- | --- |
| 1 | push por ref na biblioteca de push, `merge-tree` como leitura no julgamento de lugar, comando entregue como arquivo | 1.4, 1.10, 1.16 | nada além do pedido |
| 2 | o registro da descida: a versão de patch e os formatos novos na tabela, a tag, o aviso, o CHANGELOG, o pacote de análise | 1.6, 1.12, 1.7, 1.11, D-16, D-19, D-20 | `bugfix-migration` no `developer` |
| 3 | vários repositórios num fix, um `/merge` para vários works, teste só da diferença, a publicação no git e a descida automáticas até o fim, sem pergunta | 1.1, 1.8, 1.9, 1.5, D-17, passo 7 | o step 2 |

Fora do pedido: o plano `work-sibling-clones` (1.13, 1.14, 1.15), independente; a publicação no ambiente (1.2, 1.3),
manual.

O pedido com alvo `both`, sem regra própria da manutenção (decisão do owner, 2026-12-12): a manutenção roda o fluxo do
produto, e o que não se aplica a ela (não há ambiente aqui) sai pelo Mapping.

## Lacunas

- O servidor de git que recusou o `--atomic` devolve que mensagem, exatamente? O `push_refs` reconhece só
  `*"support --atomic"*`, e a retomada depende de reconhecer a recusa.
- A descida feita fora do fluxo antes desta mudança (os dois repositórios do caso real) precisa de uma regularização
  pelo fluxo (D-6), ou a pessoa aceita o aviso até a próxima promoção?
