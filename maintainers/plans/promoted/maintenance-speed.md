# Manutenção mais rápida: a prova no request que muda a coisa, e confiança no que já foi provado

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
| E-21 | As validações do merge sem as suítes (`tests/check.sh --part product --floor`), nesta branch, que mexe em scripts do produto | 58 s, dos quais 57 s são o lint em containers (`validate`); as suítes ficam de fora |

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
defeitos que a prova completa, em segundos (E-9). O que se perde, e como fica contido, está em "Riscos da parte 1".

## Desenho

O plano tem duas partes, cada uma com o seu request. A parte 1 corrige o problema imediato e sobe para a
`developer` antes de qualquer outra coisa. A parte 2 só começa depois dela: mede de novo em cima da stack
corrigida e avalia se ainda falta alguma correção; se faltar, ela mesma escreve o request da parte 3.

| Parte | Request | O que entrega |
| --- | --- | --- |
| 1 | `maintainers/requests/maintenance-speed-part-1.md` | A correção: a prova no request que muda a coisa, merge, promoção e fix sem suítes, um repositório git temporário só, e o bytecode cache do Python |
| 2 | `maintainers/requests/maintenance-speed-part-2.md` | As mesmas medições refeitas na stack corrigida, a avaliação de cada pacote candidato abaixo e, só se alguma correção ainda for necessária, o request `maintenance-speed-part-3.md` |

## Parte 1: a correção e o bytecode cache

### A regra

Um fix ou uma melhoria, no mantenedor ou no produto, é validado e testado durante a sua implementação. Os testes
que ele escreveu ficam guardados para a próxima alteração da mesma coisa; não viram teste obrigatório de quem só usa
a coisa. Os exemplos do dono:

- Um request altera o `/merge` ou o `/caw-merge`: todos os testes dos scripts envolvidos rodam nesse request, e ele
  é entregue na `developer`.
- Outro request qualquer, que não muda nada no `/merge`: executar o `/merge` para entregá-lo não roda os testes dos
  scripts do `/merge`.
- Um request que precisa validar git, fluxo ou regras do fluxo usa um repositório git temporário único, e vai e
  volta nele com os comandos do próprio git. Nunca um repositório novo a cada teste.
- Testes que montam repositórios existem só no mantenedor, quando ele altera um fluxo dele ou do produto.
- O produto recebe o script que executa a sua função, não um script que se testa a cada solicitação.

### O que cada momento faz

| Momento | Hoje | Depois |
| --- | --- | --- |
| Stage de um request | os testes da diferença | os testes da diferença e as provas das áreas que o stage tocou, gravados pelo executor |
| `/caw-merge` | `tests/check.sh` inteiro, uma ou duas vezes, e a review | as validações determinísticas (lint dos arquivos alterados, camadas, termos, traduções pendentes, changelog), a conferência das provas e a review |
| `/caw-promote qa` | a prova da diferença promovida, com as suítes | as validações da promoção; nenhuma suíte |
| `/caw-promote main` | tudo, estrito, e a instalação de teste | as validações, a prova dos documentos e a review final; nenhuma suíte, nenhuma instalação de teste |
| `/caw-bugfix` e cada descida | a suíte no fix e de novo em cada descida | as provas das áreas que o fix tocou, no clone do fix; as descidas levam commits já provados |
| A prova completa (`tests/check.sh --all`) | obrigatória na produção | ferramenta: roda quando o dono pede |

