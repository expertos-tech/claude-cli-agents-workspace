# Fixes de uso do produto e a experiência do usuário igual à da manutenção

## Contexto

- Origem: a mesma do plano `product-urgent-fixes`, o uso real de um workspace instalado entre 2026-12-07 e 2026-12-08.
  Este é o segundo dos três planos. Ele vem logo depois dos fixes urgentes, e a experiência do usuário vem logo depois
  dos fixes deste plano.
- O dono notou que a experiência aqui na manutenção é muito mais fluida do que no produto:
  - no produto ele precisou fazer muita coisa à mão;
  - os quadros do fim de cada etapa (merge, request etc.) não apareceram;
  - ele sempre precisava perguntar o próximo passo para saber o que fazer.
- Achado da análise: o produto só tem a tag `v0.1.0`, de 2026-11-17. Várias correções relatadas já estão em `developer`
  e nunca foram publicadas:
  - `session-rename-now`, em `dev`, aplica o nome da sessão na hora, com um subagente haiku de gatilho, nas skills
    `request`, `merge`, `promote`, `bugfix` e `rename-workspace`;
  - `warnings-board` e o quadro de fechamento já estão nas regras do produto (`workspace/rules/git.md` "Waves") e nas
    skills `request`, `merge`, `promote`, `bugfix`, `new-request` e `draft-prompt`.

  O dono confirmou que o workspace foi instalado a partir de `developer` (`install.sh --developer`). Mesmo assim, ele se
  apresenta como `0.1.0`: o `VERSION` só muda numa promoção, e `developer` está 797 commits à frente da `v0.1.0`
  (`git describe`: `v0.1.0-797-g9cca36d`). Ninguém consegue dizer, pela versão, o que está instalado (item 4).

## Instruções

### 1. Nome da sessão

- O nome não muda na hora no produto. Aqui na manutenção um subagente dispara o hook. Conferir se o produto instalado
  já tem o `session-rename-now`; se não tiver, a publicação resolve, e só sobra o que faltar depois dela.
- A numeração pega o último número registrado, e não o próximo livre:
  - Hoje o `numbered_name` (`workspace/scripts/session-rename.py`) dá "um a mais que o maior" entre as sessões rodando
    e os nomes anteriores desta sessão. Com sempre uma sessão aberta, o número nunca volta: com só duas sessões na
    máquina, os nomes eram `ai-workspace-22` e `ai-workspace-23`.
  - Proposta do relato: usar o menor número livre, mantendo a garantia de nunca repetir o nome de uma sessão viva e a
    regra do `/clear`.
  - Segundo defeito: o registro do Claude Code mostrava uma sessão como `ai-workspace-4b`, com o título aplicado
    `ai-workspace-23`. O `running_names` lê o nome do registro, e um nome fora do padrão `NN` fica fora da conta, então
    o número dele pode se repetir. A numeração deve usar o nome que o store aplicou.

### 2. `AskUserQuestion`: modelos por tipo de pergunta e multi-choice

- Hoje o hook `workspace/scripts/ask-question-format.py` exige um único formato em toda pergunta: o de decisão, com
  "Problema identificado", "Exemplo", "Alternativas", "Recomendação" e "Decisão". Toda pergunta parece um erro, mesmo
  uma confirmação simples ou uma escolha numa lista.
- O que se quer:
  - modelos para os tipos distintos, cada um com o seu título, por exemplo:
    - decisão sobre um problema (o atual);
    - confirmação;
    - escolha de uma opção numa lista;
    - seleção de vários itens;
    - pedido de informação;
  - multi-choice aceito: hoje só as seleções com header `Tools` ou `Round` ficam isentas, e qualquer outro
    `multiSelect` é cobrado no formato de decisão, que tem uma recomendação só;
  - a recusa das rodadas de checkbox do `/import-workspace` (item 3.19 do relato: "missing titles") entra aqui: conferir
    se a skill garante o `multiSelect` e o header, ou se a checagem falha.
- A manutenção roda o mesmo hook (`tests/caw-ask-question-format.py`), então ganha os modelos junto.

### 3. Falsos positivos e erros do `guard-bash`

