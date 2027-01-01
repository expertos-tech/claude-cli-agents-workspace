<!-- source: components/scripts/execution-flow/README.md sha256:6ee0a6390394a6e811ce1174d0e48c8c842051373e8856606b0ac53a7614542d -->

# execution-flow

A máquina de estados de uma skill. O chamador (uma sessão de IA) diz o que vai fazer e recebe o próximo passo; entrega
o resultado desse passo e recebe o seguinte, até o fim. A ordem dos passos e o que cada um pode fazer vivem num arquivo
JSON por skill, não na memória da sessão.

- Um passo pertence à IA, à pessoa (uma pergunta) ou ao programa, que o faz sozinho e segue.
- Um resultado só é aceito quando o passo o tem, com o que precisa, e quando a prova dele se sustenta: um commit
  informado com arquivos sem commit não avança.
- Cada passo diz o que autoriza. Um facade pergunta antes de rodar um script: uma ação que o passo não autoriza é
  recusada, e o script não roda.
- O fluxo é obrigatório e sempre tentado primeiro, e nunca para o trabalho. A primeira recusa diz por quê e o que o passo
  espera; a mesma de novo naquele passo segue fora do fluxo, e o fluxo guarda uma nota disso. Entrar num passo o torna
  estrito de novo. Uma recusa cujo motivo muda a cada vez é progresso, e tem um limite próprio (`outside`, em
  `config.json`).
- Não há chave. O token de uma chamada nomeia o fluxo, não o passo: um antigo é aceito onde o fluxo está, e um de nenhum
  fluxo significa o fluxo aberto da sessão.
- Os scripts atrás do facade não sabem nada do fluxo e nunca mudam por ele: o fluxo é uma regra do workspace que os
  usa, não dos scripts.
- Um passo do programa que falha duas vezes é feito pela sessão, que dá o resultado dele.
- Os testes de uma mudança vêm como uma lista fechada, com o porquê de cada um rodar e de cada outro não: o que passou
  no mesmo conteúdo nunca roda de novo, em nenhum clone, e um teste que só compartilha um nome com o que mudou fica de
  fora.
- Depois que o contexto se perdeu, `where` devolve o passo atual, com tudo o que o fluxo guardou.
- Um fluxo pode não ter saída para fora (`"outside": false`): o merge não tem nenhuma, e as ações dele nunca saem em
  fluxo nenhum. Um resultado também pode não ter (`strict`): uma entrega que ninguém leu de volta.
- O que pertence a um workspace (abrir um clone, listar os testes, provar um commit) é um programa dado como entrada, as
  ações. A máquina não conhece caminho, comando nem regra de um lado.

O fluxo previne enganos, não um chamador hostil.

Como rodar: [./docs/guide/execution-flow.md](../../../../../components/scripts/docs/guide/execution-flow.md).

## O que contém

