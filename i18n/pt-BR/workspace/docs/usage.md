<!-- source: workspace/docs/usage.md sha256:ac2b67e0279dbcd581203288edef6c5ac69a88d866b9e6ab3a09903ade3867d1 -->

# Usando o workspace

Guia de uso do dia a dia. O desenho e os motivos estão em [overview.md](overview.md) e na [decisão 0001](../../../../workspace/docs/decisions/0001-base-design.md).

- [A ideia em uma frase](#a-ideia-em-uma-frase)
- [Antes da primeira sessão](#antes-da-primeira-sessão)
- [Abrir uma sessão](#abrir-uma-sessão)
- [O registro e a atualização](#o-registro-e-a-atualização)
- [Fazer um pedido](#fazer-um-pedido)
- [Onde o trabalho acontece](#onde-o-trabalho-acontece)
- [Ondas: checkpoint, merge e retomada](#ondas-checkpoint-merge-e-retomada)
- [O que o Claude pergunta a você](#o-que-o-claude-pergunta-a-você)
- [Comandos](#comandos)
- [Revisão](#revisão)
- [Testes que um humano faria à mão](#testes-que-um-humano-faria-à-mão)
- [Projetos](#projetos)
- [Várias sessões ao mesmo tempo](#várias-sessões-ao-mesmo-tempo)
- [Validar](#validar)
- [Mudar o próprio workspace](#mudar-o-próprio-workspace)
- [Quando algo dá errado](#quando-algo-dá-errado)
- [Onde está cada coisa](#onde-está-cada-coisa)

## A ideia em uma frase

Você diz **o que** quer; o Claude decide **como** e faz num clone isolado, onde tudo é livre. A verificação pesada e as perguntas ficam num lugar só: o gate que leva o trabalho para a base.

## Antes da primeira sessão

Uma vez por workspace:

| Passo | Comando |
| --- | --- |
| Criar o workspace: o core somente leitura, a camada custom em `custom/` e a pasta `.claude/` | o instalador faz isso (pergunta a pasta); outro: `aiwp new <folder>` (pergunta a URL do repositório da camada custom, ou `--custom <url>`; uma resposta vazia cria um local) |
| Conferir o Docker, usado pelas validações | `docker info` |
| Criar o `.env` preenchido das ferramentas de validação, `custom/env/docker.env` | `/local-env docker`, numa sessão; depois preencha os valores num editor |
| Opcional, mas a única forma de medir as sessões: subir a stack de observabilidade (um Grafana local) | `/run-tools`, numa sessão, marcando Observability; depois o README dela liga a telemetria do Claude Code |

Daí em diante a `.claude/` se mantém atualizada sozinha: um hook de início de sessão roda o `setup-claude.sh`.

Para remover um workspace, devolva antes a permissão de escrita, já que o core é só leitura: `chmod -R u+w <folder> && rm -rf <folder>`. Faça push do `custom/` e dos seus projetos antes: eles vão junto.

## Abrir uma sessão

```bash
cd <workspace> && aiwp
```

O `aiwp` confere se há release nova (no máximo uma vez por dia, limite de 5 s; offline ele segue em frente) e, quando há, imprime "A new workspace version X was detected (this workspace: Y). Run `aiwp update` to update; opening this workspace on Y." Depois roda o `setup-claude.sh` e inicia o `claude` na versão atual, com os argumentos que você passar depois de `--` (`aiwp -- --resume`). Abrir nunca atualiza. Depois de uma atualização interrompida, ele se recusa a abrir até que `aiwp repair` (ou `aiwp update`) restaure o workspace. O `claude` sozinho também abre o workspace: quando existe uma release nova, o início da sessão avisa, e o Claude diz para você fechar a sessão e rodar `aiwp update` num terminal.

**Nunca dentro de uma sessão.** De uma sessão do Claude Code (a ferramenta Bash dela, um hook) o `aiwp` recusa `update`, `rollback`, `repair`, `forget`, a abertura e um `new` sobre uma pasta registrada, e o `guard-bash` também os nega: eles mudam as regras da sessão aberta ou iniciam o `claude` dentro dela. `aiwp list`, `check`, `network`, `docker-fix`, `version` e `--help` funcionam em qualquer lugar. Um comando desconhecido é erro de uso; os argumentos para o `claude` vão depois de `--`.

- **Os componentes:** o `scripts/aiwp-cmds.sh` roda os programas de `scripts/components/`, encontrados por meio de `AIWP_COMPONENTS`. Uma sessão a recebe do `env` de `.claude/settings.json`, que o `setup-claude.sh` escreve; no seu próprio terminal, exporte-a antes de rodar o script (`export AIWP_COMPONENTS=<workspace>/scripts/components`), senão ele recusa, nomeando a variável.
- **Sempre na raiz do workspace**, mesmo para trabalhar num projeto: é ali que o `AGENTS.md`, as regras e os hooks valem.
- **Uma sessão por pedido.** Terminado o assunto, use `/clear` ou abra outra sessão. Uma sessão longa fica cara: cada passo lê o contexto inteiro de novo.
- **Effort:** `medium` serve para o trabalho de escopo claro. Suba para `high` com `/effort high` quando a mudança mexe em hook, permissão, merge ou segurança, ou para depurar uma falha difícil. Para um único passo difícil, escreva `ultrathink` no prompt.
- **Nome da sessão:** a lista de sessões (`/resume`) mostra a qual workspace e a qual pedido cada sessão pertence, e onde o pedido está. A primeira parte é a tag do workspace, `<tag>` abaixo ("Tag" abaixo; sem tag os nomes são os mesmos sem ela: `ai-workspace-01`, `rq-<words>`, `ai-workspace-release-<...>`). Uma sessão nova é `ai-<tag>-01`, `ai-<tag>-02`... (um a mais que a sessão aberta de maior número com a mesma tag, pelo nome que a lista de sessões mostra, `ai-<tag>-01` quando não há nenhuma; depois de `/clear`, no primeiro prompt). `/request <file>` a nomeia `<tag>-rq-<words>` pela linha `**Session:** rq-<a>-<b> | rq-<c>-<d>` do pedido, a primeira sugestão que nenhuma sessão aberta usa, senão a segunda (sem essa linha: as primeiras palavras do nome do arquivo; `/request <text>`, um pedido digitado sem arquivo, e `/bugfix qa|main <description>`: um nome provisório pelas primeiras palavras do texto, que o Claude troca em seguida por um resumo funcional do trabalho, de duas a quatro palavras no seu idioma, como `atualizar-indice-reqs`); ambas ocupadas: o Claude pede a você um nome novo. O quadro de fechamento a torna `<tag>-rq-done-<words>`, o merge na `developer` `<tag>-rq-closed-<words>`; `/promote qa|main <project>...` é `ai-<tag>-release-<the first project>` (sem projeto, `ai-<tag>-release-<qa|main>`), depois `ai-<tag>-closed-release-<...>`, e `/bugfix qa|main <description>` `<tag>-fix-<words>`, `<tag>-fix-done-<words>`, `<tag>-fix-closed-<words>`; o primeiro salvamento do `/draft-prompt` a nomeia `<tag>-plan-<words>` e o do `/new-request` `<tag>-new-rq-<words>` (as palavras do slug do arquivo; digitar qualquer um dos comandos não nomeia nada), e o `/merge` do clone deles, na sessão que escreveu ali, `<tag>-plan-closed-<words>` ou `<tag>-new-rq-closed-<words>`; o `/merge` não recebe parâmetro e, fora isso, mantém o nome que a sessão tem. Um nome que outra sessão aberta já usa nunca é dado: um nome final usado por uma sessão terminada que você deixou aberta primeiro pede que você a feche ou use o sufixo `02`. `/rename-workspace <text>` dá à sessão o nome `<tag>-rq-<text>`; o `/rename` do Claude Code funciona como sempre, até a próxima dessas trocas. Um nome que uma skill dá muda em alguns segundos, sem mensagem sua: o Claude lança um pequeno subagente em segundo plano, cujo fim dispara o hook.
- **Tag:** de 3 a 5 caracteres que dizem, no nome de toda sessão, a qual workspace ela pertence, para que as abas de dois workspaces nunca se confundam: primeiro uma letra minúscula, depois letras minúsculas ou dígitos (`acmep`, `games`), diferente em cada workspace da máquina. O `aiwp new` a pede, com uma sugestão a partir do nome da pasta (`ai-workspace-games` dá `games`), e o `aiwp update` pede uma vez a um workspace que não tem nenhuma. É a única linha de `.claude/workspace-tag`, só no seu workspace: edite-a para mudar a tag, e os nomes dados depois levam a nova.
- **Idioma:** o Claude responde no seu idioma preferido de comunicação, o que o `aiwp new` perguntou quando criou o workspace, mesmo quando roda um arquivo de pedido escrito em inglês. É a configuração `language` do Claude Code em `.claude/settings.local.json` do workspace (por exemplo `"language": "portuguese"`); o `aiwp update` nunca muda esse arquivo. Sem nenhuma definida ali nem no seu `~/.claude/settings.json`, o Claude responde no idioma em que você escreve. Para definir ou mudar depois, edite essa chave. Tudo o que o Claude mostra a você é nesse idioma: planos, pedidos, documentos, regras, resumos e quadros. Código e configuração são mostrados exatamente como são; comentários e docstrings mostrados para leitura ficam no seu idioma; um bloco para copiar num arquivo, um diff, um patch, uma mensagem de erro ou a saída de um comando é mostrado ao pé da letra e explicado em volta. Um plano (`custom/plans/`) é salvo no seu idioma; um pedido é salvo em inglês, inclusive os títulos e os rótulos em negrito.

## O registro e a atualização

A pasta de dados mantém o `workspaces.json`, com todo workspace instalado (caminho, versão, criado, atualizado). O `aiwp new` registra um workspace, e a primeira execução do `aiwp` num que não está registrado o adiciona.

Toda versão que o `aiwp` mostra, na instalação, em `list`, `update` e `version`, e a linha `Workspace version: X.` no início da sessão, é a versão exata do que está instalado: de uma tag de release ou candidata, essa tag (`0.2.0`, `0.2.0-rc.1`); da `developer` ou de qualquer outro ref, a tag mais nova alcançável, os commits depois dela e o commit (`0.2.0-rc.1+12.9cca36d`). O `aiwp version` também nomeia o ref e o commit de onde veio; `bash scripts/aiwp.sh version --exact` imprime só a versão, para um script.

| Comando | Faz |
| --- | --- |
| `aiwp list` | Cada workspace registrado com a sua versão exata e o estado: atualizado, atualização disponível (X), core alterado, pasta ausente, fixado em X, parado no meio |
| `aiwp forget <folder>` | Tira a entrada (de uma pasta que sumiu, ou que você não atualiza mais); nunca toca na pasta |
| `aiwp update` | Lista os workspaces registrados (número, versão, estado, caminho) e pergunta `[1] Update all` (o padrão), `[2] Choose which` (números) ou `[3] Cancel` |
| `aiwp update <folder>` | Atualiza só aquele workspace, sem perguntar |
| `aiwp update --all` | Atualiza todos os workspaces registrados, sem perguntar |
| `aiwp docker-fix` | Registra o pedido que move os seus contêineres gerais do antigo `custom/my-docker/` para `custom/my-dockers/` ("Contêineres gerais") |

A atualização só acontece por comando, num terminal, sem sessão aberta. O `aiwp update` leva a pasta de dados à release mais nova uma vez, depois atualiza cada workspace escolhido: confere-o contra o seu manifest, faz backup do que substitui em `.aiwp/backup/<version>/`, escreve um diário, troca os arquivos por rename e mostra o changelog. O core inclui `scripts/components/`, só leitura como o resto. Um workspace em que uma promoção direta do `custom/` pelo comando substituído (`/promote main custom`) parou no meio não é atualizado, e a execução avisa: termine essa promoção com a release instalada, depois atualize. Um workspace cujo core foi alterado ou cuja pasta está ausente é pulado e relatado, e os outros seguem; uma tabela de resumo encerra a execução. Uma atualização a partir de uma versão que guardava o trabalho em `tmp/` move o antigo `tmp/work/merges/` para `.work/merges/`, o resto de `tmp/work/` para `.work/clones/`, `tmp/worktrees/`, `tmp/request.md`, `tmp/normalize/` e `tmp/deploy/` para os mesmos nomes em `.work/`, `tmp/custom-repos/undone/` para `.work/undone-repos/`, `tmp/playground/` para `.work/playgrounds/` e `tmp/flow/` para `.work/release-tests/` (`scripts/work-folder.py`), mantendo funcionando os hooks dos clones e os worktrees; uma stack final implantada a partir da `main` ou um playground rodando dali é nomeado numa linha `attention:`: reimplante-a com `/docker-deploy`, ou pare e inicie o playground de novo. Daí em diante `tmp/` pode ser apagado a qualquer momento, mesmo com algo em execução. Cada atualização também adota uma vez o git flow sem `qa` na sua camada custom: `developer` criada a partir da `main` em `custom/` e em cada repositório de um tipo (`custom/pocs`, `custom/tools`; enviada quando há remoto), o checkout do `custom/` movido para `developer`, e `.work/custom-main/`, a cópia só leitura da `main` do `custom/` de onde as suas stacks de contêineres iniciam, refeita (`bash scripts/custom-repos.sh adopt`). Com o `custom/` na `developer`, ele primeiro leva as suas POCs e ferramentas a um repositório por tipo (`bash scripts/custom-repos.sh apply`): as que o `custom/` ainda rastreia e as que um core antigo transformou em repositórios próprios, cada uma com todo o seu histórico, as tags renomeadas para `<item>/<tag>`, a `main` guardando cada uma na própria `main` e a `developer` o seu trabalho não lançado. Um repositório antigo nunca é apagado: o `.git` dele é guardado em `.work/item-repos/` com o remoto, que não recebe nada, com o que não é trazido (as outras branches, o stash, as notes, a versão staged de um arquivo) nomeado, cada um com o comando que o mostra; uma linha `kept:` diz o que ele ainda guarda que não está em outro lugar e dá o comando que o remove quando você não precisar mais, com o pequeno mapa de commits antigos para novos mantido para os pedidos registrados nele. Cada passo vai para o diário: uma atualização que para é concluída ou desfeita pela próxima. O que ela não consegue fazer (um push que falhou, mudanças não commitadas no `custom/`, mudanças staged do `custom/` sob `pocs/` ou `tools/`, um repositório antigo com outra branch em checkout ou com um worktree vinculado) é um aviso com o comando a rodar, e a próxima atualização tenta de novo.

- **Workspaces fixados** (depois de `aiwp rollback`) são deixados como estão por `--all` e por Update all; escolher um pelo número ou pela pasta o atualiza e remove a fixação.
- **Sem terminal:** `--all` ou uma pasta é obrigatório; senão é erro de uso (exit 2).
- **Um `claude` em execução:** antes de trocar um workspace em que há um processo `claude` rodando (a pasta atual dentro do workspace), ele nomeia o pid e pergunta. Com `--all` ele pula esse workspace a menos que você acrescente `--force`.
- **Exit code 1** quando um workspace foi pulado por core alterado, um `claude` em execução ou um erro.

## Fazer um pedido

**Um pedido simples:** escreva em palavras.

```text
corrige o link quebrado no README do my-project
```

**Um pedido funcional (uma funcionalidade, um sistema):** o formulário é `templates/request.md`. Os títulos e os rótulos em negrito ficam em inglês; o conteúdo, no seu idioma. Há duas formas de preenchê-lo.

| Forma | Como |
| --- | --- |
| De um texto solto, organizado primeiro | `/draft-prompt <text or file>` transforma um texto ditado ou apressado num plano no seu idioma (contexto, instruções, orientação final com as lacunas como perguntas), salvo em `custom/plans/planning/` com a criticidade e a prioridade no índice; `/new-request <plan name or file>` depois escreve o pedido, avaliando o plano, pesquisando-o e propondo melhorias numeradas, cada uma no pedido só se você aceitar |
| De ideias soltas | `/new-request I want a monthly report of...`; o Claude organiza o texto primeiro (nenhum plano salvo), pergunta só o que bloqueia, marca o resto como "decisão assumida" e salva em `custom/requests/to-do/`, com a sua entrada no índice |
| Você mesmo | copie `templates/request.md` para `.work/request.md` e preencha |

Depois, `/request <name>` pergunta ao índice do `custom/` onde o pedido está e o roda a partir do primeiro passo não feito; `/request` sozinho lê `.work/request.md`.

- Os pedidos do `/new-request` ficam em `custom/requests/`, dentro da camada custom, um repositório git próprio: o histórico dos pedidos é versionado ali.
- Os pedidos e planos do `custom/` são indexados: `custom/requests/`, `custom/plans/` e `custom/archive/` guardam cada um um `index.json`, escrito apenas por `scripts/index.py` (`bash scripts/aiwp-cmds.sh index <command>`), com o status de cada item, o projeto (`focus`), a criticidade, a prioridade, a ordem (`round`, os pedidos `required` ou `suggested` depois dos quais ele vem, os com que não pode rodar) e o modelo, o effort e o status de cada passo. O Claude pergunta ao script e lê só o arquivo que ele devolve; os `.md` guardam o conteúdo, sem linha de status, e os `README.md` das pastas não têm tabela (`rules/index.md`).
- Um pedido passa por estas pastas: `custom/requests/to-do/` enquanto pendente (`ready`, ou uma ideia com decisões em aberto); `custom/requests/doing/` desde o momento em que o `/request` abre o seu clone até o `/merge` (nenhuma lista nem quadro de fechamento o oferece de novo, e rodá-lo outra vez pergunta se retoma ou recomeça; `bash scripts/aiwp-cmds.sh close <work> --discard` o devolve para `to-do/`, e `status` marca como `stale` um que nenhum trabalho aberto registra); `custom/requests/dev/` depois que o `/merge` o levou para a `developer`, com um bloco "Execution" do que foi feito e, por repositório, o commit que o gate julgou; `custom/requests/qa/` depois que o `/promote qa` levou o código para `qa` em todo repositório que ele toca; `custom/requests/main/` depois que o `/promote main` o levou para produção, após validá-lo contra o código. Um pedido só do `custom/` (as suas POCs, ferramentas, o próprio `custom/`), que não tem `qa`, vai de `dev/` direto para `main/` com `/promote main <target>`. Uma mudança digitada na conversa, sem arquivo de pedido, é feita na hora a partir de um rascunho curto em `.work/requests/`, sem entrada no índice: o `/merge` a registra, já entregue, em `custom/requests/dev/`. Um pedido está em andamento enquanto a `developer` do `custom/` ou qualquer branch de trabalho do seu remoto o mantém em `doing`: nenhuma lista, painel ou outra sessão o oferece. Cada movimento é feito pelo script do índice, o arquivo e a sua entrada juntos, num clone temporário do `custom/`, conferido para conter só aquele movimento e enviado à `developer` do `custom/` na hora (um push de outra sessão nesse meio tempo é mesclado pelo merge driver do próprio índice, sem pergunta; um movimento que outra sessão fez do mesmo pedido o recusa); o checkout do `custom/` não recebe commit e só avança em fast-forward quando não tem nada não commitado; uma promoção move os seus pedidos logo depois da publicação, e um com um repositório ainda não promovido espera (`bash scripts/aiwp-cmds.sh index show <name>` o nomeia, com a tag de cada repositório lida do git). Uma ideia é um pedido em `to-do` com `ready` falso; não há backlog.
- O `/request` retoma um pedido no primeiro passo não feito e registra o início e o fim de cada passo, e cada aumento de effort, com o seu tempo; ele recusa um pedido com `ready` falso; um cujo predecessor `required` ainda está pendente, ou cujo pedido `notWith` está em `doing`, ele pergunta a você antes, nomeando cada um (`Wait`, recomendado, ou `Start anyway`, que ele registra com o início), e roda um fora da ordem `suggested` com um aviso de uma linha. `/request --status` mostra o que esta sessão está fazendo: os passos, o percentual do effort feito (pesos `low` 1, `medium` 2, `high` 3), o tempo corrido e uma previsão a partir dos passos já feitos ("no basis yet" antes do primeiro), cada dado dizendo de onde vem. `/new-request --status` mostra o painel de pendências, só leitura, como tabelas Markdown no seu idioma com um semáforo por linha (🔵 rodando, 🔴 alta, 🟡 média, 🟢 baixa, ⚪ sem criticidade), só os itens pendentes: por grupo de `custom/groups.json` (cada plano e pedido tem o seu `subject`; sem arquivo de grupos, por projeto), os pedidos em execução e os livres para rodar, depois os bloqueados com o que falta decidir e por quem e os planos ainda sem pedido; cada um com a sua criticidade (`*` quando inferida, `—` para backlog), depois as decisões esperando você, as sessões que não rodam mais com os comandos para retomá-las ou encerrá-las, e por último o próximo pedido a rodar e o plano a transformar em pedido; `--open` mostra o mesmo painel; `--doing` (com a branch, o clone, o passo atual e o percentual), `--done` (`dev`, `qa` e `main`, com a tag de cada repositório) e `--archive <days>` uma tabela por status. Um pedido em execução nunca é oferecido para rodar: ele é nomeado `<name> running: session <session>, step <step>, branch <branch>`.
- `/request --drop <name> [reason] [--by <name>]` e `/draft-prompt --drop <name> ...` abandonam um pedido pendente ou um plano ainda em planejamento para `custom/archive/dropped/`, sem perguntar nada: um commit do movimento, depois um do motivo e do substituto (as referências ao item abandonado passam para ele), enviados à `developer` do `custom/` na hora. Um pedido cujo clone está aberto, ou já mesclado, e um plano já promovido são recusados. `/archive [--plans | --requests] [--days N]` move os pedidos em produção e os planos promovidos há mais de N dias (padrão 7) para `custom/archive/` num commit, enviado do mesmo jeito, só quando você pede; nada no archive é lido a menos que você peça.
- Os planos do `/draft-prompt` ficam em `custom/plans/planning/`, sem linha de status: o índice guarda a criticidade de cada um (`high`: uma falha de segurança ou de dados, um fluxo quebrado que bloqueia o uso diário, ou algo que outro item pendente espera; `medium`: uma melhoria real de um fluxo usado com frequência; `low`: higiene, conveniência, nomes), a prioridade (proposta igual à criticidade) e o status (`planning`, depois `promoted` com o nome do pedido). O resumo na tela diz para onde o novo plano foi e por quê. `/draft-prompt screen <text>` não salva nada: imprime o plano inteiro, pronto para copiar. Um pedido claro de uma ou duas linhas ainda ganha o seu plano, curto e salvo, e o resumo dá o comando `/new-request`.
- `/draft-prompt` e `/new-request` nunca escrevem no checkout do `custom/`: antes da primeira escrita abrem um clone de trabalho dele em `docs/<slug>` (um pedido de um plano ainda não mesclado vai na branch do plano; um plano ou pedido escrito durante um trabalho, no clone do `custom/` que o trabalho já tem, entrando com o `/merge` dele), e commitam ali o plano e o seu índice, ou o pedido e o seu índice, a cada versão (a partir de um plano, com o plano movido para `promoted` sob o nome do pedido); o clone envia a sua branch, e o `/merge`, que você digita, os leva para o `custom/`, onde o `/request <name>` então encontra o pedido; o `/request` commita e envia o movimento para doing (por `bash scripts/aiwp-cmds.sh open --request`), o registro dos passos a cada onda, o `/merge` o movimento para dev, o `/promote qa` e o `/promote main` os movimentos para qa e main, cada um a partir de um clone temporário do `custom/`, nunca no checkout, e uma onda o seu ponto de retomada ([Ondas](#ondas-checkpoint-merge-e-retomada)).
- O `aiwp new` monta o `custom/`: clona o repositório cuja URL você der (um vazio ganha um esqueleto), ou começa um local; depois acrescenta `custom/my-dockers/README.md`, as regras dos seus contêineres gerais, não commitado (todo `aiwp update` o acrescenta de novo quando falta, nunca por cima do seu). Se a pasta sumir depois, a sessão avisa no início, e `bash scripts/setup-claude.sh --custom-repo <url>` num terminal a clona.

O pedido escrito é do tamanho do que você pediu. O `/new-request` escolhe um de três tamanhos antes de escrever, e diz qual:

| Tamanho | Quando | O que sai | Teto |
| --- | --- | --- | --- |
| Ajuste | muda um comportamento de algo que existe ("adicionar um overlay de confirmação") | poucas linhas: o quê, onde, pronto quando, effort | cerca de 120 palavras |
| Funcionalidade | uma capacidade nova num sistema que existe | objetivo, regras, critérios de aceite, fora de escopo, passos e effort | cerca de 400 palavras, no máximo 8 regras |
| Sistema | um sistema novo, arquitetura, infra, integração externa, dados pessoais | o formulário completo | sem teto |

- Uma regra que você não declarou não é escrita, a menos que sem ela duas coisas diferentes pudessem ser construídas.
- Grande demais ou pequeno demais? Responda "menor" ou "maior".
- Um pedido do tamanho de ajuste pode ir direto para a sessão, sem arquivo.
- Na tela ele mostra um resumo, não o pedido: o arquivo, o tamanho, o objetivo, uma linha por regra de negócio, o que os critérios de aceite cobrem, toda decisão assumida, as melhorias aceitas e recusadas, as perguntas em aberto, as autorizações e os passos com o effort. Peça o pedido inteiro para vê-lo.

**Effort por passo.** Todo pedido escrito leva o effort que cada passo pede: uma linha no tamanho de ajuste e, nos demais, um título `### stepN:` por passo em "Steps and effort", com o modelo e o effort de cada passo no índice. Você ajusta a sessão com `/effort <level>` antes de cada passo; o Claude diz no início de cada um qual nível pede e passa esse nível aos subagentes do passo.

| Effort | Quando |
| --- | --- |
| `low` | uma mudança mecânica: um texto, um rótulo, um rename |
| `medium` | um escopo claro; o padrão |
| `high` | onde a verificação importa: segurança, dados pessoais, dinheiro, permissões, migração, um passo destrutivo, um bug em código que existe |

O que esperar:

- O Claude faz as **lacunas funcionais**, todas de uma vez, antes de começar. Não pede a sua aprovação para decisões técnicas.
- Uma pergunta ou um pedido só de leitura é respondido direto, sem branch e sem teste.
- No fim, um resumo curto: o que mudou, o que foi verificado e como, o que falta. Um check que falhou é relatado como falha, com a saída.

## Onde o trabalho acontece

- **Uma pergunta ou leitura:** o Claude responde; nada é aberto.
- **Uma mudança num projeto ou numa POC:** o Claude abre um clone em `.work/clones/<date>-<subject>/<clone>/` (`<clone>`: o caminho do repositório relativo a `projects/`, cada `/` escrita como `--`) (`bash scripts/aiwp-cmds.sh open`), diz o caminho e trabalha só ali. No clone o Claude trabalha sem perguntar: o `guard-bash` aprova uma linha quando todo comando dela roda naquele clone, todo caminho que ela nomeia fica dentro dele e nada age num sistema remoto (um push, uma publicação, um deploy, uma CLI de nuvem, `ssh`); o que ele não consegue determinar segue o modo de permissão do Claude Code. Cada commit vai sozinho para o remoto, depois de uma varredura de segredos dos commits que saem; um commit com um segredo ou um `.env` fica no clone.
- **Um passo por vez:** `/request`, `/merge` e `/new-request` rodam como flows: um programa (`bash scripts/flow.sh`) diz ao Claude o próximo passo, faz sozinho o que não precisa de decisão (o clone, os testes do que mudou com lint e build, os commits, os registros, o quadro de fechamento) e recusa, na primeira vez, o que o passo não autoriza, de modo que o trabalho não depende do que a sessão ainda lembra. O flow nunca para o trabalho e não precisa de chave: o que ele recusa duas vezes pelo mesmo motivo segue fora dele, e o Claude volta a ele no próximo passo. Um teste que uma proteção barra, ou que ainda falha depois de algumas correções, fica sem prova. Você encontra cada um desses na linha `Outside:` do quadro de fechamento, e o `/merge`, que nunca sai dos seus passos, pede essa prova de novo e não entra nada sem ela. Um pedido já começado é retomado sem pergunta, a menos que você peça para começar de novo ou outra sessão esteja trabalhando nele.
- **Quais são os testes de um projeto:** o programa encontra o teste de cada arquivo alterado pelo padrão da sua linguagem; o que foge do padrão é uma linha de `custom/tests-config.json`, que o Claude propõe e o `/merge` mantém. No `/merge` ele também põe pequenos erros nas linhas que mudaram e mostra os que nenhum teste percebeu: cada um ganha um teste melhor, ou o motivo pelo qual não importa.
- **O que vem depois:** o quadro oferece o próximo pedido do mesmo projeto, senão do seu grupo. Os grupos são seus, em `custom/project-groups.json`: `{"billing": ["billing-api", "billing-web"]}`; sem arquivo, cada projeto é o seu próprio grupo.
- **Levar para a base:** o `/merge`, sem parâmetro, leva todo trabalho pronto desta sessão (cada clone que ela abriu com um commit à frente da sua base), listado na primeira resposta, sem perguntar qual: um `/merge` para todos. Vários trabalhos entram um depois do outro, cada um com os seus testes e a sua revisão; você recebe um quadro de avisos para todos, uma pergunta só por um problema que um trabalho não consegue resolver (corrigir do seu jeito, deixar esse trabalho fora ou segurar os outros), e um quadro de fechamento; os trabalhos prontos entram enquanto isso. Um trabalho que não entrou precisa de um novo `/merge`. O destino é a única branch que o tipo da branch do clone indica (`python3 -I scripts/git-flow.py table`; `developer` para o trabalho comum). Ele faz o merge do destino no clone e escreve as entradas do `CHANGELOG.md` do projeto sob `## [Unreleased]`, sem número de versão (a versão vem do `/promote` e do `/bugfix`, `rules/docs.md`), antes do gate. O gate traz o destino atualizado, recusa uma branch que carrega commits de outra branch permanente (a trava de merge), roda o teste da diferença (os testes que o `scripts/execute-before-commit.sh` nomeia com a base) e o `validate.sh` completo, varre cada commit que chega em busca de segredos, escreve a auditoria do que sai da base (arquivos apagados ou renomeados para fora, testes removidos ou desativados, SQL destrutivo, infra, dependências, os avisos) e pede uma revisão contra o pedido. Só uma regra inegociável para o gate: um segredo ou um arquivo env, um comando de teste que falha, um check que altera arquivos rastreados, a regra de escopo da normalização. Todo outro check do `validate.sh` que falha (lint, vulnerabilidades, infra, cobertura...) é um aviso: vai para a auditoria sob "Warnings", o `/merge` o mostra no seu quadro de avisos e só segue depois que você decide cada um. O `/merge` é digitado só por você: o gate recusa a fase 2 de outra forma. Você só é perguntado sobre o que o pedido não explica. Depois o destino avança por fast-forward exatamente para o commit que passou, e o clone pode ser fechado (`aiwp-cmds.sh close`). O `/merge` nunca promove e nunca faz deploy.
- **Homologação e produção:** `/promote qa` e `/promote main` levam um projeto da `developer` para `qa`, depois a candidata homologada para `main`; `/bugfix qa` e `/bugfix main` abrem e trabalham um fix de `qa` ou da produção a partir da sua última versão, sem publicar nada, e `/bugfix --merge` o publica e o desce. Você digita cada um; sob essa ordem as branches, merges, pushes e tags rodam sem mais perguntas ([Projetos](#projetos)).
- **A cópia da tarefa:** no fim de uma tarefa o Claude a publica no Docker local com `aiwp-cmds.sh up <work>/<clone>`, como uma cópia no seu próprio grupo compose `agent_<MMDD>-<slug>` (`--<clone>` acrescentado quando outro clone do trabalho já o ocupa), com toda porta movida para uma livre em 61000-65535. Ela nunca toca a stack final. As redes dela são internas, com um gateway isolado (Docker Engine 28 ou posterior), de modo que um contêiner sem porta publicada não alcança nem o host nem o exterior; o `up` recusa o que o isolamento exige (rede do host, um socket do Docker ou um bind fora do clone, redes ou volumes externos, Docker anterior ao 28). Um serviço com uma chave fora da lista segura (privilégios, capabilities, devices, sysctls...) inicia com um aviso, e o `exec` nele segue o modo de permissão em vez de ser aprovado pelo hook. `aiwp-cmds.sh down <work>/<clone>` a para; `close` e o gate a destroem. O Claude trabalha livre dentro desse grupo sem prompt (`down -v`, `logs`, `exec` num contêiner isolado), volumes incluídos; iniciar ou reconstruir passa de novo pelo `up`.
- **Publicação e deploy:** peça, no pedido ("No final, publique a versão candidata no feed") ou numa mensagem, e o Claude faz: um pacote, uma imagem, um site, uma aplicação numa nuvem, o que quer que o projeto publique, pelo comando do próprio projeto. Num pedido, é o fim do trabalho, ou do passo que pede, depois dos testes; numa mensagem, é feito na hora, com ou sem pedido, a partir de qualquer branch, e com arquivos não commitados o Claude avisa e pergunta o que vai. Cada comando que alcança outro sistema segue o modo de permissão do Claude Code. Depois o Claude lê de volta no destino o que foi e mostra a linha (`Delivered:` no closing board); sem isso o passo fica aberto, a menos que você diga que viu lá ou desista. `developer`, `qa`, `main` e as tags de versão continuam andando só pelos seus comandos.
- **Testes que você pede:** escreva no passo ("Tests: os testes da biblioteca"), ou diga durante o trabalho. Eles rodam mesmo quando nenhum código mudou, além dos que a própria mudança exige.
- **`projects/` sempre fica na `developer`.** Ninguém edita ali; só o gate move a base.

## Ondas: checkpoint, merge e retomada

Uma onda é cada etapa de um plano em etapas (a seção "Steps and effort" do pedido, o estado de cada passo no índice). Um pedido com um passo, ou nenhum, é uma onda, fechada quando termina. Uma pergunta ou leitura não abre onda.

- **Uma parte vai para a base só quando você digita `/merge`**, quando decidir. Uma base que publica em produção: o gate pergunta antes de fazer o merge. Uma branch de migração também espera a sua ordem.
- **Quando a onda fecha**, o Claude:
  1. faz o checkpoint: um commit no clone, que vai sozinho para o remoto (`aiwp-cmds.sh status` mostra `not-pushed=0`);
  2. acrescenta ao pedido que estava rodando, em `custom/requests/doing/`, onde parou (o trabalho, o clone, a branch e o sha), as decisões tomadas, os itens em aberto e os próximos passos com o effort; o pedido fica em `doing/`, e o próximo `/request` o retoma;
  3. quando a onda juntou avisos, mostra primeiro o quadro de avisos: cada aviso numerado (`W-1`, `W-2`...), com o que foi visto, o seu caso (1: a sessão não consegue resolver; 2: quebraria uma regra inegociável; 3: o pedido, como foi pedido, quebra um fluxo), por que pode ser um problema e uma sugestão. Nada mais é aviso: um defeito pequeno dentro do escopo é corrigido e nomeado no quadro, e nenhum aviso, o resultado normal, significa nenhum quadro de avisos. A sessão para ali até você responder a cada um: `fix` (feito agora e testado de novo), `request` (um pedido `ready` em `custom/requests/to-do/`) ou `accept` (o risco mantido, nunca relatado de novo);
  4. termina a resposta com o quadro de fechamento: primeiro um resumo em palavras simples do que foi feito na sessão e do que muda para você, depois as linhas técnicas (uma sem nada a dizer é omitida), cuja linha `Warnings:` lista a sua decisão sobre cada aviso: o que foi feito e verificado, os endereços da cópia, um item para testar por critério de aceite, o que falta, o pedido a retomar e as duas saídas: `/merge` para aprovar, `aiwp-cmds.sh close <work> --discard` para descartar o trabalho. Num pedido com mais de um passo, um passo com passos restantes depois dele oferece `/request <name>` para o próximo em vez de `/merge`: o trabalho entra na `developer`, e o pedido em `dev`, só depois do último passo (o `/merge` o recusa antes, sem mudar nada), e a revisão do merge então cobre só o que as revisões dos passos não viram. Depois do quadro a sessão para; a próxima onda começa numa sessão nova, com `/request <file>`.
- A sessão não termina a resposta com um commit faltando no remoto: um hook faz tentar de novo ou dizer por que não conseguiu.

Regra completa: `rules/git.md`, seções "Gate" e "Waves".

## O que o Claude pergunta a você

O resto segue o modo de permissão do Claude Code: o auto mode julga o que é destrutivo.

| Situação | O que acontece |
| --- | --- |
| Um gate com algo que o pedido não explica, destruição fora da máquina, ou uma base que publica em produção | uma pergunta, numa rodada, antes do merge |
| Uma linha que mistura um comando aprovado com comandos no clone | recusada com "Run it alone": o Claude roda os outros primeiro e o pedido sozinho, para que a pergunta mostre só ele |
| Apagar um banco de dados: `docker volume rm`, `docker compose down -v`, `DROP`/`TRUNCATE`, apagar uma pasta `.data/` | o Claude diz o que vai embora, e o hook pede a sua confirmação |
| `/promote qa`, `/promote main`, `/bugfix --merge` (`qa` ou `main` se move, e a tag é enviada; `/bugfix qa` e `/bugfix main` só abrem e trabalham o fix) | só quando você digita o comando; depois um plano e nenhuma pergunta no meio, salvo um conflito entre projetos, uma escolha que o plano não consegue fazer ou um defeito achado antes da publicação (corrija-o na promoção, ou cancele) |
| `aiwp-cmds.sh apply --apply` (Terraform na nuvem) | confirmação do plano mostrado, e só a seu pedido |
| Uma publicação ou um deploy que você pediu, com arquivos não commitados | um aviso e uma pergunta: fazer o commit deles primeiro, ou publicar como está |
| Um passo com um critério de aceite não provado, ou algo pedido para publicar que ninguém viu chegar | o que falta, e a sua decisão: fazer agora, deixar o passo aberto, ou fechá-lo como está |
| Apagar, mover ou esvaziar os dados do Grafana (`tools/observability/.data`), onde quer que rode | confirmação, mesmo num clone |
| `aiwp-cmds.sh deploy` (atualiza a stack final de um projeto, pelos passos de `/docker-deploy`), `checkpoint`, `developer --create`, `qa --create` e `gate --untested` | o hook imprime um aviso e o modo de permissão decide |
| `aiwp-cmds.sh close --discard` (apagar trabalho não mesclado) | confirmação |
| Uma escrita git em `projects/` ou no core fora do gate e dos scripts do flow, Terraform fora de `apply`, `git push --no-verify`, um movimento fora do git flow (uma branch na base errada, uma branch permanente ou uma tag movida à mão) | recusado, com o caminho certo |
| Um subagente no Fable | o hook pede a sua confirmação |
| Apagar um projeto, POC ou ferramenta inteiro | o Claude mostra o comando; **você** o roda |

## Comandos

| Comando | Faz |
| --- | --- |
| `/merge` | Leva todo trabalho pronto dos clones desta sessão, sem parâmetro, cada um para a única branch que o seu tipo indica, pelo gate, escrevendo as entradas do `CHANGELOG.md` sob `Unreleased` e movendo o pedido para `custom/requests/dev/` com o que foi feito |
| `/promote qa [<project>...]` | `developer` para `qa` nos projetos escolhidos e nos de que eles dependem: a candidata `vX.Y.Z-rc.N` (uma nova candidata do mesmo ciclo renomeia a sua seção do `CHANGELOG.md` no lugar), o build no commit exato (um defeito achado aqui é corrigido dentro da promoção quando você manda, com a sua entrada no changelog, ou a promoção é cancelada), `qa` por fast-forward e a tag, depois, na candidata publicada, o teste completo da diferença em relação à `qa` anterior e a revisão da integração (um defeito vai para `/bugfix qa`); devolve a tag e o commit para o deploy |
| `/promote main [<project>...]` | A candidata homologada de `qa` para produção: a `vX.Y.Z` final, as dependências tornadas finais, as suítes completas proporcionais à mudança e consolidadas, a revisão final por projeto (os pedidos em `qa` que ela cobre validados contra o código), um defeito achado ali corrigido dentro da promoção quando você manda, com a sua entrada no changelog, uma nova prova e uma revisão de retorno, ou a promoção cancelada, `main` por fast-forward (um pull request quando a `main` é protegida) a tag e a release dela no GitHub (um repositório que não está lá é nomeado, e a promoção se mantém), depois o ciclo fechado em `qa` e `developer`; os pedidos passam para `main/` |
| `/bugfix qa\|main [<description>]`, `/bugfix --merge [<work>]` | Um fix de homologação ou produção a partir da sua última versão, em todo repositório que ele toca como uma unidade: `/bugfix qa\|main` abre um clone por repositório em `fix-qa/` ou `fix-main/` (um repositório descoberto depois entra com `open <type>/<slug> <repo> --work <work>` na mesma branch) e trabalha o fix, sem nada publicado, marcado com tag ou versionado; `/bugfix --merge` o leva até o fim sem pergunta: o gate de cada clone, uma revisão de todos antes de qualquer push (um BLOCKER o para sem nada enviado), a candidata `vX.Y.(Z+1)-rc.1` ou o patch `vX.Y.(Z+1)` com a sua tag em todo repositório ou em nenhum (a mesma ordem de novo conclui uma parada), depois a descida `main` → `qa` → `developer` sem revisão, só o build e os testes de cada passo, cada changelog inferior escrito pelo flow e uma tag de descida `down/<tag>` deixada na `developer`, e no fim todo trabalho do fix fechado, todos ou nenhum; uma descida que ficou pendente não bloqueia nada. `bash scripts/aiwp-cmds.sh bugfix analyze <work>` escreve o pacote de análise do próximo passo em `.work/way-down/`; `bugfix regularize <repo> <upper> <lower>` limpa uma descida feita fora do flow (um squash) |
| `/changelog-update [<project>... \| custom]` | Numera os grupos do `Unreleased` de um changelog em versões datadas sem promoção nem tag, num clone de trabalho com um pedido em `doing` que os lista, depois `/merge` |
| `/commit [--all] [--repo <dir>]` | Um commit por mudança lógica, num clone ou no `custom/` |
| `/push [--repo custom \| <work>/<clone>]` | Envia o `custom/`, ou reenvia um clone cujo push automático falhou |
| `/docker-deploy [developer\|main] [<repo>]` | Atualiza a stack Docker local final de um repositório a partir da `developer` ou da `main`, marcando as imagens substituídas para rollback e sem apagar volume; só a seu pedido |
| `/validate [folder] [--only <checks>] [--sonar]` | Roda as validações em Docker |
| `/draft-prompt [screen] [text \| file]` | Organiza um texto solto num plano com a criticidade e a prioridade no índice, ou o imprime com `screen`; `--drop <name>` abandona um plano em planejamento |
| `/new-request [ideas \| plan \| file]` | Monta um pedido funcional a partir de ideias ou de um plano do `/draft-prompt`, e mostra um resumo; `--status [--doing \| --open \| --done \| --archive <days>]` lista o que existe |
| `/request [name \| path \| text]` | Roda o pedido escrito num arquivo a partir do primeiro passo não feito, ou faz na hora o que você digitou, nomeando a sessão por ele ("Nome da sessão" acima); `--status` mostra o progresso desta sessão; `--drop <name>` abandona um pedido pendente |
| `/archive [--plans \| --requests] [--days N]` | Move o que está em produção ou promovido há mais de N dias (padrão 7) para `custom/archive/`, num commit |
| `/rename-workspace <text>` | Dá à sessão o nome `<tag>-rq-<text>` normalizado (`-02` quando já usado); não abre nada, e oferece um clone com a branch `feat/<the same words>` |
| `/profile <developer\|architect\|qa\|reviewer> <task>` | Roda uma tarefa num perfil (`/profile-dev`, `-architect`, `-qa`, `-reviewer` são atalhos); o reviewer aqui não é aprovação do gate |
| `/rules [exclude <name> \| include <name> \| add <subject> \| replace <rule> \| lessons]` | Mostra e muda as regras, skills e agentes que uma sessão carrega (abaixo, "Mudar o próprio workspace") |
| `/pilot [assisted\|auto\|manual]` | Mostra ou troca o modo: quem faz os testes manuais, e se o Claude explica o fluxo em caixas (abaixo, "Testes que um humano faria à mão") |
| `/local-env [folder]` | Cria ou completa um `.env` preenchido sem mostrar valores (`custom/env/<name>.env` para `docker/`, `docker/sonar/` e uma ferramenta) |
| `/run-tools [--down [tool...]]` | Inicia as ferramentas locais que você marcar (abaixo, "Ferramentas locais"); `--down` para |
| `/my-docker [--down [stack...]]` | Inicia os contêineres gerais de `custom/my-dockers/` que você marcar (abaixo, "Contêineres gerais"); `--down` para |
| `/normalize-projects [<project>... \| --from <url \| folder>]` | Lista o estado dos projetos, ou traz um ou vários para o workspace ou os atualiza (abaixo, "Projetos") |
| `/import-workspace <folder>` | Traz o trabalho de um workspace mais antigo, sem perder nada e sem mostrar segredo: repositórios copiados inteiros, seus worktrees e clones de trabalho, pastas sem repositório próprio, trabalho pendente e backlog (abaixo, "Mudar o próprio workspace") |
| `/question [text]` | Faz as perguntas do texto, ou da última resposta do Claude, cada uma no modelo do seu tipo e no seu idioma; toda pergunta do Claude passa por ele |
| `/bug-report <what happened> \| --gather <since> [<until>]` | Escreve um relatório de um problema em `custom/bug-reports/`: o seu texto com a hora, a sessão, a operação em andamento, a versão exata, os últimos erros do registro de execução (e do registro de uso quando ligado) e o sistema operacional, sem segredo, pronto para enviar ao produto; `--gather` junta os relatórios de um período num documento ordenado por severidade, pronto para virar um plano. Com o registro de uso ligado ou desligado |

O comando da área de trabalho: `bash scripts/aiwp-cmds.sh --help` (`open`, `start`, `run`, `status`, `push`, `leave`, `record`, `close`, `merged`, `step`, `index`, `up`, `down`, `deploy`, `rollback`, `gate`, `promote`, `prove`, `bugfix`, `apply`, `developer`, `qa`, `checkpoint`, `bring`, `bring-branch`, entre outros).

Os comandos do próprio Claude Code que mais ajudam aqui:

| Comando | Para |
| --- | --- |
| `/rewind` (ou Esc duas vezes) | desfazer edições de arquivos e voltar a conversa a um ponto anterior |
| `/clear` | começar outro pedido com um contexto limpo |
| `/effort`, `/model` | mudar o effort e o modelo |
| `/usage` | ver o custo e o uso da sessão |

## Revisão

- Uma rodada por gate, entre as duas fases, pelo subagente `reviewer`: contexto limpo, só leitura. Para a `developer` ele vê só a diferença que entra; um `/bugfix --merge` vê todos os repositórios do fix juntos contra o destino, antes de qualquer push, e a descida não tem nenhuma; `/promote main` vê tudo desde a última tag final, ampliado para chamadores, dependentes e docs. `/promote qa` revisa só a integração, na candidata publicada: cada mudança foi revisada no seu `/merge`, então ele julga se elas funcionam juntas.
- Um `reviewer` por merge, effort `medium` para a `developer` e para a integração do `/promote qa`, `high` para `/promote main` e `/bugfix --merge` (um para todos os repositórios de um fix); um intervalo grande demais para um contexto é dividido em partes, em paralelo. O brief leva o que você autorizou, e isso nunca é achado.
- Três perguntas: o que foi pedido contra o que foi feito (cada regra e critério, provado ou não), o que foi além do pedido (uma consequência ou sem explicação), e o que existia e se perdeu (um comportamento, um teste ou uma proteção removida ou enfraquecida sem pedido). Ele relata só defeitos.
- Um **BLOCKER** é só uma regra inegociável, um defeito de correção, uma mudança fora do escopo do pedido, um risco que um erro alcança ou uma prova que o pedido exige agora; é corrigido no clone, e o gate roda de novo. Um **WARNING** é só o que a sessão não consegue resolver, uma regra inegociável ou um pedido que quebra um fluxo: nunca devolve a branch; o `/merge` o mostra no seu quadro de avisos, com o seu caso, e você decide (`fix`, `request` ou `accept`) antes de o merge seguir. Um defeito pequeno dentro do escopo é um **FIX**, aplicado pela sessão e nomeado no resumo; nada mais é relatado.
- Se o Claude discorda de um achado, ele traz as duas posições e você decide.

## Testes que um humano faria à mão

Cada sessão começa no padrão do seu workspace e muda com `/pilot`. O início da sessão diz qual modo está valendo.

| Modo | Quem testa | Caixas | Dura |
| --- | --- | --- | --- |
| `assisted` | o Claude, como em `auto` | sim | o padrão de um workspace novo, até você escolher `auto` |
| `auto` | o Claude, inclusive os checks visuais, com o navegador que a sessão tiver | não | o seu padrão depois que você o escolhe |
| `manual` | você: o Claude dá uma lista numerada com o que mudou, onde ver, os passos e o que reportar, e espera | não | só nesta sessão: para um teste que precisa do seu olho, de um login real ou de um dispositivo físico |

Em todo modo, testes unitários, cobertura, lint e a varredura de segredos são do Claude.

O padrão é guardado em `.claude/pilot-mode`, só no seu workspace: a camada custom é compartilhada com o seu time, e um colega novo começa em `assisted` seja qual for a sua escolha. Um workspace atualizado de uma versão sem esse modo, já com um projeto ou um registro de prompts, começa em `auto`. Com o `/pilot` desligado em `custom/rules-config.json`, toda sessão é `auto`.

### As caixas de `assisted`

Nos momentos em que um iniciante costuma errar o fluxo, o Claude para antes de agir com uma escolha que mostra uma caixa ao lado das opções, e espera:

```text
╭─ ASSISTED · Branches · Push to main ─────────────
│ What:  a push straight to main
│ Why:   main moves only by /promote main and /bugfix main
│ How:   work in a clone, /merge, then /promote qa and /promote main
╰─ /pilot auto turns these boxes off ──────────────
```

- **Continue**: o trabalho segue como você pediu. As regras continuam valendo: o push acima ainda é recusado.
- **Don't show this again**: o trabalho segue, e as caixas desse tipo param até a sessão acabar. Uma sessão nova as mostra de novo, até `/pilot auto`.
- **O jeito melhor**, quando há um (aqui "Do it in a clone"): o Claude faz desse jeito.

Os momentos: a primeira resposta de uma sessão; uma tarefa nova numa sessão que já fechou uma (limpe o contexto e comece pelo pedido); um commit, push ou merge em `developer`, `qa`, `main` ou `master`; uma mudança direto em `projects/`; um pedido grande ou vago digitado no prompt (`/new-request` primeiro); uma mudança no core só de leitura (a sua própria regra em `custom/my-rules/`); um segredo ou um `.env` na conversa; uma recusa de um hook ou do gate (em palavras simples, com o caminho permitido); e o quadro de fechamento (o que vem depois). As caixas só explicam: nunca mudam o que é permitido ou recusado, e um subagente nunca mostra uma.

## Projetos

- Cada projeto é um repositório git independente em `projects/`, nunca parte do core. A lista fica em `custom/projects.md`.
- **Criar:** peça ("cria o projeto X em projects/client-y"). O Claude usa `scripts/init-repo.sh`. A pasta de um projeto novo é decisão sua; se você não disser, o Claude pergunta.
- **Branches, o git flow `developer` → `qa` → `main`:** o checkout em `projects/` fica na `developer`; o trabalho acontece num clone sob `.work/clones/`, numa branch cujo tipo dá a base e o único destino (`python3 -I scripts/git-flow.py table`), e volta pelo gate. `qa` se move só por `/promote qa` (uma candidata `vX.Y.Z-rc.N`) e por um fix de `qa`; `main` só por `/promote main` (a `vX.Y.Z` final da candidata que você homologou, por fast-forward) e por um fix de `main` (um patch); um fix é aberto por `/bugfix qa|main` e publicado por `/bugfix --merge`. Um fix é o próximo patch da versão publicada na sua branch (`v1.4.6` → `v1.4.7`; na `qa`, `v1.4.2-rc.4` → `v1.4.3-rc.1`). Ele desce a cadeia, `main` → `qa` → `developer`, um passo por vez pelo gate, sem revisão; uma branch inferior muda de número só quando guarda a versão que o fix tomou, e a `developer` ganha uma tag de descida `down/<tag>` por fix, nunca uma versão. Três travas seguram o flow: a base da branch (uma branch só abre a partir da base que o seu tipo dá), a trava de merge (uma branch traz só os próprios commits) e a trava das branches protegidas (nenhuma sessão move `developer`, `qa`, `main` ou uma tag fora dos scripts do flow). O flow termina com a tag e não faz deploy de nada: um deploy a partir dela é feito quando você pede (`rules/git.md`, "Publications and deploys"). O Terraform só aplica a partir da `main`, com `aiwp-cmds.sh apply`, a seu pedido e com o plano confirmado.
- **Adotar o flow:** o `/normalize-projects` cria a `qa` no remoto de cada repositório (`migrations/0.2.0.md`): no código publicado em QA quando o encontra só lendo (uma tag candidata, uma tag de ambiente, uma branch de release), senão na ponta da `main`, depois de você confirmar; a `main` nunca se move. Um fix na `main` que nunca voltou para a `developer` é registrado para o seu `/bugfix --merge <work>`.
- **Docker local:** `aiwp-cmds.sh up <work>/<clone>` publica a cópia de uma tarefa no seu próprio grupo `agent_` e nunca sobre a stack final; `aiwp-cmds.sh up <repo>` é recusado. A stack final só muda por ordem sua, com `/docker-deploy` (`aiwp-cmds.sh deploy`), que primeiro marca as imagens substituídas; `aiwp-cmds.sh rollback <repo>` volta para elas. Uma cópia não tem tag de rollback: rode `up` de novo.
- **Projetos do workspace:** a primeira linha do `README.md` de cada projeto (e do de cada pasta de POC) é um marcador com a versão do workspace com que foi normalizado por último: `<!-- AI-WORKSPACE-PROJECT 0.1.0 -->`. `bash scripts/aiwp-project-state.sh` mostra o estado de cada um. Quando uma mensagem cita um projeto sem o marcador, ou um a que uma versão mais nova do workspace pede algo (`migrations/`), o Claude avisa e pergunta se roda `/normalize-projects <project>`. Dizer não nunca bloqueia o pedido; o aviso volta na próxima vez que você citar o projeto. `aiwp-cmds.sh open` e o gate mostram o mesmo aviso.
- **Trazer um projeto existente:** `/normalize-projects --from <url | folder>` o clona em `projects/` (de uma pasta, as branches locais vêm junto e o `origin` aponta para o remoto verdadeiro; mudanças não commitadas ali são listadas, já que um clone não as leva). Um projeto clonado à mão ou uma POC movida para `custom/pocs/` é normalizado do mesmo jeito: `/normalize-projects <project>`.
- **Como vai uma normalização:** primeiro, quatro analistas leem um clone novo e o Claude escreve um plano em `custom/migrations/`, uma linha por achado: o que vai para a sua camada custom (conhecimento de empresa e de ambiente), o que fica no projeto como documentação, o que muda nele (marcador, "How to test", `.env` ignorado, arquivos de instrução de outras ferramentas removidos) e as lacunas e alertas de segurança que ele só relata. Você aprova, edita ou tira cada linha e escolhe o idioma da documentação. Depois, após você confirmar cada push: a `developer` no remoto, as tags de checkpoint `ai-workspace-migration/<date>/developer` e `.../main` nos heads antigos, a `qa` criada no remoto onde está o código publicado em QA, senão na `main` (a adoção do git flow, `migrations/0.2.0.md`), uma branch `feat/ai-workspace-migration` com o plano em commits e a documentação completa, um teste da branch com você, e o `/merge` para a `developer`. A `main` nunca se move: a produção é o seu `/promote qa`, depois `/promote main`. Um projeto já em `0.1.0` só ganha a `qa` e o novo marcador, sem análise. Ele nunca reescreve código, escreve testes ou corrige uma falha de segurança: as lacunas vão para `AI-WORKSPACE-MIGRATION.md` na raiz do projeto, e os alertas de segurança (arquivo, linha e tipo, nunca o valor) são mostrados a você no fim. Uma POC recebe a mesma análise e aprovação, com as mudanças feitas num clone do repositório das POCs e trazidas pelo `/merge`. Vários projetos de uma vez (`/normalize-projects acme-back acme-front`, ou uma pasta que agrupa vários repositórios): cada um no seu próprio trabalho e subagente, no máximo 3 por vez, o resto em fila; você ainda responde toda aprovação de cada projeto, reunidas em rodadas, cada uma respondida com um bloco por projeto (os planos e o idioma, depois a base, as tags e a `qa`, depois o teste); um projeto que você recusa não muda nada e os outros seguem. Termina com um `/merge` que leva toda normalização da sessão.
- **POC ou ferramenta local:** uma POC é uma pasta de `custom/pocs/`, um repositório com todas as POCs, e é trabalhada num clone desse repositório (`open <type>/<slug> custom/pocs`); `bash scripts/init-repo.sh --type poc` cria o repositório com a primeira POC e acrescenta cada uma das seguintes por um clone de trabalho e `/merge`. O gate roda o teste de cada POC que o trabalho toca, o comando sob "How to test" do README. Como o próprio `custom/` e as suas ferramentas de `custom/tools/` (um repositório do mesmo jeito), ele segue o git flow sem `qa` depois que tem a `developer`: uma branch de trabalho, `/merge` para a `developer`, e `/promote main <target>` (`custom`, `custom/pocs`, `custom/tools`; uma POC ou ferramenta nomeia o seu tipo) direto para a `main`, sem candidata: o `custom/` com uma tag final, um repositório de tipo lançando toda POC ou ferramenta mudada desde a última tag, cada uma com a própria versão e a sua tag `<item>/vX.Y.Z`, o plano listando as que ficaram de fora; os pedidos vão de `dev` para `main` junto, e um pedido que também muda um projeto segue as promoções do projeto. Uma ferramenta que fica em `tools/`, parte do core, só muda com o produto. Ambas só precisam compilar, passar a varredura de segredos e ter um README.
- **Portas:** POCs e stacks de `docker/` de 20000 para cima; ferramentas e projetos na porta convencional.
- **Idioma:** o código em inglês é recomendado nos seus projetos, não obrigatório (`rules/rules.md` "Language").
- **Infraestrutura:** você não a dimensiona. Sem um número seu, ela começa no menor tamanho que roda a entrega (plano de consumo, um nó, uma região) e pronta para crescer: os limites são variáveis do Terraform, e os docs do projeto dizem qual sinal indica que é hora de escalar e quanto custa o próximo passo. Se você tem um requisito real (um volume, um prazo, um teto de orçamento), diga no pedido e ele vira requisito. Antes de criar um recurso cobrado, o Claude dá a estimativa mensal.
- **Ideias:** uma ideia ainda não pronta é um pedido em `custom/requests/to-do/` com `ready` falso no índice, no tamanho de ajuste de `templates/request.md` (What, Where, Done when, Effort).

## Docker e a rede da máquina

O Docker cria uma rede para cada projeto compose e tira os endereços dos seus address pools. Os pools padrão incluem `192.168.0.0/16`, a faixa das redes domésticas, e o Docker só verifica colisão quando cria uma rede. Quando a máquina depois entra numa rede que usa a mesma faixa (um notebook que troca de Wi-Fi), uma rede do Docker que já ocupa aquele endereço, o do roteador por exemplo, toma o tráfego destinado a ele: a máquina perde a rede, e o serviço de IA junto. O workspace se protege disso em quatro lugares:

- **Instalação:** o instalador instala o Docker (pode seguir sem) e define os address pools dele para uma faixa fora das usuais de casa e escritório: `10.213.0.0/16` ou a próxima `10.x` livre, e `192.168.255.0/24`, uma faixa que roteadores domésticos raramente usam, só quando uma VPN toma todo o `10.x` (`docker/README.md`). Um pool em `192.168.0.0/16` conta como conflito, exceto um dentro de `192.168.255.0/24`; qualquer pool que se sobreponha a uma rede da máquina também.
- **Início da sessão:** um hook confere os pools e redes do Docker contra as redes da máquina (as interfaces, o roteador, os servidores DNS). Num conflito, antes de qualquer resposta, uma caixa mostra o que colide, o risco e o que a correção faz, e pergunta `1. Fix` ou `2. Go on without fixing`. Sem um Docker engine respondendo, ou sem conflito: nada aparece.
- **Correção:** `aiwp network` mostra o mesmo check num terminal (exit 1 num conflito); `aiwp network --fix` remove as redes em conflito da cópia de uma tarefa (contêineres e redes; volumes e imagens ficam), nomeia a de outro projeto com o comando para removê-la e move os pools para uma faixa segura, perguntando antes de reiniciar o Docker, já que os contêineres em execução param (`aiwp network --fix --yes` pula essa pergunta, para quando você já concordou ou não há terminal para perguntar). Uma correção que precisa da senha de administrador não roda dentro do Claude Code: ela imprime o comando (mensagem D) para rodar num terminal fora dele, e então você roda `aiwp network` de novo.
- **Publicação:** `up`, `deploy`, `rollback`, `/run-tools`, `/my-docker` e o `up` do Sonar rodam o check antes. Enquanto ele falha, nada é publicado e uma caixa (C) oferece `1. Fix` ou `2.`: para `up` e `deploy`, rodar o projeto sem Docker num playground (`aiwp-cmds.sh playground <work>/<clone>`, o app direto nesta máquina, numa porta livre de `127.0.0.1`, em `.work/playgrounds/`, com runtimes conferidos contra checksums e assinaturas, o que precisa de `gpg`; ele perde o isolamento do Docker, e o `close` o apaga); para os outros, não publicar agora. Uma publicação que deixa uma rede em colisão é derrubada na hora.

Duas regras inegociáveis protegem a máquina: o Claude não publica nada no Docker e não cria rede do Docker enquanto o check relata um conflito, e nunca muda a rede da máquina (interfaces, rotas, firewall, DNS, o serviço de rede, os arquivos de configuração de rede do Docker fora da correção). Iniciar, parar ou reiniciar o próprio Docker (o serviço dele, o Colima, o `dockerd`) não é uma mudança dessas, e o `docker rm` mantém as próprias regras. Qualquer outra mudança desse tipo é sua, num terminal.

## Ferramentas locais

O `/run-tools` mostra caixas de seleção com as ferramentas desta máquina, agrupadas em duas perguntas (observabilidade e consoles; simuladores), cada uma com a URL e o estado, e inicia as que você marcar. Desmarcar uma ferramenta que está no ar não para nada; `/run-tools --down` para.

- As ferramentas em contêiner (observabilidade, os simuladores de login e de Safe Browsing, o console do Azurite) rodam num projeto compose só, `claude-cli-agents-tools`: o console de contêineres as mostra como um grupo (`tools/compose.yaml`).
- Só o console de contêineres desta máquina aparece: docker-ce no Linux e no WSL com Docker Engine, Colima no macOS. É um serviço da máquina: o `/run-tools` o instala (`make install`) ou o inicia.
- A configuração de uma ferramenta fica em `custom/`: `custom/env/<tool>.env` (`/local-env tools/<tool>`) e `custom/config/<tool>/`. Sem ela a ferramenta aparece como "configuration missing" e não inicia; uma porta ocupada é mostrada do mesmo jeito.
- Cada início marca as imagens que substitui como `<name>:rollback-latest`.
- Uma ferramenta instalada antes do grupo, ainda rodando no próprio projeto compose, passa para o grupo no primeiro início. Um volume nomeado (o do Azurite) é copiado para o nome do grupo antes; o antigo fica até você confirmar a remoção. Quando a stack de um projeto ainda usa uma das redes da ferramenta, o `/run-tools` diz qual, não muda nada, e você para essa stack antes.

## Contêineres gerais

Os seus contêineres gerais, serviços compartilhados por vários projetos e imagens de terceiros (Postgres, Redis, Kafka...), ficam em `custom/my-dockers/<stack>/`, uma pasta por stack, pelas regras de `custom/my-dockers/README.md`. O `/my-docker` mostra caixas de seleção com as stacks, cada uma com a URL e o estado, e inicia as que você marcar; `/my-docker --down` as para.

- Cada stack é o seu próprio projeto compose, `my-dockers-<stack>`, então inicia e para sozinha, e o console de contêineres mostra um grupo por stack. O `.env` preenchido fica na pasta da stack (`/local-env custom/my-dockers/<stack>`).
- Uma stack inicia a partir da cópia só leitura da `main` do `custom/` (`.work/custom-main/my-dockers/<stack>/`), com o `.env` e a pasta `data/` de `custom/my-dockers/<stack>/`: uma stack nova ou alterada só roda depois que você a commita no `custom/` e a promove (`/promote main custom`); até lá o `/my-docker` a lista como ainda não na main.
- Uma stack cujo bind mount, volume nomeado ligado a um caminho do host (`device:`), ou `file:` de secret ou config é escrito como caminho absoluto, ou resolve para fora da sua pasta, é recusada com o motivo; também uma com porta ocupada ou um arquivo ou variável faltando. As outras stacks marcadas ainda iniciam.
- Cada início marca as imagens que substitui como `<name>:rollback-latest`; `--down` só para: contêineres, volumes e imagens ficam.
- Nenhuma stack ainda: peça ao Claude para escrever uma pelas regras do README da pasta; não há comando que a gere.
- Um workspace de antes do plural guarda as stacks em `custom/my-docker/`: ela nunca é lida, o `aiwp update` não escreve nada de `custom/my-dockers/` ao lado e nomeia `aiwp docker-fix`, e o `/my-docker` recusa uma stack cujos dados ainda estão sob o nome antigo (um volume `my-docker-<stack>_<volume>`, ou o `.env` ou `data/` na pasta antiga) até ser movida. Enquanto a `main` do `custom/` não tiver `my-dockers/`, as stacks dela rodam da pasta antiga da cópia, como `my-dockers-<stack>`.
- Para movê-las, rode `aiwp docker-fix` (depois de `aiwp update`, num terminal ou numa sessão): não roda nenhum comando Docker e não toca nenhuma stack; registra o pedido `docker-fix-my-dockers` em `custom/requests/to-do/`, com as stacks da pasta antiga, commita-o sozinho na `developer` do `custom/` e o envia. Depois o `/request docker-fix-my-dockers` move cada stack: a pasta renomeada num commit de correção para o seu `/merge`, cada volume nomeado do projeto antigo copiado para o do novo e conferido igual, o `.env` e o `data/` movidos, e as stacks que estavam rodando baixadas e iniciadas de novo. Nada é apagado nem sobrescrito: os volumes, contêineres e imagens antigos ficam para você limpar, uma stack que não pode ser levada fica como estava, com o motivo, e o `/promote main custom` continua sendo seu. Rodado de novo, diz que o pedido já está registrado; com a correção mesclada e a pasta antiga ainda ali, nomeia o que essa pasta guarda.

## Várias sessões ao mesmo tempo

- **Um clone por trabalho.** Cada sessão trabalha no próprio clone sob `.work/clones/`; duas sessões não compartilham nada além do remoto. Duas não podem abrir a mesma branch.
- **O gate por fast-forward.** Se outra sessão fez o merge primeiro, a fase 2 recusa e o gate começa de novo com a nova base.
- **`scripts/heavy-run.sh`.** Antes de uma tarefa pesada de CPU ou GPU (gráficos, renderização 3D), ele lê a temperatura: com 88 °C ou mais, espera chegar a 85 °C. Testes, builds e contêineres rodam direto, sem fila.
- **Um recurso compartilhado** (uma porta, um projeto Compose em uso): dois clones do mesmo projeto disputam as mesmas portas. Suba a stack de um por vez, e diga à sessão o que já está rodando.

## O registro de uso

Um registro detalhado do que as sessões fazem, desligado por padrão, para ver onde uma operação gasta o tempo e para relatar um
problema. `python3 -I -B scripts/usage-log.py on` o liga, `off` o desliga, `status` mostra o estado, a pasta
e os dias guardados. Ligado, os hooks escrevem, sem nenhum modelo envolvido, uma linha JSON por evento em
`logs/usage/<yyyy-mm-dd>.jsonl`, legível só por você e guardada por 30 dias: o início e o fim de cada sessão com a
versão da instalação, cada skill ou comando chamado, cada chamada de ferramenta com a duração, os hooks com a deles,
cada recusa ou pergunta de um guard, cada pergunta de permissão, cada subagente com o modelo, o effort e os tokens, e
cada uma das suas mensagens com se teve resposta, incluindo uma enviada enquanto a sessão trabalha. Só metadados:
nunca o texto de um prompt, um comando, a entrada ou saída de uma ferramenta, ou um arquivo. Desligado, nada é escrito e nada
roda por causa dele. Ele nunca sai da máquina. Ligado, a sonda de flow das skills também escreve ali uma linha por execução: a
operação, o item e o resultado de cada check; cada skill que muda estado marca ali as suas fases, e a entrada da operação
(os números da operação e uma linha de diagnóstico) vai para `logs/usage/operations.jsonl`
(`scripts/operation-report.py --help`).

Opcionalmente, o OpenTelemetry do próprio Claude Code pode ir para um receptor rodando nesta máquina (o receptor
local dos mantenedores): `python3 -I -B scripts/usage-log.py on --otel [<endpoint>]` (padrão `http://127.0.0.1:14318`; só
`http://127.0.0.1:<port>` ou `http://localhost:<port>` é aceito, o resto é recusado) acrescenta ao `env` do seu
`.claude/settings.local.json` as variáveis que ligam a telemetria, a enviam àquele endpoint e mantêm os prompts e
o conteúdo das chamadas de ferramentas desligados (`OTEL_LOG_USER_PROMPTS=0`, `OTEL_LOG_TOOL_DETAILS=0`). Os seus outros settings e
chaves de `env` ficam como estão; `off`, ou `on` sem `--otel`, retira exatamente o que ele acrescentou, e `status` mostra o
endpoint ou `telemetry: off`. Uma sessão já em execução mantém o ambiente: a mudança vale para a próxima sessão.
O próprio registro de uso não precisa de serviço: os hooks e os transcripts continuam sendo as suas fontes.

## O rodapé, o relatório de operação e os relatórios de bug

Todo comando que uma sessão roda para um trabalho passa pelo registro de execução da branch de trabalho
(`bash scripts/aiwp-cmds.sh run <work>/<clone> [--level 1|2|3|4|production] [--class <class>] -- <command>`): o
comando, o seu nível de teste, o início, a duração, o resultado e o commit em que rodou, e, numa falha, a sua
assinatura (o teste e a primeira linha do erro, a mesma para a mesma falha) e a sua classe (código, ambiente,
infraestrutura, teste instável).
Toda skill que muda estado (`/request` a cada passo, `/merge`, `/promote`, `/bugfix`, `/new-request`,
`/draft-prompt`, `/import-workspace`, `/normalize-projects`, `/archive`, `/changelog-update`, `/commit`, `/push`,
`/docker-deploy`, `/local-env`, `/rules`, `/run-tools`) termina com um rodapé montado a partir desse registro por
`python3 -I -B scripts/run-record.py footer`, com o registro de uso ligado ou desligado, mostrado logo abaixo do quadro de fechamento: cada teste
em palavras com o resultado, as tentativas e o tempo; cada subagente com o modelo, o effort, a tarefa, o tempo, as rodadas e o tempo gasto
corrigindo; cada script com quantas vezes rodou e o seu tempo; e o tempo do trabalho, em testes, em subagentes e em
correção.

Com o registro de uso ligado, as mesmas skills também escrevem uma entrada de operação em `logs/usage/operations.jsonl`
(`python3 -I -B scripts/operation-report.py --help`): o tempo total, o tempo por fase, o tempo esperando você,
as ferramentas mais lentas, as chamadas repetidas, as recusas, os tokens por subagente e cada mensagem sua sem
resposta (hora e tamanho, nunca o texto), calculados pelo script a partir do log e
dos transcripts, os mesmos números toda vez que roda sobre os mesmos eventos; um subagente em segundo plano (`claude-sonnet-5-5`,
effort `medium`) só acrescenta uma linha de diagnóstico.

`/bug-report <what happened>` escreve um relatório em `custom/bug-reports/`, seu até você apagá-lo, com o registro de uso ligado
ou desligado: o seu texto, a hora, a sessão, a operação em andamento, a versão exata, os últimos erros do registro de
execução (e do registro de uso quando ligado), o sistema operacional e algumas linhas de contexto. Os segredos são removidos antes
de ser escrito. Você mesmo o envia ao produto;
`/bug-report --gather <since> [<until>]` junta os relatórios de um período num documento ordenado por severidade, pronto para
virar um plano.

## Validar

| O quê | Comando |
| --- | --- |
| Um clone ou uma pasta | `/validate .work/clones/<work>/<clone>`, ou `bash scripts/validate.sh --path <folder>` |
| Só alguns checks | `bash scripts/validate.sh --path <dir> --only secrets,markdown` |
| SonarQube, quando quiser | `/validate <dir> --sonar` |

Os checks ficam em `docker/compose.yaml`, com versão e digest fixos. Um check que já passou para o mesmo conteúdo aparece como `CACHED` e não roda de novo; `--no-cache` o força.

## Mudar o próprio workspace

- **Uma sessão nunca muda o core.** `AGENTS.md`, `rules/`, `scripts/`, `docker/`, `docs/` e `tools/` são só leitura: num workspace instalado os arquivos são só leitura no disco, o Claude Code recusa a edição e o hook recusa a escrita, um `chmod`, um `chown` e um `git init` ali. A raiz do workspace não é um repositório git: `custom/` e cada projeto são. As suas próprias ferramentas vão para `custom/tools/` (`bash scripts/init-repo.sh --type tool`). Quando uma regra atrapalha, o Claude escreve a proposta em `custom/docs/lessons.md` e avisa você.
- **Atualizações:** uma release nova chega ao workspace só por `aiwp update`, num terminal sem sessão aberta, que substitui só os arquivos do core que mudaram ([O registro e a atualização](#o-registro-e-a-atualização)). Abrir com `aiwp` só diz que existe uma.
- **Quem muda o produto:** um pull request para o repositório do produto, mantido a partir da raiz dele.
- **As suas próprias regras:** o `/rules` mostra as regras que uma sessão carrega, com de onde vem cada uma, e desliga regras, skills e agentes do core, substitui uma regra do core ou acrescenta a sua, em `custom/rules-config.json` e `custom/my-rules/`; o core obrigatório sempre carrega. Você também pode editar esses arquivos à mão. Uma mudança chega às próximas sessões, nunca à aberta. Um workspace que ainda tem `custom/rules/`: renomeie com `git -C custom mv rules my-rules`.
- **Um workspace mais antigo:** o `/import-workspace <folder>` traz o trabalho dele, sem nunca mudá-lo: um script o lê e pergunta ao Claude só o que precisa de julgamento (este repositório é um projeto, de qual projeto, POC ou ferramenta trata um item do backlog), cada pergunta com a sua evidência. As pastas sem repositório próprio (código encontrado pelos arquivos, não só um manifest; um projeto em partes é uma pasta) chegam a você em três rodadas de caixas de seleção, POCs, depois ferramentas, depois projetos, cada uma com a evidência em uma linha (tamanho, tipos de arquivo, manifests, quanto histórico o próprio repositório do workspace antigo tem dela): o que uma rodada leva sai das seguintes, e o que nenhuma leva fica para trás. Um repositório próprio fora da pasta de projetos também entra nas rodadas. O que você leva é o projeto: ele é copiado inteiro, como está, com todo repositório e worktree dentro dele (nenhum é perguntado ou copiado por si), e trazido: um projeto como um novo repositório local em `projects/` sem remoto (acrescente um antes de normalizá-lo), com o histórico que o próprio repositório do workspace antigo tem daquela pasta quando os objetos estão inteiros; uma POC ou ferramenta para o repositório do seu tipo, `custom/pocs/` ou `custom/tools/`, com a linha no índice e o histórico do próprio repositório quando houver: um tipo ainda sem repositório ganha um, com os itens na `developer`; um tipo cujo repositório existe os recebe num clone de trabalho, num commit em `feat/import-<slug>`, a branch enviada pelos hooks do clone como qualquer trabalho, e eles entram pelo seu `/merge` desse trabalho. Só o que pode ser commitado é: os arquivos `.env`, chaves, arquivos ignorados, pastas de build e arquivos que o gitleaks marca ficam na cópia, não commitados, listados por caminho no `.git/info/exclude` (de um clone de trabalho, também copiados para `custom/<type>/<name>/` e listados ali) e nomeados no plano, os valores nunca mostrados; um histórico vem inteiro, com o que o gitleaks encontra nele nomeado no pedido de trabalho pendente do projeto (no `custom/`, um histórico com achado fica num ref local que nenhum push leva; todo outro ref do repositório de uma POC ou ferramenta, branches, tags e entradas de stash, vai para refs locais do `custom/` que nenhum push leva, a pasta git, os worktrees e os clones de trabalho copiados inteiros sob `projects/.imported/.custom/`, e as branches dos clones de trabalho que não estão nele em refs locais do `custom/` também). Um destino pode ser renomeado (`answer <C-n> <kind> --name <name>`). Uma pasta só de documentos é julgada pela lista de arquivos, nenhum aberto. Você recebe um plano: cada projeto com para onde vai, o tamanho e `import` ou `skip` (deixe de fora os pesados de que não precisa), as branches dos worktrees e clones de trabalho que vêm junto, o trabalho pendente (cada repositório é copiado inteiro, com os arquivos não commitados, stashes e toda branch; os worktrees e clones de trabalho são copiados sob `projects/.imported/`; os hooks e settings que rodariam um comando são desativados nas cópias, também os de um submódulo, de um repositório bare ou aninhado, de modo que nada numa cópia roda; um pedido por projeto lista o que veio para revisão), os links (todo link continua link: um que nomeia um lugar que a importação copia é apontado para a cópia; um que nomeia outro lugar, no workspace antigo ou fora dele, é uma pergunta para você, uma por lugar, recomendando trazê-lo para o workspace, ou manter o link como está, ou removê-lo; um link de uma pasta git nunca é mantido apontando para fora; o plano pode ser escrito com um em aberto, e o apply espera a sua resposta; o plano lista todo link com o alvo antes e depois, o pedido de trabalho pendente cada um com o que recebeu, e nenhuma escrita da importação segue um link para fora do workspace), os itens do backlog que viram pedidos (perguntados depois das rodadas, para que um item sobre uma pasta que você levou, POC, ferramenta ou projeto, a mantenha como seu projeto), o que não é importado, e toda pasta do workspace antigo num balde (trazida, própria, rascunho, deixada para trás com o motivo). Ele termina convidando ajustes nas suas palavras ("X is a tool", "leave Y"): o plano é escrito de novo, e nada é aplicado até você confirmar. Um workspace copiado de outra máquina, ou um snapshot tirado enquanto o git escrevia, é tratado como está: worktrees cujos ponteiros nomeiam o caminho antigo são contados uma vez com a branch e apontados para a cópia, e refs para um objeto ausente vêm como estão, nomeados. As regras dele são só listadas: foram escritas para outra forma de trabalhar e poderiam bloquear esta; traga uma à mão com `/rules add` se valer a pena. Nada é escrito antes de você confirmar, e o `custom/` não é enviado; um repositório cujo remoto é um caminho local o mantém, e o apply o nomeia no fim. Depois `/normalize-projects <project>` leva cada projeto aos padrões do workspace.
- **Lições:** quando algo dá errado por causa de como o trabalho foi feito, o Claude escreve uma linha datada em `custom/docs/lessons.md`. Esse arquivo não é carregado nas sessões. Revise-o de tempos em tempos e decida, linha por linha: vira um hook (sem exceção permitida), uma frase numa regra, ou sai.
- **Antes de acrescentar uma regra, pergunte:** o Claude já faz certo sem ela? Um hook pode garanti-la? Se a resposta a qualquer uma for sim, a regra não entra.

## Quando algo dá errado

| Sintoma | O que fazer |
| --- | --- |
| O Claude editou o que não devia | `/rewind`, ou Esc duas vezes; num clone, `git restore <file>` como último recurso |
| Um comando, uma skill ou um subagente não aparece | `bash scripts/setup-claude.sh` e reinicie a sessão |
| O hook pergunta ou recusa onde não devia | escreva em `custom/docs/lessons.md`; o conjunto está em `scripts/guard-bash.py` (`bash scripts/guard-bash.sh --help`) |
| "NOT pushed" no clone | o hook pre-push recusou (um segredo, um `.env`) ou o remoto não respondeu: leia a saída, reescreva a branch no clone se preciso, e rode `aiwp-cmds.sh push` |
| "The secret scan did not run" | o Docker não respondeu: inicie o Docker e rode `aiwp-cmds.sh push`; o commit fica no clone até lá |
| Caixa "DOCKER NETWORK CONFLICT" ou "DOCKER PUBLISHING BLOCKED", ou `aiwp-cmds.sh` sai com 3 | uma rede ou um address pool do Docker colide com a rede da máquina: escolha `1. Fix` ou rode `aiwp network --fix` ("Docker e a rede da máquina") |
| A publicação no Docker deu errado | `bash scripts/aiwp-cmds.sh rollback <repo>` volta à imagem anterior da stack final; a cópia de uma tarefa não tem rollback: rode `up <work>/<clone>` de novo |
| `heavy-run.sh` saiu com 75 | nada rodou: a máquina não chegou a 85 °C em 30 minutos. A saída tem a última leitura; rode de novo depois |
| O gate recusou a fase 2 | a base se moveu, ou o clone mudou depois da fase 1: o gate roda de novo |
| Uma regra bloqueia a solução mais simples | o Claude para e mostra as opções. Você pode sobrepor qualquer regra |

## Onde está cada coisa

| O quê | Onde |
| --- | --- |
| O que vale em toda sessão | `AGENTS.md` |
| Regras por assunto | `rules/*.md` |
| Subagentes e comandos | `rules/agents/`, `rules/skills/` |
| Hooks e permissões | `rules/agents/settings.json`, `scripts/guard-bash.sh`, `scripts/guard-subagent-model.sh`, `scripts/aiwp-cmds.sh` (os hooks dos clones e o `Stop`) |
| Scripts | `scripts/README.md` |
| Ferramentas de validação | `docker/README.md` |
| Decisões | `docs/decisions/` |
| Lições | `custom/docs/lessons.md` |
| Pedidos escritos | `custom/requests/` (na camada custom) |
| Pedidos (`to-do/`, `doing/`, `dev/`, `qa/`, `main/`), planos, o archive | `custom/requests/`, `custom/plans/`, `custom/archive/`, consultados por `bash scripts/aiwp-cmds.sh index` (`rules/index.md`) |
| Empresa: nuvem, identidade visual, projetos e portas | `custom/` (`custom/README.md`) |
| Clones de trabalho, worktrees e rascunhos: o que não existe em nenhum outro lugar | `.work/` (fora do git; os clones em `.work/clones/<work>/`, `aiwp-cmds.sh status`) |
| Arquivos temporários, apagáveis a qualquer momento | `tmp/` |
| O registro de uso, quando ligado (`scripts/usage-log.py status`) | `logs/usage/` |
