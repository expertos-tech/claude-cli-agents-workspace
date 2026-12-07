# `/new-request --status` determinístico: um script monta a visão, o modelo só a mostra

## Contexto

- Hoje `--status` de `/new-request` (e da camada `/caw-new-request`) é uma receita em prosa
  (`workspace/rules/skills/new-request/SKILL.md`, seção "Status"): para cada visão, o modelo roda várias consultas
  ao `workspace/scripts/index.py` (`next --all`, `list --status ...`, `eligible <name>` uma por request,
  `list --json` para as contagens, `progress <name>`, `show <name>` para as tags) e o `status` do wrapper
  (`aiwp-cmds.sh status`, `caw-work.sh status` aqui), cruza os resultados e redige as tabelas.
- Exemplo real de 2026-12-07: o `--status` sem opção precisou de duas chamadas Bash, sete `eligible` em laço e um
  trecho de Python ad hoc para contar `list --json` por `kind` e `status`. Depois o modelo ainda montou as tabelas,
  as marcações `next`, as fontes entre colchetes e a linha `➜ Run:`. Cada passo desses pode variar de uma execução
  para outra (ordem, rótulos, o que entra na contagem, uma fonte esquecida) e custa tokens e tempo.
- O `index.py` já tem toda a regra (elegibilidade, ordem, progresso, tags pelo git). Falta uma saída pronta para o
  `--status`.
- O dono quer que `--status` siga o formato da visão mostrada nesta conversa, com o mínimo de interação com o
  modelo. Sugestão do dono: um ou mais scripts que devolvam JSON, que consultem o JSON, ou o próprio script do índice
  fazendo a consulta.
- Junto com o texto veio a saída de `bash tests/test-install.sh`, rodado no clone `2026-12-06-request-speed`, com
  `result: FAIL` em `a second run decides the same and compiles nothing (no bytecode written again)`. Esse clone é de
  outro trabalho. A relação disso com este plano está nas lacunas.

## Instruções

### O que se quer

- `--status` e cada visão (`--doing`, `--open`, `--done`, `--archive <days>`) produzidos por script, de forma
  determinística: a mesma entrada dá sempre a mesma saída, byte a byte.
- O mínimo de modelo: uma chamada do script por visão, e a saída mostrada como veio, sem o modelo recompor tabela,
  ordem, contagem ou fonte.
- Duas saídas: JSON, para outras skills e testes, e texto pronto para a tela.
- A preferência do dono é reaproveitar o `index.py`, que já manipula o JSON, em vez de duplicar regra num script
  novo.

### Conteúdo de cada visão (o mesmo de hoje, sem perder nada)

- `--status`: as requests de `to-do` por grupo, na ordem de `next`, com a primeira de cada grupo marcada `next`;
  depois as que `next` deixa de fora, cada uma com o motivo do `eligible`, os avisos de ordem sugerida incluídos;
  por último a linha `➜ Run: /request <name>` da primeira.
- `--doing`: `summary`, `branch`, o trabalho e seus clones, o step atual e o percentual (`progress`). Uma request em
  `doing` sem trabalho aberto aparece como `<name> in progress: no open work`, e nunca com comando para rodar.
- `--open`: `to-do` e `doing`, por grupo.
- `--done`: `dev`, `qa` e `main`, um bloco por status, com a tag de cada repositório de `repos` e as linhas
  `missing:`.
- `--archive <days>`: só o arquivo do período, com `reason` e `by` de um drop. Sem dias, ou com dias inválidos: recusa
  numa linha.
- Toda visão termina com uma linha que conta os outros status (requests e planos), sem o arquivo.
- Cada dado leva a fonte entre colchetes, como hoje.

## Orientação final

1. Avalie esta proposta antes de agir sobre ela.
2. Pergunte quando houver dúvida.
3. Pesquise na web as boas práticas com termos genéricos apenas: nunca um nome de empresa, cliente ou projeto, um
   caminho ou uma URL interna numa busca.
4. Não se prenda só a este texto: evolua a ideia e proponha melhorias.
5. As lacunas encontradas:
   - "Esse prompt" é a visão do `--status` mostrada nesta conversa (tabelas por grupo, os motivos de quem ficou de
     fora, a contagem final), ou é o estilo da saída do `test-install.sh` colada junto (uma linha por item, `PASS`,
     `FAIL`, `result:`)?
   - A falha `a second run decides the same and compiles nothing` do `test-install.sh` faz parte deste plano, ou só
     foi colada junto? Ela é do trabalho `2026-12-06-request-speed`, que o índice não mostra em `doing`.
   - Onde fica a lógica: um subcomando novo do `index.py` (por exemplo `status [--doing|--open|--done|--archive <n>]
     [--json]`), ou um script à parte que só lê `index.py ... --json`?
   - Os trabalhos e clones de `--doing` vêm do wrapper (`aiwp-cmds.sh status`, `caw-work.sh status`), não do
     `index.py`. Eles entram por um parâmetro do script (`--works <json>`), o wrapper junta as duas saídas, ou o
     `index.py` lê `.work/` direto?
   - Idioma da tela: as regras pedem tudo na língua do dono, mas uma saída determinística tem rótulos fixos em
     inglês. Os rótulos ficam em inglês e a saída é mostrada literalmente, como já se faz com saída de comando, ou o
     script recebe a língua?
   - O texto vai para a tela exatamente como o script imprime (o modelo só cola), ou o modelo pode traduzir os
     resumos, que estão em inglês nas requests e na língua do dono nos planos?
   - Formato do texto: tabela markdown (como a visão desta conversa) ou linhas alinhadas de largura fixa, que leem
     bem no terminal e no log?
   - Teste: um teste de cenário do script com `AIWP_INDEX_NOW` e um índice de exemplo, que compara a saída com um
     arquivo esperado?
   - Outras skills que montam a mesma informação à mão (o quadro de fechamento, o `➜ Next` de `/caw-merge`, que
     nunca oferece uma request em `doing`) passam a usar o mesmo script, ou isso fica fora do escopo?
   - Itens do mesmo assunto: o plano `index-everywhere` (o padrão `index.json` no projeto inteiro) e a request
     `new-request-split-parts` (mexe na mesma skill). Este plano depende deles, ou só precisa evitar conflito com o
     segundo?