| Arquivo | O que é |
| --- | --- |
| `./execution-flow/execution-flow.py` | A entrada: o uso (`--help`), os argumentos, a resposta como texto ou JSON, os exit codes |
| `./execution-flow/flow-facade.py` | Roda um script, sem mudá-lo, só quando o passo atual o autoriza |
| `./execution-flow/flow-tests.py` | A lista de testes de uma mudança, a execução de um teste com o resultado guardado e se passaram; o `change-control`, que ele consulta, não muda |
| `./execution-flow/workspace-flow.py` | Os fluxos num workspace, por um comando curto |
| `./execution-flow/execution_flow/config.py` | Lê aquele arquivo |
| `./execution-flow/execution_flow/flow.py` | Lê um fluxo e nomeia o que há de errado: um estado nunca alcançado, um sem caminho até o fim |
| `./execution-flow/execution_flow/store.py` | As execuções em disco, um arquivo cada |
| `./execution-flow/execution_flow/machine.py` | A máquina de estados: start, done, again, check |
| `./execution-flow/execution_flow/outside.py` | O que segue fora do fluxo, e as notas disso |
| `./execution-flow/execution_flow/selection.py` | Quais testes têm a ver com uma mudança, a partir dos motivos que o change-control dá |
| `./execution-flow/execution_flow/tests_config.py` | Os testes que as linguagens e o projeto dão a um arquivo alterado |
| `./execution-flow/execution_flow/proof.py` | O que a execução de um teste diz: passed, barred, ou failed e por quê |
| `./execution-flow/execution_flow/projects.py` | As dependências, o lint e o build de um projeto, pelo tipo |
| `./execution-flow/execution_flow/test_runners.py` | Como um arquivo de teste de um projeto roda, quando só o projeto sabe |
| `./execution-flow/execution_flow/several.py` | As linhas que um passo recebe, várias delas num só valor também |
| `./execution-flow/execution_flow/ledger.py` | O que cada teste fez por último, sobre qual conteúdo, e o resultado dos erros postos em cada arquivo |
| `./execution-flow/execution_flow/side.py` | Um workspace, como o seu arquivo de lado o descreve |
| `./execution-flow/execution_flow/mutation.py`, `./execution-flow/mutation-run.mjs`, `mutation-jest.mjs`, `mutation-node.mjs`, `mutation-stop.mjs`, `mutation-ps.sh` | Os erros postos nas linhas que mudaram, e quais nenhum teste viu |
| `./execution-flow/execution_flow/request_actions.py`, `merge_actions.py`, `new_request_actions.py` | O que o programa faz sozinho, e o que um resultado tem de provar, em cada fluxo |
| `./execution-flow/execution_flow/tests_of.py` | Os testes dos clones de um trabalho |
| `./execution-flow/execution_flow/commit_message.py` | A mensagem de um commit contra o formato do workspace, antes de rodar |
| `./execution-flow/execution_flow/asks.py` | O que as palavras de um trabalho pedem além da mudança: testes, e algo para publicar ou fazer deploy, com a sua prova |
| `./execution-flow/execution_flow/contradictions.py` | As instruções de um pedido contra uma regra do workspace |
| `./execution-flow/execution_flow/next_request.py` | O próximo pedido: do mesmo projeto, senão do grupo dele |
| `./execution-flow/execution_flow/ending.py`, `./execution-flow/boards.json` | O fim de um fluxo: o nome da sessão, a telemetria e o closing board |
| `./execution-flow/execution_flow/hooks.py` | Os hooks de uma sessão |
| `./execution-flow/diff-proof.py` | Prova uma mudança sozinho: acha os testes dela, roda, diz o que falta decidir |
| `./execution-flow/tests-config.json` | Onde está o teste de um arquivo de cada linguagem, quais arquivos não precisam de nenhum, e o lint, o build e os testes de cada tipo de projeto |
| `./execution-flow/config.json` | Toda lista e limite do programa: os comandos que contam como teste, os que só leem, o que um commit pode rodar, os minutos antes de perguntar. Nenhuma lista é escrita no código |
| `./execution-flow/sides/` | O arquivo de lado de cada workspace |
| `./execution-flow/flows/request.json`, `merge.json`, `new-request.json` | O fluxo de cada skill |
| `./execution-flow/flows/rules.json` | As regras que um pedido pode contradizer |
| `./execution-flow/test-execution-flow.sh` | Os testes (`--tmp <dir>`, depois os nomes dos que rodar) |
| `./execution-flow/tests/cases.json` | As tabelas de casos dos testes |
| `./execution-flow/tests/simulation/` | Um workspace descartável para provar um fluxo com um agente sem contexto (`build.sh --help`), um sobre os scripts reais do produto (`build-workspace.sh --help`), as respostas erradas de sessões reais reencenadas sobre ele, que o fluxo tem de corrigir sozinho, sem nada por fora (`dead-ends.py --help`), e um terminal simulado, que roda uma sessão real e responde à caixa de pergunta e aos pedidos de permissão a partir de um JSON (`terminal.py --help`, `answers.json`) |

## Num workspace

