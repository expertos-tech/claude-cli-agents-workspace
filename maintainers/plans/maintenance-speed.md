# Manutenção mais rápida: a prova no request que muda a coisa, e confiança no que já foi provado

Status: awaiting the owner's approval (2026-12-07). Criticality: high.

## Contexto

Este é o plano final da investigação `request-speed` (`maintainers/plans/request-speed.md`, o desenho da
investigação; `maintainers/requests/doing/request-speed.md`, o request). O dono pediu que as decisões de teste fossem
tomadas sem perguntas e que, ao final, saísse um plano completo para melhorar a performance do mantenedor, tudo
pensado para ir também ao produto, com uma regra: nada é modificado antes da aprovação deste plano.

Até aqui só foram construídos instrumentos de medição, na branch `perf/request-speed`: o registro de execução
(`workspace/scripts/run-record.py`), o laboratório de defeitos plantados (`tests/proof-lab/`), o relatório de tempo
(`workspace/scripts/performance/request-time.py`) e o executor do request de referência
(`tests/proof-lab/reference.sh`). Nenhuma regra, skill, agente ou script do fluxo mudou de comportamento. Os
experimentos rodaram em cópias descartáveis, e os dados brutos ficam no `tmp/` ignorado pelo git.

## O que foi medido

| # | Medida | Resultado |
| --- | --- | --- |
| E-1 | Request de referência de ponta a ponta, sessão nova, sem contexto (`status --no-fetch`, um ajuste) | 38 min: 2 min no `/caw-request`, 36 min no `/caw-merge`; `check.sh` duas vezes, 34 min; modelo da sessão 3 min; qa e reviewer 3 min; US$ 3,78. Máquina ocupada: quieta seriam cerca de 24 min |
| E-2 | Prova do merge em cópia limpa, por parte | 624 s: `caw-work` 546 s (87,5%), gate do produto 58 s, `caw-guard` 8 s, as outras partes 11 s |
| E-3 | `tests/test-caw-work.sh`, 75 cenários, cada um sozinho | 541 s; 75 de 75 passam sozinhos; 15 cenários do git flow são 55%; o mais longo, 62 s |
| E-4 | O git facade da sessão no `PATH` da suíte | Uma rodada cria 88 mil processos, 4,9 mil deles o facade da raiz; sem ele `caw-work` leva 318 s (42% menos); a suíte `git-flow` do produto, 110 s em vez de 289 s |
| E-5 | Cenários lado a lado | Toda a parte da manutenção, 8 por vez e sem o facade: 90 s em vez de 565 s; o piso é o cenário mais longo |
| E-6 | Nova prova depois de um commit de uma linha de documento | 562 s: o gate do produto usa o que já passou (1 s), as oito suítes da manutenção rodam inteiras de novo |
| E-7 | Seleção pelo que mudou, nos 60 últimos pushes da `developer` | `caw-work` só era necessário em 38%; 47% não pediam nenhuma suíte da manutenção |
| E-8 | Protótipo (seleção, sem facade, 8 por vez) no laboratório de 10 defeitos | Pega os mesmos 9 de 10 que a prova de hoje; cópia limpa em 164 s em vez de 613 s; mudança só de doc, camada, settings ou hook da raiz: 2 a 35 s |
| E-9 | Provas direcionadas (sintaxe, um cenário, um teste unitário) | Pegam os mesmos 9 defeitos em menos de 30 s cada |
| E-10 | Defeito 08, uma regra que contradiz outra | Nenhum script pega; o reviewer pegou o caso equivalente nos dois esforços |
| E-11 | Reviewer medium contra high, dois casos com 5 problemas plantados cada, só o brief | 10 de 10 nos dois; medium 36 a 44 s e 47 mil tokens; high 57 a 64 s e 50 a 62 mil |
| E-12 | Desenvolvedor medium contra high, tarefa simples (`status --no-fetch`) | Mesmo código e mesmos cenários passando; 82 s e 62 mil tokens contra 94 s e 72 mil |
| E-13 | Desenvolvedor medium contra high, tarefa de segurança (três lacunas do guard) | Mesma decisão nas 119 linhas de comando do juiz escondido; 9,5 min e 161 mil tokens contra 11,4 min e 213 mil |
| E-14 | Contexto do primeiro turno de um subagente | 30 mil tokens por padrão; 3,9 mil com lista de ferramentas e sem `CLAUDE.md`; `developer` real de 20,7 mil para 7,0 mil; `qa` hoje 37 a 39 mil |
| E-15 | Regras duras, uma a uma, contra o código | 5 irreversíveis com código; 6 que o código já garante; 2 só texto; o guard da raiz não recusa push forçado nem remoção da `developer`, e não vê `gh repo delete` nem `gh api` com DELETE |
| E-16 | Reviews passadas (57 merges, 200 achados) | 78% dos achados corrigidos na sessão; a revisão é 21% do tempo do merge; o reviewer repetiu o qa em 6 de 8 merges porque recebeu o resultado dele |
| E-17 | Subagente em segundo plano com um comando preso | Dois ficaram 3,5 h parados em uma linha com `git push`, que a regra de permissão segura até alguém responder; a sessão não foi avisada (a causa é inferência, pelo último comando de cada um) |
| E-18 | O custo de uma chamada do git facade | git real 1,8 ms; facade no fast path 17 ms; facade com o check em Python 117 ms: 52 ms recompilam 5,8 mil linhas de código a cada chamada (`-B`, sem bytecode cache), 16 ms compilam as regex do `guard-bash.py`, que o modo `facade` carrega e quase não usa, e a decisão em si leva 14 ms; nenhum `.md` é aberto |
| E-19 | As suítes do produto, quando o merge as seleciona | 25 suítes, 2162 s uma depois da outra (36 min); a mais longa, `aiwp-gate`, 629 s; `check-workspace.sh` não roda nenhuma em paralelo; nos 60 últimos pushes a parte do produto foi 388 dos 954 min de prova. Outra sessão mediu o mesmo em um merge real: 2139 s |
| E-20 | Montar os repositórios git de um cenário | 60 montagens por rodada de `tests/test-caw-work.sh`; sem o facade, 0,13 s a básica e 0,35 a 0,39 s a do fluxo (com o facade, 0,51 s e 1,42 s); copiar uma já montada, 0,02 s. Um cenário de promoção leva 12,5 s, dos quais 0,4 s é a montagem: o tempo está nos comandos do fluxo rodando de verdade |

