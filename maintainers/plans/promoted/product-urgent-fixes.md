# Correções urgentes do produto e log detalhado de uso

## Contexto

- Origem: uso real de um workspace instalado entre 2026-12-07 e 2026-12-08, com várias sessões ao mesmo tempo (a
  importação de um workspace anterior, a normalização de 18 repositórios, o import das POCs e tools e uma sessão que só
  registrava os problemas). O relato completo ficou num arquivo local do dono, fora do repositório, com nomes de
  empresa. Este plano traz só a lição geral.
- Este é o primeiro de três planos ligados, na ordem de prioridade do dono:
  1. este: os fixes urgentes, o log detalhado de uso e o fluxo dos projetos para `custom/`, POCs e tools, num
     request urgente e imediato;
  2. `product-use-fixes`: os fixes de uso do dia a dia e, logo depois, a experiência do usuário igual à da manutenção;
  3. `product-import-improvements`: importação e inclusão de projetos, por último, porque o fluxo já foi feito.
- Achado da análise: o produto só tem a tag `v0.1.0`, de 2026-11-17. O workspace do uso real foi instalado a partir
  de `developer` (`install.sh --developer`), mas se apresenta como `0.1.0`, e nada diz de qual commit veio. O
  `/bug-report` e o log precisam dessa versão; a forma de informá-la entrou neste plano (BR-8 do
  request, step4).
- O dono também pediu um fix de performance. Ele não estava no relato. O caso concreto de lentidão veio depois (item 6),
  com uma mensagem da pessoa que ficou sem resposta (item 7). O log detalhado deste plano é a forma de medir e mostrar
  onde o tempo vai.

## Instruções

### 1. Stop hook cobra push de clones de outra sessão

- Hoje: `cmd_stop_check` (`workspace/scripts/aiwp-cmds.sh`, perto da linha 1985) percorre todos os clones de
  `.work/clones/*/*/`. Ele bloqueia o fim de qualquer sessão enquanto um deles tem commit sem push.
- Risco: uma sessão que obedece dá push no meio do trabalho de outra. A sessão que só registrava foi bloqueada duas vezes
  por clones da normalização.
- O que se quer:
  - o hook cobra só a sessão que abriu o clone;
  - um clone sem dono gera aviso, nunca bloqueio;
  - quem retoma a work de outra sessão assume a posse;
  - o `status` mostra o dono.
- Pistas do relato:
  - o hook já recebe o JSON do Claude Code, que traz o `session_id`;
  - o `open` roda pelo Bash e não recebe esse JSON, então o id precisa chegar a ele (o SessionStart grava no
    `CLAUDE_ENV_FILE`, ou um hook registra o dono quando vê o `open`).
- Onde gravar o dono:
  - um `index.json` em `.work/clones/`, com lock, porque várias sessões escrevem ao mesmo tempo;
  - ou no próprio clone, como o `aiwp.branch` já é gravado (`aiwp.session`), sem disputa.

### 2. `/merge` de `custom/` trava enquanto qualquer `/request` roda

- Hoje: o `/request` grava o início e o fim de cada step (`index set --step`) no `requests/index.json` do checkout de
  `custom/` e só faz o commit no checkpoint da onda. A fase 1 do gate de um clone de `custom/` recusa com o checkout
  sujo. Com sessões em paralelo, o checkout fica sujo quase o tempo todo, e o merge de planos e requests trava.
- Caso real: o `/merge` de um clone `docs/<slug>` foi recusado pela entrada de step de um request de outra sessão,
  commitada só 12 minutos depois. Em seguida foi recusado de novo, por um arquivo no stage da mesma sessão.
- Caminhos possíveis:
  - um commit imediato e pequeno de cada evento de step, só da entrada do request, como o `start` e o `merged` já fazem
    (conferido por `index shape`);
  - ou o gate tolera sujeira só nas entradas de outros requests em `doing` e a fase 2 atualiza o checkout sem tocar nelas.
- Critério do dono: com um `/request` rodando em outra sessão e o step dele em `doing`, o `/merge` de um clone de
  `custom/` passa as fases 1 e 2 sem tocar no registro da outra sessão, e esse registro chega ao remote intacto.

### 3. Log detalhado de uso, ligado por uma flag em `.work/`

