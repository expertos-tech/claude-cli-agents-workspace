# Remover um workspace instalado

Status: request: maintainers/requests/aiwp-remove-v2.md (2026-12-07). Criticality: medium.

## Contexto

- Hoje não existe comando de desinstalação. Os comandos do `aiwp` são `new`, `list`, `forget`, `update`, `rollback`,
  `repair`, `check` e `version`.
- O núcleo de um workspace instalado fica em 555/444, então um `rm -rf` simples falha. O README e o
  `docs/usage.md` mandam rodar `chmod -R u+w <pasta> && rm -rf <pasta>` e depois `aiwp forget <pasta>`, num terminal
  fora do Claude Code, depois de dar push no `custom/` e nos projetos. É um passo manual e sem checagem, que pode
  apagar trabalho sem push.
- O request `maintainers/requests/aiwp-remove.md` (pendente, rodada 2) desenha o `aiwp remove <pasta>`: confere o que
  se perderia, pergunta, libera a permissão só daquele workspace, apaga a pasta e a tira da lista de instalados. A
  decisão "se vale construir" ainda está aberta. Ele nasceu dos pontos abertos da etapa do instalador e do pedido do
  owner de que as ferramentas "saibam lidar" com o núcleo em 555.
- O uso real (2026-12-05) mostrou três lacunas desse desenho:
  - **Docker do workspace:** um workspace de teste deixado de lado ainda tinha o grupo do compose rodando 2 semanas
    depois, com o volume do banco. Apagar a pasta deixa containers, volumes e redes para trás.
  - **Pasta sem permissão de leitura** dentro do workspace: quebra a checagem do que se perderia e a remoção.
  - **Desinstalar o próprio `aiwp`** não existe nem como ideia. À mão: o link `~/.local/bin/aiwp`; a pasta de dados
    com a versão instalada e a lista de instalados (`~/.local/share/claude-cli-agents-workspace` no Linux e no WSL,
    outro lugar no macOS); a linha do `PATH` no `~/.bashrc` ou `~/.zshrc`, se a pessoa a adicionou (o `install.sh`
    só a mostra); os pools de endereço que o `install.sh` gravou no `/etc/docker/daemon.json`.
- O plano `maintainers/plans/tools-hub.md` já prevê um `uninstall` por sistema, que remove só o que o instalador do
  hub marcou como seu (os itens de menu e o serviço).

## Instruções

### Remover um workspace (`aiwp remove <pasta>`)

- Construir o comando (decidido pelo owner, 2026-12-05), em vez de só documentar melhor a linha manual.
- Exclusivo do produto (decidido pelo owner, 2026-12-05): o `aiwp remove` só existe no `aiwp`
  (`workspace/scripts/`) e só age em workspaces instalados. Não ganha camada nem contraparte `caw-` na manutenção.
- Remove um workspace só (decidido pelo owner, 2026-12-06): o workspace e a entrada dele na lista de instalados.
  Não remove os módulos do workspace nem nada fora da pasta.
- Remove o workspace, não os projetos (decidido pelo owner, 2026-12-06): a pasta fica, só com os dados da pessoa e
  um `README.md` novo ("Preservar os dados da pessoa").
- Partir do desenho do request `aiwp-remove.md`: só age numa pasta que é um workspace (tem `.aiwp/manifest.json`) ou
  que está na lista de instalados; resolve links antes de decidir; nunca dentro de uma sessão do Claude Code
  (`aiwp` recusa e o `guard-bash` nega).
- Antes de apagar, listar o que se perderia, só lendo: `custom/` e cada repositório de `projects/` e clone de
  `.work/clones/` com mudanças sem commit, commits ou branches sem push, sem remoto; um processo `claude` rodando na
  pasta.
- Decidido pelo owner (2026-12-05), sobre `.work/clones/` e `custom/`:
  - `.work/clones/`: o ideal é não ter nenhum clone de trabalho. Havendo algum, o comando revisa se cada branch está toda
    commitada e no remoto.
  - `custom/`: a mesma revisão. No fluxo novo (git flow), nada fica pendente na raiz do `custom/`: tudo commitado e no
    `developer` do remoto. Uma mudança sem commit, um commit fora do `developer` do remoto ou um branch fora dele é
    uma pendência.
- Pendência encontrada (decidido pelo owner, 2026-12-05): qualquer arquivo sem commit ou qualquer coisa fora do remoto
  faz o comando informar o que é, onde está, e parar, sem apagar nada. Não há confirmação nem opção que force a
  remoção com pendência: a pessoa resolve e roda de novo. Para `projects/` e `custom/`, que agora são preservados,
  vale a decisão de 2026-12-06 em "Preservar os dados da pessoa": a pendência deles não para o comando.
