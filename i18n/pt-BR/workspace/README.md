<!-- source: workspace/README.md sha256:e305ff4176910b27e1ec460a871ab87730e6cb8da67ad22737ab1957b634a57a -->

# Claude CLI Agents Workspace

<p align="center"><img src="../../../workspace/assets/logo.png" alt="Claude CLI Agents Workspace" width="320"></p>

Um workspace para desenvolver com o **Claude Code CLI**: você diz **o que** quer, e o Claude decide **como**, trabalhando num clone isolado onde tudo é livre. A verificação pesada e as perguntas para você ficam num lugar só: o gate que leva o trabalho para a base do projeto.

> **Feito para a CLI.** Hooks, permissões, skills e o nome das sessões foram desenhados e testados no Claude Code de terminal (`claude`). O app do Claude (desktop ou web) e as extensões de IDE provavelmente conseguem abrir o workspace, mas podem tratar hooks, permissões e comandos de outro jeito; ali, o que este README descreve não é garantido.

## Faça parte

Este workspace nasceu do uso diário: de errar, medir e simplificar. Ele fica melhor a cada pessoa que o usa num projeto de verdade.

Encontrou um jeito melhor de fazer algo? Corrigiu um defeito? Escreveu um hook que poupa perguntas, uma regra mais clara, uma ferramenta útil? **Compartilhe** com um pull request para o repositório do produto (o README dele explica como).

- **Bug ou ideia:** abra uma issue com o que aconteceu, o que você esperava e como reproduzir.
- **O que é seu fica com você:** empresa, projetos, identidade visual e pedidos ficam na sua camada custom (`custom/`), nunca num pull request.
- **Regra nova:** prefira um hook ou um script testado a mais texto, e diga o que a mudança acrescenta ou tira de toda sessão (um passo, uma pergunta, texto carregado).

## Quick start

Do zero até o primeiro trabalho mesclado, em seis passos.

**Do que você precisa:**