Limites: E-11 a E-13 têm um caso por célula, com tarefas pequenas e problemas plantados por um modelo; E-1 rodou com
a máquina ocupada; E-7 aplica os tempos de hoje a árvores passadas.

## Problema

O trabalho de um request já é rápido: fazer e provar a mudança de referência levou 2 minutos, e a regra de 2026-12-06
("o stage testa só a sua diferença") praticamente acabou com as suítes completas fora do merge. O tempo está no
merge, na promoção e no fix, e a causa é uma só: o repositório prova tudo de novo a cada vez que é usado.

1. `/caw-merge` roda todas as suítes, sempre, mesmo quando o request não tocou no que elas provam; 87% é uma suíte
   só, a do trabalho em clones e do git flow (E-1, E-2).
2. `/caw-promote qa` prova a diferença de novo, `/caw-promote main` roda tudo e mais a instalação de teste, e cada
   `/caw-bugfix` e cada descida rodam a prova outra vez, sobre commits que já foram provados no merge.
3. Uma linha escrita depois da review refaz os 10 minutos, porque nada registra o que já passou (E-6).

A revisão, o esforço e o contexto dos subagentes pesam menos no relógio, mas pesam em tokens e em erros, e as regras
duras têm lacunas no código que nenhum texto cobre.

## O princípio

Decisão do dono, 2026-12-07, tratada como correção (bugfix) e não como melhoria:

1. **A prova de uma mudança acontece no request que a faz**, em tempo de desenvolvimento: os testes do que foi
   criado ou alterado e do que chama o que foi alterado.
2. **O que foi provado e entrou na `developer` é confiado.** Os testes de uma implementação viram ferramenta do
   próximo request que mexer na mesma área; nunca um pedágio de todo merge, promoção ou fix.
3. **Usar não é desenvolver.** `/caw-merge`, `/caw-promote` e `/caw-bugfix` usam o fluxo, não o testam; o mesmo vale
   para `/merge`, `/promote` e `/bugfix` em um workspace instalado.
4. **Quem bloqueia são os guards e as validações determinísticas** (hooks, facade, varreduras, as checagens dos
   scripts do fluxo), não a repetição de testes.
