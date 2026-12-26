# Comportamento imutável de `draft-prompt`, `new-request` e `request`; todo movimento do índice dentro de um branch

## Problema

O owner pediu, em 2026-12-22, por `/caw-request` com texto livre:

- `draft-prompt`: sempre que executado, cria obrigatoriamente um plano.
- `new-request`: cria obrigatoriamente um arquivo de request; nunca inicia uma request.
- `request`: executa uma request já criada. Com texto livre: verifica o pedido, nomeia a sessão pelo contexto do
  pedido, cria a request em `doing` dentro do branch, e no `/(caw-)merge`, ao chegar em `developer`, ela vai direto
  para `dev/`.
- Todo movimento do índice é feito dentro de um branch, no mantenedor e no produto; nunca na raiz de `developer`
  (aqui) nem no checkout de `custom/` (produto). A edição na raiz de `developer` gera conflito entre sessões e bloqueia
  a execução.

O pedido muda o núcleo obrigatório (`workspace/rules/git.md`, `/request`, `aiwp-cmds.sh`: `.claude/rules/product.md`)
e reverte uma decisão anterior do owner (plano `request-in-progress`, "The start commit: the exception"): por isso é
um plano com decisões, não uma request direta.

### Onde cada movimento é commitado hoje (verificado no código e nas regras em 2026-12-22)

| Movimento | Manutenção | Produto |
| --- | --- | --- |
| Request nova (`to-do`) | clone `docs/<slug>` → `/caw-merge` | clone de `custom/` → `/merge` |
| Start (`to-do` → `doing`) | **raiz, `developer`**: `caw-work.sh start` (commit de transição) | **checkout de `custom/`**: `open --request` |
| Registros de step | branch de trabalho | **checkout de `custom/`**, um commit por registro |
| `merged` (→ `dev`) | branch de trabalho, antes da fase 1 | **checkout de `custom/`**, depois da fase 2 |
| Put back (`--discard`) | **raiz, `developer`** | **checkout de `custom/`** |
| Drop | **raiz, `developer`** (motivo depois, num clone) | **checkout de `custom/`**, dois commits |
| Archive | **raiz, `developer`** | **checkout de `custom/`** |
| Repair (`dev` → `doing`) | **raiz, `developer`** | **checkout de `custom/`** |
| Promoção (`qa`, `main`) | dentro do commit de versão, no clone de promoção | **checkout de `custom/`**, depois da publicação |
| Request de texto livre | `.work/requests/` (fora do git) → `/caw-merge` a grava em `to-do` e move para `dev` | arquivo em `custom/requests/to-do/` antes do código, depois `open --request` |

### Por que trava

Um commit de transição só passa com a raiz em `developer`, sem nada não commitado e igual a `origin/developer` depois
de um fetch (`root_problems` de `tests/caw-work.sh`), e o `HEAD` da raiz parado durante a operação (`head_moved`).
Com várias sessões na mesma raiz, basta outra sessão ter deixado um arquivo, a raiz estar atrás de `origin/developer`
depois do merge de outra sessão, ou outra operação mover a raiz ao mesmo tempo: o start é recusado. O mesmo vale para
o checkout de `custom/` no produto, onde ainda há um commit por registro de step.

### Divergências encontradas nas três skills

- `draft-prompt` (produto), passo 2: um pedido claro de uma ou duas linhas não gera plano ("nada é salvo", manda para
  `/new-request`). Passo 3: um texto vago faz perguntas e não escreve nada antes da resposta. `screen` imprime o
  plano e não salva.
- `caw-new-request` (camada da manutenção), "Arguments": aceita `plan` e tem `plan` como padrão quando não há plano
  do assunto; ou seja, hoje pode criar só um plano. O produto já diz "always save it" (uma request).
- `request`: a de texto livre na manutenção vai para `.work/requests/` (fora do git) e só vira arquivo do índice no
  `/caw-merge`; no produto, vira `to-do` no checkout de `custom/` e depois `doing` pela raiz. Nenhum dos dois cria a
  request em `doing` dentro do branch.

## O que o commit na raiz garante hoje (e que não pode piorar)

1. **Trava entre sessões:** a request em `doing` em `developer` some de `index next`, conta como `notWith` em
   `index eligible`, aparece como "running" no painel e é recusada por um segundo start e por um drop.
2. **Atomicidade:** o push fast-forward de `developer` serializa dois starts da mesma request; o segundo vê `doing`.
3. **Funciona entre máquinas:** a trava está no remote, não em `.work/clones/` de uma máquina.
4. **Forma checada:** `index shape` aceita só a renomeação do arquivo e os campos do movimento.
5. **Histórico:** o `history` do start guarda o `accepted` de um `--start-anyway`.