## Problema

O `--status` de `/new-request` e de `/caw-new-request` é montado pelo modelo a partir de várias consultas ao
`index.py` e ao `status` do wrapper. Ordem, rótulos, contagens e fontes podem variar entre duas execuções, e cada
execução gasta chamadas e tokens. Em 2026-12-07 foram duas chamadas Bash, sete `eligible` em laço e um Python ad hoc
só para contar. O `status` do wrapper ainda mostrava um trabalho aberto sem request (`request-speed`) que nenhuma
visão exibe.

## Opções

- **A. Um subcomando `status` do `index.py`** (com `--json`): toda a regra já mora ali (elegibilidade, ordem,
  progresso, tags). Uma chamada por visão, e produto e manutenção usam o mesmo comando pelos seus wrappers. Custo: o
  `index.py` cresce, e os trabalhos abertos, que só o wrapper conhece, precisam chegar a ele.
- **B. Um script à parte que lê `index.py ... --json`**: o `index.py` não muda. Custo: um processo por consulta (o
  mesmo laço de hoje, só que dentro do script) e uma segunda cópia da forma de cada visão.
- **C. Só reescrever a receita da skill**: custo zero de código, mas o modelo continua montando a visão, e é
  exatamente isso que se quer tirar.

## Recomendação

A. Uma chamada, uma regra, a mesma saída nos dois lados. O `--json` é o contrato testado; o texto, de largura fixa,
é mostrado como veio.

## Desenho

- `status [--doing | --open | --done | --archive <days>] [--json]`: as cinco visões de hoje, com o mesmo conteúdo, a
  fonte de cada dado entre colchetes, a linha que conta os outros status (sem o arquivo) e, em `--status`, a linha
  `➜ Run:` da primeira request de `next`.
- Texto em linhas de largura fixa, rótulos em inglês e resumos como estão no índice. A mesma entrada dá a mesma saída,
  byte a byte, e o relógio entra só em `--archive` (por `AIWP_INDEX_NOW` nos testes).
- `--json`: um documento com `version`, o contrato que outras skills e os testes leem.
- Os trabalhos abertos chegam do wrapper (`aiwp-cmds.sh status`, `caw-work.sh status`). Uma request em `doing` sem
  trabalho aparece `in progress: no open work`, nunca com comando para rodar.
- Erros e recusas (dias ausentes ou inválidos, duas visões ao mesmo tempo, opção desconhecida) numa linha em stderr,
  com código de saída de uso.
- As skills chamam o comando uma vez e mostram a saída num bloco, com no máximo uma linha antes no idioma do dono.

## Decisões

- D-1: o conteúdo é o da visão mostrada nesta conversa, em linhas de largura fixa, como a saída do `test-install.sh`;
  sem tabela markdown. Assumida.
- D-2: a falha `a second run decides the same and compiles nothing` do `test-install.sh` fica fora; é do trabalho
  `request-speed`. Assumida.
- D-3: rótulos fixos em inglês, saída mostrada literalmente, como toda saída de comando (`CLAUDE.md` "Language").
  Assumida.
- D-4: `--json` com `version`, o contrato testado. Assumida.
- D-5: o mesmo comando no produto e na manutenção; os trabalhos abertos chegam por um parâmetro `--works <json>` que o
  wrapper preenche com o seu `status` (W-2 da revisão do merge, resposta do dono: fix).
- D-8: cada wrapper passa ao comando os nomes da sua raiz para o comando de rodar e para as fontes (`/request` e
  `[aiwp-cmds.sh status]` no produto, `/caw-request` e `[caw-work.sh status]` na manutenção), como passa
  `--group-alias` e `--self-repo` (W-1 da revisão do merge, resposta do dono: fix).
- D-9: a BR-1 da request aponta para a seção "Status" da skill em vez de copiá-la (W-3 da revisão do merge, resposta
  do dono: fix).
- D-6: não roda junto com `new-request-split-parts` (mesma skill, mesmo `index.py`); sem `after`. Assumida.
- D-7: dois steps, `claude-opus-5-5`, esforço `medium`. Assumida.
- Melhorias I-1 (trabalhos abertos sem request), I-2 (visão `--plans`) e I-3 (a mesma linha de "próxima" e "em
  andamento" no quadro de fechamento, no `/caw-merge` e no `/request`): propostas, não aceitas, ficam fora.