O objetivo é ter um relato completo do uso real: performance, tempos de execução, recusas, erros e o que a pessoa
reclamou, sem precisar montar à mão um arquivo como o que originou estes planos.

#### A flag

- Uma flag em `.work/` liga e desliga o log, por exemplo um arquivo `.work/usage-log`. `.work/` é gravável e fica fora
  do git. Desligada, o custo é zero: nenhum hook grava e nenhum subagente roda.
- Um comando liga e desliga, com a pessoa vendo o estado (por exemplo `bash scripts/aiwp-cmds.sh usage-log on|off|status`,
  ou uma opção do `/pilot`).
- O log em si vai para `logs/`, que é onde o produto guarda logs (`rules` do produto: "logs to `logs/`"), por exemplo
  `logs/usage/<yyyy-mm-dd>.jsonl`. A flag fica em `.work/`, como o dono pediu.

#### Duas camadas de captura

1. **Eventos, por script e hooks, sem modelo:**
   - o início e o fim de cada sessão;
   - cada skill chamada;
   - cada chamada de ferramenta, com início, fim e duração (PreToolUse e PostToolUse);
   - a duração de cada hook;
   - as recusas do guard e as perguntas de permissão, com o motivo;
   - o início e o fim de cada subagente, com modelo, effort e tokens.

   São fatos baratos e exatos, gravados como JSON por linha.
2. **Relato da operação, por um subagente sonnet de effort medium, ao fim de cada operação:**
   - Operações: `/request` (cada step), `/merge`, `/promote`, `/bugfix`, `/new-request`, `/draft-prompt`,
     `/import-workspace`, `/normalize-projects` e as demais skills que mudam estado.
   - O subagente roda em segundo plano e lê os logs oficiais do Claude Code (o transcript da sessão), junto com os
     eventos da camada 1. Ele grava uma entrada da operação:
     - o tempo total e o tempo por fase;
     - o tempo esperando a pessoa;
     - as ferramentas mais lentas;
     - as repetições e as recusas;
     - os tokens por subagente;
     - o que deu errado e uma linha de diagnóstico.
   - Recomendação: os números saem de um script determinístico, e o subagente só interpreta e resume. Já existe base para
     esse script: `workspace/scripts/performance/request-time.py` lê os transcripts e diz onde vai o tempo de um request,
     e `measure.py` mede.

#### `/bug-report`

- A pessoa digita `/bug-report <o que aconteceu>` a qualquer momento.
- A skill grava no log uma entrada com:
  - data e sessão;
  - a operação em andamento;
  - o texto da pessoa.
- Um subagente (sonnet, effort medium) junta o contexto:
  - os últimos eventos;
  - as últimas recusas e erros;
  - o comando que falhou;
  - a versão do workspace (`VERSION` e commit do core);
  - o sistema operacional.
- Saída: a entrada no log e um relato pronto para mandar ao produto, em Markdown, sem segredo e sem termos de empresa.
  É exatamente o que o dono montou à mão em 2026-12-08.
- Um comando junta os relatos de um período num documento só, ordenado por gravidade, pronto para virar plano
  (`/draft-prompt`).

#### Segurança e custo

- O log nunca é commitado nem sai da máquina, a não ser pelo relato que a pessoa exporta.
- Um transcript pode ter conteúdo sensível. A camada 1 grava só metadados (horários, nomes de ferramenta, códigos de
  saída, tamanhos), nunca o conteúdo. O `/bug-report` pode citar trechos, sempre passando pelo scan de segredos e pelos
  termos de empresa (`custom/core-terms.txt`) antes da exportação.
- O custo de um subagente por operação só existe com a flag ligada. O log tem rotação ou limite de tamanho.
- O fim de um subagente em segundo plano dispara o `UserPromptSubmit`, que é o mesmo efeito que o gatilho de rename da
  sessão (haiku) usa hoje. O subagente do log, quando roda, pode servir de gatilho e poupar o outro.

### 4. Flow probe no produto