5. **As ferramentas ficam prontas e nomeadas**: a regra diz "quem altera a área X chama as provas A, B e C", e
   `/caw-new-request` e `/caw-request` seguem isso.

## Opções

- **A. Só encurtar as suítes** (sem facade, em paralelo). Ganha cerca de 6 vezes na prova fria, mas continua
  provando a cada uso o que ninguém tocou.
- **B. Selecionar pelo que mudou e registrar o que passou**, mantendo a prova no merge e nas promoções. Resolve a
  repetição no merge; promoção, fix e descida continuam provando commits já provados.
- **C. O princípio acima**: a prova no request, o merge confere o registro, promoção e fix confiam nos merges; as
  suítes mais rápidas entram depois, como ferramenta de quem altera cada área.

## Recomendação

Opção C. As medições a sustentam: o request de referência gastou 34 de 38 minutos provando o que não tocou (E-1);
47% dos pushes da `developer` não pediam nenhuma suíte da manutenção (E-7); e as provas direcionadas pegam os mesmos
defeitos que a prova completa, em segundos (E-9). O que se perde, e como fica contido, está em "Riscos do princípio".

## Desenho

Cada pacote diz o que muda, a evidência, o equivalente no produto e como o risco é contido.

### Pacote 0 (bugfix): a prova pertence ao request que muda a coisa

O que cada momento faz:

| Momento | Hoje | Depois |
| --- | --- | --- |
| Stage de um request | os testes da diferença | os testes da diferença e as provas da área que o request declarou, gravados no registro de execução |
| `/caw-merge` | `tests/check.sh` inteiro, uma ou duas vezes, e a review | as validações determinísticas do que mudou (lint dos arquivos alterados, camadas, termos e segredos, changelog), a conferência do registro e a review |
| `/caw-promote qa` | a prova da diferença promovida | as validações da promoção (termos, traduções, versão, changelog); nenhuma suíte |
| `/caw-promote main` | tudo, estrito, e a instalação de teste | as mesmas validações e a review final; nenhuma suíte |
| `/caw-bugfix` e cada descida | a prova no fix e de novo em cada descida | a prova do fix no clone do fix; as descidas levam commits já provados |
| A prova completa (`tests/check.sh --all`) | obrigatória na produção | ferramenta: roda quando o dono pede |

- A conferência do registro no merge: para cada área que a diferença toca, o registro de execução
  (`.work/logs/<id>/request-steps.json`) precisa ter cada prova da área com resultado `pass` e com as entradas do
  commit final. A que falta, ou cujas entradas mudaram depois (uma correção da review), roda ali, só ela. Nada é
  repetido por causa de uma linha de documento (E-6).
- A tabela "área, provas" fica em um arquivo de dados (`tests/proofs.json`, impresso por
  `bash tests/check.sh --list`) e é citada em `.claude/rules/git.md` e `.claude/rules/process.md`:

| O request altera | Provas que ele chama |
| --- | --- |
| O git flow: `tests/lib/flow.sh`, `git-flow.py` e `.json`, `flow-*.py`, `guard_flow.py`, o facade | o ensaio do fluxo (abaixo), os testes unitários de `guard_flow` e a suíte do guard |
| O trabalho em clones: `tests/caw-work.sh` (open, run, status, close, publish, os hooks do clone) | os cenários do comando alterado |
| O guard e os hooks da raiz | `tests/test-caw-guard.sh` e a suíte do hook alterado |
| O instalador, um hook do produto, `setup-claude.sh` | `/caw-test-install` |
| Um script do produto | os testes unitários e a suíte desse script |
| Regras, skills, agentes, documentos | a verificação das camadas e o lint; o conteúdo é da review (E-10) |
| `tests/check.sh` e `tests/proofs.json` | o laboratório de defeitos plantados |

- O ensaio do fluxo, em um repositório temporário só: hoje 15 cenários montam cada um os seus repositórios e
  repetem a cadeia para chegar ao estado que testam, 51 chamadas de promoção, fix e descida por rodada. O ensaio
  monta uma raiz e um remoto uma vez e percorre a cadeia em ordem (candidata, segunda candidata, produção, fix de
  `qa`, descida, fix de `main`, descida), validando cada passo e testando as recusas no estado em que elas valem,
  já que uma recusa não muda nada. Falhou um passo: corrige-se e roda-se de novo no mesmo repositório, a partir da
  cópia guardada do passo anterior (copiar a montagem leva 0,02 s, E-20). O ganho não vem de montar menos, vem de
  não repetir a cadeia; o tempo do ensaio ainda não foi medido.