`workspace-flow.py` roda os fluxos num workspace por um comando curto, que o workspace nomeia (`scripts/flow.sh`): o
arquivo de lado dele (`./sides/product.json`) diz onde as coisas estão e qual comando abre um clone, e nada mais aqui
diz. O produto guarda o resto: `workspace/scripts/flow.sh`, os hooks em `workspace/rules/agents/settings.json`, o que
uma sessão pode rodar em `workspace/scripts/setup-claude.sh` e as skills curtas de `workspace/rules/skills/`, que dizem
como seguir um fluxo e não têm passo nenhum. Os hooks (`./execution_flow/hooks.py`) iniciam o fluxo quando a pessoa
digita o comando, trazem o passo de volta depois que o contexto se perdeu, seguram o fim do turno num passo não
concluído e recusam, uma vez em cada passo, um arquivo, um commit ou um teste que o passo não autoriza. Os arquivos do
fluxo podem ser lidos, como o log de um teste, e só o programa dele os escreve. Também recusam um `sleep` acima de 30
segundos e deixam o turno terminar enquanto um agente ou um comando trabalha em segundo plano: o Claude Code chama a
sessão de volta quando termina. Um hook que falha não tem opinião: nunca trava o trabalho.

- `/request`: pelo nome (com os passos, a revisão e o registro de cada um), por um arquivo ou por um texto, que não
  ganha entrada no índice até o merge.
- Do início ao board, o `/request` pergunta à pessoa só o que cabe a ela decidir. Um pedido em andamento é retomado, e a
  pessoa só é consultada quando quer que ele comece de novo, ou quando um fluxo de outra sessão trabalhou nele nas
  últimas horas (`resume`). Um passo acima do seu limite de visitas vai para a sessão (`stuck`): outra causa, ou seguir
  com o que falta nomeado como não provado. O merge lista isso de novo, e não entra nada sem isso.
- `/merge`: um trabalho por vez pelo gate do workspace. Não tem saída para fora, e nenhum teste roda de novo: o gate
  pergunta se sobra algo a rodar naquele conteúdo.
- `/new-request`: escreve e nunca roda. O que contradiz uma regra (`./flows/rules.json`), nas palavras da pessoa ou no
  pedido, é perguntado: seguir a regra, ou mantê-lo de propósito, escrito no pedido. `/request` pergunta o mesmo antes
  de abrir o clone de um pedido escrito antes daquele check. O que um passo deixou registrado não é instrução.
- Um commit roda só pelo comando do seu passo, que não aceita nada além de `git add` e `git commit`, com os hooks deles,
  e recusa uma mensagem fora do formato do workspace antes de o commit existir: depois de enviado, ele fica no
  histórico.
- Um teste que uma proteção impediu de rodar (um hook, um guard, uma permissão) é `barred`, nunca failed: a sessão o
  nomeia com a linha que o diz, e o programa confere essa linha no que o teste imprimiu. Em `/request` o trabalho segue
  sem prova dele nem do que espera por ele, e ninguém é consultado: os erros postos no código ainda rodam, com os testes
  que sobram. No merge a pessoa decide: com o sim dela (`allowed`, só para um teste mostrado como barred), o próprio
  fluxo roda esse teste só pelo registro de execução, e ele conta como qualquer outro; nada entra sem isso. O que espera
  por ele (um build, para o install) nunca começou, então ninguém pede que passe, e a pessoa vê o nome. Uma execução da
  pessoa num terminal só conta por `test <token> "<the test>"`, que a registra.
- Uma chamada prova uma mudança: `prove <token>`, sobre `diff-proof.py`, que também roda sozinho. Ele acha os testes,
  roda cada um ainda não provado neste conteúdo, guarda o resultado e responde o passo sozinho: a sessão lê só o que
  falhou, e por quê.
- Antes dos testes vêm as dependências que não existem ou estão velhas (`npm ci`, a partir do lock), o lint dos arquivos
  que mudaram e o build do projeto deles. O lint volta com os testes, numa única resposta; sem build, nenhum teste
  começa. O build de um teste que vai rodar sempre roda, já que o teste precisa do que ele gera naquele clone; um que
  escreve um arquivo do repositório roda de novo sobre o que escreveu. Uma linha do changelog, ou um documento, não
  rebuilda nada (`notBuilt`).