- Hoje, só na manutenção: `.claude/flow-probe.md` confere cada operação de planos e requests no índice e grava uma
  linha em `logs/flow-probe.jsonl`. As operações conferidas:
  - criação de plano e de request;
  - promoção de plano;
  - início, conversão, devolução e descarte;
  - merge, promoção a `qa` e a `main`;
  - bugfix e arquivamento.

  Ao fim, mostra o quadro `FLOW PROBE`, com uma linha por operação e item:

  ```text
  ━━━ FLOW PROBE: <skill> ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  <operation> <item>:  index-check ok · status ok · file ok · history ok · remote ok · only ok · format skip
  Result:  OK | FAIL (<check>: <what was expected, what was seen>)   log: logs/flow-probe.jsonl
  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  ```

  As checagens:
  - `index-check`: o índice válido;
  - `status`: o status esperado;
  - `file`: o arquivo na pasta do status e só ali;
  - `history`: a última transição, desta execução;
  - `remote`: o commit no remote;
  - `only`: o commit só com os arquivos do item;
  - `format`: o formato do request.
- O dono quer esse quadro também no produto: a pessoa vê, ao fim de cada operação, que o fluxo no índice de `custom/`
  ficou certo, sem precisar perguntar.
- Diferenças a tratar no produto:
  - Na manutenção o probe é temporário: sai quando o log mostra cada operação OK (request `index-json-revalidate`). No
    produto ele vira parte do log detalhado:
    - com a flag ligada, roda e grava em `logs/`;
    - desligada, decidir se o quadro ainda aparece (as checagens são só leitura e baratas) ou se some.
  - As checagens passam a ser um script do produto (por exemplo `scripts/flow-probe.py`), e não um texto que o modelo
    segue passo a passo. A manutenção vira uma camada sobre ele, como as outras (`CLAUDE.md` "Layout").
  - Os lugares mudam:
    - `custom/` no lugar de `maintainers/`;
    - os clones de `custom/` e dos projetos;
    - os repositórios de cada projeto no `remote` de um merge ou de uma promoção.
  - Uma falha nunca para a skill e nunca vira aviso: vai para o log e para o quadro, e o `/bug-report` a inclui.

### 5. O fluxo dos projetos para `custom/`, POCs e tools, sem `qa`

A ideia do dono, que substitui a proposta do relato (uma `developer` só para `custom/my-docker/`), e que entra neste
primeiro request por decisão dele:

- Hoje o `custom/` só tem `main`, e toda sessão commita direto nela. As POCs e tools ficam fora do git flow
  (`workspace/CHANGELOG.md`: "The workspace itself, `custom/`, a POC and a tool are outside the flow").
- O fluxo é o mesmo dos projetos:
  1. cria a branch de trabalho;
  2. roda os testes do que foi alterado;
  3. faz o `/merge`, com o quadro de avisos, para uma branch `developer` nova;
  4. promove para `main`.
- A única diferença é que não há `qa`: a promoção vai de `developer` direto para `main`, sem candidato `rc`.
- É o mesmo modelo que a manutenção já usa aqui: tudo entra por um clone e pelo merge em `developer`, e os registros
  do índice (início, devolução, descarte, arquivamento) são commits de transição em `developer`.
- Vale para o repositório de `custom/` e para os repositórios de POCs e tools. Com o modelo de um repositório por tipo
  (`product-import-improvements`, item 1, que fica para depois), são três repositórios.
- Adoção: uma migração do `aiwp update` cria a `developer` a partir da `main` em cada um.
- Liga com o request `my-docker`, em `doing`, e com o fix do `/merge` de `custom/` travado (item 2 deste plano): o
  commit imediato de cada evento de step passa a ser um commit de transição em `developer`.

### 6. Lentidão: a matriz e2e inteira a cada passo de uma investigação

- Caso real (2026-12-08, um request de e2e do frontend de um projeto, com uma correção de acessibilidade no kit de
  componentes): a correção era de uma linha, o nome acessível de um botão do top bar. Do primeiro erro até o kit
  corrigido levou cerca de 1 hora. Só de matriz e2e foram uns 30 minutos, mais uns 10 de rodadas menores. A matriz
  tem 36 projetos (Chromium, Firefox e WebKit, em várias larguras e temas).

  | Hora (UTC) | O que rodou | Resultado | Tempo |
  | --- | --- | --- | --- |
  | 05:29–05:38 | matriz completa | 72 falhas, todas a mesma violação do kit | 544 s |
  | 05:42–05:48 | matriz, sondagem sem o top bar | 30 falhas (Firefox caindo no axe) | 363 s |
  | 05:50–05:53 | rodadas parciais | 57 e 100 ok | 1,2 + 2,8 min |
  | 06:19–06:24 | só acessibilidade, matriz toda | 156 ok, 24 pulados | 262 s |
  | 06:29–06:45 | matriz completa final | 480 ok, 24 pulados | 522 s |