- `/caw-new-request` escreve, em cada stage do request, as provas que ele chama, tiradas da tabela;
  `/caw-request` roda essas provas no stage, pelo registro, e não outras. A regra escrita: os testes de uma
  implementação são validados nela; provados e levados à `developer`, não viram teste obrigatório do repositório.
- O que muda de texto e de código: `.claude/rules/process.md` passos 4 e 5, `CLAUDE.md` passo 5, a regra do push de
  `/caw-merge`, `/caw-check`, `/caw-commit` (que hoje exige a suíte a cada commit), `/caw-promote`, `/caw-bugfix`, o
  `proof_plan` de `tests/lib/flow.sh` e `tests/check.sh`.
- No produto, o mesmo princípio:
  - as suítes do produto nunca rodam em um workspace instalado; isso já é assim;
  - `/merge` de um projeto hoje roda o comando de teste completo do projeto na fase 1, e de novo a cada correção;
    passa a rodar o que o projeto declara para o merge (pacote 3) e, sem declaração, o build e os testes da
    diferença, que a wave já rodou e registrou; `/promote` e `/bugfix` não repetem testes;
  - o texto entra em `workspace/rules/quality.md` "Tests", `workspace/rules/git.md`,
    `workspace/rules/request-writing.md`, `workspace/templates/request.md` (as provas de cada step) e nas skills
    `new-request`, `request`, `merge`, `promote` e `bugfix`; as camadas da manutenção acompanham.

#### Riscos do princípio

- **Regressão entre áreas.** Uma mudança em A quebra B sem tocar nas entradas de B. Hoje a suíte inteira pegaria
  isso no merge; depois, aparece no uso. Fica contido assim: os scripts do fluxo e os guards são escritos para
  recusar, e não seguir, quando o estado não é o esperado; um caminho que não cai em nenhuma área faz o merge falhar, para o mapa
  não ficar incompleto em silêncio; a prova completa continua existindo como ferramenta; e cada falha achada no uso
  entra como fix, com o teste que faltava.
- **O registro como evidência.** Quem grava é o executor (`run-record.py`), com o código de saída e o resumo das
  entradas, nunca o agente à mão; `.work/logs/` entra nos caminhos em que o guard recusa escrita direta; a review
  recebe o registro.
- **Proteções escritas mudam**: a regra do push da `developer` e a prova estrita da produção. `product.md` pede um
  plano com a decisão do dono para isso: é este.

### Pacote 1: as ferramentas de prova mais rápidas

Com o pacote 0, as suítes rodam só quando alguém altera a área delas; este pacote encurta essa espera e deixa o
facade mais barato para toda sessão.

- `tests/test-caw-work.sh` tira o facade herdado da sessão do seu `PATH`, como `tests/test-caw-guard.sh` já faz; os
  cenários que testam o facade continuam pondo o do próprio repositório de teste (E-4).
- Os cenários rodam lado a lado, cada um em um processo (`--jobs`, padrão 8), no padrão que
  `workspace/scripts/tests/git-flow/test-git-flow.sh` já usa; as partes da manutenção de `tests/check.sh` também (E-5).
- O cenário mais longo (`test_publish_is_atomic_or_nothing`, 62 s) é dividido: ele é o piso do paralelo.
- O facade em si mais barato, para toda sessão e não só para a suíte: o modo `facade` de `tests/caw-guard.py` e de
  `workspace/scripts/guard_flow.py` deixa de carregar o `guard-bash.py` (3,7 mil linhas, lidas e compiladas a cada
  `git`), e o fast path em bash perde os processos que não precisa criar (E-18).