- O tipo de um projeto é conhecido pelo manifesto, e `tests-config.json` tem os comandos (`kinds`): `package.json` (npm,
  eslint, prettier, tsc, `ng test`, vitest, jest, o runner do Node), `*.sln` e `*.csproj`, `go.mod`, `pyproject.toml`.
  Só o projeto sabe com o que os roda, o seu script ou contêiner: uma linha por ferramenta (`tools`,
  `"node": "bash scripts/node.sh --dir {root}"`), perguntada uma vez, como um runner.
- Cada passo de um pedido, e um merge, também pergunta se os testes valem alguma coisa. Depois que passam, a mesma
  chamada põe pequenos erros nas linhas do código que mudaram (num pedido, desde a base do passo), um de cada vez
  (Stryker, numa pasta que o git ignora, nunca uma dependência do projeto), e roda os testes daqueles arquivos. Com
  vitest, jest e .NET, cada erro roda só os testes que alcançam a linha dele; com o runner do Node, `ng test`, ou um
  teste que inicia o código em outro processo, nada diz quais o fazem, e todos os testes do arquivo rodam. O mesmo
  acontece quando o runner que o Stryker tem para vitest ou jest não entrega relatório, como com um teste jest que tem
  um ambiente próprio, ou um jest que tem `projects`. Nos dois casos ele para no primeiro teste que falha, menos no jest
  e no Karma (ver abaixo). Cada linha de teste diz como (`tests-config.json`, o seu `mutation`). `config.json` diz quem
  o pede (`mutation`, `by`), nunca a sessão. Um erro com o qual nenhum teste falha sobreviveu, e o passo não é
  commitado, nem o trabalho entra, enquanto um está sem resposta: um teste melhor, provado quando os erros são postos de
  novo, ou por que não importa, o que o reviewer julga (o do passo; o do merge, para um pedido sem passos) e nunca é
  perguntado de novo. Num pedido, o tempo deles fica fora dos 15 minutos depois dos quais a pessoa é consultada
  (`mutation`, `outOfTheTime`): rodam por último, em segundo plano. Não há nota a alcançar: alguns erros não mudam nada
  que alguém possa ver. O gate também o pede. Uma ferramenta que quebra, ou que não pôde ser preparada, não trava
  trabalho, e isso é dito, no merge também. O resultado é guardado por arquivo, com os testes dele e as linhas que
  receberam erros: vale enquanto eles mantêm o conteúdo, só para aquelas linhas. Assim, um merge põe erros só nos
  arquivos sem resultado para cada linha alterada desde a base dele, em todas essas linhas, e nunca de novo num arquivo
  só porque outro mudou.
- Uma execução que não acha teste para rodar não prova nada: é uma falha, qualquer que seja o exit code.
- O teste de um arquivo é achado nesta ordem: onde a linguagem dele diz que está (`tests-config.json`), os que o
  change-control nomeia, os que o usam ou, sem nenhum, os dos arquivos que o usam, um nível só. O projeto acrescenta o
  que sai do padrão em `custom/tests-config.json`: como um arquivo de teste de uma pasta roda (`runners`), os testes de
  uma regra de uma pasta inteira (`paths`, uma linha que termina em `/`; um comando que recebe os arquivos, `{files}`,
  prova cada um, como um check no navegador dos exemplos que mudaram), uma linguagem própria, e o que não precisa de
  teste (`none`).
- Um teste que monta o nome de um arquivo (`identity-${id}.css`, `styles/*.css`) é achado pelas partes que ele escreve.
  Um arquivo alterado de uma linguagem que pode ter teste e não precisa de nenhum (uma folha de estilo), que nenhum
  teste nomeia, é dito na lista: um teste que só lê o que o build faz dele não nomeia nada, e é pedido, ou ganha uma
  linha do projeto.