- O que a regra já diz e não foi seguido: `workspace/rules/quality.md` "Tests" manda rodar, durante o trabalho, só os
  testes do que mudou e, depois de uma falha, só aquele teste. A regra fala de suíte, mas não de matriz (navegadores,
  larguras, temas, projetos), e a sessão tratou cada passo da investigação como se pedisse a matriz cheia.
- O que se quer:
  - **Investigação na menor fatia:** um navegador, uma largura, o teste que falhou; a matriz cheia uma vez só, na rodada
    final.
  - **Parar na falha repetida:** 72 de 72 falhas eram a mesma violação multiplicada pelos 36 projetos. A rodada para na
    primeira falha igual repetida (por exemplo um limite de falhas do runner) e mostra a falha uma vez, com a contagem.
  - **Limite de ambiente conhecido, registrado uma vez:** o Firefox headless cai no axe dentro do container, e o
    Chromium headless cai em `SpeechRecognition.available()`. Foram duas rodadas cheias para descobrir o primeiro. Um
    limite de ambiente achado vai para um registro do projeto (o que pula, por quê, quem testa à mão), e as próximas
    rodadas e sessões partem dele, sem sondar de novo.
- O log detalhado (item 3) é o que mostra esse caso sem precisar de uma investigação manual: tempo por comando,
  repetições e a pergunta da pessoa.
- Detalhe para o log: num disco que não diferencia maiúsculas (o padrão do macOS), dois workspaces cujo nome só difere na
  caixa gravam os transcripts na mesma pasta de `~/.claude/projects/`. O que separa os dois é o `cwd` de cada registro:
  a leitura do transcript filtra por ele.

### 7. Mensagem mandada no meio do trabalho fica sem resposta

- No mesmo caso, a pessoa perguntou, com a sessão trabalhando: "por que está demorando tanto essa alteração, a correção
  me parecia algo bem simples". A pergunta chegou ao modelo junto com o resultado de um teste, mas não saiu nenhum texto
  para a pessoa. A causa aparece só no raciocínio, e a sessão seguiu direto para o CHANGELOG e o commit.
- O que se quer: uma mensagem da pessoa no meio do trabalho sempre recebe resposta em texto, curta, antes de a sessão
  seguir. Uma pergunta é respondida; uma instrução é confirmada e aplicada.
- O log (item 3) grava cada mensagem da pessoa e se houve resposta, para medir.

## Orientações finais

1. Avalie esta proposta antes de agir.
2. Pergunte em caso de dúvida.
3. Pesquise as boas práticas na web só com termos genéricos: nunca um nome de empresa, cliente ou projeto, um caminho ou
   uma URL interna numa busca.