Comandos só de leitura são recusados ou viram pergunta de permissão. Cada caso abaixo vira um teste do `guard-bash`:

- `cd` para um caminho com colchetes: o `[` é lido como glob;
- ler `scripts/session-title.py` com `grep` é tratado como rodar o script;
- `git config --global --get ...` é visto como escrita no core;
- `git -C <repo> remote get-url` na mesma linha de um `date`;
- `git -c core.fsmonitor=false log` (só `alias.*` e `core.hooksPath` escondem comando);
- um `cd` para fora do workspace ignorado: o guard achou que a escrita ia para `projects/`;
- um erro do próprio guard ("could not evaluate the command") vira pergunta para a pessoa no meio do trabalho.

### 4. Outros fixes de uso

- **Hook de estado dos projetos em texto colado:** o aviso "ask for authorization to run /normalize-projects" dispara
  quando um nome de projeto aparece num log colado, ou para um projeto com uma work de normalização aberta. Foram 6
  disparos numa sessão.
- **`timeout` do GNU no macOS:** os scripts chamam `timeout`, que o macOS não tem. O estágio 2 do gate de todos os
  repositórios parou até um `brew install coreutils`. A instalação confere e diz como corrigir, ou os scripts usam
  `gtimeout`.
- **Versão de uma instalação a partir de `developer`:**
  - O dono quer que, a partir de `developer`, o produto informe a versão `rc` que estiver lá, e não a última final.
  - Hoje:
    - `install.sh --developer` lê `workspace/VERSION` (`0.1.0`) e avisa que `developer` não é uma publicação;
    - o workspace instalado se apresenta como `0.1.0` e não grava de qual commit veio;
    - a `migrations/0.2.0.md`, já em `developer`, é aplicada num workspace que diz ser `0.1.0`. Esse é o item 2.8 do
      relato, e ele se explica pela instalação a partir de `developer`.
  - O que se quer: uma versão que diga o que está instalado, mostrada em todo lugar que mostra versão:
    - na instalação;
    - no `aiwp` (lista e `update`);
    - no início da sessão;
    - no `/bug-report` e no log detalhado (`product-urgent-fixes`).
  - Caminhos possíveis:
    - **Pela última tag mais os commits:** `git describe` na instalação, por exemplo `0.2.0-rc.1+12.9cca36d`: a
      última tag alcançável (`rc` ou final), quantos commits depois e o commit. Exato e sem estado novo.
    - **Pela próxima versão:** a versão que a próxima promoção a `qa` daria (`flow-version.py`, a partir do
      `Unreleased` do `workspace/CHANGELOG.md`), por exemplo `0.2.0-dev+9cca36d`. Diz para onde o código vai, mas
      depende do changelog.
    - **Gravada por `/caw-merge`:** cada merge em `developer` grava uma versão `-dev.N` num arquivo do produto. Isso
      acrescenta um commit ou um campo por merge.
  - Junto: o manifesto da instalação grava a ref e o commit de onde veio, e o `aiwp update` de uma instalação de
    `developer` diz claramente a que versão ela está presa.
  - Observação: o produto não é publicado desde 2026-11-17. Uma promoção a `qa` agora (`/caw-promote qa`) já dá a
    `developer` uma `rc` real, e o `git describe` passa a mostrá-la.

### 5. A experiência do usuário, logo depois dos fixes

- Objetivo: o produto com a mesma fluidez da manutenção, cada um no seu papel:
  - toda operação termina dizendo o que foi feito, o que ficou e o próximo passo, com o comando pronto;
  - a pessoa nunca precisa perguntar "o que eu faço agora?".
- O que a manutenção tem hoje e serve de referência:
  - o quadro de avisos, que para até a pessoa decidir cada aviso;
  - o quadro de fechamento de cada etapa (`Done`, `Verified`, `Left`, `Pending`, `Warnings`, `Request`, `➜ Next`);
  - o resumo do `/caw-merge`;
  - o `➜ Next` do `/caw-draft-prompt` e do `/caw-new-request`;
  - os requests em andamento sempre nomeados no quadro;
  - o índice de regras da sessão, que diz que regra ler antes de cada tarefa.