- Pergunta só sem pendência: nenhum arquivo sem commit e tudo no remoto. Então ele pergunta uma vez se segue,
  dizendo antes quais clones de `.work/clones/` ainda existem, quando houver. Sem terminal, recusa sem `--yes`.
- Apagar: liberar a escrita só dentro daquela pasta, apagar o que não é preservado, tirar da lista. Uma falha no meio
  deixa uma mensagem clara com o que sobrou.
- Nunca tocar na pasta de dados, no comando `aiwp` nem em outros workspaces.
- README, `docs/usage.md` e traduções trocam a linha manual pelo comando.

### Preservar os dados da pessoa (decidido pelo owner, 2026-12-06)

Pedido do owner, a analisar, elaborar e evoluir:

1. Criar uma pasta temporária `<workspace>/.pre-remove`.
2. Mover para ela, do jeito que são e estão, `projects/`, `custom/` e as pastas de planos, requests e arquivo
   (`plans/`, `requests/`, `archive/`). Links simbólicos nunca têm o conteúdo copiado: são recriados no destino.
   (Ver as decisões abaixo: o `custom/` não é movido, e um link que ficaria quebrado não é recriado.)
3. Apagar tudo o que não foi para a `.pre-remove`: a pasta do workspace fica só com ela.
4. Mover as pastas de volta para a raiz do workspace, de novo com os links simbólicos como links.
5. Remover a `.pre-remove`, já vazia.
6. Criar na raiz um `README.md` novo dizendo o que foi feito e onde estão as coisas.

Primeira análise:

- No produto de hoje, e no fluxo novo do `index-json`, os planos, os requests e o arquivo moram dentro de `custom/`
  (`custom/plans/`, `custom/requests/` e o arquivo deles): vão junto com ele. A lista do passo 2 vale também para
  essas pastas na raiz, caso o fluxo novo as leve para lá.
- Mover dentro do mesmo disco é um rename: os links simbólicos seguem como links, sem copiar o destino deles.
- Um link relativo entre pastas preservadas continua valendo, porque elas voltam ao mesmo lugar. Um link que aponta
  para o que foi apagado (o núcleo, `tmp/`, `tools/`) ficaria quebrado (a decisão "Links quebrados", abaixo,
  prevalece: ele não é recriado).
- A `.pre-remove` também protege uma falha no meio: o que é da pessoa está nela ou já de volta na raiz, nunca
  apagado.
- Isso muda as decisões sobre pendências: o que é preservado não se perde. Só se perde o que é apagado: o núcleo,
  `tmp/`, `.work/` (com os clones de `.work/clones/`), `.claude/` e as saídas das ferramentas.

Decisões do owner sobre a análise (2026-12-06):

- Pendências: o comando só para no que se apaga. Uma pendência em `.work/clones/` (e no resto que é apagado) para o
  comando, como antes. Uma pendência em `projects/` ou `custom/` não para: aparece no resumo e no `README.md` novo,
  com o que é e onde. Isso substitui, para `projects/` e `custom/`, a regra de parar com qualquer pendência.
- Também preservados: `logs/` e `.history/`, numa pasta `pre-remove/` na raiz, sem o ponto, como
  `pre-remove/logs/` e `pre-remove/history/`, também sem o ponto. Fica separada da `.pre-remove` temporária, que
  some no fim.
- Links quebrados: um link que apontaria para o que foi apagado não é recriado; o resumo e o `README.md` novo
  listam cada um, com o caminho e para onde apontava.
- O `custom/` fica onde está, sem mudar nada (decidido pelo owner, 2026-12-06): é um repositório separado, que não
  faz parte do workspace removido. Não passa pela `.pre-remove`, não é movido nem apagado, e os planos, requests e
  arquivo que moram nele ficam com ele. Isso substitui o `custom/` no passo 2 do pedido.
- O `README.md` novo sai no idioma da pessoa: o `language` do `.claude/settings.local.json`, lido antes de apagar;
  sem ele, em inglês.
- Um `claude` rodando naquele workspace: o comando mostra cada um (pid), pede para fechar e sai com código 1, sem
  mexer em nada.
- Falha no meio: rodar `aiwp remove <pasta>` de novo termina do ponto onde parou. Para isso, o comando grava um
  `.pre-remove/remove.log` com cada passo, que pode ser consultado e de onde ele retoma. O workspace só sai da lista
  de instalados no fim. (Decisão assumida, a confirmar: no fim, antes de a `.pre-remove` sumir, o log vai para
  `pre-remove/remove.log`, para o registro do que foi feito ficar.)