4. Não fique preso a este texto: evolua a ideia e proponha melhorias.
5. Lacunas encontradas:
   - Item 1: o dono do clone fica num `index.json` em `.work/clones/` (com lock) ou na configuração de cada clone?
   - Item 2: commit imediato de cada evento de step, ou o gate tolera a sujeira de outros requests?
   - Item 6: o limite de ambiente conhecido fica no projeto (versionado, para todos) ou no `custom/` (só desta máquina)?
   - Item 6: a regra da menor fatia vale só para e2e com matriz, ou para toda suíte parametrizada?
   - Item 7: a regra da resposta no meio do trabalho tem também uma checagem por hook, ou só a regra?
   - Item 3: o log fica em `logs/usage/` (regra do produto) com a flag em `.work/`, ou tudo em `.work/`?
   - Item 3: o subagente roda em toda operação, ou só nas que passam de um tempo mínimo?
   - Item 3: o Claude Code tem telemetria oficial (OpenTelemetry) que daria os tempos sem ler o transcript? Pesquisar
     antes de escolher a fonte.
   - Item 3: o `/bug-report` funciona com a flag desligada, só com o que houver?
   - Item 3: a manutenção ganha o mesmo log, como camada sobre o do produto (como o `flow-probe` faz hoje)?
   - Item 3: liga com o request `measure-quality-indicators` (em `to-do`), que mede indicadores de qualidade?
   - Item 4: com a flag desligada, o quadro `FLOW PROBE` ainda aparece no produto?
   - Item 4: o probe da manutenção (temporário) deixa de existir quando o do produto chegar, ou o `index-json-revalidate`
     o remove antes?
   - Item 5: o checkout de `custom/` fica em `developer` (onde entram os registros) ou em `main`
     (de onde as stacks de `custom/my-docker/` sobem de verdade)?
   - Item 5: qual é o comando de promoção (`/promote custom`, `/promote main custom`, ou o
     próprio `/promote main` reconhecendo `custom/`, POCs e tools)? E qual é a tag (`custom-vX.Y.Z`, `<item>/vX.Y.Z`)?
   - Item 5: que testes o gate roda para o que mudou em `custom/` (`custom/my-docker/`, `my-rules/`,
     registros) e numa POC ou tool?
   - Item 6: o `/rules add` espera o ok antes do commit?
   - Este request termina com uma promoção a `qa` (`/caw-promote qa`), para o workspace instalado de `developer`
     ganhar uma `rc` real e o fix chegar a quem instala por tag?

## Problema, opções e recomendação

- Problema: com várias sessões ao mesmo tempo, o Stop hook cobra o push de clones alheios e o `/merge` de `custom/`
  trava. O `custom/`, as POCs e as tools não têm o fluxo dos projetos. E o uso real não é medido nem relatado: cada
  problema precisou ser montado à mão.
- Opções principais e recomendação:
  - Dono do clone: um `index.json` em `.work/clones/` com lock, ou o próprio clone. Recomendado e decidido: o clone.
  - `/merge` de `custom/`: commit imediato de cada evento de step, ou o gate tolerando sujeira alheia. Recomendado e
    decidido: commit imediato, no formato do `start` e do `merged`.
  - Fonte dos tempos: OpenTelemetry (exige um coletor) ou hooks e transcript (sem serviço). Recomendado e decidido:
    hooks e transcript por padrão, OpenTelemetry opcional, com um receptor local na manutenção.
  - Checkout de `custom/` com duas branches: `developer` com cópia só leitura de `main` para as stacks, ou `main`.
    Decidido: `developer` e a cópia de `main`.

## Desenho, com as melhorias aceitas

- I-1: a versão de uma instalação de `developer` por `git describe` (por exemplo `0.2.0-rc.1+12.9cca36d`), gravada com a
  ref e o commit.
- I-2: os tempos vêm de hooks e transcript; o OpenTelemetry oficial do Claude Code é fonte opcional. Pedido do dono na
  resposta: um passo a mais, a manutenção abre um receptor local de telemetria para receber os dados das sessões do
  workspace instalado.
- I-3: os números da operação saem de um script determinístico; o subagente sonnet medium só interpreta.
- I-4: o fim do subagente do log serve de gatilho do rename da sessão quando os dois acontecem na mesma resposta.
- I-5: o `.claude/flow-probe.md` da manutenção vira camada sobre o script do produto.
- I-6: o `maintenance-speed-part-2` vem depois deste request (`suggested`), para usar o mesmo log.

## Decisões

