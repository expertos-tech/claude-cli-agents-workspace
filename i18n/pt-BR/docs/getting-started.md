<!-- source: docs/getting-started.md sha256:87a28a03c71f134bb2795aa20f0719daa4e310dc0eb1eeb531f4059fd6a0b51f -->

# Primeiros passos

[English](../../../docs/getting-started.md) · Português (Brasil) · [Español](../../es/docs/getting-started.md)

## Requisitos

- **Linux ou macOS.** No **Windows, só pelo WSL2**: instale uma distribuição Linux (Ubuntu, por exemplo) e faça tudo de
  dentro dela, com a mesma estrutura do Linux. O workspace, os projetos, o Docker e o `claude` ficam no sistema de
  arquivos do WSL (`~/...`), nunca em `/mnt/c`. Não há versão nativa para Windows.
- `git`, `bash`, `python3` e Docker.
- O Claude Code CLI instalado e com login feito: `claude` abre uma sessão.
- **Opcional, mas importante: a stack de observabilidade** (`workspace/tools/observability/`, um Grafana local em
  <http://localhost:3000>). Ela mostra o que cada sessão custa em tokens, tempo e modelo; sem medição, não há como saber
  se uma mudança nas regras melhorou ou piorou o trabalho.
- **Recomendado: o [Claude in Chrome](https://claude.com/chrome)**, a extensão que deixa o Claude abrir páginas no seu
  Chrome, clicar, ler o console e tirar capturas de tela, para validar layout e fluxo de tela sozinho
  (`/pilot auto`). Ela não funciona dentro do WSL: no Windows, esses testes ficam com você (`/pilot manual`).

## Quick start

### 1. Instale e crie o workspace

```bash
curl -fsSL https://raw.githubusercontent.com/expertos-tech/claude-cli-agents-workspace/main/install.sh | bash
```

`curl | bash` roda o que o script tiver naquele momento. Para lê-lo antes de rodar:

```bash
curl -fsSL -o install.sh https://raw.githubusercontent.com/expertos-tech/claude-cli-agents-workspace/main/install.sh
less install.sh
bash install.sh
```

O instalador confere os pré-requisitos e diz o que falta. Ele clona o repositório na sua pasta de dados local, na tag
da release mais nova, põe o comando `aiwp` em `~/.local/bin` e em seguida cria o seu workspace com `aiwp new` e o
adiciona ao registro de workspaces.

O workspace precisa de um engine do Docker. Sem nenhum respondendo, num terminal o instalador oferece
`1) Install Docker` (o padrão) ou `2) Go on without Docker`; sem terminal, ele só avisa. Ele instala o Colima, o
`docker` e o `docker-compose` com o Homebrew no macOS, e o Docker CE com o script oficial de get.docker.com no Linux e
no WSL, que roda com `sudo` e pede a sua senha de administrador. Sem o Docker a instalação termina, e um recurso que
precisa do Docker avisa quando é usado. Com um engine respondendo, ele ajusta os address pools do Docker para uma faixa
que não colida com a sua rede (`10.213.0.0/16` em blocos `/24`, ou a próxima livre; a última,
`192.168.255.0/24` em blocos `/28`, para uma VPN que toma todo o `10.0.0.0/8`) e pergunta antes de reiniciar o Docker,
porque os contêineres em execução param. O `sudo` roda só para o Docker. O porquê: [Docker e a rede da
máquina](../workspace/docs/usage.md#docker-e-a-rede-da-máquina).

Ele pergunta onde o workspace vai, no terminal (funciona com `curl | bash`), conforme a pasta em que roda:

- **Uma pasta vazia:** `1) Install here` ou `2) Give another path`.
- **Uma pasta com conteúdo:** só o caminho, de uma pasta nova ou vazia. Uma resposta ruim é perguntada de novo.

Depois o `aiwp new` pede a URL do seu repositório custom: crie um repositório privado vazio no seu servidor git e
informe a URL. Um repositório vazio ganha um esqueleto e um primeiro commit; uma resposta vazia cria um repositório
local.

Em seguida ele pergunta o seu idioma preferido de comunicação, pelo nome em inglês (`portuguese`, `spanish`): o Claude
responde nele em toda sessão do workspace, mesmo quando roda um pedido escrito em inglês. Ele é salvo como a
configuração `language` do Claude Code no `.claude/settings.local.json` do workspace, que o `aiwp update` nunca toca.
Uma resposta vazia, ou uma instalação sem terminal, não define nenhum: o Claude então responde no idioma em que você
escreve.

Por último, ele pergunta a tag do workspace, de 3 a 5 letras minúsculas ou dígitos que começam os nomes das sessões
dele (`acmep-rq-login-sso`, `ai-acmep-01`), para você ver de imediato a qual workspace uma aba pertence. Uma resposta
vazia, ou uma instalação sem terminal, aceita a sugestão do nome da pasta (`ai-workspace-games` dá `games`); sem
sugestão, os nomes não têm tag. É a única linha do `.claude/workspace-tag`: edite-a para mudar a tag.

Para pular as perguntas, informe a pasta:

```bash
curl -fsSL https://raw.githubusercontent.com/expertos-tech/claude-cli-agents-workspace/main/install.sh | bash -s -- ~/my-workspace
AIWP_WORKSPACE=~/my-workspace bash install.sh
```

O argumento vence `AIWP_WORKSPACE`. Sem terminal e sem pasta, o instalador instala só a pasta de dados e imprime como
criar um workspace depois (`aiwp new <pasta>`). Rodar o instalador de novo atualiza a pasta de dados e nunca um
workspace: quem faz isso é o `aiwp update`. Quando a pasta de dados já está instalada, a pergunta também oferece só
atualizá-la (`3)`, ou um caminho vazio).

Para testar o produto ainda não lançado, `--developer` faz o checkout da branch `developer` em vez da tag da release
mais nova. Um instalador anterior à 0.2.0 não conhece a opção, então pegue o instalador da `developer` também:

```bash
curl -fsSL https://raw.githubusercontent.com/expertos-tech/claude-cli-agents-workspace/developer/install.sh | bash -s -- --developer ~/my-workspace
```

A opção vai antes ou depois da pasta e vence `AIWP_REF`. Essa instalação não é uma release, e a versão dela diz isso:
a tag mais nova antes dela, os commits depois dessa tag e o commit, por exemplo `0.2.0-rc.1+12.9cca36d`, na
instalação, no `aiwp list`, no `aiwp update`, no `aiwp version` e no início da sessão. O `aiwp update` só a leva para
uma release mais nova que o `workspace/VERSION` dela, nunca para um commit mais novo da `developer`. O instalador nunca
atualiza um workspace, então acompanhar a `developer` leva dois passos, num terminal sem sessão aberta no workspace: o
instalador com `--developer` de novo, de qualquer pasta, respondendo `3)` ou um caminho vazio (um caminho cria um
workspace novo ali), o que leva a pasta de dados ao commit mais novo da `developer`; depois `aiwp update`, que traz o
workspace ao commit da pasta de dados:

```bash
curl -fsSL https://raw.githubusercontent.com/expertos-tech/claude-cli-agents-workspace/developer/install.sh | bash -s -- --developer
aiwp update ~/my-workspace
```

Para voltar à release mais nova, rode o instalador sem `--developer` e depois `aiwp update`.

A candidata em homologação fica na branch `qa`, com a tag `vX.Y.Z-rc.N` ([releases](releases.md)). O instalador nunca
pega uma candidata por conta própria; para testar uma, informe a tag dela em `AIWP_REF` (por exemplo
`AIWP_REF=v0.2.0-rc.1`), do mesmo jeito que uma branch.

### 2. Crie outro workspace

```bash
aiwp new ~/other-workspace
```

Cada workspace é uma cópia do produto na sua própria pasta, e todos compartilham a instalação da pasta de dados.

### 3. Abra

```bash
cd ~/my-workspace && aiwp
```

O `aiwp` confere se há release nova e, quando há, avisa e manda rodar `aiwp update`; ele nunca atualiza. Depois inicia o
`claude` na versão atual do workspace. Abra a sessão sempre na raiz do workspace, mesmo para trabalhar num projeto só: é
ali que as regras e os hooks valem. Recomendado: o auto mode do Claude Code. O workspace deixa para ele o julgamento do
que é destrutivo e guarda nos hooks só o que nunca pode acontecer.

### 4. Traga um projeto e peça

```bash
git clone <url do seu projeto> projects/my-app
git -C projects/my-app switch developer
```

Depois, na sessão:

```text
no my-app, cria um endpoint GET /health que responde 200 com a versão da aplicação
```

O Claude pergunta só o que impede de começar, abre um clone em `.work/clones/<data>-<assunto>/my-app/`, diz o caminho e
trabalha só ali, com testes. Cada commit vai para o remoto depois de uma varredura de segredos. Quando terminar:

```text
/merge <data>-<assunto>/my-app
```

O gate traz a `developer` atualizada, roda o teste completo da diferença e as validações, procura segredos, mostra o
que sai da base e pede uma revisão contra o seu pedido. Você só é perguntado se aparecer algo que o pedido não explica.
Para pedidos maiores, escreva o pedido com `/new-request` e rode com `/request`. O guia completo está em
[workspace/docs/usage.md](../workspace/docs/usage.md).
