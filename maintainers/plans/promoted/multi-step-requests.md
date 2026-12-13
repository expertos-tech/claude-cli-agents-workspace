# Request de vários steps: entra em `developer` só depois do último step

## Problema

Um request dividido em steps roda um step por sessão, mas o código chega a `developer` e o request sai de `doing` no
primeiro `/merge`, com os steps que faltam ainda pendentes. Daí em diante o `/request` o recusa
(`workspace/rules/skills/request/SKILL.md` passo 3: um request em `dev` "was merged and does not run again"), e os
steps restantes não têm como rodar. Além disso, a única revisão independente roda nesse merge, sobre tudo o que foi
feito até ali: um defeito de um step inicial aparece tarde, num range grande.

Caso real do produto, um request de sete steps num workspace instalado. Depois do step2 o closing board da wave
ofereceu `/merge` (`workspace/rules/git.md` "Waves", o board sempre traz `➜ Approved: /merge`) e a pessoa o digitou. O
gate fez o merge do work branch em `developer`, apagou o work branch do remote, destruiu a cópia
Docker da tarefa (`aiwp-gate.sh`, a fase 2 roda `_destroy-copies`) e o `merged` moveu o request `doing → dev`.
`index progress` ainda mostrava `step3 pending ... current: step3`, mas o `/request` numa sessão nova respondeu que o
request já estava entregue. A pessoa o devolveu a `doing` com um script de rollback temporário, fora do fluxo. No mesmo
merge, a revisão de step1 e step2 juntos achou dois BLOCKERs do step1 (o guard de sign-in contornado por um caminho
codificado, e o limite de respostas excedido por respostas que a fila do step2 acrescentou), corrigidos só ali.

Na manutenção o mesmo vale: `scripts-given-repo-and-path`, em `doing`, tem cinco steps no mesmo work branch, e o
`merged` de `tests/caw-work.sh` também move para `dev` qualquer que seja o estado dos steps.

## Avaliação da proposta

O texto do dono resolve o problema e os critérios dele são bons. Três pontos dele custam mais do que entregam, e um
caso fica de fora:

1. **O branch `<type>/<slug>-steps-root`.** Serve só para guardar onde o step começou. Custa um tipo novo de branch
   (`git-flow.py` hoje leria `feat/x-steps-root` como um branch comum, com base `developer`), uma exceção nos hooks do
   clone e no guard para quem pode empurrá-lo, a exclusão dele na fase 2, a criação dele na migração, e o mesmo em
   dobro na manutenção (`tests/caw-work.sh`, a facade do git). O mesmo dado cabe no registro do step que o índice já
   commita e empurra a cada transição (`index set <name> --step <id>`, conferido por `index shape --step`): o sha onde
   o step começou e o sha que a revisão aprovou.
2. **O campo `nextStep` gravado.** `index.py` já calcula o primeiro step não `done` (`progress_of`, o `current` de
   `index progress`). Gravá-lo cria uma segunda fonte que precisa de uma checagem só para concordar com a primeira.
3. **Um arquivo por step, numa pasta ao lado do request.** Todo arquivo de request se move com o status (`start`,
   `merged`, a promoção, `drop`, `archive`), e cada transição confere que só aquele arquivo se moveu, com o conteúdo
   igual (`index shape`). Uma pasta por request muda todas essas transições e as suas checagens. O escopo do step já
   está no request (`### step<n>:`, com `Why:` e `Covers:`), e o `## Stopped` já é uma seção do arquivo do request.
4. **O `/merge` intermediário que "traz só o que é de `custom/`".** No produto os registros de step já são commitados
   e empurrados em `custom/` na hora (`chore(requests): step <id> of <name>`), e o checkpoint de `custom/` do
   fechamento da wave já commita o `## Stopped` e os requests nascidos de warnings. Não sobra nada para esse `/merge`
   trazer; basta ele recusar o merge do código, nomeando o step seguinte.
5. **Fica de fora:** o último merge de `developer` no work branch. A fase 1 do `/merge` final traz `developer` de novo,
   depois da revisão do último step; um conflito resolvido ali é código que ninguém revisou.