- D-1: o dono do clone fica no próprio clone. Assumida, aceita pelo dono.
- D-2: commit imediato de cada evento de step. Assumida, aceita.
- D-3: flag em `.work/usage-log`, log em `logs/usage/`, 30 dias. Assumida, aceita.
- D-4: o subagente roda em toda operação que muda estado, com a flag ligada. Assumida, aceita.
- D-5: `/bug-report` funciona com a flag desligada. Assumida, aceita.
- D-6: o quadro `FLOW PROBE` aparece sempre. Assumida, aceita.
- D-7: a promoção do produto fica fora do request. Assumida, aceita.
- D-8: `notWith` o `index-json-revalidate`. Assumida, aceita.
- D-9: checkout de `custom/` em `developer`; as stacks sobem de uma cópia só leitura de `main`. Decisão do dono.
- D-10: `/promote main` com `custom`, POCs e tools como alvos, tag final `vX.Y.Z`, sem `rc`. Assumida, aceita.
- D-11: testes do que mudou por tipo de arquivo. Assumida, aceita.
- D-12: uma migração cria `developer`; o modelo de repositórios atual continua. Assumida, aceita.
- D-13: o limite de ambiente conhecido fica no projeto. Assumida, aceita.
- D-14: a menor fatia vale para toda suíte parametrizada. Assumida, aceita.
- D-15: a resposta no meio do trabalho é regra, medida pelo log. Assumida, aceita.
- Esforço: opus `high` nos steps 1 a 7, opus `medium` nos steps 8 e 9. Decisão do dono.
- Melhorias: todas (I-1 a I-6), mais o receptor local de telemetria. Decisão do dono.
- D-16: quatro níveis de teste (durante o trabalho; fim da implementação ou da onda, quando o executor decidir; merge
  em `developer` e promoção a `qa` só do delta, opus medium; de `qa` para `main` a suíte inteira, opus high). Decisão do
  dono, trazida da regra temporária que ele aprovou numa sessão do produto.
- D-17: o limite de ambiente guarda a versão do ambiente onde falhou e só é testado de novo quando ela muda. Decisão do
  dono.
- D-18: o brief de cada subagent leva, como texto, só as regras que valem para a tarefa, os requisitos, o que testar
  na fatia e o que mudou; o subagent não lê o ambiente. No produto e na manutenção. Decisão do dono.
- D-19: o rodapé de toda skill que muda estado sai do registro de execução, como a manutenção já faz, montado por
  script, com o log de uso ligado ou não. Decisão do dono: "seguir o mesmo padrão" da manutenção.
- D-20: disjuntor de investigação, no produto e na manutenção. Depois de duas rodadas sem resolver, contadas por falha
  e não por execução, a sessão se pergunta "posso seguir sem isso?": sim, skip com motivo e aviso, "não verificado"
  no fechamento, nunca para hard rule de segurança; não, mas há outras frentes, ataca-as e volta uma vez (a terceira
  e última rodada); bloqueante, para e pergunta à pessoa com cenário, impacto e sugestões, e ela pode ignorar, aumentar
  o effort (com limite de tempo) ou dizer como seguir. Decisão do dono. Assumida: o disjuntor substitui a subida
  automática da "Effort ladder" do produto.
- D-21: não duplicar regras nem scripts entre produto e manutenção; a manutenção importa e implementa só a diferença.
  Para regras, o `@` como referência em qualquer Markdown de instruções, definido no `AGENTS.md` do produto e anunciado
  por um hook de início de sessão do produto, com o índice de regras; o índice da manutenção vira um wrapper fino
  sobre ele. Decisão do dono. Assumidas: as duplicatas fora do que este request toca viram um request `ready` cada.
- D-22, decisões dos avisos do review do merge (2026-12-08):
  - W-1: o orquestrador lê uma vez os arquivos do perfil do agente (a definição e os `@` dela) e passa no brief; quatro
    revisores não leem quatro vezes o mesmo conteúdo. Requisitos, o que mudou e o que fazer estão com o executor; o
    agente que precisar de mais pede ao executor.
  - W-3: o `/promote qa` ganha uma revisão da integração, opus effort médio: cada merge revisou o seu código; a
    promoção garante que tudo junto funciona. Fixa o commit de `developer`, faz o merge, resolve conflitos e testa em
    `qa` o delta entre `qa` (atrás) e `developer` (novo); qualquer correção segue pelo `/bugfix qa` até o fim, atualiza
    `qa` e desce para `developer` sem novo teste.
  - W-5: só aumentar o effort, sem subagente imposto; limite de 15 minutos: nada deveria levar mais que isso para
    testar nos agentes de desenvolvimento. Testes do delta, revisão do código, qualidade e padrões, build, unitários
    quando a stack tiver; maximizar os determinísticos, e a llm só onde fizer diferença.
  - W-2, W-4, W-6, W-7: corrigidos. O mais importante do processo: nenhuma contradição entre regras (BR-22).
- Request: `product-urgent-fixes`.