- Reinstalar na mesma pasta fica fora deste request: o `aiwp new` continua exigindo uma pasta vazia ou que não
  existe. O `/import-workspace` entender a pasta de um workspace removido e trazer o que está nela para um workspace
  novo é a ideia do plano `maintainers/plans/import-removed-workspace.md`, em rascunho.

### Docker do workspace

- Decidido pelo owner (2026-12-05): o `aiwp remove` não toca no Docker nem no Kubernetes locais. Não derruba
  containers, não apaga volumes, redes nem imagens, e não age em nenhum cluster.
- No fim, ele avisa que o Docker e o Kubernetes locais não foram alterados e precisam ser revisados à mão, e lista os
  containers ativos (só leitura).
- Quais containers (decidido pelo owner, 2026-12-06): os do workspace, aqueles cuja pasta do compose
  (`com.docker.compose.project.working_dir`, um caminho, não o nome fixo do compose) fica dentro da pasta removida,
  mais uma linha com quantos outros containers estão ativos na máquina.
- Isso substitui a ideia anterior de listar os grupos do compose, os volumes e as redes do workspace entre o que se
  perderia e de oferecer derrubá-los.
- Motivo observado no código: cada compose do produto tem um `name:` fixo (`ai-workspace-tools`,
  `ai-workspace-sonar`, `observability`...), igual em todos os workspaces da máquina. Um volume com esse nome pode ser
  usado por outro workspace, então atribuir um grupo do compose a um workspace só pelo nome não é seguro.

### Pasta sem permissão de leitura

- Decidido pelo owner (2026-12-06): o comando devolve a leitura, sem `sudo`, só às pastas do próprio usuário dentro
  do workspace. Uma pasta de outro dono (gravada por um container como root, por exemplo) é pendência: diz qual é e
  como liberá-la, e para.
- Caso real (2026-12-06): no único workspace registrado na máquina do owner, a pasta ilegível era a própria raiz do
  workspace, em `d--x--x--x`, com o usuário como dono.

### Fora deste plano

- Decidido pelo owner (2026-12-06): este plano só elabora o `aiwp remove`. O `aiwp uninstall` não é feito nem
  planejado aqui, e o v2 não documenta o passo a passo manual de desinstalação.
- Os pools de endereço do Docker e um aviso de workspace esquecido no `aiwp list` ou no `aiwp check` também ficam
  fora.
- A instalação que entende vários workspaces na mesma máquina e o uninstall que tira o controle do `aiwp` da
  máquina inteira são hipóteses do plano `maintainers/plans/multi-workspace-install.md`, a evoluir em planos
  próprios.

### Evoluir a ideia

- O owner pediu para evoluir o desenho a partir do request, não só copiá-lo.

### Aposentar o request atual (decidido pelo owner, 2026-12-05)

- O request `maintainers/requests/aiwp-remove.md` é aposentado: não roda. Vai para `maintainers/requests/done/`, com a
  linha `Not released on its own: replaced by aiwp-remove-v2.md` na tabela dos liberados do README dos requests, como
  os outros requests substituídos, e sai da tabela dos pendentes.
- Um request novo, `maintainers/requests/aiwp-remove-v2.md`, escrito pelo `/caw-new-request` a partir deste plano,
  toma o lugar dele na mesma rodada (2). Ele aproveita do antigo o que continua valendo (as regras de BR-1 a BR-7 e a
  "Evidence from use"), com as decisões e as melhorias deste plano, e nunca cita o antigo como pré-requisito.
- A aposentadoria e o v2 entram no mesmo commit, para que nunca existam os dois pendentes ao mesmo tempo.

## Orientação final

1. Avalie esta proposta antes de agir sobre ela.
2. Pergunte quando houver dúvida.
3. Pesquise as boas práticas na web só com termos genéricos: nunca o nome de uma empresa, cliente ou projeto, um
   caminho ou uma URL interna numa busca.