## Opções

- **A. A proposta do dono como está:** `-steps-root` no remote, `nextStep` gravado, uma pasta de arquivos de step,
  `/merge` intermediário que traz `custom/`. Custo: as cinco transições do índice e as suas checagens, um tipo de branch
  novo no git flow e nos hooks dos dois lados, e uma migração de branches.
- **B. O mesmo comportamento, com o ponto de partida do step no índice (recomendada):** cada registro de step guarda
  `base` (o commit onde começou, depois do merge de `developer`) e `sha` (o commit que a revisão aprovou); o step
  seguinte é calculado; o `## Stopped` de cada step é uma seção dele no arquivo do request; o `/merge` com steps
  pendentes recusa. Custo: dois campos a mais no registro de step e no `shape --step`; nada muda nas transições de
  arquivo nem no git flow.
- **C. Não fazer o merge intermediário e nada mais:** o `/merge` e o `merged` recusam com steps pendentes, sem revisão
  por step. Custo mínimo, mas o defeito de um step inicial continua aparecendo só no fim, num range ainda maior.

## Recomendação

B: entrega todos os critérios do dono (nenhum caminho leva a `developer` ou `dev` com step pendente; cada step
testado no que mudou e revisado no que nenhuma revisão viu; cada step começa do `developer` atual; o resumo de cada
step lido pelos seguintes; a cópia Docker mantida; a transição de reparo), sem um tipo novo de branch e sem mudar as transições de arquivo do
índice. As melhorias I-1 a I-4 abaixo são essa diferença em relação ao texto; cada uma entra só se aceita.

## Desenho (com B)

### O índice

- Num request com mais de um step, cada step do índice continua com `id`, `profile`, `model`, `effort` e `status` e
  ganha `base` (gravado no `status=doing`) e `sha` (exigido no `status=done`). O `shape --step` passa a aceitar esses dois campos.
- O step seguinte é o primeiro não `done`, calculado por `index.py` e mostrado por `index show` (também no `--json`) e
  `index progress`.
- Steps podem ser acrescentados, divididos ou reordenados com o request rodando (um request sem steps ganha steps; um
  step vira dois), por `index set <name> steps=...`, num commit próprio (`chore(requests): steps of <name>`) conferido
  por `index shape --steps`: só `steps` e as suas entradas de `history` mudam, e um step `done` nunca muda. O
  cabeçalho `### step<n>:` do arquivo muda antes, como hoje (`index check` confere os dois). Um step `done`
  cujo `sha` não está no work branch não conta como `done`: quando `open --request` abre o request num work branch
  novo, depois de `close --discard` (com ou sem `--start-over`), esses steps voltam a `pending` num commit de registros
  de step; na manutenção os registros ficavam no branch antigo e `developer` os tem como foram criados, então nada é
  commitado.
- Num request com mais de um step, `index set --step <id> status=done` recusa um step sem a seção
  `## Stopped — <id> — <yyyy-mm-dd>` no arquivo.

### O resumo de cada step

- Todo step que termina, ou cuja wave para no meio dele, escreve `## Stopped — <step id> — <yyyy-mm-dd>` no arquivo
  do request, num formato fixo: o que construiu (módulos, rotas, tabelas, telas), os commits e o branch, as decisões e
  o motivo (e onde estão registradas), o que ficou pendente ou adiado para outro step, os warnings e as decisões, o
  resultado da revisão do step, o comando de teste e como rodar o app, e o que o step seguinte precisa saber ou não
  deve refazer. Curto e factual; é o único resumo do step.
- O `/request` lê o `## Stopped` de todos os steps anteriores, em ordem, antes da primeira mudança do step, e os
  escreve como texto no brief de cada subagent do step (`rules/models.md` "Brief"). Nunca os reconstrói do histórico do
  git.
- O bloco `## Execution` do `/merge` final é montado dessas seções, em ordem, mais as checagens e a revisão do próprio
  merge final.

### Início de um step

- Antes da primeira mudança, o script do fluxo traz `developer` para o work branch (um merge commit; nada quando
  `developer` não tem nada novo), empurra, e grava esse `HEAD` como `base` do step. Cada step começa do `developer`
  atual e encontra os conflitos um step por vez.
