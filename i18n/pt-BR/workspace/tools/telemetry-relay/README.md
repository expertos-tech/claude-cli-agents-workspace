<!-- source: workspace/tools/telemetry-relay/README.md sha256:618d28c44e74b6accfc9ae63d8999f73d0ddf66bdb909d9b045fd376644a2464 -->

# telemetry-relay

- [O que é](#o-que-é)
- [Como rodar](#como-rodar)
- [A tela](#a-tela)
- [Como testar](#como-testar)
- [Como desinstalar](#como-desinstalar)
- [Como fazer o deploy](#como-fazer-o-deploy)

## O que é

Um serviço local desta máquina, Linux ou macOS, que recebe telemetria OTLP (traces, métricas e logs) e envia cada item,
como foi recebido, para todo destino que você listar: a ferramenta `observability`, outro coletor OTLP ou um endpoint
OTLP de um serviço. Cada destino tem a sua própria fila e a sua própria dead letter, guardadas num arquivo SQLite, então
um destino lento ou fora do ar nunca atrasa os outros, e o que foi recebido e ainda não entregue sobrevive a um reinício
do serviço ou da máquina.

É um serviço Go sem Docker. Por padrão, escuta só no host de loopback, em portas próprias: OTLP/gRPC em
`127.0.0.1:24317` e OTLP/HTTP (protobuf ou JSON) em `127.0.0.1:24318`; com `RELAY_ALLOWED_NETWORKS` definida, essas duas
também recebem das máquinas das redes que você listar ("Como rodar", passo 5). A ferramenta `observability` fica com
`4317` e `4318`, e pode ser um dos destinos. Uma fonte usa o relay só quando você a aponta para ele. Ele inicia sozinho
a cada login na sessão gráfica (`systemd --user` no Linux, um LaunchAgent no macOS). Uma tela local no navegador, em
`127.0.0.1:24319`, mostra as filas e a saúde de cada destino e roda as ações sobre eles e sobre o serviço; o launcher
"Telemetry Relay" a abre (o menu de aplicativos no Linux; Aplicativos, Spotlight e Launchpad no macOS).

O que chega ao relay é enviado sem alteração: nenhum campo é removido, dados pessoais incluídos (o e-mail de um usuário,
ids de conta, input de ferramentas e comandos). Liste só um destino que possa receber tudo isso.

- Um item de uma fonte gRPC ou http/protobuf chega a um destino HTTP com os mesmos bytes, e a um destino gRPC como a
  mesma mensagem, incluídos os campos que a sua versão do OTLP não conhece.
- Um item de uma fonte http/json chega a um destino HTTP com o mesmo JSON; um destino gRPC o recebe convertido para
  protobuf, então os campos JSON que o OTLP não define não vão para lá.
- Um item recusado (conexão recusada, um timeout, uma resposta de erro) fica na cabeça da fila do seu destino e é
  enviado de novo, depois de uma espera que dobra de `RELAY_RETRY_INITIAL` até `RELAY_RETRY_MAX`.
- Depois que um destino recusa por `RELAY_DEAD_LETTER_AFTER` (5 minutos), todo item da fila que esperou esse tempo vai
  para a dead letter, com a hora e o erro da recusa; os itens que chegaram depois ganham os seus próprios 5 minutos. Uma
  recusa depois de um sucesso reinicia o tempo, então uma fila longa não é encostada por um único erro, e um reinício do
  serviço também o reinicia.
- A dead letter nunca expira: um item só sai dela por um replay, que o devolve ao fim da fila e o envia de novo por mais
  5 minutos, ou por um descarte, que o apaga e não envia nada.
- A entrega é pelo menos uma vez: um reinício logo depois de uma entrega pode enviar aquele item de novo.

## Como rodar

Pré-requisitos: Linux com `systemd --user` e uma sessão gráfica, ou macOS com as próprias ferramentas (`launchctl`,
`codesign`, `osacompile`, `sips`, `iconutil`, `plutil`); Go (a versão em `go.mod`) e `make`, que só o build usa.
`make install` e `make uninstall` escolhem o instalador do sistema por `uname -s`: `linux/` ou `macos/`; qualquer outro
sistema é recusado antes do build.

1. Os destinos, na camada custom: copie `destinations.example.json` para
   `custom/config/telemetry-relay/destinations.json` e liste os seus. Cada um tem um `name` (letras minúsculas, dígitos
   e `-`), um `protocol` (`grpc` ou `http`), um `endpoint` e, opcionalmente, `headers` e um `timeout` (padrão `10s`). O
   endpoint é uma URL base: OTLP/HTTP acrescenta `/v1/traces`, `/v1/metrics` ou `/v1/logs`; um gRPC precisa da porta e
   de nenhum caminho. `http://` sem TLS só é aceito para um host de loopback, ou para um endereço IP de uma rede que você
   listar em `RELAY_PLAINTEXT_NETWORKS` (passo 6), de modo que a telemetria só cruza uma rede sem criptografia onde você
   permitir; qualquer outro host usa `https://`. Campos desconhecidos impedem o início.
2. As credenciais: `/local-env tools/telemetry-relay` cria `custom/env/telemetry-relay.env` a partir de `.env.example`.
   O valor de um header nomeia uma credencial como `${VAR}` (`"Authorization": "Bearer ${BACKUP_OTLP_TOKEN}"`), e o
   arquivo env guarda `BACKUP_OTLP_TOKEN=...`. Uma variável não definida impede o início, nunca um header vazio. O mesmo
   arquivo aceita as configurações `RELAY_*` opcionais listadas em `.env.example`.
3. Na pasta `tools/telemetry-relay`:

   ```bash
   make install
   ```

   Ele constrói o binário em `~/.cache/telemetry-relay/bin` (esta pasta é só de leitura num workspace instalado), depois
   `linux/install-relay.sh` o instala em `~/.local/bin`, escreve a unit `telemetry-relay.service` com os caminhos da
   camada custom deste workspace, a habilita para todo login e a inicia. Ele também instala o launcher da tela:
   `~/.local/share/applications/telemetry-relay.desktop`, o ícone e o script que ele roda,
   `~/.local/bin/telemetry-relay-open`. Recusa rodar sem arquivo de destinos, e sobrescrever uma unit, um launcher ou um
   open script que não escreveu. Rodar de novo é seguro; depois de mudar os destinos ou o arquivo env,
   `systemctl --user restart telemetry-relay` os aplica.

   No macOS, `macos/install-relay.sh` instala o binário em `~/.local/bin` e o assina ad hoc com o identificador estável
   `com.aiworkspace.telemetry-relay` (`codesign`), para que uma permissão concedida a ele sobreviva a uma reinstalação.
   Ele escreve o LaunchAgent `~/Library/LaunchAgents/com.aiworkspace.telemetry-relay.plist`: roda o binário a cada
   login, o reinicia só depois de uma falha (`KeepAlive` numa saída sem sucesso, com 5 segundos de intervalo) e registra
   em `~/Library/Logs/telemetry-relay.log`. O ambiente dele tem só dois caminhos, o arquivo de destinos e o arquivo env
   (`RELAY_DESTINATIONS_FILE`, `RELAY_ENV_FILE`): o launchd não tem arquivo env, então o próprio serviço lê o arquivo env
   no início, lido, nunca executado, e nenhuma credencial nem configuração entra no plist. Ele constrói o app
   `~/Applications/Telemetry Relay.app` com o ícone do relay e o registra, depois carrega o LaunchAgent
   (`launchctl bootstrap`), que inicia o serviço. Recusa rodar sem arquivo de destinos ou com uma ferramenta faltando, e
   sobrescrever um LaunchAgent ou um app que não escreveu. Depois de mudar os destinos ou o arquivo env,
   `launchctl kickstart -k gui/$(id -u)/com.aiworkspace.telemetry-relay` os aplica; o app lê `RELAY_UI_LISTEN` na
   instalação, então uma mudança dele pede `make install` de novo.

   No macOS, um serviço iniciado pelo launchd que envia para um endereço da rede local (passo 6) precisa da permissão de
   Rede Local: System Settings > Privacy & Security > Local Network, ligada para `telemetry-relay`. Sem ela, os envios
   falham com `no route to host`, enquanto o mesmo endereço responde de um terminal. Depois de ligá-la, reinicie o
   serviço com o comando `kickstart -k` acima: o processo em execução não a assume. O identificador de assinatura mantém
   a permissão entre reinstalações.
4. Aponte uma fonte para o relay. Para o Claude Code, nos settings dele: `OTEL_EXPORTER_OTLP_PROTOCOL` `grpc` e
   `OTEL_EXPORTER_OTLP_ENDPOINT` `http://127.0.0.1:24317` (ou `http/protobuf` e `http://127.0.0.1:24318`).
5. Opcional, para receber de outras máquinas da rede local: no arquivo env, `RELAY_ALLOWED_NETWORKS` lista as redes
   autorizadas a enviar, como redes CIDR separadas por vírgula, IPv4 ou IPv6 (`192.168.0.0/24` ou
   `192.168.0.0/24,10.20.0.0/16`). Vazia, o padrão, só esta máquina envia, e `RELAY_GRPC_LISTEN` e
   `RELAY_HTTP_LISTEN` precisam estar em `127.0.0.1`; uma entrada que não seja uma rede CIDR impede o início. Definida,
   essas duas podem escutar em `0.0.0.0` (`RELAY_GRPC_LISTEN=0.0.0.0:24317`, `RELAY_HTTP_LISTEN=0.0.0.0:24318`), e cada
   conexão é conferida na entrada: uma desta máquina ou de uma rede listada é atendida, qualquer outra é fechada antes
   de qualquer coisa dela ser lida, e o journal nomeia o receiver e o endereço recusado. A tela fica em `127.0.0.1`, com
   ou sem lista. Os receivers são OTLP simples, sem TLS e sem autenticação, então liste só redes em que você confia.
   Depois de `systemctl --user restart telemetry-relay`, as outras máquinas apontam para o endereço desta máquina na
   rede local (`ip -4 addr` o mostra, por exemplo `192.168.0.10`): `OTEL_EXPORTER_OTLP_ENDPOINT`
   `http://192.168.0.10:24317` para `grpc`, ou `http://192.168.0.10:24318` para `http/protobuf`; esta máquina mantém
   `127.0.0.1`. Um firewall da máquina precisa deixar `24317` e `24318` entrarem dessas redes.
6. Opcional, para enviar a outro relay da rede local, ou a qualquer destino de uma rede em que você confia sem TLS: no
   arquivo env, `RELAY_PLAINTEXT_NETWORKS` lista as redes em que um destino pode usar `http://` sem TLS, como redes CIDR
   separadas por vírgula, IPv4 ou IPv6 (`192.168.0.112/32`, ou `192.168.0.0/24`). Vazia, o padrão, `http://` só alcança
   o host de loopback. Definida, um destino cujo host é um endereço IP dentro de uma delas aceita `http://`
   (`http://192.168.0.112:24317` para o receiver gRPC de outro relay, `http://192.168.0.112:24318` para o OTLP/HTTP
   dele); um nome de host nunca aceita, já que para onde resolve pode mudar depois do início, e qualquer outro host é
   recusado com `endpoint: http:// only for a loopback host or an IP address of RELAY_PLAINTEXT_NETWORKS; use
   https://`. Uma entrada que não seja uma rede CIDR impede o início. A telemetria e os headers desses destinos cruzam a
   rede sem criptografia: liste só redes em que você confia, um único endereço quando puder. Diz respeito só aos
   destinos: o que os receivers aceitam continua sendo `RELAY_ALLOWED_NETWORKS` (passo 5). No macOS, vale a permissão de
   Rede Local do passo 3.

As filas e as dead letters ficam em `~/.local/state/telemetry-relay/relay.db` (`RELAY_STATE_DIR`), legível só por você.
O log vai para o journal no Linux (`journalctl --user -u telemetry-relay`) e para
`~/Library/Logs/telemetry-relay.log` no macOS; ele nomeia cada recusa e o seu erro, cada movimento para uma dead letter,
replay e descarte, e cada conexão recusada por `RELAY_ALLOWED_NETWORKS`, nunca a telemetria. Um destino removido do
arquivo mantém os seus itens na fila e na dead letter, nomeados no log a cada início, até voltar.

## A tela

A tela é uma página do próprio serviço, em `http://127.0.0.1:24319/` (`RELAY_UI_LISTEN`, um endereço de loopback). Ela
mostra a identidade do projeto, atualiza a cada 2 segundos e mostra:

- O serviço: rodando, e se ele inicia no login (on, off ou unknown quando `systemctl --user`, ou `launchctl` no macOS,
  não consegue responder). Quando a página não recebe resposta, o serviço aparece como parado.
- Cada destino, na ordem do arquivo: o protocolo e o host, a saúde, os itens na fila e na dead letter, enviados, falhos
  e o último erro com a hora.
  - Saúde: `ok`, ou `refusing` de uma tentativa recusada até o próximo item que ele aceita.
  - Sent: os itens que o destino aceitou. Failed: as tentativas recusadas, então um item enviado de novo três vezes conta
    três. Ambos contam desde que o serviço iniciou, em memória, e começam de zero a cada início.
  - O último erro é o texto da última recusa, mantido depois que o destino volta a aceitar. A tela nunca mostra a
    telemetria, os headers nem as credenciais de um destino.

A área de configurações roda as ações e mostra o resultado de cada uma (`backup: 12 items replayed`) ou o erro:

- Por destino: Replay dead letter (de volta ao fim da fila, enviados de novo), Discard dead letter (apagados, nada
  enviado) e Clear queue (o que espera na fila é apagado e nunca enviado; a dead letter fica). Discard e Clear pedem uma
  confirmação antes, na página.
- O serviço: Stop the service, depois de uma confirmação. Ele para de forma limpa e não reinicia sozinho; volta no
  próximo login quando o início no login está ligado, ou agora com `systemctl --user start telemetry-relay`. Desligar (ou
  ligar) o início no login roda `systemctl --user disable` (ou `enable`) na unit; não para nem inicia o serviço em
  execução.
- No macOS as mesmas ações passam pelo `launchctl`: Stop the service descarrega o LaunchAgent
  (`launchctl bootout gui/<uid>/com.aiworkspace.telemetry-relay`), depois o serviço para de forma limpa; volta no
  próximo login quando o início no login está ligado, ou agora com
  `launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.aiworkspace.telemetry-relay.plist`, o comando que a página
  mostra. O início no login é `launchctl disable` (ou `enable`) `gui/<uid>/com.aiworkspace.telemetry-relay`, lido de
  volta por `launchctl print-disabled`. Com o início no login desligado, o launchd recusa o bootstrap: rode antes
  `launchctl enable gui/$(id -u)/com.aiworkspace.telemetry-relay`, que o liga de novo.

Só a própria página da tela age. O serviço responde só aos nomes de host `127.0.0.1:<port>` e `localhost:<port>`, o que
barra um site que religa o seu nome DNS ao host de loopback, e uma ação precisa de um `POST` com o `Origin` da própria
tela (`http://127.0.0.1:<port>` ou `http://localhost:<port>`) e um corpo JSON. Uma página de outro site, uma requisição
sem `Origin`, um link ou um formulário é recusado com 403 e não muda nada; a recusa fica no log com a rota e o motivo. A
página não roda script inline, e nenhum outro site pode colocá-la num frame.

O launcher "Telemetry Relay" do menu de aplicativos roda `~/.local/bin/telemetry-relay-open`. Com o serviço rodando, ele
abre a tela no navegador, no `RELAY_UI_LISTEN` do arquivo env quando é um endereço `127.0.0.1:<port>`, senão no padrão.
Com o serviço parado, mostra uma notificação do desktop, "Telemetry relay is stopped", com o comando que o inicia:
`systemctl --user start telemetry-relay`. Ele nunca inicia o serviço sozinho. No macOS, o app "Telemetry Relay" faz o
mesmo: com `launchctl print` mostrando o serviço rodando, abre a tela no `RELAY_UI_LISTEN` do arquivo env como estava na
instalação (um endereço `127.0.0.1:<port>`, senão o padrão); parado, mostra uma notificação com o comando
`launchctl bootstrap` acima.

## Como testar

```bash
make check
```

Ele roda `gofmt`, `go vet`, o build e os testes, faz o parse dos scripts de `linux/` e `macos/` e roda
`linux/test-launcher.sh`, `linux/test-install.sh` e `macos/test-install.sh`, todos no Linux ou no macOS. Os testes
iniciam os receivers e destinos falsos em portas de loopback livres: todo destino recebe todo item com os mesmos campos
(fontes gRPC, http/protobuf e http/json), um destino que recusa a conexão mantém os seus itens e não atrasa os outros, os
itens recusados entram na dead letter só depois do tempo de dead letter, um replay os entrega quando o destino volta e um
descarte não envia nada, e a fila e a dead letter sobrevivem a um reinício do serviço. Os testes das redes carregam
`RELAY_ALLOWED_NETWORKS` (vazia, uma lista, uma entrada inválida, `0.0.0.0` com e sem ela, a tela recusada em `0.0.0.0`
nos dois casos) e dão a cada receiver conexões de endereços informados: uma de `127.0.0.1` ou de uma rede listada é
atendida, uma de fora é fechada sem nada lido nem enfileirado, e o log a nomeia. Os testes de `RELAY_PLAINTEXT_NETWORKS`
carregam destinos `http://` sem TLS: um endereço IPv4 e um IPv6 dentro da lista são aceitos, e sem lista, um endereço
fora dela ou um nome de host são recusados com a mensagem do passo 6; uma entrada inválida impede o início nomeando a
configuração, e a lista nunca abre os receivers. Os testes de `RELAY_ENV_FILE` leem um arquivo env com comentários,
aspas e uma chave repetida para as configurações e o `${VAR}` dos headers, com o ambiente vencendo; um arquivo ausente
carrega, e um ruim impede o início nomeando a linha, nunca um valor.

Os testes da tela a servem numa porta livre sobre um relay em execução: um destino que recusa aparece como refusing com o
último erro e a contagem de falhas crescendo; replay, descarte e clear pela tela, e um descarte ou clear sem a
confirmação recusado sem nada mudar; stop encerra o serviço e desligar o início no login chama o controle (um fake, nunca
o systemd real), e a página mostra o comando de início que o serviço envia; e toda recusa do guard (outra origem, sem
origem, outro nome de host, outro content type, um `GET` numa ação) responde 403 e não muda nada. O teste do launcher
roda o open script com `systemctl`, `xdg-open`, `notify-send` e `gdbus` falsos e um arquivo env temporário: rodando, ele
abre o endereço da tela; parado, mostra a notificação com o comando e não abre nada. O teste do instalador roda
`install-relay.sh` e `uninstall-relay.sh` com home, pastas XDG e workspace temporários, um binário falso e `systemctl` e
`update-desktop-database` falsos: a unit, o open script e o launcher têm todo placeholder preenchido com os caminhos
daquele workspace e a unit é habilitada e reiniciada; um arquivo que não escreveu é recusado e mantido, assim como um
caminho de workspace com um caractere proibido ou sem arquivo de destinos, antes de qualquer coisa ser escrita; o
uninstall remove o que escreveu e mantém o resto.

O controle do macOS é testado com um runner falso em qualquer sistema: o início no login lido de
`launchctl print-disabled` nas formas mais nova e mais antiga (um label ausente é on), `enable` e `disable`, a parada que
descarrega o LaunchAgent e depois encerra o serviço mesmo quando o `launchctl` falha, e a escolha dos controles pelo
sistema. O teste do instalador do macOS (`macos/test-install.sh`) roda `install-relay.sh` e `uninstall-relay.sh` com home
e workspace temporários, um binário falso e `launchctl`, `codesign`, `osacompile`, `sips`, `iconutil`, `plutil` e
`lsregister` falsos que registram as chamadas: o binário assinado com o seu identificador, o LaunchAgent só com os dois
caminhos no ambiente (nunca as credenciais do arquivo env), escapado em XML, conferido por lint e carregado com
`bootout`, `enable` e `bootstrap`; o script do app com o endereço da tela e o comando da notificação, o ícone, assinado
e registrado; um LaunchAgent ou um app que não escreveu recusado e mantido, e cada peça faltando recusada antes de
qualquer coisa ser escrita; o uninstall removendo o que escreveu e mantendo as filas, a configuração e o log; e
`make install` escolhendo `linux/` ou `macos/` pelo sistema, qualquer outro recusado.

À mão, depois de `make install`: `systemctl --user status telemetry-relay` o mostra rodando, sem contêiner (`docker ps`
não lista nada dele); depois de um reinício da máquina e um login, ele está rodando de novo. O launcher do menu de
aplicativos abre a tela; depois de Stop the service na tela, o launcher mostra a notificação, e
`systemctl --user start telemetry-relay` o inicia de novo.

À mão no macOS, depois de `make install`: `launchctl print gui/$(id -u)/com.aiworkspace.telemetry-relay` mostra
`state = running`, `codesign -dv ~/.local/bin/telemetry-relay` mostra `Identifier=com.aiworkspace.telemetry-relay`, e o
log se enche. "Telemetry Relay" está no Spotlight e no Launchpad com o ícone do relay e abre a tela; depois de Stop the
service, mostra a notificação, e o comando dela inicia o serviço de novo.

## Como desinstalar

```bash
make uninstall
```

Ele para e desabilita o serviço e remove a unit, o binário e o launcher (o arquivo desktop, o ícone e o open script);
uma unit, um launcher ou um open script que não escreveu é mantido e nomeado. Ele mantém as filas, as dead letters e a
configuração da camada custom. No macOS, ele descarrega o LaunchAgent (`launchctl bootout`), desregistra e remove o app,
e remove o LaunchAgent e o binário; um LaunchAgent ou um app que não escreveu é mantido e nomeado, e o log
`~/Library/Logs/telemetry-relay.log` também fica.

## Como fazer o deploy

Só local, nesta máquina: não há nuvem, servidor nem custo. `make install` é o deployment.