- Bytecode cache em `.work/cache/python/` de cada workspace, ideia do dono, por `-X pycache_prefix`, que funciona com
  `-I`: o check do facade e os hooks de `PreToolUse` deixam de recompilar o fonte a cada chamada. Medido em uma
  cópia: 79 ms sem cache, 205 ms na primeira chamada, que grava, e 38 ms nas seguintes; o Python refaz sozinho o
  arquivo cujo fonte mudou. Vale para o produto instalado e para a manutenção, sem escrever dentro do core, e some
  com o workspace; `.work/cache/` fica aberta para outros caches, cada um em sua pasta. Duas condições: o prefixo passa a guardar também o bytecode da biblioteca padrão, que o Python
  deixa de ler do sistema; e `.work/cache/python/` entra nos caminhos que o guard e as regras `deny` protegem, porque
  um `.pyc` trocado ali seria executado pelo guard sem deixar rastro no git.
  O cache só vale para um módulo carregado por outro: o arquivo chamado direto (`python3 guard-bash.py`) é
  recompilado sempre. Os scripts grandes chamados direto por um hook ou por uma suíte (`guard-bash.py`, 3,7 mil
  linhas; `workspace-import.py`, 5,6 mil) ganham uma entrada fina que carrega o módulo.
- Isolamento: o que um cenário exporta e não desfaz (a variável de sessão do `flow_fixture`, `GATE_TERMS_OUT`) passa
  a ser desfeito; `--only <nome que não existe>` sai com 2 em vez de "ok: 1 tests".
- No produto: o mesmo corte do facade herdado em uma função comum das suítes (duas suítes do produto hoje falham
  quando rodadas de dentro de uma sessão, por causa dele), e as suítes lado a lado em
  `workspace/scripts/check-workspace.sh`, que hoje roda as 25 em série (E-19). O piso passa a ser a suíte mais longa
  (`aiwp-gate`, 629 s), que ganha `--jobs` por cenário. Antes de ligar o paralelo, uma verificação de que nenhuma
  suíte divide estado com outra: portas, Docker, `HOME`.
- Risco: o paralelo esconder dependência de ordem. Contido por E-3 (todos passam sozinhos) e pelo laboratório, que
  roda a cada mudança de `tests/check.sh`. Várias sessões ao mesmo tempo disputam processador: `--jobs 8`, não mais.

### Pacote 2: o registro e o mapa das áreas

- `tests/proofs.json` lista cada prova: o que ela prova, o comando, a área (os caminhos que são entrada dela) e o
  tempo medido. `tests/check.sh` e a conferência do merge leem dali.
- Todo caminho versionado cai em uma área ou na lista explícita "sem prova"; um caminho que não cai em nada faz o
  merge falhar (E-7).
- O registro de execução, já construído, guarda de cada prova o resultado e o resumo das entradas. Entradas iguais:
  a prova não roda de novo. É a ideia do dono de não repetir uma etapa que já passou.
- Entradas estreitas: o trabalho em clones depende dos scripts que ele de fato lê (53 arquivos, vistos em um
  rastreio), não de todo `workspace/scripts/*.py`; os testes de cobertura do produto são prova da área dos scripts
  Python, não de um README.
- A review começa junto com a conferência do registro, sobre o mesmo commit.
- No produto: a fase 1 do `aiwp-gate.sh` já guarda o que passou para os checks do `validate.sh`; o mesmo registro
  por entradas passa a valer para os testes do projeto.
- Risco: um mapa errado deixa de pedir uma prova. Contido pela falha em caminho desconhecido e pelo laboratório,
  que roda quando o mapa muda: o protótipo da seleção pegou os mesmos 9 de 10 (E-8).

### Pacote 3: uma definição das provas, por momento e por grupo

- O mesmo `tests/proofs.json` diz o que roda em cada momento, como na tabela do pacote 0: no stage, a prova
  direcionada do que mudou (sintaxe, o cenário ou o teste unitário do que foi tocado, E-9) e as provas da área; no
  commit, nada; no merge, as validações determinísticas, a conferência do registro e a review; nas promoções e nos
  fixes, as validações do fluxo.
- Regras, skills e agentes deixam de repetir comandos de prova e apontam para a definição. Saem as contradições já
  inventariadas, entre elas: `/caw-commit` exige `/caw-check` a cada commit; o `developer` da manutenção manda rodar
  "a suíte do que mudou"; o `script-engineer` manda rodar a suíte tocada; o `qa` lista `tests/check.sh` entre as
  suas suítes. Uma verificação nova falha quando uma skill ou um agente manda rodar a prova completa.