4. Não se prenda só a este texto: evolua a ideia e proponha melhorias.
5. As lacunas encontradas:
   - ~~Vale construir o `aiwp remove`, ou basta documentar melhor a linha manual?~~ Decidido: construir.
   - ~~Como achar o Docker de um workspace, derrubá-lo no `aiwp remove` ou num comando à parte, e o que fazer com os
     volumes do banco?~~ Decidido: o `aiwp remove` não toca no Docker nem no Kubernetes; no fim avisa que não foram
     alterados e precisam de revisão manual, e lista os containers ativos ("Docker do workspace").
   - ~~Qual era a pasta sem permissão de leitura no caso real, e o `aiwp` pode liberá-la sem `sudo`?~~ Decidido: era a
     raiz do workspace, do próprio usuário; libera sem `sudo` só as pastas do usuário ("Pasta sem permissão de
     leitura").
   - ~~O `aiwp uninstall` entra agora? E os pools de endereço do Docker?~~ Decidido: fora deste plano ("Fora deste
     plano").
   - ~~Manter o `custom/` a pedido (`--keep-custom`)?~~ Resolvido: o `custom/` fica onde está, sem mudar nada,
     porque é um repositório separado ("Preservar os dados da pessoa").
   - ~~Um aviso de workspaces esquecidos no `aiwp list` ou no `aiwp check`?~~ Decidido: fora deste plano.
   - ~~Este plano substitui o desenho do request `aiwp-remove.md` ou o complementa?~~ Decidido: substitui; o request
     atual é aposentado e um `aiwp-remove-v2.md` toma o lugar dele ("Aposentar o request atual").
6. Este plano é só funcional (decidido pelo owner, 2026-12-05). Ao escrever o `aiwp-remove-v2.md`, o
   `/caw-new-request` leva em conta o fluxo novo que está em execução ou a caminho, para que o request nasça no
   formato, no lugar e no ciclo de vida desse fluxo, e não no de hoje:
   - o git flow `developer → qa → main` (`maintainers/requests/qa/git-flow.md`, desenho em
     `maintainers/plans/git-flow.md`), em execução;
   - o fluxo de planos e requests: escritos num branch de trabalho e levados pelo merge como qualquer tarefa
     (`maintainers/requests/plans-and-requests-branch.md`, desenho em
     `maintainers/plans/plans-and-requests-branch.md`), e o `index.json` por pasta, com os status e as pastas
     novas (`maintainers/plans/index-json.md`, requests `index-json-part-1` a `index-json-part-5`).
   - Lê o estado de cada um no momento em que escrever: o que já estiver no `developer` vale como está; o que ainda
     não estiver entra no request como dependência na ordem do README dos requests, nunca como regra copiada para ele.

## Plano final (2026-12-07)

Escrito pelo `/caw-new-request` com as respostas do owner. Onde estas seções diferem das "Instruções" acima, elas
prevalecem.

### Problema

- O núcleo de um workspace instalado é só leitura, então remover a pasta pede um `chmod` e um `rm -rf` à mão, sem
  checagem nenhuma, que levam junto os projetos e o `custom/` da pessoa.
- Não há comando que remova um workspace e diga o que se perderia.

### Opções

| Opção | O que é | Ganho | Custo |
| --- | --- | --- | --- |
| A | Só documentar melhor a linha manual | Nenhum código | Continua sem checagem e apaga os projetos e o `custom/` |
| B | `aiwp remove` que confere e apaga a pasta inteira (o desenho do request antigo) | Um comando simples | Exige tudo no remoto antes, perde o que não é git, e a pasta some |
| C | `aiwp remove` que apaga só o que é do workspace e preserva os dados da pessoa | Nada de `projects/` e `custom/` se perde; só para no que se apaga | Mais regras e mais casos a testar |

### Recomendação

Opção C, decidida pelo owner (2026-12-05 e 2026-12-06).

### Desenho

- **Pasta:** age numa pasta que é um workspace instalado ou está na lista de instalados, com os links resolvidos
  antes. Fora dela só muda a entrada na lista. Uma pasta já removida responde "já removida em `<data>`" e sai com 0.
- **Sessão:** nunca dentro de uma sessão do Claude Code (`aiwp` recusa, `guard-bash` nega), menos o `--dry-run`.
- **Fica:** `custom/` e `projects/`, onde estão e como estão, sem serem movidos; `logs/` e `.history/`, em
  `pre-remove/logs/` e `pre-remove/history/`.
- **Sai:** todo o resto da pasta: o núcleo, `.claude/`, `tmp/`, a pasta de trabalho `.work/` inteira, as saídas das
  ferramentas e o que mais houver na raiz. Um link de `projects/` que apontava para o que foi apagado é removido e
  listado.
- **Paradas**, conferidas antes de qualquer mudança, com código 1 e sem opção que force: um `claude` rodando no
  workspace; um clone de trabalho com mudança sem commit, commit ou branch fora do remoto, ou sem remoto; uma
  worktree da pasta de trabalho com mudança sem commit, e só isso, porque os commits dela ficam no repositório do
  projeto; uma pasta de outro dono que não dá para ler ou apagar. A pendência de `custom/` e de `projects/` não
  para: vai para o resumo e para o README novo.
- **Lista e perguntas:** sem parada, o comando mostra o que fica e o que sai, com os clones de trabalho que ainda
  existem, os repositórios guardados de uma POC ou ferramenta desfeita e os containers ativos do workspace, e
  pergunta uma vez. Com algo ativo num playground, antes disso lista cada um, diz que será apagado e pergunta:
  cancelar ou continuar. Sem terminal, só com `--yes`.
- **Falha no meio:** cada passo vai para `pre-remove/remove.log`; rodar de novo termina de onde parou; o workspace
  só sai da lista no fim.
- **`--dry-run`:** mostra tudo isso sem mudar nem perguntar nada, também dentro de uma sessão.
- **Docker e Kubernetes:** nunca tocados; os containers do workspace aparecem antes da pergunta e no aviso final.
- **README novo**, no idioma da pessoa: o que foi feito, onde está cada coisa, as pendências, os links removidos e o
  aviso do Docker.
- **Pasta de trabalho:** o desenho lê a `.work/` do `work-folder` (clones de trabalho, worktrees, repositórios
  guardados, playgrounds, deploy), e os lugares antigos em `tmp/` num workspace que ainda não foi atualizado.

### Decisões

Do owner, de 2026-12-05 e 2026-12-06, em "Instruções":

- D-1. Construir o comando.
- D-2. Exclusivo do produto, sem camada `caw-`.
- D-3. Um workspace só; os dados da pessoa ficam.
- D-4. O comando só para no que se apaga, sem confirmação nem opção que force.
- D-5. Docker e Kubernetes nunca tocados; os containers do workspace são listados.
- D-6. A leitura volta, sem `sudo`, só às pastas do próprio usuário; a de outro dono é parada.
- D-7. `aiwp uninstall`, os pools do Docker e o aviso de workspace esquecido ficam fora.

Do owner, de 2026-12-07, ao escrever o request:

- D-8. O request antigo vai para `maintainers/requests/done/` com a linha `replaced by aiwp-remove-v2.md`; a migração
  do `index-json` o leva para `archive/dropped/`. A pasta `maintainers/archive/` ainda não existe em `developer`.
- D-9. O aviso do passo destrutivo é mantido: o request leva a autorização.
- D-10 (I-1, aceita). `projects/` fica no lugar, como o `custom/`; o log nasce em `pre-remove/remove.log` e não há
  `.pre-remove` temporária.
- D-11 (I-2, recusada). O comando apaga tudo o que não é preservado, e não só o que conhece.
- D-12 (I-3, recusada). Um link quebrado em `projects/` é removido e listado, não deixado como está.
- D-13 (I-4). A `.work/` é apagada inteira depois da conferência dos clones; o que não é clone não é preservado.
- D-14 (I-5, aceita). `--dry-run`, que roda também dentro de uma sessão.
- D-15 (I-6, aceita). Os containers ativos aparecem antes da pergunta e no fim.
- D-16 (I-7, aceita). Uma pasta já removida diz que já foi removida.
- D-17. Um repositório guardado de uma POC ou ferramenta desfeita é apagado com a `.work/`, e aparece na lista antes
  da pergunta.
- D-18. Com algo ativo num playground, o comando lista, informa que será apagado e pergunta: cancelar ou continuar.
- D-19 (aviso W-1 da revisão do merge, corrigido). Uma worktree só para o comando por mudança sem commit.
- D-20 (aviso W-2 da revisão do merge, aceito). A devolução de permissão e a parada por pasta de outro dono valem
  para a pasta inteira do workspace, `custom/` e `projects/` incluídos, como está escrito no request.
- D-21 (do owner, 2026-12-07, depois do merge do request). Os testes do comando são testes de desenvolvimento: provam
  o código enquanto ele é construído e só rodam de novo quando uma mudança mexe no comando ou no que ele chama. O que
  se entrega é código pronto e testado, com as regras de execução (as paradas e as perguntas são comportamento do
  comando, não testes). Nenhuma skill, hook, comando ou checagem que usa o comando ou está ao lado dele roda a suíte
  de novo. É o erro do `git-flow`, cujos cenários de desenvolvimento rodam em todo `tests/check.sh`. Vai no request
  como a linha `**MUST:**` logo depois do título, e o AC-12 o prova.

Assumidas, que o owner pode mudar: estão em "Assumed decisions" do request.
