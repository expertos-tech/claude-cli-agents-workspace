<!-- source: workspace/tools/README.md sha256:ae53bcb39fc6eecbce0562f35d144d39ed78789067720ad64b4041c9339bb1c1 -->

# tools

Ferramentas de apoio a ambientes locais, parte do core do workspace. Uma pasta por ferramenta. Uma ferramenta com interface mostra a identidade do projeto, Claude CLI Agents Workspace: o nome e o logo ou o ícone de `assets/` da raiz, nunca a identidade de uma empresa. Num workspace instalado esta pasta é só leitura: as suas próprias ferramentas ficam na camada custom, em `custom/tools/<name>/` (`bash scripts/init-repo.sh --type tool`), e as POCs em `custom/pocs/`. Uma ferramenta que aceita configurações tem um `.env.example` ao lado; o arquivo preenchido é `custom/env/<name>.env` (`/local-env tools/<name>`), passado ao compose com `--env-file`.

| Item | Tipo | Objetivo |
| --- | --- | --- |
| observability | ferramenta | Grafana e receptor OTLP locais para a telemetria do Claude Code e os dashboards dos projetos |
| container-console-docker-ce | ferramenta | Console local no navegador para ver o docker-ce e gerir contêineres, Compose e Kubernetes, aberto por um atalho no GNOME |
| container-console-colima | ferramenta | Gêmeo macOS do container-console-docker-ce: console local no navegador para controlar o Colima e gerir contêineres, Compose e Kubernetes, aberto por um ícone no Dock |
| claude-usage | ferramenta | Relatório local de uso do Claude Code por dia, por sessão e por modelo, lido dos registros em `~/.claude/projects` |
| telemetry-relay | ferramenta | Receptor OTLP local que envia cada item, como recebido, a vários destinos, cada um com uma fila e uma dead letter próprias que sobrevivem a um reinício; um serviço `systemd --user` no Linux ou um LaunchAgent no macOS, sem Docker |
| fable-alert | ferramenta | Alerta visual (fundo do terminal e faixa) quando a sessão do Claude Code roda no Fable, com barra de status e gravador de abertura |
| login-simulator | ferramenta | Login local no lugar do Auth0: usuários fictícios fixos, login por clique, sem internet, sempre ativo no Docker |
| azurite-console | ferramenta | Página para ver e operar o Azurite local: blobs, filas, tabelas e o log de acesso, com compose próprio |
| safe-browsing-simulator | ferramenta | Google Safe Browsing local (Lookup v4): URLs perigosas e serviço fora do ar vindos de um arquivo, sem internet e sem chave real |
| compose.yaml | arquivo | O projeto compose de toda ferramenta em contêiner, `claude-cli-agents-tools`: ele inclui o `compose.yaml` de cada ferramenta |

## Como subir as ferramentas

`/run-tools` numa sessão: ele mostra caixas de seleção com as ferramentas desta máquina e sobe as que você marcar. Por trás, `bash scripts/run-tools.sh list --json | status | up <tool>... | down <tool>...` (`--help`).

- As ferramentas em contêiner (observability, os dois simuladores, o console do Azurite) rodam num único projeto compose, `claude-cli-agents-tools`, então o console de contêineres as mostra como um grupo. O `tools/compose.yaml` inclui o `compose.yaml` de cada ferramenta, que ainda sobe aquela ferramenta sozinha, para desenvolvimento. À mão: `docker compose --env-file custom/env/azurite-console.env -f tools/compose.yaml up -d --build [<service>...]`.
- Título, descrição e URL de cada ferramenta ficam no bloco `x-run-tools` do serviço principal dela. Uma ferramenta nova em contêiner aparece no `/run-tools` quando o `tools/compose.yaml` a inclui.
- A configuração de uma ferramenta fica na camada custom: `custom/env/<tool>.env` e `custom/config/<tool>/`. Uma ferramenta sem ela é listada como "configuration missing" e não sobe; as outras sobem.
- Dos dois consoles de contêineres, só o da máquina aparece: `container-console-docker-ce` no Linux e no WSL com Docker Engine, `container-console-colima` no macOS com Colima. São serviços da máquina (systemd, launchd), fora do grupo; o `/run-tools` instala um com `make install` ou inicia o serviço dele.
- Cada subida marca as imagens que substitui como `<name>:rollback-latest`. Desmarcar uma ferramenta que está no ar não para nada; o `/run-tools --down` para.
- Uma ferramenta que ainda roda no próprio projeto antigo (uma instalação anterior ao grupo) passa para o grupo na primeira subida: um volume nomeado é copiado para o nome do grupo, e o volume antigo é mantido até você confirmar a exclusão dele.

## Portas no host

Uma porta aparece uma vez só. Projeto: a convencional quando livre, senão outra livre abaixo de 20000. Ferramenta: a convencional; sem convencional, a partir de 20000. POC e `docker/`: a partir de 20000.

| Porta | Dono | Tipo | Uso |
| --- | --- | --- | --- |
| 3000 | `tools/observability` | ferramenta | Grafana |
| 4317, 4318 | `tools/observability` | ferramenta | OTLP gRPC e HTTP |
| 17850 | `tools/container-console-colima` | ferramenta | serviço (`CONSOLE_LISTEN`); macOS, agente launchd |
| 27850 | `tools/container-console-docker-ce` | ferramenta | serviço (`CONSOLE_LISTEN`); Linux e WSL, `systemd --user` |
| 24317, 24318, 24319 | `tools/telemetry-relay` | ferramenta | OTLP gRPC e HTTP do relay (`RELAY_GRPC_LISTEN`, `RELAY_HTTP_LISTEN`) e a sua tela (`RELAY_UI_LISTEN`); Linux (`systemd --user`) ou macOS (LaunchAgent) |
| 28080 | `tools/login-simulator` | ferramenta | simulador de login no lugar do Auth0; fotos geradas em `172.31.250.10:8080`, rede `login-simulator` com a sub-rede fixa `172.31.250.0/24` |
| 25174 | `tools/azurite-console` | ferramenta | Vite em desenvolvimento |
| 28090 | `tools/safe-browsing-simulator` | ferramenta | simulador do Google Safe Browsing (Lookup v4); rede `safe-browsing-simulator` |
| 28091 | `tools/azurite-console` | ferramenta | console |
| 29000 | `docker/sonar` | `docker/` | SonarQube |
| 30000–30002 | `tools/azurite-console` | ferramenta | Azurite (blob, fila, tabela) |

As portas dos projetos estão na camada custom, em `custom/projects.md`.
