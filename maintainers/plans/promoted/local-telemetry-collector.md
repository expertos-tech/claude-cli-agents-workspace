# Collector local de telemetria com distribuição para vários destinos

## Contexto

- A ideia é uma nova tool do produto: um collector que roda localmente e distribui a telemetria recebida para um ou
  mais destinos.
- Objetivo: mandar a telemetria para diversos destinos.

## Instruções

### Collector

- Criar uma nova tool do produto: um collector local.
- O collector recebe a telemetria e faz a distribuição para um ou mais destinos de telemetria.

### Filas e dead letter

- Cada destino tem a sua fila.
- Cada destino tem um dead letter individual, para onde vai o que ele não aceitar quando negar a conexão.

### Tela

- Uma tela para visualizar as filas.

## Orientações finais

1. Avalie esta proposta antes de agir sobre ela.
2. Pergunte em caso de dúvida.
3. Pesquise as boas práticas na web apenas com termos genéricos: nunca o nome de uma empresa, cliente ou projeto, um
   caminho ou uma URL interna numa busca.
4. Não se prenda só a este texto: evolua a ideia e proponha melhorias.
5. As lacunas encontradas:
   - Quais sinais e protocolos o collector recebe: só OTLP (gRPC `4317`, HTTP `4318`), só a telemetria do Claude Code,
     ou qualquer fonte?
   - Quais são os destinos: a tool `observability` já existente, serviços externos, outro collector? Por qual
     protocolo cada um?
   - Como fica a relação com a tool `observability`, que hoje já ouve em `4317` e `4318`: o collector fica na frente
     dela (e ela vira um destino), a substitui, ou usa outras portas?
   - Constrói-se um collector próprio ou adota-se um existente (por exemplo o OpenTelemetry Collector, com uma fila por
     exporter), ficando só a tela e o dead letter como parte nova?
   - O que conta como "negar a conexão": só conexão recusada, ou também timeout, erro de autenticação e respostas
     `4xx`/`5xx`? Há tentativas de reenvio antes de ir para o dead letter, quantas e com que intervalo?
   - O que se faz com o dead letter: reenviar pela tela, descartar, exportar? Tem limite de tamanho ou de tempo?
   - As filas e o dead letter sobrevivem a um restart (em disco) ou ficam só em memória? Onde ficam os dados, dado que
     o core instalado é somente leitura?
   - Todo destino recebe toda a telemetria, ou há roteamento e filtro por destino (por sinal: métricas, logs, traces)?
   - A tela só mostra (tamanho de cada fila, vazão, erros, dead letter) ou também age (pausar um destino, reenviar,
     limpar)? É uma página web local em `127.0.0.1`, um painel no Grafana, ou um console no terminal?
   - Onde ficam as credenciais de cada destino (por exemplo `custom/env/<tool>.env`) e como se configura a lista de
     destinos?
   - Mandar telemetria para destinos externos tira dados da máquina: os dados pessoais e os prompts da telemetria do
     Claude Code saem como estão, ou há um filtro?
   - Qual o nome da tool, e ela entra no `/run-tools` como as outras?

## Problema

Hoje a telemetria local (Claude Code e projetos) vai por OTLP direto para a tool `observability`, que é o único
destino. Não há como mandar a mesma telemetria para outros destinos ao mesmo tempo, nem como ver o que ficou retido
quando um destino recusa a conexão: o que não é entregue se perde.

## Opções

1. **Serviço próprio completo**: um processo único recebe OTLP, mantém uma fila por destino, grava o dead letter
   (SQLite ou JSON), serve a tela e controla o serviço. Ganho: um binário, controle total do dead letter. Custo:
   reimplementar a recepção e o reenvio OTLP (gRPC e HTTP), que já existem prontos e testados no mercado.
2. **OpenTelemetry Collector como motor, mais um companheiro**: o collector recebe e envia, com um exporter, uma fila
   persistente e reenvios por destino; um conector de failover desvia o que esgota os reenvios para um arquivo JSON
   por destino, que é o dead letter; um serviço pequeno lê as métricas internas do collector (tamanho e capacidade
   de cada fila, envios com falha) e esses arquivos, serve a tela e reenvia ou limpa o dead letter. Ganho: OTLP
   maduro, filas e reenvios prontos. Custo: o collector não tem dead letter nativo (o que esgota os reenvios é
   descartado), então o desvio para o arquivo é configuração a provar; dois processos para instalar.