## Opções

- **A. Todo movimento no branch, com a sobreposição dos branches do remote (recomendada).** Cada movimento é um
  commit do branch de trabalho, checado pelo mesmo `index shape`. O estado "em andamento" passa a ser o índice de
  `developer` sobreposto pelo índice da ponta de cada branch de trabalho de `origin` (após um fetch): uma request em
  `doing` em qualquer branch conta como `doing` para `next`, `eligible`, o painel, o start e o drop. Mantém 1, 3, 4 e
  5; a 2 vem da trava após o push (D-2).
- **B. Todo movimento no branch, trava só pelos trabalhos locais** (`.work/clones/*`, o `--works` de hoje). Mais
  simples, mas perde a trava entre máquinas (3): piora.
- **C. Manter o start na raiz, só tornando-a tolerante** (fast-forward automático, ignorar arquivos alheios). Não
  atende o pedido (o movimento continua na raiz) e mantém o ponto de disputa entre sessões.

## Desenho da opção A

### Ciclo de vida

- `to-do` entra em `developer` como hoje, pelo merge do branch de `/new-request`.
- Abrir o trabalho: o clone sai de `origin/developer`, e o **primeiro commit do branch** é
  `chore(requests): start <name>` (`to-do` → `doing`, `index shape`), empurrado pelo hook do clone. A raiz não muda.
- Steps: como a manutenção já faz, no branch; no produto, saem do checkout de `custom/`.
- `/merge`: `merged` (`doing` → `dev`, com o bloco Execution) no branch, antes da fase 1. `developer` vê a request
  passar de `to-do` direto para `dev`; nunca vê `doing`.
- Texto livre: verificado (BR e AC por um `architect`; um pedido que muda o núcleo obrigatório ou uma hard rule para
  como plano com decisões, como este), a sessão nomeada pelo resumo do pedido (já é assim), e o primeiro commit do
  branch é `chore(requests): add and start <name>` (`index add` em `to-do` e o movimento para `doing`, uma entrada de
  `history` cada). No merge, vai para `dev`. Some o `.work/requests/`.
- `close --discard`: um commit no branch, `doing` → `to-do`, antes de fechar (o branch fica no remote mostrando
  `to-do`); `--start-over` apaga o branch, e não há nada a desfazer em `developer`.
- Drop, archive e repair: num clone `docs/<slug>`, entrando por `/merge`. Até o merge, a sobreposição mostra o
  estado do branch.
- Promoção: a manutenção já move dentro do commit de versão (sem mudança). No produto, o commit
  `promote <n> requests` é feito num clone de promoção de `custom/` e levado a `developer` de `custom/` por
  fast-forward pelo próprio script, sob a trava da operação; o checkout de `custom/` só acompanha por fast-forward,
  quando está limpo.
- Produto: toda `/request` abre também um clone de `custom/` no mesmo branch (start, steps, `merged` ficam nele), e
  `/merge` leva primeiro os clones dos projetos e por último o de `custom/`, com os shas que a fase 1 julgou.

### A sobreposição (no produto, `workspace/scripts/index.py`; a manutenção só a chama)

- Lê `refs/remotes/origin/*` (fora `developer`, `qa`, `main` e as tags), e de cada ponta só o `index.json` da
  coleção (`git show <ref>:<path>`). Hoje são 15 branches; o custo é medido no step que a constrói.
- Cada request em `doing` num branch leva o nome do branch: o painel `--doing` passa a mostrar o branch, o que
  resolve o plano `status-doing-branch` (D-8).
- Um branch abandonado segura a request em `doing` até `close --discard` (que a devolve no branch) ou o branch ser
  apagado; o painel o mostra em "Dead sessions", como hoje.

### A trava atômica (D-2)

Substituída pela resposta do owner a D-2 (abaixo, "Respostas do owner"): não há checagem após o push; o conflito se
resolve no merge, e vale quem entrou primeiro em `developer`.

### O texto imutável das três skills

Um bloco no topo de cada skill do produto, que nenhuma camada pode ignorar (`tests/check.sh` passa a recusar uma
camada cujo "Ignore from the product skill" o cite). Texto proposto, em inglês, como vai para o arquivo:

```markdown
**Immutable behavior.** Every run but `--drop` creates a plan: saved in a work branch and recorded in the index in
`planning`, or, with `screen`, printed whole and saved nowhere. It never writes a request, never starts or runs one,
and never implements.
```