- Um conflito é resolvido no clone antes do trabalho do step; a revisão do step cobre a resolução também (o brief leva
  o merge commit e a sua resolução, `git show --remerge-diff <merge>`). Sem conflito, nada a revisar no merge: o que
  `developer` traz já foi revisado ao entrar nele.
- Retomar numa sessão nova é como hoje: `open --request <name>` reusa o work branch do remote (`--resume` quando a
  pasta do trabalho sumiu).

### Fechamento de um step que não é o último

- A diferença do step é `<base>..HEAD`: só o que o step fez.
- Os testes rodam nessa diferença (nível 2 de `rules/quality.md` "Test levels", estreito ao que o step mudou e ao que
  o chama).
- A revisão roda sobre tudo o que nenhuma revisão viu ("Nada sem revisão", abaixo), como a de um merge hoje
  (`rules/review.md`): o `qa` quando o step muda código com
  regras de negócio ou os seus testes, depois um `reviewer`, com as BR e os AC do step e o seu `## Stopped`. BLOCKER:
  corrigido no step, com a revisão de retorno; WARNING: para o warnings board da wave; FIX: aplicado.
- Revisão aprovada: o step vira `done` com `sha` = o commit revisado. Nada se move em `developer`, e o work branch
  fica.
- O closing board diz os steps pendentes; a saída e o `➜ Next:` são o step seguinte (`/request <name>`, com o id e o
  esforço dele), nunca outro request e nunca o merge em `developer`.
- `/merge` digitado nesse estado recusa o merge do código e nomeia o step seguinte; `aiwp-cmds.sh merged` e a fase 2
  do gate recusam, sem mudar nada, um request com step não `done`, nomeando o step. Nenhum caminho leva um request a
  `developer` ou `dev` com step pendente.

### O último step e o `/merge` final

- Começa e fecha como os outros. Os steps anteriores foram revisados no fechamento de cada um e não são revistos.
- Com todos os steps `done`, o `/merge` roda como hoje na fase 1 (o teste completo da diferença contra `developer`,
  `validate.sh`, segredos, auditoria). A revisão do merge final cobre só o que nenhuma revisão viu (o merge de
  `developer` da fase 1 e a sua resolução, o commit do CHANGELOG, correções, o que foi commitado depois do último
  step; sem nenhum step com `sha`, o work branch inteiro, como hoje); só sem revisão quando não há nada além do que
  "Nada sem revisão" deixa de fora.
- A fase 2 faz o merge em `developer`, apaga o work branch do remote, destrói a cópia Docker, e o `merged` move o
  request para `dev` com o seu `## Execution`.
- Um request com um step ou nenhum funciona exatamente como hoje.

### A cópia Docker entre os steps

- A cópia da tarefa (`aiwp-cmds.sh up`) fica entre os steps: o fechamento de um step não a destrói, e o step seguinte
  a atualiza no lugar (`up` de novo, no mesmo grupo e nas mesmas portas), também quando a pasta do trabalho foi recriada
  por `--resume`. Só a fase 2 final ou `close --discard` a destroem.
- O closing board de cada step dá os endereços, os mesmos de step a step.

### Transição de reparo

- `index move <name> doing --repair --reason "<texto>"`: o único caminho suportado para trazer um request de `dev` de
  volta a `doing` quando chegou a `dev` com steps não `done`. Recusada quando todos os steps estão `done`. Commitada
  pelo script como as outras transições (`chore(requests): repair <name>`, conferida por `index shape`), o motivo no
  `history`. Na manutenção, um commit de transição a mais de `tests/caw-work.sh` (`.claude/rules/git.md` "Remote").

### A manutenção

Mesmo comportamento, pelo mapeamento, sem regra própria (decisão do dono). A diferença vem do layout: aqui o índice e o
código estão no mesmo work branch, e os registros de step são commitados no clone com o trabalho do stage. Então o
`/caw-merge` intermediário só recusa, nomeando o stage seguinte; os registros, os `## Stopped` e um plano ou request
escrito durante o trabalho seguem no work branch, empurrado, e entram em `developer` no merge final.