- Grupos de testes, a ideia do dono: cada parte é um grupo com um parágrafo (o que prova, quando é preciso),
  impresso por `bash tests/check.sh --list`. `/caw-new-request` escreve no request os grupos que cada stage pede;
  `/caw-request` roda esses.
- A prova por `--dry-run` não entra como regra geral: só um script do produto tem um `--dry-run` de verdade, e a
  sintaxe mais o cenário do comando tocado pegam o mesmo em segundos (E-9).
- No produto: o mesmo formato em `custom/my-tests/<projeto|poc|tool>/`, com um `order.json` que lista os passos na
  ordem, cada passo um script ou um prompt, as entradas de cada um e o momento em que roda (na wave, no merge). É o que só o projeto sabe sobre a própria
  qualidade. A sessão de trabalho não edita a prova que a julga: o guard recusa a escrita ali fora de um request
  sobre os testes.

### Pacote 4: subagentes com contexto mínimo e que não ficam presos

- Cada agente declara a lista de ferramentas (`tools:`), `omitClaudeMd: true` e um pacote de regras de 1 a 2 mil
  tokens só do seu tipo de tarefa, carregado por `skills:`; as regras duras chegam por um hook `SubagentStart` de
  seis linhas, não pelo brief (E-14). O `qa`, que hoje herda todas as ferramentas, é o primeiro.
- O modelo de brief ganha as linhas `RULES`, `HARD RULES`, `PROGRESS` e `RETURN`, tudo por caminho.
- Nenhum subagente digita `git push` nem `gh`: a linha fica nas regras duras do hook, e a sessão que orquestra dá um
  prazo a cada subagente pelo arquivo de progresso, parando e relançando o que passar dele (E-17).
- Quem faz o trabalho, por tamanho: um ajuste de um stage a sessão faz ela mesma (foi assim que a referência levou
  2 minutos); stages com vários arquivos ou em paralelo vão para subagentes. O texto de hoje diz as duas coisas
  ("esta sessão é o developer" e "execute com subagentes").
- No produto: os mesmos campos em `workspace/rules/agents/*.md` e o modelo de brief de `workspace/rules/models.md`.
- Risco: sem `CLAUDE.md`, o subagente não lê as regras duras. Contido pelo hook e pelo código que já as garante; o
  pacote 7 fecha antes o que o código não garante.

### Pacote 5: esforço medium por padrão, high pela escada

- `developer`, `script-engineer` e `reviewer` em medium, hooks e segurança incluídos; high quando duas tentativas
  falharam (a escada que já existe) ou quando o dono pede (E-11, E-12, E-13).
- O `qa` do merge continua em high até ser medido nos mesmos casos plantados: não foi comparado.
- Muda a regra de hoje, "high para hooks, instalador, segurança e ações de risco".
- Risco: a amostra é pequena. Contido pela escada, pela review e pelos casos plantados, que viram teste de regressão
  da review (pacote 6).

### Pacote 6: a revisão, mantida e mais barata

- Um reviewer, medium, sem contexto da sessão, como hoje. O brief dele nunca leva o resultado do `qa` (E-16).
- O `qa` do merge roda em paralelo com o reviewer, com a lista de ferramentas do pacote 4.
- Review de retorno: um reviewer, sobre a diferença da correção; a dupla de hoje não achou nada a mais.
- Os dois casos plantados entram ao lado de `tests/review-fixtures/`, como ferramenta de quem altera a review ou o
  reviewer: chamam o modelo, então nunca rodam sozinhos.

### Pacote 7: regras duras, primeiro o código e depois o texto

- O guard da raiz passa a recusar o push forçado e a remoção da `developer`, e a pedir confirmação em
  `gh repo delete` e em `gh api` com DELETE de um repositório ou de uma referência. Dois protótipos já acertam os 17
  casos centrais e mantêm os 38 vizinhos (E-13, E-15).
- Os hooks de um clone de trabalho da manutenção ganham a varredura de segredos, além da de termos: o remoto é
  público.
- Depois disso, o texto das regras duras encolhe de cerca de 2 mil para 1 mil tokens: o que o código garante vira
  uma linha que aponta para ele.
- Pedido do dono contra uma regra que não é dura: uma pergunta, uma vez por request, com "seguir assim mesmo" e
  "cancelar e seguir a regra". Regra dura irreversível nunca vira pergunta. Sai o conflito entre "o humano pode
  sobrepor qualquer regra" e as travas.