- O que as palavras da pessoa pedem além da mudança é achado pelo programa e nomeado pela sessão, cada um com as
  palavras dela: um teste, ou algo para publicar ou fazer deploy. É procurado no passo do pedido (no último passo dele,
  também no que não está em passo nenhum), nas instruções depois do nome dele, num texto digitado e no que a pessoa
  digita enquanto o fluxo está aberto (`./execution_flow/asks.py`, os padrões em `./config.json`, `asks`).
- Um teste pedido entra na lista mesmo sem código alterado, inteiro, e roda de novo depois de qualquer mudança no
  repositório. É um arquivo que existe, ou um comando que só roda testes: nada além disso roda sem pedir permissão.
- Uma publicação ou um deploy pedido, de qualquer tipo, vem no fim, a partir do commit que os testes provaram, nunca
  como um tipo de passo. A sessão roda o comando do projeto, sob a permissão da pessoa, como sempre. A prova é a
  leitura de volta: um comando do registro de execução, rodado depois que o passo começou, naquele commit, que imprimiu
  o que o mostra lá. Sem ela, o passo nunca é registrado como concluído: a pessoa tenta de novo, diz que viu lá, desiste
  com as próprias palavras, ou deixa o passo aberto para outro dia.
- Um passo só fecha quando a sua seção diz que cada critério que ele cobre está provado; um que não está vai para a
  pessoa.
- Um arquivo alterado que nada disso alcança é `not_tested`, e para a prova: a única coisa sobre testes que a sessão
  decide. Ela escreve o teste, nomeia um que existe (nunca um comando) ou diz por que o arquivo não precisa de nenhum. A
  resposta vale para o trabalho na hora, entra em `custom/tests-config.json` pelo merge e nunca é perguntada de novo.
- Um runner é perguntado uma vez à sessão do mesmo jeito, conferido para nomear um arquivo e nunca a suíte, e para não
  precisar de shell, já que roda sem nenhum (`shell` em `config.json`): `$PWD`, `$(id -u)`, `~/` e `&&` são recusados
  com a forma de escrevê-los. Um que esteja errado mesmo assim aparece quando um teste falha: `runner-wrong` na
  correção, aceito só quando uma linha do projeto fez aquele teste, pede outro comando da mesma pasta ou ferramenta, e
  os testes rodam de novo.
- Onde um passo recebe várias linhas `<x> => <y>` (`proofs`, `runner`, `answers`, `asked`, `delivered`), o mesmo `--set`
  vem uma vez para cada linha, ou um valor contém uma linha cada.
- Uma falha do próprio fluxo (um arquivo que ele não consegue escrever) diz isso, e nunca é uma a corrigir no projeto.
- Um passo começa, um passo termina e um merge traz a base só sobre o que está commitado. Um arquivo deixado solto vai
  para a sessão, pelo nome: ela o commita, ou o escreve de volta, em `settle-clone`, e o fluxo continua; no fim de um
  passo, ele volta para os testes, o commit e a revisão. O que é commitado assim pertence ao passo que começa: os testes
  dele são listados, a partir da branch em que o trabalho entra. Um passo já começado é retomado com o trabalho dele
  aberto.
- O registro de um passo olha só para o arquivo do pedido: o que outras sessões têm aberto em `custom/` é delas. Os
  comandos que movem um pedido deixam aquela pasta como está enquanto algo está aberto nela, então o fluxo a traz para o
  seu remoto antes de ler qual passo vem a seguir, o que falta, e se um merge pode começar.
- O que o change-control acha errado num arquivo alterado (um link morto, um JSON que não dá para ler) vai para a
  correção antes de qualquer teste.
- Quem revisa lê a mudança com `diff <token>`, que só lê: nenhum `git` precisa ser permitido para isso.
- Um fluxo termina com um board que abre com um resumo para a pessoa: o que foi pedido, o que foi feito na sessão e o
  que muda para quem usa. O programa dá os commits do trabalho e o que os outros fluxos da sessão fizeram, então o
  resumo não depende do contexto; uma linha sem nada a dizer fica de fora (`./boards.json`).