- **Linux.** No Windows, só pelo **WSL2**: instale uma distribuição Linux (Ubuntu, por exemplo) e faça tudo de dentro dela, com a mesma estrutura do Linux. O workspace, os projetos, o Docker e o `claude` ficam no sistema de arquivos do WSL (`~/...`), nunca em `/mnt/c`. Não há versão nativa para Windows.
- O Claude Code CLI instalado e com login feito: `claude` abre uma sessão.
- `git`, Docker Engine (28 ou posterior para a cópia Docker de uma tarefa), `bash` e `python3`. O instalador instala o Docker por padrão (Colima com o Homebrew no macOS, Docker CE com `get.docker.com` e `sudo` no Linux e no WSL) e define os address pools dele; você pode seguir sem ele, e o que precisa do Docker avisa.
- **Opcional, mas muito importante: a stack de observabilidade** (`tools/observability/`, um Grafana local em <http://localhost:3000>). O workspace funciona sem ela, mas é ela que mostra o que cada sessão custa, em tokens, tempo e modelo, e `scripts/performance/measure.py` só mede com ela no ar. Sem medição, não há como saber se uma mudança nas regras melhorou ou piorou o trabalho. Com a sua sessão aberta (passo 4), rode `/run-tools` e marque Observability, depois siga o README dela para ligar a telemetria do Claude Code.
- **Recomendado: o [Claude in Chrome](https://claude.com/chrome)**, a extensão que deixa o Claude abrir páginas no seu Chrome, clicar, ler o console e tirar capturas de tela. Com ela, o Claude valida layouts e fluxos de tela sozinho, como uma pessoa faria à mão (`/pilot auto`). Instale a extensão no Chrome e conecte-a na sessão com `/chrome` ([como usar](https://code.claude.com/docs/en/chrome)). Ela não funciona no WSL: no Windows, esses testes ficam com você (`/pilot manual`).

### 1. Crie o seu workspace

O instalador do repositório do produto (o README dele) instala o comando `aiwp` e cria o seu workspace: ele pergunta a pasta, que precisa ser nova ou vazia (ou a recebe como argumento ou em `AIWP_WORKSPACE`). Para criar outro:

```bash
aiwp new ~/my-workspace
cd ~/my-workspace
```

O core do workspace é só leitura, e a raiz do workspace não é um repositório git: `custom/` e cada projeto são os repositórios. Todo workspace está no registro da pasta de dados (`aiwp list`; `aiwp forget <folder>` tira uma entrada e nunca toca na pasta). As releases novas chegam só por comando: o `aiwp update`, num terminal sem sessão aberta, lista os workspaces registrados e pergunta se atualiza todos, escolhe quais ou cancela; ele troca só os arquivos do core que mudaram, e o seu `custom/`, `projects/`, `.work/` e `tmp/` nunca são tocados, a não ser na única mudança do trabalho que uma versão anterior guardava em `tmp/` para `.work/` ([uso](docs/usage.md#o-registro-e-a-atualização)). O `aiwp` só avisa quando há release nova. Quando uma sessão começa e há uma release nova, o Claude avisa; feche a sessão e rode `aiwp update` num terminal (o Claude nunca o roda: ele muda as regras da sessão aberta).

Para remover um workspace, devolva antes a permissão de escrita, já que o core é só leitura: `chmod -R u+w <folder> && rm -rf <folder>`. A sua camada custom e os seus projetos vão junto: faça push deles antes.

### 2. Ligue a sua camada custom

A camada custom é um **repositório privado e seu**, que guarda o que não é de mais ninguém: a sua empresa, a nuvem e o tenant, a identidade visual, a lista dos seus projetos, os pedidos (pendentes, em qa, em produção), as lições, as suas próprias POCs (`custom/pocs/`) e ferramentas (`custom/tools/`), cada tipo num repositório que ela ignora, os seus contêineres gerais (`custom/my-dockers/`) e os arquivos `.env` preenchidos (`custom/env/`, nunca commitados). Crie um repositório vazio no seu servidor git: o `aiwp new` pede a URL dele (ou a recebe com `--custom <url>`) e o clona em `custom/`; um repositório vazio ganha um esqueleto e um primeiro commit.

Quer só experimentar? Deixe a URL vazia: o `aiwp new` cria um repositório local com o esqueleto, e você pode dar um remoto depois (`git -C custom remote add origin <url>`). O que vai na camada está em `rules/rules.md`, seção "Custom layer".

### 3. Traga um projeto

Um projeto que já existe, na sessão (passo 4): `/normalize-projects --from <url of your project or its folder> --name my-app`. Ele clona o projeto em `projects/my-app` e o normaliza (como funciona: [docs/usage.md](docs/usage.md), "Projetos"). Um projeto que você clona à mão, ou uma POC que você move para `custom/pocs/`, também serve: a sessão avisa que ainda não é um projeto do workspace e pede para normalizar.

A `developer` é a base de trabalho; a normalização a cria quando o remoto não tem, depois de perguntar. Projeto novo: `bash scripts/init-repo.sh --type project --name my-app`, já marcado como projeto do workspace.

### 4. Abra a sessão na raiz

```bash
aiwp
```

O `aiwp` confere se há release nova (nunca atualiza), roda o `scripts/setup-claude.sh` e inicia o `claude`; os argumentos para o `claude` vão depois de `--`.

O `setup-claude.sh` também define `AIWP_COMPONENTS` para a sessão: a pasta `scripts/components/`, cujos programas a área de trabalho (`scripts/aiwp-cmds.sh`) roda. Para rodar esse script no seu próprio terminal, exporte-a antes: `export AIWP_COMPONENTS=<workspace>/scripts/components`.

Sempre na raiz do workspace, mesmo para trabalhar num projeto: é ali que as regras e os hooks valem. Recomendado: o auto mode do Claude Code. O workspace deixa para ele o julgamento do que é destrutivo e guarda nos hooks só o que nunca pode acontecer. O Claude responde no seu idioma preferido, perguntado quando o workspace é criado (a configuração `language` do Claude Code), ou, na falta dele, no idioma em que você escreve.

Um workspace novo começa no modo `assisted`: nos momentos em que um iniciante costuma errar o fluxo (um push para a `main`, uma mudança direto em `projects/`, uma sessão longa), o Claude mostra uma caixa curta dizendo o que está para acontecer, por quê, e o jeito do workspace, depois pergunta: continuar, não mostrar mais esse tipo nesta sessão, ou fazer do jeito melhor. As caixas nunca mudam o que é permitido. `/pilot auto` as desliga de vez; `/pilot assisted` as traz de volta.

### 5. Peça

```text
no my-app, cria um endpoint GET /health que responde 200 com a versão da aplicação
```

O Claude pergunta só o que impede de começar e abre um clone em `.work/clones/<date>-<subject>/my-app/`. Ele diz o caminho e trabalha só ali, com testes. Cada commit vai sozinho para o remoto, depois de uma varredura de segredos.

### 6. Leve para a base

```text
/merge
```

O `/merge` não recebe argumento: ele leva todo clone pronto desta sessão, todos num único `/merge`, cada um para a branch que o tipo dele indica (`developer` para uma branch comum). O gate traz a `developer` atualizada, roda o teste da diferença (os testes que o `scripts/execute-before-commit.sh` nomeia com a base) e as validações, procura segredos, mostra o que sai da base e pede uma revisão contra o seu pedido. Você só é perguntado se aparecer algo que o pedido não explica. Depois, a `developer` avança exatamente para o commit que passou. O `/merge` também escreve as entradas do `CHANGELOG.md` do projeto sob `Unreleased`, sem versão, antes do gate.

**Depois:** para pedidos maiores, monte o pedido com `/new-request` e rode com `/request`; a sessão ganha o nome do pedido (`acmep-rq-login-sso`), depois `acmep-rq-done-login-sso` quando ele termina e `acmep-rq-closed-login-sso` depois do merge, assim a lista de sessões mostra onde está cada pedido; uma sessão sem pedido é `ai-acmep-01`, `ai-acmep-02`... Aqui `acmep` é a tag do workspace, que o `aiwp new` pergunta; sem tag, os nomes são `rq-login-sso` e `ai-workspace-01`. O guia completo está em [docs/usage.md](docs/usage.md).

## Como funciona

1. **Pergunta ou leitura:** o Claude responde; nada é aberto.
2. **Mudança num projeto ou numa POC:** um clone em `.work/clones/` (`bash scripts/aiwp-cmds.sh open`). Lá dentro o Claude trabalha sem perguntar (commit, rebase, reset, a cópia Docker da própria tarefa), e a branch está sempre no remoto: um hook não deixa a resposta terminar com commit só na máquina.
3. **Base:** `/merge`, digitado só por você, passa pelo gate, em duas fases (verificação, revisão contra o pedido, merge do commit verificado). Uma tarefa termina com a sua cópia Docker publicada e um quadro de fechamento: endereços, o que testar, e `/merge` ou `close --discard`.
4. **Ondas:** num plano em etapas, cada etapa fecha com um commit, um pedido de retomada em `custom/requests/` e um quadro do que foi feito e do que falta. A próxima etapa começa numa sessão nova.

## O que nunca acontece sem você

- **`projects/` fica na `developer` e só muda pelo gate.** Um hook recusa qualquer escrita git em `projects/` ou no core fora dele.
- **Homologação, produção e nuvem só a seu pedido.** Todo projeto segue o git flow `developer` → `qa` → `main`: a `qa` só anda por `/promote qa` (uma candidata `vX.Y.Z-rc.N`) ou por um fix de `qa`, a `main` só por `/promote main` (a `vX.Y.Z` final da candidata que você homologou) ou por um fix de `main` (um patch): `/bugfix qa|main` abre e trabalha o fix, sem publicar nada, e `/bugfix --merge` o publica, cada um digitado por você; sob a sua ordem, as branches, merges, pushes e tags daquela operação rodam sem mais perguntas, dentro das travas do flow. O flow termina com a tag e não faz deploy de nada. Uma publicação ou um deploy de qualquer tipo (um pacote num feed, uma imagem num registry, uma aplicação numa nuvem) acontece quando você pede, num pedido ou numa mensagem, a partir de qualquer branch: cada comando que alcança outro sistema segue o modo de permissão do Claude Code, e o Claude lê de volta no destino o que foi antes de dizer que está feito. O Terraform só aplica com `bash scripts/aiwp-cmds.sh apply`, a partir da `main` e com o plano confirmado.
- **Apagar banco de dados pede a sua confirmação**: volume do Docker, `DROP`, `dropdb` e afins.
- **O Docker nunca toma a sua rede:** a sessão confere o Docker contra a rede da máquina no início e oferece a correção (`aiwp network --fix`); enquanto durar um conflito, nada é publicado no Docker, e o Claude nunca muda a rede da máquina (`docs/usage.md`, "Docker e a rede da máquina").
- **A cópia Docker de uma tarefa é livre:** `bash scripts/aiwp-cmds.sh up <work>/<clone>` a publica no seu próprio grupo `agent_`, nas portas 61000-65535, nunca sobre a stack final. A stack final só muda por `/docker-deploy`, que antes marca as imagens substituídas; `rollback <repo>` volta para elas.
- **Segredo não sai da máquina:** a varredura roda antes de cada push e de novo no gate.
- **A sessão não altera o workspace:** regras, scripts, hooks e ferramentas são só leitura e só mudam com uma release nova. O `guard-bash` recusa um `chmod`, `chown` ou `git init` que alcance o core, e `aiwp update`, `rollback`, `repair`, `forget` e a abertura dentro de uma sessão.
- **O resto segue o modo de permissão do Claude Code.**

Os hooks: `scripts/guard-bash.sh` (git, Terraform, banco, segredo, o core só de leitura; `--help` lista tudo), `scripts/release-notice.sh` (no início da sessão, avisa quando há release nova), `scripts/guard-subagent-model.sh` (o modelo de cada subagente), o hook `Stop` de `scripts/aiwp-cmds.sh` (commit fora do remoto), `scripts/session-title.py` (o nome da sessão, no início e a cada prompt, e o aviso sobre um projeto citado na mensagem que não tem marcador ou está desatualizado), `scripts/prompt-log.py` (o registro dos prompts; no início da sessão, o resumo do último dia) e `scripts/ask-question-format.py` (a verificação de que toda pergunta que o Claude faz a você, montada pela skill de perguntas `/question`, está no modelo do seu tipo: uma decisão, com o problema, um exemplo real, as alternativas com o seu resultado, uma recomendação e a decisão; uma confirmação; uma escolha; uma seleção; um pedido de informação). O desenho: [docs/decisions/0001-base-design.md](../../../workspace/docs/decisions/0001-base-design.md).

## Comandos

| Comando | Faz |
| --- | --- |
| `/merge` | Leva todo trabalho pronto dos clones desta sessão, sem parâmetro, cada um para a única branch que o tipo dele indica (`developer` para uma branch comum), pelo gate, escrevendo as entradas do `CHANGELOG.md` sob `Unreleased`; nunca promove e nunca faz deploy |
| `/promote qa [<project>...]` | Promove a última versão da `developer` para `qa` nos projetos que você escolher e nos de que eles dependem: a versão candidata `vX.Y.Z-rc.N` com a sua seção no `CHANGELOG.md`, o build, a `qa` por fast-forward e a tag, depois o teste da diferença e a revisão da integração na candidata publicada; devolve a tag e o commit para o deploy |
| `/promote main [<project>...]` | Promove a candidata homologada de `qa` para produção: a versão final `vX.Y.Z`, as dependências tornadas finais, as suítes completas (só o que mudou e o que isso afeta, tudo consolidado), uma revisão final por projeto, a `main` por fast-forward (um pull request quando a `main` é protegida) e a tag, depois o ciclo fechado em `qa` e `developer` |
| `/bugfix qa\|main [<description>]`, `/bugfix --merge [<work>]` | Corrige `qa` ou a produção a partir da sua última versão, em todo repositório que o fix toca como uma unidade: `/bugfix qa\|main` abre e trabalha o fix, sem publicar nada; `/bugfix --merge` o leva até o fim sem pergunta: o gate e uma revisão de todos os seus repositórios antes de qualquer push, uma nova candidata `rc.N` ou um patch `vX.Y.(Z+1)` com a sua tag em todo repositório ou em nenhum, o fix descido `main` → `qa` → `developer` sem revisão no caminho, e os seus trabalhos fechados |
| `/changelog-update [<project>... \| custom]` | Numera os grupos que esperam no `Unreleased` de um changelog em versões datadas no fluxo normal, sem promoção nem tag: um clone de trabalho, um pedido em `doing` listando as versões, o arquivo conferido, depois `/merge`; só quando você pede |
| `/docker-deploy [developer\|main] [<repo>]` | Atualiza a stack Docker local final a partir da `developer` ou da `main`, com tags de rollback e nenhum volume apagado; só a seu pedido |
| `/commit [--all] [--repo <dir>]` | Um commit por mudança lógica, num clone ou no `custom/` |
| `/push [--repo custom \| <work>/<clone>]` | Envia o `custom/`, ou reenvia um clone cujo push automático falhou |
| `/validate [folder] [--only <checks>] [--sonar]` | Roda as validações em Docker e, opcionalmente, o SonarQube |
| `/draft-prompt [screen] [text \| file]` | Organiza um texto solto (ditado, transcrito, digitado às pressas) num plano no seu idioma, com as lacunas como perguntas; salva em `custom/plans/planning/` com a criticidade e a prioridade no índice, numa branch de trabalho do `custom/` que o `/merge` leva para o `custom/`, ou só o imprime com `screen`; `--drop <name> [reason] [--by <name>]` abandona um plano ainda em planejamento, sem perguntar nada |
| `/new-request [ideas \| plan \| file]` | Transforma as suas ideias, ou um plano do `/draft-prompt`, num pedido do tamanho certo (ajuste, funcionalidade ou sistema), com o modelo e o effort de cada etapa; pergunta só o que bloqueia, salva em `custom/requests/to-do/` com a sua entrada no índice, numa branch de trabalho do `custom/` que o `/merge` leva para o `custom/`, e mostra um resumo; `--status` lista o que existe, só leitura (`to-do` na ordem do `next`; `--doing`, `--open`, `--done`, `--archive <days>`) |
| `/request [name \| path \| text]` | Roda um pedido escrito a partir do primeiro passo não feito, ou faz na hora o que você digitou, um passo de cada vez dado por um programa (`bash scripts/flow.sh`), registrando o início e o fim de cada passo, e nomeia a sessão pelo pedido (`<tag>-rq-<words>`, depois `<tag>-rq-done-<words>` com o quadro de fechamento); o `/merge` o move para `dev` (a sessão `<tag>-rq-closed-<words>`), o `/promote qa` para `qa` e o `/promote main` para `main`; `--status` mostra o que esta sessão está fazendo (passos, percentual, tempo e previsão); `--drop <name> [reason] [--by <name>]` abandona um pedido pendente, sem perguntar nada |
| `/archive [--plans \| --requests] [--days N]` | Move os pedidos em produção e os planos promovidos há mais de N dias (padrão 7) para `custom/archive/`, listados antes, num commit; só quando você pede, e nada ali é lido a menos que você peça |
| `/rename-workspace <text>` | Dá a esta sessão o nome `<tag>-rq-<text>` (minúsculas, sem acentos, palavras unidas por hífens; `-02` quando outra sessão aberta já o tem); não abre nada, e oferece um clone com uma branch das mesmas palavras |
| `/profile <developer\|architect\|qa\|reviewer> <task>` | Roda uma tarefa em exatamente um perfil, nesta sessão, até ela terminar ("profile `<x>` ended"); recomenda-se uma sessão nova depois. O reviewer aqui não é aprovação do gate. Atalhos: `/profile-dev`, `/profile-architect`, `/profile-qa`, `/profile-reviewer` |
| `/rules [exclude <name> \| include <name> \| add <subject> \| replace <rule> \| lessons]` | Mostra as regras, skills e agentes que uma sessão carrega e de onde vem cada um; desliga ou liga os do core, substitui uma regra do core ou adiciona a sua, em `custom/rules-config.json` e `custom/my-rules/` (o core obrigatório sempre carrega); `lessons` propõe regras próprias a partir das lições marcadas |
| `/pilot [assisted\|auto\|manual]` | Mostra ou troca o modo: `assisted` (o padrão de um workspace novo: o Claude faz os testes que um humano faria à mão e explica o fluxo em caixas curtas), `auto` (o mesmo, sem as caixas) ou `manual` (você faz esses testes, só nesta sessão); `assisted` e `auto` viram o seu padrão |
| `/local-env [folder]` | Cria ou completa o `.env` preenchido a partir do `.env.example`, sem mostrar valores: para `docker/`, `docker/sonar/` e uma ferramenta de `tools/`, em `custom/env/<name>.env` |
| `/run-tools [--down [tool...]]` | Caixas de seleção com as ferramentas locais desta máquina (observabilidade, os simuladores, o console do Azurite, o console de contêineres desta máquina); inicia as que você marcar, num grupo compose só, depois de dizer o que falta a cada uma; `--down` para |
| `/my-docker [--down [stack...]]` | Caixas de seleção com os seus contêineres gerais, as stacks de `custom/my-dockers/` (Postgres, Redis...: um projeto compose cada, `my-dockers-<stack>`); inicia as que você marcar, depois de dizer o que falta a cada uma, e recusa uma stack cujo bind mount seja absoluto ou fora da sua pasta; `--down` as para, mantendo volumes e imagens |
| `/normalize-projects [<project>... \| --from <url \| folder> [--name <path>]]` | Lista o estado de cada projeto e POC; ou analisa cada um que for nomeado (quatro analistas, um plano que você aprova, o idioma da documentação dele) e o migra numa branch testada, com tags de checkpoint, para a `developer`, e cria a `qa` no remoto (a adoção do git flow); vários projetos rodam em paralelo (no máximo 3 por vez), com toda aprovação pedida por projeto, e terminam num único `/merge` |
| `/import-workspace <folder>` | Traz o trabalho de um workspace seu mais antigo, sem perder nada e sem mostrar segredo: os repositórios dele copiados inteiros para `projects/` (você escolhe quais, vendo o tamanho de cada um; todo ref, stash e arquivo não commitado mantido, nada deles executado), os worktrees e clones de trabalho copiados junto, as branches deles, o trabalho pendente e o backlog como pedidos (um item sobre um projeto, POC ou ferramenta que ele traz o mantém como seu projeto); as pastas sem repositório próprio e os outros repositórios dele, que você classifica como POC, ferramenta ou projeto em rodadas de caixas de seleção, copiados inteiros e trazidos com o histórico quando houver um (um projeto como um novo repositório local, uma POC ou uma ferramenta para o repositório do seu tipo, `custom/pocs` ou `custom/tools`, criado quando ainda não existe, senão por um clone de trabalho que você leva com `/merge`; só o que pode ser commitado é, o resto fica local); toda pasta contabilizada no plano; as regras dele são listadas, nunca importadas |
| `/question [text]` | Faz a você cada pergunta do texto, ou da última resposta do Claude, montada no modelo do seu tipo (uma decisão, uma confirmação, uma escolha, uma seleção, um pedido de informação) e no seu idioma; toda pergunta que o Claude faz passa por ele (`rules/questions.md`) |
| `/bug-report <what happened> \| --gather <since> [<until>]` | Escreve um relatório de um problema (o seu texto, a hora, a sessão, a operação, a versão exata, os últimos erros, o sistema operacional; sem segredo) em `custom/bug-reports/`; `--gather` junta os relatórios de um período num documento por severidade |

A área de trabalho tem o seu próprio comando: `bash scripts/aiwp-cmds.sh --help` (`open`, `start`, `run`, `status`, `push`, `record`, `close`, `up`, `down`, `deploy`, `rollback`, `gate`, `promote`, `prove`, `bugfix`, `apply`, e `developer`, `qa`, `checkpoint`, `bring`, `bring-branch` para a normalização e a importação, entre outros). Os comandos do próprio Claude Code continuam valendo: `/rewind`, `/rename`, `/usage`.

## Projeto de prompts

Para escrever pedidos fora da sessão de desenvolvimento, crie um projeto no Claude só para isso: cole nas instruções dele tudo o que está abaixo do marcador `<!-- paste below -->` de `rules/request-writing.md` e conecte a pasta do workspace como referência. O `/new-request` segue o mesmo arquivo dentro do workspace.

## Ambiente local

- Validação em Docker: `bash scripts/validate.sh --help`. SonarQube, opcional: `bash scripts/sonar.sh --help`.
- Medição de desempenho do workspace: `python3 -I -B scripts/performance/measure.py --name <name>` (com a observabilidade no ar) grava `custom/performance/<date>-<name>.md`, comparando com a medição anterior e com as últimas cinco.
- Tarefas pesadas de CPU ou GPU (gráficos, renderização 3D) passam por `bash scripts/heavy-run.sh`, que espera a máquina esfriar; testes e builds rodam direto.
- Ferramentas em `tools/`: o Grafana local para a telemetria do Claude Code (`tools/observability/`, em <http://localhost:3000>), os consoles de contêineres, os simuladores de login e de Safe Browsing, o console do Azurite, o relatório de uso e o alerta de Fable. Cada uma tem o seu README ([tools/README.md](tools/README.md)); o `/run-tools` as inicia, as de contêiner num projeto compose só, `claude-cli-agents-tools`. As que aceitam configurações leem `custom/env/<name>.env` (`/local-env tools/<name>`) e `custom/config/<name>/`. As suas próprias ferramentas ficam em `custom/tools/`, um repositório com todas elas (`bash scripts/init-repo.sh --type tool`).

## Estrutura

- `AGENTS.md`: ponto de entrada do Claude (carregado pelo `CLAUDE.md`). O que vale em toda sessão, em uma página.
- `rules/`: regras por assunto, os subagentes (`rules/agents/`), os comandos (`rules/skills/`) e a configuração de hooks e permissões (`rules/agents/settings.json`).
- `scripts/`: a área de trabalho, o gate, os hooks, a validação e a criação de repositórios (catálogo em [scripts/README.md](scripts/README.md)); em `scripts/components/`, os componentes que a área de trabalho roda.
- `docker/`: ferramentas de validação em contêiner.
- `docs/`: guia de uso, visão geral e registros de decisão.
- `assets/`: o logo do projeto (`logo.png`, `logo-white.png`) e o ícone recortado dele (`icon.png`).
- `tools/`: as ferramentas locais do produto, parte do core.
- `templates/`: os formulários que você copia e preenche: um pedido funcional (`templates/request.md`), cujo menor tamanho, um ajuste, também guarda uma ideia; e `templates/docker-fix-request.md`, o pedido que o `aiwp docker-fix` preenche e registra para você.
- `VERSION` e `CHANGELOG.md`: a release instalada e o que cada release mudou.
- `projects/`: um repositório git independente por projeto, nunca parte do core.
- `custom/`: a sua camada custom, um repositório git próprio, com as suas POCs em `custom/pocs/` e ferramentas em `custom/tools/` (um repositório por tipo, que ela ignora), os seus contêineres gerais (serviços compartilhados e imagens de terceiros, uma stack por pasta) em `custom/my-dockers/`, e os arquivos `.env` preenchidos em `custom/env/` (ignorados pelo git). As medições de desempenho ficam em `custom/performance/`. O registro dos prompts, por projeto e por semana, fica fora dela, em `logs/prompts/` na raiz do workspace, nunca versionado (`scripts/prompt-log.py`).
- `.work/`: o que não existe em nenhum outro lugar, fora do git: os clones de trabalho (`.work/clones/`, um por pedido), os worktrees (`.work/worktrees/`) e o pedido padrão do `/request` (`.work/request.md`); e o que uma stack, um playground ou uma promoção em execução usa (`.work/deploy/`, `.work/playgrounds/`, `.work/release-tests/`).
- `tmp/`: só arquivos temporários; pode ser apagado a qualquer momento, mesmo com algo em execução.