```markdown
**Immutable behavior.** Every run but `--status` creates a request file (or changes, in the same conversation, the one
it created) in a work branch, recorded in the index in `to-do`. It never starts, runs or implements a request and
never moves one to `doing`.
```

```markdown
**Immutable behavior.** It runs a request that exists. A loose text is verified first and becomes a request file
created in the work branch directly in `doing`, the session named after its context. Every move of the index is a
commit of the work branch; nothing is committed in the root checkout, and `/merge` takes the request from `to-do`,
or from the branch, straight to `dev`.
```

E, por consequência: `draft-prompt` passos 2 e 3 passam a salvar o plano (o pedido claro com a sugestão de
`/new-request`; o vago com as perguntas como lacunas, perguntadas depois de salvar); `caw-new-request` perde o
argumento `plan` e o padrão `plan`.

### Regras e arquivos que mudam (nada pode continuar dizendo o contrário)

- Produto: `rules/git.md` ("Requests": a tabela e a lista fechada de commits; "Work area": `close --discard`;
  "Authorization": a camada custom), `rules/index.md` (a sobreposição), as skills `request`, `new-request`,
  `draft-prompt`, `merge`, `promote`, `archive`, `changelog-update`; `aiwp-cmds.sh` (`open`, `close`, `merged`,
  `drop`, `archive`, `step`), `index.py` (sobreposição, trava, `shape` do commit no branch); `workspace/docs/`.
- Manutenção: `CLAUDE.md` ("Nothing is committed at the root..."); `.claude/rules/git.md` ("Remote": a lista de
  commits de transição some; Mapping de `start`, `drop`, `archive`, repair), `.claude/rules/security.md` (a exceção
  dos commits de transição sai da hard rule de `developer`: a regra fica mais estrita), `.claude/rules/process.md`
  (passos 2, 4 e 6); as skills `caw-request` (start, texto livre, drop, "A request in progress"),
  `caw-new-request`, `caw-draft-prompt`, `caw-merge` (a linha da request sem arquivo), `caw-archive`;
  `tests/caw-work.sh` (`start` vira parte do `open`, `transition_commit` e `root_problems` saem), `tests/caw-guard.sh`
  e a fachada (a exceção das transições), `.claude/flow-probe.md` (start, put-back, drop e archive lidos no clone),
  `maintainers/requests/README.md`, `docs/`.

### Riscos e como não pioram

| Risco | Tratamento |
| --- | --- |
| Duas sessões na mesma request | Sobreposição antes do start e trava após o push (D-2) |
| `developer` mostra `to-do` enquanto roda | A sobreposição mostra "running" no painel, em `next` e em `eligible` |
| Conflito de `index.json` no merge | O merge driver `aiwp-index` já existe (`.gitattributes`) e é configurado pelo `open` |
| Produto: projeto entra e `custom/` falha | Ordem fixa (projetos, depois `custom/`) e cada passo lê o estado e retoma de onde parou |
| Fetch lento ou sem rede | Sem fetch, a sobreposição usa as refs que já existem e o diz numa linha; o start recusa sem rede, como hoje |
| A request `aiwp-cmds-unified` em `doing` reescreve os mesmos scripts | Ordem (D-7) |

## Recomendação

Opção A, construída no produto (`index.py` e `aiwp-cmds.sh`), com a manutenção só chamando-a; em quatro steps:

1. `index.py`: a sobreposição e o merge driver resolvendo todo conflito de índice (D-1, D-2), com testes
   (`script-engineer`, `high`).
2. Produto: `aiwp-cmds.sh` com o clone de `custom/` em toda request, `merged` antes da fase 1, put back, drop,
   archive, repair e promoção fora do checkout (`script-engineer`, `high`).
3. Manutenção: `caw-work.sh` sem commits de transição, guard e fachada, `flow-probe.md` (`script-engineer`, `high`).
4. Regras, skills (os três blocos imutáveis) e docs dos dois lados, e a checagem das camadas (`medium`).

Alvo: `both`. Regras específicas da manutenção: as do próprio pedido (raiz de `developer` aqui, checkout de `custom/`
no produto) e a promoção, que aqui já move dentro do commit de versão.

## Decisões

- D-1: a opção (A, B ou C). Recomendado: A.
- D-2: a trava após o push com desempate (recomendado), ou aceitar a janela de segundos entre dois starts simultâneos.
- D-3: drop, archive e repair num clone, entrando por `/merge` (recomendado, o pedido diz "todo movimento"), ou
  mantidos como commits de transição na raiz por serem raros.