3. **Vector ou Fluent Bit** no lugar do collector: buffers por destino e um padrão de dead letter montado à mão.
   Ganho: isolamento por destino. Custo: suporte a OTLP menos direto que o do collector, e uma ferramenta nova na
   pilha, que hoje usa o collector na `observability`.

## Recomendação

A opção 2, porque mantém o OTLP e as filas numa peça madura, já usada na `observability`, e deixa como código novo
só o que o texto pede de próprio: o dead letter por destino, a tela e o controle do serviço. A escolha final de como
construir é de quem implementa (a request é funcional); esta recomendação é a referência de design.

## Design

- Tool nova do produto em `workspace/tools/`, instalada na máquina como serviço do usuário (`systemd --user`), sem
  Docker, iniciada no login da sessão gráfica, no padrão de `container-console-docker-ce` (`make install`, binário em
  `~/.local/bin`, unidade e lançador `.desktop`).
- Recebe OTLP gRPC e HTTP em portas próprias, `127.0.0.1`, da faixa 20000+ (`tools/README.md` "Host ports"); quem
  quiser a distribuição aponta `OTEL_EXPORTER_OTLP_ENDPOINT` do Claude Code para ela. A `observability` não muda e
  pode ser um dos destinos.
- Destinos: endpoints OTLP (gRPC ou HTTP), listados na configuração da tool no custom layer
  (`custom/config/<tool>/`), com credenciais em `custom/env/<tool>.env`.
- Cada destino tem a sua fila, que sobrevive a um restart, e o seu dead letter (SQLite ou JSON), fora do core
  somente leitura.
- Vai para o dead letter o que o destino recusa (conexão recusada, timeout, resposta de erro) depois dos reenvios.
- A telemetria vai como chega para cada destino, dados pessoais incluídos (D-2).
- Tela local no navegador: filas por destino, saúde de cada destino (I-3), e configurações: parar o serviço, não
  iniciar com a máquina, limpar as filas, reenviar ou descartar o dead letter de cada destino (I-1).
- Um lançador no menu de aplicações abre direto a tela de configurações; com o serviço parado, mostra uma notificação
  padrão do sistema operacional com o comando para iniciá-lo.

## Decisões

- D-1: o collector usa portas próprias, e a `observability` pode ser um destino pela rede. Resposta: portas próprias.
- D-2: dados pessoais na telemetria para destinos externos. Resposta: enviar como chega, sem remoção (autorizado).
- D-3: melhorias aceitas: I-1 (reenviar e limpar o dead letter pela tela) e I-3 (saúde de cada destino na tela).
  Recusadas: I-2 (sinais por destino) e I-4 (snippet do settings).
- D-4: requisitos do dono acrescentados: serviço da máquina, sem Docker, iniciado com a máquina; botão no menu que
  vai à tela de configurações (parar, não iniciar com a máquina, limpar as filas); dead letter em SQLite ou JSON;
  com o serviço parado, o botão mostra um aviso do sistema operacional com o comando para iniciá-lo.
- D-5 (assumida): só Linux com `systemd --user` e sessão gráfica; macOS e Windows ficam fora, como na irmã
  `container-console-colima`, que pode vir depois.
- D-6 (assumida): "iniciar com a máquina" é iniciar no login da sessão gráfica do usuário, como o console.
- D-7 (assumida): reenvios por até 5 minutos antes do dead letter; o dead letter não expira, sai só por reenvio ou
  limpeza; limpar pede confirmação.
- D-8 (assumida): destinos configurados por arquivo do custom layer, não pela tela.
- D-9: esforço: step1 e step2 `claude-opus-5-5` high, step3 medium.
- D-10: as ações da tela (parar, desligar o início, limpar, reenviar, descartar) aceitam só pedidos da própria tela,
  no host de loopback; outra origem ou outro nome de host é recusado (warning W-1 da review, resposta: fix).