- Primeiro passo: separar o que falta de verdade no produto do que só não foi publicado.
  - Com o log detalhado (`product-urgent-fixes`) ou os transcripts do uso real, ver em cada operação se o quadro
    apareceu, se a regra foi lida e onde a pessoa teve que agir à mão.
  - Comparar skill a skill (`/request`, `/merge`, `/promote`, `/bugfix`, `/commit`, `/new-request`, `/draft-prompt`,
    `/import-workspace`, `/normalize-projects`, `/rules`, `/run-tools`) com a sua camada `caw-`.
- Hipótese a conferir: o produto tem os quadros nas regras, mas a sessão do produto não tem o índice de regras que a
  manutenção injeta no início (`tests/caw-session-index.py`). Sem ele, a regra que define o quadro pode nunca ser lida.
- O que a pessoa fez à mão no uso real entra como caso de teste, por exemplo:
  - comandos rodados no terminal;
  - 11 `/merge` digitados um a um;
  - limpeza de checkout.
- O modo assistido (`/pilot assisted`), já entregue, também entra na comparação.

### 6. Depois da experiência: melhorias do `custom/`

Prioridade menor dentro deste plano:

- **Exceção temporária a uma regra do core:** declarada em `custom/rules-config.json` com:
  - a regra suspensa;
  - a regra substituta;
  - a referência da correção pedida;
  - a data.

  A sessão lembra dela em todo início, e o `aiwp update` avisa quando a correção chegou.
- **Arquivos ignorados em todos os repositórios:**
  - um ignore global da estação, na instalação, com o ok da pessoa;
  - um bloco comum e um bloco da stack no `.gitignore` de cada repositório;
  - uma fonte só para as listas.
- **`custom/` nasce sem remote:** a instalação pede o remote ou avisa, e o início de sessão lembra.
- **Fluxo simplificado do `custom/`:** uma branch `developer` só para `my-dockers/`, com gate próprio e `/promote custom`.
  Os registros (requests, planos) continuam direto na `main`. Isso liga com o request `my-docker`, em `doing`.
- **`/rules add`:**
  - o assunto e as instruções ficam separados por `:`, para o nome do arquivo não virar a frase inteira;
  - a regra própria é separada da regra do core no "adjust it instead";
  - decidir se o `add` espera o ok antes do commit.

## Orientações finais

1. Avalie esta proposta antes de agir.
2. Pergunte em caso de dúvida.
3. Pesquise as boas práticas na web só com termos genéricos: nunca um nome de empresa, cliente ou projeto, um caminho ou
   uma URL interna numa busca.
4. Não fique preso a este texto: evolua a ideia e proponha melhorias.
5. Lacunas encontradas:
   - Item 1: o workspace foi instalado de `developer`, mas de qual commit? O rename imediato (`session-rename-now`) já
     estava nele, ou falhou por um defeito?
   - Item 1: de onde vem o nome `ai-workspace-4b` no registro do Claude Code?
   - Item 2: que tipos de pergunta e que títulos cada modelo tem? O dono quer aprovar a lista.
   - Item 2: os modelos mexem no `ask-question-format` (em `dev`): o request novo parte dele?
   - Item 4: qual forma de versão para `developer`: a última tag mais os commits, a próxima versão, ou uma gravada a
     cada merge?
   - Item 4: uma migração (`migrations/<versão>.md`) roda num workspace de `developer` antes da versão dela ser
     publicada? Hoje roda.
   - Item 4: este item vai para o primeiro request, já que o `/bug-report` e o log precisam saber a versão?
   - Item 5: a sessão do produto precisa de um índice de regras no início, como a manutenção tem?
   - Item 5: o quadro de fechamento vira um script que monta o quadro a partir do estado (índice, works, avisos), em vez
     de texto escrito pelo modelo?
   - Item 6: `my-rules/` e `rules-config.json` passam pela `developer` do `custom/` ou continuam direto na `main`?
   - Item 6: o `/rules add` espera o ok antes do commit?
   - Dependências: o request `prompt-log-results` (em `to-do`) cuida de títulos de sessão legíveis, e o `onboard` (em
     `to-do`) cuida da primeira configuração do `custom/`. Juntar ou ordenar?