- Onde não se pôde pôr erro no código (uma linguagem sem ferramenta aqui), um agente sem contexto lê se os testes
  protegem as regras. É um passo próprio: um blocker dele é corrigido, ou vai para a pessoa, e a revisão nunca começa
  por cima dele.
- O próximo pedido oferecido é do mesmo projeto, senão do grupo dele, `project-groups.json` na camada custom
  (`{"billing": ["billing-api", "billing-web"]}`), nunca de outro assunto.

## Ainda não atendido

- A manutenção não tem arquivo de lado: `/caw-request`, `/caw-merge` e `/caw-new-request` seguem o texto do produto
  (`procedure.md`, ao lado de cada skill) à mão.
- O relatório de operação do log de uso não é escrito por um fluxo. Vários trabalhos entram um depois do outro, nunca ao
  mesmo tempo.
- O que um texto pede é achado pelas suas palavras: um teste ou uma publicação ditos com outras palavras que não as de
  `config.json` são de quem lê o pedido, que os acrescenta na implementação. Se a linha lida de volta é a certa ninguém
  julga, só que um comando a imprimiu.
- Um pedido dado pelo caminho não é comparado com as regras.
- A manutenção não tem arquivo de lado: o comando dela muda com `aiwp-cmds-switch`.
- `/promote`, `/bugfix` e as outras skills não têm fluxo.
- `/merge` pega os trabalhos um depois do outro, sem subagente por trabalho; um fix de `qa` ou `main` não é dele.
- `flow-tests.py` só conhece os passes feitos por ele: um teste provado antes de ele estar em uso roda mais uma vez. O
  tempo de um teste que ele nunca rodou conta como zero nos 15 minutos.
- Uma suíte (um script que roda uma pasta de testes, ou que recebe os nomes dos casos) é recusada sem nome depois, mas
  nada diz se um nome dado contém todo caso do que mudou.
- Um teste rodado só com alguns casos conta como passado, com esses nomes guardados ao lado: nada diz ainda se eram os
  certos.
- Os erros só são postos em projetos Node e .NET, cujas ferramentas estão em `tests-config.json` (`mutation`); um arquivo
  alterado de outra linguagem é dito, sem erro posto nele. Uma mudança só de um teste não põe nenhum: nenhuma linha do
  código mudou.
- O resultado de um arquivo conhece só os testes daquele arquivo, os que a lista lhe dá: um erro que só o teste de outro
  arquivo viu continua visto quando aquele teste muda.
- O jest, rodado pelo Stryker, não consegue parar no primeiro teste que falha: cada erro roda todo teste que alcança a
  linha dele. O `ng test` com Karma também não: cada erro roda todo teste do arquivo.
- Um teste que inicia o código em outro processo é conhecido pelo próprio texto e pelo dos arquivos que ele importa por
  um caminho relativo, um nível só (`apart`): um que o faz mais longe, ou um arquivo que se inicia ali e é o único que
  mudou, deixa erros que nenhum teste parece ver.
- Arquivos de teste que rodam ao mesmo tempo que o que falha podem terminar antes de a parada os alcançar.
- Nada prova que o runner dado para um projeto está certo antes de um teste rodar por ele.
- Um comando pedido ou uma linha de `proofs` que está errado só recebe acréscimos, nunca é substituído.
- Um passe é retido pelos arquivos que fizeram o teste rodar e pelo próprio teste. Uma mudança numa dependência mais
  funda, a duas chamadas, não é vista: o change-control também não a nomeia.
- Os testes de uma pasta que já existiam antes da configuração só estão nela quando alguém escreve a linha deles: nada
  os acha, já que não nomeiam arquivo.
- Um teste achado pelo uso é um que importa ou nomeia o arquivo: pode não alcançar a linha que mudou. No máximo três
  rodam para cada arquivo, os mais próximos. Um teste que entra por uma rota da aplicação não nomeia arquivo: é
  perguntado uma vez.
- Os hooks leem a linha de comando: um arquivo alterado por um comando shell (`sed -i`, um redirecionamento) fora do seu
  passo não é visto. Uma contradição dita com outras palavras que não as de `rules.json` é de quem lê o pedido.