### Nada sem revisão

- A revisão de um step, e a do `/merge` final, cobre tudo o que o work branch ganhou desde o último ponto revisado,
  lido quando a revisão roda e nunca gravado num step: o `sha` do step concluído por último, quando ainda está no work
  branch (ancestral do `HEAD`); sem esse `sha`, ou num step que fecha sem `base`, o próprio `developer` (`developer...HEAD`, como a revisão do merge de hoje).
  Fica de fora o que `developer` trouxe por merge (a resolução de conflito fica dentro) e os registros de step (a
  entrada do índice e os `## Stopped`).
- Assim entram na revisão seguinte: um fix do warnings board ou um plano lateral commitado entre dois steps, os steps
  de um request que rodou antes deste fluxo (nada é gravado neles) e o trabalho commitado antes de um request ganhar
  steps.

### Migração

- Um request já em `dev` com steps não `done` é listado pela migração com os steps pendentes; a pessoa decide, request
  a request, se roda a transição de reparo.

## Melhorias sobre o texto do dono

- I-1: o ponto de partida e o commit revisado de cada step no registro de step do índice (`base`, `sha`), em vez do
  branch `<type>/<slug>-steps-root`. Tira um tipo de branch do git flow, a exceção nos hooks e no guard, a exclusão na
  fase 2 e a migração de branches; o dado fica tão durável quanto (o índice é empurrado a cada registro).
- I-2: o step seguinte calculado por `index.py`, em vez do campo `nextStep` gravado. Uma fonte só; `index show --json`
  e `index progress` o mostram, e nada precisa conferir que dois campos concordam.
- I-3: o `## Stopped` de cada step como seção dele no arquivo do request (`## Stopped — <step id> — <yyyy-mm-dd>`), em
  vez de um arquivo por step numa pasta. Nenhuma transição de arquivo do índice muda; o escopo do step já está no seu
  `### step<n>:`.
- I-4: o `/merge` intermediário recusa e nomeia o step seguinte, em vez de trazer só o que é de `custom/`: no produto
  tudo isso já chega a `custom/` pelos registros de step e pelo checkpoint da wave.
- I-5: a revisão do `/merge` final cobre o que veio depois do `sha` do último step (o merge de `developer` da fase 1 e
  a sua resolução); o texto não revisava nada no merge final.

## Decisões

- D-1: quais melhorias entram (I-1 a I-5). Recomendação: todas; o desenho acima já as supõe.
- D-2: a ordem em relação a `scripts-given-repo-and-path` (em `doing`, cinco steps), que leva os clones de trabalho e
  os pares do git flow da manutenção para os scripts do produto: `open`, `close`, `merged` e a publicação, os mesmos
  arquivos deste trabalho. `required` (este espera aquele chegar a `dev`) ou `suggested`. Recomendação: `required`;
  feito antes, este mudaria duas cópias que aquele está unindo, e a parte da manutenção deste vira só o mapeamento.

## Decisões assumidas (responda para mudar uma)

- Criticidade `high` (inferida): sem a correção, um request de vários steps só termina com um script fora do fluxo.
- `notWith` `merge-queue` (a fase 2 do gate e o lock do merge).
- O `qa` e o `reviewer` do fechamento de um step com os esforços do merge de hoje: `qa` `high`, `reviewer` `medium`.
- O `base` de um step é o `HEAD` do work branch no início do step (depois do merge de `developer`): ele limita os
  testes do step, ao que o step mudou; a revisão começa no último ponto revisado ("Nada sem revisão").
- Na manutenção, um plano ou request lateral escrito durante um request de vários steps segue no work branch, como
  hoje, e só fica disponível em `developer` depois do último step; quem precisar dele antes abre um clone `docs/`
  próprio.
- Os steps do request: um por parte que se prova sozinha (o índice e a transição de reparo; os steps no `/request` e a
  revisão por step; o `/merge`, o gate e o `merged`; a cópia Docker; a manutenção pelo mapeamento), todos
  `claude-opus-5-5` `high` (git flow, hooks e uma migração), definidos no request.