- D-4: no produto, um clone de `custom/` em toda `/request` (recomendado), ou nenhum commit de `doing` em `custom/`
  (o "em andamento" só pela sobreposição), perdendo o `history` do start e o `accepted` de um `--start-anyway`.
- D-5: `screen` de `draft-prompt` fica como a única exceção (cria o plano e não salva; recomendado), ou sai.
- D-6: `draft-prompt` passos 2 e 3 salvam sempre o plano (recomendado).
- D-7: esta request vem depois de `aiwp-cmds-unified`, `required` (recomendado: ela reescreve `aiwp-cmds.sh` e
  `caw-work.sh`), ou corre em paralelo aceitando conflitos.
- D-8: o plano `status-doing-branch` é absorvido por este e sai com `--drop --by` quando a request for escrita
  (recomendado).
- D-9: fora do escopo (recomendado): `/request` rodar uma request no próprio branch que a escreveu, sem um `/merge`
  antes.
- D-10: um pedido de texto livre que muda o núcleo obrigatório ou uma hard rule para antes do código e vira plano com
  decisões (recomendado; é o que esta sessão fez).

## Respostas do owner (2026-12-22)

Respostas dadas por `/caw-question`; o texto livre de cada uma ajusta a opção, e vence o desenho acima onde diverge.

- D-1: **A, branch + sobreposição**. "O merge deve resolver conflitos também dos índices; a ordem em que eles ficarão
  não importa." O merge driver `aiwp-index` resolve qualquer conflito de `index.json` sem perguntar, e a ordem dos
  itens no arquivo deixa de ser critério.
- D-2: **sem checagem após o push**. "O commit é idempotente: o próprio git já resolve isso; elabore como resolver no
  merge." Desenho: dois branches que fazem o mesmo movimento (`to-do` → `doing` da mesma request) produzem a mesma
  entrada, e o merge driver os junta sem conflito (o `history` é a união das entradas). Quando os dois divergem (um já
  entrou em `developer` como `dev`, o outro ainda leva `doing`), vale o estado que já está em `developer`: quem entrou
  primeiro. O segundo `/merge` traz `developer` para o branch (passo 1), o driver mantém o estado de `developer`, e o
  `merged` do segundo diz que a request já foi entregue pelo outro trabalho, sem recusar o resto do branch.
- D-3: **num clone, entrando por `/caw-merge`** (drop, archive e repair).
- D-4 (produto, `custom/`): "Sem complicar: faz o clone, altera e já faz o merge e o push a partir do clone; se alguma
  coisa entrou nesse meio tempo, resolve os conflitos e sobe. Quem entrou primeiro em `developer` é quem vale." Os
  movimentos do índice de `custom/` (start, steps, put back, drop, archive, promoção) são feitos num clone de
  `custom/` e levados a `developer` de `custom/` na hora, pelo próprio clone (fetch, merge de `origin/developer` com o
  merge driver, push), nunca no checkout de `custom/`.
- D-5: "Nada muda: plano e request seguem o mesmo fluxo, branch, escreve, merge. O plano é um planejamento: o humano
  é o responsável por pedir o merge; enquanto ele não disser que o plano está pronto, ou ele mesmo pedir o merge, o
  workspace (ou o mantenedor) não fica pedindo merge." Logo: `screen` fica como está; e `draft-prompt`, e o
  `/new-request` de um plano, deixam de oferecer `/merge` no resumo e no `➜ Next:` de um plano.
- D-6: **sim**, `draft-prompt` salva sempre o plano.
- D-7: **sem vínculo** com `aiwp-cmds-unified`; o owner executa quando quiser.
- D-8: **sim**, `status-doing-branch` é absorvido (drop `--by` quando a request for escrita).
- D-9: "Cria o request na branch. No produto, uma branch de `custom/` (que já teve que ser criada para movimentar o
  request); cria o request (ou plano) nela e ele sobe como `to-do` junto com o merge; se foi criado no `/request`,
  sobe com o request." Logo: uma request ou um plano criado durante um trabalho fica no branch desse trabalho e entra
  com o merge dele, em `to-do` (ou `planning`); a request de texto livre do próprio `/request` entra como `dev`.
- D-10: **não**. "Se o humano pediu, seguir conforme o pedido: ele pode dizer 'vamos fazer esse request interativo',
  'elabore o pedido' ou 'analise essa situação'. Request livre segue o contexto do pedido, sem travas." Nenhuma regra
  nova; o bloco imutável de `request` diz que o texto livre segue o que o pedido pede.