As validações já existem separadas das suítes: o gate do produto tem o modo `--floor` ("skip the script suites;
every other check still runs"), e na manutenção são a verificação das camadas e a varredura de termos. O que muda é
que o merge passa a rodar só elas.

### As áreas e as suas provas

Um arquivo de dados (`tests/proofs.json`, impresso por `bash tests/check.sh --list`) diz, para cada área, os
caminhos que a formam e as provas que quem a altera chama. As regras citam o arquivo; `.claude/rules/git.md` traz a
linha do git flow por extenso.

| O request altera | Provas que ele chama |
| --- | --- |
| O git flow: `tests/lib/flow.sh`, `git-flow.py` e `.json`, `flow-*.py`, `guard_flow.py`, o facade | o ensaio do fluxo no repositório temporário, os testes unitários de `guard_flow` e a suíte do guard |
| O trabalho em clones: `tests/caw-work.sh` (open, run, status, close, publish, os hooks do clone) | os cenários do comando alterado |
| O guard e os hooks da raiz | `tests/test-caw-guard.sh` e a suíte do hook alterado |
| O instalador, um hook do produto, `setup-claude.sh` | `/caw-test-install` |
| Um script do produto | os testes unitários e a suíte desse script |
| Regras, skills, agentes, documentos | nenhuma suíte: as validações do merge e a review (E-10) |
| `tests/check.sh` e `tests/proofs.json` | o laboratório de defeitos plantados |

- `/caw-new-request` escreve em cada stage as provas que ele chama, tiradas do arquivo; `/caw-request` roda essas
  provas no stage, pelo executor (`workspace/scripts/run-record.py`, já construído), que grava o comando, o commit e
  o resultado.
- A conferência no merge: para cada área que a diferença toca, cada prova da área precisa de um resultado `pass`
  gravado em um commit igual ou posterior ao último commit da branch que mexeu nos caminhos da área. A que falta
  roda ali, só ela. Uma linha de documento escrita depois da review não refaz nada (E-6).
- Um caminho que não cai em nenhuma área nem na lista "sem prova" faz o merge falhar com o nome do caminho, para o
  mapa nunca ficar incompleto em silêncio.

### Um repositório git temporário só

Hoje `tests/test-caw-work.sh` monta repositórios 60 vezes por rodada, e 15 cenários repetem a cadeia inteira para
chegar ao estado que testam: 51 chamadas de promoção, fix e descida (E-20).

- Um comando abre o repositório temporário do request: uma raiz na `developer`, um remoto local com `developer`,
  `qa` e `main`, e um clone de trabalho, com os scripts do fluxo da branch que está sendo alterada. Fica na pasta
  temporária do trabalho e some com ele.
- Pontos de retorno com os comandos do git: marcar um ponto guarda as referências da raiz, do remoto e do clone;
  voltar a ele as repõe e limpa as árvores de trabalho. Nenhuma cópia de pasta, nenhuma montagem nova.
- O ensaio do fluxo percorre a cadeia em ordem nesse repositório (candidata, segunda candidata, produção, fix de
  `qa`, descida, fix de `main`, descida), validando cada passo e testando cada recusa no estado em que ela vale.
  Falhou um passo: corrige-se o script, volta-se ao ponto anterior e roda-se de novo, no mesmo repositório.
- A parte 1 usa o ensaio para provar a sua própria mudança no fluxo (promoção e fix sem suítes). Os 75 cenários de
  hoje ficam como estão, como ferramenta; a conversão deles para o repositório único é um pacote candidato.

### Bytecode cache do Python

- `.work/cache/python/` de cada workspace (a raiz, na manutenção), por `-X pycache_prefix`, que funciona com `-I`.
  Os hooks e o check do facade rodam hoje com `-B`, que proíbe gravar o bytecode: 12 chamadas nas settings da raiz
  e 7 nas do produto. Medido em uma cópia: 79 ms sem cache, 205 ms na primeira chamada, que grava, e 38 ms nas
  seguintes.
- O Python refaz sozinho o arquivo cujo fonte mudou; `aiwp update` limpa a pasta, como o dono pediu ("depois só
  muda no caso de haver um update").
- O arquivo chamado direto nunca é guardado. Os scripts grandes chamados direto por um hook (`guard-bash.py`, 3,7
  mil linhas, a cada comando Bash) ganham uma entrada fina que carrega o módulo.
- Condições: o prefixo guarda também o bytecode da biblioteca padrão; a pasta entra nos caminhos que o guard e as
  regras `deny` protegem, porque um `.pyc` trocado ali seria executado pelo guard sem rastro no git; e um cache
  ilegível ou corrompido nunca muda uma decisão: o hook o descarta e roda do fonte.
- `.work/cache/` fica aberta para outros caches, cada um em sua pasta, ignorada pelo git e fora do core instalado.

### No produto, na parte 1

- Já é assim: em um workspace instalado `scripts/check-workspace.sh` imprime uma linha e sai, e nenhuma suíte do
  produto roda. O `/merge` de um projeto roda os testes do projeto, que é a prova do request que alterou o projeto.
- Entra agora: a regra em `workspace/rules/quality.md` "Tests" e no que `/new-request` e `/request` leem
  (`workspace/rules/request-writing.md`, as duas skills); a regra do repositório temporário único em
  `workspace/rules/scripts.md`; o bytecode cache nos hooks do produto; as camadas da manutenção acompanham.

### Riscos da parte 1

- **Regressão entre áreas.** Uma mudança em A quebra B sem tocar nos caminhos de B. Hoje a suíte inteira pegaria
  isso no merge; depois, aparece no uso. Fica contido assim: os scripts do fluxo e os guards são escritos para
  recusar, e não seguir, quando o estado não é o esperado; o caminho fora do mapa faz o merge falhar; a prova
  completa continua existindo como ferramenta; e cada falha achada no uso entra como fix, com o teste que faltava.
- **O registro como evidência.** Quem grava é o executor, com o código de saída, nunca o agente à mão; a pasta do
  registro entra nos caminhos em que o guard recusa escrita direta; a review recebe o registro.
- **Proteções escritas mudam**: a regra do push da `developer` e a prova estrita da produção. `product.md` pede um
  plano com a decisão do dono para isso: é este, e a decisão está em "Decisões".
- **O bytecode em uma pasta que a sessão alcança.** A proteção é a do guard e das regras `deny`, a mesma de
  `.history/merge-orders/`: um comando que esconde o caminho não é visto. O dono autorizou a pasta.

## Parte 2: medir de novo e decidir o que ainda falta

Os pacotes abaixo foram dimensionados com números da stack de antes da correção. Com a parte 1, as suítes só rodam
quando alguém altera a área delas, e vários desses números mudam. Por isso a parte 2 não constrói nenhum deles:

- Refaz as medições deste plano na `developer` com a parte 1, pelos mesmos comandos, e grava cada número ao lado do
  de antes e da meta: o request de referência de ponta a ponta, a prova do merge de uma mudança de regras e de uma
  mudança de scripts, a prova depois de uma linha escrita no merge, uma promoção, uma produção, um fix e uma
  descida, o custo de uma chamada de hook e do facade com o cache, os defeitos plantados, o tempo das provas de
  cada área quando um request as chama, o contexto do primeiro turno de um subagente e os merges reais que entraram
  depois da parte 1.
- Avalia cada pacote candidato: ainda necessário, não mais necessário ou mudado, sempre por um número que mostre um
  custo que sobrou (tempo, tokens, uma falha), nunca por opinião. Avalia também o que a parte 1 deixou: uma
  regressão achada no uso, uma prova pedida sem necessidade, uma área que falta no mapa.
- Se algo ainda for necessário, escreve o request `maintenance-speed-part-3.md`, só com isso. As decisões sem
  melhor alternativa (D-3, D-4, D-5, D-12 e D-13) são perguntadas ao dono antes, de uma vez, com a evidência nova.
- Se nada for necessário, não há parte 3, e a linha de status deste plano passa a dizer que ele está fechado.

### Os pacotes candidatos

Cada pacote diz o que mudaria, a evidência de antes da correção, o equivalente no produto e como o risco é contido.

### Pacote 1: as ferramentas de prova mais rápidas

Com a parte 1, as suítes rodam só quando alguém altera a área delas; este pacote encurta essa espera e deixa o
facade mais barato para toda sessão.

- `tests/test-caw-work.sh` tira o facade herdado da sessão do seu `PATH`, como `tests/test-caw-guard.sh` já faz; os
  cenários que testam o facade continuam pondo o do próprio repositório de teste (E-4).
- Os cenários do fluxo passam para o repositório temporário único da parte 1: a cadeia roda uma vez, com pontos de
  retorno, em vez de 51 chamadas em 15 cenários. Os demais cenários rodam lado a lado (`--jobs`, padrão 8), no
  padrão que `workspace/scripts/tests/git-flow/test-git-flow.sh` já usa (E-5).
- O cenário mais longo (`test_publish_is_atomic_or_nothing`, 62 s) é dividido: ele é o piso do paralelo.
- O facade em si mais barato, para toda sessão e não só para a suíte: o modo `facade` de `tests/caw-guard.py` e de
  `workspace/scripts/guard_flow.py` deixa de carregar o `guard-bash.py` (3,7 mil linhas), e o fast path em bash
  perde os processos que não precisa criar (E-18).
- Isolamento: o que um cenário exporta e não desfaz (a variável de sessão do `flow_fixture`, `GATE_TERMS_OUT`) passa
  a ser desfeito; `--only <nome que não existe>` sai com 2 em vez de "ok: 1 tests".
- No produto: o mesmo corte do facade herdado em uma função comum das suítes (duas suítes do produto hoje falham
  quando rodadas de dentro de uma sessão, por causa dele), o repositório único nas suítes que montam git, e as
  suítes lado a lado em `workspace/scripts/check-workspace.sh`, que hoje roda as 25 em série (E-19). Antes de ligar
  o paralelo, uma verificação de que nenhuma suíte divide estado com outra: portas, Docker, `HOME`.
- Risco: o paralelo esconder dependência de ordem. Contido por E-3 (todos passam sozinhos) e pelo laboratório.
  Várias sessões ao mesmo tempo disputam processador: `--jobs 8`, não mais.

### Pacote 2: entradas estreitas e o registro por entradas

- O registro passa a guardar o resumo das entradas de cada prova, e não só o commit: entradas iguais, a prova não
  roda de novo, mesmo depois de um merge da `developer` na branch.
- Entradas estreitas: o trabalho em clones depende dos scripts que ele de fato lê (53 arquivos, vistos em um
  rastreio), não de todo `workspace/scripts/*.py`; os testes de cobertura do produto são prova da área dos scripts
  Python, não de um README.
- A review começa junto com a conferência das provas, sobre o mesmo commit.
- Risco: um mapa errado deixa de pedir uma prova. Contido pela falha em caminho desconhecido e pelo laboratório,
  que é a prova de quem muda o mapa: o protótipo da seleção pegou os mesmos 9 de 10 (E-8).

### Pacote 3: uma definição das provas, por momento e por grupo

- O mesmo `tests/proofs.json` diz o que roda em cada momento, como na tabela da parte 1: no stage, a prova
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
- Os instrumentos já construídos ficam: o registro de execução é a evidência da parte 1 e do pacote 2.

### Pacote 9: os testes do produto ficam no mantenedor

- Hoje uma instalação recebe os testes junto com os scripts: 76 dos 627 arquivos do manifest de uma instalação de
  teste são de teste, 64 deles as suítes de `scripts/tests/`. Nenhum roda lá.
- As suítes do produto e o gate do repositório do produto (`check-workspace.sh`, que as roda) passam para o lado do
  mantenedor, fora de `workspace/`, e deixam de ser instalados. Uma instalação que se atualiza perde esses arquivos
  pelo manifest, como qualquer arquivo que sai do core.
- O que fica no produto é o que roda em um workspace: `validate.sh` e os checks dos projetos.
- Risco: é uma mudança grande de caminhos, com outras sessões mexendo nos mesmos testes. Contido por rodar em um
  stage só, sem mudança de comportamento, provado pelas próprias suítes no lugar novo.

### Pacote 10: o fluxo dos projetos, no produto

- O `/merge` de um projeto continua com uma prova, a do projeto que o request alterou; o registro evita refazê-la
  por causa de uma linha escrita depois.
- `/promote qa`, `/promote main` e as descidas de um `/bugfix` deixam de rodar de novo os testes do projeto: os
  commits que eles levam foram provados nos seus merges. Ficam as validações do fluxo e a prova dos documentos.
- O que só o projeto sabe sobre a própria qualidade vai para `custom/my-tests/` (pacote 3).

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

As metas da parte 1 são conferidas pela parte 2. As dos pacotes candidatos valem só para o que a parte 2 mantiver.

| Parte | Medida | Hoje | Meta | Como se confere |
| --- | --- | --- | --- | --- |
| 1 | `/caw-merge` de um request que mexe em scripts: tempo de prova, com as provas das áreas já gravadas | 613 s ou mais | até 90 s (as validações levam 58 s, E-21) | `request-time.py` |
| 1 | `/caw-merge` de um request só de regras ou documentos | cerca de 10 min | até 35 s | `request-time.py` |
| 1 | Nova prova depois de uma linha escrita no merge | 562 s | só as validações | o registro |
| 1 | Suítes em uma promoção, em um fix e em cada descida | uma prova por operação; tudo e a instalação de teste na produção | nenhuma | `request-time.py` |
| 1 | Request de referência de ponta a ponta, máquina quieta | cerca de 24 min | até 6 min | `tests/proof-lab/reference.sh` |
| 1 | Uma chamada de hook em Python, da segunda em diante | 79 ms | até 40 ms | a medição de E-18, repetida |
| 1 | Defeitos plantados pegos pelas provas das áreas | 9 de 10 | 9 de 10 | laboratório |
| 3, se medido | Chamadas do fluxo para provar uma mudança do git flow | 51 por rodada, em 15 cenários | a cadeia uma vez, a medir | o ensaio |
| 3, se medido | A prova completa, quando alguém a chama: manutenção | 613 s | até 170 s | laboratório, arranjo `gate` |
| 3, se medido | A prova completa, quando alguém a chama: produto | 2162 s | até 700 s, estimativa: o piso é a suíte mais longa | `bash tests/check.sh --part product --all` |
| 3, se medido | Arquivos de teste em uma instalação | 76 de 627 | nenhum | o manifest de uma instalação de teste |
| 3, se medido | Primeiro turno de um subagente | 15 a 39 mil tokens | até 8 mil | `request-time.py` e os transcripts |
| 3, se medido | Problemas plantados que a review acha | 10 de 10 | 10 de 10 | os dois casos plantados |

## Medições da parte 2 (2026-12-21)

Medido pela parte 2 (`maintenance-speed-part-2`, step7) na branch da obra, que é a `developer` com a parte 1, o
`bugfix-flow` e a revalidação do git flow, com a máquina quieta (carga perto de 1,3), pelos mesmos instrumentos de
antes. Os dados brutos ficam no `.work/` ignorado pelo git. O uso real lido nos registros de execução e nos transcripts
desde 2026-12-08 tem dois regimes: até 2026-12-13 a fase 1 do `/caw-merge` ainda rodava, dentro do merge, a prova de
área que faltava no registro; desde então uma branch de trabalho roda só as validações.

### As metas da parte 1

| Medida | Antes | Meta | Depois | Cumprida? | Como se mediu |
| --- | --- | --- | --- | --- | --- |
| `/caw-merge` que mexe em scripts, com as provas gravadas | 613 s ou mais | até 90 s | uso real, 16 merges: mediana 124 s, máximo 167 s; laboratório, só as validações: script da raiz 4 a 9 s, script Python do produto 71 a 94 s | não para script do produto, por 34 s na mediana real: o lint em containers (`validate`) é 102 a 165 s de cada fase 1; sim para script da raiz | o registro de execução, a duração da fase 1 de cada merge (o `request-time.py` da meta não recorta um merge dentro de uma sessão; a grandeza é a mesma de E-1, o tempo de prova do merge); `defects.py run --name validations-2 --defect-alone --jobs 1` |
| `/caw-merge` só de regras ou documentos | cerca de 10 min | até 35 s | uso real, 7 merges: mediana 2,9 s, máximo 116 s (o único acima tinha arquivos do produto na diferença); laboratório: 2 a 4 s | sim, 6 de 7 | os mesmos |
| Nova prova depois de uma linha escrita no merge | 562 s | só as validações | re-merges só de regras: 2 a 3 s; uma linha de documento (defeito 07): 4,2 s | sim | o registro; o laboratório |
| Suítes em uma promoção, em um fix e em cada descida | uma prova por operação; tudo e a instalação de teste na produção | nenhuma | nenhuma suíte e nenhuma instalação de teste na cadeia inteira (duas candidatas, três produções, os fixes de `qa` e de `main` e as suas descidas) | sim | `bash tests/flow-lab.sh rehearse`, "heavy: none named" |
| Request de referência de ponta a ponta, máquina quieta | cerca de 24 min (38 min ocupada), US$ 3,78 | até 6 min | 9 min 07 s: o request 3 min 28 s, o merge 5 min 39 s (qa 1 min 50 s, reviewer 1 min 27 s, testes 1 min 43 s, validações 26 s); US$ 4,69, 35 turnos | não, por 3 min 07 s; 2,6 vezes mais rápido; o que sobra é o modelo e os dois subagentes do merge | `tests/proof-lab/reference.sh` |
| Uma chamada de hook em Python, da segunda em diante | 79 ms | até 40 ms | `guard-bash.sh` do produto 43,8 ms (a primeira, que grava, 145 ms; sem `.work/`, sem cache, 79,5 ms); guard Bash da raiz 46,8 ms; check do facade 51,0 ms; fast path do facade 12,8 ms (17 ms em E-18); git real 1,2 ms | não, por 4 a 11 ms (a parte 1 mediu 63, 69 e 40,9 ms) | a medição de E-18 repetida: mediana de 30 chamadas depois de 3 de aquecimento |
| Defeitos plantados pegos pelas provas das áreas | 9 de 10 | 9 de 10 | 9 de 10; só o controle 08 escapa; o mais lento, 03 (lógica de `caw-work.sh`), 1452 s: a prova da área roda os cenários de `caw-work` | sim | `defects.py run --name merge-2 --defect-alone --expect-caught --jobs 1` |

### As metas dos pacotes candidatos, medidas agora

| Medida | Antes | Meta | Depois | Como se mediu |
| --- | --- | --- | --- | --- |
| Chamadas do fluxo para provar uma mudança do git flow | 51 por rodada, em 15 cenários | a cadeia uma vez | a cadeia uma vez em um repositório só, 7 passos, 712 s (locks 27, candidate 43, second 76, production 184, fix-qa 59, fix-main 81, projects 241); a partir de um passo, no uso real: mediana 124 s, máximo 371 s (40 rodadas) | o ensaio; o registro de execução |
| A prova completa da manutenção, quando alguém a chama | 613 s | até 170 s | `tests/test-caw-work.sh` inteiro: mediana 373 s, máximo 1024 s (76 rodadas); por cenário (`--only`): mediana 24 s, máximo 88 s (332 rodadas) | o registro de execução |
| A prova completa do produto, quando alguém a chama | 2162 s | até 700 s | `tests/check.sh --part product`: mediana 296 s, máximo 2689 s (115 rodadas); `aiwp-gate` inteiro: mediana 563 s (629 s antes) | o registro de execução |
| Arquivos de teste em uma instalação | 76 de 627 | nenhum | não medido: a instalação de teste roda no terminal do dono | |
| Primeiro turno de um subagente | 15 a 39 mil tokens | até 8 mil | mediana por tipo (569 subagentes): Explore 15,0 mil, developer 27,9 mil, architect 28,9 mil, script-engineer 30,2 mil, verifier 30,3 mil, reviewer 30,5 mil, qa 46,4 mil, general-purpose 49,0 mil; cresceu entre 2026-12-10 e 2026-12-14 (developer de 27,4 para 32,0 mil, qa de 44,3 para 48,2 mil) | os transcripts dos subagentes, o `usage` da primeira resposta |
| Problemas plantados que a review acha | 10 de 10 | 10 de 10 | não medido neste step | |

### O que mais o uso mostrou

- Repetições: 428 rodadas de suíte repetidas sem nenhuma edição desde a anterior, 4 h 32 min (345 no primeiro regime,
  83 no segundo).
- Os testes de um módulo por nome custam pouco: testes unitários do produto mediana 1,2 s (340 rodadas), suítes do
  produto mediana 9,6 s (652), `test-caw-guard.sh` 13,9 s (55), lint de um arquivo 1,1 s (517).
- Em uso, o ensaio do fluxo achou dois defeitos que nenhuma suíte por cenário viu: o passo da produção depois de um fix
  de `qa` (o `bugfix-flow` BR-5 trocou a rc do ciclo por um patch, e `/promote main` deixava candidatas do ciclo no
  changelog da `main`, na forma de grupos e na de categorias), corrigido neste step por decisão do dono; e o próprio
  ensaio, que lia o clone de trabalho de um dia fixo.

### As premissas da medição

| Premissa | Situação |
| --- | --- |
| P-1, o registro em `.work/logs/` protegido das escritas da sessão | aberta: o guard da raiz deixa passar uma escrita nele, pelo Bash e pelo Write (ele recusa a mesma escrita em `.work/cache/`); os números do registro valem como registro do executor, não como prova contra adulteração |
| P-2, as medições de AC-2, AC-9 e AC-14 da parte 1 | tomadas aqui (as três primeiras linhas, a de hook e a do request de referência) |
| P-3, um repositório temporário só, nas outras áreas | os números acima (a cadeia do fluxo em 712 s; os cenários de `caw-work`, 1452 s para um defeito da área) entram no veredito do step8 |
| P-4, o brief com a estratégia de prova | resolvida: o template de brief de `workspace/rules/models.md` tem a linha `TEST:` com `execute-before-commit.sh` |
| P-5, a prova por projeto do produto (D-12) | aberta: não construída |
| P-6, o git de `tests/proofs.py` | sem efeito nesta máquina (git 2.43) |
| P-7, as linhas `Product` contadas como minor | resolvida: o registro de uma publicação do produto nunca sobe a versão da manutenção, e o tamanho vem do grupo |

## Vereditos da parte 2 (2026-12-21)

Dados pela parte 2 (`maintenance-speed-part-2`, step8), só com os números de "O que foi medido", "Metas" e "Medições
da parte 2 (2026-12-21)" e com os dados brutos do `.work/` ignorado pelo git (citados pelo nome do arquivo:
`request-time-after.txt` e `request-time-eras.txt`, o relatório de `request-time.py` desde 2026-12-08;
`m8-subagents.txt`, os subagentes; `m9-eras.txt`, os merges; `defects.log`, o laboratório). Os fatos de código foram
conferidos no clone da obra e vêm com `caminho:linha`. Um pacote fica só pelo custo que uma medição ainda mostra
(tempo, tokens, uma falha): "sem número" quer dizer que nada foi medido depois da parte 1, e então o pacote, ou a parte
dele, não fica. "Mudado" é um pacote que fica só em parte.

### Os pacotes candidatos

| Pacote | Veredito | O número | O que fica |
| --- | --- | --- | --- |
| 1, as ferramentas de prova mais rápidas | mudado | `tests/test-caw-work.sh` inteiro: mediana 373 s, máximo 1024 s, 76 rodadas, contra a meta de 170 s; o defeito 03 (lógica de `caw-work.sh`) levou 1452 s para ser pego; o check do facade, 51,0 ms contra a meta de 40 ms ("Medições da parte 2"); a cadeia do fluxo uma vez, 712 s, meta cumprida; a prova completa do produto, mediana 296 s contra a meta de 700 s, e só 2 rodadas de 7 s dentro de um merge no regime B (`request-time-eras.txt`) | Fica: tirar o facade herdado da sessão do `PATH` de `tests/test-caw-work.sh` (ele o herda: `tests/test-caw-work.sh:26` e `:72`); os cenários lado a lado com `--jobs` (hoje um depois do outro, `tests/test-caw-work.sh:5398`) e a divisão do cenário mais longo (`--only` com máximo de 88 s, o piso do paralelo); o modo `facade` de `tests/caw-guard.py` sem carregar o `guard-bash.py`, que ele carrega ao ser importado, em qualquer modo (`tests/caw-guard.py:107-108`, `tests/lib/caw_common.py:44-51`). Sai: a conversão dos cenários do fluxo (o ensaio já roda a cadeia uma vez); `--only` com um nome que não existe (já sai com 2, `tests/test-caw-work.sh:5395`); o fast path do facade (12,8 ms, abaixo dos 17 ms de E-18); o isolamento do que um cenário exporta e as duas suítes do produto que falhariam na sessão (sem número: nenhuma falha medida); o paralelo de `check-workspace.sh` (a mediana já está abaixo da meta, e nenhum merge roda a prova completa do produto) |
| 2, entradas estreitas e o registro por entradas | mudado | 83 rodadas de suíte repetidas sem nenhuma edição desde a anterior no regime B, 5386 s (428 e 4 h 32 min no período todo, `request-time-eras.txt`); no `/caw-merge` de scripts, os testes que `execute-before-commit.sh` nomeia com a base, mediana de 3 rodadas e 6,1 s, máximo de 52 rodadas e 1064 s em um merge (`m9-eras.txt`); a fase 1 de um merge de scripts, mediana 124 s antes da review, contra a meta de 90 s ("Medições da parte 2") | Fica: o registro pelo resumo das entradas de cada prova, para que uma prova de entradas iguais não rode de novo, no stage e no merge; a review começando junto com as validações do merge, sobre o mesmo commit. Sai: as entradas estreitas da área do trabalho em clones (sem número: nenhuma prova pedida a mais pelo mapa foi medida) |
| 3, uma definição das provas, por momento e por grupo | não mais necessário | provas completas fora do merge: 6 rodadas e 2 s no regime B, contra 132 rodadas e 21771 s no regime A (`request-time-eras.txt`) | Nada na manutenção: `tests/proofs.json`, com o `about` de cada área impresso por `bash tests/check.sh --list`, e `execute-before-commit.sh` já dizem o que roda em cada momento; as contradições inventariadas saíram (`.claude/skills/caw-commit/SKILL.md:36`, nenhuma suíte antes de um commit; `.claude/agents/qa.md:30-32`, a prova completa só quando o brief pede). A parte do produto (`custom/my-tests/`, `order.json`) é sem número e espera a mesma medição do pacote 10 |
| 4, subagentes com contexto mínimo e que não ficam presos | ainda necessário | primeiro turno, medianas: developer 27,9 mil tokens, script-engineer 30,2 mil, reviewer 30,5 mil, qa 46,4 mil, general-purpose 49,0 mil, contra a meta de 8 mil, e crescendo (developer de 27,4 para 32,0 mil, qa de 44,3 para 48,2 mil) ("Medições da parte 2"); os subagentes passaram 35 h 23 min, 38% do seu tempo ativo, esperando uma permissão (`request-time-after.txt`) | Fica: `tools:` em todo agente (o `qa` só declara `disallowedTools`, `workspace/rules/agents/qa.md:4`), o campo que tira o `CLAUDE.md` (nenhum agente o declara, em `.claude/agents/` nem em `workspace/rules/agents/`) e o pacote de regras curto do tipo de tarefa; nenhum subagente digitando `git push` ou `gh`, e o prazo pelo arquivo de progresso. Sai: a estratégia de prova no brief (resolvida, P-4: a linha `TEST:`); quem faz o trabalho por tamanho (sem número) |
| 5, esforço medium por padrão, high pela escada | ainda necessário | a regra ainda manda high para hooks, instalador e segurança (`.claude/rules/models.md`, CAW rules) e põe `developer` e `qa` em high (`workspace/rules/models.md:21-22`); no uso, o script-engineer em high: 48 execuções, 23 h 57 min ativas, média de 29 min 56 s, contra 9 em medium, média de 9 min 14 s (`request-time-after.txt`; tarefas diferentes, não é uma comparação); a comparação controlada continua sendo E-11 a E-13 | Fica todo, com a D-3 |
| 6, a revisão, mantida e mais barata | mudado | request de referência: o merge 5 min 39 s, com o qa (1 min 50 s) e o reviewer (1 min 27 s) um depois do outro, e a meta de 6 min perdida por 3 min 07 s ("Medições da parte 2"); reviewer em high, 15 execuções, média de 2 min 44 s; em medium, 64, média de 1 min 22 s (`request-time-after.txt`) | Fica: o `qa` do merge em paralelo com o reviewer; a review de retorno com um reviewer (hoje dois, high e medium, `workspace/rules/models.md:24`). Sai: o reviewer do merge em medium (já é a regra, `workspace/rules/models.md:23`); o brief sem o resultado do `qa` (sem número novo); os dois casos plantados como ferramenta (sem número: "Problemas plantados que a review acha" não foi medido) |
| 7, regras duras, primeiro o código | ainda necessário | as quatro lacunas de E-15 continuam no código, nenhuma fechada: na raiz a `developer` é livre para o guard (`tests/caw-guard.py:132-142` e `:306`; `tests/test-caw-guard.sh:330`, um push da `developer` passa calado), então o push forçado e a remoção da `developer` a partir da raiz só encontram a pergunta de `Bash(git push *)` (`.claude/settings.json:131`); nem `gh repo delete` nem `gh api` com DELETE aparecem em `tests/caw-guard.py` ou em `workspace/scripts/guard-bash.py`; os hooks de um clone varrem termos, não segredos (`tests/caw-work.sh:650`) | Fica: as recusas na raiz, a pergunta do `gh`, a varredura de segredos nos hooks do clone e, depois delas, o texto das regras duras encolhido. Sai: a pergunta "seguir assim mesmo" para regra que não é dura (sem número). O push forçado de um clone já é recusado pelo pre-push (`tests/caw-work.sh:2879`) |
| 8, medir sempre | não mais necessário | o registro de execução cronometrou a fase 1 de 93 dos 97 merges desde a parte 1 sem nenhuma linha no fim do `/caw-merge` (`m9-eras.txt`); o laboratório de defeitos já é a prova de quem altera `tests/check.sh` e `tests/proofs.json` (`tests/proofs.json:311`); `OTEL_LOG_TOOL_DETAILS`, sem número | Nada |
| 9, os testes do produto ficam no mantenedor | não mais necessário | sem número: "Arquivos de teste em uma instalação" não foi medido (a instalação de teste roda no terminal do dono), e um arquivo que nenhuma instalação roda não mostrou custo de tempo, tokens ou falha | Nada; a D-13 não é perguntada. Volta só com um custo medido em uma instalação |
| 10, o fluxo dos projetos, no produto | não mais necessário | sem número: nenhum `/promote` ou `/bugfix` de um workspace instalado foi medido depois da parte 1; o passo `projects` do ensaio (241 s) roda com substitutos, não é uso; P-5 aberta | Nada; a D-12 não é perguntada. Volta com a medição, só de leitura, de uma promoção em um workspace instalado |

### O que a parte 1 deixou

| Item | Veredito | O número | O que fica |
| --- | --- | --- | --- |
| Regressão achada no uso | não mais necessário | dois defeitos do fluxo achados pelo ensaio, os dois corrigidos nesta obra: o fechamento do ciclo depois da junção de uma primeira produção (`flow-cycle.sh`, step5) e as candidatas que `/promote main` deixava no changelog depois de um fix de `qa` (`flow-version.py`, step7); nenhum merge recusado sem motivo nem publicação que não completa: a cadeia inteira rodou no ensaio e 97 merges entraram na `developer` desde a parte 1 (`m9-eras.txt`) | Nada (BR-8: nenhum defeito que impeça o uso) |
| Prova pedida sem necessidade | ainda necessário | as 83 repetições sem edição do regime B (5386 s) e as até 52 rodadas (1064 s) dos testes com a base em um merge (pacote 2) | Vai no pacote 2, o registro por entradas |
| Área que falta no mapa | não mais necessário | os arquivos dos 10 defeitos plantados estão todos no mapa (por exemplo `tests/proofs.json:95` e `:132`), e as provas das áreas pegam 9 de 10 ("Medições da parte 2"); nenhuma medida mostrou um merge recusado por caminho fora do mapa | Nada |
| Decisão do guard que mudou | ainda necessário | `qa-copy.py copy` falha em uma sessão: grava `core.hooksPath` na cópia (`workspace/scripts/qa-copy.py:397-402`), o que o guard do fluxo recusa em uma sessão (`workspace/scripts/guard_flow.py:30-33`); o passo de mutação do `qa` não roda como está escrito (step7) | Vai na parte 3: o passo de mutação do `qa` volta a rodar em uma sessão (não impede um merge nem uma publicação, então não é BR-8) |
| P-1, o registro em `.work/logs/` protegido | ainda necessário | uma escrita no registro passou pelo Bash e pelo Write (step7); o guard da raiz recusa só `.git`, `.work/cache/` e `.history/merge-orders/` (`tests/caw-guard.py:246-260`), e as regras `deny` não citam `.work/logs/` (`.claude/settings.json:111-129`) | Vai na parte 3, com o pacote 7: o risco "o registro como evidência" da parte 1 prometia essa recusa |
| P-3, um repositório temporário só nas outras áreas | não mais necessário | a montagem de um cenário de promoção é 0,4 s de 12,5 s (E-20): o tempo dos 1452 s do defeito 03 está nos comandos, não na montagem | O ganho nessa área vem do pacote 1 (sem o facade, lado a lado) |
| P-5, a prova por projeto do produto | não mais necessário | sem número (pacote 10) | Nada, até a medição do pacote 10 |
| Metas da parte 1 não cumpridas | mudado | merge de scripts 124 s contra 90 s, dos quais o lint em containers é 102 a 165 s de cada fase 1; hook em Python 43,8 ms (`guard-bash.sh`) e 46,8 ms (guard Bash da raiz) contra 40 ms; request de referência 9 min 07 s contra 6 min ("Medições da parte 2") | A review junto com as validações (pacote 2), o qa em paralelo (pacote 6) e o contexto dos subagentes (pacote 4) atacam o merge e a referência; o lint em containers e os dois guards Bash não têm pacote |

### Decisões para o dono

Só as dos pacotes mantidos: dos mantidos, o 5, o 6 e o 7 têm decisão; o 1, o 2 e o 4, não. A D-12 (pacote 10) e
a D-13 (pacote 9) não são perguntadas: os dois pacotes saíram sem número.

- **D-3** (pacote 5). Esforço medium por padrão também para hooks, instalador e segurança, high pela escada, o `qa`
  do merge em high até ser medido? Evidência nova: a regra ainda é high; no uso, o script-engineer em high somou
  48 execuções e 23 h 57 min ativas, média de 29 min 56 s, contra 9 min 14 s das 9 em medium, em tarefas diferentes;
  a comparação controlada continua sendo E-11 a E-13, e os casos plantados da review não foram medidos de novo.
  Recomendado agora: sim, com o `qa` do merge em high até a medição nos casos plantados.
- **D-4** (pacote 6). O reviewer fica em medium? O do merge já está (`workspace/rules/models.md:23`); o que sobra é a
  review de retorno, hoje dois reviewers, um high e um medium (`:24`). Evidência nova: reviewer em high, média de
  2 min 44 s em 15 execuções; em medium, 1 min 22 s em 64; E-11 achou 10 de 10 nos dois esforços. Recomendado agora:
  sim, um reviewer medium sobre a diferença da correção; `/caw-promote main` e `/caw-bugfix` seguem em high.
- **D-5** (pacote 7). O `gh` (remoção de repositório e de referência) entra só no guard da manutenção, ou também no
  produto? Evidência nova: nenhum dos dois guards vê o `gh` hoje, e as permissões da raiz só perguntam
  `gh release` e `gh pr merge` (`.claude/settings.json:134-135`). Recomendado agora: só na manutenção, como antes.

Respondidas pelo dono em 2026-12-21, todas pela recomendação:

- **D-3**: medium por padrão, também para hooks, instalador e segurança; high pela escada ou a pedido do dono; o `qa`
  do merge em high até ser medido nos casos plantados.
- **D-4**: a review de retorno é um reviewer medium sobre a diferença da correção; `/caw-promote main` e `/caw-bugfix`
  seguem em high.
- **D-5**: a confirmação do `gh` vai só para o guard da manutenção.
- **As metas sem pacote** (a pergunta do step8): a parte 3 também leva o lint em containers do merge de scripts
  (102 a 165 s de cada fase 1); o custo da chamada de hook (4 a 11 ms acima da meta) fica de fora.

Parte 3: necessária. Ficam, inteiros ou em parte, os pacotes 1, 2, 4, 5, 6 e 7, com a P-1, o `qa-copy.py` em uma
sessão e o lint em containers do merge de scripts.

## Execução

| Ordem | Request | O que constrói | Onde | Esforço |
| --- | --- | --- | --- | --- |
| 1 | `maintenance-speed-part-1` | A parte 1 | a própria branch `perf/request-speed`, sem merge antes, decisão do dono; a investigação, o plano, os dois requests e a parte 1 sobem juntos em um `/caw-merge` | high no merge, no fluxo e nos hooks; medium no resto |
| 2 | `maintenance-speed-part-2` | As medições na stack corrigida, a avaliação dos pacotes candidatos e, se necessário, o request da parte 3; não muda regra, skill, agente nem script | clone novo, depois que a parte 1 estiver na `developer` | medium |
| 3 | `maintenance-speed-part-3`, só se a parte 2 o escrever | Os pacotes que a medição mantiver | request novo | no request |

- A parte 1 muda o próprio gate. Pela regra que ela constrói, os stages dela chamam as provas das áreas que alteram:
  o laboratório de defeitos para `tests/check.sh`, o ensaio do fluxo para a promoção e o fix, a suíte do guard e a
  instalação de teste para os hooks. O merge dela já roda pela regra nova.
- `test-the-difference` e `fast-suites` continuam absorvidos. `merge-queue` e `final-review` também mudam
  `/caw-merge`: rodam depois da parte 1, um de cada vez, na ordem de `maintainers/requests/README.md`.
- `custom/my-tests/`, se a parte 2 o mantiver, espera `index-json` na `developer` (`work-folder` já está lá).

## Decisões

Decididas pelo dono (2026-12-07):

- A regra da seção "A regra", como correção, antes de qualquer melhoria: merge, promoção e fix não repetem testes
  ("é insano fazer testes em todo merge, promote, bug fix para garantir que um fluxo que já foi testado funciona");
  quem bloqueia são os guards. Era a D-2: a produção também fica sem suítes e sem a instalação de teste.
- O plano em duas partes; a correção e o bytecode cache rodam antes de qualquer outra coisa e sobem para a
  `developer`. Um plano e dois requests.
- As instruções entram em `git.md`, em `/new-request` e em `/request`, no produto e nas camadas da manutenção.
- Um repositório git temporário único para o request que valida git, com os comandos do git para ir e voltar.
- Testes que montam repositórios ficam só no mantenedor; o produto recebe o script que executa a sua função.
- O bytecode cache fica em `.work/cache/python/` de cada workspace.

- A parte 2 refaz as medições em cima da stack corrigida e avalia se ainda falta alguma correção; se faltar, ela
  mesma escreve o request da parte 3.

Assumida no request da parte 1, para o dono confirmar ou derrubar:

- **D-14.** O merge da parte 1 roda pela regra que ela constrói, e não pela prova completa de hoje uma última vez:
  os stages dela já chamam as provas de cada área que alteram.

Para a parte 3, perguntadas ao dono pela parte 2 com as medições novas, e só para o pacote que ela mantiver:

- **D-3.** Esforço medium por padrão também para hooks, instalador e segurança, com high pela escada e com o `qa`
  do merge em high até ser medido? Recomendado hoje: sim. Até lá vale a regra de hoje, high.
- **D-4.** O reviewer fica em medium, e não em high como na hipótese inicial? Recomendado hoje: sim.
- **D-5.** O `gh` (remoção de repositório e de referência) entra só no guard da manutenção, ou vai também ao
  produto, que hoje o deixa ao modo de permissão de propósito? Recomendado hoje: só na manutenção.
- **D-12.** No produto, `/promote qa`, `/promote main` e as descidas de um `/bugfix` deixam de rodar de novo os
  testes do projeto, com o `/merge` de um projeto mantendo uma prova, a do projeto que o request alterou (pacote
  10)? Afeta os projetos de quem usa o workspace. Recomendado hoje: sim.
- **D-13.** As suítes do produto e o gate do repositório do produto saem de `workspace/` para o lado do mantenedor
  e deixam de ser instalados (pacote 9)? É a leitura que este plano faz de "o produto recebe um script que executa
  sua função, não que vive testando a si mesmo". Recomendado hoje: sim.

Assumidas para os pacotes candidatos, que o dono pode derrubar:

- **D-6.** O formato das provas é um só, `proofs.json` aqui e `order.json` em `custom/my-tests/` do produto.
- **D-7.** A sessão faz ela mesma o ajuste de um stage; subagentes para stages maiores ou em paralelo.
- **D-8.** `--dry-run` não vira prova obrigatória; fica onde já existe.
- **D-9.** O registro de execução fica como foi construído: uma pasta por branch de trabalho em `.work/logs/`, apagada
  com a branch; as provas de um clone de promoção ficam fora dele por ora.
- **D-10.** A pergunta "seguir assim mesmo ou seguir a regra" vale só para regra que não é dura, uma vez por request.
- **D-11.** O check do facade continua em Python. Um binário em Go foi medido como o mais rápido (5 ms para o
  equivalente ao check, contra 117 ms hoje), mas as regras do fluxo são lidas por três chamadores (o hook de Bash, o
  facade e os hooks de um clone): ou passam a existir em duas linguagens, ou tudo é reescrito, com os testes. O
  binário também precisa ser construído por sistema e ficar onde a sessão não escreve. Antes disso vêm o bytecode
  cache da parte 1 (medido: 41 ms a menos por chamada) e os cortes do pacote 1. Volta a ser avaliado se o facade
  ainda aparecer na medição do pacote 8.

## Fora do plano

- Apagar os cenários que existem: eles ficam como ferramenta da área até o ensaio do fluxo os substituir.
- Times de agentes: carregam o `CLAUDE.md` inteiro e custam mais tokens.
- Uma prova completa agendada: fica a pedido do dono.