- No produto: as leituras de push corrigidas (`@`, `heads/<nome>`, opções abreviadas) ficam em
  `workspace/scripts/guard_flow.py`; o `gh` fica de fora, porque o produto o deixa ao modo de permissão de propósito.

### Pacote 8: medir sempre

- `/caw-merge` termina com uma linha do `request-time.py`: tempo ativo, parcela de prova, quantas provas completas.
- `OTEL_LOG_TOOL_DETAILS=1` na telemetria, para o painel mostrar qual comando custou o quê.
- O laboratório de defeitos é a prova de quem altera `tests/check.sh` ou `tests/proofs.json`; o request de
  referência roda sob pedido (cerca de US$ 4 por rodada).
- Os instrumentos já construídos ficam: o registro de execução é a evidência dos pacotes 0 e 2.

## O que as hipóteses do dono viraram

| Hipótese | Resultado |
| --- | --- |
| As sessões de request rodam dezenas de testes desnecessários | Confirmado, e maior do que a hipótese: fora do merge já foi resolvido em 2026-12-06; no merge, na promoção e no fix o repositório prova de novo o que ninguém tocou (E-1, E-6, E-7) |
| Build completo ou `--dry-run` para saber que nada quebrou | A prova direcionada pega o mesmo em segundos; `--dry-run` não existe na maioria dos scripts (E-9) |
| Reviewer em opus high por padrão | Medium achou o mesmo nos casos plantados; high fica para quando o dono pedir (E-11) |
| Medium é quase igual a high | Sim nas três comparações; medium gastou de 13% a 44% menos tempo (E-11 a E-13) |
| Subagentes não precisam ler as regras do workspace | Confirmado: o contexto cai de 20,7 mil para 7,0 mil tokens, e as regras apontadas quase nunca eram lidas (E-14) |
| A sessão executora como orquestradora | Já é assim nos requests grandes; no ajuste pequeno, fazer direto é mais rápido |
| Subagentes mandam progresso | Possível, e necessário pelo motivo inverso: saber quando um parou (E-17) |
| As regras duras são mesmo necessárias? | As irreversíveis, sim, e o guard tinha lacunas justamente nelas; seis podem encolher no texto (E-15) |
| Não repetir uma etapa que já passou | Virou o princípio do plano: a prova no request, o registro como evidência (E-6) |

## Metas

| Medida | Hoje | Meta | Como se confere |
| --- | --- | --- | --- |
| Request de referência de ponta a ponta, máquina quieta | cerca de 24 min | até 6 min | `tests/proof-lab/reference.sh` |
| `/caw-merge` de um request que não toca scripts: tempo de prova | 613 s | até 30 s | `request-time.py` |
| Nova prova depois de uma linha escrita no merge | 562 s | nenhuma | o registro |
| Suítes em uma promoção, em um fix e em cada descida | uma prova por operação; tudo e a instalação de teste na produção | nenhuma | `request-time.py` |
| Chamadas do fluxo para provar uma mudança do git flow | 51 por rodada, em 15 cenários | a cadeia uma vez, a medir | o ensaio |
| A prova completa, quando alguém a chama: manutenção | 613 s | até 170 s | laboratório, arranjo `gate` |
| A prova completa, quando alguém a chama: produto | 2162 s | até 700 s, estimativa: o piso é a suíte mais longa | `bash tests/check.sh --part product --all` |
| Primeiro turno de um subagente | 15 a 39 mil tokens | até 8 mil | `request-time.py` e os transcripts |
| Defeitos plantados pegos pelas provas das áreas | 9 de 10 | 9 de 10 | laboratório |
| Problemas plantados que a review acha | 10 de 10 | 10 de 10 | os dois casos plantados |

## Execução

| Ordem | Request | Pacotes | Onde | Esforço |
| --- | --- | --- | --- | --- |
| 1 | `request-speed` (o atual, stages restantes), como fix | 0, 2 e 8 | esta branch, um `/caw-merge` no fim | high: muda o gate e o `proof_plan` do fluxo |
| 2 | `proof-tools` | 1 e o ensaio do fluxo | request novo | medium, ou o que a D-3 decidir |
| 3 | `proofs-definition` | 3, 5 e 6 | request novo | medium |
| 4 | `subagent-context` | 4 | request novo, com `/caw-test-install` pelo hook | o que a D-3 decidir |
| 5 | `guard-gaps` | 7 | request novo | o mesmo critério |
| 6 | `my-tests` (produto) | o código do lado do produto dos pacotes 0, 2 e 3 | request novo, depois de `work-folder` e `index-json` | a definir no request |

