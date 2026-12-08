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