- O item 1 muda o próprio gate. Pelo princípio, ele chama as provas da área que altera: o laboratório de defeitos e,
  por tocar o `proof_plan` do fluxo, os cenários do fluxo de hoje, uma vez, como ferramenta.
- `test-the-difference` e `fast-suites` continuam absorvidos. `merge-queue` e `final-review` também mudam
  `/caw-merge`: rodam depois do item 1, um de cada vez, na ordem de `maintainers/requests/README.md`.
- `/.work/` sai do `exclude` local e entra no `.gitignore` versionado quando `work-folder` chegar à `developer`.

## Decisões

Já decididas pelo dono (2026-12-07):

- O princípio da seção "O princípio", como correção, antes de qualquer melhoria.
- As instruções entram em `git.md`, em `/new-request` e em `/request`, no produto e nas camadas da manutenção.
- O ensaio de uma mudança do fluxo usa um repositório temporário só.
- O bytecode cache fica em `.work/cache/python/` de cada workspace.

Para o dono:

- **D-1.** Aprovar o plano e a ordem da tabela "Execução"? Recomendado: sim, com os pacotes 0, 2 e 8 nesta branch.
- **D-2.** A produção (`/caw-promote main`) também deixa de rodar suítes e a instalação de teste, e a prova completa
  vira ferramenta que o dono chama quando quiser? É a leitura do princípio ao pé da letra e muda uma proteção
  escrita. Recomendado: sim; o risco que sobra é o de "Regressão entre áreas".
- **D-3.** Esforço medium por padrão também para hooks, instalador e segurança, com high pela escada? Recomendado:
  sim, com o `qa` do merge em high até ser medido.
- **D-4.** O reviewer fica em medium, e não em high como na hipótese inicial? Recomendado: sim.
- **D-5.** O `gh` (remoção de repositório e de referência) fica só no guard da manutenção, ou vai também ao produto,
  que hoje o deixa ao modo de permissão de propósito? Recomendado: só na manutenção, e uma pergunta à parte no
  request `guard-gaps` para o produto.
- **D-12.** No produto, o `/merge` de um projeto sem nada declarado em `custom/my-tests/` passa a rodar o build e os
  testes da diferença, e não mais a suíte completa do projeto? Afeta os projetos de quem usa o workspace.
  Recomendado: sim, com a suíte completa no merge para o projeto que a declarar.

Assumidas, que o dono pode derrubar:

- **D-6.** O formato das provas é um só, `proofs.json` aqui e `order.json` em `custom/my-tests/` do produto.
- **D-7.** A sessão faz ela mesma o ajuste de um stage; subagentes para stages maiores ou em paralelo.
- **D-8.** `--dry-run` não vira prova obrigatória; fica onde já existe.
- **D-9.** O registro de execução fica como foi construído: uma pasta por branch de trabalho em `.work/logs/`, apagada
  com a branch; as provas de um clone de promoção ficam fora dele por ora.
- **D-10.** A pergunta "seguir assim mesmo ou seguir a regra" vale só para regra que não é dura, uma vez por request.
- **D-11.** O check do facade continua em Python. Um binário em Go foi medido como o mais rápido (5 ms para o
  equivalente ao check, contra 117 ms hoje), mas as regras do fluxo são lidas por três chamadores (o hook de Bash, o
  facade e os hooks de um clone): ou passam a existir em duas linguagens, ou tudo é reescrito, com os testes. O
  binário também precisa ser construído por sistema e ficar onde a sessão não escreve. Antes disso vêm os cortes do
  pacote 1, entre eles o bytecode cache em `.work/cache/python/` (medido: 41 ms a menos por chamada). Volta a ser avaliado se o facade ainda aparecer na medição do pacote 8.

## Fora do plano

- Apagar os cenários que existem: eles ficam como ferramenta da área até o ensaio do fluxo os substituir.
- Times de agentes: carregam o `CLAUDE.md` inteiro e custam mais tokens.
- Uma prova completa agendada: fica a pedido do dono.
